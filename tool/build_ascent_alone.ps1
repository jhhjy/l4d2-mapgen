# ===========================================================================
# build_ascent_alone.ps1 —— 爬山/攀升地图一键出图、导航、打包、安装
# ===========================================================================
# 与 build_maze_alone.ps1 分开，原因是爬山图的可行走面不是平面网格，
# 而是“位移山体 + 实体盘山道”；nav 生成靠玩家出生后发 nav_generate，
# 不需要额外标记可行走面。
#
# 关键踩坑（已实机验证）：
#   直接 nav_generate 曾报 No valid walkable seed positions；
#   实际原因是命令发得太早，玩家还没在地图上出生，引擎拿不到种子。
#   现在等日志出现 Players: 后再等 20 秒，只发一次 F9（nav_generate; nav_save）；
#   F9+F10 连发会让第二次 nav_generate 把第一次的有效 NAV 覆盖成 42 字节。
#   L4D2 没有 nav_mark_walkable，旧 F9 的 mark 绑定已删。
#
# 进度协议：Write-Host '##PROG|NN|消息'，GUI 用正则抓 NN 刷新进度条。
#
# 参数：
#   -Seed 20261124   地形噪声/点缀种子；盘山道布局固定
#   -SkipNavGen      跳过游戏内 nav，直接复用 maps\maze_ascent.nav
#   -NoInstall       只出 VPK，不复制进 addons
#   -Unlocked        安全屋门不锁（验收/快速通关）
# ===========================================================================
param(
    [string]$Seed = '20261124',
    [switch]$SkipNavGen,
    [switch]$SkipCompile,
    [switch]$NoInstall,
    [switch]$Unlocked
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root

$mapName = 'maze_ascent'
$title = 'Mountain Ascent'
$desc = 'Climb the switchback trail, collect three gas cans, power the summit generators and reach the safe room.'
$env:MAZE_OUT = $mapName
$env:MAZE_COMPILE = '1'
$env:MAZE_SEED = $Seed
$env:MAZE_GATE_LOCKED = if ($Unlocked) { '0' } else { '1' }
$env:MAZE_BOSS = '1'
$env:MAZE_TRAPS = '0'

# 自动定位 L4D2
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
    throw '找不到 Left 4 Dead 2，请设置环境变量 L4D2_GAME'
}
$env:L4D2_GAME = $game
$bin = Join-Path $game 'bin'
$gameMaps = Join-Path $game 'left4dead2\maps'
$addons = Join-Path $game 'left4dead2\addons'

# Python 必须带 srctools
$pyCandidates = @()
if ($env:MAZE_PYTHON) { $pyCandidates += $env:MAZE_PYTHON }
$pyCandidates += 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$cmdPython = (Get-Command python -ErrorAction SilentlyContinue).Source
if ($cmdPython) { $pyCandidates += $cmdPython }
$pyExe = $null
foreach ($cand in $pyCandidates) {
    if (Test-Path $cand) {
        & $cand -c 'import srctools' 2>$null
        if ($LASTEXITCODE -eq 0) { $pyExe = $cand; break }
    }
}
if (-not $pyExe) { throw '未找到带 srctools 的 Python' }

# ---------------------------------------------------------------------------
# 1) 生成统一路面材质，再生成 VMF/BSP
# ---------------------------------------------------------------------------
Write-Host '##PROG|4|生成统一砾石路面材质'
& $pyExe (Join-Path $root 'tool\make_ascent_road_tex.py')
if ($LASTEXITCODE -ne 0) { throw 'make_ascent_road_tex.py 失败' }
Write-Host '##PROG|8|生成爬山 VMF/BSP'
if ($SkipCompile) {
    Write-Host '##PROG|25|跳过编译（-SkipCompile），直接复用 maps 下现有 BSP'
} else {
    & $pyExe (Join-Path $root 'tool\make_ascent_alone.py')
    if ($LASTEXITCODE -ne 0) { throw 'make_ascent_alone.py 失败' }
    Write-Host '##PROG|25|BSP 已编译'
}

