# capture-screen.ps1
# 用途：绕开 PrintWindow，直接从屏幕像素取游戏窗口，验证粒子和透明特效是否只是 PrintWindow 漏抓。
param([string]$OutFile = "")
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing.Common -ErrorAction SilentlyContinue
Add-Type -AssemblyName System.Drawing -ErrorAction SilentlyContinue
if (-not ("ScreenApi" -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class ScreenApi {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
}
'@
}
$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } | Select-Object -First 1
if ($null -eq $proc) { Write-Output "ERR: no game window"; exit 2 }
[ScreenApi]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 700
$rect = New-Object ScreenApi+RECT
[ScreenApi]::GetWindowRect($proc.MainWindowHandle, [ref]$rect) | Out-Null
$w = $rect.Right - $rect.Left; $h = $rect.Bottom - $rect.Top
$bmp = New-Object System.Drawing.Bitmap($w, $h)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($rect.Left, $rect.Top, 0, 0, $bmp.Size)
$g.Dispose()
if (-not $OutFile) {
    $stamp = Get-Date -Format "yyyyMMdd_HHmmss_fff"
    $OutFile = Join-Path ([Environment]::GetFolderPath("Desktop")) "屏幕截图\l4d2_desktop_$stamp.png"
}
$bmp.Save($OutFile, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
Write-Output "SHOT: $OutFile  $((Get-Item -LiteralPath $OutFile).Length) B  $w x $h"
