# r524_game_daemon.ps1 —— 游戏守护进程（把“起停游戏 + 抓图”从 Agent 手里剥出来）
#
# 为什么需要它：
#   Agent 直接启动 left4dead2.exe 属于“桌面控制”，每次都要向用户申请权限；
#   而你这边的授权卡片显示不出来，任务就卡死。
#   本脚本由你在本机双击运行一次（或加开机自启），常驻在你的桌面会话里。
#   Agent 之后只做一件事：往队列目录写一个 job.json。起游戏、等进图、抓图、
#   关游戏、写结果，全部由这个守护进程完成，Agent 不再触碰 GUI，也就不会再弹授权。
#
# 用法：
#   1) 双击本脚本（右键“使用 PowerShell 运行”），窗口不要关；
#   2) Agent 写 job：D:\L4D2_Work\_r517\jobqueue\job.json
#   3) 结果：同目录 result_<时间戳>.json，抓图落在 job 指定的 outdir
#
# job.json 字段：
#   action     : "launch" | "stop" | "ping"
#   map        : 地图名，如 r523_light
#   args       : 额外启动参数数组（可选）
#   waitSec    : 进图后等待秒数，默认 45
#   grabCount  : 抓图张数，默认 6
#   grabGapSec : 抓图间隔秒，默认 3
#   outDir     : 抓图输出目录
#   killAfter  : true/false，抓完是否关游戏，默认 true

param(
    [string]$QueueDir = 'D:\L4D2_Work\_r517\jobqueue',
    [string]$GameExe  = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe',
    [string]$SteamShots = 'C:\Program Files (x86)\Steam\userdata\1588965629\760\remote\550\screenshots'
)

Add-Type -AssemblyName System.Drawing
if (-not ('WinGrab2' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class WinGrab2 {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out RECT r);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hwnd);
}
'@
}

New-Item -ItemType Directory -Force -Path $QueueDir | Out-Null
Write-Host "[守护] 队列目录：$QueueDir"
Write-Host "[守护] 等待 job.json ……（窗口保持开着即可）"

function Write-Result {
    param([string]$Stamp, [hashtable]$Data)
    $p = Join-Path $QueueDir ("result_{0}.json" -f $Stamp)
    $Data | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $p -Encoding utf8
    Write-Host "[守护] 结果已写：$p"
}

function Get-GameHwnd {
    $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if ($p) { return $p.MainWindowHandle } else { return [IntPtr]::Zero }
}

function Grab-Shots {
    param([string]$OutDir, [int]$Count, [int]$Gap, [string]$Prefix)
    New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
    $hwnd = [IntPtr]::Zero
    for ($i = 0; $i -lt 30; $i++) {
        $hwnd = Get-GameHwnd
        if ($hwnd -ne [IntPtr]::Zero) { break }
        Start-Sleep -Seconds 2
    }
    if ($hwnd -eq [IntPtr]::Zero) { return @{ ok = $false; reason = '窗口未出现' } }
    [void][WinGrab2]::SetForegroundWindow($hwnd)
    Start-Sleep -Milliseconds 400
    $files = @()
    for ($n = 0; $n -lt $Count; $n++) {
        $r = New-Object WinGrab2+RECT
        [void][WinGrab2]::GetWindowRect($hwnd, [ref]$r)
        $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
        if ($w -le 0 -or $h -le 0) { Start-Sleep -Seconds $Gap; continue }
        $bmp = New-Object System.Drawing.Bitmap $w, $h
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $hdc = $g.GetHdc()
        $ok = [WinGrab2]::PrintWindow($hwnd, $hdc, 2)
        $g.ReleaseHdc($hdc); $g.Dispose()
        $f = Join-Path $OutDir ('{0}_{1:D3}.png' -f $Prefix, $n)
        $bmp.Save($f, [System.Drawing.Imaging.ImageFormat]::Png)
        $bmp.Dispose()
        $files += $f
        Start-Sleep -Seconds $Gap
    }
    return @{ ok = $true; count = $files.Count; files = $files; size = "${w}x${h}" }
}

$lastHash = ''
while ($true) {
    $jobPath = Join-Path $QueueDir 'job.json'
    if (Test-Path -LiteralPath $jobPath) {
        $raw = Get-Content -LiteralPath $jobPath -Raw
        $hash = (Get-FileHash -LiteralPath $jobPath -Algorithm SHA256).Hash
        if ($hash -ne $lastHash) {
            $lastHash = $hash
            $job = $raw | ConvertFrom-Json
            $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
            Write-Host "[守护] 收到 job：$($job.action) / $($job.map)"

            if ($job.action -eq 'ping') {
                Write-Result $stamp @{ ok = $true; action = 'ping'; time = $stamp }
            }
            elseif ($job.action -eq 'stop') {
                Stop-Process -Name left4dead2 -Force -ErrorAction SilentlyContinue
                Write-Result $stamp @{ ok = $true; action = 'stop'; time = $stamp }
            }
            elseif ($job.action -eq 'launch') {
                # 先清场，避免“只能一个实例”
                Stop-Process -Name left4dead2 -Force -ErrorAction SilentlyContinue
                Start-Sleep -Seconds 3
                $waitSec = if ($job.waitSec) { [int]$job.waitSec } else { 45 }
                $count = if ($job.grabCount) { [int]$job.grabCount } else { 6 }
                $gap = if ($job.grabGapSec) { [int]$job.grabGapSec } else { 3 }
                $extra = @()
                if ($job.args) { $extra = @($job.args) }
                $base = @('-console','-condebug','-novid','-windowed','-noborder','-w','1920','-h','1080','+sv_lan','1','+sv_cheats','1','+map',$job.map)
                Start-Process -FilePath $GameExe -ArgumentList ($base + $extra)
                Start-Sleep -Seconds $waitSec
                $grab = Grab-Shots -OutDir $job.outDir -Count $count -Gap $gap -Prefix $job.map
                $steamCount = (Get-ChildItem -LiteralPath $SteamShots -File -ErrorAction SilentlyContinue | Measure-Object).Count
                if ($job.killAfter -ne $false) {
                    Stop-Process -Name left4dead2 -Force -ErrorAction SilentlyContinue
                }
                Write-Result $stamp @{ ok = $grab.ok; action = 'launch'; map = $job.map; grab = $grab; steam_shots = $steamCount; time = $stamp }
            }
            else {
                Write-Result $stamp @{ ok = $false; reason = "未知 action：$($job.action)" }
            }
        }
    }
    Start-Sleep -Seconds 5
}
