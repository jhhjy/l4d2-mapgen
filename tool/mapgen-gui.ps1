# tool/mapgen-gui.ps1 —— 现实坐标 → L4D2 地图生成器（图形界面 · 单窗口应用）
#
# 启动：双击工作区根目录的「地图生成器.bat」
#
# 设计目标（像软件而不是脚本）：
#   · 顶部品牌栏 + 分区卡片布局 + 强调色主按钮
#   · 右侧生成进度：进度条 + 百分比 + 当前阶段 + 耗时/预计剩余 + 步骤清单（✓/▶）
#   · 底部实时日志（子进程输出增量读取）
#   · 底部状态栏显示工作区与游戏 addons 路径
#   · 记住上次输入的经纬度/半径/图层勾选（tool/.gui-state.json）
#   · 自定义应用图标（tool/app.ico，首次运行自动生成）
#
# 进度来源：node 脚本输出 "##PROG|<百分比>|<阶段说明>" 行，界面解析后驱动进度条。

[CmdletBinding()]
param(
  [switch]$AutoRun,
  [switch]$MapLibrary
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$ROOT = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $ROOT
$STATE_FILE = Join-Path $ROOT 'tool\.gui-state.json'
$ICON_FILE = Join-Path $ROOT 'tool\app.ico'
$VERSION_FILE = Join-Path $ROOT 'VERSION.json'

# ---------------------------------------------------------------- 版本号（唯一版本源）
# 所有界面只读 VERSION.json，避免源码、桌面快捷方式和历史 exe 各写一个版本号。
# 回退值必须与 VERSION.json 当前内容保持一致：万一文件损坏或被删，界面显示的仍是
# 真实版本，而不是与代码脱节的老串（R288 之前这里留的是 v3.6 / 20261128-R144）。
$script:AppVersion = 'v1.1'
$script:AppBuild = '20261202-R288'
# 源码指纹：把本脚本自身的最后修改时间带上界面，用户一眼就能判断"跑的是不是最新那份"。
# 这是"实时同步"的可视化证据——只要脚本被改过，标题栏的日期就会跟着变。
$script:SourceStamp = '未知'
try { $script:SourceStamp = (Get-Item -LiteralPath $PSCommandPath).LastWriteTime.ToString('MM-dd HH:mm') } catch { }
if (Test-Path -LiteralPath $VERSION_FILE) {
  try {
    $verData = Get-Content -LiteralPath $VERSION_FILE -Raw -Encoding utf8 | ConvertFrom-Json
    if ($verData.display) { $script:AppVersion = [string]$verData.display }
    if ($verData.build) { $script:AppBuild = [string]$verData.build }
  } catch {
    # 版本文件损坏时保留内置回退值，界面仍可启动
  }
}

$script:running = $false
$script:runLog = $null
$script:runCode = $null
$script:runOffset = 0
$script:lastMap = ''
$script:lastOut = ''
$script:startTime = $null
$script:curStage = ''
$script:addons = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons'

# WinForms 未处理异常统一落盘，避免只弹系统框、拿不到出错行
[System.Windows.Forms.Application]::add_ThreadException({
  param($sender, $eventArgs)
  try {
    $errPath = Join-Path $ROOT 'reports\gui_last_error.txt'
    $ex = $eventArgs.Exception
    $msg = $ex.ToString()
    if ($ex.ScriptStackTrace) { $msg += "`r`n--- SCRIPT STACK ---`r`n" + $ex.ScriptStackTrace }
    if ($ex.ErrorRecord -and $ex.ErrorRecord.InvocationInfo) { $msg += "`r`n--- POSITION ---`r`n" + $ex.ErrorRecord.InvocationInfo.PositionMessage }
    Set-Content -LiteralPath $errPath -Value $msg -Encoding utf8
  } catch { }
})

# ---------------------------------------------------------------- 应用图标（首次自动生成）
function Ensure-Icon {
  if (Test-Path $ICON_FILE) { return }
  try {
    $bmp = New-Object System.Drawing.Bitmap 64, 64
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::FromArgb(32, 44, 58))
    $pts = @(
      (New-Object System.Drawing.PointF 4, 52),
      (New-Object System.Drawing.PointF 18, 30),
      (New-Object System.Drawing.PointF 30, 42),
      (New-Object System.Drawing.PointF 44, 18),
      (New-Object System.Drawing.PointF 60, 44),
      (New-Object System.Drawing.PointF 60, 60),
      (New-Object System.Drawing.PointF 4, 60)
    )
    $g.FillPolygon((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(104, 168, 96))), $pts)
    $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(70, 255, 255, 255)), ([float]1)
    for ($i = 1; $i -lt 4; $i++) {
      $g.DrawLine($pen, 0, ($i * 16), 64, ($i * 16))
      $g.DrawLine($pen, ($i * 16), 0, ($i * 16), 64)
    }
    $pen.Dispose()
    $g.FillEllipse((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 240, 80, 60))), 40, 8, 12, 12)
    $g.Dispose()
    $ico = [System.Drawing.Icon]::FromHandle($bmp.GetHicon())
    $fs = [System.IO.File]::Create($ICON_FILE)
    $ico.Save($fs)
    $fs.Close()
    $bmp.Dispose()
  } catch { }
}
Ensure-Icon

# ---------------------------------------------------------------- 设置持久化
function Load-State {
  if (-not (Test-Path $STATE_FILE)) { return $null }
  try { return Get-Content $STATE_FILE -Raw -Encoding utf8 | ConvertFrom-Json } catch { return $null }
}
$st = Load-State

$C_BG = [System.Drawing.Color]::FromArgb(244, 246, 249)
$C_CARD = [System.Drawing.Color]::White
$C_ACCENT = [System.Drawing.Color]::FromArgb(38, 92, 140)
$C_TEXT = [System.Drawing.Color]::FromArgb(38, 44, 52)
$C_DIM = [System.Drawing.Color]::FromArgb(120, 128, 138)
$C_OK = [System.Drawing.Color]::FromArgb(40, 150, 90)

$form = New-Object System.Windows.Forms.Form
$form.Text = "现实坐标 → 求生之路2 地图生成器  $($script:AppVersion)"
$form.Size = New-Object System.Drawing.Size(940, 900)
$form.MinimumSize = New-Object System.Drawing.Size(880, 720)
$form.StartPosition = 'CenterScreen'
$form.BackColor = $C_BG
$form.Font = New-Object System.Drawing.Font('Microsoft YaHei', 9)
if (Test-Path $ICON_FILE) { try { $form.Icon = New-Object System.Drawing.Icon($ICON_FILE) } catch { } }

function Save-State {
  try {
    $o = [ordered]@{
      lat = $txtLat.Text; lon = $txtLon.Text; radius = [int]$numRadius.Value; name = $txtName.Text
      maptype = if ($script:mapType) { [string]$script:mapType } else { [string]$cmbMapType.SelectedItem }
      roads = [bool]$chkRoads.Checked; greens = [bool]$chkGreens.Checked; water = [bool]$chkWater.Checked
      trees = [bool]$chkTrees.Checked; lamps = [bool]$chkLamps.Checked; genmat = [bool]$chkGenMat.Checked
      terrain = [bool]$chkTerrain.Checked; cell = [int]$numCell.Value; route = [bool]$chkRoute.Checked
      compile = [bool]$chkCompile.Checked; package = [bool]$chkPackage.Checked; install = [bool]$chkInstall.Checked
      nav = $(if ($null -ne $chkNav) { [bool]$chkNav.Checked } else { $false })
      texsize = [string]$cmbTexSize.SelectedItem; outdir = $txtOutDir.Text
      weather = [string]$cmbWeather.SelectedItem; tod = [string]$cmbTime.SelectedItem
    }
    ($o | ConvertTo-Json) | Set-Content -LiteralPath $STATE_FILE -Encoding utf8
  } catch { }
}

# 顶部品牌栏
$hdr = New-Object System.Windows.Forms.Panel
$hdr.Dock = 'Top'; $hdr.Height = 62; $hdr.BackColor = $C_ACCENT
$lblTitle = New-Object System.Windows.Forms.Label
$lblTitle.Text = '现实坐标 → 求生之路 2 地图生成器'
$lblTitle.Font = New-Object System.Drawing.Font('Microsoft YaHei', 15, [System.Drawing.FontStyle]::Bold)
$lblTitle.ForeColor = [System.Drawing.Color]::White
$lblTitle.AutoSize = $true
$lblTitle.Location = New-Object System.Drawing.Point(18, 8)
$lblSub = New-Object System.Windows.Forms.Label
$lblSub.Text = "OpenStreetMap 街区 + 真实高程地形 + 自动贴图  ·  $($script:AppVersion) · 本地工作版  ·  $($script:AppBuild)"
$lblSub.ForeColor = [System.Drawing.Color]::FromArgb(200, 220, 240)
$lblSub.AutoSize = $true
$lblSub.Location = New-Object System.Drawing.Point(20, 36)
$hdr.Controls.AddRange(@($lblTitle, $lblSub))
$form.Controls.Add($hdr)

# 底部状态栏
$status = New-Object System.Windows.Forms.Panel
$status.Dock = 'Bottom'; $status.Height = 26; $status.BackColor = [System.Drawing.Color]::FromArgb(228, 232, 238)
$lblStatus = New-Object System.Windows.Forms.Label
$lblStatus.Text = "$($script:AppVersion) · $($script:AppBuild) · 就绪"
$lblStatus.Dock = 'Fill'
$lblStatus.TextAlign = 'MiddleLeft'
$lblStatus.Padding = New-Object System.Windows.Forms.Padding(10, 0, 0, 0)
$lblStatus.ForeColor = $C_TEXT
$status.Controls.Add($lblStatus)
$form.Controls.Add($status)

function Card($title, $x, $y, $w, $h) {
  $box = New-Object System.Windows.Forms.GroupBox
  $box.Text = "  $title"
  $box.Location = New-Object System.Drawing.Point($x, $y)
  $box.Size = New-Object System.Drawing.Size($w, $h)
  $box.BackColor = $C_CARD
  $box.ForeColor = $C_TEXT
  return $box
}
function Lbl($text, $x, $y, $w = 70) {
  $l = New-Object System.Windows.Forms.Label
  $l.Text = $text; $l.Location = New-Object System.Drawing.Point($x, $y)
  $l.Size = New-Object System.Drawing.Size($w, 20); $l.ForeColor = $C_TEXT
  return $l
}
function Txt($text, $x, $y, $w) {
  $t = New-Object System.Windows.Forms.TextBox
  $t.Text = $text; $t.Location = New-Object System.Drawing.Point($x, $y)
  $t.Size = New-Object System.Drawing.Size($w, 24); $t.BorderStyle = 'FixedSingle'
  return $t
}
function Chk($text, $x, $y, $w, $checked = $true) {
  $c = New-Object System.Windows.Forms.CheckBox
  $c.Text = $text; $c.Location = New-Object System.Drawing.Point($x, $y)
  $c.Size = New-Object System.Drawing.Size($w, 22); $c.Checked = $checked; $c.ForeColor = $C_TEXT
  return $c
}

$LEFT_W = 330
$cardArea = Card '① 区域与地图类型' 12 74 $LEFT_W 176
$cardArea.Controls.Add((Lbl '纬度' 14 26 40))
$txtLat = Txt $(if ($st.lat) { $st.lat } else { '22.8170' }) 56 24 110
$cardArea.Controls.Add($txtLat)
$cardArea.Controls.Add((Lbl '经度' 178 26 40))
$txtLon = Txt $(if ($st.lon) { $st.lon } else { '108.3665' }) 220 24 96
$cardArea.Controls.Add($txtLon)
$cardArea.Controls.Add((Lbl '半径/米' 14 58 60))
$numRadius = New-Object System.Windows.Forms.NumericUpDown
$numRadius.Minimum = 20; $numRadius.Maximum = 600
$numRadius.Value = if ($st.radius) { [int]$st.radius } else { 260 }
$numRadius.Increment = 10
$numRadius.Location = New-Object System.Drawing.Point(78, 56); $numRadius.Size = New-Object System.Drawing.Size(80, 24)
$cardArea.Controls.Add($numRadius)
$cardArea.Controls.Add((Lbl '格/米' 178 58 44))
$numCell = New-Object System.Windows.Forms.NumericUpDown
$numCell.Minimum = 8; $numCell.Maximum = 64
$numCell.Value = if ($st.cell) { [int]$st.cell } else { 16 }
$numCell.Increment = 4
$numCell.Location = New-Object System.Drawing.Point(224, 56); $numCell.Size = New-Object System.Drawing.Size(60, 24)
$cardArea.Controls.Add($numCell)
$cardArea.Controls.Add((Lbl '地图名' 14 90 60))
$txtName = Txt $(if ($st.name) { $st.name } else { 'nanning_city' }) 78 88 206
$cardArea.Controls.Add($txtName)

