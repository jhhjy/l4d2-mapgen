# 出生点实拍：验证农场图强制从路线起点出生后，玩家确实站在安全屋里、能看见门
# 用法：pwsh _spawn_wheat.ps1 -Map wheat_c1 -Prefix wheat51
param(
  [string]$Map = 'wheat_c1',
  [string]$Prefix = 'wheat51'
)
$ErrorActionPreference = 'Continue'
$ws    = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = "$gdir\left4dead2\console.log"
$cfg   = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$out   = "$shots\spawn_view.txt"
$py    = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class SpawnView {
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

# 【配置】只写两条 bind：1=getpos 探针，9=截图。chain.cfg 由 autoexec.cfg 在启动时 exec。
Copy-Item -LiteralPath $cfg -Destination "$cfg.view.bak" -Force -ErrorAction SilentlyContinue
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8 -ErrorAction SilentlyContinue
$txt = $txt | Where-Object { $_ -notmatch 'TEMP-SPAWN' -and $_ -notmatch '^bind 1 "' -and $_ -notmatch '^bind 9 "' }
$txt += '// TEMP-SPAWN 出生点实拍'
$txt += 'bind 1 "getpos"'
$txt += 'bind 9 "screenshot"'
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"SPAWN $Map $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'coop') | Out-Null

$deadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 900
    if (Test-Path $log) {
        try { $t = [IO.File]::ReadAllText($log); if ($t -match ("Map: " + $Map)) { break } } catch { }
    }
}
Start-Sleep -Seconds 10

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) {
    [SpawnView]::ForceForeground($p.MainWindowHandle)
    Start-Sleep -Milliseconds 1200
    # 探针最多 6 次，日志出现 setpos 才说明键盘进了游戏、玩家已生成
    $ready = $false
    for ($i = 0; $i -lt 6 -and -not $ready; $i++) {
        [SpawnView]::Tap(0x31, 0x02)
        Start-Sleep -Milliseconds 1200
        try { $t = [IO.File]::ReadAllText($log); if ($t -match '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang') { $ready = $true } } catch { }
        if (-not $ready) { Start-Sleep -Milliseconds 1800 }
    }
    "ready=$ready" | Out-File $out -Append -Encoding utf8

    [SpawnView]::Tap(0x39, 0x0A)   # 9 = screenshot
    Start-Sleep -Milliseconds 2000
    [SpawnView]::Tap(0x31, 0x02)   # 再探一次 getpos，取本张图的真实落点
    Start-Sleep -Milliseconds 900

    $tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($tga) {
        & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots ($Prefix + '_spawn.png'))')" 2>&1 | Out-Null
        $ms = [regex]::Matches(([IO.File]::ReadAllText($log)), '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang (-?[\d.]+) (-?[\d.]+)')
        $land = if ($ms.Count -gt 0) { "pos=($($ms[$ms.Count-1].Groups[1].Value),$($ms[$ms.Count-1].Groups[2].Value),$($ms[$ms.Count-1].Groups[3].Value))" } else { 'pos=?' }
        "shot $($Prefix)_spawn.png <- $($tga.Name) $land" | Out-File $out -Append -Encoding utf8
    } else {
        "shot 失败：没有 tga" | Out-File $out -Append -Encoding utf8
    }
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.view.bak" -Destination $cfg -Force -ErrorAction SilentlyContinue
"END" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
