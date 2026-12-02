# ===========================================================================
# play_maze_walk.ps1 —— 迷宫自动走图（"先转身、再直走"版）
# ===========================================================================
# 这一版和上一版的根本区别：
#   上一版：视角永远朝北，靠 WASD 的"相对方向"横着挪 ——
#           A/D 侧移比 W 前进慢，而且一撞墙就变成原地顶墙，
#           所以看起来"一顿一顿、不会拐弯"。
#   这一版：每次要走一段之前，先用 setang 把**身体**转到那一段的绝对朝向，
#           然后只按 W 一直往前走。到拐点先转身再走，撞墙的情况从源头消失。
#           A/D 只在横向偏差超过 34 时做一次短促修正，不再当主推进手段。
#
# 路线来源：maps\maze_ascent.walkplan.json（由 tool\make_walk_plan.py 用 VMF
# 实心几何算出来）。主线 x=2432 在 y≈4564~4648 被发电机按钮 maze_generator_2
# 堵住，右侧 2448~3824 才是通的，所以计划是：
#   N 4518 → E 2478 → N 4698 → W 2432 → N 5010
# 也就是"提前换道绕过按钮，过了按钮再回中线过 96 宽的闸门"。
#
# 输出：
#   reports\walk_ascent_run\01_start.png / leg_NN.png / 99_exit.png
#   reports\walk_ascent_run\console_accum.log
#   reports\walk_ascent_run\walk_report.json
# ===========================================================================
param([string]$Map = 'maze_ascent')

trap {
  Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
  Write-Host ("script_error: " + $_)
  break
}

$root  = "C:\Users\<user>\Documents\agent-workspace\default-workspace"
$dir   = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$log   = Join-Path $dir "left4dead2\console.log"
$shots = Join-Path $root "reports\walk_ascent_run"
New-Item -ItemType Directory -Force -Path $shots | Out-Null

# ---------------- 1. 读绕行计划 ----------------
$planFile = Join-Path $root 'maps\maze_ascent.walkplan.json'
if (-not (Test-Path $planFile)) { throw ("缺少 walkplan.json，先跑 tool\make_walk_plan.py：" + $planFile) }
$plan = Get-Content $planFile -Raw -Encoding UTF8 | ConvertFrom-Json
$legs = @($plan.legs)
Write-Host ("walkplan: {0} 段，参考中线 x={1}，余量 {2}" -f $legs.Count, $plan.refX, $plan.clearance)
foreach ($l in $legs) { Write-Host ("  plan {0} -> ({1}, {2})" -f $l.dir, $l.to[0], $l.to[1]) }

# 触发区：从 route.json 拿，终点判定要用
$routeFile = Join-Path $root 'maps\maze_ascent.route.json'
if (-not (Test-Path $routeFile)) { throw ("缺少 route.json：" + $routeFile) }
$route = Get-Content $routeFile -Raw -Encoding UTF8 | ConvertFrom-Json
$TRIG_Y0 = 0.0

# ---------------- 2. 键鼠注入 ----------------
# 键码：W=0x57/0x11  A=0x41/0x1E  S=0x53/0x1F  D=0x44/0x20
#       P=0x50/0x19(getpos)  V=0x56/0x2F(sv_cheats)  B=0x42/0x30(god)
#       E=0x45/0x12(+use)    Enter=0x0D/0x1C
#       n=0x4E/0x31(朝北90)  m=0x4D/0x32(朝东0)  o=0x4F/0x18(朝西180)  q=0x51/0x10(朝南270)
if (-not ([System.Management.Automation.PSTypeName]'WalkRun').Type) {
Add-Type @"
using System;using System.Runtime.InteropServices;
public class WalkRun {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);

  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(90); }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }

  // 强行把游戏窗口抢到前台：豆包窗口在前台时，系统会拦掉普通的 SetForegroundWindow。
  // 这里的做法是把当前前台线程和本线程 AttachThreadInput 之后再抢，绕过前台锁。
  public static void ForceForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow();
    uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid);
    uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9);
    BringWindowToTop(h);
    SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
  public static bool IsForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow();
    return fg == h;
  }
}
"@
}

