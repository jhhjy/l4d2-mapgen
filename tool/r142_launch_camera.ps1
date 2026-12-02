# R142：按启动参数把 maze_alone 定位到指定机位，截图后正常退出。
# 关键点：传送/视角不依赖游戏内控制台键控，避免上一条命令丢失。
param(
  [Parameter(Mandatory=$true)][string]$Prefix,
  [double]$X = 1840,
  [double]$Y = 160,
  [double]$Z = 148,
  [double]$Pitch = 0,
  [double]$Yaw = 270,
  [string]$Map = 'maze_alone',
  [int]$PreWaitMs = 9000,
  [int]$WaitMs = 5000
)
$ErrorActionPreference = 'Stop'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$reports = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
$log = Join-Path $game 'left4dead2\console.log'
$out = Join-Path $reports ($Prefix + '.png')
$console = Join-Path $reports ($Prefix + '_console.log')
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'

if (Get-Process -Name left4dead2 -ErrorAction SilentlyContinue) {
    throw '已有 left4dead2 进程，停止本轮启动'
}
if (Test-Path -LiteralPath $log) {
    Remove-Item -LiteralPath $log -Force
}

$exe = Join-Path $game 'left4dead2.exe'
$gameArgs = @(
    '-novid', '-condebug', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-nopause',
    '+map', $Map,
    '+wait', "$PreWaitMs",
    '+sv_cheats', '1',
    '+god',
    '+noclip',
    '+director_stop',
    '+setpos', "$X $Y $Z",
    '+setang', "$Pitch $Yaw 0",
    '+getpos',
    '+wait', "$WaitMs",
    '+quit'
)
$p = Start-Process -FilePath $exe -WorkingDirectory $game -ArgumentList $gameArgs -PassThru
"STARTED_PID=$($p.Id) MAP=$Map CAM=($X,$Y,$Z) ANG=($Pitch,$Yaw)"

$loaded = $false
for ($i = 0; $i -lt 180; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-Path -LiteralPath $log) {
        $text = Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue
        if ($text -and $text.Contains("Map: $Map")) {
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
Start-Sleep -Seconds ([math]::Ceiling($PreWaitMs / 1000) + 3)
& $py 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\r114_printwindow.py' $out
"SHOT_EXIT=$LASTEXITCODE"

for ($i = 0; $i -lt 40; $i++) {
    if ($p.HasExited) { break }
    Start-Sleep -Milliseconds 500
}
if (-not $p.HasExited) {
    "NORMAL_QUIT_TIMEOUT force_stop"
    Stop-Process -Id $p.Id -Force
    Start-Sleep -Seconds 2
}
if (Test-Path -LiteralPath $log) {
    Copy-Item -LiteralPath $log -Destination $console -Force
    $text = Get-Content -LiteralPath $log -Raw
    $positions = [regex]::Matches($text, '(?m)^setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang (-?[\d.]+) (-?[\d.]+)')
    if ($positions.Count -gt 0) {
        $m = $positions[$positions.Count - 1]
        "GETPOS=($($m.Groups[1].Value),$($m.Groups[2].Value),$($m.Groups[3].Value)) ANG=($($m.Groups[4].Value),$($m.Groups[5].Value))"
    } else {
        'GETPOS=NONE'
    }
    foreach ($pat in @("Map: $Map",'This map is not final','missing stringtable dictionary','Error reading material','Material not found','No Steam logon','Leak','ERROR')) {
        "$pat=$(([regex]::Matches($text, [regex]::Escape($pat)).Count))"
    }
    "CONSOLE_BYTES=$((Get-Item -LiteralPath $log).Length)"
}
Get-Item -LiteralPath $out -ErrorAction SilentlyContinue | Select-Object FullName,Length
