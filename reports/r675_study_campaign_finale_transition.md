# R675 学习报告：L4D2 战役换关、finale 官方链路与三条死接线源码核对

- 轮次：R675 只读学习线（不启动游戏、不编译、不改仓库；仅写 `D:\L4D2_Work\_r675_study\`）
- 日期：2026-12-29
- 方法：① 阅读本机 L4D2 源码树（`D:\L4D2_Work\l4d2_src\l4d2_src-main\`，2009 年初版快照，标注为"旧源"）；② 阅读本机已安装游戏 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd` / `base.fgd`（当前构建的实体定义，标注为"现版 FGD"），并对 `left4dead2\bin\server.dll` 做 ASCII 字符串核对；③ 解析 Valve 随 SDK 附带的官方/示例 VMF（`rescue_helicopter.vmf`、`tutorial05_complete.vmf`、`l4d_deadline01.vmf`、`l4d_deadline02_coop.vmf`）；④ 对照 Valve Developer Community（VDC）公开文档；⑤ 只读核对生成器 `D:\L4D2_Work\repo\tool\coord2map.mjs`、`build_type_campaign.ps1`、`build_campaign.ps1` 当前实现。
- 版本差异提醒：旧源为 2009 年 L4D2 初版；现版 FGD/DLL 为当前安装构建。凡两者有出入的地方下文均分别标注；以现版 FGD + DLL 字符串优先，旧源仅用于解释行为机制。

---

## 0. 结论速览（给主代理的 10 条）

1. **L4D2 的 `trigger_changelevel` 与 `info_changelevel` 是同一个类 `InfoChangelevel`**（旧源 `changelevel.cpp` 把两个名字都 `LINK_ENTITY_TO_CLASS` 到 `InfoChangelevel`；`triggers.cpp` 里 HL2 的 `CChangeLevel` 注册已被注释），**不是** HL2 的"踩进触发区就换图"语义。
2. 战役正常换关的官方路径是 `info_changelevel`（带 `map` / `landmark`），**硬门槛**：触发区内有存活幸存者且其 nav area 带 `SPAWN_CHECKPOINT`、**所有**存活幸存者都在里面、里面没有丧尸、checkpoint 门全部关闭（`prop_door_rotating_checkpoint`）；通过后走 `TheDirector->OnBeginTransition(true)` → `g_pGameRules->OnBeginChangeLevel(map)`（保存幸存者血量/装备/BOT 到 `g_SavedPlayers`）→ 约 `changelevel_pause_interval`（默认 8s）→ `DirectorChangelevel` → `engine->ChangeLevel`。**若 nav 没有 CHECKPOINT 区或没有 checkpoint 门，这套检查永远过不去。**
3. `point_servercommand` 发 `changelevel <map>` 是**引擎级换图**（`Host_Changelevel`），绕开 `OnBeginTransition/OnBeginChangeLevel`。下一张图 `m_wasTransitioned=false`，被当作"新开图"处理：没有转场暂停、幸存者/BOT 不从 `g_SavedPlayers` 恢复、队伍分数清零、`m_originalMapName` 重置为当前图。**能加载下一张图，但不是官方战役衔接**（血量/装备/BOT/战役会话连续性丢失）。
4. `game_end` 的 `EndGame` → `EndMultiplayerGame()` → `GoToIntermission()` → 打印 `Going to intermission...`、全员 `FL_FROZEN`、`g_fGameOver=true`；`mp_chattime`（默认 10s）后 `CCSGameRules::CheckGameOver` → `ChangeLevel()` → 优先 `nextlevel`、否则 mapcycle、没有 mapcycle 时回退**当前图**（`Q_strncpy(szDefaultMapName, gpGlobals->mapname, 32)`）。**不会进入下一章**。
5. 官方 finale 链核心是 **`trigger_finale`（点实体，需 studio 模型，如 hamradio.mdl）+ `+USE` 电台**；`Use()` 内先做 `SurvivorsInFinaleScan`：**所有**存活幸存者都在带 `SPAWN_FINALE` 属性的 nav area 内才允许启动，否则只发 `waiting_checkpoint_button_used` 事件并直接 return；启动后走 `TheDirector->OnFinaleStarted()` 才会进入终结波次/坦克/撤离阶段。
6. 官方"全员上车"检测用 **`trigger_multiple` + `entireteam=2`（Survivor 队）+ `OnEntireTeamStartTouch`**，而不是 `OnStartTouch`。`EntireTeamCheck` 要求队伍里**每个**存活且未倒地/非 ghost 的玩家都 `IsTouching`，并且 `m_entireTeamTouching` 是单次自锁（有人离开才会解锁）。
7. 撤离标准输出顺序（见 `rescue_helicopter.vmf` 与 DeadLine2 VMF、VDC Part 2/3）：`trigger_finale.FinaleEscapeStarted` → 载具启程；到点后 `FinaleEscapeVehicleReadyForSurvivors`（`m_escapeState=ESCAPE_VEHICLE_WAITING`，`IsFinaleVehicleReady()` 才为真）；全员上车触发 → `FinaleEscapeForceSurvivorPositions`（**inputdata.pCaller 必须是那个 trigger_multiple**，它用 touching 列表给 `info_survivor_position` 排序）→ 2 秒后 `FinaleEscapeFinished` → Director `OnFinaleEscapeFinished()` → `StartScenarioExit()`（终局结算/credits）。
8. **三条死接线（当前生成器）**：
   - `ReturnBlock`（`func_brush`，Solidity=0、StartDisabled=1）被 `OnTrigger` 发的是 **`SolidityOn`**：现版 FGD 与 `server.dll` 字符串均**不存在**该输入（旧源 `CFuncBrush` 输入只有 `Toggle`/`Enable`/`Disable`），因此它现在不会生效。正确做法是发 `Enable`（配 Solidity=0）或改 `Solidity=2` 后 `Enable`。
   - `ReturnNav`（`func_nav_blocker`）配置了 `StartDisabled=1` 和输入 `Enable`：现版 FGD `NavBlocker` 基类只有 `input BlockNav(string)` / `input UnblockNav(void)`，**没有 StartDisabled 键也没有 Enable 输入**；且旧源 `CFuncNavBlocker::Spawn` 不会自动 `BlockNav()`（与 VDC "In [L4D] doesn't block nav areas automatically on spawn" 一致）。所以它现在也是惰性的；正确做法是触发时发 `BlockNav`（可带空串或队伍参数），需要时发 `UnblockNav`。
   - `MapDirector`：生成器只创建了 `info_director` 且 `targetname: "director"`（`coord2map.mjs:8506`），全仓库不存在 `MapDirector`，所以 `SurvivorPosForce`/`SurvivorPosRelease` 两个 relay 输出当前**落空**。**不要直接改名**：一旦命中，`ForceSurvivorPositions` 会把全部幸存者 `Teleport` 到 `info_survivor_position`、`EnableControl(false)`、父到位置实体、隐藏 HUD（`terrorplayer.cpp:18345-18387`），0.01s 后再 `Release` 传回位置；对走图/测试是破坏性的（R674 实测 1 BOT 39.9s 已是前车之鉴）。
