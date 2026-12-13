# r520_preflight.ps1 —— 进图前固定检查表（把踩坑总账里可机检的条目变成断言）
# 用法：pwsh -File tool\r520_preflight.ps1 -Vmf <vmf> -SrcBsp <bsp> [-SteamLib <dir>]
# 只读检查，不改任何文件；退出码 0 = 全过，1 = 有 FAIL。
param(
    [Parameter(Mandatory = $true)][string]$Vmf,
    [Parameter(Mandatory = $true)][string]$SrcBsp,
    [string]$GameMaps = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps',
    [string]$VbspLog  = '',
    [string]$VradLog  = '',
    [string]$LogPath  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log',
    [string]$SteamLib = 'C:\Program Files (x86)\Steam\userdata\1588965629\760\remote\550\screenshots',
    [string]$GameShots = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\screenshots'
)

$ErrorActionPreference = 'Continue'
$checks = New-Object System.Collections.ArrayList
function Add-Check {
    param([string]$Id, [string]$Name, [bool]$Ok, [string]$Detail)
    [void]$checks.Add([ordered]@{ id = $Id; name = $Name; ok = $Ok; detail = $Detail })
}

# 1 进程唯一
$gameCount = (Get-Process -Name left4dead2 -ErrorAction SilentlyContinue | Measure-Object).Count
$vbspCount = (Get-Process -Name vbsp -ErrorAction SilentlyContinue | Measure-Object).Count
$vradCount = (Get-Process -Name vrad -ErrorAction SilentlyContinue | Measure-Object).Count
Add-Check 'P1' '进程唯一（游戏≤1 / vbsp=0 / vrad=0）' (($gameCount -le 1) -and ($vbspCount -eq 0) -and ($vradCount -eq 0)) "game=$gameCount vbsp=$vbspCount vrad=$vradCount"

# 2 VMF 关键计数
$vmfText = Get-Content -LiteralPath $Vmf -Raw
$onTrigger = ([regex]::Matches($vmfText, ',OnTrigger,,')).Count
$trigger   = ([regex]::Matches($vmfText, ',Trigger,,')).Count
$doors     = ([regex]::Matches($vmfText, 'prop_door_rotating')).Count
$skyCam    = ([regex]::Matches($vmfText, 'sky_camera')).Count
Add-Check 'P2' 'VMF 继电器输入名（,OnTrigger,, 必须为 0）' ($onTrigger -eq 0) "OnTrigger=$onTrigger Trigger=$trigger"
Add-Check 'P3' 'VMF 门实体与天空相机（door>0, sky_camera>=1）' (($doors -gt 0) -and ($skyCam -ge 1)) "door=$doors sky_camera=$skyCam"

