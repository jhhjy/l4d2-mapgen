# 按住 W 前进 2 秒，再按 p 读坐标，验证玩家真的能移动。
# 说明：W 键 VK=0x57，扫描码=0x11，取自老脚本 play_maze_probe.ps1 的 Tap(0x57, 0x11) 写法。
# 必须先 keybd_event 按下（标志位 0），保持，再抬起（标志位 2）。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class MazeWalk {
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
    public static void Down(byte vk, byte sc) { keybd_event(vk, sc, 0, UIntPtr.Zero); }
    public static void Up(byte vk, byte sc)   { keybd_event(vk, sc, 2, UIntPtr.Zero); }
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
[MazeWalk]::ShowWindow($h, 9) | Out-Null
[MazeWalk]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 700

[MazeWalk]::Down(0x57, 0x11)
Start-Sleep -Seconds 2
[MazeWalk]::Up(0x57, 0x11)
Start-Sleep -Milliseconds 800

[MazeWalk]::Tap(0x50, 0x19)

Write-Output 'WALK_DONE'
