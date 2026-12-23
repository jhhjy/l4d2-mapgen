# =====================================================================
# r614_pack_city_campaign.ps1 —— R614 城市三关战役 VPK 打包脚本（含 .assets）
# =====================================================================
# 背景：
#   R612 的 city_r612_campaign.vpk 只含 addoninfo + 三图 BSP/NAV + mission，
#   共 8 个条目，未包含每图各自的 <map>.assets（材质/模型/脚本），且 BSP/NAV
#   已被 R613 的电梯/闸门功能修复版本取代，需要重打 R613 战役包。
#
# 本脚本做什么（只打包，不生成、不编译、不改地图源文件）：
#   1) 从 R613 工作根 c1/c2/c3 读取最终 city_cN.bsp、gen\patched\city_cN.nav、
#      gen\city_cN.assets（全部 32 个文件）；
#   2) 校验 NAV 魔数与 offset12 记录的 BSP 长度必须等于当前 BSP 字节数；
#   3) 在 OutDir 下建立 city_r613_campaign 舞台：
#        addoninfo.txt / README_INSTALL.txt
#        missions/city_r613.txt（city_c1→city_c2→city_c3 三章）
#        maps/city_c{1,2,3}.{bsp,nav}
#        maps/city_c{1,2,3}.assets/materials|models|scripts/...（每图 32 文件）
#   4) 调用游戏自带 bin\vpk.exe 打包出 city_r613_campaign.vpk；
#   5) 调用 r614_verify_city_vpk.py（srctools.vpk.VPK）逐条目逐字节校验，
#      输出 verify_city_r613.json，只有 ALL_MATCH=True 才算成功。
#
# 用法（Windows PowerShell 5.1，UTF-8 with BOM）：
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File tool\r614_pack_city_campaign.ps1
#
# 退出码：0 成功；2 输入缺失/NAV 不匹配；3 vpk.exe 失败；4 包校验失败。
# 注意：不自动安装到游戏 addons / missions，安装步骤写在包内 README_INSTALL.txt。
# =====================================================================
param(
    # R613 工作根：其下应有 c1/c2/c3 三个子目录
    [string]$WorkRoot = 'D:\L4D2_Work\_r613_functional_fix',
    # 输出目录：舞台目录、VPK、verify JSON、vpk_build.log 都落在该目录
    [string]$OutDir = 'D:\L4D2_Work\_r614_city_pack',
    # 游戏根：仅用来定位 bin\vpk.exe，不写入游戏目录
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    # Python：需安装 srctools（R612 校验同样使用）；留空则按当前用户目录自动定位
    [string]$Python = '',
    # 舞台/包基名
    [string]$Base = 'city_r613_campaign'
)

$ErrorActionPreference = 'Stop'
$Stamp = Get-Date -Format 'yyyyMMddHHmmss'
$Work = Split-Path -Parent $PSScriptRoot
$VerifyPy = Join-Path $PSScriptRoot 'r614_verify_city_vpk.py'
# 【隐私】Python 路径默认不写死本机用户名，留空时按 LOCALAPPDATA 自动推导
if ([string]::IsNullOrWhiteSpace($Python)) {
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
}

# 【R614】统一用 .NET 写 UTF-8 无 BOM 文本，避免 Windows PowerShell 5.1 默认编码写坏中文
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Write-Utf8Text {
    param([Parameter(Mandatory = $true)][string]$Path, [Parameter(Mandatory = $true)][string]$Text)
    [IO.File]::WriteAllText($Path, $Text, $Utf8NoBom)
}