Add-Type -AssemblyName System.Drawing

function Cap([string]$name) {
  try {
    $bmp = New-Object System.Drawing.Bitmap 1280,720
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280, 720))
    $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
  } catch { Write-Host ("capture_skip: " + $_.Exception.Message) }
}

# 开图前硬流程：先看 console 有没有刷屏错误，再开始按键。
function CheckConsole([string]$tag) {
  if (-not (Test-Path $log)) { Write-Host ("CONSOLE[{0}] 日志尚未生成" -f $tag); return }
  $text = [IO.File]::ReadAllText($log)
  $unknown = ([regex]::Matches($text, 'Unknown command')).Count
  $invalid = ([regex]::Matches($text, 'Invalid ')).Count
  $errN    = ([regex]::Matches($text, 'ERROR')).Count
  $world   = ([regex]::Matches($text, 'into world')).Count
  Write-Host ("CONSOLE[{0}] unknown={1} invalid={2} error={3} intoWorld={4}" -f $tag, $unknown, $invalid, $errN, $world)
  if ($unknown -gt 8) { Write-Host "  WARN: cfg 里有非 ASCII 注释或坏绑定在刷屏" }
  if ($invalid -gt 0) { Write-Host "  WARN: 有实体落点非法（刷怪 / 武器点落在墙里）" }
  if ($world -gt 0)   { Write-Host "  WARN: 出现过 setpos into world，玩家被塞进实体" }
}

