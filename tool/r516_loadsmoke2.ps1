# =====================================================================
# tool/r516_loadsmoke2.ps1 —— 进图冒烟闸门 v2（标题判据版）
# =====================================================================
# 为什么要有 v2：
#   v1（r516_loadsmoke.ps1）只看 console.log 里有没有 `Map: xxx` 行就判 PASS。
#   但 Sys_Error 弹的是**模态对话框**，它根本不写 console.log ——
#   于是崩溃的图也会被判成 PASS。R516 那次「maze_c1 字典注入 PASS」就是这么来的假 PASS。
#
# v2 的判据（缺一不可）：
#   ① 全程轮询进程 MainWindowTitle，任何一次出现 `Engine Error` 即判 CRASH；
#   ② console.log 里出现 `Map: <图名>` 行（说明真的进了关卡）；
#   ③ 结束时进程仍存活且 Responding（没被对话框卡死、也没退到桌面）。
#   附带记账（不影响 PASS，供 NAV 线复用）：missing dictionary / Generating Nav Mesh /
#   needs a full nav_analyze / Host_Error 次数，以及 NAV 字节数是否被引擎覆盖。
#
# 用法：
#   & tool\r516_loadsmoke2.ps1 -Map all15_maze_c2 -Bsp <bsp> [-Nav <nav>] -Tag fixed
# 返回：退出码 0 = PASS，2 = FAIL
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$Bsp,
    [string]$Nav = '',
    [string]$Tag = 'smoke',
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    [int]$WaitSeconds = 45,
    # 进图后还要再观察多少秒才算「稳」（防止刚进图就崩被判成 PASS）
    [int]$SettleSeconds = 8,
    [string]$OutDir = 'D:\L4D2_Work\_r516\smoke',
    [switch]$KeepLoose
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

$ToolDir = Split-Path -Parent $PSCommandPath
$Recycle = Join-Path $ToolDir 'recycle_delete.ps1'
$Game = Join-Path $GameRoot 'left4dead2'
$MapsDir = Join-Path $Game 'maps'
$AddonDir = Join-Path $Game 'addons'
$ConsoleLog = Join-Path $Game 'console.log'
$GameBsp = Join-Path $MapsDir ($Map + '.bsp')
$GameNav = Join-Path $MapsDir ($Map + '.nav')
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$OutLog = Join-Path $OutDir ("smoke_{0}_{1}_{2}.log" -f $Map, $Tag, $Stamp)
$JsonOut = Join-Path $OutDir ("smoke_{0}_{1}_{2}.json" -f $Map, $Tag, $Stamp)
$heldVpks = New-Object System.Collections.Generic.List[string]

function Say([string]$m) { Write-Host $m; $m | Out-File -LiteralPath $OutLog -Append -Encoding utf8 }
function ConsoleText() {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    try { return (Get-Content -LiteralPath $ConsoleLog -Raw -ErrorAction Stop) } catch { return '' }
}
function CountOf([string]$text, [string]$pat) {
    if ([string]::IsNullOrEmpty($text)) { return 0 }
    return ([regex]::Matches($text, [regex]::Escape($pat))).Count
}

$res = [ordered]@{
    map = $Map; tag = $Tag; bsp = $Bsp; nav = $Nav
    bsp_bytes = 0; nav_bytes_before = 0; nav_bytes_after = 0; nav_overwritten = $false
    map_line = $false
    engine_error_seen = $false; engine_error_t = -1.0; engine_error_title = ''
    missing_dict = 0; generating_nav = 0; need_full_analyze = 0; host_error = 0
    final_title = ''; alive_at_end = $false; responding = $false
    verdict = ''; pass = $false; log = $OutLog; json = $JsonOut
}

