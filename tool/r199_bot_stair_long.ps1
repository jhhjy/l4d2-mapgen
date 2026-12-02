# R199：把 BOT 生成在楼梯脚，单独验证“楼梯 -> 台板”这一段
param(
  [string]$Map = 'maze_alone',
  [string]$OutA = 'r199_bot_stair_long_60s.png',
  [string]$OutB = 'r199_bot_stair_long_90s.png',
  [string]$OutC = 'r199_bot_stair_long_120s.png'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$dll = Join-Path $gdir 'bin\libcef.dll'
$dllBak = 'D:\L4D2_Work\r199_libcef_stair.dll.bak'
$cfg = Join-Path $gdir 'left4dead2\cfg\r199_bot_stair.cfg'
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class BotStairCap199 {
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
  # 玩家先站到南侧楼梯脚，再生成 3 个 BOT；BOT 应落在楼梯脚，然后玩家瞬移到台板当目标
  $cfgText = @(
    '// R199 TEMP BOT STAIR TEST',
    'bind F9 "sv_cheats 1;setpos 2300 1220 32;sb_add;sb_add;sb_add;setpos 2400 1600 132;setang 10 270;status;cl_showpos 1"'
  ) -join "`r`n"
  Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r199_bot_stair.cfg','+map',$Map,'coop'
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
  [BotStairCap199]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
  [BotStairCap199]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800

  [BotStairCap199]::Tap(0x78, 0x43)
  Start-Sleep -Seconds 60
  & $py -c "import sys; sys.path.insert(0, r'$root\tool'); import r144_launch_capture as cap; from pathlib import Path; h=cap.find_window(); print(cap.screenshot(h, Path(r'$(Join-Path "$root\reports" $OutA)')))" 2>&1 | Out-String | Write-Output

  Start-Sleep -Seconds 60
  & $py -c "import sys; sys.path.insert(0, r'$root\tool'); import r144_launch_capture as cap; from pathlib import Path; h=cap.find_window(); print(cap.screenshot(h, Path(r'$(Join-Path "$root\reports" $OutB)')))" 2>&1 | Out-String | Write-Output

  Start-Sleep -Seconds 60
  & $py -c "import sys; sys.path.insert(0, r'$root\tool'); import r144_launch_capture as cap; from pathlib import Path; h=cap.find_window(); print(cap.screenshot(h, Path(r'$(Join-Path "$root\reports" $OutC)')))" 2>&1 | Out-String | Write-Output

  Get-Item -LiteralPath (Join-Path "$root\reports" $OutA),(Join-Path "$root\reports" $OutB),(Join-Path "$root\reports" $OutC) | Select-Object Name, Length | Format-Table -AutoSize
  $tail = Get-Content -LiteralPath $log -Tail 90 -ErrorAction SilentlyContinue | Out-String
  Write-Output '--- CONSOLE TAIL ---'
  Write-Output $tail
}
finally {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
  if ($movedDll -and (Test-Path -LiteralPath $dllBak)) { Move-Item -LiteralPath $dllBak -Destination $dll -Force; Write-Output 'LIBCEF_RESTORED' }
}

