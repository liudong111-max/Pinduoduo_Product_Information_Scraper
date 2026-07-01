$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$SpecPath = Join-Path $ProjectRoot "packaging\pyinstaller\pdd_competitor_collector.spec"

if (-not (Test-Path -LiteralPath $VenvPython)) {
    & (Join-Path $ProjectRoot "scripts\setup_dev.ps1")
}

& $VenvPython -m pip install pyinstaller
& $VenvPython -m PyInstaller --clean --noconfirm $SpecPath

Write-Host "Portable build generated under dist."
Write-Host "To create an installer, install Inno Setup and run: scripts\build_installer.ps1"
