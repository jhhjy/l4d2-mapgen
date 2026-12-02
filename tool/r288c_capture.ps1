# =====================================================================
# tool/r288c_capture.ps1 —— 用桌面启动器拉起 GUI 并截图（证据脚本）
# =====================================================================
# 与 r288b_probe 同样的方式启动（cmd start 脱离进程树，避免句柄继承卡住本脚本），
# 差别是这里会把目标窗口像素截下来存 PNG，作为"桌面入口可用"的证据。
# =====================================================================
[CmdletBinding()]
param(
    [string]$Exe = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\地图生成器.exe',
    [string]$Out = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r288_desktop_check.png',
    [int]$WaitSeconds = 20
)

$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Drawing

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class WinCap288c {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

function Save-WindowPng([IntPtr]$hWnd, [string]$path) {
    $r = New-Object WinCap288c+RECT
    if (-not [WinCap288c]::GetWindowRect($hWnd, [ref]$r)) { throw 'GetWindowRect 失败' }
    $w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
    if ($w -le 0 -or $ht -le 0) { throw "窗口尺寸异常：$w x $ht" }
    $bmp = New-Object System.Drawing.Bitmap($w, $ht)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    try {
        $hdc = $g.GetHdc()
        [void][WinCap288c]::PrintWindow($hWnd, $hdc, 2)   # 2 = PW_RENDERFULLCONTENT
        $g.ReleaseHdc($hdc)
    } finally { $g.Dispose() }
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    return (Get-Item -LiteralPath $path).Length
}

# 清旧实例
Get-Process powershell, pwsh -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowTitle -like '现实坐标*' } |
    ForEach-Object { try { $_.Kill() } catch {} }

$cmd = '/c start "" "' + $Exe + '"'
$starter = Start-Process -FilePath 'C:\Windows\System32\cmd.exe' -ArgumentList $cmd -WindowStyle Hidden -PassThru
"STARTER_PID=$($starter.Id)"

$found = $null
$deadline = (Get-Date).AddSeconds($WaitSeconds)
while ((Get-Date) -lt $deadline) {
    foreach ($p in Get-Process -ErrorAction SilentlyContinue) {
        if ($p.MainWindowHandle -eq 0) { continue }
        if ($p.ProcessName -notin @('powershell', 'pwsh')) { continue }
        $sb = New-Object System.Text.StringBuilder 512
        [void][WinCap288c]::GetWindowText($p.MainWindowHandle, $sb, 512)
        if ($sb.ToString() -like '现实坐标*') {
            $found = [pscustomobject]@{ Handle = $p.MainWindowHandle; Proc = $p; Title = $sb.ToString() }
            break
        }
    }
    if ($found) { break }
    Start-Sleep -Milliseconds 500
}

if (-not $found) {
    "WINDOW_FOUND=false"
    foreach ($p in Get-Process -ErrorAction SilentlyContinue) {
        if ($p.MainWindowHandle -ne 0 -and $p.ProcessName -in @('powershell','pwsh')) {
            "  {0} | {1}" -f $p.ProcessName, $p.MainWindowTitle
        }
    }
} else {
    "WINDOW_FOUND=true"
    "WINDOW_TITLE=$($found.Title)"
    "GUI_PROCESS=$($found.Proc.ProcessName) PID=$($found.Proc.Id)"
    "GUI_PROCESS_PATH=$($found.Proc.Path)"
    [void][WinCap288c]::SetForegroundWindow($found.Handle)
    Start-Sleep -Milliseconds 1200
    $bytes = Save-WindowPng $found.Handle $Out
    "SCREENSHOT=$Out"
    "SCREENSHOT_BYTES=$bytes"
}

# 收尾：先按窗口关，再按名称兜底，最后确认无残留
if ($found) { try { $found.Proc.CloseMainWindow() | Out-Null } catch {} }
Start-Sleep -Milliseconds 900
Get-Process powershell, pwsh -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowTitle -like '现实坐标*' } |
    ForEach-Object { try { $_.Kill() } catch {} }
Start-Sleep -Milliseconds 500
"RESIDUE_GUI=" + @(Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like '现实坐标*' }).Count
"CAPTURE_DONE"
