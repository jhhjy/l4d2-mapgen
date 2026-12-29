# R672 学习报告：整关自动走图与补给拾取验证（只读学习线）

- 日期：2026-12-29
- 性质：只读学习线。本轮**不启动游戏、不编译、不改仓库 / STATE / QUEUE / 锁、不删除**；所有写入仅在 `D:\L4D2_Work\_r672_study\`。
- 服务目标：R672 队列第②项“至少选一图做整关 BOT/自动走图复核，验证出生房→终点主路线不断流、不卡门/不堵车道”，并给同轮 93 件拾取复核做方法对照。
- 证据：所有数字与结论后标 `[S#]`，对应 `R672_来源清单.json`；离线统计由本目录 `r672_study_offline_route.py` 生成，输出 `route_highrise_c1_waypoints.json`。

---

## 0. 摘要（结论先行）

1. **推荐选 `highrise_c1` 作为 R672 唯一整关自动走图对象**。它刚在 R671 完成 19/19 逐件冷启动拾取（392.2 s）[S25]，再补整关走图即可形成“单图全闭环”；同时它是 c1 模板里最短、最平的一条（主路径 50 个 NAV area、5,798.8u、z 仅 420~531.1、0 梯子、不经过电梯）[S26]。
2. **主推方案：探针 BSP + VScript 的 `CommandABot(BOT_CMD_MOVE)` waypoint 链走图**。不改正式 BSP/NAV，沿用 `_r672_work/r672_pickup_test.py` 的探针/启动/日志框架 [S24]；由 VScript 驱动 1 名幸存者 BOT 沿离线 NAV 折线逐点走完“出生房→终点安全屋”；主机钉在出生房保底；全程 `sb_unstick 0` + 拉大 `sb_enforce_proximity_range` 关闭两类静默传送 [S14]；每 0.25 s 记录 BOT 位置/NAV area/当前 waypoint/停滞计时/位移跳变，任何停滞超时或位置瞬移都记 FAIL 落点 [S15][S16]。
3. **否决**：
   - 纯 `sb_all_bot_game 1` / `sb_all_bot_team 1` 盲跑（BOT 自行推进）[S6][S9]：无方向约束、不可定位失败点、易被机关/门卡住且无法区分“NAV 断”与“AI 不配合”。
   - 键盘+鼠标驱动真人主机贯穿：本地视角由客户端输入覆盖，服务端 `SetAngles` 无效 [S24]；25u 窄门 + 多处拐弯会引入输入噪声和假阴性，24 轮前 R195 的 F9/setpos 键控法已过时 [S19]。
4. **必须先知道的离线硬发现（决定 R672 走图预期）**：
   - 出生房侧 NAV 是连通的（area 3520 跨过起点 checkpoint 门线，起点 area 333 在主块 6368 内）[S26]。
   - **终点安全屋（rescue room）在最终 NAV 中是独立 5-area 连通块**（area 304 / 1595 / 1597 / 1041 / 2629；`city_c1` 同模板同现象），与主块 6368 之间在终点 checkpoint 门线 `y∈(-75,-50)` 处存在 **25u 无 NAV area 的缺口**（门中心 3667.38, -65.2，地面 z=440）[S26]。
   - 引擎不会自动为 `prop_door_rotating_checkpoint` 补 NAV 连接：`PostLoadEntityScan/OnDoorCreated` 只给重叠区打 `SPAWN_DOOR` 标记，`BlockNavArea` 只针对带 `SF_DOOR_BLOCKS_*` 的 `func_door` [S17]。因此 **BOT 用 `m_path.Compute` 规划到安全屋坐标时很可能“无到达路径”并停在门前** [S15][S17]——这正是“不卡门”要实测的风险点；若复现，R672 的“修生成器/成品”分支就有了明确对象。
5. **不要省略的三个防污染设置**（否则走图结论不可信）：
   - `sb_unstick 0`：默认 1 时 BOT 卡住会被 `ResolveStuckSituation` 静默传送到路径前 3 段或队友旁，会把“卡门”伪装成“走通”[S14]。
   - `sb_enforce_proximity_range 100000`：默认 1500，BOT 离最近真人 >1500u 且静止 ≥5s 会被 `EnforceProximityToHumans` 直接传送回人类身后，恰好会在终点门卡住 5s 时触发 [S14][S10]。
   - `sb_debug_apoproach_wait_time 60`（源码拼写就是 `apoproach`）：默认 5s，BOT 到达 waypoint 25u 内等 5s 后 `SurvivorDebugApproach` 会 Done 并恢复普通 AI（可能被吸去拾取/跟随），必须在 25u 内提前下发下一点或调大等待时间 [S15]。
6. 走图采用**“1 名 BOT 先走通”+ 可选“3 名 BOT 同时再走一遍”**两阶段：1 名用于判定“不断流/不卡门”；3 名用于验证 56u 门洞与窄道会不会互相堵（对应“不堵车道”），放在时间余量内做，不影响主判定。

---

## 1. 现有脚本 / 资产盘点（本地仓库，只读复核）

| 资产 | 定位 | 可复用点 | 不足 / 风险 |
|---|---|---|---|
| `tool/nav_parser.py` [S22] | L4D2 `.nav` v16/sub14 二进制解析 | 离线 area/connect/ladder/attr 全字段；本轮离线 waypoint 即用它 | 无 BSP 射线，不能判浮空/可走性（需进游戏 `nav_trouble_report`） |
| `tool/r435_nav_lint.py` [S22] | 离线 10 项体检（对应 `terrornavchecker.cpp`） | orphan/tiny/corner-to-corner/double/long_vertical/short_vertical/overlap/ladder/population | 3 个射线项不查；orphan 种子口径对“attr 全 0 的自制图”解释力弱 |
| `tool/r494_nav_conn_audit.py`、`r494_nav_gate.py` [S22] | 连通块直数 + 闸门（main≥95%，comps≤8） | “主块占比/块数”口径，和 R671 的 96.66%/86 块一致 | 不覆盖门洞/动态门；把安全屋 5-area 小岛计入 comps |
| `tool/r462_nav_gate.py` [S22] | 以 NAV 证据判电梯可用性 | 说明“最终 NAV 才是可信证据” | 只针对电梯 |
| `tool/nav_generate_map.ps1`（R504 体检段）[S23] | F5 触发 `nav_trouble_report`，解析 19 项 check | `passed / found N areas` 判定；Battlefield 为信息项；“old version”降 WARN | 不含“BOT 实走/门洞连通”；仍需键控 F5 |
| `tool/r511_make_navharness.ps1` / `r511_navharness_run.ps1` / `r603_navharness_inject.py` / `r627_nav_prune_run.ps1` [S21] | 地图内 `logic_auto → point_servercommand` 夹具，不靠键盘 | 若要“修 NAV 后重烘/清理/回读对齐头 bsp_size”，这是现实通道 | 需编译或注入 BSP；本轮学习线不执行 |
| `_r671_work/audit_nav_reachability_r671.py` [S26] | 补给点→出生区 NAV 可达性（112/112） | 其 BFS/A* 思路可直接生成本轮 waypoint | 只做点可达，不做连续走图 |
| `tool/r253_bot_test.py` + `r253_bot_probe.nut` [S18] | 最早 BOT 只读回归：主机钉住、3 BOT 投低区、75s 位置日志、F9 `sb_add` | 探针 BSP 只读不改正式图；`NavMesh.GetNavArea` / `GetNavAreasFromBuildPath` 用法 | 键控 F9；无 waypoint 目标，只能看“能不能爬上去” |
| `tool/r270/r274/r275/r276_*` [S20] | R275 首次用 `CommandABot({cmd=1,pos=bot})` 驱动 3 BOT，记录 6 条引擎路径 | 验证了 `CommandABot` 在本机 L4D2 可用、`GetNavAreasFromBuildPath` 可用 | 只走一小段（到台面）；没有防传送设置、没有全图折线、没有停滞定位协议 |
| `tool/r195_bot_fullroute.ps1` [S19] | F9 bind：`setpos` + `sb_add×3` + `ent_fire` 开闸 + 18s/40s 截图 | 证明“出生区→闸门→楼梯”历史路线思路 | 全靠键控/瞬移/截图目检，无法给逐段坐标证据，不适合做 R672 正式判据 |
| `_r672_work/r672_pickup_test.py`、`r671_pickup_each.py` [S24] | 当前逐件冷启动拾取探针（正式框架） | 探针 BSP 追加 `logic_script`、console 哨兵、窗口 focus、键控 E 与 `SendToConsole("+use")` 双通道、`direction_stop/sb_stop/director_no_specials/bosses`、清背包冷却、证据归档 | 只做拾取；`sb_stop 1` 与 `DisableTriggers()` 会冻结 BOT/禁用门相关触发器，**走图探针不能照搬这两条** |

> 缺口结论：仓库里没有“整关 waypoint 链 + 停滞定位 + 防传送 + 引擎路径对照”的走图脚本；但所有零件（探针框架、NAV 离线 A*、`CommandABot`、`GetNavAreasFromBuildPath`）都已在本机验证过，组合成本低。

---

## 2. 引擎 / 公开资料要点（决定方案设计）

### 2.1 BOT 走图（导航）

- `CommandABot({cmd=1, pos=Vector, bot=bot})` 即 `BOT_CMD_MOVE`：命令期间 BOT 正常 AI 被挂起，按 NAV 路径“无条件”走向目标点 [S1][S2][S3]；社区有 PoC 证实对指定幸存者 BOT 生效 [S4]。
- 源码链路：`Script_CommandABot` → `OnCommandApproach(pos)` → `SurvivorDebugApproach` → `SurvivorLegsApproach`；到达 **25u** 内等待 `sb_debug_apoproach_wait_time`（默认 5 s）后 `Done`，恢复普通 AI [S15][S16]。因此 waypoint 必须连续下发，建议到点阈值 **60u**（在 25u 之前就切下一点），或把等待时间改大。
- `SurvivorLegsApproach::OnStuck` → `ResolveStuckSituation`：`sb_unstick`（默认 1）时传送到路径前 3 个 segment 或队友旁；`sb_unstick 0` 直接 return，卡住就真卡住 [S14]。社区也把 `sb_unstick 0` 作为阻止 BOT 传送的开关 [S8][S9]。
- `EnforceProximityToHumans`：BOT 离最近真人 > `sb_enforce_proximity_range`（默认 1500）且 `IsImmobile()` ≥5 s，且真人没看向它（或看向超 `sb_enforce_proximity_lookat_timeout` 10 s），会被 `SetAbsOrigin` 直接传到人类身后并 mindwipe [S14][S10]。**主机钉在出生房 + BOT 跑远 = 必触发**，必须把范围调大。
- 其它可用/需避开的命令：`sb_stop 1`（冻结幸存者 BOT 移动）[S7]；`sb_move 0` / `sb_dont_shoot` / `sb_takecontrol` 等为作弊命令 [S5][S7]；`director_stop` 停导演刷怪、`director_no_specials 1`、`director_no_bosses 1` [S6][S24]。`sb_all_bot_game 1` + `sb_all_bot_team 1` 可让全 BOT 队自己推进/开门 [S6][S9]，但不适合本判定（见 §0 否决）。
- 门与 NAV：`prop_door_rotating_checkpoint` 未被 `BlockNavArea` 处理（`BlockNavArea` 仅用于带 `SF_DOOR_BLOCKS_*` 的 `func_door`）[S17]；引擎把 `prop_door*` 绑定到重叠的 nav area 仅做 `SPAWN_DOOR` 标记 [S17]。社区制图经验也特别提醒：**`prop_door_rotating_checkpoint` 下方与终点 checkpoint 内的 NAV 都要标 CHECKPOINT**[S11][S13]。说明门洞处 NAV 覆盖是制图者/生成器责任，不是引擎自动兜底。
- 引擎自检：`nav_trouble_report`（VDC 列出 Orphan / Missing Checkpoint / Overlap / Corner-to-corner / Climb links from stairs / Long horizontal connection / Double connections / Floating / Non-walkable 等；本机 R504 实测 19 项，逐项一行 `xxx check passed|found N areas`）[S11][S23]。**它查不出“门洞 25u 缺口”这类连通性断点**（Orphan 以主块口径看，5-area 安全屋会被算作常规小岛），必须靠 NAV 连通块分析 + 实走。
- NAV area 属性会改 BOT 行为（CROUCH/JUMP/NO_SPAWN 等）；此图 `attr` 全 0（自制图常态）[S12][S26]。`trigger_finale` / `nav_flow_target` 才影响 flow 计算 [S12]；本图用 `info_survivor_rescue` 而不是 rescue vehicle finale → 不依赖 flow 终点。

### 2.2 补给拾取测试（对照当前 R672 的 93 件）

- 当前框架已落地并验证（R671 highrise_c1 19/19）[S24][S25]：probe BSP 加 `logic_script`；`+sv_cheats 1`；主机传送到目标上方、`+lookdown` 压视角（服务端 `SetAngles` 被客户端输入覆盖）；`SendToConsole("+use")` 与物理 E 键双通道；逐件 2.55 s 判定（`picked` / `stationary_ammo` + `ammo_present`）；清对应基类背包 + 1.5 s 冷却防武器切换假阴性；`director_stop` + `sb_stop 1` + `director_no_specials/bosses` + 每 0.5 s 清感染者 + `DisableTriggers()` 隔离拾取事件。
- 公开/源码要点补充：
  - 背包槽位可用 `GetInvTable` 核对 slot0–5（主/副/投掷/医疗/药丸/搬运物）[S2]；`sb_give` 可给 BOT 物品 [S5]（本方案不走这条路，参考即可）。
  - 拾取射线/可拾取性依赖 `+use` 的本地输入通道；服务端姿态/朝向无法替代客户端视角（R672 已实测）[S24]。
  - ammo（`weapon_ammo_spawn`）是“站定拾取/使用”而非进背包，判定应与 `picked` 分开（当前框架已如此）[S24]。
  - 不要对走图探针复用 `sb_stop 1` 或 `DisableTriggers()`：BOT 需要 `sb_move`/`sb_stop 0` 才能被 `CommandABot` 驱动 [S14][S15]，且必须保留 `prop_door_rotating_checkpoint`、`trigger_once` 门/事件以测“不卡门”[S17]。
  - 主机传送只用于“测试摆位”，不用于实拍取景；走图验的是 BOT 自己走，主机不动，避免历史 `setpos` 键控假象 [S19]。

---

## 3. highrise_c1 离线剖析（本轮新增证据）

解析对象：`_r671_work/out_r671/highrise/highrise_c1.nav/.bsp/.gen.stats.json`；脚本 `r672_study_offline_route.py`，结果 `route_highrise_c1_waypoints.json` [S26]。

| 指标 | 数值 |
|---|---|
| NAV areas / ladders | 6,588 / 0 |
| 连通块 / 主块 / 主块占比 | 86 / 6,368 / 96.66% |
| 出生点 `info_player_start` | (-1133.86, -496.58, 452)，落在 area **333**（主块 6368） |
| 终点门 `prop_door_rotating_checkpoint` | (3667.38, -65.2, 492.67)，地面 z=440，`spawnflags 8192` |
| 终点安全屋 | `info_survivor_rescue` ×3 位于 (3605/3775/3695, 66~206, 420)；NAV 为独立 **comp 5**（area 304/1595/1597/1041/2629） |
| 门线缺口 | 主块最近 area 6 的 y 上限 = -75；安全屋 area 1595/1597 的 y 下限 = -50 → **25u 无 NAV** |
| 起点门 | 起点门 y=-688.58 由 area 3520（y[-700,-650]）跨接，主块内连通 |
| 主路径（333→门前 area 6） | 50 个 area、**5,798.8u**、z 420.0~531.1 |
| 最大步长 / 最大落差 | 592.9u（13415→6，大道） / -91.1u（area 640→515，280.4u，坡/梯段） |
| 落差 >24u 的跃迁 | 2 处：1006→640 (+73.1u, 244.7u)；640→515 (-91.1u, 280.4u) |
| 最窄 area | 25u 宽（多处在门洞/街角，如 4529/4530/3520 起点门洞，10318 等街角） |
| 主路径沿线实体 | 起点 checkpoint 门距路径 26u；终点 checkpoint 门距路径 127u；2 个 `trigger_once`（含 `city_manual_panic`）；电梯 `city_tower_elevator`(-1200,1200) 不在主线 |
| 终点门洞周边 NAV | area 6(主块, y≤-75) / 1995(主块, y≤-75) / 1595/1597/2629(安全屋块, y≥-50) / area 155(z624,主块, y≥-50 楼上) |
| 补给与主线 | 19 件里 4 件屋顶急救包离主线 1264u（独立支线）；其余 18 件距主折线 15~962u，多数在 0~200u 侧街 | 

**结论**：这条图作为 R672 走图对象非常合适——平、短、无梯子、无电梯依赖；唯一结构性风险就是**终点门洞 25u NAV 缺口**（模板级：`city_c1` 同 ID 布局复现）。走图方案必须把“过终点门进入安全屋”单独作为一个判定段，避免用“走到门前”冒充“整关走通”。

---

## 4. R672 整关自动走图方案（可直接落地）

### 4.1 文件与分工建议（主线实现用；学习线不写 `_r672_work`）

- `_r672_work/r672_walk_test.py`：启动/探针安装/console 解析/证据归档；建议由 `r672_pickup_test.py` 复制精简（去掉拾取循环与 `sb_stop 1`/`DisableTriggers()`）[S24]。
- `_r672_work/r672_walk_probe.nut`：由 Python 注入 waypoint 常量表并写入 `scripts/vscripts/`；实体通过 probe BSP 追加 `logic_script`（`vscripts=r672_walk_probe`）[S24]。
- 探针图名：`_r672_walk`（BSP/NAV 复制最终 `highrise_c1.bsp/.nav` 改名；写法同 `_r672_pickup`；结束时按现有 `archive_if_exists` 归档，不永久删除）[S24]。
- 证据输出：`_r672_work/logs/walk_r672_highrise_c1_console.log`、`walk_r672_highrise_c1.json`、逐秒 CSV/JSON（VScript `Msg` 行解析）。

### 4.2 waypoint 表（已生成）

`route_highrise_c1_waypoints.json` 的 `waypoints` 共 **53 点**：前 50 点为 333→…→6 的每个 NAV area 中心；后 3 点：
- `door_front` (3667.38, -90, 420)（主块，门前）；
- `door_cross` (3667.38, -20, 440)（门后安全屋 area 1595，**故意跨过 25u 缺口**，用于暴露卡门）；
- `goal` (3695.38, 126.8, 440)（安全屋中心，area 304）。
落地时可对前 50 点做两点小处理（可选）：删掉共线冗余点（相邻拐角 <5° 合并）以缩短行走时间；保留 640→515 坡段两侧点并给它 1.5 倍停滞阈值。

### 4.3 探针 VScript 关键逻辑（伪代码，含中文注释；供主线照抄改写）

```squirrel
// R672 整关走图探针（只用于 _r672_walk 探针 BSP，不属于正式地图）
Msg("R672_WALK_LOAD map=highrise_c1\n");
self.ValidateScriptScope();
waypoints <- [ /* 53 项 {x,y,z,area,kind}，由 Python 注入 */ ];
wp <- 0; tick <- 0.0; last_log <- 0.0; last_clean <- 0.0; last_progress_t <- 0.0;
last_pos <- Vector(0,0,0); last_wp <- -1; done <- false; failed <- ""; t0 <- Time();
bot <- null; host <- null; restart_ready <- false;

function KillInfected() { /* 复用 r672 pickup：清 infected/witch/tank/boomer/smoker/hunter/jockey/charger/spitter */ }
function AreaIdAt(p) {
  // 优先 GetNavArea；跨缝/脚下为空时退回 GetNearestNavArea（r253/r275 已验证 API）
  local a = null; try { a = NavMesh.GetNavArea(p, 0); } catch(e) {}
  if (a == null) { try { a = NavMesh.GetNearestNavArea(p, 120, false, true); } catch(e) {} }
  return a == null ? -1 : a.GetID();
}
function FindWalkBot() {
  // 复用 R275 经验：必须用 IsPlayerABot 辨认，避免把真人当 BOT；取第一个存活的幸存者 BOT
  local e = null;
  while ((e = Entities.FindByClassname(e, "player")) != null) {
    if (IsPlayerABot(e) && e.GetTeamNumber() == 2 && e.IsAlive()) return e;
  }
  return null;
}
function FindHost() { try { return GetListenServerHost(); } catch(e) { return null; } }

self.GetScriptScope().Think <- function() {
  tick = Time() - t0;
  host = FindHost();
  if (host == null) return 0.1;
  // ① 主机钉在出生点保血：只做保底，不参与走图
  //    （每 1s SetOrigin 回出生点，防止被感染者/位移推走；这是测试摆位不是实拍）
  host.SetHealth(100);
  // ② 每 0.5s 清感染者（director_stop 已关刷怪，防残余/脚本刷怪）
  if (Time() >= last_clean) { KillInfected(); last_clean = Time() + 0.5; }

  // ③ 进图 4s 且 NAV 总数==6588 才正式开场；先下发全部防污染 cvar
  if (!restart_ready) {
    if (tick >= 4.0 && NavMesh.GetNavAreaCount() >= 6500) {
      restart_ready = true;
      SendToConsole("director_stop");
      SendToConsole("director_no_specials 1");
      SendToConsole("director_no_bosses 1");
      SendToConsole("sb_unstick 0");                      // 关键：禁卡住传送
      SendToConsole("sb_enforce_proximity_range 100000"); // 关键：禁离人类过远传送
      SendToConsole("sb_debug_apoproach_wait_time 60");   // 关键：防 25u 停留 5s 后恢复普通 AI
      Msg("R672_WALK_READY t=" + tick + " nav=" + NavMesh.GetNavAreaCount() + "\n");
    }
    return 0.1;
  }
  if (done) return 0.1;

  // ④ 取 BOT（出生时通常已有 3 个，取第一个）
  if (bot == null || !bot.IsAlive()) {
    bot = FindWalkBot();
    if (bot == null) return 0.1;
    Msg("R672_WALK_BOT name=" + bot.GetPlayerName() + " area0=" + AreaIdAt(bot.GetOrigin()) + "\n");
    CommandABot({ cmd = 1, pos = Vector(waypoints[0].x, waypoints[0].y, waypoints[0].z), bot = bot });
    last_progress_t = Time();
  }

  local p = bot.GetOrigin();
  // ⑤ 每 0.25s 记录：位置、NAV area、速度、当前 waypoint、到点水平距离
  if (Time() >= last_log + 0.25) {
    last_log = Time();
    local wpv = waypoints[wp];
    local dx = p.x - wpv.x; local dy = p.y - wpv.y; local dz = p.z - wpv.z;
    local dist2d = sqrt(dx*dx + dy*dy);
    Msg("R672_WALK_POS t=" + tick + " wp=" + wp + " kind=" + wpv.kind
        + " area=" + AreaIdAt(p) + " x=" + p.x + " y=" + p.y + " z=" + p.z
        + " d2d=" + dist2d + " dz=" + dz + " hp=" + bot.GetHealth() + "\n");
    // ⑥ 传送检测：单 tick 位移 > 350u（正常奔跑 0.25s 最多 ~60u）
    if (last_wp == wp && last_pos.DistTo(p) > 350.0) {
      failed = "TELEPORT wp=" + wp + " jump=" + last_pos.DistTo(p);
      Msg("R672_WALK_TELEPORT " + failed + "\n");
    }
    // ⑦ waypoint 推进：水平 < 60u 且 |dz| < 70u 即切下一点（务必早于 25u/5s 的 DebugApproach Done）
    if (dist2d < 60.0 && MathAbs(dz) < 70.0) {
      wp++;
      last_progress_t = Time();
      if (wp >= waypoints.len()) {
        done = true;
        failed = "";  // 全部 53 点（含 door_cross+goal）到达
        Msg("R672_WALK_DONE t=" + tick + " wp=" + wp + "\n");
      } else {
        local nv = waypoints[wp];
        // 用引擎 API 记录下一段路径是否可建（r275 同款），用于区分“NAV 断”与“BOT 卡”
        local a = null; local b = null; local path = [];
        try { a = NavMesh.GetNavArea(p, 0); b = NavMesh.GetNavArea(Vector(nv.x, nv.y, nv.z), 0); } catch(e) {}
        local ok = false;
        try { if (a != null && b != null) ok = NavMesh.GetNavAreasFromBuildPath(a, b, Vector(nv.x, nv.y, nv.z), 8000, 2, false, path); } catch(e) {}
        Msg("R672_WALK_NEXT wp=" + wp + " kind=" + nv.kind + " area=" + nv.area + " build_ok=" + ok + " path_n=" + path.len() + "\n");
        CommandABot({ cmd = 1, pos = Vector(nv.x, nv.y, nv.z), bot = bot });
      }
    }
    // ⑧ 停滞看门狗：同一 waypoint 超过 15s（坡段/门段 25s）没有推进 → 记录卡点并 FAIL
    if (!done && failed == "") {
      local lim = (waypoints[wp].kind == "door_cross" || waypoints[wp].kind == "door_front") ? 25.0 : 15.0;
      if (Time() - last_progress_t > lim) {
        failed = "STALL wp=" + wp + " kind=" + waypoints[wp].kind + " area=" + AreaIdAt(p);
        Msg("R672_WALK_STALL " + failed + " t=" + tick + " x=" + p.x + " y=" + p.y + " z=" + p.z + "\n");
        done = true;
        Msg("R672_WALK_FAIL reason=" + failed + "\n");
      }
    }
    last_pos = p; last_wp = wp;
  }
  return 0.1;
};
AddThinkToEnt(self, "Think");
Msg("R672_WALK_THINK_START\n");
```

> 说明：上面是**方案草稿**，不是本轮已运行代码；`IsPlayerABot`/`GetTeamNumber`/`IsAlive`/`GetListenServerHost` 的用法沿用 R253/R275/R672 探针里已跑通的写法 [S18][S20][S24]；`GetNavAreasFromBuildPath` 的返回与路径表沿用 R275 用法 [S20]。落地时请按主线代码规范补全中文注释与全部 try/catch 保护。

### 4.4 运行步骤（建议顺序）

1. **前置只读**：确认 `highrise_c1.bsp/.nav` 与 R671 最终一致（SHA 与 `final_packages` 对照）；`tasklist` 无 `left4dead2.exe`。
2. **探针安装**：写 `_r672_walk.bsp/.nav`（复制高图最终文件）+ `r672_walk_probe.nut` 进 `scripts/vscripts/`；probe BSP 追加 `logic_script`（同 r672 pickups）[S24]。
3. **清 console 并启动**：命令沿用 r672 pickups（`-insecure +sv_lan 1 -console -game left4dead2 -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause -nocef -nogameoverlay +sv_cheats 1 +map _r672_walk coop`）[S24]；**先读 console.log 确认无 `Fatal Error/Engine Error/executable crashed` 再开始任何键控**（用户硬规则）。
4. **等哨兵**：等 `Map: _r672_walk` 或 `R672_WALK_LOAD`；再等 `R672_WALK_READY t=... nav=6588`（`nav` 不等于 6588 则本轮作废，排查 NAV 是否被引擎重烘）。
5. **零键控即可运行**：本方案完全由 VScript 驱动，不需要 E/W/F 键；Python 只轮询 console.log 与超时（≤ 300s；到 `R672_WALK_DONE/FAIL/STALL/TELEPORT` 或超时结束）。
6. **关闭进程并归档探针文件/console**（沿用 `archive_if_exists`，不删除）[S24]。
7. **判定**（见 4.5）；如 FAIL，保存卡点 waypoint/area/坐标并进入修复分支。

### 4.5 判定标准（建议写进 R672 报告）

| 判定项 | PASS 条件 | FAIL 证据 |
|---|---|---|
| P1 NAV 载入 | `R672_WALK_READY nav==6588` | nav 数不符 / 超时未 READY |
| P2 主路线不断流 | 依次到达 wp0…wp49（每个 wp 的 `R672_WALK_NEXT build_ok=true` 且实际推进） | 某 wp 停滞；`build_ok=false` 或 `path_n=0` |
| P3 不卡门（终点） | 到达 `door_cross`（wp51，安全屋内 area 1595/304）与 `goal`（wp52，area 304，距 60u 内） | 停在 `door_front` / area 6 边界（y≈-75）→ 记录 `STALL wp=51 area=6` |
| P4 无传送作弊 | 全程 `TELEPORT` 0 次，且 `sb_unstick=0`/`sb_enforce_proximity_range=100000` 已下发 | 任一跳变 >350u/0.25s |
| P5 无死亡/失控 | BOT 全程 `hp=100`（脚本保血）且 `R672_WALK_BOT` 只登记一次；无 `IsAlive=false` | 中途重取 BOT / 死亡 |
| P6（可选）3 BOT 堵路 | 3 BOT 同时同 waypoint 链走完，door_cross 与窄 area 不互堵 | 任一 BOT 停滞于门洞 |

### 4.6 预期结果与故障分支（把话说在前面）

- **最可能结果**：P1/P2 前半段 PASS（主街 50 区连续），到 wp50/51 处 `door_front` 附近停住（停在 area 6 边界 y≈-75）或 `R672_WALK_NEXT build_ok=false`。原因就是 §3 的 25u NAV 缺口 [S26][S17]。这属于**真实发现**，不要用传送判定 PASS。
- 若真复现，修复方向（按成本排序，均需 R672 后续主线执行，本轮只给方向）：
  1. **生成期补 NAV**：排查 `urban_generate`/`coord2map` 为什么终点门洞处没留下 NAV（例如门框/门槛 brush 或净空 carve 把 25u 条带切掉；参考 R671 对 c3 出生房“薄 func_detail 截走种子”的修法）；重烘后期望终点安全屋并入主块（comps 86→85，main 占比上升）。
  2. **门洞净空/门实体调整**：让 nav_generate 时门处于不阻挡状态（参考夹具 `logic_auto → point_servercommand` 在 `nav_generate` 前 `ent_fire checkpoint 门 Open` 或临时禁用实体碰撞；R511/R603/R627 通道现成）[S21]；重烘后同样用 `nav_parser` 验证 `comp[304]==comp[333]`。
  3. **离线/引擎内 nav_edit 补桥接区**：在 y∈[-75,-50] 门线插一块 25u 高/56u 宽 nav area 并连接 area 6/1995 与 1595/1597（引擎内 `nav_edit` + `nav_save`，相当于 R627 的夹具通道扩展）[S21][S13]。
  4. 以上都留到队列下一轮或本轮时间允许时做；若修了 NAV，**必须重跑**同一条 53 点走图脚本直到 `R672_WALK_DONE`。

- 另一类可能故障：`Stall 在 640→515 坡段`。这 2 处 73/-91u 跃迁是坡度台阶点 [S26]；如果卡，记录 area ID 并先判是否 NAV 连错（再看几何台阶高度是否超过 StepHeight），不要直接改判 PASS。

---

## 5. 局限（必须写进 R672 最终报告的边界）

1. **本方案只验证“主路线 BOT 可走通”**，不验证机关/按钮/电梯/换关逻辑：`director_stop` + 清感染者会屏蔽 horde，`city_tower_elevator`（不在主线）不测；`city_manual_panic` 等 `trigger_once` 是否触发、是否堵路不在本轮判定。
2. **只选 highrise_c1 一图**：其余五图（highrise_c2/c3、city_c1/c2/c3）不做走图；模板同源但 NAV defects 可能不同（尤其 c2/c3 面积更多、H 形站距）。`city_c1` 离线复核同模板同 25u 缺口 [S26]，但未实跑。
3. **BOT 不是玩家**：`CommandABot` 命令期间 BOT 普通 AI 被挂起（不会拾取、不会开门/用机关动作，只有撞门/开门物理行为走 `prop_door_rotating` 自带的 Touch/Use 逻辑）；`SurvivorLegsApproach` 只做 `m_path.Update`，若门需要“按 E 开锁”而不是碰撞即开，会表现为卡住而不是 NAV 断。修复前需用 `R672_WALK_NEXT build_ok` 区分二者。
4. **离线 NAV 判读边界**：`nav_parser` 无 BSP 射线，无法判浮空/穿模；“25u 缺口”是二维 bbox 与连通块证据，实际以游戏内 `R672_WALK_*` 日志为准。
5. **探针 BSP 追加 `logic_script` 会改 BSP 字节数**，NAV 头 `bsp_size` 仍是原图大小；r672 pickup 同样做法可正常进图并运行 [S24]，但不保证 `nav_trouble_report` 不报 “built from an old version”（该提示在 R504 已被降级 WARN [S23]）；本方案不依赖 trouble_report 出结论。
6. **防传送 cvar 与 r672 pickup 的 `sb_stop 1` 冲突**：走图探针必须不设 `sb_stop 1`、不 `DisableTriggers()`；两者不能在同一局复用（要分两次冷启动）[S24][S14]。
7. **未做真实按键输入**：纯 VScript 方案不依赖窗口焦点与键控，规避了 R511“合成按键被吞”和老脚本前台不稳问题 [S21]；但也意味着不验证“真人玩家键盘操作手感/准星判定”，那属于实拍/实玩线，不在本轮。
8. **“不堵车道”的字面含义未完全覆盖**：方案用 BOT 走通等价“主路线物理可通行”；街面车辆/道具的静态净宽只以 NAV 最窄 25u 与 r671 实体审计为旁证，未逐件测阻挡宽度。若需要严格“车道净宽”，建议在 R672 修复后加做：沿 waypoints 每 100u 发 `TraceHull` 或离线 BSP 包围盒净空扫描（本轮时间不足，列为后续）。
9. **本轮未运行任何游戏/编译**：所有结论=公开资料 + 本机源码 + 现有脚本/最终 NAV 离线分析；方案中的 VScript 伪代码未编译未跑，落地需主线按 r672 pickup 框架接入并实跑验证。

---

## 6. 来源与证据清单（对应 JSON）

- 公开资料：[S1] CommandABot（VDC）; [S2] L4D2 Script Functions（VDC 中文）; [S3] EMS Appendix Functions（VDC）; [S4] AlliedModders CommandABot 帖; [S5] AlliedModders Cvar/Cmd list; [S6] Steam 命令合集; [S7] L4D2 Wiki 命令; [S8] AlliedModders l4d_sb_teleportfix; [S9] Steam 全 BOT 队讨论; [S10] AlliedModders 防传送帖; [S11] VDC Advanced Nav Editing; [S12] VDC Nav edit / Nav blockers / Flow; [S13] Steam Navigation Mesh 指南。
- 本机源码：[S14] `survivorbot.cpp`（sb_unstick / ResolveStuckSituation / EnforceProximityToHumans）；[S15] `survivorbehavior.cpp` + `survivorlegsapproach.cpp`；[S16] `vscript_server.cpp`；[S17] `terrornav.cpp` / `props.cpp` / `doors.cpp` / `nav_area.cpp`。
- 仓库脚本与证据：[S18] `r253_*`；[S19] `r195_bot_fullroute.ps1`；[S20] `r270/274/275/276`；[S21] `r511_*`/`r603`/`r627`；[S22] `nav_parser.py`/`r435`/`r494*`/`r462`；[S23] `nav_generate_map.ps1`；[S24] `_r672_work/r672_pickup_test.py`；[S25] `r671` 报告与 QUEUE；[S26] 本目录 `r672_study_offline_route.py` + `route_highrise_c1_waypoints.json`。
- 完整 URL/路径/行号见 `D:\L4D2_Work\_r672_study\R672_来源清单.json`。

---

## 7. 信心指数

- 现有脚本/源码/NAV 离线统计（§1、§2.1、§3）：**9/10**（本地文件逐项读、脚本可复跑；NAV 解析真值）。
- “终点门 25u NAV 缺口导致 BOT 卡住”的**实机行为**推断：**6/10（低信心，需实测）**——NAV 缺口是 10/10 事实，但 BOT 在门边是否有 fallback 直走/碰门开门细节未实跑；这正是 R672 走图要验证的。
- 走图方案可落地性（CommandABot 链、防传送 cvar、判据）：**8/10**（API 已在 R275/R672 验证；waypoint 链与 `sb_debug_apoproach_wait_time` 连续下发细节仍要第一次实跑校准）。
- 公开资料对 `sb_enforce_proximity_range`/`sb_unstick` 的社区说法：**8/10**（已与 L4D2 源码 `survivorbot.cpp` 对应核实）。