# 用途：进图后先按 v 开 sv_cheats，再连按 g 三次灌油，触发 maze_gate_unlock。
# 为什么先按 v：ent_fire 属于 cheat 命令，没有 sv_cheats 会被直接拒绝
#               （console 会打 Can't use cheat command ent_fire in multiplayer）。
# 按键：Enter=0x0D/0x1C 唤醒；v=0x56/0x2F 开作弊；g=0x47/0x22 发电机。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class ChainKey2 {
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
[ChainKey2]::ShowWindow($h, 9) | Out-Null
[ChainKey2]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

# 唤醒玩家
[ChainKey2]::Tap(0x0D, 0x1C)
Start-Sleep -Milliseconds 800

# v = sv_cheats 1
[ChainKey2]::Tap(0x56, 0x2F)
Write-Output 'CHEATS_ON'
Start-Sleep -Milliseconds 900

# g 三次
for ($i = 1; $i -le 3; $i++) {
    [ChainKey2]::Tap(0x47, 0x22)
    Write-Output ("GAS_" + $i)
    Start-Sleep -Milliseconds 900
}

Write-Output 'CHAIN_SENT'
