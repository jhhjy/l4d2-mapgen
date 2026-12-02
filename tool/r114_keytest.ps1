# R114：测试 chain.cfg 绑定 + 地图载入后按键传送。
# 只绑定键 1 到 metro_c3 站台机位，不做截图；成功标准是 console 出现目标 setpos。
$ErrorActionPreference = 'Stop'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$cfg = Join-Path $game 'left4dead2\cfg\chain.cfg'
$bak = Join-Path $game 'left4dead2\cfg\chain.cfg.r114bak'
$log = Join-Path $game 'left4dead2\console.log'
$reports = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R114Key {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool c);
  public static void Tap(byte vk, byte sc) { keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk, sc, 2, UIntPtr.Zero); System.Threading.Thread.Sleep(120); }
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

if (Get-Process -Name left4dead2 -ErrorAction SilentlyContinue) { throw '已有 left4dead2 进程' }
Copy-Item -LiteralPath $cfg -Destination $bak -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^bind 1 "' -and $_ -notmatch 'R114-TEST' }
$txt += '// R114-TEST'
$txt += 'bind 1 "sv_cheats 1;god;noclip;director_stop;setpos -3100 330 -610;setang -3 5 0;getpos"'
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
$exe = Join-Path $game 'left4dead2.exe'
$p = Start-Process -FilePath $exe -WorkingDirectory $game -ArgumentList @(
  '-novid','-condebug','-windowed','-w','1280','-h','720','-noborder','-nopause','+map','metro_c3'
) -PassThru
"PID=$($p.Id)"

$loaded = $false
for ($i = 0; $i -lt 180; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path -LiteralPath $log) {
    $t = Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue
    if ($t -and $t.Contains('Map: metro_c3')) { $loaded = $true; "MAP_AT=$([math]::Round(($i+1)*0.5,1))s"; break }
  }
  if ($p.HasExited) { "EARLY_EXIT=$($p.ExitCode)"; break }
}
if (-not $loaded) { exit 4 }

# 地图行早于玩家生成，多等 12 秒再按键。
Start-Sleep -Seconds 12
$proc = Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程消失' }
[R114Key]::Force($proc.MainWindowHandle)
Start-Sleep -Milliseconds 900
[R114Key]::Tap(0x56, 0x2F)   # v: sv_cheats 1
Start-Sleep -Milliseconds 900
[R114Key]::Tap(0x31, 0x02)   # 1: 传送到站台
Start-Sleep -Seconds 3

$t = Get-Content -LiteralPath $log -Raw
$m = [regex]::Matches($t, '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang')
"SETPOS_LINES=$($m.Count)"
if ($m.Count -gt 0) { "LAST_SETPOS=$($m[$m.Count-1].Value)" }

& $py 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\r114_printwindow.py' (Join-Path $reports 'r114_keytest_platform1.png')
"SHOT_EXIT=$LASTEXITCODE"
Copy-Item -LiteralPath $log -Destination (Join-Path $reports 'r114_keytest_console.log') -Force

Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath $bak -Destination $cfg -Force
