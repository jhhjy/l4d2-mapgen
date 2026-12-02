# ===========================================================================
# shot_ascent_v13.ps1 —— v13 山道工事实拍（第二版）
# ===========================================================================
# 踩坑：setang 的 yaw 180 才是朝西，270 会被归一成 -90 朝北。
# setpos 在坡道上会被钳进地形，先 noclip 再落点；数字键 1-6 触发机位。
# ===========================================================================
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shots = Join-Path $root 'reports\v13_shots'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

$cfg = Join-Path $game 'left4dead2\cfg\ascent_shot_v13.cfg'
@'
sv_cheats 1
cl_drawhud 0
r_drawviewmodel 0
director_stop
sb_stop 1
z_common_limit 0
bind 1 "sv_cheats 1; noclip; cl_drawhud 0; r_drawviewmodel 0; setpos 2500 620 140; setang 0 -45 0; getpos"
bind 2 "sv_cheats 1; noclip; cl_drawhud 0; r_drawviewmodel 0; setpos 3500 1550 520; setang 0 180 0; getpos"
bind 3 "sv_cheats 1; noclip; cl_drawhud 0; r_drawviewmodel 0; setpos 3500 2400 1000; setang 0 180 0; getpos"
bind 4 "sv_cheats 1; noclip; cl_drawhud 0; r_drawviewmodel 0; setpos 3400 3150 1220; setang 0 180 0; getpos"
bind 5 "sv_cheats 1; noclip; cl_drawhud 0; r_drawviewmodel 0; setpos 2000 4050 1600; setang 0 180 0; getpos"
bind 6 "sv_cheats 1; noclip; cl_drawhud 0; r_drawviewmodel 0; setpos 2700 4050 1660; setang 0 0 0; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class V13Key {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-condebug','-novid',
  '+sv_cheats','1','+exec','ascent_shot_v13.cfg','+map','maze_ascent'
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
Start-Sleep -Seconds 25

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程不在了' }
try { [V13Key]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [V13Key]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [V13Key]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [V13Key]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
}
function Cap([string]$name) {
  $bmp = New-Object System.Drawing.Bitmap 1280,720
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280,720))
  $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

$views = @(
  @('v13_entry.png',        0x31, 0x02),
  @('v13_gate2.png',        0x32, 0x03),
  @('v13_gate3.png',        0x33, 0x04),
  @('v13_gate4.png',        0x34, 0x05),
  @('v13_gate5.png',        0x35, 0x06),
  @('v13_summit_east.png',  0x36, 0x07)
)
foreach ($v in $views) {
  Tap $v[1] $v[2]
  Start-Sleep -Seconds 6
  Cap $v[0]
  Write-Host "shot $($v[0])"
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Get-ChildItem $shots -Filter 'v13_*.png' | Select-Object Name, Length, LastWriteTime
