# RT-2 — Architecture & correctness red team

**Date:** 1 August 2026 · **Lens:** architecture and correctness · **Mode:** adversarial review of a Plan-only deliverable
**Read in full from disk:** `CHARTER.md`, `analysis/01-architecture/ARCHITECTURE.md`, `analysis/01-architecture/STACK-DECISION.md`, `analysis/03-plan/BUILD-PLAN.md` (all 1,275 lines), `checks.json` (76 checks), and the v0.11.0 source at `/mnt/user-data/uploads/App Development/comet-enhancer/` — `core/enhance_core.py` (2,035 lines), `core/ai_deps.py` (483), `app.py` (926), `ui/app.js` (1,340), `ui/app.css`, `ui/index.html`, `CLAUDE.md`.

Everything numeric below was **recomputed**, not eyeballed. Where a design decision survived the attack I say so and move on — §0 lists those first so the rest is not read as a blanket condemnation.

---

## §0 What is correct and should not be touched

These were attacked and held. Recorded so they are not re-litigated by the next reviewer.

### 0.1 The L\* cancellation is algebraically exact

Forward: `fy = f(Y/Yn)`, `L = 116·fy − 16`. Inverse: `fy' = (L+16)/116 = (116·f(Y/Yn) − 16 + 16)/116 ≡ f(Y/Yn)`, and `Y = Yn·finv(fy)`. With OpenCV's `Yn = 1.0`, `f(Y/Yn) = f(Y)` and the Y channel of linear XYZ is the Y term of the inverse matrix verbatim. **L genuinely never needs to be computed.**

I implemented both the plan's chain and a full OpenCV-equivalent forward-then-inverse (`L = 116·f(Y) − 16` → `fy = (L+16)/116` → …) and compared over grey inputs 0.02…0.99 × `a,b ∈ {0, ±5, ±10, ±25, ±30, ±40, ±50, ±60}`:

```
worst |plan − opencv| = 2.22e-16   (float64 epsilon)
```

The claim is sound. This is the one simplification the whole `std.Expr` choice rests on and it is correct.

### 0.2 All five constants, the white point, and the matrix are correct

| Constant in ARCHITECTURE §A.2 | Exact value | Recomputed | Verdict |
|---|---|---|---|
| `0.008856` | δ³ = (6/29)³ | 0.008856451679 | ✔ |
| `7.787` | 1/(3δ²) = 841/108 | 7.787037037 | ✔ |
| `0.137931` | 4/29 | 0.137931034 | ✔ |
| `0.2068966` | δ = 6/29 | 0.206896552 | ✔ |
| `0.1284186` | 3δ² = 108/841 | 0.128418549 | ✔ (OpenCV uses `1/7.787 = 0.12841916`; Δ = 6e-7) |
| `Xn 0.950456 / Yn 1 / Zn 1.088754` | row sums of OpenCV `sRGB2XYZ_D65` | 0.950456 / 1.000000 / 1.088754 | ✔ self-consistent |
| XYZ→linear sRGB 3×3 | standard sRGB D65 inverse (Lindbloom) | matches to all 7 digits | ✔ |

The one provenance wrinkle — the plan uses zimg's **rounded** 709 luma (0.2126/0.7152/0.0722) where OpenCV uses the exact sRGB Y row (0.212671/0.715160/0.072169), and the Lindbloom XYZ→RGB matrix where OpenCV uses its own slightly different one — was quantified over the same sweep:

```
worst sRGB delta from coefficient/matrix provenance mismatch = 3.5e-05
                                                             = 0.01 of an 8-bit LSB
checks.json colour tolerance (colour-expr-matches-groundtruth) = 0.004 = 1.02 LSB
```

**1 % of the tolerance budget. Not a problem. Do not "fix" it.**

### 0.3 `matrix_s="170m"` does reproduce `cv2.COLOR_BGR2GRAY`

SMPTE 170M is Kr = 0.299, Kb = 0.114 → Y = 0.299R + 0.587G + 0.114B, which is exactly `cv2.COLOR_BGR2GRAY`'s weighting, and `range_s="full"` suppresses the studio-swing offset. ✔ The instruction "do not improve it to 709" is correct and load-bearing.

### 0.4 OpenCV float32 `cvtColor` really is in true CIE units

Confirmed against OpenCV's documented conversion table: the ×255/100 luma scale and the +128 chroma offset apply to **CV_8U only**; `CV_32F` leaves L, a, b as-is. ✔

### 0.5 facefusion's `RGB2LAB → (L,0,0) → LAB2RGB` really is an identity on a neutral image

For any neutral triple `(g,g,g)`: `X = Xn·lin(g)`, `Y = lin(g)`, `Z = Zn·lin(g)` ⇒ `fx = f(X/Xn) = f(lin(g)) = fy` and `fz = f(Z/Zn) = fy` ⇒ `a = 500(fx − fy) = 0`, `b = 200(fy − fz) = 0`. So the model input really is grey-replicated-to-three-channels, and RGB-vs-BGR order really is moot. ✔ The architect's reading of `prepare_temp_frame` is right.

### 0.6 Three of the four `a_up`/`b_up` worries do not apply

- **Chroma-location offset:** does not apply. zimg applies a chroma shift only to *subsampled chroma planes*; a GRAYS clip is treated as luma with no subsampling, so no `_ChromaLocation` half-pel offset is introduced. ✔
- **Clamping:** zimg does not clamp float output. ✔
- **Bilinear on an upscale is a convex combination** (non-negative weights summing to 1), so the output is bounded by `[min(input), max(input)]` — signed a\*/b\* cannot be pushed out of range or truncated at zero. ✔ And doing a and b as two separate `resize.Bilinear` calls is mathematically identical to facefusion's single 2-channel `cv2.resize`. ✔

The fourth — **range assumption** — is a real hazard. See **A-6**.

### 0.7 R3 holds in every resolution branch

`{RESIZE}` always follows `{UPSCALE}` in `VPY_IMAGE_TEMPLATE` (`enhance_core.py:1478-1480`, verified byte-exact against the stated 1470-1483 region), and `_image_target_dims` (`:1625`) returns `None` whenever the requested long edge ≥ the model output, so **no target-resolution choice can move a resize ahead of the colourise stage**. Pass B′ reads the native-resolution master. R3 is satisfied structurally, not by convention. ✔

### 0.8 The `IMG_MP_GUARD` diagnosis is exactly right

`IMG_MP_GUARD` is referenced at `ui/app.js:539,547,548` and declared nowhere in `app.js`, `index.html` or `app.css` (grepped all three). `&&` short-circuits, so the `ReferenceError` needs `guardModel && f.mp` first — `IMG_4X_MODELS = ["photo","scan"]` at `:284` and `photo` is the default, so any readable-`mp` file trips it. M2's fix (hoist `const limit = imgMaxMp()`, handle `limit === 0`, replace the literal `× 16` with `IMG_MODEL_SCALE[...]²`) is correct and complete. ✔

### 0.9 Line citations are mostly accurate

Every load-bearing citation I spot-checked resolves: `VPY_IMAGE_TEMPLATE:1470-1483` (exact), `IMAGE_TILE:1487`, `IMAGE_RAM_FACTOR:1495`, `IMAGE_FP32_MODELS:1510`, `_image_tile_kw:1513`, `IMAGE_MODEL_SCALE:1314`, `_image_resize_stage:1653`, `_image_looks_flat:1692`, `_image_output_ok:1724`, `_image_upscale_stage:1744`, `_image_mp_guard:1786`, `render_image:1836`, `_unique_path:91`, `ai_deps.AI_DIR:26`, `UA:28`, `_resolve_asset:68`, `_download:94`, `os.replace:215`, `_step_done:237`, `_patch_pth:270`, `restoration_ready:410`, `install_restoration_pack:448`, `app.py:30/32/151/159/168/173/308/514/603/613/662/688/703`, `app.js:284-286/528/539/547/548/1242`, `index.html:33/294/402/413`. **The regions were read.** Drift and one materially wrong citation are recorded as **D-6**.

