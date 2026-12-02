# ===========================================================================
# probe_ascent_views_v80o.ps1 —— v80o 结构复查：
# 新增高台 45° 岩肩后，从外侧看山顶/山脊/东侧高台是否不再是直角方盒；
# 同时复查沙袋压地、最新细颗粒土路、机枪巢和连接处。
# ===========================================================================
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shots = Join-Path $root 'reports\probe_views'
$small = Join-Path $shots '_small'
New-Item -ItemType Directory -Force -Path $shots | Out-Null
New-Item -ItemType Directory -Force -Path $small | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

$cfg = Join-Path $game 'left4dead2\cfg\ascent_views_v80o.cfg'
@'
sv_cheats 1
cl_drawhud 0
r_drawviewmodel 0
director_stop
sb_stop 1
z_common_limit 0
bind 0 "sv_cheats 1; noclip"
bind 1 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2480 650 130; setang 18 90 0; getpos"
bind 2 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2700 930 100; setang 8 0 0; getpos"
bind 3 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 3100 850 160; setang 55 0 0; getpos"
bind 4 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 3000 1650 560; setang 10 270 0; getpos"
bind 9 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 1500 4400 1450; setang 5 0 0; getpos"
bind 6 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 1500 5650 1450; setang 5 0 0; getpos"
bind F1 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 5500 4350 1450; setang 5 180 0; getpos"
bind F2 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4400 2500 960; setang 3 105 0; getpos"
bind F3 "sv_cheats 1; mat_fullbright 1; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 3100 850 160; setang 55 0 0; getpos"
bind F4 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2800 900 40; setang 0 90 0; getpos"
bind F5 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 3100 3200 1420; setang 12 90 0; getpos"
bind F6 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 3000 5600 1420; setang 12 270 0; getpos"
bind F7 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2230 4160 1560; setang 10 180 0; getpos"
bind F8 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2480 5560 1570; setang 8 180 0; getpos"
bind F10 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 950 1830 665; setang 5 90 0; getpos"
bind F11 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 950 3430 1265; setang 5 90 0; getpos"
bind F9 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4480 4300 1560; setang 10 0 0; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class v80oKey {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always',
  '-condebug','-novid','+sv_cheats','1','+exec','ascent_views_v80o.cfg',
  '+map','maze_ascent','coop'
) | Out-Null

Start-Sleep -Seconds 14
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class v80oClick {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint cButtons, UIntPtr dwExtraInfo);
}
'@
try {
  [v80oClick]::SetCursorPos(1397, 807) | Out-Null
  Start-Sleep -Milliseconds 250
  [v80oClick]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
  [v80oClick]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
} catch {}
Start-Sleep -Seconds 3

$seen = $false
for ($i = 0; $i -lt 260; $i++) {
  Start-Sleep -Milliseconds 500
  if (-not (Test-Path $log)) { continue }
  $tail = (Get-Content $log -Tail 100 -ErrorAction SilentlyContinue) -join "`n"
  if ($tail -match 'Map: maze_ascent' -and $tail -match 'Players: .* humans') { $seen = $true; break }
}
if (-not $seen) { throw '地图没有加载' }
Start-Sleep -Seconds 24

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程不在了' }
try { [v80oKey]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [v80oKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [v80oKey]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [v80oKey]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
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
Start-Sleep -Seconds 3

$views = @(
  @('v80o_mg_gate1.png', 0x32, 0x03),
  @('v80o_road_close.png', 0x33, 0x04),
  @('v80o_summit_west_apron.png', 0x39, 0x0A),
  @('v80o_ridge_west_apron.png', 0x36, 0x07),
  @('v80o_turn5_east_apron.png', 0x70, 0x3B),
  @('v80o_leg6_south_terrace.png', 0x74, 0x3F),
  @('v80o_leg7_north_terrace.png', 0x75, 0x40),
  @('v80o_summit_from_path.png', 0x76, 0x41),
  @('v80o_ridge_from_path.png', 0x77, 0x42),
  @('v80o_turn5_from_path.png', 0x78, 0x43),
  @('v80o_turn2_from_path.png', 0x79, 0x44),
  @('v80o_turn4_from_path.png', 0x7A, 0x57)
)
foreach ($v in $views) {
  Tap $v[1] $v[2]
  Start-Sleep -Seconds 6
  Cap $v[0]
  Write-Host "shot $($v[0])"
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

& 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe' -c @'
from pathlib import Path
from PIL import Image
shots=Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\probe_views")
small=shots/"_small"
small.mkdir(exist_ok=True)
for p in sorted(shots.glob("v80o_*.png")):
    im=Image.open(p).convert("RGB")
    im.thumbnail((1280,720))
    out=small/(p.stem+".jpg")
    im.save(out, quality=88)
    print(out.name, out.stat().st_size)
'@
Get-ChildItem $small -Filter 'v80o_*.jpg' | Select-Object Name, Length, LastWriteTime





































