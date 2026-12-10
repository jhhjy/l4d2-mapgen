# =============================================================================
# r508_a3_double.ps1 —— A3 判据实跑：15 图各冷构建两遍，比对几何哈希同哈希率
#
# 背景：A3 要求「两次冷构建 bsp_geometry_sha256 同哈希率 ≥ 90%」。
# 现役 15 图的 VMF 已复制到 D:\L4D2_Work\_r507\stage15，本脚本：
#   1) 清掉 stage15 里的 .bsp/.prt，保证是冷构建（保留 .vmf 与 .assets）
#   2) 调 tool\build_stage_compile.ps1 跑第一遍，BSP 拷到 _r508\pass1
#   3) 再清一遍，跑第二遍，拷到 _r508\pass2
#   4) 用 tool\bsp_geometry_hash.mjs --out 各自算哈希，写比对 JSON
#
# 注意：vbsp 是 32 位程序，堆压力下会随机 0xC0000005（R508 实测 metro c2 三次崩两次），
# 所以给 build_stage_compile.ps1 传 -VbspRetries 4，并在报告里记每关尝试次数。
# =============================================================================

param(
    [string]$Stage = 'D:\L4D2_Work\_r507\stage15',
    [string]$Work = 'D:\L4D2_Work\_r508',
    [int]$VbspRetries = 4
)

$ErrorActionPreference = 'Stop'
$repo = $PSScriptRoot | Split-Path -Parent
$compile = Join-Path $PSScriptRoot 'build_stage_compile.ps1'
$hasher = Join-Path $PSScriptRoot 'bsp_geometry_hash.mjs'

New-Item -ItemType Directory -Force -Path $Work | Out-Null
$vmfs = @(Get-ChildItem -LiteralPath $Stage -Filter '*.vmf' | Sort-Object Name | ForEach-Object { $_.FullName })
if ($vmfs.Count -ne 15) { throw "stage15 里应有 15 个 VMF，实际 $($vmfs.Count)" }
Write-Host ("A3 双冷构建：{0} 张，工作目录 {1}" -f $vmfs.Count, $Work) -ForegroundColor Cyan

$passInfo = @{}
foreach ($pass in 1, 2) {
    Write-Host ''
    Write-Host ("===== 第 {0} 遍冷构建 =====" -f $pass) -ForegroundColor Magenta

    # 清冷：删 BSP/PRT 与旧阶段日志（VMF 与 .assets 不动）
    Get-ChildItem -LiteralPath $Stage -Include '*.bsp', '*.prt' -File | Remove-Item -Force
    $logDir = Join-Path $Work ("logs_p{0}" -f $pass)
    if (Test-Path -LiteralPath $logDir) { Remove-Item -LiteralPath $logDir -Recurse -Force }

    $t0 = Get-Date
    & $compile -Vmf $vmfs -VbspRetries $VbspRetries -LogDir $logDir
    $dt = ((Get-Date) - $t0).TotalSeconds
    Write-Host ("第 {0} 遍完成，墙钟 {1:N1}s" -f $pass, $dt) -ForegroundColor Cyan

    $outDir = Join-Path $Work ("pass{0}" -f $pass)
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null
    Get-ChildItem -LiteralPath $Stage -Filter '*.bsp' | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $outDir $_.Name) -Force
    }
    $passInfo[$pass] = [pscustomobject]@{
        wall_s = [math]::Round($dt, 1)
        bsp_count = (Get-ChildItem -LiteralPath $outDir -Filter '*.bsp').Count
        report = Join-Path $logDir 'stage_compile_report.json'
    }
}

# ---- 几何哈希比对 ---------------------------------------------------------
Write-Host ''
Write-Host '===== 几何哈希比对 =====' -ForegroundColor Magenta
$hashFiles = @{}
foreach ($pass in 1, 2) {
    $dir = Join-Path $Work ("pass{0}" -f $pass)
    $out = Join-Path $Work ("hashes_p{0}.json" -f $pass)
    $bsps = @(Get-ChildItem -LiteralPath $dir -Filter '*.bsp' | Sort-Object Name | ForEach-Object { $_.FullName })
    & node $hasher --out $out @bsps | Out-Null
    $hashFiles[$pass] = $out
}

$j1 = Get-Content -LiteralPath $hashFiles[1] -Raw | ConvertFrom-Json
$j2 = Get-Content -LiteralPath $hashFiles[2] -Raw | ConvertFrom-Json

# 兼容几种可能的 JSON 形状：{ maps: [...] } / { files: [...] } / { <name>: {...} }
function Get-HashMap {
    param($Obj)
    $map = @{}
    $arr = $null
    if ($Obj.PSObject.Properties.Name -contains 'maps') { $arr = $Obj.maps }
    elseif ($Obj.PSObject.Properties.Name -contains 'files') { $arr = $Obj.files }
    if ($null -ne $arr) {
        foreach ($f in $arr) {
            # 哈希工具输出的是 file（带 .bsp 后缀），这里统一取不带后缀的地图名做 key
            $raw = if ($f.PSObject.Properties.Name -contains 'file') { $f.file } else { $f.name }
            $map[[IO.Path]::GetFileNameWithoutExtension($raw)] = $f
        }
    } else {
        foreach ($p in $Obj.PSObject.Properties) { $map[$p.Name] = $p.Value }
    }
    return $map
}
$m1 = Get-HashMap $j1
$m2 = Get-HashMap $j2

$rows = @()
$same = 0
foreach ($name in ($m1.Keys | Sort-Object)) {
    $h1 = $m1[$name].geometry_sha256
    if (-not $h1) { $h1 = $m1[$name].geometry }
    $h2 = $m2[$name].geometry_sha256
    if (-not $h2) { $h2 = $m2[$name].geometry }
    $eq = ($h1 -eq $h2)
    if ($eq) { $same++ }
    $rows += [pscustomobject]@{ name = $name; same = $eq; h1 = $h1; h2 = $h2 }
}
$rate = if ($rows.Count -gt 0) { [math]::Round(100.0 * $same / $rows.Count, 1) } else { 0 }

$summary = [pscustomobject]@{
    when = (Get-Date).ToString('o')
    map_count = $rows.Count
    same_hash = $same
    same_rate_pct = $rate
    a3_threshold_pct = 90
    a3_pass = ($rate -ge 90)
    pass1 = $passInfo[1]
    pass2 = $passInfo[2]
    rows = $rows
}
$sumPath = Join-Path $Work 'a3_double_build.json'
$summary | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $sumPath -Encoding utf8

Write-Host ''
foreach ($r in $rows) {
    $flag = if ($r.same) { '同' } else { '异' }
    Write-Host ("  {0,-22} {1}" -f $r.name, $flag) -ForegroundColor $(if ($r.same) { 'Green' } else { 'Yellow' })
}
Write-Host ("同哈希 {0}/{1} = {2}%  A3(≥90%) = {3}" -f $same, $rows.Count, $rate, $summary.a3_pass) -ForegroundColor Cyan
Write-Host ("汇总：{0}" -f $sumPath) -ForegroundColor DarkGray
