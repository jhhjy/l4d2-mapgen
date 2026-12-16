# -*- coding: utf-8 -*-
# =============================================================================
# chain_first_map.ps1 —— 首图完整链路一键串联（编译 → 静态门禁 → 216 实拍 → 截图门禁 → 汇总 JSON）
#
# 【设计纸 · 动手前先写清】
# -----------------------------------------------------------------------------
# 输入（全部显式传参，脚本内不写死任何 pin 编号/路径分支）
#   -Vmf     必填，源 VMF 绝对路径
#   -OutDir  必填，本图的工作目录（编译产物、批次图、汇总 JSON 都落这里）
#   -Name    选填，默认取 VMF 文件名（不含扩展名）；BSP/VMF/日志三者同名
#   -Plan    选填，216 机位总计划（默认仓库 maps\plan_v6.json）；分档计划按 <Plan>_bN.json 找
#   -Nav     选填，已有 .nav（缺则 nav 项记 UNKNOWN，不阻断）
#   -Batches 选填，分档批次号列表（默认 1..5，对应 36/48/42/60/30 五批）
#   -SkipShots 选填，只跑编译+静态门禁（调试用，结果标 INCOMPLETE，不许当验收）
#
# 步骤与失败点（每步都有前置检查与明确退出码）
#   S0 前置自检     失败点：VMF 不存在 / 名称含非法字符 / 工具缺失 / 磁盘不可写   → 退出码 2
#   S0.5 单实例闸门 失败点：left4dead2 或 vbsp/vvis/vrad 在跑，等到超时仍未释放   → 退出码 2
#   S1 编译         失败点：build.ps1 退出码 9（槽位被占）、任一阶段 rc≠0、
#                            vbsp 日志出现 leak/duplicate plane/bounds out of range → 退出码 3
#   S2 静态门禁     失败点：gate.ps1 未产出 JSON、NOT_MET>0、MISMATCH>0            → 退出码 4
#                            （shot.* 此时应为 UNKNOWN，属预期，不判失败）
#   S3 装图+实拍    失败点：mk_chain36 报错、注入后 BSP 未变大（ENTDATA 没写进去）、
#                            游戏起不来、张数少于计划数（掉帧/抢前台失败）        → 退出码 5 / 6
#   S4 截图门禁     失败点：shot.overexposed / shot.too_dark 任一 NOT_MET          → 退出码 7
#   S5 汇总 JSON    落 <OutDir>\chain_<Name>_<stamp>.json，含每步耗时/rc/关键读数
#
# 纪律（照抄项目判据，不改阈值；阈值真源是 reports\r517_criteria.json 与 gate.ps1 的 $THRESH）
#   1) 判读只认 numpy 三通道等权 mean + 三通道同≥250：本脚本只调 gate.ps1/shot_score.py，不自己算亮度；
#      绝不解析 shoot 脚本每站打印的 inline「亮度=/过曝=」（与判据口径差 3~5 倍）。
#   2) 装图只能走 mk_chain36.py（注入 pvc 相机链）；手工拷 BSP 必废片。
#   3) 任一步失败立刻停并打印原因 + 现场路径，不"带病继续"，不把 UNKNOWN 当 PASS。
#   4) 不删除任何用户产物：装进 maps 的临时图只在最后提示路径，由人决定是否清。
# =============================================================================
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$Vmf,
  [Parameter(Mandatory=$true)][string]$OutDir,
  [string]$Name = "",
  [string]$Plan = "",
  [string]$Nav = "",
  [int[]]$Batches = @(1,2,3,4,5),
  [int]$SlotWaitSec = 600,
  [switch]$SkipShots
)

$ErrorActionPreference = 'Stop'

# ---------- 固定工具位（只放"工具在哪"，不放任何版次/图名） ----------
$GAME   = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$MAPS   = Join-Path $GAME 'left4dead2\maps'
$REPO   = 'D:\L4D2_Work\repo'
$BUILD  = Join-Path $REPO 'tool\build.ps1'
$GATE   = Join-Path $REPO 'tool\gate.ps1'
$CHAIN  = 'D:\L4D2_Work\_r526\verify\mk_chain36.py'
$SHOOT  = 'D:\L4D2_Work\_r526\verify\r526_shoot36.ps1'
$PY     = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

