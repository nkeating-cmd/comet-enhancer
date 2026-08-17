# Third-party notices

_Last updated: 2026-08-17_

Comet Enhancer itself is **MIT** (see `LICENSE`). This file records everything else the
application touches, why it is not a licensing problem for this repository, and what **you** need
to know before using the app — particularly commercially.

## The short version

- **This repository contains no third-party code and no model weights.** 59 tracked files, zero
  binaries, zero vendored libraries. Everything below is downloaded at run time, by the user's own
  machine, from each project's own release channel.
- **Nothing here is redistributed by this project.** The party conveying GPL code to you is the
  upstream project, exactly as with `pip install` or `apt-get`. If you mirror any of these
  binaries yourself, that changes — you become the distributor and the GPL obligations become
  yours.
- **One model is NonCommercial.** `2xLiveActionV1_SPAN` is CC-BY-NC-SA-4.0. NonCommercial binds
  **use**, not just redistribution. If you enhance video commercially with it, you are in breach
  regardless of this repository's MIT licence. It is labelled in the UI and is not the default.

## How the app invokes the GPL components

Comet Enhancer never links against, imports, or shares memory with any GPL component. It:

1. writes a VapourSynth script to a temporary file, then
2. spawns `vspipe.exe script.vpy - | ffmpeg -i pipe:0 ...` as **separate operating-system
   processes**, exchanging video frames over a pipe in the standard **y4m** interchange format.

