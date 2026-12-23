"""PYR8 — Powerhouse Music Loader.

A friendly desktop downloader (audio M4A / video MP4) built on
tkinter + CustomTkinter with a yt-dlp backend.

Design notes (from usability research — Nielsen's 10 heuristics):
- Visibility of system status: progress bar + live status line.
- Aesthetic and minimalist design: the everyday path (paste links,
  pick a format, pick a folder, download) is always visible; rarely
  needed controls live in a collapsible "Advanced Options" section.
- Recognition rather than recall: settings are shown in place.
- Error prevention: actions are disabled while a download runs and
  inputs are validated before work starts.
- Help and documentation: Credits / Update Log / Disclaimer stay one
  click away in the footer.

Run:
    python PYR8.py
    python PYR8.pyw   (windowed, no console)
    python PYR8       (legacy launcher)
"""

import json
import os
import queue
import random
import shutil
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox

def _fatal_startup(message: str) -> None:
    """Show a readable error even when launched without a console (pythonw)."""
    try:
        import tkinter as _tk
        from tkinter import messagebox as _mb
        _root = _tk.Tk()
        _root.withdraw()
        _mb.showerror("PYR8", message)
        _root.destroy()
    except Exception:
        pass
    raise SystemExit(message)


try:
    import customtkinter as ctk
except ImportError as exc:  # pragma: no cover - helpful startup error
    _fatal_startup(
        "PYR8 needs CustomTkinter. Install the dependencies first:\n"
        "    pip install -r requirements.txt\n"
        f"({exc})"
    )

VERSION = "1.2.0"
APP_ID = "SBeppiB.PYR8"


def _default_download_folder() -> str:
    """User-friendly default: the user's Downloads folder."""
    for candidate in ("Downloads", "downloads"):
        path = os.path.join(os.path.expanduser("~"), candidate)
        if os.path.isdir(path):
            return path
    return os.path.join(os.path.expanduser("~"), "Downloads")


if getattr(sys, "frozen", False):  # packaged executable
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_PATH = os.path.join(BASE_DIR, "assets", "icon.ico")


