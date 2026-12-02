@echo off
chcp 936 >nul
cd /d "%~dp0.."
echo 运行城市地图验收：进图、状态检查、天气脚本校验，并自动关闭游戏
echo.
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0p3_city_status.ps1"
echo.
echo 脚本结束，游戏已尝试自动关闭。
pause