# =====================================================================
# r478_probe.ps1 —— 抓帧方式诊断（同一帧，三种取法，判断黑屏是「世界真黑」还是「抓法不对」）
# =====================================================================
# 背景：r478_sea_shots.ps1 拍出来的三张全是黑底 + HUD 可见，
#       且 console.log 出现 "Redownloading all lightmaps"。
#       两种可能：(A) 引擎把光照图重下成黑的（世界真黑）；(B) PrintWindow 取不到 D3D 画面。
#       这里在同一机位连取三份：(1) PrintWindow flag=2；(2) PrintWindow flag=0；(3) 屏幕 BitBlt。
#       三者全黑 → 世界真黑（改引擎侧）；只有 PW 黑、BitBlt 正常 → 换抓法。
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$OutDir
)
$ErrorActionPreference = 'Stop'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$steam = 'C:\Program Files (x86)\Steam\steam.exe'
$log = Join-Path $gdir 'left4dead2\console.log'
$cfg = Join-Path $gdir 'left4dead2\cfg\r478_probe.cfg'

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R478P {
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
  [DllImport("user32.dll")] public static extern IntPtr GetWindowDC(IntPtr h);
  [DllImport("user32.dll")] public static extern int ReleaseDC(IntPtr h, IntPtr dc);
  [DllImport("gdi32.dll")] public static extern bool BitBlt(IntPtr d, int x, int y, int w, int h, IntPtr s, int sx, int sy, int rop);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  public static void Tap(byte vk, byte sc) { keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(90); keybd_event(vk, sc, 2, UIntPtr.Zero); }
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

function Grab([IntPtr]$h, [string]$path, [int]$mode) {
    $r = New-Object R478P+RECT
    [R478P]::GetWindowRect($h, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    $bmp = [System.Drawing.Bitmap]::new($w, $hh)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $dc = $g.GetHdc()
    $ok = $false
    try {
        if ($mode -eq 3) { $src = [R478P]::GetWindowDC($h); $ok = [R478P]::BitBlt($dc, 0, 0, $w, $hh, $src, 0, 0, 0x00CC0020); [R478P]::ReleaseDC($h, $src) | Out-Null }
        else { $ok = [R478P]::PrintWindow($h, $dc, $mode) }
    } finally { $g.ReleaseHdc($dc) }
    $g.Dispose()
    # 统计非黑像素占比与平均亮度，作为「到底黑不黑」的量化判据
    $stat = @{ dark = 0; total = 0; sum = 0 }
    $step = 8
    for ($y = 0; $y -lt $hh; $y += $step) {
        for ($x = 0; $x -lt $w; $x += $step) {
            $c = $bmp.GetPixel($x, $y)
            $l = [int](($c.R + $c.G + $c.B) / 3)
            $stat.total++; $stat.sum += $l
            if ($l -lt 12) { $stat.dark++ }
        }
    }
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    $avg = [math]::Round($stat.sum / [math]::Max(1, $stat.total), 1)
    $dp = [math]::Round(100.0 * $stat.dark / [math]::Max(1, $stat.total), 1)
    return "$path  ok=$ok  avg=$avg  dark%=${dp}"
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }
# 机位固定用「开阔海」那一组，命令前置与正式拍摄一致
$cfgText = @(
    'bind F9 "sv_cheats 1;god 1;cl_showpos 1;r_drawviewmodel 0;echo R478_SPAWN"',
    'bind F10 "noclip;setpos 0 -1500 200;setang -2 270 0;echo R478_SEA"'
) -join "`r`n"
Set-Content -LiteralPath $cfg -Encoding UTF8 -Value $cfgText

try {
    Start-Process -FilePath $steam -ArgumentList @(
        '-applaunch', '550', '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720',
        '-noborder', '-novid', '-condebug', '-nopause', '-nocef',
        '+exec', 'r478_probe.cfg', '+map', $Map, 'coop'
    ) | Out-Null
    for ($i = 0; $i -lt 300; $i++) {
        Start-Sleep -Milliseconds 400
        if ((Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String) -match ('Map: ' + [regex]::Escape($Map))) { break }
    }
    $proc = $null
    for ($k = 0; $k -lt 90; $k++) {
        Start-Sleep -Seconds 1
        $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($proc -and $proc.MainWindowHandle -ne 0) { break }
    }
    if (-not $proc) { throw '游戏进程没起来' }
    [R478P]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R478P]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 16
    $pre = Get-Content -LiteralPath $log -Tail 200 | Out-String
    if (($pre -split "`n") | Where-Object { $_ -cmatch 'Host_Error|Engine Error' }) { throw '控制台有致命错误，拒绝键控' }
    [R478P]::Tap(0x78, 0x43)
    Start-Sleep -Seconds 7
    [R478P]::Force($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 800
    $dir = Join-Path $OutDir 'probe'
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Grab $proc.MainWindowHandle (Join-Path $dir 'A_spawn.png') 2
    [R478P]::Force($proc.MainWindowHandle); Start-Sleep -Milliseconds 500
    [R478P]::Tap(0x79, 0x44)   # F10：传送到海面机位
    Start-Sleep -Seconds 6
    [R478P]::Force($proc.MainWindowHandle); Start-Sleep -Milliseconds 800
    Grab $proc.MainWindowHandle (Join-Path $dir 'B_sea.png') 2
    $tail = Get-Content -LiteralPath $log -Tail 6 | Out-String
    'LOGTAIL=' + ($tail -replace "`r`n", ' | ')
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}

