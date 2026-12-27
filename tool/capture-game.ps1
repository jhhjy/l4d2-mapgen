# capture-game.ps1
# 用途：抓取 Left 4 Dead 2 的游戏窗口，**不需要游戏在前台**。
#
# 为什么这么写：
#   DSH 原来用「AppActivate 切前台 + CopyFromScreen」，切不到前台就截到自己的对话框。
#   这里改用 PrintWindow 直接向游戏窗口的 DC 取图，从根本上不依赖前台。
#
# 为什么 C# 只声明 Win32、Bitmap 放 PowerShell：
#   pwsh 7 里 System.Drawing 的类型被转发到 System.Drawing.Common / Primitives /
#   System.Private.Windows.GdiPlus，Add-Type 编译时会连环报 CS1069/CS0012。
#   让 C# 只带 user32 的声明，Bitmap/Graphics 走 PowerShell 运行时调用，两个版本都能跑。
#
# 用法：
#   pwsh -NoProfile -File capture-game.ps1 -Once            # 只抓一张，验证是否黑屏
#   pwsh -NoProfile -File capture-game.ps1                  # 每 8 秒一张，直到游戏退出
#   pwsh -NoProfile -File capture-game.ps1 -IntervalSec 5 -MaxShots 50
#   pwsh -NoProfile -File capture-game.ps1 -Once -OutDir 'D:\L4D2_Work\shots'
#
# 与游戏内 screenshot 命令的根本区别（重要）：
#   游戏内 `screenshot` 会把 TGA 写进 left4dead2\screenshots，
#   Steam 再把它们转成 jpg 收进「录像及截图」库。实测 2026-12-02 那次
#   累计塞进去 115 张我的测试截图，用户明确反感。
#   本脚本只在内存里抓窗口 DC，一张都不落进游戏目录，Steam 无从收录。
#
# 用户定的规则：
#   * 图只放 桌面\屏幕截图（可用 -OutDir 覆盖，自动轮次统一落 D 盘）
#   * 目录内最多 50 张，超了删最旧的
#   * 不发声、不抢键盘、不切前台
#
# 返回码：0 正常；2 找不到游戏窗口；3 PrintWindow 拿不到画面（全黑）

param(
    [int]$IntervalSec = 8,
    [int]$MaxShots = 50,
    # 目录里最多保留多少张（独立于 MaxShots）。
    # 用户规则是“最多 50 张，超了删最旧”；如果拿 MaxShots 当保留数，
    # 拍 30 张的循环会把目录也裁到 30，等于在第 30 张时正好删掉第 1 张——
    # 而 city_manual_panic 是 trigger_once，触发瞬间很可能就在最前几张，
    # 丢头帧会直接导致验收失败。默认留 50，且要求 KeepShots >= MaxShots。
    [int]$KeepShots = 50,
    # 输出目录。默认仍遵守旧规则「桌面\屏幕截图」；
    # 自动轮次请显式传 -OutDir 'D:\L4D2_Work\shots'，避免 C 盘堆积几 MB 的大图。
    # 注意：本脚本走 PrintWindow 直接从游戏窗口 DC 取图，**不会**产生
    # left4dead2\screenshots 的 TGA，也不会被 Steam 收录进截图库。
    [string]$OutDir = '',
    [switch]$Once
)

$ErrorActionPreference = "Stop"

# ---------- 0. 单实例锁 ----------
# DSH 有多个进程，每个都会拉起一份本脚本，实测并发到过 20 个。
# 20 个实例每 6 秒各写一张 3.9 MB 的 PNG、再互相删到只剩 3 张，
# 结果是磁盘 IO 被写满、文件长期处于写入态、外部读图必定失败。
# 用一个命名互斥量把并发收敛到 1 个：拿不到锁的实例立刻退出，不做事。
# 互斥量随进程退出自动释放，不会留下死锁文件。
$mutexName = "Global\L4D2_Capture_SingleInstance"
$script:captureMtx = $null
try {
    $script:captureMtx = New-Object System.Threading.Mutex($false, $mutexName)
    if (-not $script:captureMtx.WaitOne(0)) {
        Write-Output "SKIP: 已有实例在运行，本实例退出（单实例锁）"
        exit 0
    }
} catch {
    Write-Output "WARN: 单实例锁创建失败（$($_.Exception.Message)），继续运行"
}

