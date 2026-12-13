# r519_shotretain.ps1 —— 截图留存治理（Steam 镜像清出 + tga 回收 + 热目录 500 张上限）
# 背景：L4D2 的 screenshot 命令会被 Steam 截屏钩子镜像一份到 userdata\760\remote\550\screenshots，
#       没有 cvar 能关；只能在每轮拍摄后把镜像搬走，保证 Steam 截图库回到 0。
# 规矩：本机删除一律走回收站（SendToRecycleBin），不做硬删；无人值守只许 -DryRun，-Apply 由主代理手动调。
param(
    [switch]$Apply,
    [string]$SteamUser  = '1588965629',
    [string]$SteamLib   = '',
    [string]$GameShots  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\screenshots',
    [string]$ObserveDir = 'D:\L4D2_Work\_r517\observe\shots',
    [string]$MirrorDir  = 'D:\L4D2_Work\_r517\observe\shots\steam_echo',
    [int]$HotCap        = 500
)

$ErrorActionPreference = 'Continue'
if (-not $SteamLib) {
    $SteamLib = "C:\Program Files (x86)\Steam\userdata\$SteamUser\760\remote\550\screenshots"
}

function Get-BytesMB { param($items) [math]::Round((($items | Measure-Object Length -Sum).Sum) / 1MB, 1) }

$result = [ordered]@{
    mode        = if ($Apply) { 'Apply' } else { 'DryRun' }
    time        = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
    steam_lib   = $SteamLib
    steam_count = 0
    steam_mb    = 0
    game_tga    = 0
    game_tga_mb = 0
    observe_cnt = 0
    observe_mb  = 0
    overflow    = 0
    moved       = 0
    recycled    = 0
    notes       = @()
}

# 1) Steam 截图库：全部搬走（这里只有 550 的图，属于我们自动拍摄或历史拍摄）
if (Test-Path -LiteralPath $SteamLib) {
    $sf = Get-ChildItem -LiteralPath $SteamLib -File -ErrorAction SilentlyContinue
    $result.steam_count = $sf.Count
    $result.steam_mb    = Get-BytesMB $sf
} else {
    $result.notes += "Steam 截图库不存在：$SteamLib"
}

# 2) 游戏目录 tga 源片：只回收 tga，jpg 留作证据
if (Test-Path -LiteralPath $GameShots) {
    $tga = Get-ChildItem -LiteralPath $GameShots -Filter *.tga -File -ErrorAction SilentlyContinue
    $result.game_tga    = $tga.Count
    $result.game_tga_mb = Get-BytesMB $tga
} else {
    $result.notes += "游戏截图目录不存在：$GameShots"
}

# 3) 热目录 500 张上限（只看 observe\shots 顶层的 jpg/png，拼版包不计）
if (Test-Path -LiteralPath $ObserveDir) {
    $obs = Get-ChildItem -LiteralPath $ObserveDir -File -Include *.jpg,*.png -ErrorAction SilentlyContinue
    $result.observe_cnt = $obs.Count
    $result.observe_mb  = Get-BytesMB $obs
    if ($obs.Count -gt $HotCap) { $result.overflow = $obs.Count - $HotCap }
}

if ($Apply) {
    # 3.1 搬 Steam 镜像：按日期分目录，避免和热目录 500 张抢配额
    if ($result.steam_count -gt 0) {
        $dayDir = Join-Path $MirrorDir (Get-Date -Format 'yyyyMMdd')
        New-Item -ItemType Directory -Force -Path $dayDir | Out-Null
        foreach ($f in (Get-ChildItem -LiteralPath $SteamLib -File)) {
            try { Move-Item -LiteralPath $f.FullName -Destination (Join-Path $dayDir $f.Name) -ErrorAction Stop; $result.moved++ }
            catch { $result.notes += "搬移失败：$($f.Name)" }
        }
    }
    # 3.2 tga 进回收站
    Add-Type -AssemblyName Microsoft.VisualBasic
    foreach ($t in (Get-ChildItem -LiteralPath $GameShots -Filter *.tga -File -ErrorAction SilentlyContinue)) {
        try {
            [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($t.FullName, 'OnlyErrorDialogs', 'SendToRecycleBin')
            $result.recycled++
        } catch { $result.notes += "回收失败：$($t.Name)" }
    }
    # 3.3 超 500 张时按最旧优先进回收站（拼版包在 sheets 下，不在本目录，天然不受影响）
    if ($result.overflow -gt 0) {
        $old = Get-ChildItem -LiteralPath $ObserveDir -File -Include *.jpg,*.png | Sort-Object LastWriteTime | Select-Object -First $result.overflow
        foreach ($o in $old) {
            try {
                [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($o.FullName, 'OnlyErrorDialogs', 'SendToRecycleBin')
                $result.recycled++
            } catch { $result.notes += "回收失败：$($o.Name)" }
        }
    }
    $result.steam_count_after = (Get-ChildItem -LiteralPath $SteamLib -File -ErrorAction SilentlyContinue | Measure-Object).Count
} else {
    $result.notes += 'DryRun：未搬移、未回收。要执行请加 -Apply'
}

$result | ConvertTo-Json -Depth 4