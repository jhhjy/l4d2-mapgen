# R93：启动 island_c1 并保留进程，供 Computer Use 接管控制台。
$ErrorActionPreference = 'Continue'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$cfg = "$gdir\left4dead2\cfg\chain.cfg"
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','-windowed','-w','1280','-h','720',
  '+map','island_c1','+exec','chain.cfg','+exec','r93.cfg','coop'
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
"LOADED=$ready" | Tee-Object -FilePath "$root\reports\r93_cu_view.log"
Start-Sleep -Seconds 12
"KEEP_ALIVE pid=$((Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1).Id)" |
  Tee-Object -FilePath "$root\reports\r93_cu_view.log" -Append
