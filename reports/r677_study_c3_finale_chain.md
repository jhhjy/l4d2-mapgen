# R677 学习报告：c3 终局官方 finale 链核实、本地 VMF 现状审计与两套改法设计

- 轮次：R677（只读学习线）
- 日期：2026-12-29（UTC+8）
- 性质：**只读学习**。未启动游戏、未编译、未改 `D:\L4D2_Work\repo`、未进入/修改 `D:\L4D2_Work\_r677_work`；本轮只写 `D:\L4D2_Work\_r677_study\`。
- 本轮产出：
  - 本报告 `R677_学习报告_c3终局官方finale链与死接线设计.md`
  - 来源清单 `sources_r677.json`
  - 在线核实原始笔记 `_vdc_research_notes.md`（VDC 21 页 + 社区旁证）
  - 本地 VMF 审计脚本 `audit_r677_vmf_finale.py`、审计结果 `vmf_finale_audit_r677.json`
  - 官方 VMF 转储脚本 `dump_official_finale_vmf.py`、结果 `official_finale_vmf_dump.txt`
- 重要背景：在只读检查 `D:\L4D2_Work\repo` 时发现 `tool/coord2map.mjs` 有一份**未提交的 R677 草稿改动**（mtime 2026-12-29 13:30:35，SHA256 `95BADAE9…03C2`，`git diff --stat` = +149 / −29 行，分支位于 L8343–L8478），已把非海岛救援关改成官方 `trigger_finale` 链。它不是本学习线写的；本报告把它当作「已提出的完整升级实现」一并核对，并列出必须补齐的缺口（见 §3）。现存本地 VMF 快照仍是 R675/R676 的旧链（见 §2）。

---

## 0. 核心结论（≤5 条，均带信心评分）

1. **官方链闭环 = 点实体 `trigger_finale`（带 studio 模型，+USE）→ Director 自动发 `FinaleEscapeStarted` 输出 → 载具进场 → 末路径点 `OnPass` 发 `FinaleEscapeVehicleReadyForSurvivors` 并启用登车 `trigger_multiple(entireteam=2)` → `OnEntireTeamStartTouch` 发 `FinaleEscapeForceSurvivorPositions` → 延时发 `FinaleEscapeFinished` → Director 置 `ESCAPE_VEHICLE_ESCAPED`、回发 `FinaleWon`、发 `finale_win`、`MissionWon`。** `trigger_finale` 必须有 studio 模型，不可做成笔刷；`FinaleEscapeStarted/FinalePause/FinaleWon/FinaleLost` 在源码中同时是输入和输出（输入=强制触发同名输出）。信心 9/10（VDC Trigger_finale / Finale Events Part 1-2 / L4D Mapping Notes + 本地源码 `finaletrigger.cpp:47-85`、`finaletrigger.h:129-213`、`director_scriptedevents.cpp:1274-1296` 互证）。
2. **coop 战役在 `OnFinaleEscapeFinished` 后不会自动 `StartScenarioExit()`**：`director.cpp:5394` 的条件在合作模式为假（`ShouldShowCredits()` 默认 `true`，`director.h:1044`；`ShouldShowCreditsNonVirtual()` 非对抗返回 `true`，`director_versus.cpp:374-382`），必须由地图先发 `env_outtro_stats.RollStatsCrawl`（`envmessage.cpp:382-397`）把 `m_bPlayingOuttroStats` 置真；客户端滚动结束发 `outtro_stats_done`（`statscrawl.cpp:1052-1056`）→ 服务端命令（`director.cpp:4200-4213`）→ `StartScenarioExit()` → 2 秒计时（`director.cpp:3128-3134`）→ `ExitScenario()`（`director.cpp:2764-2774`）→ `DisconnectToLobby`。**完整 `trigger_finale` 升级必须补 `env_outtro_stats` + `RollStatsCrawl`（且在 `FinaleEscapeFinished` 之后），否则胜利后永远不退出/不回大厅。** 信心 8/10（本地第三方源码快照可复核，尚未实机验证；这条修正了 `_vdc_research_notes.md` §0/§2.4 把 `StartScenarioExit` 写成无条件结果的简化说法）。
3. **本地现存 VMF（R675/R676 快照）的 c3 是「旧 trigger_multiple 链 + 三条死接线/假输入」**：`D:\L4D2_Work\_r675_work\vmftest_city_final\city_c3.vmf` 与 `…\vmftest_highrise_final\highrise_c3.vmf` **SHA256 完全相同**（`AFDC4C91…533`）；`city_c1/c2` 默认模式没有 finale 链，只有检查点终点 `finale_end_trigger`/`finale_game_end`/`finale_endcmd`。c3 关键问题：`FinaleTrigger` 是无 `entireteam` 的 brush `trigger_multiple`；`FinaleRelay` 一触发就 `Enable TruckCheck + Start TruckEngine`；`TruckPath06.OnPass → FinaleRelay2 → FinaleEnd.EndGame`（5×158.4u÷300u/s≈**2.64 秒后无人上车也会自动结束**）；`SurvivorPosForce/SurvivorPosRelease → MapDirector` 是全图唯二悬空输出（`MapDirector` 不存在，`info_director director` 的 `ForceSurvivorPositions` 存在但不可盲接）；`ReturnBlock`（1408×1408×160 盒，`SolidityOn` 非 FGD 输入）与 `ReturnNav`（`func_nav_blocker`，`StartDisabled=1`、`Enable` 非有效输入）均为死线且一旦误启用会封死终点区。信心 9/10（VMF 解析 + 审计 JSON + 生成器旧代码/`git diff`）。
4. **当前未提交 R677 草稿的方向正确，但有 3 个阻断缺口必须先补**：(G1) 只加了 `SPAWN_FINALE(0x40)`，**缺 `SPAWN_RESCUE_VEHICLE(0x8000)` 导航属性区** → `TerrorNavMesh::GetRescueVehicleArea()` 为空（`terrornav.cpp:3742-3757`），bot 永远进不了载具/不会踏入 `TruckCheck`，而 `TruckCheck` 用 `entireteam=2` 需要所有存活且未倒地幸存者同时触碰（`triggers.cpp:1072-1136`），会卡死；(G2) **缺 `env_outtro_stats` + `RollStatsCrawl`**（见结论 2）；(G3) **开场 4 个 `survivor_start_1..4` 的 `info_survivor_position` 带 `SurvivorName`（coach/rochelle/ellis/nick）**，`CDirector::OnForceSurvivorPositions` 会先按角色名匹配 `forcedPositions`（`director.cpp:5229-5278`），把 4 名幸存者传回**地图起点**而不是卡车位置，必须在发 `FinaleEscapeForceSurvivorPositions` 之前 `Kill survivor_start_1..4`（它们在 15 行外即可见 `coord2map.mjs:5768-5774`）。另 (G4) `ForceSurvivorPositions` 目前经 relay 发（`pCaller=relay`），源码会走 `SurvivorCollector` 回退（包含存活倒地者，失去登车顺序）；建议由 `TruckCheck` 直接输出给 `trigger_finale` 保留 `pCaller=CTriggerMultiple`（`finaletrigger.h:154-182`）。信心 8–9/10（源码 + 现有 VMF；需用新生成 VMF 复核坐标带）。
5. **两套改法边界清楚**：**最小安全改法**=保留 `trigger_multiple + game_end`，只补 `entireteam=2`（改 `OnEntireTeamStartTouch`）、把 `TruckCheck` 改由载具到达后再启用、删掉 `path OnPass→FinaleRelay2` 自动结算、删光 MapDirector/ReturnBlock/ReturnNav 死线，完全不碰 NAV/credits，风险最低（对应旧 R675 实机 PASS 经验，改后需 3 BOT 复测）。**完整 `trigger_finale` 升级**=按 §4.2 的实体/导航/结算清单补齐 G1–G3 + `env_outtro_stats`；官方链不需要改 VScript（`urban_random.nut` 无 finale API 调用，但它开局 25/55/85s 会发 `director PanicEvent`，在官方 finale 关内是否干扰波次未实测，建议 finale 关关闭 horde_boost 或加 `Director.IsFinale()` 保护，信心 6/10 属存疑）。信心 8/10。

---

## 1. 官方 c3 finale 链路核实

### 1.1 `trigger_finale`：点实体 + studio 模型，键值/输入/输出（源码行号证据）

- 实体注册：`game/shared/terror/finaletrigger.cpp:47-48` `LINK_ENTITY_TO_CLASS( finale_trigger, CFinaleTrigger )` / `LINK_ENTITY_TO_CLASS( trigger_finale, CFinaleTrigger )`；类声明 `finaletrigger.h:95` 继承 `CBreakableProp`（CBaseAnimating 体系）。
- 必须有模型：`finaletrigger.cpp:112-134` `Spawn()` 若 `model` 为空会 `Warning("trigger_finale ... missing modelname")` 并删除自己；`SetModel(szModel); SetSolid(SOLID_VPHYSICS); CollisionProp()->UseTriggerBounds(true, 16.0f)`。VDC《Trigger_finale》：“a point entity … Despite the name starting with word trigger_, it's not a trigger brush entity but a button using a studio model.”——所以 2026-11 的 `Setting CBaseAnimating to non-studio model *4` 崩溃原因正是把它做成了 brush；城市/高楼新链用点实体 `models/props/terror/hamradio.mdl` 是正确方向（旧 VMF 里 `prop_dynamic hamradio.mdl` 位于 `4646.41 3009.11 485`，新点实体原定 `_finFloorTop=483`，与旧 `ez+2` 仅差 2u，不悬空）。
- 键值见 `finaletrigger.cpp:50-85` DATADESC：`FirstUseDelay`、`UseDelay`、`startdisabled`、`type`、`scriptfile`、`VersusTravelCompletion`、`IsSacrificeFinale`；默认 `type=0` Standard（VDC：0 Standard / 1 Gauntlet / 2 Custom / 4 Scavenge）。
- 输入：`FinaleEscapeStarted`、`FinaleEscapeVehicleReadyForSurvivors`、`FinaleEscapeForceSurvivorPositions`、`FinaleEscapeFinished`、`FinalePause`、`FinaleWon`、`FinaleLost`、`ForceFinaleStart`、`Enable`、`Disable`、`GauntletStopPanic`、`AdvanceFinaleState`、牺牲结局三个输入（`finaletrigger.cpp:51-66`）。
- 输出：`FinaleEscapeStarted`、`FinaleWon`、`FinaleLost`、`FirstUseStart`、`UseStart`、`FinaleStart`、`FinalePause`、`EscapeVehicleLeaving`（`finaletrigger.cpp:67-74`）。注意 `FinaleEscapeStarted/FinaleWon/FinalePause/FinaleLost` 既是输入名也注册为输出名：Director 发输入 → 处理函数里 `m_OnX.FireOutput(this,this)` 强制触发同名地图输出（如 `finaletrigger.h:129-136`）。
- +USE 启动与 SPAWN_FINALE 门槛：`finaletrigger.cpp:252-296` `Use()`（只接受 TEAM_SURVIVOR，且未开局）→ `SurvivorsInFinaleScan finaleScan(false)` → `ForEachSurvivor(finaleScan)`，只要有一名存活且未倒地的幸存者不在带 `SPAWN_FINALE` 的 NAV 面内，就发 `waiting_checkpoint_button_used` 并 return（`terrorfunctorutils.h:1162-1190`）。注意倒地者被忽略，所以 **终局屋地面 NAV 面必须大面积打 `0x40`**。

### 1.2 Director 自动发 `FinaleEscapeStarted`（不是地图自己发）

`game/server/terror/director_scriptedevents.cpp:1274-1296` `SendInRescueVehicle()`：按类名找 `trigger_finale`（找不到找 `finale_trigger`）→ `trigger->AcceptInput("FinaleEscapeStarted", NULL, NULL, ...)` → 发 `finale_escape_start` 事件 → `StartRunToEscapeVehicle()`。因此官方链地图只需把 `trigger_finale` 的**输出** `FinaleEscapeStarted` 接到自己的 relay 启动载具；标准波次/坦克阶段由 Director 自动跑，不需要地图自己生成尸潮逻辑。

### 1.3 官方 VMF 实测接线（本地官方资源，非猜测）

解析 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\sdk_content\DeadLine2\mapsrc\l4d_deadline02_coop.vmf` 与 `sdk_content\scripting\maps\instance\entitygroups\rescue_helicopter.vmf`（转储见 `official_finale_vmf_dump.txt`）：

