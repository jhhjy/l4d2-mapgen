# =============================================================================
# r523_navrun.ps1 —— 首图成品链的零键控 nav 生成（排队用，不自动跑）
#
# 背景：本机唯一被实机证明能跑的 nav 生成通道，是 map 内实体链
#   navhook_timer(OnTimer) -> r523_s1..s5 -> point_servercommand(navcmd)
#   -> sv_cheats 1 / nav_generate / nav_edit 1 + nav_analyze / nav_save
# 实证：console.log 里出现 "Generation complete!" 与 nav 落盘（r535 会话 21.3s、2,406,039 B）。
#
# 纪律（每条都硬）：① 先跑单实例闸门，有实例在跑就退出，绝不抢、绝不杀；
#   ② 截图只能走窗口抓取，禁止游戏内 screenshot/bind screenshot；
#   ③ 只有本脚本可以把 BSP 拷进 maps，别的流程不许覆盖；
#   ④ 收尾走三级退出（CloseMainWindow 90s → 无 -Force 15s → -Force + 清残三项）。
#
# 用法（等实例空出后跑）：
#   pwsh -NoProfile -File tool\r523_navrun.ps1 -Map r523_chain4 -WaitSec 420
# =============================================================================
param(
  [string]$Map = 'r523_chain4',
  [string]$Bsp = 'D:\L4D2_Work\_r523\_build\r523_chain4_r523_chain4.bsp',
  [int]$WaitSec = 420
)

$ErrorActionPreference = 'Continue'
$game  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$exe   = Join-Path $game 'left4dead2.exe'
$maps  = Join-Path $game 'left4dead2\maps'
$clog  = Join-Path $game 'left4dead2\console.log'
$outDir = 'D:\L4D2_Work\_r523\_navrun'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

# —— 闸门一：单实例 ——
$busy = Get-Process -Name left4dead2 -ErrorAction SilentlyContinue
if ($busy) {
  Write-Output ("ABORT: 已有游戏实例 pid=" + ($busy.Id -join ',') + "，按纪律不抢不杀，等它正常退出后再跑")
  exit 2
}
# —— 闸门二：编译器残留 ——
$cc = Get-Process -Name vbsp, vvis, vrad -ErrorAction SilentlyContinue
if ($cc) { Write-Output ("ABORT: 编译器残留 pid=" + ($cc.Id -join ',')); exit 2 }

# —— 装 BSP（唯一允许覆盖 maps 的入口）——
if (-not (Test-Path -LiteralPath $Bsp)) { Write-Output "ABORT: BSP 不存在 $Bsp"; exit 2 }
$dst = Join-Path $maps ("$Map.bsp")
Copy-Item -LiteralPath $Bsp -Destination $dst -Force
Write-Output ("INSTALLED " + $dst + " " + (Get-Item -LiteralPath $dst).Length + "B")

# —— 清空 console.log 计时基准（记录时间戳，后面按行号增量读）——
if (Test-Path -LiteralPath $clog) { Remove-Item -LiteralPath $clog -Force }
$t0 = Get-Date

# —— 启动（无 -homedir，避免与既有 cfg 冲突；只加录制参数）——
& $exe -console -condebug -novid -windowed -noborder -w 1600 -h 900 +sv_lan 1 +map $Map 2>$null
Write-Output ("LAUNCHED " + (Get-Date -Format 'HH:mm:ss'))

# —— 等实体链跑完（sv_cheats 2s + generate 180s + analyze 120s + save 10s + 余量）——
Start-Sleep -Seconds $WaitSec

# —— 判读：日志里必须有这些标记才算跑过 ——
$checks = @('NAVSEQ_START', 'NAVGEN_START', 'NAVANALYZE_START', 'NAVSAVE_START', 'NAVHOOK_FIRED', 'Generation complete')
$rows = @()
foreach ($c in $checks) {
  $hit = if (Test-Path -LiteralPath $clog) { (Select-String -LiteralPath $clog -Pattern ([regex]::Escape($c)) -AllMatches).Count } else { 0 }
  $rows += [pscustomobject]@{ 标记 = $c; 命中 = $hit }
}
$rows | Format-Table -AutoSize
$navPath = Join-Path $maps ("$Map.nav")
$navBytes = if (Test-Path -LiteralPath $navPath) { (Get-Item -LiteralPath $navPath).Length } else { 0 }
Write-Output ("NAV_BYTES=" + $navBytes)
Copy-Item -LiteralPath $clog -Destination (Join-Path $outDir ("console_$Map.log")) -Force -ErrorAction SilentlyContinue

# —— 收尾：三级退出（不硬杀）——
$g = Get-Process -Name left4dead2 -ErrorAction SilentlyContinue
if ($g) {
  $g | ForEach-Object { $_.CloseMainWindow() | Out-Null }
  $deadline = (Get-Date).AddSeconds(90)
  while ((Get-Process -Name left4dead2 -ErrorAction SilentlyContinue) -and ((Get-Date) -lt $deadline)) { Start-Sleep -Seconds 3 }
  $g2 = Get-Process -Name left4dead2 -ErrorAction SilentlyContinue
  if ($g2) { $g2 | Stop-Process; Start-Sleep -Seconds 15 }
  $g3 = Get-Process -Name left4dead2 -ErrorAction SilentlyContinue
  if ($g3) { $g3 | Stop-Process -Force }
}
Write-Output ("DONE " + (Get-Date -Format 'HH:mm:ss'))
