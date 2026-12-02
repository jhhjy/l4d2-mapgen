# R235：island_c1 海面顶面修正后完整编译。
# 只改 func_detail 之上的水体 brush，PVS 仍需重建；VRAD -fast -both 保 LDR/HDR。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$root\reports\r235_island_c1_compile.log"
$vmf  = "$root\maps\campaign\island_c1.vmf"
$bsp  = "$root\maps\campaign\island_c1.bsp"

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
"START $(Get-Date -Format o)" | Out-File $log -Encoding utf8

"VBSP_BEGIN" | Out-File $log -Append -Encoding utf8
& "$gdir\bin\vbsp.exe" -game "$gdir\left4dead2" $vmf 2>&1 |
    Out-File $log -Append -Encoding utf8
"VBSP_EXIT=$LASTEXITCODE" | Out-File $log -Append -Encoding utf8
$b = Get-Item $bsp -ErrorAction SilentlyContinue
if ($b) { "AFTER_VBSP_SIZE=$($b.Length)" | Out-File $log -Append -Encoding utf8 }

"VVIS_BEGIN" | Out-File $log -Append -Encoding utf8
& "$gdir\bin\vvis.exe" -fast -game "$gdir\left4dead2" $bsp 2>&1 |
    Out-File $log -Append -Encoding utf8
"VVIS_EXIT=$LASTEXITCODE" | Out-File $log -Append -Encoding utf8
$b = Get-Item $bsp -ErrorAction SilentlyContinue
if ($b) { "AFTER_VVIS_SIZE=$($b.Length)" | Out-File $log -Append -Encoding utf8 }

"VRAD_BEGIN" | Out-File $log -Append -Encoding utf8
& "$gdir\bin\vrad.exe" -fast -both -game "$gdir\left4dead2" $bsp 2>&1 |
    Out-File $log -Append -Encoding utf8
"VRAD_EXIT=$LASTEXITCODE" | Out-File $log -Append -Encoding utf8
$b = Get-Item $bsp -ErrorAction SilentlyContinue
if ($b) { "FINAL_SIZE=$($b.Length)" | Out-File $log -Append -Encoding utf8 }

"DONE $(Get-Date -Format o)" | Out-File $log -Append -Encoding utf8
