# =====================================================================
# tool/r516_navgen_auto.ps1 —— 让引擎「自动」补 NAV，并把 BSP/NAV 成对取出
# =====================================================================
# 为什么走这条：R511 用的夹具（logic_auto + point_servercommand 注入）要重编 VMF，
#   每张图都得跑一遍 vbsp/vvis/vrad，既慢又占用唯一的编译进程。
#   而 R514 已经证明：正式 BSP 缺 NAV 时，引擎进图会自己判「nav 过期」并自动
#   nav_generate，收尾的 Host_Changelevel 会把 stringtable 字典写回 BSP。
#   既然引擎本来就要补，就不必外挂夹具——一次进图同时拿到「带字典 BSP + NAV」。
#
# 关键差异（相对 R511 的夹具法）：
#   1. 不需要编译，直接把正式 BSP 铺进 maps\ 开图；
#   2. NAV 落盘后必须留 GraceSeconds 等关卡卸载写字典，再杀进程；
#   3. 落盘的 NAV 头里 bsp_size 记的是「写字典之前」的长度，需用
#      node tool\r512_nav_patch_bspsize.mjs 按最终 BSP 重签。
#
# 用法：
#   & tool\r516_navgen_auto.ps1 -Map all15_wheat_c1 -Bsp D:\...\all15_wheat_c1.bsp `
#       -OutDir D:\L4D2_Work\_r516\wheat_c1
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$Bsp,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    [int]$WaitSeconds = 300,
    # NAV 落盘后等多久让引擎把字典写回 BSP
    [int]$GraceSeconds = 15,
    # 种子 NAV：引擎「完全找不到 NAV」时只会报 needs a full nav_analyze，并不生成；
    # 只有 NAV 存在但过期（头里 bsp_size 与当前 BSP 不符）才走自动重建。
    # 因此这里先铺一份别图的旧 NAV 当「过期种子」，逼引擎走 regen 分支。
    [string]$SeedNav = ''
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
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$OutLog = Join-Path $OutDir ("navgen_{0}_{1}.log" -f $Map, $Stamp)
$JsonOut = Join-Path $OutDir ("navgen_{0}_{1}.json" -f $Map, $Stamp)
$heldVpks = New-Object System.Collections.Generic.List[string]

function Say([string]$m) {
    Write-Host $m
    $m | Out-File -LiteralPath $OutLog -Append -Encoding utf8
}
function ConsoleText() {
    if (-not (Test-Path -LiteralPath $ConsoleLog)) { return '' }
    try { return (Get-Content -LiteralPath $ConsoleLog -Raw -ErrorAction Stop) } catch { return '' }
}

$res = [ordered]@{
    map = $Map; src_bsp = $Bsp
    bsp_bytes_gen = 0; bsp_bytes_final = 0; dict_in_bsp = $false
    nav_bytes = 0; nav_bsp_size = 0
    gen_started = $false; gen_complete_line = ''; custom_pct_last = ''
    host_error = $false; nav_ready = $false; elapsed_s = 0
    dict_bsp = ''; gen_nav = ''; log = $OutLog
}

