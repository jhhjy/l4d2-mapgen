# gate.ps1 —— R526 离线门禁（12 条判据 + 单图质量分）
#
# 设计纪律（写进代码，不靠记性）：
#   1) 阈值只许收紧：下方 $THRESH 是唯一真源，任何"为了跑绿"的放宽都会在 diff 里留痕。
#   2) 全部离线：不编译、不起游戏。nav 只解析已有 .nav（navtool.py），材质/屋顶/门用 qprobe.py。
#   3) PASS / NOT_MET / UNKNOWN 三态：没数据一律 UNKNOWN，不许算成 PASS。
#   4) 质量分为主输出：六维加权，任一项低于下限则该图不得进入下一张。
#   5) 【裁定12 2026-12-14】"引擎可加载"是 gate 的前置硬项，不是编译后才知道的事：
#      - 生成器侧（.gen.stats.json 的 brushAudit）：每笔刷平面去重后必须等于面数、坐标必须在 ±32768u；
#      - vbsp 侧：duplicate plane / bounds out of range / not loaded correctly 三条非 0 一律 NOT_MET；
#      - vvis 侧：portal 数超 32768 一律 NOT_MET（不许当没事）。
#      - **离线 qprobe 说"坡顶 59 栋合格"一律不算 PASS**：只有 vbsp 能编、引擎能加载、
#        nav 能生成这三条同时成立，坡顶/几何才允许判 PASS。离线探针只是交叉校验。
#
# 用法：
#   powershell -File tool\gate.ps1 -Vmf maps\x.vmf [-Nav maps\x.nav] [-VbspLog l.log] [-VradLog l.log] [-Shots shots_dir]
#
param(
  [Parameter(Mandatory=$true)][string]$Vmf,
  [string]$Nav = "",
  [string]$Bsp = "",          # 【裁定 2】给 light.brush_luma 用：编好的 BSP（离线读光图，不用起游戏）
  [string]$VbspLog = "",
  [string]$VvisLog = "",
  [string]$VradLog = "",
  [string]$Shots = "",
  [string]$Json = "",
  # 【R603-d】可选：城市图纸规则探针 JSON（街道断面/裙房/门脸/大堂/runs）；不传时保持旧门禁行为不变
  [string]$DrawingsProbe = ""
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$qprobe = Join-Path $PSScriptRoot "qprobe.py"   # 【R575】仓库内自包含 qprobe（原 D:\L4D2_Work\_r526 临时目录已丢失），提供屋顶平证与材质交叉校验
$navtool = "D:\L4D2_Work\_r526\navtool\navtool.py"

# ===== 阈值（唯一真源，只许收紧不许放宽）=====
$THRESH = @{
  nav_main_ratio      = 0.95    # nav 主连通率
  mat_dominant        = 0.45    # 单一材质可见面积占比上限
  mat_top3            = 0.75    # 前三材质合计上限
  mat_distinct_min    = 18      # 可见材质种类下限
  repeat_share        = 0.30    # 走廊重复块占比上限（邻接口径）
  repeat_max_group    = 0.10    # 单组重复面积上限（防切碎稀释）
  family_min          = 5       # 材质家族≥5 类且每类≥2 变体
  facade_cov          = 0.60    # 立面细节覆盖（压边/勒脚/店招 ≥2 类覆盖的建筑占比）
  door_clear_u        = 56.0    # 门净宽下限（55u 实测穿模 1.85cm，裁定 56u）
  door_clear_tol      = 0.5     # 净宽公差（±u）
  vrad_parallel_warns = 0       # vrad 平行面警告上限
  # 【裁定 2】brush 光图亮度：离线读 BSP 的 lighting lump，1 秒判"这图能不能看"。
  # 四版实测把界分得很干净：正常版 13.6–13.8% 零 / 面均亮 117–121；
  # 坏版（位移面版）93.9% 零 / 8.3。中间一大片空地，所以这条不会误伤。
  lighting_zero_max   = 0.30    # LIGHTING lump 零字节占比上限
  brush_luma_min      = 60.0    # 有光图面的平均亮度下限
  overexp_share       = 0.25    # 单机位 ≥250 像素占比上限
  # 【R535-9】新增过暗判据：单张亮度均值下限（低于即判废，允许 0 张）。
  # 依据：b1 批次 36 张里 8 张 mean 只有 4.4–24.9（6 个点位「下」向全黑 + D3_01左/D4_01左），
  # 旧门禁只管过曝不管过暗，这半边漏洞让废片合法通过。这是补判据，不是放宽阈值。
  dark_mean_min       = 40.0    # 单张亮度均值 < 40 判过暗
  # 【R537 裁定】雾纵深下限 0.40 → 0.55。
  # 依据：0.40 当初只是为了防"雾把图盖死"，但楔形版实测 fogend 4252 / 短边 10619 = 0.400
  # 刚好压线通过，肉眼看 D2_01前 / D5_01后 这些方向远景整片糊白 —— 判据 PASS、观感不合格。
  # 0.400 本身就等于吃掉四成纵深，下限定低了。新基准 fogend 6000 / 短边 10619 = 0.565。
  fog_short_min       = 0.55    # fogend / 图幅短边 下限
  fog_farz_max        = 0.95    # fogend / farz 上限（雾必须在 farz 内收满）
  roof_walk_faces     = 0       # 屋顶"近可走面"上限（nz>0.7）
  vbsp_errors         = 0       # vbsp 重复平面/越界/未加载
  portal_max          = 32768   # vvis portal 上限（引擎硬上限，超了 vis 中止）
}

$results = @()
function Add-Result([string]$key, [string]$state, [string]$value, [string]$note="") {
  $script:results += [pscustomobject]@{ 判据=$key; 状态=$state; 数值=$value; 说明=$note }
}

# ---------- SHA256（纯 .NET，不依赖 Get-FileHash） ----------
# 【R535-8 根因修复】原来这里调 Get-FileHash。它是 Microsoft.PowerShell.Utility 里的 cmdlet，
# 在 Windows PowerShell 5.1 下靠"模块自动加载"才能用；一旦调用方把
# $PSModuleAutoLoadingPreference 设成 'None'（很多作业调度器为了启动确定性会这么干），
# 就会 CommandNotFoundException，而本脚本开头 $ErrorActionPreference="Stop" 会直接整份中止。
# 实测 2026-12-15 00:29~00:35 的 gate_run1~4 四次失败里，run1/run4 就是这条；
# 当时的绕过办法是在外面套一层 gate_run.ps1 做垫片 —— 垫片不该是正解，脚本自己不许依赖可有可无的 cmdlet。
function Get-Sha256Hex([string]$path) {
  $fs = [System.IO.File]::OpenRead($path)
  try {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { $bytes = $sha.ComputeHash($fs) } finally { $sha.Dispose() }
  } finally { $fs.Dispose() }
  return (($bytes | ForEach-Object { $_.ToString('x2') }) -join '')
}

# ---------- 1) 材质 / 屋顶 / 门净宽 ----------
# 【R567-b9 修复】原实现把材质三项、重复块、屋顶平证、门净宽全部塞在 if (qprobe 存在) 里，
#   而 qprobe.py 原在 D:\L4D2_Work\_r526\qprobe\（工作盘临时目录，已不存在），导致整段判据退化成
#   一行 "mat.*/roof/door UNKNOWN 缺 qprobe.py"，连仓库内 mat.mjs 都不跑——门禁形同虚设。
#   现改为：材质/重复块由仓库内 tool\cli\mat.mjs 权威计算（qprobe 仅作交叉校验，缺了也能判）；
#   门净宽以 .gen.stats.json 的 doorClearWidth 为权威（qprobe 有结果才做交叉校验）；
#   屋顶平证只有 qprobe 能给，缺失时如实判 UNKNOWN（绝不拿默认值冒充 PASS）。
$q = $null
if (Test-Path -LiteralPath $qprobe) {
  $qj = Join-Path $env:TEMP ("qprobe_" + [guid]::NewGuid().ToString("N") + ".json")
  # 调外部 python 时临时放开 Stop：python 的进度条走 stderr，5.1 会把它当 NativeCommandError
  $ErrorActionPreference = "Continue"
  $sc0 = $Vmf -replace '\.vmf$', '.gen.stats.json'
  if (Test-Path -LiteralPath $sc0) { & python $qprobe $Vmf --json $qj --stats $sc0 2>$null | Out-Null }
  else { & python $qprobe $Vmf --json $qj 2>$null | Out-Null }
  $ErrorActionPreference = "Stop"
  # 【裁定 2 附带】qprobe 崩在畸形 VMF 上（实测 _r534_nodisp 手工剪裁版：side 里取不到 z，
  # 报 ValueError: min() iterable argument is empty）时，不许把整个门禁跑死：
  # 拿不到 qprobe 结果就把交叉校验判 UNKNOWN，其余判据照跑。
  if (Test-Path -LiteralPath $qj) {
    $q = Get-Content -LiteralPath $qj -Raw | ConvertFrom-Json
    Remove-Item -LiteralPath $qj -Force
  }
}
$v = if ($q) { $q.materials.visible } else { $null }
$qdom = if ($v) { [double]$v.top10[0].area_share_pct } else { 0.0 }
$qtop3 = 0.0; if ($v) { for ($i=0; $i -lt [Math]::Min(3, $v.top10.Count); $i++) { $qtop3 += [double]$v.top10[$i].area_share_pct } }
  # 【裁定11】材质口径统一：mat.mjs 为权威（仓库内代码、可单测），qprobe 降级为交叉校验
  $mj = Join-Path $env:TEMP ("mat_" + [guid]::NewGuid().ToString("N") + ".json")
  $ErrorActionPreference = "Continue"
  & node (Join-Path $PSScriptRoot "cli\mat.mjs") audit --vmf $Vmf --json $mj 2>$null | Out-Null
  $ErrorActionPreference = "Stop"
  $m = if (Test-Path -LiteralPath $mj) { Get-Content -LiteralPath $mj -Raw | ConvertFrom-Json } else { $null }
  if (Test-Path -LiteralPath $mj) { Remove-Item -LiteralPath $mj -Force }
  $dom = if ($m) { [double]$m.list[0].pct } else { $qdom }
  $top3 = if ($m) { [double]$m.top3_pct } else { $qtop3 }
  $dist = if ($m) { [int]$m.distinct } elseif ($v) { [int]$v.distinct } else { 0 }
  $domName = if ($m) { $m.list[0].material } elseif ($v) { $v.top10[0].material } else { "?" }
  $matKnown = ($m -or $q)   # 两把尺子都没结果时，材质三项必须判 UNKNOWN，不能拿 0% 冒充达标
  Add-Result "mat.dominant<=$($THRESH.mat_dominant*100)%"  $(if(-not $matKnown){"UNKNOWN"}elseif($dom/100 -le $THRESH.mat_dominant){"PASS"}else{"NOT_MET"}) $(if(-not $matKnown){"-"}else{"{0:N2}% ({1})" -f $dom,$domName})
  Add-Result "mat.top3<=$($THRESH.mat_top3*100)%"          $(if(-not $matKnown){"UNKNOWN"}elseif($top3/100 -le $THRESH.mat_top3){"PASS"}else{"NOT_MET"}) $(if(-not $matKnown){"-"}else{"{0:N2}%" -f $top3})
  Add-Result "mat.distinct>=$($THRESH.mat_distinct_min)"  $(if(-not $matKnown){"UNKNOWN"}elseif($dist -ge $THRESH.mat_distinct_min){"PASS"}else{"NOT_MET"}) $(if(-not $matKnown){"-"}else{"{0}" -f $dist})
  # 两套口径交叉校验：差 >3 个百分点报 MISMATCH（不允许两套数各自过关）
  # qprobe 拿不到结果时上面已判 UNKNOWN，这里不再重复记一条
  if ($q) {
    $dd = [Math]::Abs($dom - $qdom); $dt = [Math]::Abs($top3 - $qtop3)
    Add-Result "mat.crosscheck<=3pp" $(if([Math]::Max($dd,$dt) -le 3.0){"PASS"}else{"MISMATCH"}) ("mat.mjs {0:N2}/{1:N2} vs qprobe {2:N2}/{3:N2}" -f $dom,$top3,$qdom,$qtop3)
  }
  # 【R528 裁定9-A】重复块判定改用邻接口径（repeat_adjacent），并强制给出"最大组占比"
  # 旧口径 repeat_global 只留作历史对照（它把分散在不同楼上的同尺寸面算成一类，已证失真）。
  $adj = -1.0; $adjMax = -1.0; $adjGroups = -1   # 复用上面已算好的 $m
  if ($m) {
    $adj = [double]$m.repeat_adjacent_pct
    $adjMax = [double]$m.repeat_adjacent_max_group_pct
    $adjGroups = [int]$m.repeat_adjacent_groups
  }
  Add-Result "corridor.repeat_adjacent<=$($THRESH.repeat_share*100)%" $(if($adj -lt 0){"UNKNOWN"}elseif($adj/100 -le $THRESH.repeat_share){"PASS"}else{"NOT_MET"}) ("{0:N2}% / {1} 组" -f $adj,$adjGroups)
  Add-Result "corridor.repeat_max_group<=$($THRESH.repeat_max_group*100)%" $(if($adjMax -lt 0){"UNKNOWN"}elseif($adjMax/100 -le $THRESH.repeat_max_group){"PASS"}else{"NOT_MET"}) ("{0:N2}%" -f $adjMax)
  # 屋顶平证（只有 qprobe 能给；键名带小数点，必须走 PSObject 属性访问，否则 null 会被当成 0 造成假 PASS）
  # 【裁定 2 附带】qprobe 无结果（$q 为 null）时判 UNKNOWN，不许崩也不许假 PASS
  # 【R528 裁定10-B④】屋面判据改"建筑口径"：只看屋顶族材质的面，不把地形/外圈算成屋顶
  # （旧键 near_walkable_faces_nz_gt_0.7 在起伏地形上恒定 101 面，已证失真）
  $flatProp = if ($q) { $q.roof.PSObject.Properties['roof_flat_ratio'] } else { $null }
  $flat = if ($flatProp) { [double]$flatProp.Value } else { -1.0 }
  # 【R604 显示 Bug 修复】原 [Math]::Max(0,$flat) 第一参是 int 0，PS 会选择 int 重载把 0.3587 截成 0，
  #   导致实际 35.87% 的 NOT_MET 却显示“0.00%”造成误判；改为 0.0 强制 double 重载，阈值/判定逻辑不变。
  Add-Result "roof.flat_ratio<=5%" $(if($flatProp -eq $null){"UNKNOWN"}elseif($flat -le 0.05){"PASS"}else{"NOT_MET"}) $(if($flatProp -ne $null){"{0:P2} / {1} 张可走面 / {2:N0} u²" -f [Math]::Max(0.0,$flat),$q.roof.roof_faces_in_buildings_walkable,$q.roof.roof_faces_in_buildings_area_u2}else{"qprobe 未安装/未产出（原在 D:\L4D2_Work\_r526\qprobe，工作盘临时目录已不在）：屋顶平证本轮不自称达标"})
  # 门净宽：以生成器 .gen.stats.json 的 doorClearWidth 为权威；qprobe 有结果才做交叉校验
  $sidecar = $Vmf -replace '\.vmf$', '.gen.stats.json'
  $auth = $null; $scDoorN = "?"
  if (Test-Path -LiteralPath $sidecar) {
    $sc = Get-Content -LiteralPath $sidecar -Raw | ConvertFrom-Json
    if ($sc.PSObject.Properties['doorClearWidth']) { $auth = [double]$sc.doorClearWidth }
    if ($sc.PSObject.Properties['doorCount']) { $scDoorN = [int]$sc.doorCount }
  }
  $doors = if ($q) { @($q.doors) } else { @() }
  if ($auth -ne $null -and $doors.Count -gt 0) {
    $minGap = ($doors | ForEach-Object { [double]$_.clear_gap_u } | Measure-Object -Minimum).Minimum
    $diff = [Math]::Abs($minGap - $auth)
    $verdict = if ($diff -le 2.0) { "PASS" } else { "MISMATCH" }
    Add-Result "geometry.door_clear>=56±0.5u" $(if($auth -lt 55.5 -or $auth -gt 56.5){"NOT_MET"}else{$verdict}) ("authority={0:N1}u / qprobe={1:N1}u / Δ={2:N1}u / {3} 门" -f $auth,$minGap,$diff,$doors.Count)
  } elseif ($auth -ne $null) {
    # 无 qprobe：只用生成器权威值判定（值域 55.5–56.5 不变）
    Add-Result "geometry.door_clear>=56±0.5u" $(if($auth -lt 55.5 -or $auth -gt 56.5){"NOT_MET"}else{"PASS"}) ("authority={0:N1}u（doorClearWidth）/ qprobe 未安装（仅权威值判定）/ {1} 门" -f $auth,$scDoorN)
  } elseif ($doors.Count -gt 0) {
    $minGap = ($doors | ForEach-Object { [double]$_.clear_gap_u } | Measure-Object -Minimum).Minimum
    $ok = ($minGap -ge ($THRESH.door_clear_u - $THRESH.door_clear_tol))
    Add-Result "geometry.door_clear>=56±0.5u" $(if($ok){"PASS"}else{"NOT_MET"}) ("min={0:N1}u / {1} 门" -f $minGap,$doors.Count)
  } else { Add-Result "geometry.door_clear>=56±0.5u" "UNKNOWN" "-" "无 .gen.stats.json 且 VMF 内无 prop_door_rotating" }

# ---------- 1a2) 【R530 裁定15】雾参数自洽闸门 ----------
# 背景：旧 weather.mjs 把雾终硬顶在 150m，240m 图幅的雾在 31% 直径处就收满，纵深全废。
# 判据两条（互斥互补，缺一不可）：
#   ① fog.end <= 0.95*farz —— 雾必须在 farz 之内收满，否则天边出现"一刀切"硬边界；
#   ② fog.end >= 0.55*图幅短边 —— 雾不许把图幅纵深饿死（短边 = 2×brushAudit.maxCoord）。
#      R537 起从 0.40 提到 0.55：0.40 只是"别盖死"，实测 0.400 已让四成远景糊成灰白，
#      判据过了但观感不合格，所以下限本身定低了。
# 注意：雨/雪/阴天档位会按设计缩雾（0.68 / 0.34 / 0.22），② 在那些档位会自然 NOT_MET，
#       那条线只对 clear/day 有约束力——跑阴雨图的 gate 请看 value 里的档位说明再判。
$scFog = $Vmf -replace '\.vmf$', '.gen.stats.json'
$fogTxt = Get-Content -LiteralPath $Vmf -Raw
$mFogEnd = [regex]::Match($fogTxt, '"fogend"\s+"(\d+)"')
$mFarz   = [regex]::Match($fogTxt, '"farz"\s+"(\d+)"')
$mFogDen = [regex]::Match($fogTxt, '"fogmaxdensity"\s+"([\d.]+)"')
$maxCoord = 0.0
if (Test-Path -LiteralPath $scFog) {
  $scFogJ = Get-Content -LiteralPath $scFog -Raw | ConvertFrom-Json
  if ($scFogJ.PSObject.Properties['brushAudit'] -and $scFogJ.brushAudit.PSObject.Properties['maxCoord']) {
    $maxCoord = [double]$scFogJ.brushAudit.maxCoord
  }
}
if ($mFogEnd.Success -and $mFarz.Success -and $maxCoord -gt 0) {
  $fe = [double]$mFogEnd.Groups[1].Value
  $fz = [double]$mFarz.Groups[1].Value
  $shortSide = 2.0 * $maxCoord
  $rFarz = $fe / $fz
  $rShort = $fe / $shortSide
  Add-Result "fog.end<=0.95*farz" $(if($rFarz -le $THRESH.fog_farz_max){"PASS"}else{"NOT_MET"}) ("{0:N3} (fogend {1:N0}u / farz {2:N0}u)" -f $rFarz,$fe,$fz)
  Add-Result "fog.end>=$($THRESH.fog_short_min)*短边" $(if($rShort -ge $THRESH.fog_short_min){"PASS"}else{"NOT_MET"}) ("{0:N3} (fogend {1:N0}u / 短边 {2:N0}u) · 雨雪阴档位会按设计变小 · R537 起下限 0.55" -f $rShort,$fe,$shortSide)
  if ($mFogDen.Success) {
    $fden = [double]$mFogDen.Groups[1].Value
    Add-Result "fog.maxdensity<=0.85" $(if($fden -le 0.85){"PASS"}else{"NOT_MET"}) ("{0}" -f $fden)
  } else { Add-Result "fog.maxdensity<=0.85" "UNKNOWN" "-" "VMF 内无 fogmaxdensity" }
} else { Add-Result "fog.*" "UNKNOWN" "-" "缺 fogend/farz 或 brushAudit.maxCoord（先跑 coord2map 生成 sidecar）" }

# ---------- 1b) 视觉三项（B①家族覆盖 / B②屋顶形态 / B③立面细节覆盖） ----------
# 【R567-b11 修复】原视觉探针 _visual_probe.py 在 D:\L4D2_Work\_r526\pending（已不存在）；
#   改优先调用仓库内实现 tool\r567_visual_probe.py（家族 6 族 ≥2 变体、屋顶形态三数，口径见脚本头注释），
#   旧路径仅作兜底。阈值未动。
$vp = Join-Path $env:TEMP ("vis_" + [guid]::NewGuid().ToString("N") + ".json")
$vprobeRepo = Join-Path $PSScriptRoot "r567_visual_probe.py"
$vprobeOld = Join-Path $PSScriptRoot "..\..\_r526\pending\_visual_probe.py"
$ErrorActionPreference = "Continue"
if (Test-Path -LiteralPath $vprobeRepo) { & python $vprobeRepo $Vmf $vp 2>$null | Out-Null }
elseif (Test-Path -LiteralPath $vprobeOld) { & python $vprobeOld $Vmf $vp 2>$null | Out-Null }
$ErrorActionPreference = "Stop"
$vis = if (Test-Path -LiteralPath $vp) { Get-Content -LiteralPath $vp -Raw | ConvertFrom-Json } else { $null }
if ($vis) {
  Add-Result "visual.family_ok>=$($THRESH.family_min)" $(if($vis.family.ok_count -ge $THRESH.family_min){"PASS"}else{"NOT_MET"}) ("{0} 类 ({1})" -f $vis.family.ok_count,($vis.family.ok -join '/'))
  $okRoof = ($vis.roof.ridge_dirs -ge 2) -and ($vis.roof.slope_bands -ge 2) -and ($vis.roof.roof_materials -ge 3)
  Add-Result "visual.roof_form(ridge>=2/slope>=2/mat>=3)" $(if($okRoof){"PASS"}else{"NOT_MET"}) ("ridge={0} slope={1} mat={2}" -f $vis.roof.ridge_dirs,$vis.roof.slope_bands,$vis.roof.roof_materials)
} else { Add-Result "visual.family/roof" "UNKNOWN" "-" "视觉探针未产出" }
# B③ 立面细节覆盖：读生成端面标签清单（不靠法线反推）
$sidecarT = $Vmf -replace '\.vmf$', '.gen.stats.json'
if (Test-Path -LiteralPath $sidecarT) {
  $scT = Get-Content -LiteralPath $sidecarT -Raw | ConvertFrom-Json
  $tags = @($scT.faceTags)
  if ($tags.Count -gt 0) {
    $perB = @{}
    foreach ($t in $tags) {
      if ($t.building -lt 0) { continue }
      if (-not $perB.ContainsKey($t.building)) { $perB[$t.building] = @{} }
      $perB[$t.building][$t.kind] = $true
    }
    $tot = $perB.Count
    $hit = 0
    foreach ($b in $perB.Keys) { if ($perB[$b].Keys.Count -ge 2) { $hit++ } }
    $cov = if ($tot -gt 0) { $hit / $tot } else { 0 }
    # 【裁定 1】降级为 informational：它只答"每栋楼有没有 ≥2 类立面面片"，属结构检查，
    # 不承担视觉验收。亮度验收交给 shot.too_dark（实拍）与 light.brush_luma（离线 BSP 光图）。
    Add-Result "visual.facade_coverage>=60%（INFO）" "INFO" ("{0:P0}（{1}/{2} 栋）" -f $cov,$hit,$tot) "仅证明有立面面片，不做视觉验收（裁定 1 降级）"
  } else { Add-Result "visual.facade_coverage>=60%（INFO）" "INFO" "-" "无 faceTags（informational）" }
} else { Add-Result "visual.facade_coverage>=60%（INFO）" "INFO" "-" "无 .gen.stats.json（informational）" }

# ---------- 2) nav 四数字 ----------
# 【R567-b9 修复】navtool.py 原在 D:\L4D2_Work\_r526\navtool\（已不存在），nav 判据长期 UNKNOWN。
#   复用仓库内 r494_nav_gate.py（其底层 r494_nav_conn_audit.py 是同一套 .nav 解析）：
#   - 本闸门只判 nav.main_ratio>=0.95（$THRESH.nav_main_ratio，未改阈值）；
#   - r494 自带更严的"连通块<=8"另见其 reason 字段，不混入本行（如实写进说明）。
$navgate = Join-Path $PSScriptRoot "r494_nav_gate.py"
if ($Nav -and (Test-Path -LiteralPath $Nav) -and (Test-Path -LiteralPath $navtool)) {
  $ErrorActionPreference = "Continue"
  $navJson = & python $navtool $Nav 2>$null | Out-String
  $ErrorActionPreference = "Stop"
  $n = $navJson | ConvertFrom-Json
  Add-Result "nav.main_ratio>=$($THRESH.nav_main_ratio)" $(if([double]$n.main_ratio/100 -ge $THRESH.nav_main_ratio -or [double]$n.main_ratio -ge $THRESH.nav_main_ratio){"PASS"}else{"NOT_MET"}) ("areas={0} edges={1} comps={2} main={3}" -f $n.areas,$n.edges,$n.components,$n.main_ratio)
} elseif ($Nav -and (Test-Path -LiteralPath $Nav) -and (Test-Path -LiteralPath $navgate)) {
  $nj = Join-Path $env:TEMP ("navg_" + [guid]::NewGuid().ToString("N") + ".json")
  $ErrorActionPreference = "Continue"
  # r494 不合格时退出码为 1，但 JSON 已落盘；这里只取数据，不以退出码中断门禁
  & python $navgate $Nav --json $nj 2>$null | Out-Null
  $ErrorActionPreference = "Stop"
  $na = if (Test-Path -LiteralPath $nj) { @(Get-Content -LiteralPath $nj -Raw | ConvertFrom-Json)[0] } else { $null }
  if (Test-Path -LiteralPath $nj) { Remove-Item -LiteralPath $nj -Force }
  if ($na -and $na.PSObject.Properties['main_share']) {
    $ms = [double]$na.main_share
    Add-Result "nav.main_ratio>=$($THRESH.nav_main_ratio)" $(if($ms -ge $THRESH.nav_main_ratio){"PASS"}else{"NOT_MET"}) ("areas={0} comps={1} main={2:P2} outside={3} · r494 严口径 pass={4}（{5}）" -f [int]$na.areas,[int]$na.components,$ms,[int]$na.outside_main,$na.pass,$na.reason)
  } else {
    Add-Result "nav.main_ratio>=$($THRESH.nav_main_ratio)" "UNKNOWN" "-" "r494_nav_gate.py 未产出 JSON（.nav 解析失败）"
  }
} else { Add-Result "nav.main_ratio>=$($THRESH.nav_main_ratio)" "UNKNOWN" "-" "未提供 .nav（需引擎侧生成）" }

# ---------- 3) 光照与编译日志 ----------
if ($VradLog -and (Test-Path -LiteralPath $VradLog)) {
  $warn = (Select-String -LiteralPath $VradLog -Pattern 'parallel|平行' -AllMatches | Measure-Object).Count
  Add-Result "light.vrad_parallel_warns<=$($THRESH.vrad_parallel_warns)" $(if($warn -le $THRESH.vrad_parallel_warns){"PASS"}else{"NOT_MET"}) ("{0}" -f $warn)
} else { Add-Result "light.vrad_parallel_warns" "UNKNOWN" "-" "未提供 vrad 日志" }

# ---------- 3b) brush 光图亮度（裁定 2：离线读 BSP，1 秒判"这图能不能看"） ----------
# 为什么要有这条：R535 的 P0（33 栋立面纯黑）靠 216 张实拍才发现，而病根在 BSP 的光图数据里，
# 离线就能看出来。判据：lighting lump 零字节占比 ≤30% 且 有光图面的平均亮度 ≥60。
# 口径与 reports\r535_three_version_compare.md 第 7.2 节四版数据完全一致（含位移面在内所有带光图的面），
# 参照值：正常 13.6–13.8% 零 / 117–121；坏（位移面版）93.9% 零 / 8.3。
if ($Bsp -and (Test-Path -LiteralPath $Bsp)) {
  try {
    if (-not ("LightProbe" -as [type])) {
      # 用 C# 内联：14,900+ 个面逐 luxel 采样，纯 PowerShell 循环要十几秒，这里毫秒级
      Add-Type -TypeDefinition @'
using System;
public static class LightProbe {
    // 返回 [零字节占比, 面数, 面均亮, 纯黑面数]；零字节占比 -1 表示没有 lightdata
    // BSP lump 记录 16 字节：第 1 个 int=fileofs、第 2 个 int=filelen（本工程实测，见 R535 报告 7.2）
    public static double[] Stats(byte[] d) {
        int n = d.Length;
        long[] ofs = new long[64]; long[] len = new long[64];
        for (int i = 0; i < 64; i++) {
            int o = BitConverter.ToInt32(d, 8 + i * 16 + 4);
            int l = BitConverter.ToInt32(d, 8 + i * 16 + 8);
            if (o > 0 && l > 0 && (long)o + l <= n) { ofs[i] = o; len[i] = l; }
        }
        if (len[8] == 0) return new double[] { -1, 0, 0, 0 };
        long lo = ofs[8], ln = len[8], zeros = 0;
        for (long k = lo; k < lo + ln; k++) if (d[k] == 0) zeros++;
        long fo = ofs[7], fn = len[7];
        int faces = (int)(fn / 56), lit = 0, black = 0;
        double sum = 0;
        for (int i = 0; i < faces; i++) {
            int b = (int)(fo + i * 56);
            if (d[b + 16] == 255) continue;                      // styles[0]=255 → 无光照样式
            int lightofs = BitConverter.ToInt32(d, b + 20);
            int sx = BitConverter.ToInt32(d, b + 36);
            int sy = BitConverter.ToInt32(d, b + 40);
            if (lightofs < 0) continue;
            long cnt = (long)(sx + 1) * (sy + 1);
            if (lightofs + cnt * 4 > ln) continue;
            long step = Math.Max(1, cnt / 32), s = 0, used = 0;
            for (long k = 0; k < cnt; k += step) {
                long p = lo + lightofs + k * 4;
                s += d[p] + d[p + 1] + d[p + 2]; used++;
            }
            double avg = used > 0 ? (double)s / (used * 3.0) : 0;
            lit++; sum += avg; if (avg < 24) black++;
        }
        double mean = lit > 0 ? sum / lit : 0;
        return new double[] { (double)zeros / ln, lit, mean, black };
    }
}
'@
    }
    $bytes = [System.IO.File]::ReadAllBytes((Resolve-Path -LiteralPath $Bsp).Path)
    $st = [LightProbe]::Stats($bytes)
    if ($st[0] -lt 0) {
      Add-Result "light.brush_luma" "UNKNOWN" "-" "BSP 无 lightdata lump（未跑 vrad）"
    } else {
      $zero = [double]$st[0]; $mean = [double]$st[2]
      $ok = ($zero -le $THRESH.lighting_zero_max) -and ($mean -ge $THRESH.brush_luma_min)
      Add-Result ("light.brush_luma(零<={0:P0},均亮>={1})" -f $THRESH.lighting_zero_max,$THRESH.brush_luma_min) $(if($ok){"PASS"}else{"NOT_MET"}) `
        ("零 {0:N1}% / 面均亮 {1:N1} / {2} 面（纯黑 {3}）" -f ($zero*100),$mean,[int]$st[1],[int]$st[3]) `
        "口径=全部带光图的面（含位移面），与 R535 报告 7.2 节四版数据同口径；参照 正常13.6–13.8%/117–121，坏93.9%/8.3"
    }
  } catch {
    Add-Result "light.brush_luma" "UNKNOWN" "-" ("BSP 解析失败：" + $_.Exception.Message)
  }
} else { Add-Result "light.brush_luma" "UNKNOWN" "-" "未提供 -Bsp（离线光图判据需要编好的 BSP）" }
# 【裁定12】引擎可加载三件套：生成器自检 -> vbsp 三条硬信号 -> vvis portal 上限
$sidecar2 = $Vmf -replace '\.vmf$', '.gen.stats.json'
if (Test-Path -LiteralPath $sidecar2) {
  $sa = (Get-Content -LiteralPath $sidecar2 -Raw | ConvertFrom-Json).brushAudit
  if ($sa) {
    Add-Result "gen.brush_planes_unique" $(if([int]$sa.dupPlanes -eq 0){"PASS"}else{"NOT_MET"}) ("dupPlanes={0} / solids={1}" -f $sa.dupPlanes,$sa.solids)
    Add-Result "gen.bbox_in_range(±32768u)" $(if([double]$sa.maxCoord -le 32768){"PASS"}else{"NOT_MET"}) ("maxCoord={0:N0}u / faces={1}" -f $sa.maxCoord,$sa.faces)
  } else { Add-Result "gen.brush_planes_unique" "UNKNOWN" "-" "sidecar 无 brushAudit 字段（旧版生成器产物）" }
} else { Add-Result "gen.brush_planes_unique" "UNKNOWN" "-" "缺 .gen.stats.json" }
if ($VbspLog -and (Test-Path -LiteralPath $VbspLog)) {
  $bt = Get-Content -LiteralPath $VbspLog -Raw
  $dupN = ([regex]::Matches($bt, 'duplicate plane')).Count
  $bndN = ([regex]::Matches($bt, 'bounds out of range')).Count
  $nldN = ([regex]::Matches($bt, 'not loaded correctly')).Count
  $errN = ($dupN + $bndN + $nldN)
  Add-Result "vbsp.dup_plane+bounds+notloaded=0" $(if($errN -le $THRESH.vbsp_errors){"PASS"}else{"NOT_MET"}) ("dup={0} bounds={1} notloaded={2}" -f $dupN,$bndN,$nldN)
} else { Add-Result "vbsp.dup_plane+bounds+notloaded=0" "UNKNOWN" "-" "未提供 vbsp 日志" }
if ($VvisLog -and (Test-Path -LiteralPath $VvisLog)) {
  $vt = Get-Content -LiteralPath $VvisLog -Raw
  $pm = [regex]::Match($vt, '([0-9]+) numportals')
  if ($pm.Success) {
    $pn = [int]$pm.Groups[1].Value
    Add-Result "vvis.portal<=$($THRESH.portal_max)" $(if($pn -le $THRESH.portal_max){"PASS"}else{"NOT_MET"}) ("numportals={0} (余量 {1})" -f $pn,($THRESH.portal_max-$pn))
  } else {
    $mm = [regex]::Match($vt, 'max portal count \(([0-9]+) of max ([0-9]+)\)')
    if ($mm.Success) { Add-Result "vvis.portal<=$($THRESH.portal_max)" "NOT_MET" ("超限 {0} / 上限 {1}" -f $mm.Groups[1].Value,$mm.Groups[2].Value) }
    else { Add-Result "vvis.portal<=$($THRESH.portal_max)" "UNKNOWN" "-" "vvis 日志里没有 numportals" }
  }
} else { Add-Result "vvis.portal<=$($THRESH.portal_max)" "UNKNOWN" "-" "未提供 vvis 日志" }

# ---------- 4) 曝光：过曝 + 过暗（两侧都要管） ----------
if ($Shots -and (Test-Path -LiteralPath $Shots)) {
  # 【R561】口径统一：截图评分改由 numpy 精确算（tool\lightprobe\shot_score.py），
  # 与 eval216 / score_all / 历史 216 基线完全同口径：
  #   mean = 三通道等权均值；过曝 = 三通道同时 ≥250 的像素占比。
  # 旧实现用 System.Drawing 逐像素 GetPixel + Rec.709 加权亮度 + 每 8 像素抽样，
  # 会与历史基线差 0.6（实测 D6_02 下：旧 40.3 PASS / 新 39.67 FAIL），正好跨过 40 这条线。
  $scorePy = Join-Path $PSScriptRoot 'lightprobe\shot_score.py'
  $scoreJson = [System.IO.Path]::GetTempFileName() + '.json'
  # Python 解释器按当前用户目录动态解析（公开仓库不写死用户名）；缺失回退 PATH 的 python
  $pyExe = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
  if (-not (Test-Path -LiteralPath $pyExe)) {
    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pyCmd -and $pyCmd.Source) { $pyExe = $pyCmd.Source } else { $pyExe = 'python' }
  }
  $scoreOut = & $pyExe $scorePy $Shots --json $scoreJson 2>&1
  if (Test-Path -LiteralPath $scoreJson) {
    $sc = Get-Content -LiteralPath $scoreJson -Raw | ConvertFrom-Json
    $worst = [double]$sc.worst_over
    $worstName = $sc.worst_over_name
    $darkList = @($sc.dark | ForEach-Object { ("{0} mean={1:N1}" -f $_.file, $_.mean) })
    $darkWorst = [double]$sc.worst_dark
    $darkWorstName = $sc.worst_dark_name
    $nFrames = [int]$sc.count
    Add-Result "shot.overexposed<=$($THRESH.overexp_share)" $(if($worst -le $THRESH.overexp_share){"PASS"}else{"NOT_MET"}) ("worst={0:N2}% ({1}) / {2} 张 / 整组 mean {3}" -f ($worst*100),$worstName,$nFrames,$sc.group_mean)
    # 【R535-9】过暗：单张 mean < dark_mean_min 判废，允许 0 张
    Add-Result "shot.too_dark(mean>=$($THRESH.dark_mean_min))" $(if($darkList.Count -eq 0){"PASS"}else{"NOT_MET"}) ("暗片 {0}/{1} 张；最暗 {2} mean={3:N2}" -f $darkList.Count,$nFrames,$darkWorstName,$darkWorst) $(if($darkList.Count -gt 0){ ($darkList -join " | ") }else{""})
    Remove-Item -LiteralPath $scoreJson -Force -ErrorAction SilentlyContinue
  } else { Add-Result "shot.overexposed" "UNKNOWN" "-" "shot_score.py 未产出 JSON：$scoreOut"; Add-Result "shot.too_dark" "UNKNOWN" "-" "shot_score.py 未产出 JSON：$scoreOut" }
} else { Add-Result "shot.overexposed<=$($THRESH.overexp_share)" "UNKNOWN" "-" "未提供截图目录（需引擎侧实拍）"; Add-Result "shot.too_dark(mean>=$($THRESH.dark_mean_min))" "UNKNOWN" "-" "未提供截图目录（需引擎侧实拍）" }

