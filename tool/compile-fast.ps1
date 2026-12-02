# 快速编译：vbsp → vvis -fast（默认）→ vrad
# 用法:
#   powershell -File tool\compile-fast.ps1 -Map maps\hangzhou_5853.vmf
#   powershell -File tool\compile-fast.ps1 -Map maps\xxx.vmf -SkipVis     # 不补 PVS，旧行为
#   powershell -File tool\compile-fast.ps1 -Map maps\xxx.vmf -WithVis     # 完整 vvis（很慢，慎用）
#   powershell -File tool\compile-fast.ps1 -Map maps\xxx.vmf -NoLight     # 只要几何，不烘焙光照
# 说明：默认在 vbsp 后跑 vvis -fast，保证新图有保守 PVS；会输出 ##PROG|百分比|阶段 行，
#       GUI 进度条据此刷新；完整 vvis 阶段每 2 秒发一次心跳 + "已用 Ns"。
param(
  [Parameter(Mandatory = $true)][string]$Map,
  [string]$Game = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2",
  [switch]$WithVis,
  [switch]$SkipVis,
  [switch]$NoLight
)

$ErrorActionPreference = "Stop"
$vmf = (Resolve-Path $Map).Path
$dir = Split-Path $vmf
$name = [System.IO.Path]::GetFileNameWithoutExtension($vmf)
$bsp = Join-Path $dir ($name + ".bsp")
$oldLog = Join-Path $dir ($name + ".log")
if (Test-Path $oldLog) { Remove-Item -LiteralPath $oldLog -Force -ErrorAction SilentlyContinue }
$gameDir = Join-Path $Game "left4dead2"
$bin = Join-Path $Game "bin"
$total = [System.Diagnostics.Stopwatch]::StartNew()

function Prog([int]$pct, [string]$stage) { Write-Host ("##PROG|{0}|{1}" -f $pct, $stage) }

$vmfSize = (Get-Item $vmf).Length
$bigMap = $vmfSize -gt 5MB
Prog 2 ("准备编译：" + $name)

# —— vbsp ——
Prog 5 "vbsp 切分几何…"
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& (Join-Path $bin "vbsp.exe") -game $gameDir $vmf | Out-Null
$e1 = $LASTEXITCODE
$sw.Stop()
Write-Host ("[ok] vbsp 用时 {0:N1}s，退出码 {1}" -f $sw.Elapsed.TotalSeconds, $e1)
if ($e1 -ne 0) { Prog 100 ("vbsp 失败（退出码 " + $e1 + "）"); Write-Host ("vbsp 失败，看日志：" + (Join-Path $dir ($name + ".log"))); exit 1 }
if (-not (Test-Path $bsp)) { Prog 100 "vbsp 没产出 BSP"; Write-Host "vbsp 没产出 BSP，检查日志"; exit 1 }

# —— vvis（默认 -fast；-WithVis 跑完整；-SkipVis 跳过）——
if (-not $SkipVis) {
  $vvis = Join-Path $bin "vvis.exe"
  if ($WithVis) {
    $visHint = if ($bigMap) { "（完整可见性，大图可能 3~10 分钟以上）" } else { "（完整可见性，可能较久）" }
    Prog 35 ("vvis 完整可见性计算开始" + $visHint)
    $outFile = Join-Path $dir ($name + ".vvis.out.txt")
    $errFile = Join-Path $dir ($name + ".vvis.err.txt")
    if (Test-Path $outFile) { Remove-Item -LiteralPath $outFile -Force -ErrorAction SilentlyContinue }
    if (Test-Path $errFile) { Remove-Item -LiteralPath $errFile -Force -ErrorAction SilentlyContinue }
    $swVis = [System.Diagnostics.Stopwatch]::StartNew()
    # 用带引号的参数字符串，避免 -game 路径含空格时被 Start-Process 拆错。
    $argLine = '-game "{0}" "{1}"' -f $gameDir, $bsp
    $p = Start-Process -FilePath $vvis -ArgumentList $argLine -NoNewWindow -PassThru -RedirectStandardOutput $outFile -RedirectStandardError $errFile
    while (-not $p.HasExited) {
      Start-Sleep -Seconds 2
      $el = [int]$swVis.Elapsed.TotalSeconds
      $txt = ""
      try { $txt = Get-Content -LiteralPath $outFile -Raw -ErrorAction SilentlyContinue } catch {}
      $passes = 0
      if ($txt) { $passes = ([regex]::Matches($txt, '\d+\.\.\.')).Count }
      # 每轮 passes 增长映射到 35→80%，封顶 80（vrad 占 85→98）
      $pct = [Math]::Min(80, 35 + [int]([Math]::Min(45, $passes * 3)))
      Prog $pct ("vvis 完整计算中（pass {0}，已用 {1}s）" -f $passes, $el)
    }
    $p.WaitForExit()
    $e2 = $p.ExitCode
    $swVis.Stop()
    Write-Host ("[ok] 完整 vvis 用时 {0:N1}s，退出码 {1}" -f $swVis.Elapsed.TotalSeconds, $e2)
    if ($e2 -ne 0) { Write-Host "完整 vvis 失败（多半是泄漏，检查 .log）；可改用默认 -fast 或直接 -SkipVis" }
  } else {
    Prog 35 "vvis -fast 计算 PVS…"
    $swVis = [System.Diagnostics.Stopwatch]::StartNew()
    & $vvis -game $gameDir -fast $bsp | Out-Null
    $e2 = $LASTEXITCODE
    $swVis.Stop()
    Write-Host ("[ok] vvis -fast 用时 {0:N1}s，退出码 {1}" -f $swVis.Elapsed.TotalSeconds, $e2)
    if ($e2 -ne 0) { Write-Host "vvis -fast 失败（多半是泄漏，检查 .log）；可加 -SkipVis 直接出图" }
  }
  Prog 82 "vvis 完成"
}

# —— vrad ——
if (-not $NoLight) {
  Prog 85 "vrad 烘焙光照…"
  $swR = [System.Diagnostics.Stopwatch]::StartNew()
  & (Join-Path $bin "vrad.exe") -both -game $gameDir $bsp | Out-Null
  $e3 = $LASTEXITCODE
  $swR.Stop()
  Write-Host ("[ok] vrad 用时 {0:N1}s，退出码 {1}" -f $swR.Elapsed.TotalSeconds, $e3)
  if ($e3 -ne 0) { Write-Host "vrad 失败（地图仍可玩，只是光照未烘焙）" }
}

$total.Stop()
Prog 100 ("完成：{0}（总用时 {1:N1}s）" -f $name, $total.Elapsed.TotalSeconds)
Write-Host ("`n完成：{0}（总用时 {1:N1}s）" -f $bsp, $total.Elapsed.TotalSeconds)

