"""Comet Enhancer - engine core (Phase 1: ffmpeg path).

Lifted/adapted from comet-downloader host 1.12.0 (donor source; was a sibling of this
project under "Chrome Extension" before Comet Enhancer was spun out to its own project).
Native messaging replaced by a callbacks object; temp prefix is cometenh2_ so the
downloader's sweeper can never touch our work dirs (and vice versa).

Every render is a RANGE render: render(path, opts, start, dur) - the 30 s preview
and the full run are the same code path (dur=None means "to the end").
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import glob
import datetime

try:
    from . import imagemeta
except ImportError:                                # dev runs that import core/ as a flat dir
    import imagemeta

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Windows refuses a path at or beyond MAX_PATH (260) unless long paths are enabled AND the
# binary opts in via its manifest - ffmpeg and vspipe do not. 250 leaves headroom for the
# " [enhanced]" suffix and the " (2)" collision counter that _unique_path may append.
MAX_OUT_PATH = 250


def _data_dir():
    """Writable data home. Frozen (installed) builds must NOT write next to the
    exe (Program Files) - use %APPDATA%\\CometEnhancer. Dev runs keep files in
    the project folder, as before."""
    if getattr(sys, "frozen", False):
        d = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "CometEnhancer")
    else:
        d = APP_DIR
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        d = tempfile.gettempdir()
    return d


DATA_DIR = _data_dir()
LOG_PATH = os.path.join(DATA_DIR, "enhancer.log")
GPU_CACHE = os.path.join(DATA_DIR, "gpu_cache.json")
TEMP_PREFIX = "cometenh2_"          # MUST differ from the downloader's prefixes
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

_log_lock = threading.Lock()
_cancel = threading.Event()
_live_procs = set()
_proc_lock = threading.Lock()
_active_dirs = set()                # live temp dirs; heartbeat keeps mtimes fresh
_active_lock = threading.Lock()
HAS_LIBPLACEBO = None


# ---- logging ----------------------------------------------------------------
def log(*parts):
    with _log_lock:
        try:
            if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > 2_000_000:
                open(LOG_PATH, "w").close()
        except Exception:
            pass
        try:
            ts = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
            with open(LOG_PATH, "a", encoding="utf-8") as fh:
                fh.write(ts + " " + " ".join(str(p) for p in parts) + "\n")
        except Exception:
            pass


# ---- small utils ------------------------------------------------------------
def mmss(seconds):
    try:
        s = int(seconds)
    except Exception:
        return "0:00"
    if s < 0:
        s = 0
    if s < 3600:
        return "%d:%02d" % (s // 60, s % 60)
    return "%d:%02d:%02d" % (s // 3600, (s % 3600) // 60, s % 60)


def sanitize(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name or "").strip()
    return (name or "video")[:120]


# GPU out-of-memory tokens, shared by the video and image failure paths so they cannot drift
# apart again. d3d12/dxgi are the DirectML ones - this app has no CUDA path at all.
_OOM_TOKENS = ("out of memory", "outofmemory", "failed to allocate",
               "device memory", "insufficient", "d3d12", "dxgi")


def check_out_path(outfile, callbacks=None):
    """Fail fast on a path Windows cannot write, instead of after a 13-minute render.

    ffmpeg and vspipe are not long-path-aware, so a destination at or beyond MAX_PATH dies
    with a bare `WinError 3 / No such file or directory` from deep inside the pipeline - a
    message that points at the wrong thing entirely. Batch mode makes this reachable in
    normal use: it writes to `<source>\\enhanced\\`, so a deep OneDrive tree plus a long
    camera filename plus the " [enhanced]" suffix adds up quickly.
    Raises RuntimeError with something the user can act on.
    """
    full = os.path.abspath(outfile)
    if sys.platform == "win32" and len(full) >= MAX_OUT_PATH:
        raise RuntimeError(
            "The output path is too long for Windows (%d characters; the limit is %d).\n"
            "Choose a shorter output folder, or shorten the source filename.\n%s"
            % (len(full), MAX_OUT_PATH, full))
    if callbacks is not None and len(full) >= MAX_OUT_PATH - 30:
        try:
            callbacks.warn("Heads-up: the output path is %d characters, close to the Windows "
                           "limit of %d. A slightly longer filename would fail."
                           % (len(full), MAX_OUT_PATH))
        except Exception:
            pass
    return full


def _unique_path(path):
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 2
    while os.path.exists("%s (%d)%s" % (base, i, ext)):
        i += 1
    return "%s (%d)%s" % (base, i, ext)


# ---- tool discovery (same pattern as the downloader) ------------------------
def _candidates(names):
    found = []
    la = os.environ.get("LOCALAPPDATA", "")
    home = os.path.expanduser("~")
    dirs = [
        os.path.join(APP_DIR, "bin"),
        os.path.join(os.path.dirname(sys.executable), "bin"),   # frozen: next to exe
        os.path.join(DATA_DIR, "bin"),                          # installed deps (Phase 2)
        os.path.join(la, "Microsoft", "WinGet", "Links") if la else "",
        os.path.join(sys.prefix, "Scripts"),
        os.path.join(home, "scoop", "shims"),
    ]
    for d in dirs:
        if not d:
            continue
        for n in names:
            for ext in ("", ".exe", ".cmd", ".bat"):
                p = os.path.join(d, n + ext)
                if os.path.isfile(p):
                    found.append(p)
    for n in names:
        w = shutil.which(n)
        if w:
            found.append(w)
    if not found and sys.platform == "win32" and la:
        for n in names:
            found += glob.glob(os.path.join(la, "Microsoft", "WinGet", "Packages",
                                            "*", "**", n + ".exe"), recursive=True)
    seen, out = set(), []
    for f in found:
        if f and f not in seen and os.path.isfile(f):
            seen.add(f)
            out.append(f)
    return out


def _first(names):
    c = _candidates(names)
    return c[0] if c else None


FFMPEG = _first(["ffmpeg"])
FFPROBE = _first(["ffprobe"])
VSPIPE = _first(["vspipe"])         # Phase 2 (AI path); absent in Phase 1


def _ffmpeg_has_filter(name):
    if not FFMPEG:
        return False
    try:
        r = subprocess.run([FFMPEG, "-hide_banner", "-filters"],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           creationflags=NO_WINDOW, timeout=30)
        return (" " + name + " ") in (r.stdout or "")
    except Exception:
        return False


def libplacebo_ok():
    global HAS_LIBPLACEBO
    if HAS_LIBPLACEBO is None:
        HAS_LIBPLACEBO = _ffmpeg_has_filter("libplacebo")
    return HAS_LIBPLACEBO


_FILTER_CACHE = {}


def has_filter(name):
    """Cached check that this ffmpeg exposes a given filter. Used to gate the optional
    restoration filters (deflicker / normalize / afftdn) so a build lacking one just
    skips it rather than failing the whole render."""
    if name not in _FILTER_CACHE:
        _FILTER_CACHE[name] = _ffmpeg_has_filter(name)
    return _FILTER_CACHE[name]


def _ai_active(opts):
    """True if the render must go through the VapourSynth path - i.e. any neural stage OR any
    Tier-2 restoration filter (RemoveDirt/DeScratch/MVTools/DotKill) is selected. These all run
    in the .vpy; only the ffmpeg-domain clean-up stays on the ffmpeg side."""
    return bool(
        (opts.get("aiUpscale") or "off") != "off"
        or (opts.get("aiDpir") or "off") != "off"
        or (opts.get("aiRife") or "off") != "off"
        or opts.get("removeDust") or opts.get("removeScratches")
        or (opts.get("mcDenoise") or "off") != "off"
        or opts.get("deRainbow") or opts.get("filmWeave"))


# ---- temp-dir safety (heartbeat + sweep; the 2026-06-09 lesson) ---------------
def make_temp():
    d = tempfile.mkdtemp(prefix=TEMP_PREFIX)
    with _active_lock:
        _active_dirs.add(d)
    return d


def drop_temp(path):
    if not path:
        return
    with _active_lock:
        _active_dirs.discard(path)
    shutil.rmtree(path, ignore_errors=True)


def _heartbeat_loop():
    while True:
        time.sleep(60)
        with _active_lock:
            dirs = list(_active_dirs)
        for d in dirs:
            try:
                os.utime(d, None)
            except Exception:
                pass


threading.Thread(target=_heartbeat_loop, daemon=True).start()


def sweep_old_temp(max_age_h=6):
    cutoff = time.time() - max_age_h * 3600
    removed = 0
    p = tempfile.gettempdir()
    try:
        for name in os.listdir(p):
            if not name.startswith(TEMP_PREFIX):
                continue
            full = os.path.join(p, name)
            try:
                if not (os.path.isdir(full) and os.path.getmtime(full) < cutoff):
                    continue
                with _active_lock:
                    if full in _active_dirs:
                        continue
                shutil.rmtree(full, ignore_errors=True)
                removed += 1
            except Exception:
                pass
    except Exception:
        pass
    if removed:
        log("temp sweep: removed", removed, "orphaned work dir(s)")


# ---- GPU encoder detection ---------------------------------------------------
GPU_FAMILIES = [
    ("nvenc", "hevc_nvenc", "h264_nvenc", "av1_nvenc"),
    ("qsv",   "hevc_qsv",   "h264_qsv",   "av1_qsv"),
    ("amf",   "hevc_amf",   "h264_amf",   "av1_amf"),
]


def _test_encoder(enc):
    if not FFMPEG:
        return False
    try:
        r = subprocess.run(
            [FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "lavfi",
             "-i", "color=c=black:s=256x256:r=25", "-frames:v", "5",
             "-c:v", enc, "-f", "null", "-"],
            stdin=subprocess.DEVNULL, capture_output=True, creationflags=NO_WINDOW, timeout=30)
        return r.returncode == 0
    except Exception:
        return False


def detect_gpu_encoders(force=False):
    if not force:
        try:
            c = json.load(open(GPU_CACHE))
            if c.get("_ffmpeg") == FFMPEG and "av1" in c:   # "av1 in c" invalidates pre-AV1 caches
                return c
        except Exception:
            pass
    log("GPU detect: probing encoders...")
    result = {"_ffmpeg": FFMPEG, "hevc": None, "h264": None, "av1": None}
    for key, he, h2, av in GPU_FAMILIES:
        if result["hevc"] is None and _test_encoder(he):
            result["hevc"] = key
        if result["h264"] is None and _test_encoder(h2):
            result["h264"] = key
        if result["av1"] is None and _test_encoder(av):
            result["av1"] = key
    try:
        json.dump(result, open(GPU_CACHE, "w"))
    except Exception:
        pass
    log("GPU detect done:", result)
    return result


def choose_encoder(gpu_mode, codec):
    if gpu_mode == "cpu":
        return None
    if gpu_mode in ("nvenc", "qsv", "amf"):
        return gpu_mode
    fam = {"x265": "hevc", "x264": "h264", "av1": "av1"}.get(codec, "hevc")
    return detect_gpu_encoders().get(fam)


def build_video_args(enc_key, codec, crf, preset, container, ten_bit=False):
    """codec: 'x265' | 'x264' | 'av1'. enc_key: 'nvenc'|'qsv'|'amf'|None(=CPU).
    ten_bit: output 10-bit HEVC/AV1 (better gradients, less banding even from 8-bit sources)."""
    is_hevc = codec == "x265"
    is_av1 = codec == "av1"
    fam = "AV1" if is_av1 else ("HEVC" if is_hevc else "H.264")
    if enc_key == "nvenc":
        vc = "av1_nvenc" if is_av1 else ("hevc_nvenc" if is_hevc else "h264_nvenc")
        pmap = {"veryfast": "p1", "fast": "p2", "medium": "p4", "slow": "p6"}
        args = ["-c:v", vc, "-preset", pmap.get(preset, "p4"), "-rc", "vbr", "-cq", crf, "-b:v", "0"]
        note = "NVENC " + fam
    elif enc_key == "qsv":
        vc = "av1_qsv" if is_av1 else ("hevc_qsv" if is_hevc else "h264_qsv")
        p = preset if preset in ("veryfast", "fast", "medium", "slow") else "medium"
        args = ["-c:v", vc, "-preset", p, "-global_quality", crf]
        note = "QSV " + fam
    elif enc_key == "amf":
        vc = "av1_amf" if is_av1 else ("hevc_amf" if is_hevc else "h264_amf")
        qmap = {"veryfast": "speed", "fast": "speed", "medium": "balanced", "slow": "quality"}
        args = ["-c:v", vc, "-quality", qmap.get(preset, "balanced"),
                "-rc", "cqp", "-qp_i", crf, "-qp_p", crf, "-qp_b", crf]
        note = "AMF " + fam
    elif is_av1:
        # SVT-AV1 preset is numeric 0(slowest)-13(fastest); map our named presets.
        smap = {"veryfast": "10", "fast": "8", "medium": "6", "slow": "4"}
        args = ["-c:v", "libsvtav1", "-crf", crf, "-preset", smap.get(preset, "6")]
        note = "CPU SVT-AV1"
    else:
        vc = "libx265" if is_hevc else "libx264"
        args = ["-c:v", vc, "-crf", crf, "-preset", preset]
        note = "CPU " + ("x265" if is_hevc else "x264")
    # 10-bit output (HEVC/AV1 only): reduces banding and preserves gradients through the filter
    # chain even from an 8-bit source. nvenc HEVC needs main10+p010le (same as the proven HDR path);
    # CPU libx265/libsvtav1 take yuv420p10le. QSV/AMF and H.264 stay 8-bit (10-bit support varies).
    if ten_bit and (is_hevc or is_av1):
        if enc_key == "nvenc":
            args += ["-pix_fmt", "p010le"]
            if is_hevc:
                args += ["-profile:v", "main10"]
            note += " 10-bit"
        elif enc_key is None:                      # CPU libx265 / libsvtav1
            args += ["-pix_fmt", "yuv420p10le"]
            note += " 10-bit"
    if is_hevc and container == "mp4":
        args += ["-tag:v", "hvc1"]
    if is_av1 and container == "mp4":
        args += ["-tag:v", "av01"]
    return args, note


# ---- HDR (libplacebo inverse tonemap; APPROXIMATION, preview-gated) -----------
HDR_VF = ("setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709,"
          "libplacebo=colorspace=bt2020nc:color_primaries=bt2020:color_trc=smpte2084:"
          "range=tv:inverse_tonemapping=true:tonemapping=bt.2446a:format=yuv420p10le")
HDR_X265 = ("hdr10=1:repeat-headers=1:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:"
            "master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,1):"
            "max-cll=1000,400")

def build_audio_af(opts):
    """Compose the audio-restoration -af chain for old captures (empty = no audio filtering, so
    audio is copied/passthrough). All ffmpeg-native, each gated on availability, in clarity order:
    denoise -> de-rumble/de-hiss -> de-ess -> loudness-normalise (EBU R128, last). Verified end-to-
    end in ffmpeg 2026-06. Forces an audio re-encode when anything is on."""
    parts = []
    if opts.get("audioClean") and has_filter("afftdn"):          # FFT denoise (tape hiss / hum)
        parts += ["afftdn=nr=12", "highpass=f=80", "lowpass=f=15000"]
    if opts.get("audioDeess") and has_filter("deesser"):         # tame harsh sibilance
        parts.append("deesser")
    if opts.get("audioLoudnorm") and has_filter("loudnorm"):     # consistent, audible level
        parts.append("loudnorm=I=-16:TP=-1.5:LRA=11")
    return ",".join(parts)


def hdr_encode_args(crf, preset, container, gpu_mode):
    enc_key = choose_encoder(gpu_mode or "auto", "x265")   # HDR10 path is HEVC-only
    if enc_key == "nvenc":
        pmap = {"veryfast": "p1", "fast": "p2", "medium": "p4", "slow": "p6"}
        v = ["-c:v", "hevc_nvenc", "-profile:v", "main10", "-pix_fmt", "p010le",
             "-preset", pmap.get(preset, "p4"), "-rc", "vbr", "-cq", crf, "-b:v", "0",
             "-colorspace", "bt2020nc", "-color_primaries", "bt2020", "-color_trc", "smpte2084"]
        if container == "mp4":
            v += ["-tag:v", "hvc1"]
        return v, "NVENC HEVC 10-bit HDR10"
    v = ["-c:v", "libx265", "-crf", crf, "-preset", preset, "-x265-params", HDR_X265]
    if container == "mp4":
        v += ["-tag:v", "hvc1"]
    return v, "CPU x265 10-bit HDR10"


# ---- probe / blank guard ------------------------------------------------------
def probe_video(path):
    """Video properties -> dict with an explicit ok/err contract.

    The defaults below are NOT measurements. Before v0.11.4 a failed probe returned
    fps=24.0/width=0 with no way to tell it apart from a real read, so a corrupt or unsupported
    file silently became "24 fps, 0x0" and the error only surfaced much later as a confusing
    ffmpeg failure. probe_image() already had ok/err; this brings the video side into line.
    Callers that only want the numbers are unaffected - the keys they read are unchanged.
    """
    info = {"fps": 24.0, "width": 0, "height": 0, "duration": 0.0, "nframes": 0,
            "ok": False, "err": None}
    if not FFPROBE:
        info["err"] = "ffprobe not found. Install ffmpeg (winget install Gyan.FFmpeg) and restart."
        return info
    if not path or not os.path.isfile(path):
        info["err"] = "File not found: %s" % path
        return info
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=avg_frame_rate,width,height:format=duration",
             "-of", "json", path],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, creationflags=NO_WINDOW)
        d = json.loads(out.stdout)
        st = (d.get("streams") or [{}])[0]
        num, den = (st.get("avg_frame_rate") or "24/1").split("/")
        info["fps"] = (float(num) / float(den)) if float(den or 0) else 24.0
        info["width"] = int(st.get("width") or 0)
        info["height"] = int(st.get("height") or 0)
        info["duration"] = float((d.get("format") or {}).get("duration") or 0.0)
        info["nframes"] = int(info["duration"] * info["fps"]) if info["duration"] else 0
        if not st:
            info["err"] = ("No video stream found. (%s)"
                           % ((out.stderr or "").strip()[-160:] or "no detail"))
        else:
            info["ok"] = True
    except Exception as e:
        info["err"] = "Couldn't read this file: %s" % e
        log("probe_video failed:", repr(e))
    return info


def _frame_is_flat(path, ts):
    if not FFMPEG:
        return None
    try:
        r = subprocess.run(
            [FFMPEG, "-nostdin", "-ss", str(ts), "-i", path, "-frames:v", "1",
             "-vf", "signalstats,metadata=print", "-f", "null", "-"],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            creationflags=NO_WINDOW, timeout=60)
        out = (r.stderr or "") + (r.stdout or "")

        def g(k):
            m = re.search(r"signalstats\.%s=([\d.]+)" % k, out)
            return float(m.group(1)) if m else None
        ymin, ymax = g("YMIN"), g("YMAX")
        if ymin is None or ymax is None:
            return None
        return (ymax - ymin) < 2.0
    except Exception:
        return None


def looks_blank(path):
    dur = (probe_video(path) or {}).get("duration") or 0
    flats = checked = 0
    for frac in (0.33, 0.66):
        res = _frame_is_flat(path, max(0.5, dur * frac))
        if res is None:
            continue
        checked += 1
        if res:
            flats += 1
    return checked > 0 and flats == checked


# ---- streaming runner with stall watchdog -------------------------------------
def run_streaming(cmd, line_cb, stall=300, watch_dir=None, cwd=None):
    log("RUN:", cmd if isinstance(cmd, str) else " ".join(cmd))
    t0 = time.time()
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    proc = subprocess.Popen(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        bufsize=1, universal_newlines=True, encoding="utf-8", errors="replace",
        creationflags=NO_WINDOW, env=env, cwd=cwd)
    with _proc_lock:
        _live_procs.add(proc)
    last = [time.time()]
    stalled = [False]

    def _dir_bytes(d):
        if not d:
            return 0
        total = 0
        try:
            for f in os.listdir(d):
                try:
                    total += os.path.getsize(os.path.join(d, f))
                except Exception:
                    pass
        except Exception:
            pass
        return total

    seen_bytes = [_dir_bytes(watch_dir)]

    def watch():
        while proc.poll() is None:
            if _cancel.is_set():
                return
            b = _dir_bytes(watch_dir)
            if b > seen_bytes[0]:
                seen_bytes[0] = b
                last[0] = time.time()
            if time.time() - last[0] > stall:
                stalled[0] = True
                log("STALL: no output and no file growth for %ds; terminating" % stall)
                # MUST be the tree-kill, not a bare terminate(): the AI and image pipelines
                # run as `cmd /c "vspipe ... | ffmpeg ..."`, so terminate() reaps only the
                # cmd.exe wrapper and leaves vspipe/ffmpeg holding the GPU, the output file
                # and the pipe this thread's reader is blocked on. cancel_all() was fixed for
                # exactly this in v0.10.0 (see the measured note there); the stall path was
                # missed and kept the old, insufficient pattern.
                _kill_tree(proc)
                return
            time.sleep(5)

    threading.Thread(target=watch, daemon=True).start()
    try:
        for line in iter(proc.stdout.readline, ""):
            last[0] = time.time()
            if _cancel.is_set():
                try:
                    proc.terminate()
                except Exception:
                    pass
                break
            line_cb(line.rstrip("\n"))
    finally:
        rc = proc.wait()
        with _proc_lock:
            _live_procs.discard(proc)
    log("RUN done rc=%s in %.1fs%s" % (rc, time.time() - t0, " (STALLED)" if stalled[0] else ""))
    if stalled[0] and not _cancel.is_set():
        raise RuntimeError("Stalled: no progress for %ds. Aborted." % stall)
    return rc


def _kill_tree(proc):
    """Kill a process AND its children. The only safe way to stop our pipelines.

    The AI/image pipelines run as `cmd /c "vspipe ... | ffmpeg ..."`. terminate() kills ONLY
    the cmd.exe wrapper - vspipe and ffmpeg are its children and survive it.
    MEASURED 2026-07-16 (image render, cancel at t=30 s): both children kept running for a
    further 75 s, finished the whole render, wrote the output file, and run_streaming's
    readline() blocked on the pipe they still held - so render_image didn't return until the
    render completed naturally, the job thread stayed alive ("A job is already running."), the
    cancel-branch os.remove() lost the race to ffmpeg's open handle, and drop_temp()'s rmtree
    left the work dir behind. One missing tree-kill, four symptoms.
    taskkill /T walks the child tree; /F because vspipe ignores a polite close.
    Additive and best-effort: if it fails, behaviour is exactly as it was before.

    Extracted from cancel_all() in v0.11.2 so the STALL watchdog can use it too - the stall
    path had kept the old bare-terminate() pattern and reproduced all four symptoms.
    """
    if sys.platform == "win32":
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           stdin=subprocess.DEVNULL, capture_output=True,
                           creationflags=NO_WINDOW, timeout=15)
        except Exception:
            pass
    try:
        proc.terminate()
    except Exception:
        pass
    try:
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def cancel_all():
    _cancel.set()
    with _proc_lock:
        procs = list(_live_procs)
    for p in procs:
        _kill_tree(p)


def reset_cancel():
    _cancel.clear()


def is_cancelled():
    return _cancel.is_set()


# ---- filter graph (Phase 1: pure ffmpeg) ---------------------------------------
def build_filters(opts, src_h):
    """Compose -vf from granular options. Order: repair -> denoise -> sharpen ->
    scale -> HDR (HDR last; it sets its own 10-bit format)."""
    vf = []
    # Deinterlace FIRST (operates on fields; must precede denoise/scale). deint=interlaced
    # means it only touches frames flagged interlaced - safe to leave on for progressive sources.
    di = opts.get("deinterlace") or "off"
    if di == "bwdif":
        vf.append("bwdif=deint=interlaced")
    elif di == "yadif":
        vf.append("yadif=deint=interlaced")
    # Deflicker: equalise mean luma across a sliding window of frames - the classic old-film
    # brightness flutter fix. Early in the chain (temporal, on luma), gated on filter presence.
    if opts.get("deflicker") and has_filter("deflicker"):
        vf.append("deflicker=size=5:mode=am")
    # Stabilise: vidstabtransform applies the trf written by a prior detect pass (set by
    # render()). Runs after deinterlace (needs progressive frames), before clean-up/scale.
    trf = opts.get("_stab_trf")
    if trf:
        # bare filename; render runs with cwd=temp so we sidestep the Windows drive-colon
        # filtergraph-escaping problem (C:/... breaks ffmpeg -vf parsing) entirely.
        vf.append("vidstabtransform=input=%s:smoothing=10:optzoom=1:zoom=0" % trf)
    if opts.get("deblock"):
        vf.append("deblock")
    if opts.get("deband"):
        vf.append("deband")
    dn = opts.get("denoise") or "off"
    if dn == "light":
        vf.append("hqdn3d")
    elif dn == "strong":
        vf.append("hqdn3d=6:4:9:6")
    elif dn == "nlmeans":
        vf.append("nlmeans=s=3")                    # best quality, very slow (CPU)
    # Restore faded colour: per-channel auto-levels/white-balance over a temporal window
    # (fixes the red/magenta fade + low contrast of old film). It's auto-LEVELS, not dye-fade
    # recovery; smoothing tames frame-to-frame flutter. Runs after denoise, before sharpen.
    if opts.get("autoColour") and has_filter("normalize"):
        vf.append("normalize=smoothing=12")
    if opts.get("sharpen"):
        vf.append("cas=0.35")
    target = str(opts.get("targetHeight") or "source")
    if target not in ("", "source", "0"):
        try:
            th = int(target)
            if th > 0 and th != src_h:
                vf.append("scale=-2:%d:flags=lanczos" % th)
        except ValueError:
            pass
    # Film grain LAST (on the final image): temporal, uniform luma noise to undo the
    # "waxy" look from denoise/sharpen/upscale. Applied before HDR (which sets its own fmt).
    gr = {"light": 6, "medium": 12, "strong": 20}.get(opts.get("grain") or "off")
    if gr:
        vf.append("noise=alls=%d:allf=t+u" % gr)
    if opts.get("hdr"):
        vf.append(HDR_VF)
    return ",".join(vf)


# ---- AI path (Phase 2: VapourSynth + vs-mlrt, ORT DirectML backend) -------------
# The plugin-loading preamble is shared verbatim by the video template and the image
# template (below) - one proven bootstrap, two pipelines. Split out of VPY_TEMPLATE in
# v0.10.0; the composed VPY_TEMPLATE is byte-identical to the v0.9.0 string (asserted by
# a snapshot diff at the time of the change), so the video path is untouched.
_VPY_PREAMBLE = r'''
import glob, os, sys
import vapoursynth as vs
core = vs.core
AID = r"{AIDIR}"
# The vs-mlrt runtime + source plugins aren't autoloaded in this embedded layout, so load
# them explicitly. Loading one mlrt runtime lets vsmlrt.py initialise; BestSource enables core.bs.
for _p in [AID + r"\vsort.dll", AID + r"\vsov.dll", AID + r"\vsncnn.dll",
           AID + r"\vapoursynth64\plugins\BestSource.dll"]:
    try:
        if os.path.isfile(_p):
            core.std.LoadPlugin(_p)
    except Exception:
        pass
# Restoration-pack plugins (mvtools/descratch/dotkill/removedirt) live in the plugins dir.
# Load every DLL there by glob (name-agnostic); re-loading BestSource just raises and is ignored.
for _p in glob.glob(os.path.join(AID, "vapoursynth64", "plugins", "*.dll")):
    try:
        core.std.LoadPlugin(_p)
    except Exception:
        pass
for p in glob.glob(os.path.join(AID, "**", "vsmlrt.py"), recursive=True):
    sys.path.insert(0, os.path.dirname(p)); break
import vsmlrt
from vsmlrt import Backend, inference
# vsmlrt derives models_path from the loaded plugin's dir (= AI root here); our models live
# under vapoursynth64/plugins/models - point it there explicitly.
vsmlrt.models_path = os.path.join(AID, "vapoursynth64", "plugins", "models")
'''

VPY_TEMPLATE = _VPY_PREAMBLE + r'''
clip = core.bs.VideoSource(r"{SRC}")
{TRIM}
{RESTORE}
# MATRIX is injected by Python, not computed here, so the value stamped on the y4m and the
# value ffmpeg is told to read it with come from ONE place and cannot disagree. It used to be
# `"709" if clip.height > 600 else "170m"`, decided inside this script where the Python side
# could not see it - and the read side was never told anything at all. MEASURED 2026-08-15:
# ffmpeg assumes BT.601 for an untagged y4m REGARDLESS of resolution, so SD agreed by luck
# (PSNR inf) while every HD render was decoded with the wrong matrix (PSNR 27.47 dB).
matrix = "{MATRIX}"
clip = core.resize.Bicubic(clip, format=vs.RGBS, matrix_in_s=matrix)
BE = Backend.ORT_DML(fp16=True)
{DPIR}
{UPSCALE}
{RIFE}
# range_s is explicit for the same reason. Limited is already zimg's default for YUV, so this
# changes nothing - it just stops the convention being implicit on one side and absent on the
# other, which is how the matrix bug survived.
clip = core.resize.Bicubic(clip, format=vs.YUV420P10, matrix_s=matrix, range_s="limited")
clip.set_output()
'''


def _render_ai(path, opts, callbacks, start, dur, info, vf_extra, vargs, note,
               outfile, out_dur, container):
    """Generate a .vpy and stream vspipe -> ffmpeg. Frame-exact trims, no PNGs."""
    import ai_deps
    vsp = ai_deps.vspipe_path()
    if not vsp:
        raise RuntimeError("AI pack not installed - Settings > AI upscale > Install.")

    # Custom ONNX: fail early with a clear message if there's no model to load (otherwise
    # the .vpy asserts and the only surfaced error is ffmpeg's cryptic 'invalid data on pipe:0').
    if (opts.get("aiUpscale") or "off") == "custom":
        cdir = os.path.join(ai_deps.AI_DIR, "vapoursynth64", "plugins", "models", "custom")
        os.makedirs(cdir, exist_ok=True)
        if not glob.glob(os.path.join(ai_deps.AI_DIR, "**", "custom", "*.onnx"), recursive=True):
            raise RuntimeError(
                "Custom ONNX is selected, but no .onnx model is in the custom folder. Download a "
                "live-action model (e.g. a SPAN model from openmodeldb.info) into:\n  " + cdir +
                "\n(use 'Open models folder' then the 'custom' subfolder), then try again - or pick "
                "a built-in upscale model.")

    fps = info["fps"] or 24.0

    # Tiling for large frames. vs-mlrt processes a whole frame in one shot by default, which can
    # exhaust GPU VRAM on real 1080p+ footage (the 320x240 testsrc never exercised this; a SPAN 2x
    # of 1080p makes a 2160p RGBS float tensor). Tile the INPUT on big frames so peak memory stays
    # bounded; small frames are left untouched (zero change to the proven small-clip path). Overlap
    # blends tile seams. Applied to both DPIR and the ONNX upscalers.
    _w, _h = info.get("width") or 0, info.get("height") or 0
    tile_kw = ", tilesize=1024, overlap=16" if (_w >= 1920 or _h >= 1080) else ""

    trim = ""
    if start or dur:
        f0 = int((start or 0) * fps)
        f1 = int(((start or 0) + dur) * fps) if dur else None
        trim = "clip = clip[%d:%s]" % (f0, f1 if f1 else "")

    # DPIR neural repair. "both" runs deblock THEN denoise (two passes) - heavier but valid order.
    mode = opts.get("aiDpir") or "off"
    _dlines = []
    if mode in ("deblock", "both"):
        _dlines.append("clip = vsmlrt.DPIR(clip, strength=30.0, "
                       "model=vsmlrt.DPIRModel.drunet_deblocking_color, backend=BE" + tile_kw + ")")
    if mode in ("denoise", "both"):
        _dlines.append("clip = vsmlrt.DPIR(clip, strength=8.0, "
                       "model=vsmlrt.DPIRModel.drunet_color, backend=BE" + tile_kw + ")")
    dpir = "\n".join(_dlines)

    upscale = ""
    m = opts.get("aiUpscale") or "off"
    if m == "liveaction2x":
        try:
            span = ai_deps.ensure_liveaction_model(
                lambda t, p=0: callbacks.progress("preview" if (dur and dur <= 120) else "render", p, t, note))
        except Exception as e:
            raise RuntimeError("Couldn't fetch the live-action model (needs internet on first use): "
                               + str(e) + " - retry, pick another upscale model, or use Custom ONNX.")
        upscale = "clip = inference(clip, network_path=r\"" + span + "\", backend=BE" + tile_kw + ")"
    elif m == "animevideo2x":
        upscale = ("clip = vsmlrt.RealESRGANv2(clip, "
                   "model=vsmlrt.RealESRGANv2Model.animevideo_xsx2, backend=BE)")
    elif m == "cugan2x":
        upscale = "clip = vsmlrt.CUGAN(clip, noise=0, scale=2, backend=BE)"
    elif m == "custom":
        upscale = (
            "cands = sorted(glob.glob(os.path.join(r\"{ai}\", \"**\", \"custom\", \"*.onnx\"), recursive=True))\n"
            "assert cands, 'No ONNX found - drop a model into vapoursynth64/plugins/models/custom/'\n"
            "clip = inference(clip, network_path=cands[0], backend=BE" + tile_kw + ")").replace("{ai}", ai_deps.AI_DIR)

    # RIFE frame interpolation (2x/4x fps). Needs dims divisible by 32 -> pad then crop back.
    rife = ""
    rm = opts.get("aiRife") or "off"
    if rm in ("2x", "4x"):
        rife = ("_w, _h = clip.width, clip.height\n"
                "_pw = (32 - _w %% 32) %% 32; _ph = (32 - _h %% 32) %% 32\n"
                "if _pw or _ph: clip = core.std.AddBorders(clip, right=_pw, bottom=_ph)\n"
                "clip = vsmlrt.RIFE(clip, multi=%d, backend=BE)\n"
                "if _pw or _ph: clip = core.std.Crop(clip, right=_pw, bottom=_ph)") % (2 if rm == "2x" else 4)

    # Restoration stage (Tier 2): VapourSynth-domain filters run on the YUV clip BEFORE the RGBS
    # conversion (RGBS would put these integer-YUV filters in the wrong domain). Emitted only for
    # the options that are on; each needs its plugin in the restoration pack. DeScratch is
    # 8-bit-only, so convert to YUV420P8 when any restore filter runs. Order: weave -> dot-crawl
    # -> scratches -> MC-denoise -> dust (per the plugin-API research, 2026-06-21).
    rlines = []
    if (opts.get("removeDust") or opts.get("removeScratches")
            or (opts.get("mcDenoise") or "off") != "off"
            or opts.get("deRainbow") or opts.get("filmWeave")):
        rlines.append("clip = core.resize.Point(clip, format=vs.YUV420P8)")
    if opts.get("filmWeave"):                       # film gate-weave (MVTools DePan, sub-pixel)
        rlines.append("_wd = core.mv.DepanEstimate(clip, trust=4.0)")
        rlines.append("clip = core.mv.DepanStabilise(clip, _wd, cutoff=1.0, damping=0.9, dxmax=60, dymax=30, method=0)")
    if opts.get("deRainbow"):                       # NTSC dot-crawl / rainbow
        rlines.append("clip = core.dotkill.DotKillS(clip, iterations=2)")
    if opts.get("removeScratches"):                 # vertical line scratches
        rlines.append("clip = core.descratch.DeScratch(clip, mindif=3, maxwidth=3, minlen=100, maxangle=5)")
    _mcd = opts.get("mcDenoise") or "off"
    if _mcd in ("light", "strong"):                 # motion-compensated temporal denoise (MVTools)
        _thsad = 300 if _mcd == "light" else 600
        rlines.append("_ms = core.mv.Super(clip, hpad=16, vpad=16, pel=2, sharp=2, rfilter=2)")
        rlines.append("_b1 = core.mv.Analyse(_ms, isb=True, delta=1, blksize=16, overlap=8, search=4, truemotion=True)")
        rlines.append("_f1 = core.mv.Analyse(_ms, isb=False, delta=1, blksize=16, overlap=8, search=4, truemotion=True)")
        rlines.append("_b2 = core.mv.Analyse(_ms, isb=True, delta=2, blksize=16, overlap=8)")
        rlines.append("_f2 = core.mv.Analyse(_ms, isb=False, delta=2, blksize=16, overlap=8)")
        rlines.append("clip = core.mv.Degrain2(clip, _ms, _b1, _f1, _b2, _f2, thsad=%d, thscd1=400, thscd2=130)" % _thsad)
    if opts.get("removeDust"):                      # dust/dirt blotches (motion-compensated)
        rlines.append("_ds = core.mv.Super(clip, pel=2, sharp=2)")
        rlines.append("_dbv = core.mv.Analyse(_ds, isb=True, delta=1, blksize=16, overlap=8)")
        rlines.append("_dfv = core.mv.Analyse(_ds, isb=False, delta=1, blksize=16, overlap=8)")
        rlines.append("_dbc = core.mv.Compensate(clip, _ds, _dbv)")
        rlines.append("_dfc = core.mv.Compensate(clip, _ds, _dfv)")
        rlines.append("_di = core.std.Interleave([_dfc, clip, _dbc])")
        rlines.append("_dr = core.std.Convolution(_di, matrix=[1, 2, 1, 2, 4, 2, 1, 2, 1])")
        rlines.append("_dm = core.removedirt.RestoreMotionBlocks(_di, _dr, neighbour=_di, alternative=_dr, gmthreshold=25, dist=1, dmode=2, noise=10, noisy=12, grey=0)")
        rlines.append("clip = core.std.SelectEvery(_dm, 3, 1)")
    restore = "\n".join(rlines)

    # ONE decision, used three times: what the .vpy converts with, what the .vpy stamps, and
    # what ffmpeg is told to read. Same rule as before (SD tape vs HD) and the same source
    # height the template used - the change is that Python now knows the answer, so the read
    # side can be told it. See VPY_MATRIX_FF and the measurement in the template comment.
    vpy_matrix = "709" if (_h or 0) > 600 else "170m"

    work = make_temp()
    vpy = os.path.join(work, "job.vpy")
    with open(vpy, "w", encoding="utf-8") as fh:
        fh.write(VPY_TEMPLATE.format(AIDIR=ai_deps.AI_DIR, SRC=path, TRIM=trim, RESTORE=restore,
                                     DPIR=dpir, UPSCALE=upscale, RIFE=rife, MATRIX=vpy_matrix))

    # VPY_TEMPLATE always ends `format=vs.YUV420P10`, so the y4m on this pipe is ALWAYS 10-bit.
    # NVENC's H.264 engine is 8-bit-only silicon - handed 10-bit it fails to open with the
    # thoroughly misleading "No capable devices found" and the whole render dies (rc
    # -542398533, "Nothing was written into output file"). MEASURED 2026-07-16, no
    # VapourSynth involved: 10-bit -> h264_nvenc = FAIL; 8-bit -> h264_nvenc = rc 0;
    # 10-bit -> hevc_nvenc = rc 0. So "AI upscale + H.264 + GPU" was a guaranteed failure
    # for every user who picked H.264, while x265/AV1/CPU all worked.
    # Downconvert for the H.264 hardware encoders instead of failing. This matches
    # build_video_args' own stated policy ("QSV/AMF and H.264 stay 8-bit") and cannot regress
    # anything: these combinations produced no file at all before. libx264 (CPU) handles
    # 10-bit fine and is deliberately untouched.
    _enc = " ".join(vargs)
    if any(e in _enc for e in ("h264_nvenc", "h264_qsv", "h264_amf")):
        vargs = list(vargs) + ["-pix_fmt", "yuv420p"]

    aud_in = ('-ss %s -t %s -i "%s"' % (start or 0, dur, path)) if dur else ('-i "%s"' % path)

    # THE READ SIDE. y4m carries no matrix at all (ffprobe reports color_space=unknown), and
    # vspipe's writer emits no XCOLORRANGE either - the project's own measured header is
    # "YUV4MPEG2 C444p16 W640 H480 F25:1 Ip A0:0 XLENGTH=1". So ffmpeg has to guess, and
    # MEASURED 2026-08-15 on a synthetic round-trip it guesses BT.601 whatever the resolution:
    #   SD  (.vpy stamps 170m): unhinted == hinted == original, PSNR inf   -> agreed by luck
    #   HD  (.vpy stamps 709) : unhinted vs hinted PSNR 27.47 dB           -> WRONG, every time
    # 27 dB is the same magnitude the image path measured for its own mismatch before it was
    # pinned. This tells ffmpeg what the .vpy actually wrote, from the same variable.
    _ff_matrix = {"709": "bt709", "170m": "smpte170m"}[vpy_matrix]
    _read = "scale=in_color_matrix=%s:in_range=limited" % _ff_matrix
    vf = '-vf "%s"' % (_read + "," + vf_extra if vf_extra else _read)

    # Tag the OUTPUT with the matrix it was actually encoded in, so a player does not fall back
    # to its own resolution guess. This matters most after an upscale: SD tape taken to 1080p is
    # 601 data in an HD-sized frame, which every player would otherwise read as 709.
    # Skipped under HDR, where HDR_VF/HDR_X265 own the colour signalling end to end.
    _tag = "" if opts.get("hdr") else " -colorspace %s" % _ff_matrix
    _afx = build_audio_af(opts)
    af = ('-af "%s"' % _afx) if _afx else ""
    pipeline = ('"%s" -c y4m "%s" - | "%s" -y -hide_banner -loglevel error -i pipe:0 %s '
                '-map 0:v:0 -map 1:a:0? %s %s%s %s -c:a aac -b:a 192k %s -nostats -progress pipe:1 "%s"'
                % (vsp, vpy, FFMPEG, aud_in, vf, " ".join(vargs), _tag, af,
                   "-movflags +faststart" if container == "mp4" else "", outfile))

    phase = "preview" if (dur and dur <= 120) else "render"
    callbacks.progress(phase, 0, "Starting AI pipeline (first run loads models - be patient)", note)
    log("AI RENDER:", pipeline)
    cur = {}
    err_tail = []

    def on_line(line):
        if "=" not in line:
            if line:
                log("[ai]", line[:300])
                err_tail.append(line[:200])
                del err_tail[:-8]
            return
        k, v = line.split("=", 1)
        cur[k] = v
        if k != "progress":
            return
        try:
            secs = int(cur.get("out_time_us") or cur.get("out_time_ms") or 0) / 1e6
        except Exception:
            secs = 0.0
        try:
            fpsv = float(cur.get("fps", "0"))
        except Exception:
            fpsv = 0.0
        if out_dur:
            pct = max(0.0, min(99.5, secs / out_dur * 100.0))
            detail = mmss(secs) + " / " + mmss(out_dur) + ("  %.1f fps" % fpsv if fpsv else "")
            if fpsv > 0:
                detail += "  ETA " + mmss((out_dur - secs) * (fps / fpsv) if fpsv else 0)
            callbacks.progress(phase, pct, detail, note)
            # Whole-job projection on FULL AI renders: warn once if > 1 h remains. The ffmpeg
            # render() path already does this; the AI path (much slower on DirectML) needs it more.
            if (phase == "render" and fpsv > 0 and secs > 20
                    and not getattr(callbacks, "_warned", False)):
                eta_h = (out_dur - secs) * (fps / fpsv) / 3600.0
                if eta_h > 1.0:
                    callbacks._warned = True
                    callbacks.warn("Heads-up: ~%.1f h left at the current rate. AI on DirectML is "
                                   "slow - consider a shorter range, a lower 'Resize to', or "
                                   "(coming) the TensorRT backend." % eta_h)
        cur.clear()

    try:
        # Wrap the whole piped command in ONE extra pair of quotes and pass it as a STRING.
        # cmd.exe strips the outer quotes and runs the inner "vspipe" | "ffmpeg" verbatim.
        # Passing a list would make subprocess backslash-escape the inner quotes (\"...\"),
        # which cmd doesn't understand -> '"...vspipe.exe"' is not recognized (rc=255).
        rc = run_streaming('cmd /c "' + pipeline + '"', on_line, stall=600,
                           watch_dir=os.path.dirname(outfile))
        if _cancel.is_set():
            try:
                os.remove(outfile)
            except OSError:
                pass
            return None
        if rc != 0 or not os.path.isfile(outfile) or os.path.getsize(outfile) == 0:
            why = (" - " + " | ".join(err_tail[-3:])) if err_tail else ""
            blob = " ".join(err_tail).lower()
            # This app runs exclusively on ORT_DML (DirectML). "cudamalloc" was dead weight
            # inherited from a CUDA-era copy, and the two tokens DirectML actually emits -
            # d3d12 and dxgi - were missing, so a real VRAM exhaustion fell through to the
            # generic "AI pipeline failed" instead of the actionable hint. render_image's
            # equivalent list already had it right; this is now the same set.
            if any(k in blob for k in _OOM_TOKENS):
                why += ("  [Looks like the GPU ran out of memory on these frames. Try a lower "
                        "'Resize to', a shorter range, or close other GPU apps - tiling is on for "
                        "1080p+ but a low-VRAM card may need a smaller target.]")
            raise RuntimeError("AI pipeline failed (rc=%s)%s" % (rc, why))
        # Output-integrity guard. render(), render_compare() and _render_compare_ai() all
        # carry this; _render_ai was the one of the four that did not, because it returns
        # early from render() and never reaches render()'s copy. The checks above cannot
        # substitute for it: a start offset past EOF produces a SMALL BUT NON-ZERO container
        # with no frames (measured 2026-06-13: ~835 bytes, rc=0), which passes rc, isfile and
        # getsize alike - and looks_blank() fails OPEN on it, because with no duration there
        # is nothing for _frame_is_flat to sample, so checked==0 reports "not blank".
        _dur = (probe_video(outfile) or {}).get("duration") or 0
        if _dur < 0.1:
            try:
                os.remove(outfile)
            except OSError:
                pass
            raise RuntimeError(
                "AI render produced an empty clip (%.2fs). The most common cause is a start "
                "point at or past the end of the source." % _dur)
        if looks_blank(outfile):
            os.remove(outfile)
            raise RuntimeError("AI output came out blank - check the model choice (see enhancer.log).")
        log("AI RENDER done:", outfile)
        return outfile
    finally:
        drop_temp(work)


# ---- the range render (THE core primitive) --------------------------------------
def render(path, opts, callbacks, start=None, dur=None, preview=None):
    """Single ffmpeg pass: optional range, filters, encode. Returns output path.
    callbacks: object with .progress(phase, pct, detail, note), .warn(msg).

    preview: True  -> short test render, tagged [preview];
             False -> deliberate final render (incl. a chosen range), tagged [enhanced];
             None  -> infer from duration (<=120 s = preview) for backward compatibility."""
    if not FFMPEG:
        raise RuntimeError("ffmpeg not found. Install it (winget install Gyan.FFmpeg) and restart.")
    if not os.path.isfile(path):
        raise RuntimeError("File not found: " + path)
    do_hdr = bool(opts.get("hdr"))
    if do_hdr and not libplacebo_ok():
        raise RuntimeError("This ffmpeg build has no libplacebo - SDR->HDR can't run.")

    sweep_old_temp()
    info = probe_video(path)
    full_dur = info["duration"] or 0
    out_dur = dur if dur else (max(0.0, full_dur - (start or 0)) or None)

    container = opts.get("container", "mkv")
    crf = str(opts.get("crf", "21"))
    preset = str(opts.get("preset", "medium"))
    gpu_mode = opts.get("gpuMode", "auto")
    codec = opts.get("codec", "x265")

    if do_hdr:
        vargs, note = hdr_encode_args(crf, preset, container, gpu_mode)
    else:
        enc_key = choose_encoder(gpu_mode, codec)
        vargs, note = build_video_args(enc_key, codec, crf, preset, container,
                                       ten_bit=bool(opts.get("tenBit")))

    vf = build_filters(opts, info["height"])
    is_preview = preview if preview is not None else (dur is not None and dur <= 120)
    base = os.path.splitext(os.path.basename(path))[0]
    tag = " [preview]" if is_preview else " [enhanced]"
    out_dir = (opts.get("outputDir") or "").strip() or os.path.dirname(path)
    os.makedirs(out_dir, exist_ok=True)
    outfile = _unique_path(os.path.join(out_dir, sanitize(base) + tag + "." + container))

    # AI dispatch: DPIR deblock/denoise and/or neural upscale -> VapourSynth path.
    # ffmpeg-side deblock/denoise are dropped there (DPIR replaces them); deband,
    # sharpen, resize and HDR still run in the ffmpeg encode stage.
    if _ai_active(opts):
        ai_opts = dict(opts)
        if (opts.get("aiDpir") or "off") != "off":
            ai_opts["deblock"] = False      # DPIR replaces the ffmpeg deblock/denoise...
            ai_opts["denoise"] = "off"      # ...but with upscale/RIFE only, keep them on the ffmpeg side
        vf_ai = build_filters(ai_opts, info["height"])
        return _render_ai(path, opts, callbacks, start, dur, info, vf_ai, vargs, note,
                          outfile, out_dur, container)

    # Stabilisation (ffmpeg path): two-pass libvidstab. Pass 1 = vidstabdetect over the
    # same range with the same deinterlace; pass 2 (the main render) applies the transforms
    # via vidstabtransform, injected into the filter chain by build_filters (_stab_trf).
    stab_work = None
    if opts.get("stabilise"):
        stab_work = make_temp()
        trf_path = os.path.join(stab_work, "transforms.trf")
        det_vf = build_filters({"deinterlace": opts.get("deinterlace")}, info["height"])
        # bare result filename + cwd=stab_work sidesteps the Windows drive-colon filtergraph bug.
        det_chain = ((det_vf + ",") if det_vf else "") + \
            "vidstabdetect=shakiness=6:accuracy=12:result=transforms.trf"
        dcmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
        if start:
            dcmd += ["-ss", str(start)]
        if dur:
            dcmd += ["-t", str(dur)]
        # null muxer writes to '-'; no -progress (it would collide with '-' on stdout).
        dcmd += ["-i", path, "-vf", det_chain, "-an", "-nostats", "-f", "null", "-"]
        callbacks.progress("render", 0, "Analysing motion (stabilise pass 1/2)", note)
        log("STABILISE detect:", det_chain)
        run_streaming(dcmd, lambda ln: None, watch_dir=stab_work, cwd=stab_work)
        # Cancel during pass 1 must ABORT, not fall through. The old guard only skipped the
        # filter rebuild, so execution carried straight on into the full main render - burning
        # GPU time and writing an output file the user had already asked not to have.
        if _cancel.is_set():
            drop_temp(stab_work)
            return None
        if not os.path.isfile(trf_path):
            drop_temp(stab_work)
            raise RuntimeError("Stabilisation analysis produced no transforms - see enhancer.log.")
        opts = dict(opts)
        opts["_stab_trf"] = "transforms.trf"   # bare; main render runs with cwd=stab_work
        vf = build_filters(opts, info["height"])   # rebuild chain WITH vidstabtransform

    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    if start:
        cmd += ["-ss", str(start)]
    if dur:
        cmd += ["-t", str(dur)]      # INPUT option: read only `dur` after the seek.
        # (As an output option, stream-copied audio keeps shifted PTS and the
        #  container reports start+dur as its duration - found by the engine test.)
    cmd += ["-i", path]
    cmd += ["-map", "0:v:0", "-map", "0:a:0?"]
    if start:
        cmd += ["-avoid_negative_ts", "make_zero"]
    if vf:
        cmd += ["-vf", vf]
    # Audio: lossless copy for full MKV renders. On RANGED renders audio must be
    # re-encoded: input-seek resets decoded (video) timestamps to 0 but copied
    # (audio) packets keep original PTS, so the container spans start+dur and
    # players show a file twice the expected length (found by the engine test).
    af_audio = build_audio_af(opts)
    if af_audio:
        audio = ["-af", af_audio, "-c:a", "aac", "-b:a", "256k"]   # filtering forces re-encode; give it headroom
    elif container == "mkv" and not start:
        audio = ["-c:a", "copy"]
    else:
        audio = ["-c:a", "aac", "-b:a", "192k"]
    cmd += vargs + audio
    if container == "mp4":
        cmd += ["-movflags", "+faststart"]
    cmd += ["-nostats", "-progress", "pipe:1", outfile]

    phase = "preview" if is_preview else "render"
    log("RENDER start:", phase, "| filters:", vf or "-", "| enc:", note,
        "| range:", start or 0, "+", dur or "end")
    callbacks.progress(phase, 0, "Starting (" + note + ")", note)
    cur = {}
    err_tail = []                    # last non-progress lines = ffmpeg's actual error

    def on_line(line):
        if "=" not in line:
            if line:
                log("[ffmpeg]", line[:300])
                err_tail.append(line[:200])
                del err_tail[:-6]
            return
        k, v = line.split("=", 1)
        cur[k] = v
        if k != "progress":
            return
        ot = cur.get("out_time_us") or cur.get("out_time_ms")
        try:
            secs = int(ot) / 1_000_000.0
        except Exception:
            secs = 0.0
        try:
            spd = float(cur.get("speed", "").strip().rstrip("x"))
        except Exception:
            spd = 0.0
        try:
            fps = float(cur.get("fps", "0"))
        except Exception:
            fps = 0.0
        if out_dur:
            pct = max(0.0, min(99.5, secs / out_dur * 100.0))
            detail = mmss(secs) + " / " + mmss(out_dur)
            if spd > 0:
                detail += "  %.1fx" % spd
            if fps > 0:
                detail += "  %dfps" % int(fps)
            if spd > 0:
                eta = (out_dur - secs) / spd
                if eta >= 0:
                    detail += "  ETA " + mmss(eta)
            callbacks.progress(phase, pct, detail, note)
            # Whole-job projection on FULL renders: warn once if > 1 h remains.
            if not is_preview and spd > 0 and secs > 20 and not getattr(callbacks, "_warned", False):
                callbacks._warned = True
                left = (out_dur - secs) / spd
                if left > 3600:
                    callbacks.warn("Heads-up: ~%.1f h left at the current rate. "
                                   "Consider a faster preset or GPU encoding." % (left / 3600.0))
        else:
            callbacks.progress(phase, 0, mmss(secs), note)
        cur.clear()

    # try/finally, not a bare call after: run_streaming RAISES on a stall, and this drop sat
    # after it with nothing to catch - so a stalled stabilised render leaked its work dir until
    # the six-hourly sweep. The dir holds the .trf and whatever ffmpeg left behind.
    try:
        rc = run_streaming(cmd, on_line, watch_dir=out_dir, cwd=stab_work)
    finally:
        if stab_work:
            drop_temp(stab_work)
    if _cancel.is_set():
        try:
            os.remove(outfile)
        except OSError:
            pass
        return None
    if rc != 0 or not os.path.isfile(outfile):
        why = (" - " + " | ".join(err_tail[-3:])) if err_tail else ""
        raise RuntimeError("ffmpeg failed (rc=%s)%s" % (rc, why or " - see enhancer.log"))
    # Output-integrity guard: a range starting at/after the end of the video (or any
    # silent ffmpeg no-op) can exit rc=0 yet write a frameless stub. ffprobe our own
    # freshly-encoded output - if it has no real duration, fail instead of reporting
    # success. (Found by red-team test 2026-06-13: start past EOF -> 835-byte junk file.)
    # Gate on FFPROBE: if it's unavailable, probe_video returns 0.0 for everything -
    # without this gate the guard would delete every valid render. Only act on a real reading.
    if FFPROBE and (probe_video(outfile).get("duration") or 0.0) < 0.1:
        try:
            os.remove(outfile)
        except OSError:
            pass
        raise RuntimeError("Render produced an empty clip - the start point is at or past the "
                           "end of the video. Pick an earlier start, or a shorter offset.")
    if do_hdr and looks_blank(outfile):
        try:
            os.remove(outfile)
        except OSError:
            pass
        raise RuntimeError("HDR output came out BLANK on this machine - keep HDR off "
                           "(clean-up and transcode work without it).")
    log("RENDER done:", outfile)
    return outfile


def _render_compare_ai(path, opts, callbacks, start, dur):
    """A/B for the AI path. The single-pass clean-up hstack can't show an AI result, so:
    (1) render the enhanced range to a temp via the proven render() (AI dispatched there);
    (2) hstack the untouched original range beside it. Both sides are normalised to a common
    display height and to the SOURCE fps (so RIFE's extra frames don't desync the stack) -
    the comparison judges spatial quality, which is the hard call ('did it help, or go plastic?')."""
    sweep_old_temp()
    info = probe_video(path)
    h = min(info["height"] or 720, 1080) or 720          # per-side display height
    fps = info["fps"] or 24.0
    out_dur = dur or None
    work = make_temp()
    try:
        # 1) Enhanced range to a temp file (full AI pipeline; HDR stripped - mixing bt2020 PQ
        #    and SDR in one hstack frame is invalid, and compare is about detail, not colour vol).
        enh_opts = dict(opts)
        enh_opts["hdr"] = False
        enh_opts["outputDir"] = work
        callbacks.progress("compare", 0, "Rendering the AI side (first run loads models - be patient)", "")
        enhanced = render(path, enh_opts, callbacks, start=start, dur=dur, preview=True)
        if enhanced is None or _cancel.is_set():        # cancelled mid-render
            return None

        # 2) hstack [original | enhanced], both scaled to height h and resampled to source fps.
        container = opts.get("container", "mkv")
        crf = str(opts.get("crf", "21"))
        preset = str(opts.get("preset", "medium"))
        codec = opts.get("codec", "x265")
        enc_key = choose_encoder(opts.get("gpuMode", "auto"), codec)
        vargs, note = build_video_args(enc_key, codec, crf, preset, container)
        base = os.path.splitext(os.path.basename(path))[0]
        out_dir = (opts.get("outputDir") or "").strip() or os.path.dirname(path)
        os.makedirs(out_dir, exist_ok=True)
        outfile = _unique_path(os.path.join(out_dir, sanitize(base) + " [AI compare]." + container))

        # format=yuv420p on BOTH sides is REQUIRED: the AI temp is 10-bit (VPY emits YUV420P10)
        # while the source is usually 8-bit, and hstack rejects mismatched pixel formats. (The
        # non-AI compare doesn't need this - it splits a single input, so formats already match.)
        fc = ("[0:v]scale=-2:%d:flags=bicubic,format=yuv420p,fps=%.6f,setsar=1[o];"
              "[1:v]scale=-2:%d:flags=bicubic,format=yuv420p,fps=%.6f,setsar=1[e];"
              "[o][e]hstack=inputs=2:shortest=1[out]") % (h, fps, h, fps)

        cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
        if start:
            cmd += ["-ss", str(start)]
        if dur:
            cmd += ["-t", str(dur)]
        cmd += ["-i", path, "-i", enhanced, "-filter_complex", fc, "-map", "[out]", "-map", "0:a:0?"]
        if start:
            cmd += ["-avoid_negative_ts", "make_zero"]
        cmd += vargs + ["-c:a", "aac", "-b:a", "192k"]
        if container == "mp4":
            cmd += ["-movflags", "+faststart"]
        cmd += ["-nostats", "-progress", "pipe:1", outfile]

        log("AI COMPARE stack:", "| enc:", note, "| range:", start or 0, "+", dur or "end")
        callbacks.progress("compare", 0, "Building the A/B comparison (" + note + ")", note)
        cur = {}
        err_tail = []

        def on_line(line):
            if "=" not in line:
                if line:
                    log("[ffmpeg]", line[:300])
                    err_tail.append(line[:200])
                    del err_tail[:-6]
                return
            k, v = line.split("=", 1)
            cur[k] = v
            if k != "progress":
                return
            try:
                secs = int(cur.get("out_time_us") or cur.get("out_time_ms") or 0) / 1_000_000.0
            except Exception:
                secs = 0.0
            if out_dur:
                callbacks.progress("compare", max(0.0, min(99.5, secs / out_dur * 100.0)),
                                   mmss(secs) + " / " + mmss(out_dur), note)
            cur.clear()

        rc = run_streaming(cmd, on_line, watch_dir=out_dir)
        if _cancel.is_set():
            try:
                os.remove(outfile)
            except OSError:
                pass
            return None
        if rc != 0 or not os.path.isfile(outfile):
            why = (" - " + " | ".join(err_tail[-3:])) if err_tail else ""
            raise RuntimeError("AI A/B compare failed (rc=%s)%s" % (rc, why or " - see enhancer.log"))
        if FFPROBE and (probe_video(outfile).get("duration") or 0.0) < 0.1:
            try:
                os.remove(outfile)
            except OSError:
                pass
            raise RuntimeError("Compare produced an empty clip - pick an earlier start point.")
        log("AI COMPARE done:", outfile)
        return outfile
    finally:
        drop_temp(work)                                  # removes the enhanced temp + vpy work dirs


def render_compare(path, opts, callbacks, start=None, dur=None):
    """A/B preview: one side-by-side file (left = original, right = enhanced).
    Two modes: clean-up only (single ffmpeg pass, both halves same height) OR, when any AI
    stage is on, the AI-aware two-step path (see _render_compare_ai). Always a short, ranged,
    re-encoded preview."""
    if not FFMPEG:
        raise RuntimeError("ffmpeg not found.")
    if not os.path.isfile(path):
        raise RuntimeError("File not found: " + path)
    # AI/restoration active -> the clean-up-only hstack below can't represent the result; use the AI path.
    if _ai_active(opts):
        return _render_compare_ai(path, opts, callbacks, start, dur)
    sweep_old_temp()
    info = probe_video(path)
    out_dur = dur or None
    src_h = info["height"] or 720
    h = min(src_h or 720, 1080) or 720          # per-side display height

    # enhancement chain = clean-up only (no resize/hdr); both halves end same height
    cmp_opts = dict(opts)
    cmp_opts["hdr"] = False
    cmp_opts["targetHeight"] = "source"
    chain = build_filters(cmp_opts, info["height"])
    enh = (chain + ",") if chain else ""
    fc = ("[0:v]split=2[o][e];"
          "[o]scale=-2:%d:flags=bicubic,setsar=1[ol];"
          "[e]%sscale=-2:%d:flags=lanczos,setsar=1[er];"
          "[ol][er]hstack=inputs=2[out]") % (h, enh, h)

    container = opts.get("container", "mkv")
    crf = str(opts.get("crf", "21"))
    preset = str(opts.get("preset", "medium"))
    codec = opts.get("codec", "x265")
    enc_key = choose_encoder(opts.get("gpuMode", "auto"), codec)
    vargs, note = build_video_args(enc_key, codec, crf, preset, container)

    base = os.path.splitext(os.path.basename(path))[0]
    out_dir = (opts.get("outputDir") or "").strip() or os.path.dirname(path)
    os.makedirs(out_dir, exist_ok=True)
    outfile = _unique_path(os.path.join(out_dir, sanitize(base) + " [compare]." + container))

    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    if start:
        cmd += ["-ss", str(start)]
    if dur:
        cmd += ["-t", str(dur)]
    cmd += ["-i", path, "-filter_complex", fc, "-map", "[out]", "-map", "0:a:0?"]
    if start:
        cmd += ["-avoid_negative_ts", "make_zero"]
    cmd += vargs + ["-c:a", "aac", "-b:a", "192k"]
    if container == "mp4":
        cmd += ["-movflags", "+faststart"]
    cmd += ["-nostats", "-progress", "pipe:1", outfile]

    log("COMPARE render:", "| filters:", chain or "-", "| enc:", note, "| range:", start or 0, "+", dur or "end")
    callbacks.progress("compare", 0, "Rendering A/B comparison (" + note + ")", note)
    cur = {}
    err_tail = []

    def on_line(line):
        if "=" not in line:
            if line:
                log("[ffmpeg]", line[:300])
                err_tail.append(line[:200])
                del err_tail[:-6]
            return
        k, v = line.split("=", 1)
        cur[k] = v
        if k != "progress":
            return
        try:
            secs = int(cur.get("out_time_us") or cur.get("out_time_ms") or 0) / 1_000_000.0
        except Exception:
            secs = 0.0
        if out_dur:
            callbacks.progress("compare", max(0.0, min(99.5, secs / out_dur * 100.0)),
                               mmss(secs) + " / " + mmss(out_dur), note)
        cur.clear()

    rc = run_streaming(cmd, on_line, watch_dir=out_dir)
    if _cancel.is_set():
        try:
            os.remove(outfile)
        except OSError:
            pass
        return None
    if rc != 0 or not os.path.isfile(outfile):
        why = (" - " + " | ".join(err_tail[-3:])) if err_tail else ""
        raise RuntimeError("A/B compare failed (rc=%s)%s" % (rc, why or " - see enhancer.log"))
    if FFPROBE and (probe_video(outfile).get("duration") or 0.0) < 0.1:
        try:
            os.remove(outfile)
        except OSError:
            pass
        raise RuntimeError("Compare produced an empty clip - pick an earlier start point.")
    log("COMPARE done:", outfile)
    return outfile


# =============================================================================
# IMAGE PATH (v0.10.0) - stills through the same proven vs-mlrt engine.
#
# A still is a 1-frame clip: BestSource opens PNG/JPEG natively (verified on host
# 2026-07-16 - no imwri needed), so an image render is the AI pipeline minus trim,
# audio, RIFE and the temporal restoration stage. Everything here was tested on the
# real installed stack (RTX 4080 12 GB, VapourSynth R76, ORT-DirectML); the notes
# below record what was MEASURED, not assumed.
# =============================================================================

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp")

# Native upscale factor of each image model. Drives the megapixel guard, which must run
# BEFORE any GPU work - a 4x of a 33 MP scan is 531 MP and would simply OOM.
# 'custom' is an ESTIMATE: an arbitrary user ONNX has no discoverable scale, so we assume
# the common 4x. That is deliberately conservative (it can over-estimate a 1x/2x custom
# model and trip the guard early); the error text tells the user to raise imgMaxMp.
IMAGE_MODEL_SCALE = {"photo": 4, "scan": 4, "general": 2, "anime": 2, "custom": 4, "off": 1}


def is_image(path):
    """Extension-based and cheap - no I/O. Used by the UI to route a dropped file."""
    return os.path.splitext(str(path or ""))[1].lower() in IMAGE_EXTS


def probe_image(path):
    """Stills-safe probe -> {"width", "height", "mp", "ok", "err"}.

    Uses the ffprobe STREAM entries only and NEVER duration. This is the whole point:
    ffprobe reports no duration key at all for a PNG and 0.040000 for a JPEG (1 frame at
    25 fps), so every duration-based check reads a perfectly good still as an empty file.
    That is exactly what the v0.9.0 output guard does - see _image_output_ok().
    """
    info = {"width": 0, "height": 0, "mp": 0.0, "ok": False, "err": None}
    if not path or not os.path.isfile(path):
        info["err"] = "File not found: %s" % path
        return info
    if not FFPROBE:
        info["err"] = "ffprobe not found. Install ffmpeg (winget install Gyan.FFmpeg) and restart."
        return info
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "json", path],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            creationflags=NO_WINDOW, timeout=30)
        streams = (json.loads(out.stdout or "{}").get("streams") or [])
        if not streams:
            info["err"] = ("Not a readable image - ffprobe found no image data in this file."
                           " (%s)" % ((out.stderr or "").strip()[-160:] or "no detail"))
            return info
        w = int(streams[0].get("width") or 0)
        h = int(streams[0].get("height") or 0)
        if w <= 0 or h <= 0:
            info["err"] = "Image reports no usable dimensions (%sx%s)." % (w, h)
            return info
        # Report DISPLAY dimensions, not the raw stream: an EXIF-rotated portrait photo has
        # a 3872x2592 landscape stream but is 2592x3872 everywhere a human looks at it.
        # Reporting the raw numbers would put a transposed size in front of the user and a
        # transposed "output will be NxM" estimate. Pixel count (mp) is unaffected.
        if _image_rotation(path) % 180 == 90:
            w, h = h, w
        info["width"], info["height"] = w, h
        info["mp"] = round(w * h / 1e6, 2)
        info["ok"] = True
    except Exception as e:
        info["err"] = "Couldn't read this image: %s" % e
        log("probe_image failed:", repr(e))
    return info


def _image_rotation(path):
    """EXIF / display-matrix rotation in degrees (0, 90, 180, 270). 0 if none or unknown.

    THIS IS NOT OPTIONAL. BestSource does NOT apply the rotation - measured on real camera
    files: it hands back the RAW 3872x2592 landscape frame and even reports Rotation=0,
    while ffprobe says rotation=-90 and ffmpeg's own decoder (and Explorer, and every photo
    viewer) shows it as 2592x3872 portrait. Without correcting it here, every EXIF-rotated
    photo comes out sideways. Both of the real camera JPEGs tested carried rotation=-90, so
    this is the common case, not an edge case.

    Note the rotation is FRAME-level side data on these JPEGs: `-show_entries
    stream_side_data=rotation` returns nothing, `side_data=rotation` returns it.
    """
    if not FFPROBE or not path:
        return 0
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "side_data=rotation", "-of", "json", path],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            creationflags=NO_WINDOW, timeout=30)
        data = json.loads(out.stdout or "{}")
        for section in ("packets_and_frames", "frames", "streams", "packets"):
            for item in (data.get(section) or []):
                for sd in (item.get("side_data_list") or []):
                    if "rotation" in sd:
                        return int(round(float(sd["rotation"]))) % 360
    except Exception as e:
        log("_image_rotation failed (assuming none):", repr(e))
    return 0


def _image_rotate_vf(rot):
    """ffmpeg filter that reproduces the viewer's orientation, or "" for none.

    MEASURED for the common camera/phone case: source with rotation=-90 (=270), decoded
    with -noautorotate then `transpose=1`, is pixel-identical (mean abs diff 0.00) to
    ffmpeg's own auto-rotated decode. transpose=2 scored 77.76 and no-rotation 90.63, so
    the direction is settled, not guessed.
    90 and 180 follow by symmetry - NOT separately measured (no such file to hand).
    """
    rot = int(rot) % 360
    if rot == 270:
        return "transpose=1"                      # 90 clockwise  <- measured
    if rot == 90:
        return "transpose=2"                      # 90 counter-clockwise
    if rot == 180:
        return "transpose=1,transpose=1"
    return ""


def _image_is_deep(path):
    """True if the source carries more than 8 bits per component (16-bit TIFF/PNG scan).
    Decides the output bit depth - see _image_out_args()."""
    if not FFPROBE:
        return False
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=pix_fmt,bits_per_raw_sample", "-of", "json", path],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            creationflags=NO_WINDOW, timeout=30)
        st = (json.loads(out.stdout or "{}").get("streams") or [{}])[0]
        try:
            if int(st.get("bits_per_raw_sample") or 0) > 8:
                return True
        except (TypeError, ValueError):
            pass
        pf = (st.get("pix_fmt") or "").lower()
        # rgb48be / rgba64le / gray16le / yuv420p10le ... all carry a depth token.
        return any(tok in pf for tok in ("10", "12", "14", "16", "48", "64"))
    except Exception:
        return False


def _image_pix_fmt(path):
    """The source's ffmpeg pixel format, lower-cased, or "" if it can't be read."""
    if not FFPROBE or not path:
        return ""
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=pix_fmt", "-of", "json", path],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            creationflags=NO_WINDOW, timeout=30)
        st = (json.loads(out.stdout or "{}").get("streams") or [{}])[0]
        return (st.get("pix_fmt") or "").lower()
    except Exception as e:
        log("_image_pix_fmt failed:", repr(e))
        return ""


def _image_has_alpha(path):
    """True if the source carries real transparency.

    Two routes, because one is not enough: most formats declare it in the pixel format, but a
    palettised PNG reports `pal8` and hides its transparency in a tRNS chunk. Both are checked.

    This matters because the render CANNOT carry alpha through: BestSource hands VapourSynth
    a single clip, the pipeline forces YUV444P16 (a format family with no alpha plane), and
    the y4m that reaches ffmpeg has nowhere to put it. Before v0.11.2 a transparent PNG came
    back silently opaque. The alpha is now resampled from the original and merged back on.
    """
    if imagemeta.pixfmt_has_alpha(_image_pix_fmt(path)):
        return True
    return imagemeta.png_has_trns(path)


# Image pipeline. Shares the proven plugin-loading preamble with the video template; only
# the source-to-RGBS branch, the model stage and the output format differ.
#
# COLOUR (all verified on-host 2026-07-16, this is the quality bar):
#  * VapourSynth frame props take PRECEDENCE over matrix_in/range_in - the _in args are a
#    FALLBACK, used only when the prop is absent or UNSPECIFIED(2). Measured: with
#    _Matrix=5 in the props, matrix_in=1 and matrix_in=5 give byte-identical output.
#    So the video template's `matrix = "709" if clip.height > 600` heuristic is in fact
#    DEAD CODE on any BestSource input - it never reaches zimg. It is still wrong to copy
#    here: it is a video assumption (SD tape vs HD) and would be the value that lands if a
#    still ever arrives with no matrix signalled.
#  * BestSource reports PNG -> RGB24 (_Matrix=0) and JPEG -> YUV42xP8 with _Matrix=5
#    (BT.470BG, the JFIF default) and _Range=FULL. Real camera JPEGs confirm this
#    (yuvj422p / color_range=pc).
#  * The fallback is load-bearing: with no matrix at all, zimg throws
#    "no path between colorspaces (2/2/2 => 0/2/2)". 470bg + full is the JPEG/JFIF
#    convention and the right guess for a still. String forms are used deliberately -
#    this build reports vs.ColorRange.RANGE_FULL == 1, which inverts the usual 0=full
#    doc convention, and "full"/"limited" cannot be misread.
#  * Output is YUV444P16 - 4:4:4, no chroma subsampling (visible on stills as colour
#    fringing on edges/text/skin), 16-bit to survive the model's float output.
#  * y4m carries NO matrix/range tag (measured header:
#    "YUV4MPEG2 C444p16 W640 H480 F25:1 Ip A0:0 XLENGTH=1"), so ffmpeg would silently
#    assume limited-range BT.601. Both ends are therefore pinned to one fixed convention
#    (709/limited) and ffmpeg is told the same via scale=in_color_matrix. Measured
#    round-trip: 709/limited + matching scale = PSNR inf (bit-exact); the same pixels
#    with a mismatched assumption = 27 dB.
VPY_IMAGE_TEMPLATE = _VPY_PREAMBLE + r'''
clip = core.bs.VideoSource(r"{SRC}")
if clip.format.color_family == vs.RGB:
    clip = core.resize.Bicubic(clip, format=vs.RGBS)          # RGB needs no matrix at all
else:
    # Fallback only - real frame props override these and are correct where present.
    clip = core.resize.Bicubic(clip, format=vs.RGBS, matrix_in_s="470bg", range_in_s="full")
BE = Backend.ORT_DML(fp16={FP16})
{DPIR}
{UPSCALE}
{RESIZE}
clip = core.resize.Bicubic(clip, format=vs.YUV444P16, matrix_s="709", range_s="limited")
clip.set_output()
'''


# Tile edge for image mode, in pixels. 256 is MEASURED, not guessed - see _image_tile_kw.
IMAGE_TILE = 256

# System-RAM cost of a render, as a multiple of ONE output RGBS float32 frame (w*h*3*4).
# Measured 2026-07-18: a 5120x2880 -> photo 4x (236 MP) render peaked at 6.4 GB in vspipe, against
# a 2.83 GB single-frame figure -> ~2.3x. The pipeline holds several full-size buffers at once
# (source RGBS, model output, the YUV444P16 conversion), so a one-frame estimate understates the
# real cost by more than half. The same render moved VRAM by only +174 MB, because IMAGE_TILE
# bounds what the GPU ever sees - RAM, not VRAM, is what scales with megapixels here.
IMAGE_RAM_FACTOR = 2.3

# Models that MUST run in fp32. This is not caution - it is a measured failure.
#
#   4xRealWebPhoto_v4_dat2, ORT_DML, 640x480 source, PlaneStats on the model's RGBS output:
#     SOURCE            avg R=0.4797 G=0.5073 B=0.4909 | min=0.000 max=1.000
#     fp16=True         avg R=1.0000 G=1.0000 B=1.0000 | min=1.000 max=1.000  <- SOLID WHITE
#     fp16=False        avg R=0.4856 G=0.5104 B=0.4965 | min=0.000 max=1.000  <- correct
#
# Every value saturates to 1.0 - the classic fp16 overflow -> Inf -> clamp, in the DAT
# transformer's LayerNorm/attention. It does NOT throw: it silently returns a white image,
# which is why _image_looks_flat() exists as a backstop. The video path's CNNs (SPAN, DPIR,
# RealESRGANv2, CUGAN) are proven fine in fp16 and are left alone.
# 'custom' is included because an arbitrary user ONNX may be a transformer too, and a silent
# white image is a far worse outcome than a slower render.
IMAGE_FP32_MODELS = ("photo", "scan", "custom")


def _image_tile_kw(w, h):
    """Tiling args for image mode. ALWAYS tile, at a VRAM-safe fixed edge.

    Rationale (ORT's DirectML EP docs): DML "works most efficiently when tensor shapes are
    known at the time a session is created". The photo models are dynamic-shape exports and
    a photo library is ragged, so a fixed tile pins the input shape AND bounds VRAM. The
    video path's `>= 1080p` threshold is deliberately NOT copied here.

    The tile edge is 256. 128/192/256 are all fine; 256 is chosen because it pins the largest
    fixed shape that stays comfortably within budget. RE-BENCHMARKED 2026-07-18 on an IDLE card
    (RTX 4080 Laptop 12 GB, 4xRealWebPhoto_v4_dat2, ORT_DML **fp32** - the config that actually
    ships, since fp16 returns a solid white image on these DAT models), 640x480 -> 2560x1920:

        tile 128 -> 23.6 s
        tile 192 -> 24.0 s
        tile 256 -> 24.5 s     <- shipped; within 4% of the others
        tile 384 -> 33.2 s     <- slower, but NOT a cliff
        peak VRAM ~910-926 MiB across ALL tile sizes.

    ⚠️ HISTORY - do not reinstate the old numbers. The previous version of this docstring claimed
    "tile 384 -> 223.6 s, 11x slower, past the VRAM cliff" and "no-tile pinned 11648 MiB". BOTH
    were measured with **Plex transcoding on the same GPU** (9.3-9.5 GB contended) AND under fp16,
    which silently produces a white image - i.e. the sweet spot was timed on garbage output on a
    busy card. There is no VRAM cliff at 384: peak VRAM barely moves with tile size, because
    IMAGE_TILE bounds what the GPU ever sees. What scales with megapixels is SYSTEM RAM, not VRAM
    (see IMAGE_RAM_FACTOR). Benchmark GPU work on an idle card or don't benchmark it.

    A fixed tilesize=1024 - the obvious reading of "pin the shape" - is still not the choice here:
    a 256 tile pins a smaller, universally-safe shape and 256 is within 4% of 128 on speed, so
    there is no reason to reach for a bigger tile.

    A bare tilesize=N is also a hard crash on any image smaller than the tile - measured:
    vs-mlrt raises "operator (): tile size larger than clip dimension" on a 640x480 PNG with
    tilesize=1024. Hence the per-dimension clamp. Overlap only blends seams, so it is 0 when
    the image fits in one tile (measured OK both ways).
    """
    w, h = int(w or 0), int(h or 0)
    tw, th = min(IMAGE_TILE, w), min(IMAGE_TILE, h)
    if tw <= 0 or th <= 0:
        return ""                                   # unknown dims: let vs-mlrt decide
    multi_tile = (w > tw) or (h > th)
    return ", tilesize=[%d, %d], overlap=%d" % (tw, th, 16 if multi_tile else 0)


# =============================================================================
# TARGET OUTPUT RESOLUTION  (v0.11.0)
# =============================================================================
# The restoration trick this exists for: run the 4x model (best detail reconstruction),
# then downsample to a sane size. A 4x render downsampled to 2x carries more real detail
# than a native 2x model, because the 4x network reconstructs at a finer grid and the
# downsample averages its errors away instead of magnifying them.
#
# 🔴 DOWNSAMPLING DOES NOT SAVE MEMORY OR TIME. This is the single thing to understand
# before touching this code. VapourSynth assembles the FULL model output frame before the
# resize filter ever sees it, so the RAM peak (measured 6.4 GB at 236 MP) and the GPU time
# are set by the MODEL OUTPUT, not by the target. The target only sets what gets SAVED:
# the final pixel dimensions and the file size.
#   => _image_mp_guard() therefore keeps measuring the MODEL OUTPUT (the intermediate).
#      "Fixing" it to measure the target would let a 236 MP intermediate through unwarned
#      and blow the RAM budget while reporting a comfortable 8 MP.
#   => The UI says this in words, because "target 4K" reads like "makes big sources cheap".
#
# Everything reduces to ONE number: a target LONG EDGE in pixels. That is deliberate - the
# long edge is invariant under a 90-degree rotation, so it is the one measure that means
# the same thing in BestSource's raw orientation and in the display orientation the user
# sees. See _image_target_dims() for how the short edge is then derived.
IMAGE_TARGETS = ("native", "1x", "2x", "4k", "8k", "custom")

# Long-edge pixels for the fixed standards. NOTE THIS IS LONG-EDGE, NOT A BOX FIT: "4k" on a
# 4:3 photo is 3840x2880, not 2880x2160. Box-fitting 3840x2160 would make every non-16:9
# photo (i.e. nearly every photo) come out smaller than the name promises, and a portrait
# shot would land at 1215x2160 - which nobody means by "4K". Long-edge is what photo tools
# mean by a resolution target.
IMAGE_TARGET_LONG_EDGE = {"4k": 3840, "8k": 7680}

# Multiples of the SOURCE's own dimensions.
IMAGE_TARGET_SOURCE_MULT = {"1x": 1.0, "2x": 2.0}

# Sanity floor for a custom long edge. Below this it is almost certainly a typo, and the
# error is far more useful than a 4-pixel file.
IMAGE_TARGET_MIN_PX = 16


def _image_target_long_edge(target, target_px, disp_w, disp_h):
    """Desired output LONG EDGE in pixels; 0 means 'native' (no resize at all).

    disp_w/disp_h are the DISPLAY dims (probe_image's rotation-corrected numbers), because
    "2x" has to mean 2x the picture the user is looking at. For the long edge specifically
    raw and display agree (rotation only swaps the pair), but passing display dims keeps the
    contract honest and survives anyone later adding a box-fit target.
    """
    target = (target or "native").lower()
    if target == "native":
        return 0
    if target in IMAGE_TARGET_SOURCE_MULT:
        return int(round(IMAGE_TARGET_SOURCE_MULT[target] * max(int(disp_w), int(disp_h))))
    if target in IMAGE_TARGET_LONG_EDGE:
        return IMAGE_TARGET_LONG_EDGE[target]
    if target == "custom":
        try:
            px = int(target_px or 0)
        except (TypeError, ValueError):
            px = 0
        if px < IMAGE_TARGET_MIN_PX:
            raise RuntimeError(
                "Custom target is %r - give a long edge of at least %d pixels (e.g. 5000), or "
                "pick one of the preset targets." % (target_px, IMAGE_TARGET_MIN_PX))
        return px
    raise RuntimeError("Unknown target resolution %r (expected %s)."
                       % (target, ", ".join(IMAGE_TARGETS)))


def _image_target_dims(raw_w, raw_h, scale, long_edge):
    """Post-model resize dims in RAW (BestSource) orientation, or None for no resize.

    RAW orientation is what the .vpy works in: BestSource hands back the unrotated frame and
    the EXIF rotation is re-applied later by ffmpeg's transpose (see _image_rotation). So the
    resize must be expressed in raw terms or a rotated portrait photo gets a transposed
    target. The caller swaps back to display dims for anything a human reads.

    Returns None when the target is >= the model output. We NEVER upscale with a resize
    kernel to reach a target - Spline36 invents no detail, it just makes a soft, larger file
    and calls it a resolution. Saving at the model's native size is the honest answer.
    """
    mw, mh = int(raw_w) * int(scale), int(raw_h) * int(scale)
    model_long = max(mw, mh)
    if not long_edge or model_long <= 0 or long_edge >= model_long:
        return None
    if mw >= mh:
        nw = int(long_edge)
        nh = int(round(mh * float(long_edge) / mw))
    else:
        nh = int(long_edge)
        nw = int(round(mw * float(long_edge) / mh))
    # Never produce a zero (a 20000x1 panorama targeted at 100px would round the short edge
    # to 0 and zimg would throw). Clamping the short edge distorts the aspect ratio by at
    # most a sub-pixel amount at these sizes.
    return max(1, nw), max(1, nh)


def _image_resize_stage(dims):
    """The {RESIZE} line for the image .vpy, or "" for none.

    SPLINE36, NOT BICUBIC. The downsample IS where the quality of this whole feature lands -
    a 4x model output reduced to 2x is only worth more than a native 2x model if the
    reduction preserves what the model reconstructed. resize.Bicubic's VapourSynth default
    (b=0, c=0.5, Catmull-Rom) is a fine general kernel but softer through the high
    frequencies on a large reduction, which throws away exactly the fine detail we paid 13
    minutes of GPU time for. Spline36 is the AviSynth/VapourSynth community standard for
    downscaling for that reason: sharper retention than bicubic, and materially less ringing
    than Lanczos on hard edges (Lanczos' longer negative lobes halo on skin/sky boundaries -
    an artefact on a photo, not a feature).
    Runs in RGBS, after the model and before the YUV444P16 conversion, so the reduction is
    done in linear-ish float at full precision rather than after an 8/16-bit round trip.
    """
    if not dims:
        return ""
    return "clip = core.resize.Spline36(clip, width=%d, height=%d)" % (int(dims[0]), int(dims[1]))


def _image_out_args(fmt, quality, deep):
    """(ffmpeg output args, human label) for the chosen still format.

    Bit depth follows the SOURCE (deep = source carries >8 bits). An 8-bit JPEG upscaled by
    a model trained on 8-bit data gains no real tonal information from a 16-bit container -
    it only doubles the file. A 16-bit scan keeps its depth. TIFF/PNG honour this; JPEG is
    8-bit by definition.
    """
    if fmt == "jpg":
        # mjpeg -qscale is 2 (best) .. 31 (worst); map the 1-100 UI scale onto it.
        q = max(2, min(31, int(round(31 - (max(1, min(100, int(quality))) - 1) / 99.0 * 29))))
        return ["-c:v", "mjpeg", "-qscale:v", str(q), "-pix_fmt", "yuvj444p"], "JPEG q%d" % q
    if fmt == "tiff":
        pf = "rgb48le" if deep else "rgb24"          # TIFF is little-endian by convention
        return ["-c:v", "tiff", "-pix_fmt", pf], "TIFF " + pf
    pf = "rgb48be" if deep else "rgb24"              # PNG is big-endian by spec
    return ["-c:v", "png", "-pix_fmt", pf], "PNG " + pf


def _reattach_alpha(outfile, src, rot_vf, deep, fmt, work, callbacks):
    """Resample the source's alpha plane and merge it onto the finished render.

    Returns True if the output now carries alpha. Best-effort: on any failure the enhanced
    RGB file is left exactly as it was, because an opaque photo beats no photo.

    WHY A SECOND PASS. The alpha cannot travel through the main pipeline at all - the clip is
    forced to YUV444P16 for the model and y4m has no alpha channel. So the plane is taken
    from the ORIGINAL file, rotated the same way the pixels were, resampled to the finished
    dimensions, and merged. The read-back is a lossless PNG/TIFF round-trip, so the RGB the
    model produced is not re-compressed - MEASURED bit-identical.

    Spline, not the bilinear stretch competing tools use on alpha: on a hard-edged mask that
    holds the transition band to 1,764 px against bilinear's 2,116, i.e. a crisper cut-out.
    """
    got = probe_image(outfile)
    if not got.get("ok"):
        return False
    pix = imagemeta.alpha_out_pixfmt(deep) if fmt == "png" else ("rgba64le" if deep else "rgba")
    # MUST be beside the output, NOT in `work`. make_temp() lives in %TEMP% (always C:), and
    # os.replace across volumes raises WinError 17 on Windows - so building here and replacing
    # onto a D:/external/NAS output silently lost transparency for every user whose photos are
    # not on the system drive. See imagemeta.sidecar_tmp.
    tmp = imagemeta.sidecar_tmp(outfile, ".alpha.part")
    cmd = ('"%s" -y -hide_banner -loglevel error -i "%s" -i "%s" -filter_complex "%s" '
           '-map "[v]" -frames:v 1 -c:v %s -pix_fmt %s "%s"'
           % (FFMPEG, outfile, src,
              imagemeta.alpha_filter_complex(got["width"], got["height"], rot_vf),
              "png" if fmt == "png" else "tiff", pix, tmp))
    log("ALPHA MERGE:", cmd)
    tail = []

    def on_line(line):
        if line:
            log("[alpha]", line[:300])
            tail.append(line[:200])
            del tail[:-4]

    try:
        rc = run_streaming('cmd /c "' + cmd + '"', on_line, stall=300,
                           watch_dir=os.path.dirname(tmp))
        if _cancel.is_set():
            return False                       # caller re-checks and returns the cancel path
        if rc != 0 or not os.path.isfile(tmp) or os.path.getsize(tmp) == 0:
            raise RuntimeError("rc=%s %s" % (rc, " | ".join(tail[-2:])))
        os.replace(tmp, outfile)
        return True
    except Exception as e:
        log("alpha re-attach failed, keeping the opaque render:", repr(e))
        if not _cancel.is_set():
            try:
                callbacks.warn("The source was transparent, but re-attaching the transparency "
                               "failed - the enhanced image has been saved without it. "
                               "See enhancer.log.")
            except Exception:
                pass
        return False
    finally:
        # Never leave a .alpha.part beside the user's photos, on any path.
        try:
            if os.path.isfile(tmp):
                os.remove(tmp)
        except OSError:
            pass


def _image_looks_flat(path):
    """True if a still is one flat colour. Returns None if it can't tell.

    looks_blank() is useless here: it seeks to 33%/66% of the DURATION, and a still has
    none, so it checks nothing and reports False - a green light for a blank render. This
    reads the single frame directly instead.

    This is a real backstop, not a theoretical one: with fp16=True the DAT model returns a
    solid white image and every other check passes (rc=0, right dimensions, plausible file).
    Only a pixel check catches it.
    """
    if not FFMPEG:
        return None
    try:
        r = subprocess.run(
            [FFMPEG, "-nostdin", "-i", path, "-frames:v", "1",
             "-vf", "signalstats,metadata=print", "-f", "null", "-"],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            creationflags=NO_WINDOW, timeout=120)
        out = (r.stderr or "") + (r.stdout or "")

        def g(k):
            m = re.search(r"signalstats\.%s=([\d.]+)" % k, out)
            return float(m.group(1)) if m else None
        ymin, ymax = g("YMIN"), g("YMAX")
        if ymin is None or ymax is None:
            return None
        return (ymax - ymin) < 2.0
    except Exception:
        return None


def _image_output_ok(outfile):
    """Image-specific output-integrity guard. NEVER tests duration.

    The v0.9.0 guard (`probe_video(outfile)["duration"] < 0.1`) destroys every image: PNG
    reports no duration key at all -> 0.0, JPEG reports 0.040000. Both are < 0.1, so a
    perfectly good render is deleted and reported as a failure. Assert on what actually
    describes a still instead: it exists, it is not a stub, and it has real dimensions.
    """
    if not os.path.isfile(outfile):
        return False, "no output file was written"
    size = os.path.getsize(outfile)
    if size < 1024:
        return False, "the output is only %d bytes (a stub, not an image)" % size
    if FFPROBE:
        got = probe_image(outfile)
        if not got["ok"]:
            return False, "the output isn't a readable image (%s)" % (got["err"] or "unknown")
    return True, ""


def _image_upscale_stage(model, tile_kw, ai_deps, callbacks, note):
    """The {UPSCALE} line for the image .vpy, plus the model's scale factor.
    Fetches photo/scan weights on first use; general/anime reuse the bundled vsmlrt
    wrappers; custom reads the existing custom-ONNX folder."""
    if model == "off":
        return "", 1
    if model in ("photo", "scan"):
        try:
            path = ai_deps.ensure_photo_model(
                model, lambda t, p=0: callbacks.progress("image", p, t, note))
        except Exception as e:
            raise RuntimeError(
                "Couldn't fetch the %s model (needs internet on first use): %s - retry, or "
                "pick another model." % (model, e))
        return ('clip = inference(clip, network_path=r"%s", backend=BE%s)' % (path, tile_kw),
                IMAGE_MODEL_SCALE[model])
    if model == "general":
        # Bundled with the model pack already - no fetch. Same call the video path proved,
        # but tiled: these wrappers take tilesize/overlap too, and the video path only ever
        # feeds them small frames. A 10 MP photo untiled would exhaust VRAM.
        return ("clip = vsmlrt.RealESRGANv2(clip, "
                "model=vsmlrt.RealESRGANv2Model.animevideo_xsx2, backend=BE" + tile_kw + ")", 2)
    if model == "anime":
        return ("clip = vsmlrt.CUGAN(clip, noise=0, scale=2, backend=BE" + tile_kw + ")", 2)
    if model == "custom":
        cdir = os.path.join(ai_deps.AI_DIR, "vapoursynth64", "plugins", "models", "custom")
        os.makedirs(cdir, exist_ok=True)
        # Fail early and clearly: without this the .vpy asserts and the only thing the user
        # sees is ffmpeg's cryptic "invalid data on pipe:0" (the v0.6.3 lesson).
        if not glob.glob(os.path.join(ai_deps.AI_DIR, "**", "custom", "*.onnx"), recursive=True):
            raise RuntimeError(
                "Custom ONNX is selected, but no .onnx model is in the custom folder. Drop one "
                "into:\n  " + cdir + "\nthen try again - or pick a built-in model.")
        return (
            'cands = sorted(glob.glob(os.path.join(r"%s", "**", "custom", "*.onnx"), recursive=True))\n'
            "assert cands, 'No ONNX found - drop a model into models/custom/'\n"
            "clip = inference(clip, network_path=cands[0], backend=BE%s)" % (ai_deps.AI_DIR, tile_kw),
            IMAGE_MODEL_SCALE["custom"])
    raise RuntimeError("Unknown image model %r (expected photo/scan/general/anime/custom/off)."
                       % model)


def _image_mp_guard(w, h, scale, max_mp, model):
    """Refuse an impossible render with real numbers instead of letting the GPU OOM.

    A 4x of a 600 dpi A4 scan (4960x7016) is 19840x28064 = 557 MP; as RGBS float32 that is
    ~6.7 GB for the output tensor alone, before the model's working set, on a 12 GB card.
    Tiling the INPUT doesn't save it - the assembled OUTPUT still has to be held.

    🔴 `scale` IS THE MODEL'S SCALE, AND IT MUST STAY THAT WAY. Do not "fix" this to measure
    the imgTarget resolution. The target resize (v0.11.0) happens AFTER the model, so the
    full model output is assembled in RAM regardless of it - a 236 MP intermediate costs 6.4
    GB whether it is saved at 236 MP or downsampled to 8 MP first. Measuring the target here
    would report a comfortable 8 MP, wave the render through, and hand the user the exact
    out-of-memory this guard exists to prevent. The intermediate is what costs.
    """
    out_mp = (w * h * scale * scale) / 1e6
    if max_mp and out_mp > max_mp:
        # Be honest about where the scale came from. For the built-ins it is a fact; for
        # 'custom' it is a guess (an arbitrary user ONNX has no discoverable scale, so
        # IMAGE_MODEL_SCALE assumes the common 4x). Stating "custom is 4x" as fact would be a
        # lie to anyone running a 1x or 2x custom model, and this guard is the only thing
        # standing between them and their render - so tell them it's an assumption and how to
        # get past it.
        if model == "custom":
            why = ("Custom ONNX has no readable scale factor, so this ASSUMES the usual 4x - if "
                   "your model is really 1x or 2x the true output is only %.0f or %.0f MP and this "
                   "refusal is wrong. Raise 'Size limit' under Output to run it anyway."
                   % (out_mp / 16.0, out_mp / 4.0))
        else:
            why = ("Raise 'Size limit' under Output to allow it, pick a smaller model (%s is %dx), "
                   "or resize the source down first." % (model, scale))
        # Be accurate about the resource. The old text said "the GPU would almost certainly run out
        # of memory" - an assertion nobody had measured, and it named the WRONG resource. Measured
        # 2026-07-18 on a 5120x2880 -> 4x (236 MP) render: VRAM moved 11531 -> 11705 MiB (+174 MB,
        # and it started with only ~750 MB free), while vspipe held 6.4 GB of SYSTEM RAM. Tiling
        # (IMAGE_TILE) bounds VRAM to tile-sized tensors; VapourSynth assembles the full frame in
        # RAM. So the cost that scales with megapixels is RAM.
        #   RAM_FACTOR: one RGBS float32 frame is out_mp*3*4 bytes = 2.83 GB at 236 MP, but the
        #   pipeline holds several (source RGBS, model output, the YUV444P16 conversion) - measured
        #   peak was 6.4 GB, i.e. ~2.3x the single-frame figure. Estimating from one frame would
        #   understate it by more than half, so calibrate off the measurement.
        ram_gb = out_mp * 1e6 * 3 * 4 * IMAGE_RAM_FACTOR / 1e9
        raise RuntimeError(
            "That would be a %.0f megapixel image (%dx%d at %dx = %dx%d), over your %d MP limit.\n"
            "Expect roughly %.1f GB of system RAM (measured, not VRAM - the GPU only ever sees "
            "%dx%d tiles). %s"
            % (out_mp, w, h, scale, w * scale, h * scale, max_mp,
               ram_gb, IMAGE_TILE, IMAGE_TILE, why))
    return out_mp


def render_image(path, opts, callbacks):
    """Enhance ONE still. Returns the output file path; raises RuntimeError with a
    human-readable message on failure.

    opts (all optional):
      imgModel   photo|scan|general|anime|custom|off   (default photo)
      imgDpir    off|deblock|denoise|both              (default off)
      imgFormat  png|jpg|tiff                          (default png)
      imgQuality 1-100, jpg only                       (default 92)
      imgMaxMp   output megapixel guard                (default 200)
      imgTarget  native|1x|2x|4k|8k|custom             (default native)
      imgTargetPx long-edge px, imgTarget=="custom" only
      outDir     str|None (None = alongside the source)

    imgTarget resizes AFTER the model (run 4x for detail, save at a sane size). It changes
    only the saved dimensions and file size - NOT the RAM or the render time, both of which
    are set by the model output. See the TARGET OUTPUT RESOLUTION block above.

    callbacks: .progress(kind, pct, detail, note) with kind="image", .warn(msg), .log(msg).
    """
    if not FFMPEG:
        raise RuntimeError("ffmpeg not found. Install it (winget install Gyan.FFmpeg) and restart.")
    if not os.path.isfile(path):
        raise RuntimeError("File not found: " + str(path))
    if not is_image(path):
        raise RuntimeError("Not an image file (%s). Supported: %s"
                           % (os.path.splitext(path)[1] or "no extension", ", ".join(IMAGE_EXTS)))

    info = probe_image(path)
    if not info["ok"]:
        raise RuntimeError(info["err"] or "Couldn't read this image.")
    w, h = info["width"], info["height"]

    model = (opts.get("imgModel") or "photo").lower()
    dpir_mode = (opts.get("imgDpir") or "off").lower()
    if dpir_mode not in ("off", "deblock", "denoise", "both"):
        raise RuntimeError("Unknown repair mode %r (expected off, deblock, denoise or both)."
                           % dpir_mode)
    fmt = (opts.get("imgFormat") or "png").lower()
    if fmt == "jpeg":
        fmt = "jpg"
    if fmt not in ("png", "jpg", "tiff"):
        raise RuntimeError("Unknown output format %r (expected png, jpg or tiff)." % fmt)
    try:
        quality = int(opts.get("imgQuality") or 92)
    except (TypeError, ValueError):
        quality = 92
    try:
        max_mp = int(opts.get("imgMaxMp") or 200)
    except (TypeError, ValueError):
        max_mp = 200
    target = (opts.get("imgTarget") or "native").lower()
    if target not in IMAGE_TARGETS:
        raise RuntimeError("Unknown target resolution %r (expected %s)."
                           % (target, ", ".join(IMAGE_TARGETS)))
    target_px = opts.get("imgTargetPx")

    if model == "off" and dpir_mode == "off":
        callbacks.warn("No model and no repair selected - this will just convert the file "
                       "to %s, not enhance it." % fmt.upper())

    import ai_deps
    vsp = ai_deps.vspipe_path()
    if not vsp:
        raise RuntimeError("AI pack not installed - Settings > AI upscale > Install. "
                           "(Image mode runs on the same VapourSynth engine.)")

    sweep_old_temp()
    scale = IMAGE_MODEL_SCALE.get(model, 1)
    _image_mp_guard(w, h, scale, max_mp, model)      # rotation-invariant (pixel count)

    # The tile must be sized against the RAW clip VapourSynth actually sees, not the display
    # dims probe_image reports: BestSource doesn't apply the EXIF rotation, so for a rotated
    # portrait photo the two are transposed. Getting this backwards would ask for a tile
    # wider than the clip on small rotated images -> "tile size larger than clip dimension".
    rot = _image_rotation(path)
    raw_w, raw_h = (h, w) if rot % 180 == 90 else (w, h)
    tile_kw = _image_tile_kw(raw_w, raw_h)

    # Target resolution. Computed against the DISPLAY dims (what the user sees and asked for),
    # applied in RAW dims (what the .vpy works in) - the two are transposed on a rotated photo.
    long_edge = _image_target_long_edge(target, target_px, w, h)
    resize_dims = _image_target_dims(raw_w, raw_h, scale, long_edge)
    if resize_dims:
        final_w, final_h = resize_dims
        if rot % 180 == 90:                          # back to display orientation for humans
            final_w, final_h = final_h, final_w
    else:
        final_w, final_h = w * scale, h * scale
        if long_edge and long_edge > max(final_w, final_h):
            # Asked for more than the model produces. Say so rather than silently ignoring it,
            # and don't fake it with a resize kernel - that adds pixels, not detail.
            callbacks.warn(
                "Target %s (%d px long edge) is larger than the %s model's own output (%dx%d), "
                "so it's saved at the model's native size. A resize can't add detail the model "
                "didn't reconstruct." % (target, long_edge, model, final_w, final_h))
    resize = _image_resize_stage(resize_dims)
    note = "%s  %dx%d -> %dx%d" % (model, w, h, final_w, final_h)
    if resize_dims:
        note += "  (%dx model, downsampled)" % scale

    # DPIR neural repair, same calls/strengths as the video path. "both" = deblock THEN denoise.
    _d = []
    if dpir_mode in ("deblock", "both"):
        _d.append("clip = vsmlrt.DPIR(clip, strength=30.0, "
                  "model=vsmlrt.DPIRModel.drunet_deblocking_color, backend=BE" + tile_kw + ")")
    if dpir_mode in ("denoise", "both"):
        _d.append("clip = vsmlrt.DPIR(clip, strength=8.0, "
                  "model=vsmlrt.DPIRModel.drunet_color, backend=BE" + tile_kw + ")")
    dpir = "\n".join(_d)

    upscale, _scale = _image_upscale_stage(model, tile_kw, ai_deps, callbacks, note)

    # fp32 for the DAT transformers - fp16 silently returns a white image (IMAGE_FP32_MODELS).
    fp16 = model not in IMAGE_FP32_MODELS

    work = make_temp()
    try:
        vpy = os.path.join(work, "image.vpy")
        with open(vpy, "w", encoding="utf-8") as fh:
            fh.write(VPY_IMAGE_TEMPLATE.format(AIDIR=ai_deps.AI_DIR, SRC=path,
                                               FP16=fp16, DPIR=dpir, UPSCALE=upscale,
                                               RESIZE=resize))

        base = os.path.splitext(os.path.basename(path))[0]
        out_dir = (opts.get("outDir") or "").strip() or os.path.dirname(os.path.abspath(path))
        os.makedirs(out_dir, exist_ok=True)
        outfile = _unique_path(os.path.join(out_dir, sanitize(base) + " [enhanced]." + fmt))
        # Fail here, in milliseconds, rather than after a 13-minute render with a WinError 3
        # from inside ffmpeg that names the wrong problem.
        check_out_path(outfile, callbacks)

        deep = _image_is_deep(path)
        # Transparency and EXIF both have to be re-attached AFTER the render - neither can
        # survive the y4m pipe. Default on; both are cheap and both are what the user expects.
        src_alpha = _image_has_alpha(path)
        keep_alpha = src_alpha and opts.get("imgKeepAlpha", True)
        keep_exif = bool(opts.get("imgKeepExif", True))
        if src_alpha and fmt == "jpg":
            keep_alpha = False
            callbacks.warn("This image has transparency and JPEG cannot store it - the "
                           "transparent areas will be flattened. Save as PNG to keep them.")
        # NB: `note` is deliberately NOT decorated with "+alpha" here. v0.11.2 did, from
        # INTENT, and never revised it - so a failed re-attach showed "...transparency failed"
        # and "+alpha" in the same sentence. It is appended after the merge actually succeeds.

        out_args, out_label = _image_out_args(fmt, quality, deep)
        # scale=in_color_matrix/in_range tells ffmpeg how to read the y4m, which carries no
        # such tag. This pairing is what makes the round-trip bit-exact - do not drop it.
        # The transpose re-applies the EXIF rotation BestSource dropped (see _image_rotation);
        # ffmpeg can't auto-rotate here because its input is a bare y4m with no metadata.
        _rot_vf = _image_rotate_vf(rot)
        vf = "scale=in_color_matrix=bt709:in_range=limited"
        if _rot_vf:
            vf += "," + _rot_vf
        pipeline = ('"%s" -c y4m "%s" - | "%s" -y -hide_banner -loglevel error -i pipe:0 '
                    '-vf "%s" -frames:v 1 %s -nostats "%s"'
                    % (vsp, vpy, FFMPEG, vf, " ".join(out_args), outfile))

        callbacks.progress("image", 0, "Starting (first run loads the model - be patient)", note)
        log("IMAGE RENDER:", pipeline)
        err_tail = []

        def on_line(line):
            if not line:
                return
            log("[img]", line[:300])
            err_tail.append(line[:200])
            del err_tail[:-8]

        rc = run_streaming("cmd /c \"" + pipeline + "\"", on_line, stall=900,
                           watch_dir=out_dir)
        if _cancel.is_set():
            try:
                os.remove(outfile)
            except OSError:
                pass
            return None

        ok, why_not = _image_output_ok(outfile) if rc == 0 else (False, "")
        if rc != 0 or not ok:
            detail = (" - " + " | ".join(err_tail[-3:])) if err_tail else ""
            blob = " ".join(err_tail).lower()
            if any(k in blob for k in ("out of memory", "outofmemory", "failed to allocate",
                                       "device memory", "insufficient", "d3d12", "dxgi")):
                detail += ("  [The GPU ran out of memory on this image. Try a smaller model, "
                           "resize the source down, or close other GPU apps.]")
            if os.path.isfile(outfile):
                try:
                    os.remove(outfile)
                except OSError:
                    pass
            raise RuntimeError("Image enhance failed (rc=%s%s)%s"
                               % (rc, ", " + why_not if why_not else "", detail))

        # Blank-output backstop. Only fires when the SOURCE had real detail but the output
        # came back flat - so a genuinely single-colour source can't false-positive. This
        # catches a model that silently emits a constant image (measured: fp16 on DAT).
        if model != "off" and _image_looks_flat(outfile) is True \
                and _image_looks_flat(path) is False:
            try:
                os.remove(outfile)
            except OSError:
                pass
            raise RuntimeError(
                "The %s model returned a blank (single-colour) image from a source that has "
                "detail - so the render is wrong, not just poor. This is what an fp16 overflow "
                "in the model looks like. Please report it with enhancer.log; meanwhile try "
                "another model." % model)

        # ---- post-render re-attachment -------------------------------------------------
        # Everything below is best-effort and additive. The render has already SUCCEEDED at
        # this point; nothing here may take that away from the user. Each step either
        # improves the file or leaves it exactly as it was.
        extras = []
        if keep_alpha:
            callbacks.progress("image", 97, "Re-attaching transparency", note)
            if _reattach_alpha(outfile, path, _rot_vf, deep, fmt, work, callbacks):
                extras.append("alpha")
                out_label += " + alpha"
                note += "  +alpha"
        if keep_exif:
            # Orientation is neutralised inside copy_exif - the pixels are already rotated,
            # so copying the tag verbatim would make every viewer rotate a second time.
            if imagemeta.copy_exif(path, outfile, log=log):
                extras.append("EXIF")
            elif fmt == "tiff" and imagemeta.read_exif(path):
                # The source HAS metadata and we simply cannot write it to this container.
                # Silence here reads as "this photo had no EXIF", which is a different and
                # wrong story. See BACKLOG D-14.
                callbacks.warn("EXIF could not be written to a TIFF - the enhanced image has "
                               "been saved without it. Choose JPEG or PNG to keep the camera, "
                               "date and GPS fields.")
        if extras:
            log("IMAGE RENDER preserved:", ", ".join(extras))

        # Cancel is checked again here: the post-render steps above run their own ffmpeg pass,
        # and v0.11.2 would sail past a cancel that landed during them and report "Done".
        if _cancel.is_set():
            try:
                os.remove(outfile)
            except OSError:
                pass
            return None

        got = probe_image(outfile)
        callbacks.progress("image", 100, "Done - %dx%d %s" % (got["width"], got["height"],
                                                              out_label), note)
        log("IMAGE RENDER done:", outfile, "%dx%d" % (got["width"], got["height"]))
        return outfile
    finally:
        drop_temp(work)
