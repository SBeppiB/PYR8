---
aliases: ["Overview", "About PYR8"]
tags: [overview, about, app]
created: 2026-12-24
updated: 2026-12-24
---

# 01 — App Overview

## What is PYR8?

**PYR8 — Powerhouse Music Loader** is a friendly Windows desktop application for downloading YouTube content. It saves audio as **M4A** and video as **MP4**, with a full **English ↔ Tagalog** language toggle.

> PYR8 is a general-purpose media downloading utility. Users are responsible for ensuring they have the necessary rights, permissions, or licenses before downloading any content.

## Key Facts

| Property | Value |
|----------|-------|
| **App Name** | PYR8 — Powerhouse Music Loader |
| **Version** | 1.3.0 |
| **Developer** | SBeppiB |
| **License** | See [[09 - Disclaimer]] |
| **Platform** | Windows 10/11 (also runs wherever Python + Tkinter are available) |
| **GUI Framework** | CustomTkinter (v6.0.0) |
| **Download Engine** | yt-dlp (v2025.1.1+) |
| **Required Tools** | FFmpeg + ffprobe |

## Tech Stack

- **Python 3.10+** with Tkinter
- **CustomTkinter** — modern rounded widgets, dark theme (Catppuccin Mocha palette)
- **yt-dlp** — YouTube download backend
- **tkinter.messagebox / filedialog** — native dialogs
- **threading + queue** — background downloads without freezing the UI
- **ctypes** — Windows App User Model ID for taskbar grouping

## Design Principles (Nielsen's 10 Heuristics)

1. **Visibility of system status** — progress bar + live status line
2. **Aesthetic and minimalist design** — everyday path is always visible; rare controls live in collapsible Advanced Options
3. **Recognition rather than recall** — settings are shown in place, not hidden
4. **Error prevention** — actions disabled while downloading; inputs validated before work starts
5. **Help and documentation** — Credits / Update Log / Disclaimer one click away; contextual hover tips on every button and field

## Language Support

The entire interface — including every hover tip — switches between **English** and **Tagalog**. Your choice is remembered in the config file.

- Click the 🌐 button in the top-right to toggle
- All strings live in `STRINGS` inside `PYR8.py`

## Related Notes

- [[02 - Installation]] — how to install
- [[03 - Usage Guide]] — how to use
- [[04 - Features]] — feature details
- [[05 - Hover Tooltips]] — tooltip system
- [[10 - Developer Notes]] — code architecture
- [[11 - File Structure]] — file listing
