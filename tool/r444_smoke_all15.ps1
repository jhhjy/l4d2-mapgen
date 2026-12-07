# -*- coding: utf-8 -*-
# r444_smoke_all15.ps1 —— 补跑 R442 遗留的 12 张现役 ALL15 smoke（四类串行，一次一实例）
$ErrorActionPreference = 'Continue'
$Py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$Smoke = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\r339_campaign_smoke.py'
$Out = 'D:\L4D2_Work\shots'

$jobs = @(
    @{ Tag = 'all15_island_r429i';   Maps = 'c1,c2,c3' },
    @{ Tag = 'all15_wheat_r425w';    Maps = 'c1,c2,c3' },
    @{ Tag = 'all15_metro_r426m';    Maps = 'c1,c2,c3' },
    @{ Tag = 'all15_highrise_r423h'; Maps = 'c1,c2,c3' }
)
foreach ($j in $jobs) {
    Write-Host ("##SMOKE|start {0} {1} {2}" -f $j.Tag, $j.Maps, (Get-Date -Format 'HH:mm:ss'))
    & $Py $Smoke --tag $j.Tag --maps $j.Maps --wait 18 --outdir $Out 2>&1 | Out-String | Write-Host
    Write-Host ("##SMOKE|end {0} exit={1} {2}" -f $j.Tag, $LASTEXITCODE, (Get-Date -Format 'HH:mm:ss'))
}
Write-Host '##SMOKE|ALLDONE'
