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
    # 【R513】把「复用已有 NAV」透传到 build_type_campaign.ps1（R503 已在该脚本实现 -NavReuse）。
    # 打开后：同图旧 NAV 的 pak 条目一致就沿用，只对缺失/过期的图重新 nav_generate，
    # 单图可省 6–7 分钟；默认关闭，保持「默认链每张都真生成」。
    [switch]$NavReuse,
    # 【R510】构建管线提速：把内容哈希缓存透传给 build_type_campaign.ps1。
    # 打开后 VMF 与 <map>.assets 都没变的关卡直接跳过 vbsp/vvis/vrad（三阶段各自比边车），
    # 无改动重跑 15 图从十几分钟降到秒级；默认关闭，保证「默认链永远真编译」。
    [switch]$SkipUnchanged,
    # 【R510】批量构建时放行「电梯门面固化失败」的关卡（R506 加的宽松模式）。
    # 门面探针在个别随机布局下四向全 0，严格模式会整类中止；放行时保留 VMF 原样并打告警，
    # 该图电梯门面修复缺失，需要人工复核（G-06）。
    [switch]$ElevatorFixLenient,
    # 【R510】产物清单写到哪。默认仍是 reports\build_manifest.json（现役记录）；
    # 测试/试验批次请显式指向自己的目录，避免把现役清单覆盖成试验产物（本轮踩过）。
    [string]$ManifestPath = '',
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

# ---------------------------------------------------------------------
# 【R516 定案】批量级 game lump 闸门
# 背景：HDR 补齐（bsp_ldr_to_hdr.mjs --ensure）会按 lump 编号重排 BSP，lump 表的 offset
#   重算了，但 lump 35（game lump：静态道具 prps/prpd）条目内部的 fileofs 绝对偏移没回填。
#   引擎于是按旧偏移读静态道具模型名 → 读到 lightmap 字节 → 模型名解析成空串
#   → CModelLoader::FindModel: NULL name → 一进图就 Sys_Error（maze_c2 就是这么挂的）。
# 策略：每类构建完，把这一类所有 BSP 逐张 `--check`；任一张不 consistent 就把这一类判失败，
#   并且不写成功缓存（否则坏产物会被缓存锁死，下次连重建都不做）。
# ---------------------------------------------------------------------
$GamelumpCheck = Join-Path $PSScriptRoot 'fix_bsp_gamelump_offsets.py'

function Test-GameLumpOffsets([string]$Bsp, [string]$Label) {
    if (-not (Test-Path -LiteralPath $GamelumpCheck)) {
        return [pscustomobject]@{ Ok = $false; Line = ("缺少校验工具：{0}" -f $GamelumpCheck) }
    }
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        if (Test-Path -LiteralPath 'C:\Windows\py.exe') {
            $lines = @(& 'C:\Windows\py.exe' -3 $GamelumpCheck --check $Bsp 2>&1 | ForEach-Object { [string]$_ })
        } else {
            $lines = @(& python $GamelumpCheck --check $Bsp 2>&1 | ForEach-Object { [string]$_ })
        }
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
    $hit = @($lines | Where-Object { $_ -match 'GAMELUMP_CHECK' } | Select-Object -First 1)
    $ok = ($code -eq 0) -and ($hit.Count -gt 0) -and ($hit[0] -match 'consistent=True')
    $text = if ($hit.Count -gt 0) { $hit[0].Trim() } else { (@($lines) | Where-Object { $_ }) -join ' | ' }
    return [pscustomobject]@{ Ok = $ok; Line = $text }
}

