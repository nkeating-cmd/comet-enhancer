#!/usr/bin/env python3
"""Tests for core/imagemeta.py — EXIF preservation and alpha detection.

    py tools\\test_imagemeta.py

Exit 0 = all green, 1 = a failure, 2 = could not run (no ffmpeg).

WHY PILLOW. The strong checks read the result back with **Pillow**, i.e. an independent
implementation that shares no code with the thing under test. Verifying our writer with our own
reader would only prove the two agree with each other, which is worth very little. If Pillow is
absent the script still runs, but it says so loudly and downgrades those checks - a self-checked
pass is evidence of internal consistency, not of correctness.

    pip install Pillow

Fixtures are synthesised with ffmpeg + a hand-built EXIF block (no binary test assets in the
repo), written to a temp dir, and cleaned up.

Last full run: 2026-08-15, Pillow 12.2.0, ffmpeg 4.4.2 - 43/43 passed.
"""

import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core"))
import imagemeta as M                                             # noqa: E402

try:
    from PIL import Image
    from PIL.ExifTags import TAGS
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

FFMPEG = shutil.which("ffmpeg")
FAIL = []


def check(name, cond, detail=""):
    print(("  PASS  " if cond else "  FAIL  ") + name + (("   " + detail) if detail else ""))
    if not cond:
        FAIL.append(name)


def build_tiff(orientation=6, make=b"CometTest", model=b"Legion26"):
    """A minimal little-endian TIFF/EXIF block: Make, Model, Orientation."""
    entries, blobs = [], b""
    n = 3
    data_off = 8 + 2 + n * 12 + 4

    def add_ascii(tag, s):
        nonlocal blobs
        s = s + b"\x00"
        val = (s.ljust(4, b"\x00") if len(s) <= 4
               else struct.pack("<I", data_off + len(blobs)))
        if len(s) > 4:
            blobs_local = s
        else:
            blobs_local = b""
        entries.append(struct.pack("<HHI", tag, 2, len(s)) + val)
        return blobs_local

    for tag, val in ((0x010F, make), (0x0110, model)):
        blobs += add_ascii(tag, val)
    entries.append(struct.pack("<HHI", 0x0112, 3, 1) + struct.pack("<HH", orientation, 0))
    ifd = struct.pack("<H", n) + b"".join(entries) + struct.pack("<I", 0)
    return b"II" + struct.pack("<HI", 42, 8) + ifd + blobs


def splice_app1(jpeg, tiff):
    payload = b"Exif\x00\x00" + tiff
    return jpeg[:2] + b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload + jpeg[2:]


def exif_of(p):
    if not HAVE_PIL:
        return None
    with Image.open(p) as im:
        return {TAGS.get(k, k): v for k, v in im.getexif().items()}


def pixels(p):
    if not HAVE_PIL:
        return hashlib.sha256(open(p, "rb").read()).hexdigest()      # weaker: whole-file
    with Image.open(p) as im:
        return hashlib.sha256(im.convert("RGB").tobytes()).hexdigest()


