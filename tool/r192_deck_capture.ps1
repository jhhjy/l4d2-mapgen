# R192：进入主线正式图，把玩家 setpos 到台面并拍默认近景，用于台板堆料前后对照
param(
  [string]$Map = 'maze_route_shape',
  [double]$X = 2400,
  [double]$Y = 1935,
  [double]$Z = 132,
  [double]$Pitch = 10,
  [double]$Yaw = 180,
  [double]$WalkSeconds = 0,
  [string]$Out = 'r192_deck_before.png'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$outPath = Join-Path "$root\reports" $Out
$dll = Join-Path $gdir 'bin\libcef.dll'
$dllBak = 'D:\L4D2_Work\r192_libcef_capture.dll.bak'
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$cfg = Join-Path $gdir 'left4dead2\cfg\r192_deck.cfg'

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class DeckCap {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool c);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  public static void Tap(byte vk, byte sc) { keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk, sc, 2, UIntPtr.Zero); }
  public static void Hold(byte vk, byte sc, int ms) { keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(ms); keybd_event(vk, sc, 2, UIntPtr.Zero); }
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

# 复用 R191 的稳定测试条件：临时移走 libcef.dll，启动加 -nocef
$movedDll = $false
if (Test-Path -LiteralPath $dll) {
  Move-Item -LiteralPath $dll -Destination $dllBak -Force
  $movedDll = $true
}
try {
  # 临时 cfg：把 sv_cheats/setpos/setang/cl_showpos 绑到 F9，避免 SendKeys 丢失
  $cfgText = @(
    '// R192 TEMP DECK CAPTURE',
    ('bind F9 "sv_cheats 1;cl_showpos 1;setpos {0} {1} {2};setang {3} {4} 0"' -f $X, $Y, $Z, $Pitch, $Yaw)
  ) -join "`r`n"
  Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r192_deck.cfg','+map',$Map,'coop'
  ) -WorkingDirectory $gdir | Out-Null

  $loaded = $false
  for ($i = 0; $i -lt 200; $i++) {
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
  [DeckCap]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
  [DeckCap]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800

  # F9 一次到位；再等物理稳定
  [DeckCap]::Tap(0x78, 0x43)
  Start-Sleep -Seconds 3
  if ($WalkSeconds -gt 0) {
    [DeckCap]::Hold(0x57, 0x11, [int]($WalkSeconds * 1000))  # W
    Start-Sleep -Seconds 2
  }

  # 只抓游戏窗口
  & $py -c "import sys; sys.path.insert(0, r'$root\tool'); import r144_launch_capture as cap; from pathlib import Path; h=cap.find_window(); print(cap.screenshot(h, Path(r'$outPath')))" 2>&1 | Out-String | Write-Output
  Get-Item -LiteralPath $outPath | Select-Object FullName, Length | Format-List
}
finally {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
  if ($movedDll -and (Test-Path -LiteralPath $dllBak)) {
    Move-Item -LiteralPath $dllBak -Destination $dll -Force
    Write-Output 'LIBCEF_RESTORED'
  }
}
