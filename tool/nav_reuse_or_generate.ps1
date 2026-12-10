# R501 · NAV 复用/重生成 分流器
# 作用：编译出新 BSP 之后，先判断「几何有没有变」。
#   没变 → 移植旧 BSP 的内嵌 pak、复用旧 .nav、打 header，完全不启动引擎；
#   变了 → 返回退出码 3，由调用方回落到 tool\nav_generate_map.ps1 走真 navgen。
#
# 依据与验证见 reports\r500_nav_reuse_offline.md：
#   编译产物 + 旧合并 pak 能逐字节复现 nav_generate 的收口文件（SHA256 相同）。
#
# 用法：
#   pwsh -NoProfile -File tool\nav_reuse_or_generate.ps1 `
#       -Map all15_cruise_r496_c1 `
#       -PrevBsp maps\all15_cruise_r496_c1.bsp `
#       -PrevNav maps\all15_cruise_r496_c1.nav `
#       -NewBsp  D:\L4D2_Work\R497_gen\all15_cruise_r497_c1.bsp `
#       -OutDir  D:\L4D2_Work\R501_reuse [-DryRun]
#
# 退出码：0 = 已复用，产物在 -OutDir；3 = 必须跑 navgen；2 = 参数/前置错误

param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$PrevBsp,
    [Parameter(Mandatory = $true)][string]$PrevNav,
    [Parameter(Mandatory = $true)][string]$NewBsp,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$DecideTool = Join-Path $ProjectRoot 'tool\r499_nav_reuse_decide.mjs'
$GraftTool  = Join-Path $ProjectRoot 'tool\r499_bsp_graft_pak.mjs'

function Fail($msg) {
    Write-Host ("X " + $msg) -ForegroundColor Red
    exit 2
}

# ---------- 前置检查 ----------
# 【地图名必须一致】pak 里有以地图名命名的条目（例如 s/<map>/… 的 cubemap 补丁 vmt），
# 所以移植只能在"同一张图的不同版本"之间做。R501 实测：把 r496 的 pak 移植到 r497 编译产物，
# 产物大小对得上但 SHA 不同，就是被这些名字条目带的。
$namePrev = [System.IO.Path]::GetFileNameWithoutExtension($PrevBsp)
$nameNew  = [System.IO.Path]::GetFileNameWithoutExtension($NewBsp)
if ($namePrev -ne $Map -or $nameNew -ne $Map) {
    Write-Host ("X 地图名不一致：-Map=$Map  旧BSP=$namePrev  新BSP=$nameNew") -ForegroundColor Red
    Write-Host '  pak 内含地图名相关条目，跨名移植会产出不可信的 BSP；请用同名产物。' -ForegroundColor Red
    exit 2
}

foreach ($p in @($PrevBsp, $PrevNav, $NewBsp)) {
    # PrevNav 允许相对工程根
    $full = if ([System.IO.Path]::IsPathRooted($p)) { $p } else { Join-Path $ProjectRoot $p }
    if (-not (Test-Path -LiteralPath $full)) { Fail "找不到 $p" }
}
if (-not (Test-Path -LiteralPath $DecideTool)) { Fail '缺少 tool\r499_nav_reuse_decide.mjs' }
if (-not (Test-Path -LiteralPath $GraftTool))  { Fail '缺少 tool\r499_bsp_graft_pak.mjs' }

$PrevBspFull = if ([System.IO.Path]::IsPathRooted($PrevBsp)) { $PrevBsp } else { Join-Path $ProjectRoot $PrevBsp }
$PrevNavFull = if ([System.IO.Path]::IsPathRooted($PrevNav)) { $PrevNav } else { Join-Path $ProjectRoot $PrevNav }
$NewBspFull  = if ([System.IO.Path]::IsPathRooted($NewBsp))  { $NewBsp }  else { Join-Path $ProjectRoot $NewBsp }

Write-Host ''
Write-Host "== NAV 分流：$Map ==" -ForegroundColor Cyan
Write-Host ("  旧 BSP : " + (Get-Item -LiteralPath $PrevBspFull).Length.ToString('N0') + " B")
Write-Host ("  新 BSP : " + (Get-Item -LiteralPath $NewBspFull).Length.ToString('N0') + " B")

# ---------- 第一步：判定 ----------
$lines = & node $DecideTool --before $PrevBspFull --after $NewBspFull --nav $PrevNavFull 2>&1
$code = $LASTEXITCODE
$lines | ForEach-Object { Write-Host ('  ' + $_) }

if ($code -eq 3) {
    Write-Host '  → 判定 NEED_NAVGEN，交回 navgen 流程' -ForegroundColor Yellow
    exit 3
}
if ($code -ne 0) { Fail "判定器异常退出（$code）" }

# ---------- 第二步：移植 pak ----------
if ($DryRun) {
    Write-Host '  [DryRun] 跳过移植与写盘' -ForegroundColor DarkGray
    Write-Host 'REUSE_OK'
    exit 0
}

if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }
$OutBsp = Join-Path $OutDir ($Map + '.bsp')
$OutNav = Join-Path $OutDir ($Map + '.nav')

& node $GraftTool --from $PrevBspFull --to $NewBspFull --out $OutBsp --force 2>&1 | ForEach-Object { Write-Host ('  ' + $_) }
if ($LASTEXITCODE -ne 0) { Fail 'pak 移植失败' }

# ---------- 第三步：复写 .nav 并校 header bspSize ----------
$navBytes = [System.IO.File]::ReadAllBytes($PrevNavFull)
$bspSize = (Get-Item -LiteralPath $OutBsp).Length
$oldSize = [BitConverter]::ToInt32($navBytes, 12)
if ($oldSize -ne $bspSize) {
    # NAV v16 头：+0 magic、+4 version、+8 subversion、+12 bspSize
    # 只改这 4 个字节，NAV 数据区一个字节都不动
    $patch = [BitConverter]::GetBytes([int]$bspSize)
    [Array]::Copy($patch, 0, $navBytes, 12, 4)
    Write-Host ("  · NAV 头 bspSize：{0:N0} → {1:N0}" -f $oldSize, $bspSize)
} else {
    Write-Host '  · NAV 头 bspSize 已等于新 BSP 大小，无需改'
}
[System.IO.File]::WriteAllBytes($OutNav, $navBytes)

# ---------- 第四步：自检 ----------
$magic = [uint32][BitConverter]::ToUInt32($navBytes, 0)
if ($magic -ne [uint32]4277009102) { Fail ("NAV magic 异常：0x{0:X}" -f $magic) }  # 0xFEEDFACE 超出 Int32，必须按 uint32 比
if ([BitConverter]::ToInt32($navBytes, 12) -ne $bspSize) { Fail 'NAV 头 bspSize 改写后仍不等，拒绝交付' }

Write-Host ''
Write-Host ("  产物：{0}  {1:N0} B" -f $OutBsp, $bspSize) -ForegroundColor Green
Write-Host ("        {0}  {1:N0} B" -f $OutNav, $navBytes.Length) -ForegroundColor Green
Write-Host 'REUSE_OK'
exit 0
