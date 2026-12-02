# R224：验证南梯新增外侧扶手不影响 BOT 下梯/上梯
# 流程：BOT 在楼梯脚生成，玩家瞬移到走道当目标，拍 20/40/60 秒。
param(
  [string]$Map = 'maze_alone',
  [string]$OutA = 'r224_bot_20s.png',
  [string]$OutB = 'r224_bot_40s.png',
  [string]$OutC = 'r224_bot_60s.png'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$dll = Join-Path $gdir 'bin\libcef.dll'
$dllBak = 'D:\L4D2_Work\r224_libcef_bot.dll.bak'
$cfg = Join-Path $gdir 'left4dead2\cfg\r224_bot_stair.cfg'
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
. "$root\tool\no_steam_capture.ps1"

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class BotStairCap224 {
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

New-Item -ItemType Directory -Force -Path 'D:\L4D2_Work' | Out-Null
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
$movedDll = $false
if (Test-Path -LiteralPath $dll) { Move-Item -LiteralPath $dll -Destination $dllBak -Force; $movedDll = $true }
try {
  # BOT 在楼梯脚生成；玩家先 noclip 到走道中段再关掉，避免 setpos 卡进实体。
  $cfgText = @(
    '// R224 TEMP BOT STAIR TEST - F9 only, no F10 screenshot key',
    'bind F9 "sv_cheats 1;noclip;setpos 2200 1450 32;sb_add;sb_add;sb_add;setpos 2140 1810 194;noclip;setang -20 210;status;cl_showpos 1"'
  ) -join "`r`n"
  Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r224_bot_stair.cfg','+map',$Map,'coop'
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

  # 按键前先读控制台：只允许已知的 ResolveStuckSituation 残留，致命错误直接停。
  $pre = Get-Content -LiteralPath $log -Tail 120 -ErrorAction SilentlyContinue | Out-String
  # 注意用 -cmatch：否则 counterterrorist 里的 "error" 会被误判成致命错误。
  $fatal = ($pre -split "`n") | Where-Object { $_ -cmatch 'Host_Error|Engine Error|CMapLoaderHelper|\bERROR\b' -and $_ -notmatch 'ResolveStuckSituation' }
  if ($fatal) { throw ("控制台有致命错误，拒绝键控：`n" + ($fatal -join "`n")) }

  $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $proc) { throw '游戏进程没起来' }
  [BotStairCap224]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
  [BotStairCap224]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800

  [BotStairCap224]::Tap(0x78, 0x43)
  Start-Sleep -Seconds 20
  # 用 PrintWindow 直抓窗口，不按 F10，避免 Steam 额外存一份。
  [BotStairCap224]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800
  if (-not (Save-GameWindow $proc.MainWindowHandle (Join-Path "$root\reports" $OutA))) { throw 'PrintWindow 截图失败 A' }
  Write-Output ('SHOT_A=' + $OutA)

  Start-Sleep -Seconds 20
  [BotStairCap224]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800
  if (-not (Save-GameWindow $proc.MainWindowHandle (Join-Path "$root\reports" $OutB))) { throw 'PrintWindow 截图失败 B' }
  Write-Output ('SHOT_B=' + $OutB)

  Start-Sleep -Seconds 20
  [BotStairCap224]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800
  if (-not (Save-GameWindow $proc.MainWindowHandle (Join-Path "$root\reports" $OutC))) { throw 'PrintWindow 截图失败 C' }
  Write-Output ('SHOT_C=' + $OutC)

  Get-Item -LiteralPath (Join-Path "$root\reports" $OutA),(Join-Path "$root\reports" $OutB),(Join-Path "$root\reports" $OutC) | Select-Object Name, Length | Format-Table -AutoSize
  Write-Output '--- CONSOLE TAIL ---'
  Get-Content -LiteralPath $log -Tail 90 -ErrorAction SilentlyContinue | Out-String | Write-Output
}
finally {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
  if ($movedDll -and (Test-Path -LiteralPath $dllBak)) { Move-Item -LiteralPath $dllBak -Destination $dll -Force; Write-Output 'LIBCEF_RESTORED' }
}
