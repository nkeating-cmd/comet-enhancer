# Comet Enhancer — approach v2 (red-teamed 2026-06-11)

Standalone Windows desktop app: drop a video file in → transcode, AI upscale, deblock, denoise, optional SDR→HDR → file out. Content: **home movies + feature films** (live-action). Hard requirement: **30-second preview render** before committing to a full run. v1 of this doc (2026-06-10) is superseded; the red-team below explains what changed and why.

---

## Red-team of approach v1

**v1 verdict was:** pywebview shell + lift the downloader's PNG-segment NCNN Real-ESRGAN pipeline ("70% reuse").

| # | Finding | Severity |
|---|---|---|
| 1 | **Reuse anchored the architecture on the wrong engine.** The PNG-segment pipeline was designed to bound disk for short YouTube clips. For feature films it is unusable: measured 0.14 fps on this box (x4plus/NCNN) = ~48 h per movie, with constant PNG churn. "70% reuse" was true of lines of code, not of fitness for the stated content. | Critical |
| 2 | **"Latest open source" is violated by realesrgan-ncnn-vulkan.** Its models are 2021-era and the CLI can't load modern architectures. The current open standard is **ONNX models on vs-mlrt** (VapourSynth ML runtime; TensorRT 10.16 / TensorRT-RTX 1.4, RTX-50 support, actively released) with models from **OpenModelDB** — e.g. `2xLiveActionV1_SPAN`, purpose-trained for film/digital video including compression artefacts, halos and deinterlacing jaggies. SPAN-class models benchmark ~4× faster than RealPLKSR-class; on TensorRT this is multi-fps at 1080p→4K — a movie becomes an overnight job instead of a two-day one. DPIR (deblock/denoise) and SCUNet (denoise) ship **built into vs-mlrt**, RIFE too. | Critical |
| 3 | **"Home movies + my movies" are two different problems.** Home camcorder footage: noise, low light, possible interlacing — denoise/deinterlace matter more than upscale. Films: grain must survive — over-smoothed "plastic" output is the classic failure. One pipeline, two preset families; model choice per content type. v1 never asked what the content meant for defaults. | Major |
| 4 | **HDR is still an unverified claim on this machine.** The libplacebo SDR→HDR path produced all-black output pre-v1.11.0 and the bt709 fix has never been Test-HDR'd. Also inverse tonemapping is a taste decision, not an upgrade. Mitigation: the preview requirement (below) is exactly the right gate — never run HDR on a full file without a 30 s preview first. | Major |
| 5 | **The preview requirement should shape the architecture, not be a button.** Every render is a *range render* (start, duration); "full run" is just range(0, end). This gives 30 s previews, A/B model comparison, and HDR sanity checks from one primitive — and it falls out naturally because trim plumbing already exists in the engine. | Design win |
| 6 | **Per-segment resume loses relevance in the new engine.** vspipe streams; there are no segments to checkpoint. At TRT speeds (overnight, not multi-day) job-level restart + preview-before-commit is acceptable. Don't port the segment-resume machinery — that was compensation for a slow engine. | Minor |

**What reuse actually survives (and it's still substantial):** the pywebview decision (BSD, WebView2, one language, liquid-glass HTML/CSS ports over), `run_streaming` + stall watchdog, heartbeat/`_active_dirs`/sweep-safe temps, GPU + NVENC detection, encode argument builders (x265/x264/NVENC incl. HDR10/p010le), `looks_blank` guard, `_unique_path`, time-projection warning, the portable-deps installer pattern (now fetching VapourSynth-portable + vs-mlrt + ONNX models instead of NCNN zips), and the ffmpeg filter chains (pp7/deband/hqdn3d/nlmeans/cas/zscale/libplacebo).

---

## Recommended architecture (v2)

```
UI (pywebview, liquid glass v2)
   │  js_api: probe / preview / run / cancel / deps / queue
   ▼
core/enhance_core.py        ← lifted utilities (watchdog, temps, GPU, encode args, projection)
   │
   ├─ FFMPEG PATH (no AI)   transcode + deblock/deband + denoise + sharpen + lanczos/libplacebo
   │                        scale + SDR→HDR; single ffmpeg process; previews in seconds
   │
   └─ AI PATH               generated .vpy script (template) → vspipe → ffmpeg encode
        VapourSynth R65 portable + vs-mlrt (TensorRT-RTX backend)
        models: 2xLiveActionV1_SPAN (film/video), DPIR (deblock/denoise),
        SCUNet (photo-real denoise), RIFE 4.x (later); all ONNX from OpenModelDB
        streaming end-to-end — no frame PNGs, disk use ≈ output size
```

- **Range render as the core primitive.** `render(file, opts, start=None, dur=None)` — Preview = 30 s from a user-draggable point (default: 20% in, never the credits); output lands next to the source as `<name> [preview].mkv` and auto-opens. Full run = same call, no range.
- **Two preset families:** "Home video clean-up" (denoise-led: SCUNet/DPIR, optional deinterlace later, modest 2× upscale) and "Film remaster" (grain-respecting SPAN 2×, light DPIR deblock only, HDR optional). Both fully overridable in an Advanced accordion.
- **Backend ladder inside vs-mlrt:** TensorRT-RTX → ORT-CUDA → NCNN-Vulkan, same API; auto-fallback with a visible note. First TRT run per model/resolution builds an engine (minutes, cached) — surface this in progress text so it doesn't read as a hang.
- **Deps:** one-click in-app install (reuse installer pattern): VapourSynth portable, vs-mlrt release bundle (~1–2 GB with TRT runtime), model pack (~50–200 MB). Heavy, but one-time and opt-in; ffmpeg path works with zero new deps.
- **UX (desktop sizing, liquid glass v2):** resizable ~1100×720 two-pane layout — left: source card (probe info, thumbnail), queue, preview player; right: options accordion (Output / Clean-up / Upscale / HDR / Advanced) with the preset pair on top. Glass refresh: deeper layered blur, larger radii, subtle specular edge, same `#7c6bf6` accent — WebView2 handles `backdrop-filter` fine. Progress card carries phase, fps, ETA, projection warning, and a Cancel that actually kills the process tree (ported).

## Build order (most efficient path)

1. **Walking skeleton (1 session).** pywebview window + drag-drop + probe + **ffmpeg path with preview**. Day-one useful for home-movie clean-up/transcode; proves the UI, range-render, progress and cancel end-to-end with zero new dependencies.
2. **Deps installer + AI path (1–2 sessions).** VS-portable + vs-mlrt + models via the installer; `.vpy` template; vspipe→ffmpeg wiring; preview through the AI path; backend ladder; engine-build messaging.
3. **Presets + queue + polish (1 session).** Preset pair, batch queue, projection warning, `looks_blank` on previews, glass v2 pass.
4. **Later, by appetite:** QTGMC deinterlace (camcorder), RIFE interpolation, A/B side-by-side preview player, job-level resume if overnight jobs ever get interrupted in practice.

HDR rule carried over: **HDR options stay disabled until a 30 s HDR preview has rendered non-blank on this machine** (the guard is ported; the preview is the test).

## Existing projects leveraged

vs-mlrt (runtime + DPIR/SCUNet/RIFE), OpenModelDB models (2xLiveActionV1_SPAN et al.), VapourSynth R65 portable, ffmpeg/Gyan (filters + libplacebo + NVENC), pywebview. RVE and Video2X remain the "just use an app" alternatives (both active), but neither offers our preview-first flow, encode control, and single-tool UX; StaxRip remains the power-tool escape hatch for one-off jobs.
