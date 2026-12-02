# R93：直接启动 left4dead2.exe，绕开 Steam 启动选项里的 +map wheat_c1。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$exe = "$gdir\left4dead2.exe"
$log = "$gdir\left4dead2\console.log"

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

Start-Process -FilePath $exe -WorkingDirectory $gdir -ArgumentList @(
  '-game','left4dead2','-novid','-condebug','-windowed','-w','1280','-h','720',
  '+map','island_c1','+exec','r93.cfg','coop'
) | Out-Null

$deadline = (Get-Date).AddSeconds(180)
$ready = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 800
  if (Test-Path $log) {
    try {
      $t = [IO.File]::ReadAllText($log)
      if ($t -match 'Map: island_c1') { $ready = $true; break }
    } catch { }
  }
}
"LOADED=$ready" | Tee-Object -FilePath "$root\reports\r93_direct_view.log"
Start-Sleep -Seconds 12
"KEEP_ALIVE pid=$((Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1).Id)" |
  Tee-Object -FilePath "$root\reports\r93_direct_view.log" -Append
