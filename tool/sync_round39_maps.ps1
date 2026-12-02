# 第 39 轮同步：把 11 图新 BSP / NAV 同步到游戏，并重打海岛、迷宫两个 VPK。
$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2'
$backup = Join-Path $ws 'maps\_all_details_round39_sync_backup_20261125'
New-Item -ItemType Directory -Path $backup -Force | Out-Null

# 陆图 / 迷宫：直接复制 loose BSP；迷宫额外带 nav。
$loose = @(
    @('skyscraper_c1', 'maps\campaign\skyscraper_c1.bsp'),
    @('skyscraper_c2', 'maps\campaign\skyscraper_c2.bsp'),
    @('skyscraper_c3', 'maps\campaign\skyscraper_c3.bsp'),
    @('metro_c1', 'maps\campaign\metro_c1.bsp'),
    @('metro_c2', 'maps\campaign\metro_c2.bsp'),
    @('metro_c3', 'maps\campaign\metro_c3.bsp'),
    @('wheat_c1', 'maps\campaign\wheat_c1.bsp'),
    @('maze_alone', 'maps\maze_alone.bsp'),
    @('maze_alone_nav', 'maps\maze_alone.nav')
)
foreach ($item in $loose) {
    $m = $item[0]
    $src = Join-Path $ws $item[1]
    $leaf = Split-Path -Leaf $src
    $dst = Join-Path (Join-Path $game 'maps') $leaf
    if (-not (Test-Path -LiteralPath $src)) { throw "缺少源文件 $src" }
    if (-not (Test-Path -LiteralPath $dst)) { throw "游戏内缺少目标 $dst" }
    $bak = Join-Path $backup "game_$m.before-round39"
    if (-not (Test-Path -LiteralPath $bak)) { Copy-Item -LiteralPath $dst -Destination $bak -Force }
    Copy-Item -LiteralPath $src -Destination $dst -Force
    $s = (Get-Item -LiteralPath $src).Length
    $d = (Get-Item -LiteralPath $dst).Length
    $sh = (Get-FileHash -LiteralPath $src -Algorithm SHA1).Hash
    $dh = (Get-FileHash -LiteralPath $dst -Algorithm SHA1).Hash
    "$m src=$s dst=$d same=$($sh -eq $dh) sha1=$sh"
}

# 海岛：先更新 staging 内三张 BSP，再重打 island_campaign.vpk。
foreach ($name in @('island_c1', 'island_c2', 'island_c3')) {
    $src = Join-Path $ws "maps\campaign\$name.bsp"
    $packBsp = Join-Path $ws "maps\_pack_island\maps\$name.bsp"
    $gameBsp = Join-Path $game "maps\$name.bsp"
    $bakBsp = Join-Path $backup "pack_$name.before-round39.bsp"
    if (-not (Test-Path -LiteralPath $bakBsp)) { Copy-Item -LiteralPath $packBsp -Destination $bakBsp -Force }
    Copy-Item -LiteralPath $src -Destination $packBsp -Force
    $bakGame = Join-Path $backup "game_$name.before-round39.bsp"
    if (-not (Test-Path -LiteralPath $bakGame)) { Copy-Item -LiteralPath $gameBsp -Destination $bakGame -Force }
    Copy-Item -LiteralPath $src -Destination $gameBsp -Force
    "$name pack=$((Get-Item $packBsp).Length) game=$((Get-Item $gameBsp).Length)"
}

