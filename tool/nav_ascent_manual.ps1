# ===========================================================================
# nav_ascent_manual.ps1 —— 只生成 NAV，不重新编译 BSP/VPK
# ===========================================================================
# 背景：build_ascent_alone.ps1 在“看到 Map: 后等 28 秒”就发 F10 nav_generate，
# 这次加了门垛后第一次 nav_generate 报 No valid walkable seed positions。
# 这里把等待拉长到“看到 Players: 后再等 45 秒”，并允许发两次 nav_generate，
# 用来判断是加载太慢还是几何真的没有可走种子。
# ===========================================================================
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$gameMaps = Join-Path $game 'left4dead2\maps'
$log = Join-Path $game 'left4dead2\console.log'
$mapName = 'maze_ascent'

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
New-Item -ItemType Directory -Force -Path $gameMaps | Out-Null
foreach ($name in @("$mapName.vpk", "zzz_$mapName.vpk")) {
    $p = Join-Path (Join-Path $game 'left4dead2\addons') $name
    if (Test-Path $p) { Move-Item $p ($p + '.bak-manual-nav') -Force }
}
Copy-Item (Join-Path $root "maps\$mapName.bsp") (Join-Path $gameMaps "$mapName.bsp") -Force
Remove-Item (Join-Path $gameMaps "$mapName.nav") -Force -ErrorAction SilentlyContinue
Remove-Item $log -Force -ErrorAction SilentlyContinue

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class ManualNavKey {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
}
'@

Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-condebug','-console','-novid',
  '+sv_cheats','1','+exec','maze_nav_ascent.cfg','+map',$mapName
) | Out-Null

$mapSeen = $false
$playersSeen = $false
for ($i = 0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (-not (Test-Path $log)) { continue }
  $tail = (Get-Content $log -Tail 80 -ErrorAction SilentlyContinue) -join "`n"
  if ($tail -match "Map: $mapName") { $mapSeen = $true }
  if ($tail -match 'Players: .* humans') { $playersSeen = $true }
  if ($mapSeen -and $playersSeen) { break }
}
Write-Host ("mapSeen={0} playersSeen={1}" -f $mapSeen, $playersSeen)
if (-not $mapSeen) { throw '地图没有加载' }
# 玩家出生后再多等一会儿，避免 nav_generate 在客户端还没完全进入世界时跑
Start-Sleep -Seconds 60

$proc = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $proc) { throw '游戏进程不在了' }
try { [ManualNavKey]::ShowWindow($proc.MainWindowHandle, 9) | Out-Null } catch {}
try { [ManualNavKey]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null } catch {}
try { (New-Object -ComObject WScript.Shell).AppActivate($proc.Id) | Out-Null } catch {}
Start-Sleep -Milliseconds 700

for ($attempt = 1; $attempt -le 1; $attempt++) {
  # F9 = autoexec 里已有的 sv_cheats 1; nav_generate; nav_save
  [ManualNavKey]::keybd_event(0x78, 0x43, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 80
  [ManualNavKey]::keybd_event(0x78, 0x43, 2, [UIntPtr]::Zero)
  Start-Sleep -Seconds 1
  # F10 暂时不发：F9 已经带 nav_generate; nav_save，第二次重生成可能把
  # 第一次的有效 NAV 覆盖成 42 字节，先只按一次 F9 做确定性验证。
  # [ManualNavKey]::keybd_event(0x79, 0x44, 0, [UIntPtr]::Zero)
  # Start-Sleep -Milliseconds 80
  # [ManualNavKey]::keybd_event(0x79, 0x44, 2, [UIntPtr]::Zero)
  Write-Host ("nav_generate attempt {0} (F9 only)" -f $attempt)
  $last = 0; $stable = 0
  for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 2
    $navPath = Join-Path $gameMaps "$mapName.nav"
    if (Test-Path $navPath) {
      $size = (Get-Item $navPath).Length
      if ($size -gt 1024) {
        if ($size -eq $last) { $stable += 2 } else { $stable = 0; $last = $size }
        if ($stable -ge 6) { break }
      }
    }
  }
  if (Test-Path (Join-Path $gameMaps "$mapName.nav")) {
    $navSize = (Get-Item (Join-Path $gameMaps "$mapName.nav")).Length
    if ($navSize -gt 1024) { Write-Host ("nav OK {0} bytes" -f $navSize); break }
  }
  Write-Host 'no nav yet, retry'
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
$navPath = Join-Path $gameMaps "$mapName.nav"
if (-not (Test-Path $navPath)) {
  $tail = (Get-Content $log -Tail 40 -ErrorAction SilentlyContinue) -join "`n"
  throw "没有生成 nav；末尾：`n$tail"
}
Copy-Item $navPath (Join-Path $root "maps\$mapName.nav") -Force
# nav_generate 会把 stringtable 字典写回 BSP，必须一起取回
Copy-Item (Join-Path $gameMaps "$mapName.bsp") (Join-Path $root "maps\$mapName.bsp") -Force
Get-Item (Join-Path $root "maps\$mapName.nav"), (Join-Path $root "maps\$mapName.bsp") |
  Select-Object Name, Length, LastWriteTime
