# BACKLOG — Comet Enhancer

_Single source of truth for what is open. Updated 2026-08-15 (v0.11.2)._

**This file replaces `ROADMAP-next-round.md` as the working backlog.** That file's central
build-vs-buy thesis is dead (Topaz shipped automatic Dust & Scratch repair in May 2025; Adobe
announced the Topaz acquisition on 25 June 2026), and the project's own CLAUDE.md already says so.
It is kept only as history — do not plan from it.

---

## BLUF

- **v0.11.2 closes eleven real defects**, two of them Critical, and adds the three things a local
  image enhancer is expected to do and this one silently did not: keep EXIF, keep transparency,
  and fail fast on a path Windows cannot write.
- **The validation gate is still the only thing that matters.** Open since 13 June — **nine weeks,
  five minor versions, five deferrals.** Nic settled the cohort question on 15 August (see G-1), so
  the excuse is gone. Nothing in PhotoLab starts until it runs.
- **Upscayl is not a threat and not a source of code.** It is AGPL-3.0 (unusable under the Tier-1
  ceiling), it is a pure upscaler with no restoration, colourisation or video, and its desktop app
  has not shipped a release since December 2024. What it *was* worth is four mechanisms, three of
  which are now built.
- **Comet Enhancer CAN be open-sourced — an earlier version of this line said otherwise and was
  wrong.** It treated the CC-BY-NC-SA model as a bar to publishing the repository. The repo
  contains no weights and no third-party code, and NonCommercial binds *use*, so it is a
  labelling obligation, not a publication blocker. `LICENSE` (MIT), `THIRD-PARTY-NOTICES.md`, CC
  attribution and the UI warning are now in place. `tools/check.py --public` still fails while
  the NC model is referenced — that gate now means "this build is not all-Tier-1", not "this
  project may not be published". See the correction at the head of `LICENCES.md`.

---

## G — Gates (nothing downstream moves until these clear)

### G-1 · M0-A validation gate — **cohort settled 15 Aug, run still owed** 🔴

**Decision (Nic, 2026-08-15): substitute ten real scanned photographs** — mixed mono and colour,
real degradation, any source — and record the substitution as a stated limitation in the verdict
file. The gate then measures the pipeline honestly; it just does not measure *the archive*.

This resolves the blocker recorded on 2 August, when a full scan of C: (952 GB) and D: (954 GB)
found no family photo archive on the dev machine.

**What is still owed, and only Nic can do it:** a blinded forced-choice judgement of ten real
photographs through the GUI, plus one real home-movie clip through the video path. Everything else
in this backlog is downstream of it.

**Be precise about what is and is not proven, or this reads as boilerplate and gets skipped again:**

| | Status |
|---|---|
| Video path | **Synthetic only.** Every logged render is a ≤2 s, ~320×240 `testsrc`. Nobody has watched a frame of Nic's footage come out of this app. |
| Image path | **Real pixels, no human judgement.** Genuine multi-megapixel stills have been through the real GPU stack, so the *plumbing* is measured. **Nobody has looked at a real photo and said "that's better".** Mechanism ≠ merit. |

**The pattern to name honestly:** each round the gate is deferred, a well-scoped build takes its
place, and that build's own first-run bugs get found instead. v0.10.0 found four pre-existing bugs.
v0.11.1 found one that had shipped broken for two releases. **v0.11.2 found eleven** — including an
integrity guard missing from one of four sibling functions, and six UI calls that could strand the
app with every button disabled. Every one of those would have surfaced in a single real gate run in
June. This is now the sixth consecutive round in which building substituted for testing.

### G-2 · Install and run v0.11.2

v0.11.1 was built but **never installed or run** (`update.ps1 -Install -Launch`). v0.11.2 has not
been built at all. The AI path is only reachable from a frozen build, so an unrun installer is an
untested release. Do this before G-1, in the same sitting.

---

## What Upscayl was worth (assessed 2026-08-15)

Full licence findings in `LICENCES.md`. Verdict: **borrow four mechanisms, take no code.**

