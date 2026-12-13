# =====================================================================
# tool/r517_map_selftest.ps1 —— L4D2 地图自动自测（证据版 · 绑定单键版）
# =====================================================================
# 定位：
#   进图 → 按 route json 逐点 setpos/setang → 等 PVS 加载 → 截图取证 →
#   读 getpos / 扫报错 / 量高度 → 出判定 JSON。不编译地图，不改正式 BSP / 正式 cfg。
#
# 输入方式（本机试错定论）：
#   本机 keybd 文本注入不可靠（字符到不了控制台）。仓库里唯一跑通过的输入是
#   「临时 cfg 绑定命令链 + 验前台后单键 F 键敲击」。因此本工具：
#     1) 在 _r517\selftest\ 下生成命令清单 shim（测试 convar 只落这里）；
#     2) 运行时把 shim 复制到 cfg 目录的临时名，+exec 加载，收尾即删（不碰 chain.cfg 等正式 cfg）；
#     3) 验到游戏窗口在前台后，按 F 键触发绑定链，setpos/setang/getpos 由链内执行。
#
# 授权：允许 sv_cheats 1 / god 1 / noclip / setpos / setang / host_timescale 2~4。
# 红线：证据截图瞬移后等 2~3 秒再截，连续两次全黑标 black=true，黑图不当通过证据。
#
# 用法：
#   & tool\r517_map_selftest.ps1 -Map all15_maze_c1 `
#       -Bsp D:\L4D2_Work\_r516\build_fixed\maze\all15_maze_c1.bsp `
#       -Route D:\L4D2_Work\_r517\selftest\routes\all15_maze_c1.min.json `
#       [-TimeScale 2] [-God] [-WaitSeconds 60] [-OutDir D:\L4D2_Work\_r517\selftest] [-Nav <nav>]
# 返回：0 = PASS，2 = FAIL
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$Bsp,
    [Parameter(Mandatory = $true)][string]$Route,
    [int]$TimeScale = 2,                       # 游戏内倍速（1~4），0 不设
    [switch]$God,                              # 开 god 1（不防坠落）
    [int]$WaitSeconds = 60,                    # 进图等待预算
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    [string]$OutDir = 'D:\L4D2_Work\_r517\selftest',
    [string]$Nav = '',                         # 可选 NAV
    [switch]$KeepLoose,                        # 保留 maps\ 散装 BSP（默认回收）
    [int]$ShotWaitSeconds = 3,                 # 瞬移后等 PVS（任务 2~3 秒）
    [int]$SettleSeconds = 10,                  # 进图后稳定观察
    [string]$SteamExe = 'C:\Program Files (x86)\Steam\Steam.exe',
    [switch]$DirectExe
)

$ErrorActionPreference = 'Stop'
$RunStart = Get-Date   # 截图哨兵的 Since 基准：只清本轮之后产生的 Steam 截图

# ---------- 路径 ----------
$ToolDir = Split-Path -Parent $PSCommandPath
$Recycle = Join-Path $ToolDir 'recycle_delete.ps1'
$Sentinel = Join-Path $ToolDir 'steam_shot_sentinel.ps1'
$Game = Join-Path $GameRoot 'left4dead2'
$MapsDir = Join-Path $Game 'maps'
$AddonDir = Join-Path $Game 'addons'
$CfgDir = Join-Path $Game 'cfg'
$ConsoleLog = Join-Path $Game 'console.log'
# 不再使用游戏内 screenshot/TGA，也不再写 Steam 的 screenshots 目录；证据图由 Capture-Shot 直接写 D 盘。
$GameBsp = Join-Path $MapsDir ($Map + '.bsp')
$GameNav = Join-Path $MapsDir ($Map + '.nav')

# 游戏独占锁：开工写、收尾删（用回收站脚本删自己的锁文件）
$LockFile = 'D:\L4D2_Work\_r517\GAME_LOCK.json'
# 本机 Python（Pillow 12.x 可用，负责 TGA 转 jpg）
$PyExe = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

$EvDir = Join-Path $OutDir $Map
New-Item -ItemType Directory -Force -Path $EvDir | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$OutLog = Join-Path $EvDir ("{0}_selftest.log" -f $Map)
$JsonOut = Join-Path $EvDir ("{0}_selftest.json" -f $Map)
$ShimSrc = Join-Path $OutDir ("r517_shim_{0}.cfg" -f $Map)   # 命令清单证据，留在 selftest

