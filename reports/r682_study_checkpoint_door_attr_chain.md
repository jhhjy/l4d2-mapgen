# R682 只读学习报告（r682_study_report.md）

- 生成日期：2026-12-29（本地 Windows，`LAPTOP-U7V51QTV`）
- 任务性质：**只读学习线**——不启动游戏、不编译、不改 `final_packages` / repo 工具 / 门禁锁；产物只写 `D:\L4D2_Work\_r682_study\`
- 主题：① `prop_door_rotating_checkpoint` 的门输入语义（VScript 远程 `EntFire("Use"/"Open")` 为何无效、真人 +USE 为何有效）② `func_nav_attribute_region` 的 `spawnflags=0` 与 NAV area 属性 OR 机制 ③ 旧 `checkpoint_landmark + finale_end_trigger`（island/wheat）与官方 `info_changelevel` 换关链差异及升级注意事项
- 证据分级（全篇统一标注）：
  - **【源码实测】**＝直接来自本机 L4D2 源码树 `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\...`（注明 文件:行号）；
  - **【日志实测】**＝来自本机已有探针/补丁/审计日志（注明路径与行号）；
  - **【VMF/BSP 实测】**＝本次用只读脚本 `audit_chain_r682.py` / `verify_bsp_entities_r682.py` 解析得到；
  - **【推断】**＝基于源码/数据的合理推断，未做游戏内实测的一律标【推断】，不当作事实。

---

## 0. 关键结论摘要（先看这里）

1. **VScript `EntFire(门,"Use",…,activator=host)` 打不开门是源码写死的早退，不是探针 bug**：`CBasePropDoor::Use()`（props.cpp:5434-5442）开头就是 `if ( player && player->IsNetClient() ) return;`，而真人（含听服主机/客户端）的 `CBasePlayer::IsNetClient()` 恒为 `true`（player.h:370）；只有 NextBot 玩家（bot）覆写为 `false`（nextbotplayer.h:148）。"Use" 输入走的是 `CBaseEntity::InputUse → Use()`（baseentity.cpp:2268, 4575-4585），必然撞上这行早退。**【源码实测】**
2. **真人 +USE 走的是另一条完全不同的链**：客户端 `C_TerrorPlayer::PlayerUse → UseDoor → ClientCmd("choose_opendoor"/"choose_closedoor")`（clientterrorplayer.cpp:6382-6416, 6447），服务器 `CTerrorPlayer::ClientCommand` 收到后 `FindUseEntity()` 复检，再 `door->AcceptInput("PlayerOpen"/"PlayerClose")`（terrorplayer.cpp:11852-11875）→ `CBasePropDoor::InputPlayerOpen` → `TryOpenClose(ACTION_OPEN)`（props.cpp:5392-5406, 5459）。**`Use` 输入对真人门交互根本不是入口**。**【源码实测】**
3. **VScript 要"像玩家一样操作门"，应改用 `PlayerOpen`/`PlayerClose`（直接进 `TryOpenClose`，不做 `FindUseEntity` 距离/朝向复检，也没有 `IsNetClient` 早退）；只想"强制开"用 `Open`（`InputOpen → OpenIfUnlocked`，m_bLocked 时直接 return、不检查 activator，但会被 `IsWaitingForTeamReady` 守卫挡住，props.cpp:5686-5689, 5710-5723, 5861-5862）**。**【源码实测 + 推断（未实机验证）】**
4. **"自动回弹"来源**：`returndelay`（keyfield，props.cpp:4844）→ `m_flAutoReturnDelay`；`WillAutoReturn() { return m_flAutoReturnDelay != -1; }`（basepropdoor.h:126, 184）；`DoorOpenMoveDone` 里若 `WillAutoReturn()` 就 `SetMoveDoneTime(delay+0.1)` 调 `DoorAutoCloseThink → DoorClose`（props.cpp:5943-5965, 5993-6015）。**缺键时该字段构造函数里未见初始化（推断默认 0 ⇒ 开门约 0.1s 即回弹）**，所以 R682 给 12 图全体 checkpoint 门补了 `returndelay=-1`（patch_all_r682.py:89-99, 225-227）。R682 探针 console（r3/r5 第 90-92 行，r1-r5 同类行见结果 JSON/console 第 90-101 行）实测 `R682_DOOR … returndelay=-1`、`DOOR_RETURNDELAY kind=end value=-1`（R682 五轮探针均未观测到门打开；R681 走图日志 `_r681_work/logs/walk_console_r681.log` 第 957-968 行可证真实走图时 `ent` 门状态 1→2 并保持穿过，但该日志未打印 `m_flAutoReturnDelay`）。**【源码实测 + 日志实测 + 推断】**
5. **"检查点锁定"是转场流程的预期行为**：`StartChangeLevel()` 先 `checkpoint->LockAllDoors()`——对每扇 checkpoint 门 `AcceptInput("Close")` + `AcceptInput("Lock")`（changelevel.cpp:656-660；checkpoint.cpp:647-658；props.cpp:5677-5680, 5758）；r5 日志第 117-120 行 `WAIT elapsed=2/4/6/8 door=state=0,locked=1`（全员进房间后门被锁）正是这一步，**不是缺陷**。此外 `Checkpoint::OnRoundRestart` 用 `takedamage==DAMAGE_EVENTS_ONLY && ClassMatches("prop_door_rotating_checkpoint")` 的射线枚举把房间内 checkpoint 门纳入并 `CheckpointDisable(true)`（checkpoint.cpp:188-209；props.cpp:5072-5087）。**【源码实测 + 日志实测】**
6. **`func_nav_attribute_region` 对 NAV area 是纯位 OR、没有清零能力**：`area->SetSpawnAttributes( area->GetSpawnAttributes() | m_spawnflags )`（terrornav.cpp:6126）；实体没有自己的 spawnflags 键，`m_spawnflags` 就是 CBaseEntity 通用 `spawnflags`（只有 `precise/crouch/stairs` 三个 keyfield，terrornav.cpp:6033-6062）。**`spawnflags=0` ⇒ `x | 0 == x`，等于"这个区域实体什么都不涂"**；它既不删 brush，也不改任何 area。涂刷触点有三处：nav_generate 的 `PostCustomAnalysis`（nav_generate.cpp:3862-3863；terrornav.cpp:4809-4821）、运行时载入 nav 后的 `TerrorNavMesh::PostLoad`（terrornavfile.cpp:394-417）、以及 nav 已加载后才 Spawn 的 region 直接 Apply（terrornav.cpp:6086-6094）。**【源码实测】**
7. **旧换关链（island/wheat）在引擎里等于"没有换关"**：这些图的 `info_changelevel` 都是**空 map/空 landmark 的点实体**（VMF：targetname=`checkpoint_landmark`、无 `map` 键），`InfoChangelevel::Spawn()` 第一件事就是 `if (FStrEq(m_mapName,"")) { Msg("an info_changelevel doesn't have a map\n"); UTIL_Remove(this); return; }`（changelevel.cpp:170-177），`IsValidChangelevel()` 恒 false（218-230）→ `Checkpoint::m_outwardFacing=false`（checkpoint.cpp:179-186）→ 永远进不了 `StartChangeLevel`；而且 `info_landmark` 还两两重名（同图两个 `checkpoint_landmark`）。收尾靠 `game_end`（island_c3：`FinaleRelay2→FinaleEnd(EndGame)`；wheat_c3：`finale_end_trigger→finale_game_end(EndGame)`；island_c1/c2、wheat_c1/c2 也各带一个无连接的 `finale_game_end`）。**【VMF/BSP 实测 + 源码实测】**
8. **R682 附带复核（主代理已修）**：`out_r682` 的 5 个 VMF（city_c2/highrise_c2/wheat_c1-3）曾因 `patch_vmf` 正则留下 16 处 `"spawnflags" "0""` 双引号；主代理已修（`_r682_work/logs/vmf_spawnflags_fix_r682.json`：fixed_total=16, bad_remaining=[]）。本次复核确认：**12 张 BSP 的 ENTITIES lump 无任何双引号损坏（bad=0）**、region `spawnflags` 与补丁预期一致；**`final_packages` 4 个 VPK 的 sha256 与 `final_packages_update_r682.json` 的 new 哈希逐一对上**，即 VPK 内不含该 VMF 文本损坏。**【VMF/BSP 实测，见 §4】**

