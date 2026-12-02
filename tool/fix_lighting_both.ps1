# fix_lighting_both.ps1 —— 光照修复编译器（R306 定稿）
#
# 背景：R306 审计发现 7 张成品 BSP 的 lightofs 全为 0，游戏内等于没有 lightmap。
#       根因是 vrad 用了 `-hdr` 单档 —— 它只写 HDR ambient 结构，不写 LDR lightmap。
#       修复方式是改用 `-fast -both`（LDR + HDR 都算），实测 LDR 从 0 提到 5.73 MB。
#
# 用法：
#   pwsh -File tool\fix_lighting_both.ps1 -Map metro_c1                       # 编译到隔离目录
#   pwsh -File tool\fix_lighting_both.ps1 -Map metro_c1 -Apply                # 编译并替换工程侧 BSP（先备份）
#   pwsh -File tool\fix_lighting_both.ps1 -Map metro_c1 -DryRun               # 只打印将要执行的命令
#
# 设计约束：
#   1. 默认只写 D:\L4D2_Work\R306_light\fix\<Map>\，绝不碰工程侧文件；加 -Apply 才替换，且先备份。
#   2. 单进程串行，每阶段检查可用内存，低于阈值直接中止（避免把机器拖死）。
#   3. 编译完必须校验 maxLightofs > 0，校验不过就以非零码退出，避免把无效光照当成功。
#   4. 不跑 vvis 正式档：实测 -fast 与正式档在 PVS 上差别小、耗时差几十分钟，批量不划算。

[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)][string]$Map,      # 地图名，如 metro_c1；用于定位 VMF/BSP
  [string]$Vmf,                                     # 可选：显式指定 VMF 路径，默认按类型猜测
  [string]$WorkDir = 'D:\L4D2_Work\R306_light\fix', # 隔离工作目录
  [switch]$Apply,                                   # 是否替换工程侧 BSP
  [switch]$SkipVvis,                                # 跳过 vvis（仅调试用，正式流程不要跳）
  [switch]$DryRun,                                  # 只打印计划，不执行
  [int]$MinFreeMB = 2200                            # 内存下限
)

$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$groot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$game = Join-Path $groot 'left4dead2'
$bin = Join-Path $groot 'bin'

# ---- 1. 定位 VMF ----
if (-not $Vmf) {
  # 战役图在 maps\campaign\，独图（maze_alone）在 maps\。
  # 两处可能同时存在同名 VMF（maze_alone 就是这种情况，campaign 下是 11-27 的旧副本），
  # 因此不能按目录顺序取第一个，必须取修改时间更新的那一份，否则会编译过期几何。
  $cand = @(
    (Join-Path $root ("maps\campaign\{0}.vmf" -f $Map)),
    (Join-Path $root ("maps\{0}.vmf" -f $Map))
  ) | Where-Object { Test-Path -LiteralPath $_ } |
      ForEach-Object { Get-Item -LiteralPath $_ } |
      Sort-Object LastWriteTime -Descending
  if ($cand.Count -gt 1) {
    "注意：{0}.vmf 存在 {1} 份副本，取较新的 {2}（{3}）" -f $Map, $cand.Count, $cand[0].FullName, $cand[0].LastWriteTime.ToString('MM-dd HH:mm')
  }
  $Vmf = if ($cand.Count -gt 0) { $cand[0].FullName } else { $null }
}
if (-not $Vmf -or -not (Test-Path -LiteralPath $Vmf)) {
  throw ("找不到 {0} 的 VMF；请用 -Vmf 显式指定" -f $Map)
}
$vmfItem = Get-Item -LiteralPath $Vmf

# ---- 2. 准备隔离目录并复制 VMF ----
$out = Join-Path $WorkDir $Map
$vmfLocal = Join-Path $out ($Map + '.vmf')
$bspLocal = Join-Path $out ($Map + '.bsp')
$log = Join-Path $out 'compile.log'

"地图      : $Map"
"VMF 源    : $($vmfItem.FullName)  ($($vmfItem.Length) B)"
"工作目录  : $out"
"vrad 参数 : -fast -both"
"是否替换  : $($Apply.IsPresent)"

if ($DryRun) {
  "（DryRun）将执行：vbsp -> vvis -fast -> vrad -fast -both -> 校验 maxLightofs"
  return
}

New-Item -ItemType Directory -Path $out -Force | Out-Null
Copy-Item -LiteralPath $Vmf -Destination $vmfLocal -Force
"START=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Encoding utf8

function Get-FreeMB {
  $os = Get-CimInstance Win32_OperatingSystem
  return [math]::Round($os.FreePhysicalMemory / 1024, 0)
}
function Assert-Memory([string]$stage) {
  $free = Get-FreeMB
  "MEM[$stage]=$free MB" | Out-File -LiteralPath $log -Append -Encoding utf8
  if ($free -lt $MinFreeMB) { throw ("内存不足：{0} 阶段仅 {1} MB，低于 {2} MB" -f $stage, $free, $MinFreeMB) }
}

