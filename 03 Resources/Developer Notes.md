---
aliases: ["Developer Notes", "Dev Notes", "Architecture", "Code"]
tags: [resource, developer, architecture, code, dev]
created: 2026-12-24
updated: 2026-12-24
status: evergreen
type: resource
---

# Developer Notes

## Code Architecture

`PYR8.py` is a single-file CustomTkinter application (~1750 lines) organized into these sections:

### 1. Startup & Fatal Handling (lines 1–55)

- `_fatal_startup()` — shows a readable error dialog even under `pythonw` (no console)
- Imports `customtkinter`, `tkinter`, `yt-dlp` lazily where appropriate

### 2. Paths & FFmpeg Detection (lines 61–197)

- `_default_download_folder()`, `_resolve_data_dir()`, `migrate_legacy_files()`
- `refresh_windows_path()` — picks up PATH edits (e.g. FFmpeg installer) without restart
- `ffmpeg_candidate_dirs()` / `find_ffmpeg_tools()` — auto-detect ffmpeg + ffprobe from many locations

### 3. Theme & Translations (lines 203–507)

- Catppuccin Mocha color palette (BG, SURFACE, BLUE, GREEN, RED, etc.)
- `STRINGS` — English (`en`) and Tagalog (`tl`) translation tables, including hover tip titles/bodies
- `translate()` — lookup with fallback to English
- `format_update_log()` — renders `update_log.json`

### 4. Tooltip System (lines 528–671)

- `ToolTip` class — titled, translatable tips with hover/focus/touch support
- Auto-repositions away from screen edges
- `ToolTip.hide_all()` — dismisses all tips on window close
- See [[Hover Tooltips\|Hover Tooltips]]

### 5. Download Worker (lines 676–881)

- `DownloadWorker` — runs yt-dlp in a background thread, reports via `queue.Queue`
- Messages: `("progress", ...)` and `("finished", ...)`
- Format selection: `bestaudio[ext=m4a]` for audio; native MP4 preference for video
- 8 concurrent fragments, 4 MB buffers, 3 retries with exponential backoff
- Browser cookies / cookie file / proxy support
- Reuses one yt-dlp session for the whole batch

### 6. Application (lines 887–1750)

- `PYR8App(ctk.CTk)` — main window
- `_build_ui()` — builds all widgets and attaches tooltips (lines 1073–1348)
- `apply_language()` — switches all UI text + tooltip text between en/tl
- `start_download()` / `poll_queue()` — download orchestration
- Dialogs: credits, update log, disclaimer
- `main()` — entry point: sets Windows App ID, refreshes PATH, migrates legacy files, launches

## Key Design Decisions

- **Single file** — `PYR8.py` contains everything for simplicity and portability
- **Dark theme** — Catppuccin Mocha throughout
- **Background thread** — downloads run off the UI thread via `threading.Thread` + `queue.Queue`
- **Lazy yt-dlp** — imported inside the worker, not at startup, for faster launch
- **One yt-dlp session per batch** — HTTP connections, cookies, and extractors stay warm
- **Tooltips on every widget** — every button and field has a titled, bilingual tip

## Adding a New Tooltip

1. Add `tip_<name>_title` and `tip_<name>_body` to both `en` and `tl` tables in `STRINGS`
2. In `_build_ui()`, call `self._tooltip(widget, "tip_<name>_body", "tip_<name>_title")`
3. The `apply_language()` loop automatically updates all tips when switching languages

## Adding a New Translated String

1. Add the key to both `en` and `tl` tables in `STRINGS`
2. Use `self.t("key")` in Python code to look it up
3. English is the fallback if a Tagalog key is missing

## Running Tests

```bash
python -m py_compile PYR8.py
```

## Related Notes

- [[../README\|03 Resources Index]] — Parent resources index
- [[App Overview\|App Overview]] — Tech stack
- [[Hover Tooltips\|Hover Tooltips]] — Tooltip system details
- [[File Structure\|File Structure]] — File listing
