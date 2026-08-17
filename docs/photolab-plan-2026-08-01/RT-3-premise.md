# RT-3 — Premise, product and delivery risk

**Date:** 1 August 2026 · **Lens:** should this be built at all, and would the plan deliver what the charter promises
**Read in full:** `CHARTER.md` · `analysis/02-ux/UX-SPEC.md` · `analysis/03-plan/BUILD-PLAN.md` (1,275 lines) · `checks.json` (76 checks) · `/mnt/user-data/uploads/App Development/comet-enhancer/CLAUDE.md` · `ROADMAP-next-round.md`
**Also consulted for corroboration:** `analysis/01-architecture/ARCHITECTURE.md`

**Note on one input.** The parent brief supplies facts from Nic's *personal* `CLAUDE.md` (baby April 2026, KKWTNR, World Bank ProjectIQ, broken rclone backup). I did not have that file; I read the *project's* `CLAUDE.md`. Findings that rest on those facts are marked. Everything else is sourced to a line I read.

---

## Bottom line

The engineering craft in this plan is unusually high. The pipeline contract, the licence audit, the `.format()` brace trap, the frame-prop precedence trap, the tile-vs-colour-decision argument, the sidecar-append rule, the `str.format` golden-`.vpy` diff — these are the work of someone who has read the source and been burned before. **The failure is not in the engineering. It is that the plan's quality gates are all pointed at the wrong artefact, and that the plan's own existence is the fifth instance of the pattern it opens by naming.**

Three things that, if unaddressed, mean this increment fails on its own terms:

1. **Not one of 76 checks can go red because the colourisation is ugly.** The single human-judgement gate (M0-A) judges *v0.11.0's upscaler*, before any capability in this increment exists. Charter success criterion 1 is ungated.
2. **The "hard block" is a sentence in a markdown file with no enforcement mechanism** — `checks.json` has no dependency field; I checked. It is the same artefact class as `ROADMAP-next-round.md`'s "No more building until this happens," which has now been ignored four times. And the diagnosis it rests on (build-install friction) is contradicted by the project's own measurement of that friction: ~30 seconds.
3. **~25 of the 58 hours and ~980 MB of the ~1.05 GB footprint exist to produce an artefact the charter says must not be the primary output**, using a model architecturally incapable of accepting the one input a family archive uniquely possesses — a living person who remembers what colour the dress actually was.

Findings ranked below. Where something is a decision for Nic rather than a defect, it says so and gives the options.

| # | Sev | Finding |
|---|---|---|
| C1 | Critical | No check can fail on aesthetically bad colourisation. Charter criterion 1 is ungated. |
| C2 | Critical | The plan is round five of the deferral pattern. The hard block is unenforced and the friction diagnosis is measurably wrong. |
| C3 | Critical | The headline feature is the charter's own non-primary artefact, built with a model that cannot take a hint. |
| J1 | Major | 58 hobby hours is 3–5 months of calendar. The plan's measured context half-life is 5 weeks and it has no expiry. |
| J2 | Major | The footprint guardrail is unitless, underived, set to the answer, and `ddcolor_paper_tiny` (~220 MB) is absent from every artefact. |
| J3 | Major | Abandonment valley: nothing installs between M2 and M11; M5-without-M6 emits the charter-forbidden artefact. |
| J4 | Major | Gate validity: undefined sampling frame; n=10 gives ~17% false pass and ~35% false fail; "one re-tune then stop" punishes the correct response. |
| J5 | Major | The sixth gating unknown — co-resident VRAM for a 980 MB fp32 graph plus the upscaler on 12 GB — is not probed and fails ~25 h in. |
| J6 | Major | M1 removes the app's only live-action *video* upscaler for a licence that permits Nic's actual use. Decision for Nic. |
| m1 | Minor | M10 (5 h) rebuilds in-app what M0's harness already does, for an action policy caps at two uses. |
| m2 | Minor | The C2PA half of M7 has no reader. |
| m3 | Minor | The advertised v0.11.1 escape hatch has an unnamed release dependency. |
| m4 | Minor | Criterion 1 says "in the installed app"; exactly 1 of 76 checks runs at `rung:installed`. |

---

# CRITICAL

## C1 — Every gate goes green on accurate-but-ugly output. The charter's first success criterion is ungated.

**Mechanism.**

Charter criterion 1 (`CHARTER.md:15`): *"A real family photo is colourised end-to-end in the installed app and Nic says the result is usable."*

I traced this through all 12 milestones and all 76 checks. Here is the complete set of checks that touch the colour path:

| Check | What it actually asserts |
|---|---|
| `colour-expr-matches-groundtruth` | The Lab arithmetic matches OpenCV within 1e-4 |
| `colour-no-nan-planes` | No NaN in intermediate planes |
| `colour-stage-omits-tilesize` | No `tilesize` argument is emitted |
| `colour-runs-before-upscale` | Template slot ordering |
| `colour-input-name-literal` | `input_name` is not passed as `None` |
| `colour-transfer-props-pinned` | `_Transfer` frame props are set before conversion |
| `colour-stage-no-format-braces` | No unescaped `{` in the emitted stage |

All seven are *technical correctness*. **Every one of them passes on a pipeline that computes flawless CIELab arithmetic over a colouriser output that is muddy, brown, plastic-skinned and unusable.** That is not a hypothetical: DDColor's own limitations (which the CHARTER and UX-SPEC both quote accurately) are that it has no hint, no reference, no palette control, and a known systematic failure on orthochromatic stock.

The plan's own answer to this is `M0-A` — and §4.5 says so explicitly: *"What is deliberately not tested automatically: subjective quality. That is M0-A, and it is a human with a keyboard."* But **M0-A judges the installed v0.11.0**, which has no colourisation, no SwinIR, no SCUNet and no Real-ESRGAN. `run_gate.py` calls `core.render_image(p, opts, cb)` against the *existing* DAT upscaler (BUILD-PLAN:48). The verdict answers "do you prefer a 4× DAT upscale to your original scan?" It says nothing whatsoever about whether the colouriser is any good.

`full-suite-green` (M11) asserts only that no check was SKIPPED.

The only hooks for aesthetic judgement anywhere in the plan are two prose instructions with no check id and no exit code: *"render one real monochrome family photo and look at it"* (M5 order of operations) and *"render and look"* (M3, M4). Prose is what got deferred four times.

**The asymmetry is backwards.** The plan wraps the *upscaler* — deterministic, already shipped, already host-verified — in a blinded, seeded, forced-choice, undo-proof, latency-recorded, schema-validated gate. It ships the *colouriser* — interpretive, generative, high-variance, the thing most likely to look wrong — on arithmetic checks alone.

