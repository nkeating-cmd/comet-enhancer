# RT-1 — Security absorption audit

**Date:** 1 August 2026 · **Agent:** red-team leaf, adversarial/mechanical brief
**Hypothesis under test:** *the security review's findings never made it into the build plan.*
**Verdict:** **CONFIRMED.** The absorption is not partial-but-honest. It is near-total non-absorption, and the one Critical finding the audit was most worried about (PR-1) has been **propagated into the build plan in its wrong form**, exactly as the audit predicted.

**Method.** Every claim below is grepped against the files on disk, not reasoned from summaries. Line numbers are given for every assertion and every "absent". Files read in full: `SECURITY-AUDIT.md` (491 lines), `BUILD-PLAN.md` (1275 lines), `checks.json` (568 lines / 76 checks), plus targeted greps of `ARCHITECTURE.md` (459) and `UX-SPEC.md` (998).

---

## 0. The three mechanical facts that settle it before any finding is examined

**Fact 1 — `BUILD-PLAN.md` does not cite `SECURITY-AUDIT.md`. Anywhere. Once.**

```
$ grep -nE "SC-[0-9]|PR-[0-9]|AR-[0-9]|CMD-[0-9]|WV-[0-9]|BL-[0-9]|LI-[0-9]|SECURITY-AUDIT" \
    analysis/03-plan/BUILD-PLAN.md
(no output)
```

Not one finding id. Not one reference to the file. The audit's §10 line 448 pre-empted the weaker version of this failure — *"A milestone that references 'see SECURITY-AUDIT.md' has not absorbed the finding"* — but the actual outcome is worse than the one it guarded against: there is no reference to point at.

**Fact 2 — `SECURITY-AUDIT.md` is not a binding input to the plan.**

`BUILD-PLAN.md:4` enumerates the binding inputs:

> **Binding inputs:** `CHARTER.md` (F1/F2/F3, pipeline contract R1–R5) · `analysis/01-architecture/ARCHITECTURE.md` … · `analysis/01-architecture/STACK-DECISION.md` … · `analysis/02-ux/UX-SPEC.md` (§6 tokens are the single source of truth for UI work)

Four inputs. `SECURITY-AUDIT.md` is not among them. This is the concurrency failure made textual: the planner declared its inputs before the audit existed and never revisited the declaration.

**Fact 3 — `checks.json` on disk is byte-for-byte the plan's own §5 block. The audit's §9 never touched it.**

```
plan §5 ids: 76   disk ids: 76   same ids, same order: True
only in plan: set()   only on disk: set()
```

`checks.json` (76 checks) is the serialisation of `BUILD-PLAN.md:619-1188`. Of the audit's **19 proposed `checks.json` entries** (`SECURITY-AUDIT.md:364-441`), **zero appear by id**. Two checks carry the `security` tag; both arrived from the plan's own reasoning, not from the audit (see §3).

---

## 1. Finding-by-finding absorption table

Method for each row: search `BUILD-PLAN.md` for the finding's *fix mechanism* (not its name), then confirm the mechanism appears **inside a `### M<n>` milestone body** with an acceptance criterion — not in §4 (testing approach), not in §7 (deliberately-not-doing), not in a table row alone.

Column 3 legend: **YES** = specified as milestone work with a check id · **PARTIAL** = the mechanism appears but incompletely, in the wrong milestone, or without an acceptance criterion · **NO** = absent.

