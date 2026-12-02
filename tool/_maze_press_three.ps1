# 用途：验证「先单独开作弊、再连按功能键」是否能让发电机稳定重复触发。
# 顺序：Enter 唤醒 -> v 开 sv_cheats -> 等 1 秒 -> 按 g 三次，间隔 6 秒。
# 为什么要分开：之前把 sv_cheats 1 和 ent_fire 写进同一条绑定，
#               每按一次都重置作弊状态，实测三次只有 1 到 2 次生效。
# 按键：v=0x56/0x2F，g=0x47/0x22。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class SepKey {
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
    public static void Tap(byte vk, byte sc) {
        keybd_event(vk, sc, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(90);
        keybd_event(vk, sc, 2, UIntPtr.Zero);
        System.Threading.Thread.Sleep(130);
    }
}
"@

$proc = Get-Process -Name 'left4dead2' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { Write-Output 'NO_GAME'; exit 2 }
$h = $proc.MainWindowHandle
[SepKey]::ShowWindow($h, 9) | Out-Null
[SepKey]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

# 唤醒玩家
[SepKey]::Tap(0x0D, 0x1C)
Start-Sleep -Milliseconds 1200

# 单独开作弊
[SepKey]::Tap(0x56, 0x2F)
Write-Output 'CHEATS_ON'
Start-Sleep -Milliseconds 1500

for ($i = 1; $i -le 3; $i++) {
    [SepKey]::Tap(0x47, 0x22)
    Write-Output ("PRESS_" + $i)
    Start-Sleep -Seconds 6
}

Write-Output 'PRESS_DONE'