---

## 1. 主题①：`prop_door_rotating_checkpoint` 的输入/锁定/回弹语义

### 1.1 门的输入面（CBasePropDoor 的 datadesc，源码实测）

`props.cpp` 中 CBasePropDoor 的输入注册（本次逐条核对）：`Open`(4863)、`OpenAwayFrom`(4864)、`Close`(4865)、`Toggle`(4866)、`Lock`(4867)、`Unlock`(4868)、`PlayerOpen`(4869)、`PlayerClose`(4870)；键字段含 `returndelay`（4844）、`forceclosed`（4856）等；`Use` 不是 CBasePropDoor 自己注册的输入，而是继承自 `CBaseEntity` 的通用输入（baseentity.cpp:2268 `DEFINE_INPUTFUNC(FIELD_VOID,"Use",InputUse)`）。

| 输入/路径 | 服务端落点（源码行） | 是否检查 activator 是真人/是否检查锁定 | R682 结论 |
|---|---|---|---|
| `Use`（EntFire/输出/输入） | `CBaseEntity::InputUse`(baseentity.cpp:4575) → `CBasePropDoor::Use`(props.cpp:5434) | **凡 `ToBasePlayer(pActivator)->IsNetClient()` 直接 return**（5440-5442）；SF_DOOR_IGNORE_USE 也 return（5437） | **对真人 activator 恒无效**；对 bot（IsNetClient=false）或 NULL activator 会继续走 `OnUse→TryOpenClose`【推断，未实机】 |
| `Open` | `InputOpen`(5686) → `OpenIfUnlocked`(5710) | 不检查 activator；**`m_bLocked` 为真直接 return**（5713-5714）；`DoorOpen` 里还有 `IsWaitingForTeamReady()` 早退（5861-5862） | VScript 里可作"强制开"（未锁时）；**不会播解锁动画，也不会 Unlock 锁门**【源码实测；VScript 实际效果未实机验证，属推断】 |
| `Close` | `InputClose`(5664) → `DoorClose`(6021) | 不检查 activator/锁定；`!IsDoorClosed()` 才动作 | 模板 300/360 行的周期性 `EntFire("Close")` 走的就是这个输入；r1-r5 日志只记录到 `state=0,locked=0`（门本来就关着，无法据此判断 Close 是否生效）【源码实测 + 日志实测】 |
| `Lock` / `Unlock` | `InputLock`(5677)/`InputUnlock`(5749) → `Lock()`(5758)/`Unlock()`(5786) | 无 activator 检查 | 转场 `LockAllDoors` 用 `Close`+`Lock`（checkpoint.cpp:655-656） |
| `PlayerOpen` / `PlayerClose` | `InputPlayerOpen`(5392)/`InputPlayerClose`(5411) → `TryOpenClose(ACTION_OPEN/CLOSE)`(5459) | **不经过 IsNetClient 检查、也不做 FindUseEntity 距离/朝向复检**；锁门时：若 activator 是幸存者阵营且 `IsCheckpointDoor()` → `OnCheckpointDoorUnlocked`（5569-5591；8084-8116）；否则播锁定音+`m_OnLockedUse` 返回 false | **VScript 模拟"玩家 +USE"的最佳入口**（把 activator 传真人或 bot 均可）；未实机验证【推断】 |
| `Use` 的真人路径（引擎真实入口，非输入） | 客户端 `C_TerrorPlayer::PlayerUse`(clientterrorplayer.cpp:6447) → `UseDoor`(6408-6416) `ClientCmd("choose_opendoor"/"choose_closedoor")` → 服务端 `CTerrorPlayer::ClientCommand`(terrorplayer.cpp:11852-11875)：`FindUseEntity()` 复检 → `door->AcceptInput("PlayerOpen"/"PlayerClose", this, this, …)` | 走 `TryOpenClose`；客户端先判一次，服务端 `FindUseEntity` 再判一次（`terrorplayeruse.cpp:152` 起的范围/锥角/遮挡检测） | **这就是"真人 +USE 能开、EntFire Use 不能"的全部原因** |

> 补充：`PlayerLock` / `PlayerUnlock` 在引擎里**不是**已注册输入（choose_lockdoor/choose_unlockdoor 那条 ClientCommand 分支 `AcceptInput("PlayerLock", …)` 会落到"未处理输入"——**推断**：这也是为什么 `choose_lockdoor` 这条路基本没人用；本次未实机验证）。`CPropDoorRotatingCheckpoint::TryOpenClose` 额外限制：对战中 survivor 不能关起点门（`IsVersusMode() && IsCheckpointExitDoor() && !IsDoorClosed()` → return false，props.cpp:8136-8143）；`IsCheckpointExitDoor()` 依据**门名是否等于字符串 `"checkpoint_exit"`**（props.cpp:6689-6691, 8001）。

### 1.2 为什么 `m_eDoorState` 一直是 0（与探针日志对照）

- 枚举定义：`DOOR_STATE_CLOSED=0, DOOR_STATE_OPENING=1, DOOR_STATE_OPEN=2, DOOR_STATE_CLOSING=3, DOOR_STATE_AJAR=4`（basepropdoor.h:107-116）；`m_eDoorState` 是 `CNetworkVar`（basepropdoor.h:214），开局即 0；只有真正走 `DoorOpen→SetDoorState(DOOR_STATE_OPENING)`（props.cpp:5898）才会变 1→`DoorOpenMoveDone→SetDoorState(DOOR_STATE_OPEN)`（5953）。
- **R682 五轮探针（r1-r5）均未观测到门打开**：`checkpoint_probe_console_r682_city_c2_to_c3_r3.log`（共 194 行，r5 同构 195 行）第 89-101 行：
  - 第 90-91 行：`R682_DOOR idx=0 kind=other x=-880.23 y=-1746.5 z=552.67 dist=7138.81 returndelay=-1` / `R682_DOOR idx=1 kind=end x=3737.03 y=3698.09 z=552.67 dist=0 returndelay=-1`；第 92 行：`DOOR_RETURNDELAY kind=end value=-1` → **R682 补丁后引擎读回的 `m_flAutoReturnDelay` 确为 `-1`**。模板 `r682_checkpoint_probe.nut.tmpl:187` 先 `NetProps.SetPropInt(door_end,"m_bLocked",0)` 把终点门强制解锁（排除"门被锁"为主因），`:197` 再 `EntFireByHandle(door_end, "Use", "", 0, host, host)`。
  - 第 95 行：`DOOR_HOLD_CHECK elapsed=2 door=state=0,locked=0`；第 96-100 行：`PHASE1 only_host_inside … door=state=0,locked=0` / `PHASE1_WAIT elapsed=1.5 … state=0,locked=0` / `PHASE1_WAIT elapsed=3 … state=0,locked=0` / `PHASE1_OK only_host_no_transition`；第 101 行：`PHASE2 all_inside … door=state=0,locked=0` → **Use 调用之后门状态始终为 state=0（CLOSED），没有任何 OPENING/OPEN 迁移**。
  - r5 第 117-120 行：`WAIT elapsed=2/4/6/8 door=state=0,locked=1`（全员进房间后门被锁，见 §1.3 的 `LockAllDoors`）——门状态仍是 0，只是 `m_bLocked` 变 1。
  - 说明：R682 五轮探针均未观测到门打开，console 中没有 `+use` 相关行，也从未出现 `m_eDoorState` 为 1/2 的读数；探针结果 JSON `checkpoint_probe_result_r682_city_c2_to_c3_r5.json` 的 `markers.door_returndelay_line` / `markers.door_hold_line` / `info_lines` 与上述 console 行一致（`markers.map_next_seen=true`、`arrive_seen=true`，说明转场是通过"全员进屋+门关"这一路走通的）。
