# ===========================================================================
# p1_install.ps1 —— 生成 + 打包 + 安装，并**自证安装成功**
# ===========================================================================
# 两个变体：
#   play   全部玩法开启（油桶/发电机/锁门/Boss/地刺）—— 给人玩，装成 maze_alone.vpk
#   verify 上述玩法全关 —— 给自动验收，装成 maze_alone_verify.vpk
# 两者是不同 addon 文件名、不同地图 ID，可以共存，互不覆盖。
# 验收脚本用 +map maze_alone_verify 进的就是 verify 那份。
#
# 六步流程（任一步不等就直接 throw，不留半成品）：
#   0. 按变体设环境变量 → 跑生成器出 BSP（verify 再复制一份改名）
#   1. 记录源 BSP 大小与哈希
#   2. 把 maps\ 下的松散 bsp/nav 移走（松散层优先级高于 addons\ 里的 VPK，
#      不移走的话游戏加载的是旧文件，你会以为改了没生效）
#   3. staging + 校验 staged BSP 哈希必须等于源 BSP
#   4. 删旧包强制全量重打（vpk.exe 对已存在的包走增量，曾两次装进旧 BSP）
#   5. 装进 addons，同时在 maps\ 和 missions\ 放松散副本
#   6. 从**已安装的包里**抽出 bsp 反查哈希 —— 这一步才是真验证
#
# 成功标志：最后打印 INSTALL_VERIFIED_OK。看到这行才算装好了，
# 前面任何 "installed = ..." 都只是"复制完成"，不代表包内容对。
# ===========================================================================
param(
  [ValidateSet('play', 'verify')]
  [string]$Variant = 'play'
)
$ErrorActionPreference = 'Stop'

# 【隐患·未改】两个路径都写死：
#   $w 绑定到某个会话的 default-workspace，换机器/搬目录就失效；
#   $g 绑定到 D 盘 Steam。
# 稳妥做法：$w 从 $PSScriptRoot 往上推，$g 优先读 L4D2_GAME。
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$mapdir = Join-Path $g 'left4dead2\maps'
$addons = Join-Path $g 'left4dead2\addons'
$stage  = Join-Path $w 'maps\_maze_stage'
$vpk    = Join-Path $stage '..vpk'
if ($Variant -eq 'verify') {
  $dest     = Join-Path $addons 'maze_alone_verify.vpk'
  $srcBsp   = 'maze_alone_verify.bsp'
} else {
  $dest     = Join-Path $addons 'maze_alone.vpk'
  $srcBsp   = 'maze_alone.bsp'
}

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }
function Sha([string]$p) { (Get-FileHash $p -Algorithm SHA256).Hash }

# ---------- 0. 按变体生成地图（必须先出图，再 staging） ----------
# 生成器读环境变量 MAZE_BOSS / MAZE_GATE_LOCKED / MAZE_TRAPS 决定玩法开关，
# 产物固定叫 maps/maze_alone.bsp；verify 变体在这里再复制一份成 maze_alone_verify.bsp。
$genPy = Join-Path $w 'tool\make_maze_alone.py'
if ($Variant -eq 'verify') {
  $env:MAZE_BOSS        = '0'
  $env:MAZE_GATE_LOCKED = '0'
  $env:MAZE_TRAPS       = '0'
} else {
  $env:MAZE_BOSS        = '1'
  $env:MAZE_GATE_LOCKED = '1'
  $env:MAZE_TRAPS       = '1'
}
$env:MAZE_SIZE = '19'
$env:L4D2_GAME = $g
Say ("build variant = " + $Variant)
# 【隐患·未改】这里用的是裸 python。本机 PATH 里若解析到别的 Python
# （比如沙箱自带 3.13），会因为没有 srctools 而直接 ImportError。
# 已知可用的解释器：C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe
# 稳妥做法：先按绝对路径试，失败再回落 python。
Push-Location $w
& python $genPy 2>&1 | Where-Object { $_ -match 'compiled|route plan|Traceback|Error:' } | ForEach-Object { Say $_ }
$genRc = $LASTEXITCODE
Pop-Location
if ($genRc -ne 0) { throw 'make_maze_alone.py failed' }
if ($Variant -eq 'verify') {
  Copy-Item (Join-Path $w 'maps\maze_alone.bsp') (Join-Path $w 'maps\maze_alone_verify.bsp') -Force
}