| 官方实体 | 关键配置 | 接线 |
|---|---|---|
| `trigger_finale radio` | 点实体，`model models/props/terror/hamradio.mdl`，`type 0` | 输出 `FinaleEscapeStarted → train_start_relay.Trigger` |
| `func_tracktrain train` + `path_track train_track01..03` + `logic_relay train_start_relay` | path 终点 `train_track02` | `train_track02.OnPass → train.Stop`、`→ train_trigger.Enable`、`→ radio.FinaleEscapeVehicleReadyForSurvivors` |
| `trigger_multiple train_trigger` | `entireteam 2`（Survivor），`StartDisabled 1`，`spawnflags 1` | `OnEntireTeamStartTouch → train_continue_relay.Trigger` |
| `logic_relay train_continue_relay` | — | `→ train.StartForward`、`→ radio.FinaleEscapeForceSurvivorPositions`（延迟 0.2）、`→ train_end_relay.Trigger` |
| `logic_relay train_end_relay` | 2 秒延迟 | `→ radio.FinaleEscapeFinished`（2s） |
| `logic_relay escape_relay`（DeadLine2） | — | `→ radio.FinaleEscapeFinished`（2s）、`→ radio.FinaleEscapeForceSurvivorPositions`（0.2s）、`→ outro.RollStatsCrawl`（10s）、`env_fade` |
| `info_survivor_position` ×4（`survivor_pos1..4`） | `Order 1..4` | 登车后强制站位用 |
| `env_outtro_stats outro` | — | 输入 `RollStatsCrawl`（`envmessage.cpp:326-334` 注册 `PZEndGame/RollStatsCrawl/RollCredits/SkipStateChanged`） |

