# CLAUDE.md — Comet Enhancer

> Read at the start of every session on this project. Update "Current state" when things change. SEPARATE app from Comet Downloader and Comet Workspaces (same folder family, different products). Architecture decisions live in `APPROACH.md` (v2, red-teamed 2026-06-11); the prioritised plan lives in `ROADMAP-next-round.md` — read both before changing direction.

_Last updated: 2026-08-15 (v0.11.4 BUILT — defect backlog cleared; the HD colour-matrix bug is real and measured)_

---

## 🔴 START HERE — v0.11.4

**`dist/CometEnhancer-Setup-v0.11.4.exe`.** The defect backlog is now empty except for four items
deliberately left open with written reasons (see `BACKLOG.md` § "Deliberately NOT closed").

**The one that mattered: D-13 was real, and the previous note about it was wrong.** CLAUDE.md and
the backlog both recorded that the video AI path's y4m colour tags "agree by coincidence" because
ffmpeg's resolution heuristic supposedly mirrored the template's `clip.height > 600` rule.
**Measured 2026-08-15: false.** ffmpeg assumes BT.601 for an untagged y4m *regardless of
resolution* — so SD agreed by luck (PSNR ∞) and **every HD AI render was decoded with the wrong
matrix, 27.47 dB out.** Same magnitude the image path measured before it was pinned.

The fix: the matrix is decided once, in Python, from the source height, and used three times —
what the `.vpy` converts with, what it stamps, and what ffmpeg is told to read. `range_s` is
explicit. The output carries `-colorspace` so a player cannot fall back to its own guess once an
upscale has turned SD into HD dimensions. **This changed the one path proven on real hardware, so
it wants a host-verified render to confirm** — the read-side maths is measured, the end-to-end is
not.

**Lesson worth carrying: "agrees by coincidence" was a hypothesis written down as a finding.** It
survived two reviews because it sounded like analysis. Ten minutes with ffmpeg disproved it.

**Gates — `update.ps1` runs them in preflight, so a failing tree cannot build:**

- `py tools\check.py` — 9 gates. Currently 9/9. `--strict` fails on skips; `--public` is **RED by
  design** (`2xLiveActionV1_SPAN` is CC-BY-NC-SA).
- `py tools\test_imagemeta.py` — 57 checks (needs Pillow for real evidence).
- `py -m pip install -r requirements.txt`.

---

## Prior — v0.11.3

**v0.11.3 IS BUILT.** `dist/CometEnhancer-Setup-v0.11.3.exe`. This is the first version in a long
while that exists as a real artefact rather than as source — v0.11.1 and v0.11.2 were both
"source-complete, never built".

**The lesson of this round, stated plainly: v0.11.2's flagship feature did not work.** The alpha
re-attach built its intermediate in `%TEMP%` (always C:) and `os.replace`d it onto the user's
output — which for a photo library is usually *not* on C:. `os.replace` is `MoveFileExW` without
`MOVEFILE_COPY_ALLOWED` and raises `WinError 17` across volumes. The exception was caught, so the
render succeeded and transparency silently never came back. **43 passing unit tests did not see
it, because they all used one temp directory.** Unit tests that never touch the integration point
prove the unit works, not the feature.

`tools/check.py` had the matching disease: with `node` absent it printed `PASS` for a gate it had
not run, and still reported "7/7 gates passed". A skip is now a skip, and `--strict` fails on one.

Also this round: the **packaging chain was reviewed for the first time**. It produced 10 fixes
(dependency manifest, installer `AppMutex`, PE version resource, ASCII round-trip trap, discarded
exit codes) and 5 accepted-for-now items. See `BACKLOG.md` § D.

**Read `BACKLOG.md` first.** It is the single source of truth for what is open.

**Gates — `update.ps1` now runs `tools/check.py` in preflight, so a failing tree cannot build:**

- `py tools\check.py` — 9 gates, ~2 s, no GPU. Currently 9/9.
- `py tools\check.py --public` — **RED by design** (`2xLiveActionV1_SPAN` is CC-BY-NC-SA).
- `py tools\check.py --strict` — skips become failures.
- `py tools\test_imagemeta.py` — 52 checks (needs Pillow for real evidence).
- `py -m pip install -r requirements.txt` — the manifest that did not exist before v0.11.3.

---

## Prior — 2026-08-15 (v0.11.2)

**Read `BACKLOG.md` first.** It is now the single source of truth for what is open and supersedes
`ROADMAP-next-round.md` (whose build-vs-buy thesis is dead) as the working backlog. The PhotoLab
plan itself still lives in `docs/photolab-plan-2026-08-02/PLAN-REVISION-2026-08-02.md`.

**v0.11.2 is source-complete and NOT YET BUILT.** `APP_VERSION = "0.11.2"`, `installer.iss` synced.
Run `update.ps1 -Install -Launch` before anything else.

**Two things settled on 15 August:**

1. **The M0-A cohort question is closed.** Nic's decision: **substitute ten real scanned
   photographs** (mixed mono and colour, real degradation, any source) and record the substitution
   as a stated limitation in the verdict file. The gate measures the pipeline, not the archive.
   The blocker recorded on 2 August is resolved — **the run itself is still owed.**
2. **Upscayl was assessed and is not a source of code.** AGPL-3.0 for both the app and the ncnn
   backend, so it is unusable under the Tier-1 ceiling. Its model set is *worse* than ours (two of
   seven defaults are CC-BY-NC-SA, three have no documented provenance). Four mechanisms were worth
   taking; three are built. See `BACKLOG.md` § "What Upscayl was worth" and `LICENCES.md`.

**⚠️ The gate is now NINE WEEKS open — 13 June → 15 August, five minor versions, five deferrals.**
v0.11.2 found **eleven** more defects by building rather than testing, two of them Critical. That is
the sixth consecutive round of the same trade. No amount of agent time substitutes for the run.

**New standing gates — run them before any commit:**

- `py tools\check.py` — 7 static gates, ~2 s, no GPU. Currently 7/7 green.
- `py tools\check.py --public` — adds the Tier-1 licence gate. **Currently RED by design**, because
  `2xLiveActionV1_SPAN` (CC-BY-NC-SA) is still the only working live-action upscaler. CE is safe to
  use privately and **not** safe to open-source. That is now enforced, not remembered.
- `py tools\test_imagemeta.py` — 43 checks on EXIF and alpha (needs Pillow for real evidence).

---

## Superseded — plan revised 2026-08-02

**`docs/photolab-plan-2026-08-02/PLAN-REVISION-2026-08-02.md` supersedes the model-selection half of the 1 Aug folder.** The 1 Aug plan chose SwinIR/SCUNet on a claim ("already native in `vsmlrt.py` — zero new plumbing") that was false; once a fetch has to be built anyway the choice reopens. Revised set: **RealPLKSR trio** for degradation removal (CC-BY-4.0, official single-file ONNX, verified graphs), **Real-ESRGAN x4plus CUT** (no official ONNX, superseded by the DAT-2 models already shipping), **DDColor-Tiny** via the published `edgetools/ddcolor` export (**135 MB**, SHA-256 pinned — not 912 MB, not self-exported). **Footprint ~1,166,000,000 B → ~255 MB; effort 75 h → ~48 h; 12 milestones → 11 + M5.5.** `CHARTER.md` §0.3 and `ARCHITECTURE.md` §`ai_deps.py` were corrected in place with the original wording quoted.

