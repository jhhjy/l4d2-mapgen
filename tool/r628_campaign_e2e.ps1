# =============================================================================
# run_campaign_r628.ps1 —— R628 发布包三图战役实测（从真实 VPK 安装进 addons）
# -----------------------------------------------------------------------------
# 目的：把 _r628_pack\<type>\<type>_r628_campaign.vpk 原样复制进游戏 addons，
#       用 +map 启动 c1，再以 changelevel 依次进入 c2/c3；全程桌面抓屏留证。
# 约束：单游戏实例；不调用游戏内 screenshot；不永久删除文件；开场前必须通过
#       console.log 尾部致命错预检；结束时把临时 cfg/addon/console 移入归档。
# 用法：pwsh -File _r628_work\run_campaign_r628.ps1 -Type metro
# =============================================================================
param(
    # 六类之一的发布包类型（本轮用 metro 验证 R628 重建 BSP，也可单独跑 bridge）
    [Parameter(Mandatory = $true)][string]$Type,
    # 可选：通过 Steam 客户端 -applaunch 550 启动，验证正常 Steam 票据能否避免切关重验被踢
    [switch]$LaunchViaSteam
)
$ErrorActionPreference = 'Stop'
$gd = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$exe = Join-Path $gd 'left4dead2.exe'
$mapsDir = Join-Path $gd 'left4dead2\maps'
$addonsDir = Join-Path $gd 'left4dead2\addons'
$gcfg = Join-Path $gd 'left4dead2\cfg'
$conlog = Join-Path $gd 'left4dead2\console.log'
$work = 'D:\L4D2_Work\_r628_work'
$outDir = Join-Path $work ("campaign\" + $Type)
$archDir = Join-Path $outDir 'archive'
$logFile = Join-Path $outDir 'campaign_run.log'
$prog = Join-Path $outDir 'campaign_progress.log'
New-Item -ItemType Directory -Force -Path $outDir, $archDir | Out-Null
# 旧一轮运行日志先归档再开新日志，避免重跑覆盖历史失败证据
$initStamp = Get-Date -Format 'yyyyMMdd_HHmmss'
foreach ($lf in @($logFile, $prog)) {
    if (Test-Path -LiteralPath $lf) { Move-Item -LiteralPath $lf -Destination (Join-Path $archDir ("${initStamp}_" + [IO.Path]::GetFileName($lf))) -Force }
}
Set-Content -LiteralPath $logFile -Value '' -Encoding UTF8
Set-Content -LiteralPath $prog -Value '' -Encoding UTF8

function Log([string]$s) {
    # 同时写进度日志与运行日志，便于收尾统计
    $line = ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss'), $s)
    Add-Content -LiteralPath $prog -Value $line -Encoding UTF8
    Add-Content -LiteralPath $logFile -Value $line -Encoding UTF8
    Write-Output $s
}

Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class RCampKB {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint type);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    public struct RECT { public int L, T, R, B; }
    public static void ForceFocus(IntPtr h) {
        uint fgPid; uint fgTid = GetWindowThreadProcessId(GetForegroundWindow(), out fgPid);
        uint myTid = GetCurrentThreadId();
        AttachThreadInput(myTid, fgTid, true); ShowWindow(h, 9); SwitchToThisWindow(h, true);
        BringWindowToTop(h); SetForegroundWindow(h); SetFocus(h); AttachThreadInput(myTid, fgTid, false);
    }
    public static void ClickCenter(IntPtr h) {
        RECT r; if (!GetWindowRect(h, out r)) return;
        SetCursorPos((r.L + r.R) / 2, (r.T + r.B) / 2);
        mouse_event(2, 0, 0, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(80);
        mouse_event(4, 0, 0, 0, UIntPtr.Zero);
    }
    public static void MouseMove(int dx, int dy) {
        // 只发送鼠标相对位移，不按键开火，用于把载入时被拉低的视角抬回平视
        mouse_event(1, dx, dy, 0, UIntPtr.Zero);
    }
}
'@
[void][RCampKB]::SetProcessDPIAware()

function Get-Game { Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1 }
function Focus-Game {
    # 保持游戏在桌面前台，避免切关后失焦导致 F9/F10 未送达
    $gp = Get-Game
    if (-not $gp) { return $false }
    $h = $gp.MainWindowHandle
    if ($h -eq [IntPtr]::Zero) { return $false }
    if ([RCampKB]::GetForegroundWindow() -eq $h) { return $true }
    [RCampKB]::ForceFocus($h); Start-Sleep -Milliseconds 120
    return ([RCampKB]::GetForegroundWindow() -eq $h)
}
function Send-Key([byte]$vk) {
    [void](Focus-Game)
    $sc = [byte][RCampKB]::MapVirtualKey($vk, 0)
    [RCampKB]::keybd_event($vk, $sc, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 90
    [RCampKB]::keybd_event($vk, $sc, 2, [UIntPtr]::Zero); Start-Sleep -Milliseconds 130
}
function Get-AllText {
    # 共享读模式打开 console.log，允许游戏同时写入
    if (-not (Test-Path -LiteralPath $conlog)) { return '' }
    $fs = [System.IO.File]::Open($conlog, 'Open', 'Read', 'ReadWrite')
    try { $sr = New-Object System.IO.StreamReader($fs); $all = $sr.ReadToEnd() } finally { $fs.Close() }
    return $all
}
function Shot([string]$name) {
    # 桌面整屏抓屏并等比缩到 1920 宽，与 R613 功能实测同口径
    [void](Focus-Game); Start-Sleep -Milliseconds 300
    $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $full = New-Object System.Drawing.Bitmap $b.Width, $b.Height
    $g = [System.Drawing.Graphics]::FromImage($full)
    $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
    $g.Dispose()
    $w = 1920; $h = [int]([Math]::Round($b.Height * ($w / [double]$b.Width)))
    $sc = New-Object System.Drawing.Bitmap $w, $h
    $g2 = [System.Drawing.Graphics]::FromImage($sc)
    $g2.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g2.DrawImage($full, 0, 0, $w, $h)
    $g2.Dispose(); $full.Dispose()
    $jpg = Join-Path $outDir ($name + '.jpg')
    $codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' } | Select-Object -First 1
    $enc = New-Object System.Drawing.Imaging.EncoderParameters 1
    $enc.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality, [long]92)
    $sc.Save($jpg, $codec, $enc); $enc.Dispose(); $sc.Dispose()
    Log ("SHOT_OK $name bytes=" + (Get-Item -LiteralPath $jpg).Length)
}
function Wait-Map([string]$map, [int]$timeoutSec, [int]$minTickCount = 0, [int]$minReceiveCount = 1) {
    # 等到 console.log 出现目标地图标记与客户端接收更新标记。
    # 初次进图必须额外等 NextBot tickrate（minTickCount=1）；changelevel 换关不会重打
    # NextBot tickrate 行，因此改用“Receiving uncompressed update from server”计数+1
    # 作为客户端已进入新图的完成标志，并排除 LAN 模式下无害的 STEAMAUTH 警告误判。
    $t0 = Get-Date
    $seenGame = $false
    while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
        if (-not (Get-Game)) {
            if ($seenGame -or ((Get-Date) - $t0).TotalSeconds -gt 40) { return $false }
            Start-Sleep -Milliseconds 500
            continue
        }
        $seenGame = $true
        [void](Focus-Game)
        $txt = Get-AllText
        $hostNew = $txt.Contains("Host_NewGame on map $map")
        $mapLine = [regex]::IsMatch($txt, ('(?m)^Map: ' + [regex]::Escape($map) + '\s*$'))
        $tickCount = [regex]::Matches($txt, 'NextBot tickrate changed').Count
        $recvCount = [regex]::Matches($txt, 'Receiving uncompressed update from server').Count
        if (($hostNew -or $mapLine) -and $tickCount -ge $minTickCount -and $recvCount -ge $minReceiveCount) {
            # 最后一条目标地图标记之后若真的出现 No Steam logon 掉线则判失败；仅警告不算
            $after = $txt.Substring($txt.LastIndexOf("Map: $map"))
            if ($after -match 'Dropped .*\(No Steam logon\)' -or $after -match 'Disconnect: No Steam logon') { return $false }
            return $true
        }
        Start-Sleep -Milliseconds 300
    }
    return $false
}
function Wait-MainMenu([int]$timeoutSec) {
    # 等待游戏进入主菜单（-condebug 日志出现主菜单 Bink 背景动画），
    # 以便在主菜单阶段先执行 sv_lan 1 再 map，规避监听服初始化后才设值的竞态。
    $t0 = Get-Date
    $seenGame = $false
    while (((Get-Date) - $t0).TotalSeconds -lt $timeoutSec) {
        if (-not (Get-Game)) {
            if ($seenGame -or ((Get-Date) - $t0).TotalSeconds -gt 40) { return $false }
            Start-Sleep -Milliseconds 500
            continue
        }
        $seenGame = $true
        [void](Focus-Game)
        $txt = Get-AllText
        if ($txt -match 'BinkOpen\(.*l4d2_background\d+\.bik') { Start-Sleep -Seconds 3; return $true }
        Start-Sleep -Milliseconds 400
    }
    return $false
}
function Cleanup-Temp([int]$exitCode) {
    # 收尾或失败中止都统一把临时游戏进程、夹具 cfg、addon VPK、console 移入归档
    (Get-Game) | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    $cfgPath = Join-Path $gcfg $cfgName
    if (Test-Path -LiteralPath $cfgPath) { Move-Item -LiteralPath $cfgPath -Destination (Join-Path $archDir ('tmp_' + (Get-Date -Format 'HHmmss') + '_' + $cfgName)) -Force }
    if (Test-Path -LiteralPath $dstVpk) { Move-Item -LiteralPath $dstVpk -Destination (Join-Path $archDir ('tmp_' + (Get-Date -Format 'HHmmss') + '_' + $base + '.vpk')) -Force }
    if (Test-Path -LiteralPath $conlog) { Move-Item -LiteralPath $conlog -Destination (Join-Path $archDir ('console_after_' + $Type + '_' + (Get-Date -Format 'HHmmss') + '.log')) -Force }
    Log 'ARCHIVE_CLEANUP_DONE'
    exit $exitCode
}

