# 农场图全路线走图：出生点 -> 路线点1 -> 路线点2（救援货车触发）
# 和城市图走图脚本的区别：农场路线是 34°/45° 斜线，不能只用 N/E/S/W 四个朝向，
# 所以在 chain.cfg 里给 1/2 键绑了精确 setang，再用 W 直走 + 坐标反馈收敛。
param([string]$Map = 'wheat_c1')

$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$dir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$dir\left4dead2\console.log"
$cfg = "$dir\left4dead2\cfg\chain.cfg"
$shots = "$root\reports\walk_run"
$py = 'C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

# 读路线点
$json = Get-Content "$root\..\maps\campaign\wheat_c1.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$pts = @($json.route)
$p0 = $pts[0]; $p1 = $pts[1]; $p2 = $pts[2]
function YawTo($a, $b) {
  $d = [math]::Atan2([double]$b[1] - [double]$a[1], [double]$b[0] - [double]$a[0]) * 180.0 / [math]::PI
  if ($d -lt 0) { $d += 360 }
  return [math]::Round($d, 1)
}
$yaw01 = YawTo $p0 $p1
$yaw12 = YawTo $p1 $p2
Write-Host ("route yaw01={0} yaw12={1}" -f $yaw01, $yaw12)

if (-not ([System.Management.Automation.PSTypeName]'FarmWalk').Type) {
Add-Type @"
using System;using System.Runtime.InteropServices;
public class FarmWalk {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(110); }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void ForceForeground(IntPtr h){
    IntPtr fg = GetForegroundWindow(); uint pid = 0;
    uint tf = GetWindowThreadProcessId(fg, out pid); uint tt = GetWindowThreadProcessId(h, out pid);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, true); }
    ShowWindow(h, 9); BringWindowToTop(h); SetForegroundWindow(h);
    if (tf != 0 && tt != 0) { AttachThreadInput(tt, tf, false); }
  }
}
"@
}

# chain.cfg 干净备份 + 临时绑定（每次都先从干净备份还原，防止上次异常退出留下绑定）
$clean = "$cfg.farmwalk.clean"
if (Test-Path $clean) {
  Copy-Item -LiteralPath $clean -Destination $cfg -Force
} else {
  Copy-Item -LiteralPath $cfg -Destination $clean -Force
}
$txt = Get-Content -LiteralPath $cfg -Encoding UTF8
$txt = $txt | Where-Object { $_ -notmatch 'FARM-WALK' -and $_ -notmatch '^bind (p|v|b|k|1|2|3|4|5|6|j|9) "' }
$txt += '// FARM-WALK'
$txt += 'bind p "getpos"'
$txt += 'bind 9 "screenshot"'
$txt += 'bind v "sv_cheats 1"'
$txt += 'bind b "god"'
$txt += 'bind k "director_stop;nb_stop 1"'
$txt += ('bind 1 "setang 0 {0} 0;getpos"' -f $yaw01)
$txt += ('bind 2 "setang 0 {0} 0;getpos"' -f $yaw12)
$txt += ('bind 3 "setang 0 {0} 0;getpos"' -f $yaw01)   # 回退用
$txt += 'bind 4 "setang 0 0 0;getpos"'                 # 正东：安全屋门洞方向
$txt += 'bind 5 "setang 0 90 0;getpos"'                # 正北
$txt += 'bind 6 "setang 0 36.2 0;getpos"'              # 东门洞外直奔 p1 的方位
$txt += 'bind j "-forward"'                            # 兜底停止：keyup 丢了也能停
$txt += 'bind e "+use"'
$txt -join "`r`n" | Set-Content -LiteralPath $cfg -Encoding UTF8
Write-Host "cfg patched"

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
for ($w = 0; $w -lt 16; $w++) {
  if (-not (Get-Process left4dead2 -ErrorAction SilentlyContinue)) { break }
  Start-Sleep -Milliseconds 250
}
Remove-Item $log -Force -ErrorAction SilentlyContinue

Start-Process -FilePath (Join-Path $dir 'left4dead2.exe') -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-allow_point_servercommand','always','-condebug','-nopause','+map',$Map,'coop'
) -WorkingDirectory $dir | Out-Null

