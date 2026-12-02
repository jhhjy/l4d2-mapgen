# 提示文字 / HUD 排查：先 hidehud 0，再 ent_fire game_text，逐个截图看谁有效
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$out = "$shots\text_test.txt"

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;using System.Runtime.InteropServices;
public class CText {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  public static void ForceForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow(); uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid);
    uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
  public static void Tap(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

$scr = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
function Cap([string]$name) {
    $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p) { [CText]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 700 }
    $src = New-Object System.Drawing.Bitmap $scr.Width,$scr.Height
    $gs = [System.Drawing.Graphics]::FromImage($src)
    $gs.CopyFromScreen($scr.X, $scr.Y, 0, 0, [System.Drawing.Size]::new($scr.Width,$scr.Height))
    $dst = New-Object System.Drawing.Bitmap 1280,720
    $gd = [System.Drawing.Graphics]::FromImage($dst)
    $gd.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $gd.DrawImage($src, 0, 0, 1280, 720)
    $dst.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
    $gs.Dispose(); $src.Dispose(); $gd.Dispose(); $dst.Dispose()
}

# 临时按键：0 = hidehud 0（恢复 HUD）；8 = 手动 Display 目标提示；9 = 平视
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch 'TEMP-TEXT' -and $_ -notmatch 'bind 0 "' -and $_ -notmatch 'bind 8 "' }
$txt += '// TEMP-TEXT 排查用临时按键，测完删除'
$txt += 'bind 0 "hidehud 0"'
$txt += 'bind 8 "ent_fire maze_hint Display"'
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"TEXT TEST v2 $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-novid','+map','maze_alone','coop')
$deadline = (Get-Date).AddSeconds(100); $ready = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 700
    if (Test-Path $log) {
        try {
            $tx = [IO.File]::ReadAllText($log)
            if ($tx -match 'Map: maze_alone' -and $tx -match 'NextBot tickrate') { $ready = $true; break }
        } catch { }
    }
}
"ready=$ready at $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
Start-Sleep -Seconds 8

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CText]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 800 }
[CText]::Tap(0x4C, 0x26); Start-Sleep -Milliseconds 600      # l = 平视
Cap 'text_00_before.png'

[CText]::Tap(0x30, 0x0B); Start-Sleep -Milliseconds 900     # 0 = hidehud 0
Cap 'text_01_hud.png'

[CText]::Tap(0x38, 0x09); Start-Sleep -Milliseconds 1500    # 8 = display maze_hint
Cap 'text_02_hint.png'
"shots done $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
$txt2 = Get-Content -LiteralPath $cfg -Encoding UTF8 | Where-Object { $_ -notmatch 'TEMP-TEXT' -and $_ -notmatch 'bind 0 "' -and $_ -notmatch 'bind 8 "' }
$txt2 -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
"END $(Get-Date -Format o)" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
