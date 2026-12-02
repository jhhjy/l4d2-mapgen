# R93：先点击游戏画面让焦点回到引擎，再按 F5-F10。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
Add-Type @'
using System;using System.Runtime.InteropServices;
public class R93Fn3 {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,int dx,int dy,int data,UIntPtr e);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(90); keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void Click(int x,int y){ SetCursorPos(x,y); System.Threading.Thread.Sleep(200); mouse_event(0x0002,0,0,0,UIntPtr.Zero); System.Threading.Thread.Sleep(150); mouse_event(0x0004,0,0,0,UIntPtr.Zero); }
}
'@
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { 'NO_GAME'; exit 2 }
[R93Fn3]::ShowWindow($p.MainWindowHandle,9) | Out-Null
[R93Fn3]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 600
[R93Fn3]::Click(640,360)
Start-Sleep -Milliseconds 800
[R93Fn3]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 400

foreach ($k in @(@(0x74,0x3F),@(0x75,0x40),@(0x76,0x41),@(0x77,0x42),@(0x78,0x43),@(0x79,0x44))) {
  [R93Fn3]::Tap([byte]$k[0], [byte]$k[1])
  Start-Sleep -Milliseconds 500
}
Start-Sleep -Seconds 2
& "$root\tool\capture-screen.ps1" -OutFile "$root\reports\r93_island_c1_planterA_direct2.png"
Get-Content 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log' -Tail 30 |
  Out-File "$root\reports\r93_direct_console2.txt" -Encoding utf8
