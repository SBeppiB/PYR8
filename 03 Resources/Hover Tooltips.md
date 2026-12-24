---
aliases: ["Hover Tooltips", "Tooltips", "Tips", "Contextual Tips"]
tags: [resource, tooltips, ui, ux, help]
created: 2026-12-24
updated: 2026-12-24
status: evergreen
type: resource
---

# Hover Tooltips

PYR8 shows **contextual hover tips** on every button and field. A short titled tip appears right next to each feature when you hover over it or tab-focus it, so help stays beside what it explains.

## How It Works

- **Hover** over any widget → tip appears after a short delay (280ms)
- **Tab-focus** any widget → tip appears
- **Click** → tip hides
- **Escape** → all tips dismiss
- Tips **never steal focus** and can be pinned for touch users
- Tips auto-reposition away from screen edges
- Every tip is **bilingual** — switches with the app language (English ↔ Tagalog)

## Tooltips by Feature

| Widget | Tip Title | Tip Body (English) |
|--------|-----------|-------------------|
| 🌐 Language button | Language | Switch the whole app — including every tip — between English and Tagalog. Your choice is remembered. |
| Links section | Links | Paste 1–5 YouTube links, one per box. Playlist links work too: every video in the playlist is downloaded. |
| URL entries (1–5) | YouTube link | Paste a video or playlist URL here. Up to 5 boxes can be filled at once, or press Ctrl+Enter to start. |
| 📋 Extract from Clipboard | Extract from Clipboard | Copy one or more links first (one per line), then click here to fill up to 5 boxes automatically. |
| Format selector | Choose your format | Audio (M4A) = music only, smaller and much faster. Video (MP4) = picture + sound. |
| 📁 Choose Folder | Save folder | Where finished files are saved. Click to pick another folder — your choice is remembered. |
| Advanced Options | Advanced Options | Cookies, browser, proxy and FFmpeg settings. Most people can leave this closed; a proxy or browser cookies can slow downloads down. |
| 🍪 Choose Cookie File | Cookie file | For private or age-restricted videos: pick a Netscape cookies.txt file. Browser cookies cannot be used at the same time. |
| Browser combo | Browser cookies | Use cookies from a signed-in browser. Close that browser first if its cookie database is locked. |
| Mode selector | User-agent mode | Android mode can get around some desktop restrictions, but browser cookies are disabled here. Desktop is the default. |
| Proxy entry | Proxy server | Optional, like http://127.0.0.1:8080 or socks5://host:port. Skip proxies and VPNs unless you need one — they can slow downloads. |
| 🎬 Choose FFmpeg Folder | FFmpeg folder | Folder holding ffmpeg.exe and ffprobe.exe; PYR8 usually finds these automatically. If missing, run winget install Gyan.FFmpeg, then pick its folder here. |
| ⬇ Start High-Speed Fetch | Start High-Speed Fetch | Downloads every link you entered. Shortcut: Ctrl+Enter. Audio (M4A) is fastest; PYR8 reuses one connection for the whole batch. |
| Status label | Live progress | Shows what PYR8 is doing right now. Failed links are retried automatically, up to 3 times. |
| 📋 Copy Full Error Log | Error Log | Failed downloads are explained here. Click Copy Full Error Log to share the exact message when asking for help. |
| Credits button | — | See who built PYR8 and the libraries it uses. |
| Update Log button | — | See what changed in each version of PYR8. |
| Disclaimer button | — | Important note about rights and responsible use. |

## Tagalog Translations

Every tip above has a Tagalog translation that appears when the app is switched to Tagalog. For example:

- **tip_lang_title:** Wika
- **tip_download_title:** Simulan ang Mabilis na Download
- **tip_ffmpeg_title:** Folder ng FFmpeg

## Implementation

The tooltip system lives in `PYR8.py`:

- **`ToolTip` class** (lines 531–671) — titled, translatable tips with focus/touch support
- **`_tooltip()` helper** (line 1064) — attaches a translatable tip to any widget
- **`self._tooltips`** (line 906) — tracks all tips for language updates
- **`apply_language()`** (lines 1386–1388) — updates all tip text when switching languages
- **`ToolTip.hide_all()`** (line 1052) — dismisses all tips on window close

Tooltips are attached at the end of `_build_ui()` (lines 1328–1348).

## Related Notes

- [[../README\|03 Resources Index]] — Parent resources index
- [[App Overview\|App Overview]] — Design principles
- [[Usage Guide\|Usage Guide]] — How tooltips help users
- [[Developer Notes\|Developer Notes]] — Code details
