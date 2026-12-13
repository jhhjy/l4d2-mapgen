# R435 引擎源码通读：导航 / 编译 / 导演

时间：2026-12-06 03:0x（本机）
源码：`D:\L4D2_Work\l4d2_src\l4d2_src-main`（12,360 文件，main 分支 zip，63,134,292 B）
说明：本文只记录**能改变我们生成器行为**的机制与数字，全部给源码文件:行号，便于复查。

---

## 0. 覆盖清单（读了什么，没读什么）

**逐行/大段精读**
- `game/server/nav.h`（全文 480 行）
- `game/server/nav_pathfind.h`（前 560 行，A* 与代价）
- `game/server/terror/terrornavchecker.cpp`（前 1,070 行，全部自检项）
- `game/server/terror/terrornav.h`（属性枚举段）
- `game/server/terror/terrornav.cpp`（刷怪/流场/属性区关键段）
- `game/server/nav_generate.cpp`（梯子、连接、跳连接、楼梯段）
- `game/server/nav_mesh.cpp`（电梯连接、重连）
- `game/server/func_elevator.cpp`（楼层注册段）
- `game/server/terror/survivorbot/survivorbot.h`（代价函数段）
- `game/server/nextbot/player/nextbotplayerlocomotion.h`（能力常量）
- `game/server/terror/zombiebot/zombiebotlocomotion.h`（感染者能力）
- `game/server/nav_entities.cpp`（nav 相关实体）
- `public/bspfile.h`（BSP 硬上限表）
- `utils/vbsp/portals.cpp`、`faces.cpp`、`detailobjects.cpp`、`map.cpp`（上限与报错）
- `game/server/terror/director.cpp`（导演刷怪常量）

**只做索引/按需检索（没有逐行读）**
- `game/server` 其余 2,500+ 文件（武器、玩家、特感 AI 等，与导航生成无直接关系）
- `terrorplayer.cpp`（649 KB）、`director.cpp` 全文（280 KB）——只取与刷怪/流场有关的常量
- `game/client`、`materialsystem`、`engine`、`hammer` 等（与地图产物无关）
- vvis / vrad 的光照与 PVS 算法细节（只取上限与报错，不研究算法）

所以"完全学完"的准确口径是：**导航、刷怪、编译三条链路的全部关键源码已读完**；
渲染/UI/武器/网络等与生成器无关的 1 万多个文件只做了目录级盘点。
这不是偷懒——那部分源码不会改变我们的地图产物。

---

## 1. 导航网格是怎么长出来的

采样与合并（`nav_generate.cpp`）：
- `GenerationStepSize = 25`（`nav.h:21`）。整个地图按 25×25 的格子采样可站面。
- 单块最大 50（`nav_generate.cpp:42` `nav_area_max_size` 默认 50）。
  也就是说网格先长成 50×50 的小块，再按"同高度、同属性、能合并"合并成我们看到的 725×750 大平台。
  所以台面净宽 725 不是"走廊宽度"，是**合并后的整块地面**；50 深的边缘条（`0x20000000` MOSTLY_FLAT）
  是网格外扩到墙边的余量，不是可走通道。这个口径 R434 已经修正过。
- 坡度门槛：`nav_slope_limit = 0.7`（`nav_generate.cpp:35`），即地面法线 Z 分量 > 0.7
  → **最大可生成坡度 = acos(0.7) ≈ 45.57°**。我们的坡道只要 < 45° 就不会被切成台阶。
- 法线一致性：`nav_slope_tolerance = 0.1`（`nav_generate.cpp:36`），相邻采样法线差太大不合并。
- 楼梯识别（`nav_generate.cpp:1387-1591`）：采样步长 5，`minStepZ = 5 * tan(acos(0.7)) ≈ 5.10`，
  台阶法线阈值 `MinStairNormal = 0.97`。识别出的区域打 `NAV_MESH_STAIRS (0x1000)`。
  **楼梯区有特殊规则：禁止从楼梯往上跳连接**（`nav_generate.cpp:714`：
  `sourceArea->HasAttributes(NAV_MESH_STAIRS) && sourcePos.z + StepHeight < destPos.z` 直接 continue）。
  这解释了为什么"楼梯 + 大台阶"组合会让 BOT 绕路或不上去。
- 障碍物上方也会生成（`nav_generate_fencetops = 1`，`nav_generate.cpp:38`），
  最小障碍顶面宽度 `MinObstacleAreaWidth = 10`（`:50`）。这就是我们看到的"50 深唇边"的来源之一。

---

## 2. `.nav` 字段语义（在 R434 解码基础上的补充）

