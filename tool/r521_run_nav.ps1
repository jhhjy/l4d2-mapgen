# -*- coding: utf-8 -*-
<#
  r521_run_nav.ps1 —— 首图 c32 在新几何上跑一次引擎 nav_generate，并核对产物

  为什么这么设计（吃过三次瘪）：
    1) 之前几轮 nav 产物是 42 B：结构完整但 areaCount=0，说明"跑了但没建出网就存了盘"。
       引擎的 nav_quicksave=1（默认）会在生成过程中反复快存，生成若提前中断就留下空网；
       所以这里显式 nav_quicksave 0，逼引擎只在最终保存时落盘。
    2) `+sv_cheats 1` 必须在 `+map` 之前（cfg 路径会被 Host_NewGame 重置，只有命令行形态生效）。
    3) `+nav_generate` 必须排在 `+map` 之后，否则命令执行时地图还没加载，无事可生成。
  顺带把过程日志整份留档，判定"生成到哪一步失败"有据可查。

  产物：D:\L4D2_Work\_r517\_runs\r521_nav\c32_nav_console.log、status.json
#>
param(
    [string]$Map = 'r517_rp5_first_takeover_c32',
    [int]$WaitSeconds = 600
)

$ErrorActionPreference = 'Continue'
$game   = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$exe    = Join-Path $game 'left4dead2.exe'
$log    = Join-Path $game 'left4dead2\console.log'
$nav    = Join-Path $game ('left4dead2\maps\' + $Map + '.nav')
$bsp    = Join-Path $game ('left4dead2\maps\' + $Map + '.bsp')
$runDir = 'D:\L4D2_Work\_r517\_runs\r521_nav'
$toolDir = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool'
New-Item -ItemType Directory -Force -Path $runDir | Out-Null

# 闸门：进程与端口必须干净
$procs = @(Get-Process left4dead2 -ErrorAction SilentlyContinue)
if ($procs.Count -gt 0) { Write-Output "ABORT 已有实例 $($procs.Id -join ',')"; exit 2 }

$navBefore = if (Test-Path -LiteralPath $nav) { (Get-Item -LiteralPath $nav) } else { $null }
Write-Output ("NAV_BEFORE bytes={0} mtime={1}" -f $navBefore.Length, $navBefore.LastWriteTime)
Write-Output ("BSP bytes={0} mtime={1}" -f (Get-Item -LiteralPath $bsp).Length, (Get-Item -LiteralPath $bsp).LastWriteTime)

# 旧日志改名留档，避免新旧标记混在一份里
if (Test-Path -LiteralPath $log) { Move-Item -LiteralPath $log -Destination (Join-Path $runDir 'c32_nav_console_prev.log') -Force }

$args = @('-console', '-condebug', '-novid', '-windowed', '-noborder', '-w', '1600', '-h', '900',
          '+sv_lan', '1', '+sv_cheats', '1', '+nav_quicksave', '0', '+nav_max_view_distance', '2000',
          '+map', $Map, 'coop', '+sv_cheats', '1', '+nav_generate')
$pi = Start-Process -FilePath $exe -ArgumentList $args -PassThru
$pid0 = $pi.Id
Write-Output "STARTED pid=$pid0 map=$Map"

# 轮询：一边看日志关键行，一边看 NAV 是否已落盘
$t0 = Get-Date
$done = $false
$lastLen = -1
while (((Get-Date) - $t0).TotalSeconds -lt $WaitSeconds) {
    Start-Sleep -Seconds 20
    $elapsed = [int](((Get-Date) - $t0).TotalSeconds)
    if (Test-Path -LiteralPath $log) {
        $len = (Get-Item -LiteralPath $log).Length
        $hits = Select-String -LiteralPath $log -Pattern 'Navigation map|generated|Generating|nav_generate|Cannot|error|Failed' -ErrorAction SilentlyContinue |
                Select-Object -Last 3
        $mark = ($hits | ForEach-Object { $_.Line.Trim() }) -join ' | '
        Write-Output ("t={0}s log={1}B {2}" -f $elapsed, $len, $mark)
        if ($mark -match 'Navigation map .* (generated|saved)') { $done = $true; break }
        $lastLen = $len
    }
    if (-not (Get-Process -Id $pid0 -ErrorAction SilentlyContinue)) { Write-Output "进程已退出 t=$elapsed"; break }
}

# 生成完就软停（让引擎走正常退出路径，避免半成品）
$still = Get-Process -Id $pid0 -ErrorAction SilentlyContinue
if ($still) {
    & (Join-Path $toolDir 'r519_stop_instance.ps1') -GamePid $pid0 -RunDir $runDir 2>&1 | Select-Object -Last 3 | ForEach-Object { "STOP: $_" }
} else { Write-Output 'STOP: 进程已自行退出' }

$logCopy = Join-Path $runDir 'c32_nav_console.log'
if (Test-Path -LiteralPath $log) { Copy-Item -LiteralPath $log -Destination $logCopy -Force }

$navAfter = if (Test-Path -LiteralPath $nav) { (Get-Item -LiteralPath $nav) } else { $null }
$changed = ($navAfter -ne $null) -and ($navBefore -eq $null -or $navAfter.LastWriteTime -ne $navBefore.LastWriteTime)

$audit = ''
if ($navAfter -and $navAfter.Length -gt 3MB) {
    $audit = (py -3 (Join-Path $toolDir 'r494_nav_conn_audit.py') $nav 2>&1 | Select-Object -First 6) -join "`n"
}

$status = [pscustomobject]@{
    map = $Map; pid = $pid0; marker_seen = $done
    nav_before_bytes = $(if ($navBefore) { $navBefore.Length } else { 0 })
    nav_after_bytes  = $(if ($navAfter) { $navAfter.Length } else { 0 })
    nav_changed      = $changed
    nav_after_mtime  = $(if ($navAfter) { $navAfter.LastWriteTime.ToString('s') } else { '' })
    console_log      = $logCopy
    audit_head       = $audit
}
$status | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $runDir 'status.json') -Encoding utf8
$status | ConvertTo-Json -Depth 4

