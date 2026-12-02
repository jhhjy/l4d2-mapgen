# ===========================================================================
# _check_noclip.ps1 —— 站立稳定性探针（验证地图内的"自动截图相机 rig"已彻底拆除）
# ===========================================================================
# 【为什么需要这一支】11-20 之前这张图在 logic_auto 里挂了一套自动取证相机：
#   t=5s noclip / t=7s point_teleport 到 (2432,-200,170) / t=8s setang 18/55
# 结果玩家一进图就被打开 noclip、抬到半空、视线压成俯角，走图脚本按 W 直接
# 以 ~2000 单位/秒穿地板飞出世界（console.log 里 z 一路掉到 -5823）。
# 这一支只做一件事：进图后**一个键都不按**，连续采样 16 秒（覆盖旧 rig 的
# 5s / 7s / 8s / 12s 四个时间点），看玩家是否还老老实实站在出生点。
#
# 判定：
#   合格 = z 稳定在 50~90（出生点地面约 62）、|pitch| < 6、x/y 不变
#   不合格 = z 掉到负数 / pitch 变成十几度以上 / 坐标跑偏
#
# 输出：reports\walk_run\noclip_check.txt、noclip_t0.png、noclip_t16.png
# ===========================================================================
$ErrorActionPreference = 'Stop'

$root  = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$dir   = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log   = Join-Path $dir 'left4dead2\console.log'
$shots = Join-Path $root 'reports\walk_run'
New-Item -ItemType Directory -Force -Path $shots | Out-Null
$out   = Join-Path $shots 'noclip_check.txt'

$report = New-Object System.Collections.ArrayList
function Say([string]$s) { Write-Host $s; [void]$report.Add($s) }

# ---------------- 键鼠注入（与走图脚本同一套） ----------------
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
  public static bool IsForeground(IntPtr h){ return GetForegroundWindow() == h; }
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
  } catch { Say ("capture_skip: " + $_.Exception.Message) }
}

# ---------------- 启动 ----------------
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
for ($w = 0; $w -lt 16; $w++) {
  if (-not (Get-Process left4dead2 -ErrorAction SilentlyContinue)) { break }
  Start-Sleep -Milliseconds 250
}
Remove-Item $log -Force -ErrorAction SilentlyContinue

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch', '550', '-game', 'left4dead2',
  '-allow_point_servercommand', 'always', '-novid',
  '+map', 'maze_alone', 'coop'
) | Out-Null
Say 'launch = steam -applaunch 550 +map maze_alone'

$loaded = $false
for ($i = 0; $i -lt 200; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 25 -ErrorAction SilentlyContinue | Out-String
    if ($t -match 'Map: maze_alone') { $loaded = $true; break }
  }
}
Say ("loaded={0} after {1}s" -f $loaded, [math]::Round($i * 0.4, 1))
Start-Sleep -Seconds 3

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程没起来' }
[WalkRun]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[WalkRun]::ForceForeground($proc.MainWindowHandle)
Start-Sleep -Milliseconds 600
Say ("foreground={0}" -f ([WalkRun]::IsForeground($proc.MainWindowHandle)))

[WalkRun]::SetCursorPos(640, 360)
[WalkRun]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero)
[WalkRun]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
[WalkRun]::Tap(0x0D, 0x1C)   # Enter：L4D2 停在"等待输入"，不按不会 spawn
Start-Sleep -Milliseconds 900

# ---------------- 读坐标（同走图脚本的增量解析） ----------------
$script:logPos = -1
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
      X = [double]$m.Groups[1].Value; Y = [double]$m.Groups[2].Value; Z = [double]$m.Groups[3].Value
      Pitch = [double]$m.Groups[4].Value; Yaw = [double]$m.Groups[5].Value
    }
  }
  return $null
}

# ---------------- 采样 16 秒：覆盖旧 rig 的 5/7/8/12 秒节点 ----------------
# 先等玩家真正 spawn（能读到 setpos 行）再动手：Enter 之后要 1~2 秒才落地，
# 这之前按 n 会被引擎忽略，视角就停在 SetCursorPos 拽出来的俯角上。
$first = $null
for ($i = 0; $i -lt 30; $i++) {
  $first = Pose
  if ($first) { break }
  Start-Sleep -Milliseconds 200
}
if ($first) { Say ("spawn pos=({0},{1},{2}) yaw={3} pitch={4}" -f [math]::Round($first.X), [math]::Round($first.Y), [math]::Round($first.Z), [math]::Round($first.Yaw), [math]::Round($first.Pitch, 1)) }

