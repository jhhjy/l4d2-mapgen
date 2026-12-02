# 农场 p1 桌面截图（按键绑定版）：用 chain.cfg 绑定 setpos，绕开控制台输入不稳定
param([string]$Map = 'wheat_c1')

$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$dir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$dir\left4dead2\console.log"
$cfg = "$dir\left4dead2\cfg\chain.cfg"
$bak = "$cfg.capp1.bak"
$shots = "$root\reports\walk_run"
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class FarmCap2 {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool c);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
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

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

# 临时绑定 q：开作弊、放到 p1、朝向 p1 方向、回显坐标
Copy-Item -LiteralPath $cfg -Destination $bak -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch 'CAP-P1' -and $_ -notmatch '^bind q "' }
$txt += '// CAP-P1'
$txt += 'bind q "sv_cheats 1"'
$txt += 'bind r "setpos -1420 -3167 600;setang 0 36.2 0;getpos"'
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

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
[FarmCap2]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[FarmCap2]::Force($proc.MainWindowHandle)
Start-Sleep -Milliseconds 800

[FarmCap2]::Tap(0x51, 0x10)   # q：先只开作弊
Start-Sleep -Seconds 1
[FarmCap2]::Tap(0x52, 0x13)   # r：再执行 setpos
Start-Sleep -Seconds 3
$pos = (Get-Content -LiteralPath $log -Raw | Select-String -Pattern 'setpos|Position|origin' -AllMatches).Matches.Value
Write-Host ('poslog=' + $pos)

$full = Join-Path $shots 'farm_p1_desktop_full.png'
& $py -c "from PIL import ImageGrab; im=ImageGrab.grab(); im.save(r'$full'); print(im.size)" 2>&1 | Out-Null
& $py -c "from PIL import Image; im=Image.open(r'$full'); im.crop((0,0,1280,720)).save(r'$(Join-Path $shots 'wheat_c1_vvisonly_p1_20261122.png')')" 2>&1 | Out-Null

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Copy-Item -LiteralPath $bak -Destination $cfg -Force
Get-Item -LiteralPath (Join-Path $shots 'wheat_c1_vvisonly_p1_20261122.png') | Select-Object FullName, Length | Format-List
