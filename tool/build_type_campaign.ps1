# =====================================================================
# build_type_campaign.ps1 —— 五类地图的三关战役构建器
# =====================================================================
# 目的：生成器主输出不再是一张孤立 BSP，而是 c1 -> c2 -> c3 三关战役。
#
# 约定：
#   - 输入地图名 base_name，产出 base_name_c1 / _c2 / _c3；不覆盖现有 15 图资产。
#   - 非迷宫类型调用 tool/coord2map.mjs，三关各跑一次，用 --next-map 写换关。
#   - 迷宫调用 tool/make_maze_alone.py，三关用不同主题/种子，生成后把
#     出口的 changelevel credits 改成下一关；c3 改为同图 game_end.EndGame 原地收尾。
#   - 桥类同理：c1/c2 指向下一关，c3 改为同图 game_end.EndGame，不再依赖第 4 张 credits。
#   - 默认只出 VMF；加 -Compile 才编译 BSP，加 -Package 才打包 VPK。
#   - 加 -ReuseArtifacts（必须配 -Package/-Install）则跳过生成与编译，直接打包输出目录里
#     现成的 BSP/NAV（R326 M1-05b：解决 -Package 重跑生成器、把刚做好的 NAV 作废的老问题）。
#   - 每关 radius 默认：海岛/麦田/迷宫 110m、城市/地铁 120m（R641 正式冻结口径）、
#     桥/邮轮/天空岛 80m（后三者只用于中心偏移）；所有值均已在全链构建中验证。
#   - 【R641】highrise(城市类) 与 metro 的默认参数/种子/中心/半径/后处理已对齐正式终版，
#     冷生成 VMF 与正式交付逐字节一致；城市还会自动注入 16 点 env_cubemap。
#   - 【R642】highrise/metro 加 -Compile 时都不把 --compile 传给 coord2map，而是等
#     cubemap 注入、切洞、门面固化、归一全部完成后，由本脚本统一编译一次。
#   - 【R643】编译前自动部署自制资产：把本轮 <map>.assets 与终版 VMF 引用的仓库
#     自制材质（含 VTF 闭包）/模型/脚本复制到目标 GameDir\left4dead2 并校验缺失=0；
#     目标为隔离/其他 -GameDir 时 -Compile 默认自动部署；目标为默认真实游戏目录时
#     默认跳过写入，确需写入必须显式加 -DeployAssets。
#   - 【R644】island/wheat 也改为延迟统一编译：四类 coord2map 分支均不再把 --compile
#     交给生成器提前编译；六类地图首次编译前都经 Invoke-StageCompileCached 先部署资产，
#     保证干净 GameDir 下的材质表、texinfo 与正式口径一致，且不改变生成 VMF 与默认参数。
#
# 用法示例：
#   pwsh -File tool/build_type_campaign.ps1 -Type highrise -Name nanning_hr -NoCompile
#   pwsh -File tool/build_type_campaign.ps1 -Type metro -Name nanning_metro -Compile
#   pwsh -File tool/build_type_campaign.ps1 -Type maze -Name nanning_maze -NoCompile
# =====================================================================

param(
    # 【R355】新增 cruise（邮轮）/ skyisle（天空岛）两类：走各自的独立生成器
    # tool\gen_cruise.mjs / tool\gen_skyisle.mjs，不经过 coord2map。
    [ValidateSet('island', 'wheat', 'maze', 'highrise', 'metro', 'bridge', 'cruise', 'skyisle')]
    [string]$Type = 'highrise',

    [string]$Name = '',

    # 起始关中心；c2 往北偏移约一个关的边长，c3 再往北。
    [string]$Center = '22.8170,108.3665',

    [int]$Radius = 0,

    [string]$OutDir = 'maps',

    [switch]$Compile,
    # 【R326 M1-05b】复用已编译产物：跳过「生成 VMF + vbsp/vvis/vrad」，直接用输出目录里
    # 现成的 BSP/NAV 打包/安装。与 -Compile 互斥；必须与 -Package 或 -Install 同用。
    [switch]$ReuseArtifacts,
    [switch]$Package,
    [switch]$Install,
    [switch]$NoCompile,
    [switch]$Force,

    # 【R507b 实验】VVIS++ 可执行文件路径。默认空＝用 Valve 原版 vvis。
    # 只有显式传入且过 tool/bsp_vis_compare.py 质量闸门后才允许用于成品；
    # 目前只在 phase/stage 编译器和部分生成器支持，cruise 分支仍走原版。
    [string]$VisPP = '',

    # 生成 NAV（R285 新增，默认关）：每关要单实例启动游戏约 2–4 分钟，三关 6–12 分钟。
    # 必须同时加 -Compile；实际工作由 tool\nav_generate_map.ps1 完成。
    [switch]$NavGenerate,

    # 【R503】NAV 复用（默认关）：几何与上一版基线一致时不启动游戏，直接把基线 NAV 喂给新 BSP。
    # 基线目录按同名存 <Map>.bsp / <Map>.nav，由 nav_generate_map.ps1 -PublishBaseline 维护。
    # 只有「同一张图名」才可能命中——带批次后缀的新名字第一次一定是 NEED，属预期。
    [switch]$NavReuse,
    [string]$NavBaselineDir = 'D:\L4D2_Work\baseline',

    # 【R451】电梯竖井自动切洞：coord2map 出图后若检测到 func_elevator，
    # 调用 tool\r451_cut_holes.py 按其 origin 切 160×160 竖井，让轿厢能真正
    # 穿越楼板升降。不加此开关时行为与旧版完全一致（15 图资产不受影响）。
    [switch]$CutElevatorHoles,

    # 【R461】不可用电梯整组移除（默认关）：顶层「没有静态可踏面」时整组删电梯。
    # 注意 R461 实测到反例——同一井位的 wheat c2 在不同随机布局下，顶层条带时有时无
    # （c2_pre 命中 1、R459/R461 两次新生成均命中 0），启用会误删可用电梯。
    # 因此默认关闭，只在人工确认的图上显式开启；判据升级前不要接进默认链。
    [switch]$DropUnusable,

    # 【R506】R458 电梯门面固化失败时是否放行（默认关＝沿用严格语义，失败即停）。
    # 批量冷构建时开它：门面探针在个别随机布局下四向全 0（判据拿不到可站立面），
    # 这时保留 VMF 原样、只打醒目告警继续出图，避免一张图卡死整轮 15 图；
    # 但该图的电梯门面修复就缺失，必须进队列等人看（G-06）。
    # 【R662】metro 已改为 -x + integrated 只读合规校验，默认也走严格失败；本开关仅显式开启时生效。
    [switch]$ElevatorFixLenient,

    # 【R506 V-05】死物道具静态化（默认关）：VMF 出图后把石头/碎砖/线轴等
    # prop_dynamic 改成 prop_static，省实体预算和动态光照；白名单见 r506_staticize_props.mjs。
    [switch]$StaticizeProps,

    # 【R506 P3/C2】补齐 env_sun（默认关）：15 张图里有 5 张（maze×3、highrise c3、
    # island c3）只有 light_environment 没有可见太阳，天空看起来是平的。
    # 开这个开关会在编译前给缺的图追加一个 env_sun（pitch/angles 抄同图 light_environment）。
    [switch]$EnsureEnvSun,

    [string]$Weather = 'auto',
    [string]$TimeOfDay = 'auto',

    # 【R510】构建管线内容哈希缓存（默认关，不改默认行为）。
    # 打开后：生成器不再在内部编译（不传 --compile），编译统一交给本脚本的
    # Invoke-StageCompileCached；该函数按「VMF 字节 + <map>.assets 目录清单」算指纹，
    # 三个阶段（vbsp / vis / vrad）各自比对边车 <map>.bsp.<stage>.vmfsha，指纹一致且
    # 产物在就跳过该阶段。VMF 或材质脚本真变了，指纹自动失效，不需要人工删文件。
    [switch]$SkipUnchanged,

    # 【R510】vbsp 崩溃重试次数：32 位 vbsp 在堆压力下会随机 0xC0000005（R508 已定案），
    # 只对这一种退出码重试；其它非 0 立刻抛错，避免掩盖真问题。
    [int]$VbspRetries = 3,

    # 【R643】显式允许把自制资产部署到默认真实游戏目录。
    # 默认行为：-GameDir 指向隔离/其他目录时，-Compile/-Package 自动部署到该目标；
    # 目标正好是默认真实游戏目录时默认只跳过写入（保护真实游戏 0 改动），
    # 确需把新自制资产同步进真实游戏时必须显式加 -DeployAssets。
    [switch]$DeployAssets,

    # 【R678】关闭官方检查点转场（仅影响 highrise 类型＝city/highrise）：默认对 c1/c2 检查点关
    # 自动追加 --checkpoint-changelevel（官方 info_changelevel + info_landmark + SPAWN_CHECKPOINT）；
    # 只有显式传 -NoCheckpointChangelevel 才回退旧 trigger_multiple→point_servercommand 链。
    [switch]$NoCheckpointChangelevel,

    # 【R684】关闭地铁末关官方 trigger_finale 终局（仅离开 metro c3 重演旧链时使用）：
    # 默认对 metro 无下一关的 c3 显式传 --finale-rescue --finale-chance 0，
    # 在 coord2map 内走地铁专用官方终局分支（复用末站列车 metro_train_4_1）；
    # 只有显式传 -NoMetroOfficialFinale 才回退旧 finale_end_trigger→game_end 链。
    [switch]$NoMetroOfficialFinale,

    # 【R640】可选 L4D2 游戏根目录：默认仍是本机真实安装路径，行为完全不变；
    # 传入隔离的 fake game 目录即可在无 bin/旧 loose 文件的干净环境里复现全链生成（只出 VMF）。
    [string]$GameDir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
)

$ErrorActionPreference = 'Stop'

# 工程根由脚本位置反推，避免打包/复制后路径写死。
$Work = Split-Path -Parent $PSScriptRoot
$Tool = Join-Path $Work 'tool'
$Out = if ([IO.Path]::IsPathRooted($OutDir)) { $OutDir } else { Join-Path $Work $OutDir }
$Out = [IO.Path]::GetFullPath($Out)
# 【R640】游戏根改为可由 -GameDir 覆盖，并透传给所有生成器（coord2map --game、
# 迷宫/桥 L4D2_GAME 环境变量、cruise/skyisle --game），默认值保持真实游戏不变。
$Game = [IO.Path]::GetFullPath($GameDir)
if (-not (Test-Path -LiteralPath $Game -PathType Container)) {
    throw ("找不到游戏目录：{0}（用 -GameDir 指定 L4D2 安装根目录）" -f $Game)
}
$Vbsp = Join-Path $Game 'bin\vbsp.exe'
$Vrad = Join-Path $Game 'bin\vrad.exe'
# 【R325 生成器修复】vvis 也必须是独立可执行文件（原来整条构建链都没跑 vvis）
$Vvis = Join-Path $Game 'bin\vvis.exe'
# 【R507b 实验】默认空＝原版 vvis；只有显式 -VisPP 才切换，且必须过 VIS 质量闸门。
$VvisExe = $Vvis
$VisTag = 'vvis'
if ($VisPP -ne '') {
    $VvisExe = [IO.Path]::GetFullPath($VisPP)
    if (-not (Test-Path -LiteralPath $VvisExe)) { throw "找不到 VVIS++：$VvisExe" }
    $VisTag = 'vvis++'
}
$Node = 'node'