# ---------- 汇总容器 ----------
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$Steps = New-Object System.Collections.ArrayList
$T0 = Get-Date

function Say([string]$m){
  # 同时打屏与落日志：日志名固定，避免每次覆盖历史（有人要看上一次次跑为什么停）
  $line = "[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m
  Write-Host $line
  Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
}
function Step([string]$name,[string]$status,[string]$detail,[double]$sec){
  # 每步一行，最后原样进汇总 JSON
  [void]$Steps.Add([ordered]@{ step = $name; status = $status; detail = $detail; sec = [Math]::Round($sec,1) })
}
function Die([int]$code,[string]$msg){
  Say ("[停] " + $msg)
  Step 'ABORT' 'FAIL' $msg 0
  $doc = [ordered]@{
    schema  = 'chain_first_map/1'
    vmf     = $Vmf
    name    = $Name
    out_dir = $OutDir
    started = $T0.ToString('yyyy-MM-dd HH:mm:ss')
    verdict = 'ABORT'
    exit_code = $code
    steps   = $Steps
  }
  $doc | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $OutDir ("chain_" + $Name + "_" + $Stamp + ".json")) -Encoding UTF8
  Say ("[停] 汇总 JSON 已落 " + (Join-Path $OutDir ("chain_" + $Name + "_" + $Stamp + ".json")))
  exit $code
}

# =============================================================================
# S0 前置自检
# =============================================================================
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$LogPath = Join-Path $OutDir ("chain_" + $Name + "_" + $Stamp + ".log")

# 先把 Name 定下来（汇总 JSON / 日志名都要用它），再检查 VMF 是否存在
if ([string]::IsNullOrWhiteSpace($Name)) { $Name = [IO.Path]::GetFileNameWithoutExtension($Vmf) }
if ([string]::IsNullOrWhiteSpace($Name)) { $Name = 'chain_unnamed' }
if (-not (Test-Path -LiteralPath $Vmf)) { Die 2 ("VMF 不存在：" + $Vmf) }
# 名字只允许字母数字下划线：地图名要进引擎命令行，空格与中文都会在后续 launcher 里炸
if ($Name -notmatch '^[A-Za-z0-9_\-]+$') { Die 2 ("-Name 只允许字母数字下划线连字符，当前：" + $Name) }
if (-not (Test-Path -LiteralPath $PY)) { Die 2 ("Python 不存在：" + $PY) }
foreach($t in @($BUILD,$GATE,$CHAIN,$SHOOT)){ if (-not (Test-Path -LiteralPath $t)) { Die 2 ("工具缺失：" + $t) } }
# 计划文件：总计划用 -Plan，分档计划按 <Plan>_bN.json 找；两者都不硬编码图名
if ([string]::IsNullOrWhiteSpace($Plan)) { $Plan = Join-Path $REPO 'maps\plan_v6.json' }
$PlanBase = [IO.Path]::GetFileNameWithoutExtension($Plan)
$PlanDir  = Split-Path -Parent $Plan
Say ("S0 通过：name=" + $Name + "  plan=" + $Plan + "  batches=" + ($Batches -join ','))

# =============================================================================
# S0.5 单实例闸门：编译位与游戏位都必须空出来，否则等；等不到就报错退出
# =============================================================================
$tS = Get-Date
$waited = 0
while ($true) {
  $busy = @(Get-Process left4dead2,vbsp,vvis,vrad -ErrorAction SilentlyContinue)
  if ($busy.Count -eq 0) { break }
  if ($waited -ge $SlotWaitSec) {
    Die 2 ("槽位仍被占用超过 " + $SlotWaitSec + "s：" + (($busy | ForEach-Object { $_.Name + "(" + $_.Id + ")" }) -join ', '))
  }
  if ($waited % 30 -eq 0) { Say ("  等槽位：占用者 " + (($busy | ForEach-Object { $_.Name + "(" + $_.Id + ")" }) -join ', ') + "，已等 " + $waited + "s") }
  Start-Sleep -Seconds 5
  $waited += 5
}
Step 'S0.5 单实例闸门' 'PASS' ("等待 " + $waited + "s") ((Get-Date)-$tS).TotalSeconds

