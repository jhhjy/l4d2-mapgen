# build.ps1 —— 单图完整编译链（vbsp -> vvis -> vrad），三阶段日志分开落盘
#
# 为什么要有这个脚本：
#   以前 vbsp / vvis / vrad 都写同一个 <name>.log，后一个把前一个覆盖掉，
#   导致门禁读 vbsp 日志时读到的是 vrad 的内容，"重复平面/越界"这类判据等于没查。
#   这里每个阶段跑完立刻把日志复制成 <name>.<stage>.log，谁也不覆盖谁。
#
# 用法：
#   powershell -File tool\build.ps1 -Vmf D:\...\x.vmf -OutDir D:\...\_r533_x -Name x [-FullVis] [-NoRad]
#
# 约定：
#   - 默认走 vvis -fast（23 秒级）。加 -FullVis 才跑全量 PortalFlow（当前生成器在城市图上跑不通，
#     实测 480m 1,432 秒只到 10%、240m 1,043 秒只到 12%，别在生产链里默认开）。
#   - vrad 固定 -both（LDR+HDR 都要，L4D2 的天空盒是 HDR 的，只出 LDR 会发灰）。
#   - 同一时刻只允许一个编译进程：脚本开头会查，占槽直接退出码 9。

param(
  [Parameter(Mandatory = $true)][string]$Vmf,
  [Parameter(Mandatory = $true)][string]$OutDir,
  [Parameter(Mandatory = $true)][string]$Name,
  [switch]$FullVis,          # 跑全量 PortalFlow（慢，默认关）
  [switch]$NoRad             # 跳过 vrad（调试用，产物不能进验收）
)

$ErrorActionPreference = "Stop"

# 游戏根目录：所有 bin/vbsp.exe、bin/vvis.exe、bin/vrad.exe 都在这里
$GAME = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$BIN = Join-Path $GAME "bin"
$GAMEDIR = Join-Path $GAME "left4dead2"

if (-not (Test-Path -LiteralPath $Vmf)) { throw "VMF 不存在：$Vmf" }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

# 单实例纪律：已有编译进程在跑就退出，避免两个编译器抢磁盘与 CPU
$busy = Get-Process vbsp, vvis, vrad -ErrorAction SilentlyContinue
if ($busy) {
  Write-Host ("[BUILD] 编译位被占：" + (($busy | ForEach-Object { $_.Name + "(" + $_.Id + ")" }) -join ", "))
  exit 9
}

# 把 VMF 复制到输出目录，保持 basename 与 -Name 一致（BSP/PRT/日志全按这个名字生成）
$vmfDst = Join-Path $OutDir "$Name.vmf"
if ((Resolve-Path -LiteralPath $Vmf).Path -ne (Join-Path $OutDir "$Name.vmf")) {
  Copy-Item -LiteralPath $Vmf -Destination $vmfDst -Force
}
$bsp = Join-Path $OutDir "$Name.bsp"
$stageLog = Join-Path $OutDir "$Name.log"   # 引擎自己固定写这个名，我们跑完就改名留档

# 【R563 第三轮 修复 2026-12-16】引擎的 <name>.log 是「追加写」的：同一目录重复编译时，
# 上一次编译的日志会残留在文件头，Save-StageLog 又把整份文件复制成 <name>.vbsp.log，
# 门禁就会把旧编译的报错算到本次头上。实测：island_c1 的 "Brush 19532: bounds out of range"
# 是 20:52 那次 150m 参数编译的旧行（vbsp.log 里第 254 行，第 2 个累计块）；
# 本轮 95m 编译是第 3 个块（最后一段 "Loading ...vmf" 之后），里面没有 bounds 报错，
# 成品 BSP 里带 |d|>16384 远平面的 brush 数为 0。
# 做法：每次编译开头把旧 log 挪成 .prev 归档（不永久删），保证三个 .<stage>.log 只含本次编译。
if (Test-Path -LiteralPath $stageLog) {
  Move-Item -LiteralPath $stageLog -Destination ($stageLog + ".prev") -Force
}

# 记录每一步的用时与退出码，最后写成 JSON 清单，供门禁与报告引用
$manifest = [ordered]@{ name = $Name; vmf = $vmfDst; at = (Get-Date).ToString("o"); stages = @() }

function Save-StageLog([string]$stage) {
  # 引擎日志固定在 <name>.log；复制成 <name>.<stage>.log 后不删原件（下一页阶段会覆盖它，无所谓）
  $dst = Join-Path $OutDir "$Name.$stage.log"
  if (Test-Path -LiteralPath $stageLog) { Copy-Item -LiteralPath $stageLog -Destination $dst -Force }
  return $dst
}

# ---------- 1) vbsp ----------
Write-Host "[BUILD] vbsp ..."
$t0 = Get-Date
& (Join-Path $BIN "vbsp.exe") -game $GAMEDIR $vmfDst | Out-Null
$rc1 = $LASTEXITCODE
$s1 = [int]((Get-Date) - $t0).TotalSeconds
$log1 = Save-StageLog "vbsp"
$manifest.stages += [ordered]@{ stage = "vbsp"; rc = $rc1; sec = $s1; log = $log1 }

