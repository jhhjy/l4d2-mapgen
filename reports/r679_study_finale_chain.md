# R679 只读学习记录：L4D2 官方终局链与救援载具寻路

- 生成日期：2026-12-29
- 性质：只读学习线（不启游戏、不编译、不干扰主代理门禁锁）
- 证据文件：`D:\L4D2_Work\_r679_study\audit_finale_r679.json`（121,902 B，含 90 条源码事实全命中）、`sources_r679.json`、`audit_r679_finale.mjs`

## 1. 官方终局链（以 SDK 的 `rescue_helicopter.vmf` 与 2009 泄露源码为参照）

- 官方电台 `trigger_finale` 由玩家两次 `+USE` 推进：第一次 `STATE_READY_FOR_FIRST_USE → STATE_READY_FOR_FINALE_USE`，第二次进入正式终局；`CFinaleTrigger::Use` 要求所有存活且未倒地的幸存者位于带 `SPAWN_FINALE(0x40)` 的导航区（`SurvivorsInFinaleScan(false)`）。
- `CFinaleTrigger` 的 `FinaleEscapeStarted` 输出启动 `escape_relay`；`UpdateFinale` 在 `FINALE_FINAL_BOSS → SendInRescueVehicle()` 后把阶段推进到 `FINALE_HORDE_ESCAPE`，随后由 `OnFinaleEscapeVehicleReady` 驱赶 BOT 跑向救援载具。
- 官方 `escape_relay` 输出：`FinaleEscapeForceSurvivorPositions@0`、`FinaleEscapeFinished@0`、`env_outtro_stats.RollStatsCrawl@7`（`rescue_helicopter_group.nut:556-566`）。
- `FinaleEscapeForceSurvivorPositions` 在 `pCaller` 为 `logic_relay` 时走 `SurvivorCollector` 回退：收集**所有存活幸存者（含倒地）**并按玩家槽位排序；若 `pCaller` 是 `CBaseTrigger`（如 `TruckCheck.OnEntireTeamStartTouch` 直连），则只收集**触碰触发器且存活**的幸存者。因此 G4 直连必须锚定在“全员进环带”的 `entireteam=2 + allowincap=0` 触发器上，边界语义才成立。
- 官方直升机登车脚本只统计**人类幸存者**（`IsSurvivor() && !IsPlayerABot(playerEnt)`，半径 250u，`rescue_helicopter.nut:92-101`）；BOT 是否入车不影响官方脚本判定。我方 `TruckCheck` 触发器 `entireteam=2 allowincap=0 allowghost=0 StartDisabled=1 wait=1`，会在 BOT 全部入环时触发，恰好补足了“BOT 自行寻路入环”这一真实玩法要求。

## 2. 官方与旧版我方地图的关键差异（学习发现，已反馈主代理）

- 官方 `info_survivor_position` 为 4 个且命名位置不写 `SurvivorName`，依赖 `Order` 1–4 分配；旧版我方地图有 8 个（4 命名出生位 + 4 无名终局位），`FinaleRelay` 在 `FinaleEscapeStarted` 时 `Kill` 出生位可避免 `OnForceSurvivorPositions` 选中出生屋。
- `env_outtro_stats.RollStatsCrawl` 官方延迟 7s，我方原为 12.5s（`FinaleBoardRelay`）；R679 实测 12.5s 后确实触发了完整统计滚动，但官方 `statscrawl.cpp` 默认滚动约 57s 加标题/末行淡出，总时长约 85s，首版探针 75s 等待超时，放宽到 150s 后稳定捕获 `Director::StartScenarioExit`/`Director::FinishScenarioExit`（`OUTRO_TICK t=85`）。
- 旧版 `attr_rescue_vehicle` 虽然 VMF 顶面 489 只计划覆盖 z=463/483 地面，但 `CFuncNavAttributeRegion::InputApplyNavAttributes` 用的是 **NAV 区整体 AABB + `areaExtent.hi.z += 1`** 判重叠；卡车上方 483→501 的斜坡区（12653/12637）与环带边缘大块街面区（699/895/13041/1271/1272 等）被误标 `0x8000`。`GetRescueVehicleArea()` 按“离开救援区的最深 parent 链”选取最深救援区，在实测中选中了车顶/环外方向的救援区，导致 BOT 在 `SurvivorLegsEnterRescueVehicle` 沿 72 跳屋顶绕行路线远走而不进 `TruckCheck` 环带。R679 最终修复：把救援区顶面压到 482（低于 483 起坡区）并将 xy 内缩，仅保留 9 个 z=463 且中心都在 `TruckCheck` 环带内的平地救援区；该结论已由 `static_audit_r679.py` 的 `nav_rescue_0x8000_safe_ring_ge_8` 与实机探针复核。

## 3. 数字与来源

| 事实 | 数值/结论 | 来源 |
|---|---|---|
| 终局屋 SPAWN_FINALE 区 | `trigger_finale` + 1 个 `attr_finale_room(0x40)`；R679 扩为 `[ex-900,ey-900,z0]–[ex+240,ey+900,z0+600]` | `coord2map.mjs` R679 生成器；VMF 静态审计 |
| 官方 chopper 登车脚本半径 | 250u | `rescue_helicopter.nut:99` |
| 官方 outtro 延迟 | 7s | `rescue_helicopter_group.nut:556-566` |
| 我方 outtro 延迟 | 12.5s | VMF `FinaleBoardRelay` 输出；`r679_finale_flow_probe.py` |
| 官方 finale 阶段延迟默认 | 5s | `director_finale_stage_delay "5"` |
| 官方 finale panic 波数默认 | 2 | `director_finale_panic_waves "2"` |
| 玩家 use 半径 / z 容差 | 96u / 0.82 | `baseplayer_shared.cpp` convar |
| 源码事实审计命中 | 90/90 | `_r679_study/audit_finale_r679.json` |

> 说明：上表“我方 outtro 延迟/救援区修复”是 R679 本轮代码与实测口径；源码常量来自 2009 泄露源码与本地 SDK 实例，不代表线上 2026 server.dll 的全部实现细节；实机行为以 `r679_finale_flow_probe` 控制台日志为准。