# 地图类型：R356 起七类生成风格（原五类 + 邮轮 / 天空岛），不列成品图
$cardArea.Controls.Add((Lbl '地图类型' 352 26 68))
$cmbMapType = New-Object System.Windows.Forms.ComboBox
$cmbMapType.DropDownStyle = 'DropDownList'
[void]$cmbMapType.Items.AddRange(@('海岛', '麦田', '迷宫', '高楼', '地铁', '邮轮', '天空岛'))
$cmbMapType.SelectedItem = if ($st.maptype -and $st.maptype -ne '城市') { [string]$st.maptype } else { '高楼' }
if (-not $cmbMapType.SelectedItem) { $cmbMapType.SelectedIndex = 3 }
$cmbMapType.Location = New-Object System.Drawing.Point(420, 24)
$cmbMapType.Size = New-Object System.Drawing.Size(190, 24)
$cardArea.Controls.Add($cmbMapType)
$cardArea.Controls.Add((Lbl '海岛 / 麦田 / 迷宫 / 高楼 / 地铁 / 邮轮 / 天空岛' 352 58 380))

$hint = Lbl '提示：半径决定范围，最大边长自动限制 520 m' 14 118 300
$hint.ForeColor = $C_DIM
$cardArea.Controls.Add($hint)
$form.Controls.Add($cardArea)

$cardLayer = Card '② 包含图层' 12 258 $LEFT_W 132
$chkRoads = Chk '道路' 14 24 66 $(if ($null -ne $st.roads) { [bool]$st.roads } else { $true })
$chkGreens = Chk '绿地' 84 24 66 $(if ($null -ne $st.greens) { [bool]$st.greens } else { $true })
$chkWater = Chk '水面' 154 24 66 $(if ($null -ne $st.water) { [bool]$st.water } else { $true })
$chkTrees = Chk '树木' 224 24 66 $(if ($null -ne $st.trees) { [bool]$st.trees } else { $true })
$chkLamps = Chk '路灯' 14 50 66 $(if ($null -ne $st.lamps) { [bool]$st.lamps } else { $true })
$chkTerrain = Chk '真实地形(DEM)' 84 50 130 $(if ($null -ne $st.terrain) { [bool]$st.terrain } else { $true })
$chkGenMat = Chk '程序化贴图' 14 76 110 $(if ($null -ne $st.genmat) { [bool]$st.genmat } else { $true })
$chkRoute = Chk '路线式(非矩形)' 14 100 130 $(if ($null -ne $st.route) { [bool]$st.route } else { $true })
$cardLayer.Controls.AddRange(@($chkRoads, $chkGreens, $chkWater, $chkTrees, $chkLamps, $chkTerrain, $chkGenMat, $chkRoute))
# 贴图尺寸（放图层卡里，输出卡腾出位置给天气/时段）
$cardLayer.Controls.Add((Lbl '贴图尺寸' 150 100 62))
$cmbTexSize = New-Object System.Windows.Forms.ComboBox
$cmbTexSize.DropDownStyle = 'DropDownList'
[void]$cmbTexSize.Items.AddRange(@('128', '256', '512'))
$cmbTexSize.SelectedItem = if ($st.texsize) { [string]$st.texsize } else { '256' }
if (-not $cmbTexSize.SelectedItem) { $cmbTexSize.SelectedIndex = 1 }
$cmbTexSize.Location = New-Object System.Drawing.Point(216, 98); $cmbTexSize.Size = New-Object System.Drawing.Size(70, 24)
$cardLayer.Controls.Add($cmbTexSize)
$form.Controls.Add($cardLayer)

$cardOut = Card '③ 输出' 12 398 $LEFT_W 152
$chkCompile = Chk '编译 BSP' 14 24 96 $(if ($null -ne $st.compile) { [bool]$st.compile } else { $true })
$chkPackage = Chk '打包 addon(.vpk)' 110 24 130 $(if ($null -ne $st.package) { [bool]$st.package } else { $true })
$chkInstall = Chk '装进游戏 addons' 14 50 130 $(if ($null -ne $st.install) { [bool]$st.install } else { $true })
$cardOut.Controls.AddRange(@($chkCompile, $chkPackage, $chkInstall))
# 注意：$cardOut 在 1035 行被 Visible=$false 整卡隐藏（旧布局已退场），
# 「生成 NAV」开关不能加在这里，否则用户永远看不到。它建在下面的 $settingsCard 里。

# 时段 / 天气（自动 = 按概率抽签：90% 晴或阴 / 9% 小雨 / 0.9% 雷暴大雨 / 0.1% 雪）
$cardOut.Controls.Add((Lbl '时段' 14 76 34))
$cmbTime = New-Object System.Windows.Forms.ComboBox
$cmbTime.DropDownStyle = 'DropDownList'
[void]$cmbTime.Items.AddRange(@('自动', '白天', '黄昏', '夜晚', '清晨'))
$cmbTime.SelectedItem = if ($st.tod) { [string]$st.tod } else { '自动' }
if (-not $cmbTime.SelectedItem) { $cmbTime.SelectedIndex = 0 }
$cmbTime.Location = New-Object System.Drawing.Point(52, 74); $cmbTime.Size = New-Object System.Drawing.Size(80, 24)
$cardOut.Controls.Add($cmbTime)

$cardOut.Controls.Add((Lbl '天气' 150 76 34))
$cmbWeather = New-Object System.Windows.Forms.ComboBox
$cmbWeather.DropDownStyle = 'DropDownList'
[void]$cmbWeather.Items.AddRange(@('自动', '晴天', '阴天', '小雨', '雷暴大雨', '雪天'))
$cmbWeather.SelectedItem = if ($st.weather) { [string]$st.weather } else { '自动' }
if (-not $cmbWeather.SelectedItem) { $cmbWeather.SelectedIndex = 0 }
$cmbWeather.Location = New-Object System.Drawing.Point(188, 74); $cmbWeather.Size = New-Object System.Drawing.Size(128, 24)
$cardOut.Controls.Add($cmbWeather)

# —— 输出目录（可改，并把最终绝对路径显示出来）——
# 安全兜底：历史状态即使被旧版写进了 L4D2_Archive 归档目录，也强制回到当前工作区 maps。
$initialOutDir = if ($st.outdir) { [string]$st.outdir } else { Join-Path $ROOT 'maps' }
if ($initialOutDir -match '(?i)^D:\\L4D2_Archive(\\|$)') { $initialOutDir = Join-Path $ROOT 'maps' }
$cardOut.Controls.Add((Lbl '输出目录' 14 104 58))
$txtOutDir = Txt $initialOutDir 76 102 180
$cardOut.Controls.Add($txtOutDir)
$btnOutDir = New-Object System.Windows.Forms.Button
$btnOutDir.Text = '…'
$btnOutDir.Location = New-Object System.Drawing.Point(264, 100)
$btnOutDir.Size = New-Object System.Drawing.Size(44, 28)
$btnOutDir.FlatStyle = 'Flat'
$cardOut.Controls.Add($btnOutDir)

$lblOutPath = Lbl '' 14 128 306
$lblOutPath.ForeColor = $C_DIM
$cardOut.Controls.Add($lblOutPath)

# 解析输出目录：支持相对路径（相对工作区）、环境变量，最后转成绝对路径
function Get-OutDir {
  $raw = $txtOutDir.Text.Trim()
  if (-not $raw) { $raw = Join-Path $ROOT 'maps' }
  $raw = [Environment]::ExpandEnvironmentVariables($raw)
  try {
    if ([System.IO.Path]::IsPathRooted($raw)) { return [System.IO.Path]::GetFullPath($raw) }
    return [System.IO.Path]::GetFullPath((Join-Path $ROOT $raw))
  } catch { return $raw }
}
function Update-OutLabel {
  $d = Get-OutDir
  $n = $txtName.Text.Trim(); if (-not $n) { $n = '<地图名>' }
  $lblOutPath.Text = "→ " + (Join-Path $d ($n + '.vmf'))
}
$btnOutDir.Add_Click({
  $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
  $dlg.Description = '选择地图输出目录（VMF / BSP / 预览图都会写到这里）'
  $dlg.SelectedPath = Get-OutDir
  $dlg.ShowNewFolderButton = $true
  if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
    $txtOutDir.Text = $dlg.SelectedPath
    Update-OutLabel
    Log "输出目录已改为：$($dlg.SelectedPath)"
  }
})
$txtOutDir.Add_TextChanged({ Update-OutLabel })
$txtName.Add_TextChanged({ Update-OutLabel })
Update-OutLabel

$form.Controls.Add($cardOut)

$btnGen = New-Object System.Windows.Forms.Button
$btnGen.Text = '▶  生成三关战役'
$btnGen.Location = New-Object System.Drawing.Point(12, 560)
$btnGen.Size = New-Object System.Drawing.Size(330, 44)
$btnGen.BackColor = $C_ACCENT
$btnGen.ForeColor = [System.Drawing.Color]::White
$btnGen.FlatStyle = 'Flat'
$btnGen.FlatAppearance.BorderSize = 0
$btnGen.Font = New-Object System.Drawing.Font('Microsoft YaHei', 11, [System.Drawing.FontStyle]::Bold)
$form.Controls.Add($btnGen)

$btnGenTex = New-Object System.Windows.Forms.Button
$btnGenTex.Text = '生成/更新贴图'
$btnGenTex.Location = New-Object System.Drawing.Point(12, 610)
$btnGenTex.Size = New-Object System.Drawing.Size(160, 32)
$btnGenTex.FlatStyle = 'Flat'
$form.Controls.Add($btnGenTex)

$btnPreview = New-Object System.Windows.Forms.Button
$btnPreview.Text = '查看预览'
$btnPreview.Location = New-Object System.Drawing.Point(182, 610)
$btnPreview.Size = New-Object System.Drawing.Size(160, 32)
$btnPreview.FlatStyle = 'Flat'
$form.Controls.Add($btnPreview)

$btnFolder = New-Object System.Windows.Forms.Button
$btnFolder.Text = '打开输出目录'
$btnFolder.Location = New-Object System.Drawing.Point(12, 648)
$btnFolder.Size = New-Object System.Drawing.Size(160, 32)
$btnFolder.FlatStyle = 'Flat'
$form.Controls.Add($btnFolder)

$btnAddon = New-Object System.Windows.Forms.Button
$btnAddon.Text = '打开 addons 目录'
$btnAddon.Location = New-Object System.Drawing.Point(182, 648)
$btnAddon.Size = New-Object System.Drawing.Size(160, 32)
$btnAddon.FlatStyle = 'Flat'
$form.Controls.Add($btnAddon)

$btnOpenHammer = New-Object System.Windows.Forms.Button
$btnOpenHammer.Text = '用 Hammer++ 打开 VMF'
$btnOpenHammer.Location = New-Object System.Drawing.Point(12, 686)
$btnOpenHammer.Size = New-Object System.Drawing.Size(160, 32)
$btnOpenHammer.FlatStyle = 'Flat'
$btnOpenHammer.BackColor = [System.Drawing.Color]::FromArgb(205, 232, 205)
$form.Controls.Add($btnOpenHammer)

$btnInstallMats = New-Object System.Windows.Forms.Button
$btnInstallMats.Text = '装材质到游戏'
$btnInstallMats.Location = New-Object System.Drawing.Point(182, 686)
$btnInstallMats.Size = New-Object System.Drawing.Size(160, 32)
$btnInstallMats.FlatStyle = 'Flat'
$form.Controls.Add($btnInstallMats)

$txtMatKey = Txt 'concrete floor' 12 698 200
$form.Controls.Add($txtMatKey)
$btnFindMat = New-Object System.Windows.Forms.Button
$btnFindMat.Text = '查材质'
$btnFindMat.Location = New-Object System.Drawing.Point(220, 696)
$btnFindMat.Size = New-Object System.Drawing.Size(76, 26)
$btnFindMat.FlatStyle = 'Flat'
$form.Controls.Add($btnFindMat)

