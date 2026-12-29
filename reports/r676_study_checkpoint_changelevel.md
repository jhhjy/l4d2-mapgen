# R676 学习报告：官方检查点换关全链路核实 + 生成器现状评估（只读学习线）

- 轮次：R676（学习线最低要求，只读）
- 日期：2026-12-29
- 性质：**只读学习**。未编译、未启动游戏、未改 `D:\L4D2_Work\repo`（仅只读引用 / grep）、未写 `D:\L4D2_Work\_r676_work`；所有产物只写入 `D:\L4D2_Work\_r676_study\`。
- 主要证据：官方 VMF（本机 Steam SDK Content）、本地 L4D2 2009 源码快照（`D:\L4D2_Work\l4d2_src\l4d2_src-main`）、现版 L4D2 FGD、官方 `.nav` 与本地生成 `.nav`（nav_parser 只读统计）。

---

## 0. 结论速览（核心 5 条）

1. **全员进入 + 门关 + 僵尸清空 + 导航在 CHECKPOINT 区**：`changelevel.cpp:344-457` 每秒 `ForEachActor` 检查：存活且非 ghost 的幸存者都必须 `IsTouching(trigger)` 且 `!NOCLIP` 且 `GetLastKnownArea()` 带 `SPAWN_CHECKPOINT(0x800)`，其中至少 1 名人类（或全 bot 队）在区内 (`297-309`)；任一存活幸存者不满足即记 `m_isSurvivorOutside` (`311-315`)；任何 TEAM_ZOMBIE（`ForEachActor` 含 NextBot 普通/特感 AI，`functorutils.h:303-340`）在区内即 `m_isZombieInside` (`319-327`)；`checkpoint->AreAllDoorsClosed()` 为假则永久 `return` (`362-365, 412-415`)，而**门数为 0 时 `AreAllDoorsClosed()` 返回 false**（`checkpoint.cpp:626-642`）。
2. **静态 NAV 完全可以带 SPAWN_CHECKPOINT**（不是引擎层面"通常没有"）：`SPAWN_CHECKPOINT` 属于 `SPAWN_SAVED_ATTRIBUTES` (`terrornav.h:153-155`) 并写进 .nav (`terrornavfile.cpp:146-153`)。实测官方 `l4d_deadline01.nav` 有 4 个 CHECKPOINT 区、`l4d_deadline02.nav` 有 15 个；而本地旧生成 nav（R667 city_c1/c2、R668 highrise_c1）**全部 0 个 CHECKPOINT / 0 个 NO_MOBS**，原因是几何：生成器把 `func_nav_attribute_region` 刷体顶面做在 `z0+24 = 440.0`，而 nav 行走面角点 z = 地板 + `0.03125` = `440.03125`，`ApplyNavAttributes` 只给面积 `hi.z +1.0` 不加 `lo.z`，`region.hi.z(440.0) < area.lo.z(440.03125)` → `Extent::IsOverlapping` 判假，**nav_generate 的 `PostCustomAnalysis` 与运行期的 `PostLoad` 两处都涂不上**。
3. **运行时补位确有源码入口**：`TerrorNavMesh::PostLoad`（`terrornavfile.cpp:394-417`）在 `TheNavMesh->Load()`（`gameinterface.cpp:1359`）内、对所有 `func_nav_attribute_region` / `point_nav_attribute_region` 发 `ApplyNavAttributes`，且早于 `TheDirector->OnMapLoaded()`（`1363`）→ `TheNavMesh->OnServerActivate()`（`director.cpp:5865`）→ `InitializeCheckpoints()`（`terrornav.cpp:2872`）。所以**只要把区域盒 z 覆盖到 nav 面积（如顶面抬到 `z0+24+64 = z0+88`）**，开图即可把 0x800/0x2000 OR 进内存 nav 面积（`terrornav.cpp:6126`），不必重导 nav。**现仓库代码 `coord2map.mjs:7537` 已改成实验模式 `_clAttrTop = z0+88`**；但 `_r676_work\vmf\city_c1.vmf`（12:55 快照）里区域盒实测仍是 `[416,440]`（旧尺寸），需重新出 VMF 才能吃到这个修正。
4. **landmark 命名**：`逐边唯一（起点=landmark_<本图>，终点=landmark_<下一关>）` 与源码一致。源码要的是**同一个名字在相邻两张图各存在一个**：旧图 `StartChangeLevel` 在**当前图**按名字找锚点记 `s_landmarkPosition`（`changelevel.cpp:632-641`）；新图 `GetTransitionedLandmarkOffset()` 在**新图**按同名找锚点，`offset = 新 − 旧`（`70-80`），并用于玩家 (`playerchangelevel.cpp:822-847`) 与物品 (`changelevel.cpp:819-843`) 位移；还有 PVS 存档锚点 (`1188-1190`)、新图初始检查点 (`checkpoint.cpp:926-964`)、Activate 时 landmark 嵌入实体检查 (`changelevel.cpp:497-511`)。官方实例：`deadline01` 出口 landmark `landmark_manager` @(76.8,499.4,8)，`deadline02` 起点同名同坐标；`tutorial05` 出口 `landmark_tutorial` @(896,-448,192)，`tutorial05_part2` 起点同名同坐标。方案下 `city_c1` 出口=`landmark_city_c2`、`city_c2` 起点=`landmark_city_c2`，自洽。
5. **旧默认行为的两处问题 + 当前 R676 单小块 patch 的残留风险**：
   - 每图两个同名 `checkpoint_landmark`：所有按名查找（`FindEntityByName`）只会拿到"第一个"，导致 `s_landmarkPosition`/`GetTransitionedLandmarkOffset` 选错房间、`GetInitialCheckpoint` 选错锚点、`SaveEntities` 的 PVS 锚错房间、`Activate` 的 cluster 警告看错对象；
   - 旧点实体 `info_changelevel` 无 map/landmark：`InfoChangelevel::Spawn` 直接 `UTIL_Remove`（`changelevel.cpp:170-191`；navgen 日志里两处 `an info_changelevel doesn't have a map`），且点实体没有刷体体积，`InitTrigger()` 的实体边界只来自 model（`triggers.cpp:323-337`），永远不可能做触发体，也不会被 `PostCustomAnalysis` 计入 (`terrornav.cpp:4855-4863`)；
   - 当前 `_r676_work\logs\r676_nav_patched_city_c1.nav` 实测只有 **1 个 25×25 的 CHECKPOINT 面**（id 12644 @(3687.5,-62.5,435.03)），而终点屋地面有 8 个 nav 面（并集 xy=[3525,-75]–[3875,300]）。后果：幸存者必须几乎踩在门口 25×25 小块上才算"区内"；且 `Checkpoint::OnRoundRestart` 用 `dist = extent 对角线 = 35.36` 找最近 `info_changelevel`（`checkpoint.cpp:178-186`），而该面到 changelevel 刷体中心实测 204.5u > 35.36 → `m_outwardFacing = false` → `GetLastCheckpoint()` 返回 NULL（影响 `survivorbot.cpp:1505`、`music.cpp:3153`、`playerrespawn.cpp:135` 等）。**建议把整间终点屋 8 个地面 nav 面全部打 CHECKPOINT**（此时 extent 对角线 513u > 中心距 15u，outwardFacing 正常），起点屋同样需要 CHECKPOINT（官方 deadline02 起点屋就有 `PLAYER_START|CHECKPOINT`）。

