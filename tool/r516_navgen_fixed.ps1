# =====================================================================
# tool/r516_navgen_fixed.ps1 —— 在「已修 game lump」的夹具 BSP 上生成 NAV
# =====================================================================
# 与 r511_navharness_run.ps1 的区别（都是被 R516 事故逼出来的）：
#   ① 崩溃判据：全程看窗口标题，出现 `Engine Error` 立刻判失败并留证
#      （Sys_Error 不写 console.log，只靠 grep 日志会把崩溃当成功）；
#   ② 删除一律走 tool\recycle_delete.ps1，不用 Remove-Item 永久删；
#   ③ 收尾把「引擎写回字典后的 BSP」和「NAV」都拷到 outdir 留档，
#      因为 maps\ 下的 loose 文件随后要清走，不拷就等于把证据也删了。
#
# 产物（outdir 下）：
#   <map>.dict.bsp —— 跑过一次、引擎已把 stringtable 字典写回 BSP 的版本（长度会变长）
#   <map>.gen.nav  —— 刚生成的 NAV（头里 bsp_size 是 dict.bsp 的长度）
#   <map>.pre.bsp  —— 装载前的夹具 BSP（原样，便于比对长度差）
#
# 用法：
#   & tool\r516_navgen_fixed.ps1 -Map all15_maze_c2 -HarnessBsp <夹具.bsp> -OutDir D:\...\navgen2\all15_maze_c2
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$HarnessBsp,
    [string]$OutDir = '',
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    [int]$WaitSeconds = 300,
    [int]$GraceSeconds = 15
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

$ToolDir = Split-Path -Parent $PSCommandPath
$Recycle = Join-Path $ToolDir 'recycle_delete.ps1'
$Game = Join-Path $GameRoot 'left4dead2'
$MapsDir = Join-Path $Game 'maps'
$AddonDir = Join-Path $Game 'addons'
$ConsoleLog = Join-Path $Game 'console.log'
$GameBsp = Join-Path $MapsDir ($Map + '.bsp')
$GameNav = Join-Path $MapsDir ($Map + '.nav')
if ([string]::IsNullOrWhiteSpace($OutDir)) { $OutDir = Join-Path 'D:\L4D2_Work\_r516\navgen2' $Map }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$OutLog = Join-Path $OutDir ("navgen_{0}_{1}.log" -f $Map, $Stamp)
$JsonOut = Join-Path $OutDir ("navgen_{0}_{1}.json" -f $Map, $Stamp)
$heldVpks = New-Object System.Collections.Generic.List[string]
$ok = $false

function Say([string]$m) { Write-Host $m; $m | Out-File -LiteralPath $OutLog -Append -Encoding utf8 }
function ConsoleText() {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    try { return (Get-Content -LiteralPath $ConsoleLog -Raw -ErrorAction Stop) } catch { return '' }
}

$res = [ordered]@{
    map = $Map; harness = $HarnessBsp
    pre_bytes = 0; post_bytes = 0; dict_in_bsp = $false
    nav_ready = $false; nav_bytes = 0; nav_bsp_size = 0
    engine_error_seen = $false; elapsed_s = 0
    dict_bsp = ''; gen_nav = ''; pre_bsp = ''
    ok = $false; log = $OutLog; json = $JsonOut
}

