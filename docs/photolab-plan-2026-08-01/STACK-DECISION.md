# STACK-DECISION — Comet Enhancer PhotoLab

**Date:** 1 August 2026 · **Status:** accepted, Plan-only

## The house stack menu does not apply

This is an increment on an existing, shipped Windows desktop app, not a greenfield project. No rung on the app-dev-pm house ladder is being selected. The stack is locked by the codebase:

| Layer | Locked choice | Why it is not open |
|---|---|---|
| Language / runtime | Python 3.12 (host), embedded CPython 3.12 (VapourSynth) | `app.py`, `core/*.py`, PyInstaller onedir, Inno installer |
| UI | pywebview + WebView2, `ui/index.html\|app.css\|app.js` | Rung 2 (Tauri) would be a rewrite; explicitly deferred to "a 2027 conversation" in `APP-NEXT-STEPS-2026-07-25.md` §6 |
| Media engine | ffmpeg (winget Gyan build, libplacebo + NVENC) | proven, 9/9 across the codec matrix |
| Neural engine | VapourSynth R76 portable + vs-mlrt, models as ONNX via `vsmlrt.inference()` | ~2 GB installed pack, proven end-to-end since v0.6.2 |
| Persistence | `settings.json`, `comet-profiles.json`, `gpu_cache.json` — flat JSON | No database exists and none is warranted for a single-user local app |

The only genuinely open stack question is the **inference backend**, answered below.

---

## Decision 1 — Backend: stay on ORT-DirectML for this increment

**Choice:** `vsmlrt.Backend.ORT_DML`, two configured objects (fp32 and fp16). **Not** `Backend.TRT` or `Backend.TRT_RTX` in v0.12.0.

**Reasons, in order of weight:**

1. **The TRT fp16 path needs Python that this runtime does not have.** vs-mlrt converts fp16 in native C++ for ORT backends, but the TRT/TRT_RTX paths call `convert_model()` → `import onnx` + `onnxconverter_common`. The embedded VapourSynth Python has no pip and no numpy. TRT would require pre-converting and shipping duplicate fp16 ONNX for every model — new build machinery, doubled weight footprint, and a second artefact whose hash matches nothing published.
2. **TensorRT would lose an operator class, not gain one.** `onnx-tensorrt` lists `DFT | N` at every version including 11.1; DirectML supports `DFT` from opset 20. None of the models in this increment needs it today, but the direction of the trade is the opposite of what the project's own docs assume.
3. **Nothing in this tier is blocked by DirectML.** The DeformConv / 5-D GridSample constraint recorded in `CLAUDE.md:125,138` is a BasicVSR++/EDVR video-VSR concern. DDColor, SwinIR, SCUNet and Real-ESRGAN contain neither op.
4. **First-run cost.** TRT builds a per-GPU, per-shape, per-precision engine on first use — minutes, cached. For an app whose validation gate has been unrun for seven weeks partly because of build-install friction, adding a multi-minute silent first-run step is the wrong direction.

**What is true and does not change the decision:** `onnxruntime-directml` is feature-frozen. It sits at **1.24.4 (17 Mar 2026)** against core `onnxruntime` **1.28.0 (25 Jul 2026)** — four minor versions and ~4.5 months behind, and the gap is widening. Microsoft's own docs say DirectML is in "sustained engineering" and Windows ML lists it as "DirectML (legacy)". It is capped at opset 20 permanently. It will not break — DirectML ships in-box with Windows — but it will never gain an operator.

**Revisit trigger — a checkable predicate, not a feeling.** Move to `Backend.TRT_RTX` when **any one** of these is true:
- a model this project wants requires opset > 20 or an operator absent from the DML kernel registry;
- measured end-to-end wall-clock on a real photo batch is > 2× the TRT_RTX equivalent on the same machine, measured on an **idle** GPU (the project has already been burned once by benchmarking against a Plex transcode);
- `onnxruntime-directml` publishes no release for 12 consecutive months;
- the app is ported to Windows ML, at which point `NvTensorRtRtx` is the supported NVIDIA path and vs-mlrt already exposes it.

---

## Decision 2 — Colour maths: `std.Expr` inside the `.vpy`

DDColor emits `ab` only; the full-resolution `L` must come from the original. There is no numpy in the embedded Python.

