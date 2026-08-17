# Approach — Image upscaling & restoration in Comet Enhancer

_Compiled 2026-07-15. Research verified against primary sources (LICENSE files, GitHub/PyPI/HF APIs, ONNX Runtime's own kernel tables, and direct ONNX graph inspection). Code claims verified by reading `core/enhance_core.py` @ v0.9.0._

**Status of this doc: design only. Nothing here is built. Confidence: High on architecture and licences; Medium on performance; unverified on-machine (same class of risk as the v0.8.0 restoration layer).**

---

> ## 🕒 STALENESS NOTICE — added by the independent review, 2026-07-18
>
> **This doc is now HISTORICAL RATIONALE, not current state.** It was written 15 July *before* the build; **Images mode shipped in v0.10.0 on 17–18 July**, and the build disproved several claims below. It is kept because the reasoning (why vs-mlrt not PyTorch; why no ORT sidecar; the licence analysis; the red-team on sequencing) is still sound and still worth reading. Its *predictions* are not.
>
> **Superseded — do not act on these:**
>
> | § | Says | Actually |
> |---|---|---|
> | **§4.3** | The risk is **VRAM**: "~6.7 GB for the output tensor alone… on a 12 GB card that is marginal at best" | ❌ **Wrong resource.** Measured 18 Jul: a 236 MP render **succeeded** in 13.2 min starting with ~750 MB VRAM free; VRAM moved only +174–317 MB. **`IMAGE_TILE` bounds VRAM; SYSTEM RAM is what scales** (`vspipe` held 6.4 GB → `IMAGE_RAM_FACTOR = 2.3`). |
> | **§8** | "**fp16 on DAT/HAT** — 🟡 Low–Med — *unverified*" | ❌ **Measured FAIL, and worse than Low–Med.** fp16 returns a **solid white image, silently**. Now 🔴 and mitigated by `IMAGE_FP32_MODELS`. |
> | **§8** | "**VRAM on 600 dpi scans** — 🟠 Med" | ❌ Measured false — see §4.3 above. |
> | **§8** | "⚠️ **Nothing was executed on DirectX 12 hardware.** All DirectML claims are static analysis." | ❌ **No longer true.** The 17–18 Jul work ran real renders on the real RTX 4080 / DirectML stack. |
> | **§8** | "**BestSource reading stills** — inferred from its ffmpeg backing, **not tested**" | ❌ **Already contradicted by this doc's own §0 rows 2–3**, which record it tested ✅ on the host. An internal inconsistency at the time of writing. |
> | **§0** | "Still unverified: `inference()` on a 1-frame clip · `4xRealWebPhoto_v4_dat2` on ORT_DML · fp16 safety · the `YUV444P16 → y4m → PNG` round-trip · colour accuracy · VRAM headroom on a real scan" | ✅ **All now verified** — round-trip is **bit-exact (PSNR ∞)** once ffmpeg is told `709/limited`; fp16 fails; VRAM headroom is a non-issue. |
> | **§7 Phase 1** | "Images mode (**only after** the Spike *and* the video gate)" | ⚠️ **Shipped anyway. The video gate was never run** — still open since 13 June. |
> | **§7 Phase 2** | "Batch + faces (**behind a quality bar**)" | ⚠️ **Batch shipped in v0.10.0.** The quality bar was never set or cleared. Faces correctly not built. |
>
> **Still standing, and worth re-reading:** the BLUF (vs-mlrt over PyTorch — vindicated), §1's red team on validation-displacement (**it happened again**), §2's DirectML corrections (now in CLAUDE.md's Gotchas), the §5 licence analysis, and §4.1's self-correction — *"I called a 🔴 crash from reading zimg semantics. Running it took ninety seconds and showed the opposite."* That lesson repeated on fp16 and on the tile benchmark. **Run it, don't reason about it.**
>
> Current state lives in `../CLAUDE.md`; the plan lives in `../ROADMAP-next-round.md`.

---

## BLUF

**Build it as an Images mode inside Comet Enhancer, on the existing vs-mlrt ONNX + ORT-DirectML path. Do not add PyTorch.** The generic `inference()` call already in `_render_ai()` is the whole engine — a photo model is a different `network_path`, not a different stack. The research list you supplied is PyTorch/BasicSR-centric and would bolt ~2.5 GB of torch+CUDA beside the 1.8 GB VapourSynth stack to do a job the app can already do.

**But the sequencing is wrong, and one narrow slice of this is the exception.**

- **Reject:** full Images mode (batch, presets, face restore) now. It is a new capability layered on six versions of unvalidated code.
- **Accept:** a ~1-day **Image Spike** — single file in, single file out, no UI. Not because images are urgent, but because **one frame is the cheapest possible instrument for testing the neural core on your real content.** No audio, no interlacing, no temporal filters, no 30-minute render. Drop in a real photo, look at it, know.

The Spike does **not** close the video gate. It tests the neural core only — not interlacing, tape, temporal filters, audio, or the Tier-2 restoration pack that was built blind. Those still need a real home movie through the GUI. Do not let the Spike become an excuse to keep not doing that.

---

## 0. Host verification log — 2026-07-15 (Desktop Commander)

**This section is the difference between this doc and v0.8.0.** Everything below was executed on Nic's actual machine against the actual installed stack — not inferred from documentation.

| # | Assumption | Verdict | Evidence |
|---|---|---|---|
| 1 | GPU / VRAM budget | ✅ **RTX 4080 Laptop, 12282 MiB (12 GB)**, driver 610.74 | `nvidia-smi` |
| 2 | BestSource opens a **PNG** | ✅ 1 frame, 640×480, **RGB24** | `vspipe --info` on `probe.vpy` |
| 3 | BestSource opens a **JPEG** | ✅ 1 frame, 640×480, **YUV420P8** | same |
| 4 | Template's `matrix_in_s` throws on RGB | ❌ **FALSE — I was wrong.** Does not throw. | §4.1 |
| 5 | Output guard kills PNG | ✅ **CONFIRMED** — ffprobe reports **no `duration` key at all** | §4.2 |
| 6 | Output guard kills JPEG | ✅ **CONFIRMED, worse than predicted** — reports `0.040000`, still < 0.1 | §4.2 |
| 7 | Embedded Python can host an ORT sidecar | ⚠️ **Not free** — `pip.bat` is a stub; **no `pip` module, no `numpy`**; site-packages contains only `vapoursynth` | `python.exe -m pip` → *"No module named pip"* |
| 8 | ffmpeg is where the code expects | ⚠️ **It moved** — WinGet `Links\` shims are **gone**; now only under `Packages\...\ffmpeg-8.1.2-full_build\bin\`. **App still works** — `_candidates()` falls through to `shutil.which` (line 122). No action needed; recorded because the 20 June log invokes the dead path. | `Get-Command ffmpeg` |

**Two findings that change the plan:**

- **#7 kills the "just use an ORT sidecar" shortcut for Phase 1.** The embedded Python is a bare embeddable — bootstrapping `get-pip` + numpy + `onnxruntime-directml` is a ~250 MB install step, not a `pip install`. **This is the strongest argument for the vs-mlrt path**: it needs *zero* new dependencies because the runtime is already loaded and proven. It also correctly re-prices face restoration (§6) as a genuine sub-project.
- **#4 is a self-inflicted wound worth keeping visible.** I called a 🔴 crash from reading zimg semantics. Running it took ninety seconds and showed the opposite. The residual bug is real but *silent* — wrong colours, no error — which is the more dangerous kind.

**Still unverified (the build must test these, not assume them):**
`inference()` on a 1-frame clip · `4xRealWebPhoto_v4_dat2` loading on `ORT_DML` · fp16 safety on a DAT transformer · the `YUV444P16 → y4m → PNG` round-trip · **colour accuracy against a known reference** · VRAM headroom on a real 34 MP scan.

---

## 1. Red team — the premise

The request is "add image upscaling." The context is:

| Fact | Evidence |
|---|---|
| Source is v0.9.0; installer built 21 June | `dist/CometEnhancer-Setup-v0.9.0.exe` |
| Last code change 21 June | `core/enhance_core.py` mtime |
| Last render log entry **20 June** | `enhancer.log` tail |
| Every logged render is a **2 s, 320×240 synthetic `testsrc`** | `enhancer.log` — `Output 96 frames in 0.19 seconds` |
| Validation gate open since **13 June (v0.6.2)** — **32 days** | `ROADMAP-next-round.md`, `CLAUDE.md` |
| Tier-2 restoration (v0.8.0) **built blind**, plugin APIs unconfirmed | `CLAUDE.md` v0.8.0 row |
| The roadmap's own words | *"No more building until this happens — every unvalidated layer compounds risk."* |

**The pattern is legible.** Six versions shipped in ten days (v0.4→v0.9), then twenty-four days of nothing — because the next item on the list is not a build, it is a forty-minute eyeball test. Image upscaling is a fresh, well-scoped, research-rich greenfield build. It is *exactly* the shape of thing that displaces the boring test. That is not a character flaw; it is the gradient. Building is legible progress and validation is not, right up until the moment you discover which of the last six layers doesn't work.

**The build-vs-buy checkpoint in `ROADMAP-next-round.md` applies with more force here, not less.** For scanned family photos the commercial gap is wider than it is for video — Photoshop's Neural Filters, Topaz Photo AI, and every phone gallery app already do one-click photo upscale + face restore. The honest case for building it is craft, control, batch cost, and that it costs you almost nothing *because the engine already exists*. That case is real. It is not a case for doing it before validating the engine.

**Where the objection weakens — and this is the actual finding.** Image mode is not just another layer. It is a *shorter path to the same evidence*. The reason the gate hasn't run is that it's a chunky, multi-feature, render-and-wait chore. A still is one frame: sub-second, no audio, no temporal state, nothing to sit through. If the question is *"does the neural core help on Nic's real content or does it go plastic?"*, a photo answers it faster than any video test.

So: build the Spike, use it as the instrument, then run the video gate anyway.

---

## 2. Two corrections to CLAUDE.md — the current Gotchas are wrong

Both should be fixed regardless of whether Images gets built.

### 2.1 The DirectML claim is half wrong

**Current text:** *"DirectML can't run the neural restorers (DeformConv / 5-D GridSample unsupported; backend is feature-frozen…)"*

**Actual, verbatim from [ORT's DirectML EP docs](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html)** (fetched and read directly, 2026-07-15):

> "The DirectML Execution Provider currently uses DirectML version 1.15.2 and supports up to ONNX opset 20 (ONNX v1.15) **with the exception of Gridsample 20: 5d and DeformConv**, which are not yet supported."

**2-D GridSample (opset 16+) IS registered on the DML EP.** Only the *5-D* variant and DeformConv are not. Cross-checked against [`OperatorKernels.md`](https://github.com/microsoft/onnxruntime/blob/main/docs/OperatorKernels.md) (DmlExecutionProvider, 202 ops).

**Consequence:** anything parked purely on "GridSample unsupported" deserves a re-check. BasicVSR++ remains blocked (deformable conv is genuine and load-bearing to its architecture). But the blanket claim is overstated, and it is currently doing real damage — it is the stated justification for the TensorRT reprioritisation.

### 2.2 GFPGAN and CodeFormer would run on DirectML today

I had the subagent download the actual ONNX files and enumerate every operator, rather than assume:

- **`GFPGANv1.4.onnx`** — opset 11, 824 nodes, 19 op types: `Add, Concat, Constant, ConstantOfShape, Conv(95), Div, Expand, Gather, Gemm(24), Identity, LeakyRelu(59), Mul(60), Pow, ReduceSum, Reshape(100), Resize(42), Split, Sqrt, Tile`. **No GridSample. No DeformConv.**
- **`codeformer.onnx`** — opset 15, 2734 nodes, 35 op types. **No GridSample. No DeformConv.**

Every op in both graphs is DML-registered except `Constant`, which no EP registers (ORT folds it to an initializer pre-execution). **Effective coverage: 100%.** The "StyleGAN needs custom modulated convs" fear is a non-issue *post-export* — they decompose to `Conv`+`Mul`+`Reshape`+`ReduceSum`+`Pow`/`Sqrt`.

Corroboration: **FaceFusion** ships `DmlExecutionProvider` with `codeformer` + `gfpgan_1.2/1.3/1.4` (PR "Full directml support", merged 2024-04-18) and pulls the exact `codeformer.onnx` inspected above. [onnx-web](https://pypi.org/project/onnx-web/0.7.1/) does DirectML + CodeFormer/GFPGAN.

⚠️ **Caveat, stated plainly:** this is static analysis — op tables and graph inspection — not observed inference on your GPU. Nothing was executed on DirectX 12 hardware. **This is the same class of claim as the v0.8.0 restoration layer: built from documentation, needs an on-machine confirm.** Treat it as a strong prior, not a result.

### 2.3 A new strategic risk worth recording

**DirectML is in sustained engineering. The successor is Windows ML.**

- DirectML repo README: *"DirectML is in maintenance mode… no new functionality or feature updates are planned."*
- ORT install page: *"DirectML (sustained engineering — **use WinML for new projects**)."* [Windows ML GA'd 2025-09-23](https://blogs.windows.com/windowsdeveloper/2025/09/23/windows-ml-is-generally-available-empowering-developers-to-scale-local-ai-across-windows-devices/).
- Sharpest signal — **package staleness**: `onnxruntime-directml` latest is **1.24.4 (2026-03-17)**; core `onnxruntime` is **1.27.1 (2026-07-11)**. Three minor versions and four months behind, with no 1.25/1.26/1.27 DML package. `Microsoft.AI.DirectML` NuGet: **1.15.4 (2024-10-28)**.

The whole AI path sits on a frozen backend. This is not urgent — it still works, and it's still shipping bug fixes. But it independently strengthens the TensorRT case *on maintenance grounds*, even after 2.1 removes the operator-support argument. Worth a line in the risk register.

### 2.4 Two DirectML constraints that change the Images design

Both are stated plainly in the same ORT doc and neither is currently recorded anywhere in the project.

**(a) Dynamic shapes cost real performance on DML.** Verbatim: *"The DirectML execution provider works most efficiently when tensor shapes are known at the time a session is created"* — enabling constant folding, front-loaded init, **pre-processed weights**, and better tensor layouts. A model input with a free dimension forfeits those.

This cuts directly against the §5 recommendation: `4xRealWebPhoto_v4_dat2` is a **dynamic-shape** export, and a photo library is by definition ragged (every scan a different size). **The mitigation is already in the codebase:** `tilesize=1024` pins the input shape to a constant. So on DML, **tiling is not only a VRAM guard — it's a performance feature**, because it hands DirectML the fixed shape it wants and lets one warmed session serve every image regardless of source dimensions.

**Implication for Phase 1:** tile images *always*, not just at ≥1080p. The v0.7.1 threshold (`_w >= 1920 or _h >= 1080`) exists to leave the proven small-clip video path untouched — sound for video, wrong for stills. Image mode should pass `tilesize` unconditionally.

**(b) No parallelism within a session.** Verbatim: *"the DirectML execution provider does not support parallel execution… only one thread may call `Run` at a time"* per session. It also *"does not support the use of memory pattern optimizations or parallel execution… these options must be disabled or an error will be returned."*

**Implication for Phase 2 batch:** a folder of photos cannot be fanned out across threads on one session. Batch is a **sequential queue**, and the win is unattended throughput, not concurrency. Multiple sessions on separate objects are permitted but each carries its own VRAM cost — on a 12 GB card with 34 MP scans that is not a trade worth making. Design the queue accordingly and don't promise parallel speed-up.

---

## 3. Architecture — reuse, don't rebuild

The existing `_render_ai()` already contains the entire engine. `inference(clip, network_path=..., backend=BE, tilesize=..., overlap=...)` is model-agnostic; `liveaction2x` and `custom` both go through it. **An image model is a different `network_path`.** No new runtime, no new dependency, no new install step.

### Pipeline

```
image file
  → core.bs.VideoSource()          # BestSource is ffmpeg-backed → a still is a 1-frame clip
  → [RGB/YUV branch — see 4.1]     # NEW: images arrive as RGB24 (PNG) or full-range YUVJ (JPEG)
  → RGBS
  → DPIR (optional pre-clean)      # existing, unchanged
  → inference(photo model)         # existing call, new network_path
  → YUV444P16                      # NEW: not YUV420P10 — no chroma subsampling on stills
  → vspipe -c y4m | ffmpeg → PNG/JPEG/TIFF
```

**Why BestSource rather than `imwri`:** BestSource is already loaded, already proven on this machine, and is ffmpeg-backed — ffmpeg reads stills as single-frame video natively. `core.imwri.Read()` may not even be present in the R76 portable wheel layout. **Unverified — the Spike's first job is to confirm BestSource opens a PNG and a JPEG.** Fall back to `imwri` only if it doesn't.

**Why `YUV444P16`, not the existing `YUV420P10`:** the current template ends `format=vs.YUV420P10` — 4:2:0 chroma subsampling. Tolerable on video, visible on a still (colour fringing on edges, worse on text and skin). `vspipe -c y4m` handles 444 and 16-bit fine, and ffmpeg → `rgb48`/PNG round-trips near-losslessly from an 8-bit source. Keeps the entire proven `cmd /c` pipeline intact — only the pixel format and output args change.

---

## 4. Three concrete landmines in the current code

Found by reading `core/enhance_core.py`. All three would bite on the first image render.

### 4.1 ~~🔴 The RGBS conversion will throw on any PNG~~ → 🟡 **I WAS WRONG. Corrected by host test 2026-07-15.**

**What I claimed:** passing `matrix_in_s` on an already-RGB input is an error in VapourSynth, so `VPY_TEMPLATE` line 640–641 would throw before any model loads.

**What actually happens** (run on Nic's stack, real `vspipe`, real BestSource, RTX 4080):

```
=== probing: test.png
OK  bs.VideoSource opened a still
    format : RGB24     isRGB : True
=== CURRENT template line, matrix_in_s='170m'
    template line: OK, no error -> RGBS      # ← does NOT throw
```

**It does not throw.** `resize.Bicubic` tolerates a redundant `matrix_in_s` when the input is already RGB — it simply isn't used. I asserted a crash from zimg semantics without running it. **This is precisely the failure mode this document criticises v0.8.0 for.** Recorded rather than quietly deleted.

**What survives, downgraded to 🟡 — a silent correctness bug, not a crash:**

BestSource opens a **JPEG as `YUV420P8`** (verified), and the template then applies `matrix_in_s = "709" if clip.height > 600 else "170m"`. That heuristic is "SD tape vs HD" — a video assumption. A 600 dpi A4 scan is 7016 px tall and has nothing to do with BT.709; a 640×480 phone photo has nothing to do with SMPTE 170M. **JPEG is also full-range**, and the template assumes limited/TV range throughout.

Nothing errors. The colours just come out **subtly wrong** — and "subtly wrong colour, no error" on a family-photo restorer is a worse bug than a crash, because it ships.

**Fix:** branch on `clip.format.color_family` (RGB → straight to RGBS, no matrix) and read `_Matrix`/`_ColorRange` from the source frame props rather than guessing from height. **Still needs a colour-accuracy test with a known reference — not yet done.**

### 4.1b ✅ BestSource opens stills — confirmed, no `imwri` needed

| Input | Result | Format |
|---|---|---|
| PNG | ✅ 1 frame, 640×480 | **RGB24** |
| JPEG | ✅ 1 frame, 640×480 | **YUV420P8** |

The §3 assumption holds. No `imwri` dependency, no fallback path required.

### 4.2 🔴 CONFIRMED ON HOST — the output guard deletes every image, **PNG *and* JPEG**

Line 1040 (and the same check at 1148 for compare):

```python
if FFPROBE and (probe_video(outfile).get("duration") or 0.0) < 0.1:
```

**Verified by running the app's exact ffprobe query against real stills:**

| Output | ffprobe `format` | `probe_video()` duration | Guard verdict |
|---|---|---|---|
| **PNG** | `"format": {}` — **key absent entirely** | `0.0` | 🔴 **< 0.1 → deleted** |
| **JPEG** | `"duration": "0.040000"` (1 frame @ 25 fps) | `0.04` | 🔴 **< 0.1 → deleted** |

**Worse than I wrote.** I assumed JPEG might survive by reporting *some* duration. It reports 0.04 s — one frame at 25 fps — which is still under the 0.1 threshold. **Both formats get destroyed**, on a perfectly good render, with a failure message.

Identical bug class to the v0.5.0 fix ("Output guard now gated on `FFPROBE` — else it would delete every valid render when ffprobe is missing"). Same guard, same shape, new trigger, third time.

**Fix:** image mode asserts on file existence + non-trivial byte size + ffprobe reporting valid `width`/`height` — never duration.

### 4.3 🟠 Photos are ~17× larger than video frames — tiling and VRAM were tuned for video

Line 679:

```python
tile_kw = ", tilesize=1024, overlap=16" if (_w >= 1920 or _h >= 1080) else ""
```

| Source | Pixels |
|---|---|
| 1080p video frame | 2.07 MP |
| 300 dpi A4 scan (2480×3508) | 8.7 MP |
| **600 dpi A4 scan (4960×7016)** | **34.8 MP — 17× a 1080p frame** |

A 4× upscale of a 600 dpi scan is 19840×28064 ≈ **557 MP**. As RGBS float32 that is **~6.7 GB for the output tensor alone** — before the model's working set. On a 12 GB card that is marginal at best, and tiling the *input* doesn't help because the assembled output still has to be held.

**Fix:** a max-output-pixel guard that refuses (with a clear message, not an OOM) or auto-reduces the scale factor. The existing OOM hint from v0.7.1 helps but fires too late.

**Note the irony:** the v0.7.1 tiling threshold was written specifically because *"the 320×240 testsrc never exercised this."* It is still true. It is *more* true for photos.

---

## 5. Model tiers — licence-aware

**Every model below is fetch-on-first-use**, exactly like `ensure_liveaction_model()` (`core/ai_deps.py:119`). Nothing ships in the installer.

**This makes the licence question far smaller than it looks.** Per [OpenModelDB's licence docs](https://openmodeldb.info/docs/licenses), **a model's licence does not extend to the images it produces** — an NC licence restricts *redistributing the weights*, not what you do with the output. Since the app fetches weights at runtime and never bundles them, and you are the sole user of a personal family archive, NC is a near-non-issue *for this use*. It only bites if Comet Enhancer is ever distributed with weights bundled, or used commercially. **You already ship this exact arrangement**: `2xLiveActionV1_SPAN` is CC-BY-NC-SA-4.0.

| Tier | Model | Licence | ONNX | Notes |
|---|---|---|---|---|
| **Photo (default)** | **`4xRealWebPhoto_v4_dat2`** | ✅ **CC-BY-4.0** | ✅ dynamic shape, 48.8 MB | **DirectML op coverage 36/36 verified.** Best permissive pick. |
| Clean scans | `4xNomos2_hq_dat2` | ✅ CC-BY-4.0 | ✅ | For already-good scans |
| JPEG pre-clean | `1xDeJPG_realplksr_otf` | ✅ CC-BY-4.0 | ✅ | 1× artefact removal before upscale |
| General/anime | RealESRGANv2, CUGAN | — | ✅ | **Already bundled and working** |
| Advanced | Custom ONNX | — | — | **Already built** (v0.6.3) |

### Models to avoid, and why

| Model | Problem |
|---|---|
| **Real-ESRGAN x4plus** | BSD-3 (cleanest licence here) — but **no official ONNX exists**. Zero `.onnx` assets across all 10 releases. You'd export it yourself via `scripts/pytorch2onnx.py`. Dormant: last release **v0.3.0, 2022-09-20**. The Qualcomm HF exports carry `license: other`, not BSD. |
| **4x-UltraSharp** | ⚠️ CC-BY-NC-SA-4.0, and **`.pth` only — no ONNX**. `UltraSharpV2` has ONNX but is also NC. |
| **BasicSR** | ⚠️ **`pip install basicsr` is broken today.** It imports `torchvision.transforms.functional_tensor`, removed in torchvision 0.17. The fix landed on master (2024-05-17) but **was never released** — PyPI latest is **1.4.2 from 2022-08-30**. Moot anyway: we're not adding PyTorch. |
| **NAFNet** | Your premise was wrong — it is **MIT, no NC restriction** (the repo was grepped in full; zero hits for non-commercial). But it's **deblur/denoise, not SR**, and DPIR already covers that slot. |
| **SwinIR** | Apache-2.0, and **vs-mlrt wraps it natively** (`SwinIRModel` enum) — so it needs zero plumbing. But the DAT models beat it on this content. Keep as a cheap fallback. |
| **Diffusion restorers** | All out of scope for ONNX-only: SeedVR2, FlashVSR, DiffBIR are `.pth` sampler loops. SUPIR bans commercial use; StableSR is S-Lab NC; **Starlight is Topaz proprietary, not open at all**. |

### ⚠️ The gap nobody fills

**No purpose-built scanned/old-photo model with an ONNX export exists.** All 669 OpenModelDB entries were keyword-scanned for *old photo / scanned / film grain / vintage / faded / dust / scratch*. The hits — `1x-Archiver-*`, `1x-KDM003-scans`, `1x-Film-Degrainer` — are **all `.pth` only**.

`RealWebPhoto`/`Nomos` are trained for **web** degradation (JPEG recompression, lens blur, synthetic noise) — **not scanner** degradation (dust, scratches, dye fading, colour cast, halftone). It is the closest available fit, **not a match**. If the archive is genuinely scanned prints, expect the ffmpeg/classical restoration layer to matter more than the upscaler, and set expectations accordingly.

---

## 6. Face restoration — real win, wrong layer, Phase 2

For family photos, faces *are* the subject. This is the single biggest perceived-quality lever. It is also the biggest new surface, and **it does not belong in the .vpy.**

**Why it can't be a vs-mlrt stage:**

1. GFPGAN/CodeFormer expect an **aligned 512×512 face crop**, not a whole photo. Feeding a full frame produces garbage.
2. The real pipeline is **detect → 5-point align → warp to 512 → restore → inverse-warp → soft-mask composite**. That is imperative control flow. `inference()` is a whole-clip filter. You cannot express it in the template.
3. ⚠️ **`codeformer.onnx` takes two inputs** (image + a scalar fidelity weight). **vs-mlrt's `inference()` is single-input-oriented; multi-input support is unverified** — a likely hard blocker for CodeFormer specifically. GFPGAN is single-input and has no such issue.

**So it's a separate Python sidecar using `onnxruntime-directml` directly.** Which drags in a real architectural cost, stated plainly:

> **ORT is currently a DLL inside vs-mlrt (`vsort.dll`), not a Python package.** A face sidecar needs `onnxruntime-directml` (~200 MB) installed into a Python the frozen PyInstaller app can reach. The app cannot pip-install itself. Options: install into the VS embedded Python (consistent with the existing `ai_deps` pattern), or bundle it (installer grows). **Neither is free. This is the decision that makes faces Phase 2, not the model licences.**

**Component picks if/when it happens:**

| Component | Pick | Licence |
|---|---|---|
| Face detect | **YuNet** (OpenCV Zoo) | ✅ **MIT** — ships pre-exported `face_detection_yunet_2026may.onnx`, refreshed May 2026, tiny, runs directly on ORT |
| Face restore | **GFPGANv1.4** | ⚠️ NC-encumbered (below) — but single-input, 340 MB ONNX |
| _Avoid_ | SCRFD/InsightFace | ⚠️ code MIT but **weights non-commercial**, verbatim: *"models trained with these data are available for non-commercial research purposes only"* |
| _Avoid_ | YOLOv5-face | ⚠️ **GPL-3.0 — viral copyleft** for a distributed desktop app. CodeFormer vendors this as a detector option. |

**⚠️ GFPGAN is *not* cleanly Apache-2.0 — correct this if it ever gets recorded.** Its LICENSE is Apache *"except for the third-party components"*, and the carve-outs are load-bearing:
- **StyleGAN2** → **NVIDIA Source Code License, non-commercial**
- **DFDNet** → **CC-BY-NC-SA-4.0**

The GFPGAN architecture **embeds a StyleGAN2 decoder**, so the NVIDIA NC licence is operative for the shipped model. GitHub reports the repo as `NOASSERTION`, not Apache. Dormant: last commit 2024-04-02, last release v1.3.8 (2022-09-16). **CodeFormer is S-Lab License 1.0 — explicitly non-commercial**, code and weights.

Per §5, NC is fine for your personal archive. But "GFPGAN is Apache" is a wrong fact worth not carrying.

---

## 7. Plan

### Phase 0 — Image Spike (~1 day, do this)
No UI. A script that calls the existing engine.
1. Confirm `core.bs.VideoSource()` opens a PNG and a JPEG → 1-frame clip. (Fall back to `imwri` if not.)
2. Fix landmine 4.1 (RGB branch) — needed for anything to run at all.
3. `inference()` with `4xRealWebPhoto_v4_dat2`, `Backend.ORT_DML(fp16=True)`.
4. Out via `YUV444P16` → y4m → PNG.
5. **Run a real family photo through it. Look at it.**

**The Spike's real job is evidence**, on three questions that have been open for a month: does ORT-DirectML behave on real content; does a modern SR model help or go plastic on your footage; is fp16 safe on a transformer arch (DAT/HAT LayerNorm overflow — **unverified**).

### 🔒 Gate — the video validation run (still #1, unchanged)
Real home movie + real film through the GUI. Clean-up + 10-bit, AI live-action 2× + resize, A/B compare, stabilise, **Tier-2 restoration** (most likely to break — built blind), audio toggles. Capture `enhancer.log` `AI RENDER:` lines on failure.

**The Spike does not substitute for this.** It tests the neural core. It says nothing about interlacing, tape, temporal filters, audio, or the Tier-2 plugin APIs.

### Phase 1 — Images mode (only after both above)
Fix landmines 4.2 and 4.3. Images tab reusing the existing shell. Photo/Scan/General/Anime/Custom presets mirroring the video preset object. Before/after view (rides on the 1a in-app A/B viewer — build once, use twice). Output format + quality picker.

### Phase 2 — Batch + faces (behind a quality bar)
Folder in → folder out. This is the actual unlock for a *collection*, and it shares its design with the video batch queue (ROADMAP #12) — **build the queue once, feed it both**. Face restore sidecar only if Phase 1 proves the core is worth scaling, and only after the ORT-as-Python-package decision is taken deliberately.

**One-in-one-out:** Images mode retires the *reason* to keep the `4x-UltraSharp` / Real-ESRGAN-x4plus lines on the wishlist — neither has usable ONNX, and the DAT models supersede both.

---

## 8. Risks & confidence

| Risk | Severity | Note |
|---|---|---|
| **Built on an unvalidated engine** | 🔴 High | Every image finding is provisional until the video gate confirms the AI path on real content |
| **No true old-photo model exists** | 🟠 Med | RealWebPhoto is web-degradation-trained. Closest fit, not a match. Manage expectations. |
| **VRAM on 600 dpi scans** | 🟠 Med | 557 MP output at 4×. Needs a guard, not an OOM. |
| **DirectML frozen** | 🟠 Med | Sustained engineering; `onnxruntime-directml` 4 months behind core. Strengthens the TensorRT case on maintenance grounds. |
| **Dynamic shapes slow on DML** | 🟡 Low–Med | Mitigated by tiling unconditionally in image mode (§2.4a) — pins the input shape |
| **No intra-session parallelism** | 🟡 Low | Batch must be a sequential queue (§2.4b). Affects Phase 2 expectations, not feasibility. |
| **fp16 on DAT/HAT** | 🟡 Low–Med | Transformer LayerNorm overflow risk — **unverified**. Spike tests it. |
| **ORT as a Python dep for faces** | 🟡 Low | ~200 MB + a packaging decision. Phase 2. |
| **Licences** | 🟢 Low | Recommended tier is CC-BY-4.0. Weights fetched, never bundled. Output unencumbered. |

**High confidence:** licence determinations, maintenance dates, vs-mlrt's wrapped-model list, DirectML's operator table and maintenance status, the three code landmines (read directly from source).

**Could not verify — stated so it isn't mistaken for fact:**
- ⚠️ **Nothing was executed on DirectX 12 hardware.** All DirectML claims are static analysis. Same risk class as v0.8.0.
- No first-person report of GFPGAN/CodeFormer on ORT-DirectML; evidence is op coverage + shipping projects (FaceFusion, onnx-web).
- vs-mlrt `inference()` multi-input support (blocks CodeFormer) — unverified.
- BestSource reading stills — inferred from its ffmpeg backing, not tested.
- **No benchmark compares any of these models on scanned/old photos specifically.** Every ranking here is by architecture, licence and ONNX availability — **not measured output quality on your content.** Which is, once again, the thing only you can settle by looking at a picture.
