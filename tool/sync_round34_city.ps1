# 第三十四批陆图同步：把 metro_c3 / skyscraper_c1 / wheat_c1 三张 loose BSP 复制到游戏 maps，并备份旧副本。
# island_c1 走海岛 VPK 同步，不在本脚本内。
$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gameMaps = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps'
$backup = Join-Path $ws 'maps\_all_details_round34_sync_backup_20261123'
New-Item -ItemType Directory -Path $backup -Force | Out-Null

$maps = @(
    @('metro_c3', 'maps\campaign\metro_c3.bsp'),
    @('skyscraper_c1', 'maps\campaign\skyscraper_c1.bsp'),
    @('wheat_c1', 'maps\campaign\wheat_c1.bsp')
)
foreach ($item in $maps) {
    $m = $item[0]
    $src = Join-Path $ws $item[1]
    $dst = Join-Path $gameMaps "$m.bsp"
    if (-not (Test-Path -LiteralPath $src)) { throw "缺少源文件 $src" }
    if (-not (Test-Path -LiteralPath $dst)) { throw "游戏内缺少目标 $dst" }
    $bak = Join-Path $backup "game_$m.before-round34.bsp"
    if (-not (Test-Path -LiteralPath $bak)) {
        Copy-Item -LiteralPath $dst -Destination $bak -Force
    }
    Copy-Item -LiteralPath $src -Destination $dst -Force
    $s = (Get-Item -LiteralPath $src).Length
    $d = (Get-Item -LiteralPath $dst).Length
    $sh = (Get-FileHash -LiteralPath $src -Algorithm SHA1).Hash
    $dh = (Get-FileHash -LiteralPath $dst -Algorithm SHA1).Hash
    "$m src=$s dst=$d same=$($sh -eq $dh) sha1=$sh"
}
