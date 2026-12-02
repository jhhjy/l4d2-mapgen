# 农场 p1 桌面截图：把玩家直接放到 p1，再用桌面捕获裁出游戏窗口，避开 Source 引擎截图的分辨率错位
param([string]$Map = 'wheat_c1')

$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$dir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$dir\left4dead2\console.log"
$shots = "$root\reports\walk_run"
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class FarmCap {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool c);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  public static void Force(IntPtr h) {
    IntPtr fg = GetForegroundWindow(); uint p1 = 0; uint p2 = 0;
    uint tf = GetWindowThreadProcessId(fg, out p1);
    uint tt = GetWindowThreadProcessId(h, out p2);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
}
"@

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

# 直接启动，固定 1280x720；不用 Steam 的默认 2K 分辨率，避免窗口与后台缓冲不一致
Start-Process -FilePath (Join-Path $dir 'left4dead2.exe') -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','+map',$Map,'coop'
) -WorkingDirectory $dir | Out-Null

$loaded = $false
for ($i = 0; $i -lt 200; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path -LiteralPath $log) {
    $tail = Get-Content -LiteralPath $log -Tail 30 -ErrorAction SilentlyContinue | Out-String
    if ($tail -match ('Map: ' + $Map)) { $loaded = $true; break }
  }
}
if (-not $loaded) { throw '地图没加载' }
Start-Sleep -Seconds 14

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程没起来' }
[FarmCap]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[FarmCap]::Force($proc.MainWindowHandle)
Start-Sleep -Milliseconds 800

# 控制台输入：先开作弊，再把视角放到 p1
[System.Windows.Forms.SendKeys]::SendWait('~')
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait('sv_cheats 1{ENTER}')
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait('setpos -1420 -3167 600{ENTER}')
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait('setang 0 36.2 0{ENTER}')
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait('~')
Start-Sleep -Seconds 4

# 桌面整屏捕获后裁出左上角 1280x720 的游戏窗口
$full = Join-Path $shots 'farm_p1_desktop_full.png'
& $py -c "from PIL import ImageGrab; im=ImageGrab.grab(); im.save(r'$full'); print(im.size)" 2>&1 | Out-Null
& $py -c "from PIL import Image; im=Image.open(r'$full'); im.crop((0,0,1280,720)).save(r'$(Join-Path $shots 'wheat_c1_vvisonly_p1_20261122.png')')" 2>&1 | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Get-Item -LiteralPath (Join-Path $shots 'wheat_c1_vvisonly_p1_20261122.png') | Select-Object FullName, Length | Format-List
