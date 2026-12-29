# R677：city/highrise c3 终局官方 trigger_finale 链升级与死接线清理报告

- 轮次：R677（自动巡航，队首 IN_PROGRESS → 收口）
- 日期：2026-12-29
- 性质：**生成器改造 + VBSP-only 测试 BSP + 双图实机探针回归**；未重烘焙正式 BSP/VPK，未改 `final_packages`。
- 目标（QUEUE R677）：① 只读核对 c3 旧 `trigger_multiple + OnStartTouch + game_end` 与官方 `trigger_finale` 链，给最小安全改法；② `ReturnBlock/ReturnNav/MapDirector` 清理设计；③ 实机回归 c3 终局与撞路测试；④ 报告+统计+隐私+本地提交（不 push）+≥1 只读学习线。

---

## 0. 结论速览

1. **双图实机探针 PASS（9.0/10）**：city_c3 与 highrise_c3 的官方终局链均 `ok=true`、`escaped_count=4`（Nick/Ellis/Rochelle/Coach 全 `ESCAPED:`）、`escaped_after_all=true`、`premature_win=false`、`host_only_no_win=true`、`truck_static=true`、`board_areas_ok=true`（1049/1049/1353/1172）、`script_errors=[]`。city 耗时 53.7 s，highrise 53.9 s。来源：`_r677_work/logs/finale_probe_result_{city_c3,highrise_c3}.json`。
2. **主代理裁定：走官方 trigger_finale 完整链，而非 QUEUE 原建议的旧链最小修补**（质量优先）。`tool/coord2map.mjs` 非海岛终局关改为：`trigger_finale`（`hamradio.mdl` 点实体、`StartDisabled=0`、`type=0`）→ `FinaleRelay`（1s 后 `FinaleEscapeVehicleReadyForSurvivors` + `TruckCheck Enable`，并 Kill `survivor_start_1..4`）→ `TruckCheck`（`entireteam=2`、`OnEntireTeamStartTouch`）→ `FinaleBoardRelay`（`FinaleEscapeForceSurvivorPositions` 0s、`FinaleEscapeFinished` 2.5s、`OuttroStats.RollStatsCrawl` 12.5s）。代码净变更 +171/−29 行（`git diff --numstat`），加新增工具 `tool/nav_patch_spawn_attr.py`（8950 B）。
3. **死接线全部清零（9.3/10）**：两图 VMF/BSP 实体区 `ReturnBlock/ReturnNav/MapDirector/FinaleRelay2/FinaleEnd/TruckEngine/TruckPath` 命中 0，`game_end/env_entity_maker/func_train/path_track` 均 0，悬空输出 0；旧 1408×1408 封路盒、移动卡车链整体删除，静止 `TruckProp` 常驻 `(4286.41,3009.11,486)`。来源：`_r677_work/logs/static_audit_r677.json`。
4. **补齐学习线指出的 3 个阻断缺口**：G1 新增 `attr_rescue_vehicle`（`spawnflags=32768` SPAWN_RESCUE_VEHICLE）并静态补丁 NAV 22 个地面区域 `0x8000`；G2 新增 `env_outtro_stats`（`OuttroStats`）+ `RollStatsCrawl` 12.5s；G3 `FinaleRelay` 在 `FinaleEscapeStarted` 时 Kill 四个带 `SurvivorName` 的 `survivor_start_1..4`，避免 `OnForceSurvivorPositions` 把全员传回出生屋（第 10 轮实证站位已是终局位 1049/1049/1353/1172）。来源：`_r677_work/logs/static_audit_r677.json` 与 `_r677_work/logs/finale_probe_result_*.json`。
5. **NAV 与撞路负测（静态 9.0/10；碰撞走图 6.5/10 <7）**：静态 NAV `area189=0x40`（SPAWN_FINALE）、卡车环带 22 区 `0x8000`；NAV BFS 从 189 到登车点 1049/1353/1172/出生 158 全部可达（10/8/70/44 跳）。仅主机进环带 4s 无任何 `ESCAPED:`；未做真人全程碰撞走图。
6. **未实测/低信心项（均 <7）**：真实 `+use` 按键未触发（state 保持 2，由官方 `ForceFinaleStart` 兜底，4.5/10）；真实 Director 波次与坦克阶段由探针手动发 `FinaleEscapeStarted` 替代（5.0/10）；`env_outtro_stats` 统计滚动/离图未等待验证（5.5/10）；BOT 真实寻路登车仍靠 `SetOrigin` 塞入环带（5.0/10）。

