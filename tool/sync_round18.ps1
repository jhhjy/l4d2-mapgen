# 第十八批同步：metro_c2/metro_c3/maze_alone/island_c2 四张 loose BSP 复制到游戏 maps。
# 只同步这 4 张，不动其他地图；备份旧游戏副本。
$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gameMaps = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps'
$backup = Join-Path $ws 'maps\_all_details_round18_sync_backup_20261123'
New-Item -ItemType Directory -Path $backup -Force | Out-Null

$maps = @('metro_c2','metro_c3','maze_alone','island_c2')
foreach ($m in $maps) {
    $src = if ($m -eq 'maze_alone') { Join-Path $ws "maps\$m.bsp" } else { Join-Path $ws "maps\campaign\$m.bsp" }
    $dst = Join-Path $gameMaps "$m.bsp"
    if (-not (Test-Path -LiteralPath $src)) { throw "缺少源文件 $src" }
    $bak = Join-Path $backup "game_$m.before-round18.bsp"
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
