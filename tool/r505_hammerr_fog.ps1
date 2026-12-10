# =====================================================================
# r505_hammerr_fog.ps1 —— 【实验性，已判定 2026-12-11 不出雾】雾预览探针
# =====================================================================
# 结论先行：这条链路能把 fog 环境准备成功（environment_ready:true），但 render_view
# 不合成雾，开/关雾的对照图像素逐位相同。保留它只为以后有人要接着啃时省一次跑通，
# 不要拿它的图当"雾的观感验收"。雾的验收仍走工具 game 内 point_viewcontrol 实拍。

# 背景：游戏内实拍用 setpos 瞬移会拿到空 leaf（全黑帧），没有可靠机位；
# HammeRR 的视口能直接按世界坐标摆相机，并且有 fog_preview（可读 map 里的
# env_fog_controller，按 TurnOn/SetColor/SetStartDist… 播一遍）。
# 这个脚本：启动编辑器（带材质内容包）→ 打开 VMF 副本 → 读雾控制器 →
# 启用雾预览 → 按机位表出图。用来回答"这团雾好不好看"。
#
# 用法：
#   pwsh tool/r505_hammerr_fog.ps1 -Vmf <x.vmf> -ShotsJson <shots.json> -OutDir <dir> [-NoFog]
param(
    [Parameter(Mandatory = $true)][string]$Vmf,
    [Parameter(Mandatory = $true)][string]$ShotsJson,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [string]$GameInfo = '',
    [string]$ContentRoot = 'D:\L4D2_Work\_hammerr\content',
    [string]$WorkDir = 'D:\L4D2_Work\_hammerr\tmp',
    [string]$Fgd = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd',
    [string]$Exe = 'D:\L4D2_Work\_hammerr\app\HammeRR-v2026.11.4-windows-x86_64\editor.exe',
    [int]$Port = 7377,
    [switch]$NoFog
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'lib\hammerr.ps1')

New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$GameInfo = Get-HammerrGameInfo -Vmf $Vmf -ContentRoot $ContentRoot -Override $GameInfo
$copy = New-HammerrVmfCopy -Vmf $Vmf -WorkDir $WorkDir -Prefix 'fog'

$argList = @('--game', ('"' + $GameInfo + '"'), '--fgd', ('"' + $Fgd + '"'), '--mcp-port', "$Port")
$proc = Start-Process -FilePath $Exe -ArgumentList $argList -PassThru
$base = "http://127.0.0.1:$Port/mcp"
for ($i = 0; $i -lt 90; $i++) {
    Start-Sleep -Seconds 1
    try { $null = Invoke-WebRequest -Uri $base -Method Get -TimeoutSec 2 -SkipHttpErrorCheck; break } catch { }
    if ($proc.HasExited) { throw '编辑器提前退出' }
}
$hdr = @{ 'Content-Type' = 'application/json'; 'Accept' = 'application/json, text/event-stream' }
$init = @{ jsonrpc = '2.0'; id = 1; method = 'initialize'; params = @{ protocolVersion = '2025-06-18'; capabilities = @{}; clientInfo = @{ name = 'doubao-main'; version = '1.0' } } } | ConvertTo-Json -Depth 6
$r = Invoke-WebRequest -Uri $base -Method Post -Headers $hdr -Body $init -TimeoutSec 20 -SkipHttpErrorCheck
$sid = $r.Headers['Mcp-Session-Id']; if ($sid -is [array]) { $sid = $sid[0] }
if ($sid) { $hdr['Mcp-Session-Id'] = $sid }

function Mcp($id, $method, $params) {
    $body = @{ jsonrpc = '2.0'; id = $id; method = $method; params = $params } | ConvertTo-Json -Depth 14 -Compress
    $resp = Invoke-WebRequest -Uri $base -Method Post -Headers $hdr -Body $body -TimeoutSec 120 -SkipHttpErrorCheck
    $txt = $resp.Content
    if ($txt -match '^event:|^data:') {
        $txt = ($txt -split "`n" | Where-Object { $_ -match '^data:' } | ForEach-Object { $_ -replace '^data:\s*', '' }) -join "`n"
    }
    return $txt
}

Mcp 0 'notifications/initialized' @{} | Out-Null

Mcp 5 'tools/call' @{ name = 'open_document'; arguments = @{ path = $copy } } | Out-File (Join-Path $OutDir 'open.json') -Encoding UTF8
$docs = Mcp 6 'tools/call' @{ name = 'list_documents'; arguments = @{} }
$docObj = ($docs | ConvertFrom-Json).result.content[0].text | ConvertFrom-Json
$leaf = Split-Path $copy -Leaf
$hit = $docObj.documents | Where-Object { $_.title -eq $leaf } | Select-Object -First 1
if (-not $hit) { $hit = $docObj.documents | Select-Object -Last 1 }
$docId = $hit.document_id
"文档 id=$docId 标题=$($hit.title)"

