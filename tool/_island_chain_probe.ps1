# 海岛三关串关/终局链实测：c1 触发点 -> c2 -> c3 灯塔 -> 码头 -> 结束。
# 只读测试：不修改 BSP/VMF/nav，只在游戏里 setpos 到已有 trigger 体积中心。
param(
  [string]$StartMap = 'island_c1'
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
public class CChainProbe {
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

$ourBinds = @(
  'bind 1 "noclip"',
  'bind 2 "setpos -2835.85 -223.65 909.52"',   # c1 finale_end_trigger 中心
  'bind 3 "setpos 2179.69 2436.81 1713.14"',  # c2 finale_end_trigger 中心
  'bind 4 "setpos 2866.39 2866.39 397.01"',   # c3 FinaleTrigger 中心
  'bind 5 "setpos 3170.45 3170.45 86"',       # c3 TruckCheck 中心
  'bind 6 "setpos 233.68 1181.02 817.02"',    # c3 rescue_board 中心
  'bind 8 "getpos"'
)

Copy-Item -LiteralPath $cfg -Destination "$cfg.chainprobe.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-9]\s' -and $_ -notmatch 'TEMP-CHAIN-PROBE' }
$txt += 'sv_cheats 1'
$txt += 'cl_showfps 1'
$txt += '// TEMP-CHAIN-PROBE'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force }
Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','+map',$StartMap,'coop'
) | Out-Null

function WaitMap([string]$name, [int]$sec = 90) {
  $deadline = (Get-Date).AddSeconds($sec)
  while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 800
    try {
      $t = [IO.File]::ReadAllText($log)
      if ($t -match ('Map: ' + [regex]::Escape($name))) { return $true }
    } catch { }
  }
  return $false
}
function FocusGame() {
  $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($p) { [CChainProbe]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1000 }
}
function Tap([int]$vk, [int]$sc) { [CChainProbe]::Tap([byte]$vk,[byte]$sc) }

$ok1 = WaitMap $StartMap 180
Start-Sleep -Seconds 8
Write-Output "start_$StartMap=$ok1"
if (-not $ok1) { Write-Output 'FAIL start map'; exit 1 }
FocusGame
Tap 0x56 0x2F; Start-Sleep -Milliseconds 800   # v = sv_cheats
Tap 0x31 0x02; Start-Sleep -Milliseconds 800   # 1 = noclip
Tap 0x32 0x03; Start-Sleep -Seconds 4          # 2 = c1 trigger
Write-Output ('after_c1_trigger log_has_c2=' + ([IO.File]::ReadAllText($log) -match 'Map: island_c2'))

$ok2 = WaitMap 'island_c2' 60
Write-Output "map_island_c2=$ok2"
if ($ok2) {
  Start-Sleep -Seconds 5; FocusGame
  Tap 0x56 0x2F; Start-Sleep -Milliseconds 800
  Tap 0x31 0x02; Start-Sleep -Milliseconds 800
  Tap 0x33 0x04; Start-Sleep -Seconds 4
  Write-Output ('after_c2_trigger log_has_c3=' + ([IO.File]::ReadAllText($log) -match 'Map: island_c3'))
}

$ok3 = WaitMap 'island_c3' 60
Write-Output "map_island_c3=$ok3"
if ($ok3) {
  Start-Sleep -Seconds 5; FocusGame
  Tap 0x56 0x2F; Start-Sleep -Milliseconds 800
  Tap 0x31 0x02; Start-Sleep -Milliseconds 800
  Tap 0x34 0x05; Start-Sleep -Seconds 4          # 4 = FinaleTrigger
  Write-Output 'at_finale_trigger'
  & $py $ss (Join-Path $shots 'chain_c3_finale.png') 2>&1 | Out-Null
  Tap 0x35 0x06; Start-Sleep -Seconds 10         # 5 = TruckCheck
  Write-Output ('after_truck log_tail=' + (([IO.File]::ReadAllText($log) -split "`r?`n" | Select-Object -Last 6) -join ' | '))
  & $py $ss (Join-Path $shots 'chain_c3_after_truck.png') 2>&1 | Out-Null
}

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
Write-Output ('game_alive=' + [bool]$p)
Write-Output ('getpos_tail=' + (([IO.File]::ReadAllText($log) -split "`r?`n" | Where-Object { $_ -match '^setpos ' } | Select-Object -Last 3) -join ' | '))

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.chainprobe.bak" -Destination $cfg -Force
Write-Output 'END'