try {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    # addons 自愈 + 临时改名（否则 VPK 遮蔽 maps\ 下的 loose BSP）
    foreach ($s in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)) {
        $orig = $s.FullName -replace '\.navhold$', ''
        if (-not (Test-Path -LiteralPath $orig)) { Move-Item -LiteralPath $s.FullName -Destination $orig -Force }
    }
    foreach ($v in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
        Move-Item -LiteralPath $v.FullName -Destination ($v.FullName + '.navhold') -Force
        $heldVpks.Add($v.FullName + '.navhold')
    }
    Say ("ADDONS_HELD={0}" -f $heldVpks.Count)

    Copy-Item -LiteralPath $Bsp -Destination $GameBsp -Force
    $res.bsp_bytes_gen = (Get-Item -LiteralPath $GameBsp).Length
    # 清掉旧 NAV（进回收站）；随后按需铺一份「过期种子 NAV」触发自动重建
    if (Test-Path -LiteralPath $GameNav) { & $Recycle -Path @($GameNav) | Out-Null }
    if (-not [string]::IsNullOrWhiteSpace($SeedNav)) {
        if (-not (Test-Path -LiteralPath $SeedNav)) { throw ("种子 NAV 不存在：{0}" -f $SeedNav) }
        Copy-Item -LiteralPath $SeedNav -Destination $GameNav -Force
        Say ("SEED_NAV={0} bytes={1}" -f $SeedNav, (Get-Item -LiteralPath $GameNav).Length)
    }
    if (Test-Path -LiteralPath $ConsoleLog) { & $Recycle -Path @($ConsoleLog) | Out-Null }
    Say ("INSTALL bsp={0} B" -f $res.bsp_bytes_gen)

    $nullIn = Join-Path $env:TEMP ("r516a_{0}.stdin" -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ascii
    $proc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder', '-novid',
        '-condebug', '-nopause', '-nocef', '+map', $Map, 'coop'
    ) -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru
    # 开图时刻：用来区分「种子 NAV」和「引擎新写的 NAV」
    $launchAt = Get-Date
    Say ("LAUNCH_PID={0}" -f $proc.Id)

    $sw = [Diagnostics.Stopwatch]::StartNew()
    $len = 0
    while ($sw.Elapsed.TotalSeconds -lt $WaitSeconds) {
        Start-Sleep -Seconds 3
        $txt = ConsoleText
        if ($txt -match 'Generating Navigation Mesh') { $res.gen_started = $true }
        $pct = [regex]::Matches($txt, 'Custom game-specific analysis\.\.\. ([0-9]+)%')
        if ($pct.Count -gt 0) { $res.custom_pct_last = $pct[$pct.Count - 1].Groups[1].Value }
        if ($txt -match 'Generation complete') {
            $m = ($txt -split "`n" | Select-String -Pattern 'Generation complete' | Select-Object -Last 1)
            $res.gen_complete_line = $m.Line
        }
        if ($txt -match 'Host_Error') { $res.host_error = $true; Say 'HOST_ERROR=1'; break }
        # 判「新 NAV 落盘」必须用写入时间：种子 NAV 在开图前就存在，光看字节数会立刻误判成功
        $navFile = Get-Item -LiteralPath $GameNav -ErrorAction SilentlyContinue
        if ($navFile) {
            $len = $navFile.Length
            if ($len -gt 4096 -and $navFile.LastWriteTime -gt $launchAt) { $res.nav_ready = $true; $res.nav_bytes = $len; break }
        }
        if ([math]::Ceiling($sw.Elapsed.TotalSeconds) % 15 -eq 0) {
            Say ("WAIT s={0} nav={1} gen={2} custom={3}%" -f `
                [math]::Round($sw.Elapsed.TotalSeconds, 1), $len, $res.gen_started, $res.custom_pct_last)
        }
    }
    $res.elapsed_s = [math]::Round($sw.Elapsed.TotalSeconds, 1)
    Say ("NAV_READY={0} elapsed_s={1} custom_last={2}%" -f $res.nav_ready, $res.elapsed_s, $res.custom_pct_last)
    if (-not $res.nav_ready) { throw ('NAV 未在 {0}s 内落盘' -f $WaitSeconds) }

    # 关键：等关卡卸载，让引擎把字典写回 BSP
    Start-Sleep -Seconds $GraceSeconds
    $res.bsp_bytes_final = (Get-Item -LiteralPath $GameBsp).Length
    $raw = [IO.File]::ReadAllBytes($GameBsp)
    $res.dict_in_bsp = [Text.Encoding]::ASCII.GetString($raw).Contains('stringtable_dictionary')

    # NAV 头 bsp_size（offset 12，小端）
    $hdr = Get-Content -LiteralPath $GameNav -AsByteStream -TotalCount 16
    $res.nav_bsp_size = [BitConverter]::ToInt32($hdr, 12)

    # 成对取产物（用稳定的名字，方便流水线接）
    $dictBsp = Join-Path $OutDir ($Map + '.dict.bsp')
    $genNav = Join-Path $OutDir ($Map + '.gen.nav')
    Copy-Item -LiteralPath $GameBsp -Destination $dictBsp -Force
    Copy-Item -LiteralPath $GameNav -Destination $genNav -Force
    $res.dict_bsp = $dictBsp
    $res.gen_nav = $genNav

    $match = ($res.nav_bsp_size -eq $res.bsp_bytes_final)
    Say ("GEN_DONE bsp_gen={0} bsp_final={1} dict={2} nav={3} nav_bsp_size={4} size_match={5}" -f `
        $res.bsp_bytes_gen, $res.bsp_bytes_final, $res.dict_in_bsp, $res.nav_bytes, $res.nav_bsp_size, $match)
} catch {
    Say ("ERROR: " + $_.Exception.Message)
} finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    foreach ($h in $heldVpks) {
        $orig = $h -replace '\.navhold$', ''
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination $orig -Force }
    }
    Say ("ADDONS_RESTORED={0}" -f $heldVpks.Count)
    # 现场复位：游戏 maps 下的临时 BSP/NAV 走回收站
    $loose = @()
    foreach ($f in @($GameBsp, $GameNav)) { if (Test-Path -LiteralPath $f) { $loose += $f } }
    if (@($loose).Count -gt 0) { & $Recycle -Path $loose | Out-Null }
    if (Test-Path -LiteralPath $ConsoleLog) { Copy-Item -LiteralPath $ConsoleLog -Destination ($OutLog + '.console.log') -Force }
    $res | ConvertTo-Json -Depth 4 | Out-File -LiteralPath $JsonOut -Encoding utf8
    Say ("JSON={0}" -f $JsonOut)
}
if (-not $res.nav_ready) { exit 2 }