# ---------- 1. 输出目录 ----------
# 传入 -OutDir 就用它，否则退回用户旧规则「桌面\屏幕截图」
$outDir = if ($OutDir -ne '') {
    $OutDir
} else {
    Join-Path ([Environment]::GetFolderPath("Desktop")) "屏幕截图"
}
if (-not (Test-Path -LiteralPath $outDir)) {
    New-Item -ItemType Directory -Path $outDir -Force | Out-Null
}

# ---------- 2. 依赖 ----------
# PowerShell 侧要用 Bitmap / Graphics / Imaging.ImageFormat，先把程序集拿到手
Add-Type -AssemblyName System.Drawing.Common -ErrorAction SilentlyContinue
Add-Type -AssemblyName System.Drawing -ErrorAction SilentlyContinue

# C# 里只声明 user32 的三个函数，不碰任何 System.Drawing 类型
if (-not ("Win32Api" -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public class Win32Api
{
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }

    // nFlags = 2 对应 PW_RENDERFULLCONTENT，Vista 之后对 D3D 窗口才有机会出画面
    [DllImport("user32.dll")]
    public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdcBlt, uint nFlags);

    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);

    [DllImport("user32.dll")]
    public static extern bool IsWindow(IntPtr hWnd);

    // 【R656 修复】Windows 缩放 150% 时，未声明 DPI 感知的 PowerShell 进程调用
    // GetWindowRect 会拿到逻辑尺寸（1280x720 窗口变成 853x480），而 PrintWindow
    // 按物理像素把 1280x720 画面往 853x480 位图里画，结果只剩左上角裁切、准星不居中。
    // 这里把当前线程切到 PER_MONITOR_AWARE_V2(-4)，GetWindowRect 才返回真实物理尺寸。
    [DllImport("user32.dll")]
    public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr dpiContext);
}
'@
}
# 在抓图前切到每显示器 DPI 感知（-4 = DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2）
# 旧版 Windows 若无该 API 则忽略错误，保持原行为不崩溃。
try { [void][Win32Api]::SetThreadDpiAwarenessContext([IntPtr](-4)) } catch { }

# ---------- 3. 找游戏窗口 ----------
function Get-GameWindow {
    $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue |
            Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } |
            Select-Object -First 1
    if ($null -eq $proc) { return $null }
    [pscustomobject]@{
        Handle = $proc.MainWindowHandle
        ProcId = $proc.Id
        Title  = $proc.MainWindowTitle
    }
}

# ---------- 4. 目录上限：超过 MaxShots 删最旧的 ----------
function Trim-ShotDir {
    param([string]$Dir, [int]$Max)
    $files = @(Get-ChildItem -LiteralPath $Dir -Filter "l4d2_*.png" -File |
               Sort-Object LastWriteTime)
    $over = $files.Count - $Max
    if ($over -gt 0) {
        $files | Select-Object -First $over | ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue
        }
    }
}

