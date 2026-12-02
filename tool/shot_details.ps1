# 单图定点实拍：为 11 图新增的纯视觉细节各拍 1~2 张。
# 用法示例：
#   pwsh tool/shot_details.ps1 -Map skyscraper_c2 -Prefix c2_details `
#        -Cam1 '2000 1250 540 -12 124' -Cam2 '2000 1250 540 -7 154'
# Cam 格式：x y z pitch yaw（setpos 的坐标 + setang 的俯仰/偏航）
param(
  [Parameter(Mandatory=$true)][string]$Map,
  [Parameter(Mandatory=$true)][string]$Prefix,
  [Parameter(Mandatory=$true)][string]$Cam1,
  [string]$Cam2 = '',
  [string]$ExtraCmd = ''
)
$ErrorActionPreference = 'Continue'
$ws    = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = "$gdir\left4dead2\console.log"
$cfg   = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$out   = "$shots\campaign_detail_view.txt"
$py    = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type @"
using System;using System.Runtime.InteropServices;
public class CDetailView {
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

function MakeBind([string]$tag, [string]$cam) {
  $parts = $cam.Trim() -split ' '
  if ($parts.Count -ne 5) { throw "Cam 格式必须是 'x y z pitch yaw'：$cam" }
  $x,$y,$z,$pitch,$yaw = $parts
  # 第一条开 cheats/god/noclip；后面不再 toggle，避免像旧脚本那样第 2 条变回步行摔死。
  $prefixCmd = if ($tag -eq '1') { 'sv_cheats 1;god;noclip;director_stop;' + $ExtraCmd } else { 'god;' }
  return "bind $tag `"$prefixCmd`setpos $x $y $z;setang $pitch $yaw 0;getpos`""
}

$binds = @((MakeBind '1' $Cam1))
if ($Cam2) { $binds += (MakeBind '2' $Cam2) }
$binds += 'bind 6 "r_drawviewmodel 0"'
$binds += 'bind 7 "r_drawviewmodel 0"'
$binds += 'bind 8 "getpos"'
$binds += 'bind 9 "screenshot"'

Copy-Item -LiteralPath $cfg -Destination "$cfg.detail.bak" -Force
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
# 清掉旧 bind 1~9，避免上一轮模式残留把按键绑到别的坐标。
$txt = $txt | Where-Object { $_ -notmatch '^\s*bind\s+[1-9]\s' -and $_ -notmatch 'TEMP-DETAIL-VIEW' }
$txt += '// TEMP-DETAIL-VIEW 11 图细节定点实拍'
$txt += $binds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"VIEW $Map prefix=$Prefix $(Get-Date -Format o) cam1=$Cam1 cam2=$Cam2" | Out-File $out -Encoding utf8 -Append

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'coop') | Out-Null

# 先等地图装载；再用键 8 的 getpos 回读确认命令真的进游戏。
$deadline = (Get-Date).AddSeconds(180)
$loaded = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 900
    if (Test-Path $log) {
        try { $t = [IO.File]::ReadAllText($log); if ($t -match ("Map[:\s]+" + [regex]::Escape($Map))) { $loaded = $true; break } } catch { }
    }
}
Start-Sleep -Seconds 6
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($p) { [CDetailView]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 1200 }
"loaded=$loaded" | Out-File $out -Encoding utf8 -Append
if (-not $loaded) {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Copy-Item -LiteralPath "$cfg.detail.bak" -Destination $cfg -Force
    throw "地图未装载：$Map"
}

$ready = $false
for ($i = 0; $i -lt 30 -and -not $ready; $i++) {
    [CDetailView]::Tap(0x38, 0x09)
    Start-Sleep -Milliseconds 1300
    try {
        $t = [IO.File]::ReadAllText($log)
        if ($t -match '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang') { $ready = $true }
    } catch { }
    if (-not $ready) { Start-Sleep -Milliseconds 2000 }
}
"ready=$ready" | Out-File $out -Encoding utf8 -Append

function GetLanding() {
    try {
        $t = [IO.File]::ReadAllText($log)
        $ms = [regex]::Matches($t, '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang (-?[\d.]+) (-?[\d.]+)')
        if ($ms.Count -gt 0) {
            $m = $ms[$ms.Count - 1]
            return "pos=($($m.Groups[1].Value),$($m.Groups[2].Value),$($m.Groups[3].Value)) ang=($($m.Groups[5].Value))"
        }
    } catch { }
    return "pos=?"
}

function Shot([string]$name) {
    # 截图前再强制隐藏武器视图，避免个别地图 spawn 后自动恢复第一人称武器。
    [CDetailView]::Tap(0x36, 0x07)
    Start-Sleep -Milliseconds 500
    [CDetailView]::Tap(0x39, 0x0A)
    Start-Sleep -Milliseconds 1700
    # 截图后再按 8 刷一次 getpos，避免读到上一张的落点。
    [CDetailView]::Tap(0x38, 0x09)
    Start-Sleep -Milliseconds 900
    $tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($tga) {
        & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots $name)')" 2>&1 | Out-Null
        "shot $name <- $($tga.Name)  $(GetLanding)" | Out-File $out -Encoding utf8 -Append
    } else {
        "shot $name 失败：没有 tga  $(GetLanding)" | Out-File $out -Encoding utf8 -Append
    }
}

[CDetailView]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 800  # v = sv_cheats 1
[CDetailView]::Tap(0x37, 0x08); Start-Sleep -Milliseconds 600  # 7 = r_drawviewmodel 0，隐藏武器视图
[CDetailView]::Tap(0x31, 0x02); Start-Sleep -Milliseconds 2300; Shot ($Prefix + "_a.png")
if ($Cam2) { [CDetailView]::Tap(0x32, 0x03); Start-Sleep -Milliseconds 2100; Shot ($Prefix + "_b.png") }

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath "$cfg.detail.bak" -Destination $cfg -Force
"END $Map" | Out-File $out -Encoding utf8 -Append
Get-Content -LiteralPath $out -Encoding utf8 | Select-Object -Last 12 | Write-Output