try {
    # —— 单实例闸门 ——
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    # —— addons 自愈 + 临时改名 ——
    foreach ($s in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)) {
        $orig = $s.FullName -replace '\.navhold$', ''
        if (-not (Test-Path -LiteralPath $orig)) { Move-Item -LiteralPath $s.FullName -Destination $orig -Force }
    }
    foreach ($v in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
        Move-Item -LiteralPath $v.FullName -Destination ($v.FullName + '.navhold') -Force
        $heldVpks.Add($v.FullName + '.navhold')
    }
    Say ("ADDONS_HELD={0}" -f $heldVpks.Count)

    # —— 夹具 BSP 原样留档，再装进 maps\ ——
    $preCopy = Join-Path $OutDir ($Map + '.pre.bsp')
    Copy-Item -LiteralPath $HarnessBsp -Destination $preCopy -Force
    $res.pre_bsp = $preCopy
    Copy-Item -LiteralPath $HarnessBsp -Destination $GameBsp -Force
    $res.pre_bytes = (Get-Item -LiteralPath $GameBsp).Length
    # 旧 NAV 必须清掉，否则引擎会当「已存在」直接跳过生成
    if (Test-Path -LiteralPath $GameNav) { & $Recycle -Path @($GameNav) | Out-Null }
    if (Test-Path -LiteralPath $ConsoleLog) { & $Recycle -Path @($ConsoleLog) | Out-Null }
    Say ("HARNESS_INSTALLED bytes={0}" -f $res.pre_bytes)

    # —— 启动：-novid 硬约束；空 stdin 防父 shell 文本被当命令 ——
    $nullIn = Join-Path $env:TEMP ("r516ng_{0}.stdin" -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    $proc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+map', $Map, 'coop'
    ) -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru
    Say ("LAUNCH_PID={0}" -f $proc.Id)

    # —— 轮询：NAV 落盘 or 崩溃 ——
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $ticks = [math]::Ceiling($WaitSeconds / 2)
    for ($i = 0; $i -lt $ticks; $i++) {
        Start-Sleep -Seconds 2
        if (Test-Path -LiteralPath $GameNav) {
            $len = (Get-Item -LiteralPath $GameNav).Length
            if ($len -gt 4096) { $res.nav_ready = $true; $res.nav_bytes = $len; break }
        }
        # 崩溃判据：窗口标题（Sys_Error 只弹框，不写 console）
        $title = ''
        $alive = $false
        try { $proc.Refresh(); $alive = (-not $proc.HasExited); if ($alive) { $title = $proc.MainWindowTitle } } catch { }
        if (-not $alive) { $res.engine_error_seen = $true; Say ("CRASH_PROCESS_EXITED t={0}" -f [math]::Round($sw.Elapsed.TotalSeconds, 1)); break }
        if ($title -match 'Engine Error') {
            $res.engine_error_seen = $true
            Say ("ENGINE_ERROR t={0} title=[{1}]" -f [math]::Round($sw.Elapsed.TotalSeconds, 1), $title)
            break
        }
        if ($i % 10 -eq 0) {
            $txt = ConsoleText
            $gen = ([regex]::Matches($txt, 'Generating Navigation Mesh')).Count
            $samp = ([regex]::Matches($txt, 'Sampling')).Count
            $navNow = 0; if (Test-Path -LiteralPath $GameNav) { $navNow = (Get-Item -LiteralPath $GameNav).Length }
            $cpu = 0.0
            try { $proc.Refresh(); $cpu = [math]::Round($proc.TotalProcessorTime.TotalSeconds, 1) } catch { }
            Say ("WAIT t={0} nav={1} gen={2} samp={3} cpu={4} title=[{5}]" -f `
                [math]::Round($sw.Elapsed.TotalSeconds, 1), $navNow, $gen, $samp, $cpu, $title)
        }
        if ((ConsoleText) -match 'Host_Error|FATAL') { Say 'EARLY_FAIL=host_error_or_fatal'; break }
    }
    $res.elapsed_s = [math]::Round($sw.Elapsed.TotalSeconds, 1)

    if (-not $res.nav_ready) { throw 'NAV 未在预算内落盘' }

    # —— NAV 头校验：magic 0xFEEDFACE，offset12 = bsp_size ——
    # 【R561 修】PS5.1 没有 -AsByteStream（那是 PS7 的参数），旧写法会让整个流程在
    # "nav 已落盘"之后抛错、nav 又被 finally 清掉 —— pin35 第一次跑就丢了一份 31 MB 的 nav。
    # 这里改用 .NET 直读 16 字节，两个版本都能跑。
    $fsNav = [IO.File]::OpenRead($GameNav)
    $hdr = New-Object byte[] 16
    [void]$fsNav.Read($hdr, 0, 16)
    $fsNav.Close()
    $magic = [BitConverter]::ToUInt32($hdr, 0)
    $res.nav_bsp_size = [BitConverter]::ToInt32($hdr, 12)
    Say ("NAV_BYTES={0} magic={1} bsp_size_in_nav={2} bsp_now={3}" -f $res.nav_bytes, $magic, $res.nav_bsp_size, (Get-Item -LiteralPath $GameBsp).Length)
    if ($magic -ne 4277009102) { throw ('NAV magic 不对：{0}' -f $magic) }

    # —— 宽限期：等 nav_generate 收尾的 Host_Changelevel 跑完 ——
    # 引擎只在「关卡完全卸载」时把 stringtable 字典写回 BSP（写回后 BSP 变长），
    # 提前杀进程 = 字典永远写不进去，进图就判 NAV 过期。
    Start-Sleep -Seconds $GraceSeconds
    if (Test-Path -LiteralPath $GameBsp) {
        $res.post_bytes = (Get-Item -LiteralPath $GameBsp).Length
        $raw = [IO.File]::ReadAllBytes($GameBsp)
        $res.dict_in_bsp = [Text.Encoding]::ASCII.GetString($raw).Contains('stringtable_dictionary')
        Say ("POST_BSP_BYTES={0} dict_in_bsp={1}" -f $res.post_bytes, $res.dict_in_bsp)
    }

    # —— 留档：写完字典的 BSP + NAV（maps\ 下的 loose 随后要清走）——
    $dictBsp = Join-Path $OutDir ($Map + '.dict.bsp')
    $genNav = Join-Path $OutDir ($Map + '.gen.nav')
    Copy-Item -LiteralPath $GameBsp -Destination $dictBsp -Force
    Copy-Item -LiteralPath $GameNav -Destination $genNav -Force
    $res.dict_bsp = $dictBsp
    $res.gen_nav = $genNav
    Say ("SAVED dict_bsp={0} ({1:N0} B) gen_nav={2} ({3:N0} B)" -f $dictBsp, (Get-Item -LiteralPath $dictBsp).Length, $genNav, (Get-Item -LiteralPath $genNav).Length)
    $ok = $true
} catch {
    Say ("ERROR: " + $_.Exception.Message)
    Say 'CONSOLE_TAIL_BEGIN'
    (Get-Content -LiteralPath $ConsoleLog -Tail 30 -ErrorAction SilentlyContinue) | Out-File -LiteralPath $OutLog -Append -Encoding utf8
    Say 'CONSOLE_TAIL_END'
} finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    foreach ($h in $heldVpks) {
        $orig = $h -replace '\.navhold$', ''
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination $orig -Force }
    }
    # 清理 maps\ 下的 loose 文件（走回收站，不永久删）
    $loose = @()
    foreach ($f in @($GameBsp, $GameNav)) { if (Test-Path -LiteralPath $f) { $loose += $f } }
    if (@($loose).Count -gt 0) { & $Recycle -Path $loose | Out-Null }
    if (Test-Path -LiteralPath $ConsoleLog) { Copy-Item -LiteralPath $ConsoleLog -Destination ($OutLog + '.console.log') -Force }
    $p = @(Get-Process left4dead2 -ErrorAction SilentlyContinue).Count
    $nh = @(Get-ChildItem -LiteralPath $AddonDir -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue).Count
    Say ("CLEANUP procs={0} navhold={1}" -f $p, $nh)
    $res.ok = $ok
    $res | ConvertTo-Json -Depth 4 | Out-File -LiteralPath $JsonOut -Encoding utf8
    Say ("JSON={0}" -f $JsonOut)
}
if (-not $ok) { exit 2 }