> 结论：官方 Deadline2 的完整顺序是 `FinaleEscapeStarted → 载具进场并 Stop → VehicleReady + Enable 登车触发 → 全队 OnEntireTeamStartTouch → ForceSurvivorPositions（+ StartForward/过场）→ 2s 后 FinaleEscapeFinished → 约 10s 后 RollStatsCrawl`。`rescue_helicopter.vmf` 用的是 `escape_relay` 同时发 `FinaleEscapeFinished`/`ForceSurvivorPositions`/`RollStatsCrawl(7s)`/fade。两者都包含 `env_outtro_stats.RollStatsCrawl`。

### 1.4 `OnFinaleEscapeFinished` → `StartScenarioExit` 的真实路径（coop 重点）

按 `finaletrigger.h:199-203` → `director.cpp:5362-5399`：
1) `IsFinale() || ChallengeMode` 检查后置 `m_escapeState = ESCAPE_VEHICLE_ESCAPED`；
2) 找 `trigger_finale` 发 `AcceptInput("FinaleWon")`（地图可监听 `FinaleWon` 输出做过场）；
3) 触发 `finale_win` 游戏事件（`map_name`、`difficulty`）；
4) `MissionWon won; ForEachTerrorPlayer(won)` 全员记胜；
5) **`if (!ShouldShowCredits() || !GetVersusMode()->ShouldShowCreditsNonVirtual()) StartScenarioExit();`**（`director.cpp:5394-5397`）。在合作/写实模式：`ShouldShowCredits()` 虚函数默认返回 `true`（`director.h:1044`，全仓无其它重写），`ShouldShowCreditsNonVirtual()` 在非对抗返回 `true`（`director_versus.cpp:374-382`）→ **条件为假，不会自动退出**。

之后唯一的正常退出路径：
- 地图 `env_outtro_stats` 收到 `RollStatsCrawl`（`envmessage.cpp:382-397`；对抗模式直接 return）→ 向玩家发 `StatsCrawlMsg` → `TheDirector->SetPlayingOuttroStatsCrawl(true)`；
- 客户端滚动结束（`game/client/terror/hud/statscrawl.cpp:1052-1056`）`engine->ClientCmd("outtro_stats_done")`；
- 服务端 `CON_COMMAND_F(outtro_stats_done)`（`director.cpp:4200-4213`）：非 credits 地图必须 `CTerrorGameRules::IsGenericCooperativeMode()`（`terrorgamerules.cpp:3463-3466`：`IsCoopMode() || IsRealismMode()`）且 `TheDirector->IsPlayingOuttroStatsCrawl()` 都真，否则 return；满足则 `MissionWonDone` + `StartScenarioExit()`；
- 玩家全部跳过也可：`COuttroStats::SkipThink` 每秒检查，全部跳过→ `TheDirector->StartScenarioExit()`（`envmessage.cpp:413-426`）；
- `StartScenarioExit()`（`director.cpp:4174-4181`）启动 `SCENARIO_EXIT_WAIT_TIME = 2s` 计时；`DirectorUpdate` 里计时到 → `ExitScenario()`（`director.cpp:3128-3134`）→ `EndScenario(SCENARIO_WON_SHUTDOWN)` + `FinishScenarioExit()`（`director.cpp:4183-4197`：flush 报表、`ShutdownScriptedMode(SCRIPT_SHUTDOWN_EXIT_GAME)`、广播 `DisconnectToLobby`、`m_bPlayingOuttroStats=false`）。
- VDC《env_outtro_stats》明确备注：`FinaleEscapeFinished` 必须先于 `RollStatsCrawl` 发出，否则统计不正确。
- 结论：**若地图只有 `trigger_finale` 而没有 `env_outtro_stats + RollStatsCrawl`，则 `FinaleEscapeFinished` 后 MissionWon 记了、`finale_win` 播了，但既没有 `game_end` 也没有 `StartScenarioExit`，流程停在图上无法回大厅/结束。**（可在实机 console 里用 `outtro_stats_done` 手动验证被 `!IsPlayingOuttroStatsCrawl` 拦截。）

### 1.5 NAV `SPAWN_FINALE` / `SPAWN_RESCUE_VEHICLE` 与 bot 登车

- 位值：`game/server/terror/terrornav.h:116-144`：`SPAWN_FINALE=0x40(64)`、`SPAWN_RESCUE_VEHICLE=0x8000(32768)`、`SPAWN_CHECKPOINT=0x800`、`SPAWN_NO_MOBS=0x2000`、`SPAWN_THREAT=0x4000`。VDC《L4D_Level_Design/Nav_Attribute_Descriptions》：`FINALE 1 << 6 (64)`，`RESCUE_VEHICLE 1 << 15 (32768)`。任务书里猜的 `0x4000` 实际是 `SPAWN_THREAT`。
- 写入方式：`func_nav_attribute_region`（刷体）/`point_nav_attribute_region`（点实体）；其 `spawnflags` 就是属性位掩码（FGD：64 FINALE、32768 RESCUE_VEHICLE）。`TerrorNavMesh::PostLoad()` 在实体创建后、`OnServerActivate` 前遍历所有 region 发 `ApplyNavAttributes`（`terrornavfile.cpp:394-417`）；`CFuncNavAttributeRegion::InputApplyNavAttributes`（`terrornav.cpp:6099-6144`）把 `m_spawnflags` OR 进重叠 NAV 面，`areaExtent.hi.z += 1.0f` 只给**区域**加 1u 容差，区域自身顶面贴平地面会差 0.03 漏刷（所以 R676 的 z0+88 模板正确）。
- 不存在 `rescue_vehicle` 实体类；`RESCUE_VEHICLE` 只是 NAV 属性。VDC 教程说它「unlocks the RESCUE_VEHICLE nav squares, upon which the survivor bots will rush towards them」。
- bot 登车硬依赖：`game/server/terror/survivorbot/survivorlegs/survivorlegsenterrescuevehicle.cpp`：
  - L29 `!area->HasSpawnAttributes(SPAWN_RESCUE_VEHICLE)` 找 loading area；L47-59 若 `GetRescueVehicleArea()` 为空则 `Done("No loading area for rescue vehicle found!")`；
  - L69-79 当 `IsFinale() && IsFinaleVehicleReady()` 切 `SurvivorLegsEnterRescueVehicle`；L137-141 若 `GetRescueVehicleArea()==NULL` 直接 `DevMsg("... ERROR: No RESCUE_VEHICLE area!\n")` 且不移动；
  - 无 RESCUE_VEHICLE 面 → bot 不会走进 `TruckCheck`，`entireteam=2`（`triggers.cpp:1072-1136`，要求所有存活且未倒地/未ghost 玩家都在 trigger 内）永远不触发。