| Rejected | Because |
|---|---|
| `akarin.Expr` | Not in the installed plugin set (`ai_deps.STEPS` installs VapourSynth, vs-mlrt, models, BestSource; `install_restoration_pack` adds only MVTools/DeScratch/DotKill/RemoveDirt). A fifth runtime dependency, plus a licence review, to buy syntax sugar. **Correction to a common belief: `flexible_inference` does not need akarin** — it uses `clip.std.PropToClip`, a core function. |
| `fmtconv` | Has no CIELab support at all. `fmtc.matrix` is 3×3; the L* cube-root nonlinearity is neither a matrix nor a transfer curve. Adds a plugin and solves nothing. |
| Lab maths in ffmpeg | ffmpeg has no Lab colourspace. The only per-pixel evaluator is `geq` — interpreted, 8/16-bit integer, minutes on a 12 MP photo — and it would force an integer round-trip that destroys the measured bit-exactness of the v0.10.0 image path. |
| Offline ONNX graph surgery | Cleanest engineering, but ships a **derived** 980 MB artefact whose SHA-256 matches nothing published — which directly undermines the provenance layer whose value is recording *published* model hashes. Retained as the documented escape hatch if `std.Expr` fails validation. |

**Selected: `std.Expr`,** with zimg (`resize`) doing sRGB↔linear and both luma matrices. Two simplifications make the expressions short: the forward and inverse L\* nonlinearities cancel (so L is never computed — the Y channel of XYZ is used directly), and the transfer functions are `resize` arguments rather than expressions. What remains is five expressions of ≤20 RPN tokens each, which is reviewable **and testable against host-Python ground truth** — giving a real `checks.json` gate rather than "it looked plausible".

---

## Decision 3 — Pipeline shape: restoration master + two derivatives

Option 3 of three evaluated (score 20 vs 18 vs 13). Split at the charter's own artefact boundary (R5), not at every stage:

```
Pass A   source → degradation removal at NATIVE resolution → 16-bit TIFF "restoration master"
Pass B   master → upscale → resize → mono deliverable
Pass B'  master → colourise → upscale → resize → colour deliverable  [colour]
```

One quantisation hop, at native resolution, into lossless 16-bit RGB, before any generative stage. `render_image` stays the tested unit; a thin orchestrator calls it 2–3 times. EXIF transpose fires once, on delivery only.

**The decisive argument is not performance.** Charter F1 (gate deferred four times) and F3 (degradation that scores *better* on no-reference metrics) are both attacked by the same thing: **an intermediate on disk that Nic can look at.** He can judge the cleaner independently of the colouriser. Option 1 is cheaper and blind; Option 2 is observable but re-opens three bugs this project has already paid to fix (triple EXIF transpose, triple colour-convention risk, triple output-guard exposure).

---

## Decision 4 — Data layer

No database. Additive keys in `settings.json` (no migration needed). `"schema": 2` in `comet-profiles.json` with warn-don't-fail on unknown keys, so a v0.11.0 profile still imports. One genuinely new artefact: a per-output sidecar JSON at `"schema": 1`.

---

## Verified pins (parent-verified against primary sources, not sub-agent assertion)

| Pin | Value | Verified how |
|---|---|---|
| `c2pa-python` | **0.37.2** | PyPI index resolution in this session. The upstream research agent said 0.37.0 — stale by two patches. Host Python only; **not** the embedded VapourSynth Python. |
| `onnxruntime-directml` | 1.24.4 (17 Mar 2026) vs core `onnxruntime` 1.28.0 (25 Jul 2026) | PyPI JSON API |
| `vsort` IO contract | 1 input / 1 output / 4-D / batch 1 / out channels ∈ {1,3} unless `flexible_output` / out H,W an integer multiple of in H,W | `vsort/vs_onnxruntime.cpp` `checkIOInfo`, `checkSession`, `checkNodesAndNetwork` — read from source |
| `IMG_MP_GUARD` is undeclared in `ui/app.js` | **CONFIRMED — live bug in v0.11.0** | `grep` on the staged source: referenced at `app.js:539,547,548`, declared nowhere in `app.js` or `index.html`. File is `"use strict"`. `IMG_4X_MODELS = ["photo","scan"]` at `:284`, so on the default 4× model any file with a readable `mp` throws `ReferenceError` inside `renderBatchList()`. **The batch list is broken today.** |

