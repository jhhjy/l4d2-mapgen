# -*- coding: utf-8 -*-
# run_216_pin43.ps1 —— pin43（pin41 灯光 + R562 玻璃/屋面）= 首个"灯光+观感"合体候选版 216 全量
# 组织：<输出根>\b1..b5\*.png，前缀 pin43
# 纪律：装图走 mk_chain36.py（注入相机链）；每批等 left4dead2 退出；单实例
param(
  [string]$Base    = "D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin43\golden_medium_wall_pin43.bsp",
  [string]$MapPre  = "sgm_pin43",
  [string]$OutRoot = "D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6\pin43_216",
  [string]$Prefix  = "pin43"
)

$ErrorActionPreference = 'Stop'
$PY    = "C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe"
$MK    = "D:\L4D2_Work\_r526\verify\mk_chain36.py"
$SHOOT = "D:\L4D2_Work\_r526\verify\r526_shoot36.ps1"
$SV    = "D:\L4D2_Work\_r526\pending\_r534_wedge_fix\shots_v6"
$MAPS  = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps"
$LOG   = Join-Path $OutRoot ("run_216_" + $Prefix + ".log")

New-Item -ItemType Directory -Force -Path $OutRoot | Out-Null

function W($s) { $s | Tee-Object -FilePath $LOG -Append }

W ("=== " + $Prefix + " 216 开跑 " + (Get-Date -Format 'HH:mm:ss'))

foreach ($i in 1..5) {
    $tag   = "b$i"
    $plan  = Join-Path $SV ("plan_v6_" + $tag + ".json")
    $map   = $MapPre + "_" + $tag
    $shots = Join-Path $OutRoot $tag
    if (-not (Test-Path $plan)) { W ("[跳过] 缺计划 " + $plan); continue }

    $n = (Get-Content $plan -Raw | ConvertFrom-Json).cameras.Count
    W ("--- " + $tag + " 站数 " + $n + "  开始 " + (Get-Date -Format 'HH:mm:ss'))

    while (@(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count -gt 0) { Start-Sleep -Seconds 5 }

    & $PY $MK --base $Base --plan $plan --dst (Join-Path $MAPS ($map + ".bsp")) `
        --no-disable --on 10 --step 14 --extra-gap-sec 0 --markers 2>&1 |
        ForEach-Object { W ("  mk: " + $_) }

    & powershell -NoProfile -ExecutionPolicy Bypass -File $SHOOT `
        -MapName $map -PlanJson $plan -ShotsDir $shots -Stage ($Prefix + "_" + $tag) -NamePrefix $Prefix `
        -UseMarker -ExpectShots $n 2>&1 | ForEach-Object { W ("  sh: " + $_) }

    $png = @(Get-ChildItem $shots -Filter *.png -ErrorAction SilentlyContinue).Count
    W ("--- " + $tag + " 完成 png=" + $png + "/" + $n + "  " + (Get-Date -Format 'HH:mm:ss'))
}
W ("=== " + $Prefix + " 216 全部结束 " + (Get-Date -Format 'HH:mm:ss'))