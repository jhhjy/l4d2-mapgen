# 共用截图函数：只抓游戏窗口，不按 F10/Steam 截图键。
# 背景：F10 在本机同时触发游戏 jpeg 和 Steam 截图，R231 起统一改 PrintWindow。
Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class NoSteamCap {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

function Save-GameWindow {
    # 把指定窗口保存为 PNG；不写 Steam 图库，也不写游戏 screenshots 目录。
    param([IntPtr]$Hwnd, [string]$Path)
    $r = New-Object NoSteamCap+RECT
    if (-not [NoSteamCap]::GetWindowRect($Hwnd, [ref]$r)) { return $false }
    $w = $r.Right - $r.Left
    $h = $r.Bottom - $r.Top
    if ($w -le 0 -or $h -le 0) { return $false }
    $bmp = [System.Drawing.Bitmap]::new($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    try {
        $ok = [NoSteamCap]::PrintWindow($Hwnd, $hdc, 2)
    }
    finally {
        $g.ReleaseHdc($hdc)
    }
    if (-not $ok) {
        $g.Dispose()
        $bmp.Dispose()
        return $false
    }
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
    return $true
}
