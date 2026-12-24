# =============================================================================
# r526_shoot36.ps1 —— 一次进图、N 站串行抓图（判据 50/51：Enable → 等 2 帧 → 截图 → Disable）
#
# 与一图一机位的区别：不重启游戏，BSP 里已写好 pvc 定时链，本脚本只按计划时间点抓屏，
# 每张落地即算亮度/暗部/过曝，判废当场标记（不静默）。
#
# 本版修的两个坑：
#   1) 第 24 站起画面被 Windows 截图工具窗口挡住 —— 每站先 Focus-Game 抢前台并校验句柄，
#      抢不到就把该站判 CONTAMINATED（不留假"ok"）；
#   2) 判废阈值补一档 —— mean<25 或 p_dark>0.85 就判 BLACK（D3_04 那种"灰区暗图"以前被判 ok）。
#
# 用法：powershell -File r526_shoot36.ps1 -MapName sgl36 -PlanJson <plan.json> -ShotsDir <dir>
#        [-Stage wide] [-FirstSec 60] [-StepSec 12] [-OffsetSec 3]
# =============================================================================
param(
    [Parameter(Mandatory = $true)][string]$MapName,
    [Parameter(Mandatory = $true)][string]$PlanJson,
    [Parameter(Mandatory = $true)][string]$ShotsDir,
    [string]$Stage = 'wide',
    [double]$FirstSec = 60,
    [double]$StepSec = 12,
    [double]$OffsetSec = 3,
    # 成片尺寸：0 = 跟随主屏物理分辨率（推荐，2560x1440 屏就是 2560x1440，不再降采样）
    # 之前写死 1280x720 会把 2K 屏细节砍掉两次（先按 150% 缩放抓 1707x960，再缩到 720p）
    [int]$Width = 0,
    [int]$Height = 0,
    # 图名前缀：默认按「地图名_批次」生成，避免再从 r517 old 前缀追溯（用户 2026-12-15 要求）
    [string]$NamePrefix = '',
    # 按地图 echo 的 MARK 打点取帧（游戏时间同步），默认关，老链路仍走墙钟
    [switch]$UseMarker,
    # R549 分档实拍（216 / 72 / 6…）：期望张数。给了就强校验 plan 台数，不符直接退出（防"拿 72 张当 216 张"）
    [int]$ExpectShots = 0
)

# 没显式给前缀就按 地图名_档位 拼，例如 sgm_r534_b1；图名格式：
# <前缀>_shot_<dim>_<seq>_<x>_<y>_<z>_<向>.png
if (-not $NamePrefix) { $NamePrefix = ('{0}_{1}' -f $MapName, $Stage) }

$ErrorActionPreference = 'Stop'
$GameDir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$Exe = Join-Path $GameDir 'left4dead2.exe'
$ConLog = Join-Path $GameDir 'left4dead2\console.log'
New-Item -ItemType Directory -Force -Path $ShotsDir | Out-Null
Start-Transcript -Path (Join-Path $ShotsDir ('_shoot_' + (Get-Date -Format 'HHmmss') + '.log')) -Force | Out-Null

Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class W36 {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    // SwitchToThisWindow 是未公开接口，但在交互式会话里比 SetForegroundWindow 更可靠
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    // 按一下 Alt 可以解锁"前台窗口只能由前台进程切换"的系统限制
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    // 声明 DPI 感知：不声明的话 PowerShell 拿到的 Screen.Bounds 是 150% 缩放后的逻辑像素（1707x960），
    // 截屏会被系统先缩一次，2K 屏等于白瞎
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    // R620：用于识别占着 GetForegroundWindow 的 0x0 隐藏辅助窗口（如 AsHotplugCtrl）
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
}
'@

# 先声明 DPI 感知，再读屏幕尺寸（顺序不能反，否则读到的是缩放后的逻辑分辨率）
[W36]::SetProcessDPIAware() | Out-Null
$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
if ($Width -le 0)  { $Width  = $screen.Width }
if ($Height -le 0) { $Height = $screen.Height }