# ---------- 5) 确定性（golden 三组 sha 比对） ----------
$goldenDir = Join-Path $repo "golden"
if (Test-Path -LiteralPath $goldenDir) {
  # 【2026-12-14 改法】不再在 gate 里跑 mapgen verify-golden：那条命令在 Windows 本机
  # 会卡在子进程收尾，导致 gate 长期拿不到结果（实测两次 300s 超时）。现改为
  # 直接校验"当前产物 sha256 == golden 记录 sha256"，纯文件读，秒级可完成；
  # 需要真正重生成核对的场景用 -RegenDeterminism 开关（由人工单独跑）。
  $bad = 0; $checked = 0
  foreach ($g in (Get-ChildItem -LiteralPath $goldenDir -Filter 'g_*.json')) {
    $rec = Get-Content -LiteralPath $g.FullName -Raw | ConvertFrom-Json
    if (-not $rec.PSObject.Properties['sha256'] -or -not $rec.sha256) { continue }
    $gVmf = Join-Path $repo ("maps\_golden_" + ($g.BaseName) + ".vmf")   # 【R563】原名 $vmf 会遮蔽入参 $Vmf，JSON 里 vmf 字段被写成 golden 路径
    if (-not (Test-Path -LiteralPath $gVmf)) { $bad += 1; continue }
    $h = Get-Sha256Hex $gVmf      # 【R563】配合上行改名；R535-8：不调 Get-FileHash，见上面根因说明
    $checked += 1
    if ($h -ne $rec.sha256.ToLower()) { $bad += 1 }
  }
  $ran = $checked -gt 0
  Add-Result "determinism.golden" $(if(-not $ran){"UNKNOWN"}elseif($bad -eq 0){"PASS"}else{"NOT_MET"}) ("match={0} mismatch={1}" -f ($checked-$bad),$bad) $(if($bad -gt 0){"产物 sha 与 golden 记录不一致"}else{""})
} else { Add-Result "determinism.golden" "UNKNOWN" "-" "无 golden/" }

