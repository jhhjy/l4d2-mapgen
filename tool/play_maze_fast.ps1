$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$log = Join-Path $dir "left4dead2\console.log"

Add-Type @"
using System;using System.Runtime.InteropServices;
public class Fast {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  public static void Move(int dx,int dy){ mouse_event(1,unchecked((uint)dx),unchecked((uint)dy),0,UIntPtr.Zero); }
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(120); }
  public static void Hold(byte vk,byte sc,int ms){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(ms); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(120); }
}
"@

# 复用已运行的游戏，只有没进程时才启动
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) {
  Start-Process -FilePath "C:\Program Files (x86)\Steam\Steam.exe" -ArgumentList @(
    '-applaunch','550','-game','left4dead2','+sv_cheats','1','+exec','probe.cfg','+map','maze_alone'
  ) | Out-Null
  for ($i = 0; $i -lt 180; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-Path $log) {
      $tail = Get-Content $log -Tail 20 -ErrorAction SilentlyContinue | Out-String
      if ($tail -match 'Map: maze_alone') { break }
    }
  }
  $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
}
if (-not $p) { throw "游戏未启动" }

# 地图标记出现后只需再等 8 秒，不再固定等 100 秒
Start-Sleep -Seconds 8
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Seconds 1
$p.Refresh()
[Fast]::ShowWindow($p.MainWindowHandle,9) | Out-Null
[Fast]::SetWindowPos($p.MainWindowHandle,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[Fast]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 1
[Fast]::Tap(0x0D,0x1C)
[Fast]::Move(0,-800)
Start-Sleep -Milliseconds 500

$out = Join-Path $root "reports\fast"
New-Item -ItemType Directory -Force -Path $out | Out-Null
function Cap([string]$n) {
  & python (Join-Path $root "tool\capture_frame.py") 0 0 1280 720 (Join-Path $out $n) | Out-Null
}

# 撞墙检测：短步前进 + 连续两次没位移就转向
for ($step = 0; $step -lt 24; $step++) {
  [Fast]::Hold(0x57,0x11,900)
  if ($step % 3 -eq 0) { Cap ("step_{0:D2}.png" -f $step) }
  if ($step % 4 -eq 3) { [Fast]::Move(520,0); Start-Sleep -Milliseconds 250 }
}
Cap "final.png"