| id | Sev | In a milestone body? | Proof line in `BUILD-PLAN.md` |
|---|---|---|---|
| **SC-1** — `PINS` dict, `tools/pin.py`, `_download(expect_sha256=)`, hash-verify in the read loop | **Critical** | **NO** | **absent.** `grep -c "PINS"` → 0; `grep -c "pin.py"` → 0; `grep -c "expect_sha256"` → 0. Worse than absent: **`:207`** adds a *new* fetch through the unverified resolver — *"one new fetch caller using `_resolve_asset` (`:68-91`) … **No new code paths** — a new caller of existing machinery"* — and **`:88`** repeats it. The audit's §10 item 1 rationale (*"every later milestone adds a new fetch"*) is realised verbatim and unguarded. |
| **PR-1** — sidecar stores `filename`+`sha256` only; "Load the original" resolves by SHA-256 | **Critical** | **PARTIAL → contradiction propagated** | Schema half is right: **`:374-375`** `source: { filename, sha256, … }` / `# filename ONLY — never the full path`. **But `:519` implements the UX-SPEC side**: *"asserts R-6 renders its `Load the original this came from` offer **only** when the sidecar names a path that exists on disk."* The plan therefore says both. No SHA-256 lookup mechanism is specified anywhere (`grep "sibling"` → 0, `grep "recent list"` → 0). **See §4.** |
| **SC-2** — hash-pin `7zr.exe`; drop `.cmd`/`.bat` from `_candidates`; restrict `DATA_DIR/bin` | **Critical** | **NO** | **absent.** `grep -ci "7zr"` → 0. `grep -c "_candidates"` → 0. |
| **LI-1** — delete `2xLiveActionV1_SPAN` | **Critical** | **YES** | **`:101-126`** is an entire milestone (M1) for it; deletions enumerated at **`:111-114`**; acceptance criteria at **`:120`**; checks `licence-no-nc-model-ids`, `licence-liveaction-removed` at `checks.json:700-712`. The plan moved it *earlier* than the audit asked (M1, not release). **The single genuinely absorbed Critical.** |
| **AR-1** — staging dir + filename allowlist on extraction | Major | **NO** | **absent.** `grep -ci "allowlist"` → 0; `grep -ci "staging"` → 0. |
| **CMD-1** — drop `cmd /c`; two `Popen`s wired stdout→stdin; retires `taskkill /F /T` | Major | **NO** | **absent.** `grep -c "Popen"` → 0; `grep -ci "taskkill"` → 0; `grep -c "run_streaming"` → 0. M6 (`:318-353`) opens the pipeline orchestrator — the audit's designated owner (§10 item 7) — and never mentions the shell. Nor is the `%`-rejection fallback present. **Actively counter-signalled:** `:547` and `:599` *mandate* `cmd /c` as the convention for check scripts. |
| **CMD-2** — reject UNC at ingest with a `RefusalCard` entry | Major | **NO** | **absent as a guard.** `grep -w "UNC"` returns exactly two lines, **`:387`** and **`:1012`**, both the *sidecar-privacy regex* — i.e. UNC appears only as a string not to write, never as a path not to open. M8's refusal catalogue (`:406-425`) lists no UNC refusal. |
| **SC-3** — https-only redirect handler + terminal-host allowlist | Major | **NO** | **absent.** All ten `redirect` hits are `build-exits-zero-with-stderr-redirected` (`:28,:469,:473,:541,:543,:549,:595,:1172,:1173,:1190`). Unrelated. |
| **SC-4 / LI-3** — HF commit-SHA-pinned URL; LFS SHA-256 into `stages[].model_sha256` | Major | **PARTIAL** | Licence half absorbed: **`:122`** (*"then that asset does not ship from that host"*, options (a)/(b)) and **`:115`** (LICENCES.md row carries a SHA-256). Integrity half absent: no commit-pinned URL (`grep -ci "commit sha"` → 0), no `X-Linked-Etag` (→ 0), and M4's own check claims only a **"HEAD-verified size"** (`checks.json:839`), which is the size floor SC-4 exists to reject. |
| **SC-5** — reject models carrying an `external_data` reference | Major | **NO** | **absent.** `grep -c "external_data"` → 0. M0-B1 (`:87`) creates the DDColor session the audit named as the cheapest host for this predicate and does not run it. |
| **PR-2** — `stages[].model_file` basename-only; `engine.*` version-extraction not raw banner | Major | **PARTIAL** | **`:376`/`:379`** reproduce ARCHITECTURE's unconstrained schema **verbatim** — `model_file` and `vspipe_version`/`ffmpeg_version` with no constraint attached. `grep -ci "basename"` → 0. Partial credit only because `sidecar-no-absolute-paths` (`checks.json:1011-1016`) would catch a drive letter *at runtime*. It would **not** catch an ffmpeg banner's `--prefix=/build/...` configure line, which is POSIX-shaped and matches no drive-letter/`\Users\` regex. |
| **PR-3** — assert EXIF/GPS absence so `-map_metadata` cannot be added silently | Major | **NO** | **absent.** `grep -c "map_metadata"` → 0. All ten `EXIF` hits are `exif-rotation-applied-once` / `exif_rotation_applied` — **rotation**, a different concern. There is no check that output metadata is empty. |
| **PR-4** — key generation, `%APPDATA%\CometEnhancer\c2pa\`, current-user ACL, 10-yr validity, `.gitignore` + gitleaks, cert fingerprint in sidecar | Major | **NO** | **absent, entirely.** `grep -ci "private key"` → 0; `"gitleaks"` → 0; `"ACL"` → 0; `"\.pem"` → 0; `"fingerprint"` → 0; `"gitignore"` → 0. M7 (`:357-402`) signs with a certificate it never says exists. **`:394`** is the only sentence about the cert and it discusses *trust*, not *custody*. |
| **PR-5** — the two copy strings; amend `UX-SPEC.md` §7.9 + §3.6 | Major | **PARTIAL** | **`:394`** restates the requirement in prose (*"the UI must say so in those words"*) but supplies **no strings**, is **not** in M7's acceptance criteria (`:398`), is **not** in M9 — the milestone that actually builds the `ProvenanceDrawer` (`:429-445`) — and has **no check**. `grep -c "unknown signer"` → 0; `"certificate authority"` → 0; `"self-signed"` → 0 (only the hyphen-free `:394`). **UX-SPEC is unamended — see §5.** |
| **WV-1** — `open_file` extension/UNC/`.lnk` allowlist; CSP meta; defensive sidecar parsing | Major | **NO** | **absent.** `grep -c "open_file"` → 0; `"startfile"` → 0; `"CSP"` → 0; `"size cap"` → 0. The plan *does* introduce the reader (`:519`, R-6 parses a dropped file's sidecar) with no size cap, no schema validation on read, and no hostile-string handling. `sidecar-schema-1-valid` (`checks.json:1018`) validates sidecars **written**, not **read**. |
| **BL-1** — signing decision (Trusted Signing) or published installer SHA-256 | Major | **NO** | **absent.** `grep -ci "signtool"` → 0; `"trusted signing"` → 0; `"smartscreen"` → 0. M11 (`:465-475`) covers version, footprint, stderr, suite. No signing decision is made or deferred. |
| **BL-2** — `--selftest` in `app.py`, wired into `build.ps1` **at M0**; `$LASTEXITCODE` on the line-16 pip call | Major | **PARTIAL** | The *specific instance* is well absorbed: **`:368`** names the `c2pa` Rust `.pyd` / `--collect-binaries` trap, and `c2pa-collect-binaries-present` (`checks.json:1039-1045`) checks both the source flag **and** the built onedir at `rung:built`. But: (a) it is tagged `milestone:M7`, **not M0**, contradicting §10 item 5 (*"must exist and be wired into `build.ps1` at M0"*); (b) the generic `--selftest` flag exists only as a description of rung 2 at **`:577`** — a §4 *testing-approach* line, not a milestone deliverable, and M0's body (`:36-97`) never mentions it; (c) the `$LASTEXITCODE` gap at `build.ps1:16` is never mentioned. |
| **LI-2** — assert `vsmlrt`/`vapoursynth` not importable host-side; no `vs*.dll` in installer payload | Major | **NO** | **absent in the direction that matters.** `c2pa-absent-from-embedded-python` (`checks.json:1032-1037`) checks the **inverse** — c2pa must not reach the embedded Python. **`:367`** states the separation only in that direction. There is no host-side import assertion and no installer-payload check. §10 item 14's specific instruction — *"the milestone body must name that temptation and forbid it"* — is unexecuted: `grep -c "GPL"` → 0. |
| **AR-3** — pin the three PyPI wheel versions + `digests.sha256` | Minor | **NO** | **absent.** `grep -c "digests.sha256"` → 0. The one `wheel` hit is **`:307`** (onnx build dependency). |
| **SC-6** — `.part`→`os.replace` at all five download sites | Minor | **NO** | **absent as work.** Both `.part` hits (**`:88`**, **`:207`**) describe it as *existing machinery being reused*, which is precisely the audit's SC-6 point inverted. |
| **CMD-3** — absolute `%SystemRoot%` paths for `explorer`/`taskkill` | Minor | **NO** | **absent.** `grep -ci "explorer"` → 0; `"SystemRoot"` → 0. |
| **CMD-4** — `open_file` / `os.startfile` (folded into WV-1) | Minor | **NO** | **absent.** See WV-1. |
| **BL-3** — one authoritative version source, equality asserted | Minor | **YES** | **`:467`** (*"`installer.iss` (auto-synced by `update.ps1`)"*), acceptance criterion **`:469`** `version-sync`, check at `checks.json:1157-1162` asserting `app.py` / `installer.iss` / `CLAUDE.md` all read `0.12.0`. **The second genuinely absorbed finding.** |
| **WV-2** — record the `--debug` devtools decision | Minor | **NO** | **absent.** `grep -ci "devtools"` → 0; `"--debug"` → 0. §7's "deliberately does not do" table (`:1252-1275`) records fifteen decisions; this is not one of them. |
| **PR-6** — apply PR-1/PR-2 to the `c2pa` `Builder` call; audit emitted manifest bytes | Minor | **PARTIAL** | `sidecar-no-absolute-paths`'s claim (`checks.json:1012`) says *"Neither the sidecar JSON **nor the embedded C2PA manifest**"* — the scope is right. But the `Builder`'s ingredient-title/thumbnail derivation is never named (`grep -c "Builder"` → 0, `"ingredient"` → 0, `"thumbnail"` → 0), and no manifest-dump step appears in M7's order of operations (`:396`) or acceptance criteria (`:398`). |

### Tally

| Verdict | Count | Findings |
|---|---:|---|
| **YES** | **2** | LI-1 (Critical), BL-3 (Minor) |
| **PARTIAL** | **6** | PR-1 (Critical — *and net-negative, see §4*), SC-4/LI-3, PR-2, PR-5, BL-2, PR-6 |
| **NO** | **17** | SC-1, SC-2, SC-3, SC-5, SC-6, AR-1, AR-3, CMD-1, CMD-2, CMD-3, CMD-4, PR-3, PR-4, WV-1, WV-2, BL-1, LI-2 |

**3 of the 4 Criticals are unabsorbed or mis-absorbed.** SC-1 and SC-2 are absent outright; PR-1 is present in a form that contains its own contradiction.

Every item on the audit's §10 handover list, checked individually:

| §10 item | Target milestone | Status |
|---|---|---|
| 1 — SC-1 + SC-6 + SC-3 into M0 | M0 | **NOT DONE** |
| 2 — SC-2 into M0 | M0 | **NOT DONE** |
| 3 — SC-5 into M0 | M0 | **NOT DONE** |
| 4 — AR-1 + AR-3 into M0 | M0 | **NOT DONE** |
| 5 — BL-2 `--selftest` wired at M0 | M0 | **PARTIAL** (c2pa instance at M7; no `--selftest` deliverable) |
| 6 — CMD-2 + CMD-3 into M1 | M1 | **NOT DONE** (M1 is licence-only) |
| 7 — CMD-1 into the pipeline milestone | M6 | **NOT DONE** |
| 8 — SC-4/LI-3 into the DDColor milestone | M5 | **PARTIAL** (licence at M1; integrity absent) |
| 9 — PR-1 schema + UX-SPEC amendment | M7 | **PARTIAL + CONTRADICTED** |
| 10 — PR-2 into the schema block | M7 | **PARTIAL** (schema copied unconstrained) |
| 11 — PR-4 key deliverables | M7 | **NOT DONE** |
| 12 — PR-3 no-EXIF assertion | M7 | **NOT DONE** |
| 13 — PR-6 manifest-bytes audit | M7 | **PARTIAL** |
| 14 — LI-2 GPL boundary | M7 | **NOT DONE** |
| 15 — PR-5 two copy strings + UX-SPEC edit | M8/M9 | **NOT DONE** |
| 16 — WV-1 open_file/CSP/parsing | M8/M9 | **NOT DONE** |
| 17 — LI-1 removal | M11 | **DONE** (moved to M1) |
| 18 — BL-1 signing decision | M11 | **NOT DONE** |
| 19 — BL-3 single-source version | M11 | **DONE** |
| 20 — WV-2 `--debug` decision | M11 | **NOT DONE** |

**2 done · 4 partial · 14 not done.**

---

## 2. Where a milestone *mentions* a finding without *absorbing* it

The failure mode the brief names — "not merely mentioned, not merely in a table" — occurs three times and each is worth isolating, because each will read as coverage to a future reader:

1. **`BUILD-PLAN.md:394`** states PR-5's requirement (*"the UI must say so in those words"*) in M7 — the **provenance engine** milestone, which writes no copy. The milestone that writes the drawer's copy is M9 (`:429-445`), which does not mention it, and M8 owns the §7 copy deck (`:408`) and does not mention it either. A requirement stated in a milestone that cannot discharge it is not absorbed.

2. **`BUILD-PLAN.md:577`** describes `--selftest` in §4.2's rung table — a *testing-approach* section. The audit's §10 item 5 requires it as an M0 deliverable. M0's body (`:36-97`) lists its deliverables explicitly and `--selftest` is not among them; `tools/harness/frozen.py`, `run_gate.py`, `judge.html`, five probes and `lab_groundtruth.py` are.

3. **`BUILD-PLAN.md:115`** puts a SHA-256 column in `LICENCES.md` — which looks like SC-4 integrity coverage but is a **documentation row**, not a verification step. Nothing computes it, nothing compares it at download time, and `resrgan-model-entry-complete` settles for a *"HEAD-verified size"* (`checks.json:839`) — a size floor, the exact control SC-1's table row 6 (`SECURITY-AUDIT.md:39`) dismisses as *"not integrity"*.

---

## 3. `checks.json` reconciliation — 19 proposed vs 2 tagged `security`

**The two tagged `security` on disk:**

| id | line | tags |
|---|---|---|
| `licence-no-nc-model-ids` | `checks.json:700-705` | `milestone:M1`, `security`, `licence` |
| `sidecar-no-absolute-paths` | `checks.json:1011-1016` (= `BUILD-PLAN.md:1011`) | `milestone:M7`, `security`, `privacy`, `behaviour` |

**All 19 proposed ids, checked by id against the 76 on disk — zero matches.** Reconciling by *function* rather than id:

| # | Proposed id (`SECURITY-AUDIT.md`) | Disk status |
|---|---|---|
| 1 | `supply-pins-complete` (:366) | **ABSENT** — no equivalent |
| 2 | `supply-no-floating-resolution` (:370) | **ABSENT** — no equivalent; actively contradicted by `BUILD-PLAN.md:207` |
| 3 | `supply-https-only` (:374) | **ABSENT** — no equivalent |
| 4 | `onnx-no-external-data` (:378) | **ABSENT** — no equivalent |
| 5 | `extract-allowlist` (:382) | **ABSENT** — no equivalent |
| 6 | `no-shell-pipeline` (:386) | **ABSENT** — no equivalent |
| 7 | `ingest-rejects-hostile-paths` (:390) | **ABSENT** — no equivalent |
| 8 | `prov-no-absolute-paths` (:394) | **ABSORBED**, renamed → `sidecar-no-absolute-paths` (`checks.json:1011`). Keeps the `security`+`privacy` tags. |
| 9 | `prov-manifest-bytes-audited` (:398) | **PARTIAL** — folded into #8's claim text ("nor the embedded C2PA manifest"); no separate manifest-dump command |
| 10 | `prov-no-exif-passthrough` (:402) | **ABSENT** — no equivalent |
| 11 | `prov-key-not-in-tree` (:406) | **ABSENT** — no equivalent; `gitleaks` appears nowhere in the repo |
| 12 | `prov-untrusted-copy-present` (:410) | **ABSENT** — no equivalent |
| 13 | `webview-no-remote-content` (:414) | **ABSENT** — no equivalent |
| 14 | `webview-open-file-guarded` (:418) | **ABSENT** — no equivalent |
| 15 | `lic-tier1-only` (:422) | **PARTIAL** → `licence-no-nc-model-ids` (`checks.json:700`). The plan's denylist (`BUILD-PLAN.md:116`) carries `codeformer`, `gfpgan`, `deoldify`, `supir`, `s-lab`, `stylegan2`, `RAIL` — but **not** the audit's `ddcolor@unpinned` term, which was the pinning assertion, not a licence one. |
| 16 | `lic-gpl-process-boundary` (:426) | **ABSENT** — no equivalent (`c2pa-absent-from-embedded-python` is the inverse direction) |
| 17 | `build-frozen-selftest` (:430) | **PARTIAL** → `c2pa-collect-binaries-present` (`checks.json:1039`); narrower (one import, not ffmpeg resolution or bundled-resource presence) and at M7 not M0 |
| 18 | `build-version-single-source` (:434) | **ABSORBED**, renamed → `version-sync` (`checks.json:1157`) |
| 19 | `settings-back-compat` (:438) | **ABSORBED**, split → `settings-v011-vpy-byte-identical` (`checks.json:779`) + `migration-settings-downgrade-safe` (`checks.json:983`) |

**The exact reconciliation: 19 proposed = 3 absorbed + 3 partial + 13 absent.** Of the 6 absorbed-or-partial, exactly **2** carry the `security` tag (#8 and #15's stand-in). #18 and #19 landed under `milestone:M11` / `migration` — correctly, since the audit tagged them `build`/`behaviour`, not `security`. #17 landed under `behaviour, host:windows, rung:built`.

**So the "2 of 19" is arithmetically explained without any of it being an accident of tagging: 13 of the 19 checks were never written, and of the 6 that exist in some form, only 2 were ever meant to be tagged `security`.** The tag count is a true signal, not a labelling artefact.

**The 13 absent by id, restated as the brief asks:** `supply-pins-complete`, `supply-no-floating-resolution`, `supply-https-only`, `onnx-no-external-data`, `extract-allowlist`, `no-shell-pipeline`, `ingest-rejects-hostile-paths`, `prov-no-exif-passthrough`, `prov-key-not-in-tree`, `prov-untrusted-copy-present`, `webview-no-remote-content`, `webview-open-file-guarded`, `lic-gpl-process-boundary`.

---

## 4. The PR-1 contradiction, verified first-hand — **and it is worse than the audit knew**

The audit predicted the contradiction would be resolved by whichever document the implementer read last. **The build plan resolved it both ways, in the same file, 145 lines apart.**

**Side A — `ARCHITECTURE.md` §D, lines 274-275** (verbatim, including the trailing comment's own alignment):

```
274  source: { filename, sha256, width, height, exif_rotation_applied }
275                                            # filename only — NEVER the full path (see §G)
```

restated as a hard constraint at **`ARCHITECTURE.md:369`**:

> 4. **C2PA manifests are embedded in the delivered file and travel with it.** Therefore: **never put the source path, the machine name, the username, or `outDir` in the manifest** — filename and SHA-256 only. This is a hard constraint on §D's schema, and it is why `source.filename` above is explicitly not `source.path`.

**Side B — `UX-SPEC.md` §1 Flow E, line 158** (verbatim):

> Nic drags a `[restored].png` back into the window. The app reads its sidecar, recognises it as its own output, and **refuses** (R2: no two generative passes in series over the same pixels). The refusal offers *Load the original this came from* — a real button, **because the sidecar names the source path and holds its SHA-256** — and, if that file is missing, says so rather than offering a button that will fail.

and gated on it at **`UX-SPEC.md:487`** (§4.6, refusal R-6):

> | R-6 | Ingest | Source is not already a PhotoLab output | "This file is already a restoration." | `Load the original this came from` (**only rendered when the sidecar names a path that exists on disk**) · `Show in folder`. …

**Which does the build plan implement? Both.**

- **`BUILD-PLAN.md:374-375`** (M7, the schema block) implements Side A:
  ```
  374  source:    { filename, sha256, width, height, exif_rotation_applied }
  375                                       # filename ONLY — never the full path
  ```
- **`BUILD-PLAN.md:519`** (§3.3, Sidecar JSON rollback) implements Side B:
  > … → covered by `ui-refusal-offers-resolve-to-controls`'s catalogue walk, which asserts R-6 renders its `Load the original this came from` offer **only when the sidecar names a path that exists on disk**.

**This is the finding.** The plan is not silent — silence would be recoverable. It contains both halves, and the half that becomes *executable* is Side B: `:519` is the sentence that specifies what a **check** must assert. `ui-refusal-offers-resolve-to-controls` (`checks.json:1062-1067`) will be written against `:519`. A check that asserts "the offer renders only when the sidecar names a path that exists on disk" **cannot pass unless the sidecar names a path.** The gate will therefore actively *enforce* the leak.

Meanwhile `sidecar-no-absolute-paths` (`checks.json:1011-1016`) asserts the sidecar contains no drive letter. **The two checks are mutually unsatisfiable.** Whichever is implemented second gets weakened to make the suite green — and precedent says it will be the privacy one, because the other has a working button attached.

The audit's prescribed resolution — resolve by SHA-256 over the sibling directory and the `recent` list (`SECURITY-AUDIT.md:198`) — appears **nowhere** in the build plan. `grep -ci "sibling"` → 0. `grep -ci "recent list"` → 0.

---

## 5. The six cross-cutting artefact amendments — none were made

`SECURITY-AUDIT.md:491` (the plan's final cross-cutting instruction):

> Six findings (SC-1, PR-1, PR-4, PR-5, LI-2, BL-2) change the *content of other accepted artefacts* — `ARCHITECTURE.md` §D's schema, `UX-SPEC.md` §1/§3.6/§4.6/§7.9, and `build.ps1`. **Each of those six milestone bodies must name the artefact and section it amends.**

Checked by reading the artefacts, not the plan:

| Finding | Artefact + section to amend | Amended? | Evidence on disk |
|---|---|---|---|
| **SC-1** | `ARCHITECTURE.md` — pinning/fetch design | **NO** | No `PINS` table, no pinned URL scheme anywhere in the 459 lines. `ARCHITECTURE.md:318` still describes the SHA-256 story as a *future* `derived_from` field for a TRT migration. |
| **PR-1** | `UX-SPEC.md` §1 Flow E (`:158`) and §4.6 R-6 (`:487`) | **NO** | Both quoted verbatim in §4 above, **unchanged**. §7.6's copy deck row for R-6 (`UX-SPEC.md:892`) also still ships the path-dependent offer. |
| **PR-4** | `ARCHITECTURE.md` §D schema — add cert fingerprint; state key custody | **NO** | Schema at `ARCHITECTURE.md:273-286` has no fingerprint field. `ARCHITECTURE.md:294` discusses the self-signed cert's *trust* and never its *location, generation, ACL or lifetime*. `ARCHITECTURE.md:445` repeats "self-signed cert" with no custody spec. |
| **PR-5** | `UX-SPEC.md` §7.9 Written 2 and the complete-state dot title | **NO** | `UX-SPEC.md:951` still reads **`C2PA manifest — embedded in the image`**. `UX-SPEC.md:955` still reads **`Full provenance record written`**. Neither the word "self-signed", nor "unknown signer", nor "certificate authority" occurs anywhere in the 998-line file. As specified, the drawer still affirmatively reads as trusted provenance — the exact state `ARCHITECTURE.md:294` forbids. |
| **LI-2** | `ARCHITECTURE.md` — GPL process boundary as a constraint | **NO** | `grep -c "GPL"` in `ARCHITECTURE.md` → 0. |
| **BL-2** | `build.ps1` — post-build smoke step; `$LASTEXITCODE` on the pip call | **NO** | `build.ps1` is **not in this repository** (only `analysis/` + `CHARTER.md` + `checks.json` are tracked; `git show --stat HEAD` confirms 7 files). It exists at `/mnt/user-data/uploads/App Development/comet-enhancer/build.ps1`, i.e. read-only staged source. It cannot have been amended by this pipeline and was not. The `--collect-binaries` requirement is captured as a *check* (`checks.json:1039`) rather than as an amendment, which is the right shape for that one item — but the `$LASTEXITCODE` gap at `build.ps1:16` is captured nowhere. |

**0 of 6 artefacts amended.** `git log` shows two commits total; `8b7eccc` wrote all seven artefacts in a single commit and nothing has been amended since (`git status` clean).

A corroborating detail, for whoever tunes this pipeline: `SECURITY-AUDIT.md` mtime is `07:37:36`, `BUILD-PLAN.md` is `07:40:02`. The plan's *file* was finalised after the audit's, yet it declares four binding inputs at `:4` and the audit is not one of them, and its §5 contains none of the audit's §9. Whatever the wall-clock ordering, no read of the audit informed the plan.

---

## 6. Ranked findings

### CRITICAL

**RT-1.1 — The PR-1 path leak is not merely unresolved; the build plan specifies a check that will enforce it.**
`BUILD-PLAN.md:519` requires R-6's offer to render *"only when the sidecar names a path that exists on disk"*, which is unsatisfiable without storing the path, and is directly contradicted by `BUILD-PLAN.md:375` and by `sidecar-no-absolute-paths` (`checks.json:1011`). `UX-SPEC.md:158` and `:487` are unamended. Outcome if built as written: every restored photo Nic sends to a relative carries `%USERPROFILE%\...` in a plaintext file beside it, **and the check suite is green**.

**RT-1.2 — SC-1 is absent and the plan adds a new unverified fetch.**
No `PINS`, no `pin.py`, no `expect_sha256`. `BUILD-PLAN.md:207` and `:88` add SCUNet/SwinIR fetches *through* `_resolve_asset` — the newest-of-20-releases resolver, pre-releases included — and describe this as a virtue (*"No new code paths"*). M5 adds a 980 MB DDColor fetch on top. The increment therefore ends with **more** unverified download surface than v0.11.0 and no gate on any of it.

**RT-1.3 — SC-2 is absent in full.** `7zr.exe` is still downloaded unverified to a path that is also third in the tool-discovery search order and still accepts `.bat`. Zero occurrences in the plan.

**RT-1.4 — PR-4 is absent in full.** M7 ships C2PA signing (`BUILD-PLAN.md:357-402`, `checks.json:1039-1052`) with no specification of where the private key lives, who generates it, how it is protected, or that it must never enter the tree. `.gitignore` is 69 bytes; no gitleaks check exists. A PEM in a repo Nic intends to keep open-source-able is the single most-detected secret class in existence, and the plan has no control against it.

### MAJOR

**RT-1.5 — CMD-1 is absent and its designated milestone has been written without it.** M6 opens the pipeline orchestrator (`BUILD-PLAN.md:318-353`) — the audit's stated reason for scheduling the shell removal *there* (§10 item 7: *"doing it later means opening the same function twice"*). The window closes when M6 ships. The `%`-in-filename correctness bug (`Grad ceremony 100%COMPLETE%.jpg`) ships with it.

**RT-1.6 — CMD-2 is absent; the only UNC handling in the plan is a string not to write.** `BUILD-PLAN.md:387` / `:1012`. Ingest still accepts `\\host\share\...`.

**RT-1.7 — PR-5 is stated in the wrong milestone, has no strings, no check, and no UX-SPEC edit.** `UX-SPEC.md:951` and `:955` unchanged.

**RT-1.8 — PR-3 is absent.** No assertion that outputs carry no EXIF. The accidental privacy win is undocumented and unguarded; the first "preserve EXIF" ticket reverses it silently.

**RT-1.9 — WV-1 is absent while the plan introduces the attack surface it names.** `BUILD-PLAN.md:519` has the app read and render a sidecar that arrived with a dropped file, with no size cap and no read-side schema validation, in a page that exposes `os.startfile` on an arbitrary string.

**RT-1.10 — LI-2's assertion is absent and M7 creates the exact temptation the audit named.** M7's schema needs `model_sha256` (`BUILD-PLAN.md:376`); the natural implementation is a host-side `import vsmlrt`, which is what §10 item 14 forbids. The plan never states where model hashes come from — SC-1's `PINS` table, the designated source, does not exist.

**RT-1.11 — SC-3, SC-5, AR-1, BL-1 absent in full.**

### MINOR

**RT-1.12 — SC-6, AR-3, CMD-3, CMD-4, WV-2 absent in full.**

**RT-1.13 — PR-6's manifest-bytes audit exists only as clause in another check's claim string.** No `Builder`-configuration requirement, no dump step.

**RT-1.14 — BL-2 landed at M7, not M0**, and the generic `--selftest` deliverable is described only in §4.2 (`:577`), not owned by any milestone.

---

## 7. Remediation — diff-ready

Each item below states the exact milestone id to edit and the exact sentence(s) to insert, followed by the `checks.json` object to add. Every added check is written so that **reverting the fix turns it red**: banned patterns use inverted greps (`expect_exit: 1` on the grep, or `expect_stdout_absent`), never a positive assertion that silently passes on an empty tree.

Assumed helper, referenced by several checks, to be created in M0 alongside `tools/checks/licence_gate.py` (Python, not `grep` — per `BUILD-PLAN.md:116`, Windows has no `grep`):

```
tools/checks/grep_gate.py --deny <regex> [--deny …] --in <path> [--in …]
        exits 1 if any deny pattern matches; exits 0 if none do