---

## §1 CRITICAL

---

### C-1 — The "16-bit TIFF restoration master" is an **8-bit** TIFF for every 8-bit source, and `master-tiff-16bit` cannot go green

**Mechanism.** `_image_out_args(fmt, quality, deep)` (`enhance_core.py:1673-1691`):

```python
if fmt == "tiff":
    pf = "rgb48le" if deep else "rgb24"          # TIFF is little-endian by convention
    return ["-c:v", "tiff", "-pix_fmt", pf], "TIFF " + pf
```

`deep` is `_image_is_deep(path)` (`:1419-1440`) — **a property of the source file**, deliberately so: *"Bit depth follows the SOURCE… An 8-bit JPEG upscaled by a model trained on 8-bit data gains no real tonal information from a 16-bit container."* Called at `render_image:1965`.

Option 3's own justification says *"the source is an 8-bit JPEG in nearly every real case."* That sentence is exactly what makes `deep = False`, which makes `pf = "rgb24"`.

**BUILD-PLAN M6's file list** (`§1` table and `§2 M6`) names `render_photo_pipeline`, `_image_mp_guard:1786-1833`, `IMAGE_RAM_FACTOR:1495`, `app.py`, `ui/app.js`. It does **not** name `_image_out_args` or `_image_is_deep`. Nothing in the plan overrides the source-follows-depth rule for the master.

**Concrete failure.** Nic restores `Nana-1932.jpg` (8-bit JPEG). Pass A runs SCUNet at native resolution and writes `Nana-1932 [master].tiff` as **rgb24**. The cleaner's float output — the whole reason for a master — is quantised to 8 bits *before* DDColor and *before* the 4× upscale read it. Both derivatives are built on an 8-bit intermediate, which is strictly worse than Option 1's all-float graph on the axis Option 3 was chosen for. `master-tiff-16bit` (`"a 16-bit RGB TIFF"`) exits non-zero, M6 stalls, and the documented failure branch ("do not ship Option 3, fall back to Option 1") fires for the wrong reason.

**Fix.** The master's depth is a function of the *pipeline*, not the source. Add an explicit override to `render_image`'s opts — `_forceDeep: True` — consumed at `:1965`:

```python
deep = bool(opts.get("_forceDeep")) or _image_is_deep(path)
out_args, out_label = _image_out_args(fmt, quality, deep)
```

and set it in `render_photo_pipeline` for Pass A only. Deliverables keep the existing source-follows-depth rule. Add `_image_out_args`/`_image_is_deep`/`render_image:1965` to M6's file list.

```json
{
  "id": "master-depth-independent-of-source",
  "claim": "The restoration master is written rgb48le even when the SOURCE is 8-bit - the master's depth follows the pipeline, not _image_is_deep(source). Regression against _image_out_args' source-follows-depth rule, which is correct for DELIVERABLES only.",
  "cmd": "python3 tools/checks/master_depth.py --source tools/fixtures/8bit-jpeg.jpg --expect-pix-fmt rgb48le",
  "expect_exit": 0,
  "timeout_s": 1800,
  "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
}
```

---

### C-2 — `master-roundtrip-bitexact --require inf` is **arithmetically unsatisfiable** at 16 bits, and its failure branch kills the accepted architecture

**Mechanism.** The only pipe out of `vspipe` in this codebase is `-c y4m` (`render_image:1985`). **y4m has no RGB representation** — the yuv4mpegpipe muxer carries mono/420/422/444 only. So the template's terminal line is fixed:

```python
clip = core.resize.Bicubic(clip, format=vs.YUV444P16, matrix_s="709", range_s="limited")
```
`enhance_core.py:1481` — **limited** range, pinned deliberately because y4m carries no matrix/range tag.

16-bit limited range uses Y ∈ [4096, 60160] (56,064 codes of 65,536) and C ∈ [4096, 61440] (57,344 codes). The representable volume ratio is `(219/255)·(224/255)² ≈ 0.663`. A 16-bit RGB → limited YUV444P16 → 16-bit RGB round trip therefore **cannot be injective**: ~1/3 of RGB48 codes collide by pigeonhole. Error is ≤ 1–2 LSB at 16 bits (photographically irrelevant), but `PSNR = ∞` is impossible.

The measured `PSNR ∞` recorded at `enhance_core.py:1464-1469` and in CLAUDE.md v0.10.0 was an **8-bit** round trip — 8 bits of headroom inside a 16-bit limited container, which is exactly why it was exact.

**Concrete failure.** The moment C-1 is fixed and the master is genuinely rgb48le, `master-roundtrip-bitexact` goes red **permanently**. M6's documented failure branch (`BUILD-PLAN:351`) is: *"If the master TIFF round-trip is not bit-exact, **do not ship Option 3** — fall back to Option 1… record it as a deviation from the accepted architecture."* So Option 3 — scored 20 vs 18 vs 13, and chosen for the debuggability that attacks CHARTER F1 and F3 — gets abandoned because a check written for the 8-bit case was applied to the 16-bit case. **C-1 and C-2 are mutually exclusive as written: fixing either one fails the other.**

**Fix.** Two changes, both small.

1. Restate the check as a **bounded-error** claim, not a bit-exactness claim: at 16 bits the correct assertion is `max |Δ| ≤ 2 LSB16` and `PSNR ≥ 96 dB`, which is ~8 bits better than the 8-bit deliverable and unambiguously "lossless enough". Keep a *separate* 8-bit-source bit-exactness check, which is the thing that was actually measured and is the thing that would regress if someone touched the 709/limited pinning.
2. Fix ARCHITECTURE §H Option 3's prose: the hop is **not** "into lossless 16-bit RGB". It is RGBS float → YUV444P16 limited (709) → RGB48. Two matrix conversions and a studio-swing squeeze. Saying so costs nothing and stops the next reviewer re-deriving this.

```json
{
  "id": "master-roundtrip-bounded-16bit",
  "claim": "RGBS -> YUV444P16 709/limited -> rgb48le TIFF -> BestSource -> RGBS differs by at most 2 LSB at 16 bits (PSNR >= 96 dB). Bit-exactness is IMPOSSIBLE here - limited-range 16-bit YUV holds 56064/65536 luma codes, so the map is not injective. The measured PSNR-inf at enhance_core.py:1464-1469 was an 8-bit round trip.",
  "cmd": "python3 tools/checks/roundtrip_psnr.py --depth 16 --max-lsb 2 --min-psnr 96",
  "expect_exit": 0,
  "timeout_s": 1800,
  "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
},
{
  "id": "master-roundtrip-bitexact-8bit",
  "claim": "For an 8-bit source the source -> master -> re-read round trip is still bit-exact (PSNR inf) with the 709/limited pinning on both ends - the property v0.10.0 measured and the regression guard for anyone who touches enhance_core.py:1481 or the ffmpeg scale=in_color_matrix pairing.",
  "cmd": "python3 tools/checks/roundtrip_psnr.py --depth 8 --require inf",
  "expect_exit": 0,
  "timeout_s": 1800,
  "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
}
```

---

### C-3 — Nobody has established that BestSource can open a TIFF at all, and there is no M0 probe for it

**Mechanism.** Option 3 requires `core.bs.VideoSource(r"<master>.tiff")` to work — Pass B and Pass B′ both re-enter `render_image`, whose first `.vpy` line is BestSource (`enhance_core.py:1471`). The project's only recorded statement about BestSource and stills is CLAUDE.md v0.10.0:

> BestSource opens stills (PNG→RGB24, JPEG→YUV420P8; **no `imwri`**).

PNG and JPEG. Not TIFF. `imwri` — the VapourSynth plugin that *would* have been the obvious TIFF reader — is explicitly absent. ARCHITECTURE never asks the question; STACK-DECISION's "Unverified and gating" list has six items and this is not one of them; `checks.json` has 76 checks and none of them opens a TIFF before M6.

