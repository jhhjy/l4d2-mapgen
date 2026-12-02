# R93：把 Left 4 Dead 2 窗口顶到最前并抓屏。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
Add-Type @'
using System;using System.Runtime.InteropServices;
public class R93Win {
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int cx,int cy,uint flags);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
}
'@
$p = Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { 'NO_GAME'; exit 2 }
$h = $p.MainWindowHandle
[R93Win]::ShowWindow($h,9) | Out-Null
[R93Win]::SetWindowPos($h,[IntPtr](-1),0,0,1280,720,0x0040) | Out-Null
[R93Win]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Seconds 3
& "$root\tool\capture-screen.ps1" -OutFile "$root\reports\r93_island_c1_planterA_front.png"
# 取消置顶，避免影响后续窗口
[R93Win]::SetWindowPos($h,[IntPtr](-2),0,0,1280,720,0x0001) | Out-Null