# 【R643】编译前资产部署开关与默认真实游戏保护：
# - 目标为隔离/其他 -GameDir：-Compile 或 -Package 且非复用模式时自动部署到该目标；
# - 目标为默认真实游戏目录：默认不写入（只打一行提示），必须显式 -DeployAssets 才写入。
$DefaultRealGameRoot = [IO.Path]::GetFullPath('D:\SteamLibrary\steamapps\common\Left 4 Dead 2')
$IsRealGameTarget = ($Game.TrimEnd([char[]]@('\', '/')) -ieq $DefaultRealGameRoot.TrimEnd([char[]]@('\', '/')))
$AssetDeployRequested = [bool]($Compile -or $Package)
$AssetDeployActive = $AssetDeployRequested -and (-not $ReuseArtifacts) -and ((-not $IsRealGameTarget) -or [bool]$DeployAssets)
$AssetDeploySkippedRealGame = $AssetDeployRequested -and (-not $ReuseArtifacts) -and $IsRealGameTarget -and (-not [bool]$DeployAssets)
# 【R648】生成阶段也执行真实游戏只读保护：目标为默认真实游戏且未显式 -DeployAssets/-Install 时，
# 给 coord2map 传 --no-game-write，禁止其在 VMF 生成阶段同步材质/模型/天空盒到游戏 loose；
# 显式 -DeployAssets 或 -Install 才传 --allow-game-write 放行（隔离 GameDir 不受影响，仍可自动部署）。
$CoordMapNoGameWrite = $IsRealGameTarget -and (-not [bool]$DeployAssets) -and (-not [bool]$Install)
$CoordMapAllowGameWrite = $IsRealGameTarget -and (-not $CoordMapNoGameWrite)
$AssetDeployResults = @()
$AssetDeploySkipLogged = $false
# 【R649】打包 staging 的逐图素材闭包清单与已校验的同名冲突记录。
$PackAssetResults = @()
$PackResolvedConflicts = @()
$PackStageRoot = ''
# 【R649】记录本次打包所用 credits.bsp 来源（游戏侧 loose 或仓库夹具；未找到为空）。
$CreditsBspSource = ''

# 【R506 A1】编译前统一 VMF 的 "id"（幂等）：历史上多份 VmfDoc / 注入脚本各从 1 发号，
# 一个 VMF 里 id 1..1601 会各出现 3 次。vbsp 容忍，但 Hammer/HammeRR 会拒收
# "duplicate object ID 1"。归一后 id 必为 1..N 连续唯一，VMF 内无数字 id 互引用，不影响编译结果。
function Invoke-VmfNormalize([string]$Path) {
    $norm = Join-Path $Tool 'vmf_normalize_ids.mjs'
    if (-not (Test-Path -LiteralPath $norm)) {
        Write-Host '  [WARN] 缺少 tool\vmf_normalize_ids.mjs，跳过 id 归一（产物可能被第三方编辑器拒收）' -ForegroundColor Yellow
        return
    }
    $res = & $Node $norm $Path 2>&1
    if ($LASTEXITCODE -ne 0) { throw ("id 归一失败：{0}" -f (($res | Out-String).Trim())) }
    foreach ($line in @($res)) { if ("$line".Trim()) { Write-Host ("  " + $line) -ForegroundColor DarkGray } }
}

# 【R506 V-05】把死物 prop_dynamic 静态化（VMF 级，编译前跑）。白名单与拒收规则在
# tool\r506_staticize_props.mjs 里；vbsp 对「只能用动态实体」的模型会直接删，所以那边必须挡掉。
function Invoke-StaticizeProps([string]$Path) {
    $conv = Join-Path $Tool 'r506_staticize_props.mjs'
    if (-not (Test-Path -LiteralPath $conv)) {
        Write-Host '  [WARN] 缺少 tool\r506_staticize_props.mjs，跳过 prop 静态化' -ForegroundColor Yellow
        return
    }
    $res = & $Node $conv --apply $Path 2>&1
    if ($LASTEXITCODE -ne 0) { throw ("prop 静态化失败：{0}" -f (($res | Out-String).Trim())) }
    foreach ($line in @($res)) { if ("$line".Trim()) { Write-Host ("  " + $line) -ForegroundColor DarkGray } }
}

# 【R506 P3/C2】给缺 env_sun 的图补太阳光晕（VMF 级，编译前跑，幂等：已有就跳过）。
# 只动实体段，不碰刷子；pitch/angles 抄同图 light_environment，保证光晕与光照方向一致。
function Invoke-EnsureEnvSun([string]$Path) {
    $sun = Join-Path $Tool 'r506_inject_env_sun.mjs'
    if (-not (Test-Path -LiteralPath $sun)) {
        Write-Host '  [WARN] 缺少 tool\r506_inject_env_sun.mjs，跳过 env_sun 补齐' -ForegroundColor Yellow
        return
    }
    $res = & $Node $sun --apply $Path 2>&1
    if ($LASTEXITCODE -ne 0) { throw ("env_sun 补齐失败：{0}" -f (($res | Out-String).Trim())) }
    foreach ($line in @($res)) { if ("$line".Trim()) { Write-Host ("  " + $line) -ForegroundColor DarkGray } }
}

# 【R635】迷宫/桥类末关收尾转换：把 point_servercommand 的 changelevel credits 输出
# 替换为同图 game_end.EndGame（VMF 连接用 0x1B 分隔），并补一个唯一 id 的 game_end 实体。
# 这样战役第三关踩出口后原地进入终局结算，不再加载第 4 张 credits 地图。
function Convert-FinaleExitToGameEnd {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$CommandName,
        [Parameter(Mandatory = $true)][string]$EndName
    )
    $raw = [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8)
    $esc = [string][char]0x1b
    $oldConn = $CommandName + $esc + 'Command' + $esc + 'changelevel credits' + $esc + '0' + $esc + '-1'
    $newConn = $EndName + $esc + 'EndGame' + $esc + $esc + '0' + $esc + '-1'
    if ($raw.Contains($newConn)) { return }
    if (-not $raw.Contains($oldConn)) { throw ("终局 VMF 未找到预期的 changelevel credits 连接：{0}（{1}）" -f $Path, $CommandName) }
    # 确认同图 game_end 实体存在；不存在则取当前最大 id + 1 追加到 cameras 段之前
    if ($raw -notmatch ('"targetname"\s+"' + [regex]::Escape($EndName) + '"')) {
        $ids = [regex]::Matches($raw, '"id"\s+"(\d+)"') | ForEach-Object { [int]$_.Groups[1].Value }
        $maxId = 0
        if ($ids.Count -gt 0) { $maxId = ($ids | Measure-Object -Maximum).Maximum }
        $newId = $maxId + 1
        $block = "entity`n{`n`t`"id`" `"$newId`"`n`t`"classname`" `"game_end`"`n`t`"targetname`" `"$EndName`"`n}`n"
        $m = [regex]::Match($raw, '(?m)^cameras\r?\n\{')
        if (-not $m.Success) { throw ("终局 VMF 未找到 cameras 段，无法插入 game_end：{0}" -f $Path) }
        $raw = $raw.Insert($m.Index, $block)
    }
    $raw = $raw.Replace($oldConn, $newConn)
    if ($raw -match 'changelevel credits') { throw ("终局 VMF 仍残留 changelevel credits：{0}" -f $Path) }
    [IO.File]::WriteAllText($Path, $raw, (New-Object System.Text.UTF8Encoding($false)))
}

# ---------------------------------------------------------------------
# 【R516 定案】game lump 偏移闸门（maze_c2 一进图 Sys_Error 的真凶就是这里）
# 事故链：bsp_ldr_to_hdr.mjs 的 HDR 补齐会按 lump 编号重排整个 BSP，lump 表 offset
#   重算了，但 lump 35（game lump：静态道具 prps/prpd）条目内部的 fileofs 绝对偏移
#   没跟着回填 → 引擎按旧偏移读静态道具模型名，实际读到 lightmap 字节，
#   模型名解析成空串 → CModelLoader::FindModel: NULL name → Sys_Error 弹框。
#   15/15 图当时全中招，错位量 60 万～190 万字节（每图不同）。
# 闸门策略：只要做过任何「可能重排 lump」的动作，就立刻校验；不 consistent 直接抛错，
#   让这一类判失败，绝不把坏 BSP 打进 VPK/装进游戏。
# ---------------------------------------------------------------------
$GamelumpCheck = Join-Path $Tool 'fix_bsp_gamelump_offsets.py'

function Assert-GameLumpOffsets {
    param(
        [Parameter(Mandatory = $true)][string]$Bsp,
        [string]$Label = ''
    )
    if (-not (Test-Path -LiteralPath $GamelumpCheck)) {
        throw ("缺少 game lump 校验工具：{0}" -f $GamelumpCheck)
    }
    # 解释器：这个脚本只用 struct/pathlib，任何真实 Python 都行；
    # PATH 上的 python 常是应用商店别名桩，所以优先 py.exe -3。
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
    $okLine = ($hit.Count -gt 0) -and ($hit[0] -match 'consistent=True')
    if ($code -ne 0 -or -not $okLine) {
        $detail = (@($hit) + @($lines) | Where-Object { $_ }) -join ' | '
        throw ("game lump 偏移不一致（HDR 重排后未回填，进图必崩）：{0} {1}`n  实际输出：{2}" -f $Bsp, $Label, $detail)
    }
    if ($hit.Count -gt 0) { Write-Host ("  game lump 闸门 OK  {0}" -f $hit[0].Trim()) -ForegroundColor DarkGray }
}

# 【R507 提速】vrad 的 LDR 与 HDR 两档在现役 15 图里逐字节相同：
#   -fast -both 等于把同一份光照算两遍；先跑 -fast -LDR 只算一遍，
#   再用 tool/bsp_ldr_to_hdr.mjs 把 HDR 块用 LDR 块补齐，成品与 -both 逐字节一致。
#   若某张图的 HDR 块非空且与 LDR 不同（真的有独立 HDR 光照），
#   补齐工具会返回 1，这里回退 -fast -both 重跑，绝不拿质量换速度。
# 【R642】校验 BSP 的 LDR/HDR 光照 lump 非空，防止 vrad 启动失败时静默产出「无光照 BSP」。
# 背景：旧实现用 `Invoke-Native -Quiet | Out-Null` 丢弃了 vrad 退出码，隔离编译环境因缺根 gameinfo.txt
# 导致 vrad 立即退出（exit=1），脚本仍打印「编译完成」，但 BSP 的 LIGHTING/WORLDLIGHTS 全为 0 字节。
function Assert-BspLightingReady([string]$Bsp, [string]$Label) {
    $bytes = [IO.File]::ReadAllBytes($Bsp)
    if ($bytes.Length -lt 1040 -or [Text.Encoding]::ASCII.GetString($bytes, 0, 4) -ne 'VBSP') {
        throw ("BSP 文件头异常，无法校验光照块：{0}" -f $Label)
    }
    # Lump 表从偏移 12 开始，每项 16 字节（offset u32 / length u32 / version u32 / fourcc 4B）
    $ldrLen = [BitConverter]::ToInt32($bytes, 12 + (8 * 16) + 4)
    $hdrLen = [BitConverter]::ToInt32($bytes, 12 + (53 * 16) + 4)
    if ($ldrLen -le 0 -or $hdrLen -le 0) {
        throw ("BSP 光照块为空（LDR={0} B / HDR={1} B），vrad 未真正完成：{2}" -f $ldrLen, $hdrLen, $Label)
    }
    Write-Host ("  光照块校验 OK：LDR={0:N0} B / HDR={1:N0} B" -f $ldrLen, $hdrLen) -ForegroundColor DarkGray
}

function Invoke-VradFast([string]$Bsp, [string]$Label) {
    $ldrTool = Join-Path $Tool 'bsp_ldr_to_hdr.mjs'
    # 【R642】必须检查 vrad 退出码：失败时立刻抛错并带出最后一行诊断，绝不静默继续产出无光照 BSP。
    $ldrRes = Invoke-Native -Exe $Vrad -Argv @('-fast', '-LDR', '-game', $Game, $Bsp) -Capture -Quiet
    if ($ldrRes.Code -ne 0) {
        $tail = ($ldrRes.Lines | Where-Object { $_.Trim() -ne '' } | Select-Object -Last 1)
        throw ("vrad -fast -LDR 失败（exit={0}）：{1}；{2}" -f $ldrRes.Code, $Label, $(if ($tail) { $tail.Trim() } else { '无输出' }))
    }

    $ensureRes = Invoke-Native -Exe $Node -Argv @($ldrTool, '--ensure', $Bsp) -Capture
    if ($ensureRes.Code -ne 0) {
        Write-Host ("  HDR 有独立数据，回退 vrad -both：{0}" -f $Label) -ForegroundColor Yellow
        $bothRes = Invoke-Native -Exe $Vrad -Argv @('-fast', '-both', '-game', $Game, $Bsp) -Capture -Quiet
        if ($bothRes.Code -ne 0) {
            $tail = ($bothRes.Lines | Where-Object { $_.Trim() -ne '' } | Select-Object -Last 1)
            throw ("vrad -fast -both 回退失败（exit={0}）：{1}；{2}" -f $bothRes.Code, $Label, $(if ($tail) { $tail.Trim() } else { '无输出' }))
        }
    }
    # 【R516】--ensure 会重排 lump，必须立刻校验 game lump 偏移是否已回填
    Assert-GameLumpOffsets -Bsp $Bsp -Label $Label
    # 【R642】退出码之外再做成品校验：确认 LDR/HDR 光照数据确实写进 BSP。
    Assert-BspLightingReady -Bsp $Bsp -Label $Label
}

# ---------------------------------------------------------------------
# 【R510】构建阶段内容指纹与缓存边车
# ---------------------------------------------------------------------
# 指纹格式：
#   没有 <map>.assets 目录 → 就是 VMF 的 SHA256（与 R509 的 build_stage_compile.ps1
#     边车格式完全一致，两边可以互相复用同一条缓存记录）；
#   有 <map>.assets 目录 → "<VMF SHA256>-<assets 清单 SHA256 前 16 位>"。
# assets 清单用「相对路径|字节数|最后写入 UTC 刻度」拼行后哈希：
#   材质目录动辄几十 MB，逐个读内容太慢；路径+大小+mtime 足以发现改了/删了/加了文件。
#   这是 R509 报告里点名的缺口——只认 VMF 会漏掉「VMF 没变但材质换了」的静默错误。
function Get-BuildFingerprint([string]$VmfPath) {
    # 【R517 用户拍板】seed 必须进缓存键。
    # 生成器在产出 VMF 时把本次种子写进同名 `<地图>.seed.txt`；这里把它拼进指纹，
    # 于是"换了种子但 VMF 字节恰好相同"（布局参数相同、只有调度顺序变）也不会误命中缓存。
    # 旧产物没有 .seed.txt 时按 'noseed' 处理——指纹必然与旧 sidecar 不同，会重编一次，属预期。
    $seedPath = [IO.Path]::ChangeExtension($VmfPath, '.seed.txt')
    $seedTag = if (Test-Path -LiteralPath $seedPath) { ((Get-Content -LiteralPath $seedPath -Raw) -replace '\s+', '').Trim() } else { 'noseed' }
    $vmfSha = (Get-FileHash -LiteralPath $VmfPath -Algorithm SHA256).Hash
    $vmfSha = ('{0}-seed{1}' -f $vmfSha, $seedTag)
    $assetsDir = Join-Path (Split-Path -Parent $VmfPath) (([IO.Path]::GetFileNameWithoutExtension($VmfPath)) + '.assets')
    if (-not (Test-Path -LiteralPath $assetsDir)) { return $vmfSha }
    $lines = @(Get-ChildItem -LiteralPath $assetsDir -Recurse -File -ErrorAction SilentlyContinue |
        ForEach-Object {
            $rel = $_.FullName.Substring($assetsDir.Length).TrimStart([char[]]@('\', '/'))
            '{0}|{1}|{2}' -f $rel, $_.Length, $_.LastWriteTimeUtc.Ticks
        } | Sort-Object)
    if ($lines.Count -eq 0) { return $vmfSha }
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [Text.Encoding]::UTF8.GetBytes(($lines -join "`n"))
        $assetsSha = ([BitConverter]::ToString($sha.ComputeHash($bytes)) -replace '-', '')
    } finally { $sha.Dispose() }
    return ('{0}-{1}' -f $vmfSha, $assetsSha.Substring(0, 16))
}

function Get-StageSidecarPath([string]$VmfPath, [string]$Stage) {
    return ('{0}.{1}.vmfsha' -f ([IO.Path]::ChangeExtension($VmfPath, '.bsp')), $Stage)
}

function Test-StageCached([string]$VmfPath, [string]$Stage, [string[]]$RequiredFiles) {
    if (-not $SkipUnchanged) { return $false }
    $sidecar = Get-StageSidecarPath $VmfPath $Stage
    if (-not (Test-Path -LiteralPath $sidecar)) { return $false }
    foreach ($f in $RequiredFiles) { if (-not (Test-Path -LiteralPath $f)) { return $false } }
    $old = (Get-Content -LiteralPath $sidecar -Raw).Trim()
    return ($old -eq (Get-BuildFingerprint $VmfPath))
}

function Set-StageCached([string]$VmfPath, [string]$Stage) {
    if (-not $SkipUnchanged) { return }
    Set-Content -LiteralPath (Get-StageSidecarPath $VmfPath $Stage) -Value (Get-BuildFingerprint $VmfPath) -Encoding ascii
}

# 【R643】编译前把本轮自制资产部署到目标 GameDir\left4dead2 并做齐套校验。
# 由 deploy_compile_assets.mjs 负责解析终版 VMF/.assets 的实际引用并核对缺失=0；
# 本函数只负责开关判断、调用、日志透传与 manifest 汇总（供报告审计）。
function Invoke-DeployCompileAssets([string]$Vmf, [string]$Label) {
    if (-not $AssetDeployActive) {
        if ($AssetDeploySkippedRealGame -and -not $script:AssetDeploySkipLogged) {
            Write-Host '  [资产部署] 目标为默认真实游戏目录且未加 -DeployAssets：跳过写入，真实游戏保持 0 改动' -ForegroundColor DarkGray
            $script:AssetDeploySkipLogged = $true
        }
        return
    }
    $deployer = Join-Path $Tool 'deploy_compile_assets.mjs'
    if (-not (Test-Path -LiteralPath $deployer)) { throw "找不到编译前资产部署工具：$deployer" }
    $vmfDir = Split-Path -Parent $Vmf
    $stem = [IO.Path]::GetFileNameWithoutExtension($Vmf)
    $assetsDir = Join-Path $vmfDir ($stem + '.assets')
    $manifest = Join-Path $vmfDir ($stem + '.assetdeploy.json')
    $res = Invoke-Native -Exe $Node -Argv @(
        $deployer, '--vmf', $Vmf, '--assets', $assetsDir, '--repo', $Work,
        '--l4d2', (Join-Path $Game 'left4dead2'), '--manifest', $manifest
    ) -Capture -Quiet
    foreach ($line in $res.Lines) {
        if ("$line".Trim()) { Write-Host ("  " + "$line".Trim()) -ForegroundColor DarkGray }
    }
    if ($res.Code -ne 0) {
        $tail = ($res.Lines | Where-Object { "$_".Trim() } | Select-Object -Last 3) -join ' | '
        throw ("编译前自制资产部署/校验失败（exit={0}）：{1}；{2}" -f $res.Code, $Label, $(if ($tail) { $tail } else { '无输出' }))
    }
    if (Test-Path -LiteralPath $manifest) {
        try {
            $m = Get-Content -LiteralPath $manifest -Raw -Encoding utf8 | ConvertFrom-Json
            $script:AssetDeployResults += [pscustomobject]@{ map = $Label; manifest = $manifest; summary = $m.summary }
        } catch {
            Write-Host ("  [资产部署] 警告：manifest 读取失败（不影响已校验产物）：{0}" -f $manifest) -ForegroundColor Yellow
        }
    }
}

# 【R649】校验同名 VScript 冲突是否只差生成器写入的 Seed hint 两行：
# 三关共用同一个 VPK 内脚本，若出现其他差异必须拒绝打包，不能静默保留首图版本。
function Test-SeedHintOnlyScriptDiff([string]$KeptFile, [string]$IncomingFile) {
    if (-not (Test-Path -LiteralPath $KeptFile) -or -not (Test-Path -LiteralPath $IncomingFile)) { return $false }
    $a = [System.IO.File]::ReadAllLines($KeptFile)
    $b = [System.IO.File]::ReadAllLines($IncomingFile)
    if ($a.Length -ne $b.Length) { return $false }
    for ($i = 0; $i -lt $a.Length; $i++) {
        if ($a[$i] -ceq $b[$i]) { continue }
        $isSeedA = ($a[$i] -match '^\s*// Seed hint: \d+\s*$') -or ($a[$i] -match '^\s*SEED_HINT\s*<-\s*\d+;\s*$')
        $isSeedB = ($b[$i] -match '^\s*// Seed hint: \d+\s*$') -or ($b[$i] -match '^\s*SEED_HINT\s*<-\s*\d+;\s*$')
        if (-not ($isSeedA -and $isSeedB)) { return $false }
    }
    return $true
}

# 【R649】三关战役 VPK 的打包 staging：复用部署器的同一套 VMF/.assets/仓库闭包解析，
# 把每个 VMF 实际引用的自制 VMT/VTF/模型/脚本全部复制进 staging（.assets 优先、仓库兜底）。
# 旧流程只拷 .assets 并尝试读取仓库中不存在的 maps/_pack_island，会漏掉大量自制材质。
function Invoke-StagePackageAssets([string]$Vmf, [string]$Label, [string]$StageRoot) {
    $deployer = Join-Path $Tool 'deploy_compile_assets.mjs'
    if (-not (Test-Path -LiteralPath $deployer)) { throw "找不到打包素材闭包工具：$deployer" }
    $vmfDir = Split-Path -Parent $Vmf
    $stem = [IO.Path]::GetFileNameWithoutExtension($Vmf)
    $assetsDir = Join-Path $vmfDir ($stem + '.assets')
    # 每图单独写清单到输出目录，验收时可逐项核对 VPK 条目与 stage 文件哈希。
    $manifest = Join-Path $vmfDir ($stem + '.packassets.json')
    $res = Invoke-Native -Exe $Node -Argv @(
        $deployer, '--vmf', $Vmf, '--assets', $assetsDir, '--repo', $Work,
        '--l4d2', (Join-Path $Game 'left4dead2'), '--manifest', $manifest,
        '--stage-dir', $StageRoot
    ) -Capture -Quiet
    foreach ($line in $res.Lines) {
        if ("$line".Trim()) { Write-Host ("  " + "$line".Trim()) -ForegroundColor DarkGray }
    }
    if ($res.Code -ne 0) {
        $tail = ($res.Lines | Where-Object { "$_".Trim() } | Select-Object -Last 3) -join ' | '
        throw ("打包素材闭包 staging 失败（exit={0}）：{1}；{2}" -f $res.Code, $Label, $(if ($tail) { $tail } else { '无输出' }))
    }
    if (-not (Test-Path -LiteralPath $manifest)) { throw "打包素材清单未生成：$manifest" }
    $m = Get-Content -LiteralPath $manifest -Raw -Encoding utf8 | ConvertFrom-Json
    if ($m.ok -ne $true) { throw "打包素材清单 ok!=true：$manifest" }
    if (-not $m.summary.package_stage -or [int]$m.summary.missing_custom_total -ne 0) {
        throw ("打包素材清单状态异常：{0}（package_stage={1} missing={2}）" -f $manifest, $m.summary.package_stage, $m.summary.missing_custom_total)
    }
    if ([int]$m.summary.files_planned -ne ([int]$m.summary.files_copied + [int]$m.summary.files_unchanged + [int]$m.summary.files_conflict_kept)) {
        throw ("打包素材清单计数不闭合：{0}（planned={1} copied={2} unchanged={3} conflict={4}）" -f $manifest, $m.summary.files_planned, $m.summary.files_copied, $m.summary.files_unchanged, $m.summary.files_conflict_kept)
    }
    # 【R649】逐条校验 staging 保留的同名冲突（仅允许三关 VScript 的 Seed hint 两行差异）。
    foreach ($c in @($m.stage_conflicts)) {
        $conflictRel = [string]$c.rel
        if ($conflictRel -ne 'scripts/vscripts/urban_random.nut') {
            throw ("打包 staging 出现未授权同名冲突：{0} -> {1}（保留 {2} / 来件 {3}）" -f $Label, $conflictRel, $c.kept_sha256, $c.incoming_sha256)
        }
        $keptFile = Join-Path $StageRoot ($conflictRel -replace '/', '\')
        $incomingFile = [string]$c.incoming_source
        if (-not (Test-SeedHintOnlyScriptDiff -KeptFile $keptFile -IncomingFile $incomingFile)) {
            throw ("打包 staging VScript 冲突不止 Seed hint 差异，拒绝打包：{0}（{1} -> {2}）" -f $Label, $conflictRel, $incomingFile)
        }
        $script:PackResolvedConflicts += [pscustomobject]@{
            map = $Label; rel = $conflictRel
            kept_sha256 = [string]$c.kept_sha256; incoming_sha256 = [string]$c.incoming_sha256
            incoming_source = $incomingFile
        }
    }
    $script:PackAssetResults += [pscustomobject]@{ map = $Label; manifest = $manifest; summary = $m.summary }
}

# 【R510】带缓存与崩溃重试的三阶段编译（vbsp → vvis -fast → vrad -fast -LDR + HDR 补齐）。
# 返回值：$true 表示三个阶段全部命中缓存（一点编译都没跑）。
# 不传 -SkipUnchanged 时所有 Test-StageCached 都返回假 → 行为与 R507 完全一致。
function Invoke-StageCompileCached([string]$Vmf, [string]$Bsp, [string]$Label) {
    # 【R643】任何进入三阶段编译的图都先做资产部署/齐套校验，保证 vbsp 视角与正式资产一致。
    Invoke-DeployCompileAssets $Vmf $Label
    $prt = [IO.Path]::ChangeExtension($Bsp, '.prt')
    $allCached = $true
    $res = $null

    # ---- 阶段 1：vbsp（带 0xC0000005 有界重试，见 R508 定案）----
    if (Test-StageCached $Vmf 'vbsp' @($Bsp, $prt)) {
        Write-Host ("  vbsp 跳过（内容未变）：{0}" -f $Label) -ForegroundColor DarkGray
    } else {
        $allCached = $false
        $code = 0
        for ($attempt = 1; $attempt -le [math]::Max(1, $VbspRetries); $attempt++) {
            if (Test-Path -LiteralPath $Bsp) { Remove-Item -LiteralPath $Bsp -Force }
            $res = Invoke-Native -Exe $Vbsp -Argv @('-game', (Join-Path $Game 'left4dead2'), $Vmf) -Capture -Quiet
            $code = $res.Code
            if ($code -eq 0 -and (Test-Path -LiteralPath $Bsp)) { break }
            # 只重试访问冲突（-1073741819 = 0xC0000005），其它非 0 立刻按失败处理
            if ($code -ne -1073741819) { break }
            Write-Host ("  vbsp 第 {0} 次崩溃（0xC0000005），重试：{1}" -f $attempt, $Label) -ForegroundColor Yellow
            Start-Sleep -Milliseconds 400
        }
        if ($code -ne 0 -or -not (Test-Path -LiteralPath $Bsp)) {
            $err = if ($res) { ($res.Lines | Select-String -Pattern 'Too many|Error|error|leak|LEAK' | Select-Object -Last 1) } else { $null }
            throw ("vbsp 失败（exit={0}）：{1}" -f $code, $(if ($err) { $err.Line.Trim() } else { '无错误行' }))
        }
        Set-StageCached $Vmf 'vbsp'
        Write-Host ("  vbsp OK  BSP = {0:N0} B" -f (Get-Item -LiteralPath $Bsp).Length) -ForegroundColor Green
    }

    # ---- 阶段 2：vvis -fast ----
    if (Test-StageCached $Vmf 'vis' @($Bsp)) {
        Write-Host ("  {0} 跳过（内容未变）：{1}" -f $VisTag, $Label) -ForegroundColor DarkGray
    } else {
        $allCached = $false
        if (-not (Test-Path -LiteralPath $VvisExe)) { throw ("找不到 vvis 编译器：{0}" -f $VvisExe) }
        # 【R642】检查 vvis 退出码：失败时不能继续拿未完成 VIS 的 BSP 去跑 vrad。
        $visRes = Invoke-Native -Exe $VvisExe -Argv @('-fast', '-game', (Join-Path $Game 'left4dead2'), $Bsp) -Capture -Quiet
        if ($visRes.Code -ne 0) {
            $tail = ($visRes.Lines | Where-Object { $_.Trim() -ne '' } | Select-Object -Last 1)
            throw ("vvis -fast 失败（exit={0}）：{1}；{2}" -f $visRes.Code, $Label, $(if ($tail) { $tail.Trim() } else { '无输出' }))
        }
        Set-StageCached $Vmf 'vis'
    }

    # ---- 阶段 3：vrad -fast -LDR + bsp_ldr_to_hdr --ensure ----
    if (Test-StageCached $Vmf 'vrad' @($Bsp)) {
        Write-Host ("  vrad 跳过（内容未变）：{0}" -f $Label) -ForegroundColor DarkGray
    } else {
        $allCached = $false
        if (-not (Test-Path -LiteralPath $Vrad)) { throw ("找不到 vrad 编译器：{0}" -f $Vrad) }
        Invoke-VradFast $Bsp $Label
        Set-StageCached $Vmf 'vrad'
    }
    return $allCached
}

# 【R506 P3/C2 修正】coord2map 系（island/wheat/highrise/metro）的生成器内部已经编译过一次，
# VMF 后置步骤（补 env_sun、prop 静态化）如果晚于那次编译，BSP 就会和图对不上。
# 实测 island c3：BSP 01:29:11 落盘、VMF 01:29:13 才补进 env_sun，BSP 字节数一点没变。
# 所以只要后置步骤开过且本关要编译，就再跑一遍 vbsp→vvis -fast→vrad。
# 【R510】实现统一走 Invoke-StageCompileCached：VMF 真变了指纹自然不匹配 → 必重编；
# 没变（normalize 幂等重写）时打开 -SkipUnchanged 可直接命中缓存，连 vbsp 都不用跑。
# 【R642】highrise/metro 走延迟编译时也会调用本函数；日志改为不假定「已编过一次」的中性表述。
function Invoke-BspCompile([string]$Vmf, [string]$Bsp, [string]$Label) {
    Write-Host ("  按最终 VMF 执行编译（延迟编译或后置改动）：{0}" -f $Label) -ForegroundColor Yellow
    Invoke-StageCompileCached $Vmf $Bsp $Label | Out-Null
    Write-Host ("  编译完成 {0}  BSP = {1:N0} B" -f $Label, (Get-Item -LiteralPath $Bsp).Length) -ForegroundColor Green
}

# ---------------------------------------------------------------- 外部程序调用
# PowerShell 5.1 的坑：$ErrorActionPreference='Stop' 时，外部程序只要往 stderr 写
# 一个字，PowerShell 就抛 NativeCommandError 并中止整批构建。node / python / vbsp /
# vpk 都会写诊断（例如 coord2map 的 "EXTRA_LEN 0"），所以每次调用外部程序都临时把
# 偏好降为 Continue，只把两路输出转发到日志，退出码交给调用方判断。
# 返回对象：Code = 退出码；Lines = 合并后的输出行（仅 -Capture 时收集）。
function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)][string]$Exe,
        [string[]]$Argv = @(),
        [switch]$Quiet,
        [switch]$Capture
    )
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $lines = @()
    try {
        if ($Capture) {
            $lines = @(& $Exe @Argv 2>&1 | ForEach-Object { [string]$_ })
            if (-not $Quiet) { $lines | ForEach-Object { Write-Host $_ } }
        }
        elseif ($Quiet) {
            & $Exe @Argv 2>&1 | Out-Null
        }
        else {
            & $Exe @Argv 2>&1 | ForEach-Object { Write-Host $_ }
        }
    }
    finally {
        $ErrorActionPreference = $prev
    }
    return [pscustomobject]@{ Code = $LASTEXITCODE; Lines = $lines }
}