M0-B probes five unknowns, three of which (B2 models-present, B3 ab-range, B5 fp16) the plan itself classifies as **not fatal**. The one unknown that voids the *recommended architecture* is not probed.

**Concrete failure.** ~28 h of dependent work (M3 → M4 → M5 → M6 orchestrator) lands before anyone runs BestSource against a TIFF. If it cannot index a single-frame TIFF, or if it hands back a format the `if clip.format.color_family == vs.RGB` branch does not cover, Option 3 is void at M6 — after the two most expensive milestones in the plan have been built on it. This is a structurally identical mistake to B1: an unverified single point of failure gating a large body of downstream work. B1 got a probe because someone thought about it; this one did not.

**Assessment of likelihood.** BestSource is a libavformat/libavcodec source; ffmpeg's TIFF decoder handles rgb48le with uncompressed/LZW/deflate/packbits, and the `image2` demuxer handles single frames — so it will *probably* work. "Probably" is precisely the standard this project has been burned by four times.

**Fix.** Promote it to an M0 probe alongside B1. It costs one `.vpy` and ~30 s: write a 16-bit TIFF with the app's own `_image_out_args` args, open it with BestSource, print `format.name`, `color_family` and `PlaneStats`.

```json
{
  "id": "probe-bestsource-opens-16bit-tiff",
  "claim": "GO/NO-GO FOR OPTION 3. core.bs.VideoSource opens a 16-bit rgb48le TIFF written by the app's own ffmpeg args, reports color_family RGB so the template's RGB branch is taken, and PlaneStats on the decoded frame are finite and non-flat. CLAUDE.md v0.10.0 records only PNG->RGB24 and JPEG->YUV420P8, and there is no imwri.",
  "cmd": "python3 tools/probes/bestsource_tiff.py --write-16bit --expect-family RGB",
  "expect_exit": 0,
  "timeout_s": 900,
  "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen", "gating"]
}
```

If it comes back red, Option 3 is void and the branch is the same shape as M5's: fall back to Option 1, or write the master as 16-bit **PNG** (`rgb48be`, already the app's default deep path and already proven to round-trip through BestSource) and accept the larger file. That second option is cheap and should probably be the default anyway — see D-5.

---

### C-4 — EXIF rotation fires **zero** times, not once, and `exif-rotation-applied-once` will not catch it

**Mechanism.** `_image_rotation(path)` (`enhance_core.py:1368-1397`) reads the rotation from **the file it is given**, via ffprobe `side_data=rotation`. Its docstring is unambiguous: *"BestSource does NOT apply the rotation… Without correcting it here, every EXIF-rotated photo comes out sideways."* `render_image` calls it at `:1911` on its own `path` argument and applies it through ffmpeg's `transpose` at `:1978-1981`.

BUILD-PLAN M6 specifies **suppression only**:

> `render_image`'s `opts` gains `_stages` … and `_suppressRotation` for the master.
> **EXIF transpose fires once.** `_image_rotation` and `_image_rotate_vf` run on **delivery only**; the master is stored in raw orientation with the rotation recorded in the sidecar.

But Pass B and Pass B′ call `render_image(master_tiff, …)`. `_image_rotation(master.tiff)` returns **0** — ffmpeg's TIFF encoder writes no rotation side data, and the master was deliberately written in raw orientation. So `rot = 0`, `_image_rotate_vf(0)` returns `""`, and no transpose is emitted on the delivery pass either.

There is **no mechanism specified anywhere in the plan to inject the source's rotation into Pass B/B′.** Suppression is specified; injection is not.

**Concrete failure.** Every EXIF-rotated portrait photo — and CLAUDE.md:119 records that *both* real camera JPEGs tested carried `rotation=-90`, *"so this is the common case, not an edge case"* — is delivered sideways. This is the literal bug CLAUDE.md:119 records as fixed, reintroduced by the milestone whose own check is named `exif-rotation-applied-once`.

Worse: the check as claimed (*"An EXIF-rotated portrait source produces a correctly oriented deliverable, and the master is stored in raw orientation"*) **would** catch it — but only if it is written to assert the *deliverable's* dimensions against the *display* orientation, and the plan's phrasing invites a weaker implementation that only asserts the transpose appears once in the two ffmpeg command lines. In the failure mode above it appears **zero** times, which a naive "not more than once" implementation passes.

**Fix.** Add `_forceRotation: int` to `render_image`'s opts, consumed at `:1911`:

```python
rot = opts.get("_forceRotation")
rot = _image_rotation(path) if rot is None else int(rot)
```

`render_photo_pipeline` reads the rotation once from the **original source**, passes `_forceRotation=0` to Pass A and `_forceRotation=<rot>` to Passes B/B′, and records it in the sidecar as R1 requires. Note this also fixes `raw_w, raw_h` at `:1912-1913` and therefore `_image_tile_kw`, which is currently transposed for the same reason.

```json
{
  "id": "exif-rotation-applied-exactly-once-end-to-end",
  "claim": "An EXIF rotation=-90 portrait JPEG produces a deliverable whose PROBED display dimensions are portrait (h > w) and a master whose dimensions are landscape (raw orientation). Asserts the transpose fired exactly once across the whole pipeline - zero times is the live failure mode, because _image_rotation reads EXIF from its argument and the master TIFF carries none.",
  "cmd": "python3 tools/checks/exif_once.py --fixture tools/fixtures/portrait-rot270.jpg --expect-master landscape --expect-delivery portrait",
  "expect_exit": 0,
  "timeout_s": 1800,
  "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
}
```

---

## §2 MAJOR

---

### A-1 — The `1e-8 max` NaN guard is a **no-op**, and it guards the wrong operand

**Mechanism.** ARCHITECTURE §A.2 trap 1 states the mitigation as *"hence `x x * x *` for the cube and `1e-8 max` before the cube root."* The expression as published is:

```
fy = Expr(Ylin, "x 1e-8 max 0.008856 > x 0.3333333 pow x 7.787 * 0.137931 + ?")
```

In RPN, `x 1e-8 max` is consumed by the `>` comparison. The cube-root arm's operand is the **bare `x`**. And the clamp does nothing even where it sits, because `1e-8 < 0.008856`:

```
x = -0.01      max-guarded cond = False   plain cond = False   cbrt operand = -0.01
x = -1e-09     max-guarded cond = False   plain cond = False   cbrt operand = -1e-09
x =  0         max-guarded cond = False   plain cond = False   cbrt operand =  0
x =  0.008856  max-guarded cond = False   plain cond = False   cbrt operand =  0.008856
x =  0.01      max-guarded cond = True    plain cond = True    cbrt operand =  0.01
```

`max(x, 1e-8) > 0.008856 ⟺ x > 0.008856` for all real x. **The guard is identically a no-op and the operand it was meant to protect is unprotected.**

