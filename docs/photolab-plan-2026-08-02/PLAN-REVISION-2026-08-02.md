# PLAN REVISION — Comet Enhancer "PhotoLab", v0.11.1 → v0.12.0

**Date:** 2 August 2026 · **Supersedes:** the model-selection half of `docs/photolab-plan-2026-08-01/`
**Status:** Plan revised, mechanical half executed. **No feature code written yet.**
**Binding on:** `CHARTER.md`, `ARCHITECTURE.md`, `STACK-DECISION.md`, `BUILD-PLAN.md`, `checks.json` in the 1 Aug folder.

---

## BLUF

The 1 August plan chose its models under a constraint that turned out to be false. It picked SwinIR and SCUNet because they were "already native in `vsmlrt.py` — zero new plumbing". The *enum* is native; **the weights were never installed**, so a fetch has to be built either way. Once the fetch is being built regardless, the model choice reopens — and the better answer is not SwinIR/SCUNet.

Four changes, each of which makes the increment **smaller, cheaper and less risky** than the 1 August version:

| | 1 Aug plan | This revision | Effect |
|---|---|---|---|
| Degradation removal | SwinIR + SCUNet, no official ONNX, SCUNet needs a 73 MB external-data sidecar | **RealPLKSR trio** (DeJPG / DeNoise / DeH264), official ONNX, verified clean graphs | −1 new fetch mechanism, −56 `Einsum` ops of unverified DML support |
| Upscale | Add Real-ESRGAN x4plus | **Cut** — no official ONNX, superseded by the DAT-2 models already shipping | −1 milestone, −4 h, −67 MB |
| Colourisation | `ddcolor_modelscope`, 912 MB, self-exported | **DDColor-Tiny**, published ONNX, 135 MB, SHA-256 pinned | −777 MB, −the entire footprint fight, −M5's export tail |
| Footprint | ~1,166,000,000 B — breaches at decimal GB, passes at GiB | **~255 MB** | The guardrail, the unit argument and the breach all become moot |

**Effort: ~75 h median → ~48 h median.** Milestone count 12 + M5.5 → 11 + M5.5.

Everything below is sourced. Where a claim is inferred rather than read from a primary source, it says so.

---

## 1 · Decisions of record (Nic, 2 August 2026)

1. **Tier-1 licence ceiling HOLDS** — CC-BY-4.0, BSD-3, Apache-2.0, MIT, for code *and* weights. The open-source option stays alive.
2. **Runtime ceiling HOLDS, with an explicit sibling track.** Comet Enhancer stays ONNX/vs-mlrt only — no torch, no second Python, no new native runtime. Heavy human-in-the-loop work runs **outside the app** in ComfyUI/Krita (see `COMFYUI-TRACK.md`). This is the same exclusion logic that already killed LaMa, now applied consistently and written down.
3. **Colourisation stays in**, on DDColor-Tiny.
4. **OD-1 is closed by preference, not by evidence** — see §6. Recorded honestly because the plan should not pretend otherwise.

---

## 2 · Model selection — the revised set

All licences below were read from primary sources (raw `LICENSE` files, `openmodeldb.info/api/v1/models.json`, `huggingface.co/api/models/*`, GitHub release bodies). Graph shapes marked **loaded** were verified by downloading the ONNX and reading its IO.

### 2.1 Stage 2 — degradation removal (1×), the substantive change

| Model | Licence (code / weights) | ONNX | Size | IO | Verdict |
|---|---|---|---|---|---|
| **`1xDeJPG_realplksr_otf`** | RealPLKSR MIT / **CC-BY-4.0** | ✅ official `_fp32_fullyoptimized.onnx` | **29,620,809 B** | **loaded:** 1 in `[1,3,256,256]` → 1 out `[1,3,256,256]`, opset 17, no DeformConv, no GridSample | **PRIMARY** |
| **`1xDeNoise_realplksr_otf`** | MIT / **CC-BY-4.0** | ✅ official `_fp32.onnx` | ~29.9 MB | same family (inferred) | **PRIMARY** |
| **`1xDeH264_realplksr`** | MIT / **CC-BY-4.0** | ✅ official `_fp32.onnx` | ~29.9 MB | same family (inferred) | optional — video path |
| SwinIR colorCAR / colorDN | Apache-2.0 / Apache-2.0 (inferred) | ⚠️ no official; only inside vs-mlrt's 813 MB `models.v15.16.7z` | 54,860,607 B | **loaded:** 1 in `[1,3,128,128]` → 1 out, opset 17 | **TIER 2** — only if the gate says JPEG artefacts survive |
| SCUNet | Apache-2.0 / Apache-2.0 (inferred) | ⚠️ no official | 3.80 MB graph **+ 73.1 MB external `.onnx.data`** | **loaded:** 1 in → 1 out, opset 18, H/W ÷ 8 | **DROPPED** — see below |

