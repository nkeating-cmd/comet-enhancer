# THE SIBLING TRACK — heavy damage, outside the app

**Date:** 2 August 2026 · **Status:** recommended stack, not yet installed
**Why this document exists:** Nic's decision of 2 Aug was that Comet Enhancer stays ONNX-only and the hard photos go elsewhere. "Elsewhere" was previously a hand-wave. This is the concrete version.

---

## The division of labour

| | Comet Enhancer (v0.12.0) | This track |
|---|---|---|
| Handles | The easy 90% — batch cleaning, upscaling, colourisation, provenance | The 20–40 photos with tears, creases, missing regions, damaged faces |
| Runtime | ONNX / vs-mlrt / DirectML, no torch | ComfyUI + PyTorch, whatever fits 12 GB |
| Licence | Tier-1 only, publishable | Irrelevant — private use, never redistributed |
| Batch? | Yes, sequential queue | No. One photo at a time, by hand |
| Time per photo | Seconds to minutes, unattended | **45–90 minutes, attended** |

The bottleneck in this track is **masking and judgement, not compute**. That is why the recommendation optimises the front end rather than the model.

---

## 1 · The stack

**Front end: Krita + Krita AI Diffusion v1.51.1** (Acly, June 2026), pointed at your existing portable ComfyUI server via Settings → Custom server — *not* its own managed install.

Why Krita rather than ComfyUI's mask editor:
- A real pressure-sensitive brush with **soft edges**. ComfyUI's editor is a hard-edged circle, and soft mask edges are what make an inpaint invisible.
- Layers — the original stays untouched underneath, every repair is a layer you can dial back or delete.
- Live iteration: repaint a region five times in two minutes without re-queuing a graph.

**Backend nodes** (add to `setup-comfyui-experiment.ps1`, ComfyUI ≥ v0.20.1):

| Node pack | What it gives you |
|---|---|
| `Acly/comfyui-inpaint-nodes` | LaMa, MAT, Fill Masked, Expand/Blur Mask, **Color Match (Masked)** |
| `lquesada/ComfyUI-Inpaint-CropAndStitch` | Crop around the mask, run at native model resolution, stitch back — **unmasked pixels stay bit-identical** |
| `scraed/LanPaint` v1.5.3 | Turns *any* model into a masked inpainter without a Fill checkpoint. Supports Flux.2 Klein, Qwen-Image-Edit, SDXL, Z-Image |
| `EricRollei/HYPIR-ComfyUI` | The global restoration pass — see §3 |
| `PozzettiAndrea/ComfyUI-SAM3` | Object masking assist (gated model — request HF access first) |
| `ltdrdata/ComfyUI-Impact-Pack` | FaceDetailer, only if you do face inpainting |

**Models:** `big-lama.pt` (200 MB) · `MAT_Places512_G_fp16` · **Flux.2 Klein 4B fp8** (measured **8.4 GB distilled / 9.2 GB base**) · `flux1-fill-dev-Q4_K_S.gguf` as the predictable fallback (**7.5 GB @ 512²** measured) · `HYPIR_sd2` + SD 2.1-base (~1.23 GB of HYPIR weights) · `sam3.pt`.

**Skip:** IOPaint (**archived 13 Aug 2025**, read-only) · FlashVSR (video super-resolution only — not applicable to stills) · Qwen-Image-Edit unless via Nunchaku INT4, because its 20B transformer + 7B VL encoder is ~28 GB in bf16 and **will not fit 31.7 GB of system RAM comfortably**, let alone 12 GB of VRAM.

---

## 2 · The finding that inverts community consensus

**SUPIR is the most-recommended tool for old photos and it performs poorly on them.**

From "How far have we gone in Generative Image Restoration?" (arXiv 2603.05010, CVPR 2026) — 20 models, human-scored, on a dataset that is 17% old colour photo / 14% old B/W / 17% old film:

| Model | Overall mean ↑ | Avg rank ↓ | Old colour photo ↑ |
|---|---|---|---|
| **HYPIR** | **2.775** | **3.13** | **2.68** |
| PiSA-SR | — | — | 2.46 |
| DiffBIR | — | — | 2.35 |
| **SUPIR** | 2.235 | 9.06 | **1.69** |
| Nano Banana | 1.401 | ~16 | — |

**Use HYPIR, not SUPIR.** It is from the same lab as DiffBIR (XPixelGroup), runs on SD 2.1 + a 1.04 GB LoRA, fits 12 GB easily with tiled decode, and is non-commercial — which does not matter on this track.