9. **R675 修复的遗漏面**：`coord2map.mjs:535-544` 只对 `!metro && !island && !farm && !maze` 四条件成立的主题清了 `finaleChance`；而主构建 `build_type_campaign.ps1:1219-1221` 已经对所有 `Next≠''` 的检查点关统一追加 `--next-map ... --finale-chance 0`（`build_campaign.ps1:255/267/280` 也显式传 0），所以**主线已缓解**。风险在**直接调用 `coord2map.mjs`（不传 `--finale-chance 0`）的 metro/island/wheat/maze c1/c2**：默认 `finaleChance=0.18`（`coord2map.mjs:290`）仍可能抽中 `isFinale`，此时 `finale_end_trigger`（7761-7785）与 finale 链（8099-8321）会**同时生成**——进终点屋会 `changelevel nextMap`，同时踏入 `FinaleTrigger` 又会 `TruckCheck.OnStartTouch → FinaleRelay2 → FinaleEnd(game_end)` 造成提前 `Going to intermission`。建议把 `isFinale` 的判定改成必须 `!_hasNextMap`（或把 535-544 的规则推广到全部主题），并统一 `_hasNextMap` 的 trim/大小写判断口径（7777 目前不 trim、区分大小写）。
10. **c3 终局现状**：city c3 走 `finaleRescue=true` 分支，生成的是 `trigger_multiple FinaleTrigger`（8180-8188，`OnTrigger`）+ `FinaleRelay` + `TruckCheck`（8282-8286，`StartDisabled=1` + **`OnStartTouch`**）+ `FinaleRelay2`（8302 `EndGame`）+ `FinaleEnd(game_end)`（8317）。问题：① 不是真 `trigger_finale`，Director 不知道这是 finale（无终结波次/坦克/credits/`finale_win`）；② `OnTrigger`/`OnStartTouch` 都是**首名幸存者**触发，没有 `entireteam` 门控；③ `TruckCheck` 在 `FinaleRelay` 里即刻被 Enable，而它围在载具起点 `(tx,ty)`，离电台仅 360u，首位幸存者走过去就 `game_end`。最小修法（不换 `trigger_finale`）：`FinaleTrigger` 与 `TruckCheck` 都改 `entireteam: "2"` 并用 `OnEntireTeamStartTouch`，且 `TruckCheck` 启用前应确认最后波次结束/载具到位（如由 `path_track` 末节点 `OnPass` 或 `FinaleEscapeStarted` 触发，而非一按电台就开）；彻底修法见 §2。

---

## 1. 战役 checkpoint 换关机制（信心 9/10）

### 1.1 四类"换关/结束"手段对比

