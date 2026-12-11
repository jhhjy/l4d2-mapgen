# =====================================================================
# tool/r512_navgen_batch.ps1 —— 批量给 15 图生成 NAV（夹具实体路线）
# ---------------------------------------------------------------------
# 流程（逐图串行，严格单游戏实例）：
#   1) 在定版构建目录里找 VMF / 正式 BSP；
#   2) 用 r511_make_navharness.ps1 注入 logic_auto+point_servercommand 并编译夹具；
#   3) 用 r511_navharness_run.ps1 起游戏等 NAV 落盘（sv_pausable 0 已解暂停）；
#   4) 用 r512_nav_patch_bspsize.mjs 把 NAV 头的 bsp_size 对齐正式 BSP；
#   5) 结果写 jsonl，已存在的 NAV 跳过（可断点续跑）。
#
# 用法：
#   & tool\r512_navgen_batch.ps1 -Maps @('all15_island_c1') -WaitSecondsPerMap 1800
# =====================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string[]]$Maps,
    [string]$BuildRoot = 'D:\L4D2_Work\_r511\build_final',
    [string]$HarnessRoot = 'D:\L4D2_Work\_r512\navharness',
    [string]$OutDir = 'D:\L4D2_Work\_r512\nav',
    [int]$WaitSecondsPerMap = 1800
)

$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
New-Item -ItemType Directory -Force -Path $OutDir, $HarnessRoot | Out-Null
$jsonl = Join-Path $OutDir 'navgen_batch.jsonl'

foreach ($map in $Maps) {
    $stamp = Get-Date -Format 'HH:mm:ss'
    $finalNav = Join-Path $OutDir ($map + '.nav')
    if ((Test-Path -LiteralPath $finalNav) -and (Get-Item -LiteralPath $finalNav).Length -gt 4096) {
        Write-Host ("[{0}] SKIP {1}（已有 NAV {2:N0} B）" -f $stamp, $map, (Get-Item -LiteralPath $finalNav).Length)
        continue
    }

    # 定位 VMF 与正式 BSP（按图名精确匹配，构建目录按类型分文件夹）
    $vmf = Get-ChildItem -LiteralPath $BuildRoot -Recurse -File -Filter ($map + '.vmf') | Select-Object -First 1
    $bsp = Get-ChildItem -LiteralPath $BuildRoot -Recurse -File -Filter ($map + '.bsp') | Select-Object -First 1
    if (-not $vmf -or -not $bsp) { Write-Host ("[{0}] MISS {1}：找不到 VMF 或 BSP" -f $stamp, $map); continue }

    # 1) 夹具编译（已存在且比 VMF 新就复用）
    $hBsp = Join-Path $HarnessRoot ($map + '.bsp')
    if ((-not (Test-Path -LiteralPath $hBsp)) -or ((Get-Item -LiteralPath $hBsp).LastWriteTime -lt (Get-Item -LiteralPath $vmf.FullName).LastWriteTime)) {
        Write-Host ("[{0}] HARNESS {1}" -f $stamp, $map)
        & (Join-Path $RepoRoot 'tool\r511_make_navharness.ps1') -Vmf @($vmf.FullName) -OutDir $HarnessRoot
    }

    # 2) 起游戏等 NAV（失败不抛，落 jsonl 后继续下一图）
    Write-Host ("[{0}] NAVGEN {1}（最多 {2} s）" -f $stamp, $map, $WaitSecondsPerMap)
    & (Join-Path $RepoRoot 'tool\r511_navharness_run.ps1') -Map $map -HarnessBsp $hBsp -WaitSeconds $WaitSecondsPerMap -KeepLoose

    # 3) 取游戏目录里的 loose NAV，补 bsp_size 后归档
    $looseNav = Join-Path 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps' ($map + '.nav')
    if ((Test-Path -LiteralPath $looseNav) -and (Get-Item -LiteralPath $looseNav).Length -gt 4096) {
        $patchOut = & node (Join-Path $RepoRoot 'tool\r512_nav_patch_bspsize.mjs') --nav $looseNav --bsp $bsp.FullName --out $finalNav
        $row = [ordered]@{ map = $map; ts = (Get-Date -Format 's'); nav = $finalNav; nav_bytes = (Get-Item -LiteralPath $finalNav).Length; bsp_bytes = (Get-Item -LiteralPath $bsp.FullName).Length; patch = ($patchOut -join ' ') }
        ($row | ConvertTo-Json -Compress) | Out-File -LiteralPath $jsonl -Append -Encoding utf8
        Write-Host ("[{0}] OK {1} nav={2:N0} B" -f (Get-Date -Format 'HH:mm:ss'), $map, $row.nav_bytes)
    } else {
        $row = [ordered]@{ map = $map; ts = (Get-Date -Format 's'); nav = $null; nav_bytes = 0; bsp_bytes = (Get-Item -LiteralPath $bsp.FullName).Length; patch = 'NAV_NOT_READY' }
        ($row | ConvertTo-Json -Compress) | Out-File -LiteralPath $jsonl -Append -Encoding utf8
        Write-Host ("[{0}] FAIL {1}：NAV 未落盘" -f (Get-Date -Format 'HH:mm:ss'), $map)
    }
}
Write-Host 'BATCH_DONE'
