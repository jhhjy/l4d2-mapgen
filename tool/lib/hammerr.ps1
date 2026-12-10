# =====================================================================
# lib/hammerr.ps1 —— HammeRR 离线相机的公共准备步骤
# =====================================================================
# 三个脚本（出图 / 雾预览 / 体检）都要做同样两件事，抽到这里避免各写一份：
#   1) 准备内容包：HammeRR 不挂 L4D2 的 pak01 VPK，材质必须抽成散装文件，
#      并且每张图单独一个目录（同一个目录堆 15 张图的材质会互相覆盖）。
#   2) 准备可打开的 VMF 副本：我们的 VMF 对象 id 会重号，HammeRR 会以
#      "duplicate object ID" 拒收，必须先全局重编号。副本写到临时目录，
#      不在输出目录留 .bak。
#
# 用法（在脚本里 dot-source）：
#   . (Join-Path $PSScriptRoot 'lib\hammerr.ps1')
#   $gi  = Get-HammerrGameInfo -Vmf $Vmf -ContentRoot 'D:\L4D2_Work\_hammerr\content'
#   $vmf = New-HammerrVmfCopy   -Vmf $Vmf -WorkDir   'D:\L4D2_Work\_hammerr\tmp' -Prefix 'probe'

function Get-HammerrGameInfo {
    param(
        [Parameter(Mandatory = $true)][string]$Vmf,
        [Parameter(Mandatory = $true)][string]$ContentRoot,
        [string]$Override = ''
    )
    if ($Override) { return $Override }

    $key = [IO.Path]::GetFileNameWithoutExtension($Vmf)
    $dir = Join-Path $ContentRoot $key
    $gi = Join-Path $dir 'gameinfo.txt'
    if (-not (Test-Path -LiteralPath $gi)) {
        $extractor = Join-Path $PSScriptRoot '..\hammerr_extract_mats.mjs'
        Write-Host "内容包不存在，先抽材质：$dir"
        & node $extractor $Vmf $dir | Out-Null
    }
    if (-not (Test-Path -LiteralPath $gi)) { throw "内容包准备失败：$gi 不存在" }
    return $gi
}

function New-HammerrVmfCopy {
    param(
        [Parameter(Mandatory = $true)][string]$Vmf,
        [Parameter(Mandatory = $true)][string]$WorkDir,
        [string]$Prefix = 'probe'
    )
    New-Item -ItemType Directory -Path $WorkDir -Force | Out-Null
    $copy = Join-Path $WorkDir ($Prefix + '_' + (Split-Path $Vmf -Leaf))
    Copy-Item -LiteralPath $Vmf -Destination $copy -Force

    $renumber = Join-Path $PSScriptRoot '..\vmf_renumber_ids.mjs'
    & node $renumber $copy | Out-Null
    # 重编号工具会顺手写 .bak，临时目录里不需要，删掉免得堆积
    Remove-Item -LiteralPath ($copy + '.bak') -ErrorAction SilentlyContinue
    if (-not (Test-Path -LiteralPath $copy)) { throw "VMF 副本准备失败：$copy" }
    return $copy
}
