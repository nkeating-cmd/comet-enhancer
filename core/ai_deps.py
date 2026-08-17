"""Comet Enhancer - AI stack installer (Phase 2).

Downloads into <DATA_DIR>/bin/vs/ :
  - VapourSynth portable wheel + an embedded CPython 3.12 (-> a working vspipe.exe)
  - vs-mlrt generic-gpu bundle (ORT DirectML backend - any modern GPU, no engine build)
  - vs-mlrt model pack (DPIR, RealESRGANv2/v3, cugan, RIFE...)
  - BestSource source plugin (frame-exact loading -> exact range renders)
~1.8 GB total, one-off. 7z archives handled via the official standalone 7zr.exe.

R76 note: VapourSynth's "portable" zip ships ONLY a wheel + .bat launchers - no python
and no compiled vspipe.exe. We complete the install the documented way: drop an embedded
CPython 3.12 at the root (python.exe + python3.dll => VapourSynth "implicit config") and
install the wheel's package into lib/site-packages, which carries the real vspipe.exe.
"""

import glob
import json
import os
import shutil
import subprocess
import urllib.request
import zipfile

import enhance_core as core

AI_DIR = os.path.join(core.DATA_DIR, "bin", "vs")
SEVENZR = os.path.join(core.DATA_DIR, "bin", "7zr.exe")
# Every HTTP request this module makes advertises the app version. It read "CometEnhancer/0.3"
# for eight minor releases - harmless in itself, but it is version drift of exactly the kind that
# has already bitten this project (installer.iss shipping a stale number).
#
# PUSHED in by app.py rather than read from app.py: ai_deps cannot import app (app imports it),
# and parsing app.py off disk would return the fallback in a FROZEN build - which is the only
# build that ever makes these requests. The dict is mutated in place so the many modules holding
# a reference to UA all see the update.
UA = {"User-Agent": "CometEnhancer/0"}


def set_version(v):
    """Called once by app.py at startup so UA reports the real version."""
    if v:
        UA["User-Agent"] = "CometEnhancer/" + str(v)
# cp312-abi3 wheel needs CPython 3.12; the embeddable provides python.exe + python3.dll +
# python312.dll + stdlib zip, which is exactly what VapourSynth's implicit-config expects.
PY_EMBED_URL = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"

STEPS = [
    ("VapourSynth portable", "vapoursynth/vapoursynth", r"VapourSynth64-Portable-.*\.zip", "vs_portable.zip"),
    ("vs-mlrt GPU bundle (~880 MB)", "AmusementClub/vs-mlrt", r"vsmlrt-windows-x64-generic-gpu\..*\.7z", "vsmlrt.7z"),
    ("AI models (~850 MB)", "AmusementClub/vs-mlrt", r"models\..*\.7z", "models.7z"),
    ("BestSource plugin", "vapoursynth/bestsource", r"BestSource-R\d+\.7z", "bestsource.7z"),
]


def _plugins_dir():
    return os.path.join(AI_DIR, "vapoursynth64", "plugins")


def _site_packages():
    return os.path.join(AI_DIR, "lib", "site-packages")


def vspipe_path():
    """The real native vspipe.exe (from the wheel), not pip's bin/ console shim."""
    cands = [
        os.path.join(_site_packages(), "vapoursynth", "vspipe.exe"),
        os.path.join(AI_DIR, "Lib", "site-packages", "vapoursynth", "vspipe.exe"),
        os.path.join(AI_DIR, "VSPipe.exe"),
        os.path.join(AI_DIR, "vspipe.exe"),
    ]
    for p in cands:
        if os.path.isfile(p):
            return p
    hits = glob.glob(os.path.join(AI_DIR, "**", "vapoursynth", "vspipe.exe"), recursive=True)
    return hits[0] if hits else None


def ai_ready():
    return bool(vspipe_path() and os.path.isdir(os.path.join(_plugins_dir(), "models")))