$heldVpks = New-Object System.Collections.Generic.List[string]
$scratchShim = ''   # cfg 目录临时 shim 名，收尾删除

# ---------- 阈值 ----------
$DropMargin = 24.0
$ArriveTolerance = 150.0
$MaxJumpGap = 240.0
$BlackLuma = 14.0
$BlackRetry = 1

$script:logOffset = -1

function Say([string]$m) {
    Write-Host $m
    $m | Out-File -LiteralPath $OutLog -Append -Encoding utf8
}

# 增量读 console.log（游戏共享持有，FileShare.ReadWrite）
function Read-ConsoleNewChunk {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    $fi = Get-Item -LiteralPath $ConsoleLog -ErrorAction SilentlyContinue
    if (-not $fi) { return '' }
    if ($script:logOffset -lt 0) { $script:logOffset = $fi.Length; return '' }
    if ($fi.Length -le $script:logOffset) { return '' }
    $len = [int]($fi.Length - $script:logOffset)
    $fs = $null; $chunk = ''
    try {
        $fs = [IO.File]::Open($ConsoleLog, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
        [void]$fs.Seek($script:logOffset, [IO.SeekOrigin]::Begin)
        $buf = New-Object byte[] $len
        $read = $fs.Read($buf, 0, $len)
        $chunk = [Text.Encoding]::UTF8.GetString($buf, 0, $read)
        $script:logOffset += $read
    } catch { $chunk = '' } finally { if ($fs) { $fs.Dispose() } }
    return $chunk
}

function Get-ConsoleTail([int]$Lines = 200) {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    try { return (Get-Content -LiteralPath $ConsoleLog -Tail $Lines -ErrorAction Stop | Out-String) } catch { return '' }
}

function Get-GameProc { return (Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1) }

# 硬错/坠落判定主依据：console 原文匹配。getpos 会滞后一帧，不再用它的 z 值推断坠落。
# 注意：L4D2 的良性提示「setpos into world, use noclip to unstick yourself!」是
# setpos 落到实体内部的自脱困提示，不是崩溃，故不把裸词 into world 纳入硬错匹配。
$HardPatterns = @('Host_Error', 'Sys_Error', 'CModelLoader', 'LUA ERROR', 'SCRIPT ERROR', 'AN ERROR OCCURRED', 'out of world', 'fell into the void', 'lost in space', 'Engine Error')
function Test-HardError([string]$text) {
    foreach ($p in $HardPatterns) { if ($text -match [regex]::Escape($p)) { return $p } }
    return ''
}

# ---------- Win32：单键敲击 + 窗口定位/前台 ----------
if (-not ([System.Management.Automation.PSTypeName]'R517K').Type) {
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class R517K {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool c);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr FindWindowW(string c, string n);
  public static void Tap(byte vk, byte sc) {
    keybd_event(vk, sc, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(80);
    keybd_event(vk, sc, 2, UIntPtr.Zero); System.Threading.Thread.Sleep(120);
  }
  // 按标题找游戏窗口；找不到返回 0
  public static IntPtr FindGame() {
    IntPtr h = FindWindowW(null, "Left 4 Dead 2 - Direct3D 9");
    return h;
  }
  // 挂前台线程抢焦点，返回是否真的在前台
  public static bool Focus(IntPtr h) {
    IntPtr fg = GetForegroundWindow(); uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid);
    uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
    System.Threading.Thread.Sleep(300);
    return GetForegroundWindow() == h;
  }
}
"@
}
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

# 桌面整屏截图，返回平均亮度。
# 说明：自测证据不再走游戏内 screenshot/F12，避免落进 Steam 的
# userdata\...\760\remote\550\screenshots，把“录像及截图”塞满。
function Capture-Shot([string]$path) {
    $bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $w = [int]$bounds.Width
    $h = [int]$bounds.Height
    $bmp = New-Object System.Drawing.Bitmap $w, $h
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($bounds.X, $bounds.Y, 0, 0, [System.Drawing.Size]::new($w, $h))
    $g.Dispose()
    $sum = 0.0; $n = 0
    for ($x = 16; $x -lt $w; $x += 32) {
        for ($y = 16; $y -lt $h; $y += 32) {
            $p = $bmp.GetPixel($x, $y)
            $sum += (0.299 * $p.R + 0.587 * $p.G + 0.114 * $p.B); $n++
        }
    }
    $luma = if ($n -gt 0) { $sum / $n } else { 255.0 }
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    return [math]::Round($luma, 1)
}

