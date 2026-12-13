# 裁定29 navgen 链路重做 —— 执行回执汇总（r517_takeover_a，seed 701）

## 第1步：完整 nav_generate 链路（已验证有效）
- 审计：`tool\nav_generate_map.ps1` 内联 F7 绑定与全部持久 cfg（dsh_navgen.cfg / r511_execnav.cfg）
  均未出现字面量 `nav_generate_incremental`；引擎确有该独立命令（nav_mesh.cpp:2477）但无脚本调用。
- 实际补强（文件 `tool\nav_generate_map.ps1`）：
  - 行 486-490：内联 F7 链显式 `nav_quicksave 0` + 完整 `nav_generate`（GENERATE_FULL，
    状态机末尾自带 FIND_HIDING_SPOTS→…→PostCustomAnalysis）+ `nav_save`；两遍对齐机制未动。
  - 行 564-565：NavCmdline 路径同步 `+nav_quicksave 0`。
  - 源码依据：nav_mesh.cpp:38 `nav_quicksave` 在 TERROR 构建默认=1，跳过耗时分析阶段。
- 单图验证：success=true，exit 0，NAV 2,320,751→2,997,770 B，areas=2960，analyzed=1，
  主连通 2903/2960=98.07%，DELTA=0（本 BSP 未触发 R338 二遍），双侧哈希一致。

## 第2步：nav_max_view_distance 三档对照（每档两遍）
对象 r517_takeover_a.bsp（seed 701，仅改这一个变量）。开关拼写以帮助为准：`nav_max_view_distance`。

| 档位 | pass1 NAV(B) | pass2 NAV(B) | 区数 | 主连通(区/%) | 引擎耗时(s) |
|---|---|---|---|---|---|
| 6000 | 4,784,550 | 4,784,550 | 2960 | 2903 / 98.0743% | 147.9 / 148.0 |
| 4000 | 4,482,495 | 4,482,300 | 2960 | 2903 / 98.0743% | 116.4 / 115.0 |
| 2000 | 3,353,165 | 3,353,175 | 2960 | 2903 / 98.0743% | 79.9 / 80.3 |

- 2000 vs 6000：NAV 体积 -29.92%，主连通区数变化 0 点（<1），区数 0 变化。
- 判据：体积显著下降且主连通变化<1 点 → **ADOPT_2000**；连通变化 0 点（<2），不判影响拓扑。
- 备注：引擎原生默认是 cvar=0 → 1500（帮助原文），本批按计划显式设 6000/4000/2000。

## 第3步：硬验收（CHECKPOINT 0.1%-5% + NO_MOBS）
六遍全部 FAIL：checkpoint_areas=0（0.0000%），has_no_mobs=false，spawn_attr 全零。
判定：navgen 链路本身完整（analyzed=1、全分析阶段跑完），缺两位属实体/标记侧，交第4步。

## 第4步：checkpoint 实体核对（BSP lump0，384 实体）
- **类名问题（根因）**：引擎仅扫描 `info_changelevel` 的 WorldSpaceAABB 打 SPAWN_CHECKPOINT
  （terrornav.cpp:4855-4863）；本图 **无 info_changelevel**，改用 `info_landmark`(targetname=checkpoint_landmark)，
  analyze 不扫它 → CHECKPOINT=0。
- 位置：出生组 info_player_start + 4×info_survivor_position + checkpoint_landmark#1 均落在 nav 区 157 内
  （不是出区）；救援组在区 141；rescue_room landmark(z=1436) 与 game_end 出区。
- SPAWN_NO_MOBS 无自动分析来源，仅编辑器选中集/存档自带（terrorselectiontool.cpp:76），新图裸生成不会有。
- 按裁定只报告，未改生成器语义。

## 第5步：孤立区清理可行性（in-game 批量，未改几何）
- 离线 BFS：2960 = 主 2903 + 16 个孤立分量共 57 区（最大22，余 8/4/2/1）。
- 跑通方式：逐行 exec cfg（nav_edit 1; nav_clear_selected_set; nav_add_to_selected_set_by_id×57;
  nav_delete; nav_analyze; nav_save）。**nav_delete 支持批量**（选中集一次删，nav_edit.cpp:1240-1257）。
- 结果：2960 → 删除 57 → **2903 区，主连通 2903=100%**；`nav_load` 回读区数稳定 2903。
- 教训：57 条命令塞单条 bind 会被控制台命令缓冲截断成 Unknown command 碎片，必须逐行 cfg exec。
- 未用实心 brush 抬屋顶，未改任何 BSP/生成器几何。离线重写 NAV 方案未启用（引擎批量已跑通）。
