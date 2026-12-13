# -*- coding: utf-8 -*-
<#
  r521_run_lightab.ps1 —— 跑「光档 A/B」两张确定性测试图，全程单实例、零键控、带双证

  为什么要脚本：这轮之前的教训是"人手连着起、日志互相截断"。这里把顺序写死：
    1) 确认 0 个 left4dead2 进程、27015/27005 空闲；
    2) 把上一轮的 console.log 改名留档（避免新旧标记混在一份日志里，双证失效）；
    3) 只起一个实例，命令行前置 +sv_cheats 1（cfg 路径会被 Host_NewGame 重置，只有命令行形态生效）；
    4) 轮询日志等本图的 <TAG>_DONE 标记，超时就按超时记账，不猜；
    5) 用 r519_stop_instance.ps1 -GamePid 三级降级软停（禁 taskkill 硬杀）；
    6) 统计本轮新增 jpeg 数量 + 像素机械指标（r521_stats.py）。

  产物：D:\L4D2_Work\_r517\_runs\r521_lightab\<tag>_console.log、<tag>_shots.json、status.json
#>
param(
    [Parameter(Mandatory = $true)][ValidateSet('a', 'b')][string]$Tag,
    [int]$WaitDoneSeconds = 150
)

$ErrorActionPreference = 'Continue'
$game   = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$exe    = Join-Path $game 'left4dead2.exe'
$log    = Join-Path $game 'left4dead2\console.log'
$shots  = Join-Path $game 'left4dead2\screenshots'
$runDir = 'D:\L4D2_Work\_r517\_runs\r521_lightab'
$toolDir = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool'
New-Item -ItemType Directory -Force -Path $runDir | Out-Null

$MARK = $Tag.ToUpper() + '_DONE'

# ---- 闸门 1：进程与端口必须干净 ----
$procs = @(Get-Process left4dead2 -ErrorAction SilentlyContinue)
if ($procs.Count -gt 0) {
    Write-Output "ABORT 已有实例：$($procs.Count) 个，PID=$($procs.Id -join ',')"
    exit 2
}
$busy = @()
foreach ($p in @(27015, 27005)) {
    if (Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue) { $busy += $p }
}
if ($busy.Count -gt 0) { Write-Output "ABORT 端口占用：$($busy -join ',')"; exit 2 }

# ---- 闸门 2：日志改名留档（本轮标记必须只出现在新日志里）----
if (Test-Path -LiteralPath $log) {
    Move-Item -LiteralPath $log -Destination (Join-Path $runDir ("{0}_console_prev.log" -f $Tag)) -Force
}

# ---- 起图（单实例、零键控）----
$before = @(Get-ChildItem -LiteralPath $shots -Filter '*.jpg' -ErrorAction SilentlyContinue)
$beforeNames = $before | ForEach-Object { $_.Name }

$args = @('-console', '-condebug', '-novid', '-windowed', '-noborder', '-w', '1920', '-h', '1080',
          '+sv_lan', '1', '+sv_cheats', '1', '+map', ('r521_light' + $Tag))
$pi = Start-Process -FilePath $exe -ArgumentList $args -PassThru
$pid0 = $pi.Id
Write-Output "STARTED map=r521_light$Tag pid=$pid0"

# ---- 等标记 ----
$t0 = Get-Date
$hit = $false
while (((Get-Date) - $t0).TotalSeconds -lt $WaitDoneSeconds) {
    Start-Sleep -Seconds 3
    if (-not (Test-Path -LiteralPath $log)) { continue }
    $txt = Get-Content -LiteralPath $log -ErrorAction SilentlyContinue
    if ($txt -match [regex]::Escape($MARK)) { $hit = $true; break }
    if (-not (Get-Process -Id $pid0 -ErrorAction SilentlyContinue)) { break }
}
$elapsed = [int](((Get-Date) - $t0).TotalSeconds)

# ---- 收集标记行号（双证之一）----
$logCopy = Join-Path $runDir ("{0}_console.log" -f $Tag)
if (Test-Path -LiteralPath $log) { Copy-Item -LiteralPath $log -Destination $logCopy -Force }
$marks = @()
if (Test-Path -LiteralPath $logCopy) {
    $lines = Get-Content -LiteralPath $logCopy
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match ('^' + [regex]::Escape($Tag.ToUpper()) + '_')) {
            $marks += [pscustomobject]@{ line = $i + 1; text = $lines[$i].Trim() }
        }
    }
}

# ---- 三级降级软停（禁硬杀）----
$still = Get-Process -Id $pid0 -ErrorAction SilentlyContinue
if ($still) {
    & (Join-Path $toolDir 'r519_stop_instance.ps1') -GamePid $pid0 -RunDir $runDir 2>&1 | Select-Object -Last 3 | ForEach-Object { "STOP: $_" }
} else {
    Write-Output 'STOP: 进程已自行退出'
}

# ---- 双证之二：新增截图 ----
$after = @(Get-ChildItem -LiteralPath $shots -Filter '*.jpg' -ErrorAction SilentlyContinue | Where-Object { $beforeNames -notcontains $_.Name })
Write-Output ("NEW_JPEG {0} 张：{1}" -f $after.Count, ($after.Name -join ', '))

$statJson = Join-Path $runDir ("{0}_shots.json" -f $Tag)
if ($after.Count -gt 0) {
    py -3 (Join-Path $toolDir 'r521_stats.py') $shots -o $statJson 2>&1 | Select-Object -Last 12 | ForEach-Object { "STAT: $_" }
} else {
    Write-Output 'STAT: 无新图，跳过统计'
}

$status = [pscustomobject]@{
    tag = $Tag; map = ('r521_light' + $Tag); pid = $pid0
    marker = $MARK; marker_hit = $hit; elapsed_s = $elapsed
    marker_lines = $marks
    new_jpegs = $after.Name
    console_log = $logCopy
    shots_json = $(if ($after.Count -gt 0) { $statJson } else { '' })
    verdict = $(if ($hit -and $after.Count -ge 3) { 'DOUBLE_EVIDENCE_OK' } elseif ($hit) { 'MARKER_ONLY' } else { 'NO_MARKER' })
}
$status | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $runDir ("{0}_status.json" -f $Tag)) -Encoding utf8
$status | ConvertTo-Json -Depth 5