**Concrete failure.** `Ylin` comes from `resize.Bicubic(lin, format=GRAYS, matrix_s="709")` and `lin` from a Bicubic transfer conversion. Bicubic (Catmull-Rom, VapourSynth's `b=0, c=0.5` default) has negative lobes, so linear-light ringing at a hard black edge produces `Ylin < 0` routinely. `std.Expr`'s `pow` is `exp(y·log(x))`; `log(negative)` is NaN. Both `?` arms are evaluated (the doc is right about that), so a NaN is computed on every negative-`Ylin` lane.

Whether the NaN survives depends on the select implementation — `blendvps`/`vblendvps` discards the unselected lane, so on the SSE4.1/AVX2 JIT path it is silently benign; on the C++ fallback path it is also benign. **The bug is therefore not that it always breaks — it is that the stated mitigation does not exist, so the design's own safety argument is false and any change to the select codegen turns it into black patches.** That is a worse position than either "guarded" or "known unguarded".

**Fix.** Move the clamp onto the operand and leave the condition on raw `x`:

```
fy = Expr(Ylin, "x 0.008856 > x 1e-8 max 0.3333333 pow x 7.787 * 0.137931 + ?")
                 ^^^^^^^^^^^^^^^^^^  condition on raw x (correct, unchanged semantics)
                                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^  clamped cube root
```

Note the cube arms in `X` and `Z` are already correct — `x x * x *` never touches `pow` — so this is the only `pow` in the chain and the only place the fix is needed.

```json
{
  "id": "colour-cbrt-operand-is-clamped",
  "claim": "In the emitted fy expression the 1e-8 clamp is applied to the POW OPERAND, not to the comparison operand. 'x 1e-8 max 0.008856 >' is identically equal to 'x 0.008856 >' because 1e-8 < 0.008856, so the published form clamps nothing and leaves pow(negative, 1/3) exposed on Bicubic ringing.",
  "cmd": "python3 tools/checks/colour_cbrt_clamp.py --emitted-expr fy",
  "expect_exit": 0,
  "tags": ["milestone:M5", "behaviour", "rung:data"]
},
{
  "id": "colour-chain-survives-negative-ylin",
  "claim": "The Lab chain run on a clip deliberately containing negative linear-light Y (hard black/white edge through a Bicubic transfer conversion) produces a finite, non-NaN output. Regression guard for the pow-on-negative-base trap on a real input rather than a synthetic one.",
  "cmd": "python3 tools/checks/colour_negative_y.py",
  "expect_exit": 0,
  "timeout_s": 900,
  "tags": ["milestone:M5", "behaviour", "host:windows", "rung:dev-frozen"]
}
```

---

### A-2 — `colour-no-nan-planes` **cannot detect NaN**

**Mechanism.** The check's claim: *"PlaneStats on every intermediate of the Lab chain is finite for a real photo — proving the pow-on-negative-base trap is handled."* BUILD-PLAN M5 trap 1 says *"NaN propagates to a non-finite `PlaneStatsMax`."*

It does not. `PlaneStatsMin`/`PlaneStatsMax` are comparison reductions (`if (v > max) max = v`). **Every comparison against NaN is false**, so a NaN never becomes the max or the min. A plane that is 40 % NaN reports a perfectly finite min and max drawn from the non-NaN lanes.

`PlaneStatsAverage` is a **sum**, and `anything + NaN = NaN`, so it does propagate.

**Concrete failure.** M5's most important safety check is a no-op. It goes green on a graph riddled with NaN. Combined with A-1 (the guard that does not guard), the two mechanisms that are supposed to catch "it renders black patches" both fail closed-eyed, and the failure is silent by construction — which is exactly the class of bug the plan says it is defending against.

**Fix.** Assert on `PlaneStatsAverage` and, better, add an explicit NaN mask. In `std.Expr`, `x x !=` is 1 exactly where `x` is NaN (IEEE-754: NaN ≠ NaN), so `Expr([p], "x x != 1 0 ?").std.PlaneStats()` gives a NaN *fraction* directly.

```json
{
  "id": "colour-no-nan-planes",
  "claim": "Every intermediate of the Lab chain has PlaneStatsAverage finite AND a NaN-mask fraction of exactly 0. PlaneStatsMin/Max CANNOT detect NaN - they are comparison reductions and every comparison against NaN is false, so a NaN never becomes the min or the max. The mask is Expr(p, 'x x != 1 0 ?') which is 1 exactly where p is NaN.",
  "cmd": "python3 tools/checks/colour_nan.py --mode nan-mask --require-fraction 0",
  "expect_exit": 0,
  "timeout_s": 900,
  "tags": ["milestone:M5", "behaviour", "host:windows", "rung:dev-frozen"]
}
```

---

### A-3 — R5 is enforced by a **widget**, five milestones after the engine can violate it, and a saved profile walks straight past it

**Mechanism.** The template keeps `{DEGRADE}` and `{DPIR}` as **two separate slots** (ARCHITECTURE §A.1; BUILD-PLAN M3). M3 states: *"New `imgRestore` opt parsed alongside `imgDpir` at `:1867-1871`."* Both are live keys on the same `opts` dict. `render_image` contains no mutual-exclusion assertion — I read `:1869-1892` and there is none.

The only enforcement in the entire plan is `ui-damage-repair-single-select`, an **M8 DOM assertion** that `#opt-img-dpir` is gone. Between M3 and M8 the engine can emit SCUNet **and** SwinIR-CAR **and** DPIR-deblock **and** DPIR-denoise into one graph — four models deciding one perceptual attribute. UX-SPEC:217 states the design intent plainly: *"it is R5 enforced by the widget."*

A widget is not a contract boundary. Three routes go around it:

1. **Saved profiles.** `import_profiles` (`app.py:703-721`) is `profs.update(inc)` with **no validation of the opts payload** — ARCHITECTURE §F says so itself. A profile authored on M3–M7 carrying both `imgDpir: "both"` and `imgRestore: "scunet"`, or hand-edited, or merged from two exports, applies both.
2. **`settings.json`.** `save_ui_settings` (`app.py:662-666`) does `s["ui"] = ui` — a whole-object replace — so once M8 drops the DPIR control the key disappears from `ui`. But a blob written *before* M8, restored from backup, or edited by hand still carries it.
3. **`render_image` is a public callable.** `_work_batch` calls it, M0's harness calls it, M6's orchestrator calls it. None of them goes through the DOM.

**Concrete failure.** A "Restore + colourise" profile saved during the M3–M7 window runs DPIR-denoise then SCUNet then DDColor. Two denoisers in series over the same pixels smooth the grain the colouriser needs for texture, the output scores *higher* on TOPIQ/MUSIQ (smoother, more chroma variance), and nothing anywhere says a word. **That is CHARTER F3, and R5 exists specifically to prevent it.** There is no check in the 76 that would fire.

**Fix.** Enforce in `render_image`, where every route converges:

```python
if restore_mode != "off" and dpir_mode != "off":
    raise RuntimeError(
        "Two stage-2 repair models are selected (%s and DPIR %s). Contract R5: exactly one "
        "model decides each perceptual attribute. Pick one under Damage repair." 
        % (restore_mode, dpir_mode))
```

Raise, do not warn-and-drop — silently dropping one is the same silent degradation in a different coat. Move this into **M3**, not M8: the engine gains the capability in M3, so it must gain the constraint in M3.

```json
{
  "id": "r5-one-stage2-model-enforced-in-engine",
  "claim": "render_image RAISES when both imgRestore and imgDpir are non-off - contract R5 enforced at the engine boundary, not at the widget. A saved profile, an imported profile (import_profiles is profs.update with no validation, app.py:703-721), a restored settings.json or a direct render_image call all bypass the M8 single-select.",
  "cmd": "python3 tools/checks/r5_single_stage2.py --opts imgRestore=scunet,imgDpir=both --expect-raise",
  "expect_exit": 0,
  "tags": ["milestone:M3", "behaviour", "rung:data"]
},
{
  "id": "r5-no-two-generative-slots-in-emitted-vpy",
  "claim": "For every combination of imgRestore x imgDpir x imgColourise the emitted .vpy contains at most one stage-2 model call. Closes the class at the artefact rather than at the two option parsers.",
  "cmd": "python3 tools/checks/vpy_stage2_cardinality.py --sweep",
  "expect_exit": 0,
  "tags": ["milestone:M3", "milestone:M5", "behaviour", "rung:data"]
}
```

---

### A-4 — `_image_looks_flat` does **not** backstop the new stages, contrary to ARCHITECTURE §B.6

**Mechanism.** ARCHITECTURE §B.6: *"`_image_looks_flat` (`:1692-1721`) **already backstops** the fp16-white failure mode for the new stages at no cost, because it runs on the final output regardless of which stage produced it."*

The source (`render_image:2017-2018`):

```python
if model != "off" and _image_looks_flat(outfile) is True \
        and _image_looks_flat(path) is False:
```

`model` is `opts["imgModel"]` — **the upscale model**, not the degrade or colourise model. The backstop is gated on the upscaler being active.

**Concrete failure.** Option 3's **Pass A runs `imgModel = "off"` by construction** — it is defined as native resolution, scale 1, degradation removal only. So the blank-output backstop is disabled for exactly the pass that writes the master that both derivatives are built from. If SCUNet or SwinIR returns solid white (the plan's own stated reason for shipping them fp32 is that this architecture class *does* do that), Pass A writes a white master, `_image_output_ok` passes (right dimensions, plausible file, rc=0), Pass B upscales white, Pass B′ colourises white, and three artefacts plus two sidecars are produced from nothing. The same hole exists in the shipped app today for anyone selecting `imgModel=off` + `imgDpir=both`.

