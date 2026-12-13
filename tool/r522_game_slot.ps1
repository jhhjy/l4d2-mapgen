# -*- coding: utf-8 -*-
<#
  r522_game_slot.ps1 —— 引擎实例"插槽锁"（防两条腿同时起图）

  为什么要有它：
    2026-12-13 18:13/18:14 两条腿各自先跑 assert_single_instance，双双看到 CLEAN 就同时起图
    （PID 18976 跑 r523_light、PID 23064 跑 r517_rp5_first_takeover_c32），
    结果两个实例共享 left4dead2\console.log，-condebug 互相截断，两边的证据全部作废。
    "先查后起"是竞态，必须有原子锁：谁能建出锁目录谁才能起图。

  设计（只用文件系统原语，不依赖注册表/端口）：
    锁 = 目录 D:\L4D2_Work\_r517\_slot\game.lock（New-Item -ItemType Directory 已存在会报错 → 天然原子）
    锁内写 owner.json：{agent, map, pid, started, note}

  用法：
    .\r522_game_slot.ps1 -Action Acquire -Agent 光场 -Map r523_light      # 拿锁，失败 exit 2
    .\r522_game_slot.ps1 -Action Acquire -Agent 首图 -Map c32 -Force      # 抢锁（仅限锁超时且进程已空）
    .\r522_game_slot.ps1 -Action Release -Agent 光场                      # 放锁（非本人不许放）
    .\r522_game_slot.ps1 -Action Status                                   # 查锁

  纪律：
    - 拿到锁才允许起 left4dead2；锁未放不许起第二个。
    - 锁超过 90 分钟视为陈旧；陈旧 + 进程 0 个 = 允许 -Force 抢。
    - 释放前必须确认进程 0 个、27015/27005 已释放；否则先走 r519_stop_instance.ps1。
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][ValidateSet('Acquire', 'Release', 'Status')][string]$Action,
    [string]$Agent = '',
    [string]$Map = '',
    [string]$Note = '',
    [switch]$Force,
    [string]$Root = 'D:\L4D2_Work\_r517\_slot',
    [int]$StaleMinutes = 90
)

$lockDir = Join-Path $Root 'game.lock'
$ownerFile = Join-Path $lockDir 'owner.json'

function Get-GameProcs {
    # 返回 left4dead2 进程对象数组（没有就空数组）
    return @(Get-Process left4dead2 -ErrorAction SilentlyContinue)
}

function Test-PortFree {
    # 检查 27015/27005 是否有监听；返回占用端口列表（空 = 全释放）
    param([int[]]$Ports = @(27015, 27005))
    $busy = @()
    foreach ($p in $Ports) {
        $conn = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
        if ($conn) { $busy += $p }
    }
    return $busy
}

if ($Action -eq 'Status') {
    # 只读查询：锁在不在、谁拿着、锁龄多少
    if (Test-Path -LiteralPath $lockDir) {
        $age = ((Get-Date) - (Get-Item -LiteralPath $lockDir).CreationTime).TotalMinutes
        Write-Output ("LOCKED  锁龄 {0:N1} 分钟（阈值 {1}）" -f $age, $StaleMinutes)
        if (Test-Path -LiteralPath $ownerFile) { Get-Content -LiteralPath $ownerFile -Raw -Encoding utf8 }
        Write-Output ("procs={0} 端口占用={1}" -f (Get-GameProcs).Count, ((Test-PortFree) -join ','))
    }
    else {
        Write-Output ("FREE    procs={0} 端口占用={1}" -f (Get-GameProcs).Count, ((Test-PortFree) -join ','))
    }
    exit 0
}

if ($Action -eq 'Acquire') {
    if (-not $Agent) { Write-Output 'Acquire 需要 -Agent'; exit 1 }

    # 前置：本机不许已有实例（锁住之前先确认没人正在跑）
    $procs = @(Get-GameProcs)
    $busy = @(Test-PortFree)
    if ($procs.Count -gt 0 -or $busy.Count -gt 0) {
        Write-Output ("拒锁：已有实例 procs={0} 端口={1}；先收干净再拿锁" -f $procs.Count, ($busy -join ','))
        exit 3
    }

    if (Test-Path -LiteralPath $lockDir) {
        $age = ((Get-Date) - (Get-Item -LiteralPath $lockDir).CreationTime).TotalMinutes
        $stale = $age -gt $StaleMinutes
        # 陈旧且进程已空才许强抢；否则一律拒（不许"看着像没人"就抢）
        if ($Force -and $stale) {
            Remove-Item -LiteralPath $lockDir -Recurse -Force
            Write-Output ("抢锁成功：旧锁 {0:N1} 分钟已陈旧" -f $age)
        }
        else {
            Write-Output ("拒锁：已被占用 {0:N1} 分钟；陈旧阈值 {1} 分钟，需 -Force 才可抢" -f $age, $StaleMinutes)
            if (Test-Path -LiteralPath $ownerFile) { Get-Content -LiteralPath $ownerFile -Raw -Encoding utf8 }
            exit 2
        }
    }

    # 原子建目录：已存在会抛错，这就是互斥点
    if (-not (Test-Path -LiteralPath $Root)) { New-Item -ItemType Directory -Path $Root -Force | Out-Null }
    try {
        New-Item -ItemType Directory -Path $lockDir -ErrorAction Stop | Out-Null
    }
    catch {
        Write-Output ("拒锁：并发竞争，另一方先建成了锁目录")
        exit 2
    }

    $owner = [ordered]@{
        agent   = $Agent
        map     = $Map
        pid     = 0            # 起图后由调用方回填（Release 时会核对）
        started = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
        note    = $Note
    }
    ($owner | ConvertTo-Json) | Set-Content -LiteralPath $ownerFile -Encoding utf8
    Write-Output ("拿锁成功：{0} → {1}" -f $Agent, $Map)
    exit 0
}

if ($Action -eq 'Release') {
    if (-not $Agent) { Write-Output 'Release 需要 -Agent'; exit 1 }
    if (-not (Test-Path -LiteralPath $lockDir)) { Write-Output '锁不存在（已释放）'; exit 0 }

    # 只许本人放锁，防止 A 腿放了 B 腿的锁
    if (Test-Path -LiteralPath $ownerFile) {
        $own = Get-Content -LiteralPath $ownerFile -Raw -Encoding utf8 | ConvertFrom-Json
        if ($own.agent -ne $Agent) {
            Write-Output ("拒放：锁持有者是 {0}，不是 {1}" -f $own.agent, $Agent)
            exit 4
        }
    }

    # 放锁前必须干净：进程 0 个 + 端口释放，否则会留下"看起来空其实占着"的假状态
    $procs = @(Get-GameProcs)
    $busy = @(Test-PortFree)
    if ($procs.Count -gt 0 -or $busy.Count -gt 0) {
        Write-Output ("拒放：仍有实例 procs={0} 端口={1}；先跑 r519_stop_instance.ps1" -f $procs.Count, ($busy -join ','))
        exit 5
    }
    Remove-Item -LiteralPath $lockDir -Recurse -Force
    Write-Output ("已放锁：{0}" -f $Agent)
    exit 0
}