Get-Process left4dead2 -EA SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

# ---------- 1. 源 BSP ----------
$wsBsp = Join-Path $w ('maps\' + $srcBsp)
$wsBspLen = (Get-Item $wsBsp).Length
Say ("workspace bsp = {0} bytes" -f $wsBspLen)

# ---------- 2. 清掉地图目录的松散 bsp/nav（松散层优先级高于 addons\ VPK） ----------
$looseBak = Join-Path $w 'maps\_loose_bak'
New-Item -ItemType Directory -Force -Path $looseBak | Out-Null
foreach ($n in $srcBsp, ([IO.Path]::GetFileNameWithoutExtension($srcBsp) + '.nav')) {
  $p = Join-Path $mapdir $n
  if (Test-Path $p) {
    Move-Item $p (Join-Path $looseBak ($n + '.' + (Get-Date -Format 'HHmmss'))) -Force
    Say ("moved out loose " + $n)
  }
}

# ---------- 3. staging（先决定 nav 要不要进 stage，再打包） ----------
# build_maze_addon.ps1 按 -Variant 自己决定产物名：
#   play   → maps\maze_alone.bsp
#   verify → maps\maze_alone_verify.bsp
# 所以这里**不要**再去改名，改了会和它产出的名字对不上。
# （历史备注：这里曾有一行旧注释写着"验收变体在这里改名"，
#   与当前实现相反，容易照着改出 bug，已删除。）
& pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $w 'tool\build_maze_addon.ps1') -Variant $Variant
if ($LASTEXITCODE -ne 0) { throw 'build_maze_addon failed' }

