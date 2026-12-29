# R674：city_c1 3 BOT 终点门廊“拥堵”定位、探针修复与三次复测报告

- 日期：2026-12-29（自动巡航轮次，本机 Windows）
- 范围：`city_c1` 3 BOT 整关走图探针修复与 3 次正式复测 + 1 次单 BOT 回归；只读学习线 1 条。
- 性质：**测试探针修复与实机验证轮**；**未改正式 VMF/BSP/NAV/VPK/生成器代码**，未重编译、未重打包。
- 统计口径：全部数字来自 `_r674_work/logs/` 机器产物与 `reports/r674_3bot_finale_intermission_stats.json`（下文简称 `stats`）。

## 0. 用户要求 / 主代理裁定 / 子代理建议（区分口径）

- **用户要求（QUEUE R674）**：① 先改测试探针排除单点 `CommandABot` 并发局限（每 BOT 独立子目标/局部绕障或 `sb_stop` 错峰）；② `city_c1` 3 BOT 至少复跑 3 次，验收 `3/3` 完成、`stall_warn=0`、`teleports=0`、`script_errors=[]`、门保持 `opened=1`；③ 仍失败才量化门廊净宽并考虑改几何/全链重建；④ 报告+统计+隐私复扫+本地提交（不 push）+至少一条只读学习线。
- **主代理裁定**：
  1. **R673 的 3 BOT“门廊拥堵”结论撤回并改判**：真正根因是探针未禁用地图自带 `FinaleTrigger→…→FinaleEnd(game_end)` 结束链；首只 BOT 进安全屋触发 `GoToIntermission`，全场被冻结，后队 BOT 只是被冻在不同位置。门廊/56u 门/NAV 均无死路，**不改正式地图几何、不改生成器**。
  2. **探针修复**：控制台 `ent_fire` 禁用结束链并监测 `Going to intermission`（出现即整轮判失败）；过门 waypoint 从门铰链改为门洞中心（+28u）；3 BOT 门点分配独立横向槽位 0/±6u；门线判据收紧为 `|dx|≤12u`、真实跨门线、`z≥430`；停滞时增加局部绕障子目标与 `TraceLine` 诊断。
  3. **验收结论**：最终探针 3 BOT 连续 3 次全 PASS（`final_S1/S2/S3`），单 BOT 回归 PASS（`final_b1`）；R674 判 **DONE**。
  4. **新发现转入后续**：`FinaleTrigger` 结束链在独立图/战役图真实玩法中的触发条件需单独审计，新增 **R675 READY**（不阻塞 R674）。
- **子代理建议（只读学习线 `o_000S6JyBiVO`）**：报告 `reports/r674_study_3bot_finale_intermission.md`（375 行/38,995 B）独立复核：
  - R673 多 BOT 失败第一根因是 `FinaleTrigger→FinaleRelay→TruckCheck/TruckEngine→FinaleRelay2→FinaleEnd(game_end)→intermission`（信心 9.5/10）；R673 7 次日志均在首 BOT 进安全屋后出现 `Going to intermission...`；
  - `13914/462/12650/1598` 均可达 `area 304`，`s4` 的 bot1 已过门在门内 `1598` 被冻（9.5/10）；
  - 默认 `z_avoidteammates=1` 下幸存者/BOT 间无物理碰撞，DebugApproach 无队友阻挡/让行（9/10）；56u 门洞净宽、32u hull 单列可通过（9.5/10）；
  - `CommandABot` 返回 true 不代表到达、重发会重建 legs/路径（9/10）；`sb_unstick=1` 会传送破坏几何证明，必须保持 0（9/10）；
  - `ReturnBlock/ReturnNav/MapDirector` 当前因输入名/目标名不匹配未生效，**不能盲修**（9/10）；
  - 低信心未实测项：固定 stagger=1.0s 保证视觉门距 **6.5/10（<7）**；`z_avoidteammates=0` 物理碰撞压力 **6.0/10（<7）**。

