# 海岛探针截图（启动参数版）：避开游戏控制台剪贴板注入在多语言环境下变成替换字符的问题。
# 通过 Steam 启动参数在换图后直接执行 sv_cheats/noclip/setpos/setang，再截屏。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$shots = "$root\reports\walk_run"
$mapSrc = "$root\maps\_island_probe\island_probe.bsp"
$mapDst = "$gdir\left4dead2\maps\island_probe.bsp"
if (!(Test-Path $shots)) { New-Item -ItemType Directory -Path $shots -Force | Out-Null }
Copy-Item -LiteralPath $mapSrc -Destination $mapDst -Force

Add-Type -AssemblyName System.Windows.Forms,System.Drawing
function Cap([string]$name) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width,$b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size)
  $out = Join-Path $shots $name
  $bmp.Save($out,[System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
  return (Get-Item $out).Length
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always','-novid',
  '+map','island_probe','coop',
  '+sv_cheats','1','+god','+noclip',
  '+setpos','242','-2008','500',
  '+setang','-2','90','0'
) | Out-Null

for ($i=0; $i -lt 260; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 30 -ErrorAction SilentlyContinue | Out-String
    if ($t -match 'Map: island_probe') { break }
  }
}
Write-Host ("LOADED {0}s" -f [math]::Round($i*0.4,1))
Start-Sleep -Seconds 12
Write-Host ('SHOT_LH=' + (Cap 'island_lighthouse_arg.png'))
Write-Host 'CAPTURE_DONE'