# ---------------------------------------------------------------------------
# 抢前台：先整体最小化其它窗口，再 SwitchToThisWindow + Alt 解锁，最后校验句柄
# ---------------------------------------------------------------------------
function Focus-Game {
    $gp = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $gp) { return $false }
    $h = $gp.MainWindowHandle
    if ($h -eq [IntPtr]::Zero) { return $false }
    for ($n = 0; $n -lt 4; $n++) {
        if ([W36]::GetForegroundWindow() -eq $h) { return $true }
        # 2026-12-14：去掉 MinimizeAll —— 实测它是"游戏暂停→游戏时钟落后 wall clock→
        # 抓帧落在 pvc 未启用的空档、拍到玩家视角"的直接诱因。
        # 只做 restore + SwitchToThisWindow + Alt 解锁，不再最小化其它窗口。
        [W36]::ShowWindow($h, 9) | Out-Null
        [W36]::SwitchToThisWindow($h, $true)
        [W36]::SetForegroundWindow($h) | Out-Null
        [W36]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero)
        [W36]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 350
        if ([W36]::GetForegroundWindow() -eq $h) { return $true }
    }
    # 【R620 修复】ASUS 热插拔服务 AsHotplugCtrl 会留下一个 0x0 隐藏窗口占着前台句柄，
    # 严格相等会永远 false，把真实游戏全屏帧全部误判 CONTAMINATED（实测前 6 帧确为游戏画面）。
    # 仅当前台窗口是 0x0 空壳、且游戏窗口可见未最小化并覆盖主屏 ≥90% 时，才认定游戏实际可见；
    # 若被其他真实窗口遮挡/最小化仍返回 false，不放松判据。
    $fg = [W36]::GetForegroundWindow()
    $fr = New-Object W36+RECT
    $gr = New-Object W36+RECT
    [void][W36]::GetWindowRect($fg, [ref]$fr)
    [void][W36]::GetWindowRect($h, [ref]$gr)
    $fgW = $fr.R - $fr.L; $fgH = $fr.B - $fr.T
    $gw = $gr.R - $gr.L; $gh = $gr.B - $gr.T
    $scr = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    if (($fgW -le 1 -or $fgH -le 1) -and [W36]::IsWindowVisible($h) -and -not [W36]::IsIconic($h) -and
        $gw -ge [int]($scr.Width * 0.9) -and $gh -ge [int]($scr.Height * 0.9)) {
        return $true
    }
    return $false
}

# ---------------------------------------------------------------------------
# 抓屏：整块主屏（1707x960，正好 16:9）再等比缩到 1280x720，缩放不裁切
# 窗口模式抓 client rect 会带黑边+错位，已实测踩过，这里不再用
# ---------------------------------------------------------------------------
function Save-ScreenShot([string]$path) {
    $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
    if ($Width -eq $b.Width -and $Height -eq $b.Height) {
        # 源尺寸就是目标尺寸：直接落盘，不做二次缩放（保细节）
        $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bmp.Dispose()
        return
    }
    $sc = New-Object System.Drawing.Bitmap $Width, $Height
    $g2 = [System.Drawing.Graphics]::FromImage($sc)
    $g2.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g2.DrawImage($bmp, 0, 0, $Width, $Height)
    $sc.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g2.Dispose(); $sc.Dispose(); $g.Dispose(); $bmp.Dispose()
}

# 亮度/暗部/过曝统计（每 4 像素取样，够判废）
function Get-Stats([string]$path) {
    $img = [System.Drawing.Image]::FromFile($path)
    $bmp = New-Object System.Drawing.Bitmap $img
    $sum = 0.0; $n = 0; $dark = 0; $hot = 0
    for ($y = 0; $y -lt $bmp.Height; $y += 4) {
        for ($x = 0; $x -lt $bmp.Width; $x += 4) {
            $c = $bmp.GetPixel($x, $y)
            $l = 0.299 * $c.R + 0.587 * $c.G + 0.114 * $c.B
            $sum += $l; $n++
            if ($l -lt 20) { $dark++ }
            if ([Math]::Max($c.R, [Math]::Max($c.G, $c.B)) -ge 250) { $hot++ }
        }
    }
    $bmp.Dispose(); $img.Dispose()
    return [pscustomobject]@{ mean = [math]::Round($sum / $n, 1); pdark = $dark / $n; pany250 = $hot / $n }
}

$plan = Get-Content -LiteralPath $PlanJson -Raw | ConvertFrom-Json
$cams = @($plan.cameras)
$stageDirs = @{ 'wide' = @('前'); 'mid' = @('左', '后', '右'); 'macro' = @('上', '下') }
$dirNames = $stageDirs[$Stage]
if (-not $dirNames) { $dirNames = @('前') }
Write-Output ("计划：{0} 站，档位 {1}（方向 {2}）" -f $cams.Count, $Stage, ($dirNames -join '/'))

# R549 分档口径闸门：张数完全由 plan 文件决定（不写死 36）；给了 ExpectShots 才强校验
if ($ExpectShots -gt 0 -and $cams.Count -ne $ExpectShots) {
    Write-Output ("[ABORT] 计划台数 {0} ≠ 期望张数 {1}（R549 分档口径），不拍：{2}" -f $cams.Count, $ExpectShots, $PlanJson)
    exit 2
}

