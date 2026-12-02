# R269：maze_alone 侧坡单图编译（vbsp -> vvis -fast -> vrad HDR final）
# 只编译这一张图；每个阶段前检查可用内存，低于 1800 MB 立即中止。
# 与 R254/R261 保持一致，不用后台并行，不启动游戏。
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2'
$bin = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin'
$log = "$root\reports\r269_maze_alone_compile.log"

function Get-FreeMB {
  $os = Get-CimInstance Win32_OperatingSystem
  return [math]::Round($os.FreePhysicalMemory / 1024, 0)
}

function Assert-Memory([string]$Stage, [int]$MinMB = 1800) {
  $free = Get-FreeMB
  "MEM[$Stage]=$free MB" | Out-File -LiteralPath $log -Append -Encoding utf8
  if ($free -lt $MinMB) {
    throw "内存不足：$Stage 阶段仅 $free MB，低于 $MinMB MB，已中止"
  }
}

function Assert-NoHeavyResidual {
  $procs = Get-Process left4dead2,vbsp,vvis,vrad -ErrorAction SilentlyContinue
  if ($procs) {
    throw ("存在残留进程：" + (($procs | ForEach-Object { $_.Name }) -join ','))
  }
}

"START=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Encoding utf8
Assert-NoHeavyResidual
Assert-Memory 'start' 2200

"VBSP_BEGIN=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
& "$bin\vbsp.exe" -game $game "$root\maps\maze_alone.vmf" 2>&1 |
  Out-File -LiteralPath $log -Append -Encoding utf8
"VBSP_EXIT=$LASTEXITCODE" | Out-File -LiteralPath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "VBSP 失败，exit=$LASTEXITCODE" }
$bsp = Get-Item -LiteralPath "$root\maps\maze_alone.bsp"
"AFTER_VBSP_BYTES=$($bsp.Length)" | Out-File -LiteralPath $log -Append -Encoding utf8
Assert-Memory 'after_vbsp'

"VVIS_BEGIN=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
& "$bin\vvis.exe" -fast -game $game "$root\maps\maze_alone.bsp" 2>&1 |
  Out-File -LiteralPath $log -Append -Encoding utf8
"VVIS_EXIT=$LASTEXITCODE" | Out-File -LiteralPath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "VVIS 失败，exit=$LASTEXITCODE" }
Assert-Memory 'after_vvis'

"VRAD_BEGIN=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
& "$bin\vrad.exe" -hdr -final -game $game "$root\maps\maze_alone.bsp" 2>&1 |
  Out-File -LiteralPath $log -Append -Encoding utf8
"VRAD_EXIT=$LASTEXITCODE" | Out-File -LiteralPath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "VRAD 失败，exit=$LASTEXITCODE" }

$bsp = Get-Item -LiteralPath "$root\maps\maze_alone.bsp"
"FINAL_BSP_BYTES=$($bsp.Length)" | Out-File -LiteralPath $log -Append -Encoding utf8
"FINAL_BSP_SHA=$((Get-FileHash -LiteralPath "$root\maps\maze_alone.bsp" -Algorithm SHA256).Hash)" | Out-File -LiteralPath $log -Append -Encoding utf8
"MEM_END=$(Get-FreeMB) MB" | Out-File -LiteralPath $log -Append -Encoding utf8
"DONE=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
Write-Output "COMPILE_OK bytes=$($bsp.Length)"

