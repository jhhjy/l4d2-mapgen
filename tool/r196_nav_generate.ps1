# R196：重编译后再次 nav_generate，重建 maze_route_shape 的 NAV
param(
  [string]$Map = 'maze_route_shape',
  [int]$WaitSeconds = 60
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$nav = "$gdir\left4dead2\maps\$Map.nav"
$dll = Join-Path $gdir 'bin\libcef.dll'
$dllBak = 'D:\L4D2_Work\r196_navgen\libcef.dll.bak'
$navBak = 'D:\L4D2_Work\r196_navgen\nav_before_generate.nav'
$cfg = Join-Path $gdir 'left4dead2\cfg\r196_nav.cfg'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class NavCap196 {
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

New-Item -ItemType Directory -Force -Path 'D:\L4D2_Work\r196_navgen' | Out-Null
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

# 备份重编译后仍为旧尺寸的 NAV，失败可回滚
if (Test-Path -LiteralPath $nav) {
  Copy-Item -LiteralPath $nav -Destination $navBak -Force
  Write-Output ('NAV_BACKUP=' + $navBak)
}

$movedDll = $false
if (Test-Path -LiteralPath $dll) {
  Move-Item -LiteralPath $dll -Destination $dllBak -Force
  $movedDll = $true
}
try {
  $cfgText = @(
    '// R196 TEMP NAV GENERATE',
    'bind F9 "sv_cheats 1;nav_generate"'
  ) -join "`r`n"
  Set-Content -LiteralPath $cfg -Value $cfgText -Encoding UTF8

  Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
    '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid',
    '-condebug','-nopause','-nocef','+exec','r196_nav.cfg','+map',$Map,'coop'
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
  [NavCap196]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
  [NavCap196]::Force($proc.MainWindowHandle)
  Start-Sleep -Milliseconds 800

  [NavCap196]::Tap(0x78, 0x43)
  Write-Output ('NAV_TRIGGERED_AT=' + (Get-Date -Format 'HH:mm:ss'))
  Start-Sleep -Seconds $WaitSeconds

  $tail = Get-Content -LiteralPath $log -Tail 140 -ErrorAction SilentlyContinue | Out-String
  Write-Output '--- CONSOLE TAIL ---'
  Write-Output $tail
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

# 生成后记录 NAV 大小和哈希
if (Test-Path -LiteralPath $nav) {
  $h = Get-FileHash -LiteralPath $nav -Algorithm SHA256
  $item = Get-Item -LiteralPath $nav
  Write-Output ('NAV_AFTER=' + $item.Length + ' ' + $h.Hash)
  Copy-Item -LiteralPath $nav -Destination 'D:\L4D2_Work\r196_navgen\nav_after_generate.nav' -Force
  Copy-Item -LiteralPath "$gdir\left4dead2\maps\$Map.bsp" -Destination 'D:\L4D2_Work\r196_navgen\bsp_after_generate.bsp' -Force
} else {
  Write-Output 'NAV_MISSING'
}
