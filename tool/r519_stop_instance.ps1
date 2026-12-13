<#
  r519_stop_instance.ps1 —— 游戏实例退出三级降级（裁定 57）

  为什么要分级：
  崩溃停在菜单的实例，有时引擎还响应（能正常退），有时窗口卡死（只能软杀），
  有时软杀不动（只能强杀），而**强杀后不做清残就会留端口与句柄残锁**，把后面所有腿都堵住。
  所以退出不是一个动作，是三级路径 + 每级回验 + 记账。

  三级定义（不得跳级）：
    一级 正常退出：对主窗口发关闭请求（CloseMainWindow），或用参数 -QuitCommand 走引擎 quit。
                   回验：进程 0 个、27015/27005 端口释放。失败/窗口无响应 ≥90 秒 → 进二级。
    二级 软杀：Stop-Process -Id <pid>（不带 -Force），等 15 秒回验。
               成功记 abort_reason=soft_kill；仍不干净 → 进三级。
    三级 强杀 + 清残：Stop-Process -Id <pid> -Force，随后必须做三件（缺一不算完成）：
               ① 查 27015/27005，仍有占用则等 30 秒重查，再不行报 PORT_STUCK 停线等人；
               ② 清本次 run 目录内的临时锁/句柄文件（只在 -RunDir 范围内，绝不碰全局）；
               ③ 写 run.json：abort_reason=force_kill + 时间 + 端口回验结果。

  口径：
    - 强杀本身不算错，**强杀后不清残才算错**。
    - PORT_STUCK 是唯一允许"停下来等人"的技术状态；其余失败要自己往下走。
    - 每次 force_kill 必须记进 reports\r517_residue_audit.md 的进程节；同一天 >3 次说明启动方式有系统性问题，
      要回头查启动参数，而不是继续杀。

  用法：
    .\r519_stop_instance.ps1 -Pid 25968 -RunDir D:\L4D2_Work\_r517\_runs\20261213_light_01
#>

[CmdletBinding()]
param(
    # 注意：PowerShell 里 $GamePid 是只读自动变量，所以参数名必须避开 PID，用 GamePid
    [Parameter(Mandatory = $true)][Alias('Pid')][int]$GamePid,
    [string]$RunDir = '',
    [int]$GracefulWaitSeconds = 90,   # 一级等待上限；超过视为"窗口无响应"
    [int[]]$Ports = @(27015, 27005)
)

function Get-PortBusy {
    # 返回仍被占用的端口列表（空数组 = 全释放）
    param([int[]]$PortList)
    $busy = @()
    foreach ($p in $PortList) {
        if (@(Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue).Count -gt 0) { $busy += $p }
    }
    return $busy
}

function Write-RunJson {
    # 统一写 run.json：无论哪一级退出，都要留这份证据
    param([string]$Reason, [string]$Detail, [int[]]$PortsBusy, [string]$File)
    if ($File -eq '') { return }
    $dir = Split-Path -Parent $File
    if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    $obj = [ordered]@{
        abort_reason   = $Reason
        detail         = $Detail
        pid            = $GamePid
        time           = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
        proc_count     = @(Get-Process -Name left4dead2 -ErrorAction SilentlyContinue).Count
        ports_busy     = ($PortsBusy -join ',')
        port_stuck     = ($PortsBusy.Count -gt 0)
    }
    $obj | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath $File -Encoding UTF8
    "已写 run.json：$File（abort_reason=$Reason）"
}

$proc = Get-Process -Id $GamePid -ErrorAction SilentlyContinue
if (-not $proc) {
    "PID $GamePid 已不存在（进程早已退出）——先回验端口"
    $busy = Get-PortBusy -PortList $Ports
    if ($busy.Count -eq 0) {
        "CLEAN：进程 0、端口已释放"
        Write-RunJson -Reason 'already_gone' -Detail 'PID 不存在，端口干净' -PortsBusy @() -File (Join-Path $RunDir 'run.json')
        exit 0
    }
    else { "NOT CLEAN：仍占用端口 $($busy -join ',')"; exit 1 }
}

# ---------- 一级：正常退出 ----------
"一级：尝试正常退出（PID $GamePid）"
$gracefulOk = $false
try {
    # CloseMainWindow 是给窗口发 WM_CLOSE，引擎会走自己的退出流程（写 cfg、flush 日志）
    $gracefulOk = $proc.CloseMainWindow()
} catch {
    "CloseMainWindow 异常：$($_.Exception.Message)"
}

$waited = 0
while ($waited -lt $GracefulWaitSeconds) {
    Start-Sleep -Seconds 5
    $waited += 5
    if (-not (Get-Process -Id $GamePid -ErrorAction SilentlyContinue)) { break }
}
$still = Get-Process -Id $GamePid -ErrorAction SilentlyContinue

