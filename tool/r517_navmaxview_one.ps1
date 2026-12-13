# =====================================================================
# tool/r517_navmaxview_one.ps1 —— 裁定29 第2步：单档单遍 nav_max_view_distance 对照
# =====================================================================
# 用法：
#   pwsh -NoProfile -File tool/r517_navmaxview_one.ps1 -View 6000 -Pass 1
# 职责（只做编排与落盘，不重复 navgen 逻辑）：
#   1. 用 pristine 备份还原探针 BSP（保证每遍几何一致、seed 701 不变）；
#   2. 调 tool/nav_generate_map.ps1 跑一遍完整 navgen（-NavMaxViewDistance 只改这一个变量）；
#   3. 从脚本 JSON 取 NAV 字节，调 r517_nav_attr.py 取区数/主连通率；
#   4. 从 console.log 取引擎自报 "Generation complete! N.N seconds elapsed."；
#   5. NAV 另存 D:\L4D2_Work\_r517\probe_navmaxview\<View>_pass<Pass>.nav；
#   6. 写 reports\navgen_navmaxview_<View>_pass<Pass>.json（按 r517_navmaxview_plan.md 命名）。
# 失败非 0 退出，由上层重试（单步最多 2 次）。
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][int]$View,          # 档位：6000 / 4000 / 2000
    [Parameter(Mandatory = $true)][int]$Pass,          # 1 / 2
    [string]$ProjectRoot = 'C:\Users\<user>\Documents\agent-workspace\default-workspace',
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    [string]$ProjDir = 'D:\L4D2_Work\_r517\terrain',
    [string]$ProbeNavDir = 'D:\L4D2_Work\_r517\probe_navmaxview',
    [string]$Map = 'r517_takeover_a',
    [int]$WaitSeconds = 200
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

$ProjBsp = Join-Path $ProjDir ($Map + '.bsp')
$ProjNav = Join-Path $ProjDir ($Map + '.nav')
$PristineBsp = Join-Path $ProbeNavDir '_pristine_r517_takeover_a.bsp'
$ReportDir = Join-Path $ProjectRoot 'reports'
$Game = Join-Path $GameRoot 'left4dead2'
$ConsoleLog = Join-Path $Game 'console.log'

# 1) 还原 pristine BSP（几何/seed 逐字节一致）
if (-not (Test-Path -LiteralPath $PristineBsp)) { throw ("缺少 pristine BSP 备份：{0}" -f $PristineBsp) }
Copy-Item -LiteralPath $PristineBsp -Destination $ProjBsp -Force
"RESTORE_PRISTINE_BSP=ok" | Out-File -LiteralPath (Join-Path $ReportDir "navmaxview_${View}_pass${Pass}.trace.log") -Encoding utf8

# 2) 调 navgen 组件（-Force 覆盖旧 NAV；只传 -NavMaxViewDistance 这一个变量）
$navScript = Join-Path $ProjectRoot 'tool\nav_generate_map.ps1'
$argList = @(
    '-NoProfile', '-File', $navScript,
    '-Map', $Map,
    '-BspPath', $ProjBsp,
    '-ProjectRoot', $ProjectRoot,
    '-GameRoot', $GameRoot,
    '-Force',
    '-WaitSeconds', "$WaitSeconds",
    '-NavMaxViewDistance', "$View"
)
$t0 = Get-Date
& pwsh @argList
$code = $LASTEXITCODE
$elapsedWall = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
if ($code -ne 0) { throw ("navgen 组件退出码 {0}（View={1} Pass={2}）" -f $code, $View, $Pass) }

# 3) 找本遍脚本写出的最新 JSON（navgen_<map>_<stamp>.json）
$scriptJson = Get-ChildItem -LiteralPath $ReportDir -Filter ("navgen_{0}_*.json" -f $Map) |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $scriptJson) { throw '找不到本遍脚本 JSON' }
$sj = Get-Content -LiteralPath $scriptJson.FullName -Raw | ConvertFrom-Json
if (-not $sj.success) { throw '脚本 JSON success=false' }

# 4) 属性位/连通统计（复用第3步统计器）
$attrJson = Join-Path $ProbeNavDir ("_attr_{0}_pass{1}.json" -f $View, $Pass)
& python (Join-Path $ProjectRoot 'tool\r517_nav_attr.py') $ProjNav --json $attrJson | Out-Null
$attr = Get-Content -LiteralPath $attrJson -Raw | ConvertFrom-Json

# 5) 引擎自报耗时：最后一条 Generation complete! N.N seconds elapsed.
$engineSec = $null
if (Test-Path -LiteralPath $ConsoleLog) {
    $raw = Get-Content -LiteralPath $ConsoleLog -Raw
    $ms = [regex]::Matches($raw, 'Generation complete!\s+([0-9.]+)\s+seconds elapsed')
    if ($ms.Count -gt 0) { $engineSec = [double]$ms[$ms.Count - 1].Groups[1].Value }
}

# 6) NAV 另存 probe_navmaxview\<View>_pass<Pass>.nav
$savedNav = Join-Path $ProbeNavDir ("{0}_pass{1}.nav" -f $View, $Pass)
Copy-Item -LiteralPath $ProjNav -Destination $savedNav -Force

# 7) 落命名结果 JSON（plan 命名：navgen_navmaxview_<档>_pass<N>.json）
$result = [ordered]@{
    map               = $Map
    view_distance     = $View
    pass              = $Pass
    seed              = 701
    nav_bytes         = $sj.nav_bytes
    areas             = $attr.areas
    main_component    = $attr.main_component
    main_ratio        = $attr.main_ratio
    checkpoint_areas  = $attr.checkpoint_areas
    checkpoint_ratio  = $attr.checkpoint_ratio
    has_no_mobs       = $attr.has_no_mobs
    no_mobs_areas     = $attr.no_mobs_areas
    analyzed          = $attr.analyzed
    gen_elapsed_s     = $engineSec
    wall_elapsed_s    = $elapsedWall
    bsp_bytes         = $sj.bsp_bytes_after
    nav_sha256        = $sj.nav_sha256
    script_json       = $scriptJson.FullName
    saved_nav         = $savedNav
    finished_at       = (Get-Date).ToString('o')
}
$outJson = Join-Path $ReportDir ("navgen_navmaxview_{0}_pass{1}.json" -f $View, $Pass)
($result | ConvertTo-Json -Depth 5) | Set-Content -LiteralPath $outJson -Encoding utf8
Write-Host ("[OK] View={0} Pass={1} nav={2}B areas={3} main={4:P2} gen={5}s -> {6}" -f `
    $View, $Pass, $sj.nav_bytes, $attr.areas, $attr.main_ratio, $engineSec, $outJson)
exit 0
