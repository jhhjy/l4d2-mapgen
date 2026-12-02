$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$cfgDir = Join-Path $dir "left4dead2\cfg"
$cfg = Join-Path $cfgDir "maze_binds.cfg"
$backup = Join-Path $root "_cleanup_archive_20261112\maze_binds_backup.cfg"
if (Test-Path $cfg) { Copy-Item $cfg $backup -Force }
@'
bind "j" "setpos 1552 2100 40; setang 0 270 0"
bind "k" "setpos 1408 2700 40; setang 0 270 0"
'@ | Set-Content $cfg -Encoding ASCII

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

Add-Type @"
using System;using System.Runtime.InteropServices;
public class WP {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Move(int dx,int dy){ mouse_event(1,unchecked((uint)dx),unchecked((uint)dy),0,UIntPtr.Zero); }
  public static void Tap(byte vk){ keybd_event(vk,0,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk,0,2,UIntPtr.Zero); System.Threading.Thread.Sleep(120); }
}
"@

$p = Start-Process -FilePath "$dir\left4dead2.exe" -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','+sv_cheats','1','+exec','maze_binds.cfg','+map','maze_alone'
) -PassThru
Start-Sleep -Seconds 95

$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Seconds 1
$p.Refresh()
$h = $p.MainWindowHandle
[WP]::ShowWindow($h,9) | Out-Null
[WP]::SetWindowPos($h,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[WP]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Seconds 1
# 关掉可能出现的警告
[WP]::Tap(0x0D); Start-Sleep -Seconds 1
# 抬平视角
[WP]::Move(0,-700); Start-Sleep -Milliseconds 400

function Cap([string]$n) {
  & python (Join-Path $root "tool\capture_frame.py") 0 0 1280 720 (Join-Path $root "reports\$n") | Out-Null
  "capture $n"
}
[WP]::Tap(0x4A)   # J: 传送到活动墙附近
Start-Sleep -Seconds 2
Cap "wall_before.png"
Start-Sleep -Seconds 7
Cap "wall_after.png"
[WP]::Tap(0x4B)   # K: 传送到出口
Start-Sleep -Seconds 2
Cap "exit_start.png"
[WP]::Tap(0x57)   # W
Start-Sleep -Seconds 2
[WP]::keybd_event(0x57,0,2,[UIntPtr]::Zero)
Start-Sleep -Seconds 1
Cap "exit_walk.png"

Get-Content (Join-Path $dir "left4dead2\console.log") -Tail 80 | Select-String -Pattern 'changelevel|Host_|credits|MAZE_DOOR|setpos' | Select-Object -Last 10 | ForEach-Object {$_.Line}
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
