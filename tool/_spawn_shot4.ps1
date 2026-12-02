# 出生点拍摄 v4：先切英文输入法（中文 IME 会吃掉游戏按键），
# 再按一个"一条龙"键完成全部相机设置
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$shots = "$root\reports\walk_run"
if (!(Test-Path $shots)) { New-Item -ItemType Directory -Path $shots -Force | Out-Null }

Add-Type @"
using System;using System.Runtime.InteropServices;
public class Shot4 {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(120); }
  // Win+Space：Windows 切换输入法，切到英文后游戏按键才不会被候选框截走
  public static void WinSpace(){
    keybd_event((byte)0x5B,(byte)0x5B,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60);
    keybd_event((byte)0x20,(byte)0x39,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80);
    keybd_event((byte)0x20,(byte)0x39,2,UIntPtr.Zero); System.Threading.Thread.Sleep(60);
    keybd_event((byte)0x5B,(byte)0x5B,2,UIntPtr.Zero); System.Threading.Thread.Sleep(120);
  }
  // CapsLock 用来确认键盘真的在英文态（顺带避免中文输入触发）
  public static void Caps(){ keybd_event((byte)0x14,(byte)0x3A,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60); keybd_event((byte)0x14,(byte)0x3A,2,UIntPtr.Zero); System.Threading.Thread.Sleep(80); }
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
if ($p) { [Shot4]::SetForegroundWindow($p.MainWindowHandle) | Out-Null }
Start-Sleep -Milliseconds 900

# 切英文输入法再给游戏焦点，顺序很关键：IME 状态跟着焦点窗口走
[Shot4]::WinSpace
Start-Sleep -Milliseconds 600
[Shot4]::WinSpace
Start-Sleep -Milliseconds 600
if ($p) { [Shot4]::SetForegroundWindow($p.MainWindowHandle) | Out-Null }
Start-Sleep -Milliseconds 900

# 分步按：sv_cheats 在一条命令串里不会立刻生效，必须隔一个 tick 再开 god/noclip
[Shot4]::Tap(0x56,0x2F)   # v = sv_cheats 1
Start-Sleep -Milliseconds 1500
[Shot4]::Tap(0x42,0x30)   # b = god
Start-Sleep -Seconds 1
[Shot4]::Tap(0x5A,0x2C)   # z = noclip
Start-Sleep -Seconds 1

# 9 = setpos 到走廊正中上方 260 + 25 度俯视
[Shot4]::Tap(0x39,0x0A)
Start-Sleep -Seconds 2
Write-Host ('V4_A=' + (Cap 'spawn_armory_a.png'))

[Shot4]::Tap(0x38,0x09)   # 8 = 8 度，平视看走廊纵深
Start-Sleep -Milliseconds 1000
Write-Host ('V4_B=' + (Cap 'spawn_armory_b.png'))

[Shot4]::Tap(0x30,0x0B)   # 0 = 60 度，看地面铺开的枪
Start-Sleep -Milliseconds 1000
Write-Host ('V4_C=' + (Cap 'spawn_armory_c.png'))

Write-Host 'SHOT_V4_DONE'
