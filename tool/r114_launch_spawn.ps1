# R114：启动 metro_c3 出生点，进图 30 秒后按键 9 触发游戏原生 screenshot。
# 原生 TGA 不带 Steam 叠加层，也不依赖 setpos/传送；只关闭本轮游戏进程。
param(
  [Parameter(Mandatory=$true)][string]$Prefix
)
$ErrorActionPreference = 'Stop'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shotdir = Join-Path $game 'left4dead2\screenshots'
$reports = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$bindcfg = Join-Path $game 'left4dead2\cfg\r114_shot.cfg'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R114Shot {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool c);
  public static void Tap(byte vk, byte sc) { keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk, sc, 2, UIntPtr.Zero); System.Threading.Thread.Sleep(120); }
  public static void Force(IntPtr h) {
    IntPtr fg = GetForegroundWindow(); uint p1 = 0; uint p2 = 0;
    uint tf = GetWindowThreadProcessId(fg, out p1);
    uint tt = GetWindowThreadProcessId(h, out p2);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
}
"@

if (Get-Process -Name left4dead2 -ErrorAction SilentlyContinue) {
    throw '已有 left4dead2 进程，停止本轮启动'
}
# 纯 ASCII，避免中文注释被引擎逐词解析。
@'
bind 9 "screenshot"
'@ | Set-Content -LiteralPath $bindcfg -Encoding ASCII
Get-ChildItem -LiteralPath $shotdir -Filter '*.tga' -ErrorAction SilentlyContinue | Remove-Item -Force
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

$exe = Join-Path $game 'left4dead2.exe'
$p = Start-Process -FilePath $exe -WorkingDirectory $game -ArgumentList @(
    '-novid','-condebug','-windowed','-w','1280','-h','720','-noborder','-nopause',
    '+exec','r114_shot.cfg','+map','metro_c3'
) -PassThru
"STARTED_PID=$($p.Id)"

$loaded = $false
for ($i = 0; $i -lt 180; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-Path -LiteralPath $log) {
        $text = Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue
        if ($text -and $text.Contains('Map: metro_c3')) {
            $loaded = $true
            "MAP_LINE_AT_$([math]::Round(($i + 1) * 0.5, 1))s"
            break
        }
    }
    if ($p.HasExited) {
        "GAME_EXITED_EARLY code=$($p.ExitCode)"
        break
    }
}
if (-not $loaded) { "MAP_LINE_WAIT_FAIL"; exit 4 }

# 地图行早于玩家生成；等 30 秒让 HUD/队友/光照稳定。
Start-Sleep -Seconds 30
$proc = Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { "GAME_PROCESS_GONE"; exit 4 }
[R114Shot]::Force($proc.MainWindowHandle)
Start-Sleep -Milliseconds 800
[R114Shot]::Tap(0x39, 0x0A)   # 9: screenshot
Start-Sleep -Seconds 3

$tga = Get-ChildItem -LiteralPath $shotdir -Filter '*.tga' -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $tga) {
    "NO_TGA"
    Copy-Item -LiteralPath $log -Destination (Join-Path $reports ($Prefix + '_console.log')) -Force
    Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    exit 5
}
$out = Join-Path $reports ($Prefix + '.png')
& $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$out')"
"CONVERT_EXIT=$LASTEXITCODE"
"TGA=$($tga.Name) BYTES=$($tga.Length)"

Copy-Item -LiteralPath $log -Destination (Join-Path $reports ($Prefix + '_console.log')) -Force
$text = Get-Content -LiteralPath $log -Raw
foreach ($pat in @('Map: metro_c3','This map is not final','missing stringtable dictionary','Invalid counterterrorist spawnpoint','Error reading material','Material not found','No Steam logon','Leak','ERROR')) {
    "$pat=$(([regex]::Matches($text, [regex]::Escape($pat))).Count)"
}

Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Get-Item -LiteralPath $out | Select-Object FullName,Length