- **"真实 +USE 能开门并保持"的外部实证来自 R681 走图日志**：`_r681_work/logs/walk_console_r681.log`（共 3138 行）第 954 行 `DOORS map=metro_c1 ent=0/0` → 第 957/959 行 `ent=1/0`（开门中）→ 第 966-968 行 `ent=2/0`（已开）→ 第 970-973 行跨门后仍保持 `ent=2/0`（`ent` 为 R681W 日志打印的 `m_eDoorState/m_bLocked` 二元组）。该日志**未打印 `m_flAutoReturnDelay`**，因此"真实按键下门不回弹"的具体时间常数只能由 §1.3-5 的 `WillAutoReturn` 代码路径解释，属【推断】。
- 小结：R682 探针只能证"EntFire Use 后门一直 `state=0`、`returndelay=-1`、全员进屋后 `locked=1`"；"真人 +USE 可开门（ent 1→2 保持）"由 R681 walk 日志 + §1.1 的 `choose_opendoor→PlayerOpen` 源码链共同支撑，两者相互独立。

### 1.3 "检查点锁定"与"自动回弹"的完整因果

1. **出生锁定（仅当门模型带解锁序列）**：`CPropDoorRotatingCheckpoint::Spawn` 取 `ACT_DOOR_ANIMTOUNLOCK` 序列，存在则 `Lock(false)`，然后固定 `m_takedamage=DAMAGE_EVENTS_ONLY`、`m_bForceClosed=true`（props.cpp:8067-8080）。本工程门模型 `models/props_doors/checkpoint_door_-02.mdl` 无该序列 → `m_hasUnlockSequence=false` → 出生 `m_bLocked=0`（r3/r5 console 第 90-101 行实测 `locked=0` 一致）。**【源码实测 + 日志实测】**
2. **Checkpoint 区域识别门**：`Checkpoint::OnRoundRestart` 在 checkpoint 区包围盒外扩 `GenerationStepSize*2`、上加 `HumanHeight` 的射线下枚举，只认 `m_takedamage==DAMAGE_EVENTS_ONLY && ClassMatches("prop_door_rotating_checkpoint")` 的门并 `CheckpointDisable(true)`（checkpoint.cpp:188-209）。→ 用作检查点的门**必须**是 `prop_door_rotating_checkpoint` 且落在 checkpoint 区包围盒附近；`CheckpointDisable(true)` 会把 checkpoint 门的 takedamage 设为 DAMAGE_EVENTS_ONLY 并在已关闭时 `OnDoorClosed()`（props.cpp:5072-5087）；`OnDoorClosed` 会通知 2000u 内最近的 `info_changelevel` 的 `CheckpointDoorClosed` 输入（props.cpp:8178-8188）。
3. **"全员进屋 → 转场"判定**：`InfoChangelevel::UpdateChangelevel` 要求 `m_isSurvivorInside && !m_isZombieInside`（changelevel.cpp:356-360）；"inside" = `IsTouching(actor)` 且 actor 最后所在 area 带 `SPAWN_CHECKPOINT`，且至少一名真人或全 bot 队（297-316）；僵尸进区会阻断（319-327）；且 `checkpoint->AreAllDoorsClosed()` 必须为真（365, 626-642；**m_propDoors 为空时 `AreAllDoorsClosed()` 返回 false → 永卡**）。
4. **转场启动即锁门**：`StartChangeLevel()`（changelevel.cpp:613-700）：`TheZombieManager->OnChangelevelStart()`（654）、`checkpoint->LockAllDoors()`（657-660 → checkpoint.cpp:647-658 `AcceptInput("Close")`+`AcceptInput("Lock")`）、冻结全员（690-691）、`g_pGameRules->OnBeginChangeLevel(m_mapName)`（681）、`TheDirector->DirectorChangelevel(m_mapName, NULL)`（725）。→ **locked=1 是进入转场后的必然状态**，之后再按 +USE 也开不了（这也是 StartChangeLevel 之后一切门操作都要按"锁死"预期来写的原因）。**【源码实测】**
5. **自动回弹**：`m_flAutoReturnDelay`（键 `returndelay`，props.cpp:4844）；负一以外的任何值（含缺键/0）都会让 `DoorOpenMoveDone` 排一个 `delay+0.1s` 的 `DoorAutoCloseThink`（5955-5965；`DoorAutoCloseThink` 若可关就 `DoorClose()`，5993-6015）。日志实测：R682 补丁后引擎回读 `returndelay=-1`（r3/r5 console 第 90-92 行 `R682_DOOR … returndelay=-1`、`DOOR_RETURNDELAY kind=end value=-1`）；R681 已给 metro 6 门补 `-1`（`_r681_work/logs/patch_door_returndelay_r681.json`：metro_c1/c2/c3 各 2 门，`returndelay=-1`）。
   - 对本工程的含义：**检查点门被回弹（自动关上）是 R682 之前"BOT 被锁门外"的根因**；补 `-1` 后门保持开启直到转场把门 `Close+Lock`。**【推断：由 `WillAutoReturn` 代码路径 + R681 walk 日志（ent 1→2 保持，但未打印 returndelay）推得】**
6. **状态机还有两处会在意"是否能开"**：`DoorActivate` 有 `m_closedTimer` 冷却（props.cpp:5830-5846）；`DoorOpen` 开头 `if (TheDirector->GetSessionManager()->IsWaitingForTeamReady()) return;`（5861-5862），并且 `TryOpenClose` 在 `IsWaitingForTeamReady() && IsDoorClosed() && IsCheckpointDoor()` 时直接播锁定音+发 `waiting_checkpoint_door_used` 事件后返回 false（5493-5517）。**【源码实测】**

### 1.4 R683 可复用的操作口径（含"待实测"标注）

