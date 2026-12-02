$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

Add-Type @"
using System;using System.Runtime.InteropServices;
public class PF {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h,out RECT r);
  public struct RECT { public int Left,Top,Right,Bottom; }
}
"@

$p = Start-Process -FilePath "$dir\left4dead2.exe" -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','+map','maze_alone'
) -PassThru

Start-Sleep -Seconds 95
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Seconds 1
$p.Refresh()
$h = $p.MainWindowHandle
[PF]::ShowWindow($h,9) | Out-Null
[PF]::SetWindowPos($h,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[PF]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Seconds 2
$r = New-Object PF+RECT
[PF]::GetWindowRect($h,[ref]$r) | Out-Null
"window rect: $($r.Left),$($r.Top),$($r.Right),$($r.Bottom)"

cd $root
python -c "import dxcam,time;from PIL import Image;cam=dxcam.create();time.sleep(1);img=cam.grab();print('shape',img.shape);Image.fromarray(img).save('reports/probe_full.png')"
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
