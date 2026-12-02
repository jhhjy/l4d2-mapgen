# 第二十八批同步：skyscraper_c2、skyscraper_c3、metro_c1、maze_alone 四张 loose BSP 复制到游戏 maps。
# 只同步这 4 张，不动其他地图；备份旧游戏副本。
$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gameMaps = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps'
$backup = Join-Path $ws 'maps\_all_details_round28_sync_backup_20261123'
New-Item -ItemType Directory -Path $backup -Force | Out-Null

# maze_alone 在工作区 maps 根目录，其余三张在 campaign 子目录
$maps = @(
    @('skyscraper_c2', 'maps\campaign\skyscraper_c2.bsp'),
    @('skyscraper_c3', 'maps\campaign\skyscraper_c3.bsp'),
    @('metro_c1', 'maps\campaign\metro_c1.bsp'),
    @('maze_alone', 'maps\maze_alone.bsp')
)
foreach ($item in $maps) {
    $m = $item[0]
    $src = Join-Path $ws $item[1]
    $dst = Join-Path $gameMaps "$m.bsp"
    if (-not (Test-Path -LiteralPath $src)) { throw "缺少源文件 $src" }
    $bak = Join-Path $backup "game_$m.before-round28.bsp"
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
