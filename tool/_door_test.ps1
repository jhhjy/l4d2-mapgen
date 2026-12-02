# 终点安全门 + 收尾实测（v4：改用游戏内 screenshot 抓帧，能拍到 HUD / game_text）
param([switch]$NoPointCmd)

$ErrorActionPreference = 'Continue'
$ws    = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = "$gdir\left4dead2\console.log"
$cfg   = "$gdir\left4dead2\cfg\chain.cfg"
$shots = "$ws\reports\walk_run"
$out   = "$shots\door_test.txt"
$py    = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;using System.Runtime.InteropServices;
public class CDoor {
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
  public static bool IsFg(IntPtr h){ return GetForegroundWindow() == h; }
  public static void Tap(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void Down(byte vk, byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk, byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

$scr = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds

function Cap([string]$name) {
    try {
        $src = New-Object System.Drawing.Bitmap $scr.Width,$scr.Height
        $gs  = [System.Drawing.Graphics]::FromImage($src)
        $gs.CopyFromScreen($scr.X, $scr.Y, 0, 0, [System.Drawing.Size]::new($scr.Width,$scr.Height))
        $dst = New-Object System.Drawing.Bitmap 1280,720
        $gd  = [System.Drawing.Graphics]::FromImage($dst)
        $gd.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $gd.DrawImage($src, 0, 0, 1280, 720)
        $dst.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
        $gs.Dispose(); $src.Dispose(); $gd.Dispose(); $dst.Dispose()
    } catch { "cap_fail $name $($_.Exception.Message)" | Out-File $out -Append -Encoding utf8 }
}

# 【11-20 修正 24】桌面 GDI 截图拍不到 VGUI 层（实测：游戏里血条/弹药都在，桌面上全是空的），
# 所以改成让游戏自己 screenshot 出 TGA（2560×1440 原帧，含 HUD 和 game_text），再转 PNG。
function Shot([string]$name) {
    $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p) { [CDoor]::ForceForeground($p.MainWindowHandle); Start-Sleep -Milliseconds 500 }
    [CDoor]::Tap(0x39, 0x0A)          # 9 = screenshot（临时绑定）
    Start-Sleep -Milliseconds 1400
    $tga = Get-ChildItem -Path "$gdir\left4dead2\screenshots" -Filter *.tga -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($tga) {
        & $py -c "from PIL import Image; im=Image.open(r'$($tga.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$(Join-Path $shots $name)')" 2>&1 | Out-Null
        "shot $name <- $($tga.Name) $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
    } else {
        "shot_fail $name no tga $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
    }
}

# 临时按键：1 = 发电机排前；2 = 关掉僵尸刷新；4 = 门前；9 = 截图。测完统一删掉
$ourBinds = @(
    'bind 1 "setpos 2150 4660 62;setang 6 270 0"',
    'bind 2 "z_common_limit 0;director_stop"',
    'bind 4 "setpos 2432 4700 62;setang 0 90 0"',
    'bind 3 "setpos 2432 4780 62;setang 0 90 0"',
    'bind 9 "screenshot"'
)
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch 'TEMP-TEST' -and $ourBinds -notcontains $_.Trim() }
$txt += '// TEMP-TEST 门测试用临时按键，测完删除'
$txt += $ourBinds
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"DOOR TEST v4 $(Get-Date -Format o)  screen=$($scr.Width)x$($scr.Height)" | Out-File $out -Encoding utf8

$launchArgs = @('-applaunch','550','-game','left4dead2','-novid','+map','maze_alone','coop')
if (-not $NoPointCmd) { $launchArgs = @('-applaunch','550','-game','left4dead2','-allow_point_servercommand','always','-novid','+map','maze_alone','coop') }
Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList $launchArgs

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
if ($p) {
    [CDoor]::ForceForeground($p.MainWindowHandle)
    Start-Sleep -Milliseconds 800
    "foreground=$([CDoor]::IsFg($p.MainWindowHandle)) handle=$($p.MainWindowHandle)" | Out-File $out -Append -Encoding utf8
}

[CDoor]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 900   # v = sv_cheats 1
[CDoor]::Tap(0x42, 0x30); Start-Sleep -Milliseconds 700   # b = god
# 【11-20 修正 35】先关僵尸刷新：上一次测到玩家在安全屋里被一大群小僵尸顶住，
# 3.2 秒只挪了 222 单位（正常 200+/秒），根本没走到触发区，白白误判"通关失败"。
# 键 2 = z_common_limit 0 + director_stop，只影响这一局测试。
[CDoor]::Tap(0x32, 0x03); Start-Sleep -Milliseconds 800
Shot 'door_00_hint.png'                                    # 出生点目标提示（聊天栏版）

# 【11-20 修正 28】发电机指示灯：按之前红。先站到发电机排正前方取证，再去做门流程。
[CDoor]::Tap(0x31, 0x02); Start-Sleep -Milliseconds 1200  # 1 = setpos 2150 4300 62
Shot 'gen_00_red.png'

[CDoor]::Tap(0x34, 0x05); Start-Sleep -Milliseconds 800   # 4 = setpos 2432 4700 62 + setang 0 90 0
[CDoor]::Tap(0x50, 0x19); Start-Sleep -Milliseconds 900   # p = getpos（校验按键有没有生效）
Shot 'door_01_closed.png'                                  # 门顶红灯 = 还没通电

[CDoor]::Tap(0x33, 0x04); Start-Sleep -Milliseconds 1200  # 3 = 站到门前触发区，看"门锁着"提示
Shot 'door_02_locked.png'

[CDoor]::Tap(0x47, 0x22); Start-Sleep -Milliseconds 1800  # g = 三台发电机各按一次
Shot 'door_03_gateopen.png'                                # 满电 → 红灭绿亮 + 门打开 + 聊天提示
[CDoor]::Tap(0x50, 0x19); Start-Sleep -Milliseconds 900

# 满电后回到发电机排，看三盏灯是否全绿
[CDoor]::Tap(0x31, 0x02); Start-Sleep -Milliseconds 1200
Shot 'gen_01_green.png'
[CDoor]::Tap(0x34, 0x05); Start-Sleep -Milliseconds 1200
Shot 'door_04_opendoor.png'

# 走到出口触发区（y ≥ 5084）。给 5.2 秒，留出被残余人潮挤慢的余量。
[CDoor]::Down(0x57, 0x11); Start-Sleep -Milliseconds 5200; [CDoor]::Up(0x57, 0x11)
Start-Sleep -Seconds 2
[CDoor]::Tap(0x50, 0x19); Start-Sleep -Milliseconds 900    # p = getpos，确认到底走到哪
Start-Sleep -Seconds 3
Shot 'door_05_after_walk.png'

# 通关之后：等 12 秒看是不是进了 credits，再等 12 秒看会不会自己回主菜单
Start-Sleep -Seconds 12
Shot 'door_06_credits.png'
Start-Sleep -Seconds 12
Shot 'door_07_after_credits.png'

if (Test-Path $log) {
    $text = [IO.File]::ReadAllText($log)
    "--- 关键行 ---" | Out-File $out -Append -Encoding utf8
    ($text -split "`r?`n" | Select-String -Pattern 'MAZE_GAS|MAZE_GATE|MAZE_EXIT|setpos|Map: |Host_Changelevel|landmark|credits') |
        ForEach-Object { $_.Line } | Out-File $out -Append -Encoding utf8
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
# 清掉临时按键（只按整行删除，绝不误伤 chain.cfg 里原有的 5/6/7 发电机单发键）
$txt2 = Get-Content -LiteralPath $cfg -Encoding UTF8 | Where-Object { $_ -notmatch 'TEMP-TEST' -and $ourBinds -notcontains $_.Trim() }
$txt2 -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
"END $(Get-Date -Format o)" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output