def _resolve_asset(repo, pattern):
    """Newest release asset whose name fully matches `pattern`.

    Scans recent releases (not just `releases/latest`) because a freshly-tagged
    'latest' can ship with NO matching asset yet - e.g. BestSource R18 was published
    with zero binaries, while R17 carries BestSource-R17.7z. Stable releases are
    tried first; pre-releases only as a fallback. Drafts are skipped.
    """
    import re
    rx = re.compile(pattern)
    req = urllib.request.Request(
        "https://api.github.com/repos/%s/releases?per_page=20" % repo, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        rels = json.load(r)
    for allow_pre in (False, True):
        for rel in rels:
            if rel.get("draft") or (rel.get("prerelease") and not allow_pre):
                continue
            for a in rel.get("assets", []):
                if rx.fullmatch(a["name"]):
                    return a["browser_download_url"], a["size"]
    raise RuntimeError("No asset matching %s in the latest %d releases of %s "
                       "(the project may have renamed its downloads)."
                       % (pattern, len(rels), repo))


def _download(url, dest, label, progress, total=0):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as fh:
        total = total or int(r.headers.get("Content-Length") or 0)
        got = 0
        while True:
            chunk = r.read(1024 * 512)
            if not chunk:
                break
            fh.write(chunk)
            got += len(chunk)
            if total:
                progress("Downloading %s  %d / %d MB" % (label, got / 1e6, total / 1e6),
                         got / total * 100.0)
    core.log("ai_deps downloaded:", dest, os.path.getsize(dest))


# Live-action upscaler: 2xLiveActionV1_SPAN by jcj83429 (OpenModelDB, CC-BY-NC-SA-4.0) -
# a fast SPAN model trained for real film/video (compression, deblur, dehalo). ~1.7 MB ONNX,
# fetched on first use (not bundled, to respect the licence).
LIVEACTION_URL = ("https://github.com/jcj83429/upscaling/raw/"
                  "f73a3a02874360ec6ced18f8bdd8e43b5d7bba57/2xLiveActionV1_SPAN/"
                  "2xLiveActionV1_SPAN_490000.onnx")


def ensure_liveaction_model(progress=None):
    """Download the live-action SPAN ONNX on first use; return its path."""
    dest_dir = os.path.join(AI_DIR, "vapoursynth64", "plugins", "models", "liveaction")
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "2xLiveActionV1_SPAN.onnx")
    if os.path.isfile(dest) and os.path.getsize(dest) > 1_000_000:
        return dest
    if progress:
        progress("Fetching the live-action model (one-off ~1.7 MB)", 0)
    _download(LIVEACTION_URL, dest, "live-action model", progress or (lambda *a, **k: None))
    return dest


# ---- photo models (Images mode) ------------------------------------------------
# Stills need a photo-trained upscaler, not the live-action/video SPAN. Both picks are
# DAT-arch, 4x, permissively licensed (CC-BY-4.0 - verified against OpenModelDB's own
# model JSON, 2026-07-16) and ship a real ONNX export, so they drop straight into the
# proven vs-mlrt inference() call. Fetched on first use like every other model here -
# nothing is bundled in the installer.
#
# URLs verified on-host 2026-07-16 (Invoke-WebRequest -Method Head -> 200, exact sizes):
#   4xRealWebPhoto_v4_dat2_fp32_opset17.onnx  48,760,847 B
#   4xNomos2_hq_dat2_fp32.onnx                52,855,546 B
PHOTO_MODELS = {
    # kind: (filename, url, min_bytes, human label, scale)
    "photo": (
        "4xRealWebPhoto_v4_dat2.onnx",
        "https://github.com/Phhofm/models/releases/download/4xRealWebPhoto_v4_dat2/"
        "4xRealWebPhoto_v4_dat2_fp32_opset17.onnx",
        40_000_000,
        "photo model (4xRealWebPhoto v4, ~49 MB)",
        4,
    ),
    "scan": (
        "4xNomos2_hq_dat2.onnx",
        "https://github.com/Phhofm/models/releases/download/4xNomos2_hq_dat2/"
        "4xNomos2_hq_dat2_fp32.onnx",
        45_000_000,
        "clean-scan model (4xNomos2 hq, ~53 MB)",
        4,
    ),
}