## Unverified and gating (now Milestone 0 checks — see `BUILD-PLAN.md` §5)

> **Amended 1 Aug 2026 after the red-team gate.** Items 7 and 8 were added by RT-2 and RT-3; item 7 can void Decision 3 entirely and was originally sitting ~28 hours downstream of the work that depends on it. All eight now have `milestone:M0` checks.

1. Whether DDColor's internal `Resize` nodes use `scales` or fixed `sizes` — decides whether `specifyShape` yields out H/W == in H/W or trips `"output dimensions must be divisible by input dimensions"`. **Single go/no-go for the whole colour feature.** → `probe-ddcolor-flexible-inference`
2. Whether the installed `models.7z` contains `swinir/` and `scunet/`, or whether a new fetch is needed. → `probe-vsmlrt-models-present`
3. Whether DDColor's `ab` output is in raw CIE units (min/max in the tens) or normalised (0..1 or ±0.5). Check by `PlaneStats`.
4. `IMAGE_RAM_FACTOR ≈ 5.0` with a ~3 GB constant term for the ONNX protobuf load — **estimated by counting live buffers, not measured.** This project's own history is that an unmeasured RAM claim sat in a docstring for a month and was quoted as fact. Measure `vspipe` working set on one real ~12 MP photo before tuning anything.
5. fp16 safety on DDColor/SwinIR/SCUNet — assume unsafe (same LayerNorm/attention class as the measured DAT fp16-returns-solid-white failure) and ship fp32 until proven.
6. Licence of facefusion's **re-hosted** `ddcolor.onnx` as distinct from upstream piddnad/DDColor (Apache-2.0 both sides upstream). → `supply-pins-complete`, `licence-manifest-complete`
7. **Whether BestSource can open a 16-bit TIFF at all.** The v0.10.0 notes record only PNG→RGB24 and JPEG→YUV420P8, and explicitly "no `imwri`". Decision 3's restoration master is a 16-bit TIFF read back by BestSource. **If it cannot, Option 3 is void** and the pipeline shape reverts to Option 1 or a PNG master. → `probe-bestsource-opens-16bit-tiff`. Two related corrections fell out of the same review: `_image_out_args` sets `rgb48le` **only** when the source is already deep, so the "16-bit master" is 8-bit for the 8-bit JPEG that Option 3's own justification says is the common case; and a bit-exact 16-bit round trip through YUV444P16-limited is arithmetically impossible (56064 of 65536 luma codes — not injective), so the original acceptance check could never have passed.
8. **Whether `ddcolor_paper_tiny` (~220 MB) is good enough.** All model sourcing traced to a single FaceFusion re-host during a session where upstream research was blocked, so the 980 MB `ddcolor_modelscope` variant was adopted by default rather than by comparison. The tiny variant is 78% smaller and would remove the footprint-guardrail pressure on its own. → `probe-ddcolor-variants`

## Compliance

**NZ Privacy Act 2020.** Family photographs are personal information, and photographs of identifiable people are biometric-adjacent. The app is local-only, offline at inference time, and transmits nothing — so IPP 5 (storage and security), IPP 11 (disclosure) and IPP 12 (cross-border) are not engaged by the processing itself. What that does **not** mean: the C2PA signing certificate and the sidecar JSON are new artefacts containing derivation metadata about identifiable people; and any future cloud or telemetry feature would engage all three at once. Record this as a boundary, not a clearance.

**Licence ceiling — Tier-1 only** (CC-BY-4.0, BSD-3, Apache-2.0, MIT), per Nic's decision on 1 Aug 2026 to keep the open-source option alive. This forecloses CodeFormer (NTU S-Lab, non-commercial), GFPGAN (NVIDIA research licence + CC-BY-NC-SA inside its own tree), DeOldify weights (no licence at all), DiffBIR-with-SD2.1 (RAIL++ behavioural copyleft) and SUPIR (proprietary). It also requires **removing `2xLiveActionV1_SPAN` (CC-BY-NC-SA) from the shipping set** — non-commercial attaches to *use*, so runtime download does not cure it. Separately, **vs-mlrt is GPL-3.0**: keep it strictly behind the out-of-process `vspipe` boundary, which is the argument that actually works under the FSF's own "pipes, sockets and command-line arguments" test.