**Fix.** One line. The condition should be "any model ran", not "the upscaler ran":

```python
any_model = (model != "off") or (dpir_mode != "off") or (restore_mode != "off") \
            or bool(opts.get("imgColourise"))
if any_model and _image_looks_flat(outfile) is True and _image_looks_flat(path) is False:
```

Correct ARCHITECTURE §B.6, which currently gives M3 a free pass on a check it does not have.

```json
{
  "id": "flat-backstop-covers-all-model-stages",
  "claim": "_image_looks_flat fires when ANY neural stage ran, not only when the upscale model is non-off. render_image:2017 currently gates on `model != \"off\"`, so Option 3's Pass A (imgModel=off by construction) writes an unchecked master. Asserted by rendering with a stage forced to emit a constant plane.",
  "cmd": "python3 tools/checks/flat_backstop_scope.py --stage degrade --model off --expect-raise",
  "expect_exit": 0,
  "timeout_s": 1200,
  "tags": ["milestone:M3", "milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
}
```

---

### A-5 — `resize.Bilinear(greyRGB, S, S)` is **not** `cv2.resize` on a downscale, and the comment says it is

**Mechanism.** ARCHITECTURE §A.2 annotates the model-input line `# == cv2.resize default`.

- **OpenCV `INTER_LINEAR`** samples a fixed 2×2 neighbourhood regardless of the scale ratio. On a downscale it does no low-pass filtering at all — this is precisely why `INTER_AREA` exists and why OpenCV's own docs recommend it for shrinking.
- **zimg (VapourSynth `resize.Bilinear`)** is a proper resampler: for a downscale it widens the triangle kernel by `max(1, 1/scale)`, so it low-passes to the destination Nyquist.

At a typical 12 MP source → 512² the ratio is ~7×. OpenCV takes 2 taps out of every ~7 source pixels; zimg averages ~14. **The two produce visibly different images**, with entirely different high-frequency content.

**Concrete failure.** Two, and the second is the expensive one.

1. The plan's correctness argument for the whole input path is bit-level fidelity to facefusion's `prepare_temp_frame` — and the same paragraph forbids "improving" `matrix_s="170m"` to 709 *because it would change the model's input distribution*. The very next line changes the model's input distribution far more than a luma-coefficient swap would, while asserting it does not. (Anti-aliased input is probably *better* for a colouriser — that is not the point. The point is that the claim is false and the reasoning is inconsistent with itself.)
2. If `tools/probes/lab_groundtruth.py` or `tools/checks/lab_chain.py` builds its host reference with `cv2.resize` — which is the obvious thing to do given the plan's own framing — the reference and the `.vpy` will disagree for a reason that has nothing to do with the Lab maths. Debugging that inside a `std.Expr` chain, where every failure mode is silent, is exactly how M5's fat right tail gets fat.

**Fix.** Two lines of documentation and one line of test design.
- Change the comment to `# zimg anti-aliases the downscale; cv2.resize INTER_LINEAR does not. Deliberate deviation from facefusion — see RT-2 A-5.` Record it in the sidecar's `synthesis.notes`.
- Ensure the ground truth is generated **from the same greyscale 512² clip the .vpy produces**, not from an independently OpenCV-resized copy — i.e. isolate the colour maths from the resampler, which M5's own "DDColor bypassed and a known `ab` injected" order of operations already implies but does not state.

```json
{
  "id": "colour-groundtruth-isolates-resampler",
  "claim": "lab_chain.py compares the .vpy Lab chain against the host reference using an IDENTICAL input plane (dumped from the .vpy, not independently resized in OpenCV). zimg's Bilinear anti-aliases a downscale and cv2.resize INTER_LINEAR does not, so an independently resized reference would fail for a resampling reason and be misdiagnosed as a colour-maths bug.",
  "cmd": "python3 tools/checks/lab_chain.py --input-from-vpy --reference tools/probes/out/lab_groundtruth.json --tol 0.004",
  "expect_exit": 0,
  "timeout_s": 900,
  "tags": ["milestone:M5", "behaviour", "host:windows", "rung:dev-frozen", "gating"]
}
```

---

### A-6 — The `ab` clips need a frame-props pin, and `colour-transfer-props-pinned` does not cover them

This is the honest answer to the brief's question 2. The resize itself is safe (§0.6); the **props** are not.

**Mechanism.** Three facts compose badly.

1. VapourSynth's `resize` derives `range_in` from the `_ColorRange` frame prop; absent a prop it falls back to `range_in_s`; absent that, the default for **GRAY and YUV is limited**. (RGB is always full.) A GRAYS clip is treated as *luma*, not chroma — so any range remap that does occur is the luma one, `(x − 16/255)·255/219`, applied to signed a\*/b\*.
2. `flexible_inference` extracts its extra outputs via `clip.std.PropToClip` (`vsmlrt.py:3195`). The props on those frames are inherited from the RGBS parent, i.e. plausibly `_Matrix = 0` (RGB) and `_ColorRange = 0` (full). **`_Matrix = 0` on a GRAY clip is not a valid combination** and zimg may reject it outright ("no path between colorspaces"), or silently ignore it, depending on version — the plan does not know which, and neither do I.
3. The project's own documented lesson (`enhance_core.py:1446-1449`) is that **frame props take precedence over the `_in` arguments**. The plan applies that lesson to `_Transfer` and stops there.

**Concrete failure.** The sibling lines in the same emitted block carry `range_s="full"` (`grey`, `Ylin`). The single most likely thing a developer does when the `a_up` line behaves oddly, or when someone tidies the block for consistency, is add `range_s="full"` to it. That applies a limited→full expansion to signed CIE a\*/b\*:

```
a' = 1.164·a − 0.0731
```

— a ~16 % saturation boost plus a small achromatic-point shift, i.e. a **hue rotation on every colourised photo**. It renders beautifully. Nothing throws. No check in the 76 would fire: `colour-expr-matches-groundtruth` injects a known `ab` *after* the model and would not exercise the `PropToClip` path, and `colour-transfer-props-pinned` is scoped to `_Transfer` on transfer conversions.

**Fix.** Strip the props before touching the ab clips, and pin both ends of the resize explicitly:

```
ab0 = ab[0].std.RemoveFrameProps(["_Matrix","_ColorRange","_Transfer","_Primaries","_ChromaLocation"])
a_up = core.resize.Bilinear(ab0, W, H, range_in_s="full", range_s="full")
```

`RemoveFrameProps` is a core function — no new plugin. Extend `colour-transfer-props-pinned` to cover `_Matrix` and `_ColorRange` on the `ab` path, and add a numeric check that survives a props change.

