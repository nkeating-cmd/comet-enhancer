#!/usr/bin/env python3
"""Standing static gates for Comet Enhancer. Real checks, real exit codes.

    py tools\\check.py             # every gate that applies to a private build
    py tools\\check.py --public    # the above, plus the Tier-1 licence gate

Exit code 0 = all green, 1 = at least one gate failed. Nothing here needs a GPU, VapourSynth,
or an installed AI pack, so it runs anywhere in a couple of seconds - which is the point. Every
gate below exists because the corresponding bug ALREADY SHIPPED at least once:

  * dead-identifier    - an undeclared const threw a ReferenceError under "use strict" and
                         silently emptied the Images batch list for two whole releases.
                         py_compile and `node --check` both pass on an undeclared identifier.
  * element-id parity  - the same class of bug one layer out: $("id") on markup that is not there.
  * css-tokens         - var(--ok, #4ade80) painted a different green for a year behind a fallback.
  * version-parity     - installer.iss drifted to a stale version and shipped mislabelled.
  * bridge-safety      - six bridge calls had no .catch(), so a rejected promise left every
                         button disabled with no way out but restarting the app.
  * licence            - a CC-BY-NC-SA model is in the shipping set; NC binds USE, not just
                         distribution, so this must block a public build, not just be remembered.
"""

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC = "--public" in sys.argv
STRICT = "--strict" in sys.argv        # a skipped gate becomes a failure (use in CI)
RESULTS = []
SKIPPED = []


