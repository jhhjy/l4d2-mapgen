# =====================================================================
# tool/r627_nav_prune_run.ps1 —— R627 NAV 孤立连通块引擎内清理
# =====================================================================
# 背景：R624/R626 的 NAV 多数是旧网格补 bspSize 复用，r494 审计仍有若干
#   “主连通块之外的小岛”（地理上不可达，属于陈旧/残余区域）。nav_generate_map.ps1
#   的裁定31-4 清理链本身有效，但依赖键控；本轮改用已验证的 point_servercommand
#   夹具通道：地图加载后自动 exec 清理 cfg，选主分量之外的全部孤立区并删除。
#
# 本脚本只做“清理已有 NAV 的孤立块”，不改几何、不重编译 BSP：
#   1) 把正式 BSP 临时注入 logic_auto + point_servercommand（命令 exec orphan_clean_r627）；
#   2) 保留原 NAV 装进游戏 maps，加载地图让夹具发命令；
#   3) 等 console.log 出现 ORPHAN_CLEAN_DONE，留宽限等 nav_save 落盘；
#   4) 回读 pruned NAV，按正式 BSP 字节数对齐 NAV 头 offset 12；
#   5) 松散文件/旧 console 全部移入 WorkDir 归档（不永久删除）。
#
# 用法：
#   powershell -NoProfile -ExecutionPolicy Bypass -File tool\r627_nav_prune_run.ps1
#       -Map metro_c1 -BspPath D:\...\metro_c1.bsp -NavPath D:\...\metro_c1.nav
#       -WorkDir D:\L4D2_Work\_r627_work\prune\metro_c1
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Map,
    [Parameter(Mandatory = $true)][string]$BspPath,
    [Parameter(Mandatory = $true)][string]$NavPath,
    [Parameter(Mandatory = $true)][string]$WorkDir,
    [string]$GameRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2',
    [int]$WaitSeconds = 150,
    [int]$GraceSeconds = 10
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0
$RepoRoot = Split-Path -Parent $PSScriptRoot
# 【R627 脱敏】公开仓库不写死本机用户名路径：优先当前用户 Python312，缺失时回退 PATH 的 python
$Py = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
if (-not (Test-Path -LiteralPath $Py)) {
    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    $Py = if ($pyCmd) { $pyCmd.Source } else { 'python' }
}
$Node = 'C:\Program Files\nodejs\node.exe'
$Game = Join-Path $GameRoot 'left4dead2'
$MapsDir = Join-Path $Game 'maps'
$AddonDir = Join-Path $Game 'addons'
$CfgDir = Join-Path $Game 'cfg'
$ConsoleLog = Join-Path $Game 'console.log'
$GameBsp = Join-Path $MapsDir ($Map + '.bsp')
$GameNav = Join-Path $MapsDir ($Map + '.nav')
$CampNav = Join-Path $MapsDir ('campaign\' + $Map + '.nav')
$OutLog = Join-Path $WorkDir ('nav_prune_{0}.log' -f $Map)
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$heldVpks = New-Object System.Collections.Generic.List[string]
$ok = $false

function Say([string]$m) {
    Write-Host $m
    Add-Content -LiteralPath $OutLog -Value $m -Encoding UTF8
}
function Archive-GameFile([string]$src, [string]$subdir) {
    # 游戏 maps 下的松散文件不永久删除：统一移进本轮工作目录归档
    if (-not (Test-Path -LiteralPath $src)) { return }
    $dstDir = Join-Path $WorkDir $subdir
    New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
    $name = Split-Path -Leaf $src
    $dst = Join-Path $dstDir ("{0}_{1}" -f $Stamp, $name)
    Move-Item -LiteralPath $src -Destination $dst -Force
    Say ("ARCHIVED_LOOSE={0} -> {1}" -f $src, $dst)
}

New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null
Say ("START={0} map={1}" -f (Get-Date -Format o), $Map)
Say ("BSP={0}" -f $BspPath)
Say ("NAV={0}" -f $NavPath)

try {
    if (-not (Test-Path -LiteralPath $BspPath)) { throw ("正式 BSP 不存在：{0}" -f $BspPath) }
    if (-not (Test-Path -LiteralPath $NavPath)) { throw ("输入 NAV 不存在：{0}" -f $NavPath) }

    # 单实例闸门：任何编译/游戏进程都在跑时直接拒绝，避免抢占
    $busy = @(Get-Process left4dead2, vbsp, vvis, vrad -ErrorAction SilentlyContinue)
    if ($busy.Count -gt 0) { throw ('BUSY: ' + (($busy | ForEach-Object Name) -join ',')) }

    # 先读旧 console.log 尾部并留档，确认启动前没有残留报错
    if (Test-Path -LiteralPath $ConsoleLog) {
        $preTail = @(Get-Content -LiteralPath $ConsoleLog -Tail 30 -ErrorAction SilentlyContinue)
        Say 'PRE_CONSOLE_TAIL_BEGIN'
        foreach ($ln in $preTail) { Say $ln }
        Say 'PRE_CONSOLE_TAIL_END'
        $preErr = @($preTail | Select-String -Pattern 'Host_Error|FATAL|ERROR:|Couldn''t|Unable to' -CaseSensitive:$false)
        Say ("PRE_CONSOLE_ERRORS={0}" -f $preErr.Count)
        $preBak = Join-Path $WorkDir ("console_before_{0}.log" -f $Stamp)
        Move-Item -LiteralPath $ConsoleLog -Destination $preBak -Force
        Say ("CONSOLE_ARCHIVED={0}" -f $preBak)
    }

    # 自愈：上轮若被强杀，addons 里可能残留 .vpk.navhold，先还原
    foreach ($s in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk.navhold' -ErrorAction SilentlyContinue)) {
        $orig = $s.FullName -replace '\.navhold$', ''
        if (-not (Test-Path -LiteralPath $orig)) { Move-Item -LiteralPath $s.FullName -Destination $orig -Force }
    }
    # 临时移走 addons VPK，防止 VPK 遮蔽 maps 下的松散 BSP/NAV
    foreach ($v in @(Get-ChildItem -LiteralPath $AddonDir -File -Filter '*.vpk' -ErrorAction SilentlyContinue)) {
        Move-Item -LiteralPath $v.FullName -Destination ($v.FullName + '.navhold') -Force
        $heldVpks.Add($v.FullName + '.navhold')
    }
    Say ("ADDONS_HELD={0}" -f $heldVpks.Count)

    # 生成夹具 BSP：直接向已编译正式 BSP 注入 point_servercommand 下发清理链
    $harness = Join-Path $WorkDir ($Map + '.navprune.bsp')
    # 延迟 10 秒再下发：等 listen server host 生成后，nav_add_to_selected_set_by_id 才会生效
    & $Py (Join-Path $RepoRoot 'tool\r603_navharness_inject.py') $BspPath $harness --command 'sv_pausable 0;sv_cheats 1;exec orphan_clean_r627' --delay 10 *> (Join-Path $WorkDir 'inject.log')
    Say ("INJECT_EXIT={0}" -f $LASTEXITCODE)
    Say ((Get-Content -LiteralPath (Join-Path $WorkDir 'inject.log') -Raw).Trim())
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $harness)) { throw '夹具 BSP 注入失败' }

    # 备份原 NAV，并生成孤立区清理 cfg（r517 已包含 ORPHAN_SELECTED_COUNT 与 DONE 回显）
    $beforeNav = Join-Path $WorkDir ($Map + '.before.nav')
    Copy-Item -LiteralPath $NavPath -Destination $beforeNav -Force
    $cfgWork = Join-Path $WorkDir 'orphan_clean_r627.cfg'
    & $Py (Join-Path $RepoRoot 'tool\r517_orphan_ids.py') $beforeNav --cfg $cfgWork --ids (Join-Path $WorkDir 'orphan_ids.txt') *> (Join-Path $WorkDir 'orphan_cfg.log')
    Say ("ORPHAN_CFG_EXIT={0}" -f $LASTEXITCODE)
    Say ((Get-Content -LiteralPath (Join-Path $WorkDir 'orphan_cfg.log') -Raw).Trim())
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $cfgWork)) { throw '孤立区 cfg 生成失败' }

    # 防御：无孤立区时绝不能启动清理链。引擎的 nav_delete 在选中集为空时会退化成
    # “删除高亮/标记的单个区域”，实测会误删 1 块主连通区，必须原样保留输入 NAV。
    $idsPath = Join-Path $WorkDir 'orphan_ids.txt'
    $idText = ''
    if (Test-Path -LiteralPath $idsPath) { $idText = ((Get-Content -LiteralPath $idsPath -Raw) -as [string]).Trim() }
    if ($idText.Length -eq 0) {
        Say 'NO_ORPHANS_SKIP=1'
        $finalNavSkip = Join-Path $WorkDir ($Map + '.pruned.nav')
        Copy-Item -LiteralPath $beforeNav -Destination $finalNavSkip -Force
        & $Py (Join-Path $RepoRoot 'tool\r494_nav_conn_audit.py') $finalNavSkip --json (Join-Path $WorkDir 'audit_after.json') --top 5 *> (Join-Path $WorkDir 'audit_after.log')
        Say ("AUDIT_EXIT={0}" -f $LASTEXITCODE)
        Say ((Get-Content -LiteralPath (Join-Path $WorkDir 'audit_after.log') -Raw).Trim())
        if ($LASTEXITCODE -ne 0) { throw '无孤立区复核审计失败' }
        $ok = $true
        return
    }
    Copy-Item -LiteralPath $cfgWork -Destination (Join-Path $CfgDir 'orphan_clean_r627.cfg') -Force

    # 安装夹具 BSP + 待清理 NAV 到游戏 maps；已有松散文件先归档
    Archive-GameFile $GameBsp 'loose_before'
    Archive-GameFile $GameNav 'loose_before'
    Archive-GameFile $CampNav 'loose_before'
    Copy-Item -LiteralPath $harness -Destination $GameBsp -Force
    Copy-Item -LiteralPath $beforeNav -Destination $GameNav -Force
    Say ("INSTALLED_BSP_BYTES={0} NAV_BYTES={1}" -f (Get-Item -LiteralPath $GameBsp).Length, (Get-Item -LiteralPath $GameNav).Length)

    # 启动游戏加载地图；清理命令由 logic_auto OnMapSpawn 自动下发，不依赖键控
    $nullIn = Join-Path $WorkDir ('stdin_{0}.txt' -f $Stamp)
    Set-Content -LiteralPath $nullIn -Value '' -Encoding ASCII
    $launchArgs = @(
        '-game', 'left4dead2', '-windowed', '-w', '1280', '-h', '720', '-noborder',
        '-novid', '-condebug', '-nopause', '-nocef', '+map', $Map, 'coop'
    )
    $proc = Start-Process -FilePath (Join-Path $GameRoot 'left4dead2.exe') -ArgumentList $launchArgs `
        -WorkingDirectory $GameRoot -RedirectStandardInput $nullIn -PassThru
    Say ("LAUNCH_PID={0}" -f $proc.Id)

    # 无桌面会话下补发激活消息，防止游戏失焦暂停导致服务器命令/保存停摆
    Add-Type -Namespace R627 -Name Win -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n); [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);'
    Start-Sleep -Seconds 3
    try {
        $proc.Refresh()
        $hwnd = $proc.MainWindowHandle
        if ($hwnd -ne [IntPtr]::Zero) {
            [void][R627.Win]::ShowWindow($hwnd, 9)
            [void][R627.Win]::SetForegroundWindow($hwnd)
            [void][R627.Win]::PostMessage($hwnd, 0x001C, [IntPtr]1, [IntPtr]::Zero)
            [void][R627.Win]::PostMessage($hwnd, 0x0006, [IntPtr]1, [IntPtr]::Zero)
            [void][R627.Win]::PostMessage($hwnd, 0x0007, [IntPtr]::Zero, [IntPtr]::Zero)
            Say ("WINDOW_ACTIVE hwnd={0}" -f $hwnd)
        }
    } catch { Say ("WINDOW_ACTIVE_ERR=" + $_.Exception.Message) }

    # 轮询 console.log：等清理链回显 DONE；同时抓 Host_Error/FATAL 提前失败
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $done = $false
    $failed = ''
    for ($i = 0; $i -lt [math]::Ceiling($WaitSeconds / 2); $i++) {
        Start-Sleep -Seconds 2
        if (Test-Path -LiteralPath $ConsoleLog) {
            $tail = (Get-Content -LiteralPath $ConsoleLog -Tail 120 -ErrorAction SilentlyContinue) -join "`n"
            if ($tail -match 'ORPHAN_CLEAN_DONE') { $done = $true; break }
            if ($tail -match 'Host_Error|FATAL') { $failed = 'host_error_or_fatal'; break }
        }
        if ($i % 10 -eq 0) {
            try {
                $proc.Refresh()
                if ($proc.MainWindowHandle -ne [IntPtr]::Zero) {
                    [void][R627.Win]::SetForegroundWindow($proc.MainWindowHandle)
                    [void][R627.Win]::PostMessage($proc.MainWindowHandle, 0x001C, [IntPtr]1, [IntPtr]::Zero)
                }
            } catch { }
            $cbytes = 0
            if (Test-Path -LiteralPath $ConsoleLog) { $cbytes = (Get-Item -LiteralPath $ConsoleLog).Length }
            Say ("WAIT i={0} s={1} console_bytes={2}" -f $i, [math]::Round($sw.Elapsed.TotalSeconds, 1), $cbytes)
        }
    }
    Say ("CLEAN_DONE={0} failed={1} elapsed_s={2}" -f $done, $failed, [math]::Round($sw.Elapsed.TotalSeconds, 1))
    if ($failed) { throw ('引擎报错：' + $failed) }
    if (-not $done) { throw ('等待 ORPHAN_CLEAN_DONE 超时（{0}s）' -f $WaitSeconds) }

    # 留宽限等 nav_save 与关卡收尾落盘，再结束游戏进程
    Start-Sleep -Seconds $GraceSeconds
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2

    # 收集 console 关键尾部证据
    if (Test-Path -LiteralPath $ConsoleLog) {
        Say 'POST_CONSOLE_TAIL_BEGIN'
        foreach ($ln in @(Get-Content -LiteralPath $ConsoleLog -Tail 35 -ErrorAction SilentlyContinue)) { Say $ln }
        Say 'POST_CONSOLE_TAIL_END'
    }

    # 回读引擎保存的 NAV，并按正式 BSP 大小对齐头 offset 12
    $rawNav = Join-Path $WorkDir ($Map + '.pruned.raw.nav')
    $finalNav = Join-Path $WorkDir ($Map + '.pruned.nav')
    if (-not (Test-Path -LiteralPath $GameNav)) { throw '游戏侧没有产出 pruned NAV' }
    Copy-Item -LiteralPath $GameNav -Destination $rawNav -Force
    Say ("PRUNED_RAW_BYTES={0}" -f (Get-Item -LiteralPath $rawNav).Length)
    & $Node (Join-Path $RepoRoot 'tool\r512_nav_patch_bspsize.mjs') --nav $rawNav --bsp $BspPath --out $finalNav *> (Join-Path $WorkDir 'patch_bspsize.log')
    Say ("PATCH_EXIT={0}" -f $LASTEXITCODE)
    Say ((Get-Content -LiteralPath (Join-Path $WorkDir 'patch_bspsize.log') -Raw).Trim())
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $finalNav)) { throw 'NAV 头 bspSize 对齐失败' }

    # 用 r494 只读审计回读清理后的连通性，落 JSON 作为证据
    & $Py (Join-Path $RepoRoot 'tool\r494_nav_conn_audit.py') $finalNav --json (Join-Path $WorkDir 'audit_after.json') --top 5 *> (Join-Path $WorkDir 'audit_after.log')
    Say ("AUDIT_EXIT={0}" -f $LASTEXITCODE)
    Say ((Get-Content -LiteralPath (Join-Path $WorkDir 'audit_after.log') -Raw).Trim())
    if ($LASTEXITCODE -ne 0) { throw '清理后 r494 审计失败' }

    # 归档游戏侧松散文件与临时 cfg，还原 addons
    Archive-GameFile $GameBsp 'loose_after'
    Archive-GameFile $GameNav 'loose_after'
    $gameCfg = Join-Path $CfgDir 'orphan_clean_r627.cfg'
    if (Test-Path -LiteralPath $gameCfg) {
        Move-Item -LiteralPath $gameCfg -Destination (Join-Path $WorkDir ('used_orphan_clean_{0}.cfg' -f $Stamp)) -Force
    }
    $ok = $true
} catch {
    Say ("ERROR: " + $_.Exception.Message)
    if (Test-Path -LiteralPath $ConsoleLog) {
        Say 'FAIL_CONSOLE_TAIL_BEGIN'
        foreach ($ln in @(Get-Content -LiteralPath $ConsoleLog -Tail 40 -ErrorAction SilentlyContinue)) { Say $ln }
        Say 'FAIL_CONSOLE_TAIL_END'
    }
} finally {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    foreach ($h in $heldVpks) {
        $orig = $h -replace '\.navhold$', ''
        if (Test-Path -LiteralPath $h) { Move-Item -LiteralPath $h -Destination $orig -Force }
    }
    Say ("ADDONS_RESTORED={0}" -f $heldVpks.Count)
    Say ("NAV_PRUNE_OK={0}" -f ([int]$ok))
    Say ("LOG={0}" -f $OutLog)
}