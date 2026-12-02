# R93：用剪贴板 + Ctrl+V 向 L4D2 控制台输入完整命令，避免 SendKeys 吃空格/回车。
param(
  [string]$Pos = '-2636.3 147.7 821.1',
  [string]$Ang = '320.8 -28.6 0',
  [string]$Out = 'r93_island_c1_planterB_after3.png'
)
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
Add-Type @'
using System;using System.Runtime.InteropServices;
public class R93Paste {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60); keybd_event(vk,sc,2,UIntPtr.Zero); }
  public static void CtrlV(){
    keybd_event(0x11,0x1D,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60);
    keybd_event(0x56,0x2F,0,UIntPtr.Zero); System.Threading.Thread.Sleep(60);
    keybd_event(0x56,0x2F,2,UIntPtr.Zero); System.Threading.Thread.Sleep(60);
    keybd_event(0x11,0x1D,2,UIntPtr.Zero);
  }
}
'@
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { 'NO_GAME'; exit 2 }
[R93Paste]::ShowWindow($p.MainWindowHandle,9) | Out-Null
[R93Paste]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 650

# 当前控制台已关闭：按 ~ 打开。
[R93Paste]::Tap(0xC0, 0x29)
Start-Sleep -Milliseconds 700

$cmds = @(
  'sv_cheats 1',
  'god',
  'noclip',
  'director_stop',
  'setpos ' + $Pos,
  'setang ' + $Ang
)
foreach ($cmd in $cmds) {
  Set-Clipboard -Value $cmd
  Start-Sleep -Milliseconds 120
  [R93Paste]::CtrlV()
  Start-Sleep -Milliseconds 300
  [R93Paste]::Tap(0x0D, 0x1C)  # Enter
  Start-Sleep -Milliseconds 450
}
Start-Sleep -Seconds 2
# 关闭控制台，保留游戏画面
[R93Paste]::Tap(0xC0, 0x29)
Start-Sleep -Seconds 2
& "$root\tool\capture-screen.ps1" -OutFile "$root\reports\$Out"
Get-Content 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log' -Tail 25 |
  Out-File "$root\reports\r93_paste_console.txt" -Encoding utf8
