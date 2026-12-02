# 第八批 c1 报刊架近景补拍：机位对准报刊架中心，正俯仰=朝下
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
& "$ws\tool\shot_details.ps1" -Map 'skyscraper_c1' -Prefix 'round8_c1f' -Cam1 '-2150 -2320 640 10 90'
Write-Output 'ALL DONE'
