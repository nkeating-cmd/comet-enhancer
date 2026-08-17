# Comet Enhancer — Next Round of Improvements (research-backed)

_Compiled 2026-06-13; updated through v0.6.3. Scope: Windows, single NVIDIA GPU, ffmpeg + VapourSynth + vs-mlrt; content = home movies (camcorder/MiniDV/Hi8/DVD, mostly interlaced) + live-action films._

> ## 📌 STATUS CORRECTION — independent review, 2026-07-18
>
> The "DO NEXT" block below was written **2026-06-21 against v0.9.0**. The app is now **v0.10.0**. What changed, verified against source:
>
> - ✅ **Images mode shipped (v0.10.0, 17–18 Jul)** — `render_image()`, DAT photo models, before/after with a 1:1 detail crop, a user-settable MP "Size limit", **and a sequential batch queue**. **It is not on this roadmap at all** — it arrived via `docs/APPROACH-IMAGES-2026-07-15.md`, which is the design doc's own Phase 1. Read that doc's staleness notice before trusting it.
> - ⚠️ **Batch (item #12 / Images Phase 2) has effectively shipped for images** — for the image path only, and **ahead of the quality gate that both this roadmap and the images doc placed it behind.** The video batch queue is still unbuilt. If item #12 is kept, it now means "extend the existing sequential queue to video", not "build a queue".
> - ✅ **Item #7 (real-footage models + ONNX picker) is largely done** — SPAN shipped v0.7.0; the DAT "max quality" tier (`4xRealWebPhoto_v4_dat2`, `4xNomos2_hq_dat2`) shipped v0.10.0 **for images only**; custom-ONNX was surfaced in v0.8.3. **Not done: a max-quality tier for VIDEO.**
> - ✅ **Restoration Tier-1 + Tier-2 shipped in v0.8.0** — but item 3 below still reads as a build item. It is not; it is a *verification* item. Tier-2's plugin APIs were **built blind and remain unconfirmed on-machine** — that is the highest-risk unverified code in the project.
> - ✅ **RIFE (#9) shipped v0.7.0.** Already noted below.
> - 🔒 **Item 1 — THE GATE — IS STILL OPEN.** Now **5 weeks** (13 Jun → 18 Jul) and **4 minor versions**. Read "VALIDATE v0.9.0" below as **"VALIDATE v0.10.0"**.
> - 🔴 **Four latent bugs were found by building v0.10.0 rather than by testing v0.9.0** — AI+H.264+NVENC (dead since v0.3.0), `cancel_all` never killing a child process, an `installer.iss` version drift, and a `build.ps1` stderr trap. The gate run would have hit at least the first two in June. **This is the cost of the deferral, now measured rather than argued.**
>
> **The roadmap's own words, still true and now 5 weeks older:** *"No more building until this happens — every unvalidated layer compounds risk."*

## ▶ DO NEXT (as of v0.9.0; re-planned 2026-06-21 — see the status correction above; the app is now v0.10.0)

Status: a lot shipped fast (v0.4→v0.9 in ~10 days) — both render paths, restoration Tier-1 (ffmpeg) + Tier-2 (VS plugins, **built blind**), 10-bit output, re-tuned presets, file-add fixes, an audio chain (afftdn/loudnorm/deesser). **The catch: almost none of it is confirmed on Nic's real footage in the installed app.** The dominant risk is no longer "what to add" — it's "does the pile we built actually work and help on real content." Re-prioritised (the old steps 2–4 below remain the build queue, now strictly behind validation):

1. **🔒 VALIDATE v0.9.0 — Nic, before anything else.** Rebuild/install, then run a real home-movie + a real film through EVERY feature: clean-up + 10-bit, AI Live-action 2× + Resize, A/B compare, stabilise, the **Tier-2 restoration pack** (dust/scratch/MC-denoise/de-rainbow/weave — *most likely to break: built blind, plugin APIs unconfirmed*), and the audio toggles (Clean / Normalise loudness / De-ess). Capture `enhancer.log` on failures; eyeball what actually helps vs placebo/harm. **No more building until this happens — every unvalidated layer compounds risk.** Then fix what it surfaces (expect Tier-2 plugin-API fixes, à la v0.6.2).

1a. **In-app A/B preview viewer** (do early — force-multiplier): before/after *inside* the app (wipe or side-by-side) instead of opening files externally. Makes every later tuning decision fast and evidence-based.

⚠️ **Build-vs-buy checkpoint:** the real goal is a restored family archive. DaVinci Resolve Studio (~NZ$480 one-off) + Topaz already do most of this today. Continuing to build CE is justified by craft/control/cost-at-scale — legitimate — but if "get the archive done" is the aim, consider using the validated parts now + a commercial tool for the gaps, and set a "good enough to actually use" bar so polishing doesn't become the project.

2. ✅ **DONE (v0.7.1) — de-risk the gate run** (built; unverified on real content until step 1):
   - **AI-path projection warning** — `_render_ai()` now warns once when a full render projects >1 h.
   - **AI inference tiling + OOM error** — `inference()`/`DPIR()` tile (`tilesize=1024, overlap=16`) for ≥1080p sources; small frames untouched; AI failures get an actionable OOM hint.
   - **A/B compare for the AI path** — new `_render_compare_ai()` renders the enhanced range then hstacks it beside the original (`[AI compare]`); `render_compare()` auto-routes when AI is on. Makes "did the AI help, or go plastic?" judgeable.

3. **Then quality + restoration work** (full detail in `docs/RESTORATION-RESEARCH-2026-06-21.md`). Two parallel streams:
   - **Restoration layer for old home movies/film** (the "tidy up + remove dust" goal): Tier-1 ffmpeg wins first (deflicker · faded-colour auto-WB/normalize · cropdetect+fillborders overscan · afftdn audio cleanup — all ~zero new deps), then the **VS plugin pack** (RemoveDirt + DeScratch = dust/scratch · MVTools **MDegrain** MC-denoise · DepanStabilise gate-weave · DotKill dot-crawl). MVTools is the linchpin (also powers QTGMC + temporalfix).
   - **AI quality:** real-footage **"max quality" model tier** + prominent custom-ONNX (#7) → **TensorRT backend (reprioritised — now the gateway to neural restoration, not just speed: DirectML can't run DeformConv/GridSample, and TRT fixes RIFE ~2→34 fps; #11)** → **QTGMC** via **vs-jetpack `QTempGaussMC`** (the maintained path; havsfunc is legacy) (#8) → **vs_temporalfix** (animation-tuned — A/B first) (#10).

4. **Workflow unlock — Stage 3: batch queue** (drop a folder → apply a profile → run overnight; #12). This is the real need for restoring a *collection*, but it's wasted effort if per-clip quality isn't validated — keep it behind the gate. **SeedVR2** stays deferred (separate runtime, slow, hard-cases only).

_✅ RIFE (was Stage-2 #9) shipped in v0.7.0 — DONE, not pending._

_Other tech debt (non-blocking): AI installer extracts vs-mlrt runtimes to the AI-dir root while models live in `vapoursynth64/plugins` (the `VPY_TEMPLATE` LoadPlugin + `models_path` override handles it); AI renders re-encode audio to AAC (lossless lost); CLAUDE.md was consolidated 2026-06-20._

## Bottom line up front (historical — kept for the reasoning behind the staging)

The AI gate (Stage 0 below) is now cleared. **The bundled AI models are anime-trained** (`RealESRGANv2-animevideo`, `Real-CUGAN`, waifu2x) — they under-perform on live-action even though the path runs, which is why **DO NEXT #2 (built-in real-footage model)** is the top build item.

---

## Stage 0 — Gate ✅ CLEARED (2026-06-13, v0.6.2)

- **The AI render path now runs end-to-end.** Validated on the installed stack: RealESRGAN AnimeVideo 2x → valid hevc 640×480 (2× upscale, DirectML GPU), vspipe→ffmpeg→MKV. Fixed two bugs: `cmd /c` quoting (pass pipeline as a single quoted string) and vs-mlrt plugin/model layout (explicit `LoadPlugin` + `vsmlrt.models_path` override in `VPY_TEMPLATE`). No AI reinstall needed. **Stage 2 is now open.** Only remaining check: Nic drives a real home-movie/film clip through an AI preview in the GUI (pipeline proven; content-on-real-footage is the last visual confirm).

---

## Stage 1 — ffmpeg-path wins  ✅ SHIPPED in v0.6.0 (2026-06-13)

> Status: **ALL SIX DONE** — A/B compare (#1), stabilisation (#2), MiniDV/VHS presets (#3), film grain (#4), AV1 (#5) shipped in v0.6.0; portable profiles (#6) + a Clean-up layout-alignment fix shipped in v0.6.1. Stage 1 complete. Stage 2 remains gated on the AI render path proving out.


Ordered by value/effort. All are testable headlessly the way Render-range/Deinterlace were.

| # | Feature | Why it matters for Nic's content | Effort |
|---|---|---|---|
| 1 | **Synchronised A/B before/after preview** | The #1 feature cited by Topaz *and* Vapourkit users. Render the 30 s preview alongside the matching original (wipe slider or side-by-side) so you can actually see whether a setting helped. De-risks every other tweak. | Medium |
| 2 | **Stabilisation (vidstab two-pass)** | Already flagged; libvidstab confirmed in your ffmpeg. Handheld home video had no physical stabiliser — biggest single perceived-quality lift for camcorder footage. `vidstabdetect` → `vidstabtransform`. | Medium (two-pass flow) |
| 3 | **More presets: MiniDV / VHS-8mm** | Home movies are overwhelmingly interlaced tape. A correct one-click starting point (deinterlace on + tape-appropriate denoise) matters more here than anywhere. Trivial given presets already exist. | Low |
| 4 | **Configurable film-grain add** | Denoise/sharpen/AI make footage look "plastic"; a grain slider (ffmpeg `noise`/VapourSynth `AddGrain`) restores a filmic look. Standard in Topaz film presets. | Low |
| 5 | **AV1 output (av1_nvenc / libsvtav1)** | Both confirmed in your ffmpeg. Much smaller files for archiving a family library. Add to the codec dropdown + `build_video_args`. | Low–Med |
| 6 | **Portable/shareable profiles** | Vapourkit's `.vkfilter`/`.vkworkflow` idea. Export/import a "Dad's-camcorder" recipe as a file — back up, version, reuse across machines. You already have profiles internally. | Low |

---

## Stage 2 — AI-path improvements (only after Stage 0 passes)

| # | Feature | Why | Effort |
|---|---|---|---|
| 7 | **Real-footage upscale models + ONNX picker** | Replace anime defaults. Ship **SPAN real-world weights** as default (fast + good), **4xNomosWebPhoto / RealWebPhoto-DAT2** as "max quality", **Compact** as "fast". Surface the existing custom-ONNX import prominently. This is the biggest AI quality win and mostly a model-swap. | Low–Med |
| 8 | **QTGMC deinterlace (motion-compensated)** | The OSS gold standard for interlaced tape — beats `bwdif` clearly on motion. Needs the havsfunc/mvtools/znedi3/fmtconv stack, which the embedded VapourSynth (now installed) can host. Expose Hybrid-style: deinterlace / deinterlace+denoise / denoise-only. CPU-heavy/slow → offer as the "quality" tier next to bwdif. | Medium |
| 9 | **RIFE frame interpolation** | Native in vs-mlrt; **works well on live-action** (unlike anime). Optional fps doubling smooths choppy old footage. Use RIFE 4.25+ on TensorRT, expose scene-change handling. | Medium |
| 10 | **vs_temporalfix after AI upscale** | Per-frame AI upscalers shimmer/flicker on real footage; this VapourSynth pass restores temporal coherence. Cheap insurance once upscaling is on. | Low |
| 11 | **TensorRT backend option** | You currently use DirectML (generic-gpu). TensorRT is markedly faster on Nic's NVIDIA GPU; cost is a per-GPU engine build (minutes, cached) + larger bundle. Offer as an opt-in "faster on NVIDIA" toggle. | Medium |

---

## Restoration layer — home movies / film (research 2026-06-21; full detail in `docs/RESTORATION-RESEARCH-2026-06-21.md`)

The consumer AI tools (Topaz/AVCLabs/DVDFab/HitPaw) don't do dust/scratch/deflicker — those live in Resolve Studio ($295) + pro suites — so this is where CE can lead. Key constraint: **ORT-DirectML can't run the neural restorers' ops (DeformConv/5-D GridSample); the classical layer below is backend-agnostic and shippable now.**

| Tier | Add | Fixes | Route | Deps |
|---|---|---|---|---|
| **1 ✅ v0.8.0** | Deflicker · faded-colour (normalize) · audio cleanup (afftdn) _(overscan auto-crop deferred)_ | old-film flicker, red/magenta fade, hiss/hum | ffmpeg, gated via cached `has_filter()` | **none** |
| **2 ✅ v0.8.0** | **RemoveDirt + DeScratch** (dust/scratch) · **MVTools MDegrain** (MC-denoise) · DePan (gate-weave) · DotKill (dot-crawl) | dust/dirt/scratches, grain on motion, film weave, VHS chroma crawl | restoration pack (PyPI wheels + RemoveDirt .7z) → plugins dir; vpy `{RESTORE}` stage. **First cut — confirm on-machine** | GPL-2 plugins |
| **3** | QTGMC (`vs-jetpack QTempGaussMC`) · vs_temporalfix | best tape deinterlace, post-upscale shimmer | VS plugins (MVTools/znedi3/fmtconv) — CPU-heavy | MIT/GPL |
| **4** | TensorRT backend → neural dust/scratch (RTN/ProPainter) · colourise (HAVC/DDColor) · face recovery | severe damage, B&W, soft faces | TensorRT/CUDA or PyTorch sidecar | heavy |
| **5 (frontier)** | **One-step diffusion VSR** — SeedVR2 (ICLR 26), FlashVSR (CVPR 26); cf. Topaz Starlight | reconstructs detail on degraded footage | **ComfyUI / PyTorch sidecar** (NOT vs-mlrt) — experiment first, then optional engine | very heavy (12–24 GB VRAM) |

**Diffusion track (frontier, June 2026 — see `docs/BLEEDING-EDGE-RESEARCH-2026-06.md`):** the bleeding edge is one-step diffusion video restoration (SeedVR2, FlashVSR, Topaz Starlight). It won't run on vs-mlrt/DirectML — experiment OUTSIDE the app first via ComfyUI on a real clip, A/B vs SPAN, and only integrate (as a separate "experimental" sidecar) if it beats SPAN on Nic's content. The in-architecture TensorRT track (better CNN models + RIFE speed) is the safer parallel upgrade.

Sequence: Tier 1 now → run the gate (with a dust/deflicker/colour pass) → Tier 2 (the substance of "tidy up old home movies") → Tier 3 → Tier-4 neural wave behind TensorRT. Licensing: Tier-2 plugins are GPL-2 — fine for the personal build; a flag if CE is ever distributed.

**Audio (shipped v0.9.0):** ffmpeg-native `build_audio_af` chain — afftdn denoise + highpass/lowpass (Clean audio), deesser (De-ess), loudnorm EBU R128 (Normalise loudness — biggest clarity win). Tested end-to-end in ffmpeg. **Next audio tier:** arnndn (RNNoise — ffmpeg-native, but model path needs the cwd trick) → **DeepFilterNet** (SOTA speech enhancement, CPU-real-time, open weights — a small sidecar; the audio analogue of the diffusion-video track).

## Stage 3 — Bigger bets

| # | Feature | Why | Effort |
|---|---|---|---|
| 12 | **Batch queue** | Single biggest workflow gap vs every competitor. Drop a folder, apply a profile, run overnight — the difference between processing one clip and restoring a *collection*. Render engine already exists; mainly queue + UI. | Medium–High |
| 13 | **SeedVR2 as an optional offline "premium restore"** | The one genuinely new 2026 technique worth the cost: ByteDance one-step diffusion video restorer, class-leading on badly degraded VHS/Hi8, temporally consistent. **But** it's a separate ComfyUI/PyTorch backend (not vs-mlrt) and slow (minutes/clip). Integrate as a distinct backend, not through the ONNX runtime. Defer until Stage 1–2 land and there's a hard-case need. | High |

---

## Red-team / things to NOT do

- **Don't expand AI models before Stage 0.** Tempting, but unproven path = wasted effort.
- **Don't adopt chaiNNer-style node-graph UI.** Conflicts with the single-user, single-file simplicity. The reorderable-chain value is captured by the model picker (#7) without the complexity.
- **Don't force SeedVR2 through vs-mlrt.** It won't go; it's a separate runtime. Treat it as an optional backend or not at all for now.
- **Mind GitHub's 60 req/hr unauth API limit** if you keep iterating on the installer (asset resolution makes 4 calls/run).

## Suggested immediate next step

Stage 1 #1 (A/B preview) or #2 (stabilisation) — both ship value on the proven ffmpeg path with no dependency on the still-unproven AI path. A/B preview also makes evaluating every future change far easier, so it's the highest-leverage single build.

## Sources
- vs-mlrt: https://github.com/AmusementClub/vs-mlrt — OpenModelDB: https://openmodeldb.info — Hofmann models: https://github.com/Phhofm/models
- SeedVR2: https://github.com/IceClear/SeedVR2 · https://arxiv.org/abs/2506.05301 · https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler
- RIFE/interpolation: https://github.com/HolyWu/vs-rife · https://apatero.com/blog/rife-vs-film-video-frame-interpolation-comparison-2025
- Temporal coherence: https://github.com/pifroggi/vs_temporalfix · Denoise: https://github.com/WolframRhodium/VapourSynth-BM3DCUDA · https://github.com/mysteryx93/xClean
- Peer apps: https://github.com/Kim2091/vapourkit · https://docs.topazlabs.com/topaz-video/reference-guide/presets · https://www.selur.de/changelog · https://staxrip.readthedocs.io/features.html · https://docs.video2x.org/
