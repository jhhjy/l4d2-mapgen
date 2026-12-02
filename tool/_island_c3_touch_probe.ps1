# c3 灯塔终局链物理触碰实测：把玩家碰撞体放到触发体积内、抬高避开地板。
# 只读测试，不改 BSP/VMF/nav。
param()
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
public class CC3Touch {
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
  'bind 1 "noclip"',
  'bind 2 "setpos 2745 2866 450"',      # FinaleTrigger 内，抬高避地板
  'bind 3 "setpos 3112.85 3132.05 122"',# TruckCheck 内，抬高避地板
  'bind 4 "getpos"'
)
Copy-Item -LiteralPath $cfg -Destination "$cfg.c3touch.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-9]\s' -and $_ -notmatch 'TEMP-C3-TOUCH' }
$txt += 'sv_cheats 1'
$txt += '// TEMP-C3-TOUCH'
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
if($p){ [CC3Touch]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1000 }
Write-Output 'map_c3_ready'

function Tap([int]$vk,[int]$sc){ [CC3Touch]::Tap([byte]$vk,[byte]$sc) }
function Tail([string]$tag){
 $t=[IO.File]::ReadAllText($log); $lines=$t -split "`r?`n" | Select-Object -Last 6
 Write-Output ($tag+'='+($lines -join ' | '))
}
Tap 0x56 0x2F; Start-Sleep -Milliseconds 900
Tap 0x31 0x02; Start-Sleep -Milliseconds 800
Tap 0x32 0x03; Start-Sleep -Seconds 5
& $py $ss (Join-Path $shots 'chain_c3_touch_finale.png') 2>&1 | Out-Null
Tail 'after_finale_touch'
Tap 0x33 0x04; Start-Sleep -Seconds 10
& $py $ss (Join-Path $shots 'chain_c3_touch_truck.png') 2>&1 | Out-Null
$t=[IO.File]::ReadAllText($log)
$m=$t -split "`r?`n" | Where-Object { $_ -match 'Game ended|EndGame|credits|Host_Changelevel|setpos into world' } | Select-Object -Last 6
Write-Output ('markers='+($m -join ' | '))
Write-Output ('getpos_tail='+(($t -split "`r?`n" | Where-Object { $_ -match '^setpos ' } | Select-Object -Last 3) -join ' | '))
$p=Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
Write-Output ('game_alive='+[bool]$p)
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.c3touch.bak" -Destination $cfg -Force
Write-Output 'END'
