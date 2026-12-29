# R680 学习记录：L4D2 官方检查点转场在 metro 地铁主题的适用性与风险

> 只读学习线产出（R680 自动巡航轮次的学习子任务）。
> 约束：仅写 `D:\L4D2_Work\_r680_study\`；不改仓库代码、不启动游戏、不编译、不碰 autopilot 锁与文件、不提交 git。
> 日期：2026-12-29　环境：本机 Windows（仓库副本已脱敏）
> 输入快照：`D:\L4D2_Work\_r680_work\out_r680\metro\metro_c{1,2,3}.vmf`（2026-12-29 19:29/19:30/19:31 快照，只读）
> 增量对照：r676 / r677 / r678 学习报告（local，无 URL）；本地源码 `D:\L4D2_Work\l4d2_src\l4d2_src-main\game`。
> 引用索引：同目录 `sources_r680.json`（路径 + 行号 + 关键引文）。

---

## 0. 一句话结论

**适用**：R680 快照的 metro 三关吃 `--checkpoint-changelevel` 后，c1→c2、c2→c3 的官方检查点转场在静态规则/几何核对中 **90/90 PASS**；c3 仍停在旧终局链（无 `info_changelevel`、终点属性区不抬、终点门仍叫 `checkpoint_entrance`、`finale_end_trigger→game_end` 原样），与 build 脚本 R680 注释的门控意图一致。

**metro 相对 city/highrise 的唯一实质差异**：终点屋坐在地铁站厅/月台层，400×400 的 `func_nav_attribute_region` XY 边缘会**擦到门外月台/门口斜坡的 1~2 块小 NAV area**（25×25 ~ 50×75，z=-723.97 或坡面），它们会一起被打上 CHECKPOINT/NO_MOBS（已逐块列出，见 §4.2）。经静态验证：不造成触发体提前触发、不撑破 checkpoint extent/outwardFacing、门枚举仍只命中各自的门。

**仍需实机确认**（本学习线不启动游戏）：`console.log` 是否出现 `landmark embedded in solid` 警告；实机换关落点、`z_checkpoint_debug 1` overlay 的 zone 数量/OUTWARD 标记。

---

## 1. 引擎规则（源码逐条核对；本地 2009 L4D2 源码树）

### 1.1 info_changelevel

| 规则 | 源码 | 说明 / metro 实测 |
|---|---|---|
| 必须是 brush entity（可无 `origin` 键） | `changelevel.cpp:169-230`；`checkpoint.cpp:107-132` | `UTIL_FindEntityByClassnameNearest` 用 `WorldSpaceCenter()` 算距离 → brush 的 bbox 中心即实体中心（metro c1 刷体中心 `(4649.98, 2998.99, -676)`，同 r678 对 city 的认知） |
| Spawn 硬校验 | `changelevel.cpp:169-191` | `map` 空 / `map` 等于当前图 / `landmark` 空 → 直接 `UTIL_Remove`。 metro：c1→`metro_c2`、c2→`metro_c3`，landmark 非空 ✓ |
| `spawnflags=0` 才会工作 | `changelevel.cpp:195-213` | 带 `SF_CHANGELEVEL_NOTOUCH` 会被移除；为 0 时 `SetTouch` + `ChangelevelThink` 于 `10.0 + (entindex()%10)*0.1` 秒首次思考、之后每 1.0s（344-352） |
| "在里面"的判定 | `changelevel.cpp:264-340` | 幸存者：`IsTouching(actor)`（物理 touch 列表，`triggers.cpp:518-523`）**且** `GetLastKnownArea()->HasSpawnAttributes(SPAWN_CHECKPOINT)`；且至少一名人类在里（或全 bot 队）→ `m_isSurvivorInside`。僵尸：`IsTouching` 且有 CHECKPOINT → `m_isZombieInside`（阻塞换关） |
| 换关条件 | `changelevel.cpp:344-457` | 幸存者在里 + 僵尸不在里 → `TheTerrorNavMesh()->GetCheckpoint(WorldSpaceCenter())`（`checkpoint.cpp:864-880`，以刷体中心 ±100..±1000 递增盒找重叠 zone）→ `AreAllDoorsClosed()` 为真 → 无人在外 → `StartChangeLevel`。门开则 `return`（412-415） |
| 门事件来源 | `props.cpp:8178-8202` | `prop_door_rotating_checkpoint` 的 `OnDoorOpened/OnDoorClosed` 会在门 `WorldSpaceCenter` **2000u** 内找最近 `info_changelevel`，推 `CheckpointDoorOpened/Closed`。**VMF 门不需要写 connections**——metro 三关门均无 connections（实测），走的是引擎就近绑定 |
| landmark 嵌实体检查 | `changelevel.cpp:497-514` | `Activate()` 用 `GetClusterForOrigin(landmark)`；<0 时 Warning："info_changelevel to map %s has a landmark embedded in solid! This will break level transitions!"。静态无法算 cluster → 实机看 console |
| 启动换关 | `changelevel.cpp:613-700` | 记录 `s_landmarkPosition = landmark->GetAbsOrigin()`（632-637）→ `LockAllDoors()` → `map_transition` 事件 → `OnBeginTransition` → 冻结 → 0.5s + `ChangeLevelPauseInterval` 后 `DirectorChangelevel(map,NULL)` |

### 1.2 info_landmark

- 引擎只按名字在当前图 `FindEntityByName` 找（`changelevel.cpp:632-637`）；下一图用 `GetTransitionedLandmarkOffset()` = 新图 landmark 坐标 − 旧图记录的 `s_landmarkPosition`（`changelevel.cpp:70-81`）。**旧图找不到 → s_landmarkPosition=(0,0,0) → 全部错位**，所以双向同名配对必须成立。
- 命名门控（`coord2map.mjs:7493-7510`）：起点屋恒 `landmark_<本图>`；终点屋仅在有下一关时 `landmark_<下一关>`；无下一关（c3）保持旧名 `checkpoint_landmark`。
- z：官方模式 = `z0+32 = -740`（地板顶 −748 上方 8u）；c3 终点旧名保留 `z0+4 = -768`（地板下 20u，但该名**无任何引用**，无害——实测定名）。
- metro 跨图配对与偏移（实测）：
  - c1 终点 `landmark_metro_c2 (4649.98, 2998.99, -740)` ↔ c2 起点 `landmark_metro_c2 (-1260.18, -1252.62, -740)` → **offset (−5910.16, −4251.61, 0)**
  - c2 终点 `landmark_metro_c3 (3131.41, 4564.97, -740)` ↔ c3 起点 `landmark_metro_c3 (-1386.09, -1059.98, -740)` → **offset (−4517.50, −5624.95, 0)**
  - 两次 offset 的 z 均为 0 → 过图后落点高度与起点屋地面一致（不会悬空/穿地）。
- 起点/终点 landmark 均位于房间 XY 中心、同高有武器生成点（`weapon_pistol` z=-740）→ 静态无遮挡（c1 起点 landmark 下最近 NAV 面 z=-747.97，高度差 7.97u ≈ 8u ✓）。

### 1.3 SPAWN_CHECKPOINT / SPAWN_PLAYER_START / SPAWN_NO_MOBS 与「属性区顶面高度」

位值（`terrornav.h:128-138`）：`SPAWN_FINALE=0x40`、`SPAWN_PLAYER_START=0x80`、`SPAWN_CHECKPOINT=0x800`、`SPAWN_NO_MOBS=0x2000`、`SPAWN_RESCUE_CLOSET=0x10000`。

**常规开图（热路径，R680 metro 实际依赖的路径）**
1. `TerrorNavMesh::PostLoad`（`terrornavfile.cpp:394-417`）：遍历所有 `func_nav_attribute_region` → `AcceptInput("ApplyNavAttributes")`；
2. `CFuncNavAttributeRegion::InputApplyNavAttributes`（`terrornav.cpp:6099-6144`）：
   - 逐 area：`areaExtent.hi.z += 1.0`（6116）→ `regionExtent.IsOverlapping(areaExtent)`（6117）→ `ClipRayToEntity` 且 `tr.startsolid`（6122-6124）→ 命中；
   - `SetSpawnAttributes( GetSpawnAttributes() | m_spawnflags )`（6126）——**OR**，两个同 bbox 的 attr 区（2176 区 + 8192 区）正确叠加为 10368 / 10240 → **r678 的 R1「重叠区覆盖风险」按源码判定已解除**。
3. **顶面高度规则**：`IsOverlapping` 要求 `region.max.z >= area.min.z`。地板 nav z = −747.96875（=z0+24+0.03125）；
   - 旧顶 `z0+24 = −748` → −748 < −747.97，**判假**（这正是 r664 nav 里 c1 全图打位=0、c2/c3 仅门口斜坡 0x2800 的原因：斜坡 area 的 z 范围跨到 −767.97..−747.97，与 −748 顶面仍重叠）；
   - R680 抬到 `z0+24+64 = z0+88 = −684` → 比地面高 **64u**，且低于房顶 `z1=−580`（不碰屋顶层 z=−563.97 的 nav 面）→ 整间地面 12~15 块 area 全部命中（实测）。
4. **nav_generate 路径**（`TerrorNavMesh::PostCustomAnalysis`，`terrornav.cpp:4596-4863`）：先 attr 区（4809-4821），再逐个 `info_changelevel` 用 `CheckpointSetter` 对与刷体 extent 重叠且 `HasNodes()` 的 area **SET** 为 `SPAWN_CHECKPOINT`（`terrornav.cpp:4527-4540, 4855-4863`）。**这条只在生成 NAV 时跑，常规开图不跑**；SET 会覆盖 8192，但开图 PostLoad 的 attr 区 OR 会补回，无净问题。
5. 开图后 `TerrorNavMesh::OnServerActivate`（`terrornav.cpp:2857-2881`）→ `InitializeCheckpoints()`（`checkpoint.cpp:777-816`）：**连续连通**的 0x800 area 各自成一个 Checkpoint zone → `OnRoundRestart()`（`checkpoint.cpp:170-252`）：
   - `extent` = zone 内所有 area 包围盒的并集（51-61）；
   - `dist = extent.hi.DistTo(extent.lo)`（**3D 对角线**，178）；
   - 以 `dist` 为半径在 extent 中心用 `FindEntityByClassnameNearest` 找最近 `info_changelevel`（179-182，WorldSpaceCenter）；
   - `m_outwardFacing = info && info->IsValidChangelevel()`（186）→ 起点 zone 的 `dist` 只有 ~500u，离异屋刷体 7.3k u，**不会误配**（outwardFacing=false，官方起点屋行为：全队进后开门放僵尸，`checkpoint.cpp:445-482`）；终点 zone 距离/对角线比 ~0.14~0.17 → **true**；
   - 门枚举 bbox：extent 外扩 `slop = GenerationStepSize*2 = 50`（`nav.h:21`），z 顶再加 `HumanHeight=72`（`checkpoint.cpp:190-209`）；命中 `prop_door_rotating_checkpoint` → 进 `m_propDoors` 并 `CheckpointDisable(true)`；
   - `AreAllDoorsClosed()`：`m_propDoors.Count()==0` 直接 **false**（626-629）→ 终点 zone 必须枚举到终点门，否则永远"门没关"、永不换关（实测枚举正确）。
6. 开图后属性区顶面抬高的**副作用边界**：`attr` 区 400×400 的 XY 若擦到门外月台/斜坡 area，因其 z 落在 `[−772, −684]` 内也会被一起 OR 打位（见 §4.2 逐块清单）。

### 1.4 安全屋双门命名

- 生成门控（`coord2map.mjs:7613-7625`）：`_clDoorName = (checkpointChangelevel && isRescue && _clHasNext) ? "checkpoint_exit" : "checkpoint_entrance"`。
  - c1/c2：起点 `checkpoint_entrance`，终点 `checkpoint_exit`；
  - c3：两门皆 `checkpoint_entrance`（旧链，不动）。
- 引擎用途：
  - `DoorUnlockedFilter`（`props.cpp:6685-6695`）：实体名等于 `checkpoint_exit` 的锁门仍会被绘制（可见性/提示用）；
  - `terrornav.cpp:3952` 同名判断只是 `ZombieDebugPrint` 日志；
  - `IsCheckpointExitDoor()` 实际由 `m_hasUnlockSequence` 决定（`props.cpp:8001-8004`）——本包 `checkpoint_door_-02.mdl` 无 unlock 序列（r678 已核）→ 两侧门 false，**改名不代表解锁/versus 判定改变**；
  - 门事件由引擎就近 2000u 找 `info_changelevel` 自动推（§1.1），不依赖名字；但 2000u 要求终点门到刷体中心 ≤2000u（metro 实测 **194.99u**），起点门 7455u（>2000，不会串扰 ✓）。

### 1.5 c3 终局链边界（metro 本轮「旧链保持」）

- build 脚本对 `metro` 三关统一追加 `--checkpoint-changelevel`（`build_type_campaign.ps1:1231-1236`），c1/c2 额外 `--next-map <下一关> --finale-chance 0`（1226）；c3 不传 `--next-map`。c3 的「旧终局链保持」由 coord2map 内部**按有无下一关门控**，不需要 build 脚本特判：
  - `_clHasNext = nextMap 非空且非 credits`（`coord2map.mjs:7497-7498`）；
  - `_clEndActive = checkpointChangelevel && isRescue && _clHasNext` → c3 = **false**（7504）→ **不生成 info_changelevel**（7521-7533）；
  - c3 终点 landmark 名保持 `checkpoint_landmark`、z 保持 `z0+4`（7505-7510）；
  - c3 终点门保持 `checkpoint_entrance`（7616）；
  - `_clAttrRaise = checkpointChangelevel && (!isRescue || _clHasNext)`（7546）→ c3 终点 **false** → `_clAttrTop = z0+24 = −748`（7547）→ 不刷地面 0x800（实测 `would_overlap_floor=0`）；c3 起点仍抬 `z0+88=−684`、打 2176；
  - `_officialFinaleShed = isRescue && opt.finaleRescue===true && !opt.island`（7554）→ metro 未传 `--finale-rescue` → false → c3 终点仍生成 `attr_checkpoint_room(2048)` + `attr_nomobs_room(8192)`（不抬）；
  - `_officialClMode = checkpointChangelevel && nextMap 非空且非 credits`（7822）→ c3 = false → 仍走旧链：`game_end finale_game_end` + `point_servercommand finale_endcmd` + `trigger_multiple finale_end_trigger`（`OnStartTouch → finale_game_end.EndGame`）；metro 的触发盒是 **±300 = 600×600**（`coord2map.mjs:7837-7838`），实测 c3 bbox `[4258.77, 2837.06, −760] – [4858.77, 3437.06, −368]`，中心 = 终点屋中心 `(4558.77, 3137.06)`。这就是「进屋（600×600 内）→ EndGame」的旧链，与 r664 一致。
- 因此 metro c3 **只吃到**：起点 `landmark_metro_c3`（供 c2 落地）、起点 attr 2176；终点与终局链保持旧样。

---

## 2. R680 metro 快照实测数据

### 2.1 快照与校验和

| 图 | VMF sha256 | 字节 | VMF mtime | 对应 NAV（r664，未重生成） |
|---|---|---|---:|---|
| metro_c1 | `43d6e8cc12d1293980e81a00eb93c3cc0c6507d90ec7348687a6f8be57d98e27` | 5,184,598 | 2026-12-29 19:29:11 | `_r664_work\nav\fixed\metro_c1.nav` 1,351,371 B（12-28 14:12） |
| metro_c2 | `5c5cb1b383b0dc8fc55bb7d5577132922b119778ccda1114817bcf27008a7215` | 5,159,266 | 2026-12-29 19:30:14 | `metro_c2.nav` 1,296,714 B |
| metro_c3 | `a32e1a15f67be3c557013fb3aeb7367771e8664271b87a109e4f70b99c898332` | 5,231,501 | 2026-12-29 19:31:27 | `metro_c3.nav` 1,628,080 B |

> 注：NAV 是 r664 旧文件；本次做的是「用 r664 NAV 的几何 + R680 VMF 的实体」静态核对（几何未变：房间/门/landmark 坐标与 NAV 地面区一致，误差 0.03u 内）。若主线随后重新 navgen 或改 VMF，需重跑脚本。

### 2.2 每图检查点实体（R680 VMF 实测）

| 项 | metro_c1 | metro_c2 | metro_c3 |
|---|---|---|---|
| 起点 attr（2176=PLAYER_START\|CHECKPOINT） | z `[−772,−684]`，房中心 `(−993.86,−1648.32)` | z `[−772,−684]`，房中心 `(−1260.18,−1252.62)` | z `[−772,−684]`，房中心 `(−1386.09,−1059.98)` |
| 终点 attr（2048；c3 不抬） | z `[−772,−684]`，房中心 `(4649.98,2998.99)` | z `[−772,−684]`，房中心 `(3131.41,4564.97)` | z `[−772,−748]`，房中心 `(4558.77,3137.06)` |
| `attr_nomobs_room`（8192） | 与各自 attr_checkpoint_room bbox 完全相同（同顶） | 同左 | 同左 |
| `info_changelevel` | 1 个 brush，376×376×144，z `[−748,−604]`，中心 `(4649.98,2998.99,−676)`；`map=metro_c2`、`landmark=landmark_metro_c2`、spawnflags 0、targetname `checkpoint_changelevel_metro_c2` | 1 个 brush，同尺寸，中心 `(3131.41,4564.97,−676)`；`map=metro_c3`、`landmark=landmark_metro_c3` | **无** |
| landmarks | `landmark_metro_c1`(起点屋)、`landmark_metro_c2`(终点屋)、`rescue_room`(旧名) | `landmark_metro_c2`、`landmark_metro_c3`、`rescue_room` | `landmark_metro_c3`、`checkpoint_landmark`(旧名,z=−768)、`rescue_room` |
| 门 | 起点 `checkpoint_entrance`、终点 `checkpoint_exit`（均 `checkpoint_door_-02.mdl`、无 connections） | 同左 | 两门均 `checkpoint_entrance`（无 connections） |
| 旧终局链 | `game_end` 0、`trigger_multiple` 0、`trigger_finale` 0 | 同左 | `game_end` 1 (`finale_game_end`)、`trigger_multiple` 1 (`finale_end_trigger`)、`trigger_finale` 0 |
| `point_servercommand` | 2：`metro_keycmd`、`metro_mech_cmd`（地铁机关，**非**旧换关链） | 2：同上 | 3：同上 + `finale_endcmd`（旧链） |

### 2.3 几何/NAV 核对（r664 NAV + R680 VMF；脚本自动跑出 90/90 PASS）

| 图 | 地面 nav z | attr 顶−floorTop | 起点/终点地面 area 数 | 终点 checkpoint zone（连通 0x800）| 对角线 | 到 info_changelevel 3D 距离 | outwardFacing 模拟 | 门枚举命中 |
|---|---|---:|---:|---|---:|---:|---|---|
| metro_c1 | −747.97 | 64u | 12 / 15 | 16 area（15 地面+1 月台边） | 570.59 | 77.44 | true | 仅 `checkpoint_exit` |
| metro_c2 | −747.97 | 64u | 10 / 7 | 8 area（7 地面+1 斜坡） | 531.88 | 91.42 | true | 仅 `checkpoint_exit` |
| metro_c3 | −747.97 | 64u（起点）/0（终点） | 14 / 0（不涂） | 1 area（旧 0x2800 斜坡 513） | 59.37 | 无 info_changelevel | false | 仅 `checkpoint_entrance` |

- 起点 zone 的 `dist_to_changelevel`：c1 7324.98 / c2 7308.58（>> 对角线 ~500）→ outwardFacing=false ✓（不会误配）；起点 zones 门枚举均只命中 `checkpoint_entrance` ✓。
- 信息刷体与终点 attr **XY 同心 0.00u**（z 差仅因刷体高 144 / attr 高 88，中心距 52 为 z 差）；刷体中心距 ≤1000u（GetCheckpoint 搜索窗）✓。
- 起点门到信息刷体 7455.8u（>2000，不串扰）；终点门到刷体 194.99u（≤2000，门事件可达）✓。
- 刷体 bbox 内**无非终点屋地面 NAV 面**混入（z 与 XY 均查；`otherAreas=[]`）✓。
- 刷体 XY 内缩 12u 导致 1 块边角地面 area 部分在刷体外：c1 最大条带 **10.99u**（area 322），c2 **1.97u**（area 438）——均 ≤ 玩家碰撞半宽 16u，玩家站该 area 任意位置 AABB 都会与刷体相交（`IsTouching` 是碰撞壳 touch），且该 area 自身也被 attr 区刷 2048 → 不影响触发。
- **attr 区圈到的非地面层（otherLayer）逐条**：
  - c1 起点：1431（25×25，z=−735.97，房内门口台阶）；1432（25×25，坡 −735.97..−723.97，房外）→ 2 块
  - c1 终点：403（50×75，z=−723.97 = 月台面，房外擦边 1.01u）→ 1 块
  - c2 起点：1273（25×25，z=−723.97 月台面）→ 1 块
  - c2 终点：436（25×50，坡 −767.97..−747.97，房外）→ 1 块
  - c3 起点：1551（25×25，z=−723.97 月台面）→ 1 块
  - c3 终点（旧高顶 −748）：513（25×50，坡 −767.97..−747.97，房外）→ 1 块（r664 nav 里本来就带 0x2800=10240，本轮未变）
  - 还有 1~7 块 z=−563.97 的「屋顶层」area 在同一 XY 投影里，但 z 在 attr 顶 −684 之上 → **不会被刷** ✓
- 旧 r664 NAV 的既有打位（未被本轮改动）：c1 全图 0；c2 仅 area 436=0x2800；c3 area 513=0x2800 + 3 块 0x10000（info_survivor_rescue 300u 内生成的 RESCUE_CLOSET）。

---

## 3. 适用性判定（结论）

1. **c1、c2 可用官方检查点转场（metro）**：三件套（brush `info_changelevel` + 双名 landmark + 抬顶 attr 2176/2048）在该快照上全部静态成立；跨图同名配对/偏移/门事件/zone 对角线/门枚举均验证通过。
2. **边界符合**：c3 保持旧终局链（无 info_changelevel、终点 attr 顶 −748 不涂地面、终点门名 checkpoint_entrance、±300 `finale_end_trigger → game_end` 原样）；c3 仅新增「起点 landmark_metro_c3 + 起点 attr 2176」供 c2→c3 落地——与 build 脚本 R680 注释一致，不改变 c3 旧终局行为。
3. **metro 主题特有项不构成阻断**：站厅/月台高度（−724 比安全屋地板 −748 高 24u）只在 attr 区 XY 擦边 1 块小 area；`point_servercommand` 的 metro_keycmd/metro_mech_cmd 是地铁机关命令，**不是**旧换关链残留（审计时不要按"数量=0"误杀）。
4. **本轮范围外**：city/highrise c3 走的 `trigger_finale` 官方终局链（R677/R679）**不适用于 metro c3**；metro c3 仍「进屋即 EndGame」（game_end 空参数）。若以后给 metro c3 换 trigger_finale，必须单独评估（参考 R679 的 attr_finale_room/NO_MOBS/终点属性区重叠问题与 R677 的死接线清单），不能复用本轮。

---

## 4. 风险与残余项（按影响排序）

| # | 等级 | 项 | 事实/证据 | 处置建议 |
|---|---|---|---|---|
| R1 | 信息（非回归） | metro c3 仍是旧终局链：进终点屋 600×600 盒即 `finale_game_end.EndGame` | VMF 实测 bbox、`coord2map.mjs:7837-7846` | 验收 c3 不要按 R677 的 trigger_finale 判据；c3 只验「起点落点 + 终点照样结束」 |
| R2 | 低 | attr 区 400×400 XY 擦到门外月台/斜坡 1~2 块 area（见 §2.3 清单，最大 50×75），会被一起打 CHECKPOINT/NO_MOBS | `audit` JSON `would_overlap_other_layer` | 预期内（与 r678 city 门口台阶同类）；若想纯净可把 attr 区 XY 内缩到 380×380，但会牺牲贴墙地面覆盖，不建议为擦边改动 |
| R3 | 低 | 1 块边角地面 area 部分在 info_changelevel 刷体外（条带 ≤10.99u） | c1 area 322（10.99u）、c2 area 438（1.97u） | 条带 < 玩家半宽 16u，IsTouching 仍成立；无需改 |
| R4 | 低（源码已解） | 两个 attr 区同 bbox（2176/8192）依赖半开叠加 | `terrornav.cpp:6126` 为 OR；`PostLoad` 每图都会跑（`terrornavfile.cpp:402-414`） | 无需改；r678 的 R1 风险按源码判定解除 |
| R5 | 低（运行时依赖） | 0x800/0x80 不写入 r664 NAV 文件，全靠开图 PostLoad 的 attr region 补位 | r664 nav：c1 全 0；c2 仅 436；c3 仅 513+3×65536 | 勿删/勿改名 `func_nav_attribute_region`；验收用 `z_checkpoint_debug 1` 确认 zone 出现 |
| R6 | 需实机确认 | landmark 是否在 BSP 实体 cluster 外（`GetClusterForOrigin<0` → "embedded in solid"） | 静态：位于房中心、地板上 8u、净空 168u、同高有武器点；VMF 静态不能给 cluster | 实机开图先读 console.log，grep `embedded in solid` / `an info_changelevel`；遵守「跑自动测试前先读 console.log」规则 |
| R7 | 需实机确认 | 落点/实景：换关后幸存者是否落在 c2/c3 起点屋（offset z=0） | §1.2 已算 offset；需目视/坐标核对 | 进 c1 终点屋→关门→等 3~5s→应切 metro_c2，落点应≈起点屋中心、z≈−748 地面；c2→c3 同理 |
| R8 | 观察项 | r664 NAV 仍带旧的 10240 残位（c2 area436、c3 area513） | nav spawn_attr 分布 | 与 R680 语义一致（门口斜坡仍是 2048\|8192），不需要清；若重 navgen 会由 attr 区重刷 |
| R9 | 观察项 | navgen 时 `CheckpointSetter` 是 **SET** 2048（覆盖 8192） | `terrornav.cpp:4535` | 只在生成阶段；开图 PostLoad 的 attr 区 OR 会补 8192，无净影响。若直接查新生成 .nav 文件会看到刷体内只有 2048——不是 bug |

---

## 5. 可复用验收清单（给主线 / 下一轮）

**静态（本目录可复跑）**
```powershell
python D:\L4D2_Work\_r680_study\audit_metro_r680.py
# 预期: "== R680 metro checkpoint audit: 90/90 PASS =="
# 产出: D:\L4D2_Work\_r680_study\metro_checkpoint_audit_r680.json
```
- 若 VMF 更新：先记录新 sha256（脚本自动记 `vmf.sha256`），再跑；NAV 若重生成的也换成新路径（脚本 `NAV_DIR` 常量）。
- 检查点实体硬指标：每图 4 个 `func_nav_attribute_region`（2 房×2 区）；c1/c2 1 个 `info_changelevel`（brush 376×376×144，z `[−748,−604]`）；c3 0 个；c1/c2 无 `game_end/trigger_multiple/trigger_finale`；c3 恰 1 组旧链；门名按 §1.4 门控。

**实机（不属本只读学习线，留给主线）**
1. 开图前/后读 `console.log`，grep：`info_changelevel to map` / `embedded in solid` / `an info_changelevel`（预期无）。
2. `z_checkpoint_debug 1`：c1/c2 应各有 **2 个 zone**（起点 `UNUSED NO ZOMBIES`，无 OUTWARD；终点 `... OUTWARD`）；c3 起点 `UNUSED NO ZOMBIES`（无 OUTWARD）+ 终点 1-area 斜坡 zone（旧行为，无 OUTWARD）。
3. c1 终点：全队进屋（门可先开再关）→ 门关闭后 ~3–5s 切 `metro_c2`；检查落点 = c2 起点屋、z≈地面；回合/血量按官方 checkpoint 逻辑。c2→c3 同理。
4. c3 终点：进 600×600 旧触发盒 → EndGame（旧行为，非 bug）。

**不要做**
- 不要给 metro c3 补 `info_changelevel` 或抬 c3 终点 attr（会打破「旧终局链保持」边界，且 c3 无下一关）；
- 不要把 metro 的 `point_servercommand`（metro_keycmd/metro_mech_cmd）当旧换关链清理；
- 不要给 metro c3 加 `trigger_finale`（R677/R679 的适用面只到 city/highrise，metro c3 需要单独评估）。

---

## 6. 数据来源 / 复现产物

| 文件 | 说明 |
|---|---|
| `D:\L4D2_Work\_r680_study\audit_metro_r680.py` | 本次只读审计脚本（含中文注释；VMF 解析 + NAV 核对 + zone 模拟）|
| `D:\L4D2_Work\_r680_study\metro_checkpoint_audit_r680.json` | 完整结果（90 项 checks、每图实体/bbox/NAV 明细、checkpoint_zones 模拟）|
| `D:\L4D2_Work\_r680_study\r680_study_metro_checkpoint.md` | 本学习记录 |
| `D:\L4D2_Work\_r680_study\sources_r680.json` | 引用索引（本地源码行号 + 本地报告 + 快照路径/sha256）|

**未做的事（遵循只读约束）**：未改仓库源码/脚本、未改 VMF/NAV、未启动游戏、未编译、未碰 autopilot 锁与 STATE/QUEUE/TICK、未提交 git。

## 7. 置信度

- **静态结论（规则、几何、90/90 checks、跨图配对/offset）**：**8.5/10**（源码逐行核对 + 本地快照实测 + r664 NAV 支撑）。
- **实机行为（换关落点、landmark cluster、overlay 呈现）**：**7/10**（基于 2009 源码路径推演，未实跑；按 R6/R7 实机确认后可达 9）。
- **总体置信指数：8/10**。

> 信心指数依据：所有数字均来自本地文件实测（脚本可复跑）与本地源码行号；唯一不确定项是未实机的运行时行为与 BSP cluster 结果，已在 §4 R6/R7 标明。