# ---------------------------------------------------------------------
# 【R510】类型级构建缓存：一次算清「这一类图这次要不要重建」
# ---------------------------------------------------------------------
# 为什么需要类型级：生成器里带随机抽签（天气/布局种子每轮不同），
# 所以「同一命令跑两次」得到的 VMF 字节并不一样——只按 VMF 指纹缓存永远命中不了。
# 真正稳定的输入是：类型 / 图名 / 半径 / 是否要 NAV / 生成器与工具源码。
# 这些没变、三关 BSP（要 NAV 时连 NAV）都在，就整类跳过（不生成、不编译），
# 这正是「每天定时自检」场景想要的：没人改代码，就不该重烧一遍 CPU。
# 想要新的随机布局：换 -Tag、删 <OutRoot>\.buildcache\ 或改任一生成器源码。
function Get-TreeContentHash([string]$Root) {
    if (-not (Test-Path -LiteralPath $Root)) { return '' }
    $exts = @('.mjs', '.js', '.py', '.ps1', '.json', '.nut')
    $lines = @(Get-ChildItem -LiteralPath $Root -Recurse -File -ErrorAction SilentlyContinue |
        Where-Object {
            $exts -contains $_.Extension.ToLower() -and
            $_.FullName -notmatch '\\generated\\' -and
            $_.FullName -notmatch '\\node_modules\\' -and
            $_.FullName -notmatch '\\_cache\\'
        } |
        Sort-Object FullName |
        ForEach-Object { '{0}|{1}|{2}' -f $_.FullName.Substring($Root.Length), $_.Length, $_.LastWriteTimeUtc.Ticks })
    if ($lines.Count -eq 0) { return '' }
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [Text.Encoding]::UTF8.GetBytes(($lines -join "`n"))
        return ([BitConverter]::ToString($sha.ComputeHash($bytes)) -replace '-', '')
    } finally { $sha.Dispose() }
}

$repoRoot = Split-Path -Parent $PSScriptRoot
# 生成器的实际输入：tool 下的脚本 + 仓库 lib 下的共享模块（有就并进来）
$toolHash = Get-TreeContentHash (Join-Path $repoRoot 'tool')
$libHash = Get-TreeContentHash (Join-Path $repoRoot 'lib')
$inputHash = ('{0}-{1}' -f $toolHash, $libHash)
Write-Host ("构建输入指纹：{0}" -f $inputHash.Substring(0, [Math]::Min(24, $inputHash.Length))) -ForegroundColor DarkGray

