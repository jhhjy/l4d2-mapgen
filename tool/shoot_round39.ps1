# 第 39 轮 11 图逐个实拍：每图用规划机位拍一张，输出到 reports\walk_run\r39_<map>_a.png
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$planPath = Join-Path $ws 'reports\all_maps_detail_round39_points_20261125.json'
$plan = Get-Content -Raw -LiteralPath $planPath | ConvertFrom-Json
$maps = @('skyscraper_c1','skyscraper_c2','skyscraper_c3','metro_c1','metro_c2','metro_c3','maze_alone','island_c1','island_c2','island_c3','wheat_c1')
$log = Join-Path $ws 'reports\walk_run\shoot_round39_20261125.log'
"START $(Get-Date -Format o)" | Out-File $log -Encoding utf8
foreach ($m in $maps) {
    $c = $plan.$m.camera
    $yaw = $plan.$m.yaw
    if (-not $c) { "MISSING camera $m" | Out-File $log -Encoding utf8 -Append; continue }
    $cam1 = "$($c[0]) $($c[1]) $($c[2]) -8 $yaw"
    $prefix = "r39_$m"
    "RUN $m cam=$cam1" | Out-File $log -Encoding utf8 -Append
    & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $ws 'tool\shot_details.ps1') `
        -Map $m -Prefix $prefix -Cam1 $cam1 2>&1 | Out-File $log -Encoding utf8 -Append
    "DONE $m $(Get-Date -Format o)" | Out-File $log -Encoding utf8 -Append
}
"ALL DONE $(Get-Date -Format o)" | Out-File $log -Encoding utf8 -Append
