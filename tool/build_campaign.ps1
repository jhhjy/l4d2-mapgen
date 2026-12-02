# =====================================================================
# build_campaign.ps1 —— 城市地图"战役化"批量生成器
# =====================================================================
# 背景：单张城市图撞引擎上限（实测 291m 满城 = 平面 5.4 万 / 顶点 13 万 /
#       笔刷 7139，三项全超）。231m 是编译实测的安全水位（平面 30695、
#       笔刷 3957、BSP 9MB、vbsp 6 秒通过）。
#
# 设计：把一座大城拆成若干"关卡"，每关一张 BSP，用 changelevel 串联。
#       - skyscraper_c1/c2/c3 = 高楼线：街区入口 -> 楼群核心 -> 天台终局
#       - metro_c1/c2/c3      = 地铁线：入口 -> 隧道段 -> 枢纽站（二期）
#       - island_c1/c2/c3     = 海岛线：沉船湾 -> 山脊 -> 灯塔
#       - wheat_c1            = 麦田单图：农舍 + 谷仓 + 麦田 + 土路
#       关与关之间不做几何连续（changelevel 本来就是换图），只保证叙事前进。
#
# 每关参数：radius 110（约 231m 见方）、max-brushes 4200（硬闸门，超了自动
#       裁剪次要要素）、no-floor-detail（关楼层细节，省平面）。
#
# 用法：
#   pwsh -File build_campaign.ps1                  # 默认只跑 skyscraper
#   pwsh -File build_campaign.ps1 -Campaign all    # 两条线都跑
#   pwsh -File build_campaign.ps1 -NoCompile       # 只出 VMF，不调 vbsp
#   pwsh -File build_campaign.ps1 -SkipVis         # 跳过自动 vvis -fast（旧行为）
#   pwsh -File build_campaign.ps1 -OutDir 'maps\_campaign_probe' -NoCompile
#                                                   # 生成到工程内临时目录，不碰 maps\campaign 七图
# =====================================================================

param(
    [ValidateSet('skyscraper', 'metro', 'island', 'wheat', 'all')]
    [string]$Campaign = 'skyscraper',

    [switch]$NoCompile,

    [switch]$SkipVrad,

    # 跳过自动 vvis：默认每关 vbsp 成功后跑 vvis -fast，写出 PVS 再进 vrad。
    # 完整 vvis 在 1600+ portalcluster 的图上要几十分钟，批量生成不实用。
    [switch]$SkipVis,

    # 临时输出目录：相对路径按工程根解析；默认仍是 maps\campaign。
    [string]$OutDir,

    # 允许覆盖已存在的 VMF。默认是不允许的 —— 见下方「防覆盖保护」那段的说明。
    [switch]$Force,

    # 只列战役关卡，不生成（给 GUI/CI 做参数自检）
    [switch]$ListOnly
)

$ErrorActionPreference = 'Stop'

# ---- 固定路径（本机实测）------------------------------------------------
# 用脚本自身位置反推工程根：打包到 dist 后也能找对 tool / maps，
# 不再把 C:\Users\<user>\Documents\agent-workspace\default-workspace 写死。
$Work = Split-Path -Parent $PSScriptRoot
$Tool = Join-Path $Work 'tool'
$Out  = if ($OutDir) {
    $p = if ([IO.Path]::IsPathRooted($OutDir)) { $OutDir } else { Join-Path $Work $OutDir }
    [IO.Path]::GetFullPath($p)
} else {
    Join-Path $Work 'maps\campaign'
}
$Game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$Vbsp = Join-Path $Game 'bin\vbsp.exe'
$Vvis = Join-Path $Game 'bin\vvis.exe'
$Vrad = Join-Path $Game 'bin\vrad.exe'

if (-not (Test-Path $Out)) { New-Item -ItemType Directory -Path $Out -Force | Out-Null }

