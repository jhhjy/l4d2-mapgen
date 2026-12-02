# R83 单机位实拍：起游戏 -> 等地图 -> 读 console.log 确认无报错 -> 按 1 号机位 -> 截图。
param(
  [string]$Map = 'skyscraper_c1',
  [string]$Bind = 'sv_cheats 1;god;noclip;director_stop',
  [string]$Bind2 = '',
  [int]$MouseY = 0,
  [string]$Out = 'reports\r83_city_brick.png'
)
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$cfg  = "$gdir\left4dead2\cfg\chain.cfg"

Add-Type @"
using System;using System.Runtime.InteropServices;
public class R83View {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,int dx,int dy,uint d,UIntPtr e);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  public static bool Force(IntPtr h){
    uint pid; uint tid = GetWindowThreadProcessId(h, out pid); uint me = GetCurrentThreadId();
    AttachThreadInput(me, tid, true); ShowWindow(h, 9); BringWindowToTop(h);
    bool ok = SetForegroundWindow(h); AttachThreadInput(me, tid, false); return ok;
  }
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void Move(int dx,int dy){ mouse_event(0x0001, dx, dy, 0, UIntPtr.Zero); }
}
"@

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath $cfg -Destination "$cfg.r83.bak" -Force -ErrorAction SilentlyContinue
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+"?[0-9]+"?' -and $_ -notmatch 'TEMP-R83' }
$txt += '// TEMP-R83 单机位实拍'
$txt += ('bind 1 "' + $Bind + '"')
if ($Bind2) { $txt += ('bind 2 "' + $Bind2 + '"') }
$txt += 'bind 9 "screenshot"'
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

"START $Map $(Get-Date -Format o)" | Tee-Object -FilePath "$root\reports\r83_view.log"
Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'+exec','chain.cfg','coop'
) | Out-Null

$deadline = (Get-Date).AddSeconds(180)
$ready = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 800
  if (Test-Path $log) {
    try {
      $t = [IO.File]::ReadAllText($log)
      if ($t -match ('Map: ' + $Map)) { $ready = $true; break }
    } catch { }
  }
}
"LOADED=$ready" | Tee-Object -FilePath "$root\reports\r83_view.log" -Append
if (-not $ready) { Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force; exit 2 }

Start-Sleep -Seconds 12
$tail = Get-Content -LiteralPath $log -Tail 30 -ErrorAction SilentlyContinue | Out-String
$tail | Out-File "$root\reports\r83_console_pre.txt" -Encoding utf8
if ($tail -match 'No Steam logon|STEAMAUTH.*failure|Error reading material|Material .* not found') {
  "CONSOLE_BAD" | Tee-Object -FilePath "$root\reports\r83_view.log" -Append
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  exit 3
}
"CONSOLE_OK" | Tee-Object -FilePath "$root\reports\r83_view.log" -Append

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [R83View]::Force($p.MainWindowHandle); Start-Sleep -Milliseconds 800 }
# Steam 启动项带 -console，控制台默认打开；先用 ~ 关闭，否则后面的 1 号键会被控制台吃掉。
[R83View]::Tap(0xC0, 0x29)
Start-Sleep -Milliseconds 700
[R83View]::Tap(0x31, 0x02)  # 1 号机位：先开 cheats/noclip
if ($MouseY) { Start-Sleep -Milliseconds 600; [R83View]::Move(0, $MouseY); Start-Sleep -Seconds 2 }
if ($Bind2) { Start-Sleep -Seconds 2; [R83View]::Tap(0x32, 0x03) }  # 2 号机位：下一帧再传送
Start-Sleep -Seconds 3
& "$root\tool\capture-screen.ps1" -OutFile $Out | Tee-Object -FilePath "$root\reports\r83_view.log" -Append
$last = Get-Content -LiteralPath $log -Tail 20 | Out-String
$last | Out-File "$root\reports\r83_console_post.txt" -Encoding utf8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path "$cfg.r83.bak") { Copy-Item -LiteralPath "$cfg.r83.bak" -Destination $cfg -Force }
"END" | Tee-Object -FilePath "$root\reports\r83_view.log" -Append

