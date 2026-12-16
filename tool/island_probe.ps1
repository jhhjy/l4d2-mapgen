# 海岛越界探针：依次载入三个候选 bsp，判定 "Map coordinate extents are too large!!" 由谁引起。
#   A noSea   = 有地形、无海面
#   B pad0    = 有地形、海面只铺到地图边界
#   C noter   = 无地形、有海面
# 用法：island_probe.ps1 [-Wait 55]
param([int]$Wait = 55)
$ErrorActionPreference = 'Continue'
$here = 'D:\L4D2_Work\_r563_islefix'
$lt = 'D:\L4D2_Work\repo\tool\loadtest.ps1'
$cases = @(
  @{ bsp = Join-Path $here 'noSea3.bsp';  name = 'probe_nosea'  },
  @{ bsp = Join-Path $here 'islpad0.bsp'; name = 'probe_pad0'   },
  @{ bsp = Join-Path $here 'islnoter.bsp'; name = 'probe_noter' },
  @{ bsp = Join-Path $here 'isltile.bsp';  name = 'probe_tile'  }
)
$res = @()
foreach ($c in $cases) {
  if (-not (Test-Path $c.bsp)) { $res += [pscustomobject]@{ map=$c.name; skip='bsp missing' }; continue }
  $r = & powershell -NoProfile -ExecutionPolicy Bypass -File $lt -Bsp $c.bsp -MapName $c.name -Wait $Wait
  $res += ($r | ConvertFrom-Json)
  Start-Sleep -Seconds 3
}
$res | ConvertTo-Json -Depth 4
$out = Join-Path $here 'island_probe.json'
$res | ConvertTo-Json -Depth 4 | Set-Content -Path $out -Encoding utf8
"写到 $out"