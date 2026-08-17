# ARCHITECTURE — Comet Enhancer "PhotoLab" restoration tier

**Date:** 1 August 2026 · **Target:** comet-enhancer v0.11.0 → v0.12.0, incremental · **Mode:** Plan-only

> Produced by the Phase-1 Solution Architect leaf agent and accepted by the parent. Load-bearing pins were re-verified by the parent against primary registries (see `STACK-DECISION.md` §Verified pins). The agent's own "Things I assumed rather than read" list is retained verbatim at the end and is the input to Milestone 0's checks.

# ARCHITECTURE — Comet Enhancer "PhotoLab" restoration tier (v0.12.0, incremental)

## 0. House stack menu

Not applicable. The stack is locked by CHARTER §0.1 and §0.4 (Python 3.12 + pywebview + VapourSynth R76 portable + vs-mlrt ORT-DirectML). No rung on the house ladder is being chosen; the only open stack question is the backend, answered in §E.

---

## 0.1 Corrections to CLAUDE.md — verified this session, from source

I re-verified the parent's corrections against upstream code rather than taking them on trust. All confirmed, with cites:

| CLAUDE.md claim | Status | Evidence |
|---|---|---|
| `CLAUDE.md:138` "DirectML can't run the neural restorers (DeformConv / 5-D GridSample)" → colourisers need TensorRT/PyTorch | **Wrong for this tier.** DeformConv/5-D GridSample are BasicVSR++/EDVR video-VSR ops. Nothing in DDColor, SwinIR, SCUNet or Real-ESRGAN uses either. | These are all plain conv/transformer graphs; DDColor's exported graph is opset 15. |
| The real `vsort` contract | **Confirmed exactly.** 1 input (`vs_onnxruntime.cpp:288-290`), 1 output (`:307-309`), fp32/fp16 only (`:247`), 4-D (`:253`), batch==1 (`:263`), out channels ∈ {1,3} unless `flexible_output` (`:267-271`), out H/W an integer multiple of in H/W (`:366-368`). | `vsort/vs_onnxruntime.cpp` `checkIOInfo`/`checkSession`/`checkNodesAndNetwork` |
| TRT has no `DFT` | Consistent with everything I could check; not independently re-verified this session. **Flagged as parent-asserted.** | — |
| fp16 conversion is native C++ for ORT, Python for TRT | **Confirmed.** `vsort.cpp:38` `#include "../common/convert_float_to_float16.h"` (C++). TRT/TRT_RTX: `vsmlrt.py:2438-2444` → `convert_model` → `vsmlrt.py:1962` `import onnx`, `:1965` `from onnxconverter_common.float16 import convert_float_to_float16`. The embedded Python (`ai_deps.py:31`, `_patch_pth :270-296`) has neither. | upstream `vsmlrt.py` |
| `onnxruntime-directml` 1.24.4 vs `onnxruntime` 1.28.0 | **Confirmed on PyPI.** DML 1.24.4 uploaded 2026-03-17; core 1.28.0 uploaded 2026-07-25. | PyPI JSON API |
| `Backend.TRT_RTX` exists in vsmlrt | **Confirmed**, `vsmlrt.py:265-301`, `supports_onnx_serialization = False`. | — |

**One correction to the parent's own brief:** `c2pa-python` is at **0.37.2 (2026-07-27)**, not 0.37.0. Licence `MIT OR Apache-2.0`, `requires_python >=3.10`, ships `py3-none-win_amd64.whl` (pure-Python wrapper over a bundled Rust lib — no numpy). Verified on PyPI.

**New finding the parent did not have:** `specifyShape` in `common/onnx_utils.cpp:29-92` rewrites the ONNX proto *before* the session is created — it forces input dim 0 to `batch=1` (`:68`), sets H/W to the tile (`:69-70`), **clears the output H/W and re-runs ONNX shape inference** (`:76-88`). This is why DDColor's symbolic `'batch'` dim does **not** trip `checkIOInfo`'s `shape[0] != 1` test. It also means the output-divisibility check at `vs_onnxruntime.cpp:366` is evaluated against *inferred* dims — so if DDColor's internal `Resize` nodes use fixed `sizes` rather than `scales`, shape inference will pin the output and the render will fail with `"output dimensions must be divisible by input dimensions"`. **Unverified — must be tested with one 512×512 session-create before any other work.**

---

## A. DDColor integration

### A.0 Which DDColor artefact — the variants, evaluated

**This section was missing and its absence had a traceable cause.** All DDColor sourcing in the original architecture traced to a **single** source — FaceFusion's re-hosted `models-3.0.0/ddcolor.onnx` — selected during a session in which upstream research was blocked (`ARCHITECTURE.md:209`, and BUILD-PLAN:124 flags the guess honestly). **No variant search was performed**, so the single largest cost item in the increment — 980 MB, 93 % of the footprint budget — was chosen without a comparison. `ddcolor_paper_tiny` appeared in **zero** artefacts.

| Variant | Approx. size | Status | Notes |
|---|---:|---|---|
| `ddcolor.onnx` (FaceFusion re-export of piddnad/DDColor) | **980,103,562 B** (HEAD-verified) | The plan's current default | Re-host with no relationship to the model's author or this project. Must be **commit-SHA pinned** — HF commit SHAs are immutable by construction — with the LFS SHA-256 taken free from a `HEAD` request's `X-Linked-Etag`. Licence: FaceFusion's own repository terms are **not** Apache-2.0 and carry use restrictions; M1's audit owns clearing it. |
| **`ddcolor_paper_tiny`** | **~220 MB** | **EVALUATED OPTION — resolved by M0 probe B7** | The DDColor family ships a tiny variant. Whether an **ONNX** export exists, where, at what size, and under what licence is exactly what `probe-ddcolor-variants` answers. It goes through the **identical** `flexible_inference` call, so B1 answers the quality question for free at the same time. |
| Self-export from upstream weights | ~980 MB derived | Fallback if the re-host cannot be licence-cleared (M1 option (b)) | Ships a derived artefact whose SHA-256 matches nothing published — recorded in the sidecar's `derived_from`, a mitigation rather than a cure. |

**Why the tiny variant is not a footnote.** If it exists in ONNX form it changes four things at once. (i) The installed footprint delta falls from ~1.05 GB to ~0.30 GB, which **removes the guardrail breach entirely** and deletes the whole M11 renegotiation. (ii) The constant RAM term shrinks: §A.4(a) derives it from the ONNX load — a 980 MB file is *"file + proto ≈ 2 GB transient"* plus ORT's session copy ≈ 3 GB; at 220 MB that term is roughly 700 MB, which changes M0-B4, changes M6's guard re-fit, and **materially widens the set of images on which colourise-on is permitted rather than refused**. (iii) It reduces or removes the co-resident VRAM risk (M0-B8). (iv) It makes the M5 escape hatch tractable — graph surgery on a 220 MB artefact, and hosting the derived blob, is a different proposition from 980 MB. **Cost: an unknown quality delta, which B1 measures for free.**

**Recommendation, conditional on B7:** if `ddcolor_paper_tiny` exists in ONNX, make model size a **shipped user choice with tiny as the default** and the large as an opt-in fetch that is not counted in the base install.

### A.1 Where the colourise stage inserts in `VPY_IMAGE_TEMPLATE`

Today's template (`enhance_core.py:1470-1483`):

```
core.bs.VideoSource → RGBS (RGB branch, or 470bg/full fallback)
BE = Backend.ORT_DML(fp16={FP16})
{DPIR}          ← charter stage 2 (degradation)
{UPSCALE}       ← charter stage 5
{RESIZE}        ← charter stage 6 (v0.11.0 Spline36)
→ YUV444P16 (709/limited) → set_output
```

**The existing stage order is already the charter's order.** The colourise stage is a pure insertion between two adjacent lines — no reordering of anything proven:

```
source → RGBS
BE32 = Backend.ORT_DML(fp16=False)
BE16 = Backend.ORT_DML(fp16=True)
{DEGRADE}       ← NEW: SCUNet / SwinIR-CAR / SwinIR-DN   (stage 2)
{DPIR}          ← unchanged                              (stage 2)
{COLOURISE}     ← NEW, inserted HERE                     (stage 4)
{UPSCALE}       ← unchanged                              (stage 5)
{RESIZE}        ← unchanged                              (stage 6)
→ YUV444P16
```

Three load-bearing placement facts:

- **After `{DPIR}`/`{DEGRADE}`** — charter R2. DDColor cannot fix luma defects; feeding it JPEG blocking makes it colourise the blocking.
- **Before `{UPSCALE}`** — charter R3. DDColor's `ab` comes out of a fixed 192–512 internal grid regardless. Running it after a 4× gains zero chroma detail and costs 16× the RAM on the `ab` upsample and the whole Lab Expr chain.
- **Before `{RESIZE}`** — the v0.11.0 Spline36 downsample must see the final composed sRGB, not a pre-merge intermediate. Its own docstring (`:1656-1667`) says it must run in RGBS at full float precision; the colourise stage leaves the clip in RGBS, so that contract is preserved untouched.

