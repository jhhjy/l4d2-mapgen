# R226：探针——确认 sb_add 生成的三个 BOT 实际站在哪里
# 只做诊断，不改地图几何；用 ent_text player 把玩家/BOT 坐标写进 console.log。
param([string]$Map = 'maze_alone')
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = Join-Path $gdir 'left4dead2\cfg\r226_bot_probe.cfg'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class BotProbe226 {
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
  '// R226 TEMP BOT POSITION PROBE',
  'bind F9 "sv_cheats 1;noclip;setpos 2200 1450 32;sb_add;sb_add;sb_add;setpos 2140 1810 194;noclip;setang -20 210;status;ent_text player"'
) -join "`r`n"
Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

try {
  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r226_bot_probe.cfg','+map',$Map,'coop'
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
  $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $proc) { throw '游戏没起来' }
  [BotProbe226]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800
  [BotProbe226]::Tap(0x78, 0x43)
  Start-Sleep -Seconds 8

  $lines = Get-Content -LiteralPath $log -ErrorAction SilentlyContinue | Where-Object {
    $_ -match 'player|BOT|origin|Origin|origin:' -and $_ -notmatch 'MAZE_|ChromeHTML|counterterrorist'
  }
  Write-Output '--- ENT TEXT / PLAYER LINES ---'
  $lines | Select-Object -Last 80 | ForEach-Object { $_ }
  Write-Output '--- STATUS TAIL ---'
  Get-Content -LiteralPath $log -Tail 25 | ForEach-Object { $_ }
}
finally {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
}
