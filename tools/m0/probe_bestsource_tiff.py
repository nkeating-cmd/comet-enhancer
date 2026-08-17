#!/usr/bin/env python3
"""M0-B6 -- GO/NO-GO FOR OPTION 3.

Does BestSource open a 16-bit (rgb48le) TIFF written by this app's own ffmpeg args?

Why this exists: ARCHITECTURE.md picks Option 3, whose Pass A writes a "restoration master"
as a 16-bit TIFF and whose Pass B/B' read it back with core.bs.VideoSource. CLAUDE.md records
only PNG->RGB24 and JPEG->YUV420P8 as verified, and explicitly "no imwri". Nobody established
that BestSource can open a TIFF at all. If it cannot, Option 3 is void.

Runs against the REAL installed AI pack. Needs no model download and no GPU inference --
it is a demux/decode question, not an inference one.

Exit codes:
  0  BestSource opened the 16-bit TIFF and reported a sane format  -> Option 3 survives
  1  BestSource could not open it                                  -> Option 3 is VOID
  2  the probe could not run (missing pack, missing ffmpeg)        -> NOT a pass
"""
import json
import os
import re
import subprocess
import sys
import tempfile

AI_DIR = os.path.join(os.environ.get("APPDATA", ""), "CometEnhancer", "bin", "vs")
VSPIPE = os.path.join(AI_DIR, "lib", "site-packages", "vapoursynth", "vspipe.exe")
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

PREAMBLE = r'''
import glob, os, sys
import vapoursynth as vs
core = vs.core
AID = r"{AIDIR}"
for _p in [AID + r"\vsort.dll", AID + r"\vsov.dll", AID + r"\vsncnn.dll",
           AID + r"\vapoursynth64\plugins\BestSource.dll"]:
    try:
        if os.path.isfile(_p):
            core.std.LoadPlugin(_p)
    except Exception:
        pass
for _p in glob.glob(os.path.join(AID, "vapoursynth64", "plugins", "*.dll")):
    try:
        core.std.LoadPlugin(_p)
    except Exception:
        pass
'''

VPY = PREAMBLE + r'''
clip = core.bs.VideoSource(r"{SRC}")
clip.set_output()
'''


def find_ffmpeg():
    """Prefer the exact binary the app has cached; fall back to PATH."""
    cache = os.path.join(os.environ.get("APPDATA", ""), "CometEnhancer", "gpu_cache.json")
    for p in (cache, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  "..", "..", "gpu_cache.json")):
        try:
            with open(p, "r", encoding="utf-8") as fh:
                cached = json.load(fh).get("_ffmpeg")
            if cached and os.path.isfile(cached):
                return cached
        except Exception:
            pass
    from shutil import which
    return which("ffmpeg")


def make_tiff(ffmpeg, path, pix_fmt):
    """Write a one-frame TIFF using the app's own _image_out_args recipe."""
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
           "-f", "lavfi", "-i", "testsrc2=size=64x48:rate=1", "-frames:v", "1",
           "-c:v", "tiff", "-pix_fmt", pix_fmt, path]
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, creationflags=NO_WINDOW, timeout=120)
    return r.returncode, (r.stderr or "").strip()


def vspipe_info(src):
    """core.bs.VideoSource(src) then --info. Returns (rc, stdout, stderr)."""
    fd, vpy = tempfile.mkstemp(suffix=".vpy", prefix="ce_m0_")
    os.close(fd)
    with open(vpy, "w", encoding="utf-8") as fh:
        fh.write(VPY.replace("{AIDIR}", AI_DIR).replace("{SRC}", src))
    try:
        r = subprocess.run([VSPIPE, "--info", vpy, "-"], stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, creationflags=NO_WINDOW,
                           timeout=300)
        return r.returncode, (r.stdout or ""), (r.stderr or "")
    finally:
        try:
            os.unlink(vpy)
        except OSError:
            pass


def main():
    print("M0-B6  BestSource / 16-bit TIFF probe")
    print("AI_DIR :", AI_DIR)
    print("vspipe :", VSPIPE)
    if not os.path.isfile(VSPIPE):
        print("RESULT: INCONCLUSIVE - vspipe.exe not found. The AI pack is not installed here.")
        return 2
    ffmpeg = find_ffmpeg()
    print("ffmpeg :", ffmpeg)
    if not ffmpeg:
        print("RESULT: INCONCLUSIVE - no ffmpeg.")
        return 2

    tmp = tempfile.mkdtemp(prefix="ce_m0_tiff_")
    results = {}
    for label, pf in (("16-bit", "rgb48le"), ("8-bit", "rgb24")):
        path = os.path.join(tmp, "master_%s.tiff" % pf)
        rc, err = make_tiff(ffmpeg, path, pf)
        if rc != 0 or not os.path.isfile(path):
            print("  [%s] ffmpeg could not WRITE %s: %s" % (label, pf, err[:200]))
            results[pf] = ("write-failed", None)
            continue
        size = os.path.getsize(path)
        rc, out, err = vspipe_info(path)
        blob = out + "\n" + err
        fmt = None
        m = re.search(r"Format Name:\s*(\S+)", blob)
        if m:
            fmt = m.group(1)
        ok = rc == 0 and fmt is not None
        print("  [%s] %s  wrote %d B  ->  vspipe rc=%s  format=%s"
              % (label, pf, size, rc, fmt or "-"))
        if not ok:
            first = [l for l in blob.splitlines() if l.strip()][:4]
            for l in first:
                print("        | " + l[:160])
        results[pf] = ("ok" if ok else "open-failed", fmt)

    deep_state, deep_fmt = results.get("rgb48le", ("write-failed", None))
    flat_state, flat_fmt = results.get("rgb24", ("write-failed", None))

    print()
    if deep_state == "ok":
        print("RESULT: PASS - BestSource opened the 16-bit TIFF as %s." % deep_fmt)
        print("        Option 3's restoration master is viable on this machine.")
        if deep_fmt and "48" not in str(deep_fmt) and "16" not in str(deep_fmt):
            print("        WARNING: it opened, but the reported format does not look 16-bit.")
            print("        Check the depth before trusting the master to carry >8 bits.")
        return 0
    if flat_state == "ok":
        print("RESULT: FAIL - BestSource opened the 8-bit TIFF (%s) but NOT the 16-bit one."
              % flat_fmt)
    else:
        print("RESULT: FAIL - BestSource could not open a TIFF at all.")
    print("        OPTION 3 IS VOID as specified. Fall back to a PNG master (rgb48be, which")
    print("        _image_out_args already emits for deep sources) or to Option 1.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
