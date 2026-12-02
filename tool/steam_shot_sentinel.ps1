# steam_shot_sentinel.ps1
# 用途：守住「测试截图不许进 Steam 截图库」这条硬规则。
#
# 背景（为什么需要它）：
#   游戏内 `screenshot` 命令会把 TGA 写进
#     <游戏>\left4dead2\screenshots
#   Steam 立刻把它转成 jpg 收进
#     <Steam>\userdata\<账号>\760\remote\550\screenshots
#   并把条目登记进 760\screenshots.vdf。只删 TGA 不会让 Steam 界面里的条目消失。
#   2026-12-02 累计被塞进 115 张，用户明确反感（原话「又在steam上截图」）。
#
# 两种模式：
#   -Mode Check （默认）只报告，不动任何文件。判断库是否被污染。
#   -Mode Purge 把文件移到 D 盘隔离区，再把 vdf 里「文件已不存在」的条目摘掉。
#
# Purge 的边界（重要）：
#   * 加上 -Since 就只处理这个时间点之后产生的文件 —— 这是自动轮次的安全用法：
#     开轮时记下时刻，收口时 -Purge -Since <开轮时刻>，只会清掉本轮自己拍的。
#   * 不带 -Since 会搬走目录内全部文件，仅在你已确认全是测试产物时使用。
#   * vdf 只摘「对应文件已不在盘上」的条目，所以用户自己按 F12 截的图
#     （文件还在）永远不会被误删条目。
#
# 返回码：0 = 干净 / 处理成功；1 = Check 模式下发现污染

param(
    [ValidateSet('Check', 'Purge')]
    [string]$Mode = 'Check',

    # 只处理这个时刻之后写入的文件；不传则处理全部
    [datetime]$Since,

    # 隔离区根目录（D 盘，遵循重型临时文件放 D 盘的约定）
    [string]$QuarantineRoot = 'D:\L4D2_Work\shot_quarantine',

    # 游戏截图目录
    [string]$GameShotDir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\screenshots',

    # Steam 账号数据根（760 目录）
    [string]$SteamUserRoot = 'C:\Program Files (x86)\Steam\userdata\1588965629\760',

    # L4D2 的 appid
    [string]$AppId = '550'
)

$ErrorActionPreference = 'Stop'
$enc = New-Object Text.UTF8Encoding($false)

# ---------- 采集三个位置的现状 ----------
function Get-State {
    $st = [ordered]@{}

    # 1. 游戏内 TGA/JPG
    $g = if (Test-Path -LiteralPath $GameShotDir) {
        @(Get-ChildItem -LiteralPath $GameShotDir -File -ErrorAction SilentlyContinue)
    } else { @() }
    if ($Since) { $g = @($g | Where-Object { $_.LastWriteTime -ge $Since }) }
    $st.GameFiles = $g

    # 2. Steam 库里的 jpg
    $libDir = Join-Path $SteamUserRoot "remote\$AppId\screenshots"
    $s = if (Test-Path -LiteralPath $libDir) {
        @(Get-ChildItem -LiteralPath $libDir -File -ErrorAction SilentlyContinue)
    } else { @() }
    if ($Since) { $s = @($s | Where-Object { $_.LastWriteTime -ge $Since }) }
    $st.SteamFiles = $s
    $st.SteamLibDir = $libDir

    # 3. 缩略图
    $thumbDir = Join-Path $libDir 'thumbnails'
    $t = if (Test-Path -LiteralPath $thumbDir) {
        @(Get-ChildItem -LiteralPath $thumbDir -File -ErrorAction SilentlyContinue)
    } else { @() }
    if ($Since) { $t = @($t | Where-Object { $_.LastWriteTime -ge $Since }) }
    $st.ThumbFiles = $t

    # 4. vdf 索引
    $vdf = Join-Path $SteamUserRoot 'screenshots.vdf'
    $st.VdfPath = $vdf
    $st.VdfExists = Test-Path -LiteralPath $vdf
    return $st
}

# ---------- 打印报告 ----------
function Write-Report {
    param($St, [string]$Title)
    Write-Output "==== $Title ===="
    foreach ($pair in @(
            @{ N = '游戏内 screenshots'; F = $St.GameFiles },
            @{ N = 'Steam 库 jpg';      F = $St.SteamFiles },
            @{ N = 'Steam 缩略图';      F = $St.ThumbFiles })) {
        $n = $pair.F.Count
        $mb = if ($n -gt 0) { [math]::Round((($pair.F | Measure-Object Length -Sum).Sum) / 1MB, 1) } else { 0 }
        Write-Output ("  {0,-20} {1,4} 个 / {2,7} MB" -f $pair.N, $n, $mb)
    }
    Write-Output "  vdf 存在: $($St.VdfExists)"
}

