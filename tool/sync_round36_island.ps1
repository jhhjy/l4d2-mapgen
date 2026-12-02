# 第三十六批海岛 VPK 同步：更新 pack 内三张海岛 BSP，重打 island_campaign.vpk，
# 同步工作区/addons/pack 三份，并替换游戏 maps 内的 loose 海岛副本，避免旧图抢先加载。
$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2'
$backup = Join-Path $ws 'maps\_all_details_round36_island_vpk_backup_20261123'
New-Item -ItemType Directory -Path $backup -Force | Out-Null

# 1) 备份 pack 内旧 BSP、游戏 loose 副本与旧 VPK，再更新 pack BSP
foreach ($name in @('island_c1', 'island_c2', 'island_c3')) {
    $src = Join-Path $ws "maps\campaign\$name.bsp"
    $packBsp = Join-Path $ws "maps\_pack_island\maps\$name.bsp"
    $gameBsp = Join-Path $game "maps\$name.bsp"
    $bakBsp = Join-Path $backup "pack_$name.before-round36.bsp"
    if (-not (Test-Path -LiteralPath $bakBsp)) { Copy-Item -LiteralPath $packBsp -Destination $bakBsp -Force }
    Copy-Item -LiteralPath $src -Destination $packBsp -Force
    if (Test-Path -LiteralPath $gameBsp) {
        $bakGame = Join-Path $backup "game_$name.before-round36.bsp"
        if (-not (Test-Path -LiteralPath $bakGame)) { Copy-Item -LiteralPath $gameBsp -Destination $bakGame -Force }
    }
    "$name pack-src=$src pack=$((Get-Item $packBsp).Length)"
}

$vpkOut = Join-Path $ws 'maps\island_campaign.vpk'
$addonVpk = Join-Path $game 'addons\island_campaign.vpk'
$packVpk = Join-Path $ws 'maps\_pack_island\..vpk'
foreach ($pair in @(
    @($vpkOut, 'island_campaign.vpk.before-round36.vpk'),
    @($addonVpk, 'island_campaign_addon.vpk.before-round36.vpk'),
    @($packVpk, 'pack_island_vpk.before-round36.vpk')
)) {
    $p = $pair[0]; $b = Join-Path $backup $pair[1]
    if (-not (Test-Path -LiteralPath $b)) { Copy-Item -LiteralPath $p -Destination $b -Force }
}
Write-Output '[BACKUP] old VPK copied'

# 2) 删除旧输出，重打 VPK
Remove-Item -LiteralPath $packVpk -Force -ErrorAction SilentlyContinue
$vpkTool = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe'
Push-Location (Join-Path $ws 'maps\_pack_island')
try {
    & $vpkTool .
    if ($LASTEXITCODE -ne 0) { throw "vpk.exe exit $LASTEXITCODE" }
} finally { Pop-Location }

$newPackVpk = Join-Path $ws 'maps\_pack_island\..vpk'
if (-not (Test-Path -LiteralPath $newPackVpk)) { throw "vpk.exe 未生成 $newPackVpk" }
Copy-Item -LiteralPath $newPackVpk -Destination $vpkOut -Force
Copy-Item -LiteralPath $newPackVpk -Destination $addonVpk -Force
$size = (Get-Item -LiteralPath $vpkOut).Length
$hash = (Get-FileHash -LiteralPath $vpkOut -Algorithm SHA256).Hash
"[VPK] size=$size sha256=$hash"
"work=$((Get-FileHash -LiteralPath $vpkOut -Algorithm SHA256).Hash) addon=$((Get-FileHash -LiteralPath $addonVpk -Algorithm SHA256).Hash) pack=$((Get-FileHash -LiteralPath $newPackVpk -Algorithm SHA256).Hash)"

# 3) 用工作区终版替换游戏 maps 内三张海岛 loose 副本
foreach ($name in @('island_c1', 'island_c2', 'island_c3')) {
    $src = Join-Path $ws "maps\campaign\$name.bsp"
    $gameBsp = Join-Path $game "maps\$name.bsp"
    Copy-Item -LiteralPath $src -Destination $gameBsp -Force
    "$name game=$((Get-Item $gameBsp).Length) sha1=$((Get-FileHash -LiteralPath $gameBsp -Algorithm SHA1).Hash)"
}