# ---- 3. 读取 BSP 光照统计（与审计器同口径：dface.lightofs 位于 +20） ----
function Get-LightStats([string]$path) {
  if (-not (Test-Path -LiteralPath $path)) { return $null }
  $fs = [IO.File]::OpenRead($path)
  $br = New-Object IO.BinaryReader($fs)
  $null = $br.ReadInt32(); $null = $br.ReadInt32(); $null = $br.ReadInt32()
  $l = @()
  for ($i = 0; $i -lt 64; $i++) {
    $o = $br.ReadInt32(); $n = $br.ReadInt32(); $null = $br.ReadInt32(); $null = $br.ReadInt32()
    $l += [pscustomobject]@{ ofs = $o; len = $n }
  }
  $size = $fs.Length
  $nf = [int]($l[7].len / 56)
  $fs.Position = $l[7].ofs
  $fb = $br.ReadBytes($l[7].len)
  $maxLo = -1
  $set = New-Object 'System.Collections.Generic.HashSet[int]'
  for ($i = 0; $i -lt $nf; $i++) {
    $lo = [BitConverter]::ToInt32($fb, $i * 56 + 20)
    $null = $set.Add($lo)
    if ($lo -gt $maxLo) { $maxLo = $lo }
  }
  $br.Close(); $fs.Close()
  return [pscustomobject]@{
    size = $size; faces = $nf; vis = $l[4].len; ldr = $l[8].len; hdr = $l[58].len
    maxLightofs = $maxLo; distinct = $set.Count
    valid = ($maxLo -gt 0 -and $set.Count -gt 100)
  }
}

# ---- 4. 三阶段编译 ----
Assert-Memory 'start'

$sw = [Diagnostics.Stopwatch]::StartNew()
& (Join-Path $bin 'vbsp.exe') -game $game $vmfLocal 2>&1 | Out-File -LiteralPath $log -Append -Encoding utf8
$sw.Stop()
if ($LASTEXITCODE -ne 0) { throw ("vbsp 失败，exit=" + $LASTEXITCODE) }
$s1 = Get-LightStats $bspLocal
"vbsp      OK  {0:N1} s  BSP={1:N0} B  faces={2}" -f $sw.Elapsed.TotalSeconds, $s1.size, $s1.faces
Assert-Memory 'after_vbsp'

if (-not $SkipVvis) {
  if (-not (Test-Path -LiteralPath (Join-Path $out ($Map + '.prt')))) {
    throw "vbsp 没有产出 .prt，无法 vvis；检查 VMF 是否泄漏或几何过小"
  }
  $sw2 = [Diagnostics.Stopwatch]::StartNew()
  & (Join-Path $bin 'vvis.exe') -fast -game $game $bspLocal 2>&1 | Out-File -LiteralPath $log -Append -Encoding utf8
  $sw2.Stop()
  if ($LASTEXITCODE -ne 0) { throw ("vvis 失败，exit=" + $LASTEXITCODE) }
  $s2 = Get-LightStats $bspLocal
  "vvis      OK  {0:N1} s  BSP={1:N0} B  VIS={2:N0} B" -f $sw2.Elapsed.TotalSeconds, $s2.size, $s2.vis
  Assert-Memory 'after_vvis'
}

# 关键一步：-fast -both，不是 -hdr
$sw3 = [Diagnostics.Stopwatch]::StartNew()
& (Join-Path $bin 'vrad.exe') -fast -both -game $game $bspLocal 2>&1 | Out-File -LiteralPath $log -Append -Encoding utf8
$sw3.Stop()
if ($LASTEXITCODE -ne 0) { throw ("vrad 失败，exit=" + $LASTEXITCODE) }
$s3 = Get-LightStats $bspLocal
"vrad      OK  {0:N1} s  BSP={1:N0} B  LDR={2:N0} B  HDR={3:N0} B  maxLightofs={4:N0}  不同值={5}" -f $sw3.Elapsed.TotalSeconds, $s3.size, $s3.ldr, $s3.hdr, $s3.maxLightofs, $s3.distinct

# ---- 5. 校验：光照必须有效，否则不算成功 ----
if (-not $s3.valid) {
  "!! 校验失败：maxLightofs={0}，不同值={1}，lightmap 仍无效" -f $s3.maxLightofs, $s3.distinct | Tee-Object -FilePath $log -Append
  throw "光照校验未通过，已中止（产物保留在 $out 供排查）"
}
"校验通过：lightmap 有效（LDR $($s3.ldr) B，maxLightofs $($s3.maxLightofs)）"

# ---- 6. 可选：替换工程侧 BSP（先备份到 D 盘） ----
if ($Apply) {
  $dstCand = @(
    (Join-Path $root ("maps\campaign\{0}.bsp" -f $Map)),
    (Join-Path $root ("maps\{0}.bsp" -f $Map))
  )
  $dst = $dstCand | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
  if (-not $dst) { throw ("找不到工程侧 {0}.bsp，无法替换" -f $Map) }

  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
  $bakDir = 'D:\L4D2_Work\R306_backup\bsp'
  New-Item -ItemType Directory -Path $bakDir -Force | Out-Null
  $bak = Join-Path $bakDir ("{0}.bsp.{1}.bak" -f $Map, $stamp)
  Copy-Item -LiteralPath $dst -Destination $bak -Force
  $before = (Get-Item -LiteralPath $dst).Length

  Copy-Item -LiteralPath $bspLocal -Destination $dst -Force
  $after = (Get-Item -LiteralPath $dst).Length
  "已替换：{0}  {1:N0} B -> {2:N0} B  增量 {3:N0} B" -f $dst, $before, $after, ($after - $before)
  "备份：$bak"
}

"DONE=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
(Get-CimInstance Win32_OperatingSystem) | ForEach-Object { "MEM_END=" + [math]::Round($_.FreePhysicalMemory / 1MB, 2) + " GB" }
"日志：$log"
