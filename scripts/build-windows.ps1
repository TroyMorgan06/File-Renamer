# Builds dist\FileRenamer.exe — standalone, no Python needed on the target PC.
# Requires: Python 3.10+ with tkinter (default on python.org Windows installer).

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path))

Write-Host "Installing PyInstaller (build tool only)..." -ForegroundColor Cyan
python -m pip install --upgrade pip pyinstaller | Out-Null

Write-Host "Building FileRenamer.exe..." -ForegroundColor Cyan
python -m PyInstaller --noconfirm --clean file-renamer.spec

$exe = Join-Path "dist" "FileRenamer.exe"
if (-not (Test-Path $exe)) {
    throw "Build failed: $exe not found"
}

Write-Host ""
Write-Host "Done. Share this file with users:" -ForegroundColor Green
Write-Host (Resolve-Path $exe)
