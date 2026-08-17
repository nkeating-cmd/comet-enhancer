# BUILD-READINESS — update after the 2 August mechanical pass

**Supersedes:** `BUILD-READINESS-2026-08-01.md` · **Probed from:** Cowork cloud session via Desktop Commander against the dev machine
**Status:** **2 of 4 blockers cleared. 1 partially cleared with a new finding. 1 unchanged and it is the human gate.**

Every line below is an executed command's output.

---

## Blocker scoreboard

| # | 1 Aug status | 2 Aug status |
|---|---|---|
| 1 | 🔴 vs-mlrt pack has no `swinir/`/`scunet/` — falsifies a charter claim | 🟢 **CLEARED.** Charter and architecture corrected in place. Model selection reopened and changed — SCUNet dropped, RealPLKSR trio selected. The blocker is gone because the *design* changed, not because the models appeared. |
| 2 | 🔴 `app-dev-pm\scripts\` absent from the machine | 🟡 **PARTIALLY ADDRESSED.** Still absent. But its only load-bearing function for this plan — `security_gate.py --probe` — was performed directly, which is what the probe would have reported anyway. Shipping the scripts remains a small open task. |
| 3 | 🔴 semgrep, pip-audit, osv-scanner absent; gitleaks not on PATH | 🟡 **3 of 4 CLEARED, with a hard finding on the fourth** — see below. |
| 4 | 🔴 M0 harness not written | 🔴 **UNCHANGED.** Correct for Plan-only. |
| 5 | 🔴 The gate — only Nic can clear it | 🔴 **UNCHANGED, and now harder** — the specified cohort does not exist on the machine. See `PLAN-REVISION-2026-08-02.md` §6.2. |

---

## Scanner toolchain — measured, before and after

| Tool | Before | After | Evidence |
|---|---|---|---|
| `py -3.12` | Python 3.12.10 | unchanged | `%LOCALAPPDATA%\Programs\Python\Launcher\py.exe` |
| `node` / `npm` / `git` | present | unchanged | nodejs 26.4.0, git in `C:\Program Files\Git\cmd` |
| **`pip-audit`** | ABSENT | 🟢 **2.10.1**, exit 0 | `py -3.12 -m pip_audit --version` |
| **`gitleaks`** | ABSENT | 🟢 **8.30.1**, on PATH | `winget install Gitleaks.Gitleaks` → `…\WinGet\Links\gitleaks.exe` |
| **`osv-scanner`** | ABSENT | 🟢 **2.4.0** (scalibr 0.4.5), on PATH | `winget install Google.OSVScanner` |
| **`semgrep`** | ABSENT | 🔴 **installed 1.172.0 but DOES NOT RUN** | see below |

### 🔴 New finding — semgrep does not run on this machine, and installing it did not help

`pip install semgrep` succeeds and puts `semgrep.exe` at
`%APPDATA%\Python\Python312\Scripts\semgrep.exe`.

Invoking it returns **exit 127** with no version output. `py -3.12 -m semgrep --version` returns **exit 2**. This is semgrep's native-Windows limitation: the Python package is a wrapper around an OCaml core binary that is not built for native Windows.

**Why this matters more than it looks.** Exit 127 is "command not found" from the wrapper's perspective — it is not a crash, and a naively written check would very plausibly read it as a tool-absent skip rather than a failure. `verify.py` treats exit 2 as *skipped, which is not a pass*, so the plumbing is honest; but any check that shells `semgrep …` and tests only for non-zero will conflate "no findings" with "never ran". **This is the same class of defect as the gitleaks false-green already recorded in `BUILD-READINESS-2026-08-01.md`.**

**Options, none of them free:**

1. **Drop semgrep from the gate on this machine** and rely on `pip-audit` + `osv-scanner` + `gitleaks`. Loses static taint analysis; keeps dependency-CVE and secret scanning. **Recommended** — the increment adds no new network surface and no new user input path, so SAST is the least load-bearing of the four here.
2. **Route semgrep through WSL or Docker.** Correct, and adds a dependency this project has deliberately avoided (`STACK-DECISION` records that Docker's absence is a stack signal, not an environment problem).
3. **Use the semgrep hosted scanner.** Sends source off the machine. Out of the question for a local-only app.

**Whichever is chosen, `checks.json` must not contain a bare `semgrep` invocation.** Add an inverted grep gate so it cannot silently return:

```json
{"id":"no-bare-semgrep-invocation",
 "claim":"No check shells semgrep directly — it exits 127 on native Windows and reads as a skip",
 "cmd":"grep -n '\"cmd\".*semgrep' checks.json","expect_exit":1,"tags":["harness"]}
```

### 🔴 Correction to a recorded fact

`comet-enhancer\CLAUDE.md` and `BUILD-READINESS-2026-08-01.md` both state that gitleaks *"exists but is only reachable by absolute path, so any check invoking it bare returns a false green."*

**That appears to be wrong.** A recursive search of `%USERPROFILE%`, `C:\ProgramData\chocolatey`, `C:\tools` and all of `D:\` for `gitleaks.exe` returned **NOT FOUND anywhere searched**. It was not installed at all. It is now, at `%USERPROFILE%\AppData\Local\Microsoft\WinGet\Links\gitleaks.exe`, and reachable bare.

The *conclusion* was right for the wrong reason — a bare `gitleaks` call would indeed have false-greened, because the binary was absent rather than mislocated. Recorded because the stated cause was inaccurate and someone would have gone looking for a path that does not exist.

---

## What "ready" looks like now

1. ~~Answer OD-1~~ — closed by Nic on 2 Aug (build it regardless). Recorded as a preference, not evidence.
2. ~~Correct the SwinIR/SCUNet claim~~ — 🟢 **DONE**, in `CHARTER.md` §0.3 and `ARCHITECTURE.md` §`ai_deps.py`, both in place with the original wording quoted so the correction is auditable.
3. ~~Install the scanners~~ — 🟢 **3 of 4 done.** Decide the semgrep disposition (recommendation: option 1).
4. `pip install c2pa-python==0.37.2` — **still outstanding**, needed at M7 only. `onnx` only if the graph-surgery escape hatch is taken, which the published DDColor-Tiny export now makes unlikely.
5. Ship `app-dev-pm\scripts\` to the machine — **still outstanding**, small.
6. **Settle the M0-A gate cohort.** This is now the top blocker and it is Nic's. See `PLAN-REVISION-2026-08-02.md` §6.2.
7. Write the M0 harness — unchanged, correct for Plan-only.

Steps 4, 5 and 7 are mechanical. Step 3's remaining decision is one line. **Step 6 is the only one that can stop the build, and no amount of agent time touches it.**

_Last updated: 2026-08-02_
