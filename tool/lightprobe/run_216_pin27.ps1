# -*- coding: utf-8 -*-
# run_216_pin27.ps1 —— pin27 底图 + plan_v6_b1..b5 逐批装图拍摄（216 全量）
# 与 run_216_pin25.ps1 同一套流程，只换底图 / 图名 / 成片目录
# 单实例纪律：每批之间等 left4dead2 退出；装图一律走 mk_chain36.py（注入相机链，禁止手工拷 bsp）

param(
  [string]$Base   = "D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin27\golden_medium_wall_pin27.bsp",
  [string]$MapPre = "sgm_pin27",
  [string]$ShotPre= "pin27_216"
)

$ErrorActionPreference = 'Stop'
$PY    = "C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe"
$MK    = "D:\L4D2_Work\_r526\verify\mk_chain36.py"
$SHOOT = "D:\L4D2_Work\_r526\verify\r526_shoot36.ps1"
$SV    = "D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
$MAPS  = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps"
$LOG   = Join-Path $SV ("run_216_" + $ShotPre + ".log")

function W($s) { $s | Tee-Object -FilePath $LOG -Append }

W ("=== 216 " + $ShotPre + " 开跑 " + (Get-Date -Format 'HH:mm:ss'))

foreach ($i in 1..5) {
    $tag   = "b$i"
    $plan  = Join-Path $SV ("plan_v6_" + $tag + ".json")
    $map   = $MapPre + "_" + $tag
    $shots = Join-Path $SV ($ShotPre + "_" + $tag)
    if (-not (Test-Path $plan)) { W ("[跳过] 缺计划 " + $plan); continue }

    $n = (Get-Content $plan -Raw | ConvertFrom-Json).cameras.Count
    W ("--- " + $tag + " 站数 " + $n + "  开始 " + (Get-Date -Format 'HH:mm:ss'))

    while (@(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count -gt 0) { Start-Sleep -Seconds 5 }

    & $PY $MK --base $Base --plan $plan --dst (Join-Path $MAPS ($map + ".bsp")) `
        --no-disable --on 10 --step 14 --extra-gap-sec 0 --markers 2>&1 |
        ForEach-Object { W ("  mk: " + $_) }

    & powershell -NoProfile -ExecutionPolicy Bypass -File $SHOOT `
        -MapName $map -PlanJson $plan -ShotsDir $shots -Stage ($ShotPre + $tag) -NamePrefix $tag `
        -UseMarker -ExpectShots $n 2>&1 | ForEach-Object { W ("  sh: " + $_) }

    $png = @(Get-ChildItem $shots -Filter *.png -ErrorAction SilentlyContinue).Count
    W ("--- " + $tag + " 完成 png=" + $png + "/" + $n + "  " + (Get-Date -Format 'HH:mm:ss'))
}
W ("=== 216 " + $ShotPre + " 全部结束 " + (Get-Date -Format 'HH:mm:ss'))