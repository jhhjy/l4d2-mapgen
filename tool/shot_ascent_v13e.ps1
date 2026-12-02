# ===========================================================================
# shot_ascent_v13e.ps1 —— 隐藏 prop_static 的工事验收图
# ===========================================================================
# 树/散石大多是 prop_static，r_drawstaticprops 0 只去掉这些，不隐藏
# prop_dynamic 的沙袋、50cal、 police 栅栏和铁丝网。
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

$cfg = Join-Path $game 'left4dead2\cfg\ascent_shot_v13e.cfg'
@'
sv_cheats 1
cl_drawhud 0
r_drawviewmodel 0
director_stop
sb_stop 1
z_common_limit 0
bind 1 "sv_cheats 1; noclip; r_drawstaticprops 0; cl_drawhud 0; r_drawviewmodel 0; setpos 3250 1890 560; setang 38 247 0; getpos"
bind 2 "sv_cheats 1; noclip; r_drawstaticprops 0; cl_drawhud 0; r_drawviewmodel 0; setpos 3100 1600 450; setang 5 50 0; getpos"
bind 3 "sv_cheats 1; noclip; r_drawstaticprops 0; cl_drawhud 0; r_drawviewmodel 0; setpos 4000 1660 450; setang 5 90 0; getpos"
bind 4 "sv_cheats 1; noclip; r_drawstaticprops 0; cl_drawhud 0; r_drawviewmodel 0; setpos 3300 3260 1120; setang 0 180 0; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class V13EKey {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-condebug','-novid',
  '+sv_cheats','1','+exec','ascent_shot_v13e.cfg','+map','maze_ascent'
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
try { [V13EKey]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [V13EKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [V13EKey]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [V13EKey]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
}
function Cap([string]$name) {
  $bmp = New-Object System.Drawing.Bitmap 1280,720
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280,720))
  $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

$views = @(
  @('v13e_mg_behind_clean.png', 0x31, 0x02),
  @('v13e_mg_front_clean.png',  0x32, 0x03),
  @('v13e_wire_clean.png',      0x33, 0x04),
  @('v13e_bags_clean.png',      0x34, 0x05)
)
foreach ($v in $views) {
  Tap $v[1] $v[2]
  Start-Sleep -Seconds 6
  Cap $v[0]
  Write-Host "shot $($v[0])"
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Get-ChildItem $shots -Filter 'v13e_*.png' | Select-Object Name, Length, LastWriteTime