def photo_model_path(kind):
    """Where a photo model lives once fetched (no network, no side effects)."""
    spec = PHOTO_MODELS.get(kind)
    if not spec:
        return None
    return os.path.join(AI_DIR, "vapoursynth64", "plugins", "models", "photo", spec[0])


def photo_model_ready(kind):
    p = photo_model_path(kind)
    spec = PHOTO_MODELS.get(kind)
    return bool(p and spec and os.path.isfile(p) and os.path.getsize(p) >= spec[2])


def ensure_photo_model(kind, progress=None):
    """Download the photo/scan ONNX on first use; return its path.

    'general'/'anime' are NOT handled here - they map to vsmlrt's own bundled
    RealESRGANv2/CUGAN wrappers (already in the model pack), and 'custom' uses the
    existing custom-ONNX folder. Only 'photo' and 'scan' need a fetch.
    """
    spec = PHOTO_MODELS.get(kind)
    if not spec:
        raise RuntimeError("No photo model named %r (expected one of: %s)."
                           % (kind, ", ".join(sorted(PHOTO_MODELS))))
    fname, url, min_bytes, label, _scale = spec
    dest_dir = os.path.join(AI_DIR, "vapoursynth64", "plugins", "models", "photo")
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, fname)
    if os.path.isfile(dest) and os.path.getsize(dest) >= min_bytes:
        return dest
    # A truncated/aborted earlier download would fail the size check above; drop it so we
    # re-fetch cleanly rather than handing vs-mlrt a corrupt ONNX (which surfaces as an
    # opaque 'invalid data on pipe:0' from ffmpeg, exactly the v0.6.3 failure mode).
    if os.path.isfile(dest):
        core.log("photo model too small (%d B), re-fetching:" % os.path.getsize(dest), dest)
        try:
            os.remove(dest)
        except OSError:
            pass
    if progress:
        progress("Fetching the %s - one-off" % label, 0)
    part = dest + ".part"
    _download(url, part, label, progress or (lambda *a, **k: None))
    got = os.path.getsize(part)
    if got < min_bytes:
        try:
            os.remove(part)
        except OSError:
            pass
        raise RuntimeError("Downloaded %s looks truncated (%d bytes) - check the connection "
                           "and try again." % (label, got))
    os.replace(part, dest)          # atomic-ish: never leave a half file at the real path
    core.log("photo model ready:", dest, os.path.getsize(dest))
    return dest


def _ensure_7zr(progress):
    if os.path.isfile(SEVENZR):
        return
    os.makedirs(os.path.dirname(SEVENZR), exist_ok=True)
    progress("Fetching 7zr.exe (7-Zip extractor)", 0)
    _download("https://www.7-zip.org/a/7zr.exe", SEVENZR, "7zr.exe", progress)


def _assert_7z_safe(arc, dest, label):
    """Refuse to extract an archive whose entries escape the destination directory.

    "Zip Slip": an entry named `..\\..\\Windows\\System32\\x.dll` or `C:\\...` writes outside
    the destination. Python's zipfile.extractall sanitises member paths itself (it drops
    '..' components), so the .zip route was already covered - but 7zr is an external binary
    and we had simply been trusting it. Two of the four archives here extract STRAIGHT into
    the AI root and the VapourSynth plugins directory, i.e. into folders whose DLLs are then
    loaded and executed. That is the one place this cannot be left to trust.

    Listing reads only the archive headers, so this is cheap even on the 1.7 GB model pack.
    """
    r = subprocess.run([SEVENZR, "l", "-ba", "-slt", arc],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       creationflags=core.NO_WINDOW, timeout=300)
    if r.returncode != 0:
        raise RuntimeError("Could not list %s before extracting: %s"
                           % (label, (r.stderr or "")[-200:]))
    root = os.path.abspath(dest)
    for line in (r.stdout or "").splitlines():
        if not line.startswith("Path = "):
            continue
        name = line[7:].strip()
        if not name:
            continue
        # Reject absolute paths and drive letters outright - a well-formed archive has none.
        if name.startswith(("/", "\\")) or (len(name) > 1 and name[1] == ":"):
            raise RuntimeError("%s contains an absolute path (%r) and was not extracted. "
                               "This archive is not safe." % (label, name[:120]))
        target = os.path.abspath(os.path.join(root, name.replace("\\", os.sep)))
        if target != root and not target.startswith(root + os.sep):
            raise RuntimeError("%s contains an entry that escapes the destination (%r) and "
                               "was not extracted. This archive is not safe."
                               % (label, name[:120]))