| 手段 | 实现来源 | 战役模式真实行为 | 适用场景 |
|---|---|---|---|
| `info_changelevel` / `trigger_changelevel` | 旧源 `changelevel.cpp`：`LINK_ENTITY_TO_CLASS(trigger_changelevel, InfoChangelevel)`、`LINK_ENTITY_TO_CLASS(info_changelevel, InfoChangelevel)`；`triggers.cpp` 里 HL2 的 `CChangeLevel` 注册被注释 | 官方战役检查点换关：`CheckChangeLevel` 门控（见 1.2）→ `StartChangeLevel` → `OnBeginTransition(true)` + `g_pGameRules->OnBeginChangeLevel(map)` 保存幸存者数据 → 约 8s → `DirectorChangelevel` → `engine->ChangeLevel`。玩家客户端自动随转场（客户端 re-connect 后 `RestoreTransitionedEntities`） | 正常 c1→c2→c3 检查点关 |
| `point_servercommand` 的 `Command` 输入 `changelevel <map>` | 旧源 `client.cpp:655-700`：`CPointServerCommand::InputCommand` 把字符串塞进服务器命令缓冲，由引擎执行 `changelevel` | 引擎 `Host_Changelevel` 直接换图，**不走** Director 转场逻辑：新图 `m_wasTransitioned=false` → 不算转场暂停、幸存者从默认状态生成（不回放 `g_SavedPlayers`）、分数清零、`m_originalMapName` 重置 | 社区图/非战役、或接受状态丢失的快捷换关 |
| `game_end` 的 `EndGame` 输入 | `maprules.cpp` `CGameEnd::InputGameEnd` → `EndMultiplayerGame()`（`multiplay_gamerules.h:210` 内联 `GoToIntermission()`）→ `CCSGameRules::GoToIntermission`（`cs_gamerules.cpp:2342-2361`，打印 `Going to intermission...`）→ `mp_chattime`（默认 10，`multiplay_gamerules.cpp:46-52`）后 `CheckGameOver`（2105-2119）→ `ChangeLevel()`（1156-1173：`nextlevel` → mapcycle → 默认当前图） | 仅用于**终局结算**（最后一关或单图）；对检查点关使用会让战役提前进 intermission 并重载当前图 | 仅最后一张图 / 单图结束 |
| `game_end` 之外的 `changelevel credits` | credits 地图（`c?m?_credits`）只是放在 campaign 文件里的特殊地图名；引擎换到 credits 需要 mission 文件定义章节 | `changelevel credits` 仍走引擎直换（同第 2 行问题）；若 mission 文件无 credits 地图会加载失败/回退 | 官方地图在终局胜利用 `trigger_finale`→`FinaleEscapeFinished`→`OnFinaleEscapeFinished`→`StartScenarioExit()`，由引擎按 campaign/mission 自动进 credits 或结算，**地图里不写 credits 的 changelevel** |

### 1.2 `InfoChangelevel::CheckChangeLevel()` 关键门控（旧源 `changelevel.cpp`）

- 需要一个存活幸存者在触发体里、且他的 `GetLastKnownArea()` 有 `SPAWN_CHECKPOINT`；`m_isSurvivorOutside` 追踪"是否有幸存者离开"，**任一**存活幸存者不在里面就整体不换关。
- 触发体内不能有丧尸（同样以 touching + `SPAWN_CHECKPOINT` 判断）。
- `TheTerrorNavMesh()->GetCheckpoint(WorldSpaceCenter())` 必须找得到 checkpoint；`checkpoint->AreAllDoorsClosed()` 必须为真（门是 `prop_door_rotating_checkpoint`，见 `l4d_deadline01.vmf`/`tutorial05_complete.vmf` 实例）。
- `TheDirector->GetChallengeMode()->IsTransitionAllowed()` 与 `TheDirector->SurvivorsCanLevelChange()` 也要为真。
- 满足后 `StartChangeLevel` → `TheDirector->OnBeginTransition(true)`（`director.cpp:801-832`）→ `g_pGameRules->OnBeginChangeLevel(m_mapName)`（`playerchangelevel.cpp:1736-1761`，逐玩家 `CTerrorPlayer::OnBeginChangeLevel` 1199-1239 存 `PlayerSaveData` 并 `SetString("targetMap", nextMapName)`、`AddFlag(FL_FROZEN)`；`g_SavedPlayers.AddToTail`）→ 0.5s+`changelevel_pause_interval`(8s) → `DirectorChangelevel`（`director.cpp:4346-4360` 调 `FinishScenarioExit`/`OnBeginChangeLevel`...）→ `engine->ChangeLevel`。
- 下一张图 `OnMapLoaded`（`director.cpp:5860-5935`）：`m_wasTransitioned = m_isTransitioning`；若为 true 则 `m_isTransitionPause = true`，等待玩家重新连接后 `RestoreTransitionedEntities`（`director.cpp:2223`）恢复 BOT 与保存物品。

### 1.3 对本项目 c1/c2 的直接含义

