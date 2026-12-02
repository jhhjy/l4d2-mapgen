# 海岛 c3 远景验收：用按键绑定绕过控制台输入，抓 3 个室外机位。
# 用法：pwsh -File tool/_island_view.ps1 -Map island_c3 -Prefix islandfarz
param(
  [string]$Map = 'island_c3',
  [string]$Prefix = 'islandfarz'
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
public class CIslandView {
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
  # 机位 1：岛东侧朝灯塔方向，测试 6800 farz 下远景海面/灯塔是否自然。
  'bind 1 "sv_cheats 1;god;noclip;setpos 2000 2000 600;setang -4 45 0;getpos"',
  # 机位 2：更靠海岸，朝西南回望岛内，检查远处地形有没有被硬裁。
  'bind 2 "god;setpos 2600 2600 600;setang -3 225 0;getpos"',
  # 机位 3：灯塔上方俯瞰，检查海面与天空交界。
  'bind 3 "god;setpos 2866 2770 900;setang -20 45 0;getpos"'
)
$ourBinds += 'bind 8 "getpos"'
$ourBinds += 'bind 9 "screenshot"'

Copy-Item -LiteralPath $cfg -Destination "$cfg.islandview.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
# 清掉旧机位绑定，避免上一轮城市/农场的 1~9 键残留。
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-9]\s' -and $_ -notmatch 'TEMP-ISLAND-VIEW' }
$txt += '// TEMP-ISLAND-VIEW'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'coop'
) | Out-Null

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
if ($p) { [CIslandView]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1200 }

# 先按 8 发 getpos，确认按键能到游戏；看到 setpos 行才继续。
for ($i = 0; $i -lt 6 -and -not $ready; $i++) {
  [CIslandView]::Tap(0x38, 0x09)
  Start-Sleep -Milliseconds 1300
  try {
    $t = [IO.File]::ReadAllText($log)
    if ($t -match '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang') { $ready = $true }
  } catch { }
  if (-not $ready) { Start-Sleep -Milliseconds 2200 }
}
Write-Output "ready=$ready"

function Shot([string]$name) {
  [CIslandView]::Tap(0x39, 0x0A)
  Start-Sleep -Milliseconds 1500
  [CIslandView]::Tap(0x38, 0x09)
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

[CIslandView]::Tap(0x31, 0x02); Start-Sleep -Milliseconds 2200; Shot ($Prefix + "_a_coast.png")
[CIslandView]::Tap(0x32, 0x03); Start-Sleep -Milliseconds 2000; Shot ($Prefix + "_b_inland.png")
[CIslandView]::Tap(0x33, 0x04); Start-Sleep -Milliseconds 2000; Shot ($Prefix + "_c_lighthouse.png")

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.islandview.bak" -Destination $cfg -Force
Write-Output 'END'
