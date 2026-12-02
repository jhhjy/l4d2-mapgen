@echo off
rem Detached launcher for the agent-workspace desktop update (scheduled task action).
"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\desktop-update-0.2.1-rc.3.ps1"
