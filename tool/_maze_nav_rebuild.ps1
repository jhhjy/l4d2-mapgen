# 用途：几何改动后重建 nav。按 v+y 触发 nav_generate，等 45 秒让引擎算完，再按 j 存盘。
# 为什么必须重建：nav 是 BSP 几何的派生产物，改了网格尺寸或墙体，
#                 旧 nav 不覆盖新几何，director 找不到生成点，玩家就会卡在 spawning。
# 按键：v=0x56/0x2F，y=0x59/0x15，j=0x4A/0x24。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class NavKey {
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
    public static void Tap(byte vk, byte sc) {
        keybd_event(vk, sc, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(80);
        keybd_event(vk, sc, 2, UIntPtr.Zero);
        System.Threading.Thread.Sleep(120);
    }
}
"@

$proc = Get-Process -Name 'left4dead2' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { Write-Output 'NO_GAME'; exit 2 }
$h = $proc.MainWindowHandle
[NavKey]::ShowWindow($h, 9) | Out-Null
[NavKey]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

# 唤醒
[NavKey]::Tap(0x0D, 0x1C)
Start-Sleep -Milliseconds 800

# v 开作弊，再 y 触发生成
[NavKey]::Tap(0x56, 0x2F)
Start-Sleep -Milliseconds 600
[NavKey]::Tap(0x59, 0x15)
Write-Output 'NAV_GENERATE_SENT'

# 等引擎算完
Start-Sleep -Seconds 45

# j 存盘
[NavKey]::Tap(0x4A, 0x24)
Write-Output 'NAV_SAVE_SENT'
Start-Sleep -Seconds 4
Write-Output 'NAV_REBUILD_DONE'
