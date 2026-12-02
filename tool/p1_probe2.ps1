# [DSH-AUDIT-20261118]
# 用途：最小探针。只做三件事：进图、按 F5/F6/F7、抓 console.log 看 DSH_F6_OK / DSH_F7_OK 出不出。
# 前置：autoexec 里绑定 F5/F6/F7 三个测试命令。
# 已知隐患：强杀进程；Steam 路径硬编码在 C 盘。
$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $g 'left4dead2\console.log'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Threading;
public class P {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,IntPtr pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint from,uint to,bool attach);
  public static void Tap(byte vk,byte sc){
    keybd_event(vk,sc,0,UIntPtr.Zero);
    Thread.Sleep(80);
    keybd_event(vk,sc,2,UIntPtr.Zero);
    Thread.Sleep(150);
  }
  public static bool Force(IntPtr h){
    ShowWindow(h,5);
    uint target = GetWindowThreadProcessId(h, IntPtr.Zero);
    uint self = GetCurrentThreadId();
    bool ok = false;
    if(AttachThreadInput(self,target,true)){
      ok = SetForegroundWindow(h);
      AttachThreadInput(self,target,false);
    }
    BringWindowToTop(h);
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
$got = [P]::Force($p.MainWindowHandle)
Say ("force=" + $got)
[P]::Tap(0x74, 0x3F)
Start-Sleep -Seconds 3
[P]::Tap(0x75, 0x40)
Start-Sleep -Seconds 3
[P]::Tap(0x76, 0x41)
Start-Sleep -Seconds 4

Say '--- log after F5/F6/F7 ---'
$all = Get-Content $log
$hit = $all | Select-String -Pattern 'DSH_F6_OK|DSH_F7_OK|director|Infected|infected|Director' | Select-Object -Last 40
if($hit){ $hit | ForEach-Object { Say ("LOG: " + $_.Line) } } else { Say 'NO MATCH'; $all | Select-Object -Last 20 | ForEach-Object { Say ("LOG: " + $_) } }

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Say 'DONE_PROBE2'