$base = "${Type}_r628_campaign"
$vpkSrc = "D:\L4D2_Work\_r628_pack\$Type\$base.vpk"
if (-not (Test-Path -LiteralPath $vpkSrc)) { throw "缺少发布 VPK：$vpkSrc" }
$maps = @("${Type}_c1", "${Type}_c2", "${Type}_c3")
Log ("CAMPAIGN_START type=$Type vpk=$vpkSrc bytes=" + (Get-Item -LiteralPath $vpkSrc).Length)

# 1) 启动前 console.log 尾部致命错预检；不通过直接拒绝启动
if (Test-Path -LiteralPath $conlog) {
    $tail = Get-Content -LiteralPath $conlog -Tail 50 -ErrorAction SilentlyContinue
    $bad = @($tail | Where-Object { $_ -match 'FATAL|Executing command failed|Error reading map|Unable to load map|Host_Error' })
    if ($bad.Count -gt 0) {
        Log ('CONSOLE_PRECHECK_FAIL bad=' + $bad.Count)
        foreach ($bl in $bad) { Log ("  BAD: $bl") }
        exit 3
    }
    Log 'CONSOLE_PRECHECK_OK fatal_like=0'
    Move-Item -LiteralPath $conlog -Destination (Join-Path $archDir ('console_pre_' + (Get-Date -Format 'HHmmss') + '.log')) -Force
} else {
    Log 'CONSOLE_PRECHECK_OK no_previous_log'
}