## 1. R673 失败根因改判：结束链触发 intermission 全局冻结

### 1.1 决定性的日志对照（`stats.r673_intermission_audit` / `stats.r674_runs`）

| 轮次 | 探针状态 | `ok` | 完成 BOT（最少/71） | `Going to intermission` 次数 |
|---|---|---:|---:|---:|
| R673 b1（单 BOT） | 未禁 FinaleTrigger | true | 71 | **1** |
| R673 b1_loose | 未禁 FinaleTrigger | true | 71 | **1** |
| R673 b3_attempt1 | 未禁 FinaleTrigger | false | 66 | **1** |
| R673 b3_v2 | 未禁 FinaleTrigger | false | 67 | **1** |
| R673 b3_v3_same_start | 未禁 FinaleTrigger | false | 67 | **1** |
| R673 b3_s4（stagger=4s） | 未禁 FinaleTrigger | false | 67 | **1** |
| R674 centeronly | 只修门洞中心，未禁结束链 | false | 63 | **1** |
| R674 fix_finale_test | 仅 VScript `EntFire("FinaleTrigger","Disable")`，未命中刷体 | false | 67 | **1** |
| R674 fix_finale_test2 | 加 console `ent_fire` 禁结束链 | **true** | **71** | **0** |
| R674 final_S1 / S2 / S3 | 最终探针（严格门线+全结束链禁用） | **true×3** | **71×3** | **0×3** |
| R674 final_b1（单 BOT 回归） | 最终探针 | **true** | **71** | **0** |

### 1.2 结束链与冻结机制（`stats.vmf_finale_chain`，只读解析 `city_c1.vmf`）

- `FinaleTrigger`（`trigger_multiple`，AABB `x3599.38..3791.38, y30.8..222.8, z420..548`）首名幸存者跨入 `y≥30.8`（进安全屋门内约 96u）即触发：
  `OnTrigger→FinaleRelay.Trigger`、`SurvivorPosForce.Trigger`、`SurvivorPosRelease.Trigger`。
- `FinaleRelay`（`logic_relay`）→ `TruckCheck.Enable` + `TruckEngine.Start`；`TruckEngine` 出生 AABB `x4039.38..4071.38, y110.8..142.8` 已在 `TruckCheck` 触发盒 `x3959.38..4151.38, y62.8..190.8` 内 → `OnStartTouch→FinaleRelay2.Trigger→FinaleEnd(game_end).EndGame` → `EndMultiplayerGame()` → `GoToIntermission`（学习线源码定位 `maprules.cpp:217-244`）。
- intermission 后 BOT 以摩擦力在 0.3–0.6s 内滑停（`survivorbot.cpp:1161-1184` 的 `FL_FROZEN` 零 usercmd 分支），与 R673 日志中后队停在 `13914/462/3932/12650/1598` 等互不相关位置、速度衰减到 0 完全吻合；不是四处 NAV 卡点，也不是 56u 门被堵。
- `ReturnBlock`（`func_brush`，AABB `x2991.38..4399.38, y-577.2..830.8, z420..580`）与 `ReturnNav`（`func_nav_blocker` 同 AABB）的 `SolidityOn`/`Enable` 输入名与 L4D2 类不匹配，当前是无效惰性实体；`MapDirector` 目标名也不存在。本轮**未改**这些实体，避免引入全图实心阻挡/传送。
- `sb_stop 0; sb_unstick 0; sb_enforce_proximity_range 100000; sb_debug_apoproach_wait_time 60; director_stop; director_no_specials 1; director_no_bosses 1; z_common_limit 0; sv_infected_ceda_vomitspawn 0` 沿用 R673 防污染基线；`sb_unstick=0` 保证无传送作弊。

## 2. R674 探针改进清单（全中文注释，保留在 `_r674_work/`，未入库）

