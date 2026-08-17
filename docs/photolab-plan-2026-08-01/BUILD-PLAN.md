# BUILD-PLAN — Comet Enhancer "PhotoLab", v0.11.0 → v0.12.0

**Date:** 1 August 2026 · **Mode:** Plan-only — no code until Nic says "yes, build it"
**Binding inputs:** `CHARTER.md` (F1/F2/F3, pipeline contract R1–R5) · `analysis/01-architecture/ARCHITECTURE.md` (§H Option 3 accepted; "Buy these decisions now" settled; "Things I assumed rather than read" is Milestone 0's input) · `analysis/01-architecture/STACK-DECISION.md` (Verified pins; Unverified and gating) · `analysis/02-ux/UX-SPEC.md` (§6 tokens are the single source of truth for UI work) · **`analysis/03-plan/SECURITY-AUDIT.md` (all 25 findings SC-*/PR-*/AR-*/CMD-*/WV-*/BL-*/LI-* are binding on the milestone that owns them; the §10 handover list maps each to its milestone, and §8 below records the disposition of every one)**
**Target source:** `<repo>` @ v0.11.0, read this session at `/mnt/user-data/uploads/App Development/comet-enhancer/`

**This is an increment, not a rewrite.** Every milestone below names the file, the function and the current line region. `render_image()` (`core/enhance_core.py:1836-2035`) stays the tested unit throughout; nothing in this plan reimplements the bit-exact `vspipe → y4m → ffmpeg` path proven at `enhance_core.py:1464-1469`.

**Line numbers are against the v0.11.0 source as staged.** They will drift as milestones land. Each milestone names the *function* as well as the region so a drifted number is recoverable. **This plan's line-number index expires eight weeks from authoring: if M3 has not started by 26 September 2026, re-derive §2 from source rather than trusting the anchors** (RT-2 A-9 / RT-3 J1 — the measured half-life of a planning document in this repo is five weeks).

---

## OPEN DECISIONS FOR NIC

Three questions the red team raised that this resolution pass **deliberately did not answer**. Each is a real fork with real consequences, and none of them is the planner's to pick. They are at the top of the file because two of them change what the rest of the file is for.

---

### OD-1 — Does colourisation belong in this increment at all? *(RT-3 Critical 3)*

**The finding.** `CHARTER.md:60` excludes LaMa with this reasoning: *"LaMa's value **is** the brush. Use Krita AI Diffusion or IOPaint standalone for the ~20–40 badly damaged photos: ~5 hours, versus building a mask canvas."* That is: *the capability requires human input the app cannot provide, therefore use a standalone tool.* The identical test applied to DDColor gives the identical answer, and it was never run. From the charter's own text (`:101`) and UX-SPEC §3.4's `ColourisePanel` copy: *"It guesses. No hints, no reference photo, no palette. **You cannot tell it a colour.**"* and *"Uniforms, flags, badges, a dress someone remembers. Those are facts and it has none. **Fix them by hand.**"* "Fix them by hand" means Photoshop, Krita or Affinity — so the deliverable of the most expensive feature in the plan is *an input to a manual process performed in a different application*.

Meanwhile `CHARTER.md:105` (R5) requires colour to ship *"as a clearly separate interpretive artefact alongside the mono restoration, **not as the primary**"* — and colourisation consumes **~20 of the 58 hours** (M5 10 h · M0-B1/B3 1.5 h · M6 Pass B′ ~3 h · M7 chroma rows ~1 h · M8 ColourisePanel ~2 h · M9 two compare pairs ~2 h), **980 MB of the 1,050 MB footprint**, the plan's only branch point, and the only milestone that can be voided.

**The one number that decides it is recorded nowhere.** No artefact — not `CHARTER.md`, not `ARCHITECTURE.md`, not `UX-SPEC.md`, not this plan — states **how many monochrome photos are in the archive**. Counting takes minutes. Under roughly 100, the per-photo manual alternative is cheaper by an order of magnitude and OD-1's option (b) wins on arithmetic alone. Over roughly 500, option (a) is obviously right. The decision is currently being made without the number.

| Option | What it costs | What it buys |
|---|---|---|
| **(a) Proceed as planned** | ~20 h, 980 MB, the footprint breach (see `footprint-delta-under-limit`), the M5 fat tail with its 12-hour escalation trigger, and the branch point at M0-B1 | The full charter capability. If the archive has many monochrome photos and the colour output passes M5.5, this is the right answer and the rest of the plan already supports it. |
| **(b) Drop colourisation; ship degradation removal + Real-ESRGAN only** | Loses the charter's stated colour capability; M5, M5.5, Pass B′, the ColourisePanel, two compare pairs and two refusals are cut | ~14 h instead of ~58 · **~186 MB, no guardrail breach and no unit argument** · no branch point · no 980 MB blob of contested provenance at the centre of a provenance feature · still closes the half of `CHARTER.md:12`'s capability gap that carries no interpretive risk |
| **(c) Defer until the mono count is known** | Costs the time it takes to count, and pauses M5 planning | Makes the decision on evidence. M0–M4 are unaffected either way, so nothing is blocked by deferring this specific question — it only has to be answered before M5 starts. |

**Consequence of not choosing:** (a) happens by default, which is the outcome least supported by evidence.

---

### OD-2 — What happens to Option 3 if BestSource cannot open a TIFF? *(RT-2 C-3's red branch)*

**The finding.** `probe-bestsource-opens-16bit-tiff` is now an M0 gating probe (see §2 M0-B6). Nobody has established that `core.bs.VideoSource` can open a TIFF at all: CLAUDE.md v0.10.0 records only *"BestSource opens stills (PNG→RGB24, JPEG→YUV420P8; **no `imwri`**)"*. Option 3's Pass B and Pass B′ both re-enter `render_image`, whose first `.vpy` line is BestSource against the master. It will *probably* work — ffmpeg's TIFF decoder handles rgb48le and the `image2` demuxer handles single frames — and "probably" is the standard this project has been burned by four times.

**The probe now fires at M0 instead of ~28 h downstream. What the red branch does is Nic's call.**

| Option | What it costs | What it buys |
|---|---|---|
| **(a) 16-bit PNG master (`rgb48be`)** | Larger files than deflate-compressed TIFF; the artefact naming and UX-SPEC §7.4 plan line change | `rgb48be` is **already the app's deep default and already proven through BestSource**. This retires C-3 entirely and is arguably the right default regardless (RT-2 D-5). Cheapest branch by a wide margin. |
| **(b) Fall back to Option 1** (all stages in one `.vpy`, `ARCHITECTURE.md:388-393`) | Loses the on-disk intermediate — which was the *entire* argument for Option 3, and the argument was CHARTER F1 and F3: Nic cannot judge the cleaner independently of the colouriser without a master he can open | Known-good architecture, no new format risk |
| **(c) Add an `imwri`-class reader** | A new VapourSynth plugin, a new licence review, a new fetch, a new pin | A real TIFF reader. Almost certainly not worth it against (a). |

**Recommendation on record, not a decision:** (a). It is cheaper than the probe it replaces. But Option 3 was *scored and accepted* with a TIFF master, and changing the accepted architecture's artefact format is a charter-level change, not a plan-level one.

---

### OD-3 — What would make the gate undeferrable? *(RT-3 Critical 2)*

**The finding, and it is uncomfortable.** The plan's central anti-deferral investment — the rung-1 frozen harness, *"the highest-leverage 1.5 h in the plan"* — rests on a diagnosis that is **measurably wrong by roughly two orders of magnitude**.

`CLAUDE.md:114` wrote: *"This build-install friction is **a plausible reason** the validation gate went unrun for 32 days."* That is a hedge. §4.2 of this plan promoted it to a premise: *"That sentence is the design brief for the harness."* Now measure the friction from the same file — `CLAUDE.md:18`: *"`update.ps1` is now the normal path (preflight → version-sync → build → optional silent install+launch, **~30 s**)"*, and the v0.10.0 row: *"**26 s**"*.

**A 26–30 second command is not a credible explanation for a seven-week, four-minor-version deferral.** The harness is still worth building — it genuinely reduces the cost of the *automated* checks, which is a real and different benefit, and §6's 1.6×→1.2× arithmetic applies there honestly. But it is not the anti-deferral mechanism it was sold as, and if the real mechanism is left undiagnosed the gate goes unrun a fifth time with a harness sitting next to it.

**The real question, framed properly:** *agent-hours are free and Nic-hours are scarce.* Every task that consumes only agent-hours can run tonight; every task requiring Nic competes with a four-month-old and overdue client work. The system will therefore *systematically* substitute agent-work for Nic-work — and a well-scoped greenfield build is the maximum-agent-hours, zero-Nic-hours option on the board. That is a resource-allocation gradient, not a friction problem, and no amount of harness fixes a gradient. Note also that the gate is the **only** action in this project with a locally negative expected payoff for the builder: building produces a version bump and visible progress; running the gate produces either confirmation or a result that invalidates months of work.

| Option | What it costs | What it buys |
|---|---|---|
| **(a) Keep the plan as written and rely on M0 being first** | Nothing extra | Nothing new. This is what was tried four times. |
| **(b) A date, owned by something other than the planner** | One scheduled task | *"M0-A verdict by \<date\>"* on the charter, plus a weekly scheduled task that reports **"verdict file: ABSENT, day N"** into a channel Nic reads. Converts silent deferral into a visible, externally-owned counter. Hours are not a commitment to anything; a date is. |
| **(c) Make the app refuse Images mode without a verdict** | ~1 h, moved **forward** from M10 into M2 | UX-SPEC Flow A already designs exactly this — the lock line and the permanent "not done" badge. It is the strongest anti-deferral mechanism in the whole design and it is currently scheduled **eleventh, after everything it was meant to gate** (RT-3 m1). Moving the narrow behaviour (verdict-file check on launch + lock line + badge) to M2 costs ~1 h and does the job. |
| **(d) Cut the committed plan to PLAN-A** | Everything from M3 up is re-derived after the verdict, against then-current source | ~8.5 h dev + 0.8 h Nic: M0 (harness + gate + B1) → M1 → M2 → ship v0.11.1. Fixes a live crash, closes a licence exposure, produces the verdict artefact. A 1,275-line plan that must survive a gate it has not passed is an asset that decays, and it creates sunk-cost pressure to proceed. |

**(b) and (c) are compatible with (a) and with each other, and both are cheap. (d) is a different shape of commitment.** Not choosing means (a).

---

## §1 Milestone table

| id | name | files touched | depends-on | check ids | rollback |
|---|---|---|---|---|---|
| **M0** | **HARD BLOCK — validation gate, eight mechanical probes, and the fetch-integrity gate (M0-C)** | new `tools/gate/run_gate.py`, `tools/gate/judge.html`, `tools/harness/frozen.py`, `tools/harness/planes.py`, `tools/probes/*.py`, `tools/checks/*.py`, `tools/pin.py`; **plus M0-C, which DOES modify `core/ai_deps.py` and `core/enhance_core.py:107,118` and `build.ps1` — see §2 M0-C** | — | `gate-verdict-schema`, `gate-verdict-present`, `gate-verdict-passed`, `gate-verdict-cohort-recorded`, `gate-blind-protocol`, `milestone-dependency-graph-enforced`, `probe-ddcolor-flexible-inference`, `probe-bestsource-opens-16bit-tiff`, `probe-ddcolor-variants`, `probe-colourise-upscale-coresident-vram`, `probe-vsmlrt-models-present`, `probe-ddcolor-ab-range`, `probe-image-ram-constants`, `ram-probe-sanity-vs-machine-total`, `probe-fp16-flatness`, `lab-groundtruth-selftest`, `float-plane-extraction-harness-exists`, `supply-pins-complete`, `supply-no-floating-resolution`, `supply-https-only`, `supply-7zr-pinned`, `toolpath-no-batch-extensions`, `extract-allowlist`, `onnx-no-external-data`, `build-frozen-selftest`, `build-pip-step-checks-exitcode`, `c2pa-collect-binaries-present` | Delete `tools/`. M0-A/B have zero app-source delta. M0-C is revertable as one commit; reverting it restores the unverified `_resolve_asset` fetch path, which is why every one of its checks is written as an inverted grep. |
| **M1** | **F2 licence quarantine + non-Tier-1 grep gate** | `core/ai_deps.py:111-129`, `core/enhance_core.py:722-730`, `ui/index.html:294,321`, `ui/app.js:1242`, new `LICENCES.md`, new `tools/checks/licence_gate.py` | M0 (`gate-verdict-present` only — see §2 M1) | `licence-no-nc-model-ids`, `licence-liveaction-removed`, `licence-tier1-manifest-complete`, `licence-stale-profile-degrades-cleanly` | Pure deletion + one manifest file. Revert the commit. Any user who already fetched the SPAN ONNX keeps a file on disk; the uninstaller sweep is documented, not automated. |
| **M2** | **Two pre-existing defects + three measured WCAG failures** | `ui/app.js:284-286,528-566`, `ui/app.css:17,124-128,136,151,192-193,208,332`, `ui/index.html:33-35` | M0 (`gate-verdict-present`) | `batch-list-renders-no-throw`, `js-no-img-mp-guard-identifier`, `css-no-undefined-var-fallbacks`, `css-contrast-aa-measured`, `css-forced-colors-block-present`, `css-focus-visible-global`, `ui-tokens-match-uxspec` | Revert the commit. Three token hex values change (`--text-tertiary`, `.primary` gradient stops, the batch tick green); nothing else moves on screen. |
| **M3** | **Two-backend split + `{DEGRADE}` stage (SwinIR / SCUNet) + R5 enforced in the engine** | `core/enhance_core.py:1470-1483,1510,1836-2035,2017`, new `_image_degrade_stage()`; `core/ai_deps.py` new `vsmlrt_model_ready()`; `ui/index.html:413`, `ui/app.js` | M0 (`gate-verdict-passed`), M1, M2 | `settings-v011-vpy-byte-identical`, `degrade-vpy-valid`, `degrade-vpy-no-format-braces`, `degrade-model-set-is-1x-only`, `degrade-missing-weight-fails-early`, `backend-split-be32-be16`, `r5-one-stage2-model-enforced-in-engine`, `r5-no-two-generative-slots-in-emitted-vpy`, `flat-backstop-covers-all-model-stages`, `degrade-render-scunet`, `degrade-render-swinir` | Set `imgRestore=off` — the new template slots render to `""`, which reproduces v0.11.0's `.vpy` byte for byte (`settings-v011-vpy-byte-identical` proves it). Full rollback = revert the commit. |
| **M4** | **Real-ESRGAN x4plus as a model-table entry** | `core/ai_deps.py:142-160`, `core/enhance_core.py:1314,1744-1783,1510`, `app.py:125-126`, `ui/index.html:402`, `ui/app.js:284-285` | M3 | `resrgan-model-entry-complete`, `resrgan-batch-rate-key-present`, `resrgan-render-4x-dims`, `resrgan-fp32-not-flat` | Remove the dict entry and the `<option>`. Existing renders unaffected; a saved profile naming `resrgan` degrades through the same path as `licence-stale-profile-degrades-cleanly`. |
| **M5** | **DDColor colourise stage — `std.Expr` Lab chain. BRANCH POINT.** | `core/enhance_core.py:1470-1483`, new `_image_colourise_stage()`, new `_lab_expr_block()`; `core/ai_deps.py` new `DDCOLOR_MODEL` entry; `ui/index.html`, `ui/app.js` | M0 (`probe-ddcolor-flexible-inference` **must be green**), M3 | `colour-expr-matches-groundtruth`, `colour-groundtruth-isolates-resampler`, `colour-cbrt-operand-is-clamped`, `colour-chain-survives-negative-ylin`, `colour-stage-omits-tilesize`, `colour-stage-no-format-braces`, `colour-input-name-literal`, `colour-transfer-props-pinned`, `colour-ab-props-stripped-and-range-pinned`, `colour-ab-upsample-preserves-signed-values`, `colour-no-nan-planes`, `colour-runs-before-upscale`, `colour-unreachable-without-orchestrator`, `r5-no-two-generative-slots-in-emitted-vpy`, `model-assets-commit-pinned` | `imgColourise` defaults off → `{COLOURISE}` renders `""` → v0.11.0 graph. No data transformed. If the branch is taken (see §2 M5) the milestone is void, not rolled back. |
| **M5.5** | **COLOUR VERDICT — blinded human judgement of the colourisation itself. HARD DEPENDENCY OF M6.** | no app source; reuses `tools/gate/run_gate.py`, `tools/gate/judge.html`, the verdict schema module and the M0 judge, with a second `--surface colour` argument and a second question string | M5 | `colour-verdict-passed` | Delete the colour verdict file. Nothing in the app changes. A failed verdict is a result, not a bug — see §2 M5.5. |
| **M6** | **Option 3 orchestrator: restoration master + two derivatives; guard and ETA contract re-fit** | `core/enhance_core.py` new `render_photo_pipeline()`, `_image_mp_guard:1786-1833`, `IMAGE_RAM_FACTOR:1495`; `app.py:125-126,514-592,595-618`; `ui/app.js:105,569-600,1327` | M3, **M5.5** (or M5-void), M5 | `pipeline-writes-declared-artefacts`, `master-tiff-16bit`, `master-depth-independent-of-source`, `master-roundtrip-bounded-16bit`, `master-roundtrip-bitexact-8bit`, `exif-rotation-applied-exactly-once-end-to-end`, `batch-item-failure-skips-not-aborts`, `mp-guard-text-branches`, `batch-eta-const-plus-rate`, `batch-item-event-carries-all-artefacts`, `ram-constants-are-measured`, `ram-model-uses-disjoint-peak-form`, `ram-guard-refuses-nothing-it-refused-before`, `no-shell-pipeline`, `cancel-terminates-without-taskkill`, `ingest-rejects-hostile-paths`, `subprocess-absolute-system-paths`, `flat-backstop-covers-all-model-stages`, `migration-settings-downgrade-safe`, `migration-profiles-schema-tolerant` | `imgKeepMaster=false` + single-artefact mode restores v0.11.0's one-file-out behaviour. `render_image()` is untouched and still directly callable, so the orchestrator can be bypassed entirely. |
| **M7** | **Provenance layer: sidecar schema 1, C2PA, IPTC** | `core/enhance_core.py` inside `render_image` at `:2027-2029`; new `core/provenance.py`; `build.ps1:83-95`; `app.py:514-592` | M6 | `sidecar-written-after-output-ok`, `sidecar-path-is-appended`, `sidecar-no-absolute-paths`, `sidecar-resolves-original-by-hash`, `uxspec-flow-e-amended`, `sidecar-schema-1-valid`, `sidecar-unknown-fields-preserved`, `prov-key-not-in-tree`, `prov-key-per-install`, `prov-no-exif-passthrough`, `prov-manifest-bytes-audited`, `lic-gpl-process-boundary`, `c2pa-absent-from-embedded-python`, `c2pa-collect-binaries-present`, `c2pa-failure-keeps-image`, `iptc-two-distinct-terms` | `imgProvenance=false`. Sidecars are inert files beside the outputs; deleting them loses no app state. C2PA signing writes via `outfile + ".signing.tmp"` → `os.replace`, so a failed sign leaves the unsigned original intact. |
| **M8** | **Images-mode controls (UX-SPEC §3.2–3.4, §3.7, §3.9)** | `ui/index.html:395-480`, `ui/app.css`, `ui/app.js:67-80,178-200,340-400,780-830` | M2, M5, M6 | `ui-refusal-offers-resolve-to-controls`, `ui-damage-repair-single-select`, `ui-colourise-panel-dl-structure`, `ui-aria-describedby-complete`, `ui-narrow-560-no-overflow`, `ui-tokens-match-uxspec` | Revert the commit; the engine keys keep their defaults and the v0.11.0 controls still drive them. |
| **M9** | **Result surfaces: three-way compare, artefact list, provenance drawer (UX-SPEC §3.5, §3.6, §3.8)** | `ui/index.html`, `ui/app.css`, `ui/app.js` (Esc handler, compare block), `app.py:308-366` `image_compare` | M7, M8 | `ui-compare-default-orig-mono`, `ui-drawer-esc-does-not-cancel-job`, `ui-mode-toggle-is-radiogroup`, `ui-status-bar-live-region`, `ui-never-colour-alone`, `prov-untrusted-copy-present`, `webview-open-file-guarded`, `webview-no-remote-content`, `sidecar-read-is-defensive` | Revert. `image_compare`'s signature is unchanged (it already takes two arbitrary paths, `app.py:308`), so the v0.11.0 two-way compare still works. |
| **M10** | **In-app Check mode C1–C5, reading/writing M0's verdict schema** | `ui/index.html:33-35`, `ui/app.js`, `app.py` new `Api.gate_*`, `core/gate.py` (promoted from `tools/gate/run_gate.py`) | M0, M9 | `check-mode-shares-verdict-schema`, `check-mode-blind-payload`, `check-mode-reduced-denominator`, `gate-verdict-schema` | Revert. The M0 harness remains the fallback path for running the gate, so removing Check mode does not remove the ability to re-run the gate. |
| **M11** | **Release: version sync, installer, migration notes, full suite** | `app.py:32`, `installer.iss`, `build.ps1`, `CLAUDE.md`, `LICENCES.md` | all | `version-sync`, `footprint-delta-under-limit`, `installed-end-to-end-artefacts`, `release-installer-attested`, `build-frozen-selftest`, `build-exits-zero-with-stderr-redirected`, `full-suite-green` | Do not ship. The previous installer exe is retained; `update.ps1 -Install` against the v0.11.0 artefact is the documented downgrade. |

---

## §2 Per-milestone detail

---

### M0 — HARD BLOCK: validation gate, eight mechanical probes, and the fetch-integrity gate

**Nothing below M0 may start until M0 exits 0.** The gate check reads a file on disk; it does not read a claim. This is CHARTER F1's mitigation and it is the only thing in this plan that is not negotiable.

**The hard block is now enforced by a check, not by this sentence.** `checks.json` has no `depends_on` field — the dependency structure lives entirely in §1's `depends-on` column and in the sentence above, which is the same artefact class as `ROADMAP-next-round.md:23`'s *"No more building until this happens"*, ignored on 21 June, 15 July, 17 July and 18 July. `milestone-dependency-graph-enforced` reads §1's table and `.state.json` and **exits non-zero if any milestone is recorded done while a predecessor is not**, and fails if any `depends-on` token does not resolve to a real milestone id. A strongly-worded sentence in a markdown file has now been converted into an exit code. (RT-3 Critical 2, mechanism one.)

**M0-A and M0-B modify no application source.** That is deliberate: the gate must measure the *installed v0.11.0*, and any code change to satisfy the gate would invalidate it. **M0-C does modify application source** — it is a gate condition rather than a probe, and §2 M0-C states why it cannot wait.

#### M0-A — the human half

**Goal.** Ten real family photos through the installed v0.11.0, blinded, forced choice, verdict written to disk in a schema a check can read.

**The chicken-and-egg, stated plainly.** UX-SPEC Flow A (§1, screens C1–C5, copy deck §7.8) designs the Check screen — but that screen is *new v0.12.0 UI*, and no v0.12.0 code may be written before M0 passes. Resolution: M0-A ships as a **standalone harness**, not as app UI.

- `tools/gate/run_gate.py` — host CPython. Imports `tools/harness/frozen.py` first (see §4), then `enhance_core`, then `ai_deps`. Reproduces C1–C3 headlessly: takes a folder, draws 10 at random from a recorded seed, calls `core.render_image(p, opts, cb)` once per photo into a run folder, writes a manifest.
- `tools/gate/judge.html` — a static local page opened in the default browser. Reproduces C4/C5 exactly per UX-SPEC §3.10 and §7.8: two images, equal display box, no filenames, no model names, no accent colour near either, `←`/`→` to choose, `Backspace` to undo *with the same left/right assignment* (so undo cannot be used to fish), an `I wasn't sure` checkbox available only after a choice, `ms_to_decide` recorded per pair.
- The verdict is written by the harness to `%APPDATA%\CometEnhancer\photolab-validation-<ISO8601>.json` plus a sibling `.md` — the location UX-SPEC "Assumptions and open questions" #2 assumes, confirmed here as the decision.

**M10 later promotes `run_gate.py` to `core/gate.py` and re-implements C1–C5 in the app UI against the identical schema.** `check-mode-shares-verdict-schema` asserts one schema file governs both.

**Two decisions Nic must make before M0-A runs** (UX-SPEC open questions 1 and 3, and neither is the plan's to make):

1. **Display rule.** The restored file is 4× the source. Harness default: match on-screen size, upsample the original with **Spline36** (the same kernel `_image_resize_stage` already argues for at `enhance_core.py:1653-1671`), record `display.kernel` in the verdict. This arguably converts "restored vs original" into "restored vs a plain resize" — which is a *harder and more useful* question, and is why it is the default. Nic can override to nearest-neighbour or to "show the original at its native size in a smaller box". The verdict records whichever was used.
2. **Reduced denominator.** If the folder yields fewer than 10 readable images, the threshold scales (7/10 → 6/8, rounding up) and the verdict is labelled `reduced: true`. `gate-verdict-passed` **rejects a reduced-denominator pass below n=8**. That is a gate policy, stated here so it is not invented later.

**The sampling frame, and the honest power of n=10.** The gate draws 10 at random from a folder Nic picks, and the only filter today is "readable image". **That is not enough, because the frame decides the answer.** The charter's capability gap (`CHARTER.md:12`) is specifically *colourisation of monochrome family photos and degradation removal on scanned or web-sourced stills*. A folder of "family photos" in 2026 is overwhelmingly **modern digital captures** — already sharp, already colour, already 12–48 MP — for which a 4× DAT upscale is pointless at best and plastic at worst. Pointed at that folder the gate very likely returns "prefer the original" for reasons that have nothing to do with the photos this increment is for; it then blocks M3–M11, forces one re-tune, fails again, and stops the project on a sample that never contained the target population. The converse is equally bad: a folder of degraded scans may pass for reasons that do not generalise.

**So the frame is specified and recorded.** C2 gains a required selection, written into the verdict as `cohort`, from the closed set `scanned-mono-print` · `scanned-colour-print` · `digital-original` · `web-sourced`, and the run manifest records the folder's own composition (how many readable images the frame contained, how many were drawn). **The gate must be run on the cohort the increment targets**, and `gate-verdict-passed` **rejects a verdict whose cohort is `digital-original`** — a 4× upscale of a modern phone photo is not the question this project is asking. → `gate-verdict-cohort-recorded`.

**State the operating characteristics rather than implying precision the gate does not have.** With one judge, ten forced choices and a threshold of ≥7: a **worthless** pipeline (p = 0.5) passes **17.2 %** of the time (176/1024), and a **genuinely good** pipeline (p = 0.7) **fails 35.0 %** of the time. That is not an argument against the gate — a noisy human gate beats a metric that rewards hallucination — but the 7/10 threshold must not be read as a precision it does not possess.

**Two consequences for the re-tune policy, both corrections.** The policy below treats re-running as suspect. At a 35 % false-negative rate, **re-running after a failure is the statistically correct response, not gaming.** So the two things the policy conflated are now separated and both recorded in the verdict as `run_kind`:
- **One re-sample** — new seed, same settings, same cohort. A noise correction. The two runs **pool to n=20**, which roughly halves both error rates for six extra minutes of Nic's time. This is the cheapest accuracy improvement available anywhere in this plan.
- **One re-tune** — exactly one changed variable, recorded as `changed_variable`.

If Nic's patience allows, n=15 with threshold ≥10 drops the false-pass rate to 5.9 % and is strictly better than n=10.

**Order of operations.**
1. Write `tools/harness/frozen.py` (§4) and prove it reaches the real AI pack — this is the single highest-leverage thing in M0 and everything else depends on it.
2. Write `tools/gate/run_gate.py` + `judge.html`.
3. Nic runs it against the **installed** v0.11.0 (`%APPDATA%\CometEnhancer\bin\vs`), picks a folder, walks away for ~4 minutes, judges for ~2.
4. Verdict written. `gate-verdict-schema` and `gate-verdict-present` go green regardless of outcome; `gate-verdict-passed` goes green only on ≥7/10.

**Acceptance criteria (check ids).** `gate-verdict-schema` · `gate-verdict-present` · `gate-verdict-passed` · `gate-verdict-cohort-recorded` · `gate-blind-protocol` · `milestone-dependency-graph-enforced`

`gate-blind-protocol` is not ceremonial. It asserts that the judging payload handed to `judge.html` contains **no** filename, model name, parameter string or output path — i.e. that the blinding is structural rather than a promise. It also asserts the verdict records `seed`, per-pair `left_is`, `display.kernel` and `ms_to_decide`, because those four fields are what make a re-run auditable.

#### The failure branch — what happens if the human half comes back negative

A verdict below threshold **is a result, not a bug**, and the plan branches rather than looping.

- **`gate-verdict-present` still exits 0.** M1 (licence quarantine) and M2 (defect fixes) are unblocked by *presence*, not by *pass*. Both are obligations that stand independent of image quality: M1 is a licence exposure the charter names in F2, and M2 fixes code that is broken in shipped v0.11.0 today. Blocking a licence fix on an aesthetic verdict would be incoherent.
- **`gate-verdict-passed` stays red, and M3–M11 stay blocked.**
- **One re-sample and one re-tune are permitted, and the verdict records which was which** (`run_kind`, see the sampling-frame paragraph above). A **re-sample** is a new seed with everything else identical, and the two runs pool to n=20 — it is the correct response to a 35 % false-negative rate and it is not gaming. A **re-tune** changes exactly one variable. Insert **M0.5**: read the verdict's per-pair records, find the cluster, change **one** variable, re-run. The two candidates, in order:
  - `imgModel` `photo` (4xRealWebPhoto) → `scan` (4xNomos2) — a different training distribution for scanned material, already installed, zero code.
  - `imgTarget` `native` → `2x` — the v0.11.0 downsample trick (`enhance_core.py:1579-1596` block header). If Nic is rejecting outputs for looking plastic at 4×, the 4×-then-downsample path is the documented answer and costs one dropdown.
  Re-running writes a **second** verdict file. The check reads the newest; both stay on disk; `run_id` and `changed_variable` are recorded so the sequence is auditable and a "keep re-running until it passes" pattern is visible in the file rather than hidden.
- **If the second run also fails: stop.** Do not re-tune a third time and do not change the judging protocol to get a pass — the verdict schema records seed, kernel and left/right assignment precisely so that gaming is legible. A second failure means the charter's own premise ("does this make Nic's photos better?") is falsified *for the current upscaler tier*, and stacking a colouriser on top of an enlarger Nic does not prefer would be building on sand. In that case: M1 and M2 ship as a **v0.11.1 maintenance release**, everything from M3 up is parked, and the charter goes back to Nic with the verdict file attached. That is a legitimate and cheap outcome — roughly 4.5 hours spent to avoid ~50.

  **M11-lite, and it is costed.** The v0.11.1 branch was advertised as the cheap exit but its release step was owned by M11, whose `depends-on` is `all` — so the one branch the plan holds out as its low-cost outcome needed a milestone it could not reach. **M11-lite is now named: 1.0 h**, covering `app.py:32` `APP_VERSION` → `0.11.1`, `update.ps1`'s existing auto-sync of `installer.iss`, a release note, and three checks — `version-sync` (with `--expect 0.11.1`), `build-exits-zero-with-stderr-redirected` and `licence-no-nc-model-ids`. Nothing else from M11 applies: there is no footprint delta, no new model and no installer attestation question on a maintenance release that only deletes things.

#### M0-B — the eight mechanical unknowns

Each is an **executed probe with a real exit code**, run on Nic's Windows host through the rung-1 frozen harness. Source: ARCHITECTURE "Things I assumed rather than read" (`ARCHITECTURE.md:448-457`) and STACK-DECISION "Unverified and gating" (`STACK-DECISION.md:88-96`).

**Three probes were added by the architecture red team, and B6 is the one that can void the accepted architecture.** B1 got a probe because someone thought about it; B6 is structurally the identical mistake — an unverified single point of failure gating a large body of downstream work — and it did not. As written before this amendment, the question *"can BestSource open a 16-bit TIFF?"* surfaced ~28 h downstream at M6, **after M3, M4 and M5 had all been built on the answer**. That lateness is the defect, not the risk.

**A prerequisite that appeared in no hour line and no milestone (RT-2 A-9b).** `colour-expr-matches-groundtruth`, `colour-no-nan-planes` and `probe-ddcolor-ab-range` all require reading **float, possibly-negative, possibly-out-of-[0,1]** GRAYS planes out of `vspipe` into host numpy. **y4m cannot carry them** — it is integer, and the app's only pipe is `-c y4m`. A raw-planar-float extraction path plus a host-side reassembler must therefore exist *before* any of the three can run, including M0's own go/no-go probe and M5's gating check. It is a deliverable of M0 (`tools/harness/planes.py`, **2–3 h**) and it is now costed in §6. → `float-plane-extraction-harness-exists`.

| # | Unknown | Probe | Check id | If it fails |
|---|---|---|---|---|
| **B1** | **DDColor's internal `Resize` semantics** — `scales` (shape inference tracks input, divisibility passes) or fixed `sizes` (output pinned → `"output dimensions must be divisible by input dimensions"` at `vsort/vs_onnxruntime.cpp:366`). **The single go/no-go for the whole feature.** | `tools/probes/ddcolor_session.py`: build a 512×512 synthetic GRAYS→RGBS clip, call `vsmlrt.flexible_inference(clip, ddcolor.onnx, backend=Backend.ORT_DML(fp16=False))` with **no `tilesize`**, pull one frame through `vspipe`. | `probe-ddcolor-flexible-inference` (`expect_exit: 0` **and** `expect_stdout_absent: "must be divisible"`) | **Branch V — see §2 M5.** |
| **B2** | Whether the installed `models.7z` contains `scunet/` and `swinir/`. `ai_deps.ai_ready()` (`:64-65`) only tests that `models/` exists and `_step_done()` (`:237-245`) maps `models.7z → isdir(models)`, so a partial pack is indistinguishable from a complete one and a re-run skips the download. | `tools/probes/models_present.py`: `os.path.isfile` on `models/scunet/scunet_color_real_psnr.onnx` and `models/swinir/006_colorCAR_DFWB_s126w7_SwinIR_M_jpeg30.onnx` under `AI_DIR/vapoursynth64/plugins/models`. | `probe-vsmlrt-models-present` | Not fatal. M3 gains ~70 MB (SCUNet) + ~46 MB (SwinIR-M) of fetch through the existing `_resolve_asset`/`_download`/`.part`→`os.replace` machinery (`ai_deps.py:68-108,215`). Costs ~1 h and eats into the 1.1 GB footprint guardrail. |
| **B3** | Whether DDColor's `ab` output is raw CIE units (min/max in the tens) or normalised (0..1 or ±0.5). Inferred from facefusion's float `cvtColor` path, not from the graph. | `tools/probes/ddcolor_ab_range.py`: run B1's graph on a real greyscale photo, `PlaneStats` on `ab[0]` and `ab[1]`, print min/max/avg. | `probe-ddcolor-ab-range` (`expect_stdout_matches` on a raw-CIE range assertion) | Not fatal. It changes two constants in `_lab_expr_block()` — `fx = x y 500 / +` becomes `x y S * 500 / +` for a scale `S` the probe reports. M5 gains ~1 h. **The failure mode if unprobed is silent**: a normalised export would produce plausible-looking but systematically desaturated colour that no automated check would catch. |
| **B4** | `IMAGE_RAM_FACTOR ≈ 5.0` and the `≈ 3 GB` ONNX-load constant — ARCHITECTURE §A.4(a) flags these as **estimates from counting live buffers, not measurements**, and explicitly cites this project's own history (`CLAUDE.md:121-124`) of an unmeasured RAM claim sitting in a docstring for a month. | `tools/probes/ram_working_set.py`: run a probe `.vpy` holding a full-res RGBS source + a 512² DDColor session + the Lab buffer chain on one real ~12 MP photo; sample `vspipe.exe` peak working set via `Get-Process`/`psutil`; print `F` and `C` derived against `out_mp*3*4`. | `probe-image-ram-constants` | Not fatal but **blocking for M6**: `ram-constants-are-measured` refuses to let M6 ship an estimated constant. If the probe cannot run (e.g. B1 failed), M6's guard ships with the *base* 2.3 factor and colourise-on is refused by the guard rather than mis-projected. |
| **B6** | **Can `core.bs.VideoSource` open a 16-bit TIFF at all?** **GO/NO-GO FOR OPTION 3.** Pass B and Pass B′ both re-enter `render_image`, whose first `.vpy` line is BestSource against the master. The project's only recorded statement is CLAUDE.md v0.10.0: *"BestSource opens stills (PNG→RGB24, JPEG→YUV420P8; **no `imwri`**)."* PNG and JPEG. **Not TIFF**, and `imwri` — the plugin that would have been the obvious TIFF reader — is explicitly absent. ARCHITECTURE never asks; STACK-DECISION's "Unverified and gating" list does not contain it. | `tools/probes/bestsource_tiff.py`: write a 16-bit TIFF using **the app's own `_image_out_args` arguments**, open it with `core.bs.VideoSource`, print `format.name`, `color_family` and `PlaneStats`. One `.vpy`, ~30 s. | `probe-bestsource-opens-16bit-tiff` | **Fatal to Option 3, and that is the point of probing it here.** The red branch is **OD-2** at the top of this file — it is Nic's call, not the plan's, because Option 3 was scored and accepted with a TIFF master. The cheap answer on record is a 16-bit **PNG** master (`rgb48be`, already the app's deep default, already proven through BestSource), which retires this unknown entirely. |
| **B7** | **What DDColor ONNX variants actually exist.** `BUILD-PLAN:124` flags the guess honestly — *"I am assuming the upstream DDColor project publishes no first-party ONNX and that the facefusion re-host is the only practical source. That was not verifiable this session (GitHub release listings were blocked)."* **No variant search was ever performed**, and `ddcolor_paper_tiny` (~220 MB) appears in **zero** artefacts. So the single largest cost item in the increment — 980 MB, 93 % of the footprint — was selected from one third-party re-host during a session in which upstream research was blocked. | `tools/probes/ddcolor_variants.py`: resolve what DDColor ONNX artefacts exist upstream and at any re-host; record byte size, licence, host and commit pin for each; require an explicit entry for `ddcolor_paper_tiny` (present-with-size, or absent-with-evidence). ~1 h. | `probe-ddcolor-variants` | Not fatal, but it changes four other things. If a ~220 MB variant exists in ONNX: the footprint delta falls to ~0.30 GB and **the guardrail breach and the whole M11 negotiation disappear**; the constant RAM term drops from ~3 GB to roughly 700 MB, which changes B4 and widens the set of images on which colourise-on is permitted rather than refused; B8's co-resident VRAM risk shrinks or vanishes; and the M5 escape hatch becomes tractable (graph surgery on 220 MB is a different proposition from 980 MB). The quality delta is unknown — **which is exactly what B1 answers for free**, since both variants go through the identical `flexible_inference` call. Make model size a shipped user choice with tiny as the default and the large as an opt-in fetch not counted in the base install. |
| **B8** | **Co-resident VRAM.** `ARCHITECTURE.md:140` lists this in its own set of things it does not know — *"Actual VRAM for a ~980 MB fp32 graph at 512² on a 12 GB card **with other stages resident**"* — and M0-B did not probe it. Option 3's Pass B′ puts `{COLOURISE}` and `{UPSCALE}` in **one `.vpy`, one `vspipe` process**, and VapourSynth holds every filter instance for the script's lifetime, so the DDColor ORT-DML session (~1 GB fp32 weights plus activations) and the upscaler session (measured ~910–926 MiB peak at tile 256 on an idle card, `CLAUDE.md:122`) are **co-resident** on a 12,282 MiB card. `CLAUDE.md:121` records a real measurement that began with *"only ~750 MB free"* because Plex was transcoding on the same GPU. | Extend B1 by ~20 minutes: after creating the DDColor session, construct the upscale `inference()` in the same script, pull one frame through both, sample peak VRAM via `nvidia-smi` on an **idle** card (the project's own rule: *"Benchmark GPU work on an idle card or don't benchmark it"*). | `probe-colourise-upscale-coresident-vram` | Not fatal, and cheap **only because it is early**. Red means the answer is known before M5 starts: split Pass B′ into two `vspipe` invocations, or take B7's tiny model. Unprobed, the same failure arrives ~25 h in, during M5→M6 integration, presenting as a DML allocation failure inside a `vspipe` subprocess and surfacing to the user as ffmpeg's opaque *"invalid data on pipe:0"*. |
| **B5** | fp16 safety on DDColor / SwinIR / SCUNet. Assumed unsafe by architecture class, from the measured DAT failure at `enhance_core.py:1497-1509` (fp16 returns solid white, avg R=G=B=1.0000). | `tools/probes/fp16_flatness.py`: render each of the three at `fp16=True` and `fp16=False`, `PlaneStats` both, assert the fp16 output is not flat *and* is within tolerance of fp32. | `probe-fp16-flatness` | Not fatal — the plan already **ships fp32** for all three (`IMAGE_FP32_MODELS`, `enhance_core.py:1510`). A green probe is a fast-follow that halves VRAM; a red probe just confirms the shipped choice. This is the one probe whose failure costs nothing. |

**Plus one sixth deliverable, and here is why it is here.** ARCHITECTURE's buy-list item 7(d) puts "does the `std.Expr` chain reproduce a known colour chart" in Milestone 0. It cannot be there in full, because the Expr chain is v0.12.0 code and M0 writes none. The split: **M0 produces and self-verifies the host-Python ground truth** (`tools/probes/lab_groundtruth.py` — host CPython has pip, so numpy + opencv-python are available; a 24-patch Macbeth-like chart, sRGB→Lab→(L,a,b), then the exact inverse the `.vpy` will perform, asserted against OpenCV's own `LAB2RGB` to within 1e-4). That is pure host maths, needs no VapourSynth and no app change. **M5 then compares the `.vpy` output against that frozen reference** (`colour-expr-matches-groundtruth`). Check id in M0: `lab-groundtruth-selftest`.

**Explicitly not probed in M0, with reasons:** TensorRT's lack of a `DFT` kernel (parent-asserted, `ARCHITECTURE.md:23`) — the backend decision is "stay on ORT-DML" (STACK-DECISION Decision 1), so DFT changes nothing this increment; it belongs to the revisit trigger, not to M0. Licence status of the re-hosted facefusion ONNX assets — that is a document audit, not a probe with an exit code, and it lives in **M1** (`licence-tier1-manifest-complete`). `ui/app.js` unread — it *was* read this session; `IMG_MP_GUARD` is confirmed and is **M2**.

**One sequencing hazard, stated (RT-2 D-1).** B1 and B7 both require the 980 MB `ddcolor.onnx` in hand, and its only identified source is `facefusion-assets`, whose licence M1 audits *after* M0 runs. So a gating probe needs an artefact whose provenance has not been cleared. **Resolution: M0 fetches under a documented "evaluation, not shipped" exception**, recorded as such in `LICENCES.md` at M1, and the artefact does not enter the shipping set until `licence-tier1-manifest-complete` clears it. Stated so that a future reader does not think M1's gate was skipped.

#### M0-C — fetch integrity (gate condition, not a probe)

**M0-C is a gate condition.** Every milestone after M0 adds a new fetch — M3 may add SCUNet + SwinIR, M4 adds Real-ESRGAN, M5 adds a 980 MB DDColor blob — and **adding fetches to an unverified downloader multiplies the debt**. `SECURITY-AUDIT.md` SC-1's own rationale is that every later milestone adds a fetch; before this amendment the plan not only failed to close it, it added new callers of the newest-of-20-releases resolver (pre-releases included) and described that as a virtue. The increment would have ended with **more** unverified download surface than v0.11.0 and no gate on any of it. This is `SECURITY-AUDIT.md` §10 items 1–5.

**Deliverables.**

1. **A `PINS` dict in `core/ai_deps.py`**, one entry per artefact (`{url, sha256, bytes, licence, source_note}`), thirteen entries, with tag-pinned GitHub URLs, commit-SHA-pinned HuggingFace URLs, and `files.pythonhosted.org` URLs carrying PyPI's own `digests.sha256`. `PINS.licence` doubles as M1's `licence_gate.py` target, so **the licence gate and the integrity gate read one table**.
2. **`tools/pin.py`**, which resolves, downloads, hashes and **rewrites the `PINS` block in place** so no human types a hash, plus `tools/pin.py --check` reporting drift behind upstream.
3. **`_download(expect_sha256=, expect_bytes=)`** computing the digest **incrementally inside the existing `while True: chunk = r.read(...)` loop** — zero extra I/O at 980 MB — deleting the `.part` and raising a human message on mismatch.
4. **`.part`→`os.replace` extended to all five download sites** (SC-6) — the hook that makes (3) possible.
5. **An `HTTPRedirectHandler` subclass rejecting any non-`https` `Location`**, plus a terminal-host allowlist (`objects.githubusercontent.com`, `github.com`, `files.pythonhosted.org`, `huggingface.co`, `cdn-lfs*.huggingface.co`, `www.python.org`, `www.7-zip.org`). **`_resolve_asset` is demoted to a `--check`-only diagnostic and removed from every runtime path.**
6. **SC-2 — `7zr.exe` and the executable search path.** `7zr.exe` gets a `PINS` entry with a pinned versioned URL and a SHA-256; `_ensure_7zr` downloads via `.part`, verifies, then `os.replace` — its current `os.path.isfile(SEVENZR)` early-return is replaced by a hash check, because an interrupted first download currently leaves a truncated `7zr.exe` the app treats as installed forever. Separately: **remove `.cmd` and `.bat` from `_candidates`' extension list (`core/enhance_core.py:118`) and remove `DATA_DIR/bin` from the tool-discovery search order (`:107`), or restrict that entry to the literal filename `7zr.exe`.** The app currently both writes executables to, and resolves `ffmpeg`/`ffprobe`/`vspipe` from, one user-writable directory — and searches it *before* `shutil.which`.
7. **AR-1 + AR-3 — extraction allowlist.** Member paths are not validated by this code at all; it relies entirely on CPython's and 7-Zip's own hardening, which happens to hold and is written down nowhere. **The live hole is not traversal, it is same-tree overwrite**: `_extract_step`'s `else` branch (`:267`) extracts `vsmlrt.7z` into `AI_DIR` **root**, which contains `python.exe`, `python3*.dll` and `python3*._pth` laid down by `_finalize_vapoursynth`, which then **executes that interpreter** at `:348`. A substituted archive needs no traversal, only a member called `python.exe` — and on a **repair** (where `vsort.dll` was deleted so `_step_done` re-extracts over an existing tree) the ordering favours the attacker. Fix, ~15 lines: extract every archive into a **staging directory under the temp dir**, then copy only an **allowlist of expected filenames** into `AI_DIR` and the plugins dir; anything not on the allowlist is logged and discarded, which is also a free tripwire. The `bestsource.7z` branch already demonstrates the pattern (`:253-263`) — generalise it. The same allowlist covers `_extract_wheel_dlls` (`:436-445`), which today copies **every** `.dll` from a PyPI wheel into the directory `_VPY_PREAMBLE` `LoadPlugin`s by glob; pin the three wheel versions and use the `digests.sha256` that `_pypi_win_wheel` already reads and throws away at `:429-432`.
8. **SC-5 — reject `external_data`.** Every model this app uses is self-contained. A `TensorProto` with `data_location = EXTERNAL` and a `location` string is an **arbitrary-file-read-into-a-tensor** primitive whose values reach output pixels; the ORT that resolves it is whatever is statically compiled into the shipped `vsort.dll`, which this app cannot see or pin. A ~10-line protobuf field scan closes it. **Otherwise fix the channel, not the format** — anyone who can substitute an ONNX over this channel can substitute a DLL over the same channel, and a DLL needs no exploit. M0-B1 is already creating a DDColor session, so this is the cheapest possible place to run it.
9. **BL-2 — `--selftest`, wired at M0.** `build.ps1` gates on `$pyiExit -ne 0` plus `Test-Path CometEnhancer.exe`, and **PyInstaller's most common real failure — a native dependency it did not discover — is a WARNING, and it exits 0.** That is exactly the `c2pa` Rust `.pyd` case M7 depends on. Add a hidden `--selftest` flag to `app.py` that imports `c2pa`, resolves `ffmpeg`, checks `resource_path("ui","index.html")` exists, prints a one-line verdict and exits non-zero on any failure; invoke it from `build.ps1` after the exe check. **It is wired at M0 because the failure is invisible to every other gate**, and M7 is too late to discover the build was never gating. Separately: `build.ps1:16`'s `& cmd /c "py -m pip install pyinstaller … 2>&1" | Out-Null` **never checks `$LASTEXITCODE` and discards the output** — a missing `py`, a pip failure or no network all pass silently. Check the exit code and keep the log. `c2pa-collect-binaries-present` is retagged `milestone:M0` alongside `milestone:M7` for the same reason.

**This subsection amends `ARCHITECTURE.md`** — it adds a pinning/fetch design the architecture did not have. `ARCHITECTURE.md:318` still describes the SHA-256 story as a *future* `derived_from` field for a TRT migration; `PINS` is present-tense and is the source of `stages[].model_sha256` at M7.

**Acceptance criteria.** `supply-pins-complete` · `supply-no-floating-resolution` · `supply-https-only` · `supply-7zr-pinned` · `toolpath-no-batch-extensions` · `extract-allowlist` · `onnx-no-external-data` · `build-frozen-selftest` · `build-pip-step-checks-exitcode` · `float-plane-extraction-harness-exists`

Every one of those is written as an **inverted** assertion — a banned pattern with `expect_exit: 1` on the grep, or an `expect_stdout_absent` — so that reverting the fix turns the check red rather than passing silently on an empty tree.

**Rollback.** M0-A/B: delete `tools/`, no application source changed. M0-C: revert the commit — which restores the unverified fetch path, and the checks above will say so.

---

### M1 — F2 licence quarantine + non-Tier-1 grep gate

**Goal.** Remove `2xLiveActionV1_SPAN` (CC-BY-NC-SA-4.0) from the shipping set, and make its return impossible without a build failure. CHARTER F2: NC attaches to *use*, not just distribution, so fetching at runtime does not cure it.

**Why M1 and not later.** The grep gate must exist **before** M3/M4/M5 add three new model identifiers to the tree. A licence gate installed after the models is a gate that has never guarded anything.

**Exact files and functions.**

| File | Region | Change |
|---|---|---|
| `core/ai_deps.py` | `:111-116` `LIVEACTION_URL` comment + constant; `:119-129` `ensure_liveaction_model()` | **Delete both.** The comment at `:111` already records `CC-BY-NC-SA-4.0` in plain text — it is the grep gate's own first target. |
| `core/enhance_core.py` | `:722-730` — the `if m == "liveaction2x":` branch of the video upscale selector | Replace the branch body with a `RuntimeError` naming the licence and pointing at `animevideo2x` / `cugan2x` / custom ONNX. **Do not silently fall through to another model** — a profile that says "live action" must not quietly become anime. |
| `ui/index.html` | `:294` `<option value="liveaction2x">`; `:321` the "For home movies/films use **Live-action 2×**…" prose block | Remove the option; rewrite the prose to name the remaining recommendation. |
| `ui/app.js` | `:1242` the `liveaction2x:` description string | Remove. |
| new `LICENCES.md` | — | One row per shipped or fetched model: identifier, licence SPDX, source URL, SHA-256, Tier-1 yes/no, and for anything re-hosted, **both** the upstream licence and the re-host's terms. This is the file M7's sidecar `model_licence` field reads from, so it is not documentation for its own sake. |
| new `tools/checks/licence_gate.py` | — | Walks `core/`, `ui/`, `app.py`, `installer.iss`, `build.ps1` for a denylist of non-Tier-1 identifiers: `2xLiveActionV1_SPAN`, `LIVEACTION_URL`, `ensure_liveaction_model`, `CC-BY-NC`, `NC-SA`, `codeformer`, `gfpgan`, `deoldify`, `supir`, `s-lab`, `stylegan2`, `RAIL`, **any `facefusion-assets` URL that does not carry a 40-hex commit pin** (the pinning term `SECURITY-AUDIT.md`'s `lic-tier1-only` carried and this list originally dropped — an unpinned re-host URL fails the same gate as an NC identifier), and any URL host on a re-host denylist. Exit 1 on any hit. Written in Python, **not** `grep` — Windows has no `grep`, and a gate that only runs in the analysis container is a gate that does not run on the machine that ships. |

**Order of operations.** LICENCES.md first (it establishes what "Tier-1" resolves to concretely) → `licence_gate.py` → deletions → run the gate → fix the fallthrough in `enhance_core.py:722`.

**Acceptance criteria.** `licence-no-nc-model-ids` · `licence-liveaction-removed` · `licence-tier1-manifest-complete` · `licence-stale-profile-degrades-cleanly`

**Failure branch.** If `licence-tier1-manifest-complete` cannot be satisfied for a model — most likely `facefusion-assets`' re-hosted `ddcolor.onnx` (980,103,562 B) and `real_esrgan_x4.onnx` (69,539,503 B), where FaceFusion's own repository licence is not Apache-2.0 and carries use restrictions (`ARCHITECTURE.md:377`) — then that asset **does not ship from that host**. Two options, in order: (a) fetch from the upstream Apache-2.0 / BSD-3 publisher directly if an ONNX exists there; (b) export from upstream weights on the host as a build step, and record the derived artefact's SHA-256 in the sidecar's `derived_from` field (the field STACK-DECISION §E already reserves for the TRT migration). Option (b) carries the same provenance debt as the M5 escape hatch and should be taken knowingly.

**Guess flagged:** I am assuming the upstream DDColor project publishes no first-party ONNX and that the facefusion re-host is the only practical source. That was not verifiable this session (GitHub release listings were blocked, `ARCHITECTURE.md:209`). If a first-party ONNX exists, M1 gets simpler and M5's licence risk disappears. **M0-B7 (`probe-ddcolor-variants`) now answers this rather than leaving it as a guess**, and it also answers whether `ddcolor_paper_tiny` (~220 MB) exists in ONNX form.

**The product cost of this milestone, named rather than executed silently (RT-3 J6).** Deleting `2xLiveActionV1_SPAN` removes **the app's only real-footage video upscaler**. `ui/index.html:321`, which M1 also rewrites, currently reads *"For home movies/films use **Live-action 2×**…"*. What remains for video is `animevideo2x` and `cugan2x`, and `ROADMAP-next-round.md:46` states plainly that *"The bundled AI models are **anime-trained** … they under-perform on live-action."* So M1 leaves the video path — the app's stated Objective and half the archive — with only models the project's own research says are wrong for the content.

And the licence argument is subtly over-stated for Nic's *actual* position. `CHARTER.md:36` argues *"NC applies to use, not just distribution, so runtime download does not cure it"* — true, but Nic's use is a personal family archive, which **is** non-commercial, and CC-BY-NC-SA permits it. The exposure is real in exactly two scenarios: (a) Comet Enhancer is publicly distributed, or (b) CE output is used in client work. Neither has a date, a plan or a commitment anywhere in the artefacts. **M1 therefore pays a certain, present product cost for an uncertain, undated future option.** Three shapes: **(a)** remove now, the charter's current choice — the tree is clean whenever the public-release question is answered, and the grep gate has something to guard from day one; **(b)** quarantine rather than delete, behind an explicit `personalUseOnly` flag, as a single allowlisted `licence_gate.py` entry with a **recorded expiry date** and a build-time warning naming the licence — no product regression, decision deferred visibly rather than paid for now; **(c)** sequence it — find and ship a Tier-1 live-action video model first, then remove SPAN in the same release. The charter has chosen (a) and this plan executes (a); what changes here is that **the regression is now named**, and the release note carries the line: *"Live-action 2× has been removed for licence reasons. For home-movie upscaling, use \<X\> until a replacement ships."* Executing (a) inside a milestone called "licence quarantine" without naming the regression was the defect.

**Rollback.** Revert the commit. Note honestly: any user who already fetched the SPAN ONNX has it at `%APPDATA%\CometEnhancer\bin\vs\vapoursynth64\plugins\models\liveaction\`. The release note tells them to delete it; the uninstaller does not chase it. Automating a delete of a file the user may have repurposed is worse than telling them.

---

### M2 — Two pre-existing defects + three measured WCAG failures

**Goal.** Fix what is broken in shipped v0.11.0 and sits inside this increment's blast radius. These are cheap, they are independent of the DDColor answer, and — per CHARTER F1 — they are exactly the class of bug that "found by testing rather than by building" is supposed to surface.

#### 2a — `IMG_MP_GUARD` ReferenceError (CONFIRMED live bug)

`ui/app.js:539`, `:547`, `:548` reference `IMG_MP_GUARD`. It is **declared nowhere** in `app.js` or `index.html`. The file is `"use strict"`, so reading an undeclared identifier throws `ReferenceError`. The expression is reached whenever a 4× model is selected — and `photo` is the **default** (`IMG_4X_MODELS = ["photo","scan"]` at `:284`) — and a scanned file has a readable `mp`. `renderBatchList()` (`:528-566`) therefore throws partway through building the list. **The batch list is broken today.**

The fix is already written in the source's own comment. `app.js:281-283` says: *"The limit is now user-settable, so read it from the control rather than assuming 200"*, and `imgMaxMp()` exists at `:286` returning `parseInt(els.imgMaxMp.value, 10) || 0`. `IMG_MP_GUARD` is a fossil of the pre-v0.10.0 hardcoded 200. So:

- Replace all three `IMG_MP_GUARD` reads with a `const limit = imgMaxMp();` hoisted beside `const guardModel` at `:530`.
- Handle `limit === 0` (the "No guard" option, `IMG_MAXMP_DESC["0"]` at `:289`) — with no limit there is no flag row, so the condition must be `limit && …`, not `… > limit`.
- Replace the hardcoded `f.mp * 16` at `:539`, `:547`, `:548` with `f.mp * Math.pow(IMG_MODEL_SCALE[els.imgModel.value] || 1, 2)`. `IMG_MODEL_SCALE` is right there at `:285` and already mirrors `enhance_core.IMAGE_MODEL_SCALE:1314`. The literal 16 is a second latent bug: it will misreport for `general`/`anime` (2×) the moment those are added to `IMG_4X_MODELS`, and M4 adds a third 4× model.
- The tooltip string at `:548` must then quote the real limit, not "200".

`js-no-img-mp-guard-identifier` is a permanent grep gate so the fossil cannot return.

#### 2b — `--ok` referenced but never defined

`ui/app.css:332`: `.batch-row.done .n::after { content: " ✓"; color: var(--ok, #4ade80); }`. `--ok` is defined nowhere; the fallback `#4ade80` is a *second green*, not `--success` `#3ecf8e`. The app has two greens and one of them is an accident (UX-SPEC §6.1 D1).

Fix: `color: var(--success)`. Visible change: a slightly deeper green tick. UX-SPEC accepts it explicitly. `css-no-undefined-var-fallbacks` generalises the check — it parses every `var(--x, fallback)` in `app.css` and fails if `--x` is not declared in `:root`, so the whole class is closed rather than the one instance.

#### 2c — Three measured WCAG contrast failures + the missing forced-colors block

All three are measured in UX-SPEC §5.2 against `--computed-card-hot #2E294E` (the surface over the ambient glow's brightest point — the worst case, and it occurs behind real cards):

| Token | Where | Measured | Fix (UX-SPEC §6) |
|---|---|---|---|
| `--text-tertiary` `#7d7a92` | `app.css:17`; the colour of `.hint`, `.file-meta`, `.compare-legend`, `.batch-more`, `.recent-row`, `.dim` — every explanatory string in the app | **3.27:1** | → `#9a97ae` (4.78:1). The only shipped hex UX-SPEC changes outright. |
| `--accent` `#7c6bf6` used as **text** | `.link-btn` `app.css:136` (12.5px), `.badge` `:192-193` (10px) | **3.41:1** | New `--color-accent-text: #a394ff` (5.31:1) for text only. `--accent` keeps every fill, rule, glow and border use. |
| White on `.primary`'s top gradient stop | `app.css:273-276` | **4.45:1** at 13.5px/600 | `.primary` adopts the `.mode-btn.active` pair `#7060f0`→`#6050d6` (`app.css:124-128`), which the CSS itself already documents as the AA-clean one. → 4.55–5.81. |

Plus `--color-border-control: rgba(255,255,255,0.35)` (3.02:1) for **interactive** boundaries only — `--border-glass` at 1.32:1 stays on card edges, which are decorative and exempt (UX-SPEC §5.3). Plus the global `:focus-visible` rule (UX-SPEC §5.5) and narrowing `select:focus { outline: none }` at `app.css:208` to `:focus:not(:focus-visible)`. Plus the `@media (forced-colors: active)` block (UX-SPEC §5.0 item 2, §6.1 D15) — Windows High Contrast Mode strips `background-image`, `box-shadow` and `backdrop-filter`, which is the entire liquid-glass language, and the app has none today.

The mode toggle's `role="tablist"` at `index.html:33-35` becomes `role="radiogroup"` with `role="radio" aria-checked` children (UX-SPEC §5.7). This is in M2 rather than M9 because M10 adds a third pill and the tab pattern cannot express a control that switches two disjoint regions.

**Order of operations.** Token block first (it is the source of truth and everything else references it) → contrast fixes → focus-visible → forced-colors → `--ok` → `IMG_MP_GUARD` → the two grep gates.

**Acceptance criteria.** `batch-list-renders-no-throw` · `js-no-img-mp-guard-identifier` · `css-no-undefined-var-fallbacks` · `css-contrast-aa-measured` · `css-forced-colors-block-present` · `css-focus-visible-global` · `ui-tokens-match-uxspec`

`batch-list-renders-no-throw` is the real one: it loads `app.js` in Node with a stub DOM, calls `renderBatchList(-1, {})` with a synthetic 47-file `imgBatch` including files with and without `mp`, and asserts no throw and 47 rows. **This check must be written to fail against v0.11.0 and pass after the fix** — a check that has only ever been green proves nothing (loop-architect's `never_red` rule). Tag it `behaviour`.

**Failure branch.** If `batch-list-renders-no-throw` cannot be made to fail against v0.11.0, the diagnosis is wrong and the Node stub-DOM is not reaching the real code path — fix the harness, do not weaken the check.

**Rollback.** Revert the commit. Three hex values move; nothing relayouts.

---

### M3 — Two-backend split + `{DEGRADE}` stage (SwinIR / SCUNet) + R5 enforced in the engine

**Goal.** Charter stage 2 (degradation removal) — the capability the charter names as half of the gap (`CHARTER.md:12`: *"compression/noise artefacts on scanned or web-sourced stills"*). ARCHITECTURE §B: both are **native in `vsmlrt.py`** (`SCUNetModel:1534-1541`, `SCUNet():1545-1610`, `SwinIRModel:1616-1644`, `SwinIR():1647-1730`) — zero new plumbing.

**Why M3 and not later.** Three reasons. (1) It is the cheapest capability in the increment and, if B2 came back green, has **zero footprint delta**. (2) It must exist before the colouriser under R2 — DDColor cannot fix luma defects, and feeding it JPEG blocking makes it colourise the blocking. (3) It forces the `BE32`/`BE16` split that M5 needs, on a stage that is much easier to debug than the Lab chain.

**Exact files and functions.**

`core/enhance_core.py`:
- **`VPY_IMAGE_TEMPLATE` `:1470-1483`.** Replace the single `BE = Backend.ORT_DML(fp16={FP16})` at `:1477` with two objects, and insert one slot:
  ```
  BE32 = Backend.ORT_DML(fp16=False)
  BE16 = Backend.ORT_DML(fp16=True)
  {DEGRADE}      ← NEW, charter stage 2, general cleaners
  {DPIR}         ← unchanged, charter stage 2, targeted
  {UPSCALE}      ← unchanged
  {RESIZE}       ← unchanged
  ```
  The existing `{FP16}` format key is removed and every existing emitted line gains an explicit `BE32` or `BE16`. **This is the change most likely to silently break the proven path**, which is why `settings-v011-vpy-byte-identical` exists: with all new options off, the emitted `.vpy` must be byte-identical to v0.11.0's for the same inputs, modulo the two backend lines. That check is written *before* the change, against a golden `.vpy` captured from v0.11.0.
- **New `_image_degrade_stage(mode, tile_kw, ai_deps)`**, placed immediately above `_image_upscale_stage` at `:1744`. Returns the `{DEGRADE}` line or `""`. Emits, per UX-SPEC §3.3's five-option select:
  - `clip = vsmlrt.SCUNet(clip, model=vsmlrt.SCUNetModel.scunet_color_real_psnr, backend=BE32{TILE})` — the blind real-degradation model, and vsmlrt's own default *"due to the color shift"* in the GAN variant (`vsmlrt.py:1556`). Take that advice: a colour-shifting cleaner ahead of a colouriser is the worst possible pairing.
  - `clip = vsmlrt.SwinIR(clip, model=vsmlrt.SwinIRModel.colorCAR_DFWB_s126w7_SwinIR_M_jpeg30, backend=BE32{TILE})`
- **`IMAGE_DEGRADE_MODELS` — a new dict, not a comment.** ARCHITECTURE §B.2: `SwinIRModel` also contains 2×/3×/4×/8× SR models, and `_image_mp_guard` reads `IMAGE_MODEL_SCALE` for the **upscale** stage only (`render_image:1904`). A 4× SwinIR selected as a "cleaner" would be invisible to the guard and blow past `imgMaxMp` unchecked. Encode the allowed set as data with an explicit `scale: 1` on every entry, and assert it.
- **`IMAGE_FP32_MODELS` `:1510`.** Both new models are fp32. SwinIR is a Swin transformer (LayerNorm + windowed attention); SCUNet is Swin-Conv — precisely the architecture class that produced the measured solid-white fp16 failure on DAT documented at `:1497-1509`.
- **`render_image()` `:1836-2035`.** New `imgRestore` opt parsed alongside `imgDpir` at `:1867-1871`; `_image_degrade_stage()` called beside the DPIR block at `:1937-1945`; `degrade=` passed into `.format()` at `:1956-1958`; the `fp16 = model not in IMAGE_FP32_MODELS` line at `:1950` is deleted (each stage now names its own backend).
- **R5 is enforced HERE, in the engine, not at the widget in M8.** The template keeps `{DEGRADE}` and `{DPIR}` as two separate slots, both live keys on the same `opts` dict, and `render_image` contains no mutual-exclusion assertion (`:1869-1892`, read — there is none). Before this amendment the only enforcement anywhere in the plan was `ui-damage-repair-single-select`, an **M8 DOM assertion** — so between M3 and M8 the engine could emit SCUNet **and** SwinIR-CAR **and** DPIR-deblock **and** DPIR-denoise into one graph: four models deciding one perceptual attribute, which is CHARTER F3 exactly. **A widget is not a contract boundary**, and three routes go around it: (i) `import_profiles` (`app.py:703-721`) is `profs.update(inc)` with **no validation of the opts payload** — a profile authored during the M3–M7 window, hand-edited, or merged from two exports, applies both; (ii) `save_ui_settings` (`app.py:662-666`) whole-object-replaces `s["ui"]`, so a blob written before M8, restored from backup, or hand-edited still carries the key; (iii) `render_image` is a public callable reached by `_work_batch`, by M0's harness and by M6's orchestrator, none of which goes through the DOM. Fix, in `render_image`, where every route converges:
  ```python
  if restore_mode != "off" and dpir_mode != "off":
      raise RuntimeError(
          "Two stage-2 repair models are selected (%s and DPIR %s). Contract R5: exactly one "
          "model decides each perceptual attribute. Pick one under Damage repair."
          % (restore_mode, dpir_mode))
  ```
  **Raise, do not warn-and-drop** — silently dropping one is the same silent degradation in a different coat. The engine gains the capability in M3, so it gains the constraint in M3. → `r5-one-stage2-model-enforced-in-engine`, plus `r5-no-two-generative-slots-in-emitted-vpy`, which sweeps `imgRestore × imgDpir × imgColourise` and closes the class at the emitted artefact rather than at the two option parsers.
- **`_image_looks_flat` must fire when ANY neural stage ran, not only when the upscaler ran.** `ARCHITECTURE.md` §B.6 claims *"`_image_looks_flat` already backstops the fp16-white failure mode for the new stages at no cost, because it runs on the final output regardless of which stage produced it."* **That is false as written.** The source (`render_image:2017-2018`) reads `if model != "off" and _image_looks_flat(outfile) is True and _image_looks_flat(path) is False:` — and `model` is `opts["imgModel"]`, **the upscale model**. The backstop is gated on the upscaler being active. Option 3's **Pass A runs `imgModel = "off"` by construction** (native resolution, scale 1, degradation removal only), so the blank-output backstop is disabled for exactly the pass that writes the master both derivatives are built from: SCUNet returns solid white, `_image_output_ok` passes (right dimensions, plausible file, rc=0), Pass B upscales white, Pass B′ colourises white, and three artefacts plus two sidecars are produced from nothing. The same hole exists in shipped v0.11.0 for anyone selecting `imgModel=off` + `imgDpir=both`. One line:
  ```python
  any_model = (model != "off") or (dpir_mode != "off") or (restore_mode != "off") \
              or bool(opts.get("imgColourise"))
  if any_model and _image_looks_flat(outfile) is True and _image_looks_flat(path) is False:
  ```
  **This milestone amends `ARCHITECTURE.md` §B.6**, which currently gives M3 a free pass on a check it does not have. → `flat-backstop-covers-all-model-stages` (also tagged `milestone:M6`, because Pass A is where it bites).

`core/ai_deps.py`:
- **New `vsmlrt_model_ready(subdir, filename)`** returning `os.path.isfile(models/subdir/filename)`. This exists because `ai_ready()` (`:64-65`) only tests that `models/` exists and `_step_done()` (`:237-245`) maps `"models.7z" → isdir(models)`, so a pack missing swinir/scunet is **indistinguishable from a complete one** and a re-run skips the download. The failure surfaces inside the `.vpy` as vs-mlrt's `'"<path>" not found'` and reaches the user as ffmpeg's *"invalid data on pipe:0"* — the exact v0.6.3 failure mode `_image_upscale_stage` already guards against at `:1771-1776`.
- If B2 was red: **one new `PINS` entry per model plus one call to the pinned `_download`; `_resolve_asset` is diagnostic-only after M0-C.** (Amended — the original wording added a new caller of the newest-of-20-releases resolver and described it as a virtue. `SECURITY-AUDIT.md` SC-1's rationale is precisely that every later milestone adds a fetch.)

`ui/index.html:413` `#opt-img-dpir` → the merged `DamageRepairSelect` per UX-SPEC §3.3 (M8 does the copy, states and `aria-describedby`; M3 does the minimum wiring needed to select a value). `ui/app.js` gains the option value in `collectImgOpts` (`:178-190`).

**Order of operations.** Golden `.vpy` capture from v0.11.0 → backend split → `settings-v011-vpy-byte-identical` green → `vsmlrt_model_ready` + fail-early message → `_image_degrade_stage` → `IMAGE_DEGRADE_MODELS` assertion → render one real photo through each model and **look at it** (project rule, `enhance_core.py:1510` comment: *"render one and look at it"*).

**Acceptance criteria.** `settings-v011-vpy-byte-identical` · `degrade-vpy-valid` · `degrade-vpy-no-format-braces` · `degrade-model-set-is-1x-only` · `degrade-missing-weight-fails-early` · `backend-split-be32-be16` · `r5-one-stage2-model-enforced-in-engine` · `r5-no-two-generative-slots-in-emitted-vpy` · `flat-backstop-covers-all-model-stages` · `degrade-render-scunet` · `degrade-render-swinir`

`degrade-vpy-no-format-braces` deserves its own line. `VPY_IMAGE_TEMPLATE` is rendered with `str.format` (`render_image:1956-1958`). **Every literal `{` or `}` in a new block will raise or silently corrupt** — dict literals, f-strings, set comprehensions, and the obvious `tilesize=(512,512)` written as `{...}`. This is not hypothetical; it is the first thing that will break. The check greps every emitted stage string for an unescaped brace.

**Failure branch.** If `settings-v011-vpy-byte-identical` goes red, the backend split has changed the proven graph. Stop and diff — do not proceed to M4 with a modified v0.11.0 path. If a rendered SCUNet/SwinIR output is visibly worse than the source (over-smoothing a clean scan, which UX-SPEC R-3 anticipates), that is a **UI refusal envelope** problem, not an engine bug, and it moves to M8; the engine still ships.

**Rollback.** `imgRestore=off` reproduces v0.11.0's graph, proven by check. Full rollback = revert.

---

### M4 — Real-ESRGAN x4plus as a model-table entry

**Goal.** One more entry in the existing photo-model table. ARCHITECTURE §C: `vsmlrt`'s own `RealESRGANModel` enum contains **only anime models** (`vsmlrt.py:611-627`), so x4plus takes the raw-ONNX route through `inference()` — identical to the DAT photo models, which is exactly the path `_image_upscale_stage:1750-1759` already implements.

**Exact files and functions.**

| Location | Change |
|---|---|
| `core/ai_deps.py:142-160` `PHOTO_MODELS` | One new tuple `(filename, url, min_bytes, label, scale=4)`. `photo_model_path` (`:163-168`), `photo_model_ready` (`:171-174`) and `ensure_photo_model` (`:177-217`) are already generic over the dict and work unchanged. |
| `core/enhance_core.py:1314` `IMAGE_MODEL_SCALE` | `"resrgan": 4` |
| `core/enhance_core.py:1744` `_image_upscale_stage` | Add `"resrgan"` to the `if model in ("photo","scan")` tuple. **One line.** |
| `core/enhance_core.py:1510` `IMAGE_FP32_MODELS` | Ship fp32 for M4. RRDB is a plain CNN with no LayerNorm, and the same family already runs fp16 on the video path — so the fp16 A/B is a high-value fast-follow (halves VRAM; the fp16 ONNX is 36,144,084 B vs 69,539,503 B) but it is a *follow*, not this milestone. |
| `app.py:125-126` `BATCH_SEC_PER_MP` | **Must add a key.** It is shipped to the UI at `:613` and consumed for the batch ETA. A missing key silently breaks the projection for every batch using this model. |
| `ui/index.html:402` `#opt-img-model` | One `<option>`. |
| `ui/app.js:284-285` | Add to `IMG_4X_MODELS` and `IMG_MODEL_SCALE`. Note this is only safe **because M2 already removed the hardcoded `× 16`.** |

**Nothing else moves.** No template change, no guard change, no new `.vpy` stage — 4× is an integer scale, 1-in/1-out, dynamic H/W, and `_image_tile_kw`'s 256 tile applies exactly as it does to DAT.

**Order of operations.** Sourcing + licence row in `LICENCES.md` (M1's gate will fail the build otherwise) → `PHOTO_MODELS` entry → the three one-line changes → `BATCH_SEC_PER_MP` key → UI option → render and look.

**Acceptance criteria.** `resrgan-model-entry-complete` · `resrgan-batch-rate-key-present` · `resrgan-render-4x-dims` · `resrgan-fp32-not-flat`

`resrgan-batch-rate-key-present` is generalised deliberately: it asserts that **every** key in `IMAGE_MODEL_SCALE` has a matching key in `BATCH_SEC_PER_MP`. That closes the class, not the instance.

**Failure branch.** If the only ONNX source is the facefusion re-host and M1's licence audit cannot clear it, M4 is **deferred, not descoped** — the app already has two CC-BY-4.0 4× photo models (`4xRealWebPhoto_v4_dat2`, `4xNomos2_hq_dat2`, verified at `ai_deps.py:135-160`) and loses nothing critical. Real-ESRGAN x4plus is a nice-to-have third option, not a capability.

**Rollback.** Remove the dict entry and the `<option>`.

---

### M5 — DDColor colourise stage. **BRANCH POINT.**

**Goal.** Charter stage 4. Insert `{COLOURISE}` between `{DPIR}` and `{UPSCALE}` in `VPY_IMAGE_TEMPLATE`, implement the sRGB↔CIELab merge in `std.Expr` with zimg doing both nonlinear transfers.

**Precondition, absolute:** `probe-ddcolor-flexible-inference` (M0-B1) is green. If it is red, see the branch below before reading further.

**Exact files and functions.**

`core/enhance_core.py`:
- **`VPY_IMAGE_TEMPLATE:1470-1483`** — one new `{COLOURISE}` slot after `{DPIR}`, before `{UPSCALE}`. **The existing stage order is already the charter's order**, so this is a pure insertion between two adjacent lines; nothing proven is reordered.
- **New `_image_colourise_stage(size, ai_deps, callbacks)`** — its own builder that **never sees `tile_kw`**. ARCHITECTURE §A.3 is emphatic and I am repeating it because a future reader will reach for the existing idiom by reflex: `_image_upscale_stage:1744-1783` string-concatenates `tile_kw` into its call, and copying that pattern here is a **correctness bug, not a tuning mistake**. DDColor decides colour from *global* scene context; two adjacent 256 tiles independently pick different colour hypotheses for the same garment, and `overlap=16` cross-fades the **seam**, not the **decision** — a patchwork with 16px gradients between contradictory colourings, which scores *better* on every no-reference metric. That is CHARTER F3 exactly. `flexible_inference` defaults `tilesize=None → (clip.width, clip.height)` (`vsmlrt.py:3215-3216`), so **the correct call omits `tilesize` entirely**.
- **New `_lab_expr_block(w, h)`** — the five expressions from ARCHITECTURE §A.2, verbatim in structure:
  ```
  grey    = resize.Bicubic(src, format=GRAYS, matrix_s="170m", range_s="full")
  greyRGB = std.ShufflePlanes([grey,grey,grey],[0,0,0], RGB)
  small   = resize.Bilinear(greyRGB, S, S)          # S ∈ {256,384,512}, default 256
  ab      = vsmlrt.flexible_inference(small, ddcolor.onnx, backend=BE32)
  a_up    = resize.Bilinear(ab[0], W, H) ; b_up = resize.Bilinear(ab[1], W, H)
  lin     = resize.Bicubic(src, format=RGBS, transfer_in_s="srgb", transfer_s="linear")
  Ylin    = resize.Bicubic(lin, format=GRAYS, matrix_s="709", range_s="full")
  fy/fx/fz/X/Z/Rl/Gl/Bl  → std.Expr, ≤ ~20 RPN tokens each
  clip    = resize.Bicubic(RGB(Rl,Gl,Bl), transfer_in_s="linear", transfer_s="srgb")
  ```
  L is **never computed** — the forward and inverse L\* nonlinearities cancel, so `fy ≡ f(Y)` and the Y channel of XYZ is used directly. That is what keeps the expressions short enough to review.

**The four traps, each with its own check, because each one will bite.**

1. **`pow` on a negative base is NaN — and the published mitigation does not exist.** `std.Expr`'s `?` is a SIMD select, **not** a lazy branch: *both* arms are evaluated, so `x 3 pow` on a negative `fx` produces NaN before the select discards it. The cube arms are already safe (`x x * x *` never touches `pow`). **The cube root is not.** `ARCHITECTURE.md` §A.2's published expression is

   ```
   fy = Expr(Ylin, "x 1e-8 max 0.008856 > x 0.3333333 pow x 7.787 * 0.137931 + ?")
   ```

   In RPN, `x 1e-8 max` is consumed by the `>` comparison; the cube-root arm's operand is the **bare `x`**. And the clamp does nothing even where it sits, because `1e-8 < 0.008856` — so `max(x, 1e-8) > 0.008856 ⟺ x > 0.008856` for every real x. **The guard is identically a no-op and the operand it was meant to protect is unprotected.** This matters because `Ylin` comes from a Bicubic (Catmull-Rom, `b=0, c=0.5`) transfer conversion whose negative lobes produce `Ylin < 0` routinely at a hard black edge, and `std.Expr`'s `pow` is `exp(y·log(x))` with `log(negative) = NaN`. Whether the NaN survives depends on the select codegen — `blendvps`/`vblendvps` discards the unselected lane, so today it is silently benign — which is **worse** than either "guarded" or "known unguarded": the design's own safety argument is false, and any change to the select codegen turns it into black patches. Correct form — condition on raw `x`, clamp the operand:

   ```
   fy = Expr(Ylin, "x 0.008856 > x 1e-8 max 0.3333333 pow x 7.787 * 0.137931 + ?")
                    ^^^^^^^^^^^^^^^^^^ condition unchanged      ^^^^^^^^^^^^^^^^^^^^^^^ clamped cube root
   ```

   **This milestone amends `ARCHITECTURE.md` §A.2 trap 1.** → `colour-cbrt-operand-is-clamped` (asserts the clamp is on the pow operand in the *emitted* expression) and `colour-chain-survives-negative-ylin` (runs the chain on a clip deliberately containing negative linear-light Y).
1b. **`colour-no-nan-planes` as originally written could not detect NaN, and it was M5's most important safety check.** `PlaneStatsMin`/`PlaneStatsMax` are comparison reductions (`if (v > max) max = v`), and **every comparison against NaN is false**, so a NaN never becomes the min or the max: a plane that is 40 % NaN reports a perfectly finite min and max drawn from the non-NaN lanes. Combined with trap 1's non-guard, both mechanisms meant to catch "it renders black patches" failed closed-eyed. `PlaneStatsAverage` **is** a sum and does propagate (`anything + NaN = NaN`), so assert on it — and better, add an explicit NaN mask: in `std.Expr`, `x x !=` is 1 exactly where `x` is NaN (IEEE-754: NaN ≠ NaN), so `Expr([p], "x x != 1 0 ?").std.PlaneStats()` gives a NaN **fraction** directly. → `colour-no-nan-planes`, rewritten to `--mode nan-mask --require-fraction 0`.
2. **Frame props override `transfer_in_s`.** The project measured this for `matrix_in`/`range_in` and wrote it down at `enhance_core.py:1447-1453`: *"VapourSynth frame props take PRECEDENCE over matrix_in/range_in — the `_in` args are a FALLBACK."* The same is true of `_Transfer`. A BestSource PNG/JPEG carries a `_Transfer` prop that silently overrides `transfer_in_s="srgb"` and, worse, overrides `transfer_in_s="linear"` on the way back out, **double-applying a gamma**. Every transfer conversion must be preceded by `std.SetFrameProps(_Transfer=...)` or `std.RemoveFrameProps`. → `colour-transfer-props-pinned`.
3. **Out-of-gamut clipping shifts hue.** `0 max 1 min` per linear channel rotates hue on saturated out-of-gamut Lab, which DDColor's `ab` does produce on skies and skin. It is the honest simple choice for v1; the follow-up is a desaturate-toward-`Ylin` soft clip. **Record it in the sidecar** as a known artefact (`synthesis.notes: ["out-of-gamut linear RGB was clipped per-channel"]`, M7) rather than pretending it isn't there.
4. **`input_name` must stay the literal default.** facefusion's `forward` names the tensor `'input'`; `vsmlrt.inference`/`flexible_inference` default `input_name="input"` (`vsmlrt.py:3122,:3209`). Passing `None` calls `get_input_name` → `vsmlrt.py:3238 import onnx` → **fatal in the embedded Python** (no pip, no numpy, `ai_deps.py:31`, `_patch_pth:270-296`). The default saves us; do not "improve" it. → `colour-input-name-literal`.

5. **The `ab` clips need their frame props stripped and both ends of the resize pinned.** The resize itself is safe — bilinear on an upscale is a convex combination, so signed a\*/b\* cannot be pushed out of range, and zimg applies no chroma-location shift to a GRAYS clip. **The props are the hazard.** Three facts compose badly: (i) VapourSynth's `resize` derives `range_in` from the `_ColorRange` frame prop, and absent a prop the default for **GRAY and YUV is limited** (RGB is always full) — and a GRAYS clip is treated as *luma*, so any remap that occurs is the luma one, `(x − 16/255)·255/219`, applied to **signed CIE a\*/b\***; (ii) `flexible_inference` extracts its extra outputs via `clip.std.PropToClip` (`vsmlrt.py:3195`), and the props on those frames are inherited from the RGBS parent, plausibly `_Matrix = 0` and `_ColorRange = 0` — and **`_Matrix = 0` on a GRAY clip is not a valid combination**, which zimg may reject outright ("no path between colorspaces") or silently ignore, depending on version; (iii) this project's own documented lesson (`enhance_core.py:1446-1449`) is that **frame props take precedence over the `_in` arguments**, and the plan applied that lesson to `_Transfer` and stopped there. The concrete failure is not exotic: the sibling lines in the same emitted block carry `range_s="full"`, so the single most likely thing anyone does when the `a_up` line behaves oddly — or when someone tidies the block for consistency — is add `range_s="full"` to it. That applies `a' = 1.164·a − 0.0731`: **a ~16 % saturation boost plus an achromatic-point shift, i.e. a hue rotation on every colourised photo.** It renders beautifully, nothing throws, and no check in the original 76 would fire. Fix:

   ```
   ab0  = ab[0].std.RemoveFrameProps(["_Matrix","_ColorRange","_Transfer","_Primaries","_ChromaLocation"])
   a_up = core.resize.Bilinear(ab0, W, H, range_in_s="full", range_s="full")
   ```

   `RemoveFrameProps` is a core function — no new plugin. → `colour-ab-props-stripped-and-range-pinned` (source-level) **and** `colour-ab-upsample-preserves-signed-values` (numeric: inject a known signed pattern spanning −110..110 and assert min/mean/max survive, which is the guard that outlives any future prop change).

6. **`resize.Bilinear(greyRGB, S, S)` is NOT `cv2.resize` on a downscale, and `ARCHITECTURE.md` §A.2's `# == cv2.resize default` comment is false.** OpenCV's `INTER_LINEAR` samples a fixed 2×2 neighbourhood regardless of the scale ratio and does **no** low-pass filtering when shrinking (which is why `INTER_AREA` exists). zimg widens the triangle kernel by `max(1, 1/scale)` and low-passes to the destination Nyquist. At 12 MP → 512² the ratio is ~7×: OpenCV takes 2 taps out of every ~7 source pixels, zimg averages ~14. **The two produce visibly different images.** Anti-aliased input is probably *better* for a colouriser — that is not the point. The point is that the plan's correctness argument for the whole input path is bit-level fidelity to facefusion's `prepare_temp_frame`, and the same paragraph forbids "improving" `matrix_s="170m"` to 709 *because it would change the model's input distribution* — while the very next line changes that distribution far more, and asserts it does not. **Two fixes.** (a) The comment becomes `# zimg anti-aliases the downscale; cv2.resize INTER_LINEAR does not. Deliberate deviation from facefusion.` and it is recorded in the sidecar's `synthesis.notes`. (b) **The ground truth must be generated from the same greyscale 512² clip the `.vpy` produces**, dumped from the `.vpy`, not from an independently OpenCV-resized copy — otherwise the reference and the `.vpy` disagree for a resampling reason and it gets debugged as a Lab-maths bug inside a chain where every failure mode is silent. That is how M5's fat right tail gets fat. → `colour-groundtruth-isolates-resampler`.

Plus: `cv2.COLOR_BGR2GRAY` is Rec.601 on gamma-encoded values, so `matrix_s="170m"` reproduces it exactly. **Do not "improve" it to 709 or to linear-light luma** — it would move the model's input distribution away from what it was exported against.

**The colour engine is not reachable from the UI until M8 (RT-3 J3, valley 2).** M5 inserts `{COLOURISE}` into the template and its original file list touched `ui/index.html` and `ui/app.js` — i.e. it exposed the control. Between M5 and M6, turning it on produces **one** file, a colourised upscale, with no mono primary beside it, no preservation master, no sidecar, no C2PA, no IPTC term, no `interpretive` label, no era warning and no "it guesses" copy, written into the user's output folder as the app's normal `[enhanced]` result. **That is colour as the sole, unlabelled, unrecorded primary output — the precise state `CHARTER.md:105` R5 forbids**, and the only thing standing between the increment and a charter violation was that the user does not tick a box the milestone deliberately added. One guard: `_image_colourise_stage()` **raises unless invoked through the orchestrator's `_stages` path**, and the `imgColourise` control is **not added to `index.html` until M8**. The colour engine can still be built, probed and fully validated headlessly — `colour-expr-matches-groundtruth` never touches the UI. → `colour-unreachable-without-orchestrator`.

**Exit condition — the DDColor asset is pinned by HuggingFace commit SHA and its LFS SHA-256 is recorded.** `facefusion/facefusion-assets`' `ddcolor.onnx` (980,103,562 B) is not the upstream author's artefact; it is FaceFusion's re-export of piddnad/DDColor's weights, fetched from a party with no relationship to either the model's author or this project. **HF commit SHAs are immutable by construction**: use `https://huggingface.co/facefusion/models-3.0.0/resolve/<COMMIT_SHA>/ddcolor.onnx`, and take the LFS SHA-256 for free from a `HEAD` request's `X-Linked-Etag` — no download needed. That hash goes into M0-C's `PINS` table **and** into `stages[].model_sha256`, so the provenance layer and the integrity gate read one number. The same applies to `real_esrgan_x4.onnx` (69,539,503 B) at M4 — whose own check previously settled for a *"HEAD-verified size"*, which is a size floor and not integrity. **If the asset resolves to a self-export instead (M1's option (b)), the sidecar must record it as a self-export whose hash matches nothing published** — a provenance cost that is recorded, not hidden. → `model-assets-commit-pinned`.

**Model size as a user control, not a constant.** Expose 256 (default, matches facefusion's `frame_colorizer.py:146`) / 384 / 512. Larger is not automatically better — DDColor was trained at 256 and 512 changes the effective receptive field. This is one of the few knobs that plausibly changes the answer to "is it usable?", so Nic should be able to A/B it on a real photo.

**Order of operations.** `_lab_expr_block` against M0's frozen ground truth on a **synthetic 24-patch colour chart** *first*, with DDColor bypassed and a known `ab` injected — this isolates the colour maths from the model. Only when `colour-expr-matches-groundtruth` is green: wire `flexible_inference` in, then render one real monochrome family photo and look at it.

**Acceptance criteria.** `colour-expr-matches-groundtruth` · `colour-groundtruth-isolates-resampler` · `colour-cbrt-operand-is-clamped` · `colour-chain-survives-negative-ylin` · `colour-stage-omits-tilesize` · `colour-stage-no-format-braces` · `colour-input-name-literal` · `colour-transfer-props-pinned` · `colour-ab-props-stripped-and-range-pinned` · `colour-ab-upsample-preserves-signed-values` · `colour-no-nan-planes` · `colour-runs-before-upscale` · `colour-unreachable-without-orchestrator` · `r5-no-two-generative-slots-in-emitted-vpy` · `model-assets-commit-pinned`

`colour-runs-before-upscale` is a source check on the template slot order, not a render check. R3: DDColor's `ab` comes out of a fixed 192–512 internal grid regardless, so running it after a 4× gains **zero** chroma detail and costs 16× the RAM on the `ab` upsample and the whole Lab chain. The ordering is a contract, so it gets a contract check.

#### The branch — if `probe-ddcolor-flexible-inference` is RED

If shape inference pins DDColor's output (fixed `sizes` rather than `scales` on its internal `Resize` nodes), `vs_onnxruntime.cpp:366` throws `"output dimensions must be divisible by input dimensions"` at session create and **no amount of VapourSynth-side code fixes it**. `specifyShape` (`common/onnx_utils.cpp:29-92`) rewrites the proto and re-runs shape inference *before* the session exists, so the divisibility check is evaluated against inferred dims.

**Void on a red B1:** M5 entirely; M6's Pass B'; M7's `colour_derivative` artefact role and the chroma rows of the synthetic-pixel meter; M8's `ColourisePanel` and refusals R-1/R-2; M9's `Mono · Colour` and `Orig · Colour` compare pairs.

**Still valid:** M1, M2, M3, M4, M6 (Pass A + Pass B only), M7 (mono restoration provenance — arguably *more* valuable, since `algorithmicallyEnhanced` is the honest term for a pipeline with no invented semantics), M8 minus the colour panel, M9 minus two pairs, M10, M11.

**The escape hatch, and its different cost.** ARCHITECTURE §A.2 row 5: wrap `ddcolor.onnx` offline so it takes full-res gray-as-RGB and emits full-res sRGB — internal `Resize` → ddcolor → `Resize` ab → Lab merge → RGB. Result is 1-in/1-out, 3 channels, 1× scale: satisfies `checkIOInfo` with **no** `flexible_output` and **no** Lab in VapourSynth at all. Every required op (`Resize`, `Concat`, `Pow`, `Where`, `MatMul`) is DML-supported.

Its cost is *different in kind*, not just larger:

- **+6–10 h** of host build machinery: `onnx` 1.22.0 (cp312 win_amd64 wheel exists) + `onnxconverter_common` as host build dependencies, a graph-surgery script, and a reproducible-build story so the artefact can be regenerated.
- **It deletes `_lab_expr_block` and its ~10 h of Expr work**, so the *net* schedule delta is roughly zero to +4 h. The reason to prefer `std.Expr` was never cost.
- **It ships a derived ~980 MB artefact whose SHA-256 matches nothing published.** That directly undermines M7, whose entire value is recording *published* model hashes. Mitigation: a `derived_from` field carrying the upstream hash plus the surgery script's own hash — the same field STACK-DECISION §E already reserves for a future TRT migration. It is a mitigation, not a cure.
- **It moves the one correctness-critical transform into a binary blob** nobody can inspect at runtime or diff in review. `colour-expr-matches-groundtruth` becomes a black-box end-to-end check instead of a check on reviewable arithmetic.

**Who decides.** Not the plan. On a red B1 the plan stops, presents the three options — (a) surgery with documented provenance debt, (b) ship v0.12.0 as the restoration tier without colour, (c) park colourisation and revisit when a first-party ONNX or a different colouriser appears — and Nic picks. Option (b) is the honest default: it still closes half the charter's stated capability gap (`CHARTER.md:12`), and it is the option that does not put a 980 MB unverifiable blob at the centre of a provenance feature.

**Rollback.** `imgColourise` defaults off; `{COLOURISE}` renders `""`; the graph is M3's graph. No data transformed, no file rewritten.

---

### M5.5 — COLOUR VERDICT: a blinded human judgement of the colourisation. **HARD DEPENDENCY OF M6.**

**Goal.** Make it possible for a check to go red because the colour is *ugly*.

**Why this milestone exists.** Trace every check that touches the colour path — `colour-expr-matches-groundtruth`, `colour-no-nan-planes`, `colour-stage-omits-tilesize`, `colour-runs-before-upscale`, `colour-input-name-literal`, `colour-transfer-props-pinned`, `colour-stage-no-format-braces`, and every one this resolution pass added. **All of them are technical correctness. Every one passes on a pipeline that computes flawless CIELab arithmetic over a colouriser output that is muddy, brown, plastic-skinned and unusable.** That is not hypothetical: DDColor's own documented limitations — no hint, no reference, no palette, and a known systematic failure on orthochromatic stock — are quoted accurately in both the charter and the UX spec.

`CHARTER.md:15`, success criterion 1, is *"A real family photo is colourised end-to-end in the installed app and **Nic says the result is usable**."* The plan's only answer to this was M0-A — and **M0-A judges the installed v0.11.0**, which has no colourisation, no SwinIR, no SCUNet and no Real-ESRGAN. `run_gate.py` calls `core.render_image(p, opts, cb)` against the *existing* DAT upscaler. That verdict answers "do you prefer a 4× DAT upscale to your original scan?" and says **nothing whatsoever** about whether the colouriser is any good. `full-suite-green` asserts only that no check was SKIPPED. The only hooks for aesthetic judgement in the whole plan were two prose instructions with no check id and no exit code — *"render one real monochrome family photo and look at it"*. **Prose is what got deferred four times.**

The asymmetry was backwards: the plan wrapped the *upscaler* — deterministic, already shipped, already host-verified — in a blinded, seeded, forced-choice, undo-proof, latency-recorded, schema-validated gate, and shipped the *colouriser* — interpretive, generative, high-variance, the thing most likely to look wrong — on arithmetic checks alone. **33 hours (M6–M11) of orchestration, provenance, controls, result surfaces and release sit on top of an output whose usability had never been tested by anyone.**

**Deliverables. Marginal cost ~1 h dev, ~6 min of Nic's time.** The harness, the blinding protocol, the verdict schema and `judge.html` all already exist from M0. This is a second `--surface` argument and a second question string.

- `tools/gate/run_gate.py --surface colour` — draws 10 real **monochrome** family photos (cohort `scanned-mono-print`, enforced by `gate-verdict-cohort-recorded`), renders each twice through the M5 engine: **mono restoration** and **colour interpretation**, randomised left/right, no labels, equal display box.
- `judge.html` reuses its existing C4/C5 states verbatim, with one changed string.
- The verdict is written by the same schema module to the same directory, with `surface: "colour"` so `gate-verdict-passed --surface upscale` and `colour-verdict-passed --surface colour` read different files and cannot be confused.

**Two design notes, so this is not theatre.**

1. **The question must be "would you show this to family?", not "which is better?".** A forced choice between mono and colour on an aesthetic axis measures *novelty*. The archive's purpose measures *willingness to publish*. The threshold is 7 of 10 would-show, at n ≥ 8 for a reduced denominator, on the same operating characteristics stated at M0-A (17 % false pass, 35 % false fail at n=10 — and the same one-re-sample / one-re-tune policy applies, recorded as `run_kind`).
2. **It runs BEFORE M6, not at M11.** A gate placed after the work it authorises is a post-mortem. This is the whole point: it buys the ability to stop before spending 33 hours.

**Acceptance criteria.** `colour-verdict-passed`

**Failure branch.** A colour verdict below threshold is **a result, not a bug**, and it is the cheapest result in the plan. M6 is blocked for the *colour derivative only*: Pass A and Pass B (the mono path) are unaffected and M6 proceeds as the M5-void shape already specifies — M7 keeps mono provenance, M8 loses the `ColourisePanel`, M9 loses two compare pairs. **Do not re-tune the colour model to chase a pass.** The one permitted intervention is DDColor's `imgColourSize` (256 / 384 / 512), which M5 already exposes precisely because it plausibly changes the answer to "is it usable?"; a second failure means colourisation does not clear the bar for this archive and OD-1 option (b) is the answer, decided on evidence rather than on hours already spent.

**Also update `CHARTER.md:15`** to name `colour-verdict-passed`, so the criterion and the gate cannot drift apart.

**Rollback.** Delete the colour verdict file. No app source changes in this milestone.

---

### M6 — Option 3 orchestrator: restoration master + two derivatives

**Goal.** Implement the accepted §H Option 3 shape (score 20 vs 18 vs 13):

```
Pass A   source → {DEGRADE} + {DPIR}                  NATIVE res, 1× → 16-bit TIFF "restoration master"
Pass B   master → {UPSCALE} → {RESIZE}                → mono deliverable        [restored]
Pass B'  master → {COLOURISE} → {UPSCALE} → {RESIZE}  → colour deliverable      [restored-colour]
```

The decisive argument is not performance. CHARTER F1 (gate deferred four times) and F3 (degradation that scores *better* on NR metrics) are both attacked by the same thing: **an intermediate on disk that Nic can look at**, so he can judge the cleaner independently of the colouriser.

**Exact files and functions.**

`core/enhance_core.py`:
**File list, corrected.** The original list named `render_photo_pipeline`, `_image_mp_guard:1786-1833`, `IMAGE_RAM_FACTOR:1495`, `app.py` and `ui/app.js`. It must also name **`_image_out_args:1673-1691`**, **`_image_is_deep:1419-1440`**, **`render_image:1911-1913`**, **`render_image:1963`** and **`render_image:1965`** — four of this milestone's defects live in functions the milestone did not open.

- **New `render_photo_pipeline(path, opts, callbacks)`** — a thin orchestrator that calls `render_image()` 2–3 times with different stage sets and returns a list of artefact records. **`render_image` stays the tested unit and is not restructured.** Its `opts` gains `_stages` (internal, not user-facing) selecting which template slots are live, plus `_forceDeep`, `_forceRotation` and `_suffix` (below).

- **The master's bit depth follows the PIPELINE, not the source. This is a defect fix, not a preference.** `_image_out_args(fmt, quality, deep)` (`:1673-1691`) emits `pf = "rgb48le" if deep else "rgb24"`, and `deep` is `_image_is_deep(path)` — **a property of the source file**, deliberately so: *"Bit depth follows the SOURCE… An 8-bit JPEG upscaled by a model trained on 8-bit data gains no real tonal information from a 16-bit container."* That rule is **correct for deliverables and wrong for the master.** Option 3's own justification says *"the source is an 8-bit JPEG in nearly every real case"* — which is exactly what makes `deep = False`, which makes `pf = "rgb24"`. Concretely: Nic restores `Nana-1932.jpg`; Pass A writes `Nana-1932 [master].tiff` as **rgb24**; the cleaner's float output — the whole reason for a master — is quantised to 8 bits *before* DDColor and *before* the 4× upscale read it; both derivatives are built on an 8-bit intermediate, which is **strictly worse than Option 1's all-float graph on the axis Option 3 was chosen for**; `master-tiff-16bit` exits non-zero; M6 stalls; and the documented failure branch ("do not ship Option 3, fall back to Option 1") fires for the wrong reason. Fix — an explicit override consumed at `:1965`:
  ```python
  deep = bool(opts.get("_forceDeep")) or _image_is_deep(path)
  out_args, out_label = _image_out_args(fmt, quality, deep)
  ```
  set by `render_photo_pipeline` **for Pass A only**. Deliverables keep the existing source-follows-depth rule unchanged. → `master-depth-independent-of-source`.

- **Bit-exactness at 16 bits is arithmetically impossible, and the check that demanded it would have killed the accepted architecture.** The only pipe out of `vspipe` in this codebase is `-c y4m` (`render_image:1985`), and **y4m has no RGB representation** — the yuv4mpegpipe muxer carries mono/420/422/444 only — so the template's terminal line is fixed at `resize.Bicubic(clip, format=vs.YUV444P16, matrix_s="709", range_s="limited")` (`:1481`), **limited** range, pinned deliberately because y4m carries no matrix/range tag. 16-bit limited range uses Y ∈ [4096, 60160] (56,064 of 65,536 codes) and C ∈ [4096, 61440] (57,344 codes); the representable volume ratio is `(219/255)·(224/255)² ≈ 0.663`, so a 16-bit RGB → limited YUV444P16 → 16-bit RGB round trip **cannot be injective** — roughly a third of RGB48 codes collide by pigeonhole. Error is ≤ 1–2 LSB at 16 bits (photographically irrelevant), but `PSNR = ∞` is impossible. **The measured PSNR ∞ recorded at `enhance_core.py:1464-1469` and in CLAUDE.md v0.10.0 was an 8-bit round trip** — 8 bits of headroom inside a 16-bit limited container, which is exactly why it was exact. So the moment the master is genuinely rgb48le, the original `master-roundtrip-bitexact --require inf` goes red **permanently**, and M6's failure branch abandons Option 3 — scored 20 vs 18 vs 13, and chosen for the debuggability that attacks CHARTER F1 and F3 — because a check written for the 8-bit case was applied to the 16-bit case. **The two defects above were mutually exclusive as written: fixing either one failed the other.** Two replacements:
  - `master-roundtrip-bounded-16bit` — the correct 16-bit assertion is `max |Δ| ≤ 2 LSB16` and `PSNR ≥ 96 dB`, ~8 bits better than the 8-bit deliverable and unambiguously "lossless enough".
  - `master-roundtrip-bitexact-8bit` — keeps the property that was actually measured, as the regression guard for anyone who touches `:1481` or the ffmpeg `scale=in_color_matrix` pairing. **Its comparison is master-pixels → re-read-pixels, never camera-JPEG pixels**: a camera JPEG is `yuvj420p` with subsampled chroma, and the 4:2:0 → 4:4:4 → RGB conversion is not an identity, so "source → master → re-read is bit-exact" was ill-posed (RT-2 D-2).
  
  **This also amends `ARCHITECTURE.md` §H Option 3's prose**, which describes the hop as *"into lossless 16-bit RGB"*. It is not. It is RGBS float → YUV444P16 limited (709) → RGB48: two matrix conversions and a studio-swing squeeze. Saying so costs nothing and stops the next reviewer re-deriving it.

- **EXIF rotation currently fires ZERO times, not once — suppression was specified and injection was not.** `_image_rotation(path)` (`:1368-1397`) reads the rotation from **the file it is given**, via ffprobe `side_data=rotation`; its docstring is unambiguous that *"BestSource does NOT apply the rotation… Without correcting it here, every EXIF-rotated photo comes out sideways."* `render_image` calls it at `:1911` on its own `path` argument. **But Pass B and Pass B′ call `render_image(master_tiff, …)`,** and `_image_rotation(master.tiff)` returns **0** — ffmpeg's TIFF encoder writes no rotation side data, and the master was deliberately written in raw orientation. So `rot = 0`, `_image_rotate_vf(0)` returns `""`, and **no transpose is emitted on the delivery pass either.** Every EXIF-rotated portrait is delivered sideways — and `CLAUDE.md:119` records that *both* real camera JPEGs tested carried `rotation=-90`, *"so this is the common case, not an edge case"*. This is the literal bug `CLAUDE.md:119` records as fixed, reintroduced by the milestone whose own check was named `exif-rotation-applied-once`. Worse, that name invites the weaker implementation — "the transpose appears not more than once in the two ffmpeg command lines" — which **passes on zero**. Fix — `_forceRotation: int` consumed at `:1911`:
  ```python
  rot = opts.get("_forceRotation")
  rot = _image_rotation(path) if rot is None else int(rot)
  ```
  `render_photo_pipeline` reads the rotation **once from the original source**, passes `_forceRotation=0` to Pass A and `_forceRotation=<rot>` to Passes B/B′, and records it in the sidecar as R1 requires. Note this also fixes `raw_w, raw_h` at `:1912-1913` and therefore `_image_tile_kw`, which is currently transposed for the same reason. The check is replaced by `exif-rotation-applied-exactly-once-end-to-end`, which asserts a rotated portrait fixture produces a deliverable whose **probed display dimensions are portrait** and a master whose dimensions are **landscape** — an end-to-end orientation assertion, not a command-line count.
- **`IMAGE_RAM_FACTOR:1495` → a stage-dependent function, in the `max(...)` form, and the guard's status is decided rather than left ambiguous.** Today it is one scalar, 2.3, calibrated on the measured 236 MP render (`:1489-1495`). `F`, `C_transient` and `C_resident` come from **M0-B4's measurement**, not from ARCHITECTURE's estimate; `ram-constants-are-measured` fails if the source still contains the estimated literals.

  **The formula's shape was wrong, for a reason stated in the plan's own paragraph and not carried into the arithmetic.** `ram_gb ≈ F·out_mp·12/1e9 + C` **adds two peaks that occur at different times.** ARCHITECTURE §A.4(a) derives `C` from `common/onnx_utils.cpp:94-128` — *"parses the entire file into a protobuf `ModelProto` (file + proto ≈ 2 GB transient), runs `InferShapes`, and then ORT builds its own session copy"* — and that ~2 GB transient happens at **session create, before frame 0 is pulled**, while the full-resolution Lab chain peaks **during frame 0**. `peak(a ∪ b) = max(peak a, peak b)` when they are disjoint in time. Only the ~1 GB fp32 ORT session copy is genuinely co-resident. Correct shape:
  ```
  ram_gb ≈ max( C_transient ,  F·out_mp·12/1e9 + C_resident )
  C_transient ≈ 2.0–2.5 GB   (protobuf parse, session create only)
  C_resident  ≈ 1.0–1.3 GB   (ORT fp32 weights, live for the whole render)
  ```
  At 236 MP the summing form gives 14.2 + 3.0 = **17.2 GB**; the corrected form gives max(2.5, 14.2 + 1.2) = **15.4 GB**, 12 % lower. At 2 MP it is 3.1 GB vs 2.5 GB, ~25 % lower. → `ram-model-uses-disjoint-peak-form`.

  **And the guard is DECLARED COSMETIC for this increment.** `_image_mp_guard` (`:1786-1834`) computes `ram_gb` **inside the refusal branch** and uses it **only in the error string**; the refusal test is `out_mp > max_mp` and nothing else. So the F/C exercise as originally specified changed one sentence in a message the user only sees when they have *already* been refused on a megapixel count — while `probe-image-ram-constants` is an 1800-second host probe and `ram-constants-are-measured` is an M6 exit gate, and B4 was declared *"blocking for M6"*. **The most expensive probe in M0 was gating the most expensive milestone in the plan to fix a number in a string.** The decision, made here rather than left implicit: **the constants stay cosmetic in v0.12.0** — they make the refusal message honest and nothing else — and B4 is therefore **not** a hard M6 block; if `probe-image-ram-constants` cannot run, the guard ships the base 2.3 factor and the message says so. Making the guard RAM-aware (compare against measured free RAM at render time, refuse only above a stated headroom) is a **follow-up with its own decision**, because too-conservative is the worse failure direction here: on a 31.7 GB machine, `F = 5.0 + C = 3.0` would refuse at ~200 MP where the measured 236 MP render **succeeded at 6.4 GB peak** (`CLAUDE.md:121`, which also records that this guard *"blamed the wrong resource for a month, and its fear was measured false"*). → `ram-guard-refuses-nothing-it-refused-before` sweeps the (w,h,scale,max_mp) grid with colourise off and asserts the refused set is **identical** to v0.11.0's, so a re-fit cannot silently become a capability regression.

  One further caution carried forward: the min-free-RAM sampler that reported **138.9 GB of free RAM on a 31.7 GB machine** is still in the codebase and is still broken. B4 must read `vspipe`'s working set directly and **must not be believed if it disagrees with `psutil` by an order of magnitude** → `ram-probe-sanity-vs-machine-total`.
- **`_image_mp_guard:1786-1833` — error text must branch.** Lines `:1829-1832` hard-code *"the GPU only ever sees %dx%d tiles"* with `IMAGE_TILE`. With colourise on, the GPU sees a 512×512 whole frame *and* 256 tiles for the upscaler. **The sentence becomes false**, and this string is the only thing standing between the user and a failed render. Its **core contract is untouched**: the v0.11.0 comment at `:1793-1798` (measure the model output, never the target) remains correct and must not be "fixed" — colourise runs *before* upscale, so the guard's `scale` is still the upscaler's, still measured on the intermediate.

- **`run_streaming` grows a two-process form, and `cmd /c` leaves the render path.** Replace `run_streaming('cmd /c "' + pipeline + '"')` (`:868`, `:1989`) with two `Popen`s wired `stdout`→`stdin`. **This milestone already opens `run_streaming` for the two-pass/three-pass orchestration; deferring means opening the same function twice**, which is why `SECURITY-AUDIT.md` §10 item 7 assigns CMD-1 here and why the window closes when M6 ships. Three known defects collapse into one refactor. **(a)** `cmd.exe` performs `%`-expansion in parse phase 1, **before** it processes `& | ^ < > ( )`, and **the expanded text is re-parsed** — double quotes do not suppress it — so `Grad ceremony 100%COMPLETE%.jpg` silently opens the wrong path **today**, and a controlled environment variable turns the same defect into command injection; the directory component is never sanitised at all and it comes from the free-text `outDir` (`ui/app.js:182`) or a dropped folder name. **(b)** The *"must be one quoted string or subprocess backslash-escapes the inner quotes"* comment at `:862-866` exists **only** because of `cmd` and is deleted with it. **(c)** `cancel_all`'s `taskkill /F /T` workaround (`:534-548`, with its measured 75-second orphan-render incident) exists **only** because `cmd.exe` interposes between `Popen` and the real children — two `Popen` handles are terminated directly. **The acceptance criteria therefore cover cancellation behaviour**, because removing the shell changes how cancel works. → `no-shell-pipeline`, `cancel-terminates-without-taskkill`.

- **UNC paths are refused at ingest.** Nothing in `_on_drop`, `probe_image`, `scan_folder` or `render_image` rejects `\\host\share\...` today. Opening one makes Windows authenticate outbound to that host — the standard NetNTLMv2 capture and relay setup — and silently converts a "local, offline" render into a network transfer of the source file. Reject any path where `os.path.splitdrive(p)[0]` starts with `\\`, including the `\\?\UNC\` form, at **every** ingest point, with a refusal that says why. Note the only UNC handling anywhere in this plan before this amendment was the *sidecar-privacy regex* — UNC as a string not to write, never as a path not to open. **`explorer` and `taskkill` are invoked by absolute path** — `os.path.join(os.environ["SystemRoot"], "explorer.exe")` and `...\System32\taskkill.exe` — because `CreateProcess` searches the application directory and the current directory before System32 (`app.py:793`, `core/enhance_core.py:546`). → `ingest-rejects-hostile-paths`, `subprocess-absolute-system-paths`. The user-facing refusal string is **R-7 — network location**, with the offer `Copy the file here first`, and it lands in M8's catalogue.

- **Three minor corrections folded in here because they touch the same functions (RT-2 D-3, D-4, D-5).** (i) `render_image` hard-codes its output suffix at `:1963` — `sanitize(base) + " [enhanced]." + fmt` — while this plan's artefacts are `[restored]`, `[restored-colour]` and a master. M6's rollback claims *"`render_image()` is unmodified in signature"* while `pipeline-writes-declared-artefacts` asserts the plan line names exactly the files that appear; add `_suffix` to `opts` and `:1963` to the file list. (ii) `_work_batch`'s per-item event carries a **scalar** `file` (`app.py:583-589`) and `ui/app.js` consumes it, but Option 3 returns 2–3 artefacts per item; widen to `files: [...]` with `file` retained as `files[0]` for compatibility, and check both ends → `batch-item-event-carries-all-artefacts`. (iii) **Master disk cost is not modelled and the encoder default is wrong for the job**: a 12 MP `rgb48le` TIFF is ~72 MB uncompressed, `_image_out_args` emits `["-c:v","tiff","-pix_fmt",pf]` with **no `-compression_algo`**, and ffmpeg's TIFF encoder defaults to `packbits` — a run-length coder that achieves essentially nothing on photographic data. A 200-photo batch writes **~14 GB of masters**. Add `-compression_algo deflate` (≈ 30–50 % on 16-bit photos, still lossless, still readable by ffmpeg's decoder) → asserted by `master-tiff-16bit --require-compression deflate`. If OD-2 resolves to a 16-bit PNG master, (iii) is moot and C-3 retires with it.

`app.py`:
- **`BATCH_SEC_PER_MP:125-126` → `const[stage] + rate[stage] * mp`.** DDColor's cost is **constant per image** (fixed 512² inference), not per megapixel. A batch of 200 phone snaps would be projected at near-zero and take an hour. This is a **UI↔engine contract change**, not just a new dict key — `env_info` ships it at `:613` precisely so the two cannot drift, and `ui/app.js:105,569-600,1327` reads `batchSecPerMp` and must change shape with it. `batch-eta-const-plus-rate` asserts both ends agree.
- **`_work_batch:514-592`** calls `render_photo_pipeline` instead of `render_image`. Its "one bad file must not kill the run" contract (`:568-578`) is preserved **verbatim** — the orchestrator raises, the batch skips. `batch-item-failure-skips-not-aborts` is written against a folder with a deliberately corrupt file in position 3 of 5.
- `batch-done` (`:590`) gains a count of unsigned/partial outputs so a 200-photo run cannot hide 200 silent failures (this lands fully in M7 but the event field is added here).

**Order of operations.** Golden-artefact capture from M3 → orchestrator with Pass A + Pass B only (mono path, no colour) → `master-depth-independent-of-source`, `master-roundtrip-bitexact-8bit` and `master-roundtrip-bounded-16bit` green → `exif-rotation-applied-exactly-once-end-to-end` green → Pass B' → guard/RAM re-fit against B4 → ETA contract on both ends → batch.

**Acceptance criteria.** `pipeline-writes-declared-artefacts` · `master-tiff-16bit` · `master-depth-independent-of-source` · `master-roundtrip-bounded-16bit` · `master-roundtrip-bitexact-8bit` · `exif-rotation-applied-exactly-once-end-to-end` · `batch-item-failure-skips-not-aborts` · `mp-guard-text-branches` · `batch-eta-const-plus-rate` · `batch-item-event-carries-all-artefacts` · `ram-constants-are-measured` · `ram-model-uses-disjoint-peak-form` · `ram-guard-refuses-nothing-it-refused-before` · `no-shell-pipeline` · `cancel-terminates-without-taskkill` · `ingest-rejects-hostile-paths` · `subprocess-absolute-system-paths` · `flat-backstop-covers-all-model-stages`

The round-trip pair protects the day this project already paid for: the y4m hop is exact **only** with the exact 709/limited pinning on both ends (`enhance_core.py:1464-1469`, measured PSNR ∞ vs 27 dB when mismatched). Option 3 adds exactly **one** quantisation hop, at native resolution, before any generative stage. `master-roundtrip-bitexact-8bit` keeps the measured 8-bit property as the regression guard; `master-roundtrip-bounded-16bit` states what is actually achievable at 16 bits and why ∞ is not.

`pipeline-writes-declared-artefacts` closes the loop with UX-SPEC §7.4: the plan line printed on the Enhance card (`→ {base} [restored].png · {base} [restored-colour].png · 2 sidecars`) must name exactly the files that appear. A plan line that lies is worse than no plan line.

**Failure branch.** If the master round-trip exceeds **2 LSB at 16 bits or 96 dB PSNR** — *not* "is not bit-exact", which is unachievable and was the original trigger — **do not ship Option 3**: fall back to Option 1 (all stages in one `.vpy`, `ARCHITECTURE.md:388-393`) for v0.12.0 and record it as a deviation from the accepted architecture, with the reason. Option 1 costs the debuggability that was the whole argument for Option 3, so this is a real loss and should be visible in the ADR log, not buried. Note also that **the format branch is decided at M0 now, not here** — `probe-bestsource-opens-16bit-tiff` fires at M0 and its red branch is **OD-2**.

**Rollback.** `imgKeepMaster=false` + single-artefact mode gives v0.11.0's one-file-out behaviour. `render_image()` is unmodified in signature and still directly callable, so the orchestrator can be bypassed entirely.

---

### M7 — Provenance layer: sidecar schema 1, C2PA, IPTC

**Goal.** Charter R5 — every output carries a record sufficient to reconstruct exactly what was done to it.

**Exact placement, and the hazards.**

- **Where the sidecar is written.** Inside `render_image` (`:1836-2035`), **after** the `_image_output_ok` gate (`:1998`) and after the `_image_looks_flat` backstop (`:2017-2027`), **before** the final `probe_image`/progress at `:2029-2031`. Every delete path (`:2006-2010`, `:2019-2022`) is upstream of that point, so a failed render can never leave an orphan sidecar.
- **`_unique_path` interaction.** `outfile` comes from `_unique_path(...)` at `:1963`, which may rename to `foo [enhanced] (2).png` (`:91-98`). The sidecar must be derived from the **returned** `outfile`, never recomputed from `base`/`out_dir`. And it must be **appended**, not extension-replaced: `sidecar = outfile + ".c2pa.json"`. Replacing the extension collides when `foo [restored].png` and `foo [restored].jpg` exist in the same folder — both map to one `.json`, and `_unique_path`'d independently they desynchronise from their images. Appending is collision-free by construction. → `sidecar-path-is-appended`.
- **C2PA embedding vs the output guard.** `c2pa` writes the manifest *into* the image, mutating a file `_image_output_ok` has already blessed. Sign to `outfile + ".signing.tmp"` then `os.replace` — the identical idiom `ensure_photo_model` already uses at `ai_deps.py:215` — then re-run `_image_output_ok`. **If signing fails, keep the unsigned image and the JSON sidecar and warn.** Never delete a good render because a signature failed. → `c2pa-failure-keeps-image`.
- **Batch interaction.** `_work_batch` (`app.py:514-592`) treats any exception as a skip (`:568-578`). Provenance failures must therefore **raise nothing** — they warn via `callbacks.warn` and the batch continues, with `batch-done` (`:590`) carrying a count of unsigned outputs.
- **Runtime separation, confirmed.** Host app Python is plain CPython 3.12.10 with pip (`build.ps1:16`), and PyInstaller bundles its dependencies (`build.ps1:83-95`). **`c2pa` lives here.** The embedded VapourSynth Python (`ai_deps.py:31`) has no pip, no ensurepip, no numpy — `_patch_pth:270-296` only appends `lib\site-packages` and `import site`. **`c2pa` is not reachable from the `.vpy` and must never be made so.** → `c2pa-absent-from-embedded-python`.
- **The frozen-only trap.** `c2pa-python` 0.37.2 is `MIT OR Apache-2.0`, `>=3.10`, `py3-none-win_amd64.whl` — a pure-Python wrapper over a bundled Rust `.pyd`. **PyInstaller will not auto-discover the Rust binary.** It needs an explicit `--collect-binaries c2pa` in `build.ps1:83-95`, and its absence is a runtime `ImportError` **in the frozen build only** — the classic "works in dev, dead when frozen" trap this project already has one instance of (`CLAUDE.md:114`). → `c2pa-collect-binaries-present` (source check on build.ps1) **plus** a rung-2 built-artefact check, because a source grep alone would not have caught it.

**Sidecar schema v1** (new file `core/provenance.py`), per ARCHITECTURE §D:

```
schema: 1, app_version, created_utc
source:    { filename, sha256, width, height, exif_rotation_applied }
                                     # filename ONLY — never the full path.
                                     # There is NO path-valued field anywhere in this schema.
stages:    [ { index, name, model_file,        # BASENAME ONLY - never the path handed
                                               # to vs-mlrt, which is %APPDATA%-rooted
                                               # and carries the username, once per stage
               model_sha256, model_licence, model_source_url,
               backend, precision, tile, overlap, params{...}, in_dims, out_dims } ]
delivery:  { format, bit_depth, dims, target_mode, target_px, resize_kernel }
                                               # outDir NEVER appears here
engine:    { vspipe_version, ffmpeg_version, ort_version, vsmlrt_version }
                                               # EXTRACTED VERSION NUMBERS ONLY —
                                               # `vspipe --version` and `ffmpeg -version`
                                               # emit banners containing build paths and
                                               # --prefix= configure lines
synthesis: { luma_source, chroma_source, generative_stages[], notes[] }
artefact_role: "restoration_master" | "mono_deliverable" | "colour_derivative"
signing_cert_sha256                            # per-install cert, see below
```

**The constraints are IN the schema, not appended as a caution** (PR-2). `sidecar-no-absolute-paths` would catch a drive letter at runtime; it would **not** catch an ffmpeg banner's `--prefix=/build/...` configure line, which is POSIX-shaped and matches no drive-letter or `\Users\` regex — hence `--assert-version-extracted`. **This amends `ARCHITECTURE.md` §D's schema block (`:270-286`)**, which reproduces the same fields unconstrained.

`synthesis` is deliberately **structured, not a scalar**. A single "synthetic pixel fraction" for a colourised photo is either 0% (no luma invented) or 100% (all chroma invented) depending on how you squint — both misleading. Two honest fields deliver reconstructability where one dishonest number does not. UX-SPEC §3.8 fixes the display definition (`overall = 1 − source_pixels/output_pixels`, per artefact) and requires it be written into the sidecar **alongside** the number so a future reader can recompute it.

**Privacy constraints, hard** (ARCHITECTURE §G, NZ Privacy Act 2020 s 27 domestic exception + the four things it does *not* buy):
- **Never** put the source path, machine name, username or `outDir` in the C2PA manifest — filename and SHA-256 only. Manifests are embedded in the delivered file and travel with it. → `sidecar-no-absolute-paths` (regex for drive letters, `\Users\`, UNC prefixes across sidecar **and** manifest).
- `enhancer.log` records full file paths (`render_image:1979,:2032`; `_work_batch:550,:574`) and `CLAUDE.md:44` actively instructs the user to send it on failure. Paths *are* personal information — names of people and events live in filenames. Add a path-redaction toggle, or at minimum a warning at the point of asking for the log. **In scope for M7 as a one-line warning; the toggle is deferred and stated as such.**
- **EXIF/GPS is dropped today by accident, and this milestone records why so it is not "fixed".** Output pixels leave `vspipe` as a bare `y4m` on a pipe and are encoded by ffmpeg from `pipe:0` (`:1974-1976`), so ffmpeg receives **no input container metadata at all** — all EXIF including GPS, camera serial and original timestamps is dropped from every output. That is a genuine privacy win and it is entirely accidental. *"Preserve the original EXIF in the restored file"* is an obviously reasonable archival request, and the first person to implement it will silently start attaching the GPS coordinates of the family home to every shared artefact. **The absence is therefore asserted**, so the day someone adds `-map_metadata` the gate says no. → `prov-no-exif-passthrough`.

**PR-1 — the sidecar stores NO path, and this milestone amends three lines of `UX-SPEC.md`.** `UX-SPEC.md` §1 Flow E (`:158`), §4.6 R-6 (`:487`) and §7.6's R-6 row (`:892`) currently require the sidecar to name the source path, which `ARCHITECTURE.md:274-275` forbids — and §3.3 of this plan implemented the UX side, so the plan contained **both halves of the contradiction 145 lines apart**, and the half that became an executable check was the wrong one. Resolved decisively in favour of privacy. Flow E's clause becomes *"because the sidecar holds the original's SHA-256"*, and R-6's parenthetical becomes *"(only rendered when a file matching the recorded SHA-256 is found in the sidecar's directory or the recent list)"*. Both struck clauses named the stored path as the mechanism; neither may survive in `UX-SPEC.md` or `ui/`. **Shipping M7 without editing `UX-SPEC.md` leaves the contradiction live and is a milestone failure, not a documentation debt.** The `path_hint` compromise (a local-only path field in the sidecar) was considered and **rejected**: it re-opens the leak on the artefact most likely to be shared, and the SHA-256 lookup is strictly better UX anyway — it survives the user moving the archive, which a stored absolute path does not. → `sidecar-resolves-original-by-hash`, `uxspec-flow-e-amended`.

**PR-4 — the signing key is a deliverable of this milestone, not an assumption.** Generate a self-signed certificate and key **per install, on first provenance write**, into `%APPDATA%\CometEnhancer\c2pa\`, with an ACL restricted to the current user, and a **10-year validity** — a family archive outliving its own signing certificate is a worse failure than a long-lived one. The key is **never** written into the source tree; `*.key`, `*.pem`, `*.p12` and `*.pfx` go into `.gitignore` **and** into the gitleaks path. `signing_cert_sha256` is in the schema block above so artefacts signed on two different machines can be reconciled later — that is the one real cost of per-install keys and it is cheap to pay now. **This milestone amends `ARCHITECTURE.md` §D** to add that field and to state the certificate's *custody* — `ARCHITECTURE.md:294` discusses its *trust* and never its location, generation, ACL or lifetime. A shipped installer key would mean anyone with the installer can mint manifests that verify identically to Nic's, while the UI claims provenance. A PEM in a repo Nic intends to keep open-source-able is the single most-detected secret class in existence. → `prov-key-not-in-tree`, `prov-key-per-install`.

**LI-2 — the GPL process boundary runs the other way too, and this is the milestone where it will be broken.** vs-mlrt is GPL-3.0; the only thing keeping it out of a proprietary app is that it is loaded by `vspipe.exe`, a separate process, fed a `.vpy` and a pipe — the FSF's own "pipes, sockets and command-line arguments" test. Two things break it and both are one refactor away: ever importing `vsmlrt` or `vapoursynth` into the **host** Python, and shipping vs-mlrt binaries in the installer rather than fetching them at runtime. **This milestone creates the first temptation**, because the host Python is where `c2pa` lives and this schema wants `stages[].model_sha256`. **It is forbidden. Model hashes come from the `PINS` table written at M0-C** — which is the reason M0 owns SC-1. → `lic-gpl-process-boundary`.

**IPTC — two different terms, not one.** The mono restoration (SCUNet/SwinIR/DPIR/upscale, no invented semantics) is `algorithmicallyEnhanced`. The colour derivative (camera luma + generated chroma) is `compositeWithTrainedAlgorithmicMedia`. Applying the composite term to a plain denoise over-claims and devalues the label. **Verify both against the current IPTC NewsCodes `digitalsourcetype` vocabulary before shipping** — the vocabulary has changed before. → `iptc-two-distinct-terms`. Note UX-SPEC §7.9's shipped string says `trainedAlgorithmicMedia`; the check asserts the *code* uses the two terms above and that the UI string matches the code, so the discrepancy is caught rather than shipped.

**Do not add exiftool.** The app has ffmpeg only, and ffmpeg cannot reliably write XMP to PNG/TIFF. The C2PA manifest carries the term natively; the sidecar carries the human-readable copy. Both audiences, zero new binaries.

**Self-signed certificate, and the UI must say so in those words.** The manifest is *valid* and cryptographically binds the claim to the pixels — genuinely tamper-evident. It is *untrusted*: Verify shows "signature is not from a known certificate list". For a family archive that is the right trade, but a user who believes they have a trusted provenance chain and does not is **worse off than one with no manifest at all**.

**Order of operations.** Schema + `core/provenance.py` with a pure-Python round-trip test (runs anywhere, no GPU) → per-install key generation and `.gitignore`/gitleaks wiring → write path inside `render_image` → `--collect-binaries` + rung-2 frozen check → C2PA sign-to-tmp → IPTC terms → **dump the emitted manifest store to JSON and audit the bytes**, because `c2pa`'s `Builder` derives ingredient metadata from the source file — including a `title` (the filename) and optionally a thumbnail — **unless explicitly configured**. The PR-1 and PR-2 constraints must be applied to the **builder call**, not only to the JSON writer, or the sidecar will be clean and the embedded manifest will not → `prov-manifest-bytes-audited` → batch counts.

**Acceptance criteria.** `sidecar-written-after-output-ok` · `sidecar-path-is-appended` · `sidecar-no-absolute-paths` · `sidecar-resolves-original-by-hash` · `uxspec-flow-e-amended` · `sidecar-schema-1-valid` · `sidecar-unknown-fields-preserved` · `prov-key-not-in-tree` · `prov-key-per-install` · `prov-no-exif-passthrough` · `prov-manifest-bytes-audited` · `lic-gpl-process-boundary` · `c2pa-absent-from-embedded-python` · `c2pa-collect-binaries-present` · `c2pa-failure-keeps-image` · `iptc-two-distinct-terms`

**Failure branch.** If C2PA cannot embed into TIFF (UX-SPEC open question #7), the "sidecar written, manifest not embedded" **partial** state (UX-SPEC §4.4) becomes the *normal* state for archival output. The copy in UX-SPEC §7.9 must then say so rather than reading as a fault, and `iptc-two-distinct-terms` narrows to the formats that can carry it. This is a copy change, not a milestone failure.

**Rollback.** `imgProvenance=false`. Sidecars are inert JSON beside the outputs; deleting them loses no app state. Sign-to-tmp means a failed sign leaves the unsigned original untouched.

---

### M8 — Images-mode controls

**Goal.** UX-SPEC §3.2 `PipelineRibbon`, §3.3 `DamageRepairSelect`, §3.4 `ColourisePanel`, §3.7 `RefusalCard`, §3.9 `GateLockLine`, plus the §7 copy deck for all of them.

**Files.** `ui/index.html:395-480` (the Images right pane), `ui/app.css` (new component rules, all from the §6 tokens — **no new literals**), `ui/app.js:67-80` (els), `:178-200` (`collectImgOpts`), `:340-400` (desc wiring), `:780-830` (settings persistence).

**The two things that are checks rather than taste.**

1. **Refusal offers must be real.** UX-SPEC §4.6: *a refusal may only offer an action the user can actually perform in this build, and every offered action must be reachable from the refusal itself by a button.* Explanations may name external tools (Krita AI Diffusion, IOPaint) in prose; **offers may not**. → `ui-refusal-offers-resolve-to-controls` parses the refusal catalogue's `control_id` values and asserts each exists in `index.html`.

   **Citation corrected.** The original justification read: *"the shipped megapixel guard told the user to 'raise the megapixel limit' for months when no such control existed (`enhance_core.py:1817-1820` still carries that prose)."* **`:1817-1820` is the VRAM measurement comment, not the guard's user-facing text**, and the guard's actual string at `:1814-1815` reads *"Raise 'Size limit' under Output to allow it"* — naming a control that **does** exist (`#opt-img-maxmp`; `app.js:72`, `imgMaxMp()` at `:286`), added 2026-07-18, with `app.js:183-185` recording the fix in a comment. **The defect this check is named for was fixed one release ago.** The check is still worth having as a permanent guard, and the justification is therefore restated correctly: *this happened once, over roughly four months, and the class must not recur* — not *this is live*. A future reader should not go looking for a bug that is not there.

2. **A new refusal: R-7 — network location.** UNC paths are refused at ingest by M6 (`ingest-rejects-hostile-paths`); the user-facing card belongs here. Headline `This file is on a network location.` · Body: opening it would make Windows authenticate to that host and copy the file over the network, which is not what "local, offline" means. · Offer: **`Copy the file here first`**, wired to a real control per §4.6. `ui-refusal-offers-resolve-to-controls`'s catalogue walk covers it like every other row.

3. **R5 is visible at the widget; it is ENFORCED at the engine, in M3.** Merging DPIR + SwinIR + SCUNet into one select is a good affordance — with one value you cannot pick two models to decide the same perceptual attribute — but a widget is not a contract boundary, and saved profiles, `import_profiles`' unvalidated `profs.update()`, a restored `settings.json` and any direct `render_image` call all go around it. The binding check is `r5-one-stage2-model-enforced-in-engine` at **M3**, five milestones earlier, because the engine gains the capability in M3. → `ui-damage-repair-single-select` asserts `#opt-img-dpir` is gone and exactly one stage-2 control exists; it is the UI half of the story and is no longer the only enforcement.

**Two envelope thresholds are not settled and must not be invented** (UX-SPEC open questions 4 and 5): the "effectively monochrome" statistic for R-1, and the degradation floor for R-3. R-1's is the architect's call and needs a number before the refusal ships. **R-3 ships as a warning, not a refusal, unless a defensible floor is measured** — UX-SPEC says it would rather R-3 be dropped than be a refusal with an invented threshold, and this plan agrees.

**Acceptance criteria.** `ui-refusal-offers-resolve-to-controls` · `ui-damage-repair-single-select` · `ui-colourise-panel-dl-structure` · `ui-aria-describedby-complete` · `ui-narrow-560-no-overflow` · `ui-tokens-match-uxspec`

`ui-narrow-560-no-overflow` is the responsive story: there is no phone, but the 1120×740 window at 200% zoom presents as 560 CSS px, which trips the existing `@media (max-width: 1020px)` single-column rule. That rule is **load-bearing for SC 1.4.4** and must keep working for every new component — the ribbon wraps, the compare head's two segs stack, the drawer becomes full-width.

**Failure branch.** If click-to-set-crop-centre (UX-SPEC §3.5) proves fiddly, the fallback is the current centre crop and nothing else depends on it. But the **keyboard equivalent is not optional** — without arrow keys + `Home` when `.compare-wrap` has focus, the enhancement is a 2.1.1 failure and must be dropped rather than shipped mouse-only.

**Rollback.** Revert. The engine keys keep their defaults and the v0.11.0 controls still drive them.

---

### M9 — Result surfaces: three-way compare, artefact list, provenance drawer

**Goal.** UX-SPEC §3.5 `ThreeWayCompare`, §3.6 `ArtefactList`, §3.8 `ProvenanceDrawer` + `SyntheticFractionMeter`.

**The engine is already shaped for this.** `Api.image_compare(before, after, mode, box_w, box_h)` (`app.py:308-366`) already takes two arbitrary paths; only the arguments change. Keep the two-image wipe and make its two ends assignable with a second segmented control — a three-up grid in a ~500px left pane gives 160px per image, which is a thumbnail, which is exactly the lie the 1:1 crop exists to prevent.

**Default is `Orig · Mono`, deliberately.** R5 makes the mono restoration primary; the default view must be the one that judges it. Landing on the colour view would quietly reverse the contract. → `ui-compare-default-orig-mono`.

**The Esc collision is a real defect if missed.** `app.js` binds `Escape` globally to `pywebview.api.cancel()` whenever a job is running. With the drawer open, Esc must close the drawer and must **not** cancel the job. The global handler needs an overlay check as its **first** condition. There is no browser chrome to rescue a keyboard trap here — no address bar, no tab strip, no back button — so every overlay owns its own Esc handling, focus trap and focus restoration. → `ui-drawer-esc-does-not-cancel-job`, tagged `behaviour`, driven in a stub DOM with a simulated running job.

**PR-5 — the drawer must say "self-signed" and "unknown signer", in those words, and this milestone amends `UX-SPEC.md` §7.9 (`:951`, `:955`).** `ARCHITECTURE.md:294` requires the UI to state the untrusted condition *in those words*; the shipped copy deck has **no string anywhere** about self-signing, trust or unknown signers — the words "self-signed", "unknown signer" and "certificate authority" occur **nowhere in UX-SPEC's 998 lines** — so the drawer as specified reads as **trusted** provenance, the exact state `ARCHITECTURE.md:294` forbids. M7 restated the requirement in prose but M7 writes no copy; **M9 builds the `ProvenanceDrawer`, so M9 owns it.** Two edits, verbatim:

- §7.9 **Written 2** → `C2PA manifest — embedded, signed by this machine. Not issued by a public certificate authority, so other tools will show "unknown signer". It still proves this file has not been altered since it was signed.`
- §7.9 **Dot title, complete** → `Full provenance record written · self-signed`

Without these, a recipient who drops a restored photo into `contentcredentials.org/verify` sees *"signature is not from a known certificate list"* and reasonably concludes the file was tampered with, or the app is broken. → `prov-untrusted-copy-present`.

**WV-1 — Flow E introduces the first attacker-authored structured input the UI parses, and it lands in a page that holds a shell-execute primitive.** Three fixes, all cheap.

- **(a) `Api.open_file` is `os.startfile` on an arbitrary JS-supplied string with no extension check.** It must reject anything whose extension is not in the app's own output set (`.png .jpg .jpeg .tif .tiff .webp .bmp .json`), reject `.lnk`, and reject UNC. If the intent is "reveal the output", use `explorer /select,` for both branches and **delete the `os.startfile` fallback**. → `webview-open-file-guarded`.
- **(b) A CSP meta in `ui/index.html`:** `default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'`. It costs nothing, changes nothing today, and turns any future injected `<script src>` or `fetch` into a no-op. → `webview-no-remote-content`.
- **(c) Sidecar JSON arriving with a dropped file is parsed defensively:** a byte-size cap **before** `json.loads`, schema validation **on read** (`sidecar-schema-1-valid` validates only what is *written*), and every string treated as hostile at the render site. Note `escapeHtml` (`ui/app.js:679,683,684`) is `textContent`→`innerHTML`, which escapes `&`, `<`, `>` but **not `"`** — it is correct only because every current use is in text position, and the first `style="` + `escapeHtml(x)` + `"` is an XSS. → `sidecar-read-is-defensive`.

**Also in M9** (grouped here because they are all `4.1.2` / live-region work on the result surfaces): `#status-bar` becomes `role="status" aria-live="polite"` for warn/success and `role="alert" aria-live="assertive"` for errors — it is currently silent to assistive technology. `#progress-detail` gets `aria-live="polite"` but the **percentage does not** (announcing every percent is a torrent); bind the live region to the phase and leave `#progress-pct` `aria-hidden`. `.seg-btn` gains `aria-pressed` (`.active` is currently a class only). `.batch-row` state, delivered by CSS `::after` content (`✓`/`✕`, `app.css:332-333`), gains a visually-hidden `<span>` with the word.

**Acceptance criteria.** `ui-compare-default-orig-mono` · `ui-drawer-esc-does-not-cancel-job` · `ui-mode-toggle-is-radiogroup` · `ui-status-bar-live-region` · `ui-never-colour-alone` · `prov-untrusted-copy-present` · `webview-open-file-guarded` · `webview-no-remote-content` · `sidecar-read-is-defensive`

**Failure branch.** If the synthetic-fraction definition proves indefensible on real numbers, print the two per-channel rows and **omit the "Overall" row** rather than shipping a number nobody can reproduce. UX-SPEC §3.8 calls its own definition a proposal; a missing row is honest, a wrong number is not.

**Rollback.** Revert. `image_compare`'s signature is unchanged, so the v0.11.0 two-way compare still works.

---

### M10 — In-app Check mode (C1–C5)

**Goal.** Promote M0's harness into the app so the gate can be re-run without a terminal, per UX-SPEC Flow A and screens C1–C5.

**Files.** `tools/gate/run_gate.py` → `core/gate.py` (same code, same schema); `app.py` new `Api.gate_scan/gate_prepare/gate_record/gate_verdict`; `ui/index.html:33-35` third mode pill; `ui/app.js` C1–C5 view states; `ui/app.css`.

**The one rule that makes M10 worth doing rather than decorative:** it must read and write **the same verdict schema file** M0 wrote, so a gate run from either surface satisfies the same check. → `check-mode-shares-verdict-schema` asserts one schema module governs both, and that a verdict written by the harness is accepted by the app and vice versa.

`check-mode-blind-payload` re-asserts `gate-blind-protocol` against the in-app path: no filename, model name, parameter or output path in the judging payload; alt text is deliberately non-identifying ("Left version" / "Right version") — naming them in alt would defeat the blinding for exactly the user most in need of it.

**Acceptance criteria.** `check-mode-shares-verdict-schema` · `check-mode-blind-payload` · `check-mode-reduced-denominator` · `gate-verdict-schema`

**Rollback.** Revert. The M0 harness remains the fallback way to run the gate, so removing Check mode never removes the ability to re-run it.

---

### M11 — Release

**Files.** `app.py:32` `APP_VERSION`, `installer.iss` (auto-synced by `update.ps1`), `build.ps1`, `CLAUDE.md` changelog, `LICENCES.md`, release note covering the three migrations in §3.

**The signing decision is made at M11, not deferred.** `installer.iss` has no `SignTool` directive and `build.ps1` has no signing step, so SmartScreen shows *"Windows protected your PC — Unknown publisher"* and the install flow **trains the user to click through the exact warning that exists to stop them running unsigned code** — after which the app downloads ~2 GB and executes it. `PrivilegesRequired=lowest` + `DefaultDirName={autopf}` also resolves to a **user-writable install directory**, so replacing `CometEnhancer.exe` needs no elevation and triggers no UAC prompt. There is currently **no point in the chain at which "is this the real Comet Enhancer, unmodified?" can be answered.** Either adopt **Azure Trusted Signing** (~USD 10/month, no HSM, driven from `signtool` in `build.ps1`) if public release is intended, or **publish a SHA-256 of the installer alongside it**. *Unsigned and unhashed* is the only unacceptable state, and "decide later" resolves to it. → `release-installer-attested`.

**One `rung:installed` end-to-end check, because the charter asked for one.** `CHARTER.md:15` requires the photo to be colourised *"end-to-end **in the installed app**"*, and the plan's testing strategy is deliberately rung-1 `dev-frozen`, which exists precisely to **avoid** the installed app. Tag counts before this amendment: `rung:data` 31, `rung:dev-frozen` 18, `rung:built` 2, **`rung:installed` 1** — and that one was a disk-size measurement. The harness is the right engineering decision and this does not argue against it; it costs ~30 minutes to run the installed exe against one real photo and assert the artefacts and sidecars appear, and it closes the loop the charter asked for. → `installed-end-to-end-artefacts`.

**Acceptance criteria.** `version-sync` · `footprint-delta-under-limit` · `installed-end-to-end-artefacts` · `release-installer-attested` · `build-frozen-selftest` · `build-exits-zero-with-stderr-redirected` · `full-suite-green`

`footprint-delta-under-limit` is CHARTER guardrail metric 2. **The unit is now stated, because the arithmetic flips on it.** Exact byte counts: `ddcolor.onnx` **980,103,562 B** + `real_esrgan_x4.onnx` **69,539,503 B** = **1,049,643,065 B**; add SCUNet (~70 MB) + SwinIR-M (~46 MB) if B2 is red → **~1,165,600,000 B**. That is **1.166 decimal GB (10⁹) — a BREACH — and 1.086 binary GiB (2³⁰) — a PASS.** Neither the charter nor the check said which, and PowerShell's native `1GB` literal is 2³⁰, so a natural implementation would have measured GiB and the plan's own predicted breach would have silently evaporated. **A guardrail whose verdict turns on an unstated unit convention is not a guardrail.** The limit is therefore fixed as **1.1 GiB = 1,181,116,006 bytes exactly**, the check takes `-MaxDeltaBytes 1181116006`, and `CHARTER.md:43` is amended to say so.

Two further honest notes. (i) The number **has no derivation** — what it protects against is stated one clause later (*"A PyTorch sidecar is ~6.3 GB installed"*), the machine has ~522 GB free, and 1.1 sits 5 % above the known cost of the models already chosen. A budget set just above the price of the thing you already decided to buy ratifies the decision rather than constraining it. The constraint that actually matters, and is cleanly grep-able, is: *no second runtime — no `torch`, no second Python interpreter under `bin/`, no new native runtime DLL; model weights are ONNX only and itemised in `LICENCES.md`.* That is what should replace the byte budget in a future charter revision; it cannot be renegotiated by rounding and it does not flip on a unit convention. (ii) If B2 is red **and** B7 found no tiny variant, the escapes remain: ship the fp16 Real-ESRGAN (36 MB, −34 MB), make DDColor an opt-in fetch not counted in the base install, or take the breach to Nic as an explicit decision. **B7 is the escape that removes the problem rather than negotiating it** — at ~220 MB the total delta is ~0.30 GB and the whole negotiation disappears. Do not silently exceed the limit.

`build-exits-zero-with-stderr-redirected` is the stderr trap as a permanent check — see §4.

**Rollback.** Do not ship. The v0.11.0 installer exe is retained and `update.ps1 -Install` against it is the documented downgrade path.

---

## §3 Data-migration strategy, with per-migration rollback

Four persistent artefacts change or appear. **Every milestone in this increment is additive behind an off-by-default flag.** No data is transformed, no file is rewritten in place, and the preservation master is never written to (CHARTER §0, R5).

### 3.1 `settings.json` — additive keys, no migration, no version bump

`app.py:30` `SETTINGS_PATH`, `load_settings:151-156`, `save_settings:159-165`. It is a **schemaless dict read entirely through `.get()` with defaults**; `load_settings` returns `{}` on any parse failure; `env_info` reads `s.get("ui", {})` and `s.get("profiles", {})` (`:616-617`); `render_image` supplies every default itself (`:1869-1891`, all `opts.get(...) or <default>`).

**New keys, all defaulting off/native:** `imgRestore`, `imgColourise`, `imgColourSize`, `imgColourBlend`, `imgProvenance`, `imgKeepMaster`.

**Consequence: an existing `settings.json` produces byte-identical v0.11.0 behaviour.** That is a checkable claim, not a promise → `settings-v011-vpy-byte-identical` (M3) renders the emitted `.vpy` from a captured v0.11.0 settings blob under the v0.12.0 engine and diffs it against a golden.

**The one real hazard.** `save_ui_settings` (`app.py:662-666`) does `s["ui"] = ui` — a **whole-object replace** from JavaScript. Any key the UI does not know is silently dropped on the next save. Two implications: (i) a v0.12 → v0.11 downgrade **erases** the new keys, which is harmless because engine defaults apply; (ii) **no engine default may ever live in `settings.json`.** That is already true today; keep it true and write it down.

**Rollback.** None required — there is no migration to reverse. Reinstall the v0.11.0 exe; the unknown keys are dropped on the first save and the engine defaults apply. **Nothing is lost that the user set in v0.11.0.**

**Rollback check:** `migration-settings-downgrade-safe` — take a v0.12 `settings.json`, run it through a simulated v0.11.0 `load_settings` + `save_ui_settings` round trip, assert every v0.11.0-known key survives byte-identical.

### 3.2 `comet-profiles.json` — `"schema": 2`, warn-don't-fail

`_profiles_to_file:168-171`, `_profiles_from_file:173-179`, `export_profiles:688-701`, `import_profiles:703-721`. The reader already tolerates both `{"cometEnhancerProfiles": {...}}` and a bare map, and import is `profs.update(inc)` — **no schema version, no validation of the opts payload.**

| Direction | Behaviour today | With schema 2 |
|---|---|---|
| v0.11 profile → v0.12 | Lacks the new keys → engine defaults → correct | Unchanged. `schema` absent is treated as 1. |
| v0.12 profile → v0.11 | Carries unknown keys → `render_image` reads only named keys → correct **but silently degraded**. A profile named "Restore + colourise" applied on v0.11 does nothing and says nothing. **This is the actual compat bug and it is user-facing.** | Old builds ignore the extra `schema` key (the reader already does). New builds warn: *"this profile was saved by a newer version; some settings were ignored."* |
| Unknown schema (3+) → v0.12 | n/a | **Warn, never fail.** Import proceeds; the warning names the file and the schema number. |

**Existing saved profiles are untouched.** No migration step, no rollback step, no data loss, in either direction. **State this plainly in the release note** — it is the kind of thing users worry about and nobody tells them.

**Rollback.** Delete the `"schema"` key from the export (a no-op for every reader, old and new). No data transform to reverse.

**Rollback check:** `migration-profiles-schema-tolerant` — three fixtures (no `schema`, `schema:2`, `schema:3`) through `_profiles_from_file`; all three exit 0; only the third emits the warning string; all three yield the same profile map.

### 3.3 Sidecar JSON — the genuinely new persistent artefact, `"schema": 1`

Sidecars live **beside the output image**, not in `%APPDATA%` — deliberately, so they survive the user moving or copying the photo. Naming is `<outfile>.c2pa.json` (appended, never extension-replaced; see M7).

**Forward-compatibility rule, documented in the schema itself:** any future reader **must preserve unknown fields on rewrite**. → `sidecar-unknown-fields-preserved` writes a sidecar with an injected `_future_field`, reads it, rewrites it, and asserts the field survives. Without this rule a v0.13 sidecar opened by v0.12 loses data silently.

**Rollback.** Set `imgProvenance=false` and/or delete the `*.c2pa.json` files. They are inert — nothing in the app *requires* one. The single reader is UX-SPEC Flow E's "this file is already a restoration" refusal (R-6), which **must degrade to "no record found → proceed"** rather than erroring. → covered by `ui-refusal-offers-resolve-to-controls`'s catalogue walk, which asserts R-6 renders its `Load the original this came from` offer **only when a file whose SHA-256 equals `source.sha256` is found by searching (a) the sidecar's own directory and (b) the `recent` list in `settings.json`**. **The sidecar stores no path**; resolution is by content hash. If no match is found the refusal says so rather than offering a button that will fail — which `UX-SPEC.md:158` already required. This is the resolution of `SECURITY-AUDIT.md` PR-1: the previous wording, which gated the offer on the record naming an on-disk path, was **unsatisfiable without storing that path**, directly contradicted M7's own schema comment, and made `ui-refusal-offers-resolve-to-controls` and `sidecar-no-absolute-paths` **mutually unsatisfiable** — whichever was implemented second would have been weakened to make the suite green, and the one with a working button attached would have won. See §2 M7 and `sidecar-resolves-original-by-hash`.

The embedded C2PA manifest is the one thing that is *not* trivially reversible — it is inside the delivered file. Mitigation: the **preservation master is never written to**, and the master TIFF (M6) is unsigned. Removing a manifest means re-deriving from the master, which takes GPU time but loses nothing.

### 3.4 Verdict file — `photolab-validation-<ISO8601>.json`, schema 1, M0

New in M0, chronologically the first migration. Location: the app data directory (`core.DATA_DIR`, `enhance_core.py:45` — `%APPDATA%\CometEnhancer` when frozen). **Not** the source folder: the check should not scatter files through the archive.

Append-only, newest wins. Multiple runs coexist so a re-tune sequence (§2 M0 failure branch) is auditable rather than overwritten.

**Rollback.** Delete the file(s) → the gate re-locks and `gate-verdict-present` goes red, which correctly blocks M3+. That is the intended behaviour of a rollback, not a side effect.

### 3.5 Untouched

`gpu_cache.json` (`enhance_core.py:47`), `enhancer.log`, the AI pack under `%APPDATA%\CometEnhancer\bin\vs`, and every previously written `[enhanced]` output. No milestone reads, rewrites or migrates any of them. Stated so a future reader does not go looking.

---

## §4 Testing approach

### 4.1 The two traps this project has already paid for

**Trap 1 — `build.ps1` throws a false "build failed" whenever stderr is redirected.**

PyInstaller logs its INFO banner to **stderr**. With `$ErrorActionPreference = "Stop"` (`build.ps1:8`), PowerShell 5.1 turns native stderr into a **terminating `NativeCommandError`** the moment stderr is redirected — so `.\build.ps1 2>&1 | …`, a log file, CI, or **any agent capturing output** made this throw "build failed" while PyInstaller had exited 0. It only ever worked when stderr went straight to a console. Fixed 2026-07-16 by routing through `cmd /c` and trusting `$LASTEXITCODE` (`build.ps1:16`, `:97-98`, `:141-142`).

**Beware the pattern elsewhere.** Three consequences for this plan:

1. **Every check whose `cmd` is PowerShell invoking a native tool** (`vspipe`, `ffmpeg`, `py`, `ISCC`) must route through `cmd /c` and read `$LASTEXITCODE`. Never `$?`, never rely on `$ErrorActionPreference` to be correct about a native exit code.
2. **`update.ps1` was not staged this session and I have not read it.** The charter names it as the build driver (`CHARTER.md:27`). It must be audited for the same trap before it drives any gated build, because a gate that reports failure on a successful build is worse than no gate — it trains you to ignore it. **This is the one file in the blast radius I am guessing about.**
3. `build-exits-zero-with-stderr-redirected` is a permanent check: run `build.ps1` with stderr redirected to a file and assert exit 0. It is the regression test for a bug that has already been fixed once.

**Trap 2 — the AI path only works FROZEN.**

`_data_dir()` (`enhance_core.py:27-45`) returns the **project folder** in dev, so `ai_deps.AI_DIR` (`:26`) = `<project>\bin\vs`, which is **empty**, and `vspipe_path()` (`:49-62`) returns `None` → *"AI pack not installed"*. The real ~2.07 GB pack lives at `%APPDATA%\CometEnhancer\bin\vs` and is only reachable when `sys.frozen` is True. `CLAUDE.md:114` records this and adds: *"This build-install friction is a plausible reason the validation gate went unrun for 32 days."*

**That sentence is the design brief for the harness.** If exercising the neural path requires a build+install, it will not get exercised.

### 4.2 The frozen-vs-dev harness

`tools/harness/frozen.py`, written in M0:

```python
# MUST run before enhance_core or ai_deps is imported anywhere.
import sys, os
sys.frozen = True                       # core.DATA_DIR is computed AT IMPORT TIME
sys.path.insert(0, os.path.join(REPO, "core"))
import enhance_core as core             # DATA_DIR now == %APPDATA%\CometEnhancer
import ai_deps                          # AI_DIR derives from core.DATA_DIR at import
```

**The whole trick is ordering**, and it is why this is a module rather than a snippet copy-pasted per check. `core.DATA_DIR` is assigned at module scope (`enhance_core.py:45`) and `ai_deps.AI_DIR` at `ai_deps.py:26`; setting `sys.frozen` after either import is too late and fails *silently* by pointing at the empty project folder.

**Three rungs. Every check declares its rung in `tags`.**

| Rung | Tag | What it is | What it costs | What it can prove |
|---|---|---|---|---|
| **1** | `rung:dev-frozen` | Host CPython + the shim above. Reaches the real installed AI pack with **no build**. | ~2 s startup | Everything engine-side: `.vpy` emission, vspipe/ffmpeg execution, model presence, PlaneStats, RAM working set, guard arithmetic, the whole colour chain. **This is the rung that removes the friction the charter blames for the gate going unrun**, and it is why M0 pays for it up front. |
| **2** | `rung:built` | `.\build.ps1` then run the onedir exe with a `--selftest` flag. | ~60–90 s | PyInstaller-specific failures only. There is exactly one known instance and it is in this increment: the `c2pa` Rust `.pyd` needing `--collect-binaries` (M7). A source grep would not catch it; rung 1 would not catch it. |
| **3** | `rung:installed` | Full `build.ps1 -Installer` + silent install. | ~3–5 min | Installer/registry/uninstaller behaviour and the real footprint delta. **Release milestone only.** |

**The hazard the harness itself introduces, stated because a careless implementation will hit it.** With `sys.frozen = True`, `core.DATA_DIR` points at the **real** `%APPDATA%\CometEnhancer`, so `app.SETTINGS_PATH` (`app.py:30`, module-level) points at **Nic's real `settings.json`**. Any check that writes settings or profiles under rung 1 will clobber it.

Resolution — **two disjoint harness modes, and no check may use both**:

- **`engine` mode** — needs the real `%APPDATA%` to find the AI pack. **Read-only with respect to app state.** Writes only into `make_temp()` dirs (`enhance_core.py:193-206`) and an explicit `outDir` under `%TEMP%`.
- **`data` mode** — `APPDATA` pointed at a throwaway tree, no AI pack, no GPU. Covers `load_settings`/`save_settings`/`_profiles_from_file`/`_profiles_to_file`/`provenance.py` round trips. Runs on **any** platform, which is why the entire §3 migration suite is host-agnostic.

### 4.3 What runs where

| Runs anywhere (this container, CI, Nic's host) | Windows host only (`tags: ["host:windows"]`) |
|---|---|
| All grep/AST gates (`licence_gate.py`, `js-no-img-mp-guard-identifier`, `colour-*-no-format-braces`) | Anything invoking `vspipe`, `vsmlrt`, `Backend.ORT_DML` |
| CSS contrast maths (pure arithmetic over the §6 token block) | All five M0-B probes |
| `py_compile` on every `.py`; `node --check` on `app.js` | All render/PlaneStats checks |
| Node stub-DOM behaviour checks (`batch-list-renders-no-throw`, `ui-drawer-esc-does-not-cancel-job`) | PyInstaller / Inno / footprint |
| The whole §3 migration suite (`data` mode) | `build-exits-zero-with-stderr-redirected` |
| Sidecar/provenance JSON round trips | The M0-A gate itself (needs Nic) |
| `lab-groundtruth-selftest` (host CPython + numpy/opencv) | |

**Portability convention.** Checks use `python3 tools/checks/<name>.py` rather than `grep`/`sed`, because **Windows has no `grep`** and a gate that only runs in the analysis container is a gate that does not run on the machine that ships. On Nic's host the runner substitutes `py -3` for `python3`; that substitution is a single line in the runner, not per-check. Where a check genuinely needs PowerShell, it is `powershell -NoProfile -ExecutionPolicy Bypass -File tools/checks/<name>.ps1` and the script inside uses `cmd /c` + `$LASTEXITCODE` per Trap 1.

### 4.4 Two more traps, added by this increment

**Trap 3 — the `.format()` brace hazard.** `VPY_IMAGE_TEMPLATE` is rendered with `str.format` (`render_image:1956-1958`). Every literal `{` or `}` in a new stage block raises or silently corrupts. Covered by `degrade-vpy-no-format-braces` and `colour-stage-no-format-braces`, which grep the *emitted* stage strings, not the source.

**Trap 4 — no-reference IQA is not a gate.** CHARTER "Metrics discipline": TOPIQ/MUSIQ/CLIP-IQA **cannot detect hallucination — they reward it**, because every NR metric is trained on human opinions of photographs and pays for sharpness and texture density. **No check in this plan uses an NR-IQA score as an accept/reject criterion.** The re-degradation DISTS guard (CHARTER guardrail metric 1 — downsample the output back to source dimensions and compare against the original scan, where the original *is* ground truth) is the only automated quality gate, and it is a **refusal**, not an optimisation target.

### 4.5 What is deliberately not tested automatically

Subjective quality. That is M0-A, and it is a human with a keyboard. Any attempt to replace it with a metric is the failure CHARTER F1 and F3 jointly describe.

---

## §5 Proposed `checks.json`

`artefact_root` is the comet-enhancer repo root (`<repo>` on Nic's host). The authored master lives at `/root/app-dev/comet-enhancer-photolab/checks.json` and is copied into the repo root so `artefact_root` defaults to the checks file's own directory.

`python3` is substituted with `py -3` by the runner on the Windows host — one line in the runner, not per check. Checks tagged `host:windows` cannot run in the analysis container at all; they are `on_missing_tool: "skip"` **only** where the missing tool is genuinely absent (never counted green, and `verify.py` exits 2 on any SKIPPED, which is the correct outcome — a plan whose neural checks were never executed has not been verified).

```json
{
  "version": 1,
  "checks": [
    {
      "id": "gate-verdict-schema",
      "claim": "One shared verdict schema governs both the M0 harness and M10's in-app Check mode, and it validates the required fields (seed, per-pair left_is, display.kernel, ms_to_decide, reduced, cohort, surface, run_kind).",
      "cmd": "python3 tools/checks/verdict_schema.py --validate-schema",
      "expect_exit": 0,
      "tags": ["milestone:M0", "behaviour", "rung:data"]
    },
    {
      "id": "gate-verdict-present",
      "claim": "A well-formed validation verdict exists in the app data dir and is newer than the installed CometEnhancer.exe. PASS OR FAIL BOTH SATISFY THIS CHECK - it asserts the gate was RUN, not that it succeeded. M1 and M2 depend on this one only.",
      "cmd": "python3 tools/checks/verdict_present.py",
      "expect_exit": 0,
      "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "gate-verdict-passed",
      "claim": "The newest upscale-surface verdict records at least 7 of 10 forced choices preferring the restored image (or the scaled threshold at n>=8 for a reduced denominator), on a cohort other than 'digital original'. M3 and every milestone after it depend on this.",
      "cmd": "python3 tools/checks/verdict_passed.py --surface upscale --min-n 8 --reject-cohort digital-original",
      "expect_exit": 0,
      "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "gate-verdict-cohort-recorded",
      "claim": "Every verdict records a cohort drawn from the closed set {scanned-mono-print, scanned-colour-print, digital-original, web-sourced} and a run_kind of 're-sample' or 're-tune', and the run folder manifest records the sampling frame the draw came from. RT-3 J4: a perfectly blinded measurement of the wrong population is still the wrong answer, and re-sampling after a failure is statistically correct rather than gaming.",
      "cmd": "python3 tools/checks/verdict_cohort.py --require-frame --require-run-kind",
      "expect_exit": 0,
      "tags": ["milestone:M0", "behaviour", "gating", "rung:data"]
    },
    {
      "id": "gate-blind-protocol",
      "claim": "The judging payload contains no filename, model name, parameter string or output path, and the verdict records seed, per-pair left/right assignment, display kernel and ms_to_decide - so the blinding is structural and a re-run is auditable.",
      "cmd": "python3 tools/checks/gate_blind.py",
      "expect_exit": 0,
      "tags": ["milestone:M0", "behaviour", "rung:data"]
    },
    {
      "id": "milestone-dependency-graph-enforced",
      "claim": "No milestone is recorded done in .state.json while any predecessor named in BUILD-PLAN section 1's depends-on column is not done, and every depends-on token resolves to a real milestone id. checks.json has no depends_on field, so the dependency graph is enforced by this check or it is not enforced at all - which is exactly the class of 'strongly-worded sentence in a markdown file' that has been ignored four times.",
      "cmd": "python3 tools/checks/milestone_graph.py --plan analysis/03-plan/BUILD-PLAN.md --state .state.json",
      "expect_exit": 0,
      "tags": ["milestone:M0", "gating", "behaviour", "rung:data"]
    },
    {
      "id": "probe-ddcolor-flexible-inference",
      "claim": "GO/NO-GO FOR THE WHOLE COLOUR FEATURE. A 512x512 vsmlrt.flexible_inference session on ddcolor.onnx creates and pulls one frame under ORT_DML fp32 with no tilesize, and vs-mlrt does not raise the output-divisibility error from vs_onnxruntime.cpp:366.",
      "cmd": "python3 tools/probes/ddcolor_session.py --size 512",
      "expect_exit": 0,
      "expect_stdout_absent": "must be divisible",
      "timeout_s": 900,
      "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen", "gating"]
    },
    {
      "id": "probe-bestsource-opens-16bit-tiff",
      "claim": "GO/NO-GO FOR OPTION 3. core.bs.VideoSource opens a 16-bit rgb48le TIFF written by the app's own ffmpeg args, reports color_family RGB so the template's RGB branch is taken, and PlaneStats on the decoded frame are finite and non-flat. CLAUDE.md v0.10.0 records only PNG->RGB24 and JPEG->YUV420P8, and there is no imwri.",
      "cmd": "python3 tools/probes/bestsource_tiff.py --write-16bit --expect-family RGB",
      "expect_exit": 0,
      "timeout_s": 900,
      "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen", "gating"]
    },
    {
      "id": "probe-ddcolor-variants",
      "claim": "The DDColor ONNX variant survey exists: for every published or re-hosted DDColor artefact found - including ddcolor_paper_tiny (~220 MB) - the manifest records byte size, licence, host and commit pin, and names which variant ships. RT-3 J2: the 980 MB selection was made from one re-host during a session in which upstream research was blocked, and no variant search was performed.",
      "cmd": "python3 tools/probes/ddcolor_variants.py --manifest tools/probes/out/ddcolor_variants.json --require-entry ddcolor_paper_tiny",
      "expect_exit": 0,
      "timeout_s": 900,
      "tags": ["milestone:M0", "supply-chain", "licence", "behaviour", "rung:data"]
    },
    {
      "id": "probe-colourise-upscale-coresident-vram",
      "claim": "A single .vpy holding both a 512x512 DDColor fp32 session and the 4x upscaler at tile 256 pulls one frame on an IDLE RTX 4080 with peak VRAM under 10 GB. Option 3's Pass B' puts both sessions in one vspipe process and VapourSynth holds every filter instance for the script's lifetime; ARCHITECTURE:140 lists this unknown and M0-B does not probe it.",
      "cmd": "python3 tools/probes/coresident_vram.py --idle-gpu-required --max-gb 10",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen", "gating"]
    },
    {
      "id": "probe-vsmlrt-models-present",
      "claim": "The installed models pack actually contains models/scunet and models/swinir - which ai_deps.ai_ready() and _step_done() cannot distinguish from a complete pack.",
      "cmd": "python3 tools/probes/models_present.py --require scunet swinir",
      "expect_exit": 0,
      "tags": ["milestone:M0", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "probe-ddcolor-ab-range",
      "claim": "DDColor's ab output is in raw CIE units (PlaneStats min/max in the tens), not normalised to 0..1 or +/-0.5 - which decides two constants in the Lab Expr chain and whose failure mode is silent desaturation.",
      "cmd": "python3 tools/probes/ddcolor_ab_range.py --assert raw-cie",
      "expect_exit": 0,
      "timeout_s": 900,
      "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "probe-image-ram-constants",
      "claim": "The RAM multiplier F, the transient ONNX-load constant C_transient and the resident constant C_resident for a colourise-on render are MEASURED from a real vspipe peak working set on a ~12 MP photo, not estimated from counting buffers.",
      "cmd": "python3 tools/probes/ram_working_set.py --emit tools/probes/out/ram_constants.json",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M0", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "ram-probe-sanity-vs-machine-total",
      "claim": "The RAM probe's reported peak is <= the machine's physical RAM and its free-RAM reading is within 2x of psutil.virtual_memory().available. The min-free-RAM sampler used in the 2026-07-18 test reported 138.9 GB on a 31.7 GB machine (CLAUDE.md:121) and is not to be trusted without this guard.",
      "cmd": "python3 tools/probes/ram_working_set.py --selfcheck",
      "expect_exit": 0,
      "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "probe-fp16-flatness",
      "claim": "fp16 safety for DDColor, SwinIR and SCUNet is established by rendering each at fp16 and fp32 and comparing PlaneStats - confirming or refuting the architecture-class inference from the measured DAT solid-white failure.",
      "cmd": "python3 tools/probes/fp16_flatness.py --models ddcolor swinir scunet",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "lab-groundtruth-selftest",
      "claim": "The host-Python sRGB->Lab->sRGB reference for a 24-patch chart round-trips against OpenCV's own cvtColor to within 1e-4, so it is fit to be M5's frozen ground truth.",
      "cmd": "python3 tools/probes/lab_groundtruth.py --selftest --tol 1e-4",
      "expect_exit": 0,
      "tags": ["milestone:M0", "behaviour", "rung:data"]
    },
    {
      "id": "float-plane-extraction-harness-exists",
      "claim": "tools/harness/planes.py can pull a GRAYS float plane containing NEGATIVE and >1.0 values out of vspipe into host numpy without going through y4m, and round-trips a synthetic ramp bit-exactly. Prerequisite of probe-ddcolor-ab-range, colour-no-nan-planes and colour-expr-matches-groundtruth - y4m is integer-only and cannot carry signed CIE a*/b*.",
      "cmd": "python3 tools/checks/planes_harness.py --selftest --range -200 200",
      "expect_exit": 0,
      "tags": ["milestone:M0", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "supply-pins-complete",
      "claim": "Every runtime-downloaded artefact has a pinned URL, a SHA-256 and a byte count in ai_deps.PINS, and _download verifies the digest incrementally before os.replace.",
      "cmd": "python3 tools/pin.py --verify-manifest",
      "expect_exit": 0,
      "tags": ["milestone:M0", "security", "supply-chain", "gating", "rung:data"]
    },
    {
      "id": "supply-no-floating-resolution",
      "claim": "No runtime code path selects a download by scanning releases. _resolve_asset, per_page, prerelease and any newest-asset regex are absent from every non-diagnostic path - reverting the pin table turns this red.",
      "cmd": "python3 tools/checks/grep_gate.py --deny \"_resolve_asset\" --deny \"per_page\" --deny \"prerelease\" --in core/ai_deps.py",
      "expect_exit": 0,
      "expect_stdout_absent": "_resolve_asset",
      "tags": ["milestone:M0", "security", "supply-chain", "gating"]
    },
    {
      "id": "supply-https-only",
      "claim": "Every URL in PINS is https and resolves to an allowlisted terminal host, and the redirect handler refuses a non-https Location - so an https->http downgrade cannot deliver a DLL.",
      "cmd": "python3 tools/pin.py --check-hosts --assert-redirect-guard",
      "expect_exit": 0,
      "tags": ["milestone:M0", "security", "supply-chain", "rung:data"]
    },
    {
      "id": "supply-7zr-pinned",
      "claim": "7zr.exe has a PINS entry with a versioned URL and a SHA-256, and _ensure_7zr verifies the digest rather than returning early on os.path.isfile.",
      "cmd": "python3 tools/checks/sevenzr_pinned.py",
      "expect_exit": 0,
      "tags": ["milestone:M0", "security", "supply-chain", "rung:data"]
    },
    {
      "id": "toolpath-no-batch-extensions",
      "claim": "Tool discovery accepts no .cmd or .bat extension and does not search a directory the app writes downloads into - so an ffmpeg.bat dropped in %APPDATA%\\CometEnhancer\\bin cannot be executed by the next render.",
      "cmd": "python3 tools/checks/grep_gate.py --deny \"\\\\.cmd\" --deny \"\\\\.bat\" --in core/enhance_core.py --within-function _candidates",
      "expect_exit": 0,
      "expect_stdout_absent": ".bat",
      "tags": ["milestone:M0", "security", "behaviour", "rung:data"]
    },
    {
      "id": "extract-allowlist",
      "claim": "Every archive is extracted to a staging directory and only allowlisted filenames are copied into AI_DIR and the plugins dir - so a substituted vsmlrt.7z cannot overwrite python.exe, python3*.dll or python3*._pth, and no wheel DLL lands in the globbed plugins directory unlisted. An unexpected member is logged and discarded.",
      "cmd": "python3 tools/checks/extract_allowlist.py --hostile-member python.exe --hostile-member evil.dll",
      "expect_exit": 0,
      "tags": ["milestone:M0", "security", "supply-chain", "behaviour", "rung:data"]
    },
    {
      "id": "onnx-no-external-data",
      "claim": "No installed .onnx contains an external_data reference, and the loader rejects one if present - closing the arbitrary-file-read-into-a-tensor primitive without building any other ONNX-specific defence.",
      "cmd": "python3 tools/checks/onnx_selfcontained.py --reject-external-data",
      "expect_exit": 0,
      "tags": ["milestone:M0", "security", "supply-chain", "rung:data"]
    },
    {
      "id": "build-frozen-selftest",
      "claim": "The frozen exe imports c2pa, resolves ffmpeg and finds its bundled UI, and build.ps1 fails the build when it does not - closing the PyInstaller-warns-and-exits-0 gap that no other gate can see.",
      "cmd": "powershell -NoProfile -ExecutionPolicy Bypass -File tools/checks/frozen_selftest.ps1",
      "expect_exit": 0,
      "timeout_s": 900,
      "tags": ["milestone:M0", "milestone:M11", "build", "release-blocker", "host:windows", "rung:built"]
    },
    {
      "id": "build-pip-step-checks-exitcode",
      "claim": "build.ps1's pip bootstrap checks $LASTEXITCODE and retains its log rather than piping to Out-Null - a missing py, a pip failure or no network fails loudly instead of silently destroying the diagnostic.",
      "cmd": "python3 tools/checks/grep_gate.py --deny \"pip install.*Out-Null\" --in build.ps1",
      "expect_exit": 0,
      "expect_stdout_absent": "Out-Null",
      "tags": ["milestone:M0", "build"]
    },

    {
      "id": "licence-no-nc-model-ids",
      "claim": "No non-Tier-1 model identifier, licence string or re-host URL appears anywhere in core/, ui/, app.py, build.ps1 or installer.iss, and no facefusion-assets URL appears without a 40-hex commit pin. This is CHARTER F2's build gate and it guards every milestone after it.",
      "cmd": "python3 tools/checks/licence_gate.py",
      "expect_exit": 0,
      "tags": ["milestone:M1", "security", "licence"]
    },
    {
      "id": "licence-liveaction-removed",
      "claim": "2xLiveActionV1_SPAN, LIVEACTION_URL and ensure_liveaction_model are gone from the source tree and from the UI option list.",
      "cmd": "python3 tools/checks/grep_absent.py --pattern \"2xLiveActionV1_SPAN|LIVEACTION_URL|ensure_liveaction_model|liveaction2x\" --paths core ui app.py",
      "expect_exit": 0,
      "tags": ["milestone:M1", "licence"]
    },
    {
      "id": "licence-tier1-manifest-complete",
      "claim": "Every model identifier reachable from the source has a LICENCES.md row with an SPDX id in the Tier-1 set (CC-BY-4.0, BSD-3-Clause, Apache-2.0, MIT), a source URL and a SHA-256 - and for any re-hosted asset, both the upstream licence and the re-host's terms.",
      "cmd": "python3 tools/checks/licence_manifest.py --tier1 CC-BY-4.0 BSD-3-Clause Apache-2.0 MIT",
      "expect_exit": 0,
      "tags": ["milestone:M1", "licence"]
    },
    {
      "id": "licence-stale-profile-degrades-cleanly",
      "claim": "A saved video profile naming the removed liveaction2x model raises a clear RuntimeError naming the licence and the alternatives - it does not silently fall through to a different model.",
      "cmd": "python3 tools/checks/stale_profile.py --model liveaction2x",
      "expect_exit": 0,
      "tags": ["milestone:M1", "behaviour", "rung:data"]
    },

    {
      "id": "batch-list-renders-no-throw",
      "claim": "renderBatchList() builds a 47-row list without throwing, for files with and without a readable megapixel count, on the default 4x model - the ReferenceError confirmed at app.js:539,547,548 is gone. THIS CHECK MUST BE SHOWN RED AGAINST v0.11.0 BEFORE IT IS ACCEPTED GREEN.",
      "cmd": "node tools/checks/batch_list_render.mjs",
      "expect_exit": 0,
      "tags": ["milestone:M2", "behaviour"]
    },
    {
      "id": "js-no-img-mp-guard-identifier",
      "claim": "The IMG_MP_GUARD fossil cannot return, and no hardcoded 4x-squared literal (f.mp * 16) survives in the batch list projection.",
      "cmd": "python3 tools/checks/grep_absent.py --pattern \"IMG_MP_GUARD|mp \\\\* 16\" --paths ui",
      "expect_exit": 0,
      "tags": ["milestone:M2"]
    },
    {
      "id": "css-no-undefined-var-fallbacks",
      "claim": "Every var(--x, fallback) in app.css names a custom property declared in :root - closing the class that the undefined --ok at app.css:332 belongs to, not just that one instance.",
      "cmd": "python3 tools/checks/css_vars.py --file ui/app.css",
      "expect_exit": 0,
      "tags": ["milestone:M2", "behaviour"]
    },
    {
      "id": "css-contrast-aa-measured",
      "claim": "Every text token in the UX-SPEC 6 block reaches 4.5:1 against --computed-card-hot #2E294E, every interactive boundary reaches 3.0:1, and the focus ring reaches 3.0:1 - computed, not asserted.",
      "cmd": "python3 tools/checks/contrast.py --tokens ui/app.css --against 2E294E 17151F",
      "expect_exit": 0,
      "tags": ["milestone:M2", "a11y", "behaviour"]
    },
    {
      "id": "css-forced-colors-block-present",
      "claim": "A @media (forced-colors: active) block exists and gives .card, .section, .compare-wrap, .batch-list and every input an explicit CanvasText border, forces badges and state dots to carry text, and sets forced-color-adjust: none only on the photograph elements.",
      "cmd": "python3 tools/checks/forced_colors.py --file ui/app.css",
      "expect_exit": 0,
      "tags": ["milestone:M2", "a11y"]
    },
    {
      "id": "css-focus-visible-global",
      "claim": "A global :focus-visible rule covers button, [href], input, select, textarea, summary and [tabindex], and the select/input outline:none rule is narrowed to :focus:not(:focus-visible).",
      "cmd": "python3 tools/checks/focus_visible.py --file ui/app.css",
      "expect_exit": 0,
      "tags": ["milestone:M2", "a11y"]
    },
    {
      "id": "ui-tokens-match-uxspec",
      "claim": "Every token in UX-SPEC 6 is declared in ui/app.css with the same value, and no new CSS rule introduced by this increment uses a colour, radius or spacing literal instead of a token.",
      "cmd": "python3 tools/checks/tokens_match.py --spec analysis/02-ux/UX-SPEC.md --css ui/app.css",
      "expect_exit": 0,
      "tags": ["milestone:M2", "milestone:M8", "a11y"]
    },

    {
      "id": "settings-v011-vpy-byte-identical",
      "claim": "With every new v0.12.0 option at its default, the .vpy emitted for a captured v0.11.0 settings blob is byte-identical to the v0.11.0 golden except for the two backend lines - so an existing settings.json produces v0.11.0 behaviour.",
      "cmd": "python3 tools/checks/vpy_golden.py --golden tools/golden/v0.11.0.vpy",
      "expect_exit": 0,
      "tags": ["milestone:M3", "behaviour", "migration", "rung:data"]
    },
    {
      "id": "degrade-vpy-valid",
      "claim": "The {DEGRADE} slot emits a syntactically valid VapourSynth line for each of the five damage-repair options and an empty string for Off.",
      "cmd": "python3 tools/checks/degrade_stage.py --all-modes",
      "expect_exit": 0,
      "tags": ["milestone:M3", "behaviour", "rung:data"]
    },
    {
      "id": "degrade-vpy-no-format-braces",
      "claim": "No stage string emitted into VPY_IMAGE_TEMPLATE contains an unescaped { or } - which str.format at render_image:1956 would raise on or silently corrupt.",
      "cmd": "python3 tools/checks/no_format_braces.py --stages degrade dpir upscale resize",
      "expect_exit": 0,
      "tags": ["milestone:M3", "behaviour", "rung:data"]
    },
    {
      "id": "degrade-model-set-is-1x-only",
      "claim": "IMAGE_DEGRADE_MODELS contains only scale-1 models - so no 2x/3x/4x/8x SwinIR SR model can be selected as a cleaner and bypass _image_mp_guard, which reads scale for the upscale stage only.",
      "cmd": "python3 tools/checks/degrade_scale.py",
      "expect_exit": 0,
      "tags": ["milestone:M3", "behaviour", "rung:data"]
    },
    {
      "id": "degrade-missing-weight-fails-early",
      "claim": "With a degrade model selected and its ONNX absent, render_image raises a human-readable error naming the missing file - it does not reach vspipe and surface as ffmpeg's 'invalid data on pipe:0' (the v0.6.3 failure mode).",
      "cmd": "python3 tools/checks/degrade_missing_weight.py",
      "expect_exit": 0,
      "tags": ["milestone:M3", "behaviour", "rung:data"]
    },
    {
      "id": "backend-split-be32-be16",
      "claim": "The image template declares BE32 and BE16 and every emitted stage line names one of them explicitly - no stage inherits a template-level fp16 flag.",
      "cmd": "python3 tools/checks/backend_split.py",
      "expect_exit": 0,
      "tags": ["milestone:M3", "behaviour", "rung:data"]
    },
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
    },
    {
      "id": "flat-backstop-covers-all-model-stages",
      "claim": "_image_looks_flat fires when ANY neural stage ran, not only when the upscale model is non-off. render_image:2017 currently gates on `model != \"off\"`, so Option 3's Pass A (imgModel=off by construction) writes an unchecked master. Asserted by rendering with a stage forced to emit a constant plane.",
      "cmd": "python3 tools/checks/flat_backstop_scope.py --stage degrade --model off --expect-raise",
      "expect_exit": 0,
      "timeout_s": 1200,
      "tags": ["milestone:M3", "milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "degrade-render-scunet",
      "claim": "A real photo renders end-to-end through SCUNet scunet_color_real_psnr at fp32 and the output is a readable image with the source's dimensions and non-flat PlaneStats.",
      "cmd": "python3 tools/checks/render_case.py --case degrade-scunet",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M3", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "degrade-render-swinir",
      "claim": "A real photo renders end-to-end through SwinIR colorCAR_DFWB_s126w7_SwinIR_M_jpeg30 at fp32 and the output is a readable image with the source's dimensions and non-flat PlaneStats.",
      "cmd": "python3 tools/checks/render_case.py --case degrade-swinir",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M3", "behaviour", "host:windows", "rung:dev-frozen"]
    },

    {
      "id": "resrgan-model-entry-complete",
      "claim": "The Real-ESRGAN x4plus entry exists in PHOTO_MODELS with a PINS-pinned URL and SHA-256 (not merely a HEAD-verified size), in IMAGE_MODEL_SCALE as 4, in IMAGE_FP32_MODELS, in _image_upscale_stage's raw-ONNX tuple, and in LICENCES.md as BSD-3-Clause.",
      "cmd": "python3 tools/checks/model_entry.py --model resrgan --scale 4 --licence BSD-3-Clause --require-sha256",
      "expect_exit": 0,
      "tags": ["milestone:M4", "behaviour", "supply-chain", "rung:data"]
    },
    {
      "id": "resrgan-batch-rate-key-present",
      "claim": "Every key in IMAGE_MODEL_SCALE has a matching entry in BATCH_SEC_PER_MP - closing the class, not just the Real-ESRGAN instance, so no model can silently break the batch ETA projection shipped at app.py:613.",
      "cmd": "python3 tools/checks/batch_rate_keys.py",
      "expect_exit": 0,
      "tags": ["milestone:M4", "behaviour", "rung:data"]
    },
    {
      "id": "resrgan-render-4x-dims",
      "claim": "A real photo renders through Real-ESRGAN x4plus and the output is exactly 4x the source in both dimensions.",
      "cmd": "python3 tools/checks/render_case.py --case resrgan-4x --assert-scale 4",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M4", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "resrgan-fp32-not-flat",
      "claim": "The Real-ESRGAN output is not a single-colour image from a detailed source - the fp16-overflow failure mode _image_looks_flat exists to catch.",
      "cmd": "python3 tools/checks/render_case.py --case resrgan-4x --assert-not-flat",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M4", "behaviour", "host:windows", "rung:dev-frozen"]
    },

    {
      "id": "colour-expr-matches-groundtruth",
      "claim": "With DDColor bypassed and a known ab injected, the std.Expr Lab->sRGB chain reproduces the 24-patch colour chart within tolerance of the M0 host-Python ground truth - the colour maths is correct independently of the model.",
      "cmd": "python3 tools/checks/lab_chain.py --reference tools/probes/out/lab_groundtruth.json --tol 0.004",
      "expect_exit": 0,
      "timeout_s": 900,
      "tags": ["milestone:M5", "behaviour", "host:windows", "rung:dev-frozen", "gating"]
    },
    {
      "id": "colour-groundtruth-isolates-resampler",
      "claim": "lab_chain.py compares the .vpy Lab chain against the host reference using an IDENTICAL input plane (dumped from the .vpy, not independently resized in OpenCV). zimg's Bilinear anti-aliases a downscale and cv2.resize INTER_LINEAR does not, so an independently resized reference would fail for a resampling reason and be misdiagnosed as a colour-maths bug.",
      "cmd": "python3 tools/checks/lab_chain.py --input-from-vpy --reference tools/probes/out/lab_groundtruth.json --tol 0.004",
      "expect_exit": 0,
      "timeout_s": 900,
      "tags": ["milestone:M5", "behaviour", "host:windows", "rung:dev-frozen", "gating"]
    },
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
    },
    {
      "id": "colour-stage-omits-tilesize",
      "claim": "The colourise stage builder never emits tilesize or overlap and never receives tile_kw - tiling DDColor is a correctness bug (global colour context split across tiles), not a tuning mistake.",
      "cmd": "python3 tools/checks/grep_absent.py --pattern \"tilesize|overlap|tile_kw\" --paths core --within-function _image_colourise_stage",
      "expect_exit": 0,
      "tags": ["milestone:M5", "behaviour", "rung:data"]
    },
    {
      "id": "colour-stage-no-format-braces",
      "claim": "No emitted colourise or Lab-chain string contains an unescaped { or }.",
      "cmd": "python3 tools/checks/no_format_braces.py --stages colourise lab",
      "expect_exit": 0,
      "tags": ["milestone:M5", "behaviour", "rung:data"]
    },
    {
      "id": "colour-input-name-literal",
      "claim": "flexible_inference is called with input_name left at its literal default 'input' and never None - None would call get_input_name -> import onnx, which is fatal in the embedded Python.",
      "cmd": "python3 tools/checks/colour_input_name.py",
      "expect_exit": 0,
      "tags": ["milestone:M5", "behaviour", "rung:data"]
    },
    {
      "id": "colour-transfer-props-pinned",
      "claim": "Every sRGB<->linear transfer conversion in the colourise stage is preceded by SetFrameProps(_Transfer=...) or RemoveFrameProps - because frame props take precedence over transfer_in_s and would double-apply a gamma on the way back out.",
      "cmd": "python3 tools/checks/colour_transfer_props.py",
      "expect_exit": 0,
      "tags": ["milestone:M5", "behaviour", "rung:data"]
    },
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
    },
    {
      "id": "colour-no-nan-planes",
      "claim": "Every intermediate of the Lab chain has PlaneStatsAverage finite AND a NaN-mask fraction of exactly 0. PlaneStatsMin/Max CANNOT detect NaN - they are comparison reductions and every comparison against NaN is false, so a NaN never becomes the min or the max. The mask is Expr(p, 'x x != 1 0 ?') which is 1 exactly where p is NaN.",
      "cmd": "python3 tools/checks/colour_nan.py --mode nan-mask --require-fraction 0",
      "expect_exit": 0,
      "timeout_s": 900,
      "tags": ["milestone:M5", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "colour-runs-before-upscale",
      "claim": "The {COLOURISE} slot appears after {DPIR} and before {UPSCALE} in VPY_IMAGE_TEMPLATE - contract R3, checked as a contract rather than trusted as an ordering.",
      "cmd": "python3 tools/checks/template_order.py --order DEGRADE DPIR COLOURISE UPSCALE RESIZE",
      "expect_exit": 0,
      "tags": ["milestone:M5", "behaviour", "rung:data"]
    },
    {
      "id": "colour-unreachable-without-orchestrator",
      "claim": "_image_colourise_stage raises unless invoked through render_photo_pipeline's _stages path, and no imgColourise control exists in index.html before M8 - so between M5 and M6 the colour engine cannot write a lone, unlabelled, unrecorded colour file, which is the exact state CHARTER R5 forbids.",
      "cmd": "python3 tools/checks/colour_reachability.py --html ui/index.html --expect-raise-outside-orchestrator",
      "expect_exit": 0,
      "tags": ["milestone:M5", "behaviour", "gating", "rung:data"]
    },
    {
      "id": "model-assets-commit-pinned",
      "claim": "Every HuggingFace model URL in PINS carries an immutable 40-hex commit SHA (not a branch or tag name), its recorded sha256 matches the LFS X-Linked-Etag, and stages[].model_sha256 in a written sidecar equals the PINS value. A re-tag upstream cannot change what is fetched.",
      "cmd": "python3 tools/pin.py --check-hf-commit-pins --cross-check-sidecar",
      "expect_exit": 0,
      "tags": ["milestone:M5", "security", "supply-chain", "licence"]
    },

    {
      "id": "colour-verdict-passed",
      "claim": "The newest COLOUR-surface verdict records that Nic, shown 10 real monochrome family photos as mono-restoration vs colour-interpretation (randomised left/right, no labels), would show at least 7 of them to family. Charter criterion 1 is otherwise ungated: every colour check in this file passes on flawless CIELab arithmetic over muddy, plastic, unusable output.",
      "cmd": "python3 tools/checks/verdict_passed.py --surface colour --min-n 8 --question would-show-family",
      "expect_exit": 0,
      "tags": ["milestone:M5.5", "behaviour", "host:windows", "rung:dev-frozen", "gating"]
    },

    {
      "id": "pipeline-writes-declared-artefacts",
      "claim": "render_photo_pipeline writes exactly the files the UI plan line names - master, mono deliverable, colour deliverable and their sidecars - and no others.",
      "cmd": "python3 tools/checks/pipeline_artefacts.py",
      "expect_exit": 0,
      "timeout_s": 2400,
      "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "master-tiff-16bit",
      "claim": "The restoration master is a 16-bit RGB TIFF at the source's native resolution with scale 1, written with -compression_algo deflate - no generative stage has run before it is written.",
      "cmd": "python3 tools/checks/master_format.py --require-compression deflate",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "master-depth-independent-of-source",
      "claim": "The restoration master is written rgb48le even when the SOURCE is 8-bit - the master's depth follows the pipeline, not _image_is_deep(source). Regression against _image_out_args' source-follows-depth rule, which is correct for DELIVERABLES only.",
      "cmd": "python3 tools/checks/master_depth.py --source tools/fixtures/8bit-jpeg.jpg --expect-pix-fmt rgb48le",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
    },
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
      "claim": "For an 8-bit source the master-pixels -> re-read-pixels round trip is still bit-exact (PSNR inf) with the 709/limited pinning on both ends - the property v0.10.0 measured and the regression guard for anyone who touches enhance_core.py:1481 or the ffmpeg scale=in_color_matrix pairing. Compares master pixels to re-read pixels, never camera-JPEG pixels, which are yuvj420p and cannot round-trip by construction.",
      "cmd": "python3 tools/checks/roundtrip_psnr.py --depth 8 --require inf --compare master-vs-reread",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "exif-rotation-applied-exactly-once-end-to-end",
      "claim": "An EXIF rotation=-90 portrait JPEG produces a deliverable whose PROBED display dimensions are portrait (h > w) and a master whose dimensions are landscape (raw orientation). Asserts the transpose fired exactly once across the whole pipeline - zero times is the live failure mode, because _image_rotation reads EXIF from its argument and the master TIFF carries none.",
      "cmd": "python3 tools/checks/exif_once.py --fixture tools/fixtures/portrait-rot270.jpg --expect-master landscape --expect-delivery portrait",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "batch-item-failure-skips-not-aborts",
      "claim": "A batch of 5 with a deliberately corrupt file at position 3 completes with 4 done and 1 failed - the one-bad-file-must-not-kill-the-run contract at app.py:568-578 survives the orchestrator.",
      "cmd": "python3 tools/checks/batch_skip.py",
      "expect_exit": 0,
      "timeout_s": 2400,
      "tags": ["milestone:M6", "behaviour", "host:windows", "rung:dev-frozen"]
    },
    {
      "id": "mp-guard-text-branches",
      "claim": "The megapixel guard's error text names the correct tile geometry for each active stage set - it does not claim 'the GPU only ever sees 256x256 tiles' when a 512x512 whole frame is also resident.",
      "cmd": "python3 tools/checks/mp_guard_text.py",
      "expect_exit": 0,
      "tags": ["milestone:M6", "behaviour", "rung:data"]
    },
    {
      "id": "batch-eta-const-plus-rate",
      "claim": "BATCH_SEC_PER_MP has the const+rate shape on the Python side, env_info ships it, and app.js consumes the same shape - so a 200-photo batch of small snaps is not projected at near-zero with colourise on.",
      "cmd": "python3 tools/checks/batch_eta_contract.py --js ui/app.js --py app.py",
      "expect_exit": 0,
      "tags": ["milestone:M6", "behaviour", "rung:data"]
    },
    {
      "id": "batch-item-event-carries-all-artefacts",
      "claim": "The per-item batch event carries files: [...] with every artefact the orchestrator wrote, retains file as files[0] for compatibility, and ui/app.js consumes the list shape - both ends checked, as batch-eta-const-plus-rate does. Option 3 returns 2-3 artefacts per item and app.py:583-589 currently emits one scalar path.",
      "cmd": "python3 tools/checks/batch_item_event.py --js ui/app.js --py app.py",
      "expect_exit": 0,
      "tags": ["milestone:M6", "behaviour", "rung:data"]
    },
    {
      "id": "ram-constants-are-measured",
      "claim": "The RAM factor and the two ONNX-load constants in enhance_core.py cite the measurement file produced by probe-image-ram-constants - no estimated literal survives in the source.",
      "cmd": "python3 tools/checks/ram_constants_sourced.py --measured tools/probes/out/ram_constants.json",
      "expect_exit": 0,
      "tags": ["milestone:M6", "behaviour", "rung:data"]
    },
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
      "id": "no-shell-pipeline",
      "claim": "No render path constructs a cmd /c shell string. Reintroducing one turns this red - which is the point, since %-expansion in a filename is a live correctness bug and an injection primitive.",
      "cmd": "python3 tools/checks/grep_gate.py --deny \"cmd /c\" --deny \"cmd.exe\" --in core/enhance_core.py --in app.py",
      "expect_exit": 0,
      "expect_stdout_absent": "cmd /c",
      "tags": ["milestone:M6", "security", "behaviour"]
    },
    {
      "id": "cancel-terminates-without-taskkill",
      "claim": "Cancelling a running render terminates both pipeline processes directly and no taskkill /F /T call survives in the source - the workaround that existed only because cmd.exe interposed.",
      "cmd": "python3 tools/checks/cancel_no_taskkill.py",
      "expect_exit": 0,
      "tags": ["milestone:M6", "security", "behaviour", "rung:data"]
    },
    {
      "id": "ingest-rejects-hostile-paths",
      "claim": "A UNC-rooted path (including the \\\\?\\UNC\\ form) is refused at drop, scan and render with a RefusalCard entry, and never reaches ffmpeg, BestSource or the pipeline.",
      "cmd": "python3 tools/checks/ingest_guards.py --unc",
      "expect_exit": 0,
      "tags": ["milestone:M6", "security", "behaviour", "rung:data"]
    },
    {
      "id": "subprocess-absolute-system-paths",
      "claim": "No subprocess is launched by bare name. explorer and taskkill are invoked via %SystemRoot% absolute paths, so a planted explorer.exe in the working directory cannot be run.",
      "cmd": "python3 tools/checks/grep_gate.py --deny \"\\\\[\\\"'\\\\]explorer\\\\[\\\"'\\\\]\" --deny \"\\\\[\\\"'\\\\]taskkill\\\\[\\\"'\\\\]\" --in app.py --in core/enhance_core.py",
      "expect_exit": 0,
      "expect_stdout_absent": "\"explorer\"",
      "tags": ["milestone:M6", "security"]
    },

    {
      "id": "migration-settings-downgrade-safe",
      "claim": "A v0.12 settings.json survives a simulated v0.11.0 load_settings + save_ui_settings round trip with every v0.11.0-known key byte-identical - the whole-object replace at app.py:662-666 drops only the new keys, and nothing the user set in v0.11.0 is lost.",
      "cmd": "python3 tools/checks/migration_settings.py --downgrade",
      "expect_exit": 0,
      "tags": ["milestone:M6", "migration", "behaviour", "rung:data"]
    },
    {
      "id": "migration-profiles-schema-tolerant",
      "claim": "Three profile fixtures - no schema key, schema:2, schema:3 - all import successfully and yield the same profile map; only the unknown schema emits a warning. Warn, never fail.",
      "cmd": "python3 tools/checks/migration_profiles.py",
      "expect_exit": 0,
      "tags": ["milestone:M6", "migration", "behaviour", "rung:data"]
    },
    {
      "id": "sidecar-written-after-output-ok",
      "claim": "No sidecar exists for a render that failed the output guard or the flat-output backstop - the write point is downstream of every delete path.",
      "cmd": "python3 tools/checks/sidecar_ordering.py",
      "expect_exit": 0,
      "tags": ["milestone:M7", "behaviour", "rung:data"]
    },
    {
      "id": "sidecar-path-is-appended",
      "claim": "The sidecar path is outfile + '.c2pa.json', derived from the value _unique_path returned - so foo [restored].png and foo [restored].jpg in one folder get distinct, non-desynchronising records.",
      "cmd": "python3 tools/checks/sidecar_naming.py --collision-case png-jpg",
      "expect_exit": 0,
      "tags": ["milestone:M7", "behaviour", "rung:data"]
    },
    {
      "id": "sidecar-no-absolute-paths",
      "claim": "Neither the sidecar JSON nor the embedded C2PA manifest contains a drive letter, a \\Users\\ segment, a UNC prefix, a machine name, a username or outDir - only filename and SHA-256. stages[].model_file is a BASENAME and engine.* carries extracted version numbers, never a raw vspipe/ffmpeg banner with its --prefix= configure line. NZ Privacy Act: manifests travel with the file.",
      "cmd": "python3 tools/checks/sidecar_privacy.py --scope sidecar-and-manifest --assert-basename-only --assert-version-extracted",
      "expect_exit": 0,
      "tags": ["milestone:M7", "security", "privacy", "behaviour"]
    },
    {
      "id": "sidecar-resolves-original-by-hash",
      "claim": "The sidecar schema has no path-valued field, and 'Load the original this came from' resolves the source by SHA-256 over the sidecar's directory and the settings.json recent list - never by a stored path.",
      "cmd": "python3 tools/checks/sidecar_resolve.py --no-path-field --resolve-by-hash",
      "expect_exit": 0,
      "tags": ["milestone:M7", "security", "privacy", "behaviour", "rung:data"]
    },
    {
      "id": "uxspec-flow-e-amended",
      "claim": "No behaviour-defining artefact still asserts that the sidecar names the source path, and UX-SPEC's R-6 states the SHA-256 lookup instead. Reverting the UX-SPEC amendment turns this check red. Scope is UX-SPEC and ui/ - the artefacts that DEFINE the behaviour - because BUILD-PLAN and this file necessarily quote the struck wording when explaining the amendment.",
      "cmd": "python3 tools/checks/grep_gate.py --deny \"names the source path\" --deny \"names a path that exists on disk\" --require \"a file matching the recorded SHA-256 is found\" --in analysis/02-ux/UX-SPEC.md --in ui/",
      "expect_exit": 0,
      "expect_stdout_absent": "names the source path",
      "tags": ["milestone:M7", "security", "privacy"]
    },
    {
      "id": "sidecar-schema-1-valid",
      "claim": "Every sidecar written validates against the schema-1 JSON Schema, including the structured synthesis object with separate luma_source and chroma_source rather than one scalar fraction, and the signing_cert_sha256 field.",
      "cmd": "python3 tools/checks/sidecar_schema.py",
      "expect_exit": 0,
      "tags": ["milestone:M7", "behaviour", "migration", "rung:data"]
    },
    {
      "id": "sidecar-unknown-fields-preserved",
      "claim": "Reading and rewriting a sidecar containing an unknown field preserves that field - the forward-compatibility rule that stops a v0.13 record losing data when opened by v0.12.",
      "cmd": "python3 tools/checks/sidecar_forward_compat.py",
      "expect_exit": 0,
      "tags": ["milestone:M7", "behaviour", "migration", "rung:data"]
    },
    {
      "id": "prov-key-not-in-tree",
      "claim": "No private key material exists anywhere in the repo or its history, and .gitignore covers *.key, *.pem, *.p12 and *.pfx. Committing a key turns this red.",
      "cmd": "gitleaks detect --no-banner --redact --exit-code 1",
      "expect_exit": 0,
      "tags": ["milestone:M7", "security", "release-blocker"]
    },
    {
      "id": "prov-key-per-install",
      "claim": "The signing key is generated on first provenance write into %APPDATA%\\CometEnhancer\\c2pa\\ with a current-user ACL and 10-year validity, and its certificate SHA-256 appears in the sidecar as signing_cert_sha256 - no key is bundled by the installer.",
      "cmd": "python3 tools/checks/prov_key_custody.py",
      "expect_exit": 0,
      "tags": ["milestone:M7", "security", "behaviour", "rung:data"]
    },
    {
      "id": "prov-no-exif-passthrough",
      "claim": "Rendered outputs carry no EXIF, GPS, camera serial or original timestamp from the source, and no -map_metadata or -movflags use_metadata_tags argument exists in any render path. Adding one turns this red.",
      "cmd": "python3 tools/checks/no_exif_passthrough.py --assert-empty-metadata --deny-arg map_metadata",
      "expect_exit": 0,
      "tags": ["milestone:M7", "security", "privacy", "behaviour"]
    },
    {
      "id": "prov-manifest-bytes-audited",
      "claim": "The embedded manifest, dumped from a signed output, contains no path-like string, no username, no machine name and no ingredient title derived from the source filename - the c2pa Builder is explicitly configured rather than trusted to default safely.",
      "cmd": "python3 tools/checks/audit_manifest.py tests/fixtures/signed.png",
      "expect_exit": 0,
      "tags": ["milestone:M7", "security", "privacy", "behaviour"]
    },
    {
      "id": "lic-gpl-process-boundary",
      "claim": "vsmlrt and vapoursynth are not importable from the host interpreter and no vs*.dll appears in the installer payload - the process boundary that is the only thing keeping GPL-3.0 code out of this app. Model hashes come from PINS, not from a host-side import.",
      "cmd": "python3 tools/checks/gpl_boundary.py --no-host-import vsmlrt vapoursynth --no-payload-dll \"vs*.dll\"",
      "expect_exit": 0,
      "tags": ["milestone:M7", "security", "licence", "release-blocker"]
    },
    {
      "id": "c2pa-absent-from-embedded-python",
      "claim": "No import of c2pa, and no reference to it, appears in _VPY_PREAMBLE or any emitted .vpy - the embedded VapourSynth Python has no pip and c2pa must never be made reachable from it.",
      "cmd": "python3 tools/checks/grep_absent.py --pattern \"c2pa\" --paths core --within VPY_IMAGE_TEMPLATE _VPY_PREAMBLE VPY_TEMPLATE",
      "expect_exit": 0,
      "tags": ["milestone:M7", "behaviour", "rung:data"]
    },
    {
      "id": "c2pa-collect-binaries-present",
      "claim": "build.ps1 passes --collect-binaries c2pa, AND the built onedir actually contains the c2pa Rust .pyd - because a source grep alone would not have caught the works-in-dev-dead-when-frozen failure this project already has one instance of.",
      "cmd": "powershell -NoProfile -ExecutionPolicy Bypass -File tools/checks/c2pa_frozen.ps1",
      "expect_exit": 0,
      "timeout_s": 900,
      "tags": ["milestone:M0", "milestone:M7", "behaviour", "host:windows", "rung:built"]
    },
    {
      "id": "c2pa-failure-keeps-image",
      "claim": "When C2PA signing raises, the unsigned image and the JSON sidecar both survive, a warning is emitted, and the batch continues - a signature failure never deletes a good render.",
      "cmd": "python3 tools/checks/c2pa_failure.py --inject-signing-error",
      "expect_exit": 0,
      "tags": ["milestone:M7", "behaviour", "rung:data"]
    },
    {
      "id": "iptc-two-distinct-terms",
      "claim": "The mono restoration carries algorithmicallyEnhanced and the colour derivative carries compositeWithTrainedAlgorithmicMedia - two distinct terms, both present in the current IPTC digitalsourcetype vocabulary snapshot, and the UI string matches the code.",
      "cmd": "python3 tools/checks/iptc_terms.py --vocab tools/checks/data/iptc-digitalsourcetype.json",
      "expect_exit": 0,
      "tags": ["milestone:M7", "behaviour", "rung:data"]
    },

    {
      "id": "ui-refusal-offers-resolve-to-controls",
      "claim": "Every control_id named as an offer in the refusal catalogue exists in index.html, and every offer changes a real control - including R-6's 'Load the original this came from', which is rendered only when a file matching the recorded SHA-256 is found, and R-7 'network location' whose offer is 'Copy the file here first'. Permanent guard: the shipped megapixel guard once pointed at a control that did not exist for months (fixed 2026-07-18; this must not recur).",
      "cmd": "python3 tools/checks/refusal_offers.py --catalogue ui/refusals.json --html ui/index.html",
      "expect_exit": 0,
      "tags": ["milestone:M8", "behaviour", "a11y"]
    },
    {
      "id": "ui-damage-repair-single-select",
      "claim": "Exactly one stage-2 control exists in the Images pane and #opt-img-dpir is gone - contract R5 made visible at the widget. The binding enforcement is r5-one-stage2-model-enforced-in-engine at M3; this check is the UI half, not the contract boundary.",
      "cmd": "python3 tools/checks/single_stage2_control.py --html ui/index.html",
      "expect_exit": 0,
      "tags": ["milestone:M8", "behaviour"]
    },
    {
      "id": "ui-colourise-panel-dl-structure",
      "claim": "The three colourise claim rows are a <dl> with <dt>/<dd> pairs and the conditional orthochromatic warning is role=status - the relationship is structural, not visual (SC 1.3.1).",
      "cmd": "python3 tools/checks/html_structure.py --rule colourise-dl",
      "expect_exit": 0,
      "tags": ["milestone:M8", "a11y"]
    },
    {
      "id": "ui-aria-describedby-complete",
      "claim": "Every option control in the Images pane - including the pre-existing #img-model-desc, #img-dpir-desc, #img-maxmp-desc and #img-target-desc, none of which is associated with anything today - is joined to its hint by aria-describedby.",
      "cmd": "python3 tools/checks/aria_describedby.py --html ui/index.html",
      "expect_exit": 0,
      "tags": ["milestone:M8", "a11y"]
    },
    {
      "id": "ui-narrow-560-no-overflow",
      "claim": "At 560 CSS px - what the 1120px window produces at 200% zoom - every new component reflows without horizontal overflow: the ribbon wraps, the compare head's segs stack, the drawer goes full width.",
      "cmd": "node tools/checks/narrow_reflow.mjs --width 560",
      "expect_exit": 0,
      "timeout_s": 300,
      "tags": ["milestone:M8", "a11y", "behaviour"]
    },

    {
      "id": "ui-compare-default-orig-mono",
      "claim": "The three-way compare defaults to Orig - Mono, and when colourise was off the pair segmented control is not rendered at all.",
      "cmd": "node tools/checks/compare_default.mjs",
      "expect_exit": 0,
      "tags": ["milestone:M9", "behaviour"]
    },
    {
      "id": "ui-drawer-esc-does-not-cancel-job",
      "claim": "With the provenance drawer open during a running job, Escape closes the drawer and does NOT call pywebview.api.cancel() - the global Esc handler checks for an open overlay first.",
      "cmd": "node tools/checks/esc_overlay.mjs",
      "expect_exit": 0,
      "tags": ["milestone:M9", "behaviour", "a11y"]
    },
    {
      "id": "ui-mode-toggle-is-radiogroup",
      "claim": "The mode toggle is role=radiogroup with role=radio aria-checked children and no role=tablist survives - a tab pattern cannot express a control that switches two disjoint regions, and a third pill is being added.",
      "cmd": "python3 tools/checks/html_structure.py --rule mode-radiogroup",
      "expect_exit": 0,
      "tags": ["milestone:M9", "a11y"]
    },
    {
      "id": "ui-status-bar-live-region",
      "claim": "#status-bar is role=status aria-live=polite for warn/success and role=alert aria-live=assertive for errors; #progress-detail is polite; #progress-pct is aria-hidden so percentages are not announced one by one.",
      "cmd": "python3 tools/checks/live_regions.py --html ui/index.html --js ui/app.js",
      "expect_exit": 0,
      "tags": ["milestone:M9", "a11y", "behaviour"]
    },
    {
      "id": "ui-never-colour-alone",
      "claim": "Every state carried by colour - success, refused, failed, interpretive, will-run, locked - also carries a glyph or literal word, including the batch row markers currently delivered only by CSS ::after content.",
      "cmd": "python3 tools/checks/colour_alone.py --html ui/index.html --css ui/app.css --js ui/app.js",
      "expect_exit": 0,
      "tags": ["milestone:M9", "a11y"]
    },
    {
      "id": "prov-untrusted-copy-present",
      "claim": "The provenance drawer states the certificate is self-signed and not from a public CA, in the words ARCHITECTURE requires - and the UX-SPEC copy deck carries the same strings. Reverting either turns this red.",
      "cmd": "python3 tools/checks/grep_gate.py --require \"not issued by a public certificate authority\" --in ui/ --in analysis/02-ux/UX-SPEC.md",
      "expect_exit": 0,
      "tags": ["milestone:M9", "security", "ux"]
    },
    {
      "id": "webview-open-file-guarded",
      "claim": "Api.open_file refuses any extension outside the app's own output set, refuses .lnk and refuses UNC targets - and open_path uses explorer /select, for both branches with no os.startfile fallback.",
      "cmd": "python3 tools/checks/api_open_file.py",
      "expect_exit": 0,
      "tags": ["milestone:M9", "security", "behaviour", "rung:data"]
    },
    {
      "id": "webview-no-remote-content",
      "claim": "No http or https subresource or navigation target exists anywhere in ui/, and index.html carries the CSP meta. Adding a remote script or stylesheet turns this red.",
      "cmd": "python3 tools/checks/webview_posture.py --deny-remote --require-csp",
      "expect_exit": 0,
      "expect_stdout_absent": "http",
      "tags": ["milestone:M9", "security"]
    },
    {
      "id": "sidecar-read-is-defensive",
      "claim": "Reading a sidecar that arrived with a dropped file applies a byte-size cap before parse, validates against schema 1 on READ, and renders every string through escapeHtml in text position - a 40 MB sidecar and a sidecar with a script-bearing stage name are both refused without throwing.",
      "cmd": "node tools/checks/sidecar_hostile_read.mjs",
      "expect_exit": 0,
      "tags": ["milestone:M9", "security", "behaviour"]
    },

    {
      "id": "check-mode-shares-verdict-schema",
      "claim": "The in-app Check mode and the M0 harness read and write the same verdict schema module - a verdict written by either is accepted by the other and by gate-verdict-passed, for both the upscale and the colour surface.",
      "cmd": "python3 tools/checks/verdict_schema.py --cross-accept",
      "expect_exit": 0,
      "tags": ["milestone:M10", "behaviour", "migration", "rung:data"]
    },
    {
      "id": "check-mode-blind-payload",
      "claim": "The in-app judging payload contains no filename, model name, parameter or output path, and the judged images' alt text is deliberately non-identifying ('Left version' / 'Right version').",
      "cmd": "python3 tools/checks/gate_blind.py --surface app",
      "expect_exit": 0,
      "tags": ["milestone:M10", "behaviour", "a11y"]
    },
    {
      "id": "check-mode-reduced-denominator",
      "claim": "A folder with fewer than 10 readable images produces a refusal with two real offers, and a reduced run writes reduced:true with a proportionally scaled threshold that gate-verdict-passed rejects below n=8.",
      "cmd": "python3 tools/checks/gate_reduced.py",
      "expect_exit": 0,
      "tags": ["milestone:M10", "behaviour", "rung:data"]
    },

    {
      "id": "version-sync",
      "claim": "app.py APP_VERSION, installer.iss AppVersion and the CLAUDE.md changelog heading all read 0.12.0.",
      "cmd": "python3 tools/checks/version_sync.py --expect 0.12.0",
      "expect_exit": 0,
      "tags": ["milestone:M11"]
    },
    {
      "id": "footprint-delta-under-limit",
      "claim": "The installed footprint delta over v0.11.0 is at most 1.1 GiB = 1,181,116,006 bytes EXACTLY (binary gibibytes, PowerShell's native 1GB literal), and consists only of ONNX weight files - CHARTER guardrail metric 2. The unit is stated because the same model set passes at 1.086 GiB and breaches at 1.166 GB, and an unstated unit is not a guardrail.",
      "cmd": "powershell -NoProfile -ExecutionPolicy Bypass -File tools/checks/footprint.ps1 -MaxDeltaBytes 1181116006",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M11", "host:windows", "rung:installed"]
    },
    {
      "id": "installed-end-to-end-artefacts",
      "claim": "The INSTALLED exe, run against one real monochrome photo, writes the master, the mono deliverable, the colour deliverable and their sidecars - CHARTER criterion 1 says 'in the installed app' and until this check existed exactly one of the suite ran at rung:installed, and it was a disk-size measurement.",
      "cmd": "powershell -NoProfile -ExecutionPolicy Bypass -File tools/checks/installed_e2e.ps1",
      "expect_exit": 0,
      "timeout_s": 2400,
      "tags": ["milestone:M11", "behaviour", "host:windows", "rung:installed"]
    },
    {
      "id": "release-installer-attested",
      "claim": "The shipped installer is either Authenticode-signed with a valid chain, or accompanied by a published SHA-256 file whose digest matches the installer bytes. Shipping neither turns this red.",
      "cmd": "powershell -NoProfile -ExecutionPolicy Bypass -File tools/checks/installer_attested.ps1",
      "expect_exit": 0,
      "timeout_s": 900,
      "tags": ["milestone:M11", "security", "release-blocker", "host:windows", "rung:installed"]
    },
    {
      "id": "build-exits-zero-with-stderr-redirected",
      "claim": "build.ps1 exits 0 when stderr is redirected to a file - the regression test for the NativeCommandError trap fixed on 2026-07-16, which made every CI, log-file or agent-captured build report a false failure.",
      "cmd": "powershell -NoProfile -ExecutionPolicy Bypass -File tools/checks/build_stderr.ps1",
      "expect_exit": 0,
      "timeout_s": 1800,
      "tags": ["milestone:M11", "behaviour", "host:windows", "rung:built"]
    },
    {
      "id": "full-suite-green",
      "claim": "Every check in this file has been executed on Nic's Windows host with no SKIPPED entries, and the runlog records the git SHA each check was green against so partial progress is bankable rather than requiring one sitting.",
      "cmd": "python3 tools/checks/no_skips.py --runlog tools/checks/out/runlog.json --require-git-sha",
      "expect_exit": 0,
      "tags": ["milestone:M11", "behaviour", "host:windows"]
    }
  ]
}
```

**125 checks** (76 before the red-team resolution pass; 2 removed as unsatisfiable or too weak, 51 added — see §8). **Which of them can only run on Nic's Windows host:** every check tagged `host:windows` — the eight M0 probes, `gate-verdict-present`, `gate-verdict-passed`, `colour-verdict-passed`, the render checks in M3/M4/M5/M6, the frozen and installed checks, `footprint-delta-under-limit`, `build-exits-zero-with-stderr-redirected` and `full-suite-green`. That is **36**. **The other 89 run anywhere**, which is deliberate: the whole §3 migration suite, every grep/AST gate, every accessibility check, every Node stub-DOM behaviour check and **every one of the 26 `security`-tagged checks that is a source assertion** can be executed in this container or in CI without a GPU, so the Windows host is needed only for the things that genuinely need silicon. That ratio is the second half of the anti-friction argument in §4.2 — if three quarters of the gate needs Nic's machine, the gate does not get run.

**Rung distribution:** `rung:data` 53 · `rung:dev-frozen` 29 · `rung:built` 3 · `rung:installed` 3. **Tag counts that matter:** `security` **26** (2 before this pass), `gating` **11**.

**Every check added by this pass that guards a banned pattern is written INVERTED** — an `expect_exit: 1` grep, or an `expect_stdout_absent` — never a positive assertion that silently passes on an empty tree. That is the property that makes a reverted fix go red rather than go quiet, and it is the reason the security findings are now in this file rather than in an appendix.

---

## §6 Sequencing and effort estimate

### Sequencing

```
M0 ══════════ HARD BLOCK ══════════   (enforced by milestone-dependency-graph-enforced)
 │  M0-A human gate       ─┐
 │  M0-B eight probes     ─┼─ all three must pass
 │  M0-C fetch integrity  ─┘
 │
 ├── gate-verdict-PRESENT only ──► M1 (licence) ──► M2 (defects)   [ship as v0.11.1 + M11-lite if the gate FAILS twice]
 │
 └── gate-verdict-PASSED ────────► M3 (degrade + R5 in engine) ──► M4 (resrgan)
                                     │
                                     └──► M5 (colour) ◄── BRANCH on probe-ddcolor-flexible-inference
                                            │                 and on probe-bestsource-opens-16bit-tiff (OD-2)
                                            └──► M5.5 (COLOUR VERDICT) ◄══ SECOND HUMAN GATE
                                                   │
                                                   └──► M6 (orchestrator) ──► M7 (provenance)
                                                                                 │
                                            M8 (controls) ◄──────────────────────┤
                                                 │                               │
                                                 └──► M9 (result surfaces) ──► M10 (check mode) ──► M11 (release)
```

**M5.5 is a hard dependency of M6 and it is where the 33 hours of M6–M11 get authorised.** A gate placed after the work it authorises is a post-mortem.

Two things can run concurrently once M3 is green: **M4** and the **M8 static UI work** (markup + CSS from the §6 tokens) have no dependency on each other. Nothing else parallelises usefully for a single developer.

### Effort estimate

**Revised after the red-team pass. The previous total was 58 h; the honest number is 75 h median, range 62–105 h.** The change is almost entirely M0, which was the least credible line in the table and is the thing everything else waits on. Under-costing a hard block is the specific mechanism by which a hard block becomes a deferred block, and `CHARTER.md` F1 records that happening **four consecutive times**.

| Milestone | Agent/dev hours | Nic's own attention | Notes |
|---|---:|---:|---|
| M0-A + M0-B | **12.0** | **0.6** | Was 4.0 — i.e. ~35 minutes each across seven artefacts. Itemised: `frozen.py` + two disjoint modes 1.5 · `run_gate.py` 1.5 · **`judge.html` 2.5–3.0 on its own** (blinded pair viewer, equal display box, ←/→, `Backspace` undo *preserving the left/right assignment*, "I wasn't sure" gated on a prior choice, per-pair `ms_to_decide`, no filename/model/accent leakage) · verdict schema module shared with M10 0.75 · **eight** probes 3.5 (five original 2.5, + B6 0.25, + B7 1.0, + B8 0.35) · `lab_groundtruth.py` + numpy/OpenCV self-test 1.5 · **`tools/harness/planes.py` float-plane extraction 2.0–3.0, previously uncosted and a prerequisite of three checks including M0's own go/no-go probe**. |
| M0-C | **4.0** | 0 | `PINS` + `tools/pin.py` 1.5 · incremental digest in `_download` + `.part` everywhere 0.75 · redirect handler + host allowlist 0.5 · `7zr` + `_candidates` 0.5 · staging-dir extraction allowlist 0.5 · `external_data` scan 0.25 · `--selftest` + `build.ps1` exit-code fix 0.5. |
| M1 | 1.5 | 0 | Deletions plus a manifest. The licence audit of the re-hosted assets is the variable part. |
| M2 | 3.0 | 0.2 | 0.75 h JS, 1.5 h CSS/a11y, 0.75 h writing the checks so they go red first. |
| M3 | 6.0 | 0.3 | Was 5.0; +1.0 for R5 engine enforcement and the `_image_looks_flat` scope fix, both of which are one-line changes with checks that must be written to go red first. |
| M4 | 1.5 | 0.1 | Genuinely small — six one-line edits plus a licence row. |
| M5 | **10.0** | 0.4 | **The fat-tailed one. See below.** Unchanged: the four Lab-chain corrections are one-line fixes; what was wrong with the 10 h was the uncosted prerequisite, now moved to M0 where it belongs. |
| **M5.5** | **1.0** | **0.1** | **New.** Second `--surface` argument, second question string, both against machinery M0 already built. Nic: ~6 minutes. |
| M6 | 9.0 | 0.3 | Was 7.0; +2.0 for the `cmd /c` removal and the cancel path (which this milestone was always going to open anyway — deferring means opening `run_streaming` twice), the ingest guards, and the depth/rotation/suffix overrides. |
| M7 | 8.0 | 0.2 | Was 6.0; +2.0 for key custody, the manifest-bytes audit and the EXIF-absence assertion. |
| M8 | 6.0 | 0.3 | Mostly markup and CSS against a settled token block, which is why it is not larger. |
| M9 | 7.0 | 0.3 | Was 6.0; +1.0 for the `open_file` guard, the CSP meta and defensive sidecar reading. |
| M10 | 5.0 | 0.1 | Cheap *because* M0 already wrote the engine and schema — promotion, not invention. **See §8 m1: the one genuinely load-bearing part of M10 is the launch-time verdict lock, and OD-3 option (c) moves it to M2.** |
| M11 | 4.0 | 0.5 | Was 3.0; +1.0 for the installer attestation decision and the `rung:installed` end-to-end check. |
| **Total** | **75** | **3.4** | Realistic range **62–105 h**, plus one full re-run of the suite. |

**Branches the total still does not include, named so they are not a surprise:** M0.5 re-tune (one permitted re-run), a B2-red +1 h, a B3-red +1 h, M11-lite +1 h on the failed-gate branch, and the **M5-void rework** — M6 loses Pass B′, M7 loses an artefact role and the chroma rows, M8 loses `ColourisePanel` and two refusals, M9 loses two compare pairs. **Shedding scope is work.**

### Basis for the estimate, stated so it can be argued with

1. **An ASSUMED comparable from this repo's own history — not a measured one.** v0.10.0 shipped `render_image()` + `VPY_IMAGE_TEMPLATE` + `_image_tile_kw` + `_image_mp_guard` + EXIF handling + the image output guard + the sequential batch queue + the Images UI + `update.ps1`, and fixed four pre-existing bugs. That is roughly the combined scope of M3 + M4 + M6 + part of M8 here. I am **assuming** it was ~25–30 h of equivalent work and scaling by the size of the regions this plan touches. **The previous wording called this "a measured comparable"; it is not.** `CLAUDE.md` records v0.4 → v0.9 in ~10 days and contains **no hour counts anywhere** — it is an estimate of an estimate, and describing it as a measurement is the same pattern as the RAM number that sat in a docstring for a month and the min-free-RAM sampler that read 138.9 GB. Say "assumed".
2. **Line counts of the actual regions**, enumerated per milestone in §2. `enhance_core.py` is 2,035 lines; this plan modifies four functions and one template, and adds four. `app.js` is 1,340; this plan touches five regions. `app.css` is 356; the token block plus the forced-colors block roughly doubles it.
3. **A 1.6× multiplier on anything whose acceptance requires execution on the Windows host**, because of the build-install round trip — **reduced to 1.2× once the rung-1 frozen harness exists.** That reduction is worth roughly 6 hours across the plan and is the arithmetic reason M0 pays for the harness before anything else.

### What is a guess, and the escalation rule

**M5's 10 hours is a median with a fat right tail.** Debugging `std.Expr` NaN propagation, frame-prop precedence and out-of-gamut behaviour is unbounded in principle — the failure modes are silent (black patches, a double-applied gamma, desaturation) and none of them throws. I have no measured comparable for Expr work in this codebase.

**So make it mechanical:** if `colour-expr-matches-groundtruth` is still red after **12 hours** of work on M5, that is itself the trigger to put the §2 M5 escape-hatch branch to Nic — offline ONNX graph surgery, or ship the restoration tier without colour. Not "when it feels stuck". Twelve hours, then a decision.

The other numbers I would defend to within ±30%. M0, M1, M2 and M4 I would defend to within ±15%, because they are all bounded by the size of the thing being changed.

---

## §7 What this plan deliberately does not do

Restated from the CHARTER §0.3 exclusion table so a future reader does not reopen a settled question. **These are not re-litigated here; they are recorded.**

| Not doing | Reason (CHARTER §0.3, verbatim in substance) |
|---|---|
| **LaMa / IOPaint inpainting** | Graph has **2 inputs** (image + mask) → `vsort` rejects it. Re-exportable to a single 4-channel input, but then fixed 512×512, which destroys the global receptive field that is LaMa's entire reason for existing; plus a documented DirectML `MatMul` failure; plus **no mask source** — automatic scratch/crease masking is an open research problem with one stale 2020 model and no published false-positive rate. LaMa's value *is* the brush. Use Krita AI Diffusion or IOPaint standalone for the ~20–40 badly damaged photos: ~5 hours, versus building a mask canvas. |
| **CodeFormer** | 2 inputs, 3 outputs → `vsort` rejects. **NTU S-Lab 1.0, non-commercial.** Fails the Tier-1 licence ceiling. |
| **GFPGAN** | Loads as-is and is the single easiest technical win in the brief — but its own LICENSE file discloses NVIDIA-licensed StyleGAN2 ("research or evaluation purposes only") and CC-BY-NC-SA DFDNet inside the tree, and the facial prior traces to FFHQ. Fails the Tier-1 ceiling. **Revisit only if a clean-provenance face restorer is audited.** |
| **DeOldify** | MIT code, but the **weights have no licence at all**, on an ImageNet-pretrained backbone. Repo archived 19 Oct 2024. DDColor supersedes it on capability *and* provenance. |
| **DiffBIR** | No ONNX at any level. Multi-graph, 50-step Python sampler. DirectML has **no `Loop`, no `Scan`, no `RandomNormal`**; the text-conditioning tensor is 3-D against a 4-D-only contract. |
| **SUPIR** | Excluded on three independent grounds: measured **14.0 GB VRAM at 2× on a 24 GB card** (Nic has 12); SDXL + two CLIP encoders + LLaVA-13B; proprietary weights whose definition of Commercial Use expressly names *"image analysis, enhancement, or modification for clients"*. |
| **A PyTorch/CUDA sidecar** | ~6.3 GB installed. Breaches guardrail metric 2. `setup-comfyui-experiment.ps1` already covers "experiment outside the app first". |
| **Migrating to `Backend.TRT` / `TRT_RTX`** | STACK-DECISION Decision 1: the TRT fp16 path needs `import onnx` inside a Python that has no pip; TRT *loses* the `DFT` operator class; ~2 GB of new install breaches the footprint guardrail; every model here is opset ≤ 17 against DML's opset-20 cap. The revisit trigger is a checkable predicate, recorded in STACK-DECISION §34-38 — not a feeling. |
| **`akarin.Expr` / `fmtconv` / Lab maths in ffmpeg** | akarin is a fifth runtime dependency plus a licence review to buy syntax sugar, and `flexible_inference` does **not** need it (it uses `std.PropToClip`, a core function). fmtconv has **no CIELab support at all**. ffmpeg has **no Lab colourspace**, and `geq` is interpreted 8/16-bit integer — minutes on a 12 MP photo, and it would destroy the measured bit-exactness of the image path. |
| **Offline ONNX graph surgery** | Rejected as the *default*: it needs `onnx` as a host build dependency, ships a derived 980 MB artefact whose SHA-256 matches nothing published (undermining the very provenance layer this increment builds), and moves the one correctness-critical transform into an uninspectable blob. **Retained as the documented escape hatch** if M0-B1 fails — see §2 M5. |
| **Restyling the app to Nic's warm greenfield profile** | UX-SPEC "Design-system posture": the shipped app *is* glassmorphism, *does* use drop shadows, and is violet rather than earthy. Applying the greenfield profile would restyle ~19 KB of working CSS and ~29 KB of markup to gain nothing that was asked for, in an increment whose charter forbids a rewrite. The greenfield profile is **held in abeyance for this codebase**, not overridden. If Nic later wants the move, it is its own project with its own charter. |
| **Migrating the app to a true 4px spacing rhythm; rounding the half-pixel type sizes** | UX-SPEC §6.1 D7 and D8. Both are whole-app visible changes needing Nic's eye. `--space-card: 18px` and `--space-gutter: 22px` are frozen as named legacy so nothing moves. Recorded so they are not rediscovered as bugs. |
| **A light theme / `prefers-color-scheme`** | UX-SPEC §6: there is exactly one theme and it is dark. A light variant of a photo-judging tool would be actively harmful — a bright surround shifts perceived tone and colour, which is the thing being judged. |
| **A pipeline ribbon in Video mode** | UX-SPEC open question 9: video is out of scope for this increment, and a ribbon there would imply a contract the video path does not honour. |
| **exiftool, or any new binary** | The C2PA manifest carries `digitalSourceType` natively and the sidecar carries the human-readable copy. ffmpeg cannot reliably write XMP to PNG/TIFF, and adding a binary to work around that buys nothing. |
| **Telemetry, analytics, crash reporting** | ARCHITECTURE §G: it would convert a domestic-affairs use under NZ Privacy Act s 27 into something that needs an actual privacy statement. `enhancer.log` is the only log; local, append-only, user-deletable. |
| **NR-IQA (TOPIQ / MUSIQ / CLIP-IQA) as an accept/reject gate** | CHARTER "Metrics discipline": every NR metric is trained on human opinions of photographs and pays for sharpness and texture density, so it **cannot detect hallucination — it rewards it**. Per-stage regression guard only. Never an optimisation target. |
| **Dust, scratch and crease removal** | Not in this tier and nothing in the app does it. The UI says so in words (UX-SPEC §7.2, second footnote) rather than leaving the user to discover it. |
| **Removing `--debug` devtools from the frozen build** | `webview.start(debug="--debug" in sys.argv)` works in the frozen build: `CometEnhancer.exe --debug` opens devtools and full JS access to all 24 `Api` methods. For a solo developer's own tool this is the right trade — **recorded as a deliberate decision** (`SECURITY-AUDIT.md` WV-2), because it is the difference between "no attacker path to page JS" and "no attacker path to page JS unless they can add an argument to a shortcut". |
| **Making `_image_mp_guard` RAM-aware in v0.12.0** | The RAM constants are cosmetic in the code they target (see §2 M6): `ram_gb` is computed inside the refusal branch and used only in the error string. Making the guard compare against measured free RAM is a real change with a real failure direction — too conservative is a capability regression, and this guard already once refused renders for a fear that was measured false. **Deliberately deferred with the formula shape corrected**, rather than half-built. |
| **A local-only `source.path_hint` field in the sidecar** | Considered as the compromise resolution of PR-1 / RT-2 A-7, and **rejected**. The sidecar is the artefact most likely to be shared alongside the image; a path field in it re-opens exactly the leak class this project has been bitten by. SHA-256 resolution is strictly better UX regardless — it survives the user moving the archive. If a local path index is ever genuinely wanted, it belongs in `%APPDATA%\CometEnhancer\` keyed by output SHA-256, where it never travels with the image. |

---

## §8 RED-TEAM RESOLUTIONS

Three red-team leaves filed findings against this plan on 1 August 2026: `analysis/redteam/RT-1-security-absorption.md` (security absorption), `RT-2-architecture.md` (architecture and correctness), `RT-3-premise.md` (premise, product and delivery risk). **Every finding id from all three appears below with one of three dispositions — applied, open decision, or rejected with reason. Nothing is dropped silently.**

The governing rule of the resolution pass: **the artefact changing, and a check proving it stayed changed, is the gate.** A finding recorded only in an appendix is not applied. So "APPLIED" below always names the milestone body that now carries the fix and the check id that goes red if it is reverted.

`checks.json`: **76 → 125** (2 removed, 51 added). `security`-tagged checks: **2 → 26**. `SECURITY-AUDIT.md` is now a binding input at `:4`.

---

### 8.1 RT-1 — security absorption (`SECURITY-AUDIT.md`'s 25 findings)

| id | Sev | Disposition | Where it landed | Check(s) that go red on revert |
|---|---|---|---|---|
| **SC-1** — `PINS` dict, `tools/pin.py`, `_download(expect_sha256=)`, hash-verify in the read loop | Critical | **APPLIED** | §2 **M0-C** deliverables 1–3, 5. `BUILD-PLAN:207` (M3's fetch fallback) amended from "*a new caller of `_resolve_asset`*" to "*a new `PINS` entry plus the pinned `_download`*". Amends `ARCHITECTURE.md` (pinning/fetch design, which it did not have). | `supply-pins-complete`, `supply-no-floating-resolution` |
| **SC-2** — hash-pin `7zr.exe`; drop `.cmd`/`.bat`; restrict `DATA_DIR/bin` | Critical | **APPLIED** | §2 M0-C deliverable 6 | `supply-7zr-pinned`, `toolpath-no-batch-extensions` |
| **SC-3** — https-only redirect handler + terminal-host allowlist | Critical→Major | **APPLIED** | §2 M0-C deliverable 5 | `supply-https-only` |
| **SC-4 / LI-3** — HF commit-SHA-pinned URL; LFS SHA-256 into `stages[].model_sha256` | Major | **APPLIED** | §2 **M5** exit condition; `resrgan-model-entry-complete` no longer settles for a "HEAD-verified size" | `model-assets-commit-pinned`, `resrgan-model-entry-complete --require-sha256` |
| **SC-5** — reject models carrying `external_data` | Major | **APPLIED** | §2 M0-C deliverable 8 (run on the DDColor session B1 already creates) | `onnx-no-external-data` |
| **SC-6** — `.part`→`os.replace` at all five download sites | Minor | **APPLIED** | §2 M0-C deliverable 4 — as *work*, not as "existing machinery being reused" | folded into `supply-pins-complete` |
| **PR-1** — sidecar stores `filename`+`sha256` only; "Load the original" resolves by SHA-256 | **Critical** | **APPLIED — resolved decisively for privacy** | §3.3 (the contradictory clause rewritten), §2 M7 (the amendment paragraph), `UX-SPEC.md:158`, `:487`, `:892` all edited. The `path_hint` compromise was considered and **rejected** — see §7's table. | `sidecar-resolves-original-by-hash`, `uxspec-flow-e-amended`, `sidecar-no-absolute-paths` — **now jointly satisfiable** |
| **PR-2** — `model_file` basename-only; `engine.*` extracted versions not raw banners | Major | **APPLIED** | §2 M7 schema block, constraints *in* the schema. Amends `ARCHITECTURE.md` §D `:270-286`. | `sidecar-no-absolute-paths --assert-basename-only --assert-version-extracted` |
| **PR-3** — assert EXIF/GPS absence so `-map_metadata` cannot be added silently | Major | **APPLIED** | §2 M7, third privacy-constraints bullet | `prov-no-exif-passthrough` |
| **PR-4** — key generation, `%APPDATA%\CometEnhancer\c2pa\`, current-user ACL, 10-yr validity, `.gitignore` + gitleaks, cert fingerprint in sidecar | Major | **APPLIED** | §2 M7 (`signing_cert_sha256` added to the schema). Amends `ARCHITECTURE.md` §D. | `prov-key-not-in-tree`, `prov-key-per-install` |
| **PR-5** — the two copy strings; amend `UX-SPEC.md` §7.9 | Major | **APPLIED — moved from M7 to M9** | §2 **M9** (M7 writes no copy and could not discharge it). `UX-SPEC.md:951`, `:955` edited; `ARCHITECTURE.md` §D amended to state the fingerprint and the words required. | `prov-untrusted-copy-present` |
| **PR-6** — apply PR-1/PR-2 to the `c2pa` `Builder`; audit emitted manifest bytes | Minor | **APPLIED** | §2 M7 order of operations, manifest-dump step named | `prov-manifest-bytes-audited` |
| **AR-1** — staging dir + filename allowlist on extraction | Major | **APPLIED** | §2 M0-C deliverable 7 | `extract-allowlist` |
| **AR-3** — pin the three PyPI wheel versions + `digests.sha256` | Minor | **APPLIED** | §2 M0-C deliverable 7, second half | `extract-allowlist`, `supply-pins-complete` |
| **CMD-1** — drop `cmd /c`; two `Popen`s; retire `taskkill /F /T` | Major | **APPLIED** | §2 **M6**, the milestone that already opens `run_streaming` — deferring means opening it twice | `no-shell-pipeline`, `cancel-terminates-without-taskkill` |
| **CMD-2** — reject UNC at ingest with a `RefusalCard` entry | Major | **APPLIED** | Guard in §2 M6; refusal **R-7 — network location** in §2 M8 | `ingest-rejects-hostile-paths`, `ui-refusal-offers-resolve-to-controls` |
| **CMD-3** — absolute `%SystemRoot%` paths for `explorer`/`taskkill` | Minor | **APPLIED** | §2 M6, same bullet as CMD-2 | `subprocess-absolute-system-paths` |
| **CMD-4** — `open_file` / `os.startfile` (folded into WV-1) | Minor | **APPLIED** | §2 M9 (a) | `webview-open-file-guarded` |
| **WV-1** — `open_file` allowlist; CSP meta; defensive sidecar parsing | Major | **APPLIED** | §2 M9, three lettered fixes | `webview-open-file-guarded`, `webview-no-remote-content`, `sidecar-read-is-defensive` |
| **WV-2** — record the `--debug` devtools decision | Minor | **APPLIED** | §7's "deliberately does not do" table — a recorded decision, which is what the finding asked for | none (a recorded decision, not a guarded pattern) |
| **BL-1** — signing decision (Trusted Signing) or published installer SHA-256 | Major | **APPLIED — decision made, not deferred** | §2 M11: *unsigned and unhashed is the only unacceptable state, and "decide later" resolves to it* | `release-installer-attested` |
| **BL-2** — `--selftest` in `app.py` wired into `build.ps1` **at M0**; `$LASTEXITCODE` on the pip call | Major | **APPLIED** | §2 M0-C deliverable 9; `c2pa-collect-binaries-present` retagged `milestone:M0` | `build-frozen-selftest`, `build-pip-step-checks-exitcode` |
| **BL-3** — one authoritative version source | Minor | **ALREADY ABSORBED** | §2 M11 | `version-sync` |
| **LI-1** — delete `2xLiveActionV1_SPAN` | Critical | **ALREADY ABSORBED** | §2 M1 (moved earlier than the audit asked). **Amended**: its product cost is now named — see RT-3 J6 below. | `licence-liveaction-removed`, `licence-no-nc-model-ids` |
| **LI-2** — assert `vsmlrt`/`vapoursynth` not host-importable; no `vs*.dll` in the installer payload | Major | **APPLIED** | §2 M7, the GPL-boundary paragraph, placed where the temptation is created | `lic-gpl-process-boundary` |

**RT-1's own ranked findings and its 15 diff-ready remediations.** RT-1.1 → PR-1. RT-1.2 → SC-1. RT-1.3 → SC-2. RT-1.4 → PR-4. RT-1.5 → CMD-1. RT-1.6 → CMD-2. RT-1.7 → PR-5. RT-1.8 → PR-3. RT-1.9 → WV-1. RT-1.10 → LI-2. RT-1.11 → SC-3/SC-5/AR-1/BL-1. RT-1.12 → SC-6/AR-3/CMD-3/CMD-4/WV-2. RT-1.13 → PR-6. RT-1.14 → BL-2. **All fourteen applied.** Remediations **R-1 through R-15: all fifteen applied**, each into the milestone body RT-1 §7 named, with the `checks.json` objects it supplied. RT-1's three structural facts are also addressed: Fact 1 and Fact 2 by adding `SECURITY-AUDIT.md` to the binding inputs at `:4` and citing finding ids throughout §2; Fact 3 by the 51 new checks, 24 of which are RT-1's. **All 13 of the check ids RT-1 named as absent now exist**: `supply-pins-complete`, `supply-no-floating-resolution`, `supply-https-only`, `onnx-no-external-data`, `extract-allowlist`, `no-shell-pipeline`, `ingest-rejects-hostile-paths`, `prov-no-exif-passthrough`, `prov-key-not-in-tree`, `prov-untrusted-copy-present`, `webview-no-remote-content`, `webview-open-file-guarded`, `lic-gpl-process-boundary`.

**The six cross-artefact amendments RT-1 §5 found unmade — five are now made.** `ARCHITECTURE.md`: pinning/fetch design (SC-1), §D cert fingerprint + basename-only + custody (PR-4/PR-2), GPL boundary as a constraint (LI-2). `UX-SPEC.md`: §1 Flow E `:158`, §4.6 R-6 `:487`, §7.6 R-6 row `:892` (PR-1), §7.9 `:951`/`:955` (PR-5). **The sixth cannot be made from here:** `build.ps1` is **not in this repository** — it exists only as read-only staged source at `/mnt/user-data/uploads/…`. BL-2's requirements are therefore captured as M0-C deliverable 9 plus two checks that will fail against the unamended file, which is the correct shape when the artefact is out of reach.

---

### 8.2 RT-2 — architecture and correctness

| id | Sev | Disposition | Where it landed | Check(s) |
|---|---|---|---|---|
| **C-1** — the "16-bit master" is 8-bit for every 8-bit source; `_image_out_args`/`_image_is_deep` omitted from M6's file list | **Critical** | **APPLIED** | §2 M6, `_forceDeep` override at `:1965`, Pass A only; both functions added to M6's file list | `master-depth-independent-of-source` |
| **C-2** — `master-roundtrip-bitexact --require inf` is unsatisfiable at 16 bits, and its failure branch abandons the accepted architecture | **Critical** | **APPLIED** | §2 M6; the unsatisfiable check **removed** and replaced by a bounded-error check plus a preserved 8-bit exactness check; M6's failure-branch trigger restated in the new terms; amends `ARCHITECTURE.md` §H Option 3's "lossless 16-bit RGB" prose | `master-roundtrip-bounded-16bit`, `master-roundtrip-bitexact-8bit` |
| **C-3** — BestSource opening a TIFF is unprobed; if it cannot, Option 3 is void ~28 h downstream | **Critical** | **APPLIED (probe) + OPEN DECISION (red branch)** | Promoted into **M0 as probe B6** with an explicit red branch. **The red branch is OD-2** at the top of this file — the format of the accepted architecture's master artefact is not the plan's to change. | `probe-bestsource-opens-16bit-tiff` |
| **C-4** — EXIF rotation fires **zero** times; suppression specified, injection not | **Critical** | **APPLIED** | §2 M6, `_forceRotation` consumed at `:1911`; the weak `exif-rotation-applied-once` **removed** (it passes on zero) | `exif-rotation-applied-exactly-once-end-to-end` |
| **A-1** — the `1e-8 max` NaN guard is a no-op on the wrong operand | Major | **APPLIED** | §2 M5 trap 1, rewritten with the corrected RPN; amends `ARCHITECTURE.md` §A.2 | `colour-cbrt-operand-is-clamped`, `colour-chain-survives-negative-ylin` |
| **A-2** — `colour-no-nan-planes` cannot detect NaN | Major | **APPLIED** | §2 M5 trap 1b; the check's claim and cmd **replaced** with a NaN-mask test (`x x != 1 0 ?`) | `colour-no-nan-planes` (rewritten) |
| **A-3** — R5 enforced by a widget five milestones after the engine can violate it; `import_profiles` is an unvalidated `profs.update()` | Major | **APPLIED — moved to M3** | §2 M3, a `RuntimeError` in `render_image` where all routes converge; §2 M8 restated as the UI half only | `r5-one-stage2-model-enforced-in-engine`, `r5-no-two-generative-slots-in-emitted-vpy` |
| **A-4** — `_image_looks_flat` gated on `model != "off"`, so Pass A has no backstop | Major | **APPLIED** | §2 M3, the `any_model` condition; amends `ARCHITECTURE.md` §B.6, which claimed a backstop that does not exist | `flat-backstop-covers-all-model-stages` |
| **A-5** — `resize.Bilinear` ≠ `cv2.resize` on a downscale; the comment claims equivalence | Major | **APPLIED** | §2 M5 trap 6; comment corrected, recorded in `synthesis.notes`, and the ground truth is generated from the `.vpy`'s own plane | `colour-groundtruth-isolates-resampler` |
| **A-6** — the `ab` clips need `_Matrix`/`_ColorRange` stripped and both ends of the resize pinned | Major | **APPLIED** | §2 M5 trap 5, with `RemoveFrameProps` + `range_in_s`/`range_s` | `colour-ab-props-stripped-and-range-pinned`, `colour-ab-upsample-preserves-signed-values` |
| **A-7** — `ui-refusal-offers-resolve-to-controls` and `sidecar-no-absolute-paths` mutually exclusive | Major | **APPLIED via PR-1; A-7's own `path_hint` fix REJECTED** | The contradiction is resolved, but **for privacy, not by compromise**. RT-2's proposed `source.path_hint` would keep a path in the artefact most likely to be shared; rejected and recorded in §7's table. The two checks are now jointly satisfiable. | `sidecar-resolves-original-by-hash`, `sidecar-no-absolute-paths` |
| **A-8** — RAM constants are cosmetic in the code they target, wrong in form, and block M6 anyway | Major | **APPLIED** | §2 M6: the guard is **declared cosmetic for v0.12.0**, B4 is no longer a hard M6 block, the `max(...)` form replaces the sum, and a RAM-aware guard is recorded in §7 as deliberately deferred with its failure direction named | `ram-model-uses-disjoint-peak-form`, `ram-guard-refuses-nothing-it-refused-before`, `ram-probe-sanity-vs-machine-total` |
| **A-9** — M0 under-costed ~3×; a prerequisite harness uncosted; "measured comparable" is an estimate of an estimate | Major | **APPLIED** | §6: **58 h → 75 h median, 62–105 h range**, M0 at 12 h + M0-C at 4 h; the float-plane extraction harness costed at 2–3 h as an M0 deliverable; basis item 1 reworded from "measured" to "assumed"; the omitted branches named | `float-plane-extraction-harness-exists` |
| **D-1** — M0's go/no-go probe requires an asset M1's licence gate may reject | Minor | **APPLIED** | §2 M0, the sequencing-hazard paragraph: an explicit "evaluation, not shipped" exception, recorded in `LICENCES.md` at M1 | `licence-tier1-manifest-complete` |
| **D-2** — `master-roundtrip-bitexact`'s claim is ill-posed for a JPEG source | Minor | **APPLIED** | Subsumed by C-2: the 8-bit check compares **master pixels → re-read pixels**, never camera-JPEG pixels | `master-roundtrip-bitexact-8bit` |
| **D-3** — `render_image` hard-codes the output suffix at `:1963` | Minor | **APPLIED** | §2 M6 minors (i); `_suffix` added to `opts`, `:1963` added to the file list | `pipeline-writes-declared-artefacts` |
| **D-4** — `_work_batch`'s per-item event carries a scalar `file` | Minor | **APPLIED** | §2 M6 minors (ii) | `batch-item-event-carries-all-artefacts` |
| **D-5** — master disk cost unmodelled; `packbits` is the wrong encoder default | Minor | **APPLIED** | §2 M6 minors (iii); `-compression_algo deflate` | `master-tiff-16bit --require-compression deflate` |
| **D-6** — citation drift, and **one materially wrong citation in M8** | Minor | **APPLIED (the wrong one) / RECORDED (the drift)** | §2 M8's justification for `ui-refusal-offers-resolve-to-controls` is corrected: `:1817-1820` is the VRAM comment, the guard's real text is `:1814-1815`, and the control it names **exists** (added 2026-07-18). The check survives as a permanent guard with an honest "this happened once" justification. The four drifted citations (`app.css:16`, `ai_deps.py:141`, `app.js:561`, `enhance_core.py:42`) are **recorded here rather than chased**, since §1 already warns the line index drifts and now carries an explicit 8-week expiry. | `ui-refusal-offers-resolve-to-controls` |

**RT-2 §0 (what is correct and must not be touched)** — no action required, and deliberately so: the L\* cancellation is exact to float epsilon, all five constants and the white point and the matrix check out, `matrix_s="170m"` genuinely is `cv2.COLOR_BGR2GRAY`, the `IMG_MP_GUARD` diagnosis is right, and R3 holds structurally in every resolution branch. **Recorded so the next reviewer does not re-litigate them.**

---

### 8.3 RT-3 — premise, product and delivery risk

| id | Sev | Disposition | Where it landed | Check(s) |
|---|---|---|---|---|
| **C1** — no check can fail on aesthetically bad colourisation; charter criterion 1 is ungated | **Critical** | **APPLIED** | **New milestone M5.5**, a hard dependency of M6: blinded forced-choice human judgement of the *colourisation*, reusing M0's harness, schema and judge, ~1 h dev. `CHARTER.md:15` amended to name the check id. | `colour-verdict-passed` |
| **C2** — the plan is round five; the hard block is unenforced and the friction diagnosis is measurably wrong | **Critical** | **APPLIED (enforcement) + OPEN DECISION (the diagnosis)** | The unenforced half is fixed: a gate check now reads §1's table and `.state.json` and exits non-zero if a milestone is claimed done while a predecessor is not. **The diagnosis half is OD-3** — `update.ps1` is 26–30 s, `CLAUDE.md` wrote "a plausible reason" as a hedge and §4.2 promoted it to a premise, and the real question (what makes the gate undeferrable when agent-hours are free and Nic-hours are scarce) is framed there with four options and not picked. | `milestone-dependency-graph-enforced` |
| **C3** — the headline feature is the charter's own non-primary artefact, built with a model that cannot take a hint | **Critical** | **OPEN DECISION** | **OD-1**, with the LaMa consistency attack stated in full, the ~20 h / 980 MB cost table, three options with consequences, and **the explicit note that no artefact records how many monochrome photos are in the archive — the one number that decides it.** Not picked here. | — |
| **J1** — 58 hobby hours is 3–5 months of calendar; measured context half-life is 5 weeks; no expiry | Major | **PARTLY APPLIED / PARTLY OPEN** | Applied: §1 now carries an **explicit 8-week line-number expiry** with a date, and `full-suite-green` requires a runlog recording the git SHA each check was green against, so **progress is bankable** rather than requiring one sitting. The calendar-on-the-charter and the reduce-to-PLAN-A recommendations are **OD-3 options (b) and (d)** — they are commitments only Nic can make. | `full-suite-green --require-git-sha` |
| **J2** — the footprint guardrail is unitless, underived, set to the answer; `ddcolor_paper_tiny` absent from every artefact | Major | **APPLIED** | Unit fixed to **1.1 GiB = 1,181,116,006 bytes** in `CHARTER.md:43`, in §2 M11 and in the check's own `cmd`, with the GB/GiB arithmetic shown. `ddcolor_paper_tiny` (~220 MB) added as an evaluated option in `ARCHITECTURE.md` §A and as **M0 probe B7**, with the four downstream consequences named. The "no second runtime" replacement constraint is recorded in §2 M11 as what a future charter revision should carry. | `footprint-delta-under-limit -MaxDeltaBytes 1181116006`, `probe-ddcolor-variants` |
| **J3** — abandonment valley: nothing installs M2→M11; **M5-without-M6 emits the charter-forbidden artefact**; M6 is the least atomic milestone | Major | **PARTLY APPLIED / PARTLY OPEN** | **Valley 2 applied** — the genuine defect: `_image_colourise_stage()` raises unless invoked through the orchestrator, and no `imgColourise` control exists in `index.html` until M8, so the colour engine cannot write a lone unlabelled unrecorded primary. **Valley 1 (ship at every boundary — v0.11.2 at M3, v0.11.3 at M6+M7) is OD-3-adjacent** and is a release-cadence commitment, recorded not imposed. **Valley 3 (split M6 into M6a/M6b) rejected for now** — M6's four contract changes are genuinely coupled through `render_photo_pipeline`'s opts, and splitting them creates a state where the ETA is silently wrong across a milestone boundary, which is the failure the split was meant to avoid. | `colour-unreachable-without-orchestrator` |
| **J4** — gate validity: undefined sampling frame; n=10 gives ~17 % false pass / ~35 % false fail; "one re-tune then stop" punishes the correct response | Major | **APPLIED** | §2 M0-A: the cohort is a required, closed-set, recorded field; the frame is recorded in the run manifest; **`gate-verdict-passed` rejects a `digital-original` cohort**; the operating characteristics are stated verbatim rather than implied away; **re-sample and re-tune are separated** and recorded as `run_kind`, with pooling to n=20 named as the cheapest accuracy improvement in the plan. | `gate-verdict-cohort-recorded`, `gate-verdict-passed --reject-cohort digital-original` |
| **J5** — the sixth gating unknown (co-resident VRAM for a 980 MB fp32 graph plus the upscaler on 12 GB) is not probed and fails ~25 h in | Major | **APPLIED** | **M0 probe B8**, ~20 minutes of work extending B1, on an idle card per the project's own rule | `probe-colourise-upscale-coresident-vram` |
| **J6** — M1 removes the app's only live-action *video* upscaler for a licence that permits Nic's actual use | Major | **APPLIED as RT-3 itself prescribed** | §2 M1 now names the product regression explicitly, states the three options (remove / quarantine-with-expiry / sequence), notes that the exposure is real only under public distribution or client use — neither of which has a date anywhere in the artefacts — and adds the release-note line. **The charter's choice (a) still stands and this plan still executes it**; what was defective was executing it silently inside a milestone called "licence quarantine". The (a)/(b)/(c) choice remains Nic's and is cross-referenced here rather than added to the three OPEN DECISIONS, which the resolution brief fixed at three. | `licence-liveaction-removed` |
| **m1** — M10 (5 h) rebuilds in-app what M0's harness already does, for an action policy caps at two uses | Minor | **RECORDED / partly OD-3** | The one genuinely load-bearing part of M10 — UX-SPEC Flow A's launch-time verdict lock, the lock line and the permanent "not done" badge — is **the strongest anti-deferral mechanism in the whole design and is currently scheduled eleventh, after everything it was meant to gate**. Moving that narrow behaviour to M2 at ~1 h is **OD-3 option (c)**. Cutting the other 4 h of M10 is a scope call, noted in §6's table, not taken here. | — |
| **m2** — the C2PA half of M7 has no reader | Minor | **REJECTED (as a cut), with reason** | The recommendation was to ship the sidecar + IPTC and defer C2PA embedding. It is a reasonable trade, but M7's C2PA half now carries PR-4's key custody, PR-6's manifest audit and LI-2's boundary assertion — **three security findings whose fixes are cheaper to build once than to retrofit** — and `c2pa-failure-keeps-image` already makes embedding non-fatal. Deferring it would defer the controls with it. Recorded so the trade is visible: charter criterion 3 is satisfied by the sidecar alone either way. | `c2pa-failure-keeps-image`, `prov-key-per-install`, `prov-manifest-bytes-audited` |
| **m3** — the advertised v0.11.1 escape hatch has an unnamed release dependency | Minor | **APPLIED** | §2 M0's failure branch now names and costs **M11-lite at 1.0 h** with its three checks | `version-sync`, `build-exits-zero-with-stderr-redirected`, `licence-no-nc-model-ids` |
| **m4** — criterion 1 says "in the installed app"; exactly 1 of 76 checks ran at `rung:installed` | Minor | **APPLIED** | §2 M11, one ~30-minute end-to-end check against the installed exe. `rung:installed` is now 3 of 125. | `installed-end-to-end-artefacts` |

**RT-3's "what is genuinely well judged" list** — ten items, no action required. The pipeline contract preceding the models, the NR-IQA metrics discipline, the `tile_kw` correctness argument, the licence sequencing, the red-first requirement on `batch-list-renders-no-throw`, the seeded-folder-draw that solved the gate's two-month-old input problem, the verified M1/M2 independence, the `ColourisePanel`'s honesty, the refusal-vs-error distinction, and the two golden-artefact checks. **Recorded so a future pass does not "improve" them.**

---

### 8.4 Tally

| | RT-1 | RT-2 | RT-3 | Total |
|---|---:|---:|---:|---:|
| **Applied** | 25 of 25 | 19 of 20 | 8 of 13 | **52** |
| **Applied in part, remainder an open decision** | 0 | 1 (C-3) | 3 (C2, J1, J3) | **4** |
| **Open decision, not applied** | 0 | 0 | 1 (C3) | **1** |
| **Rejected with reason** | 0 | 1 (A-7's `path_hint` variant, superseded by PR-1) | 1 (m2) | **2** |
| **Recorded, no action (correct-as-is or scope call)** | RT-1 §5's `build.ps1` amendment (artefact out of repo) | §0's seven held items · D-6's four drifted citations | m1's 4 h scope call · the "well judged" ten | — |

Three findings are the **OPEN DECISIONS FOR NIC** at the top of this file: **OD-1** (RT-3 C3), **OD-2** (RT-2 C-3's red branch), **OD-3** (RT-3 C2). None of them is picked here, and each states the consequence of not choosing.