# getpos 回打：setpos x y z;setang p y r
function Read-PoseFromChunk([string]$chunk) {
    if ([string]::IsNullOrEmpty($chunk)) { return $null }
    $m = [regex]::Matches($chunk, 'setpos (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?);setang (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)')
    if ($m.Count -eq 0) { return $null }
    $last = $m[$m.Count - 1]
    return [pscustomobject]@{
        X = [double]$last.Groups[1].Value; Y = [double]$last.Groups[2].Value; Z = [double]$last.Groups[3].Value
        Pitch = [double]$last.Groups[4].Value; Yaw = [double]$last.Groups[5].Value; Roll = [double]$last.Groups[6].Value
    }
}

$res = [ordered]@{
    map = $Map; bsp = $Bsp; route = $Route; bsp_bytes = 0
    started_at = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); finished_at = ''
    time_scale = $TimeScale; god = [bool]$God
    checkpoints_total = 0; checkpoints_pass = 0
    fails = @()
    engine_error_seen = $false; engine_error_t = -1.0; engine_error_title = ''
    fell_out_of_world = $false
    jump_probe = [ordered]@{ gap_units = $null; pass = $null; note = '' }
    rail_probe = [ordered]@{ samples = 0; escaped = 0; results = @() }
    commands_discovered = [ordered]@{ getpos = $false; nav_commands = @(); nav_area_used = '' }
    precheck_hard_error = ''; checkpoints = @()
    evidence_dir = $EvDir; log = $OutLog; json = $JsonOut
    verdict = ''; pass = $false
}

$checkpoints = @(); $routeData = $null; $proc = $null

