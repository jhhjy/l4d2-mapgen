# game_text 验证 v3：先让玩家动起来（HUD 在静止时会被淡出），再触发提示并立刻截图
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
public class CText3 {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  public static void Tap(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void Down(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk, byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

$scr = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
function Cap([string]$name) {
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

# 临时按键：8 = 显示目标提示；b = god（别让人被起手怪打死，死了 HUD 全没）
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch 'TEMP-TEXT' -and $_ -notmatch 'bind 8 "' }
$txt += '// TEMP-TEXT 测试用按键，测完删除'
$txt += 'bind 8 "ent_fire maze_hint Display"'
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"TEXT TEST v3 $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-novid','+map','maze_alone','coop')
$deadline = (Get-Date).AddSeconds(110); $ready = $false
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
if ($p) { (New-Object -ComObject WScript.Shell).AppActivate($p.Id) | Out-Null; Start-Sleep -Milliseconds 800 }

# 先按 v（sv_cheats 1）+ b（god），避免起手怪把人打死；再 l 平视；然后向前走 3 秒（唤醒 HUD）
[CText3]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 500
[CText3]::Tap(0x42, 0x30); Start-Sleep -Milliseconds 500
[CText3]::Tap(0x4C, 0x26); Start-Sleep -Milliseconds 400
[CText3]::Down(0x57, 0x11); Start-Sleep -Seconds 3; [CText3]::Up(0x57, 0x11)
Start-Sleep -Milliseconds 400
Cap 'text_04_moved.png'

[CText3]::Tap(0x38, 0x09); Start-Sleep -Milliseconds 900   # 8 = ent_fire maze_hint Display
Cap 'text_05_text.png'
"done $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
$txt2 = Get-Content -LiteralPath $cfg -Encoding UTF8 | Where-Object { $_ -notmatch 'TEMP-TEXT' -and $_ -notmatch 'bind 8 "' }
$txt2 -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
"END $(Get-Date -Format o)" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