# 读坐标：按 p（chain.cfg 绑了 getpos），按文件字节偏移增量解析新行，
# 不会把"站着不动时 setpos 不变"当成没读到。
$script:logPos = -1
# 上一次读到的坐标。用来判断"相邻两次读数之间是否发生位移突变"（被传送 / 重生 / 掉图）。
# 必须跨 Leg 保留：如果只在某一腿内部记录，腿与腿交界处的传送就抓不到。
$script:prevJumpPose = $null
$script:prevJumpTime = $null
# 逐周期轨迹：记录每次读数时的位置、剩余前进量、按住时长、距上次读数的间隔。
# 跑完导成 csv，用来反推玩家真实步行速度，把上面 205 这个常数校准准。
$script:trace = New-Object System.Collections.ArrayList
$script:curLeg = 0
function Pose {
  [WalkRun]::Tap(0x50, 0x19)
  for ($try = 0; $try -lt 3; $try++) {
    Start-Sleep -Milliseconds 100
    if (-not (Test-Path $log)) { continue }
    $fi = Get-Item $log -ErrorAction SilentlyContinue
    if (-not $fi) { continue }
    if ($script:logPos -lt 0) { $script:logPos = $fi.Length }
    if ($fi.Length -le $script:logPos) { continue }
    $fs = $null; $chunk = ''
    try {
      $len = [int]($fi.Length - $script:logPos)
      $fs = [IO.File]::Open($log, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
      [void]$fs.Seek($script:logPos, [IO.SeekOrigin]::Begin)
      $buf = New-Object byte[] $len
      $read = $fs.Read($buf, 0, $len)
      $chunk = [Text.Encoding]::UTF8.GetString($buf, 0, $read)
      $script:logPos += $read
    } catch { } finally { if ($fs) { $fs.Dispose() } }
    $ms = [regex]::Matches($chunk, 'setpos (-?\d+\.\d+) (-?\d+\.\d+) (-?\d+\.\d+);setang (-?\d+\.\d+) (-?\d+\.\d+)')
    if ($ms.Count -eq 0) { continue }
    $m = $ms[$ms.Count - 1]
    return [pscustomobject]@{
      X = [double]$m.Groups[1].Value
      Y = [double]$m.Groups[2].Value
      Z = [double]$m.Groups[3].Value
      Pitch = [double]$m.Groups[4].Value
      Yaw = [double]$m.Groups[5].Value
    }
  }
  return $null
}

# ---------------- 3. 转向与直行 ----------------
# 世界朝向：Source 里 yaw=0 朝东(+X)，90 朝北(+Y)，180 朝西(-X)，270 朝南(-Y)
function YawOf([string]$d) {
  switch ($d) { 'N' { 90 } 'E' { 0 } 'W' { 180 } 'S' { 270 } default { 90 } }
}

function FaceYaw([double]$yaw) {
  switch ([int]$yaw) {
    90  { [WalkRun]::Tap(0x4E, 0x31) }   # n -> setang 0 90 0
    0   { [WalkRun]::Tap(0x4D, 0x32) }   # m -> setang 0 0 0
    180 { [WalkRun]::Tap(0x4F, 0x18) }   # o -> setang 0 180 0
    270 { [WalkRun]::Tap(0x51, 0x10) }   # q -> setang 0 270 0
  }
  Start-Sleep -Milliseconds 120
}

function YawErr([double]$a, [double]$b) {
  $d = ($a - $b) % 360
  if ($d -gt 180) { $d -= 360 }
  if ($d -lt -180) { $d += 360 }
  return $d
}

# 转身并核对：转完读一次 yaw/pitch，偏超过 12 度（俯仰 8 度）就再转一次，最多 4 次
# 【11-20 补】原来只校验 yaw，不校验 pitch。而脚本开头 SetCursorPos(640,360) 会
# 让游戏把视角拽成低头 60 多度（窗口模式下鼠标是绝对定位），结果人虽然朝北，
# 却是一路"盯着地板"走完全程——视觉上就是"看着太呆"。setang 0 xx 0 同时会把
# pitch 归零，所以这里把 pitch 也纳入校验条件。
function FaceAndVerify([double]$yaw) {
  for ($i = 0; $i -lt 4; $i++) {
    $p = Pose
    if ($p -and ([math]::Abs((YawErr $p.Yaw $yaw)) -le 12) -and ([math]::Abs($p.Pitch) -le 8)) { return $true }
    FaceYaw $yaw
  }
  return $false
}

function HoldW([int]$ms) {
  [WalkRun]::Down(0x57, 0x11)
  Start-Sleep -Milliseconds $ms
  [WalkRun]::Up(0x57, 0x11)
  Start-Sleep -Milliseconds 20
}

function HoldS([int]$ms) {
  [WalkRun]::Down(0x53, 0x1F)
  Start-Sleep -Milliseconds $ms
  [WalkRun]::Up(0x53, 0x1F)
  Start-Sleep -Milliseconds 20
}

function HoldE([int]$ms) {
  [WalkRun]::Down(0x45, 0x12)
  Start-Sleep -Milliseconds $ms
  [WalkRun]::Up(0x45, 0x12)
  Start-Sleep -Milliseconds 20
}

# 走一条轴对齐的腿：**全程按住 W 连续前进**，边走边读坐标。
# 【11-20 重写 · 解决"一顿一顿"】
# 旧版是"按 2 秒 → 松开 → 读坐标（150~400ms）→ 再按回去"，每 2 秒就有一次空档，
# 人物一冲一停，这就是用户说的"移动一顿一顿、看着太呆"。
# 新版只在这两种情况下松开 W：
#   ① 快到终点（剩余 <110）→ 松开，用**实测速度**算一次精确补步，落点误差 <±40
#   ② 横向偏差 >34 → 松开、短促横移、立刻按回（不是主推进手段）
# 其余时间键一直压着，速度连续，观感是一路小跑而不是走走停停。
# 卡住判定也改了：按住 W 但连续 1.3 秒位移 <20 才算 blocked（不再用"两轮位移<28"，
# 那个判据在按键偶尔丢帧时会误报——上一轮 y=2523 那次假警报就是这么来的）。
function Leg([string]$dir, [double]$tx, [double]$ty, [int]$maxSec = 34) {
  $yaw = YawOf $dir
  $faced = FaceAndVerify $yaw
  if (-not $faced) { Write-Host ("WARN: 转身没确认成功 dir={0} yaw={1}" -f $dir, $yaw) }

  $t0 = Get-Date
  $last = $null
  $prevPose = $null
  $prevTime = $null
  $estSpeed = 200.0          # 滚动估计的行走速度（单位/秒），末端补步要用
  $lastMoveTime = $null
  $held = $false

  try {
    [WalkRun]::Down(0x57, 0x11)
    $held = $true

    while ($true) {
      $p = Pose
      if (-not $p) { continue }
      $last = $p

      # 朝向意外漂移（被击退 / 被感染者撞）→ 先纠回
      if ([math]::Abs((YawErr $p.Yaw $yaw)) -gt 20) { FaceYaw $yaw }

      # ---- 坐标突变保护：只看相邻两次读数的位移，阈值按 dt 缩放 ----
      $now = Get-Date
      $dt = if ($script:prevJumpTime) { ($now - $script:prevJumpTime).TotalSeconds } else { 0 }
      if ($script:prevJumpPose) {
        $allowed = [math]::Max(700.0, 260.0 * $dt + 220.0)
        $jump = [math]::Sqrt([math]::Pow($p.X - $script:prevJumpPose.X, 2) + [math]::Pow($p.Y - $script:prevJumpPose.Y, 2))
        if ($jump -gt $allowed) { return @($false, $p, 'anomaly') }
      }
      $script:prevJumpPose = $p
      $script:prevJumpTime = $now
      if ($p.X -lt -700 -or $p.X -gt 5800 -or $p.Y -lt -900 -or $p.Y -gt 5900) { return @($false, $p, 'anomaly') }

      # ---- 用相邻读数的位移/时间更新速度估计（剔除异常跳变）----
      $ds = 0.0
      if ($prevPose -and $prevTime) {
        $dts = ($now - $prevTime).TotalSeconds
        $ds = [math]::Sqrt([math]::Pow($p.X - $prevPose.X, 2) + [math]::Pow($p.Y - $prevPose.Y, 2))
        if ($dts -gt 0.05 -and $ds -lt 900) {
          $inst = $ds / $dts
          if ($inst -gt 60 -and $inst -lt 330) { $estSpeed = 0.75 * $estSpeed + 0.25 * $inst }
        }
      }
      $prevPose = $p
      $prevTime = $now

      # ---- 到达判定（容差 55：航点不是墙，留点余量，下一腿会横向纠偏）----
      $dx = $tx - $p.X
      $dy = $ty - $p.Y
      if ([math]::Abs($dx) -lt 55 -and [math]::Abs($dy) -lt 55) { return @($true, $p, 'ok') }

      $rad = $yaw * [math]::PI / 180.0
      $f = $dx * [math]::Cos($rad) + $dy * [math]::Sin($rad)   # 朝向还剩多少
      $r = $dx * [math]::Sin($rad) - $dy * [math]::Cos($rad)   # 右向偏差

      if ($f -lt 0) { return @($false, $p, 'overshoot') }
      if ((($now - $t0).TotalSeconds) -gt $maxSec) { return @($false, $p, 'timeout') }

      [void]$script:trace.Add([pscustomobject]@{
        leg = $script:curLeg; dir = $dir; x = [math]::Round($p.X); y = [math]::Round($p.Y)
        f = [math]::Round($f); ms = 0; dt = [math]::Round($dt, 2); yaw = [math]::Round($p.Yaw)
        v = [math]::Round($estSpeed)
      })

      # ---- ① 横向偏差：松开 W → 短促横移 → 立刻按回 ----
      if ([math]::Abs($r) -gt 34) {
        if ($held) { [WalkRun]::Up(0x57, 0x11); $held = $false; Start-Sleep -Milliseconds 60 }
        $msLat = [int]([math]::Min(340, [math]::Max(80, ([math]::Abs($r) / [math]::Max(120.0, $estSpeed)) * 1000)))
        $lk0 = if ($r -gt 0) { 0x44 } else { 0x41 }   # D=右  A=左
        $lk1 = if ($r -gt 0) { 0x20 } else { 0x1E }
        [WalkRun]::Down($lk0, $lk1); Start-Sleep -Milliseconds $msLat; [WalkRun]::Up($lk0, $lk1)
        Start-Sleep -Milliseconds 50
        [WalkRun]::Down(0x57, 0x11); $held = $true
        $lastMoveTime = Get-Date
        continue
      }

      # ---- ② 快到终点：松开 W，**微步收敛**（每次只走剩余距离的 55%，回到循环顶部重测）----
      # 【11-20 再修】上一版这里是"算一次补步时长就 return"，短腿（比如绕按钮时
      # 只有 45 单位的横移）会被一次补步冲过头：目标 2432 停在 2391，重试还越跑越偏。
      # 改成收敛式：一次只走一半多，走完重新读坐标再判断，2~3 步就能落到 ±55 内。
      if ($f -lt 130) {
        if ($held) { [WalkRun]::Up(0x57, 0x11); $held = $false }
        Start-Sleep -Milliseconds 110
        $q = Pose
        if (-not $q) { continue }
        $qx = $tx - $q.X; $qy = $ty - $q.Y
        if ([math]::Abs($qx) -lt 55 -and [math]::Abs($qy) -lt 55) { return @($true, $q, 'ok') }
        $qf = $qx * [math]::Cos($rad) + $qy * [math]::Sin($rad)
        if ($qf -lt 0) { return @($false, $q, 'overshoot') }
        $msFin = [int]([math]::Min(700, [math]::Max(60, ($qf / [math]::Max(120.0, $estSpeed)) * 1000.0 * 0.55)))
        [void]$script:trace.Add([pscustomobject]@{
          leg = $script:curLeg; dir = $dir; x = [math]::Round($q.X); y = [math]::Round($q.Y)
          f = [math]::Round($qf); ms = $msFin; dt = 0; yaw = [math]::Round($q.Yaw)
          v = [math]::Round($estSpeed)
        })
        [WalkRun]::Down(0x57, 0x11); Start-Sleep -Milliseconds $msFin; [WalkRun]::Up(0x57, 0x11)
        Start-Sleep -Milliseconds 90
        continue
      }

      # ---- ③ 卡住检测：按住 W 却 1.3 秒没挪窝 ----
      if ($ds -gt 20 -or -not $lastMoveTime) { $lastMoveTime = $now }
      elseif ((($now - $lastMoveTime).TotalSeconds) -gt 1.3) { return @($false, $p, 'blocked') }
    }
  } finally {
    # 无论正常返回还是异常中止，都必须把 W 松开，否则人物会一直往前冲
    if ($held) { [WalkRun]::Up(0x57, 0x11) }
  }
}

# ---------------- 4. 启动游戏 ----------------
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
for ($w = 0; $w -lt 16; $w++) {
  if (-not (Get-Process left4dead2 -ErrorAction SilentlyContinue)) { break }
  Start-Sleep -Milliseconds 250
}
if (Get-Process left4dead2 -ErrorAction SilentlyContinue) { throw "残留的 left4dead2 进程杀不掉，停止本次测试" }
Remove-Item $log -Force -ErrorAction SilentlyContinue

# 必须走 Steam -applaunch：直接拉 exe 起不来（游戏要 Steam 注入 launch 环境）
Start-Process -FilePath "C:\Program Files (x86)\Steam\Steam.exe" -ArgumentList @(
  '-applaunch', '550', '-game', 'left4dead2',
  '-allow_point_servercommand', 'always', '-novid', '-condebug',
  '+sv_cheats', '1',
  '+exec', 'ascent_test.cfg',
  '+director_no_specials', '1',
  '+map', $Map, 'coop'
) | Out-Null
Write-Host "launch = steam -applaunch 550"

# Steam 云同步失败时会弹“无法同步”模态框，挡住游戏和按键；先点“仍然进行游戏”。
Start-Sleep -Seconds 10
try {
  [WalkRun]::SetCursorPos(1397, 807)
  Start-Sleep -Milliseconds 250
  [WalkRun]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero)
  [WalkRun]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
} catch {}
Start-Sleep -Seconds 3