- 想让脚本"像玩家一样开关门"：`EntFireByHandle(door, "PlayerOpen", "", 0, host, host)` / `"PlayerClose"`；门锁着且是 checkpoint 门 → 会走 `OnCheckpointDoorUnlocked`（模型有动画时播解锁动画；本工程门无动画 → 直接 `Unlock()`，8084-8116）。**【推断，R683 值得实测确认】**
- 只想"无条件把门打开/关上"：`EntFireByHandle(door, "Open")` / `"Close"`；门被 `m_bLocked` 挡住时 `Open` 无效，需要先 `Unlock`（或直接 `NetProps.SetPropInt(door,"m_bLocked",0)`——R682 探针模板 187 行调用过它，r1-r5 日志其后 `locked=0`）。**【源码实测 + 日志实测（SetPropInt）；Open/Unlock 组合的实际开合效果为推断，未实机】**
- **禁止**再指望 `EntFire(door,"Use",…,activator=真人)` 开任何 `prop_door_rotating*` 门（源码级必败）。**【源码实测】**
- 门被 `Close` 之后想重开：留意 `m_closedTimer` 冷却和 `IsWaitingForTeamReady` 守卫。**【源码实测】**
- 若只是"把门弄开好让 bot 通过"，建议保证 `returndelay=-1` 后由原地 `Open`/`PlayerOpen` 打开且不关；转场开始后（`StartChangeLevel` 已执行）不要再指望按键。**【推断，未实机验证】**

---

## 2. 主题②：`func_nav_attribute_region` 的 spawnflags=0 与 NAV area 属性 OR 机制

### 2.1 源码事实（全部【源码实测】）

- 类定义：`CFuncNavAttributeRegion`（terrornav.cpp:6033-6062），`func_nav_attribute_region` 与 `point_nav_attribute_region` 两个 classname 共用同一实现（6058/6062 两个 `LINK_ENTITY_TO_CLASS`）。
- 属性键只有三个：`DEFINE_KEYFIELD(m_bPrecise,FIELD_BOOLEAN,"precise")`、`crouch`、`stairs`（6048-6050）；对外输入只有 `ApplyNavAttributes`（6051, InputApplyNavAttributes 6099-6141）。
- **它不是"属性编辑器"，只是"按 brush 涂位"**：
  - `Spawn()`：brush 版 `SetSolid(SOLID_BSP)+SetModel()`；point 版 `SOLID_BBOX`；两者都 `AddSolidFlags(FSOLID_NOT_SOLID)`、`MOVETYPE_NONE`、`EF_NODRAW`（6066-6084）。若 `TheNavMesh->IsLoaded()` 则当场 `InputApplyNavAttributes`（6086-6094）。
  - `InputApplyNavAttributes()`（6099-6141）：先 `regionExtent.Init(this)`；临时 `RemoveSolidFlags(FSOLID_NOT_SOLID)`；遍历 `TheNavAreas` 全部 area：`areaExtent.hi.z += 1.0f` 做"贴地垫高"补偿（6116）→ `regionExtent.IsOverlapping(areaExtent)`（6117）→ `ClipRayToEntity(ray, MASK_ALL, this)` 要求 `tr.startsolid`（真实 3D 相交，6122-6124）→ 才算命中：
    - `area->SetSpawnAttributes( area->GetSpawnAttributes() | m_spawnflags )`（**6126，核心 OR**）；
    - 三个布尔各自 `SetAttributes(area->GetAttributes() | NAV_MESH_PRECISE/NAV_MESH_CROUCH/NAV_MESH_STAIRS)`（6127-6138，OR 到 NAV_MESH 位，与 spawn 属性是两套位）；
    - 最后恢复 `FSOLID_NOT_SOLID`（6143）。
  - 因此 **`spawnflags = 0` 就是 `x | 0 == x`：完全无效果；且不能用来"清除/覆盖"已有属性位**（要消某位只能改 .nav 的 area 值或不去涂它，或另用别的工具/脚本去清）。
- 位值（terrornav.h:118-156）：`SPAWN_PLAYER_START=0x80`、`SPAWN_CHECKPOINT=0x800`、`SPAWN_NO_MOBS=0x2000`、`SPAWN_FINALE=0x40`、`SPAWN_RESCUE_VEHICLE=0x8000`、`SPAWN_BATTLEFIELD=0x100` 等；存盘只保存 `m_spawnAttributes & SPAWN_SAVED_ATTRIBUTES`（terrornavfile.cpp:151，掩码见 terrornav.h:153-155，不含 `SPAWN_DOOR`/`SPAWN_ESCAPE_ROUTE`/`SPAWN_DEBUG`）；读盘 `SetSpawnAttributes(areaKey->GetInt("SpawnAttributes"))`（terrornav.cpp:2318）。→ `2048=0x800(SPAWN_CHECKPOINT)`、`2176=0x880(SPAWN_CHECKPOINT|SPAWN_PLAYER_START)`、`8192=0x2000(SPAWN_NO_MOBS)`、`64=0x40(SPAWN_FINALE)`、`32768=0x8000(SPAWN_RESCUE_VEHICLE)` 全部对得上（R682 BSP 实测）。
- 涂位时机共 3 处：① nav 生成结束时 `PostCustomAnalysis()`（nav_generate.cpp:3862-3863）里对两类 region 逐个 `AcceptInput("ApplyNavAttributes")`（terrornav.cpp:4809-4821）；② **载入现成 .nav 时** `TerrorNavMesh::PostLoad()` 再对两类 region 逐个 Apply（terrornavfile.cpp:394-417）——本次只读核对确认了它的存在，这一点很关键：**运行时 area 的 spawn 属性 = .nav 里存的值 ∪ map 里 region 的 spawnflags**（load 时会再 OR 一次）；③ nav 已加载后 Spawn 的 region（6086-6094）。
- area 的合并（merge）用 `& SPAWN_SAVED_ATTRIBUTES` 比较来决定能不能合（terrornav.cpp:185）；【推断】合并/拆分后属性以 OR 归并——与 6126 的 OR 语义一致，不做"清位"。

### 2.2 对 R682 现状的解读（数据见 §4 的 BSP 实测表）

- **city_c1 / highrise_c1 / metro_c1**：起点屋 `attr_checkpoint_room=2176`（CHECKPOINT|PLAYER_START）、`attr_nomobs_room=8192`（NO_MOBS），终点屋 `attr_checkpoint_room=2048`（只 CHECKPOINT）、`attr_nomobs_room=8192`。→ 逻辑成立：起点房间同时给 `SPAWN_PLAYER_START`，终点房间只给 `SPAWN_CHECKPOINT`。
- **city_c2 / highrise_c2**（R682 补丁 `mode=end_room`，patch_all_r682.py:53-58, 108-120）：终点屋两枚 region 的 `spawnflags` 被置 0（实测 BSP：`attr_checkpoint_room=0, attr_nomobs_room=0`）。**按 §2.1 的 OR 语义，这等于"这两个 region 不再贡献任何位"**——终点屋的 CHECKPOINT/NO_MOBS 位只能靠 .nav 的存量值或其它来源（R682 的 NAV 补丁只清了擦边 area 14101 的 0x2800，patch_all_r682.py:54-55）。**如果 R683 发现 city_c2/highrise_c2 终点屋需要 CHECKPOINT 位，置 0 的 region 不会补回来，必须恢复 spawnflags 或重写 .nav。**
- **wheat_c1/c2/c3**（`mode=all`）：全部 4 枚 region 置 0（实测 `0/0/0/0`），NAV 的 checkpoint zone 由 `[1]→[]`、`[1,1]→[]`（`_r682_work/logs/patch_all_r682.json`：wheat_c1 zones [1]→[]，wheat_c2/c3 [1,1]→[]）——**这恰好证明 OR 逻辑：spawnflags 一置 0，zone 就消失**（当然也叠加了 R682 对 NAV 擦边 area 的清除）。**【VMF/BSP 实测 + 日志实测】**
- **island_c1/c2/c3**（`mode=none`）：region 仍是 2048 / 8192（实测），与 `checkpoint zone 数 []→[]`【日志实测 patch_all_r682.json：island zones 均为 []】形成一对矛盾点——island 有 CHECKPOINT region 却没有 zone（因为旧链 `info_changelevel` 无效 ⇒ checkpoint 不成立；详见 §3）。**R683 若把 island 升级官方链，region 不用动但 info_changelevel/landmark 必须重做。**
- **wheat 的注意点（升级前置）**：若未来要把 wheat 从旧链升级到官方 `info_changelevel` 链，**R682 置 0 的 4 枚 region 必须恢复/重写 spawnflags，并重烙 .nav**——因为 OR 0 不会再生效，单靠 VMF 恢复不够，载入时 `PostLoad` 会用 region 的 spawnflags 再 OR 一遍（若只修 VMF/BSP 而 .nav 没烙，运行时 OR 会把属性加上，但 .nav 里存的值仍是旧值；两侧要一起对齐）。

