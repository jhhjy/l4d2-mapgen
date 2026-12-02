# 用途：按 l 把视角摆正（probe.cfg 绑定 l = setang 0 90 0），然后按 W 走两秒，再读坐标。
# 为什么要摆正：出生时 getpos 读到的 pitch 是 83.5 度，几乎垂直朝下看地面，
#               画面里只能看到地砖和酸液。先摆平再走，才能确认"能不能正常走路"而不是"能不能贴地爬"。
# 按键：l=0x4C/0x26，w=0x57/0x11，p=0x50/0x19。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class MazePose2 {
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
[MazePose2]::ShowWindow($h, 9) | Out-Null
[MazePose2]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 800

# l = setang 0 90 0，把俯仰角归零、朝向正北
[MazePose2]::Tap(0x4C, 0x26)
Start-Sleep -Milliseconds 700

# 按住 W 两秒
[MazePose2]::Down(0x57, 0x11)
Start-Sleep -Seconds 2
[MazePose2]::Up(0x57, 0x11)
Start-Sleep -Milliseconds 700

# p = getpos
[MazePose2]::Tap(0x50, 0x19)

Write-Output 'POSE_AND_WALK_DONE'
