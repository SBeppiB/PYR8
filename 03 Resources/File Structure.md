---
aliases: ["File Structure", "Files", "Project Structure"]
tags: [resource, files, structure, project]
created: 2026-12-24
updated: 2026-12-24
status: evergreen
type: resource
---

# File Structure

## Project Layout

```
PYR8-main/                       ← vault root & app root
├── .obsidian/                   # Obsidian vault configuration
│   ├── app.json
│   ├── appearance.json
│   ├── community-plugins.json
│   ├── core-plugins.json
│   ├── graph.json
│   ├── snippets/
│   ├── templates/
│   └── workspaces/
├── README.md                    # Vault hub / map of content
├── 00 Inbox/                    # Fleeting notes
├── 01 Projects/                 # Active projects
│   └── PYR8 App v1.3.0/
│       ├── README.md
│       ├── Tasks.md
│       └── Milestones.md
├── 02 Areas/                    # Ongoing responsibilities
│   ├── README.md
│   ├── App Maintenance.md
│   ├── Releases.md
│   └── Dependencies.md
├── 03 Resources/                # Reference material (app docs)
│   ├── README.md
│   ├── App Overview.md
│   ├── Installation.md
│   ├── Usage Guide.md
│   ├── Features.md
│   ├── Hover Tooltips.md
│   ├── Configuration.md
│   ├── Troubleshooting.md
│   ├── Credits & Update Log.md
│   ├── Disclaimer.md
│   ├── Developer Notes.md
│   └── File Structure.md
├── 04 Archives/                 # Completed/inactive items
│   └── README.md
├── Templates/                   # Note templates
│   └── Default Note.md
├── PYR8.py                      # Main application (CustomTkinter + yt-dlp)
├── PYR8.pyw                     # Windowed launcher (double-click, no console)
├── PYR8                         # Legacy-compatible launcher
├── install.cmd                  # Double-click Windows installer
├── install.ps1                  # PowerShell installer
├── uninstall.ps1                # Clean uninstaller
├── requirements.txt             # Python dependencies
├── .gitignore                   # Git exclusions
└── assets/
    ├── icon.ico                 # Windows app icon (multi-size)
    └── icon.png                 # Icon preview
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

- [[../README\|03 Resources Index]] — Parent resources index
- [[App Overview\|App Overview]] — About PYR8
- [[Developer Notes\|Developer Notes]] — Code architecture