- 现在 c1/c2 的 `finale_end_trigger` 走的是 `point_servercommand changelevel nextMap`（`coord2map.mjs:7777-7783`）。它能换图，但**不是** L4D2 官方衔接：幸存者血量、背包、BOT 状态不会带到 c2/c3，战役分数/会话起点也会重置。
- 要升级到官方衔接，生成器需要在终点安全屋补：`info_changelevel`（`map`=nextMap、`landmark`=c1 的 `info_landmark` 名，c2 侧放同名 `info_landmark`）、`prop_door_rotating_checkpoint` 门、以及**终点周围 nav 区域的 CHECKPOINT 属性**。最后一项是硬门槛：`nav_generate` 自动生成的 nav 默认不会带 `SPAWN_CHECKPOINT`，需要确认生成/编译管线能写入该属性（可参考 `tutorial05_complete.vmf` 与 `l4d_deadline01.vmf` 的官方式布局，两者 VMF 可作模板）。在没打通 nav CHECKPOINT 前，保留 `changelevel` 是可接受的**过渡方案**，但报告里要写明"非官方转场、状态不继承"。
- 若暂不升级，至少要把 `finale_end_trigger` 的 `OnStartTouch` 改为 `entireteam: "2"` + `OnEntireTeamStartTouch`（避免单人抢跑换图），并把触发体缩小到安全屋门内。

---

## 2. `trigger_finale` / finale 实体链官方做法（信心 9/10）

### 2.1 `trigger_finale` 实体本身（旧源 `finaletrigger.cpp` / `.h`，现版 FGD L617-696）

- `CFinaleTrigger` 是 `CBreakableProp` 子类（点实体、需要 studio 模型，FGD `studioprop()`；**不能做成笔刷**——2019 年生成器注释里已记录崩溃 `Setting CBaseAnimating to non-studio model *4`）。
- 键值：`FirstUseDelay`、`UseDelay`、`startdisabled`、`type`（0 标准/1 自定义/2 gauntlet/...）、`scriptfile`、`VersusTravelCompletion`、`IsSacrificeFinale`。
- 输入（`finaletrigger.cpp:51-66`）：`FinaleEscapeStarted`、`FinaleEscapeVehicleReadyForSurvivors`、`FinaleEscapeForceSurvivorPositions`、`FinaleEscapeFinished`、`FinalePause`、`FinaleWon`、`FinaleLost`、`ForceFinaleStart`、`Enable`、`Disable`、`ForceTankSpawn`、`GauntletStopPanic`、`AdvanceFinaleState`、`Sacrifice*`。
- 输出：`FinaleStart`、`FirstUseStart`、`UseStart`、`FinaleEscapeStarted`、`EscapeVehicleLeaving`、`FinaleWon/Lost/Pause`。
- **启动门控（避免首名幸存者触发）**：`Use()` 252-318 行，激活者必须是 `TEAM_SURVIVOR` 玩家、`IsFinale()` 未开始，然后 `SurvivorsInFinaleScan(false)`（`terrorfunctorutils.h:1162`，要求每个存活幸存者的 `GetLastKnownArea()->HasSpawnAttributes(SPAWN_FINALE)`），不满足就只发 `waiting_checkpoint_button_used` 事件并 `return`；`ForceFinaleStart`（215-234）同样先查 `TheDirector->AreAllSurvivorsInFinaleArea()`。
- **所以官方门控靠两层**：① 玩家用 `+USE` 按电台（不是走进触发体）；② 全员必须在 nav `FINALE` 区。生成器当前是 `trigger_multiple` + `OnTrigger`，两层都没有。

### 2.2 标准链（DeadLine2 `l4d_deadline02_coop.vmf` 与 `rescue_helicopter.vmf` 实例、VDC Part 2/3）

1. `trigger_finale`（radio）输出 `FinaleStart`（→ 音乐/门/路障等）；Director 已在 `StartFinale` 内调 `OnFinaleStarted()`（`director.cpp:5109-5114` → `director_scriptedevents.cpp:1670-1765`，开始波次）。
2. 波次清完 Director 调 `OnFinalePause`（`director.cpp:5402-5421`），地图收到 `FinalePause` 输出后继续下一波/放行撤离。
3. 最后一波结束，地图向 `trigger_finale` 发 `FinaleEscapeStarted` → `OnFinaleEscapeStarted`（`finaletrigger.h:129-136`，`m_escapeStarted=true`，转发输出）→ 载具 `path_track`/`func_tracktrain` 出发。
4. 载具到位，地图发 `FinaleEscapeVehicleReadyForSurvivors`（`finaletrigger.h:138-151`）→ `m_escapeState=ESCAPE_VEHICLE_WAITING`、幸存者说台词、BOT 收到 `OnFinaleEscapeVehicleReady()`；此后 `IsFinaleVehicleReady()`（`director.cpp:5163-5166`）为真，`prop_door_rotating_checkpoint` 解锁。
5. 载具上的触发体（官方用 `trigger_multiple`，**`entireteam=2` + `OnEntireTeamStartTouch`**）→ 继电器/脚本：
   - 少量延迟后 `trigger_finale,FinaleEscapeFinished`（或先 `FinaleEscapeForceSurvivorPositions` 再 `FinaleEscapeFinished`）。`FinaleEscapeForceSurvivorPositions` 内部 `inputdata.pCaller` **取触发它的 `trigger_multiple` 的 touching 列表**（`finaletrigger.h:154-192`），再 `Director->OnFinaleEscapeForceSurvivorPositions(survivors)`：`m_escapeState=ESCAPE_VEHICLE_LEAVING`、`finale_vehicle_leaving`、`TerrorGameRules()->OnFinaleEscape(survivors)`、`OnForceSurvivorPositions(survivors)`（把幸存者按 `info_survivor_position` 的 `Order` 排序摆好、锁位）。
   - `FinaleEscapeFinished` → `OnFinaleEscapeFinished`（`director.cpp:5362-5399`）：`m_escapeState=ESCAPE_VEHICLE_ESCAPED`、给 `trigger_finale` 回发 `FinaleWon`、`finale_win` 事件、`MissionWon`、`StartScenarioExit()`（结算/credits）。
