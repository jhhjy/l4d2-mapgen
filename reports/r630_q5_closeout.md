# R630 Q5 最终清账：metro M28 围挡口径对齐 + c2 B3 暖白高光收口

日期：2026-12-26  
范围：本机 Windows `LAPTOP-U7V51QTV` / `client:582478:3446342790182602`，仓库 `D:\L4D2_Work\repo`。  
依据：R630 真实产物与日志，完整哈希/数值见 `reports/r630_q5_closeout_stats.json`。

## 1. 结论

- **M28 存量 FAIL 清账**：R620 已用紧贴站厅外墙的并集密封壳替换开放层，旧 `metro_hoarding_*` 围挡实体不再存在。R630 将探针从过时的“必须 ≥4 个 func_brush 围挡”改为**二选一验收**：旧开放层实现 ≥4 个围挡 func_brush，或新并集壳下围挡遗留为 0 且外壳封边证据有效（`savedPercent≥30`、`rects` 非空、`perimeterBoxes>0`）。未放宽 `/25`、NAV、门宽、曝光等任何门禁阈值。三图复跑 Q4 探针 **12/12 全 PASS**。
- **c2 暖白墙砖过曝收口**：对 `variant=1` 暖白中庭主题，将 B3 站台 8 盏非近梯主灯 `150→136`（-9.3%），近梯灯 `75/780` 不变；c1/c3 保持 `150`、VMF 与 R629 逐字节一致。c2 实拍由 **65/66 改善为 66/66、判废 0**；`HUB_B3A_r` 单通道 `p_any250` 由 **25.3%→23.9%**（阈值 25%）、均值 170.3→168.0；最终门禁 **100/100**。
- **三图终态**：c2 全链重跑后门禁 **100/100**（23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO）；c1/c3 VMF 与 R629 字节一致，沿用 R629 100/100 终态证据。最终三图实拍 198 张（66×3，c2 已换 R630 新批）。
- **队列**：Q5 清除最后两项存量账面，转为 **DONE**；Q6 全量回归与最终 VPK 重打保留 TODO。

## 2. 代码改动（均带中文注释）

1. `tool/lib/metro.mjs`：B3 站台 3×3 顶灯新增主题分支 `b3Main = variant === 1 ? 136 : 150`，仅影响暖白主题 c2 的非近梯 8 盏；`nearLift` 仍 `75/780`，灯距、位置、颜色不变。
2. `tool/r603_metro_q4_probe.py`：更新 M28 语义与输出：
   - 保留 `M28_hoarding_func_brush` 判据名；
   - 读取 `metro.shell` 侧车并新增 `hoarding_shell_retires`、`metro_shell` 输出；
   - 旧分支 `len(hoarding_brushes)>=4`，新分支 `len==0 && savedPercent>=30 && len(rects)>0 && perimeterBoxes>0`；
   - 三图 Q4 探针返回 12 项全 PASS。

## 3. 影响范围证明

- c1/c3 VMF：R630 重生成与 R629 终版 **SHA256 相同**（全值见 stats JSON），因此 c1/c3 的 BSP、NAV、实拍与门禁沿用 R629 终态，不重复耗能重编。
- c2 VMF：与 R629 同为 4,863,541 B，逐行仅 **8 行变化**，全部是 `_light "240 212 178 150"` → `"240 212 178 136"`；无实体/几何/NAV 区变动。
- c2 侧车 `metro_c2.gen.stats.json` 与 R629 **SHA256 完全一致**（`E4906552…0C37`）。

## 4. c2 全链重跑

| 阶段 | 实测 |
|---|---|
| 生成 | VMF 4,863,541 B；c2 主 VMF 差异 8 行（仅灯强） |
| 编译 | vbsp 6 次重试 2.04 s（exit=0）；vvis 41.26 s；vrad -both 53.39 s；合计 96.69 s；raw BSP 14,780,980 B |
| 字典修复 | 引擎加载并切图回写 `stringtable_dictionary`：14,780,980 → **16,274,364 B**（+1,493,384 B，dict=True） |
| NAV 生成/裁剪 | 引擎生成 1543 区/12 分量 → 离线剔 29 个孤立区/11 小岛 → **1514 区/1 分量/主连通 100%**；NAV 头 `bsp_size=16,274,364`，最终 NAV 1,280,257 B；r494 严口径 PASS |
| 最终 BSP SHA256 | `69455551594A40B140B6B7B8B2AC736142FDA37DEAAFF58BCFBDB6CCB18D2C70` |
| 最终 NAV SHA256 | `3D1839B88E68E7C46A2D792D42B973539E6D6FA00B121FAE60F730B81C7682B9` |
| 最终 VMF SHA256 | `FBC8ACB63BFD5DC657D1CD5C150D37719A220B6575EDCE239D33086294CBDB42` |

