# Comet Enhancer - rebuild the portable exe AND the Inno installer.
#
# RETIRED AS A SEPARATE IMPLEMENTATION (2026-07-16). This is now a thin, path-independent
# shim that forwards to update.ps1 - the single build entry point.
#
# WHY: this script used to hardcode
#     $proj = "<repo>"
# which was the ONLY hardcoded project path in the repo. Move or copy the folder, or run it
# on a second machine, and it silently built the wrong tree (or died). It also duplicated
# update.ps1's job while lacking its preflight, version-sync and AI-pack guardrails.
#
# Everything below resolves from $PSScriptRoot, so the project folder can live anywhere.
#
#   .\rebuild-installer.ps1                    Build only
#   .\rebuild-installer.ps1 -Install -Launch   Build, install, launch  <- the fast loop
#
# All arguments are passed straight through to update.ps1.

$ErrorActionPreference = 'Stop'

# $PSScriptRoot is the folder THIS file sits in - never the caller's cwd. The fallback covers
# dot-sourcing and ISE, where $PSScriptRoot can be empty.
$root = $PSScriptRoot
if (-not $root) { $root = Split-Path -Parent $MyInvocation.MyCommand.Path }
if (-not $root) { $root = (Get-Location).Path }

$update = Join-Path $root 'update.ps1'
if (-not (Test-Path $update)) {
    throw "update.ps1 not found next to this script ($root). Expected: $update"
}

Write-Host "rebuild-installer.ps1 -> update.ps1 (single build entry point)" -ForegroundColor DarkGray
& $update @args
exit $LASTEXITCODE
