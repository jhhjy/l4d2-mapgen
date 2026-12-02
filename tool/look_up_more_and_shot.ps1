# look_up_and_shot.ps1
# 用途：把 L4D2 窗口切前台，鼠标向上移动把视角抬平，再调 capture-game.ps1 抓图。
# 只发鼠标相对位移，不按键、不点击。
$ErrorActionPreference = 'Stop'

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class MouseWin32 {
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, int dx, int dy, uint data, UIntPtr extra);
}
'@

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } |
        Select-Object -First 1
if ($null -eq $proc) { throw '没找到 L4D2 窗口' }
$hw = $proc.MainWindowHandle
[MouseWin32]::SetForegroundWindow($hw) | Out-Null
Start-Sleep -Milliseconds 800

$rect = New-Object MouseWin32+RECT
[MouseWin32]::GetWindowRect($hw, [ref]$rect) | Out-Null
$cx = [int](($rect.Left + $rect.Right) / 2)
$cy = [int](($rect.Top + $rect.Bottom) / 2)
[MouseWin32]::SetCursorPos($cx, $cy) | Out-Null
Start-Sleep -Milliseconds 300
# 相对向上移动 320 像素；鼠标锁定状态下会转化为抬头
[MouseWin32]::mouse_event(0x0001, 0, -1400, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 900
python -c "print('mouse moved')"

pwsh -NoProfile -File 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\capture-game.ps1' -Once