NAV 文件字节数与 R629 相同（1,280,257 B），区域数/主分量一致，但因在 R630 新 BSP 上重新生成，二进制内容非逐字节复刻；已以本轮 r494/Q4 复核为准。

## 5. Q4 探针（新 M28 口径，三图 12/12 PASS）

- c1/c2/c3：`M24_three_layers_nav_main / M24_two_stair_flights / M24_cycle_rank_ge3 / M25_elevator_static / M26_wreck_car_geo / M26_wreck_cars_ge2 / M26_key_locks_ge2 / M26_control_room / M26_side_alley_locked_doors / M28_open_grid_lights_dimmed / M28_hoarding_func_brush / M27_route_rendered` 全 PASS。
- M28 实值：三图 `hoarding_func_brush=0`；`metro_shell savedPercent=82.6 / rects=13 / perimeterBoxes=53`，`hoarding_shell_retires=True`。c1/c3 使用 R629 VMF/NAV/NAV polys 复跑新探针，c2 使用 R630 新产物。

## 6. c2 实拍与最终门禁

### 6.1 实拍前后（R629 → R630，c2）

| 指标 | R629 | R630 |
|---|---|---|
| 本地宽口径 | 65/66，`HUB_B3A_右` 过曝 | **66/66，0 判废** |
| `HUB_B3A_r` 均值 | 170.3 | **168.0** |
| `HUB_B3A_r p_any250` | 0.253（超 0.25） | **0.239（PASS）** |
| 本地均值范围 | 最低 68.43 | **68.1–189.2** |
| 官方三通道 worst | 19.62% | **19.61%（H1_01_b）** |
| 官方整组 mean | 134.13 | **133.67** |
| 最暗 mean | 68.43 | **68.49** |
| 暗片 | 0 | **0** |

主代理已 Read 目检 R630 新实拍 `HUB_B3A_r`（暖白砖墙层次清楚、无烧白死块、EXIT 标识可读）及 `HUB_B3B_f`（站厅、吊顶灯、监控室门洞正常）。R630 新批原图位于 `_r630_work\shots\metro\metro_c2\key66\`（66 PNG + `run_wide.json`）；R629 旧批保留在 `_r629_work` 作对照；本轮 console `fatal_like=0`。

### 6.2 最终门禁（c2，带 Shots）

`QUALITY_SCORE = 100 / 100`（nav=25 / mat=20 / expo=15 / door=15 / vrad=10 / roof=15）；24 项 = **23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO**（唯一 INFO 为既有 `visual.facade_coverage>=60%（INFO）` 无 faceTags）。

- NAV：areas 1514 / comps 1 / main 100.00% / outside 0 / r494 PASS。
- 材质：主导 18.50%、top3 45.35%、distinct 47、family 5；走廊相邻重复 2.95% / 120 组，单组最大 0.17%。
- 光照：brush_luma 零 5.8% / 面均亮 156.9 / 12297 面；portals 15845；vrad 平行警告 0。
- 确定性：golden match 3/3；门净宽 56u；屋顶规则 PASS。

c1/c3 因 VMF 逐字节一致，R629 带实拍门禁仍为 100/100（原图各 66，保留在 `_r629_work\shots\metro\`）。最终三图合计 198 张。

## 7. Q5 清账与保留说明

- **Q5 本轮转 DONE**：① Q4 技术债（M24/M25/M26/M28/M29）已清；② M15 站厅亮度已由 R603 批次/R608 提升到 checklist 区间；③ city `env_cubemap` 已由 R612A/B 进入主线；④–⑦ city/metro 二轮视觉（夜景/大堂/AC/围挡/亮窗/长椅/行李/瓷砖高光/movedir 等）已逐批完成；⑧ 实拍目检/报告/commit 已闭环。
- **仍保留的加强项（不伪造为已做）**：
  - M26 真锁钥逐键实机目前只有 c1 完整通过（R629，14 张证据）；c2/c3 由同源生成器、三图 VMF/NAV 探针与实拍覆盖，**本轮未另跑 c2/c3 键控**。
  - c3 历史 H3_03 圆柱边沿/灯光专项等按 R609 记录，未在本轮改动。
  - 最终六套 VPK/战役重打与 Q6 216 全量实拍仍 TODO，不属 Q5 清账范围。

## 8. 清理与交付

- 运行进程：`left4dead2 / vbsp / vvis / vrad` 均为 0。
- 游戏目录：`left4dead2\maps\metro_c*` 残留 0；addons `*.navhold/*.r628dict_hold` 0；Steam `screenshots` 0；临时 `r630_shoot_lan.cfg` 已归档至 `_r630_work\logs\cfg_archive\`，cfg 目录残留 0。
- 本轮工作夹具/中间日志均留在 `_r630_work\`；未永久删除任何文件。
- 报告与统计：`reports/r630_q5_closeout.md`、`reports/r630_q5_closeout_stats.json`（均提交入库）。