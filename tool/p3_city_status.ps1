# [DSH-AUDIT-20261118]
# 用途：城市图第二段。用 Mark() 往 console.log 写 DSH_MARK_A/B/C 三个时间分界，
#   再按 O 读 status、按三次 F7 加特感，对比分界前后 bot 数量变化。
# ⚠️ 重点隐患：L23 的 Mark() 用外部进程 Add-Content 追加写 console.log。
#   如果游戏以独占方式持有该文件，这一句会抛异常，而脚本开了 $ErrorActionPreference='Stop'，
#   会直接中断全程。若遇到脚本莫名停在 A_BEFORE 之前，先怀疑这个。
$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $g 'left4dead2\console.log'
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$map = 'citytest'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Add-Type @"
using System;using System.Runtime.InteropServices;using System.Threading;
public class K {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); Thread.Sleep(85); keybd_event(vk,sc,2,UIntPtr.Zero); Thread.Sleep(150); }
  public static void Focus(IntPtr h){ ShowWindow(h,5); SetForegroundWindow(h); SetWindowPos(h,IntPtr.Zero,0,0,1280,720,0x0040); Thread.Sleep(500); }
}
"@

function Mark([string]$t) { Add-Content -Path $log -Value ("DSH_MARK_" + $t) -Encoding ASCII }

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
if (Test-Path $log) { Remove-Item $log -Force }

Say ("launch " + $map)
Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
  '-insecure','+sv_cheats','1','+exec','probe.cfg','+map',$map,'coop'
) | Out-Null

$loaded = $false
for ($i = 0; $i -lt 300; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 40 -EA SilentlyContinue | Out-String
    if ($t -match ('Map: ' + $map)) { $loaded = $true; break }
  }
}
Say ("loaded=" + $loaded)
if (-not $loaded) { exit 2 }
Start-Sleep -Seconds 25

$p = Get-Process left4dead2 | Select-Object -First 1
[K]::Focus($p.MainWindowHandle)
Start-Sleep -Seconds 2
# 点击进游戏
[K]::SetCursorPos(640, 360)
[K]::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 120
[K]::mouse_event(4,0,0,0,[UIntPtr]::Zero); Start-Sleep -Seconds 3
[K]::Tap(0x0D, 0x1C)
Start-Sleep -Seconds 6

Mark 'A_BEFORE'
Say 'O = status (before sb_add)'
[K]::Tap(0x4F, 0x18)
Start-Sleep -Seconds 4

Say 'F7 = sb_add x3'
[K]::Tap(0x76, 0x41); Start-Sleep -Seconds 6
[K]::Tap(0x76, 0x41); Start-Sleep -Seconds 6
[K]::Tap(0x76, 0x41); Start-Sleep -Seconds 6

Mark 'B_AFTER_SBADD'
Say 'O = status (after sb_add)'
[K]::Tap(0x4F, 0x18)
Start-Sleep -Seconds 5

Mark 'C_END'
Start-Sleep -Seconds 3
Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Say '--- markers + status + bot 行 ---'
$all = Get-Content $log
$idxA = ($all | Select-String 'DSH_MARK_A' | Select-Object -First 1).LineNumber
$idxB = ($all | Select-String 'DSH_MARK_B' | Select-Object -First 1).LineNumber
$idxC = ($all | Select-String 'DSH_MARK_C' | Select-Object -First 1).LineNumber
Say ("marker lines A={0} B={1} C={2}" -f $idxA, $idxB, $idxC)
if ($idxB) { $all[($idxB-1)..([Math]::Min($all.Count-1,$idxB+45))] | ForEach-Object { Say ("B: " + $_) } }
Say '--- all bot/player 行 ---'
$all | Select-String -Pattern 'bot |bots|Bot|Players:|Rochelle|Coach|Ellis|Nick|SURVIVOR|sb_' | ForEach-Object { Say ("ST: " + $_.Line) }
Copy-Item $log (Join-Path $w 'reports\p3_status.log') -Force
Say ('saved lines=' + $all.Count)
Say 'DONE_STAGE1B'