---

## 3. 主题③：旧 `checkpoint_landmark + finale_end_trigger` 链 vs 官方 `info_changelevel` 链

### 3.1 官方链（city/highrise/metro：已跑通到 c3 的 1→2→3 链）的硬要求（源码 + 实测）

| 环节 | 官方链要求 | 源码/实测依据 |
|---|---|---|
| 换关触发器 | `info_changelevel` 必须 **brush** 实体（`InitTrigger()`，point 实体无碰撞体） | changelevel.cpp:193-195 |
| map | 必须非空且 ≠ 当前图，否则 `UTIL_Remove(this)`（静默失效，控制台打 `an info_changelevel doesn't have a map` / `points to the current map`） | 172-184 |
| landmark | 必须非空（否则 186-191 remove）；名字要匹配**目标图**的 `info_landmark`；两图相对平移由 landmark 偏移决定（`GetTransitionedLandmarkOffset`） | 186-191；changelevel.cpp:70-81 |
| landmark 位置 | `Activate()` 会 `GetClusterForOrigin(landmark->GetAbsOrigin())<0` → `Warning "landmark embedded in solid! This will break level transitions!"` | 497-514 |
| 门 | 房间里的 `prop_door_rotating_checkpoint`；`AreAllDoorsClosed()` 为真（无门时是 false，直接卡死） | checkpoint.cpp:188-209, 626-642 |
| zone/area | 玩家/僵尸都必须站在带 `SPAWN_CHECKPOINT` 的 area 里才算 "inside"；区由 region `SPAWN_CHECKPOINT` + .nav 共同决定 | changelevel.cpp:297-327；terrornav.cpp:6126 |
| 真人条件 | 至少 1 名真人在 inside（或全 bot 队）；有僵尸 inside 则不算 | 305-309, 319-327 |
| 门关事件 | 门 `OnDoorClosed/OnDoorOpened` 会通知 2000u 内最近的 info_changelevel 的 `CheckpointDoorClosed/Opened` | props.cpp:8178-8205 |
| 转场执行 | `StartChangeLevel` → `LockAllDoors()` → `SaveEntities` → `DirectorChangelevel(map)` | changelevel.cpp:613-725 |

**R682 实测各图的官方链实体值（VMF 解析，`chain_entities_r682.json`）**：
- city_c1：`info_changelevel checkpoint_changelevel_city_c2`（map=`city_c2`, landmark=`landmark_city_c2`, sf=0, brush bbox z 440..584，即 376×376×144 的触发器）；门：`checkpoint_entrance`/`checkpoint_exit`，`returndelay=-1`，sf=8192（=`SF_DOOR_USE_CLOSES`，门在开启状态可被 +USE 提前关上，doors.h:36）。
- city_c2：`checkpoint_changelevel_city_c3`（map=`city_c3`, landmark=`landmark_city_c3`）。
- island/wheat：**没有一条有效的 `info_changelevel`**（全部是空的、被 remove）。

### 3.2 旧链（island/wheat）现状（VMF/BSP 实测 + 源码实测）

- **island_c1/c2/c3**：`info_changelevel` 各 2/2/1 个，**全部 `map=""`, `landmark=""`，是点实体（无 bbox）**，`targetname` 都叫 `checkpoint_landmark`；同图两个 `info_landmark` 也叫 `checkpoint_landmark`（**重名**，如 island_c1 有 (-2407.81,-1558.72,221.0) 与 (2401.74,1570.18,508.0) 两个同名）。→ 进游戏后：全部 `UTIL_Remove`（changelevel.cpp:172-177）→ `IsValidChangelevel()` 恒 false → `m_outwardFacing=false`（checkpoint.cpp:186）→ **永远不走 `StartChangeLevel`**；`Checkpoint::UpdateChangelevel` 的"all inside"判定只会在 `m_disablingDoors && !m_outwardFacing` 分支里做 `CheckpointLeft` 处理（445-462），不转场。
- **wheat_c1/c2/c3**：与 island 完全同构（各 2/2/2 个空 `info_changelevel` + 重名 `checkpoint_landmark`），另有 `finale_end_trigger`（`trigger_multiple`, sf=1）`OnStartTouch → finale_game_end,EndGame`（wheat_c3 实测；wheat_c1/c2 只有 `game_end finale_game_end` 而无触发连接）。**wheat 的全部 attr region 已被 R682 置 0**（§2.2），所以 wheat 现在既无 CHECKPOINT zone、也无有效 info_changelevel。
- **island_c3**：`FinaleRelay2`（logic_relay）`OnTrigger → FinaleEnd,EndGame`；`FinaleEnd` 是 `game_end`；island_c1/c2 也各有一个无连接 `game_end finale_game_end`。
- **与官方链的差异一句话总结**：官方链依赖"brush 的 info_changelevel + 非空 map/landmark + SPAWN_CHECKPOINT zone + 门 + 房间"这套引擎判定；旧链的 `checkpoint_landmark`/`finale_end_trigger→game_end` 是 **L4D1 时代/编辑遗留的占位**，其 `info_changelevel` 在 L4D2 引擎里**出生即被删除**，`game_end` 只结束战局，不含目标地图/landmark，**无法做跨图转场**。**【源码实测 + VMF 实测】**

### 3.3 R683 若升级 island/wheat 到官方链的注意事项（**整节为升级方案建议，未实机验证，统一标【推断】；括号内源码/实测引用仅说明该建议所依据的既有事实**）