**Two backend objects, not one.** Today `BE` is a single object (`:1477`) with a template-level `{FP16}` flag decided by `IMAGE_FP32_MODELS` (`:1510`, `render_image:1950`). Once DDColor (must be fp32) coexists with a possibly-fp16-safe upscaler, one flag for the whole graph forces the entire render to fp32. Emit `BE32`/`BE16` and let each stage name the one it needs. Two-line change; needed for §B as well.

**`.format()` hazard.** The template is rendered with `str.format` (`render_image:1956-1958`). Every literal `{` or `}` in the new blocks — dict literals, f-strings, set comprehensions — will raise or silently corrupt. The colourise block must contain no braces. This is not hypothetical; it's the first thing that will break when someone writes `tilesize=(512,512)` as `{...}`.

### A.2 The sRGB↔CIELab problem — options, pick, and what I could not verify

**First, what DDColor actually needs.** I read facefusion 3.0.0's `frame_colorizer.py` (the module that produces `models-3.0.0/ddcolor.onnx`) rather than reasoning from the paper:

- `prepare_temp_frame` (`:206-221`): `BGR2GRAY` → `GRAY2RGB` → `/255` float32 → `RGB2LAB` → keep L → concat zeros → `LAB2RGB` → `cv2.resize(model_size)` → CHW → NCHW.
  For an already-neutral 3-channel image, `RGB2LAB`→(L,0,0)→`LAB2RGB` is an **identity**. So **the model input is simply the greyscale replicated to three channels, float 0..1.** No Lab on the input path, and RGB-vs-BGR order is moot because all three channels are equal.
- `forward` (`:194-203`): the input tensor name is literally `'input'`. This matters: `vsmlrt.inference`/`flexible_inference` default `input_name="input"` (`vsmlrt.py:3122`, `:3209`), and passing `None` would call `get_input_name` → `vsmlrt.py:3238 import onnx` → **fatal in the embedded Python**. The default saves us; do not "improve" it.
- `merge_color_frame` (`:224-234`): model output `(2,H,W)` → HWC → `cv2.resize` (bilinear) to source size → source `BGR2LAB[:, :, :1]` = **full-resolution L from the original** → `concat(L, ab)` → `LAB2BGR`.
- `frame_colorizer_sizes = ['192x192','256x256','384x384','512x512']`, default `256x256` (`choices.py:24`, `frame_colorizer.py:146`). So the graph genuinely accepts a range — it is not pinned to one size.
- **Numeric range:** OpenCV's `cvtColor` on **float32** input uses true CIE units — L ∈ 0..100, a,b ∈ ≈ −110..110, D65 white point (Xn 0.950456, Yn 1, Zn 1.088754), sRGB piecewise EOTF. The 8-bit path's ×255/100 scaling and +128 offset do **not** apply. So the model's `ab` output is in raw a*b* units.

**The options, honestly evaluated.**

| Option | Verdict |
|---|---|
| **`akarin.Expr`** | **Not shipped.** `ai_deps.STEPS` (`:33-38`) installs VapourSynth portable, vs-mlrt generic-gpu, the model pack and BestSource — nothing else. `install_restoration_pack` (`:448-483`) adds only MVTools/DeScratch/DotKill/RemoveDirt, and `restoration_ready` (`:410-416`) tests exactly those four. So akarin is a **new plugin fetch**. Important correction to my own prior assumption and to a common belief: **`flexible_inference` does NOT need akarin** — it uses `clip.std.PropToClip` (`vsmlrt.py:3195`), a core function. akarin would buy nicer syntax (named variables, `**`) and nothing we need. It also adds a licence review (GPL-family, unverified) and a fifth thing that can be missing at runtime. **Rejected.** |
| **`std.Expr`** | Shipped, zero new deps. RPN-only, no named variables, per-plane, all inputs must share dims and format. **Selected — see below for why the expressions turn out short.** |
| **`fmtconv`** | Not shipped, and **it has no CIELab support at all.** `fmtc.matrix` does 3×3 matrices and `fmtc.transfer` does transfer curves — but the L* cube-root nonlinearity between XYZ and Lab is neither. It could do at most the parts zimg already does for free. **Rejected: adds a plugin and solves nothing.** |
| **Lab maths in ffmpeg's filtergraph** | ffmpeg has **no Lab colourspace**; `colorspace`, `zscale`, `colorchannelmixer` and libplacebo all stop at YUV/RGB/XYZ. The only per-pixel expression evaluator is `geq`, which is interpreted per pixel and 8/16-bit integer. On a 12 MP photo that is minutes; on the 236 MP intermediate this project has already measured (`enhance_core.py:1490-1494`) it is unusable. It would also force a 16-bit integer round-trip in the middle of the float pipeline, destroying the bit-exactness the project measured at `:1464-1469`. **Rejected.** |
| **Restructure so VapourSynth never touches Lab (offline ONNX graph surgery)** | Genuinely the cleanest engineering: wrap `ddcolor.onnx` so it takes full-res gray-as-RGB and emits full-res sRGB (internal `Resize`→ddcolor→`Resize` ab→Lab merge→RGB). Result is 1-in/1-out, 3 channels, 1× scale — satisfies `checkIOInfo` with **no** `flexible_output` and **no** Lab in VapourSynth. All required ops (`Resize`, `Concat`, `Pow`, `Where`, `MatMul`) are DML-supported. **Rejected on three grounds:** (i) it needs `onnx` (1.22.0, cp312 win_amd64 wheel exists) as a host build dependency; (ii) it ships a **derived** 980 MB artefact whose SHA-256 matches nothing published — which directly undermines the provenance layer in §D, whose whole value is recording *published* model hashes; (iii) it moves the one correctness-critical transform into a binary blob nobody can inspect at runtime or diff in review. Keep it as the documented escape hatch if `std.Expr` fails validation. |

**Pick: `std.Expr`, with zimg doing both nonlinear transfers.**

The reason this is not the ugly choice it first appears is a pair of simplifications that shorten the expressions by roughly an order of magnitude:

1. **The forward and inverse L* nonlinearities cancel.** In the inverse, `fy = (L+16)/116`. In the forward, `L = 116·f(Y) − 16`. Therefore `fy ≡ f(Y)` and `finv(fy) ≡ Y`. **We never compute L at all**, and the Y channel of XYZ is available directly.
2. **zimg does the two transfer functions for free.** sRGB→linear and linear→sRGB are `resize` calls with `transfer_in_s`/`transfer_s`; the 601 greyscale and the 709 (=CIE Y) luma matrix are `matrix_s` calls. No Expr for any of them.

What remains for `std.Expr` is five short expressions:

```
grey    = resize.Bicubic(src, format=GRAYS, matrix_s="170m", range_s="full")   # == cv2 BGR2GRAY
greyRGB = std.ShufflePlanes([grey,grey,grey],[0,0,0], RGB)
small   = resize.Bilinear(greyRGB, 512, 512)   # NOT cv2.resize: zimg anti-aliases a downscale,
                                               # cv2.resize INTER_LINEAR does not. Deliberate
                                               # deviation from facefusion — see A.2 trap 6.
ab      = vsmlrt.flexible_inference(small, ddcolor.onnx, backend=BE32)          # -> [a,b] GRAYS 512x512
ab0     = ab[0].std.RemoveFrameProps(["_Matrix","_ColorRange","_Transfer","_Primaries","_ChromaLocation"])
ab1     = ab[1].std.RemoveFrameProps(["_Matrix","_ColorRange","_Transfer","_Primaries","_ChromaLocation"])
a_up    = resize.Bilinear(ab0, W, H, range_in_s="full", range_s="full")   # BOTH ends pinned — see trap 5
b_up    = resize.Bilinear(ab1, W, H, range_in_s="full", range_s="full")

lin  = resize.Bicubic(src, format=RGBS, transfer_in_s="srgb", transfer_s="linear")
Ylin = resize.Bicubic(lin, format=GRAYS, matrix_s="709", range_s="full")        # == CIE Y (D65)

fy = Expr(Ylin,      "x 0.008856 > x 1e-8 max 0.3333333 pow x 7.787 * 0.137931 + ?")
#                     ^^^^^^^^^^^^ condition on RAW x     ^^^^^^^^^^^^ clamp on the POW OPERAND.
#                     Corrected: "x 1e-8 max 0.008856 >" is identically "x 0.008856 >" because
#                     1e-8 < 0.008856, so the previous form clamped nothing. See trap 1.
fx = Expr([fy,a_up], "x y 500 / +")
fz = Expr([fy,b_up], "x y 200 / -")
X  = Expr(fx, "x 0.2068966 > x x * x * x 0.137931 - 0.1284186 * ? 0.950456 *")
Z  = Expr(fz, "x 0.2068966 > x x * x * x 0.137931 - 0.1284186 * ? 1.088754 *")
Rl = Expr([X,Ylin,Z], "x  3.2404542 * y -1.5371385 * + z -0.4985314 * + 0 max 1 min")
Gl = Expr([X,Ylin,Z], "x -0.9692660 * y  1.8760108 * + z  0.0415560 * + 0 max 1 min")
Bl = Expr([X,Ylin,Z], "x  0.0556434 * y -0.2040259 * + z  1.0572252 * + 0 max 1 min")
clip = resize.Bicubic(ShufflePlanes([Rl,Gl,Bl],[0,0,0],RGB),
                      format=RGBS, transfer_in_s="linear", transfer_s="srgb")
```