# 从 prt 头读 portal cluster / portal 数：vvis 的代价主要由它们决定
$clusters = $null; $portals = $null
$prt = Join-Path $OutDir "$Name.prt"
if (Test-Path -LiteralPath $prt) {
  $bytes = [System.IO.File]::ReadAllBytes($prt)
  $head = [System.Text.Encoding]::ASCII.GetString($bytes[0..63]) -split "`n"
  $clusters = [int]$head[1].Trim()
  $portals = [int]$head[2].Trim()
}
$manifest.vbsp = [ordered]@{ rc = $rc1; sec = $s1; clusters = $clusters; portals = $portals; bsp = (Get-Item -LiteralPath $bsp).Length }
if ($rc1 -ne 0) { $manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $OutDir "$Name.build.json") -Encoding UTF8; throw "vbsp 失败 rc=$rc1" }

# ---------- 2) vvis ----------
# 选项必须写在 bsp 路径之前：vvis 把第一个非选项参数当 bsp，后面的 -fast 会被忽略
$visArgs = @()
if (-not $FullVis) { $visArgs += "-fast" }
$visArgs += @("-game", $GAMEDIR, $bsp)
Write-Host ("[BUILD] vvis " + ($(if ($FullVis) { "全量 PortalFlow" } else { "-fast" })) + " ...")
$t0 = Get-Date
& (Join-Path $BIN "vvis.exe") @visArgs | Out-Null
$rc2 = $LASTEXITCODE
$s2 = [int]((Get-Date) - $t0).TotalSeconds
$log2 = Save-StageLog "vvis"
$manifest.stages += [ordered]@{ stage = "vvis"; rc = $rc2; sec = $s2; fast = (-not $FullVis); log = $log2 }

# 从 vvis 日志里抠出可见性统计：AvgVisible 越接近 cluster 总数，说明空间越没被围合
$avgVis = $null; $totVis = $null; $visBytes = $null
if (Test-Path -LiteralPath $log2) {
  $vt = Get-Content -LiteralPath $log2 -Encoding UTF8
  $m = ($vt | Select-String -Pattern 'Average clusters visible:\s*(\d+)').Matches
  if ($m.Count) { $avgVis = [int]$m[0].Groups[1].Value }
  $m = ($vt | Select-String -Pattern 'Total clusters visible:\s*(\d+)').Matches
  if ($m.Count) { $totVis = [int]$m[0].Groups[1].Value }
  $m = ($vt | Select-String -Pattern 'visdatasize:(\d+)').Matches
  if ($m.Count) { $visBytes = [int]$m[0].Groups[1].Value }
}
$manifest.vvis = [ordered]@{ rc = $rc2; sec = $s2; fast = (-not $FullVis); avgVisible = $avgVis; totalVisible = $totVis; visDataBytes = $visBytes }
if ($rc2 -ne 0) { $manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $OutDir "$Name.build.json") -Encoding UTF8; throw "vvis 失败 rc=$rc2" }

# ---------- 3) vrad ----------
if (-not $NoRad) {
  Write-Host "[BUILD] vrad -both ..."
  $t0 = Get-Date
  & (Join-Path $BIN "vrad.exe") -both -game $GAMEDIR $bsp | Out-Null
  $rc3 = $LASTEXITCODE
  $s3 = [int]((Get-Date) - $t0).TotalSeconds
  $log3 = Save-StageLog "vrad"
  $manifest.stages += [ordered]@{ stage = "vrad"; rc = $rc3; sec = $s3; log = $log3 }

  # 平行面警告数是硬判据（必须 0），degenerate faces 只记账不判死
  $par = 0; $deg = 0
  if (Test-Path -LiteralPath $log3) {
    $vt = Get-Content -LiteralPath $log3 -Encoding UTF8
    $m = ($vt | Select-String -Pattern '(\d+)\s+degenerate faces').Matches
    if ($m.Count) { $deg = [int]$m[$m.Count - 1].Groups[1].Value }
    $par = ($vt | Select-String -Pattern 'parallel' -SimpleMatch).Count
  }
  $manifest.vrad = [ordered]@{ rc = $rc3; sec = $s3; degenerateFaces = $deg; parallelLines = $par }
  if ($rc3 -ne 0) { $manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $OutDir "$Name.build.json") -Encoding UTF8; throw "vrad 失败 rc=$rc3" }
}

$manifest.bsp = (Get-Item -LiteralPath $bsp).Length
$manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $OutDir "$Name.build.json") -Encoding UTF8
Write-Host ("[BUILD] 完成：" + $bsp + " " + $manifest.bsp + " B")
Write-Host ("[BUILD] 清单：" + (Join-Path $OutDir "$Name.build.json"))