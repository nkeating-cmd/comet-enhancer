# Comet Enhancer — Home-Movie / Film Restoration: research & plan (2026-06-21)

_Goal: make sure the app has everything it needs to tidy up old home movies — clean up, upscale, remove dust/scratches, fix flicker and faded colour. Three live web-research passes (commercial AI tools · OSS VapourSynth/ffmpeg · DaVinci + neural/film-restoration), reconciled against the actual v0.7.1 codebase._

## Bottom line up front

The app already nails the **table-stakes** of a 2026 video enhancer (upscale, denoise, deinterlace, interpolate, stabilise, local/batch/range). What it lacks is the **archival-restoration** layer — dust/scratch, deflicker, faded-colour, motion-compensated denoise — and that layer is exactly where the consumer AI tools (Topaz, AVCLabs, DVDFab, HitPaw) are **weak or absent**. Those features live in DaVinci Resolve **Studio ($295)** and pro suites. So adding them is both on-target for "tidy up old home movies" **and** the clearest way for Comet Enhancer to do something its obvious rivals don't.

One technical fact shapes the whole plan (High confidence, verified verbatim against ONNX Runtime docs + vs-mlrt's own benchmark): **the current ORT-DirectML backend cannot run `DeformConv` or 5-D `GridSample`**, the ops the SOTA neural restorers need (RTN "Bringing Old Films Back to Life", ProPainter, BasicVSR++), and DirectML is now in "sustained engineering" (frozen). It also runs RIFE at ~2 fps vs ~34 on CUDA. **Conclusion: the planned TensorRT backend is not just a speed upgrade — it is the gateway to neural restoration and to usable RIFE.** That raises its priority.

Most of the highest-value restoration wins, though, are **classical** and available today, fitting the app's existing "fetch a DLL into the VapourSynth plugins folder" model or its existing ffmpeg chain.

## The decisive constraint: what the DirectML backend can and can't do

| | Runs on ORT-DirectML today | Needs TensorRT/CUDA (or a PyTorch sidecar) |
|---|---|---|
| Neural | CNN upscalers (SPAN, RealESRGAN), DPIR deblock/denoise — fine | RTN / RRTN neural dust+scratch, ProPainter inpainting, BasicVSR++, colourisers (DDColor/DeOldify), most face-restore — **blocked** (DeformConv/GridSample/5-D) |
| RIFE | ~2 fps (poorly supported) | ~34 fps on CUDA |
| Classical (CPU/GPU VapourSynth + ffmpeg) | **Everything below runs regardless of backend** — these don't touch ONNX | — |

So: ship the classical restoration layer now; treat neural restoration as the TensorRT/PyTorch-backed second wave.

## Complete restoration checklist vs what Comet Enhancer has

Distilled from the pro tools (Diamant, PFClean, MTI DRS Nova, Filmworkz DVO) — the "what "complete" looks like" vocabulary — mapped to current coverage.

| Capability | What it fixes (home-movie/film) | CE v0.7.1 | Best route to add |
|---|---|---|---|
| Upscale | soft SD → HD/4K | ✅ SPAN 2× + custom ONNX | (max-quality tier later) |
| Spatial denoise / deblock | sensor/tape grain, MPEG/DVD blocks | ✅ hqdn3d/nlmeans + DPIR | — |
| **Motion-compensated denoise** | grain on moving footage without smearing | ❌ **gap** | **MVTools MDegrain** (CPU); BM3DCUDA later |
| Deinterlace (basic) | comb lines on tape | ✅ bwdif/yadif | — |
| Deinterlace (best) | motion-robust tape deint | ⏳ planned | **QTGMC** via vs-jetpack `QTempGaussMC` |
| Frame interpolation | choppy/low-fps motion | ✅ RIFE (slow on DML) | TensorRT fixes speed |
| **Dust & dirt removal** | blobs/specks on film scans | ❌ **the ask** | **RemoveDirt** (+MC via MVTools) |
| **Line-scratch removal** | vertical tramline scratches | ❌ **the ask** | **DeScratch** |
| **Deflicker** | old-film brightness flicker | ❌ **gap** | **ffmpeg `deflicker`** (have it) / ReduceFlicker |
| **Faded-colour / auto-WB / levels** | red/magenta fade, low contrast | ❌ **gap** | **ffmpeg `normalize`/`colorbalance`/`curves`** (have it) |
| Stabilise (handheld) | shaky camcorder | ✅ vidstab | — |
| **Gate-weave / film jitter** | film weave (sub-pixel) | ❌ **gap** | **MVTools DepanStabilise** (not vidstab) |
| **Dot-crawl / rainbow (composite)** | VHS chroma crawl | ❌ **gap** | **DotKill** (`DotKillS`) |
| **Overscan / head-switch crop** | black/noisy tape edges | ❌ **gap** | **ffmpeg `cropdetect`** → crop → **FillBorders** |
| Grain management | restore filmic grain after denoise | ✅ add-grain | — |
| **Audio cleanup** | hiss/hum on old captures | ❌ **gap** | **ffmpeg `afftdn`/highpass/`loudnorm`** (have it) |
| Framerate correction | 16–18 fps film run at 24 | ⚠️ partial | `AssumeFPS` → RIFE |
| Post-upscale temporal coherence | shimmer/flicker after AI upscale | ❌ gap | vs_temporalfix (animation-tuned; A/B it) |
| **Colourise B&W / dead footage** | no surviving colour | ❌ gap | HAVC/DDColor — **PyTorch sidecar** |
| Face recovery | soft faces | ❌ gap | GFPGAN/CodeFormer — TensorRT/sidecar |
| Neural dust+scratch | severe damage, temporally | ❌ gap | RTN/ProPainter — **TensorRT/CUDA** |

## Competitive read (why this is worth doing)

- **Consumer AI tools (Topaz Video AI, AVCLabs, DVDFab/UniFab, HitPaw):** all do upscale/denoise/interpolate/deinterlace/stabilise; **none ships real video dust/scratch or deflicker.** Topaz's dust/scratch model is **Photo-only**; its users have open, unfulfilled requests for a video version. AVCLabs is the closest to a "home-movie" story (it adds B&W **colourise** + face restore + a "Restore Old Videos" workflow).
- **DaVinci Resolve:** the **free** build is weak at restoration (no NR, no dust/dirt, no deflicker, no deinterlace). The real comp is **Resolve Studio ($295 one-time)** — Dust Buster, Automatic Dirt Removal, Deflicker, NR, optical-flow — but it's a manual NLE, not drop-in-and-go.
- **Where CE can win:** a preview-first, batch, drop-in tool that does **dust/scratch + deflicker + faded-colour + MC-denoise** would beat the consumer AI tools on features their own users ask for, and undercut Resolve Studio on workflow for the specific "restore the family library" job. **Colourisation** is the other genuine differentiator (only AVCLabs has it).

## Prioritised plan

### Tier 1 — Quick ffmpeg restoration wins (now, ~zero new deps, low risk, headlessly testable)
Each gated behind the existing `_ffmpeg_has_filter()` check; all confirmed in the v0.5.0 OSS audit / ffmpeg core.
1. **Deflicker** (`deflicker`) — old-film brightness flicker. Add to `build_filters` + a Clean-up control.
2. **Faded-colour / auto-colour** (`normalize`, or `colorbalance`/`curves`; per-channel auto-WB) — the colour-fade ask. Label honestly as auto-levels/white-balance, **not** dye-fade magic (differential dye fade is often physically unrecoverable).
3. **Auto-crop overscan + head-switching noise** (`cropdetect` → crop → `fillborders`).
4. **Audio cleanup** (`afftdn` denoise + `highpass`/`lowpass` + optional `loudnorm`) — nobody in the consumer AI set does this; cheap, high perceived value on old captures.

### Tier 2 — The restoration plugin pack (the real "remove dust" + biggest quality lift)
VS-native C++ plugins, installed exactly like BestSource (fetch DLL → `vapoursynth64/plugins` → `LoadPlugin` in the vpy). **MVTools is the linchpin — it also powers QTGMC, gate-weave and temporalfix, so one dep unlocks four features.**
5. **Dust & scratch** — **RemoveDirt** (dirt/blotches; motion-compensated with MVTools) + **DeScratch** (vertical line scratches). This is the headline ask, available today, backend-agnostic (CPU). Expose as "Remove dust & scratches (film)".
6. **Motion-compensated denoise** — **MVTools MDegrain**. The single biggest quality win on grainy tape/film; preserves detail far better than hqdn3d. CPU-bound → "quality/overnight" tier.
7. **Gate-weave** — **MVTools DepanStabilise** (sub-pixel global registration). Keep vidstab strictly for handheld shake; route film weave here.
8. **Dot-crawl / rainbow** — **DotKill** for composite VHS captures.

_Licensing flag: RemoveDirt/DeScratch/MVTools/DotKill are **GPL-2.0**. Running them out-of-process via `vspipe` is the conventional separation and fine for your personal single-user build; if Comet Enhancer is ever distributed, the GPL pull is a deliberate decision (worth Caitlin's eye). DotKill is MIT._

### Tier 3 — Quality/coherence (after the validation gate; CPU-heavy, overnight)
9. **QTGMC** — use the maintained **vs-jetpack `QTempGaussMC`** (havsfunc is now a legacy shim; Hybrid dropped it Feb 2025). Best-in-class tape deinterlace; needs MVTools + znedi3/nnedi3 + fmtconv.
10. **vs_temporalfix** — post-AI-upscale shimmer. Note the author targets 2D animation; **A/B on real footage before trusting it** (validation-gate item).

### Tier 4 — Neural restoration frontier (strategic; gated on TensorRT/CUDA or a PyTorch sidecar)
11. **TensorRT backend — reprioritised.** Now the gateway to everything below **and** the fix for RIFE speed (~2 → ~34 fps). First TRT run builds a per-model engine (minutes, cached) — must show that in progress text.
12. **Neural dust/scratch** (RTN "Bringing Old Films Back to Life" / RRTN; ProPainter for inpainting large damage) — PyTorch/CUDA, a separate "deep restore" backend (like SeedVR2). Best-in-class but heavy/slow.
13. **Colourisation** (HAVC/`vs-deoldify`, or DDColor ONNX) — PyTorch sidecar; a real differentiator vs Resolve. For **faded** (not dead) footage prefer Tier-1 auto-WB — colourisers discard surviving chroma and re-guess.
14. **Face recovery** (GFPGAN/CodeFormer) — emerging table-stakes; TensorRT/sidecar.

## Sequencing vs the validation gate

The #1 risk is still unchanged: **no real home-movie/film clip has been run through the GUI yet.** Recommended order: do the **Tier-1 ffmpeg wins now** (low-risk, directly on-goal, testable headlessly) → run the **gate** on a real clip (now including a dust/deflicker/colour pass) → add the **Tier-2 plugin pack** (dust/scratch + MC-denoise — the substance of "tidy up old home movies") → then Tier 3 → then the TensorRT-gated neural wave. Don't build Tier 4 before the gate; it's the most effort and the most "unproven on real content."

## Sources (accessed 2026-06-21; full URLs in the three research logs)

- **Commercial:** Topaz Video AI (topazlabs.com; Photo-only Dust & Scratch — docs.topazlabs.com/topaz-photo/dust-and-scratch); AVCLabs Video Enhancer AI (avclabs.com); DVDFab/UniFab; HitPaw VikPea; round-ups (videoproc, unifab, aiarty).
- **OSS:** RemoveDirt (github.com/pinterf/RemoveDirt, GPL-2, v1.1 Jan 2025); DeScratch (github.com/vapoursynth/descratch, GPL-2, R4 Apr 2026); MVTools (github.com/dubhater/vapoursynth-mvtools, GPL-2, v28 May 2026); DotKill (github.com/myrsloik/DotKill, MIT, R3 Apr 2026); vs-jetpack/QTempGaussMC (github.com/Jaded-Encoding-Thaumaturgy/vs-jetpack, MIT, v1.5 May 2026); vs_temporalfix (github.com/pifroggi/vs_temporalfix, MIT, Sep 2025); BM3DCUDA; ffmpeg `deflicker`/`normalize`/`cropdetect`/`afftdn` (ffmpeg.org).
- **DaVinci/neural:** Resolve free vs Studio (toolfarm.com; blackmagicdesign.com); pro tools (hs-art.com Diamant; thepixelfarm.co.uk PFClean; mtifilm.com DRS Nova; filmworkz.com DVO/Phoenix); ORT-DirectML limits (onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html); vs-mlrt v13.2 benchmark (github.com/AmusementClub/vs-mlrt); RTN (github.com/raywzy/Bringing-Old-Films-Back-to-Life); HAVC (github.com/dan64/vs-deoldify); DDColor-onnx (github.com/instant-high/DDColor-onnx).

_Confidence: High that these features are missing and that the OSS routes exist/are maintained; High on the DirectML neural limit (verified verbatim). Medium on per-tool integration effort and on how well each classical filter performs on Nic's specific footage — that needs the same eyeballed validation as the rest of the app._