# ---------- 5. 抓一张 ----------
function Save-Shot {
    param($Win)

    if (-not [Win32Api]::IsWindow($Win.Handle)) {
        return [pscustomobject]@{ Ok = $false; Reason = "窗口已失效" }
    }

    $rect = New-Object Win32Api+RECT
    if (-not [Win32Api]::GetWindowRect($Win.Handle, [ref]$rect)) {
        return [pscustomobject]@{ Ok = $false; Reason = "GetWindowRect 失败" }
    }
    $w = $rect.Right - $rect.Left
    $h = $rect.Bottom - $rect.Top
    if ($w -le 0 -or $h -le 0) {
        return [pscustomobject]@{ Ok = $false; Reason = "窗口尺寸为 0（可能最小化了）" }
    }

    # 先试 PW_RENDERFULLCONTENT(2)，拿不到再退回普通模式(0)
    $bmp = $null
    foreach ($flag in @(2, 0)) {
        $bmp = New-Object System.Drawing.Bitmap($w, $h)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $hdc = $g.GetHdc()
        $ok = $false
        try {
            $ok = [Win32Api]::PrintWindow($Win.Handle, $hdc, $flag)
        } finally {
            $g.ReleaseHdc($hdc)
            $g.Dispose()
        }
        if ($ok) { break }
        $bmp.Dispose()
        $bmp = $null
    }
    if ($null -eq $bmp) {
        return [pscustomobject]@{ Ok = $false; Reason = "PrintWindow 两种模式都失败" }
    }

    try {
        # 采样平均亮度：D3D 窗口用 PrintWindow 常见结果是整张全黑，
        # 全黑说明没抓到画面，要报出来，不能当有效截图留着。
        $sum = 0.0
        # 亮度采样：用 LockBits 把整张位图按字节读进内存，再按 stride 步进，
        # 代替 1600 次 GetPixel。实测 GetPixel 每张几百毫秒，连续 10s 间隔时
        # 采样本身占了近一半时间，实际间隔会失准；LockBits 一次读完整张。
        $rectB = New-Object System.Drawing.Rectangle(0, 0, $w, $h)
        $data = $bmp.LockBits($rectB, [System.Drawing.Imaging.ImageLockMode]::ReadOnly,
                               [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
        try {
            $sum = 0.0
            $n = 0
            $wBytes = $data.Stride
            $buf = New-Object byte[] ($wBytes * $h)
            [System.Runtime.InteropServices.Marshal]::Copy($data.Scan0, $buf, 0, $buf.Length)
            $stepX = [Math]::Max(1, [int]($w / 40))
            $stepY = [Math]::Max(1, [int]($h / 40))
            for ($y = 0; $y -lt $h; $y += $stepY) {
                $row = $y * $wBytes
                for ($x = 0; $x -lt $w; $x += $stepX) {
                    $off = $row + $x * 3      # 24bpp: B,G,R 三字节
                    if ($off + 2 -lt $buf.Length) {
                        $sum += ($buf[$off] + $buf[$off + 1] + $buf[$off + 2]) / 3.0
                        $n++
                    }
                }
            }
        } finally {
            $bmp.UnlockBits($data)
        }
        $bright = if ($n -gt 0) { $sum / $n } else { 0.0 }

        # 写 sidecar：文件名 + 时间戳 + 亮度 + 窗口标题
        # 后处理要靠它把"图 ↔ 时刻"对上号，只看文件名会漏掉失败帧
        $stamp = Get-Date -Format "yyyyMMdd_HHmmss_fff"
        $ts    = Get-Date -Format "yyyy-MM-dd HH:mm:ss.fff"
        $path  = Join-Path $outDir "l4d2_$stamp.png"
        $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
        $size = (Get-Item -LiteralPath $path).Length

        if ($bright -lt 2.0) {
            Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
            return [pscustomobject]@{ Ok = $false; Reason = "画面全黑（亮度 $([math]::Round($bright,2))）"; Bright = $bright }
        }

        return [pscustomobject]@{
            Ok = $true
            Path = $path
            Bytes = $size
            Bright = [math]::Round($bright, 2)
            Time = $ts
            W = $w
            H = $h
            Title = $Win.Title
        }
    }
    finally {
        $bmp.Dispose()
    }
}

# ---------- 6. 主流程 ----------
$win = Get-GameWindow
if ($null -eq $win) {
    Write-Output "ERR: 没找到 left4dead2 窗口。先启动游戏（建议 -windowed）。"
    exit 2
}
Write-Output "GAME: pid=$($win.ProcId) hwnd=$($win.Handle) title='$($win.Title)'"
Write-Output "DIR : $outDir"

$first = Save-Shot -Win $win
if (-not $first.Ok) {
    Write-Output "ERR: 第一张就失败 —— $($first.Reason)"
    exit 3
}
Write-Output "SHOT: $($first.Path)  $($first.Bytes) B  $($first.W) x $($first.H)  bright=$($first.Bright)"
Trim-ShotDir -Dir $outDir -Max $KeepShots

if ($Once) {
    $cnt = @(Get-ChildItem -LiteralPath $outDir -Filter "l4d2_*.png" -File).Count
    Write-Output "DONE: -Once 模式，只抓一张。目录现有 $cnt 张。"
    exit 0
}

$n = 1
while ($true) {
    Start-Sleep -Seconds $IntervalSec
    $win = Get-GameWindow
    if ($null -eq $win) {
        Write-Output "EXIT: 游戏已退出，共抓 $n 张。"
        break
    }
    $shot = Save-Shot -Win $win
    if ($shot.Ok) {
        $n++
        Write-Output "SHOT[$n]: $($shot.Path)  $($shot.Bytes) B  bright=$($shot.Bright)"
        Trim-ShotDir -Dir $outDir -Max $KeepShots
    } else {
        Write-Output "SKIP: $($shot.Reason)"
    }
}
exit 0
