# -*- coding: utf-8 -*-
# R266：maze_c2 单图编译（VBSP -> VVIS -fast -> VRAD HDR final）
# 只编译这一张图；每阶段前检查内存和残留进程，低于 1800 MB 立即中止。
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2'
$bin = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin'
$vmf = "$root\maps\campaign\maze_c2.vmf"
$bsp = "$root\maps\campaign\maze_c2.bsp"
$log = "$root\reports\r266_maze_c2_compile.log"

function Get-FreeMB {
  # 取系统可用物理内存，单位 MB。
  $os = Get-CimInstance Win32_OperatingSystem
  return [math]::Round($os.FreePhysicalMemory / 1024, 0)
}

function Assert-Memory([string]$Stage, [int]$MinMB = 1800) {
  # 每次重工具前复测内存；不足直接中止，避免硬编译。
  $free = Get-FreeMB
  "MEM[$Stage]=$free MB" | Out-File -LiteralPath $log -Append -Encoding utf8
  if ($free -lt $MinMB) {
    throw "内存不足：$Stage 阶段仅 $free MB，低于 $MinMB MB，已中止"
  }
}

function Assert-NoHeavyResidual {
  # 禁止游戏/编译器并行残留。
  $procs = Get-Process left4dead2,vbsp,vvis,vrad -ErrorAction SilentlyContinue
  if ($procs) {
    throw ("存在残留进程：" + (($procs | ForEach-Object { $_.Name }) -join ','))
  }
}

"START=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Encoding utf8
Assert-NoHeavyResidual
Assert-Memory 'start' 2200

"VBSP_BEGIN=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
& "$bin\vbsp.exe" -game $game $vmf 2>&1 |
  Out-File -LiteralPath $log -Append -Encoding utf8
"VBSP_EXIT=$LASTEXITCODE" | Out-File -LiteralPath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "VBSP 失败，exit=$LASTEXITCODE" }
"AFTER_VBSP_BYTES=$((Get-Item -LiteralPath $bsp).Length)" | Out-File -LiteralPath $log -Append -Encoding utf8
Assert-Memory 'after_vbsp'

"VVIS_BEGIN=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
& "$bin\vvis.exe" -fast -game $game $bsp 2>&1 |
  Out-File -LiteralPath $log -Append -Encoding utf8
"VVIS_EXIT=$LASTEXITCODE" | Out-File -LiteralPath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "VVIS 失败，exit=$LASTEXITCODE" }
Assert-Memory 'after_vvis'

"VRAD_BEGIN=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
& "$bin\vrad.exe" -hdr -final -game $game $bsp 2>&1 |
  Out-File -LiteralPath $log -Append -Encoding utf8
"VRAD_EXIT=$LASTEXITCODE" | Out-File -LiteralPath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "VRAD 失败，exit=$LASTEXITCODE" }

"FINAL_BSP_BYTES=$((Get-Item -LiteralPath $bsp).Length)" | Out-File -LiteralPath $log -Append -Encoding utf8
"MEM_END=$(Get-FreeMB) MB" | Out-File -LiteralPath $log -Append -Encoding utf8
"DONE=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
Write-Output "COMPILE_OK bytes=$((Get-Item -LiteralPath $bsp).Length)"
