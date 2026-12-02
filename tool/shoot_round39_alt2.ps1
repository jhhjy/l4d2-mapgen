# 第 39 轮第三角度补拍：地铁三图从目标另一侧看，避开站台柱和梯子。
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$log = Join-Path $ws 'reports\walk_run\shoot_round39_alt2_20261125.log'
$shots = @(
    @('metro_c1','-1530 -850 -630 -25 270'),
    @('metro_c2','-2700 360 -630 -25 0'),
    @('metro_c3','-2700 450 -630 -25 0')
)
"START $(Get-Date -Format o)" | Out-File $log -Encoding utf8
foreach ($s in $shots) {
    "RUN $($s[0]) cam=$($s[1])" | Out-File $log -Encoding utf8 -Append
    & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $ws 'tool\shot_details.ps1') `
        -Map $s[0] -Prefix "r39alt2_$($s[0])" -Cam1 $s[1] 2>&1 | Out-File $log -Encoding utf8 -Append
    "DONE $($s[0]) $(Get-Date -Format o)" | Out-File $log -Encoding utf8 -Append
}
"ALL DONE $(Get-Date -Format o)" | Out-File $log -Encoding utf8 -Append
