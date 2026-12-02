# 自动游玩并截图：WASD/空格/F/E/鼠标左键/右键/鼠标转向
param(
  [string]$Map = "maze_alone",
  [string]$OutDir = "reports\play_frames"
)
$ErrorActionPreference = "Stop"
$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$out = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $out | Out-Null

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class AutoPlay {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int hh, uint f);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extra);
  public static void Move(int dx, int dy) { mouse_event(MOUSEEVENTF_MOVE, unchecked((uint)dx), unchecked((uint)dy), 0, UIntPtr.Zero); }
  public struct RECT { public int Left, Top, Right, Bottom; }
  public const uint KEYUP = 0x0002;
  public const uint MOUSEEVENTF_MOVE = 0x0001;
  public const uint MOUSEEVENTF_LEFTDOWN = 0x0002;
  public const uint MOUSEEVENTF_LEFTUP = 0x0004;
  public const uint MOUSEEVENTF_RIGHTDOWN = 0x0008;
  public const uint MOUSEEVENTF_RIGHTUP = 0x0010;
}
"@

function Get-GameProc {
  for ($i = 0; $i -lt 50; $i++) {
    $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p) { $p.Refresh(); if ($p.MainWindowHandle -ne 0) { return $p } }
    Start-Sleep -Milliseconds 500
  }
  throw "game process/window not found"
}

function Focus-Game($p) {
  $h = $p.MainWindowHandle
  [AutoPlay]::ShowWindow($h, 9) | Out-Null
  [AutoPlay]::SetWindowPos($h, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
  $ws = New-Object -ComObject WScript.Shell
  $ws.AppActivate($p.Id) | Out-Null
  Start-Sleep -Milliseconds 700
  $r = New-Object AutoPlay+RECT
  [AutoPlay]::GetWindowRect($h, [ref]$r) | Out-Null
  [AutoPlay]::SetCursorPos([int](($r.Left + $r.Right) / 2), [int](($r.Top + $r.Bottom) / 2)) | Out-Null
  [AutoPlay]::mouse_event([AutoPlay]::MOUSEEVENTF_LEFTDOWN, 0, 0, 0, [UIntPtr]::Zero)
  [AutoPlay]::mouse_event([AutoPlay]::MOUSEEVENTF_LEFTUP, 0, 0, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 800
  $fg = [AutoPlay]::GetForegroundWindow()
  Write-Host ("foreground match: " + ($fg -eq $h))
  $r = New-Object AutoPlay+RECT
  [AutoPlay]::GetWindowRect($h, [ref]$r) | Out-Null
  return $r
}

function Capture($r, [string]$name) {
  $path = Join-Path $out $name
  & python (Join-Path $root "tool\capture_frame.py") $r.Left $r.Top $r.Right $r.Bottom $path | Out-Null
  Write-Host "capture $name"
}

function Key([byte]$vk, [int]$ms) {
  [AutoPlay]::keybd_event($vk, 0, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds $ms
  [AutoPlay]::keybd_event($vk, 0, [AutoPlay]::KEYUP, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 120
}

function Look([int]$dx, [int]$dy) {
  [AutoPlay]::Move($dx, $dy)
  Start-Sleep -Milliseconds 250
}

function Click([string]$which) {
  if ($which -eq "right") {
    [AutoPlay]::mouse_event([AutoPlay]::MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 80
    [AutoPlay]::mouse_event([AutoPlay]::MOUSEEVENTF_RIGHTUP, 0, 0, 0, [UIntPtr]::Zero)
  } else {
    [AutoPlay]::mouse_event([AutoPlay]::MOUSEEVENTF_LEFTDOWN, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 120
    [AutoPlay]::mouse_event([AutoPlay]::MOUSEEVENTF_LEFTUP, 0, 0, 0, [UIntPtr]::Zero)
  }
  Start-Sleep -Milliseconds 150
}

# 启动地图
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item (Join-Path $dir "left4dead2\console.log") -Force -ErrorAction SilentlyContinue
$p = Start-Process -FilePath "$dir\left4dead2.exe" -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-console','-nopause','+sv_cheats','1','+mat_fullbright','1','+cl_drawhud','1','+map',$Map
) -PassThru
$logPath = Join-Path $dir "left4dead2\console.log"
$mapLoaded = $false
for ($i = 0; $i -lt 140; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $logPath) {
    $tail = Get-Content $logPath -Tail 40 -ErrorAction SilentlyContinue | Out-String
    if ($tail -match ("Map: " + [regex]::Escape($Map))) { $mapLoaded = $true; break }
  }
}
if (-not $mapLoaded) { Write-Host "map load marker not seen, continue anyway" }
Start-Sleep -Seconds 90
$p = Get-GameProc
$rect = Focus-Game $p
# 诊断：全亮 + 记录坐标 + 强制显示 HUD
[System.Windows.Forms.SendKeys]::SendWait("~")
Start-Sleep -Milliseconds 600
foreach($cmd in @("sv_cheats 1","getpos","mat_fullbright 1","cl_drawhud 1")) {
  [System.Windows.Forms.SendKeys]::SendWait($cmd + "{ENTER}")
  Start-Sleep -Milliseconds 400
}
[System.Windows.Forms.SendKeys]::SendWait("~")
Start-Sleep -Seconds 2
Capture $rect "00_fullbright.png"
Capture $rect "01_spawn.png"

# 向前走
Key 0x57 1600
Capture $rect "02_forward.png"
# 右转看
Look 380 0
Capture $rect "03_look_right.png"
# 继续走 + 跳
Key 0x57 1000
Key 0x20 120
Capture $rect "04_jump.png"
# 左看 + 开枪
Look -500 0
Click "left"
Capture $rect "05_shoot.png"
# 推人
Click "right"
Capture $rect "06_shove.png"
# 手电
Key 0x46 100
Capture $rect "07_flashlight.png"
# 交互
Key 0x45 100
Capture $rect "08_use.png"
# 走一段、再转向
Key 0x57 1200
Look 600 0
Key 0x57 1200
Capture $rect "09_corridor.png"
Look -300 0
Key 0x57 1400
Capture $rect "10_deep.png"

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Host "frames in $out"