$loaded = $false
for ($i = 0; $i -lt 200; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 25 -ErrorAction SilentlyContinue | Out-String
    if ($t -match ('Map: ' + $Map)) { $loaded = $true; break }
  }
}
Write-Host ("loaded={0} after {1}s" -f $loaded, [math]::Round($i * 0.4, 1))
Start-Sleep -Seconds 4
CheckConsole 'after_load'

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw "游戏进程没起来" }

# 抢前台：豆包在前台会挡 SetForegroundWindow，所以走 AttachThreadInput 的强抢
[WalkRun]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[WalkRun]::ForceForeground($proc.MainWindowHandle)
Start-Sleep -Milliseconds 600
$fgOK = [WalkRun]::IsForeground($proc.MainWindowHandle)
Write-Host ("foreground={0} hwnd={1}" -f $fgOK, $proc.MainWindowHandle)
if (-not $fgOK) {
  Write-Host "WARN: 游戏窗口没拿到前台，按键可能落到别的窗口；仍继续尝试"
}

[WalkRun]::SetCursorPos(640, 360)
[WalkRun]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero)
[WalkRun]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
[WalkRun]::Tap(0x0D, 0x1C)   # Enter：L4D2 停在"等待输入"，不按不会 spawn
Start-Sleep -Milliseconds 900
[WalkRun]::Tap(0x56, 0x2F)   # v：sv_cheats 1（setang / getpos 都要它）
Start-Sleep -Milliseconds 350
[WalkRun]::Tap(0x42, 0x30)   # b：god（自动走图不躲地刺、不扛 Tank，否则倒地爬行像"走不通"）
Start-Sleep -Milliseconds 350
[WalkRun]::Tap(0x54, 0x14)   # t：director_stop + z_common_limit 0 + sb_stop，保证自动验收可重复
Start-Sleep -Milliseconds 700
[void](FaceAndVerify 90)     # 先摆正朝北
Cap "01_start.png"

