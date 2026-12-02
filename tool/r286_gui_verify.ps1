# =====================================================================
# tool/r286_gui_verify.ps1 —— GUI 新增「生成 NAV」开关的渲染验证
# =====================================================================
# 目的：不靠"语法通过"判断界面改动成功，而是真的把窗口拉起来、
#       只截该窗口（PrintWindow，不拍桌面）、确认控件存在，再关掉。
#
# 输出：reports/r286_gui_check.png + 控制台结论
# =====================================================================
[CmdletBinding()]
param(
    [string]$ProjectRoot = 'C:\Users\<user>\Documents\agent-workspace\default-workspace',
    # 等窗口渲染的秒数；机器慢就加大
    [int]$WaitSeconds = 9
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

# ---- Win32：找窗口、截窗口 ----
# C# 侧只放 P/Invoke 声明，不做任何 Bitmap 操作：
# pwsh 7 编译 C# 时引用 System.Drawing 会牵出 Primitives/Common 一串依赖，
# 把绘图留在 PowerShell 侧用 Graphics.FromImage 做，最省事也最稳。
Add-Type @"
using System;
using System.Runtime.InteropServices;

public class WinCap286 {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr h);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);

  [StructLayout(LayoutKind.Sequential)]
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

# 只截窗口自身像素（PrintWindow），不包含桌面其它内容
function Save-WindowPng([IntPtr]$hWnd, [string]$path) {
    $r = New-Object WinCap286+RECT
    if (-not [WinCap286]::GetWindowRect($hWnd, [ref]$r)) { throw 'GetWindowRect 失败' }
    $w = $r.Right - $r.Left
    $ht = $r.Bottom - $r.Top
    if ($w -le 0 -or $ht -le 0) { throw "窗口尺寸异常：$w x $ht" }
    $bmp = New-Object System.Drawing.Bitmap($w, $ht)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    try {
        $hdc = $g.GetHdc()
        # 2 = PW_RENDERFULLCONTENT，WinForms 用这个才截得到完整内容
        [void][WinCap286]::PrintWindow($hWnd, $hdc, 2)
        $g.ReleaseHdc($hdc)
    } finally { $g.Dispose() }
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    return (Get-Item -LiteralPath $path).Length
}

$gui = Join-Path $ProjectRoot 'tool\mapgen-gui.ps1'
if (-not (Test-Path -LiteralPath $gui)) { throw "找不到 GUI：$gui" }

# 先清掉可能存在的旧实例，避免截到上一次的窗口。
# 同样按"pwsh + 现实坐标"精确匹配，绝不误杀豆包客户端。
Get-Process pwsh -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowTitle -like '现实坐标*' } |
    ForEach-Object { try { $_.CloseMainWindow() | Out-Null; Start-Sleep -Milliseconds 300; $_.Kill() } catch {} }

$psExe = (Get-Process -Id $PID).Path
# 不能最小化启动：PrintWindow 对最小化窗口只返回空白图（R286 实测 2.3 KB 空白）。
# 正常显示，测完立刻关闭，窗口存在时间约 12 秒。
$proc = Start-Process -FilePath $psExe -ArgumentList @('-NoProfile', '-STA', '-File', $gui) -PassThru
"LAUNCHED_PID=$($proc.Id)"

try {
    Start-Sleep -Seconds $WaitSeconds
    if ($proc.HasExited) {
        throw ("GUI 进程已退出，exit=" + $proc.ExitCode + "（很可能控件创建异常）")
    }

    # 找 GUI 主窗口。只按"求生之路"匹配会误中豆包客户端自己的窗口（它的会话标题也含这个词，
    # R286 实测踩过），所以必须同时满足两个条件：进程名是 pwsh，标题以"现实坐标"开头。
    $target = [IntPtr]::Zero
    $allTitles = @()
    foreach ($p in Get-Process -ErrorAction SilentlyContinue) {
        if ($p.MainWindowHandle -ne 0) {
            $sb = New-Object System.Text.StringBuilder 512
            [void][WinCap286]::GetWindowText($p.MainWindowHandle, $sb, 512)
            $t = $sb.ToString()
            if ($t) { $allTitles += ("{0} | {1}" -f $p.ProcessName, $t) }
            if ($p.ProcessName -eq 'pwsh' -and $t -like '现实坐标*') { $target = $p.MainWindowHandle; break }
        }
    }
    if ($target -eq [IntPtr]::Zero) {
        "--- 当前可见窗口（排查用）---"
        $allTitles | ForEach-Object { "  $_" }
        throw '找不到 GUI 主窗口（pwsh + 标题以"现实坐标"开头）'
    }
    "WINDOW_FOUND=true"

    [void][WinCap286]::SetForegroundWindow($target)
    Start-Sleep -Milliseconds 900

    $out = Join-Path $ProjectRoot 'reports\r286_gui_check.png'
    $bytes = Save-WindowPng $target $out
    "SCREENSHOT=$out"
    "SCREENSHOT_BYTES=$bytes"
}
finally {
    # 无论成败都关掉，不留后台窗口
    if (-not $proc.HasExited) {
        try { $proc.CloseMainWindow() | Out-Null } catch {}
        Start-Sleep -Milliseconds 600
        if (-not $proc.HasExited) { try { $proc.Kill() } catch {} }
    }
    Get-Process pwsh -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowTitle -like '现实坐标*' } |
        ForEach-Object { try { $_.Kill() } catch {} }
}
