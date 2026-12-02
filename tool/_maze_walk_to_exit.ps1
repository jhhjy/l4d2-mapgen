# 用途：验证门开之后，玩家真实走进出口触发区能不能正常换图。
# 流程：唤醒 -> v 开作弊 -> i 传送到门前 100 单位 -> 摆正视角 -> 按住 W 前进 3.5 秒。
# 期待 console 出现 MAZE_EXIT_TOUCH 和 Host_Changelevel。
# 按键：v=0x56/0x2F，i=0x49/0x17，l=0x4C/0x26，W=0x57/0x11。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class ExitWalk {
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
    public static void Tap(byte vk, byte sc) {
        keybd_event(vk, sc, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(90);
        keybd_event(vk, sc, 2, UIntPtr.Zero);
        System.Threading.Thread.Sleep(130);
    }
    public static void Down(byte vk, byte sc) {
        keybd_event(vk, sc, 0, UIntPtr.Zero);
    }
    public static void Up(byte vk, byte sc) {
        keybd_event(vk, sc, 2, UIntPtr.Zero);
    }
}
"@

$proc = Get-Process -Name 'left4dead2' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { Write-Output 'NO_GAME'; exit 2 }
$h = $proc.MainWindowHandle
[ExitWalk]::ShowWindow($h, 9) | Out-Null
[ExitWalk]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

# 先开作弊
[ExitWalk]::Tap(0x56, 0x2F)
Start-Sleep -Milliseconds 1200

# 传到门前
[ExitWalk]::Tap(0x49, 0x17)
Write-Output 'TELEPORTED'
Start-Sleep -Milliseconds 1500

# 摆正视角朝 +Y
[ExitWalk]::Tap(0x4C, 0x26)
Start-Sleep -Milliseconds 800

# 按住 W 前进 3.5 秒
[ExitWalk]::Down(0x57, 0x11)
Start-Sleep -Milliseconds 3500
[ExitWalk]::Up(0x57, 0x11)
Write-Output 'WALKED'

Start-Sleep -Seconds 6
Write-Output 'EXIT_WALK_DONE'
