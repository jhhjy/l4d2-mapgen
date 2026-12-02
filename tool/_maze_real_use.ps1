# 用途：玩家真实按键验证 —— 不用 ent_fire 绕过，而是传送到发电机前，
#       用真实的 E 键（+use）去按三个一次性按钮，看能不能按动。
#       这是整张图最关键的一条：之前所有测试都是脚本代按，玩家自己按还没验过。
# 流程：唤醒 -> v 开作弊 -> n 传送到中间按钮正南 44 单位 -> 按 E 三次，间隔 6 秒。
# 按键：v=0x56/0x2F，n=0x4E/0x31，E=0x45/0x12。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class RealUse {
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
    public static void Tap(byte vk, byte sc) {
        keybd_event(vk, sc, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(110);
        keybd_event(vk, sc, 2, UIntPtr.Zero);
        System.Threading.Thread.Sleep(160);
    }
}
"@

$proc = Get-Process -Name 'left4dead2' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { Write-Output 'NO_GAME'; exit 2 }
$h = $proc.MainWindowHandle
[RealUse]::ShowWindow($h, 9) | Out-Null
[RealUse]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

# 唤醒
[RealUse]::Tap(0x0D, 0x1C)
Start-Sleep -Milliseconds 1200

# 开作弊
[RealUse]::Tap(0x56, 0x2F)
Write-Output 'CHEATS_ON'
Start-Sleep -Milliseconds 1500

# 传送到发电机前
[RealUse]::Tap(0x4E, 0x31)
Write-Output 'TELEPORTED_TO_GEN'
Start-Sleep -Seconds 2

# 真实按 E 三次
for ($i = 1; $i -le 3; $i++) {
    [RealUse]::Tap(0x45, 0x12)
    Write-Output ("REAL_E_" + $i)
    Start-Sleep -Seconds 6
}

Write-Output 'REAL_USE_DONE'
