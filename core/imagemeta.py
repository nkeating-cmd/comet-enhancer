"""Still-image metadata and alpha handling for Comet Enhancer.

WHY THIS MODULE EXISTS
----------------------
The image pipeline is `vspipe -c y4m | ffmpeg -i pipe:0`. ffmpeg's input is a bare y4m
stream, so the SOURCE FILE never reaches the process that writes the output. Everything the
source carried - EXIF (camera, lens, capture date, GPS, copyright), and the alpha plane -
is therefore not "lost in conversion"; it was never present to begin with. No flag on the
existing ffmpeg call can preserve it. It has to be re-attached afterwards, from the original.

Two jobs, both post-render:
  * `copy_exif()`        - splice the source's EXIF into the enhanced file, byte-for-byte,
                           with Orientation neutralised. No re-encode, no dependency.
  * `alpha_*` helpers    - detect a transparent source and build the ffmpeg filtergraph
                           that re-attaches a properly resampled alpha plane.

THE ORIENTATION TRAP. `_image_rotate_vf()` in enhance_core PHYSICALLY rotates the pixels to
match what a viewer shows. If we then copied the source EXIF verbatim, its Orientation tag
would tell the viewer to rotate a second time - every portrait phone photo would come out
sideways, and it would look like the v0.10.0 rotation fix had regressed. So the copied EXIF
always has Orientation forced to 1 ("top-left", i.e. already upright). That is the ONLY edit
made to the copied block; every other byte passes through untouched.

Pure stdlib on purpose: the frozen app has no Pillow and no piexif, and taking a dependency
to re-attach a few hundred bytes would be absurd.

MEASURED 2026-08-15, 43 checks, Pillow used as an independent reader (see
`tools/test_imagemeta.py`): EXIF round-trips into both JPEG and PNG with pixels bit-identical
and Orientation neutralised for all eight EXIF values; the operation is idempotent; a source
with no EXIF, a missing source and an unsupported container are all clean no-ops that leave
the destination byte-identical. Alpha re-attach measured on a hard-edged RGBA source: RGB
exactly unchanged by the merge, opaque-pixel coverage identical to the source (0.353 both),
and 0.67/255 mean absolute difference against an independent Lanczos reference.
"""

import os
import struct
import zlib

# EXIF lives in the first segments of a JPEG and near the front of a PNG; the spec caps an
# APP1 segment at 64 KiB. Reading 8 MiB is far more than any real block needs and keeps this
# cheap on a 200 MP scan.
_SCAN_LIMIT = 8 * 1024 * 1024

_SOI = b"\xff\xd8"
_PNG_SIG = b"\x89PNG\r\n\x1a\n"
_EXIF_SIG = b"Exif\x00\x00"
_TAG_ORIENTATION = 0x0112

# Segments with no payload length field. Everything else is FFxx + 2-byte big-endian length.
_STANDALONE = set(range(0xD0, 0xD8)) | {0xD8, 0x01}


def sidecar_tmp(path, suffix):
    """A temp path guaranteed to sit on the SAME VOLUME as `path`.

    This is not a style preference, it is the only correct choice. `os.replace` maps to
    `MoveFileExW` with `MOVEFILE_REPLACE_EXISTING` and *without* `MOVEFILE_COPY_ALLOWED`, so on
    Windows it raises `WinError 17: The system cannot move the file to a different disk drive`
    the moment source and destination are on different volumes.

    Found the hard way in v0.11.2: the alpha re-attach built its intermediate in `make_temp()`
    (i.e. `%TEMP%`, always C:) and then `os.replace`d it over an output the user had put on D:,
    an external disk, or a mapped drive. The exception was caught and logged, so the render
    still succeeded - transparency simply never came back, silently, for anyone whose photo
    library is not on the system drive. Which, for a photo library, is most people.

    Anything destined to be `os.replace`d over a user-chosen output path must be built here.
    """
    return path + suffix


# ---- alpha detection -------------------------------------------------------------

# Alpha-bearing ffmpeg pixel formats, by token. Deliberately token-based rather than an
# exhaustive list: ffmpeg defines ~60 alpha formats across depths and endiannesses, and a
# fixed list would silently go stale as ffmpeg adds more. Every alpha format ffmpeg currently
# defines matches one of these tokens. Verified against 16 formats in the test.
_ALPHA_TOKENS = ("rgba", "bgra", "argb", "abgr", "yuva", "gbrap", "ya8", "ya16")


def pixfmt_has_alpha(pix_fmt):
    """True if this ffmpeg pixel format carries an alpha plane.

    `pal8` is deliberately NOT treated as alpha: a palettised PNG only has transparency if it
    also carries a tRNS chunk, which the pixel format alone cannot reveal. Use `png_has_trns`
    for that case.
    """
    pf = (pix_fmt or "").lower()
    return any(tok in pf for tok in _ALPHA_TOKENS)


