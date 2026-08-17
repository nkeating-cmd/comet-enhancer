# SECURITY-AUDIT — Comet Enhancer "PhotoLab" increment

**Date:** 1 August 2026 · **Scope:** architecture-level review of the v0.11.0 → v0.12.0 increment
**Reviewed against source:** `app.py`, `core/enhance_core.py`, `core/ai_deps.py`, `ui/app.js`, `ui/index.html`, `build.ps1`, `installer.iss`, `CLAUDE.md` (as staged at `/mnt/user-data/uploads/App Development/comet-enhancer/`)
**Reviewed against plan:** `CHARTER.md`, `analysis/01-architecture/ARCHITECTURE.md`, `STACK-DECISION.md`, `analysis/02-ux/UX-SPEC.md`

---

## 0. Threat model — stated once, so the rest of this file can be short

Single-user, single-machine, local Windows desktop app. **No server, no auth, no session, no multi-tenancy, no network listener.** Nothing in OWASP's web top-ten applies and none of it appears below.

The three things that are actually true and dangerous:

1. **The app is a downloader of executable content.** ~2 GB of DLLs, archives and model weights are fetched at runtime, extracted into a user-writable directory, and then loaded into a process on the user's box. That is the entire attack surface, and it is large.
2. **The app processes attacker-influenced files.** Drag-and-drop and whole-folder scan. "Attacker-influenced" here means *downloaded from the internet* — a scanned photo from a forum, a folder of images from a shared drive. Not "an attacker on your LAN".
3. **The increment adds an artefact that is designed to be shared.** Every prior output stayed on disk. C2PA-signed images with sidecar JSON are *made to be sent to relatives*. Anything embedded in them leaves the machine by design.

Nic is the sole user **and** the sole developer. So "an attacker who can already run code as the user" is not an interesting adversary — they have already won. The adversaries that matter are: **a compromised upstream release**, **a hostile file**, and **the app itself over-sharing on Nic's behalf**.

**Severity scale.** Critical = a plausible path to code execution, or an irreversible disclosure of personal information, or a release blocker. Major = a real defect with a concrete failure path that needs a fix before ship. Minor = worth doing, cheap, no realistic exploit chain today.

---

## 1. Supply chain — the dominant risk

### 1.1 What is actually verified today

Read `ai_deps.py` end to end. The honest inventory:

| Property | Verified? | Evidence |
|---|---|---|
| **TLS certificate + hostname** | **YES** | `urllib.request.urlopen` with no `context=` argument uses `ssl.create_default_context()` — chain and hostname verified against the Windows root store. There is **no** `ssl._create_unverified_context`, no `context=`, no `verify=False`, and no `certifi` override anywhere in the tree (grepped). Give this credit; it is the one thing that is right. |
| **HTTPS-only across redirects** | **NO** | `urlopen` follows redirects via the default `HTTPRedirectHandler`, which will follow an `https:` → `http:` `Location`. Every GitHub `browser_download_url` redirects to a blob host. Nothing asserts the final scheme. |
| **SHA-256 / any digest of any artefact** | **NO — zero, anywhere** | There is not a single hash comparison in the file. Not for the 880 MB vs-mlrt bundle, not for the 850 MB model pack, not for `7zr.exe`, not for the Python embeddable, not for the ONNX weights. |
| **Signature (Authenticode / GPG / sigstore)** | **NO** | `7zr.exe` is downloaded and executed without an Authenticode check. |
| **Version pin** | **NO — actively anti-pinned** | `_resolve_asset` (`:68-91`) fetches `releases?per_page=20` and returns the **newest** asset whose name matches a loose regex (`models\..*\.7z`, `vsmlrt-windows-x64-generic-gpu\..*\.7z`). It falls back to **pre-releases** if no stable release matches. The app therefore auto-adopts whatever the upstream repo publishes next, with no review and no floor or ceiling. |
| **Length** | **NO** | `_download` (`:94-108`) reads `Content-Length` into `total` and uses it **only for the progress bar**. `got` is never compared to `total`. A stream truncated by a proxy or a dropped connection is silently accepted for every archive. |
| **Anything at all, for two of the three model fetchers** | **Size floor only** | `ensure_photo_model` checks `got >= min_bytes` (`:208`); `ensure_liveaction_model` checks `> 1_000_000` on a ~1.7 MB file (`:124`) — a download truncated at 1.2 MB passes. A size floor is not integrity; a substituted artefact of the right size passes trivially. |
| **Authentication of the GitHub API call** | N/A, and fine | Unauthenticated `api.github.com` is correct here — there is no secret to protect, and adding a token would be worse. The problem is not that the API call is unauthenticated; it is that **the response is trusted to select what gets executed**. |

**Finding SC-1 (Critical) — a compromised upstream release is arbitrary code execution, and the design will fetch it automatically.**

Attack path, concretely:

1. An attacker obtains push/release rights on `AmusementClub/vs-mlrt` (maintainer token, account takeover, repo transfer, or a malicious PR to a release workflow — all documented, recurring events).
2. They publish a release whose asset is named `vsmlrt-windows-x64-generic-gpu.v99.7z`. `_resolve_asset`'s regex `vsmlrt-windows-x64-generic-gpu\..*\.7z` matches; it is newest, so it wins.
3. `_extract_step`'s `else` branch (`:267`) extracts it to `AI_DIR` = `%APPDATA%\CometEnhancer\bin\vs\`.
4. On the next render, `_VPY_PREAMBLE` (`enhance_core.py:635-647`) executes `core.std.LoadPlugin(AID + r"\vsort.dll")` and then **globs `vapoursynth64\plugins\*.dll` and `LoadPlugin`s every single one, name-agnostic**, inside `vspipe.exe`.

`LoadPlugin` is `LoadLibrary`. `DllMain` runs. There is no exploit to write — the delivery channel *is* the payload channel. The same applies to `models.7z` (extracted straight into the plugins dir, `:265`) and to the PyPI restoration wheels (`_extract_wheel_dlls`, `:436-445`, which copies **every** `.dll` in the wheel into that same globbed directory, from a package whose version is resolved as "whatever PyPI says is current" — `_pypi_win_wheel :419-433`).

**Blast radius is bounded by one accident of design and one only:** `_step_done` (`:237-245`) skips the download when the extracted output already exists, so already-installed users are not re-poisoned on every launch. New installs and repairs are. Do not rely on this — `_step_done` for `vsmlrt.7z` tests `isfile(AI_DIR/vsort.dll)`, and any repair that deletes that file re-opens the window.

**Finding SC-2 (Critical) — `7zr.exe` is downloaded unverified and executed, into a directory that is also an executable search path.**

`_ensure_7zr` (`:220-225`) fetches `https://www.7-zip.org/a/7zr.exe` — an unversioned URL on a plain web host — writes it **directly to the final path with no `.part`**, and `_extract_7z` (`:230`) then executes it. `_ensure_7zr` returns early on `os.path.isfile(SEVENZR)` alone: no size check, no hash. An interrupted first download leaves a truncated `7zr.exe` that the app considers installed forever.

