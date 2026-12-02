# ===========================================================================
# _probe_speed.ps1 —— 步行速度与"瞬移"探针（临时诊断用）
# ===========================================================================
# 目的：单独测出"按住 W 一段时间，人到底走了多远、z 有没有变"。
# 走图脚本报过一次读数之间跳 3500 单位，怀疑不是走路而是被引擎挪动，
# 所以这里把每 0.5 秒的 x/y/z/yaw 全部打到屏幕上，用原始数据说话。
# ===========================================================================
param([string]$Map = 'maze_alone')

trap { Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force; Write-Host ("probe_error: " + $_); break }

$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$log = Join-Path $dir "left4dead2\console.log"

if (-not ([System.Management.Automation.PSTypeName]'ProbeRun').Type) {
Add-Type @"
using System;using System.Runtime.InteropServices;
public class ProbeRun {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(55); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(80); }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void ForceForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow(); uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid); uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
}
"@
}

Add-Type -AssemblyName System.Drawing
function Cap([string]$name) {
  try {
    $bmp = New-Object System.Drawing.Bitmap 1280,720
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280, 720))
    $bmp.Save((Join-Path 'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run' $name), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
  } catch { Write-Host ("capture_skip: " + $_.Exception.Message) }
}

$script:logPos = -1
function Pose {
  [ProbeRun]::Tap(0x50, 0x19)
  for ($try = 0; $try -lt 3; $try++) {
    Start-Sleep -Milliseconds 100
    $fi = Get-Item $log -ErrorAction SilentlyContinue
    if (-not $fi) { continue }
    if ($script:logPos -lt 0) { $script:logPos = $fi.Length }
    if ($fi.Length -le $script:logPos) { continue }
    $fs = $null; $chunk = ''
    try {
      $len = [int]($fi.Length - $script:logPos)
      $fs = [IO.File]::Open($log, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
      [void]$fs.Seek($script:logPos, [IO.SeekOrigin]::Begin)
      $buf = New-Object byte[] $len
      $read = $fs.Read($buf, 0, $len)
      $chunk = [Text.Encoding]::UTF8.GetString($buf, 0, $read)
      $script:logPos += $read
    } catch { } finally { if ($fs) { $fs.Dispose() } }
    $ms = [regex]::Matches($chunk, 'setpos (-?\d+\.\d+) (-?\d+\.\d+) (-?\d+\.\d+);setang (-?\d+\.\d+) (-?\d+\.\d+)')
    if ($ms.Count -eq 0) { continue }
    $m = $ms[$ms.Count - 1]
    return [pscustomobject]@{
      X = [double]$m.Groups[1].Value; Y = [double]$m.Groups[2].Value; Z = [double]$m.Groups[3].Value
      Yaw = [double]$m.Groups[5].Value
    }
  }
  return $null
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 400
Remove-Item $log -Force -ErrorAction SilentlyContinue
Start-Process -FilePath "C:\Program Files (x86)\Steam\Steam.exe" -ArgumentList @(
  '-applaunch', '550', '-game', 'left4dead2', '-allow_point_servercommand', 'always', '-novid', '+map', $Map, 'coop'
) | Out-Null

for ($i = 0; $i -lt 200; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 25 -ErrorAction SilentlyContinue | Out-String
    if ($t -match ('Map: ' + $Map)) { break }
  }
}
Start-Sleep -Seconds 4
$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
[ProbeRun]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[ProbeRun]::ForceForeground($proc.MainWindowHandle)
Start-Sleep -Milliseconds 600

[ProbeRun]::Tap(0x0D, 0x1C); Start-Sleep -Milliseconds 900
[ProbeRun]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 350
[ProbeRun]::Tap(0x42, 0x30); Start-Sleep -Milliseconds 350
[ProbeRun]::Tap(0x4E, 0x31); Start-Sleep -Milliseconds 400   # n = 朝北

"=== 阶段 A：完全不按键，只读坐标（判断是不是地图本身在掉人） ==="
Cap "probe_A0.png"
for ($i = 0; $i -le 8; $i++) {
  $p = Pose
  if ($p) { "A t={0:N1}  x={1} y={2} z={3} yaw={4}" -f ($i * 0.5), [math]::Round($p.X), [math]::Round($p.Y), [math]::Round($p.Z), [math]::Round($p.Yaw) }
  else { "A t={0:N1}  POS=NULL" -f ($i * 0.5) }
  Start-Sleep -Milliseconds 300
}
Cap "probe_A1.png"

"=== 阶段 B：按住 W，每 500ms 读一次坐标 ==="
$p0 = Pose
if ($p0) { "t=0.0  x={0} y={1} z={2} yaw={3}" -f [math]::Round($p0.X), [math]::Round($p0.Y), [math]::Round($p0.Z), [math]::Round($p0.Yaw) }

for ($i = 1; $i -le 8; $i++) {
  [ProbeRun]::Down(0x57, 0x11)
  Start-Sleep -Milliseconds 500
  [ProbeRun]::Up(0x57, 0x11)
  $p = Pose
  if ($p) {
    "t={0:N1}  x={1} y={2} z={3} yaw={4}" -f ($i * 0.5), [math]::Round($p.X), [math]::Round($p.Y), [math]::Round($p.Z), [math]::Round($p.Yaw)
  } else {
    "t={0:N1}  POS=NULL（按键没打进游戏）" -f ($i * 0.5)
  }
  if ($i -eq 1 -or $i -eq 2 -or $i -eq 4) { Cap ("probe_B{0}.png" -f $i) }
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
