# 第八批 c1 报刊架反向近景：从北侧看南，避开广场中央的感染者
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
& "$ws\tool\shot_details.ps1" -Map 'skyscraper_c1' -Prefix 'round8_c1g' -Cam1 '-2150 -1850 640 6 270'
Write-Output 'ALL DONE'
