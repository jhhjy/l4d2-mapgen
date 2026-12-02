# R93：关闭控制台后按 F5-F10 绑定执行机位，并抓屏。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
Add-Type @'
using System;using System.Runtime.InteropServices;
public class R93Fn {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
'@
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { 'NO_GAME'; exit 2 }
[R93Fn]::ShowWindow($p.MainWindowHandle,9) | Out-Null
[R93Fn]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 700

# -console 启动项让控制台默认打开；先 ~ 关闭。
[R93Fn]::Tap(0xC0, 0x29)
Start-Sleep -Milliseconds 800
# F5 开 cheats; F6 god; F7 noclip; F8 director_stop; F9 setpos; F10 setang。
foreach ($k in @(@(0x74,0x3F),@(0x75,0x40),@(0x76,0x41),@(0x77,0x42),@(0x78,0x43),@(0x79,0x44))) {
  [R93Fn]::Tap([byte]$k[0], [byte]$k[1])
  Start-Sleep -Milliseconds 450
}
Start-Sleep -Seconds 2
& "$root\tool\capture-screen.ps1" -OutFile "$root\reports\r93_island_c1_planterA_after_cfg.png"
Get-Content 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log' -Tail 25 |
  Out-File "$root\reports\r93_cfg_console.txt" -Encoding utf8
