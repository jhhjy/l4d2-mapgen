# 墙面细节实拍：墙裙 / 角墩压顶 / 跨街梁 / 斜俯视全景
# 每个机位绑定里都带 z_common_limit 0 + director_stop，按下即清场并传送，避免僵尸贴脸。
$ErrorActionPreference = 'Continue'
$ws    = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = "$gdir\left4dead2\console.log"
$cfg   = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$out   = "$shots\wall_detail.txt"
$py    = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CDet {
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

# 1 墙裙（朝东低头）/ 2 角墩压顶（朝东抬头）/ 3 跨街梁（朝北抬头）/ 4 斜俯视（noclip）
$ourBinds = @(
    'bind 1 "z_common_limit 0;director_stop;setpos 2380 2100 62;setang -16 0 0"',
    'bind 2 "z_common_limit 0;director_stop;setpos 2380 2100 62;setang 14 0 0"',
    'bind 3 "z_common_limit 0;director_stop;setpos 2432 1300 62;setang 30 90 0"',
    'bind 4 "noclip;z_common_limit 0;director_stop;setpos 2432 1800 760;setang 58 90 0"',
    'bind 9 "screenshot"'
)
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch 'TEMP-DETAIL' -and $ourBinds -notcontains $_.Trim() }
$txt += '// TEMP-DETAIL 墙面细节实拍临时按键'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"WALL DETAIL $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-novid','+map','maze_alone','coop') | Out-Null

$deadline = (Get-Date).AddSeconds(100)
$ready = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 700
    if (Test-Path $log) {
        try { $t = [IO.File]::ReadAllText($log); if ($t -match 'Map: maze_alone' -and $t -match 'NextBot tickrate') { $ready = $true; break } } catch { }
    }
}
"ready=$ready" | Out-File $out -Append -Encoding utf8
Start-Sleep -Seconds 5

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CDet]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 800 }

function Shot([string]$name) {
    [CDet]::Tap(0x39, 0x0A)
    Start-Sleep -Milliseconds 1500
    $tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($tga) {
        & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots $name)')" 2>&1 | Out-Null
        "shot $name <- $($tga.Name)" | Out-File $out -Append -Encoding utf8
    }
}

[CDet]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 800     # v = sv_cheats 1
[CDet]::Tap(0x31, 0x02); Start-Sleep -Milliseconds 1800; Shot 'dress_01_plinth.png'
[CDet]::Tap(0x32, 0x03); Start-Sleep -Milliseconds 1800; Shot 'dress_02_pier.png'
[CDet]::Tap(0x33, 0x04); Start-Sleep -Milliseconds 1800; Shot 'dress_03_beam.png'
[CDet]::Tap(0x34, 0x05); Start-Sleep -Milliseconds 2200; Shot 'dress_04_top.png'

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$txt2 = Get-Content -LiteralPath $cfg -Encoding UTF8 | Where-Object { $_ -notmatch 'TEMP-DETAIL' -and $ourBinds -notcontains $_.Trim() }
$txt2 -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
"END" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
