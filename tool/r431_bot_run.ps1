# R431：maze_alone 新台地 3-BOT 走图回归（探针地图 _r431_bot_probe）
# 规则：先前置清 console；键控前读 console 确认无致命报错；只启一个游戏实例；
#       截图只走 capture-game.ps1（PrintWindow），不用游戏内 screenshot。
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$game = Join-Path $gdir 'left4dead2'
$log = Join-Path $game 'console.log'
$cfg = Join-Path $game 'cfg\r431_bot.cfg'
$nutSrc = Join-Path $root 'tool\r431_bot_probe.nut'
$nutDst = Join-Path $game 'scripts\vscripts\r431_bot_probe.nut'
$probeBsp = Join-Path $root 'maps\_r431_bot_probe.bsp'
$probeNav = Join-Path $root 'maps\_r431_bot_probe.nav'
$gameBsp = Join-Path $game 'maps\_r431_bot_probe.bsp'
$gameNav = Join-Path $game 'maps\_r431_bot_probe.nav'
$outLog = Join-Path $root 'reports\r431_bot_run.log'
$outJson = Join-Path $root 'reports\r431_bot_result.json'

function Get-FreeMB {
  $os = Get-CimInstance Win32_OperatingSystem
  return [math]::Round($os.FreePhysicalMemory / 1024, 0)
}
function Get-ConsoleTail([int]$n = 160) {
  if (-not (Test-Path -LiteralPath $log)) { return '' }
  return (Get-Content -LiteralPath $log -Tail $n -ErrorAction SilentlyContinue | Out-String)
}
function Assert-ConsoleClean([string]$Stage) {
  $tail = Get-ConsoleTail 240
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
public class BotCap431 {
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
if ((Get-FreeMB) -lt 2200) { throw '可用内存低于 2200 MB，取消 BOT 走图' }
if (Get-Process left4dead2,vbsp,vvis,vrad -ErrorAction SilentlyContinue) { throw '有残留进程，拒绝启动' }
Copy-Item -LiteralPath $probeBsp -Destination $gameBsp -Force
Copy-Item -LiteralPath $probeNav -Destination $gameNav -Force
Copy-Item -LiteralPath $nutSrc -Destination $nutDst -Force
"PROBE_INSTALLED bsp=$((Get-Item -LiteralPath $gameBsp).Length) nav=$((Get-Item -LiteralPath $gameNav).Length)" | Out-File -LiteralPath $outLog -Append -Encoding utf8

$result = $null
try {
    # F10 触发：不占用 Steam 默认 F12 截图键，避免污染截图库
    $cfgText = @(
        '// R431 TEMP BOT PROBE',
        'bind F10 "echo R431_KEY_F10;sv_cheats 1;god 1;z_common_limit 0;director_no_specials 1;sb_add;sb_add;sb_add;echo R431_SB_ADD_DONE"',
        'r_drawviewmodel 0',
        'director_stop',
        'z_common_limit 0'
    ) -join "`r`n"
    Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8
    Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
        '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
        '-condebug','-nopause','-nocef','+exec','r431_bot.cfg','+map','_r431_bot_probe','coop'
    ) -WorkingDirectory $gdir | Out-Null

    $loaded = $false; $think = $false
    for ($i = 0; $i -lt 300; $i++) {
        Start-Sleep -Milliseconds 400
        $t = Get-ConsoleTail 120
        $loaded = $t -match 'Map: _r431_bot_probe'
        $think = $t -match 'R431_THINK_START'
        if ($loaded -and $think) { break }
    }
    "LOADED=$loaded THINK=$think AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    if (-not $loaded) { throw '探针地图没载入' }
    if (-not $think) { throw 'VScript 未启动' }
    Start-Sleep -Seconds 3
    Assert-ConsoleClean 'before_key'

    $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $proc) { throw '游戏进程没起来' }
    [BotCap431]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [BotCap431]::Force($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 800
    [BotCap431]::Tap(0x79, 0x44)   # F10
    "F10_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8

    $seen = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 500
        if ((Get-ConsoleTail 200) -match 'R431_KEY_F10') { $seen = $true; break }
    }
    if (-not $seen) { throw 'F10 未触发，拒绝盲等' }

    $full = $false
    for ($i = 0; $i -lt 90; $i++) {
        Start-Sleep -Seconds 1
        if ((Get-ConsoleTail 300) -match 'R431_FULL_TEAM') { $full = $true; break }
    }
    "FULL_TEAM=$full AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    if (-not $full) { throw '3 个 BOT 未全部登记' }

    # 给 90 秒走图窗口：从大厅南侧地面到台面只有约 250 单位 + 224 梯段
    Start-Sleep -Seconds 90
    Assert-ConsoleClean 'before_capture'
    & pwsh -NoProfile -File (Join-Path $root 'tool\capture-game.ps1') -Once -OutDir 'D:\L4D2_Work\shots' | Out-Null
    "CAPTURE_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8

    # 解析坐标：每只 BOT 的 max z 与是否进入台面 bbox
    $text = ''
    if (Test-Path -LiteralPath $log) { $text = Get-Content -LiteralPath $log -Raw }
    Copy-Item -LiteralPath $log -Destination (Join-Path $root 'reports\r431_bot_console.log') -Force
    $rows = [regex]::Matches($text, 'R431_POS t=([\d.]+) i=(-?\d+) (HOST|BOT) aid=(-?\d+) x=(-?[\d.]+) y=(-?[\d.]+) z=(-?[\d.]+)')
    $byBot = @{}
    foreach ($m in $rows) {
        $idx = [int]$m.Groups[2].Value
        if ($idx -lt 0) { continue }
        $x = [double]$m.Groups[5].Value; $y = [double]$m.Groups[6].Value; $z = [double]$m.Groups[7].Value
        if (-not $byBot.ContainsKey($idx)) { $byBot[$idx] = @{ maxZ = $z; onDeck = $false; lastX = $x; lastY = $y; lastZ = $z; samples = 0 } }
        $r = $byBot[$idx]
        $r.samples++
        $r.lastX = $x; $r.lastY = $y; $r.lastZ = $z
        if ($z -gt $r.maxZ) { $r.maxZ = $z }
        if ($z -ge 88 -and $x -ge 1792 -and $x -le 2560 -and $y -ge 1536 -and $y -le 2304) { $r.onDeck = $true }
    }
    $bots = @()
    foreach ($k in ($byBot.Keys | Sort-Object)) {
        $r = $byBot[$k]
        $bots += [pscustomobject]@{ idx = $k; samples = $r.samples; max_z = [math]::Round($r.maxZ, 2); on_deck = $r.onDeck; last = "$([math]::Round($r.lastX,1)),$([math]::Round($r.lastY,1)),$([math]::Round($r.lastZ,1))" }
    }
    $reached = @($bots | Where-Object { $_.on_deck }).Count
    $result = [pscustomobject]@{
        round = 'R431'
        probe = '_r431_bot_probe'
        bots = $bots
        bots_total = $bots.Count
        bots_on_deck = $reached
        pass = ($bots.Count -eq 3 -and $reached -eq 3)
        deck_bbox = @(1792, 1536, 2560, 2304)
        finished = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
    }
    $result | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $outJson -Encoding utf8
    "RESULT bots=$($bots.Count) on_deck=$reached pass=$($result.pass)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 3
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $gameBsp -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $gameNav -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $nutDst -Force -ErrorAction SilentlyContinue
}
"DONE=$(Get-Date -Format o) PROC=$(@(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
Write-Output "BOT_DONE pass=$($result.pass) on_deck=$($result.bots_on_deck)/$($result.bots_total)"
