# 玩家版开图检查：进图后截一张、核对提示文字与实体，然后关掉
$ErrorActionPreference='Continue'
$ws='C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir='D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log="$gdir\left4dead2\console.log"
$shots="$ws\reports\walk_run"
$out="$shots\player_load.txt"
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
$scr=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds

function Cap([string]$name){
  # 【11-20 修正 22】截图前必须把游戏窗口抢到前台。脚本是在 pwsh 里跑的，
  # 一启动就把焦点从游戏抢走，不抢回来截到的就是桌面（本次实测截到了豆包窗口）。
  $proc=Get-Process left4dead2 -ErrorAction SilentlyContinue | Select-Object -First 1
  if($proc){
    try{
      $sh=New-Object -ComObject WScript.Shell
      [void]$sh.AppActivate($proc.Id)
      Start-Sleep -Milliseconds 600
    } catch { }
  }
  $src=New-Object System.Drawing.Bitmap $scr.Width,$scr.Height
  $gs=[System.Drawing.Graphics]::FromImage($src)
  $gs.CopyFromScreen($scr.X,$scr.Y,0,0,[System.Drawing.Size]::new($scr.Width,$scr.Height))
  $dst=New-Object System.Drawing.Bitmap 1280,720
  $gd=[System.Drawing.Graphics]::FromImage($dst)
  $gd.DrawImage($src,0,0,1280,720)
  $dst.Save((Join-Path $shots $name),[System.Drawing.Imaging.ImageFormat]::Png)
  $gs.Dispose();$src.Dispose();$gd.Dispose();$dst.Dispose()
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
"PLAYER LOAD $(Get-Date -Format o)" | Out-File $out -Encoding utf8

Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
  '-applaunch','550','-game','left4dead2','-novid','+map','maze_alone','coop')

$deadline=(Get-Date).AddSeconds(100); $ready=$false
while((Get-Date) -lt $deadline){
  Start-Sleep -Milliseconds 800
  # 【11-20 修正 21】只判 NextBot tickrate 太早：它出现在加载海报阶段，之后还有十几秒
  # 的过场镜头（第三人称拍自己角色、没有 HUD），所以以前 ready+14/18 秒拍到的全是过场。
  # 真正"图上活了"的标志是 console 里那行 `Map: maze_alone`（Host_NewGame 之后才打）。
  if(Test-Path $log){
    # 游戏在写 console.log，直接 ReadAllText 会撞共享冲突，必须包 try/catch
    try{
      $tx=[IO.File]::ReadAllText($log)
      if($tx -match 'Map: maze_alone' -and $tx -match 'NextBot tickrate'){ $ready=$true; break }
    } catch { }
  }
}
"ready=$ready $(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
# 提示是"进图 5 / 20 / 36 秒各放一次、每次 holdtime 12"，所以 7 秒和 16 秒两张都该有字。
Start-Sleep -Seconds 7
Cap 'player_01_hint.png'
Start-Sleep -Seconds 9
Cap 'player_02_hint_late.png'
Start-Sleep -Seconds 12
Cap 'player_00_spawn.png'

$t=[IO.File]::ReadAllText($log)
"--- 错误扫描 ---" | Out-File $out -Append -Encoding utf8
($t -split "`r?`n" | Select-String -Pattern 'ED_Alloc|Unknown class|Could not find|Failed|error|MAZE_') |
  ForEach-Object { $_.Line } | Select-Object -First 14 | Out-File $out -Append -Encoding utf8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output

