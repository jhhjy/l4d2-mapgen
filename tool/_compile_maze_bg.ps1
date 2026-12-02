# 后台完整编译 maze_alone：vbsp -> vrad(-both) -> 装机
# 分段写日志，便于中途查看进度
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\<user>\Documents\agent-workspace\default-workspace'
$gdir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'
$log  = "$root\reports\walk_run\compile.log"

"START $(Get-Date -Format o)" | Out-File $log -Encoding utf8

Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

"VBSP_BEGIN" | Out-File $log -Append -Encoding utf8
& "$gdir\bin\vbsp.exe" -game "$gdir\left4dead2" "$root\maps\maze_alone.vmf" 2>&1 |
    Out-File $log -Append -Encoding utf8
"VBSP_EXIT=$LASTEXITCODE" | Out-File $log -Append -Encoding utf8

$bsp = Get-Item "$root\maps\maze_alone.bsp" -ErrorAction SilentlyContinue
if ($bsp) { "AFTER_VBSP_SIZE=$($bsp.Length)" | Out-File $log -Append -Encoding utf8 }

"VRAD_BEGIN" | Out-File $log -Append -Encoding utf8
& "$gdir\bin\vrad.exe" -fast -both -game "$gdir\left4dead2" "$root\maps\maze_alone.bsp" 2>&1 |
    Out-File $log -Append -Encoding utf8
"VRAD_EXIT=$LASTEXITCODE" | Out-File $log -Append -Encoding utf8

$bsp = Get-Item "$root\maps\maze_alone.bsp" -ErrorAction SilentlyContinue
if ($bsp) {
    "FINAL_SIZE=$($bsp.Length)" | Out-File $log -Append -Encoding utf8
    # 只有大小正常才装机，避免把半成品覆盖到游戏目录
    # 【11-20 修正】原阈值 20000000 是照 29MB 老版本定的；vbsp 裸包只有 0.48MB，
    # vrad 加上 LDR/HDR 各 8.87MB 光照后最终约 18.6MB，会被误判成"太小"而拒绝装机。
    # 改为 12000000（裸包 0.48MB 远低于此，正常带光照的必定超过）。
    # 【11-20 修正 33】去掉一批无意义命名的可切换灯之后，每个面只剩 1 个 lightstyle，
    # 光照 lump 大幅缩水，整张图从 28.9MB 降到 11.7MB —— 这是正常结果，不是半成品。
    # 阈值再放宽到 8000000（裸 vbsp 包 0.7MB，带完整 LDR+HDR 光照的必定远超）。
    if ($bsp.Length -gt 8000000) {
        Copy-Item -LiteralPath "$root\maps\maze_alone.bsp" -Destination "$gdir\left4dead2\maps\maze_alone.bsp" -Force
        "INSTALLED=$((Get-Item "$gdir\left4dead2\maps\maze_alone.bsp").Length)" | Out-File $log -Append -Encoding utf8
    } else {
        "SKIP_INSTALL_TOO_SMALL" | Out-File $log -Append -Encoding utf8
    }
}
"DONE $(Get-Date -Format o)" | Out-File $log -Append -Encoding utf8
