# 第八批实拍：9 图各 1 张，c1 已单独拍过。
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$shots = @(
  @{ Map='skyscraper_c2'; Prefix='round8_c2'; Cam='1950 2000 420 -6 120' },
  @{ Map='skyscraper_c3'; Prefix='round8_c3'; Cam='2000 1250 540 -13 123' },
  @{ Map='metro_c1'; Prefix='round8_m1'; Cam='-1050 -1250 -660 -15 205' },
  @{ Map='metro_c2'; Prefix='round8_m2'; Cam='-2950 450 -610 -4 345' },
  @{ Map='metro_c3'; Prefix='round8_m3'; Cam='-3100 330 -610 -3 10' },
  @{ Map='island_c1'; Prefix='round8_i1'; Cam='1500 50 800 -15 65' },
  @{ Map='island_c2'; Prefix='round8_i2'; Cam='-1600 -1700 1360 -26 260' },
  @{ Map='island_c3'; Prefix='round8_i3'; Cam='2050 1500 1000 -25 108' },
  @{ Map='wheat_c1'; Prefix='round8_wheat'; Cam='2740 1045 540 3 110' }
)
foreach ($s in $shots) {
  Write-Output ("=== " + $s.Map + " " + $s.Prefix)
  try {
    & "$ws\tool\shot_details.ps1" -Map $s.Map -Prefix $s.Prefix -Cam1 $s.Cam
  } catch {
    Write-Output ("FAIL " + $s.Map + ": " + $_.Exception.Message)
  }
}
Write-Output 'ALL DONE'