# ---- 关卡表 -------------------------------------------------------------
# center 用成都天府广场一线（纬度 30.6x，经度 104.0655）；
# 相邻关中心差 0.0021 度纬度 ≈ 232m，正好是每关的边长，便于想象"往北走"。
# next 为空 = 末关，coord2map 会写 changelevel credits。

# 城市线统一视觉口径：predawn 天空 + 晴天 + 450/3800/0.95 深灰雾。
# 这组值来自七图最终实拍（FINAL_STATUS.md）；必须写进生成参数，
# 否则下次 -Force 重生成会把手工定稿的城市视觉覆盖回旧版 dusk/night02。
$CityLook = @(
    '--preset', 'predawn',
    '--weather', 'clear',
    '--skyname', 'sky_l4d_predawn02_hdr',
    '--fog-start', '450',
    '--fog-end', '3800',
    '--fog-color', '124 118 114',
    '--fog-max-density', '0.95'
)

# 海岛线统一白天海风口径：官方 c1_1 天空 + 900/7000 浅海雾。
# 海岛地形必须铺满，不能用城市的 --flat-ground；否则岛、海、灯塔都会被压成一块平板。
$IslandLook = @(
    '--preset', 'day',
    '--weather', 'clear',
    '--skyname', 'sky_l4d_c1_1_hdr',
    '--fog-start', '900',
    '--fog-end', '7000',
    '--fog-color', '180 190 200',
    '--fog-max-density', '0.95',
    '--light-boost', '1.2'
)

# 海岛公共参数：随机程序化地形 + island 风格 + 海面/灯塔/码头。
# 注意 --terrain-style island 是 2026-11-22 新增，旧版 coord2map 不认识；
# 这里和 --island 一起传，缺一不可（前者管地形形状，后者管海/灯塔/船）。
$IslandBase = @(
    '--no-osm',
    '--island',
    '--terrain-source', 'random',
    '--terrain-style', 'island',
    '--terrain-cell', '8',
    '--terrain-amp', '26',
    '--terrain-feature', '160',
    '--route-width', '45',
    '--route-plaza', '55',
    '--city-band', '0',
    '--synth-buildings', '0',
    '--no-interior',
    '--no-vehicles',
    '--no-props',
    '--no-full-material-pool',
    '--no-railings',
    '--no-plazas',
    '--no-lane-marks',
    # 海岛不要城市路灯；照明交给灯塔、码头灯与天空环境光，避免荒岛出现整排市政灯杆。
    '--no-lamps',
    '--material-grass', 'nature/ground_grass02',
    '--material-yard', 'nature/dirt_ext_02',
    '--material-road', 'nature/dirt_ext_02',
    '--tree-density', '0.8',
    '--max-trees', '260',
    '--max-bushes', '400',
    '--max-brushes', '4600'
) + $IslandLook

# 麦田/农场视觉口径：沿用定稿 wheat_c1 的晨雾参数（predawn02 / 3200-14000）。
# 农场必须关掉全量素材池，避免墓园屋顶、断栏杆这类城市零件撒进田里。
$FarmLook = @(
    '--preset', 'predawn',
    '--weather', 'clear',
    '--skyname', 'sky_l4d_predawn02_hdr',
    '--fog-start', '3200',
    '--fog-end', '14000',
    '--fog-color', '210 190 165',
    '--fog-max-density', '1'
)

$FarmBase = @(
    '--no-osm',
    '--farm',
    '--route-shape', 'line',
    '--route-rise', '12',
    '--ending', 'truck',
    '--material-grass', 'nature/ground_grass02',
    '--material-yard', 'nature/dirt_ext_02',
    '--material-road', 'nature/dirt_ext_02',
    '--tree-density', '0.7',
    '--max-trees', '220',
    '--max-bushes', '400',
    '--max-brushes', '5200',
    '--no-full-material-pool'
) + $FarmLook

