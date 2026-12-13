# =============================================================================
# r523_build_chain.ps1 —— 首图合并链的编译闸门（只跑 vbsp，可选 vvis/vrad）
#
# 为什么单独写一个：首图验收四项里只有「vbsp 0 error / 0 leak」这一项能靠编译器直接给，
# 主连通/密度/Z 都要先拿到 BSP 再进引擎跑 nav_generate。所以合并补丁后第一步只跑 vbsp，
# 拿到 BSP 立刻判闸；vvis/vrad 留到视觉验收阶段再跑（省墙钟）。
#
# 纪律：
#   1) 已有 vbsp/vvis/vrad 在跑就拒绝执行（同一时刻只允许一个编译进程）；
#   2) 不动输入 VMF，产物一律写到 -OutDir，文件名带 -Tag；
#   3) vbsp 只重试退出码 0xC0000005（32 位堆压力随机崩溃），其它非 0 立即停。
#
# 用法：
#   pwsh -NoProfile -File tool\r523_build_chain.ps1 -Vmf 'D:\...\r523_c32_chain.vmf' `
#        -Tag r523_chain1 -OutDir 'D:\L4D2_Work\_r523\_build'
# =============================================================================
param(
  [Parameter(Mandatory = $true)][string]$Vmf,
  [Parameter(Mandatory = $true)][string]$Tag,
  [Parameter(Mandatory = $true)][string]$OutDir,
  [int]$VbspRetries = 2,        # 0xC0000005 专用重试次数
  [switch]$WithVis,             # 加跑 vvis -fast
  [switch]$WithRad              # 加跑 vrad
)

$ErrorActionPreference = 'Continue'
$game  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$vbsp  = Join-Path $game 'bin\vbsp.exe'
$vvis  = Join-Path $game 'bin\vvis.exe'
$vrad  = Join-Path $game 'bin\vrad.exe'

# —— 闸门：编译器占用检查 ——
$busy = Get-Process -Name vbsp, vvis, vrad -ErrorAction SilentlyContinue
if ($busy) { Write-Output ("ABORT: 编译器运行中 id=" + ($busy.Id -join ',')); exit 2 }
if (-not (Test-Path -LiteralPath $Vmf)) { Write-Output "ABORT: VMF 不存在 $Vmf"; exit 2 }

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$base   = [System.IO.Path]::GetFileNameWithoutExtension($Vmf)
$bspOut = Join-Path $OutDir ("{0}_{1}.bsp" -f $Tag, $base)
$logOut = Join-Path $OutDir ("{0}_vbsp.log" -f $Tag)

# —— vbsp（带 0xC0000005 专用重试）——
$tries = 0
$rc = -1
do {
  $tries++
  $sw = [System.Diagnostics.Stopwatch]::StartNew()
  & $vbsp -game $game $Vmf *> $logOut
  $rc = $LASTEXITCODE
  $sw.Stop()
  Write-Output ("VBSP_TRY={0} RC={1} SEC={2}" -f $tries, $rc, [Math]::Round($sw.Elapsed.TotalSeconds, 2))
  # 只有 0xC0000005（32 位堆压力随机崩溃）才重试，其它失败直接停
  $isHeapCrash = ($rc -eq -1073741819) -or ($rc -eq 3221225477)
  if (-not (($rc -ne 0) -and $isHeapCrash -and ($tries -lt ($VbspRetries + 1)))) { break }
} while ($true)

# vbsp 默认把 BSP / PRT 写在与 VMF 同目录同名，这里复制到 OutDir 留档
$bspFromVmf = [System.IO.Path]::ChangeExtension($Vmf, '.bsp')
$prtFromVmf = [System.IO.Path]::ChangeExtension($Vmf, '.prt')
if ((Test-Path -LiteralPath $bspFromVmf) -and ($rc -eq 0)) {
  Copy-Item -LiteralPath $bspFromVmf -Destination $bspOut -Force
}
# vvis/vrad 读 .prt，必须与本脚本落档的 BSP 同目录同名，否则报 LoadPortals 失败
if ((Test-Path -LiteralPath $prtFromVmf) -and ($rc -eq 0)) {
  Copy-Item -LiteralPath $prtFromVmf -Destination ([System.IO.Path]::ChangeExtension($bspOut, '.prt')) -Force
}

$linPath = [System.IO.Path]::ChangeExtension($Vmf, '.lin')
$leak = Test-Path -LiteralPath $linPath

# —— 日志关键行统计 ——
$errCnt = 0; $leakCnt = 0; $modelErr = 0
if (Test-Path -LiteralPath $logOut) {
  $errCnt   = (Select-String -LiteralPath $logOut -Pattern '(?m)^Error:' -AllMatches).Count
  $leakCnt  = (Select-String -LiteralPath $logOut -Pattern 'LEAK' -AllMatches).Count
  $modelErr = (Select-String -LiteralPath $logOut -Pattern 'Error loading studio model' -AllMatches).Count
}

# —— 可选：vvis / vrad ——
if ($WithVis -and ($rc -eq 0) -and (Test-Path -LiteralPath $bspOut)) {
  $swV = [System.Diagnostics.Stopwatch]::StartNew()
  & $vvis -game $game -fast $bspOut *> (Join-Path $OutDir ("{0}_vvis.log" -f $Tag))
  $rcV = $LASTEXITCODE; $swV.Stop()
  Write-Output ("VVIS_RC={0} SEC={1}" -f $rcV, [Math]::Round($swV.Elapsed.TotalSeconds, 2))
}
if ($WithRad -and ($rc -eq 0) -and (Test-Path -LiteralPath $bspOut)) {
  $swR = [System.Diagnostics.Stopwatch]::StartNew()
  & $vrad -game $game $bspOut *> (Join-Path $OutDir ("{0}_vrad.log" -f $Tag))
  $rcR = $LASTEXITCODE; $swR.Stop()
  Write-Output ("VRAD_RC={0} SEC={1}" -f $rcR, [Math]::Round($swR.Elapsed.TotalSeconds, 2))
}

# —— 汇总 JSON（供组织者回写报告）——
$summary = [ordered]@{
  tag        = $Tag
  vmf        = $Vmf
  bsp        = if (Test-Path -LiteralPath $bspOut) { $bspOut } else { $null }
  bsp_bytes  = if (Test-Path -LiteralPath $bspOut) { (Get-Item -LiteralPath $bspOut).Length } else { 0 }
  vbsp_rc    = $rc
  vbsp_tries = $tries
  leak_pointfile = $leak
  log_error_count = $errCnt
  log_leak_hits   = $leakCnt
  studio_model_errors = $modelErr
  utc = (Get-Date).ToUniversalTime().ToString('s')
}
$jsonPath = Join-Path $OutDir ("{0}_summary.json" -f $Tag)
$summary | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $jsonPath -Encoding utf8
$summary | ConvertTo-Json -Depth 4
if ($rc -ne 0) { exit 3 }
