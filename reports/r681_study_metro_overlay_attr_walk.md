# R681 只读学习报告：metro_c1 / c2 / c3 的 checkpoint overlay、属性区擦边与真实走图预判

> 性质：**只读学习**。本报告未启动游戏、未编译、未改仓库 / autopilot / STATE / QUEUE、未提交 git。
> 输入（全部只读）：
> - 源码：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\`（路径与行号见文内）
> - 地图：`D:\L4D2_Work\_r680_work\out_r680\metro\metro_c{1,2,3}.{vmf,nav,bsp}`
> - 对照审计：`D:\L4D2_Work\_r680_study\metro_checkpoint_audit_r680.json`
> - 本次计算脚本：`D:\L4D2_Work\_r681_study\audit_metro_r681.py`
> - 本次计算结果（所有数字的落盘依据，UTF-8 JSON）：`D:\L4D2_Work\_r681_study\metro_study_r681.json`
> - 运行命令：`python D:\L4D2_Work\_r681_study\audit_metro_r681.py`（本报告所有数字均可在该 JSON 中逐项复核）
>
> 标注约定：**[源码]** = 已在源码核对；**[脚本计算]** = 由 `audit_metro_r681.py` 对 VMF/NAV 计算并落盘 JSON；**[推断]** = 基于源码/数据的合理推断，已在“置信度”处单列。

---

## 0. 结论速览

1. **overlay 的来源与预期文本**：`z_checkpoint_debug 1` 在每帧 `TerrorNavMesh::Update → UpdateCheckpoints → Checkpoint::Update` 中绘制（`terrornav.cpp:4242-4248`，`checkpoint.cpp:839-846`、`375-438`）。三图共 6 个 checkpoint zone，预期文本只有 4 种字符串：
   - c1 起点 `UNUSED NO ZOMBIES`；c1 终点 `UNUSED NO ZOMBIES OUTWARD`；
   - c2 起点 `UNUSED NO ZOMBIES`；c2 终点 `UNUSED NO ZOMBIES OUTWARD`；
   - c3 起点 `UNUSED NO ZOMBIES`；c3 终点 `UNUSED NO ZOMBIES`（无 `OUTWARD`）。
   - 起点 zone 在“全员进入过、随后全部离开”后会翻成 `UNUSED OPEN TO ALL`；终点（outward）不会翻；`USED` 在本战役链中正常不出现（本链 landmark 不是 `"."`）。
   - **新发现**：c3 终点属性区 Z 上界 `-748` 比 nav 地板 `-747.96875` 低 `0.03125u`，导致房内地板区（3799、12 等）没被涂上；end zone 只剩门外坡道 **1 个 area 3798**（见 §2.5）。

2. **属性区擦边**：3 图各 2 个房间 × 2 个同 bbox 实体（checkpoint / nomobs）共 12 个 `func_nav_attribute_region`。每图 4 个属性区实体对 nav 文件“重涂”结果与文件内已烘焙 `spawn_attr` **mismatch=0**。真正擦到房门外小 area 的共 **6 个 area**（每个被同房 2 个实体各命中 1 次）：
   - 门外擦边 ≤5u（1 个）：c1 start `2247`（overhang 1.68u）；
   - 门外擦边 >5u（5 个）：c1 end `411`（73.99u）、c2 start `1287`（22.38u）、c2 end `3573`（39.97u）、c3 start `1568`（15.02u）、c3 end `3798`（37.06u）。
   - **不会实际早触发切图**：c1 `411`、c2 `3573` 虽然站在其上用玩家 16u 半宽可触及 `info_changelevel` 触发盒，但关门时门碰撞把玩家中心挡在触发带外 **8.0u**（带宽外沿离门原点只有 6.99u/12.0u，而玩家中心需离门 ≤-20u，见 §2.4）；门开时 `m_isDoorOpen=true` 阻止切图；c3 的 `3798` 碰到的是旧链 `finale_end_trigger`，旧链本来就先 EndGame（§3.4）。
   - **未破 zone**：所有被涂 area 都落在各图既有的 2 个连通 zone 内，没有把门外小 area 切成额外 stray zone；唯一“只有 1 个 area 的 zone”是 c3 end（原因见 §2.5 的 Z 高度问题，不是擦边导致）。

3. **真实走图（W+鼠标+E）预判**：在新 nav 上按中心点最短路（Dijkstra），
   - c1：start area `13` → goal area `11`，hops=**65**，中心距路径长 **10492.8u**（直线 7311u），单步中心 dz 最大 `+11 / -16.5u`，sloped/stairs 38、narrow(≤50u) 30、crouch 0；路径区域 `13 → 2243 → 2246 → 2247 → 506 → … → 411 → 3498 → 11`；
   - c2：start `12` → goal `13`，hops=**74**，长 **10830.9u**（直线 7289.1u），dz `+16.5 / -11u`，sloped 32、narrow 37；头 `12 → 1288 → 1287 → 160`，尾 `… → 3575 → 3574 → 567 → 3573 → 3571 → 13`；
   - c3：start `14` → goal `12`，hops=**71**，长 **10318.2u**（直线 7277.1u），dz `+12 / -11u`，sloped 36、narrow 36；头 `14 → 1569 → 1568 → 289`，尾 `… → 3804 → 3805 → 456 → 3798 → 3799 → 12`。
   - 全程无 crouch area、无 ladder；门只有起终点 `checkpoint_entrance / checkpoint_exit` 与路径相关（另有 `metro_keydoor_*` 在 z=-316 上层、电梯门离中心线 ≥120u，见 §3.5）。
   - **c3 在到达终点门之前就会 EndGame**：`finale_end_trigger` 在路径第 67 段（`3805 → 456`，t=0.171，距起点 9973.3u）就被玩家半宽 16u 触碰；玩家中心约在 `y≈2821`（area 3805 顶缘），而在 `checkpoint_entrance`（origin y=2945.06、房墙 y=2937.06）之前约 **116u**，所以 c3 终点门无需打开，也来不及交互。
   - **BOT 风险**：c1/c2 的 end zone 含门外小 area（411/3573），bot 一踏上就算 “ReachedCheckpoint” 并 `SurvivorLegsWait`；门开着时若 bot 离门 <150u 会移向 `GetAreaFarthestFrom(door)`（c1→area 3949，c2→area 855）；门关了而 bot 还在门外会让 `m_isSurvivorOutside=true` 卡住切图，必须重开门或把人/bot 带进来（§3.6）。
   - **可控测试口径**：先确认 `console.log` 无报错再开始键控；不用 `setpos/noclip`；`z_checkpoint_debug 1`；按“站位—看文本/颜色—关门—等 0.5+8s 切图”的验收清单逐图执行（§3.7）。

---

## 1.① `z_checkpoint_debug 1` overlay：源码路径、坐标/可见条件与三图预期 zone 文本

### 1.1 源码调用链（[源码]）

| 步骤 | 位置 | 说明 |
|---|---|---|
| ConVar 定义 | `game\server\terror\checkpoint.cpp:25` | `ConVar ZombieCheckpointDebug( "z_checkpoint_debug", "0" );` — **无 `FCVAR_CHEAT`**，控制台直接 `z_checkpoint_debug 1` 即可（不必依赖 `sv_cheats`；测试脚本仍常一起给 `sv_cheats 1`）。 |
| 每帧入口 | `game\server\terror\terrornav.cpp:4242-4248` | `TerrorNavMesh::Update()` 调 `CNavMesh::Update()` 后调 `UpdateCheckpoints()`。 |
| 遍历 checkpoint | `checkpoint.cpp:839-846` | `for ( i in m_checkpoints ) checkpoint->Update();` |
| 绘制主体 | `checkpoint.cpp:375-438` | `if ( ZombieCheckpointDebug.GetBool() ) { … }` 整段在 `TheDirector->IsInTransition()` 早退（440-443）**之前**，所以即使过渡中（只要 checkpoint 对象还在）也会尝试发 overlay。 |
| 状态更新 | `checkpoint.cpp:445-462` | 仅对 `m_disablingDoors && !m_outwardFacing` 的 zone 统计区内存活 survivor；`m_allSurvivorsInside=true` 条件：`survivors.m_count && survivors.m_count == UTIL_HumansOnTeam(TEAM_SURVIVOR, IS_ALIVE)`；计数归 0 且 `m_allSurvivorsInside` 才调 `OnCheckpointLeft`（`checkpoint.cpp:467-483`），后者把 `m_disablingDoors=false` 并对门 `CheckpointDisable(false)`。 |
| 统计口径 | `checkpoint.h:79-113` | `CheckpointSurvivorCount` 遍历“存活 + TEAM_SURVIVOR + `GetLastKnownArea()` 有 `SPAWN_CHECKPOINT` + `m_checkpoint->ContainsArea(lastArea)`”的玩家并 `++m_count`。**包含 bot**。 |
| zone 生成 | `checkpoint.cpp:777-816` | `InitializeCheckpoints`：文件顺序里所有 `spawn_attr & SPAWN_CHECKPOINT(0x800)` 且非退化的 area 作为种子；每个种子用 `SearchSurroundingAreas( area, center, collector )`（`nav_pathfind.h:593-663`，沿传出连接泛洪，`INCLUDE_BLOCKED_AREAS` 类标记）扩展出连通集合，再合并重叠 extent；每个集合生成一个 `Checkpoint`。本次脚本按同规则模拟（先 `InputApplyNavAttributes` 再连通 `0x800` 组件），与 nav 文件已烘焙属性交叉验证 **mismatch=0**（见 §2.2）。 |
| 轮次重置 | `checkpoint.cpp:170-252` | `OnRoundRestart()`：`m_respawnedSurvivors=false; m_disablingDoors=true; m_allSurvivorsInside=false;` 清空门表；`diag = hi.DistTo(lo)`；用 `UTIL_FindEntityByClassnameNearest("info_changelevel", center, diag)` 找最近 changelevel；`m_outwardFacing = (info && info->IsValidChangelevel())`；以 `mins=lo-(50,50,50)`、`maxs=hi+(50,50,72)`（`slop=GenerationStepSize*2=50`，`nav.h:21` 定义 `GenerationStepSize=25`）枚举 `prop_door_rotating_checkpoint`（`m_takedamage==DAMAGE_EVENTS_ONLY` 且 classname 匹配），收入 `m_propDoors` 并 `CheckpointDisable(true)`；另做 ammo spawn / spawn area 选择。 |

### 1.2 overlay 画了什么（[源码]，`checkpoint.cpp:377-437`）

- 每个 checkpoint 的每扇门：`NDebugOverlay::Cross3D( door->WorldSpaceCenter(), 10, 255,255,255, true, 0.1f )`（白色十字标门中心，line 384）。
- 每个 area（`m_areas`）：若该 area `IsOverlapping( door->WorldSpaceCenter() )` 则跳过，否则 `area->Draw()`（line 388-409）。`TerrorNavArea::Draw()`（`terrornav.cpp:739-756`）：`NavFogEdit` 为真走 `DrawFog`；`ZombieNavDebug==false` 时走基类 `CNavArea::Draw()`；若 `ZombieNavDebug==true` 则此函数不画（依赖 `ZombieNavDebug` 开关，不依赖 `z_checkpoint_debug` 之外的绘制条件即可忽略——测试主要看文字/白框/门颜色）。
- **文本**（line 411-422）：
  - 内容格式 `"%s %s"`：`m_respawnedSurvivors ? "USED" : "UNUSED"` + 空格 + `m_disablingDoors ? "NO ZOMBIES" : "OPEN TO ALL"`；若 `m_outwardFacing` 追加 `" OUTWARD"`。最大缓冲 64 字节。
  - **坐标**：`(m_extent.lo + m_extent.hi)/2 + Vector(0,0,10)`，即 zone 的 AABB 中心正上方 10u；`NDebugOverlay::Text( origin, text, false, 0.1f )`（**bViewCheck=false**）。
- **白框**（line 424-425）：`slop = GenerationStepSize = 25`；`NDebugOverlay::Box( vec3_origin, m_extent.lo + Vector(-25,-25,-25), m_extent.hi + Vector(25,25,HumanHeight), 255,255,255,40,0.1f )`。注意：白框比文本所说的 extent 在 XY 各外扩 25、z 下方 25、z 上方再加 `HumanHeight`（约 72），**白框不是精确 zone 边界**。
- **门状态**（line 427-437）：`disabled = door->IsDoorClosed()`；`EntityBounds( door, disabled?255:0, disabled?0:255, 0, 50, 0.1f )` + 从门中心到 zone 中心的 `Line`：**红=门关，绿=门开**。

### 1.3 文本可见条件（[源码]，`game\shared\debugoverlay_shared.cpp:16,216-255`）

`NDebugOverlay::Text(origin, text, bViewCheck, duration)` 行为：
1. `GetLocalPlayer()` 为空（服务端/无本地客户端）直接 `return`（SWDS 等无渲染）；`GameRules()->IsTopDown()` 为真跳过剔除逻辑（仍画）。
2. **距离剔除**：`(player->GetAbsOrigin() - origin).LengthSqr() > MAX_OVERLAY_DIST_SQR` 则 `return`；`MAX_OVERLAY_DIST_SQR = 90,000,000`（line 16）→ 最远可见距离 **9486.83u**。
3. **背面剔除**：`player->EyeVectors(&clientForward)`；`toText = origin - player->GetAbsOrigin()`；`dotPr = DotProduct(clientForward,toText)`；`if (dotPr < 0) return;` → 文本必须位于玩家**前方半球**（用 AbsOrigin 到文本向量计算，不是严格视锥）。
4. **遮挡检查**：`if (bViewCheck) { TraceLine(MASK_OPAQUE); 若未到达 origin 附近则 return; }`。本调用传 `false` → **不遮挡**，即隔着墙也可能看到文字（只要距离/朝向满足）。
5. 通过后 `debugoverlay->AddTextOverlay(origin, duration, "%s", text)`（line 253），`duration=0.1f`，每帧/每服务器 tick 重发，所以文本持续可见但不常驻（约 0.1 秒）。

> **测试提醒**：三图区内从起点到终点直线距离约 7300u（<9486.8u），所以站在房间角落朝终点方向看，文字通常仍能出现（无遮挡剔除）；但一旦背对文本（dotPr<0）就立即消失，需要**面向**文字所在坐标（zone 中心 + (0,0,10)）。另外三图都可能有 2 个 checkpoint（start/end），转 180° 看另一个即可确认全部文本。

### 1.4 三图 zone 明细与预期文本（[脚本计算]，`metro_study_r681.json → meta.maps.*.zones`）

`m_extent` 为 zone 内所有 area 的 `GetExtent()` 合并（`nav_area.cpp:427-441`），`diag = lo.DistTo(hi)`，`text_pos = center + (0,0,10)`。zone 编号按 `InitializeCheckpoints` 种子顺序（文件顺序中第一个 `0x800` area 起）。

| 图 | zone | 种子/area 数 | extent lo → hi | 文本坐标 `(x,y,z)` | diag | 最近 info_changelevel / outward | 关联门 | 初始文本（OnRoundRestart 后） |
|---|---|---|---|---|---|---|---|---|
| metro_c1 | **zone0 = END** | seed 11 / 16 | `(4475,2725,-747.969)` → `(4825,3175,-723.969)` | **`(4650, 2950, -725.969)`** | 570.59 | `checkpoint_changelevel_metro_c2` / **True** | `checkpoint_exit` | **`UNUSED NO ZOMBIES OUTWARD`** |
| metro_c1 | **zone1 = START** | seed 13 / 14 | `(-1175,-1850,-747.969)` → `(-825,-1475,-723.969)` | **`(-1000, -1662.5, -725.969)`** | 513.52 | 无（outward=False） | `checkpoint_entrance` | **`UNUSED NO ZOMBIES`** |
| metro_c2 | **zone0 = START** | seed 12 / 11 | `(-1425,-1475,-747.969)` → `(-1100,-1075,-723.969)` | **`(-1262.5, -1275, -725.969)`** | 515.95 | 无（outward=False） | `checkpoint_entrance` | **`UNUSED NO ZOMBIES`** |
| metro_c2 | **zone1 = END** | seed 13 / 8 | `(2950,4325,-767.969)` → `(3300,4725,-747.969)` | **`(3125, 4525, -747.969)`** | 531.88 | `checkpoint_changelevel_metro_c3` / **True** | `checkpoint_exit` | **`UNUSED NO ZOMBIES OUTWARD`** |
| metro_c3 | **zone0 = START** | seed 14 / 15 | `(-1550,-1275,-747.969)` → `(-1225,-900,-723.969)` | **`(-1387.5, -1087.5, -725.969)`** | 496.82 | 无（outward=False） | `checkpoint_entrance`（起点门） | **`UNUSED NO ZOMBIES`** |
| metro_c3 | **zone1 = END** | seed 12 / **1**（仅 area 3798） | `(4550,2900,-767.969)` → `(4575,2950,-747.969)` | **`(4562.5, 2925, -747.969)`** | 59.37 | 无（outward=False） | 枚举到同名 `checkpoint_entrance`（终点门） | **`UNUSED NO ZOMBIES`** |

**预期文本状态机（[源码] checkpoint.cpp:170-174, 411-422, 445-483）：**

| 条件 | 文本变化 |
|---|---|
| 地图刚加载 / `OnRoundRestart` | 所有 zone：`m_respawnedSurvivors=false`、`m_disablingDoors=true`、`m_allSurvivorsInside=false` → `UNUSED NO ZOMBIES`（outward 加 ` OUTWARD`） |
| （非 outward 的 zone）所有存活 survivor 都曾进入过该 zone 且此刻全部离开 | `m_allSurvivorsInside=true` 已置过 → 计数 0 → `OnCheckpointLeft()` → `m_disablingDoors=false` → 文本 `UNUSED OPEN TO ALL`。**起点 zone（c1 zone1/c2 zone0/c3 zone0）**预期会出现此变化；**outward 的终点 zone（c1 zone0/c2 zone1）**因 `!m_outwardFacing` 不参与，永远 `NO ZOMBIES OUTWARD`；**c3 终点 zone1** 虽非 outward，但旧链在到达前已 EndGame（§3.4），实战中不会等到它翻文本 |
| `RespawnSurvivors()` 被调用（`changelevel.cpp:643-649` 要求 landmark `"."`，或 director 内部路径） | `m_respawnedSurvivors=true` → 文本前缀 `USED`。本战役链 c1→c2→c3 的 landmark 均为具名 `landmark_metro_c2/c3`、c3 无 changelevel，**不出现 `USED`** |

**单机 1 真人 + 3 bot 的口径细节（[源码] checkpoint.cpp:445-461 + checkpoint.h:88-109）：**
- `UTIL_HumansOnTeam(TEAM_SURVIVOR, IS_ALIVE)` 统计所有存活 survivor（含 bot）。
- `SurvivorCount` 只统计“`lastArea` 有 `SPAWN_CHECKPOINT` 且 `ContainsArea(lastArea)`”的存活 survivor。
- 因此 `m_allSurvivorsInside` 变成 true 的瞬间是“**区内恰好只剩 1 个存活 survivor**”（其余已离区或倒下、且这 1 人自己在区内），之后最后 1 人也离区使 `survivors.m_count==0` 时触发 `OnCheckpointLeft`。**
- 若一开始全员从未同时/先后进齐（例如 bot 落在区外），`m_allSurvivorsInside` 可能一直 false，文本不翻 `OPEN TO ALL`；测试观察时以实际站齐为准。

---

## 2.② 属性区（`func_nav_attribute_region`）XY 擦边小 NAV 区核对

### 2.1 源码涂刷规则（[源码]）

- `game\server\terror\terrornav.cpp:6099-6144` `CFuncNavAttributeRegion::InputApplyNavAttributes`：
  ```
  areaExtent = area->GetExtent();
  areaExtent.hi.z += 1.0f;   // 6116：给平地齐平的 area 一点 fudge
  if ( regionExtent.IsOverlapping( areaExtent ) ) {   // 6117
      ray 从 area 中心向下 50u（ClipRayToEntity，MASK_ALL，startsolid） // 6123 附近
      if ( tr.startsolid ) area->SetSpawnAttributes( area->GetSpawnAttributes() | m_spawnflags ); // 6126
  }
  ```
- `game\server\nav.h:214-219`：`Extent::IsOverlapping` 是**闭区间**比较（`lo<=other.hi && hi>=other.lo` 三轴）。
- `game\server\terror\terrornavfile.cpp:394-417`：`PostLoad` 顺序 `... → PostLoadEntityScan (400) → ApplyNavAttributes (402-414)`，即加载后按 VMF 实体重涂。
- `terrornav.cpp:2857-2881`：`OnServerActivate` 里 `InitializeCheckpoints()`（2872）；`CheckpointRoundRestart`（3849）；`OnDoorCreated`（3902）等。
- 脚本严格按上述 `areaExtent.hi.z += 1` + 闭区间 + AABB 相交（`started = all(dims>=0)`）模拟 `region_apply()`（`audit_metro_r681.py:412-460`）。

### 2.2 实体与整体核对

- 每图 4 个 `func_nav_attribute_region`：起点房 `attr_checkpoint_room`（sf=**2176**=0x880=`SPAWN_CHECKPOINT(0x800)|SPAWN_PLAYER_START(0x80)`）+ `attr_nomobs_room`（sf=**8192**=0x2000=`SPAWN_NO_MOBS`）同 bbox；终点房 `attr_checkpoint_room`（sf=**2048**=0x800）+ `attr_nomobs_room`（sf=0x2000）同 bbox。共 12 个实体。
- 用“nav 文件已烘焙 `spawn_attr` OR 4 个 region 重涂结果”与“仅按文件 `spawn_attr` 建 zone”对比：**metro_c1 / c2 / c3 `file_vs_sim_mismatch_count = 0 / 0 / 0`**（[脚本计算] `nav.file_vs_sim_mismatch_count`）。即新 navgen 已经把 4 个属性区正确烘焙进 nav 文件（不是 r664 旧 fixed nav），与源码重涂一致。
- 文件烘焙属性计数核对：c1 起点区 14 个 `0x2880`（含 PLAYER_START=0x80 + CHECKPOINT=0x800 + NO_MOBS=0x2000）、终点区 16 个 `0x2800`、c2 起点 11 个 `0x2880`、c2 终点 8 个 `0x2800`、c3 起点 15 个 `0x2880`、c3 终点 **1 个 `0x2800`**、c3 另有 3 个 `0x10000`（rescue closet）。`terrornav.h:118-155` 定义位值。

### 2.3 门外擦边 area 清单（[脚本计算] `attr_region_edge_hits[].non_floor_hits`）

下表中每个 area 同时被同房间的两个同 bbox 实体（`attr_checkpoint_room` + `attr_nomobs_room`）各命中一次（命中完全对称）；“擦边量 overhang”= area 在房间属性区 bbox 外的 XY 外伸；“室内条带”= 与属性区 bbox 相交的 XY 尺寸；`spawn_after` 为涂刷后该 area 的 `spawn_attr`。

| 图 | 房 / 类别 | area id | 尺寸 (x×y) | z 范围 | 类别 | overhang (u) | 室内条带 (x×y) | 最近门 (xy dist) | 所属 zone（区数） | 涂后 spawn_attr |
|---|---|---|---|---|---|---|---|---|---|---|
| c1 | start | **2247** | 25×25 | -735.97..-723.97 | `door_threshold_graze_le5u` | **1.68** | 25×23.32 | `checkpoint_entrance` (34.5) | zone1（14） | `0x2880` |
| c1 | end | **411** | 50×75 | -723.97（平） | `outside_grazing_gt5u` | **73.99** | 50×1.01 | `checkpoint_exit` (52.6) | zone0（16） | `0x2800` |
| c2 | start | **1287** | 25×25 | -723.97（平） | `outside_grazing_gt5u` | **22.38** | 25×2.62 | `checkpoint_entrance` (31.3) | zone0（11） | `0x2880` |
| c2 | end | **3573** | 25×50 | -767.97..-747.97 | `outside_grazing_gt5u` | **39.97** | 25×10.03 | `checkpoint_exit` (41.1) | zone1（8） | `0x2800` |
| c3 | start | **1568** | 25×25 | -723.97（平） | `outside_grazing_gt5u` | **15.02** | 25×9.98 | `checkpoint_entrance` (28.6) | zone0（15） | `0x2880` |
| c3 | end | **3798** | 25×50 | -767.97..-747.97 | `outside_grazing_gt5u` | **37.06** | 25×12.94 | `checkpoint_entrance` (37.5) | zone1（1） | `0x2800` |

> 分类里 `outside_grazing_gt5u` 共 5 个（411、1287、3573、1568、3798）；`door_threshold_graze_le5u` 仅 c1 start 2247 一个（1.68u，属正常门槛擦边，可接受）。这 6 个 area 都是“属性区/区外门廊”上的小 NAV 区（z 为区外走廊地面或门下坡道），不属于房间地板；房内地板（大面积平地）全部被完全覆盖，无漏涂。

**其余 non-floor 命中（均在房间内部坡道/门槛台阶，overhang=0，不影响 zone；[脚本计算]）：**

| 图/房 | 房内非地板命中 area（类别均为 `room_inner_slope_step`） |
|---|---|
| c1 start | 2241, 2242, 2243, 2244, 2245, 2246 |
| c1 end | 3497, 3498, 811 |
| c2 start | 1040, 1288, 1295 |
| c2 end | （无） |
| c3 start | 1395, 1569, 1576 |
| c3 end | （无；该区只命中 1 个 area 3798，属上表擦边项） |

### 2.4 是否“早触发”切图？（[脚本计算] + [源码] changelevel.cpp:264-457）

切图条件（`InfoChangelevel::ChangelevelThink` 每 1s 枚举 actor → `UpdateChangelevel`）：
- 存活 survivor 同时满足：`m_trigger->IsTouching(actor)`（brush 触发盒与玩家碰撞体接触，玩家半宽 16 扩张）**且** `GetLastKnownArea()` 有 `SPAWN_CHECKPOINT`；任意真人满足则 `m_isSurvivorInside=true`，否则进 `m_outsideSurvivors`、置 `m_isSurvivorOutside=true`。
- 还必须 `!m_isZombieInside`、`checkpoint = GetCheckpoint(WorldSpaceCenter())` 非空、`AreAllDoorsClosed()`（`m_isDoorOpen=false`）、`!m_isSurvivorOutside`、`IsTransitionAllowed()` 全部满足才 `StartChangeLevel`（0.5s 后 `ChangeLevelSpeechDelay`，再过 `changelevel_pause_interval`=8s 默认（`changelevel.cpp:33`，FCVAR_CHEAT）→ `ChangeLevelNow`，`changelevel.cpp:613-727`）。

针对擦边 area 的“站在其上能否碰到触发盒”计算（`box_reach_band`，玩家半宽 16 扩张，z 需 `area.lo.z ≤ clip.hi.z && area.hi.z + 72 ≥ clip.lo.z`）：

| 图 | 擦边 area | 对应触发盒 | 可站触发带（玩家中心范围，XY） | 关门时可达性（[推断]：门碰撞面取门原点 ±4u） | 结论 |
|---|---|---|---|---|---|
| c1 | 411 | `checkpoint_changelevel_metro_c2` bbox `[4461.98,2810.99,-748]..[4837.98,3186.99,-604]` | x `4625..4675` × y `2794.99..2800.0`（50×5.01） | 门 `checkpoint_exit` origin y=2806.99、房内方向 +y；门关闭时玩家中心最靠内 q ≤ -20（即 y ≤ 2786.99）；而该带最外侧 q_min=-12（y=2794.99）→ **差 8.0u 够不到** | 关门时**不可**站到带内；门开着时 `OnCheckpointDoorOpened` 置 `m_isDoorOpen=true`（changelevel.cpp:461-467），`UpdateChangelevel` 直接 `return`（412-415），也不切图 → **不会早触发** |
| c2 | 3573 | `checkpoint_changelevel_metro_c3` bbox `[2943.41,4376.97,-748]..[3319.41,4752.97,-604]` | x `3125..3150` × y `4360.97..4375.0`（25×14.03） | 门 `checkpoint_exit` origin y=4372.97、inward +y；q 范围 -12..+2.03，最外 q_min=-12 > -20 → **差 8.0u 够不到** | 同上，**不会早触发**（即使玩家站在 3573 最北/最靠门上，仍被门扇 16u 碰撞半径挡在触发带外） |
| c3 | 3798 | `finale_end_trigger` bbox `[4258.77,2837.06,-760]..[4858.77,3437.06,-368]` | x `4550..4575` × y `2900..2950`（整 area，25×50） | —（旧链 EndGame trigger，不是 info_changelevel；同图无 info_changelevel） | 触碰的是**旧链 `OnStartTouch → finale_game_end,EndGame`**，设计上到达房间前即触发（见 §3.4）；不是切图早触发，也不影响当前旧链验收 |

- 另：c1 房内坡道 3498、3497、811 虽也在 changelevel 触发盒内/边上（`path_areas_inside=[3498, 11]`），但它们属于 end zone 且是进入房间后的正常路径；玩家只有“进房 + 门关 + 全员在内”才切图，属设计内。c2 同理（`path_areas_inside=[3571, 13]`）。
- **注意**：以上“够不到 8.0u”依赖门扇碰撞厚度 ≤4u；实测即使门碰撞更薄（如 2u），玩家中心最靠内 y 为 2808.99（c1）/ 4374.97（c2），仍离带外沿（2794.99..2800 要求 y≤2800；4360.97..4375 要求 ≤4375）不够，结论不变：**关门时门扇挡在带外，不会早触发**。门扇模型真实几何宽度不会影响“门关时无法穿过门”这一物理事实，故结论稳健（置信度 8/10）。

### 2.5 是否“破 zone”？（[脚本计算]）

- 3 图所有被涂 area 都归入各图既有的 2 个连通 zone 之一（c1：zone0 16 area / zone1 14 area；c2：zone0 11 / zone1 8；c3：zone0 15 / zone1 1），**没有**因为擦边小 area 产生第四个/额外 stray zone；`file_vs_sim_mismatch=0` 也证明 nav 文件烘焙与源码规则一致。
- 擦边 area 若被剔除的 zone 影响（假设性对照，供理解影响；**非建议删除**）：c1 end 去掉 411 → 剩 15 area，zone extent 中心移 37.5u、diag -57.07；c1 start 去掉 2247 → 剩 13 area，中心移 13.87u、diag -18.4；c2 start 去 1287 → 中心移 12.5u、diag -19.13；c2 end 去 3573 → 中心移 26.93u、diag -36.91；c3 start 去 1568 → 中心移 12.5u、diag -18.59；c3 end 去 3798 → **zone 只剩 0 area，即消失**。擦边 area 虽使 extent 略大（文本位置偏/白框偏大、diag 变大），但不改变 outward、门表、zone 数。
- **c3 终点 zone 只有 1 个 area 的根因（新发现，[脚本计算] + [源码]）**：c3 终点 `attr_checkpoint_room`/`attr_nomobs_room` 的 VMF brush Z 范围是 `-772..-748`；而 c3 终点房内地板 nav area（3799、12 等）的 z 是 `-747.96875`（比 -748 高 0.03125u）。`IsOverlapping` 要求 `region.hi.z >= area.lo.z`：`-748 >= -747.96875` 为 **false**；源码 6116 的 `areaExtent.hi.z += 1.0f` 只抬高 area 的 hi、无法降低 area.lo，因此**房内地板全部没命中属性区**（`all_hits` 只有 3798；3799/12 的 `spawn_attr=0x0`）。所以 c3 end zone = 仅 area 3798（门外坡道），文本坐标 `(4562.5,2925,-747.969)` 在门外/门槛坡道上，而非房间中心 `(4562.5,3137.5,-747.97)`。**这不算“擦边破 zone”，但属于 c3 终点区涂刷不完整的缺陷**（后续若要修，应把 c3 end 属性区 z 上界改为不低于 -747.9 或按实际地板 -747.96875 向上包 1u；本轮只读不改）。

---

## 3.③ 真实 W+鼠标+E 走图预判 c1→c2→c3

### 3.1 方法与假定（[脚本计算]）

- 输入：`out_r680\metro\metro_c{1,2,3}.nav` 的 areas（含 `nw/se/ne_z/sw_z`、连接表），按每个 area `center`（`nav_parser.parse_nav`）建无向图（用 nav 文件连接）；起点 = `info_player_start` / `info_landmark` 所在 area，终点 = `info_landmark` 所在 area（c1 goal = `landmark_metro_c2`，c2 goal = `landmark_metro_c3`，c3 goal = `landmark_metro_c3` / `checkpoint_landmark`）。Dijkstra 求**中心到中心总距离最短**路径（不代表唯一可走路线；真实玩家可偏离到相邻 area）。
- 路径起伏用相邻 area center z 差；`sloped_or_stairs` = 边两侧 center 差 >0.2 的段；`narrow` = area `min(size_x,size_y) ≤ 50u`；`crouch` = nav area 的 `avoid/crouch` 位（无）。
- 起点/终点站位：c1 start 点 `(-993.86,-1648.32,-736)`（在 area 13 内，300×300），c1 goal `(4649.98,2998.99,-740)`（area 11，325×325），实际落点都在 area 内（`how=contains`）。

### 3.2 三图路线数据与关键节点

| 指标 | metro_c1 | metro_c2 | metro_c3 |
|---|---|---|---|
| start area → goal area | `13` → `11` | `12` → `13` | `14` → `12` |
| hops（含首尾 area 数 66/75/72） | **65** | **74** | **71** |
| 中心距路径长 | **10492.8u** | **10830.9u** | **10318.2u** |
| 起终点直线（XY，landmark 间） | 7311.0u | 7289.1u | 7277.1u |
| center z 范围 | -767.97 .. -723.97 | -767.97 .. -723.97 | -767.97 .. -723.97 |
| 最大单步 center dz（上 / 下） | +11.0 / -16.5 | +16.5 / -11.0 | +12.0 / -11.0 |
| 总爬升 / 总下降 | +120 / -120 | +140 / -140 | +140 / -140 |
| sloped/stairs 段数 | 38 | 32 | 36 |
| narrow(≤50u) area 数 | 30 | 37 | 36 |
| crouch area 数 | 0 | 0 | 0 |

**路径形态（[脚本计算] `path_detail`，从头到尾；`→` 表示相邻 nav area）：**
- **c1**：`13(起点房 300×300) → 2243(slope 25×25) → 2246 → 2247 → 506 → 15 → 39 → 326 → … → 60 → 167 → 3350 → 3321 → 3320 → 3345 → 3354 → 407 → 146 → 289 → 9 → 411(门外 50×75) → 3498(房内坡 25×25) → 11(终点房 325×325)`。
  - 起点房出口：从房内 `13` 经 `2243/2246/2247` 三个 25×25 门槛/斜坡（z -748 → -736 → -724，合计爬 24u）到门外 `506`；`checkpoint_entrance` origin `(-1021.86,-1840.32,-695.33)`，靠近路径 area `2243(63u) / 2246(44.2u) / 2247(34.5u) / 506(48.8u)`（距离为 area center 到门 origin 的 XY）。
  - 终点房入口：路径经 `9 → 411(门外, z -724) → 3498(房内坡, z -724→-748) → 11(房内, z -748)`；`checkpoint_exit` origin `(4621.98,2806.99,-695.33)`，近 `411(52.6u)`、`3498(33.3u)`。`info_changelevel` 触发盒首次进入在**第 63 段 `411→3498`，t=0.52，距起点 10251.9u**（即越过门、踩上 3498 斜坡上段/进房时）。
- **c2**：`12(起点房 325×325) → 1288(slope 25×50) → 1287(25×25) → 160 → 3967 → 3968 → 209 → 39 → … → 191 → 3389 → 32 → 149 → 554 → 3561 → 3578 → 3577 → 3575 → 3574 → 567 → 3573(门外 25×50, z -768..-748) → 3571(房内) → 13(终点房 325×325)`。
  - 起点门：`1288(32.3u)/1287(31.3u)/160(111.6u)/3967(114.9u)`；min_xy_dist_to_path_polyline = 25.7u。
  - 终点门：`3575(137.2u)/3574(112.6u)/567(76.1u)/3573(41.1u)/3571(37.1u)`；polyline 距离 34.1u。`info_changelevel` 首次进入在**第 72 段 `3573→3571`，t=0.293，距起点 10598.4u**（刚踏上 3573 末段/进房）。触发盒内 path areas=`[3571, 13]`（因为 3573 仅上缘 14u 条带在盒内，按玩家中心路径点算从 3571 才进入；实机站在 3573 最上段用 16u 半宽触碰已在 §2.4 说明）。
- **c3**：`14(起点房 300×300) → 1569(slope 25×50) → 1568(25×25) → 289 → 343 → 186 → 111 → 435 → … → 3672 → 885 → 38 → 379 → 633 → 3793 → 3830 → 3829 → 3804 → 3805 → 456 → 3798(门外坡 25×50, z -768..-748) → 3799(房内地板) → 12(终点房 325×325)`。
  - 起点门：`1569(37.9u)/1568(28.6u)/289(113.7u)`；polyline 距离 26.6u。
  - 终点侧：`3804(158.7u)/3805(133.9u)/456(84.8u)/3798(37.5u)/3799(36.2u)`，门 polyline 距离 31.7u。**`finale_end_trigger` 首次进入在路径第 67 段 `3805→456`，t=0.171，距起点 9973.3u**（[脚本计算]；含玩家半宽 16 扩张），盒内 path areas=`[3798, 3799, 12]`。
  - 按坐标换算：触发盒 y 下界 `2837.06`，玩家半宽 16 → 玩家中心到 **y ≥ 2821.06** 即触碰；路径 `3805` 顶缘就在 y≈2821；终点门 origin y=2945.06、房墙 y=2937.06 → 玩家在门前约 **116u** 已经触发 `EndGame`（`trigger_multiple sf=1` `OnStartTouch → finale_game_end,EndGame`，见 VMF `finale_end_trigger` bbox `[4258.77,2837.06,-760]..[4858.77,3437.06,-368]`）。**所以在当前旧链下，c3 终点门不需要 E、也根本走不到门口就进结算。**

**楼梯/狭段风险：**
- 3 图起点出口、终点入口都是 **25×25/25×50 的小面积门槛+坡道（24u 高差）**，最大单步 center dz ±16.5u；游戏可走（坡度 < 0.5，不是跳跃），但 bot 与新手容易被门框/坡道卡一下（Y 轴/拐角要贴中线走）。
- narrow area 数 30/37/36 主要来自门槛斜坡、楼梯格、走廊拐角 25×25 格子；没有 crouch-only area（`crouch=0`），没有 ladder（各图 ladders=0）。在真实 W+鼠标控制下，建议贴墙中线小步蹭，不要斜冲；测试时若卡住用小退步重新对准门缝即可（不用 setpos）。

### 3.3 起/终 `checkpoint` 门交互与切图条件（[源码] props.cpp / changelevel.cpp / doors.h）

**检查点门实体（VMF，三图共 6 扇，均 `prop_door_rotating_checkpoint`）：**

| 图 | targetname | origin (x,y,z) | angle | model | spawnflags | speed / distance | returndelay |
|---|---|---|---|---|---|---|---|
| c1 | `checkpoint_entrance` | (-1021.86, -1840.32, -695.33) | `0 270 0` | `models/props_doors/checkpoint_door_-02.mdl` | **8192** | 200 / 90 | 无（null） |
| c1 | `checkpoint_exit` | (4621.98, 2806.99, -695.33) | `0 270 0` | 同上 | 8192 | 200 / 90 | 无 |
| c2 | `checkpoint_entrance` | (-1288.18, -1444.62, -695.33) | `0 270 0` | 同上 | 8192 | 200 / 90 | 无 |
| c2 | `checkpoint_exit` | (3103.41, 4372.97, -695.33) | `0 270 0` | 同上 | 8192 | 200 / 90 | 无 |
| c3 | `checkpoint_entrance`（起点） | (-1414.09, -1251.98, -695.33) | `0 270 0` | 同上 | 8192 | 200 / 90 | 无 |
| c3 | `checkpoint_entrance`（终点，**同名**） | (4530.77, 2945.06, -695.33) | `0 270 0` | 同上 | 8192 | 200 / 90 | 无 |

- `spawnflags 8192 = SF_DOOR_USE_CLOSES`（`game\server\doors.h:36`）：门开着时玩家 **按 E 可主动关**（`props.cpp:5519` `IsDoorClosed() || (IsDoorOpen() && HasSpawnFlags(SF_DOOR_USE_CLOSES))`）。
- Spawn（`props.cpp:8067-8080`）：`SelectWeightedSequence(ACT_DOOR_ANIMTOUNLOCK)`；若 `<0` 则 `m_hasUnlockSequence=false`（本模型无 unlock 动作 → `IsCheckpointExitDoor()` 返回 `m_hasUnlockSequence` 即 false，`props.cpp:8001-8004`）；`m_takedamage=DAMAGE_EVENTS_ONLY; m_bForceClosed=true`。VMF 未设置 `SF_DOOR_LOCKED` → 门非 locked。
- `OnRoundRestart()` 对枚举到的 checkpoint 门调 `CheckpointDisable(true)`（`props.cpp:5072-5087`）：置 `m_disabledByCheckpoint=true`，若门关着 `OnDoorClosed()` 起计时；不修改门是否可被 survivor 打开。**survivor 按 E 开门不会被 `m_disabledByCheckpoint` 挡**；`TryOpenClose` 的拦截条件包括：门被挡住（`IsDoorBlocked()`）、僵尸不能开 checkpoint 门（`props.cpp:5470-5479`）、`IsWaitingForTeamReady` 期间不能开（5492-5517）、`m_bLocked` 且 activator 为僵尸（5594-5603）；真人 survivor 在非等待期可正常开门（5593-5614）。`IsUsableByTeam` 仅 TEAM_SURVIVOR 返回 true（`props.cpp:7989-7992`、`8147-8155`），所以 **bot（TEAM_SURVIVOR）也可以开/关此门**。
- **门开自动回关**：`DoorOpenMoveDone()`（`props.cpp:5943-5987`）若 `WillAutoReturn()` 为真则 `SetMoveDoneTime(m_flAutoReturnDelay + 0.1)` 后 `DoorAutoCloseThink`；`m_flAutoReturnDelay` 由 keyfield `"returndelay"` 赋值（`props.cpp:4844 DEFINE_KEYFIELD(m_flAutoReturnDelay, FIELD_FLOAT, "returndelay")`），**VMF 未提供该键**，构造函数（`props.cpp:4928-4932`）也只初始化 `m_hMaster/m_numCloseAttempts`，未赋值 `m_flAutoReturnDelay`；按引擎实体内存零初始化，其值应为 **0.0**（[推断]，置信度 6.5/10），即门全开后约 **0.1s** 尝试自动关；`DoorAutoCloseThink`（5993-6015）若 `DoorCanClose(true)` 不通过（有人在门前后/门洞中）会等待 `m_flAutoReturnDelay+0.1=0.1s` 重试，直到能关；若某人（或测试补丁）把默认值当别的数，则行为不同。**测试时若门开着不自动关，按 E 手动关即可**（spawnflags 8192 支持）；这一点设计上可控。
- **门事件**（`props.cpp:8176-8202`）：`CPropDoorRotatingCheckpoint::OnDoorOpened()` 找 2000u 内 info_changelevel 发 `CheckpointDoorOpened` → `InfoChangelevel::OnCheckpointDoorOpened` 置 `m_isDoorOpen=true`（`changelevel.cpp:461-467`）；`OnDoorClosed()` 发 `CheckpointDoorClosed` → `UpdateChangelevel`。另外 `UpdateChangelevel` 每次 think 也会用 `checkpoint->AreAllDoorsClosed()` 重算 `m_isDoorOpen`（`changelevel.cpp:365,454`）。
- **切图判定总结（`changelevel.cpp:356-457`）**：`survivorInside` 需至少 1 个**真人**在触发盒内（或全体 bot 队），且 `!zombieInside`、`GetCheckpoint(WorldSpaceCenter())` 找到 checkpoint、`!m_isDoorOpen`（所有关联门都关）、`!m_isSurvivorOutside`（无存活 survivor 在触发盒外，**含 bot**：`ForEachActor` 里所有 TEAM_SURVIVOR 都会进 collector；未满足 `IsTouching+SPAWN_CHECKPOINT` 的存活 survivor 会被加入 `m_outsideSurvivors`）、`IsTransitionAllowed()`。然后 `StartChangeLevel`（613）→ `SetNextThink(curtime+0.5)`（699，由 `ChangelevelThink` 0.5s 后调 `ChangeLevelSpeechDelay`）→ delay=`changelevel_pause_interval`（默认 **8s**，FCVAR_CHEAT，`changelevel.cpp:33,715`；若配置覆盖则按实配）→ `ChangeLevelNow`（720）→ `DirectorChangelevel`（带 landmark 名称的 `map`/`landmark` 参数）。
- **注意 c3 起点门与终点门同名** `checkpoint_entrance`：`Checkpoint::OnRoundRestart` 枚举门按盒（`m_extent ± 50 / +72`）只在起点房附近拿到**起点门**；终点 zone（仅 3798）枚举盒只拿到**终点门**（两者同名但分区各自持有）。由于 `CPropDoorRotatingCheckpoint::OnDoorClosed` 用 `UTIL_FindEntityByClassnameNearest("info_changelevel", WorldSpaceCenter(), 2000)` 找 changelevel：c3 **没有 info_changelevel**，所以 c3 两扇 checkpoint 门的开关不会触发 `CheckpointDoorOpened/Closed`，只是 `Checkpoint::AreAllDoorsClosed()` 参与 c3 end zone 的文本状态判定（但 c3 end 不参与切图）。**c3 起点门开关也不影响 EndGame**。
- **单个门/多门**：c1/c2 起、终 zone 各只有 1 扇门（`zones[].doors` 各 1 个 targetname）；`AreAllDoorsClosed()` 即该门关闭。门关闭也是切图必要条件，所以流程应为：进屋 → 全员进触发盒 → 门关（自动 0.1s 关或玩家 E 关）→ 等 ~0.5+8s 切下一图。

### 3.4 c3 旧链 EndGame 与终点门的关系（[脚本计算] + VMF）

- c3 VMF **没有 `info_changelevel`**（`vmf.changelevels=[]`）；终点有 `trigger_multiple` targetname=`finale_end_trigger`、spawnflags=1、bbox `[4258.77,2837.06,-760]..[4858.77,3437.06,-368]`、输出 `OnStartTouch → finale_game_end,EndGame`，以及 `game_end` 实体 `finale_game_end`。
- 路径首次触碰触发盒（含玩家半宽 16u）在 `3805→456` 段（第 67 步，距起点 9973.3u，中心 `y≈2821.06`），此后才进入 `3805 → 456 → 3798 → 3799 → 12`。站在 `3805` 顶缘已经 EndGame，**早于到达终点 `checkpoint_entrance`（房墙 y=2937.06、门 origin y=2945.06）约 116u**。
- 结论：c3 不需要按 E 开终点门；测试时看到 EndGame/结算触发即可判定 c3 走图成功；**不要**把 c3 end zone 文本不可见/被截断当做 bug（文本在门外坡道 y=2925 处，可能贴门且被视野剔除；但玩家在 y≈2821 触碰 EndGame 时文本距离约 100u，朝向对时能看见 `UNUSED NO ZOMBIES`）。
- 旧链 c3 的 `finale_end_trigger` 是 `trigger_multiple`（可多次触发），但 `EndGame` 只结算一次；测试只需记录首次触发时间/位置/overlay。

### 3.5 非 checkpoint 门与关键门核对（[脚本计算] `vmf.doors`、`route.doors`）

| 门 | classname / spawnflags | 位置 z | 到路径中心折线最小 XY 距离（c1/c2/c3） | 是否阻挡走图 |
|---|---|---|---|---|
| `metro_keydoor_alley` | func_door / 2304（locked+PUSE） | **-316**（上层） | 28.4 / 52.0 / 56.9u | 否（z 高出路径约 408~432u，在上层/高台；路径中心 z 仅 -768..-724） |
| `metro_keydoor_control` | func_door / 2304 | **-316**（上层） | 56.5 / 17.1 / 12.6u | 否（同上，仅 XY 投影近，实际 z 高 432u） |
| `metro_hub_elevator_halldoor_b3` | func_door / 0 | -676 | 120.7 / 155.4 / 150.4u | 否（电梯门厅侧向 ≥120u，不在路径中心线上；c1/c3 `near_areas` 1 个相邻但路径不穿） |
| `metro_hub_elevator_cabdoor` | func_door / 0 | -676 | 136.4 / 162.8 / 154.7u | 否（同上） |
| `metro_hub_elevator_halldoor_b1/b2` | func_door / 0 | -316 / -496 | 120.7 / 155.4 / 150.4u | 否（上层） |
| `metro_room_door_4_s/n` | prop_door_rotating | -723 | 421.7~562.9u | 否（远） |
| `checkpoint_entrance` / `checkpoint_exit` | prop_door_rotating_checkpoint / 8192 | -695.33 | 25.7~34.4u | **是（起终点唯一需要交互的门）** |

> `metro_keydoor_*` 的 z=-316 与路径 z≈-748 相差 432u，表明它们位于上层（控制室/小巷高台），XY 投影虽擦过路线但不挡人；`metro_alley_hazard`（trigger_hurt）bbox z -364..-252 也在上层；本层路径无其它 trigger_hurt。

### 3.6 BOT 跟随风险（[源码] `survivorcheckpointreached.cpp`）

源码路径：`game\server\terror\survivorbot\survivorbehavior\checkpointbehavior\survivorcheckpointreached.cpp`（下称 `scp.cpp`）。
- `SurvivorCheckpointReached::OnStart`（scp.cpp:34-49）：`m_goalCheckpoint = TheTerrorNavMesh()->GetLastCheckpoint();`（`GetLastCheckpoint` 取检查点列表中第一个 `IsOutwardFacing()` 的 checkpoint；按当前数据：c1/c2 是 **end zone**，c3 无 outward checkpoint → 为 NULL）；`PushLegsStack(new SurvivorLegsWait)`，计时 `SurvivorBotCloseCheckpointDoorInterval`。
- `Update`（scp.cpp:113-194）：
  - 若 `me->GetLastKnownArea()` 不在 `m_goalCheckpoint` 的 area 内则退出该行为（离开 checkpoint）。
  - 每 1~2s（`m_moveTimer`）：若 goal checkpoint 有开着的门（`GetOpenDoor()`），且计时到：
    - `SealCheckpointCheck`（scp.cpp:53-110）检查全体存活 survivor 是否都在 `m_goalCheckpoint->ContainsArea(GetLastKnownArea())`（`m_isEveryoneInside`）以及是否全人类倒地；**仅当 `IsAllBotSurvivorTeam()` 或全体人类倒地**时，最近门的 bot 才会去关门（scp.cpp:142-155）。**单机有站着的真人时 bot 不会主动关门**。
    - 否则若 bot 距离开门 < `farAwayRange=150.0f`（scp.cpp:159-170），会 `m_goalCheckpoint->GetAreaFarthestFrom(openDoor->WorldSpaceCenter())` 找最远 area 并 `SurvivorLegsApproach(away->FindRandomSpot())` 让路；否则 `SurvivorLegsWait` 原地等。
  - `GetAreaFarthestFrom(door)` 当前计算结果（[脚本计算]）：c1 end 门 `checkpoint_exit` → area **3949** 中心 `(4812.5,3137.5,-748)`（距门 381.5u，房内右上角）；c2 end 门 → area **855** 中心 `(3287.5,4700,-748)`（距门 375.3u，房内右上角）；c1 start 门 → area **3959** `(-850,-1550,-748)`（337.4u）；c2 start 门 → area **12**（208.7u）；c3 start 门 → area **752**（371.6u）；c3 end 门 → area **3798**（37.5u，只有这一个 area，所以“远离门”也只在 3798 内随机点）。
- **对走图的实际影响**：
  1. c1/c2 的 end zone 含门外小 area **411 / 3573**（擦边命中）。bot 只要踏上 411/3573 任意一点就进入 `SurvivorCheckpointReached` → 立即 `SurvivorLegsWait`（原地等）而不是继续跟在玩家身后进屋。**结果：玩家开终点门冲进房后，bot 可能站/堵在门外的 411/3573 上“已到 checkpoint”等待**；此时若门被自动关（推断约 0.1s 后）或玩家 E 关，bot 在门外 → 切图条件里 `m_isSurvivorOutside=true`（bot 也算 survivor 且不在 `IsTouching+SPAWN_CHECKPOINT` 的盒内/或没有 SPAWN_CHECKPOINT）→ **不切图**，会一直卡住（`UpdateChangelevel` 不会 `StartChangeLevel`）。
  2. 开门瞬间若 bot 距门 <150u 且在 end zone 内，bot 会往 `farthest area`（c1→3949 / c2→855）移动让开门口；如果 bot 此时在**门外** 411/3573 上，`GetAreaFarthestFrom` 返回的是房内 3949/855（不是门外），bot 会尝试**穿过门口往房内跑**（可能被门扇/玩家挤住），之后若停住仍在门外 → 仍可能卡 `m_isSurvivorOutside`。
  3. c1/c2 的 **start zone 含门外 2247 / 1287**（start 门外的 25×25 区段）。bot 在门外等待/堵门口时仍算在 start zone 内，会延后 `OnCheckpointLeft`（文本 `UNUSED NO ZOMBIES→OPEN TO ALL` 晚出现），但不影响关卡推进。c3 start 含 1568 同理。
  4. c3 无 outward checkpoint，bot 不会以 checkpoint 为目标做 `SurvivorLegsWait`；到 y≈2821 触发 `finale_end_trigger` 直接 EndGame，队友位置不再影响切图（EndGame 不检查 `m_isSurvivorOutside`）。
- **实战/测试对策**：
  - c1/c2 进终点房时**不要让门很快关上**：玩家进门后先回头确认 3 个 bot 都进了房（在房内 area 11/13），再按 E 关门（或利用已自动关则重新按 E 开让 bot 进来再关）；不要站在门口挡住 bot。
  - 若门已关而 bot 卡门外：按 E 重新开（门未被锁，survivor 可开），走到门内侧等 bot 跟着穿过门，再关。bot 在 end zone 内不会乱跑出区（`scp.cpp` 每帧检查自己是否仍在 goal checkpoint area，否则退出此行为回到跟随玩家）。
  - 测试中若需要“可重复、稳定”切图，可先只带 1 名/不带 bot（`sv_cheats` 下用 `bot_kick`? 注意只改测试参数，不改仓库；用户口径为真实 W+鼠标+E，是否踢 bot 由主代理决定），或在关门前确认 `m_isSurvivorOutside` 为 false（状态只能从行为看：bot 全在房内且不再跟随移动）。
  - start zone 的 `OPEN TO ALL` 观察：要让 1 真人+3 bot 先全部进过 start zone 再全部离开（正常开局就在区内，只需等 3 bot 出生后确在区内并跟着出门）；若文本没有立刻翻，先确认有没有 bot 还留在门外/没进入过（可等 2~3 秒让 bot 跟进）。

### 3.7 可控测试口径（下一步实机走图用；本学习轮不执行）

**0) 前置检查（用户偏好强制）**
- 启动游戏进图前/开控制台前先读 `console.log` 确认无报错（无 Error/Stack 溢出/Nav 生成失败），否则不开始键控。
- 不修改 autopilot/STATE/QUEUE/仓库；测试指令只走游戏控制台或既有测试脚本。

**1) 通用控制台设置（建议在进入 metro_c1 后逐条键入；具体写法以既有测试脚本为准）**
```
sv_cheats 1
z_checkpoint_debug 1
director_stop
director_no_specials 1
director_no_bosses 1
z_common_limit 0
```
（可选 `changelevel_pause_interval` 保持默认 8 用来实测切图延迟；不要设成 0，除非只想快速跳图。）

**2) 操作约束**
- 只用 **W + 鼠标 + E** 走完 c1→c2→c3；**不用 `setpos` / `noclip` / 控制台传送**（重述：实拍取景同样禁用 setpos）。
- 起点朝向：出生即面朝 `zone` 文本方向（c1 start 文本在 `(-1000,-1662.5,-725.97)`，起点 `(-993.86,-1648.32,-736)` 附近；正前方即可看到 `UNUSED NO ZOMBIES`；转身 ~180° 应能看到 c1 end 文本 `(4650,2950,-725.97)`，若在 9486.8u 内；c1 起点到终点直线约 7311u，所以即使在起点背对走图方向、转身面向终点也可见 `OUTWARD` 文本，不被墙遮挡）。
- 每图走到终点门口，开/关门用准星对门按 **E**；若门有自动回关（约 0.1s，[推断]），E 开门后需快速贴着门内一侧进入，避免被夹。

**3) 三图分段验收清单**

| 图 | 阶段 | 操作 | 期望 overlay 证据（截图/记录） | 切图/结算验收 |
|---|---|---|---|---|
| c1 | 起点房初始化 | 进入后等 2~3s，面向 `(-1000,-1662.5,-725.97)`，再转身 180° 看终点 | 起点文本 `UNUSED NO ZOMBIES`，门 `checkpoint_entrance` EntityBounds **红**（关）；终点远看 `UNUSED NO ZOMBIES OUTWARD`；白框在文本周围 | 无切图 |
| c1 | 离开起点 | 打开起点门（E），带 3 bot 出门；回望起点门内 | 起点 zone 文本翻 `UNUSED OPEN TO ALL`（等 bot 全进过再全离开；若未翻检查是否 bot 未进过/仍有人在区）；门若开着 → **绿**，关上 → 红 | — |
| c1 | 前往终点 | W 前进，沿 65 步 nav 中心路径（约 10493u；过电梯口不偏跳，贴主走廊）；中途不穿 `metro_keydoor_*` 上层 | 途中无意外 overlay；若迷路，回看终点方向找 `OUTWARD` 文本/白框 | — |
| c1 | 终点进屋 | 到 `checkpoint_exit` 按 E 开门，进门（411→3498→11 房内），让 3 bot 全部进房（在房内等、别贴门），再按 E 关门 | 门：开→绿、关→红；文本 `UNUSED NO ZOMBIES OUTWARD`；注意 bot 若停在门外 411 上会显示“已到 checkpoint 等待”，需等其穿门进 3498/11 | 门关且全员在 trigger 盒内后：约 0.5s（`StartChangeLevel`→`ChangeLevelSpeechDelay`）+ 8s（`changelevel_pause_interval`）= **约 8.5~9s** 后切到 `metro_c2`（`landmark_metro_c2`）；记录实际切图耗时与切图前 overlay |
| c2 | 起点房初始化 | 出生后等 2~3s，面向 `(-1262.5,-1275,-725.97)`，再转身看终点 `(3125,4525,-747.97)` | 起点 `UNUSED NO ZOMBIES`；终点 `UNUSED NO ZOMBIES OUTWARD`；起点门红 | 应位于 `landmark_metro_c2` 附近 `(-1260.18,-1252.62,-736)` |
| c2 | 离开起点/前往终点 | 开门带 bot 出，回望确认起点文本 `UNUSED OPEN TO ALL`；沿 74 步 nav 路径（约 10831u）走到 `checkpoint_exit` | 同上 | — |
| c2 | 终点进屋/切图 | E 开终点门 → 全员（3 bot）进房（3573→3571→13）→ 等 bot 全进 → E 关门 | 文本 `UNUSED NO ZOMBIES OUTWARD`；门绿→红 | 约 8.5~9s 后切到 `metro_c3`（`landmark_metro_c3`）；记录耗时/overlay；若 bot 卡 3573 门外，重开门等它进 |
| c3 | 起点房初始化 | 出生后等 2~3s，看 `(-1387.5,-1087.5,-725.97)`；可远看终点文本 `(4562.5,2925,-747.97)` | 起点 `UNUSED NO ZOMBIES`；起点门红；终点 zone 仅 1 area 且无 `OUTWARD`（文本若可见应为 `UNUSED NO ZOMBIES`，位置在终点门外侧坡道） | 应位于 `landmark_metro_c3` 附近 `(-1386.09,-1059.98,-736)` |
| c3 | 离开起点/前往终点 | E 开起点门（同名门，别与终点门混淆）；带 bot 出门，回望确认 `OPEN TO ALL`；沿 71 步 nav 路径（约 10318u）走到终点侧 | 起点文本翻 `UNUSED OPEN TO ALL` | — |
| c3 | 终点前 EndGame | 走到终点外侧 `3804/3805` 一带，向前接近台阶/门（中心到 y≈2821 即进入 `finale_end_trigger`），**不需要开终点门** | 记录触发瞬间坐标（预计 `y≈2821`、在门/房墙 y=2937 前约 116u）、触发后结算画面/控制台输出 | `OnStartTouch → finale_game_end,EndGame` 触发；记录触发时间与当时 overlay 可见性；**不要求** `.nav` 里 c3 end zone 文本翻面或终点门交互 |

**4) 异常判定口径（测试时照此记录，不算“通关成功”）**
- 切图前文本不是预期（如 c1 起点仍 `NO ZOMBIES` 且已全员离开过 → 记录 bot 是否从未进过；若否，属 zone/文本逻辑异常上报）。
- 门关后 >12s 不切图 → 检查是否有 bot 在触发盒外（`m_isSurvivorOutside`）、门是否重新被开（`m_isDoorOpen`）、是否有目标门未关（`AreAllDoorsClosed`）；用截图/日志记录当时位置，再按 E 重开/关门复测。
- c1/c2 切图后落点不在 `landmark_metro_c2/c3` 附近（偏差 >300u）→ 记录坐标。
- c3 在门/房墙前远早于 `y≈2821` 触发 EndGame 或进入房间后仍未 EndGame → 记录坐标与时间轴。
- 任何异常都先保存 `console.log` 片段与截图，不改地图文件。

---

## 4. 置信度与未决项（按用户偏好 1/2）

| 结论 | 置信度 | 说明 |
|---|---|---|
| ① overlay 源码路径、文本格式、坐标、可见条件（距离 9486.83u/背面/无遮挡/每帧 0.1s） | **9.5/10** | 源码行逐条核对（checkpoint.cpp:25/375-438/839-846、debugoverlay_shared.cpp:16/216-255、terrornav.cpp:4242-4248） |
| ① 三图 zone 的 extent/文本坐标/outward 与初始文本（含 c3 end `UNUSED NO ZOMBIES`、无 OUTWARD） | **9/10** | 脚本严格复刻 `InitializeCheckpoints` + `OnRoundRestart`，与 nav 烘焙属性 mismatch=0；实际运行时若有额外实体/运行时改动需以实机 overlay 为准 |
| ② 6 个擦边 area 清单及与 nav 文件一致性 | **9.5/10** | `region_apply` 复刻源码 + `mismatch=0`；分类阈值脚本明确 |
| ② 擦边 **不会早触发切图**（c1 411 / c2 3573，关门时门扇挡 8u 可达差） | **8/10** | 核心依赖“门关闭时碰撞面挡在门原点附近 ±4u”的 [推断]；即使门厚为 0（玩家中心最多离门 16u）仍够不到触发带（需离门 20u 才能站到带内），结论方向不随门厚改变；实机请以“门关 → 观察 10s 不切图”复核 |
| ② 不破 zone；c3 终点区只有 1 area 的根因是 z top=-748 比 nav 地板 -747.96875 低 0.03125u | **9/10** | 由脚本 `all_hits` + `metro_c3.nav` 3799/12 实际 z 计算；源码 `areaExtent.hi.z += 1` 只加 hi 已核对（terrornav.cpp:6116 / nav.h:214-219） |
| ③ NAV Dijkstra 路径/长度/hops/sloped/narrow 等数据 | **8.5/10** | 基于 379 等 nav center 与连接表的确定性计算（`metro_study_r681.json → route`）；真实 W+鼠标路线可能偏离中心线 ±100u，长度/hops 为最短中心路径口径，不是玩家实际操控轨迹 |
| ③ 真实走图顺序与门交互结论（起终点门为唯一交互门、c3 在门前 ~116u 触碰 EndGame） | **8.5/10** | 门/trigger 均来自 VMF 实体坐标 + 源码；`finale_end_trigger` 触碰按玩家半宽 16u 估算，实机坐标可能 ±几 u |
| ③ `m_flAutoReturnDelay` 默认 0 → 门全开后 ~0.1s 自动关 | **6.5/10** | [推断]：构造函数未赋初值 + keyfield 缺省 + 引擎零初始化；未实机验证。测试口径已兼容“自动关”与“不自动关（按 E 关）”两种情形 |
| ③ BOT 在 c1/c2 终点门外 411/3573 处可能“已到 checkpoint 等待”导致 `m_isSurvivorOutside` 卡切图 | **8/10** | 源码 `scp.cpp` + `changelevel.cpp:264-340` 逻辑确定；实际 bot 是否真会停在 411/3573 取决于其走位（让路最远点 3949/855），测试时按 §3.7 观察并复现确认 |

**未做的事（严格只读边界）**：未启动游戏/未编译/未改 `D:\L4D2_Work\l4d2_src`、地图 VMF/NAV/BSP、仓库、autopilot、STATE/QUEUE；未提交 git；未删除/移动任何输入文件。`D:\L4D2_Work\_r681_study\` 下仅新增本次学习产物（脚本/JSON/报告/临时探查脚本，临时脚本可后续经回收站清理，本次保留以便复核）。