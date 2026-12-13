# r517 CHECKPOINT live 验收 + 裁定32 交接回执（本批时间盒耗尽，未跑 live）

> 状态判定：**本批未完成 live 验收**。实体侧代码改动已落盘并通过 `node --check`，但**尚未重编 BSP、未跑完整 navgen**，工作目录 VMF/BSP 中查不到新增实体，因此三件验收无实测数值，不得宣称通过。裁定32 四条实验未启动，登记 handoff。

## 一、本批已完成（可核验，带文件:行号）

### 1) 实体侧：coord2map.mjs（已改，`node --check` 通过）
文件：`tool\coord2map.mjs`（备份 `coord2map.mjs.bak_r517_night_20261213_130703`）
- `6113-6116` `func_nav_attribute_region`（CHECKPOINT 区，spawnflags=2048/0x800），盒 `[sx-half, sy-half, z0, sx+half, sy+half, z0+24]`，材质 `TOOLS/TOOLSNODRAW`，targetname=`attr_checkpoint_room`
- `6118-6121` `func_nav_attribute_region`（NO_MOBS 区，spawnflags=8192/0x2000），同盒，targetname=`attr_nomobs_room`
- `6123-6128` `prop_door_rotating_checkpoint`，model=`models/props_doors/checkpoint_door_-02.mdl`，origin=`sx sy z0+1`，angles=`0 0 0`，targetname=`checkpoint_entrance`
- 注意：`coord2map.mjs` 内**未出现** `nav_max_view_distance`（Grep 0 命中）；该项只写进了 ps1，生成器默认参数侧缺口见下「未完成」。

### 2) 官方实体表（已产出，23 张 stock 战役，485 行）
文件：`reports\r517_official_checkpoint_entities.csv`
- `prop_door_rotating_checkpoint`：**23/23** 张图命中（36 行，一关可有多扇）
- `func_nav_attribute_region`：**21/23** 张图命中（353 行）；缺 `c1m3_mall`、`c3m3_shantytown`
- `info_changelevel`：18/23
- 前 5 行样例（CSV 原文）：
  1. `c1m1_hotel,info_player_start,2032.11 5680.25 2465,point(无模型),`
  2. `c1m1_hotel,info_player_start,1755.9 5703.28 2657,point(无模型),`
  3. `c1m1_hotel,info_player_start,672 6208 2703.74,point(无模型),`
  4. `c1m1_hotel,info_changelevel,,brush(绑定模型*34),targetname=c1m1_c1m2_changelevel; spawnflags=0; map=c1m2_streets; landmark=c1m1_c1m2_landmark`
  5. `c1m1_hotel,func_nav_attribute_region,,brush(绑定模型*35),spawnflags=532482; precise=0`
- 抄位来源（照官方实测，未自编）：
  - CHECKPOINT=2048：`c1m4_atrium` 行46 `targetname=navattr_scavenge_checkpoint; spawnflags=2048; precise=0`（同类另见 c2m1_highway 行82、c3m1_plankcountry 行172）
  - NO_MOBS=8192：官方大量 8192 区，样例 c3m1_plankcountry 行171 `survival_nav_battlefield; spawnflags=8192; crouch=1`、c4m1_milltown_a 行222/229/230/233
  - 门：c1m1_hotel 行8 `prop_door_rotating_checkpoint ... checkpoint_door_-02.mdl; targetname=checkpoint_entrance; spawnflags=8192; speed=200`

### 3) 源码键值契约（terrornav.cpp 原文摘句，D 段可直接复用）
`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\terrornav.cpp`
- 6117 `if ( regionExtent.IsOverlapping( areaExtent ) )`
- 6122-6124 `ray.Init( vec3_origin, vec3_origin, areaExtent.lo, areaExtent.hi ); enginetrace->ClipRayToEntity( ray, MASK_ALL, this, &tr ); if ( tr.startsolid )`
- 6126 `area->SetSpawnAttributes( area->GetSpawnAttributes() | m_spawnflags );`（OR 进 spawn_attr，体积门，绕开 info_changelevel 点 AABB）

