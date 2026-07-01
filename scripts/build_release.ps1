param(
    [string]$Version = "",
    [string]$BaseUrl = "",
    [string]$PreviousManifest = ""
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$AppDirName = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String("5ou85aSa5aSa56ue5ZOB6LWE5paZ6YeH6ZuG5Yqp5omL"))
$ReleaseDir = Join-Path (Join-Path $ProjectRoot "dist") $AppDirName
$ReleaseOutputDir = Join-Path $ProjectRoot "release"
$ManifestPath = Join-Path $ReleaseDir "update_manifest.json"

if (-not (Test-Path -LiteralPath $VenvPython)) {
    & (Join-Path $ProjectRoot "scripts\setup_dev.ps1")
}

if ([string]::IsNullOrWhiteSpace($Version)) {
    $Version = (& $VenvPython -c "import sys; from pathlib import Path; sys.path.insert(0, str(Path('src').resolve())); from pdd_competitor_collector.version import APP_VERSION; print(APP_VERSION)")
}

& (Join-Path $ProjectRoot "scripts\build_windows.ps1")

& $VenvPython (Join-Path $ProjectRoot "tools\generate_update_manifest.py") `
    $ReleaseDir `
    --version $Version `
    --base-url $BaseUrl `
    --output $ManifestPath

if (-not (Test-Path -LiteralPath $ReleaseOutputDir)) {
    New-Item -ItemType Directory -Path $ReleaseOutputDir | Out-Null
}

Copy-Item -LiteralPath $ManifestPath -Destination (Join-Path $ReleaseOutputDir "update_manifest_$Version.json") -Force

if (-not [string]::IsNullOrWhiteSpace($PreviousManifest)) {
    & $VenvPython (Join-Path $ProjectRoot "tools\make_update_package.py") `
        --old-manifest $PreviousManifest `
        --new-manifest $ManifestPath `
        --release-dir $ReleaseDir `
        --output-dir $ReleaseOutputDir
}

Write-Host "Release artifacts generated: $ReleaseOutputDir"
