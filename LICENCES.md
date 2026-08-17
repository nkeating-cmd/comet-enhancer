# Licence manifest — Comet Enhancer

_Last updated: 2026-08-15 (v0.11.2). Maintained by hand; enforced by `tools/check.py --public`._

Nic's decision of record (1 + 2 August 2026): **the open-source option stays alive, so Tier-1
licences only** — CC-BY-4.0, BSD-3-Clause, Apache-2.0, MIT — **for code _and_ weights**.

This file exists because that decision is currently unenforced. A licence that lives only in a
CLAUDE.md paragraph gets violated by the next person who adds a model, including a future Claude.
`tools/check.py --public` reads the table below and fails the build if a non-Tier-1 asset is still
wired in.

## Tiers

| Tier | Licences | May ship in a public build? |
|---|---|---|
| **1** | CC-BY-4.0, BSD-3-Clause, Apache-2.0, MIT | Yes |
| **2** | Other permissive / unclear, case by case | No — needs a decision first |
| **3** | Non-commercial (CC-BY-NC-*), no licence at all | **Never** |

## Models fetched on first use

| Asset | Used for | Licence | Tier | Status |
|---|---|---|---|---|
| `4xRealWebPhoto_v4_dat2` | Images — "Photo" | CC-BY-4.0 | 1 | ✅ clean |
| `4xNomos2_hq_dat2` | Images — "Scan" | CC-BY-4.0 | 1 | ✅ clean |
| `2xLiveActionV1_SPAN` | Video — live-action 2× upscale | **CC-BY-NC-SA** | **3** | 🔴 **blocks a public build** |
| DPIR (`drunet_color`, `drunet_deblocking_color`) | Deblock / denoise, both paths | Ships inside the vs-mlrt model pack — see the runtime row below | — | inherits vs-mlrt |
| RIFE | Frame interpolation | Ships inside the vs-mlrt model pack | — | inherits vs-mlrt |
| Custom ONNX | User-supplied | Whatever the user chose | n/a | user's responsibility |

## Runtimes and plugins

| Component | Licence | Tier | Note |
|---|---|---|---|
| VapourSynth R76 | LGPL-2.1 | 2 | Separate process, dynamically linked — not statically bound into our binary. |
| **vs-mlrt** | **GPL-3.0** | **3 for linking** | The larger copyleft question. Kept strictly behind the out-of-process `vspipe` boundary; that is the argument that holds under the FSF's own "pipes, sockets and command-line arguments" test. **Do not import it in-process, ever.** |
| BestSource | MIT | 1 | |
| MVTools | GPL-2.0 | 3 for linking | Restoration pack, `vspipe` side of the boundary. |
| DeScratch | GPL-2.0 | 3 for linking | Restoration pack. |
| RemoveDirt | GPL-2.0 | 3 for linking | Restoration pack. |
| DotKill | **MIT** | 1 | Recorded here because CLAUDE.md previously mis-stated this as GPL-2 — it was never part of the restoration pack's copyleft problem. |
| ffmpeg | LGPL/GPL depending on the build | 2 | Not redistributed by us; discovered on the user's PATH or installed by them. |
| 7zr.exe | LGPL-2.1 | 2 | Fetched from 7-zip.org at install time, not redistributed. |

## 🔴 CORRECTION 2026-08-17 — this file previously overstated the blocker

An earlier version of this file concluded: *"CE is safe to keep using privately, and is not safe
to open-source today."* **That was wrong, and it was wrong in the direction that stops work
happening.** It treated the NonCommercial model as a bar to publishing the repository. It is not:

- **The repository contains no weights and no third-party code.** 59 tracked files, zero
  binaries. The NC model has never been in it.
- **NonCommercial binds _use_.** It constrains what a *user* may do with the model, which is a
  labelling and warning obligation — not a reason the source cannot be published.
- **The GPL posture is the ordinary one for this class of app.** `fork` + `exec` + a pipe
  carrying y4m frames is, on the FSF's own published test, the textbook "separate programs"
  case. Nothing GPL is redistributed; the installer points the user's machine at each project's
  own release channel, exactly as `pip` does.

The genuine prerequisites were different, and mostly clerical: **there was no `LICENSE` file at
all** (which makes a public repo all-rights-reserved and legally unusable), no
`THIRD-PARTY-NOTICES.md`, no CC-BY-4.0 attribution, and no warning on the NC model.

Those are now in place. See `LICENSE`, `THIRD-PARTY-NOTICES.md`, and the labelled model in the UI.
The remaining judgement call is personal data in the git history, not licensing.

One thing genuinely unsettled, recorded rather than glossed: the `.vpy` template names the
vs-mlrt Python API directly, and the FSF holds that interpreted code using a GPL library's
bindings forms a combined work. The generated script is never distributed, so no obligation is
triggered — but no authority addresses whether shipping the *template* matters. Not legal advice.

## The historical blocker note (kept for the reasoning)

**`2xLiveActionV1_SPAN` is CC-BY-NC-SA and is in the shipping set today.** Non-commercial binds
*use*, not merely distribution, so fetch-on-first-use does **not** cure it.

It has deliberately **not** been deleted in v0.11.2. It is the only working live-action video
upscaler in the app, and the planned replacement
(`2xPublic_realplksr_dysample_layernorm_real`, Apache-2.0) depends on
`probe-dysample-gridsample-dml` — an unverified DirectML question about a 4-D `GridSample` op.
Deleting the model before the replacement is proven would remove a working feature and leave
nothing in its place. Also note the plan's own honest caveat: the replacement is a **licence-driven
downgrade, and a quality regression should be expected**, not parity.

So the position is: **CE is safe to keep using privately, and is not safe to open-source today.**
That is now enforced rather than remembered — `tools/check.py --public` exits non-zero while the
model is still referenced.

Never ship upstream `hongyuanyu/SPAN` checkpoints either: that repository has no LICENSE file at
all, which is Tier 3 by default, not "probably fine".

## Note on Upscayl (reviewed 2026-08-15)

Upscayl was assessed as a source of ideas for this app. **Its code cannot be used here.**

- `upscayl/upscayl` (the Electron app) and `upscayl/upscayl-ncnn` (the inference backend) are both
  **AGPL-3.0** — strong copyleft, including the §13 network clause. Incompatible with the Tier-1
  ceiling above, so no code may be copied and no binary may be bundled.
- Their `custom-models` repository has **no LICENSE file of its own**.
- Their bundled model set is *worse* than ours on this axis: of the seven defaults, Remacri and
  UltraSharp are **CC-BY-NC-SA**, and three (`upscayl-standard-4x`, `upscayl-lite-4x`,
  `digital-art-4x`) have **no documented provenance at all**. Only HFA2k (CC-BY-4.0) is clean.

Mechanisms and product ideas are not copyrightable, and those are what was taken — see
`BACKLOG.md` § "What Upscayl was worth". Nothing was copied.
