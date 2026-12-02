# ===========================================================================
# probe_ascent_views.ps1 —— v26 关卡复查机位：turn3 中继站小屋（接近/门口/侧后/室内）、天线远景、turn2 缓存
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

$cfg = Join-Path $game 'left4dead2\cfg\ascent_views_v28.cfg'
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
bind 4 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4310 3050 1140; setang 4 270 0; getpos"
bind 5 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4500 3100 980; setang 3 212 0; getpos"
bind 6 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 2600 2430 955; setang -8 18 0; getpos"
bind 7 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 950 2050 670; setang 4 135 0; getpos"
bind 8 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4312 2660 1000; setang 10 90 0; getpos"
bind 9 "sv_cheats 1; mat_fullbright 0; r_drawstaticprops 1; cl_drawhud 0; r_drawviewmodel 0; setpos 4520 2920 980; setang 2 180 0; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class V26Key {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
}
'@

Start-Process -FilePath 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe' -ArgumentList @(
  '-game','left4dead2','-condebug','-novid',
  '+sv_cheats','1','+exec','ascent_views_v28.cfg','+map','maze_ascent'
) | Out-Null

Start-Sleep -Seconds 12
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class V26Click {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint cButtons, UIntPtr dwExtraInfo);
}
'@
try {
  [V26Click]::SetCursorPos(1397, 807) | Out-Null
  Start-Sleep -Milliseconds 250
  [V26Click]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
  [V26Click]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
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
try { [V26Key]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [V26Key]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [V26Key]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [V26Key]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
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
  @('v28_hut_approach.png', 0x31, 0x02),
  @('v28_hut_door.png', 0x32, 0x03),
  @('v28_stair_entry.png', 0x33, 0x04),
  @('v28_roof_deck.png', 0x34, 0x05),
  @('v28_hut_from_arena.png', 0x35, 0x06),
  @('v28_antenna_leg3.png', 0x36, 0x07),
  @('v28_turn2_cache.png', 0x37, 0x08),
  @('v28_hut_base.png', 0x38, 0x09),
  @('v28_hut_east_base.png', 0x39, 0x0A)
)
foreach ($v in $views) {
  Tap $v[1] $v[2]
  Start-Sleep -Seconds 6
  Cap $v[0]
  Write-Host "shot $($v[0])"
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Get-ChildItem $shots -Filter 'v26_*.png' | Select-Object Name, Length, LastWriteTime




