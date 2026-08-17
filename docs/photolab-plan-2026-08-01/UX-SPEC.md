# UX-SPEC — Comet Enhancer "PhotoLab" increment

**Date:** 1 August 2026 · **Mode:** Plan-only · **Owner:** Nic Keating (sole user and developer)
**Against:** `CHARTER.md` (pipeline contract R1–R5, metrics discipline) and the shipped UI at `ui/app.css`, `ui/index.html`, `ui/app.js` @ v0.11.0
**Shell:** pywebview + WebView2 (Chromium/Edge, Windows only), window ~1120×740, two-pane grid `minmax(380px, 46%) / minmax(0, 1fr)`

---

## Design-system posture (read before §6)

This is **not** greenfield. Comet Enhancer has a shipped visual language — "liquid glass v2": a near-black violet base (`#0c0a14`), translucent white surfaces over an ambient radial glow, 22px backdrop blur, specular top edges, 16/10px radii, a violet accent (`#7c6bf6`), Inter/Segoe UI at 14px, Consolas for numerics. That language is coherent, it is Nic's, and every screen in this spec inherits it.

Nic's standing greenfield profile — warm `#161310` base, Fraunces display serif, earthy ink/ember/clay, no glassmorphism, no drop shadows, noise grain, asymmetric grids, strict 4px rhythm — is the correct default for a **new** application and is the wrong instruction here. Applying it would mean restyling roughly 19 KB of working CSS and 29 KB of markup to gain nothing the user asked for, in an increment whose charter explicitly forbids a rewrite (§0.4) and whose primary risk is a deferred validation gate, not an unfashionable palette. The two profiles genuinely conflict — the shipped app *is* glassmorphism, *does* use drop shadows, and is violet rather than earthy — and the resolution is that the greenfield profile is held in abeyance for this codebase, not overridden by it. If Nic later wants Comet Enhancer moved onto the warm profile, that is its own project with its own charter, and §6's Token debt subsection is the list of things that would have to be named before such a move is even costable.

What the greenfield profile *does* carry into this spec, because they are craft rules rather than style choices: **no emoji anywhere** (in the spec, in the UI, in copy, in log lines), **a 4px rhythm for anything new**, and **NZ English throughout**.

---

## §1 User flows

### Vocabulary used throughout

| Term | Meaning in this app |
|---|---|
| **Preservation master** | The source file on disk. Never written to, never moved. Identified in every record by SHA-256. |
| **Restoration** | The mono (or single-toned) output. Deterministic repair plus enlargement. **The primary artefact.** |
| **Colour interpretation** | The DDColor derivative. A separate file, always secondary, always labelled. |
| **Provenance record** | Sidecar JSON + embedded C2PA manifest + IPTC `digitalSourceType`, one set per output artefact. |
| **Refusal** | A stage declining to run because the input is outside its declared envelope (R4). Not an error. |
| **The check** | The Milestone 0 blinded validation gate. |

---

### Flow A — First run after installing the PhotoLab increment (the gate)

```
Launch
  │
  ├─ verdict file present and current?  ── yes ──> normal Images mode, everything unlocked
  │
  no
  │
  ▼
App opens on mode = Check (third pill in the mode toggle; Video and Images still selectable)
  │  Check screen states the cost up front: "About 4 minutes of GPU time,
  │  then about 2 minutes of your attention."
  ▼
[Pick a folder of family photos]                      ← the ONLY thing Nic supplies
  │
  ▼
App draws 10 at random (seeded, seed recorded), shows the 10 filenames,
offers [Reshuffle] and [Swap one out]
  │
  ▼
[Prepare the pairs]  ──> restores all 10 in the background (progress + honest ETA,
  │                      Cancel available, results cached to a run folder)
  │                      Nic can walk away. Completion is announced in the status bar.
  ▼
Judging: 10 screens, single column, no labels, no filenames, no model names
  │  Left/Right images, randomised, 1:1 detail by default
  │  ← = left is better · → = right is better · Backspace = undo the last one
  │  optional [I wasn't sure] checkbox after answering (recorded, does not change the count)
  ▼
Verdict screen
  │  "7 of 10 preferred the restored version. The check is PASSED."
  │  Writes photolab-validation-<ISO8601>.json  +  .md beside it
  │  [Open the verdict] [Show in folder] [See the 10 pairs]
  ▼
Locked sections in Images mode unlock. The Check pill badge changes to "passed 7/10 · 1 Aug".
```

**Fallbacks.** Folder has fewer than 10 readable images → refusal (not error), offering *Pick a different folder* and *Run the check on the N I have* with the reduced denominator recorded in the verdict and the threshold scaled. Cancel mid-preparation → nothing is written, the run folder is deleted, the gate stays locked, and the status bar says so plainly. Cancel mid-judging → a partial verdict file is written with `verdict: "abandoned"` and the count reached, so the deferral is itself on the record.

**Why this shape.** The gate has been deferred four times. Each deferral was a cost decision made against an unknown cost. So the flow (a) states the cost in minutes before anything starts, (b) reduces Nic's contribution to one folder pick plus ten keystrokes, (c) does the expensive part unattended, and (d) leaves a permanent, calm, one-glance status in the mode toggle rather than a dialog to dismiss. Skipping is still possible — Video mode and the existing Images upscale path are untouched — but skipping now costs a visible badge that says "not done", and doing it costs six minutes.

---

### Flow B — Restore one monochrome family photo (the main flow)

```
Images mode
  ▼
Drop a photo / [Browse…]           ← unchanged from v0.11.0
  ▼
Source card: preview, dimensions, MP, file size
Pipeline ribbon appears at the top of the right pane:
   Ingest · Repair · Tone · Colour · Enlarge · Finish · Provenance
   (stages that will actually run are lit; the rest are dimmed)
  ▼
Right pane, in pipeline order:
   1 · Repair damage      [ Damage repair ▾ ]           ← one select, replaces "Neural repair (DPIR)"
   2 · Add colour         [ ] Colourise (interpretation) + era note
   3 · Enlarge            [ Upscale model ▾ ] [ Target resolution ▾ ]   ← existing controls
   4 · Output & files     [ Format ▾ ] [ Size limit ▾ ] [ folder ]      ← existing controls
  ▼
Plan line on the Enhance card names every file that will be written:
   "→ Nana-1932 [restored].png  ·  Nana-1932 [restored-colour].png  ·  2 sidecars"
  ▼
Pre-flight envelope check on every enabled stage
  ├─ any stage outside its envelope ──> REFUSAL card, in place, above [Enhance image]
  │                                     with 1–3 real offers. Enhance stays enabled
  │                                     for the stages that did pass, relabelled.
  ▼
[Enhance image]  (Esc cancels)
  ▼
Progress card: phase per stage, not one bar — "2 of 6 · Repair (SCUNet)"
  ▼
Result card
   Compare:  [ Orig · Mono ] [ Mono · Colour ] [ Orig · Colour ]      ← default: Orig · Mono
   Zoom:     [ Fit ] [ 1:1 detail ]                                    ← unchanged behaviour
   Wipe slider, legend
   Artefacts written:
     ● Nana-1932 [restored].png        Restoration — primary        18.4 MB  [Open] [Folder] [Provenance]
     ● Nana-1932 [restored-colour].png Colour — interpretation      19.1 MB  [Open] [Folder] [Provenance]
```

**Completion.** Success is: the mono restoration exists, the colour interpretation exists beside it, both carry a provenance record, and Nic has looked at the 1:1 detail view. The status bar says so in one sentence and nothing modal appears.

**Fallback.** Engine error mid-run → error state (red, status bar, log link), partial files removed, source untouched. Refusal mid-run (a measurement that needed a decode) → the run stops cleanly, the refusal card appears in the result position, and any stages that completed before it are still written and still get a provenance record marked `partial`.

---

### Flow C — Batch a folder

Unchanged in shape from v0.11.0 (scan → list → projection → two-step arm → sequential run → summary). Four additions:

1. The projection doubles the **file count** when Colourise is on and says so: "94 files from 47 photos."
2. Per-item outcomes gain a third category. Today: done / failed. Now: **done / refused / failed**, with distinct row markers and separate counts in the summary. A refusal is not a failure and must not read as one.
3. The summary gains one line: "Provenance written for 47 of 47." — or, if any embed failed, "45 of 47 — 2 have a sidecar but no embedded manifest (see Log)."
4. If the check has not been passed, the batch card's Colourise and heavy-repair options are locked with the same calm lock line used in single-image mode.

---

### Flow D — Inspect what was done to an image (provenance)

```
Result card artefact row ─ [Provenance] ──> Provenance drawer slides over the LEFT pane
                                              (Esc closes; focus is trapped and restored)
Drawer, top to bottom:
  Filename + role badge
  Synthetic pixels — TWO rows, not one number:
     Luma    0%   the original scan's brightness is untouched
     Chroma  100% every colour in this file was invented
     Overall 68%  8.1 MP of the 130 MP output carry scan information
  Stages actually run — ordered list, one row each:
     model name, short hash, key parameters; skipped stages greyed with the reason
  Source — filename, SHA-256 (truncated, [Copy]), dimensions, size, era assertion
  Written — three state rows: sidecar JSON · C2PA manifest · IPTC digitalSourceType
  [Open sidecar JSON] [Copy summary] [Show in folder]
```

Nowhere else does provenance interrupt. There is no toast, no confirmation, no checkbox to opt in. The only ambient signal is a 7px dot on each artefact row (the existing `.env-dot` component) whose title states the record's completeness.

---

### Flow E — Re-open a previously restored file

Nic drags a `[restored].png` back into the window. The app reads its sidecar, recognises it as its own output, and **refuses** (R2: no two generative passes in series over the same pixels). The refusal offers *Load the original this came from* — a real button, because the sidecar holds the original's SHA-256 — and, if no file matching that hash can be found, says so rather than offering a button that will fail.

