# [DSH-AUDIT-20261118]
# 用途：改完 citytest.vmf 后重编译 -> 确认 bsp 里真的含 trigger_finale / FinaleEscapeFinished
#   -> 复制进 stage -> 重打包。
# ⚠️ 隐患：只打包到 stage，没有复制进 addons，所以跑完游戏里还是旧图，需要另一步安装。
# 小细节：L17 -game 传的是 left4dead2 子目录（含 gameinfo.txt），比传游戏根目录更精确。
$ErrorActionPreference = 'Stop'
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$maps = Join-Path $w 'maps'
$stage = Join-Path $w 'maps\_stage_citytest2'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }
function Sha([string]$p) { (Get-FileHash $p -Algorithm SHA256).Hash }

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Say 'compile citytest.vmf'
$ts = Get-Date -Format 'yyyyMMdd-HHmmss'
Copy-Item (Join-Path $maps 'citytest.bsp') (Join-Path $maps ('citytest.bsp.bak-' + $ts)) -Force -ErrorAction SilentlyContinue
Push-Location $maps
& (Join-Path $g 'bin\vbsp.exe') -game (Join-Path $g 'left4dead2') citytest.vmf 2>&1 |
  Where-Object { $_ -match 'hint|error|Entity|finale|missing|no model' } |
  ForEach-Object { Write-Output ('  vbsp: ' + $_) }
$rc = $LASTEXITCODE
Pop-Location
Say ('vbsp rc = ' + $rc)
if ($rc -ne 0) { exit 1 }
$bsp = Join-Path $maps 'citytest.bsp'
Say ('bsp size = ' + (Get-Item $bsp).Length)
$raw = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($bsp))
Say ('trigger_finale in bsp = ' + ([regex]::Matches($raw, 'trigger_finale')).Count)
Say ('FinaleEscapeFinished in bsp = ' + ([regex]::Matches($raw, 'FinaleEscapeFinished')).Count)

Say 'stage'
Copy-Item $bsp (Join-Path $stage 'maps\citytest.bsp') -Force
Say ('staged match = ' + ((Sha $bsp) -eq (Sha (Join-Path $stage 'maps\citytest.bsp'))))

Push-Location $stage
& (Join-Path $g 'bin\vpk.exe') . 2>&1 | Select-String -NotMatch 'CDynamicFunction' | Select-Object -First 2
Pop-Location
$x = & (Join-Path $g 'bin\vpk.exe') 'l' (Join-Path $g 'left4dead2\addons\citytest.vpk') 2>&1 | Select-String 'maps/'
$x | ForEach-Object { $_.ToString().Trim() }
Say 'CITY_REPACK_OK'
