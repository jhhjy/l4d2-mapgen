# 用途：已经开过 sv_cheats、已经按过一次 g 之后，再补按两次发电机，间隔拉长到 2.5 秒。
# 为什么要慢：上一轮间隔 900 毫秒连按三次，console 只记到 1 次 MAZE_GAS_ADDED，
#             说明按键被游戏吞了。func_button 的 wait 虽然是 0，
#             但 ent_fire 的 Press 需要一点时间让按钮走完视觉位移再接受下一次。
# 按键：g=0x47/0x22。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class GasKey {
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
[GasKey]::ShowWindow($h, 9) | Out-Null
[GasKey]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

for ($i = 1; $i -le 2; $i++) {
    [GasKey]::Tap(0x47, 0x22)
    Write-Output ("GAS_EXTRA_" + $i)
    Start-Sleep -Milliseconds 2500
}

Write-Output 'EXTRA_GAS_DONE'
