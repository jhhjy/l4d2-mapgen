$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $g 'left4dead2\console.log'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Add-Type @"
using System;using System.Runtime.InteropServices;
public class K {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(150); }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@
Add-Type -AssemblyName System.Windows.Forms

# opens console, SendWait text, enter, closes console
function Cmd([string]$text) {
  [K]::Tap(0xC0, 0x29)          # tilde = console
  Start-Sleep -Milliseconds 500
  [System.Windows.Forms.SendKeys]::SendWait($text)
  Start-Sleep -Milliseconds 300
  [K]::Tap(0x0D, 0x1C)          # enter
  Start-Sleep -Milliseconds 400
  [K]::Tap(0xC0, 0x29)          # close console
  Start-Sleep -Milliseconds 400
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item $log -Force }
Say 'launch'
Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
  '-insecure','+sv_cheats','1','+map','maze_alone','coop'
) | Out-Null

$loaded = $false
for ($i=0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 30 -EA SilentlyContinue | Out-String
    if ($t -match 'Map: maze_alone') { $loaded = $true; break }
  }
}
Say ("loaded=" + $loaded)
if (-not $loaded) { exit 2 }
$ready = $false
for ($i=0; $i -lt 120; $i++) {
  Start-Sleep -Milliseconds 500
  $t = Get-Content $log -Tail 40 -EA SilentlyContinue | Out-String
  if ($t -match 'Unfreezing team|Loading: \d') { $ready = $true; break }
}
Say ("ready=" + $ready)
Start-Sleep -Seconds 8

$p = Get-Process left4dead2 | Select-Object -First 1
[K]::ShowWindow($p.MainWindowHandle, 9) | Out-Null
[K]::SetWindowPos($p.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[K]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 2

Say 'marker + probe batch 1'
Cmd 'echo DSH_PROBE_BEGIN'
Cmd 'director_status; report; report_entities; sb_status; z_debug; nav_spawning'
Start-Sleep -Seconds 3
Say 'probe batch 2 (find)'
Cmd 'find zombie'
Start-Sleep -Seconds 3
Cmd 'echo DSH_PROBE_END'

Start-Sleep -Seconds 2
Say '--- log slice ---'
if (Test-Path $log) {
  $all = Get-Content $log
  $idx = ($all | Select-String -Pattern 'DSH_PROBE_BEGIN' | Select-Object -Last 1).LineNumber
  if ($idx) {
    $all[($idx-1)..($all.Count-1)] | ForEach-Object { Say ("LOG: " + $_) }
  } else {
    Say 'MARKER NOT FOUND'
    $all | Select-Object -Last 30 | ForEach-Object { Say ("LOG: " + $_) }
  }
}

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Say 'DONE_PROBE'