param([string]$Map = 'maze_alone_verify')

# ===========================================================================
# play_maze_smart.ps1 —— 实机自动验收：真的进图、真的走、真的判
# ===========================================================================
# 它做四件事：
#   1. 启动游戏进图（必须带 -allow_point_servercommand always，否则 changelevel 静默失败）
#   2. 每步读一次玩家坐标（游戏内 getpos 输出到 console），按状态机按方向键
#   3. 全程增量把 console.log 拷到累积副本（引擎换关会清空日志，只读原文会丢事件）
#   4. 结束后写 reports\smart_run\verify_report.json，PASS 只看出口链路
#
# 判定标准（只看这两条，其余都是观测项）：
#   exit_touched = 日志里出现 MAZE_EXIT_TOUCH（踩到出口触发区）
#   changelevel  = 日志里出现 Host_Changelevel（真的换到 credits）
#   两条都真 → PASS。只踩到没换关 = FAIL（门没开 / 触发区没接上）。
#
# 输出：
#   reports\smart_run\01_start.png / 02_end.png / walk_NN.png  过程截图
#   reports\smart_run\console_accum.log                        累积日志
#   reports\smart_run\verify_report.json                       结构化结论
#
# 结束时无论成败都会关掉 L4D2（trap 兜底异常路径）。
# ===========================================================================
trap {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Write-Host ("script_error: " + $_)
  break
}
$root = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
# 【隐患·未改】游戏路径写死 D 盘。换机器/换盘就整个脚本跑不起来，
# 且报错只会说"文件找不到"，不会提示"游戏装错地方"。
# 稳妥做法：先读环境变量 L4D2_GAME，失败再回落这个默认值。
$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$log = Join-Path $dir "left4dead2\console.log"
$shots = Join-Path $root "reports\smart_run"
New-Item -ItemType Directory -Force -Path $shots | Out-Null

# ---- 累积日志 ----
# 引擎在 changelevel 时会把 console.log 清空重写，于是"跑完之后再读一次日志"
# 只能读到换关后的残渣：MAZE_EXIT_TOUCH 在，Host_Changelevel 却已经没了。
# 因此在跑图期间每轮把 console.log 的当前内容 append 到 $logAll，
# 事后所有判定都只读这份累积副本，两个事件才不会互相覆盖。
$logAll = Join-Path $shots "console_accum.log"
Remove-Item $logAll -Force -ErrorAction SilentlyContinue
$logRead = 0            # 已搬运到 $logAll 的字节位置

# ---------- 路线计划：从生成器导出的 route.json 读几何事实，避免硬编码 ----------
$routeFile = Join-Path $root 'maps\maze_alone.route.json'
if (-not (Test-Path $routeFile)) { throw ("缺少路线文件: " + $routeFile + "（先运行 tool\make_maze_alone.py）") }
$plan = Get-Content $routeFile -Raw -Encoding UTF8 | ConvertFrom-Json

# 以下阈值分两类：
#   · LANE / EXIT_Y / EXIT_Y_STOP / EXIT_TRIGGER 极限值：由地图几何推导，换图自动适配
#   · DETOUR_X / BACK_Y / LANE_TOL：原为实测调参的经验值，这里按几何基准 + 偏移保留原语义，
#     偏移量与原硬编码值等值（已核对），换 N 时随基准一起平移
$LANE            = [double]$plan.gate.centerX            # 主通道 X（1920 @ N=15）
$EXIT_Y0         = [double]$plan.exit.triggerY0          # 出口触发区南界（4060 @ N=15）
$EXIT_Y1         = [double]$plan.exit.triggerY1          # 出口触发区北界（4300 @ N=15）
$EXIT_Y_STOP     = $EXIT_Y1 - 260                         # 到达出口判定 Y（4040 @ N=15）

# 经验偏移量（原脚本实测得出，与几何基准无关）
$DETOUR_OFFSET   = 180                                   # 东绕横向偏移（2100-1920）
$LANE_TOL        = 55                                    # 回主路中线的 X 容差（1920±55）

$DETOUR_X        = $LANE + $DETOUR_OFFSET                # 2100 @ N=15
# 北行需越过中央触发区北缘再转向西；余量 460 与原硬编码 2700 对齐（中央北缘 2240 @ N=15）
$CENTER_NORTH_Y  = [double]$plan.center.panicMax[1]
$BACK_Y          = $CENTER_NORTH_Y + 460                 # 2700 @ N=15
$PHASE3_X        = $LANE + 40                            # 1960 @ N=15（主通道中线之东 40，越过即算归位）