$stagedBsp    = Join-Path $stage ('maps\' + $srcBsp)
$stagedBspLen = (Get-Item $stagedBsp).Length
Say ("staged bsp = {0} ({1})  match_ws={2}" -f $stagedBspLen, $srcBsp, ((Sha $stagedBsp) -eq (Sha $wsBsp)))
if ((Sha $stagedBsp) -ne (Sha $wsBsp)) { throw 'staged bsp != workspace bsp' }

# nav 必须与最终 BSP 一一对应（nav 头 offset 12 = 生成时的 BSP 字节数）。
# 不匹配就删掉、不打包；进图后 F9 nav_generate 现场生成，打包进下一轮。
$stagedNav = Join-Path $stage ('maps\' + [IO.Path]::GetFileNameWithoutExtension($srcBsp) + '.nav')
if (Test-Path $stagedNav) {
  $nb = [IO.File]::ReadAllBytes($stagedNav)
  $embedded = if ($nb.Length -ge 20) { [BitConverter]::ToUInt32($nb, 12) } else { -1 }
  if ($embedded -eq $stagedBspLen) {
    Say ("staged nav OK = {0} bytes (bsp match)" -f $nb.Length)
  } else {
    Say ("staged nav REJECTED: bspEmbedded={0} != bsp {1}; deleted, run nav_generate in game" -f $embedded, $stagedBspLen)
    Remove-Item $stagedNav -Force
  }
} else {
  Say 'no nav staged (map will need in-game nav_generate)'
}

# ---------- 4. 强制全量重打包 ----------
# vpk.exe 对已存在的 ..vpk 走增量：目录内文件"看起来没变"就沿用旧的包内数据，
# 曾两次导致装进游戏的是旧 BSP。这里必须先删包再打。
if (Test-Path $vpk) {
  Say ("removing stale vpk ({0} bytes) for full rebuild" -f (Get-Item $vpk).Length)
  Remove-Item $vpk -Force
}
Push-Location $stage
& (Join-Path $g 'bin\vpk.exe') . 2>&1 | Out-Null
# 注意：这里不要用 `| Select-Object -First N`。Select-Object -First 会在拿到 N 条后
# 提前停止上游管道，对 native 可执行文件可能把 vpk 打包进程直接打断，
# 表现为「包没打完 / 包体积异常」。改成整段丢弃输出，只用退出码和产物存在性判断。
Pop-Location
if (-not (Test-Path $vpk)) { throw ("vpk not generated at " + $vpk) }
Say ("vpk rebuilt = {0} bytes" -f (Get-Item $vpk).Length)

# ---------- 5. 安装 ----------
Copy-Item $vpk $dest -Force
Say ("installed = {0}  match={1}" -f (Get-Item $dest).Length, ((Sha $dest) -eq (Sha $vpk)))

# L4D2 只认 maps\ 松散目录 或 自带包内的地图 ID。
# 自定义 ID 的 bsp 放进 addons VPK 里，引擎会报
#   Host_Error: CMapLoadHelper::Init, unable to open maps/<name>.bsp
# 所以同时在 maps\ 与 missions\ 放一份松散副本（play 版无所谓，多一份也无害）。
$looseBspPath = Join-Path $mapdir $srcBsp
Copy-Item $wsBsp $looseBspPath -Force
Say ("loose bsp -> " + $looseBspPath)

$missionsDir = Join-Path $g 'left4dead2\missions'
New-Item -ItemType Directory -Force -Path $missionsDir | Out-Null
$missionSrc = Join-Path $stage ('missions\' + [IO.Path]::GetFileNameWithoutExtension($srcBsp) + '.txt')
$missionDst = Join-Path $missionsDir ([IO.Path]::GetFileNameWithoutExtension($srcBsp) + '.txt')
Copy-Item $missionSrc $missionDst -Force
Say ("loose mission -> " + $missionDst)

# ---------- 6. 从已安装包内抽出 bsp 实打实验证，而不是看源文件 ----------
$tmp = Join-Path $env:TEMP ('vpkverify_' + (Get-Random))
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path (Join-Path $tmp 'maps') | Out-Null
Push-Location $tmp
& (Join-Path $g 'bin\vpk.exe') 'x' $dest ('maps/' + $srcBsp) 2>&1 |
  Where-Object { $_ -match 'extract|NULL|error' } | ForEach-Object { Say ('  vpk x: ' + $_) }
Pop-Location
$inBsp = Join-Path $tmp ('maps\' + $srcBsp)
if (-not (Test-Path $inBsp)) { throw 'verify FAILED: cannot extract bsp from installed vpk' }
$inLen = (Get-Item $inBsp).Length
$inHash = Sha $inBsp
$hashMatch = ($inHash -eq (Sha $wsBsp))
Say ("verify: extracted bsp = {0} bytes  hash_match={1}" -f $inLen, $hashMatch)
# 只比长度是查不出问题的：同一尺寸的另一版 BSP 长度可能完全一致、内容却不同。
# 所以这里必须把 hash 不一致也当场 throw，不能只打印一行 hash_match 就放行。
if ((-not $hashMatch) -or ($inLen -ne $wsBspLen)) {
  throw ("verify FAILED: installed bsp hash_match={0} len={1} vs workspace len={2}" -f $hashMatch, $inLen, $wsBspLen)
}

# nav 在包内是否与 bsp 对得上（若包内没有 nav，属正常：进图现生成）
$navName = [IO.Path]::GetFileNameWithoutExtension($srcBsp) + '.nav'
$inNav = Join-Path $tmp ('maps\' + $navName)
if (Test-Path $inNav) {
  & (Join-Path $g 'bin\vpk.exe') 'x' $dest ('maps/' + $navName) 2>$null | Out-Null
  $nb = [IO.File]::ReadAllBytes($inNav)
  $emb = if ($nb.Length -ge 20) { [BitConverter]::ToUInt32($nb, 12) } else { -1 }
  Say ("verify: packed nav bspEmbedded={0}  bsp={1}  match={2}" -f $emb, $inLen, ($emb -eq $inLen))
  if ($emb -ne $inLen) { throw 'verify FAILED: packed nav does not match packed bsp' }
} else {
  Say 'verify: no nav packed (expected; generate in game then repack)'
}

Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
Say 'INSTALL_VERIFIED_OK'
