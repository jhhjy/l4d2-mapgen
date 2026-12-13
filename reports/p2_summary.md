# P2 回执：CHECKPOINT / NO_MOBS 硬验收（两步分开报数）

目标图：r517_rp5_first_takeover（与探针 r517_takeover_a 不同）。nav_max_view_distance 未改动生成器默认。

## 第1步：补 info_changelevel —— CHECKPOINT=0（带外，没打位）

### 改动落点
- 生成器 `tool\coord2map.mjs` 行6103-6106：在 checkpoint_landmark 旁补发
  `info_changelevel`（类名正确），targetname 沿用 `checkpoint_landmark`，origin `sx sy z0+24`
  （地板顶面=nav行走面；首版 z0+4=1280 埋地板下，经源码 Extent::IsOverlapping(nav.h:214) 三轴
  判定不重叠，已抬到 1300）。
- 本图 VMF 注入（复现生成器输出，因原 seed/后处理层不可复现，未整图重生成）：
  - id12772 `info_changelevel` origin=(2325.17,-538.71,1300) targetname=checkpoint_landmark（起点屋）
  - id12773 `info_changelevel` origin=(-2578.75,-564.14,1300) targetname=checkpoint_landmark（救援屋）
  - 旧 info_landmark 与 info_survivor_rescue×3、rescue_room landmark 全部未改。

### 两遍 navgen（nav_quicksave 0 + 完整 nav_generate，自动 pass2 对齐）
- pass1（043121）：bsp 3,982,772 → 6,075,172（+2,092,400，引擎补 pakfile/环境光），
  nav 3,183,067 B，nav_header_patched=3982772->6075172。
- pass2（043546）：bsp_delta=0，nav 3,183,067 B，sha256=D896674819488950F9BA5EEFCD95EDD15CA92DCA8CFE7E8144904576F1E7C23F，
  nav_header_patched=none，工程/游戏双侧哈希一致。
- 产物：areas=3177，analyzed=1，main=2774（87.3151%）。

### 判据（0.1%–5%）
- checkpoint_areas=0，checkpoint_ratio=0.0000% → **带外，没打位**。
- 判断：实体被引擎枚举（日志两次 "an info_changelevel doesn't have a map"），但点实体 WorldSpaceAABB
  未与区体相交触发 CheckpointSetter（PostCustomAnalysis terrornav.cpp:4855；HasNodes 门 4535）。
  两次 navgen（z=1280 / z=1300）均 0。未改判据。
- 救援组（info_survivor_rescue×3 / rescue_room）不受影响，实体数 431→433（仅+2 info_changelevel）。

## 第2步：离线置 NO_MOBS —— 文件置位8区，引擎重存证明未取到

### 置位清单与依据（出生/安全屋相关区，主连通分量、同层 z≈1300）
- 起点区 id=142（XY 命中 info_player_start 2325.17,-538.71）+ 其四方向直连同层邻居：
  1367, 6448, 6449, 6450, 6451, 7020, 7021（共8区）。
- 离线写 spawn_attr |= SPAWN_NO_MOBS(0x2000)，文件回读 no_mobs=8，结构完好（3177区/main2774，
  bytes 不变 3,183,067）。

### 回读
- 引擎 Load 直接读原始 m_spawnAttributes（terrornavfile.cpp:203，载入无掩码清洗）；
  Save 掩码 SPAWN_SAVED_ATTRIBUTES 含 0x2000（terrornav.h:155）。
- nav_save 对未编辑网格为空操作（命令行 +nav_save 与 cfg 延时链均未回写文件，mtime 不变），
  未能取得引擎二次序列化证明文件 → "回读稳定"未做引擎重存实证，按规则不宣称 PASS。
- 建议转生成期显式标记方案：PostCustomAnalysis 4809-4821 的 func_nav_attribute_region /
  point_nav_attribute_region（ApplyNavAttributes）按实体包围盒给区喷涂属性，可跨 nav_generate 留存。

## 体积账
- 生产 BSP 6,075,172 B（引擎改写后，pass2 DELTA=0）；生产 NAV 3,183,067 B。
- vbsp 裸编 BSP 3,982,772 B（无 vrad 光照 lumps，仅用于 nav 分析，不代表成品光照）。
- 备份：coord2map.mjs / vmf / bsp / nav 均有 .bak_r517_night_20261213_041452~041627。
