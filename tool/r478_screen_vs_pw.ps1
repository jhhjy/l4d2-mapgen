# =====================================================================
# r478_screen_vs_pw.ps1 —— 同一次运行里，「屏幕取像」对比「窗口 PrintWindow」
# =====================================================================
# 目的：官方图 c1m1_hotel 也拍到全黑（avg 5.3），说明不是自制图的问题。
#       如果屏幕取像正常、只有 PrintWindow 黑 → 是本机 DWM/会话层面的抓取问题（换抓法即可）；
#       如果两边都黑 → 引擎真的没把世界画出来（换图也没用，得查显卡/渲染路径）。
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$OutDir,
    # 最小启动参数开关：只留 -applaunch 550 +map，用于判断是否是启动参数导致黑屏
    [switch]$Minimal,
    [string[]]$Extra = @()
)
$ErrorActionPreference = 'Stop'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$steam = 'C:\Program Files (x86)\Steam\steam.exe'
$log = Join-Path $gdir 'left4dead2\console.log'

Add-Type -AssemblyName System.Drawing.Common
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R478SV {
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

function Avg([System.Drawing.Bitmap]$bmp) {
    $s = 0; $n = 0
    for ($y = 0; $y -lt $bmp.Height; $y += 12) { for ($x = 0; $x -lt $bmp.Width; $x += 12) { $c = $bmp.GetPixel($x, $y); $s += [int](($c.R + $c.G + $c.B) / 3); $n++ } }
    return [math]::Round($s / [math]::Max(1, $n), 1)
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }

try {
    $argl = if ($Minimal) { @('-applaunch', '550') + $Extra + @('+map', $Map, 'coop') }
            else { @('-applaunch', '550', '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid', '-condebug', '-nopause', '-nocef', '+map', $Map, 'coop') }
    Start-Process -FilePath $steam -ArgumentList $argl | Out-Null
    for ($i = 0; $i -lt 300; $i++) {
        Start-Sleep -Milliseconds 400
        if ((Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String) -match ('Map: ' + [regex]::Escape($Map))) { break }
    }
    $proc = $null
    for ($k = 0; $k -lt 120; $k++) {
        Start-Sleep -Seconds 1
        $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($proc -and $proc.MainWindowHandle -ne 0) { break }
    }
    if (-not $proc) { throw '游戏没起来' }
    [R478SV]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R478SV]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 18
    [R478SV]::Force($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 900

    $dir = Join-Path $OutDir 'sv'
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $r = New-Object R478SV+RECT
    [R478SV]::GetWindowRect($proc.MainWindowHandle, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top

    # 1) 窗口 PrintWindow
    $b1 = [System.Drawing.Bitmap]::new($w, $h)
    $g1 = [System.Drawing.Graphics]::FromImage($b1)
    $dc = $g1.GetHdc(); $ok = [R478SV]::PrintWindow($proc.MainWindowHandle, $dc, 2); $g1.ReleaseHdc($dc); $g1.Dispose()
    $a1 = Avg $b1
    $b1.Save((Join-Path $dir 'pw.png'), [System.Drawing.Imaging.ImageFormat]::Png); $b1.Dispose()

    # 2) 屏幕取像（窗口左上角开始，同尺寸）
    $b2 = [System.Drawing.Bitmap]::new($w, $h)
    $g2 = [System.Drawing.Graphics]::FromImage($b2)
    $g2.CopyFromScreen($r.Left, $r.Top, 0, 0, $b2.Size)
    $g2.Dispose()
    $a2 = Avg $b2
    $b2.Save((Join-Path $dir 'screen.png'), [System.Drawing.Imaging.ImageFormat]::Png); $b2.Dispose()

    "PrintWindow avg=$a1 ok=$ok  |  Screen avg=$a2  |  rect=$($r.Left),$($r.Top) ${w}x${h}  |  fg=$(([R478SV]::GetForegroundWindow() -eq $proc.MainWindowHandle))"
    $tail = (if (Test-Path $log) { Get-Content -LiteralPath $log -Tail 8 | Out-String } else { 'no console.log（未加 -condebug）' })
    'LOGTAIL=' + ($tail -replace "`r`n", ' | ')
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
}


