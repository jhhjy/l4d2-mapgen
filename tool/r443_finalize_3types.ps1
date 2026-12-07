# -*- coding: utf-8 -*-
# r443_finalize_3types.ps1 —— maze / cruise / skyisle 三类各三关的收尾流水线
# 顺序：NAV 头对齐 → NAV 离线体检 → 三类分别复用打包并安装。
# 只处理 BSP/NAV/VPK，不重新生成 VMF，避免覆盖本轮已清洗的实体与键。
$ErrorActionPreference = 'Stop'
$Work = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$Py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
$Gen = 'D:\L4D2_Work\ALL15_gen'
$Reports = Join-Path $Work 'reports'
$LogDir = 'D:\L4D2_Work\R443_finalize'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$Types = @(
    @{ Type = 'maze';    Base = 'all15_maze_r392full' },
    @{ Type = 'cruise';  Base = 'all15_cruise_r354full' },
    @{ Type = 'skyisle'; Base = 'all15_skyisle_r354full' }
)

# 1) NAV 头 bsp_size 对齐（只改 offset 12）
Write-Host '##STEP|align_nav'
& $Py (Join-Path $Work 'tool\r443_align_nav.py')
$alignCode = $LASTEXITCODE
Write-Host "##ALIGN|exit=$alignCode"

# 2) 9 张 NAV 离线体检
Write-Host '##STEP|nav_lint'
$navs = @()
foreach ($t in $Types) {
    foreach ($i in 1, 2, 3) { $navs += (Join-Path $Gen ("{0}\{1}_c{2}.nav" -f $t.Type, $t.Base, $i)) }
}
$lintArgs = @((Join-Path $Work 'tool\r435_nav_lint.py')) + $navs + @('--json', (Join-Path $Reports 'r443_nav_lint.json'), '--top', '6')
& $Py @lintArgs
$lintCode = $LASTEXITCODE
Write-Host "##LINT|exit=$lintCode"

# 3) 三类复用打包 + 安装
$packResults = @()
foreach ($t in $Types) {
    Write-Host ("##STEP|pack {0}" -f $t.Type)
    $log = Join-Path $LogDir ($t.Type + '.log')
    $argv = @('-NoProfile', '-File', (Join-Path $Work 'tool\build_type_campaign.ps1'),
        '-Type', $t.Type, '-Name', $t.Base, '-OutDir', (Join-Path $Gen $t.Type),
        '-ReuseArtifacts', '-Package', '-Install', '-Force')
    $p = Start-Process -FilePath 'pwsh.exe' -ArgumentList $argv -RedirectStandardOutput $log -RedirectStandardError ($log + '.err') -PassThru -NoNewWindow
    $p.WaitForExit()
    $code = $p.ExitCode
    $vpk = Join-Path $Gen ($t.Type + '\' + $t.Base + '_campaign.vpk')
    $size = if (Test-Path -LiteralPath $vpk) { (Get-Item -LiteralPath $vpk).Length } else { 0 }
    Write-Host ("##PACK|{0} exit={1} vpk={2:N0}" -f $t.Type, $code, $size)
    $packResults += [pscustomobject]@{ Type = $t.Type; Exit = $code; Vpk = $size }
}

Write-Host '==== 收尾汇总 ===='
$packResults | Format-Table -AutoSize Type, Exit, Vpk
if ($alignCode -ne 0 -or $lintCode -ne 0 -or @($packResults | Where-Object { $_.Exit -ne 0 }).Count -gt 0) { exit 1 }
