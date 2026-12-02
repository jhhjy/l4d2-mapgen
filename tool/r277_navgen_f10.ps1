# ===========================================================================
# r277_navgen_f10.ps1 —— maze_c3 单图 NAV 重建（F10 绑定法，R276 已验证）
# ===========================================================================
# 用法：几何改动并把新 BSP 装进游戏 maps 之后运行；会启动一个游戏实例、
# 自动发 F10 执行 nav_generate、轮询 .nav 落盘、结束后关游戏并回取 BSP/NAV。
# 注意：nav_generate 写的 header 里是“加载时”的 BSP 长度，若引擎随后把
# stringtable 字典写进 BSP，需要再用 r276_fix_nav_header.py 回填。
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$map = 'maze_c3'
$projBsp = Join-Path $root "maps\$map.bsp"
$projNav = Join-Path $root "maps\$map.nav"
$gameMaps = Join-Path $game 'left4dead2\maps'
$gameBsp = Join-Path $gameMaps "$map.bsp"
$gameNav = Join-Path $gameMaps "$map.nav"
$console = Join-Path $game 'left4dead2\console.log'
$cfg = Join-Path $game 'left4dead2\cfg\r277_nav.cfg'
$outJson = Join-Path $root 'reports\r277_navgen_f10.json'

function Get-Sha([string]$p) { if (Test-Path -LiteralPath $p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash } else { '' } }

if (-not (Test-Path -LiteralPath $projBsp)) { throw "缺少编译产物 $projBsp" }
$bspSize = (Get-Item -LiteralPath $projBsp).Length
Write-Host ("[1] 可写 BSP {0} B" -f $bspSize)

Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
Start-Sleep -Seconds 2
Copy-Item -LiteralPath $projBsp -Destination $gameBsp -Force
if (Test-Path -LiteralPath $gameNav) { Move-Item -LiteralPath $gameNav -Destination ($gameNav + '.pre_f10.bak') -Force }

@'
sv_cheats 1
bind F10 "nav_generate"
'@ | Set-Content -LiteralPath $cfg -Encoding ASCII

if (Test-Path -LiteralPath $console) { Remove-Item -LiteralPath $console -Force }

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class R277NavKey {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
    public static void TapF10() {
        keybd_event(0x79, 0x44, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(90);
        keybd_event(0x79, 0x44, 2, UIntPtr.Zero);
    }
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-windowed','-noborder','-novid',
    '-condebug','-console','-nopause','+sv_cheats','1','+exec','r277_nav.cfg',
    '+map',$map,'coop'
) | Out-Null

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$sent = $false
$attempts = 0
$navSize = 0
$stable = 0
$loadedAt = -1
while ($sw.Elapsed.TotalSeconds -lt 420) {
    Start-Sleep -Seconds 5
    $proc = Get-Process left4dead2 -ErrorAction SilentlyContinue
    if (-not $proc) {
        if ($sw.Elapsed.TotalSeconds -gt 60) { Write-Host '[!] 游戏提前退出'; break }
        continue
    }
    if (-not $sent -and (Test-Path -LiteralPath $console)) {
        $tail = (Get-Content -LiteralPath $console -Tail 160 -ErrorAction SilentlyContinue) -join "`n"
        if ($tail -match 'MAZE_SPAWN_START|Creating dictionary maze_c3|Map: maze_c3') {
            $loadedAt = [math]::Round($sw.Elapsed.TotalSeconds, 1)
            $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
            try { [R277NavKey]::ShowWindow($p.MainWindowHandle, 9) | Out-Null } catch { }
            try { [R277NavKey]::SetForegroundWindow($p.MainWindowHandle) | Out-Null } catch { }
            try { (New-Object -ComObject WScript.Shell).AppActivate($p.Id) | Out-Null } catch { }
            Start-Sleep -Milliseconds 900
            [R277NavKey]::TapF10()
            $sent = $true
            $attempts++
            Write-Host ("[2] 地图已加载（{0}s），已发 F10（第 {1} 次）" -f $loadedAt, $attempts)
        }
    }
    if ($sent -and (Test-Path -LiteralPath $gameNav)) {
        $sz = (Get-Item -LiteralPath $gameNav).Length
        if ($sz -gt 1024) {
            if ($sz -eq $navSize) { $stable += 5 } else { $navSize = $sz; $stable = 0 }
            if ($stable -ge 10) { break }
        }
    }
    if ($sent -and $attempts -lt 2 -and $sw.Elapsed.TotalSeconds -gt ($loadedAt + 90) -and -not (Test-Path -LiteralPath $gameNav)) {
        $p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($p) {
            try { [R277NavKey]::SetForegroundWindow($p.MainWindowHandle) | Out-Null } catch { }
            Start-Sleep -Milliseconds 600
            [R277NavKey]::TapF10()
            $attempts++
            Write-Host ("[3] 首次未见 nav，补发 F10（第 {0} 次）" -f $attempts)
        }
    }
}
$sw.Stop()

Get-Process left4dead2 -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch { } }
Start-Sleep -Seconds 3

if (-not (Test-Path -LiteralPath $gameNav)) { throw "F10 法仍未生成 nav（{0:N1}s，F10 次数 {1}）" -f $sw.Elapsed.TotalSeconds, $attempts }
$navBytes = [System.IO.File]::ReadAllBytes($gameNav)
if ($navBytes.Length -lt 1024) { throw "nav 太小：$($navBytes.Length)" }
$embedded = [BitConverter]::ToUInt32($navBytes, 12)
$gameBspSize = (Get-Item -LiteralPath $gameBsp).Length
if ($embedded -ne $gameBspSize) { Write-Host ("[!] nav header {0} != BSP {1}" -f $embedded, $gameBspSize) }

Copy-Item -LiteralPath $gameNav -Destination $projNav -Force
Copy-Item -LiteralPath $gameBsp -Destination $projBsp -Force

$tail = if (Test-Path -LiteralPath $console) { Get-Content -LiteralPath $console -Tail 80 -ErrorAction SilentlyContinue } else { @() }
$navLines = $tail | Select-String -Pattern 'nav|Nav' | ForEach-Object { $_.Line }

$result = [ordered]@{
    round = 'R277'
    map = $map
    method = 'f10_bind_nav_generate'
    f10_attempts = $attempts
    elapsed_sec = [math]::Round($sw.Elapsed.TotalSeconds, 1)
    compile_bsp_bytes = $bspSize
    compile_bsp_sha256 = Get-Sha $gameBsp
    game_bsp_bytes = $gameBspSize
    nav_bytes = $navBytes.Length
    nav_sha256 = Get-Sha $projNav
    nav_header_bsp_size = $embedded
    header_matches_bsp = ($embedded -eq $gameBspSize)
    project_game_same_hash = ((Get-Sha $projBsp) -eq (Get-Sha $gameBsp)) -and ((Get-Sha $projNav) -eq (Get-Sha $gameNav))
    console_tail_nav_lines = $navLines
}
$result | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $outJson -Encoding utf8
$result | ConvertTo-Json -Depth 4
