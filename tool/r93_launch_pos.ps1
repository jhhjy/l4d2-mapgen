# R93：直接启动 c1，并把机位写成启动参数；不依赖键盘焦点。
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
  '+map','island_c1',
  '+sv_cheats','1',
  '+god',
  '+noclip',
  '+director_stop',
  '+setpos','2285.2','646.9','760',
  '+setang','25','206.2','0',
  'coop'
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
"LOADED=$ready" | Tee-Object -FilePath "$root\reports\r93_pos_view.log"
Start-Sleep -Seconds 10
& "$root\tool\capture-screen.ps1" -OutFile "$root\reports\r93_island_c1_planterA_posarg.png"
Get-Content $log -Tail 40 | Out-File "$root\reports\r93_pos_console.txt" -Encoding utf8
