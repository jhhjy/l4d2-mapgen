# =====================================================================
# r505_cam_probe.ps1 —— 通用「按键即机位」探针（一个进程内拍多张）
# =====================================================================
# 用法：-Cams "名1=命令串1|名2=命令串2|..."，键位按顺序 F9/F10/F11/F12/F5..F8
# 命令串里自己写 sv_cheats 1;setpos ...;setang ...;cl_showpos 1
# 为什么单独做：r505_fog_probe 的机位写死在 cfg 里，诊断「某区是否根本没光」
# 时需要临时改坐标，每次都改脚本不现实。
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [Parameter(Mandatory = $true)][string]$Tag,
    [Parameter(Mandatory = $true)][string]$Cams
)
$ErrorActionPreference = 'Stop'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $gdir 'left4dead2\console.log'
$cfg = Join-Path $gdir 'left4dead2\cfg\r505_cam_probe.cfg'
if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }

Add-Type -AssemblyName System.Drawing.Common
Add-Type @"
using System; using System.Runtime.InteropServices;
public class R505Cp {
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
    uint tf = GetWindowThreadProcessId(fg, out p1); uint tt = GetWindowThreadProcessId(h, out p2);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
}
"@

function Save-Shot([IntPtr]$Hwnd, [string]$Path) {
    $r = New-Object R505Cp+RECT
    if (-not [R505Cp]::GetWindowRect($Hwnd, [ref]$r)) { return $false }
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    $bmp = [System.Drawing.Bitmap]::new($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    try { $ok = [R505Cp]::PrintWindow($Hwnd, $hdc, 2) } finally { $g.ReleaseHdc($hdc) }
    if (-not $ok) { $g.Dispose(); $bmp.Dispose(); return $false }
    $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return $true
}

$vks = @(@{ vk = 0x78; sc = 0x43 }, @{ vk = 0x79; sc = 0x44 }, @{ vk = 0x7A; sc = 0x45 }, @{ vk = 0x7B; sc = 0x46 },
        @{ vk = 0x74; sc = 0x3F }, @{ vk = 0x75; sc = 0x40 }, @{ vk = 0x76; sc = 0x41 }, @{ vk = 0x77; sc = 0x42 })
$items = $Cams -split '\|' | Where-Object { $_ -ne '' }
if ($items.Count -gt $vks.Count) { throw "机位最多 8 个，当前 $($items.Count)" }

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }

$lines = @('// R505 通用机位探针')
for ($i = 0; $i -lt $items.Count; $i++) {
    $name, $cmd = $items[$i] -split '=', 2
    $fkey = @('F9', 'F10', 'F11', 'F12', 'F5', 'F6', 'F7', 'F8')[$i]
    $lines += ('unbind ' + $fkey)
    $lines += ('bind ' + $fkey + ' "' + $cmd + '"')
}
Set-Content -LiteralPath $cfg -Value ($lines -join "`r`n") -Encoding UTF8

try {
    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @('-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720',
        '-noborder', '-novid', '-condebug', '-nopause', '-nocef', '+exec', 'r505_cam_probe.cfg', '+map', $Map, 'coop') -WorkingDirectory $gdir | Out-Null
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
    [R505Cp]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R505Cp]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 18

    $pre = Get-Content -LiteralPath $log -Tail 160 -ErrorAction SilentlyContinue | Out-String
    $fatal = ($pre -split "`n") | Where-Object { $_ -cmatch 'Host_Error|Engine Error' }
    if ($fatal) { throw ("控制台有致命错误，拒绝键控：`n" + ($fatal -join "`n")) }

    for ($i = 0; $i -lt $items.Count; $i++) {
        $name = ($items[$i] -split '=', 2)[0]
        [R505Cp]::Tap($vks[$i].vk, $vks[$i].sc)
        Start-Sleep -Seconds 5
        [R505Cp]::Force($proc.MainWindowHandle)
        Start-Sleep -Milliseconds 900
        $p = Join-Path $OutDir ("{0}_{1}.png" -f $Tag, $name)
        if (-not (Save-Shot $proc.MainWindowHandle $p)) { throw "截图失败 $p" }
        Write-Output ("SHOT=$p")
    }
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
