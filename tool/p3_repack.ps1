# [DSH-AUDIT-20261118]
# 用途：把修好的 urban_random.nut 覆盖进 stage，校验里面没有 6 参数 EntFire（`null, null)` 计数必须为 0），
#   再重新打 citytest.vpk 并装进 addons。
# 关键守卫：L17 那个正则，就是之前"EntFire 参数被写坏成 6 个"的回归检查。
# 注意：vpk.exe 传 "." 时产物名是 "..vpk"，L26 的路径依赖这个行为，改名要同步改。
$ErrorActionPreference = 'Stop'
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$stage = Join-Path $w 'maps\_stage_citytest2'
$good  = Join-Path $w 'maps\citytest.assets\scripts\vscripts\urban_random.nut'
$inStage = Join-Path $stage 'scripts\vscripts\urban_random.nut'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }
function Sha([string]$p) { (Get-FileHash $p -Algorithm SHA256).Hash }

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$ts = Get-Date -Format 'yyyyMMdd-HHmmss'
if (Test-Path $inStage) { Copy-Item $inStage ($inStage + '.bak-' + $ts) -Force }
Copy-Item $good $inStage -Force
$six = ([regex]::Matches([System.IO.File]::ReadAllText($inStage), 'null,\s*null\)')).Count
Say ("staged nut size=" + (Get-Item $inStage).Length + "  sixArg=" + $six + "  (expect 0)")
if ($six -ne 0) { throw 'nut still has 6-arg EntFire' }

# 重新打包
Push-Location $stage
& (Join-Path $g 'bin\vpk.exe') . 2>&1 | Select-String -NotMatch 'CDynamicFunction' | Select-Object -First 3
$rc = $LASTEXITCODE
Pop-Location
$vpk = Join-Path $stage '..vpk'
Say ("vpk built rc=" + $rc + " size=" + (Get-Item $vpk).Length)

$dest = Join-Path $g 'left4dead2\addons\citytest.vpk'
Copy-Item $vpk $dest -Force
Say ("installed size=" + (Get-Item $dest).Length)

# 抽出包内脚本校验（用 vpk 的 l 列表确认条目存在）
$lst = & (Join-Path $g 'bin\vpk.exe') 'l' $dest 2>&1 | Select-String 'urban_random'
Say ("in vpk: " + ($lst -join ' | '))
Say 'REPACK_OK'