$loaded = $false
for ($i = 0; $i -lt 200; $i++) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 25 -ErrorAction SilentlyContinue | Out-String
    if ($t -match ('Map: ' + $Map)) { $loaded = $true; break }
  }
}
Write-Host ("loaded={0} after {1}s" -f $loaded, [math]::Round($i * 0.4, 1))
if (-not $loaded) { throw "地图没加载" }
Start-Sleep -Seconds 14   # 等加载页彻底淡出，否则截图会带“载入中”遮罩

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw "游戏进程没起来" }
[FarmWalk]::SetWindowPos($proc.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[FarmWalk]::ForceForeground($proc.MainWindowHandle)
Start-Sleep -Milliseconds 700
[FarmWalk]::SetCursorPos(640, 360)

function Shot([string]$name) {
  # 引擎 screenshot 在窗口尺寸和后台缓冲不一致时会错位，这里直接抓桌面再裁游戏窗口
  $full = Join-Path $shots ('_desktop_full_' + $name + '.png')
  & $py -c "from PIL import ImageGrab; im=ImageGrab.grab(); im.save(r'$full')" 2>&1 | Out-Null
  & $py -c "from PIL import Image; im=Image.open(r'$full'); im.crop((0,0,1280,720)).save(r'$(Join-Path $shots $name)')" 2>&1 | Out-Null
  Remove-Item -LiteralPath $full -Force -ErrorAction SilentlyContinue
  Write-Host ("shot " + $name + " <- desktop")
}

$script:logPos = -1
function Pose {
  [FarmWalk]::Tap(0x50, 0x19)   # p = getpos
  for ($try = 0; $try -lt 4; $try++) {
    Start-Sleep -Milliseconds 130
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
    $ms = [regex]::Matches($chunk, 'setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+);setang (-?[\d.]+) (-?[\d.]+)')
    if ($ms.Count -eq 0) { continue }
    $m = $ms[$ms.Count - 1]
    return [pscustomobject]@{
      X=[double]$m.Groups[1].Value; Y=[double]$m.Groups[2].Value; Z=[double]$m.Groups[3].Value
      Pitch=[double]$m.Groups[4].Value; Yaw=[double]$m.Groups[5].Value
    }
  }
  return $null
}

function YawErr($a, $b) {
  $d = ($a - $b) % 360
  if ($d -gt 180) { $d -= 360 }
  if ($d -lt -180) { $d += 360 }
  return $d
}

function Face($keyVk, $keySc, $wantYaw) {
  for ($i = 0; $i -lt 4; $i++) {
    $p = Pose
    if ($p -and [math]::Abs((YawErr $p.Yaw $wantYaw)) -le 6 -and [math]::Abs($p.Pitch) -le 5) { return $true }
    [FarmWalk]::Tap($keyVk, $keySc)
    Start-Sleep -Milliseconds 300
  }
  return $false
}

function StopWalk {
  # 连发三次 keyup，再补一条 -forward 命令：L4D2 偶尔吞 keyup，命令是硬兜底
  [FarmWalk]::Up(0x57, 0x11); Start-Sleep -Milliseconds 80
  [FarmWalk]::Up(0x57, 0x11); Start-Sleep -Milliseconds 260
  [FarmWalk]::Tap(0x4A, 0x24)   # j -> -forward
  Start-Sleep -Milliseconds 220
  [FarmWalk]::Up(0x57, 0x11); Start-Sleep -Milliseconds 120
}

$script:changeFlag = $false
$script:lastChangeCheck = $null
function ChangeSeen {
  if ($script:changeFlag) { return $true }
  $now = Get-Date
  if ($script:lastChangeCheck -and (($now - $script:lastChangeCheck).TotalSeconds -lt 1.0)) { return $false }
  $script:lastChangeCheck = $now
  if (-not (Test-Path $log)) { return $false }
  $tail = (Get-Content $log -Tail 20 -ErrorAction SilentlyContinue | Out-String)
  if ($tail -match 'changelevel\s+credits|Host_Changelevel') { $script:changeFlag = $true }
  return $script:changeFlag
}

function LegTo([double]$tx, [double]$ty, [byte]$faceVk, [byte]$faceSc, [double]$wantYaw, [int]$maxSec = 55) {
  $faced = Face $faceVk $faceSc $wantYaw
  if (-not $faced) { Write-Host ('WARN: 朝向未确认 yaw=' + $wantYaw) }

  $t0 = Get-Date
  $lastPos = $null
  $lastTime = $null
  $lastMove = Get-Date
  $speed = 220.0
  $held = $false
  $rad = $wantYaw * [math]::PI / 180.0

  try {
    [FarmWalk]::Down(0x57, 0x11)
    $held = $true
    while ($true) {
      Start-Sleep -Milliseconds 280
      $p = Pose
      if (ChangeSeen) { $held = $false; StopWalk; return @($true, $p, 'changelevel') }
      if (-not $p) { continue }
      $dx = $tx - $p.X; $dy = $ty - $p.Y
      $d = [math]::Sqrt($dx * $dx + $dy * $dy)
      $f = $dx * [math]::Cos($rad) + $dy * [math]::Sin($rad)   # 朝向上的剩余量
      Write-Host ("  pos=({0},{1}) remain={2} f={3}" -f [math]::Round($p.X), [math]::Round($p.Y), [math]::Round($d), [math]::Round($f))

      $now = Get-Date
      if ($lastPos -and $lastTime) {
        $dt = ($now - $lastTime).TotalSeconds
        $ds = [math]::Sqrt([math]::Pow($p.X - $lastPos.X, 2) + [math]::Pow($p.Y - $lastPos.Y, 2))
        if ($dt -gt 0.1 -and $ds -lt 400) { $speed = 0.75 * $speed + 0.25 * ($ds / $dt) }
      }
      if ($d -lt 60) { $held = $false; StopWalk; return @($true, $p, 'ok') }
      if ($f -lt 280) { break }
      if (((Get-Date) - $t0).TotalSeconds -gt $maxSec) { $held = $false; StopWalk; return @($false, $p, 'timeout') }
      if ($lastPos) {
        $moved = [math]::Sqrt([math]::Pow($p.X - $lastPos.X, 2) + [math]::Pow($p.Y - $lastPos.Y, 2))
        if ($moved -gt 35) { $lastMove = Get-Date }
        elseif (((Get-Date) - $lastMove).TotalSeconds -gt 1.5) { $held = $false; StopWalk; return @($false, $p, 'blocked') }
      }
      $lastPos = $p
      $lastTime = $now
    }
  } finally {
    if ($held) { StopWalk }
  }

  # 末端收敛：每次只补剩余量的 45%，补完立刻停稳并重新测，避免再一次冲过头
  $q = Pose
  for ($i = 0; $i -lt 5; $i++) {
    if (-not $q) { Start-Sleep -Milliseconds 300; $q = Pose; if (-not $q) { break } }
    $qx = $tx - $q.X; $qy = $ty - $q.Y
    $qd = [math]::Sqrt($qx * $qx + $qy * $qy)
    if ($qd -lt 60) { return @($true, $q, 'ok') }
    $qf = $qx * [math]::Cos($rad) + $qy * [math]::Sin($rad)
    if ($qf -lt -40) { return @($false, $q, 'overshoot') }
    $ms = [int][math]::Min(520, [math]::Max(70, ($qf / [math]::Max(120.0, $speed)) * 1000.0 * 0.45))
    [FarmWalk]::Down(0x57, 0x11); Start-Sleep -Milliseconds $ms; StopWalk
    $q = Pose
    if ($q) { Write-Host ("  refine pos=({0},{1}) remain={2}" -f [math]::Round($q.X), [math]::Round($q.Y), [math]::Round([math]::Sqrt([math]::Pow($tx - $q.X, 2) + [math]::Pow($ty - $q.Y, 2)))) }
  }
  return @($false, $q, 'near')
}

# 进入游戏（不按 Enter，避免误开聊天框；加载页会自动淡出）
[FarmWalk]::Tap(0x56, 0x2F); Start-Sleep -Milliseconds 500    # v -> sv_cheats
[FarmWalk]::Tap(0x42, 0x30); Start-Sleep -Milliseconds 400    # b -> god
[FarmWalk]::Tap(0x4B, 0x25); Start-Sleep -Milliseconds 500    # k -> director_stop
$base = Pose
if ($base) { Write-Host ("start pos=({0},{1},{2})" -f [math]::Round($base.X), [math]::Round($base.Y), [math]::Round($base.Z)) }
Shot 'farmwalk_start.png'

# 腿 A：出生点正东穿门洞。安全屋门洞在东墙 y≈-7062，缺口宽 112u。
Write-Host 'legA -> 东门洞外 (-6700,-7062)'
$r = LegTo (-6700.0) (-7062.0) 0x34 0x05 0.0 10
Write-Host ("legA ok={0} state={1}" -f $r[0], $r[2])
Shot 'farmwalk_door.png'

# 腿 1：门洞外 -> p1（约 6600u，36.2°）
$doorOut = @(-6751.0, -7062.0)
$yawDoorP1 = YawTo $doorOut $p1
Write-Host ("leg1 -> p1 ({0},{1}) yaw={2}" -f [math]::Round($p1[0]), [math]::Round($p1[1]), $yawDoorP1)
$r = LegTo $p1[0] $p1[1] 0x36 0x07 $yawDoorP1 55
Write-Host ("leg1 ok={0} state={1}" -f $r[0], $r[2])
Shot 'farmwalk_leg1.png'

# 腿 2：p1 -> 触发区外 700u 的观察点，先拍货车广场
$u12x = ([double]$p2[0] - [double]$p1[0]) / [math]::Sqrt([math]::Pow([double]$p2[0] - [double]$p1[0], 2) + [math]::Pow([double]$p2[1] - [double]$p1[1], 2))
$u12y = ([double]$p2[1] - [double]$p1[1]) / [math]::Sqrt([math]::Pow([double]$p2[0] - [double]$p1[0], 2) + [math]::Pow([double]$p2[1] - [double]$p1[1], 2))
$apx = [double]$p2[0] - $u12x * 700.0
$apy = [double]$p2[1] - $u12y * 700.0
Write-Host ("leg2a -> approach ({0},{1})" -f [math]::Round($apx), [math]::Round($apy))
$r = LegTo $apx $apy 0x32 0x03 $yaw12 48
Write-Host ("leg2a ok={0} state={1}" -f $r[0], $r[2])
Shot 'farmwalk_rescue_approach.png'

# 腿 3：观察点 -> p2（救援货车触发区，踩进去会 changelevel credits）
Write-Host ("leg2b -> p2 ({0},{1})" -f [math]::Round($p2[0]), [math]::Round($p2[1]))
$r = LegTo $p2[0] $p2[1] 0x32 0x03 $yaw12 20
Write-Host ("leg2b ok={0} state={1}" -f $r[0], $r[2])
Shot 'farmwalk_rescue.png'

Start-Sleep -Seconds 4
$txt = if (Test-Path $log) { [IO.File]::ReadAllText($log) } else { '' }
$change = ($txt -match 'changelevel credits|Host_Changelevel|credits')
$report = [ordered]@{
  time = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
  map = $Map
  start = if ($base) { "{0},{1},{2}" -f [math]::Round($base.X), [math]::Round($base.Y), [math]::Round($base.Z) } else { '?' }
  p0 = "$([math]::Round($p0[0]),1),$([math]::Round($p0[1]),1)"
  p1 = "$([math]::Round($p1[0]),1),$([math]::Round($p1[1]),1)"
  p2 = "$([math]::Round($p2[0]),1),$([math]::Round($p2[1]),1)"
  yaw01 = $yaw01
  yaw12 = $yaw12
  changelevel = $change
}
($report | ConvertTo-Json -Depth 4) | Set-Content "$shots\farmwalk_report.json" -Encoding UTF8
Write-Host ("changelevel={0}" -f $change)

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item -LiteralPath $clean -Destination $cfg -Force
Write-Host 'cfg restored'


