# =====================================================================
# tool/r288b_probe.ps1 —— 诊断：桌面启动器能否在 5.1 下拉起 GUI 窗口
# =====================================================================
# 只做三件事：启动 exe → 隔时间点两次枚举窗口 → 强制清干净整棵进程树。
# 不截图，先把"窗口到底出不出来"这个事实确认掉。
# 之所以要 taskkill /T：启动器是父进程、GUI 是它拉起的 powershell 子进程，
# 只杀父会留下子进程继续占着窗口和标准输出句柄。
# =====================================================================
[CmdletBinding()]
param(
    [string]$Exe = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\地图生成器.exe',
    [int]$ProbeSeconds = 22
)

$ErrorActionPreference = 'Continue'

# 先清掉可能存在的旧实例
Get-Process powershell, pwsh -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowTitle -like '现实坐标*' } |
    ForEach-Object { try { $_.Kill() } catch {} }

"EXE_EXISTS=" + (Test-Path -LiteralPath $Exe)
# 用 cmd 的 start 让 exe 脱离当前进程树，避免继承标准输出句柄导致本脚本收不了尾
$cmd = '/c start "" "' + $Exe + '"'
$starter = Start-Process -FilePath 'C:\Windows\System32\cmd.exe' -ArgumentList $cmd -WindowStyle Hidden -PassThru
"STARTER_PID=$($starter.Id)"
Start-Sleep -Milliseconds 400

function Show-Windows([string]$tag) {
    "--- $tag ---"
    foreach ($p in Get-Process -ErrorAction SilentlyContinue) {
        if ($p.MainWindowHandle -eq 0) { continue }
        if ($p.ProcessName -notin @('powershell', 'pwsh', '地图生成器')) { continue }
        $path = ''
        try { $path = $p.Path } catch {}
        "  {0,-12} PID={1,-7} TITLE={2}`n      PATH={3}" -f $p.ProcessName, $p.Id, $p.MainWindowTitle, $path
    }
}

Start-Sleep -Seconds 8
Show-Windows '启动后 8 秒'

Start-Sleep -Seconds ($ProbeSeconds - 8)
Show-Windows ('启动后 ' + $ProbeSeconds + ' 秒')

# 收尾：按名称清理 GUI 与启动器
foreach ($name in @('地图生成器')) {
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -eq $name } |
        ForEach-Object { try { Stop-Process -Id $_.Id -Force } catch {} }
}
Get-Process powershell, pwsh -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowTitle -like '现实坐标*' } |
    ForEach-Object { try { $_.Kill() } catch {} }

Start-Sleep -Milliseconds 800
"--- 清理后 ---"
"  地图生成器 = " + @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -eq '地图生成器' }).Count
"  powershell GUI = " + @(Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like '现实坐标*' }).Count
"PROBE_DONE"
