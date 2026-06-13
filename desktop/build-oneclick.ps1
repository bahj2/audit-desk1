# ============================================================
#  VoxiDub.AI — One-Click .EXE Builder
#  ----------------------------------------------------------
#  Run this on YOUR dev Windows PC once. It downloads portable
#  Python + MongoDB + FFmpeg, bundles them with the Electron
#  app, and produces ONE .exe that end-users double-click to
#  install. End-users need NOTHING pre-installed.
#
#  Output: desktop\dist\VoxiDub.AI-Setup-1.0.0.exe   (~1.5 GB)
#  Run as: powershell -ExecutionPolicy Bypass -File build-oneclick.ps1
# ============================================================

$ErrorActionPreference = "Stop"
$ROOT     = Split-Path -Parent $MyInvocation.MyCommand.Path   # ...\desktop
$REPO     = Split-Path -Parent $ROOT                          # ...\VoxiDub
$RUNTIMES = Join-Path $ROOT "runtimes_cache"
New-Item -ItemType Directory -Force -Path $RUNTIMES | Out-Null

function DownloadIfMissing($url, $outPath) {
  if (Test-Path $outPath) { Write-Host "  ✓ Cached: $(Split-Path $outPath -Leaf)" -ForegroundColor DarkGray; return }
  Write-Host "  ↓ $url" -ForegroundColor Cyan
  Invoke-WebRequest -Uri $url -OutFile $outPath -UseBasicParsing
}

# ── 1. Portable Python 3.11 (embeddable + pip) ─────────────
Write-Host "`n[1/6] Fetching portable Python 3.11..." -ForegroundColor Yellow
$pyZip = Join-Path $RUNTIMES "python-3.11.9-embed-amd64.zip"
DownloadIfMissing "https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip" $pyZip
$pyDir = Join-Path $ROOT "python"
if (Test-Path $pyDir) { Remove-Item -Recurse -Force $pyDir }
Expand-Archive -Path $pyZip -DestinationPath $pyDir -Force

# Enable site-packages so pip works in embeddable Python
$pthFile = Get-ChildItem -Path $pyDir -Filter "python*._pth" | Select-Object -First 1
(Get-Content $pthFile.FullName) -replace '#import site','import site' | Set-Content $pthFile.FullName

# Install pip
$pipBootstrap = Join-Path $RUNTIMES "get-pip.py"
DownloadIfMissing "https://bootstrap.pypa.io/get-pip.py" $pipBootstrap
& "$pyDir\python.exe" $pipBootstrap --no-warn-script-location

# Install backend deps INTO the bundled Python
Write-Host "  installing backend requirements (this is the slow part — 5-10 min)..." -ForegroundColor Yellow
& "$pyDir\python.exe" -m pip install --no-warn-script-location -r "$REPO\backend\requirements.txt"

# ── 2. Portable MongoDB ─────────────────────────────────────
Write-Host "`n[2/6] Fetching portable MongoDB 7.0..." -ForegroundColor Yellow
$mongoZip = Join-Path $RUNTIMES "mongodb-7.0.zip"
DownloadIfMissing "https://fastdl.mongodb.org/windows/mongodb-windows-x86_64-7.0.14.zip" $mongoZip
$mongoDir = Join-Path $ROOT "mongodb"
if (Test-Path $mongoDir) { Remove-Item -Recurse -Force $mongoDir }
Expand-Archive -Path $mongoZip -DestinationPath $RUNTIMES -Force
# Folder name varies — find the one with mongod.exe
$mongoExtracted = (Get-ChildItem -Path $RUNTIMES -Directory -Filter "mongodb-*").FullName | Select-Object -First 1
Move-Item -Path $mongoExtracted -Destination $mongoDir -Force

# ── 3. Portable FFmpeg ──────────────────────────────────────
Write-Host "`n[3/6] Fetching portable FFmpeg..." -ForegroundColor Yellow
$ffZip = Join-Path $RUNTIMES "ffmpeg-essentials.zip"
DownloadIfMissing "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip" $ffZip
$ffDir = Join-Path $ROOT "ffmpeg"
if (Test-Path $ffDir) { Remove-Item -Recurse -Force $ffDir }
Expand-Archive -Path $ffZip -DestinationPath $RUNTIMES -Force
$ffExtracted = (Get-ChildItem -Path $RUNTIMES -Directory -Filter "ffmpeg-*").FullName | Select-Object -First 1
# We only need the bin/ folder
Move-Item -Path (Join-Path $ffExtracted "bin") -Destination $ffDir -Force
Remove-Item -Recurse -Force $ffExtracted

# ── 4. Build the React frontend ─────────────────────────────
Write-Host "`n[4/6] Building React frontend..." -ForegroundColor Yellow
Push-Location "$REPO\frontend"
$env:REACT_APP_BACKEND_URL = "http://localhost:8001"
yarn install --frozen-lockfile
yarn build
Pop-Location

# Copy build into desktop\build
$buildOut = Join-Path $ROOT "build"
if (Test-Path $buildOut) { Remove-Item -Recurse -Force $buildOut }
Copy-Item -Recurse -Force "$REPO\frontend\build" $buildOut

# ── 5. Copy backend (excluding venv/__pycache__) ────────────
Write-Host "`n[5/6] Copying backend source..." -ForegroundColor Yellow
$backendOut = Join-Path $ROOT "backend"
if (Test-Path $backendOut) { Remove-Item -Recurse -Force $backendOut }
Copy-Item -Recurse -Force "$REPO\backend" $backendOut
# Strip venv/cache to keep .exe small
Get-ChildItem $backendOut -Recurse -Include "__pycache__","venv",".pytest_cache" -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
# Don't ship dev .env — user will configure on first run
if (Test-Path "$backendOut\.env") { Remove-Item "$backendOut\.env" }

# ── 6. Bundle with Electron Builder ─────────────────────────
Write-Host "`n[6/6] Packaging into single .exe installer..." -ForegroundColor Yellow
Push-Location $ROOT
yarn install --frozen-lockfile
yarn dist-win
Pop-Location

$out = Get-ChildItem -Path "$ROOT\dist" -Filter "*.exe" | Select-Object -First 1
if ($out) {
  $sizeMB = [math]::Round($out.Length / 1MB, 1)
  Write-Host "`n============================================================" -ForegroundColor Green
  Write-Host " ✅ BUILD COMPLETE" -ForegroundColor Green
  Write-Host " File   : $($out.FullName)" -ForegroundColor Green
  Write-Host " Size   : $sizeMB MB" -ForegroundColor Green
  Write-Host " Ship it: send this ONE file to users. They double-click → install." -ForegroundColor Green
  Write-Host "============================================================" -ForegroundColor Green
} else {
  Write-Host "❌ No .exe produced. Check the electron-builder output above." -ForegroundColor Red
  exit 1
}