tools/checks/grep_gate.py --require <regex> --in <path>
        exits 0 if the pattern is found; exits 1 if not
```

---

### R-1 (Critical) — PR-1: delete the path dependency and give the button a hash lookup

**Edit `BUILD-PLAN.md` §3.3, replace the final clause of line 519.**

Replace:

> → covered by `ui-refusal-offers-resolve-to-controls`'s catalogue walk, which asserts R-6 renders its `Load the original this came from` offer **only** when the sidecar names a path that exists on disk.

with:

> → covered by `ui-refusal-offers-resolve-to-controls`'s catalogue walk, which asserts R-6 renders its `Load the original this came from` offer **only when a file whose SHA-256 equals `source.sha256` is found by searching (a) the sidecar's own directory and (b) the `recent` list in `settings.json`**. The sidecar stores **no path**; resolution is by content hash. If no match is found the refusal says so rather than offering a button that will fail.

**Add to `BUILD-PLAN.md` M7 body (after `:387`, the privacy-constraints bullet):**

> **PR-1 — this milestone amends `UX-SPEC.md` §1 Flow E (`:158`) and §4.6 R-6 (`:487`) and §7.6's R-6 row (`:892`).** Those three lines currently require the sidecar to name the source path, which `ARCHITECTURE.md:274-275` forbids. Strike *"because the sidecar names the source path and holds its SHA-256"* → *"because the sidecar holds the original's SHA-256"*; strike *"(only rendered when the sidecar names a path that exists on disk)"* → *"(only rendered when a file matching the recorded SHA-256 is found in the sidecar's directory or the recent list)"*. **Shipping M7 without editing `UX-SPEC.md` leaves the contradiction live and is a milestone failure, not a documentation debt.**

**Add to M7 acceptance criteria (`:398`):** `· sidecar-resolves-original-by-hash · uxspec-flow-e-amended`

```json
{
  "id": "sidecar-resolves-original-by-hash",
  "claim": "The sidecar schema has no path-valued field, and 'Load the original this came from' resolves the source by SHA-256 over the sidecar's directory and the settings.json recent list - never by a stored path.",
  "cmd": "python3 tools/checks/sidecar_resolve.py --no-path-field --resolve-by-hash",
  "expect_exit": 0,
  "tags": ["milestone:M7", "security", "privacy", "behaviour", "rung:data"]
},
{
  "id": "uxspec-flow-e-amended",
  "claim": "No accepted artefact still asserts that the sidecar names the source path. Reverting the UX-SPEC amendment turns this check red.",
  "cmd": "python3 tools/checks/grep_gate.py --deny \"sidecar names the source path\" --deny \"sidecar names a path that exists on disk\" --in analysis/02-ux/UX-SPEC.md --in analysis/03-plan/BUILD-PLAN.md",
  "expect_exit": 0,
  "expect_stdout_absent": "names the source path",
  "tags": ["milestone:M7", "security", "privacy"]
}
```

---

### R-2 (Critical) — SC-1 + SC-3 + SC-6: the pin table, at M0

**Add to `BUILD-PLAN.md` M0 body, as a new subsection `#### M0-C — fetch integrity (gate condition)` after `:93`:**

