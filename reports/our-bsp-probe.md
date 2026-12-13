# 三方图 BSP 二进制解析

共 7 张图。

## 零、怎么读这张表（三条须知）

1. **僵尸刷新点列几乎全是 0，不代表图上没有僵尸。** L4D2 的 AI 出生位置
   主要由 **nav 网格** 决定，实体里的 `info_zombie_spawn` 只是部分图用的补充手法。
   所以这一列低是正常的，真正的密度要读 .nav，不是读实体块。
2. **检查点列全 0 同理。** 战役检查点由章节边界与 `func_checkpoint` 决定，
   而且每关通常单独一个 BSP，检查点在关与关之间，不落在本关实体里。
3. **面数 / 平面数来自 lump 字节量除以固定结构体大小**，整除校验通过才填数，
   不通过一律标 `?`。**道具数**是实体块里所有 `prop_*` 的总和，
   **唯一模型**是不重复的模型路径数——这两列才反映场景装点密度。
   注意 `MODELS` lump 记的是 brush model（世界刷 + func_brush），**不是道具模型**，别混。

## 一、规模与玩法密度总表

| 地图 | BSP 大小 | 实体 | 面数 | 平面 | 道具 | 唯一模型 | 光源 | panic/潮 |
|---|---|---|---|---|---|---|---|---|
| metro_c1.bsp | 2.4 MB | 220 | 2253 | 1352 | 0 | 0 | 56 | 7 |
| metro_c2.bsp | 2.4 MB | 212 | 2264 | 1376 | 0 | 0 | 56 | 7 |
| metro_c3.bsp | 2.3 MB | 214 | 2363 | 1242 | 0 | 0 | 62 | 7 |
| metro_dbg2.bsp | 0.5 MB | 153 | 1709 | 846 | 3 | 3 | 58 | 7 |
| skyscraper_c1.bsp | 6.8 MB | 243 | 7371 | 4514 | 4 | 4 | 61 | 7 |
| skyscraper_c2.bsp | 5.3 MB | 233 | 6136 | 2912 | 3 | 3 | 61 | 7 |
| skyscraper_c3.bsp | 4.8 MB | 201 | 5185 | 2762 | 4 | 4 | 50 | 7 |

## 二、各图实体分布（前 12）

### metro_c1.bsp
- BSP 版本 21，实体 220 个
- `info_zombie_spawn` × 77（僵尸刷新点）
- `light` × 56（点光源）
- `weapon_item_spawn` × 34
- `infodecal` × 14
- `weapon_rifle_spawn` × 5
- `info_survivor_position` × 4
- `info_landmark` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `trigger_once` × 3（一次性触发）
- `info_survivor_rescue` × 2
- `weapon_pain_pills_spawn` × 2（止痛药）
- `worldspawn` × 1

### metro_c2.bsp
- BSP 版本 21，实体 212 个
- `info_zombie_spawn` × 73（僵尸刷新点）
- `light` × 56（点光源）
- `weapon_item_spawn` × 33
- `infodecal` × 13
- `weapon_rifle_spawn` × 5
- `info_survivor_position` × 4
- `info_landmark` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `trigger_once` × 3（一次性触发）
- `weapon_pain_pills_spawn` × 2（止痛药）
- `worldspawn` × 1
- `info_player_start` × 1（玩家起点）

### metro_c3.bsp
- BSP 版本 21，实体 214 个
- `info_zombie_spawn` × 74（僵尸刷新点）
- `light` × 62（点光源）
- `weapon_item_spawn` × 29
- `infodecal` × 10
- `weapon_rifle_spawn` × 5
- `info_survivor_position` × 4
- `info_landmark` × 3
- `info_survivor_rescue` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `trigger_once` × 3（一次性触发）
- `weapon_pain_pills_spawn` × 2（止痛药）
- `worldspawn` × 1

### metro_dbg2.bsp
- BSP 版本 21，实体 153 个
- `light` × 58（点光源）
- `info_zombie_spawn` × 29（僵尸刷新点）
- `weapon_item_spawn` × 18
- `infodecal` × 6
- `weapon_rifle_spawn` × 5
- `info_survivor_position` × 4
- `prop_physics` × 3（物理道具）
- `info_landmark` × 3
- `info_survivor_rescue` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `trigger_once` × 3（一次性触发）
- `weapon_pain_pills_spawn` × 2（止痛药）
- 高频模型：
  - 1 × `models/props_industrial/construction_crane_leverhandle.mdl`
  - 1 × `models/props_fairgrounds/garbage_drinks_container_crushed.mdl`
  - 1 × `models/props_fairgrounds/arcadegame01.mdl`