Each is ≤ ~20 RPN tokens on ≤ 3 same-size GRAYS clips. That is reviewable, and — crucially — **testable**: a synthetic colour-patch clip through this chain can be checked against ground truth computed in the *host* Python (which has pip and can install numpy/OpenCV), giving a real `checks.json` gate rather than "it looked plausible".

**Four traps in that code, called out because each one will bite:**

1. **`pow` on a negative base is NaN, and the mitigation must be on the OPERAND.** `std.Expr`'s `?` is a SIMD select, **not** a lazy branch — *both* arms are evaluated, so `x 3 pow` on a negative `fx` produces NaN before the select discards it. The cube arms are safe because `x x * x *` never touches `pow`. **The cube root was not.** The published form `"x 1e-8 max 0.008856 > x 0.3333333 pow …"` puts the clamp on the *comparison* operand, where it does nothing (`max(x,1e-8) > 0.008856 ⟺ x > 0.008856` for every real x, since `1e-8 < 0.008856`), and leaves the cube root's operand as the **bare `x`**. `Ylin` comes from a Bicubic (Catmull-Rom `b=0, c=0.5`) transfer conversion whose negative lobes produce `Ylin < 0` routinely at a hard black edge, and `std.Expr`'s `pow` is `exp(y·log(x))` with `log(negative) = NaN`. Whether the NaN survives depends on the select codegen — `blendvps`/`vblendvps` discards the unselected lane, so today it is silently benign — which is **worse** than either guarded or known-unguarded: the design's own safety argument was false. Corrected form is in the block above. This is the single most likely source of "it renders black patches". → `colour-cbrt-operand-is-clamped`, `colour-chain-survives-negative-ylin`.

1b. **NaN cannot be detected by `PlaneStatsMin`/`PlaneStatsMax`.** They are comparison reductions, and **every comparison against NaN is false**, so a NaN never becomes the min or the max — a plane that is 40 % NaN reports a perfectly finite min and max drawn from the non-NaN lanes. `PlaneStatsAverage` *is* a sum and does propagate. Better still: in `std.Expr`, `x x !=` is 1 exactly where `x` is NaN (IEEE-754: NaN ≠ NaN), so `Expr([p], "x x != 1 0 ?").std.PlaneStats()` yields a NaN **fraction** directly. → `colour-no-nan-planes`.

5. **The `ab` clips must have their frame props stripped and BOTH ends of the resize pinned.** The resize itself is safe — bilinear on an upscale is a convex combination, so signed a\*/b\* cannot be pushed out of range, and zimg applies no chroma-location shift to a GRAYS clip. **The props are the hazard.** VapourSynth's `resize` derives `range_in` from the `_ColorRange` frame prop, and absent a prop **the default for GRAY and YUV is limited** (RGB is always full) — and a GRAYS clip is treated as *luma*, so any remap that occurs is the luma one, `(x − 16/255)·255/219`, applied to **signed CIE a\*/b\***. Worse, `flexible_inference` extracts its extra outputs via `clip.std.PropToClip` (`vsmlrt.py:3195`), inheriting props from the RGBS parent — plausibly `_Matrix = 0` and `_ColorRange = 0` — and **`_Matrix = 0` on a GRAY clip is not a valid combination**, which zimg may reject outright or silently ignore depending on version. And this project's own documented lesson (`enhance_core.py:1446-1449`) is that **frame props take precedence over the `_in` arguments**; that lesson was applied to `_Transfer` and stopped there. The concrete failure is mundane: the sibling lines in the same block carry `range_s="full"`, so the most likely thing anyone does when the `a_up` line behaves oddly is add `range_s="full"` to it — which applies `a' = 1.164·a − 0.0731`, **a ~16 % saturation boost plus an achromatic-point shift, i.e. a hue rotation on every colourised photo.** It renders beautifully and nothing throws. → `colour-ab-props-stripped-and-range-pinned`, `colour-ab-upsample-preserves-signed-values`.