版本：`NavCurrentVersion = 16`（`nav_file.cpp:35`），Terror 子版本 14（`terrornavfile.cpp:443`）。
属性位（`nav.h:68-99`）已全表拿到，其中三条最容易踩：
- `NAV_MESH_FLOW_BLOCKED = 0x08000000` 是**运行时**标记，不存盘；
- `NAV_MESH_NAV_BLOCKER = 0x80000000` 也不存盘；
- `NAV_MESH_SAVED_ATTRIBUTES` 明确排除了 FLOW_BLOCKED / NAV_BLOCKER / OUTSIDE_WORLD。
  所以我们解析出来的 `attr` 是"存盘属性"，用它判断"这区是否被 nav_blocker 挡了"永远为假——
  被挡的区域在运行时才置位。**离线体检不能靠 attr 判断阻挡，必须靠实体包围盒**。

刷怪属性（`terrornav.h:107-155`）：
- `SPAWN_EMPTY 0x2`：永远不在这里刷游荡感染者；
- `SPAWN_STOP_SCAN 0x4`：刷怪扫描不许穿过；
- `SPAWN_CHECKPOINT 0x800`：检查点，感染者不能先于玩家进入；
- `SPAWN_PLAYER_START 0x80`、`SPAWN_FINALE 0x40`、`SPAWN_BATTLEFIELD 0x100`、
  `SPAWN_BATTLESTATION 0x20`、`SPAWN_RESCUE_CLOSET 0x10000`、`SPAWN_NO_MOBS 0x2000`；
- `SPAWN_SAVED_ATTRIBUTES` 只存其中一部分，`TRIGGER/GENERATOR/ESCAPE_ROUTE/DOOR/DEBUG` 不存盘。
  （我们解析器把 `spawn_attr` 原样保存，判断时记得按存盘掩码理解。）

可见性：`nav_max_view_distance` 默认 0 → 引擎按 1500 处理（`terrornav.cpp:66`）；
`nav_obscure_range = 400`（`:68`）；`nav_potentially_visible_dot_tolerance = 0.98`（`:69`）。
可见集合是**按区域对**存的，解析器已经读出来了；做"这区会不会被玩家看到"的离线估算可以用它，
但注意它只是"潜在可见"，不等于射线一定通。

---

## 3. 连接与可走性：三层阈值，别混用

这是 R434 最大的错误来源，必须分开记：

| 层级 | 数字 | 出处 | 作用 |
|---|---|---|---|
| 步行台阶 | `StepHeight = 24`（L4D2 infected 分支） | `nav.h:27-30` | Δz ≤ 24 直接走，不生成跳连接 |
| 跳连接生成 | `JumpHeight = 41.8` | `nav.h:23`、`nav_generate.cpp:621` | 生成跳连接时，从接缝中点向下探 41.8；探不到地面就不连 |
| BOT 真实能力 | Step 18 / Jump 57 / DeathDrop 200 | `nextbotplayerlocomotion.h:132-147` | 路径代价判定的上限：Δz > 57+18=75 直接判不可达 |
| 感染者 BOT | Step 18 / Jump 180 / DeathDrop 200 | `zombiebotlocomotion.h:214-229` | 为什么普通感染者能从很高的台子跳下来/爬上来 |

**修正 R434**：上一轮写"最大高差 40 vs JumpHeight 41.8，余量只有 1.8，是 2/3 只过的根因"——错了。
41.8 只决定"这条跳连接生不生成"；BOT 实际允许到 57（+18 步高容差），40 的台阶对 BOT 是
"可跳、代价 ×2"（`survivorbot.h:467-482`），不是濒临失败。R434 报告里那条推断已标注作废。
（真正原因要靠行为日志：跳跃冷却、落脚点被 props 占、路径随机惩罚等，不能再用 1.8 余量解释。）

跳连接的其它硬规则：
- 接缝重叠宽度 ≤ 0 不连（`nav_generate.cpp:706`，corner-to-corner 直接跳过）；
- 楼梯区不能往高处跳（`:714`）；
- 两点 Z 差 > 5 或 2D 距离 ≥ 25 时，要向下探 41.8 命中地面才算合法（`IsValidJumpDownConnection`，`:598-625`）；
- 两跳区之间不跨接（`:694-699`）。

---

## 4. 寻路代价：BOT 为什么会绕远

A* 基础代价（`nav_pathfind.h:38-85`）：
- 距离按"区域中心到中心"累计；梯子用 `ladder->m_length`；
- `NAV_MESH_CROUCH` 区域代价 ×21（`+20*dist`，`:69-73`）；
- `NAV_MESH_JUMP` 区域代价 ×6（`+5*dist`，`:76-80`）。

