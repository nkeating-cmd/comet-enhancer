"""Comet Enhancer - desktop app (pywebview shell).

Dev run:   py app.py        (add --debug for devtools)
Packaged:  dist/CometEnhancer/CometEnhancer.exe  (see build.ps1)
"""

import base64
import ctypes
import json
import os
import subprocess
import sys
import threading
import time


def resource_path(*parts):
    """Path to bundled read-only resources (ui/, assets/) - PyInstaller-aware."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


sys.path.insert(0, resource_path("core"))
import enhance_core as core  # noqa: E402
import ai_deps  # noqa: E402

import webview  # noqa: E402
from webview.dom import DOMEventHandler  # noqa: E402

SETTINGS_PATH = os.path.join(core.DATA_DIR, "settings.json")
ICON_PATH = resource_path("assets", "app.ico")
APP_VERSION = "0.11.5"
# ai_deps advertises this on every HTTP request it makes. Pushed in rather than parsed out of
# this file, because a frozen build has no app.py on disk to parse - and frozen is the only
# build that ever downloads anything.
ai_deps.set_version(APP_VERSION)
APP_ID = "KYT.CometEnhancer"

# Images mode. The engine owns the real list; mirror it only as a fallback so drag-drop routing
# still works against an engine that predates the image contract.
IMAGE_EXTS = getattr(core, "IMAGE_EXTS",
                     (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"))


def _is_image(path):
    fn = getattr(core, "is_image", None)
    if callable(fn):
        try:
            return bool(fn(path))
        except Exception as e:
            core.log("core.is_image failed, falling back to the extension:", repr(e))
    return os.path.splitext(path or "")[1].lower() in tuple(IMAGE_EXTS)


def _data_uri(path):
    """Inline an image as a data: URI. The UI is served over pywebview's local HTTP server, which
    can't load file:// subresources - so preview bytes have to travel in-band."""
    with open(path, "rb") as fh:
        return "data:image/jpeg;base64," + base64.b64encode(fh.read()).decode("ascii")


# Longest edge of the source preview, in pixels. The card is ~480 CSS px wide, so 1024 covers a
# 2x display with room to spare and keeps the payload in the low hundreds of KB.
PREVIEW_MAX_EDGE = 1024
PREVIEW_JPEG_Q = 4          # mjpeg -q:v scale is 2 (best) .. 31 (worst); 4 is ~q85-88.


def _build_image_preview(path, max_edge=PREVIEW_MAX_EDGE):
    """Downscaled JPEG of a source still as a data: URI -> (uri, src_w, src_h, out_w, out_h, bytes).

    NEVER base64 the original. A 34 MP TIFF is ~200 MB on disk and ~270 MB base64'd; that goes
    through evaluate_js as a single JS string literal and would stall the bridge for the whole
    time it takes to parse. ffmpeg downscales to a card-sized JPEG first and only that travels.

    ORIENTATION IS THE LOAD-BEARING PART. BestSource ignores EXIF rotation, so render_image
    re-applies it with _image_rotate_vf(_image_rotation(path)). This preview decodes with
    -noautorotate and applies THAT SAME PAIR, rather than leaning on ffmpeg's own autorotate.
    The point isn't that autorotate would be wrong - it's that the preview and the output now
    derive their orientation from one function, so they cannot drift apart. A preview that
    disagrees with the render is worse than no preview: it lies.
    """
    if not core.FFMPEG:
        raise RuntimeError("ffmpeg not found - can't build the preview.")
    info = core.probe_image(path)
    if not info.get("ok"):
        raise RuntimeError(info.get("err") or "Couldn't read that image.")
    # probe_image reports DISPLAY dims (already rotation-corrected), which is what we scale to.
    w, h = int(info["width"]), int(info["height"])
    long_edge = max(w, h)
    if long_edge > max_edge:
        f = max_edge / float(long_edge)
        tw, th = max(2, int(round(w * f)) & ~1), max(2, int(round(h * f)) & ~1)
    else:
        tw, th = max(2, w & ~1), max(2, h & ~1)     # yuvj420p needs even dimensions

    rot_vf = core._image_rotate_vf(core._image_rotation(path))
    vf = (rot_vf + "," if rot_vf else "") + "scale=%d:%d:flags=lanczos" % (tw, th)
    tmp = core.make_temp()
    try:
        dst = os.path.join(tmp, "preview.jpg")
        r = subprocess.run(
            [core.FFMPEG, "-y", "-v", "error", "-noautorotate", "-i", path, "-vf", vf,
             "-frames:v", "1", "-q:v", str(PREVIEW_JPEG_Q), "-pix_fmt", "yuvj420p", dst],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            creationflags=getattr(core, "NO_WINDOW", 0), timeout=180)
        # Existence + bytes, NEVER ffprobe duration: a still reports no duration (PNG) or 0.04 s
        # (JPEG), which is the landmine that ate v0.9.0's image outputs.
        if r.returncode != 0 or not os.path.isfile(dst) or os.path.getsize(dst) < 64:
            raise RuntimeError((r.stderr or "").strip()[-200:] or "ffmpeg couldn't decode it.")
        return _data_uri(dst), w, h, tw, th, os.path.getsize(dst)
    finally:
        core.drop_temp(tmp)


# ---- batch ----------------------------------------------------------------------
# Files probed during a folder scan before we stop measuring and start sampling. Each probe is an
# ffprobe subprocess (~40-60 ms), so an unbounded scan of a 5,000-photo library would sit there for
# minutes before the user saw anything.
BATCH_SCAN_PROBE_MAX = 400

