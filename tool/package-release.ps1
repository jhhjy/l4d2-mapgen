# package-release.ps1 —— 生成 v1.0 发布目录
# 只复制运行所需内容；maps/reports/references 等大体积与用户数据不进入发布包。
$ErrorActionPreference = 'Stop'

$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$stageRoot = 'D:\L4D2_Work\R150_release'
$repo = Join-Path $stageRoot 'L4D2MapGenerator-v1.0'
$zip = Join-Path $stageRoot 'L4D2MapGenerator-v1.0-win64.zip'

if (Test-Path -LiteralPath $repo) { Remove-Item -LiteralPath $repo -Recurse -Force }
New-Item -ItemType Directory -Path $repo -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $repo 'tool') -Force | Out-Null

# 1) 根目录入口与版本
foreach ($f in @('VERSION.json', '地图生成器.bat', '生成地图.bat', '地图生成器.exe')) {
    $src = Join-Path $root $f
    if (-not (Test-Path -LiteralPath $src)) { throw "缺少发布文件：$src" }
    Copy-Item -LiteralPath $src -Destination $repo -Force
}

# 2) tool 整个目录先复制，再剔除生成产物/缓存/本机状态
Copy-Item -LiteralPath (Join-Path $root 'tool') -Destination $repo -Recurse -Force
foreach ($d in @('maps', 'maze_vmf', '.cache', '__pycache__')) {
    $p = Join-Path $repo "tool\$d"
    if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Recurse -Force }
}
# 本机 GUI 状态和临时诊断文件不进发布包
foreach ($f in @('.gui-state.json', 'launcher-debug.log')) {
    $p = Join-Path $repo "tool\$f"
    if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force }
}
# 开发备份、YouTube 分析残留和大体积临时包不进发布包；thumb_template.vtf 仍保留（coord2map 需要）。
foreach ($pat in @('*.bak-*', '_yt_*', '_mm.zip', '_sm2.zip')) {
    Get-ChildItem -LiteralPath (Join-Path $repo 'tool') -File -Filter $pat -ErrorAction SilentlyContinue |
        Remove-Item -Force -ErrorAction SilentlyContinue
}
# 递归清掉 .bak/.broken/.current/.mangled 等历史备份，但保留 fix_r68_brokenglass.py 这类功能脚本。
Get-ChildItem -LiteralPath (Join-Path $repo 'tool') -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match '(?i)(\.bak($|-)|\.broken-|\.current-|\.mangled-|\.before-|\.after-|\.old($|-))' } |
    Remove-Item -Force -ErrorAction SilentlyContinue

# 3) README 与发布说明
Copy-Item -LiteralPath (Join-Path $root 'README-生成器-当前可用-20261128.md') -Destination (Join-Path $repo 'README.md') -Force

$releaseNote = @'
# L4D2 地图生成器 v1.0

这是 L4D2 三关战役地图生成器的 Windows 发布包。

## 启动

双击根目录 `地图生成器.exe`。启动器不弹 PowerShell 控制台，会直接拉起 GUI。

也可以回退使用 `地图生成器.bat`。

## 环境要求

- Windows 10/11
- Windows PowerShell 5.1（系统自带）
- Node.js 22+（`coord2map` 使用）
- Python + `srctools`（迷宫生成使用）
- 本机安装了 Left 4 Dead 2，并且游戏目录为 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2`

## 当前能力

- 五类地图：海岛 / 麦田 / 迷宫 / 高楼 / 地铁
- 每类生成 `c1 / c2 / c3` 三关战役
- 每关独立 VMF/BSP，用 `changelevel` 串联
- 可选编译 BSP、合成一个三关战役 VPK
- 输出目录可在 GUI 右侧直接编辑

## 尚未完成

- 战役包内暂未生成 nav；进游戏前需要 `nav_generate`
- 除高楼外的其余四类尚未做逐类 BSP/VPK 验收

## 不含内容

- 不包含 `maps/` 下的 BSP/VPK/VMF 产物
- 不包含 `reports/`、测试截图、本机存档
'@
Set-Content -LiteralPath (Join-Path $repo '发布说明.md') -Value $releaseNote -Encoding utf8

$gitignore = @'
# 地图产物与测试数据
maps/
reports/
dist/
*.bsp
*.vpk
*.vmf
*.nav
*.prt
*.log
*.mdmp
*.bak-*
*.assets/

# 本机状态/缓存
tool/.gui-state.json
tool/.cache/
tool/maze_vmf/
tool/maps/
tool/__pycache__/
**/__pycache__/

# 系统与编辑器
Thumbs.db
desktop.ini
.DS_Store
.vscode/
.idea/
'@
Set-Content -LiteralPath (Join-Path $repo '.gitignore') -Value $gitignore -Encoding utf8

# 4) 体积清单
$files = Get-ChildItem -LiteralPath $repo -Recurse -File
$sum = ($files | Measure-Object Length -Sum).Sum
"REPO=$repo"
"FILES=$($files.Count) SIZE_MB=$([math]::Round($sum/1MB,1))"
$files | Sort-Object Length -Descending | Select-Object -First 8 Name,Length | Format-Table -AutoSize

# 5) 压缩发布包（先打包，后面再 git init，避免 .git 进入 zip）
if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
Compress-Archive -Path (Join-Path $repo '*') -DestinationPath $zip -CompressionLevel Optimal
"ZIP=$zip SIZE_MB=$([math]::Round((Get-Item $zip).Length/1MB,1))"
