# =====================================================================
# tool/r516_smoke15.ps1 —— 15 图进图冒烟批量闸门（串行，单实例）
# =====================================================================
# 流程（严格串行，同一时刻只允许一个游戏实例）：
#   ① 预检：对每张 BSP 跑 fix_bsp_gamelump_offsets.py --check，任一不 consistent 直接整批失败；
#   ② 逐图调 r516_loadsmoke2.ps1（标题判据版），记录 verdict；
#   ③ 输出汇总表 + summary.json。
#
# 用法：
#   & tool\r516_smoke15.ps1 -SrcRoot D:\L4D2_Work\_r516\build_fixed -Tag gamelump_fixed
# 退出码：0 = 15/15 PASS，2 = 有图未过
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$SrcRoot,
    [string]$Tag = 'smoke15',
    [string]$OutDir = 'D:\L4D2_Work\_r516\smoke',
    [int]$WaitSeconds = 45,
    [int]$SettleSeconds = 8,
    # 只跑指定的图（逗号分隔，便于失败重跑）
    [string]$OnlyMaps = ''
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

$ToolDir = Split-Path -Parent $PSCommandPath
$WsRoot = Split-Path -Parent $ToolDir
$FixTool = Join-Path $ToolDir 'fix_bsp_gamelump_offsets.py'
$SmokeTool = Join-Path $ToolDir 'r516_loadsmoke2.ps1'
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$BatchLog = Join-Path $OutDir ("smoke15_{0}_{1}.log" -f $Tag, $Stamp)
$SummaryJson = Join-Path $OutDir ("smoke15_{0}_{1}.json" -f $Tag, $Stamp)

function Say([string]$m) { Write-Host $m; $m | Out-File -LiteralPath $BatchLog -Append -Encoding utf8 }

# —— 枚举 15 张图（保持 campaign/关卡顺序）——
$pairs = New-Object System.Collections.Generic.List[object]
foreach ($camp in @('island', 'wheat', 'maze', 'highrise', 'metro')) {
    foreach ($lvl in @('c1', 'c2', 'c3')) {
        $map = "all15_${camp}_${lvl}"
        $p = Join-Path (Join-Path $SrcRoot $camp) ("$map.bsp")
        if (-not (Test-Path -LiteralPath $p)) { throw ("缺图：{0}" -f $p) }
        $pairs.Add([pscustomobject]@{ Map = $map; Bsp = $p; Campaign = $camp })
    }
}
if (-not [string]::IsNullOrWhiteSpace($OnlyMaps)) {
    $want = @($OnlyMaps.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    $pairs = @($pairs | Where-Object { $want -contains $_.Map })
}
Say ("BATCH tag={0} src={1} maps={2}" -f $Tag, $SrcRoot, $pairs.Count)
Say ("LOG={0}" -f $BatchLog)

# —— ① 预检 game lump 偏移 ——
$preOk = $true
$preRows = @()
foreach ($it in $pairs) {
    $out = & py -3 $FixTool --check $it.Bsp 2>&1 | Out-String
    $line = ($out -split "`r?`n" | Where-Object { $_ -match 'GAMELUMP_CHECK' } | Select-Object -First 1)
    if (-not $line) { $line = 'GAMELUMP_CHECK <无输出>' }
    $ok = ($line -match 'consistent=True')
    if (-not $ok) { $preOk = $false }
    $preRows += [pscustomobject]@{ Map = $it.Map; Check = $line.Trim(); Ok = $ok }
    Say ("PRECHECK {0,-20} {1}" -f $it.Map, $line.Trim())
}
$preRows | ConvertTo-Json -Depth 4 | Out-File -LiteralPath ($SummaryJson + '.precheck') -Encoding utf8
if (-not $preOk) {
    Say 'PRECHECK_FAILED=1 整批判失败（先修 game lump 偏移再跑冒烟）'
    exit 2
}
Say 'PRECHECK_OK=1'

# —— ② 逐图冒烟（串行，单实例）——
$rows = @()
$i = 0
# 注意：PowerShell 变量名大小写不敏感，绝不能在循环里写 $outDir = Join-Path $OutDir $Tag，
# 那会自我引用、每轮多套一层目录（R516 实际踩过：产物散落到 gamelump_fixed\gamelump_fixed\…）。
$mapOutDir = Join-Path $OutDir $Tag
foreach ($it in $pairs) {
    $i++
    Say ("===== [{0}/{1}] {2} =====" -f $i, $pairs.Count, $it.Map)
    & $SmokeTool -Map $it.Map -Bsp $it.Bsp -Tag $Tag -OutDir $mapOutDir `
        -WaitSeconds $WaitSeconds -SettleSeconds $SettleSeconds 2>&1 |
        ForEach-Object { Write-Host $_; $_ | Out-File -LiteralPath $BatchLog -Append -Encoding utf8 }
    $code = $LASTEXITCODE
    # 找本轮最新 json
    $j = Get-ChildItem -LiteralPath $mapOutDir -Filter ("smoke_{0}_{1}_*.json" -f $it.Map, $Tag) -File -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $v = 'UNKNOWN'; $pass = $false; $jsonPath = ''
    if ($j) {
        $jsonPath = $j.FullName
        $o = Get-Content -LiteralPath $j.FullName -Raw | ConvertFrom-Json
        $v = $o.verdict; $pass = [bool]$o.pass
    }
    $rows += [pscustomobject]@{
        Map = $it.Map; Verdict = $v; Pass = $pass; ExitCode = $code; Json = $jsonPath
    }
    Say ("RESULT {0,-20} verdict={1} pass={2} exit={3}" -f $it.Map, $v, $pass, $code)
    # 每图之间强制留白，确认进程与 addons 已归零再进下一张
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    $p = @(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count
    # 注意：Join-Path 必须给 -ChildPath，只传一个路径会抛「missing mandatory parameters」
    $addonDir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons'
    $nh = @(Get-ChildItem -LiteralPath $addonDir -Filter '*.vpk.navhold' -File -ErrorAction SilentlyContinue).Count
    Say ("GATE procs={0} navhold={1}" -f $p, $nh)
}

# —— ③ 汇总 ——
$passN = @($rows | Where-Object { $_.Pass }).Count
Say '================ SUMMARY ================'
foreach ($r in $rows) { Say ("{0,-20} {1,-12} {2}" -f $r.Map, $r.Verdict, $(if ($r.Pass) { 'PASS' } else { 'FAIL' })) }
Say ("TOTAL pass={0}/{1}" -f $passN, $rows.Count)
$payload = [ordered]@{
    tag = $Tag; src = $SrcRoot; stamp = $Stamp
    total = $rows.Count; pass = $passN
    precheck_ok = $preOk; precheck = $preRows
    rows = $rows; log = $BatchLog
}
$payload | ConvertTo-Json -Depth 6 | Out-File -LiteralPath $SummaryJson -Encoding utf8
Say ("SUMMARY_JSON={0}" -f $SummaryJson)
if ($passN -ne $rows.Count) { exit 2 }
