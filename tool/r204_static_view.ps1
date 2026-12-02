# R204：台板静态件机位截图
# 用途：验证 4 个 prop_static 是否贴板、是否悬空、是否挡走线。
# 机制：F9 只负责机位；截图改用 PrintWindow 直接抓游戏窗口，不再按 F10。
# 原因：本机 F10 同时被 Steam 当成截图键，按 F10 会在 Steam 图库多存一份；
#       R231 起统一走 PrintWindow，图像只写入 reports，不进 Steam。
# 用法：pwsh -File tool/r204_static_view.ps1 -Pos "2240 1640 100" -Ang "-8 180 0" -Out "r204_static_west.png"
param(
    [string]$Map = 'maze_alone',
    [string]$Pos = '2240 1640 100',
    [string]$Ang = '-8 180 0',
    [string]$Out = 'r204_static_view.png'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = Join-Path $gdir 'left4dead2\cfg\r204_static_view.cfg'

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R204StaticView {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool c);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  public static void Tap(byte vk, byte sc) { keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk, sc, 2, UIntPtr.Zero); }
  public static void Force(IntPtr h) {
    IntPtr fg = GetForegroundWindow(); uint p1 = 0; uint p2 = 0;
    uint tf = GetWindowThreadProcessId(fg, out p1);
    uint tt = GetWindowThreadProcessId(h, out p2);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
}
"@

function Save-R204Window {
    # 只抓游戏窗口，不按 Steam 截图键，也不写 Steam 图库。
    param([IntPtr]$Hwnd, [string]$Path)
    $r = New-Object R204StaticView+RECT
    if (-not [R204StaticView]::GetWindowRect($Hwnd, [ref]$r)) { return $false }
    $w = $r.Right - $r.Left
    $h = $r.Bottom - $r.Top
    if ($w -le 0 -or $h -le 0) { return $false }
    $bmp = [System.Drawing.Bitmap]::new($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    try {
        $ok = [R204StaticView]::PrintWindow($Hwnd, $hdc, 2)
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

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
$cfgText = @(
    '// R204 TEMP STATIC PROP VIEW - F9 only, no F10 screenshot key',
    ('bind F9 "sv_cheats 1;god;noclip;setpos ' + $Pos + ';setang ' + $Ang + ';cl_showpos 1"')
) -join "`r`n"
Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

try {
    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
        '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
        '-condebug','-nopause','-nocef','+exec','r204_static_view.cfg','+map',$Map,'coop'
    ) -WorkingDirectory $gdir | Out-Null

    $loaded = $false
    for ($i = 0; $i -lt 250; $i++) {
        Start-Sleep -Milliseconds 400
        if (Test-Path -LiteralPath $log) {
            $tail = Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
            if ($tail -match ('Map: ' + [regex]::Escape($Map))) { $loaded = $true; break }
        }
    }
    if (-not $loaded) { throw '地图没加载' }
    $proc = $null
    for ($k = 0; $k -lt 60; $k++) {
        Start-Sleep -Seconds 1
        $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($proc -and $proc.MainWindowHandle -ne 0) { break }
    }
    if (-not $proc) { throw '游戏进程没起来' }
    [R204StaticView]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R204StaticView]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 15

    # 键控前先读控制台：只允许既有出生点噪声，致命错误直接停。
    $pre = Get-Content -LiteralPath $log -Tail 120 -ErrorAction SilentlyContinue | Out-String
    $fatal = ($pre -split "`n") | Where-Object {
        $_ -cmatch 'Host_Error|Engine Error|CMapLoaderHelper|\bERROR\b' -and $_ -notmatch 'ResolveStuckSituation'
    }
    if ($fatal) { throw ("控制台有致命错误，拒绝键控：`n" + ($fatal -join "`n")) }

    [R204StaticView]::Tap(0x78, 0x43)
    Start-Sleep -Seconds 5
    [R204StaticView]::Force($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 800
    $outPath = Join-Path "$root\reports" $Out
    if (-not (Save-R204Window $proc.MainWindowHandle $outPath)) {
        throw 'PrintWindow 截图失败'
    }
    Write-Output ('SHOT=PrintWindow -> ' + $Out)
    $tail = Get-Content -LiteralPath $log -Tail 12 -ErrorAction SilentlyContinue | Out-String
    Write-Output ('ERRTAIL=' + ($tail -replace "`r`n", ' | '))
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