BOT 专用代价（`survivorbot.h:408-558`）：
- 梯子 ×2（`:440`）；
- Δz > 75 → 返回 -1（彻底不可达，`:454`）；
- 落差 > 200 → 返回 -1（`:459`）；
- 24 < Δz ≤ 57：×2（跳一下，`:478-482`）；
- Δz > 57：×100（"几乎不可用"，但仍是唯一路径时会走，`:469-477`）；
- 下落 > 18：按落深线性加价，最深到 100 时 ×2（`:484-492`）；
- 有障碍物：高度 ≥ 57 → ×100；18–57 → ×10–20（`:518-529`）；
- 光照 < 0.4：最高 ×3（`:503-511`）；
- 看不见人类队友：×10（`:533-550`）；
- 每个 BOT 还有按 `entindex*areaID` 的随机惩罚（`:555`），最多 +20。
  这条很重要：**同一张图不同 BOT 会选不同路线**，所以"2/3 过"这种现象本身就可能是随机惩罚导致的路径差异，
  不是几何不可达。

感染者流场（`terrornav.cpp:84-85`）：
- 流场计算时，向上爬只认 ≤ 66，向下落只认 ≤ 240；
- 超过 66 的台阶在流场里等于"不可达"，该区拿不到 flow 距离 → 导演不会往那里刷怪、BOT 也不会去。
  我们的 12 高台阶远低于 66，没问题；但如果以后做"大台阶 + 电梯"混合，注意这条。

---

## 5. 电梯：楼层是"注册"出来的，不是摆出来的

`func_elevator.cpp:112-191`：
- 电梯初始化时先塞两层：`bottom`（keyvalue `bottom` 的 z）与 `top`（keyvalue `top` 的 z）；
- 其余楼层**只能**通过"有实体输出 `MoveToFloor` 指向本电梯、且参数等于某个实体名"来注册；
  那个名字必须能被 `gEntList.FindEntityByName` 找到，楼层高度取该实体的 `GetAbsOrigin().z`；
- 也就是说：**只放 `info_elevator_floor` 而不接按钮，等于这层不存在**。
  必须有一个 `func_button`（或其 outputs 里有 `OnPressed -> 电梯名 -> MoveToFloor -> 楼层实体名`）。
- 运行时找层容差 100（`GetFloorForHeight`，`:236-253`），比 nav 连接的 ±30 宽松得多。

nav 侧（`nav_mesh.cpp:526-550`）：
- 只对"与电梯碰撞包围盒 3D 相交"的区域调用 `ConnectElevator`；
- `nav_area.cpp:609-689`：每层在井道范围内找"与该层高度差 ≤ 30"的最大重叠区域，找不到就报
  `Floor %d ('%s') of elevator at (...) has no matching navigation areas`（`:678`）。
- 回合重启会重建电梯并重连（`nav_mesh.cpp:570-574`）。

所以我们那 16 行告警的两个充分必要条件，现在可以写死：
1. 楼层必须被注册（按钮 + 名字能解析）；
2. 该层落点的 nav 区域必须**在井道 XY 内**、且 z 与该层高度差 ≤ 30。

R29x 那次把楼层实体挪到井口南侧 160u 楼板——高度是对了，但区域不在井道包围盒里，
`ConnectElevator` 根本不会看它，必失败。这条现在有源码背书，不用再试。

---

## 6. 梯子：只认 `func_simpleladder`

`nav_generate.cpp:151-163`：`BuildLadders` 只遍历 `func_simpleladder`，老式 `func_ladder` 不生成 nav 梯。
`CreateLadder`（`:170-275`）的关键数字：
- 顶/底取碰撞包围盒的 z 极值，方向靠向法线方向打一条 25 的线判断；
- 梯子前方净空要求 `minLadderClearance = 32`（`:224`），从底向上每 10 单位试一次，
  直到找到"前方 32 无阻挡"的点，才把底/顶定下来（`:226-260`）；
- 顶部找区域范围 `nearLadderRange = 75`（`:375`），并且顶部要连"前/左/右"三个方向，
  底部连一个区域（`:373-430`）；
- 梯子存盘 5 个连接（前/左/右/后/下），解析器按 5 个 u32 读是对的。

BOT 会用梯子（`PlayerLocomotion::TraverseLadder` 等，`nextbotplayerlocomotion.cpp:58-360`），
但爬梯是"进入梯子状态机"，不是简单的位移，所以梯子位置错 32 就会卡住。

---

## 7. 导演与刷怪：哪些数字决定"怪从哪来"