> **M0-C is a gate condition, not a probe.** Every milestone after M0 adds a new fetch — M3 may add SCUNet + SwinIR (`:207`), M4 adds Real-ESRGAN, M5 adds a 980 MB DDColor blob — and adding fetches to an unverified downloader multiplies the debt. Deliverables: (1) a `PINS` dict in `core/ai_deps.py`, one entry per artefact (`{url, sha256, bytes, licence, source_note}`), thirteen entries, with tag-pinned GitHub URLs, commit-SHA-pinned HuggingFace URLs and `files.pythonhosted.org` URLs carrying PyPI's own `digests.sha256`; (2) `tools/pin.py`, which resolves, downloads, hashes and **rewrites the `PINS` block in place** so no human types a hash, plus `tools/pin.py --check` reporting drift behind upstream; (3) `_download(expect_sha256=, expect_bytes=)` computing the digest **incrementally inside the existing `while True: chunk = r.read(...)` loop** — zero extra I/O at 980 MB — deleting the `.part` and raising a human message on mismatch; (4) `.part`→`os.replace` extended to all five download sites as the hook that makes (3) possible; (5) an `HTTPRedirectHandler` subclass rejecting any non-`https` `Location` plus a terminal-host allowlist (`objects.githubusercontent.com`, `github.com`, `files.pythonhosted.org`, `huggingface.co`, `cdn-lfs*.huggingface.co`, `www.python.org`, `www.7-zip.org`); (6) `_resolve_asset` demoted to a `--check`-only diagnostic and removed from every runtime path. `PINS.licence` doubles as M1's `licence_gate.py` target, so the licence gate and the integrity gate read one table.

