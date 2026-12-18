# =============================================================================
# batch15.ps1 —— R563 十五图放量流水线（严格执行：生成 → 编译 → 静态门禁 → nav → b1 实拍 → 全量门禁）
#
# 为什么这么写：
#   1) 十五张图必须走完全一样的步骤，否则"哪张过了、哪张没过"没法横向比较；
#   2) 每一步都落盘 JSON（build/gate/nav/shots），失败也要留证据，不许静默跳过；
#   3) 游戏单实例：navgen 与实拍都靠 left4dead2.exe，进入下一步前先等上一步的进程退干净；
#   4) 进度写 batch_status.jsonl，一行一张图，便于外部轮询而不用读整个日志。
#
# 用法：
#   powershell -File tool\batch15.ps1 [-Root D:\L4D2_Work\_r563_batch] [-Only 1,2,3]
# =============================================================================
param(
  [string]$Root = 'D:\L4D2_Work\_r563_batch',
  [int[]]$Only = @()
)

$ErrorActionPreference = 'Continue'
$repo   = Split-Path -Parent $PSScriptRoot
# Python 解释器：按当前用户目录动态拼出（不写死用户名，公开仓库不泄露本机信息）；缺失时回退到 PATH 里的 python
$py     = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
if (-not (Test-Path -LiteralPath $py)) {
  $pyCmd = Get-Command python -ErrorAction SilentlyContinue
  if ($pyCmd -and $pyCmd.Source) { $py = $pyCmd.Source }
}
$game   = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$mapsIn = Join-Path $game 'left4dead2\maps'
$plan   = 'D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\plan_v6_b1.json'
$center = '22.817,108.3665'
$radius = '120'

# 十五图 = 五主题 × 三关；种子各自不同，保证不是同一张图刷三次
$specs = @(
  @{ n='city_c1';   theme='city';   seed=2001 },
  @{ n='city_c2';   theme='city';   seed=2002 },
  @{ n='city_c3';   theme='city';   seed=2003 },
  @{ n='metro_c1';  theme='metro';  seed=2011 },
  @{ n='metro_c2';  theme='metro';  seed=2012 },
  @{ n='metro_c3';  theme='metro';  seed=2013 },
  @{ n='island_c1'; theme='island'; seed=2021 },
  @{ n='island_c2'; theme='island'; seed=2022 },
  @{ n='island_c3'; theme='island'; seed=2023 },
  @{ n='wheat_c1';  theme='farm';   seed=2031 },
  @{ n='wheat_c2';  theme='farm';   seed=2032 },
  @{ n='wheat_c3';  theme='farm';   seed=2033 },
  @{ n='maze_c1';   theme='maze';   seed=2041 },
  @{ n='maze_c2';   theme='maze';   seed=2042 },
  @{ n='maze_c3';   theme='maze';   seed=2043 }
)

