# 第三十二批同步：把四张市区 loose BSP 复制到游戏 maps，并备份旧副本。
# 本批四图全部走 loose 路线，不涉及海岛 VPK 重打。
$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gameMaps = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps'
$backup = Join-Path $ws 'maps\_all_details_round32_sync_backup_20261123'
New-Item -ItemType Directory -Path $backup -Force | Out-Null

$maps = @(
    @('skyscraper_c1', 'maps\campaign\skyscraper_c1.bsp'),
    @('skyscraper_c2', 'maps\campaign\skyscraper_c2.bsp'),
    @('skyscraper_c3', 'maps\campaign\skyscraper_c3.bsp'),
    @('metro_c1', 'maps\campaign\metro_c1.bsp')
)
foreach ($item in $maps) {
    $m = $item[0]
    $src = Join-Path $ws $item[1]
    $dst = Join-Path $gameMaps "$m.bsp"
    if (-not (Test-Path -LiteralPath $src)) { throw "缺少源文件 $src" }
    if (-not (Test-Path -LiteralPath $dst)) { throw "游戏内缺少目标 $dst" }
    $bak = Join-Path $backup "game_$m.before-round32.bsp"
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
