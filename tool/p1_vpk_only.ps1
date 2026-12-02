# [DSH-AUDIT-20261118]
# 用途：验证"游戏到底是从 addon VPK 读图，还是从 maps 目录的松散文件读图"。
#   步骤：移走 maps 里的松散 bsp/nav -> 调 build_maze_addon 重打包 -> vpk.exe 打包 -> 装进 addons
#   -> 启动看能否加载、看 bsp 里还有没有 maze_spawn_probe 这个实体名。
# 已知隐患：
#   1) L30 调 build_maze_addon.ps1 时没传 -Variant，固定走 play 变体，要 verify 得改这里。
#   2) 移走的松散文件存在 maps\_loose_bak，恢复时要手动搬回。
#   3) 判定"probe 在 bsp 里"用的是 ASCII 读整个 bsp 再正则——可行，因为实体名在 ENTITIES lump 里是明文。
$ErrorActionPreference = 'Stop'
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$mapdir = Join-Path $g 'left4dead2\maps'
$addons = Join-Path $g 'left4dead2\addons'
$log = Join-Path $g 'left4dead2\console.log'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$wsBsp = Join-Path $w 'maps\maze_alone.bsp'
Say ("workspace bsp size = " + (Get-Item $wsBsp).Length)
Say ("workspace bsp has probe = " + ([regex]::IsMatch([System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($wsBsp)), 'maze_spawn_probe')))

# 1) 备份并移走地图目录里的松散 bsp/nav，让游戏只能从 addons VPK 读
$bak = Join-Path $w 'maps\_loose_bak'
New-Item -ItemType Directory -Force -Path $bak | Out-Null
foreach ($n in 'maze_alone.bsp','maze_alone.nav','maze_alone_nav.txt') {
  $p = Join-Path $mapdir $n
  if (Test-Path $p) {
    Move-Item $p (Join-Path $bak ($n + '.' + (Get-Date -Format 'HHmmss'))) -Force
    Say ("moved out loose " + $n)
  }
}

# 2) 用 workspace 的 bsp 重建 addon vpk
$stage = Join-Path $w 'maps\_maze_stage'
& pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $w 'tool\build_maze_addon.ps1')
Say ("stage rc=" + $LASTEXITCODE)
Say ("staged bsp = " + (Get-Item (Join-Path $stage 'maps\maze_alone.bsp')).Length)

# 3) 若 stage 里 nav 存在则一并带；否则仅 bsp
Push-Location $stage
& (Join-Path $g 'bin\vpk.exe') .
Pop-Location
$vpk = Join-Path $w 'maps\_maze_stage.vpk'
if (-not (Test-Path $vpk)) { throw 'vpk not generated' }
Copy-Item $vpk (Join-Path $addons 'maze_alone.vpk') -Force
Say ("addon vpk installed = " + (Get-Item (Join-Path $addons 'maze_alone.vpk')).Length)

# 4) 确认 mapdir 现在没有 maze_alone.bsp
"mapdir_maze_bsp = " + (Test-Path (Join-Path $mapdir 'maze_alone.bsp'))
"mapdir_maze_nav = " + (Test-Path (Join-Path $mapdir 'maze_alone.nav'))

# 5) 启动游戏看它加载什么
if (Test-Path $log) { Remove-Item $log -Force }
Say 'launch'
Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
  '-insecure','+sv_cheats','1','+map','maze_alone','coop'
) | Out-Null
$loaded = $false
for ($i = 0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 40 -EA SilentlyContinue | Out-String
    if ($t -match 'Map: maze_alone') { $loaded = $true; break }
  }
}
Say ("loaded=" + $loaded)
Start-Sleep -Seconds 15
Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
Say '--- after run, mapdir state ---'
"bsp exists = " + (Test-Path (Join-Path $mapdir 'maze_alone.bsp'))
if (Test-Path (Join-Path $mapdir 'maze_alone.bsp')) {
  $it = Get-Item (Join-Path $mapdir 'maze_alone.bsp')
  Say ("bsp size = " + $it.Length + "  time = " + $it.LastWriteTime)
  $c = [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($it.FullName))
  Say ("probe in bsp = " + ([regex]::IsMatch($c, 'maze_spawn_probe')))
}