### skyscraper_c1.bsp
- BSP 版本 21，实体 243 个
- `info_zombie_spawn` × 89（僵尸刷新点）
- `light` × 61（点光源）
- `weapon_item_spawn` × 35
- `infodecal` × 16
- `weapon_rifle_spawn` × 5
- `prop_physics` × 4（物理道具）
- `info_survivor_position` × 4
- `info_landmark` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `trigger_once` × 3（一次性触发）
- `info_survivor_rescue` × 2
- `weapon_pain_pills_spawn` × 2（止痛药）
- 高频模型：
  - 1 × `models/props_industrial/construction_crane_leverhandle.mdl`
  - 1 × `models/props_fairgrounds/garbage_drinks_container_crushed.mdl`
  - 1 × `models/props_fairgrounds/garbage_hamburger_container.mdl`
  - 1 × `models/props_fairgrounds/arcadegame01.mdl`

### skyscraper_c2.bsp
- BSP 版本 21，实体 233 个
- `info_zombie_spawn` × 86（僵尸刷新点）
- `light` × 61（点光源）
- `weapon_item_spawn` × 31
- `infodecal` × 13
- `weapon_rifle_spawn` × 5
- `info_survivor_position` × 4
- `prop_physics` × 3（物理道具）
- `info_landmark` × 3
- `info_survivor_rescue` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `trigger_once` × 3（一次性触发）
- `weapon_pain_pills_spawn` × 2（止痛药）
- 高频模型：
  - 1 × `models/props_industrial/construction_crane_leverhandle.mdl`
  - 1 × `models/props_fairgrounds/garbage_drinks_container_crushed.mdl`
  - 1 × `models/props_fairgrounds/arcadegame01.mdl`

### skyscraper_c3.bsp
- BSP 版本 21，实体 201 个
- `info_zombie_spawn` × 70（僵尸刷新点）
- `light` × 50（点光源）
- `weapon_item_spawn` × 28
- `infodecal` × 10
- `weapon_rifle_spawn` × 5
- `prop_physics` × 4（物理道具）
- `info_survivor_position` × 4
- `info_landmark` × 3
- `info_survivor_rescue` × 3
- `weapon_ammo_spawn` × 3（弹药）
- `trigger_once` × 3（一次性触发）
- `weapon_pain_pills_spawn` × 2（止痛药）
- 高频模型：
  - 1 × `models/props_industrial/construction_crane_leverhandle.mdl`
  - 1 × `models/props_fairgrounds/garbage_drinks_container_crushed.mdl`
  - 1 × `models/props_fairgrounds/garbage_hamburger_container.mdl`
  - 1 × `models/props_fairgrounds/arcadegame01.mdl`

## 三、lump 字节量明细（最大图 skyscraper_c1.bsp）

| lump | 名称 | 字节 | 计数 | 备注 |
|---|---|---|---|---|
| 8 | LIGHTING | 3,256,192 | - |  |
| 29 | PHYSICSDISP | 858,159 | - |  |
| 56 | DISPMULTIBLEND | 712,208 | - |  |
| 7 | FACES | 412,776 | 7371 |  |
| 27 | DISPINFO | 297,752 | - | 元素大小不整除，拒绝报数 |
| 13 | SURFEDGES | 231,168 | 57792 |  |
| 10 | LEAVES | 160,384 | 5012 |  |
| 5 | NODES | 160,160 | 5005 |  |
| 3 | VERTEX | 156,048 | - | 元素大小不整除，拒绝报数 |
| 12 | EDGES | 147,692 | 36923 |  |
| 55 | LEAFAMBVERTEXNORMALS | 140,336 | - |  |
| 19 | BRUSHSIDES | 126,600 | 15825 |  |
| 1 | PLANES | 90,280 | 4514 |  |
| 40 | LEAFAMBCLUSTERPORTALS | 87,102 | - |  |
| 31 | VERTEXNORMALINDICES | 73,180 | - |  |
| 0 | ENTITIES | 36,664 | - |  |
| 35 | LEAFAMBSP | 32,808 | - |  |
| 18 | LEAVEBSP | 30,744 | - |  |
| 39 | LEAFAMBVERTS | 29,088 | - |  |
| 16 | LEAVEBRUSH | 20,462 | - |  |