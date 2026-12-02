# 把 maps/_patched/*.vpk 替换进游戏 addons（关闭 L4D2 后运行）
# 原 addons 里的同名 VPK 会先备份到 maps/_vpk-backup/
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$patched = Join-Path $root "maps\_patched"
$addons = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons"
$backup = Join-Path $root "maps\_vpk-backup"

if (-not (Test-Path $patched)) { Write-Host "没有 maps\_patched 目录（先跑 fix-addon-mission.mjs --all）"; exit 1 }
if (-not (Test-Path $addons)) { Write-Host "找不到 addons 目录：$addons"; exit 1 }
$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue
if ($proc) { Write-Host "L4D2 正在运行，请先退出游戏再运行本脚本。"; exit 1 }

New-Item -ItemType Directory -Force -Path $backup | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$n = 0
foreach ($f in Get-ChildItem $patched -Filter *.vpk) {
  $dst = Join-Path $addons $f.Name
  if (Test-Path $dst) {
    Copy-Item -LiteralPath $dst -Destination (Join-Path $backup ("$($f.BaseName)-$stamp.vpk")) -Force
  }
  Copy-Item -LiteralPath $f.FullName -Destination $dst -Force
  Write-Host ("[ok] " + $f.Name + " -> addons")
  $n++
}
Write-Host "`n完成：替换 $n 个 VPK。进游戏看 附加战役 列表。"
