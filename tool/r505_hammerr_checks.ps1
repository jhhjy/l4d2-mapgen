# =====================================================================
# r505_hammerr_checks.ps1 —— 用 HammeRR 自带的 map checks 查 leak / 实体问题
# =====================================================================
# 目的：验证「不编译也能查 leak」这条能力，看它报什么、够不够我们用。
# 用法：pwsh tool/r505_hammerr_checks.ps1 -Vmf <x.vmf> -OutDir <dir>
param(
    [Parameter(Mandatory = $true)][string]$Vmf,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [string]$GameInfo = '',
    [string]$ContentRoot = 'D:\L4D2_Work\_hammerr\content',
    [string]$WorkDir = 'D:\L4D2_Work\_hammerr\tmp',
    [string]$Fgd = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd',
    [string]$Exe = 'D:\L4D2_Work\_hammerr\app\HammeRR-v2026.11.4-windows-x86_64\editor.exe',
    [int]$Port = 7377
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'lib\hammerr.ps1')

New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
$GameInfo = Get-HammerrGameInfo -Vmf $Vmf -ContentRoot $ContentRoot -Override $GameInfo
$copy = New-HammerrVmfCopy -Vmf $Vmf -WorkDir $WorkDir -Prefix 'chk'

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
Mcp 5 'tools/call' @{ name = 'open_document'; arguments = @{ path = $copy } } | Out-Null
$docs = Mcp 6 'tools/call' @{ name = 'list_documents'; arguments = @{} }
$docObj = ($docs | ConvertFrom-Json).result.content[0].text | ConvertFrom-Json
$hit = $docObj.documents | Where-Object { $_.title -eq (Split-Path $copy -Leaf) } | Select-Object -First 1
if (-not $hit) { $hit = $docObj.documents | Select-Object -Last 1 }
$docId = $hit.document_id
"文档=$($hit.title)"

$run = Mcp 20 'tools/call' @{ name = 'run_map_checks'; arguments = @{ document_id = $docId } }
$run | Out-File (Join-Path $OutDir 'checks.json') -Encoding UTF8
$runObj = $run | ConvertFrom-Json
if ($runObj.result.isError) { "run_map_checks 失败：" + $runObj.result.content[0].text }
else {
    $txt = $runObj.result.content[0].text | ConvertFrom-Json
    "checks 返回字段：" + (($txt.PSObject.Properties.Name) -join ', ')
    $txt | ConvertTo-Json -Depth 6 | Out-File (Join-Path $OutDir 'checks_pretty.json') -Encoding UTF8
}

$proc | Stop-Process -Force -ErrorAction SilentlyContinue
"done"
