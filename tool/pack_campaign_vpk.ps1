# =====================================================================
# pack_campaign_vpk.ps1 —— 战役三关「只打包」工具（R296）
# =====================================================================
# 为什么单独写这个脚本，而不复用 build_type_campaign.ps1 -Package：
#   构建器的 -Package 会先重跑 coord2map 重新生成 VMF、再重编译 BSP。
#   而 nav_generate 生成的 .nav 头部 offset 12 记录的是「生成时那张 BSP 的长度」，
#   BSP 一旦重编译，旧 NAV 立刻失效（引擎报 nav file is outdated）。
#   本脚本只读已编译好的 BSP/NAV 做打包与安装：不生成 VMF、不编译、不碰地图源文件。
#
# 用法：
#   pwsh -File tool/pack_campaign_vpk.ps1 -Type wheat -Base r293_wheat `
#        -SourceDir D:\L4D2_Work\R293_batch -Install
#
# 退出码：0 成功；2 输入缺失/NAV 头不合格；3 vpk.exe 失败；4 包内容校验失败。
# =====================================================================

param(
    # 【R474 追加】原白名单只有五类；cruise（邮轮）与 skyisle（天空岛）由
    # gen_cruise.mjs / gen_skyisle.mjs 独立生成，同样需要「只打包不重编」这条路，
    # 否则每打一次包都要重跑 nav（单图约 400s）。这里只放开类型枚举，不改打包逻辑。
    [ValidateSet('island', 'wheat', 'maze', 'highrise', 'metro', 'cruise', 'skyisle')]
    [string]$Type = 'wheat',

    # 战役基名，不含 _c1/_c2/_c3 后缀。
    [Parameter(Mandatory = $true)][string]$Base,

    # 已编译产物的目录，里面应有 <Base>_c1/c2/c3 的 .bsp 与 .nav。
    [Parameter(Mandatory = $true)][string]$SourceDir,

    [string]$OutDir = 'maps',
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',

    # 生成器公共材质（coord2map / liquids）。缺失只告警，不阻断。
    [string]$MaterialPack = 'maps\_pack_island\materials',

    # 安装到游戏 addons 与 missions。默认不装，先看包再决定。
    [switch]$Install,

    # 输出 VPK 已存在时是否直接覆盖。不加则自动备份成 .bak-时间戳。
    [switch]$Force
)

$ErrorActionPreference = 'Stop'

$Work = Split-Path -Parent $PSScriptRoot
$Out = if ([IO.Path]::IsPathRooted($OutDir)) { $OutDir } else { Join-Path $Work $OutDir }
$Out = [IO.Path]::GetFullPath($Out)
$Src = [IO.Path]::GetFullPath($SourceDir)
$StageParent = 'D:\L4D2_Work'
if (-not (Test-Path -LiteralPath $StageParent)) {
    New-Item -ItemType Directory -Path $StageParent -Force | Out-Null
}
if (-not (Test-Path -LiteralPath $Out)) {
    New-Item -ItemType Directory -Path $Out -Force | Out-Null
}

$Vpk = Join-Path $GameRoot 'bin\vpk.exe'
if (-not (Test-Path -LiteralPath $Vpk)) { throw "找不到 vpk.exe：$Vpk" }

$Stamp = Get-Date -Format 'yyyyMMddHHmmss'

# ---------------------------------------------------------------- 小工具
# 读 NAV 头：magic / 版本 / 子版本 / offset12 记录的 BSP 长度。
# 只读前 16 字节，不整文件读入，避免每次打包都吃 8 MB 内存。
function Get-NavHeader {
    param([Parameter(Mandatory = $true)][string]$Path)
    $fs = [IO.File]::OpenRead($Path)
    try {
        $buf = New-Object byte[] 16
        $read = $fs.Read($buf, 0, 16)
        if ($read -lt 16) { throw "NAV 文件不足 16 字节：$Path" }
    }
    finally { $fs.Dispose() }
    # 注意：PowerShell 把 0xFEEDFACE 解析成负的 Int32（-17958194），
    # 不能拿它直接和 UInt32 比。这里按字节判 magic：小端存储是 CE FA ED FE。
    $magicOk = ($buf[0] -eq 0xCE -and $buf[1] -eq 0xFA -and $buf[2] -eq 0xED -and $buf[3] -eq 0xFE)
    [pscustomobject]@{
        Magic      = [BitConverter]::ToUInt32($buf, 0)
        MagicOk    = $magicOk
        Version    = [BitConverter]::ToUInt32($buf, 4)
        SubVersion = [BitConverter]::ToUInt32($buf, 8)
        BspSize    = [BitConverter]::ToUInt32($buf, 12)
        Bytes      = (Get-Item -LiteralPath $Path).Length
    }
}

