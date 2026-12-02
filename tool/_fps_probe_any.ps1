# 通用固定机位 FPS 采样：任意地图 + 任意坐标，桌面截屏读取 cl_showfps。
# 用法示例：
#   pwsh tool/_fps_probe_any.ps1 -Map skyscraper_c2 -Prefix fps_c2 `
#        -X 2000 -Y 1250 -Z 540 -Pitch -12 -Yaw 124 -Samples 3
# 说明：只传送，不改地图；结束后恢复 chain.cfg，并关闭游戏。
param(
  [Parameter(Mandatory=$true)][string]$Map,
  [Parameter(Mandatory=$true)][string]$Prefix,
  [Parameter(Mandatory=$true)][double]$X,
  [Parameter(Mandatory=$true)][double]$Y,
  [Parameter(Mandatory=$true)][double]$Z,
  [double]$Pitch = -3,
  [double]$Yaw = 0,
  [int]$Samples = 3,
  [int]$WarmupSec = 10
)
$ErrorActionPreference = 'Continue'
$ws   = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$cfg  = "$gdir\left4dead2\cfg\chain.cfg"
$shots= "$ws\reports\walk_run"
$py   = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$ss   = 'C:\Users\<user>\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\desktop-screen-capture\scripts\screenshot.py'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CFpsAny {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  public static void ForceForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow(); uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid); uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
  public static void Tap(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

# 机位格式固定为「坐标 + 俯仰 + 偏航」，避免 setpos / setang 两条命令的时序被吞。
$posCmd = "setpos $X $Y $Z"
$angCmd = "setang $Pitch $Yaw 0"
$ourBinds = @(
  'bind 1 "noclip"',
  ('bind 2 "' + $posCmd + '"'),
  ('bind 3 "' + $angCmd + '"'),
  'bind 8 "getpos"'
)

Copy-Item -LiteralPath $cfg -Destination "$cfg.fpsany.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-9]\s' -and $_ -notmatch 'TEMP-FPS-ANY' }
$txt += 'sv_cheats 1'
$txt += 'cl_showfps 1'
$txt += 'fps_max 0'
$txt += 'director_stop'
$txt += 'z_common_limit 0'
$txt += '// TEMP-FPS-ANY 通用固定机位 FPS 采样'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force }
Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'coop'
) | Out-Null

# 先等地图装载，再用 getpos 回读确认按键通道真的可用。
$deadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 900
  if (Test-Path -LiteralPath $log) {
    try { $t = [IO.File]::ReadAllText($log); if ($t -match ('Map: ' + [regex]::Escape($Map))) { break } } catch { }
  }
}
Start-Sleep -Seconds 8
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CFpsAny]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1200 }

$ready = $false
for ($i = 0; $i -lt 6 -and -not $ready; $i++) {
  [CFpsAny]::Tap(0x38, 0x09)
  Start-Sleep -Milliseconds 1200
  try {
    $t = [IO.File]::ReadAllText($log)
    if ($t -match '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang') { $ready = $true }
  } catch { }
  if (-not $ready) { Start-Sleep -Milliseconds 2200 }
}
Write-Output "ready=$ready map=$Map pos=($X,$Y,$Z) ang=($Pitch,$Yaw)"

[CFpsAny]::Tap(0x56, 0x2F)   # v = sv_cheats 1
Start-Sleep -Milliseconds 900
[CFpsAny]::Tap(0x31, 0x02)   # 1 = noclip
Start-Sleep -Milliseconds 700
[CFpsAny]::Tap(0x32, 0x03)   # 2 = setpos
Start-Sleep -Milliseconds 700
[CFpsAny]::Tap(0x33, 0x04)   # 3 = setang
Start-Sleep -Milliseconds 700
[CFpsAny]::Tap(0x38, 0x09)   # 8 = getpos
Start-Sleep -Seconds $WarmupSec

for ($i = 1; $i -le $Samples; $i++) {
  Start-Sleep -Seconds 3
  $out = Join-Path $shots ($Prefix + '_s' + $i + '.png')
  & $py $ss $out 2>&1 | Out-Null
  Write-Output "shot $out"
}

# 记下落点，避免出现“拍的其实是出生点”这种废片。
$t = [IO.File]::ReadAllText($log)
$ms = [regex]::Matches($t, '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang')
if ($ms.Count -gt 0) { $m = $ms[$ms.Count - 1]; Write-Output "landing=($($m.Groups[1].Value),$($m.Groups[2].Value),$($m.Groups[3].Value))" }

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.fpsany.bak" -Destination $cfg -Force
Write-Output 'END'
