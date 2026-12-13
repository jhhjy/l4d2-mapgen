# =====================================================================
# tool/r516_loadsmoke.ps1 —— 正式 BSP + 重签 NAV 的「进图冒烟」闸门
# =====================================================================
# 目的：验证「字典已固化 + NAV 头按注入后长度重签」这两件事真的生效。
#   判据（R516 验收线）：
#     ① console 里 `missing stringtable dictionary` 出现 0 次；
#     ② console 里 `Generating Navigation Mesh` 出现 0 次（即没有自动重生成）；
#     ③ 落盘 NAV 字节数与装载前一致（没有被引擎覆盖写）。
#
# 为什么要把 addons 临时改名：VPK 会遮蔽 maps\ 下的 loose BSP，夹具就必须
#   顶着同名 addon 加载，测的就不是我们这份 BSP 了。
# 为什么必须 -novid：用户硬约束，启动游戏一律带 -novid。
#
# 用法：
#   & tool\r516_loadsmoke.ps1 -Map all15_maze_c1 `
#       -Bsp D:\L4D2_Work\_r516\maze_c1\all15_maze_c1.bsp `
#       -Nav D:\L4D2_Work\_r516\maze_c1\all15_maze_c1.nav
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$Bsp,
    [Parameter(Mandatory = $true)][string]$Nav,
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    [int]$WaitSeconds = 60,
    # 保留 loose BSP/NAV 便于复测；默认清走（进回收站）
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
$WorkRoot = 'D:\L4D2_Work\_r516'
New-Item -ItemType Directory -Force -Path $WorkRoot | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$OutLog = Join-Path $WorkRoot ("loadsmoke_{0}_{1}.log" -f $Map, $Stamp)
$JsonOut = Join-Path $WorkRoot ("loadsmoke_{0}_{1}.json" -f $Map, $Stamp)
$heldVpks = New-Object System.Collections.Generic.List[string]

function Say([string]$m) {
    Write-Host $m
    $m | Out-File -LiteralPath $OutLog -Append -Encoding utf8
}
function ConsoleText() {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    try { return (Get-Content -LiteralPath $ConsoleLog -Raw -ErrorAction Stop) } catch { return '' }
}
function CountOf([string]$text, [string]$pat) {
    if ([string]::IsNullOrEmpty($text)) { return 0 }
    return ([regex]::Matches($text, [regex]::Escape($pat))).Count
}

$verdict = [ordered]@{
    map = $Map; bsp = $Bsp; nav = $Nav
    bsp_bytes_installed = 0; nav_bytes_before = 0; nav_bytes_after = 0
    missing_dict_count = 0; generating_nav_count = 0; need_full_analyze_count = 0
    host_error_count = 0; nav_overwritten = $false
    pass = $false; log = $OutLog
}