---

## 1. 需求边界与裁定说明

| 类别 | 内容 |
|---|---|
| 用户要求 | 本机 Windows 执行；本地提交不 push；所有代码带中文注释；质量优先；技术分歧主代理直接裁定；每轮至少一条只读学习线；启动游戏前先读 console.log 无报错；收尾更新 STATE/QUEUE 并释放门禁锁 |
| 主代理裁定 | 采用官方 `trigger_finale + SPAWN_FINALE + 官方 FinaleEscape* + env_outtro_stats` 完整链，而非 QUEUE 所写“旧 trigger_multiple 最小改法”；删除移动 `func_train/path_track` 链改静止卡车；删除全部死接线不保留“禁用态” |
| 子代理建议（学习线） | G1 补 `SPAWN_RESCUE_VEHICLE(0x8000)`；G2 补 `env_outtro_stats + RollStatsCrawl`；G3 登车前 Kill `survivor_start_1..4`；G4 建议 `TruckCheck` 直接连 `FinaleTrigger` 保留 `pCaller=CTriggerMultiple`（本轮未采纳，仍经 `FinaleBoardRelay`，探针 4 人全部正确登车站位，风险见 §6） |
| 只读学习线 | 子代理 `R677只读学习c3终局链` 已交付并整理入 `reports/r677_study_c3_finale_chain.md`（43,040 B）与 `reports/r677_study_c3_finale_chain_sources.json`（25,171 B）；全程只读，未启动游戏/编译/改仓库 |

---

## 2. 实现改动

### 2.1 `tool/coord2map.mjs`（+171/−29）

1. **触发点**：`trigger_finale` 点实体 `FinaleTrigger`，`model=models/props/terror/hamradio.mdl`，`origin=(4646.41,3009.11,483)`，`type=0`，`spawnflags=0`，**显式 `StartDisabled=0`**（此前不写该键会默认禁用，`ForceFinaleStart`/Use 不生效），输出 `FinaleEscapeStarted → FinaleRelay.Trigger`。
2. **导航属性区 ×6**：`attr_finale_room`（`spawnflags=64`，x±200/y±200/z0..z0+88）覆盖终局屋整层；`attr_rescue_vehicle`（`spawnflags=32768`，x±180/y±245/z floorTop−36..floorTop+6）只刷 463/483 地面，**东界 4466.41 刻意避开终局屋 area189 西界 4475**。
3. **静止卡车**：`prop_dynamic TruckProp`（`truck_nuke.mdl`）常驻 `(4286.41,3009.11,486)`；删除旧 `func_train/path_track` 驶回链。
4. **FinaleRelay**：`FinaleTrigger` 收到 `FinaleEscapeStarted` 后 1s 发 `FinaleTrigger.FinaleEscapeVehicleReadyForSurvivors`、`TruckCheck.Enable`；0s Kill `survivor_start_1..4`（官方终局阶段删除出生站位模式）。
5. **TruckCheck**：`trigger_multiple` 盒 `[4096.41,2764.41,447]–[4476.41,3254.41,611]`，`StartDisabled=1`、`spawnflags=1`、`wait=1`、`entireteam=2`、`allowincap=0`、`allowghost=0`，`OnEntireTeamStartTouch → FinaleBoardRelay.Trigger`。
6. **FinaleBoardRelay**：`FinaleEscapeForceSurvivorPositions` 0s、`FinaleEscapeFinished` 2.5s、`OuttroStats.RollStatsCrawl` 12.5s。
7. **终局站位 ×4**：无 `SurvivorName`、`Order=1..4`，落点 `(4392.41,3060.11,467)`、`(4412.41,3120.11,467)`、`(4392.41,2960.11,467)`、`(4286.41,2800.11,487)`（对应 NAV area 1049/1049/1353/1172）。
8. **logic_auto**：`OnMapSpawn attr_finale_room.ApplyNavAttributes` 1.0s 幂等补刷；另一条原 `attr_finale_room` 自动逻辑保留。
9. **死接线清理**：不生成 `ReturnBlock`、`ReturnNav`、`MapDirector`、`SurvivorPosForce/Release`、`FinaleRelay2`、`FinaleEnd(game_end)`、`TruckEngine`、`TruckPath*`。

