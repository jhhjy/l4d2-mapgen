param([string]$Map='skyscraper_c1',[string]$Cfg='shotpos.cfg')
$ErrorActionPreference='Continue'
Add-Type @"
using System;using System.Runtime.InteropServices;
public class KeyShot {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  public static void Tap(byte vk,byte sc){keybd_event(vk,sc,0,UIntPtr.Zero);System.Threading.Thread.Sleep(60);keybd_event(vk,sc,2,UIntPtr.Zero);}
  public static void Focus(IntPtr h){ShowWindow(h,9);SetForegroundWindow(h);}
}
"@
$g='D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$cfg=Join-Path $g ('left4dead2\cfg\'+$Cfg)
$lines=@(
 'sv_cheats 1'
 'bind 1 "god;noclip;director_stop;setpos -2500 -2200 700;setang -8 58 0"'
 'bind 2 "god;setpos -2800 -2600 700;setang -8 58 0"'
 'bind 3 "god;setpos 2400 2200 700;setang -8 225 0"'
 'bind 4 "god;setpos 1200 2600 900;setang -10 210 0"'
)
$lines | Set-Content -LiteralPath $cfg -Encoding ASCII
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Start-Process -FilePath (Join-Path $g 'left4dead2.exe') -WorkingDirectory $g -ArgumentList @('-game','left4dead2','-novid','-windowed','-noborder','-w','1280','-h','720','+map',$Map,'+exec',$Cfg)
Start-Sleep -Seconds 55
$proc=Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if($proc){[KeyShot]::Focus($proc.MainWindowHandle);Start-Sleep -Seconds 1}
[KeyShot]::Tap(0x31,0x02);Start-Sleep -Seconds 6
pwsh -NoProfile -File 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\look_up_more_and_shot.ps1'