```json
{
  "id": "colour-ab-props-stripped-and-range-pinned",
  "claim": "Both flexible_inference outputs have _Matrix, _ColorRange, _Transfer, _Primaries and _ChromaLocation removed before resize, and the a_up/b_up resize calls pin range_in_s and range_s to the SAME value. zimg defaults GRAY to LIMITED range absent a _ColorRange prop, and a limited->full remap on signed CIE a*/b* is a silent 1.164x saturation boost plus a hue shift.",
  "cmd": "python3 tools/checks/colour_ab_props.py",
  "expect_exit": 0,
  "tags": ["milestone:M5", "behaviour", "rung:data"]
},
{
  "id": "colour-ab-upsample-preserves-signed-values",
  "claim": "Injecting a known signed ab pattern (values spanning -110..110) at 512x512 and upsampling to full resolution preserves the plane min/mean/max to within bilinear tolerance and does NOT rescale or offset them. Numeric guard that survives any future frame-prop change, unlike a source grep.",
  "cmd": "python3 tools/checks/colour_ab_signed_roundtrip.py --inject-range -110 110 --tol 1e-3",
  "expect_exit": 0,
  "timeout_s": 900,
  "tags": ["milestone:M5", "behaviour", "host:windows", "rung:dev-frozen"]
}
```

---

### A-7 — `ui-refusal-offers-resolve-to-controls` and `sidecar-no-absolute-paths` are mutually exclusive

**Mechanism.** Two acceptance criteria in the same plan require opposite things.

- UX-SPEC:158 (Flow E, refusal R-6): *"The refusal offers **Load the original this came from** — a real button, **because the sidecar names the source path** and holds its SHA-256."*
- BUILD-PLAN §3.3: R-6 *"renders its `Load the original this came from` offer **only when the sidecar names a path that exists on disk**."*
- ARCHITECTURE §D and §G, and `checks.json`: `sidecar-no-absolute-paths` — *"Neither the sidecar JSON nor the embedded C2PA manifest contains a drive letter, a `\Users\` segment, a UNC prefix, a machine name or `outDir` — only filename and SHA-256."* The sidecar schema comment is explicit: `# filename ONLY — never the full path`.

A path that "exists on disk" and can be resolved by a button is, on Windows, a drive letter or a UNC prefix.

**Concrete failure.** M7 and M8 cannot both go green. Whoever hits it first will "fix" it by relaxing the privacy check — the path of least resistance — and the NZ Privacy Act constraint that ARCHITECTURE §G derives over three paragraphs (manifests travel with the delivered file; family filenames and folder names *are* personal information) evaporates in a one-line tolerance change nobody reviews.

**Fix.** They are separable because they concern **different artefacts**. The C2PA manifest is embedded and travels; the sidecar sits beside the file and does not. So:

- **C2PA manifest:** filename + SHA-256 only. Non-negotiable, unchanged.
- **Sidecar JSON:** may carry `source.path_hint` — a path — because it is local and inert. But make the refusal resolve on **SHA-256 first**: the button is offered when a file with the recorded SHA-256 is found (search the recorded folder, then the current folder, then recent), and the path is a hint, not the mechanism. That is strictly better UX anyway — it survives the user moving the archive, which a stored absolute path does not.
- Split the check in two.

```json
{
  "id": "c2pa-manifest-no-absolute-paths",
  "claim": "The EMBEDDED C2PA manifest contains no drive letter, \\Users\\ segment, UNC prefix, machine name, username or outDir - filename and SHA-256 only. Manifests travel with the delivered file (ARCHITECTURE section G, NZ Privacy Act 2020).",
  "cmd": "python3 tools/checks/sidecar_privacy.py --scope manifest",
  "expect_exit": 0,
  "tags": ["milestone:M7", "security", "privacy", "behaviour"]
},
{
  "id": "sidecar-path-hint-is-local-only-and-sha-resolved",
  "claim": "The sidecar may carry source.path_hint (it is local and inert, unlike the embedded manifest), but refusal R-6 resolves its 'Load the original' offer by SHA-256 match, not by the stored path - so the offer survives the user moving the archive and the manifest stays path-free. Resolves the contradiction between ui-refusal-offers-resolve-to-controls and c2pa-manifest-no-absolute-paths.",
  "cmd": "python3 tools/checks/refusal_r6_sha_resolve.py --move-source",
  "expect_exit": 0,
  "tags": ["milestone:M7", "milestone:M8", "behaviour", "privacy", "rung:data"]
}
```

---

### A-8 — The RAM model is **cosmetic** in the code it targets, is the wrong shape, and blocks a milestone for it

Three separate defects, taken together because they compound.

**(a) `IMAGE_RAM_FACTOR` does not gate anything.** `_image_mp_guard` (`enhance_core.py:1786-1834`) reads:

```python
out_mp = (w * h * scale * scale) / 1e6
if max_mp and out_mp > max_mp:
    ...
    ram_gb = out_mp * 1e6 * 3 * 4 * IMAGE_RAM_FACTOR / 1e9
    raise RuntimeError("That would be a %.0f megapixel image ... Expect roughly %.1f GB ...")
```

`ram_gb` is computed **inside the refusal branch** and used **only in the error string**. The refusal test is `out_mp > max_mp` and nothing else. So the entire F/C exercise, as the plan specifies it, changes one sentence in a message the user only sees when they have *already* been refused on a megapixel count. Yet `probe-image-ram-constants` is an 1800-second host probe, `ram-constants-are-measured` is an M6 exit gate, and BUILD-PLAN B4 declares it *"blocking for M6."* **The single most expensive probe in M0 gates the most expensive milestone in the plan, to fix a number in a string.** Either make it load-bearing or reprice it — the plan does neither, and it does not appear to have noticed.

**(b) `F·mp + C` adds two peaks that occur at different times.** ARCHITECTURE §A.4(a) derives C from `common/onnx_utils.cpp:94-128`: *"parses the entire file into a protobuf `ModelProto` (file + proto ≈ 2 GB transient), runs `InferShapes`, and then ORT builds its own session copy."* That ~2 GB transient happens at **session create**, before frame 0 is pulled. The full-resolution Lab chain peaks **during** frame 0. `peak(a ∪ b) = max(peak a, peak b)` when they are disjoint in time, not `peak a + peak b`. The only genuinely co-resident part is the ~1 GB fp32 ORT session copy.

Correct shape:

```
ram_gb ≈ max( C_transient ,  F·out_mp·12/1e9 + C_resident )
C_transient ≈ 2.0–2.5 GB (protobuf parse, session create only)
C_resident  ≈ 1.0–1.3 GB (ORT fp32 weights, live for the whole render)
```

At 236 MP the plan's form gives 14.2 + 3.0 = **17.2 GB**; the corrected form gives max(2.5, 14.2 + 1.2) = **15.4 GB** — 12 % lower. At 2 MP the plan gives 3.1 GB and the corrected form gives 2.5 GB. Not catastrophic, but the shape is wrong for a reason that is stated in the plan's own paragraph and not carried into the formula.

**(c) The buffer count that produces F ≈ 5.0 assumes VapourSynth holds everything, and it may hold either more or less.** The counted set is `lin`(3 planes), `Ylin`, `fy`, `fx`, `fz`, `X`, `Z`, `a_up`, `b_up`, `Rl`, `Gl`, `Bl`, the merged RGB(3), plus the existing source RGBS(3) ≈ 20 plane-equivalents ≈ 6.7 RGBS frames — which is *above* the estimated 5.0 if everything is held. But VapourSynth R76's frame model is pull-based with internal caching, and for a **single-frame** render there is no cross-frame reuse to cache. Within the frame the graph is a DAG (`fy` feeds both `fx` and `fz`; `Ylin` feeds `fy` and all three of `Rl/Gl/Bl`), so the engine either caches those nodes (memory ≈ the count) or recomputes them (memory lower, CPU higher). **Nobody can predict which from a buffer count, which is why the plan is right to demand a measurement.** My objection is not to the measurement — it is that (a) makes the measurement's *consequence* almost nil, and (b) makes its *form* wrong before the number is even plugged in.

**Consequence of getting it wrong in each direction** — the brief asks, and the plan does not say:

