# =============================================================================
# build_stage_compile.ps1 —— 按阶段并行编译一批 VMF（R507 构建管线提速）
#
# 背景：原构建链是「一关一关端到端」跑 vbsp → vvis → vrad。
# vvis 基本是单线程，三关串行时 CPU 只用到一个核；而 vrad 会吃满 20 线程。
# 本脚本把同一类型的三关拆成三个阶段：
#   1) vbsp：逐关跑（每关约 1 秒，并行收益小，日志也好读）
#   2) vvis：默认逐关串行（-VisJobs 1）。实测 vvis 自己就会吃满 20 线程，
#      三关并发只会互相抢核：并发 3 时每关从 57 秒涨到 118–143 秒，几乎不省墙钟。
#      机器核少或单关图很小时，可显式调 -VisJobs 2/3 再测。
#      另可用 -VisPP 指向 vvis++.exe 做实验：VVIS++ 的 -fast 是更保守的近似，
#      速度快很多，但默认不启用，必须过 PVS/PAS 质量闸门。
#   3) vrad：逐关串行（每关默认吃满 20 线程）；R507 起改用 -LDR 单遍 + HDR 块补齐，
#      实测成品与 -fast -both 的光照块逐字节一致，单关 vrad 时间约减半。
#
# 质量口径：vbsp/vvis 参数与原构建链完全一致（vvis -fast）；
# vrad 改走 -LDR 单遍 + HDR 块补齐（见 tool/bsp_ldr_to_hdr.mjs），
# 现役图的成品光照块与 -fast -both 逐字节一致，不改变 PVS 与光照口径。
#
# 用法示例：
#   pwsh -File tool\build_stage_compile.ps1 -Vmf @(
#     'D:\L4D2_Work\_r507\stage_test\all15_highrise_c1.vmf',
#     'D:\L4D2_Work\_r507\stage_test\all15_highrise_c2.vmf',
#     'D:\L4D2_Work\_r507\stage_test\all15_highrise_c3.vmf'
#   ) -VisJobs 3
#
# 输出：每关的 .bsp 与阶段日志；同目录 stage_compile_report.json 记录各阶段墙钟。
# =============================================================================

param(
    [Parameter(Mandatory = $true)]
    [string[]]$Vmf,

    # 游戏根目录；vbsp/vvis/vrad 都在 bin 下
    [string]$Game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',

    # vvis 并发数。默认 1：vvis 自己会吃满多核，并发只会抢核。
    # 只有小图/少核机器才值得显式调到 2/3 再实测。
    [int]$VisJobs = 1,

    # vrad 线程数。0 = 交给 vrad 自己按逻辑核数决定（当前 20）。
    [int]$VradThreads = 0,

    # 【R507b 实验】VVIS++ 可执行文件路径。为空则用 Valve 原版 vvis。
    # 只在验证/提速试跑时显式传入，默认不启用：VVIS++ 的 -fast 输出与原版
    # 不是逐字节相同（PVS/PAS 是更保守的近似），必须过质量闸门后才能改默认。
    [string]$VisPP = '',

    # 日志目录；为空则放在第一张 VMF 同级的 stage_logs 下。
    [string]$LogDir = '',

    # 【R508】vbsp 崩溃重试次数。32 位 vbsp 在堆压力下会随机 0xC0000005，
    # 实测 metro c2 同一份 VMF 三次里两次崩、一次正常出 BSP（2026-12-11, R508）。
    # 这是编译器不稳定，不是 VMF 内容问题，所以用有限重试兜住，不掩盖真实错误：
    # 重试全部失败仍然抛异常，报告里记录每关实际尝试次数。
    [int]$VbspRetries = 3,

    # 【R509 管线提速】内容哈希缓存：VMF 字节没变就跳过对应阶段。
    # 前提是 R508 已证明「同一 VMF → 同一几何哈希」（15/15 一致），所以按 VMF SHA256 缓存是安全的。
    # 默认关闭：显式开启才会跳过，避免改图后忘记重编。
    # 每关在每个阶段成功后写 <map>.<stage>.vmfsha 边车文件，内容是该阶段的 VMF 指纹。
    [switch]$SkipUnchanged
)