**Amended by BUILD-PLAN M7 (`SECURITY-AUDIT.md` PR-1).** The sidecar stores **`source.filename` and `source.sha256` only, and no path-valued field of any kind** — `ARCHITECTURE.md:274-275` and §G4 forbid the source path, the machine name, the username and `outDir`, because the manifest is embedded in the delivered file and travels with it, and because the sidecar sits beside the artefact most likely to be shared. The button's lookup is therefore **by content hash**: search (a) the sidecar's own directory and (b) the `recent` list in `settings.json` for a file whose SHA-256 equals `source.sha256`. That is strictly better UX than a stored path anyway — **it survives the user moving or copying the archive, which an absolute path does not.** The previous wording made this line and `sidecar-no-absolute-paths` mutually unsatisfiable; whichever was built second would have been weakened to make the suite green. → `sidecar-resolves-original-by-hash`, `uxspec-flow-e-amended`.

---

## §2 Screen map

Comet Enhancer is a single window with modal-free mode switching. "Screen" below means a distinct view state, not a route.

| # | Screen / view | Purpose | Primary action | Key elements | Connects to |
|---|---|---|---|---|---|
| **S1** | **Video mode** | Unchanged from v0.11.0. | Full render | Presets, profiles, Output/Clean-up/AI/Restore/HDR/Advanced accordions | S2, S3 via mode toggle |
| **S2** | **Images mode — empty** | Accept a photo, a scan or a folder. | Drop or Browse | Drop zone, Browse, Browse folder, mode toggle, pipeline ribbon (all dim) | S3, S4 |
| **S3** | **Images mode — one photo loaded** | Choose the pipeline and run it. | Enhance image | Source card + preview, pipeline ribbon, four ordered option sections, plan line, Enhance | S5, S6, S8 |
| **S4** | **Images mode — folder loaded** | Queue a folder. | Enhance all | Folder card, batch list, projection, out-dir, two-step arm | S7, S8 |
| **S5** | **Result — three-way compare** | Judge the output honestly. | Switch pair, switch zoom, drag the wipe | Pair seg, Fit/1:1 seg, wipe, legend, artefact list | S6, S3 |
| **S6** | **Provenance drawer** | Inspect exactly what was done. | Read; open the sidecar | Synthetic-pixel breakdown, stage list, source identity, written-record states | S5 (returns) |
| **S7** | **Batch summary** | Account for every file. | Open output folder | Counts (done / refused / failed), elapsed, per-file reasons, provenance count | S4 |
| **S8** | **Refusal** | Decline out-of-envelope input and offer something real. | Take one of the offers | Refused badge, plain reason, envelope in numbers, 1–3 offer buttons | back to S3 / S4 |
| **C1** | **Check — intro** | State the cost and get a folder. | Pick a folder | Cost sentence, what happens, [Pick a folder of family photos] | C2 |
| **C2** | **Check — selection** | Confirm the 10. | Prepare the pairs | 10 filenames + thumbnails, seed, [Reshuffle], [Swap one out] | C3 |
| **C3** | **Check — preparing** | Do the expensive part unattended. | Wait, or Cancel | Progress, honest ETA, current file, Cancel | C4 |
| **C4** | **Check — judging** | Record 10 forced choices, blinded. | Choose left or right | Two unlabelled images, counter, zoom toggle, undo, "I wasn't sure" | C5 |
| **C5** | **Check — verdict** | Produce the artefact that unlocks the gate. | Open the verdict | Result sentence, pass/fail, file path, [See the 10 pairs] | S3 |

**Layout constraint honoured throughout.** S1–S8 keep the two-pane grid: source, preview, progress and results on the left; controls, options and the pipeline ribbon on the right. C1–C5 collapse to a single column by setting `main { grid-template-columns: minmax(0, 1fr) }` — the exact rule the existing `@media (max-width: 1020px)` breakpoint already uses, so it is a class toggle rather than new layout code.

---

## §3 Component breakdown

### 3.1 Existing components reused unchanged

`.card`, `.section` (`<details>` accordion), `.badge` / `.badge.ok` / `.badge.warn`, `.primary` / `.primary.alt` / `.danger` / `.link-btn`, `.seg` / `.seg-btn`, `.mode-toggle` / `.mode-btn`, `.status-bar` (+ `.error` / `.success` / `.warn`), `.progress-track` / `.progress-fill`, `.batch-list` / `.batch-row`, `.batch-summary`, `.compare-wrap` / `.compare-clip` / `.compare-handle`, `.drop-zone`, `.grid2`, `label.check`, `.hint`, `.mono`, `.env-dot`.

Everything new below is built from these where possible.

---

### 3.2 `PipelineRibbon` — new

**Purpose.** Make the pipeline contract visible. This is the single component that answers "why is colour before enlarge?" without a paragraph of text.

Seven chips in fixed order, at the top of the right pane in Images mode: `Ingest · Repair · Tone · Colour · Enlarge · Finish · Provenance`. Each is a `<button>` that opens and scrolls to its section. `Ingest` and `Provenance` are informational (they open the provenance explainer and are otherwise always-on).

| State | Appearance (tokens) |
|---|---|
| Will run | `background: var(--accent-soft)`, `color: var(--color-text)`, `box-shadow: inset 0 0 0 1px var(--color-accent)` |
| Off | `background: transparent`, `color: var(--color-text-tertiary)`, `border: 1px solid var(--color-border-glass)` |
| Refused | `color: var(--color-warn)`, `border-color: var(--color-warn)`, prefix glyph `⊘` + visually-hidden text "refused" |
| Always on | `color: var(--color-text-secondary)`, dotted 1px border |
| Hover | `border-color: var(--color-accent)` |
| Focus | `--focus-ring` outline, 2px, offset 2px |

**Accessibility.** `<ul role="list">` of `<li><button aria-expanded="false" aria-controls="sec-repair">`. Each chip's state is carried in visually-hidden text ("will run" / "off" / "refused"), never by colour alone. The ribbon is not a tablist and must not claim to be.

---

### 3.3 `DamageRepairSelect` — new, replaces `#opt-img-dpir`

**Purpose.** One control for stage 2. Merging DPIR, SwinIR and SCUNet into a single select is not a cosmetic tidy — it is R5 enforced by the widget. You physically cannot pick two models to decide the same perceptual attribute, because there is one value.

Label: **Damage repair** · sub-label: *removes what should not be there*

```
Off — leave the pixels as scanned
── Targeted (fixes one named fault) ─────────────────
JPEG blocking (DPIR)        the squares from an over-compressed file
Scanner and sensor noise (DPIR)   fine speckle across flat areas
Blocking and noise (DPIR)   both passes, about twice the time
── General (cleans everything at once) ───────────────
Soft all over (SwinIR)      blur, noise and compression together
Heavy or unknown damage (SCUNet)  a photo that has been through several rounds
```

Each option writes a description into an `aria-describedby` block below the select. Every description carries an explicit negative, because the shipped app has learned this lesson once already (`Custom ONNX (advanced — only if you've added one)` exists because a control read as a missing dependency):

- *"Does not remove dust, scratches or creases. Nothing in this app does — those need a brush in Krita AI Diffusion or IOPaint."*
- *"Does not enlarge. That is step 3."*
- *"Does not add or change colour. That is step 2."*
- *"Nothing to download — this ships in the AI pack."* / *"Fetched on first use, about 65 MB."*

**The sentence that separates repair from enlarge**, printed once under the section: *"Step 1 removes what should not be there. Step 3 invents pixels that were never there. Different risks, and they run in that order."*

States: default · hover · focus (`--focus-ring`) · disabled (when the AI pack is absent, with the existing gate card) · locked (check not passed, General group only) · refused (the select keeps its value; the refusal card appears below).

---

### 3.4 `ColourisePanel` — new

**Purpose.** Communicate, without a wall of text, four things that are all true at once: it is an interpretation; the mono stays primary; historically-determined colours will be wrong; pre-1930 film has a systematic red bias.

Structure — a section headed **2 · Add colour**, with a `.badge` reading `interpretive` (not `ok`, not `warn` — a fourth badge tone, see §6):

```
[ ] Colourise this photo   — writes a second, interpreted file

┌ three short rows, each one line of bold + one line of hint ────────────┐
│ It guesses.            No hints, no reference photo, no palette. You   │
│                        cannot tell it a colour. Same photo, same       │
│                        guess, every time.                             │
│ The mono stays.        Your restored black-and-white file is still     │
│                        the main one. Colour is saved beside it.        │
│ It gets history wrong. Uniforms, flags, badges, a dress someone        │
│                        remembers. Those are facts and it has none.     │
│                        Fix them by hand.                              │
└────────────────────────────────────────────────────────────────────────┘

Film era   [ Not sure ▾ ]
   Recorded in the sidecar and used to choose the warning below.
   It does not change what the colouriser does — nothing can.
```

**The era control is honest about being inert.** It is a metadata capture, not a parameter. Saying so in the control's own hint is the difference between a useful record and a placebo knob. When the value is *Before about 1930 (orthochromatic)* or *Not sure*, a fourth row appears in warn tone:

> **Early film could not see red.** On orthochromatic stock reds recorded as near-black. If there is a red dress in this photo it will almost certainly come out dark. That is the film's mistake carried forward, not something the colouriser can correct.

**Why three rows and not a paragraph.** The four facts are load-bearing and a paragraph gets skimmed. Three bold two-word claims with one line of explanation each read in about six seconds and survive Nic not having opened the app for a month. The fourth row is conditional so the common case (post-1930) stays at three.

**States.** Unchecked (rows dimmed, era row hidden) · checked (rows full contrast, era row shown) · locked (check not passed — rows still visible and readable, checkbox disabled, lock line above) · refused (source is already polychrome, or below the minimum size).

**Accessibility.** The three rows are a `<dl>`; each `<dt>` is the claim, each `<dd>` the explanation — the relationship is structural, not visual (1.3.1). The conditional era warning is `role="status"` so it is announced when it appears, and is `aria-describedby`-linked from the era select.

---

### 3.5 `ThreeWayCompare` — extends the existing before/after

**The problem.** Three artefacts, a left pane about 500 px wide, and a 1:1 detail crop that must keep working. A three-up grid gives 160 px per image, which is a thumbnail, which is exactly the lie the 1:1 crop exists to prevent.

**The design.** Keep the two-image wipe. Make its two ends assignable with a second segmented control in `.compare-head`:

```
Compare  [ Orig · Mono ] [ Mono · Colour ] [ Orig · Colour ]     Zoom [ Fit ] [ 1:1 detail ]
```

