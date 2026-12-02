# R222：重跑 nav_generate + nav_save，确认引擎把导航数据写回 BSP。
# 背景：只生成独立 .nav、不执行 nav_save 时，装进 VPK 会在 Host_NewGame 后报
#       CMapLoadHelper::Init unable to open maps/maze_alone.bsp，并掉回主菜单。
param(
  [string]$Map = 'maze_alone',
  [int]$WaitSeconds = 110
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$bsp = "$gdir\left4dead2\maps\$Map.bsp"
$nav = "$gdir\left4dead2\maps\$Map.nav"
$cfg = Join-Path $gdir 'left4dead2\cfg\r222_nav.cfg'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class NavCap222 {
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
Start-Sleep -Seconds 3
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
$before = (Get-Item -LiteralPath $bsp).Length
Write-Output ("BSP_BEFORE=" + $before)

try {
  $cfgText = @(
    '// R222 TEMP NAV GENERATE + SAVE',
    'bind F9 "sv_cheats 1;nav_generate;nav_save"'
  ) -join "`r`n"
  Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r222_nav.cfg','+map',$Map,'coop'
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

  $spawned = $false
  for ($j = 0; $j -lt 120; $j++) {
    Start-Sleep -Seconds 1
    $tail = Get-Content -LiteralPath $log -Tail 60 -ErrorAction SilentlyContinue | Out-String
    if ($tail -match 'MAZE_SPAWN_START') { $spawned = $true; break }
  }
  if (-not $spawned) { throw '玩家没生成，nav_generate 不触发' }
  Start-Sleep -Seconds 6
  $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $proc) { throw '游戏进程没起来' }
  [NavCap222]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
  [NavCap222]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800

  [NavCap222]::Tap(0x78, 0x43)
  Write-Output ('NAV_TRIGGERED_AT=' + (Get-Date -Format 'HH:mm:ss'))
  Start-Sleep -Seconds $WaitSeconds

  $tail = Get-Content -LiteralPath $log -Tail 120 -ErrorAction SilentlyContinue | Out-String
  Write-Output '--- CONSOLE TAIL ---'
  Write-Output $tail
}
finally {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 3
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}

$after = (Get-Item -LiteralPath $bsp).Length
$navLen = (Get-Item -LiteralPath $nav).Length
Write-Output ("BSP_AFTER=" + $after + " DELTA=" + ($after - $before))
Write-Output ("NAV_AFTER=" + $navLen)
Write-Output ("BSP_SHA=" + (Get-FileHash -LiteralPath $bsp -Algorithm SHA256).Hash)
Write-Output ("NAV_SHA=" + (Get-FileHash -LiteralPath $nav -Algorithm SHA256).Hash)
