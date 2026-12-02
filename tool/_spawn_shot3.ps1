# 出生点武器拍摄 v3：noclip 悬停到走廊正中上方 220，俯视把 15 把一次拍全
# 9 = setpos 2432 -200 220（需 noclip 状态），l = 朝北，k/x = 俯角
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$shots = "$root\reports\walk_run"
if (!(Test-Path $shots)) { New-Item -ItemType Directory -Path $shots -Force | Out-Null }

Add-Type @"
using System;using System.Runtime.InteropServices;
public class Shot3 {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(120); }
}
"@

function Cap([string]$name) {
  Add-Type -AssemblyName System.Windows.Forms,System.Drawing
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width,$b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size)
  $out = Join-Path $shots $name
  $bmp.Save($out,[System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
  return (Get-Item $out).Length
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always','-novid','+map','maze_alone','coop'
) | Out-Null

for ($i=0; $i -lt 250; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 20 -ErrorAction SilentlyContinue | Out-String
    if ($t -match 'Map: maze_alone') { break }
  }
}
Write-Host ("LOADED {0}s" -f [math]::Round($i*0.4,1))
Start-Sleep -Seconds 10

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [Shot3]::SetForegroundWindow($p.MainWindowHandle) | Out-Null }
Start-Sleep -Milliseconds 800

[Shot3]::Tap(0x56,0x2F)   # v = sv_cheats 1
Start-Sleep -Milliseconds 400
[Shot3]::Tap(0x42,0x30)   # b = god
Start-Sleep -Milliseconds 400
[Shot3]::Tap(0x5A,0x2C)   # z = noclip
Start-Sleep -Milliseconds 500
[Shot3]::Tap(0x39,0x0A)   # 9 = setpos 到走廊正中上方 220
Start-Sleep -Milliseconds 900
[Shot3]::Tap(0x4C,0x26)   # l = 朝北
Start-Sleep -Milliseconds 900

[Shot3]::Tap(0x4B,0x25)   # k = 65 度俯视
Start-Sleep -Milliseconds 900
Write-Host ('V3_TOP=' + (Cap 'spawn_top.png'))

[Shot3]::Tap(0x58,0x2D)   # x = 35 度
Start-Sleep -Milliseconds 900
Write-Host ('V3_MID=' + (Cap 'spawn_mid.png'))

[Shot3]::Tap(0x55,0x16)   # u = 8 度，看走廊纵深
Start-Sleep -Milliseconds 900
Write-Host ('V3_FWD=' + (Cap 'spawn_fwd2.png'))

[Shot3]::Tap(0x5A,0x2C)   # 关掉 noclip，别影响后续
Write-Host 'SHOT_V3_DONE'