# 2) 清理残留游戏实例，保证单实例
$stale = Get-Game
if ($stale) { $stale | Stop-Process -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 3 }

# 3) 游戏 maps 里旧松散同名文件先移入归档，确保加载只能来自 VPK
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$loose = Get-ChildItem -LiteralPath $mapsDir -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "^${Type}_c[123]\." }
foreach ($f in $loose) { Move-Item -LiteralPath $f.FullName -Destination (Join-Path $archDir ("${stamp}_" + $f.Name)) -Force }
Log ("ARCHIVED_LOOSE_MAPS=" + @($loose).Count)

# 4) 同名旧 addon 归档后安装本次发布 VPK
$dstVpk = Join-Path $addonsDir ("$base.vpk")
if (Test-Path -LiteralPath $dstVpk) { Move-Item -LiteralPath $dstVpk -Destination (Join-Path $archDir ("${stamp}_old_" + $base + '.vpk')) -Force }
Copy-Item -LiteralPath $vpkSrc -Destination $dstVpk -Force
$srcHash = (Get-FileHash -LiteralPath $vpkSrc -Algorithm SHA256).Hash
$dstHash = (Get-FileHash -LiteralPath $dstVpk -Algorithm SHA256).Hash
Log ("ADDON_INSTALLED sha_match=" + ($srcHash -eq $dstHash) + " bytes=" + (Get-Item -LiteralPath $dstVpk).Length)
if ($srcHash -ne $dstHash) { throw 'addons 内 VPK 哈希与发布包不一致' }