# 15 图地图库：给成品战役一个可见入口，不再只剩“按坐标生成”和“海岛战役”。
# 数据直接读当前 maps 目录，不读归档副本；缺失的图会标红，避免“看起来有、实际没有”。
function Get-MapLibraryRows {
  $groups = @(
    @{ Campaign = '海岛'; Maps = @('island_c1', 'island_c2', 'island_c3') },
    @{ Campaign = '麦田'; Maps = @('wheat_c1', 'wheat_c2', 'wheat_c3') },
    @{ Campaign = '移动迷宫'; Maps = @('maze_alone', 'maze_c2', 'maze_c3') },
    @{ Campaign = '地铁'; Maps = @('metro_c1', 'metro_c2', 'metro_c3') },
    @{ Campaign = '高楼'; Maps = @('skyscraper_c1', 'skyscraper_c2', 'skyscraper_c3') }
  )
  foreach ($g in $groups) {
    foreach ($m in $g.Maps) {
      # 迷宫两关历史落在 maps 根目录，其余大多在 maps\campaign；两处都查。
      $candidates = @(
        (Join-Path $ROOT "maps\campaign\$m.bsp"),
        (Join-Path $ROOT "maps\$m.bsp")
      )
      $bsp = $null
      foreach ($p in $candidates) {
        if (Test-Path -LiteralPath $p) { $bsp = Get-Item -LiteralPath $p; break }
      }
      $path = $candidates[0]
      $bytes = 0
      $modified = '—'
      $exists = $false
      $status = '缺失'
      if ($bsp) {
        $path = $bsp.FullName
        $bytes = [int64]$bsp.Length
        $modified = $bsp.LastWriteTime.ToString('yyyy-MM-dd HH:mm')
        $exists = $true
        $status = 'BSP 完成'
      }
      [pscustomobject]@{
        Campaign = $g.Campaign
        Map = $m
        Path = $path
        Exists = $exists
        Bytes = $bytes
        Modified = $modified
        Status = $status
      }
    }
  }
}

function Open-SelectedMapFolder {
  if ($script:mapLibList.SelectedItems.Count -eq 0) { return }
  $p = [string]$script:mapLibList.SelectedItems[0].Tag
  if (Test-Path -LiteralPath $p) {
    Start-Process explorer.exe -ArgumentList "/select,`"$p`""
  } else {
    Start-Process explorer.exe -ArgumentList "/select,`"$ROOT\maps`""
  }
}

function Show-MapLibrary {
  $rows = @(Get-MapLibraryRows)
  $okCount = @($rows | Where-Object { $_.Exists }).Count

  $lib = New-Object System.Windows.Forms.Form
  $lib.Text = "15 图地图库  ·  $($script:AppVersion)"
  $lib.ClientSize = New-Object System.Drawing.Size(900, 660)
  $lib.StartPosition = 'CenterParent'
  $lib.FormBorderStyle = 'FixedDialog'
  $lib.MaximizeBox = $false
  $lib.MinimizeBox = $false
  $lib.ShowInTaskbar = $false
  $lib.BackColor = $C_BG
  $lib.Font = New-Object System.Drawing.Font('Microsoft YaHei', 9)
  if (Test-Path $ICON_FILE) { try { $lib.Icon = New-Object System.Drawing.Icon($ICON_FILE) } catch { } }

  $top = New-Object System.Windows.Forms.Label
  $top.Text = "全图覆盖 $okCount/15  ·  战役 5 组  ·  数据源：当前 maps 目录  ·  $($script:AppVersion) / $($script:AppBuild)"
  $top.Location = New-Object System.Drawing.Point(14, 12)
  $top.Size = New-Object System.Drawing.Size(870, 24)
  $top.ForeColor = $C_TEXT
  $lib.Controls.Add($top)

  $list = New-Object System.Windows.Forms.ListView
  $list.View = 'Details'
  $list.FullRowSelect = $true
  $list.GridLines = $true
  $list.HideSelection = $false
  $list.MultiSelect = $false
  $list.Location = New-Object System.Drawing.Point(14, 44)
  $list.Size = New-Object System.Drawing.Size(870, 428)
  $list.BorderStyle = 'FixedSingle'
  [void]$list.Columns.Add('战役', 100)
  [void]$list.Columns.Add('地图名', 170)
  [void]$list.Columns.Add('大小 MB', 90, [System.Windows.Forms.HorizontalAlignment]::Right)
  [void]$list.Columns.Add('修改时间', 150)
  [void]$list.Columns.Add('状态', 100)
  foreach ($r in $rows) {
    $item = New-Object System.Windows.Forms.ListViewItem($r.Campaign)
    [void]$item.SubItems.Add($r.Map)
    [void]$item.SubItems.Add(('{0:N2}' -f ($r.Bytes / 1MB)))
    [void]$item.SubItems.Add($r.Modified)
    [void]$item.SubItems.Add($r.Status)
    $item.Tag = $r.Path
    if (-not $r.Exists) { $item.ForeColor = [System.Drawing.Color]::FromArgb(180, 60, 60) }
    [void]$list.Items.Add($item)
  }
  $script:mapLibList = $list
  $lib.Controls.Add($list)

  $detail = New-Object System.Windows.Forms.Label
  $detail.Location = New-Object System.Drawing.Point(14, 482)
  $detail.Size = New-Object System.Drawing.Size(870, 78)
  $detail.ForeColor = $C_DIM
  $detail.Text = '选择一张图查看路径；双击可直接在资源管理器中定位 BSP。'
  $script:mapLibDetail = $detail
  $lib.Controls.Add($detail)

  $btnOpen = New-Object System.Windows.Forms.Button
  $btnOpen.Text = '打开所在目录'
  $btnOpen.Location = New-Object System.Drawing.Point(14, 580)
  $btnOpen.Size = New-Object System.Drawing.Size(180, 34)
  $btnOpen.FlatStyle = 'Flat'
  $lib.Controls.Add($btnOpen)

  $btnCopy = New-Object System.Windows.Forms.Button
  $btnCopy.Text = '复制 map 命令'
  $btnCopy.Location = New-Object System.Drawing.Point(204, 580)
  $btnCopy.Size = New-Object System.Drawing.Size(160, 34)
  $btnCopy.FlatStyle = 'Flat'
  $lib.Controls.Add($btnCopy)

  $btnClose = New-Object System.Windows.Forms.Button
  $btnClose.Text = '关闭'
  $btnClose.Location = New-Object System.Drawing.Point(764, 580)
  $btnClose.Size = New-Object System.Drawing.Size(120, 34)
  $btnClose.FlatStyle = 'Flat'
  $lib.Controls.Add($btnClose)

  $list.Add_SelectedIndexChanged({
    if ($script:mapLibList.SelectedItems.Count -gt 0) {
      $it = $script:mapLibList.SelectedItems[0]
      $script:mapLibDetail.Text = ("地图：$($it.SubItems[1].Text)  /  $($it.SubItems[0].Text)  /  $($it.SubItems[4].Text)`r`n" +
        "路径：$($it.Tag)`r`n" +
        "控制台：map $($it.SubItems[1].Text)")
    }
  })
  $list.Add_MouseDoubleClick({
    Open-SelectedMapFolder
  })
  $btnOpen.Add_Click({ Open-SelectedMapFolder })
  $btnCopy.Add_Click({
    if ($script:mapLibList.SelectedItems.Count -gt 0) {
      $mapName = $script:mapLibList.SelectedItems[0].SubItems[1].Text
      [System.Windows.Forms.Clipboard]::SetText("map $mapName")
      $btnCopy.Text = '已复制'
    }
  })
  $btnClose.Add_Click({ $lib.Close() })

  if ($list.Items.Count -gt 0) {
    $list.Items[0].Selected = $true
    $list.Select()
    $list.Items[0].Focused = $true
  }
  [void]$lib.ShowDialog($form)
  $lib.Dispose()
}

$btnLibrary = New-Object System.Windows.Forms.Button
$btnLibrary.Text = '15 图地图库'
$btnLibrary.Location = New-Object System.Drawing.Point(352, 798)
$btnLibrary.Size = New-Object System.Drawing.Size(276, 40)
$btnLibrary.BackColor = [System.Drawing.Color]::FromArgb(205, 232, 205)
$btnLibrary.FlatStyle = 'Flat'
$btnLibrary.Font = New-Object System.Drawing.Font('Microsoft YaHei', 10, [System.Drawing.FontStyle]::Bold)
$form.Controls.Add($btnLibrary)
$btnLibrary.Add_Click({ Show-MapLibrary })

# 海岛战役入口：直接跑三关批量生成，不再需要手动敲 build_campaign.ps1。
$btnIsland = New-Object System.Windows.Forms.Button
$btnIsland.Text = '生成海岛战役（3 关）'
$btnIsland.Location = New-Object System.Drawing.Point(636, 798)
$btnIsland.Size = New-Object System.Drawing.Size(276, 40)
$btnIsland.BackColor = [System.Drawing.Color]::FromArgb(205, 232, 205)
$btnIsland.FlatStyle = 'Flat'
$btnIsland.Font = New-Object System.Drawing.Font('Microsoft YaHei', 10, [System.Drawing.FontStyle]::Bold)
$form.Controls.Add($btnIsland)

# ---------------- 右侧：进度
$RX = 352
$RW = 560
$cardProg = Card '生成进度' $RX 74 $RW 250
$pg = New-Object System.Windows.Forms.ProgressBar
$pg.Location = New-Object System.Drawing.Point(16, 34)
$pg.Size = New-Object System.Drawing.Size((($RW - 36)), 26)
$pg.Style = 'Continuous'
$pg.Minimum = 0; $pg.Maximum = 100
$cardProg.Controls.Add($pg)

$lblPct = New-Object System.Windows.Forms.Label
$lblPct.Text = '—'
$lblPct.Font = New-Object System.Drawing.Font('Microsoft YaHei', 22, [System.Drawing.FontStyle]::Bold)
$lblPct.ForeColor = $C_ACCENT
$lblPct.AutoSize = $true
$lblPct.Location = New-Object System.Drawing.Point(16, 66)
$cardProg.Controls.Add($lblPct)

$lblStage = New-Object System.Windows.Forms.Label
$lblStage.Text = '等待开始'
$lblStage.Font = New-Object System.Drawing.Font('Microsoft YaHei', 10)
$lblStage.ForeColor = $C_TEXT
$lblStage.Location = New-Object System.Drawing.Point(110, 76)
$lblStage.Size = New-Object System.Drawing.Size((($RW - 140)), 22)
$cardProg.Controls.Add($lblStage)

$lblTime = New-Object System.Windows.Forms.Label
$lblTime.Text = ''
$lblTime.ForeColor = $C_DIM
$lblTime.AutoSize = $true
$lblTime.Location = New-Object System.Drawing.Point(110, 100)
$cardProg.Controls.Add($lblTime)

$lblStepsTitle = New-Object System.Windows.Forms.Label
$lblStepsTitle.Text = '步骤'
$lblStepsTitle.ForeColor = $C_DIM
$lblStepsTitle.AutoSize = $true
$lblStepsTitle.Location = New-Object System.Drawing.Point(16, 120)
$cardProg.Controls.Add($lblStepsTitle)

$lstSteps = New-Object System.Windows.Forms.ListBox
$lstSteps.Location = New-Object System.Drawing.Point(16, 140)
$lstSteps.Size = New-Object System.Drawing.Size((($RW - 36)), 96)
$lstSteps.BorderStyle = 'None'
$lstSteps.Font = New-Object System.Drawing.Font('Consolas', 9)
$lstSteps.ForeColor = $C_TEXT
$cardProg.Controls.Add($lstSteps)
$form.Controls.Add($cardProg)

$cardInfo = Card '说明' $RX 334 $RW 118
$txtInfo = New-Object System.Windows.Forms.Label
$txtInfo.Text = ("数据：OpenStreetMap（建筑/道路/绿地/水面/树/路灯）+ AWS Terrarium 高程`n" +
                 "地形：每格拆两块三角形楔形体，建筑/道路/树全部贴地；格/米 越小越精细`n" +
                 "产物：<地图名>.vmf（Hammer++ 打开）、.bsp、.vpk（addon，含材质）、.png（预览）")
$txtInfo.Location = New-Object System.Drawing.Point(14, 26)
$txtInfo.Size = New-Object System.Drawing.Size((($RW - 32)), 84)
$txtInfo.ForeColor = $C_TEXT
$cardInfo.Controls.Add($txtInfo)
$form.Controls.Add($cardInfo)

$cardLog = Card '运行日志' $RX 462 $RW 330
$txtLog = New-Object System.Windows.Forms.TextBox
$txtLog.Multiline = $true
$txtLog.ReadOnly = $true
$txtLog.ScrollBars = 'Both'
$txtLog.WordWrap = $false
$txtLog.BackColor = [System.Drawing.Color]::FromArgb(26, 30, 36)
$txtLog.ForeColor = [System.Drawing.Color]::Gainsboro
$txtLog.Font = New-Object System.Drawing.Font('Consolas', 9)
$txtLog.BorderStyle = 'None'
$txtLog.Location = New-Object System.Drawing.Point(12, 24)
$txtLog.Size = New-Object System.Drawing.Size((($RW - 24)), 294)
$txtLog.Anchor = 'Top,Left,Right,Bottom'
$cardLog.Controls.Add($txtLog)
$form.Controls.Add($cardLog)

