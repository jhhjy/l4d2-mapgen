# R715 只读学习记录：L4D2 换关 / 官方终局链 / NAV 属性位与 cruise 结构修复依据

- 轮次：R715（学习线中间证据 + 主代理源码/实机复核汇编）
- 日期：2027-01-01（UTC+8）
- 性质：只读学习记录（无游戏启动、无编译、未改 `autopilot/repo/_r715_work`）；原始 T1/T2/T3 中间证据由 R715 只读学习线落在 `D:\L4D2_Work\_r715_study\tools\`，本轮主代理补充 `zombiemanager.cpp`/`director.cpp` 两处实机根因定位并汇编成本记录。
- 配套来源清单：`repo/reports/r715_study_sources.json`（同步 `_r715_study/sources.json`）。

---

## 0. 一句话结论

L4D2 的“换关”和“终局”是两套独立引擎机制：换关靠 `info_changelevel` 的 NAV `SPAWN_CHECKPOINT(0x800)` 区判定 + 全队触碰 + 区内无感染者 + checkpoint 门全关；终局靠 `trigger_finale` 电台 +USE 启动 + 全队站在 `SPAWN_FINALE(0x40)` 区，救援载具/登机是地图实体与 `SPAWN_RESCUE_VEHICLE(0x8000)` 锚点，`info_survivor_position` 的 Order 是全局共享序列。二者均不是“放个 brush 触发体就完事”。

---

## 1. 换关判定：`info_changelevel` + `prop_door_rotating_checkpoint`（T1 源码核实）

### 1.1 `info_changelevel` 的真实条件

- 类注册别名 `info_changelevel` / `trigger_changelevel`，继承 `CBaseTrigger`，KeyValue 只有 `map`、`landmark`（`server/terror/changelevel.h:17-61`）。
- 无 Use 回调，Touch 为空壳，判定走 1 秒一次 `ChangelevelThink`，并接受 `CheckpointDoorOpened/Closed` 输入（`server/terror/changelevel.cpp:344-352`）。
- 幸存者计入“区内”必须同时满足：触碰触发体、非 noclip、有 `LastKnownArea`、该 NAV 区带 `SPAWN_CHECKPOINT`；死亡/幽灵不计（`changelevel.cpp:297-300`）。
- **全部存活幸存者**都要在区内，任一不满足即 `m_isSurvivorOutside=true` 并阻断（`changelevel.cpp:417-418`）。
- 区内不能有存活感染者：感染者在触发体内且位于 `SPAWN_CHECKPOINT` 区即 `m_isZombieInside`（`changelevel.cpp:359`）。
- 必须能由实体世界中心在 NAV mesh 取到 Checkpoint；取不到则整个换关块跳过（`changelevel.cpp:362-363`）。
- checkpoint 所有门必须关闭；`m_isDoorOpen = !AreAllDoorsClosed()`，任一门开即 return（`changelevel.cpp:365-415`）。
- 冷却/去重只有 `m_isActivated` 一个标志，置位后不重入（`changelevel.cpp:626-630`）。
- `landmark` 是按 `targetname` 整串精确匹配 `info_landmark`；找不到不中止换关，仅位置清零（`changelevel.cpp:632-641`）。

### 1.2 `prop_door_rotating_checkpoint`

- 继承 `CPropDoorRotating`，`IsCheckpointDoor()` 为 true，仅幸存者可用（`server/props.cpp:7976-7991`）。
- 门本身不触发换关，只在开/关时向 2000 码内最近 `info_changelevel` 发 `CheckpointDoorOpened/Closed` 输入（`props.cpp:8182-8186`）。
- 本类**不存在** `OnMapSpawn` 或“条件不满足自动 Kill/Remove”路径（`props.cpp:8067-8080`）；c1/c2 上那三个会被 `logic_auto OnMapSpawn Kill` 的旧门是生成器自己挂的输出，非引擎行为。
- 门开关依赖 `SPAWN_CHECKPOINT` 位（`props.cpp:5468-5471`）：站位不在 CHECKPOINT 区时玩家无法开启 checkpoint 门。

### 1.3 SPAWN_CHECKPOINT 怎么进 NAV

- 两条来源：① `func_nav_attribute_region`/`point_nav_attribute_region` 的 `m_spawnflags` 位掩码（生成期、PostLoad、运行时 Spawn 及 `ApplyNavAttributes` 输入均施加，按位 OR，不清已有位；`terrornav.cpp:6086-6093`）；区域判定用“面积包围盒与区域体积相交（z +1u 容差）后对实体刷体 ClipRay，startsolid 才算落入”，不是区中心判定（`terrornav.cpp:6117-6126`）。② `info_changelevel` 世界包围盒相交且 `HasNodes` 的 NAV 区会被 `SetSpawnAttributes(SPAWN_CHECKPOINT)`（`terrornav.cpp:4855-4862`）。
- `.nav` 每区把 spawn 属性作为 4 字节落盘（`terrornavfile.cpp:151-152`），只存 `SPAWN_SAVED_ATTRIBUTES` 集内位，直接改该 4 字节与源码 `SetSpawnAttributes` 等价。
- checkpoint zone 收集：带 `SPAWN_CHECKPOINT` 且非退化的区按连通性洪泛，代码无最少区数/最小面积阈值，仅硬编码例外 `c4m4_milltown_b` area 529422（`checkpoint.cpp:788-795`）。
- 关键属性位：`SPAWN_FINALE=64(0x40)`、`SPAWN_PLAYER_START=128(0x80)`、`SPAWN_CHECKPOINT=2048(0x800)`、`SPAWN_RESCUE_VEHICLE=32768(0x8000)`、`SPAWN_EMPTY=2(0x2)`（`terrornav.h:118-155`）。

### 1.4 对生成器的直接规则

1. `info_changelevel` 触发体必须与可用 NAV 区重叠，且该区带 `SPAWN_CHECKPOINT`；仅“体积放在可走地面上”不够。
2. 出口前厅的 CHECKPOINT 区必须在主连通分量，且触发体/站位点采样不落在任何 `func_detail`/世界刷体实心内。
3. 门与触发体距离 `<= 2000`，门开关状态会直接阻断/解锁换关；若不需要门可关闭或按旧口径 Kill 门，但 Kill 后不要在后续探针中期待门状态。
4. `info_landmark` 的 `targetname` 必须与下一关 `info_changelevel.landmark` 字符串完全一致（c1→`cruise_c2_start`、c2→`cruise_c3_start`）。

---

## 2. 官方终局链（T2 源码核实）

### 2.1 必需机制

- `trigger_finale`（别名 `finale_trigger`）继承 `CBreakableProp`，是 `+use` 交互道具实体，**无 Touch 判定**；无 `model` 时 Spawn 告警并移除（`finaletrigger.cpp:47-48, 121-127, 252-253`）。
- 启动门控：所有存活（可选忽略倒地）幸存者的 NAV 区必须带 `SPAWN_FINALE`，否则只发 `waiting_checkpoint_button_used` 事件并 return（`finaletrigger.cpp:282-296`；`terrorfunctorutils.h:1177-1183`）。
- 推进路径：`Use()` → `DelayedFinaleStartThink` → `StartFinale(player)` → `TheDirector->OnFinaleStarted((FinaleType_t)m_type)`（`finaletrigger.cpp:346`；`director.cpp:5109-5113`）。引擎侧 `OnFinaleStarted` 的唯一触发来源就是 `CFinaleTrigger`（或外部 `ForceFinaleStart` 输入，同样先查全员在终局区）。
- KeyValue：`FirstUseDelay` / `UseDelay` / `startdisabled` / `type` / `scriptfile` / `VersusTravelCompletion` / `IsSacrificeFinale`；无 `spawnflags`、无 `StageCount`；`type` 默认 0=`FT_STANDARD`（`finaletrigger.cpp:75-81`；`director.h:110-119`）。
- 输入 16 个、输出 8 个：含 `FinaleEscapeStarted`、`FinaleEscapeVehicleReadyForSurvivors`、`FinaleEscapeForceSurvivorPositions`、`FinaleEscapeFinished`、`FinaleWon`、`FinaleLost`、`ForceFinaleStart` 等（`finaletrigger.cpp:51-74`）。

### 2.2 SPAWN_FINALE(0x40) 到底是什么

- 它是**终局作战/物资/刷怪候选区标签**，不是终局状态判定区；终局激活由 `trigger_finale` 驱动（`director.cpp:7117-7125`）。
- 物资 encounter：在 FINALE 区且有 `finalePopInfo` 的物资被加入终局物资池（`director_itemmanager.cpp:1059-1067`）。
- 威胁（Tank/Witch）不在 FINALE 区刷出（`director.cpp:6817-6821`）；普通尸潮在终局开始后只在 FINALE 区刷，预收集 `m_finaleSpawnSet` 的集合 = `SPAWN_FINALE` 且不在 `RESCUE_VEHICLE`/`RESCUE_CLOSET` 的区（`zombiemanager.cpp:1040-1044, 3549-3561`）。
- 漏标后果：电台门控恒 false（按了没反应）、物资不进终局池、可破坏物/威胁不享 finale 行为（`finaletrigger.cpp:285-296` 等）。
- **R715 新增教训（实机 + 源码）**：`zombiemanager.cpp::AccumulateSpawnAreaCollection` 还会过滤 `IsCompletelyVisibleToSurvivorTeam()` 且未雾化的区；露天小甲板的 FINALE 区可能全部被幸存者看到 → 候选集空 → `MOB SPAWN ERROR: ANYWHERE = Empty spawn area set`。终局刷怪区必须至少包含一部分被地形/甲板遮挡的区（如船体下层舱室），不能只标玩家站立的那一层。

### 2.3 SPAWN_RESCUE_VEHICLE(0x8000) 与载具

- 属性位 `0x8000`；收集所有 RESCUE_VEHICLE 区，取最深 NAV 区作为 Director 载具锚点 `m_rescueVehicleArea`（`terrornav.cpp:3646-3648`）；默认 blocked，终局且载具 ready（或脚本解锁）后才 `UnblockArea`（`terrornav.cpp:2357-2364`）。
- 安全出口区判定：RESCUE_VEHICLE | EMPTY | CHECKPOINT 任一属性即视为安全出口/载具区（`director.cpp:6647-6652`）。
- BOT 上车导航以 RESCUE_VEHICLE 最深区为锚点；为 NULL 时打 `ERROR: No RESCUE_VEHICLE area!` 并 Continue 不寻路（`survivorlegsenterrescuevehicle.cpp:137-144`）。
- 引擎无专用救援载具类，不 Spawn 载具实体；`SendInRescueVehicle` 只找 `trigger_finale` 发 `FinaleEscapeStarted`。载具本体是地图自己的 `prop_dynamic`/`prop_physics` + `func_tracktrain` + `path_track`（官方样例 `rescue_helicopter.vmf:122-355`），或毛刷+动画实体组合。
- 登机触发体：`trigger_multiple`，`entireteam=2`，`parentname` 指向载具轨道实体，`StartDisabled=1`（样例旁证）。

### 2.4 info_survivor_position 的两套用法与 Order 坑（R715 实机教训）

- 类 `CSurvivorPosition`，KeyValue：`Order` / `SurvivorName` / `SurvivorIntroSequence` / `GameMode` / `SurvivorConcept` / `HideWeapons`（`survivorposition.cpp:24-35`）。
- 用法一：开局/检查点出生落位（`playerspawn.cpp`）；要求最近 NAV 区 CHECKPOINT 与当前模式匹配。用法二：终局登车落位（`director.cpp::OnForceSurvivorPositions`，L5218–5298），收集地图上**全部** `info_survivor_position`，`unforcedPositions` 按 `GetOrderNumber()` 升序排序后依次分配。
- **坑**：如果地图同时有出生占位（默认 Order=0）与登机位（Order 1..4），`OnFinaleEscapeForceSurvivorPositions`（`director.cpp:5326-5357`）会把 Order=0 的出生点先分配给 BOT，导致主机在登机位、BOT 被传回出生点（R715 实测 `BOARD_POS active_saved=1 abandoned_left=0`）。修法：给出生占位设高 Order（如 10/11/12），登机位保持 1..4。若该关出生实际回退 `info_player_start`（无 CHECKPOINT 区），给出生占位加高 Order 不影响开局。

### 2.5 env_outtro_stats 与收尾

- `env_outtro_stats` 注册 `COuttroStats`，输入 `PZEndGame` / `RollStatsCrawl` / `RollCredits` / `SkipStateChanged`，输出 `OnOuttroStatsDone`（`envmessage.cpp:326-334`）。
- 非必需：缺失时引擎自动 Create；但不连 `RollStatsCrawl`/`RollCredits` 就没有结算面板/字幕滚屏，胜利后直接 `StartScenarioExit`（`envmessage.cpp:382-410`）。
- 官方 `FinaleEscapeFinished` → `OnFinaleEscapeFinished` → `StartScenarioExit`。终局后能否用 `info_changelevel` 切 credits 仅推断信心 6/10，未在官方样例找到实例，不推荐依赖。

### 2.6 终局最小可行清单（T2 汇总）

1. `trigger_finale`（有 `model`，type 0；本图 R715 用 `hamradio.mdl`）。
2. 一个或多个 `SPAWN_FINALE` 区，覆盖电台站位与终局作战区；另外保留部分被遮挡区供刷怪（R715 教训）。
3. 至少一个 `SPAWN_RESCUE_VEHICLE` 区在登机环带（供 BOT 锚点/安全出口判定），且不要与刷怪集合冲突（`m_finaleSpawnSet` 排除它）。
4. 终局阶段输出链：启动 → 载具就绪 → 登机触发 → `FinaleEscapeForceSurvivorPositions`（caller 为登机 trigger）→ `FinaleEscapeFinished`（R715 经 `TruckCheck` 直连 Force，`FinaleBoardRelay` 负责 2.5s Finished / 12.5s `RollStatsCrawl`）。
5. 登机位 `info_survivor_position` Order 1..4 + 8 个 `prop_dynamic` 站位点/环带（TruckCheck `entireteam=2`）。
6. `env_outtro_stats` + `RollStatsCrawl`/`RollCredits` 输出；缺失仅少结算面板。

---

## 3. 救援载具模型盘点（T3 只读盘点）

- 扫描 5 个官方 VPK（`left4dead2` + 3 个 dlc + `update`）共 **40,163** 条目，关键词命中 `.mdl` 候选 **123**，全部头部解析成功（v49，签名 `IDST`，hull bbox 在 mdl 偏移 104/116；多数 prop 的 view bbox 为零，需回退 hull）。
- 主推：`models/props_vehicles/helicopter_rescue.mdl`（`left4dead2`，157,204 B，vvd/vtx/phy/ani 齐，hull 1084.48×882.23×356.56u，reslists 28 条含 `c1m1_hotel.lst:4980`、`c5m5_bridge.lst:4050`）。
- 备选：`models/props_vehicles/chopper_generic.mdl`（hull 813.28×704.12×252.58，reslists 0 需自行 precache）、`models/props_swamp/ferry.mdl`、`models/props_vehicles/boat_cabin35ft.mdl`。
- R715 实际 c3 终局采用**毛刷悬停直升机**（不用外部 mdl），避开自定义图 precache/动画依赖；盘点结果供后续 bridge/maze 或载具外观升级选型使用。

---

## 4. R715 结构修复对后续地图的可复用规则

1. **门楣公式**：纵向墙 `wallY()` 的门楣刷体必须写 `z0+128..z1`，不能写 `z0..z0+128`；修一次影响所有纵墙门（c3 舰桥南北门恢复贯通）。
2. **出口安全屋布置顺序**：先让出口前厅地面连续并与主走廊同层 → 再放 `info_changelevel` + 门 → 实烘 NAV → 用 `audit_static` 验证 CHECKPOINT 区数/EXIT_BOX 重叠数/主分量。不要先在实心 `func_detail` 里放触发体再指望 NAV 自动贴合。
3. **终局刷怪区**：露天小场景不能只把玩家能看到的区域标 0x40；应把下层舱室/遮挡内舱一并纳入 `func_nav_attribute_region`，并在实机观察 `wave_spawn_count` 与 `max_infected`，不要只看静态区数。
4. **Order 全局性**：同一地图若有多套 `info_survivor_position` 用途（出生/检查点/终局），给非登机用途显式高 Order，登机位保留 1..N；只对需要的关卡加 Order，避免无意义改动其他关 VMF。
5. **冷烘 NAV 产物**：引擎 `nav_generate` 首次会给 BSP 补约 1.49MB `stringtable_dictionary.dct`，PAKFILE 条目 +1，几何未变；第二遍 `bsp_delta=0`，NAV 头 `bsp_size` 天然等于 BSP 长度。冷烘包不能走旧“基线 PAK 覆盖注入”，否则会抹掉 DCT。
6. **c2 通道宽度**：即使 3D 几何上柜位/站位点合法，仍需检查主连通分量是否到达；R715 把 c2 楼梯洞口前移 100u（[1180,1660]→[1080,1560]）后，上层建筑后墙前才有连续木甲板 NAV。

---

## 5. 未决问题（open questions）

1. `cruise_mech_script` 控制台 `gameplay_mech` 缺失脚本提示的来源（T1/T2 未覆盖；本轮未归因，机关脚本实际运行）。
2. c3 199 个 FINALE 区对终局物资池/Tank 不刷区/导演行为的长期影响（R716 待实测）。
3. `info_changelevel` 在终局后直连 credits 的可行性（T2 F37/F38，推断信心 6/10）。
4. `trigger_finale` `type=FT_CUSTOMPANIC(3)` 是否被现版游戏接受（T2 未决）。
5. 救援载具外观若改用 `helicopter_rescue.mdl` 的自定义 precache 清单与动画默认序列（T3 未实机验证）。
6. T1 未展开旧版 `trigger_changelevel`（`triggers.cpp:1662` 起）与 L4D2 `InfoChangelevel` 的行为差异。

---

## 6. 证据索引

| 标签 | 路径 | 说明 |
|---|---|---|
| T1 | `_r715_study/tools/t1_src/summary_t1.json`、`evidence_t1.md` | 换关/checkpoint 门/NAV 属性位 24 条源码发现 |
| T2 | `_r715_study/tools/t2_src/summary_t2_src.json`、`evidence_t2_src.md` | 终局链 39+ 条源码发现与最小配置 |
| T3 | `_r715_study/tools/t3_models/models_inventory_r715.json`、`evidence_t3.md` | 救援载具模型盘点（40,163 条目/123 候选） |
| E1 | `_r715_study/tools/evidence/layout_audit_r715.txt`、`layout_audit_r715.json` | 中间期布局/NAV 审计（早于最终 spawnfix，最终数以 `_r715_work/logs/audit_static_r715.json` 为准） |
| E2 | `_r715_study/tools/evidence/spawn_flow_check_r715.json` | 出生 NAV/站位流检查中间证据 |
| S1 | `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\changelevel.cpp/.h` | 换关判定源码 |
| S2 | `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\shared\terror\finaletrigger.cpp/.h` | 终局电台源码 |
| S3 | `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\director.cpp` | `OnFinaleStarted` / `OnForceSurvivorPositions` / `OnFinaleEscapeForceSurvivorPositions` |
| S4 | `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\zombiemanager.cpp` | `m_finaleSpawnSet` / `AccumulateSpawnAreaCollection` 可见性过滤 |
| S5 | `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\terrornav.cpp/.h`、`terrornavfile.cpp` | NAV 属性位与刷写 |
| S6 | `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\checkpoint.cpp`、`playerspawn.cpp`、`envmessage.cpp` | checkpoint zone、出生回退、outro |
| R1 | `_r715_work/logs/flow_probe_result_r715.json`、`attempt2_order_bug/`、`flow_probe_result_r715_attempt1_no_spawn_fail.json` | 终局两次失败与最终 PASS 实机证据 |
| R2 | `_r715_work/logs/audit_static_r715.json`、`navgen_cruise_c3_final.json`、`pak_final_audit_r715.json` | 最终静态/NAV/PAK 审计 |