- `m_rescueVehicleArea` 由 flow 分析从 `rescueVehicleVector` 选「最深处」面（`terrornav.cpp:3742-3757`）；`TerrorNavArea::UpdateBlocked` 对 `SPAWN_RESCUE_VEHICLE` 面特殊处理：`(IsFinale() && IsFinaleVehicleReady()) || IsRescueVehicleUnblockedByScript()` 时 `UnblockArea()`（`terrornav.cpp:2355-2369`）——即登车区在载具就绪前被阻断，就绪后自动放行。
- 对应本地 NAV 实测（`nav_spawn_attr_audit_r676.py`）：
  - `city_c3.nav` / `highrise_c3.nav`（各 6956 areas，13,792,000 B）：**FINALE=0，RESCUE_VEHICLE=0**；唯一位属性 area id 12763 `0x2800`（CHECKPOINT|NO_MOBS）center=(4637.5, 2800.0, 473.03) 25×50，是终点屋斜坡那一小块（因为旧 `attr_*_room` 盒顶 z=483 < 屋地面 nav z=483.03 漏刷了主屋地面）。
  - 终点屋主地面 area id **189** center=(4625, 3000, 483.03)，size 300×300；旁边 12762 (4637.5,2837.5,483.03) 等；卡车停车点 (4286.41,3009.11) 周边 NAV 面 z 在 483.03–501.03（如 2633 z483.03、2632 z501.03、12666 z492.03、12654 z501.03）。
  - 对照官方 `l4d_deadline02.nav`（320 areas）：**FINALE=154，RESCUE_VEHICLE=7**（另有 BATTLESTATION=8、BATTLEFIELD=121 等）。
  - 结论：新链 `attr_finale_room`（64，盒 top = _finZ0+88 = 459+88 = 547 > 483.03）能覆盖 area 189；**还必须在停车点新增 32768 区域盒，且盒顶要高于该处最高行走面 501.03+1**（建议 `[tx-110, ty-96, tz-20] – [tx+110, ty+96, tz+120]`，tz=H(tx,ty)；若 tz≈483 则顶 603 > 501.03，可全覆盖；再加一档验证 `nav_flood_select RESCUE_VEHICLE` 或在测试日志确认无 `No RESCUE_VEHICLE area`）。

### 1.6 VScript 侧

- VDC《Left 4 Dead 2/Scripting/Script Functions》CDirector 原生仅只读查询 `IsFinale/IsFinaleEscapeInProgress/IsFinaleVehicleReady/IsFinaleWon/AreAllSurvivorsInFinaleArea/IsMissionFinalMap` 等，**没有** `OnFinaleEscapeFinished/StartFinale/EndFinale/QueueFinale`；官方链无需改 VScript。`urban_random.nut` 当前全文无 `Director`/`Finale` API 调用，只 `EntFire("director","PanicEvent",...)`（若 horde_boost 命中，25/55/85s 各一次）；在官方 finale 进行中触发 panic 事件的行为未实测（存疑项，信心 6/10），建议 finale 图关闭该随机加成或脚本内 `if (Director.IsFinale()) return` 保护。

---

## 2. 本地 VMF 现状审计（R675/R676 快照；非 `_r677_work`）

审计输入与哈希：
| 文件 | SHA256 | 说明 |
|---|---|---|
| `D:\L4D2_Work\_r676_work\vmf_default\city_c1.vmf` | `76564D81…02B6` | 当前默认模式 c1（无 finale） |
| `D:\L4D2_Work\_r676_work\vmf_default\city_c2.vmf` | `1F4242D9…73EB` | 当前默认模式 c2（无 finale） |
| `D:\L4D2_Work\_r675_work\vmftest_city_final\city_c3.vmf` | `AFDC4C91…533` | 旧链 c3（= R675 final out） |
| `D:\L4D2_Work\_r675_work\vmftest_highrise_final\highrise_c3.vmf` | `AFDC4C91…533` | 与 city_c3 逐字节相同 |
| `D:\L4D2_Work\repo\tool\coord2map.mjs` | `95BADAE9…03C2` | 当前含未提交 R677 草稿 |

审计结果 JSON：`D:\L4D2_Work\_r677_study\vmf_finale_audit_r677.json`（脚本 `audit_r677_vmf_finale.py`，解析全部实体/连接/刷体包围盒）。

### 2.1 city_c1 / city_c2（及 highrise_c1/c2）

- `class_highlights`：`func_nav_attribute_region=4`（spawnflags 2048×2、8192×2，无 64/32768）、`game_end=1`、`point_servercommand=1`、`info_director director=1`、`logic_script urban_random=1`、`info_survivor_position=4`（全部为开场 `survivor_start_1..4`：Order 1-4 + SurvivorName coach/rochelle/ellis/nick）。
- **没有** `FinaleTrigger / FinaleRelay / FinaleRelay2 / TruckCheck / TruckEngine / TruckProp / ReturnBlock / ReturnNav / SurvivorPosForce / SurvivorPosRelease / MapDirector`；悬空输出 0。
- 只有检查点终点链：`trigger_multiple finale_end_trigger → OnStartTouch → finale_game_end.EndGame`（因 c1/c2 `nextMap=credits` 时走 `_hasNextMap=false` 分支，`coord2map.mjs:7799-7821`），`finale_endcmd` 仅为占位实体无输出。

### 2.2 city_c3 / highrise_c3（旧链，逐项）

