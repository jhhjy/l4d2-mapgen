# =====================================================================
# r478_sea_shots.ps1 —— 一次启动、三个机位、专拍「海面」
# =====================================================================
# 为什么重写而不是复用 r475_cam_shots.ps1：
#   r475 一次启动只按一个键、只出一张图；上一轮为了拍海面重开三次游戏，
#   三次的天气/光照相位不一致，图不可比。这里改成「一次会话、三个预设机位」，
#   三个 bind 各自带完整的 sv_cheats + noclip + setpos + setang，互不依赖状态。
#
# 机位依据（gen_cruise.mjs 几何常量）：
#   船体 x∈[-2560,2560]，半宽 W=768，露天甲板 Z_D3=640，海面 SEA_Z=-96，
#   水面刷体 ±3600。所以「船体侧影 + 水线」在 y≈-2000 处侧看最清楚；
#   「开阔海 + 地平线」要贴水面近水平（掠射角才出反射）；「全景」要高抬。
#
# 用法：
#   pwsh -NoProfile -File tool\r478_sea_shots.ps1 -Map all15_cruise_r477s_c1 `
#     -OutDir D:\L4D2_Work\shots\r478_sea
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$OutDir,
    # 每次按完键等多久（秒）：等水面反射与光照贴图收敛
    [int]$SettleSeconds = 6
)
$ErrorActionPreference = 'Stop'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$steam = 'C:\Program Files (x86)\Steam\steam.exe'
$log = Join-Path $gdir 'left4dead2\console.log'
$cfg = Join-Path $gdir 'left4dead2\cfg\r480_water.cfg'

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R478Cam {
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

function Save-WindowShot([IntPtr]$Hwnd, [string]$Path) {
    $r = New-Object R478Cam+RECT
    if (-not [R478Cam]::GetWindowRect($Hwnd, [ref]$r)) { return $false }
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    if ($w -le 0 -or $h -le 0) { return $false }
    $bmp = [System.Drawing.Bitmap]::new($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    try { $ok = [R478Cam]::PrintWindow($Hwnd, $hdc, 2) } finally { $g.ReleaseHdc($hdc) }
    if (-not $ok) { $g.Dispose(); $bmp.Dispose(); return $false }
    $dir = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $true
}

# 三个机位：文件名、坐标、朝向、说明（说明写进日志，方便以后复盘）
$views = @(
    @{ Name = 'S1_waterline'; Pos = '0 -2000 320';  Ang = '14 90 0';  Desc = '船体侧面 + 吃水线，验证水面与船壳交界' },
    @{ Name = 'S2_open_sea';  Pos = '0 -1500 200';  Ang = '-2 270 0'; Desc = '贴水面近水平掠射，验证反射与地平线' },
    @{ Name = 'S3_aerial';    Pos = '0 -2800 1300'; Ang = '33 90 0';  Desc = '空中全景，验证水面整体与天空关系' }
)

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }

# 一键一键位：每个 bind 都自带完整前置，避免第二次按 F10 时 sv_cheats 已被关
$cfgLines = @('// R478 海面三机位：只绑定 F9/F10/F11，不绑任何截图热键')
$vks = @('F9', 'F10', 'F11')
# 关键：noclip 是「切换」而不是「置为开」，第二、三键再写 noclip 会把它关掉，
# 上一轮就是这样在 S2 掉进海里被淹死（日志 Damage Taken from "world" 99 / 你死了）。
# 所以 noclip 只在第一键里出现一次，后两键只做传送。
for ($i = 0; $i -lt $views.Count; $i++) {
    $v = $views[$i]
    if ($i -eq 0) {
        $cfgLines += ('bind ' + $vks[$i] + ' "sv_cheats 1;god 1;noclip;setpos ' + $v.Pos + ';setang ' + $v.Ang + ';cl_showpos 0;r_drawviewmodel 0;mat_info"')
    }
    else {
        $cfgLines += ('bind ' + $vks[$i] + ' "god 1;setpos ' + $v.Pos + ';setang ' + $v.Ang + ';cl_showpos 0;r_drawviewmodel 0;mat_info"')
    }
}
$cfgLines += 'con_filter_enable 0'
$cfgLines += 'cvarlist r_water'
Set-Content -LiteralPath $cfg -Value ($cfgLines -join "`r`n") -Encoding UTF8

try {
    # 关键：不要带 -w/-h 分辨率覆盖。本机一旦在启动时报新分辨率，引擎会走
    # 「Redownloading all lightmaps」并整图全黑（官方图同样中招，已实测 avg 5.9）。
    # 去掉 -w/-h 后同一张图 avg 137，正常。窗口尺寸改用 SetWindowPos 在加载后调。
    Start-Process -FilePath $steam -ArgumentList @(
        '-applaunch', '550', '-condebug', '-nopause', '-nocef',
        '+exec', 'r480_water.cfg', '+r_waterforceexpensive', '1', '+r_waterdrawreflection', '1', '+r_waterdrawreflectworld', '1', '+r_waterdrawrefract', '1', '+map', $Map, 'coop'
    ) | Out-Null

    $loaded = $false
    for ($i = 0; $i -lt 300; $i++) {
        Start-Sleep -Milliseconds 400
        if (Test-Path -LiteralPath $log) {
            $tail = Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
            if ($tail -match ('Map: ' + [regex]::Escape($Map))) { $loaded = $true; break }
        }
    }
    if (-not $loaded) { throw "地图没加载：$Map" }

    $proc = $null
    for ($k = 0; $k -lt 90; $k++) {
        Start-Sleep -Seconds 1
        $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($proc -and $proc.MainWindowHandle -ne 0) { break }
    }
    if (-not $proc) { throw '游戏进程没起来' }
    [R478Cam]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R478Cam]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 16

    # 键控前闸门：console.log 有致命错误就不按键（用户定的硬规矩）
    $pre = Get-Content -LiteralPath $log -Tail 200 -ErrorAction SilentlyContinue | Out-String
    $fatal = ($pre -split "`n") | Where-Object { $_ -cmatch 'Host_Error|Engine Error|CMapLoaderHelper|Failed to load' }
    if ($fatal) { throw ("控制台有致命错误，拒绝键控：`n" + ($fatal -join "`n")) }
    $missing = ($pre -split "`n") | Where-Object { $_ -cmatch 'Material.*not found|Unable to load' }
    if ($missing) { Write-Output ('WARN_MATERIAL=' + ($missing -join ' | ')) }

    $hot = @(@{vk = 0x78; sc = 0x43 }, @{vk = 0x79; sc = 0x44 }, @{vk = 0x7A; sc = 0x57 })  # F9 / F10 / F11
    for ($i = 0; $i -lt $views.Count; $i++) {
        $v = $views[$i]
        [R478Cam]::Force($proc.MainWindowHandle)
        Start-Sleep -Milliseconds 500
        [R478Cam]::Tap($hot[$i].vk, $hot[$i].sc)
        Start-Sleep -Seconds $SettleSeconds
        [R478Cam]::Force($proc.MainWindowHandle)
        Start-Sleep -Milliseconds 700
        $path = Join-Path (Join-Path $OutDir 'frames') ($v.Name + '.png')
        if (-not (Save-WindowShot $proc.MainWindowHandle $path)) { throw ('截图失败：' + $v.Name) }
        Write-Output ('SHOT=' + $path + '  # ' + $v.Desc + '  pos=' + $v.Pos + ' ang=' + $v.Ang)
    }
    $tail = Get-Content -LiteralPath $log -Tail 10 -ErrorAction SilentlyContinue | Out-String
    Write-Output ('LOGTAIL=' + ($tail -replace "`r`n", ' | '))
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
