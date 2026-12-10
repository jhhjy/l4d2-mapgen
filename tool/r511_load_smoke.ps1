# =====================================================================
# tool/r511_load_smoke.ps1 —— 只验「图能不能进游戏」，不生成 NAV、不发任何按键
# =====================================================================
# 为什么单独写：R511 发现 R507 的 LDR→HDR 补齐把版本字写错，15 张图全部
# 被引擎用 Host_Error: Invalid worldlight lump version 顶回主菜单。
# 版本字修好后需要一条不依赖键盘（本机合成键全被吞）的验收入口：
# 装 BSP → 开图 → 看 console 里有没有 "Map: <图名>"，有没有 Host_Error。
# 这条路径纯粹读日志，不需要窗口焦点，也不受桌面锁定影响。
#
# 用法：
#   & tool/r511_load_smoke.ps1 -Maps @('all15_island_c1','all15_highrise_c1')
# 产物：
#   <WorkRoot>\load_smoke.jsonl + 屏幕输出
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string[]]$Maps,
    # 本轮构建产物根（按 <类型>\<图名>.bsp 存放）
    [string]$BuildRoot = 'D:\L4D2_Work\_r511\build',
    # 工作根：结果落这里
    [string]$WorkRoot = 'D:\L4D2_Work\_r511',
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    # 单图等待加载的上限秒数
    [int]$LoadBudgetSec = 150
)

$ErrorActionPreference = 'Stop'
$Game = Join-Path $GameRoot 'left4dead2'
$ConsoleLog = Join-Path $Game 'console.log'
$AddonDir = Join-Path $Game 'addons'
$jsonl = Join-Path $WorkRoot 'load_smoke.jsonl'
New-Item -ItemType Directory -Force -Path $WorkRoot | Out-Null

# 读 console.log 尾部（游戏在写，必须用 FileShare.ReadWrite 打开）
function Get-ConsoleTail([int]$n = 120) {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    try {
        $fs = [System.IO.File]::Open($ConsoleLog, [System.IO.FileMode]::Open,
            [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
        try { $sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::UTF8); $all = $sr.ReadToEnd() }
        finally { $fs.Dispose() }
    } catch { return '' }
    if ([string]::IsNullOrEmpty($all)) { return '' }
    $lines = $all -split "`r?`n"
    if ($lines.Count -le $n) { return ($lines -join "`r`n") }
    return (($lines[($lines.Count - $n)..($lines.Count - 1)]) -join "`r`n")
}

$results = @()
foreach ($map in $Maps) {
    $bsp = Get-ChildItem -LiteralPath $BuildRoot -Recurse -Filter "$map.bsp" -File -ErrorAction SilentlyContinue |
           Select-Object -First 1
    if (-not $bsp) { "SKIP $map（找不到 BSP）"; continue }

    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Copy-Item -LiteralPath $bsp.FullName -Destination (Join-Path $Game "maps\$map.bsp") -Force
    Remove-Item -LiteralPath (Join-Path $Game "maps\$map.nav") -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $ConsoleLog -Force -ErrorAction SilentlyContinue

    # 暂存 addons（避免包内同名 BSP 遮蔽 loose 文件）
    $held = @()
    Get-ChildItem -LiteralPath $AddonDir -Filter '*.vpk' -File -ErrorAction SilentlyContinue | ForEach-Object {
        Move-Item -LiteralPath $_.FullName -Destination ($_.FullName + '.navhold') -Force
        $held += ($_.FullName + '.navhold')
    }

    $t0 = Get-Date
    $nullIn = Join-Path $env:TEMP ("r511smoke_{0}.stdin" -f $map)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    $p = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+map', $map, 'coop'
    ) -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru

    $loaded = $false; $hostErr = ''
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    while ($sw.Elapsed.TotalSeconds -lt $LoadBudgetSec) {
        Start-Sleep -Milliseconds 500
        $tail = Get-ConsoleTail 120
        if ($tail -match [regex]::Escape("Map: $map")) { $loaded = $true; break }
        $m = [regex]::Match($tail, 'Host_Error: [^\r\n]+')
        if ($m.Success) { $hostErr = $m.Value; break }
    }
    $sw.Stop()
    $secs = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)

    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    # 还原 addons、清 loose BSP/NAV（保持游戏目录干净）
    foreach ($h in $held) {
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination ($h -replace '\.navhold$', '') -Force -ErrorAction SilentlyContinue }
    }
    Remove-Item -LiteralPath (Join-Path $Game "maps\$map.bsp") -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $nullIn -Force -ErrorAction SilentlyContinue

    $row = [ordered]@{
        map       = $map
        loaded    = $loaded
        host_error= $hostErr
        elapsed_s = $secs
        bsp_bytes = $bsp.Length
    }
    ($row | ConvertTo-Json -Compress) | Add-Content -LiteralPath $jsonl -Encoding utf8
    $results += [pscustomobject]$row
    "SMOKE $map loaded=$loaded host_error='$hostErr' ${secs}s"
}
"=== 汇总 ==="
$results | Format-Table map, loaded, host_error, elapsed_s -AutoSize | Out-String
