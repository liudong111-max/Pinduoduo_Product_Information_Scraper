$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$ReleaseDir = Join-Path $ProjectRoot "release"

Write-Host ""
Write-Host "=== Release Wizard ==="
Write-Host ""
Write-Host "Example:"
Write-Host "  First release: 0.2.0"
Write-Host "  Next update:   0.2.1"
Write-Host ""

$Version = Read-Host "Input new version"
if ([string]::IsNullOrWhiteSpace($Version)) {
    throw "Version is required."
}

$PreviousManifest = ""
if (Test-Path -LiteralPath $ReleaseDir) {
    $manifests = Get-ChildItem -LiteralPath $ReleaseDir -Filter "update_manifest_*.json" -File | Sort-Object LastWriteTime -Descending
    if ($manifests.Count -gt 0) {
        Write-Host ""
        Write-Host "Old manifests found:"
        for ($i = 0; $i -lt $manifests.Count; $i++) {
            Write-Host "  [$($i + 1)] $($manifests[$i].Name)"
        }
        Write-Host ""
        $Choice = Read-Host "Input old manifest number to create delta package, or press Enter for full release"
        if (-not [string]::IsNullOrWhiteSpace($Choice)) {
            $index = [int]$Choice - 1
            if ($index -lt 0 -or $index -ge $manifests.Count) {
                throw "Invalid manifest number."
            }
            $PreviousManifest = $manifests[$index].FullName
        }
    }
}

Write-Host ""
Write-Host "Building release files..."

if ([string]::IsNullOrWhiteSpace($PreviousManifest)) {
    & (Join-Path $ProjectRoot "scripts\build_release.ps1") -Version $Version
} else {
    & (Join-Path $ProjectRoot "scripts\build_release.ps1") -Version $Version -PreviousManifest $PreviousManifest
}

Write-Host ""
Write-Host "Done. Files are under release folder."