---

## 1. 官方 VMF 与源码链路核实

### 1.1 官方地图实测（VMF 抽取，见 `vmf_checkpoint_extract_r676.py` 产物）

| 项目 | l4d_deadline01.vmf | tutorial05_complete.vmf |
|---|---|---|
| `info_landmark` | `landmark_manager`（L9755-9757），origin (76.8196, 499.393, 8) | `landmark_tutorial`（L2962-2963），origin (896, -448, 192) |
| `info_changelevel` | L10128-10130：`map=l4d_deadline02`，`landmark=landmark_manager` | L2836-2838：`map=tutorial05_part2_complete`，`landmark=landmark_tutorial` |
| info_changelevel 刷体包围盒（实测） | x[-16,256] y[240,592] z[0,85] → 272×352×85 | x[784,1008] y[-624,-256] z[128,256] → 224×368×128 |
| 刷体与房间关系 | 罩住出口安全屋整个可走空间，底面=地板面，顶面 85 高于人 | 同左（底面=地板 z=128，顶面 256） |
| landmark 相对刷体/地面 | 刷体内、离地 8u（室内空气中） | 刷体内、离地板 64u |
| checkpoint 门 | `checkpoint_entrance` L10037-10059 origin (175,623,52.37)；`checkpoint_exit` L10813-10835 origin (175,443,52.37) | `checkpoint_entrance` L2927-2949 origin (808,-248,180.617) |
| 下一关起点 landmark | `l4d_deadline02.vmf` L39496-39498 `landmark_manager` origin **(76.8196, 499.393, 8)**（与 deadline01 出口**同名同坐标**） | `tutorial05_part2_complete.vmf` L1735-1737 `landmark_tutorial` origin **(896,-448,192)**（同坐标） |

结论：官方两张图都满足 "同一个 landmark 名字在两张相邻图各一个、分别放出口/入口同一锚点坐标"；`info_changelevel` 是**房间大小的刷体**（不是点实体），landmark 放在刷体内部非实体处。

另：VDC `Info_changelevel` 页面（2026-12-29 访问）原文要点："info_changelevel is a brush entity..."; "Place an info_landmark with identical name in both maps that marks the same location in each map."; "prop_door_rotating_checkpoint leading to the saferoom with this trigger that is also properly marked with CHECKPOINT nav attributes must be present when this entity spawns for transition to be possible."; 空 map / 当前图 map / 空 landmark → 不 spawn。

### 1.2 源码链路（本地旧源 `D:\L4D2_Work\l4d2_src\l4d2_src-main`）

#### A. NAV 标记与 Checkpoint 形成

| 步骤 | 源码 | 说明 |
|---|---|---|
| `SPAWN_CHECKPOINT = 0x00000800` | `game\server\terror\terrornav.h:133` | 位定义（FGD L328 同名 "Checkpoint" 2048；NO_MOBS=8192 见 L135 / FGD L330） |
| 生成期涂位 | `terrornav.cpp:4809-4821`（func_/point_nav_attribute_region → ApplyNavAttributes）；`terrornav.cpp:4855-4863`（每个 info_changelevel 取 `WorldSpaceAABB` → `ForAllAreasOverlappingExtent(CheckpointSetter)`） | `CheckpointSetter`（`4527-4540`）要求 `area->HasNodes()`，`SetSpawnAttributes(SPAWN_CHECKPOINT)` 是 OR（`1951-1954`） |
| 保存/读取 | `terrornavfile.cpp:146-153`（Save 写 `m_spawnAttributes & SPAWN_SAVED_ATTRIBUTES`）；`terrornav.h:153-155`（含 CHECKPOINT/NO_MOBS）；`terrornavfile.cpp:203`（Load 读回） | 静态 nav 能持久化 CHECKPOINT |
| 区域属性刷子（运行期） | `terrornavfile.cpp:394-417` PostLoad 遍历 `func_nav_attribute_region`/`point_nav_attribute_region` → AcceptInput("ApplyNavAttributes")；`terrornav.cpp:6099-6144` 具体判定（`6116` 只给 `areaExtent.hi.z += 1.0`；`6117` `IsOverlapping`（`nav.h:214-219`）；`6122-6124` `ClipRayToEntity(...).startsolid`；`6126` `SetSpawnAttributes(area->GetSpawnAttributes() \| m_spawnflags)`） | 另 `Spawn` 里 `if (TheNavMesh->IsLoaded())` 立即涂（`6086-6094`）；开图时实体 Spawn 早于 `TheNavMesh->Load()`（`gameinterface.cpp:1332-1360`），故开图兜底靠 PostLoad |
| 收集 checkpoint 区 | `terrornav.cpp:2857-2875`（OnServerActivate → `InitializeCheckpoints()` 2872）；`checkpoint.cpp:777-816`：收集所有带 CHECKPOINT 且非退化的 area → `SearchSurroundingAreas` 收成连通 zone → `OnRoundRestart()` | 每张图可多个 zone |
| 区域重启时绑定门/outward | `checkpoint.cpp:170-252`：`178-186` 在 `extent 对角线` 范围内找最近 `info_changelevel` 决定 `m_outwardFacing`；`190-209` 以 `extent ± slop(=GenerationStepSize*2=50)`、顶 `+HumanHeight(72)` 的 AABB 枚举 `prop_door_rotating_checkpoint` 且 `m_takedamage==DAMAGE_EVENTS_ONLY` → 收入 `m_propDoors` 并 `CheckpointDisable(true)` | `WorldSpaceCenter()` 的 getter 另见下 |
| 区域查找 | `checkpoint.cpp:864-884` `GetCheckpoint(pos)`：从 `pos±100` 逐步放大到 `±1000`，看 checkpoint extent 是否与搜索盒重叠，命中即返回 | info_changelevel 的 `WorldSpaceCenter()` 必须在某个 checkpoint extent 的 1000u 搜索盒内 |

