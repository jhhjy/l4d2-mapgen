# =====================================================================
# r505_nav_cams.ps1 —— 按 NAV 抽样机位批量实拍（长视线版）
# =====================================================================
# 机位来源：tool/r505_nav_cams.py 输出的 JSON（最远点采样 + 顺走廊朝向）。
# 为什么要它：出生点水平看出去只有黑帧（视野被近墙截断），拿它当验收机位
#   会把「拍不到」误判成「做得不好」。按 NAV 抽到大图各处、朝长走廊看，
#   才能一次看清雾、光照纵深、材质与道具密度。
# 键位：F5..F10 依次对应 JSON 里的第 1..6 个机位（cfg 里先 unbind 再 bind）。
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$CamJson,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [Parameter(Mandatory = $true)][string]$Tag
)
$ErrorActionPreference = 'Stop'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $gdir 'left4dead2\console.log'
$cfg = Join-Path $gdir 'left4dead2\cfg\r505_nav_cams.cfg'
if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }

$cams = Get-Content -LiteralPath $CamJson -Raw -Encoding UTF8 | ConvertFrom-Json
if ($cams.Count -gt 6) { $cams = $cams[0..5] }

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System; using System.Runtime.InteropServices;
public class R505Cam {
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
    $r = New-Object R505Cam+RECT
    if (-not [R505Cam]::GetWindowRect($Hwnd, [ref]$r)) { return $false }
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    $bmp = [System.Drawing.Bitmap]::new($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    try { $ok = [R505Cam]::PrintWindow($Hwnd, $hdc, 2) } finally { $g.ReleaseHdc($hdc) }
    if (-not $ok) { $g.Dispose(); $bmp.Dispose(); return $false }
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $true
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }

# 每个机位一条 bind：先解锁 cheat，再 noclip 定位并给朝向，最后开坐标显示方便核对
$lines = @('// R505 NAV 机位批量实拍（键位 F5..F10）')
$vks = @(0x74, 0x75, 0x76, 0x77, 0x78, 0x79)
for ($i = 0; $i -lt $cams.Count; $i++) {
    $c = $cams[$i]
    $fkey = 'F' + (5 + $i)
    $lines += ('unbind ' + $fkey)
    $lines += ('bind ' + $fkey + ' "sv_cheats 1;noclip;setpos ' + $c.x + ' ' + $c.y + ' ' + $c.z + ';setang ' + $c.pitch + ' ' + $c.yaw + ' 0;cl_showpos 1"')
}
Set-Content -LiteralPath $cfg -Value ($lines -join "`r`n") -Encoding UTF8

try {
    $launchArgs = @('-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+exec', 'r505_nav_cams.cfg', '+map', $Map, 'coop')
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
    [R505Cam]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R505Cam]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 16

    $pre = Get-Content -LiteralPath $log -Tail 160 -ErrorAction SilentlyContinue | Out-String
    $fatal = ($pre -split "`n") | Where-Object { $_ -cmatch 'Host_Error|Engine Error|CMapLoaderHelper' }
    if ($fatal) { throw ("控制台有致命错误，拒绝键控：`n" + ($fatal -join "`n")) }

    for ($i = 0; $i -lt $cams.Count; $i++) {
        $c = $cams[$i]
        [R505Cam]::Tap($vks[$i], 0x43 + $i)
        Start-Sleep -Seconds 4
        [R505Cam]::Force($proc.MainWindowHandle)
        Start-Sleep -Milliseconds 800
        $p = Join-Path $OutDir ("{0}_a{1}.png" -f $Tag, $c.area)
        if (-not (Save-Shot $proc.MainWindowHandle $p)) { throw "截图失败 $p" }
        Write-Output ("SHOT=$p  area=$($c.area) chain=$($c.chain)")
    }
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
