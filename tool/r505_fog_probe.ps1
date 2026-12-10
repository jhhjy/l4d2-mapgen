# =====================================================================
# r505_fog_probe.ps1 —— 雾效判定探针（高空对比法）
# =====================================================================
# 为什么这样测：出生点水平看出去整帧近黑（均值 6.4/6.5/6.7，RGB 接近中性，
#   不符合雾色 60:75:105 的蓝偏），说明那不是雾而是视野被几何挡住。
#   雾是距离函数，只有拉出长视线才看得见，所以：noclip 飞到 6000 高俯视，
#   全图都在 fogend 之外 → 若雾生效，整帧应接近雾色；再用 fog_enable 0
#   在同一机位复拍一张做 A/B，两张差异即雾的实证。
#
# 键位：F9=高空俯视（雾开）  F10=中空斜视（雾开）  F11=高空俯视（关雾）
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [Parameter(Mandatory = $true)][string]$Tag
)
$ErrorActionPreference = 'Stop'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $gdir 'left4dead2\console.log'
$cfg = Join-Path $gdir 'left4dead2\cfg\r505_fog_probe.cfg'
if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System; using System.Runtime.InteropServices;
public class R505Sv {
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
    uint tf = GetWindowThreadProcessId(fg, out p1); uint tt = GetWindowThreadProcessId(h, out p2);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
}
"@

function Save-Shot([IntPtr]$Hwnd, [string]$Path) {
    $r = New-Object R505Sv+RECT
    if (-not [R505Sv]::GetWindowRect($Hwnd, [ref]$r)) { return $false }
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    $bmp = [System.Drawing.Bitmap]::new($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    try { $ok = [R505Sv]::PrintWindow($Hwnd, $hdc, 2) } finally { $g.ReleaseHdc($hdc) }
    if (-not $ok) { $g.Dispose(); $bmp.Dispose(); return $false }
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $true
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }

# 三条命令都先 sv_cheats 1，否则 noclip / setpos 会被多人模式拒绝
$cfgText = @(
    '// R505 雾效探针：高空对比法'
    'bind F9 "sv_cheats 1;noclip;setpos 1920 -200 6000;setang -89 90 0;cl_showpos 1"'
    'bind F10 "sv_cheats 1;noclip;setpos 1920 -200 1200;setang -25 90 0;cl_showpos 1"'
    'bind F11 "sv_cheats 1;fog_enable 0;cl_showpos 1"'
) -join "`r`n"
Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

try {
    $launchArgs = @('-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+exec', 'r505_fog_probe.cfg', '+map', $Map, 'coop')
    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList $launchArgs -WorkingDirectory $gdir | Out-Null

    $loaded = $false
    for ($i = 0; $i -lt 250; $i++) {
        Start-Sleep -Milliseconds 400
        if (Test-Path -LiteralPath $log) {
            $tail = Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
            if ($tail -match ('Map: ' + [regex]::Escape($Map))) { $loaded = $true; break }
        }
    }
    if (-not $loaded) { throw "地图没加载：$Map" }
    $proc = $null
    for ($k = 0; $k -lt 60; $k++) {
        Start-Sleep -Seconds 1
        $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($proc -and $proc.MainWindowHandle -ne 0) { break }
    }
    if (-not $proc) { throw '游戏进程没起来' }
    [R505Sv]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R505Sv]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 16

    $pre = Get-Content -LiteralPath $log -Tail 160 -ErrorAction SilentlyContinue | Out-String
    $fatal = ($pre -split "`n") | Where-Object { $_ -cmatch 'Host_Error|Engine Error|CMapLoaderHelper' }
    if ($fatal) { throw ("控制台有致命错误，拒绝键控：`n" + ($fatal -join "`n")) }

    $keys = @(
        @{ vk = 0x78; sc = 0x43; name = 'highalt_fog' },
        @{ vk = 0x79; sc = 0x44; name = 'midalt_fog' },
        @{ vk = 0x7A; sc = 0x45; name = 'highalt_nofog' }
    )
    foreach ($k in $keys) {
        [R505Sv]::Tap($k.vk, $k.sc)
        Start-Sleep -Seconds 5
        [R505Sv]::Force($proc.MainWindowHandle)
        Start-Sleep -Milliseconds 800
        $p = Join-Path $OutDir ("{0}_{1}.png" -f $Tag, $k.name)
        if (-not (Save-Shot $proc.MainWindowHandle $p)) { throw "截图失败 $p" }
        Write-Output ("SHOT=$p")
    }
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
