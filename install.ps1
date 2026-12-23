#Requires -Version 5.1
<#
    PYR8 Windows installer.

    Installs PYR8 as a windowed desktop application:
      - copies the app to %LOCALAPPDATA%\Programs\PYR8
      - makes sure the Python dependencies are installed
      - creates Desktop and Start Menu shortcuts (icon, no console)
      - registers PYR8 in Settings > Apps (with an uninstaller)

    Usage (from the repository folder):
        powershell -ExecutionPolicy Bypass -File .\install.ps1
        or double-click install.cmd
#>
param(
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA "Programs\PYR8"),
    [switch]$SkipDependencies,
    [switch]$NoDesktopShortcut,
    [switch]$NoStartMenuShortcut
)

$ErrorActionPreference = "Stop"
$AppName = "PYR8"
$AppVersion = "1.2.0"
$Publisher = "SBeppiB"
$SourceDir = $PSScriptRoot
if (-not $SourceDir) { $SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path }

function Write-Step([string]$Message) {
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Resolve-Python {
    # 1) py launcher (if present)
    $pyLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        try {
            $out = & $pyLauncher.Source -3 -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $out) {
                $candidate = ($out | Select-Object -First 1).ToString().Trim()
                if ($candidate -and (Test-Path -LiteralPath $candidate)) { return $candidate }
            }
        } catch { }
    }

    # 2) python on PATH (skip the Microsoft Store placeholder)
    $candidates = New-Object System.Collections.Generic.List[string]
    $pythonCmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($pythonCmd) { $candidates.Add($pythonCmd.Source) }

    # 3) common python.org install locations
    $pyRoot = Join-Path $env:LOCALAPPDATA "Python"
    if (Test-Path -LiteralPath $pyRoot) {
        Get-ChildItem -LiteralPath $pyRoot -Filter "python.exe" -Recurse -Depth 2 -ErrorAction SilentlyContinue |
            ForEach-Object { $candidates.Add($_.FullName) }
    }

    foreach ($candidate in $candidates) {
        if (-not $candidate) { continue }
        if ($candidate -like "*\WindowsApps\*") { continue }
        if (-not (Test-Path -LiteralPath $candidate)) { continue }
        try {
            $out = & $candidate -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $out) {
                $exe = ($out | Select-Object -First 1).ToString().Trim()
                if ($exe -and (Test-Path -LiteralPath $exe)) { return $exe }
            }
        } catch { }
    }
    return $null
}

function New-AppShortcut([string]$LinkPath, [string]$Target, [string]$Arguments, [string]$WorkDir, [string]$Icon) {
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($LinkPath)
    $shortcut.TargetPath = $Target
    $shortcut.Arguments = $Arguments
    $shortcut.WorkingDirectory = $WorkDir
    $shortcut.IconLocation = "$Icon,0"
    $shortcut.Description = "PYR8 - Powerhouse Music Loader"
    $shortcut.WindowStyle = 1
    $shortcut.Save()
}

