# render-preview.ps1 —— 把 coord2map 输出的 .json 画成俯视 PNG 预览
# 用法：pwsh -File tool/render-preview.ps1 -Json maps/xxx.json -Out maps/xxx.png
#
# 注意：坑过一次 —— 道路循环里如果用 $a/$b 当端点变量，会覆盖地图边界 $b，
#       导致之后的建筑/树全部按错误边界映射。这里边界变量统一用 $BX0 等，端点用 $pA/$pB。
[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)][string]$Json,
  [string]$Out = ''
)
$ErrorActionPreference = 'Stop'
if (-not $Out) { $Out = [System.IO.Path]::ChangeExtension($Json, '.png') }

$d = Get-Content -LiteralPath $Json -Raw -Encoding utf8 | ConvertFrom-Json

$W = 1000
$PAD = 40
$BX0 = [double]$d.bounds.x0
$BY0 = [double]$d.bounds.y0
$BX1 = [double]$d.bounds.x1
$BY1 = [double]$d.bounds.y1
$SPANX = [double]($BX1 - $BX0)
$SPANY = [double]($BY1 - $BY0)
if ($SPANX -le 0 -or $SPANY -le 0) { throw "边界异常：$SPANX x $SPANY" }
$SC = ($W - $PAD * 2) / [Math]::Max($SPANX, 1)
$H = [int]($SPANY * $SC + $PAD * 2)

Add-Type -AssemblyName System.Drawing
$bmp = New-Object System.Drawing.Bitmap $W, $H
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.Clear([System.Drawing.Color]::FromArgb(20, 22, 26))


# Source 坐标 → 画布（北在上，故 Y 翻转）
function P([double]$x, [double]$y) {
  $px = $PAD + ($x - $BX0) * $SC
  $py = $H - $PAD - ($y - $BY0) * $SC
  return [System.Drawing.PointF]::new([float]$px, [float]$py)
}

# 地面 / 地形
if ($d.terrain -and $d.terrain.heights) {
  # 有真实高程：逐格画"高程+坡向光照"的阴影图，形成立体感
  $tnx = [int]$d.terrain.nx; $tny = [int]$d.terrain.ny
  $hArr = $d.terrain.heights
  # 注意：heights 里是 Source units（不是米），必须用数组自身的范围归一化
  $hMinU = [double]::MaxValue; $hMaxU = [double]::MinValue
  for ($j = 0; $j -lt $tny; $j++) { for ($i = 0; $i -lt $tnx; $i++) { $v0 = [double]$hArr[$j][$i]; if ($v0 -lt $hMinU) { $hMinU = $v0 }; if ($v0 -gt $hMaxU) { $hMaxU = $v0 } } }
  $hRange = [Math]::Max(1.0, $hMaxU - $hMinU)
  $cw = ($SPANX * $SC) / [Math]::Max(1, $tnx - 1)
  $ch = ($SPANY * $SC) / [Math]::Max(1, $tny - 1)
  for ($j = 0; $j -lt $tny - 1; $j++) {
    for ($i = 0; $i -lt $tnx - 1; $i++) {
      $th = [double]$hArr[$j][$i]
      $th2 = [double]$hArr[$j][[Math]::Min($tnx - 1, $i + 1)]
      $th3 = [double]$hArr[[Math]::Min($tny - 1, $j + 1)][$i]
      # 坡向：朝左上打光（西北方向），坡越陡越暗
      $grad = ((($th2 - $th) + ($th3 - $th)) / $hRange) * 2.0
      $grad = [Math]::Max(-1.0, [Math]::Min(1.0, $grad))
      $shade = 0.92 - 0.45 * $grad
      $t2 = ($th - $hMinU) / $hRange
      # 低处偏黄绿（河谷/平地），高处偏灰绿（山丘）
      $rr = (118 + 46 * $t2) * $shade
      $gg = (128 + 34 * $t2) * $shade
      $bb = (96 + 26 * $t2) * $shade
      $rr = [int][Math]::Max(0, [Math]::Min(255, $rr))
      $gg = [int][Math]::Max(0, [Math]::Min(255, $gg))
      $bb = [int][Math]::Max(0, [Math]::Min(255, $bb))
      $b2 = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, $rr, $gg, $bb))
      $g.FillRectangle($b2, [float]($PAD + $i * $cw), [float]($PAD + $j * $ch), [float]($cw + 0.8), [float]($ch + 0.8))
      $b2.Dispose()
    }
  }
} else {
  $groundBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(48, 50, 56))
  $g.FillRectangle($groundBrush, [float]$PAD, [float]$PAD, [float]($SPANX * $SC), [float]($SPANY * $SC))
  $groundBrush.Dispose()
}