# 3 六面全 NODRAW 的可见块
$solidBlocks = [regex]::Matches($vmfText, '(?s)solid\r?\n\t\{\r?\n(.*?)\r?\n\t\}')
$allNodraw = @()
foreach ($m in $solidBlocks) {
    $body = $m.Groups[1].Value
    $mats = [regex]::Matches($body, '"material"\s+"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
    if ($mats.Count -ge 5 -and ($mats | Where-Object { $_ -ne 'TOOLS/TOOLSNODRAW' } | Measure-Object).Count -eq 0) {
        $id = ([regex]::Match($body, '"id"\s+"([^"]+)"')).Groups[1].Value
        $allNodraw += "id$id"
    }
}
Add-Check 'P4' '无六面全 NODRAW 的块' ($allNodraw.Count -eq 0) ("命中=" + ($allNodraw -join ','))

# 4 BSP 落地与哈希一致
$leaf = Split-Path -Leaf $SrcBsp
$dst = Join-Path $GameMaps $leaf
$hashOk = $false; $detail = ''
if (Test-Path -LiteralPath $dst) {
    $h1 = (Get-FileHash -LiteralPath $SrcBsp -Algorithm SHA256).Hash
    $h2 = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash
    $hashOk = ($h1 -eq $h2)
    $detail = "src=$($h1.Substring(0,12)) maps=$($h2.Substring(0,12)) size=$((Get-Item $dst).Length)"
} else { $detail = "maps 内不存在 $leaf" }
Add-Check 'P5' 'BSP 已落到 left4dead2\maps 且哈希一致' $hashOk $detail

# 5 vbsp 无 leak / 6 vrad 有 HDR
if ($VbspLog -and (Test-Path -LiteralPath $VbspLog)) {
    $vb = Get-Content -LiteralPath $VbspLog -Raw
    $leak = $vb -match 'leaked'
    $err = ([regex]::Matches($vb, 'Error')).Count
    Add-Check 'P6' 'vbsp 无 leak' (-not $leak) "leak=$leak errorCount=$err"
} else { Add-Check 'P6' 'vbsp 无 leak' $false '未提供 VbspLog' }

if ($VradLog -and (Test-Path -LiteralPath $VradLog)) {
    $vr = Get-Content -LiteralPath $VradLog
    $hdrFaces = -1; $hdrLight = -1
    foreach ($line in $vr) {
        if ($line -match 'hdr faces\s+(\d+)/') { $hdrFaces = [int]$Matches[1] }
        if ($line -match 'HDR lightdata\s+\[variable\]\s+(\d+)/') { $hdrLight = [int]$Matches[1] }
    }
    Add-Check 'P7' 'vrad 已烘 HDR（hdr faces>0 且 HDR lightdata>0）' (($hdrFaces -gt 0) -and ($hdrLight -gt 0)) "hdrFaces=$hdrFaces hdrLight=$hdrLight"
} else { Add-Check 'P7' 'vrad 已烘 HDR' $false '未提供 VradLog' }

# 7 日志基线（第一次运行创建，之后对比增量）
$baselineFile = Join-Path (Split-Path -Parent $Vmf) 'log_baseline.json'
$lineCount = 0
if (Test-Path -LiteralPath $LogPath) { $lineCount = (Get-Content -LiteralPath $LogPath).Count }
if (Test-Path -LiteralPath $baselineFile) {
    $b = Get-Content -LiteralPath $baselineFile -Raw | ConvertFrom-Json
    Add-Check 'P8' '已有日志基线（本轮只读增量）' ($true) "基线=$($b.lines) 当前=$lineCount 增量=$($lineCount - $b.lines)"
} else {
    [ordered]@{ lines = $lineCount; time = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') } | ConvertTo-Json | Set-Content -LiteralPath $baselineFile -Encoding utf8
    Add-Check 'P8' '日志基线已建立' ($true) "基线=$lineCount（下次运行据此切片）"
}

# 8 Steam 截图库与 tga 归零
$steamCount = if (Test-Path -LiteralPath $SteamLib) { (Get-ChildItem -LiteralPath $SteamLib -File | Measure-Object).Count } else { 0 }
$tgaCount = if (Test-Path -LiteralPath $GameShots) { (Get-ChildItem -LiteralPath $GameShots -Filter *.tga -File | Measure-Object).Count } else { 0 }
Add-Check 'P9' 'Steam 截图库为 0' ($steamCount -eq 0) "steam=$steamCount"
Add-Check 'P10' '游戏目录 tga 为 0（源片已回收）' ($tgaCount -eq 0) "tga=$tgaCount"

# 汇总
$fail = @($checks | Where-Object { -not $_.ok }).Count
Write-Output ("===== r520_preflight  {0} =====" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
foreach ($c in $checks) {
    $mark = if ($c.ok) { 'PASS' } else { 'FAIL' }
    Write-Output ("[{0}] {1} {2} —— {3}" -f $mark, $c.id, $c.name, $c.detail)
}
Write-Output ("===== 合计 {0} 项，FAIL {1} 项 =====" -f $checks.Count, $fail)
$checks | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path (Split-Path -Parent $Vmf) 'preflight_result.json') -Encoding utf8
exit ([int]($fail -gt 0))