# 地铁 c2/c3 最终版：只在末站单侧（y 负向）放 3 张 bench_indoor001a 室内大椅，1.5 缩放，yaw 180。
# 默认地铁仍是每站两侧各 3 张 bench001；只有显式加这组参数才切到“末站三椅”。
$MetroLastBench = @(
    '--metro-bench-model', 'models/props_trainstation/bench_indoor001a.mdl',
    '--metro-bench-count', '3',
    '--metro-bench-sides', '1',
    '--metro-bench-scale', '1.5',
    '--metro-bench-spacing', '450',
    '--metro-bench-angles', '0 180 0',
    '--metro-bench-last-only'
)

$Levels = @(
    # ---- 高楼线：地面街区 -> 楼群核心 -> 天台终局 ----
    # 三条都带 --no-osm：OSM 拉不动时每次要白等 20 秒×3，且拉不到就退回合成楼；
    # 当前方向已定为合成楼，直接跳过 OSM 请求。
    # 【11-20 修正 40】原来三关的 levels 是 4/7/9，换算成 3.2 m 层高只有 13/22/29 m，
    # 再被分区限高（住宅 28 / 商业 42）压一刀，实机俯拍就是一片"2~3 层仓库群"，
    # 完全撑不起"高楼线"这三个字。这次：
    #   · levels 提到 12/18/26（≈38/58/83 m），并给 --zone-cap-scale 3 放开限高；
    #   · 树密度从 1.2 砍到 0.2，别让郊区草地盖过街区；
    #   · preset 锁 predawn + 晴天 + predawn02 天空 + 450/3800/0.95 深灰雾，
    #     和七图最终 BSP 的视觉口径一致（旧版的 dusk/night02 已淘汰）；
    #   · interior-ratio 压低，高楼做满室内会把笔刷顶穿 4200 的闸门。
    [pscustomobject]@{
        Campaign = 'skyscraper'; Name = 'skyscraper_c1'
        Center = '30.6495,104.0655'; Radius = 110
        Next = 'skyscraper_c2'; Tag = '街区入口'
        Extra = @('--no-osm', '--default-levels', '12', '--max-height', '120', '--zone-cap-scale', '3', '--force-levels',
                  '--tree-density', '0.2', '--ending', 'bus', '--extra-benches', '2',
                  '--interior-ratio', '0.2') + $CityLook
    }
    [pscustomobject]@{
        Campaign = 'skyscraper'; Name = 'skyscraper_c2'
        Center = '30.6516,104.0655'; Radius = 110
        Next = 'skyscraper_c3'; Tag = '楼群核心'
        # 同样受 t-junction 限制：18 层实测 65544 超限，16 层（51 m）可编译
        Extra = @('--no-osm', '--default-levels', '16', '--max-height', '140', '--zone-cap-scale', '3', '--force-levels',
                  '--tree-density', '0.15', '--ending', 'truck', '--extra-benches', '2',
                  '--interior-ratio', '0.3') + $CityLook
    }
    [pscustomobject]@{
        Campaign = 'skyscraper'; Name = 'skyscraper_c3'
        Center = '30.6537,104.0655'; Radius = 110
        Next = ''; Tag = '天台终局'
        # 楼顶默认就是开的（--no-rooftops 才关），原 --rooftops 是无效传参，已去掉
        # 层数上限定在 16：26 层（83 m）时整图面数 ~18190，vbsp 的 t-junction
        # 缓冲区（65536 indices）会溢出 -> "Too many t-junctions to fix up!" exit=1，
        # 而旧脚本只判 Test-Path，会拿旧 BSP 假装成功（2026-11-20 已加校验闸门）。
        # 实测 16 层（51 m）可编译，BSP 约 5.4 MB，塔楼气势与可编译性在此取得平衡。
        Extra = @('--no-osm', '--default-levels', '16', '--max-height', '120', '--zone-cap-scale', '3', '--force-levels',
                  '--tree-density', '0.12', '--ending', 'helicopter', '--extra-benches', '3',
                  '--interior-ratio', '0.3') + $CityLook
    }

    # ---- 地铁线：整图地下，走 --metro 分支（站厅 4 / 隧道 3 段 / 竖井 2）----
    # 不能用 --maze：那是旧的"单站+固定 1600 隧道"模式，与 --metro 互斥。
    # 也不能用 --no-route：--metro 靠 routePts 每点铺一个站厅，退回矩形就没有路线点了。
    # 地铁也锁 predawn02 天空 + 晴天；但不套城市深雾，保持地下原本的通透感。
    [pscustomobject]@{
        Campaign = 'metro'; Name = 'metro_c1'
        Center = '30.6495,104.0655'; Radius = 110
        Next = 'metro_c2'; Tag = '地铁入口'
        Extra = @('--metro', '--no-terrain', '--default-levels', '1', '--ending', 'train',
                  '--weather', 'clear', '--skyname', 'sky_l4d_predawn02_hdr')
    }
    [pscustomobject]@{
        Campaign = 'metro'; Name = 'metro_c2'
        Center = '30.6516,104.0655'; Radius = 110
        Next = 'metro_c3'; Tag = '隧道段'
        Extra = @('--metro', '--no-terrain', '--default-levels', '1', '--ending', 'train',
                  '--weather', 'clear', '--skyname', 'sky_l4d_predawn02_hdr') + $MetroLastBench
    }
    [pscustomobject]@{
        Campaign = 'metro'; Name = 'metro_c3'
        Center = '30.6537,104.0655'; Radius = 110
        Next = ''; Tag = '枢纽站'
        Extra = @('--metro', '--no-terrain', '--default-levels', '1', '--ending', 'train',
                  '--weather', 'clear', '--skyname', 'sky_l4d_predawn02_hdr') + $MetroLastBench
    }

    # ---- 海岛线：沉船湾 → 山脊穿越 → 灯塔终局 ----
    # 三关都铺满海岛地形；c1 环岛绕行，c2 用路线高差翻过岛脊，c3 在灯塔码头用电台呼叫救生艇。
    # c1/c2 是普通安全屋关（ending door），只有 c3 开 finale-rescue + ending boat。
    # 起点剧情只放视觉道具，不塞自定义触发器；实际撤离仍由官方 trigger_finale 驱动。
    [pscustomobject]@{
        Campaign = 'island'; Name = 'island_c1'
        Center = '30.6495,104.0655'; Radius = 110
        Next = 'island_c2'; Tag = '沉船湾'
        Extra = $IslandBase + @(
            '--route-shape', 'loop',
            '--route-rise', '0',
            '--island-start', 'dock',
            '--ending', 'door',
            '--finale-chance', '0'
        )
    }
    [pscustomobject]@{
        Campaign = 'island'; Name = 'island_c2'
        Center = '30.6516,104.0655'; Radius = 110
        Next = 'island_c3'; Tag = '山脊穿越'
        Extra = $IslandBase + @(
            '--route-shape', 'line',
            '--route-rise', '18',
            '--island-start', 'crash',
            '--ending', 'door',
            '--finale-chance', '0'
        )
    }
    [pscustomobject]@{
        Campaign = 'island'; Name = 'island_c3'
        Center = '30.6537,104.0655'; Radius = 110
        Next = ''; Tag = '灯塔终局'
        Extra = $IslandBase + @(
            '--route-shape', 'line',
            '--route-rise', '8',
            '--island-start', 'dock',
            '--ending', 'boat',
            '--finale-rescue',
            '--finale-chance', '0',
            # 终局把白天换成黄昏，让灯塔光束和海上救援更可读；显式锁天空，避免随机抽到别张图。
            '--preset', 'dusk',
            '--skyname', 'sky_l4d_c2m1_hdr',
            '--fog-start', '700',
            '--fog-end', '6000',
            '--fog-color', '120 124 132',
            '--fog-max-density', '0.98'
        )
    }

    # ---- 麦田线：单图农场，半径 200m，整城压平保留田块与土路 ----
    # 定稿 wheat_c1 的路线是 ±175m 对角、终点卡车；这里保持同一套节奏。
    [pscustomobject]@{
        Campaign = 'wheat'; Name = 'wheat_c1'
        Center = '30.6495,104.0655'; Radius = 200
        Next = ''; Tag = '麦田农场'
        Extra = $FarmBase
    }
)

