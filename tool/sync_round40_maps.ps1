# 第40轮同步：城市/地铁/农场 loose BSP + 海岛三图 BSP/VPK；旧文件全部备份。
$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2'
$backup = Join-Path $ws 'maps\_all_details_round40_sync_backup_20261125'
New-Item -ItemType Directory -Path $backup -Force | Out-Null

$maps = @('skyscraper_c1','skyscraper_c2','skyscraper_c3','metro_c1','metro_c2','metro_c3','island_c1','island_c2','island_c3','wheat_c1')
foreach ($m in $maps) {
    $src = Join-Path $ws "maps\campaign\$m.bsp"
    $dst = Join-Path $game "maps\$m.bsp"
    if (-not (Test-Path -LiteralPath $src)) { throw "缺少 $src" }
    $bak = Join-Path $backup "game_$m.before-round40.bsp"
    if ((Test-Path -LiteralPath $dst) -and -not (Test-Path -LiteralPath $bak)) {
        Copy-Item -LiteralPath $dst -Destination $bak -Force
    }
    Copy-Item -LiteralPath $src -Destination $dst -Force
    $sh = (Get-FileHash -LiteralPath $src -Algorithm SHA1).Hash
    $dh = (Get-FileHash -LiteralPath $dst -Algorithm SHA1).Hash
    "$m src=$((Get-Item $src).Length) dst=$((Get-Item $dst).Length) same=$($sh -eq $dh)"
}

# 海岛 VPK：更新 staging 三张 BSP，重打。
$pack = Join-Path $ws 'maps\_pack_island'
foreach ($m in @('island_c1','island_c2','island_c3')) {
    $src = Join-Path $ws "maps\campaign\$m.bsp"
    $stage = Join-Path $pack "maps\$m.bsp"
    $bak = Join-Path $backup "pack_$m.before-round40.bsp"
    if (-not (Test-Path -LiteralPath $bak)) { Copy-Item -LiteralPath $stage -Destination $bak -Force }
    Copy-Item -LiteralPath $src -Destination $stage -Force
}

$vpkTool = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vpk.exe'
$islandOut = Join-Path $ws 'maps\island_campaign.vpk'
$islandAddon = Join-Path $game 'addons\island_campaign.vpk'
$islandPack = Join-Path $pack '..vpk'
foreach ($p in @($islandOut, $islandAddon, $islandPack)) {
    if ((Test-Path -LiteralPath $p) -and -not (Test-Path -LiteralPath (Join-Path $backup ((Split-Path -Leaf $p) + '.before-round40')))) {
        Copy-Item -LiteralPath $p -Destination (Join-Path $backup ((Split-Path -Leaf $p) + '.before-round40')) -Force
    }
}
Remove-Item -LiteralPath $islandPack -Force -ErrorAction SilentlyContinue
Push-Location $pack
try {
    & $vpkTool . | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "vpk island exit $LASTEXITCODE" }
} finally { Pop-Location }
if (-not (Test-Path -LiteralPath $islandPack)) { throw 'island vpk 未生成' }
Copy-Item -LiteralPath $islandPack -Destination $islandOut -Force
Copy-Item -LiteralPath $islandPack -Destination $islandAddon -Force
"[ISLAND VPK] size=$((Get-Item $islandOut).Length) sha256=$((Get-FileHash $islandOut -Algorithm SHA256).Hash)"

foreach ($m in $maps) {
    $src = Join-Path $ws "maps\campaign\$m.bsp"
    $dst = Join-Path $game "maps\$m.bsp"
    "$m game=$((Get-Item $dst).Length) same=$((Get-FileHash $src -Algorithm SHA1).Hash -eq (Get-FileHash $dst -Algorithm SHA1).Hash)"
}