#### B. "玩家全员进入"与成功判据（`changelevel.cpp`）

| 判据 | 源码 | 说明 |
|---|---|---|
| 每秒轮询 | `344-352` `ChangelevelThink()`：`SetNextThink(+1.0f)` + `ForEachActor(collector)` + `UpdateChangelevel` | 非 touch 即触发，靠 think 每秒判定 |
| collector 过滤 | `264-330`：`!IsAlive` 跳过（277-280）；ghost 跳过（284-287） | 死亡/ghost 不要求进区 |
| 存活幸存者在区内 | `297-300`：`m_trigger->IsTouching(actor)` && `actor->GetMoveType() != MOVETYPE_NOCLIP` && `GetLastKnownArea()` && `HasSpawnAttributes(SPAWN_CHECKPOINT)` | **刷体 + nav 面双条件**；NOCLIP 中不算 |
| 至少一名人类在区内 | `304-309`：`TheDirector->IsAllBotSurvivorTeam() \|\| !player->IsBot()` 才置 `m_isSurvivorInside = true` | 单人类玩家必须本人在区内 |
| 缺席幸存者 | `311-315`：任一存活幸存者不满足 → `m_isSurvivorOutside = true` | 只给语音提示，真正阻断在 `417` |
| 区内有僵尸 | `319-327`：TEAM_ZOMBIE 且 `IsTouching` 且 area 带 SPAWN_CHECKPOINT → `m_isZombieInside = true` | `ForEachActor` 的 "actor" 含玩家与 NextBot（`functorutils.h:303-340`），普通/特感 AI 都算 |
| 主门禁 | `358-359`：`if (m_isSurvivorInside && !m_isZombieInside)` 才继续 | |
| 找 checkpoint | `362`：`TheTerrorNavMesh()->GetCheckpoint(WorldSpaceCenter())`；为 NULL 则整段跳过 | 刷体中心必须靠近 CHECKPOINT 区 |
| 门关闭 | `365`：`m_isDoorOpen = !checkpoint->AreAllDoorsClosed()`；`412-415` 若开门直接 return | `checkpoint.cpp:626-642`：**无门返回 false**；任一非 closed 返回 false |
| 最终放行 | `417-445`：`!m_isSurvivorOutside` 且 `IsTransitionAllowed()` → `StartChangeLevel(checkpoint)` | |
| 门事件旁路 | `461-493`：门开置 `m_isDoorOpen=true`；门关立即调一次 `UpdateChangelevel` | 由 checkpoint 门自己的 OnDoorOpened/Closed 发给最近 2000u 的 info_changelevel（`props.cpp:8170-8215`） |

#### C. 换关执行与"门关闭"

| 步骤 | 源码 | 说明 |
|---|---|---|
| 入口检查 | `changelevel.cpp:613-630`：`ChangeLevelInhibit`→return（617-621）；`nav_edit`→return（623-624）；`m_isActivated`→return（626-627）；置 true（630） | |
| 记录旧 landmark | `632-641`：`s_landmarkName = m_landmarkName`；`gEntList.FindEntityByName(NULL, s_landmarkName, NULL)`（**当前图**里找同名）→ `s_landmarkPosition = landmark->GetAbsOrigin()`，找不到则 0 | |
| 锁门 | `657-660`：`checkpoint->LockAllDoors()` → `checkpoint.cpp:647-659` 对 `m_propDoors` 逐个 `Close` + `Lock` | |
| 冻结/禁刷 | `653-654` `TheZombieManager->OnChangelevelStart()`；`690-691` `ChangelevelFreeze` 给所有 actor 加 FL_FROZEN（玩家还 FL_GODMODE） | |
| 存实体 | `666-669`：非 PvP 时 `SaveEntities()`（`1178-1259`）：以 `FindEntityByName(m_landmarkName)` 的 PVA 锚点 (`1188-1190`)，遍历 `UTIL_EntitiesInPVS(landmark)` 存武器/武器刷新点/触碰 info_changelevel 的物理道具 | |
| 通知导演/规则 | `678-682`：`TheDirector->OnBeginTransition(true)`；`g_pGameRules->OnBeginChangeLevel(m_mapName)`（→ `CTerrorPlayer::OnBeginChangeLevel`，`playerchangelevel.cpp:1199-1239`，存 `PlayerSaveData` 进 `g_SavedPlayers`，记 `targetMap`、置 `FL_FROZEN`） | |
| 延迟换图 | `698-716` `ChangeLevelSpeechDelay`（`ChangeLevelPauseInterval`，0.5s 首延迟）；`720-727` `ChangeLevelNow` → `TheDirector->DirectorChangelevel(m_mapName, NULL)` | director `4246` `engine->ChangeLevel(pNextMap, pLandmark)`（这里 pLandmark=NULL，桥接靠静态 `s_landmarkName`） |

#### D. info_landmark 配对与状态保存/恢复链

1. 换图前：旧图 `StartChangeLevel` 写静态 `s_landmarkName` 与 `s_landmarkPosition`（`changelevel.cpp:632-641`）；`SaveEntities` 以同名 landmark 的 PVS 为范围（`1188-1190`）；`Activate` 还检查同名 landmark 原点 `GetClusterForOrigin<0` 会 Warning "landmark embedded in solid! This will break level transitions!"（`497-511`）。
2. 换图后（新图）：`GetTransitionedLandmarkOffset()` = `新图同名 landmark 原点 − s_landmarkPosition`（`changelevel.cpp:70-80`）。
3. 玩家恢复：`PlayerSaveData::Restore` 里 `clearPos += mapDelta` 再 `GetSafeSpawnPos` → `Teleport`（`playerchangelevel.cpp:820-849`）；context 里 `g_SavedPlayers` 在 `1256/1410-1480/1534+` 处被消费。
4. 实体恢复：`RestoreTransitionedEntities()`（`changelevel.cpp:1299-1367`）：`GetInitialCheckpoint()`（`1311`）非空时先移除该 checkpoint extent `±150` 内的 weapon_spawn（`1313-1335`），随后 `Recreate()` 每个存档项（`819-843`，`pos += GetTransitionedLandmarkOffset()`）。
5. 新图初始 checkpoint：`GetInitialCheckpoint()`（`checkpoint.cpp:926-964`）依赖 `GetTransitionedLandmarkName()` 找到同名 landmark，再挑最近 checkpoint（实现小坑：`!closestCheckpoint` 时无条件接受第一个，之后仅被"更近且非 outward"的替换，见 `955`）。
6. 清理：`ResetTransitionedEntities()` → `ClearTransitionedLandmarkName()`（`1373-1380`）；director 在 `4414-4425` 也会先取旧名/旧坐标再 Clear。
7. 检查点门与换关：`props.cpp:8058-8080`（`CPropDoorRotatingCheckpoint::Spawn` 强制 `m_takedamage = DAMAGE_EVENTS_ONLY`、`m_bForceClosed = true`；`m_hasUnlockSequence` 存在则 `Lock(false)`）；`8170-8215` 门开/关时 `FindEntityByClassnameNearest("info_changelevel", origin, 2000)` 并 `AcceptInput("CheckpointDoorOpened"/"CheckpointDoorClosed")`。
8. 补充：`TerrorNavMesh::AddWalkableSeeds()` 会把所有 `info_landmark` 当作可行走种子（`terrornav.cpp:5662-5692`）——生成期多一个重名 landmark 只是多送一个种子，无 gameplay 副作用。