Write-Host ("route: lane={0} exitY0={1} exitY1={2} stopY={3} detourX={4} backY={5} tol={6} movers={7}" -f $LANE, $EXIT_Y0, $EXIT_Y1, $EXIT_Y_STOP, $DETOUR_X, $BACK_Y, $LANE_TOL, $plan.movers.Count)

# 键鼠注入层。Tap/Down/Up 的参数是 (虚拟键码 VK, 扫描码 sc) 成对出现。
# 两个都要给：只给 VK 在某些布局/远程会话下不生效。
# 常用对照：
#   W=0x57/0x11  A=0x41/0x1E  S=0x53/0x1F  D=0x44/0x20
#   P=0x50/0x19（getpos）   1=0x31/0x02   2=0x32/0x03   4=0x34/0x05
#   L=0x4C/0x26（setang 0 90 0，校正视角）   K=0x4B/0x25（probe.cfg 里关 Boss）
#   空格=0x20/0x39  回车=0x0D/0x1C
Add-Type @"
using System;using System.Runtime.InteropServices;
public class SmartRun {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(110); }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void Look(int dx){ mouse_event(1, unchecked((uint)dx), 0, 0, UIntPtr.Zero); }
}
"@

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

function Cap([string]$name) {
  try {
    $bmp = New-Object System.Drawing.Bitmap 1280,720
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen(0,0,0,0,[System.Drawing.Size]::new(1280,720))
    $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
  } catch {
    Write-Host ("capture_skip: " + $_.Exception.Message)
  }
}

