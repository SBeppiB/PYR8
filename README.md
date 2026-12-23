<p align="center">
  <img src="assets/icon.png" alt="PYR8 icon" width="112">
</p>

<h1 align="center">PYR8 — Powerhouse Music Loader</h1>

<p align="center">
  A friendly Windows desktop app for saving YouTube audio (M4A) and video (MP4),
  with an English ↔ Tagalog language toggle.
</p>

---

## Features

- **Simple, modern desktop UI** built with CustomTkinter (rounded cards, clear
  sections, progress bar and live status).
- **English ↔ Tagalog switch** — one click on the 🌐 button translates the whole
  interface and remembers your choice.
- **Audio (M4A) or Video (MP4)** output.
- **Up to 5 links at once**, or auto-fill them straight from your clipboard.
- **Collapsible Advanced Options** (out of the way until you need them):
  - Cookie file or browser cookies (Chrome, Firefox, Edge, Brave, Opera, Vivaldi)
  - Desktop / Android user-agent mode
  - Proxy support (`http://`, `socks5://`, …)
- **Live progress bar and status line**, with retry handling and friendly errors.
- **Error log** with one-click copy.
- **Built-in Credits, Update Log and Disclaimer**.
- **Windowed launcher** (`PYR8.pyw`) with a custom app icon.

## Requirements

- Windows 10/11 (also runs wherever Python + Tkinter are available)
- Python 3.10 or newer with Tkinter (included in the python.org installer)
- [FFmpeg](https://ffmpeg.org/download.html) (`ffmpeg` and `ffprobe` on your `PATH`)
  — required to convert downloads to M4A/MP4
- Python packages from `requirements.txt`:

```powershell
pip install -r requirements.txt
```

## Run PYR8

From PowerShell in the project folder:

```powershell
# Console launch
python PYR8.py

# Windowed launch (no console)
pythonw PYR8.pyw

# Legacy command still works
python PYR8
```

You can also double-click **`PYR8.pyw`** in File Explorer to open the app like a
normal desktop program. For a Start Menu / Desktop shortcut, right-click
`PYR8.pyw` → **Show more options** → **Send to** → **Desktop (create shortcut)**.

## Quick Start

1. **Paste links** into the numbered boxes (or click **📋 Extract from Clipboard**).
2. Pick **Audio (M4A)** or **Video (MP4)**.
3. Choose a **folder** (defaults to your `Downloads` folder).
4. Click **⬇ Start High-Speed Fetch** and watch the progress bar.
5. To switch languages, click the **🌐 Tagalog / 🌐 English** button in the top-right.

`Ctrl+Enter` starts a download. Advanced settings are saved automatically.

## Where settings are stored

Your folder, language and advanced options live in:

```
%APPDATA%\PYR8\downloader_config.txt
```

Credits and the update log are stored in the same folder. Older versions kept
these files next to the app; PYR8 copies them over automatically on first run.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `Missing required tools: ffmpeg` / `ffprobe` | Install FFmpeg, add its `bin` folder to `PATH`, then restart PYR8. |
| Browser cookies can't be read | Close the browser, or use **Advanced Options → Choose Cookie File**. |
| Download fails on a link | Check the URL, try again (PYR8 retries automatically), or set a proxy in Advanced Options. |
| Window looks blank on first launch | Wait a second for CustomTkinter to draw; make sure `pip install -r requirements.txt` succeeded. |

## Project Structure

```
PYR8.py            Main application (CustomTkinter + yt-dlp)
PYR8.pyw           Windowed launcher (double-click, no console)
PYR8               Legacy-compatible launcher
assets/icon.ico    Windows app icon (multi-size)
assets/icon.png    Icon preview
requirements.txt   Python dependencies
```

## Disclaimer

PYR8 is a general-purpose media downloading utility. Users are responsible for
ensuring they have the necessary rights, permissions, or licenses before
downloading any content. Developers do not encourage unauthorized copying or
distribution of copyrighted material. Use must comply with applicable laws and
third-party platform terms. The full disclaimer is available inside the app.

## Credits

- **Developer:** SBeppiB
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) for the download engine
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) by Tom Schimansky
- Python & Tkinter