**信心评分：9/10**（VMF 与 2009 源码逐行对照；与 VDC 文档一致；未在现版 DLL 里反汇编复核）。

---

## 2. 静态 NAV 的 SPAWN_CHECKPOINT 位 与 运行期补位

### 2.1 实测数据（`nav_spawn_attr_audit_r676.py`）

| NAV 文件 | area 数 | CHECKPOINT(0x800) | NO_MOBS(0x2000) | 说明 |
|---|---|---|---|---|
| 官方 `sdk_content\DeadLine2\maps\l4d_deadline01.nav` | 296 | **4**（id 6,17,56,109，均在出口屋） | 0 | 出口屋宽区 |
| 官方 `sdk_content\DeadLine2\maps\l4d_deadline02.nav` | 320 | **15**（含 id 1,25,35 = `PLAYER_START\|CHECKPOINT`，起点屋；其余带 BATTLEFIELD 等） | 0 | 起点屋也打 |
| 官方 `tutorial05.nav` / `tutorial05_part2.nav` | — | 无法解析（header version=15，`nav_parser.py:181` 只支持 16） | — | 未纳入统计 |
| 本地 R667 `city_c1.nav` | 6578 | **0** | 0 | 所有 area spawn_attr=0 |
| 本地 R667 `city_c2.nav` | 6578 | **0** | 0 | 同上 |
| 本地 R668 `highrise_c1.nav` | 12018 | **0** | 0 | 同上 |
| 本地 R676 patched `r676_nav_patched_city_c1.nav` | 6603 | **1**（id 12644, 0x2800=CHECKPOINT\|NO_MOBS, 25×25 @(3687.5,-62.5,435.03)） | 1 | 人工 patch |

### 2.2 为什么本地旧生成 nav 全是 0（机理）

- 旧 VMF（R667 `city_c1.vmf` / R668 `highrise_c1.vmf`）确实含有 4 个 `func_nav_attribute_region`（每屋 `attr_checkpoint_room` spawnflags=2048 + `attr_nomobs_room` spawnflags=8192），所以不是"没生成实体"。
- 实测 R667 city_c1 VMF 的 region 盒 z 范围 `[416, 440]`（`z0=416`，`z0+24=440` 恰是地板顶面）；nav 生成后，安全屋地面面积角点 z = `440.03125`（如 area id 304：center z=440.03；起点屋 area 332 z=446.03）。即 **region.hi.z = 440.0 < area.lo.z = 440.03125**，相差 `0.03125(=DIST_EPSILON)`。
- `CFuncNavAttributeRegion::InputApplyNavAttributes`（`terrornav.cpp:6099-6144`）的唯一 fudge 是 `areaExtent.hi.z += 1.0f`（`6116`），**不会降低 `areaExtent.lo.z`**；随后 `regionExtent.IsOverlapping(areaExtent)`（`6117` → `nav.h:214-219`）的 z 条件 `hi.z >= other.lo.z` 即为 `440.0 >= 440.03125` → false → 连 `ClipRayToEntity` 都不会走 → 不涂。
- `func_nav_attribute_region` 盒子本意应是"从地面起向上包住人"， Valve 做法是让 region 底面在地板面、顶面远高于地板；当前生成器把顶面正好做在**地板顶面**上（z0+24），所以贴地 Nav 面积永远碰不到。
- 另外旧默认图的 `info_changelevel` 是**点实体**且无 map/landmark：`InfoChangelevel::Spawn` 直接 `UTIL_Remove`（`changelevel.cpp:170-191`），`PostCustomAnalysis` 的 info_changelevel 涂位循环（`terrornav.cpp:4855-4863`）自然也扫不到它。

### 2.3 运行期"补位"在哪里、怎么生效

- **入口**：`TerrorNavMesh::PostLoad()`（`terrornavfile.cpp:394-417`）：`CNavMesh::PostLoad(version)` 之后 `PostLoadEntityScan()`，然后 `while FindEntityByClassname("func_nav_attribute_region") → AcceptInput("ApplyNavAttributes")`，再对 `point_nav_attribute_region` 做一遍。
- **时序（开图）**：`CServerGameDLL::ServerActivate`（`gameinterface.cpp:1321-1368`）→ 实体 `Activate()` 循环（`1332-1344`）→ `IGameSystem::LevelInitPostEntityAllSystems()`（`1346`）→ `TheNavMesh->Load()`（`1357-1360`，内部调用 PostLoad → 涂位）→ `TheDirector->OnMapLoaded()`（`1363`）→ `CDirector::OnMapLoaded`（`director.cpp:5860`）→ `TheNavMesh->OnServerActivate()`（`5865`）→ `TerrorNavMesh::OnServerActivate`（`terrornav.cpp:2857`）→ `InitializeCheckpoints()`（`2872`）。
- 因而：**PostLoad 的涂位早于 checkpoint 收集**，运行期补位是源码支持的；`CFuncNavAttributeRegion::Spawn` 的即时涂位（`terrornav.cpp:6086-6094`）在开图时 `IsLoaded()` 为 false 不会执行，但不影响（有 PostLoad 兜底）。
- 补位的**前提**仍是几何重叠：region 必须包住 nav 面积（region.hi.z ≥ 地板 + 0.03125，留余量 ≥ +2 更稳）。`coord2map.mjs:7537` 已经把实验模式改成 `_clAttrTop = z0 + 24 + 64 = z0 + 88`（box z=[416,504]），则 `504 ≥ 440.03125` 成立，`IsOverlapping` 真；`ClipRayToEntity` 的 ray 盒就是 areaExtent `[440.03,441.03]`，被 region 实体实体（solid，`6106` 临时去掉 NOT_SOLID）完全包含 → 预期 `tr.startsolid=true` → OR 0x800/0x2000。
- ⚠ 版本差提示：本地源码是 2009 快照；现版 L4D2 的 `server.dll` 可能有改动（VDC `func_nav_attribute_region` 页面（2026-12-29 抓取）称 "attributes are automatically applied after this entity spawns in, which is also every new round"，比 2009 源多一层"每回合再涂"）。但 2009 源的 PostLoad 兜底与官方 nav 自带 CHECKPOINT 的事实足够支撑结论；进游戏实测仍是最终裁决。
- ⚠ 现快照：`_r676_work\vmf\city_c1.vmf`（12:55 生成）里的 `attr_checkpoint_room`/`attr_nomobs_room` bbox 仍是 `[416,440]`（旧 `_clAttrTop`），**未吃到 `coord2map.mjs:7537` 的 z0+88 修正**；`_r676_work\logs\r676_nav_patched_city_c1.nav` 里的 0x2800 是人工 patch 的单个 25×25 面（详见 §3.5）。

