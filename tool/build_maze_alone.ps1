# ===========================================================================
# build_maze_alone.ps1 —— 一键把迷宫从参数做到游戏里
# ===========================================================================
# 完整链条（任一步失败就 throw，不会静默跳过）：
#   1. 定位游戏        从 L4D2_GAME / 注册表 / 盘符猜
#   2. 缓存判断        VMF 生成器哈希 + 尺寸 + 活动墙数 相同，且 VPK 在 → 直接装
#   3. 生成 VMF/BSP    优先 maze_vmf.exe（已打包），没有才退回 python 脚本
#   4. 生成 NAV        进游戏跑 nav_generate，把引擎算出的 .nav 取回工作区
#   5. 打包            把 maps 产物装进 _maze_stage，vpk.exe 压成 VPK
#   6. 安装            关进程 → robocopy → 失败走 node 脚本 → 再失败换文件名
#
# 进度协议（重要，别改格式）：
#   Write-Host '##PROG|NN|消息' 里的 NN 是 0-100 的进度百分比，
#   GUI（MapGenApp.cs）用正则抓这一行来刷新进度条。
#   改动这一行的格式 = 进度条失效。要补日志请另起一行普通 Write-Host。
#
# 参数：
#   -Size N        网格边长，对应 make_maze_alone.py 的 MAZE_SIZE
#   -Theme id      主题：city / cave / mechanism / facility / ruins / random
#   -Seed n        布局种子；同一个主题+尺寸+种子可复现同一张图
#   -SkipNavGen    跳过游戏内 nav 生成，直接复用 maps\maze_alone.nav
#                  【注意】改了迷宫几何时**不要**用这个：旧 nav 与当前 BSP
#                  不匹配，进图会加载后直接退出（11-17 卡最久的那个坑）。
#
# -SkipNavGen：不进行游戏内 nav_generate，直接复用工作区现有 maze_alone.nav

param(
    [int]$Size = 15,
    [ValidateSet('city','cave','mechanism','facility','ruins','random')]
    [string]$Theme = 'city',
    [string]$Seed = '20261112',
    [switch]$SkipNavGen
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root

# 主题/种子必须进入缓存键：否则换成 cave 后会被旧 city 的 VPK 缓存命中，
# 用户点一次"生成"看到的还是上一张图。
$env:MAZE_THEME = $Theme
$env:MAZE_SEED = $Seed
$env:MAZE_OUT = 'maze_alone'
$env:MAZE_COMPILE = '1'

# 自动定位 L4D2：优先环境变量，其次 Steam 注册表/库目录
$game = $env:L4D2_GAME
if (-not $game -or -not (Test-Path (Join-Path $game 'left4dead2\gameinfo.txt'))) {
    $cands = New-Object System.Collections.Generic.List[string]
    try {
        $steam = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction Stop).SteamPath
        if ($steam) {
            $cands.Add((Join-Path $steam 'steamapps\common\Left 4 Dead 2'))
            $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
            if (Test-Path $vdf) {
                Select-String -Path $vdf -Pattern '"path"\s+"([^"]+)"' -AllMatches | ForEach-Object {
                    foreach ($m in $_.Matches) {
                        $lib = $m.Groups[1].Value -replace '\\\\','\'
                        $cands.Add((Join-Path $lib 'steamapps\common\Left 4 Dead 2'))
                    }
                }
            }
        }
    } catch { }
    foreach ($d in 'C','D','E','F','G') {
        $cands.Add("${d}:\SteamLibrary\steamapps\common\Left 4 Dead 2")
        $cands.Add("${d}:\Program Files (x86)\Steam\steamapps\common\Left 4 Dead 2")
    }
    foreach ($c in $cands) {
        if (Test-Path (Join-Path $c 'left4dead2\gameinfo.txt')) { $game = $c; break }
    }
}
if (-not $game -or -not (Test-Path (Join-Path $game 'left4dead2\gameinfo.txt'))) {
    throw '找不到 Left 4 Dead 2，请把游戏装到 Steam 或设置环境变量 L4D2_GAME'
}
$env:L4D2_GAME = $game
$bin = Join-Path $game 'bin'
$addons = Join-Path $game 'left4dead2\addons'
$stage = Join-Path $root 'maps\_maze_stage'
$cacheFile = Join-Path $root 'maps\.maze_cache'
$vmfExe = Join-Path $root 'tool\maze_vmf\maze_vmf.exe'
$vmfPy  = Join-Path $root 'tool\make_maze_alone.py'
# Python 必须带 srctools；系统里的 python 可能只是 Microsoft Store 空壳，
# 直接 Get-Command python 会拿到一个没法 import 的替身。这里按优先级探测，
# 逐个执行 import srctools，第一个真正可用的才作为生成器解释器。
$pyCandidates = @()
if ($env:MAZE_PYTHON) { $pyCandidates += $env:MAZE_PYTHON }
$pyCandidates += 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$cmdPython = (Get-Command python -ErrorAction SilentlyContinue).Source
if ($cmdPython) { $pyCandidates += $cmdPython }
$pyCandidates += 'C:\Users\<user>\AppData\Local\Programs\Python\Python311\python.exe'
$pyExe = $null
foreach ($cand in $pyCandidates) {
    if (Test-Path $cand) {
        & $cand -c 'import srctools' 2>$null
        if ($LASTEXITCODE -eq 0) { $pyExe = $cand; break }
    }
}
if (-not $pyExe) { Write-Host '未找到带 srctools 的 Python，将尝试打包版 maze_vmf.exe' }
# 缓存键 = 生成器源码哈希 + 主题 + 种子 + 尺寸 + 活动墙数。
# 新增主题后必须重生成，不能沿用只按 exe 哈希的旧键。
$genHash = if (Test-Path $vmfPy) { (Get-FileHash $vmfPy -Algorithm SHA256).Hash } else { 'no-py' }
$cacheKey = $genHash + '|' + $Theme + '|' + $Seed + '|' + $Size + '|' + $env:MAZE_MOVERS
$normalVpk = Join-Path $stage 'maze_alone_install.vpk'