6. `trigger_finale` 自己收到 `FinaleWon` 后只转发输出（`finaletrigger.h:205-208`），地图可接 `FinaleWon` 做字幕/淡出/摄像头。`info_survivor_position` 键：`Order`（1-4）与 `SurvivorName`（现版 FGD L594-597）。

### 2.3 "避免首名幸存者触发即结束"的三条官方式防线

1. 启动：`+USE` + `SurvivorsInFinaleScan(SPAWN_FINALE)`；
2. 上车：`trigger_multiple` `entireteam=2` + `OnEntireTeamStartTouch`（`triggers.cpp:1072-1114` `EntireTeamCheck`：每个存活、未倒地、非 ghost 的队员都必须 touching；`1126-1136` 一次性锁存；`TeamTouchThink` 1212-1237 每 1s 复检并支持 `OnEntireTeamEndTouch`）；
3. 收尾：`FinaleEscapeFinished` 由“全员上车”触发链发出，且 `FinaleEscapeForceSurvivorPositions` 必须由触发体作为 caller 才能正确统计人数（`finaletrigger.h:159-174`）。

---

## 3. `func_brush` / `func_nav_blocker` / `info_director` 真实输入名与副作用（信心 9/10）

### 3.1 `func_brush`
- 现版 `base.fgd`/`left4dead2.fgd` L1147：键 `Solidity`（2=始终实心，0=Toggle）；基类 `EnableDisable` 给了 `Enable`/`Disable`/`Toggle`（`base.fgd:113-114` 等）。**没有 `SolidityOn`**。
- 旧源 `modelentities.cpp` `CFuncBrush::Spawn`（36-215）：`m_iDisabled` 时 `TurnOff()`；`TurnOff()` 时若 `Solidity != ALWAYS` 加 `FSOLID_NOT_SOLID`，并加 `EF_NODRAW`；`InputTurnOn`（=`Enable`）只 `RemoveSolidFlags(FSOLID_NOT_SOLID)` → **对 Solidity=0 的 brush，`Enable` 就会变实心**；`InputToggle` 在 IsOn 时 TurnOff、否则 TurnOn。
- 现版 `server.dll` 字符串检索：`SolidityOn` **未命中**（`BlockNav`/`UnblockNav`/`ForceSurvivorPositions` 等均命中）。
- 结论：`ReturnBlock` 现在 `SolidityOn` 是无效输入 → 封路从未生效；最小修正：`OnTrigger → ReturnBlock,Enable`（保留 solidity=0、StartDisabled=1），或把 Solidity 改 2 再 Enable。注意：这块 brush 目前 AABB 是 `ex±704, ey±704, ez..ez+160`，一旦生效会把电台/终点屋周围 1408×1408 全部填成实心——**在确认不会卡住撤离路径/幸存者之前不要让它生效**。

### 3.2 `func_nav_blocker`
- 现版 FGD L304：`@SolidClass base(Targetname, NavBlocker) = func_nav_blocker`；`NavBlocker` 基类只有 `input BlockNav(string)`（"Starts blocking nav areas."）与 `input UnblockNav(void)`（现版 FGD L287-288）。**没有 `StartDisabled` 键，也没有 `Enable` 输入**。
- 旧源 `nav_entities.cpp` `CFuncNavBlocker`：`Spawn()` 不调用 `BlockNav`（不会自动阻塞，与 VDC 注释一致），只有 `InputBlockNav/InputUnblockNav`；`teamToBlock=-1` 全队、`affectsFlow` 影响 flow。
- 结论：`ReturnNav` 的 `StartDisabled`/`Enable` 均无效；正确用法是触发时发 `BlockNav`（空参数或队伍参数，依现版 string 签名），需要解除时发 `UnblockNav`。注意 `BlockNav` 只影响导航（BOT 寻路），不阻碍真人/物理碰撞；要物理阻挡需配合 `func_brush` 或 `func_wall`。

