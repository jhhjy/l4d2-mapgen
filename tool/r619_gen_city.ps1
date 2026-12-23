# R619 城市三关形状化正式生成脚本
# 说明：沿用 R613 夜间城市正式参数（radius=120、正式种子、夜景/泛光/霓虹/曝光参数、c3 额外 wash-light 720），
#       仅在末尾追加 R619 的形状参数，不改变任何既有灯光/材质/城市中心设置：
#         city_c1 -> oval（椭圆，砍掉四角 20.7% 死区）
#         city_c2 -> h（哑铃，保留南北主街中轴，砍掉四处边角 24.3% 死区）
#         city_c3 -> wide（宽幅，短边压到 171m，砍掉上下 33.3% 死区）
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File tool\r619_gen_city.ps1 [-Level all|c1|c2|c3] [-OutRoot D:\L4D2_Work\_r619_build\city]
param(
  [ValidateSet('all', 'c1', 'c2', 'c3')][string]$Level = 'all',
  [string]$OutRoot = 'D:\L4D2_Work\_r619_build\city'
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$node = 'C:\Program Files\nodejs\node.exe'
# 每关的正式种子与形状；c3 用 3004 是因为它抽到最稳的塔群与宽街组合（R613 定版）
$cases = @(
  @{ Id = 'c1'; Map = 'city_c1'; Seed = 2001; Shape = 'oval'; Wash = $false },
  @{ Id = 'c2'; Map = 'city_c2'; Seed = 2002; Shape = 'h';    Wash = $false },
  @{ Id = 'c3'; Map = 'city_c3'; Seed = 3004; Shape = 'wide'; Wash = $true  }
)
foreach ($c in $cases) {
  if ($Level -ne 'all' -and $Level -ne $c.Id) { continue }
  $dir = Join-Path $OutRoot "$($c.Id)_probe"
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  $a = @(
    'tool\coord2map.mjs', '--center', '22.817,108.3665', '--radius', '120',
    '--seed', "$($c.Seed)", '--name', $c.Map, '--no-osm', '--out', $dir, '--no-compile',
    '--terrain', 'proc', '--flat-ground', '--curbs', '--crosswalks',
    '--time-of-day', 'night', '--weather', 'clear', '--light-boost', '0.22',
    '--ambient-boost', '0.90', '--night-light-scale', '0.20', '--night-neon-gain', '0.45',
    '--tone-max', '0.88', '--map-shape', $c.Shape
  )
  if ($c.Wash) { $a += @('--wash-light', '720') }
  Push-Location $repo
  try {
    & $node @a *> (Join-Path $OutRoot "$($c.Id)_probe.log")
    Write-Output ("{0} shape={1} seed={2} GEN_EXIT={3}" -f $c.Map, $c.Shape, $c.Seed, $LASTEXITCODE)
  } finally {
    Pop-Location
  }
}
Write-Output 'R619_CITY_SHAPE_GEN_DONE'