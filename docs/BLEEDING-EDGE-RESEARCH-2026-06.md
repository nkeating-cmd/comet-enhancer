# Comet Enhancer — Bleeding-edge restoration/upscaling research (June 2026)

_Goal: survey the newest restoration/upscaling algorithms (incl. Topaz), and find what we can realistically experiment with to push Comet Enhancer further. Web research, June 2026._

## Bottom line up front

The frontier has moved decisively to **one-step diffusion video restoration** — diffusion quality (it *reconstructs* plausible detail rather than sharpening) but in a **single forward pass** instead of 30–50 denoising steps, which is what finally makes it usable on real footage. The three to know: **Topaz Starlight** (the commercial benchmark, now partly local), and two open models you can actually run — **SeedVR2** (ByteDance, ICLR 2026) and **FlashVSR** (CVPR 2026, real-time-oriented).

The catch for us: **none of these run on Comet Enhancer's current engine.** They're PyTorch/CUDA, heavy, and live in **ComfyUI**, not vs-mlrt/DirectML. So the smart play is two tracks:

- **Track A — in-architecture (safe, do anyway):** the planned **vs-mlrt TensorRT backend**. It won't run diffusion, but it unlocks faster/better *CNN* per-frame models and fixes RIFE speed. Low risk, fits the app.
- **Track B — bleeding edge (experiment first, integrate later):** **SeedVR2 / FlashVSR via ComfyUI**, run *outside* the app on a real clip of your footage, A/B'd against the current SPAN 2×. Only integrate (as an optional "experimental" sidecar engine) if it genuinely beats SPAN on *your* content. Diffusion's win is biggest on *degraded* footage; on your already-clean home video the gain may be smaller and the **hallucination risk** (invented faces/text) higher — so test before building.

**Confidence: High** on the landscape and that diffusion = PyTorch/ComfyUI not vs-mlrt; **Medium** on whether it's worth integrating for *your* clean footage — that's exactly what the experiment answers. The decisive unknown is **your GPU's VRAM** (see end).

## The landscape (what's new, 2025–26)

### Diffusion video restoration — the bleeding edge
| Model | What / why notable | Run it | VRAM | Notes |
|---|---|---|---|---|
| **Topaz Starlight** | First diffusion video enhancer; full temporal consistency. The commercial bar. | Cloud (original); **Starlight Mini** now in-app local; a newer local model 3–5× faster than Mini | Mini **10 GB+** NVIDIA; new local **16 GB min / 32 GB rec.** | Closed, paid. Best-in-class quality reference. |
| **SeedVR2** (ByteDance, ICLR 2026) | **One-step** diffusion-transformer; restores **any resolution in a single step**; adaptive window attention. The standout *open* one. | **ComfyUI** (`numz/ComfyUI-SeedVR2_VideoUpscaler`); repo `ByteDance-Seed/SeedVR` | 7B FP16 **24 GB**; FP8 **12–16 GB**; GGUF Q4 + BlockSwap + VAE-tiling **≤8 GB** (10–20% slower) | 3B & 7B variants. Research-licensed weights — fine for personal use, verify before distributing. |
| **FlashVSR** (CVPR 2026) | One-step **streaming/real-time-oriented** VSR; sparse attention + tiny decoder. The *fast* diffusion option. | ComfyUI (several nodes incl. an "Ultra Fast" fork) | Low-VRAM tiling supported | Recommended at **4×**. |
| **DOVE / STAR / RealisVSR / OSDEnhancer / InstaVSR** | Research one-step / real-world VSR (STAR uses text-to-video priors; RealisVSR targets 4K; OSDEnhancer & InstaVSR are 2026). | Mostly research code | varies | The pipeline behind the productised tools above; watch, don't depend on yet. |

### Non-diffusion (CNN/transformer) — what fits vs-mlrt
These export to ONNX/TensorRT and run in the *current* engine family (the SPAN model you already use is one). Worth adding via the TensorRT track: real-world **DAT, HAT, DRCT, RealPLKSR, MambaIR, SeemoRe** weights from OpenModelDB (live-action/film-trained). vs-mlrt already supports waifu2x/DPIR/RealESRGAN/Real-CUGAN/RIFE/SCUNet/ArtCNN on ONNX Runtime 1.23 (RTX 50-series ready). **BasicVSR++ / recurrent / diffusion do NOT work here** (deformable conv / 5-D ops; the BasicVSR++→ONNX request is still open).