**Amend `BUILD-PLAN.md:207`** (M3's fetch fallback). Replace *"one new fetch caller using `_resolve_asset` (`:68-91`)"* with *"one new `PINS` entry per model plus one call to the pinned `_download`; `_resolve_asset` is diagnostic-only after M0-C"*.

**Amend `BUILD-PLAN.md:88`** identically (M0-B2's "If it fails" cell).

**Add to M0 acceptance criteria (`:65`):** `· supply-pins-complete · supply-no-floating-resolution · supply-https-only`

```json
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
}
```

---

### R-3 (Critical) — SC-2: `7zr.exe`, and the executable search path

**Add to `BUILD-PLAN.md` M0-C body, as deliverable (7):**

> **(7) SC-2.** `7zr.exe` gets a `PINS` entry with a pinned versioned URL and a SHA-256; `_ensure_7zr` downloads via `.part`, verifies, then `os.replace` — its current `os.path.isfile(SEVENZR)` early-return is replaced by a hash check, because an interrupted first download currently leaves a truncated `7zr.exe` the app treats as installed forever. Separately: **remove `.cmd` and `.bat` from `_candidates`' extension list (`core/enhance_core.py:118`) and remove `DATA_DIR/bin` from the tool-discovery search order (`:107`), or restrict that entry to the literal filename `7zr.exe`.** The app currently both writes executables to, and resolves `ffmpeg`/`ffprobe`/`vspipe` from, one user-writable directory, and that directory is searched *before* `shutil.which`.

**Add to M0 acceptance criteria:** `· supply-7zr-pinned · toolpath-no-batch-extensions`

```json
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
}
```

---

### R-4 (Critical) — PR-4: the private key

**Add to `BUILD-PLAN.md` M7 body, immediately after `:394`:**

> **The signing key is a deliverable of this milestone, not an assumption.** Generate a self-signed certificate and key **per install, on first provenance write**, into `%APPDATA%\CometEnhancer\c2pa\`, with an ACL restricted to the current user, and a **10-year validity** — a family archive outliving its own signing certificate is a worse failure than a long-lived one. The key is **never** written into the source tree; `*.key`, `*.pem`, `*.p12` and `*.pfx` go into `.gitignore` **and** into the gitleaks path. **Add `signing_cert_sha256` to the sidecar schema block above**, so artefacts signed on two different machines can be reconciled later — that is the one real cost of per-install keys and it is cheap to pay now. **This milestone amends `ARCHITECTURE.md` §D's schema (`:273-286`) to add that field**, and `ARCHITECTURE.md:294`, which discusses the certificate's trust without stating its custody. A shipped installer key would mean anyone with the installer can mint manifests that verify identically to Nic's, while the UI claims provenance.

**Add to M7 acceptance criteria (`:398`):** `· prov-key-not-in-tree · prov-key-per-install`

```json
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
}
```

---

### R-5 (Major) — CMD-1: drop the shell, in M6

**Add to `BUILD-PLAN.md` M6 body, as a new bullet under `core/enhance_core.py` (after `:336`):**

> - **`run_streaming` grows a two-process form, and `cmd /c` leaves the render path.** Replace `run_streaming('cmd /c "' + pipeline + '"')` (`:868`, `:1989`) with two `Popen`s wired `stdout`→`stdin`. This milestone already opens `run_streaming` for the two-pass/three-pass orchestration; deferring means opening the same function twice. Three known defects collapse into one refactor: (a) `cmd.exe` performs `%`-expansion in parse phase 1, **before** it processes `& | ^ < > ( )` and **the expanded text is re-parsed** — double quotes do not suppress it — so `Grad ceremony 100%COMPLETE%.jpg` silently opens the wrong path today, and a controlled environment variable turns the same defect into command injection; the directory component is never sanitised at all, and it comes from the free-text `outDir` (`ui/app.js:182`) or a dropped folder name; (b) the *"must be one quoted string or subprocess backslash-escapes the inner quotes"* comment at `:862-866` exists **only** because of `cmd` and is deleted with it; (c) `cancel_all`'s `taskkill /F /T` workaround (`:534-548`, with its measured 75-second orphan-render incident) exists **only** because `cmd.exe` interposes between `Popen` and the real children — two `Popen` handles are terminated directly. **The acceptance criteria therefore cover cancellation behaviour**, because removing the shell changes how cancel works.

**Add to M6 acceptance criteria (`:345`):** `· no-shell-pipeline · cancel-terminates-without-taskkill`

```json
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
}
```

---

### R-6 (Major) — CMD-2 + CMD-3: ingest guards

The audit assigned these to "M1 (ingest guards)"; this plan's M1 is licence-only. **The correct home is M6**, which is where `render_photo_pipeline` first receives a path, or M8, which owns the `RefusalCard`. Put the guard in M6 and the refusal string in M8.

**Add to `BUILD-PLAN.md` M6 body:**

> - **UNC paths are refused at ingest.** Nothing in `_on_drop`, `probe_image`, `scan_folder` or `render_image` rejects `\\host\share\...` today. Opening one makes Windows authenticate outbound to that host — the standard NetNTLMv2 capture and relay setup — and silently converts a "local, offline" render into a network transfer of the source file. Reject any path where `os.path.splitdrive(p)[0]` starts with `\\`, including the `\\?\UNC\` form, at every ingest point, with a refusal that says why. **`explorer` and `taskkill` are invoked by absolute path** — `os.path.join(os.environ["SystemRoot"], "explorer.exe")` and `...\System32\taskkill.exe` — because `CreateProcess` searches the application directory and the current directory before System32 (`app.py:793`, `core/enhance_core.py:546`).

**Add to `BUILD-PLAN.md` M8 body, in the refusal-catalogue paragraph (`:414`):** a new refusal `R-7 — network location` with the offer `Copy the file here first`, wired to a real control per §4.6.

**Add to M6 acceptance criteria:** `· ingest-rejects-hostile-paths · subprocess-absolute-system-paths`

```json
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
}
```

---

### R-7 (Major) — PR-5: two strings, and the UX-SPEC edit

**Add to `BUILD-PLAN.md` M9 body** (M9 builds the `ProvenanceDrawer`; M7 cannot discharge a copy requirement), after `:437`:

> **PR-5 — this milestone amends `UX-SPEC.md` §7.9 (`:951`, `:955`).** `ARCHITECTURE.md:294` requires the UI to state the untrusted condition **in those words**; the shipped copy deck has no string anywhere about self-signing, trust or unknown signers, so the drawer as specified reads as *trusted* provenance. Two edits, verbatim:
> - §7.9 **Written 2** → `C2PA manifest — embedded, signed by this machine. Not issued by a public certificate authority, so other tools will show "unknown signer". It still proves this file has not been altered since it was signed.`
> - §7.9 **Dot title, complete** → `Full provenance record written · self-signed`
>
> Without these, a recipient who drops a restored photo into `contentcredentials.org/verify` sees *"signature is not from a known certificate list"* and reasonably concludes the file was tampered with, or the app is broken.

**Add to M9 acceptance criteria (`:441`):** `· prov-untrusted-copy-present`

```json
{
  "id": "prov-untrusted-copy-present",
  "claim": "The provenance drawer states the certificate is self-signed and not from a public CA, in the words ARCHITECTURE requires - and the UX-SPEC copy deck carries the same strings. Reverting either turns this red.",
  "cmd": "python3 tools/checks/grep_gate.py --require \"not issued by a public certificate authority\" --in ui/ --in analysis/02-ux/UX-SPEC.md",
  "expect_exit": 0,
  "tags": ["milestone:M9", "security", "ux"]
}
```

---

### R-8 (Major) — PR-3: assert the EXIF absence

**Add to `BUILD-PLAN.md` M7 body, as a third privacy-constraints bullet after `:388`:**

> - **EXIF/GPS is dropped today by accident, and the plan records why so it is not "fixed".** Output pixels leave `vspipe` as a bare `y4m` on a pipe and are encoded by ffmpeg from `pipe:0` (`:1974-1976`), so ffmpeg receives **no input container metadata at all** — all EXIF including GPS, camera serial and original timestamps is dropped from every output. That is a genuine privacy win and it is entirely accidental. "Preserve the original EXIF in the restored file" is an obviously reasonable archival request, and the first person to implement it will silently start attaching the GPS coordinates of the family home to every shared artefact. The absence is therefore asserted, so the day someone adds `-map_metadata` the gate says no.

**Add to M7 acceptance criteria:** `· prov-no-exif-passthrough`

```json
{
  "id": "prov-no-exif-passthrough",
  "claim": "Rendered outputs carry no EXIF, GPS, camera serial or original timestamp from the source, and no -map_metadata or -movflags use_metadata_tags argument exists in any render path. Adding one turns this red.",
  "cmd": "python3 tools/checks/no_exif_passthrough.py --assert-empty-metadata --deny-arg map_metadata",
  "expect_exit": 0,
  "tags": ["milestone:M7", "security", "privacy", "behaviour"]
}
```

---

### R-9 (Major) — WV-1: `open_file`, CSP, defensive sidecar parsing

**Add to `BUILD-PLAN.md` M9 body** (M9 renders the sidecar; M8 owns the refusal that reads it), after `:437`:

> - **Flow E introduces the first attacker-authored structured input the UI parses**, and it lands in a page that holds a shell-execute primitive. Three fixes, all cheap. (a) `Api.open_file` is `os.startfile` on an arbitrary JS-supplied string with **no extension check** — it must reject anything whose extension is not in the app's own output set (`.png .jpg .jpeg .tif .tiff .webp .bmp .json`), reject `.lnk`, and reject UNC; if the intent is "reveal the output", use `explorer /select,` for both branches and delete the `os.startfile` fallback. (b) Add a CSP meta to `ui/index.html`: `default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'` — it costs nothing, changes nothing today, and turns any future injected `<script src>` or `fetch` into a no-op. (c) **Sidecar JSON arriving with a dropped file is parsed defensively**: a byte-size cap before `json.loads`, schema validation on **read** (`sidecar-schema-1-valid` validates only what is written), and every string treated as hostile at the render site. Note `escapeHtml` (`ui/app.js:679,683,684`) is `textContent`→`innerHTML`, which escapes `&`, `<`, `>` but **not `"`** — it is correct only because every current use is in text position, and the first `style="` + escapeHtml(x) + `"` is an XSS.

