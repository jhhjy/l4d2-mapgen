# -*- coding: utf-8 -*-
# r438_compile_all15.ps1 —— 对 12 张现役 ALL15 VMF 做完整编译（vbsp → vvis -fast → vrad -fast -both）
# 说明：不重新生成 VMF，保留本轮已清洗的实体/键；编译参数与 build_type_campaign.ps1 完全一致。
param(
    [Parameter(Mandatory = $true)][string]$VmfList,   # 逗号分隔的 VMF 绝对路径
    # 【R438】VBSP 多线程会触发 "Fell out of small block heap" 后 0xC0000005 崩溃；
    # 同一张图 -threads 1 5 秒即过。默认单线程，稳定优先。
    [int]$Threads = 1
)

$ErrorActionPreference = 'Stop'
$Game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$Vbsp = Join-Path $Game 'bin\vbsp.exe'
$Vvis = Join-Path $Game 'bin\vvis.exe'
$Vrad = Join-Path $Game 'bin\vrad.exe'
$LogDir = 'D:\L4D2_Work\R438_compile'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$files = $VmfList -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne '' }
$results = @()

foreach ($vmf in $files) {
    $name = [IO.Path]::GetFileNameWithoutExtension($vmf)
    $dir = Split-Path -Parent $vmf
    $bsp = Join-Path $dir ($name + '.bsp')
    $log = Join-Path $LogDir ($name + '.log')
    $start = Get-Date
    Write-Host ("##PROG|开始 {0}" -f $name)

    # 1) VBSP：生成几何与实体
    $vbspOut = & $Vbsp -threads $Threads -game (Join-Path $Game 'left4dead2') $vmf 2>&1
    $vbspCode = $LASTEXITCODE
    $vbspOut | Set-Content -LiteralPath $log -Encoding utf8
    $okBsp = (Test-Path -LiteralPath $bsp) -and ((Get-Item -LiteralPath $bsp).LastWriteTime -ge $start)
    if ($vbspCode -ne 0 -or -not $okBsp) {
        $err = ($vbspOut | Select-String -Pattern 'Error|error|leak|LEAK|Too many' | Select-Object -Last 1)
        Write-Host ("##PROG|FAIL {0} vbsp exit={1} {2}" -f $name, $vbspCode, $(if ($err) { $err.Line.Trim() } else { '' }))
        $results += [pscustomobject]@{ Name = $name; Bsp = 0; Status = 'VBSP_FAIL' }
        continue
    }

    # 2) VVIS：PVS
    & $Vvis -fast -game (Join-Path $Game 'left4dead2') $bsp 2>&1 | Out-Null
    $visCode = $LASTEXITCODE

    # 3) VRAD：LDR+HDR 双档光照
    & $Vrad -fast -both -game $Game $bsp 2>&1 | Out-Null
    $radCode = $LASTEXITCODE

    $size = (Get-Item -LiteralPath $bsp).Length
    $status = if ($visCode -eq 0 -and $radCode -eq 0) { 'OK' } else { 'LIGHT_WARN' }
    Write-Host ("##PROG|完成 {0} BSP={1:N0} vvis={2} vrad={3}" -f $name, $size, $visCode, $radCode)
    $results += [pscustomobject]@{ Name = $name; Bsp = $size; Status = $status }
}

Write-Host '==== 编译汇总 ===='
$results | Format-Table -AutoSize Name, Bsp, Status
$fail = @($results | Where-Object { $_.Status -ne 'OK' }).Count
Write-Host ("##PROG|汇总 total={0} fail={1}" -f $results.Count, $fail)
if ($fail -gt 0) { exit 1 }
