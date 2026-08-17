# CHARTER — Comet Enhancer "PhotoLab" increment

**Date:** 1 August 2026 · **Mode:** Plan-only (explicit "yes, build it" required before any code) · **Owner:** Nic Keating (sole user and developer)
**Target codebase:** `<repo>` @ v0.11.0 · **Greenfield?** No — incremental milestones against an existing app.

---

## 0.1 Capture

**One sentence.** Add photo-restoration capability to Comet Enhancer's existing Images mode using **only models that run on the ONNX/vs-mlrt engine already installed**, with a correct pipeline contract and provenance discipline, without introducing a second runtime.

**For whom, solving what.** Nic, restoring a family photo and home-movie archive. The specific capability gap the existing app does not cover is **colourisation** of monochrome family photos and **degradation removal** (compression/noise artefacts on scanned or web-sourced stills) that the current DAT upscalers do not address.

**Success criteria.**
1. A real family photo is colourised end-to-end in the installed app and Nic says the result is usable. **Gated by `colour-verdict-passed` (BUILD-PLAN M5.5) — a blinded forced-choice judgement of the COLOURISATION, not of the upscaler — plus `installed-end-to-end-artefacts` (M11) for the "in the installed app" half. Named here so the criterion and the gate cannot drift apart: before this amendment, no check in the suite could go red because the colour was ugly.**
2. Zero increase in installed footprint beyond ONNX weight files (no PyTorch, no second Python).
3. Every output carries a provenance record sufficient to reconstruct exactly what was done to it.
4. Every model shipped is licence-clean for a future public release.

**Constraints.**
- **Runtime:** VapourSynth R76 portable + vs-mlrt, backend ORT-DirectML. Embedded Python has **no pip, no numpy**. Models are ONNX loaded through `vsmlrt.inference()`.
- **`vsort` contract (hard):** exactly 1 graph input, 1 graph output, 4-D IO, batch 1, output channels 1 or 3 unless `flexible_output` is used, output H/W an integer multiple of input H/W.
- **Hardware:** RTX 4080 Laptop, **12 GB VRAM** (12282 MiB), 31.7 GB system RAM, Windows.
- **Licence ceiling:** Nic has chosen to keep the open-source option alive. **Tier-1 licences only** — CC-BY-4.0, BSD-3, Apache-2.0, MIT. No CC-BY-NC-SA, no S-Lab, no NVIDIA research licence, no RAIL++, no proprietary.
- **Time:** this is craft work, funded from hobby time. The family archive is being finished in parallel with bought tools and does **not** wait on this.

**Existing assets.** `core/enhance_core.py` (~97 KB: `render_image()`, `VPY_IMAGE_TEMPLATE`, `_image_mp_guard`, `_image_tile_kw`, EXIF handling, target-resolution resize), `core/ai_deps.py` (fetch-on-first-use model installer with `.part`→`os.replace`), `app.py` (`_work_batch` sequential batch queue), `ui/` (Video|Images toggle, before/after with 1:1 detail crop), `update.ps1` build driver.

---

## 0.2 Inversion — three things that would guarantee failure

| # | Failure mode | Why it is live | Mitigation | Owner |
|---|---|---|---|---|
| **F1** | **The validation gate is deferred a fifth time**, the increment ships unvalidated, and its own first-run bugs are found instead of the pre-existing ones. | This has happened four times (v0.7.1, v0.8.0, v0.10.0, v0.11.0). Each deferral was paid for in latent bugs found by building rather than testing — AI+H.264+NVENC dead since v0.3.0, `cancel_all` never killing a child process. | **Milestone 0 is a hard block.** No milestone may start until the gate check exits 0. Encoded as a `checks.json` entry that reads an on-disk verdict file, not a claim. | Nic |
| **F2** | **A licence-encumbered model ships**, foreclosing the public-release option Nic just chose to keep. | `2xLiveActionV1_SPAN` (CC-BY-NC-SA) is **already in the shipping set**. NC applies to *use*, not just distribution, so runtime download does not cure it. | A `checks.json` grep gate that fails the build if any non-Tier-1 model identifier appears in the source tree. Plus a documented removal milestone for the existing SPAN model. | Plan |
| **F3** | **Silent quality degradation via naive chaining** — two generative passes over the same pixels, or colour decided twice by two models. The output scores *higher* on every no-reference metric while being further from the truth. | The source brief presents four independent "jobs" with no ordering contract. TOPIQ/MUSIQ/NIQE all reward hallucinated detail. | The pipeline contract (§ below) is specified before any model is added, and its rules are enforced as checks, not as prose. | Plan |