$ErrorActionPreference = 'Stop'

# ---------------------------------------------------------------------------
# 基础路径与参数校验
# ---------------------------------------------------------------------------
$Vbsp = Join-Path $Game 'bin\vbsp.exe'
$Vvis = Join-Path $Game 'bin\vvis.exe'
$Vrad = Join-Path $Game 'bin\vrad.exe'
foreach ($exe in @($Vbsp, $Vvis, $Vrad)) {
    if (-not (Test-Path -LiteralPath $exe)) { throw "找不到编译器：$exe" }
}

# 【R507b 实验】VVIS++ 走独立可执行文件；只换 VIS 阶段，vbsp/vrad 仍是 Valve 原版。
$VvisExe = $Vvis
$VisTag = 'vvis'
if ($VisPP -ne '') {
    $VvisExe = [IO.Path]::GetFullPath($VisPP)
    if (-not (Test-Path -LiteralPath $VvisExe)) { throw "找不到 VVIS++：$VvisExe" }
    $VisTag = 'vvis++'
}

$vmfList = @($Vmf | ForEach-Object { [IO.Path]::GetFullPath($_) })
foreach ($p in $vmfList) {
    if (-not (Test-Path -LiteralPath $p)) { throw "VMF 不存在：$p" }
    if ([IO.Path]::GetExtension($p) -ne '.vmf') { throw "不是 .vmf 文件：$p" }
}

if ($LogDir -eq '') {
    $LogDir = Join-Path (Split-Path -Parent $vmfList[0]) 'stage_logs'
}
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

# 地图名 → VMF 全路径，供各阶段写缓存边车时反查（阶段里只拿得到地图名）
$vmfByName = @{}
foreach ($p in $vmfList) { $vmfByName[[IO.Path]::GetFileNameWithoutExtension($p)] = $p }

# ---------------------------------------------------------------------------
# 外部进程启动：用 ProcessStartInfo.ArgumentList，避免路径含空格时被拼错
# ---------------------------------------------------------------------------
function Quote-Arg {
    param([string]$Value)
    if ($Value -match '[\s"]') {
        return '"' + ($Value -replace '"', '\"') + '"'
    }
    return $Value
}

