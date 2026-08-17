# Comet Enhancer - build script
#   .\build.ps1              -> dist\CometEnhancer\CometEnhancer.exe (portable folder)
#   .\build.ps1 -Installer   -> additionally compiles CometEnhancer-Setup.exe via Inno Setup
# Dev run stays:  py app.py

param([switch]$Installer)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root

Write-Host "== Comet Enhancer build ==" -ForegroundColor Cyan

# 1. PyInstaller (idempotent; pip writes warnings to stderr, so don't probe first)
Write-Host "Ensuring PyInstaller..." -ForegroundColor Yellow
& cmd /c "py -m pip install pyinstaller --quiet --disable-pip-version-check 2>&1" | Out-Null
# Check it. This used to discard the exit code, so an offline machine or a broken pip surfaced
# ~85 lines later as a confusing PyInstaller failure instead of "pip could not install it".
if ($LASTEXITCODE -ne 0) {
    throw "pip could not install/verify PyInstaller (exit $LASTEXITCODE). Are you offline? Try: py -m pip install -r requirements.txt"
}

# 2. Fresh logo/ico (cheap; keeps assets in sync with make_logo.py)
# NB: a bare native call does NOT trip $ErrorActionPreference='Stop' on a non-zero exit - that
# conversion only happens for redirected stderr. So check it explicitly, or a crash here (a
# missing Pillow, say) is silently stepped over and the build ships stale icons.
py "$root\assets\make_logo.py"
if ($LASTEXITCODE -ne 0) {
    throw "assets\make_logo.py failed (exit $LASTEXITCODE). Is Pillow installed? py -m pip install -r requirements.txt"
}

# 2b. Drop compiled bytecode before it is bundled. --add-data copies core\ wholesale, including
# __pycache__ - which on this machine meant shipping BOTH cpython-310 and cpython-312 .pyc files
# for every module, from whichever interpreters had happened to import them. Harmless (Python
# validates mtime/size before using a cached .pyc) but pure bloat, and a stale-bytecode question
# nobody should have to think about inside a shipped artefact.
Get-ChildItem -Path "$root\core", "$root\tools", "$root\assets" -Filter '__pycache__' -Recurse -Directory -ErrorAction SilentlyContinue |
    ForEach-Object { Remove-Item -Recurse -Force $_.FullName -ErrorAction SilentlyContinue }

# 2c. Win32 VERSIONINFO. Without this the compiled exe has a blank Details tab in Explorer -
# no FileVersion, no ProductName, no publisher - which looks like malware to a cautious user
# and gives support nothing to ask for. Generated from APP_VERSION so it cannot drift.
$appVer = ([regex]::Match((Get-Content "$root\app.py" -Raw), 'APP_VERSION\s*=\s*"([^"]+)"')).Groups[1].Value
if (-not $appVer) { throw "Could not read APP_VERSION from app.py." }
$vparts = @($appVer.Split('.') + @('0', '0', '0', '0'))[0..3] -join ', '
$verFile = Join-Path $env:TEMP 'cometenh_version.txt'
@"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=($vparts), prodvers=($vparts),
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'Nic Keating'),
      StringStruct('FileDescription', 'Comet Enhancer - video and image enhancement'),
      StringStruct('FileVersion', '$appVer'),
      StringStruct('InternalName', 'CometEnhancer'),
      StringStruct('LegalCopyright', 'Nic Keating'),
      StringStruct('OriginalFilename', 'CometEnhancer.exe'),
      StringStruct('ProductName', 'Comet Enhancer'),
      StringStruct('ProductVersion', '$appVer')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@ | Set-Content -Path $verFile -Encoding UTF8
Write-Host "version resource: $appVer" -ForegroundColor DarkGray

# 3. Stop any running instance (it locks dist\ DLLs) and clean previous build
Stop-Process -Name CometEnhancer -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
# Verify it actually died. update.ps1 re-checks; this path did not, so on the documented
# standalone entry point a surviving process would take down the build later with a file-lock
# error that names the wrong cause.
$stillUp = Get-Process CometEnhancer -ErrorAction SilentlyContinue
if ($stillUp) {
    throw "Comet Enhancer is still running (pid $($stillUp.Id -join ', ')) after a kill attempt. Close it and retry."
}
Remove-Item -Recurse -Force "$root\build", "$root\dist" -ErrorAction SilentlyContinue

