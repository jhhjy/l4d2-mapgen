# -*- coding: utf-8 -*-
# 用途：玩家已经 active 之后，按 p 键（probe.cfg 里 bind p = getpos）读真实坐标。
# 背景：之前 getpos 通过 point_servercommand 走服务端上下文，读不到本地玩家指针，值恒为 0 0 0。
#       现在玩家真的进了游戏（截图可见 Ellis 在救、HUD 完整），改用客户端按键触发，
#       这条命令才会去读真实的本地玩家实体。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class MazePose {
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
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
[MazePose]::ShowWindow($h, 9) | Out-Null
[MazePose]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 700

# p 键 = getpos（VK 0x50 / 扫描码 0x19）
[MazePose]::Tap(0x50, 0x19)
Start-Sleep -Milliseconds 900
# o 键 = status（VK 0x4F / 扫描码 0x18），补一份状态表
[MazePose]::Tap(0x4F, 0x18)

Write-Output 'POSE_KEY_SENT'