1. **禁用结束链并硬门禁 intermission**（`r674_walk_probe.nut.tmpl`）：
   - READY 时执行 `SendToConsole` 的 `ent_fire FinaleTrigger disable`、`TruckCheck disable`、`FinaleRelay disable`、`FinaleRelay2 disable`、`FinaleEnd kill`、`SurvivorPosForce/Release disable`、`ReturnBlock/ReturnNav disable`，并辅以 `EntFire`/句柄 Kill；日志 `R674_WALK_TRIGGERS_DISABLED tm_total=2 relays=3 entfire_name=1 console_entfire=1 endchain_disable=1`。
   - `r674_walk_probe.py` 解析器新增 `intermission_seen`：控制台出现 `Going to intermission` 即 `ok=false`，把环境冻结与 BOT 卡点彻底分离。最终三次正式轮均为 `intermission_seen=false`。
2. **过门点从铰链改为门洞中心**（`scripts/make_walk_waypoints_r674.py`）：
   - R673 的 `door_end_cross` 用了实体原点（铰链/左门框内 4u）`x=3667.38`；实际门洞净宽 56u（`x3667.38..3723.38`），中心 `x=3695.38`（与 `info_landmark/info_changelevel` 中线一致）。
   - R674 按门 yaw 计算门洞中心：`hinge + (-sin yaw, cos yaw)×28u`；起点门 `(-1161.86,-688.58)→(-1133.86,-688.58)`，终点门 `(3667.38,-65.2)→(3695.38,-65.2)`。
   - 路线仍为 71 waypoint / 69 NAV area / `path_area_len=5,859.3u`、最大边高差 9.0u，未改变主路线拓扑。
3. **每 BOT 独立子目标与局部绕障回退**：
   - 门线 waypoint 给 bot0/bot1/bot2 分配横向槽位 `0/−6/+6u`（门洞 56u、32u hull 下仍留净空）；
   - 停滞 >2.2s 时不再只重发同一点，先发“目标方向 12u + 垂直侧移 24u”的左右交替局部绕障子目标，1.2s 后回主目标，并记录 `R674_WALK_DETOUR`；停滞告警时用 `TraceLine` 记录命中类/坐标；最终三次正式轮 `detour_count=0`（无停滞，未触发回退）。
4. **收紧门线判据**：
   - R673 `|dx|≤90` 过宽（学习线指出 `attempt1` 在 `y=-95.26,z420,area13914` 被误计过门）；R674 改为：必须真实跨过 `y` 门线 ±2u、`|x−门洞中心|≤12u`（32u hull 全在 56u 门洞内的中心区间 `[3683.38,3707.38]`）、脚底 `z≥430`。
   - 最终三次正式轮 9 只 BOT 实测 `door_end_cross` x 全部落在 `3687.10..3705.51`、`y≥-67.01`、`z=440.03`（`stats.r674_runs.final_S*.door_end_cross`）。

## 3. R674 实机结果

### 3.1 最终探针 3 BOT 正式复测（`stats.r674_runs.final_S1/S2/S3`）

| 指标 | final_S1 | final_S2 | final_S3 | 判定 |
|---|---|---|---|---|
| 结果 | `ok=true` | `ok=true` | `ok=true` | **3/3 PASS** |
| 完成 BOT | 3/3（各 71/71） | 3/3（各 71/71） | 3/3（各 71/71） | PASS |
| 游戏内耗时（`done time`） | 43.8 s | 46.6 s | 53.0 s | PASS |
| driver 耗时（含加载/收尾） | 62.5 s | 65.0 s | 71.3 s | — |
| 过起点门（bot0/1/2） | 1.8 / 2.7 / 2.3 s | 1.8 / 2.7 / 2.3 s | 1.8 / 2.7 / 2.3 s | PASS |
| 过终点门（bot0/1/2） | 40.0 / 39.2 / 40.5 s | 41.1 / 37.8 / 43.2 s | 37.4 / 49.7 / 40.5 s | PASS |
| GOAL_ENTER（inside/near） | 3/3 全 1/1 | 3/3 全 1/1 | 3/3 全 1/1 | PASS |
| `stall_warns` | 0 | 0 | 0 | PASS |
| `teleports` / `script_errors` | 0 / 0 | 0 / 0 | 0 / 0 | PASS |
| `intermission_seen` | false | false | false | PASS |
| 门状态（起/终点） | `opened=1`×2 | `opened=1`×2 | `opened=1`×2 | PASS |
| 3s 后最小 BOT 间距 / `<32u` 接触事件 | 13.49u / 23 | 20.44u / 14 | 11.93u / 19 | 仅记录 |
| 局部绕障触发次数 | 0 | 0 | 0 | — |