# 5) 写临时夹具 cfg：F8 停止导演/无敌；F9/F10 切下一章（仅按键，不调用游戏内截图）
$cfgName = 'r628_campaign_test.cfg'
$cfgText = @(
    '// R628 三图战役实测临时夹具（ASCII，无游戏内 screenshot 命令）',
    'z_common_limit 0',
    'sv_infinite_ammo 1',
    # F7 在图内显式打开 LAN 模式并回显 cvar 值，确保切关时不走 Steam 票据重验
    'bind "f7" "sv_lan 1; echo R628_SVLAN_SET; sv_lan; status"',
    # F11 用于主菜单阶段：先 sv_lan 1 再 map c1，按论坛实证只有进图前设置才最稳
    ('bind "f11" "sv_lan 1; echo R628_MM_SVLAN; map ' + $maps[0] + '"'),
    'bind "f8" "z_common_limit 0; director_stop; god; sv_infinite_ammo 1; cl_drawhud 1"',
    ('bind "f9" "changelevel ' + $maps[1] + '"'),
    ('bind "f10" "changelevel ' + $maps[2] + '"')
) -join "`r`n"
Set-Content -LiteralPath (Join-Path $gcfg $cfgName) -Value $cfgText -Encoding ASCII
Log 'CFG_READY'

# 6) 启动 c1 并等待载入
$t0 = Get-Date
$gameArgs = @(
    # 仅 -condebug 写日志；不传 -console（会展开控制台遮住画面）、不传 -insecure 或 +sv_lan
    # 启动参数（两者都会触发 VAC 禁用警告框，遮住实拍）；切关防掉线仅由主菜单 F11 先
    # 执行 sv_lan 1 再 map c1 完成，此时不会弹这个启动警告框。
    '-condebug', '-novid', '+sv_cheats', '1', '+cl_drawhud', '1',
    '+exec', 'r628_campaign_test')
if ($LaunchViaSteam) {
    # 通过已登录的 Steam 客户端启动游戏，等价于库中点击开始，带正常 Steam app 上下文
    $steamExe = 'C:\Program Files (x86)\Steam\Steam.exe'
    Log ('LAUNCH_VIA_STEAM=' + (Test-Path -LiteralPath $steamExe))
    $proc = Start-Process -FilePath $steamExe -ArgumentList (@('-applaunch', '550') + $gameArgs) -PassThru
} else {
    Log 'LAUNCH_VIA_DIRECT_EXE'
    $proc = Start-Process -FilePath $exe -WorkingDirectory $gd -PassThru -ArgumentList $gameArgs
}
# 先等主菜单出现，再发送 F11 让 cfg 的绑定在服务器创建前执行 sv_lan 1 并 map c1
$mmOk = Wait-MainMenu 60
Log ("MAINMENU_READY=$mmOk")
if ($mmOk) { Send-Key 0x7A; Start-Sleep -Milliseconds 500 }  # F11=0x7A
$ready = Wait-Map $maps[0] 150 1 1
Log ("READY_CH1=$ready after={0:N1}s" -f ((Get-Date) - $t0).TotalSeconds)
if (-not $ready) {
    if (Test-Path -LiteralPath $conlog) { Get-Content -LiteralPath $conlog -Tail 30 | ForEach-Object { Log ("TAIL: $_") } }
    Log 'ABORT_CH1_NOT_READY'
    Cleanup-Temp 2
}
# 图内再用 F7 执行一次 sv_lan 1（仅启动参数可能被 listen server 初始化覆盖）
Send-Key 0x76
Start-Sleep -Milliseconds 800