| 实体 | classname | 关键属性 / 包围盒 | 现有输出 | 问题 |
|---|---|---|---|---|
| `FinaleTrigger` | trigger_multiple | spawnflags 1，bbox `[4550.41,2913.11,463]–[4742.41,3105.11,591]`（192×192×128，ex=4646.41 ey=3009.11），wait 0 | `OnTrigger → FinaleRelay.Trigger`、`→ SurvivorPosForce.Trigger`、`→ SurvivorPosRelease.Trigger(0.01)` | 无 `entireteam`，任何一人踩入就触发；`OnTrigger` 一次了事；两个 SurvivorPos 输出指向不存在的 `MapDirector` |
| `FinaleRelay` | logic_relay | — | `→ TruckProp.Enable`、`→ TruckCheck.Enable`、`→ TruckEngine.Start`、`→ ReturnBlock.SolidityOn`、`→ ReturnNav.Enable` | 一触发就放行登车且车直接从屋旁开走；后两条为假输入死线 |
| `TruckEngine` | func_train | bbox `[4270.41,2993.11,463]–[4302.41,3025.11,479]`（32u 立方中心在 (4286.41,3009.11)），target TruckPath01，speed 300，spawnflags 1，solidity 2，rendermode 10 | — | 起点就是停车点，触发后开走 |
| `TruckProp` | prop_dynamic `models/props/de_nuke/truck_nuke.mdl` | origin 4286.41 3009.11 487，parentname TruckEngine，StartDisabled 1，solid 6 | — | — |
| `TruckPath01..06` | path_track ×6 | 每步 158.4u 沿 -X 到 3494.4,3009.11；speed 300 | **TruckPath06.OnPass → FinaleRelay2.Trigger** | 5×158.4 / 300 = **2.64s 后自动 EndGame**，与幸存者位置无关（旧测试 PASS 其实靠这个） |
| `TruckCheck` | trigger_multiple | StartDisabled 1、spawnflags 1、wait 1，bbox `[4190.41,2945.11,447]–[4382.41,3073.11,591]`（192×128×144，在停车点） | `OnStartTouch → FinaleRelay2.Trigger` | 无 `entireteam=2`，任一人踩入即终局；且 FinaleRelay 一触发就 Enable |
| `FinaleRelay2` | logic_relay | — | `→ FinaleEnd.EndGame` | 被 path06 与 TruckCheck 双触发，无延迟 |
| `FinaleEnd` | game_end | — | — | 硬切 EndGame，不是官方结算 |
| `SurvivorPosForce` | logic_relay | — | `→ MapDirector.ForceSurvivorPositions` | **悬空目标（全图唯一 2 条 dangling）**；即使改指 `director`，会在进电台时把全队传送到 `info_survivor_position` 再 0.01s Release，属破坏性行为，不能盲接 |
| `SurvivorPosRelease` | logic_relay | — | `→ MapDirector.ReleaseSurvivorPositions` | 同上 |
| `ReturnBlock` | func_brush | solidity 0、StartDisabled 1，bbox `[3942.41,2305.11,463]–[5350.41,3713.11,623]`（**1408×1408×160**） | 被 `FinaleRelay → SolidityOn` 指向 | `SolidityOn` 非 FGD/源码有效输入；盒巨大，若改 `Enable` 会把终点屋+撤离走廊罩成实心 |
| `ReturnNav` | func_nav_blocker | StartDisabled 1、teamToBlock 2，同 1408×1408×160 bbox | 被 `FinaleRelay → Enable` 指向 | `func_nav_blocker` 有效输入是 `BlockNav/UnblockNav`（+`StartDisabled` 用 `BlockNav`? 官方用 `BlockNav`/`UnblockNav`），`Enable` 无效；同盒巨大不可盲改 |
| `info_survivor_position` ×8 | — | 4 个 `survivor_start_1..4`（起点 (-1176.9,-1568.75,495) 附近，Order 1-4，SurvivorName coach/rochelle/ellis/nick）；4 个无名（房间环 (4550.41±96, 2913.11±96, 467)，Order 无） | — | 开场 4 个带 SurvivorName 的会抢占 `ForceSurvivorPositions`（§3 G3）；终局 4 个位置不在停车点 |
| `attr_checkpoint_room` / `attr_nomobs_room` | func_nav_attribute_region ×4 | spawnflags 2048/8192 各 2 个；起点与终点屋同盒 z `[459,483]`，终点盒 XY `[4446.41,2809.11]–[4846.41,3209.11]` | — | 无 64/32768；终点盒顶 483 < 地面 nav z 483.03，只刷到斜坡 area 12763，漏刷主屋 area 189 |
| `info_director` | targetname `director` | origin 0 0 1516.09 | — | 存在；官方链不需要它发指令 |
| `logic_script` | vscripts `urban_random` | origin 0 0 1356.09 | — | 见 §1.6 |

NAV 审计：`city_c3.nav`/`highrise_c3.nav`（13,792,000 B，6956 areas）位分布仅 `{0x00: 6955, 0x2800: 1}`，**无 FINALE/RESCUE_VEHICLE**。

---

## 3. 未提交 R677 草稿（`coord2map.mjs` L8343–L8478）核对

已做对的部分（对照官方链）：
- 非海岛分支 L8355-8368：`trigger_finale` 点实体，`model models/props/terror/hamradio.mdl`，`type 0`，`FirstUseDelay 0`，`UseDelay 0`，`FinaleEscapeStarted → FinaleRelay.Trigger`；删掉 brush `FinaleTrigger`。
- L8377-8384：新增 `attr_finale_room`，`spawnflags 64`，盒 `ex±200, ey±200, z [_finZ0, _finZ0+88]`（c3 实测 top 547 > 483.03，能刷到主屋 area 189）。
- L8394-8433：路径反转为「远端 → 停车点」：path01 在远端 k=5，path06 在停车点 k=0，速度 180；末点 `OnPass → FinaleTrigger.FinaleEscapeVehicleReadyForSurvivors` + `→ TruckCheck.Enable`，不再在 `OnPass` 直接 EndGame。
- L8444-8449：`TruckCheck` 加 `entireteam 2`、`allowincap 0`、`allowghost 0`，输出 `OnEntireTeamStartTouch → FinaleBoardRelay.Trigger`。
- L8461-8472：4 个 `info_survivor_position` 放到停车点 `tx±28,ty±18,tz+4`，`Order 1..4`（无名）。
- L8240-8243、L8317-8319、L8473-8475：删掉 SurvivorPosForce/Release、ReturnBlock/ReturnNav、FinaleRelay2/game_end、MapDirector 死线；海岛/灯塔旧分支同步清理。

必须补的缺口（按严重级）：