**What it costs.** 33 hours (M6 through M11) of orchestration, provenance, controls, result surfaces and release, built on top of an output whose usability has never been tested by anyone. If the colour turns out to be unusable at M11, all 33 hours are sunk and the increment ships a feature Nic will not turn on. This is precisely the failure mode the parent brief names — all gates green on a product nobody wants — and the plan has constructed an elaborate apparatus that cannot detect it.

**Concrete change.** Add a second human gate, **M5.5**, as a hard dependency of M6:

```
id: colour-verdict-passed
claim: The newest colour verdict records that Nic, shown 10 real monochrome
       family photos as mono-restoration vs colour-interpretation (randomised
       left/right, no labels), would keep the colour version at least K times
       AND would show at least K of them to family.
cmd:  python3 tools/checks/verdict_passed.py --surface colour --min-n 8
tags: [milestone:M5.5, behaviour, host:windows, rung:dev-frozen, gating]
```

Marginal cost is ~1 h dev — the harness, the blinding protocol, the verdict schema and `judge.html` all already exist from M0; this is a second `--surface` argument and a second question string. Nic's cost is another 6 minutes. It buys the ability to stop before spending 33 hours.

Two design notes so it is not theatre:
- The question must be **"would you show this to family?"**, not "which is better?". A forced choice between mono and colour on an aesthetic axis measures novelty; the archive's purpose measures willingness to publish.
- It must run **before M6**, not at M11. A gate placed after the work it is meant to authorise is a post-mortem.

Also update `CHARTER.md:15` to name the check id, so the criterion and the gate cannot drift apart.

---

## C2 — This plan is round five. The hard block is unenforced, and the friction diagnosis is measurably wrong.

**Mechanism, part one: the block is prose.**

`CHARTER.md:35` says the mitigation is *"Encoded as a `checks.json` entry that reads an on-disk verdict file, not a claim."* That is a real improvement over a promise — the verdict is a file, and `gate-verdict-passed` genuinely reads it.

But I inspected `checks.json`. Every one of the 76 entries has exactly the keys `id`, `claim`, `cmd`, `expect_exit`, `tags`, and optionally `timeout_s` / `expect_stdout_absent`. **There is no `depends_on` field, no `blocks` field, no milestone dependency graph.** The dependency structure lives entirely in the `depends-on` column of a markdown table in `BUILD-PLAN.md §1` and in the sentence *"Nothing below M0 may start until M0 exits 0."*

Compare, verbatim, `ROADMAP-next-round.md:23`, written 13 June 2026:

> **No more building until this happens — every unvalidated layer compounds risk.**

That sentence was ignored on 21 June, 15 July, 17 July and 18 July. The new artefact is the same class of object — a strongly-worded sentence in a markdown file, authored by the planning process, enforced by the same person who would have to choose to obey it. Nothing in the toolchain refuses to write `_image_degrade_stage()` while the verdict file is absent.

**Mechanism, part two: the diagnosis is wrong by an order of magnitude.**

The plan's central anti-deferral investment is the rung-1 frozen harness, and its justification is explicit (BUILD-PLAN:553–555), quoting the project's own CLAUDE.md:

> *"This build-install friction is a plausible reason the validation gate went unrun for 32 days."*
> **That sentence is the design brief for the harness.**

Note what happened: CLAUDE.md wrote *a plausible reason*. The plan promoted a hedge to a premise, and then spent 1.5 h — "the highest-leverage 1.5 h in the plan" — on it.

Now measure the friction. From the same file, `CLAUDE.md:18`:

> `update.ps1` is now the normal path (preflight → version-sync → build → optional silent install+launch, **~30 s**)

and the v0.10.0 version-history row: *"New `update.ps1` (preflight → version-sync → build → optional silent install+launch; **26 s**)."*

**The build-install friction is thirty seconds.** A 30-second command is not a credible explanation for a 7-week, 4-minor-version deferral. The harness is optimising a 30-second cost, and the plan's arithmetic (a 1.6× → 1.2× multiplier "worth roughly 6 hours") only holds because it is applied to the *automated checks*, which is a legitimate but entirely different benefit.

**What the real reason looks like.** Three mechanisms, none of which the plan touches:

1. **The gate is the only action in the project with a negative expected payoff for the builder.** Building produces a version bump, a changelog row, and visible progress. Running the gate produces either confirmation (no new capability) or a result that invalidates months of work. Every deferral was locally rational.
2. **Agent-hours are free; Nic-hours are the binding constraint.** Any task that consumes only agent-hours can run tonight. Any task requiring Nic competes with a four-month-old, overdue client work and a broken backup (parent-supplied). The system will therefore *systematically* substitute agent-work for Nic-work — and "a well-scoped greenfield build" is precisely the maximum-agent-hours, zero-Nic-hours option available. That is the observed pattern, and it is a resource-allocation gradient, not a friction problem.
3. **The gate's inputs were never nominated.** `CLAUDE.md:162`: *"Test inputs | Nic to nominate one home-movie file + one film file for the validation run."* Open since 13 June. **The plan genuinely fixes this** for the image path (pick a folder, the app draws 10 at random, seeded) and deserves credit for it — see "What is well judged".

**Mechanism, part three: this document you are reading is the deferral.**

On 1 August 2026 the gate is still unrun. What was produced instead: a CHARTER, an ARCHITECTURE (53 KB), a STACK-DECISION, a 998-line UX-SPEC, a 1,275-line BUILD-PLAN, a 76-check `checks.json`, and a set of red-team reviews. That is a well-scoped, high-craft, zero-Nic-hours artefact produced in place of a six-minute action. **It is round five, and it has already consumed round five's agent-hours.** The plan opens by naming this pattern in F1 and then instantiates it.

Worse: this analysis now creates *sunk-cost pressure to proceed*. A 1,275-line plan is much harder to abandon on a failed verdict than a blank page would have been. The plan's failure branch is admirably honest ("roughly 4.5 hours spent to avoid ~50") — but it undercounts, because the ~40 hours already spent on the analysis are not in that number.

**What a plan that could not be deferred looks like.**

