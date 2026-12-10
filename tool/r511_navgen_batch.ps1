# =====================================================================
# tool/r511_navgen_batch.ps1 —— A4 九图 NAV 体检的批处理驱动器
# =====================================================================
# 来历：R504 已把「nav_generate + 当场体检（nav_trouble_report）」做进
#       tool/nav_generate_map.ps1（-TroubleReport / -SkipPass2IfGeometrySame）。
#       但那份脚本一次只跑一张图，A4 要 island/metro/highrise 各三关，手跑九次
#       既容易漏，也不便于把「每图耗时/退出码/体检判定」落成一份可核对的总账。
#       本脚本只做编排，不复制 navgen 逻辑——真正的开图/键控/体检全部复用
#       nav_generate_map.ps1，避免两套流程漂移。
#
# 为什么用子进程：nav_generate_map.ps1 内部会 Stop-Process / throw，
#       在同一个 PowerShell 会话里跑会把驱动器的状态一起带走；每图起一个
#       独立 pwsh，退出码即结论，驱动器自己不受影响。
#
# 用法：
#   & tool/r511_navgen_batch.ps1 -Maps all15_island_c1 -WaitSeconds 200
#   & tool/r511_navgen_batch.ps1 -Maps @('all15_island_c2','all15_island_c3')
#
# 产物：
#   <WorkRoot>\navgen_batch.jsonl   每图一行 JSON（退出码、耗时、nav 字节、体检判定）
#   <WorkRoot>\navgen_batch.log     人类可读的逐图日志（含子进程最后若干行）
# =====================================================================
[CmdletBinding()]
param(
    # 要跑的地图名列表（与 BSP 文件名一致，不含 .bsp）
    [Parameter(Mandatory = $true)][string[]]$Maps,
    # 源目录：按 <类型>\<图名>.bsp 存放（本轮的源是 _r510\final 的拷贝）
    [string]$SrcRoot = 'D:\L4D2_Work\_r511\navsrc',
    # 工作根：日志与总账放这里
    [string]$WorkRoot = 'D:\L4D2_Work\_r511',
    # 工程根（nav_generate_map.ps1 与 reports\ 都在它下面）
    [string]$ProjectRoot = 'C:\Users\<user>\Documents\agent-workspace\default-workspace',
    # 基准目录：成功的 BSP+NAV 成品写这里，供下一轮 -NavReuse 复用
    [string]$BaselineDir = 'D:\L4D2_Work\baseline',
    # 体检证据目录
    [string]$TroubleOutDir = 'D:\L4D2_Work\_r511\trouble',
    # 单图键控后等待 nav_generate+nav_save 的秒数（大图留足）
    [int]$WaitSeconds = 200,
    # 某图失败后是否继续跑其余图（默认停，避免连续失败烧时间）
    [switch]$ContinueOnError,
    # 【R511】把 nav_generate 挂到游戏命令行而不发合成按键（本机合成键实测进不了游戏）
    [switch]$NavCmdline,
    # 只打印将要执行的命令，不真正启动游戏（自检用）
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$jsonl = Join-Path $WorkRoot 'navgen_batch.jsonl'
$logFile = Join-Path $WorkRoot 'navgen_batch.log'
New-Item -ItemType Directory -Force -Path $WorkRoot | Out-Null
New-Item -ItemType Directory -Force -Path $TroubleOutDir | Out-Null

function Write-Both([string]$Text) {
    # 同时写屏与写盘，保证后台跑的时候事后可查
    Write-Host $Text
    Add-Content -LiteralPath $logFile -Value $Text -Encoding utf8
}

Write-Both ("=== R511 navgen batch START {0} maps={1} ===" -f $stamp, ($Maps -join ','))

$results = @()
foreach ($map in $Maps) {
    # 1) 定位源 BSP：在 SrcRoot 下递归找同名文件（按类型分目录存放）
    $bsp = Get-ChildItem -LiteralPath $SrcRoot -Recurse -Filter "$map.bsp" -File -ErrorAction SilentlyContinue |
           Select-Object -First 1
    if (-not $bsp) {
        Write-Both ("[SKIP] {0}：{1} 下找不到 {0}.bsp" -f $map, $SrcRoot)
        if (-not $ContinueOnError) { break }
        continue
    }
    $navPath = [System.IO.Path]::ChangeExtension($bsp.FullName, '.nav')
    # 已有 NAV 时加 -Force（会先备份），否则脚本会直接拒绝
    $forceArgs = @()
    if (Test-Path -LiteralPath $navPath) { $forceArgs = @('-Force') }

    $argList = @(
        '-NoProfile', '-File', (Join-Path $ProjectRoot 'tool\nav_generate_map.ps1'),
        '-Map', $map,
        '-BspPath', $bsp.FullName,
        '-ProjectRoot', $ProjectRoot,
        '-WaitSeconds', "$WaitSeconds",
        '-TroubleReport',
        '-SkipPass2IfGeometrySame',
        '-PublishBaseline',
        '-BaselineDir', $BaselineDir,
        '-TroubleOutDir', $TroubleOutDir
    ) + $forceArgs
    if ($NavCmdline) { $argList += '-NavCmdline' }

    Write-Both ("[RUN ] {0} bsp={1:N0}B" -f $map, $bsp.Length)
    if ($DryRun) {
        Write-Both ("       pwsh " + ($argList -join ' '))
        continue
    }

    # 2) 子进程执行；退出码即结论
    $t0 = Get-Date
    $outFile = Join-Path $WorkRoot ("navgen_{0}_{1}.out.txt" -f $map, $stamp)
    $p = Start-Process -FilePath 'pwsh' -ArgumentList $argList -PassThru -NoNewWindow `
         -RedirectStandardOutput $outFile -RedirectStandardError ($outFile + '.err')
    $p.WaitForExit()
    $code = $p.ExitCode
    $secs = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)

    # 3) 采集可核对的事实：nav 字节、体检 JSON 路径与判定
    $navBytes = if (Test-Path -LiteralPath $navPath) { (Get-Item -LiteralPath $navPath).Length } else { 0 }
    $trJson = Get-ChildItem -LiteralPath $TroubleOutDir -Filter ("navtrouble_{0}_*.json" -f $map) -File -ErrorAction SilentlyContinue |
              Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $verdict = ''
    if ($trJson) {
        try { $verdict = (Get-Content -LiteralPath $trJson.FullName -Raw | ConvertFrom-Json).verdict } catch { $verdict = 'unparsed' }
    }

    $row = [ordered]@{
        map        = $map
        exit_code  = $code
        elapsed_s  = $secs
        nav_bytes  = $navBytes
        verdict    = $verdict
        bsp_path   = $bsp.FullName
        trouble    = if ($trJson) { $trJson.FullName } else { '' }
        out_file   = $outFile
    }
    ($row | ConvertTo-Json -Compress) | Add-Content -LiteralPath $jsonl -Encoding utf8
    $results += [pscustomobject]$row
    Write-Both ("[DONE] {0} exit={1} {2}s nav={3:N0}B verdict={4}" -f $map, $code, $secs, $navBytes, $verdict)

    if ($code -ne 0) {
        Write-Both ("[FAIL] {0} 退出码 {1}，日志见 {2}" -f $map, $code, $outFile)
        if (-not $ContinueOnError) { break }
    }
}

Write-Both ("=== R511 navgen batch END {0} 成功={1}/{2} ===" -f (Get-Date -Format o),
    @($results | Where-Object { $_.exit_code -eq 0 }).Count, $Maps.Count)
$results | Format-Table map, exit_code, elapsed_s, nav_bytes, verdict -AutoSize | Out-String | ForEach-Object { Write-Both $_ }
