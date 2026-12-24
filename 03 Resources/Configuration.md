---
aliases: ["Configuration", "Config", "Settings", "Advanced Options"]
tags: [resource, configuration, settings, advanced]
created: 2026-12-24
updated: 2026-12-24
status: evergreen
type: resource
---

# Configuration

## Config File Location

```
%APPDATA%\PYR8\downloader_config.txt
```

Settings are saved automatically when you change them.

## Config Keys

| Key | Type | Description |
|-----|------|-------------|
| `folder` | string | Download folder path |
| `cookie_file` | string | Path to Netscape cookies.txt (empty if not set) |
| `browser_name` | string | Browser for cookies: `chrome`, `firefox`, `edge`, `brave`, `opera`, `vivaldi`, or `""` |
| `use_android` | boolean | Android user-agent mode (true/false) |
| `proxy_url` | string | Proxy URL (e.g. `http://127.0.0.1:8080`) |
| `ffmpeg_dir` | string | Custom FFmpeg folder (empty = auto-detect) |
| `language` | string | `en` (English) or `tl` (Tagalog) |

## Advanced Options

Open **Advanced Options** to configure:

### Cookie File

For private or age-restricted videos. Pick a Netscape `cookies.txt` file. Cookie file and browser cookies are mutually exclusive — choosing one clears the other.

### Browser Cookies

Use cookies from a signed-in browser (Chrome, Firefox, Edge, Brave, Opera, Vivaldi). Close that browser first if its cookie database is locked.

### User-Agent Mode

- **Desktop** (default) — standard desktop user agents
- **Android** — mobile user agents; can bypass some desktop restrictions, but browser cookies are disabled

### Proxy

Optional. Format: `http://proxy:port` or `socks5://proxy:port`. Skip proxies and VPNs unless you need one — they can slow downloads.

### FFmpeg Folder

Folder holding `ffmpeg.exe` and `ffprobe.exe`. PYR8 auto-detects common locations, but you can override here if needed. Run `winget install Gyan.FFmpeg` to install FFmpeg.

## Auto-Detected FFmpeg Locations

PYR8 checks (in order):

1. Your configured FFmpeg folder
2. `PYR8_FFMPEG_DIR` environment variable
3. `bin\` next to the app
4. The app folder itself
5. The Python executable folder
6. winget, Chocolatey, Scoop install folders
7. `C:\ffmpeg\bin`
8. `PATH` via `shutil.which`

## Related Notes

- [[../README\|03 Resources Index]] — Parent resources index
- [[Usage Guide\|Usage Guide]] — Using Advanced Options
- [[Features\|Features]] — Feature list
- [[Troubleshooting\|Troubleshooting]] — FFmpeg/cookie issues
- [[Developer Notes\|Developer Notes]] — Config loading code