def gate(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print("  %s  %-18s %s" % ("PASS" if ok else "FAIL", name, detail))
    return bool(ok)


def skip(name, why):
    """A gate that could not run. NOT a pass.

    v0.11.2 got this wrong: when `node` was absent the js-syntax gate printed PASS and the run
    still ended "7/7 gates passed", exit 0. That gate exists precisely because an undeclared
    identifier once emptied the batch list for two releases - so on any machine without node,
    the check reported clean while the one regression it was built to catch could walk straight
    through. A skip is now counted, printed separately, and is a hard failure under --strict.
    """
    SKIPPED.append((name, why))
    print("  SKIP  %-18s %s" % (name, why))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8", errors="replace") as fh:
        return fh.read()


# ---- 1. python syntax -------------------------------------------------------------
py_files = [os.path.join(ROOT, "app.py")] + [
    os.path.join(ROOT, "core", f) for f in sorted(os.listdir(os.path.join(ROOT, "core")))
    if f.endswith(".py")]
r = subprocess.run([sys.executable, "-m", "py_compile"] + py_files, capture_output=True, text=True)
gate("py-compile", r.returncode == 0,
     "%d files" % len(py_files) if r.returncode == 0 else (r.stderr or "")[-200:])

# ---- 2. javascript syntax ---------------------------------------------------------
try:
    r = subprocess.run(["node", "--check", os.path.join(ROOT, "ui", "app.js")],
                       capture_output=True, text=True)
    gate("js-syntax", r.returncode == 0, (r.stderr or "").strip()[-200:] or "ui/app.js")
except (FileNotFoundError, OSError):
    skip("js-syntax", "node not on PATH - JS is UNCHECKED on this machine")

# ---- 3. version parity ------------------------------------------------------------
app_v = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', read("app.py"))
iss_v = re.search(r'#define\s+AppVersion\s+"([^"]+)"', read("installer.iss"))
a = app_v.group(1) if app_v else "?"
b = iss_v.group(1) if iss_v else "?"
gate("version-parity", a == b and a != "?", "app.py=%s installer.iss=%s" % (a, b))

# ---- 4. undefined CSS custom properties -------------------------------------------
css = read("ui", "app.css")
root_block = re.search(r":root\s*\{(.*?)\}", css, re.S)
defined = set(re.findall(r"(--[\w-]+)\s*:", root_block.group(1) if root_block else ""))
used = set(re.findall(r"var\((--[\w-]+)", css))
undef = sorted(used - defined)
gate("css-tokens", not undef, "undefined: %s" % (", ".join(undef) if undef else "none"))

# ---- 5. every $("id") the JS looks up exists in the markup -------------------------
js = read("ui", "app.js")
html = read("ui", "index.html")
html_ids = set(re.findall(r'id="([^"]+)"', html))
js_ids = set(re.findall(r'\$\("([^"]+)"\)', js))
missing = sorted(js_ids - html_ids)
gate("element-ids", not missing,
     "missing: %s" % (", ".join(missing) if missing else "%d lookups all resolve" % len(js_ids)))

# ---- 6. dead identifiers that must stay dead ---------------------------------------
# Each of these was removed after causing a real, shipped bug. A bare grep finding one again -
# in code OR in a comment - means either the bug is back or a comment has defeated the gate.
DEAD = {"ui/app.js": ["IMG_MP" + "_GUARD", "IMG_4X" + "_MODELS"],
        "ui/app.css": ["var(--" + "ok"]}
back = []
for rel, names in DEAD.items():
    body = read(*rel.split("/"))
    back += ["%s:%s" % (rel, n) for n in names if n in body]
gate("dead-identifiers", not back, ", ".join(back) if back else "all absent")

# ---- 7. no bridge call may set a busy state without a rejection path ---------------
# Matches the exact shape that shipped broken: .then(r => { if (r && r.error) { setRunning(false)
unguarded = re.findall(r"\.then\(\(r\)\s*=>\s*\{\s*if\s*\(r\s*&&\s*r\.error\)\s*\{\s*(?:batchRunning[^;]*;\s*)?setRunning\(false\)", js)
gate("bridge-safety", not unguarded,
     "%d unguarded call(s)" % len(unguarded) if unguarded else "all routed through bridge()")

# ---- 7b. the installer's AppMutex must match the one the app actually creates -------
# If these drift, Inno stops refusing to install over a running instance and the protection is
# gone silently - the installer looks for a mutex nothing creates, finds nothing, and proceeds
# to overwrite a locked exe. Two string literals in two files, no compiler to catch it.
m_app = re.search(r'APP_MUTEX\s*=\s*"([^"]+)"', read("app.py"))
m_iss = re.search(r'AppMutex\s*=\s*(\S+)', read("installer.iss"))
a = m_app.group(1) if m_app else "?"
b = m_iss.group(1).strip() if m_iss else "?"
gate("mutex-parity", a == b and a != "?", "app.py=%s installer.iss=%s" % (a, b))

# ---- 8. temp files destined for os.replace must be built on the target volume -------
# os.replace maps to MoveFileExW WITHOUT MOVEFILE_COPY_ALLOWED, so it raises WinError 17 across
# volumes. v0.11.2 built the alpha intermediate in %TEMP% (C:) and replaced it onto a
# user-chosen output that could be on D: - the exception was caught and logged, so transparency
# silently never came back for anyone whose photos live off the system drive.
core_src = read("core", "enhance_core.py")
meta_src = read("core", "imagemeta.py")
sidecar_ok = ("imagemeta.sidecar_tmp(outfile" in core_src
              and "sidecar_tmp(dst" in meta_src
              and 'os.path.join(work, "alpha_merged' not in core_src)
gate("sidecar-tmp", sidecar_ok,
     "replace-targets built beside the output" if sidecar_ok
     else "an os.replace source is NOT on the destination volume")

# ---- 8b. public-repo readiness -------------------------------------------------------
# A public repo with no LICENSE is all-rights-reserved: legally nobody may use it, which is the
# opposite of the intent and is invisible until someone tries. The notices file is the record of
# the third-party analysis, and the NC model must carry its warning where a user actually chooses
# it - not only in a file nobody opens.
_pub_missing = [f for f in ("LICENSE", "THIRD-PARTY-NOTICES.md")
                if not os.path.isfile(os.path.join(ROOT, f))]

# LICENSE must stay a VERBATIM MIT template, because GitHub classifies it with the `licensee`
# gem, which matches against known templates on a similarity threshold. v0.11.5 shipped with ~15
# lines of third-party caveat appended after a "---": the file read fine to a human, the README
# said MIT, and GitHub still reported NOASSERTION / "Other" with no licence badge and no entry in
# licence-filtered search. Caveats belong in THIRD-PARTY-NOTICES.md and the README, never here.
_lic = read("LICENSE").strip() if os.path.isfile(os.path.join(ROOT, "LICENSE")) else ""
_lic_clean = (_lic.startswith("MIT License")
              and _lic.endswith("OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER "
                                "DEALINGS IN THE\nSOFTWARE.")
              and len(_lic.splitlines()) <= 25)
_nc_labelled = ("NON-COMMERCIAL" in read("ui", "index.html").upper()
                and "NON-COMMERCIAL" in read("ui", "app.js").upper())
_nc_not_default = 'value="liveaction2x" selected' not in read("ui", "index.html")
gate("public-ready", not _pub_missing and _nc_labelled and _nc_not_default and _lic_clean,
     "; ".join(filter(None, [
         ("missing " + ", ".join(_pub_missing)) if _pub_missing else "",
         "" if _lic_clean else "LICENSE is not a verbatim MIT template - GitHub will report "
                               "NOASSERTION and show no licence badge",
         "" if _nc_labelled else "the NC model is not labelled in the UI",
         "" if _nc_not_default else "the NC model is the DEFAULT",
     ])) or "LICENSE verbatim-MIT + notices present, NC model labelled and not default")

# ---- 8c. no personal data in TRACKED files -------------------------------------------
# git ls-files, not a filesystem walk: what matters is exactly what a public commit would carry.
# A walk also trips over gitignored runtime state (gpu_cache.json holds a real user path) and
# would report a leak that could never be published.
# Git HISTORY is a separate problem and deliberately out of scope - no edit can fix it, and the
# chosen remedy is a squashed public repo rather than a rewrite.
#
# The patterns are assembled from fragments so this file does not match itself. That is not
# fussiness: two gates in this project have already been defeated by a comment quoting the very
# string they grep for.
# Placeholders are the POINT of a scrub, so a gate that rejects them would push the next person
# back towards a real path. Anything outside this list is treated as a real account name.
# NB the ellipsis alternative carries no \b: a word boundary after "." requires the NEXT
# character to be a word character, which it never is in `C:\Users\...`, so the lookahead
# silently failed and the placeholder was reported as a leak.
_PLACEHOLDER = r"(?:example|user|username|you|yourname|test)\b|\.\.\."
_PERSONAL = {
    "absolute user path": (r"C:\\+" + "Users" + r"\\+(?!" + _PLACEHOLDER + r")[A-Za-z0-9._-]+"),
    "machine name": "legion" + "-26",
    "email address": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
}
_TEXT = (".py", ".js", ".css", ".html", ".md", ".ps1", ".iss", ".json", ".txt")
try:
    _tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                              text=True).stdout.split()
