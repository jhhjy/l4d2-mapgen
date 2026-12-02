$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$log = Join-Path $dir "left4dead2\console.log"
$shots = Join-Path $root "reports\final_run"
New-Item -ItemType Directory -Force -Path $shots | Out-Null

Add-Type @"
using System;using System.Runtime.InteropServices;
public class FinalRun {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(90); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(150); }
  public static void Hold(byte vk,byte sc,int ms){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(ms); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(150); }
}
"@

function Cap([string]$name) {
  & python (Join-Path $root "tool\capture_frame.py") 0 0 1280 720 (Join-Path $shots $name) | Out-Null
}

# 启动：统一带 probe.cfg，保证 L=setang 0 90 0
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue
Start-Process -FilePath "C:\Program Files (x86)\Steam\Steam.exe" -ArgumentList @(
  '-applaunch','550','-game','left4dead2','+sv_cheats','1','+exec','probe.cfg','+map','maze_alone'
) | Out-Null

# 轮询加载，不再固定等 100 秒
$loaded = $false
for ($i = 0; $i -lt 160; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $tail = Get-Content $log -Tail 25 -ErrorAction SilentlyContinue | Out-String
    if ($tail -match 'Map: maze_alone') { $loaded = $true; break }
  }
}
Write-Host ("loaded={0} after {1}s" -f $loaded, [math]::Round($i * 0.5, 1))
Start-Sleep -Seconds 8

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { throw "game process not found" }
# 测试时把生成器窗口最小化，避免抢焦点
Get-Process | Where-Object { $_.MainWindowTitle -like "*地图生成器*" } | ForEach-Object {
  [FinalRun]::ShowWindow($_.MainWindowHandle, 6) | Out-Null
}
for ($i = 0; $i -lt 20; $i++) {
  $p.Refresh()
  if ($p.MainWindowHandle -ne 0) { break }
  Start-Sleep -Milliseconds 300
}
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Seconds 1
$p.Refresh()
[FinalRun]::ShowWindow($p.MainWindowHandle,9) | Out-Null
[FinalRun]::SetWindowPos($p.MainWindowHandle,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[FinalRun]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 1
[FinalRun]::SetCursorPos(640,360) | Out-Null
[FinalRun]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
[FinalRun]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
Start-Sleep -Milliseconds 500
[FinalRun]::Tap(0x0D,0x1C)              # 关闭启动提示
[FinalRun]::Tap(0x4C,0x26)              # L: setang 0 90 0，朝向出口
Start-Sleep -Milliseconds 600
Cap "01_ready.png"

# 中央主线直走，7 秒足够穿过北侧出口触发区
[FinalRun]::Hold(0x57,0x11,32000)
Start-Sleep -Seconds 2
Cap "02_after_walk.png"

# 等 changelevel
$changed = $false
for ($i = 0; $i -lt 40; $i++) {
  Start-Sleep -Milliseconds 500
  $tail = Get-Content $log -Tail 80 -ErrorAction SilentlyContinue | Out-String
  if ($tail -match 'Host_Changelevel') { $changed = $true; break }
}
Cap "03_result.png"
Write-Host ("exit_triggered={0}" -f $changed)
Get-Content $log -Tail 80 | Select-String -Pattern 'MAZE_EXIT_TOUCH|changelevel|credits|Host_' | Select-Object -Last 8 | ForEach-Object { $_.Line }




