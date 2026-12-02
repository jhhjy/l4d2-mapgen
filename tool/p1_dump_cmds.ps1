# [DSH-AUDIT-20261118]
# 用途：按 F8 让地图 dump 命令表，然后把整份 console.log 存到 reports\cmd_dump.txt，
#   并筛出 nav / director / infected / z_ / sb_ / bot 等前缀的命令行。
# 作用：反查"这张图里到底有哪些可用命令"，给后面写验收脚本取素材。
$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $g 'left4dead2\console.log'
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Add-Type @"
using System;using System.Runtime.InteropServices;using System.Threading;
public class Q {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); Thread.Sleep(90); keybd_event(vk,sc,2,UIntPtr.Zero); Thread.Sleep(160); }
  public static bool Force(IntPtr h){
    ShowWindow(h,5); BringWindowToTop(h);
    SetWindowPos(h, IntPtr.Zero, 0,0,1280,720, 0x0040);
    Thread.Sleep(400);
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
Say ("fg=" + [Q]::Force($p.MainWindowHandle))
Start-Sleep -Seconds 1
Say 'tap F8 (cmd_dump)'
[Q]::Tap(0x77, 0x42)
Start-Sleep -Seconds 6

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

# 落盘分析
$all = Get-Content $log
$out = Join-Path $w 'reports\cmd_dump.txt'
$all | Set-Content $out -Encoding UTF8
Say ("log lines=" + $all.Count + " saved=" + $out)
Say '--- 含 nav/director/infected/zombie/z_/sb_/bot 的命令行 ---'
$all | Select-String -Pattern '^\s*(nav|director|inf|z_|sb_|bot|actor|ent_|sv_|host_|report|status|cmd)' |
  Select-Object -First 200 | ForEach-Object { Say $_.Line }