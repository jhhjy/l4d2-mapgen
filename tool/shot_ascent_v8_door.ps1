# ===========================================================================
# shot_ascent_v8_door.ps1 —— v8 门口/状态信标实拍
# ===========================================================================
# 沿用 v7 已验证可用的门外机位：setpos 2560 4100 1700，朝北看安全屋门。
# v8 只多了门廊下的红色状态信标，机位不后退、不尝试 point_viewcontrol。
# ===========================================================================
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shots = Join-Path $root 'reports\v8_shots'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

$cfg = Join-Path $game 'left4dead2\cfg\ascent_shot_v8_door.cfg'
@'
sv_cheats 1
bind F11 "sv_cheats 1; director_stop; sb_stop 1; z_common_limit 0; cl_drawhud 0; r_drawviewmodel 0; thirdperson 0; setpos 2560 4100 1700; setang 0 90 0; getpos"
bind F12 "sv_cheats 1; director_stop; sb_stop 1; z_common_limit 0; cl_drawhud 0; r_drawviewmodel 0; thirdperson 0; setpos 2560 4050 2100; setang 30 90 0; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class V8DoorKey {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-condebug','-novid',
  '+sv_cheats','1','+exec','ascent_shot_v8_door.cfg','+map','maze_ascent'
) | Out-Null

$seen = $false
for ($i = 0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (-not (Test-Path $log)) { continue }
  $tail = (Get-Content $log -Tail 80 -ErrorAction SilentlyContinue) -join "`n"
  if ($tail -match 'Map: maze_ascent' -and $tail -match 'Players: .* humans') {
    $seen = $true
    break
  }
}
if (-not $seen) { throw '地图没有加载' }
Start-Sleep -Seconds 20

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程不在了' }
try { [V8DoorKey]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [V8DoorKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [V8DoorKey]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [V8DoorKey]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
}
function Cap([string]$name) {
  $bmp = New-Object System.Drawing.Bitmap 1280,720
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280,720))
  $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

Tap 0x7A 0x57
Start-Sleep -Seconds 3
Cap 'v8_door_front.png'
Tap 0x7B 0x58
Start-Sleep -Seconds 3
Cap 'v8_summit_wide.png'

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Get-ChildItem $shots -Filter 'v8_*.png' | Select-Object Name, Length, LastWriteTime
