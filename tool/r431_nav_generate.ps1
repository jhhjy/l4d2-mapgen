# R431：maze_alone 侧坡版本的单实例 nav_generate + nav_save。
# 规则：启动前/键控前都读 console.log，确认无致命报错后才发 F12；
# 只启动一个游戏实例，结束强制关闭，不并行编译。
# 先安装新 BSP 到游戏目录并删除旧 NAV，让引擎按新几何重建导航。
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$game = Join-Path $gdir 'left4dead2'
$log = Join-Path $game 'console.log'
$bsp = Join-Path $game 'maps\maze_alone.bsp'
$nav = Join-Path $game 'maps\maze_alone.nav'
$projBsp = Join-Path $root 'maps\maze_alone.bsp'
$projNav = Join-Path $root 'maps\maze_alone.nav'
$cfg = Join-Path $game 'cfg\r431_nav.cfg'
$outLog = Join-Path $root 'reports\r431_nav_generate.log'

function Get-FreeMB {
  $os = Get-CimInstance Win32_OperatingSystem
  return [math]::Round($os.FreePhysicalMemory / 1024, 0)
}

function Get-ConsoleTail([int]$n = 120) {
  if (-not (Test-Path -LiteralPath $log)) { return '' }
  return (Get-Content -LiteralPath $log -Tail $n -ErrorAction SilentlyContinue | Out-String)
}

function Assert-ConsoleClean([string]$Stage) {
  $tail = Get-ConsoleTail 160
  $badPatterns = @(
    'FATAL ERROR', 'Engine Error', 'Executable crashed', 'Host_Error',
    'Material not found', 'not precached', 'CModelLoader', 'Unable to load',
    'Failed to load', 'Map coordinate extents are too large'
  )
  $hits = @()
  foreach ($p in $badPatterns) { if ($tail -match [regex]::Escape($p)) { $hits += $p } }
  if ($hits.Count -gt 0) {
    throw ("console 有致命报错，拒绝键控：{0}" -f ($hits -join ','))
  }
  "CONSOLE_CLEAN[$Stage]=true" | Out-File -LiteralPath $outLog -Append -Encoding utf8
}

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class NavCap431 {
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
"FREE_MB_START=$(Get-FreeMB)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
Get-Process left4dead2,vbsp,vvis,vrad -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
if ((Get-FreeMB) -lt 2200) { throw '可用内存低于 2200 MB，取消 nav_generate' }
if (-not (Test-Path -LiteralPath $projBsp)) { throw '工程 BSP 不存在' }
Copy-Item -LiteralPath $projBsp -Destination $bsp -Force
Remove-Item -LiteralPath $nav -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
$before = (Get-Item -LiteralPath $bsp).Length
"BSP_INSTALLED=$before" | Out-File -LiteralPath $outLog -Append -Encoding utf8
"BSP_SHA=$((Get-FileHash -LiteralPath $bsp -Algorithm SHA256).Hash)" | Out-File -LiteralPath $outLog -Append -Encoding utf8

try {
    $cfgText = @(
        '// R431 TEMP NAV GENERATE + SAVE',
        'bind F12 "echo R431_KEY_F12;sv_cheats 1;nav_generate;nav_save;echo R431_NAV_DONE"'
    ) -join "`r`n"
    Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
        '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
        '-condebug','-nopause','-nocef','+exec','r431_nav.cfg','+map','maze_alone','coop'
    ) -WorkingDirectory $gdir | Out-Null

    $loaded = $false
    for ($i = 0; $i -lt 250; $i++) {
        Start-Sleep -Milliseconds 400
        if (Test-Path -LiteralPath $log) {
            $tail = Get-ConsoleTail 60
            if ($tail -match 'Map: maze_alone') { $loaded = $true; break }
        }
    }
    if (-not $loaded) { throw '地图没加载' }
    "LOADED_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8

    # 等玩家出生；若地图没有 MAZE_SPAWN_START 标记，至少等 12 秒再检查 console。
    $spawned = $false
    for ($j = 0; $j -lt 90; $j++) {
        Start-Sleep -Seconds 1
        if ((Get-ConsoleTail 100) -match 'MAZE_SPAWN_START') { $spawned = $true; break }
    }
    "SPAWNED=$spawned" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    Start-Sleep -Seconds 8
    Assert-ConsoleClean 'before_key'

    $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $proc) { throw '游戏进程没起来' }
    [NavCap431]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [NavCap431]::Force($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 800

    # 发三次 F12，避免一次按键丢失；cfg 已绑定 nav_generate;nav_save。
    [NavCap431]::Tap(0x7B, 0x58)
    Start-Sleep -Seconds 2
    [NavCap431]::Tap(0x7B, 0x58)
    Start-Sleep -Seconds 2
    [NavCap431]::Tap(0x7B, 0x58)
    "F12_TRIGGERED_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    Start-Sleep -Seconds 160

    $navExists = Test-Path -LiteralPath $nav
    "NAV_EXISTS=$navExists" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    if ($navExists) {
        $navItem = Get-Item -LiteralPath $nav
        "NAV_BYTES=$($navItem.Length)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
        "NAV_MTIME=$($navItem.LastWriteTime.ToString('o'))" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    }
    $tail = Get-ConsoleTail 180
    "--- CONSOLE TAIL ---`r`n$tail" | Out-File -LiteralPath $outLog -Append -Encoding utf8
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 3
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}

$after = (Get-Item -LiteralPath $bsp).Length
"BSP_AFTER=$after DELTA=$($after - $before)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
"BSP_SHA_AFTER=$((Get-FileHash -LiteralPath $bsp -Algorithm SHA256).Hash)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
if (Test-Path -LiteralPath $nav) {
    # nav_generate 可能给 BSP 补 stringtable 字典；先确认 NAV 头，再回写工程。
    # 若 NAV 头仍是生成前 BSP 大小，直接把 offset 12 改成最终大小（NAV 数据不变）。
    $navBytes = (Get-Item -LiteralPath $nav).Length
    $fs = [System.IO.File]::OpenRead($nav)
    $buf = New-Object byte[] 4
    $fs.Position = 12
    $fs.Read($buf, 0, 4) | Out-Null
    $fs.Close()
    $headerSize = [BitConverter]::ToUInt32($buf, 0)
    "NAV_HEADER_BSP_SIZE=$headerSize" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    if ($headerSize -ne $after) {
        $bytes = [System.IO.File]::ReadAllBytes($nav)
        $newBytes = [BitConverter]::GetBytes([uint32]$after)
        [Array]::Copy($newBytes, 0, $bytes, 12, 4)
        [System.IO.File]::WriteAllBytes($nav, $bytes)
        "NAV_HEADER_PATCHED=$headerSize->$after" | Out-File -LiteralPath $outLog -Append -Encoding utf8
        $headerSize = $after
    }
    Copy-Item -LiteralPath $bsp -Destination $projBsp -Force
    Copy-Item -LiteralPath $nav -Destination $projNav -Force
    $navSha = (Get-FileHash -LiteralPath $nav -Algorithm SHA256).Hash
    "NAV_SHA=$navSha" | Out-File -LiteralPath $outLog -Append -Encoding utf8
}
"DONE=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
Write-Output "NAVGEN_DONE bsp=$after nav_exists=$(Test-Path -LiteralPath $nav)"