### 2.2 `tool/nav_patch_spawn_attr.py`（新增，8950 B，全中文注释）

- 直接修改 `.nav` 每区 `TerrorNavArea::Save` 首字段 `spawn_attr`（u32），支持 `--area-ids/--rect/--zmin/--zmax/--attr/--clear`，写出后重新解析校验并逐区打印前后值。
- 本轮用途：city/highrise 旧 R675 NAV 各把 area 189 置 `0x40`；两图各把卡车环带 22 个 463/483 地面区置 `0x8000`（保留已有 0x40）。

### 2.3 测试 VMF/BSP/NAV 产物（VBSP-only，未烘焙、未打包 VPK）

| 地图 | VMF | BSP | NAV |
|---|---|---|---|
| city_c3 | 12,655,545 B / sha256 `062e822e7a49731b…` | 7,769,348 B / `96ca1e30f7033810…` | 13,792,000 B / `c2aa42f7415157bd…` |
| highrise_c3 | 12,655,545 B / `062e822e7a49731b…` | 7,771,572 B / `edd93f870d05a903…` | 13,792,000 B / `eb5a953120ebe2b8…` |

- 生成命令（两图同参，仅 `--name/--out-dir` 不同）：`node tool/coord2map.mjs --center 22.8170,108.3665 --radius 120 --name <map> --out-dir <dir> --game <L4D2> --weather clear --time-of-day night --no-game-write --no-osm --terrain proc --flat-ground --curbs --crosswalks --light-boost 0.22 --ambient-boost 0.90 --night-light-scale 0.20 --night-neon-gain 0.45 --tone-max 0.88 --seed 3004 --map-shape wide --wash-light 720`。
- 后处理：`r610_env_cubemaps.py inject`（16 cubemap、size 8）→ `vmf_normalize_ids.mjs`（50,290 id，字节增量 +0）→ VBSP exit 0（日志 `gen_*_r677_v6.log`/`cubemap_*_r677_v6.log`/`norm_*_r677_v6.log`/`vbsp_*_r677_v6.log`）。
- 两图 VMF 字节完全一致（生成器按同一布局/同一 seed，地图名不同不影响 VMF 文本），BSP 差 2,224 B 来自地图名长度等元数据。

---

## 3. 静态审计（`_r677_work/logs/static_audit_r677.json`，all_ok=true）

| 检查项 | city_c3 | highrise_c3 | 依据 |
|---|---|---|---|
| `trigger_finale` | 1（StartDisabled=0，origin 4646.41 3009.11 483） | 同左 | BSP ENTITIES |
| `func_nav_attribute_region` | 6 | 6 | 含 attr_finale_room/attr_rescue_vehicle |
| `info_survivor_position` | 8（出生 4 + 终局 4） | 8 | Order 1..4 终局无名站位 |
| `logic_auto` / `logic_relay` / `trigger_multiple` | 2 / 4 / 1 | 2 / 4 / 1 | — |
| `env_outtro_stats` | 1（OuttroStats） | 1 | 补 G2 |
| `prop_dynamic` | 1（TruckProp，4286.41 3009.11 486） | 1 | 静止卡车 |
| 死类 `game_end/env_entity_maker/func_train/path_track` | 0/0/0/0 | 0/0/0/0 | 死接线清零 |
| 死名实体/输出命中（ReturnBlock 等） | 全 0 | 全 0 | VMF 原文与输出目标双查 |
| 悬空输出 | 0 | 0 | 所有 target 均存在或 !activator/director |
| FinaleRelay 输出数 / 含 4 Kill | 6 / 是 | 6 / 是 | survivor_start_1..4 → Kill |
| FinaleBoardRelay 输出数 / RollStatsCrawl 12.5 | 3 / 是 | 3 / 是 | 补 G2 |
| NAV area189 spawn_attr | 0x00000040 | 0x00000040 | 静态读盘 |
| NAV 含 0x8000 区域数 | 22（均在环带 463/483 地面） | 22（同左） | 静态补丁校验 |
| NAV BFS 189→1049/1353/1172/158 | 10/8/70/44 跳全可达 | 10/8/70/44 跳全可达 | 邻接图 BFS |
| 全部 checks | 16/16 通过 | 16/16 通过 | all_ok |

