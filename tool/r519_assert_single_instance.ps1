<# 
  r519_assert_single_instance.ps1 —— 单实例闸门（裁定 56 一类：进程残留治理）

  为什么要有这个脚本：
  本机物理约束是"同一时刻只允许 1 个游戏进程"。以前出现过"图内一个实例 + 崩溃停菜单的残留"并存，
  后面所有进图、编译、导航、拍摄全排队，还分不清是谁占着。开工前必须先过这道闸。

  判据（两条都不干净就不许起游戏）：
    1) left4dead2.exe 进程数必须为 0；
    2) 27015 / 27005 端口必须无 LocalPort 占用（这两种是 Source 本地局的常用口）。

  用法：
    .\r519_assert_single_instance.ps1              # 只检查，干净退出 0，不干净退出 1
    .\r519_assert_single_instance.ps1 -WaitSeconds 600   # 最多等 600 秒（每 30 秒查一次）
    .\r519_assert_single_instance.ps1 -OutFile D:\L4D2_Work\_r517\_runs\<runid>\precheck.json

  纪律：退出游戏一律走正常退出（窗口关闭 / 引擎 quit），禁止 taskkill 硬杀——硬杀会留 Steam 会话与端口残锁。
#>

[CmdletBinding()]
param(
    [int]$WaitSeconds = 0,
    [int[]]$Ports = @(27015, 27005),
    [string]$OutFile = ''
)

function Get-InstanceState {
    # 返回当前状态快照：进程列表 + 端口占用 + 是否干净
    $procs = @(Get-Process -Name left4dead2 -ErrorAction SilentlyContinue)
    $conns = @()
    foreach ($p in $Ports) {
        $conns += @(Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue)
    }
    $reasons = @()
    if ($procs.Count -gt 0) {
        $reasons += ("left4dead2 进程 {0} 个（PID {1}）" -f $procs.Count, (($procs | Select-Object -ExpandProperty Id) -join ','))
    }
    if ($conns.Count -gt 0) {
        $reasons += ("端口占用：{0}" -f (($conns | Select-Object -ExpandProperty LocalPort -Unique) -join ','))
    }
    [pscustomobject]@{
        干净 = ($reasons.Count -eq 0)
        进程数 = $procs.Count
        PID = ($procs | Select-Object -ExpandProperty Id) -join ','
        端口占用 = ($conns | Select-Object -ExpandProperty LocalPort -Unique) -join ','
        原因 = ($reasons -join '；')
        时刻 = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
    }
}

# 主循环：带等待时每 30 秒复查一次（最小等待步长 30 秒，避免忙等）
$deadline = (Get-Date).AddSeconds($WaitSeconds)
do {
    $state = Get-InstanceState
    if ($state.干净) { break }
    if ($WaitSeconds -le 0) { break }
    Start-Sleep -Seconds 30
} while ((Get-Date) -lt $deadline)

$state | Format-List

if ($OutFile -ne '') {
    # 把结果写成 json，供 run.json 汇总引用（每次实验都要留这一条证据）
    $dir = Split-Path -Parent $OutFile
    if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    $state | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath $OutFile -Encoding UTF8
    "已写：$OutFile"
}

if ($state.干净) {
    "CLEAN —— 可以起游戏实例"
    exit 0
} else {
    "NOT CLEAN —— 先处置：{0}" -f $state.原因
    exit 1
}