**信心评分：**
- "官方静态 nav 确实带 CHECKPOINT 位"：10/10（实测官方文件）。
- "本地旧生成 nav 为 0 的根因 = region 顶面=地板顶面 与 nav 面积 0.03125 间隙 → IsOverlapping 假"：8.5/10（VMF 实测 + nav 实测 + 源码逻辑完全自洽；未进游戏调 debug overlay 直接看）。
- "PostLoad 运行期补位存在且早于 InitializeCheckpoints"：9/10（源码/时序明确；2009 快照 vs 现版 DLL 有版本差风险，折减 1）。
- "当前代码 z0+88 能刷到 0x800"：8/10（纯几何推断；未实测）。

---

## 3. 现有生成器问题评估 + 逐边唯一 landmark 命名方案

### 3.1 每图两个同名 `checkpoint_landmark`（非实验默认模式，`coord2map.mjs:7499-7501`）

源码里所有用到 `info_landmark` 的地方都是**按名字查实体**，GEntList 的 `FindEntityByName` 语义是"返回首个匹配"（源码内多处同法使用：`changelevel.cpp:73/502/633/1188`、`checkpoint.cpp:937`、`director.cpp:4419`）。两个同名 marker 的后果：

| 使用点 | 源码 | 后果 |
|---|---|---|
| 记录旧锚点 | `changelevel.cpp:632-641` | 取到最先创建的那个（起点屋 marker），而非出口屋，`s_landmarkPosition` 错房间 |
| 新图偏移 | `changelevel.cpp:70-80` | `offset = 新图首个 marker(起点屋) − 旧图首个 marker(起点屋)`，玩家/物品落点偏移失真（若起点屋相对坐标差异大 → 落出可行走区，由 `GetSafeSpawnPos` 兜底但可能离原意很远） |
| 新图初始 checkpoint | `checkpoint.cpp:933-947` | 用"起点屋 marker"选 checkpoint，虽常凑对，但若首个 marker 不是想要的则错 |
| 存档 PVS 锚 | `changelevel.cpp:1188-1190` | `UTIL_EntitiesInPVS` 以错房间为 PVS 起点 → 漏存出口屋武器/刷新点 |
| Activate 警告 | `changelevel.cpp:497-511` | 检查的是首个同名 marker 是否嵌入实体，可能报假警告/漏真警告 |
| 导航种子 | `terrornav.cpp:5662-5692` | 两个 marker 各自成为 WalkableSeed，仅影响 nav_generate 种子，无 gameplay 副作用 |

### 3.2 点 `info_changelevel` 无 map/landmark（旧默认桩，`coord2map.mjs:7509-7514`）

- `InfoChangelevel::Spawn()`：`m_mapName == ""` → `Msg("an info_changelevel doesn't have a map")` + `UTIL_Remove(this)`（`changelevel.cpp:172-177`）；map==当前图 → remove（`179-184`）；`m_landmarkName==""` → remove（`186-191`）。navgen 日志 `reports\navgen_city_c1_20261228-191104.log` 第 58-59 / 171-172 行确有该 Msg（两次，对应两张 navgen 图/两遍加载）。
- 无刷体模型：`InitTrigger()` 的触发体积来自 `SetModel(GetModelName())`（`triggers.cpp:323-337`），点实体无 model → 无碰撞盒 → 不可能被 touch。
- 因此它**从未参与过任何换关**，也不在 PostCustomAnalysis 扫描结果里（实体已被移除，且点 AABB 无面积）。

### 3.3 逐边唯一命名方案 vs 源码

结论：**与源码一致（9.5/10）**。理由链：

1. 源码只要求"同一字符串在相邻两图都存在"：旧图 `StartChangeLevel` 在旧图按名取锚点（`632-641`），新图 `GetTransitionedLandmarkOffset`/`GetInitialCheckpoint` 在新图按同名取锚点（`70-80`、`checkpoint.cpp:933-937`）；`SaveEntities`/`Activate` 都在**当前图**按名找。官方 VMF 交叉验证：`deadline01` 出口与 `deadline02` 入口都是 `landmark_manager` 且**坐标相同**；`tutorial05` 出口与 `tutorial05_part2` 入口都是 `landmark_tutorial` 且坐标相同。
2. 方案在 `city_c1/c2/c3` 三关链下逐关展开：
   - `city_c1`：起点 `landmark_city_c1`（无人引用也无妨）；出口 `landmark_city_c2`；`info_changelevel.map=city_c2, landmark=landmark_city_c2`。
   - 换图瞬间：旧图(`city_c1`) `s_landmarkPosition = 旧图 landmark_city_c2（出口屋）`；新图(`city_c2`) `FindEntityByName("landmark_city_c2")` 命中 `city_c2` 起点屋的 `landmark_city_c2`；`offset = 新起点锚 − 旧出口锚`，与官方"同坐标锚点 offset=0"是同一机制，只是这里 offset 非 0（预期行为：玩家/物品相对锚点的相对位置保留）。
   - `city_c2` 内两个 marker 名字不同（`landmark_city_c2` / `landmark_city_c3`），单图内不重名 → §3.1 的首个匹配问题消失。
   - 末关 `city_c3`（`Next=''`）：`isRescue=true` 分支 `landmark_${_clNextMap || "end"}` = `landmark_end`；无 `info_changelevel`（`_clHasNext=false`；`_clOfficialClMode=false`，走旧的 EndGame 触发链，`coord2map.mjs:7792-7818`）。首关起点 marker 不被任何 changelevel 引用，用作 AddWalkableSeeds 种子与（无 transition 时）无碍。
