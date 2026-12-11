# =====================================================================
# tool/r511_navgen_rcon.ps1 —— 走本地 RCON 的 NAV 生成器（不依赖键盘注入）
# =====================================================================
# 背景：R511 实测本机合成按键被系统吞掉（SendInput 0 事件、keybd_event 无 echo），
#   `+nav_generate` 挂命令行又早于关卡装载；listenserver.cfg / +exec 的 wait 链
#   实测在 Map: 之前就执行完，采样到的是没装载完的世界（全部 spawnpoint 判无效）。
#   本脚本改用「外部 RCON」：等 console 出现 `Map: <图>` 之后，再下发
#   sv_cheats / nav_generate，等 NAV 真正落盘后收工。全程不需要窗口焦点。
#
# 前置：游戏以 +rcon_password 启动；listen server 监听 127.0.0.1:27015。
# 安全：addons 里的 VPK 会遮蔽 maps\ 下的 loose BSP，启动前临时改名 *.vpk.navhold，
#       无论成败都在 finally 里还原（含上一轮被强杀留下的 .navhold 自愈）。
#
# 用法：
#   & tool\r511_navgen_rcon.ps1 -Map all15_island_c1 -BspPath D:\...\all15_island_c1.bsp
# =====================================================================
[CmdletBinding()]
param(
    # 地图名（与 BSP 文件名一致，不含 .bsp）
    [Parameter(Mandatory = $true)][string]$Map,
    # 工程侧 BSP；NAV 生成成功后会写回同目录
    [Parameter(Mandatory = $true)][string]$BspPath,
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    # NAV 落盘的最长等待秒数（大地图可加到 300）
    [int]$WaitSeconds = 240,
    # 生成完保留 maps\ 下的 loose BSP/NAV（默认清理，避免遮蔽 VPK）
    [switch]$KeepLoose,
    # 只做到「RCON 能下发命令」为止，不校验 NAV（排错用）
    [switch]$ProbeOnly
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

$Game = Join-Path $GameRoot 'left4dead2'
$MapsDir = Join-Path $Game 'maps'
$CampaignDir = Join-Path $Game 'maps\campaign'
$AddonDir = Join-Path $Game 'addons'
$ConsoleLog = Join-Path $Game 'console.log'
$GameBsp = Join-Path $MapsDir ($Map + '.bsp')
$GameNav = Join-Path $MapsDir ($Map + '.nav')
$ProjNav = [System.IO.Path]::ChangeExtension($BspPath, '.nav')
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$WorkRoot = 'D:\L4D2_Work\_r511'
New-Item -ItemType Directory -Force -Path $WorkRoot | Out-Null
$OutLog = Join-Path $WorkRoot ("navgen_rcon_{0}_{1}.log" -f $Map, $Stamp)
$RconPw = 'dshnav'

function Say([string]$msg) {
    Write-Host $msg
    $msg | Out-File -LiteralPath $OutLog -Append -Encoding utf8
}

# 读 console.log 尾部若干行；文件不存在就返回空串（不要抛）
function Get-ConsoleTail([int]$lines = 60) {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    try {
        $all = Get-Content -LiteralPath $ConsoleLog -Tail $lines -ErrorAction Stop
        return ($all -join "`n")
    } catch { return '' }
}

# 用 RCON 下发一条命令（返回响应文本；失败抛异常）
function Invoke-Rcon([string]$cmd, [int]$timeoutSec = 10) {
    $out = & (Join-Path $PSScriptRoot 'r511_rcon.ps1') -Password $RconPw -Command $cmd -TimeoutSec $timeoutSec 2>&1
    return ($out -join "`n")
}

$heldVpks = New-Object System.Collections.Generic.List[string]
$gameProc = $null
$ok = $false
try {
    # 0) 单实例闸门：先清残留，避免两个游戏抢 console.log / 端口
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    # 1) addons 自愈 + 记录待移走清单
    foreach ($s in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)) {
        $orig = $s.FullName -replace '\.navhold$', ''
        if (-not (Test-Path -LiteralPath $orig)) { Move-Item -LiteralPath $s.FullName -Destination $orig -Force }
    }
    foreach ($v in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
        $held = $v.FullName + '.navhold'
        Move-Item -LiteralPath $v.FullName -Destination $held -Force
        $heldVpks.Add($held)
    }
    Say ("ADDONS_HELD={0}" -f $heldVpks.Count)

    # 2) 装 BSP、删旧 NAV、清 console.log
    Copy-Item -LiteralPath $BspPath -Destination $GameBsp -Force
    foreach ($n in @($GameNav, (Join-Path $CampaignDir ($Map + '.nav')))) {
        if (Test-Path -LiteralPath $n) { Remove-Item -LiteralPath $n -Force }
    }
    if (Test-Path -LiteralPath $ConsoleLog) { Remove-Item -LiteralPath $ConsoleLog -Force }
    Say ("INSTALLED_BSP={0} bytes={1}" -f $GameBsp, (Get-Item -LiteralPath $GameBsp).Length)

    # 3) 启动游戏（注意：stdin 必须切断继承，否则父 shell 的文本会被当 console 命令执行）
    $nullIn = Join-Path $env:TEMP ("r511_rcon_{0}.stdin" -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    $launchArgs = @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+rcon_password', $RconPw, '+map', $Map, 'coop'
    )
    Say ("LAUNCH=" + ($launchArgs -join ' '))
    $gameProc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList $launchArgs `
        -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru
    Say ("LAUNCH_PID={0}" -f $gameProc.Id)

    # 4) 等地图加载（console 出现 Map: <图>）
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $loaded = $false
    for ($i = 0; $i -lt 400; $i++) {
        Start-Sleep -Milliseconds 500
        if ($sw.Elapsed.TotalSeconds -gt 180) { break }
        if ((Get-ConsoleTail 80) -match ('Map: ' + [regex]::Escape($Map))) { $loaded = $true; break }
    }
    Say ("LOADED={0} elapsed_s={1}" -f $loaded, [math]::Round($sw.Elapsed.TotalSeconds, 1))
    if (-not $loaded) { throw '地图没加载：console 里等不到 Map: <图>' }

    # 5) RCON 探活 + 下发
    Start-Sleep -Seconds 3
    $st = Invoke-Rcon 'status' 12
    Say ("RCON_STATUS=" + (($st -split "`n" | Select-String -Pattern 'hostname|players|version' | Select-Object -First 2) -join ' | '))
    if ($ProbeOnly) {
        $ok = $true
        return
    }
    Say ("RCON_CHEATS=" + ((Invoke-Rcon 'sv_cheats 1' 8) -replace "`n", ' '))
    Say ("RCON_GEN=" + ((Invoke-Rcon 'nav_generate' 8) -replace "`n", ' '))

    # 6) 等 NAV 真正落盘：nav_generate 完成时引擎自己会写 地图目录下的 .nav
    $genSw = [System.Diagnostics.Stopwatch]::StartNew()
    $navReady = $false
    for ($i = 0; $i -lt 240; $i++) {
        Start-Sleep -Seconds 1
        if ($genSw.Elapsed.TotalSeconds -gt $WaitSeconds) { break }
        if (Test-Path -LiteralPath $GameNav) {
            $len = (Get-Item -LiteralPath $GameNav).Length
            if ($len -gt 4096) { $navReady = $true; break }
        }
        if ($i % 15 -eq 0) {
            $tail = Get-ConsoleTail 12
            $mark = ($tail -split "`n" | Select-String -Pattern 'Navigation map|Generating|ERROR|Invalid' | Select-Object -Last 1)
            Say ("WAIT_NAV i={0} elapsed_s={1} mark={2}" -f $i, [math]::Round($genSw.Elapsed.TotalSeconds, 1), $mark)
        }
        # nav_generate 若中途弹错，尽早失败，别干等满预算
        if ((Get-ConsoleTail 20) -match 'Host_Error|FATAL') { break }
    }
    Say ("NAV_READY={0} elapsed_s={1}" -f $navReady, [math]::Round($genSw.Elapsed.TotalSeconds, 1))
    if (-not $navReady) { throw 'NAV 没有在预算内落盘' }

    # 7) 兜底再保存一次（nav_generate 正常会自动保存；这里保证文件是最新的）
    Say ("RCON_SAVE=" + ((Invoke-Rcon 'nav_save' 8) -replace "`n", ' '))
    Start-Sleep -Seconds 3

    # 8) 校验 NAV 头（magic 0xFEEDFACE = 4277009102，offset 12 是 bsp_size）
    $navBytes = Get-Content -LiteralPath $GameNav -AsByteStream -TotalCount 16
    $magic = [BitConverter]::ToUInt32($navBytes, 0)
    $bspSizeInNav = [BitConverter]::ToInt32($navBytes, 12)
    Say ("NAV_BYTES={0} magic={1} bsp_size_in_nav={2} cur_bsp={3}" -f (Get-Item -LiteralPath $GameNav).Length, $magic, $bspSizeInNav, (Get-Item -LiteralPath $GameBsp).Length)
    if ($magic -ne 4277009102) { throw ('NAV 头 magic 不对：{0}' -f $magic) }

    # 9) 回写工程侧
    Copy-Item -LiteralPath $GameNav -Destination $ProjNav -Force
    Copy-Item -LiteralPath $GameBsp -Destination $BspPath -Force
    Say ("WROTE_BACK={0} sha={1}" -f $ProjNav, (Get-FileHash -LiteralPath $ProjNav -Algorithm SHA256).Hash)
    $ok = $true
} catch {
    Say ("ERROR: " + $_.Exception.Message)
} finally {
    # 关游戏（先温和关，给引擎最后一次 flush）
    if ($gameProc -and -not $gameProc.HasExited) {
        try { $null = Invoke-Rcon 'quit' 5 } catch { }
        Start-Sleep -Seconds 2
    }
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
    # 还原 addons
    foreach ($h in $heldVpks) {
        $orig = $h -replace '\.navhold$', ''
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination $orig -Force }
    }
    Say ("ADDONS_RESTORED={0}" -f $heldVpks.Count)
    # 清 loose 文件（默认）
    if (-not $KeepLoose) {
        foreach ($f in @($GameBsp, $GameNav)) { if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f -Force } }
    }
    Say ("NAVGEN_RCON_OK={0}" -f $ok)
    Say ("LOG={0}" -f $OutLog)
}
if (-not $ok) { exit 2 }
