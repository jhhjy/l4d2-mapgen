# R200：真实出生点跑 BOT，验证新 96 台板与 12 高台阶
param(
  [string]$Map = 'maze_alone',
  [string]$OutA = 'r200_bot_deck_90s.png',
  [string]$OutB = 'r200_bot_deck_180s.png',
  [int]$WaitA = 90,
  [int]$WaitB = 90
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$dll = Join-Path $gdir 'bin\libcef.dll'
$dllBak = 'D:\L4D2_Work\r200_bot_deck_libcef.dll.bak'
$cfg = Join-Path $gdir 'left4dead2\cfg\r200_bot_deck.cfg'
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R200BotDeck {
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
$movedDll = $false
if (Test-Path -LiteralPath $dll) { Move-Item -LiteralPath $dll -Destination $dllBak -Force; $movedDll = $true }
try {
  # 关掉导演刷怪；BOT 从真实出生点生成，玩家瞬移到 96 台板南缘当目标
  $cfgText = @(
    '// R200 TEMP BOT DECK TEST',
    'bind F9 "sv_cheats 1;director_no_specials 1;director_no_bosses 1;z_common_limit 0;z_mob_spawn_max_size 0;sb_add;sb_add;sb_add;setpos 2400 1600 100;setang 10 270;status;cl_showpos 1"',
    'bind F10 "jpeg r201_a"',
    'bind F11 "jpeg r201_b"'
  ) -join "`r`n"
  Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r200_bot_deck.cfg','+map',$Map,'coop'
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
  # 等进程和主窗口都就绪，避免刚换图时窗口句柄还是 0
  $proc = $null
  for ($k = 0; $k -lt 60; $k++) {
    Start-Sleep -Seconds 1
    $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($proc -and $proc.MainWindowHandle -ne 0) { break }
  }
  if (-not $proc) { throw '游戏进程没起来' }
  [R200BotDeck]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
  [R200BotDeck]::Force($proc.MainWindowHandle)
  # 等玩家真正生成再执行 sb_add/setpos，否则会把人瞬到 (0,0,0) 摔死
  Start-Sleep -Seconds 15

  [R200BotDeck]::Tap(0x78, 0x43)
  $shots = Join-Path $gdir 'left4dead2\screenshots'
  Start-Sleep -Seconds $WaitA
  [R200BotDeck]::Tap(0x79, 0x44)
  Start-Sleep -Seconds 6
  $latest = Get-ChildItem -LiteralPath $shots -Filter 'r201_a*.jpg' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $latest) { throw 'jpeg r201_a 没写出截图' }
  Copy-Item -LiteralPath $latest.FullName -Destination (Join-Path "$root\reports" $OutA) -Force
  Write-Output ('SHOT_A=' + $latest.Name + ' ' + $latest.Length)

  Start-Sleep -Seconds $WaitB
  [R200BotDeck]::Tap(0x7A, 0x57)
  Start-Sleep -Seconds 6
  $latest = Get-ChildItem -LiteralPath $shots -Filter 'r201_b*.jpg' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $latest) { throw 'jpeg r201_b 没写出截图' }
  Copy-Item -LiteralPath $latest.FullName -Destination (Join-Path "$root\reports" $OutB) -Force
  Write-Output ('SHOT_B=' + $latest.Name + ' ' + $latest.Length)

  Get-Item -LiteralPath (Join-Path "$root\reports" $OutA),(Join-Path "$root\reports" $OutB) | Select-Object Name, Length | Format-Table -AutoSize
  $tail = Get-Content -LiteralPath $log -Tail 100 -ErrorAction SilentlyContinue | Out-String
  Write-Output '--- CONSOLE TAIL ---'
  Write-Output $tail
}
finally {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
  if ($movedDll -and (Test-Path -LiteralPath $dllBak)) { Move-Item -LiteralPath $dllBak -Destination $dll -Force; Write-Output 'LIBCEF_RESTORED' }
}
