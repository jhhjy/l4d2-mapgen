# 载入测试：把 bsp 拷进 maps，起游戏 60 秒，回读 console.log 判断是否被引擎拒载。
# 用法：loadtest.ps1 -Bsp <bsp> -MapName <name> [-Wait 60]
param(
  [Parameter(Mandatory=$true)][string]$Bsp,
  [Parameter(Mandatory=$true)][string]$MapName,
  [int]$Wait = 60
)
$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$exe = Join-Path $g 'left4dead2.exe'
$maps = Join-Path $g 'left4dead2\maps'
$log = Join-Path $g 'left4dead2\console.log'

Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { $_.Kill(); Start-Sleep -Milliseconds 400 }
Copy-Item -LiteralPath $Bsp -Destination (Join-Path $maps "$MapName.bsp") -Force
Remove-Item -LiteralPath $log -ErrorAction SilentlyContinue

Start-Process -FilePath $exe -ArgumentList @('-console','-condebug','-novid','+map',$MapName,'+sv_cheats','1') -WorkingDirectory $g
Start-Sleep -Seconds $Wait

$txt = ''
if (Test-Path $log) { $txt = Get-Content $log -Raw }
$bad = $txt -match 'extents are too large'
$host_new = $txt -match 'Host_NewGame'
$loaded = $txt -match 'Map: '+[regex]::Escape($MapName)
Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { $_.Kill() }
[pscustomobject]@{ map=$MapName; host_newgame=$host_new; extents_error=$bad; loaded=$loaded } | ConvertTo-Json -Compress