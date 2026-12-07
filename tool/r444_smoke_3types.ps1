# -*- coding: utf-8 -*-
# r444_smoke_3types.ps1 —— 串行跑 maze(其余两关) / cruise / skyisle 的 smoke
# 说明：一次只开一个游戏实例；每类内部由 r339_campaign_smoke.py 顺序逐关启动。
$ErrorActionPreference = 'Continue'
$Py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$Smoke = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\r339_campaign_smoke.py'
$Out = 'D:\L4D2_Work\shots'

$jobs = @(
    @{ Tag = 'all15_maze_r392full';    Maps = 'c2,c3' },
    @{ Tag = 'all15_cruise_r354full';  Maps = 'c1,c2,c3' },
    @{ Tag = 'all15_skyisle_r354full'; Maps = 'c1,c2,c3' }
)
foreach ($j in $jobs) {
    Write-Host ("##SMOKE|start {0} {1} {2}" -f $j.Tag, $j.Maps, (Get-Date -Format 'HH:mm:ss'))
    & $Py $Smoke --tag $j.Tag --maps $j.Maps --wait 18 --outdir $Out 2>&1 | Out-String | Write-Host
    Write-Host ("##SMOKE|end {0} exit={1} {2}" -f $j.Tag, $LASTEXITCODE, (Get-Date -Format 'HH:mm:ss'))
}
Write-Host '##SMOKE|ALLDONE'
