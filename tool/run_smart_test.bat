@echo off
chcp 936 >nul
cd /d "%~dp0.."
echo 运行智能测试脚本：自动进图、移动、避障、结算，并自动关闭游戏
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0play_maze_smart.ps1"
echo.
echo 脚本结束，游戏已尝试自动关闭。
pause