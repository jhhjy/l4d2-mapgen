$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

Add-Type @"
using System;using System.Runtime.InteropServices;
public class W2 {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Move(int dx,int dy){ mouse_event(1,unchecked((uint)dx),unchecked((uint)dy),0,UIntPtr.Zero); }
  public static void Tap(byte vk){ keybd_event(vk,0,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk,0,2,UIntPtr.Zero); System.Threading.Thread.Sleep(100); }
}
"@

$p = Start-Process -FilePath "$dir\left4dead2.exe" -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','+map','maze_alone','+sv_cheats','1','+setpos','1552','2100','40','+setang','0','270','0'
) -PassThru
Start-Sleep -Seconds 95
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Seconds 1
$p.Refresh()
$h = $p.MainWindowHandle
[W2]::ShowWindow($h,9) | Out-Null
[W2]::SetWindowPos($h,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[W2]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Seconds 1
[W2]::Tap(0x0D)
Start-Sleep -Seconds 1

function Cap([string]$n) {
  & python (Join-Path $root "tool\capture_frame.py") 0 0 1280 720 (Join-Path $root "reports\$n") | Out-Null
  "capture $n"
}
Cap "wallpos_before.png"
Start-Sleep -Seconds 7
Cap "wallpos_after.png"
Get-Content (Join-Path $dir "left4dead2\console.log") -Tail 60 | Select-String -Pattern 'setpos|MAZE_DOOR|changelevel|Map:' | Select-Object -Last 10 | ForEach-Object {$_.Line}
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
