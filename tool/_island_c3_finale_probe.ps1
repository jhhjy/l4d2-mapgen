# c3 灯塔终局链逻辑实测：不走玩家碰撞体，直接用 ent_fire 触发实体输入。
# 目的：区分 StartDisabled / relay 断链 / game_end 本身不工作。
param()
$ErrorActionPreference = 'Continue'
$ws   = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$cfg  = "$gdir\left4dead2\cfg\chain.cfg"

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CC3Logic {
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

$binds = @(
  'bind 2 "ent_fire FinaleTrigger touch"',
  'bind 3 "ent_fire TruckCheck touch"',
  'bind 4 "ent_fire FinaleRelay trigger"',
  'bind 5 "ent_fire FinaleRelay2 trigger"',
  'bind 6 "ent_fire FinaleEnd EndGame"',
  'bind 7 "ent_fire TruckCheck enable"'
)
Copy-Item -LiteralPath $cfg -Destination "$cfg.c3logic.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-9]\s' -and $_ -notmatch 'TEMP-C3-LOGIC' }
$txt += 'sv_cheats 1'
$txt += '// TEMP-C3-LOGIC'
$txt += $binds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force }
Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','+map','island_c3','coop'
) | Out-Null

$deadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 800
  try { $t=[IO.File]::ReadAllText($log); if($t -match 'Map: island_c3'){ break } } catch {}
}
Start-Sleep -Seconds 15
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if($p){ [CC3Logic]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1000 }
Write-Output 'map_c3_ready'

function Tap([int]$vk,[int]$sc){ [CC3Logic]::Tap([byte]$vk,[byte]$sc) }
function Tail([string]$tag) {
  $t=[IO.File]::ReadAllText($log)
  $lines=$t -split "`r?`n" | Select-Object -Last 6
  Write-Output ($tag + '=' + ($lines -join ' | '))
}
function Markers([string]$tag) {
  $t=[IO.File]::ReadAllText($log)
  $m=$t -split "`r?`n" | Where-Object { $_ -match 'Game ended|EndGame|credits|Host_Changelevel|input|Finale|Truck' } | Select-Object -Last 8
  Write-Output ($tag + '=' + ($m -join ' | '))
}

Tap 0x56 0x2F; Start-Sleep -Milliseconds 900   # v
Tap 0x32 0x03; Start-Sleep -Seconds 3          # 2 FinaleTrigger touch
Tail 'after_finale_touch'
Markers 'markers_finale_touch'

Tap 0x33 0x04; Start-Sleep -Seconds 6          # 3 TruckCheck touch (natural)
Markers 'markers_truck_natural'

Tap 0x34 0x05; Start-Sleep -Seconds 2          # 4 FinaleRelay trigger
Tap 0x33 0x04; Start-Sleep -Seconds 6          # 3 TruckCheck touch again
Markers 'markers_truck_after_relay'

Tap 0x37 0x08; Start-Sleep -Seconds 2          # 7 TruckCheck enable
Tap 0x33 0x04; Start-Sleep -Seconds 6          # 3 TruckCheck touch (forced)
Markers 'markers_truck_forced'

Tap 0x35 0x06; Start-Sleep -Seconds 4          # 5 FinaleRelay2 trigger
Markers 'markers_relay2'

Tap 0x36 0x07; Start-Sleep -Seconds 4          # 6 FinaleEnd EndGame direct
Markers 'markers_endgame'

$p=Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
Write-Output ('game_alive=' + [bool]$p)
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.c3logic.bak" -Destination $cfg -Force
Write-Output 'END'
