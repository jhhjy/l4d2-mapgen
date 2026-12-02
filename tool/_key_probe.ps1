# 最小按键探针：开图后按 p（getpos，扫描码 0x19），看 console 有没有 setpos 回显
$ErrorActionPreference = 'Continue'
$ws = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log = "$gdir\left4dead2\console.log"
$out = "$ws\reports\walk_run\key_probe.txt"

Add-Type @"
using System;using System.Runtime.InteropServices;
public class KeyProbe {
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte sc,uint f,UIntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a,uint b,bool f);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
  public static void Force(IntPtr h){
    IntPtr fg=GetForegroundWindow(); uint pid=0;
    uint tf=GetWindowThreadProcessId(fg,out pid); uint tt=GetWindowThreadProcessId(h,out pid);
    if(tf!=0&&tt!=0){AttachThreadInput(tt,tf,true);}
    ShowWindow(h,9); BringWindowToTop(h); SetForegroundWindow(h);
    if(tf!=0&&tt!=0){AttachThreadInput(tt,tf,false);}
  }
  public static bool IsFg(IntPtr h){ return GetForegroundWindow()==h; }
  public static void Tap(byte vk,byte sc){ keybd_event(vk,sc,0,UIntPtr.Zero); System.Threading.Thread.Sleep(70); keybd_event(vk,sc,2,UIntPtr.Zero); }
}
"@

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"KEY PROBE $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always','-novid','+map','maze_alone','coop'
)

# 等"真的进了游戏"：console 里出现 NextBot tickrate 说明实体已在跑
$deadline=(Get-Date).AddSeconds(80); $ready=$false
while((Get-Date) -lt $deadline){
    Start-Sleep -Milliseconds 800
    if(Test-Path $log){
        if([IO.File]::ReadAllText($log) -match 'NextBot tickrate'){ $ready=$true; break }
    }
}
"ready=$ready $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
Start-Sleep -Seconds 4

$p=Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
if($p){ [KeyProbe]::Force($p.MainWindowHandle); Start-Sleep -Milliseconds 800
        "fg=$([KeyProbe]::IsFg($p.MainWindowHandle))" | Out-File $out -Append -Encoding utf8 }

[KeyProbe]::Tap(0x56,0x2F)       # v
Start-Sleep -Milliseconds 900
[KeyProbe]::Tap(0x50,0x19)       # p = getpos
Start-Sleep -Milliseconds 1200

$text = [IO.File]::ReadAllText($log)
"--- 命中 setpos 行 ---" | Out-File $out -Append -Encoding utf8
($text -split "`r?`n" | Select-String -Pattern 'setpos|setang|sv_cheats') | ForEach-Object { $_.Line } | Out-File $out -Append -Encoding utf8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
