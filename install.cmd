@echo off
rem Double-click installer for PYR8 on Windows.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
if /i not "%PYR8_NOPAUSE%"=="1" pause
