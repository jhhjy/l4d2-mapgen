# 第 39 轮补拍：四个近景被柱体/喷泉/梯子挡住的点，从另一侧再拍一次。
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$log = Join-Path $ws 'reports\walk_run\shoot_round39_alt_20261125.log'
$shots = @(
    @('skyscraper_c3','1220 2440 430 -22 299'),
    @('metro_c1','-1530 -760 -630 -20 270'),
    @('metro_c2','-2200 360 -630 -20 180'),
    @('metro_c3','-2150 460 -630 -20 180')
)
"START $(Get-Date -Format o)" | Out-File $log -Encoding utf8
foreach ($s in $shots) {
    "RUN $($s[0]) cam=$($s[1])" | Out-File $log -Encoding utf8 -Append
    & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $ws 'tool\shot_details.ps1') `
        -Map $s[0] -Prefix "r39alt_$($s[0])" -Cam1 $s[1] 2>&1 | Out-File $log -Encoding utf8 -Append
    "DONE $($s[0]) $(Get-Date -Format o)" | Out-File $log -Encoding utf8 -Append
}
"ALL DONE $(Get-Date -Format o)" | Out-File $log -Encoding utf8 -Append
