# 用途：验证三个一次性按钮是否各自生效。按 v 开作弊，再依次按 5 / 6 / 7，
#       每次间隔 4 秒，应该得到 3 次 MAZE_GAS_ADDED 和 1 次 MAZE_GATE_OPEN。
# 按键：v=0x56/0x2F，5=0x35/0x06，6=0x36/0x07，7=0x37/0x08。

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class ThreeBtn {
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
[ThreeBtn]::ShowWindow($h, 9) | Out-Null
[ThreeBtn]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900

# 唤醒
[ThreeBtn]::Tap(0x0D, 0x1C)
Start-Sleep -Milliseconds 1200

# 单独开作弊
[ThreeBtn]::Tap(0x56, 0x2F)
Write-Output 'CHEATS_ON'
Start-Sleep -Milliseconds 1500

# 三个按钮依次按
$vks = @(0x35, 0x36, 0x37)
$scs = @(0x06, 0x07, 0x08)
for ($i = 0; $i -lt 3; $i++) {
    [ThreeBtn]::Tap($vks[$i], $scs[$i])
    Write-Output ("BTN_" + ($i + 1))
    Start-Sleep -Seconds 4
}

Write-Output 'THREE_BTN_DONE'
