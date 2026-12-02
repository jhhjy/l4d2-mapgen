# 第59轮：前台启动游戏，写好 bind 后立即返回，交给 CU 发键
param([string]$Map='wheat_c1')
$ErrorActionPreference='Continue'
$g='D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log="$g\left4dead2\console.log"
$cfg="$g\left4dead2\cfg\chain.cfg"
Copy-Item $cfg "$cfg.bak-r59cu" -Force
$binds=@(
 'bind 1 "sv_cheats 1;god;noclip;director_stop;setpos -6500 -2931 620;setang 10 90 0;getpos"',
 'bind 2 "god;setpos -5575 -4300 620;setang 12 90 0;getpos"',
 'bind 3 "god;setpos 2872 4100 620;setang 12 90 0;getpos"',
 'bind 4 "god;setpos 2872 4400 1000;setang 45 90 0;getpos"',
 'bind 9 "screenshot"'
)
$txt=Get-Content $cfg -Encoding UTF8
$txt=$txt | Where-Object { $_ -notmatch 'TEMP-VIEW' -and $_ -notmatch '^\s*bind\s+"?[0-9]+"?\s' }
$txt += '// TEMP-VIEW R59 CU'
$txt += $binds
$txt -join "`r`n" | Set-Content $cfg -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep 2
if (Test-Path $log) { Remove-Item $log -Force }
Get-ChildItem "$g\left4dead2\screenshots" -Filter *.tga -ErrorAction SilentlyContinue | Remove-Item -Force
Start-Process 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
 '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'coop') | Out-Null
$deadline=(Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
 Start-Sleep -Milliseconds 900
 if (Test-Path $log) { try { $t=[IO.File]::ReadAllText($log); if ($t -match ('Map: '+$Map)) { break } } catch {} }
}
Start-Sleep -Seconds 12
"launched $Map $(Get-Date -Format o)"