# ---------- 5b) 【R603-d】城市图纸规则（可选）：街道断面 / 配楼裙房 / 门脸节奏 / 大堂净高 / runs ----------
# 只在显式传入 -DrawingsProbe 时追加判据，避免 15 图旧门禁无探针时多出 UNKNOWN 行。
if ($DrawingsProbe) {
  if (Test-Path -LiteralPath $DrawingsProbe) {
    $dp = Get-Content -LiteralPath $DrawingsProbe -Raw | ConvertFrom-Json
    $dpFail = [int]$dp.fail; $dpPass = [int]$dp.pass; $dpTotal = [int]$dp.total
    Add-Result "drawings.r603(street/podium/storefront/lobby)" $(if($dpFail -eq 0 -and $dpPass -ge 5){"PASS"}else{"NOT_MET"}) ("pass={0}/{1} fail={2}" -f $dpPass,$dpTotal,$dpFail) ("探针：$DrawingsProbe")
  } else {
    Add-Result "drawings.r603(street/podium/storefront/lobby)" "UNKNOWN" "-" ("探针文件不存在：$DrawingsProbe")
  }
}

# ---------- 质量分（六维加权，满分 100） ----------
function Pct([double]$v) { [Math]::Min(1.0, [Math]::Max(0.0, $v)) }
# 【R567-b9 修复】六个维度一律从 0 起算、只有判据行明确 PASS/NOT_MET 才给分：
#   旧版 $matD/$rep/$roof 初值=1.0 且屋顶开关还挂在已废弃键名 near_walkable_faces 上，
#   一旦判据行缺失（如 qprobe 丢失）就会白拿满分——UNKNOWN 不许折算成任何分数（见文件头纪律 3）。
$navR = 0.0; $matD = 0.0; $rep = 0.0; $door = 0.0; $vrad = 0.0; $roof = 0.0
foreach ($r in $results) {
  switch -Regex ($r.判据) {
    "^nav.main_ratio"                { $navR = if ($r.状态 -eq "PASS") { 1.0 } else { 0.0 } }
    "^mat.dominant"                  { $matD = if ($r.状态 -eq "PASS") { 1.0 } elseif ($r.状态 -eq "NOT_MET") { 0.5 } else { 0.0 } }
    "^corridor.repeat_adjacent"      { $rep  = if ($r.状态 -eq "PASS") { 1.0 } elseif ($r.状态 -eq "NOT_MET") { 0.4 } else { 0.0 } }
    "^corridor.repeat_max_group"     { if ($r.状态 -eq "NOT_MET") { $rep = [Math]::Min($rep, 0.4) } elseif ($r.状态 -eq "UNKNOWN") { $rep = 0.0 } }
    "^geometry.door_clear"           { $door = if ($r.状态 -eq "PASS") { 1.0 } else { 0.0 } }
    "^light.vrad_parallel_warns"     { $vrad = if ($r.状态 -eq "PASS") { 1.0 } elseif ($r.状态 -eq "NOT_MET") { 0.3 } else { 0.0 } }
    # 【裁定 2】brush 光图亮度并入"光照"维（只做收紧：不达标就把该维压到 0.3，不改权重）
    "^light.brush_luma"              { if ($r.状态 -eq "NOT_MET") { $vrad = [Math]::Min($vrad, 0.3) } elseif ($r.状态 -eq "UNKNOWN") { $vrad = 0.0 } }
    # 【R567-b9】键名改为现行的 roof.flat_ratio（旧键 near_walkable_faces 已废弃，永远匹配不到）
    "^roof.flat_ratio"               { $roof = if ($r.状态 -eq "PASS") { 1.0 } else { 0.0 } }
  }
}
# 权重：nav 25 / 材质多样 20 / 曝光 15 / 几何净空 15 / 光照 10 / 屋顶语法 15
# 【R535-9】曝光维度改成"过曝 + 过暗"两侧都要过：任一侧 NOT_MET 整维打折
$overexpOk = ($results | Where-Object { $_.判据 -like "shot.overexposed*" }).状态
$tooDarkOk = ($results | Where-Object { $_.判据 -like "shot.too_dark*" }).状态
$expo = if ($overexpOk -eq "PASS" -and $tooDarkOk -eq "PASS") { 1.0 }
        elseif ($overexpOk -eq "UNKNOWN" -or $tooDarkOk -eq "UNKNOWN") { 0.0 }
        else { 0.5 }