---

## 4. 实机探针回归（第 13~16 轮调试后 v6 最终结果）

探针：`_r677_work/r677_finale_probe.py --map <city_c3|highrise_c3>` + `r677_finale_probe.nut.tmpl`；向测试 BSP 副本注入临时 `logic_script`，归档所有临时 loose 文件（不永久删除）。启动参数含 `-insecure +sv_lan 1 -console -windowed -w 1280 -h 720 -novid -condebug +sv_cheats 1 +map <map> coop`。

| 指标 | city_c3（v6） | highrise_c3（v6） |
|---|---|---|
| `ok` / `reason` | true / `official_finale_chain_ok` | true / `official_finale_chain_ok` |
| 耗时 | 53.7 s | 53.9 s |
| trigger states（ready/use_check/fallback/ack） | {'ready': 2, 'use_check': 2, 'fallback': 2, 'ack': 4} | {'ready': 2, 'use_check': 2, 'fallback': 2, 'ack': 4} |
| 仅主机负测被拒 `neg_rejected` | True | True |
| 真实 +use 启动 / Force 兜底启动 | False / True | False / True |
| `ESCAPED:` 人数 / 全登车后 | 4 / True | 4 / True |
| 提前结算 `premature_win` | False | False |
| 仅主机登车不结算 `host_only_no_win` | True | True |
| 卡车三时刻静止 `truck_static` | True（4286.41,3009.11,486） | True |
| 登车落点 NAV `board_areas_ok` | True（{'host_area': 1049, 'bot0_area': 1049, 'bot1_area': 1353, 'bot2_area': 1172}） | True（{'host_area': 1049, 'bot0_area': 1049, 'bot1_area': 1353, 'bot2_area': 1172}） |
| 脚本错误 `script_errors` | [] | [] |

关键 console 行（来自 `_r677_work/logs/finale_probe_console_<map>.log`）：

- city_c3：`[R677] PHASE_STARTED_ACK truck=4286.41,3009.11,486 trig=disabled=? state=4`；`[R677] PHASE_ALL_BOARDED host_area=1049 bot0_area=1049 bot1_area=1353 bot2_area=1172 count=4 team=0:alive=?,incap=false,hp=100,team=?,pos=4392,3060,463:1049|1:alive=?,incap=false,hp=100,team=?,pos=4412,3120,463:1049|2:al…`
- highrise_c3：`[R677] PHASE_STARTED_ACK truck=4286.41,3009.11,486 trig=disabled=? state=4`；`[R677] PHASE_ALL_BOARDED host_area=1049 bot0_area=1049 bot1_area=1353 bot2_area=1172 count=4 team=0:alive=?,incap=false,hp=100,team=?,pos=4392,3060,463:1049|1:alive=?,incap=false,hp=100,team=?,pos=4412,3120,463:1049|2:al…`
- `ESCAPED:` 行：city = ['ESCAPED: Nick', 'ESCAPED: Coach', 'ESCAPED: Rochelle', 'ESCAPED: Ellis']；highrise = ['ESCAPED: Rochelle', 'ESCAPED: Coach', 'ESCAPED: Ellis', 'ESCAPED: Nick']。

