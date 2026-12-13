# r522_window_grab.ps1 —— 宿主侧窗口抓图（完全不经过 Steam 截图系统）
# 背景：游戏内 screenshot / jpeg 都会走 Steam 的 ISteamScreenshots，必然在
#       userdata\...\760\remote\550\screenshots 留一份镜像，这是用户反复不能接受的。
#       本脚本用 Win32 PrintWindow 直接抓游戏窗口的合成画面，存 PNG，Steam 一无所知。
# 用法：pwsh -File tool\r522_window_grab.ps1 -ProcessName left4dead2 -OutDir <dir> -Count 12 -IntervalSec 3
param(
    [string]$ProcessName = 'left4dead2',
    [Parameter(Mandatory = $true)][string]$OutDir,
    [int]$Count = 12,
    [int]$IntervalSec = 3,
    [string]$Prefix = 'grab'
)

Add-Type -AssemblyName System.Drawing
if (-not ('WinGrab' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class WinGrab {
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out RECT r);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hwnd);
}
'@
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Get-GameHwnd {
    param([string]$Name)
    $p = Get-Process -Name $Name -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if ($p) { return $p.MainWindowHandle }
    return [IntPtr]::Zero
}

$hwnd = [IntPtr]::Zero
for ($i = 0; $i -lt 40; $i++) {
    $hwnd = Get-GameHwnd -Name $ProcessName
    if ($hwnd -ne [IntPtr]::Zero) { break }
    Start-Sleep -Seconds 2
}
if ($hwnd -eq [IntPtr]::Zero) { Write-Output '{"ok":false,"reason":"窗口句柄未出现"}'; exit 1 }

[void][WinGrab]::SetForegroundWindow($hwnd)
Start-Sleep -Milliseconds 500

$saved = 0
$report = @()
for ($n = 0; $n -lt $Count; $n++) {
    $r = New-Object WinGrab+RECT
    [void][WinGrab]::GetWindowRect($hwnd, [ref]$r)
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    if ($w -le 0 -or $h -le 0) { Start-Sleep -Seconds $IntervalSec; continue }

    $bmp = New-Object System.Drawing.Bitmap $w, $h
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    # flags=2 即 PW_RENDERFULLCONTENT，能抓 D3D 合成后的窗口内容
    $ok = [WinGrab]::PrintWindow($hwnd, $hdc, 2)
    $g.ReleaseHdc($hdc)
    $g.Dispose()

    # 判断是否全黑（PrintWindow 对独占全屏常常返回黑图）
    $pix = $bmp.GetPixel([int]($w / 2), [int]($h / 2))
    $dark = ($pix.R -lt 8 -and $pix.G -lt 8 -and $pix.B -lt 8)

    $file = Join-Path $OutDir ('{0}_{1:D3}.png' -f $Prefix, $n)
    $bmp.Save($file, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    $saved++
    $report += [ordered]@{ index = $n; file = $file; printwindow_ok = $ok; center_rgb = "$($pix.R),$($pix.G),$($pix.B)"; dark = $dark; size = "${w}x${h}" }
    Start-Sleep -Seconds $IntervalSec
}

$report | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $OutDir '_grab_report.json') -Encoding utf8
Write-Output ("抓图完成：{0} 张，输出目录 {1}" -f $saved, $OutDir)