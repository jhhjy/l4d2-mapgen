# R226：正确地把 BOT 放到楼梯脚，再验证它们能否走上走道。
# 关键：sb_add 只在地图真实出生点生成 BOT，不会跟随 setpos；必须用 sb_takecontrol
# 切到每个 BOT 后单独 setpos，才能把它们搬下来。
param(
  [string]$Map = 'maze_alone',
  [string]$OutA = 'r226_bot_20s.png',
  [string]$OutB = 'r226_bot_40s.png',
  [string]$OutC = 'r226_bot_60s.png'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = Join-Path $gdir 'left4dead2\cfg\r226_bot_stair_teleport.cfg'
. "$root\tool\no_steam_capture.ps1"

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class BotStair226 {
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

$cfgText = @(
  '// R226 TEMP BOT STAIR TELEPORT TEST - F9 only, no F10 screenshot key',
  'bind F9 "sv_cheats 1;sb_add;sb_add;sb_add;sb_takecontrol Coach;noclip;setpos 2200 1450 32;noclip;sb_takecontrol Ellis;noclip;setpos 2200 1450 32;noclip;sb_takecontrol Rochelle;noclip;setpos 2140 1810 192;noclip;setang -25 215;status;cl_showpos 1"'
) -join "`r`n"
Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

try {
  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r226_bot_stair_teleport.cfg','+map',$Map,'coop'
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
  Start-Sleep -Seconds 12

  $pre = Get-Content -LiteralPath $log -Tail 120 -ErrorAction SilentlyContinue | Out-String
  $fatal = ($pre -split "`n") | Where-Object { $_ -cmatch 'Host_Error|Engine Error|CMapLoaderHelper|\bERROR\b' -and $_ -notmatch 'ResolveStuckSituation' }
  if ($fatal) { throw ("控制台有致命错误：`n" + ($fatal -join "`n")) }

  $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $proc) { throw '游戏没起来' }
  [BotStair226]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800
  [BotStair226]::Tap(0x78, 0x43)
  Start-Sleep -Seconds 5

  $shots = Join-Path $gdir 'left4dead2\screenshots'
  Get-ChildItem -LiteralPath $shots -Filter 'r226bot*.jpg' -ErrorAction SilentlyContinue | Remove-Item -Force

  foreach ($item in @(@($OutA,20),@($OutB,20),@($OutC,20))) {
    $name = $item[0]; $wait = [int]$item[1]
    Start-Sleep -Seconds $wait
    [BotStair226]::Force($proc.MainWindowHandle)
    Start-Sleep -Milliseconds 800
    if (-not (Save-GameWindow $proc.MainWindowHandle (Join-Path "$root\reports" $name))) { throw ('PrintWindow 截图失败 ' + $name) }
    Write-Output ('SHOT=' + $name)
  }

  Write-Output '--- CONSOLE TAIL ---'
  Get-Content -LiteralPath $log -Tail 80 | ForEach-Object { $_ }
}
finally {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