# =============================================================================
# S1 编译（vbsp/vvis/vrad，vrad 固定 -both 由 build.ps1 内部保证）
# =============================================================================
$t = Get-Date
& powershell -NoProfile -ExecutionPolicy Bypass -File $BUILD -Vmf $Vmf -OutDir $OutDir -Name $Name 2>&1 |
  ForEach-Object { Say ("  build: " + $_) }
$rcBuild = $LASTEXITCODE
if ($rcBuild -eq 9) { Die 2 '编译位被占（build.ps1 退出码 9）：有别的编译在跑，重试或等人' }
if ($rcBuild -ne 0) { Die 3 ("build.ps1 退出码 " + $rcBuild) }

$BuildJson = Join-Path $OutDir ($Name + '.build.json')
if (-not (Test-Path -LiteralPath $BuildJson)) { Die 3 ("编译没有产出 " + $BuildJson) }
$bj = Get-Content -LiteralPath $BuildJson -Raw | ConvertFrom-Json
$badStages = @($bj.stages | Where-Object { $_.rc -ne 0 })
if ($badStages.Count -gt 0) {
  Die 3 ("编译阶段失败：" + (($badStages | ForEach-Object { $_.stage + " rc=" + $_.rc }) -join ', '))
}
$Bsp = $bj.bsp
if (-not (Test-Path -LiteralPath $Bsp)) {
  # 有的 build 记录只有相对名，这里退回 <OutDir>\<Name>.bsp
  $Bsp = Join-Path $OutDir ($Name + '.bsp')
  if (-not (Test-Path -LiteralPath $Bsp)) { Die 3 '编译记录里的 BSP 不存在' }
}
# vbsp 侧三条硬错：留空判定交给 gate，但这里先拦一次，避免白跑 216
$vbspLog = Join-Path $OutDir ($Name + '.vbsp.log')
if (Test-Path -LiteralPath $vbspLog) {
  $hit = Select-String -Path $vbspLog -Pattern 'leak|LEAK|duplicate plane|bounds out of range|not loaded correctly' -ErrorAction SilentlyContinue
  if ($hit) { Die 3 ("vbsp 日志有硬错：" + (($hit | Select-Object -First 3 | ForEach-Object { $_.Line.Trim() }) -join ' | ')) }
}
$bspBytes = (Get-Item -LiteralPath $Bsp).Length
Say ("S1 通过：BSP " + $bspBytes + " B")
Step 'S1 编译' 'PASS' ("bsp=" + $bspBytes + " vrad degenerate=" + $bj.vrad.degenerateFaces) ((Get-Date)-$t).TotalSeconds

# =============================================================================
# S2 静态门禁（不带截图）：NOT_MET / MISMATCH 任一 >0 就停
# =============================================================================
$t = Get-Date
$GateStatic = Join-Path $OutDir ('gate_static_' + $Name + '.json')
$args2 = @('-NoProfile','-ExecutionPolicy','Bypass','-File',$GATE,'-Vmf',$Vmf,'-Bsp',$Bsp,
           '-VbspLog',(Join-Path $OutDir ($Name + '.vbsp.log')),
           '-VvisLog',(Join-Path $OutDir ($Name + '.vvis.log')),
           '-VradLog',(Join-Path $OutDir ($Name + '.vrad.log')),
           '-Json',$GateStatic)
if (-not [string]::IsNullOrWhiteSpace($Nav)) { $args2 += @('-Nav',$Nav) }
& powershell @args2 2>&1 | ForEach-Object { Say ("  gate(static): " + $_) }
if (-not (Test-Path -LiteralPath $GateStatic)) { Die 4 '静态门禁没有产出 JSON' }
$gs = Get-Content -LiteralPath $GateStatic -Raw | ConvertFrom-Json
if ($gs.counts.not_met -gt 0 -or $gs.counts.mismatch -gt 0) {
  $bad = @($gs.results | Where-Object { $_.状态 -eq 'NOT_MET' -or $_.状态 -eq 'MISMATCH' } |
           ForEach-Object { $_.判据 + "=" + $_.状态 + "(" + $_.实测 + ")" })
  Die 4 ("静态门禁未过：" + ($bad -join ' | '))
}
Say ("S2 通过：PASS " + $gs.counts.pass + " / UNKNOWN " + $gs.counts.unknown + " / 分 " + $gs.quality_score)
Step 'S2 静态门禁' 'PASS' ("score=" + $gs.quality_score + " unknown=" + $gs.counts.unknown) ((Get-Date)-$t).TotalSeconds

