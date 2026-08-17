# Diffusion upscaling experiment — SeedVR2 & FlashVSR on a 12 GB GPU

_Run this yourself, outside Comet Enhancer, to judge whether one-step diffusion restoration beats the app's SPAN 2× on YOUR footage — before we build any integration. ~1–2 hours, no app changes. (June 2026.)_

## What you're testing & why
You'll upscale the **same short clip** three ways and compare: (A) Comet Enhancer **Live-action 2× (SPAN)** — your current baseline; (B) **SeedVR2** — one-step diffusion, best quality; (C) **FlashVSR** — one-step diffusion, fast/low-VRAM. The question: does diffusion add *real* detail worth the cost, or does it just invent stuff (hallucinate faces/text)? On a 12 GB card both B and C are workable with tiling + block-swap; keep clips short and resolution modest.

## Prereqs
- NVIDIA driver current; ~40 GB free disk (models are big); the clip you'll test.
- A 5–10 second clip of a **real home movie** (ideally one you've already run through Comet Enhancer). Cut it with: `ffmpeg -ss 00:00:10 -t 8 -i "input.mkv" -c copy clip.mkv`
- **Make the baseline first:** in Comet Enhancer, load that clip, set AI → Live-action 2×, Resize 1080p, and render it. That's your "A".

## Step 1 — Install ComfyUI (the playground)
1. Download **ComfyUI Windows portable** from the ComfyUI releases (github.com/comfyanonymous/ComfyUI → "Direct link to download", the `ComfyUI_windows_portable_nvidia` 7z).
2. Extract somewhere with space (e.g. `D:\ComfyUI_windows_portable`).
3. Run `run_nvidia_gpu.bat` once to confirm it opens at `http://127.0.0.1:8188`, then close it.
4. Install **ComfyUI-Manager** (github.com/ltdrdata/ComfyUI-Manager) — git clone it into `ComfyUI/custom_nodes`, or use the one-click installer. This makes adding the model nodes a click instead of manual.

## Step 2 — SeedVR2 (best quality)
- **Node:** open ComfyUI → **Manager → Custom Nodes Manager → search "SeedVR2"** → install **ComfyUI-SeedVR2_VideoUpscaler** (`numz`). (Or `git clone https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler` into `custom_nodes` then `python_embeded\python.exe -m pip install -r ...\requirements.txt`.) Restart ComfyUI.
- **Models (12 GB pick):** use the **7B FP8** model (fits ~12–16 GB) or the **3B** if you hit OOM. The node downloads models on first run, or grab them from HuggingFace `numz/SeedVR2_comfyUI`.
- **12 GB settings (important):**
  - Enable **BlockSwap** (swaps transformer blocks to system RAM — lets the 7B run on 12 GB for ~10–20% slower; raise the swap count until it stops OOM-ing).
  - Enable **VAE tiling**.
  - If still tight, drop to the **3B** model or a **GGUF Q4** quant.
  - Keep the source small: feed ~**480p** and upscale **2×** (to ~960p) for the test — not 4K. Short clip (≤8 s) only.
- Load the example workflow that ships with the node (drag its `.json`/`.png` from the repo's `examples` onto the canvas), point the loader at `clip.mkv`, set the model + the settings above, and run. Save the output.

## Step 3 — FlashVSR (fast / low-VRAM)
- **Node (use the low-VRAM fork):** `git clone https://github.com/lihaoyun6/ComfyUI-FlashVSR_Ultra_Fast` into `custom_nodes`, then `python_embeded\python.exe -m pip install -r ComfyUI-FlashVSR_Ultra_Fast\requirements.txt`. (This fork replaces the Block-Sparse-Attention kernel with Sparse-Sage, so **no custom-kernel compiling** — much smoother on Windows. Your 4070/3060-class card is newer than Turing, so the `triton<3.3.0` note does NOT apply to you.)
- **Models:** download the whole **`FlashVSR` folder** from HuggingFace `JunhaoZhuang/FlashVSR` into `ComfyUI/models/FlashVSR` (files: `LQ_proj_in.ckpt`, `TCDecoder.ckpt`, `diffusion_pytorch_model_streaming_dmd.safetensors`, `Wan2.1_VAE.pth`).
- **12 GB settings (from the repo):** `mode = tiny`, `scale = 4` (drop to `2` only if VRAM-bound), `tiled_vae = True`, `tiled_dit = True`, `unload_dit = True`, `color_fix = True`. Tune `tile_size`/`tile_overlap` if you see seams. Use the "long video pipeline" if the clip is more than a few seconds.

## Step 4 — A/B compare (the actual point)
Put A (SPAN), B (SeedVR2), C (FlashVSR) side by side at the **same output height** and inspect at **100% zoom**. Judge:
- **Real detail vs invented detail** — does it recover texture that's plausibly *there*, or paint in new stuff?
- **Faces & text** — the hallucination danger zone. Do faces stay *the same person*? Does any text/number stay correct? This is where diffusion can fail badly on family footage.
- **Temporal stability** — play it: any shimmer/flicker/"boiling" between frames? (SeedVR2/FlashVSR are built for this; check anyway.)
- **Colour & contrast** — FlashVSR's `color_fix` matters here.
- **Time taken** — note sec/frame; multiply out to a full reel to see if it's an overnight job.

A quick side-by-side: `ffmpeg -i A.mp4 -i B.mp4 -filter_complex hstack out_AB.mp4` (match heights first).

## If it OOMs (12 GB realities)
- SeedVR2: more BlockSwap → smaller model (7B→3B) → GGUF quant → smaller input res → shorter clip.
- FlashVSR: `tiled_dit`/`tiled_vae`/`unload_dit` all True → `scale 2` → smaller `tile_size` → long-video pipeline.
- Close other GPU apps (browsers, the app, games). Watch VRAM in Task Manager → Performance → GPU.

## How to read the result → decision
- **Diffusion clearly wins on your footage (esp. the rougher clips), faces hold up** → worth integrating as an optional "Experimental restore" engine (a headless-ComfyUI/PyTorch sidecar, kept separate from the proven vs-mlrt path). Tell me and I'll scope it.
- **Marginal win, or it hallucinates faces** → don't integrate yet; the safer **TensorRT-CNN track** (better real-footage models + faster RIFE, in-app) gets most of the benefit without the risk. 
- Either way you'll *know*, from your own eyes on your own footage, for the cost of an afternoon.

## Caveats
- Diffusion **invents** detail — never a blind "set and forget" for an irreplaceable family archive; always A/B.
- 12 GB = short clips / modest res for the test. Real reels are overnight jobs even at one-step.
- Model weights are research-licensed — fine for personal restoration; verify before any distribution.

## Links
- ComfyUI — github.com/comfyanonymous/ComfyUI · Manager — github.com/ltdrdata/ComfyUI-Manager
- SeedVR2 — github.com/numz/ComfyUI-SeedVR2_VideoUpscaler · weights huggingface.co/numz/SeedVR2_comfyUI · paper arxiv.org/abs/2506.05301
- FlashVSR (low-VRAM fork) — github.com/lihaoyun6/ComfyUI-FlashVSR_Ultra_Fast · weights huggingface.co/JunhaoZhuang/FlashVSR · upstream github.com/OpenImagingLab/FlashVSR
