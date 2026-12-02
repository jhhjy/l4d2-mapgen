$dir = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
$maps = Join-Path $dir "left4dead2\maps"
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Copy-Item "C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\navtest.bsp" (Join-Path $maps "navtest.bsp") -Force
Remove-Item (Join-Path $maps "navtest.nav") -Force -ErrorAction SilentlyContinue

Add-Type @"
using System;using System.Runtime.InteropServices;
public class KB {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte scan,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  public static void Tap(byte vk,byte scan){ keybd_event(vk,scan,0,UIntPtr.Zero); System.Threading.Thread.Sleep(30); keybd_event(vk,scan,2,UIntPtr.Zero); System.Threading.Thread.Sleep(40); }
}
"@

$p = Start-Process -FilePath "$dir\left4dead2.exe" -ArgumentList @(
  '-game','left4dead2','-windowed','-w','1280','-h','720','-noborder','-novid','-condebug','-nopause','+map','navtest'
) -PassThru
Start-Sleep -Seconds 70
$ws = New-Object -ComObject WScript.Shell
$ws.AppActivate($p.Id) | Out-Null
Start-Sleep -Seconds 1
$p.Refresh()
[KB]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Seconds 1

function TypeStr([string]$s) {
  foreach ($ch in $s.ToCharArray()) {
    if ($ch -eq ' ') { [KB]::Tap(0x20,0x39); continue }
    $vk = [byte][char]::ToUpper($ch)
    [KB]::Tap($vk,0)
  }
}
function Enter(){ [KB]::Tap(0x0D,0x1C) }

# 打开控制台（~ / `）
[KB]::Tap(0xC0,0x29)
Start-Sleep -Seconds 1
TypeStr "sv_cheats 1"; Enter; Start-Sleep -Seconds 1
TypeStr "nav_generate"; Enter; Start-Sleep -Seconds 30
TypeStr "nav_analyze"; Enter; Start-Sleep -Seconds 15
TypeStr "nav_save"; Enter; Start-Sleep -Seconds 8

Get-ChildItem $maps -Filter 'navtest.nav' | Select-Object Name,Length,LastWriteTime
Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