| 编号 | 缺口 | 源码/现状证据 | 后果 | 建议修复 | 信心 |
|---|---|---|---|---|---|
| **G1** | 缺 `SPAWN_RESCUE_VEHICLE(0x8000)` 导航属性区 | `terrornav.cpp:3742-3757`（GetRescueVehicleArea 仅从 rescueVehicleVector 选）；`survivorlegsenterrescuevehicle.cpp:47-59,69-79,137-141`（无 area 则 bot 报错不动）；`triggers.cpp:1072-1136`（entireteam=2 要求所有存活未倒地玩家都在 trigger 内）；c3 nav 当前距停车点周边全是 0x0 | bot 无法登车 → `OnEntireTeamStartTouch` 永不触发 → 官方链卡死在「车就绪」之后 | 在停车点新增 `func_nav_attribute_region` targetname `attr_rescue_stop`，`spawnflags "32768"`，盒覆盖 `TruckCheck` 及可走面，顶 > 501.03+1（如 `[tx-110,ty-96,tz-20]–[tx+110,ty+96,tz+120]`），用 `nav_flood_select RESCUE_VEHICLE`/日志确认 | 9/10 |
| **G2** | 缺 `env_outtro_stats` + `RollStatsCrawl` | `director.h:1044`；`director_versus.cpp:374-382`；`director.cpp:5394-5397`（coop 条件为假，不自动退出）；`director.cpp:4200-4213`（outtro_stats_done 要求 IsGenericCooperativeMode 且 IsPlayingOuttroStatsCrawl）；`envmessage.cpp:382-397`（只有 RollStatsCrawl 置该状态）；旧 VMF 无 env_outtro_stats；草稿 L8454-8459 只发 Finished 不发 RollStatsCrawl | `FinaleEscapeFinished` 后记胜但不结算/不回大厅，玩家停在图上（官方草稿里还删了 game_end，彻底无出口） | 生成 `env_outtro_stats`（targetname `OutroStats`）；新增逻辑：`FinaleEscapeFinished` 之后约 7–9s 触发 `OutroStats,RollStatsCrawl`（严格晚于 Finished，VDC 要求）；客户端滚完/跳过会走 `outtro_stats_done → StartScenarioExit → ExitScenario → DisconnectToLobby` | 8/10 |
| **G3** | 开场 `survivor_start_1..4` 的 `SurvivorName` 抢占强制站位 | `coord2map.mjs:5763-5775`（4 个 `info_survivor_position` 带 `SurvivorName coach/rochelle/ellis/nick`）；`survivorposition.cpp:26-27` 读取 `Order/SurvivorName`；`director.cpp:5218-5298`（先收 `GetSurvivorName()` 非空的 forcedPositions，逐一按角色名匹配 `SetPlayerPositionEntity`，命中后不再用 unforced 卡车位） | 登车时 4 名幸存者被传回**地图起点**，不是卡车；镜头/结算站位错误，且角色不在车上 | 在登车之前（推荐在 `FinaleEscapeStarted` 的 `FinaleRelay` 里，或 Board 前置 relay）对 `survivor_start_1..4` 发 `Kill`（开场后已无用途；它们有 targetname）；此后无害使用卡车无名 `Order 1..4` 位置；若不想 Kill，也可改为触发前移除/禁用（注意 `Kill` 用法：`Kill` 输入 FGD 已确认） | 9/10 |
| **G4** | `ForceSurvivorPositions` 由 relay 发（pCaller=logic_relay） | `finaletrigger.h:154-182`：`dynamic_cast<CBaseTrigger*>(pCaller)` 失败会走 `SurvivorCollector team; ForEachSurvivor(team)` 回退；`terrorfunctorutils.h:1303-1316` SurvivorCollector 只过滤 `IsAlive()`（含倒地）；草稿 L8454-8458 走 `FinaleBoardRelay → FinaleTrigger.FinaleEscapeForceSurvivorPositions` | 回退列表含全部存活者（可能包括倒地/不在 trigger 内者），丢失官方「按登车顺序」语义；与 entireteam 判定不一致 | 让 `TruckCheck` 直接输出 `OnEntireTeamStartTouch → FinaleTrigger.FinaleEscapeForceSurvivorPositions`（pCaller 即 CTriggerMultiple，标准 setup，按 touching 顺序）；另用一个 relay 负责延时 `FinaleEscapeFinished`/`RollStatsCrawl`；此时 G3 的 Kill 需提前到 `FinaleEscapeStarted` 时做 | 8/10 |
| G5 | 未显式 `TruckEngine,Stop` | `trains.cpp:813-839`：`CFuncTrain::Next()` 取不到下一目标就停（不再走），所以不写 Stop 也会停在 path06 | 无实际故障，仅与官方写作风格不同 | 可选：`path_track06 OnPass` 补 `TruckEngine,Stop` 更稳/更直观 | 8/10 |
| G6 | `urban_random.nut` 在 finale 图仍可能发 `director PanicEvent` | `repo/scripts/vscripts/urban_random.nut` `RandomizeHorde()`（25/55/85s `EntFire("director","PanicEvent")`） | 可能与标准 finale 波次叠加/干扰（未实测） | 建议 finale 关关闭 horde_boost 或 `if (Director.IsFinale()) return`；属预防性，不改官方链本身 | 6/10（存疑） |

> 附带核对：新分支的 `attr_finale_room` 盒 `ex±200` 与旧终点 attr 盒相同 XY，c3 的 `_finZ0` 旧 VMF 对应 459、新草稿 `groundMin(ex,ey,200,200)` 计算式相同应得 459，top 547；生成新 VMF 后建议用本审计脚本直接断言 bbox & spawnflags，不要只凭注释。

---

## 4. 两套改法设计

### 4.1 最小安全改法（保留 trigger_multiple + game_end，不碰 NAV/credits；仅消除旧链的提前结束/死线）

目标：在现有旧链上以最小改动保证「所有存活且未倒地幸存者（含 bot）站到卡车区 → 延时 EndGame」，不引入官方 NAV 依赖与 credits 结算风险。

| 实体 | 关键键值 | 输出/接线 | 说明 |
|---|---|---|---|
| `FinaleTrigger`（trigger_multiple brush） | `spawnflags 1`，`wait 0`，`entireteam 2`，`allowincap 0`，`allowghost 0` | `OnEntireTeamStartTouch → FinaleRelay.Trigger`（删除 SurvivorPosForce/Release 2 条输出） | 需所有存活未倒地幸存者同时处于电台盒内；盒内不要放障碍；也可把盒略微加宽到 ~±110 方便 bot 站入（VDC trigger_multiple：entireteam 是「全队同时 touching」） |
| `FinaleRelay` | `logic_relay`（不禁用） | 仅 `→ TruckProp.Enable`（若车要等呼叫后出现）；若车始终可见可删本 relay | **不要**在这里 Enable TruckCheck 或 Start TruckEngine；若保留「车开来」则 TruckEngine 从远端开向停车点，由 path06 到达时再 Enable TruckCheck |
| `TruckEngine` / `TruckProp` / `TruckPath01..06` | func_train + prop_dynamic + path_track ×6 | 若保留进场动画：`path06.OnPass → TruckCheck.Enable`（可加 `TruckEngine.Stop`）；**删除 `path06.OnPass → FinaleRelay2.Trigger`** | 不要再让到达即结算；或更简单：删掉 func_train/path_track，静止 `prop_dynamic` 卡车放在停车点 |
| `TruckCheck`（trigger_multiple brush） | `StartDisabled 1`、`spawnflags 1`、`wait 1`、`entireteam 2`、`allowincap 0`、`allowghost 0`；盒≥256×192 方便 4 人/bot 站入 | `OnEntireTeamStartTouch → FinaleRelay2.Trigger` | 只有全队进车区才触发；确保车已停稳后再 Enable |
| `FinaleRelay2` | logic_relay | `OnTrigger → FinaleEnd.EndGame`，延迟 2.0s（`[-1]`） | 留 2s 给铃声/反馈；取代原来 0s 硬切 |
| `FinaleEnd` | game_end | — | 保留（不走 credits 地图） |
| 清理 | 删除 `SurvivorPosForce`、`SurvivorPosRelease` 及其 `FinaleTrigger` 输出；删除 `ReturnBlock`、`ReturnNav` 及其 `FinaleRelay` 输出；不得连接 `MapDirector`（不存在） | — | 无悬空输出、无 1408×1408 封路风险 |
| 不改 | NAV（不要求 SPAWN_FINALE/RESCUE_VEHICLE）、不新增 env_outtro_stats | — | 保持 `game_end` 的旧实测路径 |