1. **【推断】先清旧占位**：删掉/改名所有空 `info_changelevel` 与重名 `info_landmark`（`Checkpoint::OnRoundRestart` 用 `UTIL_FindEntityByClassnameNearest("info_changelevel",…)` 取最近一个；若最近的是空实体则 `IsValidChangelevel()` false → `m_outwardFacing=false`——此为源码实测，清理动作本身未实机）；一起处理 c1/c2 的无连接 `game_end finale_game_end`（避免中途误触发结束）。
2. **【推断】重做每张中间图的 info_changelevel**（brush、map=下一图名、landmark=下一图的 `info_landmark` 名），并在**两张图**各自保留 `info_landmark`（别嵌 solid、别与其它实体重名）；landmark 只提供平移不提供旋转（只有 `coldstream3_coldstream4` 特例 hack 旋转 180°，changelevel.cpp:84-99），**所以两图 landmark 周围几何/门朝向必须同向**。
3. **【推断】恢复 checkpoint 区**：island 的 region 仍是 2048（保留），wheat 被置 0 的 4 枚 region 必须恢复/重写 spawnflags（至少 CHECKPOINT=0x800 与 NO_MOBS=0x2000，起点屋按需 0x880），然后**重烙 .nav 的 SpawnAttributes**（OR 语义：置 0 涂不上、且 .nav 里的旧 0x2800 已被 R682 清过）。
4. **【推断】门**：每张中间图要有 `prop_door_rotating_checkpoint` 且**落在 checkpoint 区包围盒外扩 `2*GenerationStepSize` 内**；`returndelay` 必须写 `-1`（否则 0.1s 回弹；本工程已统一补过）；门名按引擎习惯给 `checkpoint_entrance`/`checkpoint_exit`（`IsCheckpointExitDoor` 按字符串比较 `"checkpoint_exit"`，props.cpp:6689；对战模式下有特殊保护）。
5. **【推断】zone 数量要复核**：R682 patch 日志显示 city_c1/highrise_c1 的 checkpoint 区分成了 4 个连通块 `[34,6,2,1]`、city_c2 3 个 `[58,13,1]`——多块 zone 是否各自生成 `Checkpoint` 对象、是否只有含 info_changelevel 的那块能触发转场，均未实机验证；升级时务必核对 target zone 是**唯一且包含 info_changelevel** 的那块，避免"全员已在正确区域但判定走到别的 zone"。
6. **【推断】测试判据（建议写入 R683 验收）**：控制台无 `an info_changelevel doesn't have a map` / `points to the current map` / `doesn't have a landmark` / `landmark embedded in solid!` 警告；`Checkpoint` 的 `m_outwardFacing=true`；全员进屋+门关 → `map_transition` 事件 → `LockAllDoors` 后门 `locked=1` → 切到 `next_map` 且落点相对 landmark 一致。
7. **【推断】风险提醒**：与 R682 不同，升级必须动 `info_changelevel` 的 brush 几何（新增 solid）——srctools 重打包可能重排 faces/models lump，**务必先备份 BSP 并做 lump 差异对比**（R682 的补丁之所以只改 ENTITIES/NAV 就是避免动几何）。

---

## 4. 本次只读核查的数据（用于支撑上文与 R683 基线）

### 4.1 12 图 BSP ENTITIES 复核（只读脚本 `verify_bsp_entities_r682.py`，输出 `verify_bsp_entities_r682_output.txt`）

| 图 | 坏引号(bad1/bad2) | `attr_checkpoint_room` / `attr_nomobs_room` spawnflags（BSP 实读） |
|---|---|---|
| city_c1 | 0/0 | 2176 / 8192（起点屋）；**2048 / 8192**（终点屋） |
| city_c2 | 0/0 | 2176 / 8192（起点屋）；**0 / 0**（终点屋，R682 置 0） |
| city_c3 | 0/0 | 2176 / 8192（起点屋）；attr_finale_room=64；attr_rescue_vehicle=32768 |
| highrise_c1 | 0/0 | 同 city_c1 |
| highrise_c2 | 0/0 | 同 city_c2（终点屋 0/0） |
| highrise_c3 | 0/0 | 2176 / 8192；attr_finale_room=64；attr_rescue_vehicle=32768 |
| island_c1 | 0/0 | 2048 / 8192 ×2（起终点屋都是 2048，无 PLAYER_START） |
| island_c2 | 0/0 | 2048 / 8192 ×2 |
| island_c3 | 0/0 | 2048 / 8192（1 组） |
| wheat_c1/c2/c3 | 0/0 | 全部 0 / 0（R682 置 0） |
| **合计** | **0 处损坏** | — |

- **`"spawnflags" "0""` 追责结论**：来自 `patch_all_r682.py:120` 的正则 `re.subn(r'(\t"spawnflags"\s+)"[^"]+(")', r'\1"0"\2', …)` 多保留了一个 `\2` 引号；只污染 **VMF 文本文件**（16 处：city_c2 2、highrise_c2 2、wheat_c1-3 各 4）。**BSP 的 ENTITIES 是 srctools 结构化写的（`patch_vmf.py` 对 VMF 文本 / `patch_bsp.py` 对 BSP 分开改），本次逐字节复查全部 12 张 BSP 的 ENTITIES lump 都无损坏（bad1=bad2=0）**，region 的 spawnflags 也读得正确值（上表）——说明 **BSP 侧未被该 bug 波及**；`final_packages` 的 4 个 VPK sha256 与 `_r682_work/logs/final_packages_update_r682.json` 的 `new` 哈希逐一对上（city 475711381 / highrise 475719285 / island 232114900 / wheat 202855746，`match=True`），**最终 VPK 中亦无该损坏**（VPK 由 `repack_all_r682.json` 从 `out_r682` 的同名 BSP 替换 `maps/*.bsp`，见其 `replaced` 列表与 `unchanged_entries_checked=144`）。主代理已把 5 个 VMF 的 16 处修掉并留档 `vmf_spawnflags_fix_r682.json`（fixed_total=16, bad_remaining=[]），与本次读到的 `out_r682` 现状（sha256 已匹配修复后值）一致。**【VMF/BSP 实测 + 日志实测】**

### 4.2 换关实体清单（VMF 实测，节选；完整见 `chain_entities_r682.json`）

| 图 | info_changelevel（name / map / landmark） | 门（name / returndelay） | 结尾机制 |
|---|---|---|---|
| city_c1 | checkpoint_changelevel_city_c2 / city_c2 / landmark_city_c2 | checkpoint_entrance + checkpoint_exit / -1 | — |
| city_c2 | checkpoint_changelevel_city_c3 / city_c3 / landmark_city_c3 | 同上 / -1 | — |
| city_c3 | 无 | checkpoint_entrance ×2 / -1 | FinaleRelay→FinaleTrigger…（无 game_end） |
| highrise_c1/c2 | checkpoint_changelevel_highrise_c2/c3 | 同 city / -1 | — |
| highrise_c3 | 无 | checkpoint_entrance ×2 / -1 | FinaleRelay→FinaleTrigger…（无 game_end） |
| island_c1 | checkpoint_landmark / **空 / 空** ×2（点实体） | checkpoint_entrance ×2 / -1 | game_end finale_game_end（无连接） |
| island_c2 | 同 island_c1 | 同上 / -1 | game_end finale_game_end（无连接） |
| island_c3 | checkpoint_landmark / **空 / 空** ×1 | checkpoint_entrance ×1 / -1 | FinaleRelay2 → FinaleEnd,EndGame |
| wheat_c1/c2 | checkpoint_landmark / **空 / 空** ×2 | checkpoint_entrance ×2 / -1 | game_end finale_game_end（无连接） |
| wheat_c3 | checkpoint_landmark / **空 / 空** ×2 | checkpoint_entrance ×2 / -1 | finale_end_trigger(trigger_multiple)→finale_game_end,EndGame |
| metro_c1/c2 | checkpoint_changelevel_metro_c2/c3（官方链） | checkpoint_entrance+exit（本表读的是 `_r680_work/out_r680` 旧输出，`returndelay` 为空；**R681 已补** `-1`，见 patch_door_returndelay_r681.json） | — |
| metro_c3 | 无 | 同 metro 旧输出 | finale_end_trigger→finale_game_end,EndGame |

---

## 5. R683 检查清单（可直接勾选复用）

> 标注约定：未标【源码实测】的条目为基于源码/数据的【推断】（未实机验证），R683 落地前需实机确认。

