# =====================================================================
# r505_hammerr_shots.ps1 —— 一次启动、多机位出图（用 HammeRR 的 render_view）
# =====================================================================
# 与 r505_hammerr_render.ps1 的分工：那个只验「能不能出图」；
# 这个按 -ShotsJson 里的机位表批量渲染，每张都解 base64 存 PNG。
# 机位表格式：[{"tag":"spawn_eye","camera":{"position":[...],"yaw":0,"pitch":0,"fov":90}}]
# render_view 的 camera 支持 position / yaw / pitch / fov / look_at / projection / center / ortho_height。
param(
    [Parameter(Mandatory = $true)][string]$Vmf,
    [Parameter(Mandatory = $true)][string]$ShotsJson,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [string]$GameInfo = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\gameinfo.txt',
    [string]$Fgd = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd',
    [string]$Exe = 'D:\L4D2_Work\_hammerr\app\HammeRR-v2026.11.4-windows-x86_64\editor.exe',
    [int]$Port = 7377
)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$copy = Join-Path $OutDir ('probe_' + (Split-Path $Vmf -Leaf))
Copy-Item -LiteralPath $Vmf -Destination $copy -Force
# 我们的 VMF 里 world/solid/entity 的 id 会重号，HammeRR 会直接拒收（duplicate object ID），
# 所以打开前先做一次全局重编号（vbsp 不在意，编辑器在意）。
& node (Join-Path $PSScriptRoot 'vmf_renumber_ids.mjs') $copy | Out-Null
Remove-Item ($copy + '.bak') -ErrorAction SilentlyContinue

# 用法是「editor [map.vmf] …」，但实测命令行传路径不稳定（编辑器会当成 New document），
# 所以改成：先空文档启动，再用 MCP 的 open_document 打开副本。这样路径、FGD、文档 id 都可控。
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
    $resp = Invoke-WebRequest -Uri $base -Method Post -Headers $hdr -Body $body -TimeoutSec 90 -SkipHttpErrorCheck
    $txt = $resp.Content
    if ($txt -match '^event:|^data:') {
        $txt = ($txt -split "`n" | Where-Object { $_ -match '^data:' } | ForEach-Object { $_ -replace '^data:\s*', '' }) -join "`n"
    }
    return $txt
}

Mcp 0 'notifications/initialized' @{} | Out-Null

# 用 MCP 打开副本（命令行传路径不可靠），再取文档 id
$open = Mcp 5 'tools/call' @{ name = 'open_document'; arguments = @{ path = $copy } }
$open | Out-File (Join-Path $OutDir 'open.json') -Encoding UTF8
$docs = Mcp 6 'tools/call' @{ name = 'list_documents'; arguments = @{} }
$docs | Out-File (Join-Path $OutDir 'documents.json') -Encoding UTF8
$docObj = ($docs | ConvertFrom-Json).result.content[0].text | ConvertFrom-Json
# 可能同时存在「启动时的空文档」和「刚打开的副本」，按标题挑对的那个，别拍空气
$leaf = Split-Path $copy -Leaf
$hit = $docObj.documents | Where-Object { $_.title -eq $leaf } | Select-Object -First 1
if (-not $hit) { $hit = $docObj.documents | Where-Object { $_.title -ne 'untitled.vmf' } | Select-Object -Last 1 }
if (-not $hit) { $hit = $docObj.documents | Select-Object -Last 1 }
$docId = $hit.document_id
if (-not $docId) { $docId = $hit.id }
"文档 id=$docId  标题=$($hit.title)  共 $($docObj.documents.Count) 个文档"

# 地图元信息：确认文档确实打开、对象数正常，避免"空文档里拍空气"
$mi = Mcp 10 'tools/call' @{ name = 'get_map_info'; arguments = @{ document_id = $docId } }
$mi | Out-File (Join-Path $OutDir 'map_info.json') -Encoding UTF8
try {
    $miTxt = ($mi | ConvertFrom-Json).result.content[0].text | ConvertFrom-Json
    "map_info: title=$($miTxt.title) world_brushes=$($miTxt.world_brushes) brush_entities=$($miTxt.brush_entities) point_entities=$($miTxt.point_entities)"
} catch { "map_info 解析失败" }

$shots = Get-Content -LiteralPath $ShotsJson -Raw -Encoding UTF8 | ConvertFrom-Json
$id = 20
foreach ($s in $shots) {
    $id++
    $args = @{ width = 1280; height = 720; lighting_preview = $true; lighting_channel = 'ldr'; lighting_quality = 'detail'; document_id = $docId }
    if ($s.camera) { $args.camera = $s.camera }
    if ($s.surface) { $args.surface = $s.surface }
    $res = Mcp $id 'tools/call' @{ name = 'render_view'; arguments = $args }
    $obj = $res | ConvertFrom-Json
    if ($obj.error) { "SHOT=$($s.tag) 失败: " + ($obj.error.message); continue }
    $img = $obj.result.content | Where-Object { $_.type -eq 'image' } | Select-Object -First 1
    if (-not $img) { "SHOT=$($s.tag) 没有图像，回包: " + $res.Substring(0, [Math]::Min(200, $res.Length)); continue }
    $png = Join-Path $OutDir ("{0}.png" -f $s.tag)
    [IO.File]::WriteAllBytes($png, [Convert]::FromBase64String($img.data))
    "SHOT=$png"
}

$proc | Stop-Process -Force -ErrorAction SilentlyContinue
"done"
