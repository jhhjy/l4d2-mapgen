# 出生点提示"只发一轮"验证：进图停 10 秒，拍一张截图看聊天栏文案条数
$ErrorActionPreference = 'Continue'
$ws    = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = "$gdir\left4dead2\console.log"
$cfg   = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$out   = "$shots\hint_once.txt"
$py    = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CHint {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  public static void ForceForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow(); uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid); uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
  public static void Tap(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

$ourBinds = @('bind 1 "screenshot"')
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch 'TEMP-HINT' -and $ourBinds -notcontains $_.Trim() }
$txt += '// TEMP-HINT 出生提示验证临时按键'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"HINT ONCE $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-novid','+map','maze_alone','coop') | Out-Null

$deadline = (Get-Date).AddSeconds(90)
$ready = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 700
    if (Test-Path $log) {
        try { $t = [IO.File]::ReadAllText($log); if ($t -match 'Map: maze_alone' -and $t -match 'NextBot tickrate') { $ready = $true; break } } catch { }
    }
}
"ready=$ready" | Out-File $out -Append -Encoding utf8
Start-Sleep -Seconds 10   # 停满 10 秒，多给几轮触发机会

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CHint]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 800 }
[CHint]::Tap(0x31, 0x02)
Start-Sleep -Milliseconds 1600
$tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($tga) {
    & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots 'hint_01_boot.png')')" 2>&1 | Out-Null
    "shot hint_01_boot.png <- $($tga.Name)" | Out-File $out -Append -Encoding utf8
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$txt2 = Get-Content -LiteralPath $cfg -Encoding UTF8 | Where-Object { $_ -notmatch 'TEMP-HINT' -and $ourBinds -notcontains $_.Trim() }
$txt2 -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
"END" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