**Add to M9 acceptance criteria:** `· webview-open-file-guarded · webview-no-remote-content · sidecar-read-is-defensive`

```json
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
}
```

---

### R-10 (Major) — LI-2: the GPL boundary, named where the temptation lives

**Add to `BUILD-PLAN.md` M7 body, after the runtime-separation bullet (`:367`):**

> **The GPL process boundary runs the other way too, and this is the milestone where it will be broken.** vs-mlrt is GPL-3.0; the only thing keeping it out of a proprietary app is that it is loaded by `vspipe.exe`, a separate process, fed a `.vpy` and a pipe — the FSF's own "pipes, sockets and command-line arguments" test. Two things break it and both are one refactor away: ever importing `vsmlrt` or `vapoursynth` into the **host** Python, and shipping vs-mlrt binaries in the installer rather than fetching them at runtime. **This milestone creates the first temptation**, because the host Python is where `c2pa` lives and this schema wants `stages[].model_sha256`. **It is forbidden. Model hashes come from the `PINS` table written at M0-C** — which is the reason M0 owns SC-1.

**Add to M7 acceptance criteria:** `· lic-gpl-process-boundary`

```json
{
  "id": "lic-gpl-process-boundary",
  "claim": "vsmlrt and vapoursynth are not importable from the host interpreter and no vs*.dll appears in the installer payload - the process boundary that is the only thing keeping GPL-3.0 code out of this app. Model hashes come from PINS, not from a host-side import.",
  "cmd": "python3 tools/checks/gpl_boundary.py --no-host-import vsmlrt vapoursynth --no-payload-dll \"vs*.dll\"",
  "expect_exit": 0,
  "tags": ["milestone:M7", "security", "licence", "release-blocker"]
}
```

