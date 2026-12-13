# Builds a single-file Windows executable with PyInstaller.
# Usage:  powershell -File scripts/build_exe.ps1 [-OutDir dist]
param([string]$OutDir = "dist")

$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

python -m pip install --quiet pyinstaller
python -m PyInstaller --onefile --console --noupx --clean `
    --name lanchat `
    --paths . `
    --distpath $OutDir `
    --workpath build `
    --specpath build `
    lanchat/__main__.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

Write-Host "Built: $OutDir\lanchat.exe"
