# R678 只读学习报告：官方检查点转场推广到 city / highrise（六图）

- 轮次：R678 只读学习线（承接 R676 单图试验、R677 c3 终局链）
- 日期：2026-12-29（本机 Windows）
- 硬约束：本轮**只读**。只写入 `D:\L4D2_Work\_r678_study\`；不启动游戏、不编译、不修改 `D:\L4D2_Work\repo`、`autopilot` 或其他目录。本报告所引 R678 代码/产物均为**只读快照**（主代理同时在工作树迭代，数值以本报告 §0 的 hash/时间点为准）。
- 结论一律带**逐条信心评分**（0–10，<7 视为低信心并醒目标注）。

---

## 0. 证据快照（本报告引用时的版本锚点）

| 对象 | 快照 |
|---|---|
| `repo\tool\coord2map.mjs` | 874,238 B，sha256 `35EAA65C8E369004…`（工作树未提交 diff：+R678 推广段，见 §4.1） |
| `repo\tool\build_type_campaign.ps1` | 111,988 B，sha256 `6363C2C007C94561…`（工作树未提交 diff：`-NoCheckpointChangelevel` 开关 + highrise 三关追加 `--checkpoint-changelevel`） |
| R678 六图 VMF | `_r678_work\out_r678\{city,highrise}\*_c{1,2,3}.vmf`，2026-12-29 14:43–14:54 生成（sha256 见 §4.2；city 三图 14:43–14:49，highrise 三图 14:52–14:54） |
| 本机 2009 源码 | `D:\L4D2_Work\l4d2_src\l4d2_src-main`（下称 `src/`，行号均指该树） |
| 官方 VMF 实证 | `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\sdk_content\DeadLine2\mapsrc\l4d_deadline01.vmf`、`l4d_deadline02.vmf`、`…\mapsrc\Your_First_L4D_Level_Tutorial\tutorial05_complete.vmf`、`tutorial05_part2_complete.vmf`（本轮脚本独立抽取，见 `audit_six_maps_r678.json`） |
| 关键产物 | `audit_six_maps_r678.json`（110/110 通过）、`audit_checkpoint_vmf.mjs`、`tmp\door_mdl_inspect_r678.json`、`sources_r678.json` |

> 注意：主代理在本学习期间仍在推进 R678（烘培/NAV/实机测试）；若上述 hash 变化，§4 的逐行引用需按新 diff 复核，但 §2/§3 的源码与官方证据、§5 的审计项清单不受影响。

---

## 1. 结论速览（逐条信心）

| # | 结论 | 依据 | 信心 |
|---|---|---|---|
| 1 | 官方检查点转场的完整闭环成立：`info_changelevel`(brush，`map`+`landmark`，spawnflags=0) ↔ `info_landmark`(两图同名) ↔ 终点屋 `func_nav_attribute_region`(0x800) ↔ `prop_door_rotating_checkpoint` 两扇门；`StartChangeLevel → OnBeginTransition(true) → OnBeginChangeLevel → 存实体 → 8s → DirectorChangelevel` | `src/.../changelevel.cpp:170-210, 356-480, 613-727`；R676 实机 | 9.5/10 |
| 2 | 官方 VMF 实证：`l4d_deadline01` 入口门 `checkpoint_entrance`（`checkpoint_door_02.mdl`）+ 出口门 `checkpoint_exit`（`checkpoint_door_-01.mdl`）；`l4d_deadline02` 起点屋有**单个** `attr_regions.start_region` spawnflags=**2176**（PLAYER_START\|CHECKPOINT），bbox z=[0,16]；tutorial05 入口 `checkpoint_entrance`、part2 出口 `checkpoint_exit` | 本轮 `audit_checkpoint_vmf.mjs` 直读 4 个官方 VMF；r676 学习线 | 9.3/10 |
| 3 | 过门判定（源码）：全员**存活且非 ghost 的幸存者**（含 3 BOT）都在 `info_changelevel` 刷体内、且至少 1 人踩在 `SPAWN_CHECKPOINT` nav 区、且至少 1 名非 BOT 人类、触发体内无僵尸、`AreAllDoorsClosed()` 为真、终点 checkpoint 门存在、`GetCheckpoint()`（±1000u 搜索）能命中 | `changelevel.cpp:264-356`；R676 正/负测 | 9.5/10 |
| 4 | 门控补充：门事件半径 2000u（`props.cpp:8178-8202` → `OnCheckpointDoorClosed/Opened`）；`CheckpointDoorOpened` 会置 `m_isDoorOpen=true` 令换关等待；门在 `Spawn()` 里 `m_bForceClosed=true`、`m_takedamage=DAMAGE_EVENTS_ONLY`（`props.cpp:8067-8080`） | 源码直读 | 9.5/10 |
| 5 | **人类玩家必须亲手关门（+USE）才触发换关**：BOT 仅在全 BOT 队或全部人类倒地时才去关 checkpoint 门（`survivorcheckpointreached.cpp:145-155`）；R676 探针是脚本每 1s 发 `Close` 才成 | 源码 + R676 探针 | 8.5/10 |
| 6 | 状态继承（源码清单）：HP/healthBuffer/fumes/incapacitated/复活计数/全部背包武器（含 clip/ammo/升级包/双持/上膛）/activeWeapon/手电/蹲/位置（landmark delta 平移）/视角；BOT 走 `SurvivorBotSaveData`（`playerchangelevel.cpp:1199-1390`）；R676 实测 host 73、BOT 66/61/56、`weapon_rifle` 全保持 | 源码 + R676 实测 | 9.0/10 |
| 7 | 弹药堆/物资跨图：`SaveEntities()` 按**出口 landmark 的 PVS**保存 `CWeaponCSBase`/`CWeaponSpawn`（含 `weapon_ammo_spawn` 的 `m_itemCount` 余量）/`CWeaponMeleeSpawn`/触碰刷体的物理道具；到达新图时 `RestoreTransitionedEntities()` 先**删除新图初始 checkpoint 范围 ±150u 内的 CWeaponSpawn**，再按 landmark 偏移重建旧图保存的物资 | `changelevel.cpp:1178-1259, 1299-1362, 934-977`；R676 console 19 行 Saving | 8.5/10 |
| 8 | 不走 intermission 的根因：旧链终点 `game_end` → `CGameEnd::InputGameEnd → EndMultiplayerGame()`（`maprules.cpp:241-252`，走结算/终局路径）；官方链是 `info_changelevel → TheDirector->OnBeginTransition(true) → DirectorChangelevel()`，不经过 `EndMultiplayerGame`，且 `IsTransitioned()==true` 才让 `GetInitialCheckpoint()` 生效 | 源码 + R676 console 0 条 "Going to intermission" | 9.0/10 |
| 9 | 起点屋 `PLAYER_START\|CHECKPOINT`(2176) 的收益：官方口径（VDC Checkpoints 明说出生区也要标 CHECKPOINT；deadline02 `start_region=2176`）；让 `GetInitialCheckpoint()` 在换关后命中起点屋（决定 BOT 重生点、物资还原锚点、`SafeAreaCheck` 的“初始安全区”）；副作用是与官方一致的“转场后 mission 统计不继承”（`playerchangelevel.cpp:960-979`） | 源码 + VDC + 官方 VMF | 8.5/10 |
| 10 | `checkpoint_exit` 改名的实际引用只有 3 处：`DoorUnlockedFilter`（锁定状态仍算可见，`props.cpp:6685-6695`）、`terrornav.cpp:3952` 调试文字、L4D1 官方 map 专属成就的 `player_entered_checkpoint` doorname 判断；六图 VMF 全文计数证明**没有任何 logic 输出/实体按名字引用** checkpoint_entrance/exit/landmark_* | 源码 + 本轮文本扫描 | 9.0/10 |
| 11 | 官方出口门模型 `checkpoint_door_-01.mdl` 含 `unlock`/`ACT_DOOR_ANIMTOUNLOCK` 字符串，我们用的 `checkpoint_door_-02.mdl` **不含** ⇒ `SelectWeightedSequence(ACT_DOOR_ANIMTOUNLOCK)` 为 -1 ⇒ `m_hasUnlockSequence=false` ⇒ `IsCheckpointExitDoor()` 恒 false，门在 `Spawn()` 不会被 `Lock(false)`、没有解锁动画（直接可开）；`checkpoint_exit` 名字对此无影响 | 本轮 VPK 提取 + 字符串扫描 `tmp/door_mdl_inspect_r678.json`；`props.cpp:8001-8004, 8067-8080, 8112-8115` | 8.0/10 |
| 12 | R678 六图静态审计 **110/110 PASS**（2026-12-29 15:0x 快照）：c1/c2 各有 1 个 brush `info_changelevel`（376×376×144，内缩 12u，底=地板顶，center=房中心，距房中心 0u）；landmark 逐边配对（city_c1→c2→c3、highrise_c1→c2→c3）；起点屋 attr=2176 且顶面 z0+88；终点屋 attr=2048 且顶面 z0+88；门名 c1/c2 = 入口 `checkpoint_entrance` + 出口 `checkpoint_exit`；旧链 `game_end`/`point_servercommand`/`finale_end_trigger` 全 0；c3 无 info_changelevel、`trigger_finale`=1、终点屋 attr 保持旧 z0+24（不抬） | `audit_six_maps_r678.json` | 9.5/10（针对该快照） |
| 13 | 架构必守规则（本轮审查重点）：**c3 也必须传 `--checkpoint-changelevel`**，否则 c3 起点 landmark 是旧名 `checkpoint_landmark`，与 c2 出口 `info_changelevel.landmark=landmark_city_c3` 断链（`GetInitialCheckpoint` 报 "Most gross danger! Cannot find Landmark"）。当前工作树 `build_type_campaign.ps1:1231-1232` 已是 highrise 三关统一追加（14:5x 快照），已规避；静态审计仍须保留该配对项 | 当前 diff + 本轮 `audit_checkpoint_vmf.mjs` 跨图配对检查 | 9.0/10 |

---

## 2. 官方检查点实体核对（源码 + VDC + 官方 VMF）

### 2.1 逐实体核对表

| 实体/机制 | 官方口径（源码/VDC） | 官方 VMF 实证 | 我方 R678 生成器 | 信心 |
|---|---|---|---|---|
| `info_changelevel` | **brush 实体**（`CBaseTrigger`，`Spawn` 后 `InitTrigger()`，`SF_CHANGELEVEL_NOTOUCH=0x0002` 不设时才 think/touch；键：`map`、`landmark`、`spawnflags`；坐标用 `WorldSpaceCenter()` 做 `GetCheckpoint()` 搜索）`src/.../changelevel.cpp:37, 170-210, 362` | deadline01/02、tutorial05 均为 brush；`l4d_deadline01` 1 个（→ deadline02）；`l4d_deadline02` 0 个（终局） | 仅 c1/c2（`_clEndActive = opt.checkpointChangelevel && isRescue && _clHasNext`）生成 1 个 brush，`map`=下一关名、`landmark`=下一关起点 landmark、`spawnflags=0` | 9.5/10 |
| `info_landmark` | **两图同名**；旧图用于 `SaveEntities()` 的 PVS 锚点与 `s_landmarkPosition`；新图由 `GetInitialCheckpoint()` 按 `GetTransitionedLandmarkName()` 查同名实体（查不到打 `Most gross danger! Cannot find Landmark named %s!` 并返回 NULL）；origin 必须在可走 nav 上方（不可嵌实体） | deadline01/02 同名 `landmark_manager` 同坐标；tutorial05/tutorial05_part2 同名 | 起点屋 `landmark_<本图名>`（z=floorTop+8）；c1/c2 终点屋 `landmark_<下一关名>`（z=floorTop+8）；c3 终点屋保留旧名 `checkpoint_landmark`（z0+4，不参与转场）；保留 `rescue_room` | 9.3/10 |
| `func_nav_attribute_region`（CHECKPOINT 0x800） | 2009 源码 `InputApplyNavAttributes()` 覆盖判定 `regionExtent.IsOverlapping(areaExtent)`（area 顶 +1.0 容差）+ `ClipRayToEntity` `tr.startsolid` 后 **`area->SetSpawnAttributes( area->GetSpawnAttributes() \| m_spawnflags )`**（OR）；`terrornav.cpp:6099-6144`（OR 在 6126） | deadline02 `start_region`=**2176**（0x80\|0x800），单个 region、bbox z=[0,16]；deadline01/tutorial 无 attr 区（老做法直接刷 nav） | `attr_checkpoint_room`：起点 2176（`2048\|128`，仅 `!isRescue`），终点 2048；顶面 `z0+24+64 = z0+88`（抬过 nav 行走面 z0+24.03125）；**c3 终点屋不抬**（保持 z0+24） | 9.0/10 |
| `func_nav_attribute_region`（NO_MOBS 0x2000） | 同上 OR 语义（源码层面）；R677 v5 实机反推现版 DLL 疑似“覆盖”（7.5/10，未反汇编）→ 见 §7 风险 R1 | 官方 VMF 未见单独 NO_MOBS 区（官方只在 nav 里刷位） | `attr_nomobs_room`=8192，与 `attr_checkpoint_room` **同框同高** z0..z0+88（两区完全重叠）→ 依赖 OR 语义 | 6.5/10（**<7**） |
| `prop_door_rotating_checkpoint` | 两扇：入口（玩家进安全屋用）与出口（离开安全屋用）；`Spawn()`：`SelectWeightedSequence(ACT_DOOR_ANIMTOUNLOCK)`≥0 ⇒ `m_hasUnlockSequence=true` 并 `Lock(false)`（门初始锁定，+USE 先播解锁动画再 `Unlock`）；`m_takedamage=DAMAGE_EVENTS_ONLY`、`m_bForceClosed=true`；`IsCheckpointDoor()=true`（只允许幸存者用、BOT/僵尸 `IsUsableByTeam` 限定 TEAM_SURVIVOR）；`OnDoorClosed/Opened` 找 2000u 内最近 `info_changelevel` 发输入 | deadline01：入口 `checkpoint_entrance` + `checkpoint_door_02.mdl`、出口 `checkpoint_exit` + `checkpoint_door_-01.mdl`；deadline02：`checkpoint_exit`；tutorial05：`checkpoint_entrance`；tutorial05_part2：`checkpoint_exit` | 两扇均 `models/props_doors/checkpoint_door_-02.mdl`；c1/c2：起点 `checkpoint_entrance`，终点 `checkpoint_exit`；c3：两扇都 `checkpoint_entrance`（`_clDoorName` 仅 `isRescue && _clHasNext` 改名） | 8.5/10 |

**SPAWN 属性位（`src/.../terrornav.h:118-155`，10/10）**：`SPAWN_FINALE=0x40`、`SPAWN_PLAYER_START=0x80`、`SPAWN_CHECKPOINT=0x800`、`SPAWN_NO_MOBS=0x2000`、`SPAWN_RESCUE_VEHICLE=0x8000`、`SPAWN_RESCUE_CLOSET=0x10000`；`SPAWN_SAVED_ATTRIBUTES` 含 PLAYER_START/CHECKPOINT 等。故 `2048|128=2176`、`2048|8192=10240`、`2176|8192=10368`。

### 2.2 本轮官方 VMF 抽取实测（`audit_six_maps_r678.json` → `files[key=deadline01/02/tutorial05/…]`）

| 官方图 | info_changelevel | info_landmark | 门（name@origin） | attr region | 信心 |
|---|---|---|---|---|---|
| l4d_deadline01 | 1（→ l4d_deadline02） | 3（`landmark_manager` 等） | `checkpoint_entrance@(575.68,675,52.37)`、`checkpoint_exit@(175.4,575,52.37)` | 0 | 9.5/10 |
| l4d_deadline02 | 0（终局） | 3（`landmark_manager` 同 deadline01） | `checkpoint_exit@(-37.58,-548.3,52.37)` | 1：`start_region` sf=**2176**，bbox z=[0,16]（x/y 见 JSON） | 9.5/10 |
| tutorial05_complete | 1（→ tutorial05_part2） | 2（`landmark_manager`、`landmark_tutorial04`） | `checkpoint_entrance@(1504,2036,80)` | 0 | 9.5/10 |
| tutorial05_part2_complete | 0（终局） | 3（`landmark_manager` 等） | `checkpoint_exit@(1504,2036,80)` | 0 | 9.5/10 |

（模型名由 R676 学习线对官方 VMF 的逐行摘录得到；本轮脚本未解析 `model` 之外字段以外的内容，模型结论信心 9.0/10。）

### 2.3 VDC 证据（2026-12-29 实抓 + 仓库缓存 `repo\valve-wiki\pages\…`）

- **L4D Level Design/Checkpoints**（缓存 `.wikitext:13-29`）：
  - *"A Checkpoint room is the 'safe room' that the Survivors enter to transition from one level to another."*
  - 注记（L14）：*"The spawn area at the beginning of the campaign should also be marked with CHECKPOINT in order to designate it as a 'safe area'. The Director will not start the game until a survivor steps out of the safe area."* → 直接支持起点屋同时标 CHECKPOINT。
  - 检查点屋要求（L19-23）：Checkpoint door（玩家进房屋的门）、`info_changelevel` brush、`info_landmark`、房间内带 CHECKPOINT 的 nav 区、目标关。
  - 目标关要求（L27-29）：Checkpoint door（出房屋的门）、**与上一关同名的 `info_landmark`**、房间内 CHECKPOINT nav 区。
  - L70 入口门 `Name: "checkpoint_entrance"`。信心 9.5/10。
- **Info_changelevel**（VDC，web_fetch 2026-12-29）：brush 实体，键 `map`/`landmark`/`spawnflags`；用于“当玩家触发时切到指定 map 的 landmark 位置”。信心 9/10。
- **Info_landmark**（VDC）：点实体，需在两图**同名**，决定两图对齐偏移；应放置在可行走面上方，不得嵌入实体。信心 9/10。
- **Prop_door_rotating_checkpoint**（VDC）：L4D 专用 checkpoint 门，模型 `checkpoint_door_01/02.mdl` 经 `door_options` keyvalues 区分入口/出口（`-01`/`-02` 等带负号变体为出口用）。信心 8.5/10。
- **Dissection of Official L4D2 Campaigns**（缓存 `.wikitext`）：官方多图中 `info_changelevel`（非终局关 1 个/图）、`info_landmark`（按转场边 1~2）、`prop_door_rotating_checkpoint`（中间图 2 个、首图/终局图 1 个）。信心 8.5/10（VDC 表格行号 L502/L514/L600 等）。

---

## 3. 机制梳理：过门 / 门开关 / 状态继承 / 避免 intermission / 起点屋 / 终点门

### 3.1 多幸存者 + 3 BOT 过门（`changelevel.cpp:264-356`）
判定要点（按代码顺序）：
1. 收集器 `InfoChangelevelPlayerCollector` 枚举所有玩家（`CTerrorPlayer`，BOT 即 `SurvivorBot` 也是玩家对象）：跳过非幸存者团队、死亡（`!IsAlive()` 或 `IsDead()`）、ghost、NOCLIP、未触碰刷体的；**剩余的所有活着幸存者都必须在该刷体内**，并且至少有 1 名非 NOCLIP 人类（`TheDirector->IsAllBotSurvivorTeam() || !player->IsBot()`）。
2. 触发体内存在 `CTerrorPlayer` 以外的僵尸（`zombieNo`）→ 不算。
3. 至少一名“入屋者”所在 nav 区带 `SPAWN_CHECKPOINT`（`pPlayer->GetLastKnownArea()->HasSpawnAttributes(SPAWN_CHECKPOINT)`）→ 否则不换关；`GetLastKnownArea()` 允许与位置 nav 不同（R676 探针与源码注）。
4. `checkpoint = TheTerrorNavMesh()->GetCheckpoint( WorldSpaceCenter() )`（距刷体中心 ≤1000u，`checkpoint.cpp:864-884`）必须命中，且 `checkpoint->AreAllDoorsClosed()`（`checkpoint.cpp:626`）为真；否则记录 `m_isDoorOpen` 等待。
5. `IsTransitionAllowed` 与防重入（`m_isActivated`）。
6. 若有人在屋外：语音提示（`VoiceBank`）不换关。

**对 3 BOT 的含义**：3 个 BOT 与人类一样计入“全员在体内”，**离得远的 BOT 会卡住换关**（这既是官方严格性，也是验收时最容易漏的失败模式）。R676 实测 4 人（1 host + 3 BOT）全部在屋时通过；但探针是靠 `SetOrigin` 把 BOT 塞进屋的，**真实 BOT 寻路跟随入屋未实测**（6.5/10，见 §7）。

### 3.2 门开关与门事件（`props.cpp` / `checkpoint.cpp` / `changelevel.cpp`）

| 阶段 | 源码行为 | 依据 |
|---|---|---|
| 生成 | `m_hasUnlockSequence = SelectWeightedSequence(ACT_DOOR_ANIMTOUNLOCK) >= 0`；有解锁序列则 `Lock(false)`（初始锁定）；`m_takedamage=DAMAGE_EVENTS_ONLY`、`m_bForceClosed=true` | `props.cpp:8067-8080` |
| 玩家 +USE 锁定门 | 若无解锁序列 → `Unlock()` 直接解锁；若有 → 播 `Doors.Checkpoint.Unlock` + `ACT_DOOR_ANIMTOUNLOCK`，动画结束 `Unlock(false); m_takedamage=DAMAGE_YES` | `props.cpp:8084-8116, 8159-8174` |
| 门开 | `OnDoorOpened` → 2000u 内最近 `info_changelevel` 收 `CheckpointDoorOpened` → `m_isDoorOpen=true` → 换关判定等待 | `props.cpp:8192-8202`；`changelevel.cpp:451-466` |
| 门关 | `OnDoorClosed` → 同 2000u 找 `info_changelevel` → `CheckpointDoorClosed` → 下一帧判定（全员在体内 + 门全关 → `StartChangeLevel`） | `props.cpp:8178-8188`；`changelevel.cpp:461-479` |
| 换关开始 | `LockAllDoors()` 把 checkpoint 范围（extent+50）内 `m_takedamage==DAMAGE_EVENTS_ONLY` 的门 `Lock(true)`；`OnBeginTransition(true)`、`OnBeginChangeLevel`、`SaveEntities()`、全员 `Freeze`、0.5s 后等 `changelevel_pause_interval=8s` → `ChangeLevelNow → DirectorChangelevel(map)` | `changelevel.cpp:613-727`；`checkpoint.cpp:647` |
| 起点安全屋门 | `Checkpoint::OnRoundRestart` 对非 outwardFacing 的 checkpoint（起点屋）`CheckpointDisable(true)`（`m_disabledByCheckpoint=true`，僵尸不能开）；全部人类离开起点区 → `OnCheckpointLeft → CheckpointDisable(false)` | `checkpoint.cpp:170-249, 375-465, 467-516`；`props.cpp:5072-5076` |
| BOT 与门 | BOT **不主动开** checkpoint 门（有人类存活时）：`survivorcheckpointleaving.cpp:258` 注释“don't let bots open the checkpoint door if there are humans on the team” → `TryToSustain(RESULT_CRITICAL)`；BOT **不主动关** checkpoint 门（人类存活时）：`survivorcheckpointreached.cpp:145-155` 仅 `allSurvivorsAreBots || allHumansIncapacitated` 才关 → **有真人玩家时，必须由真人按 +USE 关门** | 8.5/10（源码；真人按键未实测） |
| 门可见性 | `checkpoint_exit` 名字在 `DoorUnlockedFilter` 里恒返回可见（门锁定也可见）；其它门规则 `!IsDoorLocked()` | `props.cpp:6685-6695, 6726` |

### 3.3 状态继承清单（转场保存/还原）

**玩家（含 BOT）**（`playerchangelevel.cpp`）：
- `CTerrorPlayer::OnBeginChangeLevel`（`1199-1239`）：全员 `PlayerSaveData`（非 bot 人类，丢弃正在执行动作的背包武器），`UTIL_LogPrintf("Saving %s for transition at …")`，`AddFlag(FL_FROZEN)`。
- `SurvivorBot::OnBeginChangeLevel`（`1358-1390`）：BOT 用 `SurvivorBotSaveData`（继承 `PlayerSaveData`，含 character/state/model/health/healthBuffer/incapacitated… 与武器列表）。
- 保存字段（`380-434`）：`health`、`healthBuffer`、`fumes`、`incapacitated`、`state`、`character`、`currentReviveCount`、`thirdStrike`、`missionReviveCount`、`hasUsedFlashlight`、`kills/deaths/score`；**背包武器枚举 `for (i=WEAPON_NONE+1; i<WEAPON_MAX; ++i) player->GetTerrorWeapon(i)` → `SetWeapon(weapon)`**（含急救包/止痛药/肾上腺素/投掷物/弹药升级包——它们都是玩家武器表中的 `CTerrorWeapon`）；`activeWeapon`、上次主/副武器与 ammo、`UPGRADE_*`（弹药升级）、`upgradedAmmoCount`（升级弹余量）、双持、上膛状态等。
- 还原：`player->SetHealthBuffer(...)`（`797`）、`mapDelta = GetTransitionedLandmarkOffset()`（`822`）、`Teleport`（`847`）、武器按 id 还原并 `Holster`、手电、`activeWeapon` 复原（`918`）。
- 回包 `player_transitioned` 事件（`999-1004`）。

**世界实体**（`changelevel.cpp`）：
- `SaveEntities()`（`1178-1259`）：以出口 `m_landmarkName` 的 `UTIL_EntitiesInPVS` 为视野，`IsEntitySaveable()`（`FCAP_DONT_SAVE` 排除；玩家及其持有物不动；`FCAP_ACROSS_TRANSITION` 或 `m_iGlobalname` 通过）收集：`CWeaponCSBase`（`SavedTerrorGun`/`SavedTerrorMeleeWeapon`/`SavedWeapon`）、`CWeaponMeleeSpawn`、**`CWeaponSpawn`（`SavedWeaponSpawn`：保存 `itemCount`、`model`、`weaponID`、`shadow`；`weapon_ammo_spawn` 是 `CWeaponSpawn` 子类，`m_itemCount` 就是弹药堆剩余可拾取次数，`itemweaponspawn.cpp:1306, 1410`）**、与刷体相接触且 `ShouldTransitionPhysicsProp` 通过的 `CPhysicsProp`。
- `RestoreTransitionedEntities()`（`1299-1362`）：取 `GetInitialCheckpoint()`（**必须非 NULL**，否则 `Failed to find checkpoint` 且不删新图物资）；在初始 checkpoint 范围 **±150u** 枚举所有 `CWeaponSpawn` 并 `UTIL_Remove`；再按偏移重建保存的 spawn / 武器 / 物理道具。
- **推论**：R678 之前起点屋不是 CHECKPOINT ⇒ `GetInitialCheckpoint()` 为 NULL ⇒ 到达新图时不会删起点屋自带的武器点，同时重建旧图带过来的物资 → 可能出现**双份物资**；R678 起点屋 2176 后走官方口径（先删后建），且 `GetInitialCheckpoint()` 生效还决定 BOT 的 `CheckpointRespawn` 与 `GetSpawnPosition` 兜底。信心 8.5/10（源码推理；未实机验“物资迁移”专测）。

**BOT 重生 / 初始点**：`CheckpointRespawn()`（`checkpoint.cpp:256-329`）与 `TerrorNavMesh::GetInitialCheckpoint()`（`926-964`，要求 `TheDirector->IsTransitioned()` 为真，否则 NULL）→ 全 `PLAYER_START` 区保持满血（`terrorplayer.cpp:2559-2571`）；`Checkpoint::GetSpawnPosition()`（`checkpoint.cpp:518-624`）在 checkpoint 没有 `info_survivor_position` 时用区域中心。

### 3.4 为何官方链不会触发 intermission

- 旧链：`trigger_multiple`(OnStartTouch) → `point_servercommand "changelevel X"` 与/或 `game_end` → `CGameEnd::InputGameEnd → g_pGameRules->EndMultiplayerGame()`（`maprules.cpp:241-252`）；`EndMultiplayerGame` 走终局/结算（`OnBeginTransition(false)`，不保存玩家与实体），也是 R674 修掉的 “3BOT finale intermission” 来源。
- 官方链：`info_changelevel` 的 `StartChangeLevel()` 调 `TheDirector->OnBeginTransition(true)` + `cterrorgamerules->OnBeginChangeLevel()`（`changelevel.cpp:678-682`）→ 8s 后 `TheDirector->DirectorChangelevel(map)`（`720-727`，引擎 `---- Host_Changelevel ----`），不经过 `game_end`/`EndMultiplayerGame`，`IsTransitioned()` 保持 true 供新图 `GetInitialCheckpoint()`/`TransitionRestore()` 使用。
- R676 实测 console：有 `---- Host_Changelevel ----`、`Map: city_c2`，0 条 `Going to intermission`、0 脚本错误。信心 9.0/10。

### 3.5 起点屋 `PLAYER_START|CHECKPOINT`(2176) 的收益与风险

**收益（源码逐条）**：

| 作用 | 源码 | 性质 |
|---|---|---|
| 官方口径：出生区也是 safe area，Director 等幸存者离开安全区才开怪 | VDC Checkpoints L14；`director.cpp` 安全区统计（`HasSpawnAttributes(SPAWN_CHECKPOINT)` `1385/1428`） | 收益：对齐官方 |
| 换关后 `GetInitialCheckpoint()` 命中起点屋，BOT 重生点/初始 checkpoint 正确；`RestoreTransitionedEntities()` 能删新图起点物资并重建旧图携带物资 | `checkpoint.cpp:926-964`；`changelevel.cpp:1311-1335` | 收益：核心 |
| 走位/寻敌：`IsValidForWanderingPopulation()` 不刷 wandering（`terrornav.cpp:498`）、进入不触发 `SPAWN_THREAT`（`678`）、`IsCleared()` 恒 true（`2006-2012`）、`director_itemmanager.cpp:942-948` 不动 checkpoint 内物品、`zombiemanager.cpp:3029` 不在 PLAYER_START 区刷坦克 | `terrornav.cpp` / `director_itemmanager.cpp` / `zombiemanager.cpp` | 收益（与 CHECKPOINT 等价部分已存在） |
| 全员在起点屋满血重生（`PLAYER_START` 专属）：`terrorplayer.cpp:2559-2571`；`CheckpointRespawn` 里 `HasSpawnAttributes(SPAWN_PLAYER_START)` 跳过 `ZombieSurvivorRespawnHealth` 限制（`checkpoint.cpp:256-270`） | 源码 | 收益（营地复活不残血） |
| BOT `SurvivorLegsStayClose` 把 `PLAYER_START\|CHECKPOINT` 区当 checkpoint，进入暂停 stay-close 计时（`survivorlegsstayclose.cpp:1223`） | 源码 | 中性/收益 |
| `playerspawn.cpp:221-240`：找不到 `info_survivor_position` 时回退到 `SPAWN_PLAYER_START` 区中心出生 | 源码 | 兜底收益 |

**风险/副作用（源码逐条）**：

| 副作用 | 源码 | 判断 |
|---|---|---|
| **转场后 mission 统计不继承**：玩家落点 nav 区带 `PLAYER_START` 时，`m_missionZombieKills`/`m_missionAwardCounts`/`m_tankTickets`/`m_missionSurvivorDamage` 不还原（注释称“新开局=map1”的判断） | `playerchangelevel.cpp:960-979` | 与官方一致（官方起点屋也是 2176），非缺陷；但与 R676 之前（无 PLAYER_START）行为不同：改后每章重算 mission 统计。需在报告写明 |
| 起点屋带 0x800 后 `Checkpoint::Update` 会做 `CheckpointDisable(true/false)` 门禁用循环（所有人类离开起点屋才恢复） | `checkpoint.cpp:375-465`；`props.cpp:5072-5076` | 已在 R676 生效（CHECKPOINT 本身就刷了起点屋），2176 不新增该行为 |
| 若 `attr_checkpoint_room` 顶面没抬到 z0+88（或未来被改回 z0+24），2176 不会刷到 nav 上 → `PLAYER_START` 不生效、`GetInitialCheckpoint()` 可能 NULL | `terrornav.cpp:6115-6126`；R676 根因 | 现有生成器已抬；列入静态审计与运行期 NAV 检查 |
| 与 `attr_nomobs_room`(8192) 同框重叠依赖 OR 语义（见 §7 R1） | 2009 源码 6126 为 OR；R677 v5 实机疑似覆盖 | **低信心 6.5/10** |

### 3.6 终点门改名 `checkpoint_exit` 的收益与风险

- 引用点（全源码 grep，9.0/10）：
  1. `props.cpp:6685-6695` `DoorUnlockedFilter()`：名为 `checkpoint_exit` 的门恒 true（`VisibilityMonitor_AddEntity(this, 100*12, NULL, &DoorUnlockedFilter)`，`6726`）→ 出口门锁定状态下仍被视为可见（避免锁门在视野里被剔掉/发虚）。收益很小、无副作用。
  2. `terrornav.cpp:3952` 调试打印（`"checkpoint_exit"` 与 `"checkpoint_entrance"` 都打印 “PlayerEnteredCheckpoint” 类信息）→ 无功能影响。
  3. `achievements_left4dead.cpp:2250, 2459`：L4D1 官方图（c2m4、c4m2 等 mapname 断言）的 `player_entered_checkpoint` doorname 判断 → 自定义地图不命中。
- 六图 VMF 全文计数：`checkpoint_entrance` / `checkpoint_exit` / `checkpoint_landmark` / `landmark_*` 出现次数恰为实体自身 + `info_changelevel.landmark` 键值（如 city_c1 `landmark_city_c2=2`），**无任何 logic 输出按名字引用**（9.5/10）。改名的破坏风险≈0。
- 无名字依赖的“出口语义”：`IsCheckpointExitDoor()` 返回 `m_hasUnlockSequence`（`props.cpp:8001-8004`）——只看模型序列，不看名字。我们用的 `checkpoint_door_-02.mdl` 无 unlock 字符串（本轮 VPK 提取 `tmp\door_mdl_inspect_r678.json`：`-01` 命中 `unlock`/`ACT_DOOR_ANIMTOUNLOCK`，`-02` 0 命中）→ `m_hasUnlockSequence=false`→ 门不生来锁定、`TryOpenClose` 与 `IsCheckpointExitDoor` 永远 false、无解锁动画（直接开）。这与官方出口门（`-01`，初始锁定需 +USE 解锁）有体验差异但不阻塞换关。信心 8.0/10。

---

## 4. 结合 R676 / R677 与 R678 代码现状

### 4.1 R678 工作树 diff 摘要（只读快照）

| 文件 | 变更 | 逻辑 |
|---|---|---|
| `tool\coord2map.mjs` | +R678 段（约 +28/−11，见 §0 diff hash） | `_clEndActive = checkpointChangelevel && isRescue && _clHasNext`；`_clLandmarkName`：起点屋恒 `landmark_<name>`（c3 也如此，供 c2 出口配对）；终点屋有下一关 `landmark_<next>`、无下一关保留 `checkpoint_landmark`；`_clLandmarkZ`：`(!isRescue \|\| _clHasNext)` 时 `z0+32`，否则 `z0+4`；`_clAttrRaise = checkpointChangelevel && (!isRescue \|\| _clHasNext)` → `_clAttrTop = raise ? z0+88 : z0+24`；`_clRoomAttrFlags = (checkpointChangelevel && !isRescue) ? 2048\|128 : 2048`；`_clDoorName = (checkpointChangelevel && isRescue && _clHasNext) ? "checkpoint_exit" : "checkpoint_entrance"`；旧链 `!opt.finaleRescue && !_officialClMode` 才生成（c1/c2 被官方链替代；c3 走 R677 `finaleRescue` 分支不受影响） |
| `tool\build_type_campaign.ps1` | 新增 `[switch]$NoCheckpointChangelevel`（param 块 L118-125） | `if ($Type -eq 'highrise' -and (-not $NoCheckpointChangelevel)) { $argv += '--checkpoint-changelevel' }`（L1228-1233）——**三关统一追加**（含 c3，注释说明 c3 需要起点屋 `landmark_<map>` 供 c2→c3 落地）；其它 Type 不变 |
| 未改 | `--next-map`、`--finale-chance 0` 保持 | c1/c2 检查点关不再建终局；c3 走 R677 |

### 4.2 六图静态审计结果（`audit_six_maps_r678.json`，110/110 PASS，2026-12-29 15:0x 快照）

| 图 | sha256 前12 | 起点 landmark | 终点 landmark | info_changelevel（map/landmark，bbox 尺寸） | 门（名@origin） | checkpoint attr（起点/终点） | trigger_finale / game_end |
|---|---|---|---|---|---|---|---|
| city_c1 | `bb90eaeee697` | landmark_city_c1@(-1133.86,-496.58,448) | landmark_city_c2@(3695.38,126.8,448) | city_c2 / landmark_city_c2；376×376×144 bbox z 440–584 | checkpoint_entrance@(-1161.86,-688.58,492.67)；**checkpoint_exit**@(3667.38,-65.2,492.67) | 2176 z[416,504] / 2048 z[416,504] | 0 / 0 |
| city_c2 | `21f7263c6e4a` | landmark_city_c2@(-852.23,-1554.5,508) | landmark_city_c3@(3765.03,3890.09,508) | city_c3 / landmark_city_c3；z 500–644 | checkpoint_entrance@(-880.23,-1746.5,552.67)；checkpoint_exit@(3737.03,3698.09,552.67) | 2176 z[476,564] / 2048 z[476,564] | 0 / 0 |
| city_c3 | `5298ff637f74` | landmark_city_c3@(-1086.9,-1508.75,491) | checkpoint_landmark@(4646.41,3009.11,463) | 无（0） | checkpoint_entrance@(-1114.9,-1700.75,535.67)；checkpoint_entrance@(4618.41,2817.11,535.67) | 2176 z[459,547] / 2048 z[459,483]（不抬） | **1** / 0 |
| highrise_c1 | `c7c604677837` | landmark_highrise_c1@(-1133.86,-496.58,448) | landmark_highrise_c2@(3695.38,126.8,448) | highrise_c2 / landmark_highrise_c2；z 440–584 | checkpoint_entrance@(-1161.86,-688.58,492.67)；checkpoint_exit@(3667.38,-65.2,492.67) | 2176 z[416,504] / 2048 z[416,504] | 0 / 0 |
| highrise_c2 | `e7abfda609ef` | landmark_highrise_c2@(-852.23,-1554.5,508) | landmark_highrise_c3@(3765.03,3890.09,508) | highrise_c3 / landmark_highrise_c3；z 500–644 | checkpoint_entrance@(-880.23,-1746.5,552.67)；checkpoint_exit@(3737.03,3698.09,552.67) | 2176 z[476,564] / 2048 z[476,564] | 0 / 0 |
| highrise_c3 | `0c28ac404810` | landmark_highrise_c3@(-1086.9,-1508.75,491) | checkpoint_landmark@(4646.41,3009.11,463) | 无（0） | 两扇均 checkpoint_entrance | 2176 z[459,547] / 2048 z[459,483]（不抬） | **1** / 0 |

补充（同一次审计）：
- 110 项检查（6 图 × 18~19 项）全 PASS；`failed=[]`。
- c3 仍含 R677 的 `attr_finale_room=64 z[459,547]`、`attr_rescue_vehicle=32768 z[447,489]`、`trigger_finale=1`，终点屋 cp/nomobs 区保持 z0+24（459→483，**未抬**，不会刷到 483.03 的 nav 行走面）。
- 跨图配对：c1 的 `landmark_city_c2` 与 c2 起点屋 `landmark_city_c2`（同坐标语义对齐）、c2→c3、highrise 同理；c3 起点 `landmark_city_c3`/`landmark_highrise_c3` 与上一关 `info_changelevel.landmark` 严格一致。
- 旧链残留文本计数（VMF 全文）：`finale_end_trigger`/`finale_endcmd`/`finale_game_end` 六图全 0。
- 几何：`info_changelevel` 与终点屋 `attr_checkpoint_room` 同心；xy 各内缩 12；底面=floorTop；顶面=z1−24（高 144）；`刷体中心↔房中心距离`=0u（≤1000u 阈值、≤extent 对角线 565.69u）；终点门↔刷体距离 194.99u（≤2000u）；起点门↔刷体距离 4925.4u / 7304.1u（>2000u，不串扰）。

### 4.3 本轮代码审查要点（发现与提醒）

1. **c3 必须带 `--checkpoint-changelevel`**（已在 14:5x 的 build script 修复）：否则 c3 起点 landmark 会是 `checkpoint_landmark`，而 c2 终点 `info_changelevel.landmark=landmark_city_c3` 找不到 → `GetInitialCheckpoint()` NULL + `DevWarning("Most gross danger! Cannot find Landmark named %s!")` + `GetTransitionedLandmarkOffset()` 按 0−旧 landmark 算 → 玩家传错位。**静态审计把这一配对当硬门槛**（`audit_checkpoint_vmf.mjs` 的“跨图配对：目标图存在同名 landmark”检查）。信心 9.0/10。
2. **c3 终点屋不抬 attr 顶面的门控正确**：`_clAttrRaise = checkpointChangelevel && (!isRescue || _clHasNext)` 让 c3 终点屋保持 z0+24（不刷 0x800/0x2000）；否则终局屋会多出 CHECKPOINT 区（Director safe-area 统计 `director.cpp:1385`、`IsAnySurvivorInExitCheckpoint`（`director.cpp:7050-7058`）在未 transition 时会把任意 CHECKPOINT 区当 exit checkpoint → 影响 `terrorplayerthinks.cpp:2800` 的坦克挫败感判定等；并且与 `attr_finale_room=64` 重叠）。审计项已含“终局关终点屋 attr 保持旧顶面”。
3. **c3 两扇门都叫 `checkpoint_entrance`**：因 `_clDoorName` 只在 `isRescue && _clHasNext` 改名；c3 终点是终局屋（非换关出口），无影响；`checkpoint_entrance` 重名（同图两个同名门）是否影响任何 FindEntityByName("checkpoint_entrance")？源码里无按名查找，仅 `DoorUnlockedFilter` 比对 `checkpoint_exit`，`terrornav` 调试打印用门名文本，不影响逻辑。信心 8.5/10。
4. **c3 终点 `checkpoint_landmark` 仍在但未被引用**（新图无人查它、旧图 c2 不查它）→ 无害。若后续任何 c3 之后再加图（chain 延长）需重新命名，审计规则保留。
5. **重叠 attr 区**：起点/终点屋 `attr_checkpoint_room` 与 `attr_nomobs_room` 同一 bbox、同一顶面 z0+88（与 R676 成功案一致；2009 源码为 OR，R677 v5 实机疑似覆盖），列入低信心风险 R1，并给出子代理建议：“官方模式把起点/终点屋的 nomobs 合并到同一 region（起点 10368=2176|8192，终点 10240=2048|8192），与官方 deadline02 单 region 风格一致，彻底避开重叠语义之争；若保留双区，实机必须 dump 起/终点屋 nav 区 spawn_attr 验证同时含 0x880/0x800 与 0x2000”。
6. **旧链未被误带进 c1/c2**：`!_officialClMode` 才生成旧链（`finale_end_trigger`/`point_servercommand`/`game_end`），六图文本 0 命中；c3 走 R677 `finaleRescue` 不生成旧链；`--finale-chance 0` 对 c1/c2 保留。
7. **`rescue_room` 仍生成**（c1/c2 终点屋、c3 终点屋）——c1/c2 它不再被旧链引用，但无副作用（仅点实体名，不生成输出）。无审计阻断。
8. **构建脚本开关**：`-NoCheckpointChangelevel` 可回退旧链；仅 `-Type highrise`（= city/highrise 共用）默认启用；非法值不存在 `city` 的 ValidateSet 是历史设计（`-Type highrise` 即 city/highrise），非本轮问题。
9. **建议在正式提交前加一条“生成器自检”**：c1/c2 的 gen stats 里若 `checkpointChangelevel` 未生效（例如未来有人改坏参数传递），静态审计会立刻在“info_changelevel 数量/门名/attr 2176/landmark 配对”报红；把 `audit_checkpoint_vmf.mjs` 作为提交前必跑即可。

---

## 5. 六图推广静态审计项清单（可复用）

工具：`node audit_checkpoint_vmf.mjs <out.json> city/高rise 6 图 [官方图…]`（已实现 A/B 组共 110 项；C 组需运行期/NAV）。

### A. 实体存在性/缺失（逐图）

| ID | 范围 | 检查 | 期望 | 依据 |
|---|---|---|---|---|
| A01 | c1/c2 | `info_changelevel` 为 brush 且数量=1 | 1，`isPoint=false` | `changelevel.cpp:170-210` |
| A02 | c1/c2 | `info_changelevel.map`=下一关、`landmark`=下一关起点 landmark、`spawnflags=0` | 0（未设 NOTOUCH） | `changelevel.cpp:37, 201`；VDC |
| A03 | c1/c2 | 无旧链：`game_end`、`point_servercommand`、文本 `finale_end_trigger`/`finale_endcmd`/`finale_game_end` = 0 | 0 | `maprules.cpp:241-252`；R676 |
| A04 | c1/c2 | 无 `trigger_finale`（避免检查点关误入终局） | 0 | R676/R677 |
| A05 | c1/c2 | checkpoint 门=2：起点 `checkpoint_entrance`、终点 `checkpoint_exit` | 是 | 官方 VMF；`props.cpp:6685-6695` |
| A06 | c3 | `info_changelevel`=0；`trigger_finale`=1；`attr_finale_room=64`、`attr_rescue_vehicle=32768` 仍在 | 是 | R677 链 |
| A07 | c3 | 无 `game_end` 等旧链文本 | 0 | R677 |
| A08 | 六图 | `info_landmark` 名不重复；起点 `landmark_<本图名>`；c1/c2 终点 `landmark_<下一关名>`；c3 终点 `checkpoint_landmark`（未用） | 是 | `checkpoint.cpp:926-964` |
| A09 | 六图 | 按名字的引用只出现在实体自身 + `info_changelevel.landmark`（无 logic 输出按 `checkpoint_exit`/`landmark_*` 名发输入） | 计数吻合 | 本轮文本扫描 |

### B. 几何/阈值（逐图；脚本自动）

| ID | 检查 | 期望/阈值 | 依据 |
|---|---|---|---|
| B01 | `info_changelevel` 刷体与终点屋 attr 同心（xy） | Δ<0.05u | 生成器约定 + 源码 `GetCheckpoint(WorldSpaceCenter)` |
| B02 | 刷体 xy 相对房间各内缩 12u；尺寸 376×376（房 400×400） | 完全在房内 | 同左 |
| B03 | 刷体 z：底=地板顶(floorTop=z0+24)、顶=z1−24、高≥144 | 底=floorTop；顶−floorTop≥72 | `InitTrigger()` brush |
| B04 | 刷体中心↔终点屋 attr 中心 ≤1000u（`GetCheckpoint` 搜索上限） | 实测 0u | `checkpoint.cpp:864-884` |
| B05 | 刷体中心↔终点屋中心 ≤ extent 对角线（`Checkpoint::m_outwardFacing` 前提） | 0 ≤ 565.69u | `checkpoint.cpp` Init/Update |
| B06 | 终点门 origin 在终点屋 attr bbox+50u 内 | 是 | `checkpoint.cpp` 门绑定（extent+50） |
| B07 | 终点门↔`info_changelevel` ≤2000u | 实测 194.99u | `props.cpp:8178-8202` |
| B08 | 起点门↔`info_changelevel` >2000u（防止开起点门触发 `m_isDoorOpen` 事件） | 实测 4925/7304u | `changelevel.cpp:451-466` |
| B09 | 起点屋 attr：spawnflags=2176；顶面 ≥floorTop+2（实际 z0+88，floorTop+64） | 是 | `terrornav.cpp:6115-6126`；R676 根因 |
| B10 | 起点屋 landmark 在起点屋 bbox 内、z=floorTop+8（z0+32） | 是 | VDC “not embedded” ；R676 |
| B11 | c1/c2 终点屋 attr：spawnflags=2048；顶面 z0+88 | 是 | 同 B09 |
| B12 | c3 终点屋 attr：顶面保持 z0+24（floorTop，不穿过行走面）；不刷 0x800/0x2000 | 是 | 防止终局屋被 CHECKPOINT 污染（R678 门控） |
| B13 | 起点/终点屋 `attr_nomobs_room`=8192 同框（仅记录；与 B09/B11 重叠语义见 R1） | 记录 | 2009 源码 OR（6126） |

### C. 跨图 / 运行期 / NAV 项（脚本部分自动，其余实机或 navgen 后）

| ID | 检查 | 期望 | 方式 |
|---|---|---|---|
| C01 | 跨图配对：c1.`info_changelevel.map`=c2、`landmark` 在 c2 起点屋 attr 内；c2→c3 同；highrise 同 | 全部成立（脚本已查） | `audit_checkpoint_vmf.mjs` |
| C02 | 目标图文件名 == 上游 `info_changelevel.map`（`--name` 与文件 basename 一致） | 一致 | 静态 |
| C03 | 到达新图后 `GetCheckpointCount()`=2（c1/c2/c3 都应有起点+终点；c3 只有起点=1？见注） | c1/c2：2；c3：起点 1 个（c3 终点不刷 CHECKPOINT） | 实机/nav dump |
| C04 | 起点屋全部地面 nav 区 spawn_attr 含 0x880（且含 0x2000 若保留双区）；终点屋（c1/c2）全部地面区含 0x800（+0x2000） | 全覆盖（不只 25×25 门口小块） | nav dump（旧 nav + 运行期属性 / navgen 后静态 nav） |
| C05 | 运行期日志无 `Failed to find checkpoint`、无 `Most gross danger! Cannot find Landmark named`、无 `Embedded`、`nav area` 警告 | 0 | 实机 console |
| C06 | 起点屋 landmark & 终点 `info_changelevel` 的包围中心所在 cluster 均合法（非 -1） | 非 -1 | 实机 `nav_show_attributes` / 探针 |
| C07 | c3 终局区（189）仍 0x40、登车环带 0x8000 不被 0x800 污染 | 不变 | nav dump / R677 探针 |
| C08 | 旧 NAV 重用前提：`nav_generate` 若重跑，checkpoint 区应被引擎 `PostCustomAnalysis`（info_changelevel）/运行期 region 涂上（需重建后抽查） | 满足 | navgen 后 dump |

> C03 注：c3 起点屋 2176 → 1 个 checkpoint（非 outward）；c3 终点屋 attr 不抬 → 无 CHECKPOINT 区。所以“到达 c3 后 `GetCheckpointCount()==1`”是预期，不是缺陷。如果未来想让 c3 终点也有 0x800，需另议（不建议）。

---

## 6. 实机验收判据（逐边：city c1→c2、c2→c3；highrise c1→c2、c2→c3；外加 c3 终局不回归）

### 6.1 前置（强制）
- 跑自动测试前**先读 `console.log` 确认无 `Error`/`ERROR`/`Failed`/`Warning`**（用户要求），再开始键控。
- 用正式/测试 BSP+NAV 一致的一对；加载后 console 先 grep 0 条 `Most gross danger`/`Failed to find checkpoint`/`WARNING: Node without a volume`。
- 记录基线（probe 存档）：4 名幸存者（1 人类 host + 3 BOT）；记录各人 health、主/副武器 classname + clip/ammo、背包（medkit/pills/throwable/upgrade pack 数量）、activeWeapon；新图预计 HP 与武器一致。

### 6.2 每条边的阶段判据（全部 true 才 PASS）

| 阶段 | 操作 | 期望（日志/状态） | 判据来源 |
|---|---|---|---|
| P0 起始 | `map <map> coop` 加载；确认 4 人（1+3BOT）在起点屋；**先**不进屋（留在屋外） | console: `GetCheckpointCount=2`（c1/c2；c3 为 1）；起点屋 nav 区含 0x880（+0x2000）；`Saving ... for transition` 尚未出现 | `checkpoint.cpp`；C04 |
| P1 门初始 | 到终点屋门口目视/探针读 `m_eDoorState`（门 state）与 `m_bLocked` | 出口门名 `checkpoint_exit`；`state=0(closed)`；`locked=0`（因 `-02` 模型无 unlock 序列），门可开 | `props.cpp:8001-8080`；§3.6 |
| P2 负测（不全员） | 仅 host 进入终点屋并保持 4s（BOT 留屋外） | **不换关**（无 `Host_Changelevel`）；BOT 未到齐时一直等 | `changelevel.cpp:264-330`（R676 已做同型负测） |
| P3 负测（门未关） | 全员入屋但门保持开着 3–4s | **不换关**；`m_isDoorOpen=true`（`CheckpointDoorOpened` 已收）；无 `LockAllDoors` | `changelevel.cpp:451-466`；R676 探针观察 |
| P4 正测（真人关门） | 全员在终点屋内、**由 host 真实按 +USE 关门**（非脚本 Close） | 门 `state=0` → 约下一帧/1s 内 `LockAllDoors` → `locked=1`；随后出现 `---- Host_Changelevel ----` 且延后约 8s（`changelevel_pause_interval`）；`Map: <next>`；`Saving <host> for transition at x y z` ×4（4 玩家），`Saving <weapon_spawn>` ×N（PVS 内物资）；0 条 `Going to intermission`/`intermission`；0 条 `script error`；负向：无 `game_end` | `changelevel.cpp:613-727`；R676 实测 |
| P5 到达 | 新图 `OnServerActivate` 后 1–2s | 4 名幸存者（1+3BOT）全在；角色/名字不变；host 与 3 BOT **HP 逐个一致**（含 healthBuffer 如有）；主/副武器 classname + clip/ammo 一致；背包件数一致；activeWeapon 一致；host 坐标 ≈ 旧图入屋位置 + landmark 偏移（落点在新图起点屋 landmark_city_* 附近/起点屋 attr 内）；`player_transitioned` ×4；无 `Failed to find checkpoint`；`GetCheckpointCount=2`（c1/c2 到达 c2/c3 都应是 2? 到达 c3：起点 1 个（因为 c3 终点不刷）→ 期望 1） | `playerchangelevel.cpp:780-1000`；R676 实测 host_pos=(-852.23,-1591.3,506.031)、host area 在起点屋 |
| P6 BOT 行为 | 到达后 30s 内观察：3 BOT 跟随 host 离开起点屋、无卡门/卡屋 | 全队离开起点区后起点门 `CheckpointDisable(false)`；BOT 能出门 | `survivorcheckpointleaving.cpp`；`checkpoint.cpp:375-516` |
| P7 物资迁移 | 实验 1：在旧图终点屋地面放 1 个可拾取物（如 pills），带 1 次使用余量的 `weapon_ammo_spawn`（count=1）在终点屋内；换关后 | 新图起点屋出现该 pills 与 ammo_spawn（count=1 保留）；新图起点屋原有 CWeaponSpawn（初始 checkpoint ±150 内）被移除、由旧图携带的替换（总数记录）；无重复堆叠 | `changelevel.cpp:1178-1362, 934-977` |
| P8 连续 | 到达 c2 后继续走到 c2 终点 → 走 c2→c3 同一套 P1–P8；到达 c3 后 | 同 P5/P6/P7；c3 起点屋 attr=2176 生效（0x880）；c3 没有 new info_changelevel 触发（无 `Host_Changelevel` 误触发） | 同上 |
| P9 c3 终局回归 | 在 c3 跑 R677 v6 终局探针 | `trigger_finale` state=4，`ESCAPED` 4/4，`escaped_after_all=true`，`premature_win=false`，`truck_static=true`，`board_areas_ok=true`，`script_errors=[]`；area189 仍 0x40、环带 0x8000 | R677 报告判据 |

### 6.3 通过/失败总判
- 四条边全部 P0–P9（P8 只到 c3 到达）为 true；c3 终局回归 PASS；console 全程无 `intermission`、无脚本错误、无 landmark/checkpoint 告警 → 本边 PASS。
- 任何一条边出现 `Most gross danger`、`Failed to find checkpoint`、`Host_Changelevel` 后未到新图/被踢回菜单、或到达后人数/BOT 数/HP/武器/背包不一致 → FAIL，记录 console 尾部 + probe json。

信心：判据与源码对应 8.5/10；但“真实 BOT 自己不主动开门/必须真人 +USE 关门/物资迁移结果”三者未实机验证（6–6.5/10，见 §7）。

---

## 7. 低信心风险清单（<7 单独标注）

| ID | 风险 | 信心 | 影响 | 缓释（子代理建议 / 主代理裁定） |
|---|---|---|---|---|
| R1 | **重叠 attr 区合并语义**：`attr_checkpoint_room`(2176/2048) 与 `attr_nomobs_room`(8192) 同框同高；本地 2009 源码为 OR（`terrornav.cpp:6126`），但 R677 v5 实机中 `attr_finale_room(0x40)` 与 `attr_rescue_vehicle(0x8000)` 重叠 1.41u 导致 ForceFinaleStart 失效被归因“覆盖”（R677 报告 7.5/10 仅其自身），现版 DLL 未反汇编终判。若覆盖成立，起点/终点屋可能只剩 0x2000（丢 CHECKPOINT/PLAYER_START）→ 换关完全失效 | **6.5/10（<7）** | 高（可让整条边过不去） | 子代理建议：官方模式把同屋两个 region 合并为单区（起点 `2176\|8192=10368`、终点 `2048\|8192=10240`，与官方 deadline02 单 region 风格一致），彻底消除重叠；若不改，实机 P0/P5 必须 dump 起/终点屋 nav 区 spawn_attr（0x880/0x800 与 0x2000 并存）；R676 已证明该重叠在运行时曾 PASS（因此当前可能没事），但 R677 v5 反例未消 |
| R2 | **未实测边**：R676 只实测 city_c1→c2；city_c2→c3、highrise_c1→c2、highrise_c2→c3 三条边**都未实机**；尤其 c2→c3 是“检查点关→终局关”跨模式 | **6.0/10（<7）** | 高 | 按 §6 四条边逐一探针；先易后难（city_c1→c2 复测 → highrise_c1→c2 → city_c2→c3 → highrise_c2→c3） |
| R3 | **真实 +USE 关门 / 真人操作链**：BOT 有人类时不关 checkpoint 门（源码 8.5），R676 探针是脚本 `Close`；真实按键链路（`FindUseEntity`）在 R677 也失败过（4.5/10）；另外真人 2+ 玩家同队未测 | **6.0/10（<7）** | 中高（真人正常玩法可能卡在“没人关门”） | 在 P4 用真实键鼠/真人手玩确认一次；若探针无法注入，至少以“脚本 Close 触发 + 手动 +use 人工观察”双轨记录；README/提示不涉及 |
| R4 | **物资迁移平衡**：`RestoreTransitionedEntities` 会先删新图初始 checkpoint±150 的 CWeaponSpawn 再重建旧图出口屋 PVS 内物资 → 新图起点屋固定物资可能被旧图残留替换/减少；“弹药包”（升级包）是否在 `GetTerrorWeapon` 循环内、是否能完整跨图未实机验证 | **6.5/10（<7）** | 中（物资分布/平衡；用户 12-27 明确指出物资布置） | 实机 P7 专测（弹药堆 count、pills、升级包、medkit）；在报告里记录“新图起点屋物资被旧图携带替换”的官方机制，避免被误判为丢失 Bug |
| R5 | **c3 终局不回归**：R678 给 c3 也加了 `--checkpoint-changelevel`（start room 2176、landmark 改名、attr 顶面/门名门控不变），静态上 R677 实体全在，但**未在 R678 产物上重跑 R677 探针**（主代理本轮后续做） | **6.5/10（<7）** | 中 | R678 实机验收必须附 c3 终局探针（P9）；对比 R677 基线（ESCAPED 4/4 等） |
| R6 | **NAV 属性运行期写入**：R678 沿用旧 NAV（未重跑 navgen）；R676 证明 city_c1 旧 NAV 在运行期能补 0x800，但六图（含 c2/c3、highrise）的运行期 `PostLoad→ApplyNavAttributes` 结果依赖引擎时序（R677 报告说旧 NAV 运行期 ApplyNavAttributes 时序不稳定，因此 R677 才静态写 NAV 0x40） | **6.5/10（<7）** | 中高 | 到达每图后用 `nav_show_attributes` / VScript dump 核 C04；若不稳定，按 R677 做法用 `nav_patch_spawn_attr.py` 静态补 0x800/0x80（旧 NAV 或重导 NAV 后） |
| R7 | **`checkpoint_door_-02.mdl` 无解锁序列**（本轮字符串扫描 8.0）带来与官方的体验差异（官方出口门 `-01` 初始锁定、先播解锁动画再开）；若未来想切 `-01` 模型，其 hull 尺寸可能与 `-02` 不同，门洞几何/碰撞需重测 | **8.0/10**（差异本身）/ 切换模型影响未测 **6.0/10（<7）** | 低 | 保持 `-02` 不做模型切换；在 R678 报告明示“出口门无解锁动画属预期差异” |
| R8 | `PLAYER_START` 使**转场后 mission 统计（击杀/奖励/tank tickets/幸存者伤害）不再继承**（与官方一致），若有人用“跨章统计连续”做回归基线会误判 | 8.5/10（源码） | 低 | 在 R678 报告写明这是官方口径；验收不把它当失败 |
| R9 | 若未来把 c1/c2 的 `attr_checkpoint_room` 顶面改回 z0+24，或 `--name` 与目标图文件名不一致，或 build script 忘记给 c3 传参 → 断链 | 9.0/10（机制）/ 回归概率低 | 高（一旦发生） | 提交前固定跑 `audit_checkpoint_vmf.mjs` 六图（C01/C02/A08 会直接报红） |

---

## 8. 结论与建议（区分 用户要求 / 主代理裁定 / 子代理建议）

- **用户要求（既定约束）**：只在本机 Windows 执行；质量优先；所有代码带中文注释；不中途请示；写文件限当前会话项目目录/本轮指定目录。本轮学习线按 hint 只写 `_r678_study\`。
- **主代理裁定（已落地，本轮只读核对）**：R678 在 `build_type_campaign.ps1` 接入 `--checkpoint-changelevel`（仅 highrise=city/highrise，三关统一；`-NoCheckpointChangelevel` 可回退）；`coord2map.mjs` 按 `_clEndActive/_clAttrRaise/_clRoomAttrFlags/_clDoorName` 门控；c1/c2 走官方 `info_changelevel` 链、c3 保持 R677 `trigger_finale` 链；起点 2176、终点 2048；终点门 c1/c2 改 `checkpoint_exit`。
- **本学习线核对结论**：源码/VDC/官方 VMF 三层证据一致；六图静态审计 110/110 PASS（快照）；机制与门控逻辑无阻断性缺陷；**必须保留**的硬规则是“c3 也要传参（landmark 配对）”“c3 终点屋不抬 attr”“旧链清零”。
- **子代理建议（供主代理裁定，不越权执行）**：
  1. 优先处理 R1：把起点/终点屋 `attr_nomobs_room` 合并进 `attr_checkpoint_room` 单区（10368 / 10240），或至少实机 dump nav 验证重叠区 OR 行为；这是唯一可能“静默让换关失效”的结构性风险。
  2. 实机验收严格按 §6 四边 + c3 回归 + 物资迁移专测；每条边保存 `console.log` 尾 + probe JSON 证据。
  3. 提交前把 `audit_checkpoint_vmf.mjs` 作为固定门禁脚本（可复制进 repo 前由主代理决定；本轮只放 `_r678_study`）。
  4. 在 R678 报告里显式写明两个“官方口径差异”而非缺陷：出口门无解锁序列（`-02` 模型）、转场后 mission 统计重置（`PLAYER_START`）。

---

## 9. 本轮产物（均在 `D:\L4D2_Work\_r678_study\`）

| 文件 | 说明 |
|---|---|
| `R678_study_checkpoint_changelevel_promotion.md` | 本报告 |
| `sources_r678.json` | 逐条来源（本地源码行/官方 VMF/VDC URL/快照 hash/证据文件） |
| `audit_checkpoint_vmf.mjs` | VMF 检查点实体抽取与六图静态审计脚本（含中文注释） |
| `audit_six_maps_r678.json` | 六图 + 4 官方 VMF 抽取与 110 项检查（110/110 PASS） |
| `audit_city_r678.json` | 首轮 city 三图 + 官方图的先行审计记录（可追溯） |
| `inspect_door_mdl_r678.mjs`、`tmp\door_mdl_inspect_r678.json`、`tmp\checkpoint_door_-0*.mdl` | 从官方 pak01_dir.vpk 提取检查点门 mdl 并扫描 unlock 序列证据 |
| `tmp\` 其余 | VMF 中间审计产物（可删） |