# ---------------- 5. 按计划逐段走 ----------------
$legLog = New-Object System.Collections.ArrayList
$turns = 0
$blocked = 0
$anomaly = $false
$failedLeg = -1
$prevDir = ''

$base = Pose
if ($base) { Write-Host ("start pos=({0},{1},{2}) yaw={3}" -f [math]::Round($base.X), [math]::Round($base.Y), [math]::Round($base.Z), [math]::Round($base.Yaw)) }

for ($k = 0; $k -lt $legs.Count; $k++) {
  $leg = $legs[$k]
  $script:curLeg = $k + 1
  $dir = [string]$leg.dir
  $tx = [double]$leg.to[0]
  $ty = [double]$leg.to[1]
  if ($prevDir -and $dir -ne $prevDir) { $turns++ }
  $prevDir = $dir

  Write-Host ("leg {0}/{1} dir={2} -> ({3}, {4})" -f ($k + 1), $legs.Count, $dir, [math]::Round($tx), [math]::Round($ty))
  $res = Leg $dir $tx $ty 36
  $ok = $res[0]; $pose = $res[1]; $state = $res[2]

  if ($state -eq 'anomaly') {
    $anomaly = $true
    Write-Host ("ANOMALY at leg {0} dir={1} pos=({2},{3}) -> 相邻读数位移突变，判定被传送/掉图，立即中止" -f ($k + 1), $dir, [math]::Round($pose.X), [math]::Round($pose.Y))
    break
  }

  # 脱困：不转身乱试、不 noclip 穿墙。按失败类型分开处理——
  #   ① overshoot（冲过头）：反向小退一步，立刻重走。短腿绝对不能用"后退 520ms+横移"，越弄越偏。
  #   ② 离目标已经不远（<220）：不后退，直接重走，Leg 内部会微步收敛。
  #   ③ 真被挡住：退半步 + 小横移把人从角上挪开，再重走同一条腿。
  if (-not $ok) {
    $blocked++
    Cap ("blocked_leg{0}.png" -f ($k + 1))
    $remain = if ($pose) { [math]::Sqrt([math]::Pow($pose.X - $tx, 2) + [math]::Pow($pose.Y - $ty, 2)) } else { 9999 }
    Write-Host ("leg {0} 未通过（state={1} pos={2},{3} 剩余{4}）-> 按类型脱困" -f ($k + 1), $state, [math]::Round($pose.X), [math]::Round($pose.Y), [math]::Round($remain))
    for ($r = 0; $r -lt 2 -and -not $ok; $r++) {
      $backDir = switch ($dir) { 'N' { 'S' } 'S' { 'N' } 'E' { 'W' } 'W' { 'E' } }
      if ($state -eq 'overshoot') {
        # 反向小退：距离按剩余量算，最多 500ms，够回到目标点就行
        [void](FaceAndVerify (YawOf $backDir))
        $msBack = [int]([math]::Min(500, [math]::Max(90, ($remain / 180.0) * 1000.0 * 0.8)))
        HoldW $msBack
        Start-Sleep -Milliseconds 80
        Write-Host ("  冲过头 -> 反向退 {0}ms 后重走" -f $msBack)
      } elseif ($remain -lt 220) {
        # 短腿：只做一次很小的侧向让位，不再后退，然后重走
        $sideK0 = if (($r % 2) -eq 0) { 0x41 } else { 0x44 }
        $sideK1 = if (($r % 2) -eq 0) { 0x1E } else { 0x20 }
        [WalkRun]::Down($sideK0, $sideK1); Start-Sleep -Milliseconds 260; [WalkRun]::Up($sideK0, $sideK1)
        Start-Sleep -Milliseconds 80
        Write-Host "  距离已近 -> 小侧移 260ms 后重走"
      } else {
        # 长腿被挡：退半步 + 左右交替横移，绕开卡住的角
        [void](FaceAndVerify (YawOf $backDir))
        HoldW 520
        Start-Sleep -Milliseconds 80
        $sideK0 = if (($r % 2) -eq 0) { 0x41 } else { 0x44 }
        $sideK1 = if (($r % 2) -eq 0) { 0x1E } else { 0x20 }
        [WalkRun]::Down($sideK0, $sideK1); Start-Sleep -Milliseconds 420; [WalkRun]::Up($sideK0, $sideK1)
        Start-Sleep -Milliseconds 80
        Write-Host "  被挡住 -> 后退+横移后重试"
      }
      $res = Leg $dir $tx $ty 36
      $ok = $res[0]; $pose = $res[1]; $state = $res[2]
      if ($state -eq 'anomaly') { $anomaly = $true; break }
    }
  }

  $posText = if ($pose) { "{0},{1},{2}" -f [math]::Round($pose.X), [math]::Round($pose.Y), [math]::Round($pose.Z) } else { "?" }
  [void]$legLog.Add([pscustomobject]@{ leg = ($k + 1); dir = $dir; ok = $ok; pos = $posText; state = $state })
  Write-Host ("  -> ok={0} pos={1} state={2}" -f $ok, $posText, $state)

  if (-not $ok) {
    $failedLeg = $k + 1
    Write-Host "腿走不过去，停止后续推进（不再硬顶）"
    break
  }

  # 每段结束按一次 E：普通段顺手捡物资；带 action=E 的段用来按发电机
  $hasAction = $leg.PSObject.Properties.Name -contains 'action'
  if ($hasAction -and [string]$leg.action -eq 'E') {
    [void](FaceAndVerify -90)  # 按钮在角色南侧，朝南才能把 use 射线打上去
    HoldW 320                 # 先贴近按钮南面，进入 64 单位 use 半径
    Start-Sleep -Milliseconds 100
    HoldE 650
    Start-Sleep -Milliseconds 900
    HoldS 300
    Write-Host ("  action E at leg {0}" -f ($k + 1))
  } else {
    [WalkRun]::Tap(0x45, 0x12)
    Start-Sleep -Milliseconds 60
  }

  # v31：带 wait 的段用于“守点”验收。walk 脚本本身开 god，
  # 这里只是把尸潮/中继站 45 秒计时等过去，不参与战斗判定。
  $hasWait = $leg.PSObject.Properties.Name -contains 'wait'
  if ($hasWait) {
    $waitSec = [int]$leg.wait
    if ($waitSec -gt 0) {
      Write-Host ("  wait {0}s for holdout at leg {1}" -f $waitSec, ($k + 1))
      Start-Sleep -Seconds $waitSec
    }
  }

  # 截图前先把身体转向下一段的朝向。
  # 【11-20 补】原来"走完就拍"，横移腿刚结束人还朝着侧墙，照片里就是一张大砖墙，
  # 看着像撞墙发呆。先转向下一段（Leg 开头会复用这个朝向，不会多转一次），
  # 照片里就是"正要往前走"的样子。
  if (($k % 2) -eq 1) {
    if (($k + 1) -lt $legs.Count) { [void](FaceAndVerify (YawOf ([string]$legs[$k + 1].dir))) }
    Cap ("leg_{0:D2}.png" -f ($k + 1))
  }
}

