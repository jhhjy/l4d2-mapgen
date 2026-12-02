@echo off
rem Reality-coordinate to L4D2 map generator - GUI launcher (ASCII only).
rem All Chinese UI text is drawn by the PowerShell WinForms script.
title Reality Coords to L4D2 Map
cd /d "%~dp0"
rem Reject archived copies: the desktop shortcut must always point to the live workspace.
echo %~dp0 | findstr /I /C:"L4D2_Archive" >nul
if not errorlevel 1 (
  echo ERROR: This launcher is inside L4D2_Archive. Use the desktop shortcut or the live workspace copy.
  pause
  exit /b 1
)
start "" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tool\mapgen-gui.ps1"
exit /b 0
