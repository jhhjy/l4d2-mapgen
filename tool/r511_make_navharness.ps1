# =====================================================================
# tool/r511_make_navharness.ps1 —— 给地图 VMF 注入「自动 nav_generate」夹具并编译
# =====================================================================
# 为什么需要：R511 证明外部通道都不稳（合成按键被系统吞、+nav_generate 早于装载、
#   wait 链早于 Map:）。而地图里本来就有 point_servercommand（tonemap 在用），
#   于是给 VMF 追加一对实体，让服务器在 OnMapSpawn 后自己下发命令：
#       logic_auto → point_servercommand : "sv_cheats 1;nav_generate"
#   这样 nav_generate 由引擎服务器实体触发，不依赖窗口焦点与网络。
#
# 注意：夹具 BSP 只用于生成 NAV，**不进发布包**。生成的 NAV 通过头里的 bsp_size
#   与正式 BSP 对齐后使用（几何完全一致，只多两个实体）。
#
# 用法：
#   & tool\r511_make_navharness.ps1 -Vmf @('...\all15_island_c1.vmf')
# 产物：D:\L4D2_Work\_r511\navharness\<图名>.bsp（同目录还有 .log/.prt）
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string[]]$Vmf,
    [string]$OutDir = 'D:\L4D2_Work\_r511\navharness',
    # 传给 build_stage_compile.ps1 的 vvis 并发数（默认 1，vvis 自己吃满核）
    [int]$VisJobs = 1,
    # 【R582】vbsp 重试次数外露：本机 vbsp 偶发 0xC0000005，c1/c2 实测需第 6 次才成功，
    #   夹具编译沿用同一重试预算，避免默认 3 次不够白跑一轮。
    [int]$VbspRetries = 3,
    # R513：注入到 point_servercommand 的命令串，做成参数以便逐条 A/B 探针，
    # 不必每次改脚本。硬规则：sv_pausable 0 必须放最前，nav_generate 放最后。
    [string]$InjectCommand = 'sv_pausable 0;sv_cheats 1;nav_generate'
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0
$RepoRoot = Split-Path -Parent $PSScriptRoot
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

# 待注入的实体块（id 用 9 万段，避开生成器已用的 id 区间）
$inject = @'
entity
{
	"id" "90001"
	"classname" "logic_auto"
	"spawnflags" "1"
	"connections"
	{
		"OnMapSpawn" "dsh_navcmd,Command,sv_checks_placeholder,0.5,-1"
	}
}
entity
{
	"id" "90002"
	"classname" "point_servercommand"
	"targetname" "dsh_navcmd"
	"origin" "0 0 0"
}
cameras
{
'@
# 上面那段里的占位串换成真实命令，避免 here-string 里的分号被误读
# R512：先关掉「失焦自动暂停」（sv_pausable 0），否则 nav 分帧任务会停摆。
# 顺序很重要：sv_pausable 必须在最前，nav_generate 放最后。
$inject = $inject.Replace('sv_checks_placeholder', $InjectCommand)

$made = @()
foreach ($src in $Vmf) {
    if (-not (Test-Path -LiteralPath $src)) { throw ("VMF 不存在：{0}" -f $src) }
    $name = [System.IO.Path]::GetFileNameWithoutExtension($src)
    $dst = Join-Path $OutDir ($name + '.vmf')
    $text = Get-Content -LiteralPath $src -Raw
    if ($text -notmatch '(?m)^cameras\r?\n\{') { throw ("{0} 里找不到 cameras 块，注入点不明" -f $name) }
    # 只替换第一处 cameras 块头，把实体插在它前面
    $patched = [regex]::Replace($text, '(?m)^cameras\r?\n\{', $inject.Replace('$', '$$'), 1)
    # 【R566】必须写无 BOM 的 UTF8：PS5.1 Set-Content -Encoding UTF8 会带 EF BB BF 头，
    #   vbsp 在 Loading VMF 阶段解析 BOM 会挂起（WS 十几 MB、CPU 停滞，7s 正常出 BSP 卡住）。
    [IO.File]::WriteAllText($dst, $patched, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host ("夹具 VMF：{0}  {1:N0} B" -f $dst, (Get-Item -LiteralPath $dst).Length)
    $made += $dst
}

# 编译（单实例：build_stage_compile 内部按阶段串行跑 vbsp/vvis/vrad）
& (Join-Path $RepoRoot 'tool\build_stage_compile.ps1') -Vmf $made -VisJobs $VisJobs -VbspRetries $VbspRetries

# 汇总产物
foreach ($m in $made) {
    $bsp = [System.IO.Path]::ChangeExtension($m, '.bsp')
    if (Test-Path -LiteralPath $bsp) {
        Write-Host ("夹具 BSP：{0}  {1:N0} B" -f $bsp, (Get-Item -LiteralPath $bsp).Length)
    } else {
        Write-Host ("!! 没有产出 BSP：{0}" -f $bsp)
    }
}

