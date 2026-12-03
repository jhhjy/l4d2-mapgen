# r346_click.ps1 —— L4D2 窗口内的相对坐标点击器（R346）
#
# 为什么需要它：
#   computer_use_tool 的 cu.screenshot 抓不到这个 D3D9 窗口，cu.click 的相对坐标
#   也点不中；但 Win32 的 SetCursorPos + mouse_event 是有效的（历轮验证）。
#   每次 Bash 调用都是新进程，Add-Type 的类名会冲突，所以固定写成脚本复用。
#
# 用法：
#   pwsh -NoProfile -File tool\r346_click.ps1 -Points "191,537;1237,38" [-HoverMs 200]
#   坐标是「相对游戏窗口左上角」的像素，脚本自己加窗口原点（历史 rect 213,120）。

param(
    [Parameter(Mandatory = $true)][string]$Points,
    [int]$HoverMs = 200,
    [int]$GapMs = 600,
    [long]$Hwnd = 0
)

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R346Click {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
}
"@

if ($Hwnd -eq 0) {
    $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue
    if (-not $proc) { throw "找不到 left4dead2 进程" }
    $Hwnd = $proc.MainWindowHandle.ToInt64()
}
$h = [IntPtr]$Hwnd
[R346Click]::ShowWindow($h, 9) | Out-Null
[R346Click]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 300

# 取窗口原点：相对坐标 + 原点 = 屏幕坐标
$r = New-Object R346Click+RECT
[R346Click]::GetWindowRect($h, [ref]$r) | Out-Null
$ox = $r.L
$oy = $r.T
Write-Host ("WIN rect={0},{1} -> {2},{3}" -f $r.L, $r.T, $r.R, $r.B)

foreach ($pt in ($Points -split ';')) {
    $xy = $pt.Trim() -split ','
    if ($xy.Count -lt 2) { continue }
    $x = $ox + [int]$xy[0]
    $y = $oy + [int]$xy[1]
    [R346Click]::SetCursorPos($x, $y) | Out-Null
    Start-Sleep -Milliseconds $HoverMs
    [R346Click]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 90
    [R346Click]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Write-Host ("CLICK rel={0},{1} abs={2},{3}" -f $xy[0], $xy[1], $x, $y)
    Start-Sleep -Milliseconds $GapMs
}