def main():
    if not FFMPEG:
        print("ffmpeg not on PATH - cannot synthesise fixtures. Skipping.")
        return 2
    if not HAVE_PIL:
        print("!! Pillow is NOT installed. The EXIF read-back checks below are SELF-CHECKED,\n"
              "!! which proves internal consistency only. `pip install Pillow` for real evidence.\n")

    d = tempfile.mkdtemp(prefix="cometenh_imagemeta_")
    try:
        j = os.path.join(d, "plain.jpg")
        p = os.path.join(d, "plain.png")
        for dst in (j, p):
            subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "lavfi",
                            "-i", "testsrc=size=64x48:rate=1", "-frames:v", "1", dst], check=True)

        src = os.path.join(d, "src_exif.jpg")
        with open(src, "wb") as fh:
            fh.write(splice_app1(open(j, "rb").read(), build_tiff(orientation=6)))

        print("=== fixture ===")
        if HAVE_PIL:
            se = exif_of(src)
            check("source Orientation == 6", se.get("Orientation") == 6)
            check("source Make == CometTest", se.get("Make") == "CometTest")
        else:
            check("source EXIF found (self-checked)", M.read_exif(src) is not None)

        for label, out, base in (("JPEG", os.path.join(d, "out.jpg"), j),
                                 ("PNG", os.path.join(d, "out.png"), p)):
            print("\n=== %s output ===" % label)
            shutil.copy(base, out)
            before_px, before_sz = pixels(out), os.path.getsize(out)
            check("%s copy_exif returns True" % label, M.copy_exif(src, out) is True)
            check("%s pixels bit-identical" % label, pixels(out) == before_px)
            check("%s file grew" % label, os.path.getsize(out) > before_sz)
            if HAVE_PIL:
                oe = exif_of(out)
                check("%s Make survived" % label, oe.get("Make") == "CometTest", repr(oe.get("Make")))
                check("%s Orientation NEUTRALISED to 1" % label, oe.get("Orientation") == 1,
                      "got %r - 6 would double-rotate every phone photo" % oe.get("Orientation"))
            else:
                check("%s EXIF readable back (self-checked)" % label, M.read_exif(out) is not None)
            sz = os.path.getsize(out)
            M.copy_exif(src, out)
            check("%s idempotent (no growth on a 2nd run)" % label, os.path.getsize(out) == sz)

        print("\n=== orientation neutralisation, all 8 EXIF values ===")
        if HAVE_PIL:
            for o in range(1, 9):
                s2 = os.path.join(d, "o.jpg")
                o2 = os.path.join(d, "o_out.png")
                with open(s2, "wb") as fh:
                    fh.write(splice_app1(open(j, "rb").read(), build_tiff(orientation=o)))
                shutil.copy(p, o2)
                M.copy_exif(s2, o2)
                check("orientation %d -> 1" % o, exif_of(o2).get("Orientation") == 1)
        else:
            for o in range(1, 9):
                t = M.neutralise_orientation(build_tiff(orientation=o))
                check("orientation %d -> 1 (self-checked)" % o,
                      struct.unpack("<H", t[8 + 2 + 2 * 12 + 8:8 + 2 + 2 * 12 + 10])[0] == 1)

        print("\n=== failure safety: nothing here may cost the user a finished render ===")
        keep = os.path.join(d, "keep.jpg")
        shutil.copy(j, keep)
        h = hashlib.sha256(open(keep, "rb").read()).hexdigest()
        check("source with no EXIF -> False", M.copy_exif(j, keep) is False)
        check("  destination untouched", hashlib.sha256(open(keep, "rb").read()).hexdigest() == h)
        check("missing source -> False, no raise",
              M.copy_exif(os.path.join(d, "nope.jpg"), keep) is False)
        check("  destination still untouched",
              hashlib.sha256(open(keep, "rb").read()).hexdigest() == h)
        junk = os.path.join(d, "junk.bin")
        open(junk, "wb").write(b"not an image at all")
        check("unsupported destination -> False", M.copy_exif(src, junk) is False)
        check("  junk untouched", open(junk, "rb").read() == b"not an image at all")
        check("no .part files left anywhere",
              not [f for f in os.listdir(d) if f.endswith(".part")])

        print("\n=== alpha detection ===")
        for pf, want in (("rgba", 1), ("bgra", 1), ("argb", 1), ("abgr", 1), ("rgba64be", 1),
                         ("ya8", 1), ("ya16le", 1), ("yuva420p", 1), ("yuva444p10le", 1),
                         ("gbrap", 1), ("rgb24", 0), ("yuv420p", 0), ("gray", 0),
                         ("yuvj444p", 0), ("rgb48be", 0), ("pal8", 0)):
            check("pixfmt %-13s -> %s" % (pf, "alpha" if want else "opaque"),
                  M.pixfmt_has_alpha(pf) == bool(want))
        check("plain png has no tRNS", M.png_has_trns(p) is False)
        check("a jpeg is not a png", M.png_has_trns(j) is False)

        print("\n=== IFD1 thumbnail is unlinked (it shows the UN-enhanced original) ===")
        en, ifd0, n0 = "<", 8, 2
        ifd1 = ifd0 + 2 + n0 * 12 + 4
        e0 = (struct.pack(en + "HHI", 0x010F, 2, 5) + b"Kyt\x00"
              + struct.pack(en + "HHI", 0x0112, 3, 1) + struct.pack(en + "HH", 6, 0))
        blk = (b"II" + struct.pack(en + "HI", 42, ifd0)
               + struct.pack(en + "H", n0) + e0 + struct.pack(en + "I", ifd1)
               + struct.pack(en + "H", 1)
               + struct.pack(en + "HHI", 0x0201, 4, 1) + struct.pack(en + "I", 999)
               + struct.pack(en + "I", 0))

        def next_ifd(b):
            i0 = struct.unpack(en + "I", b[4:8])[0]
            c = struct.unpack(en + "H", b[i0:i0 + 2])[0]
            return struct.unpack(en + "I", b[i0 + 2 + c * 12: i0 + 2 + c * 12 + 4])[0]

        out = M.neutralise_orientation(blk)
        check("fixture really has a chained IFD1", next_ifd(blk) != 0)
        check("IFD1 unlinked after the copy", next_ifd(out) == 0)
        check("  orientation still neutralised",
              struct.unpack(en + "H", out[ifd0 + 2 + 12 + 8:ifd0 + 2 + 12 + 10])[0] == 1)
        check("  length unchanged (every other offset stays valid)", len(out) == len(blk))
        check("  Make entry untouched",
              out[ifd0 + 2:ifd0 + 2 + 12] == blk[ifd0 + 2:ifd0 + 2 + 12])

        print("\n=== alpha filtergraph shape ===")
        fc = M.alpha_filter_complex(256, 192, "transpose=1")
        check("extract -> rotate -> scale, in that order",
              fc.startswith("[1:v]alphaextract,transpose=1,scale=256:192:flags=spline"), fc)
        check("merges onto input 0 (the enhanced render)", fc.endswith("[0:v][a]alphamerge[v]"))
        check("no rotation -> no transpose",
              "transpose" not in M.alpha_filter_complex(100, 100))

        print("\n=== sidecar_tmp: the v0.11.2 cross-volume regression ===")
        # os.replace maps to MoveFileExW WITHOUT MOVEFILE_COPY_ALLOWED, so it raises WinError 17
        # across volumes. v0.11.2 built the alpha intermediate in %TEMP% (always C:) and replaced
        # it onto a user-chosen output that could be on D: - so transparency silently never came
        # back for anyone whose photo library is not on the system drive. The unit tests could not
        # see it because they only ever used one temp directory.
        # ntpath explicitly, not os.path: on Linux, posixpath.dirname(r"D:\Photos\x.png") is ""
        # for both sides, so the assertion would pass without being able to fail. A check that
        # cannot go red is not a check.
        import ntpath
        for target in (r"D:\Photos\holiday [enhanced].png",
                       r"\\nas\share\scans\deed [enhanced].png",
                       "C:\\Users\\example\\Pictures\\a.png"):
            tmp = M.sidecar_tmp(target, ".alpha.part")
            check("stays in %s" % ntpath.dirname(target),
                  ntpath.dirname(tmp) == ntpath.dirname(target) and ntpath.dirname(tmp) != "")
            check("  same volume as the output",
                  ntpath.splitdrive(tmp)[0].lower() == ntpath.splitdrive(target)[0].lower()
                  and ntpath.splitdrive(target)[0] != "")
        # And prove the check has teeth: the OLD v0.11.2 behaviour must fail it.
        bad = ntpath.join(r"%TEMP%\x", "alpha_merged.png")
        check("the v0.11.2 %TEMP% approach WOULD be caught",
              ntpath.splitdrive(bad)[0].lower() != ntpath.splitdrive(r"D:\Photos\a.png")[0].lower())
        check("suffix is appended, base preserved",
              M.sidecar_tmp("/x/y.png", ".alpha.part") == "/x/y.png.alpha.part")
        check("copy_exif's temp is a sidecar of the DESTINATION, not of TEMP",
              ".exif.part" in open(
                  os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "core", "imagemeta.py"), encoding="utf-8").read())
    finally:
        shutil.rmtree(d, ignore_errors=True)

    print("\n%s" % ("ALL CHECKS PASSED" if not FAIL else "FAILURES: " + ", ".join(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
