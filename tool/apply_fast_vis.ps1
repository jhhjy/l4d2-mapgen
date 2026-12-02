# 批量给已有 portal 的 L4D2 地图写入快速 PVS，保留原 BSP 备份。
# 用法：pwsh -File tool/apply_fast_vis.ps1
$ErrorActionPreference = 'Stop'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$visOut = Join-Path $ws 'maps\campaign\_vis_out'
$backup = Join-Path $ws 'maps\campaign\_vis_backup'
$logPath = Join-Path $ws 'reports\walk_run\vis_fast_20261122.log'
New-Item -ItemType Directory -Force -Path $visOut, $backup | Out-Null

# 每项：地图名、BSP 相对路径、portal 相对路径；metro_c1 因世界刷体泄漏不列入。
$maps = @(
    @{ name = 'skyscraper_c1'; bsp = 'maps\campaign\skyscraper_c1.bsp'; prt = 'maps\campaign\skyscraper_c1.prt' },
    @{ name = 'skyscraper_c2'; bsp = 'maps\campaign\skyscraper_c2.bsp'; prt = 'maps\campaign\skyscraper_c2.prt' },
    @{ name = 'skyscraper_c3'; bsp = 'maps\campaign\skyscraper_c3.bsp'; prt = 'maps\campaign\skyscraper_c3.prt' },
    @{ name = 'metro_c2';      bsp = 'maps\campaign\metro_c2.bsp';      prt = 'maps\campaign\metro_c2.prt' },
    @{ name = 'metro_c3';      bsp = 'maps\campaign\metro_c3.bsp';      prt = 'maps\campaign\metro_c3.prt' },
    @{ name = 'maze_alone';    bsp = 'maps\maze_alone.bsp';             prt = 'maps\maze_alone.prt' },
    @{ name = 'island_c1';     bsp = 'maps\campaign\island_c1.bsp';     prt = 'maps\campaign\island_c1.prt' },
    @{ name = 'island_c2';     bsp = 'maps\campaign\island_c2.bsp';     prt = 'maps\campaign\island_c2.prt' },
    @{ name = 'island_c3';     bsp = 'maps\campaign\island_c3.bsp';     prt = 'maps\campaign\island_c3.prt' }
)

$lines = @("L4D2 fast PVS batch $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')")
foreach ($m in $maps) {
    $name = $m.name
    $srcBsp = Join-Path $ws $m.bsp
    $srcPrt = Join-Path $ws $m.prt
    if (-not (Test-Path -LiteralPath $srcBsp) -or -not (Test-Path -LiteralPath $srcPrt)) {
        $lines += "$name SKIP: BSP 或 portal 不存在"
        continue
    }
    $tmpBsp = Join-Path $visOut "$name.bsp"
    $tmpPrt = Join-Path $visOut "$name.prt"
    Copy-Item -LiteralPath $srcBsp -Destination $tmpBsp -Force
    Copy-Item -LiteralPath $srcPrt -Destination $tmpPrt -Force
    $before = (Get-Item -LiteralPath $srcBsp).Length
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $out = & (Join-Path $game 'bin\vvis.exe') -game (Join-Path $game 'left4dead2') -fast $tmpBsp 2>&1
    $code = $LASTEXITCODE
    $sw.Stop()
    $after = (Get-Item -LiteralPath $tmpBsp).Length
    $tail = ($out | Select-Object -Last 2) -join ' | '
    $lines += "$name exit=$code t=$([math]::Round($sw.Elapsed.TotalSeconds,1))s bsp=$before->$after tail=$tail"
    if ($code -eq 0 -and $after -gt $before) {
        # 只有 vvis 成功且 BSP 变大才覆盖正式图，先把原图存入备份目录。
        $bak = Join-Path $backup "$name.bsp"
        if (-not (Test-Path -LiteralPath $bak)) { Copy-Item -LiteralPath $srcBsp -Destination $bak }
        Copy-Item -LiteralPath $tmpBsp -Destination $srcBsp -Force
    } else {
        $lines += "$name KEEP: 未覆盖正式 BSP"
    }
}
$lines | Set-Content -LiteralPath $logPath -Encoding UTF8
$lines | ForEach-Object { $_ }