### 3.3 `info_director`
- 现版 FGD L432-440：`info_director` 有 `ForceSurvivorPositions(void)`（"Make each survivor stand at an info_survivor_position."）与 `ReleaseSurvivorPositions(void)`。
- 旧源 `director.cpp:8229-8241` → `OnForceSurvivorPositions`（5218-5298）：收集所有 `info_survivor_position`，按 `SurvivorName` 强制匹配、其余按 `Order` 排序分配；对每个幸存者调 `SetPlayerPositionEntity`（`terrorplayer.cpp:18345-18387`）：
  - `Teleport` 到位置实体原点/朝向；`EnableControl(false)`；`SetParent(entity)`；隐藏 HUD（`INTRO_HIDEHUD_BITS`）；按位置实体 `ShouldHideWeapons` 隐藏武器；
  - 在该状态下：`CTerrorPlayer` 处于 `m_positionEntity` 控制，不能被移动、受伤会被过滤（`terrorplayer.cpp:9710-9730` 一带 `GetPlayerPositionEntity()` 非空直接 return 0）；`CSurvivorBot::PhysicsSimulate` 会停 AI（`survivorbot.cpp` 内 `GetPlayerPositionEntity()!=NULL` return）。
- `ReleaseSurvivorPositions` → `SetPlayerPositionEntity(NULL)`：`EnableControl(true)`、传回位置实体原点/朝向、恢复 HUD/武器显示。
- **副作用结论**：这是一个"传送+锁位+隐藏 HUD+免伤"的过场用输入，**不适合**在普通行进/测试中触发；当前生成器把它挂在 `OnTrigger` 上只是靠 `MapDirector` 名不存在而恰好没生效，**不要**把 `targetname` 改成 `director`。

---

## 4. 对 c1/c2 修复方案的遗漏核查（信心 8/10）

1. **R675 改动本身（`coord2map.mjs:527-544`）**：只对 `!metro && !island && !farm && !maze` 生效。city/highrise 有 `nextMap`（且非 credits）→ `finaleRescue=false; finaleChance=0`；无 nextMap/credits → `finaleRescue=true`。逻辑正确，但范围只覆盖 city。
2. **构建入口现状**：`build_type_campaign.ps1:1219-1221` 对所有 `Next<>''` 的关已统一补 `--next-map + --finale-chance 0`；`build_campaign.ps1:255/267/280` 也给 c1/c2 传 `--finale-chance 0`、c3 传 `--finale-rescue`。**主线脚本已不受随机 `finaleChance` 影响。**
3. **仍存在的破口**：
   - 直接运行 `node coord2map.mjs ...`（或未传 `--finale-chance 0` 的巡航/试玩脚本）生成 metro/island/wheat/maze 的 c1/c2：`finaleChance` 默认 0.18（`coord2map.mjs:290`），`isFinale`（8098）可能为 true。此时 `finale_end_trigger` 与 finale 链**同时存在**：`FinaleTrigger → FinaleRelay → TruckCheck`（被立刻 Enable，`OnStartTouch` 单人）→ `FinaleRelay2 → FinaleEnd EndGame`，与终点屋 `changelevel nextMap` 冲突 → 提前 `Going to intermission`。
   - 建议统一：把 8098 的 `isFinale` 改成 `const isFinale = !_hasNextMap && (opt.finaleRescue === true || ...)`（或把 535-544 的 `_cityHasNextMap` 规则去掉主题限制推广到全部主题）；同时把 7777 的 `_hasNextMap` 与 535 的 `_cityHasNextMap` 合并为一个 trim + 忽略大小写 + 排除 `credits` 的判断。
   - `finale_end_trigger` 的 `changelevel` 仍是非官方转场（§1.3），若接受则在报告/文档中明确"状态不继承"。
   - c3 生成 `game_end` 是终点结算降级方案，无 credits；若以后要真 credits/结算音画，需要真 `trigger_finale` 链或 `env_outro_stats` + `finale_vehice_...` 输出组合。

---

## 5. city c3 终局与死接线后续清理建议（按优先级）

