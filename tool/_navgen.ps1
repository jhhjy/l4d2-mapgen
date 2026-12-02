# 自动生成 nav：位移面海岛/新农场编译后没有 .nav，进游戏会缺寻路数据。
# 用法：pwsh -File tool/_navgen.ps1 -Map island_beauty9_20261124
param(
  [string]$Map = 'island_beauty9_20261124',
  [string]$Prefix = ''
)
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = "$gdir\left4dead2\cfg\chain.cfg"

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CNavGen {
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

Copy-Item -LiteralPath $cfg -Destination "$cfg.navgen.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-2]\s' -and $_ -notmatch 'TEMP-NAVGEN' }
$txt += '// TEMP-NAVGEN'
$txt += 'bind 1 "sv_cheats 1; nav_generate"'
$txt += 'bind 2 "quit"'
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
Start-Sleep -Seconds 8
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CNavGen]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1000 }
[CNavGen]::Tap(0x31, 0x02)
Write-Output 'nav_generate triggered, waiting...'
Start-Sleep -Seconds 55
# 等 nav 写完；日志出现 Navigation Generation Finished 更好
for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Seconds 5
  try {
    $t = [IO.File]::ReadAllText($log)
    if ($t -match 'Navigation Generation Finished|nav_generate: done|Nav: Generation complete') { break }
  } catch { }
}
[CNavGen]::Tap(0x32, 0x03)
Start-Sleep -Seconds 8
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.navgen.bak" -Destination $cfg -Force

$nav = Join-Path $gdir "left4dead2\maps\$Map.nav"
$outDir = Join-Path $ws "maps\_navgen_$Map"
New-Item -ItemType Directory -Path $outDir -Force | Out-Null
if (Test-Path $nav) {
  Copy-Item -LiteralPath $nav -Destination $outDir -Force
  Write-Output ('NAV_OK=' + $nav + ' -> ' + $outDir)
} else {
  Write-Output ('NAV_MISSING=' + $nav)
}
Write-Output ('LOGTAIL=' + ((Get-Content $log -Tail 12 -ErrorAction SilentlyContinue) -join ' | '))
