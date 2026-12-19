# =====================================================================
# tool/r511_navharness_run.ps1 —— 用「地图内 point_servercommand」触发 nav_generate
# =====================================================================
# 由来：R511 三条外部通道都不通 —— 合成按键被系统吞（SENDINPUT 0 事件）、
#   +nav_generate 早于关卡装载、listenserver.cfg 与 +exec 的 wait 链又早于 Map:。
#   既然地图本身已带 point_servercommand（tonemap 就在用它），就给地图临时加一对
#   logic_auto + point_servercommand，OnMapSpawn 时下发 `sv_cheats 1;nav_generate`。
#   这条命令由服务器实体在关卡完全装载后执行，不依赖键盘、不依赖网络。
#
# 本脚本只负责「装夹具 BSP → 开图 → 等 NAV 落盘 → 校验头 → 还原现场」，
# 不负责编译夹具（夹具由 r511_make_navharness.ps1 生成并编译）。
#
# 用法：
#   & tool\r511_navharness_run.ps1 -Map all15_island_c1 -HarnessBsp D:\...\all15_island_c1.bsp
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Map,
    # 夹具 BSP（含 logic_auto + point_servercommand）
    [Parameter(Mandatory = $true)][string]$HarnessBsp,
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    # 等 NAV 落盘的最长秒数
    [int]$WaitSeconds = 280,
    # 保留 loose BSP/NAV（排错用）
    [switch]$KeepLoose,
    # R512：改用专用服务器（-dedicated）跑 nav 生成。
    # 单机窗口在无桌面会话里永远拿不到焦点，引擎按 engine_no_focus_sleep 压帧，
    # 20 分钟只烧 78 s CPU；专用服务器没有窗口，按满帧 tick，采样速度应显著提升。
    [switch]$Dedicated,
    # R514：NAV 落盘后不要立刻杀进程。nav_generate 收尾会 Host_Changelevel，
    # 引擎在「关卡关闭」时才把 stringtable 字典写回 BSP（networkstringtable.cpp
    # 的 OnBSPFullyUnloaded → WriteDictionaryToBSP）。提前杀进程 = 字典永远写不进去，
    # 进图就判 NAV 过期并重生成。这里留一段宽限时间等写回落盘。
    [int]$GraceSeconds = 12
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

$Game = Join-Path $GameRoot 'left4dead2'
$MapsDir = Join-Path $Game 'maps'
$AddonDir = Join-Path $Game 'addons'
$ConsoleLog = Join-Path $Game 'console.log'
$GameBsp = Join-Path $MapsDir ($Map + '.bsp')
$GameNav = Join-Path $MapsDir ($Map + '.nav')
$WorkRoot = 'D:\L4D2_Work\_r511'
New-Item -ItemType Directory -Force -Path $WorkRoot | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$OutLog = Join-Path $WorkRoot ("navharness_{0}_{1}.log" -f $Map, $Stamp)
$heldVpks = New-Object System.Collections.Generic.List[string]
$ok = $false

function Say([string]$m) { Write-Host $m; $m | Out-File -LiteralPath $OutLog -Append -Encoding utf8 }
function Get-ConsoleTail([int]$n = 40) {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    try { return ((Get-Content -LiteralPath $ConsoleLog -Tail $n -ErrorAction Stop) -join "`n") } catch { return '' }
}

