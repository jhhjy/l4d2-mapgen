# 用途：实测玩家真实的 +use 能不能连续触发发电机三次。
# 为什么要测：ent_fire 的 Press 连按三次只生效一次，如果玩家按 E 也这样，
#             那三桶油的玩法就是死的，玩家永远开不了门。
# 顺序：Enter 唤醒 -> n 传送到发电机正前方（n 绑定已自带 sv_cheats 1）
#       -> 短按 E 三次，每次间隔 2 秒。
# 按键：n=0x4E/0x31，E(use)=0x45/0x12。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class UseKey4 {
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
    public static void Tap(byte vk, byte sc) {
        keybd_event(vk, sc, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(90);
        keybd_event(vk, sc, 2, UIntPtr.Zero);
        System.Threading.Thread.Sleep(120);
    }
}
"@

$proc = Get-Process -Name 'left4dead2' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { Write-Output 'NO_GAME'; exit 2 }
$h = $proc.MainWindowHandle
[UseKey4]::ShowWindow($h, 9) | Out-Null
[UseKey4]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

# 唤醒
[UseKey4]::Tap(0x0D, 0x1C)
Start-Sleep -Milliseconds 800

# n 传到发电机前（这条绑定内部先开 sv_cheats）
[UseKey4]::Tap(0x4E, 0x31)
Write-Output 'MOVED_TO_GENERATOR'
Start-Sleep -Milliseconds 1800

# 实测 +use 三次
for ($i = 1; $i -le 3; $i++) {
    [UseKey4]::Tap(0x45, 0x12)
    Write-Output ("USE_" + $i)
    Start-Sleep -Milliseconds 2000
}

Write-Output 'USE_TEST_DONE'