**Why SCUNet is dropped, and it is not a quality judgement.** Two mechanical problems:

- **The external-data sidecar.** The graph is 3.8 MB and the weights live in a separate `.onnx.data` file that must sit beside it. `ai_deps.py`'s entire fetch idiom — `_resolve_asset` → `.part` → `os.replace`, one URL to one file — assumes a single self-contained artefact. A sidecar is a second fetch, a second integrity check, and a new failure mode where the graph loads and the weights silently do not.
- **56 × `Einsum`.** DirectML's support for `Einsum` at opset 18 is **UNVERIFIED**. This project has already been burned once by assuming an op was fine (fp16 on the DAT models returns a solid white image with every other check passing). Adopting a model whose dominant op is unverified on the target EP, when a verified alternative exists, is a bad trade.

**Why the RealPLKSR trio wins.** Official ONNX exports published by the model author, three separate 1× specialists rather than one generalist, ~30 MB each, graphs verified to contain nothing DirectML cannot run, and they fit the existing single-file fetch idiom unchanged. The 1 August plan could not have chosen these because it believed no fetch was needed at all.

> **Confidence: High** on licences, sizes and the two loaded graphs. **Medium** on the claim that the trio is *qualitatively* better than SCUNet at blind scan noise — SCUNet is the stronger blind denoiser in the literature. The argument here is that the plumbing risk is real and measured while the quality gap is speculative, and that SwinIR/SCUNet remain available as Tier 2 if the gate proves the need. **This is the one substantive judgement call in the revision and it should be re-examined if M0 says cleaning is the weak link.**

### 2.2 Stage 5 — upscale

**Keep what already ships.** `4xRealWebPhoto_v4_dat2` (48,760,847 B) and `4xNomos2_hq_dat2` (52,855,546 B), both CC-BY-4.0, both official ONNX, both verified 1-in/1-out dynamic-shape at opset 17.

**Cut Real-ESRGAN x4plus (old M4).** It is BSD-3 and licence-clean, but it has **no official ONNX export** (conversion + validation cost on you), and it is superseded in quality by the DAT-2 models the app already ships. Adding a worse model that costs more to add is not an increment.

⚠️ **Carried risk, unchanged from 1 Aug:** both DAT-2 graphs are dynamic-shape with very heavy shape machinery — `Range` ×648, `Where` ×684, `ConstantOfShape` ×846. On DirectML these will likely fall back to CPU. That is already the shipping behaviour so it is not a regression, but it should be benchmarked rather than assumed.

### 2.3 The `2xLiveActionV1_SPAN` removal — now has a named replacement

`2x-LiveActionV1-SPAN` is confirmed **CC-BY-NC-SA-4.0** (openmodeldb API, author jcj83429). Non-commercial binds *use*, so runtime download does not cure it. It must come out.

| Replacement | Licence | ONNX | Size | IO | Note |
|---|---|---|---|---|---|
| **`2xPublic_realplksr_dysample_layernorm_real`** | **Apache-2.0** (release body; PLKSR MIT + Dysample MIT + traiNNer-redux Apache-2.0) | ✅ official `_fp32_op17.onnx` | 29,792,727 B | **loaded:** `[1,3,256,256]` → `[1,3,512,512]`, opset 17 | **PICK.** ⚠️ contains 1 × `GridSample` (DySample) — 4-D, `bilinear`/`border`/`align_corners=0`, so inside DML's supported set, but **must be smoke-tested** → new probe `probe-dysample-gridsample-dml` |
| `..._nn` sibling | Apache-2.0 | ✅ | ~30 MB | — | No denoising, texture-preserving — likely the better *video* choice; evaluate both at M1 |
| `2xNomosUni_span_multijpg_ldl` | CC-BY-4.0 | ❌ pth/safetensors only | 8.5 MB | — | **Fallback.** Same SPAN architecture as the model being removed, so a literal drop-in once converted; pure conv + PixelShuffle = trivially DML-safe |

⚠️ **Do not ship upstream `hongyuanyu/SPAN` checkpoints** — that repo has **no LICENSE file**, and OpenModelDB's "Apache-2.0" tag on the pretrained checkpoints is **UNVERIFIED** against the repo. Use Hofmann's CC-BY-4.0/Apache-2.0 weights only.

