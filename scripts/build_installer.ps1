$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$InnoCompiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
$IssPath = Join-Path $ProjectRoot "packaging\inno\pdd_competitor_collector.iss"
$AppDirName = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String("5ou85aSa5aSa56ue5ZOB6LWE5paZ6YeH6ZuG5Yqp5omL"))
$DistDir = Join-Path (Join-Path $ProjectRoot "dist") $AppDirName
$DistExe = Join-Path $DistDir "$AppDirName.exe"
$PayloadDir = Join-Path $ProjectRoot "release\installer_payload"
$PayloadExe = Join-Path $PayloadDir "PddCollector.exe"

if (-not (Test-Path -LiteralPath $DistExe)) {
    & (Join-Path $ProjectRoot "scripts\build_windows.ps1")
}

if (-not (Test-Path -LiteralPath $InnoCompiler)) {
    throw "Inno Setup compiler was not found. Please install Inno Setup 6: https://jrsoftware.org/isdl.php"
}

if (Test-Path -LiteralPath $PayloadDir) {
    Remove-Item -LiteralPath $PayloadDir -Recurse -Force
}

New-Item -ItemType Directory -Path $PayloadDir | Out-Null
Copy-Item -LiteralPath (Join-Path $DistDir "_internal") -Destination (Join-Path $PayloadDir "_internal") -Recurse -Force
Copy-Item -LiteralPath $DistExe -Destination $PayloadExe -Force

& $InnoCompiler $IssPath
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compile failed."
}

Write-Host "Installer generated: release\PddCollector_Setup_0.2.0.exe"
