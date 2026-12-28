# R670 只读学习报告：city 三关补给贴地 / 道具避让 / NAV 可达性专项（R669 规则迁到 city 的差异、基线实测与核查清单）

- 日期：2026-12-28（R670 轮，学习线）
- 性质：**只读**（未执行 `guard.ps1`，未读写 `STATE.md` / `QUEUE.md` / 锁文件，未改仓库任何文件，未编译、未启动游戏、未生成 VMF/BSP/NAV）。分析脚本全部通过 stdin 内联执行、不落盘；只写了本报告与配套 `city_supplies_reachability_sources.json`（均放在 `D:\L4D2_Work\_r670_study\`，不在仓库内）。
- 对象：`city_c1/c2/c3`（`-Type highrise -Name city`，种子 2001/2002/3004）——**与 highrise 三关同生成器、同种子、同路线折线**，因此 R669 在 highrise 上验证过的规律对 city 直接成立，差异只在基线代次（city 的 VMF/BSP/NAV 仍是 R667 版，未吸收 R669 的贴地/避让修复）。
- 数据基线：`D:\L4D2_Work\_r667_work\out_r667\city\city_c{1,2,3}.{vmf,bsp,nav,gen.stats.json}`（R667 正式产物，世界几何与 R659 一致）。
- 约定：每个数字后标来源编号（见 §10）；**“实测事实”与“建议/阈值”分开写**；与 R669 报告重复的通用规则不重抄，只给引用。

---

## 0. 关键结论（先看这里）

1. **【实测】city 的补给在 R669 规则下全部能被正确抬到真实顶面**：R667 基线 56 个 `weapon_*` 实体里 54 个在 origin 上方 0.05~64u 内有刷体顶面（`ABOVE` 分支），2 个屋顶急救包（c1 `(-1760,640,900)`、c3 `(-1760,240,943)`）走 `BELOW` 分支（顶面 892 / 935）；新增 14 件/图 **42/42 都是 `ABOVE`**，落在车道 / 斑马线覆盖层 / 停车线贴片 / 人行道广场铺装带 / 塔基广场五类面上（§3.1）。
2. **【实测】city 路面是“多层平台”，`H+8` 旧口径必埋**：车道顶面 = `H+20`（c1 440 / c2 500 / c3 483）、斑马线覆盖层 `ground_crosswalk` 再 +6、停车线贴片 `street_overlay_parkingstripe` +5、路缘/人行道带 `ground_plaza_city(_b)` 比车道高 14~18u（实测 458/518/501）、塔基广场 `gz=H+40`（c3 503）。旧落点 `z=H+8` 埋深 12u（车道）~32u（c3 广场两件）~6u（覆盖层），与 R669 在 highrise 的结论同型（§3.1、§3.2）。
3. **【实测】city 基线的道具穿模很集中**：新增 42 件里**中心距 <45u 有 7 件（c1 2 / c2 4 / c3 1）**、**按半径扣减后间隙 <0（穿模）9 件（c1 4 / c2 4 / c3 1）**、间隙 <45u 19 件；典型：c2 站 4 弹药距 `wood_pallet_01` 中心 4.0u（间隙 −54u）、c2 站 2 自动霰弹枪距 `police_car_rural` 中心 88.1u（半径 145 → 间隙 −56.9u）、c3 站 3 止痛药距 `concretebags2` 中心 5.4u（间隙 −56.6u）。R669b 的 `prop_*` 圆盘避让（`urban_supplies.mjs` 99~150、526~541 行）正是对这批 (S-04)。
4. **【实测】city 车道半宽只有 137.8u，而候选偏移上限是 175u**：`R603_STREET_SPEC` 2×3.5m 车道 → 半宽 137.8u；路缘 13.8u → 人行道带 **[151.6, 309.1]u**（S-05）。R667 基线有 **10 件 `|offset|=175` 的落点（c1 4 / c2 3 / c3 3）落在人行道/广场铺装带**（面型 `ground_plaza_city*`），c3 站 2 两件 fallback 落 503 广场（§3.3）；R669 终版 highrise 同样大量出现 `±175/±165` 落点（S-06）。
5. **【实测·city 专属风险】5 点平整度 >4u 的新增件 c1 5 / c2 5 / c3 6（共 16/42）**：多数是 ±16u 四角落到路缘（18u 台阶）或覆盖层边沿（5~6u 台阶）。**枪类世界模型 `hull.x` 往枪口方向伸到 +27.15~+31.02u**（R669 报告 §4），±16u 检查还覆盖不住枪身——建议 R670 增补 H4 平整度审计（§5）。
6. **【实测】R667 基线城市 NAV 可达性预测（用 R667 的 .nav/.bsp 对“贴地后落点”做只读探测）**：c1 **19/19** 落在主分量；c2 **16/18**（2 件无同层 area：站 1 管雷 area 292 z=591.09 dz=91.09、站 2 自动霰弹枪 area 452 z=580.26 dz=80.26）；c3 **14/19**（起点 4 件最近只有顶面 area 118 z=667、dz≈178~184，距出生点各 80u 贴身；站 3 止痛药落在 **size=1 孤岛分量 2449**、dz=54.94）。这 8 件全都对应“落点埋进道具/车/墙边”→ 可达性审计能反向抓穿模（§4）。
7. **【实测】`city_c3` 出生房 NAV 地面缺口与 `highrise_c3` 是同一处**：两者同为 seed 3004，起点 4 件最近 area 都是 **118（z=667.03）**，与 R669 报告披露的 highrise c3 缺口完全一致（S-07）→ R671 的修复应一次覆盖两个包；R670 的可达性审计预期 c3 仍是 `spawn_adjacent_only=4`，不要把它误判为本轮回归（§4、§5-R2）。
8. **【实测】保留实体不在 R669 避让范围**：起点 3 枪 + 原关卡急救包只被 `snap` 改 z，不做道具避让。city 保留件中 c3 起点手枪距 `pickup_truck_78` 中心 104.6u、半径 145 → 间隙 −40.4u；c1/c3 屋顶急救包距 `furniturechair001a` 中心 31.2u（<45u）→ 这些会在 R669 的 `audit_prop_proximity`（只对新增件判 FAIL）里出现在 `near_any` 列表，属**披露项不是回归**（§3.4、§5-P1）。
9. **【推演·未执行生成器】R670 重建后预期变化**：c3 站 2 两件不再落到 `offset=0` 车道中线（`fbOffs` 已把 0 挪到末位，S-04），中线落点总数应从 R667 的 4/3/4 降到接近 R669 highrise 的 1 件/图；同时 10 件 ±175 人行道落点中撞道具的会被圆盘避让推走（§6.2）。

---

## 1. 取证方法（可复核）

| 编号 | 方法 | 输出/落点 |
|---|---|---|
| M1 | 只读解析 R667 city 三图 VMF 全部 `solid`（world + func_detail，与 `urban_supplies.mjs:152-250` 同口径的平面半空间判定）+ 全部 `entity` | 内存，不落盘 |
| M2 | 复刻 R669 的 `snap` 两步查询：`topSurfaceInRange(x,y,z+0.05,z+64)` → `topSurfaceInRange(x,y,z-128,z+0.05)`，记录顶面 z 与材质 | §3.1、§3.2 |
| M3 | 5 点平整度：中心 + (±16,0)/(0,±16) 在 `[snap_z−40, snap_z+40]` 内取最高顶面，记 `max−min` | §3.3 |
| M4 | 道具邻近：`prop_*` 实体（static/dynamic/physics/ragdoll）±180u 同高筛后算中心距与“中心距 − 模型占位半径”（半径表同 `urban_supplies.mjs:99-128`） | §3.4 |
| M5 | NAV 探测：调仓库 `tool/nav_parser.py` + `srctools.bsp.BSP`，用 R669 `audit_nav_reachability_r669.py` 的同一算法（area 插值 z、`|dz|≤32`、`dxy≤32`、四向无向连通分量、出生点分量、96u 贴身例外） | §4 |
| M6 | 读源码/参数：`coord2map.mjs` 街景剖面、`urban_supplies.mjs` R669 终版、`nav_parser`/R669 三个审计脚本 | §2、§5 |

> 互证：M1/M2 的判定与 R669 `audit_supply_surface_r669.py` 同算法（同一 `top_in_range` 逻辑）；M5 与 R669 `audit_nav_reachability_r669.py` 同算法，仅把 `MAPS/OUT` 换成 city 的 R667 目录。

---

## 2. 事实 A：city 与 highrise 同源 —— 但也意味着 city 继承了同样的多层路面

| 项 | 数值 | 来源 |
|---|---|---|
| 生成入口 | `build_type_campaign.ps1 -Type highrise -Name city`（city/highrise 同生成器类型） | S-08 |
| 种子 | city 2001/2002/3004；highrise 2001/2002/3004（c3 已核对同为 3004） | S-08、S-09 |
| 路线/站区间 | c1 `0.1357~0.8643`（4,788.3u）、c2 `0.1~0.9069`（6,979.1u）、c3 `0.1~0.9117`（7,361.0u）——与 R669 报告 §5.2 的 highrise 完全同值 | S-08、S-10 |
| 车道 | 2 车道 × 3.5m = 275.6u → **半宽 137.8u**；路缘 0.35m = 13.8u；人行道 4.0m = 157.5u → 铺装带 `[151.6, 309.1]u` | S-05（`coord2map.mjs:596-608`、`6231-6232`） |
| 路面顶 | `H + ROAD_LIFT(20)`（`coord2map.mjs:8267`） | S-05 |
| 路缘/人行道顶 | `zRoadTop + CURB_H(14)`，材质 `coord2map/ground_plaza_city(_b)`，且**进世界层**（切 leaf） | S-05（`coord2map.mjs:6372-6404`） |
| 路肩缓坡 | 人行道外沿外接 25° 楔形（`func_detail`，宽 64~240u）接地形；外沿之外是 20~50u 竖直崖（nav step 18u 跨不过） | S-05（`coord2map.mjs:6408-6425`） |
| 覆盖层 | 斑马线 `ground_crosswalk`（实测比车道高 6u）、停车线 `street_overlay_parkingstripe`（+5u） | §3.1 实测 |
| 塔基广场 | `gz = round(H(塔心)) + 40`（c1 460 / c2 520 / c3 503），中心预留 AABB ±1370 | S-10、R669 报告 §5.3 |
| 占位表 | 中心预留 AABB 覆盖大块街面 → `inBuilding(x,y,26)` 会把整块判占，这是 c3 站 2 fallback 的直接原因 | R667 报告 §2.3、R669 报告 §7 |

**含义（事实推演）**：city 与 highrise 的差别只在“哪一代产物”（city 停在 R667，没有 R669 的 `snap` 与 `prop_*` 避让），所以 R669 在 highrise 上得到的 56/56 贴地、42/42 避让、中线 10→3 这套数字，**在 city 上应当是可复现的对照组**，而不是新设计。

---

## 3. 事实 B：R667 city 基线的三类缺陷（只读实测）

### 3.1 贴地（R669 `snap` 规则下 city 的落面分布）

三图 `weapon_*` 实体数 19/18/19（新增 14 + 保留 5/4/5），R663 后 VMF 全量 `solid` 解析数 6,262/5,926/6,935，`prop_*` 实体 1,024/831/948（S-08、M1）。

| 图 | `ABOVE` 命中（+0.05..+64u 内有顶面） | `BELOW` 命中（−128..+0.05u） | 无面 |
|---|---:|---:|---:|
| city_c1 | 18/19 | 1（屋顶急救包，顶面 892，原 z=900） | 0 |
| city_c2 | 18/18 | 0 | 0 |
| city_c3 | 18/19 | 1（屋顶急救包，顶面 935，原 z=943） | 0 |

- 新增 14 件 **42/42 = `ABOVE`**（无一走 `BELOW`、无一 unresolved）。
- 贴地后 `z = surface_top − hull_min.z + 0.25`（`urban_supplies.mjs:282`）；示例：c1 车道 440 → 弹药 441.41 / 急救包 440.43 / 管雷 445.15；c1 人行道带 458 → 沙漠步枪 463.58；c3 广场 503 → 自动霰弹枪 505.54。
- 旧问题对照：R667 落点 `z=H+8`（c1 428 / c2 488 / c3 471）→ 埋深 12u（车道 440/500/483）、18u（斑马线 446/506/489）、13.6u（c3 坡段 484.6）、32u（c3 广场 503）。与 R669 报告 §6 的 highrise 埋深 12/13.6/32u 同型。

**新增 14 件 snap 落面材质分布（M2）**

| 图 | ground_asphalt_a | ground_crosswalk | parkingstripe | ground_plaza_city(_b) | blacktop_ext_01 | ground_curb |
|---|---:|---:|---:|---:|---:|---:|
| city_c1 | 4 | 3 | 2 | 4 | 1 | 0 |
| city_c2 | 0 | 2 | 0 | 3 | 6 | 3 |
| city_c3 | 2 | 4 | 1 | 6 | 1 | 0 |

（c2 的 3 件 `ground_curb` 是中线落点，顶面与路面同为 500，只是材质名不同；不改变高度判断。）

### 3.2 R667 基线 14 件逐件明细（M1~M4）

**city_c1**（H=420，车道 440）

| 站 | 物品 | offset | snap 顶面 | 面材质 | 平整度(5点) | 最近道具中心距 | 半径调整间隙 |
|---:|---|---:|---:|---|---:|---|---|
| 1 | ammo | +85 | 446 | crosswalk | 0.0 | 53.1 street_lamp01 | 31.1 |
| 1 | pipe_bomb | +127 | 446 | crosswalk | 12.0 | 52.9 shopping_cart001 | 12.9 |
| 2 | autoshotgun | −85 | 440 | asphalt | 0.0 | 51.5 orange_cone001 | 33.5 |
| 2 | ammo | −127 | 440 | asphalt | **18.0** | **4.5** newspaper_dispensers | **−41.5** |
| 3 | first_aid_kit | +85 | 440 | asphalt | 0.0 | 44.3 wood_pallet_debris_01 | **−13.7** |
| 3 | pain_pills | +127 | 440 | asphalt | **18.0** | 59.1 garbage_can002 | 23.1 |
| 4 | hunting_rifle | −175 | 458 | plaza_city(人行道带) | 0.0 | 271.2 pickup_truck_78 | 126.2 |
| 4 | ammo | 0（中线） | 445 | parkingstripe | 5.0 | 113.4 handrail04 | 65.4 |
| 5 | first_aid_kit | +175 | 458 | plaza_city | 0.0 | 136.5 cara_69sedan | **−8.5** |
| 5 | molotov | 0（中线） | 445 | parkingstripe | 5.0 | 138.3 cara_69sedan | **−6.7** |
| 6 | adrenaline | −175 | 458 | plaza_city_b | 0.0 | 232.4 pickup_truck_2004 | 87.4 |
| 6 | pipe_bomb | 0（中线） | 440 | blacktop_ext_01 | 0.0 | 156.8 booth02 | 72.8 |
| 7 | rifle_desert | +175 | 458 | plaza_city_b | 0.0 | 216.4 police_car_rural | 71.4 |
| 7 | ammo | 0（中线） | 446 | crosswalk | 0.0 | 378.2 police_car_rural | 233.2 |

**city_c2**（H=480，车道 500）

| 站 | 物品 | offset | snap 顶面 | 面材质 | 平整度 | 最近道具中心距 | 间隙 |
|---:|---|---:|---:|---|---:|---|---|
| 1 | ammo | +85 | 500 | blacktop_ext_01 | 0.0 | 47.2 garbage_can002 | 11.2 |
| 1 | pipe_bomb | +127 | 500 | blacktop_ext_01 | **18.0** | **21.9** concretebags2 | **−40.1** |
| 2 | autoshotgun | −85 | 500 | blacktop_ext_01 | 0.0 | 88.1 police_car_rural | **−56.9** |
| 2 | ammo | −127 | 500 | blacktop_ext_01 | **18.0** | 70.2 shopping_cart001 | 30.2 |
| 3 | first_aid_kit | +85 | 500 | blacktop_ext_01 | 0.0 | **44.4** orange_cone001 | 26.4 |
| 3 | pain_pills | +127 | 500 | blacktop_ext_01 | **18.0** | **24.2** garbage_can002 | **−11.8** |
| 4 | hunting_rifle | −85 | 506 | crosswalk | 6.0 | 149.8 pickup_truck_78 | 4.8 |
| 4 | ammo | +127 | 506 | crosswalk | 12.0 | **4.0** wood_pallet_01 | **−54.0** |
| 5 | first_aid_kit | +175 | 518 | plaza_city(人行道带) | 0.0 | 214.4 wood_pallet_debris_01 | 156.4 |
| 5 | molotov | 0（中线） | 500 | ground_curb | 0.0 | 388.5 wood_pallet_debris_01 | 330.5 |
| 6 | adrenaline | −175 | 518 | plaza_city | 0.0 | 246.5 static_crate_40 | 214.5 |
| 6 | pipe_bomb | 0（中线） | 500 | ground_curb | 0.0 | 363.7 taxi_city | 218.7 |
| 7 | rifle_desert | +175 | 518 | plaza_city_b | 0.0 | 272.6 police_car_rural | 127.6 |
| 7 | ammo | 0（中线） | 500 | ground_curb | 0.0 | 413.0 police_car_rural | 268.0 |

**city_c3**（H=463，车道 483，坡段 484.6，塔基广场 503）

| 站 | 物品 | offset | snap 顶面 | 面材质 | 平整度 | 最近道具中心距 | 间隙 |
|---:|---|---:|---:|---|---:|---|---|
| 1 | ammo | +85 | 484.6 | plaza_city(坡段) | 5.4 | 284.5 taxi_city | 139.5 |
| 1 | pipe_bomb | +127 | 489 | crosswalk | 12.0 | 82.8 street_lamp01 | 60.8 |
| 2 | autoshotgun | 0（fallback） | 503 | plaza_city(塔基广场) | 0.0 | 297.5 tire001 | 271.5 |
| 2 | ammo | +120（fallback） | 503 | plaza_city | 0.0 | 380.8 mall_big_plant01 | 318.8 |
| 3 | first_aid_kit | +85 | 483 | blacktop_ext_01 | 6.0 | 64.0 wood_pallet_debris_01 | 6.0 |
| 3 | pain_pills | +127 | 489 | crosswalk | 12.0 | **5.4** concretebags2 | **−56.6** |
| 4 | hunting_rifle | −85 | 489 | crosswalk | 0.0 | 49.4 garbage_can002 | 13.4 |
| 4 | ammo | −127 | 483 | asphalt | 0.0 | 136.9 garbage_can002 | 100.9 |
| 5 | first_aid_kit | +175 | 501 | plaza_city(人行道带) | 0.0 | 192.8 cara_95sedan_wrecked | 47.8 |
| 5 | molotov | 0（中线） | 489 | crosswalk | 0.0 | 365.2 cara_95sedan_wrecked | 220.2 |
| 6 | adrenaline | −175 | 501 | plaza_city | 0.0 | 225.8 wood_pallet_01 | 167.8 |
| 6 | pipe_bomb | 0（中线） | 488 | parkingstripe | 5.0 | 371.4 taxi_city | 226.4 |
| 7 | rifle_desert | +175 | 501 | plaza_city_b | 0.0 | 279.6 police_car_rural | 134.6 |
| 7 | ammo | 0（中线） | 483 | asphalt | 5.0 | 417.6 police_car_rural | 272.6 |

### 3.3 三类缺陷汇总（M3/M4）

| 指标（新增 14 件/图） | city_c1 | city_c2 | city_c3 | 合计/42 | 说明 |
|---|---:|---:|---:|---:|---|
| 中心距 <45u（R669 审计口径） | 2 | 4 | 1 | **7** | 会触发 `near_prop_lt_45` |
| 半径调整间隙 <0（穿模） | 4 | 4 | 1 | **9** | 圆盘避让必须解除 |
| 半径调整间隙 <45u | 8 | 8 | 3 | **19** | 宽松参考 |
| 5 点平整度 >4u | 5 | 5 | 6 | **16** | 越路缘 18u / 越覆盖层边沿 5~6u / 坡段 5.4u |
| `|offset|=175` 落人行道/广场铺装带 | 4 | 3 | 3 | **10** | 已越过车道边线 137.8u |
| 中线（offset=0） | 4 | 3 | 3 | **10** | 其中 c3 站 2 自动霰弹枪为 fallback |
| fallback | 0 | 0 | 2 | **2** | c3 站 2（广场 503） |

**5 点平整度口径（建议）**：中心 + 四角 `(±16,0)/(0,±16)`，各点在 `[snap_z−40, snap_z+40]` 内取最高顶面，`max−min ≤ 4u`。跑出 18u 的多数是 ±16 角越到 18u 路缘台阶（例：offset 127 + 16 = 143 > 车道边线 137.8），跑出 5~6u 的是覆盖层边沿（斑马线 +6、停车线 +5）。**枪类 `hull.x` 到 +27.15~+31.02u**（R669 §4），16u 覆盖不到枪口一端 → 建议对 3 把 T2 枪额外检查枪向 ±31u 两点，或直接把落点约束到“离路缘/覆盖层边 ≥32u”。

### 3.4 保留实体（起点 3 枪 + 原急救包，只吃 snap，不吃避让）

| 图 | 保留件 | 坐标 (x,y,z) | 最近道具中心距（半径） | 间隙 | 备注 |
|---|---|---|---:|---:|---|
| c1 | pistol_spawn | (-1133.9,-576.6,428) | 80.7（garbage_can002 r36） | 44.7 | |
| c1 | first_aid_kit（屋顶） | (-1760,640,900) | **31.2**（furniturechair001a r30） | 1.2 | 走 `BELOW`，snap 后 z=892.43 |
| c2 | first_aid_kit（起点） | (-852.2,-1474.5,488) | 72.6（garbage_can002 r36） | 36.6 | |
| c3 | pumpshotgun_spawn | (-1006.9,-1508.8,471) | 72.0（garbage_can002 r36） | 36.0 | |
| c3 | pistol_spawn | (-1086.9,-1588.8,471) | 104.6（pickup_truck_78 r145） | **−40.4** | 基线与皮卡重叠 |
| c3 | first_aid_kit（屋顶） | (-1760,240,943) | **31.2**（furniturechair001a r30） | 1.2 | 走 `BELOW`，snap 后 z=935.43 |

→ 结论：R669 的 `audit_prop_proximity_r669.py` 只把 `is_added=True` 的 <45u 记 FAIL、其余记 `near_any`（S-11）。city R670 的 `near_any` 预期至少含 c1/c3 两个屋顶急救包（31.2u）；c3 起点手枪与皮卡的 −40.4u 间隙属 R667 既有布局，只能披露，不能算 R670 回归。

---

## 4. 事实 C：R667 city 基线 NAV 可达性预测（M5，R669 同一算法）

三图 NAV 现状（R667，S-08）：areas 6,578 / 8,778 / 6,940；comps 86 / 77 / 83；main_share 96.66% / 97.61% / 97.29%；`issues/dangling/header=0`。
起点：c1 `(-1133.9,-496.6)` → area 332（comp 0，主分量 6,358）；c2 `(-852.2,-1554.5)` → area 495（comp 0，主分量 8,568）；c3 `(-1086.9,-1508.8)` → 最近 area **118 z=667**（主分量 6,752，但高出地面 172u）。

| 图 | 补给总数 | 主分量可达 | 出生点贴身例外 | 异常 | 异常项（贴地后 surface_z → 命中 area） |
|---|---:|---:|---:|---:|---|
| city_c1 | 19 | **19** | 0 | 0 | — |
| city_c2 | 18 | **16** | 0 | 2 | 站 1 管雷 (-49.8,-792.3,500) → area 292 z=591.09（dz 91.09）；站 2 自动霰弹枪 (656.9,-526.2,500) → area 452 z=580.26（dz 80.26） |
| city_c3 | 19 | 14 | **4** | 1 | 起点 4 件（smg/pumpshotgun/pistol/medkit，各距出生点 80u）→ area 118 z=667.03（dz 178~184）；站 3 止痛药 (426.9,1023.2,489) → area 2450 dz=54.94、**comp 2449 size=1 孤岛** |

**判读（事实 + 推演）**
- c2 两件与 c3 那一件的共同点：**落点在 R667 基线里都埋进了道具**（管雷距 concretebags2 间隙 −40.1u；霰弹枪距警车 −56.9u；止痛药距 concretebags2 −56.6u）→ NAV 在道具脚下没有采样出同层 area（要么头顶层 area、要么孤立小片）。R669b 圆盘避让后这些落点会移到空位，预计异常消失；**但这条“NAV 异常 = 穿模信号”的反向关系值得保留为审计经验**。
- c3 起点 4 件与 highrise_c3 是同一个出生房（seed 3004、area 118 z=667，S-07）。R669 用“出生点 96u 内贴身可达”作例外并打 `nav_gap_start_room` 标记 → **city R670 若跑同一脚本，预期 c3 也是 `spawn_adjacent_only_count=4`、`nav_gap_start_room` 4 件，all_pass 仍可为 true**；同时这 4 件应在 R671 里随出生房 NAV 一起修掉。
- c1 全过说明 city 主路线沿线的落点与 NAV 主分量对齐良好（除覆盖层 parkingstripe 那两件 dz=−4.97 —— area 高度比覆盖层面低 5u，仍在 ±32u 容差内，属合法）。

---

## 5. 可复用的 city 补贴核查清单（映射 R670 队列验收判据）

> 每条给“判据 + 阈值 + 依据”；编号可直接给审计脚本用。**建议值**不是现有代码已有检查。

### A. 生成物一致性
- **A1 世界前缀不变**：与 R667/R659 基线逐字节比对 VMF 的 world 段与实体段之外内容；R667 已证实 3/3 一致（S-08）。
- **A2 数量**：VMF/BSP 实查 `weapon_*` 19/18/19（新增 14 + 保留 5/4/5）；旧随机类 `weapon_item_spawn/weapon_rifle_spawn/weapon_ammo_spawn/weapon_pain_pills_spawn` 残留 0；`spawnflags=2` 11 件/图。
- **A3 只许 origin/新增实体变化**：与 R667 差值只应出现在补给 origin.z（全部 19/18/19 件被 snap 判定 adjusted，unchanged=0，S-09）、新增 14 件及其 XY 位移。

### H. 高度 / 贴地 / 摆姿
- **H1 贴地误差**：`|z − (surface_top − hull_min.z)| ≤ 0.75u`，且边界条件 `0.05 ≤ z + hull_min.z − surface_top ≤ 3.0u`（= R669 `audit_supply_surface_r669.py` 的 `on_surface` 口径，S-12）。
- **H2 不得埋没**：`buried = topSurfaceInRange(x,y,z+0.05,z+64) 非空` 必须 **0 件**（R669 高阈值；city 预期 0）。
- **H3 不得悬空**：不得再出现 `z − surface > 3u`（R667 基线屋顶急救包 900−892=8u 属此类，snap 后 892.43）。
- **H4 5 点平整度（新增建议）**：中心 + `(±16,0)/(0,±16)` 顶面高差 ≤4u；3 把 T2 枪追加“枪口方向 +31u / 枪尾 −9u”两点（`hull.x` 见 R669 §4）。R667 基线不达标 16/42 → R670 至少应降到“只剩覆盖层边沿 5~6u 以内”的量级，并在报告里逐件列出。
- **H5 面型白名单**：snap 顶面材质必须属于 `ground_asphalt_a / ground_crosswalk / street_overlay_parkingstripe / ground_plaza_city / ground_plaza_city_b / blacktop_ext_01 / ground_curb`（7 类，R667 实测全集）；出现屋顶/雨棚/楼梯/缓坡材质即报警——防 `snap` 的 `ABOVE` 窗口（+0.05..+64u）抓到头顶构件（本基线 42/42 未出现）。
- **H6 人行道带披露**：落点 `|offset| ∈ (137.8, 309.1]` 记 `sideband=True` 单独列出（R667 基线 10 件），不判失败但要确认 5 点平整 + NAV 同层。

### P. 道具避让
- **P1 新增件**：中心距 ≥45u（R669 `audit_prop_proximity` 阈值，S-11）——**建议再加严**：按 `PROP_RADIUS_RULES` 扣半径后间隙 ≥0（R667 基线 9 件穿模 0 容忍）。
- **P2 保留件**：单列 `near_any`，不判 FAIL（预期 c1/c3 屋顶急救包 31.2u）。
- **P3 同层筛选口径**：`|prop.z − (H(x,y)+8)| ≤ 180u`（`urban_supplies.mjs:536`），city 的人行道道具 z 比 `H+8` 高 30~40u，在窗口内，不要改窄。
- **P4 候选诊断**：`prop_avoidance.reject_candidates` 与 `missing_count=0` 必须写入 stats（R669 highrise 三图 149/283/69，S-09）。

### D. 分布节奏
- **D1 聚集**：512u 窗口最大补给数 ≤6（R667 基线 5/4/4，S-08）。
- **D2 出生区占比**：出生点 600u 内占比 ≤0.25（R667 基线 4/19、4/18、4/19 = 0.2105/0.2222/0.2105）。
- **D3 中线**：`offset=0` 件数作为审计列；R669 highrise 终版 1 件/图，R667 city 4/3/4 → 目标 ≤1~2 件/图且不得落在 c2 警示区（c3 站 2 旧 fallback 应消失）。
- **D4 fallback 清单**：记录件数/站号/原因；预期 c3 站 2 仍 `fallback=True`（中心预留 AABB ±1370 仍在），但偏移应从 `0/120` 变为非 0。
- **D5 站点间距**：c2 的 H 形切口导致示意线间距 286.1u / 1857.1u（S-08 §2.3），本轮不改路线，继续披露。

### R. NAV 可达性（用 R669 脚本改 city 路径即可）
- **R1 数量**：三图补给 19/18/19 全部进 `surface_snap.items` 被探测（脚本读 `gen.stats.json`）。
- **R2 判据**：`on_nav`（`dxy ≤32u` 且 `|dz| ≤32u`）且 `comp ∈ 出生点分量集合`（city 三图起点分量都是 0=主分量，占 96.66%/97.61%/97.29%——**必须查分量，不能只查“落在某个 area 上”**，因为主分量外仍有约 190~220 个 area，S-08）。
- **R3 允许例外只有出生点贴身**：`dxy ≤96u` 且 `|dz| ≤32u` → 记 `nav_gap_start_room=True`；预期 c3 4 件（R671 挂账）。
- **R4 异常模式**：出现 `dz >32` 或 `comp size=1` → 先回查是否压道具/压错层（本报告 §4 的三例全是穿模引起）。

---

## 6. 观察与设计学习（不限于 R670，可复用到后续 city 精修）

### 6.1 城市路面的“五层堆叠”是补给系统的根问题
车道（H+20）→ 路缘（+14u）→ 人行道铺装（H+38）→ 塔基广场（H+40）→ 路肩缓坡（25° 楔形接回地形），外加斑马线（+6）与停车线（+5）两类覆盖层。任何“`H + 常量`”的落点在城市都不成立：`H+8` 埋 12~32u，`H+20` 会在人行道/广场点悬空 18~20u。**正确口径只有一条**：先取真实顶面（`world + func_detail` 半空间求交），再按模型 `hull_min.z` 反推 origin——这正是 R669 落地的 `snapUrbanSupplyEntities`（`urban_supplies.mjs:258-314`）。后续新主题（island/wheat 的 `outdoor_supplies.mjs`、metro 的 `metro.mjs`）若还有按 `H+常量` 布点的代码，都应视为同类隐患。

### 6.2 偏移上限 vs 车道半宽：一个可量化的错配
- 落点候选偏移 `offBase = min(175, pref + itemIdx*42)`，`pref = clamp(roadHalf*0.42, 85, 190)`，`offs` 含 175/165/120/72/45/0（`urban_supplies.mjs:369-375`）。
- city 车道半宽 137.8u → `offset ∈ (137.8, 175]` 的候选**必然越到路缘/人行道**；再叠加 `tooClose(120)` 与 175 的间距，造成 R667 三图 10 件落在人行道带，并顺带把 5 点平整度顶到 18u。
- 两条可选路（只建议，未改代码）：
  - **方案 A（收紧）**：城市车道 `offBase` 上限取 `min(130, ...)`，并把枪类按 `hull.x` 前伸 31u 再留 8u 余量 → `|offset| ≤ 98u` 可保证整枪在车道内；代价是站点两侧空间变窄、避让更容易走到中线/网格兜底。
  - **方案 B（接受人行道）**：允许人行道落点，但 H4 平整度（含枪向 ±31u）与 R2 NAV 都必须过，且 `sideband` 列入报告披露。
- 从 R669 highrise 终版结果看（大量 ±175 落点、56/56 贴地、56/56 可达），**方案 B 已被实际验证可用**；若将来要减少“补给摆到人行道”的观感，再考虑方案 A。

### 6.3 NAV 与道具的耦合：可达性审计其实是“穿模探测器”
R667 基线里 3 个 NAV 异常点（c2 管雷/霰弹枪、c3 止痛药）全部与“落点埋进道具”一一对应；原因是道具占据位置后 nav 生成在该 XY 没有同层可走 area（只剩头顶层或孤立 1 格）。所以：
- 如果 R670 的 `nav_reachability` 出现 `dz>32` 或 `comp size=1`，**先怀疑道具没避让干净 / snap 抓错层**，而不是先怀疑 NAV 生成。
- 反之，道具避让后 `near_prop` 与 `nav_reachable` 应同步转好，这两组数字可互相签名。

### 6.4 同种子地图共享出生房缺口
`city_c3` 与 `highrise_c3` 同为 seed 3004 → 出生房地面 NAV 同样缺失（area 118 只有 z=667 顶面）。**修一次出生房（R671）两个包都受益**；R670 不要把 `spawn_adjacent_only=4` 当回归，也不要为它临时改 `urban_supplies.mjs` 的逃逸逻辑。

### 6.5 “保留实体”是避让规则的盲区
`KEEP_SUPPLY_CLASSES`（smg/pumpshotgun/pistol/first_aid_kit）只进 `existingPts` 做间距排斥、再整体吃 `snap`，**不做位置/道具避让**。城市起点房的旧布局本身就有重叠（c3 手枪与皮卡间隙 −40.4u、屋顶急救包与椅子 31.2u）。若后续想彻底消除穿模，要么在模块里给保留件加“±N u 微调找空位”，要么把这条写进文档明确豁免——两种都要在队列里单列裁定，不要混在补给重建轮里悄悄改。

### 6.6 中线落点的“末选”规则
R669b 把 `offset=0` 从 `fbOffs` 首位挪到末位（`urban_supplies.mjs:411`），highrise 中线落点从 10 降到 3（1/图）。city 重建后应复现同一效果；中线件本身 `SOLID_NONE` 不挡路（R669 §3），剩余问题只是观感。

---

## 7. 给 R670 的执行顺序建议（只建议，未动手）

1. 用当前 `tool/lib/urban_supplies.mjs`（R669 终版，commit `f50328b`）重生成 city 三图到独立目录（如 `_r670_work/out_r670/city`）。
2. 立刻跑 4 个静态审计：① 世界前缀/实体差量（对 R667 基线）② `audit_supply_surface`（改 city 路径）③ 道具邻近（新增件阈值 45u + 半径间隙 ≥0）④ 本报告 §5 的 H4/H5/sideband 附加项。
3. 通过后再编译 → cubemap 烘焙 → `nav_generate`（注意 R668 修复后的 DPI-aware 窗口断言 `WINDOW_CLIENT=1280x720`）→ NAV 完整性与可达性（改 city 路径；预期 c3 有 `nav_gap_start_room=4`）。
4. 打包、VPK 审计、console 三图复测 + 抓图目检、更新 `final_packages`、报告/统计/隐私复扫/本地提交 + push。
5. 对比表至少包含：R667→R670 的 buried（56→0）、新增件中心距<45（7→0）、间隙<0（9→0）、中线（4/3/4→?）、fallback（0/0/2→?）、NAV 不可达（0/2/5→?）、平整度>4u（16/42→?）。

---

## 8. 不确定项（按“不瞎猜”原则单列）

1. **平整度是我提的“建议口径”（H4），R669 没有这条检查**；5 点取 `[snap_z−40, +40]` 最高顶面可能把邻近更高层算进来（例如 ±16 角落到人行道带），数值是“最大高差”而不是模型真实穿模量；要用 BSP 实测或引擎内目检复核。
2. **NAV 预测用 R667 的 .nav/.bsp 对“R669 贴地后落点”做探测**；`nav_generate` 在 R670 会重跑，area id/分量可能与 R667 有小差（拓扑应一致：补给是点实体不改拓扑），届时以 R670 自己的 .nav 为准。
3. **R669b 的避让对 props 用圆盘半径近似**（`PROP_RADIUS_RULES`），我的 M4 用同一张表；真实碰撞盒因模型朝向不同会有偏差，最终仍以实际摆位目检/走图为准。
4. **R670 的具体落点（中线/fallback 数字）是推演**：我只读分析了 R667 产物与 R669 代码，没有执行生成器，最终数字以主代理 R670 实跑结果为准。
5. c3 `ground_plaza_city` 出现在 offset=85 处（顶面 484.6）说明该站落在坡段/带高差的人行道边缘，我按材质归类为“铺装带”但没有核对其 5 点是否真在坡上（平整度 5.4u 已超标 → 需 R670 实算确认）。
6. c2 中线 3 件落面材质是 `ground_curb` 但顶面高度=路面 500，材质与高度不冲突；是否属“封面/路缘盖板”未深究。

---

## 9. 给后续轮次的候选（不建项，仅供参考）

- 保留补给（起点 3 枪各图 + 屋顶急救包）微调或豁免口径裁定（§6.5）。
- city 中线/人行道落点观感治理（§6.2 方案 A vs B）。
- `city_c3` + `highrise_c3` 出生房 NAV 缺口（R671，已有队列项）。
- 5 点平整度 + 枪向检查并入 `audit_supply_surface` 脚本，成为城市类统一门禁（§5-H4）。

---

## 10. 来源清单（S-01…S-12）

| 编号 | 路径 / 位置 | 用途 |
|---|---|---|
| S-04 | `D:\L4D2_Work\repo\tool\lib\urban_supplies.mjs`（R669 终版，commit `f50328b`） | 7 站表、`findSpot` 四层、`offs/offBase/pref`（369-375）、`fbOffs`（411）、`PROP_RADIUS_RULES`（99-128）、`propAwareOccFree`（526-541）、`snapUrbanSupplyEntities`（258-314）、`topSurfaceInRange`（236-250） |
| S-05 | `D:\L4D2_Work\repo\tool\coord2map.mjs` | `R603_STREET_SPEC`（596-608）、`RW/CURB_W/PAVE_W`（6231-6232）、`zRoadTop+CURB_H` 人行道顶（6372-6404）、路肩缓坡（6408-6425）、`ROAD_LIFT=20`（8267）、填基 gz=H+40 与中心预留 AABB（9166、9317-9322） |
| S-06 | R669 终版 highrise stats：`D:\L4D2_Work\_r669_work\out_r669\highrise\highrise_c{1,2,3}.gen.stats.json` | 对照台：adjusted 19/18/19、unchanged 0、unresolved 0、`prop_avoidance` 149/283/69、站点 offset 分布、`prop_indexed` 1024/831/948 |
| S-07 | `D:\L4D2_Work\repo\reports\r669_study_highrise_reachability.md` §5.1、§7 | highrise c3 出生房 area 118 z=667 的原始披露；9 类补给 MDL hull（§4，`hull.x` +27.15~+31.02） |
| S-08 | `D:\L4D2_Work\repo\reports\r667_city_supplies.md` + `r667_city_supplies_stats.json` + `_r667_work\logs\{urban_supply_audit_r667_formal_vmf,nav_audit_r667,extra_metrics_r667}.json` | R667 city 基线：19/18/19、area/comps/main_share、cluster512 5/4/4、spawn600、fallback 2、中线 4/3/4、c2 绕行 286.1/1857.1u |
| S-09 | `D:\L4D2_Work\_r667_work\out_r667\city\city_c{1,2,3}.{vmf,bsp,nav,gen.stats.json,json}` | 本报告全部只读探测的数据源（世界/实体/顶面/道具/NAV/起点/塔心/路线） |
| S-10 | `D:\L4D2_Work\repo\tool\lib\city_tower.mjs`（经 R669 报告 §5.1-5.3 转引） | 塔楼层/电梯停靠/洞口；本报告只用到 gz=H+40 与门槛 |
| S-11 | `D:\L4D2_Work\_r669_work\audit_prop_proximity_r669.py`；`audit_supply_surface_r669.py`；`audit_nav_reachability_r669.py` | R669 三个审计脚本的口径（45u/`is_added`、`on_surface` 0.75/3.0u、32u/32u/96u/分量） |
| S-12 | 本报告 M1~M5 只读探测（内联 Python，未落盘；参数：VMF `solid` 半空间 tol=1.0u、NAV `NEAR_XY=32`、`Z_TOL=32`、`SPAWN_NEAR=96`） | §3、§4 全部实测数字 |

---

## 11. 信心指数

**8.5/10**

- 高置信：city 基线的顶面/埋深/面型/平整度/道具距离（复刻 R669 同算法、与 R669 highrise 数据同型）、R667 基线 NAV 可达性（用仓库 `nav_parser` + `srctools` 与 R669 同算法）、街景剖面参数与 offset 越界（源码行号 + 实测一致）。
- 扣分项：H4 平整度是我提出的口径未在引擎里实检；R670 重建后的落点（中线/fallback 数字）属推演；NAV 以 R667 的 .nav 为基线，R670 重跑后 area id 可能微变。