The FSF's own test for whether two things are one program or two turns on "the mechanism of
communication ... and the semantics of the communication", and states that "pipes, sockets and
command-line arguments are communication mechanisms normally used between two separate programs.
So when they are used for communication, the modules normally are separate programs."
(<https://www.gnu.org/licenses/gpl-faq.html#MereAggregation>)

Frames in a documented interchange format over a pipe are not "exchanging complex internal data
structures". This is the same architecture every VapourSynth and ffmpeg front-end has used for
years.

**One honest caveat.** The generated script calls the vs-mlrt Python API by name
(`vsmlrt.DPIR(...)`), and the FSF takes the view that interpreted code using a GPL library's
*bindings* forms a combined work
(<https://www.gnu.org/licenses/gpl-faq.html#IfInterpreterIsGPL>). That generated script is created
locally, executed once, and never distributed — and the GPL governs distribution, not private
use. Whether shipping a *template* that produces such a script affects this repository's own
licence is not addressed by any authority we could find. It is recorded here rather than glossed
over. This is not legal advice.

## Runtimes and plugins (downloaded at run time, never redistributed)

| Component | SPDX | Source | How it is used |
|---|---|---|---|
| **vs-mlrt** | `GPL-3.0` | <https://github.com/AmusementClub/vs-mlrt> | Neural inference runtime. Loaded by `vspipe`, a separate process. Never linked. |
| **VapourSynth** R76 | `LGPL-2.1-or-later` | <https://github.com/vapoursynth/vapoursynth> | Frame server. Runs as `vspipe.exe`, a separate process, with its own embedded Python. |
| **BestSource** | `MIT` | <https://github.com/vapoursynth/bestsource> | Frame-exact source plugin. Loaded by `vspipe`. |
| **MVTools** | `GPL-2.0` ⚠️ | <https://github.com/dubhater/vapoursynth-mvtools> | Motion-compensated denoise/stabilise. Loaded by `vspipe`. ⚠️ The project states "GPL 2" without "or later"; treat as **GPL-2.0-only** until confirmed with the author. |
| **DeScratch** | `GPL-2.0-only` ⚠️ | <https://github.com/vapoursynth/descratch> | Scratch removal. Loaded by `vspipe`. Source header says "GPL licence v2" with no "or later". |
| **RemoveDirt** | `GPL-2.0-or-later` | <https://github.com/pinterf/RemoveDirt> | Dust/dirt removal. Loaded by `vspipe`. |
| **DotKill** | `MIT` | <https://github.com/dubhater/vapoursynth-dotkill> | NTSC dot-crawl removal. Loaded by `vspipe`. |
| **ffmpeg / ffprobe** | `LGPL-2.1-or-later` or `GPL-2.0-or-later`, depending on the build | <https://ffmpeg.org> | **Not downloaded and not redistributed.** Discovered on the user's `PATH`. Whichever build you installed governs your use of it. |
| **7-Zip** (`7zr.exe`) | `LGPL-2.1-or-later` | <https://www.7-zip.org> | Archive extraction during install. Fetched from 7-zip.org. |
| **Python** (embeddable) | `PSF-2.0` | <https://www.python.org> | The interpreter VapourSynth runs on. Fetched from python.org. |

⚠️ The two GPL-2.0-only components cannot, on paper, be combined into a single work with GPL-3.0
code. They are loaded by `vspipe` — one process boundary further removed from this application
than vs-mlrt is — so this project takes no position on their relationship to each other. It is
noted because an accurate record is more use than a tidy one.

## Build-time dependencies

| Component | SPDX | Note |
|---|---|---|
| **PyInstaller** | `GPL-2.0-with-bootloader-exception` | The bootloader exception explicitly permits shipping applications under any licence. Build tool only; not part of this source. |
| **pywebview** | `BSD-3-Clause` | The desktop shell. |
| **Pillow** | `MIT-CMU` (HPND) | Icon generation, and the independent reader used by the test suite. |

## Neural-network models (downloaded on first use)

Comet Enhancer downloads each model from its author's own release page. **No weights are stored
in this repository.**

### `4xRealWebPhoto_v4_dat2` — CC-BY-4.0 ✅ commercial use permitted

- **Creator:** Philip Hofmann (Phhofm)
- **Licence:** Creative Commons Attribution 4.0 International —
  <https://creativecommons.org/licenses/by/4.0/>
- **Source:** <https://github.com/Phhofm/models/releases/tag/4xRealWebPhoto_v4_dat2>
- **Modifications:** none. The author's own `_fp32_opset17.onnx` export is fetched unmodified.

### `4xNomos2_hq_dat2` — CC-BY-4.0 ✅ commercial use permitted

- **Creator:** Philip Hofmann (Phhofm)
- **Licence:** Creative Commons Attribution 4.0 International —
  <https://creativecommons.org/licenses/by/4.0/>
- **Source:** <https://github.com/Phhofm/models/releases/tag/4xNomos2_hq_dat2>
- **Modifications:** none. The author's own `_fp32.onnx` export is fetched unmodified.

### `2xLiveActionV1_SPAN` — CC-BY-NC-SA-4.0 🔴 **NON-COMMERCIAL USE ONLY**

- **Creator:** jcj83429
- **Licence:** Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International —
  <https://creativecommons.org/licenses/by-nc-sa/4.0/>
- **Source:** <https://github.com/jcj83429/upscaling>
- **Modifications:** none.
- **What this means for you:** NonCommercial restricts uses "primarily intended for or directed
  toward commercial advantage or monetary compensation"
  (<https://creativecommons.org/faq/>). That restriction attaches to **running the model**, not
  merely to sharing it. Enhancing footage for a client, a paid product, or monetised content with
  this model is very likely a breach. Comet Enhancer's MIT licence does not and cannot grant you
  rights to it. The model is labelled in the UI and is **not** the default; a permissive
  alternative is available for anime/general content, and no permissive live-action model of
  comparable quality has yet been identified.

### DPIR and RIFE

Ship inside the vs-mlrt model pack and inherit its terms. See vs-mlrt above.

### Custom ONNX

Whatever you supply. Its licence is yours to comply with.

## Reporting a licensing problem

If you are an author listed here and something is wrong — a licence misstated, attribution
missing or incorrect, or you would rather this project did not reference your work — please open
an issue. It will be corrected or the reference removed.
