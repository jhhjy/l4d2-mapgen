# 爬山外观实拍：正常光照、关 HUD、自由摄像机
# 用途：检查 vrad -final 后的位移块接缝是否还在，以及植被密度。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$shots = "$root\reports\ascent_visual"
New-Item -ItemType Directory -Path $shots -Force | Out-Null

Add-Type @"
using System;using System.Runtime.InteropServices;
public class AscentVis {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int hgt, uint flags);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  public static bool Force(IntPtr h){
    uint pid; uint tid = GetWindowThreadProcessId(h, out pid);
    uint me = GetCurrentThreadId();
    AttachThreadInput(me, tid, true);
    ShowWindow(h, 9); BringWindowToTop(h);
    bool ok = SetForegroundWindow(h);
    AttachThreadInput(me, tid, false);
    return ok;
  }
  public static bool IsFg(IntPtr h){ return GetForegroundWindow() == h; }
  public static void Tap(byte vk, byte sc){
    keybd_event(vk, sc, 0, UIntPtr.Zero);
    System.Threading.Thread.Sleep(80);
    keybd_event(vk, sc, 2, UIntPtr.Zero);
    System.Threading.Thread.Sleep(220);
  }
}
"@

function Cap([string]$name) {
  Add-Type -AssemblyName System.Windows.Forms,System.Drawing
  # 和实走脚本一致：游戏窗口在 0,0 且缩到 1280x720，再截左上角
  $bmp = New-Object System.Drawing.Bitmap 1280, 720
  $gr = [System.Drawing.Graphics]::FromImage($bmp)
  $gr.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280, 720))
  $out = Join-Path $shots $name
  $bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
  $gr.Dispose(); $bmp.Dispose()
  return $out
}

function CropGame([string]$src, [string]$dst) {
  Add-Type -AssemblyName System.Drawing
  $bmp = [System.Drawing.Bitmap]::FromFile($src)
  # 游戏窗口在桌面左上角只占 640x360，直接裁这块才是真实画面
  $rect = New-Object System.Drawing.Rectangle 0, 0, 640, 360
  $crop = $bmp.Clone($rect, $bmp.PixelFormat)
  $crop.Save($dst, [System.Drawing.Imaging.ImageFormat]::Png)
  $crop.Dispose(); $bmp.Dispose()
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always','-novid',
  '-windowed','-noborder','-w','1920','-h','1080',
  '+map','maze_ascent','coop','+sv_cheats','1','+exec','ascent_visual.cfg'
) | Out-Null

for ($i=0; $i -lt 300; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 20 -ErrorAction SilentlyContinue | Out-String
    if ($t -match 'Map: maze_ascent') { break }
  }
}
Write-Host ("LOADED {0}s" -f [math]::Round($i*0.4,1))
Start-Sleep -Seconds 12

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
$h = $p.MainWindowHandle
Write-Host ("HWND={0} FORCE={1}" -f $h, [AscentVis]::Force($h))
Start-Sleep -Milliseconds 500
# 游戏窗口移到 0,0 1280x720，和实走脚本的截图条件一致
[AscentVis]::SetWindowPos($h, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
Start-Sleep -Seconds 1
if (-not [AscentVis]::IsFg($h)) {
  Write-Host 'NOT_FOREGROUND'
} else {
  Write-Host 'FOREGROUND'
}

# v=sv_cheats 1；7=noclip；0=山顶北侧机位；2=向南俯视 22 度；5=关 fullbright/HUD
[AscentVis]::Tap(0x56,0x2F)
Start-Sleep -Seconds 1
[AscentVis]::Tap(0x37,0x08)
Start-Sleep -Seconds 1
[AscentVis]::Tap(0x30,0x0B)
Start-Sleep -Seconds 1
[AscentVis]::Tap(0x32,0x03)
Start-Sleep -Seconds 1
[AscentVis]::Tap(0x35,0x06)
Start-Sleep -Seconds 3
[AscentVis]::Tap(0x39,0x0A)
Start-Sleep -Milliseconds 700

$raw1 = Cap 'ascent_normal_summit.png'
CropGame $raw1 "$shots\ascent_normal_summit_clean.png"
Write-Host ("CAP_SUMMIT=" + $raw1)

# 同一机位再拍一张 fullbright，专门看几何/贴图接缝
[AscentVis]::Tap(0x36,0x07)
Start-Sleep -Seconds 2
$raw1b = Cap 'ascent_fullbright_summit.png'
CropGame $raw1b "$shots\ascent_fullbright_summit_clean.png"
Write-Host ("CAP_FULLBRIGHT=" + $raw1b)
[AscentVis]::Tap(0x35,0x06)
Start-Sleep -Seconds 2

# 1=东侧机位，3=向北（yaw 0）
[AscentVis]::Tap(0x31,0x02)
Start-Sleep -Seconds 1
[AscentVis]::Tap(0x33,0x04)
Start-Sleep -Seconds 2
$raw2 = Cap 'ascent_normal_east.png'
CropGame $raw2 "$shots\ascent_normal_east_clean.png"
Write-Host ("CAP_EAST=" + $raw2)

# 4=南侧机位，3=向北看整座山
[AscentVis]::Tap(0x34,0x05)
Start-Sleep -Seconds 1
[AscentVis]::Tap(0x33,0x04)
Start-Sleep -Seconds 2
$raw3 = Cap 'ascent_normal_south.png'
CropGame $raw3 "$shots\ascent_normal_south_clean.png"
Write-Host ("CAP_SOUTH=" + $raw3)

[AscentVis]::Tap(0x39,0x0A)
Start-Sleep -Milliseconds 700
(Get-Content $log -Tail 10 | Out-String -Width 120)
Write-Host 'ASCENT_VISUAL_DONE'
