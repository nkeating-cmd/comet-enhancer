<#
    Comet Enhancer - one-command update: source -> built -> installed -> running.

    WHY THIS EXISTS
      The AI path only works when sys.frozen is True. Running `py app.py` in dev
      makes _data_dir() return the project folder, so ai_deps.AI_DIR points at
      <project>\bin\vs (empty) and vspipe_path() returns None -> "AI pack not
      installed". The real 2.07 GB pack lives at %APPDATA%\CometEnhancer\bin\vs and
      is only reachable from an INSTALLED build. So: to test the AI path you must
      build -> install -> launch. This script makes that one command.

    PATHS
      Everything resolves from $PSScriptRoot - no hardcoded project path. Move or
      copy the folder anywhere, or run it on a second machine, and it still works.
      The only absolute paths are Program Files fallbacks for Inno Setup, and those
      are tried AFTER the registry.

    USAGE (run from the project root, in a NON-ADMIN PowerShell)
      .\update.ps1                    Build only -> dist\CometEnhancer-Setup-v<ver>.exe
      .\update.ps1 -Install           Build, then install silently
      .\update.ps1 -Install -Launch   Build, install, launch  <- the headline loop
      .\update.ps1 -SkipChecks        Skip preflight (fast iteration)
      .\update.ps1 -NoKill            Refuse if the app is running (default: close it)

    RUNNING INSTANCE
      A running Comet Enhancer is CLOSED automatically - that is the default, because
      -Launch leaves it running and the next -Install -Launch would otherwise always
      trip the guard. Pass -NoKill to refuse instead. (-Force is a deprecated no-op.)

    VERSION
      APP_VERSION in app.py is the single source of truth. installer.iss is bumped
      to match automatically; drift is impossible after this script runs.

    NEVER deletes %APPDATA%\CometEnhancer (the 1.8 GB AI pack + models).
#>

