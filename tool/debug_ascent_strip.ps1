# 调试 leg14 紫色竖缝：同一机位切换 VGUI / brush 实体 / 世界 / 线框，截图对比。
# 不重建地图，只加载已安装的 maze_ascent.vpk。

$ErrorActionPreference = 'Stop'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shots = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\debug_strip_run'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

# 关掉残留进程，避免读到旧 console
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
for ($i = 0; $i -lt 20; $i++) {
  if (-not (Get-Process left4dead2 -ErrorAction SilentlyContinue)) { break }
  Start-Sleep -Milliseconds 250
}
Remove-Item $log -Force -ErrorAction SilentlyContinue

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class StripDebug {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(100); }
  public static void ForceForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow();
    uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid);
    uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9);
    BringWindowToTop(h);
    SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
}
'@
Add-Type -AssemblyName System.Drawing

function Cap([string]$name) {
  $bmp = New-Object System.Drawing.Bitmap 1280,720
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280, 720))
  $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
  Write-Host "cap $name"
}

function TapKey([byte]$vk, [byte]$sc, [string]$what) {
  [StripDebug]::Tap($vk, $sc)
  Start-Sleep -Milliseconds 650
  Write-Host "tap $what"
}

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch', '550', '-game', 'left4dead2',
  '-allow_point_servercommand', 'always', '-novid', '-condebug',
  '+sv_cheats', '1',
  '+exec', 'autoexec.cfg',
  '+exec', 'maze_debug.cfg',
  '+map', 'maze_ascent', 'coop'
) | Out-Null

$loaded = $false
for ($i = 0; $i -lt 200; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 30 -ErrorAction SilentlyContinue | Out-String
    if ($t -match 'Map: maze_ascent') { $loaded = $true; break }
  }
}
Write-Host ("loaded={0}" -f $loaded)
if (-not $loaded) { throw '地图没有加载成功' }
Start-Sleep -Seconds 7

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程没起来' }
[StripDebug]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[StripDebug]::ForceForeground($proc.MainWindowHandle)
Start-Sleep -Milliseconds 700

Cap '00_initial.png'
TapKey 0x72 0x3D 'F3 r_drawvgui 0'
Cap '01_vgui_off.png'
TapKey 0x74 0x3F 'F5 setpos leg14 east'
Cap '02_pos_leg14_east.png'
TapKey 0x71 0x3C 'F2 open exit door'
Cap '02b_door_open.png'
TapKey 0x70 0x3B 'F1 kill three generators'
Cap '02c_generators_killed.png'
TapKey 0x75 0x40 'F6 r_drawbrushmodels 0'
Cap '03_no_brushmodels.png'
TapKey 0x76 0x41 'F7 r_drawbrushmodels 1'
Cap '04_brushmodels_on.png'
TapKey 0x77 0x42 'F8 r_drawworld 0'
Cap '05_no_world.png'
TapKey 0x78 0x43 'F9 r_drawworld 1'
Cap '06_world_on.png'
TapKey 0x79 0x44 'F10 mat_wireframe 1'
Cap '07_wireframe.png'
TapKey 0x7A 0x57 'F11 mat_wireframe 0'
Cap '08_wire_off.png'
TapKey 0x73 0x3E 'F4 r_drawvgui 1'
Cap '09_vgui_on.png'

# 汇总控制台里的未知命令与错误，方便判断哪个开关不存在
$text = [IO.File]::ReadAllText($log)
$unknown = [regex]::Matches($text, 'Unknown command').Count
$err = [regex]::Matches($text, 'ERROR').Count
Write-Host ("console unknown={0} error={1}" -f $unknown, $err)
Get-ChildItem $shots -Filter *.png | Select-Object Name,Length,LastWriteTime