3. 命名前提核对：`build_type_campaign.ps1:672-674` 中 `Name="${Base}_c1"`、`Next="${Base}_c2"` 等严格逐字传递，`--next-map` 与 `opt.name` 同源同大小写（`coord2map.mjs:1221` 附近传参）→ 两侧字符串必然一致。潜在风险仅在于手工单图调用时 `--name` 与前一关的 `--next-map` 不一致（名字对不上 → `GetTransitionedLandmarkOffset` 新图查不到 → offset = `0 − 旧锚点` ≈ 巨大错误偏移；且 `GetInitialCheckpoint` 的 `Assert(landmark)`/`DevWarning("Most gross danger!...")` 会打日志）。建议构建脚本对每关 `--name`/`--next-map` 做一致性断言。
4. 额外发现（小项）：`rescue_room` 是终点屋（isRescue 恒 true）里的第三个 `info_landmark`（`coord2map.mjs:7630-7633`），名字不与逐边命名冲突，仅多一个 WalkableSeed；但若地图 `opt.name` 恰为 `rescue_room` 则重名（实际不会）。另终点屋与起点屋的 checkpoint 门目前**同名 `checkpoint_entrance`**（`7591`）；官方出口门名是 `checkpoint_exit`。名字仅被 `props.cpp:6689`（`DoorUnlockedFilter` 对 `checkpoint_exit` 永远可见）与 `terrornav.cpp:3952`（调试打印）引用；`IsCheckpointExitDoor()` 实际按 `m_hasUnlockSequence` 判（`props.cpp:8001-8004`），所以重名不致命，但建议终点门改为 `checkpoint_exit` 以贴近官方并避免 `FindByName` 二义。

### 3.4 R676 实验 VMF 实测（city_c1 / city_c2，`_r676_work\vmf` 12:55 快照）

| 实体 | city_c1 实测 |
|---|---|
| `info_landmark` | `landmark_city_c1` @(-1133.86,-496.58,448)（起点屋，z=z0+32）；`landmark_city_c2` @(3695.38,126.8,448)（终点屋）；`rescue_room` @(3695.38,126.8,576) |
| `info_changelevel`（brush） | `checkpoint_changelevel_city_c2`，map=city_c2，landmark=landmark_city_c2，bbox x[3507.4,3883.4] y[-61.2,314.8] z[440,584]（376×376×144，内缩 12u；底面=地板顶 440，顶 z1-24） |
| `func_nav_attribute_region` ×4 | 起点屋两件 + 终点屋两件（2048 / 8192），bbox z 均 [416,440]（旧 flush 顶，见 §2.3 提醒） |
| `prop_door_rotating_checkpoint` ×2 | 两屋同名 `checkpoint_entrance`；起点 (-1161.86,-688.58,492.67)，终点 (3667.38,-65.2,492.67)，yaw 270 |

覆盖范围核对：官方 brush 约占房间可走空间（272×352×85 / 224×368×128），生成器 376×376×144 对 400×400×168 的屋（内缩 12u）比例相当，能罩住整屋地面；landmark 在刷体内且 z=448=地板顶 440 上方 8u（官方 deadline01 为 8u、tutorial05 为 64u）→ 满足 `Activate` 的"非嵌入"常识位置，但仍需运行时 `GetClusterForOrigin>=0` 实测。

### 3.5 当前 R676 人工 patch nav 的残留风险（实测数据）

`_r676_work\logs\r676_nav_patched_city_c1.nav`（对照 `audit_r676_room_areas_r676.py`）：

- 终点屋地面（z 400~500）8 个 nav 面：304(250×275)、1043(100×225)、12643(175×75)、1598(75×75)、2630(100×50)、12641(50×25)、12635(25×25) 全为 0x0；只有 **12644（25×25, 0x2800）** 一个带 CHECKPOINT。并集 extent xy=[3525,-75]–[3875,300]（350×375）。
- 后果（全部按源码阈值算）：
  1. 幸存者"在区内"要求 `GetLastKnownArea()` 带 SPAWN_CHECKPOINT（`changelevel.cpp:299`）。站到屋里其它 7 个面（占房间 99% 面积）→ 判 `m_isSurvivorOutside=true` → 永不触发。
  2. 12644 面 extent 对角线 `√(25²+25²)=35.36`；该面中心到 info_changelevel 中心 (3695.4,126.8,512) 距离 204.5 → `OnRoundRestart` 的 `UTIL_FindEntityByClassnameNearest(..., dist=35.36)` 找不到 → `m_outwardFacing=false`（`checkpoint.cpp:178-186`）→ `GetLastCheckpoint()` 为 NULL（`908-919`）。若改成整屋 8 面全打：extent 对角线 513、中心到 changelevel 15u → `outwardFacing=true`。
  3. 门归属刚好踩线：checkpoint 门 origin (3667.38,-65.2,492.67) 距 extent x 左缘 3675 仅 7.62u（≤50 slop 内），z 范围 [435-50, 435+72]=[385,507] 与门 bbox z[~439.7,~545.8] 有交集 → 能抓进门；但只是"刚好"，整屋打位后余量充足。
  4. 起点屋目前 0 个 CHECKPOINT 面 → 新图 `GetInitialCheckpoint()` 只能命中终点屋或返回错误；官方 `deadline02.nav` 起点屋是有 `PLAYER_START|CHECKPOINT` 的。
- 另有 `city_c1` 起点屋 patched nav 的 CHECKPOINT 数=0（全 nav 合计只有 1），起点 checkpoint 缺失。

**信心评分：9/10**（数值均由脚本从现成 nav 计算；源码阈值逐条对照）。

---

## 4. 源码证据与失败风险评分表

### 4.1 info_changelevel 刷体覆盖范围

| 要求 | 源码证据 | 生成器现状 | 信心 |
|---|---|---|---|
| 必须是 brush（`SOLID_BSP`+trigger 模型） | `InfoChangelevel::InitTrigger`（`triggers.cpp:323-337`）；`InfoChangelevel::Spawn` 调 `InitTrigger()`（`changelevel.cpp:195`） | `doc.brushEntity info_changelevel`（`coord2map.mjs:7520-7525`）✓ | 10 |
| map 非空且≠当前图；landmark 非空 | `changelevel.cpp:172-191` | 传 `_clNextMap` / `_clLandmarkName` ✓ | 10 |
| 覆盖所有存活、非 ghost、非 NOCLIP 幸存者的碰撞盒 | `changelevel.cpp:264-316` | 罩整屋（376×376×144），足够 ✓ | 9 |
| 刷体中心须靠 CHECKPOINT 区 ≤1000u | `checkpoint.cpp:864-884`；`changelevel.cpp:362` | 屋心在屋内 ✓（整屋打位后 15u） | 9 |
| 生成期把重叠 nav 面打 CHECKPOINT | `terrornav.cpp:4855-4863`（+`4527-4540` 需 HasNodes） | 仅当在 VMF 有实验 brush 且**重跑 nav_generate**，或运行期靠 region 补位（需 z 修正） | 9 |
| 最近 info_changelevel 距 checkpoint 中心 ≤ extent 对角线（否则 outwardFacing=false） | `checkpoint.cpp:178-186` | 25×25 patch 下 **否**（204.5>35.36）；整屋打位后 是（15<513） | 9 |