Also new: **`docs/photolab-plan-2026-08-02/COMFYUI-TRACK.md`** — the sibling track for the ~20–40 badly damaged photos, now concrete (Krita AI Diffusion + LaMa-before-diffusion + HYPIR, which beats SUPIR 2.68 vs 1.69 on old colour photos in the CVPR 2026 human study). **`READINESS-2026-08-02.md`** — pip-audit, gitleaks and osv-scanner installed and verified; **semgrep installs but exits 127 on native Windows, so never invoke it bare in a check.**

🔴 **Top blocker: the M0-A gate cohort does not exist.** A full scan of C: and D: found no family photo archive on this machine. The gate must be re-pointed at a substitute cohort before anything downstream starts.

---

## Current state (2026-08-15 — **v0.11.2 source-complete, not built**)

**Eleven defects closed, found by a full adversarial review of all four source files.** Two
Critical: `_render_ai` was the one of four sibling render functions with **no output-integrity
guard**, so a start point past EOF returned a ~835-byte junk file as a success (rc, `isfile` and
`getsize` all pass, and `looks_blank()` *fails open* with no duration to sample); and six UI bridge
calls handled a resolved `{error}` but not a **rejected** promise, stranding the app with every
button disabled and Cancel unable to help. Full table in `BACKLOG.md` § D.

**Three real capabilities added, each closing a silent data loss:**

1. **EXIF preservation** (`core/imagemeta.py`, new). Nothing was "lost in conversion" — ffmpeg's
   input is a bare y4m pipe, so the source file never reached the process writing the output and
   there was no metadata to map even in principle. Camera, date, GPS and copyright were lost on
   *every* photo. Now spliced back in pure stdlib (no Pillow, no exiftool, no dependency), with
   **Orientation forced to 1** — the pixels are already physically rotated, so copying the tag
   verbatim would make every viewer rotate a second time.
2. **Alpha preservation.** A transparent PNG came back opaque with no warning (the clip is forced
   to `YUV444P16`, which has no alpha plane). Now resampled from the original with Spline and
   merged back for PNG/TIFF; JPEG warns rather than failing quietly.