except Exception:
    _tracked = []
_leaks = []
if not _tracked:
    skip("no-personal-data", "git ls-files returned nothing - cannot scope to tracked files")
else:
    for _label, _pat in _PERSONAL.items():
        _hits = 0
        for _rel in _tracked:
            if not _rel.lower().endswith(_TEXT):
                continue
            try:
                with open(os.path.join(ROOT, _rel), encoding="utf-8", errors="replace") as _fh:
                    _hits += len(re.findall(_pat, _fh.read()))
            except OSError:
                pass
        if _hits:
            _leaks.append("%s x%d" % (_label, _hits))
    gate("no-personal-data", not _leaks,
         ", ".join(_leaks) if _leaks
         else "%d tracked files clean of paths, machine names and emails" % len(_tracked))

# ---- 9. Tier-1 licence gate (public builds only) -----------------------------------
# Parsed out of LICENCES.md rather than hardcoded, so the manifest is the single source of truth.
# SCOPE, stated honestly because the v0.11.2 version of this gate overclaimed: it enforces the
# "Models fetched on first use" table only - assets named in backticks with a bare tier cell.
# The "Runtimes and plugins" rows (vs-mlrt GPL-3.0, MVTools/DeScratch/RemoveDirt GPL-2.0) are
# marked "3 for linking" and are deliberately NOT enforced here, because their compliance rests
# on the out-of-process vspipe boundary, not on being absent from the source. A grep cannot
# adjudicate that; a human has to. The gate now says so instead of implying full coverage.
NON_TIER1, BOUNDARY = [], []
for line in read("LICENCES.md").splitlines():
    flat = line.replace("**", "")
    if not flat.startswith("|"):
        continue
    if "| 3 for linking |" in flat:
        m = re.match(r"\|\s*([^|]+?)\s*\|", flat)
        if m:
            BOUNDARY.append(m.group(1).strip("` "))
    elif flat.startswith("| `") and "| 3 |" in flat:
        m = re.match(r"\|\s*`([^`]+)`", flat)
        if m:
            NON_TIER1.append(m.group(1))
if PUBLIC:
    src = read("core", "ai_deps.py") + core_src
    found = [n for n in NON_TIER1 if n in src]
    gate("licence-tier1", not found,
         ("still referenced: " + ", ".join(found)) if found
         else "no Tier-3 asset referenced (%d enforced)" % len(NON_TIER1))
    # ASCII-fold before printing. These names are parsed out of LICENCES.md, which is UTF-8 and
    # contains typographic characters (non-breaking hyphens, en dashes). The Windows console is
    # cp1252 by default, so printing them raw raised UnicodeEncodeError and took the whole gate
    # runner down mid-run - a check that THROWS is worse than one that fails, because the exit
    # code no longer means what the caller thinks it means.
    _names = ", ".join(BOUNDARY).encode("ascii", "replace").decode("ascii")
    print("        note: %d boundary-dependent dep(s) NOT grep-enforced (%s) - compliance rests "
          "on the out-of-process vspipe boundary and needs a human call."
          % (len(BOUNDARY), _names))
else:
    skip("licence-tier1", "not a public build - pass --public to run it (%d Tier-3 asset(s) "
                          "on record)" % len(NON_TIER1))

# ---- summary ------------------------------------------------------------------------
failed = [n for n, ok, _ in RESULTS if not ok]
print("\n%d gate(s) ran, %d passed, %d failed, %d SKIPPED%s"
      % (len(RESULTS), len(RESULTS) - len(failed), len(failed), len(SKIPPED),
         "" if not failed else "\nFAILED : " + ", ".join(failed)))
if SKIPPED:
    print("SKIPPED: " + ", ".join(n for n, _ in SKIPPED)
          + ("  -> FAILING because --strict" if STRICT else "  (not verified on this machine)"))
sys.exit(1 if failed or (STRICT and SKIPPED) else 0)