# 早失败：-NavGenerate 依赖已编译的 BSP。必须先于"建输出目录、算半径"等任何动作，
# 这样参数组合不对时磁盘上不会留下任何痕迹。
# 【R326 M1-05b】复用模式的参数约束，同样放在任何磁盘动作之前。
if ($ReuseArtifacts -and $Compile) {
    throw '-ReuseArtifacts 与 -Compile 互斥：复用模式不重新编译，请去掉 -Compile'
}
if ($ReuseArtifacts -and -not ($Package -or $Install)) {
    throw '-ReuseArtifacts 必须与 -Package 或 -Install 同时使用（复用模式只跳过生成与编译）'
}

if ($NavGenerate -and -not ($Compile -or $Package)) {
    throw '-NavGenerate 必须与 -Compile 同时使用（没有 BSP 无从生成 NAV）'
}

if (-not (Test-Path -LiteralPath $Out)) { New-Item -ItemType Directory -Path $Out -Force | Out-Null }

# 防止名字末尾已经带了 _c1 之类，重复拼接成 _c1_c1。
$Base = ($Name -replace '(_c[123])$', '').Trim()
# 【R433】默认 -Name 为空时用类型名当前缀，避免所有类型都落成 campaign_c1..c3
# （R432 实际踩过：忘了传 -Name，装出第 11 个 addon，还差点覆盖现役 maze 包）。
if (-not $Base) { $Base = $Type }
if (-not $Base) { throw '地图名为空' }
if ($Base -notmatch '^[A-Za-z0-9_\-]+$') { throw "地图名只能用英文/数字/下划线：$Base" }

# 每类的安全半径来自实测预算：海岛/麦田/迷宫维持 110m（麦田大田需 110m），
# 城市与地铁按 R641 正式冻结口径为 120m（直径 240m），桥/邮轮/天空岛仅用于中心偏移取 80m。
# Radius=0 表示按类型自动取安全值，GUI 不再把单图的 600m 带进战役。
# 【R641】半径安全水位改为与正式交付冻结口径一致：
# 城市（highrise）与地铁（metro）正式终版均为 120m（直径 240m）；其余类型保持 R640 已验证的默认值。
$SafeRadius = switch ($Type) {
    'island'   { 110 }
    'highrise' { 120 }
    'wheat'    { 110 }  # 【R619】75m 时大田四角校验全失败（实测 0 片田，见 R619 形状报告）；110m 实测旱作/水田均 2~3 片田且顶点≈2.9 万
    'metro'    { 120 }
    'maze'     { 110 }  # 迷宫不吃 radius，这里只用于中心点偏移
    # 【R517 第 6 类】桥类自带固定坐标系（桥轴 +X、总长 8704/9216/9216 units），
    # radius 只参与中心点偏移，取 80 与其它类型同量级。
    'bridge'   { 80 }
    # 邮轮/天空岛自带固定坐标系（船体 5,120 units、浮岛 4,800 units），
    # radius 只参与中心点偏移计算，取 80 保持与其它类型同量级即可。
    'cruise'   { 80 }
    'skyisle'  { 80 }
}
if ($Radius -le 0) { $Radius = $SafeRadius }
elseif ($Radius -gt $SafeRadius) {
    Write-Host ("⚠ 战役半径 {0}m 超出 {1} 类的安全水位，自动降到 {2}m（避免笔刷/顶点超限）" -f $Radius, $Type, $SafeRadius) -ForegroundColor Yellow
    $Radius = $SafeRadius
}

# 三关中心：按纬度方向各推约一个地图边长；经度不变，便于叙事上“往北走”。
# 【R641】正式交付的城市/地铁三图共用起始中心（同一城区/同一枢纽的 c1/c2/c3 不北移），
# 直接保留用户传入的原始字符串，避免格式化数值差异影响坐标哈希；其他类型维持原北移规则。
$parts = $Center -split ','
if ($parts.Count -ne 2) { throw "中心坐标格式应为 lat,lon：$Center" }
$lat0 = [double]$parts[0].Trim()
$lon0 = [double]$parts[1].Trim()
$SameCenterTypes = @('highrise', 'metro')
if ($SameCenterTypes -contains $Type) {
    $CenterText = $Center.Trim()
    $Centers = @($CenterText, $CenterText, $CenterText)
} else {
    $dlat = (2.0 * [double]$Radius) / 111000.0
    $Centers = @(
        ('{0:F6},{1:F6}' -f ($lat0 - $dlat), $lon0),
        ('{0:F6},{1:F6}' -f $lat0, $lon0),
        ('{0:F6},{1:F6}' -f ($lat0 + $dlat), $lon0)
    )
}

