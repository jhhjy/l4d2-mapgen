# R112：启动 island_c3，等待地图载入，只读 console，不做键控或截图。
# 这样可先确认 not final / stringtable / 非法出生点等告警是否消失，再决定是否实拍。
$ErrorActionPreference = 'Stop'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$reports = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
$backup = Join-Path $reports 'r112_console_before.log'

if (Get-Process -Name left4dead2 -ErrorAction SilentlyContinue) {
    throw '已有 left4dead2 进程，停止本轮启动'
}
if (Test-Path -LiteralPath $log) {
    Copy-Item -LiteralPath $log -Destination $backup -Force
    Remove-Item -LiteralPath $log -Force
    "旧 console 已备份到 $backup"
}

$exe = Join-Path $game 'left4dead2.exe'
$p = Start-Process -FilePath $exe -WorkingDirectory $game -ArgumentList @(
    '-novid', '-condebug', '-windowed', '-w', '1280', '-h', '720', '+map', 'island_c3'
) -PassThru
"STARTED_PID=$($p.Id)"

$loaded = $false
for ($i = 0; $i -lt 180; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-Path -LiteralPath $log) {
        $text = Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue
        if ($text -and $text.Contains('Map: island_c3')) {
            $loaded = $true
            "MAP_LINE_AT_$([math]::Round(($i + 1) * 0.5, 1))s"
            break
        }
    }
    if ($p.HasExited) {
        "GAME_EXITED_EARLY code=$($p.ExitCode)"
        break
    }
}
if (-not $loaded) {
    "MAP_LINE_WAIT_FAIL"
    exit 4
}

# Map 行早于真正进图；多等 16 秒，让 BSP/材质/光照完成。
Start-Sleep -Seconds 16
$text = Get-Content -LiteralPath $log -Raw
"CONSOLE_BYTES=$((Get-Item -LiteralPath $log).Length)"
"CONSOLE_MAP_LINES=$(([regex]::Matches($text, 'Map: island_c3')).Count)"
foreach ($pat in @(
    'This map is not final',
    'missing stringtable dictionary',
    'Invalid counterterrorist spawnpoint',
    'Error reading material',
    'Material not found',
    'No Steam logon',
    'invalid minor version',
    'invalid full header',
    'Leak',
    'ERROR'
)) {
    "$pat=$(([regex]::Matches($text, [regex]::Escape($pat))).Count)"
}
"PROCESS_EXITED=$($p.HasExited)"
"PID=$($p.Id)"
