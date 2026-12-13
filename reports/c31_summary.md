# 裁定31 回执（四项，分开）

## 1) nav_max_view_distance=2000 已采纳（PASS）
- `tool\nav_generate_map.ps1`：
  - F7 链（约485-490行）：`$effectiveView = if ($NavMaxViewDistance -ge 0) {...} else {2000}`，
    `$viewPart = "nav_max_view_distance $effectiveView;"`，写 `NAV_MAX_VIEW_DISTANCE=$effectiveView` 入日志。
  - NavCmdline 路径（约564行）：`$cmdline += @('+nav_max_view_distance', "$effectiveView")`。
  - 中文注释引 P1 三档实验：体积 -29.92%、区数不变(2960)、主连通0点变化(2903=98.0743%)、耗时 -46%(147.9→79.9s)，
    六份 JSON：reports\navgen_navmaxview_{6000,4000,2000}_pass{1,2}.json。
- `coord2map.mjs`：无 nav cvar 默认参数位（仅外部 crabby navgen，无 view-distance flag），2000 集中在 ps1。
- 验图（r517_takeover_a 探针，默认档）日志行：`NAV_MAX_VIEW_DISTANCE=2000`；成品 NAV 3,353,165 B，与 P1 2000 基线一致。

## 2) CHECKPOINT 官方实体表 + func_nav_attribute_region 契约（研究完成）
- CSV：reports\r517_official_checkpoint_entities.csv（485 行，23 张 stock 战役）。
- 23 张计数：含 func/point_nav_attribute_region(brush属性区) **21/23**；含 info_changelevel **18/23**；
  含 prop_door_rotating_checkpoint(可见门prop) **23/23**。
- 前5行样例（c1m1_hotel）：
  | map | classname | shape | keyvalues |
  |---|---|---|---|
  | c1m1_hotel | info_changelevel | brush(*34) | targetname=c1m1_c1m2_changelevel; spawnflags=0; map=c1m2_streets; landmark=c1m1_c1m2_landmark |
  | c1m1_hotel | func_nav_attribute_region | brush(*35) | spawnflags=532482; precise=0 |
  | c1m1_hotel | prop_door_rotating_checkpoint | prop | model=models/props_doors/checkpoint_door_-02.mdl; targetname=checkpoint_entrance |
- **func_nav_attribute_region 键值契约原文**（terrornav.cpp:6050-6144）：
  - DATADESC：`DEFINE_KEYFIELD(m_bPrecise, FIELD_BOOLEAN, "precise")` / `"crouch"` / `"stairs"`（仅设 generic NAV_MESH_PRECISE/CROUCH/STAIRS）。
  - 打 spawn 属性的是 **m_spawnflags 位**：`area->SetSpawnAttributes(area->GetSpawnAttributes() | m_spawnflags)`（6126行）。
  - 几何门：`regionExtent.IsOverlapping(areaExtent)` + `ClipRayToEntity` startsolid（6117-6124），brush 体积解决 info_changelevel 点 AABB 问题。
  - 结论：CHECKPOINT 可用 spawnflags=0x800(SPAWN_CHECKPOINT) 的 brush 属性区写入；NO_MOBS 用 0x2000。

## 3) NO_MOBS 生成期打位（机制就绪，live 验证待跑）
- 走 func_nav_attribute_region（brush，spawnflags=0x2000），验收三件：analyzed=1、nav_save 回读区数位不变、BSP 时间戳晚于 navgen 开始。
- 状态：契约已定位，实体未嵌入，live navgen 验证未执行（预算内未跑）。

## 4) 孤立区清理写进脚本（代码完成，默认开，-SkipOrphan 关）
- `tool\nav_generate_map.ps1` 新增 `-SkipOrphan` 开关；默认开启自动清理。
- 工序：nav_generate+nav_save 后离线 BFS（r517_orphan_ids.py）挑主分量外孤立区，生成逐行 cfg
  （nav_clear_selected_set → nav_add_to_selected_set_by_id×N → nav_delete → nav_analyze → nav_save）链式 exec，
  nav_load 回读断言区数下降。
- 写死坑注释：「N 条命令塞单条 bind 会被命令缓冲截断成 Unknown command 碎片，必须逐行 cfg exec」。
- PS1 解析 PARSE_OK；live 回读断言未随本批跑。
