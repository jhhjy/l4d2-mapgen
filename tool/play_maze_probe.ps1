# 智能测试脚本：读坐标、朝目标走、卡住会侧移/跳、遇怪开火；不使用瞬移
# 结束时自动关闭 L4D2，异常退出也关
trap {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Write-Host ("script_error: " + $_)
  break
}
$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$log = Join-Path $dir "left4dead2\console.log"
$shots = Join-Path $root "reports\smart_probe"
New-Item -ItemType Directory -Force -Path $shots | Out-Null

Add-Type @"
using System;using System.Runtime.InteropServices;
public class SmartRun {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(110); }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void Look(int dx){ mouse_event(1, unchecked((uint)dx), 0, 0, UIntPtr.Zero); }
}
"@

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

function Cap([string]$name) {
  try {
    $bmp = New-Object System.Drawing.Bitmap 1280,720
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen(0,0,0,0,[System.Drawing.Size]::new(1280,720))
    $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
  } catch {
    Write-Host ("capture_skip: " + $_.Exception.Message)
  }
}

function Pose {
  [SmartRun]::Tap(0x50,0x19) # P = getpos
  Start-Sleep -Milliseconds 350
  $tail = Get-Content $log -Tail 30 -ErrorAction SilentlyContinue
  $line = $tail | Select-String -Pattern 'setpos (-?\d+\.\d+) (-?\d+\.\d+) (-?\d+\.\d+);setang (-?\d+\.\d+) (-?\d+\.\d+)' | Select-Object -Last 1
  if (-not $line) { return $null }
  $m = [regex]::Match($line.Line, 'setpos (-?\d+\.\d+) (-?\d+\.\d+) (-?\d+\.\d+);setang (-?\d+\.\d+) (-?\d+\.\d+)')
  if (-not $m.Success) { return $null }
  return [pscustomobject]@{ X=[double]$m.Groups[1].Value; Y=[double]$m.Groups[2].Value; Z=[double]$m.Groups[3].Value; Pitch=[double]$m.Groups[4].Value; Yaw=[double]$m.Groups[5].Value }
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue
Start-Process -FilePath "C:\Program Files (x86)\Steam\Steam.exe" -ArgumentList @(
  '-applaunch','550','-game','left4dead2','+sv_cheats','1','+exec','probe.cfg','+map','maze_alone','coop'
) | Out-Null

$loaded = $false
for ($i = 0; $i -lt 160; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $tail = Get-Content $log -Tail 25 -ErrorAction SilentlyContinue | Out-String
    if ($tail -match 'Map: maze_alone') { $loaded = $true; break }
  }
}
Write-Host ("loaded={0} after {1}s" -f $loaded, [math]::Round($i * 0.5, 1))
Start-Sleep -Seconds 7

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { throw "game process not found" }
[SmartRun]::ShowWindow($p.MainWindowHandle,9) | Out-Null
[SmartRun]::SetWindowPos($p.MainWindowHandle,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[SmartRun]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 1
[SmartRun]::SetCursorPos(640,360)
[SmartRun]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
[SmartRun]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
[SmartRun]::Tap(0x0D,0x1C)
[SmartRun]::Tap(0x4C,0x26) # L = setang 0 90 0，作为测试基线
Start-Sleep -Milliseconds 700
Cap "01_start.png"

# 状态机：北→（遇障）东绕→北→西回主路→北出口；W 保持按住
$phase = 0
$lastY = -99999
$stuck = 0
$changed = $false
$sideToggle = 0
[SmartRun]::Tap(0x31,0x02)
Start-Sleep -Milliseconds 250
[SmartRun]::Down(0x57,0x11)

for ($step = 0; $step -lt 40; $step++) {
  $pose = Pose
  if ($pose) {
    if ($pose.Y -gt 4040) { break }
    if ([math]::Abs($pose.Y - $lastY) -lt 6) { $stuck++ } else { $stuck = 0 }
    $lastY = $pose.Y
    Write-Host ("step={0} phase={1} pos=({2},{3}) yaw={4} stuck={5}" -f $step, $phase, [math]::Round($pose.X), [math]::Round($pose.Y), [math]::Round($pose.Yaw), $stuck)

    if ($phase -eq 0 -and $stuck -ge 2) {
      $phase = 1
      [SmartRun]::Tap(0x32,0x03) # 东
      Start-Sleep -Milliseconds 250
      Write-Host 'phase -> east detour'
    } elseif ($phase -eq 1 -and $pose.X -gt 2100) {
      $phase = 2
      [SmartRun]::Tap(0x31,0x02) # 北
      Start-Sleep -Milliseconds 250
      Write-Host 'phase -> north after detour'
    } elseif ($phase -eq 2 -and $pose.Y -gt 2700) {
      $phase = 3
      [SmartRun]::Tap(0x34,0x05) # 西
      Start-Sleep -Milliseconds 250
      Write-Host 'phase -> west back to spine'
    } elseif ($phase -eq 3 -and $pose.X -lt 1960) {
      $phase = 4
      [SmartRun]::Tap(0x31,0x02) # 北
      Start-Sleep -Milliseconds 250
      Write-Host 'phase -> north to exit'
    } elseif ($phase -eq 4 -and [math]::Abs($pose.X - 1920) -gt 55) {
      $corr = if ($pose.X -lt 1920) { @(0x44,0x20) } else { @(0x41,0x1E) }
      [SmartRun]::Down($corr[0],$corr[1])
      Start-Sleep -Milliseconds 200
      [SmartRun]::Up($corr[0],$corr[1])
    }
  }

  if ($stuck -ge 3) {
    [SmartRun]::Up(0x57,0x11)
    [SmartRun]::Down(0x53,0x1F)
    Start-Sleep -Milliseconds 360
    [SmartRun]::Up(0x53,0x1F)
    $strafe = if ($sideToggle++ % 2 -eq 0) { @(0x41,0x1E) } else { @(0x44,0x20) }
    [SmartRun]::Down($strafe[0],$strafe[1])
    Start-Sleep -Milliseconds 550
    [SmartRun]::Up($strafe[0],$strafe[1])
    [SmartRun]::Tap(0x20,0x39)
    [SmartRun]::Down(0x57,0x11)
    $stuck = 0
  }

  if (($step % 9) -eq 0) { [SmartRun]::Tap(0x01,0x00) }
  if (($step % 17) -eq 0) { [SmartRun]::Tap(0x02,0x00) }
  if (($step % 24) -eq 0) { [SmartRun]::Tap(0x52,0x13) }
  if (($step % 30) -eq 0) { [SmartRun]::Tap(0x45,0x12) }
  if (($step % 20) -eq 0) { Cap ("walk_{0:D2}.png" -f $step) }
  Start-Sleep -Milliseconds 160

  $tail = Get-Content $log -Tail 30 -ErrorAction SilentlyContinue | Out-String
  if ($tail -match 'Host_Changelevel') { $changed = $true; break }
}

Cap "02_end.png"
[SmartRun]::Up(0x57,0x11) # 结束释放前进，避免残留按键
if (-not $changed) {
  $tail = Get-Content $log -Tail 80 -ErrorAction SilentlyContinue | Out-String
  if ($tail -match 'Host_Changelevel|MAZE_EXIT_TOUCH') { $changed = $true }
}
Write-Host ("exit_triggered={0}" -f $changed)
Get-Content $log -Tail 100 | Select-String -Pattern 'MAZE_EXIT_TOUCH|Host_Changelevel|Map: credits' | Select-Object -Last 8 | ForEach-Object { $_.Line }

# 验收/测试结束后自动关闭游戏，避免 Steam 窗口残留
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Write-Host ("game_closed={0}" -f (-not [bool](Get-Process left4dead2 -ErrorAction SilentlyContinue)))