$stageResults = @()
for ($i = 0; $i -lt 3; $i++) {
    $map = $maps[$i]
    if ($i -gt 0) {
        # 上一章已停稳，发送切关键并等待目标地图载入
        $keyCode = if ($i -eq 1) { 0x78 } else { 0x79 }  # F9=0x78, F10=0x79
        $preTxt = Get-AllText
        $recvBefore = [regex]::Matches($preTxt, 'Receiving uncompressed update from server').Count
        Send-Key $keyCode
        Log ("CHANGELEVEL_SENT from=" + $maps[$i - 1] + " to=$map recv_before=$recvBefore")
        $ok = Wait-Map $map 120 0 ($recvBefore + 1)
        Log ("READY_CH" + ($i + 1) + "=$ok")
        if (-not $ok) {
            if (Test-Path -LiteralPath $conlog) { Get-Content -LiteralPath $conlog -Tail 30 | ForEach-Object { Log ("TAIL: $_") } }
            Log ("ABORT_CH" + ($i + 1) + "_NOT_READY")
            Cleanup-Temp 4
        }
    }
    # 等场景稳定：先按 Enter 关闭 sv_lan 触发的“-insecure”启动警告框（否则遮挡画面并吃鼠标），
    # 焦点回游戏后按 F8 停导演/停止刷尸，避免实拍被尸潮遮住出生视角。
    $gp = Get-Game
    if ($gp) {
        [void](Focus-Game)
        # 第一次 Enter 关闭 -insecure/sv_lan 警告框；失焦自动暂停时第二次 Enter 选“返回游戏”
        Send-Key 0x0D; Start-Sleep -Milliseconds 450
        Send-Key 0x0D; Start-Sleep -Milliseconds 450
        # 载入聚焦时系统指针归中会把相机拉向地面，先相对上抬一段找回平视视角
        [RCampKB]::MouseMove(0, -160); Start-Sleep -Milliseconds 250
        [RCampKB]::MouseMove(0, -80); Start-Sleep -Milliseconds 250
    }
    Send-Key 0x77  # F8
    Start-Sleep -Milliseconds 1200
    Start-Sleep -Seconds 5
    Shot ("ch" + ($i + 1) + "_" + $map)
    $stageResults += ("$map=READY")
}

# 7) 读完整 console.log 做致命错终检并记录载入证据
Start-Sleep -Milliseconds 800
$allText = Get-AllText
$fatal = @([regex]::Matches($allText, '(?m)^.*(?:FATAL|Executing command failed|Error reading map|Unable to load map|Host_Error).*$') | ForEach-Object { $_.Value.Trim() } | Select-Object -Unique)
$hostNew = @([regex]::Matches($allText, 'Host_NewGame on map \S+') | ForEach-Object { $_.Value } | Select-Object -Unique)
foreach ($hn in $hostNew) { Log ("CONSOLE_EVIDENCE $hn") }
Log ("CONSOLE_FINAL_FATAL_LIKE=" + $fatal.Count)
foreach ($fl in $fatal) { Log ("  FATAL_LIKE: $fl") }

# 8) 收尾：杀游戏，临时 cfg/VPK/console 全部移入归档，不永久删除
$shots = @(Get-ChildItem -LiteralPath $outDir -Filter '*.jpg' -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^ch[123]_' })
Log ("SHOTS_JPG=" + $shots.Count + " " + (($shots | ForEach-Object { $_.Name }) -join ','))
if ($fatal.Count -gt 0 -or $shots.Count -lt 3) { Log 'CAMPAIGN_FAIL'; Cleanup-Temp 5 }
Log 'CAMPAIGN_PASS'
Cleanup-Temp 0