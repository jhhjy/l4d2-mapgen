# L4D2 本地守护进程：只盯队列文件，自己起停游戏并抓图，不经过桌面接管
$ErrorActionPreference='Continue'
$Q='D:\L4D2_Work\_r517\jobqueue'
$Done=Join-Path $Q 'done'
$Res=Join-Path $Q 'result'
$log=Join-Path $Q 'daemon.log'
function W([string]$m){ Add-Content -LiteralPath $log -Value ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'),$m) -Encoding UTF8 }
W 'daemon start'
while($true){
  $jobs=@(Get-ChildItem -LiteralPath $Q -Filter *.json -File -ErrorAction SilentlyContinue)
  foreach($j in $jobs){
    $id=[IO.Path]::GetFileNameWithoutExtension($j.Name)
    try{
      $o=Get-Content -LiteralPath $j.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
      W ("job {0} action={1} map={2}" -f $id,$o.action,$o.map)
      if($o.action -eq 'play_capture'){
        Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
        Start-Sleep -Seconds 3
        $exe='D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe'
        $launch=@('-console','-condebug','-novid','-windowed','-noborder','-w','1920','-h','1080','+sv_lan','1','+sv_cheats','1','+map',$o.map)
        Start-Process -FilePath $exe -ArgumentList $launch
        Start-Sleep -Seconds ([int]$o.waitSec)
        $p=Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File','C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\r522_window_grab.ps1','-OutDir',$o.outDir,'-Count',[string][int]$o.grabCount,'-IntervalSec',[string][int]$o.grabGapSec,'-Prefix',$o.prefix) -PassThru -Wait
        $got=0
        if(Test-Path $o.outDir){ $got=@(Get-ChildItem -LiteralPath $o.outDir -Filter *.png -File).Count }
        Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
        $r=[ordered]@{ id=$id; map=$o.map; exit=$p.ExitCode; png=$got; outDir=$o.outDir; finished=(Get-Date -Format 's') }
        ($r | ConvertTo-Json -Compress) | Set-Content -LiteralPath (Join-Path $Res ($id+'.json')) -Encoding UTF8
        W ("job {0} done png={1}" -f $id,$got)
      }
      Move-Item -LiteralPath $j.FullName -Destination (Join-Path $Done $j.Name) -Force
    } catch {
      W ("job {0} error: {1}" -f $id,$_.Exception.Message)
      Move-Item -LiteralPath $j.FullName -Destination (Join-Path $Done ($id+'.err.json')) -Force -ErrorAction SilentlyContinue
    }
  }
  Start-Sleep -Seconds 2
}