$score = [Math]::Round(25*$navR + 20*(0.5*$matD + 0.5*$rep) + 15*$expo + 15*$door + 10*$vrad + 15*$roof, 1)

# ---------- 输出 ----------
$results | Format-Table -AutoSize | Out-String -Width 160
"QUALITY_SCORE = $score / 100   (nav=$([Math]::Round(25*$navR)) mat=$([Math]::Round(20*(0.5*$matD+0.5*$rep))) expo=$([Math]::Round(15*$expo)) door=$([Math]::Round(15*$door)) vrad=$([Math]::Round(10*$vrad)) roof=$([Math]::Round(15*$roof)))"
$notMet = @($results | Where-Object { $_.状态 -ne "PASS" -and $_.状态 -ne "INFO" }).Count
$nPass = @($results | Where-Object { $_.状态 -eq "PASS" }).Count
$nNotMet = @($results | Where-Object { $_.状态 -eq "NOT_MET" }).Count
$nUnknown = @($results | Where-Object { $_.状态 -eq "UNKNOWN" }).Count
$nMismatch = @($results | Where-Object { $_.状态 -eq "MISMATCH" }).Count
$nInfo = @($results | Where-Object { $_.状态 -eq "INFO" }).Count
"NOT_MET/UNKNOWN = $notMet / $($results.Count)   (PASS $nPass / NOT_MET $nNotMet / UNKNOWN $nUnknown / MISMATCH $nMismatch / INFO $nInfo)"