# The old code threw "dist\ still locked - close Comet Enhancer and retry" if dist\ survived.
# That was wrong twice over (2026-07-17):
#   1. It blamed the app. An EMPTY, app-free dist\CometEnhancer can still refuse to delete when
#      any process holds a DIRECTORY handle on it - an Explorer window sitting in the folder, or
#      a terminal whose cwd is inside it. Restart Manager reports NOBODY for these, because it
#      tracks file handles, not cwd. Killing Comet Enhancer therefore fixed nothing and the
#      script told you to do it anyway, in a loop.
#   2. Deleting dist\ was never actually required. PyInstaller --noconfirm overwrites the output
#      directory itself. The pre-delete is a nice-to-have; the THROW made it load-bearing.
# So: clear what we can, warn if the shell is stale, and let PyInstaller be the judge. If it
# genuinely cannot write, step 4 fails with PyInstaller's real error instead of a guess.
if (Test-Path "$root\dist") {
    Get-ChildItem "$root\dist" -Recurse -Force -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending |
        ForEach-Object { Remove-Item $_.FullName -Force -Recurse -ErrorAction SilentlyContinue }
}

# Pick the distpath. Normally dist\ next to the source. But PyInstaller's COLLECT step calls
# shutil.rmtree() on its own output dir, so if ANYTHING holds a directory handle on
# dist\CometEnhancer the build dies with WinError 32 - and Restart Manager won't even tell you
# who, because a cwd/directory handle isn't a file handle. Explorer sitting in the folder does
# it; so does a terminal. Rather than demand the user hunt the holder, build to %TEMP% and let
# Inno read from there via /DDistDir. dist\ itself stays writable for the setup exe.
$distRoot  = Join-Path $root 'dist'
$fallback  = Join-Path $env:TEMP 'cometenh-dist'
if (Test-Path "$root\dist\CometEnhancer") {
    $distRoot = $fallback
    Remove-Item $distRoot -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "Note: dist\CometEnhancer is held open by another process (a directory handle -" -ForegroundColor DarkYellow
    Write-Host "      usually an Explorer window or a terminal sitting in that folder)." -ForegroundColor DarkYellow
    Write-Host "      Building to $distRoot instead. The installer is unaffected." -ForegroundColor DarkYellow
} else {
    # The lock is usually transient (an Explorer window gets closed). Once we're back to building
    # in dist\, bin the fallback tree - a stale onedir sitting in %TEMP% is a loaded gun: update.ps1
    # accepts either location, and if it ever picked the old one you'd ship yesterday's UI while
    # every timestamp looked fine. Delete it rather than rely on picking the newest. (2026-07-17)
    if (Test-Path $fallback) {
        Remove-Item $fallback -Recurse -Force -ErrorAction SilentlyContinue
        Write-Host "Cleared stale fallback onedir: $fallback" -ForegroundColor DarkGray
    }
}
New-Item -ItemType Directory -Force -Path $distRoot | Out-Null
$onedir = Join-Path $distRoot 'CometEnhancer'

