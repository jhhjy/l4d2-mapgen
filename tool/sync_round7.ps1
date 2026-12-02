# 第七批同步：11 图工作区 -> 游戏 maps；海岛 BSP -> pack -> VPK -> addons。
# 旧文件先 Move 到备份目录，再复制新文件，不使用 -Force 覆盖已验收文件。
$ErrorActionPreference = 'Stop'

$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2'
$maps = @(
  'skyscraper_c1','skyscraper_c2','skyscraper_c3',
  'metro_c1','metro_c2','metro_c3','maze_alone',
  'island_c1','island_c2','island_c3','wheat_c1'
)
$backup = Join-Path $ws 'maps\_all_details_round7_backup_20261122'
if (-not (Test-Path -LiteralPath $backup)) {
  New-Item -ItemType Directory -Path $backup -ErrorAction Stop | Out-Null
}

$copied = @()
foreach ($m in $maps) {
  # maze 的正式 BSP 在 maps 根目录，其余在 maps/campaign。
  $src = if ($m -eq 'maze_alone') { Join-Path $ws "maps\$m.bsp" } else { Join-Path $ws "maps\campaign\$m.bsp" }
  $dst = Join-Path $game "maps\$m.bsp"
  if (-not (Test-Path -LiteralPath $src)) { throw "缺少源 BSP: $src" }
  if (-not (Test-Path -LiteralPath $dst)) { throw "缺少游戏 BSP: $dst" }
  $bak = Join-Path $backup "game_$m.before-round7.bsp"
  if (Test-Path -LiteralPath $bak) { throw "备份已存在: $bak" }
  Move-Item -LiteralPath $dst -Destination $bak
  Copy-Item -LiteralPath $src -Destination $dst
  $copied += $m
}
Write-Output ("[GAME] copied " + ($copied -join ', '))

# 海岛打包目录：先备份旧 BSP，再复制新 BSP。
$pack = Join-Path $ws 'maps\_pack_island'
foreach ($m in @('island_c1','island_c2','island_c3')) {
  $src = Join-Path $ws "maps\campaign\$m.bsp"
  $dst = Join-Path $pack "maps\$m.bsp"
  $bak = Join-Path $backup "pack_$m.before-round7.bsp"
  if (-not (Test-Path -LiteralPath $dst)) { throw "缺少打包 BSP: $dst" }
  if (Test-Path -LiteralPath $bak) { throw "备份已存在: $bak" }
  Move-Item -LiteralPath $dst -Destination $bak
  Copy-Item -LiteralPath $src -Destination $dst
}
Write-Output '[PACK] island c1/c2/c3 copied'

# 旧 VPK 备份：工作区正式包、addons 包、vpk.exe 生成的 ..vpk。
$vpkTool = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe'
$vpkOut = Join-Path $ws 'maps\island_campaign.vpk'
$addonVpk = Join-Path $game 'addons\island_campaign.vpk'
$packVpk = Join-Path $pack '..vpk'
foreach ($pair in @(
  @($vpkOut, 'island_campaign.vpk.before-round7.vpk'),
  @($addonVpk, 'island_campaign_addon.vpk.before-round7.vpk'),
  @($packVpk, 'pack_island_vpk.before-round7.vpk')
)) {
  $p = $pair[0]; $b = Join-Path $backup $pair[1]
  if (-not (Test-Path -LiteralPath $p)) { throw "缺少旧 VPK: $p" }
  if (Test-Path -LiteralPath $b) { throw "备份已存在: $b" }
  Move-Item -LiteralPath $p -Destination $b
}

# 在 pack 目录重打 VPK；vpk.exe 生成 ..vpk。
Push-Location $pack
try {
  & $vpkTool .
  if ($LASTEXITCODE -ne 0) { throw "vpk.exe exit $LASTEXITCODE" }
} finally {
  Pop-Location
}
$newPackVpk = Join-Path $pack '..vpk'
if (-not (Test-Path -LiteralPath $newPackVpk)) { throw 'vpk.exe 未生成 ..vpk' }
Copy-Item -LiteralPath $newPackVpk -Destination $vpkOut
Copy-Item -LiteralPath $newPackVpk -Destination $addonVpk

Write-Output ("[VPK] size=" + (Get-Item -LiteralPath $vpkOut).Length + " addon=" + (Get-Item -LiteralPath $addonVpk).Length)