def _extract_7z(arc, dest, label, progress):
    _assert_7z_safe(arc, dest, label)
    progress("Extracting %s (this can take a few minutes)" % label, -1)
    r = subprocess.run([SEVENZR, "x", "-y", "-o" + dest, arc],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       creationflags=core.NO_WINDOW, timeout=1800)
    if r.returncode != 0:
        raise RuntimeError("7z extract failed for %s: %s" % (label, (r.stderr or "")[-200:]))


def _step_done(fname):
    """True if a step's extracted output is already on disk (resume without re-downloading)."""
    pd = _plugins_dir()
    return {
        "vs_portable.zip": os.path.isdir(os.path.join(AI_DIR, "wheel")),
        "vsmlrt.7z": os.path.isfile(os.path.join(AI_DIR, "vsort.dll")),
        "models.7z": os.path.isdir(os.path.join(pd, "models")),
        "bestsource.7z": os.path.isfile(os.path.join(pd, "BestSource.dll")),
    }.get(fname, False)


def _extract_step(fname, arc, label, progress):
    if fname.endswith(".zip"):
        progress("Extracting " + label, -1)
        with zipfile.ZipFile(arc) as z:
            z.extractall(AI_DIR)
    elif fname == "bestsource.7z":
        bs = os.path.join(os.path.dirname(arc), "bs")
        _extract_7z(arc, bs, label, progress)
        pdir = _plugins_dir()
        os.makedirs(pdir, exist_ok=True)
        # Copy every .dll from the archive. R17 ships a single statically-linked
        # BestSource.dll; copy-all stays correct if a future build bundles ffmpeg deps.
        for root, _, files in os.walk(bs):
            for f in files:
                if f.lower().endswith(".dll"):
                    shutil.copy2(os.path.join(root, f), os.path.join(pdir, f))
    elif fname == "models.7z":
        _extract_7z(arc, _plugins_dir(), label, progress)
    else:
        _extract_7z(arc, AI_DIR, label, progress)


def _patch_pth():
    """Enable site-packages + site import on the embeddable so vspipe/python find the
    installed vapoursynth package."""
    for p in glob.glob(os.path.join(AI_DIR, "python3*._pth")):
        try:
            lines = open(p, encoding="utf-8").read().splitlines()
        except Exception:
            continue
        out, has_site, has_lib = [], False, False
        for ln in lines:
            s = ln.strip().lower()
            if s in ("import site", "#import site", "# import site"):
                out.append("import site")
                has_site = True
                continue
            if s in ("lib\\site-packages", "lib/site-packages"):
                has_lib = True
            out.append(ln)
        if not has_lib:
            out.append("lib\\site-packages")
        if not has_site:
            out.append("import site")
        try:
            open(p, "w", encoding="utf-8").write("\n".join(out) + "\n")
        except Exception as e:
            core.log("pth patch failed:", repr(e))


