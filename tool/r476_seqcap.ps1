# r476_seqcap.ps1 —— 连续抓帧（轻量录屏），拼一张接触表，原始帧放回收站
# 用途：不依赖任何录屏软件，用 PrintWindow 连续向游戏窗口 DC 取帧，得到"每秒 N 帧"的序列；
#       再拼一张接触表供审阅。用户规则：录一次 → 用完即删（进回收站）→ 才能录下一次。
# 关键写法（踩过的坑）：C# 里只声明 user32，Bitmap/Graphics 一律放 PowerShell 侧。
#   pwsh 7 的 System.Drawing 被转发到 System.Drawing.Common / System.Private.Windows.GdiPlus，
#   C# 里若直接用 Bitmap 会连环报 CS1069/CS0012。
# 示例：pwsh -File tool\r476_seqcap.ps1 -Title 'Left 4 Dead 2' -Seconds 10 -Fps 2

param(
  [string]$Title = 'Left 4 Dead 2',
  [int]$Seconds = 10,
  [double]$Fps = 2,
  [string]$OutDir = 'D:\L4D2_Work\shots\r476_seq',
  [int]$CellWidth = 480,
  [int]$Cols = 5,
  [switch]$KeepFrames                # 默认不保留原始帧；开了才留在盘上
)

$ErrorActionPreference = 'Stop'

# ---------- 0. 依赖 ----------
Add-Type -AssemblyName System.Drawing.Common -ErrorAction SilentlyContinue
Add-Type -AssemblyName System.Drawing -ErrorAction SilentlyContinue
Add-Type -AssemblyName Microsoft.VisualBasic -ErrorAction SilentlyContinue

if (-not ('R476Win32' -as [type])) {
  Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public class R476Win32
{
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }

    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdcBlt, uint nFlags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr hWnd);
}
'@
}

# ---------- 1. 找窗口 ----------
function Get-TargetWindow {
  param([string]$Part)
  # 游戏这类有主窗口的进程直接取主窗口句柄，比枚举更稳
  $proc = Get-Process -ErrorAction SilentlyContinue |
          Where-Object { $_.MainWindowTitle -and $_.MainWindowTitle.IndexOf($Part, [StringComparison]::OrdinalIgnoreCase) -ge 0 -and $_.MainWindowHandle -ne [IntPtr]::Zero } |
          Select-Object -First 1
  if ($null -eq $proc) { return $null }
  [pscustomobject]@{ Handle = $proc.MainWindowHandle; Title = $proc.MainWindowTitle; ProcId = $proc.Id }
}

# ---------- 2. 抓一帧落盘 ----------
function Save-Frame {
  param($Win, [string]$Path)
  if (-not [R476Win32]::IsWindow($Win.Handle)) { return '窗口已失效' }
  $rect = New-Object R476Win32+RECT
  if (-not [R476Win32]::GetWindowRect($Win.Handle, [ref]$rect)) { return 'GetWindowRect 失败' }
  $w = $rect.Right - $rect.Left
  $h = $rect.Bottom - $rect.Top
  if ($w -le 0 -or $h -le 0) { return '窗口尺寸为 0' }

  $bmp = $null
  # 先 PW_RENDERFULLCONTENT(2)，失败再退普通模式(0)
  foreach ($flag in @(2, 0)) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    $ok = $false
    try { $ok = [R476Win32]::PrintWindow($Win.Handle, $hdc, $flag) }
    finally { $g.ReleaseHdc($hdc); $g.Dispose() }
    if ($ok) { break }
    $bmp.Dispose(); $bmp = $null
  }
  if ($null -eq $bmp) { return 'PrintWindow 两种模式都失败' }
  $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
  $bmp.Dispose()
  return $null
}

# ---------- 3. 定位窗口并准备目录 ----------
$win = Get-TargetWindow -Part $Title
if ($null -eq $win) {
  Write-Host "找不到标题包含「$Title」的窗口，未开始录制。" -ForegroundColor Yellow
  exit 2
}
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$frameDir = Join-Path $OutDir 'frames'
if (Test-Path -LiteralPath $frameDir) { Remove-Item -LiteralPath $frameDir -Recurse -Force }
New-Item -ItemType Directory -Force -Path $frameDir | Out-Null

# ---------- 4. 连续抓帧 ----------
$count = [int][Math]::Round($Seconds * $Fps)
$delayMs = [int](1000 / $Fps)
$t0 = Get-Date
$fail = ''
for ($i = 0; $i -lt $count; $i++) {
  $path = Join-Path $frameDir ('f_{0:D4}.png' -f $i)
  $err = Save-Frame -Win $win -Path $path
  if ($err) { $fail = $err; break }
  Start-Sleep -Milliseconds $delayMs
}
$elapsed = ((Get-Date) - $t0).TotalSeconds

$frames = @(Get-ChildItem -LiteralPath $frameDir -Filter '*.png' -File | Sort-Object Name)
if ($frames.Count -eq 0) {
  Write-Host "没有抓到帧：$fail" -ForegroundColor Yellow
  exit 3
}

# ---------- 5. 拼接触表（每格标帧号，便于指认"第几帧出的问题"） ----------
$first = [System.Drawing.Image]::FromFile($frames[0].FullName)
$cellH = [int]($CellWidth * $first.Height / $first.Width)
$first.Dispose()
$rows = [int][Math]::Ceiling($frames.Count / $Cols)
$sheet = New-Object System.Drawing.Bitmap ($Cols * $CellWidth), ($rows * $cellH)
$gs = [System.Drawing.Graphics]::FromImage($sheet)
$gs.Clear([System.Drawing.Color]::Black)
$font = New-Object System.Drawing.Font('Consolas', 12)
$brush = [System.Drawing.Brushes]::White
for ($i = 0; $i -lt $frames.Count; $i++) {
  $img = [System.Drawing.Image]::FromFile($frames[$i].FullName)
  $col = $i % $Cols
  $row = [int][Math]::Floor($i / $Cols)
  $gs.DrawImage($img, $col * $CellWidth, $row * $cellH, $CellWidth, $cellH)
  $gs.DrawString(('{0:D4}' -f $i), $font, $brush, ($col * $CellWidth + 4), ($row * $cellH + 4))
  $img.Dispose()
}
$gs.Dispose()
$sheetPath = Join-Path $OutDir 'contact_sheet.png'
$sheet.Save($sheetPath, [System.Drawing.Imaging.ImageFormat]::Png)
$sheet.Dispose()

# ---------- 6. 原始帧进回收站（用户规则：删完才能录下一次） ----------
$toRecycle = $false
if (-not $KeepFrames) {
  [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory(
    $frameDir,
    [Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,
    [Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin)
  $toRecycle = $true
}

$sheetBytes = (Get-Item -LiteralPath $sheetPath).Length
Write-Host ("帧数={0}  实抓时长={1:N1}s  接触表={2} ({3:N0} B)  原始帧已进回收站={4}" -f $frames.Count, $elapsed, $sheetPath, $sheetBytes, $toRecycle)
