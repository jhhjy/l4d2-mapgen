# 终点收尾实验：开图后由地图自己执行 changelevel credits，观察落点与屏幕内容
# 用法：pwsh -File _end_test.ps1 <map 名> <日志前缀>
param(
    [string]$Map = 'credits_auto',
    [string]$Tag = 'credits_auto'
)

$ErrorActionPreference = 'Continue'
$ws   = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$gdir\left4dead2\console.log"
$shots = "$ws\reports\walk_run"
$out  = "$shots\end_$Tag.txt"

Add-Type -AssemblyName System.Drawing

function Cap([string]$name) {
    try {
        $bmp = New-Object System.Drawing.Bitmap 1280,720
        $gph = [System.Drawing.Graphics]::FromImage($bmp)
        $gph.CopyFromScreen(0, 0, 0, 0, [System.Drawing.Size]::new(1280,720))
        $bmp.Save((Join-Path $shots $name), [System.Drawing.Imaging.ImageFormat]::Png)
        $gph.Dispose(); $bmp.Dispose()
        return $true
    } catch { return $false }
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

"TEST $Tag map=$Map start=$(Get-Date -Format o)" | Out-File $out -Encoding utf8
Start-Process -FilePath 'C:\Program Files (x86)\Steam\steam.exe' -ArgumentList @(
    '-applaunch','550','-game','left4dead2','-allow_point_servercommand','always','-novid','+map',$Map,'coop'
)

# 分段观察：进图约 10~17 秒，之后每 6 秒拍一张，共 4 张
Start-Sleep -Seconds 14
for ($i = 0; $i -lt 4; $i++) {
    $ok = Cap ("end_{0}_{1}.png" -f $Tag, $i)
    "shot$i ok=$ok t=$(Get-Date -Format 'HH:mm:ss')" | Out-File $out -Append -Encoding utf8
    Start-Sleep -Seconds 6
}

Start-Sleep -Seconds 2
if (Test-Path $log) {
    $text = [IO.File]::ReadAllText($log)
    "--- console 关键行 ---" | Out-File $out -Append -Encoding utf8
    ($text -split "`r?`n" | Select-String -Pattern 'changelevel|credits|Host_|Map |loading|Level|disconnect|Shutdown') |
        ForEach-Object { $_.Line } | Out-File $out -Append -Encoding utf8
} else {
    "no console.log" | Out-File $out -Append -Encoding utf8
}

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
"END $(Get-Date -Format o)" | Out-File $out -Append -Encoding utf8
Get-Content -LiteralPath $out -Encoding utf8 | Write-Output