### 4.2 门归属（哪个 checkpoint 认哪扇门）

| 规则 | 源码证据 | 含义/风险 | 信心 |
|---|---|---|---|
| 门枚举 = checkpoint nav extent 外扩 `slop=50`（xy/z 均 ±50）、顶 `+HumanHeight(72)` 的 AABB 与 `prop_door_rotating_checkpoint` 且 `m_takedamage==DAMAGE_EVENTS_ONLY` 的实体 | `checkpoint.cpp:190-209` | 门必须在 extent+50u 内。生成器门铰链贴墙，若 CHECKPOINT 只是小块或门离 nav 面远（>50u）→ 收不到门 | 9 |
| 一扇门可被多个 checkpoint 同时认领（只要各自 extent+50 罩到）；同一门的开/关会通知最近 2000u 的 `info_changelevel`（`FindEntityByClassnameNearest`） | `checkpoint.cpp:200-208`；`props.cpp:8170-8215` | 起点屋门与终点 info_changelevel 若 <2000u，开起点门会置 `m_isDoorOpen=true` 并触发一次 `UpdateChangelevel`（屋里没幸存者时不会换图）；若起点 checkpoint 也收同一门，关门可能提前触发判定。当前 city_c1 实测两门距 info_changelevel ~5km，安全 | 8 |
| 门必须有闭合状态；`AreAllDoorsClosed()` 在 0 扇门时直接返回 false | `checkpoint.cpp:626-642`；`changelevel.cpp:365,412-415` | **0 扇门或任一门开着 → 永远卡住不换图**。门的开合由玩家行为决定：进门后必须关门/初始 `m_bForceClosed=true` 会自动关 | 9.5 |
| 门开锁机制 | `props.cpp:8058-8080`（Spawn 时 `m_takedamage=DAMAGE_EVENTS_ONLY`、`m_bForceClosed=true`；有 unlock 动画则初始 Locked）；`5569-5581`、`8084-8180`（幸存者 +use 解锁，`UnlockThink` 到点把 `m_takedamage = DAMAGE_YES` 8173） | 一旦幸存者解锁过终点门，门的 `takedamage` 变 DAMAGE_YES；若之后发生 **round restart**，`OnRoundRestart`/`InitializeCheckpoints` 重跑时该门不再满足 `==DAMAGE_EVENTS_ONLY` → 门列表可能为空 → `AreAllDoorsClosed` 永远 false。属低概率边缘（依赖模型带 ACT_DOOR_ANIMTOUNLOCK + 回合重启时机） | 7.5 |
| 门是否 "出口门" | `props.cpp:8001-8004` `IsCheckpointExitDoor() = m_hasUnlockSequence`（非按名字） | 生成器用 `checkpoint_door_-02.mdl`；需实测该模型是否有 unlock 序列以确认"终点门锁不锁"行为；命名不影响判定 | 7.5 |

### 4.3 失败风险清单（全部有源码行）

| 风险 | 触发条件 | 结果 | 源码 | 信心 |
|---|---|---|---|---|
| 僵尸在区内 | 任一 TEAM_ZOMBIE（含 NextBot 普通/特感 AI）`IsTouching` 且站在 SPAWN_CHECKPOINT 面 | `m_isZombieInside=true` → 不换图（等待离开） | `changelevel.cpp:319-327, 359`；`functorutils.h:303-340` | 9.5 |
| 门开着 / 无门 | `AreAllDoorsClosed()` false（开门、或 extent+50 内没有合法 checkpoint 门） | `m_isDoorOpen=true` → `UpdateChangelevel` 直接 return（无门=永久卡） | `checkpoint.cpp:626-642`；`changelevel.cpp:365,412-415` | 9.5 |
| 缺席幸存者 | 任一存活非 ghost 幸存者不在触发体内、或身处 NOCLIP、或其 lastKnownArea 不含 SPAWN_CHECKPOINT | `m_isSurvivorOutside=true` → 不换图（语音提示） | `changelevel.cpp:297-315,417` | 9.5 |
| 区内无人类 | 只有 bot 在区内（且不是全 bot 队） | `m_isSurvivorInside` 不置位 → 永不 `StartChangeLevel` | `changelevel.cpp:304-309,359` | 9 |
| 无 CHECKPOINT 区/刷体中心离太远 | nav 无 0x800（旧生成/未修正）或 `GetCheckpoint(WorldSpaceCenter())` 到 ±1000 内都找不到 | 同上无触发 | `checkpoint.cpp:864-884`；`changelevel.cpp:362` | 9 |
| 区域仅小块（25×25） | 见 §3.5 | 99% 站位判 outside + outwardFacing=false | 上述 + `checkpoint.cpp:178-186` | 9 |
| `changelevel_inhibit` 1 / `nav_edit` 1 | StartChangeLevel 早退 | 不换图（仅录制/编辑） | `changelevel.cpp:617-624` | 10 |
| 过渡被 `IsTransitionAllowed()` 拒 | challenge mode | `443` 前不启动 | `changelevel.cpp:440-441` | 7 |
| landmark 名字在新图不存在 | 命名不一致（手调 `--name`/`--next-map` 错配） | offset 巨大错位、玩家落点错；`checkpoint.cpp:942` DevWarning | `changelevel.cpp:70-80`；`checkpoint.cpp:933-943` | 8.5 |
| landmark 在实体里 | landmark 原点所在 cluster<0 | 警告 "will break level transitions!" | `changelevel.cpp:497-511` | 8 |

**综合信心评分：8.5 / 10**（VMF、源码、官方 nav、本地 nav 互为交叉验证；扣分点：2009 源码快照与现版 L4D2 server.dll 可能存在实现差异（如 func_nav_attribute_region 每回合重涂），且本轮未进游戏实测。）

---

## 5. 子代理建议（按"用户要求 / 源码依据 / 子代理建议"分开标注）

> 以下均为**子代理建议**，技术裁定归主代理。

1. **CHECKPOINT 面要覆盖整间终点屋地面（8 个面），并补起点屋**：
   - 依据：`changelevel.cpp:297-315` 要求每个存活幸存者 lastKnownArea 都带 0x800；`checkpoint.cpp:178-186` 的 outwardFacing 距离阈值 = extent 对角线；官方 `deadline02.nav` 起点屋有 `PLAYER_START|CHECKPOINT`。
   - 建议：nav 打位时按"房间 bbox 内 z 带 400~500 的 8 个面全打 0x2800"，而不是只打门口 25×25；并给起点屋同样打 0x2800（加 PLAYER_START 更贴近官方）。
