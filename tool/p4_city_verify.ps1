# [DSH-AUDIT-20261118]
# 用途：加载 citytest，统计四类证据：missing modelname 警告数、trigger_finale 出现次数、
#   脚本错误（AN ERROR HAS OCCURED）数、地图是否真加载。用来确认 finale 相关修复生效。
# 产出：reports\p4_city_final.log。
$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $g 'left4dead2\console.log'
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
if (Test-Path $log) { Remove-Item $log -Force }

Say 'launch citytest (verify finale warning gone)'
Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
  '-insecure','+sv_cheats','1','+exec','probe.cfg','+map','citytest','coop'
) | Out-Null

$loaded = $false
for ($i = 0; $i -lt 300; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 40 -EA SilentlyContinue | Out-String
    if ($t -match 'Map: citytest') { $loaded = $true; break }
  }
}
Say ('loaded = ' + $loaded)
Start-Sleep -Seconds 20

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$t = [IO.File]::ReadAllText($log)
Say ('modelname warnings = ' + ([regex]::Matches($t, 'missing modelname')).Count)
Say ('trigger_finale lines = ' + ([regex]::Matches($t, 'trigger_finale')).Count)
Say ('script errors (AN ERROR) = ' + ([regex]::Matches($t, 'AN ERROR HAS OCCURED')).Count)
Say ('map loaded = ' + ([regex]::IsMatch($t, 'Map: citytest')))
Say '--- 与 finale 有关的行 ---'
if ($t -match 'modelname') {
  ($t -split "`r?`n") | Where-Object { $_ -match 'modelname|trigger_finale' } | ForEach-Object { Say ('  ' + $_) }
} else {
  Say '  (none)'
}
Copy-Item $log (Join-Path $w 'reports\p4_city_final.log') -Force
Say 'DONE_CITY_VERIFY'