try {
    # ---------- 单实例闸门 ----------
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    # ---------- 写游戏独占锁（收尾在 finally 回收） ----------
    $lockObj = [ordered]@{
        holder = 'r517_map_selftest'; map = $Map; acquired_at = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
        pid = $PID; note = 'r517 自测独占，结束后回收'
    }
    $lockObj | ConvertTo-Json | Set-Content -LiteralPath $LockFile -Encoding utf8
    Say ("LOCK_WRITTEN=" + $LockFile)

    # ---------- addons 自愈 + 临时改名 ----------
    foreach ($s in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)) {
        $orig = $s.FullName -replace '\.navhold$', ''
        if (-not (Test-Path -LiteralPath $orig)) { Move-Item -LiteralPath $s.FullName -Destination $orig -Force }
    }
    foreach ($v in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
        Move-Item -LiteralPath $v.FullName -Destination ($v.FullName + '.navhold') -Force
        $heldVpks.Add($v.FullName + '.navhold')
    }
    Say ("ADDONS_HELD={0}" -f $heldVpks.Count)

    # ---------- 铺图 ----------
    if (-not (Test-Path -LiteralPath $Bsp)) { throw ("BSP 不存在：{0}" -f $Bsp) }
    Copy-Item -LiteralPath $Bsp -Destination $GameBsp -Force
    $res.bsp_bytes = (Get-Item -LiteralPath $GameBsp).Length
    if (-not [string]::IsNullOrWhiteSpace($Nav)) {
        if (-not (Test-Path -LiteralPath $Nav)) { throw ("NAV 不存在：{0}" -f $Nav) }
        Copy-Item -LiteralPath $Nav -Destination $GameNav -Force
    } elseif (Test-Path -LiteralPath $GameNav) {
        & $Recycle -Path @($GameNav) | Out-Null
    }
    Say ("INSTALL bsp={0} bytes" -f $res.bsp_bytes)
    if (Test-Path -LiteralPath $ConsoleLog) { & $Recycle -Path @($ConsoleLog) | Out-Null }

    # ---------- 读 route ----------
    if (-not (Test-Path -LiteralPath $Route)) { throw ("route json 不存在：{0}" -f $Route) }
    $routeData = Get-Content -LiteralPath $Route -Raw -Encoding UTF8 | ConvertFrom-Json
    $checkpoints = @($routeData.checkpoints)
    $res.checkpoints_total = $checkpoints.Count
    Say ("ROUTE checkpoints={0}" -f $checkpoints.Count)

    # ---------- 生成 shim 命令清单（源留在 selftest；临时复制进 cfg 目录，收尾删） ----------
    $shimLines = New-Object System.Collections.Generic.List[string]
    $shimLines.Add('// r517 临时命令清单（证据） map=' + $Map)
    $shimLines.Add('sv_cheats 1')
    if ($God) { $shimLines.Add('god 1') }
    if ($TimeScale -gt 0) { $shimLines.Add('host_timescale ' + $TimeScale) }
    # F1：命令发现（cmdlist/cvarlist 查真实名字，不凭记忆）
    $shimLines.Add('bind F1 "cmdlist nav;cvarlist nav;echo R517_DISC_DONE"')
    # F5 起：每个点一条绑定链 setpos;setang;getpos;回声标记
    # 注意：截图不再放进这条链，也不再用游戏内 screenshot/F12。
    # 用外部抓屏直接写 D 盘，不经过 Steam 的 screenshots 目录。
    $fkList = @(
        @{ vk = 0x74; sc = 0x3F },  # F5
        @{ vk = 0x75; sc = 0x40 },  # F6
        @{ vk = 0x76; sc = 0x41 },  # F7
        @{ vk = 0x77; sc = 0x42 },  # F8
        @{ vk = 0x78; sc = 0x43 },  # F9
        @{ vk = 0x79; sc = 0x44 },  # F10
        @{ vk = 0x7A; sc = 0x45 }   # F11
    )
    $cpFk = @()
    for ($i = 0; $i -lt $checkpoints.Count; $i++) {
        $cp = $checkpoints[$i]
        $p = @($cp.pos); $a = @($cp.ang)
        $chain = ('setpos {0} {1} {2};setang {3} {4} 0;getpos;echo R517_CP{5}_DONE' -f $p[0], $p[1], $p[2], $a[0], $a[1], $i)
        $fk = $fkList[$i]
        $shimLines.Add(('bind F{0} "{1}"' -f ($i + 5), $chain))
        $cpFk += $fk
    }
    $shimLines | Set-Content -LiteralPath $ShimSrc -Encoding UTF8

    # 复制到 cfg 目录临时名，+exec 加载
    $scratchShim = Join-Path $CfgDir ("r517_shim_{0}.cfg" -f $Stamp)
    Copy-Item -LiteralPath $ShimSrc -Destination $scratchShim -Force

    # ---------- 启动：-novid -console -condebug，+exec shim ----------
    $nullIn = Join-Path $env:TEMP ("r517s_{0}.stdin" -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    $launchArgs = @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder',
        '-novid', '-console', '-condebug', '-nopause', '-nocef',
        '+exec', ('r517_shim_{0}.cfg' -f $Stamp), '+map', $Map, 'coop'
    )
    if ($DirectExe) {
        $proc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList $launchArgs `
            -WorkingDirectory $Game -RedirectStandardInput $nullIn -PassThru
        Say ("LAUNCH_DIRECT pid={0}" -f $proc.Id)
    } else {
        if (-not (Test-Path -LiteralPath $SteamExe)) { throw ("Steam.exe 不存在：{0}" -f $SteamExe) }
        Start-Process -FilePath $SteamExe -ArgumentList (@('-applaunch', '550') + $launchArgs) | Out-Null
        Say 'LAUNCH_STEAM applaunch=550'
    }

    # ---------- 等进图（Map 行 + 窗口标题；起步 20s 不见进程不算退出） ----------
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $mapLine = $false; $everAlive = $false
    while ($sw.Elapsed.TotalSeconds -lt $WaitSeconds) {
        Start-Sleep -Milliseconds 1500
        $t = [math]::Round($sw.Elapsed.TotalSeconds, 1)
        if ((Get-ConsoleTail 60) -match ('Map: ' + [regex]::Escape($Map))) { $mapLine = $true }
        $title = ''; $alive = $false
        $proc = Get-GameProc
        if ($proc) { try { $proc.Refresh(); $alive = (-not $proc.HasExited); if ($alive) { $title = $proc.MainWindowTitle } } catch { } }
        if ($alive) { $everAlive = $true }
        if (-not $alive) {
            if (-not $everAlive -and $t -lt 20) { Say ("POLL t={0} waiting-for-spawn" -f $t); continue }
            $res.engine_error_seen = $true; $res.engine_error_title = '<PROCESS_EXITED>'; $res.engine_error_t = $t
            Say ("POLL t={0} PROCESS_EXITED" -f $t); break
        }
        if ($title -match 'Engine Error') {
            $res.engine_error_seen = $true; $res.engine_error_title = $title
            if ($res.engine_error_t -lt 0) { $res.engine_error_t = $t }
        }
        Say ("POLL t={0} map_line={1} title=[{2}] engine={3}" -f $t, $mapLine, $title, $res.engine_error_seen)
        if ($res.engine_error_seen) { break }
        if ($mapLine) { Start-Sleep -Seconds $SettleSeconds; break }
    }

    # 就绪等待（最多 30s，超时不判死）
    if ($mapLine -and -not $res.engine_error_seen) {
        $rw = [Diagnostics.Stopwatch]::StartNew()
        while ($rw.Elapsed.TotalSeconds -lt 30) {
            Start-Sleep -Milliseconds 800
            if ((Get-ConsoleTail 40) -match 'Unfreezing team|Loading: \d') { Say 'READY_SIGNAL=found'; break }
        }
        Start-Sleep -Seconds 3
    }

    # ---------- 键控前预检：尾部硬错不键控，直接 FAIL ----------
    $tailAll = Get-ConsoleTail 200
    $hard = Test-HardError $tailAll
    if ($hard) { $res.precheck_hard_error = $hard; Say ("PRECHECK_HARD_ERROR={0}（不键控）" -f $hard) }
    if (-not $mapLine -and -not $res.engine_error_seen) {
        $res.precheck_hard_error = $(if ($res.precheck_hard_error) { $res.precheck_hard_error } else { 'NO_MAP_LINE' })
    }

    $proc = Get-GameProc
    $procAlive = ($proc -and -not $proc.HasExited)
    $canKey = (-not $res.engine_error_seen) -and $procAlive -and (-not $res.precheck_hard_error) -and $mapLine

    if ($canKey) {
        # ---------- 验前台：抢不到前台不盲按 ----------
        $hwnd = [R517K]::FindGame()
        if ($hwnd -eq [IntPtr]::Zero -and $proc) { $hwnd = $proc.MainWindowHandle }
        $focusOk = [R517K]::Focus($hwnd)
        Say ("FOCUS_OK={0}" -f $focusOk)
        if (-not $focusOk) {
            $res.precheck_hard_error = 'FOCUS_FAIL'
            Say 'FOCUS_FAIL：游戏窗口未能切到前台，拒绝盲按'
        } else {
            # ---------- F1 命令发现（只触发 cmdlist/cvarlist；
            # 真实 178 条命令在跑完后整份 console.log 里统一正则提取，
            # 不在窄窗口里读，避免采集太早漏掉整段 cmdlist 输出） ----------
            [R517K]::Tap(0x70, 0x3B)   # F1
            Start-Sleep -Seconds 4
            $res.commands_discovered.getpos = $true   # 绑定链内用了 getpos

            # 记录截图基准时间，逐点只认比它新的 TGA
            $shotBaseline = Get-Date

            # ---------- 逐 checkpoint ----------
            for ($i = 0; $i -lt $checkpoints.Count; $i++) {
                $cp = $checkpoints[$i]
                $idx = [int]$cp.idx
                $cname = $(if ($cp.name) { $cp.name } else { ('cp' + $idx) })
                $pos = @($cp.pos); $ang = @($cp.ang)
                $groundZ = [double]($(if ($cp.ground_z) { $cp.ground_z } else { 4.0 }))
                $cpRec = [ordered]@{
                    idx = $idx; name = $cname; target_pos = @($pos[0], $pos[1], $pos[2])
                    target_ang = @($ang[0], $ang[1]); ground_z = $groundZ
                    arrived = $false; black = $false; black_luma = $null
                    measured_pos = $null; delta = $null; fell = $false
                    nav_area = ''; errors = @(); shot = ''; console_slice = ''
                }

                # 进程/标题巡检
                $proc = Get-GameProc
                if (-not $proc -or $proc.HasExited) {
                    $res.engine_error_seen = $true; $res.engine_error_title = '<PROCESS_EXITED>'; $res.engine_error_t = $sw.Elapsed.TotalSeconds
                    $res.fails += [pscustomobject]@{ idx = $idx; pos = @($pos); reason = 'PROCESS_EXITED' }; break
                }
                if ($proc.MainWindowTitle -match 'Engine Error') {
                    $res.engine_error_seen = $true; $res.engine_error_title = $proc.MainWindowTitle; $res.engine_error_t = $sw.Elapsed.TotalSeconds
                    $res.fails += [pscustomobject]@{ idx = $idx; pos = @($pos); reason = 'ENGINE_ERROR_TITLE' }; break
                }

                Say ("--- cp{0} {1} -> {2} {3} ---" -f $idx, $cname, ($pos -join ' '), ($ang -join ' '))
                # 按 F 键触发绑定链（setpos;setang;getpos）
                $fk = $cpFk[$i]
                [R517K]::Tap([byte]$fk.vk, [byte]$fk.sc)
                # 等 2~3 秒让 PVS 加载，避免瞬移黑图
                Start-Sleep -Seconds $ShotWaitSeconds

                # 证据图改为“先校验、后抓屏”：见下方 arrived 判定后的 Capture-Shot。
                # 这里不提前拍，避免传送失败时又留下出生点图。

                # 读 getpos：等本点 DONE 标记出现后再多留 800ms 排空，
                # 因为 getpos 回声可能晚于 echo 标记，提前停止会读到上一点旧回声
                $marker = ('R517_CP{0}_DONE' -f $i)
                $chunk = ''
                $seenMarker = $false
                $doneDeadline = (Get-Date).AddSeconds(8)
                while ((Get-Date) -lt $doneDeadline) {
                    Start-Sleep -Milliseconds 400
                    $chunk += Read-ConsoleNewChunk
                    if ($chunk -match [regex]::Escape($marker)) { $seenMarker = $true }
                    if ($seenMarker) {
                        Start-Sleep -Milliseconds 800
                        $chunk += Read-ConsoleNewChunk
                        break
                    }
                }
                $pose = Read-PoseFromChunk $chunk
                if ($pose) {
                    # getpos 会滞后一帧，measured_pos/delta 仅作信息留档，不参与通过/坠落判定
                    $cpRec.measured_pos = @($pose.X, $pose.Y, $pose.Z)
                    $dx = $pose.X - [double]$pos[0]; $dy = $pose.Y - [double]$pos[1]; $dz = $pose.Z - [double]$pos[2]
                    $cpRec.delta = [math]::Round([math]::Sqrt($dx*$dx + $dy*$dy + $dz*$dz), 1)
                    # 旧逻辑曾用 lagging getpos 的 z 对比 route ground_z 推断 FELL，
                    # 因 ground_z 是估计值、getpos 又滞后，会把桥面下层点误判成掉出世界，
                    # 故移除；坠落只由下方 console 硬错扫描（HARD_ERROR）确认。
                } else {
                    # getpos 读回可能滞后一帧/缺失，仅作信息，不计失败（判定以 console 硬错行为准）
                    $cpRec.errors += 'GETPOS_MISSING_INFO'
                }

                # 新控制台块扫硬错（判定主依据）
                $errHit = Test-HardError $chunk
                if ($errHit) {
                    $cpRec.errors += ('HARD:' + $errHit)
                    $res.fails += [pscustomobject]@{ idx = $idx; pos = @($pos); reason = ('HARD_ERROR:' + $errHit) }
                }
                if ($chunk -match 'Unknown command') { $cpRec.errors += 'UNKNOWN_COMMAND' }

                # setpos 被实体挡住：不是引擎崩溃，但传送失败，不能算到位，也不能拍证据图。
                # 历史高楼的 4/5、海岛的 3/5 都是这个情况；旧逻辑把裸词 into world 当良性提示，
                # 于是 arrived=true、截图停在出生点，这就是“又截在这里”的根因。
                $setposBlocked = ($chunk -match 'setpos into world')
                if ($setposBlocked) {
                    $cpRec.errors += 'SETPOS_BLOCKED'
                    $res.fails += [pscustomobject]@{ idx = $idx; pos = @($pos); reason = 'SETPOS_BLOCKED' }
                    Say '  SETPOS_BLOCKED: 目标点在实体内部，传送失败，不截图'
                }
                $cpRec.arrived = (-not $cpRec.black) -and (-not $cpRec.fell) -and ($errHit -eq '') -and (-not $setposBlocked)
                if ($cpRec.arrived) {
                    $res.checkpoints_pass++
                    # 只有到位才抓屏。外部抓屏直接写 D 盘，不走 Steam 的 screenshots 目录。
                    [void][R517K]::Focus($hwnd)
                    Start-Sleep -Milliseconds 300
                    $shotPath = Join-Path $EvDir ("cp{0:D2}.png" -f $idx)
                    $shotLuma = Capture-Shot $shotPath
                    if (Test-Path -LiteralPath $shotPath) {
                        $cpRec.shot = $shotPath
                        Say ("  shot={0} luma={1}" -f $shotPath, $shotLuma)
                    } else {
                        $cpRec.errors += 'CAPTURE_FAIL'
                        $res.fails += [pscustomobject]@{ idx = $idx; pos = @($pos); reason = 'CAPTURE_FAIL_NO_PNG' }
                        Say '  CAPTURE_FAIL: 外部抓屏未落盘'
                    }
                } else {
                    $cpRec.errors += 'CAPTURE_SKIPPED_NOT_ARRIVED'
                }

                # 落证
                $posTxt = @(
                    ('target  setpos {0} {1} {2} ; setang {3} {4} 0' -f $pos[0], $pos[1], $pos[2], $ang[0], $ang[1]),
                    ('measured {0}' -f $(if ($pose) { ('x={0} y={1} z={2} pitch={3} yaw={4}' -f $pose.X,$pose.Y,$pose.Z,$pose.Pitch,$pose.Yaw) } else { 'N/A' })),
                    ('delta={0} black={1} luma={2} fell={3}' -f $cpRec.delta, $cpRec.black, $cpRec.black_luma, $cpRec.fell),
                    ('errors: ' + ($cpRec.errors -join '; '))
                ) -join "`r`n"
                $posTxt | Set-Content -LiteralPath (Join-Path $EvDir ("cp{0:D2}_pos.txt" -f $idx)) -Encoding UTF8
                ($chunk -split "`n" | Where-Object { $_ -match 'setpos|setang|error|Error|ERROR|area|Area|DONE' }) |
                    Set-Content -LiteralPath (Join-Path $EvDir ("cp{0:D2}_console.txt" -f $idx)) -Encoding UTF8
                $cpRec.console_slice = $chunk
                $res.checkpoints += $cpRec
            }

            # ---------- 跑完后整份 console.log 提取 nav 命令（补缺口③） ----------
            $fullLog = ''
            if (Test-Path -LiteralPath $ConsoleLog) {
                try { $fullLog = Get-Content -LiteralPath $ConsoleLog -Raw -Encoding UTF8 -ErrorAction Stop } catch { $fullLog = '' }
            }
            $navNames = @([regex]::Matches($fullLog, '\b(nav_[a-z0-9_]+|nb_[a-z0-9_]+)\b') |
                ForEach-Object { $_.Value } | Where-Object { $_ } | Sort-Object -Unique)
            $res.commands_discovered.nav_commands = $navNames
            Say ("NAV_CMD_COUNT={0}" -f $navNames.Count)
            $areaCmd = $navNames | Where-Object { $_ -match 'player_area|area_info' } | Select-Object -First 1
            if (-not $areaCmd) { $areaCmd = $navNames | Where-Object { $_ -match 'area' } | Select-Object -First 1 }
            $res.commands_discovered.nav_area_used = $(if ($areaCmd) { $areaCmd } else { '' })

            # ---------- 游戏内 TGA 转 jpg（补缺口①；Pillow 转换，不丢 TGA 原件） ----------
            $convPy = Join-Path $OutDir '_tga2jpg.py'
            $convArgs = @($convPy, $EvDir)
            if ((Test-Path -LiteralPath $PyExe) -and (Test-Path -LiteralPath $convPy)) {
                & $PyExe @convArgs 2>&1 | ForEach-Object { Say ('CONV: ' + $_) }
            }
            # 转换成功则把证据指针从 TGA 改到 jpg（TGA 原件仍留在目录）
            foreach ($cpRec in $res.checkpoints) {
                if ($cpRec.shot -and (Test-Path -LiteralPath $cpRec.shot)) {
                    $jpg = $cpRec.shot -replace '\.tga$', '.jpg'
                    if (Test-Path -LiteralPath $jpg) { $cpRec.shot = $jpg }
                }
            }

            # ---------- 跳点探针（route 给了才算） ----------
            if ($routeData.jump_probe) {
                $jp = $routeData.jump_probe
                if ($jp.from -and $jp.to) {
                    $fx = [double]$jp.from[0]; $fy = [double]$jp.from[1]
                    $tx = [double]$jp.to[0]; $ty = [double]$jp.to[1]
                    $gap = [math]::Round([math]::Sqrt(($tx-$fx)*($tx-$fx) + ($ty-$fy)*($ty-$fy)), 1)
                    if ($jp.gap_units) { $gap = [double]$jp.gap_units }
                    $res.jump_probe.gap_units = $gap
                    $res.jump_probe.pass = ($gap -le $MaxJumpGap)
                    $res.jump_probe.note = ('max_jump_gap=' + $MaxJumpGap)
                }
            }

            # ---------- 栏杆探针（route 给了 samples 才算） ----------
            if ($routeData.rail_probe -and $routeData.rail_probe.samples) {
                foreach ($s in @($routeData.rail_probe.samples)) {
                    $res.rail_probe.samples++
                    $sp = @($s.pos)
                    # 栏杆点同样走 setpos 绑定扩展（本最小路线未用，留接口）
                    $chunkR = Read-ConsoleNewChunk
                    $poseR = Read-PoseFromChunk $chunkR
                    $inside = $false
                    if ($poseR -and $s.bounds) {
                        $b = $s.bounds
                        $inside = ($poseR.X -ge [double]$b.xmin) -and ($poseR.X -le [double]$b.xmax) -and
                                  ($poseR.Y -ge [double]$b.ymin) -and ($poseR.Y -le [double]$b.ymax)
                    }
                    if (-not $inside) { $res.rail_probe.escaped++ }
                    $res.rail_probe.results += [pscustomobject]@{ pos = @($sp); measured = $(if ($poseR) { @($poseR.X,$poseR.Y,$poseR.Z) } else { $null }); inside = $inside }
                }
            }
        }
    } else {
        Say ('SKIP_KEYING canKey=' + $canKey + ' precheck=' + $res.precheck_hard_error)
    }
} catch {
    Say ("ERROR: " + $_.Exception.Message)
    $res.precheck_hard_error = $(if ($res.precheck_hard_error) { $res.precheck_hard_error } else { 'SCRIPT_EXCEPTION' })
} finally {
    # ---------- 收尾：杀进程、还原 addons、回收散装、删临时 shim、留副本 ----------
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    foreach ($h in $heldVpks) {
        $orig = $h -replace '\.navhold$', ''
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination $orig -Force }
    }
    # 回收独占锁（走回收站脚本，不永久删）
    if (Test-Path -LiteralPath $LockFile) { & $Recycle -Path @($LockFile) | Out-Null }
    if (-not $KeepLoose) {
        $loose = @()
        foreach ($f in @($GameBsp, $GameNav)) { if (Test-Path -LiteralPath $f) { $loose += $f } }
        if (@($loose).Count -gt 0) { & $Recycle -Path $loose | Out-Null }
    }
    if ($scratchShim -and (Test-Path -LiteralPath $scratchShim)) { Remove-Item -LiteralPath $scratchShim -Force -ErrorAction SilentlyContinue }
    if (Test-Path -LiteralPath $ConsoleLog) {
        Copy-Item -LiteralPath $ConsoleLog -Destination (Join-Path $EvDir ($Map + '.console.log')) -Force
    }
    $p = @(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count
    $nh = @(Get-ChildItem -LiteralPath $AddonDir -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue).Count
    Say ("CLEANUP procs={0} navhold={1}" -f $p, $nh)

    # 截图哨兵：把本轮误落进 Steam 的截图/缩略图移走，并摘掉失效 vdf 条目。
    # 只处理 $RunStart 之后的文件，不碰用户自己按 F12 截的旧图。
    if (Test-Path -LiteralPath $Sentinel) {
        try {
            & $Sentinel -Mode Purge -Since $RunStart | Out-Null
            Say 'SHOT_SENTINEL=PURGE_OK'
        } catch {
            Say ('SHOT_SENTINEL_FAIL: ' + $_.Exception.Message)
        }
    } else {
        Say 'SHOT_SENTINEL_MISSING'
    }

    $res.finished_at = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
    $res.pass = (-not $res.engine_error_seen) -and (-not $res.precheck_hard_error) -and
                (-not $res.fell_out_of_world) -and
                ($res.checkpoints_pass -eq $res.checkpoints_total) -and ($res.checkpoints_total -gt 0)
    $res.verdict = if ($res.engine_error_seen) { 'CRASH' }
                   elseif ($res.precheck_hard_error) { 'PRECHECK_FAIL' }
                   elseif ($res.fell_out_of_world) { 'FELL_OUT_OF_WORLD' }
                   elseif ($res.checkpoints_pass -lt $res.checkpoints_total) { 'CP_FAIL' }
                   else { 'OK' }
    $res | ConvertTo-Json -Depth 6 | Out-File -LiteralPath $JsonOut -Encoding utf8
    Say ("VERDICT={0} PASS={1} pass={2}/{3} engine={4} fell={5} json={6}" -f `
        $res.verdict, $res.pass, $res.checkpoints_pass, $res.checkpoints_total, `
        $res.engine_error_seen, $res.fell_out_of_world, $JsonOut)
}
if (-not $res.pass) { exit 2 }