# ---------------- 6. 山顶收尾 ----------------
$summitReached = $false
if (-not $anomaly -and $failedLeg -lt 0) {
  $summitReached = $true
  Cap "99_summit.png"
  Write-Host "summit safe-room front reached"
  # 门已开：再往北推进 1.2 秒，踩进 y=4480 的出口 trigger，验证 MAZE_EXIT_TOUCH / changelevel credits
  [void](FaceAndVerify 90)
  HoldW 1200
  Start-Sleep -Milliseconds 1500
  Write-Host "exit trigger push done"
}

# ---------------- 7. 收尾判定 ----------------
$logAll = Join-Path $shots "console_accum.log"
if (Test-Path $logAll) { Remove-Item $logAll -Force -ErrorAction SilentlyContinue }
if (Test-Path $log) { Copy-Item $log $logAll -Force -ErrorAction SilentlyContinue }
$logText = if (Test-Path $logAll) { [IO.File]::ReadAllText($logAll) } else { "" }
$ev = @([regex]::Matches($logText, 'MAZE_[A-Z_]+') | ForEach-Object { $_.Value })
$gasAdded    = ($ev | Where-Object { $_ -eq 'MAZE_GAS_ADDED' }).Count
$gateOpened  = ($ev | Where-Object { $_ -eq 'MAZE_GATE_OPEN' }).Count -gt 0
$exitTouched = ($ev | Where-Object { $_ -eq 'MAZE_EXIT_TOUCH' }).Count -gt 0
$changelevel = $logText.Contains('Host_Changelevel')