try {
    # —— 单实例闸门：同一时刻只允许一个游戏 ——
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    # —— addons 自愈 + 临时改名，避免 VPK 遮蔽 loose BSP ——
    foreach ($s in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)) {
        $orig = $s.FullName -replace '\.navhold$', ''
        if (-not (Test-Path -LiteralPath $orig)) { Move-Item -LiteralPath $s.FullName -Destination $orig -Force }
    }
    foreach ($v in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
        if ($v.Name -like '*.navhold') { continue }
        Move-Item -LiteralPath $v.FullName -Destination ($v.FullName + '.navhold') -Force
        $heldVpks.Add($v.FullName + '.navhold')
    }
    Say ("ADDONS_HELD={0}" -f $heldVpks.Count)

    # —— 装 BSP + NAV，记录装载前字节数 ——
    Copy-Item -LiteralPath $Bsp -Destination $GameBsp -Force
    Copy-Item -LiteralPath $Nav -Destination $GameNav -Force
    $verdict.bsp_bytes_installed = (Get-Item -LiteralPath $GameBsp).Length
    $verdict.nav_bytes_before = (Get-Item -LiteralPath $GameNav).Length
    Say ("INSTALL bsp={0} B nav={1} B" -f $verdict.bsp_bytes_installed, $verdict.nav_bytes_before)

    # —— 清 console.log（进回收站，不永久删）——
    if (Test-Path -LiteralPath $ConsoleLog) { & $Recycle -Path @($ConsoleLog) | Out-Null }

    # —— 启动（带 -novid，空 stdin 防止父 shell 文本被当 console 命令）——
    $nullIn = Join-Path $env:TEMP ("r516_{0}.stdin" -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    $proc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+map', $Map, 'coop'
    ) -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru
    Say ("LAUNCH_PID={0}" -f $proc.Id)

    # —— 轮询 console：只要出现「重生成」链路立刻记账 ——
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $results = @()
    while ($sw.Elapsed.TotalSeconds -lt $WaitSeconds) {
        Start-Sleep -Seconds 3
        $txt = ConsoleText
        # 每轮把当前计数覆盖式记录（最终以最后一轮为准）
        $results = @([pscustomobject]@{
            t = [math]::Round($sw.Elapsed.TotalSeconds, 1)
            missing_dict = (CountOf $txt 'missing stringtable dictionary')
            generating = (CountOf $txt 'Generating Navigation Mesh')
            full_analyze = (CountOf $txt 'needs a full nav_analyze')
            host_error = (CountOf $txt 'Host_Error')
            map_line = (CountOf $txt ('Map: ' + $Map))
            nav_bytes = (Get-Item -LiteralPath $GameNav -ErrorAction SilentlyContinue).Length
        })
        $cur = $results[0]
        Say ("POLL t={0} dict_miss={1} gen={2} analyze={3} map={4} nav={5}" -f `
            $cur.t, $cur.missing_dict, $cur.generating, $cur.full_analyze, $cur.map_line, $cur.nav_bytes)
        if ($cur.map_line -gt 0 -and ($sw.Elapsed.TotalSeconds -gt 25)) { break }
    }

    $final = $results[0]
    $verdict.missing_dict_count = $final.missing_dict
    $verdict.generating_nav_count = $final.generating
    $verdict.need_full_analyze_count = $final.full_analyze
    $verdict.host_error_count = $final.host_error
    if (Test-Path -LiteralPath $GameNav) { $verdict.nav_bytes_after = (Get-Item -LiteralPath $GameNav).Length }
    $verdict.nav_overwritten = ($verdict.nav_bytes_after -ne $verdict.nav_bytes_before)

    $verdict.pass = ($final.map_line -gt 0) -and ($final.missing_dict -eq 0) -and `
                    ($final.generating -eq 0) -and (-not $verdict.nav_overwritten)
    Say ("VERDICT map_loaded={0} dict_miss={1} gen={2} analyze={3} nav_before={4} nav_after={5} PASS={6}" -f `
        $final.map_line, $final.missing_dict, $final.generating, $final.full_analyze, `
        $verdict.nav_bytes_before, $verdict.nav_bytes_after, $verdict.pass)
} catch {
    Say ("ERROR: " + $_.Exception.Message)
} finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    foreach ($h in $heldVpks) {
        $orig = $h -replace '\.navhold$', ''
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination $orig -Force }
    }
    Say ("ADDONS_RESTORED={0}" -f $heldVpks.Count)
    if (-not $KeepLoose) {
        $loose = @()
        foreach ($f in @($GameBsp, $GameNav)) { if (Test-Path -LiteralPath $f) { $loose += $f } }
        if ($loose.Count -gt 0) { & $Recycle -Path $loose | Out-Null }
        Say 'LOOSE_RECYCLED=1'
    }
    # 证据：把本次 console.log 整份抄到工作目录，否则下次开图就被覆盖
    if (Test-Path -LiteralPath $ConsoleLog) {
        Copy-Item -LiteralPath $ConsoleLog -Destination ($OutLog + '.console.log') -Force
        Say ("CONSOLE_COPY={0}" -f ($OutLog + '.console.log'))
    }
    $verdict | ConvertTo-Json -Depth 4 | Out-File -LiteralPath $JsonOut -Encoding utf8
    Say ("JSON={0}" -f $JsonOut)
}
if (-not $verdict.pass) { exit 2 }