# 4. Build (onedir, windowed, icon embedded)
# NOTE: every path below is derived from $root ($PSScriptRoot), so this build follows the
# folder wherever it moves. PyInstaller drops a generated CometEnhancer.spec next to this
# script as a side effect - it is NOT an input. A stale copy of it survived the move out of
# "Projects\Comet Enhancer" carrying dead absolute paths, and read as authoritative for
# months. It is now deleted and gitignored. If you ever want a real spec-driven build, wire
# it up deliberately here; do not let the regenerated one become load-bearing by accident.
# PyInstaller logs its INFO banner to STDERR. With $ErrorActionPreference="Stop", PowerShell 5.1
# turns native stderr into a TERMINATING NativeCommandError the moment stderr is redirected -
# so `.\build.ps1 2>&1 | ...`, a log file, CI, or any agent capturing output made this throw
# "build.ps1 failed" while PyInstaller had actually exited 0. It only ever "worked" when stderr
# went straight to a console. Same trap the pip call above already dodges with `cmd /c` - route
# PyInstaller through cmd too and trust the exit code, not the stream. (2026-07-16)
$pyiArgs = @(
    '--noconfirm', '--windowed', '--name', 'CometEnhancer',
    '--distpath', "`"$distRoot`"",
    # Intermediates go to %TEMP%, never the repo. dist\ has stale-directory-handle protection
    # (see above) but build\ never did, so the identical WinError 32 - an Explorer window or a
    # terminal sitting in the folder - could still fail the build, just opaquely. Nothing in
    # build\ needs to persist, so the simplest fix is to stop writing it here at all. This also
    # keeps the repo clean and OneDrive from syncing thousands of throwaway files.
    '--workpath', "`"$(Join-Path $env:TEMP 'cometenh_build')`"",
    '--icon', "`"$root\assets\app.ico`"",
    '--add-data', "`"$root\ui;ui`"",
    '--add-data', "`"$root\assets;assets`"",
    '--add-data', "`"$root\core;core`"",
    '--paths', "`"$root\core`"",
    '--hidden-import', 'enhance_core',
    # imagemeta is imported from enhance_core inside a try/except (relative first, then flat),
    # which PyInstaller's static analysis does not reliably follow. Name it explicitly or the
    # frozen build loses EXIF and alpha preservation with no error at build time.
    '--hidden-import', 'imagemeta',
    # ai_deps resolves today only because --add-data puts core\ on disk and --paths puts it on
    # sys.path. That is the same "should just work" assumption imagemeta disproved, and the
    # asymmetry was undocumented. Naming it costs nothing.
    '--hidden-import', 'ai_deps',
    '--hidden-import', 'webview.platforms.edgechromium',
    '--hidden-import', 'webview.platforms.winforms',
    '--version-file', "`"$verFile`"",
    "`"$root\app.py`""
) -join ' '
$pyiLog = Join-Path $env:TEMP "cometenh_pyinstaller.log"
& cmd /c "py -m PyInstaller $pyiArgs > `"$pyiLog`" 2>&1"
$pyiExit = $LASTEXITCODE
if ($pyiExit -ne 0) {
    Write-Host "--- PyInstaller output (tail) ---" -ForegroundColor Red
    Get-Content $pyiLog -Tail 30 -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "  $_" }
    throw "PyInstaller failed (exit $pyiExit) - full log: $pyiLog"
}
if (-not (Test-Path (Join-Path $onedir 'CometEnhancer.exe'))) {
    throw "Build failed - no exe produced at $onedir."
}
Write-Host "OK: $onedir\CometEnhancer.exe" -ForegroundColor Green

# 5. Optional installer (Inno Setup)
if ($Installer) {
    # Ask the REGISTRY first. The old env-var list was load-bearing on luck: the ${} syntax is
    # correct (the v0.3.0 fix), but on this machine ${env:ProgramFiles(x86)} is EMPTY, so
    # candidate 1 resolved to the bare relative "\Inno Setup 6\ISCC.exe" and only the
    # LOCALAPPDATA fallback saved it. Inno records its real InstallLocation - use it. (2026-07-16)
    $cand = [System.Collections.Generic.List[string]]::new()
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
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles}\Inno Setup 6\ISCC.exe"
    )) { if ($p -and $p -notmatch '^\\Inno') { $cand.Add($p) } }

    $iscc = $cand | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
    if (-not $iscc) {
        # throw, not exit: every other failure in this file throws, and update.ps1 catches it.
        # `exit` from an interactive PowerShell session closes the whole console window.
        throw "Inno Setup not found. Install with:  winget install JRSoftware.InnoSetup   then re-run:  .\build.ps1 -Installer"
    }
    # ISCC writes progress to stdout but errors to stderr - same NativeCommandError trap as
    # PyInstaller above. Route through cmd and trust the exit code.
    # /DDistDir tells the .iss where the onedir actually landed (dist\, or %TEMP% if dist\ was
    # held open). The .iss defaults to dist\CometEnhancer when the define is absent.
    $issLog = Join-Path $env:TEMP "cometenh_iscc.log"
    & cmd /c "`"$iscc`" `"/DDistDir=$onedir`" `"$root\installer.iss`" > `"$issLog`" 2>&1"
    if ($LASTEXITCODE -ne 0) {
        Get-Content $issLog -Tail 20 -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "  $_" }
        throw "Inno Setup failed (exit $LASTEXITCODE) - full log: $issLog"
    }
    Write-Host "OK: installer in dist\" -ForegroundColor Green
}