# 相同参数且文件存在时直接复用上次产物，跳过 vbsp/vrad/navgen/VPK
# cacheKey = 生成器文件哈希 + 网格尺寸 + MAZE_MOVERS。
# 注意：MAZE_MOVERS 未设置时是空串，空串与 "8" 被当成两个不同键，
# 所以同一个图可能因环境变量有无而反复重编 —— 无害，只是慢。
if ((Test-Path $cacheFile) -and (Test-Path $normalVpk) -and ((Get-Content $cacheFile -Raw).Trim() -eq $cacheKey)) {
    Write-Host '##PROG|80|命中缓存，跳过重复编译'
    $installDir = Join-Path $root 'maps\_maze_install'
    New-Item -ItemType Directory -Force -Path $installDir | Out-Null
    Copy-Item $normalVpk (Join-Path $installDir 'maze_alone.vpk') -Force
    # 只关游戏本体，不要动 Steam / SteamWebHelper / SteamService。
    # 后三者是长驻进程：杀 Steam 会中断下载与联机授权，
    # SteamService 是 Windows 服务，强杀可能失败、也可能让 Steam 进入异常状态。
    # 更新 addons 只需要游戏本体退出即可。
    Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
    Start-Sleep -Seconds 2
    & robocopy $installDir $addons 'maze_alone.vpk' /R:8 /W:2 /NJH /NJS /NFL /NDL | Out-Null
    if ($LASTEXITCODE -le 7) {
        Write-Host '##PROG|100|完成（缓存）'
        Write-Host 'Maze Alone 已生成并安装：maze_alone.vpk'
        exit 0
    }
    Write-Host '##PROG|90|缓存安装失败，重新完整生成'
}

Write-Host "##PROG|5|生成迷宫 VMF/BSP（$Theme / seed $Seed）"
$env:MAZE_SIZE = [string]$Size
# 优先走 Python 源码：主题/材质/机关改动都在这份文件里，旧 maze_vmf.exe 不包含。
# 只有机器上没有 Python 时才回退打包 exe（保证老用户还能生成默认城市图）。
if ($pyExe -and (Test-Path $vmfPy)) {
    & $pyExe $vmfPy
    if ($LASTEXITCODE -ne 0) { throw 'make_maze_alone.py 失败' }
} elseif (Test-Path $vmfExe) {
    & $vmfExe
    if ($LASTEXITCODE -ne 0) { throw 'maze_vmf.exe 失败' }
} else {
    throw '找不到 Python 或 maze_vmf.exe，无法生成迷宫'
}