$Levels = @(
    [pscustomobject]@{ Id = 1; Tag = 'c1 入口'; Name = "${Base}_c1"; Next = "${Base}_c2"; Center = $Centers[0] },
    [pscustomobject]@{ Id = 2; Tag = 'c2 推进'; Name = "${Base}_c2"; Next = "${Base}_c3"; Center = $Centers[1] },
    [pscustomobject]@{ Id = 3; Tag = 'c3 终局'; Name = "${Base}_c3"; Next = '';        Center = $Centers[2] }
)

# 非迷宫类型的公共参数：低细节 + 笔刷上限，保证 231m 关能编译。
# 【R641】按类型区分：正式城市图不传这些覆盖开关（保持 coord2map 默认 5000 笔刷与完整细节），
# 正式地铁图用 5000 笔刷；island/wheat 维持 R640 已逐字节验证的 4200 口径。
$Common = if ($Type -eq 'highrise') {
    @()
} elseif ($Type -eq 'metro') {
    @('--max-brushes', '5000', '--no-floor-detail', '--no-auto-clean')
} else {
    @('--max-brushes', '4200', '--no-floor-detail', '--no-auto-clean')
}

# 各类型参数；与现有生成器五类口径保持一致。
$TypeArgs = switch ($Type) {
    'island' {
        # 【R619-M8】恢复海岛渔村/小镇建筑与广场街具：旧 R563 海岛图有 7 栋建筑撑起屋顶/窗/立面家族，
# 而 2026-12-03 起本表把 synth-buildings/props/plazas/全量材质池全部关掉，只剩空岛，门禁的
# visual.family_ok>=5 与 roof_form 无从谈起。这里只放开建筑/广场/道具/全量材质池，
# 仍保持无室内、无城市私家车、无护栏，避免城市元素压过海岛主题。
        @('--no-osm', '--island', '--terrain-source', 'random', '--terrain-style', 'island',
          '--terrain-cell', '8', '--terrain-amp', '26', '--terrain-feature', '160',
          '--route-width', '45', '--route-plaza', '55', '--city-band', '0',
          # 【R619-M8】每广场 3→6 栋：旧 R563 海岛 7 栋建筑可凑出窗/屋顶多轴多坡度，默认 3 栋在 c1/c3
          # 只出 4 栋且无朝北山墙，roof_form 的 ridge_dirs/slope_bands 与 glass 第二变体都会缺；
          # 笔刷预算 1958/4200 仍有充足余量。
          '--synth-buildings', '6',
          '--no-interior', '--no-vehicles', '--no-railings',
          '--preset', 'day', '--weather', 'clear', '--skyname', 'sky_l4d_c1_1_hdr',
          '--fog-start', '900', '--fog-end', '7000', '--fog-color', '180 190 200',
          # 【R619-M8】fogmaxdensity 0.95→0.85：gate.ps1 fog.maxdensity<=0.85 硬判据，旧 R563 海岛亦为 0.85；
          # 原 0.95 会让三关固定多一条 NOT_MET（仅改雾浓度上膛，不动 fogstart/fogend 与几何）。
          '--fog-max-density', '0.85', '--light-boost', '1.2')
    }
    'wheat' {
        @('--farm', '--terrain-source', 'random', '--terrain-style', 'plain',
          '--preset', 'dusk', '--weather', 'clear', '--tone-min', '0.75')  # 【R424 M2-15】麦田出生室内瓷砖与落日受光墙过曝：曝光下限 1.0→0.75（探针实测 174.3/29.8% → 156.7/8.6%）
    }
    'highrise' {
        # 【R641】城市三关正式夜景冻结口径（R626/R633）：不走旧 predawn/12 层预设，
        # 改为正式交付使用的 night/clear + 低泛光高环境光 + 霓虹增益 + 曝光上限 0.88，
        # 并放开人行道路缘/斑马线；种子、形状与 c3 洗墙灯在 LevelExtraArgs 中按关固化。
        @('--no-osm', '--terrain', 'proc', '--flat-ground', '--curbs', '--crosswalks',
          '--time-of-day', 'night', '--weather', 'clear',
          '--light-boost', '0.22', '--ambient-boost', '0.90',
          '--night-light-scale', '0.20', '--night-neon-gain', '0.45', '--tone-max', '0.88')
    }
    'metro' {
        # 【R641】地铁三关正式冻结口径（R628/R633）：关闭 OSM、地铁模式、无地形、默认 1 层、
        # predawn 晴天；半径/同心/种子/形状/笔刷由上方与下方表固化，电梯切洞与宽松固化在流程内自动执行。
        @('--no-osm', '--metro', '--no-terrain', '--default-levels', '1',
          '--preset', 'predawn', '--weather', 'clear', '--time-of-day', 'predawn')
    }
    'maze' { @() } # 迷宫单独走 Python，不走 coord2map
    'bridge' { @() } # 桥类同样单独走 Python（make_bridge_alone.py），不吃 coord2map 地形参数
}

# 【R426 M2-15】按关卡追加的生成器参数：同类型里只有个别关过曝时才用，表里没有的关保持原样。
# 为什么：曝光下限是逐张 BSP 的 tonemap 实体参数，整类给同一个值会把本来正常的关一起压暗。
# 目前配置：metro c1/c2 出生视角过曝（普查 171.4/20.20%、168.8/15.94%），探针定 0.80（c1 实测
# 162.9/19.69%→150.2/6.19%）；c3 基线 131.3/4.55% 本就不亮，保持默认不压。
$LevelExtraArgs = @{
    # 【R641】地铁正式种子 2011/2012/2013 与 wide/tall/wide 形状；c3 不做 tone-min 压制（保持 4.55% 基线）。
    'metro' = @{
        1 = @('--seed', '2011', '--tone-min', '0.80', '--map-shape', 'wide')
        2 = @('--seed', '2012', '--tone-min', '0.80', '--map-shape', 'tall')
        3 = @('--seed', '2013', '--map-shape', 'wide')
    }
    # 【R641】城市正式种子 2001/2002/3004 与 oval/h/wide 形状；c3 额外 wash-light=720 提亮宽幅街谷。
    'highrise' = @{
        1 = @('--seed', '2001', '--map-shape', 'oval')
        2 = @('--seed', '2002', '--map-shape', 'h')
        3 = @('--seed', '3004', '--map-shape', 'wide', '--wash-light', '720')
    }
    # 【R429 M2-15】island 出生机位过曝（普查 174.1/22.60%）：island 默认下限本就是 0.9。
    # R427 先按 0.70 全量：裁剪达标（7.36%，降 67.4%），但亮度均值 136.5 偏低、同 BSP 四测 130.8–147.7（±8.5）。
    # R428 探针证明 0.72 两帧 141.8/140.6（裁剪 8.00/8.47%），亮度与裁剪同时入带且帧间更稳，故定 0.72。
    # c2 12.25%、c3 2.07% 本就不高，保持默认不加参数。
    # 【R623】海岛有机轮廓：c1 双瓣花生（两个海湾）/ c2 月牙湾（南岸大湾+东南月牙岬）/ c3 三岬双湾（中央南岬+东西岬）；
# 三关各锁一个灯塔岬角，不再共用旧的径向椭圆岛。c1 保留 R428 探针定下的曝光下限 0.72。
    'island' = @{
        1 = @('--tone-min', '0.72', '--island-outline', 'peanut')
        2 = @('--island-outline', 'crescent')
        # 【R618 收口】c3 灯塔终局：可进入灯塔室内电台 + 码头救生艇撤离（强制救援关，不靠种子抽签）。
        # 【R618 码头纠偏】c3 cove 西岬实际是高崖，旧“灯塔朝海”栈桥被埋进地形；改到东南登陆滩可走 NAV 区
        # （1438,-1788,z62）旁，起点(1420,-1775) 向 +x 伸 300u，甲板顶 z60 与沙滩齐平，艇位落在真实海面。
        3 = @('--island-outline', 'cove', '--ending', 'boat', '--finale-rescue', '--finale-chance', '0',
              '--island-dock-x', '1420', '--island-dock-y', '-1775', '--island-dock-yaw', '0', '--island-dock-len', '300')
    }
    # 【R618】田类三关：麦田与水田严格互斥（c1/c3 旱作金色小麦+轮作作物，c2 梯形水田）。
    # 【R619】田类三关用非方形轮廓——110m 探针实测才放得下 69×62m 以上大田（旧 75m 方形 fields=0）。
    # 【R619-M1 实测修正】
    #   1) c3 由 wide 改回 oval：同种子下 wide 会触发 vbsp 0xC0000005（1343 solids 时 ProcessBlock_Thread 后崩溃，
    #      分组剔除农舍/谷仓/田埂薄板仍复现）；square/oval/tall/h/l/i 同参均 vbsp exit 0，oval c3 实测
    #      fields=4 houses=2 barns=1、材质 27 种（旧备份仅 13 种），既避开崩溃又补齐农场建筑材质；
    #   2) c2 由 oval 改 i（工字）：同参实跑 coverage 79.3%→85.98%、paddyFields 3/9 级、rice 1018→1301，
    #      且与 c1/c3 的 oval 形成轮廓差异，不以方形兜底。
    'wheat' = @{
        # 轮廓规划后短轴变窄，旱作关保留 half=6 大田（69×62m），椭圆只削四角；水田关用 i 形保留三条带田块。
        1 = @('--farm-crop-mode', 'wheat', '--map-shape', 'oval', '--farm-field-half', '6')
        2 = @('--farm-crop-mode', 'paddy', '--map-shape', 'i', '--farm-field-half', '6')
        3 = @('--farm-crop-mode', 'wheat', '--map-shape', 'oval', '--farm-field-half', '4')
    }
}

# 【R628 修复】旧版把用户 `-Weather` 传在公共参数里，但各类型 `$TypeArgs` 又硬编码
# `--weather clear`（island/wheat/highrise），Node 解析同名参数取最后一个，导致控制台
# GUI 选“小雨/雷暴”等显式天气被静默覆盖回 clear。这里仅在用户显式指定非 auto 天气时
# 剥掉类型默认的 `--weather <x>` 并追加用户值；默认 auto 保持原类型基线不变。
if ($Weather -ne 'auto') {
    $filteredTypeArgs = @()
    for ($ai = 0; $ai -lt $TypeArgs.Count; $ai++) {
        if ($TypeArgs[$ai] -eq '--weather') { $ai++; continue }
        $filteredTypeArgs += $TypeArgs[$ai]
    }
    $filteredTypeArgs += @('--weather', $Weather)
    $TypeArgs = $filteredTypeArgs
}
# 【R641】与天气同理：若用户显式指定非 auto 时段，先剥掉类型默认的 --time-of-day <x>
# 再追加用户值，避免 city 的 night 或 metro 的 predawn 在后位静默覆盖用户选择。
if ($TimeOfDay -ne 'auto') {
    $filteredTypeArgs = @()
    for ($ai = 0; $ai -lt $TypeArgs.Count; $ai++) {
        if ($TypeArgs[$ai] -eq '--time-of-day') { $ai++; continue }
        $filteredTypeArgs += $TypeArgs[$ai]
    }
    $filteredTypeArgs += @('--time-of-day', $TimeOfDay)
    $TypeArgs = $filteredTypeArgs
}

function Write-Prog([int]$Pct, [string]$Text) {
    Write-Host ("##PROG|{0}|{1}" -f $Pct, $Text)
}

function Get-FreshFile([string]$Path, [datetime]$Since) {
    if (-not (Test-Path -LiteralPath $Path)) { return $false }
    return (Get-Item -LiteralPath $Path).LastWriteTime -gt $Since
}

Write-Prog 1 "准备三关战役：$Base（$Type）"
Write-Host "输出目录：$Out" -ForegroundColor Cyan
Write-Host ("关卡：{0}, {1}, {2}" -f $Levels[0].Name, $Levels[1].Name, $Levels[2].Name) -ForegroundColor Cyan

$Results = @()

# ---------------------------------------------------------------------
# 【R390 M1-05c】Python 解释器解析（迷宫分支专用）
# 为什么需要：本机 PATH 上的 `python` 是 Windows 应用商店的「别名桩」，
#   Get-Command python 拿不到真实 Source，它启动的解释器里没有 srctools，
#   于是 make_maze_alone.py 第 69 行 `from srctools.math import Vec` 直接 ModuleNotFoundError。
# 做法：按「显式环境变量 L4D2_PYTHON → py -3 → 常见安装路径（新版本优先）」依次试点
#   `import srctools`，取第一个退出码为 0 的真实可执行文件；
#   一个都试不通就明确抛错，绝不静默回退到坏解释器（否则又会变成 1 秒假失败）。
# ---------------------------------------------------------------------
function Resolve-PythonWithSrctools {
    # 候选用「可执行文件 + 前置参数」二元组表示，便于容纳 py.exe -3 这种启动器写法
    $candidates = @()
    if ($env:L4D2_PYTHON) { $candidates += , @($env:L4D2_PYTHON, @()) }
    $candidates += , @('C:\Windows\py.exe', @('-3'))
    $pyRoot = Join-Path $env:LOCALAPPDATA 'Programs\Python'
    if (Test-Path -LiteralPath $pyRoot) {
        # 目录名倒序，优先新版本（Python312 > Python311 > …）
        Get-ChildItem -LiteralPath $pyRoot -Directory -Filter 'Python3*' -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending |
            ForEach-Object { $candidates += , @((Join-Path $_.FullName 'python.exe'), @()) }
    }
    foreach ($c in $candidates) {
        $exe = $c[0]
        $pre = @($c[1])
        if (-not (Test-Path -LiteralPath $exe)) {
            $cmd = Get-Command $exe -ErrorAction SilentlyContinue
            if (-not $cmd -or -not $cmd.Source) { continue }
            $exe = $cmd.Source
        }
        # 真实子进程试点，输出全部丢弃，只看退出码
        & $exe @pre -c "import srctools" 1>$null 2>$null
        if ($LASTEXITCODE -eq 0) { return [pscustomobject]@{ Exe = $exe; Pre = $pre } }
    }
    throw "找不到装有 srctools 的 Python（可用环境变量 L4D2_PYTHON 指定解释器全路径）"
}

