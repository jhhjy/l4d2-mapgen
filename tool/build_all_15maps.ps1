# ============================================================
# build_all_15maps.ps1 —— 五类 × 三关 = 15 图的一键入口
# ============================================================
# 为什么要这个脚本：
#   build_type_campaign.ps1 一次只产出一类 × 三关（3 图）。
#   M1 验收第 4 条要求「单命令产出 15 图」，所以需要一层包装：
#   顺序调用五次，逐类校验 exit code，最后打印汇总。
#
# 默认行为（对齐 M1-05c「从零全链」口径）：
#   每一类都走 生成 VMF → vbsp → vvis -fast → vrad -fast -LDR + HDR 块补齐 → NAV → VPK。
#   任何一类失败，脚本立即记录并继续跑完其余类型，最终以失败退出（不掩盖问题）。
#
# 用法：
#   pwsh -File tool\build_all_15maps.ps1                      # 全量 15 图（约 70–80 分钟）
#   pwsh -File tool\build_all_15maps.ps1 -Types island,wheat   # 只跑指定的类（冒烟用）
#   pwsh -File tool\build_all_15maps.ps1 -NoCompile            # 只出 VMF（约 2 分钟，验证串联）
#   pwsh -File tool\build_all_15maps.ps1 -ReuseArtifacts       # 复用已有 BSP/NAV，只打包
#
# 参数说明：
#   -OutRoot     每类输出子目录的根（默认 D:\L4D2_Work\ALL15_gen）
#   -Tag         本次运行的命名后缀（默认按启动时间 yyyyMMdd-HHmm）
#   -Types       要跑的类型列表（默认五类全跑）
#   -NoCompile   只生成 VMF，不编译（快速验证用）
#   -ReuseArtifacts 复用已有产物，只打包（要求 OutRoot 下已有上一次的产物）
#   -NavGenerate 编译后立刻生成 NAV（默认开，NoCompile 时忽略）
# ============================================================

[CmdletBinding()]
param(
    [string]$OutRoot = 'D:\L4D2_Work\ALL15_gen',
    [string]$Tag = '',
    # 【R355】默认仍只跑原五类（15 图基线）；cruise / skyisle 用 -Types cruise,skyisle 显式点名。
    [string[]]$Types = @('island', 'wheat', 'maze', 'highrise', 'metro'),
    [switch]$NoCompile,
    [switch]$ReuseArtifacts,
    [switch]$NavGenerate = $true,
    [int]$Radius = 0
)

$ErrorActionPreference = 'Stop'
$tool = Join-Path $PSScriptRoot 'build_type_campaign.ps1'

# 兼容两种写法：会话内传数组（-Types island,wheat），或 -File 调用时被当成单个字符串
$Types = @($Types | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })

if (-not (Test-Path -LiteralPath $tool)) {
    Write-Host "找不到主构建脚本：$tool" -ForegroundColor Red
    exit 3
}

# 命名后缀：
#   【R506 A2】默认不再用时间戳，产物名固定为 all15_<type>_c1..c3 —— 图名稳定是 NAV 复用的硬前提
#   （复用判定按「同名地图」比对 pak 条目，带批次后缀时永远命中不了）。
#   批次信息不再进文件名，改由 reports\build_manifest.json 记录。
#   需要做 A/B 试验时才显式传 -Tag。
if ($Tag) { $StableName = $false } else { $StableName = $true }

# 安全半径：与主脚本的约束保持一致（island/highrise 110、wheat 75、metro 80、cruise/skyisle 80）
function Get-RadiusForType([string]$t) {
    switch ($t) {
        'island'   { return 110 }
        'highrise' { return 110 }
        'wheat'    { return 75 }
        'metro'    { return 80 }
        # 【R355】邮轮/天空岛自带固定坐标系，radius 只参与中心点偏移，取 80 与 metro 同档。
        'cruise'   { return 80 }
        'skyisle'  { return 80 }
        default    { return 0 }   # maze 等用主脚本默认
    }
}

$started = Get-Date
$results = @()
$failed = @()