⚠️ **Expect a quality regression.** The replacement was trained on 4,297 tiles; the NC model it replaces is stronger. This is a licence-driven downgrade and the plan should say so rather than imply parity.

### 2.4 Stage 4 — colourisation

**`edgetools/ddcolor` → `ddcolor-tiny-fp16.onnx`**, Apache-2.0, **135,444,402 B**, fp16 weights / fp32 IO, opset 17, exported from `piddnad/ddcolor_paper_tiny` at a **pinned commit with SHA-256 verification**.

- **IO:** input `(1,3,512,512)` fp32, grayscale rebuilt from L, no ImageNet normalisation → output **`(1,2,512,512)`** = a,b only. Scale 1×. **`flexible_output` is mandatory** — confirmed, as the 1 Aug plan assumed.
- **Fixed 512×512** — a whole-image resize, not a tile. Chroma is low-resolution by design and recombines with the full-resolution L. This *confirms* charter rule R3 (colourisation is chroma-only and resolution-invariant); running it after upscale buys zero chroma detail at 16× the memory.
- **Quality cost of Tiny vs Large, from the paper's own Table 1** (arXiv 2212.11613): DDColor-T 55.0 M params, ImageNet FID **4.38**; DDColor-L 227.9 M, FID **3.92**. **11% FID for 4.1× the weights.**
- **Correction to the 1 Aug numbers:** the large variants are **911,950,059 B**, not "980 MB". `ddcolor_modelscope`, `ddcolor_paper` and `ddcolor_artistic` are byte-identical in size and all are DDColor-L. No quantitative comparison between `paper` and `modelscope` has ever been published; the author's own MODEL_ZOO says `paper` is "only if you want to reproduce some of the images in the paper".

**Why this is a large de-risk, not just a smaller file.** `STACK-DECISION.md` Decision 2 rejected offline ONNX graph surgery on the grounds that it "ships a **derived** artefact whose SHA-256 matches nothing published — which directly undermines the provenance layer whose value is recording *published* model hashes". A published, hash-pinned export by a third party resolves exactly that objection. M5's export tail disappears.