# ---------------------------------------------------------------- 逻辑
function Log([string]$msg) {
  $txtLog.AppendText($msg + "`r`n")
  $txtLog.SelectionStart = $txtLog.TextLength
  $txtLog.ScrollToCaret()
}

# 启动完整性自检：主链缺任何一个文件，点「生成」只会在半路报错，
# 与其等用户点到按钮才发现，不如开窗就把缺件说清楚。
# 判断标准只有一条：少了它，图就出不来或进不了游戏。
function Test-GeneratorIntegrity {
  $items = @(
    @{ Path = 'tool\mapgen-gui.ps1';          Name = '界面主脚本' },
    @{ Path = 'tool\build_type_campaign.ps1'; Name = '三关构建器' },
    @{ Path = 'tool\coord2map.mjs';           Name = '地图生成核心' },
    @{ Path = 'tool\nav_generate_map.ps1';    Name = 'NAV 生成器' },
    @{ Path = 'tool\render-preview.ps1';      Name = '预览渲染' },
    @{ Path = 'VERSION.json';                 Name = '版本文件' }
  )
  $missing = @()
  foreach ($it in $items) {
    if (-not (Test-Path -LiteralPath (Join-Path $ROOT $it.Path))) { $missing += $it.Name }
  }
  return $missing
}
function Set-Busy([bool]$busy) {
  $script:running = $busy
  foreach ($b in @($btnGenTex, $btnGen, $btnPreview, $btnFolder, $btnAddon, $btnFindMat, $btnIsland)) { $b.Enabled = -not $busy }
  $btnGen.Text = if ($busy) { '生成中…' } else { '▶  生成三关战役' }
  $btnGen.BackColor = if ($busy) { $C_DIM } else { $C_ACCENT }
}

function Reset-Progress() {
  $pg.Value = 0
  $lblPct.Text = '0%'
  $lblStage.Text = '准备中…'
  $lblStage.ForeColor = $C_TEXT
  $lblTime.Text = ''
  $lstSteps.Items.Clear()
  $script:startTime = Get-Date
  $script:curStage = ''
}

function Update-Progress([int]$pct, [string]$stage) {
  if ($pct -lt 0) { $pct = 0 }
  if ($pct -gt 100) { $pct = 100 }
  $pg.Value = $pct
  $lblPct.Text = "$pct%"
  $lblStage.Text = $stage
  if ($script:curStage -ne $stage) {
    if ($script:curStage) {
      $old = "▶ $($script:curStage)"
      $idxOld = $lstSteps.Items.IndexOf($old)
      if ($idxOld -ge 0) { $lstSteps.Items[$idxOld] = "✓ $($script:curStage)" }
    }
    $script:curStage = $stage
    $newItem = "▶ $stage"
    if (-not $lstSteps.Items.Contains($newItem)) { [void]$lstSteps.Items.Add($newItem) }
    $lstSteps.TopIndex = [Math]::Max(0, $lstSteps.Items.Count - 8)
  }
  if ($script:startTime -and $pct -ge 3 -and $pct -lt 100) {
    $el = (Get-Date) - $script:startTime
    $etaSec = [Math]::Round($el.TotalSeconds / ($pct / 100.0) - $el.TotalSeconds)
    $lblTime.Text = "已用 $([int]$el.TotalSeconds) 秒 · 预计剩余 $([int][Math]::Max(0, $etaSec)) 秒"
  } elseif ($pct -ge 100 -and $script:startTime) {
    $el = (Get-Date) - $script:startTime
    $lblTime.Text = "总耗时 $([int]$el.TotalSeconds) 秒"
  }
}

function ReadNewLog() {
  if (-not $script:runLog) { return }
  try {
    if (-not (Test-Path $script:runLog)) { return }
    $all = [System.IO.File]::ReadAllText($script:runLog, [System.Text.Encoding]::UTF8)
    if ($all.Length -le $script:runOffset) { return }
    $chunk = $all.Substring($script:runOffset)
    $script:runOffset = $all.Length
    foreach ($line in ($chunk -split "`r?`n")) {
      if ($line -like '##PROG|*') {
        $parts = $line.Split('|')
        if ($parts.Count -ge 3) {
          $pct = 0
          if ([int]::TryParse($parts[1], [ref]$pct)) {
            $stage = ($parts[2..($parts.Count - 1)] -join '|').Trim()
            if ($stage) { Update-Progress $pct $stage }
          }
        }
      } elseif ($line.Trim()) {
        $txtLog.AppendText($line + "`r`n")
      }
    }
    $txtLog.SelectionStart = $txtLog.TextLength
    $txtLog.ScrollToCaret()
  } catch { }
}

function Start-Tool([string]$label, [string]$exe, [string]$argLine) {
  if ($script:running) { Log '[!] 有任务在运行，请等它结束。'; return }
  Set-Busy $true
  Reset-Progress
  Log ''
  Log ('-' * 70)
  Log "▶ $label"
  Log "  $exe $argLine"

  $stamp = [guid]::NewGuid().ToString('N').Substring(0, 8)
  $script:runLog = Join-Path $env:TEMP "mapgen-$stamp.log"
  $script:runCode = Join-Path $env:TEMP "mapgen-$stamp.code"
  $script:runOffset = 0
  Remove-Item $script:runLog -Force -ErrorAction SilentlyContinue
  Remove-Item $script:runCode -Force -ErrorAction SilentlyContinue
  # cmd.exe 必须用 /d /s /c 并把整条命令再包一层引号，否则带引号的 node 命令会被吞掉，日志和退出码都不会写出来
  $inner = "`"$exe`" $argLine > `"$($script:runLog)`" 2>&1 & echo %ERRORLEVEL% > `"$($script:runCode)`""
  Start-Process -FilePath 'cmd.exe' -ArgumentList @('/d', '/s', '/c', "`"$inner`"") -WindowStyle Hidden
}

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 120
$timer.Add_Tick({
  if (-not $script:running) { return }
  ReadNewLog
  if ($script:runCode -and (Test-Path $script:runCode)) {
    Start-Sleep -Milliseconds 80
    ReadNewLog
    $code = 0
    try { $code = [int](([System.IO.File]::ReadAllText($script:runCode)).Trim()) } catch { $code = -1 }
    Remove-Item $script:runCode -Force -ErrorAction SilentlyContinue
    $script:runCode = $null
    Set-Busy $false
    if ($code -eq 0) {
      Update-Progress 100 '完成'
      $lblStage.ForeColor = $C_OK
      $lblStatus.Text = '✅ 完成'
      Log '✅ 完成'
      if ($script:lastMap) {
        $od = if ($script:lastOut) { $script:lastOut } else { Get-OutDir }
        $json = Join-Path $od ($script:lastMap + ".json")
        $png = Join-Path $od ($script:lastMap + ".png")
        $script:lastVmf = Join-Path $od ($script:lastMap + ".vmf")
        Log "📄 地图位置：$($script:lastVmf)"
        $lblStatus.Text = "✅ 完成 — $($script:lastVmf)"
        if (Test-Path $json) {
          try {
            Start-Process -FilePath 'pwsh' -ArgumentList @('-NoProfile', '-File', 'tool\render-preview.ps1', '-Json', $json, '-Out', $png) -WindowStyle Hidden -Wait
            Log "预览已更新：$png"
            Update-MapPreview
          } catch { }
        }
        $script:lastMap = ''
      }
    } else {
      $lblStage.Text = "失败（退出码 $code）"
      $lblStage.ForeColor = [System.Drawing.Color]::Firebrick
      $lblStatus.Text = "❌ 失败（退出码 $code）"
      Log "❌ 失败（退出码 $code），请看上面的日志"
    }
  }
})
$timer.Start()

$btnGen.Add_Click({
  # 主按钮统一走三关战役；单图逻辑保留在下方，仅作历史调试代码，不再从界面触发。
  $lat = $txtLat.Text.Trim()
  $lon = $txtLon.Text.Trim()
  if ($lat -notmatch '^-?\d+(\.\d+)?$' -or $lon -notmatch '^-?\d+(\.\d+)?$') {
    [void][System.Windows.Forms.MessageBox]::Show('经纬度格式不对：要十进制度，例如 22.8170 / 108.3665', '输入有误')
    return
  }
  $latV = [double]$lat; $lonV = [double]$lon
  if ($latV -lt -90 -or $latV -gt 90 -or $lonV -lt -180 -or $lonV -gt 180) {
    [void][System.Windows.Forms.MessageBox]::Show("纬度必须在 -90 ~ 90，经度必须在 -180 ~ 180。`n你填的是 $lat / $lon", '坐标越界')
    return
  }
  $campaignName = $txtName.Text.Trim()
  if ($campaignName -notmatch '^[A-Za-z0-9_\-]+$') {
    [void][System.Windows.Forms.MessageBox]::Show('地图名只能用英文/数字/下划线，例如 nanning_city', '输入有误')
    return
  }
  # R356：七类齐全。邮轮 / 天空岛走独立生成器分支（build_type_campaign.ps1 内已接好）
  $campaignType = switch ([string]$script:mapType) {
    '海岛' { 'island' }
    '麦田' { 'wheat' }
    '迷宫' { 'maze' }
    '地铁' { 'metro' }
    '邮轮' { 'cruise' }
    '天空岛' { 'skyisle' }
    default { 'highrise' }
  }
  $campaignOut = Get-OutDir
  # 战役半径交给构建器按类型取安全水位，不能沿用单图界面的 600m。
  #
  # NAV 依赖已编译的 BSP。而"编译 / 打包 / 安装"三个复选框属于已隐藏的旧卡片
  # （1035 行 cardOut.Visible=$false），用户看不见也改不了，其状态只是从
  # .gui-state.json 继承的历史值。所以勾了 NAV 时直接强制补 -Compile，
  # 不依赖那个不可见的勾选状态，否则会出现"勾了 NAV 却静默不生成"。
  # R287：编译不能依赖那个隐藏复选框。$chkCompile 位于已隐藏的旧卡片（1035 行
  # cardOut.Visible=$false），用户既看不见也改不了，值只从 .gui-state.json 继承
  # （实测为 false）。后果是点「生成三关战役」只出 VMF、不编译 BSP，图永远进不了
  # 游戏——这正是 R148 实测中 island/wheat/metro/maze 四类 BSP 合计为 0 的根因。
  # 生成器的定位就是产出可玩图，所以编译恒开；打包/安装有覆盖 addons 的风险，
  # 仍按各自状态决定，界面上也如实标注，不擅自替用户打开。
  $navWanted = [bool]$chkNav.Checked
  $compileWanted = $true

  $cmdLine = '-NoProfile -File "' + (Join-Path $ROOT 'tool\build_type_campaign.ps1') + '"' +
             ' -Type ' + $campaignType + ' -Name ' + $campaignName +
             ' -Center "' + $lat + ',' + $lon + '"' +
             ' -OutDir "' + $campaignOut + '" -Radius 0'
  if ($compileWanted) { $cmdLine += ' -Compile' }
  if ($chkPackage.Checked) { $cmdLine += ' -Package' }
  if ($chkInstall.Checked) { $cmdLine += ' -Install' }
  # R286：NAV 阶段。放在最后，让命令行读起来和实际执行顺序一致。
  if ($navWanted) { $cmdLine += ' -NavGenerate' }
  $script:lastMap = $campaignName + '_c1'
  $script:lastOut = $campaignOut
  Save-State
  Log "战役模式：$campaignType / $($campaignName)_c1 ~ _c3"
  Start-Tool '生成三关战役（3 关）' 'pwsh' $cmdLine
  return

  # 以下为旧的单图生成逻辑，保留备查；当前界面不再走这里。
  if ($false) {
  $name = $txtName.Text.Trim()
  if ($name -notmatch '^[A-Za-z0-9_\-]+$') {
    [void][System.Windows.Forms.MessageBox]::Show('地图名只能用英文/数字/下划线，例如 nanning_city', '输入有误')
    return
  }
  # 中文选项 → coord2map 的 id
  $wMap = @{ '自动' = 'auto'; '晴天' = 'clear'; '阴天' = 'overcast'; '小雨' = 'rain'; '雷暴大雨' = 'storm'; '雪天' = 'snow' }
  $tMap = @{ '自动' = 'auto'; '白天' = 'day'; '黄昏' = 'dusk'; '夜晚' = 'night'; '清晨' = 'predawn' }
  $wId = if ($wMap.ContainsKey([string]$cmbWeather.SelectedItem)) { $wMap[[string]$cmbWeather.SelectedItem] } else { 'auto' }
  $tId = if ($tMap.ContainsKey([string]$cmbTime.SelectedItem)) { $tMap[[string]$cmbTime.SelectedItem] } else { 'auto' }
  $script:lastMap = $name
  $script:lastOut = Get-OutDir
  $a = @("`"tool/coord2map.mjs`"", '--center', "$lat,$lon", '--radius', "$([int]$numRadius.Value)",
         '--name', $name, '--out-dir', "`"$($script:lastOut)`"",
         '--weather', $wId, '--time-of-day', $tId)

  # 五类地图类型映射；按历史要求：高楼、地铁并列，不再使用笼统的“城市”
  $mapType = [string]$script:mapType
  if (-not $mapType) { $mapType = '高楼' }
  switch ($mapType) {
    '海岛' {
      $a += @('--island', '--terrain-source', 'random', '--terrain-style', 'island')
    }
    '麦田' {
      $a += @('--farm', '--terrain-source', 'random', '--terrain-style', 'plain')
    }
    '迷宫' {
      $a += @('--maze')
    }
    '高楼' {
      $a += @('--no-osm', '--flat-ground', '--default-levels', '12', '--max-height', '120',
              '--zone-cap-scale', '3', '--force-levels', '--tree-density', '0.2',
              '--interior-ratio', '0.2')
    }
    '地铁' {
      $a += @('--metro', '--no-terrain', '--default-levels', '1')
    }
  }
  Log "地图类型：$mapType"

  if (-not $chkRoads.Checked) { $a += '--no-roads' }
  if (-not $chkGreens.Checked) { $a += '--no-greens' }
  if (-not $chkWater.Checked) { $a += '--no-water' }
  if (-not $chkTrees.Checked) { $a += '--no-trees' }
  if (-not $chkLamps.Checked) { $a += '--no-lamps' }
  if (-not $chkGenMat.Checked) { $a += '--no-gen-materials' }
  if ($chkRoute.Checked) { $a += '--route' }
  # 高楼自带 --flat-ground、地铁自带 --no-terrain；不能再被通用地形开关覆盖
  if ($mapType -ne '高楼' -and $mapType -ne '地铁') {
    if ($chkTerrain.Checked) { $a += '--terrain'; $a += '--terrain-cell'; $a += "$([int]$numCell.Value)" }
    else { $a += '--no-terrain' }
  }
  if ($chkCompile.Checked) { $a += '--compile' }
  if ($chkPackage.Checked) { $a += '--package' }
  if ($chkInstall.Checked) { $a += '--install-addon' }
  Save-State
  Start-Tool '生成地图' 'node' ($a -join ' ')
  }
})