Correction to a prior note: the "SUPIR needs 14 GB at 2× on a 4090" figure is **input-size dependent, not a constant**. SUPIR at fp8 with tiled VAE does 512p → 2048 under 10 GB. It fits — it is just not very good at this. (SUPIR is now in ComfyUI core as `SUPIRApply` since v0.20.1; kijai's wrapper is deprecated.)

---

## 3 · The ordered workflow

1. **Scan at maximum resolution. Keep a 16-bit master you never overwrite.** The scan is your ceiling; nothing downstream raises it.
2. **Geometry only** — deskew, crop, perspective. No model.
3. **Global tone on the 16-bit master** — levels, curves. Still no model.
4. 🔴 **LaMa erase pass on fine damage — scratches, dust, creases, tape lines. This must happen before any diffusion model sees the image.** A diffusion model reads a scratch as *content* and will "restore" it into a feature: a crease across a face becomes a wrinkle, a scratch across a wall becomes a cable. LaMa cannot do this because it cannot invent — it is Fourier-convolutional, it continues texture. That limitation is precisely why it goes first.
5. **Large structural reconstruction, one region at a time** — crop-and-stitch + LanPaint + Flux.2 Klein. Separate pass per region. Re-roll aggressively.
6. **Faces last, individually** — see §4. Never a blind pass over the whole image.
7. **Optional single global pass — HYPIR at low strength.** Skip it entirely if Comet Enhancer is already doing your upscale and denoise; running both is the drift trap below.
8. **Colourise in Comet Enhancer**, after structure repair. Colourisers need clean input and colourising damage bakes it in.
9. **Grain unification pass.** Repaired regions are always too clean. This is what sells the result.

### The canonical node graph

```
LoadImage ──► [mask painted in Krita]
  └─► InpaintCrop (context_expand, force 1024/2048 square)
        └─► Fill Masked (telea)        ← model sees texture, not black
              └─► LanPaint KSampler (NumSteps 5, Lambda 6–8) + Flux.2 Klein 4B
                    └─► VAEDecode
                          └─► InpaintStitch    ← unmasked pixels bit-identical
                                └─► Color Match (Masked)
                                      └─► SaveImage
```

`Color Match (Masked)` exists in Acly's pack with the README note "Corrects shifts in non-masked regions (useful with Flux 2 Klein)". That node exists *because* modern editors drift colour globally. Treat its existence as evidence.

### Drift flags — where two generative models in series will hurt you

- 🚩 **Any full-frame generative pass after another full-frame generative pass.** Every VAE round-trip is lossy; two means visible softening plus a colour shift.
- 🚩 **Feeding a full-resolution scan to Qwen-Image-Edit or Flux Kontext.** Documented silent downscale to ~1 MP ([ComfyUI #9481](https://github.com/Comfy-Org/ComfyUI/issues/9481)) — maintainers confirm operating outside 1 MP "shifts the model's behavior from editing toward generating". Always crop-and-stitch.
- 🚩 **Face restoration → whole-image restoration.** The second pass re-invents the face you just preserved. Faces must be the last generative operation on those pixels.
- 🚩 **Anything unmasked.** If the model can write to a pixel, it will change it.
- 🚩 **8-bit round-trip for global work.** ComfyUI's `SaveImage` writes 8-bit PNG. Small composited regions are fine; all global tonal work belongs on the 16-bit master.

This is the same rule as `CHARTER.md` R2, arrived at independently.

---

## 4 · Faces — the identity claim is CONFIRMED, and it is worse than assumed

Read directly from the CodeFormer paper (arXiv 2206.11253), Tables 1 and 3:

| CelebA-Test | IDS (ArcFace cosine) ↑ |
|---|---|
| Degraded input | 0.32 |
| GFP-GAN | 0.42 |
| GPEN | 0.54 |
| **CodeFormer** | **0.60** |
| **Code GT** — ground truth *through* the codebook, i.e. the architectural ceiling | **0.89** |
| Ground truth | 1.00 |

The VQ codebook plus fixed decoder discards **11% of identity even when handed a perfect clean image**. CodeFormer recovers roughly half the recoverable gap.

**The `w` folklore is refuted by the paper's own ablation.** Table 3: `w=0` → LPIPS 0.307, IDS 0.58. `w=1` → LPIPS 0.297, IDS **0.60**. Moving `w` across its entire range changes identity by **0.02** — and LPIPS is *better* at `w=1`, contradicting the paper's own prose. "w ≈ 0.6–0.8 preserves identity" is unsupported. What `w` modulates is texture character, not likeness.

**Nothing available today fixes this.** NTIRE 2026's Real-World Face Restoration challenge had to enforce identity as an *admission threshold* (AdaFace cosine ≥ 0.3–0.6); one strong team was disqualified with 82 images below it. IConFace (May 2026) is the best reference-aware approach — no confirmed weight release.

### What actually preserves a real person's likeness, in order

1. **Do not generatively restore the face at all** if any real detail survives. Manual clone/heal in Krita, LaMa on the damage, mild non-generative sharpen. Blind restorers do not raise your fidelity ceiling — they replace it.
2. 🌟 **Train a per-person LoRA from the archive.** This is Nic's unique advantage and nobody else's: dozens of other photos of these exact people exist. A rank-16/32 LoRA on 15–25 face crops of one person, applied during a **masked, low-denoise, crop-and-stitch** inpaint, is grounded in *her actual face* rather than FFHQ's average face. ~20–40 min per person, one-off, amortised across every photo they appear in.
3. **Reference conditioning** (PuLID / IP-Adapter FaceID) — cheaper, weaker, imposes its own look.
4. **Blind restorers as texture only** — composite back at 25–50% opacity, never full strength on the primary subject.

### 🌟 Add an identity QA gate

Mirror NTIRE's protocol: compute AdaFace or ArcFace cosine similarity between the restored face and a *different, undamaged* archive photo of the same person. **Reject below ~0.5.** Ten lines of Python. It converts "does it still look like her?" from an argument into a number — and given how much identity is measurably lost, it is the single highest-value addition to this track.

---

## 5 · Masking — still unsolved, so plan around it

SAM 3 segments **objects**. It will give you "the torn corner region"; it will not give you a crease, because a crease is not an object. BOPBTL's scratch mask is six years old, synthetic-trained, and needs dlib on Windows (CMake + a manual wheel) — worth 30 minutes as a first-pass mask you then correct, not worth fighting for.

**Recipe per photo:**
1. SAM 3 point-prompt for large missing regions that coincide with object boundaries.
2. Hand-brush everything else in Krita — creases, tears, water stains — soft brush at 60–80% flow.
3. `Expand Mask` 4–8 px, `Blur Masked`, before sampling.
4. Keep **separate masks** for "LaMa-able" line damage and "needs-invention" holes. This split is the highest-leverage decision in the whole workflow.

---

## 6 · The honest time budget

| Step | Time |
|---|---|
| Prep, geometry, tone | 5 min |
| **Mask painting — the dominant cost** | **10–30 min** |
| LaMa erase, 2–4 iterations | 5 min (compute < 5 s each) |
| 2–4 generative inpaint regions @ 2048² | 10–25 min |
| Face work — manual or LoRA inpaint | 10–40 min |
| Optional HYPIR global pass | 6–15 min compute, unattended |
| Grain match, QA, identity score | 10 min |
| **Per badly damaged photo** | **45–90 min** |

**30 photos → 25–45 hours**, plus 4–8 h one-off setup and 20–40 min per person for identity LoRAs.

Anyone quoting "5 minutes a photo" is describing the easy 90% that Comet Enhancer already handles. **This track is where the human time goes, and no amount of software work in Comet Enhancer reduces it.** That is the strongest argument for keeping the two tracks separate.

---

## Sources

[arXiv:2603.05010 — CVPR 2026 GIR study](https://arxiv.org/abs/2603.05010) · [arXiv:2206.11253 — CodeFormer](https://arxiv.org/abs/2206.11253) · [NTIRE 2026 Face Restoration](https://arxiv.org/html/2604.10532v1) · [IConFace](https://arxiv.org/html/2605.02814v1) · [XPixelGroup/HYPIR](https://github.com/XPixelGroup/HYPIR) · [HYPIR-ComfyUI](https://github.com/EricRollei/HYPIR-ComfyUI) · [Acly/krita-ai-diffusion](https://github.com/Acly/krita-ai-diffusion) · [Acly/comfyui-inpaint-nodes](https://github.com/Acly/comfyui-inpaint-nodes) · [lquesada/ComfyUI-Inpaint-CropAndStitch](https://github.com/lquesada/ComfyUI-Inpaint-CropAndStitch) · [scraed/LanPaint](https://github.com/scraed/LanPaint) · [ComfyUI Flux.2 Klein docs](https://docs.comfy.org/tutorials/flux/flux-2-klein) · [ComfyUI #9481](https://github.com/Comfy-Org/ComfyUI/issues/9481) · [IOPaint (archived)](https://github.com/Sanster/IOPaint)

_Last updated: 2026-08-02_