6. **`resize.Bilinear(greyRGB, S, S)` is NOT `cv2.resize` on a downscale.** OpenCV's `INTER_LINEAR` samples a fixed 2×2 neighbourhood regardless of the scale ratio and does **no** low-pass filtering when shrinking — which is why `INTER_AREA` exists. zimg widens the triangle kernel by `max(1, 1/scale)` and low-passes to the destination Nyquist. At 12 MP → 512² the ratio is ~7×: OpenCV takes 2 taps out of every ~7 source pixels; zimg averages ~14. **The two produce visibly different images.** Anti-aliased input is probably *better* for a colouriser — that is not the point. The point is that this section's correctness argument for the whole input path is bit-level fidelity to facefusion's `prepare_temp_frame`, and the same paragraph forbids "improving" `matrix_s="170m"` to 709 *because it would change the model's input distribution* — while the very next line changes that distribution far more, and asserted it did not. The comment is corrected above, the deviation is recorded in the sidecar's `synthesis.notes`, and **the ground truth must be generated from the same greyscale 512² clip the `.vpy` produces**, dumped from the `.vpy`, never from an independently OpenCV-resized copy. → `colour-groundtruth-isolates-resampler`.
2. **Frame props override `transfer_in_s`.** The project measured this for `matrix_in`/`range_in` and wrote it down at `enhance_core.py:1447-1453`: *"VapourSynth frame props take PRECEDENCE over matrix_in/range_in — the `_in` args are a FALLBACK."* The same is true of `_Transfer`. A BestSource PNG/JPEG will carry a `_Transfer` prop that silently overrides `transfer_in_s="srgb"` and, worse, will override `transfer_in_s="linear"` on the way back out, double-applying a gamma. **Every transfer conversion must be preceded by `std.SetFrameProps(_Transfer=...)` or `std.RemoveFrameProps`.** This is the project's own documented lesson applied to a new surface.
3. **Out-of-gamut clipping shifts hue.** `0 max 1 min` per linear channel is per-channel clipping, which rotates hue on saturated out-of-gamut Lab (which DDColor's `ab` does produce on skies and skin). It is the honest simple choice for v1; the follow-up is a desaturate-toward-Ylin soft clip. Record it in the sidecar as a known artefact rather than pretending it isn't there.
4. **`cv2.COLOR_BGR2GRAY` is Rec.601 on gamma-encoded values.** `matrix_s="170m"` reproduces that exactly. Do **not** "improve" it to 709 or to linear-light luma — it would change the model's input distribution away from what it was trained/exported against.

**What I could not verify, stated plainly:**

- Whether DDColor's internal `Resize` nodes use `scales` (shape inference tracks input → output H/W = input H/W → divisibility check passes) or fixed `sizes` (output pinned → `"output dimensions must be divisible by input dimensions"` at `vs_onnxruntime.cpp:366`). **This is the single go/no-go for the whole feature and must be Milestone 1's first check** — one `flexible_inference` call on a 512×512 clip, look for that exact string.
- Whether the ONNX's `ab` output is in raw CIE units. I inferred it from facefusion's float path; the graph itself could contain a normalisation the Python doesn't show. **Check by rendering one image and reading `PlaneStats` on `ab[0]`** — raw CIE gives min/max in the tens, a normalised export gives 0..1 or ±0.5.
- fp16 safety on this architecture. **Assume unsafe** (the project's measured DAT failure at `:1497-1509` is the same LayerNorm/attention class) and ship fp32.
- Actual VRAM for a ~980 MB fp32 graph at 512² on a 12 GB card with other stages resident.
- The licence status of *facefusion's* re-hosted `ddcolor.onnx` — see §G.

### A.3 Does `IMAGE_TILE=256` / `_image_tile_kw` apply to DDColor?

**No, on three independent grounds, and applying it would be a correctness bug rather than a tuning mistake.**

1. **Mechanically wrong.** `_image_tile_kw(w,h)` (`:1513-1554`) clamps to `min(IMAGE_TILE, w/h)` of the *source*. The clip fed to DDColor is a fixed 512×512 resize, so source dims are irrelevant; the returned string would ask for 4 tiles of a 512² clip.
2. **Semantically wrong — this is the real objection.** DDColor decides colour from *global* scene context: its decoder queries learned colour anchors against the whole-image feature map. A 256 tile sees a quarter of the scene. Two adjacent tiles will independently pick different colour hypotheses for the same garment, sky or skin region, and `overlap=16` cross-fades the **seam**, not the **decision** — you get a patchwork with 16-px gradients between contradictory colourings. It will score *well* on every no-reference metric (more chroma variance reads as richer) while being further from the truth. That is CHARTER F3 exactly.
3. **The VRAM justification does not transfer.** `_image_tile_kw`'s docstring (`:1516-1519`) gives two reasons: pin DML's input shape, and bound VRAM. (a) is satisfied *better* by not tiling — a fixed 512×512 clip is already a pinned shape, and it is the *same* shape for every photo in a library, which is strictly better than 256 tiles plus ragged edge tiles. (b) does not apply: at 512² the activation footprint is fixed and small regardless of source megapixels; the memory cost is the ~1 GB of fp32 weights, which tiling does not reduce by one byte.

**Implementation:** `flexible_inference` defaults `tilesize=None → (clip.width, clip.height)` (`vsmlrt.py:3215-3216`). So the correct call **omits `tilesize` entirely**. Do not reuse `_image_upscale_stage`'s pattern (`:1744-1783`) of string-concatenating `tile_kw` into the call — that idiom is exactly how someone will thread tiling back in by reflex six months from now. Give the colourise stage its own builder that never sees `tile_kw`.

**Model size as a user control, not a constant.** Expose 256 (default, matches facefusion) / 384 / 512. Larger is not automatically better: DDColor was trained at 256, and 512 changes the effective receptive field. Nic should be able to A/B it on a real photo — this is one of the few knobs that plausibly changes the answer to "is it usable?".

### A.4 `_image_mp_guard` and `IMAGE_RAM_FACTOR` for a 2-channel, fixed-resolution stage

**`IMAGE_MODEL_SCALE["ddcolor"] = 1`** (`:1314`). The composed frame after the merge is still W×H. With `scale=1`, `_image_mp_guard` (`:1786-1833`) computes `out_mp = w*h` and is effectively a no-op unless the source alone exceeds `max_mp`.

**That is wrong in the direction that matters.** The colourise stage's cost is not `scale²` on the pixel count; it is a much larger *multiplier on the same pixel count*, plus a large fixed term. Two changes:

**(a) `IMAGE_RAM_FACTOR` must become stage-dependent, and gain a constant term.** Today it is one scalar, 2.3, calibrated on the measured 236 MP render (`:1489-1495`). The colourise chain adds ~5–6 full-resolution GRAYS/RGBS buffers that must coexist (`lin`, `Ylin`, `fy`, `fx`, `fz`, `X`, `Z`, `a_up`, `b_up`, `Rl/Gl/Bl`) on top of the existing ~7 planes. Replace the scalar with:

```
ram_gb ≈ out_mp * 1e6 * 3 * 4 * F / 1e9  +  C
F ≈ 2.3 (base)  → ≈ 5.0–5.5 with colourise on
C ≈ 0 (base)    → ≈ 2.5–3.0 GB with colourise on
```

The constant `C` is the 980 MB ONNX: `common/onnx_utils.cpp:94-128` parses the entire file into a protobuf `ModelProto` (file + proto ≈ 2 GB transient), runs `InferShapes` on it (`:85`), and then ORT builds its own session copy. This is **independent of image size** and must be a constant term, not folded into the multiplier — otherwise a 2 MP snapshot is projected as free when it actually costs 3 GB.

**⚠️ `F ≈ 5.0` and `C ≈ 3.0` are my estimates from counting live buffers, not measurements.** I am flagging this loudly because this project's own history (`CLAUDE.md:121-124`) is that an unmeasured RAM/VRAM claim sat in a docstring for a month and got quoted as fact. Milestone 1 must include a `vspipe` working-set reading on one real ~12 MP photo with colourise on, and the constants get replaced with the measured numbers before anything else is tuned.

**(b) The guard's error text must branch.** Lines `:1829-1832` hard-code *"the GPU only ever sees %dx%d tiles"* with `IMAGE_TILE`. With colourise on, the GPU sees a 512×512 whole frame *and* 256 tiles for the upscaler. The sentence becomes false. Since this string is the only thing standing between the user and a failed render, it has to stay true.

**(c) `_image_mp_guard`'s core contract stays untouched.** Its v0.11.0 comment (`:1793-1798`) — measure the model output, never the target — remains correct and must not be "fixed". Colourise runs *before* upscale, so the guard's `scale` is still the upscaler's, still measured on the intermediate.

**(d) `BATCH_SEC_PER_MP` needs a different shape.** `app.py:117-126` is a pure per-megapixel rate, shipped to the UI at `:613` precisely so the two can't drift. DDColor's cost is **constant per image** (fixed 512² inference), not per megapixel. A batch of 200 phone snaps would be projected at near-zero and take an hour. The contract must become `sec = const[stage] + rate[stage] * mp`, summed over active stages. **This is a UI↔engine contract change, not just a new dict key** — `app.js` reads `batchSecPerMp` and will need the same shape.

---

## B. SwinIR / SCUNet — exactly what changes

Both are native in `vsmlrt.py`: `SCUNetModel` `:1534-1541`, `SCUNet()` `:1545-1610`; `SwinIRModel` `:1616-1644`, `SwinIR()` `:1647-1730`.

### `enhance_core.py`

1. **New `{DEGRADE}` slot** in `VPY_IMAGE_TEMPLATE`, immediately before `{DPIR}` (both are charter stage 2; SCUNet/SwinIR are the general cleaners, DPIR stays for targeted deblock/denoise). Emitted lines:
   - `clip = vsmlrt.SCUNet(clip, model=vsmlrt.SCUNetModel.scunet_color_real_psnr, backend=BE32{TILE})`
   - `clip = vsmlrt.SwinIR(clip, model=vsmlrt.SwinIRModel.colorCAR_DFWB_s126w7_SwinIR_M_jpeg30, backend=BE32{TILE})`

   Model choice is not arbitrary. The charter's stated gap (§0.1) is *"compression/noise artefacts on scanned or web-sourced stills"*. That maps to SwinIR's **colour compression-artefact-removal** family `colorCAR_DFWB_s126w7_SwinIR_M_jpeg10/20/30/40` (`vsmlrt.py:1640-1643`) for web-sourced JPEGs, and the **colour denoise** family `colorDN_DFWB_s128w8_SwinIR_M_noise15/25/50` (`:1637-1639`) for scanner noise. SCUNet's `scunet_color_real_psnr` is the blind real-degradation model and is vsmlrt's own default *"due to the color shift"* in the GAN variant (`:1556`) — take that advice; a colour-shifting cleaner ahead of a colouriser is the worst possible pairing.

2. **Restrict the degrade select to 1× models, as data.** `SwinIRModel` also contains 2×/3×/4×/8× SR models. `_image_mp_guard` reads `IMAGE_MODEL_SCALE[model]` for the *upscale* stage only (`render_image:1904`), so a 4× SwinIR selected as a "cleaner" would be invisible to the guard and blow past `imgMaxMp` unchecked. Encode the allowed set as a dict, not as a comment.

3. **Format preconditions are already met.** SCUNet requires float 16/32 (`:1562-1563`) and RGB for models 0-4 (`:1567-1568`); SwinIR the same (`:1662-1672`, GRAY only for indices 14-16 and 20-23). The clip is RGBS at that point ✔.

4. **Tiling is safe.** Both set `multiple = 1` (`:1580`, `:1681`), so `IMAGE_TILE = 256` has no divisibility problem. Note vsmlrt's own default overlaps differ (SCUNet 64 `:1571-1572`, SwinIR 16 `:1675-1676`); `_image_tile_kw`'s `overlap=16` string is cheaper and fine, but SCUNet at overlap 16 vs 64 is worth one A/B on a seam-prone image.

5. **`IMAGE_FP32_MODELS`** — SwinIR is a Swin transformer (LayerNorm + windowed attention); SCUNet is Swin-Conv. This is precisely the architecture class that produced the measured solid-white fp16 failure on DAT (`:1497-1509`). **Both fp32 until someone renders one and looks at it.** This is what forces the `BE32`/`BE16` split from §A.1.

6. **`_image_looks_flat` (`:1692-1721`) does NOT currently backstop the new stages — corrected.** The claim that it *"runs on the final output regardless of which stage produced it"* is false as written. `render_image:2017-2018` reads `if model != "off" and _image_looks_flat(outfile) is True and _image_looks_flat(path) is False:`, and `model` is `opts["imgModel"]` — **the upscale model**. The backstop is gated on the *upscaler* being active. §H Option 3's **Pass A runs `imgModel = "off"` by construction** (native resolution, scale 1, degradation removal only), so the blank-output backstop is disabled for exactly the pass that writes the master both derivatives are built from. The same hole exists in shipped v0.11.0 for `imgModel=off` + `imgDpir=both`. Fix — one line, in BUILD-PLAN M3: gate on `any_model = (model != "off") or (dpir_mode != "off") or (restore_mode != "off") or bool(opts.get("imgColourise"))`. → `flat-backstop-covers-all-model-stages`.

### `ai_deps.py`

🔴 **CORRECTED 2026-08-02. The original heading read "Weights: probably already installed, but the code cannot currently tell, and that is the real change." The weights are NOT installed, and the section below assumed the wrong models.**

The on-host check this section correctly demanded was run on 1 Aug and returned RED: `%APPDATA%\CometEnhancer\bin\vs\vapoursynth64\plugins\models\` contains `cugan, custom, dpir, liveaction, photo, RealESRGANv2, rife, waifu2x` — **no `scunet/`, no `swinir/`**. Since a fetch must be built either way, the model selection was reopened and **SCUNet is dropped, SwinIR demoted to Tier 2**. The degrade stage now targets the **RealPLKSR trio** (CC-BY-4.0, official single-file ONNX). See `docs/photolab-plan-2026-08-02/PLAN-REVISION-2026-08-02.md` §2.1.

**Two consequences for the code sketch below, which is otherwise still correct:**
1. The `models_path/scunet/…` and `models_path/swinir/…` path derivations are moot for the chosen set. RealPLKSR models are fetched to a new `models/degrade/` subdir as plain single files — **no external-data sidecar**, which is precisely why they were chosen over SCUNet (SCUNet's ONNX is a 3.80 MB graph plus a **73.1 MB companion `.onnx.data`** that the existing one-URL-to-one-file fetch idiom cannot express).
2. `vsmlrt.inference()` is used directly rather than the `vsmlrt.SCUNet` / `vsmlrt.SwinIR` wrappers — the same call the proven image path already makes.

**Everything else in this section stands and is now more important, not less:** `ai_ready()` testing only that `models/` exists, `_step_done()` mapping `"models.7z" → isdir(models)` so an incomplete pack is indistinguishable from a complete one, and the failure surfacing to the user as ffmpeg's *"invalid data on pipe:0"*. `vsmlrt_model_ready(subdir, filename)` is still the fix.

---

_Original section text follows, retained for the reasoning about `ai_ready()` and `_step_done()`:_

`vsmlrt.SCUNet` reads `models_path/scunet/<name>.onnx` (`vsmlrt.py:1600-1604`); `SwinIR` reads `models_path/swinir/<prefix>_<name>.onnx` (`:1700-1726`, note the `006_`/`005_` prefixes and the deliberate index gap at enum value 4 handled by `[model-1]` at `:1702`). `models_path` is overridden to `AI_DIR/vapoursynth64/plugins/models` by `_VPY_PREAMBLE` (`enhance_core.py:656`).

**I could not verify whether the installed `models.7z` contains `scunet/` and `swinir/`** — GitHub's release API and release pages were blocked in this session. This is a one-line on-host check and **must be a Milestone-0 gate**, because:

- `ai_deps.ai_ready()` (`:64-65`) only tests that `models/` *exists*.
- `_step_done()` (`:237-245`) maps `"models.7z" → os.path.isdir(pd/"models")` — so a pack missing swinir/scunet is **indistinguishable from a complete one**, and a re-run will skip the download.
- The failure surfaces inside the `.vpy` as vs-mlrt's `'"<path>" not found'` (`vsmlrt.py:2667-2674`), which reaches the user as ffmpeg's *"invalid data on pipe:0"* — the exact v0.6.3 failure mode `_image_upscale_stage` already guards against at `:1771-1776`.

**Therefore, regardless of the answer:** add `def vsmlrt_model_ready(subdir, filename)` returning `os.path.isfile(models/subdir/filename)`, and mirror `_image_upscale_stage`'s fail-early-with-a-human-message pattern in the degrade stage builder. If the file is absent, fetch it with the existing machinery — `_resolve_asset` (`:68-91`) against vs-mlrt's `external-models` release, `_download` (`:94-108`), `.part`→`os.replace` (`:215`). No new code paths, just a new caller.

**Answer to the direct question:** if the pack contains them, **zero new fetch and zero footprint delta** — this is the cheapest capability in the whole increment and the strongest argument for doing it first. If it doesn't, it's ~70 MB (SCUNet) + ~46 MB (SwinIR-M) via the existing installer.

---

## C. Real-ESRGAN x4plus — delta vs the existing DAT path

**It is another entry in the existing model table, and two things move.**

`vsmlrt`'s own `RealESRGANModel` enum contains **only** anime models — `animevideo_xsx2`, `animevideo_xsx4`, `animevideov3` (`vsmlrt.py:611-627`). **x4plus is not there.** So it takes the raw-ONNX route through `inference()`, identical to the DAT photo models — which is exactly the path `_image_upscale_stage` (`:1750-1759`) already implements.

Delta, concretely:

| Location | Change |
|---|---|
| `ai_deps.PHOTO_MODELS` (`:142-160`) | One new tuple: `(filename, url, min_bytes, label, scale=4)`. `ensure_photo_model` (`:177-217`), `photo_model_path` (`:163-168`), `photo_model_ready` (`:171-174`) all work unchanged — they are already generic over the dict. |
| `enhance_core.IMAGE_MODEL_SCALE` (`:1314`) | `"resrgan": 4` |
| `_image_upscale_stage` (`:1744`) | Add to the `if model in ("photo","scan")` tuple. **One line.** |
| `IMAGE_FP32_MODELS` (`:1510`) | Ship fp32 for milestone 1 (project rule: render one and look at it). RRDB is a plain CNN with no LayerNorm, and the same family already runs fp16 on the video path, so the fp16 A/B is a high-value fast-follow — it halves VRAM and the fp16 ONNX is 36 MB vs 70 MB. |
| `app.BATCH_SEC_PER_MP` (`:125`) | **Must add a key.** It is shipped to the UI at `:613` and consumed for the batch ETA. A missing key silently breaks the projection for every batch using this model. |
| `ui/app.js` | One `<option>` + one description string. |

**Nothing else moves.** No template change, no guard change, no new `.vpy` stage — 4× is an integer scale, 1-in/1-out, dynamic H/W, and `_image_tile_kw`'s 256 tile applies exactly as it does to DAT.

**Sourcing.** A HEAD-verified ONNX exists at `facefusion-assets/models-3.0.0/real_esrgan_x4.onnx` — **69,539,503 B** fp32, or `real_esrgan_x4_fp16.onnx` **36,144,084 B** (both verified live this session, the same `Invoke-WebRequest -Method Head` discipline `ai_deps.py:139-141` already documents). See §G for the licence caveat on re-hosted assets.

---

## D. The provenance layer

### Runtime separation — confirmed against source

**Host app Python** (`app.py`): plain CPython 3.12.10 with pip (`CLAUDE.md:110`; `build.ps1:16` runs `py -m pip install pyinstaller`). PyInstaller bundles its dependencies (`build.ps1:87-93`). **`c2pa` lives here.**

**Embedded VapourSynth Python** (`ai_deps.py:31` `python-3.12.10-embed-amd64.zip`): `_patch_pth` (`:270-296`) only appends `lib\site-packages` and `import site`. No pip, no ensurepip, no numpy. **`c2pa` is not reachable from the `.vpy` and must never be made so.** ✔ Confirmed.

`c2pa-python` **0.37.2**, `MIT OR Apache-2.0`, `>=3.10`, `py3-none-win_amd64.whl` — pure-Python over a bundled Rust `.pyd`. **PyInstaller will not auto-discover the Rust binary**; it needs an explicit `--collect-binaries c2pa` or a hook, and its absence is a runtime `ImportError` in the frozen build only — the classic "works in dev, dead when frozen" trap this project already has one instance of (`CLAUDE.md:114`).

### Where the sidecar is written, and how it survives the existing logic

In `render_image` (`:1836-2035`), **after** the `_image_output_ok` gate (`:1998`) and after the `_image_looks_flat` backstop (`:2017-2027`), **before** the final `probe_image`/progress at `:2029-2031`. Every delete path (`:2006-2010`, `:2019-2022`) is upstream of that point, so a failed render can never leave an orphan sidecar.

**`_unique_path` interaction — the concrete hazard.** `outfile` comes from `_unique_path(...)` at `:1963`, which may rename to `foo [enhanced] (2).png` (`:91-98`). The sidecar must be derived from the **returned** `outfile`, never recomputed from `base`/`out_dir`. And it must be **appended**, not extension-replaced:

```
sidecar = outfile + ".c2pa.json"     # foo [enhanced] (2).png.c2pa.json
```

Replacing the extension (`splitext(outfile)[0] + ".json"`) collides when `foo [enhanced].png` and `foo [enhanced].jpg` exist in the same folder — both map to one `.json`, and `_unique_path`'d independently they desynchronise from their images. Appending is collision-free by construction because `_unique_path` already made `outfile` unique.

**C2PA embedding vs the output guard — ordering.** `c2pa` writes the manifest *into* the image, mutating a file that `_image_output_ok` has already blessed. Sign to `outfile + ".signing.tmp"` then `os.replace` — the identical idiom `ensure_photo_model` already uses at `:215` — then re-run `_image_output_ok`. If signing fails, **keep the unsigned image and the JSON sidecar and warn**; never delete a good render because a signature failed.

**Batch interaction.** `_work_batch` (`app.py:514-592`) calls `fn(p, opts, cb)` once per item and treats any exception as a skip (`:568-578`). Provenance failures must therefore raise nothing — they warn via `callbacks.warn` and the batch continues. `batch-done` (`:590`) should carry a count of unsigned outputs so a 200-photo run doesn't hide 200 silent failures.

### What the sidecar records (schema v1)

```
schema, app_version, created_utc
source: { filename, sha256, width, height, exif_rotation_applied }
                                          # filename only — NEVER the full path (see §G).
                                          # There is NO path-valued field in this schema at all.
                                          # "Load the original this came from" (UX-SPEC R-6)
                                          # resolves BY SHA-256 over the sidecar's own directory
                                          # and settings.json's recent list. See §D.1 below.
stages: [ { index, name, model_file,      # BASENAME ONLY — never the path handed to vs-mlrt,
                                          # which is %APPDATA%-rooted and carries the username,
                                          # once per stage
            model_sha256, model_licence, model_source_url,
            backend, precision, tile, overlap, params{...}, in_dims, out_dims } ]
delivery: { format, bit_depth, dims, target_mode, target_px, resize_kernel }
                                          # outDir NEVER appears here
engine: { vspipe_version, ffmpeg_version, ort_version, vsmlrt_version }
                                          # EXTRACTED VERSION NUMBERS ONLY.
                                          # `vspipe --version` and `ffmpeg -version` emit banners
                                          # containing build paths and --prefix= configure lines,
                                          # which are POSIX-shaped and match no drive-letter regex.
signing_cert_sha256                       # SHA-256 of the per-install self-signed certificate
                                          # (see "Certificate custody" below). Present so that
                                          # artefacts signed on two different machines can be
                                          # reconciled later — the one real cost of per-install keys.
synthesis: { luma_source: "camera_original|restored",
             chroma_source: "generated|camera_original",
             generative_stages: [...],
             notes: ["out-of-gamut linear RGB was clipped per-channel", ...] }
artefact_role: "restoration_master" | "mono_deliverable" | "colour_derivative"
```

`synthesis` is deliberately **structured, not a scalar**. A single "synthetic pixel fraction" for a colourised photo would be either 0% (no luma invented) or 100% (all chroma invented) depending on how you squint — both are misleading. Charter R5 wants reconstructability, and two honest fields deliver it where one dishonest number does not.

### C2PA + IPTC

- **Manifest**: one `c2pa.actions` assertion per pipeline stage, plus `c2pa.hash.data` binding. `digitalSourceType` goes in the action assertion — c2pa-rs supports it natively.
- **Two different IPTC terms, not one.** The mono restoration (SCUNet/SwinIR/DPIR/upscale — no invented semantics) is `algorithmicallyEnhanced`. The colourised derivative (camera luma + generated chroma) is `compositeWithTrainedAlgorithmicMedia`. Applying the composite term to a plain denoise would over-claim and devalue the label. **Verify both against the current IPTC NewsCodes `digitalsourcetype` vocabulary before shipping** — the vocabulary has changed before.
- **Do not add exiftool.** The app has ffmpeg only, and ffmpeg cannot reliably write XMP to PNG/TIFF. The C2PA manifest carries the term natively; the sidecar carries the human-readable copy. That covers both audiences with zero new binaries.
- **Self-signed certificate.** The manifest is *valid* and cryptographically binds the claim to the pixels — it is genuinely tamper-evident. It is *untrusted*: Verify will show "signature is not from a known certificate list". For a family archive that is exactly the right trade (no CA, no cost, no expiry surprise), but **the UI must say it in those words**. A user who believes they have a trusted provenance chain and doesn't is worse off than one with no manifest at all. The two required strings are now in `UX-SPEC.md` §7.9 verbatim — *"Not issued by a public certificate authority, so other tools will show \"unknown signer\""* and the `· self-signed` dot title — and `prov-untrusted-copy-present` fails if either is removed from `ui/` or from the spec. Before that amendment the words "self-signed", "unknown signer" and "certificate authority" appeared nowhere in the UX spec's 998 lines.

- **Certificate custody — where the key lives, who makes it, and what protects it.** This section previously discussed the certificate's *trust* and never its *custody*, which meant M7 shipped signing with a certificate it never said existed (`SECURITY-AUDIT.md` PR-4).
  - **Generated per install, on first provenance write.** Not bundled by the installer. A shipped installer key would mean anyone with the installer can mint manifests that verify **identically to Nic's**, while the UI claims provenance — which is worse than no manifest.
  - **Location:** `%APPDATA%\CometEnhancer\c2pa\`, with an ACL restricted to the current user.
  - **Validity: 10 years.** A family archive outliving its own signing certificate is a worse failure mode than a long-lived certificate.
  - **Never in the source tree.** `*.key`, `*.pem`, `*.p12` and `*.pfx` are in `.gitignore` **and** in the gitleaks path. A PEM in a repository intended to stay open-source-able is the single most-detected secret class in existence.
  - **Its SHA-256 is recorded in the sidecar as `signing_cert_sha256`** (see the schema above), which is what makes multi-machine reconciliation possible.
  - → `prov-key-not-in-tree`, `prov-key-per-install`.

- **The `Builder` must be configured, not trusted to default safely.** `c2pa`'s `Builder` derives ingredient metadata from the source file — including a `title` (which is the filename) and optionally a thumbnail — unless told otherwise. The basename-only and no-path constraints above apply to the **builder call**, not only to the JSON writer; otherwise the sidecar is clean and the embedded manifest, which is the one that travels, is not. → `prov-manifest-bytes-audited`.

- **EXIF and GPS are dropped today by accident, and the absence is now asserted.** Output pixels leave `vspipe` as a bare `y4m` on a pipe and ffmpeg encodes from `pipe:0`, so ffmpeg receives no input container metadata at all — every output loses EXIF, GPS, camera serial and original timestamps. That is a real privacy win and it is entirely accidental. "Preserve the original EXIF in the restored file" is an obviously reasonable archival request, and the first person to implement it would silently start attaching the GPS coordinates of the family home to every shared artefact. → `prov-no-exif-passthrough`.

#### D.1 — Resolving "Load the original this came from" without storing a path

The sidecar records `source.filename` and `source.sha256`. The refusal's button (UX-SPEC R-6) is offered **only when a file whose SHA-256 equals `source.sha256` is found** by searching (a) the sidecar's own directory, then (b) the `recent` list in `settings.json`. If nothing matches, the refusal says so — which UX-SPEC §1 Flow E already required. **This is not a compromise for privacy's sake; it is better behaviour**: a content-hash lookup survives the user moving or copying the archive, and a stored absolute path does not. If a local path index is ever genuinely wanted for convenience, it belongs in `%APPDATA%\CometEnhancer\` keyed by output SHA-256, where it never travels with the image — never in the sidecar, which sits beside the artefact most likely to be shared. → `sidecar-resolves-original-by-hash`.

#### D.2 — The GPL process boundary, as a hard constraint

vs-mlrt is **GPL-3.0**. The only thing keeping it out of this app is that it is loaded by `vspipe.exe` — a separate process, fed a `.vpy` and a pipe — which is the FSF's own "pipes, sockets and command-line arguments" test. **Two things break the boundary and both are one refactor away:** importing `vsmlrt` or `vapoursynth` into the **host** Python, and shipping vs-mlrt binaries in the installer rather than fetching them at runtime. The provenance layer creates the first temptation, because the host Python is where `c2pa` lives and the schema above wants `stages[].model_sha256`. **Model hashes come from the `PINS` table** (BUILD-PLAN M0-C), never from a host-side import. → `lic-gpl-process-boundary`.

---

## E. The one genuinely open backend question

### Recommendation: stay on ORT-DirectML for this increment. Not a hedge — here is why, and here is what would change my mind.

**Five reasons, four of them verified from source this session:**

1. **`Backend.TRT_RTX` with `fp16=True` cannot run.** `vsmlrt.py:2438-2444` calls `convert_model`, which at `:1962-1965` does `import onnx` and `from onnxconverter_common.float16 import convert_float_to_float16` **inside the embedded Python** — which has no pip and no numpy (`ai_deps.py:31`, `_patch_pth :270-296`). So TRT_RTX-fp16 requires shipping pre-converted fp16 ONNX. For DDColor that means shipping a **derived ~490 MB artefact whose SHA-256 matches nothing published** — which directly undermines the provenance layer this increment exists to build. And `fp16=False` throws away the reason to switch.
2. **`TRT_RTX.supports_onnx_serialization = False`** (`vsmlrt.py:301`). Engine files on disk, per-GPU, per-shape, built on first run (minutes, and `CLAUDE.md:133` already flags that this reads as a hang). Mitigating factor: the image path *always* tiles at a fixed 256 (`IMAGE_TILE`, `:1487`), so the shape set is small. But DDColor at 512 and each of SwinIR/SCUNet/RESRGAN adds another engine.
3. **Switching *loses* an operator class.** TensorRT has no `DFT` kernel; DirectML has it at opset 20+. Nothing in this increment needs DFT — but it forecloses the FFT-based deconvolution/deblur restorers that are the natural next tier, which is the opposite of the reason `CLAUDE.md:47` reprioritised TRT ("the gateway to neural restoration").
4. **~2 GB of new install, breaching guardrail metric 2 on its own.** The installed bundle is `vsmlrt-windows-x64-generic-gpu` (`ai_deps.py:35`). TRT_RTX needs the CUDA bundle plus `vsmlrt-cuda/tensorrt_rtx` (`vsmlrt.py:55`) and the `core.trt_rtx` plugin. CHARTER §0.2 caps the installed delta at 1.1 GB of ONNX weights.
5. **The feature freeze does not bite.** ORT-DML 1.24.4 is frozen at opset 20 — and **every model in this increment is opset ≤ 17** (DDColor 15, DAT 17, SwinIR/SCUNet older). Verified: DML 1.24.4 (2026-03-17) vs core 1.28.0 (2026-07-25) on PyPI.

### Revisit trigger — a checkable predicate, not "when it feels slow"

Revisit when **any one** of these is true:

- **(a)** A model the project wants is exported at **opset > 20**, or fails ORT-DML session creation with an unsupported-operator error. (Testable in one `vspipe` run.)
- **(b)** Measured end-to-end wall-clock for degrade + colourise + 4× on a real 12 MP photo exceeds **6 minutes**. That is the point at which a 200-photo overnight batch (200 × 6 min = 20 h) stops fitting in a night, which is the only performance threshold that changes Nic's behaviour.
- **(c)** `onnxruntime-directml` publishes **no release for 12 months** (nothing after ~2027-03-17), or Microsoft formally EOLs the DirectML EP in favour of Windows ML.

**On trigger, the migration is specified now so it isn't re-litigated:** `Backend.TRT_RTX` with **pre-converted fp16 ONNX produced by a host-side build step** (host Python has pip → `onnx` 1.22.0 cp312 win_amd64 + `onnxconverter_common`), with the derived file's SHA-256 published into the sidecar schema as a `derived_from` field alongside the upstream hash. That keeps §D honest through the transition.

---

## F. Data / migration strategy

### `settings.json`

`app.py:30` / `load_settings :151-156` / `save_settings :159-165`. It is a **schemaless dict read entirely through `.get()` with defaults**; `load_settings` returns `{}` on any parse failure; `env_info` reads `s.get("ui", {})` and `s.get("profiles", {})` (`:616-617`); and `render_image` supplies every default itself (`:1869-1891`, all `opts.get(...) or <default>`).

**Consequence: adding keys requires no migration and no version bump.** New keys — `imgRestore`, `imgColourise`, `imgColourSize`, `imgColourBlend`, `imgProvenance`, `imgKeepMaster` — all default to off/native. **An existing `settings.json` therefore produces byte-identical v0.11.0 behaviour**, which is a checkable claim and should be a `checks.json` entry, not a promise.

**The one real hazard:** `save_ui_settings` (`:662-666`) does `s["ui"] = ui` — a **whole-object replace** from JavaScript. Any key the UI doesn't know is silently dropped on the next save. Two implications: (i) a v0.12 → v0.11 downgrade *erases* the new keys (harmless — engine defaults apply); (ii) **no engine default may ever live in `settings.json`.** That is already true; keep it true, and write it down.

### `comet-profiles.json`

`_profiles_to_file` / `_profiles_from_file` (`:168-179`), `export_profiles` (`:688-701`), `import_profiles` (`:703-721`). The reader already tolerates both `{"cometEnhancerProfiles": {...}}` and a bare map, and import is `profs.update(inc)` — **no schema version, no validation of the opts payload.**

- **v0.11 profile → v0.12:** lacks the new keys → engine defaults → correct.
- **v0.12 profile → v0.11:** carries unknown keys → `render_image` reads only named keys → correct, **but silently degraded**. A profile named "Restore + colourise" applied on v0.11 does nothing and says nothing. That is the actual compat bug, and it's a *user-facing* one.
- **Fix, backwards-compatible:** add `"schema": 2` at the export's top level and have `_profiles_from_file` **warn, never fail**, on an unknown schema. Old builds ignore the extra key (the reader already does); new builds can tell the user *"this profile was saved by a newer version; some settings were ignored."*

### Existing saved profiles

**Untouched. No migration step, no rollback step, no data loss, in either direction.** State it plainly in the release note — this is the kind of thing users worry about and nobody tells them.

### The genuinely new data layer: sidecars

Sidecars are the only new persistent artefact. They live **beside the output image**, not in `%APPDATA%` — deliberately, so they survive the user moving or copying the photo. Give the schema an explicit `"schema": 1` and a documented rule that **any future reader must preserve unknown fields on rewrite**. Backup/restore is whatever backs up the photos; `settings.json` and `comet-profiles.json` remain under `core.DATA_DIR` (`enhance_core.py:27`) as today.

### Rollback per milestone

Every milestone in this increment is **additive behind an off-by-default flag**. Rollback = set the flag off (or reinstall the previous exe); no data is transformed, no file is rewritten in place, and the preservation master is never written to (charter §0, R5). There is no migration to reverse.

---

## G. Compliance note

### NZ Privacy Act 2020

Family photographs of identifiable people **are personal information** under s 7, and some (health conditions, ethnicity, religious dress) are sensitive in practice even though NZ has no formal "special category".

**What applies now:** the IPPs bind an "agency", and **s 27 excludes an individual's personal or domestic affairs**. Nic restoring his own family archive on his own machine is squarely inside that exception. The IPPs do not bind this use.

**What "local-only and offline" does buy:** IPP 12 (cross-border disclosure) is not engaged — nothing leaves the machine. IPP 5 (storage security) reduces to OS-level file permissions. There is no notifiable-privacy-breach exposure via a cloud processor because there is no cloud processor.

**What it does *not* buy — four things, each with a design consequence:**

1. **The domestic exception evaporates on first commercial or third-party use.** The charter explicitly keeps the public-release option alive (§0.1). So the *product* must not be architected on the assumption — which is another argument for the sidecar and C2PA discipline being built now rather than retrofitted.
2. **The app is not actually offline.** `ai_deps._download` (`:94-108`) and `_resolve_asset` (`:68-91`) make outbound calls to `api.github.com` and release hosts on first use of *every* model, with `UA = "CometEnhancer/0.3"` (`:28`). That discloses **usage**, not photo content — but it is the only egress and it should be documented and explicitly consented at install, not discovered.
3. **`enhancer.log` records full file paths.** `core.log` is called with source and output paths throughout (`render_image:1979`, `:2032`; `_work_batch:550`, `:574`). Paths *are* personal information — names of people and events live in filenames and folder names. The log is local, but `CLAUDE.md:44` actively instructs the user to send `enhancer.log` on failure. **Recommend a path-redaction toggle, or at minimum a warning at the point of asking for the log.**
4. **C2PA manifests are embedded in the delivered file and travel with it.** Therefore: **never put the source path, the machine name, the username, or `outDir` in the manifest** — filename and SHA-256 only. This is a hard constraint on §D's schema, and it is why `source.filename` above is explicitly not `source.path`.

**Retention/logging decision:** no analytics, no telemetry, no crash reporting. `enhancer.log` is the only log; it is local, append-only and user-deletable. Do not add anything that phones home — it would convert a domestic-affairs use into something that needs an actual privacy statement.

### Licence ceiling (CHARTER §0.1 — Tier-1 only: CC-BY-4.0, BSD-3, Apache-2.0, MIT)

| Model | Claimed | Assessment |
|---|---|---|
| DDColor | Apache-2.0 (code + author-rehosted weights) | **Audit the asset we actually fetch.** The ONNX at `facefusion/facefusion-assets/models-3.0.0/ddcolor.onnx` (980,103,562 B, verified live) is a *third-party re-host*. FaceFusion's own repository licence is not Apache-2.0 and carries use restrictions; the *asset's* licence should be DDColor's, but that must be established, not assumed. **This is exactly the kind of thing that passes a grep gate and fails an audit**, which is the failure mode CHARTER F2 exists to catch. Clean alternative: export from the upstream Apache-2.0 weights ourselves. Same question applies to `real_esrgan_x4.onnx` (69,539,503 B) from the same host. |
| SwinIR | Apache-2.0 (JingyunLiang/SwinIR) | Weights come from vs-mlrt's own pack — already installed, already accepted. Confirm the pack's own licence manifest. |
| SCUNet | Apache-2.0 (cszn/SCUNet) | Same. Confirm. |
| Real-ESRGAN x4plus | BSD-3-Clause (xinntao) | Clean at source; sourcing caveat above. |
| **`2xLiveActionV1_SPAN`** | **CC-BY-NC-SA — already shipping** | Existing debt, named in CHARTER F2. The grep gate must match `LIVEACTION_URL` (`ai_deps.py:114`), the string `2xLiveActionV1_SPAN` (`:116`, `:123`) and `ensure_liveaction_model` (`:119`). NC applies to *use*, so runtime download does not cure it. |
| Restoration-pack plugins | MVTools / DeScratch / DotKill / RemoveDirt (`ai_deps.py:402-407`) | **GPL-family, not Tier-1.** They are fetched at runtime and never distributed, so the app is not a derivative work — the same reasoning that already justified shipping them in v0.8.0. But a public release must say so explicitly, and this is the precedent that makes runtime-fetching akarin acceptable *if* §A.2's decision is ever revisited. |

---

## H. Architecture options

### Option 1 — "All stages in one `.vpy`"

Add `{DEGRADE}` and `{COLOURISE}` slots to `VPY_IMAGE_TEMPLATE`; one `vspipe | ffmpeg` per photo, exactly as today.

- **Effort:** small. `render_image`'s signature and `_work_batch`'s per-item contract are untouched.
- **Kills it:** every model session is co-resident in one process — DDColor's ~1 GB of fp32 weights plus the upscaler plus ~9 full-resolution float buffers from the Lab chain, all live at once. `IMAGE_RAM_FACTOR` goes from 2.3 to an estimated 5+ **and** gains a ~3 GB constant, and the guard's projection has to model both. And there is nothing to look at: if the colour is wrong you cannot tell whether the cleaner or the colouriser did it.

### Option 2 — "Every stage its own vspipe pass, PNG/TIFF between"

Three or four separate `render_image`-shaped renders, each writing an intermediate.

- **Best on RAM and failure isolation.** Each pass peaks at one stage; DDColor's protobuf load is created and freed in its own process.
- **Kills it:** every hop round-trips through `YUV444P16 → y4m → ffmpeg → 16-bit file → BestSource → RGBS`. The project *measured* that this is bit-exact **only** with the exact 709/limited pinning on both ends (`:1464-1469`) — three hops is three chances to break the one thing that took a day to get right. Worse, every hop re-runs `_image_rotation` (`:1368-1397`) and `_image_rotate_vf` (`:1400-1416`), so the EXIF transpose is applied **three times** unless explicitly suppressed on intermediates — an EXIF-rotated portrait comes out sideways again, which is the exact bug `CLAUDE.md:119` records as already fixed. Plus three passes through `_unique_path`, `_image_output_ok` and `_image_looks_flat` with three chances to delete a good intermediate.

### Option 3 — "Two artefacts, restoration master on disk" ← **RECOMMENDED**

Split at the **charter's own artefact boundary** (R5: *"colourisation ships as a clearly separate interpretive artefact alongside the mono restoration"*), not at every stage:

```
Pass A  source → {DEGRADE} + {DPIR}          at NATIVE resolution, 1× scale
                 → 16-bit TIFF "restoration master"
Pass B  master → {UPSCALE} → {RESIZE}        → mono deliverable
Pass B' master → {COLOURISE} → {UPSCALE} → {RESIZE}  → colour deliverable [colour]
```

- **One quantisation hop**, at native resolution, **before any generative stage**. **Corrected: the hop is not "into lossless 16-bit RGB".** It is RGBS float → **YUV444P16 limited (709)** → RGB48 — two matrix conversions and a studio-swing squeeze, because the only pipe out of `vspipe` in this codebase is `-c y4m` and **y4m has no RGB representation**. 16-bit limited range holds 56,064 of 65,536 luma codes and 57,344 chroma codes, a representable-volume ratio of `(219/255)·(224/255)² ≈ 0.663`, so **the map is not injective and bit-exactness at 16 bits is arithmetically impossible** — roughly a third of RGB48 codes collide by pigeonhole. Error is ≤ 1–2 LSB at 16 bits, which is photographically irrelevant, but `PSNR = ∞` is not achievable. The measured PSNR ∞ at `enhance_core.py:1464-1469` was an **8-bit** round trip: 8 bits of headroom inside a 16-bit limited container, which is exactly why it was exact. The correct assertions are `max |Δ| ≤ 2 LSB16` / `PSNR ≥ 96 dB` at 16 bits, plus a preserved 8-bit exactness check. → `master-roundtrip-bounded-16bit`, `master-roundtrip-bitexact-8bit`.
- **The master's bit depth follows the PIPELINE, not the source.** `_image_out_args` emits `rgb48le` only when `_image_is_deep(path)` — a property of the *source file* — and that rule, correct for deliverables, would write an **8-bit** master for every 8-bit JPEG, quantising the cleaner's float output before DDColor and the 4× upscale read it. → `master-depth-independent-of-source`.
- **Can BestSource open the master at all?** Not established. CLAUDE.md v0.10.0 records only PNG→RGB24 and JPEG→YUV420P8, with **no `imwri`**. This is now M0 probe B6 (`probe-bestsource-opens-16bit-tiff`) rather than a discovery at M6, and its red branch is BUILD-PLAN **OD-2** — a 16-bit PNG master (`rgb48be`, already the app's deep default and already proven through BestSource) retires the question entirely.
- **The master is the thing Nic can look at.** He can judge the cleaner independently of the colouriser. Given CHARTER F1 (validation gate deferred four times) and F3 (silent degradation that scores *better* on NR metrics), producing a lookable-at intermediate is not a nicety — it is the mitigation.
- **DDColor's ~1 GB session is confined to Pass B'** and never co-resident with the upscaler.
- **Colourise still runs before upscale** (R3 satisfied) because Pass B' reads the *native-resolution* master.
- **`render_image` stays the tested unit.** A thin `render_photo_pipeline()` calls it 2–3 times with different stage sets. `_work_batch` (`app.py:514-592`) calls the orchestrator instead of `render_image`, and its "one bad file must not kill the run" contract (`:568-578`) is preserved verbatim — the orchestrator raises, the batch skips.
- EXIF transpose fires once, on the final delivery only; the master is stored in raw orientation with the rotation recorded in the sidecar (R1: transforms are declared, not re-detected).

### Comparison matrix

| Dimension | Opt 1 — one .vpy | Opt 2 — per-stage passes | **Opt 3 — master + derivatives** |
|---|---|---|---|
| **Correctness vs pipeline contract** (R1–R5) | 4/5 — order enforced, but no separate mono artefact (R5 partial) | 2/5 — triple EXIF transpose, 3× colour-convention risk | **5/5** — R2/R3 order, R5 two-artefact split is native, R1 transform recorded once |
| **VRAM/RAM at 12 GB** | 2/5 — all sessions + ~9 float buffers co-resident; F≈5 + 3 GB const | **5/5** — one stage per process | **4/5** — colourise isolated from upscale; peak ≈ today's + native-res Lab chain |
| **Failure isolation** | 1/5 — any stage kills the render, no partial result | **5/5** | **4/5** — a failed colourise still leaves master + mono deliverable |
| **Debuggability** | 1/5 — nothing to inspect | **5/5** | **4/5** — the one intermediate that answers the one question |
| **Disturbance to proven v0.10/v0.11 path** | **5/5** — pure template insertion | 1/5 — rewrites the output/guard/rotation contract 3× | **3/5** — template insertion + a thin orchestrator above an unchanged `render_image` |
| **Footprint delta** | equal | equal | equal (masters are opt-in, user-deletable) |
| **Total** | 13 | 18 | **20** |

### Pick: **Option 3.**

Because the charter's own R5 already demands two artefacts, Option 3 gets that for free instead of bolting it on; because the ~1 GB DDColor session and the 4× upscale never need to be resident at the same time on a 12 GB card; and — decisively — because CHARTER F1's four-times-deferred validation gate and F3's "scores better while being further from the truth" are both attacked by the same thing: **an intermediate on disk that Nic can look at.** Option 1 is cheaper to build and blind; Option 2 is observable but re-opens three bugs this project has already paid to fix.

---

## Buy these decisions now

1. **Backend:** ORT-DirectML, `Backend.ORT_DML`, two objects (`BE32` fp32 / `BE16` fp16). Revisit trigger in §E.
2. **Colour maths:** `std.Expr` in the `.vpy`, with zimg doing sRGB↔linear and both luma matrices. No akarin, no fmtconv, no ffmpeg Lab, no ONNX surgery.
3. **DDColor invocation:** `vsmlrt.flexible_inference`, `input_name="input"` (the default — never `None`), **no `tilesize`**, fixed 256/384/512 square input, fp32.
4. **Pipeline shape:** restoration master (native res, 16-bit TIFF) → mono deliverable and colour deliverable as separate renders.
5. **Data layer:** additive keys in `settings.json` (no migration), `"schema": 2` in `comet-profiles.json` with warn-don't-fail, sidecar `<outfile>.c2pa.json` at `"schema": 1`.
6. **Provenance:** `c2pa-python` 0.37.2 in the **host** Python only, PyInstaller `--collect-binaries c2pa`, self-signed cert with the untrusted state stated in the UI, two distinct IPTC `digitalSourceType` terms.
7. **Milestone-0 gates, before any other work:** (a) does `models/scunet` + `models/swinir` exist in the installed pack; (b) does a 512² DDColor `flexible_inference` session create without `"output dimensions must be divisible by input dimensions"`; (c) is DDColor's `ab` output in raw CIE units (`PlaneStats`); (d) does the `std.Expr` chain reproduce a known colour chart within tolerance against host-Python ground truth; (e) the F2 licence grep, extended to `ddcolor`/`facefusion-assets`.

## Things I assumed rather than read

- DDColor's internal `Resize` semantics and therefore whether `specifyShape`'s shape inference yields output H/W == input H/W. **Highest-risk unknown; gates the feature.**
- Whether the installed `models.7z` contains `scunet/` and `swinir/` — GitHub release listing was blocked this session.
- The `ab` output range (inferred from facefusion's float `cvtColor` path, not from the graph).
- `IMAGE_RAM_FACTOR ≈ 5.0` and the `≈ 3 GB` ONNX-load constant — estimated by counting live buffers, **not measured**.
- fp16 unsafety for DDColor/SwinIR/SCUNet — inferred by architecture class from the project's measured DAT failure.
- TensorRT's lack of a `DFT` kernel — taken from the parent's brief, not independently verified.
- Licence status of the *re-hosted* facefusion ONNX assets, and of SCUNet's repository licence.
- `ui/app.js` — I did not read it; the `batchSecPerMp` contract change in §A.4 and the model-select additions in §B/§C will need it checked.
<usage>subagent_tokens: 203876
tool_uses: 47
duration_ms: 1022279</usage>