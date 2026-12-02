# ===========================================================================
# shot_ascent_v6.ps1 —— 用独立 F11/F12 绑定拍 v6 门套与山顶植被
# ===========================================================================
# 背景：autoexec.cfg 把 F5 绑成 director_status，旧调试脚本按 F5 不会 setpos。
# 这里用未被占用的 F11/F12，并且用 +exec ascent_shot.cfg 在启动时覆盖绑定。
# ===========================================================================
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shots = Join-Path $root 'reports\v6_shots'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

$cfg = Join-Path $game 'left4dead2\cfg\ascent_shot.cfg'
@'
sv_cheats 1
// F11：安全屋门口中景，yaw 90 = 面朝北，能看清门套、门板、门灯
bind F11 "sv_cheats 1; cl_drawhud 0; r_drawviewmodel 0; sv_gravity 0; setpos 2560 4100 1660; setang 2 90 0"
// F12：山顶南侧高位俯拍，避免相机落进南缘岩壁
bind F12 "sv_cheats 1; cl_drawhud 0; r_drawviewmodel 0; sv_gravity 0; setpos 2560 4080 1850; setang 20 90 0"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class V6ShotKey {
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
try { [V6ShotKey]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [V6ShotKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 800

function Tap([byte]$vk, [byte]$scan) {
  [V6ShotKey]::keybd_event($vk, $scan, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [V6ShotKey]::keybd_event($vk, $scan, 2, [UIntPtr]::Zero)
}
function Cap([string]$name) {
  $bmp = New-Object System.Drawing.Bitmap 1280, 720
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280, 720))
  $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

Tap 0x7A 0x57   # F11 门口
Start-Sleep -Seconds 2
Cap 'v6_door_front.png'
Tap 0x7B 0x58   # F12 山顶南侧
Start-Sleep -Seconds 2
Cap 'v6_summit_foliage.png'

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Get-Item (Join-Path $shots 'v6_door_front.png'), (Join-Path $shots 'v6_summit_foliage.png') |
  Select-Object Name, Length, LastWriteTime