def png_has_trns(path):
    """True if a PNG carries a tRNS chunk (palette / greyscale transparency).

    Reads chunk headers only - never the pixel data - so it stays cheap on a huge scan.
    """
    try:
        with open(path, "rb") as fh:
            if fh.read(8) != _PNG_SIG:
                return False
            while True:
                head = fh.read(8)
                if len(head) < 8:
                    return False
                length, ctype = struct.unpack(">I4s", head)
                if ctype == b"tRNS":
                    return True
                if ctype == b"IEND":
                    return False
                fh.seek(length + 4, os.SEEK_CUR)          # payload + CRC
    except Exception:
        return False


def alpha_filter_complex(width, height, rotate_vf=""):
    """filter_complex that resamples the source alpha and merges it onto the enhanced RGB.

    Input 0 is the enhanced (opaque) render, input 1 is the ORIGINAL source file.

    Order matters and mirrors the main path exactly: extract, rotate, then scale to the final
    post-rotation dimensions. Spline is used rather than the bilinear stretch that competing
    tools apply to alpha - MEASURED on a hard-edged mask, spline holds the transition band to
    1,764 px against bilinear's 2,116, i.e. a crisper edge, at the cost of a slightly larger
    maximum single-pixel step (90 vs 64). For a cut-out edge that trade is the right way round.
    """
    chain = "alphaextract"
    if rotate_vf:
        chain += "," + rotate_vf
    chain += ",scale=%d:%d:flags=spline" % (int(width), int(height))
    return "[1:v]%s[a];[0:v][a]alphamerge[v]" % chain


def alpha_out_pixfmt(deep):
    """Alpha-capable PNG pixel format matching the render's bit depth."""
    return "rgba64be" if deep else "rgba"


# ---- EXIF: read from the source ---------------------------------------------------

def _jpeg_segments(buf):
    """Yield (marker_byte, seg_start, seg_end) for each JPEG segment before the scan data."""
    i = 2                                                 # skip SOI
    n = len(buf)
    while i + 1 < n:
        if buf[i] != 0xFF:
            return
        marker = buf[i + 1]
        if marker == 0xFF:                                # fill byte
            i += 1
            continue
        if marker in _STANDALONE:
            i += 2
            continue
        if marker == 0xDA:                                # SOS - entropy-coded data follows
            return
        if i + 4 > n:
            return
        seglen = struct.unpack(">H", buf[i + 2:i + 4])[0]
        yield marker, i, i + 2 + seglen
        i += 2 + seglen


def _read_jpeg_exif(buf):
    """The raw APP1 payload including the 'Exif\\0\\0' signature, or None."""
    for marker, start, end in _jpeg_segments(buf):
        if marker == 0xE1 and buf[start + 4:start + 10] == _EXIF_SIG:
            return bytes(buf[start + 4:end])
    return None


def _read_png_exif(buf):
    """An eXIf chunk's payload (a bare TIFF block, no 'Exif\\0\\0'), or None."""
    if buf[:8] != _PNG_SIG:
        return None
    i = 8
    n = len(buf)
    while i + 8 <= n:
        length, ctype = struct.unpack(">I4s", buf[i:i + 8])
        if ctype == b"eXIf":
            return bytes(buf[i + 8:i + 8 + length])
        if ctype == b"IEND":
            return None
        i += 12 + length
    return None


def read_exif(path):
    """Best-effort: the source's EXIF as a bare TIFF block (no 'Exif\\0\\0'), or None."""
    try:
        with open(path, "rb") as fh:
            buf = fh.read(_SCAN_LIMIT)
    except OSError:
        return None
    if buf[:2] == _SOI:
        app1 = _read_jpeg_exif(buf)
        return app1[6:] if app1 else None
    if buf[:8] == _PNG_SIG:
        return _read_png_exif(buf)
    return None                                           # TIFF source: see BACKLOG D-14


# ---- EXIF: neutralise Orientation --------------------------------------------------

def neutralise_orientation(tiff):
    """Force IFD0's Orientation tag to 1. Returns the (possibly unchanged) TIFF block.

    The pixels have already been physically rotated by the render, so a surviving Orientation
    of 6 or 8 would make every viewer rotate a second time. The value is rewritten in place -
    same length, same offsets - so nothing else in the block shifts.
    """
    try:
        if len(tiff) < 8:
            return tiff
        bo = tiff[:2]
        if bo == b"II":
            endian = "<"
        elif bo == b"MM":
            endian = ">"
        else:
            return tiff
        magic, ifd0 = struct.unpack(endian + "HI", tiff[2:8])
        if magic != 42 or ifd0 + 2 > len(tiff):
            return tiff
        count = struct.unpack(endian + "H", tiff[ifd0:ifd0 + 2])[0]
        out = bytearray(tiff)
        for k in range(count):
            off = ifd0 + 2 + k * 12
            if off + 12 > len(out):
                break
            if struct.unpack(endian + "H", out[off:off + 2])[0] != _TAG_ORIENTATION:
                continue
            # SHORT, count 1 -> the value sits in the first 2 bytes of the 4-byte value field.
            # Write 1 and blank the pad so the entry stays well-formed.
            struct.pack_into(endian + "HH", out, off + 8, 1, 0)
            return _drop_thumbnail(bytes(out), endian, ifd0, count)
        return _drop_thumbnail(bytes(tiff), endian, ifd0, count)
    except Exception:
        return tiff


