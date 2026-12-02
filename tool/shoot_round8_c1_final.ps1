# 第八批 c1 报刊架最终落点（花坛东侧空地）实拍：正俯仰=朝下
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$shots = @(
  @{ Map='skyscraper_c1'; Prefix='round8_c1d'; Cam='-2250 -2400 700 12 90' },
  @{ Map='skyscraper_c1'; Prefix='round8_c1e'; Cam='-2250 -2150 640 3 90' }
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
