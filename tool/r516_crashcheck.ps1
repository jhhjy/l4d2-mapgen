# =====================================================================
# tool/r516_crashcheck.ps1 —— 进图崩溃复现/排除 的最小跑法（不关心 NAV）
# =====================================================================
# 用途：二分定案。把一个 BSP 副本铺进 maps\、开图、等固定秒数，
#   统计 console 里是否出现 Sys_Error / CModelLoader::FindModel / Engine Error。
#   崩溃表现为「能读到 Map: xxx，随后立刻弹 Engine Error 对话框」。
#
# 用法：
#   & tool\r516_crashcheck.ps1 -Map all15_maze_c2 -Bsp <副本.bsp> -Tag drop_gascan
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$Bsp,
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    [int]$WaitSeconds = 40,
    [string]$Tag = 'run',
    [string]$OutDir = 'D:\L4D2_Work\_r516\bisect',
    # 可选：铺一份「过期 NAV」逼引擎走 nav 重建分支（复现崩溃现场用）
    [string]$SeedNav = ''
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
$OutLog = Join-Path $OutDir ("crash_{0}_{1}_{2}.log" -f $Map, $Tag, $Stamp)
$JsonOut = Join-Path $OutDir ("crash_{0}_{1}_{2}.json" -f $Map, $Tag, $Stamp)
$heldVpks = New-Object System.Collections.Generic.List[string]

function Say([string]$m) { Write-Host $m; $m | Out-File -LiteralPath $OutLog -Append -Encoding utf8 }
function ConsoleText() {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    try { return (Get-Content -LiteralPath $ConsoleLog -Raw -ErrorAction Stop) } catch { return '' }
}

$res = [ordered]@{
    map = $Map; tag = $Tag; bsp = $Bsp; bsp_bytes = 0
    map_line = $false; crash = $false
    cmodelloader = 0; sys_error = 0; engine_error = 0; host_error = 0
    crash_line = ''; verdict = ''; log = $OutLog
}

try {
    # 单实例闸门
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    foreach ($s in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)) {
        $orig = $s.FullName -replace '\.navhold$', ''
        if (-not (Test-Path -LiteralPath $orig)) { Move-Item -LiteralPath $s.FullName -Destination $orig -Force }
    }
    foreach ($v in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
        Move-Item -LiteralPath $v.FullName -Destination ($v.FullName + '.navhold') -Force
        $heldVpks.Add($v.FullName + '.navhold')
    }
    Copy-Item -LiteralPath $Bsp -Destination $GameBsp -Force
    $res.bsp_bytes = (Get-Item -LiteralPath $GameBsp).Length
    # 无 NAV 时引擎只报 needs a full nav_analyze，不会生成，正好不影响崩溃判定；
    # 若给了 -SeedNav，就铺一份过期 NAV，复现「nav 过期 → 自动重建」的现场
    if (Test-Path -LiteralPath $GameNav) { & $Recycle -Path @($GameNav) | Out-Null }
    if (-not [string]::IsNullOrWhiteSpace($SeedNav)) {
        if (-not (Test-Path -LiteralPath $SeedNav)) { throw ("种子 NAV 不存在：{0}" -f $SeedNav) }
        Copy-Item -LiteralPath $SeedNav -Destination $GameNav -Force
        Say ("SEED_NAV={0}" -f $SeedNav)
    }
    if (Test-Path -LiteralPath $ConsoleLog) { & $Recycle -Path @($ConsoleLog) | Out-Null }
    Say ("INSTALL {0} bytes={1} addons_held={2}" -f $Map, $res.bsp_bytes, $heldVpks.Count)

    $nullIn = Join-Path $env:TEMP ("r516c_{0}.stdin" -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    $proc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+map', $Map, 'coop'
    ) -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru
    Say ("LAUNCH_PID={0}" -f $proc.Id)

    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.Elapsed.TotalSeconds -lt $WaitSeconds) {
        Start-Sleep -Seconds 3
        $txt = ConsoleText
        $c = ([regex]::Matches($txt, 'CModelLoader')).Count
        $s = ([regex]::Matches($txt, 'Sys_Error')).Count
        $e = ([regex]::Matches($txt, 'Engine Error')).Count
        $h = ([regex]::Matches($txt, 'Host_Error')).Count
        $ml = ([regex]::Matches($txt, ('Map: ' + $Map))).Count
        $res.cmodelloader = $c; $res.sys_error = $s; $res.engine_error = $e; $res.host_error = $h
        $res.map_line = ($ml -gt 0)
        # 关键判据：Sys_Error 弹的是模态对话框，主窗口标题会变成 "Engine Error"，
        # 而此时进程会被对话框卡住（CPU 不再增长），console.log 也未必写出错误行。
        $proc.Refresh()
        $title = $proc.MainWindowTitle
        if ($title -match 'Engine Error') {
            $res.crash = $true
            $res.dialog_title = $title
        }
        if ($c -gt 0 -or $s -gt 0) { $res.crash = $true }
        # 崩溃时把触发行留证
        if ($res.crash -and $res.crash_line -eq '') {
            $hit = (Get-Content -LiteralPath $ConsoleLog -ErrorAction SilentlyContinue | Select-String -Pattern 'CModelLoader|Sys_Error|Engine Error' | Select-Object -First 1)
            if ($hit) { $res.crash_line = $hit.Line }
        }
        Say ("POLL t={0} map={1} CModelLoader={2} Sys_Error={3} EngineErr={4} title={5}" -f `
            [math]::Round($sw.Elapsed.TotalSeconds, 1), $res.map_line, $c, $s, $e, $title)
        # 已经崩了就没必要继续等
        if ($res.crash) { break }
    }
    $res.verdict = if ($res.crash) { 'CRASH' } elseif ($res.map_line) { 'OK_LOADED' } else { 'NO_MAP_LINE' }
    Say ("VERDICT={0} crash_line={1}" -f $res.verdict, $res.crash_line)
} catch {
    Say ("ERROR: " + $_.Exception.Message)
} finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    foreach ($h in $heldVpks) {
        $orig = $h -replace '\.navhold$', ''
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination $orig -Force }
    }
    $loose = @()
    foreach ($f in @($GameBsp, $GameNav)) { if (Test-Path -LiteralPath $f) { $loose += $f } }
    if (@($loose).Count -gt 0) { & $Recycle -Path $loose | Out-Null }
    if (Test-Path -LiteralPath $ConsoleLog) { Copy-Item -LiteralPath $ConsoleLog -Destination ($OutLog + '.console.log') -Force }
    # 现场归零校验：进程与 navhold 必须都回到 0
    $p = @(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count
    $nh = @(Get-ChildItem -LiteralPath $AddonDir -Filter '*.navhold' -ErrorAction SilentlyContinue).Count
    Say ("CLEANUP procs={0} navhold={1}" -f $p, $nh)
    $res | ConvertTo-Json -Depth 4 | Out-File -LiteralPath $JsonOut -Encoding utf8
    Say ("JSON={0}" -f $JsonOut)
}
