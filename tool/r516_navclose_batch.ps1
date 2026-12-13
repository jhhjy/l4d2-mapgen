# =====================================================================
# tool/r516_navclose_batch.ps1 —— 批量把「无 NAV 图」收口成「字典+NAV 就绪」
# =====================================================================
# 每张图四步，全串行（同一时刻只一个游戏实例）：
#   ① navgen：装夹具 BSP → 进图触发 nav_generate → 出 .gen.nav + 引擎写回字典的 .dict.bsp
#   ② dict inject：把 .dict.bsp 里的 stringtable 字典注入正式（已修 game lump）BSP
#   ③ nav patch：按注入后长度重签 NAV 头里的 bsp_size
#   ④ 验证：r516_loadsmoke2.ps1（标题判据）+ r494_nav_gate.py（连通性）
# 任一步失败即跳过该图后续步骤、记录失败原因，继续下一张。
#
# 用法：
#   & tool\r516_navclose_batch.ps1 -Maps all15_maze_c3,all15_wheat_c1
# 依赖的输入目录约定：
#   正式 BSP  : D:\L4D2_Work\_r516\build_fixed\<campaign>\<map>.bsp
#   夹具 BSP  : D:\L4D2_Work\_r516\harness3\<map>.bsp
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string[]]$Maps,
    [string]$FixedRoot = 'D:\L4D2_Work\_r516\build_fixed',
    [string]$HarnessRoot = 'D:\L4D2_Work\_r516\harness3',
    [string]$WorkRoot = 'D:\L4D2_Work\_r516\navclose2',
    [int]$NavgenWait = 200,
    [int]$SmokeWait = 50,
    # 已有 navgen 产物（dict.bsp + gen.nav）时跳过生成，只做注入/重签/验证
    [switch]$SkipNavgen
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

$ToolDir = Split-Path -Parent $PSCommandPath
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
New-Item -ItemType Directory -Force -Path $WorkRoot | Out-Null
$BatchLog = Join-Path $WorkRoot ("navclose_batch_{0}.log" -f $Stamp)
function Say([string]$m) { Write-Host $m; $m | Out-File -LiteralPath $BatchLog -Append -Encoding utf8 }

Say ("BATCH start maps={0}" -f ($Maps -join ','))
$rows = @()