### 4.1 调试历程与根因（本轮实机证据）

1. **`StartDisabled` 必须显式为 0**：`trigger_finale` 不写该键时在现版游戏中处于禁用态，`ForceFinaleStart`/Use 不启动；加入 `StartDisabled:"0"` 后 state 可由 2→4。
2. **SPAWN_FINALE 静态写 NAV 可靠**：旧 NAV 在运行期 `ApplyNavAttributes` 时序不稳定，把 area189 `spawn_attr` 用 `nav_patch_spawn_attr.py` 静态写 0x40 后，全员站屋内即可通过 `AreAllSurvivorsInFinaleArea`。
3. **登车传送回出生屋根因**：第 8~9 轮只 `ESCAPED:` 2 人/全员被传回出生区 area158；源码 `OnForceSurvivorPositions` 优先按 `SurvivorName` 匹配强制站位。第 10 轮按官方 tutorial05 在 `FinaleRelay` 发出 `FinaleEscapeStarted` 后 Kill `survivor_start_1..4`，站位稳定在 1049/1049/1353/1172，`ESCAPED` 4/4。
4. **v5 首测回归定位**：加入 `attr_rescue_vehicle`（x 东界 4476.41）与终局屋 area189（西界 4475）重叠 1.41u 后，ForceFinaleStart 失效（state=2）。把 x 半宽 190→180（东界 4466.41）避开 area189 后 v6 双图恢复 PASS。本地 2009 源码 `terrornav.cpp:6126` 为按位 OR，但现版 server.dll 表现出覆盖效果；本轮按实机结果裁定避开重叠（未反汇编终判，信心 7.5/10）。
5. **真实 +use 仍未命中**：尝试蹲下+低头 0.22s 后 +use（phase35，站位 `(4606,3009,483)`），`PHASE_POS_USE_CHECK state=2` 无变化；改用官方 `ForceFinaleStart` 兜底（`PHASE_POS_FORCE_FALLBACK`→`PHASE_STARTED_ACK state=4`）。源码 `CFinaleTrigger::Use` 不要求 touch/look，但 `CTerrorPlayer::FindUseEntity` 用眼位朝向 96u 球搜索+锥角+遮挡，服务端 `SetAngles` 不改客户端视角；真实键鼠输入注入到游戏窗口的链路未解决。另曾因 VScript 无 `GetFlags` 方法导致 Think 异常中断，已删除该日志调用。
6. **反作弊类/脚本错误**：`script_errors=[]`、无 `Unknown command "+use"`；`NetProps.GetPropBool(e,"m_bDisabled")` 读取抛错，日志中 `disabled=?`，不影响功能判据（以 `state=4`/`ESCAPED:` 为准）。

---

## 5. 学习线吸收（`reports/r677_study_c3_finale_chain.md`）

- 官方链闭环：`trigger_finale`（点实体 studio 模型）→ Director 自动发 `FinaleEscapeStarted` → 载具/末波 `FinaleEscapeVehicleReadyForSurvivors` + 登车触发 → `OnEntireTeamStartTouch` → `FinaleEscapeForceSurvivorPositions` → 2s 后 `FinaleEscapeFinished` → `FinaleWon`/`finale_win`/`MissionWon`；coop 模式不会自动 `StartScenarioExit`，需 `env_outtro_stats.RollStatsCrawl` 滚动结束后的 `outtro_stats_done` 才离图（本轮 G2 已补实体与输出）。
- 官方 Deadline2/tutorial05 实测接线（`_r677_study/official_finale_vmf_dump.txt`）用于对齐本链的实体顺序与延迟；`SPAWN_RESCUE_VEHICLE(0x8000)`、`SPAWN_FINALE(0x40)` 来自 `terrornav.h:128,137` 源码枚举。
- 学习线指出的 G4（relay 发 `ForceSurvivorPositions` 丢 pCaller touch 集合）本轮未改：探针表明 relay 回退 `SurvivorCollector` 仍让 4 人全部正确登车，但部分倒地/缺席边界见 §6。

