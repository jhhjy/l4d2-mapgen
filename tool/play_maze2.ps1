param([string]$Map = "maze_alone")
$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$out = Join-Path $root "reports\play_frames"
New-Item -ItemType Directory -Force -Path $out | Out-Null

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;using System.Runtime.InteropServices;
public class P2 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h,out RECT r);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Move(int dx,int dy){ mouse_event(1,unchecked((uint)dx),unchecked((uint)dy),0,UIntPtr.Zero); }
  public struct RECT { public int Left,Top,Right,Bottom; }
}
"@

function Focus($p) {
  $ws = New-Object -ComObject WScript.Shell
  $ws.AppActivate($p.Id) | Out-Null
  Start-Sleep -Milliseconds 800
  $h = $p.MainWindowHandle
  [P2]::ShowWindow($h,9) | Out-Null
  [P2]::SetForegroundWindow($h) | Out-Null
  $r = New-Object P2+RECT
  [P2]::GetWindowRect($h,[ref]$r) | Out-Null
  Start-Sleep -Milliseconds 600
  return $r
}
function Cap($r,[string]$n) {
  $path = Join-Path $out $n
  & python (Join-Path $root "tool\capture_frame.py") $r.Left $r.Top $r.Right $r.Bottom $path | Out-Null
  Write-Host "capture $n"
}
function Key([byte]$vk,[int]$ms) {
  [P2]::keybd_event($vk,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds $ms
  [P2]::keybd_event($vk,0,2,[UIntPtr]::Zero); Start-Sleep -Milliseconds 120
}
function Look([int]$dx){ [P2]::Move($dx,0); Start-Sleep -Milliseconds 250 }
function Click([int]$btn){
  if($btn -eq 2){ [P2]::mouse_event(8,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 80; [P2]::mouse_event(16,0,0,0,[UIntPtr]::Zero) }
  else { [P2]::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 120; [P2]::mouse_event(4,0,0,0,[UIntPtr]::Zero) }
  Start-Sleep -Milliseconds 150
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Start-Process -FilePath "C:\Program Files (x86)\Steam\Steam.exe" -ArgumentList @(
  "-applaunch","550","-game","left4dead2","-windowed","-w","1280","-h","720","-noborder","-novid","-condebug","-console","-nopause","+map",$Map
) | Out-Null
$p = $null
for ($i=0; $i -lt 60; $i++) { Start-Sleep -Seconds 1; $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1; if ($p) { break } }
if (-not $p) { throw "game process not found" }

# 处理启动时可能出现的 VAC 警告/协议框
Start-Sleep -Seconds 8
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
Start-Sleep -Seconds 1

# 等待地图真正进入（官方图/自制图都需要较长时间加载 lightmaps）
Start-Sleep -Seconds 75
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Milliseconds 800
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
Start-Sleep -Seconds 2
$r = Focus $p
[P2]::Move(0,-700)
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait(" ")
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
Start-Sleep -Seconds 2
Cap $r "01_spawn.png"
Key 0x57 1600; Cap $r "02_forward.png"
Look 380; Cap $r "03_look_right.png"
Key 0x57 1000; Key 0x20 120; Cap $r "04_jump.png"
Look -500; Click 1; Cap $r "05_shoot.png"
Click 2; Cap $r "06_shove.png"
Key 0x46 100; Cap $r "07_flashlight.png"
Key 0x45 100; Cap $r "08_use.png"
Key 0x57 1200; Look 600; Key 0x57 1200; Cap $r "09_corridor.png"
Look -300; Key 0x57 1400; Cap $r "10_deep.png"

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Host "frames in $out"








