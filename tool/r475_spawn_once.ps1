# r475_spawn_once.ps1 —— 只拍「出生点首帧」，不按键、不 setpos
# 为什么放弃 setpos 机位：本轮实测用户给的三组坐标在现版几何里落在实心体内部
#   （货舱 -2200,0,56 整帧全黑；甲板 -2200,0,688 被顶到 686 脚底只剩海面一条蓝斑），
#   setpos + noclip 在这台机器上还会触发 "Redownloading all lightmaps"（换 LDR 后天空又黑了）。
#   出生点首帧是玩家进图第一眼画面，前后两版唯一变量就是材质/光照/后期，正好做对照。
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$OutPath,
    [string[]]$Extra = @(),
    [int]$SettleSeconds = 18
)
$ErrorActionPreference = 'Stop'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $gdir 'left4dead2\console.log'
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination ($log + '.prev') -Force -ErrorAction SilentlyContinue }
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

$extraArgs = @()
foreach ($e in $Extra) { $extraArgs += ($e -split ';') }

try {
    $launchArgs = @('-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef') + $extraArgs + @('+map', $Map, 'coop')
    Start-Process -FilePath (Join-Path $gdir 'left4dead2.exe') -ArgumentList $launchArgs -WorkingDirectory $gdir | Out-Null
    $loaded = $false
    for ($i = 0; $i -lt 250; $i++) {
        Start-Sleep -Milliseconds 400
        if (Test-Path -LiteralPath $log) {
            $tail = Get-Content -LiteralPath $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
            if ($tail -match ('Map: ' + [regex]::Escape($Map))) { $loaded = $true; break }
        }
    }
    if (-not $loaded) { throw "地图没加载：$Map" }
    Start-Sleep -Seconds $SettleSeconds
    $dir = Split-Path -Parent $OutPath
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    & pwsh -NoProfile -File 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\capture-game.ps1' `
        -Once -OutDir $dir *>> (Join-Path $dir 'capture.log')
    $newest = Get-ChildItem -LiteralPath $dir -Filter '*.png' | Sort-Object LastWriteTime | Select-Object -Last 1
    if ($newest) { Move-Item -LiteralPath $newest.FullName -Destination $OutPath -Force; Write-Output ("SHOT=$OutPath") }
}
finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
}
