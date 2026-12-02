# tool/manage-addons.ps1 —— L4D2 addons 隔离/恢复（可逆，不删除任何文件）
# 用法：
#   powershell -File tool/manage-addons.ps1 -Status
#   powershell -File tool/manage-addons.ps1 -DisableAll
#   powershell -File tool/manage-addons.ps1 -Enable xian_8548
param(
  [switch]$Status,
  [switch]$DisableAll,
  [string]$Enable = "",
  [string]$Game = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
)
$ErrorActionPreference = "Stop"
$addons = Join-Path $Game "left4dead2\addons"
$root = Split-Path -Parent $PSScriptRoot
$backup = Join-Path $root "maps\_addons-disabled"
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"

if (-not (Test-Path $addons)) { throw "找不到 addons 目录：$addons" }
New-Item -ItemType Directory -Force -Path $backup | Out-Null

$vpks = Get-ChildItem $addons -File -Filter "*.vpk"
if ($Status) {
  Write-Host "addons 目录：$addons"
  Write-Host "  VPK 数量：$($vpks.Count)"
  $vpks | ForEach-Object { "  {0}  {1:N1} MB" -f $_.Name, ($_.Length / 1MB) }
  Write-Host "备份目录：$backup"
  Get-ChildItem $backup -File -ErrorAction SilentlyContinue | ForEach-Object { "  {0}  {1:N1} MB" -f $_.Name, ($_.Length / 1MB) }
  exit 0
}
if ($DisableAll) {
  $n = 0
  # 同时隔离 *.vpk 备份文件
  $files = Get-ChildItem $addons -File | Where-Object { $_.Name -like "*.vpk*" }
  foreach ($f in $files) {
    $dst = Join-Path $backup "$($f.Name).$stamp"
    Move-Item -LiteralPath $f.FullName -Destination $dst -Force
    $n++
  }
  # addonlist.txt 也挪走（游戏会自动重建）
  $al = Join-Path (Split-Path $addons -Parent) "addonlist.txt"
  if (Test-Path $al) {
    Copy-Item -LiteralPath $al -Destination (Join-Path $backup "addonlist.txt.$stamp") -Force
    Move-Item -LiteralPath $al -Destination (Join-Path $backup "addonlist.txt.moved-$stamp") -Force
    $n++
  }
  Write-Host "已隔离 $n 个文件到：$backup"
  Write-Host "现在启动游戏应能正常进入；确认能进后，再运行："
  Write-Host "  powershell -File tool/manage-addons.ps1 -Enable xian_8548"
  exit 0
}
if ($Enable) {
  $target = Get-ChildItem $backup -File -Filter "$Enable.vpk*" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $target) { throw "备份里找不到 $Enable.vpk*" }
  $dst = Join-Path $addons ($Enable + ".vpk")
  Copy-Item -LiteralPath $target.FullName -Destination $dst -Force
  Write-Host "已恢复：$dst（来自 $($target.Name)）"
  Write-Host "进游戏 → 附加战役 列表应出现 $Enable；若启动报 512，请再运行 -DisableAll 并回报。"
  exit 0
}
Write-Host "用法：-Status / -DisableAll / -Enable <地图名>"

