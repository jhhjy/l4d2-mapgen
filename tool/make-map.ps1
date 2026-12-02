# tool/make-map.ps1 —— 交互式：输入现实坐标 → 生成 L4D2 地图（由 生成地图.bat 调用）
# 直接运行也可以用：powershell -File tool\make-map.ps1
[CmdletBinding()]
param(
  [string]$Lat = '',
  [string]$Lon = '',
  [double]$Radius = 0,
  [string]$Name = '',
  [switch]$Compile
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Push-Location $root
try {
  Write-Host '=========================================================='
  Write-Host '   现实坐标 -> 求生之路 2 地图（Hammer++ VMF）'
  Write-Host '=========================================================='
  Write-Host ''
  Write-Host '取坐标：地图软件里右键该地点复制经纬度（Google 地图可直接复制；'
  Write-Host '高德/腾讯给的是国内坐标，量级相同、误差在几十米内，够用作街区骨架）。'
  Write-Host ''

  if (-not $Lat) { $Lat = (Read-Host '中心纬度（例 31.2304）').Trim() }
  if (-not $Lon) { $Lon = (Read-Host '中心经度（例 121.4737）').Trim() }
  if ($Radius -le 0) {
    $r = (Read-Host '半径/米（例 120；建议 50-300）').Trim()
    $Radius = if ($r) { [double]$r } else { 120 }
  }
  if (-not $Name) {
    $Name = (Read-Host '地图名（英文数字，例 mymap）').Trim()
    if (-not $Name) { $Name = 'realmap' }
  }
  if (-not ($Lat -match '^-?\d+(\.\d+)?$') -or -not ($Lon -match '^-?\d+(\.\d+)?$')) {
    Write-Host '[!] 纬度/经度格式不对（要十进制度，例如 31.2304）。' -ForegroundColor Red
    exit 1
  }

  $out = "maps\$Name.vmf"
  $args = @('tool/coord2map.mjs', '--center', "$Lat,$Lon", '--radius', "$Radius", '--name', $Name, '--out', $out)
  if ($Compile -or (Read-Host '生成后顺便编译验证？(y/N)') -eq 'y') { $args += '--compile' }

  Write-Host ''
  Write-Host '正在生成（首次会联网取 OpenStreetMap 建筑轮廓）…' -ForegroundColor Cyan
  & node @args
  if ($LASTEXITCODE -ne 0) { Write-Host '[!] 生成失败。' -ForegroundColor Red; exit 1 }

  Write-Host ''
  Write-Host '正在生成俯视预览…' -ForegroundColor Cyan
  & pwsh -NoProfile -File 'tool/render-preview.ps1' -Json "maps\$Name.json" -Out "maps\$Name.png"

  $bsp = "maps\$Name.bsp"
  Write-Host ''
  Write-Host '=========================================================='
  Write-Host ' 完成：'
  Write-Host "   maps\$Name.vmf   ← 用 Hammer++ 打开编辑"
  Write-Host "   maps\$Name.png   ← 俯视预览（先看形状对不对）"
  if (Test-Path $bsp) { Write-Host "   maps\$Name.bsp   ← 已编译，可直接进游戏" }
  Write-Host '=========================================================='
  Write-Host ''

  if (Test-Path $bsp) {
    $ans = Read-Host '要把编译好的 bsp 复制进游戏的 maps 目录吗？(y/N)'
    if ($ans -eq 'y') {
      $cands = @(
        'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps',
        'C:\Program Files (x86)\Steam\steamapps\common\Left 4 Dead 2\left4dead2\maps',
        'C:\Program Files\Steam\steamapps\common\Left 4 Dead 2\left4dead2\maps'
      )
      $dest = $cands | Where-Object { Test-Path $_ } | Select-Object -First 1
      if (-not $dest) {
        $dest = (Read-Host '没自动找到游戏 maps 目录，请粘贴路径').Trim('"').Trim()
      }
      if ($dest -and (Test-Path $dest)) {
        Copy-Item $bsp $dest -Force
        Write-Host "已复制到 $dest" -ForegroundColor Green
        Write-Host "进游戏控制台输入：map $Name" -ForegroundColor Green
      } else {
        Write-Host '[!] 目标目录不存在，跳过复制。' -ForegroundColor Yellow
      }
    }
  }
  Write-Host ''
  Read-Host '按回车键退出'
}
finally {
  Pop-Location
}
