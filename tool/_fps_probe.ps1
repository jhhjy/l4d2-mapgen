# 固定机位 FPS 对比：游戏内只传送，不调用 screenshot；用桌面截屏读取 cl_showfps。
# 用法：pwsh -File tool\_fps_probe.ps1 -Map skyscraper_c3 -Prefix fps_new -Cam b
param(
  [string]$Map = 'skyscraper_c3',
  [string]$Prefix = 'fps_probe',
  [ValidateSet('a','b','c')][string]$Cam = 'b',
  [int]$Samples = 3,
  [int]$WarmupSec = 8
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
public class CFpsProbe {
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

# 三个机位与 _campaign_view street 一致；默认 b 机位（横街、楼体最密）。
$camCmd = switch ($Cam) {
  'a' { @('2000','1250','540','-4','122') }
  'b' { @('900','2380','540','-4','265') }
  'c' { @('-1900','1700','540','-4','232') }
}
$ourBinds = @(
  'bind 1 "noclip"',
  ('bind 2 "setpos ' + ($camCmd[0..2] -join ' ') + '"'),
  ('bind 3 "setang ' + ($camCmd[3..4] -join ' ') + ' 0"'),
  'bind 8 "getpos"'
)

Copy-Item -LiteralPath $cfg -Destination "$cfg.fpsprobe.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-9]\s' -and $_ -notmatch 'TEMP-FPS-PROBE' }
$txt += 'sv_cheats 1'
$txt += 'cl_showfps 1'
$txt += 'fps_max 0'
$txt += 'director_stop'
$txt += 'z_common_limit 0'
$txt += '// TEMP-FPS-PROBE'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force }
Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'coop'
) | Out-Null

$deadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 900
  if (Test-Path -LiteralPath $log) {
    try { $t = [IO.File]::ReadAllText($log); if ($t -match ('Map: ' + $Map)) { break } } catch { }
  }
}
Start-Sleep -Seconds 8
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CFpsProbe]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1200 }

# 先按 8 确认命令通道；读到 setpos 行才继续。
$ready = $false
for ($i = 0; $i -lt 6 -and -not $ready; $i++) {
  [CFpsProbe]::Tap(0x38, 0x09)
  Start-Sleep -Milliseconds 1200
  try {
    $t = [IO.File]::ReadAllText($log)
    if ($t -match '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang') { $ready = $true }
  } catch { }
  if (-not $ready) { Start-Sleep -Milliseconds 2200 }
}
Write-Output "ready=$ready cam=$Cam map=$Map"

[CFpsProbe]::Tap(0x56, 0x2F)   # v = sv_cheats 1
Start-Sleep -Milliseconds 900
[CFpsProbe]::Tap(0x31, 0x02)   # 1 = noclip
Start-Sleep -Milliseconds 700
[CFpsProbe]::Tap(0x32, 0x03)   # 2 = setpos
Start-Sleep -Milliseconds 700
[CFpsProbe]::Tap(0x33, 0x04)   # 3 = setang
Start-Sleep -Milliseconds 700
[CFpsProbe]::Tap(0x38, 0x09)   # 8 = getpos
Start-Sleep -Seconds $WarmupSec
Start-Sleep -Seconds $WarmupSec
for ($i = 1; $i -le $Samples; $i++) {
  Start-Sleep -Seconds 3
  $out = Join-Path $shots ($Prefix + '_' + $Cam + '_s' + $i + '.png')
  & $py $ss $out 2>&1 | Out-Null
  Write-Output "shot $out"
}

$t = [IO.File]::ReadAllText($log)
$ms = [regex]::Matches($t, '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang')
if ($ms.Count -gt 0) { $m = $ms[$ms.Count - 1]; Write-Output "landing=($($m.Groups[1].Value),$($m.Groups[2].Value),$($m.Groups[3].Value))" }

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.fpsprobe.bak" -Destination $cfg -Force
Write-Output 'END'
