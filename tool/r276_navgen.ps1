# ===========================================================================
# r276_navgen.ps1 —— 单图 NAV 重建（只做 maze_alone，复用已验证的控制台注入法）
# ===========================================================================
# 链条：
#   1. 把刚编译好的 maps\maze_alone.bsp 放进游戏 left4dead2\maps（可写）
#   2. 删掉旧 nav（避免引擎直接复用旧导航）
#   3. 调 nav_generate_in_game.ps1：进图后键入 nav_generate，等 nav 落盘
#   4. 校验 nav：存在、>1KB、header 里的 BSP 长度等于新 BSP 大小
#   5. 把引擎写过的 BSP（含 stringtable 字典）与 nav 取回工作区
#   6. 写 reports\r276_navgen.json 记录哈希/大小/耗时
# 依赖：tool\nav_generate_in_game.ps1（已存在，硬编码 maze_alone）
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$map = 'maze_alone'
$projBsp = Join-Path $root "maps\$map.bsp"
$projNav = Join-Path $root "maps\$map.nav"
$gameBsp = Join-Path $game "left4dead2\maps\$map.bsp"
$gameNav = Join-Path $game "left4dead2\maps\$map.nav"
$outJson = Join-Path $root 'reports\r276_navgen.json'

function Get-Sha([string]$p) { if (Test-Path -LiteralPath $p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash } else { '' } }

if (-not (Test-Path -LiteralPath $projBsp)) { throw "缺少编译产物 $projBsp" }
$bpsSize = (Get-Item -LiteralPath $projBsp).Length
$bspSha = Get-Sha $projBsp
Write-Host ("[step1] 安装可写 BSP：{0} B / {1}" -f $bpsSize, $bspSha)

Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
Start-Sleep -Seconds 2
Copy-Item -LiteralPath $projBsp -Destination $gameBsp -Force
if (Test-Path -LiteralPath $gameNav) { Move-Item -LiteralPath $gameNav -Destination ($gameNav + '.pre_r276.bak') -Force }

$sw = [System.Diagnostics.Stopwatch]::StartNew()
# 控制台注入法：进图 → 键入 nav_generate → 等 nav
& 'C:\Users\<user>\AppData\Local\Doubao\User Data\sandbox_runtime\bases\fa694f517e5995233c80a9a8db5212c2\pwsh\pwsh.exe' -NoProfile -File (Join-Path $root 'tool\nav_generate_in_game.ps1') 2>&1 | ForEach-Object { Write-Host $_ }
$sw.Stop()

if (-not (Test-Path -LiteralPath $gameNav)) { throw '游戏内没有生成 nav' }
$navBytes = [System.IO.File]::ReadAllBytes($gameNav)
if ($navBytes.Length -lt 1024) { throw "nav 太小：$($navBytes.Length)" }
$embedded = [BitConverter]::ToUInt32($navBytes, 12)
$gameBspSize = (Get-Item -LiteralPath $gameBsp).Length
Write-Host ("[step4] nav={0} B, header_bsp={1}, game_bsp={2}" -f $navBytes.Length, $embedded, $gameBspSize)

# 取回工作区（引擎写过的 BSP 带 stringtable 字典，必须回写）
Copy-Item -LiteralPath $gameNav -Destination $projNav -Force
Copy-Item -LiteralPath $gameBsp -Destination $projBsp -Force

$result = [ordered]@{
    round        = 'R276'
    map          = $map
    compile_bsp_bytes = $bpsSize
    compile_bsp_sha256 = $bspSha
    game_bsp_bytes = $gameBspSize
    game_bsp_sha256 = Get-Sha $gameBsp
    nav_bytes    = (Get-Item -LiteralPath $projNav).Length
    nav_sha256   = Get-Sha $projNav
    nav_header_bsp_size = $embedded
    header_matches_bsp = ($embedded -eq $gameBspSize)
    elapsed_sec  = [math]::Round($sw.Elapsed.TotalSeconds, 1)
    project_game_same_hash = ((Get-Sha $projBsp) -eq (Get-Sha $gameBsp)) -and ((Get-Sha $projNav) -eq (Get-Sha $gameNav))
}
$result | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $outJson -Encoding utf8
Write-Host ($result | ConvertTo-Json -Depth 4)