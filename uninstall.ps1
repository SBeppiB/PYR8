#Requires -Version 5.1
<#
    Uninstalls PYR8 from the current user account.
    Removes shortcuts, the Settings > Apps entry and the app folder.
    Your downloaded media and %APPDATA%\PYR8 settings are kept.
#>
param(
    [switch]$Quiet,
    [string]$InstallDir = ""
)

$ErrorActionPreference = "Stop"
$uninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\PYR8"

if (-not $InstallDir) {
    if (Test-Path -Path $uninstallKey) {
        try {
            $saved = (Get-ItemProperty -Path $uninstallKey -Name "InstallLocation" -ErrorAction SilentlyContinue).InstallLocation
            if ($saved) { $InstallDir = $saved }
        } catch { }
    }
    if (-not $InstallDir) {
        $InstallDir = Join-Path $env:LOCALAPPDATA "Programs\PYR8"
    }
}

if (-not $Quiet) {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $answer = [System.Windows.Forms.MessageBox]::Show(
            "Uninstall PYR8 from this PC?`n`nYour downloaded media and settings in %APPDATA%\PYR8 will be kept.",
            "Uninstall PYR8",
            [System.Windows.Forms.MessageBoxButtons]::YesNo,
            [System.Windows.Forms.MessageBoxIcon]::Question)
        if ($answer -ne [System.Windows.Forms.DialogResult]::Yes) { exit 0 }
    } catch { }
}

# Shortcuts
$desktop = [Environment]::GetFolderPath("Desktop")
if ($desktop) {
    $link = Join-Path $desktop "PYR8.lnk"
    if (Test-Path -LiteralPath $link) { Remove-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue }
}
$programs = [Environment]::GetFolderPath("Programs")
if ($programs) {
    $link = Join-Path $programs "PYR8.lnk"
    if (Test-Path -LiteralPath $link) { Remove-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue }
}

# Settings > Apps entry
if (Test-Path -Path $uninstallKey) {
    Remove-Item -Path $uninstallKey -Recurse -Force -ErrorAction SilentlyContinue
}

# App folder: only remove a real PYR8 install folder.
$safeToRemove = $false
if (Test-Path -LiteralPath $InstallDir) {
    if (Test-Path -LiteralPath (Join-Path $InstallDir "PYR8.py")) {
        $safeToRemove = $true
    }
}
if ($safeToRemove) {
    $escaped = $InstallDir.Replace("'", "''")
    $cleanup = "Start-Sleep -Milliseconds 800; Remove-Item -LiteralPath '$escaped' -Recurse -Force -ErrorAction SilentlyContinue"
    Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile -WindowStyle Hidden -Command `"$cleanup`"" -WindowStyle Hidden
}

if (-not $Quiet) {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        [System.Windows.Forms.MessageBox]::Show(
            "PYR8 has been uninstalled.",
            "PYR8",
            [System.Windows.Forms.MessageBoxButtons]::OK,
            [System.Windows.Forms.MessageBoxIcon]::Information) | Out-Null
    } catch { }
}
exit 0