# 可玩区域（--route 时是"走廊 + 广场"的非矩形；铺在地面之上、道路之下）
if ($d.region) {
  $brRegion = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(46, 74, 62))
  foreach ($r in $d.region) {
    $q0 = P ([double]$r[0]) ([double]$r[1])
    $q1 = P ([double]$r[2]) ([double]$r[3])
    $rr = [System.Drawing.RectangleF]::new([float]$q0.X, [float]$q1.Y,
      [float]([Math]::Abs($q1.X - $q0.X)), [float]([Math]::Abs($q0.Y - $q1.Y)))
    $g.FillRectangle($brRegion, $rr)
  }
  $brRegion.Dispose()
  if ($d.route -and $d.route.Count -ge 2) {
    $penRoute = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(120, 210, 160)), 2
    $penRoute.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
    [System.Drawing.PointF[]]$pts = @()
    foreach ($rp in $d.route) { $pts += (P ([double]$rp[0]) ([double]$rp[1])) }
    $g.DrawLines($penRoute, $pts)
    $penRoute.Dispose()
  }
}

# 道路
if ($d.roads) {
  $roadPen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(120, 96, 100, 108)), ([float][Math]::Max(2.0, 6 * $SC))
  foreach ($seg in $d.roads) {
    if ($null -eq $seg -or $seg.Count -lt 2) { continue }
    $pA = P ([double]$seg[0][0]) ([double]$seg[0][1])
    $pB = P ([double]$seg[1][0]) ([double]$seg[1][1])
    $g.DrawLine($roadPen, $pA, $pB)
  }
  $roadPen.Dispose()
}

# 建筑（按高度上色：越高越亮）
$maxH = 1.0
foreach ($bl in $d.buildings) { if ([double]$bl.height -gt $maxH) { $maxH = [double]$bl.height } }
foreach ($bl in $d.buildings) {
  $pts = [System.Collections.Generic.List[System.Drawing.PointF]]::new()
  foreach ($pt in $bl.poly) { $pts.Add((P ([double]$pt[0]) ([double]$pt[1]))) }
  $arr = $pts.ToArray()
  if ($arr.Count -lt 3) { continue }
  $tt = [Math]::Min(1.0, [double]$bl.height / $maxH)
  $r = [int](90 + 140 * $tt); $gg = [int](120 + 50 * $tt); $bb = [int](150 - 30 * $tt)
  $brush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(235, $r, $gg, $bb))
  $g.FillPolygon($brush, $arr)
  $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(140, 225, 240, 255)), ([float]1.1)
  $g.DrawPolygon($pen, $arr)
  $brush.Dispose(); $pen.Dispose()
}

# 树木
if ($d.trees) {
  $treeBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(210, 60, 170, 80))
  foreach ($tr in $d.trees) {
    $p2 = P ([double]$tr[0]) ([double]$tr[1])
    $g.FillEllipse($treeBrush, [float]($p2.X - 2.5), [float]($p2.Y - 2.5), [float]5, [float]5)
  }
  $treeBrush.Dispose()
}

# 出生点
if ($d.spawn) {
  $sp = P ([double]$d.spawn[0]) ([double]$d.spawn[1])
  $sb = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 40, 230, 90))
  $g.FillEllipse($sb, [float]($sp.X - 6), [float]($sp.Y - 6), [float]12, [float]12)
  $sb.Dispose()
}

# 比例尺
$upm = if ($d.unitsPerMeter) { [double]$d.unitsPerMeter } else { 39.3700787 }
$barPx = (50 * $upm) * $SC
$bx = $PAD + 8; $by = $H - 18
$g.DrawLine([System.Drawing.Pens]::White, [float]$bx, [float]$by, [float]($bx + $barPx), [float]$by)
$g.DrawLine([System.Drawing.Pens]::White, [float]$bx, [float]($by - 4), [float]$bx, [float]($by + 4))
$g.DrawLine([System.Drawing.Pens]::White, [float]($bx + $barPx), [float]($by - 4), [float]($bx + $barPx), [float]($by + 4))
$g.DrawString('50 m', (New-Object System.Drawing.Font 'Consolas', 10), [System.Drawing.Brushes]::White, [float]($bx + $barPx + 6), [float]($by - 8))

# 标题
$name = [System.IO.Path]::GetFileNameWithoutExtension($Json)
$nb = if ($d.buildings) { $d.buildings.Count } else { 0 }
$nt = if ($d.trees) { $d.trees.Count } else { 0 }
$title = "$name  ·  $nb buildings  ·  $nt trees  ·  $([Math]::Round($SPANX / $upm)) m × $([Math]::Round($SPANY / $upm)) m"
$g.DrawString($title, (New-Object System.Drawing.Font 'Microsoft YaHei', 10), [System.Drawing.Brushes]::LightGray, [float]10, [float]10)

$g.Dispose()
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
Write-Host "已生成预览：$Out  ($W x $H)"