---

## 6. 边界、风险与信心评分

| 项目 | 信心 | 说明 |
|---|---|---|
| 双图官方链实机探针 PASS | 9.0/10 | v6 两图全 marker 通过，`ESCAPED` 4/4；测试 BSP 由 VBSP-only 编译，未烘焙 |
| 死接线清零/静态审计 | 9.3/10 | VMF+BSP 双查、输出悬空 0；仅非海岛 c3 分支生效，未影响海岛灯塔旧链 |
| NAV 0x40/0x8000 与 BFS | 9.0/10 | 静态读盘+工具校验+旧 NAV 拓扑复用；新 `nav_generate` 未重跑 |
| 真实 +use 按键启动 | 4.5/10（<7） | 仍未命中，靠官方 `ForceFinaleStart` 兜底；真人正常面对电台 +use 应走 `CFinaleTrigger::Use`，未实机证实 |
| 真实 Director 波次/坦克阶段 | 5.0/10（<7） | 探针在 `FinaleRelay` 手动发 `FinaleEscapeStarted`，未打完整波次；`urban_random.nut` 定时 `PanicEvent` 在 finale 内干扰未测（学习线 6/10） |
| `env_outtro_stats` 滚动与离图 | 5.5/10（<7） | 实体+12.5s `RollStatsCrawl` 静态存在，探针 2s 后结束未观测 `outtro_stats_done`/回大厅 |
| 真实 BOT 寻路进登车环带 | 5.0/10（<7） | 探针 `SetOrigin` 塞入；0x8000 已补但 BOT 是否主动踏入 `TruckCheck` 未实测 |
| 撞路/封路负测 | 6.5/10（<7） | 静态封路实体=0 + NAV BFS 全可达 + 仅主机不结算；未做真人全程行走碰撞测试 |
| `attr_rescue_vehicle` 与 area189 重叠语义 | 7.5/10 | 实机反推现版 DLL 覆盖并避开；本地 2009 源码为 OR，未反汇编终判 |
| 正式 BSP 烘焙/VPK/战役整体回归 | — | 本轮未做：仅 VBSP-only 测试 BSP+旧 R675 NAV；`final_packages`/已发布 VPK 未改；推广前需按正式链路烘焙/打包并回归 c1→c2→c3 战役 |

补充边界：`FinaleBoardRelay` 经 relay 发 `FinaleEscapeForceSurvivorPositions`（pCaller=relay），若存在倒地幸存者，`SurvivorCollector` 与 `TruckCheck entireteam allowincap=0` 的集合差异可能导致缺席；探针 4 人均存活未覆盖该边界。静止卡车外观/含 4 张 `info_survivor_position` 的真实 `OnForceSurvivorPositions` 站位方向已由日志验证（朝卡车中心），但未抓图目检；本轮按探针日志判据通过。

---

## 7. 交付物与来源

- 代码：`tool/coord2map.mjs`（+171/−29）、`tool/nav_patch_spawn_attr.py`（新增）
- 报告/统计：`reports/r677_c3_official_finale_chain.md`、`reports/r677_c3_official_finale_chain_stats.json`
- 学习线：`reports/r677_study_c3_finale_chain.md`、`reports/r677_study_c3_finale_chain_sources.json`
- 证据（`_r677_work/logs/`）：`finale_probe_result_city_c3.json`、`finale_probe_result_highrise_c3.json`、`finale_probe_console_city_c3.log`、`finale_probe_console_highrise_c3.log`、`probe_v6_*_stdout.log`、`static_audit_r677.json`、`gen_*_r677_v6.log`、`vbsp_*_r677_v6.log`、`privacy_scan_r677.json`
- 产物（`_r677_work/out/{city,highrise}/`）：`*_c3.{vmf,bsp,nav}`
- 隐私复扫：见 `_r677_work/logs/privacy_scan_r677.json`；本地提交仅含上述 6 个文件，未带既有 27 个未跟踪 JSON，不 push。
