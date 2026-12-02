# 第二十三批同步：metro_c1/c2/c3 与 maze_alone 四张 loose BSP 复制到游戏 maps。
# 只同步这 4 张，不动其他地图；备份旧游戏副本。
$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gameMaps = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps'
$backup = Join-Path $ws 'maps\_all_details_round23_sync_backup_20261123'
New-Item -ItemType Directory -Path $backup -Force | Out-Null

$maps = @('metro_c1','metro_c2','metro_c3','maze_alone')
foreach ($m in $maps) {
    # 地铁三图在 campaign 子目录；迷宫在 maps 根目录
    $rel = if ($m -like 'metro_*') { "maps\campaign\$m.bsp" } else { "maps\$m.bsp" }
    $src = Join-Path $ws $rel
    $dst = Join-Path $gameMaps "$m.bsp"
    if (-not (Test-Path -LiteralPath $src)) { throw "缺少源文件 $src" }
    $bak = Join-Path $backup "game_$m.before-round23.bsp"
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