- **Default is `Orig · Mono`**, deliberately. R5 makes the mono restoration the primary artefact; the default view must be the one that judges it. Landing on the colour view would quietly reverse the contract.
- `Mono · Colour` is the only view that isolates what colourisation added — with luma identical on both sides, the wipe shows pure chroma.
- `Orig · Colour` exists because it is the picture Nic will actually show family, and he should have looked at it.
- The legend under the wipe updates to match: `◀ Original` / `Restored mono ▶`, etc. Arrow glyphs are `aria-hidden`; the accessible text is "Original on the left of the wipe".
- The engine call is unchanged in shape — `image_compare(pathA, pathB, mode, boxW, boxH)` already takes two arbitrary paths; only the arguments change.
- When Colourise was off, the pair seg is not rendered at all (one pair exists, so a control with one option is noise).

**1:1 crop centre.** Today the crop is a centre crop. With three-way comparison the interesting region is usually a face or a contested garment. Enhancement: clicking a point on the Fit view sets the crop centre and switches to 1:1. Keyboard equivalent is required and is not optional — when the compare wrap has focus, arrow keys move the crop centre by 10% of the frame, `Home` re-centres. If this proves fiddly to build, the fallback is the current centre crop; nothing else in the spec depends on it.

**States.** Empty (no result yet — card hidden) · building ("Building comparison…" in `#img-compare-note`) · ready · failed (note carries the reason; the seg stays usable so another pair can be tried).

---

### 3.6 `ArtefactList` — new

Rows on the result card, one per file written. Each row: state dot, filename (`.mono`, ellipsised), role label, size, then `[Open] [Folder] [Provenance]`.

| Role label | Applied to |
|---|---|
| `Restoration — primary` | `[restored]` |
| `Colour — interpretation` | `[restored-colour]` |
| `Record` | `.json` sidecars, shown collapsed under a "2 sidecars" summary row |

Dot states: `ok` (sidecar + C2PA + IPTC all written) · `warn` (sidecar written, embed failed) · `bad` (no record — should never happen; if it does, it is an error, not a refusal). Each dot has a `title` **and** a visually-hidden text equivalent.

---

### 3.7 `RefusalCard` — new

See §4.6 for the full behaviour and catalogue. Visual spec:

```
┌────────────────────────────────────────────────────────────────┐
│ ⊘  REFUSED   Colour                                            │  ← badge, warn tone, word + glyph
│                                                                │
│ This photo already has colour.                                 │  ← 13.5px 600, --color-text
│                                                                │
│ Colourisation is for monochrome and single-toned photos —      │  ← 12.5px, --color-text-secondary
│ black-and-white, sepia, cyanotype. This scan has real colour   │
│ across 41% of its pixels, so there is nothing for it to        │
│ interpret and it would fight what is already there.            │
│                                                                │
│ [ Restore without colour ]  [ Show me the measurement ]        │  ← real controls only
└────────────────────────────────────────────────────────────────┘
   3px left rule in --color-warn · background --color-surface-2 · radius --radius-sm
```

**How it differs from an error, deliberately and on four axes at once:**

| | Refusal | Error |
|---|---|---|
| Colour | `--color-warn` amber | `--color-danger` red |
| Word | "Refused" | "Error" |
| Glyph | `⊘` | `△` |
| Placement | **Inline**, where the action would have been — attached to what it is about | Top status bar, detached |
| Timing | **Before** work starts, wherever measurable | After something broke |
| Offer | 1–3 buttons that each change a real control | Retry, Open log |
| ARIA | `role="status"` (expected) | `role="alert"` (interrupting) |

---

### 3.8 `ProvenanceDrawer` — new

A side sheet over the left pane, 420 px wide, `--color-surface-2` over a `backdrop-filter: blur(var(--blur))` scrim. Not a modal dialog visually, but modal in behaviour: focus is trapped, focus is restored to the invoking `[Provenance]` button on close, `Esc` closes.

**Esc collision — must be handled.** `app.js` binds `Escape` globally to `pywebview.api.cancel()` whenever a job is running. With the drawer open, Esc must close the drawer and must **not** cancel the job. The global handler needs an overlay check as its first condition. This is a one-line change and a real defect if missed.

`SyntheticFractionMeter` sub-component: a labelled bar per channel plus an overall figure.

```
Synthetic pixels
  Luma      ▓░░░░░░░░░░░░░░░░░░░   0%    the scan's brightness is untouched
  Chroma    ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 100%   every colour here was invented
  Overall   ▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░  68%    8.1 MP of 130 MP carry scan information
```

Definition, which the spec must fix so the build cannot invent one:
`overall = 1 − (source_pixels / output_pixels)` where `source_pixels` is the preservation master's pixel count and `output_pixels` is the delivered file's. Per-channel: a channel is 0% synthetic when the stage list contains no model that wrote it, 100% when a model wrote it in full. For a chroma-only colourisation over an enlarged mono restoration, luma is *not* 0% — the enlarge wrote it — so the drawer shows per-artefact figures, not one global set. Bars use `role="img"` with an `aria-label` carrying the same sentence as the visible text; they are not `progressbar` (nothing is progressing).

---

### 3.9 `GateLockLine` — new

The calm, permanent, non-modal signal that the check has not been done. One line, no card, no icon soup:

```
Locked — the validation check has not been done.   [ Do the check (6 min) ]
```

`--color-text-secondary` at 12.5px, an inline `.link-btn`-weight primary. It appears once per locked section (Repair → General group, and Colour), never as a toast, never as a dialog, never more than once per section. The mode toggle's Check pill carries the same state as a `.badge`.

---

### 3.10 `JudgePair` — new (Check mode only)

Two images, equal on-screen size, no captions, no filenames, no model names, no accent colour anywhere near either one. Counter "4 of 10" above. Below: `[ Left is better ]` `[ Right is better ]`, both large, plus a small `[ ] I wasn't sure` that becomes available only after a choice is made.

- Keyboard: `←` / `→` choose. `Backspace` undoes the last pair and re-presents it (with the same left/right assignment, so undo cannot be used to fish). `F` toggles Fit; `1` toggles 1:1 detail.
- No tie option in the answer itself. The charter specifies a forced choice and a tie would silently change the denominator. "I wasn't sure" records `low_confidence: true` and leaves the choice standing.
- Decision latency (`ms_to_decide`) is recorded per pair. The UI never scolds. The `checks.json` gate is free to require a sane median; that is a build-gate policy, not a UI behaviour.
- **Equal-size rendering rule.** The restored file is 4× the source in pixels. Displaying it larger would give the game away and would also be a different question. Both sides are rendered into the same display box; at 1:1 detail the same crop rectangle is taken from both at the output's pixel scale, which means the original is resampled up. The resampling kernel used is recorded in the verdict file. See "Assumptions & open questions" — this is the one methodological choice this spec cannot settle alone.

---

### 3.11 Component visual specs (token references, not prose)

| Component | bg | text | border | radius | padding |
|---|---|---|---|---|---|
| `.card` | `--color-surface` | `--color-text` | `1px --color-border-glass` | `--radius` | `--space-card` |
| `.card` hover | unchanged | unchanged | unchanged | | |
| Button primary | `--gradient-accent-fill` | `#fff` | `1px rgba(255,255,255,0.18)` | `--radius-sm` | `--space-3 --space-5` |
| Button primary hover | same, `--shadow-accent-hover` | `#fff` | same | | |
| Button primary active | same, `translateY(1px)` | | | | |
| Button primary disabled | same at `opacity .45` | | | | |
| Button danger | `rgba(239,100,100,0.15)` | `--color-danger-text` | `1px rgba(239,100,100,0.4)` | `--radius-sm` | `--space-3 --space-5` |
| Select / text input | `--color-well` | `--color-text` | `1px --color-border-control` | `--radius-sm` | `--space-2 --space-3` |
| Select focus | `--color-well` | `--color-text` | `1px --color-accent` + `0 0 0 3px --accent-soft` | | |
| Select error | `--color-well` | `--color-text` | `1px --color-danger-text` + `0 0 0 3px rgba(239,100,100,0.16)` | | |
| Select disabled | `--color-well` at `opacity .5` | `--color-text-tertiary` | `1px --color-border-glass` | | |
| `.section` summary | `--color-surface` | `--color-text-secondary` | — | `--radius` | `--space-3-5 --space-card` |
| `.badge` | `--accent-soft` | `--color-accent-text` | — | `--radius-pill` | `2px --space-2` |
| `.badge.ok` | `rgba(62,207,142,0.15)` | `--color-success` | — | `--radius-pill` | |
| `.badge.warn` | `rgba(245,165,36,0.15)` | `--color-warn` | — | `--radius-pill` | |
| `.badge.interpretive` | `rgba(122,201,214,0.15)` | `--color-interpretive` | — | `--radius-pill` | |
| `RefusalCard` | `--color-surface-2` | `--color-text` | `1px --color-border-glass`, `3px` left rule `--color-warn` | `--radius-sm` | `--space-3 --space-4` |
| `PipelineRibbon` chip | see §3.2 | | | `--radius-pill` | `--space-1 --space-3` |
| `ProvenanceDrawer` | `--color-surface-2` | `--color-text` | `1px --color-border-glass` | `--radius` on the leading edge only | `--space-5` |
| Focus, everything | — | — | `2px solid --focus-ring`, `outline-offset: 2px` | | |

---

## §4 States inventory

Seven states per surface: **empty · loading · partial · error · refusal · success · cancelled**. "Partial" is a real state in this app (a batch that finished with some items refused; a pipeline whose later stages refused after earlier ones wrote files) and must not be collapsed into either success or error.

### 4.1 S3 — Images, one photo loaded

