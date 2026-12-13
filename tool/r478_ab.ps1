# =====================================================================
# r478_ab.ps1 —— 黑屏归因实验：分辨率 / HDR 等级 两个变量各跑一次
# =====================================================================
# 已知现象：1280x720 窗口 + 默认 HDR → 整张图世界全黑（连出生点都黑），
#           而 17:09 那次同一张图能出正常画面。差别只剩「分辨率 / HDR 等级」。
# 实验 A：1280x720 + mat_hdr_level 0（LDR，r475 脚本注释里说这样能绕开）
# 实验 B：2560x1440 窗口 + 默认 HDR（回到 video.txt 里的 defaultres，命中已缓存的 lightmap 页）
# 判据：出生点截图平均亮度 >60 视为「世界正常渲染」，<30 视为黑屏。
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$OutDir
)
$ErrorActionPreference = 'Stop'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$steam = 'C:\Program Files (x86)\Steam\steam.exe'
$log = Join-Path $gdir 'left4dead2\console.log'

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R478AB {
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

function Shot([IntPtr]$h, [string]$path) {
    $r = New-Object R478AB+RECT
    [R478AB]::GetWindowRect($h, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
    $bmp = [System.Drawing.Bitmap]::new($w, $hh)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $dc = $g.GetHdc()
    try { $ok = [R478AB]::PrintWindow($h, $dc, 2) } finally { $g.ReleaseHdc($dc); $g.Dispose() }
    $s = 0; $n = 0
    for ($y = 0; $y -lt $hh; $y += 12) { for ($x = 0; $x -lt $w; $x += 12) { $c = $bmp.GetPixel($x, $y); $s += [int](($c.R + $c.G + $c.B) / 3); $n++ } }
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    return [pscustomobject]@{ ok = $ok; avg = [math]::Round($s / [math]::Max(1, $n), 1); w = $w; h = $hh }
}

function RunCase([string]$tag, [int]$w, [int]$h, [string[]]$extra) {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }
    $a = @('-applaunch', '550', '-game', 'left4dead2', '-windowed', '-w', "$w", '-h', "$h", '-noborder', '-novid', '-condebug', '-nopause', '-nocef') + $extra + @('+map', $Map, 'coop')
    Start-Process -FilePath $steam -ArgumentList $a | Out-Null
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
    if (-not $proc) { throw "$tag 游戏没起来" }
    [R478AB]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, $w, $h, 0x0040) | Out-Null
    [R478AB]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 18
    $dir = Join-Path $OutDir 'ab'
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $res = Shot $proc.MainWindowHandle (Join-Path $dir ($tag + '.png'))
    $lm = (Get-Content -LiteralPath $log -Tail 400 | Select-String -Pattern 'Redownloading all lightmaps' | Measure-Object).Count
    "$tag  ${w}x${h}  extra=[$($extra -join ' ')]  avg=$($res.avg)  win=$($res.w)x$($res.h)  redownload_hits=$lm"
}

try {
    RunCase 'A_720p_LDR' 1280 720 @('+mat_hdr_level', '0')
    RunCase 'B_1440p_HDR' 2560 1440 @()
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
}
