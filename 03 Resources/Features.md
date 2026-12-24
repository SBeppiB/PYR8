---
aliases: ["Features", "Feature List"]
tags: [resource, features]
created: 2026-12-24
updated: 2026-12-24
status: evergreen
type: resource
---

# Features

## Core Features

| Feature | Description |
|---------|-------------|
| **Modern Desktop UI** | CustomTkinter with rounded cards, progress bar, live status |
| **English ↔ Tagalog Toggle** | One-click language switch; remembers your choice |
| **Audio (M4A) or Video (MP4)** | Choose your output format |
| **Up to 5 Links at Once** | Numbered boxes; or auto-fill from clipboard |
| **Clipboard Extraction** | Copy links (one per line), click to fill boxes |
| **Collapsible Advanced Options** | Cookies, browser, proxy, FFmpeg — out of the way until needed |
| **Live Progress Bar & Status** | Retry handling and friendly errors |
| **Contextual Hover Tips** | On every button and field, in both languages |
| **Error Log with One-Click Copy** | Failed downloads explained; copy to share |
| **Credits, Update Log, Disclaimer** | Built-in, one click away |
| **Windowed Launcher** | `PYR8.pyw` with custom app icon, no console |
| **One-Click Windows Installer** | Installs to `%LOCALAPPDATA%\Programs\PYR8`, shortcuts, uninstall entry |

## Performance Optimizations

- Prefers native MP4 and stream-copies instead of re-encoding video
- Reuses one download connection for the whole batch
- Larger buffers (4 MB) and 8 concurrent fragments
- Short waits between links (0.2–0.6s)
- Lazy yt-dlp loading for faster startup

## Contextual Hover Tips

Every button and field has a titled, short tip that appears on hover or keyboard focus. Tips are placed beside each feature and switch between English and Tagalog with the app language.

See [[Hover Tooltips\|Hover Tooltips]] for full details.

## Error Handling

- Actions disabled while downloading
- Inputs validated before work starts
- Failed links retried up to 3 times with exponential backoff
- Error log with copy-to-clipboard
- Friendly error messages for missing FFmpeg, missing yt-dlp, locked browser cookies, invalid folders

## Related Notes

- [[../README\|03 Resources Index]] — Parent resources index
- [[App Overview\|App Overview]] — What PYR8 is
- [[Usage Guide\|Usage Guide]] — How to use
- [[Hover Tooltips\|Hover Tooltips]] — Tooltip system
- [[Configuration\|Configuration]] — Advanced settings
- [[Credits & Update Log\|Credits & Update Log]] — Version history
