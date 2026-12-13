# R517 完成度总报告

> 截至 2026-12-13 15:53 磁盘快照（本机 Windows，只读核读，未改动任何被引用文件）。
> **本文数字有效期：2026-12-13 15:53 之后即失效**（裁定 55/56/57 已推翻其中「extents 崩溃未解」等条目；新数一律以判据源与新版回执为准）。
> 唯一事实源 = 磁盘文件；每条结论后跟路径 + 字段/字节/行号。无法用文件证实的写「无证据」。
> 快照读取时间 15:53:29；mtime 距读取 <10 分钟的文件在对应条目标注「本批在跑，状态可能变化」。
> 在跑：`reports\r517_p0_bypass_prep.md`（15:52:20）、`r517_p0_bypass_run.json`（15:52:02）；`reports\r517_nav_inventory_15.md/.csv`（15:15:46/52）；`maps\*.nav` 未被 P0.2 改写（c32.nav 42B @13:24:09、p0_engine_probe.nav 3,713,322B @13:23:10）。

---

## 1. 一句话现状

现在卡在 R-P5 首图的硬闸门：主连通率 87.32% 未达 ≥0.95，CHECKPOINT 覆盖率 0.0084% 低于 0.1% 下限，NO_MOBS 未取得引擎二次序列化证明，三门均未过（证据见 §3.1）；键控三通道（v1 +exec / v2 SendKeys / v3 SendInput）均失败，零键控旁路通道已实证为活、待把 nav 链接进 OnMapSpawn（§3.8），后两门暂未拿到实机数。上一道已过去的门是：编译三件套（vbsp 0 error/0 leak、vvis、vrad）与 nav_max_view_distance 三档实验（6000/4000/2000，采纳 2000，证据见 §2.2），以及 42B 空网事故的备份恢复与落盘防呆守卫（证据见 §2.5）。T 阶段（编译出图 + 走图 + 15 图回归）尚未开始（§4.1）。

---

## 2. 已完成（可验收）

### 2.1 判据体系（唯一判据源 v1）
- 做了什么：单一判据文件，任何线/脚本不许写死阈值。
- 判定标准：`reports\r517_criteria.json` 为唯一来源，版本 v1 · 2026-12-13。
- 实测数：顶层属性 11 个（3 个下划线元字段 `_说明`/`_版本`/`_单位` + 8 组：`navgen`、`hard_gates_每图`、`资产`、`观察套件`、`L2叙事图`、`区面积`、`状态用词`、`并行上限`）。
- 关键阈值原文（行号）：
  - `navgen.nav_max_view_distance: 2000`（行 7）；`must_analyzed: 1`（行 10）；`nav_save_防呆: "areas > 0 且 areas >= 保存前 areas − 本次选中数，否则拒写报错"`（行 12）。
  - `hard_gates_每图.主连通率` op `>=` value `0.95`（行 16）；`地面层密度` op `in` range `[50.18, 79.59]`，口径「固定 200×200 m 窗、16 u 步距、40,000 m² 分母、只判地面层 z≤1664 u」（行 17）；`地形层Z跨度` op `<=` value `22.0` m（行 19）；`vbsp` `==` `0 error / 0 leak`（行 20）；`CHECKPOINT覆盖` op `pending`（行 21）；`NO_MOBS` op `required`，「离线改文件不算」（行 22）。
  - `区面积.作废数字: [2.27, 6.58, 13.48, 143, 488]`（行 52）。
  - `并行上限`：活跃线 4 / 重CPU同时 2 / vbsp·vvis·vrad 2 / Blender 1 / 游戏实例 1（行 63–69）。
- 证据路径：`C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r517_criteria.json`。

### 2.2 NAV 参数实验六份 JSON（nav_max_view_distance 三档 × pass1/pass2）
- 做了什么：同一探针 BSP（`r517_takeover_a`，seed 701，BSP 5,576,136 B）只改 nav_max_view_distance，三档各跑两遍 navgen。
- 判定标准：2000 档体积下降且主连通变化 <1 点 → 采纳；连通变化 >2 点 → 放弃（`reports\r517_navmaxview_plan.md` 行 28–30）。
- 实测数（六份 JSON，均 analyzed=1、checkpoint_areas=0、has_no_mobs=false、areas=2960、main_component=2903、main_ratio=0.980743）：
  - 6000 pass1：`reports\navgen_navmaxview_6000_pass1.json` nav_bytes 4,784,550 / areas 2960 / main 2903 / gen_elapsed_s 147.9；pass2：同文件族 4,784,550 / 2960 / 2903 / 148.0。
  - 4000 pass1：`reports\navgen_navmaxview_4000_pass1.json` 4,482,495 / 2960 / 2903 / 116.4；pass2：4,482,300 / 2960 / 2903 / 115.0。
  - 2000 pass1：`reports\navgen_navmaxview_2000_pass1.json` 3,353,165 / 2960 / 2903 / 79.9；pass2：3,353,175 / 2960 / 2903 / 80.3。