| Their mechanism | Verdict here |
|---|---|
| Metadata re-attached by a **separate post-render pass**, decoupled from the engine | ✅ **Built** (D-1). They use `exiftool`; we splice the EXIF block in pure stdlib, and additionally neutralise Orientation — which their approach does not, and which would double-rotate every phone photo in our pipeline because we physically rotate the pixels. |
| Alpha handling | ✅ **Built, better** (D-2). Their #1 recurring complaint is that alpha is only *bilinearly stretched*; ours was worse — silently discarded. Now resampled with Spline and merged back. Measured: transition band 1,764 px vs bilinear's 2,116, i.e. a crisper cut-out edge. |
| Raw GPU capability report surfaced with a **one-click Copy** button | ✅ **Built** (F-1). Cheap, and it turns "it doesn't work on my GPU" into something answerable. |
| Explicit **long-path guard** with an actionable message | ✅ **Built** (D-3). |
| Their notorious silent failure — child runs to 100%, writes nothing, surfaces later as a confusing downstream error | ⚠️ We had **the same bug class** in `_render_ai` (D-4). Now fixed. Their open issue #493 has been unresolved since September 2023. |
| Two-pass "Double Upscayl" chaining for effective 16× | ⏸️ **Backlogged (B-1)** — genuinely additive, but our megapixel guard measures the intermediate, so it needs a design pass, not a copy. |
| Zero-manifest custom-model folder scan | ⏸️ **Backlogged (B-2)** — nicer than our single-file picker, low value for one user. |
| TTA mode (8× cost, small quality gain) | ⏸️ **Backlogged (B-3).** |
| Their model set | ❌ **Nothing to take.** Two of their seven defaults are CC-BY-NC-SA and three have no documented provenance. Ours are cleaner. |
| Their code | ❌ **AGPL-3.0.** Cannot be used, cannot be bundled. |

---

## D — Defects

### Fixed in v0.11.4 — the backlog cleared, including the one I refused to touch blind

