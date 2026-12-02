@echo off
rem Same as the GUI launcher; kept so the older name still works.
rem (ASCII only - Chinese text is rendered by the PowerShell script.)
title Reality Coords to L4D2 Map
cd /d "%~dp0"
start "" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tool\mapgen-gui.ps1"
exit /b 0
