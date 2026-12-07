# R431：maze_alone 新版台地 NAV 取证——单实例进图后发 F12 执行 nav_analyze。
# 规则：启动前清 console，键控前读 console 确认无致命报错；结束强杀并核对零残留。
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$game = Join-Path $gdir 'left4dead2'
$log = Join-Path $game 'console.log'
$navTxt = Join-Path $game 'maps\maze_alone_nav.txt'
$cfg = Join-Path $game 'cfg\r431_analyze.cfg'
$outLog = Join-Path $root 'reports\r431_nav_analyze.log'
$outTxt = Join-Path $root 'reports\r431_maze_alone_nav.txt'

function Get-FreeMB {
  $os = Get-CimInstance Win32_OperatingSystem
  return [math]::Round($os.FreePhysicalMemory / 1024, 0)
}
function Get-ConsoleTail([int]$n = 120) {
  if (-not (Test-Path -LiteralPath $log)) { return '' }
  return (Get-Content -LiteralPath $log -Tail $n -ErrorAction SilentlyContinue | Out-String)
}
function Assert-ConsoleClean([string]$Stage) {
  $tail = Get-ConsoleTail 200
  $bad = @('FATAL ERROR', 'Engine Error', 'Executable crashed', 'Host_Error',
           'Unable to load', 'Failed to load', 'Map coordinate extents are too large')
  $hits = @()
  foreach ($p in $bad) { if ($tail -match [regex]::Escape($p)) { $hits += $p } }
  if ($hits.Count -gt 0) { throw ("console 有致命报错，拒绝键控：{0}" -f ($hits -join ',')) }
  "CONSOLE_CLEAN[$Stage]=true" | Out-File -LiteralPath $outLog -Append -Encoding utf8
}

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class NavCap431A {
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

"START=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Encoding utf8
if ((Get-FreeMB) -lt 2200) { throw '可用内存低于 2200 MB，取消 nav_analyze' }
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

try {
    $cfgText = @(
        '// R431 TEMP NAV ANALYZE',
        'bind F12 "echo R431_KEY_F12;sv_cheats 1;nav_analyze;echo R431_ANALYZE_SENT"'
    ) -join "`r`n"
    Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8
    Remove-Item -LiteralPath $navTxt -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
        '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
        '-condebug','-nopause','-nocef','+exec','r431_analyze.cfg','+map','maze_alone','coop'
    ) -WorkingDirectory $gdir | Out-Null

    $loaded = $false
    for ($i = 0; $i -lt 250; $i++) {
        Start-Sleep -Milliseconds 400
        if ((Get-ConsoleTail 60) -match 'Map: maze_alone') { $loaded = $true; break }
    }
    if (-not $loaded) { throw '地图没加载' }
    "LOADED_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    Start-Sleep -Seconds 12
    Assert-ConsoleClean 'before_key'

    $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $proc) { throw '游戏进程没起来' }
    [NavCap431A]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [NavCap431A]::Force($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 800
    [NavCap431A]::Tap(0x7B, 0x58)
    Start-Sleep -Seconds 2
    [NavCap431A]::Tap(0x7B, 0x58)
    "F12_TRIGGERED_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8

    # nav_analyze 在大图上要几十秒；最多等 120 秒看 txt 落地。
    $ok = $false
    for ($j = 0; $j -lt 60; $j++) {
        Start-Sleep -Seconds 2
        if (Test-Path -LiteralPath $navTxt) {
            if ((Get-Item -LiteralPath $navTxt).Length -gt 10000) { $ok = $true; break }
        }
    }
    "NAV_TXT_READY=$ok" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    if ($ok) {
        Copy-Item -LiteralPath $navTxt -Destination $outTxt -Force
        "NAV_TXT_BYTES=$((Get-Item -LiteralPath $outTxt).Length)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    }
    "--- CONSOLE TAIL ---`r`n$(Get-ConsoleTail 40)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 3
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
"DONE=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
Write-Output "ANALYZE_DONE nav_txt=$(Test-Path -LiteralPath $outTxt)"
