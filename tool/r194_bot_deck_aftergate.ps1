# R194b：从烧木闸之后起步，验证 BOT 经楼梯上台板的寻路
param(
  [string]$Map = 'maze_route_shape',
  [string]$Out12 = 'r194_bot_deck_aftergate_12s.png',
  [string]$Out30 = 'r194_bot_deck_aftergate_30s.png'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$dll = Join-Path $gdir 'bin\libcef.dll'
$dllBak = 'D:\L4D2_Work\r194b_libcef_botdeck.dll.bak'
$cfg = Join-Path $gdir 'left4dead2\cfg\r194_botdeck_aftergate.cfg'
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class BotDeckCap2 {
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
  # 先站在烧木闸北侧，BOT 在这里生成；再把玩家瞬移到台板，BOT 只能靠寻路追
  $cfgText = @(
    '// R194b TEMP BOT DECK AFTER GATE',
    'bind F9 "sv_cheats 1;setpos 2304 1024 32;sb_add;sb_add;sb_add;setpos 2400 1935 132;setang 10 270;status;cl_showpos 1"'
  ) -join "`r`n"
  Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r194_botdeck_aftergate.cfg','+map',$Map,'coop'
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
  if (-not $proc) { throw '游戏进程没起来' }
  [BotDeckCap2]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
  [BotDeckCap2]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800

  [BotDeckCap2]::Tap(0x78, 0x43)
  Start-Sleep -Seconds 12
  & $py -c "import sys; sys.path.insert(0, r'$root\tool'); import r144_launch_capture as cap; from pathlib import Path; h=cap.find_window(); print(cap.screenshot(h, Path(r'$(Join-Path "$root\reports" $Out12)')))" 2>&1 | Out-String | Write-Output

  Start-Sleep -Seconds 18
  & $py -c "import sys; sys.path.insert(0, r'$root\tool'); import r144_launch_capture as cap; from pathlib import Path; h=cap.find_window(); print(cap.screenshot(h, Path(r'$(Join-Path "$root\reports" $Out30)')))" 2>&1 | Out-String | Write-Output

  Get-Item -LiteralPath (Join-Path "$root\reports" $Out12),(Join-Path "$root\reports" $Out30) | Select-Object Name, Length | Format-Table -AutoSize
  $tail = Get-Content -LiteralPath $log -Tail 60 -ErrorAction SilentlyContinue | Out-String
  Write-Output '--- CONSOLE TAIL ---'
  Write-Output $tail
}
finally {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
  if ($movedDll -and (Test-Path -LiteralPath $dllBak)) { Move-Item -LiteralPath $dllBak -Destination $dll -Force; Write-Output 'LIBCEF_RESTORED' }
}
