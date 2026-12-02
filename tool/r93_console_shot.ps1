# R93：用游戏内控制台命令截图，避开 -console 与暂停菜单盖住画面。
param(
  [string]$Map = 'island_c1',
  [string]$Pos = '-2636.3 147.7 821.1',
  [string]$Ang = '320.8 -28.6 0',
  [string]$Shot = 'r93_island_c1_planterB_after_engine'
)
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = "$gdir\left4dead2\cfg\chain.cfg"
$shotDir = "$gdir\left4dead2\screenshots"

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;using System.Runtime.InteropServices;
public class R93View {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  public static bool Force(IntPtr h){
    uint pid; uint tid = GetWindowThreadProcessId(h, out pid); uint me = GetCurrentThreadId();
    AttachThreadInput(me, tid, true); ShowWindow(h, 9); BringWindowToTop(h);
    bool ok = SetForegroundWindow(h); AttachThreadInput(me, tid, false); return ok;
  }
}
"@

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','-windowed','-w','1280','-h','720',
  '+map',$Map,'+exec','chain.cfg','coop'
) | Out-Null

$deadline = (Get-Date).AddSeconds(180)
$ready = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 800
  if (Test-Path $log) {
    try {
      $t = [IO.File]::ReadAllText($log)
      if ($t -match ('Map: ' + $Map)) { $ready = $true; break }
    } catch { }
  }
}
"LOADED=$ready" | Tee-Object -FilePath "$root\reports\r93_engine_view.log"
if (-not $ready) { Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force; exit 2 }
Start-Sleep -Seconds 12

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [R93View]::Force($p.MainWindowHandle); Start-Sleep -Milliseconds 900 }

# 控制台由 -console 打开；保持打开直接输入命令，最后用引擎 screenshot，不依赖桌面抓屏。
$send = {
  param([string]$text)
  [System.Windows.Forms.SendKeys]::SendWait($text + '{ENTER}')
  Start-Sleep -Milliseconds 450
}
& $send 'gameui_hide'
& $send 'sv_cheats 1'
& $send 'god'
& $send 'noclip'
& $send 'director_stop'
& $send ('setpos ' + $Pos)
& $send ('setang ' + $Ang)
Start-Sleep -Seconds 2
& $send ('screenshot ' + $Shot)
Start-Sleep -Seconds 3

# 找最新 TGA，并把路径写入日志。
$tga = Get-ChildItem -LiteralPath $shotDir -Filter '*.tga' -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($tga) { "TGA=$($tga.FullName) $($tga.Length) B" | Tee-Object -FilePath "$root\reports\r93_engine_view.log" -Append }
else { 'TGA=NONE' | Tee-Object -FilePath "$root\reports\r93_engine_view.log" -Append }

$last = Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
$last | Out-File "$root\reports\r93_console_post.txt" -Encoding utf8
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
"END" | Tee-Object -FilePath "$root\reports\r93_engine_view.log" -Append
