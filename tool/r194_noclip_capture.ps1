# R194：island_c2 水岸诊断，用 noclip 自由相机从水面回看出生点
param(
  [string]$Map = 'island_c2',
  [double]$X = -2600,
  [double]$Y = -2374,
  [double]$Z = 220,
  [double]$Pitch = -25,
  [double]$Yaw = 0,
  [string]$Out = 'r194_island_c2_water_side.png'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$outPath = Join-Path "$root\reports" $Out
$dll = Join-Path $gdir 'bin\libcef.dll'
$dllBak = 'D:\L4D2_Work\r194_libcef_freecam.dll.bak'
$cfg = Join-Path $gdir 'left4dead2\cfg\r194_freecam.cfg'
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class FreeCap {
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
  # F9 开启 noclip 后直接放到水面机位，绕过地面碰撞
  $cfgText = @(
    '// R194 TEMP FREECAM',
    ('bind F9 "sv_cheats 1;noclip;cl_showpos 1;setpos {0} {1} {2};setang {3} {4} 0"' -f $X, $Y, $Z, $Pitch, $Yaw)
  ) -join "`r`n"
  Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r194_freecam.cfg','+map',$Map,'coop'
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
  [FreeCap]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
  [FreeCap]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800
  [FreeCap]::Tap(0x78, 0x43)
  Start-Sleep -Seconds 3

  & $py -c "import sys; sys.path.insert(0, r'$root\tool'); import r144_launch_capture as cap; from pathlib import Path; h=cap.find_window(); print(cap.screenshot(h, Path(r'$outPath')))" 2>&1 | Out-String | Write-Output
  Get-Item -LiteralPath $outPath | Select-Object FullName, Length | Format-List
}
finally {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 2
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
  if ($movedDll -and (Test-Path -LiteralPath $dllBak)) { Move-Item -LiteralPath $dllBak -Destination $dll -Force; Write-Output 'LIBCEF_RESTORED' }
}