# ---------------------------------------------------------------------
# 迷宫分支：make_maze_alone.py 通过环境变量控制输出名、种子、主题。
# 关卡主题：c1 城市迷宫 -> c2 洞窟 -> c3 机械核心，避免三关视觉重复。
# ---------------------------------------------------------------------
if ($Type -eq 'maze') {
    $py = Join-Path $Tool 'make_maze_alone.py'
    if (-not (Test-Path -LiteralPath $py)) { throw "找不到迷宫生成器：$py" }
    # 【R390】三关共用一次解析结果，并把真实解释器打进日志，方便以后复现排错
    $pyInfo = Resolve-PythonWithSrctools
    $pyExe = $pyInfo.Exe
    $pyPre = @($pyInfo.Pre)
    Write-Host ("  迷宫生成器 Python：{0} {1}" -f $pyExe, ($pyPre -join ' ')) -ForegroundColor DarkGray
    $themes = @('city', 'cave', 'mechanism')
    # R621：三关轮廓蒙版：c1 L 形、c2 十字形、c3 回字形（生成器 MAZE_SHAPE 环境变量）。
    $shapes = @('l', 'cross', 'ring')

    for ($i = 0; $i -lt $Levels.Count; $i++) {
        $L = $Levels[$i]
        $pct = [int](($i / 3.0) * 90 + 5)
        # 【R326 M1-05b】复用模式：跳过 Python 生成与编译，只校验已有 BSP。
        # NAV 与 BSP 的同源校验放在打包段，这里不重复。
        if ($ReuseArtifacts) {
            $rBsp = Join-Path $Out ($L.Name + '.bsp')
            if (-not (Test-Path -LiteralPath $rBsp)) { throw ("复用模式缺少 BSP：{0}（先不加 -ReuseArtifacts 跑一次 -Compile）" -f $rBsp) }
            $rBspBytes = (Get-Item -LiteralPath $rBsp).Length
            $rVmf = Join-Path $Out ($L.Name + '.vmf')
            $rVmfSize = if (Test-Path -LiteralPath $rVmf) { (Get-Item -LiteralPath $rVmf).Length } else { 0 }
            $Results += [pscustomobject]@{
                Name = $L.Name; Tag = $L.Tag; Center = $L.Center; Next = $L.Next
                Vmf = $rVmfSize; Bsp = $rBspBytes; Vpk = 0; Status = 'REUSED'
            }
            Write-Host ("  复用 BSP = {0:N0} B" -f $rBspBytes) -ForegroundColor Green
            continue
        }
        Write-Prog $pct ("第 {0}/3 关：{1}（迷宫/{2}）" -f ($i + 1), $L.Name, $themes[$i])
        $vmf = Join-Path $Out ($L.Name + '.vmf')
        if ((Test-Path -LiteralPath $vmf) -and -not $Force) { throw "$($L.Name).vmf 已存在，拒绝覆盖（加 -Force）" }
        if ((Test-Path -LiteralPath $vmf) -and $Force) {
            Copy-Item -LiteralPath $vmf -Destination ($vmf + '.bak-' + (Get-Date -Format 'yyyyMMdd-HHmmss')) -Force
        }

        $start = Get-Date
        $oldOut = $env:MAZE_OUT
        $oldSeed = $env:MAZE_SEED
        $oldTheme = $env:MAZE_THEME
        $oldCompile = $env:MAZE_COMPILE
        $oldShape = $env:MAZE_SHAPE
        try {
            # 迷宫生成器固定写到 maps 根目录，所以先输出到 maps，再按需搬到 Out。
            $env:MAZE_OUT = $L.Name
            $env:MAZE_SEED = [string](20261129 + $i * 17)
            $env:MAZE_THEME = $themes[$i]
            $env:MAZE_SHAPE = $shapes[$i]
            $env:MAZE_COMPILE = '0'
            # 【R640】迷宫生成器通过 L4D2_GAME 读取游戏根；在子进程前后保存/恢复，避免污染调用者环境。
        $oldL4d2Game = $env:L4D2_GAME
        try {
            $env:L4D2_GAME = $Game
            Push-Location $Work
            try {
                # 【R390】不再写死 'python'：用解析出的真实解释器（可能带 -3 前置参数）
                $pyRes = Invoke-Native -Exe $pyExe -Argv (@($pyPre) + @($py))
                if ($pyRes.Code -ne 0) { throw "迷宫生成失败（exit=$($pyRes.Code)）：$($L.Name)" }
            } finally { Pop-Location }
        } finally {
            $env:L4D2_GAME = $oldL4d2Game
        }
        } finally {
            $env:MAZE_OUT = $oldOut
            $env:MAZE_SEED = $oldSeed
            $env:MAZE_THEME = $oldTheme
            $env:MAZE_COMPILE = $oldCompile
            $env:MAZE_SHAPE = $oldShape
        }

        $srcVmf = Join-Path $Work ("maps\{0}.vmf" -f $L.Name)
        $srcRoute = Join-Path $Work ("maps\{0}.route.json" -f $L.Name)
        $srcStats = Join-Path $Work ("maps\{0}.gen.stats.json" -f $L.Name)
        if (-not (Test-Path -LiteralPath $srcVmf)) { throw "迷宫 VMF 未生成：$srcVmf" }
        if ([IO.Path]::GetFullPath($Out) -ne [IO.Path]::GetFullPath((Join-Path $Work 'maps'))) {
            Move-Item -LiteralPath $srcVmf -Destination $vmf -Force
            if (Test-Path -LiteralPath $srcRoute) { Move-Item -LiteralPath $srcRoute -Destination (Join-Path $Out ($L.Name + '.route.json')) -Force }
            # R621：轮廓蒙版/格子统计随三关一起落入 Out，供门禁与报告直接读取。
            if (Test-Path -LiteralPath $srcStats) { Move-Item -LiteralPath $srcStats -Destination (Join-Path $Out ($L.Name + '.gen.stats.json')) -Force }
        }

        # 非末关把出口的 credits 改成下一关；末关改为同图 game_end.EndGame 原地收尾（R635）。
        if ($L.Next -ne '') {
            $raw = Get-Content -LiteralPath $vmf -Raw -Encoding utf8
            if ($raw -notmatch 'changelevel credits') { throw "迷宫 VMF 未找到 changelevel credits：$($L.Name)" }
            $raw = $raw -replace 'changelevel credits', ('changelevel ' + $L.Next)
            # R621：VMF 必须写 UTF-8 无 BOM（Windows PowerShell 5 的 Set-Content -Encoding utf8 会写 BOM，
        # 实测 vbsp 遇到 BOM 会卡在 Loading VMF 阶段空转；WriteAllText 在 PS5/PS7 行为一致）。
        [IO.File]::WriteAllText($vmf, $raw, (New-Object System.Text.UTF8Encoding($false)))
        } else {
            Convert-FinaleExitToGameEnd -Path $vmf -CommandName 'maze_exit_cmd' -EndName 'maze_game_end'
        }

        # 【R506 A1】Python 生成的迷宫 VMF 由多段拼接，必须在这里做全局 id 归一（幂等）。
        # 【R506 P3/C2】maze 三关都缺 env_sun，补在归一之前，随后统一重排 id。
        if ($EnsureEnvSun) { Invoke-EnsureEnvSun $vmf }
        Invoke-VmfNormalize $vmf
        # 【R506 V-05】迷宫 c2/c3 大量死物挂在 prop_dynamic 上，编译前静态化。
        if ($StaticizeProps) { Invoke-StaticizeProps $vmf }

        $bspSize = 0
        if ($Compile -or $Package) {
            $bsp = Join-Path $Out ($L.Name + '.bsp')
            Write-Prog ([int](($i / 3.0) * 90 + 35)) ("编译 {0}（vbsp → vvis → vrad）" -f $L.Name)
            # 【R510】统一走带缓存与崩溃重试的编译入口；不开 -SkipUnchanged 时等价于原来的三连跑。
            $cachedAll = Invoke-StageCompileCached $vmf $bsp $L.Name
            if (-not (Test-Path -LiteralPath $bsp)) { throw "BSP 未生成：$bsp" }
            $bspSize = (Get-Item -LiteralPath $bsp).Length
            if ($cachedAll) { Write-Host ("  三阶段全部命中缓存：{0}" -f $L.Name) -ForegroundColor DarkGray }
        }

        $Results += [pscustomobject]@{
            Name = $L.Name; Tag = $L.Tag; Center = $L.Center; Next = $L.Next
            Vmf = (Get-Item -LiteralPath $vmf).Length; Bsp = $bspSize
            Vpk = 0; Status = if ($bspSize -gt 0) { 'OK' } elseif ($Compile -or $Package) { 'BSP_FAIL' } else { 'VMF_ONLY' }
        }
    }
} elseif ($Type -eq 'bridge') {
    # -----------------------------------------------------------------
    # 【R517 第 6 类】桥类分支：make_bridge_alone.py 自带三关几何递进
    #   c1 引桥+桥头堡 / c2 主跨+桥塔+检修通道+侧风 / c3 断桥缺口+残骸+撤离
    # 与迷宫分支同构：Python 生成 VMF（含 route/shots/seed/brushes 台账），
    # 归一化后走统一编译入口；桥类不吃 coord2map 那套地形参数。
    # 编译后必须过世界包围盒闸门：bar() 之类的细杆笔刷一旦绕向写错，
    # vbsp 会把 worldmodel 包围盒算成 ±99999，进图直接
    # "Host_EndGame: Map coordinate extents are too large!!"（R517 已踩两次）。
    # -----------------------------------------------------------------
    $py = Join-Path $Tool 'make_bridge_alone.py'
    if (-not (Test-Path -LiteralPath $py)) { throw "找不到桥类生成器：$py" }
    $pyInfo = Resolve-PythonWithSrctools
    $pyExe = $pyInfo.Exe
    $pyPre = @($pyInfo.Pre)
    Write-Host ("  桥类生成器 Python：{0} {1}" -f $pyExe, ($pyPre -join ' ')) -ForegroundColor DarkGray

    for ($i = 0; $i -lt $Levels.Count; $i++) {
        $L = $Levels[$i]
        $pct = [int](($i / 3.0) * 90 + 5)
        if ($ReuseArtifacts) {
            $rBsp = Join-Path $Out ($L.Name + '.bsp')
            if (-not (Test-Path -LiteralPath $rBsp)) { throw ("复用模式缺少 BSP：{0}（先不加 -ReuseArtifacts 跑一次 -Compile）" -f $rBsp) }
            $rBspBytes = (Get-Item -LiteralPath $rBsp).Length
            $rVmf = Join-Path $Out ($L.Name + '.vmf')
            $rVmfSize = if (Test-Path -LiteralPath $rVmf) { (Get-Item -LiteralPath $rVmf).Length } else { 0 }
            $Results += [pscustomobject]@{
                Name = $L.Name; Tag = $L.Tag; Center = $L.Center; Next = $L.Next
                Vmf = $rVmfSize; Bsp = $rBspBytes; Vpk = 0; Status = 'REUSED'
            }
            Write-Host ("  复用 BSP = {0:N0} B" -f $rBspBytes) -ForegroundColor Green
            continue
        }
        Write-Prog $pct ("第 {0}/3 关：{1}（桥类/c{2}）" -f ($i + 1), $L.Name, ($i + 1))
        $vmf = Join-Path $Out ($L.Name + '.vmf')
        if ((Test-Path -LiteralPath $vmf) -and -not $Force) { throw "$($L.Name).vmf 已存在，拒绝覆盖（加 -Force）" }
        if ((Test-Path -LiteralPath $vmf) -and $Force) {
            Copy-Item -LiteralPath $vmf -Destination ($vmf + '.bak-' + (Get-Date -Format 'yyyyMMdd-HHmmss')) -Force
        }

        $start = Get-Date
        $argv = @($py, '--level', "$($L.Id)", '--name', $L.Name, '--out', $Out)
        # 【R640】桥类当前不读游戏文件，也统一设置 L4D2_GAME，保持六类生成器的游戏根契约一致。
        $oldL4d2Game = $env:L4D2_GAME
        try {
            $env:L4D2_GAME = $Game
            Push-Location $Tool
            try {
                $pyRes = Invoke-Native -Exe $pyExe -Argv (@($pyPre) + $argv)
                if ($pyRes.Code -ne 0) { throw "桥类生成失败（exit=$($pyRes.Code)）：$($L.Name)" }
            } finally { Pop-Location }
        } finally {
            $env:L4D2_GAME = $oldL4d2Game
        }
        if (-not (Test-Path -LiteralPath $vmf)) { throw "桥类 VMF 未生成：$vmf" }

        # 非末关：把出口的 changelevel 指向下一关（生成器按 --next 写，这里兜底校验）；
        # 末关：改为同图 game_end.EndGame 原地收尾，不再 changelevel credits（R635）。
        if ($L.Next -ne '') {
            $raw = Get-Content -LiteralPath $vmf -Raw -Encoding utf8
            if ($raw -notmatch ('changelevel ' + [regex]::Escape($L.Next))) {
                $raw = $raw -replace 'changelevel credits', ('changelevel ' + $L.Next)
                # R621：VMF 必须写 UTF-8 无 BOM（Windows PowerShell 5 的 Set-Content -Encoding utf8 会写 BOM，
        # 实测 vbsp 遇到 BOM 会卡在 Loading VMF 阶段空转；WriteAllText 在 PS5/PS7 行为一致）。
        [IO.File]::WriteAllText($vmf, $raw, (New-Object System.Text.UTF8Encoding($false)))
            }
        } else {
            Convert-FinaleExitToGameEnd -Path $vmf -CommandName 'bridge_exit_cmd' -EndName 'bridge_game_end'
        }

        Invoke-VmfNormalize $vmf

        $bspSize = 0
        if ($Compile -or $Package) {
            $bsp = Join-Path $Out ($L.Name + '.bsp')
            Write-Prog ([int](($i / 3.0) * 90 + 35)) ("编译 {0}（vbsp → vvis → vrad）" -f $L.Name)
            $cachedAll = Invoke-StageCompileCached $vmf $bsp $L.Name
            if (-not (Test-Path -LiteralPath $bsp)) { throw "BSP 未生成：$bsp" }
            $bspSize = (Get-Item -LiteralPath $bsp).Length
            if ($cachedAll) { Write-Host ("  三阶段全部命中缓存：{0}" -f $L.Name) -ForegroundColor DarkGray }

            # 【R517】世界包围盒闸门：±99999 就是"有非法笔刷把 worldmodel 算爆"
            $extentTool = Join-Path $Tool 'r517_bsp_extent_check.py'
            if (Test-Path -LiteralPath $extentTool) {
                $extRes = Invoke-Native -Exe $pyExe -Argv (@($pyPre) + @($extentTool, $bsp)) -Capture
                # 【R622 修复】Invoke-Native 返回字段是 Lines 而不是 Out；旧写法恒为空串，
                # 导致桥类即使 EXTENT_CHECK 通过也会被误判“世界包围盒闸门未通过”。
                $extOut = ($extRes.Lines | Out-String)
                Write-Host ("  " + ($extOut.Trim() -replace "`r`n", "`r`n  ")) -ForegroundColor DarkGray
                if ($extRes.Code -ne 0 -or $extOut -notmatch 'EXTENT_CHECK consistent=True') {
                    throw "世界包围盒闸门未通过：$bsp（vbsp 可能算出 ±99999，进图会 Host_EndGame）"
                }
            }
            # 【R517】实体模型审计：weapon_gascan 之类空 model 会让引擎 FindModel(NULL name) 崩图
            $entTool = Join-Path $Tool 'bsp_ent_model_audit.py'
            if (Test-Path -LiteralPath $entTool) {
                $entRes = Invoke-Native -Exe $pyExe -Argv (@($pyPre) + @($entTool, $bsp)) -Capture
                # 【R622 修复】同上：统一读取 Invoke-Native 的 Lines 捕获结果。
                $entOut = ($entRes.Lines | Out-String)
                if ($entOut -match 'missing_model=(\d+)') {
                    $miss = [int]$Matches[1]
                    if ($miss -gt 0) { throw "实体模型审计未通过：$bsp（missing_model=$miss）" }
                }
            }
        }

        $Results += [pscustomobject]@{
            Name = $L.Name; Tag = $L.Tag; Center = $L.Center; Next = $L.Next
            Vmf = (Get-Item -LiteralPath $vmf).Length; Bsp = $bspSize
            Vpk = 0; Status = if ($bspSize -gt 0) { 'OK' } elseif ($Compile -or $Package) { 'BSP_FAIL' } else { 'VMF_ONLY' }
        }
    }
} elseif ($Type -eq 'cruise' -or $Type -eq 'skyisle') {
    # -----------------------------------------------------------------
    # 【R355】邮轮 / 天空岛分支：不走 coord2map（那套是城市/海岛地形专用，
    # 塞不进船体和浮岛），改用各自的独立生成器。两个生成器的 CLI 完全一致：
    #   node gen_xxx.mjs --level 1|2|3 --name <地图名> --out <目录> [--next <下一关>] [--compile]
    # --compile 内部依次跑 vbsp → vvis -fast → vrad -fast -LDR + HDR 块补齐，本脚本不再重复调用编译器。
    # -----------------------------------------------------------------
    $genName = if ($Type -eq 'cruise') { 'gen_cruise.mjs' } else { 'gen_skyisle.mjs' }
    $genPath = Join-Path $Tool $genName
    if (-not (Test-Path -LiteralPath $genPath)) { throw "找不到生成器：$genPath" }

    for ($i = 0; $i -lt $Levels.Count; $i++) {
        $L = $Levels[$i]
        $pct = [int](($i / 3.0) * 90 + 5)

        # 复用模式：只校验已有 BSP，不重新生成/编译（与其它类型的复用口径一致）。
        if ($ReuseArtifacts) {
            $rBsp = Join-Path $Out ($L.Name + '.bsp')
            if (-not (Test-Path -LiteralPath $rBsp)) { throw ("复用模式缺少 BSP：{0}（先不加 -ReuseArtifacts 跑一次 -Compile）" -f $rBsp) }
            $rBspBytes = (Get-Item -LiteralPath $rBsp).Length
            $rVmf = Join-Path $Out ($L.Name + '.vmf')
            $rVmfSize = if (Test-Path -LiteralPath $rVmf) { (Get-Item -LiteralPath $rVmf).Length } else { 0 }
            $Results += [pscustomobject]@{
                Name = $L.Name; Tag = $L.Tag; Center = $L.Center; Next = $L.Next
                Vmf = $rVmfSize; Bsp = $rBspBytes; Vpk = 0; Status = 'REUSED'
            }
            Write-Host ("  复用 BSP = {0:N0} B" -f $rBspBytes) -ForegroundColor Green
            continue
        }

        Write-Prog $pct ("第 {0}/3 关：{1}（{2}）" -f ($i + 1), $L.Name, $L.Tag)
        $vmf = Join-Path $Out ($L.Name + '.vmf')
        if ((Test-Path -LiteralPath $vmf) -and -not $Force) { throw "$($L.Name).vmf 已存在，拒绝覆盖（加 -Force）" }
        if ((Test-Path -LiteralPath $vmf) -and $Force) {
            Copy-Item -LiteralPath $vmf -Destination ($vmf + '.bak-' + (Get-Date -Format 'yyyyMMdd-HHmmss')) -Force
        }

        $argv = @($genName, '--level', "$($L.Id)", '--name', $L.Name, '--out', $Out, '--game', $Game)
        if ($L.Next -ne '') { $argv += @('--next', $L.Next) }
        # 【R507b 实验】天空岛生成器支持 --vvispp；邮轮暂不支持，保持原版。
        if ($VisPP -ne '' -and $Type -eq 'skyisle') { $argv += @('--vvispp', $VvisExe) }
        # 【R653】实验类不再把 --compile 交给生成器：生成阶段只产出 VMF/.assets，
        # 先归一，再由本脚本统一走「部署资产 → vbsp → vvis -fast → vrad -fast -LDR/HDR」，
        # 与六类正式图同一条编译链；否则编译发生在资产部署之前，干净目录会静默缺材质。
        # 保留生成器自身 --compile 仅作独立命令行兼容，构建入口不再使用。

        $start = Get-Date
        Push-Location $Tool
        try {
            $genRes = Invoke-Native -Exe $Node -Argv $argv
            $code = $genRes.Code
        } finally { Pop-Location }
        if ($code -ne 0) { throw ("{0} 失败（exit={1}）：{2}" -f $genName, $code, $L.Name) }

        if (-not (Test-Path -LiteralPath $vmf)) { throw "VMF 未生成：$vmf" }
        # 【R506 A1】归一化 id，保证落盘的 VMF 是干净可被 Hammer 打开的版本。
        Invoke-VmfNormalize $vmf
        $vmfSize = (Get-Item -LiteralPath $vmf).Length
        $bspSize = 0
        if ($Compile -or $Package) {
            $bsp = Join-Path $Out ($L.Name + '.bsp')
            if ($SkipUnchanged) {
                # 【R510】缓存模式：先部署资产再按三阶段指纹判断是否跳过编译。
                $cachedAll = Invoke-StageCompileCached $vmf $bsp $L.Name
                if ($cachedAll) { Write-Host ("  三阶段全部命中缓存：{0}" -f $L.Name) -ForegroundColor DarkGray }
            } else {
                # 【R653】正式统一编译入口：部署编译期资产后再编，不再是生成器内部提前编译。
                Invoke-BspCompile $vmf $bsp $L.Name
                if (-not (Get-FreshFile $bsp $start)) { throw "BSP 未更新（编译可能失败）：$bsp" }
            }
            if (-not (Test-Path -LiteralPath $bsp)) { throw "BSP 不存在：$bsp" }
            $bspSize = (Get-Item -LiteralPath $bsp).Length
        }
        $Results += [pscustomobject]@{
            Name = $L.Name; Tag = $L.Tag; Center = $L.Center; Next = $L.Next
            Vmf = $vmfSize; Bsp = $bspSize; Vpk = 0
            Status = if ($bspSize -gt 0) { 'OK' } elseif ($Compile -or $Package) { 'BSP_FAIL' } else { 'VMF_ONLY' }
        }
    }
} else {
    # -----------------------------------------------------------------
    # 非迷宫分支：coord2map 三关，--next-map 写换关。
    # -----------------------------------------------------------------
    for ($i = 0; $i -lt $Levels.Count; $i++) {
        $L = $Levels[$i]
        $pct = [int](($i / 3.0) * 90 + 5)
        # 【R326 M1-05b】复用模式：跳过 coord2map 生成与编译，只校验已有 BSP。
        if ($ReuseArtifacts) {
            $rBsp = Join-Path $Out ($L.Name + '.bsp')
            if (-not (Test-Path -LiteralPath $rBsp)) { throw ("复用模式缺少 BSP：{0}（先不加 -ReuseArtifacts 跑一次 -Compile）" -f $rBsp) }
            $rBspBytes = (Get-Item -LiteralPath $rBsp).Length
            $rVmf = Join-Path $Out ($L.Name + '.vmf')
            $rVmfSize = if (Test-Path -LiteralPath $rVmf) { (Get-Item -LiteralPath $rVmf).Length } else { 0 }
            $Results += [pscustomobject]@{
                Name = $L.Name; Tag = $L.Tag; Center = $L.Center; Next = $L.Next
                Vmf = $rVmfSize; Bsp = $rBspBytes; Vpk = 0; Status = 'REUSED'
            }
            Write-Host ("  复用 BSP = {0:N0} B" -f $rBspBytes) -ForegroundColor Green
            continue
        }
        Write-Prog $pct ("第 {0}/3 关：{1}（{2}）" -f ($i + 1), $L.Name, $L.Tag)
        $vmf = Join-Path $Out ($L.Name + '.vmf')
        if ((Test-Path -LiteralPath $vmf) -and -not $Force) { throw "$($L.Name).vmf 已存在，拒绝覆盖（加 -Force）" }
        if ((Test-Path -LiteralPath $vmf) -and $Force) {
            Copy-Item -LiteralPath $vmf -Destination ($vmf + '.bak-' + (Get-Date -Format 'yyyyMMdd-HHmmss')) -Force
        }

        $argv = @(
            # 【R619】用脚本绝对路径，并把工作目录设为仓库根（见下方 Push-Location $Work）：
            # coord2map 内部资产路径按 resolve("tool",...) 以仓库根为基准；旧版在 tool 目录启动
            # 会拼成 tool\tool\make_r618_farm_assets.py，导致田类作物资产自动生成失败。
            (Join-Path $Tool 'coord2map.mjs'),
            '--center', $L.Center,
            '--radius', "$Radius",
            '--name', $L.Name,
            '--out-dir', $Out,
            '--game', $Game,
            '--weather', $Weather,
            '--time-of-day', $TimeOfDay
        )
        # 【R648】默认真实游戏目录只读：默认强制禁写，显式 -DeployAssets/-Install 才显式放行。
        if ($CoordMapNoGameWrite) { $argv += '--no-game-write' }
        elseif ($CoordMapAllowGameWrite) { $argv += '--allow-game-write' }
        $argv += $Common
        $argv += $TypeArgs
        # 【R426 M2-15】按关卡追加参数（单关压曝光用；表里没有该关就完全不变）
        if ($LevelExtraArgs.ContainsKey($Type) -and $LevelExtraArgs[$Type].ContainsKey($L.Id)) {
            $argv += $LevelExtraArgs[$Type][$L.Id]
        }
        # 【R675】有下一关的 c1/c2 是检查点关：强制清零 finaleChance，避免种子抽签把
        # 检查点图变成救援终局（首名幸存者进安全屋 game_end → intermission，无法换关）。
        if ($L.Next -ne '') { $argv += @('--next-map', $L.Next, '--finale-chance', '0') }
        # 【R678】官方检查点转场正式接入：highrise 类型（city/highrise 共用）三关统一追加
        # --checkpoint-changelevel：c1/c2 生成 info_changelevel + 抬高 CHECKPOINT 属性区；
        # c3 需要起点屋 landmark_<map> 供 c2→c3 落地（coord2map 内按“有无下一关”门控，
        # 不会在 c3 终点屋生成 info_changelevel 或改变终局属性区）。
        # 【R680】metro 推广：地铁同样三关启用官方检查点（c1→c2、c2→c3）；c3 无下一关，
        # 由 coord2map 的 _clHasNext 门控保持旧终点屋与 finale_end_trigger→game_end 终局链，
        # 不受官方模式影响；仍保留 -NoCheckpointChangelevel 可整类回退旧链。
        if (($Type -eq 'highrise' -or $Type -eq 'metro') -and (-not $NoCheckpointChangelevel)) {
            $argv += '--checkpoint-changelevel'
        }
        # 【R684】metro 末关（无下一关的 c3）显式启用官方 trigger_finale 终局：
        #   c1/c2 已有 _hasNextMap 强制 finaleRescue=false，此分支只在 c3 触发；
        #   coord2map 在官方终局分支内按 opt.metro 走地铁专用链（复用末站列车，
        #   不生成城市卡车）。-NoMetroOfficialFinale 保留旧链回退能力。
        if ($Type -eq 'metro' -and $L.Next -eq '' -and (-not $NoMetroOfficialFinale)) {
            $argv += @('--finale-rescue', '--finale-chance', '0')
        }
        # 【R507b 实验】把 VVIS++ 路径透传给 coord2map；默认空则完全不传，行为不变。
        if ($VisPP -ne '') { $argv += @('--vvispp', $VvisExe) }
        # 【R510】缓存模式下不给生成器 --compile：编译统一放到后置步骤之后，
        # 用 Invoke-StageCompileCached（带阶段缓存与 vbsp 崩溃重试）。
        # 【R641】highrise 的 16 点 cubemap 注入属于后置步骤，必须等注入后再编译，否则 BSP 不含采样点；
        # 因此 highrise 延迟编译统一交给下方 Invoke-BspCompile，其他类型保持原路径。
        # 【R642】metro 也必须延迟编译：正式终版 VMF 是「不加 --compile 生成 → 后处理 → 单独编译」，
        # 若把 --compile 交给 coord2map，其内部编译前的白色顶板清理会改写 VMF（mapversion=2、体积与终版不一致），
        # 且编译发生在切洞/门面固化等后置步骤之前，导致 VMF 与 BSP 不同源；改为与 highrise 同一延迟编译路径。
        # 【R644】island/wheat 同样统一延迟编译：旧路径在 coord2map 内先编译，早于 R643 的
        # 编译前资产部署钩子；改为生成/后处理完成后由 Invoke-BspCompile 先部署再编译一次。
        # 该分支只会进入 island/wheat/highrise/metro 四类，因此四类全部走同一条延迟编译路径。
        $DeferCompile = $true
        # 不再向 coord2map 传 --compile/--light；编译与部署统一由下方 Invoke-BspCompile 入口负责。
        # 单关 VPK 不再由 coord2map 生成；Package 统一走下面的三关合并包，
        # 否则一个战役会被拆成 _c1/_c2/_c3 三个 addon。
        if ($Install) { $argv += '--install-addon' }

        $start = Get-Date
        Push-Location $Work
        try {
            $nodeRes = Invoke-Native -Exe $Node -Argv $argv
            $code = $nodeRes.Code
        } finally { Pop-Location }
        if ($code -ne 0) { throw "coord2map 失败（exit=$code）：$($L.Name)" }

        if (-not (Test-Path -LiteralPath $vmf)) { throw "VMF 未生成：$vmf" }
        # 【R641】城市正式夜景链固定注入 16 个 env_cubemap（size=8，128px），
        # 与 R626/R633 正式交付同序：coord2map 原始 VMF → 注入 → id 归一（已实测对城市正式图字节不变）。
        if ($Type -eq 'highrise') {
            $cubePoints = Join-Path $Tool 'city_cubemap_points.json'
            if (-not (Test-Path -LiteralPath $cubePoints)) { throw "找不到城市 cubemap 点位文件：$cubePoints" }
            $pyCube = Resolve-PythonWithSrctools
            $injector = Join-Path $Tool 'r610_env_cubemaps.py'
            $cubeTmp = $vmf + '.cubetmp'
            $cubeArgv = @($pyCube.Pre) + @($injector, 'inject', '--vmf', $vmf, '--points', $cubePoints, '--out', $cubeTmp, '--size', '8')
            $cubeRes = Invoke-Native -Exe $pyCube.Exe -Argv $cubeArgv
            if ($cubeRes.Code -ne 0) { throw "城市 cubemap 注入失败（exit=$($cubeRes.Code)）：$($L.Name)" }
            if (-not (Test-Path -LiteralPath $cubeTmp)) { throw "城市 cubemap 注入未产出临时文件：$cubeTmp" }
            Move-Item -LiteralPath $cubeTmp -Destination $vmf -Force
            Write-Host ("  城市 cubemap 已注入 16 点（size=8）：{0}" -f $L.Name) -ForegroundColor Green
        }
        # 【R506 A1】生成器出口先归一一次（幂等）；后面电梯注入脚本还会加对象，收尾再归一一次。
        Invoke-VmfNormalize $vmf
        # 【R451】可选：电梯竖井自动切洞。先写临时文件再替换，避免切洞中断把 VMF 写坏。
        # 【R641】正式地铁链（R628）总是先切竖井再尝试门面固化，这里 metro 默认启用，保证控制台口径一致。
        if ($CutElevatorHoles -or $Type -eq 'metro') {
            $hasElev = Select-String -LiteralPath $vmf -SimpleMatch '"classname" "func_elevator"' -Quiet
            if ($hasElev) {
                $pyInfo = Resolve-PythonWithSrctools
                $cutter = Join-Path $Tool 'r451_cut_holes.py'
                $tmpVmf = $vmf + '.cuttmp'
                $cutArgv = @($pyInfo.Pre) + @($cutter, '--in', $vmf, '--out', $tmpVmf)
                $cutRes = Invoke-Native -Exe $pyInfo.Exe -Argv $cutArgv -Capture
                if ($cutRes.Code -ne 0) { throw "电梯切洞失败（exit=$($cutRes.Code)）：$($L.Name)" }
                Move-Item -LiteralPath $tmpVmf -Destination $vmf -Force
                Write-Host ("  电梯竖井已切洞：{0}" -f $L.Name) -ForegroundColor Green
            }
        }
        # 【R461】不可用电梯整组移除（**默认关**，需显式 -DropUnusable）：顶层没有静态可踏面 ⇒ 判不可用，
        # 整组删（电梯本体 + 护栏/推挤器 + 按钮/中继 + 已有竖井壁）。判据见 r461_drop_unusable.py。
        # 默认关的原因见上方参数注释：同一井位不同随机布局下顶层条带时有时无，会误删可用电梯。
        # 【R464】显式降级警告：本开关的判据（顶层静态可踏面）是代理量，已被反例证伪——
        # 同一井位在不同随机布局下，顶层条带时有时无，会误删仍然可用的电梯（R461 实测 c2 三份 VMF 命中 1/0/0）。
        # 权威判据是 NAV 证据闸门 tool\r462_nav_gate.py（必须先有该几何的 NAV 才下结论），
        # 需要「编译→navgen→体检→必要时删→重编重跑」一整条链时用 tool\r463_gate_chain.ps1。
        # 这里保留开关只为「人工逐一确认过该图电梯确实不可用」的临时场景，启用即打醒目告警，防止被当成默认路径。
        if ($DropUnusable) {
            Write-Host '  !!! 警告：-DropUnusable 用的是「顶层静态可踏面」代理判据，已被反例证伪 !!!' -ForegroundColor Black -BackgroundColor Yellow
            Write-Host '  !!! 可能误删仍然可用的电梯；权威判据请用 r462_nav_gate.py（NAV 证据）或走 r463_gate_chain.ps1 !!!' -ForegroundColor Black -BackgroundColor Yellow
            Write-Host '  !!! 本开关只允许在人工逐一确认该图电梯确实不可用时临时启用，不得接进默认链 !!!' -ForegroundColor Black -BackgroundColor Yellow
        }
        $hasElevDrop = Select-String -LiteralPath $vmf -SimpleMatch '"classname" "func_elevator"' -Quiet
        if ($hasElevDrop -and $DropUnusable) {
            $pyDrop = Resolve-PythonWithSrctools
            $dropper = Join-Path $Tool 'r461_drop_unusable.py'
            $dropTmp = $vmf + '.droptmp'
            $dropReport = Join-Path (Join-Path (Split-Path -Parent $Tool) 'reports') ($L.Name + '_r461drop.json')
            $dropArgv = @($pyDrop.Pre) + @($dropper, $vmf, '--apply', '--out', $dropTmp, '--report', $dropReport)
            $dropRes = Invoke-Native -Exe $pyDrop.Exe -Argv $dropArgv
            if ($dropRes.Code -ne 0) { throw "电梯可用性判定失败（exit=$($dropRes.Code)）：$($L.Name)" }
            Move-Item -LiteralPath $dropTmp -Destination $vmf -Force
            Write-Host ("  电梯可用性已判定：{0}" -f $L.Name) -ForegroundColor Green
        }
        # 【R458】电梯竖井固化（生成器后置步骤，先写临时文件再替换）：
        # 规则 = 轿厢朝可登乘面开门 + 静态竖井壁 + 女儿墙 + 门槛板 + 井道 detail 清障。
        # 门面显式传 +x：coord2map 的轿厢恒定位于楼梯井 +x 边缘（_ecx = holeX1 - 72），
        # 而四向探针在地面板铺满全图时会同票，只有显式传参才稳定。
        # 【R641】正式交付链差异：城市（highrise）从未执行 R458 门面固化（正式 VMF 中 func_elevator 原样保留）；
        # 地铁（metro）会尝试固化但四向探针自检失败时保留原图。为让控制台默认输出与正式终版逐字节一致，
        # highrise 直接跳过固化，metro 默认按宽松放行；其他类型维持原严格/显式宽松语义。
        # 【R662】metro 电梯门实际在轿厢西面（-x），且井道/厅门/轿门/三停站/门槛均由 metro.mjs 内建；
        # 固化器新增 integrated 只读合规校验（不改几何），因此 metro 改传 -x + integrated 并按严格失败处理，
        # 不再需要默认宽松放行。旧式类型仍传 +x 走原 R458 规则。
        $skipElevFix = ($Type -eq 'highrise')
        $lenientElevFix = $ElevatorFixLenient
        $elevDoorSide = if ($Type -eq 'metro') { '-x' } else { '+x' }
        $elevProfile = if ($Type -eq 'metro') { 'integrated' } else { 'auto' }
        $hasElevFix = (-not $skipElevFix) -and (Select-String -LiteralPath $vmf -SimpleMatch '"classname" "func_elevator"' -Quiet)
        if ($hasElevFix) {
            $pyFix = Resolve-PythonWithSrctools
            $fixer = Join-Path $Tool 'r458_elevator_fixer.py'
            $fixTmp = $vmf + '.fixtmp'
            $fixReport = Join-Path (Join-Path (Split-Path -Parent $Tool) 'reports') ($L.Name + '_r458fix.json')
            $fixArgv = @($pyFix.Pre) + @($fixer, $vmf, '--apply', '--out', $fixTmp, '--door-side', $elevDoorSide, '--profile', $elevProfile, '--report', $fixReport)
            $fixRes = Invoke-Native -Exe $pyFix.Exe -Argv $fixArgv
            if ($fixRes.Code -ne 0) {
                # 【R506】宽松模式下放行：VMF 保持原样（BSP 与本 VMF 仍一致），但门面修复缺失要记账。
                if (-not $lenientElevFix) { throw "电梯竖井固化失败（exit=$($fixRes.Code)）：$($L.Name)" }
                Write-Host ("  !!! 电梯门面固化失败，已放行（-ElevatorFixLenient）：{0}，需人工复核 G-06 !!!" -f $L.Name) -ForegroundColor Black -BackgroundColor Yellow
            } else {
                Move-Item -LiteralPath $fixTmp -Destination $vmf -Force
                Write-Host ("  电梯竖井已固化：{0}" -f $L.Name) -ForegroundColor Green
            }
        }
        # 【R644】island/wheat/highrise/metro 四类统一在下方向后处理完成后延迟编译一次，
        # 不再需要“先记 VMF 哈希、后置改动才重编”的分支；全中文注释保留历史背景便于追溯。
        # 【R506 A1】注入脚本各自从 1 发号，这里收尾再归一一次，保证交给 vbsp 的 VMF 全局唯一。
        # 【R506 P3/C2】highrise c3 / island c3 缺 env_sun，电梯固化完成后补，再统一归一。
        if ($EnsureEnvSun) { Invoke-EnsureEnvSun $vmf }
        Invoke-VmfNormalize $vmf
        # 【R506 V-05】死物道具静态化（coord2map 系三类同样适用；白名单挡掉 vbsp 拒收模型）。
        if ($StaticizeProps) { Invoke-StaticizeProps $vmf }
        # 【R510】缓存模式：生成器没内编，统一在这里编译；指纹（VMF + assets）一致就跳过。
        if ($SkipUnchanged -and ($Compile -or $Package)) {
            $bspPath = Join-Path $Out ($L.Name + '.bsp')
            $cachedAll = Invoke-StageCompileCached $vmf $bspPath $L.Name
            if ($cachedAll) { Write-Host ("  三阶段全部命中缓存：{0}" -f $L.Name) -ForegroundColor DarkGray }
        }
        # 【R644】四类 coord2map 延迟编译：注入 cubemap/切洞/门面固化/归一/补 sun/静态化全部
        # 完成后，由 Invoke-BspCompile 统一走“先部署资产再编译一次”；不再存在生成器内提前编译路径。
        if ($DeferCompile -and -not $SkipUnchanged -and ($Compile -or $Package)) {
            Invoke-BspCompile $vmf (Join-Path $Out ($L.Name + '.bsp')) $L.Name
        }
        $vmfSize = (Get-Item -LiteralPath $vmf).Length
        $bspSize = 0
        if ($Compile -or $Package) {
            $bsp = Join-Path $Out ($L.Name + '.bsp')
            # 缓存命中时 BSP 就是上一轮的产物，不能再用「本次启动之后才写入」来判定
            if (-not $SkipUnchanged -and -not (Get-FreshFile $bsp $start)) { throw "BSP 未更新（编译可能失败）：$bsp" }
            if (-not (Test-Path -LiteralPath $bsp)) { throw "BSP 不存在：$bsp" }
            $bspSize = (Get-Item -LiteralPath $bsp).Length
        }
        $vpkSize = 0
        if ($Package) {
            $vpk = Join-Path $Out ($L.Name + '.vpk')
            if (Test-Path -LiteralPath $vpk) { $vpkSize = (Get-Item -LiteralPath $vpk).Length }
        }

        $Results += [pscustomobject]@{
            Name = $L.Name; Tag = $L.Tag; Center = $L.Center; Next = $L.Next
            Vmf = $vmfSize; Bsp = $bspSize; Vpk = $vpkSize
            Status = if ($bspSize -gt 0) { 'OK' } elseif ($Compile -or $Package) { 'BSP_FAIL' } else { 'VMF_ONLY' }
        }
    }
}