- 三次正式轮均为 3 BOT **同起（stagger=0）最坏压力**，无错峰、无传送、无杀感染者、无道具作弊；`infected_killed=0`。
- 默认 `z_avoidteammates=1` 下 BOT 间允许重叠（3s 后最小间距 11.93–20.44u、接触事件 14–23 次均未阻塞），与学习线“无物理碰撞、无需为功能验收加错峰”的结论一致。
- 单 BOT 回归 `final_b1`：`ok=true`、71/71、游戏内 39.5s、过起点门 1.9s / 终点门 35.9s、`stall=0/teleport=0/script_errors=[]/intermission_seen=false`。

### 3.2 探索轮记录（证明修复的因果性）

| 轮次 | 探针改动 | 结果 | 关键现象 |
|---|---|---|---|
| `centeronly_fail` | 只改门洞中心 | FAIL | bot0 完成，bot1/2 停在 3932/462，`Going to intermission`=1 |
| `fix_finale_test_fail` | VScript `EntFire("FinaleTrigger","Disable")`（未命中刷体） | FAIL | bot1/2 停在 462/13914，`Going to intermission`=1 |
| `fix_finale_test2_pass` | 加 `SendToConsole("ent_fire FinaleTrigger disable")` | **PASS** | 3/3 完成、44.7s、intermission=0 |
| `early_R1/R2/R3` | 加 relay 禁用/门槽位/绕障回退（旧宽门线） | **PASS×3** | 45.2/46.6/47.1s，intermission=0 |
| `final_S1/S2/S3` | 再加严格门线 + 完整结束链禁用 + intermission 硬门禁 | **PASS×3** | 见 §3.1 |

## 4. 对生成器/后续工作的结论

1. **不改正式地图几何**：R674 通过后，门洞 56u、两级 10u 台阶、NAV `13914/462/12650/1598` 均无问题，不需要加宽或清障；`city_c1` BSP/NAV/VPK 未改，未重建。
2. **R673 报告第 4 节需按本报告改判**：R673“3 BOT 门廊拥堵 FAIL”是探针未禁结束链造成的假象，不是多 BOT 拥堵；R673 报告原文保留作历史记录，本报告作为后续更正依据。
3. **新增 R675 READY（真实战役结束链审计，P2）**：学习线发现独立图 `FinaleTrigger` 在首名幸存者进安全屋即触发 `game_end→intermission`；需在真实 `city_campaign.vpk` 的 `city_c1/c2` 实机验证是否会被提前结算（R634 历史 smoke 只覆盖换关链路），若确认为缺陷则修生成器/任务脚本并全链回归；若战役任务脚本已抑制则记录证据并关闭。真实战役影响未实测，信心 **6.5/10（<7）**。
4. **未做项**：`z_avoidteammates=0` 物理碰撞压力、事件门控错峰（学习线建议 T2–T4）未做；本项 `city_c1` 默认规则功能验收已 PASS，留作后续可选（信心 6.0/10 <7）。不改动处于惰性状态的 `ReturnBlock/ReturnNav/MapDirector`。

## 5. 只读学习线