3. **Long-path guard.** Batch writes to `<source>\enhanced\`, so a deep OneDrive tree reached
   MAX_PATH in ordinary use and died with a bare `WinError 3` from inside ffmpeg *after* the
   render. Now fails in milliseconds naming the real problem.

**Evidence, not assertion.** The metadata and alpha work was developed and measured against real
ffmpeg 4.4.2 with **Pillow as an independent reader** — 43 checks, all passing: EXIF round-trips
into JPEG and PNG with pixels bit-identical, Orientation neutralised across all eight EXIF values,
idempotent, and every failure path leaves the destination byte-identical. Alpha: RGB exactly
unchanged by the merge, opaque-pixel coverage identical to the source (0.353 both), 0.67/255 mean
absolute difference against an independent Lanczos reference. This is the first increment in this
project's history where the new code was *measured* rather than reasoned about before shipping.

**Deliberately NOT changed:** the video AI filter chain (see `BACKLOG.md` D-13). Its y4m colour
tags agree by coincidence rather than by contract, but it is the one path proven end-to-end on real
hardware, and editing it without a GPU here is exactly how this project has shipped bugs before.

## Prior state (2026-08-03 — v0.11.1: the batch-list ReferenceError fixed)

**v0.11.1 is a one-bug release.** `APP_VERSION = "0.11.1"`, `installer.iss` auto-synced by `update.ps1`, artefact `dist/CometEnhancer-Setup-v0.11.1.exe` (16,248,922 B, sha256 `4009628971…5618`). v0.11.0 archived to `dist-archive/`. Built in 49 s; **not yet installed or run** — `update.ps1 -Install -Launch` is the next step, and the AI path is only reachable frozen.

**What changed:** `renderBatchList()` in `ui/app.js` read an undeclared module-level guard constant. Under `"use strict"` that threw a `ReferenceError` on the **default** model, so the Images batch list rendered nothing. Replaced with the user-settable `imgMaxMp()` (0 = no guard) and a `scale²` growth factor from `IMG_MODEL_SCALE`, killing a second latent bug — the old code hardcoded 4× and would have misreported the moment a third 4× model was added. The old identifier is deliberately absent from the file so a bare grep stays a clean regression gate.

**Verified in the shipped artefact, not just the source:** the bundled `_internal/ui/app.js` is byte-identical to the source copy (65,519 B), carries the replacement and none of the old identifier; `node --check` clean; version parity `app.py` ↔ `installer.iss` both 0.11.1.

**Deliberately NOT in this release:** `var(--ok, #4ade80)` at `app.css:332` references an undefined token — but it has a working fallback, so it is cosmetic (a second green, inconsistent with `--success`). Widening a one-bug release for cosmetics is how regressions get in. Also not in: the `2xLiveActionV1_SPAN` licence removal (M1) and every PhotoLab feature — those are gated on the validation run.

**What was produced:** a Plan-only app-dev-pm package for a v0.12.0 "PhotoLab" increment — DDColor colourisation + SwinIR/SCUNet degradation removal + Real-ESRGAN x4plus, all on the existing ONNX/vs-mlrt engine with **no second runtime**. 12 milestones + M5.5, **125 checks**, 75 h median (62–105). Full artefacts in `docs/photolab-plan-2026-08-01/` — read `BUILD-PLAN.md` first; its `OPEN DECISIONS FOR NIC` section is at the top.

**Nic's four decisions (1 Aug):** split the tracks (archive finished with bought tools, CE continues as craft) · **keep the open-source option alive ⇒ Tier-1 licences only** (CC-BY-4.0, BSD-3, Apache-2.0, MIT) · in-architecture tier only · **the validation gate is a hard block** (Milestone 0).

### 🔴 Three corrections to this file's own Gotchas — verified externally, NOT yet applied below

The Gotchas section further down still carries the superseded wording. It has deliberately **not** been rewritten in this pass (correct only from a verifiable source, one change at a time); these are the corrections, with their evidence:

1. **The DeformConv / 5-D GridSample framing is irrelevant to restoration models.** All eight candidate ONNX graphs (LaMa, CodeFormer, GFPGAN, DDColor, DeOldify, DiffBIR, SUPIR, Real-ESRGAN) were downloaded and their op types enumerated against ORT's DirectML kernel registry — **none contains either op.** Those are BasicVSR++/EDVR video-VSR ops. *Confidence: High.*
2. **The real blocker is `vsort`'s IO contract**, not operator support: exactly **1 graph input, 1 graph output**, 4-D IO, batch 1, output channels ∈ {1,3} unless `flexible_output`, output H/W an integer multiple of input H/W (`vsort/vs_onnxruntime.cpp` `checkIOInfo`/`checkSession`/`checkNodesAndNetwork`). LaMa (2 inputs) and CodeFormer (2 in / 3 out) are rejected as **plumbing**, not as operators. *Confidence: High — read from source and independently re-verified.*
3. **TensorRT does not support the `DFT` op at any version** (`onnx-tensorrt` `| DFT | N |`, through 11.1); DirectML does, from opset 20. A TRT switch would **lose** an op class, not gain one. Also: vs-mlrt converts fp16 in native C++ for ORT backends but calls Python `onnx` + `onnxconverter_common` on the TRT path — impossible in the numpy-free embedded Python. TensorRT remains right on **maintenance** grounds only. *Confidence: Medium-High — sourced but not re-run locally.*

### ✅ FIXED in v0.11.1 — the undeclared `IMG_MP_GUARD` (kept here as the regression story)

**Shipped broken from v0.10.0 to v0.11.0.** `ui/app.js` referenced `IMG_MP_GUARD` three times inside `renderBatchList()` and **declared it nowhere**. The file is `"use strict"`, and `IMG_MODEL_SCALE` makes the default `photo` model 4×, so any file with a readable `mp` threw a `ReferenceError` and the Images batch list rendered nothing at all.

**Two things worth keeping from this one:**

1. **The fix was already written in the file's own comment**, at the declaration of `IMG_MODEL_SCALE`: *"the limit is now user-settable, so read it from the control rather than assuming 200"*. `imgMaxMp()` existed and was unused here. The constant was a fossil of the pre-v0.10.0 hardcoded 200 — a rename that missed one call site, in the one function nobody re-ran.
2. **Nothing caught it for two releases** because the failure is silent: an empty list looks like an empty folder. `py_compile` and `node --check` both pass on an undeclared identifier — it is a *runtime* error, and the batch path is the one path the validation gate would have exercised.

**Guard now in place:** the identifier is deliberately absent from `app.js`, so `findstr /N "IMG_MP_GUARD" ui\app.js` returning nothing is a standing regression gate. Fixed in v0.11.1 alongside the hardcoded 4× growth factor, which is now `scale²` from `IMG_MODEL_SCALE`.

### 🔴 Licence exposure — act before any public release

- **`2xLiveActionV1_SPAN` is CC-BY-NC-SA and is already in the shipping set.** Non-commercial binds *use*, not just distribution, so fetch-on-first-use does **not** cure it. It must come out of any build Nic intends to open-source.
- **vs-mlrt is GPL-3.0**, not permissive — a larger copyleft question than the GPL-2 restoration pack. Keep it strictly behind the out-of-process `vspipe` boundary; that is the argument that holds under the FSF's own "pipes, sockets and command-line arguments" test.
- **DotKill is MIT, not GPL-2** — it was never part of the restoration pack's copyleft problem.
- Clean for a public build: the two DAT photo models (CC-BY-4.0), Real-ESRGAN (BSD-3), DDColor (Apache-2.0 code and weights).

### The build-vs-buy thesis in `ROADMAP-next-round.md` is dead

That roadmap says the consumer AI tools do not do dust/scratch, "so this is where CE can lead". **Topaz Photo AI v4.0 shipped automatic Dust & Scratch repair on 13 May 2025**; Adobe Camera Raw shipped one-click Dust; Photoshop Elements 2026 does one-click crack-fill for US$99 one-off; and **Adobe announced its acquisition of Topaz Labs on 25 June 2026**. The surviving gap — large contiguous print damage with a controllable mask — is an **open research problem** (one stale 2020 detector, both ComfyUI wrappers archived, no published false-positive rate). Do not re-quote the old thesis as a reason to build.

### ⚠️ The gate is now seven weeks open

13 June → 1 August, four minor versions, four deferrals. Every deferral has been paid for in latent bugs found by building rather than testing. The PhotoLab plan makes it Milestone 0 and hard-blocks on it — but that is round five of the same promise, and `BUILD-PLAN.md` OD-3 records the honest objection: the plan blames build-install friction, and `update.ps1` measures 26–30 seconds.

---

## Prior state (2026-07-18 — v0.11.0 shipped: target output resolution)

**Version 0.11.0** — `app.py APP_VERSION = "0.11.0"`; `installer.iss` auto-synced by `update.ps1`; built artefact `dist/CometEnhancer-Setup-v0.11.0.exe`. v0.11.0 adds **target output resolution** ("render the model high, downsample to a chosen size") on top of v0.10.0's Images mode (single + batch), the user-settable MP "Size limit", and the four inherited-bug fixes. The image path's neural core, tiling, guard, EXIF and target-resize are all **host-verified on the RTX 4080**; the one thing still unproven is subjective quality — nobody has eyeballed a real family photo, and the video validation gate remains open (~5 weeks).

Both render paths real + working, a restoration layer (Tier 1 ffmpeg + Tier 2 VapourSynth plugins), re-tuned presets, an audio-restoration chain, and (v0.10.0) an **Images mode with a sequential batch queue**. This block supersedes all the per-version "Current state" notes that used to live here; those are condensed into the Version history table below.

- **ffmpeg path** (clean-up / transcode / stabilise / A/B compare / AV1 / grain / deinterlace / SDR→HDR): built and **headlessly tested** across every feature; SDR→HDR verified non-blank on this machine (`hdr_verified: true`).
- **AI path** (VapourSynth R76 + vs-mlrt **ORT-DirectML**, SPAN live-action upscale + DPIR + RIFE): **proven end-to-end on Nic's REAL installed stack** via host renders, not mocks. `enhancer.log` shows `vspipe.exe` running from `%APPDATA%\CometEnhancer\bin\vs\lib\site-packages\vapoursynth\`, BestSource loading, models loading, `rc=0`, frames out. The 1.8 GB pack is installed and the live-action SPAN model is staged.
- **Images path** (v0.10.0): `render_image()` on the same vs-mlrt `inference()` engine, DAT photo models fetched on first use, plus a **sequential batch queue** (`app.py:_work_batch`, folder → `<source>\enhanced`). Batch is sequential by necessity, not choice — DirectML forbids intra-session parallelism.
- Installer: `dist/CometEnhancer-Setup-v0.11.0.exe` is the current artefact; `update.ps1` is now the normal path (preflight → version-sync → build → optional silent install+launch, ~30 s; it auto-syncs `installer.iss` from `APP_VERSION` and falls back to a `%TEMP%` distpath when a stray directory handle holds `dist\CometEnhancer` open). `rebuild-installer.ps1` is now a thin relative shim to `update.ps1`. Portable onedir alongside. Older exes live in `dist-archive/`.

### ⚠️ The one thing that still gates everything: real-content validation
Every per-version note since v0.6.2 ends with "Nic to run a real home-movie/film clip through the GUI" — and **as of 2026-07-18 it still hasn't happened. Open since 13 June: 5 weeks, 4 minor versions.**

Be precise about what *is* proven, or this warning gets ignored as boilerplate:
- **Video path: still synthetic only.** Every logged video render is a ≤2 s, ~320×240 `testsrc`. Nobody has watched a frame of Nic's footage come out of this app.
- **Image path: real pixels, no human judgement.** The 17–18 July work ran genuine multi-megapixel stills through the real GPU stack (fp16/fp32 comparison, the 236 MP render, the tile benchmark), so the *plumbing* is measured, not inferred. **But nobody has looked at a real family photo and said "that's better".** Mechanism ≠ merit.

The app's premise — *does it make Nic's footage look better?* — rests on tests only Nic can run. No further building reduces this risk. **This is the #1 next action.** (See [[comet-enhancer-validation-gate]] in memory.)

**Note the pattern, because it is now four versions old:** each round the gate is deferred, a well-scoped greenfield build takes its place, and the new build's *own* first-run bugs get found instead. v0.10.0 found four pre-existing bugs (AI+H.264+NVENC dead since v0.3.0; `cancel_all` never killing anything) — every one of which the gate run would have surfaced in June.

### Findings from the 2026-06-20 code review

**✅ ACTIONED in v0.7.1 (the de-risk trio — code in `enhance_core.py`, py_compile clean; unverified on real content until the gate run):**
1. **AI-path projection warning** — `_render_ai()` now warns once (`callbacks.warn`) when a FULL render projects >1 h remaining, mirroring `render()`.
2. **AI inference tiling + OOM message** — `inference()`/`DPIR()` now pass `tilesize=1024, overlap=16` when the source is ≥1080p (small frames untouched → zero change to the proven path); the AI failure path appends an actionable OOM hint when GPU-memory keywords appear.
3. **AI-aware A/B compare** — new `_render_compare_ai()`: renders the enhanced range (AI dispatched) to a temp, then hstacks it beside the untouched original (both normalised to a common height, source fps, and **`format=yuv420p`** — required because the AI temp is 10-bit and would otherwise break hstack). `render_compare()` auto-routes here when any AI stage is on; output tagged `[AI compare]`.

**Remaining (lower priority, not blocking):**
4. **AI renders always re-encode audio to AAC 192k** (lossless lost). Fine for previews; avoidable loss when archiving. *Severity: Low (known debt).*
5. **Installer GitHub API use** = 4 unauth calls/run (60/hr limit) — only bites if iterating the installer repeatedly. *Severity: Low.*
6. **`.vpy` source path is interpolated as a raw string.** Safe on Windows in practice (`"` illegal in filenames; `{}` not re-parsed by `.format`; UTF-8 written), but worth a host test with spaces/unicode/brackets on a real library. *Severity: Low; verify rather than assume.*

### Next round (full detail + sequencing in `ROADMAP-next-round.md` → "DO NEXT")
1. **GATE — Nic:** real home-movie + real film through the GUI (clean-up preview, AI live-action 2× preview, A/B compare, stabilise, one short full render). Capture the `enhancer.log` `AI RENDER:` lines on any failure.
2. ✅ **DONE (v0.7.1) — de-risk that run:** AI-path projection warning · AI tiling + clear OOM error · A/B compare extended to the AI path. (Built; confirm on the gate run.)
3. ✅ **Restoration layer SHIPPED in v0.8.0** (research → `docs/RESTORATION-RESEARCH-2026-06-21.md`; the "tidy up + remove dust" goal). **Tier 1 (ffmpeg, zero deps):** deflicker · faded-colour (normalize) · audio cleanup (afftdn). **Tier 2 (restoration pack — PyPI wheels + RemoveDirt .7z, installed into the VS plugins dir):** Remove dust/dirt (RemoveDirt MC) · Remove scratches (DeScratch) · MC-denoise (MVTools MDegrain) · de-rainbow (DotKill) · film-weave (MVTools DePan). **⚠️ First cut — built blind (no VS/GPU here); the exact plugin namespaces/params need an on-machine run to confirm, same path the AI engine took in v0.6.2.** Overscan auto-crop deferred. The consumer AI tools don't do these — it's where CE can lead.
4. **AI quality:** real-footage "max quality" model tier + prominent custom-ONNX (ROADMAP #7) → **TensorRT backend — REPRIORITISED: now the gateway to neural restoration, not just speed** (DirectML can't run DeformConv/GridSample → blocks RTN/ProPainter/BasicVSR++/colourisers; TRT also fixes RIFE ~2→34 fps) → **QTGMC** via vs-jetpack `QTempGaussMC` (#8) → **vs_temporalfix** (#10).
5. **Workflow:** **batch queue** (drop a folder → overnight; ROADMAP #12) — the real unlock for restoring a *collection*, but kept behind the quality gate. SeedVR2 stays deferred.

_Note: RIFE shipped in v0.7.0 — it is DONE, not pending (ROADMAP #9 is historical)._

---

## Version history (condensed)

| Ver | What shipped (durable facts / bug-fixes worth keeping) |
|---|---|
| **0.1.0** | Phase 1 ffmpeg path: `core/enhance_core.py` (tool discovery, GPU detect+cache, NVENC HDR10 builders, heartbeat/sweep `cometenh2_`, watchdog, `looks_blank`, `build_filters`, range `render()`), `app.py` shell, `ui/`. **Two bugs the engine test caught:** ranged renders need `-t` as an **INPUT** option; audio must be **re-encoded** on ranged renders (stream-copied audio keeps original PTS → container reports start+dur). Full MKV still copies audio losslessly. **HDR verified** non-blank (bt709 input-tagging cures the v1.9.1 all-black). |
| **0.2.0** | Async GPU detect (first launch no longer blocks); ffmpeg stderr tail surfaced in errors; window-close cancels child tree; frozen-aware `DATA_DIR` (`%APPDATA%\CometEnhancer` when frozen, project dir in dev — never write to Program Files). Custom profiles (save/apply/delete chips). UX: recent files, output-name preview, non-blocking nudges, Esc=cancel, elapsed timer, tooltips. Logo (`assets/make_logo.py` → PNGs + `app.ico`); `WM_SETICON` + AppUserModelID. Packaging: `build.ps1` → PyInstaller onedir; `-Installer` → Inno setup exe. |
| **0.3.0** | AI path **built**: `core/ai_deps.py` in-app installer (~1.8 GB → `%DATA_DIR%/bin/vs`): VapourSynth portable, vs-mlrt generic-gpu (ORT-DirectML, no engine-build wait), model pack, BestSource (frame-exact). `_render_ai()` generates a `.vpy` (BestSource → trim → RGBS → DPIR → upscale → YUV420P10) and streams `vspipe -c y4m | ffmpeg`. **Compiled but not yet run.** Logo v2. |
| **0.4.0** | Moved to standalone project root (`…\Claude\Projects\Comet Enhancer\`; engine already lifted, donor `../comet-downloader/...` refs are historical). **Render-range** feature (enhance a chosen in→out segment to a final `[enhanced]` file; explicit `preview` arg). **Output-integrity guard:** a range at/after EOF exited rc=0 with an ~835-byte junk file — now ffprobe the output and fail if duration <0.1 s. |
| **0.5.0** | **Deinterlace** (bwdif/yadif at front of chain; `deint=interlaced` is safe on progressive). Output guard now **gated on `FFPROBE`** (else it would delete every valid render when ffprobe is missing). OSS filter audit (vidstab, AV1, etc. confirmed present). |
| **0.5.1** | AI installer asset-resolution: `_resolve_asset` scans the latest 20 releases (stable first, drafts skipped) because BestSource R18 shipped with **zero assets** → falls back to R17's `BestSource-R17.7z`. All four URLs pre-resolved up front before any 1.7 GB pull. |
| **0.5.2** | **VapourSynth R76 "portable" ships only a wheel + .bat — no python/vspipe.** `_finalize_vapoursynth()` lays down the Python 3.12.10 embeddable at the AI root (→ VS "implicit config"), patches `python3*._pth`, extracts the wheel's `vapoursynth/` into `lib/site-packages` (→ real `vspipe.exe`), copies runtime DLLs beside it. `_step_done()` makes re-runs a ~10 MB top-up, not 1.8 GB. |
| **0.6.0** | **Stage 1 (ffmpeg, no AI dep):** A/B compare (`render_compare`, side-by-side hstack, clean-up only); two-pass **vidstab** stabilise (**Windows drive-colon filtergraph bug** solved via `cwd`=temp + bare `transforms.trf`); **AV1** output (av1_nvenc / libsvtav1, codec-aware builders); **film grain** add; **MiniDV** + **VHS/8mm** presets (4 cards). |
| **0.6.1** | Clean-up layout fix (group selects then checkboxes; flex fill-and-scroll). Portable **profiles export/import** (`comet-profiles.json`). Stage 1 complete. |
| **0.6.2** | **AI path runs end-to-end** 🎉 Two fixes: (1) `cmd /c` quoting — pass the `vspipe|ffmpeg` pipeline as a **single quoted string**, not a list (list → backslash-escaped inner quotes → rc=255); (2) vs-mlrt layout — in `VPY_TEMPLATE` explicitly `LoadPlugin` the three mlrt runtimes + `BestSource.dll`, then override `vsmlrt.models_path`. Both in `enhance_core.py` only — no AI reinstall. |
| **0.6.3** | UX polish: custom select chevrons; per-model live descriptions; "**Add** film grain" relabel; custom-ONNX now pre-checks for a `.onnx` and raises a clear, path-naming error instead of ffmpeg's cryptic "invalid data on pipe:0". |
| **0.7.0** | **Live-action 2× (SPAN)** upscaler — `2xLiveActionV1_SPAN` (CC-BY-NC-SA, ~1.7 MB ONNX, fetched on first use into `…/models/liveaction/`, run via `inference()`). **RIFE** frame interpolation (2×/4×, pad-to-32+crop). AI dispatch only strips ffmpeg deblock/denoise when **DPIR** is on (upscale/RIFE-only keep the ffmpeg clean-up). All validated on the real stack (host). |
| **0.7.1** | **De-risk trio for the first real-content run:** (1) AI-path >1 h **projection warning** in `_render_ai`; (2) **tiling** (`tilesize=1024, overlap=16`) on `inference()`/`DPIR()` for ≥1080p sources + an **OOM hint** on AI failure; (3) **AI-aware A/B compare** (`_render_compare_ai` → enhanced-to-temp then hstack vs original, `format=yuv420p` to match the 10-bit AI temp; `[AI compare]` output). Compare button tooltip notes AI inclusion. py_compile/node clean; unverified on real content until the gate run. |
| **0.8.1** | **File-add fixes (partly broken — superseded by 0.8.2).** Open dialog defaulted to All files + wider video filter; attempted whole-window JS drag-drop reading `pywebviewFullPath` (wrong approach for WebView2). |
| **0.9.0** | **Audio restoration.** New `build_audio_af()` composes a gated, ffmpeg-native audio chain (order denoise→de-ess→loudnorm): **afftdn + highpass/lowpass** (Clean audio), **deesser** (De-ess), **loudnorm EBU R128** (Normalise loudness — the biggest clarity win for old audio). Filtered audio re-encoded at 256k. Wired into `render()` + the AI pipeline (replaces the old fixed `AUDIO_CLEAN_AF`). New UI toggles audioClean/audioLoudnorm/audioDeess; presets enable loudnorm on tape (MiniDV/VHS). **Tested end-to-end in ffmpeg — all option combos pass.** arnndn (RNNoise) + DeepFilterNet noted as the next AI-audio tier. |
| **0.8.3** | **Preset overhaul + quality levers (from Nic's feedback).** Presets rewritten as a complete object (`PRESETS` in app.js) that sets the FULL ffmpeg clean-up baseline so no hand-picking is needed — **Home now enables Deblock** (+ deinterlace/deband/light-denoise/sharpen); presets also set deflicker/auto-colour/audio-clean (e.g. VHS = deflicker+audio-clean on). Presets deliberately don't touch AI/Tier-2/10-bit (user's choice). **10-bit HEVC/AV1 output** option (`tenBit` → `build_video_args`, mirrors the proven HDR p010le/main10 path; nvenc + CPU libx265/libsvtav1 only) — less banding/better gradients even from 8-bit. **DPIR "both"** (deblock THEN denoise, two passes). **Custom ONNX** relabelled "(advanced — only if you've added one)" + clearer desc; it's optional, not a missing dependency. |
| **0.8.2** | **Browse + drag-drop fixes.** Browse: v0.8.1's filter included `*.dvr-ms` whose hyphen fails pywebview's filter-validation regex (`extensions must be \w+`) → `create_file_dialog` raised → Browse silently no-op'd. Removed it (37 tokens, all validated against pywebview's actual regex in a sandbox test) + `pick_file` now wraps the dialog in try/except and retries **unfiltered** so a bad filter can't brick Browse. Drag-drop: JS `pywebviewFullPath` **can't work on WebView2** (path not exposed to JS by design) — rebuilt as a **Python** `window.dom.document.events.drop` handler (`_on_drop`/`_bind_dom`) bound on the **`loaded`** event, reading `pywebviewFullPath` server-side → probe → push a `dropped` event to the UI. Peer-reviewed (caught a bind-timing bug). |
| **0.10.0** | **Images mode + four inherited-bug fixes.** New `render_image()`/`probe_image()`/`is_image()` + `VPY_IMAGE_TEMPLATE` reusing the proven vs-mlrt `inference()` path (**zero new deps** — the embedded Python has no pip/numpy, so an ORT sidecar was rejected). BestSource opens stills (PNG→RGB24, JPEG→YUV420P8; no `imwri`). `YUV444P16` (not 420P10) → y4m → PNG/JPG/TIFF, **bit-exact round-trip** (PSNR ∞) once ffmpeg is told `709/limited` explicitly — y4m carries no matrix/range tag. `IMAGE_TILE=256` **always** (fixed shape for DML + VRAM bound). New models fetched-on-first-use: `4xRealWebPhoto_v4_dat2` + `4xNomos2_hq_dat2` (both **CC-BY-4.0**, URLs HEAD-verified, `.part`→`os.replace`). `IMAGE_FP32_MODELS` (fp16 → solid white). EXIF-rotation fix. Image-specific output guard. UI: Video\|Images toggle, model/repair selects, JPEG-only quality slider, **before/after with a 1:1 detail crop** (fit-to-width is a lie for an upscaler), and a user-settable **"Size limit"** (200/400/800/1600/none MP) feeding `_image_mp_guard`. **Sequential batch queue** (`app.py` `_work_batch`/`start_batch`/`scan_folder`: folder → `<source>\enhanced`, per-item `render_image` unchanged, `batch-item` events, arm-then-confirm on long runs, `BATCH_SEC_PER_MP` projection shipped from Python so UI + engine can't drift). Sequential by necessity — DML forbids intra-session parallelism. ⚠️ **Batch was ROADMAP #12 / Images Phase 2, explicitly gated "behind a quality bar" that has not been cleared** — it shipped anyway. New **`update.ps1`** (preflight → version-sync → build → optional silent install+launch; 26 s). **Fixed 4 pre-existing bugs:** AI+H.264+NVENC (broken since v0.3.0) · `cancel_all` tree-kill · `installer.iss` version drift (was still 0.9.0) · `build.ps1` stderr trap. `VPY_TEMPLATE` proven byte-identical to v0.9.0 (hash `ea6f164975f8e9cb`, extracted from the v0.9.0 PYZ); video path 9/9 across the codec matrix. **⚠️ Still nobody has looked at a real family photo.** |
| **0.11.0** | **Target output resolution — "render high, downsample."** New `imgTarget` (`native`/`1x`/`2x`/`4k`/`8k`/`custom` + `imgTargetPx`) resizes in the `.vpy` **after** the model, **before** the `YUV444P16` conversion, in RGBS, via **Spline36** (sharper on a large reduction than Bicubic, less ringing than Lanczos). Runs the 4× model for detail, then downsamples — a 4×→2× beats a native anime-2×. `4k`/`8k` fit the LONG edge (computed on **display** dims, so EXIF-rotated JPEGs target correctly); targets **never upscale** (≥model output → saved native + warn). **Key contract, host-verified:** `_image_mp_guard` still measures the **intermediate**, not the target — a 236 MP photo-4× is refused identically for `native`/`4k`/`1x`, because downsampling does NOT save the RAM (the full 4× frame is assembled before any resize). Dimension matrix proven exact on the real GPU (native 2560×1920 · 2x 1280×960 · 1x 640×480 · custom-1000 1000×750 · 4k clamps). Also **fixed the `_image_tile_kw` docstring** — it cited the discredited benchmark (Plex-contended, fp16-white-image: "384→223.6s VRAM cliff") as the justification for `IMAGE_TILE=256`; replaced with the idle-card fp32 numbers (128/192/256 within 4%, no cliff). **File-size targeting deliberately NOT built** (JPEG-only, separate mechanism; noted for later). ⚠️ **Quality claim (4×-down vs native-2×) is unproven** — no native-2× *photo* model exists to isolate against, so the comparison is confounded; metrics were mixed. And still nobody has eyeballed a real family photo. |
| **0.8.0** | **Restoration layer for old home movies/film.** **Tier 1 (ffmpeg, in `build_filters`/`render`, gated by cached `has_filter()`):** `deflicker`, faded-colour `normalize`, audio cleanup `afftdn,highpass,lowpass` (`AUDIO_CLEAN_AF`, forces audio re-encode). **Tier 2 (`ai_deps.install_restoration_pack` → PyPI win_amd64 wheels for MVTools/DeScratch/DotKill + RemoveDirt `.7z`; DLLs into the plugins dir, glob-loaded in `VPY_TEMPLATE`):** new `{RESTORE}` vpy stage (runs on **YUV→P8 before RGBS**, order weave→dot-crawl→scratches→MC-denoise→dust) for removeDust (RemoveDirt `RestoreMotionBlocks`), removeScratches (DeScratch), mcDenoise (MVTools Degrain2), deRainbow (DotKill `DotKillS`), filmWeave (MVTools `DepanEstimate`/`DepanStabilise`). `_ai_active()` now routes restore-only jobs through the vpy too. New "Restore — film & tape" UI section (Tier-1 always on; Tier-2 behind an install badge). **Built blind (no VS/GPU in the build env) — plugin APIs need an on-machine confirm; verified by Read + matched anchors, host py-compile pending the OneDrive-mount sync.** |

---

## Objective

Windows desktop app: drop a video file in → transcode (x265/x264/AV1, NVENC, CRF), AI upscale, deblock, denoise, deinterlace, stabilise, optional SDR→HDR → file out. Content: Nic's home movies (denoise-led, mostly interlaced tape) and live-action films (grain-respecting). **Every render is a range render** — the 30 s preview and the full run are the same code path. Nic is sole user/developer.

## Architecture (locked; see APPROACH.md for rationale)

- **UI:** pywebview (BSD; WebView2) — liquid-glass v2, ~1120×740 two-pane (left: source / preview / progress; right: preset cards + options accordion).
- **Engine:** `core/enhance_core.py` — utilities originally lifted from the comet-downloader host (run_streaming/watchdog, heartbeat temp safety with `cometenh2_` prefix, GPU/NVENC detect, encode-arg builders, `looks_blank`, `_unique_path`, projection, ffmpeg filter chains). Callbacks object replaces native messaging. The donor is now history — the code is self-contained.
- **Two render paths:**
  - **ffmpeg-only** — clean-up / transcode / libplacebo HDR+scale / vidstab / AV1; zero new deps.
  - **AI** — generated `.vpy` → `vspipe` → ffmpeg encode. VapourSynth **R76** portable + vs-mlrt, **ORT-DirectML backend today** (TensorRT is the planned opt-in speed upgrade). ONNX models from OpenModelDB (2xLiveActionV1_SPAN live-action; DPIR deblock/denoise; RealESRGANv2/CUGAN anime; RIFE).
- **NOT ported (deliberately):** per-segment PNG pipeline, segment resume, NCNN realesrgan CLI (0.14 fps on movies), native messaging, yt-dlp.

```
Comet Enhancer/
├─ APPROACH.md            # architecture decisions (v2)
├─ ROADMAP-next-round.md  # prioritised plan (DO NEXT)
├─ CLAUDE.md              # this file
├─ app.py                 # pywebview bootstrap + js_api
├─ core/enhance_core.py   # render engine (both paths)
├─ core/ai_deps.py        # AI stack installer (~1.8 GB)
├─ ui/index.html | app.css | app.js
├─ assets/                # logo PNGs + app.ico (make_logo.py)
├─ build.ps1 | rebuild-installer.ps1 | installer.iss
└─ dist/                  # packaged onedir + setup exe
```

## Environment (verified 2026-06-11; AI stack confirmed installed 2026-06-13)

Python 3.12.10 + pip 26.1.1; pywebview + WebView2 present; ffmpeg (winget yt-dlp build) **has libplacebo + h264/hevc/av1 NVENC** (GPU detect caches `nvenc`); ~522 GB free; node at `C:\Program Files\nodejs`. AI: VapourSynth R76 + vs-mlrt + models installed at `%APPDATA%\CometEnhancer\bin\vs`; `vspipe.exe` runs; live-action SPAN model staged.

## Gotchas (inherited + new)

- 🔴 **THE AI PATH ONLY WORKS FROZEN. `py app.py` CANNOT reach the AI pack.** `_data_dir()` returns the **project folder** in dev, so `ai_deps.AI_DIR` = `<project>\bin\vs` — **which is empty** — and `vspipe_path()` returns `None` → *"AI pack not installed"*. The real 2.07 GB pack lives at `%APPDATA%\CometEnhancer\bin\vs` and is only reachable when `sys.frozen` is True. **To test the AI path you MUST build+install** (`.\update.ps1 -Install -Launch`), or set `sys.frozen = True` before importing `enhance_core` in a harness. *This build-install friction is a plausible reason the validation gate went unrun for 32 days.* (Found 2026-07-16.)
- 🔴 **`build.ps1` throws a FALSE "build failed" whenever stderr is redirected.** PyInstaller logs its `INFO:` banner to **stderr**; with `$ErrorActionPreference="Stop"`, PS 5.1 turns native stderr into a **terminating** `NativeCommandError`. So `.\build.ps1 2>&1 | ...`, a log file, CI, or any agent capturing output = spurious failure while PyInstaller exits 0. It only ever "worked" because stderr went to a console. **Fixed 2026-07-16** by routing PyInstaller through `cmd /c` + trusting `$LASTEXITCODE` (the same trick the pip call one line above already used). Beware this pattern anywhere else in the build scripts.
- 🔴 **AI + H.264 + NVENC was a guaranteed failure from v0.3.0 to v0.10.0.** The `.vpy` always emits `YUV420P10`; `h264_nvenc` is **8-bit-only silicon** → `"No capable devices found"`, rc=-542398533. x265/AV1/CPU all worked, so it hid for months. **Fixed v0.10.0** (downconvert for H.264 hardware encoders only). *This is what the gate run would have hit if Nic picked H.264.*
- 🔴 **`cancel_all()` never killed anything** (v0.3.0–v0.10.0): it `terminate()`d the `cmd /c` wrapper only; `vspipe`/`ffmpeg` are its **children** and ran to completion (+69 s measured). Because `run_streaming`'s `readline()` blocked on the pipe the orphans held, the job thread never returned → **no `cancelled` event, and the UI insisted "a job is already running" until the render finished naturally.** One missing tree-kill, four symptoms. **Fixed v0.10.0** with `taskkill /F /T`.
- 🔴 **`fp16=True` silently returns a SOLID WHITE image on the DAT photo models** — every other check passes. `IMAGE_FP32_MODELS` forces fp32 for them. Assume nothing about fp16 on a new transformer arch; render one and look at it.
- 🔴 **BestSource ignores EXIF rotation** — reports raw dims and `Rotation=0` while ffprobe says `rotation=-90`. Real camera JPEGs come out **sideways**. Handled via a `transpose` vf; all four orientations (1/3/6/8) verified.
- 🔴 **The v0.9.0 output guard destroys images.** `duration < 0.1` → ffprobe reports **no duration key at all** for PNG and **0.040000** for JPEG (1 frame @ 25 fps). Both delete. Image mode uses its own guard (exists + >1 KB + valid width/height, **never** duration). Third outing for this bug class — see v0.5.0.
- 🔴 **The MP guard blamed the wrong resource for a month, and its fear was measured false.** The old text — *"The GPU would almost certainly run out of memory"* — was never tested. **Measured 2026-07-18**, 5120×2880 → photo 4× = **236 MP, and it SUCCEEDED**: 20480×11520, 47 MB PNG, **13.2 min**, peak VRAM **11848 MiB against 11531 at start (+317 MB)** — and it started with only ~750 MB free. ⚠️ **Unreconciled (2026-07-18 review):** the code comment for this same render says **+174 MB** (`11531 → 11705`, `enhance_core.py:~1688`), not +317. Both cannot be *the* measurement. The **conclusion is unaffected** — +174 or +317, VRAM did not scale with megapixels — but do not quote either number as precise until one is re-measured. `IMAGE_TILE` bounds what the GPU ever sees, so **VRAM does not scale with megapixels**; **system RAM does** — `vspipe` held **6.4 GB** (≈**2.3×** the naive one-frame RGBS figure of 2.83 GB, because the pipeline holds source RGBS + model output + the YUV444P16 conversion at once → `IMAGE_RAM_FACTOR = 2.3`). The guard is a **safety net, not a hardware limit** — hence the user-settable "Size limit" (200/400/800/1600/none) added in the same pass; its own error text had said "raise the megapixel limit" while no control existed. *Caveat: the min-free-RAM sampler in that test reported 138.9 GB on a 31.7 GB machine — it's broken; the trustworthy figure is the direct `vspipe` working-set reading.*
- **`IMAGE_TILE = 256` is correct, and the alarming benchmark that said otherwise was GPU contention.** On an **idle** RTX 4080 at fp32 (640×480 → 2560×1920): tile 128 = 23.6 s · 192 = 24.0 s · **256 = 24.5 s** · 384 = 33.2 s; peak VRAM ~910–926 MiB throughout. 128/192/256 are within 4%. The earlier "256 didn't finish in 6.5 min" was measured with Plex transcoding on the same card (9.3–9.5 GB held). **Benchmark GPU work on an idle card or don't benchmark it.**
  - 🔴 **DON'T TRUST `_image_tile_kw`'s DOCSTRING — it is the discredited run** (`enhance_core.py:~1512`). It still states *"tile 128 → 75.5 s · 192 → 20.6 s · 256 → 19.9 s · **384 → 223.6 s — 11× slower: past the VRAM cliff, thrashing**"* and *"no tile → still running after 10 min, killed; nvidia-smi showed 11648/12282 MiB"*. Those are the **contended** numbers. On an idle card 384 costs **33.2 s, not 223.6 s**, and peak VRAM is **~920 MiB, not 11.6 GB** — so **the "VRAM cliff" the docstring asserts does not exist**; it was Plex holding the card. The docstring also labels the run **fp16**, which `IMAGE_FP32_MODELS` makes impossible for a DAT photo model — and an fp16 DAT run returns a **solid white image**, i.e. it was timing garbage.
  - **The value 256 is still right** — it is simply *not* right for the reason the docstring gives, and the docstring's numbers are what a future reader will find first. **Fix the comment (code change — not done by this review), don't re-litigate the constant.** 128/192/256 are within 4% on an idle card, so the choice is near-arbitrary among them; 256 wins on pinning DML's input shape, not on speed.
- **DirectML gotcha CORRECTED (the old text below was half wrong):** per [ORT's own docs](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html), DML supports opset 20 *"with the exception of **Gridsample 20: 5d** and DeformConv"*. **2-D GridSample IS supported.** Only 5-D + DeformConv are not. BasicVSR++ stays blocked (deformable conv is real); the blanket claim was not. Also: **DirectML is in "sustained engineering"** — WinML is the successor, and `onnxruntime-directml` (1.24.4, Mar 2026) trails core `onnxruntime` (1.27.1, Jul 2026). TensorRT is still right, on **maintenance** grounds rather than operator support.
- **DML wants fixed tensor shapes** (*"works most efficiently when tensor shapes are known at session creation"*) and **forbids intra-session parallelism** (*"only one thread may call `Run` at a time"*). So tiling is a *performance* feature on DML, not just a VRAM guard — and a future batch mode must be a **sequential queue**, not a thread pool.
- **OneDrive bash-mount lag/freeze:** sandbox bash may serve stale/truncated copies of files in this folder. Verify edits via the Read tool; run syntax checks + builds on the host (`py`, `node`). Zips: Python `zipfile` (forward slashes), not PowerShell 5.1 ZipArchive.
- **Temp prefix must differ from the downloader's** (`cometenh2_`) — both apps may run at once and each sweeps its own prefix by mtime.
- **SDR→HDR remains an approximation** (all-black history pre-bt709-fix). It's verified non-blank here, but the *look* is taste — preview per file; keep HDR gated.
- **vspipe|ffmpeg pipeline must be ONE quoted string** to `cmd /c` (a list makes subprocess backslash-escape the inner quotes → rc=255). See v0.6.2.
- **vs-mlrt runtimes (`vsort/vsov/vsncnn.dll`) live at the AI-root and aren't autoloaded; models live under `vapoursynth64/plugins/models`.** `VPY_TEMPLATE` handles this by explicit `LoadPlugin` + `vsmlrt.models_path` override. (Tech debt: a future installer could co-locate them.)
- **ffmpeg filtergraph can't parse a Windows drive-colon path** even escaped — vidstab runs with `cwd`=temp + a bare `transforms.trf` filename.
- **First TensorRT run per model/resolution builds an engine (minutes, cached)** — when TRT lands, surface it in progress text or it reads as a hang. (DirectML, current default, has no engine-build step.)
- **AI tiling kicks in only at ≥1080p** (`tilesize=1024, overlap=16`); small frames run untiled. If a low-VRAM card still OOMs on a real film, lower 'Resize to' or shrink the tile (v0.7.1).
- **A/B compare auto-routes to the AI path** when any AI stage is on (`_render_compare_ai`, `[AI compare]` output, 2-step render+hstack); the fast single-pass `render_compare` still handles clean-up-only compares (v0.7.1).
- **AI renders re-encode audio to AAC** (finding #4); with audio filtering on, both paths re-encode at 256k.
- **Audio chain is ffmpeg-native (`build_audio_af`, v0.9.0):** afftdn + highpass/lowpass + deesser + loudnorm (EBU R128), order denoise→de-ess→loudnorm; no model files, so no path/escaping issues. **arnndn (RNNoise) was deferred** — its model is a file path inside the `-af` graph, which hits the same Windows drive-colon filtergraph bug as vidstab (needs the cwd + bare-filename trick). DeepFilterNet (CPU-real-time, best speech) is the planned AI-audio sidecar.
- **DirectML can't run the neural restorers** (DeformConv / 5-D GridSample unsupported; backend is feature-frozen, RIFE ~2 fps vs ~34 on CUDA). RTN dust/scratch, ProPainter, BasicVSR++, colourisers need the **TensorRT/CUDA path or a PyTorch sidecar**. The classical restoration layer (RemoveDirt/DeScratch/MVTools/DotKill + ffmpeg deflicker/normalize/cropdetect/afftdn) is backend-agnostic — shipped in v0.8.0 (see `docs/RESTORATION-RESEARCH-2026-06-21.md`).
- **Restoration Tier-2 runs in the `.vpy` on YUV (forced to YUV420P8) BEFORE the RGBS conversion** — DeScratch is 8-bit-only and DotKill needs chroma. Plugins are glob-`LoadPlugin`'d from the plugins dir, so a missing one just disables that filter. Tier-2 binaries are **PyPI win_amd64 wheels** (MVTools/DeScratch/DotKill — GitHub releases are source-only), plus RemoveDirt's GitHub `.7z`. **RemoveDirt has no spatial-only mode** — it's a motion-compensated `RestoreMotionBlocks` chain (MVTools `Super`/`Analyse`/`Compensate` + a `std.Convolution` reference + `SelectEvery`). All Tier-2 namespaces/params are first-cut and need an on-machine confirm.
- **pywebview js_api calls are async (promises)** — long work runs on a thread, progress pushed via `window.evaluate_js`; don't block the api method.
- **pywebview's HTTP server roots at the html file's dir (`ui/`)** — relative `../assets/...` 404s; UI references must live inside `ui/` (hence `ui/logo.png`).
- **Drag-drop must be Python-side on WebView2 (v0.8.2):** the dropped file's path is NOT exposed to JS (browser security) — pywebview only injects `pywebviewFullPath` into a **Python** drop handler registered through its DOM events (`_window.dom.document.events.drop += DOMEventHandler(...)`), and that registration is also what makes the native side capture the path (`_dnd_state['num_listeners']`). It MUST be bound on the **`loaded`** event — binding in the `webview.start()` hook runs before the page is ready and silently fails (peer-review catch). `_on_drop` probes the path and pushes a `dropped` event to the UI. A plain JS `drop` + `pywebviewFullPath` read (v0.8.1) can never work here. Needs pywebview ≥ 5.0.
- **File-dialog filters must use `\w+` extensions only:** a hyphen (`*.dvr-ms`) makes pywebview's `parse_file_type` regex raise → `create_file_dialog` throws → Browse silently no-ops (v0.8.1 regression, fixed v0.8.2). `pick_file` retries unfiltered on any dialog error; Open dialog defaults to **All files** so hidden/odd extensions (e.g. "Michell 1.5") are always visible.

## Reference

| Resource | Value |
|---|---|
| **Open work — START HERE** | **`BACKLOG.md`** — the single source of truth for what is open. Supersedes `ROADMAP-next-round.md` as the working backlog. |
| **Licence manifest** | **`LICENCES.md`** — every model and runtime, its licence and tier, and what may ship publicly. Enforced by `tools/check.py --public`. |
| **Gates** | `tools/check.py` (9 static gates; `--strict` fails on skips, `--public` adds the Tier-1 licence gate and is RED by design) · `tools/test_imagemeta.py` (57 checks on EXIF, alpha, cross-volume temp placement) · `tools/m0/` (the two M0 probe scripts) |
| **Dependencies** | `requirements.txt` — pywebview, PyInstaller, Pillow. `update.ps1` import-tests these in preflight and also runs `tools/check.py`, so a failing tree cannot build. |
| **Metadata / alpha engine** | `core/imagemeta.py` — EXIF splice with orientation neutralisation and IFD1 unlink, alpha detection, same-volume temp placement. Pure stdlib. |
| **PhotoLab plan revision (2026-08-02)** | **`docs/photolab-plan-2026-08-02/`** — supersedes the model-selection half of the 1 Aug folder. `PLAN-REVISION-2026-08-02.md` · `COMFYUI-TRACK.md` · `READINESS-2026-08-02.md` |
| Approach / decisions | `APPROACH.md` (v2) |
| Prioritised plan | `ROADMAP-next-round.md` (DO NEXT) — ⚠️ its build-vs-buy thesis was falsified on 2026-05-13; see Current state before quoting it |
| **PhotoLab increment plan (2026-08-01)** | **`docs/photolab-plan-2026-08-01/`** — Plan-only, no code. `BUILD-PLAN.md` (**start here**; `OPEN DECISIONS FOR NIC` at the top) · `CHARTER.md` · `ARCHITECTURE.md` · `STACK-DECISION.md` · `UX-SPEC.md` · `SECURITY-AUDIT.md` · `RT-1-security-absorption.md` · `RT-2-architecture.md` · `RT-3-premise.md` · `checks.json` (125 checks) · **`BUILD-READINESS-2026-08-01.md`** (Phase 3.5 — NOT READY, four blockers) · **`M0-RESULTS-2026-08-01.md`** (3 of 8 probes executed: models-present RED, BestSource-TIFF PASS, Lab-maths PASS) · `tools/m0/` (the two probe scripts, self-contained, exit 0/1/2) |
| Images design | `docs/APPROACH-IMAGES-2026-07-15.md` (the v0.10.0 rationale — ⚠️ §4.3 + §8 carry pre-build claims disproved on 2026-07-18; see the tidy note at its head) |
| Restoration research | `docs/RESTORATION-RESEARCH-2026-06-21.md` (capability checklist + tiered plan) |
| Bleeding-edge research | `docs/BLEEDING-EDGE-RESEARCH-2026-06.md` (diffusion VSR — Starlight/SeedVR2/FlashVSR; experiment via ComfyUI; TensorRT = in-arch track) |
| Diffusion experiment guide | `docs/COMFYUI-DIFFUSION-EXPERIMENT-GUIDE.md` (run SeedVR2/FlashVSR on 12 GB, A/B vs SPAN) |
| ComfyUI setup script | `setup-comfyui-experiment.ps1` (root — runnable; installs ComfyUI portable + SeedVR2 + FlashVSR nodes) |
| Initial review | `_archive/REVIEW-2026-06-20.md` (first code-review/state audit — historical) |
| Doc layout | Root = live entry points (`CLAUDE.md`, `ROADMAP-next-round.md`, `APPROACH.md`, `design.md`). `docs/` = research + design rationale. `_archive/` = superseded/historical + dated pre-edit snapshots. |
| vs-mlrt | https://github.com/AmusementClub/vs-mlrt |
| Models | https://openmodeldb.info — 2xLiveActionV1_SPAN, DPIR, SCUNet, RealWebPhoto/NomosWebPhoto (ONNX) |
| VapourSynth | R76 portable (wheel + embedded CPython 3.12; installed into `bin/vs`) |
| Live-action model | `2xLiveActionV1_SPAN` by jcj83429 (CC-BY-NC-SA), fetched on first use |
| Test inputs | Nic to nominate one home-movie file + one film file for the validation run |
