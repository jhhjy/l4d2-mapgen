# 逐张启动 L4D2，确认优化后的 BSP 能进图。
# 用法：pwsh -File tool/smoke_pvs_maps.ps1 -Maps skyscraper_c1,metro_c1 ...
param([string[]]$Maps, [string]$OutLog = '', [int]$WaitSeconds = 45)
# 兼容 `-File` 传参：把 "a,b,c" 这种单字符串拆成数组，避免整串被当成一个地图名。
$Maps = $Maps | ForEach-Object { $_ -split ',' } | Where-Object { $_ -and $_.Trim() } | ForEach-Object { $_.Trim() }
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $g 'left4dead2\console.log'
$outLog = if ($OutLog) { [System.IO.Path]::GetFullPath($OutLog) } else { Join-Path $ws 'reports\walk_run\smoke_pvs_maps.log' }
$results = @()

foreach ($m in $Maps) {
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue }
    # 必须带 -game 和 -condebug，否则进程可能不写 console.log，无法判定进图。
    Start-Process -FilePath (Join-Path $g 'left4dead2.exe') `
        -ArgumentList "-game", "left4dead2", "-windowed", "-w", "800", "-h", "600", "-noborder", "-novid", "-condebug", "-nopause", "+map", $m `
        -WorkingDirectory $g | Out-Null
    Start-Sleep -Seconds $WaitSeconds
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    $text = if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue } else { '' }
    # 成功标志：日志出现 Map: <地图名>，且没有 Host_Error / not found。
    $loaded = $text -match ("Map: " + [regex]::Escape($m))
    $errors = @()
    if ($text -match 'Host_Error') { $errors += 'Host_Error' }
    if ($text -match "Map .* not found|Engine Error") { $errors += 'MapNotFound' }
    if ($text -match 'Engine Error') { $errors += 'EngineError' }
    $status = if ($loaded -and $errors.Count -eq 0) { 'PASS' } else { 'FAIL' }
    $results += "$m | $status | loaded=$loaded | errors=$($errors -join ',')"
    $results | Set-Content -LiteralPath $outLog -Encoding UTF8
}
$results | ForEach-Object { $_ }
