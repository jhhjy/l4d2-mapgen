# 第 39 轮近景复核：把相机放在两件新道具中心点外 300 单位，保证两件都进画面。
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$plan = Get-Content -Raw -LiteralPath (Join-Path $ws 'reports\all_maps_detail_round39_points_20261125.json') | ConvertFrom-Json
$maps = @('skyscraper_c1','skyscraper_c2','skyscraper_c3','metro_c1','metro_c2','metro_c3','maze_alone','island_c1','island_c2','island_c3','wheat_c1')
$log = Join-Path $ws 'reports\walk_run\shoot_round39_close_20261125.log'
"START $(Get-Date -Format o)" | Out-File $log -Encoding utf8
foreach ($m in $maps) {
    $add = @($plan.$m.add)
    $ax = ($add | Measure-Object -Property x -Average).Average
    $ay = ($add | Measure-Object -Property y -Average).Average
    $az = ($add | Measure-Object -Property z -Average).Average
    $orig = $plan.$m.camera
    $dx = $orig[0] - $ax; $dy = $orig[1] - $ay
    $dist = [Math]::Sqrt($dx * $dx + $dy * $dy)
    if ($dist -lt 1) { $dx = 0; $dy = 1; $dist = 1 }
    $ux = $dx / $dist; $uy = $dy / $dist
    $d = [Math]::Min(320, [Math]::Max(200, $dist - 120))
    $cx = [Math]::Round($ax + $ux * $d, 1)
    $cy = [Math]::Round($ay + $uy * $d, 1)
    $cz = [Math]::Round($az + 40, 1)
    $yaw = [Math]::Round(([Math]::Atan2($ay - $cy, $ax - $cx) * 180 / [Math]::PI + 360) % 360, 1)
    # setpos 的 z 是玩家原点，眼睛高度约 +62；目标按中心抬高 20。
    $pitch = [Math]::Round([Math]::Atan2(($az + 20) - ($cz + 62), $d) * 180 / [Math]::PI, 1)
    $cam1 = "$cx $cy $cz $pitch $yaw"
    "RUN $m cam=$cam1" | Out-File $log -Encoding utf8 -Append
    & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $ws 'tool\shot_details.ps1') `
        -Map $m -Prefix "r39close_$m" -Cam1 $cam1 2>&1 | Out-File $log -Encoding utf8 -Append
    "DONE $m $(Get-Date -Format o)" | Out-File $log -Encoding utf8 -Append
}
"ALL DONE $(Get-Date -Format o)" | Out-File $log -Encoding utf8 -Append
