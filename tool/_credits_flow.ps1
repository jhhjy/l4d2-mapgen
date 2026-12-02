# credits 图到底会不会自己结束：开图后直接进 credits，分别在 20/40/60 秒截图
$ErrorActionPreference = 'Continue'
$ws='C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir='D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log="$gdir\left4dead2\console.log"
$shots="$ws\reports\walk_run"
$out="$shots\credits_flow.txt"

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
$scr=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds

function Cap([string]$name){
  try{
    $src=New-Object System.Drawing.Bitmap $scr.Width,$scr.Height
    $gs=[System.Drawing.Graphics]::FromImage($src)
    $gs.CopyFromScreen($scr.X,$scr.Y,0,0,[System.Drawing.Size]::new($scr.Width,$scr.Height))
    $dst=New-Object System.Drawing.Bitmap 1280,720
    $gd=[System.Drawing.Graphics]::FromImage($dst)
    $gd.DrawImage($src,0,0,1280,720)
    $dst.Save((Join-Path $shots $name),[System.Drawing.Imaging.ImageFormat]::Png)
    $gs.Dispose();$src.Dispose();$gd.Dispose();$dst.Dispose()
  }catch{ "capfail $name" | Out-File $out -Append -Encoding utf8 }
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"CREDITS FLOW $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','+map','credits','coop')

$deadline=(Get-Date).AddSeconds(70); $ready=$false
while((Get-Date) -lt $deadline){
  Start-Sleep -Milliseconds 800
  if(Test-Path $log){ if([IO.File]::ReadAllText($log) -match 'Map: credits'){ $ready=$true; break } }
}
"ready=$ready $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8

foreach($t in 1..3){
  Start-Sleep -Seconds 20
  Cap ("cred_" + $t + ".png")
  "shot $t at $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
  $t2=[IO.File]::ReadAllText($log)
  if($t2 -match 'Disconnect|Host_Disconnect|returned to menu'){ "  -> disconnect detected" | Out-File $out -Append -Encoding utf8 }
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
