# R674 学习报告：city_c1 3 BOT 终点门廊“拥堵”定位、机制研究与复测方案

- 日期：2026-12-29
- 性质：只读学习线（未启动游戏、未编译、未修改仓库/STATE/QUEUE/门禁锁/`_r673_work`）
- 研究输入：`D:\L4D2_Work\l4d2_src\l4d2_src-main`、`city_c1.vmf/.nav`、R673 走图日志与探针、公开 Valve Developer Community/社区资料
- 输出目录：`D:\L4D2_Work\_r674_study\`
- 配套来源 JSON：[`sources_r674.json`](./sources_r674.json)；复核数据：[`nav_area_audit_r674.json`](./nav_area_audit_r674.json)、[`positions_analysis_r674.json`](./positions_analysis_r674.json)、[`r673_evidence_r674.json`](./r673_evidence_r674.json)、[`vmf_door_geometry_r674.json`](./vmf_door_geometry_r674.json)
- 总体信心：**9.0/10**（核心定位有源码、VMF 接线、日志时间线三路互证；未实机复测部分单独标注 <7）

---

## 0. 结论摘要（先看这里）

1. **R673 多 BOT 失败的第一根因不是门廊拥堵，也不是 NAV 死路，而是地图自带 Finale 结束链把整局冻结了。**
   首只 BOT 进入安全屋内的 `FinaleTrigger` 后：`FinaleTrigger → FinaleRelay → Enable TruckCheck + Start TruckEngine → TruckCheck 的 OnStartTouch → FinaleRelay2 → FinaleEnd(game_end).EndGame → EndMultiplayerGame → Going to intermission...`。从首 BOT 进入触发区（y≥30.8）到 intermission 出现约 0.5–0.9 秒（s4：t=37.0 跨入、37.5–37.6 间出现 intermission；b3：t=37.3 跨入、37.9–38.2 间出现）；intermission 后全部 BOT 在 0.3–0.6 秒内速度衰减到 0，后队 BOT 只是被“冻在”各自当时的位置。证据：[S19] VMF 335496–336085；[S17] `maprules.cpp:217-244`；[S21] 7 个控制台日志全部在首 BOT `GOAL_ENTER` 后出现 `Going to intermission...`；[S22] 各 BOT 的最后运动采样均落在 37.9–40.0s（后队停在 37.9–38.5s）。**信心 9.5/10。**

2. **R673 被点名的 4 个“卡点”区域全部可达安全屋，且不是卡死点。**
   `13914 / 462 / 12650 / 1598` 在有向图与双向图上都能到达 `area 304`，无单向死路；`s4` 的 bot1 甚至已经穿过 56u 门，停在门内区域 `1598`（y=-29.27，门线 y=-65.2 以北 36u），是“进门后在转向途中被 intermission 冻住”，直接反证“门廊堵死”。[S20][S22] **信心 9.5/10。**

3. **L4D2 默认设置下，幸存者/幸存者 BOT 之间没有物理碰撞，DebugApproach 下也没有队友阻挡/让行。**
   `z_avoidteammates` 默认 1，`CTerrorPlayer::ShouldCollide` 对同队 Survivor 返回 false；`SurvivorBehavior::IsHindrance` 与 `SurvivorDebugApproach::IsHindrance` 都返回 `ANSWER_NO`；`PathFollower::Avoid` 用忽略 Actor 的追踪过滤器。结论：**56u 窄门在默认规则下不会产生引擎级多 BOT 排队或碰撞拥堵**，多 BOT 可以重叠通过；R673 中 `v3` 的 `min_pair_after3=6.16u`、起步阶段两两距离低至 3.42–8.11u，此时 BOT 仍在移动，也符合“可重叠”。[S08][S09][S02][S12][S13][S22][S29] **信心 9/10。**

4. **56u 是实测几何值，不是估算：门洞净宽 56.0u，单个 32u 宽 hull 可通过（左右总余量 24u，居中每侧 12u）。**
   VMF 左右门框立柱内表面 x=3667.38 与 3723.38，差 56.0u；门洞净高 104u（z440→544）；门外两级台阶各升高 10u（总 20u），台阶宽 56u、深 32u，10u 小于 NextBot 的 18u 台阶能力。[S19][S23][S11][S07] **信心 9.5/10。**

5. **R674 复测第一优先级必须是“拆掉结束链”，不是错峰/避让。**
   R673 中 `stagger=4.0s` 的 s4 仍失败：bot0 与 bot1 分别于 t=35.9 / 37.5 过门，bot0 在 37.4 触发安全屋结束链后，全场在 37.5–38.2 被冻结，bot2 还没到门。固定 4 秒错峰也无法避免，因为触发看的是“第一只到达”，不是“全部到达”。**信心 9.5/10。**

6. **地图模板存在三类“休眠地雷”（当前因接线错误未生效，但不能盲目修）：**
   - `ReturnBlock,SolidityOn`：`func_brush` 无 `SolidityOn` 输入（合法是 `Enable/Disable/Toggle`），当前未生效；其 AABB 覆盖 `x2991..4399, y-577..831, z420..580`，一旦修成合法输入会把安全屋、门廊和来路整片变实心。[S15][S19][S28]
   - `ReturnNav,Enable`：`func_nav_blocker` 无 `Enable` 输入（合法是 `BlockNav/UnblockNav`），当前未生效；AABB 同上，一旦修为 `BlockNav` 会封锁整片幸存者 NAV。[S16][S19][S27]
   - `MapDirector,ForceSurvivorPositions`：图中 `info_director` 的 targetname 是 `director`，不是 `MapDirector`，当前未命中；一旦改成命中，`ForceSurvivorPositions` 会把所有幸存者传送到 `info_survivor_position` 并锁定位置，破坏走图测试。[S18][S19]
   - 相反，**有效且正在工作的**是 `FinaleTrigger→…→FinaleEnd(game_end)`；它会让“任意一名幸存者进安全屋”就结束关卡。对 city_c1 这种战役第一关和多人合作都属于设计风险。[S19][S17]

7. **R673 探针自身还有 3 个会误导归因的缺陷：**
   - 只禁用了 `trigger_changelevel` 和不存在的 `finale_end_trigger`，没有禁用真实结束链 `FinaleTrigger/TruckCheck/FinaleRelay2/FinaleEnd`。[S24]
   - `door_end_cross` 的 waypoint x=3667.38 是门铰链/左门洞边而非门洞中心 3695.38；门线判定 `|dx|<=90` 过宽，`attempt1` 甚至把 bot0 在 `y=-95.26、z=420、area13914` 判成了 door_end_cross（距门点 34.76u，疑似走 48u 通用半径分支）。[S24][S32][S21]
   - 停滞判据 `last_move_t` 只在单帧位移 >20u 时刷新，对减速/转向会误计时；R673 的 12s `STALL_WARN` 全部发生在冻结之后。[S24][S22]

**一句话给主代理：** R673 “3 BOT 终点门廊拥堵”应改判为 **“首 BOT 进门触发 Finale 结束链导致 intermission 全局冻结，后队被冻在四个不同位置”**；门和门廊本身可通行，默认规则下多 BOT 也不存在物理拥堵。R674 先禁用结束链、修正门线/停滞判据，再跑 worst-case 同起与事件门控错峰复测。

---

## 1. R673 失败证据链（可复核时间线）

### 1.1 全部 7 轮都在首 BOT 到安全屋后进入 intermission

| 轮次 | 配置/结果（JSON） | 首 BOT 关键事件 | intermission 行 | 结论 |
|---|---|---|---|---|
| `b1` | 1 BOT，ok=true | t=39.4 `GOAL_ENTER`，t=40.9 done | L478（39.4 的 POS 后、39.7 前） | 单 BOT 同样触发 intermission，但已在终点内，探针仍判成功 |
| `b1_loose` | 1 BOT，ok=true | t=38.1 `GOAL_ENTER`，t=39.6 done | L456 | 同上 |
| `b3_attempt1` | 配置异常：JSON `bots=1`，控制台 `target_bots=1 bots_found=3`，ok=false | t=37.6 `GOAL_ENTER` | L1188 | 3 只实际都动了，后两只停在 13914 |
| `b3` | 3 BOT，ok=false | t=37.9 `GOAL_ENTER` | L1227 | 后两只停在 13914 / 462 |
| `b3_v2` | 3 BOT，ok=false | t=38.5 `GOAL_ENTER` | L1213 | 后两只停在 462 / 12650 |
| `b3_s4` | 3 BOT，`stagger=4.0s`，ok=false | t=37.4 `GOAL_ENTER` | L1225 | bot1 已过门停在 1598；bot2 停在 462 |
| `b3_v3_same_start` | 3 BOT，ok=false | t=37.9 `GOAL_ENTER` | L1227 | 同 `b3` |

来源：[S21] `r673_evidence_r674.json`（含各日志行号、intermission 前后 POS 原文）；[S31] 各轮结果 JSON。

### 1.2 VMF 中真实存在的结束链

```text
FinaleTrigger (trigger_multiple, AABB x3599.38..3791.38, y30.8..222.8, z420..548)
  OnTrigger -> FinaleRelay,Trigger            (延迟 0)
  OnTrigger -> SurvivorPosForce,Trigger       (延迟 0；目标 MapDirector 不存在，当前落空)
  OnTrigger -> SurvivorPosRelease,Trigger     (延迟 0.01；目标 MapDirector 不存在，当前落空)