$vpkTool = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe'
$islandOut = Join-Path $ws 'maps\island_campaign.vpk'
$islandAddon = Join-Path $game 'addons\island_campaign.vpk'
$islandPack = Join-Path $ws 'maps\_pack_island\..vpk'
foreach ($pair in @(
    @($islandOut, 'island_campaign.vpk.before-round39.vpk'),
    @($islandAddon, 'island_campaign_addon.vpk.before-round39.vpk'),
    @($islandPack, 'pack_island_vpk.before-round39.vpk')
)) {
    $p = $pair[0]; $b = Join-Path $backup $pair[1]
    if (-not (Test-Path -LiteralPath $b)) { Copy-Item -LiteralPath $p -Destination $b -Force }
}
Remove-Item -LiteralPath $islandPack -Force -ErrorAction SilentlyContinue
Push-Location (Join-Path $ws 'maps\_pack_island')
try { & $vpkTool . | Out-Null; if ($LASTEXITCODE -ne 0) { throw "vpk island exit $LASTEXITCODE" } } finally { Pop-Location }
if (-not (Test-Path -LiteralPath $islandPack)) { throw "island vpk 未生成" }
Copy-Item -LiteralPath $islandPack -Destination $islandOut -Force
Copy-Item -LiteralPath $islandPack -Destination $islandAddon -Force
"[ISLAND VPK] size=$((Get-Item $islandOut).Length) sha256=$((Get-FileHash $islandOut -Algorithm SHA256).Hash)"

# 迷宫：重新打包 maze_alone.vpk，包含新 BSP + nav + addoninfo。
$mazeStage = Join-Path $ws 'maps\_pack_maze39'
New-Item -ItemType Directory -Path (Join-Path $mazeStage 'maps') -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $ws 'maps\maze_alone.bsp') -Destination (Join-Path $mazeStage 'maps\maze_alone.bsp') -Force
Copy-Item -LiteralPath (Join-Path $ws 'maps\maze_alone.nav') -Destination (Join-Path $mazeStage 'maps\maze_alone.nav') -Force
@'
"AddonInfo"
{
    "addonTitle" "迷宫：后巷"
    "addonversion" "1.0"
    "addonauthor" "Doubao + DSH"
}
'@ | Set-Content -LiteralPath (Join-Path $mazeStage 'addoninfo.txt') -Encoding UTF8
$mazePack = Join-Path $mazeStage '..vpk'
$mazeOut = Join-Path $ws 'maps\maze_alone.vpk'
$mazeAddon = Join-Path $game 'addons\maze_alone.vpk'
foreach ($pair in @(
    @($mazeOut, 'maze_alone.vpk.before-round39.vpk'),
    @($mazeAddon, 'maze_alone_addon.vpk.before-round39.vpk')
)) {
    $p = $pair[0]; $b = Join-Path $backup $pair[1]
    if ((Test-Path -LiteralPath $p) -and -not (Test-Path -LiteralPath $b)) {
        Copy-Item -LiteralPath $p -Destination $b -Force
    }
}
Remove-Item -LiteralPath $mazePack -Force -ErrorAction SilentlyContinue
Push-Location $mazeStage
try { & $vpkTool . | Out-Null; if ($LASTEXITCODE -ne 0) { throw "vpk maze exit $LASTEXITCODE" } } finally { Pop-Location }
if (-not (Test-Path -LiteralPath $mazePack)) { throw "maze vpk 未生成" }
Copy-Item -LiteralPath $mazePack -Destination $mazeOut -Force
Copy-Item -LiteralPath $mazePack -Destination $mazeAddon -Force
"[MAZE VPK] size=$((Get-Item $mazeOut).Length) sha256=$((Get-FileHash $mazeOut -Algorithm SHA256).Hash)"

# 最终逐图校验游戏副本/包内副本。
foreach ($m in @('skyscraper_c1','skyscraper_c2','skyscraper_c3','metro_c1','metro_c2','metro_c3','maze_alone','island_c1','island_c2','island_c3','wheat_c1')) {
    $src = if ($m -eq 'maze_alone') { Join-Path $ws 'maps\maze_alone.bsp' } else { Join-Path $ws "maps\campaign\$m.bsp" }
    $dst = Join-Path $game "maps\$m.bsp"
    "[VERIFY] $m game=$((Get-Item $dst).Length) same=$((Get-FileHash $src -Algorithm SHA1).Hash -eq (Get-FileHash $dst -Algorithm SHA1).Hash)"
}
