# 海岛质量验收：高空俯瞰 / 南岸看海 / 西岸看灯塔，三机位一次抓完。
# 用法：pwsh -File tool/_island_quality.ps1 -Map island_beauty_20261124 -Prefix island_q
param(
  [string]$Map = 'island_beauty_20261124',
  [string]$Prefix = 'island_q'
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
public class CIslandQ {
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

$ourBinds = @(
  # 机位 1：海上高空回望，看整岛海岸轮廓、山脊与海面。
  'bind 1 "sv_cheats 1;god;noclip;setpos 0 -4000 800;setang 8 90 0;getpos"',
  # 机位 2：南岸海面，低机位看沙滩、海蚀柱与海水前景。
  'bind 2 "god;setpos 0 -4450 500;setang 4 90 0;getpos"',
  # 机位 3：东南侧高空看中心山脊，检查岩壁结构与坡度。
  'bind 3 "god;setpos 2200 -2400 1500;setang 18 129 0;getpos"'
)
$ourBinds += 'bind 8 "getpos"'
$ourBinds += 'bind 9 "screenshot"'

Copy-Item -LiteralPath $cfg -Destination "$cfg.islandq.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-9]\s' -and $_ -notmatch 'TEMP-ISLAND-VIEW' -and $_ -notmatch 'TEMP-ISLAND-Q' }
$txt += '// TEMP-ISLAND-Q'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','+map',$Map,'coop'
) -WorkingDirectory $gdir | Out-Null

$deadline = (Get-Date).AddSeconds(180)
$ready = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 900
  if (Test-Path $log) {
    try { $t = [IO.File]::ReadAllText($log); if ($t -match ("Map: " + $Map)) { break } } catch { }
  }
}
Start-Sleep -Seconds 7
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CIslandQ]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1200 }

for ($i = 0; $i -lt 6 -and -not $ready; $i++) {
  [CIslandQ]::Tap(0x38, 0x09)
  Start-Sleep -Milliseconds 1300
  try {
    $t = [IO.File]::ReadAllText($log)
    if ($t -match '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang') { $ready = $true }
  } catch { }
  if (-not $ready) { Start-Sleep -Milliseconds 2200 }
}
Write-Output "ready=$ready"

function Shot([string]$name) {
  [CIslandQ]::Tap(0x39, 0x0A)
  Start-Sleep -Milliseconds 1500
  [CIslandQ]::Tap(0x38, 0x09)
  Start-Sleep -Milliseconds 900
  $tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($tga) {
    & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots $name)')" 2>&1 | Out-Null
    Write-Output "shot $name <- $($tga.Name)"
  } else {
    Write-Output "shot $name FAILED: no tga"
  }
}

[CIslandQ]::Tap(0x31, 0x02); Start-Sleep -Milliseconds 2200; Shot ($Prefix + "_a_overview.png")
[CIslandQ]::Tap(0x32, 0x03); Start-Sleep -Milliseconds 2000; Shot ($Prefix + "_b_southsea.png")
[CIslandQ]::Tap(0x33, 0x04); Start-Sleep -Milliseconds 2000; Shot ($Prefix + "_c_lighthouse.png")

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.islandq.bak" -Destination $cfg -Force
Write-Output 'END'