# ---------------------------------------------------------------------------
# 2) 游戏内生成 NAV
# ---------------------------------------------------------------------------
if (-not $SkipNavGen) {
    Write-Host '##PROG|30|准备启动游戏并生成 NAV'
    New-Item -ItemType Directory -Force -Path $gameMaps | Out-Null
    Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
    Start-Sleep -Seconds 2
    # VPK 里的 BSP 只读，nav 必须写在 left4dead2\maps 下的裸 BSP 旁边
    foreach ($name in @("$mapName.vpk", "zzz_$mapName.vpk")) {
        $p = Join-Path $addons $name
        if (Test-Path $p) { Move-Item $p ($p + '.bak-before-nav') -Force }
    }
    Copy-Item (Join-Path $root "maps\$mapName.bsp") (Join-Path $gameMaps "$mapName.bsp") -Force
    Remove-Item (Join-Path $gameMaps "$mapName.nav") -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1

    $log = Join-Path $game 'left4dead2\console.log'
    Remove-Item $log -Force -ErrorAction SilentlyContinue
    $cfg = Join-Path $game "left4dead2\cfg\maze_nav_ascent.cfg"
    New-Item -ItemType Directory -Force -Path (Split-Path $cfg) | Out-Null
    @'
sv_cheats 1
bind F10 "nav_generate"
bind F9 "nav_generate; nav_save"
'@ | Set-Content -Path $cfg -Encoding ASCII

    Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
        '-applaunch','550','-game','left4dead2','-condebug','-console','-novid',
        '+sv_cheats','1','+exec','maze_nav_ascent.cfg','+map',$mapName
    ) | Out-Null

    Add-Type @'
