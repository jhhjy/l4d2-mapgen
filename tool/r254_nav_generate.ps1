# R254：maze_alone 楼梯井后单实例 nav_generate + nav_save。
# 复用 R222 的窗口/按键方案，但把触发键改成 F12，避免 config.cfg 的 F9 被 r61_view_b 占用。
# 只启动一个游戏实例；结束时关闭游戏，不并行编译。
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$game = Join-Path $gdir 'left4dead2'
$log = Join-Path $game 'console.log'
$bsp = Join-Path $game 'maps\maze_alone.bsp'
$nav = Join-Path $game 'maps\maze_alone.nav'
$cfg = Join-Path $game 'cfg\r254_nav.cfg'
$outLog = Join-Path $root 'reports\r254_nav_generate.log'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class NavCap254 {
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
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
$before = (Get-Item -LiteralPath $bsp).Length
"BSP_BEFORE=$before" | Out-File -LiteralPath $outLog -Append -Encoding utf8
if (Test-Path -LiteralPath $nav) { Remove-Item -LiteralPath $nav -Force }

try {
    $cfgText = @(
        '// R254 TEMP NAV GENERATE + SAVE',
        'bind F12 "echo R254_KEY_F12;sv_cheats 1;nav_generate;nav_save;echo R254_NAV_DONE"'
    ) -join "`r`n"
    Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
        '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
        '-condebug','-nopause','-nocef','+exec','r254_nav.cfg','+map','maze_alone','coop'
    ) -WorkingDirectory $gdir | Out-Null

    $loaded = $false
    for ($i = 0; $i -lt 250; $i++) {
        Start-Sleep -Milliseconds 400
        if (Test-Path -LiteralPath $log) {
            $tail = Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
            if ($tail -match 'Map: maze_alone') { $loaded = $true; break }
        }
    }
    if (-not $loaded) { throw '地图没加载' }
    "LOADED_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8

    $spawned = $false
    for ($j = 0; $j -lt 90; $j++) {
        Start-Sleep -Seconds 1
        $tail = Get-Content -LiteralPath $log -Tail 80 -ErrorAction SilentlyContinue | Out-String
        if ($tail -match 'MAZE_SPAWN_START') { $spawned = $true; break }
    }
    "SPAWNED=$spawned" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    Start-Sleep -Seconds 8

    $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $proc) { throw '游戏进程没起来' }
    [NavCap254]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
    [NavCap254]::Force($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 800

    [NavCap254]::Tap(0x7B, 0x58)
    Start-Sleep -Seconds 2
    [NavCap254]::Tap(0x7B, 0x58)
    Start-Sleep -Seconds 2
    [NavCap254]::Tap(0x7B, 0x58)
    "F12_TRIGGERED_AT=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    Start-Sleep -Seconds 150

    $navExists = Test-Path -LiteralPath $nav
    "NAV_EXISTS=$navExists" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    if ($navExists) {
        $navItem = Get-Item -LiteralPath $nav
        "NAV_BYTES=$($navItem.Length)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
        "NAV_MTIME=$($navItem.LastWriteTime.ToString('o'))" | Out-File -LiteralPath $outLog -Append -Encoding utf8
    }
    $tail = Get-Content -LiteralPath $log -Tail 160 -ErrorAction SilentlyContinue | Out-String
    "--- CONSOLE TAIL ---`r`n$tail" | Out-File -LiteralPath $outLog -Append -Encoding utf8
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 3
    Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}

$after = (Get-Item -LiteralPath $bsp).Length
"BSP_AFTER=$after DELTA=$($after - $before)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
"BSP_SHA=$((Get-FileHash -LiteralPath $bsp -Algorithm SHA256).Hash)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
if (Test-Path -LiteralPath $nav) {
    "NAV_SHA=$((Get-FileHash -LiteralPath $nav -Algorithm SHA256).Hash)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
}
"DONE=$(Get-Date -Format o)" | Out-File -LiteralPath $outLog -Append -Encoding utf8
Write-Output "NAVGEN_DONE bsp=$after nav_exists=$(Test-Path -LiteralPath $nav)"
