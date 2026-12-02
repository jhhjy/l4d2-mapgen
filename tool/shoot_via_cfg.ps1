# 第59轮：用 cfg + wait 自动截图，绕开 keybd_event 的 OOM/丢键
param([string]$Map='wheat_c1',[string]$Prefix='r59cfg')
$ErrorActionPreference='Continue'
$ws='C:\Users\<user>\Documents\agent-workspace\default-workspace'
$g='D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log="$g\left4dead2\console.log"
$shots="$ws\reports\walk_run"
$cfg="$g\left4dead2\cfg\shotseq_r59.cfg"
Copy-Item "$ws\tool\shotseq_r59.cfg" $cfg -Force
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep 2
if (Test-Path $log) { Remove-Item $log -Force }
Get-ChildItem "$g\left4dead2\screenshots" -Filter *.tga -ErrorAction SilentlyContinue | Remove-Item -Force
Start-Process 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
 '-applaunch','550','-game','left4dead2','-novid','+map',$Map,'+exec','shotseq_r59','coop') | Out-Null
$deadline=(Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 900
  if (Test-Path $log) {
    try { $t=[IO.File]::ReadAllText($log); if ($t -match ('Map: '+$Map)) { break } } catch {}
  }
}
Start-Sleep -Seconds 55
$files=Get-ChildItem "$g\left4dead2\screenshots" -Filter *.tga | Sort-Object LastWriteTime
"$Map tga=$($files.Count)" | Out-File "$shots\cfgshot_$Prefix.txt" -Encoding utf8
$i=0
$names=@('a_wedge','b_sedge','c_nedge','d_over')
foreach($f in $files){
  if($i -ge $names.Count){break}
  $out=Join-Path $shots ($Prefix+'_'+$names[$i]+'.png')
  & 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe' -c "from PIL import Image; im=Image.open(r'$($f.FullName)'); im.convert('RGB').resize((1280,720)).save(r'$out')" 2>&1 | Out-Null
  "shot $out <- $($f.Name)" | Out-File "$shots\cfgshot_$Prefix.txt" -Append -Encoding utf8
  $i++
}
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Get-Content "$shots\cfgshot_$Prefix.txt" -Encoding utf8 | Write-Output