# ---- 选哪些关 -----------------------------------------------------------
$Sel = if ($Campaign -eq 'all') { $Levels } else { $Levels | Where-Object { $_.Campaign -eq $Campaign } }

if ($ListOnly) {
    $Sel | Select-Object Campaign, Name, Tag, Center, Radius, Next | Format-Table -AutoSize
    Write-Host ("共 {0} 关；输出目录：{1}" -f $Sel.Count, $Out) -ForegroundColor Cyan
    exit 0
}

Write-Host "==== 战役生成：$Campaign（$($Sel.Count) 关）====" -ForegroundColor Cyan
Write-Host "输出目录：$Out" -ForegroundColor Cyan

$Results = @()
foreach ($L in $Sel) {
    Write-Host ""
    Write-Host "[$($L.Name)] $($L.Tag)  center=$($L.Center) radius=$($L.Radius)m" -ForegroundColor Yellow

    $argv = @(
        'coord2map.mjs'
        '--center', $L.Center
        '--radius', "$($L.Radius)"
        '--name',   $L.Name
        '--out-dir', $Out
        '--max-brushes', '5200'
        '--no-floor-detail'
    )
    # 城市图才整城压平；海岛图必须保留地形起伏，否则岛/海岸/灯塔全部被压成平板。
    if ($L.Campaign -ne 'island') { $argv += @('--flat-ground') }
    # 末关不传 --next-map：coord2map 的默认值是空串，会自己写 changelevel credits。
    # 原写法先塞空值再切片删除，绕且易错，这里直接判空。
    if ($L.Next -ne '') { $argv += @('--next-map', $L.Next) }
    foreach ($e in $L.Extra) { $argv += $e }

    # ---- 防覆盖保护（这一条是本脚本最关键的安全阀）----------------------
    # 这个脚本不是「编译现有 VMF」，而是「从 coord2map.mjs 重新生成 VMF」。
    # 一旦跑起来，手工改过的 VMF（targetname / origin / 实体增删）会被整份覆盖，
    # 之前踩过的坑就是：改了 landmark 命名后又跑了一次生成，改动全丢。
    # 所以默认拒绝覆盖已存在的 VMF；确实要重生成时必须显式加 -Force，
    # 加了 -Force 也会先自动留一份带时间戳的备份。
    $vmfTarget = Join-Path $Out "$($L.Name).vmf"
    if ((Test-Path $vmfTarget) -and -not $Force) {
        Write-Host "  !! $($L.Name).vmf 已存在，拒绝覆盖（确需重生成请加 -Force）" -ForegroundColor Red
        $Results += [pscustomobject]@{ Name = $L.Name; Vmf = (Get-Item $vmfTarget).Length; Bsp = 0; Status = 'REFUSED_EXISTING' }
        continue
    }
    if ((Test-Path $vmfTarget) -and $Force) {
        $bak = "$vmfTarget.bak-" + (Get-Date -Format 'yyyyMMdd-HHmmss')
        Copy-Item -LiteralPath $vmfTarget -Destination $bak -Force
        Write-Host ("  已备份 {0}" -f (Split-Path $bak -Leaf)) -ForegroundColor DarkYellow
    }

    Push-Location $Tool
    try {
        $log = & node @argv 2>&1
    } finally {
        Pop-Location
    }
    $log | Select-String -Pattern '地图尺寸|笔刷 |实体 |预估唯一顶点|平面数|尺寸与数量|⚠' |
        ForEach-Object { Write-Host "  $($_.Line.Trim())" }

    $vmf = Join-Path $Out "$($L.Name).vmf"
    if (-not (Test-Path $vmf)) {
        Write-Host "  !! VMF 未生成" -ForegroundColor Red
        $Results += [pscustomobject]@{ Name = $L.Name; Vmf = 0; Bsp = 0; Status = 'VMF_MISSING' }
        continue
    }

    # 【2026-11-22】海岛 c3 的生成器版本会在加载时崩在
    # Setting CBaseAnimating to non-studio model *4。
    # 可加载定稿是 island_c3_spawnfinal.vmf（去动态船/静态发电机/室外出生点）。
    # Demo 输出目录也复用这份定稿，否则新生成的 c3 可能因 brush model *4 崩溃。
    $repairC3 = Join-Path $Work 'maps\campaign\island_c3_spawnfinal.vmf'
    if ($L.Name -eq 'island_c3' -and (Test-Path $repairC3)) {
        Copy-Item -LiteralPath $repairC3 -Destination $vmf -Force
        Write-Host "  c3 使用可加载定稿 island_c3_spawnfinal.vmf（避开 brush model *4 崩溃，保留室外出生点）" -ForegroundColor Green
    }

    $bspSize = 0
    # 城市线视觉闸门：VMF 写盘后先核对 predawn 天空和深雾，避免参数拼错时
    # 又把旧视觉编译成 BSP、还报 OK。发现缺项就停止这一关，不浪费 vbsp 时间。
    if ($L.Campaign -eq 'skyscraper') {
        $rawVmf = Get-Content -LiteralPath $vmf -Raw -Encoding utf8
        $lookChecks = [ordered]@{
            '天空盒 predawn02' = '"skyname"\s+"sky_l4d_predawn02_hdr"'
            '雾起点 450'       = '"fogstart"\s+"450"'
            '雾终点 3800'      = '"fogend"\s+"3800"'
            '雾密度 0.95'      = '"fogmaxdensity"\s+"0\.95"'
            '雾色 124 118 114' = '"fogcolor"\s+"124 118 114"'
        }
        $badLook = @()
        foreach ($k in $lookChecks.Keys) {
            if ($rawVmf -notmatch $lookChecks[$k]) { $badLook += $k }
        }
        if ($badLook.Count -gt 0) {
            Write-Host ("  !! 视觉预设未写入 VMF，缺：{0}" -f ($badLook -join '、')) -ForegroundColor Red
            $Results += [pscustomobject]@{ Name = $L.Name; Vmf = (Get-Item $vmf).Length; Bsp = 0; Status = 'LOOK_MISMATCH' }
            continue
        }
        Write-Host "  视觉预设 OK：predawn02 + 450/3800/0.95 + 124 118 114" -ForegroundColor Green
    }
    # 海岛视觉闸门：确认海面实体、海水材质、灯塔灯都真的写进了 VMF。
    # 海岛最怕“参数传了但图层没生成”，例如 --island 拼错、灯塔被点实体清理删掉。
    if ($L.Campaign -eq 'island') {
        $rawVmf = Get-Content -LiteralPath $vmf -Raw -Encoding utf8
        $islandChecks = [ordered]@{
            '海面实体 island_sea' = '"targetname"\s+"island_sea"'
            '海水材质 dev/ocean'  = '"material"\s+"dev/ocean"'
            '灯塔灯 island_lighthouse_light' = '"targetname"\s+"island_lighthouse_light"'
        }
        $badIsland = @()
        foreach ($k in $islandChecks.Keys) {
            if ($rawVmf -notmatch $islandChecks[$k]) { $badIsland += $k }
        }
        if ($badIsland.Count -gt 0) {
            Write-Host ("  !! 海岛图层缺项：{0}" -f ($badIsland -join '、')) -ForegroundColor Red
            $Results += [pscustomobject]@{ Name = $L.Name; Vmf = (Get-Item $vmf).Length; Bsp = 0; Status = 'LOOK_MISMATCH' }
            continue
        }
        Write-Host "  海岛图层 OK：func_water + dev/ocean + 灯塔灯" -ForegroundColor Green
    }
    if (-not $NoCompile) {
        # 【11-20 修正 54】编译结果必须看退出码 + BSP 时间戳，不能只看文件在不在。
        # 旧写法只判 Test-Path：vbsp 失败时不写文件，磁盘上留着的是上一次的旧 BSP，
        # 于是脚本照样报 "OK / BSP = xx MB"，实际这一夜的改动一个都没进游戏
        # （skyscraper_c3 就是这么被静默跳过的：Too many t-junctions to fix up! exit=1）。
        $bsp = Join-Path $Out "$($L.Name).bsp"
        $beforeTime = if (Test-Path $bsp) { (Get-Item $bsp).LastWriteTime } else { [datetime]::MinValue }
        $vbspLog = & $Vbsp -game (Join-Path $Game 'left4dead2') $vmf 2>&1
        $vbspCode = $LASTEXITCODE
        if ((Test-Path $bsp) -and ((Get-Item $bsp).LastWriteTime -gt $beforeTime)) {
            $bspSize = (Get-Item $bsp).Length
            Write-Host ("  vbsp OK  BSP = {0:N0} B" -f $bspSize) -ForegroundColor Green

            # 【11-22 系统化】默认补 PVS：生成器以前只跑 vbsp+vrad，新图进游戏
            # 没有可见性数据，远处实体/笔刷每帧都可能被绘制。这里每关自动
            # 跑 vvis -fast，用 .prt 生成保守 PVS；失败不阻断出图。
            if (-not $SkipVis) {
                $prt = [IO.Path]::ChangeExtension($bsp, '.prt')
                if (Test-Path -LiteralPath $prt) {
                    $swVis = [Diagnostics.Stopwatch]::StartNew()
                    & $Vvis -game (Join-Path $Game 'left4dead2') -fast $bsp 2>&1 | Out-Null
                    $visCode = $LASTEXITCODE
                    $swVis.Stop()
                    if ($visCode -eq 0 -and (Test-Path -LiteralPath $bsp)) {
                        $bspSize = (Get-Item $bsp).Length
                        Write-Host ("  vvis -fast OK  用时 {0:N1}s，BSP = {1:N0} B" -f $swVis.Elapsed.TotalSeconds, $bspSize) -ForegroundColor Green
                    } else {
                        Write-Host ("  !! vvis -fast 失败（exit={0}），保留无 PVS 的 BSP 继续 vrad" -f $visCode) -ForegroundColor Yellow
                    }
                } else {
                    Write-Host "  !! vvis 跳过：vbsp 没有产出 .prt（检查泄漏或地图太小）" -ForegroundColor Yellow
                }
            }

            if (-not $SkipVrad) {
                # vrad 的 -game 要传游戏根目录（带 left4dead2 子目录会退回 usage），
                # 且不能加 -both。失败不致命（只是光照全亮）。
                & $Vrad -game $Game $bsp 2>&1 | Out-Null
                if (Test-Path -LiteralPath $bsp) { $bspSize = (Get-Item $bsp).Length }
                Write-Host "  vrad 完成" -ForegroundColor Green
            }
        } else {
            $errLine = ($vbspLog | Select-String -Pattern 'Too many|Error|error|leak|LEAK' | Select-Object -Last 1)
            Write-Host ("  !! vbsp 失败（exit={0}，BSP 未更新）：{1}" -f $vbspCode, ($errLine ? $errLine.Line.Trim() : '无错误行')) -ForegroundColor Red
        }
    }

    $Results += [pscustomobject]@{
        Name = $L.Name; Vmf = (Get-Item $vmf).Length; Bsp = $bspSize
        Status = if ($bspSize -gt 0) { 'OK' } elseif ($NoCompile) { 'VMF_ONLY' } else { 'BSP_FAIL' }
    }
}

Write-Host ""
Write-Host "==== 汇总 ====" -ForegroundColor Cyan
$Results | Format-Table -AutoSize Name, Vmf, Bsp, Status