- 汇总：`reports\r517_navmaxview_result.json`：`volume_drop_2000_vs_6000_pct=29.92`（行 58）、`main_component_change_points=0`（行 59）、`main_ratio_change=0.0`（行 60）、`areas_change=0`（行 61）、`decision=ADOPT_2000`（行 63）。
- 证据路径：上述六份 `reports\navgen_navmaxview_{6000,4000,2000}_pass{1,2}.json` + `reports\r517_navmaxview_result.json` + 计划 `reports\r517_navmaxview_plan.md`。

### 2.3 密度口径与官方对照 CSV（矩形口径）
- 做了什么：统一矩形口径（单区 = nw/se 轴对齐包围盒 |dx|·|dy|，u²，1u²=0.00064516 m²），我方与官方同脚本出表。
- 判定标准：唯一产出脚本 `tool\r517_area_metrics.py`，判据源 `criteria.json` 区面积节，脚本不写死阈值。
- 实测数：
  - `reports\r517_area_metrics_ours.csv`：40 数据行（列头 name,areas_n,main_n,total_u2,total_m2,p25_m2,p50_m2,p75_m2,mean_m2,max_m2,main_p50_m2,…,bytes,b_per_m2,main_b_per_m2,file）。
  - `reports\r517_area_metrics_official.csv`：23 数据行，同列头。
  - 汇总 `reports\r517_area_metrics_summary.md`：我方 40 图合并池 110,419 区，P50 0.806 m²，分组 B/m² 84.17（主连通口径 87.15）（行 13–15）；官方 23 图 116,390 区，P50 1.21 m²，B/m² 302.11（主连通 317.71）（行 18–20）；「目标 P50 ≤3 m² 挂起，不作判据」（行 10）。
- 证据路径：`reports\r517_area_metrics_ours.csv`、`reports\r517_area_metrics_official.csv`、`reports\r517_area_metrics_summary.md`、`tool\r517_area_metrics.py`。
- 配套方案（只写方案未跑）：`reports\r517_areadensity_plan.md`，采纳线合并池 P50 ≤3.00 m²（行 9），坡度红线 ≤40°（行 11），MAX_SPAN_M=22.0（行 12），三手段①网格细化②微起伏③道具打断。

