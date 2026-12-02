# 地铁隧道 z 扫描：同一 x/y，从 -700 到 -1040 每 40 units 拍一张
# 目的：找出隧道腔体真正的高度（前几轮 -700 是地表、-1020 是虚空，中间必然有一层）
# 用法：pwsh _metro_zscan.ps1 -Map metro_c1 -X -1950 -Y 3684
param([string]$Map = 'metro_c1', [double]$X = -1950, [double]$Y = 3684)
$ErrorActionPreference = 'Continue'
$ws    = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = "$gdir\left4dead2\console.log"
$cfg   = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$out   = "$shots\metro_zscan.txt"
$py    = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CZ {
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

# 10 个高度，绑到 1~9 与 0
$zs = @(-700,-740,-780,-820,-860,-900,-940,-980,-1000,-1040)
$scans = @(0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B)
$vks   = @(0x31,0x32,0x33,0x34,0x35,0x36,0x37,0x38,0x39,0x30)
$ourBinds = @()
for ($i = 0; $i -lt 10; $i++) {
    $ourBinds += ('bind {0} "noclip;z_common_limit 0;director_stop;setpos {1} {2} {3};setang 2 0 0"' -f ($(if($i -eq 9){'0'}else{"$($i+1)"})), $X, $Y, $zs[$i])
}
$ourBinds += 'bind 9 "screenshot"'

Copy-Item -LiteralPath $cfg -Destination "$cfg.zscan.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $ourBinds -notcontains $_.Trim() }
$txt += '// TEMP-ZSCAN'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"ZSCAN $Map @ $X,$Y" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'coop') | Out-Null

$deadline = (Get-Date).AddSeconds(150)
$ready = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 900
    if (Test-Path $log) {
        try { $t = [IO.File]::ReadAllText($log)
            if ($t -match ("Map: " + $Map)) { $ready = $true; break } } catch { }
    }
}
"ready=$ready" | Out-File $out -Append -Encoding utf8
Start-Sleep -Seconds 5

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CZ]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 800 }

function Shot([string]$name) {
    [CZ]::Tap(0x39, 0x0A)
    Start-Sleep -Milliseconds 1500
    $tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($tga) {
        & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots $name)')" 2>&1 | Out-Null
        "shot $name <- $($tga.Name)" | Out-File $out -Append -Encoding utf8
    }
}

[CZ]::Tap(0x56, 0x2F)  # v: sv_cheats 1
Start-Sleep -Milliseconds 700
for ($i = 0; $i -lt 10; $i++) {
    [CZ]::Tap($vks[$i], $scans[$i])
    Start-Sleep -Milliseconds 1100
    Shot ("zscan_{0}" -f $zs[$i])
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.zscan.bak" -Destination $cfg -Force
"END" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