foreach ($m in $Maps) {
    Say ("===== {0} =====" -f $m)
    $camp = ($m -replace '^all15_', '') -replace '_c[123]$', ''
    $cleanBsp = Join-Path (Join-Path $FixedRoot $camp) ("$m.bsp")
    $harness = Join-Path $HarnessRoot ("$m.bsp")
    $w = Join-Path $WorkRoot $m
    New-Item -ItemType Directory -Force -Path $w | Out-Null

    $row = [ordered]@{ map = $m; stage = 'start'; ok = $false; note = ''
        dict_bsp = ''; gen_nav = ''; out_bsp = ''; out_nav = ''
        smoke_verdict = ''; dict_miss = -1; gen = -1; nav_areas = 0; nav_main = 0 }

    try {
        if (-not (Test-Path -LiteralPath $cleanBsp)) { throw "缺正式 BSP：$cleanBsp" }
        if (-not (Test-Path -LiteralPath $harness)) { throw "缺夹具 BSP：$harness" }

        # —— ① navgen ——
        # 注意：不能用 $LASTEXITCODE 判子脚本成败 —— 子脚本成功时不调用 exit，
        # $LASTEXITCODE 会残留上一条原生命令的码（wheat_c2/c3 就因此被误判成失败）。
        # 正确判据是子脚本自己落盘的 JSON 里的 ok 字段。
        $row.stage = 'navgen'
        $navOutDir = Join-Path 'D:\L4D2_Work\_r516\navgen2' $m
        $dictBsp = Join-Path $navOutDir ("$m.dict.bsp")
        $genNav = Join-Path $navOutDir ("$m.gen.nav")
        if ($SkipNavgen) {
            Say '  SKIP_NAVGEN=1（复用已有 dict.bsp / gen.nav）'
            if (-not (Test-Path -LiteralPath $dictBsp)) { throw "缺 dict.bsp：$dictBsp" }
            if (-not (Test-Path -LiteralPath $genNav)) { throw "缺 gen.nav：$genNav" }
        } else {
            & (Join-Path $ToolDir 'r516_navgen_fixed.ps1') -Map $m -HarnessBsp $harness `
                -OutDir $navOutDir -WaitSeconds $NavgenWait 2>&1 |
                ForEach-Object { Say ("  " + $_) }
            $nj = Get-ChildItem -LiteralPath $navOutDir -Filter ("navgen_{0}_*.json" -f $m) -File -ErrorAction SilentlyContinue |
                Sort-Object LastWriteTime -Descending | Select-Object -First 1
            if (-not $nj) { throw 'navgen 未产出 JSON' }
            $no = Get-Content -LiteralPath $nj.FullName -Raw | ConvertFrom-Json
            if (-not $no.ok) { throw ("navgen 失败：{0}" -f $no.verdict) }
        }
        if (-not (Test-Path -LiteralPath $dictBsp)) { throw "navgen 未产出 dict.bsp：$dictBsp" }
        $row.dict_bsp = $dictBsp; $row.gen_nav = $genNav

        # —— ② 字典注入 ——
        $row.stage = 'dict_inject'
        $outBsp = Join-Path $w ("$m.bsp")
        py -3 (Join-Path $ToolDir 'r516_dict_inject.py') --dict-bsp $dictBsp --target $cleanBsp `
            --out $outBsp --audit (Join-Path $w 'dict_inject.json') 2>&1 | ForEach-Object { Say ("  " + $_) }
        if ($LASTEXITCODE -ne 0) { throw '字典注入失败' }
        $row.out_bsp = $outBsp

        # 注入后必须复验 game lump 偏移（注入只改 lump40，但闸门不能省）
        $chk = py -3 (Join-Path $ToolDir 'fix_bsp_gamelump_offsets.py') --check $outBsp 2>&1 | Out-String
        Say ("  " + $chk.Trim())
        if ($chk -notmatch 'consistent=True') { throw '注入后 game lump 偏移不一致' }

        # —— ③ NAV 重签 ——
        $row.stage = 'nav_patch'
        $outNav = Join-Path $w ("$m.nav")
        node (Join-Path $ToolDir 'r512_nav_patch_bspsize.mjs') --nav $genNav --bsp $outBsp --out $outNav 2>&1 |
            ForEach-Object { Say ("  " + $_) }
        if ($LASTEXITCODE -ne 0) { throw 'NAV 重签失败' }
        $row.out_nav = $outNav

        # —— ④ 进图验证（标题判据）——
        $row.stage = 'smoke'
        & (Join-Path $ToolDir 'r516_loadsmoke2.ps1') -Map $m -Bsp $outBsp -Nav $outNav -Tag navclose `
            -OutDir $w -WaitSeconds $SmokeWait -SettleSeconds 10 2>&1 |
            Select-String -Pattern 'VERDICT|NAV nav|CLEANUP' | ForEach-Object { Say ("  " + $_.Line) }
        $sj = Get-ChildItem -LiteralPath $w -Filter ("smoke_{0}_navclose_*.json" -f $m) -File -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if (-not $sj) { throw '冒烟未产出 JSON' }
        $so = Get-Content -LiteralPath $sj.FullName -Raw | ConvertFrom-Json
        $row.smoke_verdict = $so.verdict; $row.dict_miss = $so.missing_dict; $row.gen = $so.generating_nav
        if (-not $so.pass) { throw ("进图验证未过：{0}" -f $so.verdict) }
        if ([int]$so.missing_dict -ne 0) { throw ("字典仍缺失：{0} 次" -f $so.missing_dict) }
        if ([int]$so.generating_nav -ne 0) { throw ("仍触发重生成：{0} 次" -f $so.generating_nav) }

        # —— ⑤ NAV 连通性闸门 ——
        $row.stage = 'nav_gate'
        $gj = Join-Path $w 'nav_gate.json'
        py -3 (Join-Path $ToolDir 'r494_nav_gate.py') $outNav --json $gj 2>&1 | ForEach-Object { Say ("  " + $_) }
        if ($LASTEXITCODE -ne 0) { throw 'NAV 连通性不合格' }
        if (Test-Path -LiteralPath $gj) {
            # r494_nav_gate.py --json 输出的是数组，取第一条
            $g = Get-Content -LiteralPath $gj -Raw | ConvertFrom-Json
            $first = @($g)[0]
            if ($first) { $row.nav_areas = $first.areas; $row.nav_main = [math]::Round($first.main_share * 100, 1) }
        }
        $row.stage = 'done'; $row.ok = $true
    } catch {
        $row.note = $_.Exception.Message
        Say ("  FAIL[{0}] {1}" -f $row.stage, $row.note)
    }
    $rows += [pscustomobject]$row
    Say ("RESULT {0,-20} ok={1} stage={2} {3}" -f $m, $row.ok, $row.stage, $row.note)
    # 每图之间确认现场归零
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    $p = @(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count
    $nh = @(Get-ChildItem -LiteralPath 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons' -Filter '*.vpk.navhold' -File -ErrorAction SilentlyContinue).Count
    Say ("GATE procs={0} navhold={1}" -f $p, $nh)
}

Say '================ SUMMARY ================'
foreach ($r in $rows) { Say ("{0,-20} ok={1,-5} areas={2,-5} main={3}%" -f $r.map, $r.ok, $r.nav_areas, $r.nav_main) }
$okN = @($rows | Where-Object { $_.ok }).Count
Say ("TOTAL ok={0}/{1}" -f $okN, $rows.Count)
$rows | ConvertTo-Json -Depth 5 | Out-File -LiteralPath (Join-Path $WorkRoot ("navclose_batch_{0}.json" -f $Stamp)) -Encoding utf8
if ($okN -ne $rows.Count) { exit 2 }