| State | What the user sees |
|---|---|
| Empty | Drop zone, Browse, Browse folder. Pipeline ribbon present but fully dimmed. Right pane sections readable and collapsed. No plan line. |
| Loading (preview) | Source card visible with `Rendering preview…` in `#img-preview-note`; the enhance controls are live — waiting for a thumbnail must not block choosing options. |
| Loading (running) | Progress card, phase per stage (`2 of 6 · Repair (SCUNet)`), elapsed timer, Cancel. All inputs disabled via the existing `setRunning(true)`. |
| Partial | Pipeline completed with one or more stages refused. Result card appears with the artefacts that *were* written, the ribbon shows the refused chips in warn tone, and the refusal card sits above the artefact list. Status bar: warn, not error. |
| Error | Red status bar, one sentence plus the first line of the engine message, `[Open log]`. Progress card hidden. Source untouched. Partial output files removed. |
| Refusal | Inline `RefusalCard` above `[Enhance image]`. Enhance stays enabled if any stage still has work, relabelled to what it will actually do (e.g. `Restore without colour`). |
| Success | Result card, three-way compare defaulting to `Orig · Mono`, artefact list with provenance dots, status bar: "Restored. Mono and colour saved with a provenance record." |
| Cancelled | Warn status bar "Cancelled." Progress card hidden. No output files. Source untouched. Controls re-enabled. |
| Edge — very long filename | `.file-name` already sets `word-break: break-all`; artefact rows ellipsise with the full path in `title`. |
| Edge — rapid clicking | `setRunning()` disables every action button on entry; the two-step batch arm already exists. Provenance and compare controls are read-only and safe to spam. |
| Edge — non-Latin / macron filenames | UTF-8 through the pywebview bridge; `escapeHtml` is already used for anything injected as HTML. Sidecar JSON must be written UTF-8 without a BOM. |

### 4.2 S4/S7 — Batch

| State | What the user sees |
|---|---|
| Empty | Folder card with "Scanning…". |
| Loading | `Scanning… 12 of 340`, then the list, projection and out-dir. |
| Partial | **New third outcome.** Summary reads `Batch complete — 44 of 47 done, 2 refused, 1 failed`. Refused and failed are listed separately, each with its own reason. Row markers: done `✓` success, refused `⊘` warn, failed `✕` danger — each paired with a visually-hidden word. |
| Error | Red status bar; the queue stops; the summary still renders for whatever completed. |
| Refusal (whole batch) | E.g. folder contains no monochrome images and Colourise is on: inline refusal on the batch card offering `Restore without colour` and `Pick a different folder`. |
| Success | All done, green status bar, provenance count line. |
| Cancelled | `Batch cancelled — 12 of 47 finished`, plus `35 not attempted`. Already implemented; extend the arithmetic to subtract refusals as well as failures. |
| Edge — >200 files | The existing `MAX_ROWS = 200` cut-off and "…and N more (all of them will run)" line stay. |

### 4.3 S5 — Compare

Empty (hidden until a result exists) · Loading ("Building comparison…") · Partial (mono exists, colour refused → the pair seg renders with `Mono · Colour` and `Orig · Colour` disabled and a `title` saying why) · Error (note text carries the reason; seg stays usable) · Refusal (n/a) · Success · Cancelled (n/a).

### 4.4 S6 — Provenance drawer

Empty (n/a — never opened without an artefact) · Loading (skeleton rows while the sidecar is read; ≤50 ms in practice, so a skeleton not a spinner) · Partial (**sidecar present, C2PA embed failed** — the "Written" section shows an amber dot and one sentence: "The manifest could not be embedded in this file type. The sidecar has the full record.") · Error (sidecar unreadable → "The record for this file could not be read." plus `[Show in folder]`) · Refusal (n/a) · Success · Cancelled (n/a).

### 4.5 C1–C5 — Check mode

| Screen | Empty | Loading | Partial | Error | Refusal | Success | Cancelled |
|---|---|---|---|---|---|---|---|
| C1 intro | The default. Cost sentence + folder button. | — | — | — | — | — | — |
| C2 selection | — | thumbnails resolving | fewer than 10 readable → see Refusal | folder unreadable | **<10 readable images**: offers `Pick a different folder` and `Run on the N I have` | 10 chosen, seed shown | — |
| C3 preparing | — | progress, ETA, current file, Cancel | some pairs failed to render → "8 of 10 pairs are ready" + `Judge these 8` / `Try again` | engine error → red bar, run folder kept for the log | a source outside an envelope is **replaced** from the folder, not refused to the user, and the substitution is recorded | all 10 ready | run folder deleted, gate stays locked, plain status line |
| C4 judging | — | — | partial answers held in memory and written on abandon | — | — | 10 answered | `verdict: "abandoned"` written with the count reached |
| C5 verdict | — | — | reduced-denominator verdict labelled as such | write failed → red bar + `[Retry write]` | — | pass or fail, both are successes of the *flow* | — |

**A failing verdict is not an error state.** "3 of 10 preferred the restored version. The check is NOT passed." renders in the same card, in warn tone, followed by the 10 pairs with the choice made and an `[Open both]` per pair. Learning why it failed is the point.

### 4.6 Refusal states in full (contract rule R4)

**The copy rule, and it is checkable.** *A refusal may only offer an action the user can actually perform in this build, and every offered action must be reachable from the refusal itself by a button.* This exists because the shipped app's megapixel guard told the user to "raise the megapixel limit" for months when no such control existed. Explanations may name external tools (Krita AI Diffusion, IOPaint) in prose; **offers** may not — an offer is a button wired to a `control_id`, and a build check asserts every `control_id` in the refusal catalogue exists in `index.html`.