using System;
using System.Runtime.InteropServices;
public class AscentNavKey {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
}
'@

    $waited = 0
    $seenGame = $false
    $sentMark = $false
    $sentGen = $false
    $lastNavSize = 0
    $stableTicks = 0
    while ($waited -lt 420) {
        Start-Sleep -Seconds 5
        $waited += 5
        $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue
        $running = [bool]$proc
        if ($running) { $seenGame = $true }

        if ($running -and (Test-Path $log)) {
            $tail = (Get-Content $log -Tail 100 -ErrorAction SilentlyContinue) -join "`n"
            if (-not $sentMark -and $tail -match "Map: $mapName" -and $tail -match 'Players: .* humans') {
                # 等玩家真正出生再生成 NAV；只看到 Map 就发 F10 会得到
                # “No valid walkable seed positions”。
                Start-Sleep -Seconds 20
                try { [AscentNavKey]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch { }
                try { [AscentNavKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch { }
                try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch { }
                Start-Sleep -Milliseconds 700
                # L4D2 没有 nav_mark_walkable；直接等玩家在地图上出生，
                # 再让 nav_generate 用 info_player_start 做种子。
                $sentMark = $true
                Write-Host '##PROG|35|地图已加载且玩家已出生，准备 nav_generate'
            } elseif ($sentMark -and -not $sentGen) {
                Start-Sleep -Seconds 5
                try { [AscentNavKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch { }
                try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch { }
                # 只发一次 F9：nav_generate + nav_save；F10 的第二次 nav_generate
                # 会把第一次的有效 NAV 覆盖成 42 字节（本次实机踩过）。
                [AscentNavKey]::keybd_event(0x78, 0x43, 0, [UIntPtr]::Zero)
                Start-Sleep -Milliseconds 80
                [AscentNavKey]::keybd_event(0x78, 0x43, 2, [UIntPtr]::Zero)
                $sentGen = $true
                Write-Host '##PROG|38|已发送 nav_generate（只按一次 F9），等待引擎生成 .nav'
            }
        }

        $gameNavNow = Join-Path $gameMaps "$mapName.nav"
        if (Test-Path $gameNavNow) {
            $navSize = (Get-Item $gameNavNow).Length
            if ($navSize -gt 1024) {
                if ($navSize -eq $lastNavSize) { $stableTicks += 5 } else { $stableTicks = 0; $lastNavSize = $navSize }
                if ($stableTicks -ge 10) { break }
            }
        }
        if ($seenGame -and -not $running) { break }
    }
    Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
    Start-Sleep -Seconds 3

    $gameNav = Join-Path $gameMaps "$mapName.nav"
    if (-not (Test-Path $gameNav)) {
        $tailMsg = if (Test-Path $log) { (Get-Content $log -Tail 40 -ErrorAction SilentlyContinue) -join "`n" } else { '' }
        throw "游戏内未生成 $mapName.nav；末尾日志：`n$tailMsg"
    }
    Copy-Item $gameNav (Join-Path $root "maps\$mapName.nav") -Force
    # 把引擎写过的 BSP 取回：nav_generate 会给 BSP 补 stringtable 字典，
    # 不取回就打包会出现 missing stringtable dictionary。
    Copy-Item (Join-Path $gameMaps "$mapName.bsp") (Join-Path $root "maps\$mapName.bsp") -Force
    Write-Host "##PROG|45|已取回 nav：$((Get-Item $gameNav).Length) 字节"
} else {
    Write-Host '##PROG|45|跳过 nav 生成（-SkipNavGen）'
}

$navPath = Join-Path $root "maps\$mapName.nav"
if (-not (Test-Path $navPath) -or (Get-Item $navPath).Length -lt 1024) {
    throw "nav 异常：$navPath 小于 1KB，拒绝打包"
}

# L4D2 的 mission Name 只允许字母数字，下划线会被 MissionManager 拒绝，
# 战役列表里就不会出现这张图。地图文件名仍保留 maze_ascent，
# 这里单独用 mazeascent 作为 mission 名。
$missionName = 'mazeascent'

# ---------------------------------------------------------------------------
# 3) 组装 addon
# ---------------------------------------------------------------------------
Write-Host '##PROG|60|组装爬山 addon（BSP + NAV + mission）'
$stage = Join-Path $root 'maps\_ascent_stage'
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Force -Path (Join-Path $stage 'maps'), (Join-Path $stage 'missions') | Out-Null
Copy-Item (Join-Path $root "maps\$mapName.bsp") (Join-Path $stage "maps\$mapName.bsp") -Force
Copy-Item $navPath (Join-Path $stage "maps\$mapName.nav") -Force
# v32 自定义砾石土路材质；沙袋已回退到原版米黄贴图，不再带黄色材质覆盖
$assets = Join-Path $root 'maps\_ascent_assets'
if (Test-Path $assets) {
    Copy-Item (Join-Path $assets '*') $stage -Recurse -Force
    Write-Host '##PROG|62|已打入自定义路面材质'
}

$addon = @"
"AddonInfo"
{
	"addonSteamAppID" "550"
	"addontitle" "$title"
	"addonversion" "1"
	"addonauthor" "coord2map"
	"addondescription" "$desc"
	"addonContent_Campaign" "1"
}
"@
Set-Content (Join-Path $stage 'addoninfo.txt') $addon -Encoding UTF8

$mission = @"
"mission"
{
	"Name"		"$missionName"
	"Version"	"1"
	"Author"	"coord2map"
	"DisplayTitle"	"$title"
	"Description"	"$desc"
	"modes"
	{
		"coop"
		{
			"1" { "Map" "$mapName" "DisplayName" "1: Mountain Ascent" }
		}
	}
}
"@
Set-Content (Join-Path $stage "missions\$missionName.txt") $mission -Encoding UTF8

# ---------------------------------------------------------------------------
# 4) 打包 VPK
# ---------------------------------------------------------------------------
Write-Host '##PROG|78|生成 VPK'
$vpkExe = Join-Path $bin 'vpk.exe'
Push-Location $stage
& $vpkExe . | Out-Null
Pop-Location
$vpkRaw = Join-Path $stage '..vpk'
if (-not (Test-Path $vpkRaw)) { throw "VPK 未生成：$vpkRaw" }
$vpk = Join-Path $root "maps\${mapName}_install.vpk"
Copy-Item $vpkRaw $vpk -Force
Write-Host "##PROG|85|VPK：$vpk"

# ---------------------------------------------------------------------------
# 5) 安装
# ---------------------------------------------------------------------------
if ($NoInstall) {
    Write-Host '##PROG|100|完成（-NoInstall，未复制进 addons）'
    Write-Host "Mountain Ascent 已生成：$vpk"
    exit 0
}
Write-Host '##PROG|92|安装到游戏 addons'
New-Item -ItemType Directory -Force -Path $addons | Out-Null
Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
Start-Sleep -Seconds 4
$installDir = Join-Path $root 'maps\_ascent_install'
New-Item -ItemType Directory -Force -Path $installDir | Out-Null
Copy-Item $vpk (Join-Path $installDir "$mapName.vpk") -Force
& robocopy $installDir $addons "$mapName.vpk" /R:8 /W:2 /NJH /NJS /NFL /NDL | Out-Null
if ($LASTEXITCODE -le 7) {
    Write-Host '##PROG|100|完成'
    Write-Host "Mountain Ascent 已生成并安装：$mapName.vpk"
    exit 0
}
# addons 被占用：先试备用名，再让用户手动关 Steam
$alt = Join-Path $addons "zzz_$mapName.vpk"
try {
    Copy-Item $vpk $alt -Force -ErrorAction Stop
    Write-Host '##PROG|98|旧包被占用，已写入备用文件名'
    Write-Host "Mountain Ascent 已生成：$alt"
    exit 0
} catch { }
throw "无法写入 $addons\$mapName.vpk；请先关闭游戏/Steam 后重试"