$rep = [ordered]@{
  time         = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
  map          = $Map
  legs_planned = $legs.Count
  legs_done    = $legLog.Count
  turns        = $turns
  blocked      = $blocked
  failed_leg   = $failedLeg
  anomaly      = $anomaly
  summit_gate  = $summitReached
  gas_added    = $gasAdded
  gate_open    = $gateOpened
  exit_touched = $exitTouched
  changelevel  = $changelevel
  pass         = ((-not $anomaly) -and ($failedLeg -lt 0))
}
$repPath = Join-Path $shots 'walk_report.json'
($rep | ConvertTo-Json -Depth 4) | Set-Content $repPath -Encoding UTF8
Write-Host ("report => " + $repPath)

# 轨迹导出：用来核算真实速度、判断"一顿一顿"到底是按键空档还是真的撞墙
$tracePath = Join-Path $shots 'leg_trace.csv'
if ($script:trace.Count -gt 0) {
  $script:trace | Export-Csv -Path $tracePath -NoTypeInformation -Encoding UTF8
  # 速度反推：相邻两次读数之间的位移 / 间隔。f 是"剩余距离"，不能直接求和，
  # 必须用坐标差算真实位移；跨腿或跳变(>900)的行排除，避免换道和传送污染统计。
  $steps = 0.0; $secs = 0.0
  for ($i = 1; $i -lt $script:trace.Count; $i++) {
    $a = $script:trace[$i - 1]; $b = $script:trace[$i]
    if ($a.leg -ne $b.leg -or $a.dir -ne $b.dir) { continue }
    if ($b.dt -le 0) { continue }
    $d = [math]::Sqrt([math]::Pow($b.x - $a.x, 2) + [math]::Pow($b.y - $a.y, 2))
    if ($d -gt 900) { continue }
    $steps += $d; $secs += $b.dt
  }
  if ($secs -gt 0) {
    Write-Host ("速度反推：实测 {0} 单位位移 / {1} 秒 ≈ {2} 单位/秒（Leg 内部按实测滚动估计，不再用固定常数）" -f [math]::Round($steps), [math]::Round($secs, 1), [math]::Round($steps / $secs, 1))
  }
}
Write-Host ("PASS=" + $rep.pass)

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Write-Host ("game_closed=" + (-not [bool](Get-Process left4dead2 -ErrorAction SilentlyContinue)))