---

### R-11 (Major) — AR-1 + AR-3 + SC-5, at M0

**Add to `BUILD-PLAN.md` M0-C body, as deliverables (8) and (9):**

> **(8) AR-1 + AR-3 — extraction allowlist.** Member paths are not validated by this code at all; it relies entirely on CPython's and 7-Zip's own hardening, which happens to hold and is written down nowhere. **The live hole is not traversal, it is same-tree overwrite**: `_extract_step`'s `else` branch (`:267`) extracts `vsmlrt.7z` into `AI_DIR` **root**, which contains `python.exe`, `python3*.dll` and `python3*._pth` laid down by `_finalize_vapoursynth`, which then **executes that interpreter** at `:348`. A substituted archive needs no traversal, only a member called `python.exe` — and on a **repair** (where `vsort.dll` was deleted so `_step_done` re-extracts over an existing tree) the ordering favours the attacker. Fix, ~15 lines: extract every archive into a **staging directory under the temp dir**, then copy only an **allowlist of expected filenames** into `AI_DIR` and the plugins dir; anything not on the allowlist is logged and discarded, which also gives a free tripwire. The `bestsource.7z` branch already demonstrates the pattern (`:253-263`) — generalise it. The same allowlist covers `_extract_wheel_dlls` (`:436-445`), which today copies **every** `.dll` from a PyPI wheel into the directory `_VPY_PREAMBLE` `LoadPlugin`s by glob; pin the three wheel versions and use the `digests.sha256` that `_pypi_win_wheel` already reads and throws away at `:429-432`.
>
> **(9) SC-5 — reject `external_data`.** Every model this app uses is self-contained. A `TensorProto` with `data_location = EXTERNAL` and a `location` string is an **arbitrary-file-read-into-a-tensor** primitive whose values reach output pixels; the ORT that resolves it is whatever is statically compiled into the shipped `vsort.dll`, which this app cannot see or pin. A ~10-line protobuf field scan closes it. **Otherwise fix the channel, not the format** — anyone who can substitute an ONNX over this channel can substitute a DLL over the same channel, and a DLL needs no exploit. M0-B1 is already creating a DDColor session, so this is the cheapest possible place to run it.

**Add to M0 acceptance criteria:** `· extract-allowlist · onnx-no-external-data`

```json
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
}
```

---

### R-12 (Major) — SC-4 / LI-3: pin the DDColor blob by commit SHA

**Amend `BUILD-PLAN.md` M5 body, adding a milestone exit condition after `:263`:**

> **Exit condition — the DDColor asset is pinned by HuggingFace commit SHA and its LFS SHA-256 is recorded.** `facefusion/facefusion-assets`' `ddcolor.onnx` (980,103,562 B) is not the upstream author's artefact; it is FaceFusion's re-export of piddnad/DDColor's weights, fetched from a party with no relationship to either the model's author or this project. **HF commit SHAs are immutable by construction**: use `https://huggingface.co/facefusion/models-3.0.0/resolve/<COMMIT_SHA>/ddcolor.onnx`, and take the LFS SHA-256 for free from a `HEAD` request's `X-Linked-Etag` — no download needed. That hash goes into M0-C's `PINS` table **and** into `stages[].model_sha256`, so the provenance layer and the integrity gate read one number. The same applies to `real_esrgan_x4.onnx` (69,539,503 B) at M4. **If the asset resolves to a self-export instead (M1's option (b), `:122`), the sidecar must record it as a self-export whose hash matches nothing published** — a provenance cost that is recorded, not hidden.

**Add to M5 acceptance criteria (`:291`):** `· model-assets-commit-pinned`