- 归档报告：`reports/r674_study_3bot_finale_intermission.md`（375 行 / 38,995 B，隐私扫描 0 命中）；
- 原始学习目录 `D:\L4D2_Work\_r674_study\`：`sources_r674.json`（32 条来源，31,017 B）、`nav_area_audit_r674.json`、`positions_analysis_r674.json`、`r673_evidence_r674.json`、`vmf_door_geometry_r674.json` 及 4 个复算脚本；未启动游戏、未编译、未改仓库/STATE/QUEUE/锁。
- 关键数字：R673 全部 6 份控制台（含单 BOT）均有 1 次 `Going to intermission...`；`13914/462/12650/1598` 均可双向到达 `area 304`；门洞净宽 56u（`x3667.38..3723.38`）、台阶 56×32×10u、幸存者 hull 32×71u；整体信心 **9.0/10**。

## 6. 变更、验证来源、隐私与提交

- **正式仓库代码变更**：无（未改 `tool/` 生成器、VMF/BSP/NAV/VPK）。
- **本轮新增提交文件**（本地提交，不 push；既有 27 个未跟踪 navgen/r148 JSON 不带入）：
  - `reports/r674_3bot_finale_intermission.md`（本文件）
  - `reports/r674_3bot_finale_intermission_stats.json`（63,557 B）
  - `reports/r674_study_3bot_finale_intermission.md`
- **测试侧脚本（保留在 `_r674_work/`，未入库，均带中文注释）**：`scripts/make_walk_waypoints_r674.py`、`scripts/build_stats_r674.py`、`r674_walk_probe.py`、`r674_walk_probe.nut.tmpl`；路线 `waypoints_city_c1_r674.json`（71 点）。
- **验证来源**：
  - `_r674_work/logs/walk_r674_city_c1_b3_finalS{1,2,3}.json` 及对应 `_console.log`（最终三次 3 BOT 正式轮）
  - `_r674_work/logs/walk_r674_city_c1_b1_finalS.json` 及 `_console.log`（单 BOT 回归）
  - `_r674_work/logs/walk_r674_city_c1_b3_{centeronly,fix_finale_test,fix_finale_test2}.json`（探索轮因果对照）
  - `_r674_work/logs/walk_r674_city_c1_b3_{R1,R2,R3}.json`（严格门线前三次 PASS 对照）
  - `_r673_work/logs/walk_r673_city_c1_*.json` / `*_console.log`（R673 原失败日志）
  - `reports/r674_3bot_finale_intermission_stats.json`（上述机器结果/VMF 链/学习文件哈希汇总）
  - `_r674_work/logs/privacy_scan_r674.json`（3 文件 0 命中，clean=true）
- **现场清理**：游戏目录无 `_r674_walk.bsp/.nav`、`r674_walk_probe.nut` 残留；`addons` 保持 13 条目；无 `left4dead2/vbsp/vvis/vrad/hl2` 残留进程；探针临时文件已归档到 `_r674_work/walk_probe_archive/`。

## 7. 信心指数

| 项 | 信心 | 说明 |
|---|---:|---|
| R673 3 BOT 失败根因 = `FinaleTrigger→game_end→intermission` 全局冻结 | **9.5/10** | VMF 接线、6 份 R673 日志、R674 前 3 轮 intermission=1/后 3 轮 0、3/3 PASS 因果闭环 |
| R674 最终探针 3 BOT 连续 3 次 PASS（严格门线） | **9.5/10** | 3 次独立实机，均 71/71、0 停滞/0 传送/0 脚本错误、intermission=false |
| 门洞 56u/台阶/NAV 主路线可通行，无需改几何 | **9.2/10** | 3 BOT×3 + 单 BOT + 学习线几何实测 |
| `FinaleTrigger` 在真实 campaign VPK 的玩法影响 | **6.5/10（<7）** | 仅独立测试图实证，真实战役任务脚本是否抑制未测，转 R675 |
| `z_avoidteammates=0` 物理碰撞压力与事件门控 | **6.0/10（<7）** | 未实机，仅学习线方案阶段 |
| **本轮总评** | **9.2/10** | 根因定位、探针修复、3 次复测、单 BOT 回归与只读学习均完成 |