$btnIsland.Add_Click({
  if ($script:running) { Log '[!] 有任务在运行，请等它结束。'; return }
  Save-State
  $script:lastMap = ''
  Start-Tool '生成海岛战役（3 关）' 'pwsh' '-NoProfile -File "tool/build_campaign.ps1" -Campaign island -Force'
})

$btnGenTex.Add_Click({
  Save-State
  Start-Tool '生成程序化贴图' 'node' ("`"tool/gen-textures.mjs`" --size $([string]$cmbTexSize.SelectedItem)")
})

$btnPreview.Add_Click({
  $png = Join-Path (Get-OutDir) ($txtName.Text.Trim() + ".png")
  if (Test-Path $png) { Start-Process $png }
  else { [void][System.Windows.Forms.MessageBox]::Show("还没有预览图：`n$png`n`n请先生成地图。", '提示') }
})

$btnFolder.Add_Click({ $d = Get-OutDir; if (Test-Path $d) { Start-Process $d } else { [void][System.Windows.Forms.MessageBox]::Show("目录不存在：`n$d", "提示") } })

$btnOpenHammer.Add_Click({
  $name = $txtName.Text.Trim()
  $vmf = Join-Path (Get-OutDir) ($name + ".vmf")
  if (-not (Test-Path $vmf)) {
    [void][System.Windows.Forms.MessageBox]::Show("还没有地图文件：`n$vmf`n`n请先生成地图（可取消 编译/打包 只出 VMF）。", '提示')
    return
  }
  $exe = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\hammerplusplus.exe'
  if (-not (Test-Path $exe)) {
    [void][System.Windows.Forms.MessageBox]::Show("没找到 Hammer++：`n$exe", '提示')
    return
  }
  try {
    Start-Process -FilePath $exe -ArgumentList "`"$vmf`""
    Log "已启动 Hammer++：$vmf"
  } catch {
    [void][System.Windows.Forms.MessageBox]::Show("启动失败：$($_.Exception.Message)", '错误')
  }
})

$btnInstallMats.Add_Click({
  $src = Join-Path $ROOT 'tool\generated\materials\coord2map'
  $dstRoot = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials'
  if (-not (Test-Path $src)) {
    [void][System.Windows.Forms.MessageBox]::Show("还没有生成贴图：`n$src`n`n请先点「生成/更新贴图」。", '提示')
    return
  }
  try {
    $dst = Join-Path $dstRoot 'coord2map'
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    Copy-Item (Join-Path $src '*') $dst -Force
    $n = (Get-ChildItem $dst -File).Count
    Log "已把 $n 个材质文件装进游戏：$dst"
    [void][System.Windows.Forms.MessageBox]::Show("已安装 $n 个材质文件到：`n$dst`n`n这样 Hammer++ 和游戏都能显示这些贴图。", '完成')
  } catch {
    [void][System.Windows.Forms.MessageBox]::Show("安装失败：$($_.Exception.Message)", '错误')
  }
})
$btnAddon.Add_Click({
  if (Test-Path $script:addons) { Start-Process explorer.exe $script:addons }
  else { [void][System.Windows.Forms.MessageBox]::Show("没找到：`n$($script:addons)", '提示') }
})
$btnFindMat.Add_Click({
  $kw = $txtMatKey.Text.Trim(); if (-not $kw) { $kw = 'concrete' }
  Start-Tool '查材质' 'node' ("`"tool/find-materials.mjs`" $kw")
})

$lblStatus.Text = "$($script:AppVersion) · 工作区：$ROOT    ·    游戏 addons：$($script:addons)"
Log '欢迎使用「现实坐标 → L4D2 地图生成器」'
Log "📁 输出目录：$(Get-OutDir)（可在「③ 输出」里改，会记住上次选择）"
Log '步骤：填经纬度 → 点「▶ 生成三关战役」→ 自动生成 c1/c2/c3 → 进游戏 map <地图名>_c1'
Log '说明：第一次可从「生成/更新贴图」开始（约 5 秒，生成 10 张中式材质）。'
Log ''

# ---------------------------------------------------------------- v3.8 暖白工作台 + 深绿类型栏
# 用户明确要求：地图类型选项放左边，从上到下五枚特殊按键；点哪一类，右侧就切到那一类的生成页。
# 这一版重点不是堆功能，而是把界面做干净：统一配色、去分组框、左栏紧凑、预览放大、信息不裁切。
$C_PAPER = [System.Drawing.Color]::FromArgb(243, 240, 232)
$C_DEEP = [System.Drawing.Color]::FromArgb(20, 33, 29)
$C_DEEP2 = [System.Drawing.Color]::FromArgb(27, 43, 37)
$C_INK = [System.Drawing.Color]::FromArgb(30, 36, 33)
$C_MUTED = [System.Drawing.Color]::FromArgb(118, 126, 120)
$C_LINE = [System.Drawing.Color]::FromArgb(222, 216, 203)
$C_CARD = [System.Drawing.Color]::White
$C_BRASS = [System.Drawing.Color]::FromArgb(176, 138, 62)

$form.Size = New-Object System.Drawing.Size(1200, 900)
$form.MinimumSize = New-Object System.Drawing.Size(1160, 840)
$form.BackColor = $C_PAPER

# 顶栏换成深绿工作台风格，不再用亮蓝色
$hdr.Height = 64
$hdr.BackColor = $C_DEEP
$lblTitle.Text = 'L4D2 地图生成器'
$lblTitle.Font = New-Object System.Drawing.Font('Microsoft YaHei', 16, [System.Drawing.FontStyle]::Bold)
$lblTitle.Location = New-Object System.Drawing.Point(20, 8)
$lblTitle.Size = New-Object System.Drawing.Size(260, 28)
$lblSub.Text = "现实坐标 → 求生之路 2  ·  OpenStreetMap / DEM / 自动贴图  ·  $($script:AppVersion)  ·  $($script:AppBuild)  ·  源码 $($script:SourceStamp)"
$lblSub.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8.5)
$lblSub.ForeColor = [System.Drawing.Color]::FromArgb(188, 205, 192)
$lblSub.Location = New-Object System.Drawing.Point(21, 37)
$lblSub.Size = New-Object System.Drawing.Size(900, 18)
$hdrLine = New-Object System.Windows.Forms.Panel
$hdrLine.Dock = 'Bottom'
$hdrLine.Height = 2
$hdrLine.BackColor = $C_BRASS
$hdr.Controls.Add($hdrLine)

$status.BackColor = [System.Drawing.Color]::FromArgb(233, 228, 216)
$lblStatus.ForeColor = $C_MUTED
$lblStatus.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)

# 旧卡片全部退场，下面用自定义面板重排
$cardInfo.Visible = $false
$cardLayer.Visible = $false
$cardOut.Visible = $false
$cardArea.Visible = $false
$cardProg.Visible = $false
$cardLog.Visible = $false

# 七类页面配置（R356：原五类 + 邮轮 / 天空岛）
$script:MapTypeConfigs = @(
  [pscustomobject]@{
    Id = '海岛'; Tag = '海岸与山脊'; HeroSub = '海岛地形 · 沉船湾 · 山脊 · 灯塔'
    Desc = '海岛地形铺满，保留海岸、山地和灯塔；不走城市平地。'
    Params = '--island · 海岛地形 · 随机海岸'
    Color = [System.Drawing.Color]::FromArgb(47, 125, 130)
  }
  [pscustomobject]@{
    Id = '麦田'; Tag = '连片麦浪'; HeroSub = '农田 · 农舍 · 谷仓 · 土路'
    Desc = '连片麦田向远处铺开，允许更大范围麦浪与农舍、谷仓细节。'
    Params = '--farm · 连片麦田 · 随机平地'
    Color = [System.Drawing.Color]::FromArgb(176, 128, 50)
  }
  [pscustomobject]@{
    Id = '迷宫'; Tag = '非方形迷宫'; HeroSub = '多材质 · 非方形 · 机关式路线'
    Desc = '迷宫不做纯方形；按历史要求扩种类、换材质，走位测试优先不瞬移。'
    Params = '--maze · 非方形 · 多材质'
    Color = [System.Drawing.Color]::FromArgb(110, 92, 142)
  }
  [pscustomobject]@{
    Id = '高楼'; Tag = '高层街区'; HeroSub = '街区入口 · 楼群核心 · 天台终局'
    Desc = '高层街区与街道峡谷；12 层起步、限高 120 m，楼顶可走。'
    Params = '12 层 · 限高 120m · 强制层高 · 平地'
    Color = [System.Drawing.Color]::FromArgb(49, 94, 125)
  }
  [pscustomobject]@{
    Id = '地铁'; Tag = '地下站厅'; HeroSub = '站厅 · 隧道 · 竖井 · 列车终局'
    Desc = '整图地下：站厅、隧道段和竖井；不生成地面街区。'
    Params = '--metro · 无地形 · 站厅/隧道'
    Color = [System.Drawing.Color]::FromArgb(75, 90, 99)
  }
  # R356 新增两类：邮轮与天空岛。二者都不吃「中心坐标 / 半径」，走独立生成器。
  [pscustomobject]@{
    Id = '邮轮'; Tag = '远洋客轮'; HeroSub = '船尾甲板 · 中段舱厅 · 船首舰桥'
    Desc = '封闭船壳 + 四层甲板整层铺满只留楼梯洞；三关沿船长串成一条动线，合计约 390 m。'
    Params = '--cruise · 三关 · 船壳封闭'
    Color = [System.Drawing.Color]::FromArgb(38, 82, 110)
  }
  [pscustomobject]@{
    Id = '天空岛'; Tag = '空中花园'; HeroSub = '外环台地 · 阶梯花园 · 空中神殿'
    Desc = '倒锥浮岛 + 三层巴比伦台地 + 水渠柱廊 + 开放神殿；岛下云海、远景浮岛。'
    Params = '--skyisle · 三关 · 云海'
    Color = [System.Drawing.Color]::FromArgb(86, 128, 92)
  }
)

# ---------- 左栏：深绿类型栏
$navPanel = New-Object System.Windows.Forms.Panel
$navPanel.Location = New-Object System.Drawing.Point(16, 78)
$navPanel.Size = New-Object System.Drawing.Size(268, 786)
$navPanel.BackColor = $C_DEEP
$form.Controls.Add($navPanel)

$navTitle = New-Object System.Windows.Forms.Label
$navTitle.Text = '地图类型'
$navTitle.Font = New-Object System.Drawing.Font('Microsoft YaHei', 19, [System.Drawing.FontStyle]::Bold)
$navTitle.ForeColor = [System.Drawing.Color]::FromArgb(241, 235, 222)
$navTitle.BackColor = [System.Drawing.Color]::Transparent
$navTitle.Location = New-Object System.Drawing.Point(18, 16)
$navTitle.Size = New-Object System.Drawing.Size(230, 32)
$navPanel.Controls.Add($navTitle)

$navSub = New-Object System.Windows.Forms.Label
$navSub.Text = '选一类，右侧整页切换'
$navSub.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8.5)
$navSub.ForeColor = [System.Drawing.Color]::FromArgb(166, 184, 173)
$navSub.BackColor = [System.Drawing.Color]::Transparent
$navSub.Location = New-Object System.Drawing.Point(19, 46)
$navSub.Size = New-Object System.Drawing.Size(228, 18)
$navPanel.Controls.Add($navSub)

# R356：类型卡高度改为参数（七类塞进同一块左栏，72 高会溢出）
function New-TypeKey($cfg, [int]$index, [int]$y, [int]$h = 72) {
  $p = New-Object System.Windows.Forms.Panel
  $p.Location = New-Object System.Drawing.Point(16, $y)
  $p.Size = New-Object System.Drawing.Size(236, $h)
  $p.BackColor = [System.Drawing.Color]::FromArgb(25, 39, 33)
  $p.Cursor = [System.Windows.Forms.Cursors]::Hand
  $p.Tag = $cfg.Id

  $bar = New-Object System.Windows.Forms.Panel
  $bar.Name = 'bar'
  $bar.Location = New-Object System.Drawing.Point(0, 0)
  $bar.Size = New-Object System.Drawing.Size(4, $h)
  $bar.BackColor = [System.Drawing.Color]::FromArgb(58, 76, 67)
  $bar.Tag = $cfg.Id
  $p.Controls.Add($bar)

  $num = New-Object System.Windows.Forms.Label
  $num.Name = 'num'
  $num.Text = ('{0:D2}' -f ($index + 1))
  $num.Font = New-Object System.Drawing.Font('Consolas', 8, [System.Drawing.FontStyle]::Bold)
  $num.ForeColor = [System.Drawing.Color]::FromArgb(132, 150, 139)
  $num.BackColor = [System.Drawing.Color]::Transparent
  $num.Location = New-Object System.Drawing.Point(14, 3)
  $num.Size = New-Object System.Drawing.Size(38, 14)
  $num.Tag = $cfg.Id
  $p.Controls.Add($num)

  $name = New-Object System.Windows.Forms.Label
  $name.Name = 'name'
  $name.Text = $cfg.Id
  $name.Font = New-Object System.Drawing.Font('Microsoft YaHei', 13, [System.Drawing.FontStyle]::Bold)
  $name.ForeColor = [System.Drawing.Color]::FromArgb(233, 227, 213)
  $name.BackColor = [System.Drawing.Color]::Transparent
  $name.Location = New-Object System.Drawing.Point(14, 17)
  $name.Size = New-Object System.Drawing.Size(150, 22)
  $name.Tag = $cfg.Id
  $p.Controls.Add($name)

  $sub = New-Object System.Windows.Forms.Label
  $sub.Name = 'sub'
  $sub.Text = $cfg.Tag
  $sub.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
  $sub.ForeColor = [System.Drawing.Color]::FromArgb(139, 154, 145)
  $sub.BackColor = [System.Drawing.Color]::Transparent
  $sub.Location = New-Object System.Drawing.Point(14, ($h - 20))
  $sub.Size = New-Object System.Drawing.Size(180, 16)
  $sub.Tag = $cfg.Id
  $p.Controls.Add($sub)

  $arrow = New-Object System.Windows.Forms.Label
  $arrow.Name = 'arrow'
  $arrow.Text = '›'
  $arrow.Font = New-Object System.Drawing.Font('Microsoft YaHei', 16, [System.Drawing.FontStyle]::Bold)
  $arrow.ForeColor = [System.Drawing.Color]::FromArgb(244, 238, 224)
  $arrow.BackColor = [System.Drawing.Color]::Transparent
  $arrow.TextAlign = 'MiddleRight'
  $arrow.Location = New-Object System.Drawing.Point(208, [int](($h - 28) / 2))
  $arrow.Size = New-Object System.Drawing.Size(18, 28)
  $arrow.Tag = $cfg.Id
  $arrow.Visible = $false
  $p.Controls.Add($arrow)

  $click = { Select-MapTypePage ([string]$this.Tag) }
  $p.Add_Click($click)
  foreach ($c in $p.Controls) { $c.Add_Click($click) }

  $hoverIn = {
    $keyPanel = if ($this.Parent -and $this.Parent.Tag) { $this.Parent } else { $this }
    if ($keyPanel -and $keyPanel.Tag -ne $script:mapType) {
      $keyPanel.BackColor = [System.Drawing.Color]::FromArgb(31, 48, 41)
    }
  }
  $hoverOut = {
    $keyPanel = if ($this.Parent -and $this.Parent.Tag) { $this.Parent } else { $this }
    if ($keyPanel -and $keyPanel.Tag -ne $script:mapType) {
      $keyPanel.BackColor = [System.Drawing.Color]::FromArgb(25, 39, 33)
    }
  }
  $p.Add_MouseEnter($hoverIn)
  foreach ($c in $p.Controls) { $c.Add_MouseEnter($hoverIn); $c.Add_MouseLeave($hoverOut) }
  $p.Add_MouseLeave($hoverOut)
  return $p
}

# R356：七张类型卡，卡高 60 / 间距 66，从 y=70 起；底部当前选择卡与流程说明整体下移
$script:typeButtons = @{}
$navY = 70
foreach ($cfg in $script:MapTypeConfigs) {
  $key = New-TypeKey $cfg ([array]::IndexOf($script:MapTypeConfigs, $cfg)) $navY 60
  $script:typeButtons[$cfg.Id] = $key
  $navPanel.Controls.Add($key)
  $navY += 66
}

# 左栏底部：当前选择和生成流程
$navCurrentCard = New-Object System.Windows.Forms.Panel
$navCurrentCard.Location = New-Object System.Drawing.Point(16, 538)
$navCurrentCard.Size = New-Object System.Drawing.Size(236, 90)
$navCurrentCard.BackColor = [System.Drawing.Color]::FromArgb(24, 38, 32)
$navPanel.Controls.Add($navCurrentCard)

$navCurrentHint = New-Object System.Windows.Forms.Label
$navCurrentHint.Text = '当前选择'
$navCurrentHint.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$navCurrentHint.ForeColor = [System.Drawing.Color]::FromArgb(132, 150, 139)
$navCurrentHint.BackColor = [System.Drawing.Color]::Transparent
$navCurrentHint.Location = New-Object System.Drawing.Point(14, 10)
$navCurrentHint.Size = New-Object System.Drawing.Size(208, 16)
$navCurrentCard.Controls.Add($navCurrentHint)

$navCurrent = New-Object System.Windows.Forms.Label
$navCurrent.Text = '高楼 · 高层街区'
$navCurrent.Font = New-Object System.Drawing.Font('Microsoft YaHei', 12, [System.Drawing.FontStyle]::Bold)
$navCurrent.ForeColor = [System.Drawing.Color]::FromArgb(241, 235, 222)
$navCurrent.BackColor = [System.Drawing.Color]::Transparent
$navCurrent.Location = New-Object System.Drawing.Point(14, 28)
$navCurrent.Size = New-Object System.Drawing.Size(208, 24)
$navCurrentCard.Controls.Add($navCurrent)

$navCurrentSub = New-Object System.Windows.Forms.Label
$navCurrentSub.Text = '右侧整页生成'
$navCurrentSub.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$navCurrentSub.ForeColor = [System.Drawing.Color]::FromArgb(139, 154, 145)
$navCurrentSub.BackColor = [System.Drawing.Color]::Transparent
$navCurrentSub.Location = New-Object System.Drawing.Point(14, 58)
$navCurrentSub.Size = New-Object System.Drawing.Size(208, 18)
$navCurrentCard.Controls.Add($navCurrentSub)

$flowTitle = New-Object System.Windows.Forms.Label
$flowTitle.Text = '生成流程'
$flowTitle.Font = New-Object System.Drawing.Font('Microsoft YaHei', 9, [System.Drawing.FontStyle]::Bold)
$flowTitle.ForeColor = [System.Drawing.Color]::FromArgb(176, 138, 62)
$flowTitle.BackColor = [System.Drawing.Color]::Transparent
$flowTitle.Location = New-Object System.Drawing.Point(17, 640)
$flowTitle.Size = New-Object System.Drawing.Size(220, 20)
$navPanel.Controls.Add($flowTitle)

$flowBody = New-Object System.Windows.Forms.Label
$flowBody.Text = "01  选地图类型`r`n02  填区域与天气`r`n03  点生成三关战役"
$flowBody.Font = New-Object System.Drawing.Font('Microsoft YaHei', 9)
$flowBody.ForeColor = [System.Drawing.Color]::FromArgb(156, 172, 162)
$flowBody.BackColor = [System.Drawing.Color]::Transparent
$flowBody.Location = New-Object System.Drawing.Point(18, 664)
$flowBody.Size = New-Object System.Drawing.Size(220, 70)
$navPanel.Controls.Add($flowBody)

# ---------- 右侧：页面头、预览、设置、进度、日志
$hero = New-Object System.Windows.Forms.Panel
$hero.Location = New-Object System.Drawing.Point(300, 78)
$hero.Size = New-Object System.Drawing.Size(880, 64)
$hero.BackColor = $C_CARD
$form.Controls.Add($hero)

$heroAccent = New-Object System.Windows.Forms.Panel
$heroAccent.Location = New-Object System.Drawing.Point(0, 0)
$heroAccent.Size = New-Object System.Drawing.Size(5, 64)
$heroAccent.BackColor = [System.Drawing.Color]::FromArgb(49, 94, 125)
$hero.Controls.Add($heroAccent)

$heroTitle = New-Object System.Windows.Forms.Label
$heroTitle.Text = '高楼 · 高层街区'
$heroTitle.Font = New-Object System.Drawing.Font('Microsoft YaHei', 17, [System.Drawing.FontStyle]::Bold)
$heroTitle.ForeColor = $C_INK
$heroTitle.BackColor = [System.Drawing.Color]::Transparent
$heroTitle.Location = New-Object System.Drawing.Point(20, 7)
$heroTitle.Size = New-Object System.Drawing.Size(650, 30)
$hero.Controls.Add($heroTitle)

$heroSub = New-Object System.Windows.Forms.Label
$heroSub.Text = '街区入口 · 楼群核心 · 天台终局'
$heroSub.Font = New-Object System.Drawing.Font('Microsoft YaHei', 9)
$heroSub.ForeColor = $C_MUTED
$heroSub.BackColor = [System.Drawing.Color]::Transparent
$heroSub.Location = New-Object System.Drawing.Point(21, 38)
$heroSub.Size = New-Object System.Drawing.Size(760, 18)
$hero.Controls.Add($heroSub)

$heroIndex = New-Object System.Windows.Forms.Label
$heroIndex.Text = 'MAP TYPE 04 / 07'
$heroIndex.Font = New-Object System.Drawing.Font('Consolas', 8)
$heroIndex.ForeColor = [System.Drawing.Color]::FromArgb(130, 139, 133)
$heroIndex.BackColor = [System.Drawing.Color]::Transparent
$heroIndex.TextAlign = 'MiddleRight'
$heroIndex.Location = New-Object System.Drawing.Point(700, 22)
$heroIndex.Size = New-Object System.Drawing.Size(160, 20)
$hero.Controls.Add($heroIndex)

# 预览卡
$previewPanel = New-Object System.Windows.Forms.Panel
$previewPanel.Location = New-Object System.Drawing.Point(300, 154)
$previewPanel.Size = New-Object System.Drawing.Size(360, 400)
$previewPanel.BackColor = $C_CARD
$form.Controls.Add($previewPanel)

$previewTitle = New-Object System.Windows.Forms.Label
$previewTitle.Text = '地图预览'
$previewTitle.Font = New-Object System.Drawing.Font('Microsoft YaHei', 12, [System.Drawing.FontStyle]::Bold)
$previewTitle.ForeColor = $C_INK
$previewTitle.BackColor = [System.Drawing.Color]::Transparent
$previewTitle.Location = New-Object System.Drawing.Point(16, 12)
$previewTitle.Size = New-Object System.Drawing.Size(220, 24)
$previewPanel.Controls.Add($previewTitle)

$previewSub = New-Object System.Windows.Forms.Label
$previewSub.Text = '主路线 · 起点 · 终点'
$previewSub.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$previewSub.ForeColor = $C_MUTED
$previewSub.BackColor = [System.Drawing.Color]::Transparent
$previewSub.TextAlign = 'MiddleRight'
$previewSub.Location = New-Object System.Drawing.Point(190, 15)
$previewSub.Size = New-Object System.Drawing.Size(154, 18)
$previewPanel.Controls.Add($previewSub)

$previewBox = New-Object System.Windows.Forms.PictureBox
$previewBox.Location = New-Object System.Drawing.Point(16, 44)
$previewBox.Size = New-Object System.Drawing.Size(328, 276)
$previewBox.BackColor = [System.Drawing.Color]::FromArgb(15, 19, 17)
$previewBox.BorderStyle = 'FixedSingle'
$previewBox.SizeMode = 'Zoom'
$previewPanel.Controls.Add($previewBox)
$script:previewBox = $previewBox

$previewName = New-Object System.Windows.Forms.Label
$previewName.Text = '地图：等待生成'
$previewName.Font = New-Object System.Drawing.Font('Microsoft YaHei', 10, [System.Drawing.FontStyle]::Bold)
$previewName.ForeColor = $C_INK
$previewName.BackColor = [System.Drawing.Color]::Transparent
$previewName.Location = New-Object System.Drawing.Point(16, 328)
$previewName.Size = New-Object System.Drawing.Size(328, 22)
$previewPanel.Controls.Add($previewName)
$script:previewName = $previewName

$previewMeta = New-Object System.Windows.Forms.Label
$previewMeta.Text = '关卡：生成后自动读取主路线'
$previewMeta.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$previewMeta.ForeColor = $C_MUTED
$previewMeta.BackColor = [System.Drawing.Color]::Transparent
$previewMeta.Location = New-Object System.Drawing.Point(16, 352)
$previewMeta.Size = New-Object System.Drawing.Size(328, 30)
$previewPanel.Controls.Add($previewMeta)
$script:previewMeta = $previewMeta

$previewStatus = New-Object System.Windows.Forms.Label
$previewStatus.Text = '○ 尚无预览'
$previewStatus.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$previewStatus.ForeColor = [System.Drawing.Color]::FromArgb(150, 126, 70)
$previewStatus.BackColor = [System.Drawing.Color]::Transparent
$previewStatus.Location = New-Object System.Drawing.Point(16, 382)
$previewStatus.Size = New-Object System.Drawing.Size(328, 18)
$previewPanel.Controls.Add($previewStatus)
$script:previewStatus = $previewStatus

# 设置卡
$settingsCard = New-Object System.Windows.Forms.Panel
$settingsCard.Location = New-Object System.Drawing.Point(676, 154)
$settingsCard.Size = New-Object System.Drawing.Size(504, 400)
$settingsCard.BackColor = $C_CARD
$form.Controls.Add($settingsCard)

$settingsTitle = New-Object System.Windows.Forms.Label
$settingsTitle.Text = '生成设置'
$settingsTitle.Font = New-Object System.Drawing.Font('Microsoft YaHei', 12, [System.Drawing.FontStyle]::Bold)
$settingsTitle.ForeColor = $C_INK
$settingsTitle.BackColor = [System.Drawing.Color]::Transparent
$settingsTitle.Location = New-Object System.Drawing.Point(18, 12)
$settingsTitle.Size = New-Object System.Drawing.Size(220, 24)
$settingsCard.Controls.Add($settingsTitle)

$settingsTag = New-Object System.Windows.Forms.Label
$settingsTag.Text = '当前页参数'
$settingsTag.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$settingsTag.ForeColor = $C_MUTED
$settingsTag.BackColor = [System.Drawing.Color]::Transparent
$settingsTag.TextAlign = 'MiddleRight'
$settingsTag.Location = New-Object System.Drawing.Point(330, 15)
$settingsTag.Size = New-Object System.Drawing.Size(156, 18)
$settingsCard.Controls.Add($settingsTag)

$settingsCard.Controls.Add((Lbl '纬度' 18 48 40))
$txtLat.Location = New-Object System.Drawing.Point(60, 46)
$txtLat.Size = New-Object System.Drawing.Size(140, 24)
$txtLat.BorderStyle = 'FixedSingle'
$settingsCard.Controls.Add($txtLat)

$settingsCard.Controls.Add((Lbl '经度' 240 48 40))
$txtLon.Location = New-Object System.Drawing.Point(282, 46)
$txtLon.Size = New-Object System.Drawing.Size(140, 24)
$settingsCard.Controls.Add($txtLon)

$settingsCard.Controls.Add((Lbl '半径/米' 18 84 60))
$numRadius.Location = New-Object System.Drawing.Point(78, 82)
$numRadius.Size = New-Object System.Drawing.Size(84, 24)
$settingsCard.Controls.Add($numRadius)

$settingsCard.Controls.Add((Lbl '格/米' 190 84 40))
$numCell.Location = New-Object System.Drawing.Point(236, 82)
$numCell.Size = New-Object System.Drawing.Size(60, 24)
$settingsCard.Controls.Add($numCell)

$settingsCard.Controls.Add((Lbl '地图名' 18 120 60))
$txtName.Location = New-Object System.Drawing.Point(82, 118)
$txtName.Size = New-Object System.Drawing.Size(404, 24)
$settingsCard.Controls.Add($txtName)

$divider = New-Object System.Windows.Forms.Panel
$divider.Location = New-Object System.Drawing.Point(18, 154)
$divider.Size = New-Object System.Drawing.Size(468, 1)
$divider.BackColor = $C_LINE
$settingsCard.Controls.Add($divider)

$typeDesc = New-Object System.Windows.Forms.Label
$typeDesc.Text = '高层街区与街道峡谷；12 层起步、限高 120 m，楼顶可走。'
$typeDesc.Font = New-Object System.Drawing.Font('Microsoft YaHei', 9, [System.Drawing.FontStyle]::Bold)
$typeDesc.ForeColor = $C_INK
$typeDesc.Location = New-Object System.Drawing.Point(18, 168)
$typeDesc.Size = New-Object System.Drawing.Size(468, 20)
$settingsCard.Controls.Add($typeDesc)

$typeParams = New-Object System.Windows.Forms.Label
$typeParams.Text = '12 层 · 限高 120m · 强制层高 · 平地'
$typeParams.Font = New-Object System.Drawing.Font('Consolas', 8)
$typeParams.ForeColor = $C_MUTED
$typeParams.Location = New-Object System.Drawing.Point(18, 192)
$typeParams.Size = New-Object System.Drawing.Size(468, 18)
$settingsCard.Controls.Add($typeParams)

$settingsCard.Controls.Add((Lbl '天气' 18 226 40))
$cmbWeather.Location = New-Object System.Drawing.Point(62, 224)
$cmbWeather.Size = New-Object System.Drawing.Size(150, 24)
$settingsCard.Controls.Add($cmbWeather)

$autoLine = New-Object System.Windows.Forms.Label
$autoLine.Text = '自动编译 BSP（打包 / 安装按上次设置）'
$autoLine.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$autoLine.ForeColor = $C_MUTED
$autoLine.Location = New-Object System.Drawing.Point(232, 228)
$autoLine.Size = New-Object System.Drawing.Size(254, 18)
$settingsCard.Controls.Add($autoLine)

# 输出目录做成可编辑路径框 + 浏览按钮，不再只显示只读文本。
# 原来藏在「③ 输出」折叠卡里的 txtOutDir 直接搬到当前设置卡，
# Get-OutDir / 状态保存仍然只认这一个来源，避免出现两个不同输出路径。
$settingsCard.Controls.Add((Lbl '输出' 18 258 40))
$txtOutDir.Location = New-Object System.Drawing.Point(62, 255)
$txtOutDir.Size = New-Object System.Drawing.Size(330, 24)
$settingsCard.Controls.Add($txtOutDir)
$btnOutDir.Text = '…'
$btnOutDir.Location = New-Object System.Drawing.Point(398, 254)
$btnOutDir.Size = New-Object System.Drawing.Size(66, 26)
$settingsCard.Controls.Add($btnOutDir)

$settingsHint = New-Object System.Windows.Forms.Label
$settingsHint.Text = '半径 20–600 m · 高楼自动平地 · 地铁自动无地形 · 邮轮/天空岛不吃半径'
$settingsHint.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$settingsHint.ForeColor = $C_MUTED
$settingsHint.Location = New-Object System.Drawing.Point(18, 288)
$settingsHint.Size = New-Object System.Drawing.Size(468, 18)
$settingsCard.Controls.Add($settingsHint)

$settingsNote = New-Object System.Windows.Forms.Label
$settingsNote.Text = '生成后自动编译 BSP；打包 addon 与安装按上次设置。'
$settingsNote.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$settingsNote.ForeColor = $C_MUTED
$settingsNote.Location = New-Object System.Drawing.Point(18, 316)
$settingsNote.Size = New-Object System.Drawing.Size(468, 18)
$settingsCard.Controls.Add($settingsNote)

# R286 新增：生成 NAV 开关（默认关），放在这块真正可见的「生成设置」里。
# 默认关的原因：每关要独占启动游戏约 2–4 分钟，三关 6–12 分钟，
# 只有要出"直接能玩、BOT 会走"的成品时才值得等。
# 必须是可勾选的复选框而不是固定文案——用户要能控制。
$chkNav = New-Object System.Windows.Forms.CheckBox
$chkNav.Text = '生成 NAV（导航网格，三关约 6–12 分钟）'
$chkNav.Font = New-Object System.Drawing.Font('Microsoft YaHei', 9)
$chkNav.ForeColor = $C_INK
$chkNav.BackColor = [System.Drawing.Color]::Transparent
$chkNav.Location = New-Object System.Drawing.Point(18, 342)
$chkNav.Size = New-Object System.Drawing.Size(468, 24)
$chkNav.Checked = if ($null -ne $st.nav) { [bool]$st.nav } else { $false }
$settingsCard.Controls.Add($chkNav)

$navHint = New-Object System.Windows.Forms.Label
$navHint.Text = '不生成也能出图，但进游戏 BOT 不会走；勾上才补导航网格。'
$navHint.Font = New-Object System.Drawing.Font('Microsoft YaHei', 8)
$navHint.ForeColor = $C_MUTED
$navHint.Location = New-Object System.Drawing.Point(18, 366)
$navHint.Size = New-Object System.Drawing.Size(468, 18)
$settingsCard.Controls.Add($navHint)

# 主按钮
$btnGen.Location = New-Object System.Drawing.Point(676, 566)
$btnGen.Size = New-Object System.Drawing.Size(504, 46)
$btnGen.FlatStyle = 'Flat'
$btnGen.FlatAppearance.BorderSize = 0
$btnGen.Font = New-Object System.Drawing.Font('Microsoft YaHei', 11, [System.Drawing.FontStyle]::Bold)
$btnGen.ForeColor = [System.Drawing.Color]::White
$btnGen.Cursor = [System.Windows.Forms.Cursors]::Hand
$btnGen.Text = '生成高楼三关战役  →'

# 进度卡
$progressCard = New-Object System.Windows.Forms.Panel
$progressCard.Location = New-Object System.Drawing.Point(300, 624)
$progressCard.Size = New-Object System.Drawing.Size(410, 240)
$progressCard.BackColor = $C_CARD
$form.Controls.Add($progressCard)

$progressTitle = New-Object System.Windows.Forms.Label
$progressTitle.Text = '生成进度'
$progressTitle.Font = New-Object System.Drawing.Font('Microsoft YaHei', 10, [System.Drawing.FontStyle]::Bold)
$progressTitle.ForeColor = $C_INK
$progressTitle.Location = New-Object System.Drawing.Point(16, 12)
$progressTitle.Size = New-Object System.Drawing.Size(200, 20)
$progressCard.Controls.Add($progressTitle)

$pg.Location = New-Object System.Drawing.Point(16, 40)
$pg.Size = New-Object System.Drawing.Size(378, 18)
$progressCard.Controls.Add($pg)

$lblPct.Location = New-Object System.Drawing.Point(16, 66)
$lblPct.Font = New-Object System.Drawing.Font('Microsoft YaHei', 18, [System.Drawing.FontStyle]::Bold)
$lblPct.ForeColor = [System.Drawing.Color]::FromArgb(49, 94, 125)
$progressCard.Controls.Add($lblPct)

$lblStage.Location = New-Object System.Drawing.Point(92, 72)
$lblStage.Size = New-Object System.Drawing.Size(302, 20)
$progressCard.Controls.Add($lblStage)

$lblTime.Location = New-Object System.Drawing.Point(92, 94)
$progressCard.Controls.Add($lblTime)

$lblStepsTitle.Visible = $true
$lblStepsTitle.Location = New-Object System.Drawing.Point(16, 120)
$progressCard.Controls.Add($lblStepsTitle)

$lstSteps.Location = New-Object System.Drawing.Point(16, 140)
$lstSteps.Size = New-Object System.Drawing.Size(378, 84)
$lstSteps.Font = New-Object System.Drawing.Font('Consolas', 8)
$lstSteps.BorderStyle = 'None'
$lstSteps.Visible = $true
$progressCard.Controls.Add($lstSteps)

# 日志卡
$logCard = New-Object System.Windows.Forms.Panel
$logCard.Location = New-Object System.Drawing.Point(726, 624)
$logCard.Size = New-Object System.Drawing.Size(454, 240)
$logCard.BackColor = $C_CARD
$form.Controls.Add($logCard)

$logTitle = New-Object System.Windows.Forms.Label
$logTitle.Text = '运行日志'
$logTitle.Font = New-Object System.Drawing.Font('Microsoft YaHei', 10, [System.Drawing.FontStyle]::Bold)
$logTitle.ForeColor = $C_INK
$logTitle.Location = New-Object System.Drawing.Point(16, 12)
$logTitle.Size = New-Object System.Drawing.Size(200, 20)
$logCard.Controls.Add($logTitle)

$txtLog.Location = New-Object System.Drawing.Point(12, 36)
$txtLog.Size = New-Object System.Drawing.Size(430, 192)
$txtLog.BackColor = [System.Drawing.Color]::FromArgb(20, 33, 29)
$txtLog.ForeColor = [System.Drawing.Color]::FromArgb(218, 226, 219)
$txtLog.Font = New-Object System.Drawing.Font('Consolas', 8)
$logCard.Controls.Add($txtLog)

# 细边框绘制（不靠 GroupBox）
$cardBorder = {
  param($s, $e)
  $pen = New-Object System.Drawing.Pen($C_LINE, 1)
  $e.Graphics.DrawRectangle($pen, 0, 0, $s.Width - 1, $s.Height - 1)
  $pen.Dispose()
}
foreach ($p in @($previewPanel, $settingsCard, $progressCard, $logCard, $hero)) { $p.Add_Paint($cardBorder) }

# 旧工具按钮、海岛战役、地图库按钮继续隐藏
foreach ($b in @($btnGenTex, $btnPreview, $btnFolder, $btnAddon, $btnOpenHammer, $btnInstallMats, $btnFindMat, $btnIsland, $btnLibrary)) {
  if ($b) { $b.Visible = $false }
}
$txtMatKey.Visible = $false
$cmbMapType.Visible = $false

# 切页：整页标题、颜色、说明、参数和按钮一起变
function Select-MapTypePage([string]$type) {
  $cfg = $script:MapTypeConfigs | Where-Object { $_.Id -eq $type } | Select-Object -First 1
  if (-not $cfg) { $cfg = $script:MapTypeConfigs[3] }
  $script:mapType = $cfg.Id
  $script:pageAccent = $cfg.Color
  $cmbMapType.SelectedItem = $cfg.Id

  $idx = [array]::IndexOf($script:MapTypeConfigs, $cfg) + 1
  $heroAccent.BackColor = $cfg.Color
  $heroTitle.Text = "$($cfg.Id) · $($cfg.Tag)"
  $heroSub.Text = $cfg.HeroSub
  # 总数随配置表长度走，不再写死 05（R356 起七类）
  $heroIndex.Text = ('MAP TYPE {0:D2} / {1:D2}' -f $idx, $script:MapTypeConfigs.Count)
  $typeDesc.Text = $cfg.Desc
  $typeParams.Text = '参数：' + $cfg.Params
  $previewTitle.Text = "地图预览 · $($cfg.Id)"
  $previewSub.Text = $cfg.Tag
  $navCurrent.Text = "$($cfg.Id) · $($cfg.Tag)"
  $btnGen.Text = if ($script:running) { '生成中…' } else { "生成$($cfg.Id)三关战役  →" }
  $btnGen.BackColor = if ($script:running) { $C_MUTED } else { $cfg.Color }
  $lblPct.ForeColor = $cfg.Color

  foreach ($k in $script:typeButtons.Keys) {
    $p = $script:typeButtons[$k]
    $selected = ($k -eq $cfg.Id)
    $p.BackColor = if ($selected) { [System.Drawing.Color]::FromArgb(38, 57, 48) } else { [System.Drawing.Color]::FromArgb(25, 39, 33) }
    $bar = $p.Controls | Where-Object { $_.Name -eq 'bar' } | Select-Object -First 1
    $num = $p.Controls | Where-Object { $_.Name -eq 'num' } | Select-Object -First 1
    $name = $p.Controls | Where-Object { $_.Name -eq 'name' } | Select-Object -First 1
    $arrow = $p.Controls | Where-Object { $_.Name -eq 'arrow' } | Select-Object -First 1
    $bar.BackColor = if ($selected) { $cfg.Color } else { [System.Drawing.Color]::FromArgb(58, 76, 67) }
    $num.ForeColor = if ($selected) { $cfg.Color } else { [System.Drawing.Color]::FromArgb(132, 150, 139) }
    $name.ForeColor = if ($selected) { [System.Drawing.Color]::FromArgb(245, 240, 227) } else { [System.Drawing.Color]::FromArgb(210, 204, 191) }
    $arrow.Visible = $selected
    $arrow.ForeColor = $cfg.Color
  }
}

# 旧的 Set-Busy 会写死按钮文字，这里按当前类型重定义
function Set-Busy([bool]$busy) {
  $script:running = $busy
  foreach ($b in @($btnGenTex, $btnGen, $btnPreview, $btnFolder, $btnAddon, $btnFindMat, $btnIsland)) {
    if ($b) { $b.Enabled = -not $busy }
  }
  $btnGen.Text = if ($busy) { '生成中…' } else { "生成$($script:mapType)三关战役  →" }
  $btnGen.BackColor = if ($busy) { $C_MUTED } else { $script:pageAccent }
}

# 预览刷新：读取 <地图名>.png 和 .json，显示主路线统计与出生点
function Update-MapPreview {
  try {
    # 战役完成后预览 c1：Start-Tool 在完成回调里还保留 lastMap，此时优先用它；
    # 手动改地图名后 lastMap 为空，再回退到输入框。
    $name = if ($script:lastMap) { [string]$script:lastMap } else { $txtName.Text.Trim() }
    if (-not $name) { $name = 'nanning_city' }
    $od = Get-OutDir
    $png = Join-Path $od ($name + '.png')
    $json = Join-Path $od ($name + '.json')
    # 战役名（不带 _c1）重启后没有 base.png，自动回落到 c1 预览。
    if (-not (Test-Path -LiteralPath $png) -and (Test-Path -LiteralPath (Join-Path $od ($name + '_c1.png')))) {
      $name = $name + '_c1'
      $png = Join-Path $od ($name + '.png')
      $json = Join-Path $od ($name + '.json')
    }

    if (Test-Path -LiteralPath $png) {
      $img = [System.Drawing.Image]::FromFile($png)
      $bmp = New-Object System.Drawing.Bitmap($img)
      $img.Dispose()
      if ($script:previewBox.Image) {
        $old = $script:previewBox.Image
        $script:previewBox.Image = $null
        $old.Dispose()
      }
      $script:previewBox.Image = $bmp
      $script:previewName.Text = "地图：$name"
      $script:previewStatus.Text = ('● 已生成 · ' + (Get-Item -LiteralPath $png).LastWriteTime.ToString('HH:mm:ss'))
      if (Test-Path -LiteralPath $json) {
        $j = Get-Content -LiteralPath $json -Raw | ConvertFrom-Json
        # 新 JSON 只有 route/buildings/spawn 等原始字段，不再有 summary；两种结构都兼容
        if ($j.PSObject.Properties.Name -contains 'summary' -and $j.summary) {
          $p = @($j.summary.player)
          $routeCount = [int]$j.summary.roadComponents
          $buildingCount = [int]$j.summary.buildings
        } else {
          $p = @($j.spawn)
          $routeCount = @($j.route).Count
          $buildingCount = @($j.buildings).Count
          # route 是点数组，这里显示“点数”，避免把折线点数误报成路线条数
        }
        $spawnText = if ($p.Count -ge 2 -and $p[0] -ne $null) {
          "$([math]::Round([double]$p[0])) , $([math]::Round([double]$p[1]))"
        } else { '未知' }
        $script:previewMeta.Text = ("主路线 $routeCount 个点 · 建筑 $buildingCount 栋`r`n" +
          "出生点 $spawnText")
      } else {
        $script:previewMeta.Text = '关卡：主路线已绘入预览（虚线）'
      }
    } else {
      if ($script:previewBox.Image) {
        $old = $script:previewBox.Image
        $script:previewBox.Image = $null
        $old.Dispose()
      }
      $script:previewName.Text = "地图：$name"
      $script:previewMeta.Text = '关卡：生成后自动读取主路线'
      $script:previewStatus.Text = '○ 尚无预览，点“生成三关战役”'
    }
  } catch {
    $script:previewStatus.Text = '预览读取失败：' + $_.Exception.Message
  }
}

$script:pageAccent = [System.Drawing.Color]::FromArgb(49, 94, 125)
$script:mapType = if ($st.maptype -and $st.maptype -ne '城市') { [string]$st.maptype } else { '高楼' }
if (-not ($script:MapTypeConfigs | Where-Object { $_.Id -eq $script:mapType })) { $script:mapType = '高楼' }
Select-MapTypePage $script:mapType

$form.Add_FormClosing({
  Save-State
  if ($script:proc -and -not $script:proc.HasExited) { try { $script:proc.Kill() } catch { } }
})

$form.Add_Shown({
  # 每次开窗先自检主链完整性；缺件写进运行日志，别等用户点到生成按钮才踩坑
  $missingParts = Test-GeneratorIntegrity
  if ($missingParts.Count -eq 0) {
    Log "完整性自检 ✅ 主链齐全 · 源码更新于 $($script:SourceStamp)"
  } else {
    Log ("完整性自检 ❌ 缺少：" + ($missingParts -join '、'))
    [void][System.Windows.Forms.MessageBox]::Show(
      ("生成器主链缺少以下文件：`r`n`r`n" + ($missingParts -join "`r`n") + "`r`n`r`n工作区：$ROOT"),
      '生成器完整性自检', 'OK', 'Warning')
  }
  Update-MapPreview
  # 启动后再补一次，避免 Shown 时序导致预览空白
  $script:previewBootTimer = New-Object System.Windows.Forms.Timer
  $script:previewBootTimer.Interval = 350
  $script:previewBootTimer.Add_Tick({
    $script:previewBootTimer.Stop()
    Update-MapPreview
  })
  $script:previewBootTimer.Start()
  if ($AutoRun) {
    $script:autoRunTimer = New-Object System.Windows.Forms.Timer
    $script:autoRunTimer.Interval = 900
    $script:autoRunTimer.Add_Tick({
      $script:autoRunTimer.Stop()
      $btnGen.PerformClick()
    })
    $script:autoRunTimer.Start()
  }
  if ($MapLibrary) {
    $script:mapLibTimer = New-Object System.Windows.Forms.Timer
    $script:mapLibTimer.Interval = 600
    $script:mapLibTimer.Add_Tick({
      $script:mapLibTimer.Stop()
      try { Show-MapLibrary } catch {
        $msg = $_.Exception.ToString()
        Set-Content -LiteralPath (Join-Path $ROOT 'reports\r141_lib_error.txt') -Value $msg -Encoding utf8
        [void][System.Windows.Forms.MessageBox]::Show($msg, '15 图地图库启动失败')
      }
    })
    $script:mapLibTimer.Start()
  }
})



[void]$form.ShowDialog()