| # | Stage | Envelope | Refusal headline | Offers (each a real control) |
|---|---|---|---|---|
| R-1 | Colour | Source is monochrome or single-toned | "This photo already has colour." | `Restore without colour` (clears `#opt-img-colourise`) · `Show me the measurement` (opens the drawer's measurement view) |
| R-2 | Colour | Native long edge ≥ 256 px | "This photo is too small to colourise." | `Restore without colour`. **Explanation, not an offer:** "Enlarging first would not help — colour is decided at the photo's own size no matter what you do afterwards." (R3 made visible) |
| R-3 | Repair | Estimated degradation above a floor | "This scan is already clean." | `Skip repair` · `Use the targeted option instead` (sets the select to `JPEG blocking`) |
| R-4 | Repair | Not a halftone / rescreened print | "This looks like a scan of a printed page." | `Skip repair and just enlarge`. Explanation names descreening as something this build does not do. |
| R-5 | Enlarge | Projected output ≤ the Size limit | "At 4× this comes out at 236 MP, over your 200 MP limit." | `Raise the limit to 400 MP` (sets `#opt-img-maxmp`) · `Save at 2× instead` (sets `#opt-img-target`) · `Use a 2× model` (sets `#opt-img-model`) |
| R-6 | Ingest | Source is not already a PhotoLab output | "This file is already a restoration." | `Load the original this came from` (**only rendered when a file matching the recorded SHA-256 is found in the sidecar's directory or the recent list** — the sidecar stores no path; see §1 Flow E) · `Show in folder`. Explanation: "Running the pipeline twice stacks two invented layers over the same pixels." |
| R-7b | Ingest | Source is on a local drive, not a network location | "This file is on a network location." | `Copy the file here first` (opens a local folder picker and copies). Explanation: "Opening it would make Windows authenticate to that host and copy the file across the network, which is not what 'local, offline' means." **Added by BUILD-PLAN M8 (`SECURITY-AUDIT.md` CMD-2); the engine-side guard is M6's `ingest-rejects-hostile-paths`.** |
| R-7 | Ingest | Source is readable and has pixels | "This file could not be read as an image." | `Pick a different file`. This is close to an error; it is a refusal because nothing broke — the input is simply not in the domain. |
| R-8 | Provenance | Output format supports an embedded manifest | *(not a refusal — a partial)* | See §4.4. |

R-5 is the one that repays the precedent directly: the old text told Nic to raise a limit; the new card raises it for him.

---

## §5 Accessibility baseline — WCAG 2.1 AA

### 5.0 What WebView2 changes

The runtime is Chromium (Edge WebView2) on Windows only, embedded by pywebview with no browser chrome. That is a narrower and *more* demanding target than "the web", in five specific ways:

1. **No cross-engine variance to hedge against.** `:focus-visible`, `backdrop-filter`, `accent-color`, `<details>`/`<summary>` semantics, `prefers-reduced-motion` and `forced-colors` are all reliably available. There is no need for fallbacks and no excuse for missing any of them.
2. **Windows High Contrast Mode is a live requirement.** Chromium maps HCM to `@media (forced-colors: active)`, which strips `background-image`, `box-shadow` and `backdrop-filter`. The entire liquid-glass language — every card boundary, every badge tone, the ambient glow, the accent gradients — disappears, and the app currently has **no** `forced-colors` block, so in HCM the cards lose their edges and the `.badge` / `.env-dot` / batch-row colour coding conveys nothing. Required: a `@media (forced-colors: active)` block giving `.card`, `.section`, `.compare-wrap`, `.batch-list` and every input an explicit `1px solid CanvasText` border; forcing `.badge`, `.env-dot` and refusal/error markers to carry text rather than tone; and setting `forced-color-adjust: none` only on the actual photograph elements (`#img-preview`, `#img-before`, `#img-after`), which must not be recoloured by the OS. This is the single largest accessibility gap in the shipped app and it is Windows-specific.
3. **There is no browser chrome to rescue a keyboard trap.** No address bar, no tab strip, no back button. Any overlay this spec introduces — the provenance drawer, the check-mode judging view — owns its own Esc handling, focus trap and focus restoration, because nothing else will provide them.
4. **Esc is already taken.** `app.js` binds `Escape` to `pywebview.api.cancel()` globally while a job runs. Overlays must consume Esc first. Without this, opening the drawer during a batch and pressing Esc kills the batch.
5. **Zoom is the responsive story.** There is no phone. The 1120×740 window at 200% browser zoom presents as 560 CSS px, which trips the existing `@media (max-width: 1020px)` single-column rule. That rule is therefore load-bearing for SC 1.4.4 and must keep working for every new component — the pipeline ribbon must wrap, the compare head's two segs must stack, the provenance drawer must become full-width.

The conventional "mobile-first responsive" instruction does not apply and would be cargo cult here. The correct reading is **narrow-first**: design every new component to survive 560 CSS px, which is what zoom produces.

### 5.1 SC 1.3.1 Info and Relationships

- **Heading hierarchy is currently broken**: `h1` in the header, `h3` in cards, no `h2`. Add a visually-hidden `<h2>` per pane — "Source, preview and result" and "Presets and options" — and one per Check screen. Card titles stay `h3`; `.batch-summary h4` is then correct.
- The three colourise claim rows are a `<dl>`, not styled `<div>`s.
- The pipeline ribbon is `<ul role="list">`; each chip's state is in text, not only in colour.
- Every option's `<small class="hint">` description is joined to its control with `aria-describedby`. This applies to the existing `#img-model-desc`, `#img-dpir-desc`, `#img-maxmp-desc`, `#img-target-desc` too, none of which is currently associated with anything.
- `.grid2` is a visual grid only; it carries no data relationships and needs no table semantics.

### 5.2 SC 1.4.3 Contrast (Minimum) — measured, not assumed

Contrast was computed against two backgrounds, because the ambient `.bg-glow` means "the card background" is a range, not a value:

- **card-cold** `#17151F` — `--surface` (white 4.5%) over `--bg` `#0c0a14` away from the glow.
- **card-hot** `#2E294E` — the same surface over the glow's brightest point (`rgba(124,107,246,0.22)` at 15%/-10% and 50%/110%). **This is the value to test against**; it is the worst case for light text and it occurs behind real cards.

| Token | on card-cold | on card-hot | Verdict |
|---|---|---|---|
| `--text` `#ecebf4` | 15.27 | **11.45** | pass |
| `--text-secondary` `#b6b3c9` | 8.84 | **6.63** | pass |
| `--text-tertiary` `#7d7a92` | 4.36 | **3.27** | **FAILS** — and it is the colour of every `.hint`, which is where all the explanation lives |
| `--accent` `#7c6bf6` as text | 4.55 | **3.41** | **FAILS** — used by `.link-btn` (12.5px) and `.badge` (10px) |
| `--success` `#3ecf8e` | 9.05 | 6.78 | pass |
| `--warn` `#f5a524` | 8.85 | 6.63 | pass |
| `--danger` `#ef6464` | 5.74 | **4.30** | marginal fail on hot |
| `#4ade80` (the undeclared `--ok`) | 10.36 | 7.77 | passes, but see Token debt |
| White on `.primary` top stop | — | **4.45** | marginal fail at 13.5px/600 |
| White on `.mode-btn.active` `#7060f0`→`#6050d6` | — | 4.55–5.81 | pass — the existing fix, applied in one place only |

Fixes, all in §6 and none of them visible as a restyle:
`--text-tertiary` `#7d7a92` → `#9a97ae` (4.78 on hot). New `--color-accent-text` `#a394ff` (5.31) for accent-coloured *text*, leaving `--accent` for fills and rules. New `--color-danger-text` `#f2807f` (5.27). `.primary` adopts the `.mode-btn.active` gradient stops, which the CSS itself already documents as the AA-clean pair.

### 5.3 SC 1.4.11 Non-text Contrast

- `--border-glass` `rgba(255,255,255,0.09)` renders **1.28:1 against card-cold and 1.32:1 against card-hot**. Every select, text input, number input and bordered button in the app relies on it for its boundary. That is a clear 1.4.11 failure for *interactive* controls (decorative card edges are exempt).
- Fix: a new `--color-border-control` at `rgba(255,255,255,0.35)` — computed as the minimum white alpha reaching 3.0:1 over card-hot — applied **only** to controls. `--border-glass` stays exactly as it is for card and section edges, so the glass look is unchanged.
- The focus ring must also reach 3:1 against its adjacent colours. `--accent` on card-hot is 3.41 — a pass, but with no margin. `--focus-ring` `#a394ff` gives 5.31 and is specified instead.
- Progress fill vs track: `--accent` on `#2A2831` = 3.67. Pass.
- The wipe handle (`--accent`, 2px) is a control boundary: replace with `--focus-ring` when the wipe slider has focus so it is locatable.
- State dots (`.env-dot`, artefact dots, batch row markers) are 7px non-text indicators; each must reach 3:1 against its own background **and** must never be the only carrier of the state (see 5.8).

### 5.4 SC 2.1.1 Keyboard

- Everything reachable by mouse is reachable by keyboard. Drag-and-drop is exempt because `[Browse…]` and `[Browse folder…]` are exact equivalents; state that in the copy deck rather than leaving it implicit.
- Tab order follows DOM order, which follows visual order: header → status bar dismiss → mode toggle → left pane top to bottom → right pane top to bottom. New components insert in place; nothing uses positive `tabindex`.
- Pipeline ribbon chips are buttons, tabbable, and activating one opens and focuses its section.
- The wipe is `<input type="range">` — arrow keys already work; add `aria-valuetext` ("wipe at 50%, original on the left").
- The 1:1 crop centre needs a keyboard path: arrow keys when `.compare-wrap` has focus, `Home` to re-centre. Without it the click-to-crop enhancement is a 2.1.1 failure and must be dropped instead.
- Check mode: `←` `→` choose, `Backspace` undoes, `F`/`1` toggle zoom, `Tab` reaches the same actions as buttons. Judging never traps — `Tab` reaches an `[Exit the check]` control.
- Drawer: `Esc` closes and returns focus; `Tab` cycles inside.

### 5.5 SC 2.4.7 Focus Visible

Currently `:focus-visible` is styled on exactly **two** selectors, `.mode-btn` and `.seg-btn`. `.primary`, `.primary.alt`, `.danger`, `.link-btn`, `.dismiss-btn`, `.preset-card`, `.profile-chip`, `.profile-chip .del`, `.recent-chip`, `summary`, `input[type="range"]` and `label.check input` have no focus style at all and fall back to the UA default, which on a `#0c0a14` background is a thin ring that is difficult to see and is removed entirely by `outline: none` on the select/input focus rule.

Required, as a single global rule:

```css
:where(button, [href], input, select, textarea, summary, [tabindex]):focus-visible {
  outline: var(--focus-ring-width) solid var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
```

The existing `select:focus, input[type="text"]:focus { outline: none; ... }` must be narrowed to `:focus:not(:focus-visible)` so the accent border/glow remains as the mouse-focus affordance while keyboard focus still draws a ring.

### 5.6 SC 3.3.1 / 3.3.2 Error Identification and Labels

- Every control has a visible text label. No control relies on a placeholder — `#opt-img-outdir`'s placeholder "Same folder as the source image" is a *default-value hint* sitting under a real label, which is correct and should be kept.
- `#opt-img-targetpx` (min 16, max 30000) has no error message today. Add inline validation text with `aria-describedby` + `aria-invalid="true"`, in the error select style from §3.11: "Long edge must be between 16 and 30000 px."
- Error messages state what happened, which control it concerns, and what to do — in that order. Refusals additionally state the envelope in numbers, because "outside the envelope" without the number is unfalsifiable.
- `#status-bar` must become `role="status" aria-live="polite"` for warn/success and swap to `role="alert" aria-live="assertive"` for errors. It is currently silent to assistive technology.
- `#progress-detail` gets `aria-live="polite"` but the **percentage does not** — announcing every percent is a torrent. Announce phase changes only: bind the live region to `#progress-phase` and leave `#progress-pct` `aria-hidden`.
- Refusal cards: `role="status"`. Error cards and the error status bar: `role="alert"`.

### 5.7 SC 4.1.2 Name, Role, Value

- **The mode toggle's roles are wrong and should change.** It is marked `role="tablist"` with `role="tab"` children, but the panels have no `role="tabpanel"`, there is no roving tabindex, arrow-key navigation is not implemented, and — structurally — each "tab" controls **two disjoint regions** (`#video-left` and `#video-right`), which the tab pattern cannot express. A mode switch is a radio group. Change to `role="radiogroup"` with `role="radio" aria-checked` children, which is honest, needs no arrow-key implementation to be conformant, and accommodates the third **Check** pill without further contortion.
- `<details class="section">` already exposes correct expanded/collapsed state natively. Do not replace it with ARIA.
- `.seg` groups keep `role="group"`; the buttons inside need `aria-pressed` (they are toggles, and `.active` is currently a class only — invisible to assistive technology).
- `.progress-track` needs `role="progressbar"` with `aria-valuemin/max/now` and an `aria-valuetext`; in the indeterminate state omit `aria-valuenow` rather than sending 0.
- `.batch-row` state is delivered by CSS `::after` content (`✓`, `✕`), which is not reliably announced. Each row carries a visually-hidden `<span>` with the word.
- `#img-before` / `#img-after` alt text must name the role, and change with the selected pair: "Restored mono version", "Colour interpretation", "Original scan".
- The check's judged images must have **deliberately non-identifying** alt text — "Left version" and "Right version". Naming them in alt would defeat the blinding for exactly the user most in need of it.

### 5.8 Never colour alone

| State | Colour | Non-colour carrier |
|---|---|---|
| Success | `--success` | `✓` glyph + hidden "done" |
| Refused | `--warn` | `⊘` glyph + the literal word "Refused" |
| Failed / error | `--danger` | `✕` / `△` + the literal word "Error" |
| Interpretive artefact | `--interpretive` | the badge word "interpretive" + the role label "Colour — interpretation" |
| Stage will run | `--accent` | hidden text "will run" on the ribbon chip |
| Locked | `--text-secondary` | the word "Locked" |

### 5.9 Motion

`@media (prefers-reduced-motion: reduce)` already neutralises all animation and transition durations globally. The one animated element that carries meaning — `.progress-fill.indeterminate` — degrades to a static 35% bar, which is acceptable only because the phase text carries the real information. Keep it that way; do not add motion-dependent affordances. The provenance drawer's slide-in must be a transition (already covered by the global rule), never a JS-driven animation that bypasses it.

---

## §6 Design tokens

This block is **extracted from the shipped `ui/app.css`**, not invented. Every value in the "as shipped" section is verbatim from the file at v0.11.0. The `--color-*` / `--space-*` / `--radius-*` / `--font-*` names are aliases layered on top so the build agent has the prefixed contract this pipeline requires **without renaming anything the existing 19 KB of CSS already references** — both names resolve to the same value, so no existing rule breaks and nothing moves on screen.

Additions are confined to three groups and each is justified in Token debt below: (a) accessibility fixes that change a hex value, all of which are documented with their measured contrast; (b) names for values that already exist in the file as unnamed literals; (c) genuinely new tokens for components this increment introduces.

```css
:root {
  /* ============================================================
     AS SHIPPED — verbatim from ui/app.css @ v0.11.0.
     Do not rename. Existing rules reference these directly.
     ============================================================ */
  --accent:            #7c6bf6;
  --accent-soft:       rgba(124, 107, 246, 0.16);
  --accent-glow:       rgba(124, 107, 246, 0.35);
  --bg:                #0c0a14;
  --surface:           rgba(255, 255, 255, 0.045);
  --surface-2:         rgba(255, 255, 255, 0.07);
  --border-glass:      rgba(255, 255, 255, 0.09);
  --border-spec:       rgba(255, 255, 255, 0.22);
  --text:              #ecebf4;
  --text-secondary:    #b6b3c9;
  --text-tertiary:     #9a97ae;  /* WAS #7d7a92 — 3.27:1 on the lit card, fails 1.4.3.
                                    #9a97ae measures 4.78:1. This is the only shipped
                                    hex this spec changes, and it is the colour of
                                    every .hint in the app. */
  --success:           #3ecf8e;
  --warn:              #f5a524;
  --danger:            #ef6464;
  --radius:            16px;
  --radius-sm:         10px;
  --blur:              22px;

  /* ============================================================
     PREFIXED ALIASES — the contract this pipeline consumes.
     Same values. Use these in all NEW css.
     ============================================================ */
  --color-bg:              var(--bg);
  --color-surface:         var(--surface);
  --color-surface-2:       var(--surface-2);
  --color-text:            var(--text);
  --color-text-secondary:  var(--text-secondary);
  --color-text-tertiary:   var(--text-tertiary);
  --color-border-glass:    var(--border-glass);
  --color-border-spec:     var(--border-spec);
  --color-accent:          var(--accent);
  --color-success:         var(--success);
  --color-warn:            var(--warn);
  --color-danger:          var(--danger);

  /* ============================================================
     ACCESSIBILITY ADDITIONS — measured against card-hot #2E294E
     (--surface over --bg under the brightest point of .bg-glow).
     ============================================================ */
  --color-accent-text:     #a394ff;   /* 5.31:1 — accent as TEXT (.link-btn, .badge).
                                         --accent itself is 3.41:1 and fails. */
  --color-danger-text:     #f2807f;   /* 5.27:1 — --danger is 4.30:1, marginal fail. */
  --color-border-control:  rgba(255, 255, 255, 0.35);
                                      /* 3.02:1 — interactive boundaries only, for 1.4.11.
                                         --border-glass (1.32:1) stays on card edges. */
  --color-well:            rgba(0, 0, 0, 0.30);
                                      /* Names the inset field background already used
                                         verbatim in six places. */
  --color-well-soft:       rgba(0, 0, 0, 0.25);
  --color-well-deep:       rgba(0, 0, 0, 0.35);
  --color-divider:         rgba(255, 255, 255, 0.04);
  --color-track:           rgba(255, 255, 255, 0.08);
  --color-scrollbar:       rgba(255, 255, 255, 0.12);
  --focus-ring:            var(--color-accent-text);
  --focus-ring-width:      2px;
  --focus-ring-offset:     2px;

  /* Accent as a FILL under white text. The shipped .mode-btn.active pair, which
     app.css itself documents as the AA-clean one (#7c6bf6 reaches only 3.97:1
     against white; these reach 4.55 and 5.81). .primary should adopt them. */
  --color-accent-fill-top:    #7060f0;
  --color-accent-fill-bottom: #6050d6;
  --gradient-accent-fill:  linear-gradient(180deg, var(--color-accent-fill-top), var(--color-accent-fill-bottom));
  --color-accent-lift:     #9d8df8;   /* the progress-fill gradient end, previously a literal */

  /* ============================================================
     NEW FOR PHOTOLAB
     ============================================================ */
  --color-interpretive:      #7ac9d6;              /* 7.19:1. A different hue family from
                                                      accent/success/warn on purpose: an
                                                      interpretation is a different KIND of
                                                      thing, not a different severity. */
  --color-interpretive-soft: rgba(122, 201, 214, 0.15);
  --color-refusal:           var(--color-warn);
  --color-refusal-soft:      rgba(245, 165, 36, 0.15);
  --rule-refusal:            3px;                  /* the refusal card's left rule */

  /* ============================================================
     SPACING — the app has no scale today. These are the values
     it actually uses, named. The 4px rhythm applies to NEW
     components; --space-card and --space-gutter preserve the
     existing off-rhythm layout so nothing shifts.
     ============================================================ */
  --space-1:      4px;
  --space-2:      8px;
  --space-3:     12px;
  --space-3-5:   13px;   /* section summary vertical — legacy, off-rhythm */
  --space-4:     16px;
  --space-5:     20px;
  --space-6:     24px;
  --space-8:     32px;
  --space-12:    48px;
  --space-card:  18px;   /* .card padding, .section inset — legacy, off-rhythm */
  --space-gutter:22px;   /* header / status-bar / main horizontal — legacy, off-rhythm */

  /* ============================================================
     RADIUS
     ============================================================ */
  --radius-pill:  999px;
  --radius-xs:      6px;   /* progress track */
  --radius-s:       8px;   /* logo, scrollbar thumb */
  --radius-md:    var(--radius-sm);   /* 10px — buttons, inputs, wells */
  --radius-lg:    var(--radius);      /* 16px — cards, sections, preset cards */
  --radius-round:   50%;   /* dots */

  /* ============================================================
     TYPOGRAPHY — one body family, no display family. The app has
     no serif and should not acquire one in this increment.
     ============================================================ */
  --font-body:  "Inter", "Segoe UI", system-ui, sans-serif;
  --font-mono:  Consolas, "Cascadia Mono", monospace;

  --font-size-2xs:  11px;    /* .badge is 10px — see Token debt */
  --font-size-xs:   12px;    /* .hint, .progress-detail */
  --font-size-sm:   13px;    /* .card h3, .section summary, select, .status-bar */
  --font-size-base: 14px;    /* body */
  --font-size-md:   15px;    /* .file-name */
  --font-size-lg:   16px;    /* .brand h1 */
  --font-size-mono: 12.5px;  /* .mono */

  --line-height-tight: 1.4;
  --line-height-base:  1.5;

  --weight-regular: 400;
  --weight-semibold: 600;

  --tracking-caps: 0.06em;   /* .card h3 uppercase */
  --tracking-tight: -0.01em; /* .brand h1 */

  /* ============================================================
     ELEVATION & MATERIAL — the liquid-glass language, named.
     ============================================================ */
  --blur-glass:        var(--blur);           /* 22px */
  --saturate-glass:    1.5;                   /* cards, sections, preset cards */
  --saturate-header:   1.4;                   /* header only — see Token debt */
  --shadow-card:       0 12px 40px rgba(0,0,0,0.35), inset 0 1px 0 var(--border-spec);
  --shadow-inset-spec: inset 0 1px 0 var(--border-spec);
  --shadow-accent:     0 6px 18px var(--accent-glow), inset 0 1px 0 rgba(255,255,255,0.25);
  --shadow-accent-hover: 0 8px 24px var(--accent-glow), inset 0 1px 0 rgba(255,255,255,0.30);

  /* ============================================================
     COMPUTED BACKGROUNDS — not for use in CSS. These are the two
     values the accessibility check must compute ratios against,
     because .bg-glow makes "the card background" a range.
     ============================================================ */
  --computed-card-cold: #17151F;   /* --surface over --bg, away from the glow */
  --computed-card-hot:  #2E294E;   /* --surface over --bg at the glow's brightest — TEST THIS ONE */
  --computed-well-hot:  #211D37;   /* --color-well over card-hot */
}
```

**Dark mode.** Light only, in the sense that there is exactly one theme and it is dark. No `prefers-color-scheme` handling exists or is proposed; a light variant of a photo-judging tool would be actively harmful (a bright surround shifts perceived tone and colour, which is the thing being judged). State that explicitly rather than leaving it as an omission. A `@media (forced-colors: active)` block is required and is a separate obligation — see §5.0.

---

### 6.1 Token debt

Places where `ui/app.css` is inconsistent or hardcodes off-token values. Each is stated as found, with the proposed consolidation. **None of these is a restyle** — every proposal preserves the rendered appearance except where a WCAG failure forces a change, and those three are called out.

| # | Debt | Where | Proposed consolidation |
|---|---|---|---|
| **D1** | **`--ok` is referenced but never defined.** `.batch-row.done .n::after { color: var(--ok, #4ade80); }` falls through to a fallback green that is *not* `--success` `#3ecf8e`. The app has two greens and one of them is an accident. | app.css:332 | Delete the fallback, use `var(--success)`. Visible change: a slightly deeper green tick. Accept it. |
| **D2** | **The accent is not AA-safe under white text, and the fix exists in exactly one place.** `.mode-btn.active` hardcodes `#7060f0`→`#6050d6` with a comment explaining that `--accent` reaches only 3.9:1. `.primary` still uses the failing pair. | app.css:124–128, 273–276 | Promote to `--color-accent-fill-top/-bottom`; `.primary` adopts them. Raises white-on-primary from 4.45 to 4.55–5.81. |
| **D3** | **`#9d8df8` is a hardcoded gradient stop** in `.progress-fill`, unrelated to any token. | app.css:151 | `--color-accent-lift`. |
| **D4** | **Semantic alpha variants are literals, six of them, repeated.** `rgba(239,100,100,0.15/0.35/0.4)`, `rgba(62,207,142,0.15/0.35/0.5)`, `rgba(245,165,36,0.15/0.35)`. Changing `--danger` today changes the text colour and nothing else. | app.css:75–77, 135, 194–195, 328–329, 345 | A `-soft` (0.15 fill) and `-edge` (0.35 border) token per semantic colour. Six new names, zero visual change. |
| **D5** | **The inset "well" background is `rgba(0,0,0,0.3)` in six unrelated rules** — selects, `.seg`, `.compare-wrap` (0.35), `.img-preview-wrap` (0.35), `.batch-list` (0.25), `.batch-summary` (0.25). Three different alphas doing one job. | app.css:204, 281, 291, 309, 318, 340 | `--color-well` / `--color-well-soft` / `--color-well-deep` as named above. Consolidating to a single alpha is tempting and is **not** proposed — the differences are small and deliberate-looking, and this spec does not restyle on suspicion. |
| **D6** | **Near-miss white alphas.** `0.04` (batch divider), `0.08` (progress track), `0.09` (`--border-glass`), `0.12` (scrollbar), `0.18` / `0.25` / `0.30` (button edges), `0.22` (`--border-spec`). Seven values, two tokens. | throughout | Name all seven (`--color-divider`, `--color-track`, `--color-scrollbar`, plus three button-edge tokens). Do not merge them. |
| **D7** | **There is no spacing scale, and the de-facto rhythm is 2px, not 4px.** Literals in use: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 22, 26, 30, 34, 38. `18px` card padding and `22px` page gutter are the two load-bearing off-rhythm values. | throughout | Introduce the 4px scale for new work; freeze `--space-card: 18px` and `--space-gutter: 22px` as named legacy so the existing layout does not move. Migrating the app to a true 4px rhythm is a separate, visible change and is explicitly **not** part of this increment. |
| **D8** | **Half-pixel type sizes.** `11.5px`, `12.5px`, `13.5px` appear in ten rules, and `.mono` is `12.5px`. At the non-integer DPI scaling factors WebView2 sees on a laptop (125%, 150%, 175%), these round unpredictably and produce inconsistent baselines between adjacent labels. | app.css:46, 120, 127, 135, 145, 168, 169, 220, 234, 249, 282, 299, 322, 342 | Round to the nearest integer at the next visual pass. Not in this increment — it is a whole-app typographic change and would need Nic's eye on it. Recorded so it is not rediscovered. |
| **D9** | **`.badge` is 10px.** Below the 11px floor this spec sets, and it carries live state ("not installed", "ready", "verified", and now "interpretive"). | app.css:192 | Raise to `--font-size-2xs` (11px). Marginal visual change, real legibility gain, and badges are the app's primary state carrier. |
| **D10** | **The radius scale is incomplete.** `--radius` and `--radius-sm` are tokens; `999px`, `8px`, `6px` and `50%` are literals doing structural work. | app.css:59, 149, 193, 225, 231, 248, 261 | `--radius-pill`, `--radius-s`, `--radius-xs`, `--radius-round`. Zero visual change. |
| **D11** | **`saturate()` differs between header (1.4) and cards (1.5)** with no stated reason, and `--blur` is tokenised while its companion saturation is not. | app.css:54, 109, 162, 176, 262 | `--saturate-glass` / `--saturate-header`. Preserve both values; name the inconsistency rather than silently unifying it. |
| **D12** | **Focus is styled on two selectors out of roughly fifteen focusable ones**, and `select:focus { outline: none }` actively removes the default from the rest. | app.css:208, 277, 285 | The global `:focus-visible` rule in §5.5, plus narrowing the outline-removal to `:focus:not(:focus-visible)`. This is a 2.4.7 fix, not a preference. |
| **D13** | **`--text-tertiary` fails 1.4.3 at 3.27:1** on the lit card, and it is the colour of `.hint`, `.file-meta`, `.compare-legend`, `.batch-more`, `.recent-row` and `.dim` — that is, of every explanatory string in the app. | app.css:17 | `#7d7a92` → `#9a97ae`. The one shipped hex this spec changes. |
| **D14** | **`--accent` used as text fails 1.4.3 at 3.41:1** in `.link-btn` (12.5px) and `.badge` (10px). | app.css:136, 193 | `--color-accent-text: #a394ff` for text; `--accent` keeps every fill, rule, glow and border use. |
| **D15** | **No `@media (forced-colors: active)` block at all.** In Windows High Contrast Mode the glass, the borders, the badges' tone coding and the batch row colours all evaporate. | absent | Required new block; see §5.0 item 2. |

**One live defect found while reading, outside the token scope but inside the UI this spec covers.** `app.js:539` and `:547–548` reference `IMG_MP_GUARD`, which is never declared anywhere in `app.js`. Under `"use strict"` reading an undeclared identifier throws a `ReferenceError`, and the expression is reached whenever a 4× model is selected (`photo` is the **default**) and a scanned file has a known megapixel count — that is, on the ordinary path. `renderBatchList()` therefore throws partway through building the batch list. Whatever the batch UI is doing today, it is not doing what the code says. This must be fixed before the batch states in §4.2 can be specified as working, and it is a good early candidate for the "pre-existing bugs found by testing rather than by building" argument the charter makes in F1.

---

## §7 Copy deck

NZ English throughout: **colour**, **colourise**, **organise**, **recognise**, **artefact**, **whānau** (with the macron), **licence** as a noun. No emoji. No exclamation marks. Sentence case for buttons and headings; the existing uppercase `.card h3` treatment is a CSS transform, not written copy.

### 7.1 Section and control labels

| Element | String |
|---|---|
| Mode pill 3 | `Check` |
| Pipeline ribbon chips | `Ingest` · `Repair` · `Tone` · `Colour` · `Enlarge` · `Finish` · `Provenance` |
| Right-pane section 1 | `1 · Repair damage` |
| Right-pane section 2 | `2 · Add colour` |
| Right-pane section 3 | `3 · Enlarge` |
| Right-pane section 4 | `4 · Output and files` |
| Damage repair label | `Damage repair` |
| Damage repair sub-label | `removes what should not be there` |
| Colourise checkbox | `Colourise this photo` |
| Colourise checkbox aside | `writes a second, interpreted file` |
| Era select label | `Film era` |
| Colour badge | `interpretive` |

### 7.2 Damage repair options and descriptions

| Option | Description shown below the select |
|---|---|
| `Off — leave the pixels as scanned` | `Nothing is repaired. Use this when the scan is already clean, or when you want to see what the enlarger does on its own.` |
| `JPEG blocking (DPIR)` | `Removes the squares an over-compressed file picks up. Worth it on anything saved as a JPEG more than once. Does not touch dust, scratches or creases. Ships in the AI pack — nothing to download.` |
| `Scanner and sensor noise (DPIR)` | `Removes the fine speckle across flat areas — sky, walls, skin. Gentler on detail than a classic denoise, and slower. Does not touch dust, scratches or creases.` |
| `Blocking and noise (DPIR)` | `Both passes, blocking first. Roughly double the time. For a photo that has been compressed and is noisy.` |
| `Soft all over (SwinIR)` | `One pass that takes on blur, noise and compression together. For a scan that is soft everywhere rather than damaged in one particular way. Fetched on first use.` |
| `Heavy or unknown damage (SCUNet)` | `The strongest option. For a photo that has been through several rounds of damage — downloaded, re-saved, screenshotted, printed and rescanned. It will smooth real detail if the source did not need it, so check the 1:1 view.` |
| Section footnote | `Step 1 removes what should not be there. Step 3 invents pixels that were never there. Different risks, and they run in that order.` |
| Second footnote | `Nothing in this app removes dust, scratches or creases. Those need a brush — Krita AI Diffusion or IOPaint, outside this app.` |

### 7.3 Colourise panel

| Element | String |
|---|---|
| Claim 1 term | `It guesses.` |
| Claim 1 detail | `No hints, no reference photo, no palette. You cannot tell it a colour. Same photo, same guess, every time.` |
| Claim 2 term | `The mono stays.` |
| Claim 2 detail | `Your restored black-and-white file is still the main one. The colour version is saved beside it, never instead of it.` |
| Claim 3 term | `It gets history wrong.` |
| Claim 3 detail | `Uniforms, flags, badges, a dress someone in the whānau remembers. Those are facts and the model has none. Fix them by hand afterwards.` |
| Era option 1 | `After about 1930 (panchromatic)` |
| Era option 2 | `Before about 1930 (orthochromatic)` |
| Era option 3 | `Not sure` |
| Era hint | `Recorded in the sidecar and used to choose the warning below. It does not change what the colouriser does — nothing can.` |
| Ortho warning heading | `Early film could not see red.` |
| Ortho warning body | `On orthochromatic stock reds recorded as near-black. If there is a red dress in this photo it will almost certainly come out dark. That is the film's mistake carried forward, not something the colouriser can correct.` |

### 7.4 Plan line, output names and artefacts

| Element | String / pattern |
|---|---|
| Plan line, mono only | `→ {base} [restored].png   3840×2880` |
| Plan line, both | `→ {base} [restored].png  ·  {base} [restored-colour].png  ·  2 sidecars` |
| Batch out-dir line | `→ {dir}   (originals are never overwritten)` |
| Batch file count with colour | `{n} photos → {2n} files.` |
| Artefact role, mono | `Restoration — primary` |
| Artefact role, colour | `Colour — interpretation` |
| Artefact role, sidecar | `Record` |
| Sidecar summary row | `2 sidecars and 2 embedded manifests` |

### 7.5 Status bar

| Situation | String | Tone |
|---|---|---|
| Single image done, mono only | `Restored. Check the 1:1 view before you trust it.` | success |
| Single image done, both | `Restored. Mono and colour saved with a provenance record.` | success |
| Batch done, clean | `Batch done — all {n} restored.` | success |
| Batch done, mixed | `Batch done — {ok} restored, {refused} refused, {failed} failed. See the summary.` | warn |
| Batch cancelled | `Batch cancelled — {ok} of {total} finished. See the summary.` | warn |
| Cancelled | `Cancelled.` | warn |
| Job failed | `{engine message, first line}` | error |
| Manifest embed failed | `Restored. The record is in the sidecar — the manifest could not be embedded in this file type.` | warn |

### 7.6 Refusal copy

| Ref | Headline | Body | Offers |
|---|---|---|---|
| R-1 | `This photo already has colour.` | `Colourisation is for monochrome and single-toned photos — black and white, sepia, cyanotype. This scan carries real colour across {pct}% of its pixels, so there is nothing for the model to interpret and it would fight what is already there.` | `Restore without colour` · `Show me the measurement` |
| R-2 | `This photo is too small to colourise.` | `The colouriser needs at least 256 px on the long edge and this one is {n} px. Enlarging first would not help — colour is decided at the photo's own size no matter what you do afterwards.` | `Restore without colour` |
| R-3 | `This scan is already clean.` | `The repair models are built to remove damage. On a clean scan they have nothing to remove and will smooth real detail instead. Measured degradation here is below the floor this stage works within.` | `Skip repair` · `Use the targeted option instead` |
| R-4 | `This looks like a scan of a printed page.` | `The regular dot pattern is halftone screening from printing, not damage. The repair models were not trained on it and will read the dots as detail worth keeping. Descreening is not something this app does.` | `Skip repair and just enlarge` |
| R-5 | `At {scale}× this comes out at {n} MP, over your {limit} MP limit.` | `The limit is a safety net, not a hardware wall. The {scale}× intermediate is what costs the memory and the time — a smaller target resolution does not get you past this, because the model still renders the full size first.` | `Raise the limit to {next} MP` · `Save at 2× instead` · `Use a 2× model` |
| R-6 | `This file is already a restoration.` | `Its provenance record says it came out of this app on {date}. Running the pipeline again would stack two invented layers over the same pixels, and each one would be working from the last one's guesses.` | `Load the original this came from` (offered only when a file matching the recorded SHA-256 is found; **the record holds a hash, not a path**) · `Show in folder` |
| R-6, no match | `This file is already a restoration.` | `Its provenance record says it came out of this app on {date}. The original it was made from is not in this folder and is not in your recent files, so there is nothing to load.` | `Show in folder` |
| R-7 | `This file could not be read as an image.` | `{reason}. Nothing went wrong — it is simply not something this app can open.` | `Pick a different file` |
| R-7b | `This file is on a network location.` | `Opening it would make Windows sign in to that machine and copy the file across the network. This app works on files that are already on this computer.` | `Copy the file here first` |

### 7.7 Gate and lock copy

| Element | String |
|---|---|
| Lock line | `Locked — the validation check has not been done.` |
| Lock button | `Do the check (6 min)` |
| Check pill badge, not done | `not done` |
| Check pill badge, passed | `passed {n}/{total} · {date}` |
| Check pill badge, failed | `not passed · {date}` |

### 7.8 Check mode

| Screen | Element | String |
|---|---|---|
| C1 | Heading | `Does this actually make your photos better?` |
| C1 | Body | `Ten of your own photos, restored, then shown to you side by side without labels. You pick the one you prefer, ten times. If you prefer the restored version at least seven times, the rest of PhotoLab unlocks.` |
| C1 | Cost line | `About 4 minutes of GPU time, then about 2 minutes of your attention. You can walk away for the first part.` |
| C1 | Why line | `This is the only measurement in the app that cannot be gamed. Every other number — sharpness scores, quality metrics — goes up when the model invents detail, which is exactly the failure it would need to catch.` |
| C1 | Button | `Pick a folder of family photos` |
| C2 | Heading | `These ten` |
| C2 | Body | `Drawn at random from {folder}. Seed {seed} — recorded, so this selection can be reproduced.` |
| C2 | Buttons | `Reshuffle` · `Swap this one out` · `Prepare the pairs` |
| C3 | Heading | `Preparing` |
| C3 | Body | `Restoring {n} photos. Nothing is being saved to your folders — this all lives in the check's own run folder.` |
| C3 | Progress | `{i} of {n} · {name}` |
| C3 | Button | `Cancel` |
| C4 | Counter | `{i} of {n}` |
| C4 | Question | `Which one would you keep?` |
| C4 | Buttons | `Left is better` · `Right is better` |
| C4 | Keys hint | `Left and right arrow keys work. Backspace goes back one.` |
| C4 | Low confidence | `I wasn't sure about that one` |
| C4 | Zoom | `Whole photo` · `1:1 detail` |
| C4 | Zoom hint | `1:1 is the honest view. Fitting an upscale to the window throws the new pixels away again.` |
| C4 | Exit | `Stop the check` |
| C5 | Pass heading | `{k} of {n} preferred the restored version. The check is passed.` |
| C5 | Fail heading | `{k} of {n} preferred the restored version. The check is not passed.` |
| C5 | Fail body | `That is a real result, not a failure of the check. Open the pairs below and look at the ones you went the other way on — that is where the pipeline is doing something you do not want.` |
| C5 | File line | `Written to {path}` |
| C5 | Buttons | `Open the verdict` · `Show in folder` · `See the ten pairs` · `Run the check again` |
| C5 | Abandoned | `Stopped after {k} of {n}. A partial verdict was written; the check is still not passed.` |

### 7.9 Provenance drawer

| Element | String |
|---|---|
| Heading | `What was done to this file` |
| Synthetic heading | `Synthetic pixels` |
| Luma row, colourised | `Luma — 0% · the original scan's brightness is untouched` |
| Chroma row, colourised | `Chroma — 100% · every colour in this file was invented` |
| Overall row | `Overall — {pct}% · {kept} MP of the {total} MP output carry information from the scan` |
| Stage list heading | `Stages, in the order they ran` |
| Skipped stage | `{stage} — skipped ({reason})` |
| Source heading | `Where it came from` |
| Source line | `{filename} · {w}×{h} · {size} · SHA-256 {hash8}…` |
| Written heading | `What was written` |
| Written 1 | `Sidecar JSON — beside the file` |
| Written 2 | `C2PA manifest — embedded, signed by this machine. Not issued by a public certificate authority, so other tools will show "unknown signer". It still proves this file has not been altered since it was signed.` |
| Written 2, failed | `C2PA manifest — could not be embedded in this file type` |
| Written 3 | `IPTC digitalSourceType — trainedAlgorithmicMedia` |
| Buttons | `Open sidecar JSON` · `Copy summary` · `Show in folder` |
| Dot title, complete | `Full provenance record written · self-signed` |
| Dot title, partial | `Sidecar written, manifest not embedded` |
| Signature heading | `Who signed it` |
| Signature line | `This copy of Comet Enhancer, using a self-signed certificate generated on this machine. Fingerprint {cert_sha8}…` |
| Signature caveat | `A self-signed certificate is not registered with any public authority, so a verifier such as contentcredentials.org will report an unknown signer. That is expected and does not mean the file was tampered with — the signature still binds this record to these exact pixels.` |

**Amended by BUILD-PLAN M9 (`SECURITY-AUDIT.md` PR-5).** Before this amendment the words **"self-signed"**, **"unknown signer"** and **"certificate authority"** appeared **nowhere in this document's 998 lines**, and `Written 2` read simply `C2PA manifest — embedded in the image`. As specified, the drawer therefore read as *trusted* provenance — the exact state `ARCHITECTURE.md:294` forbids: *"the UI must say it in those words. A user who believes they have a trusted provenance chain and doesn't is worse off than one with no manifest at all."* A recipient who drops a restored photo into `contentcredentials.org/verify` sees *"signature is not from a known certificate list"* and reasonably concludes the file was tampered with, or that the app is broken. → `prov-untrusted-copy-present` requires the literal string *"not issued by a public certificate authority"* in both `ui/` and this file, so reverting either turns it red.

### 7.10 Three-way compare

| Element | String |
|---|---|
| Pair group label | `Compare` |
| Pair 1 | `Orig · Mono` |
| Pair 2 | `Mono · Colour` |
| Pair 3 | `Orig · Colour` |
| Pair 1 title | `The original scan against the restored black and white. This is the artefact that matters — judge this one first.` |
| Pair 2 title | `The restored mono against the colour interpretation. Brightness is identical on both sides, so the wipe shows only what the colouriser invented.` |
| Pair 3 title | `The original scan against the colour interpretation. The biggest-looking difference, and the least informative one.` |
| Zoom fit title | `The whole image, scaled to fit. Good for colour, tone and whether it has gone plastic.` |
| Zoom 1:1 title | `A crop at the output's own pixel scale — the only honest way to judge an enlargement, because Fit throws the new pixels away again.` |
| Legend, pair 1 | `Original` / `Restored mono` |
| Legend, pair 2 | `Restored mono` / `Colour interpretation` |
| Legend, pair 3 | `Original` / `Colour interpretation` |

### 7.11 Strings that must change from the shipped build

| Shipped string | Problem | Replacement |
|---|---|---|
| `Neural repair (DPIR)` | Names the model, not the job, and will collide with SwinIR/SCUNet | `Damage repair` |
| `Size limit` error: `…Raise the Size limit under Output, pick a smaller model, or resize the source first.` | Correct now, but it is prose where it should be buttons | R-5 refusal card with three working offers |
| `Image enhanced — check the 1:1 view before you trust it.` | Says nothing about the second artefact | `Restored. Mono and colour saved with a provenance record.` |
| `Before / after` (card heading) | Two-way name on a three-way surface | `Compare` |
| `Enhanced result` (`#img-after` alt) | Ambiguous once there are two results | Alt text names the selected pair member |
| `Upscale model` | Ambiguous next to a repair model select | `Enlarge — model` |

---

## Assumptions and open questions

1. **Check-mode display rule (the one methodological gap).** The restored file is 4× the source in pixels. Showing both at equal on-screen size means the original must be resampled up at 1:1. Recommended default: match display size, upsample the original with Spline36, record the kernel in the verdict file. But this arguably converts the charter's question ("restored vs original") into a better one ("restored vs a plain resize"). **Nic must choose**, and the choice belongs in the verdict schema either way.
2. **Verdict file location.** Assumed: the app data directory, append-only, newest wins, with `checks.json` reading the newest. Not the source folder — the check should not scatter files through the archive.
3. **Reduced-denominator threshold.** If a folder yields fewer than 10 readable images, the spec scales the threshold proportionally (7/10 → 6/8, rounding up). Whether a reduced run should count as a pass at all is a gate-policy question for `checks.json`, not a UI one.
4. **Colourise envelope threshold (R-1).** "Effectively monochrome" needs a number. Assumed: per-pixel chroma below a threshold on ≥99% of pixels, with sepia and cyanotype passing because they are single-toned. The exact statistic is the architect's call; the UI needs only the measured percentage to print.
5. **Degradation floor (R-3).** Refusing a clean scan is right per R4, but "clean" needs a measurable floor and no such measurement is specified in the charter. If none can be defined defensibly, R-3 should ship as a **warning** rather than a refusal, and this spec would rather it be dropped than be a refusal with an invented threshold.
6. **Synthetic-pixel fraction for chroma-only work.** The definition in §3.8 is a proposal. It is defensible but not standard, and it should be written into the sidecar schema alongside the number so a future reader can recompute it.
7. **C2PA embedding in PNG and TIFF.** Assumed to work for all three output formats. If TIFF cannot carry a manifest, the partial state in §4.4 becomes the normal state for archival output, and the copy in §7.9 should say so rather than reading as a fault.
8. **`IMG_MP_GUARD`.** Flagged in §6.1 as an undeclared identifier that throws in `renderBatchList()`. Confirm before the batch states in §4.2 are treated as a description of current behaviour rather than of intended behaviour.
9. **Pipeline ribbon in Video mode.** Not proposed. Video mode is out of scope for this increment and adding a ribbon there would imply a contract that the video path does not honour.