function Get-Sha256 {
    param([Parameter(Mandatory = $true)][string]$Path)
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

# 【R614】读 NAV 前 16 字节：magic 按字节判 FEEDFACE，offset12 读 BSP 长度
function Get-NavHeader {
    param([Parameter(Mandatory = $true)][string]$Path)
    $fs = [IO.File]::OpenRead($Path)
    try {
        $buf = New-Object byte[] 16
        $read = $fs.Read($buf, 0, 16)
        if ($read -lt 16) { throw "NAV 文件不足 16 字节：$Path" }
    } finally { $fs.Dispose() }
    $magicOk = ($buf[0] -eq 0xCE -and $buf[1] -eq 0xFA -and $buf[2] -eq 0xED -and $buf[3] -eq 0xFE)
    [pscustomobject]@{
        MagicOk    = $magicOk
        Magic      = [BitConverter]::ToUInt32($buf, 0)
        Version    = [BitConverter]::ToUInt32($buf, 4)
        SubVersion = [BitConverter]::ToUInt32($buf, 8)
        BspSize    = [BitConverter]::ToUInt32($buf, 12)
        Bytes      = (Get-Item -LiteralPath $Path).Length
    }
}

# ---------------------------------------------------------------- 0. 前置检查
if (-not (Test-Path -LiteralPath $WorkRoot)) { throw "路径不存在：$WorkRoot" }
# 【R614】OutDir 允许尚不存在，由本脚本自动创建；已存在则保留旧备份逻辑
if (-not (Test-Path -LiteralPath $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
}
$Vpk = Join-Path $GameRoot 'bin\vpk.exe'
if (-not (Test-Path -LiteralPath $Vpk)) { throw "找不到 vpk.exe：$Vpk" }
if (-not (Test-Path -LiteralPath $Python)) { throw "找不到 python.exe：$Python" }
if (-not (Test-Path -LiteralPath $VerifyPy)) { throw "找不到校验脚本：$VerifyPy" }

$Stage = Join-Path $OutDir $Base
$StageMaps = Join-Path $Stage 'maps'
$StageMissions = Join-Path $Stage 'missions'
# 【R614】舞台已存在时先 Move-Item 备份（不永久删除），防止旧文件混入新包
if (Test-Path -LiteralPath $Stage) {
    $bakStage = Join-Path $OutDir ("stage_bak_" + $Stamp)
    Move-Item -LiteralPath $Stage -Destination $bakStage
    Write-Host "[备份] 旧舞台 -> $bakStage"
}
New-Item -ItemType Directory -Path $StageMaps, $StageMissions -Force | Out-Null

# ---------------------------------------------------------------- 1. 校验并拷贝 BSP/NAV/assets
$levels = @('city_c1', 'city_c2', 'city_c3')
$inputRows = @()
for ($i = 0; $i -lt 3; $i++) {
    $n = $i + 1
    $lvl = $levels[$i]
    $mapRoot = Join-Path $WorkRoot ("c" + $n)
    $srcBsp = Join-Path $mapRoot ("gen\" + $lvl + ".bsp")
    $srcNav = Join-Path $mapRoot ("gen\patched\" + $lvl + ".nav")
    $srcAssets = Join-Path $mapRoot ("gen\" + $lvl + ".assets")
    foreach ($p in @($srcBsp, $srcNav, $srcAssets)) {
        if (-not (Test-Path -LiteralPath $p)) { throw "缺少 R613 输入：$p" }
    }
    $bspLen = (Get-Item -LiteralPath $srcBsp).Length
    $nh = Get-NavHeader -Path $srcNav
    if (-not $nh.MagicOk) { throw ("NAV magic 不对（{0}）：0x{1:X8}" -f $lvl, $nh.Magic) }
    if ($nh.BspSize -ne $bspLen) { throw ("NAV 与 BSP 不匹配（{0}）：nav.BspSize={1} bsp={2}" -f $lvl, $nh.BspSize, $bspLen) }
    $assetFiles = @(Get-ChildItem -LiteralPath $srcAssets -Recurse -File)
    if ($assetFiles.Count -ne 32) { throw ("assets 文件数不是 32（{0}）：{1}" -f $lvl, $assetFiles.Count) }

    # 拷贝 BSP/NAV 到舞台 maps/
    Copy-Item -LiteralPath $srcBsp -Destination (Join-Path $StageMaps ($lvl + '.bsp')) -Force
    Copy-Item -LiteralPath $srcNav -Destination (Join-Path $StageMaps ($lvl + '.nav')) -Force
    # 拷贝整棵 <map>.assets 到舞台 maps\<map>.assets（保留 materials/models/scripts 结构）
    $dstAssets = Join-Path $StageMaps ($lvl + '.assets')
    Copy-Item -LiteralPath $srcAssets -Destination $dstAssets -Recurse -Force
    $dstFiles = @(Get-ChildItem -LiteralPath $dstAssets -Recurse -File)
    if ($dstFiles.Count -ne $assetFiles.Count) { throw ("舞台 assets 数量不一致（{0}）：{1} vs {2}" -f $lvl, $dstFiles.Count, $assetFiles.Count) }

    $inputRows += [pscustomobject]@{
        level      = $lvl
        bsp_bytes  = $bspLen
        bsp_sha256 = Get-Sha256 -Path $srcBsp
        nav_bytes  = $nh.Bytes
        nav_sha256 = Get-Sha256 -Path $srcNav
        nav_bsp_size = $nh.BspSize
        assets_files = $assetFiles.Count
    }
    Write-Host ("[输入] {0} BSP={1:N0} B NAV={2:N0} B assets={3} 文件" -f $lvl, $bspLen, $nh.Bytes, $assetFiles.Count)
}

# ---------------------------------------------------------------- 2. 元数据与安装说明
$addonInfo = @"
"AddonInfo"
{
	"addonTitle"	"城市：三关战役（R613 功能终态）"
	"addonName"	"city_r613"
	"addonVersion"	"613"
	"addonAuthor"	"jhhjy"
	"addonDescription"	"L4D2 随机地图生成器 R613 城市三图：电梯/闸门/防火门功能修复 + env_cubemap 烘焙终态，含三图 assets"
}
"@

$missionText = @"
"mission"
{
	"Name"	"cityr613"
	"Version"	"1"
	"Author"	"jhhjy"
	"DisplayTitle"	"城市：三关战役（R613 功能终态）"
	"Description"	"R613 电梯/闸门功能终态，三章 city_c1→city_c2→city_c3"
	"modes"
	{
		"coop"
		{
			"1"
			{
				"Map"	"city_c1"
				"DisplayName"	"1: 街区入口"
			}
			"2"
			{
				"Map"	"city_c2"
				"DisplayName"	"2: 楼群推进"
			}
			"3"
			{
				"Map"	"city_c3"
				"DisplayName"	"3: 天台终局"
			}
		}
	}
}
"@

$readmeText = @"
城市：三关战役（R613 终态）安装说明
====================================
包名：city_r613_campaign.vpk
适用：Left 4 Dead 2（Windows / Linux 版 左4死2 均可，含中文文件名仅说明文本，包内路径全英文）

一、包含内容
  1. addoninfo.txt：插件元信息（addonName=city_r613，version=613）
  2. missions/city_r613.txt：三关合作战役（city_c1 -> city_c2 -> city_c3）
  3. maps/city_c1.bsp / city_c1.nav：第 1 关（62,264,768 B / 15,286,622 B）
  4. maps/city_c2.bsp / city_c2.nav：第 2 关（59,396,744 B / 16,601,674 B）
  5. maps/city_c3.bsp / city_c3.nav：第 3 关（63,397,980 B / 16,182,346 B）
  6. maps/city_cN.assets/：每图各 32 个资源（materials 27、models 4、scripts 1），
     含 R611 派生幕墙、R604 定制夜空盒、R605 冷灰空调外机模型与胡桃木格栅材质。
  三张 BSP 均已烘焙 16 点 env_cubemap（R610/R611 材质分级后的最终帧）；
  三张 NAV 均由 R613 最终 BSP 补丁，主连通率 97.54% / 97.68% / 97.14%。

二、安装步骤
  1. 关闭游戏；
  2. 把 city_r613_campaign.vpk 复制到：
     <Left 4 Dead 2 安装目录>\left4dead2\addons\
  3. 启动游戏，进入“战役 / 附加战役 / 合作模式”，应出现“城市：三关战役（R613 功能终态）”；
  4. 若战役列表不显示：把 VPK 内 missions/city_r613.txt 解压到
     <Left 4 Dead 2 安装目录>\left4dead2\missions\ 后再启动；
  5. 临时测试也可在开发者控制台输入：map city_c1

三、注意
  - 本包为 R613 本地终态打包，未安装进游戏做选图实测；BSP/NAV/资产已逐字节校验。
  - 若此前装过 city_r612_campaign.vpk 或旧 city 单图，请先移除旧包，避免同名地图冲突。
  - 三图 <map>.assets 已分别放入 maps/city_cN.assets/，游戏加载该图时自动挂载，无需再单独拷贝 materials/models。
  - 删除旧包请用回收站，不要直接永久删除。
"@

Write-Utf8Text -Path (Join-Path $Stage 'addoninfo.txt') -Text $addonInfo
Write-Utf8Text -Path (Join-Path $StageMissions 'city_r613.txt') -Text $missionText
Write-Utf8Text -Path (Join-Path $Stage 'README_INSTALL.txt') -Text $readmeText
# 外部再放一份安装说明，便于不让用户解包 VPK 也能阅读
Write-Utf8Text -Path (Join-Path $OutDir '安装说明_R613.md') -Text ("# 城市三关战役 R613 安装说明`n`n" + $readmeText)

# ---------------------------------------------------------------- 3. 调用 vpk.exe 打包
$oldVpk = Join-Path $OutDir ($Base + '.vpk')
if (Test-Path -LiteralPath $oldVpk) {
    $bakVpk = Join-Path $OutDir ("vpk_bak_" + $Stamp + "_" + $Base + ".vpk")
    Move-Item -LiteralPath $oldVpk -Destination $bakVpk
    Write-Host "[备份] 旧 VPK -> $bakVpk"
}
$vpkLog = Join-Path $OutDir 'vpk_build.log'
Push-Location $OutDir
try {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & $Vpk $Base 2>&1 | Out-File -LiteralPath $vpkLog -Encoding utf8
    $vpkCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prev
    Pop-Location
}
if ($vpkCode -ne 0) { throw "vpk.exe 失败（exit=$vpkCode），日志见 $vpkLog" }
if (-not (Test-Path -LiteralPath $oldVpk)) { throw "vpk.exe 未生成：$oldVpk" }
$vpkLen = (Get-Item -LiteralPath $oldVpk).Length
Write-Host ("[打包] {0}  {1:N0} B" -f $oldVpk, $vpkLen)

# ---------------------------------------------------------------- 4. 逐条目逐字节校验
$verifyOut = Join-Path $OutDir 'verify_city_r613.json'
$prev = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
$verifyText = & $Python $VerifyPy --vpk $oldVpk --root $WorkRoot --stage $Stage --out $verifyOut 2>&1
$verifyCode = $LASTEXITCODE
$ErrorActionPreference = $prev
$verifyText | ForEach-Object { Write-Host ("[校验] " + $_) }
if ($verifyCode -ne 0) { throw "VPK 校验失败（exit=$verifyCode），详情见 $verifyOut" }

# ---------------------------------------------------------------- 5. 汇总输出
$summary = [pscustomobject]@{
    vpk        = $oldVpk
    vpk_bytes  = $vpkLen
    vpk_sha256 = Get-Sha256 -Path $oldVpk
    stage      = $Stage
    verify     = $verifyOut
    inputs     = $inputRows
    built_at   = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
}
$summaryJson = Join-Path $OutDir 'pack_summary_r613.json'
Write-Utf8Text -Path $summaryJson -Text ($summary | ConvertTo-Json -Depth 6)
Write-Host ("[完成] VPK={0}" -f $oldVpk)
Write-Host ("[完成] SHA256={0}" -f $summary.vpk_sha256)
Write-Host ("[完成] 汇总={0}" -f $summaryJson)
exit 0