`zombiemanager.cpp:70`：`z_spawn_range = 1500`——刷怪只在玩家 1500 范围内找点。
`terrornav.cpp:58-62`：`z_clear_range = 750`，玩家 750 内的区域会被标记为"已清理"，
`z_clear_min_time 0.2` ~ `z_clear_max_time 5` 秒内不允许刷怪（`IsSpawningAllowed` 就是 `!IsCleared()`，`:2326-2329`）。
`terrornav.cpp:498`：`SPAWN_EMPTY / CHECKPOINT / PLAYER_START / RESCUE_CLOSET` 或
`INCREASING_AWAY_FROM_START < 0` 的区域，不参与游荡刷怪。
`director.cpp`：
- 尸潮 10–30 只（`z_mob_spawn_min_size/max_size`，`:210-211`），大尸潮 50（`:214`）；
- 普通/困难/专家间隔 90–180 秒，简单 120–240 秒（`:192-200`）；
- 环境零星感染者 3–9 只，75–120 秒一次，50% 概率（`:321-325`）；
- 坦克：离开检查点后至少 15 秒才能刷（`:145`）；
- 远处感染者 2500 外丢弃（`:246`）；
- 特感首刷 30–60 秒（`:202-203`），重生间隔 45 秒（`:178`）。
`info_zombie_border`（`nav_entities.cpp:487-529`）：**"这条线后面不刷怪"**，
按实体朝向做半空间判断，是比 nav 属性更省事的"刷怪闸门"。

---

## 8. 编译管线硬上限（`public/bspfile.h:59-105`）

| 项 | 上限 | 备注 |
|---|---|---|
| MAX_MAP_BRUSHES | 8,192 | world 刷数量；func_detail 不计入 world |
| MAX_MAP_ENTITIES | 8,192 | 所有实体 |
| MAX_MAP_TEXINFO | 12,288 | 面材质条目 |
| MAX_MAP_TEXDATA | 2,048 | 材质数据块 |
| MAX_MAP_AREAS | 256 | **area portal 切出的区域数**，不是 nav 区域 |
| MAX_MAP_AREAPORTALS | 1,024 | areaportal 实体 |
| MAX_MAP_PLANES | 65,536 | |
| MAX_MAP_BRUSHSIDES | 65,536 | 所有刷面 |
| MAX_MAP_LEAFS / NODES | 65,536 | |
| MAX_MAP_VERTS | 65,536 | |
| MAX_MAP_FACES | 65,536 | |
| MAX_MAP_PORTALS | 65,536 | |
| MAX_MAP_LIGHTING | 16 MB | lightmap 总量 |
| MAX_MAP_VISIBILITY | 16 MB | PVS |
| MAX_MAP_OVERLAYS | 512 | 贴花 |
| MAX_MAP_WATEROVERLAYS | 16,384 | 水贴花 |
| MAX_MAP_DISPINFO | 2,048 | 位移面数量 |
| detail props | 64K | `detailobjects.cpp:513`，超出直接 Error |

对应报错（都是"编译直接失败"，不是警告）：
- `portals.cpp:1306-1308`：`Map is split into too many unique areas (max = 256) Probably too many areaportals`；
- `faces.cpp:144-145`：`Too many unique verts, max = 65536 (map has too much brush geometry)`；
- `faces.cpp:872-873`：`Too many edges in map, max == 256000`；
- `faces.cpp:689-691`：`Too many t-junctions to fix up!`（prim/indices 上限）；
- `map.cpp:1641-1645`：`num_entities == MAX_MAP_ENTITIES`；
- `disp_vbsp.cpp:635`：位移面不允许挂在实体上（只能在 world）。

areaportal 另有两条"软"警告，会真的破坏 PVS/可见性：
- `portals.cpp:855`：`areaportal entity %i touches > 2 areas`（一个 areaportal 刷碰到 3 个以上区域）；
- `portals.cpp:1008`：`areaportal brush doesn't touch two areas`（没把两个区域分开）。
我们做门/关卡切换时，areaportal 必须"正好夹在两个区域之间"，多碰一个都算错。

---

## 9. 可用的导航控制实体（比批量改 .nav 更可靠）

- `func_nav_blocker`（`nav_entities.cpp:46`）：按包围盒把区域设为 blocked（分队伍）。
- `func_nav_avoidance_obstacle`（`:337`）：动态障碍，BOT 会绕（代价 ×10–100）。
- `func_nav_connection_blocker`（`:429`）：用射线挡掉**某一条**区域连接，适合封"不该存在的捷径"。
- `func_nav_attribute_region` / `point_nav_attribute_region`（`terrornav.cpp:6033-6100`）：
  只支持 `precise / crouch / stairs` 三个属性，**不支持 spawn 属性**；别指望它打 checkpoint。
