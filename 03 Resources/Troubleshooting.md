---
aliases: ["Troubleshooting", "Troubleshoot", "Fixes", "Problems"]
tags: [resource, troubleshooting, errors, faq]
created: 2026-12-24
updated: 2026-12-24
status: evergreen
type: resource
---

# Troubleshooting

## Common Problems & Fixes

| Problem | Fix |
|---------|-----|
| `Missing required tools: ffmpeg` / `ffprobe` | Install FFmpeg: `winget install Gyan.FFmpeg`, then relaunch PYR8. It refreshes `PATH` on startup. Or pick the FFmpeg folder under **Advanced Options → Choose FFmpeg Folder**. |
| Browser cookies can't be read | Close the browser, or use **Advanced Options → Choose Cookie File** instead. |
| Download fails on a link | Check the URL, try again (PYR8 retries automatically up to 3 times), or set a proxy in Advanced Options. |
| Window looks blank on first launch | Wait a second for CustomTkinter to draw. Make sure `pip install -r requirements.txt` succeeded. |
| `yt-dlp is not installed` | Run: `pip install -r requirements.txt` |
| Download or format conversion failed | See yt-dlp output in the Error Log. Make sure FFmpeg is installed and in PATH. |
| Error log is empty | No errors have been logged yet. The log only shows after a failed download. |

## Where to Find Error Details

1. After a failed download, check the **Error Log** panel at the bottom of the app.
2. Click **📋 Copy Full Error Log** to copy the exact message.
3. Share the copied text when asking for help.

## Missing Dependencies

```powershell
pip install -r requirements.txt
```

If CustomTkinter or yt-dlp are missing, the app shows a startup error dialog even when launched without a console (`pythonw`).

## FFmpeg Not Found

PYR8 auto-detects FFmpeg from many locations. If it still can't find it:

1. Install: `winget install Gyan.FFmpeg`
2. Relaunch PYR8 (it refreshes PATH on startup)
3. Or use **Advanced Options → Choose FFmpeg Folder** to point to the folder containing `ffmpeg.exe` and `ffprobe.exe`

## Browser Cookie Database Locked

Browsers lock their cookie database while running. Fixes:

- Close the browser entirely, then retry
- Or export cookies to a Netscape `cookies.txt` file and use **Choose Cookie File** instead

## Related Notes

- [[../README\|03 Resources Index]] — Parent resources index
- [[Installation\|Installation]] — Install steps
- [[Usage Guide\|Usage Guide]] — How to use
- [[Configuration\|Configuration]] — Settings reference
