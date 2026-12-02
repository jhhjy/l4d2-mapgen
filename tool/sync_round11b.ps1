# 第十一批修正同步：i1 冰桶替换火桶，更新游戏 maps / pack / VPK。
# 旧 i1 火桶版本与旧 VPK 存到 round11b 备份目录。

$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2'
$backup = Join-Path $ws 'maps\_all_details_round11b_backup_20261123'
if (-not (Test-Path -LiteralPath $backup)) { New-Item -ItemType Directory -Path $backup | Out-Null }

$src = Join-Path $ws 'maps\campaign\island_c1.bsp'
$gameBsp = Join-Path $game 'maps\island_c1.bsp'
$packBsp = Join-Path $ws 'maps\_pack_island\maps\island_c1.bsp'
foreach ($pair in @(
  @($gameBsp, 'game_island_c1.before-round11b.bsp'),
  @($packBsp, 'pack_island_c1.before-round11b.bsp')
)) {
  $p = $pair[0]; $b = Join-Path $backup $pair[1]
  if (Test-Path -LiteralPath $b) { throw "备份已存在: $b" }
  Move-Item -LiteralPath $p -Destination $b
  Copy-Item -LiteralPath $src -Destination $p
}
Write-Output '[GAME/PACK] island_c1 updated'

$vpkTool = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe'
$vpkOut = Join-Path $ws 'maps\island_campaign.vpk'
$addonVpk = Join-Path $game 'addons\island_campaign.vpk'
$packVpk = Join-Path $ws 'maps\_pack_island\..vpk'
foreach ($pair in @(
  @($vpkOut, 'island_campaign.vpk.before-round11b.vpk'),
  @($addonVpk, 'island_campaign_addon.vpk.before-round11b.vpk'),
  @($packVpk, 'pack_island_vpk.before-round11b.vpk')
)) {
  $p = $pair[0]; $b = Join-Path $backup $pair[1]
  if (Test-Path -LiteralPath $b) { throw "备份已存在: $b" }
  Move-Item -LiteralPath $p -Destination $b
}

Push-Location (Join-Path $ws 'maps\_pack_island')
try {
  & $vpkTool .
  if ($LASTEXITCODE -ne 0) { throw "vpk.exe exit $LASTEXITCODE" }
} finally { Pop-Location }
$newPackVpk = Join-Path $ws 'maps\_pack_island\..vpk'
Copy-Item -LiteralPath $newPackVpk -Destination $vpkOut
Copy-Item -LiteralPath $newPackVpk -Destination $addonVpk
Write-Output ("[VPK] size=" + (Get-Item -LiteralPath $vpkOut).Length + " addon=" + (Get-Item -LiteralPath $addonVpk).Length)