if (Test-Path -LiteralPath $ConLog) { Remove-Item -LiteralPath $ConLog -Force -ErrorAction SilentlyContinue }
# 【R603-e4】不再追加 +director_stop（实测无效且非根因）：c3 第 2/3 次 54 实拍卡在
#   第 13/15 站，根因是等待 MARK 期间其它窗口抢走前台，单人局随失焦暂停、游戏时钟停走，
#   而脚本只在截图前抢前台 → 等 MARK 与游戏暂停形成死锁（同一 PID、Host_NewGame 仅一次）。
#   修复：在等 MARK 的循环里每 500ms 调一次 Focus-Game 维持前台，从根因消除暂停死锁。
$proc = Start-Process -FilePath $Exe -WorkingDirectory $GameDir -PassThru `
    -ArgumentList @('-console', '-condebug', '-novid', '+map', $MapName, '+sv_cheats', '1',
                    '+cl_drawhud', '0', '+r_drawviewmodel', '0')
$tLaunch = Get-Date
$t0 = $null
while (((Get-Date) - $tLaunch).TotalSeconds -lt 180) {
    if (Test-Path -LiteralPath $ConLog) {
        if ((Get-Content -LiteralPath $ConLog -Raw -ErrorAction SilentlyContinue) -match 'Host_NewGame') { $t0 = Get-Date; break }
    }
    Start-Sleep -Milliseconds 400
}
if ($null -eq $t0) {
    Write-Output '180s 内没进图，收工'
    if (-not $proc.HasExited) { $proc.Kill() }
    try { Stop-Transcript | Out-Null } catch { }
    exit 1
}
Write-Output ("进图 {0}" -f (Get-Date -Format 'HH:mm:ss'))

$rec = @()
$i = 0
foreach ($c in $cams) {
    # 2026-12-14：优先按注入器写出的绝对时间表取帧（$c.at = t_on + OffsetSec）。
    # 均匀步长在"下→前"这种相邻站会踩到 pvc 状态残留（b1 批 5 个点位的「前」拍到纯天空），
    # 时间表里已给「下」后面留了额外空档，这里必须按时钟走，不能按 60+12*i 推。
    # 2026-12-15：新增"按 MARK 打点取帧"。原因（有实测证据）：
    # 游戏内时间跑得比墙钟慢（b1s 批 22s 步长仍出现跨点位完全相同的帧），
    # 墙钟到点取帧会一路偏早，越到后面越偏；改成等地图自己 echo MARK <pvc> 再取帧，
    # 等于以游戏时间为准，彻底消掉漂移。
    if ($UseMarker) {
        $needle = 'MARK ' + $c.pvc
        $deadline = (Get-Date).AddSeconds(240)
        $seen = $false
        $lastFocus = Get-Date   # 上次维持前台的时刻（R603-e4：防失焦暂停导致 MARK 永不出现）
        while ((Get-Date) -lt $deadline) {
            # 等待期间每 500ms 抢一次前台：失焦会让单人局暂停、游戏时钟停走，等 MARK 死锁
            if (((Get-Date) - $lastFocus).TotalMilliseconds -gt 500) {
                [void](Focus-Game)
                $lastFocus = Get-Date
            }
            $txt = Get-Content -LiteralPath $ConLog -Raw -ErrorAction SilentlyContinue
            if ($txt -and $txt.Contains($needle)) { $seen = $true; break }
            Start-Sleep -Milliseconds 150
        }
        if (-not $seen) { Write-Output ("  !! 第 {0} 站 240s 内没等到 MARK 标记，按墙钟兜底" -f ($i + 1)) }
        # 打点到 pvc 真正接管有 1 秒级延迟，留 1.2s 余量再抓
        Start-Sleep -Milliseconds 1200
    } else {
        if ($null -ne $c.at) {
            $due = $t0.AddSeconds([double]$c.at)
        } else {
            $due = $t0.AddSeconds($FirstSec + $i * $StepSec + $OffsetSec)
        }
        $wait = ($due - (Get-Date)).TotalSeconds
        if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) }
    }
    try {
        $fgOk = Focus-Game
        if (-not $fgOk) { Write-Output ("  !! 第 {0} 站抢前台失败，画面可能被别的窗口遮挡" -f ($i + 1)) }
        $seq = ($c.pvc -split '_')[-1]
        # 补拍计划里每台相机自带 dir 字段（修1..修4），用它当方向名，避免互相覆盖
        $curDirs = if ($c.dir) { @($c.dir) } else { $dirNames }
        foreach ($dn in $curDirs) {
            # wide=前 / mid=左后右 / macro=上下：一站内多方向时，同一站内间隔拍
            $name = ('{0}_shot_{1}_{2}_{3}_{4}_{5}_{6}.png' -f `
                $NamePrefix, $c.dim, $seq, $c.origin[0], $c.origin[1], $c.origin[2], $dn)
            $path = Join-Path $ShotsDir $name
            # 【修R536】BLACK 帧可能不是“真的黑”，而是抢前台“假成功”时拍到了桌面
            # （实测 m1/D6_01下 拍到的是豆包窗口）。这里对 BLACK 帧重聚焦后补拍最多 2 次，
            # 取亮度最高的一版；真黑（如玻璃幕墙）补拍后依旧黑，判据不变。
            $st = $null
            for ($try = 0; $try -lt 3; $try++) {
                Save-ScreenShot $path
                $st = Get-Stats $path
                $isBlack = ($st.mean -lt 25 -or $st.pdark -gt 0.85)
                if (-not $isBlack) { break }
                if ($try -lt 2) {
                    Focus-Game | Out-Null
                    Start-Sleep -Milliseconds 500
                }
            }
            if ($st.mean -lt 25 -or $st.pdark -gt 0.85) { $verdict = 'BLACK' }
            elseif ($st.pany250 -gt 0.25) { $verdict = 'OVEREXPOSED' }
            elseif (-not $fgOk) { $verdict = 'CONTAMINATED' }
            else { $verdict = 'ok' }
            $rec += [ordered]@{ no = $c.global_no; pvc = $c.pvc; dim = $c.dim; tag = $c.tag;
                                dir = $dn; xyz = $c.origin; at = (Get-Date).ToString('HH:mm:ss');
                                file = $path; mean = $st.mean;
                                p_dark = [math]::Round($st.pdark, 3);
                                p_any250 = [math]::Round($st.pany250, 3);
                                fg = $fgOk; verdict = $verdict }
            Write-Output ("[{0,2}/{1}] {2} {3} {4} {5} 亮度={6} 暗={7:P0} 过曝={8:P0} -> {9}" -f `
                ($i + 1), $cams.Count, $c.pvc, $c.dim, $c.tag, $dn, $st.mean, $st.pdark, $st.pany250, $verdict)
            if ($dirNames.Count -gt 1) { Start-Sleep -Milliseconds 600 }
        }
        $i++
    } catch {
        Write-Output ("  !! 第 {0} 站异常: {1}" -f ($i + 1), $_.Exception.Message)
        $i++
    }
}

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue
if ($p) { $p | Select-Object -First 1 | ForEach-Object { $_.Kill() }; Start-Sleep -Seconds 3 }

$json = Join-Path $ShotsDir ('run_' + $Stage + '.json')
# ---- 门禁块（用户 2026-12-15 要求：run_<档>.json 必须自带 gate 字段，否则无法追溯成败）----
# 判据与阈值全部写进文件，避免"这批到底过没过"要回头翻脚本
$blackList = @($rec | Where-Object { $_.verdict -eq 'BLACK' } | ForEach-Object { '{0}_{1}' -f $_.tag, $_.dir })
$overList  = @($rec | Where-Object { $_.verdict -eq 'OVEREXPOSED' } | ForEach-Object { '{0}_{1}' -f $_.tag, $_.dir })
$contList  = @($rec | Where-Object { $_.verdict -eq 'CONTAMINATED' } | ForEach-Object { '{0}_{1}' -f $_.tag, $_.dir })
$okList    = @($rec | Where-Object { $_.verdict -eq 'ok' })
$gate = [ordered]@{
    rule          = 'mean>=25 且 p_dark<=0.85 且 p_any250<=0.25 且 抢前台成功 才算 ok'
    threshold     = [ordered]@{ black_mean = 25; black_p_dark = 0.85; overexposed_p_any250 = 0.25 }
    total         = $rec.Count
    ok            = $okList.Count
    black         = $blackList.Count
    overexposed   = $overList.Count
    contaminated  = $contList.Count
    black_list    = $blackList
    overexposed_list = $overList
    contaminated_list = $contList
    pass          = ($blackList.Count -eq 0 -and $overList.Count -eq 0 -and $contList.Count -eq 0 -and $rec.Count -gt 0)
    mean_min      = if ($rec.Count) { ($rec | ForEach-Object { [double]$_.mean } | Measure-Object -Minimum).Minimum } else { $null }
    mean_max      = if ($rec.Count) { ($rec | ForEach-Object { [double]$_.mean } | Measure-Object -Maximum).Maximum } else { $null }
    name_prefix   = $NamePrefix
    plan_json     = $PlanJson
    plan_cams     = $cams.Count
    expect_shots  = $ExpectShots
    shot_at       = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
}
@{ stage = $Stage; dirs = $dirNames; started = $t0.ToString('HH:mm:ss'); gate = $gate; shots = $rec } |
    ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $json -Encoding utf8
$bad = @($rec | Where-Object { $_.verdict -ne 'ok' }).Count
Write-Output ("完成 {0} 张，判废 {1} 张 -> {2}" -f $rec.Count, $bad, $json)
try { Stop-Transcript | Out-Null } catch { }