| 优先级 | 项目 | 现状（证据） | 建议 | 风险/信心 |
|---|---|---|---|---|
| P0 | `ReturnBlock` 输入 | `SolidityOn`（coord2map 8218），FGD/DLL 无此输入 → 未生效 | 想启用就改 `Enable`（保 solidity=0,StartDisabled=1）或 `Toggle`；**但先缩小 AABB**（现 ±704 会封死整个终点区）或只保留为文档说明 | 启用前务必实测；信心 9 |
| P0 | `ReturnNav` 键/输入 | `StartDisabled=1` + `Enable`（8295,8219）均不在 L4D2 NavBlocker | 去掉 StartDisabled；触发时发 `BlockNav`（可传 `"2"` 或空串，按现版 string 签名）；解除用 `UnblockNav`；注意它只挡 BOT 导航，不挡玩家物理碰撞 | 信心 8（现版 BlockNav string 参数语义 VDC 未写清） |
| P0 | `MapDirector` 输出 | `info_director` 的 targetname 是 `director`（8506），`MapDirector` 全仓不存在 → 输出落空 | **删除**两行 `SurvivorPosForce/SurvivorPosRelease` 输出（或改名会触发全员传送/锁位/HUD 隐藏，见 §3.3） | 信心 9 |
| P1 | `TruckCheck` 单人触发 | `OnStartTouch`（8285），且 `FinaleRelay` 一按电台就 `Enable`（8216） | 改 `entireteam: "2"` + `OnEntireTeamStartTouch`；启用时机改为"最后一波结束/载具到位"（`FinalePause` 或末段 `path_track.OnPass`）而非电台触发瞬间 | 信心 9 |
| P1 | `FinaleTrigger` 非真 finale | `trigger_multiple` + `OnTrigger`（8180-8188），首名幸存者踩进 ±96u 即触发 | 最小修：加 `entireteam: "2"` + `OnEntireTeamStartTouch`（至少避免单人触发 + 避免经过即触发，最好改 `+USE` 无线电台风格）；彻底修：改用真 `trigger_finale` 点实体（studio 模型 `models/props/terror/hamradio.mdl`）+ `FinaleStart`/`FinaleEscapeStarted`/`FinaleEscapeVehicleReadyForSurvivors`/`FinaleEscapeForceSurvivorPositions`/`FinaleEscapeFinished` 标准链，方能获得波次/坦克/credits | 彻底修需补 nav `SPAWN_FINALE` 区（否则 `SurvivorsInFinaleScan` 永远 false，电台按了没反应）；信心 8 |
| P1 | c3 `game_end` 结算 | `FinaleRelay2 → FinaleEnd.EndGame`（8302,8317） | 若保持当前轻量方案可接受：`EndGame → GoToIntermission → 10s(mp_chattime) → ChangeLevel → 无 nextlevel 时重载当前图`。注意日志会出现 `Going to intermission...`，并且 10 秒后可能重开本图（c3 无 nextlevel 时）；若希望停在结算页需评估 `mp_chattime`/是否接受重载 | 信心 9 |
| P2 | 检查点换关升级 | `finale_end_trigger → point_servercommand changelevel`（7777-7783） | 后续按 §1.3 升级为 `info_changelevel + info_landmark + prop_door_rotating_checkpoint + nav SPAWN_CHECKPOINT`；同时把 `OnStartTouch` 改 `entireteam=2/OnEntireTeamStartTouch` | 需地图/VMF 与 nav 管线配合；信心 8 |
| P2 | `game_end`/`point_servercommand` 实体冗余 | 无 nextMap 时仍创建 `point_servercommand finale_endcmd`（7764） | 无害；可留 | 信心 9 |

### 5.1 仍然不确定 / 需要游戏内实测的点（低于 7 分的明确标注）

- **`info_changelevel` 在当前自动 nav 管线中能否生效（5/10）**：门控要求 `TheTerrorNavMesh()->GetCheckpoint()` 非空且门全关；`nav_generate` 产生的 nav 默认不带 `SPAWN_CHECKPOINT`，需实测 `nav_edit`/`mark CHECKPOINT` 或确认是否有工具可写该 spawn attribute。未实测前不要替换现有 `changelevel`。
- **`point_servercommand changelevel` 在本地 listen 单机下玩家是否原样留在新图、战役 HUD 是否正确（7/10）**：旧源证明它绕开 `OnBeginTransition/OnBeginChangeLevel`（状态不继承），但引擎层 `Host_Changelevel` 是否把已连接客户端自动带过去，源码/文档未能给出确定结论；R674 之前未见 c1→c2 换图成功的实测日志，建议本轮修完后在游戏内跑一次确认。
- **现版（2022+ 构建）`func_nav_blocker` 的 `BlockNav` string 参数语义（6/10）**：现版 FGD 写的是 `input BlockNav(string)`，旧源是 void 无参；传入 `""` 是否等价旧行为、传 `"2"` 是否表示只挡 Survivor 队，需实测或在游戏里用 `ent_fire ReturnNav BlockNav` 验证。低于 7，标注不确定。
- **现版引擎是否对 `func_brush` 提供 `SolidityOn` 兼容别名（3/10，倾向于没有）**：现版 FGD 与 `server.dll` 字符串均无此名；若引擎有兼容层未见任何证据，按不存在处理。

---

## 6. 关键证据索引（详细 URL/路径见 `sources_r675.json`）

