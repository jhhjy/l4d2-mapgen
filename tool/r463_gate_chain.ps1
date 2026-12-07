# -*- coding: utf-8 -*-
# R463：电梯可用性闸门的「可复跑独立链」
#
# 为什么要有这条链：
#   R462 的 r462_nav_gate.py 已经能用 NAV 证据判一部电梯能不能用，但它是「事后体检」——
#   体检出不可用之后，还得人工重编 VMF、重跑 navgen 才能把告警压回 0。
#   本脚本把这一段固定成一条链：编译 → navgen → NAV 体检 → 判 drop 则就地删并重编重跑
#   → 最后核对 navgen 日志里电梯告警是否为 0。跑完只留一份 JSON 报告。
#
# 三条硬约束（与 r88 协议一致）：
#   1. 一次只跑一个编译、一次只启一个游戏实例（本链串行，绝不起第二个）；
#   2. 任何一步失败立即中止并保留现场（不吞错、不硬补）；
#   3. 结束时无论成败，都必须把 addons 下被临时改名的 *.vpk.navhold 还原成 *.vpk，
#      否则游戏会看不到战役包（R462 收口时踩过这个坑）。
#
# 用法（建议脱离前台运行，整链约 15–30 分钟）：
#   pwsh -NoProfile -File tool\r463_gate_chain.ps1 -Vmf <绝对路径.vmf> [-MapName <图名>]
#        [-WorkDir D:\L4D2_Work\R463_gen] [-WaitSeconds 200] [-MaxGatePasses 1]

param(
    [Parameter(Mandatory = $true)][string]$Vmf,
    [string]$MapName = '',
    [string]$WorkDir = 'D:\L4D2_Work\R463_gen',
    [int]$WaitSeconds = 200,          # 单次 navgen 的最长等待秒数（整链会跑 1~2 次）
    [int]$MaxGatePasses = 1,          # 体检判 drop 后允许「删 + 重编 + 重跑」的最大次数
    [string]$ProjectRoot = 'C:\Users\<user>\Documents\agent-workspace\default-workspace',
    [string]$Python = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe',
    [string]$Round = 'R464'           # 报告里记录的轮次号（R464 起参数化：原先写死 'R463'，跨轮复用会标错）
)

$ErrorActionPreference = 'Stop'

# ---------- 基础工具 ----------
$script:logPath = Join-Path $WorkDir 'chain.log'

function Log([string]$msg) {
    # 统一日志：带时间戳，同时写文件与标准输出（脱离前台运行时靠文件追进度）
    $line = '[{0}] {1}' -f (Get-Date -Format 'HH:mm:ss'), $msg
    Write-Host $line
    Add-Content -LiteralPath $script:logPath -Value $line -Encoding UTF8
}

function Assert-File([string]$path, [string]$what) {
    if (-not (Test-Path -LiteralPath $path)) { throw "$what 不存在：$path" }
    $item = Get-Item -LiteralPath $path
    Log ("  {0} 就绪：{1} B" -f $what, $item.Length)
    return $item
}