# Seconds of GPU time per INPUT megapixel, per model. Anchored on the only two real measurements
# this project has (RTX 4080 Laptop 12 GB, idle card, 640x480 = 0.307 MP):
#     photo   (4xRealWebPhoto_v4_dat2, DAT 4x, fp32)  ~24 s  ->  ~78 s/MP
#     general (RealESRGAN AnimeVideo, 2x)             ~12 s  ->  ~39 s/MP
# scan/custom share photo's architecture and anime shares general's, so they inherit the rate -
# INFERRED, not measured. The whole model is LINEAR in input pixels, which is the right shape for
# tiled inference (fixed 256 tiles, so tile count tracks area), but nobody on this machine has ever
# run a 10 MP photo to completion. Treat the output as an order of magnitude, and say so in the UI.
BATCH_SEC_PER_MP = {"photo": 78.0, "scan": 78.0, "custom": 78.0,
                    "general": 39.0, "anime": 39.0, "off": 2.0}


def _batch_out_dir(folder, user_dir):
    """Where a batch writes: the user's chosen folder, else <source>\\enhanced.

    Never alongside the originals by default. This also underwrites the scan's top-level-only
    rule: 'enhanced' is a subfolder, and subfolders aren't scanned, so a second run over the same
    folder cannot feed the first run's outputs back in as input.
    """
    return (user_dir or "").strip() or os.path.join(folder, "enhanced")


_window = None
_api = None
_dom_bound = False
_job_thread = None
_job_lock = threading.Lock()
_settings_lock = threading.Lock()
_preview_lock = threading.Lock()
_preview_token = 0
_scan_lock = threading.Lock()
_scan_token = 0


def _load_settings_unlocked():
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def _save_settings_unlocked(d):
    # Write to a sibling and rename. json.dump straight onto SETTINGS_PATH truncates the file
    # first, so a crash or a full disk mid-write leaves an empty or half-written settings.json
    # and the user silently loses every profile and preference. os.replace is atomic on NTFS.
    tmp = SETTINGS_PATH + ".part"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=2)
        os.replace(tmp, SETTINGS_PATH)
    except Exception as e:
        core.log("save_settings failed:", repr(e))
        try:
            if os.path.isfile(tmp):
                os.remove(tmp)
        except OSError:
            pass


def load_settings():
    with _settings_lock:
        return _load_settings_unlocked()


def save_settings(d):
    with _settings_lock:
        _save_settings_unlocked(d)


def update_settings(mutate):
    """Read-modify-write the settings file under ONE lock. Returns the new dict.

    The lock used to cover the write only, so every caller did an UNLOCKED read, mutated a
    local copy, then took the lock to write it back. pywebview dispatches each bridge call on
    its own thread, so two settings-touching actions landing together - saving a profile while
    a render remembers a recent file, say - both read the same starting dict and the later
    write silently discards the earlier change. No error, the setting just evaporates.
    Every read-modify-write caller must go through here.
    """
    with _settings_lock:
        s = _load_settings_unlocked()
        try:
            mutate(s)
        except Exception as e:
            core.log("update_settings mutate failed:", repr(e))
            return s
        _save_settings_unlocked(s)
        return s


def _profiles_to_file(path, profs):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"cometEnhancerProfiles": profs}, fh, indent=2)


