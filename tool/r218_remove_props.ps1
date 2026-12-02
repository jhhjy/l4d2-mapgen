# R204：台板静态件机位截图
# 用途：验证 4 个 prop_static 是否贴板、是否悬空、是否挡走线。
# 机制：F9 绑定 noclip + setpos + setang；F10 绑定 jpeg 截图。
# 用法：pwsh -File tool/r204_static_view.ps1 -Pos "2240 1640 100" -Ang "-8 180 0" -Out "r204_static_west.png"
param(
    [string]$Map = 'maze_alone',
    [string]$Pos = '2240 1640 100',
    [string]$Ang = '-8 180 0',
    [string]$Out = 'r204_static_view.png'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = Join-Path $gdir 'left4dead2\cfg\r218_remove_props.cfg'
# jpeg 名不能带扩展名，这里统一用固定基名，再按时间戳取最新
$base = 'r218_remove_props'
$shots = Join-Path $gdir 'left4dead2\screenshots'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R204StaticView {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool c);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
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

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
# 清掉上次同名截图，避免把旧图当新图
Get-ChildItem -LiteralPath $shots -Filter "$base*.jpg" -ErrorAction SilentlyContinue | Remove-Item -Force
$cfgText = @(
    '// R204 TEMP STATIC PROP VIEW',
    ('bind F9 "sv_cheats 1;god;noclip;ent_remove_all prop_static;ent_remove_all prop_dynamic;setpos ' + $Pos + ';setang ' + $Ang + ';cl_showpos 1"'),
    ('bind F10 "jpeg ' + $base + '"')
) -join "`r`n"
Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

try {
    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
        '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
        '-condebug','-nopause','-nocef','+exec','r218_remove_props.cfg','+map',$Map,'coop'
    ) -WorkingDirectory $gdir | Out-Null

    $loaded = $false
    for ($i = 0; $i -lt 250; $i++) {
        Start-Sleep -Milliseconds 400
        if (Test-Path -LiteralPath $log) {
            $tail = Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
            if ($tail -match ('Map: ' + [regex]::Escape($Map))) { $loaded = $true; break }
        }
    }
    if (-not $loaded) { throw '地图没加载' }
    $proc = $null
    for ($k = 0; $k -lt 60; $k++) {
        Start-Sleep -Seconds 1
        $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($proc -and $proc.MainWindowHandle -ne 0) { break }
    }
    if (-not $proc) { throw '游戏进程没起来' }
    [R204StaticView]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [R204StaticView]::Force($proc.MainWindowHandle)
    Start-Sleep -Seconds 15

    [R204StaticView]::Tap(0x78, 0x43)
    Start-Sleep -Seconds 5
    [R204StaticView]::Tap(0x79, 0x44)
    Start-Sleep -Seconds 4
    $latest = Get-ChildItem -LiteralPath $shots -Filter "$base*.jpg" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $latest) { throw 'jpeg 没写出截图' }
    Copy-Item -LiteralPath $latest.FullName -Destination (Join-Path "$root\reports" $Out) -Force
    Write-Output ('SHOT=' + $latest.Name + ' -> ' + $Out)
    $tail = Get-Content -LiteralPath $log -Tail 12 -ErrorAction SilentlyContinue | Out-String
    Write-Output ('ERRTAIL=' + ($tail -replace "`r`n", ' | '))
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}