foreach ($t in $Types) {
    $name = if ($StableName) { "all15_$t" } else { "all15_${t}_$Tag" }
    $dir = Join-Path $OutRoot $t
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }

    # 组装参数：NoCompile 时只出 VMF；ReuseArtifacts 与 Compile 互斥
    # 注意：这里是「直接调用 & pwsh @argv」，数组元素原样传递，
    # 绝不能给路径加双引号（加了会变成带引号的字面量，pwsh 找不到文件）。
    $argv = @('-NoProfile', '-File', $tool, '-Type', $t, '-Name', $name, '-OutDir', $dir)
    if ($NoCompile) {
        # 只出 VMF，不编译不打包
    } elseif ($ReuseArtifacts) {
        $argv += @('-ReuseArtifacts', '-Package')
    } else {
        $argv += @('-Compile', '-Package')
        if ($NavGenerate) { $argv += '-NavGenerate' }
    }
    $r = Get-RadiusForType $t
    if ($r -gt 0) { $argv += @('-Radius', "$r") }

    Write-Host ("`n==== [{0}] {1} ====" -f $t, $name) -ForegroundColor Cyan
    $t0 = Get-Date
    & pwsh @argv
    $code = $LASTEXITCODE
    $sec = [int]((Get-Date) - $t0).TotalSeconds

    # 收集本类产物体积（BSP / NAV / VPK）
    $bsp = @(Get-ChildItem $dir -Filter "${name}_c*.bsp" -File -ErrorAction SilentlyContinue)
    $nav = @(Get-ChildItem $dir -Filter "${name}_c*.nav" -File -ErrorAction SilentlyContinue)
    $vpk = @(Get-ChildItem $dir -Filter "${name}_campaign.vpk" -File -ErrorAction SilentlyContinue)

    $results += [pscustomobject]@{
        Type  = $t
        Name  = $name
        Exit  = $code
        Sec   = $sec
        BspMb = if ($bsp) { [Math]::Round((($bsp | Measure-Object Length -Sum).Sum) / 1MB, 2) } else { 0 }
        NavMb = if ($nav) { [Math]::Round((($nav | Measure-Object Length -Sum).Sum) / 1MB, 2) } else { 0 }
        VpkMb = if ($vpk) { [Math]::Round($vpk[0].Length / 1MB, 2) } else { 0 }
    }
    if ($code -ne 0) { $failed += $t }
}

# ---------------- 汇总 ----------------
$total = [int]((Get-Date) - $started).TotalSeconds
Write-Host "`n==== 15 图汇总（共 $($Types.Count) 类） ====" -ForegroundColor Yellow
$results | Format-Table Type, Name, Exit, Sec, BspMb, NavMb, VpkMb -AutoSize | Out-String | Write-Host

$okCount = @($results | Where-Object { $_.Exit -eq 0 }).Count
Write-Host ("成功 {0}/{1} 类，总耗时 {2} 分 {3} 秒" -f $okCount, $Types.Count, [Math]::Floor($total / 60), ($total % 60)) -ForegroundColor $(if ($okCount -eq $Types.Count) { 'Green' } else { 'Red' })

# 汇总 JSON：便于下次审计或比对
$reportDir = Join-Path $PSScriptRoot '..\reports'
if (-not (Test-Path -LiteralPath $reportDir)) { New-Item -ItemType Directory -Path $reportDir -Force | Out-Null }
$jsonPath = Join-Path $reportDir ("all15_{0}.json" -f $(if ($Tag) { $Tag } else { 'stable' }))

# 【R506 A2】产物清单：图名 / 体积 / SHA256。批次信息只写在这里，不再污染地图名。
# 以后判断「同一逻辑图两次构建是否等价」直接比这张表，不用再翻聊天记录。
function Get-FileSha256([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}
$manifestMaps = @()
foreach ($t in $Types) {
    $mName = if ($StableName) { "all15_$t" } else { "all15_${t}_$Tag" }
    for ($lv = 1; $lv -le 3; $lv++) {
        $mp = "$($mName)_c$lv"
        $mBsp = Join-Path (Join-Path $OutRoot $t) "$mp.bsp"
        $mNav = Join-Path (Join-Path $OutRoot $t) "$mp.nav"
        $manifestMaps += [pscustomobject]@{
            map        = $mp
            type       = $t
            level      = $lv
            bsp_bytes  = if (Test-Path -LiteralPath $mBsp) { (Get-Item -LiteralPath $mBsp).Length } else { 0 }
            bsp_sha256 = Get-FileSha256 $mBsp
            nav_bytes  = if (Test-Path -LiteralPath $mNav) { (Get-Item -LiteralPath $mNav).Length } else { 0 }
            nav_sha256 = Get-FileSha256 $mNav
        }
    }
}
$manifestPath = Join-Path $reportDir 'build_manifest.json'
$manifest = [pscustomobject]@{
    schema       = 1
    batch        = (Get-Date -Format 'yyyyMMdd-HHmmss')
    stable_names = $StableName
    tag          = $Tag
    out_root     = $OutRoot
    no_compile   = [bool]$NoCompile
    nav_generate = [bool]$NavGenerate
    maps         = $manifestMaps
    generated_at = (Get-Date).ToString('o')
}
$manifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $manifestPath -Encoding UTF8

$payload = [pscustomobject]@{
    tag          = $Tag
    stable_names = $StableName
    out_root     = $OutRoot
    no_compile   = [bool]$NoCompile
    reuse        = [bool]$ReuseArtifacts
    nav_generate = [bool]$NavGenerate
    types        = $Types
    results      = $results
    ok           = $okCount
    total_sec    = $total
    failed       = $failed
    generated_at = (Get-Date).ToString('o')
}
$payload | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $jsonPath -Encoding UTF8
Write-Host "汇总报告：$jsonPath" -ForegroundColor DarkGray
Write-Host "产物清单：$manifestPath（$($manifestMaps.Count) 张图）" -ForegroundColor DarkGray

# 任一类失败则不给出成功退出码，避免上层误判
if ($failed.Count -gt 0) {
    Write-Host ("失败类型：" + ($failed -join ', ')) -ForegroundColor Red
    exit 1
}
exit 0