if (-not $NoFog) {
    # 先看地图里有哪些合格的 env_fog_controller，以及当前快照号（改动要带最新快照，否则被拒）
    $fp = Mcp 8 'tools/call' @{ name = 'get_fog_preview'; arguments = @{ document_id = $docId } }
    $fp | Out-File (Join-Path $OutDir 'fog_before.json') -Encoding UTF8
    $fpObj = ($fp | ConvertFrom-Json).result.content[0].text | ConvertFrom-Json
    "雾控制器数量=$($fpObj.controllers.Count) 快照=$($fpObj.snapshot)"
    foreach ($c in $fpObj.controllers) { "  控制器 id=$($c.id) 名字=$($c.targetname) 启用=$($c.enabled)" }

    if ($fpObj.controllers.Count -gt 0) {
        $cid = $fpObj.controllers[0].id
        # enabled=true 只挂控制器；真正让画面变色的是后面的 control_fog_preview TurnOn
        $set = Mcp 9 'tools/call' @{ name = 'set_fog_preview'; arguments = @{ document_id = $docId; enabled = $true; controller = $cid; snapshot = $fpObj.snapshot } }
        $set | Out-File (Join-Path $OutDir 'fog_set.json') -Encoding UTF8
        $setObj = ($set | ConvertFrom-Json)
        if ($setObj.result.isError) { "set_fog_preview 失败：" + $setObj.result.content[0].text }
        else {
            $snap2 = $setObj.result.content[0].text | ConvertFrom-Json
            $snapNo = $snap2.snapshot
            "已挂雾控制器，新快照=$snapNo"
            # 光有控制器还不够：雾要「准备环境」后才在视口里生效（这是 HammeRR 的 prepare_environment 语义）
            $prep = Mcp 10 'tools/call' @{ name = 'control_fog_preview'; arguments = @{ document_id = $docId; expected_snapshot = $snapNo; action = 'prepare_environment'; background = $false } }
            $prep | Out-File (Join-Path $OutDir 'fog_prepare.json') -Encoding UTF8
            if (($prep | ConvertFrom-Json).result.isError) { "prepare_environment 失败：" + ($prep | ConvertFrom-Json).result.content[0].text }
            else {
                "prepare_environment 成功"
                $prepObj = ($prep | ConvertFrom-Json).result.content[0].text | ConvertFrom-Json
                $snap3 = $prepObj.snapshot
                # 控制器 authored 的 enabled=false，必须再喂一次 TurnOn，否则雾不参与合成
                $on = Mcp 11 'tools/call' @{ name = 'control_fog_preview'; arguments = @{ document_id = $docId; expected_snapshot = $snap3; action = 'input'; input = 'TurnOn'; controller = $cid; background = $false } }
                if (($on | ConvertFrom-Json).result.isError) { "TurnOn 失败：" + ($on | ConvertFrom-Json).result.content[0].text }
                else { "TurnOn 成功" }
            }
        }
    } else {
        "地图里没有可用的 env_fog_controller，跳过雾预览"
    }
}

$shots = Get-Content -LiteralPath $ShotsJson -Raw -Encoding UTF8 | ConvertFrom-Json
$id = 20
foreach ($s in $shots) {
    $id++
    $args = @{ width = 1280; height = 720; lighting_preview = $true; lighting_channel = 'ldr'; lighting_quality = 'detail'; document_id = $docId }
    # render_view 的雾开关是独立参数：只挂控制器不传这两个，画面不会体现雾
    if (-not $NoFog -and $cid) { $args.fog_preview = $true; $args.fog_selection = 'environment'; $args.fog_channel = 'ldr' }
    if ($NoFog) { $args.fog_preview = $false }
    if ($s.camera) { $args.camera = $s.camera }
    if ($s.surface) { $args.surface = $s.surface }
    $res = Mcp $id 'tools/call' @{ name = 'render_view'; arguments = $args }
    $obj = $res | ConvertFrom-Json
    if ($obj.error) { "SHOT=$($s.tag) 失败: " + ($obj.error.message); continue }
    $img = $obj.result.content | Where-Object { $_.type -eq 'image' } | Select-Object -First 1
    if (-not $img) { "SHOT=$($s.tag) 没有图像：" + $res.Substring(0, [Math]::Min(200, $res.Length)); continue }
    $png = Join-Path $OutDir ("{0}.png" -f $s.tag)
    [IO.File]::WriteAllBytes($png, [Convert]::FromBase64String($img.data))
    "SHOT=$png"
}

$proc | Stop-Process -Force -ErrorAction SilentlyContinue
"done"


