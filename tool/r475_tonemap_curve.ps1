# r475_tonemap_curve.ps1 —— 单变量曝光响应曲线（一次进游戏，5 张）
# 固定机位（出生点首帧，不动坐标）、固定渲染路径（默认 HDR），只动 tonemap 的 Min/Max 一组值。
# 按键：F5~F9 分别把 map_tonemap 的 Min/Max 设成 5 档，每档抓一张，外面用尺子算亮度。
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [string]$Tag = 'curve'
)
$ErrorActionPreference = 'Stop'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $gdir 'left4dead2\console.log'
$cfg = Join-Path $gdir 'left4dead2\cfg\r475_curve.cfg'
if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }

# 五档：Min 与 Max 同比例抬（Min 决定暗部起点，Max 决定整体上限）
$levels = @(
    @{ key = 0x70; min = '0.35'; max = '1.00' },
    @{ key = 0x71; min = '0.55'; max = '1.40' },
    @{ key = 0x72; min = '0.75'; max = '1.85' },
    @{ key = 0x73; min = '0.95'; max = '2.30' },
    @{ key = 0x74; min = '1.15'; max = '2.80' }
)
$binds = @('// R475 曝光响应曲线：F5~F9 五档，只动 tonemap')
foreach ($l in $levels) {
    $binds += ('bind F{0} "sv_cheats 1;ent_fire map_tonemap SetAutoExposureMin {1};ent_fire map_tonemap SetAutoExposureMax {2}"' -f (@{0x70='5';0x71='6';0x72='7';0x73='8';0x74='9'}[$l.key]), $l.min, $l.max)
}
Set-Content -LiteralPath $cfg -Value ($binds -join "`r`n") -Encoding UTF8

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System; using System.Runtime.InteropServices;
public class R475Curve {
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
  public static void Tap(byte vk, byte sc){ keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk, sc, 2, UIntPtr.Zero); }
  public static void Force(IntPtr h){
    IntPtr fg = GetForegroundWindow(); uint p1=0; uint p2=0;
    uint tf = GetWindowThreadProcessId(fg, out p1); uint tt = GetWindowThreadProcessId(h, out p2);
    if (tf!=0 && tt!=0){ AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf!=0 && tt!=0){ AttachThreadInput(tt, tf, false); }
  }
}
"@

function Save-Shot([IntPtr]$Hwnd, [string]$Path) {
    $r = New-Object R475Curve+RECT
    if (-not [R475Curve]::GetWindowRect($Hwnd, [ref]$r)) { return $false }
    $bmp = [System.Drawing.Bitmap]::new($r.Right - $r.Left, $r.Bottom - $r.Top)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    try { $ok = [R475Curve]::PrintWindow($Hwnd, $hdc, 2) } finally { $g.ReleaseHdc($hdc) }
    if (-not $ok) { $g.Dispose(); $bmp.Dispose(); return $false }
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose(); return $true
}

try {
    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @('-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','-nocef','+exec','r475_curve.cfg','+map',$Map,'coop') -WorkingDirectory $gdir | Out-Null
    $loaded = $false
    for ($i = 0; $i -lt 250; $i++) {
        Start-Sleep -Milliseconds 400
        if (Test-Path -LiteralPath $log) {
            if ((Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String) -match ('Map: ' + [regex]::Escape($Map))) { $loaded = $true; break }
        }
    }
    if (-not $loaded) { throw "地图没加载：$Map" }
    $proc = $null
    for ($k = 0; $k -lt 60; $k++) { Start-Sleep -Seconds 1; $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1; if ($proc -and $proc.MainWindowHandle -ne 0) { break } }
    [R475Curve]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R475Curve]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 18
    foreach ($l in $levels) {
        [R475Curve]::Tap($l.key, 0x43)
        Start-Sleep -Seconds 8
        [R475Curve]::Force($proc.MainWindowHandle)
        Start-Sleep -Milliseconds 400
        $p = Join-Path $OutDir ("{0}_min{1}_max{2}.png" -f $Tag, $l.min, $l.max)
        if (-not (Save-Shot $proc.MainWindowHandle $p)) { throw "截图失败 $p" }
        Write-Output ("SHOT=$p")
    }
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