**The Lab work still stands.** DDColor emits `ab` only, so the full-resolution `L` must come from the original via the `std.Expr` chain. The M0 `lab-groundtruth-selftest` already passed. Two items from it are binding:
- 🔴 **The NaN defect is CONFIRMED and must be fixed.** `x 1e-8 max 0.008856 > x 0.3333333 pow …` guards the *comparison* operand while the cube root is taken of **bare x**; `pow(x<0, 1/3)` is NaN and `std.Expr`'s `?` is a SIMD select that evaluates both arms. The guarded value must feed the `pow`.
- **Free 40× accuracy win:** derive `Xn`/`Zn` from the matrix rows rather than quoting `Zn = 1.088754` (the matrix's own row sums give 1.088830). That single constant is essentially the entire error budget.

### 2.5 Dust / scratch / crease — formally closed, with a number

The 1 August plan said this was "an open research problem with one stale 2020 model and no published false-positive rate". That is still true, and there is now **published evidence of how bad it is**.

- **ARTeFACT** (WACV 2025, arXiv 2412.04580) — 418 images, 11,000+ annotations, 15 damage classes. Best binary damage-segmentation **mIoU 0.65 (SegFormer)**; **multiclass F1 < 0.30**. The authors' own conclusion is that models *"fail to robustly predict where the damage is even after supervised training."* Dataset licence **AFL-3.0** — not Tier-1, and no checkpoints released.
- **`artefact-eomt-dinov3`** (HF, May 2026) is a real 17-class damage segmenter with Dust/Scratch/Fold/Cracks labels — and fails three ways: model-card licence is **absent**, the DINOv3 backbone is **gated under a non-Tier-1 licence**, and it emits **two outputs** (`masks_queries_logits` + `class_queries_logits`) so `vsort` rejects it outright.
- **BOPBTL** remains the only detector with downloadable weights. Its detector *is* plumbing-compatible (`[1,1,H,W] → [1,1,H,W]`, 37.6 M params). But: news log ends 2022-03-31; training data never released, so it cannot be retrained or audited; **its README contradicts itself on licence** — line 257 says MIT including the pretrained model, line 253 says the project is "for academic research use only". And decisively, **BOPBTL's inpainting stage takes image + mask = two inputs**, so even a perfect mask has nothing inside Comet Enhancer to feed.
- **DART** (arXiv 2607.21219, July 2026) — no code, no weights, multi-input. **HaineiFRDM** — diffusion, needs `Loop`/`Scan`, dead on DirectML.

**Decision: automatic damage masking is permanently out of scope for Comet Enhancer.** Not deferred — closed, with the reasons recorded so this is not re-litigated in six months. Damaged photos go to the ComfyUI track, masked by hand.

---

## 3 · Revised milestone set

Changes from `BUILD-PLAN.md` §1 only; everything not listed is unchanged.

| id | 1 Aug | Revision |
|---|---|---|
| **M0** | 8 mechanical probes + human gate | **+1 probe** `probe-dysample-gridsample-dml`. **−1 probe** `probe-vsmlrt-models-present` (resolved RED, consumed). **−4 DDColor probes collapse to 1** — the published export removes the variant question, the flexible-inference question stays. **M0-A cohort must be redefined** — see §6. |
| **M1** | SPAN removal + grep gate | **Now removal *and* replacement.** Add `2xPublic_realplksr_dysample_layernorm_real`; evaluate `_nn` sibling for video. Gains `licence-tier1-replacement-present`, `probe-dysample-gridsample-dml` as a dependency. |
| **M2** | 2 defects + 3 WCAG failures | **`IMG_MP_GUARD` already fixed in v0.11.1.** `js-no-img-mp-guard-identifier` and `batch-list-renders-no-throw` should pass on arrival — keep both as regression gates. Remaining: the `--ok` undefined token and the three measured contrast failures. **~1 h, down from ~3 h.** |
| **M3** | SwinIR/SCUNet `{DEGRADE}` stage | **RealPLKSR trio.** Same stage, same `_image_degrade_stage()`, different model table. Fetch is single-file (no external-data handling). `degrade-model-set-is-1x-only` unchanged. **SwinIR retained as a documented Tier-2 option, not built.** |
| **M4** | Real-ESRGAN x4plus | **CUT.** |
| **M5** | DDColor `std.Expr` Lab chain | **Unchanged in shape, much smaller in risk.** Model is the pinned 135 MB Tiny export. `colour-cbrt-operand-is-clamped` and `colour-no-nan-planes` are the two that matter. Add `model-sha256-matches-published-pin`. |
| **M5.5** | Colour verdict | Unchanged. Hard dependency of M6. |
| **M6** | Option 3 orchestrator | Unchanged. **OD-2 is closed** — BestSource opened a 16-bit TIFF as RGB48, so the restoration master survives. C-1 still binds: `_image_out_args` must set the master's depth **explicitly**, not inherit it from an 8-bit source. |
| **M7–M11** | Provenance, UI, metrics, docs, install | Unchanged, minus the colour-variant rows. |

**Effort:** ~48 h median (was 75). The reduction is real, not optimism — it is one milestone deleted, one export eliminated, one fetch mechanism avoided and four probes collapsed.

---

## 4 · New and changed checks

```json
{"id":"probe-dysample-gridsample-dml",
 "claim":"The DySample GridSample op executes on the DirectML EP and does not fall back or error",
 "cmd":"py -3.12 tools/m0/probe_dysample_dml.py","expect_exit":0,"tags":["behaviour"],"milestone":"M0"}

{"id":"model-sha256-matches-published-pin",
 "claim":"Every fetched ONNX matches the SHA-256 recorded in LICENCES.md",
 "cmd":"py -3.12 tools/checks/verify_model_hashes.py","expect_exit":0,"tags":["security"],"milestone":"M5"}

{"id":"no-external-data-sidecars",
 "claim":"No model in the fetch table requires a companion .onnx.data file",
 "cmd":"grep -rn 'onnx.data' core/ai_deps.py","expect_exit":1,"tags":["architecture"],"milestone":"M3"}

{"id":"licence-tier1-replacement-present",
 "claim":"A Tier-1 2x live-action model is present in the model table after SPAN removal",
 "cmd":"py -3.12 tools/checks/licence_gate.py --require-2x-tier1","expect_exit":0,"tags":["licence"],"milestone":"M1"}
```

**Retired:** `probe-vsmlrt-models-present` (answered RED, consumed by this revision), `probe-ddcolor-variants` (answered by the published Tiny export), `resrgan-*` ×4 (milestone cut).

---

## 5 · Metrics discipline — now externally validated

`CHARTER.md` asserts that no-reference IQA "cannot detect hallucination — it rewards it". That was reasoning; there is now a measurement.

**"How far have we gone in Generative Image Restoration?"** (arXiv 2603.05010, CVPR 2026) human-scored 20 restoration models. Spearman correlation of NR-IQA metrics against human judgement: **NIQE 0.164 · PI 0.206 · MANIQA 0.361 · MUSIQ 0.376.** The charter's rule stands and now has a citation. NR-IQA remains a per-stage regression guard only — never an optimisation target, never an accept/reject gate.

The same study's dataset is **17% old colour photo, 14% old B/W photo, 17% old film** — as close to Nic's use case as published work gets. Its findings drive `COMFYUI-TRACK.md`.

---

## 6 · Open items, stated plainly

**6.1 — OD-1 was closed by preference, not by evidence.** A full scan of both fixed disks on the dev machine (C: 952 GB, D: 954 GB, no removable media attached) found **no family photo archive**. The largest image collections on the machine are 1,550 trust-deed adjudication crops, 514 handwriting crops and a TV season. 77 folders match photo-archive naming patterns and every one is a project `_archive` directory or `node_modules`. `…\Claude\Projects\Family` contains zero image files.

Nic's instruction on 2 August was to build the capability regardless. That is a legitimate call for craft work. It is recorded here because the charter's stated purpose is "restoring a family photo archive", and a future reader should know that the archive was not on the machine when the plan was written. **Confidence: High** that it is not on C: or D:; it may be undigitised, on unattached external media, or in cloud photo storage.

**6.2 — The gate cohort no longer has a source, and this is a real problem.**

> **✅ RESOLVED 2026-08-15. Nic chose option 2: substitute a cohort of ten real photographs.** The
> substitution must be recorded as a stated limitation in the verdict file. The gate therefore
> measures the pipeline, not the archive — which is the honest description of what it can prove.
> The blocker is cleared; **the run itself is still owed.** See `BACKLOG.md` § G-1.

`M0-A` is specified as a blinded forced-choice judgement of **ten real family photos**. Those photos are not available. The gate cannot run as written. Options, in preference order:

1. **Attach the archive media and run the gate as specified.** Cheapest and correct.
2. **Substitute a cohort of ten real photographs of the same class** — scanned, degraded, mixed mono and colour — from any source, and record the substitution as a limitation in the verdict file. The gate then measures the pipeline, not the archive.
3. **Redefine the gate around the trust-deed scans already on disk.** They are real scans with real degradation and there are 1,550 of them. They are documents, not photographs, so they exercise the cleaner honestly and the colouriser not at all.

**This must be settled before M0, because M0 hard-blocks everything.** It is the one thing in this plan that no amount of agent time can resolve.

**6.3 — The 1 Aug line-number index still expires 26 September 2026.** If M3 has not started by then, re-derive `BUILD-PLAN.md` §2 from source rather than trusting the anchors.

**6.4 — Two DirectML op questions remain UNVERIFIED and are now probes, not assumptions:** `Einsum` (SCUNet — moot if SCUNet stays dropped) and 4-D `GridSample` (DySample, in the chosen SPAN replacement — `probe-dysample-gridsample-dml`, and M1 depends on it).

---

## 7 · Sources

Model licences and sizes: [openmodeldb.info API](https://openmodeldb.info/api/v1/models.json) · [Phhofm/models](https://github.com/Phhofm/models) · [cszn/SCUNet](https://github.com/cszn/SCUNet) · [JingyunLiang/SwinIR](https://github.com/JingyunLiang/SwinIR) · [zhengchen1999/DAT](https://github.com/zhengchen1999/DAT) · [hongyuanyu/SPAN](https://github.com/hongyuanyu/SPAN) · [xinntao/Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) · [AmusementClub/vs-mlrt](https://github.com/AmusementClub/vs-mlrt)
Colourisation: [piddnad/DDColor](https://github.com/piddnad/DDColor) · [piddnad/DDColor-models](https://huggingface.co/piddnad/DDColor-models) · [edgetools/ddcolor](https://huggingface.co/edgetools/ddcolor) · [arXiv:2212.11613](https://arxiv.org/abs/2212.11613)
Damage detection: [arXiv:2412.04580 (ARTeFACT)](https://arxiv.org/abs/2412.04580) · [danielaivanova/artefact-eomt-dinov3](https://huggingface.co/danielaivanova/artefact-eomt-dinov3) · [microsoft/Bringing-Old-Photos-Back-to-Life](https://github.com/microsoft/Bringing-Old-Photos-Back-to-Life) · [arXiv:2607.21219 (DART)](https://arxiv.org/abs/2607.21219)
Metrics: [arXiv:2603.05010 (CVPR 2026)](https://arxiv.org/abs/2603.05010)

_Last updated: 2026-08-02_
