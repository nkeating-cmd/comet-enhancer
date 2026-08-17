# BUILD-READINESS — Comet Enhancer PhotoLab (app-dev-pm Phase 3.5)

**Date:** 1 August 2026 · **Probed from:** cloud session via Desktop Commander against the dev machine
**Status:** **NOT READY.** Four blockers, one of which invalidates a charter claim.

> Phase 3.5 probes directly from the parent terminal rather than through a sub-agent — mechanical
> checks are faster and more reliable that way. Everything below is an executed command's output,
> not an inference. Where a probe was inconclusive it says so.

---

## 1 · Toolchain — measured

| Tool | Result | Verdict |
|---|---|---|
| `py -3.12` | **Python 3.12.10** | OK |
| `pip` | **26.1.1** | OK |
| `node` | **v26.4.0** | OK |
| `npm` | **11.17.0** | OK |
| `git` | present on PATH | OK |
| `semgrep` | **ABSENT** | BLOCKER |
| `pip-audit` | **ABSENT** | BLOCKER |
| `gitleaks` | **ABSENT from PATH** | BLOCKER (known: it exists but is only reachable by absolute path, so any check invoking it bare returns a false green) |
| `osv-scanner` | **ABSENT** | flag |

**Host Python packages already present** — this is better news than expected:
`numpy 2.4.6` · `onnxruntime 1.20.1` · `opencv-python 4.13.0.92` · `opencv-python-headless 4.11.0.86` · `pillow 10.4.0`.

That means the host-side ground-truth harness the colour maths depends on — `lab-groundtruth-selftest`
and the float-plane extraction harness that three other checks are built on — has **its dependencies
already met**. M5's largest costed risk is smaller than the plan assumed.

**Not present, and needed later:** `onnx` (only for the graph-surgery escape hatch) and
`c2pa-python` (M7 — pin `0.37.2`, parent-verified against the PyPI index this session).

---

## 2 · BLOCKER 1 — the vs-mlrt model pack has no SwinIR and no SCUNet

**This resolves M0 probe `probe-vsmlrt-models-present` early, and the answer is RED.**

Listing of `%APPDATA%\CometEnhancer\bin\vs\vapoursynth64\plugins\models\`:

```
cugan   custom   dpir   liveaction   photo   RealESRGANv2   rife   waifu2x
```

There is **no `scunet/` and no `swinir/`**.

**What this invalidates.** `CHARTER.md` §0.3 and `ARCHITECTURE.md` §B both state that SwinIR/SCUNet
degradation removal is "already native in `vsmlrt.py`… **zero new plumbing**". The *enum* is native;
**the weights are not installed.** `ai_deps.py` needs new fetch steps, with the same
`_resolve_asset` / `.part` → `os.replace` treatment as every other model — which is precisely the
download path the security audit rates SC-1 Critical for having no integrity verification.

**Knock-on effects, all real:**

- The "zero new plumbing" line in the charter and the architecture is now wrong and must be corrected.
- The footprint arithmetic RT-3 flagged is confirmed live: SCUNet (~70 MB) + SwinIR-M (~46 MB) are
  genuinely *additional*, so the total lands at ~1,165,600,000 B — which **breaches** at 1.166
  decimal GB and **passes** at 1.086 GiB. The unit is now load-bearing, not pedantic.
- M3's effort estimate assumed a fetch that was already done. It is not.

---

## 3 · BLOCKER 2 — `app-dev-pm`'s scripts are not on this machine

`Projects\App Development\app-dev-skills\app-dev-pm\` contains `SKILL.md` and `references\` only.
**There is no `scripts\` directory** — so neither `security_gate.py` nor `setup-project.py` exists on
Windows.

Every command in `APP-NEXT-STEPS-2026-07-25.md` §Portfolio and in the PhotoLab plan's own §4 that
starts `py -3.12 app-dev-pm\scripts\...` **cannot run**. The `--probe` step the whole gated-build
plan is described as depending on has never executed on this machine, which is consistent with
blocker 1 above: nobody has run it, so nobody found the missing scanners either.

---

## 4 · BLOCKER 3 — Milestone 0's harness does not exist

The session was Plan-only, so `tools/gate/run_gate.py`, `judge.html`, `tools/checks/grep_gate.py`
and `tools/harness/planes.py` are **specified in `BUILD-PLAN.md` and not written**. 54 of the 125
checks reference tooling that is not yet on disk. This is expected and correct for Plan-only — it is
listed here so "prepare for build" is not mistaken for "ready to run checks".

---

## 5 · BLOCKER 4 — the gate itself, which only Nic can clear

Milestone 0-A is a blinded forced-choice judgement of ten real family photos through the **installed**
v0.11.0. It has been the number-one next action since 13 June and is unrun on 1 August. No amount of
preparation moves it. **~2 hours of Nic's time; nothing downstream starts until it exits.**

---

## 6 · What "ready" would look like

1. Answer **OD-1** — is colourisation worth ~20 of 75 hours and 980 MB? The deciding number is *how
   many monochrome photos are in the archive*, and no artefact records it. Count them first.
2. Correct the SwinIR/SCUNet claim in `CHARTER.md` §0.3 and `ARCHITECTURE.md` §B, and add the fetch
   to `ai_deps.py`'s milestone.
3. Get `app-dev-pm/scripts/` onto the machine, then run `security_gate.py --probe` and install
   `semgrep` + `pip-audit`; make `gitleaks` reachable by absolute path in every check that calls it.
4. `pip install c2pa-python==0.37.2` (M7). `onnx` only if the escape hatch is taken.
5. Nic runs the gate.

Steps 1 and 5 are Nic's. Steps 2–4 are mechanical and can be done in one sitting once step 1 says go.

---

## 7 · Free wins available now, independent of every decision above

Both are already-broken things in the shipped build, neither depends on OD-1, and together they are
well under an hour:

- **`IMG_MP_GUARD` is undeclared** — `ui/app.js:539,547,548`, file is `"use strict"`,
  `IMG_4X_MODELS = ["photo","scan"]` at `:284`. The batch list throws a `ReferenceError` on the
  default model today. The fix is written in the file's own comment at `:281-283`: use `imgMaxMp()`
  (`:286`). While in there, `f.mp * 16` hardcodes 4× and should read `IMG_MODEL_SCALE` (`:285`).
- **`2xLiveActionV1_SPAN` (CC-BY-NC-SA) is in the shipping set** and non-commercial binds *use*, not
  just distribution. It has to come out of any build intended to go public — which is the option Nic
  chose to keep open on 1 August.

_Last updated: 2026-08-01_