# ---------------------------------------------------------------------
# NAV 生成阶段（-NavGenerate，R285 新增）
# ---------------------------------------------------------------------
# 为什么需要：生成器直出的 BSP 没有 .nav，进游戏 BOT 不会走。
# 组件 tool\nav_generate_map.ps1 已把地图侧 R269 验证过的流程泛化，自带
# 内存闸门、单实例闸门、键控前 console 闸门、NAV 头校验，本处只做串行调度。
#
# 默认关闭：每关独占启动一个游戏窗口约 2–4 分钟，三关 6–12 分钟，
# 不适合每次生成都跑；要出"能直接玩"的成品时再加这个开关。
# ---------------------------------------------------------------------
$navGenerated = $false
$navResults = @()
# 【R328】未开 -NavGenerate 时这两个计数也要有定义，供结尾文案与报告直接引用
$navFreshCount = 0
$navReusedCount = 0
if ($NavGenerate) {
    if (-not ($Compile -or $Package)) { throw '-NavGenerate 必须与 -Compile 同时使用（没有 BSP 无从生成 NAV）' }
    $navScript = Join-Path $Tool 'nav_generate_map.ps1'
    if (-not (Test-Path -LiteralPath $navScript)) { throw "找不到 NAV 组件：$navScript" }

    # 必须用独立 pwsh 进程调用：组件结尾是 exit 0/2，若在同一 runspace 里直接 &，
    # exit 会连带终止本构建脚本。起子进程后 exit 只作用于子进程。
    $psExe = (Get-Process -Id $PID).Path

    foreach ($L in $Levels) {
        $navBsp = Join-Path $Out ($L.Name + '.bsp')
        if (-not (Test-Path -LiteralPath $navBsp)) { throw ("NAV 生成缺少 BSP：{0}" -f $navBsp) }
        Write-Host ("  NAV {0}（单实例启动，约 2–4 分钟）" -f $L.Name) -ForegroundColor Yellow
        # 【R327 修复】Start-Process 把 -ArgumentList 用空格拼成一条命令行，含空格的路径
        # 必须自己加双引号，否则会被拆成多个位置参数。$Game 里的 "Left 4 Dead 2" 正是如此：
        # 不加引号时被拆成 Left / 4 / Dead / 2，导致组件的 -SpawnWaitSeconds 收到 "Dead"、
        # 三关 NAV 全部 exit=1（旧代码只在循环里留一行红字，整体仍 exit 0，等于静默失败）。
        $navArgs = @(
            '-NoProfile', '-File', ('"{0}"' -f $navScript),
            '-Map', $L.Name, '-BspPath', ('"{0}"' -f $navBsp),
            '-ProjectRoot', ('"{0}"' -f $Work), '-GameRoot', ('"{0}"' -f $Game)
        )
        # 【R328 修复】组件对「工程侧已有 NAV」有保护性拒绝（要求显式 -Force 才重建）。
        # 原来这里不透传本脚本的 -Force，导致第二次跑同一批图时三关 NAV 全部
        # exit=1、报「工程侧已有 NAV」，而产物其实还是上一轮的——组合命令等于失效。
        # 现在 -Force 一路透传：加 -Force 就重建，不加就明确拒绝（不静默沿用）。
        if ($Force) { $navArgs += '-Force' }
        # 【R503】NAV 复用：几何未变时组件直接返回 exit=0 且不启动游戏。
        # 注意语义差别——它返回 0 但并非「本次引擎重建」，报告里以组件 JSON 的
        # nav_source=reuse 为准，不要只看 exit code。
        if ($NavReuse) {
            $navArgs += @('-ReuseIfSameGeometry', '-BaselineDir', ('"{0}"' -f $NavBaselineDir))
        }
        $navProc = Start-Process -FilePath $psExe -ArgumentList $navArgs -Wait -PassThru -NoNewWindow
        $navCode = $navProc.ExitCode
        $navPath = Join-Path $Out ($L.Name + '.nav')
        $navBytes = if (Test-Path -LiteralPath $navPath) { (Get-Item -LiteralPath $navPath).Length } else { 0 }
        $navResults += [pscustomobject]@{ Name = $L.Name; Nav = $navBytes; Exit = $navCode }
        # 单关失败不中断其余两关：缺一关 NAV 时另两关仍可先跑起来
        if ($navCode -ne 0 -or $navBytes -eq 0) {
            Write-Host ("  NAV 失败 {0}（exit={1}），继续下一关" -f $L.Name, $navCode) -ForegroundColor Red
        } else {
            Write-Host ("  NAV OK  {0}  {1:N0} B" -f $L.Name, $navBytes) -ForegroundColor Green
        }
    }

    # 三关都有 NAV 才算整体成功；部分成功会在 nav_results 里留逐关明细
    # 【R328 修正】原判据只看「NAV 文件字节 > 0」，把「本次重建失败、只是上一轮的
    # 旧 NAV 还躺在目录里」也当成成功——R328 实测三关 Exit 全 1，报告却写
    # nav_generated=true、提示还写「本次生成」。现在要求 Exit=0 且文件非空才算
    # 本次重建成功；文件在但 Exit≠0 的单列为「沿用已有 NAV」。
    $navFresh = @($navResults | Where-Object { $_.Exit -eq 0 -and $_.Nav -gt 0 })
    $navReused = @($navResults | Where-Object { $_.Exit -ne 0 -and $_.Nav -gt 0 })
    $navGenerated = ($navFresh.Count -eq $Levels.Count)
    $navFreshCount = $navFresh.Count
    $navReusedCount = $navReused.Count
    # 把每关 NAV 体积补进汇总表，报告/GUI 可直接读取
    foreach ($r in $Results) {
        $nr = $navResults | Where-Object { $_.Name -eq $r.Name } | Select-Object -First 1
        if ($nr) { $r | Add-Member -NotePropertyName Nav -NotePropertyValue $nr.Nav -Force }
    }
}