def _profiles_from_file(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    inc = data.get("cometEnhancerProfiles") if isinstance(data, dict) else None
    if inc is None and isinstance(data, dict):
        inc = data                     # tolerate a bare {name: opts} map
    return inc if isinstance(inc, dict) else {}


def push(event):
    if _window is None:
        return
    try:
        _window.evaluate_js("CE.onEvent(%s)" % json.dumps(event))
    except Exception as e:
        core.log("push failed:", repr(e))


class Callbacks:
    def __init__(self, kind):
        self.kind = kind          # "preview" | "run" | "hdrcheck" | "compare" | "clip" | "image"
        self._warned = False

    # Defaults so a caller that passes fewer args (the image engine emits kind="image" first)
    # can't take the job down with a TypeError from inside a worker thread.
    def progress(self, phase=None, pct=None, detail=None, note=None):
        push({"type": "progress", "kind": self.kind, "phase": phase,
              "percent": pct, "detail": detail, "note": note})

    def warn(self, msg):
        push({"type": "warn", "message": msg})


def _remember_recent(path):
    def _mut(s):
        rec = [p for p in s.get("recent", []) if p != path and os.path.isfile(p)]
        rec.insert(0, path)
        s["recent"] = rec[:5]
    update_settings(_mut)


class Api:
    # ---- file / probe ----
    # Comprehensive video filter so unusual containers still show. "All files" is FIRST so the
    # dialog defaults to showing everything (a file with a hidden/odd extension was invisible
    # under a narrow video-only filter - the 2026-06-21 "can't see my file" report).
    # pywebview validates each filter with a strict regex: extensions must be \w+ (letters/digits/
    # underscore). A single bad token (e.g. a hyphen) makes create_file_dialog RAISE, which rejects
    # the pick_file promise and Browse silently does nothing. So: only \w+ extensions here (no
    # hyphens - 'dvr-ms' was removed, it broke Browse in v0.8.1), AND the call is guarded below.
    VIDEO_EXTS = ("*.mp4;*.m4v;*.mkv;*.mov;*.avi;*.webm;*.wmv;*.mpg;*.mpeg;*.m2v;*.mpv;*.mp2;"
                  "*.vob;*.ts;*.m2ts;*.mts;*.m2t;*.tod;*.mod;*.dat;*.divx;*.ogm;*.ogv;*.flv;"
                  "*.f4v;*.3gp;*.3g2;*.rm;*.rmvb;*.asf;*.dv;*.mxf;*.qt;*.y4m;*.wtv;*.trp")

    def pick_file(self):
        # Guard the dialog: if the filter is ever rejected, retry UNFILTERED so Browse can never be
        # bricked by a bad filter token again (defensive after the v0.8.1 'dvr-ms' regression).
        try:
            res = _window.create_file_dialog(
                webview.OPEN_DIALOG, allow_multiple=False,
                file_types=("All files (*.*)", "Video files (%s)" % self.VIDEO_EXTS))
        except Exception as e:
            core.log("pick_file: filtered dialog failed, retrying unfiltered:", repr(e))
            try:
                res = _window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False)
            except Exception as e2:
                core.log("pick_file: dialog failed:", repr(e2))
                return {"error": "Couldn't open the file dialog - see enhancer.log."}
        if not res:
            return None
        return self.probe(res[0] if isinstance(res, (list, tuple)) else res)

    def probe(self, path):
        if not path or not os.path.isfile(path):
            return {"error": "File not found."}
        info = core.probe_video(path)
        info["path"] = path
        info["name"] = os.path.basename(path)
        info["sizeMB"] = round(os.path.getsize(path) / 1e6, 1)
        _remember_recent(path)
        return info

    # ---- images ----
    # Same rule as VIDEO_EXTS: pywebview's parse_file_type only accepts \w+ extensions, and one bad
    # token makes create_file_dialog RAISE -> Browse silently no-ops (the v0.8.1 'dvr-ms' bug).
    # Every token here is letters-only, and the call is guarded regardless.
    IMAGE_EXTS_FILTER = "*.png;*.jpg;*.jpeg;*.tif;*.tiff;*.bmp;*.webp"

    def pick_image(self):
        try:
            res = _window.create_file_dialog(
                webview.OPEN_DIALOG, allow_multiple=False,
                file_types=("All files (*.*)", "Image files (%s)" % self.IMAGE_EXTS_FILTER))
        except Exception as e:
            core.log("pick_image: filtered dialog failed, retrying unfiltered:", repr(e))
            try:
                res = _window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False)
            except Exception as e2:
                core.log("pick_image: dialog failed:", repr(e2))
                return {"error": "Couldn't open the file dialog - see enhancer.log."}
        if not res:
            return None
        return self.probe_image(res[0] if isinstance(res, (list, tuple)) else res)

    def probe_image(self, path):
        """Thin passthrough to core.probe_image, plus the display fields the UI needs.
        Deliberately NOT added to 'recent' - those chips call probe() (video) on click."""
        if not path or not os.path.isfile(path):
            return {"error": "File not found."}
        fn = getattr(core, "probe_image", None)
        if callable(fn):
            try:
                info = dict(fn(path) or {})
            except Exception as e:
                core.log("probe_image failed:", repr(e))
                return {"error": str(e)}
        else:
            # Engine contract not present in this build - degrade to ffprobe (which reads a still's
            # width/height fine) so the UI stays usable instead of dead.
            core.log("probe_image: core.probe_image missing - using the ffprobe fallback")
            v = core.probe_video(path)
            info = {"width": int(v.get("width") or 0), "height": int(v.get("height") or 0),
                    "ok": bool(v.get("width")), "err": None}
        if info.get("ok") is False:
            return {"error": info.get("err") or "Couldn't read that image."}
        w, h = int(info.get("width") or 0), int(info.get("height") or 0)
        if not w or not h:
            return {"error": "Couldn't read that image's dimensions."}
        if not info.get("mp"):
            info["mp"] = round(w * h / 1e6, 2)
        info["path"] = path
        info["name"] = os.path.basename(path)
        info["sizeMB"] = round(os.path.getsize(path) / 1e6, 2)
        return info

    def image_compare(self, before, after, mode="fit", box_w=900, box_h=650):
        """Before/after pair as data: URIs.

        Two things force this shape:
        1. The UI is served over pywebview's local HTTP server, so an <img src="file://..."> is
           blocked - the bytes must come back inline.
        2. 'zoom' centre-crops at the OUTPUT's own pixel scale. A fit-to-width view of a 4x upscale
           throws the new pixels straight back away, so before and after look identical and the
           comparison quietly answers nothing. The crop box is sized by the UI to its own display
           box, so the result is ~1:1 with no scrolling.
        """
        if not core.FFMPEG:
            return {"error": "ffmpeg not found - can't build the comparison."}
        if not (before and after and os.path.isfile(before) and os.path.isfile(after)):
            return {"error": "Couldn't find both images to compare."}
        try:
            box_w = max(120, min(1600, int(box_w or 900)))
            box_h = max(90, min(1600, int(box_h or 650)))
            b, a = core.probe_video(before), core.probe_video(after)
            w1, h1 = int(b.get("width") or 0), int(b.get("height") or 0)
            w2, h2 = int(a.get("width") or 0), int(a.get("height") or 0)
            if min(w1, h1, w2, h2) <= 0:
                return {"error": "Couldn't read the image dimensions for the comparison."}
            if mode == "zoom":
                cw2, ch2 = min(box_w, w2), min(box_h, h2)
                cw1 = max(2, min(w1, int(round(cw2 * w1 / float(w2)))))
                ch1 = max(2, min(h1, int(round(ch2 * h1 / float(h2)))))
                vf_a = "crop=%d:%d:%d:%d" % (cw2, ch2, (w2 - cw2) // 2, (h2 - ch2) // 2)
                vf_b = ("crop=%d:%d:%d:%d,scale=%d:%d:flags=bicubic"
                        % (cw1, ch1, (w1 - cw1) // 2, (h1 - ch1) // 2, cw2, ch2))
                note = "%d×%d centre crop at %.2f× output scale" % (cw2, ch2, w2 / float(w1))
            else:
                fit = min(box_w, w2)
                vf_a = vf_b = "scale=%d:-2:flags=lanczos" % fit
                note = "whole image · %d×%d → %d×%d" % (w1, h1, w2, h2)
            tmp = core.make_temp()
            try:
                out = {}
                for key, src, vf in (("before", before, vf_b), ("after", after, vf_a)):
                    dst = os.path.join(tmp, key + ".jpg")
                    r = subprocess.run(
                        [core.FFMPEG, "-y", "-v", "error", "-i", src, "-vf", vf,
                         "-frames:v", "1", "-q:v", "2", dst],
                        stdin=subprocess.DEVNULL, capture_output=True, text=True,
                        creationflags=getattr(core, "NO_WINDOW", 0))
                    # NB: file existence + byte size, never ffprobe duration - a still reports no
                    # duration (PNG) or 0.04 s (JPEG), which is what landmine 4.2 is about.
                    if r.returncode != 0 or not os.path.isfile(dst) or os.path.getsize(dst) < 64:
                        return {"error": "Couldn't build the comparison: "
                                         + ((r.stderr or "").strip()[-200:] or "ffmpeg failed.")}
                    out[key] = _data_uri(dst)
                out["note"] = note
                return out
            finally:
                core.drop_temp(tmp)
        except Exception as e:
            core.log("image_compare failed:", repr(e))
            return {"error": "Couldn't build the comparison: " + str(e)}

    def start_image(self, payload):
        global _job_thread
        with _job_lock:
            if _job_thread and _job_thread.is_alive():
                return {"error": "A job is already running."}
            core.reset_cancel()
            _job_thread = threading.Thread(target=self._work_image, args=(payload,), daemon=True)
            _job_thread.start()
        return {"ok": True}

    def _work_image(self, payload):
        path = payload.get("path")
        opts = dict(payload.get("opts") or {})
        opts["outDir"] = opts.get("outDir") or None      # contract says str|None, not ""
        fn = getattr(core, "render_image", None)
        if not callable(fn):
            push({"type": "error", "kind": "image",
                  "message": "Image rendering isn't available in this build - the engine is missing "
                             "core.render_image. Update Comet Enhancer and try again."})
            return
        try:
            out = fn(path, opts, Callbacks("image"))
            if out is None:
                push({"type": "cancelled", "kind": "image"})
                return
            push({"type": "done", "kind": "image", "file": out})
        except Exception as e:
            # The engine raises RuntimeError with a message written for a human (the megapixel
            # guard, a missing model). Pass it through verbatim - flattening it to "render failed"
            # throws away the only part that tells Nic what to do next.
            core.log("IMAGE JOB ERROR:", repr(e))
            push({"type": "error", "kind": "image", "message": str(e) or repr(e)})

    # ---- source preview (Feature 1) ----
    def image_preview(self, path):
        """Kick off a downscaled preview of the SOURCE still; the bytes arrive later as an
        'image-preview' event. Returns immediately - a js_api method must never block, and this
        one shells out to ffmpeg.

        Deliberately NOT gated on _job_lock: looking at the picture you just loaded shouldn't be
        refused because a render is running, and it must not be able to hold one up either.
        Staleness is handled with a token - load three images quickly and only the newest one's
        preview is allowed to reach the UI, so a slow 34 MP decode can't land on top of a photo
        the user has already moved on from.
        """
        global _preview_token
        if not path or not os.path.isfile(path):
            return {"error": "File not found."}
        with _preview_lock:
            _preview_token += 1
            token = _preview_token

        def work():
            try:
                uri, w, h, pw, ph, nbytes = _build_image_preview(path)
            except Exception as e:
                core.log("image_preview failed for", path, ":", repr(e))
                push({"type": "image-preview", "token": token, "path": path,
                      "error": "Couldn't preview this image: " + (str(e) or repr(e))})
                return
            with _preview_lock:
                if token != _preview_token:
                    core.log("image_preview: dropping a superseded preview for", path)
                    return
            push({"type": "image-preview", "token": token, "path": path, "uri": uri,
                  "w": w, "h": h, "pw": pw, "ph": ph, "bytes": nbytes})

        threading.Thread(target=work, daemon=True).start()
        return {"ok": True, "token": token}

    # ---- batch (Feature 2) ----
    def batch_out_dir(self, folder, user_dir=""):
        """Resolve a batch's output folder for DISPLAY. Same function the run itself uses, so the
        path on the card is the path that gets written - not a second guess at it."""
        if not folder:
            return ""
        return _batch_out_dir(folder, user_dir)

    def scan_folder(self, path):
        """Enumerate the images in a folder for batch mode. Threaded (it ffprobes each file), so
        results arrive as 'folder-scan' progress plus one 'folder-scanned'.

        TOP LEVEL ONLY - not recursive, deliberately. What the list shows is exactly what runs,
        and the 'enhanced' output subfolder can never be swept back in as input on a re-run.
        """
        global _scan_token
        if not path or not os.path.isdir(path):
            return {"error": "Not a folder."}
        with _scan_lock:
            _scan_token += 1
            token = _scan_token
        threading.Thread(target=self._work_scan, args=(path, token), daemon=True).start()
        return {"ok": True, "dir": path, "token": token}

    def _work_scan(self, folder, token):
        def superseded():
            with _scan_lock:
                return token != _scan_token

        try:
            names = sorted(os.listdir(folder), key=lambda s: s.lower())
        except Exception as e:
            push({"type": "folder-scanned", "token": token, "dir": folder,
                  "error": "Couldn't read that folder: " + str(e)})
            return
        paths = [os.path.join(folder, n) for n in names]
        paths = [p for p in paths if _is_image(p) and os.path.isfile(p)]
        files, probed = [], 0
        for i, p in enumerate(paths):
            if superseded():
                core.log("scan_folder: superseded, abandoning", folder)
                return
            item = {"path": p, "name": os.path.basename(p), "mp": None}
            try:
                item["sizeMB"] = round(os.path.getsize(p) / 1e6, 2)
            except OSError:
                item["sizeMB"] = 0
            if probed < BATCH_SCAN_PROBE_MAX:
                probed += 1
                info = core.probe_image(p)
                if info.get("ok"):
                    item["mp"] = info["mp"]
                    item["width"], item["height"] = info["width"], info["height"]
                else:
                    # Unreadable now is unreadable at render time. Flag it in the list rather than
                    # letting it surface 40 minutes into a run as a mystery failure.
                    item["bad"] = info.get("err") or "unreadable"
            files.append(item)
            if i % 5 == 0 or i == len(paths) - 1:
                push({"type": "folder-scan", "token": token, "dir": folder,
                      "done": i + 1, "total": len(paths)})
        push({"type": "folder-scanned", "token": token, "dir": folder, "files": files,
              "probed": probed, "probeLimit": BATCH_SCAN_PROBE_MAX,
              "name": os.path.basename(os.path.normpath(folder)) or folder})

    def start_batch(self, payload):
        global _job_thread
        if not [p for p in (payload.get("paths") or []) if p]:
            return {"error": "No images to enhance."}
        with _job_lock:
            if _job_thread and _job_thread.is_alive():
                return {"error": "A job is already running."}
            core.reset_cancel()
            _job_thread = threading.Thread(target=self._work_batch, args=(payload,), daemon=True)
            _job_thread.start()
        return {"ok": True}

    def _work_batch(self, payload):
        """Enhance a folder of stills, ONE AT A TIME.

        Sequential by requirement, not by laziness. ORT's DirectML EP documents that only one
        thread may call Run at a time and that it has no parallel execution mode - so a thread
        pool here would be a correctness bug wearing a speed-up's clothes. There is no parallel
        win available on this backend; the win is not having to babysit the queue.

        Each item is core.render_image - the tested unit, called unchanged. This function is an
        orchestrator and nothing else: no vpy, no ffmpeg, no reimplementation of the one path
        that has been proven bit-exact.
        """
        paths = [p for p in (payload.get("paths") or []) if p]
        opts = dict(payload.get("opts") or {})
        folder = payload.get("dir") or os.path.dirname(os.path.abspath(paths[0]))
        out_dir = _batch_out_dir(folder, opts.get("outDir") or "")
        opts["outDir"] = out_dir

        fn = getattr(core, "render_image", None)
        if not callable(fn):
            push({"type": "error", "kind": "batch",
                  "message": "Image rendering isn't available in this build - the engine is missing "
                             "core.render_image. Update Comet Enhancer and try again."})
            return
        try:
            os.makedirs(out_dir, exist_ok=True)
        except Exception as e:
            push({"type": "error", "kind": "batch",
                  "message": "Couldn't create the output folder %s: %s" % (out_dir, e)})
            return

        cb = Callbacks("batch")
        total = len(paths)
        ok, failed, times = [], [], []
        t_start = time.time()
        cancelled = False
        core.log("BATCH start: %d image(s) -> %s" % (total, out_dir))
        for i, p in enumerate(paths):
            if core.is_cancelled():
                cancelled = True
                break
            name = os.path.basename(p)
            # ETA from a running mean of the items that have actually finished. It is a mean, not a
            # model: a 2 MP snap after ten 20 MP scans will skew it. Deliberately not dressed up
            # with a confidence interval it hasn't earned - the UI shows it as approximate.
            eta = (sum(times) / len(times)) * (total - i) if times else None
            push({"type": "batch", "index": i + 1, "total": total, "name": name,
                  "percent": round(i * 100.0 / total, 1),
                  "eta": int(round(eta)) if eta else None,
                  "elapsed": int(round(time.time() - t_start)),
                  "ok": len(ok), "failed": len(failed)})
            t0 = time.time()
            try:
                out = fn(p, opts, cb)
            except Exception as e:
                # ONE BAD FILE MUST NOT KILL THE RUN. The megapixel guard, a corrupt file, a
                # missing model and a stall all arrive here as an exception, and every one of them
                # is a SKIP - record it with its reason and carry on to the next photo. Aborting an
                # 80-minute run over item 3 of 200 is the failure mode this whole feature exists to
                # avoid.
                core.log("BATCH item failed:", p, repr(e))
                failed.append({"name": name, "path": p, "error": str(e) or repr(e)})
                push({"type": "batch-item", "path": p, "name": name, "status": "failed",
                      "error": str(e) or repr(e)})
                continue
            if out is None:                 # render_image's own cancel branch returns None
                cancelled = True
                break
            times.append(time.time() - t0)
            ok.append({"name": name, "path": p, "file": out})
            # Per-item outcome as it happens, so the list ticks along live. The counts in the
            # 'batch' event can't do this - they say how many failed, not which.
            push({"type": "batch-item", "path": p, "name": name, "status": "done", "file": out})
        if core.is_cancelled():
            cancelled = True
        core.log("BATCH done: %d ok, %d failed, cancelled=%s" % (len(ok), len(failed), cancelled))
        push({"type": "batch-done", "total": total, "ok": ok, "failed": failed,
              "outDir": out_dir, "cancelled": cancelled,
              "elapsed": int(round(time.time() - t_start))})

    # ---- environment (GPU probe pushed async so first launch never blocks) ----
    def env_info(self):
        s = load_settings()

        def _gpu_bg():
            gpu = core.detect_gpu_encoders()
            push({"type": "gpu", "hevc": gpu.get("hevc"), "h264": gpu.get("h264")})

        threading.Thread(target=_gpu_bg, daemon=True).start()
        return {"version": APP_VERSION,
                "ffmpeg": bool(core.FFMPEG),
                "libplacebo": core.libplacebo_ok(),
                "aiReady": ai_deps.ai_ready(),
                "restorationReady": ai_deps.restoration_ready(),
                # False when the engine in this build predates the image contract - lets the UI say
                # so up front instead of only failing when Enhance is pressed.
                "imagesReady": callable(getattr(core, "render_image", None)),
                # Shipped to the UI rather than duplicated there, so the batch projection and the
                # measurements it's derived from can't drift apart in two files.
                "batchSecPerMp": BATCH_SEC_PER_MP,
                "aiModelsDir": os.path.join(ai_deps.AI_DIR, "vapoursynth64", "plugins", "models"),
                "hdrVerified": bool(s.get("hdr_verified")),
                "settings": s.get("ui", {}),
                "profiles": s.get("profiles", {}),
                "recent": [p for p in s.get("recent", []) if os.path.isfile(p)]}

    # ---- AI pack install (long; worker thread; ~1.8 GB one-off) ----
    def install_ai(self):
        global _job_thread
        with _job_lock:
            if _job_thread and _job_thread.is_alive():
                return {"error": "A job is already running."}
            core.reset_cancel()

            def work():
                try:
                    ai_deps.install_ai(lambda text, pct: push(
                        {"type": "ai-install", "detail": text, "percent": pct}))
                    push({"type": "ai-ready"})
                except Exception as e:
                    core.log("AI INSTALL ERROR:", repr(e))
                    push({"type": "error", "kind": "ai-install", "message": str(e)})

            _job_thread = threading.Thread(target=work, daemon=True)
            _job_thread.start()
        return {"ok": True}

    # ---- restoration pack install (classical VS plugins; ~10-15 MB; worker thread) ----
    def install_restoration(self):
        global _job_thread
        with _job_lock:
            if _job_thread and _job_thread.is_alive():
                return {"error": "A job is already running."}
            core.reset_cancel()

            def work():
                try:
                    ai_deps.install_restoration_pack(lambda text, pct: push(
                        {"type": "restore-install", "detail": text, "percent": pct}))
                    push({"type": "restore-ready"})
                except Exception as e:
                    core.log("RESTORE INSTALL ERROR:", repr(e))
                    push({"type": "error", "kind": "restore-install", "message": str(e)})

            _job_thread = threading.Thread(target=work, daemon=True)
            _job_thread.start()
        return {"ok": True}

    def save_ui_settings(self, ui):
        def _mut(s):
            s["ui"] = ui
        update_settings(_mut)
        return True

    # ---- custom profiles ----
    def save_profile(self, name, opts):
        name = (name or "").strip()[:40]
        if not name:
            return {"error": "Give the profile a name."}

        def _mut(s):
            profs = s.get("profiles", {})
            profs[name] = opts
            s["profiles"] = profs
        s = update_settings(_mut)
        return {"ok": True, "profiles": s.get("profiles", {})}

    def delete_profile(self, name):
        def _mut(s):
            profs = s.get("profiles", {})
            profs.pop(name, None)
            s["profiles"] = profs
        s = update_settings(_mut)
        return {"ok": True, "profiles": s.get("profiles", {})}

    def export_profiles(self):
        profs = load_settings().get("profiles", {})
        if not profs:
            return {"error": "No profiles to export yet - save one first."}
        res = _window.create_file_dialog(webview.SAVE_DIALOG, save_filename="comet-profiles.json")
        path = (res[0] if isinstance(res, (list, tuple)) else res) if res else None
        if not path:
            return {"cancelled": True}
        try:
            _profiles_to_file(path, profs)
            return {"ok": True, "path": path, "count": len(profs)}
        except Exception as e:
            core.log("export_profiles failed:", repr(e))
            return {"error": str(e)}

    def import_profiles(self):
        res = _window.create_file_dialog(
            webview.OPEN_DIALOG, allow_multiple=False,
            file_types=("Profile files (*.json)", "All files (*.*)"))
        path = (res[0] if isinstance(res, (list, tuple)) else res) if res else None
        if not path:
            return {"cancelled": True}
        try:
            inc = _profiles_from_file(path)
        except Exception as e:
            return {"error": "Couldn't read that file: " + str(e)}
        if not inc:
            return {"error": "No profiles found in that file."}
        def _mut(s):
            profs = s.get("profiles", {})
            profs.update(inc)
            s["profiles"] = profs
        s = update_settings(_mut)
        return {"ok": True, "profiles": s.get("profiles", {}), "added": len(inc)}

    # ---- jobs ----
    def start(self, payload):
        global _job_thread
        with _job_lock:
            if _job_thread and _job_thread.is_alive():
                return {"error": "A job is already running."}
            core.reset_cancel()
            _job_thread = threading.Thread(target=self._work, args=(payload,), daemon=True)
            _job_thread.start()
        return {"ok": True}

    def _work(self, payload):
        mode = payload.get("mode", "preview")
        path = payload.get("path")
        opts = payload.get("opts") or {}
        cb = Callbacks(mode)
        try:
            start = dur = None
            preview = None
            if mode in ("preview", "hdrcheck"):
                dur = 30 if mode == "preview" else 10
                start = float(payload.get("previewStart") or 0)
                preview = True
                if mode == "hdrcheck":
                    opts = dict(opts)
                    opts["hdr"] = True
            elif mode == "clip":
                try:
                    start = max(0.0, float(payload.get("rangeStart") or 0))
                    dur = float(payload.get("rangeDur") or 0)
                except (TypeError, ValueError):
                    dur = 0
                if dur <= 0:
                    push({"type": "error", "kind": mode,
                          "message": "Pick a valid range (end must be after start)."})
                    return
                preview = False     # deliberate segment -> final [enhanced] file
            if mode == "compare":
                start = float(payload.get("previewStart") or 0)
                out = core.render_compare(path, opts, cb, start=start, dur=30)
            else:
                out = core.render(path, opts, cb, start=start, dur=dur, preview=preview)
            if out is None:
                push({"type": "cancelled", "kind": mode})
                return
            if mode == "hdrcheck":
                update_settings(lambda s: s.__setitem__("hdr_verified", True))
                push({"type": "hdr-verified", "file": out})
                return
            push({"type": "done", "kind": mode, "file": out})
            if mode in ("preview", "compare") and opts.get("autoOpenPreview", True):
                try:
                    os.startfile(out)
                except Exception:
                    pass
        except Exception as e:
            core.log("JOB ERROR:", repr(e))
            push({"type": "error", "kind": mode, "message": str(e)})

    def cancel(self):
        core.cancel_all()
        return True

    # ---- misc ----
    def open_path(self, path):
        try:
            if os.path.isfile(path):
                subprocess.Popen(["explorer", "/select,", path])
            else:
                os.startfile(path)
            return True
        except Exception as e:
            core.log("open_path failed:", path, repr(e))
            return False

    def open_file(self, path):
        try:
            os.startfile(path)
            return True
        except Exception as e:
            core.log("open_file failed:", path, repr(e))
            return False

    def open_log(self):
        return self.open_path(core.LOG_PATH)

    # Diagnostics text for one-click copy. Borrowed in spirit from Upscayl, which surfaces its
    # backend's raw Vulkan capability report with a Copy button and lets users paste real device
    # data straight into a bug report - cheap, and it turns "it doesn't work on my GPU" into
    # something answerable. This app has the same shape of problem (DirectML, driver-dependent,
    # one user, no telemetry) so it gets the same affordance, assembled from what we already know.
    DIAG_LOG_LINES = 80

    def diagnostics(self):
        def _ver(exe):
            if not exe:
                return "not found"
            try:
                r = subprocess.run([exe, "-version"], stdin=subprocess.DEVNULL,
                                   capture_output=True, text=True,
                                   creationflags=getattr(core, "NO_WINDOW", 0), timeout=15)
                return (r.stdout or r.stderr or "").splitlines()[0][:160]
            except Exception as e:
                return "probe failed: %r" % (e,)

        lines = [
            "Comet Enhancer diagnostics",
            "generated       : " + time.strftime("%Y-%m-%d %H:%M:%S"),
            "app version     : " + APP_VERSION,
            "frozen build    : %s" % bool(getattr(sys, "frozen", False)),
            "python          : " + sys.version.split()[0],
            "platform        : %s %s" % (sys.platform, os.environ.get("PROCESSOR_ARCHITECTURE", "")),
            "data dir        : " + core.DATA_DIR,
            "",
            "ffmpeg          : " + (core.FFMPEG or "not found"),
            "  version       : " + _ver(core.FFMPEG),
            "ffprobe         : " + (core.FFPROBE or "not found"),
            "libplacebo      : %s" % core.libplacebo_ok(),
            "",
            "AI pack ready   : %s" % ai_deps.ai_ready(),
            "restoration     : %s" % ai_deps.restoration_ready(),
            "images engine   : %s" % callable(getattr(core, "render_image", None)),
            "AI dir          : " + ai_deps.AI_DIR,
        ]
        try:
            with open(core.GPU_CACHE, encoding="utf-8") as fh:
                lines.append("gpu encoders    : " + json.dumps(json.load(fh)))
        except Exception:
            lines.append("gpu encoders    : (not probed yet)")
        mdir = os.path.join(ai_deps.AI_DIR, "vapoursynth64", "plugins", "models")
        try:
            got = sorted(os.listdir(mdir))
            lines.append("model folders   : " + (", ".join(got[:20]) or "(empty)"))
        except Exception:
            lines.append("model folders   : (not installed)")

        lines += ["", "--- last %d log lines ---" % self.DIAG_LOG_LINES]
        try:
            with open(core.LOG_PATH, encoding="utf-8", errors="replace") as fh:
                lines += [ln.rstrip() for ln in fh.readlines()[-self.DIAG_LOG_LINES:]]
        except Exception as e:
            lines.append("(could not read the log: %r)" % (e,))
        return {"ok": True, "text": "\n".join(lines)}

    def pick_folder(self):
        res = _window.create_file_dialog(webview.FOLDER_DIALOG)
        if not res:
            return None
        return res[0] if isinstance(res, (list, tuple)) else res


# ---- Windows window/taskbar icon (dev runs show py.exe's Python icon otherwise;
#      the packaged exe carries the icon natively but WM_SETICON is harmless there) --
def _apply_windows_icon():
    if sys.platform != "win32" or not os.path.isfile(ICON_PATH):
        return
    try:
        u32 = ctypes.windll.user32
        hwnd = u32.FindWindowW(None, "Comet Enhancer")
        if not hwnd:
            return
        IMAGE_ICON, LR_LOADFROMFILE = 1, 0x10
        big = u32.LoadImageW(None, ICON_PATH, IMAGE_ICON, 64, 64, LR_LOADFROMFILE)
        small = u32.LoadImageW(None, ICON_PATH, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        WM_SETICON = 0x0080
        if big:
            u32.SendMessageW(hwnd, WM_SETICON, 1, big)   # ICON_BIG
        if small:
            u32.SendMessageW(hwnd, WM_SETICON, 0, small)  # ICON_SMALL
    except Exception as e:
        core.log("icon set failed:", repr(e))


def _on_shown():
    threading.Timer(0.3, _apply_windows_icon).start()


def _on_closing():
    # Window close mid-render: kill the whole child tree cleanly.
    core.cancel_all()


def _on_drop(e):
    """Native drop handler (pywebview DOM event). On WebView2 the dropped file's real path is ONLY
    available here, injected by pywebview as 'pywebviewFullPath' (it is not exposed to JS). Probe it
    and push the result to the UI as a 'dropped' event.

    Routes by extension: an image is probed with probe_image and tagged mode="images" so the UI
    flips to Images mode by itself - dropping a photo shouldn't need you to pick the tab first.
    A DIRECTORY is tagged mode="folder" and the UI answers by calling scan_folder - same path a
    folder picked through Browse takes, so there is only one scan to get right."""
    with _job_lock:
        busy = bool(_job_thread and _job_thread.is_alive())
    if busy:
        push({"type": "dropped", "info": {"error": "Finish the current job before loading a file."}})
        return
    try:
        files = ((e or {}).get("dataTransfer") or {}).get("files") or []
        for f in files:
            p = f.get("pywebviewFullPath")
            if p:
                # isdir FIRST: a folder named "holiday.png" is a folder, and the extension check
                # would happily route it to probe_image and fail with a confusing message.
                if os.path.isdir(p):
                    push({"type": "dropped", "mode": "folder", "info": {"dir": p}})
                elif _is_image(p):
                    push({"type": "dropped", "mode": "images", "info": _api.probe_image(p)})
                else:
                    push({"type": "dropped", "mode": "video", "info": _api.probe(p)})
                return
        push({"type": "dropped",
              "info": {"error": "Couldn't read the dropped file's path - use Browse instead."}})
    except Exception as ex:
        core.log("drop handler error:", repr(ex))
        push({"type": "dropped", "info": {"error": "Drop failed - use Browse instead."}})


def _bind_dom(*_):
    """Register drag-and-drop through pywebview's DOM events. MUST run AFTER the DOM is loaded
    (bound on the window 'loaded' event) - registering a DOM event calls evaluate_js, so binding
    in the start hook (before the page is ready) silently fails. REQUIRED on WebView2: only a
    pywebview-registered drop listener makes the native side capture the file path (it increments
    _dnd_state['num_listeners']; a plain JS listener gets nothing). prevent_default on dragover
    stops the WebView navigating to the dropped file. Idempotent; Browse still works if it fails."""
    global _dom_bound
    if _dom_bound:
        return
    try:
        _window.dom.document.events.dragover += DOMEventHandler(
            lambda e: None, prevent_default=True, debounce=200)
        _window.dom.document.events.drop += DOMEventHandler(_on_drop, prevent_default=True)
        _dom_bound = True
        core.log("drag-drop bound (pywebview DOM events)")
    except Exception as ex:
        core.log("drag-drop bind failed (Browse still works):", repr(ex))


# Named mutex the INSTALLER checks (installer.iss AppMutex). Inno refuses to install while it
# exists, which is what stops an upgrade landing on a locked exe. The two names must stay in
# step - changing one without the other silently removes the protection.
APP_MUTEX = "CometEnhancer.SingleInstance.Mutex"
_mutex_handle = None


def _webview2_present():
    """Is the Edge WebView2 Runtime installed? None if we cannot tell.

    The entire UI is a WebView2 control. Without the runtime, pywebview cannot create the
    window and the app dies with a stack trace or an empty frame - a failure that looks like a
    broken app rather than a missing Windows component. It ships with Windows 11, so this never
    fires on Nic's machine; it exists for the moment the installer is handed to anyone else.
    Checked, never installed: silently downloading a Microsoft bootstrapper is not this app's job.
    """
    if sys.platform != "win32":
        return None
    import winreg
    key = r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for root, flag in ((winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
                       (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY),
                       (winreg.HKEY_CURRENT_USER, 0)):
        try:
            with winreg.OpenKey(root, key, 0, winreg.KEY_READ | flag) as k:
                v, _ = winreg.QueryValueEx(k, "pv")
                if v and v != "0.0.0.0":
                    return True
        except OSError:
            continue
        except Exception:
            return None
    return False


def _claim_mutex():
    """Create the installer-visible mutex. Best-effort and deliberately NOT single-instance.

    Held for the process lifetime by keeping the handle in a module global - a local would be
    garbage-collected and the mutex released while the app was still running, which is worse
    than not having it, because the installer would then see a clear path to a locked exe.

    Note this does NOT refuse a second copy of the app; it only advertises "something is
    running" to the installer. Enforcing single-instance is a separate decision.
    """
    global _mutex_handle
    if sys.platform != "win32":
        return
    try:
        _mutex_handle = ctypes.windll.kernel32.CreateMutexW(None, False, APP_MUTEX)
        if not _mutex_handle:
            core.log("mutex: CreateMutexW returned NULL; the installer will not see us running")
    except Exception as e:
        core.log("mutex: could not create", APP_MUTEX, repr(e))


def main():
    global _window, _api
    if sys.platform == "win32":
        try:  # own taskbar identity (otherwise grouped under python/py)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass
        _claim_mutex()
        if _webview2_present() is False:
            msg = ("Comet Enhancer needs the Microsoft Edge WebView2 Runtime, which is not "
                   "installed on this PC.\n\nInstall it (free, from Microsoft) and start the app "
                   "again:\nhttps://developer.microsoft.com/microsoft-edge/webview2/")
            core.log("WebView2 Runtime NOT found - the UI cannot start.")
            try:
                ctypes.windll.user32.MessageBoxW(None, msg, "Comet Enhancer", 0x10)
            except Exception:
                pass
            return
    core.log("=== Comet Enhancer started === v" + APP_VERSION,
             "ffmpeg=", core.FFMPEG, "libplacebo=", core.libplacebo_ok(),
             "frozen=", getattr(sys, "frozen", False))
    core.sweep_old_temp()
    _api = Api()
    _window = webview.create_window(
        "Comet Enhancer", resource_path("ui", "index.html"),
        js_api=_api, width=1120, height=740, min_size=(980, 640),
        background_color="#0c0a14")
    _window.events.shown += _on_shown
    _window.events.closing += _on_closing
    _window.events.loaded += _bind_dom   # bind drag-drop AFTER the DOM is ready (not in start hook)
    webview.start(debug="--debug" in sys.argv)


if __name__ == "__main__":
    main()
