# 用途：用真实玩家的节奏验证发电机按钮。真实玩法里搬一桶油要
#       找油桶、抱起、走到发电机、按 E、再回去找下一桶，间隔远大于 30 秒。
#       这里用 30 秒间隔补按两次，看按钮是不是能在这个节奏下稳定重复触发。
# 前提：上一轮已经按过一次 g 并记到 1 次 MAZE_GAS_ADDED，计数器当前应为 1。
# 按键：g=0x47/0x22。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class SlowKey {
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
[SlowKey]::ShowWindow($h, 9) | Out-Null
[SlowKey]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

for ($i = 1; $i -le 2; $i++) {
    [SlowKey]::Tap(0x47, 0x22)
    Write-Output ("SLOW_PRESS_" + $i)
    Start-Sleep -Seconds 30
}

Write-Output 'SLOW_PRESS_DONE'
