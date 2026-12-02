param(
  [Parameter(Mandatory=$true)][string]$Map,
  [int]$TimeoutSec = 260
)
# _gen_nav.ps1 —— 给单张图跑 nav_generate + nav_save，产出 <map>.nav
# 为什么必须做：maps 目录里一张 .nav 都没有，没有 nav 就没有 AI 寻路、没有尸潮推进、救援也不认路，
# 图只能靠 noclip 看，不能"完整地玩"。
$ErrorActionPreference = 'Continue'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$cfg  = "$gdir\left4dead2\cfg\chain.cfg"
$nav  = "$gdir\left4dead2\maps\$Map.nav"

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CNav {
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
  public static void Tap(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@ | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $nav) { Remove-Item -LiteralPath $nav -Force }
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'coop') | Out-Null

# 等地图装载
$deadline = (Get-Date).AddSeconds(150)
$loaded = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 900
  if (Test-Path $log) {
    try { $t = [IO.File]::ReadAllText($log); if ($t -match ("Map: " + $Map)) { $loaded = $true; break } } catch { }
  }
}
"NAV $Map loaded=$loaded $(Get-Date -Format o)"
if (-not $loaded) { Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force; exit 1 }
Start-Sleep -Seconds 8

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CNav]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1200 }

# v = sv_cheats 1（nav_generate 需要）

[CNav]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 900
# y = nav_generate
[CNav]::Tap(0x59, 0x15)
$t0 = Get-Date
$done = $false
while (((Get-Date) - $t0).TotalSeconds -lt $TimeoutSec) {
  Start-Sleep -Seconds 5
  try {
    $t = [IO.File]::ReadAllText($log)
    if ($t -match '(?i)nav[^\n]*(finished|complete)|Generation[^\n]*(finished|complete)|nav_generate[^\n]*done') { $done = $true; break }
  } catch { }
}
"NAV $Map generate_done=$done elapsed=$([int]((Get-Date) - $t0).TotalSeconds)s"
Start-Sleep -Seconds 4
# j = nav_save
[CNav]::Tap(0x4A, 0x24)
Start-Sleep -Seconds 6
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $nav) { "NAV $Map saved size=$((Get-Item $nav).Length)" } else { "NAV $Map SAVED_MISSING" }
