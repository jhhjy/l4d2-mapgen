# =====================================================================
# tool/recycle_delete.ps1 —— 删文件走回收站（绝不永久删除）
# =====================================================================
# 为什么需要：Remove-Item 是永久删除，误删就找不回来；用户要求本机删文件
#   一律进回收站。这里统一封装成回收站删除，并回显"进了回收站/没进"的证据。
#
# 用法：
#   & tool/recycle_delete.ps1 -Path @('D:\L4D2_Work\_tmp\a.bsp','D:\L4D2_Work\_tmp\b.nav')
#   & tool/recycle_delete.ps1 -Path 'D:\L4D2_Work\_tmp' -WhatIfOnly   # 只列出将要删的
# =====================================================================
[CmdletBinding()]
param(
    # 要删的文件或目录（绝对路径）
    [Parameter(Mandatory = $true)][string[]]$Path,
    # 只打印将要删除的条目，不真正删
    [switch]$WhatIfOnly
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName Microsoft.VisualBasic

$results = @()
foreach ($p in $Path) {
    if (-not (Test-Path -LiteralPath $p)) {
        $results += [pscustomobject]@{ Path = $p; Status = 'MISSING' }
        continue
    }
    if ($WhatIfOnly) {
        $results += [pscustomobject]@{ Path = $p; Status = 'WILL_DELETE' }
        continue
    }
    try {
        # 目录用 DeleteDirectory，文件用 DeleteFile；都指定 SendToRecycleBin
        if ((Get-Item -LiteralPath $p).PSIsContainer) {
            [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory(
                $p,
                [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,
                [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin)
        } else {
            [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile(
                $p,
                [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,
                [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin)
        }
        $results += [pscustomobject]@{ Path = $p; Status = 'RECYCLED' }
    } catch {
        $results += [pscustomobject]@{ Path = $p; Status = ('FAIL: ' + $_.Exception.Message) }
    }
}

$results | Format-Table -AutoSize | Out-String | Write-Host
# 用 @() 包一层：结果只有 0/1 条时，严格模式下直接 .Count 会报「属性不存在」
if (@($results | Where-Object { $_.Status -like 'FAIL*' }).Count -gt 0) { exit 1 }
