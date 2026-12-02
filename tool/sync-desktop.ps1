# tool/sync-desktop.ps1 —— 把桌面入口固定到当前工作区源码
#
# 目的：
#   1. 桌面快捷方式永远指向工作区「地图生成器.bat」，不指向 D:\L4D2_Archive 里的历史副本；
#   2. 版本号只读 VERSION.json，改版本时不需要重新编译 exe；
#   3. 每次运行都写 reports/desktop_sync_last.json，便于后续轮次审计。
#
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File tool/sync-desktop.ps1

[CmdletBinding()]
param(
  [string]$DesktopDir = ''
)

$ErrorActionPreference = 'Stop'

# 工作区根目录 = 本脚本所在 tool 目录的上一级
$ROOT = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$VERSION_FILE = Join-Path $ROOT 'VERSION.json'
$ENTRY = Join-Path $ROOT '地图生成器.exe'
$GUI = Join-Path $ROOT 'tool\mapgen-gui.ps1'
$ICON = Join-Path $ROOT 'tool\app.ico'
$REPORT_DIR = Join-Path $ROOT 'reports'
$REPORT = Join-Path $REPORT_DIR 'desktop_sync_last.json'

# 根目录本身如果在归档区，拒绝创建“假工作区”入口
if ($ROOT -match '(?i)^D:\\L4D2_Archive(\\|$)') {
  throw "拒绝把归档目录注册为桌面入口：$ROOT"
}
if (-not (Test-Path -LiteralPath $ENTRY)) {
  throw "找不到当前源码启动器：$ENTRY"
}
if (-not (Test-Path -LiteralPath $GUI)) {
  throw "找不到当前 GUI 源码：$GUI"
}

# 读取唯一版本源；缺失时直接失败，避免又出现多版本号
if (-not (Test-Path -LiteralPath $VERSION_FILE)) {
  throw "找不到唯一版本源：$VERSION_FILE"
}
$ver = Get-Content -LiteralPath $VERSION_FILE -Raw -Encoding utf8 | ConvertFrom-Json
$display = [string]$ver.display
$build = [string]$ver.build
if (-not $display) { throw 'VERSION.json 缺少 display 字段' }

$desktop = if ($DesktopDir) { $DesktopDir } else { [Environment]::GetFolderPath('Desktop') }
if (-not (Test-Path -LiteralPath $desktop)) { throw "桌面目录不存在：$desktop" }
$lnkPath = Join-Path $desktop 'L4D2地图生成器.lnk'

$sh = New-Object -ComObject WScript.Shell
$oldTarget = ''
if (Test-Path -LiteralPath $lnkPath) {
  try { $oldTarget = [string]$sh.CreateShortcut($lnkPath).TargetPath } catch { $oldTarget = '' }
}

$lnk = $sh.CreateShortcut($lnkPath)
$lnk.TargetPath = $ENTRY
$lnk.Arguments = ''
$lnk.WorkingDirectory = $ROOT
$lnk.IconLocation = "$ENTRY,0"
$lnk.Description = "L4D2 地图生成器 $display（独立启动器，构建 $build）"
$lnk.WindowStyle = 1
$lnk.Save()

# 立即回读校验，确认没有被系统改写成旧 exe 或归档路径
$check = $sh.CreateShortcut($lnkPath)
if ([string]$check.TargetPath -ne $ENTRY) {
  throw "桌面入口写入后目标不一致：$($check.TargetPath)"
}
if ([string]$check.TargetPath -match '(?i)L4D2_Archive' -or [string]$check.WorkingDirectory -match '(?i)L4D2_Archive') {
  throw "桌面入口仍指向归档目录：$($check.TargetPath) $($check.WorkingDirectory)"
}

$guiHash = (Get-FileHash -LiteralPath (Join-Path $ROOT 'tool\mapgen-gui.ps1') -Algorithm SHA256).Hash
$verHash = (Get-FileHash -LiteralPath $VERSION_FILE -Algorithm SHA256).Hash
$payload = [ordered]@{
  ok = $true
  version = $display
  build = $build
  entry = $ENTRY
  gui = $GUI
  working_directory = $ROOT
  shortcut = $lnkPath
  previous_target = $oldTarget
  target_after = [string]$check.TargetPath
  arguments_after = [string]$check.Arguments
  gui_sha256_16 = $guiHash.Substring(0, 16)
  version_sha256_16 = $verHash.Substring(0, 16)
  synced_at = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
}
if (-not (Test-Path -LiteralPath $REPORT_DIR)) { New-Item -ItemType Directory -Path $REPORT_DIR -Force | Out-Null }
($payload | ConvertTo-Json -Depth 4) | Set-Content -LiteralPath $REPORT -Encoding utf8

$payload | ConvertTo-Json -Depth 4
