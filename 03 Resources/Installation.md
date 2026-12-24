---
aliases: ["Installation", "Install", "Setup"]
tags: [resource, installation, setup, windows]
created: 2026-12-24
updated: 2026-12-24
status: evergreen
type: resource
---

# Installation

## Option A: One-Click Windows Installer (Recommended)

Double-click **`install.cmd`** in the project folder, or run in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

The installer:

1. Installs Python dependencies (`customtkinter`, `yt-dlp`)
2. Copies PYR8 to `%LOCALAPPDATA%\Programs\PYR8`
3. Creates **PYR8** shortcuts on Desktop and Start Menu (using the app icon, windowed — no console)
4. Registers **PYR8 — Powerhouse Music Loader** in **Settings → Apps → Installed apps** with a working uninstaller

After installation, open PYR8 from Desktop, Start Menu, or search **PYR8**.

> **Note:** On Windows PCs protected by Smart App Control / App Control, unsigned standalone `.exe` bundles are blocked. PYR8 launches through Python's signed windowed runtime, which keeps the app reliable without changing your security settings.

## Option B: Run from Source

From PowerShell in the project folder:

```powershell
# Console launch (shows a terminal window)
python PYR8.py

# Windowed launch (no console — like a normal desktop app)
pythonw PYR8.pyw

# Legacy command (still works)
python PYR8
```

You can also double-click **`PYR8.pyw`** in File Explorer.

## Prerequisites

- **Windows 10/11** (or any system with Python + Tkinter)
- **Python 3.10 or newer** with Tkinter (included in the python.org installer)
- **FFmpeg** (`ffmpeg` and `ffprobe`) — required to convert downloads to M4A/MP4
  - Install: `winget install Gyan.FFmpeg` (adds both to PATH)
  - PYR8 also auto-detects common install folders, or you can pick the folder under **Advanced Options → Choose FFmpeg Folder**
- **Python packages** from `requirements.txt`:

```powershell
pip install -r requirements.txt
```

`requirements.txt`:
```
customtkinter>=5.2.2
yt-dlp>=2025.1.1
```

## Where Settings Are Stored

Your folder, language, and advanced options live in:

```
%APPDATA%\PYR8\downloader_config.txt
```

Credits and the update log are stored in the same folder. Older versions kept these files next to the app; PYR8 copies them over automatically on first run.

## Uninstall

Use **Settings → Apps → PYR8 → Uninstall**, or run `uninstall.ps1` in the app folder. Your downloaded media and `%APPDATA%\PYR8` settings are kept.

## Related Notes

- [[../README\|03 Resources Index]] — Parent resources index
- [[App Overview\|App Overview]] — What PYR8 is
- [[Usage Guide\|Usage Guide]] — How to use after install
- [[Configuration\|Configuration]] — Where settings live
- [[Troubleshooting\|Troubleshooting]] — Install problems
