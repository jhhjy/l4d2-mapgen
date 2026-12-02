# R94：直接启动 island_c1，确认重打后的 VPK 能正常进图并截一张出生点验收图。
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
  '+map','island_c1','coop'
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
"LOADED=$ready" | Tee-Object -FilePath "$root\reports\r94_load_test.log"
Start-Sleep -Seconds 10
& "$root\tool\capture-screen.ps1" -OutFile "$root\reports\r94_island_c1_load.png"
Get-Content $log -Tail 80 | Out-File "$root\reports\r94_island_c1_console.txt" -Encoding utf8
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