### 2.4 官方语料普查（Nav 套 + BSP 实体套）
- Nav 套：`reports\r517_official_nav_census.csv` 24 数据行，列含 bsp_version/bsp_bytes/nav_file_bytes/top_lumps/ent_total 等 BSP 字段并入，另含 areas/isolated_pct/walk_area_m2/bbox_area_m2/spawn_pct/spawn_bits 等 NAV 字段；我方 15 图套 `reports\r517_local15_nav_census.csv` 15 数据行（BSP 字段未解析）。
- BSP 实体套：`reports\r517_official_checkpoint_entities.csv` 485 数据行 / 23 张图，列 map,classname,origin,shape,keyvalues，含 info_player_start、func_nav_attribute_region（spawnflags=8192）。
- 独立 BSP 地图几何普查报告（单独的 BSP 块面/材质普查 md/csv）：无证据。已查 `reports\` 下 glob `*bsp*census*` = 0 命中；BSP 字节/顶 lump 字段仅并入 `r517_official_nav_census.csv` 列，未见独立 BSP 几何普查文件。
- 证据路径：`reports\r517_official_nav_census.csv`、`reports\r517_local15_nav_census.csv`、`reports\r517_official_checkpoint_entities.csv`。

### 2.5 42B 事故的恢复与防呆守卫
- 事故现场：live 空网 `D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.nav` = 42 B，mtime 2026-12-13 13:24:09，SHA256 `10756ACB8DE49954A0B6F816B8DFA1C08C6478C8034A10A22DC48CC6684C511A`。
- 恢复：备份 `r517_rp5_first_takeover_c32.nav.bak-20261213-132311` = 3,713,322 B；恢复副本 `D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav` = 3,713,322 B；`p0_engine_probe.nav` = 3,713,322 B。
- 回读三项对齐（`reports\r517_c32_decision33_p0_receipt.md` P0.1 行 10–15）：analyzed=1、areas=3177、main_comp=2774、components=25、bytes 3,713,322、SHA256 `DA96F0E8352E61BB01A0BEA0150A5E0B942EA5DF8ABC202E4F3D1EE2413972E3`。
- 防呆守卫（`tool\nav_generate_map.ps1` 行 863–906 原文）：
  - 行 867–868 注释：条件1 刚存 NAV 区数 >0（拦截 42B 空头）；条件2 刚存区数 ≥ 保存前区数 − 本次选中数。
  - 行 872 `$afterAreas = [int](& python $guardPy $GameNav)`；行 884 选中数按 `^\s*nav_add_to_selected_set_by_id` 锚定计数；行 893 `$guardMin = preAreas - selCount`（无基线则 0）。
  - 行 898 `if (-not ($afterAreas -gt 0) -or ($afterAreas -lt $guardMin))` → 行 900 `NAV_SAVE_GUARD_REJECT` 日志 + 行 902–903 `throw` 非 0 退出；行 905 `NAV_SAVE_GUARD_PASS`。
  - 触发测试 4 例（receipt 行 27–30）：A 空网 REJECT、B 误杀主分量 REJECT、C 正常清理 PASS、D 无基线 PASS；PARSE_ERRORS=0（行 31）。
- 默认参数：`$effectiveView = if ($NavMaxViewDistance -ge 0) {...} else { 2000 }`（行 495）；`nav_quicksave 0` 见行 498（bindCmd）、行 524（清理 bindCmd）、行 591（cmdline `+nav_quicksave 0`）；行 593 `+nav_max_view_distance $effectiveView`。
- 七份 42B 归档：`D:\L4D2_Work\_r517\evidence\nav42b_20261213\` nav02–nav08 各 42 B；清单 `nav42b_manifest.csv` 1,717 B（mtime 15:06:36）；SHA 两组：nav02–06 = `10756ACB…`，nav07–08 = `1D27BCEA92D2E8276350D654C536DE582AAE09FE2C0192789E50B3D37277C489`。
- 证据路径：`reports\r517_c32_decision33_p0_receipt.md`、`tool\nav_generate_map.ps1`、`D:\L4D2_Work\_r517\evidence\nav42b_20261213\nav42b_manifest.csv`、`reports\r517_c32_integration_status.md`。

### 2.6 $collisionmodel 验证与三族 .phy
- $collisionmodel 探针（`reports\r517_asset_collisionmodel_probe.md`）：手写 12 三角盒，`$collisionmodel`+`$concave`+`$mass10`，studiomdl returncode=0、ERROR 行数=0（行 31）；落盘 `r517_coltest.phy` 702 B（行 36）；日志 `Model has 1 convex sub-parts` / `Collision model completed.` / `volume 32768.00 in³`（行 39–40）。
- 三族代理任务4（`reports\r517_asset_veg_proxy.md`）：草/灌/树各 32 三角（上限 ≤40/≤80/≤150），ERROR=0（行 15–17）；当时为 gamedir `models\test\` 试编桩，.phy 1088/1088/1086 B，未拷交付区（行 9）。
- 批39 绑定（`reports\r517_asset_rebuild_39.md`，mtime 15:10:52）：顶点序 pos→normal→UV 修正（§1 行 13–15）+ 三族代理绑入九变体（§2 行 24–25）；九份 rc=0 / ERROR=0、ValveSMD/srctools 双 OK、代理三角 32/族（§3 表行 32–40）。
- 口径：rc=0 / ERROR=0 只等于「编译通过」，不是验收；资产状态一律「已编译、未实机目视」（criteria.json 资产节行 26），不写「已交付/已完成」。
- 交付区实测（`assets\models\vegetation\`，mtime 15:08:46–49）：九份 .phy —— grass_01/02/03 = 1090 B，shrub_01/02/03 = 1090 B，tree_01/02/03 = 1088 B；表 `reports\r517_asset_rebuild39_table.json`（9 条，tris=32）。
- 未做：引擎 vcollide 阻挡判定与实机剪影目视，合并「一次进图」（rebuild_39.md §6 行 75–78）。
- 证据路径：`reports\r517_asset_collisionmodel_probe.md`、`reports\r517_asset_veg_proxy.md`、`reports\r517_asset_rebuild_39.md`、`reports\r517_asset_rebuild39_table.json`、`assets\models\vegetation\`。

### 2.7 离线出图 33 张与索引
- 做了什么：15 图离线批量出图，脚本 `tool\r517_batch15.py`，产物 `D:\L4D2_Work\_r517\observe\batch15\`。
- 实测数：PNG 33 张，15 个图子目录，15 份 per-map selfcheck md（PowerShell 计数）。
- 6/9 划分（`D:\L4D2_Work\_r517\observe\batch15\_batch_index.md`）：6 图四图齐（maze_c1/c2/c3、wheat_c1/c2/c3，出 floorplan/profile/navheat/materials）；9 图仅 materials only（highrise_c1/c2/c3、island_c1/c2/c3、metro_c1/c2/c3，无 .nav 或 42B 空网）。
- 几何可走面图（walkgeom）15 张全缺源：索引各行 `✗(缺源)`，仅 takeover_a 有 `verify_terrain_bands.json`。
- 另有 takeover_a 探针五图在 `D:\L4D2_Work\_r517\observe\` 根：r518_floorplan/profile/navheat/materials/walkgeom.png（mtime 14:16:58–59），`r518_report.json` walk_pct=91.29、path_length_m=249.16；`r518_fig_selfcheck.md` 行 39 「最高可走面 35.81 m」、行 40 路径 249.16 m。
- 证据路径：`D:\L4D2_Work\_r517\observe\batch15\_batch_index.md`、该目录 33 PNG + 15 selfcheck md；探针五图 `D:\L4D2_Work\_r517\observe\r518_*.png` + `r518_report.json` + `r518_fig_selfcheck.md`。

### 2.8 24 机位 shotplan（样例 + 两段式规格）
- 样例：`reports\r517_shotplan_sample.json` cameras 数组 3 条样例（D1 向），meta.fixed_fov=75.0、fixed_resolution=1280×720；`stages.quick8=[1,2,3,4,9,10,17,18]`（8 格）、`rest16`=16 条（行 22–24），规则「先拍 quick8 → 拼 8 格速览 → 判读确认 → 再拍 rest16」。
- 规格：`tool\r518_cams.py` 行 77 `N_FORMAL = 24`；行 85–92 六维度 D1 出生点4向 / D2 主路径4段 / D3 咽喉4处 / D4 战斗防守4处 / D5 垂直层4层 / D6 边界近景4个，各 4 格；行 97 `QUICK8_IDS = [1,2,3,4,9,10,17,18]`，行 98 `REST16_IDS = [5,6,7,8,11,12,13,14,15,16,19,20,21,22,23,24]`。
- 证据路径：`reports\r517_shotplan_sample.json`、`tool\r518_cams.py`。

### 2.9 Blender 工具链评估结论
- pip diff 不一致 → 不替换写盘层：`reports\r517_asset_pipdiff.md` 行 40 `same_bytes = false`；自研 `self_r517_cube.smd` 2696 B vs srctools 3063 B（行 37–38）；差异逐项 skeleton 浮点格式 / 顶点字段顺序 / 4 vs 6 位小数 / 空格 vs Tab / 单骨权重（行 46–50）；行 67 「不满足替换门槛，继续自研写盘层，不换 srctools」。
- 插件层否：`reports\r517_blender_tooling_eval.md` §一.2（行 10）「没有找到任何一个 Blender 5.3 兼容 + headless 可用的 Source 导出方案」，Blender Source Tools 下限 `blender:(4,1,0)`、SourceOps 无 5.x 提及，本轮不提交解禁申请；本地基线 Blender 5.3.1、`io_scene_valvesource`/`sourceops` 均 ModuleNotFoundError（行 4）。
- 单位纪律现状：eval §四（行 52–60）Source 1 unit=1 inch=0.0254 m，1 BU=39.3701 units，现状 writer 全程在 Source unit 数值空间、无换算层；`tool\blender\r517_smd_writer.py` 头注释行 27–32 写死二选一（scale_length=0.0254 或导出前乘 0.0254，不许两处都改）。
- 证据路径：`reports\r517_asset_pipdiff.md`、`reports\r517_blender_tooling_eval.md`、`tool\blender\r517_smd_writer.py`。

---

## 3. 部分完成

### 3.1 首图四门（未过）
- 主连通 87.32%（未过 ≥0.95）：`reports\p2_step1_result.json` 行 11 `areas=3177, main_component=2774, main_ratio=0.873151`，行 12 `checkpoint_areas=0, verdict=OUT_OF_BAND_NOT_PAINTED`；`reports\p2_step2_readback.json` 同 ratio。缺的块：几何连通性，非 navgen 抖动（handoff 行 81 同类诊断：高处屋顶集群无坡道）。
- CHECKPOINT 0.0084%（低于 0.1% 下限）：`reports\r517_c32_live_receipt.md` 行 27，备份 pass1 CP(2048) n=4、CP_area=5000.0、total=59,508,281.2、CP_pct=0.0084%，「低于 0.1% 下限，即便用备份也不达标」；live 空网 CP=0/NM=0（行 28–29）。
- NO_MOBS 无引擎证明：`reports\p2_step2_result.json` 行 8 `engine_resave_captured=false`，行 10 `verdict=OFFLINE_SET_OK_ENGINE_RESAVE_NOT_PROVEN`；行 5 离线写 8 区（142,1367,6448–6451,7020,7021），行 9 说明 nav_save 对未编辑网格为空操作，未取得引擎二次序列化。
- 本 build（3177/2774）的地面层密度与地形层 Z：无证据。已查 `p2_step1_result.json`、`p2_step2_result.json`、`p2_step2_readback.json`，三者均无 density / Z 字段；勿与裁定16 旧 build（86.98%，handoff 行 76–78，密度 60.90%、Z 13.00 m）混为同一 build。

### 3.2 15 图 NAV 清账（补刀版，本批在跑，状态可能变化）
- 已到哪：`reports\r517_nav_inventory_15.md`（mtime 15:15:52）+ `.csv`（15:15:46），五根并列搜索（P0 engine `left4dead2\maps` / P1 `_r517` / P2 repo_heavy / P3 `_r511` / P4 `_r516`）。引擎 `left4dead2\maps\all15_*.nav` = 0 个（PowerShell 计数实测）。汇总：可用 6（命中 `D:\L4D2_Work\_r516\navclose2\`，区数 maze_c1=661 / maze_c2=801 / maze_c3=657 / wheat_c1=1640 / wheat_c2=3996 / wheat_c3=3529）、空网42B 1（all15_island_c1，`D:\L4D2_Work\_r511\navsrc2\island\all15_island_c1.nav` 42 B/0 区）、缺失 8（highrise_c1/c2/c3、island_c2/c3、metro_c1/c2/c3）、无BSP 0（行 22–25，明细行 31–71）。
- 缺哪块：缺失 8 张无任何 NAV 版本，未进重生成队列；清单与 batch15 索引 6 张可用图区数已对账一致（行 96–105）。
- 记录位置：`reports\r517_nav_inventory_15.md` / `.csv`；生成时间戳与路径见明细表行 31–71。不引用旧「15/15 缺失」版本。

### 3.3 学习线书稿 4/11
- 已到哪：`reports\r517_learn_book\_index.md` 已落盘 4 份（第4章 22,984 B、第5章 13,688 B、第6章 16,273 B、第9章 4,128 B，行 12–15，SHA256 二次比对一致）。
- 缺哪块：缺 chapter-01/02/03/07/08/10、appendix、entities_565.tsv、entity_schema_gap.csv、entity_gap_summary.md、腿6 CSV（行 46–58 确认缺失，云端 468 项枚举双零命中）。
- 记录位置：`reports\r517_learn_book\_index.md` 第四节。

### 3.4 几何可走面图 15 张缺源
- 已到哪：batch15 仅出 NAV 口径图；几何可走面图（walkgeom）15 张全未出，因无 per-map bands JSON。
- 缺哪块：仅 `D:\L4D2_Work\_r517\terrain\verify_terrain_bands.json` 一份（takeover_a）；其余 14 图无 bands 源。
- 记录位置：`D:\L4D2_Work\_r517\observe\batch15\_batch_index.md` 各行「walkgeom 缺源」；handoff 行 198。

### 3.5 SMD 顶点序缺陷（已修已重编，待实机）
- 已到哪：批39 已把顶点行由 pos→UV→normal→尾权重改为 pos→normal→UV、单骨删尾权重（`r517_asset_rebuild_39.md` §1 行 13–20；`r517_smd_writer.py` 行 21 头注「批39 修正：pos→normal→UV」），九变体重导出 + 重编译，双校验全绿。
- 缺哪块：vcollide 阻挡与实机剪影目视未做，待「一次进图」。
- 记录位置：`reports\r517_asset_rebuild_39.md` §6。

### 3.6 .phy 绑定交付区（已落盘，待实机阻挡验证；非验收）
- 已到哪：批39 三族代理 .phy 已绑入九变体并落盘到 `assets\models\vegetation\`（9 个 .phy，见 §2.6）；状态「已编译、未实机目视」，rc=0 只算编译通过。
- 缺哪块：引擎 vcollide 是否阻挡玩家未实测；交付区绑定与任务4 试编桩（models\test，未落盘交付区）是两批，勿混。
- 记录位置：`reports\r517_asset_veg_proxy.md` 行 9（旧边界）、`reports\r517_asset_rebuild_39.md` §3/§6。

### 3.7 L2 叙事图只 1 张样张
- 已到哪：`reports\r517_l2_sample\` 仅 1 张 PNG `r517_rp5_first_takeover_l2.png` 486,748 B + `r517_rp5_first_takeover_l2_snapshot.json` 45,505 B + 脚本 `r517_l2_sample.py` 38,422 B（均 mtime 02:47）。
- 缺哪块：样张阶段须打「样张 · 数据未定稿」水印（criteria.json L2叙事图 行 44），未做 15 图 L2 量产；campaign 层未实现，换关点只能灰底占位（criteria.json 行 47）。
- 记录位置：`reports\r517_l2_sample\`、`reports\r517_criteria.json` L2叙事图节。

### 3.8 P0.2 引擎四步通道现状（v1/v2/v3 键控均失败；零键控旁路通道活，待接 nav 链）
- v1（`D:\L4D2_Work\_r517\reports\r517_c32_p02_engine_probe_receipt.md`）：`+exec` 通道 `wait` 为 no-op，cfg 在图/网载完前约 3–6s 排空，选中集为空，`nav_delete` 空操作、`nav_save` 无改动不落盘（行 7、27–28）；未拿到与第3步一致的新三数（行 28）。
- v2 SendKeys 三轮失败证据（`D:\L4D2_Work\_r517\reports\r517_c32_p02_engine_receipt_v2.md`，mtime 15:17:17）：
  - 三轮（尝试1 直接发链 / 尝试2 先发反引号开控制台 / 尝试3 循环 AppActivate 重试 + 反引号，行 30–32）均无回显；`console.log` 中 `P0_` 标记计数 = 0、无任何命令回显、无 `Unknown command`（行 6、35、51）。
  - GameNav 全程未写：areas=3177 / main=2774 / components=24 / bytes=3,713,322 B，SHA256 `DA96F0E8352E61BB01A0BEA0150A5E0B942EA5DF8ABC202E4F3D1EE2413972E3`，mtime 停在 13:23:10（行 11、27、55–56）；进程存活（pid 24908，工作集 442–1051 MB），未崩（行 52）。
  - 原因口径（已由主代理裁定，裁定40-3）：失败是 **API 用错** —— `WScript.Shell.SendKeys` 走窗口消息 `WM_KEYDOWN`，Source 在 DirectInput/原始输入下不收该消息，按键未进入控制台；**不是「非交互会话没焦点」**。v2 回执行 59、行 68 的「焦点未持有 / 非交互会话」推断按此更正，不再作为结论。
- v3 SendInput 扫描码通道失败（`D:\L4D2_Work\_r517\reports\r517_c32_p02_engine_receipt_v3.md`，mtime 15:40:22）：
  - 焦点三断言成立：GetForegroundWindow()=4457772 = 目标 hwnd TARGET，FG==TARGET=True（FOCUS_OK，行 11–13），非焦点问题。
  - 每条命令 `SendInput` 返回 0（未插入事件）、`GetLastError=87`（ERROR_INVALID_PARAMETER），事件未入输入队列；扫描码模式（wScan=0x1E）与虚拟键模式（wVk=0x41）诊断同为 0/87（行 20–29）。
  - `P0_`=0、`Unknown command`=0、GameNav 未写（3177 / 2774 / 24comp / 3,713,322 B，SHA `DA96…E2E3`，行 47–49、54–60、65–66）；进程 5276 存活未崩（行 49）。
  - 卡点（推断，未定论）：INPUT 结构封送或 dwFlags 组合被参数校验拒绝，非交互会话下底层注入被拦（行 69–70）。
- 零键控旁路通道活（已实证，本批在跑）：`logic_auto` 的 `OnMapSpawn` 把 `echo P0_B_PING` 送进 `point_servercommand`（p0_cmd）由引擎自行执行，全程无键控。证据 `D:\L4D2_Work\_r517\reports\r517_p0_bypass_prep.md` 第八节（行 131–147）+ `r517_p0_bypass_run.json`：console.log L206 `P0_B_PING2`、L207 `P0_B_PING`（行 22–24），`Unknown command`=0、FCVAR 拒绝=0（行 27–31）；新 BSP `D:\L4D2_Work\_r517\p0_bypass\r517_p0_bypass.bsp` 3,988,536 B，SHA256 `71495F04D8251B1B94D827CFAB07C3DFA02E6098ABB8254D4DD51EC20FD1CA42`，vbsp rc=0 / errors=0（prep 行 60–61、96）。
- 待办（未验证）：把 nav 命令序列接进 OnMapSpawn 的延时输出（output 自带 delay 字段），能否过 FCVAR 跑 nav_generate 未验证；本批未跑 nav_generate/nav_analyze/nav_save（run.json 行 43–46）。
- 证据路径：`D:\L4D2_Work\_r517\reports\r517_c32_p02_engine_probe_receipt.md`、`…_v2.md`、`…_v3.md`、`D:\L4D2_Work\_r517\reports\r517_p0_bypass_prep.md`、`r517_p0_bypass_run.json`、`D:\L4D2_Work\_r517\p0_bypass\r517_p0_bypass.bsp`。

---

## 4. 未开始

### 4.1 T 阶段全部
- 无 `reports\r517_test_report.md`（PowerShell 在 reports 与 `D:\L4D2_Work\_r517\reports` 两目录 glob `*test_report*` = 0 命中）；`left4dead2\maps\` 下无 15 图新编译 BSP/vpk，仅有旧 `.assets`（12-09）。
- roadmap §3（`reports\r517_phase_gate_roadmap.md` 行 135–158）流水线 vbsp→vvis→vrad→nav_generate→读 console.log→smoke→走图→多机位→全量回归 15 图，未启动；退出条件行 154–158（15 图 0 崩溃、主连通 ≥95%、六道闸门全绿、每图 ≥3 机位、r517_test_report.md）未满足。

### 4.2 CHECKPOINT 三方案（cp_try 目录不存在）
- `_r517\cp_try\` 与工作区全盘递归搜 `cp_try` 目录 = 0 命中；`reports\` 无 `*cp_try*`、无 `*checkpoint*plan*` 文件。P0.2 引擎四步未拿到实机数（v1/v2/v3 键控失败、旁路 echo 活待接 nav 链，见 §3.8），三方案排在 P0.2 通道打通之后（handoff 行 211）。

### 4.3 all15_maze_c1 CRASH 未修
- `D:\L4D2_Work\_r516\bisect\crash_all15_maze_c1_c1_minimal_control_20261211-124310.json`：行 7 `crash=true`、行 13 `verdict=CRASH`、行 15 `dialog_title=Engine Error`、行 5 `bsp_bytes=14,622,439`；同目录 2026-12-11 另有多份 crash json/log/console.log。roadmap §3.2 行 150 「maze 旧图 all15_maze_c1 旧自测 CRASH，先修崩溃再进回归」。

### 4.4 reports\r517_direction_changelog.md 不存在
- Test-Path = False；两 reports 目录 glob `r517_direction_changelog*` = 0 命中。仅有不同文件 `reports\r517_changelog.md`（164 B，12-11，城市17 视频窗删档记录，行 1），非方向变更日志。

---

## 5. 已撤回的错误结论

### 5.1 NAV 体积异常
- 原结论：我方 NAV 体积超标，应削 nav 字节。
- 撤回理由：`reports\r517_learn_nav_census.md` §三 行 45–50：官方 .nav 最大 14.82 MB（c3m2_swamp，5680 区），我方最大 9.25 MB（c1m1_highrise，5797 区）；官方 nav/bsp 体积占比中位 20.6%；「我们没有体积超标，绝对量还在官方区间内，之前 NAV 体积异常的判断是错的」。
- 现口径：绝对量在官方区间内；真正异常是每 m² 太稀（B/m² 对照见 §2.3），不往削字节方向使劲。

### 5.2 PLAYER_START 缺失是缺陷
- 原结论：我方 15 张 PLAYER_START=0 是缺陷，校验器应判。
- 撤回理由：`reports\r517_learn_nav_census.md` §五 行 96–97：官方仅 7/23 张在 .nav 留 PLAYER_START，该位由 info_player_start 在加载地图时分配、不一定随生成落盘；「我方 15 张 PLAYER_START=0 不构成缺陷，校验器不要拿它当判据」。
- 现口径：PLAYER_START 不作判据；CHECKPOINT 23/23 全覆盖才是硬判据（行 98）。

### 5.3 区面积四套数（2.27 / 6.58 / 143 / 488，另含 13.48）
- 原结论：腿6 给的每区面积/B/m² 四套数直接作对照基准。
- 撤回理由：`reports\r517_criteria.json` 区面积节行 52 作废数字 `[2.27, 6.58, 13.48, 143, 488]`，行 53「在我方矩形口径下复现不出来，口径未明」；`reports\r517_area_metrics_summary.md` 行 8–9「历史给定四套数一律作废，禁止作为判据或对照基准」。
- 现口径：只引矩形口径 + 来源 CSV（§2.3），P50 ≤3 m² 挂起不作判据。

### 5.4 双实例并行可行
- 原结论：开第二个游戏实例并行跑。
- 撤回理由：`reports\r517_overnight_handoff.md` 裁定39① 行 205「双实例正式结案：不可行，不再尝试，已验证不可行（原因：exec 延时无效）」；`D:\L4D2_Work\_r517\reports\r517_c32_p02_engine_probe_receipt.md` 行 7：`+exec` 下 wait 为 no-op，cfg 在图/网载完前约 3–6s 排空，nav_delete 空操作、nav_save 不落盘（GameNav mtime 不变）。
- 现口径：键控三通道（+exec / SendKeys / SendInput）均失败结案，改走零键控旁路 `OnMapSpawn → point_servercommand`（echo 已活，nav 链待接，见 §3.8）；游戏实例并行上限 1（criteria.json 行 68）。本条撤回的是「双实例并行」，与键控通道是两件事。

### 5.5 srctools 替换写盘层
- 原结论：用 srctools 导出替换自研 SMD 写盘。
- 撤回理由：`reports\r517_asset_pipdiff.md` 行 40 `same_bytes=false`（自研 2696 B vs srctools 3063 B，差异见 §2.9），行 67「不满足替换门槛，继续自研写盘层，不换 srctools」。
- 现口径：srctools/ValveSMD 仅作校验器，不进主链写盘。

---

## 6. 剩余工时与风险

### 6.1 分段工时（按 65–90 小时口径，依据 handoff 原文）
总时长口径：`reports\r517_overnight_handoff.md` 行 211「双实例落空，总时长回到 65–90 小时（60–95 偏下段），不再按 50–75 报」。

| 分段 | 小时区间 | 依据（handoff 行号 / 文件） |
| --- | --- | --- |
| P0.2 引擎四步打通（旁路接 nav 链）+ CHECKPOINT 三方案口径统一 | 4–7（时间盒）+ 三方案未单列 | 行 180「时间盒 4–7 小时」；行 211 三方案排在 P0.2 之后；旁路 echo 已活、nav 序列未验（§3.8） |
| 首图几何连通修复（主连通 87.32%→≥95%）+ CHECKPOINT/NO_MOBS 达标复验 | 无单列条目，含在总量内 | p2_step1_result.json 行 11；无独立工时文件，不臆造数字 |
| 24 机位离线预算 + 15 图拍摄 + 拼版索引 | 4–5（拍摄）+1.5（拼版）/ 或 9–11（另一口径） | 行 195「单图 12–18 分钟、15 图 4–5 小时 + 拼版索引 1.5 小时」；行 136「每图 25–35 分钟 + 10 分钟拼版，15 图 +9–11 小时」；行 101/116「每图 +20–30 分钟，15 图 +5–8 小时」 |
| T 阶段编译 + 走图 + 15 图全量回归 | 20–30（或 28–40 另一口径） | 行 101/116「T 阶段预算 15–22h → 20–30h」；行 136「T 20–30h → 28–40h」 |
| 15 图缺失/空网 NAV 补生成（8 缺失 + island_c1 42B） | 无单列条目，含在总量内 | r517_nav_inventory_15.md 行 22–25；无工时文件，不臆造 |

### 6.2 三条最可能拖长的主风险
1. **零键控旁路待接 nav 链：echo 已通，nav 命令能否过 FCVAR 未验证**
   - 触发条件：键控三通道（v1 +exec wait no-op；v2 SendKeys WM_KEYDOWN 不收；v3 SendInput 返回 0 / err 87）均失败结案（§3.8）；旁路 `OnMapSpawn → point_servercommand(echo)` 已实证为活（run.json L206/L207，Unknown=0/FCVAR拒绝=0），但把 nav_generate/nav_analyze/nav_save 序列接进 OnMapSpawn 延时输出后能否被引擎执行、是否被 FCVAR 拦，未验证。
   - 影响判据条目：`hard_gates_每图.NO_MOBS`（criteria.json 行 22 required，离线改文件不算）、CHECKPOINT 引擎二次序列化；若 nav 序列被 FCVAR/权限拦，这两门仍拿不到实机数，首图无法 PASS。
2. **主连通几何断开（高处屋顶集群无坡道）**
   - 触发条件：非主块为 z2000+ 屋顶集群，与主块间无坡道/楼梯连接（handoff 行 81；p2_step1_result.json main_ratio=0.873151）。
   - 影响判据条目：`hard_gates_每图.主连通率 >=0.95`（criteria.json 行 16）；当前 87.32% 未过，不修复则不晋级 15 图全量。
3. **15 图 NAV 大面积缺失/空网**
   - 触发条件：8 张无任何 NAV 版本、island_c1 为 42B 空网（r517_nav_inventory_15.md 行 23–25，本批在跑）。
   - 影响判据条目：T 阶段退出条件「15 图主连通 ≥95%、全量回归」（roadmap 行 155）；无 NAV 则连通率/密度/Z 全部无法实测，全量回归空转。

---

## 附：账实不符（重点产出）

**主不符：台账记「恢复中」，回执与磁盘显示已恢复对齐。**
- 台账原文：`reports\r517_learning_ledger.md` 行 6「P0 42 B 空网事故：从 `.nav.bak-20261213-132311`（3,713,322 B / analyzed=1）恢复中（裁定 33；A 腿确认恢复后改记『已恢复』）。」
- 磁盘/回执原文：`reports\r517_c32_decision33_p0_receipt.md` P0.1 行 7–15 已「完成，三项对齐」：analyzed=1、areas=3177、main_comp=2774、bytes 3,713,322、SHA256 DA96F0E8…；恢复副本 `D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav` 实测 3,713,322 B 存在。
- 差异：台账仍写「恢复中」并留「确认恢复后改记已恢复」的待办，而回执与磁盘证明恢复已完成；台账行 6 未回写。台账 mtime 14:08:57，早于回执落地。

**次项（时间差，非 settled 错误，列入待回写）：** `reports\r517_overnight_handoff.md` 行 208–209 裁定39③④记为「批准修 / 计划中」，而 `reports\r517_asset_rebuild_39.md`（15:10:52）与交付区 9 个 .phy（15:08:46–49）显示批39 已执行完成；handoff mtime 15:07:14 早于执行，属顺序时差，建议批收尾后回写台账，不作为错误结论。

---

信心指数 8/10。
扣分点：① 87.32% build 的密度/Z 无证据（p2 三份 JSON 无该字段），未替代；② 旁路 echo 已活，但 nav 命令序列接进 OnMapSpawn 后能否过 FCVAR 跑 nav_generate 未验证，本报告只记已实证部分；③ 15 图 NAV 清单 mtime 15:15:52，汇总数可能随在跑腿变化；④ T 阶段与缺失 NAV 补生成无独立工时条目，分段表中标「含在总量内」未给具体小时；⑤ 独立 BSP 几何普查报告按无证据处理，未排除散落在 vbsp 日志中的片段。