foreach ($t in $Types) {
    $name = if ($StableName) { "all15_$t" } else { "all15_${t}_$Tag" }
    $dir = Join-Path $OutRoot $t
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    $r = Get-RadiusForType $t

    # 【R510】类型级缓存：输入指纹一致且三关产物齐全 → 整类跳过（不生成、不编译、不打包）
    $cacheDir = Join-Path $OutRoot '.buildcache'
    $cacheFile = Join-Path $cacheDir ("{0}.json" -f $t)
    $useCache = ($SkipUnchanged -and -not $NoCompile -and -not $ReuseArtifacts)
    $wantKey = ''
    if ($useCache) {
        $wantKey = ('{0}|{1}|{2}|{3}|{4}|{5}' -f $inputHash, $t, $name, $r, [bool]$NavGenerate, [bool]$NavReuse)
        $hit = $false
        if (Test-Path -LiteralPath $cacheFile) {
            $old = $null
            try { $old = Get-Content -LiteralPath $cacheFile -Raw | ConvertFrom-Json } catch { $old = $null }
            if ($old -and $old.key -eq $wantKey) {
                $hit = $true
                for ($lv = 1; $lv -le 3; $lv++) {
                    if (-not (Test-Path -LiteralPath (Join-Path $dir ("{0}_c{1}.bsp" -f $name, $lv)))) { $hit = $false; break }
                    if ($NavGenerate -and -not (Test-Path -LiteralPath (Join-Path $dir ("{0}_c{1}.nav" -f $name, $lv)))) { $hit = $false; break }
                }
            }
        }
        if ($hit) {
            $bspHit = @(Get-ChildItem $dir -Filter "${name}_c*.bsp" -File -ErrorAction SilentlyContinue)
            $navHit = @(Get-ChildItem $dir -Filter "${name}_c*.nav" -File -ErrorAction SilentlyContinue)
            $vpkHit = @(Get-ChildItem $dir -Filter "${name}_campaign.vpk" -File -ErrorAction SilentlyContinue)
            Write-Host ("  [缓存] 输入未变、三关产物齐全，整类跳过：{0}" -f $t) -ForegroundColor DarkGray
            $results += [pscustomobject]@{
                Type   = $t
                Name   = $name
                Exit   = 0
                Sec    = 0
                Cached = $true
                BspMb  = if ($bspHit) { [Math]::Round((($bspHit | Measure-Object Length -Sum).Sum) / 1MB, 2) } else { 0 }
                NavMb  = if ($navHit) { [Math]::Round((($navHit | Measure-Object Length -Sum).Sum) / 1MB, 2) } else { 0 }
                VpkMb  = if ($vpkHit) { [Math]::Round($vpkHit[0].Length / 1MB, 2) } else { 0 }
            }
            continue
        }
    }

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
        if ($NavReuse) { $argv += '-NavReuse' }
        if ($ElevatorFixLenient) { $argv += '-ElevatorFixLenient' }
        # 【R510】缓存开关只在「真编译」档位下有意义（-NoCompile / -ReuseArtifacts 本就不编译）
        if ($SkipUnchanged) {
            $argv += '-SkipUnchanged'
            # 类型级缓存判「需要重建」时，旧 VMF 一定还在盘上；加 -Force 让主脚本按
            # 它自己的规则先备份再覆盖，否则会卡在「VMF 已存在，拒绝覆盖」。
            $argv += '-Force'
        }
    }
    if ($r -gt 0) { $argv += @('-Radius', "$r") }

    Write-Host ("`n==== [{0}] {1} ====" -f $t, $name) -ForegroundColor Cyan
    $t0 = Get-Date
    & pwsh @argv
    $code = $LASTEXITCODE
    $sec = [int]((Get-Date) - $t0).TotalSeconds

    # 【R516】game lump 闸门：这一类只要盘上有 BSP，就逐张校验静态道具偏移。
    # 不过闸 → 把退出码改成 4，让本类判失败且不写成功缓存。
    if ($code -eq 0 -and -not $NoCompile) {
        $gBsp = @(Get-ChildItem $dir -Filter "${name}_c*.bsp" -File -ErrorAction SilentlyContinue)
        $badBsp = @()
        foreach ($b in $gBsp) {
            $chk = Test-GameLumpOffsets $b.FullName $b.Name
            Write-Host ("  GAMELUMP {0,-44} {1}" -f $chk.Line, $(if ($chk.Ok) { 'OK' } else { 'FAIL' })) -ForegroundColor $(if ($chk.Ok) { 'DarkGray' } else { 'Red' })
            if (-not $chk.Ok) { $badBsp += $b.Name }
        }
        if ($badBsp.Count -gt 0) {
            Write-Host ("  game lump 偏移不一致（进图必崩），本类判失败：{0}" -f ($badBsp -join ', ')) -ForegroundColor Red
            $code = 4
        }
    }

    # 【R510】成功才写缓存：失败的那类下次仍会重建，不会把坏产物锁死
    if ($code -eq 0 -and $useCache) {
        New-Item -ItemType Directory -Path $cacheDir -Force | Out-Null
        [pscustomobject]@{
            schema       = 1
            key          = $wantKey
            type         = $t
            name         = $name
            nav          = [bool]$NavGenerate
            sec          = $sec
            generated_at = (Get-Date).ToString('o')
        } | ConvertTo-Json | Set-Content -LiteralPath $cacheFile -Encoding UTF8
    }

    # 收集本类产物体积（BSP / NAV / VPK）
    $bsp = @(Get-ChildItem $dir -Filter "${name}_c*.bsp" -File -ErrorAction SilentlyContinue)
    $nav = @(Get-ChildItem $dir -Filter "${name}_c*.nav" -File -ErrorAction SilentlyContinue)
    $vpk = @(Get-ChildItem $dir -Filter "${name}_campaign.vpk" -File -ErrorAction SilentlyContinue)

    $results += [pscustomobject]@{
        Type   = $t
        Name   = $name
        Exit   = $code
        Sec    = $sec
        Cached = $false
        BspMb  = if ($bsp) { [Math]::Round((($bsp | Measure-Object Length -Sum).Sum) / 1MB, 2) } else { 0 }
        NavMb  = if ($nav) { [Math]::Round((($nav | Measure-Object Length -Sum).Sum) / 1MB, 2) } else { 0 }
        VpkMb  = if ($vpk) { [Math]::Round($vpk[0].Length / 1MB, 2) } else { 0 }
    }
    if ($code -ne 0) { $failed += $t }
}

# ---------------- 汇总 ----------------
$total = [int]((Get-Date) - $started).TotalSeconds
Write-Host "`n==== 15 图汇总（共 $($Types.Count) 类） ====" -ForegroundColor Yellow
$results | Format-Table Type, Name, Exit, Sec, Cached, BspMb, NavMb, VpkMb -AutoSize | Out-String | Write-Host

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
$manifestPath = if ($ManifestPath) { $ManifestPath } else { Join-Path $reportDir 'build_manifest.json' }
if ($ManifestPath) {
    $mpDir = Split-Path -Parent $ManifestPath
    if ($mpDir -and -not (Test-Path -LiteralPath $mpDir)) { New-Item -ItemType Directory -Path $mpDir -Force | Out-Null }
}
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
