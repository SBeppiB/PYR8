---
aliases: ["Dependencies", "Dependency Management"]
tags: [area, dependencies, requirements]
created: 2026-12-24
updated: 2026-12-24
status: active
type: area
area: [[../README\|02 Areas]]
---

# Dependencies

External packages and tools PYR8 relies on.

## Python Packages (`requirements.txt`)

| Package | Version | Purpose |
|---------|---------|---------|
| customtkinter | >=5.2.2 | Modern tkinter GUI framework |
| yt-dlp | >=2025.1.1 | YouTube download engine |

## System Tools

| Tool | Required? | Purpose |
|------|-----------|---------|
| FFmpeg | Yes | Convert downloads to M4A/MP4 |
| ffprobe | Yes | Media probe (part of FFmpeg) |
| Python | >=3.10 | Runtime with Tkinter |

## Install FFmpeg

```
winget install Gyan.FFmpeg
```

## Related Notes

- [[../README\|02 Areas Index]] — Parent areas index
- [[../../03 Resources/Installation\|Installation]] — Install steps
- [[../../03 Resources/Configuration\|Configuration]] — FFmpeg folder selection

---
