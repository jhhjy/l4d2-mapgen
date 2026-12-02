$ErrorActionPreference = 'Stop'
$g = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = Join-Path $g 'left4dead2\console.log'
$shots = 'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\p0_follow'
New-Item -ItemType Directory -Force -Path $shots | Out-Null

function Say($m) { Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Add-Type @"
using System;using System.Runtime.InteropServices;
public class P0Follow {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int hh,uint f);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); System.Threading.Thread.Sleep(110); }
  public static void Down(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); }
  public static void Up(byte vk,byte sc){ keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@
Add-Type -AssemblyName System.Drawing

function Cap([string]$name) {
  try {
    $bmp = New-Object System.Drawing.Bitmap 1280,720
    $gr = [System.Drawing.Graphics]::FromImage($bmp)
    $gr.CopyFromScreen(0,0,0,0,[System.Drawing.Size]::new(1280,720))
    $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
    $gr.Dispose(); $bmp.Dispose()
  } catch { Say ("cap skip: " + $_.Exception.Message) }
}

function Get-Pos {
  [P0Follow]::Tap(0x50,0x19) # P = getpos
  Start-Sleep -Milliseconds 350
  $tail = Get-Content $log -Tail 40 -ErrorAction SilentlyContinue
  $line = $tail | Select-String -Pattern 'setpos (-?\d+\.\d+) (-?\d+\.\d+) (-?\d+\.\d+)' | Select-Object -Last 1
  if (-not $line) { return $null }
  $m = [regex]::Match($line.Line, 'setpos (-?\d+\.\d+) (-?\d+\.\d+) (-?\d+\.\d+)')
  if (-not $m.Success) { return $null }
  return [pscustomobject]@{ X=[double]$m.Groups[1].Value; Y=[double]$m.Groups[2].Value; Z=[double]$m.Groups[3].Value }
}

# --- launch ---
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item $log -Force }
Say 'launching'
Start-Process -FilePath 'C:\Program Files (x86)\Steam\Steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-windowed','-novid','-console','-condebug','-nopause',
    '-insecure','+sv_cheats','1','+map','maze_alone','coop'
) | Out-Null

$loaded = $false
for ($i=0; $i -lt 240; $i++) {
  Start-Sleep -Milliseconds 500
  if (Test-Path $log) {
    $t = Get-Content $log -Tail 30 -ErrorAction SilentlyContinue | Out-String
    if ($t -match 'Map: maze_alone') { $loaded = $true; break }
  }
}
Say ("loaded=" + $loaded + " after " + [math]::Round($i*0.5,1) + "s")
if (-not $loaded) { if (Test-Path $log) { Get-Content $log -Tail 25 }; exit 2 }

$ready = $false
for ($i=0; $i -lt 120; $i++) {
  Start-Sleep -Milliseconds 500
  $t = Get-Content $log -Tail 40 -ErrorAction SilentlyContinue | Out-String
  if ($t -match 'Unfreezing team|Loading: \d') { $ready = $true; break }
}
Say ("ready=" + $ready)
Start-Sleep -Seconds 20

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Say 'game gone'; exit 3 }
[P0Follow]::ShowWindow($p.MainWindowHandle,9) | Out-Null
[P0Follow]::SetWindowPos($p.MainWindowHandle,[IntPtr]::Zero,0,0,1280,720,0x0040) | Out-Null
[P0Follow]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 1
[P0Follow]::SetCursorPos(640,360)
[P0Follow]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
[P0Follow]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
# 打开控制台发 status
[P0Follow]::Tap(0xC0,0x29)
Start-Sleep -Milliseconds 600
$st = 'status'
foreach($c in $st.ToCharArray()){
  $idx = [int][char]$c - [int][char]'a'
  if($idx -ge 0 -and $idx -le 25){
    $vk = [byte]([int][char]::ToUpperInvariant($c))
    $sc = [byte](0x1E + $idx)
    [P0Follow]::Down($vk,$sc); Start-Sleep -Milliseconds 40; [P0Follow]::Up($vk,$sc); Start-Sleep -Milliseconds 60
  }
}
[P0Follow]::Tap(0x0D,0x1C)
Start-Sleep -Milliseconds 800
[P0Follow]::Tap(0xC0,0x29) # 关控制台
Start-Sleep -Milliseconds 400
Cap "p0_00_start.png"
$p0 = Get-Pos
Say ("start pos = " + $(if($p0){"({0},{1})" -f [math]::Round($p0.X),[math]::Round($p0.Y)}else{'null'}))

# --- 玩家前进 ~12 秒 ---
Say 'walking forward 12s'
[P0Follow]::Down(0x57,0x11) # W
$positions = @()
for($s=0; $s -lt 12; $s++){
  Start-Sleep -Seconds 1
  $pp = Get-Pos
  if($pp){ $positions += $pp; Say ("  t={0}s pos=({1},{2})" -f ($s+1), [math]::Round($pp.X), [math]::Round($pp.Y)) }
  if(($s % 4) -eq 3){ Cap ("p0_walk_{0}.png" -f $s) }
}
[P0Follow]::Up(0x57,0x11)
Start-Sleep -Milliseconds 500

# --- 再发 status 抓 bot 坐标 ---
[P0Follow]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 300
[P0Follow]::Tap(0xC0,0x29)
Start-Sleep -Milliseconds 600
foreach($c in 'status'.ToCharArray()){
  $idx = [int][char]$c - [int][char]'a'
  if($idx -ge 0 -and $idx -le 25){
    $vk=[byte]([int][char]::ToUpperInvariant($c)); $sc=[byte](0x1E+$idx)
    [P0Follow]::Down($vk,$sc); Start-Sleep -Milliseconds 40; [P0Follow]::Up($vk,$sc); Start-Sleep -Milliseconds 60
  }
}
[P0Follow]::Tap(0x0D,0x1C)
Start-Sleep -Milliseconds 800
[P0Follow]::Tap(0xC0,0x29)
Start-Sleep -Milliseconds 400
Cap "p0_01_end.png"

# --- 解析 ---
Say '--- log evidence ---'
$all = Get-Content $log -ErrorAction SilentlyContinue
$all | Select-String -Pattern 'Map: maze_alone|BOT active|bot |Bot |Degenerate|Nav mesh|navigation' | Select-Object -Last 40 | ForEach-Object { Say ("LOG: " + $_.Line) }
Say '--- status lines ---'
$all | Select-String -Pattern '^\s*#\d|"Rochelle"|"Coach"|"Ellis"|"Nick"|"Bill"|"Zoey"|"Francis"|"Louis"|\d+ bots? |Player Euler' | Select-Object -Last 25 | ForEach-Object { Say ("ST: " + $_.Line) }

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Say ("positions=" + $positions.Count)
$positions | ForEach-Object { Say ("POS {0},{1}" -f [math]::Round($_.X),[math]::Round($_.Y)) }
Say 'DONE_FOLLOW'