# 视角归零：n = setang 0 90 0，连按直到 pitch 归零（最多 4 次）
# 这一步之后 pitch 若还变，才真的是地图在下发 setang。
for ($i = 0; $i -lt 4; $i++) {
  $p = Pose
  if ($p -and ([math]::Abs($p.Pitch) -le 8)) { break }
  [WalkRun]::Tap(0x4E, 0x31)
  Start-Sleep -Milliseconds 220
}
Cap 'noclip_t0.png'

Say '=== 站立采样（全程不按任何移动键）==='
Say ('{0,-6} {1,-10} {2,-10} {3,-10} {4,-8} {5,-8}' -f 't(s)', 'x', 'y', 'z', 'pitch', 'yaw')
$samples = New-Object System.Collections.ArrayList
$t0 = Get-Date
for ($s = 0; $s -lt 9; $s++) {
  $p = Pose
  $el = ((Get-Date) - $t0).TotalSeconds
  if ($p) {
    [void]$samples.Add($p)
    Say ('{0,-6} {1,-10} {2,-10} {3,-10} {4,-8} {5,-8}' -f
      [math]::Round($el, 1), [math]::Round($p.X), [math]::Round($p.Y), [math]::Round($p.Z), [math]::Round($p.Pitch, 1), [math]::Round($p.Yaw, 1))
  } else {
    Say ('{0,-6} 读不到坐标（按键可能没打进游戏）' -f [math]::Round($el, 1))
  }
  Start-Sleep -Milliseconds 1500
}
Cap 'noclip_t16.png'

# ---------------- 判定 ----------------
$ok = $true
if ($samples.Count -lt 3) { $ok = $false; Say 'FAIL: 采样成功次数太少，无法判定（按键没进游戏）' }
else {
  $zMin = ($samples | Measure-Object Z -Minimum).Minimum
  $zMax = ($samples | Measure-Object Z -Maximum).Maximum
  $pMax = ($samples | ForEach-Object { [math]::Abs($_.Pitch) } | Measure-Object -Maximum).Maximum
  $xr   = (($samples | Measure-Object X -Maximum).Maximum - ($samples | Measure-Object X -Minimum).Minimum)
  $yr   = (($samples | Measure-Object Y -Maximum).Maximum - ($samples | Measure-Object Y -Minimum).Minimum)
  Say ("范围: z {0}~{1}   |pitch|max={2}   x漂移={3}   y漂移={4}" -f
    [math]::Round($zMin), [math]::Round($zMax), [math]::Round($pMax, 1), [math]::Round($xr), [math]::Round($yr))
  if ($zMin -lt 40) { $ok = $false; Say 'FAIL: z 掉到 40 以下 —— 还在掉出地板' }
  if ($zMax -gt 100) { $ok = $false; Say 'FAIL: z 被抬到 100 以上 —— 还有东西在搬玩家' }
  if ($pMax -gt 6) { $ok = $false; Say 'FAIL: pitch 被改动 —— 还有 setang 在下发' }
  if ($xr -gt 40 -or $yr -gt 40) { $ok = $false; Say 'FAIL: 水平位置被搬动 —— 还有 teleport 在下发' }
}

# ---------------- 控制台侧证据 ----------------
if (Test-Path $log) {
  $text = [IO.File]::ReadAllText($log)
  $noclip = ([regex]::Matches($text, 'noclip')).Count
  $into   = ([regex]::Matches($text, 'into world')).Count
  $invalid = ([regex]::Matches($text, 'Invalid ')).Count
  $unk    = ([regex]::Matches($text, 'Unknown command')).Count
  Say ("console: noclip={0} intoWorld={1} invalid={2} unknown={3}" -f $noclip, $into, $invalid, $unk)
}

Say ("RESULT = " + $(if ($ok) { 'PASS 站立稳定，rig 已拆除' } else { 'FAIL 仍有东西在动玩家' }))
$report | Set-Content -LiteralPath $out -Encoding UTF8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Say ('report -> ' + $out)