| # | Sev | What was wrong |
|---|---|---|
| D-13 | **Major** | **Every HD AI video render decoded with the wrong colour matrix.** The `.vpy` stamped 709 for HD, ffmpeg was told nothing, and y4m carries no matrix (`ffprobe` reports `color_space=unknown`; vspipe emits no `XCOLORRANGE` either). The previous note assumed ffmpeg's resolution heuristic happened to mirror the template's — **measured on 2026-08-15, that is false.** ffmpeg assumes BT.601 *regardless of resolution*: SD agreed by luck (PSNR ∞), HD was **27.47 dB** out — the same magnitude the image path measured before it was pinned. Now the matrix is chosen once in Python and used three times (what the `.vpy` converts with, what it stamps, what ffmpeg reads), `range_s` is explicit, and the output carries `-colorspace` so a player cannot fall back to its own guess after an upscale turns SD into HD dimensions. |
| D-15 | Minor | The copied EXIF kept the source's **IFD1 thumbnail** — so Explorer and any gallery trusting the embedded preview showed the *un-enhanced* original while the file itself was the new one. Worse than no thumbnail for a restoration tool: it looks like the render did nothing. IFD1 is now unlinked; length and every other offset unchanged. |
| D-16 | Minor | `probe_video` had no ok/err contract — a corrupt file silently became "24 fps, 0×0" and surfaced much later as a confusing ffmpeg error. Now matches `probe_image`. |
| D-17 | Minor | `stab_work` leaked whenever the main encode stalled: `drop_temp` sat after `run_streaming`, which *raises* on a stall. Now `try/finally`. |
| D-18 | Minor | Cancelling during stabilise pass 1 did not abort — the guard only skipped the filter rebuild, so execution fell through and ran the **entire main render** the user had just cancelled. |
| D-19 | Minor | Every HTTP request advertised `CometEnhancer/0.3`, eight releases stale. Now pushed in from `APP_VERSION` (pushed, not parsed — a frozen build has no `app.py` to read, and frozen is the only build that downloads anything). |
| D-20 | Minor | Field borders measured **1.28:1** against the card and the fill 1.05:1, both far under WCAG 1.4.11's 3:1 for a UI boundary. New `--border-field` token: 3.13:1 against the surface, 3.30:1 against the fill. |
| D-21 | Minor | No `::placeholder` rule, so placeholder text fell through to the WebView2 default — tuned for light backgrounds, near-invisible on a near-black field. Now `--text-tertiary` at 5.86:1. |
| D-22 | Minor | Preset cards and the Fit/1:1 toggle conveyed selection by CSS class only, so every option announced identically to assistive tech. Now `aria-pressed`. |
| D-23 | Minor | `role="tab"` promises arrow-key navigation; there was none, so a screen-reader user pressed the keys the role told them to and nothing happened. Roving tabindex + Left/Right/Home/End. |
| P-12 | Minor | `build\` had no stale-handle protection (`dist\` did). Intermediates now go to `%TEMP%` — nothing there needs to persist, and it stops OneDrive syncing thousands of throwaway files. |
| P-13 | Minor | `build.ps1` killed a running instance without verifying it died; `update.ps1` verified. Now both do. |
| P-15 | Minor | WebView2 Runtime was assumed. Missing, the app died with a stack trace or a blank frame — looking like a broken app rather than a missing Windows component. Now checked at startup with a message naming the fix. |

### Deliberately NOT closed, with reasons

| # | Why it stays open |
|---|---|
| D-14 | **TIFF EXIF.** JPEG and PNG splice a block; TIFF means rewriting the output's own IFD structure with offset fixups. That is real corruption risk on a user's only copy of a scan, for a niche output format, and I cannot test it against a real render here. It warns clearly instead. |
| D-24 | **AI renders re-encode audio to AAC 192k.** A genuine archival loss, and fixable — but it needs an audio-codec probe and a container-compatibility branch on the AI path, and I have already changed that path's colour handling this release without a GPU to verify against. One unverified change to the proven path per release. |
| P-11 | **Code signing.** A purchase decision, not a code change. |
| P-14 | **AI pack in roaming `%APPDATA%`.** Moving it would strand the existing 2.07 GB pack and force a re-download. That is a migration, not a fix, and it only bites on a domain-joined roaming profile — which this machine is not. |

### Fixed in v0.11.3 — closing out v0.11.2 and hardening the release chain

v0.11.2 was reviewed adversarially (its own author's work, reviewed by someone told to assume it
was over-confident) and the packaging chain was reviewed for the first time. Both found real
things. **The headline: v0.11.2's flagship alpha feature did not work at all for anyone whose
photos are not on the system drive.**

| # | Sev | What was wrong |
|---|---|---|
| D-25 | **Major** | **`os.replace` across volumes silently defeated the whole alpha feature.** The intermediate was built in `make_temp()` (i.e. `%TEMP%`, always C:) and then replaced onto a user-chosen output that can be on D:, an external disk or a NAS. `os.replace` is `MoveFileExW` *without* `MOVEFILE_COPY_ALLOWED`, so it raises `WinError 17` across volumes. The exception was caught and logged, so the render still succeeded and transparency just never came back. For a photo library — the exact thing this app is for — off-system-drive is the normal case, not the edge case. Now built beside the output via `imagemeta.sidecar_tmp`, with a gate and a test that would both have caught it. |
| D-26 | **Major** | **`tools/check.py` counted a skip as a pass.** With `node` absent, the js-syntax gate printed `PASS` and the run still ended "7/7 gates passed", exit 0 — so on any machine without node, the gate built specifically to catch the undeclared-identifier class of bug reported clean while that bug could walk straight through. Skips are now counted and printed separately, and `--strict` makes them fail. |
| D-27 | Minor | Cancel during the post-render steps (alpha merge, EXIF copy) was not honoured — the job reported "Done" and returned a file. |
| D-28 | Minor | The `+alpha` progress note was set from *intent* and never revised, so a failed re-attach showed "…transparency failed" and "+alpha" in the same sentence. |
| D-29 | Minor | `scan_folder` was the one bridge call missed in v0.11.2's sweep: no `.catch()`, so a rejected promise left the folder card reading "Scanning…" forever. |
| D-30 | Minor | EXIF silently no-op'd for TIFF output. Silence reads as "this photo had no EXIF", which is a different and wrong story. Now warns. |
| P-1 | **Major** | **No dependency manifest.** `pywebview` and `Pillow` were imported but never installed or checked by either build script, so the build was reproducible only on a machine that already had them for undocumented reasons. Added `requirements.txt`; `update.ps1` now import-tests them during preflight. |
| P-2 | Major | The installer had **no `AppMutex`**, so its only protection against installing over a running instance was `update.ps1`'s external `Stop-Process`. Run the compiled installer any other way and it would overwrite a locked exe. Added, with a matching named mutex in `app.py` and a parity gate — two string literals in two files with no compiler to catch drift. |
| P-3 | Minor | `update.ps1`'s preflight syntax check omitted `core/imagemeta.py` — the newest, most load-bearing module, and the one whose absence `enhance_core`'s `try/except` does *not* cover (it catches `ImportError`, not `SyntaxError`). |
| P-4 | Minor | `update.ps1` rewrote `installer.iss` with `-Encoding ASCII`, which silently replaces any non-ASCII byte with `?`. Harmless today (the file is pure ASCII) but it is the exact round-trip mojibake trap already logged against this project. Now UTF-8 without BOM. |
| P-5 | Minor | `$isccLog` was referenced but never assigned in the "ISCC reported success but produced no exe" branch — throwing away the only useful evidence in the most confusing failure case. |
| P-6 | Minor | `pip install pyinstaller` and `make_logo.py` both discarded their exit codes. A bare native call does *not* trip `$ErrorActionPreference='Stop'`, so a crash was stepped over and the build shipped stale icons. |
| P-7 | Minor | `build.ps1` used `exit 1` for "Inno Setup not found" while everything else throws — closing the whole console window when run interactively. |
| P-8 | Minor | The compiled exe carried **no Win32 VERSIONINFO** — a blank Details tab in Explorer, which reads as suspicious and gives support nothing to ask for. Now generated from `APP_VERSION`. |
| P-9 | Minor | `--add-data core;core` bundled `__pycache__`, shipping `.pyc` files for **two different Python versions** (3.10 and 3.12) that had happened to import the modules. Bloat, now cleaned pre-build. |
| P-10 | Minor | `ai_deps` had no `--hidden-import` while `enhance_core` did, despite being structurally identical. Inert today; `imagemeta` is proof this project's PyInstaller does not always resolve imports the "should just work" way. |

`update.ps1` now also runs `tools/check.py` during preflight, so a build cannot be produced from
a tree that fails the gates.

### Fixed in v0.11.2

| # | Sev | What was wrong |
|---|---|---|
| D-4 | **Critical** | `_render_ai` had no output-integrity guard. `render()`, `render_compare()` and `_render_compare_ai()` all check `duration < 0.1`; `_render_ai` returns early from `render()` and never reached it. A start point past EOF produces a small-but-non-zero container with no frames (measured 2026-06-13: ~835 bytes, rc=0) which passes rc, `isfile` and `getsize` — and `looks_blank()` **fails open** on it, because with no duration there is nothing to sample. A junk file was reported as a successful render. |
| D-5 | **Critical** | Six UI bridge calls set a busy state then handled only a *resolved* `{error}`, with no `.catch()`. A genuinely rejected promise left `setRunning(false)` unrun: every primary button disabled, progress stuck on "Starting…", and Cancel — same unguarded pattern — unable to help. Only a restart recovered. All routed through one `bridge()` helper; a gate now blocks the shape from returning. |
| D-6 | Major | The stall watchdog used a bare `proc.terminate()`, which reaps only the `cmd.exe` wrapper and leaves `vspipe`/`ffmpeg` holding the GPU, the output file and the pipe. `cancel_all()` was fixed for exactly this in v0.10.0; the stall path kept the old pattern. Tree-kill extracted to `_kill_tree()` and used by both. |
| D-7 | Major | Settings read-modify-write race. The lock covered the write only, so two concurrent bridge calls both read the same dict and the later write silently discarded the earlier change. Now one `update_settings()` under a single lock — **plus** atomic `.part` → `os.replace`, so a crash mid-write can no longer truncate every profile and preference to nothing. |
| D-8 | Major | 7z archives were extracted with no path-traversal guard. Two of the four extract **straight into the AI root and the VapourSynth plugins directory** — folders whose DLLs are then loaded and executed. (`zipfile.extractall` sanitises member paths itself, so the .zip route was already covered; 7zr is an external binary and was simply trusted.) Now listed and validated before extraction. |
| D-9 | Major | The video OOM detector checked `cudamalloc` — dead weight; this app has no CUDA path — and **missed `d3d12`/`dxgi`, the tokens DirectML actually emits**. A real VRAM exhaustion fell through to a generic failure instead of the actionable hint. The image path already had it right; both now share `_OOM_TOKENS`. |
| D-10 | Minor | `--ok` was referenced in CSS and defined nowhere. The fallback meant the only "done" tick in the app was painted a different green from every other success indicator, for a year, without ever looking broken. |
| D-11 | Minor | A dead 4×-model constant, declared and never read, whose comment implied it drove the megapixel guard — the exact leftover-from-a-rename shape that caused the v0.10.0 ReferenceError. Deleted; a grep gate keeps it out. |
| D-12 | Minor | `open_path`/`open_file` swallowed every exception with no log line, so a failed "reveal in folder" was undiagnosable. |
| D-1 | **Feature-defect** | **EXIF was stripped from every enhanced image.** Not a conversion loss — ffmpeg's input is a bare y4m pipe, so the source file never reaches the process that writes the output and there was no metadata to map even in principle. Camera, lens, capture date, GPS and copyright were all lost on every single photo. Now re-attached, with Orientation neutralised. |
| D-2 | **Feature-defect** | **Transparency was silently discarded.** The clip is forced to `YUV444P16`, a format family with no alpha plane. A transparent PNG came back opaque with no warning. Now resampled from the original and merged back (PNG/TIFF); JPEG warns instead of failing quietly. |
| D-3 | **Feature-defect** | No Windows MAX_PATH guard. Batch mode writes to `<source>\enhanced\`, so a deep OneDrive tree plus a long camera filename reached the limit in ordinary use and died with a bare `WinError 3` from inside ffmpeg — **after** the render. Now fails in milliseconds with a message that names the real problem. |

### Open

| # | Sev | What | Why it is not fixed yet |
|---|---|---|---|
| D-13 | Major | **Video AI y4m colour tags are agreed by coincidence, not by contract.** The image path pins matrix and range on both the write and read sides (measured: PSNR ∞ matched vs 27 dB mismatched). The video path sets `matrix_s` only — no `range_s`, and no `in_color_matrix`/`in_range` on ffmpeg's read side. It appears not to bite because ffmpeg's own resolution-based default happens to mirror the template's `clip.height > 600` heuristic. **Deliberately not changed blind.** The video AI path is the one thing proven end-to-end on real hardware, and editing its filter chain without a GPU here is precisely how this project has shipped bugs before. Make it explicit at the next host-verified opportunity. |
| D-14 | Minor | EXIF is still not re-attached to **TIFF** output (JPEG and PNG are) — TIFF metadata means editing the output's own IFD structure, not splicing a block. As of v0.11.3 the user is at least *told* rather than left to assume the photo had no EXIF. |
| P-11 | **Major** | **Nothing is code-signed.** Dormant while Nic builds and installs locally (no Mark-of-the-Web). The moment an installer crosses a network boundary — emailed, OneDrive-shared, downloaded — SmartScreen shows "Windows protected your PC", and "unsigned + downloads binaries + side-loads DLLs" is a textbook AV heuristic profile. Needs a certificate (or Azure Trusted Signing), which is a purchase decision, not a code change. |
| P-12 | Minor | `build\` has no stale-directory-handle protection, though `dist\` does. Same WinError 32 class the project already fixed once; would surface as an opaque PyInstaller failure rather than a clean message. Simplest fix is an unconditional `--workpath` in `%TEMP%`. |
| P-13 | Minor | `build.ps1`'s standalone path kills a running instance without re-verifying it died; `update.ps1` does verify. Only reachable via the documented `.\build.ps1` entry point. |
| P-14 | Minor | The ~2 GB AI pack lands in `%APPDATA%` (roaming) rather than `%LOCALAPPDATA%`. Irrelevant on this machine; a real problem under a domain-joined roaming profile. |
| P-15 | Minor | WebView2 Runtime is assumed, never checked. Ships with Windows 11; not guaranteed on older Windows 10. Only matters if the app leaves this machine. |
| D-15 | Minor | A copied EXIF block retains the source's **IFD1 thumbnail**, which now shows the un-enhanced image. Harmless (most viewers regenerate) but stale. |
| D-16 | Minor | `probe_video()` has no ok/err contract — a corrupt input returns plausible defaults (`fps=24.0, width=0`) as if real. Not a false success (later guards catch it) but it genericises an error that could have been specific. `probe_image()` does this correctly; copy that shape. |
| D-17 | Minor | `stab_work` temp dir leaks if the main encode stalls — `drop_temp()` sits after `run_streaming()` with no `try/finally`. Survives until the 6-hourly sweep. |
| D-18 | Minor | Cancelling during stabilise-detect does not abort; it skips the filter rebuild but falls through and starts the full render anyway. |
| D-19 | Minor | `ai_deps.py` advertises `User-Agent: CometEnhancer/0.3` on every HTTP request. Cosmetic, but it is version drift of the kind that has bitten this project. |
| D-20 | Minor | Form-field borders measure ~1.28:1 against the card surface (WCAG 1.4.11 wants 3:1 for UI boundaries). Softened in practice by the chevron and adjacent labels. |
| D-21 | Minor | No `::placeholder` rule and no `color-scheme: dark`, so placeholder colour falls through to the WebView2 default against a near-black fill. **Suspected, not measured** — needs a look at the running app. |
| D-22 | Minor | `.preset-card.active` and `.seg-btn.active` convey selection by CSS class only; no `aria-pressed`. The mode toggle already does this correctly — copy that. |
| D-23 | Minor | `role="tab"` elements have no arrow-key roving tabindex, which the role implies. |
| D-24 | Low | AI renders always re-encode audio to AAC 192k. Fine for previews, avoidable loss when archiving. |

---

## P — PhotoLab v0.12.0 (all blocked on G-1)

Per `docs/photolab-plan-2026-08-02/PLAN-REVISION-2026-08-02.md`: **~48 h median, 11 milestones +
M5.5, ~255 MB footprint.** Decisions of record: Tier-1 licences only · ONNX/vs-mlrt only, no second
runtime · colourisation stays in on DDColor-Tiny.

| M | What | Note |
|---|---|---|
| M0 | Validation gate + 8 mechanical probes + fetch integrity | **= G-1.** Hard block. |
| M1 | Licence quarantine + non-Tier-1 grep gate | ⚠️ **Partly done in v0.11.2** — `LICENCES.md` + `tools/check.py --public` exist and the gate is red. The *removal* is not done, and should not be until the replacement is proven (see L-1). |
| M2 | Two pre-existing defects + three WCAG failures | ✅ **Done in v0.11.2** (D-10, D-11, and the contrast/forced-colors work). |
| M3 | Two-backend split + `{DEGRADE}` stage (RealPLKSR trio) | |
| M5 | DDColor-Tiny colourise stage | **Branch point.** Fat-tailed: 10 h. |
| M5.5 | Blinded human colour verdict | Hard dependency of M6. |
| M6 | Option 3 orchestrator: restoration master + two derivatives | |
| M7 | Provenance: sidecar schema 1, C2PA, IPTC | Needs `c2pa-python==0.37.2`, not yet installed. |
| M8–M9 | Images-mode controls · result surfaces | |
| M10–M11 | In-app Check mode · release | |

**Expiring:** the 1 Aug line-number index in `BUILD-PLAN.md` §2 **expires 26 September 2026**. If
M3 has not started by then, re-derive the anchors from source rather than trusting them.

---

## L — Licence

| # | What |
|---|---|
| L-1 | 🔴 **`2xLiveActionV1_SPAN` is CC-BY-NC-SA and is in the shipping set.** NC binds *use*, so fetch-on-first-use does not cure it. **Not deleted on purpose** — it is the only working live-action video upscaler, and the Apache-2.0 replacement depends on an unverified DirectML 4-D `GridSample` probe. Expect a **quality regression** when it lands: this is a licence-driven downgrade, not parity. Enforced by `tools/check.py --public`. |
| L-2 | vs-mlrt is **GPL-3.0**. Keep it strictly behind the out-of-process `vspipe` boundary — that is the argument that holds. Never import it in-process. |
| L-3 | Two DirectML op questions remain unverified: `Einsum` (moot while SCUNet stays dropped) and 4-D `GridSample` (blocks L-1). |

---

## B — Backlogged ideas (not scheduled)

| # | What | Why not now |
|---|---|---|
| B-1 | Two-pass chaining for effective 8×/16× | Our MP guard measures the intermediate, so this needs a design pass, not a copy of Upscayl's approach. |
| B-2 | Custom-model **folder** scan instead of a single-file picker | Nicer, but marginal for a single user. |
| B-3 | TTA mode | 8× the render time for a modest gain, on a backend that is already slow. |
| B-4 | File-size targeting for JPEG | Deliberately deferred in v0.11.0; separate mechanism. |
| B-5 | ICC profile preservation | Adjacent to D-1 and more involved than EXIF. Matters for print. |
| B-6 | arnndn / DeepFilterNet audio tier | Next step past the v0.9.0 ffmpeg-native chain. |
| B-7 | TensorRT backend | Right on **maintenance** grounds only. It would *lose* the `DFT` op, and vs-mlrt's TRT path needs Python `onnx` — impossible in the numpy-free embedded interpreter. |

---

## Permanently out of scope

- **Dust / scratch / crease detection.** ARTeFACT (WACV 2025) reports best binary damage mIoU
  **0.65** and multiclass F1 **< 0.30**; the authors' own conclusion is that models *"fail to
  robustly predict where the damage is even after supervised training."* The only alternative
  detector (BOPBTL, 2020) has unauditable training data, a README that **contradicts itself on
  licence**, and a 2-input inpainter that `vsort` rejects regardless. **Closed, not deferred.**
- **Heavy human-in-the-loop restoration inside the app.** Runs outside it, in ComfyUI/Krita — see
  `COMFYUI-TRACK.md`. Honest budget there: **45–90 min per badly damaged photo**; masking, not
  compute, is the bottleneck.
- **NR-IQA as a quality gate.** Externally validated: against human scores, NIQE correlates
  **0.164**, PI 0.206, MANIQA 0.361, MUSIQ 0.376 (arXiv 2603.05010, CVPR 2026). It rewards
  hallucination. Never a gate.

---

## Tooling notes

- `py tools\check.py` — 9 static gates, ~2 s, no GPU needed. `--public` adds the licence gate
  (currently **red**, by design). `--strict` turns a skipped gate into a failure; use it in CI.
  A skip is no longer counted as a pass.
- `py tools\test_imagemeta.py` — 52 checks on EXIF, alpha and cross-volume temp placement.
  Install Pillow first, or the read-back checks downgrade to self-checked and say so.
- `py -m pip install -r requirements.txt` — pywebview, PyInstaller, Pillow. `update.ps1`
  import-tests these during preflight, and also runs `tools/check.py`, so a build cannot be
  produced from a tree that fails the gates.
- **`semgrep` must never appear bare in a check.** It installs (1.172.0) but exits **127** on
  native Windows, which reads as a skip rather than a failure. pip-audit 2.10.1, gitleaks 8.30.1
  and osv-scanner 2.4.0 are installed and work.
