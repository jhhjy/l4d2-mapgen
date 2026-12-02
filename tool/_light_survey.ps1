# 沿线亮度取样：把玩家依次传送到主线 7 个位置，各拍一张游戏内原帧
# 目的：在去掉那 12 盏"白占 lightstyle"的灯之后，确认主线没有段落变暗/漏光。
# 用法：pwsh -File tool\_light_survey.ps1
# 注意：临时按键只占 1/2/3/4 和 F5/F6/F7（chain.cfg 里现有绑定是
#       w s a d v p l b g h 5 6 7 9 z y j n m o q u x k 0 8，绝不能覆盖 5/6/7，
#       那是三台发电机的 ent_fire 单发键）。清理时按"整行完全相同"删除，不做正则误伤。
$ErrorActionPreference = 'Continue'
$ws    = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = "$gdir\left4dead2\console.log"
$cfg   = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$out   = "$shots\light_survey.txt"
$py    = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;using System.Runtime.InteropServices;
public class CLight {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  public static void ForceForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow();
    uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid);
    uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
  public static void Tap(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

# 取样点：主线 x=2432 自南向北，全部朝北（yaw 90、俯仰 0）
$points = @(
    @{ key = 0x31; sc = 0x02; name = 'light_01_south.png';    pos = '2432 600 62' },
    @{ key = 0x32; sc = 0x03; name = 'light_02_mid1.png';     pos = '2432 1400 62' },
    @{ key = 0x33; sc = 0x04; name = 'light_03_mid2.png';     pos = '2432 2200 62' },
    @{ key = 0x34; sc = 0x05; name = 'light_04_mid3.png';     pos = '2432 3100 62' },
    @{ key = 0x74; sc = 0x3F; name = 'light_05_north.png';    pos = '2432 3900 62' },
    @{ key = 0x75; sc = 0x40; name = 'light_06_plaza.png';    pos = '2432 4650 62' },
    @{ key = 0x76; sc = 0x41; name = 'light_07_saferoom.png'; pos = '2432 4930 62' }
)

# 我们自己写进 cfg 的整行内容，清理时按整行比对
$ourBindLines = @(
    'bind 1 "setpos 2432 600 62;setang 0 90 0"',
    'bind 2 "setpos 2432 1400 62;setang 0 90 0"',
    'bind 3 "setpos 2432 2200 62;setang 0 90 0"',
    'bind 4 "setpos 2432 3100 62;setang 0 90 0"',
    'bind "F5" "setpos 2432 3900 62;setang 0 90 0"',
    'bind "F6" "setpos 2432 4650 62;setang 0 90 0"',
    'bind "F7" "setpos 2432 4930 62;setang 0 90 0"',
    'bind 9 "screenshot"'
)

function Shot([string]$name) {
    $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p) { [CLight]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 500 }
    [CLight]::Tap(0x39, 0x0A)          # 9 = screenshot（临时绑定）
    Start-Sleep -Milliseconds 1400
    $tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($tga) {
        & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots $name)')" 2>&1 | Out-Null
        "shot $name <- $($tga.Name) $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
    } else {
        "shot_fail $name $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
    }
}

# 备份一份 cfg，出问题能还原（不动用户其它绑定）
Copy-Item -LiteralPath $cfg -Destination "$cfg.survey.bak" -Force -ErrorAction SilentlyContinue

$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch 'TEMP-SURVEY' -and $ourBindLines -notcontains $_.Trim() }
$txt += '// TEMP-SURVEY 亮度取样临时按键，测完删除'
$txt += $ourBindLines
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"LIGHT SURVEY $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-novid','+map','maze_alone','coop') | Out-Null

$deadline = (Get-Date).AddSeconds(90)
$ready = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 700
    if (Test-Path $log) {
        try {
            $t = [IO.File]::ReadAllText($log)
            if ($t -match 'Map: maze_alone' -and $t -match 'NextBot tickrate') { $ready = $true; break }
        } catch { }
    }
}
"ready=$ready at $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
Start-Sleep -Seconds 5

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CLight]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 800 }

[CLight]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 900   # v = sv_cheats 1
[CLight]::Tap(0x42, 0x30); Start-Sleep -Milliseconds 700   # b = god

foreach ($pt in $points) {
    [CLight]::Tap([byte]$pt.key, [byte]$pt.sc)
    Start-Sleep -Milliseconds 1300
    Shot $pt.name
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

# 只删自己写的整行，用户原有绑定一律不动
$cfg2 = Get-Content -LiteralPath $cfg -Encoding UTF8 | Where-Object { $_ -notmatch 'TEMP-SURVEY' -and $ourBindLines -notcontains $_.Trim() }
$cfg2 -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
"END $(Get-Date -Format o)" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