function Get-Sha([string]$path) {
    return (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
}

function Restore-Navholds {
    # 安全网：nav_generate_map.ps1 会把 addons 下 VPK 临时改成 .navhold 再还原；
    # 若它被强杀/超时打断，这里兜底还原，避免游戏丢失战役包。
    $addons = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons'
    if (-not (Test-Path -LiteralPath $addons)) { return }
    $holds = Get-ChildItem -LiteralPath $addons -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue
    if (-not $holds) { return }
    Log "  ⚠ 发现 $($holds.Count) 个 .navhold，开始兜底还原"
    foreach ($h in $holds) {
        $dst = Join-Path $addons ($h.Name -replace '\.navhold$', '')
        Move-Item -LiteralPath $h.FullName -Destination $dst -Force
    }
    Log "  已还原 $($holds.Count) 个 VPK"
}

function Count-ElevatorWarnings([string]$logFile) {
    # 统计一次 navgen 日志里的电梯告警口径（与 R460 判「不可用」用的引擎输出一致）
    if (-not (Test-Path -LiteralPath $logFile)) { return @{ floor = -1; noMatch = -1 } }
    $text = Get-Content -LiteralPath $logFile -Encoding UTF8
    $floor = ($text | Select-String -Pattern 'Floor ').Count
    $noMatch = ($text | Select-String -Pattern 'no matching navigation areas').Count
    return @{ floor = $floor; noMatch = $noMatch }
}

# ---------- 开工准备 ----------
New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null
if (Test-Path -LiteralPath $script:logPath) { Remove-Item -LiteralPath $script:logPath -Force }
$chainStart = Get-Date          # 本轮起点：收尾只认这之后生成的 navgen 日志，防止拿旧日志冒充证据
Log "===== R463 闸门链开始 ====="
Log "输入 VMF：$Vmf"

if (-not (Test-Path -LiteralPath $Vmf)) { throw "输入 VMF 不存在：$Vmf" }
$src = Get-Item -LiteralPath $Vmf
$MapName = if ($MapName) { $MapName } else { [System.IO.Path]::GetFileNameWithoutExtension($src.Name) }
Log "图名：$MapName"

# 开工先兜底一次上一次可能残留的 .navhold
Restore-Navholds

# 统一把工作副本放到 WorkDir，避免误改源文件
$workVmf = Join-Path $WorkDir "$MapName.vmf"
$backupDir = Join-Path $WorkDir 'backup'
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
$origBak = Join-Path $backupDir "$MapName.orig.vmf"
Copy-Item -LiteralPath $src.FullName -Destination $origBak -Force
Copy-Item -LiteralPath $src.FullName -Destination $workVmf -Force
Log "已备份原始 VMF → $origBak"

$shaIn = Get-Sha $workVmf
$bytesIn = (Get-Item -LiteralPath $workVmf).Length

$compileScript = Join-Path $ProjectRoot 'tool\r438_compile_all15.ps1'
$navgenScript = Join-Path $ProjectRoot 'tool\nav_generate_map.ps1'
$gateScript = Join-Path $ProjectRoot 'tool\r462_nav_gate.py'
foreach ($s in @($compileScript, $navgenScript, $gateScript)) { Assert-File $s '依赖脚本' | Out-Null }

# 报告骨架（每步都往里填，失败也保留已填内容）
$report = [ordered]@{
    round = $Round
    map = $MapName
    work_vmf = $workVmf
    bytes_in = $bytesIn
    sha256_in = $shaIn
    compiles = 0
    navgens = 0
    gate_checks = @()
    dropped = $false
    bsps = @()
    navs = @()
    final_elevator_warnings = $null
    result = 'unknown'
    ended_at = $null
}
$reportPath = Join-Path $ProjectRoot ("reports\r463_gate_chain_$MapName.json")

# ---------- 主循环：编译 → navgen → 体检（必要时删电梯再走一圈） ----------
# 整段包在 try/finally 里：无论抛错还是正常结束，finally 都必须还原 addons 的 VPK。
try {
$pass = 0
$gateApplied = $false
while ($true) {
    $pass++
    Log "----- 第 $pass 轮：编译 -----"

    # 1) 编译（vbsp → vvis -fast → vrad -fast -both），退出码全 0 才算过
    & pwsh -NoProfile -File $compileScript -VmfList $workVmf -Threads 1 *>> $script:logPath
    $compileExit = $LASTEXITCODE
    $bsp = Join-Path $WorkDir "$MapName.bsp"
    Assert-File $bsp 'BSP' | Out-Null
    $report.compiles++
    $report.bsps += (Get-Item -LiteralPath $bsp).Length
    Log "  编译退出=$compileExit，BSP=$((Get-Item -LiteralPath $bsp).Length) B"

    # 2) navgen（会临时改 addons 并可能自动重跑第二遍对齐）
    #    必须带 -Force：nav_generate_map.ps1 看到工程侧已有 NAV 会直接拒绝重建，
    #    而本链每一轮都要的是「这一轮几何的 NAV」，旧 NAV 一律作废（脚本自己会先备份成 .bak-*）
    Log "----- 第 $pass 轮：navgen -----"
    & pwsh -NoProfile -File $navgenScript -Map $MapName -BspPath $bsp -WaitSeconds $WaitSeconds -Force *>> $script:logPath
    $navExit = $LASTEXITCODE
    if ($navExit -ne 0) { throw "navgen 失败（退出码=$navExit），链条中止；见 $script:logPath" }
    $nav = Join-Path $WorkDir "$MapName.nav"
    $navItem = Assert-File $nav 'NAV'
    if ($navItem.LastWriteTime -lt $chainStart) { throw "NAV 不是本轮生成的（时间戳早于链条起点），不能当证据" }
    $report.navgens++
    $report.navs += (Get-Item -LiteralPath $nav).Length
    Log "  navgen 退出=$navExit，NAV=$((Get-Item -LiteralPath $nav).Length) B"

    # 3) NAV 证据体检：0=放行 / 3=有不可用电梯（待删）/ 其它=真失败
    Log "----- 第 $pass 轮：NAV 证据体检 -----"
    $repThis = Join-Path $WorkDir "gate_pass$pass.json"
    & $Python $gateScript $workVmf --nav $nav --report $repThis *>> $script:logPath
    $gateExit = $LASTEXITCODE
    Log "  体检退出码=$gateExit（0=可用/无电梯，3=有不可用）"

    $gateInfo = @{ pass = $pass; exit = $gateExit; report = $repThis }
    if (Test-Path -LiteralPath $repThis) {
        $j = Get-Content -LiteralPath $repThis -Encoding UTF8 -Raw | ConvertFrom-Json
        $gateInfo.result = $j.result
        $gateInfo.elevators = @($j.elevators | ForEach-Object {
            [ordered]@{
                name = $_.name; verdict = $_.verdict; decision = $_.decision
                bottom = $_.bottom_matching; top = $_.top_matching
                z_bottom = $_.z_bottom; z_top = $_.z_top
            }
        })
    }
    $report.gate_checks += $gateInfo

    if ($gateExit -eq 0) {
        Log "  ✔ 闸门放行，无需删电梯"
        break
    }
    if ($gateExit -eq 3) {
        if ($gateApplied -or $pass -gt $MaxGatePasses) {
            throw '体检仍判不可用，但已达重试上限（MaxGatePasses）；请人工看 gate_pass 报告'
        }
        # 4) 真删：按 r461 同口径整组移除，然后重编重跑
        Log "----- 发现不可用电梯：执行整组移除 -----"
        $preDrop = Join-Path $backupDir "$MapName.before_gate.vmf"
        Copy-Item -LiteralPath $workVmf -Destination $preDrop -Force
        & $Python $gateScript $workVmf --nav $nav --apply --out $workVmf --report (Join-Path $WorkDir 'gate_apply.json') *>> $script:logPath
        if ($LASTEXITCODE -ne 0) { throw "闸门 --apply 失败，退出码=$LASTEXITCODE" }
        $report.dropped = $true
        $gateApplied = $true
        Log "  已删电梯并重写 VMF（删前备份：$preDrop），进入下一轮重编重跑"
        continue
    }
    throw "体检异常退出码=$gateExit，中止"
}

# ---------- 收尾核对 ----------
Log "----- 收尾：核对最后两遍 navgen 日志的电梯告警 -----"
$navLogs = Get-ChildItem -LiteralPath (Join-Path $ProjectRoot 'reports') -Filter "navgen_${MapName}_*.log" -ErrorAction SilentlyContinue |
    Where-Object { $_.LastWriteTime -gt $chainStart } |
    Sort-Object LastWriteTime | Select-Object -Last 2
if (-not $navLogs -or $navLogs.Count -eq 0) { throw '本轮没有产生任何 navgen 日志，无法核对电梯告警（不允许用旧日志充数）' }
$checks = @()
$sumFloor = 0
$sumNoMatch = 0
foreach ($nl in $navLogs) {
    $c = Count-ElevatorWarnings $nl.FullName
    $checks += [ordered]@{ log = $nl.Name; floor_lines = $c.floor; no_matching = $c.noMatch }
    $sumFloor += $c.floor
    $sumNoMatch += $c.noMatch
    Log ("  {0}：Floor={1}，no_matching={2}" -f $nl.Name, $c.floor, $c.noMatch)
}
$report.final_elevator_warnings = $checks
# 注意：不能对 [ordered] 哈希表用 Measure-Object -Property（读不到键，Sum 恒为 $null，
# 会让「0 告警」也误判成 pass_with_warnings），这里用累加器自己求和
$report.result = if ($sumFloor -eq 0 -and $sumNoMatch -eq 0 -and $checks.Count -gt 0) { 'pass_clean' } else { 'pass_with_warnings' }

$report.ended_at = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
$report.bytes_out = (Get-Item -LiteralPath $workVmf).Length
$report.sha256_out = Get-Sha $workVmf
$report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $reportPath -Encoding UTF8
Log "报告 → $reportPath"
Log ("结果：{0}；VMF {1}→{2} B（{3}），编译 {4} 次、navgen {5} 次、删电梯={6}" -f `
    $report.result, $bytesIn, $report.bytes_out, `
    ($(if ($report.dropped) { '含删除' } else { '零改动' })), $report.compiles, $report.navgens, $report.dropped)

# 还原动作统一放到 finally 里做，这里只打结束标记
Log "===== R463 闸门链结束 ====="

}
catch {
    # 失败也把当前进度写进报告，便于下一轮定位；然后原样抛出，不吞错
    Log "✘ 链中断：$($_.Exception.Message)"
    $report.result = 'failed: ' + $_.Exception.Message
    $report.ended_at = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
    $report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $reportPath -Encoding UTF8
    throw
}
finally {
    # 唯一的强制收尾：把被 navgen 改名/或被打断遗留的 *.vpk.navhold 还原成 *.vpk
    Restore-Navholds
}