if ($SkipShots) {
  Say '已按 -SkipShots 跳过实拍：结果标 INCOMPLETE，不得当验收'
  Step 'S3-S4 实拍与截图门禁' 'SKIPPED' '-SkipShots' 0
}

# =============================================================================
# S3 装图 + 216 实拍（每批：注入相机链 → 起图拍 → 核张数）
# =============================================================================
$ShotsRoot = Join-Path $OutDir 'shots'
$shotRes = [ordered]@{}
if (-not $SkipShots) {
  New-Item -ItemType Directory -Force -Path $ShotsRoot | Out-Null
  foreach ($b in $Batches) {
    $t = Get-Date
    $planB = Join-Path $PlanDir ($PlanBase + '_b' + $b + '.json')
    if (-not (Test-Path -LiteralPath $planB)) { Die 5 ("缺分档计划：" + $planB) }
    $nCam = @((Get-Content -LiteralPath $planB -Raw | ConvertFrom-Json).cameras).Count
    if ($nCam -le 0) { Die 5 ("分档计划没有机位：" + $planB) }

    # 地图名从 Name 派生，不出现任何固定版本号；每批一个独立名字，避免互相覆盖
    $mapName = 'sgm_' + $Name + '_b' + $b
    $dstBsp  = Join-Path $MAPS ($mapName + '.bsp')

    # 单实例：上一批的游戏必须退干净再注入
    while (@(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count -gt 0) { Start-Sleep -Seconds 5 }
    $preBytes = 0
    if (Test-Path -LiteralPath $dstBsp) { $preBytes = (Get-Item -LiteralPath $dstBsp).Length }

    & $PY $CHAIN --base $Bsp --plan $planB --dst $dstBsp --no-disable --on 10 --step 14 --extra-gap-sec 0 --markers 2>&1 |
      ForEach-Object { Say ("  mk: " + $_) }
    if ($LASTEXITCODE -ne 0) { Die 5 ("mk_chain36 退出码 " + $LASTEXITCODE + "，计划 " + $planB) }
    if (-not (Test-Path -LiteralPath $dstBsp)) { Die 5 ("注入后没有 BSP：" + $dstBsp) }
    $dstBytes = (Get-Item -LiteralPath $dstBsp).Length
    # 注入成功的最低证据：文件必须比源 BSP 大（ENTDATA 增加了 pvc 实体）
    if ($dstBytes -le (Get-Item -LiteralPath $Bsp).Length) {
      Die 5 ("注入后 BSP 没有变大（" + $dstBytes + " <= " + (Get-Item -LiteralPath $Bsp).Length + "），ENTDATA 没写进去")
    }

    $shotsB = Join-Path $ShotsRoot ('b' + $b)
    & powershell -NoProfile -ExecutionPolicy Bypass -File $SHOOT `
        -MapName $mapName -PlanJson $planB -ShotsDir $shotsB -Stage ($Name + '_b' + $b) `
        -NamePrefix $Name -UseMarker -ExpectShots $nCam 2>&1 | ForEach-Object { Say ("  sh: " + $_) }

    $png = @(Get-ChildItem -LiteralPath $shotsB -Filter *.png -ErrorAction SilentlyContinue).Count
    $shotRes['b' + $b] = [ordered]@{ plan = $planB; expect = $nCam; got = $png; map = $mapName; bsp_bytes = $dstBytes }
    if ($png -lt $nCam) {
      Die 6 ("b" + $b + " 掉帧：出图 " + $png + " / 计划 " + $nCam + "，目录 " + $shotsB)
    }
    Say ("S3 b" + $b + " 完成 " + $png + "/" + $nCam)
    Step ('S3 实拍 b' + $b) 'PASS' ($png.ToString() + ' 张') ((Get-Date)-$t).TotalSeconds
  }
}

# =============================================================================
# S4 截图门禁（shot_score.py 递归读 b1..b5，与历史 216 基线同口径）
# =============================================================================
if (-not $SkipShots) {
  $t = Get-Date
  $GateShots = Join-Path $OutDir ('gate_shots_' + $Name + '.json')
  & powershell -NoProfile -ExecutionPolicy Bypass -File $GATE -Vmf $Vmf -Bsp $Bsp `
      -VbspLog (Join-Path $OutDir ($Name + '.vbsp.log')) `
      -VvisLog (Join-Path $OutDir ($Name + '.vvis.log')) `
      -VradLog (Join-Path $OutDir ($Name + '.vrad.log')) `
      -Shots $ShotsRoot -Json $GateShots 2>&1 | ForEach-Object { Say ("  gate(shots): " + $_) }
  if (-not (Test-Path -LiteralPath $GateShots)) { Die 7 '截图门禁没有产出 JSON' }
  $go = Get-Content -LiteralPath $GateShots -Raw | ConvertFrom-Json
  $overRow = $go.results | Where-Object { $_.判据 -like 'shot.overexposed*' }
  $darkRow = $go.results | Where-Object { $_.判据 -like 'shot.too_dark*' }
  $badShot = @($go.results | Where-Object { $_.判据 -like 'shot.*' -and $_.状态 -ne 'PASS' })
  if ($badShot.Count -gt 0) {
    Die 7 ("截图门禁未过：" + (($badShot | ForEach-Object { $_.判据 + "=" + $_.状态 + "(" + $_.实测 + ")" }) -join ' | '))
  }
  Say ("S4 通过：过曝 " + $overRow.实测 + "；过暗 " + $darkRow.实测 + "；总分 " + $go.quality_score)
  Step 'S4 截图门禁' 'PASS' ("expo=" + $overRow.实测 + " dark=" + $darkRow.实测 + " score=" + $go.quality_score) ((Get-Date)-$t).TotalSeconds
} else {
  $go = $null
}

# =============================================================================
# S5 汇总 JSON
# =============================================================================
$verdict = if ($SkipShots) { 'INCOMPLETE' } else { 'PASS' }
$doc = [ordered]@{
  schema    = 'chain_first_map/1'
  name      = $Name
  vmf       = $Vmf
  bsp       = $Bsp
  nav       = $Nav
  plan      = $Plan
  out_dir   = $OutDir
  shots     = $ShotsRoot
  started   = $T0.ToString('yyyy-MM-dd HH:mm:ss')
  finished  = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
  total_sec = [Math]::Round(((Get-Date)-$T0).TotalSeconds,1)
  verdict   = $verdict
  bsp_bytes = $bspBytes
  build     = [ordered]@{ stages = @($bj.stages | ForEach-Object { [ordered]@{ stage=$_.stage; rc=$_.rc; sec=$_.sec } }); vrad_degenerate = $bj.vrad.degenerateFaces }
  gate_static = [ordered]@{ json=$GateStatic; score=$gs.quality_score; counts=$gs.counts; nav = (($gs.results | Where-Object { $_.判据 -like 'nav.*' }).实测) }
  gate_shots  = if ($go) { [ordered]@{ json=$GateShots; score=$go.quality_score; counts=$go.counts; expo=(($go.results | Where-Object { $_.判据 -like 'shot.overexposed*' }).实测); dark=(($go.results | Where-Object { $_.判据 -like 'shot.too_dark*' }).实测) } } else { $null }
  batches   = $shotRes
  steps     = $Steps
  # 收尾提示：装进 maps 的临时图不删，交给人决定（删除一律走回收站）
  installed = @($shotRes.Keys | ForEach-Object { Join-Path $MAPS ($shotRes[$_].map + '.bsp') })
}
$FinalJson = Join-Path $OutDir ('chain_' + $Name + '_' + $Stamp + '.json')
$doc | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $FinalJson -Encoding UTF8
Say ("=== 结束 verdict=" + $verdict + "  用时 " + $doc.total_sec + "s  汇总 " + $FinalJson)
exit 0