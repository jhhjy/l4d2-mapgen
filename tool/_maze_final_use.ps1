# 用途：最终验收。唤醒玩家 -> 读一次坐标确认出生 -> 传到发电机前 -> 按 E 三次灌油。
# 判据：坐标落在 2432/-200 附近、state=active；
#       三次 E 应该打出 3 次 MAZE_GAS_ADDED，并在计数器满时打出 MAZE_GATE_OPEN。
# 按键：Enter=0x0D/0x1C 唤醒；p=0x50/0x19 读坐标；n=0x4E/0x31 传送；E=0x45/0x12 灌油。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class FinalKey {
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
[FinalKey]::ShowWindow($h, 9) | Out-Null
[FinalKey]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

# 唤醒玩家
[FinalKey]::Tap(0x0D, 0x1C)
Start-Sleep -Milliseconds 1200

# p 读一次坐标（getpos 在 probe.cfg 里，若没加载则这条无效，不影响后面的灌油）
[FinalKey]::Tap(0x50, 0x19)
Write-Output 'GETPOS_SENT'
Start-Sleep -Milliseconds 1200

# o 读一次玩家状态
[FinalKey]::Tap(0x4F, 0x18)
Write-Output 'STATUS_SENT'
Start-Sleep -Milliseconds 1200

# n 传到发电机前（绑定内自带 sv_cheats 1）
[FinalKey]::Tap(0x4E, 0x31)
Write-Output 'MOVED_TO_GENERATOR'
Start-Sleep -Milliseconds 2000

# E 三次灌油，每次间隔 2.5 秒（wait 已修成 1 秒，足够复位）
for ($i = 1; $i -le 3; $i++) {
    [FinalKey]::Tap(0x45, 0x12)
    Write-Output ("USE_" + $i)
    Start-Sleep -Milliseconds 2500
}

Write-Output 'FINAL_USE_DONE'