function Pose {
  [SmartRun]::Tap(0x50,0x19) # P = getpos
  Start-Sleep -Milliseconds 350
  $tail = Get-Content $log -Tail 30 -ErrorAction SilentlyContinue
  $line = $tail | Select-String -Pattern 'setpos (-?\d+\.\d+) (-?\d+\.\d+) (-?\d+\.\d+);setang (-?\d+\.\d+) (-?\d+\.\d+)' | Select-Object -Last 1
  if (-not $line) { return $null }
  $m = [regex]::Match($line.Line, 'setpos (-?\d+\.\d+) (-?\d+\.\d+) (-?\d+\.\d+);setang (-?\d+\.\d+) (-?\d+\.\d+)')
  if (-not $m.Success) { return $null }
  return [pscustomobject]@{ X=[double]$m.Groups[1].Value; Y=[double]$m.Groups[2].Value; Z=[double]$m.Groups[3].Value; Pitch=[double]$m.Groups[4].Value; Yaw=[double]$m.Groups[5].Value }
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -Force -ErrorAction SilentlyContinue
Start-Process -FilePath "C:\Program Files (x86)\Steam\Steam.exe" -ArgumentList @(
  # -allow_point_servercommand always：L4D2 默认禁止 point_servercommand 执行
  # changelevel / map 这类"换图"命令（只允许改 cvar）。出口逻辑依赖它换到 credits，
  # 不加这个参数时 echo MAZE_EXIT_TOUCH 能打出来、changelevel 却静默失败，
  # 表现为 exit_touched=true 但 changelevel=false、脚本卡在原地不退出。
  '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always',
  '+sv_cheats','1','+exec','probe.cfg','+map',$Map,'coop'
) | Out-Null

$loaded = $false
for ($i = 0; $i -lt 160; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $tail = Get-Content $log -Tail 25 -ErrorAction SilentlyContinue | Out-String
    if ($tail -match ('Map: ' + $Map)) { $loaded = $true; break }
  }
}
Write-Host ("loaded={0} after {1}s" -f $loaded, [math]::Round($i * 0.5, 1))
Start-Sleep -Seconds 7

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { throw "game process not found" }
[SmartRun]::ShowWindow($p.MainWindowHandle,9) | Out-Null
[SmartRun]::SetWindowPos($p.MainWindowHandle,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[SmartRun]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 1
[SmartRun]::SetCursorPos(640,360)
[SmartRun]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
[SmartRun]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
[SmartRun]::Tap(0x0D,0x1C)
[SmartRun]::Tap(0x4C,0x26) # L = setang 0 90 0，作为测试基线
Start-Sleep -Milliseconds 700
Cap "01_start.png"

# 自动验收关闭 Boss（Tank+Witch）：本脚本没有战斗逻辑，被 Boss 打死就测不到出口。
# K 键在 probe.cfg 里绑成 ent_fire maze_boss_trigger Disable + kill 掉两个刷怪点。
# 人类游玩不受影响——这是测试脚本单方面动作，地图本身默认 Boss 是开的。
Start-Sleep -Milliseconds 400
[SmartRun]::Tap(0x4B,0x25)
Start-Sleep -Milliseconds 800

# ---- 状态机：五个 phase，W 全程按住，靠 A/D 侧移修正 ----
#   phase 0  直冲北（默认态）。连续 2 步 Y 几乎不动 → 判定卡住，转 1
#   phase 1  东绕：按 D 往东，直到 X > DETOUR_X（越过东侧障碍）→ 转 2
#   phase 2  继续北，直到 Y > BACK_Y（越过中央尸潮区北缘）→ 转 3
#   phase 3  西回主路：按 A 往西，直到 X < PHASE3_X（回到主通道中线附近）→ 转 4
#   phase 4  北出口，同时做 X 纠偏：偏出 LANE±LANE_TOL 就用 A/D 拉回来
#
# 为什么绕这么一圈：主通道中段有中央尸潮触发区和活动墙，直线往北会被挡住；
# 先往东绕开障碍再折回中线，是实机实测唯一能稳定走通的固定路径。
# 改迷宫几何后这套路线的阈值会失效 —— 阈值全部来自 route.json，换图会自动平移，
# 但如果连"东绕"这个策略本身都不成立（比如东侧被封），就得重新设计路线。
$phase = 0
$lastY = -99999
$stuck = 0
$changed = $false
$sideToggle = 0
[SmartRun]::Tap(0x31,0x02)
Start-Sleep -Milliseconds 250
[SmartRun]::Down(0x57,0x11)

for ($step = 0; $step -lt 320; $step++) {
  $pose = Pose
  if ($pose) {
    if ($pose.Y -gt $EXIT_Y_STOP) { break }
    if ([math]::Abs($pose.Y - $lastY) -lt 6) { $stuck++ } else { $stuck = 0 }
    $lastY = $pose.Y
    Write-Host ("step={0} phase={1} pos=({2},{3}) yaw={4} stuck={5}" -f $step, $phase, [math]::Round($pose.X), [math]::Round($pose.Y), [math]::Round($pose.Yaw), $stuck)

    if ($phase -eq 0 -and $stuck -ge 2) {
      $phase = 1
      [SmartRun]::Tap(0x32,0x03) # 东
      Start-Sleep -Milliseconds 250
      Write-Host 'phase -> east detour'
    } elseif ($phase -eq 1 -and $pose.X -gt $DETOUR_X) {
      $phase = 2
      [SmartRun]::Tap(0x31,0x02) # 北
      Start-Sleep -Milliseconds 250
      Write-Host 'phase -> north after detour'
    } elseif ($phase -eq 2 -and $pose.Y -gt $BACK_Y) {
      $phase = 3
      [SmartRun]::Tap(0x34,0x05) # 西
      Start-Sleep -Milliseconds 250
      Write-Host 'phase -> west back to spine'
    } elseif ($phase -eq 3 -and $pose.X -lt $PHASE3_X) {
      $phase = 4
      [SmartRun]::Tap(0x31,0x02) # 北
      Start-Sleep -Milliseconds 250
      Write-Host 'phase -> north to exit'
    } elseif ($phase -eq 4 -and [math]::Abs($pose.X - $LANE) -gt $LANE_TOL) {
      $corr = if ($pose.X -lt $LANE) { @(0x44,0x20) } else { @(0x41,0x1E) }
      [SmartRun]::Down($corr[0],$corr[1])
      Start-Sleep -Milliseconds 200
      [SmartRun]::Up($corr[0],$corr[1])
    }
  }

  if ($stuck -ge 3) {
    [SmartRun]::Up(0x57,0x11)
    [SmartRun]::Down(0x53,0x1F)
    Start-Sleep -Milliseconds 360
    [SmartRun]::Up(0x53,0x1F)
    $strafe = if ($sideToggle++ % 2 -eq 0) { @(0x41,0x1E) } else { @(0x44,0x20) }
    [SmartRun]::Down($strafe[0],$strafe[1])
    Start-Sleep -Milliseconds 550
    [SmartRun]::Up($strafe[0],$strafe[1])
    [SmartRun]::Tap(0x20,0x39)
    [SmartRun]::Down(0x57,0x11)
    $stuck = 0
  }

  if (($step % 9) -eq 0) { [SmartRun]::Tap(0x01,0x00) }
  if (($step % 17) -eq 0) { [SmartRun]::Tap(0x02,0x00) }
  if (($step % 24) -eq 0) { [SmartRun]::Tap(0x52,0x13) }
  if (($step % 30) -eq 0) { [SmartRun]::Tap(0x45,0x12) }
  if (($step % 20) -eq 0) { Cap ("walk_{0:D2}.png" -f $step) }
  Start-Sleep -Milliseconds 160

  $tail = Get-Content $log -Tail 30 -ErrorAction SilentlyContinue | Out-String
  # 增量搬运：只把上次读完之后新增的字节追加到累积副本，避免 O(轮数×全文) 的写法。
  # 引擎换关时会把 console.log 截断重写，此时长度变小 —— 那就当作"新文件从头读"。
  if (Test-Path $log) {
    try {
      $fs = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
      try {
        $len = $fs.Length
        if ($len -lt $script:logRead) { $script:logRead = 0 }
        if ($len -gt $script:logRead) {
          [void]$fs.Seek($script:logRead, 'Begin')
          $buf = New-Object byte[] ($len - $script:logRead)
          [void]$fs.Read($buf, 0, $buf.Length)
          [IO.File]::AppendAllText($logAll, [Text.Encoding]::UTF8.GetString($buf))
          $script:logRead = $len
        }
      } finally { $fs.Dispose() }
    } catch { }
  }
  if ($tail -match 'Host_Changelevel') { $changed = $true; break }
}

Cap "02_end.png"
[SmartRun]::Up(0x57,0x11) # 结束释放前进，避免残留按键
if (-not $changed) {
  $tail = Get-Content $log -Tail 80 -ErrorAction SilentlyContinue | Out-String
  if ($tail -match 'Host_Changelevel|MAZE_EXIT_TOUCH') { $changed = $true }
}
Write-Host ("exit_triggered={0}" -f $changed)
# 把日志读成纯文本再统计：Select-String 的输出是 MatchInfo 对象，直接 -match 不可靠
# 报告读累积副本（含换关前后全部日志），而不是只读换关后被清空重写的 console.log
if (Test-Path $log) {
  try { [IO.File]::AppendAllText($logAll, [IO.File]::ReadAllText($log)); } catch { }
}
$logText = if (Test-Path $logAll) { [IO.File]::ReadAllText($logAll) } else { '' }
$evLines = @([regex]::Matches($logText, 'MAZE_[A-Z_]+') | ForEach-Object { $_.Value })
$evLines | Select-Object -Last 8 | ForEach-Object { Write-Host $_ }

# ---- 验收报告：把"这轮到底测到了什么"落成一份结构化结果 ----
# 为什么要有它：以前成败只能靠人翻 console.log 猜（exit_triggered=True 也可能
# 是被 ent_fire 伪造的）。这里固定记录 触发/关卡/结论 三层事实，任何一轮跑完
# 都能直接判定，不需要复读日志。
$rep = [ordered]@{
  time         = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
  map          = $Map
  exit_touched = ($evLines -match 'MAZE_EXIT_TOUCH').Count -gt 0
  # 注意：Host_Changelevel 不是 MAZE_ 前缀，不能在 $evLines 上匹配（那是专门抽 MAZE_* 的），
  # 必须回原文 $logText 里找。这一处写错过一次，导致 changelevel 恒为 false、pass 永远不通过。
  changelevel  = $logText.Contains('Host_Changelevel')
  spawned      = @($evLines | Where-Object { $_ -match 'MAZE_SPAWN_(START|MANUAL)' }).Count
  center_panic = ($evLines -match 'MAZE_CENTER_PANIC').Count -gt 0
  boss_trigger = ($evLines -match 'MAZE_BOSS_TRIGGER').Count -gt 0
  boss_tank    = ($evLines -match 'MAZE_BOSS_TANK').Count -gt 0
  boss_witch   = ($evLines -match 'MAZE_BOSS_WITCH').Count -gt 0
  gas_added    = @($evLines | Where-Object { $_ -match 'MAZE_GAS_ADDED' }).Count
  gate_open    = ($evLines -match 'MAZE_GATE_OPEN').Count -gt 0
  trap_armed   = ($evLines -match 'MAZE_TRAP_ARMED').Count -gt 0
}
# 结论只看"出口链路"：走到 trigger 且真的换关，才算通过；只走到不算
$rep['pass'] = ($rep.exit_touched -and $rep.changelevel)

$repPath = Join-Path $root 'reports\smart_run\verify_report.json'
($rep | ConvertTo-Json -Depth 4) | Set-Content $repPath -Encoding UTF8
Write-Host ("report => {0}" -f $repPath)
Write-Host ("PASS={0}" -f $rep.pass)

# 验收/测试结束后自动关闭游戏，避免 Steam 窗口残留
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Write-Host ("game_closed={0}" -f (-not [bool](Get-Process left4dead2 -ErrorAction SilentlyContinue)))