**A. 门语义（改脚本/做机关前先过）**
- [ ] 脚本里不再出现 `EntFire([prop_door_rotating*], "Use", …, activator=真人)`（必失败，props.cpp:5440-5442）。【源码实测】
- [ ] 【推断】"用门"统一 `PlayerOpen`/`PlayerClose`（activator 给真人或 survivor bot）；"强制开关"用 `Open`/`Close`（未锁才生效）；先 `Unlock` 再 `Open` 作为组合兜底。
- [ ] VMF/BSP 里每扇 `prop_door_rotating_checkpoint` 带 `"returndelay" "-1"`（缺键=0 → 0.1s 回弹属【推断】）；探针/日志抽查 `NetProps.GetPropFloat(door,"m_flAutoReturnDelay") == -1`。【日志实测】
- [ ] 需要被 Checkpoint 识别的门：classname 必须 `prop_door_rotating_checkpoint`，且落在 checkpoint 区包围盒外扩 `2*GenerationStepSize` + HumanHeight 的射线路由内（checkpoint.cpp:188-209）；房间内无门 → `AreAllDoorsClosed()` 恒 false → 转场卡死。【源码实测】
- [ ] 转场开始后（`IsWaitingForTeamReady`/`LockAllDoors` 之后）门的预期是 `Close`+`Lock`（`m_bLocked=1`），测试不要误报"门锁了"。【源码实测 + 日志实测】
- [ ] 观测量用 `m_eDoorState`（0 CLOSED / 1 OPENING / 2 OPEN / 3 CLOSING / 4 AJAR）与 `m_bLocked`；`state=0` 表示从未动过，不要拿它当"门开过又关了"。【源码实测】

**B. NAV 属性区**
- [ ] 理解 `spawnflags=0` = OR 0 = 无效果，**不是清除**；想清属性需改 .nav 或删除/改写 region。【源码实测】
- [ ] 若给某房间涂位：spawnflags 用 `2048`（CHECKPOINT）/`2176`（+PLAYER_START）/`8192`（NO_MOBS）等位组合（位表 terrornav.h:118-156）；brush 必须真实 3D 相交（z 别只擦地面，`hi.z+=1.0f` 只垫 1u）。【源码实测】
- [ ] 【推断】改完 region 后必须**重烙 .nav 的 SpawnAttributes 并重对齐 bsp_size**（项目工具 `r512_nav_patch_bspsize.mjs`）；否则 .nav 与 map 两侧不一致。
- [ ] 运行期别指望 region 覆盖 .nav：加载时 `TerrorNavMesh::PostLoad` 会用 region spawnflags 再 OR 一次（terrornavfile.cpp:402-417），只加不减——要"减"就必须改 .nav。【源码实测】
- [ ] 【推断】重点跟进的现状缺口：city_c2/highrise_c2 终点屋 region 已 0/0、wheat 全部 region 已 0/0；升级官方链前按 §3.3 恢复。

**C. 换关链（island/wheat 升级前核对）**
- [ ] island/wheat 现存的 `info_changelevel` 是空 map/landmark 点实体（出生即 UTIL_Remove）→ 改为 brush + 填 map + 填 landmark；检查控制台无 4 类 warning（no map / current map / no landmark / landmark embedded in solid）。【源码实测 + VMF 实测】
- [ ] 【推断】`info_landmark` 名字唯一（现行都有重名 `checkpoint_landmark`）、不在 solid 内、两图 landmark 周围几何同朝向（引擎只平移不旋转）。
- [ ] 【推断】每张中间图的 `SPAWN_CHECKPOINT` zone：数量与归属核对（city_c1 曾 [34,6,2,1] 多块）；目标 zone 唯一包含该图的 info_changelevel。
- [ ] 起点屋保留 `SPAWN_PLAYER_START` 的组合（如 2176），终点屋只给 CHECKPOINT+NO_MOBS（2048+8192）。【VMF/BSP 实测基线】
- [ ] 【推断】清理/确认旧链 `finale_end_trigger→game_end` 不再在中间图触发；升级动几何时先备份 BSP + 做 lump 差异对比（避免 R682 之外的新风险）。
- [ ] 【推断】验收观测：`map_transition` 事件、门 `locked=1`、`DirectorChangelevel(target)` 收到目标图、切图后落点=landmark 偏移、`Checkpoint.m_outwardFacing=true`。

**D. 本次同类 bug 的护栏**
- [ ] 任何对 VMF/BSP 的文本级 `re.sub` 替换后，跑一次结构校验（如统计 `""`、`"-?\d+""` 异常行），避免再出现 `"spawnflags" "0""` 类残留。
- [ ] 发布前核对 `final_packages` 与 `_r682_work/logs/final_packages_update_r682.json` 的 `new` sha256 全等。

---

## 6. 未解/待 R683 实机验证（明确标不确定）
1. `EntFireByHandle(door,"PlayerOpen","",0,host,host)` 是否真能让 checkpoint 门解锁/打开（走 `TryOpenClose` 的源码路径支持，但没跑游戏验证）。
2. `EntFireByHandle(door,"Open")` 在 `m_bLocked=0` 时打开、或用 `Unlock` 后打开是否受 `IsWaitingForTeamReady()` 的时窗影响（源码有守卫，未实测时点）。
3. `Use` 输入 + bot activator 是否真的能驱动 `Use→OnUse→TryOpenClose`（NextBotPlayer `IsNetClient()=false` 支持推断，未实机）。
4. 缺 `returndelay` 键时引擎默认值到底是不是 0（内存未初始化成员；R681/R682 补丁后已无缺键样本，无法实测旧样本；仅从"回弹现象+代码路径"推定）。
5. `EndMultiplayerGame()` 的 L4D2 具体实现文件不在本源码树（只在基类 gamerules.h:347 见空实现），故 `game_end` 之后战后结算/切图的精确行为未从源码核对。
6. city_c1 checkpoint zone 为 4 块、city_c2 为 3 块（`patch_all_r682.json`）是否影响官方链判定——未在游戏里数上多块 zone 的 Checkpoint 行为。

---

## 7. 引用摘要（本地文件与行号）