FinaleRelay (logic_relay)
  OnTrigger -> TruckProp,Enable
  OnTrigger -> TruckCheck,Enable
  OnTrigger -> TruckEngine,Start
  OnTrigger -> ReturnBlock,SolidityOn         (非法输入，落空)
  OnTrigger -> ReturnNav,Enable               (非法输入，落空)

TruckCheck (trigger_multiple, StartDisabled=1, AABB x3959..4151, y62..190, z404..548)
  OnStartTouch -> FinaleRelay2,Trigger

TruckEngine (func_train, 出生 AABB x4039.38..4071.38, y110.8..142.8, z420..436)
  —— 出生包围盒本身就在 TruckCheck AABB 内；Enable 后被触碰即触发 OnStartTouch。
  —— 同时卡车沿 TruckPath01..06 以 300u/s 前进，TruckPath06 的 OnPass 也接 FinaleRelay2。

FinaleRelay2 (logic_relay)
  OnTrigger -> FinaleEnd,EndGame

FinaleEnd (game_end)
  Input EndGame -> g_pGameRules->EndMultiplayerGame() -> intermission
```

- 触发区 `FinaleTrigger` 的 y 起点只有 30.8，即门内约 96u（门线 y=-65.2）；首 BOT 跨过 y=30.8 即触发，无需到达最终 goal（y≈206）。
- `TruckCheck` 在启用瞬间已包含 `TruckEngine` 出生盒，因此不必等 0.4s 卡车开到 Path06，通常 0.1–0.3s 内就会 `OnStartTouch`；即使 Trigger 没触发，0.42s 后 Path06 的 `OnPass` 也会补触发。
- 与日志吻合：s4 首 BOT 在 t=37.0 位于 y=56.99（已越过 30.8），intermission 夹在 t=37.5 与 37.6 的 POS 之间；总延迟 <0.8s。
- 来源：[S19] VMF 335496–336085、336437；[S17] `maprules.cpp:217-244`；[S21] s4 日志行号 1216/1221/1225。

### 1.3 “全球冻结”的源码机制与速度衰减

- `SurvivorBot::PhysicsSimulate`（[S07] `survivorbot.cpp:1160-1184`）在 `GetPlayerPositionEntity()!=NULL`、`sb_stop`、`nb_stop`、`FL_FROZEN` 任一成立时停止 AI，并每帧塞入 `forward=0/strafe=0` 的 usercmd 后 return。
- intermission 使玩家进入冻结状态（对应 `FL_FROZEN` 等冻结路径）；BOT 不会瞬间速度归零，而是按物理摩擦在 0.3–0.6s 内滑停——与 R673 日志完全一致：
  - s4 t=37.6：bot1 `vx=36.29, vy=113.83`（约 119u/s）；bot2 `vx=51.77, vy=-122.89`（约 133u/s）；bot0 `vx=-20.47, vy=122.42`（约 124u/s）。t=37.9 三只均降到 20–50u/s 量级（bot1 17u/s、bot2 25u/s）；t=38.2 三只全部 `vx=vy=0`。
  - b3 t=37.9：bot1 `(vx=109.43, vy=-67.52)`、bot2 `(vx=139.45, vy=-35.10)` 仍在跑；intermission 后 38.2 降到 45–81u/s（bot0 80.8、bot1 49.6、bot2 45.1），38.5 全部 0。
- 因此 `STALL_WARN` 的 12.1s 不是“引擎发现卡住”，而是探针在全局冻结后累计到 12s；`sb_unstick=0` 又保证了没有传送干扰。[S24][S22]

---

## 2. 四个“卡点”区域逐项复核

| 区域 | 几何/中心（NAV） | 出现轮次与冻结位置 | 到 304 的路径 | 复核结论 |
|---|---|---|---|---|
| `13914` | 75×50u，x3575..3650，y-125..-75，z420.03，中心 (3612.5,-100)；属性空 | `attempt1` bot1 (3649.91,-89.23,420.03)、bot2 (3630.14,-121.49,420.03)；`b3/v3` bot1 (3649.91,-110.61,420.03) | `[13914,12630,12645,12644,12643,304]`（双向可达） | 门廊外平台，不是死路；冻结前两只速度仍约 130/165u/s，属途中被冻 |
| `462` | 175×200u，x3550..3725，y-325..-125，z420.03，中心 (3637.5,-225) | `b3/v3` bot2 (3698.24,-164.84,420.03)；`s4` bot2 (3657.99,-156.16,420.03)；`v2` bot2 (3687.46,-137.95,420.03) | `[462,12646,12645,12644,12643,304]`（双向可达） | 台阶前地坪；`s4` 冻结前有约 2s 在 `13914↔462` 间寻路抖动，但冻结瞬间仍以约 25u/s 移动，不是永久卡死 |
| `12650` | 25×25u，x3700..3725，y-100..-75，z430..420 斜面（中心 z425.03，实际是 56u 台阶东半 + 边缘地面），无属性 | `v2` bot1 (3703.62,-92.62,430.03) | `[12650,12645,12644,12643,304]`（双向可达） | 位于 56u 台阶东侧，已上到 z430；x=3703.62 时 hull 右边 3719.62 < 右门框 3723.38（余量 3.8u），仍在合法通道内；被 intermission 冻在台阶上 |
| `1598` | 75×75u，x3700..3775，y-50..25，z440.03，中心 (3737.5,-12.5) | `s4` bot1 (3700.92,-29.27,440.03) | `[1598,304]`（双向可达） | **门内区域**，在门线以北 36u；bot1 于 t=37.5 在 x=3692.92 穿门，t=37.6 到 12643，t=37.9 滑入 1598；是“已过门后被冻”，直接证明 56u 门可多 BOT 通过 |

- 补充：`s4` 的 bot0 于 t=35.9 在 (3686.3,-59.2,440) 过门，bot1 于 t=37.5 在 (3692.92,-54.37,440) 过门；两次过门 x 都落在 hull 完全在门洞内的安全区间 `[3683.38,3707.38]`（门洞中心 3695.38 ±12u）。同一轮两只 BOT 成功过门后才发生冻结；bot2 还没轮到门就被冻结。
- 来源：[S20] 各 area 中心/包围盒/可达路径；[S22] 各 BOT stall 位置与轨迹；[S21] 控制台 WP_REACH 与 intermission 顺序；[S23] 门框/台阶尺寸。

### 2.1 为什么会出现“四地同时卡点”的表象

1. 第一只 BOT 进安全屋触发结束链，intermission 对**全场所有玩家/BOT**生效；
2. 各 BOT 因起步时间、速度、路线抖动不同，被冻结时恰好分布在不同区域：先头已进门（1598）、中间在 12650/462、后队还在 13914；
3. 探针用“12s 无 >20u 单帧位移”统一报 `STALL_WARN`，于是四个不同位置同时被标成“卡点”，但全部是同一全局事件的后遗症，不是四处独立 NAV 故障。

---

## 3. R673 复测协议/探针缺陷清单（建议 R674 修正）

| 缺陷 | 证据 | 影响 | 建议 |
|---|---|---|---|
| 未禁真实结束链 | 探针只 `EntFire("finale_end_trigger","Disable")` 和清 `trigger_changelevel`（[S24] 285-290） | 首 BOT 进门直接 intermission，多 BOT 永远测不到后队 | 进入地图/ready 前禁用 `FinaleTrigger`、`TruckCheck`、`FinaleRelay`、`FinaleRelay2`，并 `Kill` `FinaleEnd`；日志记录每个实体处理结果 |
| 门点设在铰链 | waypoint 67 x=3667.38 = 门框内沿/左铰链，而门洞中心 x=3695.38（[S32][S23]） | 目标偏向左侧门框，单人通过时余量不均，增加擦框与转向风险 | 把 door_end_cross 改为 (3695.38,-65.2,440) 或门内点 (3695.38,-60,440) |
| 门线判定过宽/误判 | 条件 `bpos.y >= wcur.y-2 && |dx|<=90`（[S24] 455-456）；`attempt1` bot0 在 y=-95.26,z420,area13914 被判 door_end_cross（[S21]） | 没真正过门也能记为过门，失效验收 | 必须 `y>= -67.2 && z>=430 && x∈[3683.38,3707.38]`（hull 全在门洞内；至少也要 x∈[3667.38,3723.38]） |
| 停滞判据单帧 >20u | 414 行仅当单帧位移 >20u 刷新 `last_move_t`（[S24]） | 减速、转向、擦墙时（<200u/s）会误计停滞；可能误触发 4s 重发/12s 告警 | 改为 1.0s 窗口位移 >=20u 重置，或按路径游标/区域进展判定；2s 无进展才算真停滞 |
| intermission 无断言 | 探针不把 `Going to intermission` 当失败信号 | 环境冻结被误报为 NAV stall | 监测控制台行或 `IsInIntermission` 类状态；期间出现 intermission 立即标记 `env_aborted_intermission` |
| 固定错峰不足 | `s4 stagger=4.0s` 仍失败；bot0/bot1 过门只差 1.6s（[S31][S21]） | 误以为错峰已覆盖拥堵 | 先禁用结束链；如需保证门线串行，改用“上一只过门后再放行”的事件门控 |
| `attempt1` 配置错配 | JSON bots=1 / console target_bots=1 / bots_found=3（[S31][S21]） | 轮次配置不可比 | 探针启动断言 `target_bots == bots_found == 3`，不一致直接中止 |

---

## 4. 机制研究①：CommandABot / SurvivorDebugApproach / SurvivorLegsApproach

### 4.1 CommandABot 的并发与重发语义

- **单次调用路径**：`CommandABot({cmd=BOT_CMD_MOVE(1), pos=...})` → `Script_CommandABot` → 构造 `NextBotCmdFunctor` → 对指定 `bot`（`pBot->MyNextBotPointer()`）同步调用 `OnCommandApproach(pos)`；若 `target` 存在则先 `vPos += target->GetAbsOrigin()`。[S01]
- **不传 `bot` 等于广播**：`TheNextBots().ForEachBot(botcmd)`，所有 NextBots（含普通感染者/特感等）都会收到；多 BOT 测试必须显式传 `bot`，否则可能干扰非目标 BOT 或产生不可预期行为。[S01][S25]
- **返回值只代表语法有效/已派发**：`NextBotCmdFunctor::operator()` 无论 `bot==null`、无有效命令还是目标 bot 拒绝，都 `return true`；VDC 也注明 “Bots may still refuse the command even if it was valid”。因此探针的 `ok=1` 不能证明 BOT 接受、找到路径或正在移动；必须用位置/路径进展验收。[S01][S25]
- **并发语义**：每个 BOT 有独立行为栈/路径，没有全队命令队列、锁或协同；对 A、B、C 分别调用 `CommandABot` 互不阻塞，各自独立执行。引擎不会因为“同时收到同一点命令”而合并或排队。[S01][S02]
- **首次命令**：根行为 `SurvivorBehavior::OnCommandApproach` 返回 `TrySuspendFor(new SurvivorDebugApproach(pos), RESULT_CRITICAL)`，普通 AI 被挂起，直到 `BOT_CMD_RESET` 或 debug 行动结束。[S02]
- **重发命令**：当 `SurvivorDebugApproach` 已在栈顶时，再次 `BOT_CMD_MOVE` 会进入其 `OnCommandApproach`：`m_pos=pos` 并 `ChangeLegs(new SurvivorLegsApproach(pos))`，返回 `TryToSustain(RESULT_CRITICAL)`。即**覆盖目标并重建 legs 动作**，不是累加。[S02]
- **重发代价**：新 `SurvivorLegsApproach::OnStart` 会 `Invalidate` 路径并启动 2s forceRepath；`ComputePath` 自带 0.5s 最小重算间隔；频繁重发（<0.5–1s）会不断打断转向/重算，可能造成原地抖动。建议仅在真实停滞 ≥2s 后重发，重发冷却 ≥3s。[S03]
- **路径失败静默**：`SurvivorLegsApproach::Update` 在 `m_path.IsValid()` 为 false 时只调用 `ComputePath`，然后 `m_path.Update`；`Path::Compute` 失败不会向脚本抛错，BOT 原地不动但 `CommandABot` 早已返回 true。[S03][S01]

### 4.2 SurvivorDebugApproach 与 SurvivorLegsApproach 的差别

| 项 | SurvivorDebugApproach | SurvivorLegsApproach |
|---|---|---|
| 角色 | 行为栈顶动作，负责压住普通 AI、持有 `m_pos` | 腿部动作，负责算路/沿路 |
| 完成条件 | 距目标 <25u 后等待 `sb_debug_apoproach_wait_time`（源码默认 5s，VDC 同 5；R673 探针设为 60s 但到达半径 48u 先切点，所以几乎从不进入等待） | 不自行结束，由上层行为控制 |
| 重发 | 更新 `m_pos` + `ChangeLegs(new SurvivorLegsApproach(pos))` | 新实例 `OnStart` 清空路径、2s forceRepath；`ComputePath` 0.5s 节流 |
| 对队友阻挡 | `IsHindrance` 恒 `ANSWER_NO` | 无独立判断，跟随 PathFollower；`SurvivorBehavior::IsHindrance` 对同队也 NO |
| 速度/紧迫 | `ShouldHurry` 恒 `ANSWER_YES`（跑速） | 受 `me->GetPace()`（STOP 暂停、WALK 按走键）影响 |
| 结束清理 | `OnEnd` `PopLegsStack()` | 被 `ChangeLegs` 替换时删除旧动作 |

来源：[S02][S03][S24][S26]。

---

## 5. 机制研究②：SurvivorLocomotion 停顿、sb_stop/sb_unstick 对多 BOT 走图的影响

### 5.1 移动输出链

1. `SurvivorLegsApproach::Update` → `m_path.Update(me)`（PathFollower）→ 计算目标点并调用 `PlayerLocomotion::Approach()`。
2. `PlayerLocomotion::Approach` 以“视线方向 vs 目标方向”求 `ahead/side`，再按前后左右键（数字量，非速度直接赋值）；默认 `nb_player_move_direct=0`，不支持模拟量输出。也就是说 BOT 必须先朝目标方向看（AimHeadTowards），否则 `side` 只能左右修正，转向慢时会走出弧线。[S05]
3. `SurvivorLocomotion::Update` 汇总本帧所有 Approach；若 `m_approachCount>1` 且实际速度 ≤ `sb_locomotion_wait_threshold`（默认 10u/s），从运动转为静止时启动 2–3s `m_stopTimer`，期间直接 return，并 `ClearStuckStatus("Movement blended to a stop")`。[S04][S26]
   - 这是**潜在放大器**：它本意是“多个吸引源混合导致原地打转时停一下”，但在多 BOT 被队友/墙挤停时，若同帧叠加了多个 Approach 调用，会额外停 2–3s，并且清掉 StuckMonitor 的卡住计时，延迟/抑制 `OnStuck`。
   - R673 的 DebugApproach 每个 tick 基本只有 PathFollower 一次 Approach，且冻结前 BOT 在跑，所以 R673 的直接停止不是 m_stopTimer 造成；但复测时仍应监控该状态。

### 5.2 StuckMonitor 与 sb_unstick

- `STUCK_RADIUS=100u`；`escapeTime = 100 / (0.1*DesiredSpeed + 0.1)`。跑速 230u/s 时 `minMoveSpeed=23.1`，`escapeTime≈4.33s`；进入 stuck 后每 1s 再发一次 `OnStuck`。[S06]
- `SurvivorLegsApproach::OnStuck` → `me->ResolveStuckSituation(&m_path)`。[S03]
- `sb_unstick=1`（游戏默认，VDC 同）：`ResolveStuckSituation` 沿当前路径找第一个距当前位置 >50u 的 segment goal（最多 3 段），把它解父并传送过去；若没有则找 100u 内队友位置，传送到队友附近并清速度。这是正常游戏的防卡死安全网，但会**跳过门/台阶/窄道几何**，使走图测试失去证明力。[S07][S26]
- `sb_unstick=0`（R673 探针设置）：`ResolveStuckSituation` 首行直接 return；StuckMonitor 仍会检测并报 OnStuck，但不会恢复。若真卡住，就是永久停住，直到探针重发命令（而重发只重建路径，不改变世界碰撞/NAV 阻断）。[S07]

### 5.3 sb_stop/sb_move/nb_player_move/nb_stop 与冻结

- 源码/VDC 默认：`sb_stop 0`、`sb_move 1`、`sb_unstick 1`、`nb_player_move 1`、`nb_stop 0`。[S07][S26]
- `sb_stop 1` 或 `nb_stop 1`：`PhysicsSimulate` 走入 1161 分支，持续塞入零移动 usercmd 并跳过 AI；BOT 完全不走。**走图测试必须保持 0。**
- `sb_move 0`：`SurvivorBot::Update` 在行为更新后释放所有按键，PathFollower 按了也会被松开；必须保持 1。
- `nb_player_move 0`：禁止 NextBotPlayer 移动；必须保持 1。
- `FL_FROZEN`（intermission/冻结）与上述同路径：零 usercmd，有初速度时滑行至 0；这正好解释 R673 全场的减速停住。[S07]

### 5.4 R674 推荐固定 cvar 基线

| Cvar | 推荐值 | 目的 | 来源 |
|---|---|---|---|
| `sb_stop` | 0 | 不进入零指令分支 | [S07][S26] |
| `sb_move` | 1 | 允许 SurvivorBot 按键生效 | [S07][S26] |
| `nb_player_move` | 1 | 允许 NextBotPlayer 移动 | [S26] |
| `nb_stop` | 0 | 不停止 NextBots | [S26] |
| `sb_unstick` | 0 | 禁止传送作弊，保证走图几何可信 | [S07] |
| `sb_debug_apoproach_wait_time` | 60 | 防 25u 内 5s 原地等待（探针到达半径已提前切点，保留作保险） | [S02][S26] |
| `sb_locomotion_wait_threshold` | 10（默认） | 保持默认；如需减少停 2–3s 可 A/B 测 2–5，但需单独验证 | [S04][S26] |
| `z_avoidteammates` | 1（默认） | 功能验收用默认无碰撞；碰撞压力测试另开 `0` | [S08][S09][S29] |
| `nb_stuck_dump_threshold` | 4 | 可选：让引擎在 stall≥4s 时 dump debug，便于区分真卡点 | VDC L4DAC cvar 列表 |

---

## 6. 机制研究③：56u 窄门/门廊台阶与多 BOT 避让可行方案

### 6.1 几何实测与通过性

| 项目 | 数值 | 来源 |
|---|---|---|
| 门洞净宽 | **56.0u**（x 3667.38..3723.38） | [S23][S19] |
| 门框立柱 | 左 x3663.38..3667.38（4u）；右 x3723.38..3727.38（4u）；墙厚 y-73.2..-57.2（16u） | [S23] |
| 门洞净高 | 104u（室内地面 z440 → 门头 z544；门头板 z544..548） | [S23] |
| 幸存者站立 hull | 32u 宽 × 71u 高（x/y ±16，z 0..71） | [S11] |
| 单 hull 居中横向余量 | 总 24u，每侧 12u；hull 全在门洞内的中心 x 范围 = **[3683.38, 3707.38]** | 由 [S23][S11] 计算 |
| 门廊台阶 | solid id3634：宽 56u（x3667.38..3723.38）、深 32u（y-105.2..-73.2）、顶面 z430；室外 z420、室内 z440 → 两级 10u 上升 | [S23] |
| NextBot 台阶能力 | `GetStepHeight()=18`（`PlayerLocomotion` 构造函数），10u < 18u，无需跳 | [S07] 同目录 `nextbotplayerlocomotion.cpp` |
| NAV 台阶带 | 12630/12645/12644/12650 均为 25×25u 小区域，z 425/430/435/425 近似台阶/门槛斜面；属性均为空 | [S20] |
| 两台并排需求 | 2×32=64u > 56u，**物理上不能并排**；仅可单列或重叠 | 计算 [S11][S23] |

**结论**：56u 门对单个 BOT 是可通行的（R673 单 BOT 与 s4 两只都实际通过），台阶每级 10u 也在 18u 步高内；它不是 NAV 死路。[S20][S21][S23]

### 6.2 为什么默认规则下“多 BOT 拥堵”不会发生

- 默认 `z_avoidteammates=1`：`ShouldCollide` 对 TEAM_SURVIVOR 且移动 mask 不含 `CONTENTS_ZOMBIE` 时返回 false → 幸存者彼此可穿过/重叠。[S08][S09]
- `SurvivorBehavior::IsHindrance` 对同队 Survivor 固定 `ANSWER_NO`（注释 “friends never hinder us”）；`SurvivorDebugApproach::IsHindrance` 恒 `ANSWER_NO`。[S02]
- `PathFollower::FindBlocker` 因 `IsHindrance(IS_ANY_HINDRANCE_POSSIBLE)!=YES` 直接返回 NULL；`PathFollower::Avoid` 用 `NextBotTraversableTraceFilter`（忽略 Actors）只避世界几何。[S12][S13]
- R673 实测：`v3` 的 `min_pair_after3=6.16u`、`v2` 的 `20.00u`；各 3 BOT 轮在 t=0.5s 起步阶段两两距离低至 3.42–8.11u（s4 途中 t=36.0 仍有 19.36u），这些采样时 BOT 仍在运动，说明重叠不会导致互锁；只有 intermission 才让它们停。[S22][S21]

**因此：**
- **功能验收（默认规则）**：不需要为了“防拥堵”做任何避让/错峰；只要禁用结束链，3 BOT 同起也应全部通过，允许重叠。
- **视觉单列/未来碰撞压力**：如果要求“看起来像排队进门”或把 `z_avoidteammates` 设为 0 做物理压力测试，才需要脚本级协调，因为引擎在 DebugApproach 下不含队友避让。

### 6.3 可行方案（按推荐顺序）

#### 方案 A（必做）：先拆除结束链 + 复测协议修正
- Ready 前：
  - `EntFire("FinaleTrigger", "Disable")`（trigger_multiple 合法输入）[S14]
  - `EntFire("TruckCheck", "Disable")`（同上）
  - `EntFire("FinaleRelay", "Disable")`、`EntFire("FinaleRelay2", "Disable")`（logic_relay 支持 Disable；保险）
  - `EntFire("FinaleEnd", "Kill")`（game_end 无 Disable，直接移除最稳）[S17]
  - 记录 `FindByName`/控制台确认；若出现 `Going to intermission` 即判 `env_aborted_intermission`。
- 不要动 `MapDirector` 名字、不要“修” `ReturnBlock/ReturnNav` 输入名；当前无效反而安全，修了会引入全图硬阻挡/传送。[S15][S16][S18]
- 修正 door waypoint 到门洞中心 3695.38、门线判定加 x∈[3683.38,3707.38] 与 z≥430、停滞判定改 1s 窗口位移。[S23][S32][S24]

#### 方案 B：独立子目标/分道 staging（低复杂度、确定性强）
- 每只 BOT 分配不同 staging 点（在门廊外 `462` 地坪，y≈-145..-155，z420；462 区域 x3550..3725、y-325..-125，按 hull 半宽 16u 使整只 hull 落在区域内，中心 x 取 3679/3695.4/3708）：
  - bot0: (3679, -145, 420)
  - bot1: (3695.4, -155, 420)
  - bot2: (3708, -145, 420)
- 门洞中间点统一设 (3695.38, -65.2, 440)（或门内 5u：(3695.38,-60,440)），不再用铰链 3667.38。
- 门内接收点分散（hull 整只落在对应区域）：
  - bot0 → (3670, -30, 440)，区域 12643（x3525..3700,y-50..25，hull x3654..3686,y-46..-14）
  - bot1 → (3684, -30, 440)，区域 12643（hull x3668..3700,y-46..-14，贴东边但仍在界内）
  - bot2 → (3720, -30, 440)，区域 1598（x3700..3775,y-50..25，hull x3704..3736,y-46..-14）
  三点都在门内 y≥-30，避开 `FinaleTrigger` 起始 y=30.8（即使结束链未禁用也不触发；但推荐仍禁用）。
- 最终收束点也按 bot 分开到 `304` 内（304 为 x3525..3775,y25..300）：bot0 (3620,70,440)、bot1 (3650,95,440)、bot2 (3700,70,440)，减少终点同点竞争。
- 中间点到达半径 40–48u，门点用严格过线；每只 BOT 用同一路线但目标坐标错开，减少 25×25 NAV 小区域上的同点抖动。
- 验收：3 只全部拿到各自接收点并最终进 304；区域重复进出 ≤1 次。**信心 8.5/10。**

#### 方案 C：局部绕障/分道（门廊两条台阶带）
- 引擎 `PathFollower::Avoid` 已以 0.5s 周期对世界几何左右试探避障，门框/台阶本身不是问题；不建议为了门廊加 `PRECISE`（会关闭避障，需 A/B 验证，可能增加擦框）。[S12][S30]
- 可选分道（仅用于减少单点拥堵的观感/路线抖动，不是功能必需）：
  - 西侧 lane：13914 → 12630 中心 (3662.5,-87.5,425) → 12645 中心 (3687.5,-87.5,430) → 门中心 (3695.38,-65.2,440)
  - 东侧 lane：13914/462 → 12650 中心 (3712.5,-87.5,425) → 12644 中心 (3687.5,-62.5,435) → 门中心
  - `v2` 的 bot1 实际走通过 `12649→12650→12644`，说明东侧 NAV 路线可走；两条 lane 最后都在 12644/12643 汇合。[S20][S21]
- 注意：两条 lane 在门洞前都要收束到宽 56u 的单口，且默认无碰撞；分道只降低路径抖动，不产生物理互斥。**信心 8/10。**

#### 方案 D：错峰（固定延迟 vs 事件门控）
- 固定起步延迟：`stagger=1.0s` 起步简单，但 R673 `s4` 用 4.0s 仍让 bot0/bot1 过门只差 1.6s，因为路线耗时不均；固定延迟不能保证门线串行。[S31]
- **事件门控（推荐）**：设一个门廊外 staging 闸门（y≈-120）；bot i 满足以下条件才发第一段命令/进台阶：
  - 上一只 bot 已过门并完全离开门洞：`prev.y > -40`（离门线 25u，且大于 hull 半长 16u + 门框墙厚 16u 的安全余量），且 `now - prev_cross_t >= 0.6s`；
  - bot0 立即放行；bot1 等 bot0 过门；bot2 等 bot1 过门。
- 这样门线过口间隔由事件保证 ≥0.6s；按 220u/s 计算 0.6s 对应 132u 间距，远大于 32u hull，无重叠。**事件门控逻辑本身信心 8.5/10；0.6s 是否在所有帧率/AI 抖动下都足够，未实机验证，信心 6.5/10（<7，需 R674 实测确认，可先取 0.8–1.0s 更稳）。**

#### 方案 E：跟队/编队
- 原生 `SurvivorLegsApproach(CBaseEntity *leader)` 是 chase 路径（动态追队友），在 DebugApproach 下不是默认路线；且 chase 可能抄近路/绕过门洞，不适合作为几何验收。
- 脚本级“滞后 waypoint 跟随”更可控：bot k 的目标索引 = 领队当前 `idx - k`，领队过门后 follower 才推进到门点；配合方案 D 的事件门控即可。
- 自然游戏中的跟随/间距由 `SurvivorLegsStayClose`/`SurvivorCheckpointLeaving` 的邻近检测负责（它们用 50u 左右“bumping”判断模拟让路，因为幸存者本来不碰撞），不适用于 DebugApproach。[S10][S26] **信心 8/10。**

#### 方案 F（可选）：碰撞压力测试
- 独立一轮设 `z_avoidteammates 0`（cheat）开启物理碰撞，再用事件门控错峰。理论上门洞 56u < 64u，两 hull 不可能并排；若两只同时挤门，必然互推/卡住，需要门控或把门洞加宽到 ≥64u（舒适 ≥72u）。
- 该测试只用于验证“如果未来改引擎碰撞/做人类碰撞模组”的鲁棒性，不作为默认地图验收。**碰撞下的具体通过阈值未实机验证，信心 6/10（<7）。**

### 6.4 验收阈值建议（R674 可直接照此写断言）

#### A. 环境与协议（任一失败即整轮作废，不归因 BOT/NAV）
- Ready 后日志确认：`FinaleTrigger=disabled`、`TruckCheck=disabled`、`FinaleEnd=removed/disabled`；全程 console 不出现 `Going to intermission`（直到探针主动结束）。
- `sb_stop=0`、`sb_move=1`、`nb_player_move=1`、`nb_stop=0`、`sb_unstick=0`；`cheat=0`（无 SetOrigin/传送）；`target_bots == bots_found == 3`。
- 门点坐标/判定已按 S23 修正，不再出现 y<-67.2 的 door_end_cross 记录。

#### B. 功能通过（默认 `z_avoidteammates=1`，同起 worst-case 与错峰都适用）
| 指标 | 阈值 | 说明/来源 |
|---|---|---|
| 全部 BOT 到安全屋 | 3/3 只到达 `area 304`，`inside y>-57.2` 且 `dist_goal<220`（或更严 <120） | 沿用 R673 判定，[S24] |
| 完成时间 | 单只 ≤45s；3 BOT 同起 ≤55s；1s 错峰 ≤58s；事件门控 ≤60s | 单 BOT R673 39.6–40.9s，[S21] |
| 过门有效性 | 每只至少 1 次满足 `y∈[-67.2,-63.2]` 且 `x∈[3683.38,3707.38]`、`z∈[430,450]` | hull 全在 56u 门洞内，[S11][S23] |
| 真实停滞 | 1.0s 窗口位移 <15u 连续 >2.0s 记为 stall；单只累计 stall ≤1 次、单次 ≤2.0s；无引擎 `OnStuck` 永久停滞 | 修正 R673 单帧 >20u 判据 |
| 区域抖动 | 门廊区（y<-75）内同 BOT 区域切换 ≤8 次；`462↔13914` 或 `12650↔12645` 往返各 ≤1 次 | R673 s4 bot2 有约 2s 抖动，允许但不希望无限往复 |
| 无异常 | 无 `intermission`、无 `STALL_WARN`（12s 旧定义废弃）、无 engine stuck dump（`nb_stuck_dump_threshold=4` 下应为空） | 新增 |

#### C. 视觉单列/礼貌通过（事件门控或 ≥1.0s 固定错峰时启用；默认同起不强制）
- 门区 AABB：x3600..3760, y-105..-40, z420..460。
- 相邻 BOT 过门时间差 ≥0.6s（建议先取 0.8s）。
- 门区内两两 XY 距离 <32u 的连续时长 ≤0.3s；全部样本中 ≥95% 距离 ≥32u；最小距离 ≥16u（可接受短暂擦肩）。
- 门区停留时间：每只 ≤2.0s；重复进出门区次数 ≤1。

#### D. 碰撞压力（可选 `z_avoidteammates=0`，事件门控）
- 同一时刻门洞内不得有 2 个 BOT（按 hull 中心与 x 区间判定）；相邻过门间隔 ≥0.5s；无 >2s 停滞。若无法达成，说明 56u 确为单列硬瓶颈，需把门洞加宽至 ≥64u（或保持默认无碰撞/接受重叠）。此阈值未经实机，**信心 6/10（<7）**。

---

## 7. R674 建议测试矩阵（只给方案，未执行）

| 轮次 | 设置 | 目的 | 预期 |
|---|---|---|---|
| T1 `b3_same_start_endfix` | 3 BOT，stagger=0，禁用结束链，修门点/判据 | 最坏同起功能性验证 | 3/3 到 304，允许重叠；无 intermission；无真停滞 |
| T2 `b3_stagger_1s_endfix` | 同 T1，stagger=1.0s | 检验简单错峰对视觉间距的效果 | 功能 3/3；测量门区最小间距与过门间隔（不强制达标，先取数据） |
| T3 `b3_event_gate` | 同 T1，事件门控（上一只 y>-40 后再放行下一只，间隔 ≥0.8s） | 验证单列通过 | 功能 3/3；相邻过门间隔 ≥0.8s；门区重叠 <0.3s |
| T4 `b3_collision_stress`（可选） | T3 + `z_avoidteammates 0` | 验证物理碰撞最坏情况/是否存在硬瓶颈 | 3/3 或暴露 56u 单列瓶颈；用于决定是否未来加宽门洞 |
| T5 `b1_regression` | 1 BOT，禁用结束链 | 确认单人路径没被探针修正破坏 | 3/3? 1/1 到 304，时间 ≈35–41s |

建议顺序：T5 → T1 → T2/T3；T4 仅在需要时。每轮重复至少 2 次以排除抖动。

---

## 8. 对地图生成器的后续建议（超出本轮只读，供主代理排期）

1. **安全屋结束逻辑**：当前 `FinaleTrigger` 在首名幸存者进入就触发 `game_end`，多人合作时后队尚未进门即结算，属于玩法缺陷；若目标是普通战役安全屋，应改为 `trigger_changelevel` + 全员/门关闭判定，或把 `FinaleTrigger` 限制在真正的 finale 地图且仅全员到齐后触发。[S19][S17]
2. **清理或重做休眠 Finale 模板**：
   - `ReturnBlock/ReturnNav` 输入名与 L4D2 类不匹配，当前无效；若将来“修好”，其 AABB 覆盖安全屋+门廊+来路，会把全员封在实心体/封锁 NAV；必须先缩小到安全屋出口背后的单向阻挡区，再用合法 `Enable/BlockNav`。[S15][S16][S27][S28]
   - `MapDirector` 应为 `director`（或删掉这两个输出）；但不要直接改名，因为 `ForceSurvivorPositions` 会把所有幸存者传送到 `info_survivor_position`，应改为明确不需要或改为仅用于过场。[S18][S19]
3. **门廊/门宽**：56u 满足单人/默认无碰撞 BOT 通过；若希望 2 人并排或给人类玩家更宽视觉空间，可考虑 64–72u；若保持 56u，需接受“单列/可重叠”，不要在测试里把重叠当作失败。

---

## 9. 可复核文件与复现命令

| 文件 | 作用 |
|---|---|
| `D:\L4D2_Work\_r674_study\analyze_nav_r674.py` → `nav_area_audit_r674.json` | 解析 city_c1.nav，导出 13 个区域中心/包围盒/属性/四向连接/到 304 路径、失败点到最近 waypoint 距离 |
| `D:\L4D2_Work\_r674_study\analyze_positions_r674.py` → `positions_analysis_r674.json` | 解析 7 份 `*_positions.log`，计算各 BOT 最后运动时刻/停滞起点/区域切换轨迹/近距事件 |
| `D:\L4D2_Work\_r674_study\extract_vmf_door_r674.py` → `vmf_door_geometry_r674.json` | 解析 `city_c1.vmf` solid，实测门框立柱、门洞 56u、台阶 56×32×10u |
| `D:\L4D2_Work\_r674_study\analyze_r673_evidence_r674.py` → `r673_evidence_r674.json` | 抽取各轮控制台关键行号、intermission 上下文与前后 POS、FinaleTrigger 首入时刻快照 |
| `D:\L4D2_Work\_r674_study\sources_r674.json` | 32 条来源（本机源码/日志/VMF/NAV 脚本 + 公开 URL + 摘录） |

复现（只读，不启动游戏）：
```powershell
python D:\L4D2_Work\_r674_study\analyze_nav_r674.py
python D:\L4D2_Work\_r674_study\analyze_positions_r674.py
python D:\L4D2_Work\_r674_study\extract_vmf_door_r674.py
python D:\L4D2_Work\_r674_study\analyze_r673_evidence_r674.py
```

---

## 10. 信心指数与不确定项

| 编号 | 结论 | 信心 | 说明 |
|---|---|---|---|
| C1 | R673 多 BOT 失败由 FinaleTrigger→…→game_end→intermission 全局冻结导致 | **9.5/10** | VMF 接线+源码 EndGame+7 轮日志时间线+速度衰减四证 |
| C2 | 13914/462/12650/1598 非 NAV 死路，1598 已在门内 | **9.5/10** | 双向可达路径+位置日志+过门记录 |
| C3 | 默认规则幸存者/BOT 间无碰撞，DebugApproach 无队友避让/让行 | **9/10** | 源码+VDC+社区+实测 6–9u 重叠仍在动 |
| C4 | 56u 门洞、两级 10u 台阶、32u hull 可通过 | **9.5/10** | VMF solid 实测+源码 hull/step |
| C5 | CommandABot 返回 true 不代表到达；重发会重建 legs/路径 | **9/10** | 源码+VDC 明确说明 |
| C6 | sb_unstick=1 会传送跳过门/台阶，走图测试必须为 0 | **9/10** | 源码 ResolveStuckSituation 路径/队友传送 |
| C7 | ReturnBlock/ReturnNav/MapDirector 当前因接线错误未生效，修错会引入更严重阻挡/传送 | **9/10** | VMF+源码输入表+VDC；若引擎有额外兼容处理除外（未见依据） |
| C8 | 当前 Finale 结束链对正常 coop 也是“首人进safehouse即结算”的设计风险 | **8/10** | 地图 wiring 明确；不排除生成器另有模式开关，本轮只读未查生成脚本 |
| C9 | 固定 stagger=1.0s 足够保证门线视觉间距 | **6.5/10（<7，未验证）** | R673 表明固定延迟不均；建议事件门控，0.8–1.0s 先做实测 |
| C10 | 若开 `z_avoidteammates=0`，56u 门在事件门控下可稳定通过 | **6/10（<7，未验证）** | 几何上单列可行，但物理推挤/转向未实机验证 |
| C11 | FL_FROZEN 是 intermission 冻结的精确引擎路径 | **7.5/10** | 源码明确 FL_FROZEN 分支与日志滑停吻合；intermission 内部置位代码不在本机源码内，属高置信推断 |

> 按对话原则：C9、C10 低于 7 分，已标注为未实机验证，不能直接当作 R674 验收阈值；C11 的“FL_FROZEN 置位”属推断，但“intermission 导致冻结”本身为 9.5 分结论。