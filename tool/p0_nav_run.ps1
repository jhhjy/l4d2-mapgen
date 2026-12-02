$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$cfgDir = Join-Path $g 'left4dead2\cfg'
$log = Join-Path $g 'left4dead2\console.log'
$nav = Join-Path $g 'left4dead2\maps\maze_alone.nav'
$w = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Say 'phase0 kill game'
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Say 'phase1 setup F9 bind'
$bind = 'bind f9 "sv_cheats 1; nav_generate; nav_save"'
$auto = Join-Path $cfgDir 'autoexec.cfg'
if (Test-Path $auto) {
    Copy-Item $auto (Join-Path $cfgDir ("autoexec.cfg.bak-" + $stamp)) -Force
    $txt = Get-Content $auto -Raw
    if ($txt -notmatch 'nav_generate') { Add-Content -Path $auto -Value $bind -Encoding ASCII }
} else {
    Set-Content -Path $auto -Value $bind -Encoding ASCII
}
$navbind = Join-Path $cfgDir 'navbind.cfg'
[System.IO.File]::WriteAllLines($navbind, [string[]]@('echo DSH_NAVBIND_LOADED', $bind), [System.Text.Encoding]::ASCII)
$check = Select-String -Path $auto -Pattern 'nav_generate' -SimpleMatch
Say ("bind in autoexec = " + ($null -ne $check))

Say 'phase2 purge stale loose nav/log'
if (Test-Path $nav) { Remove-Item $nav -Force }
if (Test-Path $log) { Remove-Item $log -Force }
$looseBsp = Join-Path $g 'left4dead2\maps\maze_alone.bsp'
if (Test-Path $looseBsp) { Say ("WARN loose bsp exists = " + (Get-Item $looseBsp).Length) } else { Say 'loose bsp absent (good)' }

$t0 = Get-Date
Say 'phase3 launch game'
Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
    '-insecure','+sv_cheats','1','+map','maze_alone','+exec','navbind.cfg','coop'
) | Out-Null

$loaded = $false
for ($i = 0; $i -lt 240; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-Path $log) {
        $tail = Get-Content $log -Tail 30 -ErrorAction SilentlyContinue | Out-String
        if ($tail -match 'Map: maze_alone') { $loaded = $true; break }
    }
}
Say ("phase3 map loaded=" + $loaded + " after " + [math]::Round($i * 0.5, 1) + "s")
if (-not $loaded) { Say 'FATAL map not loaded'; if (Test-Path $log) { Get-Content $log -Tail 30 }; exit 2 }

$ready = $false
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Milliseconds 500
    $tail = Get-Content $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
    if ($tail -match 'Unfreezing team|Loading: \d') { $ready = $true; break }
}
Say ("phase4 players ready=" + $ready)
Start-Sleep -Seconds 6

Add-Type @'
using System;using System.Runtime.InteropServices;
public class P0Nav {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
}
'@

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Say 'FATAL game exited before tap'; exit 3 }
[void][P0Nav]::ShowWindow($p.MainWindowHandle, 9)
[void][P0Nav]::SetForegroundWindow($p.MainWindowHandle)
Start-Sleep -Seconds 2
Say 'phase5 tap F9'
[P0Nav]::keybd_event(0x78, 0x43, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 90
[P0Nav]::keybd_event(0x78, 0x43, 2, [UIntPtr]::Zero)

$got = $false
for ($s = 0; $s -lt 300; $s += 5) {
    Start-Sleep -Seconds 5
    if (Test-Path $nav) {
        $it = Get-Item $nav
        if ($it.Length -ge 30000 -and $it.LastWriteTime -gt $t0) { $got = $true; break }
    }
    if (-not (Get-Process left4dead2 -ErrorAction SilentlyContinue)) { Say 'game exited while waiting'; break }
    if (($s % 30) -eq 0) {
        $nv = if (Test-Path $nav) { (Get-Item $nav).Length } else { 'none' }
        Say ("waiting " + $s + "s nav=" + $nv)
    }
}
Say ("phase6 nav generated=" + $got)

if (Test-Path $log) {
    Say '--- log evidence ---'
    Get-Content $log | Select-String -Pattern 'nav_generate|nav_save|Nav mesh|Generating nav|Unknown command|DSH_NAVBIND|Degenerate' |
        Select-Object -Last 30 | ForEach-Object { Say ("LOG: " + $_.Line) }
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if (Test-Path $nav) {
    $b = [System.IO.File]::ReadAllBytes($nav)
    $bspSize = [BitConverter]::ToUInt32($b, 12)
    $ver = [BitConverter]::ToUInt32($b, 4)
    Say ("phase7 nav size=" + $b.Length + " ver=" + $ver + " bspEmbedded=" + $bspSize + " (expect 15424608)")
    $dest = Join-Path $w 'maps\maze_alone.nav'
    if (Test-Path $dest) { Copy-Item $dest (Join-Path $w ("maps\maze_alone.nav.bak-" + $stamp)) -Force }
    Copy-Item $nav $dest -Force
    Say 'phase7 nav copied to workspace'
} else {
    Say 'phase7 nav MISSING'
    exit 4
}
Say 'DONE_OK'