### The experimentation ecosystem
- **ComfyUI** = the de-facto playground for diffusion video models (SeedVR2, FlashVSR, STAR nodes); can be driven headlessly as an API backend.
- **vs-mlrt + TensorRT** = the fast path for ONNX-able CNN SR (and RIFE). Reference: `styler00dollar/VSGAN-tensorrt-docker`.
- **chaiNNer + Spandrel** = load/convert a huge range of architectures (PyTorch/ONNX/TensorRT) — good for trying models and exporting ONNX.

## Recommended experimentation plan

1. **Experiment BEFORE integrating (no code).** Install **ComfyUI** + the **SeedVR2** node and the **FlashVSR** node. Take a 5–10 s clip of a real home movie and run: (a) current Comet Enhancer SPAN 2×, (b) SeedVR2, (c) FlashVSR. A/B them. This answers "is diffusion worth it for *my* footage?" for the cost of an afternoon, before we build anything. Watch faces/text for hallucination.
2. **If a diffusion model wins**, integrate it as an **optional "Experimental restore" engine** that drives a **headless ComfyUI** (or a small PyTorch sidecar) — kept entirely separate from the proven vs-mlrt path, behind its own install + clear "slow / GPU-heavy / may invent detail" labelling. This matches the existing roadmap's "SeedVR2 as a separate backend" note.
3. **In parallel, build the TensorRT backend** (Track A, already roadmap #11). It's the safe, in-architecture quality bump: faster CNN SR + a real-footage "max quality" model tier (DAT/RealPLKSR) + RIFE at ~34 fps instead of ~2. No diffusion complexity.
4. **Sequence vs the gate:** all of this still sits behind the one real-content validation run. Don't integrate diffusion before you've eyeballed it on your own footage (step 1).

## Caveats / red-team
- **Hallucination risk:** diffusion *invents* detail. Great on degraded footage, risky on faces/text/home-movie specifics — always A/B and judge per clip. Not a "set and forget" for a family archive.
- **VRAM is the gate** (decides everything): SeedVR2 FP16 wants 24 GB; 12–16 GB via FP8; ≤8 GB via GGUF+BlockSwap (slower). FlashVSR tiles for low VRAM. Topaz local diffusion wants 16–32 GB.
- **Speed:** one-step diffusion is *seconds per frame*, not the minutes of multi-step — but still far slower than CNN/SPAN. A feature film is an overnight-or-longer job.
- **Licensing:** open-model weights are research-oriented — fine for personal restoration, verify before any distribution (Caitlin's domain).
- **Don't over-rotate:** for footage that's already "pretty clean," the TensorRT-CNN track + the v0.8.3 quality levers (10-bit, deband+grain, AI SPAN) may get 90% of the benefit at a fraction of the complexity. Diffusion earns its keep on the *hard* cases (badly degraded VHS/8mm).

## Sources (accessed June 2026)
- Topaz Starlight / Starlight Mini — topazlabs.com/starlight · docs.topazlabs.com/topaz-video/project-starlight-series/starlight-mini · topazlabs.com/updates/precision · prnewswire.com (Project Starlight launch)
- SeedVR2 — iceclear.github.io/projects/seedvr2 · github.com/ByteDance-Seed/SeedVR · github.com/numz/ComfyUI-SeedVR2_VideoUpscaler · arxiv.org/abs/2506.05301
- FlashVSR — github.com/OpenImagingLab/FlashVSR (CVPR 2026) · github.com/1038lab/ComfyUI-FlashVSR · huggingface.co/JunhaoZhuang/FlashVSR-v1.1
- Research VSR — STAR arxiv.org/abs/2501.02976 (github.com/NJU-PCALab/STAR) · DOVE arxiv 2505.16239 · RealisVSR arxiv 2507.19138 · OSDEnhancer arxiv 2601.20308 · InstaVSR arxiv 2603.26134
- Ecosystem — github.com/AmusementClub/vs-mlrt/releases · github.com/chaiNNer-org/chaiNNer · github.com/styler00dollar/VSGAN-tensorrt-docker · openmodeldb.info
