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
$py     = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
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
    $gargs = @('tool/coord2map.mjs','--center',$center,'--radius',$radius,'--seed',"$($s.seed)",
               '--name',$name,'--no-osm','--terrain','proc','--out',$gen,'--no-compile')
    # 城市/地铁/迷宫用平地：地形格子会把街区切成一级级台地，nav 会碎成几百个分量（R563 实测）
    if ($s.theme -in @('city','metro','maze')) { $gargs += '--flat-ground' }
    if ($s.theme -eq 'metro')  { $gargs += '--metro' }
    if ($s.theme -eq 'island') { $gargs += '--island' }
    if ($s.theme -eq 'farm')   { $gargs += '--farm' }
    if ($s.theme -eq 'maze')   { $gargs += '--maze' }
    & node @gargs *>> $sevLog
    if (-not (Test-Path (Join-Path $gen ("{0}.vmf" -f $name)))) { throw '生成未产出 vmf' }
    Copy-Item (Join-Path $gen ("{0}.vmf" -f $name)) $vmf -Force
    Copy-Item (Join-Path $gen ("{0}.gen.stats.json" -f $name)) (Join-Path $work ("{0}.gen.stats.json" -f $name)) -Force
    $rec.stage = 'gen'; $rec.vmf = (Get-Item $vmf).Length

    # ---------- 2) 编译 ----------
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo 'tool\build.ps1') `
        -Vmf $vmf -OutDir $work -Name $name *>> $sevLog
    if (-not (Test-Path $bsp)) { throw '编译未产出 bsp' }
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
    & powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\L4D2_Work\_r526\verify\r526_navgen.ps1' `
        -NavgenBsp $nvb -MapName $name -OutNav $genNav -TimeoutSec 600 *>> $sevLog
    if (-not (Test-Path $genNav)) { throw 'nav 未生成' }
    $navJson = Join-Path $work 'nav_stats.json'
    & $py 'D:\L4D2_Work\_r526\navtool\navtool.py' $genNav --json $navJson *>> $sevLog
    $navObj = Get-Content $navJson -Raw | ConvertFrom-Json
    $rec.stage = 'nav'; $rec.nav_ratio = $navObj.main_ratio; $rec.nav_areas = $navObj.areas

    # ---------- 5) b1 实拍 ----------
    Wait-GameExit
    $inst = "sgmb_{0}_b1" -f $name     # 装进游戏的临时名，短且唯一
    $dst  = Join-Path $mapsIn ("{0}.bsp" -f $inst)
    & $py 'D:\L4D2_Work\_r526\verify\mk_chain36.py' --base $bsp --plan $plan --dst $dst `
        --no-disable --on 10 --step 14 --extra-gap-sec 0 --markers *>> $sevLog
    $shots = Join-Path $work 'shots\b1'
    & powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\L4D2_Work\_r526\verify\r526_shoot36.ps1' `
        -MapName $inst -PlanJson $plan -ShotsDir $shots -Stage ("{0}_b1" -f $name) `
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
