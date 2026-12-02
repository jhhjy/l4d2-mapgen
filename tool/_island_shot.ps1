# 海岛探针实机截图：只用于验证灯塔/海面/码头是否真的可见。
# 复用之前走图脚本的按键注入方式；本脚本不参与生成器交付，仅做视觉验收。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$shots = "$root\reports\walk_run"
$mapSrc = "$root\maps\_island_probe\island_probe.bsp"
$mapDst = "$gdir\left4dead2\maps\island_probe.bsp"
if (!(Test-Path $shots)) { New-Item -ItemType Directory -Path $shots -Force | Out-Null }
Copy-Item -LiteralPath $mapSrc -Destination $mapDst -Force

Add-Type @"
using System;using System.Runtime.InteropServices;
public class IslandShot {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(90); }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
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

function Cmd([string]$text) {
  Set-Clipboard -Value $text
  [IslandShot]::Tap(0xC0,0x29)
  Start-Sleep -Milliseconds 350
  [IslandShot]::Down(0x11,0x1D); [IslandShot]::Tap(0x56,0x2F); [IslandShot]::Up(0x11,0x1D)
  Start-Sleep -Milliseconds 250
  [IslandShot]::Tap(0x0D,0x1C)
  Start-Sleep -Milliseconds 250
  [IslandShot]::Tap(0xC0,0x29)
  Start-Sleep -Milliseconds 350
}

# 先读 console.log，确认没有上一张图的泄漏/崩溃报错，再重启。
if (Test-Path $log) {
  $tail = Get-Content $log -Tail 20 -ErrorAction SilentlyContinue | Out-String
  if ($tail -match 'LEAK|Host_Error|Engine Error') { Write-Host 'WARN: previous console has leak/error, continuing probe anyway' }
}
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always','-novid','+map','island_probe','coop'
) | Out-Null

for ($i=0; $i -lt 250; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 25 -ErrorAction SilentlyContinue | Out-String
    if ($t -match 'Map: island_probe') { break }
  }
}
Write-Host ("LOADED {0}s" -f [math]::Round($i*0.4,1))
Start-Sleep -Seconds 8
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [IslandShot]::SetForegroundWindow($p.MainWindowHandle) | Out-Null }
Start-Sleep -Milliseconds 700

Cmd 'sv_cheats 1'
Cmd 'god'
Cmd 'noclip'
Start-Sleep -Milliseconds 600

# A：从西侧海面看灯塔，确认塔身、观景台、海面一层都在。
Cmd 'setpos 242 -2008 500;setang -2 90 0'
Start-Sleep -Seconds 1
Write-Host ('SHOT_LH_A=' + (Cap 'island_lighthouse_a.png'))

# B：拉远到海面，确认岛缘/海水/灯塔同框。
Cmd 'setpos -500 -1800 420;setang -3 72 0'
Start-Sleep -Seconds 1
Write-Host ('SHOT_LH_B=' + (Cap 'island_lighthouse_b.png'))

# C：起点码头方向，确认船与跳板。
Cmd 'setpos -1400 1200 260;setang -6 -40 0'
Start-Sleep -Seconds 1
Write-Host ('SHOT_DOCK=' + (Cap 'island_dock.png'))

Write-Host 'CAPTURE_DONE'