Compounding: `SEVENZR` lives in `%APPDATA%\CometEnhancer\bin\`, which is the **third entry** in `_candidates`' tool-discovery list (`enhance_core.py:107`), searched **before** `shutil.which`, and which accepts `.exe`, `.cmd` **and `.bat`** (`:118`). So the app both writes executables to, and resolves `ffmpeg`/`ffprobe`/`vspipe` from, the same user-writable directory. Anything that lands an `ffmpeg.bat` there gets run as a shell script by the next render.

**Finding SC-3 (Major) — redirect chain is unconstrained.** `urlopen` will follow a downgrade to `http:`. On a hostile network (café Wi-Fi, compromised router) that turns every download into a plaintext, tamper-able fetch of a DLL. One-line fix: a redirect handler that rejects any non-`https` `Location`, plus an allowlist of terminal hosts (`objects.githubusercontent.com`, `github.com`, `files.pythonhosted.org`, `huggingface.co`, `cdn-lfs*.huggingface.co`, `www.python.org`, `www.7-zip.org`).

**Finding SC-4 (Major) — the increment adds a 980 MB unhashed blob from a third-party re-host.** `facefusion/facefusion-assets` `models-3.0.0/ddcolor.onnx` is not the upstream author's artefact; it is FaceFusion's re-export of piddnad/DDColor's weights. `ARCHITECTURE.md` §G flags the **licence** question and is right to. It does not flag the **integrity** question, which is worse: a 980 MB binary from a party with no relationship to either this project or the model's author, fetched with no pin and no digest, loaded into the render process. The same applies to `real_esrgan_x4.onnx` (69,539,503 B) from the same host. HuggingFace has a native fix for exactly this (§1.3).

### 1.2 Are ONNX model files themselves an execution risk?

The honest answer, in order of how much it matters:

**1. ONNX is protobuf, not code. There is no scripting, no pickle, no `exec`.** Loading an ONNX file does not, by itself, run anything the author wrote. This is genuinely different from a PyTorch `.pt` and the distinction is real.

**2. Custom operators are not reachable here.** ORT will only load an external custom-op library if the session explicitly calls `RegisterCustomOpsLibrary` / `SessionOptions.register_custom_ops_library`. `vsort` does not (its session creation is `checkSession`/`checkIOInfo` and nothing else). A model referencing an unknown op domain fails session creation with an error; it does not cause a DLL to be loaded. **Rule it out and stop worrying about it.**

**3. External-data references are a real, concrete primitive.** `TensorProto` supports `data_location = EXTERNAL` with a `location` string naming a sibling file. ORT resolves it relative to the model's directory. Recent ORT versions normalise the path and reject traversal, **but the ORT here is whatever is statically compiled into the shipped `vsort.dll`, and this app has no visibility of that version and no way to pin it.** A crafted model is therefore an **arbitrary-file-read-into-a-tensor** primitive: point `location` at a file, and its bytes become weights — which then influence output pixels. That is a slow, noisy, but functioning exfiltration channel from a machine full of family photographs.

**4. A malformed graph gets parsed by two C++ parsers before inference, and one of them was added by this increment's own design.** `ARCHITECTURE.md` §0.1 documents that vs-mlrt's `specifyShape` (`common/onnx_utils.cpp:29-92`) **rewrites the ONNX proto and re-runs ONNX C++ shape inference** before the session is created. So an attacker-supplied 980 MB protobuf is parsed by (a) protobuf, (b) onnx's shape inferencer, (c) ORT's graph resolver and optimisers — all native C++, all in `vspipe.exe`, all historically a source of heap-corruption CVEs. Memory-safety bugs there are code execution.

**5. And none of that is where the risk lives.** Anyone who can substitute an ONNX file over this channel can substitute a **DLL** over the same channel — `models.7z` and `vsmlrt.7z` arrive through identical code with identical (absent) verification, and a DLL needs no exploit at all. **Fix the channel. Do not build ONNX-specific defences.** The one ONNX-specific thing worth doing is cheap and belongs in the pipeline anyway: reject any model whose proto contains an `external_data` reference, since every model this app uses is self-contained. That is a ~10-line protobuf field scan and it closes item 3 outright.

### 1.3 A pinning scheme a solo developer will actually maintain

The brief is right that a hand-maintained SHA-256 manifest for 20 assets is not a plan. It is also not necessary — **the real fetch set is six things**, not twenty:

`vs_portable.zip`, `vsmlrt.7z`, `models.7z`, `bestsource.7z`, `python-3.12.10-embed-amd64.zip`, `7zr.exe` — plus the individually named ONNX (`4xRealWebPhoto_v4_dat2`, `4xNomos2_hq_dat2`, and this increment's `real_esrgan_x4`, `ddcolor`), and three PyPI wheels. **Thirteen entries, and they change perhaps twice a year.**

**The scheme:**

1. **Pin by immutable reference wherever one exists.** Replace `_resolve_asset`'s "newest of 20" with an explicit tag:
   `https://github.com/<repo>/releases/download/<TAG>/<name>`. GitHub release assets under a tag are immutable in practice and a force-retag is visible.
   For HuggingFace, use the commit-pinned form — **HF commit SHAs are immutable by construction**:
   `https://huggingface.co/facefusion/models-3.0.0/resolve/<COMMIT_SHA>/ddcolor.onnx`.
   For PyPI, pin the exact version and use the `files.pythonhosted.org` URL with its digest (PyPI's JSON API already returns `digests.sha256` for every file — `_pypi_win_wheel` is already parsing that JSON and throwing the hash away at `:429-432`).

2. **A single `PINS` dict in `ai_deps.py`.** One entry per artefact: `{url, sha256, bytes, licence, source_note}`. `licence` doubles as the CHARTER-F2 grep target, so the licence gate and the integrity gate read the same table — one place to get wrong instead of two.

3. **Nobody types a hash. Ship `tools/pin.py`.** It resolves each artefact the way `_resolve_asset` does today, downloads it, hashes it, and **rewrites the `PINS` block in place**. Nic runs it when he *intends* to move a pin; the result is a reviewable git diff showing exactly which 64-hex string changed and why. For HF assets it does not even need to download — a `HEAD` returns `X-Linked-Etag` containing the LFS SHA-256.
   `tools/pin.py --check` (no rewrite) reports "upstream has a newer release than the pin" and becomes a `checks.json` entry, so drifting behind upstream is *visible* rather than *automatic*.

4. **Verify in the existing read loop.** `_download` grows `expect_sha256=` / `expect_bytes=`; the hash is computed **incrementally inside the existing `while True: chunk = r.read(...)` loop** — zero extra I/O, zero extra memory, which matters at 980 MB. On mismatch: delete the `.part`, raise with a human message. This is the change that converts `.part`→`os.replace` from a torn-file guard into an actual integrity gate (see SC-6).

Cost: one dict, one 60-line script, one parameter on one function. That is maintainable by one person.

**Finding SC-6 (Minor) — what `.part`→`os.replace` actually buys.** It is used at exactly one of five download sites (`ensure_photo_model:205-215`). `_download` for archives, `_ensure_7zr`, `ensure_liveaction_model` and the Python-embeddable fetch all write straight to the destination. Where it is used, it gives **atomicity**: no half-written file is ever visible at the real path, so a crash mid-download cannot leave a corrupt ONNX that the `os.path.isfile` fast-path then treats as installed. It gives **no integrity whatsoever** — `os.replace` cannot tell a truncated file from a substituted one from a correct one. It is the right idiom and it should be extended to all five sites *as the mechanism that makes hash-checking possible* (hash the `.part`, then `os.replace`), not as a security control in itself.

---

## 2. Archive-extraction safety

**What the code actually does — because the answer differs by archive type and the report should not guess:**

| Path | Mechanism | Traversal safe? |
|---|---|---|
| `vs_portable.zip`, `python-*-embed-amd64.zip` | `zipfile.ZipFile.extractall(AI_DIR)` (`:251-252`, `:314-315`) | **Yes, by the stdlib.** CPython's `ZipFile._extract_member` strips drive letters, strips leading separators, and drops `..` components. Classic zip-slip does not work here. `zipfile` also never creates symlinks. **Do not spend milestone time on this.** |
| `*.7z` (vsmlrt, models, bestsource, removedirt) | `7zr.exe x -y -o<dest> <arc>` (`:230-232`) | **Mostly, by 7-Zip.** Current 7-Zip converts absolute paths to relative and blocks writes outside the `-o` directory. Classic zip-slip is not the live hole. |
| Wheels (`mvtools`, `descratch`, `dotkill`) | `open(os.path.join(dest, os.path.basename(name)))` (`:442`) | **Yes, by construction.** `os.path.basename` on Windows splits on both `/` and `\`, so `..\..\evil.dll` flattens to `evil.dll`. |

So: **member paths are not validated by this code at all — the app is relying entirely on CPython's and 7-Zip's own hardening.** That happens to hold today. It is not a decision anyone made, it is not written down, and it silently breaks if someone swaps `zipfile` for a third-party extractor or ships an old `7zr`.

**Finding AR-1 (Major) — the live hole is same-tree overwrite, not traversal.** `_extract_step`'s `else` branch extracts `vsmlrt.7z` into `AI_DIR` **root** (`:267`). That directory contains `python.exe`, `python3.dll`, `python312.dll`, `vcruntime140.dll` and `python3*._pth` — laid down by `_finalize_vapoursynth`. A substituted archive does not need traversal; it just needs a member called `python.exe`. `_finalize_vapoursynth` then runs `subprocess.run([py, "-m", "vapoursynth", "config"], ...)` (`:348`) — it executes that interpreter. On a first install the ordering is benign (portable zip → vsmlrt.7z → then the embeddable), but on a **repair** — the case where `vsort.dll` was deleted, so `_step_done` returns False and vsmlrt.7z is re-extracted over an existing tree — the ordering favours the attacker.

`_patch_pth` (`:270-296`) makes this worse in a quiet way: it rewrites `python3*._pth` to add `import site` and `lib\site-packages`, so the embedded interpreter will import from a directory the archives also write into.

**Fix (kills AR-1 and AR-3 together, ~15 lines):** extract every archive into a **staging directory under the temp dir**, then copy only an **allowlist of expected filenames** into `AI_DIR` and the plugins dir. The `bestsource.7z` branch already demonstrates the pattern (`:253-263`: extract to `tmp/bs`, then selectively copy). Generalise it. Anything in the archive that is not on the allowlist is logged and discarded — which also gives a free tripwire: an unexpected member name is a signal worth surfacing.

**Finding AR-3 (Minor) — the plugins directory is a load-anything directory.** `_extract_wheel_dlls` copies **every** `.dll` from a PyPI wheel into `vapoursynth64\plugins\`, and `_VPY_PREAMBLE` `LoadPlugin`s **every** `.dll` in that directory by glob. So one compromised PyPI package (three are fetched, all at "whatever version is current") gets a DLL loaded into every render. PyPI account takeover and typosquat-adjacent maintainer compromise are routine. Same allowlist fix; plus pin the three wheel versions and their `digests.sha256`, which `_pypi_win_wheel` is already reading and discarding.

---

## 3. Subprocess and command construction

### 3.1 What is actually interpolated into a shell

Two call sites, and they differ:

- **Video** (`enhance_core.py:812-817`): `aud_in = '-i "%s"' % path` — **the source path is in the shell string**, plus `outfile`, plus the temp `.vpy` path, plus `vsp`/`FFMPEG`.
- **Image** (`:1974-1976`): the pipeline contains `vsp`, the temp `.vpy` path, `FFMPEG`, computed filter/codec args, and **`outfile`**. The *source* path is **not** in the shell string — it goes into the `.vpy` as `r"{SRC}"`.

Both are passed as one string to `run_streaming('cmd /c "' + pipeline + '"')` (`:868`, `:1989`), which reaches `subprocess.Popen(cmd, ...)` with a string on Windows — i.e. straight to `CreateProcess` as a raw command line, parsed by `cmd.exe`.

### 3.2 Testing the project's "safe on Windows in practice" reasoning

**The reasoning half-holds, and it holds for a better reason than the comment gives.** Taking the brief's list one at a time:

| Vector | Verdict |
|---|---|
| `"` (quote) | **Cannot occur.** The Win32 file API rejects `"` in path components. The outer-quote balance of `cmd /c "…"` cannot be broken by a filename. |
| `\|`, `<`, `>`, `*`, `?` | **Cannot occur.** All rejected by the Win32 file API. |
| Newlines / control chars | **Cannot occur** via any normal path. Characters 0x01–0x1F are rejected by the Win32 file API, so drag-drop, Explorer, and `os.listdir` on a normal NTFS volume cannot produce one. |
| `&`, `^` | **Legal in filenames, but inert.** Inside double quotes cmd does not treat `&`, `^`, `(` or `)` as special. The quoting in `'-i "%s"'` and `'"%s"'` genuinely protects these. |
| **`%` (percent)** | **LEGAL in filenames, and NOT protected by quoting.** This is where the reasoning fails. |
| UNC paths | **Legal, accepted, and a real problem.** See below. |
| Alternate data streams | **Not reachable, and the code already blocks the output side.** `_is_image` splits on the final `.`, so `x.jpg:evil.exe` is not routed as an image; and `sanitize()` (`:86-88`) strips `:` from the output basename, so the app cannot be made to *create* a stream. Clean answer — no action. |

**Finding CMD-1 (Major) — `%VAR%` expansion under `cmd /c` is both a correctness bug today and an injection primitive.**

`cmd.exe` performs `%`-expansion in **phase 1** of its parse, *before* it processes `& | ^ < > ( )` in phase 2, and **the expanded text is re-parsed**. Double quotes do not suppress `%` expansion. Therefore:

- **Correctness, today, no attacker:** a photo named `Grad ceremony 100%COMPLETE%.jpg` or a folder named `Trip %2024%` produces a mangled path. The render opens the wrong file or fails with an opaque ffmpeg error. This is a live bug on a perfectly ordinary filename, and it is silent.
- **Injection:** a file named `holiday %FOO% .jpg` where `FOO` expands to `" & <command> & "` yields a working command injection, because the expansion happens before quote and `&` processing. It requires the adversary to control an environment variable *as well as* a filename, so it is not a drive-by — but it is the same defect as the correctness bug, and "you also need an env var" is a weak thing to be relying on.

**And the directory component is never sanitised.** `sanitize()` is applied only to the output *basename* (`:1963`). The directory comes from `opts["outDir"]` — a **free-text field** in the UI (`ui/app.js:182`, `#opt-img-outdir`) — or from `_batch_out_dir(folder, "")` where `folder` is a **dropped folder path** (`app.py:129-136`, `_on_drop` → `scan_folder`). A dropped folder named `Photos %USERPROFILE%` reaches `cmd /c` unfiltered.

**Fix — and it is a net simplification, not added armour: stop using the shell.**

```python
p1 = Popen([vsp, "-c", "y4m", vpy, "-"], stdout=PIPE, ...)
p2 = Popen([FFMPEG, ...] , stdin=p1.stdout, stdout=PIPE, stderr=STDOUT, ...)
p1.stdout.close()
```

This removes `cmd.exe` from the path entirely, which:
- kills `%` expansion and the whole quoting class,
- **deletes the documented gotcha** — the "must be one quoted string or subprocess backslash-escapes the inner quotes" comment at `:862-866` exists *only* because of `cmd`,
- and **fixes the tree-kill problem too**: `cancel_all`'s `taskkill /F /T` workaround (`:534-548`, with its measured 75-second orphan-render incident) exists *only* because `cmd.exe` interposes between `Popen` and the real children. Two `Popen` handles can be terminated directly.

Three known defects collapse into one refactor. `run_streaming` needs to grow a two-process form; that is the whole cost.

**If the planner judges that too large for this increment**, the minimum acceptable fallback is: reject `%` in any path that reaches a shell string, surfaced through the `RefusalCard` component `UX-SPEC` §3.7 already specifies. But note that the fallback leaves the `taskkill` workaround and the quoting comment in place, so it is strictly worse value.

**Finding CMD-2 (Major) — UNC paths are accepted and cause outbound SMB authentication.** Nothing in `_on_drop`, `probe_image`, `scan_folder` or `render_image` rejects `\\host\share\...`. Drag in a file (or a shortcut resolving to one) from an attacker-named UNC path and ffmpeg/BestSource open it, which makes Windows authenticate to that host — the standard NetNTLMv2 hash capture and relay setup. It also silently converts a "local, offline" render into a network transfer of the source file. Fix: reject paths where `os.path.splitdrive(p)[0]` starts with `\\` (and `\\?\UNC\`), with a refusal that says why. Five lines, one refusal string.

**Finding CMD-3 (Minor) — two subprocesses resolve by search order.** `subprocess.Popen(["explorer", "/select,", path])` (`app.py:793`) and `subprocess.run(["taskkill", ...])` (`enhance_core.py:546`) pass bare names. `CreateProcess` searches the application directory and the **current directory** before System32. Use `os.path.join(os.environ["SystemRoot"], "explorer.exe")` and `...\System32\taskkill.exe`. Two lines.

**Finding CMD-4 (Minor) — `open_file` is `os.startfile` on an arbitrary string.** See §5; it is a JS-reachable ShellExecute and belongs there.

---

## 4. The new provenance layer

This is the part of the increment that is *designed* to leave the machine, so it gets the most attention per line of code.

**Finding PR-1 (Critical) — two accepted artefacts specify contradictory sidecar contents, and one of them reintroduces the exact leak class this project has already been bitten by.**

- `ARCHITECTURE.md` §D schema: `source: { filename, sha256, ... }` with the inline comment **"filename only — NEVER the full path (see §G)"**, and §G4 restates it as a hard constraint: *"never put the source path, the machine name, the username, or `outDir` in the manifest"*.
- `UX-SPEC.md` §1 Flow E: *"The refusal offers **Load the original this came from** — a real button, **because the sidecar names the source path and holds its SHA-256**"*, and §4.6 R-6 gates that button on *"the sidecar names a path that exists on disk"*.

These cannot both be built. The build will implement whichever document the implementer reads last, and the UX one is the one with the working button attached, so it will probably win. If it does, **every restored photo Nic sends to a relative carries `%USERPROFILE%\OneDrive\Documents\...\Nana wedding 1932.jpg` in a plain-text file sitting next to it.** The parent brief records a prior incident where the publish-safety scan had to be extended to catch `C:\Users\...` paths leaking into a public repo — I could not find that entry in the staged `CLAUDE.md` and am taking it from the brief, but the *class* is verifiable here regardless, and the sidecar is a worse instance of it than source code: it is attached to the artefact most likely to be shared, and it is generated automatically for every single output.

**Resolution — the UX affordance survives intact without the path.** Store `source.filename` and `source.sha256` only. Implement *Load the original this came from* as a search of (a) the sibling directory and (b) the existing `settings.json` `recent` list for a file whose SHA-256 matches. If nothing matches, say so — which §1 line 158 **already requires** ("if that file is missing, says so rather than offering a button that will fail"). The button's contract is unchanged; only its lookup mechanism changes.

If a path is genuinely wanted for local convenience, put it in a **second, local-only index** under `%APPDATA%\CometEnhancer\`, keyed by output SHA-256, that never travels with the image. That is a deliberate design, not an accident, and it is the one shape that satisfies both documents.

**Finding PR-2 (Major) — three more username-bearing fields the schema does not exclude.**

The §D schema forbids `source.path` and stops there. It does not constrain:

- **`stages[].model_file`** — if written as the path handed to vs-mlrt, it is `C:\Users\<name>\AppData\Roaming\CometEnhancer\bin\vs\vapoursynth64\plugins\models\...`. Same leak, different field, and it appears **once per stage**. Must be **basename only**.
- **`engine.vspipe_version` / `ffmpeg_version` / `ort_version`** — `vspipe --version` and `ffmpeg -version` emit multi-line banners including build paths and `--prefix=` configure lines. Must be a **version-number extraction**, not the raw banner.
- **`delivery`** — clean, provided `outDir` never appears. State it.

**Finding PR-3 (Major) — EXIF/GPS is not leaking today, and the plan must record *why* so it isn't accidentally "fixed".**

Verified from source: output pixels leave `vspipe` as a bare `y4m` on a pipe and are encoded by ffmpeg from `pipe:0` (`:1974-1976`). ffmpeg receives **no input container metadata at all**, so there is nothing to copy — **all EXIF, including GPS, camera serial and original timestamps, is dropped on every output today**. That is a genuine privacy win and it is entirely accidental.

The risk runs the other way: "preserve the original EXIF in the restored file" is an obviously reasonable archival feature request, and the first person to implement it will silently start attaching GPS coordinates of the family home to every shared artefact. Make the *absence* an asserted check (§7 CHK-PROV-3) so the day someone adds `-map_metadata`, the gate says no.

**Finding PR-4 (Major) — the private key is completely unspecified.**

Neither `ARCHITECTURE.md` §D nor `UX-SPEC.md` says where the C2PA signing key lives, who generates it, how it is protected, or how long it is valid. The two ways this goes wrong:

- **One key shipped in the installer, shared by all users.** Then the signature proves nothing: anyone with the installer can extract the key and mint manifests that verify *identically* to Nic's. The manifest's only real property — tamper-evidence bound to *an* identity — is gone, while the UI claims provenance.
- **A key committed to the repo.** A PEM private key in a repo that is being kept open-source-able is the single most-detected secret class in existence. It is also, mercifully, the one thing `gitleaks` catches for free — which is why this belongs in `checks.json` and not in prose.

**Decision to buy:** generate a self-signed cert + key **per install, on first provenance write**, into `%APPDATA%\CometEnhancer\c2pa\` with an ACL restricted to the current user. 10-year validity (a family archive outliving its own signing cert is a worse failure than a long-lived one). Never in the source tree; `*.key`/`*.pem`/`*.p12` in `.gitignore` **and** in the gitleaks path. Record the **certificate SHA-256 fingerprint in the sidecar**, so artefacts signed on two different machines can be reconciled later — which is the one real cost of per-install keys and it is cheap to pay now.

**Finding PR-5 (Major) — "valid but untrusted" is required by ARCHITECTURE and absent from the copy deck.**

`ARCHITECTURE.md` §D is explicit: *"Verify will show 'signature is not from a known certificate list' … **the UI must say it in those words**. A user who believes they have a trusted provenance chain and doesn't is worse off than one with no manifest at all."*

`UX-SPEC.md` §7.9's Written rows say `C2PA manifest — embedded in the image`, and §3.6's complete-state dot title is `Full provenance record written`. **There is no string anywhere in the copy deck about self-signing, trust, or unknown signers.** As specified, the drawer affirmatively reads as trusted provenance.

Concrete failure: Nic (or a recipient) drops a restored photo into `contentcredentials.org/verify`, sees *"signature is not from a known certificate list"*, and reasonably concludes the file has been tampered with — or that the app is broken. The over-claim also devalues the label the way §D warns about.

Fix is two strings:
- §7.9 Written 2 → `C2PA manifest — embedded, signed by this machine. Not issued by a public certificate authority, so other tools will show "unknown signer". It still proves this file has not been altered since it was signed.`
- §3.6 dot title, complete → `Full provenance record written · self-signed`

**Finding PR-6 (Minor) — the embedded manifest is a second copy of the same fields, and it is easier to leak into.** `c2pa`'s `Builder`, unless explicitly configured, derives ingredient metadata from the source file — including a `title` (the filename) and optionally a thumbnail. PR-1 and PR-2's fixes must be applied to the **manifest builder call**, not only to the JSON writer, or the sidecar will be clean and the embedded manifest will not. **Audit the emitted manifest bytes** (`c2pa` can dump a manifest store to JSON) rather than trusting the schema document — that inspection is the check, and it is one command.

---

## 5. pywebview / WebView2 boundary

### 5.1 The exposed surface, enumerated

pywebview exposes **every public attribute of the `js_api` object** as `window.pywebview.api.*`. From `app.py`'s `Api` class, that is **24 methods**:

| Method | Reachable effect from a string |
|---|---|
| **`open_file(path)`** | **`os.startfile(path)` — ShellExecute on an arbitrary string, no extension check.** `.exe`, `.bat`, `.hta`, `.lnk`, `.url`, `.msi`, or a UNC path. This is the single most dangerous method on the object. |
| **`open_path(path)`** | `explorer /select,` if a file; `os.startfile` on the else-branch — same primitive for a directory or a non-existent path. |
| `open_log()` | Fixed path. Safe. |
| **`start` / `start_image` / `start_batch`** | Arbitrary `path` and `outDir` into the render pipeline → §3's shell-string interpolation. |
| **`scan_folder(path)`** | Enumerates any readable directory and returns names + sizes + dimensions to the page. |
| `probe(path)` | ffprobe on any path; **also calls `_remember_recent`**, writing that path into `settings.json`. |
| `probe_image`, `image_preview`, `image_compare` | ffmpeg/ffprobe on arbitrary paths; return **image bytes as `data:` URIs** — i.e. a file-read primitive for anything ffmpeg can decode. |
| `pick_file`, `pick_image`, `pick_folder`, `export_profiles`, `import_profiles` | Open a native dialog — **user-gated**, so an attacker gets a visible prompt, not silent access. Correctly designed. |
| `save_profile`, `delete_profile`, `save_ui_settings` | Write to `settings.json`. Note `save_ui_settings` is a **whole-object replace** (`:664`) — already flagged in `ARCHITECTURE.md` §F as a data hazard; it is also an unvalidated write of page-controlled JSON to disk. |
| `env_info` | Discloses version, `aiModelsDir`, all settings, all profiles, and the **`recent` file list**. |
| `install_ai`, `install_restoration` | Trigger the §1 download machinery. |
| `cancel` | Harmless. |
| `batch_out_dir` | Pure. Harmless. |

### 5.2 Is any of it reachable? — the honest posture

**No remote content is ever loaded into the webview.** Verified: `ui/index.html` has exactly one stylesheet (`app.css`), one script (`app.js`), one image (`logo.png`) — **all local**. No `<a href>` anywhere. No `window.open`. No `fetch`/`XMLHttpRequest`. Preview and comparison bytes travel as `data:` URIs specifically to avoid `file://` subresources. `_bind_dom` sets `prevent_default=True` on `dragover`, which stops WebView2 navigating to a dropped file. **Navigation posture: one document, never navigates.** That is a good posture and it should be written down as a constraint, because it is currently an emergent property rather than a rule.

**`escapeHtml` is used at every `innerHTML` site that takes untrusted data** (`app.js:679, 683, 684`) — filenames and error strings are escaped. One thing to record: `escapeHtml` is `textContent` → `innerHTML`, which escapes `&`, `<`, `>` but **not `"`**. It is therefore correct **only because every current use is in text position**. The first time someone writes `... style="` + escapeHtml(x) + `"`, it is an XSS. That is a review rule, not a bug today.

**Finding WV-1 (Major) — `open_file` is an unguarded ShellExecute, and this increment adds the first attacker-supplied structured input the UI parses.** There is no live path to hostile page JS today. What raises this above theoretical is that Flow E has the app **read a sidecar JSON that arrived with a dropped file** and render its contents — `stages[].name`, `source.filename`, refusal reasons. That is the first time attacker-authored structured data reaches the UI layer, and it lands in a page that holds a shell-execute primitive.

Fixes, all cheap:
- `open_file` must reject anything whose extension is not in the app's own output set (`.png .jpg .jpeg .tif .tiff .webp .bmp .json`) plus directories, and must reject UNC and `.lnk`. If the intent is "reveal the output", use `explorer /select,` for both branches and delete the `os.startfile` fallback.
- Add a CSP meta to `index.html`: `default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'`. Costs nothing, changes nothing today, and turns any future injected `<script src>` or `fetch` into a no-op.
- **Sidecar JSON must be parsed defensively**: size cap, schema validation, and every string treated as hostile at the render site. It is a file that came from the internet.

**Finding WV-2 (Minor) — devtools ship enabled behind a flag.** `webview.start(debug="--debug" in sys.argv)` works in the frozen build too: `CometEnhancer.exe --debug` opens devtools and full JS access to all 24 API methods. For a solo developer's own tool this is the right trade — but it should be a **recorded decision**, not an unnoticed one, because it is the difference between "no attacker path to page JS" and "no attacker path to page JS unless they can add a command-line argument to a shortcut".

---

## 6. Build and release

**Finding BL-1 (Major) — the installer is unsigned, and unsigned installer + runtime downloader is the compounding pair.**

`installer.iss` has no `SignTool` directive; `build.ps1` has no signing step. Consequences, taken together as the brief asks:

- SmartScreen shows "Windows protected your PC — Unknown publisher". The install flow therefore **trains the user to click through the exact warning** that exists to stop them running unsigned code.
- The app they just installed then downloads ~2 GB of unverified DLLs and executes them (§1).
- So there is **no point in the chain at which "is this the real Comet Enhancer, unmodified?" can be answered** — not at install, not at first run, not at model fetch.

Fixing §1 without fixing this leaves the chain rooted in nothing. Fixing this without §1 leaves a signed app that downloads anything.

Also worth recording: `PrivilegesRequired=lowest` + `DefaultDirName={autopf}` resolves to `%LOCALAPPDATA%\Programs\Comet Enhancer` — a **user-writable install directory**. That is a normal and defensible choice for a per-user app, but it means replacing `CometEnhancer.exe` or any bundled DLL needs no elevation and triggers no UAC prompt. It removes the one friction point that would otherwise make binary replacement noisy.

Realistic path for a solo dev: **Azure Trusted Signing** (~USD 10/month, no HSM purchase, driven from `signtool` in `build.ps1`) if public release is intended. If not yet, the minimum is to **publish a SHA-256 of the installer alongside it** — "unsigned and unhashed" is the only unacceptable state.

**Finding BL-2 (Major) — the stderr-trap fix is correct, but a silent build failure is now possible in the other direction, and the increment's most likely shipping defect walks straight through it.**

*Did the fix introduce anything?* One thing, minor: `& cmd /c "py -m PyInstaller $pyiArgs > "$pyiLog" 2>&1"` (`:97`) builds a **shell string with `$root` interpolated**. The backtick-quoting handles the space in the current project path. It would **not** handle `&`, `^` or `%` in a repo path — and `%` there has exactly the same cmd-phase-1 expansion problem as CMD-1. Low likelihood; noted because it is the same defect class surfacing in a second file, which is the argument for fixing the class rather than the instances.

*Is a silent failure now possible in the other direction?* **Yes, in two places.**

1. **Live today, line 16:** `& cmd /c "py -m pip install pyinstaller ... 2>&1" | Out-Null`. `$LASTEXITCODE` is **never checked** and the output is **discarded**. Missing `py`, a pip failure, no network — all pass silently. It is caught indirectly (step 4 then fails), so nothing broken ships, but the diagnostic is destroyed. That is the same cost the original trap imposed, just moved. Check `$LASTEXITCODE` and keep the log.

2. **The one that matters:** `$pyiExit -ne 0` plus `Test-Path CometEnhancer.exe` is the entire gate. **PyInstaller's most common real failure — a native dependency it did not discover — is a WARNING, and it exits 0.** That is precisely the case `ARCHITECTURE.md` §D flags for this increment: `c2pa-python` is a pure-Python wrapper over a bundled Rust `.pyd` that **PyInstaller will not auto-discover** without `--collect-binaries c2pa`. Sequence: PyInstaller warns, exits 0 → `Test-Path` passes → Inno compiles → installer ships → the app dies with `ImportError` **only on a user's machine, only in the frozen build, only the first time they ask for provenance.** The build is green throughout. The project already has one instance of this class on record.

**Fix:** `build.ps1` gains a post-build smoke step. Add a hidden `--selftest` flag to `app.py` that imports `c2pa`, resolves `ffmpeg`, checks `resource_path("ui","index.html")` exists, prints a one-line verdict and exits non-zero on any failure. Then in `build.ps1`, after line 106: `& cmd /c "`"$onedir\CometEnhancer.exe`" --selftest"; if ($LASTEXITCODE -ne 0) { throw ... }`. Without this, the increment's single most likely shipping defect passes the gate.

**Finding BL-3 (Minor) — the version number has two sources of truth, and provenance now depends on it.** `installer.iss:5` `#define AppVersion "0.11.0"` and `app.py:32` `APP_VERSION = "0.11.0"`. Previously a cosmetic drift risk. Now `app_version` is a **field in every sidecar** — so a v0.12.0 release that updates one and not the other permanently mislabels the provenance record's only self-identification, on every file it writes, unrecoverably. Make one authoritative (read the `.iss` define from `build.ps1`, or generate it) and assert equality in `checks.json`.

---

## 7. Licence — treated as release-blocking findings with owners

**LI-1 (Critical, release blocker) — `2xLiveActionV1_SPAN` is CC-BY-NC-SA-4.0 and is in the shipping set.** `ai_deps.py:111-129`. Non-commercial attaches to **use**, not distribution, so the "fetched at runtime, not bundled" argument in the comment at `:113` does not cure it. `CHARTER.md` F2 already names this. **Owner: Nic. Action: delete `LIVEACTION_URL`, `ensure_liveaction_model`, and the corresponding UI option; migrate to the BSD-3 Real-ESRGAN x4plus this increment adds anyway.** Gate: the F2 grep check, extended to `ddcolor` and `facefusion-assets`.

**LI-2 (Major, release-blocking *condition*) — vs-mlrt is GPL-3.0 and the process boundary is the only thing keeping it out of the app.** The argument that works is the FSF's own "pipes, sockets and command-line arguments" test: vs-mlrt is loaded by `vspipe.exe`, a separate process, fed a `.vpy` and a pipe. Two things break it, and **both are one refactor away**:
(a) ever importing `vsmlrt` or `vapoursynth` into the **host** Python — and this increment creates pressure toward exactly that, because the host Python is where `c2pa` lives and where someone will want model hashes for the sidecar;
(b) **shipping** vs-mlrt binaries in the installer rather than fetching them at runtime.
**Owner: whoever builds the provenance milestone.** Make it a check, not a comment (CHK-LIC-2): assert `vsmlrt`/`vapoursynth` are not importable from the host interpreter, and that the installer payload contains no `vs*.dll`.

**LI-3 (Major) — the facefusion re-host is a licence *and* an integrity question; the plan currently treats it as only the former.** `ARCHITECTURE.md` §G correctly demands the licence be established rather than assumed. It does not address that this is a 980 MB unhashed blob from a party with no relationship to the model's author or to this project. **Both questions have the same fix**: pin the HF commit SHA, record the LFS SHA-256, and write that hash into `stages[].model_sha256` — which the provenance layer wants anyway, so the cost is shared. **Owner: the DDColor milestone.** If the licence cannot be established, `STACK-DECISION.md` §Decision 2 already retains "export from upstream Apache-2.0 weights ourselves" as the escape hatch — note that this produces an artefact **whose hash matches nothing published**, which is a provenance cost that must be recorded in the sidecar as a self-export, not hidden.

---

## 8. Findings table

Milestone names below follow the intent implied by `ARCHITECTURE.md` (M0 gate → damage repair → upscaler → pipeline shape → colourise → provenance → UI → release). **The planner owns final numbering; the ownership column is the load-bearing part, not the number.**

| # | Sev | Finding | Attack / failure path | Fix | Milestone owner |
|---|---|---|---|---|---|
| **SC-1** | **Critical** | No integrity check on any download; `_resolve_asset` auto-adopts the newest matching asset from the latest 20 releases, pre-releases included | Upstream release compromise → `.7z` extracted to `AI_DIR`/plugins → `_VPY_PREAMBLE` globs and `LoadPlugin`s every DLL → code execution in `vspipe` | `PINS` dict (13 entries) with tag/commit-pinned URLs + SHA-256; `tools/pin.py` generates it; `_download` verifies incrementally in the existing read loop; `_resolve_asset` demoted to a `--check` diagnostic | **M0 (gate) — must precede any new fetch** |
| **PR-1** | **Critical** | ARCHITECTURE forbids the source path in the sidecar; UX-SPEC Flow E requires it. Contradiction across two accepted artefacts | Build follows UX → every shared restored photo ships `%USERPROFILE%\...` in a plaintext file beside it. Same class as the recorded publish-scan incident, now automatic and attached to the most-shared artefact | Sidecar stores `filename` + `sha256` only. "Load the original" resolves by SHA-256 over the sibling dir + `recent` list. Any path index lives local-only under `%APPDATA%`, keyed by output hash | **Provenance milestone** — and UX-SPEC §1 Flow E / §4.6 R-6 must be amended |
| **SC-2** | **Critical** | `7zr.exe` fetched unverified, no `.part`, existence-only install check, into a directory that is also an executable search path | Substituted/truncated `7zr.exe` executed on every archive step; and anything writing `ffmpeg.bat` to `%APPDATA%\CometEnhancer\bin` is executed by the next render (`_candidates` searches it before `shutil.which`, accepts `.bat`) | Hash-pin `7zr.exe`, download via `.part`, verify then `os.replace`. Remove `.cmd`/`.bat` from `_candidates`' extension list; drop `DATA_DIR/bin` from the search path or restrict it to `7zr.exe` | **M0 (gate)** |
| **LI-1** | **Critical** | `2xLiveActionV1_SPAN` (CC-BY-NC-SA) in the shipping set; NC binds *use*, so runtime fetch does not cure it | Forecloses the open-source option Nic chose to keep (CHARTER F2) | Delete `LIVEACTION_URL`, `ensure_liveaction_model` and the UI option; migrate to Real-ESRGAN x4plus | **Release milestone; owner Nic** |
| **AR-1** | Major | 7z extraction has no member allowlist; `vsmlrt.7z` unpacks into `AI_DIR` root alongside `python.exe`, `python3*.dll`, `python3*._pth` — which `_finalize_vapoursynth` then executes | Substituted archive overwrites the embedded interpreter without needing traversal; repair path (`_step_done` on `vsort.dll`) re-extracts over an existing tree | Extract to a staging dir, copy only an allowlisted set of filenames into `AI_DIR`/plugins. `bestsource.7z` already demonstrates the pattern — generalise it | **M0 / installer-hardening milestone** |
| **CMD-1** | Major | `cmd /c` with interpolated paths; `%` is legal in Windows filenames and cmd expands it in parse phase 1, before `& \| ^` processing, and re-parses the result. Directory component never sanitised (free-text `outDir`, dropped folder names) | Today: `Grad 100%COMPLETE%.jpg` silently opens the wrong path. With a controlled env var: command injection | **Drop the shell** — two `Popen`s wired stdout→stdin. Also deletes the documented quoting gotcha *and* the `taskkill /F /T` orphan workaround. Fallback if deferred: reject `%` via `RefusalCard` | **Pipeline-shape milestone** (it touches `run_streaming`, which that milestone already opens) |
| **CMD-2** | Major | UNC paths accepted by drop, scan and render | ffmpeg/BestSource open `\\attacker\share\x.jpg` → outbound SMB auth → NetNTLMv2 capture/relay; also silently networks a "local, offline" render | Reject `\\`-rooted paths (incl. `\\?\UNC\`) at ingest with a refusal that says why | **M1 (ingest guards)** |
| **SC-3** | Major | Redirects unconstrained; `urlopen` will follow `https:` → `http:` | Hostile network downgrades a DLL download to plaintext and tampers with it | Redirect handler rejecting non-`https`; terminal-host allowlist | **M0 (gate)** |
| **SC-4 / LI-3** | Major | 980 MB DDColor ONNX from a third-party re-host, unpinned, unhashed, licence unestablished | Substitution or re-tag of a re-hosted asset with no relationship to the author; licence failure passes the F2 grep and fails an audit | Pin HF **commit SHA** in the URL; record LFS SHA-256 (free via HEAD `X-Linked-Etag`); write it to `stages[].model_sha256`. Establish the licence or self-export and record it as a self-export | **DDColor milestone** |
| **SC-5** | Major | ONNX-specific risks: external-data references are an arbitrary-file-read primitive; malformed protos are parsed by onnx shape inference (`specifyShape`) *and* ORT in-process | Crafted model reads an arbitrary file into a tensor whose values reach output pixels; or corrupts memory in one of two native parsers | Reject any model whose proto contains an `external_data` reference (~10 lines; every model here is self-contained). **Otherwise fix the channel, not the format** — a DLL substitution over the same channel needs no exploit | **M0 (gate)** — one predicate, cheap |
| **PR-2** | Major | `stages[].model_file` and `engine.*_version` are unconstrained and carry `C:\Users\<name>\...` and build paths | Same leak as PR-1, once per stage, in a file designed to be shared | Schema mandates basename-only for `model_file`; version-number extraction, not raw banner, for `engine.*` | **Provenance milestone** |
| **PR-3** | Major | EXIF/GPS is dropped today only because ffmpeg reads a bare y4m — accidental, undocumented, one feature request from reversal | A future "preserve EXIF" ticket silently attaches home GPS coordinates to every shared artefact | Assert the absence as a check so the gate blocks `-map_metadata` when someone adds it | **Provenance milestone** |
| **PR-4** | Major | C2PA private key location, generation, protection and lifetime are unspecified in both ARCHITECTURE and UX-SPEC | Shared installer key → anyone can forge identical manifests, signature proves nothing. Key in repo → PEM in a repo kept open-source-able | Per-install generation into `%APPDATA%\CometEnhancer\c2pa\`, current-user ACL, 10-year validity, never in the tree, `.gitignore` + gitleaks. Cert fingerprint recorded in the sidecar | **Provenance milestone** |
| **PR-5** | Major | ARCHITECTURE requires the UI to state "valid but untrusted" in those words; UX-SPEC §7.9 has no such string and its complete-state dot reads as trusted provenance | Recipient verifies, sees "signature is not from a known certificate list", concludes the file was tampered with — or over-trusts and devalues the label | Two strings: §7.9 Written 2 and §3.6 dot title | **UI milestone** — amend UX-SPEC §7.9 |
| **WV-1** | Major | `open_file` is `os.startfile` on an arbitrary JS-supplied string (24 methods exposed); Flow E introduces the first attacker-authored structured input the UI parses | No live path today, but a shell-execute primitive sits in a page that is about to render untrusted sidecar JSON | Extension + UNC + `.lnk` allowlist on `open_file`; CSP meta; defensive sidecar parsing (size cap, schema validation, hostile-by-default strings) | **UI milestone** |
| **BL-1** | Major | Installer unsigned; no hash published; user-writable install dir | Install trains the user through SmartScreen, then the app downloads 2 GB of unverified executables. Nothing in the chain answers "is this the real app" | Azure Trusted Signing in `build.ps1` if public release is intended; minimum, publish an installer SHA-256 | **Release milestone** |
| **BL-2** | Major | `build.ps1` gates on exit code only. PyInstaller reports missing native deps as a **warning** and exits 0 — exactly the `c2pa` Rust `.pyd` case | Green build → installer ships → `ImportError` only on a user's machine, only frozen, only when provenance is first used | `app.py --selftest` (imports `c2pa`, resolves `ffmpeg`, checks bundled resources) invoked from `build.ps1` after the exe check. Also check `$LASTEXITCODE` on the line-16 pip call | **Release milestone; gate wired at M0** |
| **LI-2** | Major | vs-mlrt GPL-3.0; only the `vspipe` process boundary keeps it out of a proprietary app. Provenance work creates pressure to import it host-side | An in-process import, or bundling `vs*.dll` in the installer, makes the app a derivative work | Assert as a check: `vsmlrt`/`vapoursynth` not importable from the host interpreter; installer payload contains no `vs*.dll` | **Provenance milestone + release milestone** |
| **AR-3** | Minor | Every DLL from three unpinned PyPI wheels lands in a directory that `_VPY_PREAMBLE` `LoadPlugin`s by glob | One compromised PyPI package → DLL loaded into every render | Same allowlist as AR-1; pin the three wheel versions and use the `digests.sha256` `_pypi_win_wheel` already reads and discards | **M0 / installer-hardening** |
| **SC-6** | Minor | `.part`→`os.replace` used at 1 of 5 download sites; model-ready predicates are size floors only | Truncated-but-large download passes `> 1_000_000`; other sites can leave torn files at the real path | Extend `.part` to all five sites **as the hook for hash verification** | **M0 (gate)** |
| **CMD-3** | Minor | `explorer` and `taskkill` resolved by CreateProcess search order (app dir, then cwd) | Planted `explorer.exe` in the working directory | Absolute `%SystemRoot%` paths. Two lines | **M1** |
| **BL-3** | Minor | `APP_VERSION` and `installer.iss` `AppVersion` are two sources of truth; `app_version` is now a sidecar field | A forgotten bump permanently mislabels the provenance record on every file written | One authoritative source; equality asserted in `checks.json` | **Release milestone** |
| **WV-2** | Minor | `--debug` opens devtools in the frozen build | Anyone able to add an argument to a shortcut gets full JS access to all 24 API methods | Keep it, but record it as a deliberate decision | **Release milestone (decision record only)** |
| **PR-6** | Minor | `c2pa` `Builder` derives ingredient title (filename) and thumbnails from the source unless configured | Sidecar clean, embedded manifest not | Apply PR-1/PR-2 to the builder call; **audit emitted manifest bytes**, don't trust the schema doc | **Provenance milestone** |

**Explicitly assessed and dismissed — do not spend milestone time here:** zip-slip via `zipfile` (CPython sanitises member paths); zip-slip via `7zr` (current 7-Zip blocks writes outside `-o`); traversal via `_extract_wheel_dlls` (`os.path.basename` flattens); alternate data streams (`_is_image` won't route them; `sanitize()` strips `:` from output basenames); XSS at current `innerHTML` sites (`escapeHtml` applied correctly at all three); `"`/`|`/`<`/`>`/newlines in paths reaching `cmd` (rejected by the Win32 file API); ONNX custom operators (`vsort` registers none, ORT will not load a custom-op library unbidden); unauthenticated GitHub API *per se* (correct — the defect is trusting the response to select executables, not the lack of a token); remote content in the webview (there is none).

---

## 9. Proposed `checks.json` entries

Every finding above that can be a command should be. These are written to be runnable, not aspirational.

```json
[
 {"id":"supply-pins-complete",
  "claim":"Every runtime-downloaded artefact has a pinned URL and a SHA-256 in ai_deps.PINS",
  "cmd":"py tools/pin.py --verify-manifest","expect_exit":0,"tags":["security","supply-chain"]},

 {"id":"supply-no-floating-resolution",
  "claim":"No runtime code path selects a download by scanning releases; _resolve_asset is diagnostic-only",
  "cmd":"py tools/check_no_floating_fetch.py","expect_exit":0,"tags":["security","supply-chain"]},

 {"id":"supply-https-only",
  "claim":"Every pinned URL is https and resolves to an allowlisted host",
  "cmd":"py tools/pin.py --check-hosts","expect_exit":0,"tags":["security","supply-chain"]},

 {"id":"onnx-no-external-data",
  "claim":"No installed .onnx contains an external_data reference",
  "cmd":"py tools/check_onnx_selfcontained.py","expect_exit":0,"tags":["security","supply-chain"]},

 {"id":"extract-allowlist",
  "claim":"Archive extraction copies only allowlisted filenames into AI_DIR and the plugins dir",
  "cmd":"py -m pytest tests/test_extract_allowlist.py -q","expect_exit":0,"tags":["security"]},

 {"id":"no-shell-pipeline",
  "claim":"No render path constructs a cmd /c shell string",
  "cmd":"py tools/grep_gate.py --deny \"cmd /c\" --in core/ enhance_core.py","expect_exit":0,"tags":["security"]},

 {"id":"ingest-rejects-hostile-paths",
  "claim":"Paths containing % or rooted at UNC are refused at ingest, not passed to the pipeline",
  "cmd":"py -m pytest tests/test_ingest_guards.py -q","expect_exit":0,"tags":["security","behaviour"]},

 {"id":"prov-no-absolute-paths",
  "claim":"No sidecar or embedded C2PA manifest contains a drive-rooted path, a UNC path, the username, or the machine name",
  "cmd":"py -m pytest tests/test_sidecar_no_paths.py -q","expect_exit":0,"tags":["security","privacy"]},

 {"id":"prov-manifest-bytes-audited",
  "claim":"The embedded manifest, dumped from a signed output, contains no path-like or username-like string",
  "cmd":"py tools/audit_manifest.py tests/fixtures/signed.png","expect_exit":0,"tags":["security","privacy"]},

 {"id":"prov-no-exif-passthrough",
  "claim":"Rendered outputs carry no EXIF/GPS from the source",
  "cmd":"py -m pytest tests/test_no_exif_passthrough.py -q","expect_exit":0,"tags":["privacy","behaviour"]},

 {"id":"prov-key-not-in-tree",
  "claim":"No private key material exists anywhere in the repo or its history",
  "cmd":"gitleaks detect --no-banner --redact","expect_exit":0,"tags":["security"]},

 {"id":"prov-untrusted-copy-present",
  "claim":"The provenance UI states the certificate is self-signed and not from a public CA",
  "cmd":"py tools/grep_gate.py --require \"not issued by a public certificate authority\" --in ui/","expect_exit":0,"tags":["security","ux"]},

 {"id":"webview-no-remote-content",
  "claim":"No http(s) subresource or navigation target exists in ui/",
  "cmd":"py tools/grep_gate.py --deny \"http://\" --deny \"https://\" --in ui/","expect_exit":0,"tags":["security"]},

 {"id":"webview-open-file-guarded",
  "claim":"open_file refuses non-image, non-json, .lnk and UNC targets",
  "cmd":"py -m pytest tests/test_api_open_file.py -q","expect_exit":0,"tags":["security","behaviour"]},

 {"id":"lic-tier1-only",
  "claim":"No non-Tier-1 model identifier appears in the source tree",
  "cmd":"py tools/grep_gate.py --deny 2xLiveActionV1_SPAN --deny codeformer --deny gfpgan --deny deoldify --deny facefusion-assets --deny ddcolor@unpinned","expect_exit":0,"tags":["licence","release-blocker"]},

 {"id":"lic-gpl-process-boundary",
  "claim":"vsmlrt/vapoursynth are not importable from the host interpreter and no vs*.dll is in the installer payload",
  "cmd":"py -m pytest tests/test_gpl_boundary.py -q","expect_exit":0,"tags":["licence","release-blocker"]},

 {"id":"build-frozen-selftest",
  "claim":"The frozen exe can import c2pa, resolve ffmpeg and find its bundled UI",
  "cmd":"dist\\CometEnhancer\\CometEnhancer.exe --selftest","expect_exit":0,"tags":["build","release-blocker"]},

 {"id":"build-version-single-source",
  "claim":"app.APP_VERSION equals installer.iss AppVersion",
  "cmd":"py tools/check_version_sync.py","expect_exit":0,"tags":["build"]},

 {"id":"settings-back-compat",
  "claim":"A v0.11.0 settings.json produces byte-identical v0.11.0 render behaviour on v0.12.0",
  "cmd":"py -m pytest tests/test_settings_backcompat.py -q","expect_exit":0,"tags":["behaviour"]}
]
```

---

## 10. Findings that MUST be written into BUILD-PLAN milestone bodies — not merely cited from this file

`BUILD-PLAN.md` does not exist yet (`.state.json` lists it as a pending artefact). This section is the handover contract. **The red-team gate will grep the milestone bodies for these, not this file.** A milestone that references "see SECURITY-AUDIT.md" has not absorbed the finding.

**Into Milestone 0 (the gate) — as gate conditions, alongside the existing DDColor/scunet/swinir probes:**

1. **SC-1 + SC-6 + SC-3:** the `PINS` dict, `tools/pin.py`, `_download(expect_sha256=, expect_bytes=)`, `.part` at all five download sites, and the https-only redirect handler. M0 already blocks all other work; the fetch-integrity work belongs there because **every later milestone adds a new fetch**, and adding fetches to an unverified downloader multiplies the debt.
2. **SC-2:** hash-pin `7zr.exe`; remove `.cmd`/`.bat` from `_candidates`; restrict or drop `DATA_DIR/bin` from tool discovery.
3. **SC-5:** the external-data rejection predicate — one function, and M0 is already creating a 512² DDColor session, so it is the cheapest place to run it.
4. **AR-1 + AR-3:** staging-dir + allowlist extraction, and pinned wheel versions with PyPI digests.
5. **BL-2:** `--selftest` must exist and be wired into `build.ps1` **at M0**, because the `c2pa` `--collect-binaries` failure is invisible to every other gate and it is this increment's most likely shipping defect.

**Into the damage-repair / first-code milestone (M1):**

6. **CMD-2 + CMD-3:** UNC rejection at ingest with a `RefusalCard` entry, and absolute paths for `explorer`/`taskkill`.

**Into the pipeline-shape milestone (the `render_photo_pipeline` orchestrator):**

7. **CMD-1:** the shell removal. It must be scheduled **here**, not deferred, because this milestone already opens `run_streaming` for the two-pass/three-pass orchestration — doing it later means opening the same function twice. The milestone body must state that removing `cmd /c` also retires the `taskkill /F /T` workaround and the quoting comment, so the acceptance criteria cover cancellation behaviour.

**Into the DDColor milestone:**

8. **SC-4 / LI-3:** HF **commit-SHA-pinned** URL, LFS SHA-256 recorded, licence of the re-hosted asset **established in writing or the asset replaced by a self-export**. This is a milestone exit condition, not a note. If it resolves to a self-export, the milestone body must also say the sidecar records it as a self-export whose hash matches nothing published.

**Into the provenance milestone — this is the milestone that most needs the findings inline, because five of them change its own specification:**

9. **PR-1:** the sidecar schema in the milestone body must show `source: { filename, sha256 }` **with no path field**, and the milestone must include the amendment to `UX-SPEC.md` §1 Flow E and §4.6 R-6 (SHA-256 lookup, not stored path). Shipping the milestone without touching UX-SPEC leaves the contradiction live.
10. **PR-2:** `stages[].model_file` = basename only; `engine.*` = extracted version numbers only. Written into the schema block, not appended as a caution.
11. **PR-4:** key generation, location, ACL, validity and `.gitignore`/gitleaks coverage are **deliverables of this milestone**, with the cert fingerprint added to the sidecar schema.
12. **PR-3:** the no-EXIF-passthrough assertion.
13. **PR-6:** manifest-bytes audit as an acceptance step, distinct from the sidecar test.
14. **LI-2:** the GPL process-boundary assertion belongs here specifically, because this is the milestone where someone will be tempted to import `vsmlrt` host-side for model hashes. The milestone body must name that temptation and forbid it, and say where model hashes come from instead (the `PINS` table from M0 — which is the reason M0 owns SC-1).

**Into the UI milestone:**

15. **PR-5:** the two copy strings, as an edit to `UX-SPEC.md` §7.9 and §3.6, not as a footnote.
16. **WV-1:** `open_file` allowlist, CSP meta, and defensive sidecar parsing (size cap + schema validation + hostile-string handling), because Flow E is where untrusted JSON first reaches the UI.

**Into the release milestone:**

17. **LI-1:** removal of `2xLiveActionV1_SPAN` — a release blocker with Nic as owner, named in the milestone body with its exit condition.
18. **BL-1:** signing decision (Trusted Signing, or published installer SHA-256) — a decision that must be *made*, not deferred.
19. **BL-3:** single-source version.
20. **WV-2:** the `--debug` decision, recorded.

**One cross-cutting instruction for the planner.** Six findings (SC-1, PR-1, PR-4, PR-5, LI-2, BL-2) change the *content of other accepted artefacts* — `ARCHITECTURE.md` §D's schema, `UX-SPEC.md` §1/§3.6/§4.6/§7.9, and `build.ps1`. A milestone that implements the fix without amending the source artefact leaves the next reader with the old, wrong specification. **Each of those six milestone bodies must name the artefact and section it amends.**