```json
{
  "id": "model-assets-commit-pinned",
  "claim": "Every HuggingFace model URL in PINS carries an immutable 40-hex commit SHA (not a branch or tag name), its recorded sha256 matches the LFS X-Linked-Etag, and stages[].model_sha256 in a written sidecar equals the PINS value. A re-tag upstream cannot change what is fetched.",
  "cmd": "python3 tools/pin.py --check-hf-commit-pins --cross-check-sidecar",
  "expect_exit": 0,
  "tags": ["milestone:M5", "security", "supply-chain", "licence"]
}
```

---

### R-13 (Major) — BL-1: make the signing decision

**Add to `BUILD-PLAN.md` M11 body, before the acceptance criteria (`:469`):**

> **The signing decision is made at M11, not deferred.** `installer.iss` has no `SignTool` directive and `build.ps1` has no signing step, so SmartScreen shows *"Windows protected your PC — Unknown publisher"* and the install flow **trains the user to click through the exact warning that exists to stop them running unsigned code** — after which the app downloads ~2 GB and executes it. `PrivilegesRequired=lowest` + `DefaultDirName={autopf}` also resolves to a **user-writable install directory**, so replacing `CometEnhancer.exe` needs no elevation and triggers no UAC prompt. There is currently **no point in the chain at which "is this the real Comet Enhancer, unmodified?" can be answered.** Either adopt **Azure Trusted Signing** (~USD 10/month, no HSM, driven from `signtool` in `build.ps1`) if public release is intended, or **publish a SHA-256 of the installer alongside it**. *Unsigned and unhashed* is the only unacceptable state, and "decide later" resolves to it.

**Add to M11 acceptance criteria:** `· release-installer-attested`

```json
{
  "id": "release-installer-attested",
  "claim": "The shipped installer is either Authenticode-signed with a valid chain, or accompanied by a published SHA-256 file whose digest matches the installer bytes. Shipping neither turns this red.",
  "cmd": "powershell -NoProfile -ExecutionPolicy Bypass -File tools/checks/installer_attested.ps1",
  "expect_exit": 0,
  "timeout_s": 900,
  "tags": ["milestone:M11", "security", "release-blocker", "host:windows", "rung:installed"]
}
```

---

### R-14 (Minor) — BL-2: move the selftest to M0 and close the pip gap

**Amend `BUILD-PLAN.md` M0-C, deliverable (10):**

> **(10) BL-2 — `--selftest`, wired at M0.** `build.ps1` gates on `$pyiExit -ne 0` plus `Test-Path CometEnhancer.exe`, and **PyInstaller's most common real failure — a native dependency it did not discover — is a WARNING, and it exits 0.** That is exactly the `c2pa` Rust `.pyd` case M7 depends on. Add a hidden `--selftest` flag to `app.py` that imports `c2pa`, resolves `ffmpeg`, checks `resource_path("ui","index.html")` exists, prints a one-line verdict and exits non-zero on any failure; invoke it from `build.ps1` after the exe check. **It is wired at M0 because the failure is invisible to every other gate** and M7 is too late to discover the build was never gating. Separately: `build.ps1:16`'s `& cmd /c "py -m pip install pyinstaller … 2>&1" | Out-Null` **never checks `$LASTEXITCODE` and discards the output** — a missing `py`, a pip failure or no network all pass silently. Check the exit code and keep the log.

**Retag `c2pa-collect-binaries-present` (`checks.json:1044`)** — add `milestone:M0` alongside `milestone:M7` — and **add:**

```json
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
}
```

---

### R-15 (Minor) — PR-2, PR-6, WV-2, and the licence denylist

**PR-2 — amend `BUILD-PLAN.md:376` and `:379`** (the M7 schema block) so the constraints are *in* the schema rather than appended as a caution, and record that this amends `ARCHITECTURE.md:276-279`:

```
stages:    [ { index, name, model_file,        # BASENAME ONLY - never the path handed
                                               # to vs-mlrt, which is %APPDATA%-rooted
                                               # and carries the username, once per stage
               model_sha256, model_licence, model_source_url,
               backend, precision, tile, overlap, params{...}, in_dims, out_dims } ]
delivery:  { format, bit_depth, dims, target_mode, target_px, resize_kernel }
                                               # outDir NEVER appears here
engine:    { vspipe_version, ffmpeg_version, ort_version, vsmlrt_version }
                                               # EXTRACTED VERSION NUMBERS ONLY -
                                               # `vspipe --version` and `ffmpeg -version`
                                               # emit banners containing build paths and
                                               # --prefix= configure lines
signing_cert_sha256                            # PR-4
```

**PR-6 — add to M7's order of operations (`:396`):** *"…→ IPTC terms → **dump the emitted manifest store to JSON and audit the bytes**, because `c2pa`'s `Builder` derives ingredient metadata from the source file — including a `title` (the filename) and optionally a thumbnail — unless explicitly configured. The PR-1 and PR-2 constraints must be applied to the **builder call**, not only to the JSON writer, or the sidecar will be clean and the embedded manifest will not. → batch counts."* Add `· prov-manifest-bytes-audited` to M7's acceptance criteria.

**WV-2 — add a row to `BUILD-PLAN.md` §7's table (`:1256-1275`):**

| Not doing | Reason |
|---|---|
| **Removing `--debug` devtools from the frozen build** | `webview.start(debug="--debug" in sys.argv)` works in the frozen build: `CometEnhancer.exe --debug` opens devtools and full JS access to all 24 `Api` methods. For a solo developer's own tool this is the right trade — **recorded as a deliberate decision**, because it is the difference between "no attacker path to page JS" and "no attacker path to page JS unless they can add an argument to a shortcut". |

**Licence denylist — amend `BUILD-PLAN.md:116`** to add the pinning term the audit's `lic-tier1-only` carried and the plan's list dropped: append `` `facefusion-assets` used without a commit-SHA pin `` to `licence_gate.py`'s denylist, so an unpinned re-host URL fails the same gate as an NC identifier.

```json
{
  "id": "prov-manifest-bytes-audited",
  "claim": "The embedded manifest, dumped from a signed output, contains no path-like string, no username, no machine name and no ingredient title derived from the source filename - the c2pa Builder is explicitly configured rather than trusted to default safely.",
  "cmd": "python3 tools/checks/audit_manifest.py tests/fixtures/signed.png",
  "expect_exit": 0,
  "tags": ["milestone:M7", "security", "privacy", "behaviour"]
}
```

---

## 8. Summary for the parent

The absorption did not happen. `BUILD-PLAN.md` does not name `SECURITY-AUDIT.md`, does not list it among its four binding inputs at `:4`, contains **zero** of the audit's 25 finding ids, and its §5 — which is byte-identical to the 76-check `checks.json` on disk — contains **zero** of the audit's 19 proposed check ids.

Two findings arrived anyway, by the planner reaching the same conclusion independently: **LI-1** (an entire milestone, M1) and **BL-3** (`version-sync`). Both were already named in `CHARTER.md` F2 and in the increment's own release checklist, so neither is evidence of absorption.

The most damaging outcome is **not** the seventeen absent findings. It is **PR-1**, where the build plan contains *both* halves of the contradiction — the correct schema at `:374-375` and the path-dependent behaviour at `:519` — and the half that becomes an executable check is the wrong one. `ui-refusal-offers-resolve-to-controls` as specified at `:519` and `sidecar-no-absolute-paths` at `checks.json:1011` are mutually unsatisfiable. Someone will weaken one to make the suite green.

`UX-SPEC.md:158`, `:487`, `:892`, `:951`, `:955` and `ARCHITECTURE.md:273-286` are all unamended; `git log` shows one artefact-writing commit and no follow-up. Zero of the six required cross-artefact amendments were made.

Fifteen diff-ready remediations are specified in §7, each naming the milestone id, the sentence to insert, the artefact and section it amends, and a `checks.json` object written so that reverting the fix fails a check rather than silently returning.