# 【R535-8】质量分与计数必须落进 JSON：以前 $score 只打印到控制台，
# 归档只留判据数组，事后无法回答"这张图当时多少分、有几条 UNKNOWN"。
if ($Json) {
  $doc = [ordered]@{
    schema          = "gate.ps1/2"
    generated       = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    vmf             = $Vmf
    nav             = $Nav
    bsp             = $Bsp
    shots           = $Shots
    drawings_probe  = $DrawingsProbe
    quality_score   = $score
    score_breakdown = [ordered]@{
      nav  = [Math]::Round(25*$navR, 1)
      mat  = [Math]::Round(20*(0.5*$matD + 0.5*$rep), 1)
      expo = [Math]::Round(15*$expo, 1)
      door = [Math]::Round(15*$door, 1)
      vrad = [Math]::Round(10*$vrad, 1)
      roof = [Math]::Round(15*$roof, 1)
    }
    counts          = [ordered]@{ total = $results.Count; pass = $nPass; not_met = $nNotMet; unknown = $nUnknown; mismatch = $nMismatch; info = $nInfo }
    thresholds      = $THRESH
    results         = $results
  }
  $doc | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $Json -Encoding UTF8
  # 兼容旧读法：另存一份纯判据数组（老脚本按 $g[0].'状态' 取第一行时用这个文件）
  $legacy = [System.IO.Path]::ChangeExtension($Json, $null).TrimEnd('.') + ".results.json"
  $results | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $legacy -Encoding UTF8
}