| 主题 | 本地证据（文件:行） | 公开文档 |
|---|---|---|
| trigger_changelevel/info_changelevel 为同类 InfoChangelevel | `l4d2_src-main/game/server/terror/changelevel.cpp`（`LINK_ENTITY_TO_CLASS` 两处注册、`CheckChangeLevel`/`StartChangeLevel`）；`game/server/triggers.cpp`（HL2 `CChangeLevel` 注册被注释） | VDC Trigger_changelevel / Info_changelevel |
| 战役转场状态保存 | `playerchangelevel.cpp:1199-1239, 1702-1761`；`director.cpp:801-832, 2185-2236, 4243-4291, 4346-4360, +860-5935` | VDC Info_changelevel / Level_Transitions |
| game_end 行为 | `maprules.cpp` `CGameEnd::InputGameEnd`；`multiplay_gamerules.cpp:46-52, 1030-1055, 1156-1173`；`multiplay_gamerules.h:210`；`cs_gamerules.cpp:2105-2119, 2342-2361` | VDC Game_end |
| point_servercommand | `client.cpp:655-700`；引擎 `host_cmd.cpp`（Host_Changelevel_f） | VDC Point_servercommand |
| trigger_finale 类/输入/门控 | `finaletrigger.cpp:47-84, 112-159, 252-354`；`finaletrigger.h:129-234`；`terrorfunctorutils.h:1162`（SurvivorsInFinaleScan） | VDC Trigger_finale / L4D Finale Events Part 1-3 |
| finale 状态机/收尾 | `director.cpp:5109-5114, 5170-5207, 5218-5298, 5326-5399`；`director_scriptedevents.cpp:1670-1765` | VDC L4D Finale Events Part 1-3 |
| entireteam 语义 | `triggers.cpp:934-948, 1008-1024, 1072-1114, 1120-1137, 1212-1237` | VDC Trigger_multiple |
| func_brush 输入/逻辑 | `modelentities.cpp:36-215`；现版 `left4dead2.fgd:1147`、`base.fgd:113-114`；`server.dll` 无 `SolidityOn` | VDC Func_brush |
| func_nav_blocker | `nav_entities.cpp`（`CFuncNavBlocker` 仅 BlockNav/UnblockNav，Spawn 不自动阻塞）；现版 `left4dead2.fgd:287-288, 304-306` | VDC Func_nav_blocker |
| info_director ForceSurvivorPositions | `director.cpp:8229-8241, 5218-5298`；`terrorplayer.cpp:18345-18387, 9710-9730`；现版 `left4dead2.fgd:432-440` | VDC Info_director |
| 官方 VMF 样例 | `rescue_helicopter.vmf`（trigger_finale + trigger_multiple entireteam=2 + OnEntireTeamStartTouch + SurvivorInChopper() 脚本）；`l4d_deadline02_coop.vmf`（官方 DeadLine2 终局）；`l4d_deadline01.vmf`（info_changelevel/info_landmark/func_nav_blocker/checkpoint 门）；`tutorial05_complete.vmf`（info_changelevel + info_survivor_position） | — |

---

## 7. 信心评分汇总

| 编号 | 结论 | 信心 |
|---|---|---|
| C1 | `trigger_changelevel`/`info_changelevel` 在 L4D2 = `InfoChangelevel`，非 HL2 touch 换图 | 9/10 |
| C2 | 官方检查点换关门控含 CHECKPOINT nav、全幸存者、无丧尸、门关闭、保存状态恢复 | 9/10 |
| C3 | `point_servercommand changelevel` 绕开战役转场，状态不继承 | 8/10 |
| C4 | `game_end` → intermission → 10s → nextlevel/mapcycle/当前图，不自动进下一章 | 9/10 |
| C5 | `trigger_finale` 需 studio 模型、`+USE`、全员 `SPAWN_FINALE` nav 区门控；官方上车用 `entireteam=2` + `OnEntireTeamStartTouch` | 9/10 |
| C6 | `func_brush` 无 `SolidityOn`，应 `Enable`（或 `Toggle`）；`func_nav_blocker` 无 `StartDisabled`/`Enable`，应 `BlockNav`/`UnblockNav`；`MappDirector` 不存在，`ForceSurvivorPositions` 会传送+锁位+HUD隐藏 | 9/10 |
| C7 | R675 修复对 city/highrise 正确；对 metro/island/wheat/maze 仅在未传 `--finale-chance 0` 的直调场景有漏（主线构建脚本已传 0） | 8/10 |
| C8 | c3 当前 `trigger_multiple` + `OnStartTouch` + `game_end` 会让首名幸存者触发提前结算；最小修法为 entireteam=2 + OnEntireTeamStartTouch + 延后启用 | 9/10 |
| C9 | 现版 `BlockNav(string)` 参数语义、`info_changelevel` 在自动 nav 下是否可用、listen 服 `changelevel` 客户端去留 | 5-7/10（低于 7，明确标注不确定） |

---

## 8. 可复算检查脚本

- `vmf_entity_dump.py`：解析 VMF 实体（支持 L4D2 的 0x1b 连接分隔符），`python vmf_entity_dump.py <vmf> <正则>` 输出实体键值与连接。
- `r675_verify_vmf.py`：对生成 VMF 做静态核查：`trigger_finale` 是否有 studio 模型、`FinaleTrigger`/`TruckCheck` 是否 entireteam=2 + OnEntireTeamStartTouch、是否出现 `SolidityOn`/不存在的 `MapDirector` 目标、`ReturnNav` 是否用了 `BlockNav`、`finale_end_trigger` 的调用是 `changelevel` 还是 `EndGame`、是否同时存在 `finale_end_trigger` 与 finale 链。

用法见两脚本文件头注释；均只读 VMF，不改文件。