# =====================================================================
# tool/r288_desktop_verify.ps1 —— 走「桌面快捷方式」这条真实路径验证生成器
# =====================================================================
# 目的：R286 的验证是直接拿 pwsh 拉起 GUI，绕过了桌面入口。
#       本脚本按用户双击的方式启动，确认：
#         1) 快捷方式能解析到启动器 exe
#         2) 启动器调用的是 Windows PowerShell 5.1（不是 pwsh 7）
#         3) 5.1 下 GUI 窗口真的能渲染出来
#       只截目标窗口（PrintWindow），不拍整个桌面。
#
# 输出：reports/r288_desktop_check.png + 控制台结论
# =====================================================================
[CmdletBinding()]
param(
    [string]$ProjectRoot = 'C:\Users\<user>\Documents\agent-workspace\default-workspace',
    [string]$Shortcut = 'C:\Users\<user>\Desktop\L4D2地图生成器.lnk',
    # 启动器先起 5.1 再建窗体，比直接跑 pwsh 慢，给足时间
    [int]$WaitSeconds = 16
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

# ---- Win32：找窗口、截窗口 ----
# C# 侧只放 P/Invoke，绘图留在 PowerShell 侧（pwsh 7 编译带 System.Drawing 的 C# 会缺依赖）
Add-Type @"
using System;
using System.Runtime.InteropServices;

public class WinCap288 {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);

  [StructLayout(LayoutKind.Sequential)]
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

# 只截窗口自身像素，不含桌面其它内容
function Save-WindowPng([IntPtr]$hWnd, [string]$path) {
    $r = New-Object WinCap288+RECT
    if (-not [WinCap288]::GetWindowRect($hWnd, [ref]$r)) { throw 'GetWindowRect 失败' }
    $w = $r.Right - $r.Left
    $ht = $r.Bottom - $r.Top
    if ($w -le 0 -or $ht -le 0) { throw "窗口尺寸异常：$w x $ht" }
    $bmp = New-Object System.Drawing.Bitmap($w, $ht)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    try {
        $hdc = $g.GetHdc()
        # 2 = PW_RENDERFULLCONTENT，WinForms 用这个才截得到完整内容
        [void][WinCap288]::PrintWindow($hWnd, $hdc, 2)
        $g.ReleaseHdc($hdc)
    } finally { $g.Dispose() }
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    return (Get-Item -LiteralPath $path).Length
}

# 按「进程名 ∈ {powershell, pwsh} 且标题以"现实坐标"开头」找窗口。
# 不能只按标题匹配：豆包客户端自己的窗口标题也含"求生之路"（R286 实测踩过）。
function Find-GuiWindow {
    foreach ($p in Get-Process -ErrorAction SilentlyContinue) {
        if ($p.MainWindowHandle -eq 0) { continue }
        if ($p.ProcessName -notin @('powershell', 'pwsh')) { continue }
        $sb = New-Object System.Text.StringBuilder 512
        [void][WinCap288]::GetWindowText($p.MainWindowHandle, $sb, 512)
        $t = $sb.ToString()
        if ($t -like '现实坐标*') {
            return [pscustomobject]@{ Handle = $p.MainWindowHandle; Proc = $p; Title = $t }
        }
    }
    return $null
}

# 先清掉可能存在的旧实例，避免截到上一次的窗口
Get-Process powershell, pwsh -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowTitle -like '现实坐标*' } |
    ForEach-Object { try { $_.CloseMainWindow() | Out-Null; Start-Sleep -Milliseconds 300; $_.Kill() } catch {} }

# ---- 1) 解析快捷方式，确认目标存在 ----
if (-not (Test-Path -LiteralPath $Shortcut)) { throw "找不到桌面快捷方式：$Shortcut" }
$sh = New-Object -ComObject WScript.Shell
$sc = $sh.CreateShortcut($Shortcut)
"SHORTCUT_TARGET=$($sc.TargetPath)"
"SHORTCUT_WORKDIR=$($sc.WorkingDirectory)"
if (-not (Test-Path -LiteralPath $sc.TargetPath)) { throw "快捷方式目标不存在：$($sc.TargetPath)" }

# ---- 2) 按双击的方式启动 ----
# 用 Start-Process 打开 .lnk，等价于用户双击，能同时验证 shell 解析是否正确
$launcher = Start-Process -FilePath $Shortcut -PassThru
"LAUNCHER_PID=$($launcher.Id)"

$found = $null
try {
    # 轮询等窗口出现，别用固定 sleep 一把梭
    $deadline = (Get-Date).AddSeconds($WaitSeconds)
    while ((Get-Date) -lt $deadline) {
        $found = Find-GuiWindow
        if ($found) { break }
        Start-Sleep -Milliseconds 500
    }
    if (-not $found) {
        "--- 当前可见窗口（排查用）---"
        foreach ($p in Get-Process -ErrorAction SilentlyContinue) {
            if ($p.MainWindowHandle -eq 0) { continue }
            "  {0} | {1}" -f $p.ProcessName, $p.MainWindowTitle
        }
        throw '找不到 GUI 主窗口（powershell/pwsh + 标题以"现实坐标"开头）'
    }

    "WINDOW_TITLE=$($found.Title)"
    "GUI_PROCESS=$($found.Proc.ProcessName)  PID=$($found.Proc.Id)"
    "GUI_PROCESS_PATH=$($found.Proc.Path)"

    [void][WinCap288]::SetForegroundWindow($found.Handle)
    Start-Sleep -Milliseconds 1000

    $out = Join-Path $ProjectRoot 'reports\r288_desktop_check.png'
    $bytes = Save-WindowPng $found.Handle $out
    "SCREENSHOT=$out"
    "SCREENSHOT_BYTES=$bytes"
}
finally {
    # 无论成败都收干净：先凭窗口句柄关进程，再补杀启动器
    if ($found) { try { $found.Proc.CloseMainWindow() | Out-Null } catch {} }
    Start-Sleep -Milliseconds 700
    Get-Process powershell, pwsh -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowTitle -like '现实坐标*' } |
        ForEach-Object { try { $_.Kill() } catch {} }
    Start-Sleep -Milliseconds 400
    if ($launcher -and -not $launcher.HasExited) { try { $launcher.Kill() } catch {} }
}
