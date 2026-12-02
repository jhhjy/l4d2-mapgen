# [DSH-AUDIT-20261118]
# 用途：验证"出生点 + 刷怪"链路。
#   启动游戏进 maze_alone -> 按 F9 生成 nav -> 按 L 把视角转向 +Y -> 按 W 前进 9 秒到中央
#   -> 静置 20 秒观察 Director 刷怪日志里的 MAZE_SPAWN_* / MAZE_PANIC。
# 前置：autoexec.cfg 必须绑定 F9 = nav_generate;nav_save，L = setang 0 90 0，否则按键静默无效。
# 产出：reports\spawn_probe\sp_00_spawn.png / sp_01_mid.png / sp_02_after.png，以及 console.log 命中行。
# 已知隐患（审查时标注，未改逻辑）：
#   1) L97 nav 就绪阈值写 30000 字节，但 hybrid nav 实际只有 15,797 字节，会误判成"nav 没生成"。
#   2) L55/L123 用 Stop-Process -Force 强杀游戏，可能丢 Steam 票据，下次启动报 No Steam logon。
#   3) 截图落在 reports\ 下，与"截图只进桌面\屏幕截图"的新规不一致。
#   4) $game / $w 路径硬编码，换机器即失效。
$ErrorActionPreference = 'Stop'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$shots = Join-Path $w 'reports\spawn_probe'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Add-Type @"
using System;using System.Runtime.InteropServices;using System.Threading;
public class S {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,IntPtr pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint from,uint to,bool attach);
  public static void Tap(byte vk,byte sc){
    keybd_event(vk,sc,0,UIntPtr.Zero); Thread.Sleep(75);
    keybd_event(vk,sc,2,UIntPtr.Zero); Thread.Sleep(120);
  }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void Look(int dx){ mouse_event(1, unchecked((uint)dx), 0, 0, UIntPtr.Zero); }
  public static bool Force(IntPtr h){
    ShowWindow(h,5); BringWindowToTop(h);
    uint target = GetWindowThreadProcessId(h, IntPtr.Zero);
    uint self = GetCurrentThreadId();
    bool ok = false;
    if(AttachThreadInput(self,target,true)){ ok = SetForegroundWindow(h); AttachThreadInput(self,target,false); }
    SetWindowPos(h, IntPtr.Zero, 0,0,1280,720, 0x0040);
    Thread.Sleep(400);
    return GetForegroundWindow()==h;
  }
}
"@
Add-Type -AssemblyName System.Drawing

function Cap([string]$name) {
  try {
    $bmp = New-Object System.Drawing.Bitmap 1280,720
    $gr = [System.Drawing.Graphics]::FromImage($bmp)
    $gr.CopyFromScreen(0,0,0,0,[System.Drawing.Size]::new(1280,720))
    $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
    $gr.Dispose(); $bmp.Dispose()
  } catch { }
}

New-Item -ItemType Directory -Force -Path $shots | Out-Null
Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item $log -Force }

Say 'launch'
Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
  '-insecure','+sv_cheats','1','+map','maze_alone','coop'
) | Out-Null

$loaded=$false
for ($i=0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 30 -EA SilentlyContinue | Out-String
    if ($t -match 'Map: maze_alone') { $loaded=$true; break }
  }
}
Say ("loaded=" + $loaded)
if (-not $loaded) { exit 2 }
Start-Sleep -Seconds 25

$p = Get-Process left4dead2 | Select-Object -First 1
Say ("fg=" + [S]::Force($p.MainWindowHandle))
Start-Sleep -Seconds 2

# 进入游戏：鼠标左键点击窗口中心（L4D2 需要点击进游戏）
[S]::SetCursorPos(640,360)
[S]::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 80
[S]::mouse_event(4,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 1200
[S]::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 80
[S]::mouse_event(4,0,0,0,[UIntPtr]::Zero); Start-Sleep -Seconds 3

Cap 'sp_00_spawn.png'

# 先生成 nav（F9 in autoexec: sv_cheats 1; nav_generate; nav_save）
Say 'tap F9 nav_generate'
[S]::Tap(0x78,0x43)
$nav = Join-Path $game 'left4dead2\maps\maze_alone.nav'
$navReady = $false
for ($s=0; $s -lt 60; $s++) {
  Start-Sleep -Seconds 3
  if (Test-Path $nav) { $sz = (Get-Item $nav).Length; if ($sz -ge 30000) { $navReady=$true; break } }
}
Say ("navReady=" + $navReady + " after " + (($s+1)*3) + "s")

# 朝向中央（L = setang 0 90 0，指向 +Y）
[S]::Tap(0x4C,0x26); Start-Sleep -Milliseconds 600
[S]::Down(0x57,0x11)
Start-Sleep -Seconds 9
[S]::Up(0x57,0x11); Start-Sleep -Seconds 1
Cap 'sp_01_mid.png'
Say 'arrived central area, standby'

# 站在中央静置 20 秒，等 Director 跑刷怪 lambda
$marks = @()
for ($s=0; $s -lt 20; $s++) {
  Start-Sleep -Seconds 1
  $tail = Get-Content $log -Tail 200 -ErrorAction SilentlyContinue | Out-String
  foreach($k in 'MAZE_SPAWN_START','MAZE_SPAWN_MANUAL','MAZE_PANIC'){
    if($tail -match [regex]::Escape($k)){ $marks += "$k@${s}s" }
  }
}
Cap 'sp_02_after.png'
Say ("marks=" + (($marks | Select-Object -Unique) -join ','))
Say '--- 全量 MAZE / spawn 行 ---'
Get-Content $log | Select-String -Pattern 'MAZE_|Spawn|spawn|Infected|infected' | Select-Object -Last 40 | ForEach-Object { Say ("LOG: " + $_.Line) }

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Say 'DONE_SPAWN'