# ---------- 解析 vdf，统计并摘除失效条目 ----------
# 返回 @{ Removed = n; Kept = n; Text = 新文本 }
function Edit-Vdf {
    param([string]$Path, [switch]$Apply)

    $t = [IO.File]::ReadAllText($Path, $enc)
    $lines = [regex]::Split($t, "`r?`n")

    # screenshots.vdf 结构：顶层 "screenshots" { "<appid>" { "<序号>" { ... } } }
    # 这里用行级状态机，不整文件重排，最大限度保留原格式。
    #
    # 关键：必须按「嵌套深度」判断哪一行才是条目块的开头。
    # 只看「"数字" 后跟 {」会把 app 段头（"1203220"）也当条目块吞掉整段，
    # 那样同一个 app 下的多条记录只会被算成 1 条 —— 实测踩过这个坑（少算一条）。
    # 条目块一定处在 depth==2：screenshots(0→1) > app(1→2) > 条目。
    $out = New-Object System.Collections.Generic.List[string]
    $i = 0
    $removed = 0
    $kept = 0
    $depth = 0
    # vdf 里的 "filename" 是相对 760\remote 的路径（形如 550/screenshots/xxx.jpg），
    # 不是相对 userdata\<账号> —— 这一点踩过坑：基准写错会把别的游戏的正常截图
    # 全判成「失效条目」。
    $steamBase = Join-Path $SteamUserRoot 'remote'
    while ($i -lt $lines.Count) {
        $line = $lines[$i]

        # 条目块起始：已经在 app 段内（depth==2），本行是纯数字键，下一行是 {
        $isEntry = ($depth -eq 2) -and
                   ($line -match '^\s+"(\d+)"\s*$') -and
                   (($i + 1) -lt $lines.Count) -and
                   ($lines[$i + 1] -match '^\s*\{\s*$')
        if ($isEntry) {
            # 从下一行的 { 开始配平，找到这个条目的收尾 }
            $start = $i
            $b = 0
            $end = -1
            for ($j = $i + 1; $j -lt $lines.Count; $j++) {
                $b += ([regex]::Matches($lines[$j], '\{')).Count
                $b -= ([regex]::Matches($lines[$j], '\}')).Count
                if ($b -le 0) { $end = $j; break }
            }
            if ($end -gt 0) {
                $block = ($lines[$start..$end] -join "`n")
                $fm = [regex]::Match($block, '"filename"\s+"([^"]+)"')
                if ($fm.Success) {
                    $rel = $fm.Groups[1].Value -replace '/', '\'
                    $abs = Join-Path $steamBase $rel
                    if (-not (Test-Path -LiteralPath $abs)) {
                        # 文件已不在盘上 -> 整块丢弃。块内花括号配平，depth 不变
                        $removed++
                        $i = $end + 1
                        continue
                    }
                }
                $kept++
                foreach ($ln in $lines[$start..$end]) { $out.Add($ln) }
                $i = $end + 1
                continue
            }
        }
        $out.Add($line)
        $depth += ([regex]::Matches($line, '\{')).Count
        $depth -= ([regex]::Matches($line, '\}')).Count
        $i++
    }

    $new = ($out -join "`r`n")
    if ($Apply -and $removed -gt 0) {
        Copy-Item -LiteralPath $Path -Destination "$Path.bak-sentinel" -Force
        [IO.File]::WriteAllText($Path, $new, $enc)
    }
    return [pscustomobject]@{ Removed = $removed; Kept = $kept; Text = $new }
}

# ---------- 主流程 ----------
$st = Get-State
Write-Report -St $st -Title ("当前状态" + $(if ($Since) { "（只看 $($Since.ToString('yyyy-MM-dd HH:mm:ss')) 之后）" } else { "" }))

# vdf 里属于本 app、但文件已不在的条目
$vdfStat = $null
if ($st.VdfExists) {
    $vdfStat = Edit-Vdf -Path $st.VdfPath -Apply:($Mode -eq 'Purge')
    Write-Output "  vdf 有效条目 $($vdfStat.Kept) 条，失效条目 $($vdfStat.Removed) 条"
}

$dirty = ($st.GameFiles.Count + $st.SteamFiles.Count + $st.ThumbFiles.Count)
if ($dirty -gt 0) { Write-Output "  判定: 有污染（$dirty 个文件）" }
elseif ($vdfStat -and $vdfStat.Removed -gt 0) { Write-Output "  判定: 只剩索引残留" }
else { Write-Output "  判定: 干净" }

if ($Mode -eq 'Check') {
    if ($dirty -gt 0 -or ($vdfStat -and $vdfStat.Removed -gt 0)) { exit 1 }
    exit 0
}

# ---------- Purge ----------
if ($dirty -eq 0) {
    Write-Output "不必 Purge：三个位置都没有文件。"
    exit 0
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$qGame = Join-Path $QuarantineRoot "$stamp\game_screenshots"
$qLib = Join-Path $QuarantineRoot "$stamp\steam_library"
$qThumb = Join-Path $QuarantineRoot "$stamp\steam_thumbnails"
foreach ($d in @($qGame, $qLib, $qThumb)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }

$moved = 0
foreach ($f in $st.GameFiles) { Move-Item -LiteralPath $f.FullName -Destination (Join-Path $qGame $f.Name) -Force; $moved++ }
foreach ($f in $st.SteamFiles) { Move-Item -LiteralPath $f.FullName -Destination (Join-Path $qLib $f.Name) -Force; $moved++ }
foreach ($f in $st.ThumbFiles) { Move-Item -LiteralPath $f.FullName -Destination (Join-Path $qThumb $f.Name) -Force; $moved++ }
Write-Output "已隔离 $moved 个文件 -> $QuarantineRoot\$stamp"

# 文件搬完后 vdf 里那些条目就变成失效了，重新扫一遍并摘除
$vdfStat2 = Edit-Vdf -Path $st.VdfPath -Apply
Copy-Item -LiteralPath $st.VdfPath -Destination (Join-Path $QuarantineRoot "$stamp\meta-screenshots.vdf") -Force -ErrorAction SilentlyContinue
Write-Output "vdf 有效条目 $($vdfStat2.Kept) 条，失效条目 $($vdfStat2.Removed) 条（已摘除）"

$after = Get-State
Write-Report -St $after -Title "处理后复核"
exit 0
