---
aliases: ["File Structure", "Files", "Project Structure"]
tags: [files, structure, project]
created: 2026-12-24
updated: 2026-12-24
---

# 11 — File Structure

## Project Layout

```
PYR8-main/
├── PYR8.py              # Main application (CustomTkinter + yt-dlp)
├── PYR8.pyw             # Windowed launcher (double-click, no console)
├── PYR8                 # Legacy-compatible launcher (runs PYR8.py)
├── install.cmd          # Double-click Windows installer
├── install.ps1          # PowerShell installer (deps, shortcuts, uninstall entry)
├── uninstall.ps1        # Clean uninstaller (copied into install folder)
├── requirements.txt     # Python dependencies (customtkinter, yt-dlp)
├── README.md            # User-facing README (GitHub)
├── .obsidian/           # Obsidian vault configuration
│   ├── app.json
│   ├── appearance.json
│   ├── community-plugins.json
│   ├── core-plugins.json
│   ├── graph.json
│   └── workspace.json
├── vault-assets/        # Images and attachments for vault notes
├── 00 - Index.md        # Vault map of content (this vault's hub)
├── 01 - App Overview.md
├── 02 - Installation.md
├── 03 - Usage Guide.md
├── 04 - Features.md
├── 05 - Hover Tooltips.md
├── 06 - Configuration.md
├── 07 - Troubleshooting.md
├── 08 - Credits & Update Log.md
├── 09 - Disclaimer.md
├── 10 - Developer Notes.md
├── 11 - File Structure.md
└── assets/
    ├── icon.ico         # Windows app icon (multi-size)
    └── icon.png         # Icon preview
```

## Key Files

| File | Purpose |
|------|---------|
| `PYR8.py` | Main app — UI, translations, tooltips, download worker |
| `PYR8.pyw` | Windowed launcher — runs `PYR8.py` without a console |
| `PYR8` | Legacy launcher — `python PYR8` still works |
| `install.cmd` | Double-click installer for Windows |
| `install.ps1` | PowerShell installer |
| `uninstall.ps1` | Uninstaller |
| `requirements.txt` | `customtkinter>=5.2.2`, `yt-dlp>=2025.1.1` |
| `assets/icon.ico` | App icon for Windows shortcuts/taskbar |
| `assets/icon.png` | Icon preview |

## Data Files (Created at Runtime)

| File | Location | Purpose |
|------|----------|---------|
| `downloader_config.txt` | `%APPDATA%\PYR8\` | User settings (folder, language, cookies, proxy, FFmpeg) |
| `credits.txt` | `%APPDATA%\PYR8\` | Credits text |
| `update_log.json` | `%APPDATA%\PYR8\` | Version history |

## Obsidian Vault Files

| File | Purpose |
|------|---------|
| `.obsidian/app.json` | Vault identity and theme |
| `.obsidian/appearance.json` | UI appearance settings |
| `.obsidian/core-plugins.json` | Enabled core plugins |
| `.obsidian/community-plugins.json` | Recommended community plugins |
| `.obsidian/graph.json` | Graph view settings |
| `.obsidian/workspace.json` | Workspace layout |
| `.obsidian/snippets/` | CSS snippets folder |
| `00 - Index.md` through `11 - File Structure.md` | Documentation notes |
| `vault-assets/` | Images and attachments |

## Related Notes

- [[00 - Index]] — vault hub
- [[01 - App Overview]] — about PYR8
- [[10 - Developer Notes]] — code architecture