**Primary metric.** Nic's blinded paired preference on 10 real family photos: restored vs original, forced choice, randomised left/right. Target: ≥7/10 prefer restored.

**Guardrail metric 1 — no structural invention.** Re-degradation check: downsample the output back to the source dimensions and compute DISTS against the original scan. The original *is* ground truth for this comparison. A threshold breach fails the image; it does not trigger "improvement".

**Guardrail metric 2 — no footprint creep.** Installed size delta **≤ 1.1 GiB = 1,181,116,006 bytes exactly** (binary gibibytes, 2³⁰ — the same unit PowerShell's native `1GB` literal uses), ONNX weights only. **The unit is stated because the arithmetic flips on it:** DDColor (980,103,562 B) + Real-ESRGAN (69,539,503 B) + SCUNet (~70 MB) + SwinIR-M (~46 MB) is ~1,165,600,000 B, which **breaches** at 1.166 decimal GB (10⁹) and **passes** at 1.086 GiB. A guardrail whose verdict turns on an unstated convention is not a guardrail. Enforced by `footprint-delta-under-limit -MaxDeltaBytes 1181116006`.

*Honest note on the number itself:* it has no derivation and sits 5 % above the known cost of the models already chosen, on a machine with ~522 GB free — so it protects no scarce resource. What it is actually enforcing is the clause below. A future charter revision should replace the byte budget with the constraint that matters and cannot be renegotiated by rounding: **no second runtime — no `torch`, no second Python interpreter under `bin/`, no new native runtime DLL; model weights are ONNX only and itemised in `LICENCES.md`.** A PyTorch sidecar is ~6.3 GB installed and is explicitly out of scope.

---

## 0.3 Right altitude

Scope was set by Nic on 1 Aug 2026 as **"in-architecture tier only"**. Explicitly IN:

- **DDColor colourisation** (Apache-2.0 code, Apache-2.0 weights re-hosted by the paper author). Requires `flexible_inference` because the graph emits **2 channels (a,b)**, not 1 or 3, and requires an sRGB↔CIELab implementation on the VapourSynth side.
- **Degradation removal at 1x.** 🔴 **CORRECTED 2026-08-02 — the original wording of this bullet was FALSE.** It read: *"SwinIR / SCUNet degradation removal — already native in `vsmlrt.py` (`SwinIRModel`, `SCUNetModel` enums). Zero new plumbing."* The **enum** is native; the **weights are not installed**. A directory listing of `%APPDATA%\CometEnhancer\bin\vs\vapoursynth64\plugins\models\` returns `cugan, custom, dpir, liveaction, photo, RealESRGANv2, rife, waifu2x` — no `swinir/`, no `scunet/`. New fetch steps in `ai_deps.py` are required either way, so "zero new plumbing" was never true. **Because the fetch has to be built regardless, the model choice was reopened and changed** — see `docs/photolab-plan-2026-08-02/PLAN-REVISION-2026-08-02.md` §2.1. The selected set is now the **RealPLKSR trio** (`1xDeJPG_realplksr_otf`, `1xDeNoise_realplksr_otf`, `1xDeH264_realplksr`), CC-BY-4.0, with **official single-file ONNX exports** and graphs verified to contain no DeformConv and no GridSample. SCUNet is dropped (73.1 MB external-data sidecar the fetch idiom cannot express; 56x `Einsum` of unverified DirectML support); SwinIR is retained as a documented Tier-2 option, not built.
- ~~**Real-ESRGAN x4plus**~~ — 🔴 **CUT 2026-08-02.** Licence is clean (BSD-3) but there is **no official ONNX export**, so it costs a conversion plus validation, and it is superseded in quality by the two DAT-2 photo models the app already ships (`4xRealWebPhoto_v4_dat2`, `4xNomos2_hq_dat2`, both CC-BY-4.0 with official ONNX). Adding a weaker model that costs more to add is not an increment. Milestone M4 is deleted.
- **2x live-action replacement (NEW).** Removing `2xLiveActionV1_SPAN` (CC-BY-NC-SA) leaves a capability hole. Replacement: `2xPublic_realplksr_dysample_layernorm_real` (Apache-2.0, official ONNX, 29,792,727 B, verified `[1,3,256,256]` → `[1,3,512,512]` at opset 17). ⚠️ It contains one 4-D `GridSample` (DySample) — inside DirectML's supported set but **unverified on this card**, so M1 depends on `probe-dysample-gridsample-dml`. Fallback `2xNomosUni_span_multijpg_ldl` (CC-BY-4.0, needs conversion, pure conv + PixelShuffle so trivially DML-safe). **Expect a quality regression** — this is a licence-driven downgrade, not parity.
- **The pipeline contract and provenance layer** — ordering rules, immutable preservation master, sidecar JSON, C2PA + IPTC `digitalSourceType`, and the metric harness.

Explicitly OUT, with reasons recorded so they are not re-litigated:

| Excluded | Reason |
|---|---|
| **LaMa / IOPaint inpainting** | Graph has **2 inputs** (image + mask) → `vsort` rejects it. Fixable by offline re-export to a single 4-channel input, but then: fixed 512×512 (vs IOPaint's arbitrary resolution, pad-to-/8), which destroys the global receptive field that is LaMa's entire reason for existing; a documented DirectML `MatMul` "parameter is incorrect" failure; and **no mask source** — automatic scratch/crease masking is an open research problem with one stale 2020 model (BOPBTL) and no published false-positive rate. LaMa's value *is* the brush. Use Krita AI Diffusion for the ~20–40 badly damaged photos, versus building a mask canvas. 🔴 **UPDATED 2026-08-02:** **IOPaint was archived on 13 Aug 2025 and is read-only — do not build on it.** LaMa and MAT live on via `Acly/comfyui-inpaint-nodes`. The "~5 hours" estimate was also badly wrong: the measured budget is **45–90 minutes per badly damaged photo**, i.e. **25–45 hours for 30 photos**, dominated by mask painting rather than compute. Full workflow in `docs/photolab-plan-2026-08-02/COMFYUI-TRACK.md`. |
| **CodeFormer** | 2 inputs (image + `weight` scalar) and **3 outputs** → `vsort` rejects. **NTU S-Lab 1.0, non-commercial**; the authors name unlicensed commercial users in their own README. Fails the Tier-1 licence ceiling. |
| **GFPGAN** | Loads as-is (1-in/1-out, `[1,3,512,512]`) — the single easiest technical win in the whole brief — but its **own LICENSE file** discloses NVIDIA-licensed StyleGAN2 ("research or evaluation purposes only") and CC-BY-NC-SA DFDNet inside the tree, and the facial prior traces to FFHQ. Fails the Tier-1 ceiling. **Revisit only if a clean-provenance face restorer is audited.** |
| **DeOldify** | MIT code, but the **weights have no licence at all** (Dropbox-hosted), on an ImageNet-pretrained backbone. Repo **archived 19 Oct 2024**. DDColor supersedes it on capability *and* provenance. |
| **DiffBIR** | No ONNX at any level. Multi-graph (SwinIR + IRControlNet + SD2.1 UNet + VAE) driven by a 50-step Python sampler. Cannot be expressed as one `vsort` graph: DirectML has **no `Loop`, no `Scan`, no `RandomNormal`** kernels, and the text-conditioning tensor is 3-D against a 4-D-only, 1-input-only contract. Its Apache-2.0 tag is also arguably under-inclusive given SD2.1 (RAIL++) initialisation. |
| **SUPIR** | **Excluded on three independent grounds.** VRAM: measured **14.0 GB at 2× tiled on a 24 GB RTX 4090** — over Nic's 12 GB before you start, and upstream's own low-VRAM note says "12G for Diffusion, 16G for LLaVA". Architecture: SDXL + two CLIP encoders + **LLaVA-v1.5-13B**. Licence: proprietary weights, redistribution prohibited, and its definition of Commercial Use expressly names *"image analysis, enhancement, or modification for clients"* — under NSW law with NSW exclusive jurisdiction. |
| **A PyTorch/CUDA sidecar** | ~6.3 GB installed (torch cu128 alone is **4.20 GB unpacked**, 2.66 GB download). Breaches guardrail metric 2. The existing `setup-comfyui-experiment.ps1` already covers the "experiment outside the app first" pattern for anything that needs PyTorch. |

---

## 0.4 Greenfield vs existing

**Existing.** Codebase inventory is already established (CLAUDE.md v0.11.0, verified against source this session). The architect produces **incremental milestones against `enhance_core.py`, `ai_deps.py`, `app.py` and `ui/`** — not a rewrite. The stack is locked and no rung on the house menu applies; `STACK-DECISION.md` records the locked stack and the one genuinely open backend question (ORT-DML vs `Backend.TRT_RTX`).

---

## 0.5 Mode

**Plan-only.** Deliverables are `ARCHITECTURE.md`, `STACK-DECISION.md`, `UX-SPEC.md` (with the §6 tokens block), `BUILD-PLAN.md`, `SECURITY-AUDIT.md`, `analysis/redteam/RT-*.md` and `checks.json`. **No code until Nic says "yes, build it".**

---

## The pipeline contract (specified before any model is added)

The source brief's central defect is treating restoration as four independent jobs. It is one ordered pipeline with five non-negotiable rules.

```
0  INGEST      preservation master, lossless, SHA-256, never written to
1  GEOMETRY    deskew / crop            [records its transform]
2  DEGRADATION SwinIR / SCUNet, native resolution
3  TONAL       levels / local contrast on L
4  COLOURISE   DDColor, native resolution, chroma-only   [interpretive derivative]
5  UPSCALE     Real-ESRGAN x4plus / DAT, tiled
6  GRAIN/SHARPEN, resample to delivery size
7  PROVENANCE  sidecar JSON + C2PA + IPTC
```

**R1 — Masks and coordinates are first-class, immutable and native.** Any stage that changes geometry or scale declares its transform; downstream masks are re-projected through it, never re-detected on a modified image.

**R2 — All deterministic repair precedes all generative synthesis, and no two generative stages run in series over the same pixels.** When a face branch is eventually added it is *one stage with two branches and a masked composite*, not a second serial pass.

**R3 — Colourisation is chroma-only and resolution-invariant.** DDColor preserves the full-resolution `L` verbatim and interpolates `ab` from its fixed 256/512 internal size. Running it after a 4× upscale buys **zero** additional chroma detail at 16× the memory. It also cannot fix luma defects, so degradation removal must precede it. It has **no hint, reference or palette control** (stated in its own limitations), so historically-determined colours — uniforms, flags, insignia, known garments — must be overridden manually. Pre-1930 orthochromatic film is a known systematic bias (red renders near-black) that no colouriser models.

**R4 — Every stage declares an in-distribution envelope and refuses input outside it.** Refuse; do not silently degrade.

**R5 — Exactly one model decides each perceptual attribute, and every decision is logged.** The preservation master is never written to. The sidecar records ordered stages, model hashes, every parameter, and the synthetic-pixel fraction. Colourisation ships as a clearly separate interpretive artefact alongside the mono restoration, not as the primary.

**Metrics discipline.** No-reference IQA (TOPIQ, MUSIQ, CLIP-IQA) **cannot detect hallucination — it rewards it**, because every NR metric is trained on human opinions of photographs and pays for sharpness and texture density. NR-IQA is a per-stage regression guard only. It is never an optimisation target and never an accept/reject gate.
