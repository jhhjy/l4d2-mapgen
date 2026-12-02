# R116：island_c1 单机位原生截图（先点击窗口确认焦点，再按键，避免键发到豆包）。
# 只启动一个游戏实例；不切菜单、不抓桌面、不拍个人信息。
param(
  [Parameter(Mandatory=$true)][string]$Prefix,
  [Parameter(Mandatory=$true)][string]$Pos,
  [Parameter(Mandatory=$true)][string]$Ang,
  [string]$Map = 'island_c1'
)
$ErrorActionPreference = 'Stop'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$shotdir = Join-Path $game 'left4dead2\screenshots'
$reports = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$cfg = Join-Path $game 'left4dead2\cfg\r116_shot_bind.cfg'

Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class R116Shot {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint data, UIntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  public struct RECT { public int Left, Top, Right, Bottom; }
  public static List<IntPtr> Wins(uint target) {
    var L = new List<IntPtr>();
    EnumWindows((h,l) => { uint p; GetWindowThreadProcessId(h, out p); if(p==target && IsWindowVisible(h)) L.Add(h); return true; }, IntPtr.Zero);
    return L;
  }
  public static void Force(IntPtr h) {
    SetWindowPos(h, new IntPtr(-1), 0,0,0,0, 0x0001|0x0002|0x0040);
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    System.Threading.Thread.Sleep(350);
    SetWindowPos(h, new IntPtr(-2), 0,0,0,0, 0x0001|0x0002|0x0040);
  }
  public static void ClickCenter(IntPtr h) {
    RECT r; GetWindowRect(h, out r);
    int x=(r.Left+r.Right)/2, y=(r.Top+r.Bottom)/2;
    SetCursorPos(x,y); System.Threading.Thread.Sleep(200);
    mouse_event(0x0002,0,0,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80);
    mouse_event(0x0004,0,0,0,UIntPtr.Zero); System.Threading.Thread.Sleep(350);
  }
  public static void Tap(byte vk, byte sc) {
    keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(90);
    keybd_event(vk, sc, 2, UIntPtr.Zero); System.Threading.Thread.Sleep(160);
  }
}
"@

if (Get-Process -Name left4dead2 -ErrorAction SilentlyContinue) {
    throw '已有 left4dead2 进程，停止本轮启动'
}
# ASCII 无 BOM；Source 引擎不认带 BOM 的 cfg。
$cfgText = @"
echo R116_CFG_LOADED
r_drawdetailprops 0
r_drawparticles 0
bind 8 "sv_cheats 1;god;noclip;director_stop;echo R116_PREP"
bind 7 "setpos $Pos;setang $Ang;getpos;echo R116_CAM"
bind 9 "screenshot"
"@
[System.IO.File]::WriteAllText($cfg, $cfgText, [System.Text.Encoding]::ASCII)
Get-ChildItem -LiteralPath $shotdir -Filter '*.tga' -ErrorAction SilentlyContinue | Remove-Item -Force
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

$exe = Join-Path $game 'left4dead2.exe'
$p = Start-Process -FilePath $exe -WorkingDirectory $game -ArgumentList @(
    '-novid','-condebug','-windowed','-w','1280','-h','720','-noborder','-nopause',
    '+exec','r116_shot_bind.cfg','+map',$Map
) -PassThru
"STARTED_PID=$($p.Id) POS=$Pos ANG=$Ang"

$loaded = $false
for ($i=0; $i -lt 180; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-Path -LiteralPath $log) {
        $text = Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue
        if ($text -and $text.Contains("Map: $Map")) { $loaded=$true; "MAP_LINE_AT_$([math]::Round(($i+1)*0.5,1))s"; break }
    }
    if ($p.HasExited) { "GAME_EXITED_EARLY code=$($p.ExitCode)"; break }
}
if (-not $loaded) {
    "MAP_LINE_WAIT_FAIL"
    Copy-Item -LiteralPath $log -Destination (Join-Path $reports ($Prefix + '_console.log')) -Force -ErrorAction SilentlyContinue
    Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    exit 4
}

Start-Sleep -Seconds 3
$proc = Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { "GAME_PROCESS_GONE"; exit 4 }
$wins = [R116Shot]::Wins([uint32]$proc.Id)
if ($wins.Count -eq 0) { "NO_VISIBLE_WINDOW"; Get-Process -Name left4dead2 | Stop-Process -Force; exit 4 }
$h = $wins[0]
[R116Shot]::Force($h)
[R116Shot]::ClickCenter($h)
# 点击后给引擎 2 秒恢复输入状态；太快发送仍可能被忽略。
Start-Sleep -Seconds 2
$fg = [R116Shot]::GetForegroundWindow()
"FOREGROUND=$fg GAME_WINDOW=$h"
if ($fg -ne $h) {
    "FOCUS_FAIL"
    Copy-Item -LiteralPath $log -Destination (Join-Path $reports ($Prefix + '_console.log')) -Force
    Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    exit 6
}
# 点击后的第一个按键会被引擎吞掉；先按无绑定的 0 唤醒输入，再按 8。
[R116Shot]::Tap(0x30, 0x0B)   # 0: 唤醒输入，不触发任何绑定
Start-Sleep -Milliseconds 300
[R116Shot]::Tap(0x38, 0x09)
Start-Sleep -Milliseconds 1200
[R116Shot]::Tap(0x37, 0x08)
Start-Sleep -Seconds 2
[R116Shot]::Tap(0x39, 0x0A)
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
foreach ($pat in @("Map: $Map",'R116_CAM','R116_PREP','R116_CFG_LOADED','This map is not final','missing stringtable dictionary','Error reading material','Material not found','No Steam logon','Leak','ERROR')) {
    "$pat=$(([regex]::Matches($text, [regex]::Escape($pat))).Count)"
}
Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath $out) {
    $i = Get-Item -LiteralPath $out
    $h = (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash
    "PNG_BYTES=$($i.Length) PNG_SHA=$h"
    Get-Item -LiteralPath $out | Select-Object FullName,Length
}