function Wait-GameExit {
  # 单实例纪律：等 left4dead2 退干净再进下一步，最多等 10 分钟
  $deadline = (Get-Date).AddMinutes(10)
  while (@(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count -gt 0 -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
  }
}

function Add-Status($obj) {
  $line = ($obj | ConvertTo-Json -Compress -Depth 6)
  Add-Content -LiteralPath (Join-Path $Root 'batch_status.jsonl') -Value $line -Encoding UTF8
}

New-Item -ItemType Directory -Force -Path $Root | Out-Null
$sevLog = Join-Path $Root 'batch.log'
"=== batch start $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File -LiteralPath $sevLog -Encoding UTF8

$idx = 0
foreach ($s in $specs) {
  $idx++
  if ($Only.Count -gt 0 -and -not ($Only -contains $idx)) { continue }
  $name = $s.n
  $work = Join-Path $Root $name
  New-Item -ItemType Directory -Force -Path $work | Out-Null
  $gen  = Join-Path $work 'gen'
  New-Item -ItemType Directory -Force -Path $gen | Out-Null
  $vmf  = Join-Path $work ("{0}.vmf" -f $name)
  $bsp  = Join-Path $work ("{0}.bsp" -f $name)
  $t0 = Get-Date
  $rec = [ordered]@{ idx=$idx; name=$name; theme=$s.theme; seed=$s.seed; stage='start'; ok=$false }

  try {
    # ---------- 1) 生成 ----------
    $gargs = @((Join-Path $repo 'tool\coord2map.mjs'),'--center',$center,'--radius',$radius,'--seed',"$($s.seed)",
               '--name',$name,'--no-osm','--out',$gen,'--no-compile')
    # 【R563 十九次】地铁不能带 --terrain proc：3520 行 `if (heights) {…} else if (opt.metro)` 会让
    #   heights 非空时整段跳过地铁分支（批量里 metro_c1/c2/c3 的 metro_bench / window_glass_lit 计数全 0，
    #   family 只剩 4 类）。实测改 `--no-terrain --metro` 后：metro_bench 18、window_glass_lit 246、family_ok=5。
    #   地铁本身是地下站厅 + 隧道，本来就不需要地表地形。
    if ($s.theme -eq 'metro') { $gargs += '--no-terrain' } else { $gargs += @('--terrain','proc') }
    # 城市/地铁/迷宫用平地：地形格子会把街区切成一级级台地，nav 会碎成几百个分量（R563 实测）
    # （metro 走 --no-terrain，flat-ground 在 1242 行只对 heights 生效，传了也是空操作，这里直接不传）
    if ($s.theme -in @('city','maze','farm')) { $gargs += '--flat-ground' }
    # 【R566】city 主题开启路缘石 + 人行横道（质量优先）；vbsp 阶段先验证不崩、不爆 planes。
    if ($s.theme -eq 'city') { $gargs += '--curbs','--crosswalks' }
    # 【R563 十八次】农场也走平地：wheat_c1/c2 实测 nav 只有 0.738/0.744，
    #   最大孤立块在 z 351..1000 的台地上（地形格把农田切成一级级台地，18u step 跨不过去）。
    #   现实中农场本来就是平地，改平地既符合现实也直接修 nav。
    if ($s.theme -eq 'metro')  { $gargs += '--metro' }
    if ($s.theme -eq 'island') { $gargs += '--island' }
    if ($s.theme -eq 'farm')   { $gargs += '--farm' }
    if ($s.theme -eq 'maze')   { $gargs += '--maze' }
    # 【R563 八次裁定】非城市主题的街道不编 func_detail：island 的路肩楔形落在地形上会出现
    #   两个角只差 1u 的退化面，vbsp 的 FixTjuncs 从这张近退化平面求交出 65536 的顶点
    #   （"HashVec: Vector 65536.00 20340.95 766.00 outside valid range"，island_c1 编译失败）。
    #   街道走世界刷后同一张图 6 秒编完；三主题共用这条路径。
    if ($s.theme -in @('island','farm','maze')) { $gargs += '--street-world' }
    & node @gargs *>> $sevLog
    # 【R563 第七轮】gen 也必须验：node 找不到模块时退出码非 0，但旧 gen VMF 还在（14:16）
    #   → 旧版 "Test-Path vmf" 照样通过、build 又对着旧 VMF 编（本轮 14:33 那次 /Only 13 就踩到）。
    #   两道保险：① node 退出码非 0 直接抛错；② gen 产出的 vmf 修改时间必须晚于本次起点 $t0。
    if ($LASTEXITCODE -ne 0) { throw "coord2map 退出码 $LASTEXITCODE" }
    $genVmf = Join-Path $gen ("{0}.vmf" -f $name)
    if (-not (Test-Path -LiteralPath $genVmf)) { throw '生成未产出 vmf' }
    if ((Get-Item -LiteralPath $genVmf).LastWriteTime -lt $t0.AddSeconds(-1)) { throw 'gen 的 vmf 是旧文件（本次没重新生成）' }
    Copy-Item (Join-Path $gen ("{0}.vmf" -f $name)) $vmf -Force
    Copy-Item (Join-Path $gen ("{0}.gen.stats.json" -f $name)) (Join-Path $work ("{0}.gen.stats.json" -f $name)) -Force
    # 【R563 十七次】海岛地形会产出十几把"平面围不出有限体积"的刷子，vbsp 给它们补 ±99,999 封口面，
    #   world 包围盒越界、引擎拒载。清洗器用 vbsp+BSP 平面做判据，把这类刷子整块删掉（每轮重编，最多 4 轮）。
    if ($s.theme -eq 'island') {
      & $py (Join-Path $repo 'tool\sanitize_vmf.py') --vmf $vmf --vbsp 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe' --game 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2' *>> $sevLog
    }
    $rec.stage = 'gen'; $rec.vmf = (Get-Item $vmf).Length

    # ---------- 2) 编译 ----------
    # 【R563 第六轮 2026-12-17】编译必须比 VMF 新：build.ps1 遇到编译槽被占会 exit 9 直接返回，
    #   旧版只判"bsp 文件存在"就继续，结果 13:57 maze_c1 整链对着 0:10 的旧 BSP 跑完 navgen+实拍
    #   （数据与上一轮一字不差：nav 0.9813、D4_b mean 37.73 → 新几何根本没进引擎）。
    #   两道保险：① build.ps1 退出码非 0 直接判失败；② bsp 修改时间必须晚于本次 VMF。
    $vmfTime = (Get-Item -LiteralPath $vmf).LastWriteTime
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'tool\build.ps1') `
        -Vmf $vmf -OutDir $work -Name $name *>> $sevLog
    if ($LASTEXITCODE -ne 0) { throw "build.ps1 退出码 $LASTEXITCODE（编译槽被占或编译失败）" }
    if (-not (Test-Path $bsp)) { throw '编译未产出 bsp' }
    if ((Get-Item -LiteralPath $bsp).LastWriteTime -lt $vmfTime) { throw 'bsp 不是本次编译产物（旧 BSP 残留）' }
    $rec.stage = 'build'; $rec.bsp = (Get-Item $bsp).Length

    # ---------- 3) 静态门禁 ----------
    $gj = Join-Path $work 'gate_static.json'
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'tool\gate.ps1') `
        -Vmf $vmf -Bsp $bsp -VbspLog (Join-Path $work ("{0}.vbsp.log" -f $name)) `
        -VvisLog (Join-Path $work ("{0}.vvis.log" -f $name)) -VradLog (Join-Path $work ("{0}.vrad.log" -f $name)) `
        -Json $gj *>> $sevLog
    $gjObj = Get-Content $gj -Raw | ConvertFrom-Json
    $rec.stage = 'gate_static'; $rec.score_static = $gjObj.quality_score; $rec.notmet_static = $gjObj.counts.not_met

    # ---------- 4) nav ----------
    Wait-GameExit
    $nvb = Join-Path $work ("{0}.navgen.bsp" -f $name)
    & $py 'D:\L4D2_Work\_r526\verify\mk_navgen.py' --base $bsp --dst $nvb *>> $sevLog
    $navDir = Join-Path $work 'navgen'
    New-Item -ItemType Directory -Force -Path $navDir | Out-Null
    $genNav = Join-Path $navDir ("{0}.gen.nav" -f $name)
    # 【R563 十九次】nav 超时按主题给：迷宫/海岛几何量是城市的 1.4 倍，600 s 跑不完
    #   （maze_c1/c2 实测 734 s 停在"nav 未生成"，而控制台里地图本身已正常加载）。
    $navTimeout = if ($s.theme -in @('maze','island')) { 1500 } else { 700 }
    & powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\L4D2_Work\_r526\verify\r526_navgen.ps1' `
        -NavgenBsp $nvb -MapName $name -OutNav $genNav -TimeoutSec $navTimeout *>> $sevLog
    if (-not (Test-Path $genNav)) { throw 'nav 未生成' }
    $navJson = Join-Path $work 'nav_stats.json'
    & $py 'D:\L4D2_Work\_r526\navtool\navtool.py' $genNav --json $navJson *>> $sevLog
    $navObj = Get-Content $navJson -Raw | ConvertFrom-Json
    $rec.stage = 'nav'; $rec.nav_ratio = $navObj.main_ratio; $rec.nav_areas = $navObj.areas

    # ---------- 4b) 按本图 nav 生成 36 机位计划（城市沿用固定计划） ----------
    # 【R563 九次裁定】固定计划 plan_v6_b1.json 是照城市坐标手写的，换主题后机位会落进墙里：
    #   metro_c3 的 D4_r 整屏全黑（mean 22.93）就是机位在实体内部。这里非城市主题改成
    #   从本图 nav 的主地面挑 6 个可走区（最远点采样），机位一定在几何内。
    $planUse = $plan
    if ($s.theme -ne 'city') {
      $planUse = Join-Path $work 'plan_b1_nav.json'
      & $py (Join-Path $repo 'tool\mk_plan_nav.py') --nav $genNav --vmf $vmf --out $planUse *>> $sevLog
      if (-not (Test-Path $planUse)) { throw 'nav 计划未生成' }
    }

    # ---------- 5) b1 实拍 ----------
    Wait-GameExit
    $inst = "sgmb_{0}_b1" -f $name     # 装进游戏的临时名，短且唯一
    $dst  = Join-Path $mapsIn ("{0}.bsp" -f $inst)
    & $py 'D:\L4D2_Work\_r526\verify\mk_chain36.py' --base $bsp --plan $planUse --dst $dst `
        --no-disable --on 10 --step 14 --extra-gap-sec 0 --markers *>> $sevLog
    $shots = Join-Path $work 'shots\b1'
    # 【R563 第七轮】实拍前先把旧帧归档：nav 变了机位坐标会漂，旧文件名不同 → 新旧帧混算
    # （上一轮 maze_c1 混出 48 帧）。用 Move-Item 挪到 D 盘归档目录，不用 Remove-Item。
    if (Test-Path -LiteralPath $shots) {
      $oldPng = @(Get-ChildItem -LiteralPath $shots -Filter '*.png' -File -ErrorAction SilentlyContinue)
      if ($oldPng.Count -gt 0) {
        $arch = Join-Path 'D:\L4D2_Work\_r563_archive' ("shots_old_{0}_{1}" -f $name, (Get-Date -Format 'MMdd_HHmmss'))
        New-Item -ItemType Directory -Path $arch -Force | Out-Null
        foreach ($f in $oldPng) { Move-Item -LiteralPath $f.FullName -Destination $arch }
        "  旧帧 $($oldPng.Count) 张已归档 → $arch" | Out-File -LiteralPath $sevLog -Append -Encoding UTF8
      }
    }
    & powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\L4D2_Work\_r526\verify\r526_shoot36.ps1' `
        -MapName $inst -PlanJson $planUse -ShotsDir $shots -Stage ("{0}_b1" -f $name) `
        -NamePrefix $name -UseMarker -ExpectShots 36 *>> $sevLog
    $shotJson = Join-Path $work 'shots_b1_score.json'
    & $py (Join-Path $repo 'tool\lightprobe\shot_score.py') $shots --json $shotJson *>> $sevLog
    if (Test-Path $shotJson) {
      $so = Get-Content $shotJson -Raw | ConvertFrom-Json
      $rec.stage = 'shots'; $rec.shot_frames = $so.count; $rec.shot_mean = $so.group_mean
      $rec.overexp = $so.worst_over; $rec.darkest = $so.worst_dark; $rec.dark_frames = $so.dark_count
    }

    # ---------- 6) 全量门禁 ----------
    $gfull = Join-Path $work 'gate_full.json'
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'tool\gate.ps1') `
        -Vmf $vmf -Nav $genNav -Bsp $bsp -VbspLog (Join-Path $work ("{0}.vbsp.log" -f $name)) `
        -VvisLog (Join-Path $work ("{0}.vvis.log" -f $name)) -VradLog (Join-Path $work ("{0}.vrad.log" -f $name)) `
        -Shots $shots -Json $gfull *>> $sevLog
    $gf = Get-Content $gfull -Raw | ConvertFrom-Json
    $rec.score_full = $gf.quality_score
    $rec.notmet_full = $gf.counts.not_met
    $rec.unknown_full = $gf.counts.unknown
    $rec.stage = 'done'
    $rec.ok = ($gf.counts.not_met -eq 0)
  }
  catch {
    $rec.stage = 'error'
    $rec.error = "$($_.Exception.Message)"
    "!! $name 失败：$($rec.error)" | Out-File -LiteralPath $sevLog -Append -Encoding UTF8
  }
  $rec.sec = [int]((Get-Date) - $t0).TotalSeconds
  Add-Status $rec
  "$name -> $($rec.stage) ok=$($rec.ok) score=$($rec.score_full) 用时 $($rec.sec)s" | Out-File -LiteralPath $sevLog -Append -Encoding UTF8
}
"=== batch end $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File -LiteralPath $sevLog -Append -Encoding UTF8
