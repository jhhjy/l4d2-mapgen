# c3 灯塔终局链测试件：StartDisabled=0 + 临时 EndGame 输出，验证边缘触碰链。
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
  'bind 2 "setpos 2745 2866 450"',      # FinaleTrigger 外壳边缘
  'bind 3 "setpos 3000 3170 50"',        # TruckCheck 外侧空地，低高度
  'bind 4 "setang 0 0 0"'               # 面向 +X，准备按 W 走进触发体积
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
  '-applaunch','550','-game','left4dead2','-novid','+map','island_c3_fix2','coop'
) | Out-Null

$deadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 800
  try { $t=[IO.File]::ReadAllText($log); if($t -match 'Map: island_c3_fix2'){ break } } catch {}
}
Start-Sleep -Seconds 15
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if($p){ [CC3Touch]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1000 }
Write-Output 'map_c3_ready'

function Tap([int]$vk,[int]$sc){ [CC3Touch]::Tap([byte]$vk,[byte]$sc) }
function Hold([int]$vk,[int]$sc,[int]$ms){
  [CC3Touch]::keybd_event([byte]$vk,[byte]$sc,0,[UIntPtr]::Zero)
  Start-Sleep -Milliseconds $ms
  [CC3Touch]::keybd_event([byte]$vk,[byte]$sc,2,[UIntPtr]::Zero)
}
function Tail([string]$tag){
 $t=[IO.File]::ReadAllText($log); $lines=$t -split "`r?`n" | Select-Object -Last 6
 Write-Output ($tag+'='+($lines -join ' | '))
}
Tap 0x56 0x2F; Start-Sleep -Milliseconds 900
Tap 0x31 0x02; Start-Sleep -Milliseconds 800
Tap 0x32 0x03; Start-Sleep -Seconds 8
& $py $ss (Join-Path $shots 'chain_c3_fix_edge.png') 2>&1 | Out-Null
Tail 'after_fix_edge_touch'
Tap 0x33 0x04; Start-Sleep -Milliseconds 800
Tap 0x34 0x05; Start-Sleep -Milliseconds 500
Hold 0x57 0x11 2000
Start-Sleep -Seconds 6
& $py $ss (Join-Path $shots 'chain_c3_fix2_truck.png') 2>&1 | Out-Null
Tail 'after_fix_truck_walk'
$t=[IO.File]::ReadAllText($log)
$m=$t -split "`r?`n" | Where-Object { $_ -match 'Game ended|EndGame|credits|Host_Changelevel|setpos into world|Finale' } | Select-Object -Last 8
Write-Output ('markers='+($m -join ' | '))
Write-Output ('getpos_tail='+(($t -split "`r?`n" | Where-Object { $_ -match '^setpos ' } | Select-Object -Last 3) -join ' | '))
$p=Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
Write-Output ('game_alive='+[bool]$p)
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.c3touch.bak" -Destination $cfg -Force
Write-Output 'END'
