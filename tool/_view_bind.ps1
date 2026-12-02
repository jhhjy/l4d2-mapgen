# 通用单机位截图：用 cfg 按键绑定执行 setpos/setang，避开控制台输入问题。
# 用法：pwsh -File tool/_view_bind.ps1 -Map wheat_beauty_20261124 -Pos "219 -1000 500" -Ang "-3 90 0" -Name farm_field
param(
  [string]$Map = 'wheat_beauty_20261124',
  [string]$Pos = '219 -1000 500',
  [string]$Ang = '-3 90 0',
  [string]$Name = 'view'
)
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CViewBind {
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
  public static void Tap(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

Copy-Item -LiteralPath $cfg -Destination "$cfg.viewbind.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-9]\s' -and $_ -notmatch 'TEMP-VIEW' }
$txt += '// TEMP-VIEW'
$txt += ('bind 1 "sv_cheats 1;god;noclip;setpos ' + $Pos + ';setang ' + $Ang + ';getpos"')
$txt += 'bind 8 "getpos"'
$txt += 'bind 9 "screenshot"'
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','+map',$Map,'coop'
) -WorkingDirectory $gdir | Out-Null

$deadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 900
  if (Test-Path $log) {
    try { $t = [IO.File]::ReadAllText($log); if ($t -match ("Map: " + $Map)) { break } } catch { }
  }
}
Start-Sleep -Seconds 7
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CViewBind]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1200 }
[CViewBind]::Tap(0x31, 0x02)
Start-Sleep -Seconds 3
[CViewBind]::Tap(0x39, 0x0A)
Start-Sleep -Milliseconds 1500
$tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($tga) {
  & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots $Name)')" 2>&1 | Out-Null
  Write-Output "shot $Name <- $($tga.Name)"
} else {
  Write-Output "shot $Name FAILED: no tga"
}
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.viewbind.bak" -Destination $cfg -Force
Write-Output ('NAVTAIL=' + ((Select-String -Path $log -Pattern 'Corrupt navigation|ERROR|Error' -SimpleMatch | Select-Object -Last 3 | ForEach-Object { $_.Line }) -join ' | '))
Write-Output 'END'
