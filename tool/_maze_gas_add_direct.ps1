# 用途：按 v 开作弊，然后按 h 三次给 gas_counter 直接加计数，
#       验证「计数器满 -> maze_gate_unlock -> 门 Unlock + Open -> MAZE_GATE_OPEN」这一段链路。
# 为什么要绕开按钮：上一轮实测连按三次 g，console 只记到 1 次 MAZE_GAS_ADDED，
#                   func_button 的 Press 不会自动复位，所以按钮那一段没法连点。
# 按键：v=0x56/0x2F，h=0x48/0x23。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class GasAdd {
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
[GasAdd]::ShowWindow($h, 9) | Out-Null
[GasAdd]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

[GasAdd]::Tap(0x0D, 0x1C)
Start-Sleep -Milliseconds 700

# v = sv_cheats 1
[GasAdd]::Tap(0x56, 0x2F)
Write-Output 'CHEATS_ON'
Start-Sleep -Milliseconds 900

# h 三次 = 计数器加 3
for ($i = 1; $i -le 3; $i++) {
    [GasAdd]::Tap(0x48, 0x23)
    Write-Output ("ADD_" + $i)
    Start-Sleep -Milliseconds 1500
}

Write-Output 'GAS_ADD_DONE'