[CmdletBinding()]
param(
    [switch]$Install,
    [switch]$Launch,
    [switch]$SkipChecks,
    [switch]$NoKill,
    # Deprecated: closing a running instance is now the default. Accepted so existing
    # muscle memory / notes keep working; it is a no-op.
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$sw = [System.Diagnostics.Stopwatch]::StartNew()

$root = $PSScriptRoot
if (-not $root) { $root = (Get-Location).Path }
Set-Location $root

function Step($m) { Write-Host "`n== $m" -ForegroundColor Cyan }
function Info($m) { Write-Host "   $m" -ForegroundColor Gray }
function Ok($m)   { Write-Host "   OK  $m" -ForegroundColor Green }
function Warn($m) { Write-Host "   !   $m" -ForegroundColor Yellow }
function Die($m) {
    Write-Host "`nFAILED: $m`n" -ForegroundColor Red
    exit 1
}

# ---------------------------------------------------------------- discovery --
# Do NOT trust %ProgramFiles(x86)% - it is not set in every shell (verified on
# this machine: it expands to "", which silently yields "\Inno Setup 6\ISCC.exe"
# and a bogus "not found"). Registry first, then literal paths.
function Find-ISCC {
    $cand = New-Object System.Collections.Generic.List[string]

    $cmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($cmd) { $cand.Add($cmd.Source) }

    foreach ($k in @(
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1',
        'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1'
    )) {
        $loc = (Get-ItemProperty -Path $k -ErrorAction SilentlyContinue).InstallLocation
        if ($loc) { $cand.Add((Join-Path $loc 'ISCC.exe')) }
    }

    foreach ($p in @(
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
        'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
        'C:\Program Files\Inno Setup 6\ISCC.exe'
    )) { $cand.Add($p) }

    $cand | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}

# Installed app location: PrivilegesRequired=lowest means {autopf} resolves to
# %LOCALAPPDATA%\Programs for a non-admin install. Ask the registry first.
function Find-InstalledExe {
    foreach ($k in @(
        'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{7E2A40C1-5B7C-4D5E-9A1B-CometEnhancer}_is1',
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{7E2A40C1-5B7C-4D5E-9A1B-CometEnhancer}_is1',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\{7E2A40C1-5B7C-4D5E-9A1B-CometEnhancer}_is1'
    )) {
        $loc = (Get-ItemProperty -Path $k -ErrorAction SilentlyContinue).InstallLocation
        if ($loc) {
            $exe = Join-Path $loc 'CometEnhancer.exe'
            if (Test-Path $exe) { return $exe }
        }
    }
    @(
        "$env:LOCALAPPDATA\Programs\Comet Enhancer\CometEnhancer.exe",
        'C:\Program Files\Comet Enhancer\CometEnhancer.exe',
        'C:\Program Files (x86)\Comet Enhancer\CometEnhancer.exe'
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
}

Write-Host "== Comet Enhancer update ==" -ForegroundColor Cyan
Info "Root: $root"

# ------------------------------------------------- version (single source) --
$appPy = Join-Path $root 'app.py'
$issPath = Join-Path $root 'installer.iss'
if (-not (Test-Path $appPy))   { Die "app.py not found. Run this from the project root." }
if (-not (Test-Path $issPath)) { Die "installer.iss not found. Run this from the project root." }

$vm = [regex]::Match((Get-Content $appPy -Raw), 'APP_VERSION\s*=\s*"([^"]+)"')
if (-not $vm.Success) { Die 'Could not read APP_VERSION from app.py (expected: APP_VERSION = "x.y.z").' }
$version = $vm.Groups[1].Value
Info "Version (from app.py): $version"

# ------------------------------------------------------------- preflight ----
if ($SkipChecks) {
    Warn "Preflight SKIPPED (-SkipChecks)."
} else {
    Step "Preflight"

    # Elevation: PyInstaller refuses to run elevated.
    $isAdmin = ([Security.Principal.WindowsPrincipal] `
        [Security.Principal.WindowsIdentity]::GetCurrent()
    ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if ($isAdmin) { Die "This PowerShell is elevated. PyInstaller refuses to run as admin - use a normal PowerShell." }

    # Python
    $pyv = (& py --version 2>&1) | Out-String
    if ($LASTEXITCODE -ne 0) { Die "Python launcher 'py' not found or failing.`n$pyv" }
    Ok ("Python: " + $pyv.Trim())

    # PyInstaller
    $piv = (& py -m PyInstaller --version 2>&1) | Out-String
    if ($LASTEXITCODE -ne 0) {
        Die "PyInstaller not available.`nInstall with:  py -m pip install pyinstaller`n$piv"
    }
    Ok ("PyInstaller: " + $piv.Trim())

    # Declared dependencies. pywebview and Pillow were imported but never installed or checked
    # by either script, so the build was reproducible only on a machine that already happened to
    # have them. Import-test rather than pip-check: what matters is whether THIS interpreter can
    # load them, not what pip's metadata says.
    $modules = @{ 'webview' = 'pywebview'; 'PIL' = 'Pillow' }
    foreach ($m in $modules.Keys) {
        & py -c "import $m" 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Die ("Required module '$m' (" + $modules[$m] + ") is not importable.`n" +
                 "Install everything with:  py -m pip install -r requirements.txt")
        }
    }
    Ok "dependencies: pywebview, Pillow (see requirements.txt)"

    # Syntax check the Python we are about to freeze. Surface the real error.
    # core\imagemeta.py was missing from this list until v0.11.3 - the newest and most
    # load-bearing module (EXIF + alpha), and the one whose absence enhance_core's try/except
    # does NOT cover, because that catches ImportError and not SyntaxError.
    $targets = @('app.py', 'core\enhance_core.py', 'core\ai_deps.py', 'core\imagemeta.py')
    foreach ($t in $targets) {
        if (-not (Test-Path (Join-Path $root $t))) { Die "Missing source file: $t" }
    }
    $pcOut = (& py -m py_compile @targets 2>&1) | Out-String
    if ($LASTEXITCODE -ne 0) {
        Die "py_compile failed - the source does not compile. Do not ship this.`n`n$pcOut"
    }
    Ok ("py_compile: " + ($targets -join ', '))

    # The standing static gates. They are cheap (~2 s) and every one of them exists because the
    # corresponding bug already shipped once. Running them here means a build cannot be produced
    # from a tree that fails them.
    $chk = Join-Path $root 'tools\check.py'
    if (Test-Path $chk) {
        $chkOut = (& py $chk 2>&1) | Out-String
        if ($LASTEXITCODE -ne 0) {
            Die "tools\check.py failed - do not ship this.`n`n$chkOut"
        }
        Ok "tools\check.py: all gates green"
    }

    # node --check on the UI, if node exists (optional).
    $node = Get-Command node -ErrorAction SilentlyContinue
    $appJs = Join-Path $root 'ui\app.js'
    if ($node -and (Test-Path $appJs)) {
        $ncOut = (& node --check $appJs 2>&1) | Out-String
        if ($LASTEXITCODE -ne 0) { Die "node --check failed on ui\app.js.`n`n$ncOut" }
        Ok "node --check: ui\app.js"
    } else {
        Warn "node not found - skipping ui\app.js syntax check."
    }
}

# Inno Setup - always required (even with -SkipChecks: without it there is no exe).
$iscc = Find-ISCC
if (-not $iscc) {
    Die @"
Inno Setup compiler (ISCC.exe) not found.
Looked on PATH, in the uninstall registry, and in:
  %LOCALAPPDATA%\Programs\Inno Setup 6\
  C:\Program Files (x86)\Inno Setup 6\
  C:\Program Files\Inno Setup 6\
Install with:  winget install JRSoftware.InnoSetup
"@
}
Ok "Inno Setup: $iscc"

# ------------------------------------------------------------ guardrails ----
Step "Guardrails"

# 1. Running instance: it locks dist\ DLLs and makes the installer half-apply.
# Rebuild the invoked flags from the bound params - $MyInvocation.Line is empty
# when the script is launched via `powershell -File`, so it cannot be trusted.
$flags = @()
if ($Install)    { $flags += '-Install' }
if ($Launch)     { $flags += '-Launch' }
if ($SkipChecks) { $flags += '-SkipChecks' }
$flagStr = ($flags -join ' ')

$running = @(Get-Process CometEnhancer -ErrorAction SilentlyContinue)
# Closing a running instance is the DEFAULT (2026-07-17). It used to refuse unless -Force, which
# made the headline loop trip its own guardrail: `-Install -Launch` leaves the app running, so the
# very next `-Install -Launch` always died at this check. It was also false comfort - build.ps1
# already does `Stop-Process -Name CometEnhancer -Force` a few lines into its own clean step, so
# refusing here bought nothing except a stop. -NoKill restores the old refuse-and-exit behaviour.
if ($running.Count -gt 0) {
    $pids = ($running | ForEach-Object { $_.Id }) -join ', '
    if ($NoKill) {
        Die @"
Comet Enhancer is already running (PID $pids), and -NoKill was passed.
  Close the app, then re-run:   .\update.ps1 $flagStr
  Or drop -NoKill and let this script close it for you.
"@
    }
    Warn "Comet Enhancer is running (PID $pids) - closing it to rebuild."
    Warn "  If a render was in progress, it has been cancelled. Use -NoKill to refuse instead."
    $running | Stop-Process -Force
    Start-Sleep -Seconds 2
    # Confirm it actually died; a surviving process locks dist\ and PyInstaller fails opaquely.
    $still = @(Get-Process -Name CometEnhancer -ErrorAction SilentlyContinue)
    if ($still.Count -gt 0) {
        Die "Could not close Comet Enhancer (PID $(($still | ForEach-Object { $_.Id }) -join ', ')). Close it manually and re-run."
    }
    Ok "Closed - dist\ is free."
} else {
    Ok "No running Comet Enhancer instance."
}

# 2. The AI pack must survive. %APPDATA%\CometEnhancer holds the 1.8 GB VapourSynth
#    stack + models. Refuse to build an installer that would remove it.
$aiDir = Join-Path $env:APPDATA 'CometEnhancer'
$issRaw = Get-Content $issPath -Raw
if ($issRaw -match '(?im)^\s*\[UninstallDelete\]') {
    Die "installer.iss contains an [UninstallDelete] section - review it before shipping; it must never target $aiDir (1.8 GB AI pack)."
}
if ($issRaw -match '(?i)\{userappdata\}|\{commonappdata\}') {
    Die "installer.iss references {userappdata}/{commonappdata} - that is where the 1.8 GB AI pack lives. Review before shipping."
}
Ok "installer.iss does not touch %APPDATA%\CometEnhancer (AI pack safe)."
if (Test-Path (Join-Path $aiDir 'bin\vs')) {
    $aiGb = [math]::Round((Get-ChildItem (Join-Path $aiDir 'bin\vs') -Recurse -File -ErrorAction SilentlyContinue |
        Measure-Object Length -Sum).Sum / 1GB, 2)
    Info "AI pack present: $aiDir\bin\vs ($aiGb GB) - untouched by this build."
} else {
    Warn "No AI pack at $aiDir\bin\vs - the installed app will offer to download it (~1.8 GB)."
}

# ------------------------------------------------- version sync (iss <- py) --
Step "Version sync"
$im = [regex]::Match($issRaw, '#define\s+AppVersion\s+"([^"]+)"')
if (-not $im.Success) { Die 'installer.iss has no #define AppVersion "x.y.z" line.' }
$issVer = $im.Groups[1].Value
if ($issVer -eq $version) {
    Ok "installer.iss already at $version."
} else {
    $updated = [regex]::Replace($issRaw, '(#define\s+AppVersion\s+")[^"]+(")', ('${1}' + $version + '${2}'))
    # UTF8-no-BOM, NOT ASCII. installer.iss is pure ASCII today so -Encoding ASCII was harmless,
    # but it silently replaces any non-ASCII byte with "?" - so the first em-dash or curly quote
    # anyone pastes into the .iss would be corrupted by the next version bump. This is the exact
    # round-trip mojibake trap already logged against this project for other files. A BOM is
    # avoided too: Inno Setup reads a BOM-less file cleanly and some tooling chokes on one.
    [System.IO.File]::WriteAllText($issPath, $updated, (New-Object System.Text.UTF8Encoding($false)))
    Warn "Version drift fixed: installer.iss $issVer -> $version (app.py wins)."
}

# ----------------------------------------------------------------- build ----
# PyInstaller onedir via the proven build.ps1 (logo refresh, clean dist\, verify).
# We compile the installer ourselves so ISCC resolution is the robust one above.
Step "Build (PyInstaller onedir)"
# build.ps1 normally emits dist\CometEnhancer, but falls back to %TEMP%\cometenh-dist when a
# stray directory handle holds dist\CometEnhancer open (PyInstaller's COLLECT rmtree's its own
# output dir, so a handle there is a hard WinError 32). Accept either. (2026-07-17)
$portableCandidates = @(
    (Join-Path $root 'dist\CometEnhancer\CometEnhancer.exe'),
    (Join-Path $env:TEMP 'cometenh-dist\CometEnhancer\CometEnhancer.exe')
)

# build.ps1 wipes dist\ - preserve the previous installer(s) so a bad build is
# always rollback-able to the last known-good exe.
$archive = Join-Path $root 'dist-archive'
$prev = @(Get-ChildItem (Join-Path $root 'dist\CometEnhancer-Setup-*.exe') -ErrorAction SilentlyContinue)
if ($prev.Count -gt 0) {
    New-Item -ItemType Directory -Force -Path $archive | Out-Null
    foreach ($f in $prev) {
        Move-Item $f.FullName (Join-Path $archive $f.Name) -Force
        Info "Archived previous installer -> dist-archive\$($f.Name)"
    }
}

try {
    & (Join-Path $root 'build.ps1')
} catch {
    Die "build.ps1 failed:`n$($_.Exception.Message)"
}
$portable = $portableCandidates | Where-Object { Test-Path $_ } |
    Sort-Object { (Get-Item $_).LastWriteTime } -Descending | Select-Object -First 1
if (-not $portable) {
    Die "build.ps1 produced no exe. Looked in:`n  $($portableCandidates -join "`n  ")"
}
if ($portable -like "$env:TEMP*") {
    Ok "Portable: $portable"
    Info "(built to %TEMP% - dist\CometEnhancer was held open by another process)"
} else {
    Ok "Portable: dist\CometEnhancer\CometEnhancer.exe"
}

Step "Compile installer (Inno Setup)"
$setupExe = Join-Path $root "dist\CometEnhancer-Setup-v$version.exe"
Remove-Item $setupExe -Force -ErrorAction SilentlyContinue
# Point the .iss at wherever the onedir actually landed (dist\, or %TEMP% on the fallback path).
# The .iss defaults to dist\CometEnhancer if this define is absent, so it still compiles by hand.
$onedirPath = Split-Path $portable -Parent
$isccLogFile = Join-Path $env:TEMP 'cometenh_iscc_update.log'
# Route through cmd: ISCC writes to stderr, and with $ErrorActionPreference='Stop' PowerShell 5.1
# turns native stderr into a TERMINATING error - the same trap that made build.ps1 report false
# failures. Trust the exit code, not the stream.
& cmd /c "`"$iscc`" `"/DDistDir=$onedirPath`" `"$issPath`" > `"$isccLogFile`" 2>&1"
if ($LASTEXITCODE -ne 0) {
    # Honest failure: show what ISCC actually said, not a generic message.
    $isccLog = (Get-Content $isccLogFile -Raw -ErrorAction SilentlyContinue)
    Die "ISCC.exe failed (exit $LASTEXITCODE):`n`n$isccLog"
}
if (-not (Test-Path $setupExe)) {
    # Read the log HERE too. $isccLog is only assigned in the non-zero-exit branch above, so this
    # message - for the genuinely confusing case where ISCC claims success and produces nothing -
    # used to interpolate an unset variable and throw away the one useful piece of evidence.
    $isccLogTail = (Get-Content $isccLogFile -Raw -ErrorAction SilentlyContinue)
    Die "ISCC reported success but $setupExe does not exist.`n`n$isccLogTail"
}
$setupMb = [math]::Round((Get-Item $setupExe).Length / 1MB, 1)
Ok "Installer: $setupExe ($setupMb MB)"

# ------------------------------------------------------- install / launch ----
if ($Install) {
    Step "Install (silent)"
    $p = Start-Process -FilePath $setupExe `
        -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' `
        -Wait -PassThru
    if ($p.ExitCode -ne 0) { Die "Installer exited with code $($p.ExitCode). Nothing launched." }
    $installed = Find-InstalledExe
    if (-not $installed) { Die "Installer reported success but no installed CometEnhancer.exe was found." }
    Ok "Installed: $installed"
}

if ($Launch) {
    Step "Launch"
    $installed = Find-InstalledExe
    if (-not $installed) {
        Warn "No installed build found - launching the portable dist\ exe instead."
        Warn "NOTE: the portable exe IS frozen, so the AI pack at %APPDATA% is reachable."
        $installed = $portable
    }
    Start-Process -FilePath $installed
    Ok "Launched: $installed"
}

# --------------------------------------------------------------- summary ----
$sw.Stop()
$elapsed = '{0:mm}m {0:ss}s' -f ([datetime]$sw.Elapsed.Ticks)

Write-Host ""
Write-Host "==================== DONE ====================" -ForegroundColor Green
Write-Host ("  Version   : v{0}  (app.py -> installer.iss, in sync)" -f $version)
Write-Host ("  Installer : {0}" -f $setupExe)
Write-Host ("  Size      : {0} MB" -f $setupMb)
Write-Host ("  Portable  : {0}" -f $portable)
Write-Host ("  Elapsed   : {0}" -f $elapsed)
Write-Host "=============================================" -ForegroundColor Green

Write-Host "`nNext:" -ForegroundColor Cyan
if ($Install -and $Launch) {
    Write-Host "  App is running from the installed build - the AI pack at"
    Write-Host "  %APPDATA%\CometEnhancer\bin\vs IS reachable (sys.frozen = True)."
    Write-Host "  -> Run the validation gate: real home movie + real film through the GUI."
    Write-Host "     Clean-up preview, AI live-action 2x preview, A/B compare, one short full render."
    Write-Host "     On any failure, grab the 'AI RENDER:' lines from enhancer.log."
} elseif ($Install) {
    Write-Host "  Installed but not launched.  Start it:  .\update.ps1 -Launch"
} else {
    Write-Host "  Built only. To install + run (AI path reachable):"
    Write-Host "     .\update.ps1 -Install -Launch" -ForegroundColor White
    Write-Host "  Remember: 'py app.py' cannot reach the AI pack - it is not frozen."
}
Write-Host ""