- `info_zombie_border`（`nav_entities.cpp:487`）：半空间刷怪闸门。
- spawn 属性（CHECKPOINT/FINALE/BATTLEFIELD…）只能靠 `nav_mark` 系列命令或脚本在运行时打，
  或者生成后直接写 `.nav`（我们已经有解析器/写入能力，这是最稳的路径）。

---

## 10. 对 15 张现役图的体检结果（离线，引擎同口径）

新增 `tool\r435_nav_lint.py`，把 `terrornavchecker.cpp` 里可离线复算的 10 项做成检查：
orphan、tiny、corner-to-corner、double connection、long vertical(>180)、
short vertical one-way(≤32)、overlap、ladder disconnected、ladder overlap(50)、missing population。

结果（`reports\r435_nav_lint_all.json`）：

| 图 | 区域 | 连通块 | orphan | corner | double | oneway | longZ | overlap |
|---|---|---|---|---|---|---|---|---|
| maze_c1 | 661 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| maze_c2 | 801 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| maze_c3 | 657 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| maze_alone | 583 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| campaign_c1/c2/c3 | 661/801/657 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| maze_ascent（旧实验） | 2,549 | 3 | 32 | 0 | 0 | 3 | 80 | 0 |
| citytest（开发图） | 3,389 | 48 | 3,388 | 0 | 0 | 2 | 21 | 0 |
| elevator_test4（试验） | 47 | 3 | 28 | 0 | 0 | 0 | 0 | 0 |

结论：**六张现役 maze/campaign 图在引擎自检口径下是干净的**（单连通、无角对角、无单向短连接、无重叠）。
脏的是历史实验图：`maze_ascent` 有 80 条 >180 的垂直连接和 32 个孤立区，
`elevator_test4` 3 个连通块（正好对应电梯层没连上）。这两张不进 addons，不影响交付，
但可以作为"电梯/高塔改造"的反面样本。

另：`smoke_150.nav`、`verify_city.nav` 解析失败是 `isAnalyzed=0` 的半成品（R434 已定性），不是解析器错。

---

## 11. 行动清单（按性价比排序）

1. **M3-02 电梯重做**：楼层注册三件套（按钮 + MoveToFloor 参数 + 同名 info_elevator_floor），
   落点区域必须在井道包围盒内且 z ±30。先跑 `r435_nav_lint.py` 确认"每层一个连通块"，
   再进游戏看那 16 行是否消失。不需要再试"挪楼板"。
2. **台面坡道**：保持连续斜面 < 45°（`nav_slope_limit 0.7`），单级 ≤ 10，
   避免生成 `NAV_MESH_STAIRS`（楼梯区禁止上跳，`nav_generate.cpp:714`）。
3. **刷怪闸门**：在"玩家出生后方/已清理区"放 `info_zombie_border`，比改 nav 属性便宜；
   需要"永不刷怪"的区域再用 SPAWN_EMPTY（只能运行时打或写 .nav）。
4. **BOT 掉队**：先加行为日志（每次卡住记录 area id + 目标 + 是否 jump 连接），
   不要再用"41.8 余量"解释；源码层面 40 的台阶是可跳的（57 上限，代价 ×2）。
5. **大图预算**：新图编译前先数 world brush / entity / areaportal，
   areaportal 切出的区域别超 256（`bspfile.h:73`、`portals.cpp:1306`）。
   func_detail 不计 world brush，继续多用。
6. **梯子**：只用 `func_simpleladder`，梯前留 32 净空，顶部三向要有区域；否则 BOT 不爬。

---

## 12. 证据与复现

- 解析器：`tool\nav_parser.py`（v16/sub14，读到 EOF 校验）
- 体检器：`tool\r435_nav_lint.py`（本文件第 10 节的全部数字）
- 体检结果：`reports\r435_nav_lint_all.json`、`reports\r435_nav_lint_probe.json`
- 源码引用：全部为 `D:\L4D2_Work\l4d2_src\l4d2_src-main` 下文件:行号，可按上表逐条核对
- 上一轮报告：`reports\r434_src_principles.md`（其第 4 节的"余量 1.8"推断已在本文件第 3 节作废）

置信度：9/10。
扣分点：`terrornavchecker` 里三项需要 BSP 射线（浮空、不可走连接、长距离同高连接）没有离线复算，
只能进游戏用 `nav_trouble_report` 验证；另外 `nav_area_max_size` 的合并细节只读了常量与行为，
没有逐行跟 `IsAbleToMergeWith` 的每个分支。
