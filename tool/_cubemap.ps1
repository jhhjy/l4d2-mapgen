# 在海岛样张里执行 buildcubemaps，验证海面反射是否变蓝；同时可把带 cubemap 的 BSP 取回。
# 用法：pwsh -File tool/_cubemap.ps1 -Map island_beauty9_20261124 -Pos "0 -4400 1500" -Ang "55 90 0"
param(
  [string]$Map = 'island_beauty9_20261124',
  [string]$Pos = '0 -4400 1500',
  [string]$Ang = '55 90 0',
  [string]$Name = 'cubemap_sea'
)
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = "$gdir\left4dead2\cfg\chain.cfg"
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CCubemap {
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

Copy-Item -LiteralPath $cfg -Destination "$cfg.cubemap.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-3]\s' -and $_ -notmatch 'TEMP-CUBEMAP' }
$txt += '// TEMP-CUBEMAP'
$txt += 'bind 1 "sv_cheats 1; buildcubemaps"'
$txt += ('bind 2 "sv_cheats 1;god;noclip;setpos ' + $Pos + ';setang ' + $Ang + ';screenshot"')
$txt += 'bind 3 "quit"'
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
if ($p) { [CCubemap]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1000 }
[CCubemap]::Tap(0x31, 0x02)
Write-Output 'buildcubemaps triggered'
Start-Sleep -Seconds 90
[CCubemap]::Tap(0x32, 0x03)
Start-Sleep -Seconds 8
[CCubemap]::Tap(0x33, 0x04)
Start-Sleep -Seconds 8
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.cubemap.bak" -Destination $cfg -Force

$tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter ($Map + '*.tga') | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($tga) {
  $dst = Join-Path $ws ("reports\walk_run\" + $Name + ".png")
  & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$dst')" 2>&1 | Out-Null
  Write-Output ('SHOT=' + $dst + ' <- ' + $tga.Name)
}
$bsp = Join-Path $gdir "left4dead2\maps\$Map.bsp"
if (Test-Path $bsp) { Write-Output ('BSP_SIZE=' + (Get-Item $bsp).Length + ' path=' + $bsp) }
Write-Output ('LOGTAIL=' + ((Get-Content $log -Tail 10 -ErrorAction SilentlyContinue) -join ' | '))
