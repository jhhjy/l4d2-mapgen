# 出生点拍摄 v5：强制抢占前台 + 每步校验按键是否真的进游戏
# 核心修复：SetForegroundWindow 单独调用常被 Windows 前台锁拒绝，
# 必须 AttachThreadInput 把自己的线程挂到游戏窗口线程上，才能真正接管焦点。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$shots = "$root\reports\walk_run"

Add-Type @"
using System;using System.Runtime.InteropServices;
public class Sh5 {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();

  // 真正的前台夺取：线程输入挂接 -> 抬窗 -> 断开
  public static bool Force(IntPtr h){
    uint pid; uint tid = GetWindowThreadProcessId(h, out pid);
    uint me = GetCurrentThreadId();
    AttachThreadInput(me, tid, true);
    ShowWindow(h, 9);          // SW_RESTORE
    BringWindowToTop(h);
    bool ok = SetForegroundWindow(h);
    AttachThreadInput(me, tid, false);
    return ok;
  }
  public static bool IsFg(IntPtr h){ return GetForegroundWindow() == h; }
  // Alt+Tab 由系统切换前台，不受 SetForegroundWindow 的前台锁限制。
  // 这是唯一稳定的办法：SetForegroundWindow 从后台进程调用会被 Windows 直接拒绝。
  public static void AltTab(){
    keybd_event((byte)0x12,(byte)0x38,0,UIntPtr.Zero);
    System.Threading.Thread.Sleep(80);
    keybd_event((byte)0x09,(byte)0x0F,0,UIntPtr.Zero);
    System.Threading.Thread.Sleep(80);
    keybd_event((byte)0x09,(byte)0x0F,2,UIntPtr.Zero);
    System.Threading.Thread.Sleep(80);
    keybd_event((byte)0x12,(byte)0x38,2,UIntPtr.Zero);
    System.Threading.Thread.Sleep(700);
  }
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(130); }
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
  '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always','-novid',
  '-windowed','-noborder','-w','1920','-h','1080','+map','maze_alone','coop'
) | Out-Null

for ($i=0; $i -lt 250; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 20 -ErrorAction SilentlyContinue | Out-String
    if ($t -match 'Map: maze_alone') { break }
  }
}
Write-Host ("LOADED {0}s" -f [math]::Round($i*0.4,1))
Start-Sleep -Seconds 12

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
$h = $p.MainWindowHandle
Write-Host ("HWND={0}" -f $h)
Write-Host ("FORCE={0}" -f [Sh5]::Force($h))
Start-Sleep -Milliseconds 700

# 抢不到就直接 Alt+Tab 轮询，直到前台真的变成游戏窗口
if (-not [Sh5]::IsFg($h)) {
  for ($k=0; $k -lt 8; $k++) {
    [Sh5]::AltTab
    if ([Sh5]::IsFg($h)) { break }
  }
}
Write-Host ("IS_FOREGROUND={0}" -f [Sh5]::IsFg($h))

# 探针：按 p（getpos），日志里必须出现坐标，否则说明键盘还是没进游戏
[Sh5]::Tap(0x50,0x19)
Start-Sleep -Milliseconds 800
$tail = Get-Content $log -Tail 6 | Out-String
Write-Host ('PROBE_GETPOS=' + ($tail -match 'setpos'))

[Sh5]::Tap(0x56,0x2F)   # v = sv_cheats 1
Start-Sleep -Milliseconds 1500
[Sh5]::Tap(0x42,0x30)   # b = god
Start-Sleep -Seconds 1
[Sh5]::Tap(0x5A,0x2C)   # z = noclip
Start-Sleep -Seconds 1
[Sh5]::Tap(0x39,0x0A)   # 9 = setpos 到走廊正中上方 260
Start-Sleep -Seconds 1
[Sh5]::Tap(0x38,0x09)   # 8 = 8 度平视
Start-Sleep -Milliseconds 800
Write-Host ('V5_FWD=' + (Cap 'armory_fwd.png'))

[Sh5]::Tap(0x30,0x0B)   # 0 = 60 度俯视
Start-Sleep -Milliseconds 800
Write-Host ('V5_DOWN=' + (Cap 'armory_down.png'))

# 再按一次 p 取最终坐标，确认相机确实被搬过去了
[Sh5]::Tap(0x50,0x19)
Start-Sleep -Milliseconds 800
(Get-Content $log -Tail 5 | Out-String -Width 120)
Write-Host 'SHOT_V5_DONE'
