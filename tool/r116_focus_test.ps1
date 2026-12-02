# R116 焦点诊断：只启动一个游戏实例，枚举其窗口并把游戏切到前台。
# 不截图、不改地图，只验证按键注入是否能触发绑定。
param(
  [string]$Map = 'island_c1'
)
$ErrorActionPreference = 'Stop'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$cfg = Join-Path $game 'left4dead2\cfg\r116_shot_bind.cfg'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class R116Win {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  public static List<IntPtr> WindowsFor(uint target) {
    var list = new List<IntPtr>();
    EnumWindows((h,l) => { uint pid; GetWindowThreadProcessId(h, out pid); if(pid==target && IsWindowVisible(h)) list.Add(h); return true; }, IntPtr.Zero);
    return list;
  }
  public static string Title(IntPtr h) { var s=new StringBuilder(256); GetWindowText(h,s,256); return s.ToString(); }
  public static void Force(IntPtr h) {
    SetWindowPos(h, new IntPtr(-1), 0,0,0,0, 0x0001|0x0002|0x0040);
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    System.Threading.Thread.Sleep(300);
    SetWindowPos(h, new IntPtr(-2), 0,0,0,0, 0x0001|0x0002|0x0040);
  }
  public static void Tap(byte vk, byte sc) { keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk, sc, 2, UIntPtr.Zero); System.Threading.Thread.Sleep(140); }
}
"@

# 清理旧日志和旧截图，避免误判。
Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 1
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
Get-ChildItem -LiteralPath (Join-Path $game 'left4dead2\screenshots') -Filter '*.tga' -ErrorAction SilentlyContinue | Remove-Item -Force

$exe = Join-Path $game 'left4dead2.exe'
$p = Start-Process -FilePath $exe -WorkingDirectory $game -ArgumentList @(
  '-novid','-condebug','-windowed','-w','1280','-h','720','-noborder','-nopause',
  '+exec','r116_shot_bind.cfg','+map',$Map
) -PassThru
"PID=$($p.Id)"
$loaded = $false
for ($i=0; $i -lt 180; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path -LiteralPath $log) {
    $t = Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue
    if ($t -and $t.Contains("Map: $Map")) { $loaded=$true; "LOADED_$([math]::Round(($i+1)*0.5,1))s"; break }
  }
  if ($p.HasExited) { "EXITED code=$($p.ExitCode)"; break }
}
if (-not $loaded) { throw '地图未加载' }
Start-Sleep -Seconds 3
$proc = Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
"PROC_ID=$($proc.Id) MAIN_HANDLE=$($proc.MainWindowHandle) MAIN_TITLE=$($proc.MainWindowTitle)"
$wins = [R116Win]::WindowsFor([uint32]$proc.Id)
"WINDOW_COUNT=$($wins.Count)"
foreach ($h in $wins) { "WIN $h TITLE=$([R116Win]::Title($h))" }
$best = $wins | Sort-Object { ([R116Win]::Title($_)).Length } -Descending | Select-Object -First 1
if (-not $best) { throw '找不到可见游戏窗口' }
"FORCE $best"
[R116Win]::Force($best)
Start-Sleep -Milliseconds 700
$fg=[R116Win]::GetForegroundWindow(); "FG=$fg TITLE=$([R116Win]::Title($fg))"
# 只按 8，验证 bind 8 是否触发 echo。
[R116Win]::Tap(0x38,0x09)
Start-Sleep -Seconds 1
$t=Get-Content -LiteralPath $log -Raw
"R116_PREP=$(([regex]::Matches($t,'R116_PREP')).Count)"
"R116_CFG_LOADED=$(([regex]::Matches($t,'R116_CFG_LOADED')).Count)"
# 再按 7，验证机位命令是否执行。
[R116Win]::Tap(0x37,0x08)
Start-Sleep -Seconds 2
$t=Get-Content -LiteralPath $log -Raw
"R116_CAM=$(([regex]::Matches($t,'R116_CAM')).Count)"
$posLines = Select-String -LiteralPath $log -Pattern 'setpos|pos:' -SimpleMatch:$false | Select-Object -Last 4
$posLines | ForEach-Object { $_.Line }
Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
"STOPPED"