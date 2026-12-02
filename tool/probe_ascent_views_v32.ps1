# ===========================================================================
# probe_ascent_views_v32.ps1 —— v32 实拍复查：
# 重点看沙袋统色/贴坡、平路顶面土路、深路板边缘、转弯平台与高环连接。
# yaw 0=东，90=北；pitch 正=向下。只读截图，不改地图。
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

$cfg = Join-Path $game 'left4dead2\cfg\ascent_views_v32.cfg'
@'
sv_cheats 1
cl_drawhud 0
r_drawviewmodel 0
director_stop
sb_stop 1
z_common_limit 0
bind 0 "sv_cheats 1; noclip"
bind 1 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2410 420 90; setang 12 90 0; getpos"
bind 2 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2480 650 130; setang 18 90 0; getpos"
bind 3 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2700 930 100; setang 8 0 0; getpos"
bind 4 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2850 850 120; setang 12 0 0; getpos"
bind 5 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 3100 850 160; setang 55 0 0; getpos"
bind 6 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4740 1100 360; setang 10 180 0; getpos"
bind 7 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 3000 1650 560; setang 10 270 0; getpos"
bind 8 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4300 2800 980; setang 10 180 0; getpos"
bind 9 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 3000 3250 1270; setang 10 270 0; getpos"
bind F1 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 1500 4050 1420; setang 12 0 0; getpos"
bind F2 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2560 3800 1580; setang 8 90 0; getpos"
bind F3 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4400 2500 960; setang 3 105 0; getpos"
bind F4 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 850 4800 1601; setang 3 90 0; getpos"
bind F5 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4560 3240 1100; setang 12 225 0; getpos"
bind F6 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4400 4350 1601; setang 3 90 0; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class v32Key {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always',
  '-condebug','-novid','+sv_cheats','1','+exec','ascent_views_v32.cfg',
  '+map','maze_ascent','coop'
) | Out-Null

Start-Sleep -Seconds 14
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class v32Click {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint cButtons, UIntPtr dwExtraInfo);
}
'@
try {
  [v32Click]::SetCursorPos(1397, 807) | Out-Null
  Start-Sleep -Milliseconds 250
  [v32Click]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
  [v32Click]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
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
Start-Sleep -Seconds 28

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程不在了' }
try { [v32Key]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [v32Key]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [v32Key]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [v32Key]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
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
  @('v32_spawn_road.png', 0x31, 0x02),
  @('v32_bagwall_close.png', 0x32, 0x03),
  @('v32_mg_gate1.png', 0x33, 0x04),
  @('v32_leg1_slope.png', 0x34, 0x05),
  @('v32_leg1_road_close.png', 0x35, 0x06),
  @('v32_turn1_edge.png', 0x36, 0x07),
  @('v32_leg2_wide.png', 0x37, 0x08),
  @('v32_turn3_platform.png', 0x38, 0x09),
  @('v32_leg4_descent.png', 0x39, 0x0A),
  @('v32_leg5_slope.png', 0x70, 0x3B),
  @('v32_summit.png', 0x71, 0x3C),
  @('v32_hut_approach.png', 0x72, 0x3D),
  @('v32_leg7_west.png', 0x73, 0x3E),
  @('v32_loop_overview.png', 0x74, 0x3F),
  @('v32_ridge.png', 0x75, 0x40)
)
foreach ($v in $views) {
  Tap $v[1] $v[2]
  Start-Sleep -Seconds 6
  Cap $v[0]
  Write-Host "shot $($v[0])"
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

# 用 PIL 把整屏大图压成 1280×720，便于快速检查；原图保留。
& 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe' -c @'
from pathlib import Path
from PIL import Image
shots=Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\probe_views")
small=shots/"_small"
small.mkdir(exist_ok=True)
for p in sorted(shots.glob("v32_*.png")):
    im=Image.open(p).convert("RGB")
    im.thumbnail((1280,720))
    out=small/(p.stem+".jpg")
    im.save(out, quality=88)
    print(out.name, out.stat().st_size)
'@
Get-ChildItem $small -Filter 'v32_*.jpg' | Select-Object Name, Length, LastWriteTime