# ---------------------------------------------------------------------------
Write-Step "Checking the source files"
foreach ($required in @("PYR8.py", "PYR8.pyw", "assets\icon.ico", "requirements.txt", "uninstall.ps1")) {
    $path = Join-Path $SourceDir $required
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Missing source file: $path`nRun this installer from the PYR8 repository folder."
    }
}

# ---------------------------------------------------------------------------
Write-Step "Locating Python"
$pythonExe = Resolve-Python
if (-not $pythonExe) {
    throw "Python was not found. Install Python 3.10 or newer from https://www.python.org/downloads/ and try again."
}
$pythonDir = Split-Path -Parent $pythonExe
$pythonwExe = Join-Path $pythonDir "pythonw.exe"
if (-not (Test-Path -LiteralPath $pythonwExe)) { $pythonwExe = $pythonExe }
& $pythonExe -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
if ($LASTEXITCODE -ne 0) {
    throw "PYR8 needs Python 3.10 or newer. Found: $pythonExe"
}
Write-Host "Python:  $pythonExe"
Write-Host "Windowed launcher: $pythonwExe"

# ---------------------------------------------------------------------------
if (-not $SkipDependencies) {
    Write-Step "Installing Python dependencies"
    & $pythonExe -m pip install --disable-pip-version-check -r (Join-Path $SourceDir "requirements.txt")
    if ($LASTEXITCODE -ne 0) {
        throw "pip could not install the dependencies. Check your internet connection and try again."
    }
}

Write-Step "Verifying Python dependencies"
& $pythonExe -c "import customtkinter, yt_dlp" 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "Python packages customtkinter / yt-dlp are missing. Run this installer without -SkipDependencies."
}
Write-Host "customtkinter and yt-dlp: OK" -ForegroundColor Green

# ---------------------------------------------------------------------------
Write-Step "Checking FFmpeg"
$ffmpeg = Get-Command ffmpeg.exe -ErrorAction SilentlyContinue
$ffprobe = Get-Command ffprobe.exe -ErrorAction SilentlyContinue
if ($ffmpeg -and $ffprobe) {
    Write-Host "FFmpeg:  $($ffmpeg.Source)" -ForegroundColor Green
} else {
    Write-Host "FFmpeg was not found on PATH." -ForegroundColor Yellow
    Write-Host "PYR8 can still open, but converting downloads to M4A/MP4 needs FFmpeg (ffmpeg + ffprobe)." -ForegroundColor Yellow
    Write-Host "Install it with:  winget install --id Gyan.FFmpeg --source winget" -ForegroundColor Yellow
    Write-Host "Then pick its bin folder inside PYR8 under Advanced Options > Choose FFmpeg Folder." -ForegroundColor Yellow
}

# ---------------------------------------------------------------------------
Write-Step "Copying PYR8 to $InstallDir"
if (Test-Path -LiteralPath $InstallDir) {
    try {
        Remove-Item -LiteralPath $InstallDir -Recurse -Force
    } catch {
        throw "Could not replace $InstallDir. Close PYR8 if it is running and try again."
    }
}
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $InstallDir "assets") -Force | Out-Null

$filesToCopy = @(
    "PYR8.py", "PYR8.pyw", "PYR8", "README.md", "requirements.txt", "uninstall.ps1"
)
foreach ($name in $filesToCopy) {
    $src = Join-Path $SourceDir $name
    if (Test-Path -LiteralPath $src) {
        Copy-Item -LiteralPath $src -Destination (Join-Path $InstallDir $name) -Force
    }
}
foreach ($asset in @("icon.ico", "icon.png")) {
    $src = Join-Path $SourceDir "assets\$asset"
    if (Test-Path -LiteralPath $src) {
        Copy-Item -LiteralPath $src -Destination (Join-Path $InstallDir "assets\$asset") -Force
    }
}
$launcherScript = Join-Path $InstallDir "PYR8.pyw"
$iconPath = Join-Path $InstallDir "assets\icon.ico"
Write-Host "Installed files: $InstallDir" -ForegroundColor Green

# ---------------------------------------------------------------------------
Write-Step "Creating shortcuts"
$arguments = "`"$launcherScript`""
if (-not $NoDesktopShortcut) {
    $desktop = [Environment]::GetFolderPath("Desktop")
    if ($desktop) {
        $desktopLink = Join-Path $desktop "PYR8.lnk"
        New-AppShortcut -LinkPath $desktopLink -Target $pythonwExe -Arguments $arguments -WorkDir $InstallDir -Icon $iconPath
        Write-Host "Desktop shortcut: $desktopLink" -ForegroundColor Green
    }
}
if (-not $NoStartMenuShortcut) {
    $programs = [Environment]::GetFolderPath("Programs")
    if ($programs) {
        $startLink = Join-Path $programs "PYR8.lnk"
        New-AppShortcut -LinkPath $startLink -Target $pythonwExe -Arguments $arguments -WorkDir $InstallDir -Icon $iconPath
        Write-Host "Start Menu shortcut: $startLink" -ForegroundColor Green
    }
}

# ---------------------------------------------------------------------------
Write-Step "Registering PYR8 in Settings > Apps"
$uninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\PYR8"
if (Test-Path -Path $uninstallKey) {
    Remove-Item -Path $uninstallKey -Recurse -Force
}
New-Item -Path $uninstallKey -Force | Out-Null

$installedSize = 0
Get-ChildItem -LiteralPath $InstallDir -Recurse -File | ForEach-Object { $installedSize += $_.Length }
$installedKb = [int][Math]::Ceiling($installedSize / 1KB)
$uninstallScript = Join-Path $InstallDir "uninstall.ps1"
$uninstallCmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$uninstallScript`""

$props = @{
    DisplayName         = "PYR8 - Powerhouse Music Loader"
    DisplayVersion      = $AppVersion
    Publisher           = $Publisher
    InstallLocation     = $InstallDir
    DisplayIcon         = "$iconPath,0"
    UninstallString     = $uninstallCmd
    QuietUninstallString = "$uninstallCmd -Quiet"
    InstallDate         = (Get-Date -Format "yyyyMMdd")
    URLInfoAbout        = "https://github.com/SBeppiB/PYR8"
}
foreach ($key in $props.Keys) {
    New-ItemProperty -Path $uninstallKey -Name $key -Value $props[$key] -PropertyType String -Force | Out-Null
}
New-ItemProperty -Path $uninstallKey -Name "EstimatedSize" -Value $installedKb -PropertyType DWord -Force | Out-Null
New-ItemProperty -Path $uninstallKey -Name "NoModify" -Value 1 -PropertyType DWord -Force | Out-Null
New-ItemProperty -Path $uninstallKey -Name "NoRepair" -Value 1 -PropertyType DWord -Force | Out-Null

# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "PYR8 is installed!" -ForegroundColor Green
Write-Host "  App folder:        $InstallDir"
Write-Host "  Launch:            Desktop or Start Menu -> PYR8"
Write-Host "  Uninstall:         Settings > Apps > PYR8, or run uninstall.ps1 in the app folder"
Write-Host "  Settings/data:     $env:APPDATA\PYR8"
Write-Host ""