### 4) nav_max_view_distance=2000（裁定31-1，仅 ps1 侧）
`tool\nav_generate_map.ps1`
- 495-496 内联 F7 链：`$effectiveView = if ($NavMaxViewDistance -ge 0) {...} else { 2000 }`；`$viewPart = "nav_max_view_distance $effectiveView;"`
- 592-593 NavCmdline：`$cmdline += @('+nav_max_view_distance', "$effectiveView")`
- **缺口**：coord2map.mjs 生成器默认参数处未见该 cvar（Grep 0 命中），待补。

### 5) 孤立区清理固定后处理（裁定31-4，已写进脚本）
`tool\nav_generate_map.ps1`
- 114-120 注释：默认开启，`-SkipOrphan` 关；固定工序 nav_generate+nav_save 后离线 BFS 挑孤立区，逐行 exec cfg 后 nav_load 回读断言区数下降。
- 508-527：`if ($SkipOrphan) { 写 ORPHAN_SKIPPED=1 }`；否则自动模式 `r517_orphan_ids.py` 生成 `orphan_clean.cfg`，F7 链 `...nav_generate;nav_save;exec orphan_clean.cfg;echo ORPHAN_CLEAN_DONE`。
- 坑注释已写死：N 条命令塞单条 bind 会被命令缓冲截断成 Unknown command 碎片，必须逐行 cfg exec。
- **本批未实跑回读断言**（无新 navgen）。

## 二、未完成 / 未实测（不得当作通过）
1. **重编 BSP**：当前 VMF（4:30:59）Grep 0 命中新实体，BSP（4:33:38，6,075,172 B）为旧几何，mjs 改动未被吐出。需先跑生成器重出 VMF → vbsp/vvis/vrad。
2. **三件 live 验收全部无数据**：analyzed=1 未测；nav_save 回读区数不变 + CHECKPOINT 占比 0.1%–5% 未测；NO_MOBS 位在否未测；BSP 时间戳晚于 navgen 开始时间未测。
3. **孤立清理 nav_load 回读断言**未实跑，无日志行可贴。
4. coord2map.mjs 生成器默认参数补 nav_max_view_distance=2000 缺口未补。

## 三、基线体积账 / 哈希（handoff 起点，改前留底）
- BSP：`D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover.bsp`
  6,075,172 B，mtime 2026-12-13 04:33:38，SHA256=`1C628F661ED6A6C99784E3A2030AA9A4491E2782138759903EBB6D82D5F6B39C`
- NAV：同目录 `.nav` 3,183,067 B，mtime 04:37:55，SHA256=`D896674819488950F9BA5EEFCD95EDD15CA92DCA8CFE7E8144904576F1E7C23F`（与报告 navgen_..._043546.json 一致，证明该次用旧 BSP）
- 最近一次 rp5_takeover navgen 报告：`reports\navgen_r517_rp5_first_takeover_20261213-043546.json`（nav_pass=2，bsp_delta=0）

## 四、裁定32（#32，未启动，排在 live 验收后串行，时间盒 4–7h）
- A 正向对照：同图同 seed，A1 `nav_quicksave 1` vs A2 `nav_quicksave 0`+完整 nav_generate，属性位集合（CHECKPOINT/NO_MOBS/THREAT/NOT_CLEARABLE/RESCUE_CLOSET）diff 表。
- B 反向对照：复制一张官方 BSP+同名 nav 到临时目录（**不动 loose_archive 原件，改前记 SHA256、改后复核**），B1 quicksave1 看 CHECKPOINT 是否消失，B2 quicksave0 看是否恢复。
- C 工具交叉：禁用 nav_parser.py 自校，用异实现/引擎 nav_trouble_report 计数核对位偏移与区数。
- D 源码交叉：摘 terrornav.cpp/nav.cpp 三处原文（nav_quicksave 分支、CHECKPOINT 写入点、analyze 调用链）+ 指出决定跳过的行。
- 纪律：每条单独 JSON/CSV 双跑一致；结论只写成立/不成立/部分成立；A 成立 B 不成立时口径「流水线确实跳过 analyze（A 直接证明）；官方 nav 位另有来源（B 未复现）」。
