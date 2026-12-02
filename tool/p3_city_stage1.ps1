# [DSH-AUDIT-20261118]
# 用途：城市图第一段验收。进图 -> 按两次 F7（每次 sb_add ×3 刷特感）-> 抓日志看 bot/infected/weapon。
# 产出：reports\p3_citytest.log。
# 已知隐患：强杀进程；固定 Start-Sleep 25 秒等加载，慢机器会不够，快机器会浪费。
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
  public static bool Focus(IntPtr h){ ShowWindow(h,5); SetForegroundWindow(h); SetWindowPos(h,IntPtr.Zero,0,0,1280,720,0x0040); Thread.Sleep(500); return true; }
}
"@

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
Say ("loaded=" + $loaded + " after " + [math]::Round($i*0.5,1) + "s")
if (-not $loaded) {
  Say '--- tail ---'
  if (Test-Path $log) { Get-Content $log -Tail 30 | ForEach-Object { Say $_ } }
  exit 2
}
Start-Sleep -Seconds 25

$p = Get-Process left4dead2 | Select-Object -First 1
[K]::Focus($p.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 2
# 点击进游戏
[K]::SetCursorPos(640, 360)
[K]::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 120
[K]::mouse_event(4,0,0,0,[UIntPtr]::Zero); Start-Sleep -Seconds 3
[K]::Tap(0x0D, 0x1C)   # enter 确认
Start-Sleep -Seconds 5

Say 'tap F7 (sb_add x3)'
[K]::Tap(0x76, 0x41)
Start-Sleep -Seconds 8
# 再补一轮
[K]::Tap(0x76, 0x41)
Start-Sleep -Seconds 6

Start-Sleep -Seconds 3
Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Say '--- log evidence ---'
if (Test-Path $log) {
  $all = Get-Content $log
  $all | Select-String -Pattern 'Map: |bot |Bot |sb_add|spawned|infected|inf|weapon|finale|DT: ' |
    Select-Object -Last 60 | ForEach-Object { Say ("LOG: " + $_.Line) }
  Copy-Item $log (Join-Path $w 'reports\p3_citytest.log') -Force
  Say ("saved reports\p3_citytest.log  lines=" + $all.Count)
}
Say 'DONE_STAGE1'