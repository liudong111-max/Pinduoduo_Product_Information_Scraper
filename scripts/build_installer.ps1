$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$InnoCompiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
$IssPath = Join-Path $ProjectRoot "packaging\inno\pdd_competitor_collector.iss"
$AppDirName = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String("5ou85aSa5aSa56ue5ZOB6LWE5paZ6YeH6ZuG5Yqp5omL"))
$ExePath = Join-Path (Join-Path (Join-Path $ProjectRoot "dist") $AppDirName) "$AppDirName.exe"

if (-not (Test-Path -LiteralPath $ExePath)) {
    & (Join-Path $ProjectRoot "scripts\build_windows.ps1")
}

if (-not (Test-Path -LiteralPath $InnoCompiler)) {
    throw "Inno Setup compiler was not found. Please install Inno Setup 6: https://jrsoftware.org/isdl.php"
}

& $InnoCompiler $IssPath
Write-Host "Installer generated: release"