2. **优先修几何让运行期自动补位，而不是手改 nav**：
   - 依据：`terrornavfile.cpp:402-414` PostLoad 涂位 + `terrornav.cpp:6117` `IsOverlapping`。
   - `coord2map.mjs:7537` 已把实验模式 region 顶面抬到 `z0+88`（= z0+24+64），但 `_r676_work\vmf\city_c1.vmf`（12:55）里还是 `[416,440]`。**需重新生成 VMF/BSP**（并在同一张图实测 nav 的 spawn_attr 是否出现 0x2800；可用本轮 `nav_spawn_attr_audit_r676.py` 复测）。
   - 注意：PostCustomAnalysis 的 info_changelevel 涂位只在 `nav_generate` 阶段发生（`nav_generate.cpp:3865`）；运行期补位只认 `func_nav_attribute_region`（`terrornavfile.cpp:404`），两者几何独立。
3. **终点门 targetname 改 `checkpoint_exit`**（起点保持 `checkpoint_entrance`），与官方一致（`l4d_deadline01.vmf:10835`），避免同名门（`coord2map.mjs:7591` 现在两屋都写 `checkpoint_entrance`）；并确认 `checkpoint_door_-02.mdl` 的 unlock 序列存在与否，决定终点门初始是否锁定、以及 unlock 后 `m_takedamage` 变为 `DAMAGE_YES` 的边缘风险（`props.cpp:8173`）。
4. **构建脚本加一致性断言**：每关 `--name` 与上一关 `--next-map` 必须逐字相等；单图手调时显式传 `--next-map` 并核对（`build_type_campaign.ps1:672-674`）。
5. **实测验证建议（进游戏时）**：
   - `nav_show`/`nav_show_attributes` 目视确认终点屋整屋 CHECKPOINT 位；
   - 用 `showtriggers` 看 info_changelevel 刷体是否罩住整屋；
   - 踩进终点屋关门后看是否换来 `city_c2`；到 `city_c2` 后看是否生成在起点屋（offset 正确）；
   - 注意源码时序里 `m_isActivated=true` 后要等 `ChangeLevelPauseInterval` 才真正 `ChangeLevelNow`（`changelevel.cpp:698-727`），期间若门被再次打开 `OnCheckpointDoorOpened` 只置 `m_isDoorOpen=true` 但 `m_isActivated` 已置位不会撤销，表现为延迟后仍换图——实测如遇到"门开门又自动换了"可回溯此处。

---

## 附录 A：本轮只读产物（均在 `D:\L4D2_Work\_r676_study\`）

| 文件 | 用途 |
|---|---|
| `R676_学习报告_检查点换关源码核实与生成器评估.md` | 本报告 |
| `sources_r676.json` | 来源清单（本地路径+行号 / 网页 URL / 证据摘要 / 信心评分） |
| `nav_spawn_attr_audit_r676.py` | 只读统计 .nav 的 spawn_attr 位（0x800/0x2000…），可复测 |
| `vmf_checkpoint_extract_r676.py` | 只读抽取 VMF 的 info_changelevel/info_landmark/门/attr 区域并算 brush bbox |
| `official_deadline01_checkpoint.json` / `official_tutorial05_checkpoint.json` | 官方 VMF 抽取结果 |
| `gen_city_c1_r676_checkpoint.json` / `gen_city_c2_r676_checkpoint.json` | R676 生成 VMF（12:55 快照）抽取结果 |
| `audit_attr_region_vs_nav_r676.py` | R667/R668 attr region 与 nav 面重叠核对脚本 |
| `audit_r676_patched_room_r676.py` / `audit_r676_room_areas_r676.py` | R676 patched nav 终点屋面清单与距离/对角线计算 |
| `peek_nav_area_fields_r676.py` / `check_nav_header_mtime_r676.py` | 辅助探查脚本 |

## 附录 B：关键源码/文件路径速查

- 旧源根：`D:\L4D2_Work\l4d2_src\l4d2_src-main\`
  - `game\server\terror\changelevel.cpp`（核心换关）
  - `game\server\terror\checkpoint.cpp`（checkpoint zone/门/初始 checkpoint）
  - `game\server\terror\terrornav.cpp`、`terrornav.h`、`terrornavfile.cpp`（nav attribute / 保存 / PostLoad）
  - `game\server\terror\playerchangelevel.cpp`（玩家存档与恢复）
  - `game\server\terror\director.cpp`（OnMapLoaded / DirectorChangelevel / 转场清理）
  - `game\server\terror\functorutils.h`（ForEachActor 含 NextBot）
  - `game\server\gameinterface.cpp`（ServerActivate 时序）
  - `game\server\triggers.cpp`（CBaseTrigger::InitTrigger）
  - `game\server\props.cpp`（checkpoint 门实体/开关事件/归属）
  - `game\server\nav.h`（Extent::IsOverlapping）
  - `game\server\nav_generate.cpp:3865`（PostCustomAnalysis 唯一生成期调用点）
- 官方 VMF：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\sdk_content\DeadLine2\mapsrc\l4d_deadline01.vmf`、`...\mapsrc\Your_First_L4D_Level_Tutorial\tutorial05_complete.vmf`、`l4d_deadline02.vmf`、`tutorial05_part2_complete.vmf`
- 官方 NAV：`...\sdk_content\DeadLine2\maps\l4d_deadline01.nav`、`l4d_deadline02.nav`
- 现版 FGD：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd`（L328/L330 spawnflags 2048/8192）
- 生成器/构建：`D:\L4D2_Work\repo\tool\coord2map.mjs`、`D:\L4D2_Work\repo\tool\build_type_campaign.ps1`、`D:\L4D2_Work\repo\tool\nav_parser.py`
- 本轮只读参照的运行期产物：`D:\L4D2_Work\_r676_work\vmf\city_c1.vmf`、`city_c2.vmf`、`D:\L4D2_Work\_r676_work\logs\r676_nav_patched_city_c1.nav`、`D:\L4D2_Work\_r667_work\out_r667\city\city_c1.nav`、`D:\L4D2_Work\_r668_work\out_r668\highrise\highrise_c1.nav`（均未改动）

## 网页来源 URL（2026-12-29 实际抓取核实）

- https://developer.valvesoftware.com/wiki/Info_changelevel
- https://developer.valvesoftware.com/wiki/Func_nav_attribute_region
- （沿用 R675 已核实的 VDC 页面：Level_Transitions / Trigger_changelevel，本轮未重复抓取）