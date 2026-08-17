# setup-comfyui-experiment.ps1
# One-time setup for the diffusion-upscaling EXPERIMENT (SeedVR2 + FlashVSR), run OUTSIDE Comet
# Enhancer to A/B diffusion vs the app's SPAN 2x on your own footage. Tuned for a 12 GB NVIDIA GPU.
#
# Run in a NORMAL (non-admin) PowerShell:
#   powershell -NoProfile -ExecutionPolicy Bypass -File ".\setup-comfyui-experiment.ps1"
# Optional: -Root "D:\AI"  (install location)   -SkipComfyDownload  (if you already have ComfyUI portable)
#
# It installs git + 7-Zip (via winget) if missing, fetches ComfyUI portable, clones the two model
# nodes + Manager, installs their Python deps, and prints the (manual, large) model-download steps.
# It deliberately does NOT auto-pull the multi-GB model weights - those are gated/huge; you grab them.

param(
  [string]$Root = "$HOME\ComfyUI-experiment",
  [switch]$SkipComfyDownload
)
$ErrorActionPreference = "Stop"
Set-ExecutionPolicy -Scope Process -Force Bypass

function Ensure-Tool($cmd, $wingetId) {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
    Write-Host "Installing $cmd via winget ($wingetId)..." -ForegroundColor Yellow
    winget install --id $wingetId -e --accept-source-agreements --accept-package-agreements
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
      throw "$cmd still not found after winget. Install it manually and re-run."
    }
  }
}

Write-Host "== ComfyUI SeedVR2 + FlashVSR experiment setup (12 GB tuned) ==" -ForegroundColor Cyan

# 0. Environment sanity ------------------------------------------------------
try { nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | ForEach-Object { Write-Host "GPU: $_" -ForegroundColor Green } }
catch { Write-Warning "nvidia-smi not found - make sure this is an NVIDIA machine with current drivers before running the models." }
Ensure-Tool git  Git.Git
New-Item -ItemType Directory -Force -Path $Root | Out-Null

# 1. ComfyUI portable -------------------------------------------------------
$portable = Join-Path $Root "ComfyUI_windows_portable"
if (-not (Test-Path $portable) -and -not $SkipComfyDownload) {
  Ensure-Tool 7z 7zip.7zip
  $arc = Join-Path $Root "ComfyUI_portable.7z"
  $url = "https://github.com/comfyanonymous/ComfyUI/releases/latest/download/ComfyUI_windows_portable_nvidia.7z"
  Write-Host "Downloading ComfyUI portable (~1.5 GB) ..." -ForegroundColor Yellow
  curl.exe -L --fail -o "$arc" "$url"
  Write-Host "Extracting ..." -ForegroundColor Yellow
  & 7z x "-o$Root" "$arc" -y | Out-Null
  Remove-Item $arc -ErrorAction SilentlyContinue
}
if (-not (Test-Path $portable)) {
  throw "ComfyUI portable not found at $portable.`n  Download 'ComfyUI_windows_portable_nvidia.7z' from github.com/comfyanonymous/ComfyUI (Releases), extract into $Root, then re-run with -SkipComfyDownload."
}

$py = Join-Path $portable "python_embeded\python.exe"
$nodes = Join-Path $portable "ComfyUI\custom_nodes"
if (-not (Test-Path $py)) { throw "Embedded Python not found at $py - is this a valid ComfyUI portable?" }
New-Item -ItemType Directory -Force -Path $nodes | Out-Null

# 2. Custom nodes (idempotent) ----------------------------------------------
function Clone-Node($name, $repo) {
  $dest = Join-Path $nodes $name
  if (Test-Path $dest) { Write-Host "$name already present - skipping" -ForegroundColor DarkGray }
  else { Write-Host "Cloning $name ..." -ForegroundColor Yellow; git clone --depth 1 $repo $dest }
}
Clone-Node "ComfyUI-Manager"                "https://github.com/ltdrdata/ComfyUI-Manager.git"
Clone-Node "ComfyUI-SeedVR2_VideoUpscaler"  "https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler.git"
Clone-Node "ComfyUI-FlashVSR_Ultra_Fast"    "https://github.com/lihaoyun6/ComfyUI-FlashVSR_Ultra_Fast.git"

# 3. Python deps into the embedded interpreter ------------------------------
foreach ($n in @("ComfyUI-SeedVR2_VideoUpscaler","ComfyUI-FlashVSR_Ultra_Fast","ComfyUI-Manager")) {
  $req = Join-Path $nodes "$n\requirements.txt"
  if (Test-Path $req) {
    Write-Host "pip install -r $n\requirements.txt ..." -ForegroundColor Yellow
    & $py -m pip install -r $req
  }
}

# 4. Next steps -------------------------------------------------------------
Write-Host "`n== Setup done. Next (manual) steps ==" -ForegroundColor Cyan
Write-Host "1) MODELS (large, grab manually):" -ForegroundColor White
Write-Host "   * FlashVSR : download the whole 'FlashVSR' folder from https://huggingface.co/JunhaoZhuang/FlashVSR"
Write-Host "                into  $portable\ComfyUI\models\FlashVSR"
Write-Host "                (LQ_proj_in.ckpt, TCDecoder.ckpt, diffusion_pytorch_model_streaming_dmd.safetensors, Wan2.1_VAE.pth)"
Write-Host "   * SeedVR2  : auto-downloads on first run, or from https://huggingface.co/numz/SeedVR2_comfyUI"
Write-Host "                (for 12 GB pick a 7B FP8 or the 3B model)"
Write-Host "2) LAUNCH :  $portable\run_nvidia_gpu.bat   ->   http://127.0.0.1:8188" -ForegroundColor White
Write-Host "3) TRY FlashVSR FIRST (lighter on VRAM):  mode=tiny, scale=2, tiled_vae=ON, tiled_dit=ON, unload_dit=ON, color_fix=ON" -ForegroundColor White
Write-Host "4) THEN SeedVR2:  enable BlockSwap + VAE tiling; 7B-FP8 or 3B; feed ~480p and upscale 2x; clip <= 8 s" -ForegroundColor White
Write-Host "5) A/B:  compare against Comet Enhancer's SPAN 2x at the SAME output height; watch faces/text for hallucination" -ForegroundColor White
Write-Host "`nTip: prepare a clip with  ffmpeg -ss 00:00:10 -t 8 -i input.mkv -c copy clip.mkv" -ForegroundColor DarkGray
