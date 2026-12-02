# 第59轮：后台启动游戏并写入机位 bind，等外部按键完成后再收集截图
param([string]$Map='wheat_c1',[string]$Prefix='r59cu')
$ErrorActionPreference='Continue'
$ws='C:\Users\<user>\Documents\agent-workspace\default-workspace'
$g='D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log="$g\left4dead2\console.log"
$shots="$ws\reports\walk_run"
$cfg="$g\left4dead2\cfg\chain.cfg"
$readySig="$shots\ready_$Prefix.signal"
$doneSig="$shots\done_$Prefix.signal"
Remove-Item $readySig,$doneSig -Force -ErrorAction SilentlyContinue

$ourBinds=@(
 'bind 1 "sv_cheats 1;god;noclip;director_stop;setpos -6500 -2931 620;setang 10 90 0;getpos"',
 'bind 2 "god;setpos -5575 -4300 620;setang 12 90 0;getpos"',
 'bind 3 "god;setpos 2872 4100 620;setang 12 90 0;getpos"',
 'bind 4 "god;setpos 2872 4400 1000;setang 45 90 0;getpos"',
 'bind 9 "screenshot"'
)
Copy-Item $cfg "$cfg.bak-cu" -Force
$txt=Get-Content $cfg -Encoding UTF8
$txt=$txt | Where-Object { $_ -notmatch 'TEMP-VIEW' -and $_ -notmatch '^\s*bind\s+"?[0-9]+"?\s' }
$txt += '// TEMP-VIEW CU SHOT'
$txt += $ourBinds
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
Start-Sleep -Seconds 15
"ready $Map" | Set-Content $readySig -Encoding utf8
$deadline=(Get-Date).AddSeconds(120)
while ((Get-Date) -lt $deadline -and -not (Test-Path $doneSig)) { Start-Sleep -Milliseconds 500 }
Start-Sleep -Seconds 3
$files=Get-ChildItem "$g\left4dead2\screenshots" -Filter *.tga | Sort-Object LastWriteTime
"tga=$($files.Count)" | Out-File "$shots\cu_$Prefix.txt" -Encoding utf8
$names=@('a_wedge','b_sedge','c_nedge','d_over')
$i=0
foreach($f in $files){
 if($i -ge $names.Count){break}
 $out=Join-Path $shots ($Prefix+'_'+$names[$i]+'.png')
 & 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe' -c "from PIL import Image; im=Image.open(r'$($f.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$out')" 2>&1 | Out-Null
 "shot $out <- $($f.Name)" | Out-File "$shots\cu_$Prefix.txt" -Append -Encoding utf8
 $i++
}
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Copy-Item "$cfg.bak-cu" $cfg -Force
Get-Content "$shots\cu_$Prefix.txt" -Encoding utf8 | Write-Output
