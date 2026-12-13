# r517 CHECKPOINT 方案 s2：func_nav_attribute_region 扩到整间 设计说明

> 本批为离线设计 + VMF/几何层改动 + vbsp 编译，**未上机、未起游戏**。
> 引擎实测证据待上机验证，本报告不预填任何覆盖率数字。

## 1. 目标

现有 4 个 `func_nav_attribute_region` 只覆盖极薄一盒（400×400×24，z 1276~1300），与地面 NAV 区几乎不重叠。
本方案按安全室实际房间几何包围盒，把 region brush 扩到**整间**（楼板到天花板），
保留 spawnflags 2048（CHECKPOINT）+ 8192（NO_MOBS）。

## 2. 现状证据（已实测）

- 载体 VMF 内 `func_nav_attribute_region`=4：每间房 2 个（`attr_checkpoint_room`=2048、`attr_nomobs_room`=8192）。
- 现有 region AABB 为 400×400×24（z 仅 1276~1300），覆盖率口径 0.0084%（下限 0.1%）。
- 官方实体表 `r517_official_checkpoint_entities.csv`：21/23 图含 `func_nav_attribute_region`，
  官方体积按整个安全室房间给，而非薄盒。

## 3. 引擎路径与源码行号依据

源码：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\terrornav.cpp`

- `6066-6095` `CFuncNavAttributeRegion::Spawn`：`6072` 有模型走 brush，`6077-6080` 无模型走 point（本方案用 brush）。
- `6099` `InputApplyNavAttributes`：
  - `6104` `regionExtent.Init(this)` 取实体包围盒；
  - `6111-6116` 遍历全部区，`areaExtent.hi.z += 1.0f` 加接地 fudge；
  - `6117` `if (regionExtent.IsOverlapping(areaExtent))` 第一层 AABB 重叠判定；
  - `6122` `enginetrace->ClipRayToEntity(ray, MASK_ALL, this, &tr)` 射线穿实体；
  - `6124` `if (tr.startsolid)` 第二次实体碰撞确认；
  - `6126` `area->SetSpawnAttributes(area->GetSpawnAttributes() | m_spawnflags)`（**OR 叠加**，保留原有位）。

> 注意：此路径**不使用** `ForAllAreasOverlappingExtent`（见 `6109` 注释），而是逐区手动遍历 +
> `6117` AABB + `6124` startsolid 双重确认。

## 4. 为什么薄盒不命中、整间如何命中

薄盒 z 仅 1276~1300（24 高），而地面 NAV 区 extent 从地面向上延伸：

- `6117` AABB 上薄盒与多数区 extent 不交叠；少数交叠者又在 `6124` 因盒不包住地面而 startsolid 失败，
  故 `6126` 不执行。

扩到整间后：

- `6104` 取到整间 AABB；
- `6117` 房内全部地面区 extent 与整间盒三轴交叠；
- `6122-6124` 射线从区中心向盒内探测，`tr.startsolid` 成立；
- `6126` 把 `m_spawnflags`（2048/8192）OR 进区的 spawn_attr。

## 5. 安全室几何实测（VMF 世界笔刷并集 AABB，z 带 1240~1490 排除楼下）

测量脚本：`D:\L4D2_Work\_r517\cp_try\_rooms_measure.py`；结果落 `cp_try\rooms.json`。

### 逐房间包围盒实测表

| 房间 | 现有 region 尺寸(x,y,z) | 安全室几何并集尺寸(x,y,z) | 改后 region 尺寸(x,y,z) | 与几何差 |
|---|---|---|---|---|
| room_A_east | 400 × 400 × 24 | 400 × 400 × 232 | 400 × 400 × 232 | 0 / 0 / 0 |
| room_B_west | 400 × 400 × 24 | 400 × 400 × 232 | 400 × 400 × 232 | 0 / 0 / 0 |

### 房间 AABB 坐标

| 房间 | 几何 lo | 几何 hi | 楼板 bbox (lo→hi) |
|---|---|---|---|
| room_A_east | (2125.17, -738.71, 1252.0) | (2525.17, -338.71, 1484.0) | (2125.17,-738.71,1252.0)→(2525.17,-338.71,1300.0) |
| room_B_west | (-2778.75, -764.14, 1252.0) | (-2378.75, -364.14, 1484.0) | (-2778.75,-764.14,1252.0)→(-2378.75,-364.14,1300.0) |

说明：
- 几何并集 = 楼板（400×400×48）+ 三面墙 + 顶板（z 1468~1484）的并集，净空 400×400×232。
- 现有 region 与几何在 x/y  footprint 上已一致，唯一缺口是 z：24 → 232。
- 实测房间数：**2 间**；footprint 范围 400×400，层高向 232（楼板 1252 到顶板 1484）。

## 6. 本批改动与产物

- 不改原载体 VMF；脚本只读载体、写出 s2 变体。
- 构建脚本：`D:\L4D2_Work\_r517\cp_try\s2\build_s2.py`（中文注释）。
- 产物 VMF：`D:\L4D2_Work\_r517\cp_try\s2\r517_cp_s2.vmf`（3,452,574 B）。
- 回读校验：4 个 region 均在，spawnflags 保持 2048/8192，新盒=400×400×232（脚本断言通过）。
- 实测表机读版：`cp_try\s2\s2_measure_table.json`。

### vbsp 编译

- 命令：`vbsp.exe -game <left4dead2> r517_cp_s2.vmf`（仅 vbsp，不起游戏）。
- **VBSP_RC = 0**；产物 BSP `r517_cp_s2.bsp`（3,988,244 B）。
- 日志 `s2_vbsp.log`：Warning=1（`Fell out of small block heap!`，良性），Error/Fatal=0。

## 7. 风险与待上机证据

- **风险1**：`6124` `tr.startsolid` 要求射线起点在实体内部；整间盒若未包住地面 NAV 区中心仍可能漏，
  需上机逐区核对。
- **风险2**：8192（NO_MOBS）是否按需叠加，本批按保留处理，具体尸潮影响待上机观察。
- **待上机证据**：进图后统计房内被打 2048/8192 的区数与覆盖率，本批不预填。
- 本批**未上机**，不构成通过结论。