| | Too conservative | Too loose |
|---|---|---|
| **If cosmetic (as specified today)** | The refusal message over-states RAM. Nic raises Size limit anyway, render succeeds. **Cost: a slightly alarming sentence.** | Message under-states RAM. Nic raises the limit, the render still succeeds because RAM was never the binding constraint. **Cost: nil.** |
| **If load-bearing (as B4's failure branch implies: "colourise-on is refused by the guard")** | Renders that succeed today are refused. On a 31.7 GB machine, F = 5.0 + C = 3.0 refuses at ~200 MP where the measured 236 MP render **succeeded** (6.4 GB peak). A capability regression, in an app whose guard has already once refused things for an unmeasured reason. | The render OOMs mid-way. Recoverable: `_work_batch` treats it as a skip, one photo lost from a 200-photo run. |

**Too conservative is the worse failure**, and the plan's own history (`CLAUDE.md:121`: the guard *"blamed the wrong resource for a month, and its fear was measured false"*, and the 236 MP render *"SUCCEEDED"*) says so. Also worth noting: the sampler that produced **138.9 GB of free RAM on a 31.7 GB machine** is still in the codebase and is still broken; the probe must read `vspipe`'s working set directly, as B4 correctly specifies, and must **not** be believed if it disagrees with `psutil` by an order of magnitude.

**Fix.** Decide which the guard is, and say so.
1. If the constants stay cosmetic: demote `probe-image-ram-constants` out of the M0 hard block to a fast-follow, and demote `ram-constants-are-measured` from an M6 exit gate to a documentation check. The 1800 s probe and the M6 block are not earned.
2. If the guard becomes RAM-aware: specify it — compare against **measured free RAM at render time**, refuse only above a stated headroom, and use the `max(...)` form.

Either way, correct the formula shape.

```json
{
  "id": "ram-model-uses-disjoint-peak-form",
  "claim": "The RAM projection is max(C_transient, F*out_mp*12/1e9 + C_resident), not F*out_mp*12/1e9 + C. The ~2 GB protobuf parse in common/onnx_utils.cpp:94-128 happens at SESSION CREATE and the full-resolution Lab chain peaks during frame 0 - they are disjoint in time, so summing them over-projects by ~12% at 236 MP and by ~25% at 2 MP.",
  "cmd": "python3 tools/checks/ram_model_shape.py",
  "expect_exit": 0,
  "tags": ["milestone:M6", "behaviour", "rung:data"]
},
{
  "id": "ram-guard-refuses-nothing-it-refused-before",
  "claim": "With colourise OFF, the set of (w,h,scale,max_mp) tuples the guard refuses is IDENTICAL to v0.11.0's over a swept grid. A RAM model that is too conservative is a capability regression, and CLAUDE.md:121 records that this guard already once refused renders for a fear that was measured false (the 236 MP render SUCCEEDED at 6.4 GB peak).",
  "cmd": "python3 tools/checks/guard_refusal_parity.py --sweep --colourise off",
  "expect_exit": 0,
  "tags": ["milestone:M6", "behaviour", "rung:data"]
},
{
  "id": "ram-probe-sanity-vs-machine-total",
  "claim": "The RAM probe's reported peak is <= the machine's physical RAM and its free-RAM reading is within 2x of psutil.virtual_memory().available. The min-free-RAM sampler used in the 2026-07-18 test reported 138.9 GB on a 31.7 GB machine (CLAUDE.md:121) and is not to be trusted without this guard.",
  "cmd": "python3 tools/probes/ram_working_set.py --selfcheck",
  "expect_exit": 0,
  "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen"]
}
```

---

### A-9 — The effort estimate under-costs the hard block, omits its own branches, and overstates its basis

**(a) M0 at 4.0 h is the least credible line in the table, and it is the thing everything else waits on.** Its stated contents:

| Deliverable | Realistic |
|---|---|
| `tools/harness/frozen.py` + two disjoint modes (`engine` read-only vs `data` with a throwaway APPDATA) | 1.5 h — the plan's own figure, and fair |
| `tools/gate/run_gate.py` — folder scan, seeded draw of 10, 10 × `render_image`, run folder, manifest | 1.5 h |
| `tools/gate/judge.html` — blinded pair viewer, equal display box, ←/→, `Backspace` undo **preserving the left/right assignment**, "I wasn't sure" gated on a prior choice, per-pair `ms_to_decide`, no filename/model/accent leakage | **2.5–3 h on its own** |
| verdict schema module shared with M10 | 0.75 h |
| 5 probes (`ddcolor_session`, `models_present`, `ddcolor_ab_range`, `ram_working_set`, `fp16_flatness`) | 2.5 h |
| `lab_groundtruth.py` + numpy/OpenCV self-test to 1e-4 | 1.5 h |
| **plus, uncosted:** a float-plane extraction harness (below) | 2–3 h |

That is **12–14 h**, not 4.0. The plan allocates 4.0 h across seven artefacts — roughly 35 minutes each. Under-costing the hard block is the specific mechanism by which a hard block becomes a deferred block, and CHARTER F1 records that happening **four consecutive times**.

**(b) A prerequisite appears in no hour line.** `colour-expr-matches-groundtruth`, `colour-no-nan-planes` and `probe-ddcolor-ab-range` all require reading **float, possibly-negative, possibly-out-of-[0,1]** GRAYS planes out of `vspipe` and into host numpy. y4m cannot carry them — it is integer, and the app's only pipe is `-c y4m`. So a raw-planar-float extraction path plus a host-side reassembler must exist before any of the three can run. It is a prerequisite of the plan's own go/no-go probe and of M5's gating check, and it is costed nowhere.

**(c) The basis overstates its own evidence.** Basis item 1 calls v0.10.0 *"a measured comparable from this repo's own history"* and then says *"I am treating it as ~25–30 h of equivalent work."* CLAUDE.md records v0.4 → v0.9 in ~10 days and contains **no hour counts anywhere**. It is an estimate of an estimate, described as a measurement. That is the same pattern as the RAM number that sat in a docstring for a month and the min-free-RAM sampler that read 138.9 GB — and it is being repeated in the document whose job is to prevent it. Say "assumed", not "measured".

**(d) The total omits branches the plan itself specifies.** M0.5 re-tune (§2 M0 failure branch, one permitted re-run), B2 red (+1 h), B3 red (+1 h), and the M5-void rework — M6 loses Pass B′, M7 loses an artefact role and the chroma rows, M8 loses `ColourisePanel` and two refusals, M9 loses two compare pairs. **Shedding scope is work**, and none of it is in the 58.

**(e) On M5's 10 h specifically — the brief's framing is too harsh, and the plan is defensible here.** The "engine he cannot run locally" objection is largely answered by the plan's own rung-1 harness: the `std.Expr` chain executes in the **embedded** interpreter inside `vspipe`, which never needed the host Python; `frozen.py` only has to make `AI_DIR` resolve. The iteration loop is edit-`.vpy` → `vspipe` → seconds, not build-install → minutes. **This is the plan's best structural decision and it deserves credit.** What is wrong with the 10 h is scope (it inherits (b) above, and whatever B3 reports about the `ab` scale), not iteration speed. The 12-hour mechanical escalation trigger is exactly the right instrument and should be kept verbatim.

**Revised honest range.** 58 h → **75 h median, range 62–105 h**, on the same assumptions, with M0 at 12 h rather than 4. That is not an argument against the plan; it is an argument for telling Nic the real number before he says "yes, build it", given the charter explicitly funds this from hobby time.

```json
{
  "id": "float-plane-extraction-harness-exists",
  "claim": "tools/harness/planes.py can pull a GRAYS float plane containing NEGATIVE and >1.0 values out of vspipe into host numpy without going through y4m, and round-trips a synthetic ramp bit-exactly. Prerequisite of probe-ddcolor-ab-range, colour-no-nan-planes and colour-expr-matches-groundtruth - y4m is integer-only and cannot carry signed CIE a*/b*.",
  "cmd": "python3 tools/checks/planes_harness.py --selftest --range -200 200",
  "expect_exit": 0,
  "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen"]
}
```

---

## §3 MINOR

**D-1 — M0's go/no-go probe requires an asset M1's licence gate may reject.** `probe-ddcolor-flexible-inference` needs the 980 MB `ddcolor.onnx` in hand. The only identified source is `facefusion-assets`, whose licence ARCHITECTURE §G flags as *"exactly the kind of thing that passes a grep gate and fails an audit"* — and the audit is **M1**, which runs *after* M0. So the gating probe requires acquiring the artefact whose provenance has not been cleared. **Fix:** move the DDColor licence row of `LICENCES.md` into M0-B1's prerequisites, or state explicitly that M0 fetches under a documented "evaluation, not shipped" exception.

**D-2 — `master-roundtrip-bitexact`'s claim text is ill-posed for a JPEG source.** *"Source → master → re-read is bit-exact"* — a camera JPEG is `yuvj420p` with subsampled chroma; the 4:2:0 → 4:4:4 → RGB conversion is not an identity, so "source" cannot mean source pixels. The only well-posed comparison is *master pixels → re-read pixels* (C-2's reformulation).