try {
    # —— 单实例闸门 ——
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    # —— addons 自愈 + 临时改名（VPK 会遮蔽 maps\ 下的 loose BSP）——
    foreach ($s in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)) {
        $orig = $s.FullName -replace '\.navhold$', ''
        if (-not (Test-Path -LiteralPath $orig)) { Move-Item -LiteralPath $s.FullName -Destination $orig -Force }
    }
    foreach ($v in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
        Move-Item -LiteralPath $v.FullName -Destination ($v.FullName + '.navhold') -Force
        $heldVpks.Add($v.FullName + '.navhold')
    }
    Say ("ADDONS_HELD={0}" -f $heldVpks.Count)

    Copy-Item -LiteralPath $Bsp -Destination $GameBsp -Force
    $res.bsp_bytes = (Get-Item -LiteralPath $GameBsp).Length
    # NAV：给了就铺，没给就确保 maps\ 下没有残留 NAV（避免上一张图的 NAV 混进来）
    if (-not [string]::IsNullOrWhiteSpace($Nav)) {
        if (-not (Test-Path -LiteralPath $Nav)) { throw ("NAV 不存在：{0}" -f $Nav) }
        Copy-Item -LiteralPath $Nav -Destination $GameNav -Force
        $res.nav_bytes_before = (Get-Item -LiteralPath $GameNav).Length
    } elseif (Test-Path -LiteralPath $GameNav) {
        & $Recycle -Path @($GameNav) | Out-Null
    }
    Say ("INSTALL bsp={0} B nav={1} B" -f $res.bsp_bytes, $res.nav_bytes_before)

    if (Test-Path -LiteralPath $ConsoleLog) { & $Recycle -Path @($ConsoleLog) | Out-Null }

    # —— 启动：-novid 硬约束；空 stdin 防止父 shell 文本被当 console 命令 ——
    $nullIn = Join-Path $env:TEMP ("r516s2_{0}.stdin" -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    $proc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+map', $Map, 'coop'
    ) -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru
    Say ("LAUNCH_PID={0}" -f $proc.Id)

    $sw = [Diagnostics.Stopwatch]::StartNew()
    $mapLineAt = -1.0
    while ($sw.Elapsed.TotalSeconds -lt $WaitSeconds) {
        Start-Sleep -Milliseconds 1500
        $t = [math]::Round($sw.Elapsed.TotalSeconds, 1)
        $txt = ConsoleText
        $res.missing_dict = CountOf $txt 'missing stringtable dictionary'
        $res.generating_nav = CountOf $txt 'Generating Navigation Mesh'
        $res.need_full_analyze = CountOf $txt 'needs a full nav_analyze'
        $res.host_error = CountOf $txt 'Host_Error'
        if (CountOf $txt ('Map: ' + $Map) -gt 0) {
            $res.map_line = $true
            if ($mapLineAt -lt 0) { $mapLineAt = $t }
        }

        # —— 主判据：窗口标题 ——
        $title = ''
        $alive = $false
        try { $proc.Refresh(); $alive = (-not $proc.HasExited); if ($alive) { $title = $proc.MainWindowTitle } } catch { }
        if (-not $alive) {
            $res.engine_error_seen = $true
            $res.engine_error_title = '<PROCESS_EXITED>'
            $res.engine_error_t = $t
            Say ("POLL t={0} map={1} PROCESS_EXITED（未弹对话框直接退出，同样判崩）" -f $t, $res.map_line)
            break
        }
        if ($title -match 'Engine Error') {
            $res.engine_error_seen = $true
            $res.engine_error_title = $title
            if ($res.engine_error_t -lt 0) { $res.engine_error_t = $t }
        }
        Say ("POLL t={0} map={1} title=[{2}] dict_miss={3} gen={4} analyze={5} host_err={6}" -f `
            $t, $res.map_line, $title, $res.missing_dict, $res.generating_nav, $res.need_full_analyze, $res.host_error)

        if ($res.engine_error_seen) { break }
        # 进图后再稳一段时间才收工，避免「刚出 Map 行就崩」被误判
        if ($res.map_line -and ($t - $mapLineAt) -ge $SettleSeconds) { break }
    }

    # —— 收尾观测 ——
    try { $proc.Refresh(); $res.alive_at_end = (-not $proc.HasExited); if ($res.alive_at_end) { $res.responding = $proc.Responding; $res.final_title = $proc.MainWindowTitle } } catch { }
    if (Test-Path -LiteralPath $GameNav) { $res.nav_bytes_after = (Get-Item -LiteralPath $GameNav).Length }
    if ($res.nav_bytes_before -gt 0) { $res.nav_overwritten = ($res.nav_bytes_after -ne $res.nav_bytes_before) }

    $res.pass = (-not $res.engine_error_seen) -and $res.map_line -and $res.alive_at_end -and $res.responding
    $res.verdict = if ($res.engine_error_seen) { 'CRASH' }
                   elseif ($res.pass) { 'OK_LOADED' }
                   elseif (-not $res.map_line) { 'NO_MAP_LINE' }
                   elseif (-not $res.alive_at_end) { 'DEAD_AT_END' }
                   else { 'FROZEN' }
    Say ("VERDICT={0} PASS={1} engine_error_seen={2}@{3}s map_line={4} alive={5} responding={6} final_title=[{7}]" -f `
        $res.verdict, $res.pass, $res.engine_error_seen, $res.engine_error_t, $res.map_line, `
        $res.alive_at_end, $res.responding, $res.final_title)
    Say ("NAV nav_before={0} nav_after={1} overwritten={2}" -f $res.nav_bytes_before, $res.nav_bytes_after, $res.nav_overwritten)
} catch {
    Say ("ERROR: " + $_.Exception.Message)
    $res.verdict = 'ERROR'
} finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    foreach ($h in $heldVpks) {
        $orig = $h -replace '\.navhold$', ''
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination $orig -Force }
    }
    if (-not $KeepLoose) {
        $loose = @()
        foreach ($f in @($GameBsp, $GameNav)) { if (Test-Path -LiteralPath $f) { $loose += $f } }
        if (@($loose).Count -gt 0) { & $Recycle -Path $loose | Out-Null }
    }
    if (Test-Path -LiteralPath $ConsoleLog) {
        Copy-Item -LiteralPath $ConsoleLog -Destination ($OutLog + '.console.log') -Force
        Say ("CONSOLE_COPY={0}" -f ($OutLog + '.console.log'))
    }
    # 现场归零校验：进程必须 0，navhold 必须 0（改名全部还原）
    $p = @(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count
    $nh = @(Get-ChildItem -LiteralPath $AddonDir -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue).Count
    Say ("CLEANUP procs={0} navhold={1}" -f $p, $nh)
    $res | ConvertTo-Json -Depth 4 | Out-File -LiteralPath $JsonOut -Encoding utf8
    Say ("JSON={0}" -f $JsonOut)
}
if (-not $res.pass) { exit 2 }
