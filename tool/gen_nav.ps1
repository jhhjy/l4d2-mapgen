$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$maps = Join-Path $dir "left4dead2\maps"
$addons = Join-Path $dir "left4dead2\addons"
$bak = Join-Path $root "_cleanup_archive_20261112\maze_nav_backup"
New-Item -ItemType Directory -Force -Path $bak | Out-Null

# 临时移走 VPK，确保跑的是可写散装 BSP
$vpk = Join-Path $addons "maze_alone.vpk"
if (Test-Path $vpk) { Move-Item $vpk (Join-Path $bak "maze_alone.vpk") -Force }
Copy-Item (Join-Path $root "maps\maze_alone.bsp") (Join-Path $maps "maze_alone.bsp") -Force
Remove-Item (Join-Path $maps "maze_alone.nav") -Force -ErrorAction SilentlyContinue
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;using System.Runtime.InteropServices;
public class NV {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
}
"@

$p = Start-Process -FilePath "$dir\left4dead2.exe" -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','+map','maze_alone'
) -PassThru
Start-Sleep -Seconds 70
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Seconds 1
$p.Refresh()
$h = $p.MainWindowHandle
[NV]::ShowWindow($h,9) | Out-Null
[NV]::SetWindowPos($h,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[NV]::SetForegroundWindow($h) | Out-Null
[NV]::SetCursorPos(640,360) | Out-Null
[NV]::mouse_event(2,0,0,0,[UIntPtr]::Zero); [NV]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
Start-Sleep -Seconds 1

function Cmd([string]$s) {
  [System.Windows.Forms.SendKeys]::SendWait($s + "{ENTER}")
  Start-Sleep -Milliseconds 700
}
[System.Windows.Forms.SendKeys]::SendWait("~")
Start-Sleep -Seconds 1
Cmd "sv_cheats 1"
Cmd "nav_generate"
Start-Sleep -Seconds 25
Cmd "nav_analyze"
Start-Sleep -Seconds 10
Cmd "nav_save"
Start-Sleep -Seconds 5
[System.Windows.Forms.SendKeys]::SendWait("~")
Start-Sleep -Seconds 2
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force

Get-ChildItem $maps -Filter 'maze_alone.nav' | Select-Object FullName,Length,LastWriteTime
if (Test-Path (Join-Path $bak "maze_alone.vpk")) { Move-Item (Join-Path $bak "maze_alone.vpk") $vpk -Force }
