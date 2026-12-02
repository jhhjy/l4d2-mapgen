# 海岛高空俯拍：确认海岸线、山脊与海面整体形态。
# 用法：pwsh -File tool/_island_overview.ps1 -Map island_beauty_20261124 -Pos "0 0 1800" -Ang "-55 0 0" -Name island_overview
param(
  [string]$Map = 'island_beauty_20261124',
  [string]$Pos = '0 0 1800',
  [string]$Ang = '-55 0 0',
  [string]$Name = 'island_overview'
)
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$dir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$dir\left4dead2\console.log"
$shots = "$root\reports\walk_run"
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
if (!(Test-Path $shots)) { New-Item -ItemType Directory -Path $shots -Force | Out-Null }

Add-Type -AssemblyName System.Windows.Forms,System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class IslandCap {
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

Start-Process -FilePath (Join-Path $dir 'left4dead2.exe') -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause',
  '+map',$Map,'coop'
) -WorkingDirectory $dir | Out-Null

$loaded = $false
for ($i = 0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $tail = Get-Content $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
    if ($tail -match ('Map: ' + [regex]::Escape($Map))) { $loaded = $true; break }
  }
}
if (-not $loaded) { throw '地图没加载' }
Start-Sleep -Seconds 12

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程没起来' }
[IslandCap]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[IslandCap]::Force($proc.MainWindowHandle)
Start-Sleep -Milliseconds 800

[System.Windows.Forms.SendKeys]::SendWait('~')
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait('sv_cheats 1{ENTER}')
Start-Sleep -Milliseconds 400
[System.Windows.Forms.SendKeys]::SendWait('god{ENTER}')
Start-Sleep -Milliseconds 300
[System.Windows.Forms.SendKeys]::SendWait('noclip{ENTER}')
Start-Sleep -Milliseconds 300
[System.Windows.Forms.SendKeys]::SendWait("setpos $Pos{ENTER}")
Start-Sleep -Milliseconds 400
[System.Windows.Forms.SendKeys]::SendWait("setang $Ang{ENTER}")
Start-Sleep -Milliseconds 400
[System.Windows.Forms.SendKeys]::SendWait('~')
Start-Sleep -Seconds 5

$full = Join-Path $shots ($Name + '_full.png')
& $py -c "from PIL import ImageGrab; im=ImageGrab.grab(); im.save(r'$full'); print(im.size)" 2>&1 | Out-Null
$out = Join-Path $shots ($Name + '.png')
& $py -c "from PIL import Image; im=Image.open(r'$full'); im.crop((0,0,1280,720)).save(r'$out')" 2>&1 | Out-Null
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output ('SHOT=' + $out)
Write-Output ('ERRTAIL=' + ((Get-Content $log -Tail 8 -ErrorAction SilentlyContinue) -join ' | '))