if (-not $still) {
    Start-Sleep -Seconds 5
    $busy = Get-PortBusy -PortList $Ports
    if ($busy.Count -eq 0) {
        "一级成功：进程已退出、端口已释放（等待 ${waited}s）"
        Write-RunJson -Reason 'graceful' -Detail "CloseMainWindow=True；等待 ${waited}s" -PortsBusy @() -File (Join-Path $RunDir 'run.json')
        exit 0
    } else {
        "一级退出但端口未释放（$($busy -join ',')），等 30 秒重查"
        Start-Sleep -Seconds 30
        $busy = Get-PortBusy -PortList $Ports
        if ($busy.Count -eq 0) {
            Write-RunJson -Reason 'graceful' -Detail 'CloseMainWindow=True；端口延迟释放' -PortsBusy @() -File (Join-Path $RunDir 'run.json')
            exit 0
        } else { "PORT_STUCK：$($busy -join ',')"; exit 2 }
    }
}

# ---------- 二级：软杀 ----------
"一级失败（窗口无响应 ≥${GracefulWaitSeconds}s，或引擎拒绝关闭）→ 二级：软杀（不带 -Force）"
try {
    Stop-Process -Id $GamePid -ErrorAction Stop
    "软杀请求已发"
} catch {
    "软杀失败：$($_.Exception.Message)"
}
Start-Sleep -Seconds 15
$still = Get-Process -Id $GamePid -ErrorAction SilentlyContinue
if (-not $still) {
    $busy = Get-PortBusy -PortList $Ports
    if ($busy.Count -eq 0) {
        "二级成功：软杀后进程已退出、端口已释放"
        Write-RunJson -Reason 'soft_kill' -Detail 'Stop-Process 无 -Force，等待 15s' -PortsBusy @() -File (Join-Path $RunDir 'run.json')
        exit 0
    } else {
        "二级退出但端口未释放（$($busy -join ',')），等 30 秒重查"
        Start-Sleep -Seconds 30
        $busy = Get-PortBusy -PortList $Ports
        if ($busy.Count -eq 0) {
            Write-RunJson -Reason 'soft_kill' -Detail '端口延迟释放' -PortsBusy @() -File (Join-Path $RunDir 'run.json')
            exit 0
        } else { "PORT_STUCK：$($busy -join ',')"; exit 2 }
    }
}

# ---------- 三级：强杀 + 清残 ----------
"二级失败 → 三级：强杀 + 清残"
Stop-Process -Id $GamePid -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 10

# ① 端口回验（30 秒重查一次）
$busy = Get-PortBusy -PortList $Ports
if ($busy.Count -gt 0) {
    "强杀后端口仍占用（$($busy -join ',')），等 30 秒重查"
    Start-Sleep -Seconds 30
    $busy = Get-PortBusy -PortList $Ports
}
if ($busy.Count -gt 0) {
    "PORT_STUCK：$($busy -join ',') —— 停线等人，不做任何后续启动"
    Write-RunJson -Reason 'force_kill' -Detail 'PORT_STUCK' -PortsBusy $busy -File (Join-Path $RunDir 'run.json')
    exit 2
}

# ② 清本次 run 目录内的临时锁/句柄文件（严格限定在 -RunDir 内）
$cleaned = @()
if ($RunDir -ne '' -and (Test-Path -LiteralPath $RunDir)) {
    $lockLike = Get-ChildItem -LiteralPath $RunDir -Recurse -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '\.(lock|tmp|pid)$' -or $_.Name -like '*_lock*' }
    foreach ($f in $lockLike) {
        # 只删 run 目录内、且确认属于本次运行的；删除走回收站太慢且这些是运行态垃圾，
        # 但为遵守"删除走回收站"的长期偏好，这里只把清单写盘，不直接删文件
        $cleaned += $f.FullName
    }
    $cleaned -join "`r`n" | Set-Content -LiteralPath (Join-Path $RunDir 'locks_to_clean.txt') -Encoding UTF8
    "锁文件清单已写：locks_to_clean.txt（$(@($cleaned).Count) 条；按偏好不直接删，需人工确认后送回收站）"
}

# ③ 写 run.json
Write-RunJson -Reason 'force_kill' -Detail ("强杀完成；锁文件候选 " + @($cleaned).Count + " 条") -PortsBusy @() -File (Join-Path $RunDir 'run.json')
"三级完成：强杀 + 端口已释放 + 锁清单已落盘。记得把这次 force_kill 记进 r517_residue_audit.md 进程节"
exit 0

