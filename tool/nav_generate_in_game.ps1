# 地图加载完成后，向 L4D2 控制台注入 nav_generate（正确扫描码 + 日志验证 + 重试）
$ErrorActionPreference = 'Stop'
$game = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $game 'left4dead2\console.log'
$nav = Join-Path $game 'left4dead2\maps\maze_alone.nav'

trap {
    Write-Host ("script_error: " + $_)
    Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
    break
}

Add-Type @"
using System;using System.Runtime.InteropServices;
public class NavGen {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  public static void Key(byte vk,byte sc){
    keybd_event(vk,sc,0,UIntPtr.Zero);
    System.Threading.Thread.Sleep(40);
    keybd_event(vk,sc,2,UIntPtr.Zero);
    System.Threading.Thread.Sleep(70);
  }
  // nav_generate 用到的字符，扫描码按真实键盘布局
  public static void TypeCmd(string s){
    foreach(char c in s){
      switch(c){
        case 'a': Key(0x41,0x1E); break;
        case 'e': Key(0x45,0x12); break;
        case 'g': Key(0x47,0x22); break;
        case 'n': Key(0x4E,0x31); break;
        case 'r': Key(0x52,0x13); break;
        case 't': Key(0x54,0x14); break;
        case 'v': Key(0x56,0x2F); break;
        case '_':
          keybd_event(0x10,0x2A,0,UIntPtr.Zero);   // shift down
          System.Threading.Thread.Sleep(40);
          keybd_event(0xBD,0x0C,0,UIntPtr.Zero);   // minus down (VK_OEM_MINUS)
          System.Threading.Thread.Sleep(40);
          keybd_event(0xBD,0x0C,2,UIntPtr.Zero);   // minus up
          System.Threading.Thread.Sleep(40);
          keybd_event(0x10,0x2A,2,UIntPtr.Zero);   // shift up
          System.Threading.Thread.Sleep(70);
          break;
      }
    }
  }
}
"@

function Send-NavGenerate {
    [NavGen]::Key(0xC0,0x29)   # tilde 打开/切换控制台
    Start-Sleep -Milliseconds 500
    [NavGen]::TypeCmd('nav_generate')
    Start-Sleep -Milliseconds 150
    [NavGen]::Key(0x0D,0x1C)   # enter
    Start-Sleep -Milliseconds 150
}

if (Test-Path $log) { Remove-Item $log -Force }
if (Test-Path $nav) {
    Copy-Item $nav ($nav + '.before_navgen.bak') -Force
    Remove-Item $nav -Force
    Write-Host 'old nav backed up and removed'
}

Write-Host 'launching game...'
Start-Process -FilePath "C:\Program Files (x86)\Steam\Steam.exe" -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
    '+sv_cheats','1','+map','maze_alone','coop'
) | Out-Null

$loaded = $false
for ($i = 0; $i -lt 200; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-Path $log) {
        $tail = Get-Content $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
        if ($tail -match 'Map: maze_alone') { $loaded = $true; break }
    }
}
Write-Host ("loaded={0} after {1}s" -f $loaded, [math]::Round($i * 0.5, 1))
if (-not $loaded) { throw 'map did not load within 100s' }
Start-Sleep -Seconds 8

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { throw 'game process not found after load' }
[NavGen]::ShowWindow($p.MainWindowHandle, 9) | Out-Null
[NavGen]::SetWindowPos($p.MainWindowHandle, [IntPtr]::Zero, 0, 0, 1280, 720, 0x0040) | Out-Null
[NavGen]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 2

Write-Host 'send attempt 1...'
Send-NavGenerate

# 观察 25 秒：nav 文件出现 或 日志有 nav 反馈
$seen = $false
for ($i = 0; $i -lt 25; $i++) {
    Start-Sleep -Seconds 1
    if (Test-Path $nav) { $seen = $true; break }
    $tail = Get-Content $log -Tail 30 -ErrorAction SilentlyContinue | Out-String
    if ($tail -match 'nav_generate|Nav mesh|Generating nav|Unknown command') { $seen = $true; break }
}
Write-Host ("first_attempt_seen={0}" -f $seen)

if (-not $seen) {
    Write-Host 'send attempt 2 (retry)...'
    [NavGen]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
    Start-Sleep -Seconds 1
    Send-NavGenerate
}

# 等 nav 文件落盘（历史经验 nav_generate 约 16-25 秒）
$waited = 0
$navReady = $false
while ($waited -lt 180) {
    Start-Sleep -Seconds 5
    $waited += 5
    if (Test-Path $nav) {
        $sz = (Get-Item $nav).Length
        if ($sz -ge 1024) { $navReady = $true; break }
    }
    if (-not (Get-Process left4dead2 -ErrorAction SilentlyContinue)) {
        Write-Host 'game exited unexpectedly'
        break
    }
}
Write-Host ("navReady={0} waited={1}s" -f $navReady, $waited)

# 日志证据
Write-Output '--- nav/log evidence ---'
if (Test-Path $log) {
    Get-Content $log | Select-String -Pattern 'nav_generate|Nav mesh|Generating|Unknown command|Could not|nav' |
        Select-Object -Last 15 | ForEach-Object { $_.Line }
}

Start-Sleep -Seconds 2
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Write-Host ("game_closed={0}" -f (-not [bool](Get-Process left4dead2 -ErrorAction SilentlyContinue)))
if (Test-Path $nav) {
    $b = [System.IO.File]::ReadAllBytes($nav)
    $bspEmbed = [BitConverter]::ToUInt32($b, 12)
    Write-Host ("nav size={0} bspEmbedded={1} (expect 15424608)" -f $b.Length, $bspEmbed)
} else {
    Write-Host 'nav MISSING'
}