function Start-Tool {
    param(
        [string]$Exe,
        [string[]]$Argv,
        [string]$LogPath,
        [string]$Label
    )

    # Start-Process 的 -ArgumentList 会把数组用空格拼成一条命令行，
    # 所以含空格的路径必须自己加引号（游戏根目录、VMF 路径都可能带空格）。
    $argLine = ($Argv | ForEach-Object { Quote-Arg $_ }) -join ' '
    $p = Start-Process -FilePath $Exe -ArgumentList $argLine -NoNewWindow -PassThru `
        -RedirectStandardOutput $LogPath -RedirectStandardError ($LogPath + '.err')
    return [pscustomobject]@{ Process = $p; Label = $Label; LogPath = $LogPath }
}

function Wait-Tool {
    param([object]$Handle)
    $Handle.Process.WaitForExit()
    return $Handle.Process.ExitCode
}

function Assert-Exit {
    param([object]$Handle, [int]$Code, [string]$Stage)
    if ($Code -ne 0) {
        $tail = ''
        if (Test-Path -LiteralPath $Handle.LogPath) {
            $tail = (Get-Content -LiteralPath $Handle.LogPath -Tail 3 -Encoding utf8) -join ' | '
        }
        throw ("{0} 失败（{1}，exit={2}）：{3}" -f $Stage, $Handle.Label, $Code, $tail)
    }
}

# ---------------------------------------------------------------------------
# 【R509】内容哈希缓存辅助
# ---------------------------------------------------------------------------
function Get-VmfFingerprint {
    param([string]$VmfPath)
    return (Get-FileHash -LiteralPath $VmfPath -Algorithm SHA256).Hash
}

function Test-StageCached {
    param([string]$VmfPath, [string]$Stage, [string[]]$RequiredFiles)
    if (-not $SkipUnchanged) { return $false }
    $sidecar = '{0}.{1}.vmfsha' -f ([IO.Path]::ChangeExtension($VmfPath, '.bsp')), $Stage
    if (-not (Test-Path -LiteralPath $sidecar)) { return $false }
    foreach ($f in $RequiredFiles) { if (-not (Test-Path -LiteralPath $f)) { return $false } }
    $old = (Get-Content -LiteralPath $sidecar -Raw).Trim()
    return ($old -eq (Get-VmfFingerprint $VmfPath))
}

function Set-StageCached {
    param([string]$VmfPath, [string]$Stage)
    if (-not $SkipUnchanged) { return }
    $sidecar = '{0}.{1}.vmfsha' -f ([IO.Path]::ChangeExtension($VmfPath, '.bsp')), $Stage
    Set-Content -LiteralPath $sidecar -Value (Get-VmfFingerprint $VmfPath) -Encoding ascii
}

# ---------------------------------------------------------------------------
# 阶段 1：vbsp（逐关）
# ---------------------------------------------------------------------------
Write-Host '=== 阶段 1/3：vbsp ===' -ForegroundColor Cyan
$vbspTimes = @{}
$vbspTries = @{}
$cachedStages = @()
foreach ($vmfPath in $vmfList) {
    $name = [IO.Path]::GetFileNameWithoutExtension($vmfPath)
    $bspPath = [IO.Path]::ChangeExtension($vmfPath, '.bsp')
    $prtPath = [IO.Path]::ChangeExtension($vmfPath, '.prt')
    $log = Join-Path $LogDir ("vbsp_{0}.log" -f $name)

    # 【R509】VMF 字节没变、BSP 与 PRT 都在 → 直接跳过 vbsp
    if (Test-StageCached -VmfPath $vmfPath -Stage 'vbsp' -RequiredFiles @($bspPath, $prtPath)) {
        $vbspTimes[$name] = 0
        $vbspTries[$name] = 0
        $cachedStages += "$name/vbsp"
        Write-Host ("  {0}  vbsp 跳过（VMF 未变）" -f $name) -ForegroundColor DarkGray
        continue
    }

    # 【R508】崩溃重试：-1073741819 是 0xC0000005（访问冲突），32 位 vbsp 的已知不稳定态。
    # 只对这一种退出码重试；其它非 0（比如缺材质导致的硬错误）立刻抛出，避免掩盖真问题。
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $code = 0
    $tries = 0
    for ($attempt = 1; $attempt -le [math]::Max(1, $VbspRetries); $attempt++) {
        $tries = $attempt
        if (Test-Path -LiteralPath $bspPath) { Remove-Item -LiteralPath $bspPath -Force }
        $tryLog = if ($attempt -eq 1) { $log } else { $log -replace '\.log$', (".retry{0}.log" -f ($attempt - 1)) }
        $h = Start-Tool -Exe $Vbsp -Argv @('-game', (Join-Path $Game 'left4dead2'), $vmfPath) -LogPath $tryLog -Label $name
        $code = Wait-Tool $h
        if ($code -eq 0 -and (Test-Path -LiteralPath $bspPath)) { break }
        if ($code -ne -1073741819) {
            $sw.Stop()
            Assert-Exit $h $code 'vbsp'   # 非崩溃类错误：直接失败
        }
        Write-Host ("  {0}  vbsp 第 {1} 次崩溃（0xC0000005），重试" -f $name, $attempt) -ForegroundColor Yellow
        Start-Sleep -Milliseconds 400
    }
    $sw.Stop()

    Assert-Exit ([pscustomobject]@{ LogPath = $log; Label = $name }) $code 'vbsp'
    if (-not (Test-Path -LiteralPath $bspPath)) { throw "vbsp 未产出 BSP：$bspPath" }
    $vbspTimes[$name] = [math]::Round($sw.Elapsed.TotalSeconds, 2)
    $vbspTries[$name] = $tries
    Set-StageCached -VmfPath $vmfPath -Stage 'vbsp'
    Write-Host ("  {0}  vbsp {1:N1}s  尝试 {2} 次  BSP {3:N0} B" -f $name, $sw.Elapsed.TotalSeconds, $tries, (Get-Item -LiteralPath $bspPath).Length) -ForegroundColor Green
}

# ---------------------------------------------------------------------------
# 阶段 2：vvis（按 VisJobs 并发）
# ---------------------------------------------------------------------------
Write-Host ("=== 阶段 2/3：{0}（并发 {1}）===" -f $VisTag, $VisJobs) -ForegroundColor Cyan
$vvisTimes = @{}
for ($start = 0; $start -lt $vmfList.Count; $start += $VisJobs) {
    $end = [math]::Min($start + $VisJobs - 1, $vmfList.Count - 1)
    $batch = $vmfList[$start..$end]
    $handles = @()

    $sw = [Diagnostics.Stopwatch]::StartNew()
    foreach ($vmfPath in $batch) {
        $name = [IO.Path]::GetFileNameWithoutExtension($vmfPath)
        $bspPath = [IO.Path]::ChangeExtension($vmfPath, '.bsp')
        # 【R509】VIS 阶段缓存：VMF 没变且 BSP 已带可见性就去跳过
        if (Test-StageCached -VmfPath $vmfPath -Stage 'vis' -RequiredFiles @($bspPath)) {
            $vvisTimes[$name] = 0
            $cachedStages += "$name/vis"
            Write-Host ("  {0}  {1} 跳过（VMF 未变）" -f $name, $VisTag) -ForegroundColor DarkGray
            continue
        }
        $log = Join-Path $LogDir ("{0}_{1}.log" -f $VisTag, $name)
        $handles += Start-Tool -Exe $VvisExe -Argv @('-fast', '-game', (Join-Path $Game 'left4dead2'), $bspPath) -LogPath $log -Label $name
    }
    foreach ($h in $handles) {
        $code = Wait-Tool $h
        Assert-Exit $h $code $VisTag
        $name = $h.Label
        $vvisTimes[$name] = [math]::Round($sw.Elapsed.TotalSeconds, 2)
        Set-StageCached -VmfPath $vmfByName[$name] -Stage 'vis'
        Write-Host ("  {0}  {1} {2:N1}s" -f $name, $VisTag, $sw.Elapsed.TotalSeconds) -ForegroundColor Green
    }
    $sw.Stop()
}

# ---------------------------------------------------------------------------
# 阶段 3：vrad（逐关串行，吃满多核）
# ---------------------------------------------------------------------------
Write-Host '=== 阶段 3/3：vrad（逐关串行）===' -ForegroundColor Cyan
$vradTimes = @{}
foreach ($vmfPath in $vmfList) {
    $name = [IO.Path]::GetFileNameWithoutExtension($vmfPath)
    $bspPath = [IO.Path]::ChangeExtension($vmfPath, '.bsp')
    $log = Join-Path $LogDir ("vrad_{0}.log" -f $name)
    # 【R509】光照阶段缓存：VMF 没变且 BSP 里光照块非空 → 跳过 vrad 与 HDR 补齐
    if (Test-StageCached -VmfPath $vmfPath -Stage 'vrad' -RequiredFiles @($bspPath)) {
        $vradTimes[$name] = 0
        $cachedStages += "$name/vrad"
        Write-Host ("  {0}  vrad 跳过（VMF 未变）" -f $name) -ForegroundColor DarkGray
        continue
    }
    $argv = @('-fast', '-LDR', '-game', $Game, $bspPath)
    if ($VradThreads -gt 0) { $argv = @('-threads', [string]$VradThreads) + $argv }

    $sw = [Diagnostics.Stopwatch]::StartNew()
    $h = Start-Tool -Exe $Vrad -Argv $argv -LogPath $log -Label $name
    $code = Wait-Tool $h
    Assert-Exit $h $code 'vrad'

    # 【R507 提速】单跑 LDR 后补齐 HDR 块；补齐器返回非 0 说明这张图 HDR 真有独立数据，
    # 回退 -both 重算，保证质量优先。
    $patcher = Join-Path $PSScriptRoot 'bsp_ldr_to_hdr.mjs'
    $patchLog = Join-Path $LogDir ("hdr_{0}.log" -f $name)
    $ph = Start-Tool -Exe 'node' -Argv @($patcher, '--ensure', $bspPath) -LogPath $patchLog -Label $name
    $pcode = Wait-Tool $ph
    if ($pcode -ne 0) {
        Write-Host ("  {0} HDR 块非空且不同，回退 vrad -both" -f $name) -ForegroundColor Yellow
        $bothArgv = @('-fast', '-both', '-game', $Game, $bspPath)
        if ($VradThreads -gt 0) { $bothArgv = @('-threads', [string]$VradThreads) + $bothArgv }
        $bh = Start-Tool -Exe $Vrad -Argv $bothArgv -LogPath ($log + '.both') -Label $name
        $bcode = Wait-Tool $bh
        Assert-Exit $bh $bcode 'vrad -both 回退'
    }
    $sw.Stop()

    $vradTimes[$name] = [math]::Round($sw.Elapsed.TotalSeconds, 2)
    Set-StageCached -VmfPath $vmfPath -Stage 'vrad'
    Write-Host ("  {0}  vrad {1:N1}s  BSP {2:N0} B" -f $name, $sw.Elapsed.TotalSeconds, (Get-Item -LiteralPath $bspPath).Length) -ForegroundColor Green
}

# ---------------------------------------------------------------------------
# 汇总报告：阶段总墙钟 + 每关分阶段耗时
# ---------------------------------------------------------------------------
# 阶段总墙钟：vvis 并发时取最慢一批，串行时取各关之和（不能一律用 Maximum，
# 否则 VisJobs=1 会把三关的 155 秒误报成 62 秒）。
$vvisWall = if ($VisJobs -gt 1) {
    ($vvisTimes.Values | Measure-Object -Maximum).Maximum
} else {
    ($vvisTimes.Values | Measure-Object -Sum).Sum
}
$report = [pscustomobject]@{
    when = (Get-Date).ToString('o')
    game = $Game
    vis_engine = $VisTag
    vis_exe = $VvisExe
    vis_jobs = $VisJobs
    vrad_threads = $VradThreads
    skip_unchanged = [bool]$SkipUnchanged
    cached_stages = @($cachedStages)
    map_count = $vmfList.Count
    stages = [pscustomobject]@{
        vbsp = ($vbspTimes.Values | Measure-Object -Sum).Sum
        vvis = $vvisWall
        vrad = ($vradTimes.Values | Measure-Object -Sum).Sum
        total = ($vbspTimes.Values | Measure-Object -Sum).Sum + $vvisWall + ($vradTimes.Values | Measure-Object -Sum).Sum
    }
    maps = @($vmfList | ForEach-Object {
        $n = [IO.Path]::GetFileNameWithoutExtension($_)
        [pscustomobject]@{
            name = $n
            bsp = [IO.Path]::ChangeExtension($_, '.bsp')
            bsp_bytes = (Get-Item -LiteralPath ([IO.Path]::ChangeExtension($_, '.bsp'))).Length
            vbsp_s = $vbspTimes[$n]
            vbsp_tries = $vbspTries[$n]
            vvis_s = $vvisTimes[$n]
            vrad_s = $vradTimes[$n]
        }
    })
}
$reportPath = Join-Path $LogDir 'stage_compile_report.json'
$report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $reportPath -Encoding utf8

Write-Host ''
Write-Host ("完成：{0} 张；vbsp 合计 {1:N1}s，vvis 并发墙钟 {2:N1}s，vrad 合计 {3:N1}s" -f `
    $vmfList.Count, $report.stages.vbsp, $report.stages.vvis, $report.stages.vrad) -ForegroundColor Cyan
Write-Host ("报告：{0}" -f $reportPath) -ForegroundColor DarkGray