**D-3 — `render_image` hard-codes the output suffix.** `outfile = _unique_path(os.path.join(out_dir, sanitize(base) + " [enhanced]." + fmt))` (`:1963`). The plan's artefacts are `[restored]`, `[restored-colour]` and a master (UX-SPEC:311-312, :861-862). M6's rollback claims *"`render_image()` is unmodified in signature"* while `pipeline-writes-declared-artefacts` asserts the plan line names exactly the files that appear. Add `_suffix` to opts; add `:1963` to M6's file list.

**D-4 — `_work_batch`'s per-item event carries a scalar `file`.** `ok.append({"name":…, "path":…, "file": out})` and `push({"type":"batch-item", …, "file": out})` (`app.py:583-589`). Option 3 returns 2–3 artefacts per item. M6 only adds a *count* to `batch-done`. `ui/app.js` consumes `file`. Widen to `files: [...]` with `file` retained as `files[0]` for compatibility, and check both ends like `batch-eta-const-plus-rate` does.

**D-5 — Master disk cost is not modelled, and the encoder default is wrong for the job.** A 12 MP `rgb48le` TIFF is ~72 MB uncompressed. `_image_out_args` emits `["-c:v","tiff","-pix_fmt",pf]` with **no `-compression_algo`**; ffmpeg's TIFF encoder defaults to `packbits`, which is a run-length coder and achieves essentially nothing on photographic data. A 200-photo batch writes **~14 GB** of masters. Add `-compression_algo deflate` (≈ 30–50 % on 16-bit photos, still lossless, still readable by ffmpeg's decoder), and consider 16-bit PNG instead — `rgb48be` is already the app's deep default, already proven through BestSource (which also retires C-3).

**D-6 — Citation accuracy.** Drift, all trivial: `--text-tertiary` is `app.css:`**16** (not :17 — :17 is `--success`); `PHOTO_MODELS` is `ai_deps.py:`**141**-160 (not :142); `renderBatchList` ends at `app.js:`**561** (not :566); `DATA_DIR` is `enhance_core.py:`**42** (ARCHITECTURE §F says :27, which is the `def _data_dir()` line; BUILD-PLAN §3.4 and §4.2 say :45).

**One citation is materially wrong, not drifted.** BUILD-PLAN M8 justifies `ui-refusal-offers-resolve-to-controls` with: *"the shipped megapixel guard told the user to 'raise the megapixel limit' for months when no such control existed (`enhance_core.py:1817-1820` still carries that prose)."* Lines 1817-1820 are the **VRAM measurement comment**. The guard's actual user-facing text is at `:1814-1815` and reads *"Raise 'Size limit' under Output to allow it"* — naming a control that **does** exist (`#opt-img-maxmp`; `app.js:72`, `imgMaxMp()` at `:286`), added 2026-07-18, and `app.js:183-185` records the fix in a comment. The defect the check is justified by was fixed one release ago. The check is still worth having as a permanent guard — but the justification must be rewritten as "this happened once and must not recur", not "this is live", or the next reader goes looking for a bug that is not there. That this citation survived is the one place in the plan where I'd say the region was **not** re-read.

---

## §4 Ranked summary

| # | Severity | Finding | Milestone at risk |
|---|---|---|---|
| C-1 | **Critical** | The 16-bit master is 8-bit for every 8-bit source; `_image_out_args`/`_image_is_deep` omitted from M6 | M6 |
| C-2 | **Critical** | `master-roundtrip-bitexact --require inf` is unsatisfiable at 16 bits; its failure branch abandons Option 3 | M6 |
| C-3 | **Critical** | BestSource opening a TIFF is unprobed and unclaimed; if it cannot, Option 3 is void at M6 | M0 / M6 |
| C-4 | **Critical** | EXIF rotation fires **zero** times — suppression specified, injection not | M6 |
| A-1 | Major | The `1e-8` cube-root guard is a no-op on the wrong operand | M5 |
| A-2 | Major | `colour-no-nan-planes` cannot detect NaN (PlaneStats min/max never see it) | M5 |
| A-3 | Major | R5 enforced by a widget in M8; the engine can violate it from M3, and profiles bypass it entirely | M3 → M8 |
| A-4 | Major | `_image_looks_flat` is gated on the **upscale** model, so Pass A has no blank-output backstop | M3 / M6 |
| A-5 | Major | `resize.Bilinear` ≠ `cv2.resize` on a downscale; the comment claims equivalence | M5 |
| A-6 | Major | `ab` clips need `_Matrix`/`_ColorRange` stripped; `range_s="full"` would silently scale signed a\*/b\* by 1.164 | M5 |
| A-7 | Major | `ui-refusal-offers-resolve-to-controls` and `sidecar-no-absolute-paths` are mutually exclusive | M7 / M8 |
| A-8 | Major | RAM constants are cosmetic in the code they target, wrong in form, and block M6 anyway | M0 / M6 |
| A-9 | Major | M0 under-costed ~3×; a prerequisite harness uncosted; "measured comparable" is an estimate of an estimate | all |
| D-1…D-6 | Minor | Probe/licence sequencing · ill-posed check claim · hard-coded output suffix · scalar `file` in batch events · master disk cost and encoder default · citation drift + one stale justification | various |

**Thirteen new `checks.json` entries** are supplied inline above, plus two replacements (`colour-no-nan-planes`, `master-roundtrip-bitexact` → `master-roundtrip-bounded-16bit` + `master-roundtrip-bitexact-8bit`) and one split (`sidecar-no-absolute-paths` → `c2pa-manifest-no-absolute-paths` + `sidecar-path-hint-is-local-only-and-sha-resolved`).

## §5 The one thing I would change before anything else

**C-1 through C-4 are all in M6, and all four are in the ~7 hours the plan allocates to it.** Three of them (C-1, C-2, C-4) are provable *from the v0.11.0 source alone*, today, with no GPU and no build — they are not risks, they are defects in the plan sitting in a milestone that is 40 hours downstream. The fourth (C-3) is a 30-second probe that nobody wrote.

The colour maths — the thing the brief expected to be wrong, and the thing M5 prices at 10 hours with a fat tail — is **substantially correct**: the cancellation is exact to float epsilon, all five constants check out, the white point and the matrix are right, and `matrix_s="170m"` genuinely is `cv2.COLOR_BGR2GRAY`. Its two real defects (A-1, A-6) are one-line fixes.

**The risk is not where the plan thinks it is.** It is in the orchestrator that was scored 20/20 on "correctness vs pipeline contract" and reviewed as prose. Add `probe-bestsource-opens-16bit-tiff` to M0, and spend an hour re-reading `_image_out_args`, `_image_is_deep`, `_image_rotation` and `render_image:2017` against the M6 spec, before anything else in this plan is priced or approved.
