$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$steam = "C:\Program Files (x86)\Steam\Steam.exe"
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

Start-Process -FilePath $steam -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','+map','maze_alone'
) | Out-Null
$p = $null
for ($i=0; $i -lt 90; $i++) {
  Start-Sleep -Seconds 1
  $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($p) { break }
}
if (-not $p) { throw "no game process" }
Start-Sleep -Seconds 90

Add-Type @"
using System;using System.Runtime.InteropServices;
public class M3 {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Move(int dx,int dy){ mouse_event(1,unchecked((uint)dx),unchecked((uint)dy),0,UIntPtr.Zero); }
  public static void Tap(byte vk){ keybd_event(vk,0,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk,0,2,UIntPtr.Zero); System.Threading.Thread.Sleep(100); }
}
"@
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Seconds 1
$p.Refresh()
$h = $p.MainWindowHandle
[M3]::ShowWindow($h,9) | Out-Null
[M3]::SetWindowPos($h,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[M3]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Seconds 1
for ($i=0; $i -lt 5; $i++) { [M3]::Tap(0x0D); Start-Sleep -Milliseconds 500 }
[M3]::Move(0,-700)
Start-Sleep -Seconds 2

function Cap([string]$n) {
  & python (Join-Path $root "tool\capture_frame.py") 0 0 1280 720 (Join-Path $root "reports\$n") | Out-Null
  "capture $n"
}
Cap "mover3_a.png"
Start-Sleep -Seconds 8
Cap "mover3_b.png"
Get-Content (Join-Path $dir "left4dead2\console.log") -Tail 50 | Select-String -Pattern 'Map:|No Steam|Corrupt|VAC' | Select-Object -Last 8 | ForEach-Object {$_.Line}
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
