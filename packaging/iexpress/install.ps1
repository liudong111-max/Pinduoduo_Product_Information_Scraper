$ErrorActionPreference = "Stop"

$AppName = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String("5ou85aSa5aSa56ue5ZOB6LWE5paZ6YeH6ZuG5Yqp5omL"))
$InstallRoot = Join-Path $env:LOCALAPPDATA "PddCompetitorCollector"
$InstallDir = Join-Path $InstallRoot "App"
$Payload = Join-Path $PSScriptRoot "payload.zip"

if (-not (Test-Path -LiteralPath $Payload)) {
    throw "payload.zip was not found."
}

if (Test-Path -LiteralPath $InstallDir) {
    Remove-Item -LiteralPath $InstallDir -Recurse -Force
}

New-Item -ItemType Directory -Path $InstallDir | Out-Null
Expand-Archive -LiteralPath $Payload -DestinationPath $InstallDir -Force

$ExePath = Join-Path $InstallDir "$AppName.exe"
if (-not (Test-Path -LiteralPath $ExePath)) {
    throw "Application exe was not found after install: $ExePath"
}

$Desktop = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $Desktop "$AppName.lnk"
$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $ExePath
$Shortcut.WorkingDirectory = $InstallDir
$Shortcut.IconLocation = "$ExePath,0"
$Shortcut.Description = $AppName
$Shortcut.Save()

Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.MessageBox]::Show("Install finished. Desktop shortcut has been created.", $AppName) | Out-Null
