# 第十二批同步：海岛 c1/c2/c3 更新游戏 maps / pack / VPK；wheat 更新游戏 maps。
# 同步前的游戏副本、pack 副本和旧 VPK 全部挪进 round13 同步备份目录。

$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2'
$backup = Join-Path $ws 'maps\_all_details_round13_sync_backup_20261123'
if (-not (Test-Path -LiteralPath $backup)) { New-Item -ItemType Directory -Path $backup | Out-Null }

# 1) 海岛三图：游戏 maps 与 pack 副本
foreach ($name in @('island_c1', 'island_c2', 'island_c3')) {
  $src = Join-Path $ws "maps\campaign\$name.bsp"
  $gameBsp = Join-Path $game "maps\$name.bsp"
  $packBsp = Join-Path $ws "maps\_pack_island\maps\$name.bsp"
  foreach ($pair in @(
    @($gameBsp, "game_$name.before-round13.bsp"),
    @($packBsp, "pack_$name.before-round13.bsp")
  )) {
    $p = $pair[0]; $b = Join-Path $backup $pair[1]
    if (Test-Path -LiteralPath $b) { throw "备份已存在: $b" }
    Move-Item -LiteralPath $p -Destination $b
    Copy-Item -LiteralPath $src -Destination $p
  }
}
Write-Output '[GAME/PACK] island_c1/c2/c3 updated'

# 2) 农场：只更新游戏 maps
$wheatSrc = Join-Path $ws 'maps\campaign\wheat_c1.bsp'
$wheatGame = Join-Path $game 'maps\wheat_c1.bsp'
$wheatBackup = Join-Path $backup 'game_wheat_c1.before-round13.bsp'
if (Test-Path -LiteralPath $wheatBackup) { throw "备份已存在: $wheatBackup" }
Move-Item -LiteralPath $wheatGame -Destination $wheatBackup
Copy-Item -LiteralPath $wheatSrc -Destination $wheatGame
Write-Output '[GAME] wheat_c1 updated'

# 3) 旧 VPK 挪走备份
$vpkTool = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe'
$vpkOut = Join-Path $ws 'maps\island_campaign.vpk'
$addonVpk = Join-Path $game 'addons\island_campaign.vpk'
$packVpk = Join-Path $ws 'maps\_pack_island\..vpk'
foreach ($pair in @(
  @($vpkOut, 'island_campaign.vpk.before-round13.vpk'),
  @($addonVpk, 'island_campaign_addon.vpk.before-round13.vpk'),
  @($packVpk, 'pack_island_vpk.before-round13.vpk')
)) {
  $p = $pair[0]; $b = Join-Path $backup $pair[1]
  if (Test-Path -LiteralPath $b) { throw "备份已存在: $b" }
  Move-Item -LiteralPath $p -Destination $b
}

# 4) 重打海岛 VPK
Push-Location (Join-Path $ws 'maps\_pack_island')
try {
  & $vpkTool .
  if ($LASTEXITCODE -ne 0) { throw "vpk.exe exit $LASTEXITCODE" }
} finally { Pop-Location }
$newPackVpk = Join-Path $ws 'maps\_pack_island\..vpk'
Copy-Item -LiteralPath $newPackVpk -Destination $vpkOut
Copy-Item -LiteralPath $newPackVpk -Destination $addonVpk
Write-Output ("[VPK] size=" + (Get-Item -LiteralPath $vpkOut).Length + " addon=" + (Get-Item -LiteralPath $addonVpk).Length)