验证点（最小改法）：VMF 静态断言无 MapDirector/ReturnBlock/ReturnNav/FinaleRelay2 由 path 触发；`TruckCheck.entireteam=2` + `OnEntireTeamStartTouch`；3 BOT 实机（无 setpos）验证 bot 能跟随走进车区并触发 2s 后 intermission。信心 8/10（R675 已有同链 PASS 记录，但当时整个链是 2.64s 自动结束，没真正检验 entireteam 与 bot 进圈，必须新测）。

### 4.2 完整 `trigger_finale` 升级（官方链；需同时补齐 G1–G4）

| 类别 | 必需内容 / 键值 / 接线 | 依据 |
|---|---|---|
| 电台 | `trigger_finale`（点实体），`targetname FinaleTrigger`，`model models/props/terror/hamradio.mdl`，`origin ex ey <floorTop>`（站在终点屋 nav 面 483.03 上），`type 0`，`FirstUseDelay 0`，`UseDelay 0`，`VersusTravelCompletion 0.2`，`disableshadows 1`；输出 `FinaleEscapeStarted → FinaleRelay.Trigger` | `finaletrigger.cpp:47-134`；VDC Trigger_finale |
| NAV-FINALE | `func_nav_attribute_region attr_finale_room`，`spawnflags 64`，盒 `ex±200, ey±200, [_finZ0, _finZ0+88]`（top > 终点屋 nav 面 483.03）；需覆盖主屋 area 189 与相邻可走面 | VDC Nav_Attribute_Descriptions；`terrornavfile.cpp:394-417`；`terrornav.cpp:6099-6144`；`finaletrigger.cpp:281-296` |
| NAV-RESCUE（**新增 G1**） | `func_nav_attribute_region attr_rescue_stop`，`spawnflags 32768`，盒覆盖停车点 `[tx-110, ty-96, tz-20]–[tx+110, ty+96, tz+120]`（top 高于当地 nav 最高 501.03+1） | `terrornav.cpp:3742-3757,2355-2369`；`survivorlegsenterrescuevehicle.cpp:29-59,137-141` |
| 载具 | `func_train TruckEngine`（起点远端 path01，speed 180，target TruckPath01，spawnflags 1，solidity 2，rendermode 10）+ `prop_dynamic TruckProp truck_nuke`（parent TruckEngine，StartDisabled 1）；`path_track TruckPath01..06`（反向：01 远端→06 停车点 (tx,ty)，z=pz+8）；`path06.OnPass → FinaleTrigger.FinaleEscapeVehicleReadyForSurvivors`、`→ TruckCheck.Enable`（可加 `→ TruckEngine.Stop`）；**无 EndGame** | 官方 Deadline2 VMF；`trains.cpp:813-839` |
| 启动 relay | `logic_relay FinaleRelay`：`OnTrigger → TruckProp.Enable`、`→ TruckEngine.Start`；**另加 G3 清理输出**：`→ survivor_start_1..4.Kill`（4 条，delay 0） | 官方 `FinaleEscapeStarted` 输出接法；`director.cpp:5218-5298` |
| 登车判定 | `trigger_multiple TruckCheck`，`StartDisabled 1`，`spawnflags 1`，`wait 1`，`entireteam 2`，`allowincap 0`，`allowghost 0`，盒 `[tx-96, ty-64, tz-16]–[tx+96, ty+64, tz+128]`（可加到 ±110×±96 容 4 人）；输出**直接** `OnEntireTeamStartTouch → FinaleTrigger.FinaleEscapeForceSurvivorPositions`（G4，保留 pCaller=CBaseTrigger 与登车顺序）+ `→ FinaleBoardRelay.Trigger`（延时用） | `triggers.cpp:934-948,1072-1136`；`finaletrigger.h:154-182`；VDC trigger_multiple |
| 收尾 relay | `logic_relay FinaleBoardRelay`：`OnTrigger → FinaleTrigger.FinaleEscapeFinished` delay 2.5；`OnTrigger → OutroStats.RollStatsCrawl` delay 8.0（≥Finished；官方 6–10s 参考） | 官方 Deadline2/rescue_helicopter/Mapping Notes；VDC env_outtro_stats |
| 结算实体（**新增 G2**） | `env_outtro_stats OutroStats`（空位置即可，`envmessage.cpp:326-345`）；可选 `env_fade`/`point_viewcontrol_multiplayer` 后续再加 | `envmessage.cpp:382-426`；`statscrawl.cpp:1052-1056`；`director.cpp:4200-4213` |
| 站位 | 4 个无 `SurvivorName` 的 `info_survivor_position`，放在停车点/车厢内（tx±28,ty±18,tz+4），`Order 1..4`；并在登车前 Kill 掉 `survivor_start_1..4`（G3） | `director.cpp:5218-5298`；`survivorposition.cpp:26-27` |
| 必须删除 | brush FinaleTrigger、FinaleRelay2、FinaleEnd(game_end)、ReturnBlock、ReturnNav、SurvivorPosForce、SurvivorPosRelease、MapDirector 相关全部输出、path06→FinaleRelay2；不再生成 game_end | §2.2 / R677 草稿已删大部分 |
| VScript/逻辑 | 官方链不需要改 VScript；检查 `urban_random.nut` horde_boost 在 finale 图的 PanicEvent 干扰（建议关掉或加 `Director.IsFinale()` guard）；检查随机锁门（20% 锁，20–120s 自动解锁）不要在终局关键门上制造死路 | §1.6 / `urban_random.nut` |

