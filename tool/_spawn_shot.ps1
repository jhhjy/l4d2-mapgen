# 出生点全景拍摄：抬头看走廊 + 俯角看武器铺开
# 不再低头发呆——用 setang 控制俯仰角，拍出有地平线、有纵深的画面
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$shots = "$root\reports\walk_run"
if (!(Test-Path $shots)) { New-Item -ItemType Directory -Path $shots -Force | Out-Null }

Add-Type @"
using System;using System.Runtime.InteropServices;
public class ShotRun {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(90); }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

# 全屏截图（不裁 1280x720，避免只拍到一角）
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

# 控制台里粘一行命令（比逐字符敲稳）
function Cmd([string]$text) {
  Set-Clipboard -Value $text
  [ShotRun]::Tap(0xC0,0x29)   # 打开控制台（` 键）
  Start-Sleep -Milliseconds 400
  [ShotRun]::Down(0x11,0x1D); [ShotRun]::Tap(0x56,0x2F); [ShotRun]::Up(0x11,0x1D)  # Ctrl+V
  Start-Sleep -Milliseconds 300
  [ShotRun]::Tap(0x0D,0x1C)   # Enter
  Start-Sleep -Milliseconds 300
  [ShotRun]::Tap(0xC0,0x29)   # 关闭控制台
  Start-Sleep -Milliseconds 400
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
if ($p) { [ShotRun]::SetForegroundWindow($p.MainWindowHandle) | Out-Null }
Start-Sleep -Milliseconds 800

# 无敌 + 飞行，避免被打死后镜头自动低头看地
[ShotRun]::Tap(0x56,0x2F)   # v = sv_cheats 1
Start-Sleep -Milliseconds 400
[ShotRun]::Tap(0x42,0x30)   # b = god
Start-Sleep -Milliseconds 400
[ShotRun]::Tap(0x5A,0x2C)   # z = noclip
Start-Sleep -Milliseconds 500

# 升到走廊半空，视野能覆盖整段出生走廊
[ShotRun]::Down(0x20,0x39); Start-Sleep -Milliseconds 900; [ShotRun]::Up(0x20,0x39)
Start-Sleep -Milliseconds 600

# 第一张：前方平视，有纵深、有地平线（不是看地）
Cmd 'setang 6 90 0'
Start-Sleep -Seconds 1
Write-Host ('SHOT_FWD=' + (Cap 'spawn_fwd.png'))

# 第二张：俯角 30，铺开的武器一眼看完
Cmd 'setang 30 90 0'
Start-Sleep -Seconds 1
Write-Host ('SHOT_DOWN=' + (Cap 'spawn_down.png'))

# 第三张：回头朝南，看安全屋门口
Cmd 'setang 18 270 0'
Start-Sleep -Seconds 1
Write-Host ('SHOT_BACK=' + (Cap 'spawn_back.png'))

Write-Host 'CAPTURE_DONE'