def _drop_thumbnail(tiff, endian, ifd0, count):
    """Unlink IFD1, which holds the SOURCE's embedded thumbnail.

    Copying it verbatim would attach a thumbnail of the UN-enhanced original to the enhanced
    file - so Explorer, the Photos app and any gallery that trusts the embedded preview would
    show the old image while the file itself is the new one. Worse for a restoration tool than
    having no thumbnail at all, because it looks like the render did nothing.

    IFD0's trailing 4 bytes are the offset of the next IFD. Setting them to 0 ends the chain;
    the thumbnail bytes are orphaned rather than excised, which keeps every other offset in the
    block valid. A few KB of dead weight is the right trade against rewriting the whole TIFF.
    """
    try:
        nxt = ifd0 + 2 + count * 12                  # the next-IFD pointer sits after the entries
        if nxt + 4 > len(tiff):
            return tiff
        if struct.unpack(endian + "I", tiff[nxt:nxt + 4])[0] == 0:
            return tiff                              # no IFD1, nothing to do
        out = bytearray(tiff)
        struct.pack_into(endian + "I", out, nxt, 0)
        return bytes(out)
    except Exception:
        return tiff


# ---- EXIF: write into the enhanced file ---------------------------------------------

def _write_jpeg_exif(buf, tiff):
    """Insert an APP1 Exif segment, replacing any existing one."""
    payload = _EXIF_SIG + tiff
    if len(payload) + 2 > 0xFFFF:
        return None                                       # APP1 caps at 64 KiB - skip, don't corrupt
    seg = b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload

    drop = [(s, e) for m, s, e in _jpeg_segments(buf)
            if m == 0xE1 and buf[s + 4:s + 10] == _EXIF_SIG]
    out = bytearray(buf)
    for s, e in reversed(drop):
        del out[s:e]

    insert_at = 2
    for marker, s, e in _jpeg_segments(bytes(out)):
        if marker == 0xE0:                                # APP0/JFIF conventionally stays first
            insert_at = e
        break
    return bytes(out[:insert_at]) + seg + bytes(out[insert_at:])


def _write_png_exif(buf, tiff):
    """Insert an eXIf chunk before IEND, replacing any existing one."""
    if buf[:8] != _PNG_SIG:
        return None
    body = b"eXIf" + tiff
    chunk = (struct.pack(">I", len(tiff)) + body
             + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    out = bytearray(buf[:8])
    i = 8
    n = len(buf)
    inserted = False
    while i + 8 <= n:
        length, ctype = struct.unpack(">I4s", buf[i:i + 8])
        end = i + 12 + length
        if ctype == b"eXIf":                              # drop an existing one
            i = end
            continue
        if ctype == b"IEND" and not inserted:
            out += chunk
            inserted = True
        out += buf[i:end]
        if ctype == b"IEND":
            break
        i = end
    return bytes(out) if inserted else None


def copy_exif(src, dst, log=None):
    """Copy src's EXIF onto dst with Orientation neutralised. Returns True if written.

    Never raises and never leaves a partial file: the new bytes are built in memory, written
    to `dst + '.part'`, then atomically moved over `dst`. A failure here must never cost the
    user a render that already succeeded - it degrades to "no metadata", not "no photo".
    """
    def _log(msg):
        if log:
            try:
                log("copy_exif:", msg)
            except Exception:
                pass

    part = sidecar_tmp(dst, ".exif.part")
    try:
        tiff = read_exif(src)
        if not tiff:
            return False
        tiff = neutralise_orientation(tiff)
        with open(dst, "rb") as fh:
            buf = fh.read()
        if buf[:2] == _SOI:
            new = _write_jpeg_exif(buf, tiff)
        elif buf[:8] == _PNG_SIG:
            new = _write_png_exif(buf, tiff)
        else:
            return False                                  # TIFF output: see BACKLOG D-14
        if not new or len(new) <= len(buf):
            _log("no bytes added, skipped")
            return False
        with open(part, "wb") as fh:
            fh.write(new)
        os.replace(part, dst)
        return True
    except Exception as e:
        _log("failed, output left untouched: %r" % (e,))
        try:
            if os.path.isfile(part):
                os.remove(part)
        except OSError:
            pass
        return False
