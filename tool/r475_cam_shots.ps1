# =====================================================================
# r475_cam_shots.ps1 —— 单机位「定坐标截图」（R475 审美尺子专用）
# =====================================================================
# 与 r204_static_view.ps1 的区别（沿用同一套机制，只做参数化与收窄职责）：
#   1) 机位、朝向、输出绝对路径全部走参数，前后两批对比图可以同名不同目录；
#   2) 只用 PrintWindow 抓游戏窗口，一个字节都不落进 left4ded2\screenshots，
#      Steam 图库不会多出任何截图（历史事故：一次塞进去 115 张）；
#   3) 键控前先读 console.log，有致命错误就拒按键，不拿黑屏当成果。
#
# 为什么用 noclip + setpos：
#   setpos 只能把人挪到可站立的位置，甲板边缘/舱口上方会掉下去；
#   noclip 之后 setpos 才是「摄影机」定点，三张图才能严格同机位对比。
#
# 用法：
#   pwsh -NoProfile -File tool\r475_cam_shots.ps1 `
#     -Map all15_cruise_r474a_c1 -Pos "-2200 0 56" -Ang "0 90 0" `
#     -OutPath D:\L4D2_Work\shots\r475_before\cruise_c1.png
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$Pos,
    [Parameter(Mandatory = $true)][string]$Ang,
    [Parameter(Mandatory = $true)][string]$OutPath,
    # 等多久再截图（秒）：等 first-person 渲染、lightmap 全部上完
    [int]$SettleSeconds = 6,
    # 额外启动参数：本机 HDR 通路下室内光图被判为「需重下载」而全黑，
    # 对比拍摄统一加 "+mat_hdr_level 0"（LDR）绕开该引擎行为，两侧设置一致才可比。
    [string[]]$Extra = @()
)
$extraArgs = @()
foreach ($e in $Extra) { $extraArgs += ($e -split ';') }
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $gdir 'left4dead2\console.log'
$cfg = Join-Path $gdir 'left4dead2\cfg\r475_cam_shots.cfg'

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R475Cam {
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

function Save-WindowShot([IntPtr]$Hwnd, [string]$Path) {
    $r = New-Object R475Cam+RECT
    if (-not [R475Cam]::GetWindowRect($Hwnd, [ref]$r)) { return $false }
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    if ($w -le 0 -or $h -le 0) { return $false }
    $bmp = [System.Drawing.Bitmap]::new($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    try { $ok = [R475Cam]::PrintWindow($Hwnd, $hdc, 2) } finally { $g.ReleaseHdc($hdc) }
    if (-not $ok) { $g.Dispose(); $bmp.Dispose(); return $false }
    $dir = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $true
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
# 每次开拍前把旧日志挪走，避免上一张图的报错污染本张图的闸门判定
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }
$cfgText = @(
    '// R475 定机位截图：只绑 F9 到「作弊 + 定点」，不绑任何截图热键'
    ('bind F9 "sv_cheats 1;god;noclip;setpos ' + $Pos + ';setang ' + $Ang + ';cl_showpos 1"')
) -join "`r`n"
Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

try {
    $launchArgs = @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef'
    ) + $extraArgs + @('+exec', 'r475_cam_shots.cfg', '+map', $Map, 'coop')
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
    [R475Cam]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R475Cam]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 14

    # 键控前的控制台闸门：致命错误直接停，不截黑屏
    $pre = Get-Content -LiteralPath $log -Tail 160 -ErrorAction SilentlyContinue | Out-String
    $fatal = ($pre -split "`n") | Where-Object { $_ -cmatch 'Host_Error|Engine Error|CMapLoaderHelper' }
    if ($fatal) { throw ("控制台有致命错误，拒绝键控：`n" + ($fatal -join "`n")) }

    # 只按一次 F9：按两次会把 noclip/god 又切回关，人在空中会下坠，机位就不固定了
    [R475Cam]::Tap(0x78, 0x43)   # F9
    Start-Sleep -Seconds $SettleSeconds
    [R475Cam]::Force($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 600

    if (-not (Save-WindowShot $proc.MainWindowHandle $OutPath)) { throw 'PrintWindow 截图失败' }
    Write-Output ("SHOT=$OutPath")
    $tail = Get-Content -LiteralPath $log -Tail 8 -ErrorAction SilentlyContinue | Out-String
    Write-Output ('LOGTAIL=' + ($tail -replace "`r`n", ' | '))
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
