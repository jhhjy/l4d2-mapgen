# ===========================================================================
# shot_ascent_v7.ps1 —— 拍 v7 门廊与山顶构图
# ===========================================================================
# v6 的门口中景能看清门套，但相机位置太近；v7 加了雨檐/牛腿/大露岩，
# 这里把机位后撤到 z1700、并显式关闭第三人称，尽量拍成干净的第一人称视角。
# F11：安全屋门前中景；F12：南侧高位看整个山顶平台。
# ===========================================================================
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shots = Join-Path $root 'reports\v7_shots'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

$cfg = Join-Path $game 'left4dead2\cfg\ascent_shot.cfg'
@'
sv_cheats 1
// F11：站在中间发电机前上方（z1700 高于 generator 顶部），第一人称看门
bind F11 "sv_cheats 1; director_stop; sb_stop 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2560 4100 1700; setang 0 90 0; getpos"
// F12：山顶上方俯拍，避开所有碰撞
bind F12 "sv_cheats 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2560 4050 2100; setang 30 90 0; thirdperson 0; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class V7ShotKey {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-condebug','-novid',
  '+sv_cheats','1','+exec','ascent_shot.cfg','+map','maze_ascent'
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
try { [V7ShotKey]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [V7ShotKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [V7ShotKey]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [V7ShotKey]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
}
function Cap([string]$name) {
  $bmp = New-Object System.Drawing.Bitmap 1280, 720
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280, 720))
  $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

Tap 0x7A 0x57   # F11 门口
Start-Sleep -Seconds 3
Cap 'v7_door_front.png'
Tap 0x7B 0x58   # F12 山顶高位
Start-Sleep -Seconds 3
Cap 'v7_summit_wide.png'

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Get-ChildItem $shots -Filter 'v7_*.png' | Select-Object Name, Length, LastWriteTime