**全链时序（最终形态）**：
`玩家在带 SPAWN_FINALE 的终点屋按 +USE 电台` → `CFinaleTrigger::Use`（全存活未倒地者在 0x40 面内）→ `StartFinale` → Director 跑标准 finale 波次 → 波次结束 `SendInRescueVehicle()` 发 `FinaleEscapeStarted` 输入 → trigger 输出 `FinaleEscapeStarted` → `FinaleRelay`（Kill survivor_start_*、TruckProp Enable、TruckEngine Start）→ 卡车沿 path01→06 抵停车点 → `path06.OnPass`（VehicleReady、TruckCheck Enable）→ 全队进 TruckCheck → `ForceSurvivorPositions`（直接输出，摆到 4 个卡车位）+ `FinaleBoardRelay` → 2.5s 后 `FinaleEscapeFinished` → Director `OnFinaleEscapeFinished`（ESCAPED、FinaleWon、finale_win、MissionWon；coop 不自动退出）→ 8s 时 `OutroStats.RollStatsCrawl` → 客户端 stats crawl / 全跳过 → `outtro_stats_done` → `MissionWonDone` + `StartScenarioExit` → 2s → `ExitScenario` → `EndScenario(SCENARIO_WON_SHUTDOWN)` + `FinishScenarioExit`（DisconnectToLobby）。

不需要：`trigger_changelevel`、独立 `credits` 地图、`game_end`、`point_servercommand`、VScript finale 回调（VCB 无对应 API）。

### 4.3 建议验收判据（下轮执行/测试用）

1. 静态（生成后直接对 VMF 跑 `audit_r677_vmf_finale.py`）：
   - `trigger_finale` ×1（`FinaleRelay` 可达），无 `trigger_multiple` 名 `FinaleTrigger`；无 `ReturnBlock/ReturnNav/SurvivorPosForce/SurvivorPosRelease/FinaleRelay2/FinaleEnd/MapDirector`；dangling_outputs = 0；
   - `env_outtro_stats` ×1 且被 relay 发 `RollStatsCrawl`；`FinaleTrigger` 输出含 `FinaleEscapeStarted`；`path_track` 末点 `OnPass` 含 `FinaleEscapeVehicleReadyForSurvivors` + `TruckCheck.Enable`，不含 `EndGame`；`TruckCheck` `entireteam=2` 且输出 `OnEntireTeamStartTouch`；`info_survivor_position` 总数 8（4 start + 4 无名卡车位 Order 1-4）；
   - `func_nav_attribute_region` 同时存在 spawnflags 64（盒覆盖终点屋，top > 483.03）与 32768（盒覆盖停车点，top > 501.03）。
2. NAV/运行时（不改 nav 生成流程，只靠 PostLoad 应用）：console/log 无 `No RESCUE_VEHICLE area`/`No loading area for rescue vehicle`；用 `nav_flood_select FINALE` / `RESCUE_VEHICLE` 或探针脚本确认 c3 终点屋含 0x40、停车点含 0x8000（量级参考官方 Deadline02 nav：FINALE 154 面、RESCUE_VEHICLE 7 面）。
3. 实机（先读 console.log 无报错再键控；不破坏 setpos 取景规矩）：单幸存者 +3 BOT 全程：+USE 电台前一名 bot 不在屋外应被拒（如能复现 `waiting_checkpoint_button_used`）；波次正常；载具抵达后 bot 走向卡车；4 人进 TruckCheck 后 4 人被摆到卡车而不是起点；日志出现 `Director::OnFinaleEscapeFinished`、`Director::StartScenarioExit`、`Director::FinishScenarioExit`，最终回大厅/统计滚动。

---

## 5. 信心评分汇总

| 结论 | 信心 | 低于 7 标注/说明 |
|---|---|---|
| 官方 trigger_finale 点实体+模型、DATADESC 输入/输出与 0x40/0x8000 位值 | 9/10 | VDC 官页 + 本地源码 + 官方 VMF 互证 |
| 官方 Deadline2/rescue_helicopter 接线与 Director 自动发 FinaleEscapeStarted | 9/10 | 官方 VMF 实体解码 + `director_scriptedevents.cpp:1274-1296` |
| coop 下 `OnFinaleEscapeFinished` 不自动退出，需 `env_outtro_stats+RollStatsCrawl` | 8/10 | 本地第三方源码快照行号可复核，尚未实机抓日志验证；低于满分原因 |
| 本地旧 VMF 现状与 MapDirector 悬空、ReturnBlock/ReturnNav 死线、2.64s 自动 EndGame、无 0x40/0x8000 | 9/10 | 脚本逐实体解析 + JSON 可复跑 |
| 未提交 R677 草稿 G1（缺 RESCUE_VEHICLE）/G3（survivor_start_* 抢占） | 9/10 | 源码控制流直接推出，仍需新生成 VMF 实测坐标带 |
| 未提交草稿 G2（缺 env_outtro_stats+RollStatsCrawl）阻断退出 | 8/10 | 同上，待实机日志确认 |
| 最小安全改法可落地且风险低 | 8/10 | 基于 R675 PASS 与 trigger_multiple entireteam 源码；但旧 PASS 未真正验证 entireteam+3 BOT 进圈 |
| 完整升级方案（补 G1–G4 后）闭环可行 | 8/10 | 官方链有官方 VMF 先例；本图导航/车位仍需实测 |
| urban_random.nut horde_boost 在 official finale 期间的干扰 | **6/10（低于 7，存疑）** | 未测，仅代码审阅发现定时 PanicEvent；仅作预防建议，不可当定论 |

---

## 6. 来源与证据路径

- 在线 VDC（访问日期 2026-12-29，完整 URL 清单见 `sources_r677.json` 与 `_vdc_research_notes.md` §7）：
  - https://developer.valvesoftware.com/wiki/Trigger_finale
  - https://developer.valvesoftware.com/wiki/L4D_Level_Design/Finale_Events_Part_1
  - https://developer.valvesoftware.com/wiki/L4D_Level_Design/Finale_Events_Part_2
  - https://developer.valvesoftware.com/wiki/L4D_Mapping_Notes
  - https://developer.valvesoftware.com/wiki/trigger_multiple
  - https://developer.valvesoftware.com/wiki/env_outtro_stats
  - https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Attribute_Descriptions
  - https://developer.valvesoftware.com/wiki/w/index.php?title=Func_nav_attribute_region&printable=yes
  - https://developer.valvesoftware.com/wiki/Left_4_Dead_2/Scripting/Script_Functions
  - https://developer.valvesoftware.com/wiki/Template:FGD/Left_4_Dead.fgd
  - https://developer.valvesoftware.com/wiki/Left4dead2.fgd
- 本地源码快照（无公网 URL，第三方留存）：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\...`（逐行号见 §1）
- 本地官方资源（Valve SDK content）：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\sdk_content\DeadLine2\mapsrc\l4d_deadline02_coop.vmf`、`...\DeadLine2\maps\l4d_deadline02.nav`、`...\sdk_content\scripting\maps\instance\entitygroups\rescue_helicopter.vmf`；FGD：`...\Left 4 Dead 2\bin\left4dead2.fgd`
- 本地生成器与 VMF 快照：见 §2 表；审计产物：`D:\L4D2_Work\_r677_study\vmf_finale_audit_r677.json`、`official_finale_vmf_dump.txt`、`_vdc_research_notes.md`。
