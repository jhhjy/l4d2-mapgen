# 第50轮：杂草回写 VMF + 地铁/迷宫出生点补草

日期：2026-11-26

## 结论

杂草已经不只躺在 BSP 的 ENT lump 里了，15 张图的 VMF 源文件也写入了同一批 `og_weed_*` 实体。以后重新 `vbsp` 不会再一编译就把草全部丢掉。15 图 BSP 与 VMF 的草数现在都是 5105，逐图一一对应。

## VMF 回写

新脚本 `tool/sync_overgrowth_to_vmf.py` 做三件事：

1. 从当前 BSP 的 ENT lump 提取所有 `og_weed_*` 实体块；
2. 删除 VMF 里旧的 `og_weed_*` 实体，再追加当前实体，重复运行不会叠两份；
3. 每张图先备份为 `*.vmf.bak-overgrowth-<时间>`，再用 `srctools.vmf` 解析并核对草数。

15 图全部同步完成，BSP 侧 5105，VMF 侧 5105，一致。逐图数字在 `reports/r50_weed_counts.txt`，执行日志在 `reports/r50_vmf_sync.txt`。

`tool/add_overgrowth.py` 也补了两个防回环改动：读取 VMF 时排除 `weed_clump01`、`weed_patch01`，避免把已经写进 VMF 的草当成新的落点；注入 BSP 前先删除旧的 `og_weed_*`，保证重复跑不会翻倍。

## VMF 能不能真的编译

做了两次 `vbsp` 编译测试，输出放在 `tool/vmf_compile_test/`：

- `wheat_c1.vmf`：编译成功，输出 BSP 1,694,424 B，ENT 里有 177 个 `og_weed_*`，和源 VMF 一致。
- `maze_c2.vmf`：编译成功，输出 BSP 2,232,996 B，ENT 里有 123 个 `og_weed_*`，一致。

所以“回写 VMF”不是只写文本；至少这两张图能通过 `vbsp` 并把草带进 BSP。没有全量重编译 15 图，因为那会重烘所有光照和 NAV，不适合在当前验收节奏里一次做完。

## 地铁/迷宫出生点补草

地铁 c1/c2/c3 分别从 76/104/98 增至 81/109/103；迷宫三张从 113 增至 123。数量增加不大，目的是让出生点附近也有草，而不是只有远处一小撮。

迷宫实拍 `r50maze_a_corridor.png` 已经能看到走道里的草，和旧图 `r48mazeweed_a_corridor.png` 对比明显。地铁这轮虽然加了出生点草，但 `r50metro_a_street.png` 的机位仍然看不到明显草，这一项只能算“有实体、机位未拍到”，不能算视觉验收通过。

## 15 图数量

- skyscraper_c1/c2/c3：844 / 803 / 816
- metro_c1/c2/c3：81 / 109 / 103
- island_c1/c2/c3：906 / 294 / 249
- maze_alone / maze_c2 / maze_c3：123 / 123 / 123
- wheat_c1/c2/c3：177 / 177 / 177
- 合计：5105（BSP 与 VMF 一致）

`tool/validate_bsp_entities.py` 在上一轮加密后 15/15 OK；这轮只改了地铁/迷宫 ENT 和 VMF，BSP ENT 仍然闭合。

## 打包与安装

- 迷宫 VPK 已重打并安装：`maze_campaign.vpk` 61,529,573 B。
- 城市/地铁 BSP 包已更新：`city_metro_overgrowth_20261126.zip` 67,873,277 B，SHA256 `868DB82B269826C86FDD1338DB8EDDA9A16BD553A1045307B7F542A2D36ED4C7`。
- 15 张 VMF 源文件打包：`overgrowth_vmf_sources_20261126.zip` 2,769,932 B，SHA256 `32429B53529803ED6F059DBB0EB8A44736119640642DE01E2B2E624324EFEB23`。
- 地铁 BSP、迷宫 BSP 已复制到 `left4dead2/maps/`；海岛/麦田 VPK 沿用上一轮。

## 未完成 / 风险

- 迷宫 VMF 里原本有一条只有 3 段的 output（`maze_exit_cmd,Command,changelevel maze_c2`），`srctools.vmf` 会报格式错误；`vbsp` 能编译，说明 Source 本身能读。这个问题不是这轮草实体造成的，但记录一下。
- 麦田夜景偏亮仍未解决，还是 world 与静态 prop 光照不一致；这轮没有继续动灯光。
- 526 集参考视频仍未逐帧看完，只分析了主视频的 5 秒抽样。
- 只编译测试了 wheat_c1 和 maze_c2，其余 13 图没有逐个重编译验证。

## 验证来源

- BSP/VMF 对照：`reports/r50_weed_counts.txt`
- VMF 同步日志：`reports/r50_vmf_sync.txt`
- 编译测试：`tool/vmf_compile_test/wheat_c1.bsp`、`tool/vmf_compile_test/maze_c2.bsp`
- 实拍：`reports/walk_run/r50maze_a_corridor.png`、`r50maze_c_spawn.png`、`r50metro_a_street.png`
- 对比：`reports/walk_run/r50_maze_compare.jpg`

信心指数：9/10（VMF 回写有逐图计数和两次 vbsp 编译证据；扣分项是地铁机位没拍到草、夜景亮度未解决、526 集未逐帧）。
