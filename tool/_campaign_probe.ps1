# 战役图首次加载探测：进图 → 拍默认视角 → getpos 读坐标 → 退出
# 目的：确认新编的 skyscraper/metro 能加载、不报错，并拿到出生点坐标好排后续机位。
param([string]$Map = 'skyscraper_c1', [string]$Prefix = 'sky')
$ErrorActionPreference = 'Continue'
$ws    = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = "$gdir\left4dead2\console.log"
$shots = "$ws\reports\walk_run"
$out   = "$shots\campaign_probe.txt"
$py    = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CCam {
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

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
# chain.cfg 里 9 号键原本是迷宫图的 setpos（会把人在城市图里传到 (2432,-200,260)），
# 这里先整份备份、再追加一行 bind 9 = screenshot 覆盖它（cfg 逐行执行，后者生效）。
$cfg = "$gdir\left4dead2\cfg\chain.cfg"
Copy-Item -LiteralPath $cfg -Destination "$cfg.probe.bak" -Force
Add-Content -LiteralPath $cfg -Value 'bind 9 "screenshot"' -Encoding UTF8
"PROBE $Map $(Get-Date -Format o)" | Out-File $out -Encoding utf8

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
Start-Sleep -Seconds 8

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CCam]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 900 }

function Shot([string]$name) {
    [CCam]::Tap(0x39, 0x0A)
    Start-Sleep -Milliseconds 1600
    $tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($tga) {
        & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots $name)')" 2>&1 | Out-Null
        "shot $name <- $($tga.Name)" | Out-File $out -Append -Encoding utf8
    }
}

[CCam]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 800      # v = sv_cheats 1
[CCam]::Tap(0x50, 0x19); Start-Sleep -Milliseconds 900      # p = getpos
Shot ($Prefix + "_01_boot.png")
Start-Sleep -Seconds 1

"--- console 关键行 ---" | Out-File $out -Append -Encoding utf8
if (Test-Path $log) {
    Get-Content -LiteralPath $log -Encoding utf8 |
        Select-String -Pattern 'Map: |setpos|Error|error|leaked|WARNING|Invalid|missing' |
        Select-Object -First 30 | ForEach-Object { $_.Line } | Out-File $out -Append -Encoding utf8
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Copy-Item -LiteralPath "$cfg.probe.bak" -Destination $cfg -Force
"END" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
