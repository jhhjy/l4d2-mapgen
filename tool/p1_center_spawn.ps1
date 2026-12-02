# [DSH-AUDIT-20261118]
# 用途：验证"出生点搬到街区中央"之后，玩家能不能走到触发区。
#   先把 workspace 的 maze_alone.bsp 复制进游戏目录、把旧 nav 改名，再进图跑一轮。
# 特色：L68 补了回车确认（漏了会卡在菜单）；L82 按 P 读 getpos，核对出生坐标是否真的落在 1920,1560。
# 已知隐患：
#   1) L77 nav 阈值 30000，同样与 hybrid nav(15,797B) 冲突。
#   2) L10-12 每跑一次就生成一个 maze_alone.nav.stale-HHmmss，长期会堆一堆垃圾文件。
#   3) L40/L116 强杀进程，可能丢票据。
$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$log = Join-Path $g 'left4dead2\console.log'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Copy-Item "$w\maps\maze_alone.bsp" "$g\left4dead2\maps\maze_alone.bsp" -Force
$gnav = Join-Path $g 'left4dead2\maps\maze_alone.nav'
if (Test-Path $gnav) {
  Move-Item $gnav ($gnav + '.stale-' + (Get-Date -Format 'HHmmss')) -Force
}
Say 'bsp installed (new spawn=center), old nav moved out'

Add-Type @"
using System;using System.Runtime.InteropServices;using System.Threading;
public class C {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Tap(byte vk,byte sc){
    keybd_event(vk,sc,0,UIntPtr.Zero); Thread.Sleep(80);
    keybd_event(vk,sc,2,UIntPtr.Zero); Thread.Sleep(140);
  }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static bool Force(IntPtr h){
    ShowWindow(h,5); BringWindowToTop(h);
    SetWindowPos(h, IntPtr.Zero, 0,0,1280,720, 0x0040);
    Thread.Sleep(500);
    return GetForegroundWindow()==h;
  }
}
"@

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item $log -Force }
Say 'launch'
Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
  '-insecure','+sv_cheats','1','+exec','probe.cfg','+map','maze_alone','coop'
) | Out-Null
$loaded = $false
for ($i = 0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 30 -EA SilentlyContinue | Out-String
    if ($t -match 'Map: maze_alone') { $loaded = $true; break }
  }
}
Say ("loaded=" + $loaded)
if (-not $loaded) { exit 2 }
Start-Sleep -Seconds 25

$p = Get-Process left4dead2 | Select-Object -First 1
Say ("fg=" + [C]::Force($p.MainWindowHandle))
Start-Sleep -Seconds 2
[C]::SetCursorPos(640, 360)
[C]::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 100
[C]::mouse_event(4,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 100
[C]::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 100
[C]::mouse_event(4,0,0,0,[UIntPtr]::Zero); Start-Sleep -Seconds 2
[C]::Tap(0x0D, 0x1C)          # 回车 = play_maze_smart 里确认进游戏的键，漏了它会卡在菜单
Start-Sleep -Seconds 4
Say 'clicked + enter; gen nav'

# F9 nav_generate（autoexec 绑定）
[C]::Tap(0x78, 0x43)
$waited = 0
while ($waited -lt 60) {
  Start-Sleep -Seconds 2; $waited += 2
  if (Test-Path $gnav) { $sz = (Get-Item $gnav).Length; if ($sz -ge 30000) { break } }
}
Say ("nav done after " + $waited + "s size=" + $(if (Test-Path $gnav) { (Get-Item $gnav).Length } else { 'NONE' }))

# 诊断：按 P 读 getpos，确认玩家真在 (1920,1560)
[C]::Tap(0x50, 0x19)
Start-Sleep -Milliseconds 600
$pl = Get-Content $log -Tail 40 -EA SilentlyContinue | Select-String -Pattern 'setpos' | Select-Object -Last 1
Say ("start pos = " + $(if ($pl) { $pl.Line } else { 'NOT_IN_GAME' }))

# L=设为朝北(90)；按 W 前进 5 秒（出生点到触发区仅 40 单位，1 秒即够，5 秒保险）
[C]::Tap(0x4C, 0x26)
Start-Sleep -Milliseconds 500
[C]::Down(0x57, 0x11)
$marks = @()
for ($s = 0; $s -lt 5; $s++) {
  Start-Sleep -Seconds 1
  $tail = Get-Content $log -Tail 100 -EA SilentlyContinue | Out-String
  foreach ($k in 'MAZE_CENTER_PANIC','MAZE_PANIC','MAZE_SPAWN_MANUAL','MAZE_SPAWN_START') {
    if ($tail -match [regex]::Escape($k)) { $marks += "$k@${s}s" }
  }
}
[C]::Up(0x57, 0x11)
Say ("walk marks = " + (($marks | Select-Object -Unique) -join ','))

# 静置 20 秒等 Director 刷怪（PanicEvent 已触发则 OnSpawnNormal 应落日志）
for ($s = 0; $s -lt 20; $s++) {
  Start-Sleep -Seconds 1
  $tail = Get-Content $log -Tail 200 -EA SilentlyContinue | Out-String
  foreach ($k in 'MAZE_CENTER_PANIC','MAZE_PANIC','MAZE_SPAWN_MANUAL','MAZE_SPAWN_START') {
    if ($tail -match [regex]::Escape($k)) { $marks += "$k@stand$s" }
  }
}
Say ("all marks = " + (($marks | Select-Object -Unique) -join ','))

Say '--- 全量 MAZE/infected/spawn 行 ---'
Get-Content $log | Select-String -Pattern 'MAZE_|spawn|Spawn|infected|Infected' |
  Select-Object -Last 50 | ForEach-Object { Say ("LOG: " + $_.Line) }

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Say 'DONE_CENTER_SPAWN'