**源码（`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\...`）**
- `server\props.cpp:5434-5454` `CBasePropDoor::Use`：`if ( player && player->IsNetClient() ) return;`
- `server\props.cpp:5392-5425` `InputPlayerOpen/InputPlayerClose` → `TryOpenClose(...,ACTION_OPEN/CLOSE)`
- `server\props.cpp:5459-5647` `TryOpenClose`（5569-5591 锁门→OnCheckpointDoorUnlocked/锁定音；5594-5620 m_bLocked/zombie→OPENFAIL；5615-5619 DoorActivate）
- `server\props.cpp:5656-5659` `OnUse → TryOpenClose(OPEN|CLOSE)`；`5664-5689` `InputClose/InputLock/InputOpen`；`5710-5723` `OpenIfUnlocked`（m_bLocked return）
- `server\props.cpp:4844` `DEFINE_KEYFIELD(m_flAutoReturnDelay, FIELD_FLOAT, "returndelay")`；`5943-5965` `DoorOpenMoveDone`（WillAutoReturn→SetMoveDoneTime(delay+0.1)）；`5993-6015` `DoorAutoCloseThink`；`6021-6052` `DoorClose`
- `server\props.cpp:5830-5846` `DoorActivate`（m_closedTimer 冷却）；`5854-5862` `DoorOpen`（IsWaitingForTeamReady 早退）；`5898` `SetDoorState(DOOR_STATE_OPENING)`
- `server\props.cpp:5072-5087` `CheckpointDisable`；`5758-5786` `Lock/Unlock`；`5819-5824` `OnCheckpointDoorUnlocked`；`8067-8080` `CPropDoorRotatingCheckpoint::Spawn`；`8084-8116` `OnCheckpointDoorUnlocked`；`8159-8174` `UnlockThink`；`8178-8205` `OnDoorClosed/OnDoorOpened`（通知 info_changelevel）；`8136-8143` Versus 特例；`6689-6691` `"checkpoint_exit"` 名判定
- `server\basepropdoor.h:107-116` DoorState_t；`:126,184` m_flAutoReturnDelay/WillAutoReturn；`:181-182` 私有 Use/OnUse；`:214,219` m_eDoorState/m_bLocked；`:201-202` InputPlayerOpen/Close
- `server\baseentity.cpp:2268` `DEFINE_INPUTFUNC("Use", InputUse)`；`4575-4585` `InputUse → Use(...)`
- `server\player.h:370` `virtual bool IsNetClient(void) const { return true; }`；`server\nextbot\player\nextbotplayer.h:148` `{ return false; }`
- `shared\baseplayer_shared.cpp:1359,1364` `pUseEntity->AcceptInput("Use", this, this, …)`
- `server\terror\terrorplayer.cpp:11852-11875` `choose_opendoor/choose_closedoor` → `AcceptInput("PlayerOpen"/"PlayerClose")`；`:12845-12858` `CTerrorPlayer::PlayerUse → BaseClass::PlayerUse`
- `client\terror\clientterrorplayer.cpp:6382-6416` `UseDoor`/`ClientCmd("choose_opendoor")`；`:6447` `C_TerrorPlayer::PlayerUse`
- `shared\terror\terrorplayeruse.cpp:152-…` `CTerrorPlayer::FindUseEntity`（客户端/服务端复检）
- `server\terror\checkpoint.cpp:170-252` `OnRoundRestart`（179-186 info_changelevel 查找/outwardFacing；188-209 门枚举+CheckpointDisable）；`445-462` all-inside 判定；`626-642` `AreAllDoorsClosed`；`647-658` `LockAllDoors`
- `server\terror\changelevel.cpp:70-81` landmark 偏移；`139-165` KeyValue(map/landmark)；`170-214` Spawn（空 map/当前图/缺 landmark remove）；`218-230` `IsValidChangelevel`；`297-331` inside 判定；`356-457` `UpdateChangelevel`；`497-514` `Activate`（landmark solid warning）；`613-700` `StartChangeLevel`（656-660 LockAllDoors）；`725` `DirectorChangelevel`
- `server\terror\terrornav.cpp:4596, 4809-4821` `PostCustomAnalysis` 涂位；`6033-6063` CFuncNavAttributeRegion 输入/键；`6066-6095` Spawn；`6099-6141` `InputApplyNavAttributes`（6116 `+1.0f`；6126 `| m_spawnflags`；6127-6138 precise/crouch/stairs）；`terrornav.h:118-156` SPAWN 位/保存掩码；`terrornavfile.cpp:151` 存盘掩码、`:394-417` `TerrorNavMesh::PostLoad` 再涂位；`nav_generate.cpp:3862-3863` 生成期调用
- `shared\terror\terrorgamerules.cpp:3600-3616` `GetMissionNextMap`（按 mission/chapter 取下一图，供参考）

**日志/数据（本机）**
- `_r682_work\r682_checkpoint_probe.nut.tmpl`（共 391 行）：`:113-114` `GetPropInt(door_end,"m_eDoorState"/"m_bLocked")`；`:172,185` `GetPropFloat(…,"m_flAutoReturnDelay")`；`:179` 打印 `R682_DOOR … returndelay=`；`:187` `NetProps.SetPropInt(door_end,"m_bLocked",0)`；`:197` `EntFireByHandle(door_end,"Use","",0,host,host)`；`:300`、`:360` 周期 `EntFireByHandle(door_end,"Close","",0,null,null)`；`:303/323/328/338` 为 PHASE1/PHASE1_WAIT/PHASE1_OK/PHASE2 日志
- `_r682_work\logs\checkpoint_probe_console_r682_city_c2_to_c3_r3.log`（共 194 行）：`:89-101`（`:89` READY；`:90-91` `R682_DOOR … returndelay=-1`；`:92` `DOOR_RETURNDELAY kind=end value=-1`；`:95` `DOOR_HOLD_CHECK elapsed=2 door=state=0,locked=0`；`:96-101` PHASE1/PHASE1_WAIT/PHASE1_OK/PHASE2 全部 `door=state=0,locked=0`）
- `_r682_work\logs\checkpoint_probe_console_r682_city_c2_to_c3_r5.log`（共 195 行）：`:90-101` 同 r3；`:117-120` `WAIT elapsed=2/4/6/8 door=state=0,locked=1`；`:176` `Restoring 11 transitioned weapon spawns`
- `_r682_work\logs\checkpoint_probe_result_r682_city_c2_to_c3_r5.json`：`markers.door_returndelay_line`/`markers.door_hold_line`/`info_lines`（同上）、`markers.phase1_ok=true`、`phase2=true`、`map_next_seen=true`、`arrive_seen=true`
- `_r681_work\logs\walk_console_r681.log`（共 3138 行）：`:954` `DOORS map=metro_c1 ent=0/0`；`:957,959` `ent=1/0`；`:966-968` `ent=2/0`；`:970-973` 仍 `ent=2/0`（真实走图时门状态 1→2 并保持到穿过；该日志未打印 `m_flAutoReturnDelay`）
- `_r682_work\logs\patch_all_r682.json`（vmf_attrs_zeroed/bsp_attrs_zeroed、zones before→after）
- `_r682_work\logs\vmf_spawnflags_fix_r682.json`（fixed_total=16, bad_remaining=[]）
- `_r682_work\logs\final_packages_update_r682.json`、`repack_all_r682.json`（VPK sha / replaced maps）
- `_r681_work\logs\patch_door_returndelay_r681.json`（metro 6 门 returndelay=-1）
- `_r680_study\r680_study_metro_checkpoint.md`、`_r681_study\r681_study_report.md`（前轮结论背景）

**本次产出的只读工件（均在 `_r682_study\`）**
- `audit_chain_r682.py`（VMF 换关实体解析；可重跑）
- `chain_entities_r682.json`（15 图实体清单，含 bbox）
- `chain_entities_r682_summary.txt`（解析摘要）
- `verify_bsp_entities_r682.py` / `verify_bsp_entities_r682_output.txt`（BSP ENTITIES 无损坏复核 + final VPK sha 对照）

---

## 8. 信心指数

- 主题①（门输入语义/回退/锁定）：**8/10**（源码行级证据 + R682 探针日志（门始终 state=0、returndelay=-1、locked 0→1）+ R681 走图日志（ent 1→2 保持）三方可证；扣分项：`PlayerOpen`/`Open`/`Unlock` 组合未实机验证，全部推演结论已标【推断】）。
- 主题②（NAV 属性 OR 机制/spawnflags=0 语义）：**9/10**（源码行级 + BSP/VMF 实测 + zone 日志吻合）。
- 主题③（旧链 vs 官方链差异+升级注意）：**8/10**（差异与必填项为源码实测；升级建议整节标【推断】，"多块 zone 影响""wheat 恢复后实际转场"需 R683 实机验证）。
- §4 附带修复复核（BSP/VPK 无损坏）：**10/10**（逐字节解析 + sha256 对照）。