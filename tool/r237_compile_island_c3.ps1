# R237：island_c3 环岛海几何改动后完整编译。
# VBSP → VVIS -fast → VRAD -fast -both，保 LDR/HDR 双光照。
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$root\reports\r237_island_c3_compile.log"
$vmf  = "$root\maps\campaign\island_c3.vmf"
$bsp  = "$root\maps\campaign\island_c3.bsp"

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

