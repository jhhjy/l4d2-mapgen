# ===========================================================================
# shot_ascent_v13f.ps1 —— 坡度修正后的工事实拍
# ===========================================================================
# 墙体机位保留世界刷，看落地效果；铁丝网/机枪机位关 prop_static 去树石。
# yaw 0=东，90=北，180=西，270=南；pitch 正=向下。
# ===========================================================================
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shots = Join-Path $root 'reports\probe_red'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

$cfg = Join-Path $game 'left4dead2\cfg\ascent_shot_v13f.cfg'
@'
sv_cheats 1
cl_drawhud 0
r_drawviewmodel 0
director_stop
sb_stop 1
z_common_limit 0
bind 0 "sv_cheats 1; noclip"
bind 1 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 0; r_drawentities 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4340 1200 430; setang 16 60 0; getpos"
bind 2 "sv_cheats 1; mat_fullbright 1; r_drawstaticprops 0; r_drawentities 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4340 1200 430; setang 16 60 0; getpos"
bind 3 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; r_drawentities 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4340 1200 430; setang 16 60 0; getpos"
bind 4 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; r_drawentities 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4340 1200 430; setang 16 60 0; getpos"
bind 5 "sv_cheats 1; r_drawbrushmodels 0; r_drawworld 1; r_drawstaticprops 1; r_drawentities 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4340 1200 430; setang 16 60 0; getpos"
bind 6 "sv_cheats 1; r_drawbrushmodels 1; r_drawworld 0; r_drawstaticprops 1; r_drawentities 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4340 1200 430; setang 16 60 0; getpos"
bind 7 "sv_cheats 1; r_drawbrushmodels 0; r_drawworld 0; r_drawstaticprops 1; r_drawentities 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4340 1200 430; setang 16 60 0; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class V13FKey {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
}
'@

Start-Process -FilePath 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe' -ArgumentList @(
  '-game','left4dead2','-condebug','-novid',
  '+sv_cheats','1','+exec','ascent_shot_v13f.cfg','+map','maze_ascent'
) | Out-Null

# Steam 每次启动都会弹“无法同步存档”的模态框，挡住游戏画面。
# 直接点“仍然进行游戏”按钮；如果没弹框，这一下只是点在加载画面上，无副作用。
Start-Sleep -Seconds 12
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class SkyClick {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint cButtons, UIntPtr dwExtraInfo);
}
'@
try {
  [SkyClick]::SetCursorPos(1397, 807) | Out-Null
  Start-Sleep -Milliseconds 250
  [SkyClick]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
  [SkyClick]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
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
Start-Sleep -Seconds 25

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程不在了' }
try { [V13FKey]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [V13FKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [V13FKey]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [V13FKey]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
}
function Cap([string]$name) {
  Add-Type -AssemblyName System.Windows.Forms
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width,$b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  # 整屏抓图，避免 2560x1440 屏只抓到左上 1280x720、把准星和火堆裁掉
  $g.CopyFromScreen($b.X, $b.Y, 0, 0, [System.Drawing.Size]::new($b.Width,$b.Height))
  $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

Start-Sleep -Seconds 3
# 全场只开一次 noclip，之后每个机位只 setpos，避免反复 toggle 掉回地面
Tap 0x30 0x0B
Start-Sleep -Seconds 2

$views = @(
  @('red_y000.png', 0x31, 0x02),
  @('red_y030.png', 0x32, 0x03),
  @('red_y060.png', 0x33, 0x04),
  @('red_y090.png', 0x34, 0x05)
)
foreach ($v in $views) {
  Tap $v[1] $v[2]
  Start-Sleep -Seconds 6
  Cap $v[0]
  Write-Host "shot $($v[0])"
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Get-ChildItem $shots -Filter 'red_*.png' | Select-Object Name, Length, LastWriteTime




