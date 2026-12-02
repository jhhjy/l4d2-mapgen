param(
  [string]$Map = "skyscraper_c1",
  [int]$WaitSec = 70,
  [int]$AfterSec = 45
)

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public class Dlg {
  [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr h, EnumProc f, IntPtr p);
  [DllImport("user32.dll")] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  delegate bool EnumProc(IntPtr h, IntPtr p);
  public static string ClickOk(IntPtr parent) {
    string found = "";
    EnumChildWindows(parent, (h, p) => {
      StringBuilder t = new StringBuilder(512);
      StringBuilder c = new StringBuilder(512);
      GetWindowText(h, t, 512);
      GetClassName(h, c, 512);
      string cls = c.ToString();
      string txt = t.ToString();
      if ((cls == "Button" || cls == "button") && (txt.Contains("确定") || txt.Contains("OK"))) {
        found = txt;
        SendMessage(h, 0x00F5, IntPtr.Zero, IntPtr.Zero);
        return false;
      }
      return true;
    }, IntPtr.Zero);
    return found;
  }
}
'@

$steam = "C:\Program Files (x86)\Steam\steam.exe"
$r = "D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2"
$log = "$r\console.log"
if (Test-Path $log) { Remove-Item $log -Force -ErrorAction SilentlyContinue }

"START $Map at $(Get-Date -Format HH:mm:ss)"
& $steam -applaunch 550 "+map $Map" "-condebug" "-developer 1" "-windowed" "-novid" "-nosound" | Out-Null

$deadline = (Get-Date).AddSeconds($WaitSec)
$clicked = 0
$exitedAt = ""
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 3
  $p = Get-Process left4dead2 -ErrorAction SilentlyContinue
  if (-not $p) { $exitedAt = Get-Date -Format HH:mm:ss; break }
  if ($p.MainWindowTitle -eq "Engine Error") {
    $txt = [Dlg]::ClickOk($p.MainWindowHandle)
    if ($txt) { $clicked++; "CLICKED OK($txt) #$clicked at $(Get-Date -Format HH:mm:ss)" }
  }
}

Start-Sleep -Seconds $AfterSec

$p = Get-Process left4dead2 -ErrorAction SilentlyContinue
if ($p) {
  "FINAL title=$($p.MainWindowTitle) mb=$([int]($p.WorkingSet64/1MB)) cpu=$([int]$p.CPU) resp=$($p.Responding) clicked=$clicked"
} else {
  "FINAL game NOT running (exitedAt=$exitedAt clicked=$clicked)"
}
"== log tail =="
if (Test-Path $log) { Get-Content $log -Tail 15 }
