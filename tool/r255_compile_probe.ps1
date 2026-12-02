# R255：编译 maze_c2 临时探针 BSP（含 logic_script），不覆盖正式 BSP。
# 只启动一个 VBSP/VVIS/VRAD 链；每阶段检查内存和残留进程。
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2'
$bin = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin'
$vmf = "$root\maps\_r255_bot_probe.vmf"
$bsp = "$root\maps\_r255_bot_probe.bsp"
$log = "$root\reports\r255_probe_compile.log"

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

if (-not (Test-Path -LiteralPath $vmf)) { throw "探针 VMF 不存在" }
"START=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Encoding utf8
Assert-NoHeavyResidual
Assert-Memory 'start' 2200

"VBSP_BEGIN=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
& "$bin\vbsp.exe" -game $game $vmf 2>&1 | Out-File -LiteralPath $log -Append -Encoding utf8
"VBSP_EXIT=$LASTEXITCODE" | Out-File -LiteralPath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "VBSP 失败，exit=$LASTEXITCODE" }
"AFTER_VBSP_BYTES=$((Get-Item -LiteralPath $bsp).Length)" | Out-File -LiteralPath $log -Append -Encoding utf8
Assert-Memory 'after_vbsp'

"VVIS_BEGIN=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
& "$bin\vvis.exe" -fast -game $game $bsp 2>&1 | Out-File -LiteralPath $log -Append -Encoding utf8
"VVIS_EXIT=$LASTEXITCODE" | Out-File -LiteralPath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "VVIS 失败，exit=$LASTEXITCODE" }
Assert-Memory 'after_vvis'

"VRAD_BEGIN=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
& "$bin\vrad.exe" -hdr -final -game $game $bsp 2>&1 | Out-File -LiteralPath $log -Append -Encoding utf8
"VRAD_EXIT=$LASTEXITCODE" | Out-File -LiteralPath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "VRAD 失败，exit=$LASTEXITCODE" }

"FINAL_BSP_BYTES=$((Get-Item -LiteralPath $bsp).Length)" | Out-File -LiteralPath $log -Append -Encoding utf8
"MEM_END=$(Get-FreeMB) MB" | Out-File -LiteralPath $log -Append -Encoding utf8
"DONE=$(Get-Date -Format o)" | Out-File -LiteralPath $log -Append -Encoding utf8
Write-Output "PROBE_COMPILE_OK bytes=$((Get-Item -LiteralPath $bsp).Length)"