# ---------------------------------------------------------------------
# 三关合并包：一个 addon 内放 c1/c2/c3 三个 BSP + 材质 + mission。
# 注意：nav 文件不在这里伪造；没有 nav 的图进游戏前要先 nav_generate。
# ---------------------------------------------------------------------
$CampaignVpk = ''
# 【R326 M1-05b】统计真正打进包里的 NAV 数量：结尾提示要按事实说话，
# 不能只看 -NavGenerate 有没有跑过（复用模式下 NAV 可能是早先已生成的）。
$navPacked = 0
$CampaignVpkSize = 0
if ($Package) {
    $vpkExe = Join-Path $Game 'bin\vpk.exe'
    if (-not (Test-Path -LiteralPath $vpkExe)) { throw "找不到 vpk.exe：$vpkExe" }

    $typeTitle = switch ($Type) {
        'island'   { '海岛：三关战役' }
        'wheat'    { '田类：三关战役' }
        'highrise' { '高楼：三关战役' }
        'metro'    { '地铁：三关战役' }
        'maze'     { '迷宫：三关战役' }
        'bridge'   { '大桥：三关战役' }
        'cruise'   { '邮轮：三关战役' }
        'skyisle'  { '天空岛：三关战役' }
    }
    $levelTitles = switch ($Type) {
        'island'   { @('海岸登陆', '丛林推进', '高地撤离') }
        'wheat'    { @('田间入口', '农舍推进', '信号塔终局') }
        'highrise' { @('街区入口', '楼群推进', '天台终局') }
        'metro'    { @('站台入口', '隧道推进', '控制室终局') }
        'maze'     { @('城市迷宫', '洞窟迷宫', '机械核心') }
        # 【R517】桥类三关递进：引桥+桥头堡 / 主跨+桥塔+检修通道+侧风 / 断桥缺口+残骸+撤离
        'bridge'   { @('引桥与桥头堡', '主跨与桥塔', '断桥突围') }
        'cruise'   { @('船尾登船', '中段舱厅', '船首舰桥') }
        'skyisle'  { @('外环台地', '阶梯花园', '空中神殿') }
    }

    # 【R668】加载画面海报名按类型取 LoadingScreen_<Type>（首字母大写）：
    # mission 不写 poster 时引擎回退 3D 实时加载背景，本机会出现水平/垂直条纹占位；
    # 写入 fullscreen poster 后加载画面改为干净海报（详见 tool/make_loading_posters.py）。
    $posterType = switch ($Type) {
        'island'   { 'Island' }
        'wheat'    { 'Wheat' }
        'highrise' { 'Highrise' }
        'metro'    { 'Metro' }
        'maze'     { 'Maze' }
        'bridge'   { 'Bridge' }
        'cruise'   { 'Cruise' }
        'skyisle'  { 'Skyisle' }
    }

    # 打包 staging 放 D 盘，避免三关 BSP + 材质的临时副本堆在 C 盘。
    $stageRoot = if (Test-Path -LiteralPath 'D:\') {
        Join-Path 'D:\L4D2_Work' ('_pack_{0}_{1}' -f $Base, (Get-Date -Format 'yyyyMMddHHmmss'))
    } else {
        Join-Path $Out ('_pack_{0}_{1}' -f $Base, (Get-Date -Format 'yyyyMMddHHmmss'))
    }
    # 【R649】记录本轮 staging 根目录，报告与验收脚本可直接定位；素材复制改由闭包工具负责。
    $PackStageRoot = $stageRoot
    $PackAssetResults = @()
    $PackResolvedConflicts = @()
    New-Item -ItemType Directory -Path (Join-Path $stageRoot 'maps') -Force | Out-Null
    New-Item -ItemType Directory -Path (Join-Path $stageRoot 'missions') -Force | Out-Null
    # 【R668】把本类型对应的加载海报 VMT/VTF（方图 + 宽屏）复制进 staging 的 materials\vgui；
    # 找不到任一文件视为打包硬错误，避免再次退回条纹 3D 加载背景。
    $posterStageDir = Join-Path $stageRoot 'materials\vgui'
    New-Item -ItemType Directory -Path $posterStageDir -Force | Out-Null
    foreach ($posterSuffix in @('', '_widescreen')) {
        foreach ($posterExt in @('.vmt', '.vtf')) {
            $posterName = ('LoadingScreen_{0}{1}{2}' -f $posterType, $posterSuffix, $posterExt)
            $posterSrc = Join-Path $Work ('materials\vgui\' + $posterName)
            if (-not (Test-Path -LiteralPath $posterSrc)) {
                throw ("缺少加载海报文件：{0}（先跑 python tool/make_loading_posters.py）" -f $posterSrc)
            }
            Copy-Item -LiteralPath $posterSrc -Destination (Join-Path $posterStageDir $posterName) -Force
        }
    }

    # 【R649】优先用游戏侧 loose credits.bsp；真实 Steam 安装通常没有 loose 副本，
    # 回退到仓库随源码分发的官方夹具 tool\fixtures\credits.bsp，保证干净克隆也能自包含打包。
    $gameCredits = Join-Path $Game 'left4dead2\maps\credits.bsp'
    $repoCredits = Join-Path $Work 'tool\fixtures\credits.bsp'
    $creditsSource = ''
    if (Test-Path -LiteralPath $gameCredits) { $creditsSource = $gameCredits }
    elseif (Test-Path -LiteralPath $repoCredits) { $creditsSource = $repoCredits }
    if ($creditsSource) {
        # 复制前校验 VBSP 魔数，防止坏夹具或错误文件混进 VPK。
        $credHead = New-Object byte[] 4
        $credFs = [IO.File]::OpenRead($creditsSource)
        try { $null = $credFs.Read($credHead, 0, 4) } finally { $credFs.Close() }
        if ([Text.Encoding]::ASCII.GetString($credHead) -ne 'VBSP') {
            throw ("credits.bsp 魔数不是 VBSP：{0}" -f $creditsSource)
        }
        Copy-Item -LiteralPath $creditsSource -Destination (Join-Path $stageRoot 'maps\credits.bsp') -Force
        $CreditsBspSource = $creditsSource
    } else {
        Write-Host '  ⚠ 游戏侧与仓库夹具都没有 maps\credits.bsp，c3 结局可能找不到 credits 地图' -ForegroundColor Yellow
    }

    foreach ($L in $Levels) {
        $bsp = Join-Path $Out ($L.Name + '.bsp')
        if (-not (Test-Path -LiteralPath $bsp)) { throw "打包缺少 BSP：$bsp" }
        Copy-Item -LiteralPath $bsp -Destination (Join-Path $stageRoot ('maps\{0}.bsp' -f $L.Name)) -Force
        $nav = Join-Path $Out ($L.Name + '.nav')
        if (Test-Path -LiteralPath $nav) {
            # 【R326 M1-05b】NAV 头 offset12 必须等于当前 BSP 长度，否则说明 NAV 与 BSP 不同源
            # （R304 踩过：三关共装同一份旧 NAV，包看着正常、游戏内寻路全错）。
            # 复用路径判为硬错误拒绝打包；常规路径只告警，避免改动既有可用流程的行为。
            $navHead = New-Object byte[] 16
            $fs = [IO.File]::OpenRead($nav)
            try { $null = $fs.Read($navHead, 0, 16) } finally { $fs.Close() }
            $navBspSize = if ($navHead.Length -ge 16) { [BitConverter]::ToInt32($navHead, 12) } else { -1 }
            $bspBytes = (Get-Item -LiteralPath $bsp).Length
            if ($navBspSize -ne $bspBytes) {
                $msg = ("NAV 与 BSP 不同源：{0}（NAV 头记 {1} B / 实际 BSP {2} B）" -f $L.Name, $navBspSize, $bspBytes)
                if ($ReuseArtifacts) { throw ($msg + '，拒绝打包') }
                Write-Host ('  ⚠ ' + $msg) -ForegroundColor Yellow
            }
            Copy-Item -LiteralPath $nav -Destination (Join-Path $stageRoot ('maps\{0}.nav' -f $L.Name)) -Force
            $navPacked += 1
        }

        # 【R649】每关按 VMF 实际引用把 .assets 与仓库自制素材闭包一起复制到打包 staging；
        # 取代旧版只 Copy-Item .assets 的逻辑，确保 VMT/VTF/模型/脚本完整入包。
        $vmfForPack = Join-Path $Out ($L.Name + '.vmf')
        if (-not (Test-Path -LiteralPath $vmfForPack)) { throw "打包缺少 VMF，无法解析素材闭包：$vmfForPack" }
        Invoke-StagePackageAssets $vmfForPack $L.Name $stageRoot
    }

    # 【R649】三关共用一份 VPK 内全局 VScript：闭包 staging 采用先入（首图）规范版，
    # 此处确认 staging 的实际脚本与首图一致；其余同名差异已在 staging 阶段逐条白名单校验。
    $nutPaths = @()
    foreach ($L in $Levels) {
        $p = Join-Path $Out ($L.Name + '.assets\scripts\vscripts\urban_random.nut')
        if (Test-Path -LiteralPath $p) { $nutPaths += $p }
    }
    $stageNut = Join-Path $stageRoot 'scripts\vscripts\urban_random.nut'
    if ($nutPaths.Count -ge 1 -and (Test-Path -LiteralPath $stageNut)) {
        $hash0 = (Get-FileHash -LiteralPath $nutPaths[0] -Algorithm SHA256).Hash
        $hashStage = (Get-FileHash -LiteralPath $stageNut -Algorithm SHA256).Hash
        if ($hashStage -ne $hash0) {
            throw ("打包 staging 的 VScript 与首图规范版不一致：{0}（staging {1} / 首图 {2}）" -f $nutPaths[0], $hashStage, $hash0)
        }
        Write-Host ("  VScript 一致化：staging 采用首图规范版；已校验 Seed hint 冲突 {0} 项" -f @($PackResolvedConflicts).Count) -ForegroundColor DarkGray
    }

    # 【R649】已由 Invoke-StagePackageAssets 从仓库 materials/models/scripts 补齐三关全部
    # 自制素材闭包，不再读取历史遗留的 maps/_pack_island（干净克隆中并不存在该目录）。

    $levelBlocks = @()
    for ($i = 0; $i -lt $Levels.Count; $i++) {
        $levelBlocks += @"
            "$($i + 1)"
            {
                "Map" "$($Levels[$i].Name)"
                "DisplayName" "$($i + 1): $($levelTitles[$i])"
            }
"@
    }
    # 【R340】mission 的 Name 只允许字母数字：带下划线会被引擎拒绝注册
    # （控制台报 MissionManager: Only alphanumeric characters allowed in mission name），
    # 战役进图会卡在载入阶段。旧包 all15metror337full 就是去掉下划线后的产物。
    $missionName = ($Base -replace '[^A-Za-z0-9]', '')
    # 【R346】只写 coop 会让这 5 个战役在「生存 / 对抗」模式里被置灰不可选
    # （R345 实机证据：生存者模式下列表 5 项全灰）。把同一套三关同时挂到
    # versus / survival 下，让菜单在对应模式里也能选中。
    # 不加 scavenge：清道夫需要专门的 scavenge 版地图（油桶点/缩短流程），
    # 我们现在没有，硬挂会让引擎进图时报找不到 scavenge 起点。
    $missionText = @"
"mission"
{
    "Name" "$missionName"
    "Version" "1"
    "Author" "Doubao + DSH"
    "DisplayTitle" "$typeTitle"
    "Description" "$typeTitle（自动生成）"
    // 【R668】加载画面使用随包海报，避免无 poster 时回退 3D 背景出现条纹占位
    "poster"
    {
        "posterImage" "LoadingScreen_$posterType"
        "posterImage_widescreen" "LoadingScreen_${posterType}_widescreen"
        "fullscreen" "1"
        "posterTitle" ""
        "posterTagline" ""
    }
    "modes"
    {
        "coop"
        {
$($levelBlocks -join "`r`n")
        }
        "versus"
        {
$($levelBlocks -join "`r`n")
        }
        "survival"
        {
$($levelBlocks -join "`r`n")
        }
    }
}
"@
    # 【R650】必须写 UTF-8 无 BOM：PS5.1 的 Set-Content -Encoding utf8 会带 BOM，Source 的 KeyValues
    # 解析 missions\*.txt 时会把 BOM 当正文并报 missing { / missing name and version，菜单无法注册战役。
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [IO.File]::WriteAllText((Join-Path $stageRoot ('missions\{0}.txt' -f $Base)), $missionText, $utf8NoBom)

    $addonText = @"
"AddonInfo"
{
    "addonTitle" "$typeTitle"
    "addonversion" "1.0"
    "addonauthor" "Doubao + DSH"
}
"@
    # 【R650】addoninfo.txt 同样写无 BOM，避免 Source KeyValues 读取标题/版本时被 BOM 干扰。
    [IO.File]::WriteAllText((Join-Path $stageRoot 'addoninfo.txt'), $addonText, $utf8NoBom)

    Write-Prog 96 ("打包三关战役 VPK：{0}" -f $Base)
    Push-Location $stageRoot
    try {
        $vpkRes = Invoke-Native -Exe $vpkExe -Argv @('.')
        if ($vpkRes.Code -ne 0) { throw "vpk.exe 失败（exit=$($vpkRes.Code)）" }
    } finally { Pop-Location }

    $built = Join-Path $stageRoot '..vpk'
    if (-not (Test-Path -LiteralPath $built)) { throw "vpk.exe 未生成 ..vpk：$stageRoot" }
    $CampaignVpk = Join-Path $Out ($Base + '_campaign.vpk')
    Copy-Item -LiteralPath $built -Destination $CampaignVpk -Force
    $CampaignVpkSize = (Get-Item -LiteralPath $CampaignVpk).Length

    if ($Install) {
        $addons = Join-Path $Game 'left4dead2\addons'
        if (-not (Test-Path -LiteralPath $addons)) { New-Item -ItemType Directory -Path $addons -Force | Out-Null }
        Copy-Item -LiteralPath $CampaignVpk -Destination (Join-Path $addons ($Base + '_campaign.vpk')) -Force
    }
    Write-Host ("[VPK] {0}  {1:N0} B" -f $CampaignVpk, $CampaignVpkSize) -ForegroundColor Green
}

# 汇总写报告，GUI 只负责把日志滚出来；报告给后续验收脚本用。
$reportDir = Join-Path $Work 'reports'
if (-not (Test-Path -LiteralPath $reportDir)) { New-Item -ItemType Directory -Path $reportDir -Force | Out-Null }
$report = [ordered]@{
    type = $Type
    base = $Base
    out_dir = $Out
    radius = $Radius
    compile = [bool]$Compile
    # 【R326 M1-05b】本次是否走的「复用已编译产物」路径，便于审计脚本区分新编与旧件打包。
    reuse_artifacts = [bool]$ReuseArtifacts
    package = [bool]$Package
    install = [bool]$Install
    # 【R643】记录编译前自制资产部署策略与逐图结果，便于验收脚本核对缺失=0与真实游戏保护。
    deploy_assets_requested = [bool]$DeployAssets
    asset_deploy_active = [bool]$AssetDeployActive
    asset_deploy_skipped_real_game = [bool]$AssetDeploySkippedRealGame
    # 【R648】记录 coord2map 生成阶段对真实游戏目录的只读保护开关，供验收脚本核对 0 写入口径。
    coord2map_no_game_write = [bool]$CoordMapNoGameWrite
    coord2map_allow_game_write = [bool]$CoordMapAllowGameWrite
    asset_deploy_results = $AssetDeployResults
    # 【R649】打包 staging 素材闭包逐图摘要与 staging 根目录（仅 -Package 时非空）。
    pack_asset_results = $PackAssetResults
    pack_resolved_conflicts = $PackResolvedConflicts
    pack_stage_root = $PackStageRoot
    # 【R649】credits.bsp 实际来源：游戏侧 loose 或仓库夹具（空表示未打入）。
    credits_bsp_source = $CreditsBspSource
    levels = $Results
    campaign_vpk = $CampaignVpk
    campaign_vpk_size = $CampaignVpkSize
    # nav 由 -NavGenerate 阶段生成；未开启时为 false，进游戏前必须先补 NAV。
    # 【R327】单独记 nav_requested，才能区分「没要求 NAV」与「要求了但三关全失败」——
    # 只看 nav_generated 时这两种情况长得一模一样。
    nav_requested = [bool]$NavGenerate
    nav_generated = $navGenerated
    # 【R328】把「本次重建成功几关」与「沿用已有 NAV 几关」分开记，
    # 否则 audit 脚本无法区分真重建与旧件残留。
    nav_fresh_count = $navFreshCount
    nav_reused_count = $navReusedCount
    nav_results = $navResults
    generated_at = (Get-Date).ToString('o')
}
$reportPath = Join-Path $reportDir ("r148_campaign_{0}.json" -f $Base)
($report | ConvertTo-Json -Depth 6) | Set-Content -LiteralPath $reportPath -Encoding utf8

Write-Host ""
Write-Host '==== 三关汇总 ====' -ForegroundColor Cyan
$Results | Format-Table -AutoSize Name, Tag, Vmf, Bsp, Vpk, Status
if ($CampaignVpk) {
    # 提示随实际状态变化：跑过 -NavGenerate 就说含 nav，没跑就明确说缺
    # 【R326 M1-05b】按「实际打进的 NAV 数」给提示，避免复用模式下误报未含 nav。
    # 【R328】再细分：本次真重建 / 三关全沿用旧 NAV / 部分进包。
    $navNote = if ($navGenerated) { '含 nav（本次 nav_generate 重建）' } elseif ($navPacked -eq $Levels.Count -and $navReusedCount -eq $Levels.Count) { '含 nav（三关均沿用已有 NAV，本次未重建）' } elseif ($navPacked -eq $Levels.Count) { '含 nav（全部进包，其中部分为已有 NAV）' } elseif ($navPacked -gt 0) { ('含 nav {0}/{1}，其余缺' -f $navPacked, $Levels.Count) } else { '未含 nav，进游戏前先加 -NavGenerate 或手动 nav_generate' }
    Write-Host ("战役包：{0}  {1:N0} B（{2}）" -f $CampaignVpk, $CampaignVpkSize, $navNote) -ForegroundColor Yellow
}
Write-Host ("报告：{0}" -f $reportPath) -ForegroundColor DarkGray
Write-Prog 100 "三关战役完成（3/3）"

# 【R327】要求了 NAV 却没拿到，不能当成功收场：旧代码把三关 NAV 失败只写成循环里一行红字，
# 整体仍 exit 0，调用方（GUI / 批处理 / 定时轮）完全看不到失败。这里补一个明确的非零退出。
if ($NavGenerate -and -not $navGenerated) {
    $okCount = @($navResults | Where-Object { $_.Nav -gt 0 }).Count
    if ($navReusedCount -eq $Levels.Count) {
        # 【R328】三关 NAV 都在，只是本次没重建（多半是没加 -Force）：产物可玩，
        # 但必须说清「没重建」，不能让调用方以为刚生成了新 NAV。
        Write-Host ("NAV 未重建：{0}/{1} 关沿用已有 NAV——产物可玩；确需重建请再加 -Force。" -f $navReusedCount, $Levels.Count) -ForegroundColor Yellow
    } else {
        Write-Host ("NAV 要求了但未完成：{0}/{1} 关有 nav、其中仅 {2} 关本次重建成功——产物缺 nav，进游戏 BOT 不会走。" -f $okCount, $Levels.Count, $navFreshCount) -ForegroundColor Red
        Write-Host '（先看 reports\navgen_*.log 里的 exit 码；不要把这个包当可玩成品。）' -ForegroundColor Red
        exit 1
    }
}
