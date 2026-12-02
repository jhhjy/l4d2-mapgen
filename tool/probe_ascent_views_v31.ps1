# ===========================================================================
# probe_ascent_views_v30.ps1 —— v30 关卡复查机位：
# 屋顶出口、钢栈桥、外挂楼梯、从平台看高空小环，保留小屋/天线/turn2 机位。
# yaw 0=东，90=北；pitch 正=向下。只用于实拍验证，不改地图。
# ===========================================================================
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shots = Join-Path $root 'reports\probe_views'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

$cfg = Join-Path $game 'left4dead2\cfg\ascent_views_v31.cfg'
@'
sv_cheats 1
cl_drawhud 0
r_drawviewmodel 0
director_stop
sb_stop 1
z_common_limit 0
bind 0 "sv_cheats 1; noclip"
bind 1 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4400 2500 960; setang 3 105 0; getpos"
bind 2 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4312 2700 970; setang 2 90 0; getpos"
bind 3 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4292 2800 960; setang 2 90 0; getpos"
bind 4 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4332 3064 1060; setang 22 0 0; getpos"
bind 5 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4400 3064 1040; setang 22 0 0; getpos"
bind 6 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4470 3120 1000; setang 15 270 0; getpos"
bind 7 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4380 3160 960; setang 10 0 0; getpos"
bind 8 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4560 3240 1100; setang 12 225 0; getpos"
bind 9 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2600 2430 955; setang -8 18 0; getpos"
bind F1 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2380 5450 1601; setang 3 90 0; getpos"
bind F2 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4400 4350 1601; setang 3 90 0; getpos"
bind F3 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 850 4800 1601; setang 3 90 0; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class v30Key {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always',
  '-condebug','-novid','+sv_cheats','1','+exec','ascent_views_v31.cfg',
  '+map','maze_ascent','coop'
) | Out-Null

Start-Sleep -Seconds 12
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class v30Click {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint cButtons, UIntPtr dwExtraInfo);
}
'@
try {
  [v30Click]::SetCursorPos(1397, 807) | Out-Null
  Start-Sleep -Milliseconds 250
  [v30Click]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
  [v30Click]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
} catch {}
Start-Sleep -Seconds 3

$seen = $false
for ($i = 0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (-not (Test-Path $log)) { continue }
  $tail = (Get-Content $log -Tail 80 -ErrorAction SilentlyContinue) -join "`n"
  if ($tail -match 'Map: maze_ascent' -and $tail -match 'Players: .* humans') { $seen = $true; break }
}
if (-not $seen) { throw '地图没有加载' }
Start-Sleep -Seconds 24

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程不在了' }
try { [v30Key]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [v30Key]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [v30Key]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [v30Key]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
}
function Cap([string]$name) {
  Add-Type -AssemblyName System.Windows.Forms
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width,$b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($b.X, $b.Y, 0, 0, [System.Drawing.Size]::new($b.Width,$b.Height))
  $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

Start-Sleep -Seconds 3
Tap 0x30 0x0B
Start-Sleep -Seconds 2

$views = @(
  @('v31_hut_approach.png', 0x31, 0x02),
  @('v31_hut_door.png', 0x32, 0x03),
  @('v31_stair_entry.png', 0x33, 0x04),
  @('v31_roof_exit.png', 0x34, 0x05),
  @('v31_catwalk.png', 0x35, 0x06),
  @('v31_stair_top.png', 0x36, 0x07),
  @('v31_stair_from_path.png', 0x37, 0x08),
  @('v31_loop_overview.png', 0x38, 0x09),
  @('v31_antenna_leg3.png', 0x39, 0x0A),
  @('v31_ridge_holdout.png', 0x70, 0x3B),
  @('v31_loop_north.png', 0x71, 0x3C),
  @('v31_leg7_west.png', 0x72, 0x3D)
)
foreach ($v in $views) {
  Tap $v[1] $v[2]
  Start-Sleep -Seconds 6
  Cap $v[0]
  Write-Host "shot $($v[0])"
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Get-ChildItem $shots -Filter 'v31_*.png' | Select-Object Name, Length, LastWriteTime