def _resolve_data_dir() -> str:
    """Per-user data folder (%APPDATA%/PYR8), with a safe fallback."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, "PYR8")
    try:
        os.makedirs(path, exist_ok=True)
        return path
    except OSError:
        return BASE_DIR


DATA_DIR = _resolve_data_dir()
CONFIG_FILE = os.path.join(DATA_DIR, "downloader_config.txt")
CREDITS_FILE = os.path.join(DATA_DIR, "credits.txt")
UPDATE_LOG_FILE = os.path.join(DATA_DIR, "update_log.json")
LEGACY_FILES = ("downloader_config.txt", "credits.txt", "update_log.json")


def migrate_legacy_files() -> None:
    """Copy files left in the working directory by older PYR8 versions."""
    cwd = os.getcwd()
    if os.path.abspath(cwd) == os.path.abspath(DATA_DIR):
        return
    for name in LEGACY_FILES:
        dest = os.path.join(DATA_DIR, name)
        src = os.path.join(cwd, name)
        if not os.path.exists(dest) and os.path.isfile(src):
            try:
                shutil.copy2(src, dest)
            except OSError:
                pass


def refresh_windows_path() -> None:
    """Pick up PATH edits (e.g. from an FFmpeg installer) without a restart."""
    if os.name != "nt":
        return
    try:
        import winreg
        parts = []
        sources = (
            (winreg.HKEY_LOCAL_MACHINE,
             r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
            (winreg.HKEY_CURRENT_USER, "Environment"),
        )
        for hive, key in sources:
            with winreg.OpenKey(hive, key) as reg_key:
                value, _ = winreg.QueryValueEx(reg_key, "Path")
                if value:
                    parts.append(value)
        joined = os.pathsep.join(parts + [os.environ.get("PATH", "")])
        seen = set()
        cleaned = []
        for item in joined.split(os.pathsep):
            if not item or not os.path.isdir(item):
                continue
            norm = os.path.normcase(os.path.normpath(item))
            if norm not in seen:
                seen.add(norm)
                cleaned.append(item)
        os.environ["PATH"] = os.pathsep.join(cleaned)
    except Exception:
        pass


def ffmpeg_candidate_dirs(configured_dir: str = "") -> list:
    """Directories that may hold both ffmpeg and ffprobe, in priority order."""
    dirs = []

    def add(path):
        if not path or not os.path.isdir(path):
            return
        path = os.path.normpath(path)
        if path not in dirs:
            dirs.append(path)

    add(configured_dir)
    if os.name == "nt":
        add(os.environ.get("PYR8_FFMPEG_DIR", ""))
    add(os.path.join(BASE_DIR, "bin"))
    add(BASE_DIR)
    add(os.path.dirname(sys.executable))
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA", "")
        program_files = os.environ.get("ProgramFiles", "")
        program_files_x86 = os.environ.get("ProgramFiles(x86)", "")
        winget = os.path.join(local, "Microsoft", "WinGet", "Packages")
        if os.path.isdir(winget):
            for name in sorted(os.listdir(winget)):
                package = os.path.join(winget, name)
                if "ffmpeg" not in name.lower() or not os.path.isdir(package):
                    continue
                add(os.path.join(package, "bin"))
                try:
                    for sub in sorted(os.listdir(package)):
                        if "ffmpeg" in sub.lower():
                            add(os.path.join(package, sub, "bin"))
                except OSError:
                    pass
        for root in (program_files, program_files_x86, local):
            if root:
                add(os.path.join(root, "ffmpeg", "bin"))
        add(r"C:\ffmpeg\bin")
        add(os.path.join(os.environ.get("ProgramData", ""), "chocolatey", "bin"))
        add(os.path.join(os.environ.get("USERPROFILE", ""), "scoop", "shims"))
    return dirs


def find_ffmpeg_tools(configured_dir: str = ""):
    """Return (ffmpeg_path, ffprobe_path, folder) or (None, None, None)."""
    suffix = ".exe" if os.name == "nt" else ""
    for folder in ffmpeg_candidate_dirs(configured_dir):
        ffmpeg = os.path.join(folder, "ffmpeg" + suffix)
        ffprobe = os.path.join(folder, "ffprobe" + suffix)
        if os.path.isfile(ffmpeg) and os.path.isfile(ffprobe):
            return ffmpeg, ffprobe, folder
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg and ffprobe:
        return ffmpeg, ffprobe, os.path.dirname(ffmpeg)
    return None, None, None


# --------------------------------------------------------------------------
# Theme (Catppuccin Mocha palette)
# --------------------------------------------------------------------------
BG = "#11111b"
SURFACE = "#1e1e2e"
SURFACE_2 = "#313244"
OVERLAY = "#45475a"
TEXT = "#cdd6f4"
SUBTEXT = "#a6adc8"
BLUE = "#89b4fa"
BLUE_HOVER = "#74c7ec"
GREEN = "#a6e3a1"
GREEN_HOVER = "#94e2d5"
ORANGE = "#fab387"
RED = "#f38ba8"
RED_HOVER = "#eba0ac"
YELLOW = "#f9e2af"
LOG_BG = "#181825"

BROWSER_NAMES = ["", "chrome", "firefox", "edge", "brave", "opera", "vivaldi"]

# --------------------------------------------------------------------------
# Translations (English / Tagalog)
# --------------------------------------------------------------------------
STRINGS = {
    "en": {
        "window_title": "PYR8 — Powerhouse Music Loader",
        "subtitle": "Powerhouse Music Loader",
        "lang_button": "🌐 Tagalog",

        "section_links": "Links",
        "url_placeholder": "Enter YouTube URL...",
        "extract_btn": "📋 Extract from Clipboard",

        "section_output": "Output",
        "format_label": "Format:",
        "format_audio": "Audio (M4A)",
        "format_video": "Video (MP4)",
        "choose_folder_btn": "📁 Choose Folder",
        "path_label": "Folder: {path}",

        "advanced_btn": "Advanced Options",
        "choose_cookie_btn": "🍪 Choose Cookie File",
        "cookie_label": "Cookies: {name}",
        "choose_ffmpeg_btn": "🎬 Choose FFmpeg Folder",
        "ffmpeg_label": "FFmpeg: {name}",
        "browser_label": "Browser:",
        "mode_label": "Mode:",
        "mode_desktop": "Desktop",
        "mode_android": "Android",
        "proxy_label": "Proxy:",
        "proxy_placeholder": "http://proxy:port or socks5://proxy:port",

        "download_btn": "⬇  Start High-Speed Fetch",
        "downloading_btn": "Downloading...",

        "status_idle": "Status: Idle",
        "status_starting": "Status: Starting...",
        "status_working": "Status: {status}",
        "status_done": "Status: Complete! 🎧",
        "status_done_errors": "Status: Finished with errors ({success} ok, {failed} failed) ⚠️",
        "status_pasted": "Status: Auto-filled {count} link(s)!",

        "log_section": "Error Log",
        "log_empty": "No errors logged yet.",
        "copy_log_btn": "📋 Copy Full Error Log",

        "credits_btn": "Credits",
        "update_log_btn": "Update Log",
        "disclaimer_btn": "Disclaimer",
        "close_btn": "Close",

        "state_none": "None",

        "dialog_credits": "Credits",
        "dialog_update_log": "Update Log",
        "dialog_disclaimer": "Disclaimer",
        "dialog_folder_title": "Select Download Folder",
        "dialog_cookie_title": "Select Cookie File",
        "dialog_ffmpeg_title": "Select FFmpeg Folder (containing ffmpeg and ffprobe)",

        "credits_missing": "Credits file not found.",
        "credits_error": "Could not load credits file.",
        "update_missing": "Update log file not found.",
        "update_error": "Could not load update log file: {err}",
        "update_header": "PYR8 — Update Log\n=================\n\n",
        "update_entry": "Version {version} — {timestamp}\n",

        "disclaimer_text": (
            "COPYRIGHT DISCLAIMER\n"
            "====================\n\n"
            "This software is a general-purpose media downloading utility.\n"
            "Users are responsible for ensuring they have the necessary rights, permissions, or licenses before downloading any content.\n"
            "The developers do not encourage unauthorized copying or distribution of copyrighted material.\n"
            "Use of this software must comply with applicable laws and third-party platform terms.\n\n"
            "===================="
        ),

        "copied_title": "Copied",
        "copied_msg": "Error log copied to clipboard!",
        "empty_title": "Empty",
        "empty_msg": "Nothing to copy yet.",
        "no_links_title": "No Links",
        "no_links_msg": "No URLs detected in clipboard.",
        "empty_fields_title": "Empty Fields",
        "empty_fields_msg": "Please add at least one link field!",
        "folder_error_title": "Invalid Folder",
        "folder_error_msg": (
            "Could not create or access the download folder:\n{path}\n\n"
            "Choose another folder and try again."
        ),
        "success_title": "Success",
        "success_msg": "All tasks completed successfully!",

        "fetching": "Fetching Target {i}/{total}...",
        "waiting": "Waiting {seconds:.1f}s before Target {i}...",
        "retry": "Retry {retry}/{max_retries} in {seconds:.1f}s...",
        "browser_lock": "Browser lock detected. Consider closing the browser or using a cookie file.",
        "missing_tools": (
            "Missing required tools: {tools}. Install FFmpeg (including ffprobe), "
            "add its bin folder to PATH, or pick the FFmpeg folder under Advanced Options, "
            "then try again before converting to M4A or MP4."
        ),
        "cookie_warning": "Warning: Could not load browser cookies (database may be locked): {err}",
        "unexpected_error": "Unexpected error:\n{err}",
        "ytdlp_missing": "yt-dlp is not installed. Run: pip install -r requirements.txt",
        "format_failed": "Download or format conversion failed; see yt-dlp output for details",

        # --- Tooltips, hints and beginner's guide ---
        "tips_btn": "💡 Tips",
        "dialog_tips": "PYR8 — Tips & Beginner's Guide",
        "tip_lang": "Switch the whole app between English and Tagalog.",
        "tip_url": "Paste a YouTube link here (up to 5 boxes). Playlist links work too!",
        "tip_extract": "Copy one or more links first, then click here to fill the boxes automatically.",
        "tip_format": "Audio (M4A) = music only, smaller and faster. Video (MP4) = picture + sound.",
        "tip_folder": "Where finished files are saved. Click to pick a different folder.",
        "tip_advanced": "Cookies, browser, proxy and FFmpeg settings. Most people can leave this closed.",
        "tip_cookie": "For private or age-restricted videos: pick a Netscape cookies.txt file.",
        "tip_browser": "Use cookies from a signed-in browser. Close the browser first if it is locked.",
        "tip_mode": "Android mode can get around some desktop restrictions; browser cookies are disabled here.",
        "tip_proxy": "Optional proxy server, like http://127.0.0.1:8080. Leave blank if you don't need one.",
        "tip_ffmpeg": "Folder holding ffmpeg.exe and ffprobe.exe. PYR8 usually finds these automatically.",
        "tip_download": "Start fetching every link you entered. Shortcut: Ctrl+Enter.",
        "tip_status": "Live progress and friendly messages while PYR8 works.",
        "tip_log": "Failed downloads are explained here. Click Copy Full Error Log to share them for help.",
        "tip_tips": "Open the beginner's guide, speed tips and quick answers.",
        "tip_credits": "See who built PYR8 and the libraries it uses.",
        "tip_update_log": "See what changed in each version of PYR8.",
        "tip_disclaimer": "Important note about rights and responsible use.",

        "hint_hover": "Hover over any button or field for a quick explanation.",
        "hint_shortcut": "Press Ctrl+Enter to start downloading right away.",
        "hint_clipboard": "Copy several YouTube links, then click Extract from Clipboard.",
        "hint_audio": "Audio (M4A) is smaller and finishes much faster than Video.",
        "hint_language": "Click the 🌐 button anytime to switch English / Tagalog.",
        "hint_advanced": "Advanced Options are optional — PYR8 works out of the box.",
        "hint_help": "New here? Click 💡 Tips for a beginner's guide.",
        "hint_log": "If a link fails, the Error Log explains why — one click copies it.",

        "tips_content": (
            "💡 PYR8 QUICK GUIDE & TIPS\n"
            "==========================\n\n"
            "HOW TO DOWNLOAD (4 EASY STEPS)\n"
            "1. Copy a YouTube link (or several, one per line).\n"
            "2. Paste it into box 1, or click 'Extract from Clipboard'\n"
            "   to fill up to 5 boxes at once.\n"
            "3. Pick Audio (M4A) for music only, or Video (MP4) for\n"
            "   picture + sound.\n"
            "4. Click 'Start High-Speed Fetch' (or press Ctrl+Enter).\n\n"
            "GOOD TO KNOW\n"
            "- Hover your mouse over any button or box to see what it does.\n"
            "- Choose a folder first if you want files somewhere other than\n"
            "  your Downloads folder. The choice is remembered.\n"
            "- Paste a playlist link to download every video in that playlist.\n"
            "- Click the 🌐 button at the top right to switch to Tagalog.\n"
            "- Your folder, language and advanced settings save automatically.\n\n"
            "SPEED TIPS\n"
            "- Audio (M4A) is smaller and much faster than Video (MP4).\n"
            "- PYR8 reuses one connection for all links and stream-copies\n"
            "  MP4 files instead of slowly re-encoding them.\n"
            "- A strong Wi-Fi or wired connection helps most. Skip proxies\n"
            "  and VPNs unless you actually need them.\n"
            "- Leave Advanced Options closed unless a download needs them;\n"
            "  a proxy or browser cookies can slow things down.\n\n"
            "IF SOMETHING GOES WRONG\n"
            "- PYR8 retries failed links automatically.\n"
            "- Private or age-restricted videos: open Advanced Options and\n"
            "  pick a cookie file or your signed-in browser (close it first).\n"
            "- FFmpeg missing? Install it with: winget install Gyan.FFmpeg,\n"
            "  then pick its folder under Advanced Options.\n"
            "- Still stuck? Check the Error Log at the bottom and click\n"
            "  'Copy Full Error Log' to share the exact message.\n\n"
            "SHORTCUTS\n"
            "- Ctrl+Enter : Start download\n"
            "- Esc        : Close a pop-up window"
        ),
    },
    "tl": {
        "window_title": "PYR8 — Mabisang Music Loader",
        "subtitle": "Mabisang Music Loader",
        "lang_button": "🌐 English",

        "section_links": "Mga Link",
        "url_placeholder": "Ilagay ang YouTube URL...",
        "extract_btn": "📋 Kunin mula sa Clipboard",

        "section_output": "Output",
        "format_label": "Format:",
        "format_audio": "Audio (M4A)",
        "format_video": "Video (MP4)",
        "choose_folder_btn": "📁 Piliin ang Folder",
        "path_label": "Folder: {path}",

        "advanced_btn": "Mga Advanced na Option",
        "choose_cookie_btn": "🍪 Piliin ang Cookie File",
        "cookie_label": "Cookies: {name}",
        "choose_ffmpeg_btn": "🎬 Piliin ang Folder ng FFmpeg",
        "ffmpeg_label": "FFmpeg: {name}",
        "browser_label": "Browser:",
        "mode_label": "Mode:",
        "mode_desktop": "Desktop",
        "mode_android": "Android",
        "proxy_label": "Proxy:",
        "proxy_placeholder": "http://proxy:port o socks5://proxy:port",

        "download_btn": "⬇  Simulan ang Mabilis na Download",
        "downloading_btn": "Nagda-download...",

        "status_idle": "Status: Naka-idle",
        "status_starting": "Status: Nagsisimula...",
        "status_working": "Status: {status}",
        "status_done": "Status: Tapos na! 🎧",
        "status_done_errors": "Status: Tapos na pero may error ({success} ok, {failed} bigo) ⚠️",
        "status_pasted": "Status: Na-autofill ang {count} link!",

        "log_section": "Error Log",
        "log_empty": "Wala pang naitalang error.",
        "copy_log_btn": "📋 Kopyahin ang Buong Error Log",

        "credits_btn": "Mga Credit",
        "update_log_btn": "Talaan ng Update",
        "disclaimer_btn": "Paalala",
        "close_btn": "Isara",

        "state_none": "Wala",

        "dialog_credits": "Mga Credit",
        "dialog_update_log": "Talaan ng Update",
        "dialog_disclaimer": "Paalala",
        "dialog_folder_title": "Piliin ang Download Folder",
        "dialog_cookie_title": "Piliin ang Cookie File",
        "dialog_ffmpeg_title": "Piliin ang Folder ng FFmpeg (may ffmpeg at ffprobe)",

        "credits_missing": "Hindi makita ang credits file.",
        "credits_error": "Hindi ma-load ang credits file.",
        "update_missing": "Hindi makita ang update log file.",
        "update_error": "Hindi ma-load ang update log file: {err}",
        "update_header": "PYR8 — Talaan ng Update\n========================\n\n",
        "update_entry": "Bersyon {version} — {timestamp}\n",

        "disclaimer_text": (
            "PAALALA SA COPYRIGHT\n"
            "====================\n\n"
            "Ang software na ito ay pangkalahatang kagamitan sa pag-download ng media.\n"
            "Responsibilidad ng gumagamit na tiyakin na mayroon siyang sapat na karapatan, pahintulot, o lisensya bago mag-download ng anumang nilalaman.\n"
            "Hindi hinihikayat ng mga developer ang hindi awtorisadong pagkopya o pamamahagi ng materyal na may karapatang-ari.\n"
            "Ang paggamit ng software na ito ay dapat sumunod sa mga naaangkop na batas at alituntunin ng mga third-party na platform.\n\n"
            "===================="
        ),

        "copied_title": "Nakopya",
        "copied_msg": "Nakopya ang error log sa clipboard!",
        "empty_title": "Walang Laman",
        "empty_msg": "Wala pang makokopya.",
        "no_links_title": "Walang Link",
        "no_links_msg": "Walang nahanap na URL sa clipboard.",
        "empty_fields_title": "Walang Link",
        "empty_fields_msg": "Maglagay muna ng kahit isang link!",
        "folder_error_title": "Hindi Wastong Folder",
        "folder_error_msg": (
            "Hindi magawa o ma-access ang download folder:\n{path}\n\n"
            "Pumili ng ibang folder at subukan muli."
        ),
        "success_title": "Tagumpay",
        "success_msg": "Matagumpay na natapos ang lahat ng gawain!",

        "fetching": "Kinukuha ang Target {i}/{total}...",
        "waiting": "Naghihintay ng {seconds:.1f}s bago ang Target {i}...",
        "retry": "Ulitin {retry}/{max_retries} sa {seconds:.1f}s...",
        "browser_lock": "Naka-lock ang browser. Isara ang browser o gumamit ng cookie file.",
        "missing_tools": (
            "Kulang ang mga tool na kailangan: {tools}. I-install ang FFmpeg (kasama ang ffprobe), "
            "idagdag ang bin folder nito sa PATH, o piliin ang FFmpeg folder sa Mga Advanced na Option, "
            "pagkatapos ay subukan muling mag-convert sa M4A o MP4."
        ),
        "cookie_warning": "Babala: Hindi ma-load ang browser cookies (posibleng naka-lock ang database): {err}",
        "unexpected_error": "Hindi inaasahang error:\n{err}",
        "ytdlp_missing": "Hindi naka-install ang yt-dlp. Patakbuhin: pip install -r requirements.txt",
        "format_failed": "Bigo ang download o pag-convert ng format; tingnan ang output ng yt-dlp",

        # --- Mga Tooltip, Paalala at Gabay para sa Baguhan ---
        "tips_btn": "💡 Mga Tips",
        "dialog_tips": "PYR8 — Mga Tips at Gabay para sa Baguhan",
        "tip_lang": "Binabago ang buong app sa pagitan ng English at Tagalog.",
        "tip_url": "Ilagay ang YouTube link dito (hanggang 5 kahon). Gumaana rin ang playlist link!",
        "tip_extract": "Kumopya muna ng isa o higit pang link, pagkatapos ay i-click ito para awtomatikong mapuno.",
        "tip_format": "Audio (M4A) = musika lang, mas maliit at mas mabilis. Video (MP4) = larawan + tunog.",
        "tip_folder": "Kung saan ise-save ang mga file. I-click para pumili ng ibang folder.",
        "tip_advanced": "Mga setting para sa cookies, browser, proxy at FFmpeg. Karaniwan hindi ito kailangan.",
        "tip_cookie": "Para sa pribado o may age restriction na video: pumili ng Netscape cookies.txt file.",
        "tip_browser": "Gumamit ng cookies mula sa naka-log-in na browser. Isara muna ang browser kung naka-lock.",
        "tip_mode": "Ang Android mode ay makakalampas sa ilang limitasyon; hindi gagana ang browser cookies dito.",
        "tip_proxy": "Opsyonang proxy server, hal. http://127.0.0.1:8080. Iwanang blangko kung hindi kailangan.",
        "tip_ffmpeg": "Folder na may ffmpeg.exe at ffprobe.exe. Karaniwang nakikita ito ng PYR8 nang awtomatiko.",
        "tip_download": "Simulan ang pag-download ng lahat ng nailagay na link. Shortcut: Ctrl+Enter.",
        "tip_status": "Live na progreso at mensahe habang nagtatrabaho ang PYR8.",
        "tip_log": "Dito lumalabas ang paliwanag ng mga bigong download. I-click ang Copy Full Error Log para ibahagi.",
        "tip_tips": "Buksan ang gabay para sa baguhan, mga tips sa bilis at mabilis na sagot.",
        "tip_credits": "Tingnan ang gumawa ng PYR8 at mga library na ginamit nito.",
        "tip_update_log": "Tingnan ang mga pagbabago sa bawat bersyon ng PYR8.",
        "tip_disclaimer": "Mahalagang paalala tungkol sa karapatan at tamang paggamit.",

        "hint_hover": "I-hover ang mouse sa anumang button o kahon para sa paliwanag.",
        "hint_shortcut": "Pindutin ang Ctrl+Enter para agad magsimulang mag-download.",
        "hint_clipboard": "Kumopya ng ilang YouTube link, pagkatapos ay i-click ang Kunin mula sa Clipboard.",
        "hint_audio": "Ang Audio (M4A) ay mas maliit at mas mabilis matapos kaysa Video.",
        "hint_language": "I-click ang 🌐 button anumang oras para lumipat ng English / Tagalog.",
        "hint_advanced": "Opsyon lang ang Mga Advanced na Option — gumagana agad ang PYR8.",
        "hint_help": "Baguhan ka? I-click ang 💡 Mga Tips para sa gabay.",
        "hint_log": "Kung bigo ang link, ipapaliwanag ng Error Log — isang click lang para kopyahin.",

        "tips_content": (
            "💡 MABILIS NA GABAY AT MGA TIPS SA PYR8\n"
            "=====================================\n\n"
            "PAANO MAG-DOWNLOAD (4 MADALING HAKBANG)\n"
            "1. Kumopya ng YouTube link (o ilan, isang linya bawat isa).\n"
            "2. I-paste sa kahon 1, o i-click ang 'Kunin mula sa Clipboard'\n"
            "   para mapuno ang hanggang 5 kahon nang sabay.\n"
            "3. Piliin ang Audio (M4A) para sa musika lang, o Video (MP4)\n"
            "   para sa larawan + tunog.\n"
            "4. I-click ang 'Simulan ang Mabilis na Download' (o Ctrl+Enter).\n\n"
            "MGA DAPAT MALAMAN\n"
            "- I-hover ang mouse sa anumang button o kahon para malaman kung\n"
            "  ano ang ginagawa nito.\n"
            "- Pumili muna ng folder kung hindi mo gustong mapunta sa Downloads.\n"
            "  Matatandaan ang pinili mo.\n"
            "- I-paste ang playlist link para makuha ang lahat ng video doon.\n"
            "- I-click ang 🌐 sa kanang itaas para lumipat sa English.\n"
            "- Awtomatikong na-save ang folder, wika at advanced settings.\n\n"
            "MGA TIPS PARA SA BILIS\n"
            "- Mas maliit at mas mabilis ang Audio (M4A) kaysa Video (MP4).\n"
            "- Muling ginagamit ng PYR8 ang iisang koneksyon para sa lahat\n"
            "  ng link at nagko-copy ng MP4 nang hindi muling nag-e-encode.\n"
            "- Malakas na Wi-Fi o koneksyong may cable ang pinaka-epektibo.\n"
            "  Iwasan ang proxy at VPN maliban na lang kung kailangan mo.\n"
            "- Hayaang nakasara ang Advanced Options kung hindi kailangan;\n"
            "  ang proxy o browser cookies ay maaaring magpabagal.\n\n"
            "KUNG MAY PROBLEMA\n"
            "- Awtomatikong inuulit ng PYR8 ang mga bigong link.\n"
            "- Pribado o may age restriction? Buksan ang Advanced Options,\n"
            "  pagkatapos ay pumili ng cookie file o ng naka-log-in na browser (isara muna).\n"
            "- Kulang ang FFmpeg? I-install: winget install Gyan.FFmpeg,\n"
            "  pagkatapos ay piliin ang folder nito sa Advanced Options.\n"
            "- Hindi pa rin gumana? Tingnan ang Error Log sa ibaba at i-click\n"
            "  ang 'Kopyahin ang Buong Error Log' para ibahagi ang mensahe.\n\n"
            "MGA SHORTCUT\n"
            "- Ctrl+Enter : Simulan ang download\n"
            "- Esc        : Isara ang pop-up window"
        ),
    },
}

HINT_KEYS = (
    "hint_hover",
    "hint_shortcut",
    "hint_clipboard",
    "hint_audio",
    "hint_language",
    "hint_advanced",
    "hint_help",
    "hint_log",
)


def translate(lang: str, key: str, **params) -> str:
    """Look up a translated string, falling back to English."""
    table = STRINGS.get(lang, STRINGS["en"])
    text = table.get(key, STRINGS["en"].get(key, key))
    return text.format(**params) if params else text


def format_update_log(data, lang: str) -> str:
    """Render update_log.json into human-readable text in the given language."""
    if isinstance(data, list):
        parts = [translate(lang, "update_header")]
        for entry in data:
            parts.append(translate(
                lang, "update_entry",
                version=entry.get("version", "Unknown"),
                timestamp=entry.get("timestamp", "Unknown"),
            ))
            parts.append("-" * 50 + "\n")
            for feature in entry.get("features", []):
                parts.append(f"- {feature}\n")
            parts.append("\n")
        return "".join(parts)
    return json.dumps(data, indent=2, ensure_ascii=False)


# --------------------------------------------------------------------------
# Hover tooltips (lightweight, themed, no focus stealing)
# --------------------------------------------------------------------------
class ToolTip:
    """Show a short, friendly explanation when the pointer rests on a widget."""

    def __init__(self, widget, text: str = "", delay: int = 350,
                 wraplength: int = 270):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.wraplength = wraplength
        self._window = None
        self._label = None
        self._after_id = None
        try:
            widget.bind("<Enter>", self._schedule, add="+")
            widget.bind("<Leave>", self.hide, add="+")
            widget.bind("<ButtonPress>", self.hide, add="+")
            widget.bind("<MouseWheel>", self.hide, add="+")
        except (NotImplementedError, TypeError):
            pass

    def set_text(self, text: str):
        """Update the tip text (used when switching languages)."""
        self.text = text
        if self._window is not None and self._window.winfo_exists():
            self._label.configure(text=text)
            self._position()

    def _schedule(self, event=None):
        self._cancel()
        try:
            self._after_id = self.widget.after(self.delay, self.show)
        except Exception:
            pass

    def _cancel(self):
        if self._after_id:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def show(self):
        self._after_id = None
        if not self.text or not self.widget.winfo_exists():
            return
        if self._window is None or not self._window.winfo_exists():
            win = tk.Toplevel(self.widget)
            win.withdraw()
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            frame = tk.Frame(win, bg=OVERLAY, padx=1, pady=1)
            frame.pack(fill="both", expand=True)
            self._label = tk.Label(
                frame, text=self.text, bg=SURFACE, fg=TEXT,
                font=("Segoe UI", 10), justify="left",
                wraplength=self.wraplength, padx=10, pady=6,
            )
            self._label.pack()
            self._window = win
        else:
            self._label.configure(text=self.text)
        self._position()

    def _position(self):
        win = self._window
        if win is None or not win.winfo_exists():
            return
        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        x = self.widget.winfo_rootx() + (self.widget.winfo_width() - w) // 2
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        screen_w = self.widget.winfo_screenwidth()
        screen_h = self.widget.winfo_screenheight()
        x = max(4, min(x, screen_w - w - 4))
        if y + h > screen_h - 4:
            y = max(4, self.widget.winfo_rooty() - h - 6)
        win.geometry(f"+{x}+{y}")
        win.deiconify()

    def hide(self, event=None):
        self._cancel()
        if self._window is not None:
            try:
                self._window.destroy()
            except Exception:
                pass
            self._window = None
            self._label = None


# --------------------------------------------------------------------------
# Download worker (background thread)
# --------------------------------------------------------------------------
class DownloadWorker:
    """Runs yt-dlp downloads off the UI thread and reports via a queue.

    Queue messages:
        ("progress", current, total, string_key, params_dict)
        ("finished", success_count, failed_count, error_log, error_key, error_params)
    """

    def __init__(self, q, lang, links, export_folder, format_type,
                 cookie_file, browser_name, use_android, proxy_url,
                 ffmpeg_dir=""):
        self.q = q
        self.lang = lang
        self.links = links
        self.export_folder = export_folder
        self.format_type = format_type
        self.cookie_file = cookie_file
        self.browser_name = browser_name
        self.use_android = use_android
        self.proxy_url = proxy_url
        self.ffmpeg_dir = ffmpeg_dir

    def _emit(self, *message):
        self.q.put(message)

    def _tr(self, key: str, **params) -> str:
        return translate(self.lang, key, **params)

    def run(self):
        try:
            self._run()
        except Exception as exc:
            params = {"err": str(exc)}
            self._emit("progress", 0, len(self.links), "unexpected_error", params)
            self._emit("finished", 0, len(self.links), None,
                       "unexpected_error", params)

    def _run(self):
        ffmpeg, ffprobe, tool_dir = find_ffmpeg_tools(self.ffmpeg_dir)
        if not ffmpeg or not ffprobe:
            missing = [name for name, path in (("ffmpeg", ffmpeg), ("ffprobe", ffprobe))
                       if not path]
            params = {"tools": ", ".join(missing)}
            self._emit("progress", 0, len(self.links), "missing_tools", params)
            self._emit("finished", 0, len(self.links), None, "missing_tools", params)
            return

        try:
            import yt_dlp
        except ImportError as exc:
            self._emit("progress", 0, len(self.links), "ytdlp_missing", {"err": str(exc)})
            self._emit("finished", 0, len(self.links), None,
                       "ytdlp_missing", {"err": str(exc)})
            return

        if self.format_type == "audio":
            format_selector = "bestaudio[ext=m4a]/bestaudio[ext=mp3]/bestaudio/best"
        else:  # video — prefer native MP4 (H.264 + AAC) to avoid any re-encoding
            format_selector = (
                "bestvideo[ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/"
                "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
                "best[ext=mp4]/"
                "bestvideo+bestaudio/best"
            )

        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
            "Mozilla/5.0 (Linux; Android 11; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.120 Mobile Safari/537.36",
            "Mozilla/5.0 (Linux; Android 10; Pixel 3) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.120 Mobile Safari/537.36",
            "Mozilla/5.0 (Linux; Android 12; SM-S998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.120 Mobile Safari/537.36",
        ]
        if self.use_android:
            selected_ua = random.choice(user_agents[4:])
        else:
            selected_ua = random.choice(user_agents[:4])

        ydl_opts = {
            "format": format_selector,
            "outtmpl": os.path.join(self.export_folder, "%(title)s [%(id)s].%(ext)s"),
            "noprogress": True,
            "concurrent_fragment_downloads": 8,
            "buffersize": 4 * 1024 * 1024,
            "noplaylist": False,
            "quiet": False,
            "no_warnings": False,
            "extract_flat": False,
            "user_agent": selected_ua,
            "http_headers": {
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Accept-Encoding": "gzip, deflate",
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            },
            "nocheckcertificate": True,
            "geo_bypass": True,
            "no_color": True,
            "fragment_retries": 3,
            "retries": 3,
            "file_access_retries": 3,
            "ffmpeg_location": tool_dir,
        }

        if self.format_type == "audio":
            ydl_opts["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "m4a",
                "preferredquality": "192",
            }]
        else:
            # Prefer merging straight to MP4; MKV is only a fallback for
            # unusual codecs. A stream copy (-c copy) remuxes instantly
            # instead of re-encoding the whole video with libx264.
            ydl_opts["merge_output_format"] = "mp4/mkv"
            ydl_opts["postprocessors"] = [{
                "key": "FFmpegVideoConvertor",
                # yt-dlp's option name is intentionally spelled "preferedformat".
                "preferedformat": "mp4",
            }]
            ydl_opts["postprocessor_args"] = {
                "VideoConvertor+ffmpeg_o": [
                    "-c", "copy", "-movflags", "+faststart",
                ],
            }

        # Browser cookies are unsupported in Android mode.
        if self.browser_name and not self.use_android:
            try:
                ydl_opts["cookiesfrombrowser"] = (self.browser_name,)
            except Exception as exc:
                self._emit("progress", 0, len(self.links),
                           "cookie_warning", {"err": str(exc)})
        elif (self.cookie_file and os.path.exists(self.cookie_file)
              and os.path.getsize(self.cookie_file) > 0 and not self.use_android):
            ydl_opts["cookiefile"] = self.cookie_file

        if self.proxy_url:
            ydl_opts["proxy"] = self.proxy_url

        success_count = 0
        failed_count = 0
        captured_errors = []
        total = len(self.links)

        try:
            # Reuse one yt-dlp session for the whole batch: HTTP connections,
            # cookies and extractors stay warm instead of restarting per link.
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                for i, url in enumerate(self.links, 1):
                    self._emit("progress", i, total, "fetching", {"i": i, "total": total})

                    # Brief pause between links to avoid rate limiting
                    # without keeping the user waiting.
                    if i > 1:
                        delay = random.uniform(0.2, 0.6)
                        self._emit("progress", i, total, "waiting", {"seconds": delay, "i": i})
                        time.sleep(delay)

                    max_retries = 3
                    retry_count = 0
                    last_error = None

                    while retry_count < max_retries:
                        try:
                            # yt-dlp accumulates _download_retcode across
                            # download() calls on the same instance.
                            if hasattr(ydl, "_download_retcode"):
                                ydl._download_retcode = 0
                            # yt-dlp handles videos, direct media and playlists.
                            result = ydl.download([url])
                            if result != 0:
                                raise yt_dlp.utils.DownloadError(
                                    self._tr("format_failed"))
                            success_count += 1
                            break
                        except Exception as exc:
                            last_error = str(exc)
                            lowered = last_error.lower()
                            if "cookie" in lowered or "database" in lowered or "locked" in lowered:
                                self._emit("progress", i, total, "browser_lock", {})
                            retry_count += 1
                            if retry_count < max_retries:
                                backoff = 1.5 ** retry_count + random.uniform(0, 1)
                                self._emit("progress", i, total, "retry", {
                                    "retry": retry_count,
                                    "max_retries": max_retries,
                                    "seconds": backoff,
                                })
                                time.sleep(backoff)
                            else:
                                failed_count += 1
                                captured_errors.append(
                                    f"Target {i} ({url}):\n{last_error}\n{'-' * 30}\n")
        except Exception as exc:
            params = {"err": str(exc)}
            self._emit("progress", 0, total, "unexpected_error", params)
            self._emit("finished", success_count, total - success_count,
                       "".join(captured_errors), "unexpected_error", params)
            return

        self._emit("finished", success_count, failed_count,
                   "".join(captured_errors), None, None)


# --------------------------------------------------------------------------
# Application
# --------------------------------------------------------------------------
class PYR8App(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        super().__init__(fg_color=BG)

        self.q = queue.Queue()
        self._polling = False
        self._poll_id = None
        self._downloading = False
        self._has_errors = False
        self._adv_open = False
        self._format_type = "audio"
        self._status_key = "status_idle"
        self._status_params = {}
        self._status_color = SUBTEXT
        self._log_key = None
        self._log_params = {}
        self._log_raw = ""
        self._tooltips = []
        self._tip_index = 0
        self._tip_id = None

        self._load_config()
        self._build_ui()
        self.create_default_files()
        self.apply_language()
        self._configure_window()

    # ---------------- configuration / files ----------------

    def _load_config(self):
        cfg = {}
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
            except Exception:
                cfg = {}

        default_folder = _default_download_folder()
        folder = cfg.get("folder") or default_folder
        if not os.path.isdir(folder):
            folder = default_folder
        self.export_folder = folder
        self.cookie_file = cfg.get("cookie_file", "")
        browser = cfg.get("browser_name", "")
        self.browser_name = browser if browser in BROWSER_NAMES else ""
        self.use_android = bool(cfg.get("use_android", False))
        self.proxy_url = cfg.get("proxy_url", "")
        self.ffmpeg_dir = cfg.get("ffmpeg_dir", "")
        lang = cfg.get("language", "en")
        self.lang = lang if lang in STRINGS else "en"

    def save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "folder": self.export_folder,
                    "cookie_file": self.cookie_file,
                    "browser_name": self.browser_name,
                    "use_android": self.use_android,
                    "proxy_url": self.proxy_url,
                    "ffmpeg_dir": self.ffmpeg_dir,
                    "language": self.lang,
                }, f, indent=2)
        except OSError:
            pass

    def create_default_files(self):
        """Create default credits and update log files if they don't exist."""
        if not os.path.exists(CREDITS_FILE):
            default_credits = (
                "PYR8 — Powerhouse Music Loader Credits\n"
                "======================================\n\n"
                "Developer: SBeppiB\n"
                f"Version: {VERSION}\n\n"
                "Special Thanks:\n"
                "- yt-dlp team for the excellent YouTube downloader library\n"
                "- CustomTkinter (Tom Schimansky) for the modern tkinter widgets\n"
                "- tkinter, part of the Python standard library\n\n"
                "License: [Your License]\n"
            )
            try:
                with open(CREDITS_FILE, "w", encoding="utf-8") as f:
                    f.write(default_credits)
            except OSError:
                pass

        if not os.path.exists(UPDATE_LOG_FILE):
            default_update_log = [
                {
                    "timestamp": "2026-07-08T00:00:00.000000",
                    "version": "1.0.0",
                    "features": [
                        "Initial release of PYR8",
                        "Bulk YouTube audio download functionality",
                        "Clipboard auto-detection for URLs",
                        "Android-optimized download paths",
                        "Error logging and reporting",
                        "Credits and disclaimer system",
                        "Version tracking with JSON update log",
                    ],
                },
                {
                    "timestamp": "2026-12-23T00:00:00.000000",
                    "version": VERSION,
                    "features": [
                        "Modern CustomTkinter desktop interface",
                        "English / Tagalog language toggle",
                        "Collapsible Advanced Options section",
                        "Live progress bar and status feedback",
                        "Settings stored safely in %APPDATA%\\PYR8",
                        "Windowed launcher (PYR8.pyw) and app icon",
                        "Faster startup with lazy yt-dlp loading",
                    ],
                },
                {
                    "timestamp": "2026-12-24T00:00:00.000000",
                    "version": VERSION,
                    "features": [
                        "Much faster downloads: stream-copy MP4 instead of re-encoding",
                        "Reused download connection, larger buffers and shorter waits",
                        "Hover tooltips on every control (English / Tagalog)",
                        "Built-in Tips & Beginner's Guide plus rotating quick hints",
                    ],
                },
            ]
            try:
                with open(UPDATE_LOG_FILE, "w", encoding="utf-8") as f:
                    json.dump(default_update_log, f, indent=2)
            except OSError:
                pass

    # ---------------- window chrome ----------------

    def _configure_window(self):
        self.minsize(420, 600)
        self._center_window(480, min(880, self.winfo_screenheight() - 120))
        self.bind("<Control-Return>", lambda e: self.start_download())
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        if os.path.isfile(ICON_PATH):
            self.after(200, self._apply_icon)
        self._rotate_tip()

    def _apply_icon(self):
        try:
            self.iconbitmap(ICON_PATH)
        except Exception:
            pass

    def _center_window(self, width, height):
        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2 - 20)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _on_close(self):
        self._polling = False
        for timer in (self._poll_id, self._tip_id):
            try:
                if timer:
                    self.after_cancel(timer)
            except Exception:
                pass
        for tip, _, _ in self._tooltips:
            tip.hide()
        self.destroy()

    def report_callback_exception(self, exc, val, tb):
        """Surface unexpected UI errors even under pythonw (no console)."""
        try:
            messagebox.showerror("PYR8 Error", str(val), parent=self)
        except Exception:
            pass

    # ---------------- UI ----------------

    def _tooltip(self, widget, key: str, **params):
        """Attach a translatable hover tooltip to a widget."""
        tip = ToolTip(widget)
        self._tooltips.append((tip, key, params))
        return tip

    def _build_ui(self):
        F = {
            "title": ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            "subtitle": ctk.CTkFont(family="Segoe UI", size=12),
            "section": ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            "body": ctk.CTkFont(family="Segoe UI", size=13),
            "small": ctk.CTkFont(family="Segoe UI", size=11),
            "small_bold": ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            "button": ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            "download": ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            "mono": ctk.CTkFont(family="Consolas", size=11),
        }
        self._fonts = F

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_fg_color=BG,
            scrollbar_button_color="#181825",
            scrollbar_button_hover_color=OVERLAY,
        )
        self.scroll.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

        # ---- Header -------------------------------------------------
        header = ctk.CTkFrame(self.scroll, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(0, 6))
        header.grid_columnconfigure(0, weight=1)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(title_box, text="PYR8", font=F["title"],
                     text_color=GREEN).pack(anchor="w")
        self.subtitle_label = ctk.CTkLabel(title_box, text="", font=F["subtitle"],
                                           text_color=SUBTEXT)
        self.subtitle_label.pack(anchor="w")

        self.lang_btn = ctk.CTkButton(
            header, text="", width=118, height=34, corner_radius=17,
            font=F["small_bold"], fg_color=SURFACE_2, hover_color=OVERLAY,
            text_color=BLUE, command=self.toggle_language,
        )
        self.lang_btn.grid(row=0, column=1, sticky="e")

        # ---- Links card --------------------------------------------
        links_card = ctk.CTkFrame(self.scroll, fg_color=SURFACE, corner_radius=14)
        links_card.pack(fill="x", padx=10, pady=(0, 8))

        self.links_title = ctk.CTkLabel(links_card, text="", font=F["section"],
                                        text_color=BLUE)
        self.links_title.pack(anchor="w", padx=14, pady=(8, 2))

        self.url_entries = []
        for i in range(5):
            row = ctk.CTkFrame(links_card, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=2)
            ctk.CTkLabel(row, text=f"{i + 1}", width=18, font=F["small_bold"],
                         text_color=BLUE).pack(side="left", padx=(0, 6))
            entry = ctk.CTkEntry(
                row, height=30, corner_radius=8, font=F["body"],
                fg_color=SURFACE_2, border_color=OVERLAY, border_width=1,
                text_color=TEXT, placeholder_text_color="#6c7086",
            )
            entry.pack(side="left", fill="x", expand=True)
            self.url_entries.append(entry)

        self.extract_btn = ctk.CTkButton(
            links_card, text="", height=32, corner_radius=8, font=F["button"],
            fg_color=SURFACE_2, hover_color=OVERLAY, text_color=TEXT,
            command=self.extract_from_clipboard,
        )
        self.extract_btn.pack(fill="x", padx=14, pady=(6, 10))

        # ---- Output card -------------------------------------------
        output_card = ctk.CTkFrame(self.scroll, fg_color=SURFACE, corner_radius=14)
        output_card.pack(fill="x", padx=10, pady=(0, 8))

        self.output_title = ctk.CTkLabel(output_card, text="", font=F["section"],
                                         text_color=BLUE)
        self.output_title.pack(anchor="w", padx=14, pady=(8, 2))

        fmt_row = ctk.CTkFrame(output_card, fg_color="transparent")
        self.fmt_row = fmt_row
        fmt_row.pack(fill="x", padx=14, pady=2)
        self.format_label = ctk.CTkLabel(fmt_row, text="", font=F["body"],
                                         text_color=TEXT, width=64, anchor="w")
        self.format_label.pack(side="left")
        self.format_seg = ctk.CTkSegmentedButton(
            fmt_row, values=[], height=32, font=F["body"],
            fg_color=SURFACE_2, selected_color="#585b70",
            selected_hover_color="#6c7086", unselected_color=SURFACE_2,
            unselected_hover_color=OVERLAY, text_color=TEXT,
            command=self._on_format_change,
        )
        self.format_seg.pack(side="left", fill="x", expand=True)

        folder_row = ctk.CTkFrame(output_card, fg_color="transparent")
        folder_row.pack(fill="x", padx=14, pady=(4, 0))
        self.folder_btn = ctk.CTkButton(
            folder_row, text="", height=30, corner_radius=8, font=F["button"],
            fg_color=BLUE, hover_color=BLUE_HOVER, text_color=BG,
            command=self.choose_folder,
        )
        self.folder_btn.pack(side="left")

        self.folder_label = ctk.CTkLabel(
            output_card, text="", font=F["small"], text_color=SUBTEXT,
            anchor="w", justify="left", wraplength=390,
        )
        self.folder_label.pack(fill="x", padx=16, pady=(2, 2))

        self.adv_btn = ctk.CTkButton(
            output_card, text="", anchor="w", height=28, corner_radius=8,
            font=F["small_bold"], fg_color="transparent", hover_color=SURFACE_2,
            text_color=BLUE, command=self.toggle_advanced,
        )
        self.adv_btn.pack(fill="x", padx=10, pady=(0, 4))

        self.adv_body = ctk.CTkFrame(output_card, fg_color="transparent")

        self.cookie_btn = ctk.CTkButton(
            self.adv_body, text="", height=32, corner_radius=8, font=F["button"],
            fg_color=RED, hover_color=RED_HOVER, text_color=BG,
            command=self.choose_cookie_file,
        )
        self.cookie_btn.pack(fill="x", pady=(2, 2))
        self.cookie_label = ctk.CTkLabel(self.adv_body, text="", font=F["small"],
                                         text_color=SUBTEXT, anchor="w")
        self.cookie_label.pack(fill="x", pady=(0, 6))

        browser_row = ctk.CTkFrame(self.adv_body, fg_color="transparent")
        browser_row.pack(fill="x", pady=4)
        self.browser_label_w = ctk.CTkLabel(browser_row, text="", width=70,
                                            anchor="w", font=F["body"], text_color=TEXT)
        self.browser_label_w.pack(side="left")
        self.browser_combo = ctk.CTkComboBox(
            browser_row, values=[], state="readonly", height=32, font=F["body"],
            fg_color=SURFACE_2, border_color=OVERLAY, border_width=1,
            button_color=SURFACE_2, button_hover_color=OVERLAY,
            dropdown_fg_color=SURFACE, dropdown_hover_color=OVERLAY,
            dropdown_text_color=TEXT, text_color=TEXT, dropdown_font=F["body"],
            command=self._on_browser_change,
        )
        self.browser_combo.pack(side="left", fill="x", expand=True)

        mode_row = ctk.CTkFrame(self.adv_body, fg_color="transparent")
        self.mode_row = mode_row
        mode_row.pack(fill="x", pady=4)
        self.mode_label_w = ctk.CTkLabel(mode_row, text="", width=70,
                                         anchor="w", font=F["body"], text_color=TEXT)
        self.mode_label_w.pack(side="left")
        self.mode_seg = ctk.CTkSegmentedButton(
            mode_row, values=[], height=32, font=F["body"],
            fg_color=SURFACE_2, selected_color="#585b70",
            selected_hover_color="#6c7086", unselected_color=SURFACE_2,
            unselected_hover_color=OVERLAY, text_color=TEXT,
            command=self._on_mode_change,
        )
        self.mode_seg.pack(side="left", fill="x", expand=True)

        proxy_row = ctk.CTkFrame(self.adv_body, fg_color="transparent")
        proxy_row.pack(fill="x", pady=4)
        self.proxy_label_w = ctk.CTkLabel(proxy_row, text="", width=70,
                                          anchor="w", font=F["body"], text_color=TEXT)
        self.proxy_label_w.pack(side="left")
        self.proxy_entry = ctk.CTkEntry(
            proxy_row, height=32, corner_radius=8, font=F["body"],
            fg_color=SURFACE_2, border_color=OVERLAY, border_width=1,
            text_color=TEXT, placeholder_text_color="#6c7086",
        )
        self.proxy_entry.pack(side="left", fill="x", expand=True)
        self.proxy_entry.insert(0, self.proxy_url)
        self.proxy_entry.bind("<FocusOut>", self._on_proxy_commit)
        self.proxy_entry.bind("<Return>", self._on_proxy_commit)

        self.ffmpeg_btn = ctk.CTkButton(
            self.adv_body, text="", height=32, corner_radius=8, font=F["button"],
            fg_color=SURFACE_2, hover_color=OVERLAY, text_color=TEXT,
            command=self.choose_ffmpeg_dir,
        )
        self.ffmpeg_btn.pack(fill="x", pady=(8, 2))
        self.ffmpeg_label = ctk.CTkLabel(
            self.adv_body, text="", font=F["small"], text_color=SUBTEXT,
            anchor="w", justify="left", wraplength=390,
        )
        self.ffmpeg_label.pack(fill="x", pady=(0, 2))

        # ---- Primary action ----------------------------------------
        self.download_btn = ctk.CTkButton(
            self.scroll, text="", height=44, corner_radius=12,
            font=F["download"], fg_color=GREEN, hover_color=GREEN_HOVER,
            text_color=BG, command=self.start_download,
        )
        self.download_btn.pack(fill="x", padx=10, pady=(2, 6))

        self.progress = ctk.CTkProgressBar(
            self.scroll, height=8, corner_radius=4,
            fg_color=SURFACE_2, progress_color=GREEN,
        )
        self.progress.pack(fill="x", padx=14, pady=(0, 6))
        self.progress.set(0)

        self.status_label = ctk.CTkLabel(self.scroll, text="", font=F["small"],
                                         text_color=SUBTEXT)
        self.status_label.pack(pady=(0, 6))

        # ---- Error log ---------------------------------------------
        log_card = ctk.CTkFrame(self.scroll, fg_color=SURFACE, corner_radius=14)
        log_card.pack(fill="x", padx=10, pady=(0, 8))

        log_head = ctk.CTkFrame(log_card, fg_color="transparent")
        log_head.pack(fill="x", padx=14, pady=(6, 2))
        self.log_title = ctk.CTkLabel(log_head, text="", font=F["section"],
                                      text_color=RED)
        self.log_title.pack(side="left")
        self.copy_log_btn = ctk.CTkButton(
            log_head, text="", height=28, width=170, corner_radius=8,
            font=F["small_bold"], fg_color=SURFACE_2, hover_color=OVERLAY,
            text_color=RED, command=self.copy_error_log,
        )
        self.copy_log_btn.pack(side="right")

        self.log_textbox = ctk.CTkTextbox(
            log_card, height=76, corner_radius=10, font=F["mono"],
            fg_color=LOG_BG, text_color=SUBTEXT, wrap="word",
            scrollbar_button_color=SURFACE_2,
            scrollbar_button_hover_color=OVERLAY,
        )
        self.log_textbox.pack(fill="x", padx=10, pady=(0, 8))
        self.log_textbox.configure(state="disabled")

        # ---- Rotating quick hint ------------------------------------
        self.tip_label = ctk.CTkLabel(
            self.scroll, text="", font=F["small"], text_color=YELLOW,
            anchor="w", justify="left", wraplength=440,
        )
        self.tip_label.pack(fill="x", padx=14, pady=(0, 6))

        # ---- Footer -------------------------------------------------
        footer = ctk.CTkFrame(self.scroll, fg_color="transparent")
        footer.pack(fill="x", padx=10, pady=(0, 6))
        self.tips_btn = ctk.CTkButton(
            footer, text="", height=30, corner_radius=8, font=F["small_bold"],
            fg_color="transparent", hover_color=SURFACE_2, text_color=YELLOW,
            command=self.show_tips,
        )
        self.tips_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.credits_btn = ctk.CTkButton(
            footer, text="", height=30, corner_radius=8, font=F["small_bold"],
            fg_color="transparent", hover_color=SURFACE_2, text_color=SUBTEXT,
            command=self.show_credits,
        )
        self.credits_btn.pack(side="left", fill="x", expand=True, padx=4)
        self.update_log_btn = ctk.CTkButton(
            footer, text="", height=30, corner_radius=8, font=F["small_bold"],
            fg_color="transparent", hover_color=SURFACE_2, text_color=SUBTEXT,
            command=self.show_update_log,
        )
        self.update_log_btn.pack(side="left", fill="x", expand=True, padx=4)
        self.disclaimer_btn = ctk.CTkButton(
            footer, text="", height=30, corner_radius=8, font=F["small_bold"],
            fg_color="transparent", hover_color=SURFACE_2, text_color=RED,
            command=self.show_disclaimer,
        )
        self.disclaimer_btn.pack(side="left", fill="x", expand=True, padx=(4, 0))

        # ---- Hover tooltips -----------------------------------------
        self._tooltip(self.lang_btn, "tip_lang")
        for entry in self.url_entries:
            self._tooltip(entry, "tip_url")
        self._tooltip(self.extract_btn, "tip_extract")
        self._tooltip(self.fmt_row, "tip_format")
        self._tooltip(self.folder_btn, "tip_folder")
        self._tooltip(self.folder_label, "tip_folder")
        self._tooltip(self.adv_btn, "tip_advanced")
        self._tooltip(self.cookie_btn, "tip_cookie")
        self._tooltip(self.browser_combo, "tip_browser")
        self._tooltip(self.mode_row, "tip_mode")
        self._tooltip(self.proxy_entry, "tip_proxy")
        self._tooltip(self.ffmpeg_btn, "tip_ffmpeg")
        self._tooltip(self.download_btn, "tip_download")
        self._tooltip(self.status_label, "tip_status")
        self._tooltip(self.copy_log_btn, "tip_log")
        self._tooltip(self.log_textbox, "tip_log")
        self._tooltip(self.tips_btn, "tip_tips")
        self._tooltip(self.credits_btn, "tip_credits")
        self._tooltip(self.update_log_btn, "tip_update_log")
        self._tooltip(self.disclaimer_btn, "tip_disclaimer")

    # ---------------- i18n ----------------

    def t(self, key: str, **params) -> str:
        return translate(self.lang, key, **params)

    def toggle_language(self):
        self.lang = "tl" if self.lang == "en" else "en"
        self.save_config()
        self.apply_language()

    def apply_language(self):
        self.title(f"{self.t('window_title')} {VERSION}")
        self.subtitle_label.configure(text=self.t("subtitle"))
        self.lang_btn.configure(text=self.t("lang_button"))
        self.links_title.configure(text=self.t("section_links"))
        for entry in self.url_entries:
            entry.configure(placeholder_text=self.t("url_placeholder"))
        self.extract_btn.configure(text=self.t("extract_btn"))
        self.output_title.configure(text=self.t("section_output"))
        self.format_label.configure(text=self.t("format_label"))
        self._refresh_format_seg()
        self.folder_btn.configure(text=self.t("choose_folder_btn"))
        self._refresh_adv_button()
        self.cookie_btn.configure(text=self.t("choose_cookie_btn"))
        self.browser_label_w.configure(text=self.t("browser_label"))
        self._refresh_browser_combo()
        self.mode_label_w.configure(text=self.t("mode_label"))
        self._refresh_mode_seg()
        self.proxy_label_w.configure(text=self.t("proxy_label"))
        self.proxy_entry.configure(placeholder_text=self.t("proxy_placeholder"))
        self.ffmpeg_btn.configure(text=self.t("choose_ffmpeg_btn"))
        self.log_title.configure(text=self.t("log_section"))
        self.copy_log_btn.configure(text=self.t("copy_log_btn"))
        self.tips_btn.configure(text=self.t("tips_btn"))
        self.credits_btn.configure(text=self.t("credits_btn"))
        self.update_log_btn.configure(text=self.t("update_log_btn"))
        self.disclaimer_btn.configure(text=self.t("disclaimer_btn"))
        for tip, tip_key, tip_params in self._tooltips:
            tip.set_text(self.t(tip_key, **tip_params))
        self._render_tip()
        self.refresh_info_labels()
        self._refresh_download_btn()
        self._render_status()
        if not self._downloading:
            self._render_log()

    def _render_tip(self):
        key = HINT_KEYS[self._tip_index % len(HINT_KEYS)]
        self.tip_label.configure(text=f"💡 {self.t(key)}")

    def _rotate_tip(self):
        self._tip_id = None
        if not self.winfo_exists():
            return
        self._tip_index = (self._tip_index + 1) % len(HINT_KEYS)
        self._render_tip()
        self._tip_id = self.after(9000, self._rotate_tip)

    def refresh_info_labels(self):
        self.folder_label.configure(text=self.t("path_label", path=self.export_folder))
        cookie_name = (os.path.basename(self.cookie_file) if self.cookie_file
                       else self.t("state_none"))
        self.cookie_label.configure(text=self.t("cookie_label", name=cookie_name))
        if self.ffmpeg_dir and os.path.isdir(self.ffmpeg_dir):
            ffmpeg_name = self.ffmpeg_dir
        else:
            _, _, tool_dir = find_ffmpeg_tools(self.ffmpeg_dir)
            ffmpeg_name = tool_dir or self.t("state_none")
        self.ffmpeg_label.configure(text=self.t("ffmpeg_label", name=ffmpeg_name))

    # ---------------- widget state helpers ----------------

    def _refresh_download_btn(self):
        text = self.t("downloading_btn") if self._downloading else self.t("download_btn")
        self.download_btn.configure(
            text=text, state="disabled" if self._downloading else "normal")

    def _refresh_adv_button(self):
        marker = "▾" if self._adv_open else "▸"
        self.adv_btn.configure(text=f"{marker}  {self.t('advanced_btn')}")

    def _refresh_format_seg(self):
        self.format_seg.configure(
            values=[self.t("format_audio"), self.t("format_video")])
        self.format_seg.set(self.t("format_audio")
                            if self._format_type == "audio"
                            else self.t("format_video"))

    def _refresh_mode_seg(self):
        self.mode_seg.configure(values=[self.t("mode_desktop"), self.t("mode_android")])
        self.mode_seg.set(self.t("mode_android") if self.use_android
                          else self.t("mode_desktop"))

    def _browser_values(self):
        return [self.t("state_none")] + [name.capitalize() for name in BROWSER_NAMES if name]

    def _browser_index(self):
        try:
            return BROWSER_NAMES.index(self.browser_name)
        except ValueError:
            return 0

    def _refresh_browser_combo(self):
        values = self._browser_values()
        self.browser_combo.configure(values=values)
        self.browser_combo.set(values[self._browser_index()])

    def _set_status(self, color: str, key: str, **params):
        self._status_color = color
        self._status_key = key
        self._status_params = params
        self._render_status()

    def _render_status(self):
        self.status_label.configure(
            text=self.t(self._status_key, **self._status_params),
            text_color=self._status_color)

    def _set_log(self, text: str, error: bool = False):
        self.log_textbox.configure(state="normal", text_color=RED if error else SUBTEXT)
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.insert("1.0", text)
        self.log_textbox.configure(state="disabled")

    def _render_log(self):
        """Draw the error log in the current language."""
        if self._log_key:
            self._set_log(self.t(self._log_key, **self._log_params), error=True)
        elif self._log_raw:
            self._set_log(self._log_raw, error=True)
        else:
            self._set_log(self.t("log_empty"), error=False)

    # ---------------- option handlers ----------------

    def _on_format_change(self, choice: str):
        self._format_type = "audio" if choice == self.t("format_audio") else "video"

    def _on_mode_change(self, choice: str):
        self.use_android = (choice == self.t("mode_android"))
        self.save_config()

    def _on_browser_change(self, choice: str):
        values = self._browser_values()
        try:
            index = values.index(choice)
        except ValueError:
            index = 0
        browser = BROWSER_NAMES[index]
        if browser != self.browser_name:
            self.browser_name = browser
            if browser:
                self.cookie_file = ""  # cookie file and browser are exclusive
            self.save_config()
            self.refresh_info_labels()

    def _on_proxy_commit(self, event=None):
        proxy = self.proxy_entry.get().strip()
        if proxy != self.proxy_url:
            self.proxy_url = proxy
            self.save_config()

    def toggle_advanced(self):
        self._adv_open = not self._adv_open
        if self._adv_open:
            self.adv_body.pack(fill="x", padx=14, pady=(0, 12))
        else:
            self.adv_body.pack_forget()
        self._refresh_adv_button()

    # ---------------- actions ----------------

    def choose_folder(self):
        initial = self.export_folder if os.path.isdir(self.export_folder) else None
        chosen = filedialog.askdirectory(
            parent=self, title=self.t("dialog_folder_title"), initialdir=initial)
        if chosen:
            self.export_folder = os.path.normpath(chosen)
            self.save_config()
            self.refresh_info_labels()

    def choose_cookie_file(self):
        chosen = filedialog.askopenfilename(
            parent=self, title=self.t("dialog_cookie_title"),
            filetypes=[("Cookie Files", "*.txt"), ("All Files", "*")])
        if chosen:
            self.cookie_file = chosen
            self.browser_name = ""
            self.save_config()
            self.refresh_info_labels()
            self._refresh_browser_combo()

    def choose_ffmpeg_dir(self):
        initial = self.ffmpeg_dir if os.path.isdir(self.ffmpeg_dir) else None
        chosen = filedialog.askdirectory(
            parent=self, title=self.t("dialog_ffmpeg_title"), initialdir=initial)
        if chosen:
            self.ffmpeg_dir = os.path.normpath(chosen)
            self.save_config()
            self.refresh_info_labels()

    def extract_from_clipboard(self):
        try:
            content = self.clipboard_get()
        except Exception:
            content = ""
        found = [line.strip() for line in content.split()
                 if line.strip().startswith("http")]
        if not found:
            messagebox.showinfo(self.t("no_links_title"), self.t("no_links_msg"),
                                parent=self)
            return
        for entry in self.url_entries:
            entry.delete(0, "end")
        for idx, link in enumerate(found[:5]):
            self.url_entries[idx].insert(0, link)
        self._set_status(GREEN, "status_pasted", count=min(len(found), 5))

    def copy_error_log(self):
        content = self.log_textbox.get("1.0", "end").strip()
        if self._has_errors and content:
            self.clipboard_clear()
            self.clipboard_append(content)
            messagebox.showinfo(self.t("copied_title"), self.t("copied_msg"),
                                parent=self)
        else:
            messagebox.showinfo(self.t("empty_title"), self.t("empty_msg"),
                                parent=self)

    def start_download(self):
        if self._downloading:
            return
        links = [entry.get().strip() for entry in self.url_entries
                 if entry.get().strip()]
        if not links:
            messagebox.showwarning(self.t("empty_fields_title"),
                                   self.t("empty_fields_msg"), parent=self)
            return

        self._on_proxy_commit()
        try:
            os.makedirs(self.export_folder, exist_ok=True)
        except OSError:
            messagebox.showerror(
                self.t("folder_error_title"),
                self.t("folder_error_msg", path=self.export_folder),
                parent=self,
            )
            return

        self._downloading = True
        self._has_errors = False
        self._log_key = None
        self._log_params = {}
        self._log_raw = ""
        self._refresh_download_btn()
        self.progress.set(0)
        self._set_log("")
        self._set_status(ORANGE, "status_starting")

        worker = DownloadWorker(
            self.q, self.lang, links, self.export_folder, self._format_type,
            self.cookie_file, self.browser_name, self.use_android, self.proxy_url,
            self.ffmpeg_dir)
        threading.Thread(target=worker.run, daemon=True).start()

        self._polling = True
        self._poll_id = self.after(80, self.poll_queue)

    # ---------------- worker queue ----------------

    def poll_queue(self):
        self._poll_id = None
        if not self._polling:
            return

        latest_progress = None
        finished_msg = None
        try:
            while True:
                msg = self.q.get_nowait()
                if msg[0] == "progress":
                    latest_progress = msg
                elif msg[0] == "finished":
                    finished_msg = msg
        except queue.Empty:
            pass

        if latest_progress is not None:
            self._handle_progress(latest_progress)

        if finished_msg is not None:
            self._polling = False
            self._handle_finished(finished_msg)
            return

        self._poll_id = self.after(80, self.poll_queue)

    def _handle_progress(self, msg):
        _, current, total, key, params = msg
        text = self.t(key, **params)
        self._set_status(ORANGE, "status_working", status=text)
        if total:
            done = max(0, current - 1)
            self.progress.set(max(0.0, min(1.0, done / total)))

    def _handle_finished(self, msg):
        _, success, failed, error_log, error_key, error_params = msg
        self._downloading = False
        self._refresh_download_btn()
        self.progress.set(1.0)

        if failed == 0 and not error_key:
            self._set_status(GREEN, "status_done")
            messagebox.showinfo(self.t("success_title"), self.t("success_msg"),
                                parent=self)
            for entry in self.url_entries:
                entry.delete(0, "end")
            self._render_log()
        else:
            self._set_status(YELLOW, "status_done_errors",
                             success=success, failed=failed)
            self._has_errors = True
            self._log_key = error_key
            self._log_params = error_params or {}
            self._log_raw = (error_log or "") if not error_key else ""
            self._render_log()

    # ---------------- dialogs ----------------

    def _show_text_dialog(self, title: str, content: str, font=None,
                          size=(560, 440)):
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.configure(fg_color=BG)
        dialog.minsize(420, 320)
        dialog.transient(self)

        textbox = ctk.CTkTextbox(
            dialog, font=font or self._fonts["mono"], fg_color=SURFACE, text_color=TEXT,
            corner_radius=10, wrap="word",
            scrollbar_button_color=SURFACE_2,
            scrollbar_button_hover_color=OVERLAY,
        )
        textbox.pack(fill="both", expand=True, padx=14, pady=(14, 8))
        textbox.insert("1.0", content)
        textbox.configure(state="disabled")
        if os.path.isfile(ICON_PATH):
            try:
                dialog.iconbitmap(ICON_PATH)
            except Exception:
                pass

        ctk.CTkButton(
            dialog, text=self.t("close_btn"), width=120, height=34, corner_radius=8,
            font=self._fonts["button"], fg_color=SURFACE_2, hover_color=OVERLAY,
            text_color=TEXT, command=dialog.destroy,
        ).pack(pady=(0, 14))

        self.update_idletasks()
        width, height = size
        x = self.winfo_rootx() + max(0, (self.winfo_width() - width) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - height) // 2)
        dialog.geometry(f"{width}x{height}+{x}+{y}")
        dialog.bind("<Escape>", lambda e: dialog.destroy())
        dialog.wait_visibility()
        dialog.grab_set()
        self.wait_window(dialog)

    def show_credits(self):
        content = self.t("credits_missing")
        if os.path.exists(CREDITS_FILE):
            try:
                with open(CREDITS_FILE, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception:
                content = self.t("credits_error")
        self._show_text_dialog(self.t("dialog_credits"), content)

    def show_update_log(self):
        content = self.t("update_missing")
        if os.path.exists(UPDATE_LOG_FILE):
            try:
                with open(UPDATE_LOG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                content = format_update_log(data, self.lang)
            except Exception as exc:
                content = self.t("update_error", err=str(exc))
        self._show_text_dialog(self.t("dialog_update_log"), content)

    def show_disclaimer(self):
        messagebox.showwarning(self.t("dialog_disclaimer"),
                               self.t("disclaimer_text"), parent=self)

    def show_tips(self):
        self._show_text_dialog(
            self.t("dialog_tips"), self.t("tips_content"),
            font=self._fonts["body"], size=(620, 540),
        )


def _set_windows_app_id():
    """Group the taskbar button under PYR8 and use its own icon."""
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass


def main():
    _set_windows_app_id()
    refresh_windows_path()
    migrate_legacy_files()
    app = PYR8App()
    app.mainloop()


if __name__ == "__main__":
    main()
