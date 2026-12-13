# =====================================================================
# r475_spawn_views.ps1 —— 出生点三视角（不动坐标，只转朝向）
# =====================================================================
# 背景（本轮实测结论）：用户给的三个机位坐标在本版几何里落进了实心体
#   （甲板 -2200,0,688 被顶到 686 脚底、货舱 -2200,0,56 整帧全黑且只看得见队友名牌），
#   直接沿用会把「黑屏」当成审美结论。改用出生点当机位：
#   出生点本身是设计好的观察点（railing / hazard / funnel 都在视野里），
#   前后两版只改材质/光照/后期，同一出生点同一朝向即可严格对照。
#
# 三次朝向：F9=90°（横看舷侧栏杆）F10=0°（沿船长向前）F11=270°（看船尾方向）
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [Parameter(Mandatory = $true)][string]$Tag,
    [string[]]$Extra = @()
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $gdir 'left4dead2\console.log'
$cfg = Join-Path $gdir 'left4dead2\cfg\r475_spawn_views.cfg'
if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System; using System.Runtime.InteropServices;
public class R475Sv {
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
    $r = New-Object R475Sv+RECT
    if (-not [R475Sv]::GetWindowRect($Hwnd, [ref]$r)) { return $false }
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    $bmp = [System.Drawing.Bitmap]::new($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    try { $ok = [R475Sv]::PrintWindow($Hwnd, $hdc, 2) } finally { $g.ReleaseHdc($hdc) }
    if (-not $ok) { $g.Dispose(); $bmp.Dispose(); return $false }
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $true
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }

# 只改朝向，不动 setpos：出生点本身就是设计好的观察点
$cfgText = @(
    '// R475 出生点三视角：F9/F10/F11 只改朝向'
    'bind F9 "sv_cheats 1;setang 0 90 0;cl_showpos 1"'
    'bind F10 "sv_cheats 1;setang 0 0 0;cl_showpos 1"'
    'bind F11 "sv_cheats 1;setang 0 270 0;cl_showpos 1"'
) -join "`r`n"
Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

$extraArgs = @()
foreach ($e in $Extra) { $extraArgs += ($e -split ';') }

try {
    $launchArgs = @('-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef') + $extraArgs + @('+exec', 'r475_spawn_views.cfg', '+map', $Map, 'coop')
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
    [R475Sv]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R475Sv]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 16

    $pre = Get-Content -LiteralPath $log -Tail 160 -ErrorAction SilentlyContinue | Out-String
    $fatal = ($pre -split "`n") | Where-Object { $_ -cmatch 'Host_Error|Engine Error|CMapLoaderHelper' }
    if ($fatal) { throw ("控制台有致命错误，拒绝键控：`n" + ($fatal -join "`n")) }

    $keys = @(@{ vk = 0x78; name = 'yaw90' }, @{ vk = 0x79; name = 'yaw0' }, @{ vk = 0x7A; name = 'yaw270' })
    foreach ($k in $keys) {
        [R475Sv]::Tap($k.vk, 0x43)
        Start-Sleep -Seconds 6
        [R475Sv]::Force($proc.MainWindowHandle)
        Start-Sleep -Milliseconds 500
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