def _finalize_vapoursynth(progress):
    """Turn the R76 'portable' bundle (wheel + .bat only) into a runnable vspipe.exe by
    laying down an embedded CPython 3.12 and installing the wheel package.

    Proven offline (2026-06-13): with python.exe + python3.dll at the root and the wheel's
    vapoursynth/ package in lib/site-packages, `vspipe.exe --version` returns 'Core R76'.
    """
    if vspipe_path():
        core.log("vspipe already present, skipping finalize")
        return
    # 1. embedded python at the AI root (=> VapourSynth implicit config)
    tmp = core.make_temp()
    try:
        emb = os.path.join(tmp, "py-embed.zip")
        progress("Setting up embedded Python runtime", 0)
        _download(PY_EMBED_URL, emb, "Python runtime", progress)
        with zipfile.ZipFile(emb) as z:
            z.extractall(AI_DIR)
    finally:
        core.drop_temp(tmp)
    # 2. make site-packages importable by the embeddable
    _patch_pth()
    # 3. install the wheel package (a wheel is a zip; copy out the vapoursynth/ tree)
    sp = _site_packages()
    os.makedirs(sp, exist_ok=True)
    wheels = glob.glob(os.path.join(AI_DIR, "wheel", "vapoursynth-*.whl"))
    if not wheels:
        raise RuntimeError("VapourSynth wheel missing from the portable bundle.")
    progress("Installing VapourSynth runtime", -1)
    with zipfile.ZipFile(wheels[0]) as z:
        for n in z.namelist():
            if n.startswith("vapoursynth/") and not n.endswith("/"):
                z.extract(n, sp)
    # 3b. Copy the python runtime DLLs next to vspipe.exe so it always loads them from its
    #     own directory (proven: python312.dll beside vspipe.exe satisfies the loader),
    #     independent of PATH. Implicit config (python.exe+python3.dll at root) still drives
    #     VSScript's choice of interpreter.
    vsdir = os.path.join(sp, "vapoursynth")
    for dll in ("python3.dll", "python312.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
        src = os.path.join(AI_DIR, dll)
        if os.path.isfile(src) and os.path.isdir(vsdir):
            try:
                shutil.copy2(src, os.path.join(vsdir, dll))
            except OSError:
                pass
    # 4. belt-and-braces: record python location for VSScript. Implicit config (step 1)
    #    usually makes this a no-op ("No configuration needed!"); harmless either way.
    py = os.path.join(AI_DIR, "python.exe")
    if os.path.isfile(py):
        try:
            cr = subprocess.run([py, "-m", "vapoursynth", "config"],
                                capture_output=True, text=True, stdin=subprocess.DEVNULL,
                                creationflags=core.NO_WINDOW, timeout=120)
            core.log("vapoursynth config rc=", cr.returncode, (cr.stdout or cr.stderr or "")[:200])
        except Exception as e:
            core.log("vapoursynth config skipped:", repr(e))


def install_ai(progress):
    """progress(text, pct) callback. Long; run on a worker thread."""
    os.makedirs(AI_DIR, exist_ok=True)
    _ensure_7zr(progress)
    # Resolve + download + extract each step, SKIPPING any whose output already exists, so a
    # re-run after a later-stage failure doesn't re-pull ~1.8 GB (the big files stay on disk).
    progress("Checking what's already installed...", 0)
    pending = [(l, r, p, f) for (l, r, p, f) in STEPS if not _step_done(f)]
    for _l, _r, _p, f in STEPS:
        if _step_done(f):
            core.log("ai_deps already present, skipping download:", f)
    plan = []
    for label, repo, pattern, fname in pending:
        url, size = _resolve_asset(repo, pattern)
        plan.append((label, fname, url, size))
        core.log("ai_deps resolved:", label, "->", url, "(%s bytes)" % size)
    tmp = core.make_temp()
    try:
        for label, fname, url, size in plan:
            arc = os.path.join(tmp, fname)
            progress("Downloading " + label, 0)
            _download(url, arc, label, progress, size)
            _extract_step(fname, arc, label, progress)
            try:
                os.remove(arc)
            except OSError:
                pass
        # R76 portable needs the embedded-python + wheel finalize to yield vspipe.exe
        _finalize_vapoursynth(progress)
        if not vspipe_path():
            raise RuntimeError("Install finished but vspipe.exe still not found - see enhancer.log")
        r = subprocess.run([vspipe_path(), "--version"], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, creationflags=core.NO_WINDOW, timeout=60)
        core.log("vspipe --version rc=", r.returncode, (r.stdout or r.stderr or "")[:200])
        if r.returncode != 0:
            raise RuntimeError("vspipe failed to run: " + (r.stderr or "")[-200:])
        progress("AI pack installed.", 100)
        return True
    finally:
        core.drop_temp(tmp)


# ---- restoration pack (Tier 2: classical VapourSynth plugins) -------------------
# Windows x64 binaries: MVTools/DeScratch/DotKill ship as PyPI wheels (the GitHub release
# pages are source-only); RemoveDirt ships a .7z on GitHub. We extract each plugin DLL into
# the VapourSynth plugins dir; the .vpy LoadPlugins everything there by glob.
RESTORE_PYPI = [
    ("MVTools (MC-denoise / gate-weave)", "vapoursynth-mvtools"),
    ("DeScratch (line-scratch removal)", "vapoursynth-descratch"),
    ("DotKill (dot-crawl / rainbow)", "vapoursynth-dotkill"),
]
REMOVEDIRT = ("RemoveDirt (dust / dirt)", "pinterf/RemoveDirt", r"RemoveDirt-[\d.]+\.7z", "removedirt.7z")


def restoration_ready():
    """True once the four restoration plugin DLLs are present in the plugins dir."""
    pd = _plugins_dir()
    if not os.path.isdir(pd):
        return False
    names = " ".join(os.listdir(pd)).lower()
    return all(k in names for k in ("mvtools", "descratch", "dotkill", "removedirt"))


def _pypi_win_wheel(pkg):
    """(url, filename) of the current version's win_amd64 wheel for a PyPI package."""
    req = urllib.request.Request("https://pypi.org/pypi/%s/json" % pkg, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    cur = (data.get("info") or {}).get("version")
    candidates = list(data.get("releases", {}).get(cur, []))
    if not candidates:                       # fall back to scanning every release
        for files in data.get("releases", {}).values():
            candidates.extend(files)
    for f in candidates:
        n = f.get("filename", "")
        if n.endswith("win_amd64.whl") and not f.get("yanked"):
            return f["url"], n
    raise RuntimeError("No win_amd64 wheel for %s on PyPI." % pkg)


def _extract_wheel_dlls(whl, dest):
    """A wheel is a zip; copy every .dll it contains into dest (plugin + any bundled runtime)."""
    n = 0
    with zipfile.ZipFile(whl) as z:
        for name in z.namelist():
            if name.lower().endswith(".dll"):
                with open(os.path.join(dest, os.path.basename(name)), "wb") as fh:
                    fh.write(z.read(name))
                n += 1
    return n


def install_restoration_pack(progress):
    """progress(text, pct). Fetch the classical restoration plugins into the plugins dir.
    Long-ish (~10-15 MB total); run on a worker thread."""
    pd = _plugins_dir()
    os.makedirs(pd, exist_ok=True)
    tmp = core.make_temp()
    try:
        total = len(RESTORE_PYPI) + 1
        for i, (label, pkg) in enumerate(RESTORE_PYPI):
            progress("Resolving " + label, i / total * 100.0)
            url, fname = _pypi_win_wheel(pkg)
            whl = os.path.join(tmp, fname)
            _download(url, whl, label, progress)
            got = _extract_wheel_dlls(whl, pd)
            core.log("restoration: %s -> %d dll(s)" % (pkg, got))
            if got == 0:
                raise RuntimeError("No DLL found inside the %s wheel." % pkg)
        # RemoveDirt: GitHub .7z (x64 DLL inside; prefer a path containing '64')
        progress("Resolving " + REMOVEDIRT[0], (total - 1) / total * 100.0)
        _ensure_7zr(progress)
        url, size = _resolve_asset(REMOVEDIRT[1], REMOVEDIRT[2])
        arc = os.path.join(tmp, REMOVEDIRT[3])
        _download(url, arc, REMOVEDIRT[0], progress, size)
        rd = os.path.join(tmp, "rd")
        _extract_7z(arc, rd, REMOVEDIRT[0], progress)
        dlls = [os.path.join(root, f) for root, _, files in os.walk(rd)
                for f in files if f.lower().endswith(".dll")]
        x64 = [d for d in dlls if "64" in d.lower()]
        for d in (x64 or dlls):
            shutil.copy2(d, os.path.join(pd, os.path.basename(d)))
        if not restoration_ready():
            raise RuntimeError("Restoration pack incomplete after install - see enhancer.log.")
        progress("Restoration pack installed.", 100)
        return True
    finally:
        core.drop_temp(tmp)
