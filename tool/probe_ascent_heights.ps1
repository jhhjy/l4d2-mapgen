# ===========================================================================
# probe_ascent_heights.ps1 —— 读取 12 个工事坐标的引擎实际落地高度
# ===========================================================================
# setpos 不带 noclip 时会把 z 钳到地面；用它判断沙袋/机枪/栅栏是否埋坡。
# ===========================================================================
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$out = Join-Path $root 'reports\v13_shots\height_probe.txt'

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

$cfg = Join-Path $game 'left4dead2\cfg\ascent_height_probe.cfg'
@'
sv_cheats 1
director_stop
sb_stop 1
z_common_limit 0
bind 1 "setpos 3100 1550 500; getpos"
bind 2 "setpos 3200 1780 500; getpos"
bind 3 "setpos 3100 2400 900; getpos"
bind 4 "setpos 3200 2580 900; getpos"
bind 5 "setpos 3000 3150 1150; getpos"
bind 6 "setpos 3100 3380 1150; getpos"
bind 7 "setpos 1600 4050 1500; getpos"
bind 8 "setpos 1750 4190 1500; getpos"
bind 9 "setpos 2600 1795 500; getpos"
bind 0 "setpos 2920 4250 1600; getpos"
bind - "setpos 2500 760 200; getpos"
bind = "setpos 2880 980 200; getpos"
'@ | Set-Content -Path $cfg -Encoding ASCII

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class V13Probe {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-condebug','-novid',
  '+sv_cheats','1','+exec','ascent_height_probe.cfg','+map','maze_ascent'
) | Out-Null

$seen = $false
for ($i = 0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (-not (Test-Path $log)) { continue }
  $tail = (Get-Content $log -Tail 80 -ErrorAction SilentlyContinue) -join "`n"
  if ($tail -match 'Map: maze_ascent' -and $tail -match 'Players: .* humans') { $seen = $true; break }
}
if (-not $seen) { throw '地图没有加载' }
Start-Sleep -Seconds 20

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
try { [V13Probe]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [V13Probe]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 700

$keys = @(@(0x31,0x02),@(0x32,0x03),@(0x33,0x04),@(0x34,0x05),@(0x35,0x06),@(0x36,0x07),@(0x37,0x08),@(0x38,0x09),@(0x39,0x0A),@(0x30,0x0B),@(0xBD,0x0C),@(0xBB,0x0D))
foreach ($k in $keys) {
  [V13Probe]::keybd_event($k[0], $k[1], 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 70
  [V13Probe]::keybd_event($k[0], $k[1], 2, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 1200
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$hits = Select-String -Path $log -Pattern 'setpos (-?\d+\.\d+) (-?\d+\.\d+) (-?\d+\.\d+);setang' -AllMatches
$hits | ForEach-Object { $_.Line } | Set-Content $out -Encoding UTF8
Get-Content $out
