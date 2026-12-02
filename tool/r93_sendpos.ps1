# R93：在当前 L4D2 窗口里打开控制台，执行机位命令并截图。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @'
using System;using System.Runtime.InteropServices;
public class R93Key {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(80); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
'@
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { 'NO_GAME'; exit 2 }
[R93Key]::ShowWindow($p.MainWindowHandle,9) | Out-Null
[R93Key]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 700

# 打开控制台
[R93Key]::Tap(0xC0, 0x29)
Start-Sleep -Milliseconds 700
[System.Windows.Forms.SendKeys]::SendWait('sv_cheats 1{ENTER}')
Start-Sleep -Milliseconds 450
[System.Windows.Forms.SendKeys]::SendWait('god{ENTER}')
Start-Sleep -Milliseconds 300
[System.Windows.Forms.SendKeys]::SendWait('noclip{ENTER}')
Start-Sleep -Milliseconds 300
[System.Windows.Forms.SendKeys]::SendWait('director_stop{ENTER}')
Start-Sleep -Milliseconds 300
[System.Windows.Forms.SendKeys]::SendWait('setpos -2636.3 147.7 821.1{ENTER}')
Start-Sleep -Milliseconds 300
[System.Windows.Forms.SendKeys]::SendWait('setang 320.8 -28.6 0{ENTER}')
Start-Sleep -Seconds 2
# 关闭控制台再截图
[R93Key]::Tap(0xC0, 0x29)
Start-Sleep -Seconds 2
& "$root\tool\capture-screen.ps1" -OutFile "$root\reports\r93_island_c1_planterB_after2.png"
Get-Content 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log' -Tail 20 | Out-File "$root\reports\r93_sendpos_console.txt" -Encoding utf8