- **It is one page and one milestone.** Write the harness (1.5 h), write `run_gate.py` + `judge.html` (2.5 h), have Nic run it. Stop. Do not plan M1–M11 until a verdict file exists. The correct artefact for 1 August was a 4-hour plan, not a 58-hour one.
- **It has a date, not an hour count.** "M0-A verdict exists by 15 August 2026" is deferrable-but-visible. "58 hours" is not a commitment to anything.
- **It has a stop condition owned by something other than the planner.** A scheduled task that fires weekly and reports "verdict file: ABSENT, day 56" into a channel Nic reads. Or: the app itself refuses to open Images mode without a verdict (the UX-SPEC's Flow A already designs this — but it lands in **M10**, i.e. after everything it was supposed to gate).
- **It makes the gate the cheapest thing on the board, not the first thing on the board.** M0's Nic-cost is already excellent at 6 minutes. Its *agent* cost is 4 h of harness-and-probe work that must land before Nic can act. Reduce M0 to the harness + gate only (≈3 h) and move the five probes to M2.5 — they gate M3–M5, not M0-A, and bundling them delays the only thing that matters.

**Load-bearing vs decorative in this plan.**

| Load-bearing | Why |
|---|---|
| M0-A harness, `judge.html`, verdict schema | This *is* the gate. Everything else is downstream of it. |
| M0-B1 (`probe-ddcolor-flexible-inference`) | Go/no-go for the entire colour feature, ~1 h, decides whether M5–M9 exist |
| M1 licence quarantine | A real present exposure the charter names; independent of every other outcome |
| M2a `IMG_MP_GUARD` | The batch list is **broken in shipped v0.11.0 today**. This is a live user-facing bug. |
| M3 `{DEGRADE}` | The half of the charter's capability gap that has no licence risk, no footprint cost (if B2 is green) and no branch point |

| Decorative *relative to the charter* | Hours |
|---|---|
| M10 in-app Check mode — re-implements the M0 harness for an action policy caps at two runs | 5.0 |
| M9 three-way compare + provenance drawer + live regions | 6.0 |
| M8 controls, ribbon, refusal cards, panel copy | 6.0 |
| M7's C2PA + IPTC half (the sidecar half is load-bearing) | ~3.0 |
| **Total UI/provenance surface for a single-user app whose user is the developer** | **~20** |

That is 34% of the increment spent on presentation and record-keeping surfaces for an audience of one, in a project whose stated primary risk is that the one user will not run a six-minute test. The UX-SPEC is excellent work. It is also, on this reading, the most expensive expression of the deferral gradient in the whole set: 998 lines of design for screens that cannot be built until a gate that has not been run passes.

**Concrete change.** Split this plan in two and delete the second half until a verdict exists.

- **PLAN-A (ship now, ~8.5 h dev + 0.8 h Nic):** M0 (harness + M0-A + B1 only) → M1 → M2 → release as **v0.11.1**. This is defensible on its own: it fixes a live bug, closes a licence exposure, and produces the verdict artefact.
- **PLAN-B:** everything from M3 up is re-derived *after* the verdict, against the then-current source, with a fresh line-number index. Not "parked" — **not written yet**. A 1,275-line plan that must survive a gate it has not passed is an asset that decays (see J1).

---

## C3 — The headline feature is the artefact the charter says must not be primary, built with a model that cannot take a hint.

**Mechanism.**

`CHARTER.md:105` (rule R5): *"Colourisation ships as a clearly separate interpretive artefact alongside the mono restoration, **not as the primary**."*

The UX-SPEC honours this rigorously and well — the compare defaults to `Orig · Mono`, the artefact list labels the colour file `Colour — interpretation`, the badge tone is `interpretive` not `ok`, `ui-compare-default-orig-mono` makes the default a check. Good.

Now count what the secondary artefact costs:

| Cost | Attributable to colourisation |
|---|---|
| M5 | 10.0 h (the fat-tailed milestone, with a documented 12-hour escalation trigger) |
| M0-B1, B3 probes | ~1.5 h — both exist only for DDColor |
| M6's Pass B′, RAM constant `C`, guard text branch | ~3 h of the 7 |
| M7's `colour_derivative` role, chroma synthesis rows | ~1 h of the 6 |
| M8 `ColourisePanel`, refusals R-1/R-2, era control | ~2 h of the 6 |
| M9 two of three compare pairs, chroma meter | ~2 h of the 6 |
| Footprint | **980 MB of the 1,050 MB** |
| Risk | The single branch point in the plan; the only milestone that can be voided |
| **≈** | **~20 of 58 hours and 93% of the footprint** |

Strip colourisation and the increment is: SwinIR/SCUNet degradation removal (5 h), Real-ESRGAN (1.5 h), the sidecar (3 h), the licence quarantine (1.5 h), the live-bug fixes (3 h). Roughly 14 hours, ~186 MB, no branch point, no 980 MB blob, no Lab Expr chain, no guardrail breach, and it closes **the half of the charter's stated capability gap that has no interpretive risk** (`CHARTER.md:12`: "degradation removal (compression/noise artefacts on scanned or web-sourced stills)").

**The consistency attack.** The charter excludes LaMa with this reasoning (`CHARTER.md:60`):

> **LaMa's value *is* the brush.** Use Krita AI Diffusion or IOPaint standalone for the ~20–40 badly damaged photos: ~5 hours, versus building a mask canvas.

That is: *the capability requires human input the app cannot provide, therefore use a standalone tool.* Now apply the identical test to DDColor. From the charter itself (`:101`) and the UX-SPEC's own `ColourisePanel` copy (`§3.4`, which I read in full):

> *"It guesses. No hints, no reference photo, no palette. **You cannot tell it a colour.**"*
> *"It gets history wrong. Uniforms, flags, badges, a dress someone remembers. Those are facts and it has none. **Fix them by hand.**"*

"Fix them by hand" means Photoshop, Krita or Affinity. So the deliverable of this 20-hour, 980 MB feature is *an input to a manual process performed in a different application* — which is precisely the LaMa argument, and it was not applied. **The exclusion logic that killed inpainting kills colourisation, and nobody ran it.**

The deeper point: the one thing a *family* archive uniquely has, that no stock photo dataset has, is **living memory of the actual colours**. Nana's dress. The uniform. The car. DDColor is architecturally incapable of accepting that input — it is the one class of model that throws away the archive's unique advantage. The UX-SPEC is admirably honest about this and then builds it anyway.

**The honest alternatives, named concretely.** These are decisions for Nic, not defects. Options, with costs:

**Option A — Ship PLAN-A, put the ~50 remaining hours nowhere.**
Run M0, do M1 + M2, release v0.11.1, and finish the archive with the bought tools that (per `CHARTER.md:25`) are already finishing it in parallel. If the archive is the goal and commercial tools are completing it, the app's marginal contribution to the archive is approximately zero, and its real value is craft, learning and control — which is legitimate, but should be *named as the objective* rather than dressed as archive capability. `ROADMAP-next-round.md:27` raised this exact build-vs-buy checkpoint on 21 June, including *"set a 'good enough to actually use' bar so polishing doesn't become the project"*, and **the CHARTER does not answer it.** It acknowledges the parallel bought tools in the Time constraint and declines to draw the conclusion. That unanswered checkpoint is six weeks old.

**Option B — Spend the hours on the video path instead.**
The app's stated Objective (`CLAUDE.md:83`) is *video*: home movies, mostly interlaced tape. The archive is "a family photo **and home-movie** archive". On the video half:
- The gate has never run at all — not once, on any footage. Every logged video render is a ≤2 s, ~320×240 `testsrc` (`CLAUDE.md:24`).
- Restoration Tier-2 (RemoveDirt, DeScratch, MVTools MDegrain, DePan, DotKill) was **built blind** and is described by the project's own review as *"the highest-risk unverified code in the project"* (`ROADMAP-next-round.md:12`).
- There is no max-quality model tier for video and no video batch queue.
- Per `ROADMAP-next-round.md:88`, dust/scratch/deflicker is *"where CE can lead"* — the consumer AI tools do not do it.

This increment adds capability to the **photo** half — the half where Topaz Photo AI, DxO PureRAW, Lightroom and Photoshop (which ships colourisation) compete hard and cheaply — and leaves the **video** half, where the app is differentiated and where the code is unverified, untouched. **The increment chose the competitive half over the differentiated half.** Concretely: 58 hours spent on (a) running the video gate on real footage, (b) confirming the blind-built Tier-2 plugin APIs, (c) a real-footage video model tier, (d) extending the sequential batch queue to video, would deliver more archive value and more differentiation than DDColor.

**Option C — Buy the colourisation, build the restoration.**
Do M0 + M1 + M2 + M3 (degradation removal) + M4 + the sidecar, ship as v0.12.0 at ~186 MB with no branch point, and colourise the handful of photos worth colourising in Photoshop's neural filter or an online service. The charter already costs the equivalent trade for inpainting at ~5 hours for 20–40 photos. If the number of monochrome family photos worth colourising is under a hundred, this is the cheaper answer by an order of magnitude — and **the plan never counts that number.** Nowhere in any artefact is there an estimate of how many monochrome photos are in the archive. That is the single number that decides whether 20 hours of colour infrastructure has positive value, and it is not in the charter, the architecture, the UX spec or the plan.

**Concrete change.** Before any code: add one line to `CHARTER.md §0.1` — *"Monochrome photos in the archive: N"* — and count them. If N < ~100, Option C is the answer on arithmetic alone. Then answer the 21 June build-vs-buy checkpoint explicitly in the charter, with a "good enough to actually use" bar, as its author asked.

---

# MAJOR

## J1 — 58 hobby hours is 3–5 months of calendar. The plan's measured context half-life is 5 weeks and it has no expiry.

**Mechanism.**

The estimate is expressed in hours (58 dev, 3.3 Nic, range 50–75). It contains no calendar. That abstraction is what lets a multi-month project read as a fortnight.

Calibrate against the repo's own record. Nic *can* move very fast in bursts: v0.4 → v0.9 in ~10 days; v0.10.0 built across 17–18 July; v0.11.0 on 18 July. But the rate that matters is the recent one: **18 July → 1 August, fourteen days, zero versions, gate still unrun.** With a four-month-old and overdue client work (parent-supplied), a realistic hobby rate is 3–5 h/week, and 58 h is then **12–19 weeks — completion between November 2026 and January 2027**. At 2 h/week it is seven months. Even at the optimistic end, M5 (the 10 h fat-tailed milestone with a 12-hour escalation trigger) lands around week 6–8.

**Context half-life, measured, from this project.** `ROADMAP-next-round.md` was compiled 13 June, re-planned 21 June, and by 18 July — **five weeks** — required a bolted-on `📌 STATUS CORRECTION` block because reality had diverged on six separate points: Images mode had shipped and "is not on this roadmap at all"; batch had shipped ahead of its own gate; item 7 was largely done; item 3 had become a verification item rather than a build item; item 9 had shipped; and the gate item had silently changed meaning from "VALIDATE v0.9.0" to "VALIDATE v0.10.0". **Five weeks is the measured half-life of a planning document in this repo.** The BUILD-PLAN's execution window is 12–19 weeks.

**What specifically decays.** The plan's primary index is line numbers into a moving target. Its own admission (`BUILD-PLAN:9`):

> Line numbers are against the v0.11.0 source as staged. **They will drift as milestones land.**

`enhance_core.py` is 2,035 lines and this plan modifies four functions, one template, and adds four more. `app.js` is 1,340 lines across five regions. By M4 the M6–M11 line anchors are fiction; the plan mitigates with function names, which is right and helps, but the *tables* are addressed by line.

**The 76 checks decay worse, and the plan already knows why.** BUILD-PLAN §4.1 warns, about `build.ps1`:

> a gate that reports failure on a successful build is worse than no gate — **it trains you to ignore it.**

That warning applies verbatim to a half-executed 76-check suite six months from now: checks that go red for drift reasons are indistinguishable from checks that go red for defect reasons, and the response is to stop running the suite. And `full-suite-green` requires all 76 in a single run on the Windows host with zero SKIPPED — so partial progress can never be *banked*. There is no state between "not started" and "all 76 green in one sitting."

**What it costs.** The realistic outcome of a 1,275-line plan with a 5-week half-life and a 12–19-week window is a third STATUS CORRECTION document around M4, plus the specific pathology this project already exhibits: a stale but authoritative-looking artefact that a future session reads and trusts. `CLAUDE.md:123` documents exactly this — a docstring citing a discredited benchmark sat in the source for a month and the note says *"the docstring's numbers are what a future reader will find first."*

**Concrete change.**
1. **Put a calendar on the charter, not hours.** Two dates only: *M0-A verdict by <date>* and *v0.11.1 shipped by <date>*. Nothing else gets a date until the verdict exists.
2. **Give the plan an explicit expiry, in the plan.** Add to `BUILD-PLAN §1`: *"This plan's line-number index expires 8 weeks from authoring. If M3 has not started by 26 September 2026, re-derive §2 from source rather than trusting the anchors."* Cheap, honest, and it converts silent decay into a visible trigger.
3. **Make progress bankable.** Replace `full-suite-green` (all-76-in-one-run) with a per-milestone green requirement plus a `runlog.json` that records which checks were green against which git SHA. A suite you can only pass in one sitting is a suite you will never pass.
4. Reduce the committed plan to PLAN-A (see C2) so only ~8.5 h has to survive the gap.

---

## J2 — The footprint guardrail is unitless, underived, set to the answer, and `ddcolor_paper_tiny` is absent from every artefact.

**Mechanism, part one: the arithmetic flips on units.**

Exact byte counts, from ARCHITECTURE (HEAD-verified live): `ddcolor.onnx` **980,103,562 B**; `real_esrgan_x4.onnx` **69,539,503 B**. Sum = **1,049,643,065 B**. Add SCUNet (~70 MB) + SwinIR-M (~46 MB) if B2 is red → **~1,165,600,000 B**.

Now convert:

| | decimal GB (10⁹) | binary GiB (2³⁰) |
|---|---|---|
| DDColor + Real-ESRGAN | 1.050 | 0.978 |
| \+ SCUNet + SwinIR | **1.166 — BREACH** | **1.086 — PASSES** |

**The same numbers pass or fail depending on whether "GB" means 10⁹ or 2³⁰, and neither the charter nor the check says which.** `CHARTER.md:43` says "≤ 1.1 GB". `checks.json` says `footprint.ps1 -MaxDeltaGB 1.1`. PowerShell's native `1GB` literal is 2³⁰ — so a natural PowerShell implementation measures GiB and the plan's predicted breach silently evaporates. A guardrail whose verdict turns on an unstated unit convention is not a guardrail; it is a number that will be interpreted whichever way is convenient at the moment it bites.

**Mechanism, part two: the number has no derivation and was set to the answer.**

The charter states 1.1 GB as a hard guardrail with no reasoning. What it is *actually* protecting against is stated one clause later: *"A PyTorch sidecar is ~6.3 GB installed and is explicitly out of scope."* And the machine has ~522 GB free (`CLAUDE.md:110`), with an existing 2.07 GB AI pack already installed. So disk is not scarce and 1.1 GB protects no resource.

What it does is sit **5% above the known cost of the chosen models** (1.05 GB). A budget set just above the price of the thing you already decided to buy is not a constraint on the decision; it is a post-hoc ratification of it. The plan then flags, on the day it was written, that the budget will be breached (`BUILD-PLAN:471`) and offers three escapes including *"take the breach to Nic as an explicit decision."* A guardrail expected to breach at authoring time, with a renegotiation path pre-written, is theatre.

**Mechanism, part three: `ddcolor_paper_tiny` is nowhere.**

I grepped every artefact in the workdir for `tiny`, `paper_tiny`, `ddcolor_paper`, `modelscope`. **Zero hits.** The DDColor family ships a tiny variant at roughly 220 MB. It is not considered, not rejected, not mentioned.

Why not — the mechanism is visible in the artefacts. All DDColor sourcing traces to a single source: FaceFusion's re-hosted `models-3.0.0/ddcolor.onnx` (`ARCHITECTURE.md:75`, `:377`). And `BUILD-PLAN:124` flags honestly:

> **Guess flagged:** I am assuming the upstream DDColor project publishes no first-party ONNX and that the facefusion re-host is the only practical source. **That was not verifiable this session (GitHub release listings were blocked.)**

So the model *selection* — 980 MB, the single largest cost item and 93% of the footprint — was made from one third-party re-host, during a session in which upstream research was blocked, and no variant search was performed.

**What it costs.** Choosing the 220 MB variant, if it exists in ONNX form, would:
- **Remove the guardrail breach entirely** (0.186 GB → 0.30 GB total delta), deleting the whole M11 negotiation.
- **Shrink the constant RAM term `C`.** ARCHITECTURE:169 explains `C` is the ONNX load: the proto parse of a 980 MB file is *"file + proto ≈ 2 GB transient"* plus ORT's session copy ≈ 3 GB. At 220 MB that term is roughly 700 MB. That in turn changes M0-B4, changes M6's guard re-fit (2 h), and materially widens the set of images on which colourise-on is permitted rather than refused.
- **Reduce or remove J5's co-resident VRAM risk.**
- **Make the M5 escape hatch tractable.** Graph surgery on a 220 MB artefact, and hosting the derived blob, is a different proposition from 980 MB.
- Cost: unknown quality delta — which is *exactly what B1 would answer for free*, since both variants go through the identical `flexible_inference` call.

**Concrete change.**
1. **Add a sixth M0 probe** (`probe-ddcolor-variants`, ~1 h): resolve what DDColor ONNX artefacts exist upstream and at any re-host, their byte sizes and their licences. This is the same document-audit discipline M1 already applies. If `ddcolor_paper_tiny` exists in ONNX, make model size a shipped user choice with **tiny as the default** and the large as an opt-in fetch that is not counted in the base install.
2. **Fix the guardrail's definition or replace it.** Either state the unit and the derivation in `CHARTER.md:43` (`≤ 1.1 GiB = 1,181,116,006 bytes, because …`), or — better — replace a meaningless byte budget with the constraint that actually matters and is cleanly checkable:
   > *No second runtime. No `torch`, no second Python interpreter under `bin/`, no new native runtime DLL. Model weights are ONNX only and are itemised in `LICENCES.md`.*
   That is what the charter is really enforcing, it is grep-able, it cannot be renegotiated by rounding, and it does not flip on a unit convention.

---

## J3 — Abandonment: nothing installs between M2 and M11, and M5-without-M6 emits the charter-forbidden artefact.

**Verification of the plan's own claim first.** The plan advertises that M1+M2 ship as v0.11.1 if the gate fails twice. I checked the dependency graph:

- M1 `depends-on`: M0 (`gate-verdict-present` **only**)
- M2 `depends-on`: M0 (`gate-verdict-present`)
- M1 files: `core/ai_deps.py`, `core/enhance_core.py:722-730`, `ui/index.html`, `ui/app.js`, `LICENCES.md`, `tools/checks/licence_gate.py`
- M2 files: `ui/app.js`, `ui/app.css`, `ui/index.html`
- Neither touches anything M3+ introduces.

**The claim is verified.** M1+M2 are genuinely independent of the verdict's *outcome* and of every later milestone. This is good design and I credit it below.

**Valley 1 — nothing reaches the installed app for 40 hours.**

M11 is the only milestone that does version sync, `installer.iss`, `build.ps1` and install. Milestones M3 through M10 — **40 of the 58 hours, i.e. 2–4 months of calendar per J1** — produce nothing Nic can use. The installed build on his machine stays at v0.11.0 for the entire span while the working tree diverges progressively from it.

That is self-defeating given the plan's own framing: the whole rung-1 harness exists *because* dev ≠ installed, and the anti-deferral argument is that Nic should be able to exercise real capability cheaply. Stop anywhere in M3–M10 and the delivered artefact is v0.11.0 with a repo full of half-finished work — the exact state that produced the STATUS CORRECTION on the last roadmap.

**Fix:** ship at every natural boundary. M3 alone (degradation removal) is a genuinely useful, licence-clean, zero-branch-point release — **v0.11.2**. M4 folds in. M6+M7 is **v0.11.3**. Make M11 a formality rather than the only door. This costs perhaps 1 h per release (version sync is already automated by `update.ps1`) and converts a 4-month valley into four shippable steps.

**Valley 2 — M5 without M6 is a charter violation with the safety catch off.**

Trace the artefact contract. R5 (`CHARTER.md:105`) requires colour to ship *"as a clearly separate interpretive artefact alongside the mono restoration, not as the primary."* The thing that makes that true is **M6** — `render_photo_pipeline()`, Pass A/B/B′, the restoration master, the two-derivative output. M7 adds the provenance record. M8 adds the `interpretive` badge and the honesty copy. M9 adds the compare that makes mono the default view.

**M5 lands before all of them.** M5 inserts `{COLOURISE}` into `VPY_IMAGE_TEMPLATE` and, per its own file list, touches `ui/index.html` and `ui/app.js` — i.e. the control is exposed. Between M5 and M6, turning it on produces:

- **one** file — a colourised upscale
- with **no** mono primary beside it
- **no** preservation master
- **no** sidecar, **no** C2PA, **no** IPTC term
- **no** `interpretive` label, **no** era warning, **no** "it guesses" copy
- and it is written into the user's output folder as the app's normal `[enhanced]` result.

That is colour as the sole, unlabelled, unrecorded primary output: the precise state R5 forbids and the precise state the whole provenance argument exists to prevent. The plan's rollback for M5 is *"`imgColourise` defaults off."* **The only thing standing between the increment and a charter violation is that the user does not tick a box that the milestone deliberately adds to the UI.**

**Fix (cheap, one guard):** M5's `_image_colourise_stage()` raises unless invoked through the orchestrator's `_stages` path, and the `imgColourise` control is not added to `index.html` until M8. The colour engine can be built, probed and validated (`colour-expr-matches-groundtruth` runs headlessly) without ever being reachable from the UI. Add a check: `colour-unreachable-without-orchestrator`.

**Valley 3 — M6 is the least atomic milestone in the plan.** Seven hours containing four unrelated contract changes: the orchestrator, the `IMAGE_RAM_FACTOR` scalar→function re-fit, the `BATCH_SEC_PER_MP` shape change (an explicit *UI↔engine contract change* per BUILD-PLAN:339), the guard error-text branch, and the batch integration. Stop halfway and the batch ETA is silently wrong. Split it: M6a orchestrator + master (with `master-roundtrip-bitexact`), M6b RAM/ETA/guard re-fit.

---

## J4 — Gate validity: the sampling frame is unspecified, and n=10 gives ~17% false pass / ~35% false fail.

This is the strongest of the objections that appear nowhere in the artefacts. Two parts.

**Part one — the sampling frame decides the answer and is not specified.**

The gate draws **10 at random from a folder Nic picks** (UX-SPEC C2: *"Drawn at random from {folder}"*; BUILD-PLAN:48: *"draws 10 at random from a recorded seed"*). The only filter is "readable image".

But the charter's capability gap (`CHARTER.md:12`) is specifically: *colourisation of **monochrome family photos** and degradation removal on **scanned or web-sourced stills***.

A folder of "family photos" in 2026 is overwhelmingly **modern digital captures** — phone JPEGs, digital camera files — which are already sharp, already colour, already 12–48 MP, and for which a 4× DAT upscale is pointless at best and plastic at worst. Point the gate at that folder and it will very likely return "prefer the original", for reasons that have **nothing to do with whether this pipeline helps the photos this increment is for**. The verdict then blocks M3–M11, forces one re-tune, fails again, and stops the project — on a sample that never contained the target population.

The converse is equally bad: point it at a folder of degraded scans and it may pass for reasons that do not generalise to the archive.

**The plan spends extraordinary care on the *precision* of this measurement** — seeded selection, structural blinding, `left_is` recorded per pair, undo that cannot fish, `ms_to_decide`, the display kernel recorded, `gate-blind-protocol` asserting the payload carries no identifying string — **and says nothing at all about its validity.** A perfectly blinded, perfectly auditable measurement of the wrong population is still the wrong answer, and it is being used as a hard block on 50 hours.

**Part two — n=10 is statistically far weaker than the plan's crisp 7/10 threshold implies.**

With one judge, ten forced choices, threshold ≥7:

- If the pipeline is **worthless** (p = 0.5): P(pass) = 176/1024 = **17.2%**. A coin-flip pipeline clears this gate roughly one time in six.
- If the pipeline is **genuinely good** (p = 0.7): P(pass) = **65.0%**. A genuinely helpful pipeline **fails this gate 35% of the time.**

Now read the plan's re-tune policy against those numbers (`BUILD-PLAN:75–79`): one re-tune permitted, exactly one; a second failure means *"the charter's own premise … is falsified"* and the project stops; and the schema records `run_id` and `changed_variable` *"so a 'keep re-running until it passes' pattern is visible in the file rather than hidden."*

That framing treats re-running as suspect. But with a 35% false-negative rate, **re-running after a failure is the statistically correct response, not gaming.** The plan has built a policy that punishes the right behaviour, on top of a statistic whose noise it never quantifies. And the "exactly one re-tune" rule additionally confounds two different things — changing a variable (a genuine intervention) and re-sampling (a noise correction) — which the verdict schema cannot distinguish.

**What it costs.** A 17% chance the gate green-lights 50 hours of work on a pipeline that does nothing, and a 35% chance it kills a project that works. Combined with an unspecified sampling frame, the gate's actual information content is much lower than its ceremony suggests.

**Concrete change.**
1. **Specify the cohort and record it.** Add to the verdict schema a required `cohort` field, and to C2 a required selection: `scanned monochrome print` / `scanned colour print` / `digital original` / `web-sourced`. The gate must be run on the cohort the increment targets. `gate-verdict-passed` should reject a verdict whose cohort is `digital original` — a 4× upscale of a modern phone photo is not the question this project is asking. This is one dropdown and one schema field.
2. **State the operating characteristics in the plan.** One sentence: *"At n=10, this gate passes a worthless pipeline 17% of the time and fails a genuinely good one 35% of the time."* That is not a reason to abandon it — a noisy human gate beats a metric that rewards hallucination — but it must be stated so the threshold is not read as precision it does not have.
3. **Distinguish re-sample from re-tune.** Permit one *re-sample* (new seed, same settings, same cohort — a noise correction, and the two runs can be pooled to n=20, which halves the error rates) **and** one *re-tune* (one changed variable). Record which it was. Pooling two runs of 10 costs 6 extra minutes of Nic's time and roughly halves both error rates — the single cheapest accuracy improvement available anywhere in this plan.
4. Increase n to 12–15 if Nic's patience allows; at n=15, threshold ≥10, the false-pass rate drops to 5.9%.

---

## J5 — The sixth gating unknown is not probed, and it fails 25 hours in.

**Mechanism.** `ARCHITECTURE.md:140`, in its own list of things it does not know:

> Actual **VRAM** for a ~980 MB fp32 graph at 512² on a 12 GB card **with other stages resident**.

M0-B probes five unknowns. This is not one of them. B4 (`probe-image-ram-constants`) measures `vspipe`'s **system RAM** working set, explicitly (*"sample `vspipe.exe` peak working set"*). B1 creates a DDColor session **alone**. The plan's "Explicitly not probed in M0, with reasons" paragraph (`BUILD-PLAN:95`) covers TRT's DFT kernel, the facefusion licence audit and `ui/app.js` — it does not mention VRAM.

**Why the risk is real and not hypothetical.** The accepted M6 architecture is Option 3, and its Pass B′ is (`BUILD-PLAN:325`):

```
Pass B'   master → {COLOURISE} → {UPSCALE} → {RESIZE}
```

Both stages live in **one `.vpy`, one `vspipe` process**. VapourSynth constructs and holds every filter instance for the script's lifetime, so the DDColor ORT-DML session (~1 GB of fp32 weights plus activations) and the Real-ESRGAN/DAT session (measured ~910–926 MiB peak at tile 256 on an idle card, per `CLAUDE.md:122`) are **co-resident**. On a 12,282 MiB card that is comfortable when idle — and `CLAUDE.md:121` records a real measurement that started *"with only ~750 MB free"* because Plex was transcoding on the same GPU. The same file records that GPU contention already produced one thoroughly misleading benchmark that sat in a docstring for a month.

**What it costs.** The failure arrives during M5→M6 integration, roughly 25 hours in, after M3, M4 and M5's 10-hour Expr chain are complete. It presents as an OOM or a DML allocation failure inside a `vspipe` subprocess, surfacing to the user as ffmpeg's *"invalid data on pipe:0"* — the exact opaque failure mode `_image_upscale_stage` already has a guard for. Diagnosing it late costs hours; the mitigations (split Pass B′ into two `vspipe` invocations, or use the tiny model per J2) are cheap *if decided early* and expensive as a late redesign of the accepted architecture.

**Concrete change.** Extend B1 by about 20 minutes of work: after creating the DDColor session, construct the upscale `inference()` in the same script, pull one frame through both, and sample peak VRAM via `nvidia-smi` on an **idle** card (the project's own hard-won rule: *"Benchmark GPU work on an idle card or don't benchmark it"*). New check:

```
id: probe-colourise-upscale-coresident-vram
claim: A single .vpy holding both a 512² DDColor fp32 session and the 4× upscaler
       at tile 256 pulls a frame on an idle RTX 4080 with peak VRAM under 10 GB.
tags: [milestone:M0, behaviour, host:windows, rung:dev-frozen, gating]
```

If it fails, the answer is known before M5 starts: two `vspipe` passes, or the tiny model.

---

## J6 — M1 removes the app's only live-action video upscaler for a licence that permits Nic's actual use. This is a decision for Nic.

**Not a defect — a trade the charter made that the plan should surface rather than execute silently.**

**Mechanism.** M1 deletes `2xLiveActionV1_SPAN` (CC-BY-NC-SA-4.0) and, deliberately, replaces the `if m == "liveaction2x":` branch with a `RuntimeError` — *"Do not silently fall through to another model"* (`BUILD-PLAN:112`). That is the right call *given* the removal.

But note what is being removed. From `ui/index.html:321`, which M1 also rewrites: *"For home movies/films use **Live-action 2×**…"*. SPAN is the app's **only real-footage video upscaler**. What remains for video is `animevideo2x` and `cugan2x` — and `ROADMAP-next-round.md:46` states plainly: *"The bundled AI models are **anime-trained** … they under-perform on live-action."* So M1 leaves the video path, which is the app's stated Objective and half the archive, with only models the project's own research says are wrong for the content.

**And the licence analysis is subtly over-stated for Nic's actual position.** `CHARTER.md:36` argues: *"NC applies to *use*, not just distribution, so runtime download does not cure it."* True — but Nic's use is a personal family archive, which **is** non-commercial, and CC-BY-NC-SA permits it. The exposure is real in exactly two scenarios: (a) Comet Enhancer is publicly distributed, or (b) CE output is used in client work. Neither has a date, a plan or a commitment anywhere in the artefacts; the charter says only that Nic *"has chosen to keep the open-source option alive."*

So M1 pays a **certain, present, product cost** (the video path loses its only appropriate model) for an **uncertain, undated future option**.

**Framed as a decision, with options:**

- **(a) Remove now** — the charter's current choice. Cost: video upscaling regresses to anime models for an unknown period. Benefit: the tree is clean whenever the public-release question is answered, and the grep gate has something to guard from day one.
- **(b) Quarantine rather than delete** — keep the model behind an explicit `personalUseOnly` flag, add it to `licence_gate.py` as a single allowlisted entry with a **recorded expiry date**, and have the build emit a warning naming the licence. Cost: the gate has an exception, which weakens it. Benefit: no product regression; the decision is deferred visibly rather than paid for now.
- **(c) Sequence it** — find and ship a Tier-1 live-action video model *first*, then remove SPAN in the same release. Cost: unknown search effort, and it re-opens video model work this increment excluded. Benefit: no regression and no exception.

My read: **(b) with a hard expiry** is the honest answer for an app with one user and no distribution plan — it keeps the licence discipline visible without paying a product cost for an option that has no date. But this is Nic's call, and (a) is defensible if he genuinely intends to publish. What is *not* defensible is executing (a) inside a milestone whose stated goal is "licence quarantine" without the product regression being named. **Add it to M1's failure/consequence section explicitly**, and add a line to the release note: *"Live-action 2× has been removed. For home-movie upscaling, use \<X\> until a replacement ships."*

---

# MINOR

## m1 — M10 (5.0 h) rebuilds in-app what M0's harness already does.

M10 promotes `tools/gate/run_gate.py` to `core/gate.py` and re-implements screens C1–C5 in the app UI. Its stated value is that the gate can be re-run without a terminal. But the plan's own policy permits **exactly two** gate runs total (initial + one re-tune, then stop) — one of which has already happened via the harness by the time M10 begins — and the plan states outright that *"The M0 harness remains the fallback path for running the gate, so removing Check mode does not remove the ability to re-run the gate."* Five hours for at most one future invocation of a capability that already exists.

The one thing M10 *would* genuinely add is UX-SPEC Flow A's opening behaviour — the app refusing to unlock Images mode without a verdict, and the permanent "not done" badge. That is the actual anti-deferral mechanism in the whole design, and it is scheduled **eleventh, after everything it was meant to gate**. Either move that one narrow behaviour (verdict-file check on launch + lock line + badge) forward into M2 where it costs ~1 h and does its job, or cut M10 and save 5 h. Do not do both halves late.

## m2 — The C2PA half of M7 has no reader.

The sidecar JSON is genuinely load-bearing: it satisfies charter criterion 3 (reconstructability) on its own, it is inspectable, and it survives. The embedded-manifest half is roughly 3 of M7's 6 hours (the schema is 1.5 h, the write path 1.5 h, *"C2PA + PyInstaller 2 h, IPTC 1 h"*) and it buys:

- a **self-signed** manifest that C2PA Verify displays as *"signature is not from a known certificate list"* — the plan is honest about this and requires the UI to say so;
- embedded in files whose actual distribution channels — WhatsApp, email attachments, Facebook, prints, Google Photos — **strip or re-encode metadata**, so the manifest does not travel;
- for an audience of one, who is also the person who wrote the pipeline.
- plus a PyInstaller `--collect-binaries` trap for a Rust `.pyd`, and a `rung:built` check that exists solely to catch it.

The plan's own risk note — *"a user who believes they have a trusted provenance chain and does not is **worse off** than one with no manifest at all"* — is correct and applies to the only user.

**Concrete change:** ship the sidecar + the IPTC terms (cheap, and `digitalSourceType` is the part with a genuine external standard behind it); defer C2PA embedding to a follow-up with a stated trigger (*"when CE is publicly distributed, or when a trusted signing certificate exists"*). Saves ~2 h and one frozen-build trap. Charter criterion 3 remains fully satisfied.

## m3 — The v0.11.1 escape hatch has an unnamed release dependency.

The plan advertises M1+M2 → v0.11.1 as the cheap outcome on a failed gate (`BUILD-PLAN:79`, and again in the §6 sequencing diagram). But `version-sync`, `installer.iss`, `build.ps1` and the release note are all owned by **M11**, whose `depends-on` is `all`. The v0.11.1 branch therefore needs a release step the plan does not name or cost. It is small — `update.ps1` already auto-syncs `installer.iss` from `APP_VERSION`, so perhaps 1 h — but it is missing from the one branch the plan holds out as its low-cost exit. Add "M11-lite" to the M0 failure branch with its own 1 h and its own three checks (`version-sync`, `build-exits-zero-with-stderr-redirected`, `licence-no-nc-model-ids`).

## m4 — Criterion 1 says "in the installed app"; one check of 76 runs at `rung:installed`.

`CHARTER.md:15` requires the photo to be colourised *"end-to-end **in the installed app**"*. The plan's entire testing strategy is rung-1 `dev-frozen`, which exists precisely to **avoid** the installed app (`sys.frozen = True` shim against the real `%APPDATA%` pack). Tag counts from `checks.json`: `rung:data` 31, `rung:dev-frozen` 18, `rung:built` 2, **`rung:installed` 1** — and that one is `footprint-delta-under-limit`.

The harness is the right engineering decision and I am not arguing against it. But it means the charter's "in the installed app" phrase is satisfied by nothing except a disk-size measurement. Either relax the criterion to "in the frozen build" (honest, and what the plan actually delivers), or add one `rung:installed` end-to-end check at M11 that runs the installed exe against one real photo and asserts the two artefacts and two sidecars appear. The latter is ~30 minutes and closes the loop the charter asked for.

---

# What is genuinely well judged

I was asked not to manufacture critique. These are real strengths and several are better than the surrounding industry norm:

1. **The pipeline contract (R1–R5) precedes the models.** Writing the ordering rules, the chroma-only invariant and the "one model per perceptual attribute" rule *before* any model is chosen is the single best decision in the charter, and it is what makes F3 (naive chaining) a solved problem rather than a discovered one.
2. **The metrics discipline is correct and rare.** *"NR-IQA cannot detect hallucination — it rewards it"* is right, it is enforced (no check uses an NR score as accept/reject), and the re-degradation DISTS guard as a *refusal* rather than an optimisation target is the correct shape. Most projects get this exactly backwards.
3. **The `tile_kw` argument in M5 is excellent.** Identifying that copying `_image_upscale_stage`'s tiling idiom into the colouriser is *"a correctness bug, not a tuning mistake"* — because `overlap=16` cross-fades the seam, not the decision, producing a patchwork that scores *better* on NR metrics — is a genuinely non-obvious catch that would have cost days to find empirically.
4. **The licence work (M1) is thorough and correctly sequenced.** *"A licence gate installed after the models is a gate that has never guarded anything"* is exactly right, and writing `licence_gate.py` in Python rather than grep because *"Windows has no grep and a gate that only runs in the analysis container is a gate that does not run on the machine that ships"* is the kind of detail that separates a real gate from a decorative one.
5. **`batch-list-renders-no-throw` must fail against v0.11.0 before it passes.** Requiring a behaviour check to go red first is the discipline that makes a suite mean something, and the plan applies it to the one check where it matters most.
6. **The gate's input problem is solved.** "Nic to nominate one home-movie file and one film file" has been open since 13 June. Replacing it with "pick a folder, the app draws 10 at random, seeded" removes a decision Nic was never going to make. That is the best single design move in the UX-SPEC.
7. **The M1/M2 independence from the *outcome* of the gate is right and I verified it holds.** Blocking a licence fix and a live crash fix on an aesthetic verdict *would* be incoherent, the plan says so, and the dependency graph actually supports the claim.
8. **The UX-SPEC's `ColourisePanel` copy is the most honest interface text I have read in this class of tool.** "It guesses." "You cannot tell it a colour." An era control whose own hint admits it is inert metadata capture. That refusal to ship a placebo knob is genuinely admirable — and it is also, per C3, the strongest available argument that the feature should not be built at this scale.
9. **The refusal-vs-error distinction, across four axes, with `ui-refusal-offers-resolve-to-controls` making "offers must be real" mechanically checkable**, is excellent — and it is directly motivated by a real shipped defect (the MP guard telling the user to raise a limit that did not exist for a month).
10. **`master-roundtrip-bitexact` and `settings-v011-vpy-byte-identical`.** Both protect measured, hard-won properties (PSNR ∞ vs 27 dB on the y4m hop; the proven v0.11.0 graph) against exactly the changes most likely to break them silently. Capturing the golden `.vpy` *before* the backend split is the right order of operations.

---

# The three decisions this needs from Nic, stated cleanly

Everything above reduces to three questions the artefacts cannot answer for him.

**Decision 1 — Is the objective the archive, or the craft?**
`ROADMAP-next-round.md` asked this on 21 June and it is still unanswered. The charter acknowledges that the archive is being finished with bought tools in parallel and does not draw the conclusion. If the objective is the archive, Option A or B in C3 dominates. If the objective is craft, control and learning — a legitimate answer — then say so in the charter, and the 58 hours need no ROI justification at all, but they also should not be spent on the half of the product where commercial tools compete hardest. **This decision changes the answer to everything else.**

**Decision 2 — How many monochrome photos are in the archive?**
This number is absent from every artefact and it decides C3 arithmetically. Under ~100 and the colour tier is not worth 20 hours and 980 MB against a per-photo manual alternative. Counting takes minutes.

**Decision 3 — Plan-A now, or the full 58?**
- **Plan-A** (~8.5 h dev, 0.8 h Nic): M0 harness + gate + B1, M1, M2, ship v0.11.1. Produces the verdict artefact, fixes a live crash, closes the licence exposure. Everything from M3 up is re-planned *after* the verdict, against then-current source.
- **Full 58**: commits 12–19 weeks of calendar and a 1,275-line plan with a measured 5-week half-life to a path whose headline feature has never been seen by the person who has to like it.

The plan already contains the machinery for Plan-A — it is the M0-failure branch. The recommendation is to take that branch **on purpose, before the gate runs**, rather than only as a consolation for failing it.
