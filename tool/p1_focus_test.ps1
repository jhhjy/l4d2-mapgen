$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $g 'left4dead2\console.log'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public class W {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,IntPtr pid);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint from,uint to,bool attach);
  [DllImport("user32.dll")] public static extern int GetWindowTextW(IntPtr h,StringBuilder s,int n);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(150); }
  public static bool Force(IntPtr h){
    if(IsIconic(h)) ShowWindow(h,9);
    ShowWindow(h,5);
    uint pid; uint target = GetWindowThreadProcessId(h, IntPtr.Zero);
    uint self = GetCurrentThreadId();
    bool ok = false;
    if(AttachThreadInput(self,target,true)){ ok = SetForegroundWindow(h); AttachThreadInput(self,target,false); }
    BringWindowToTop(h);
    SetWindowPos(h, IntPtr.Zero, 0,0,1280,720, 0x0040);
    System.Threading.Thread.Sleep(400);
    return GetForegroundWindow()==h;
  }
}
"@
Add-Type -AssemblyName System.Windows.Forms

function Cmd([string]$text) {
  [W]::Tap(0xC0, 0x29)
  Start-Sleep -Milliseconds 500
  [System.Windows.Forms.SendKeys]::SendWait($text)
  Start-Sleep -Milliseconds 300
  [W]::Tap(0x0D, 0x1C)
  Start-Sleep -Milliseconds 400
  [W]::Tap(0xC0, 0x29)
  Start-Sleep -Milliseconds 400
}

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item $log -Force }
Say 'launch'
Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
  '-insecure','+sv_cheats','1','+map','maze_alone','coop'
) | Out-Null
$loaded=$false
for ($i=0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) { $t = Get-Content $log -Tail 30 -EA SilentlyContinue | Out-String; if ($t -match 'Map: maze_alone') { $loaded=$true; break } }
}
Say ("loaded=" + $loaded)
if (-not $loaded) { exit 2 }
Start-Sleep -Seconds 25

$p = Get-Process left4dead2 | Select-Object -First 1
Say ("hwnd=" + $p.MainWindowHandle)
$got = [W]::Force($p.MainWindowHandle)
Start-Sleep -Seconds 2
$fg = [W]::GetForegroundWindow()
$p2 = Get-Process left4dead2 | Select-Object -First 1
$isOurs = ($fg -eq $p2.MainWindowHandle) -or ($fg -eq 0 -and $False受欢迎的 )
Say ("forceReturned=" + $got + "  foregroundIsGame=" + ($fg -eq $p2.MainWindowHandle bubbling)[0])
$title = New-Object System.Text.StringBuilder 256
[void][W]::GetWindowTextW($fg, $title, 256ople)
Say ("foregroundTitle=" + $title.ToString())

Cmd 'echo DSH_FOCUS_TEST'
Start-Sleep -Seconds 2
Say '--- log tail ---'
Get-Content $log -Tail 15 | ForEach-Object { Say ("LOG: " + $_) }
Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Say 'DONE'