function Get-Sha256 {
    param([Parameter(Mandatory = $true)][string]$Path)
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

# 覆盖前备份：只备份本脚本要写的那一个文件，不整目录复制。
function Backup-IfExists {
    param([Parameter(Mandatory = $true)][string]$Path)
    if (Test-Path -LiteralPath $Path) {
        $bak = $Path + '.bak-' + $Stamp
        Copy-Item -LiteralPath $Path -Destination $bak -Force
        return $bak
    }
    return ''
}

# ---------------------------------------------------------------- 1. 输入校验
$Levels = @()
foreach ($n in 1, 2, 3) {
    $Levels += ('{0}_c{1}' -f $Base, $n)
}

$checks = @()
foreach ($lvl in $Levels) {
    $bsp = Join-Path $Src ($lvl + '.bsp')
    $nav = Join-Path $Src ($lvl + '.nav')
    if (-not (Test-Path -LiteralPath $bsp)) { throw "缺少 BSP：$bsp" }
    if (-not (Test-Path -LiteralPath $nav)) { throw "缺少 NAV：$nav（先跑 nav_generate_map.ps1）" }
    $bspLen = (Get-Item -LiteralPath $bsp).Length
    $h = Get-NavHeader -Path $nav
    # NAV 的 offset12 必须等于 BSP 当前长度，否则就是「BSP 重编过、NAV 是旧的」。
    if (-not $h.MagicOk) { throw "NAV magic 不对（$lvl）：0x$('{0:X8}' -f $h.Magic)" }
    if ($h.BspSize -ne $bspLen) { throw "NAV 与 BSP 不匹配（$lvl）：nav.BspSize=$($h.BspSize) bsp=$bspLen" }
    $checks += [pscustomobject]@{
        level   = $lvl
        bsp     = $bspLen
        nav     = $h.Bytes
        nav_ver = $h.Version
        nav_sub = $h.SubVersion
        bspSize_in_nav = $h.BspSize
    }
    Write-Host ("[校验] {0}  BSP {1:N0} B / NAV {2:N0} B / 头 offset12={3:N0}" -f $lvl, $bspLen, $h.Bytes, $h.BspSize) -ForegroundColor Green
}

# ---------------------------------------------------------------- 2. 建 staging
$StageName = '_pack_{0}_{1}' -f $Base, $Stamp
$Stage = Join-Path $StageParent $StageName
foreach ($sub in @('maps', 'missions', 'materials\vgui')) {
    New-Item -ItemType Directory -Path (Join-Path $Stage $sub) -Force | Out-Null
}

# 【R668】加载海报随包：修复 mission 无 poster 时加载画面回退 3D 条纹占位。
# 类型 -> 仓库 materials\vgui 下的海报基名（首字母大写）。
$posterType = switch ($Type) {
    'island'   { 'Island' }
    'wheat'    { 'Wheat' }
    'highrise' { 'Highrise' }
    'metro'    { 'Metro' }
    'maze'     { 'Maze' }
    'cruise'   { 'Cruise' }
    'skyisle'  { 'Skyisle' }
}
foreach ($posterSuffix in @('', '_widescreen')) {
    foreach ($posterExt in @('.vmt', '.vtf')) {
        $posterName = ('LoadingScreen_{0}{1}{2}' -f $posterType, $posterSuffix, $posterExt)
        $posterSrc = Join-Path $Work ('materials\vgui\' + $posterName)
        if (-not (Test-Path -LiteralPath $posterSrc)) {
            throw ("缺少加载海报文件：{0}（先跑 python tool/make_loading_posters.py）" -f $posterSrc)
        }
        Copy-Item -LiteralPath $posterSrc -Destination (Join-Path $Stage ('materials\vgui\' + $posterName)) -Force
    }
}

# BSP + NAV 原样复制；NAV 必须与 BSP 一起进包，否则进游戏 BOT 不会走。
foreach ($lvl in $Levels) {
    Copy-Item -LiteralPath (Join-Path $Src ($lvl + '.bsp')) -Destination (Join-Path $Stage ('maps\{0}.bsp' -f $lvl)) -Force
    Copy-Item -LiteralPath (Join-Path $Src ($lvl + '.nav')) -Destination (Join-Path $Stage ('maps\{0}.nav' -f $lvl)) -Force
}

# 生成器公共材质：c1/c2/c3 用到的 barn_* 等 VMT/VTF 都在这里。
# 不放进包的话，只有别的 addon 也装了同一套材质时才能正常显示。
$matSrc = if ([IO.Path]::IsPathRooted($MaterialPack)) { $MaterialPack } else { Join-Path $Work $MaterialPack }
if (Test-Path -LiteralPath $matSrc) {
    Copy-Item -Path (Join-Path $matSrc '*') -Destination $Stage -Recurse -Force
    $mf = Get-ChildItem -LiteralPath $matSrc -Recurse -File
    Write-Host ("[材质] 打入 {0} 个文件 / {1:N0} B" -f $mf.Count, ($mf | Measure-Object Length -Sum).Sum) -ForegroundColor DarkGray
} else {
    Write-Host ("⚠ 公共材质目录不存在，跳过：{0}" -f $matSrc) -ForegroundColor Yellow
}

# 终局 changelevel credits 依赖 maps\credits.bsp；游戏侧已有就一并打进包，
# 保证这个 addon 单独安装也能走完 c3 终局。
$creditsSrc = Join-Path $GameRoot 'left4dead2\maps\credits.bsp'
if (Test-Path -LiteralPath $creditsSrc) {
    Copy-Item -LiteralPath $creditsSrc -Destination (Join-Path $Stage 'maps\credits.bsp') -Force
}

# ---------------------------------------------------------------- 3. mission / addoninfo
$typeTitle = switch ($Type) {
    'island'   { '海岛：三关战役' }
    'wheat'    { '田类：三关战役' }
    'highrise' { '高楼：三关战役' }
    'metro'    { '地铁：三关战役' }
    'maze'     { '迷宫：三关战役' }
    # 【R474 追加】邮轮与天空岛两个独立生成线的战役标题
    'cruise'   { '邮轮：三关战役' }
    'skyisle'  { '天空岛：三关战役' }
}
$levelTitles = switch ($Type) {
    'island'   { @('海岸登陆', '丛林推进', '高地撤离') }
    'wheat'    { @('田间入口', '农舍推进', '信号塔终局') }
    'highrise' { @('街区入口', '楼群推进', '天台终局') }
    'metro'    { @('站台入口', '隧道推进', '控制室终局') }
    'maze'     { @('城市迷宫', '洞窟迷宫', '机械核心') }
    # 【R474 追加】邮轮三层甲板 / 天空岛三层台地的关卡名
    'cruise'   { @('下甲板货舱', '散步甲板', '舰桥终局') }
    'skyisle'  { @('外围草坡', '第二层台地', '神殿台地终局') }
}

$blocks = @()
for ($i = 0; $i -lt 3; $i++) {
    $blocks += @"
			"$($i + 1)"
			{
				"Map"	"$($Levels[$i])"
				"DisplayName"	"$($i + 1): $($levelTitles[$i])"
			}
"@
}
# mission 的 Name 不能带下划线：实测带下划线会让引擎每次启动告警 6 次
# （metro_campaign / skyscraper_campaign 的历史问题）。这里统一去掉。
$missionName = ($Base -replace '_', '')
$missionText = @"
"mission"
{
	"Name"	"$missionName"
	"Version"	"1"
	"Author"	"Doubao + DSH"
	"DisplayTitle"	"$typeTitle"
	"Description"	"$typeTitle（生成器直出产物）"
	// 【R668】加载画面使用随包海报，避免无 poster 时回退 3D 背景出现条纹占位
	"poster"
	{
		"posterImage"			"LoadingScreen_$posterType"
		"posterImage_widescreen"	"LoadingScreen_${posterType}_widescreen"
		"fullscreen"			"1"
		"posterTitle"			""
		"posterTagline"			""
	}
	"modes"
	{
		"coop"
		{
$($blocks -join "`n")
		}
	}
}
"@
[IO.File]::WriteAllText((Join-Path $Stage ('missions\{0}.txt' -f $Base)), $missionText,
    (New-Object Text.UTF8Encoding($false)))

$addonText = @"
"AddonInfo"
{
	"addonTitle"	"$typeTitle"
	"addonversion"	"1.0"
	"addonauthor"	"Doubao + DSH"
}
"@
[IO.File]::WriteAllText((Join-Path $Stage 'addoninfo.txt'), $addonText,
    (New-Object Text.UTF8Encoding($false)))

# ---------------------------------------------------------------- 4. 调 vpk.exe
# 用 "vpk <目录名>" 的形式、在父目录下执行：产物固定落在父目录，名字确定，
# 不像 "vpk ." 那样把输出叫 ..vpk、容易和上级目录混淆。
Write-Host ("[打包] {0}" -f $Stage) -ForegroundColor Cyan
$prev = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    Push-Location $StageParent
    try {
        & $Vpk $StageName 2>&1 | ForEach-Object { Write-Host $_ }
        $vpkCode = $LASTEXITCODE
    }
    finally { Pop-Location }
}
finally { $ErrorActionPreference = $prev }
if ($vpkCode -ne 0) { throw "vpk.exe 失败（exit=$vpkCode）" }

$builtVpk = Join-Path $StageParent ($StageName + '.vpk')
if (-not (Test-Path -LiteralPath $builtVpk)) { throw "vpk.exe 未生成包：$builtVpk" }

$campaignVpk = Join-Path $Out ($Base + '_campaign.vpk')
$vpkBak = Backup-IfExists -Path $campaignVpk
Copy-Item -LiteralPath $builtVpk -Destination $campaignVpk -Force
$vpkLen = (Get-Item -LiteralPath $campaignVpk).Length
$vpkSha = Get-Sha256 -Path $campaignVpk
Write-Host ("[VPK] {0}  {1:N0} B  SHA256={2}" -f $campaignVpk, $vpkLen, $vpkSha) -ForegroundColor Green
if ($vpkBak) { Write-Host ("[备份] 旧包 → {0}" -f $vpkBak) -ForegroundColor DarkGray }

# ---------------------------------------------------------------- 5. 包内校验
# 5.1 列表校验：3 BSP + 3 NAV + mission + addoninfo 必须都在。
$prev = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    $listing = @(& $Vpk 'l' $campaignVpk 2>&1 | ForEach-Object { [string]$_ })
}
finally { $ErrorActionPreference = $prev }
$listingText = ($listing -join "`n")
$expectEntries = @()
foreach ($lvl in $Levels) {
    $expectEntries += ('maps/{0}.bsp' -f $lvl)
    $expectEntries += ('maps/{0}.nav' -f $lvl)
}
$expectEntries += ('missions/{0}.txt' -f $Base)
$expectEntries += 'addoninfo.txt'
$missing = @($expectEntries | Where-Object { $listingText -notmatch [regex]::Escape($_) })
if ($missing.Count -gt 0) { throw ("包内缺条目：" + ($missing -join ', ')) }

# 5.2 抽取校验：把 6 个 BSP/NAV 抽到临时目录，与 staging 原文件比哈希。
# 这一步是为了证明「装进游戏的确实是刚生成的那三关」，而不是同名旧包。
$verifyDir = Join-Path $StageParent ('_verify_{0}_{1}' -f $Base, $Stamp)
New-Item -ItemType Directory -Path $verifyDir -Force | Out-Null
# vpk.exe 的 x 模式不会自己建子目录，必须先把 maps\ 建好，否则报
# "FS: Tried to Write NULL file handle!" 且抽不出文件。
New-Item -ItemType Directory -Path (Join-Path $verifyDir 'maps') -Force | Out-Null
$extractOk = 0
$extractRows = @()
try {
    Push-Location $verifyDir
    try {
        $prev = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            foreach ($lvl in $Levels) {
                & $Vpk 'x' $campaignVpk ('maps/{0}.bsp' -f $lvl) ('maps/{0}.nav' -f $lvl) 2>&1 | Out-Null
            }
        }
        finally { $ErrorActionPreference = $prev }
    }
    finally { Pop-Location }

    foreach ($lvl in $Levels) {
        foreach ($ext in @('bsp', 'nav')) {
            $rel = 'maps\{0}.{1}' -f $lvl, $ext
            $got = Join-Path $verifyDir $rel
            $srcFile = Join-Path $Src ('{0}.{1}' -f $lvl, $ext)
            if (-not (Test-Path -LiteralPath $got)) { throw "抽取失败：$rel" }
            $same = ((Get-Sha256 -Path $got) -eq (Get-Sha256 -Path $srcFile))
            $extractRows += [pscustomobject]@{ entry = ($rel -replace '\\', '/'); same = $same }
            if ($same) { $extractOk++ }
        }
    }
}
finally {
    # 临时抽取目录是本脚本自己建的，校验完就删，避免 D 盘堆 30 MB 副本。
    if (Test-Path -LiteralPath $verifyDir) { Remove-Item -LiteralPath $verifyDir -Recurse -Force }
}
if ($extractOk -ne 6) { throw "包内 BSP/NAV 哈希与 staging 不一致：{0}/6" -f $extractOk }

# ---------------------------------------------------------------- 6. 安装
$installedVpk = ''
$installedMission = ''
if ($Install) {
    $addons = Join-Path $GameRoot 'left4dead2\addons'
    if (-not (Test-Path -LiteralPath $addons)) { New-Item -ItemType Directory -Path $addons -Force | Out-Null }
    $installedVpk = Join-Path $addons ($Base + '_campaign.vpk')
    Backup-IfExists -Path $installedVpk | Out-Null
    Copy-Item -LiteralPath $campaignVpk -Destination $installedVpk -Force

    # mission 同时放一份 loose 到 missions\：与既有 15 图的部署方式一致，
    # 不依赖引擎从 addon VPK 里读 mission 的时序。
    $missionsDir = Join-Path $GameRoot 'left4dead2\missions'
    if (-not (Test-Path -LiteralPath $missionsDir)) { New-Item -ItemType Directory -Path $missionsDir -Force | Out-Null }
    $installedMission = Join-Path $missionsDir ($Base + '.txt')
    Backup-IfExists -Path $installedMission | Out-Null
    Copy-Item -LiteralPath (Join-Path $Stage ('missions\{0}.txt' -f $Base)) -Destination $installedMission -Force

    Write-Host ("[安装] {0}  {1:N0} B" -f $installedVpk, (Get-Item -LiteralPath $installedVpk).Length) -ForegroundColor Green
    Write-Host ("[安装] {0}" -f $installedMission) -ForegroundColor Green
}

# ---------------------------------------------------------------- 7. 报告
$reportDir = Join-Path $Work 'reports'
if (-not (Test-Path -LiteralPath $reportDir)) { New-Item -ItemType Directory -Path $reportDir -Force | Out-Null }
$reportPath = Join-Path $reportDir ('pack_{0}_{1}.json' -f $Base, $Stamp)
$report = [ordered]@{
    base           = $Base
    type           = $Type
    source_dir     = $Src
    level_checks   = $checks
    stage_dir      = $Stage
    campaign_vpk   = $campaignVpk
    campaign_vpk_bytes = $vpkLen
    campaign_vpk_sha256 = $vpkSha
    entries_ok     = ($expectEntries.Count)
    extract_rows   = $extractRows
    installed_vpk  = $installedVpk
    installed_mission = $installedMission
    finished_at    = (Get-Date).ToString('o')
}
[IO.File]::WriteAllText($reportPath, ($report | ConvertTo-Json -Depth 6),
    (New-Object Text.UTF8Encoding($false)))

Write-Host ''
Write-Host '==== 打包汇总 ====' -ForegroundColor Cyan
Write-Host ("LEVELS=3 NAV_OK=3 ENTRIES_OK={0} EXTRACT_MATCH={1}/6" -f $expectEntries.Count, $extractOk)
Write-Host ("VPK={0} BYTES={1} SHA256={2}" -f $campaignVpk, $vpkLen, $vpkSha)
Write-Host ("REPORT={0}" -f $reportPath)
exit 0
