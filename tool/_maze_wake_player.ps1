# -*- coding: utf-8 -*-
# 用途：进图后激活 L4D2 窗口、点一下鼠标、按一下 Enter，让玩家真正 spawn。
# 背景：实测发现玩家一直卡在 state=spawning，getpos 三条全 0，+setpos 也推不动。
#       对照老脚本 play_maze_probe.ps1 后确认：它在进图后会 SetForegroundWindow、
#       点一下鼠标、再 Tap(0x0D)=Enter —— 这一步是让玩家从"等待开始"真正进入游戏。
#       本脚本就是把这步单独抽出来，不跑自动走迷宫，只做"叫醒玩家"。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class MazeWake {
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, UIntPtr e);
    public static void Tap(byte vk, byte sc) {
        keybd_event(vk, sc, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(70);
        keybd_event(vk, sc, 2, UIntPtr.Zero);
        System.Threading.Thread.Sleep(110);
    }
}
"@

$proc = Get-Process -Name 'left4dead2' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { Write-Output 'NO_GAME'; exit 2 }

$h = $proc.MainWindowHandle
Write-Output ("HWND=" + $h)

# 恢复窗口并置前
[MazeWake]::ShowWindow($h, 9) | Out-Null
[MazeWake]::SetWindowPos($h, [IntPtr]::Zero, 0, 0, 800, 450, 0x0040) | Out-Null
[MazeWake]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 800

# 点一下鼠标（老脚本这一步在 SetCursorPos(640,360) 之后做左键按下抬起）
[MazeWake]::SetCursorPos(400, 225) | Out-Null
Start-Sleep -Milliseconds 200
[MazeWake]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 80
[MazeWake]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 400

# 按 Enter（VK 0x0D，扫描码 0x1C），再补一次空格
[MazeWake]::Tap(0x0D, 0x1C)
Start-Sleep -Milliseconds 600
[MazeWake]::Tap(0x20, 0x39)

Write-Output 'WAKE_SENT'