try {
    # 单实例闸门：同一时刻只允许一个游戏
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    # addons 自愈 + 临时移走（否则 VPK 会遮蔽 maps\ 下的 loose BSP）
    foreach ($s in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)) {
        $orig = $s.FullName -replace '\.navhold$', ''
        if (-not (Test-Path -LiteralPath $orig)) { Move-Item -LiteralPath $s.FullName -Destination $orig -Force }
    }
    foreach ($v in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
        Move-Item -LiteralPath $v.FullName -Destination ($v.FullName + '.navhold') -Force
        $heldVpks.Add($v.FullName + '.navhold')
    }
    Say ("ADDONS_HELD={0}" -f $heldVpks.Count)

    # 装夹具 BSP、删旧 NAV、清 console
    Copy-Item -LiteralPath $HarnessBsp -Destination $GameBsp -Force
    # 【修正】Join-Path 第二段必须是单个表达式（原写法 `'a\' + $Map + '.nav'` 在 PS5.1 下被当成多余位置参数报错）
    foreach ($n in @($GameNav, (Join-Path $Game ('maps\campaign\' + $Map + '.nav')))) {
        if (Test-Path -LiteralPath $n) { Remove-Item -LiteralPath $n -Force }
    }
    if (Test-Path -LiteralPath $ConsoleLog) { Remove-Item -LiteralPath $ConsoleLog -Force }
    Say ("HARNESS_BSP={0} bytes={1}" -f $HarnessBsp, (Get-Item -LiteralPath $GameBsp).Length)

    # 启动（stdin 用空文件占位，防止父 shell 文本被当 console 命令）
    $nullIn = Join-Path $env:TEMP ("nh_{0}.stdin" -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    # R512：nav 分帧任务按「帧」推进，窗口失焦时引擎按 engine_no_focus_sleep（默认 50 ms）
    # 把帧率压到约 20 fps，实测 20 分钟只烧 78 s CPU、NAV 仍未成型。
    # 单机窗口在无桌面会话里拿不到焦点，且 `+engine_no_focus_sleep 0` 会让引擎直接弹
    # Engine Error（R512 两次实测），所以这里给出专用服务器分支：无窗口、满帧 tick。
    # 【R570 修正】专用服务器分支也必须带 -novid：原先漏掉该参数，虽然加 -dedicated 仍可能弹开场动画，
    #   被用户看到“又看开局动画”。补上后无论哪种分支都不播开场影片。
    if ($Dedicated) {
        $proc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList @(
            '-game', 'left4dead2', '-dedicated', '-console', '-norestart', '-insecure', '-condebug', '-novid',
            '+sv_lan', '1', '+map', $Map
        ) -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -RedirectStandardOutput ($OutLog + '.stdout') -PassThru
    } else {
        $proc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList @(
            '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
            '-condebug', '-nopause', '-nocef',
            '+map', $Map, 'coop'
        ) -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru
    }
    Say ("LAUNCH_PID={0}" -f $proc.Id)

    # 【R511】单机 L4D2 在窗口失去焦点时会自动暂停，nav_generate 的分帧任务随之停摆
    # （实测 CPU 停在 24.5 s、内存 875 MB 不再变化，console 只剩 Sampling walkable space）。
    # 这里只把窗口拉到前台，不发任何键；轮询期间还会周期性补一次，防止焦点被终端抢走。
    Add-Type -Namespace R511 -Name Win -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n); [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);'
    # R512：本机工具跑在无桌面的会话里，SetForegroundWindow 只是「假装成功」，引擎仍认为失焦
    # （engine_no_focus_sleep 默认 50 ms → 约 20 fps，nav 采样 20 分钟只推进 78 s CPU）。
    # 这里直接给游戏窗口投递 WM_ACTIVATEAPP/WM_ACTIVATE/WM_SETFOCUS，让引擎的 appActive 置真。
    function Send-Active([IntPtr]$h) {
        if ($h -eq [IntPtr]::Zero) { return }
        [void][R511.Win]::PostMessage($h, 0x001C, [IntPtr]1, [IntPtr]::Zero)  # WM_ACTIVATEAPP
        [void][R511.Win]::PostMessage($h, 0x0006, [IntPtr]1, [IntPtr]::Zero)  # WM_ACTIVATE (WA_ACTIVE)
        [void][R511.Win]::PostMessage($h, 0x0007, [IntPtr]::Zero, [IntPtr]::Zero) # WM_SETFOCUS
    }
    Start-Sleep -Seconds 3
    $proc.Refresh()
    $hwnd = $proc.MainWindowHandle
    [R511.Win]::ShowWindow($hwnd, 9) | Out-Null
    $fg = [R511.Win]::SetForegroundWindow($hwnd)
    Send-Active $hwnd
    Say ("FOREGROUND={0} hwnd={1}" -f $fg, $hwnd)

    # 等 NAV：夹具会在 OnMapSpawn 后触发 nav_generate，完成时引擎自己写 .nav
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $navReady = $false
    for ($i = 0; $i -lt [math]::Ceiling($WaitSeconds / 2); $i++) {
        Start-Sleep -Seconds 2
        if (Test-Path -LiteralPath $GameNav) {
            $len = (Get-Item -LiteralPath $GameNav).Length
            if ($len -gt 4096) { $navReady = $true; break }
        }
        if ($i % 15 -eq 0) {
            # 每 30 秒补一次前台，避免终端/别的窗口抢走焦点后游戏自动暂停
            try {
                $proc.Refresh()
                [R511.Win]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null
                [void][R511.Win]::SetForegroundWindow($proc.MainWindowHandle)
                Send-Active $proc.MainWindowHandle
            } catch { }
            $tail = Get-ConsoleTail 20
            $mark = (($tail -split "`n") | Select-String -Pattern 'Generating|Navigation map|Invalid|ERROR|Command|Map:' | Select-Object -Last 1)
            # R512：把 CPU/内存/NAV 字节数一起落盘，用来区分「真在算」和「被暂停」
            $cpu = 0.0; $ws = 0
            try { $proc.Refresh(); $cpu = [math]::Round($proc.TotalProcessorTime.TotalSeconds, 1); $ws = [math]::Round($proc.WorkingSet64 / 1MB, 0) } catch { }
            $navNow = 0; if (Test-Path -LiteralPath $GameNav) { $navNow = (Get-Item -LiteralPath $GameNav).Length }
            Say ("WAIT i={0} s={1} cpu={2} ws={3}MB nav={4} mark={5}" -f $i, [math]::Round($sw.Elapsed.TotalSeconds, 1), $cpu, $ws, $navNow, $mark)
        }
        if ((Get-ConsoleTail 25) -match 'Host_Error|FATAL') { Say 'EARLY_FAIL=host_error_or_fatal'; break }
    }
    Say ("NAV_READY={0} elapsed_s={1}" -f $navReady, [math]::Round($sw.Elapsed.TotalSeconds, 1))
    if (-not $navReady) { throw 'NAV 未在预算内落盘' }

    # 校验 NAV 头（magic 0xFEEDFACE）
    # 【修正】原 `-AsByteStream` 仅 pwsh7 可用，PS5.1 会报参数不存在 → 直接读文件取前 16 字节
    [byte[]]$hdr = ([IO.File]::ReadAllBytes($GameNav))[0..15]
    $magic = [BitConverter]::ToUInt32($hdr, 0)
    $navSize = (Get-Item -LiteralPath $GameNav).Length
    Say ("NAV_BYTES={0} magic={1} bsp_size_in_nav={2} bsp_bytes={3}" -f $navSize, $magic, [BitConverter]::ToInt32($hdr, 12), (Get-Item -LiteralPath $GameBsp).Length)
    if ($magic -ne 4277009102) { throw ('NAV magic 不对：{0}' -f $magic) }
    $ok = $true

    # R514：留宽限时间等 nav_generate 收尾的 Host_Changelevel 跑完。
    # 引擎只在「关卡完全卸载」时把 stringtable 字典写回 BSP，写完 BSP 长度会变，
    # NAV 头里的 bsp_size 必须按新长度重补，否则进图仍判过期。
    Start-Sleep -Seconds $GraceSeconds
    if (Test-Path -LiteralPath $GameBsp) {
        $bspNow = (Get-Item -LiteralPath $GameBsp).Length
        $raw = [IO.File]::ReadAllBytes($GameBsp)
        $hasDict = [Text.Encoding]::ASCII.GetString($raw).Contains('stringtable_dictionary')
        Say ("POST_BSP_BYTES={0} dict_in_bsp={1}" -f $bspNow, $hasDict)
        # 【修正】同上：PS5.1 兼容读法
        [byte[]]$hdr2 = ([IO.File]::ReadAllBytes($GameNav))[0..15]
        Say ("POST_NAV_BSP_SIZE={0}" -f [BitConverter]::ToInt32($hdr2, 12))
    } else {
        Say 'POST_BSP_MISSING=1'
    }

    # 证据：console 里与 nav 有关的最后 25 行
    Say 'CONSOLE_TAIL_BEGIN'
    (Get-Content -LiteralPath $ConsoleLog -Tail 25 -ErrorAction SilentlyContinue) | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    Say 'CONSOLE_TAIL_END'
} catch {
    Say ("ERROR: " + $_.Exception.Message)
    # 失败也要留下 console 证据：否则只看到「没落盘」，看不出卡在哪一行
    Say 'CONSOLE_TAIL_BEGIN'
    (Get-Content -LiteralPath $ConsoleLog -Tail 40 -ErrorAction SilentlyContinue) | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    Say 'CONSOLE_TAIL_END'
} finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    foreach ($h in $heldVpks) {
        $orig = $h -replace '\.navhold$', ''
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination $orig -Force }
    }
    Say ("ADDONS_RESTORED={0}" -f $heldVpks.Count)
    if (-not $KeepLoose) {
        foreach ($f in @($GameBsp, $GameNav)) { if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f -Force } }
        Say 'LOOSE_CLEANED=1'
    }
    Say ("NAVHARNESS_OK={0}" -f $ok)
    Say ("LOG={0}" -f $OutLog)
}
if (-not $ok) { exit 2 }