Write-Host '##PROG|30|生成 L4D2 导航网格（游戏内 nav_generate）'
if ($SkipNavGen) {
    Write-Host '##PROG|30|跳过 nav 生成（-SkipNavGen）'
} else {
    # nav_generate 必须把 .nav 写在 BSP 旁边。VPK 里的 BSP 是只读的，
    # 游戏会报 “file must be writable” 并拒绝生成 nav，所以这里先不装 VPK：
    # 直接把刚编译的 BSP 放进 left4dead2\maps，让它成为可写地图源。
    # 同时把旧的同名 VPK / 旧 nav 挪走，避免 VPK 优先级压过直读 BSP。
    $gameMaps = Join-Path $game 'left4dead2\maps'
    New-Item -ItemType Directory -Force -Path $gameMaps | Out-Null
    $staleVpk = Join-Path $addons 'maze_alone.vpk'
    if (Test-Path $staleVpk) { Move-Item $staleVpk ($staleVpk + '.bak-before-nav') -Force }
    $staleAlt = Join-Path $addons 'zzz_maze_alone.vpk'
    if (Test-Path $staleAlt) { Move-Item $staleAlt ($staleAlt + '.bak-before-nav') -Force }
    # 先关游戏本体，否则它正握着旧 BSP，Copy-Item 会因文件占用失败。
    Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
    Start-Sleep -Seconds 2
    Copy-Item (Join-Path $root 'maps\maze_alone.bsp') (Join-Path $gameMaps 'maze_alone.bsp') -Force
    Remove-Item (Join-Path $gameMaps 'maze_alone.nav') -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1

    # 进图，等 nav 生成并写出。
    # 关键点：+nav_generate 写在命令行里并不会真正执行（实测 360 秒都没有 .nav），
    # 必须在服务器地图完全加载后，从游戏内控制台触发 nav_generate。
    # 这里用 cfg 把 F10 绑定到 nav_generate，再用 Win32 keybd_event 注入 F10 键，
    # 不依赖鼠标、不需要人工敲控制台，GUI 一键生成也能走通。
    # 【为什么不用 F5】本机 autoexec.cfg 把 F5 绑成了 director_status，会覆盖本 cfg 的绑定；
    # F10 不在 autoexec 的占键表里，避免“脚本以为发了 nav_generate、游戏其实没收到”。
    $log = Join-Path $game 'left4dead2\console.log'
    Remove-Item $log -Force -ErrorAction SilentlyContinue
    $navCfg = Join-Path $game 'left4dead2\cfg\maze_nav.cfg'
    New-Item -ItemType Directory -Force -Path (Split-Path $navCfg) | Out-Null
    @'
sv_cheats 1
bind F10 "nav_generate"
'@ | Set-Content -Path $navCfg -Encoding ASCII
    Start-Process -FilePath "C:\Program Files (x86)\Steam\Steam.exe" -ArgumentList @(
        '-applaunch','550','-game','left4dead2','-condebug','-console','-novid',
        '+sv_cheats','1','+exec','maze_nav.cfg','+map','maze_alone'
    ) | Out-Null
    Add-Type @'
using System;
using System.Runtime.InteropServices;
public class MazeNavKey {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
}
'@
    $waited = 0
    $seenGame = $false
    $sentNavKey = $false
    $lastNavSize = 0
    $stableTicks = 0
    while ($waited -lt 360) {
        Start-Sleep -Seconds 5
        $waited += 5
        $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue
        $running = [bool]$proc
        if ($running) { $seenGame = $true }

        # 地图加载完成后再注入 F10。日志里 MAZE_SPAWN_START 是本图出生点脚本标记，
        # 比“进程出现”可靠得多，避免在 loading 画面里把按键吃掉。
        if ($running -and -not $sentNavKey -and (Test-Path $log)) {
            $tail = (Get-Content $log -Tail 80 -ErrorAction SilentlyContinue) -join "`n"
            if ($tail -match 'MAZE_SPAWN_START|Creating dictionary maze_alone|Map: maze_alone') {
                Start-Sleep -Seconds 2
                try { [MazeNavKey]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch { }
                try { [MazeNavKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch { }
                try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch { }
                Start-Sleep -Milliseconds 800
                # F10 = VK 0x79, scan 0x44
                [MazeNavKey]::keybd_event(0x79, 0x44, 0, [UIntPtr]::Zero)
                Start-Sleep -Milliseconds 80
                [MazeNavKey]::keybd_event(0x79, 0x44, 2, [UIntPtr]::Zero)
                $sentNavKey = $true
                Write-Host '##PROG|35|地图已加载，已发送 nav_generate 按键'
            }
        }

        $gameNavNow = Join-Path $game 'left4dead2\maps\maze_alone.nav'
        if (Test-Path $gameNavNow) {
            $navSize = (Get-Item $gameNavNow).Length
            if ($navSize -gt 1024) {
                if ($navSize -eq $lastNavSize) { $stableTicks += 5 } else { $stableTicks = 0; $lastNavSize = $navSize }
                if ($stableTicks -ge 10) { break }
            }
        }
        # 只有确认游戏进程启动过、随后又退出，才视为异常退出；
        # 前 60 秒没有进程属于 Steam 冷启动窗口，继续等。
        if ($seenGame -and -not $running) { break }
    }
    # nav 已经写完时游戏通常还停在图里，主动关掉，避免占用 BSP / VPK。
    Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
    Start-Sleep -Seconds 3
    Write-Host "##PROG|40|nav 生成等待结束（${waited}s，F10=$sentNavKey）"

    # 取回 nav 到工作区
    $gameNav = Join-Path $game 'left4dead2\maps\maze_alone.nav'
    $navDest = Join-Path $root 'maps\maze_alone.nav'
    if (-not (Test-Path $gameNav)) { throw '游戏内未生成 nav（maze_alone.nav 缺失）' }
    Copy-Item $gameNav $navDest -Force
    # nav_generate 会给 BSP 补写 stringtable 字典等运行期数据，体积会比刚编译时大。
    # 把游戏写过的 BSP 取回工作区，后续 VPK 才会带上字典，避免
    # “Map maze_alone missing stringtable dictionary, don't ship this way!!!”。
    Copy-Item (Join-Path $gameMaps 'maze_alone.bsp') (Join-Path $root 'maps\maze_alone.bsp') -Force
    Write-Host "##PROG|45|已取回引擎 nav：$((Get-Item $gameNav).Length) 字节"
}

$navPath = Join-Path $root 'maps\maze_alone.nav'
if (-not (Test-Path $navPath) -or (Get-Item $navPath).Length -lt 1024) {
    throw "nav 异常：$navPath 小于 1KB，拒绝打包"
}

Write-Host '##PROG|60|打包 addon'
& (Join-Path $root 'tool\build_maze_addon.ps1')
if ($LASTEXITCODE -ne 0) { throw 'build_maze_addon 失败' }

Write-Host '##PROG|80|生成 VPK'
Push-Location $stage
& (Join-Path $bin 'vpk.exe') . | Out-Null
Pop-Location
$vpk = Join-Path $root 'maps\_maze_stage\..vpk'
if (-not (Test-Path $vpk)) { throw "VPK 未生成：$vpk" }
$normalVpk = Join-Path $root 'maps\_maze_stage\maze_alone_install.vpk'
Copy-Item $vpk $normalVpk -Force
Set-Content $cacheFile $cacheKey -Encoding ASCII

Write-Host '##PROG|92|安装到游戏'
New-Item -ItemType Directory -Force -Path $addons | Out-Null
Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
# 只关游戏本体。不要在这里杀 steam / steamwebhelper / SteamService：
# 它们与地图安装无关，杀掉会中断 Steam 的下载与授权，SteamService 还是系统服务。
Start-Sleep -Seconds 4
# 用 Windows 自带 robocopy 安装，绕过脚本进程复制限制
$installDir = Join-Path $root 'maps\_maze_install'
New-Item -ItemType Directory -Force -Path $installDir | Out-Null
Copy-Item $normalVpk (Join-Path $installDir 'maze_alone.vpk') -Force
& robocopy $installDir $addons 'maze_alone.vpk' /R:8 /W:2 /NJH /NJS /NFL /NDL | Out-Null
if ($LASTEXITCODE -le 7) {
    Write-Host '##PROG|100|完成'
    Write-Host 'Maze Alone 已生成并安装：maze_alone.vpk'
    exit 0
}
Start-Sleep -Seconds 4
& node (Join-Path $root 'tool\install_maze_vpk.mjs')
if ($LASTEXITCODE -ne 0) {
    Write-Host '##PROG|95|addons 被占用，关闭游戏进程后重试'
    # 只杀游戏本体，不杀 Steam。
    # 本仓库 p1_spawn_probe.ps1 第 9 行已经记过这个坑：强杀 Steam 会丢 Steam 票据，
    # 下次启动报 No Steam logon。真被 Steam 自己锁住时，手动关一下比强杀安全。
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 8
    & node (Join-Path $root 'tool\install_maze_vpk.mjs')
    for ($i = 0; $i -lt 5 -and $LASTEXITCODE -ne 0; $i++) {
        Start-Sleep -Seconds 3
        & node (Join-Path $root 'tool\install_maze_vpk.mjs')
    }
}
if ($LASTEXITCODE -eq 0) {
    Write-Host '##PROG|100|完成'
    Write-Host 'Maze Alone 已生成并安装：maze_alone.vpk'
    exit 0
}
# 游戏运行时 VPK 会被占用，先关闭游戏再安装
$running = Get-Process left4dead2 -ErrorAction SilentlyContinue
if ($running) {
    Write-Host '##PROG|94|检测到游戏运行，正在关闭以安装 VPK'
    $running | Stop-Process -Force
    Start-Sleep -Seconds 2
}
$dest = Join-Path $addons 'maze_alone.vpk'
$ok = $false
for ($i = 0; $i -lt 5; $i++) {
    try {
        Copy-Item $vpk $dest -Force -ErrorAction Stop
        $ok = $true
        break
    } catch {
        Start-Sleep -Seconds 1
    }
}
if (-not $ok) {
    Write-Host '##PROG|96|VPK 仍被占用：请手动关闭 Steam 后重试（脚本不再强杀 Steam）'
    # 这里历史上会 Stop-Process -Force 杀 Steam 来抢文件句柄，
    # 但强杀 Steam 会丢 Steam 票据、下次启动报 No Steam logon，代价比手动关一下大。
    # 所以改成只做有限重试，把「关 Steam」这件事交回给用户。
    for ($i = 0; $i -lt 8; $i++) {
        try { Copy-Item $vpk $dest -Force -ErrorAction Stop; $ok = $true; break }
        catch { Start-Sleep -Seconds 1 }
    }
}
if (-not $ok) {
    # 目标文件仍被占用：尝试删除/改名旧包
    try { Remove-Item $dest -Force -ErrorAction Stop } catch { }
    try { Rename-Item $dest ($dest + ".locked.bak") -Force -ErrorAction Stop } catch { }
    try { Copy-Item $vpk $dest -Force -ErrorAction Stop; $ok = $true } catch { }
}
if (-not $ok) {
    # 最后兜底：用新的 addon 文件名安装，避免旧文件锁死
    $alt = Join-Path $addons 'zzz_maze_alone.vpk'
    Copy-Item $vpk $alt -Force -ErrorAction Stop
    Write-Host '##PROG|98|旧包被占用，已写入 zzz_maze_alone.vpk'
    try { Remove-Item $dest -Force -ErrorAction SilentlyContinue } catch { }
    $ok = $true
}
if (-not $ok) {
    throw "无法写入 $dest，请关闭游戏/Steam 后重试"
}
Write-Host '##PROG|100|完成'
Write-Host 'Maze Alone 已生成并安装：maze_alone.vpk'


















