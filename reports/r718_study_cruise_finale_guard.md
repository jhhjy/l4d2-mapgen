# R718 只读学习线：`trigger_finale` 地图开关与 0x40 / 0x8000 守点安全闸的判定、性能、边界，附 cruise 三图双向实机探针与换关柜回归方案

- 日期：2027-01-01（Asia/Shanghai）
- 性质：只读学习线（**未启动游戏、未编译、未改 repo / autopilot / final_packages / 地图文件**；仅在 `D:\L4D2_Work\_r718_study\` 下写文件）
- 对应队列项：R718「cruise 守点机关安全闸按终局图精准化 + 双向实机探针」
- 证据总表：`D:\L4D2_Work\_r718_study\sources.json`（50 条来源 S0–S49，逐条含 `sha256 / bytes / mtime / 关键行号引文`）
- 静态证据：`tools\evidence\*.json`（5+1 份）；工具脚本：`tools\r718_*.py`（6 支）；探针模板：`probes\r718_*.nut.tmpl`（2 份）

---

## 0. 结论摘要（按重要性排序）

1. **Q1「用 `trigger_finale` 是否存在当 map 级开关」在 cruise 三图上成立且安全，`Entities.FindByClassname(null,"trigger_finale")` 可用。** 源码保证运行期类名恒为 `trigger_finale`（`finaletrigger.cpp:47-48` 两名同链接、`:150` Spawn 强制 `SetClassname("trigger_finale")`）；VScript 侧 `Entities.FindByClassname` 是全局实体链表线性扫描（`vscript_server.cpp:316-319,364-368,1528`；`entitylist.cpp:590-608`），文档明确「Pass 'null' to start an iteration」。cruise c1/c2 VMF 与正式包 BSP 里 `trigger_finale=0`，c3 恰 1 个（`FinaleTrigger`，`startdisabled=0`，模型 `hamradio`，原点 `1160 0 640`），且整张 VMF 没有任何输出向它发 `Kill/Disable`，因此 c3 整局该实体恒在、c1/c2 恒不在。全 27 图实体总数 74–761，单次调用开销可忽略（§3.3）。
2. **Q1 的边界：`trigger_finale 存在` ≠ `存在 0x40 FINALE 区`。** 全包扫描（S24）：`trigger_finale` 只在 city_c3、highrise_c3、metro_c3、cruise_c3 各 1 个；但 bridge_c1–c3、island_c1–c3、wheat_c1–c3、maze_c1–c3 共 12 图存在 0x40 区而**没有** `trigger_finale`（bridge 1/3/4、island 1/3/2、wheat 2/1/2、maze 2/2/2），skyisle 三图两者皆 0。故「按 `trigger_finale` 开关」只对 cruise 这种「终局图才有 0x40」的布局等价；bridge/island/wheat/maze 将来若给守点机关加同类闸，不能照搬这个开关条件。另外 `finaletrigger.cpp:121-127` 规定模型名为空时 Spawn 会 **UTIL_Remove 自己**，若以后有人放一个无模型的 `trigger_finale`，存在性开关会假阴性——作者须保证模型非空或改用 NAV 属性位判定。
3. **Q2 的核心发现（P1 级残余风险）：R718 候选的 `x >= 600` 半平面闸在 cruise_c3 上存在漏网。** `gen_cruise.mjs:1296-1299` 的 `attr_finale_room`（spawnflags 64）盒子是 `[600,-700,0]–[1720,700,648]`，但引擎 `CFuncNavAttributeRegion::InputApplyNavAttributes`（`terrornav.cpp:6099-6141`）是「凡与区域相交的 NAV 区，整区 `SetSpawnAttributes(旧|spawnflags)`」，**不切分区域**。cruise_c3 的 199 个 0x40 区里：
   - NAV bbox x 范围 **-425…2075**（远超 600）；区中心 x 范围 200–1850；
   - **20 个区**的 bbox 有 x<600 的部分（`finale_leak_r718.json`）；按区 bbox 面积求和口径，0x40 面积 8,530,000 中有 **2,041,250（23.93%）** 在 x<600；按 2D 网格并集去重口径，0x40 格点 140,150 中有 **53,125（37.91%）** 落在 x<600（`finale_box_cover_check_r718.json`）；
   - 距守点区（ID 3858，中心 (62.5,12.5,208)）最近的可站立漏网区是同层（z=208）**区 19**：bbox x[225,825] y[150,750]，其 x<600 部分距守点中心仅 **270.4u**，NAV 连接 **BFS 5 跳**可达（3858→3857→236→714→13→19，沿途 5 区均 0x0）；**区 20**（x[450,1025] y[-725,-150]，z=208）**4 跳**可达、距离 474.3u；20 个漏网区全部可达（`reachable_leak_count=20`，min hops=4）。
   - 具体反例：玩家站在 **(300,300,244)** → 落在区 19（attr **0x40**），但 x=300<600，当前候选闸 `R656_CruiseAllOutsideFinale()`（`mechanisms.mjs:138-150`）返回 true → 放行 → 触发空刷怪集事故（§4.1）。同一甲板 (300,0,244) 是区 310/485 均 0x0，说明不是「整层都为 0x40」而是**半平面与整区上色的错配**。
   - 反过来，x≥600 的非 0x40 格点有 **5,975** 个（`halfplane_false_block_points_x_ge_600_not_finale`），说明半平面闸同时存在「误压波」（保守但无害）。
4. **Q2 的后果链（为何漏网是 P1）：** `ForcePanicEvent` → `StartPanicEvent`（`director_scriptedevents.cpp:1908-1951`）→ 因任一存活幸存者 area 带 `SPAWN_BATTLEFIELD|SPAWN_FINALE` 且 `AllowCrescendoEvents()` 默认真（`director_scriptedevents.cpp:1847-1881,1994-1997`；`director_challenge.cpp:1070-1076`）→ `IsACrecendoEvent()` 为真 → 打标 `m_hasBattlefieldBeenUsed=true; m_isBattlefieldPanicEventActive=true`（L1931-1935）→ 2–4s 后 `SpawnMegaMob` 延迟到点 `SpawnMob(GetMegaMobSize())`（`zombiemanager.cpp:1448-1452,2252-2259`）→ `CollectSpawnAreas`（`zombiemanager.cpp:1899-1923`）在 `IsBattlefieldPanicEventActive()` 分支**只走 `m_battlefieldSpawnSet`**；全 27 图 `SPAWN_BATTLEFIELD(0x100)=0`，该集合恒空 → 刷怪区选择每次打 `MOB SPAWN ERROR: ANYWHERE = Empty spawn area set`（L2212-2213，混合站位时还有 L2198-2199）→ `m_pendingMobCount` 一直 50 卡住 → `STAGE_WAIT_FOR_COMBAT_TO_END` 每帧 `ValidatePendingMobCount()` 只在 common limit≤0 时才清（`zombiemanager.h:354-361`），而本图 limit>0，所以 pending 永不清、`m_panicStageTimer` 每帧被续 10s（`director_scriptedevents.cpp:1421-1429`）→ 永不到 `STAGE_DONE`（L1476-1492 才复位 `m_isBattlefieldPanicEventActive=false`）→ **整回合** 后续尸潮/特感/坦克刷怪入口都走空 `m_battlefieldSpawnSet`，直到换关；唯一复位点 `ResetPanicEvent()` 只在 `ResetNonVirtual()`（回合重置，L201-203/L1983-1991）被调。R716 实测对照：mixed 组 928 条空集报错、pending 卡 50；inside 组 spawned=0、max_pend=50（S31/S32）。
5. **Q2 的 0x8000 角色（`SPAWN_RESCUE_VEHICLE`）：** cruise_c3 仅 1 个 0x8000 区（区 55，attr **0x8040** = FINALE|RESCUE_VEHICLE，bbox x[675,925] y[175,450] z≈640，中心 (800,312.5,640)）——就是 `attr_rescue_vehicle` 刷子 `[680,180,632]–[920,448,648]`（`gen_cruise.mjs:1300-1308`）只擦到的那块。0x8000 与守点安全闸的**判定**无关：`IsACrecendoEvent` 只看 `0x100|0x40`（L1856）；`AreAllSurvivorsInFinaleArea` 的 `SurvivorsInFinaleScan` 只看 0x40（`terrorfunctorutils.h:1159-1190`）；0x8000 只影响（a）`CollateNavAreas` 把带 RESCUE_VEHICLE/RESCUE_CLOSET 的区从 `m_finaleSpawnSet` / `m_battlefieldSpawnSet` 排除（`zombiemanager.cpp:1036-1050`）→ 终局可用刷怪集 = 199−1 = **198** 区；（b）出口安全区语义（`director.cpp:6647-6652`）与撤离登机。对闸实现而言，区 55 同时带 0x40，应被算作危险区（我们的 81 盒并集已含它）。
6. **Q2 正确判定建议（两套可落地写法 + 一个待实机确认的 API）：**
   - **方案 A（推荐，零 API 风险）：保留 `trigger_finale` 开关 + 把 `x>=600` 换成「81 盒表」**：`finale_box_cover_r718.json` 的 `squirrel` 列表（每条 `[x0,x1,y0,y1,zlo,zhi]`，按层合并，共 81 盒，覆盖 199 区）逐盒做点包含（z 用 `origin.z` 与 `[zlo-36, zhi+36]` 带容差，或直接 `zlo-40..zhi+80`）。验证：5u 网格 158,100 采样点与 199 区并集比对 **0 漏 0 误**（S48/S49）；c3 单次判定最多 81 盒×4 玩家=324 次比较，只在 hold≥1 与 hold≥8 的等待窗口每 0.15s 调一次，开销可忽略；c1/c2 因无 `trigger_finale` 仍直接放行。
   - **方案 B（极简兜底）：按层阈值**：deck0 任意 x 都算危险（最大区「区 5」x[-425,825] y[-500,750] z=0 覆盖整层）、deck2 取 x≥225、deck3 取 x≥-25、deck4 取 x≥350（逐层最西 extent 的保守下界，坡道保守拦截）。实现 10 行以内，但比方案 A 多压一些其实安全的点。
   - **方案 C（待 1 行实机探针确认）：直接用 NAV 区属性位**。引擎语义最精确的判定是 `player->GetLastKnownArea()->HasSpawnAttributes(0x40|0x100)`。本轮已核实：VScript 里 **`NavMesh.GetNavArea(pos,0)` 与 `area.GetID()` 已被 R715/R716 实机探针验证可用**（`r716_prefinale_probe.nut.tmpl:154-162`），但 `area.GetSpawnAttributes()` 在本源码快照查不到绑定（`terrornav.cpp` 无 `DEFINE_SCRIPTFUNC`），是否有该方法是**未验证项**。R718 探针模板已内置 `R718AreaAttrApi(pos)`（`probes\r718_gate_probe.nut.tmpl`）在 P1 开场打一行 `host_attr_api=<值或-1>`：若返回 0x0/0x40 等数值，后续闸可改成 1 行 `NavMesh.GetNavArea(p.GetOrigin(),0)` + 属性位测试（仍需 `trigger_finale` 或 0x40 预检兜底空值/换关）。
7. **Q3 探针方案（最小集 P1–P5，已写成可替换占位符的模板 `probes\r718_gate_probe.nut.tmpl` 与 `probes\r718_hc_after_exit_probe.nut.tmpl`）：** 全部沿用 R715/R716 已验证的「派生探针 VMF 副本 + 额外 `logic_script`、不改正式包、由 Python 驱动读 `console.log` 断言」路线（§5）。其中 P4 是新增的「漏网区实证」场景（BOT0 钉 (300,300,244) 在 0x40 区但 x<600），用于把第 3 条的 P1 风险变成实机铁证/修复后回归。
8. **Q4 换关后急救柜状态回归（静态推演结论，待 P5 实机确认）：** c1→c2 真实 `info_changelevel` 换关会走 `OnBeginTransition(true)`（`changelevel.cpp:678-682` → `director.cpp:801-808`），新图 `OnMapLoaded` 后 `IsTransitioned()` 为真（`director.cpp:5865-5872,754-757`）；但 `prophealthcabinet.cpp:116-129` 的「换关自动已用」分支还要求 `checkpoint && !checkpoint->IsOutwardFacing()`。`m_outwardFacing = (info && info->IsValidChangelevel())`（`checkpoint.cpp:178-186`），而 c1/c2 各自只有 1 个 `info_changelevel` 刷体（`[1472,-240,640]–[1696,240,832]`，`map/landmark` 均非空且异于本图），其中点 (1584,0,736) 到 CHECKPOINT 区簇（6 区）bbox 中心的距离 c1 为 266.0u、c2 为 297.2u，都小于各自对角线 972.4u / 1043.1u（`OnRoundRestart` 的查找半径就是该对角线）→ `m_outwardFacing=true` → **不会**误标已用；预期换关后 c2 的 `cruise_health_cabinet_end` 仍 `m_isUsed=0`、柜周 `weapon_first_aid_kit_spawn` 仍有 2 个。P5 用 `r715_exit_probe` 正测 + `r718_hc_after_exit_probe` 同图注入来确认。

> 信心指数（见 §7）：Q1 = 9/10；Q2 漏网判定与后果链 = 8.5/10；Q3 探针设计 = 8/10（未实跑）；Q4 静态推演 = 7.5/10（`GetCheckpoint` 距离用半径近似，实机待 P5）。

---

## 1. 任务、输入与只读边界

| 项 | 内容 |
|---|---|
| 输入 | L4D2 源码快照 `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\`；R718 候选 `repo\tool\lib\mechanisms.mjs`（R656 模板 + 新闸）、`repo\tool\gen_cruise.mjs`；R716 基线 `_r718_work\baseline_final\gameplay_mech_r716.nut`；R716 生成输出 VMF `_r716_work\out_r716\cruise\*.vmf`；正式包 `final_packages\*.vpk`；既有报告 `_r716_study\study.md`、`repo\reports\r716_cruise_hc_finale_director.md`、`_r717_study\study.md`；R715/R716 探针资产 |
| 允许写入 | 仅 `D:\L4D2_Work\_r718_study\`（study.md、sources.json、tools/、probes/、tools/evidence/） |
| 禁止 | 启动游戏、编译、改动 repo / autopilot / final_packages / 地图文件 |
| 方法 | 源码逐行核对（并写入 sources.json 引文）；对正式包 VPK 做 BSP 实体与 NAV 静态解析；对 cruise VMF 做全量实体/接线解析；NAV 连接 BFS 可达性；轴对齐盒并集构造与网格采样验证；探针方案纸面推演（模板文件已落盘，供实机轮直接生成） |

---

## 2. 事实基线

### 2.1 源码事实表（全部行号已写入 `sources.json` 对应引文）

| 来源 | 行号 | 事实 |
|---|---|---|
| `finaletrigger.cpp`［S0］ | 47-48 | `LINK_ENTITY_TO_CLASS( finale_trigger, CFinaleTrigger )` 与 `LINK_ENTITY_TO_CLASS( trigger_finale, CFinaleTrigger )` 同指一类 |
| 同上 | 121-127 | 模型名为空 → `Warning("trigger_finale ... missing modelname")` + `UTIL_Remove(this)`，实体消失 |
| 同上 | 141-150 | `m_firstUseDelay<=0` → `STATE_READY_FOR_FINALE_USE`；末尾 `SetClassname("trigger_finale");`（**运行期类名恒为 trigger_finale**） |
| 同上 | 152-158 | 注释「Sometimes these get spawned by templates」→ 模板生成的同类也会通知 Director |
| 同上 | 191-194 | `Use()`：非生存模式需 `TheDirector->AreAllSurvivorsInFinaleArea()` 才能启动终局（说明终局触发自身也要求全员在 0x40 区） |
| `vscript_server.cpp`［S2］ | 316-319 | `CScriptEntityIterator::FindByClassname` → `gEntList.FindEntityByClassname(ToEnt(hStartEntity), szName)` |
| 同上 | 364-368 | `CScriptEntityIterator` 绑定描述：「Pass 'null' to start an iteration, or reference to a previously found entity to continue」 |
| 同上 | 1528 | `RegisterInstance(&g_ScriptEntityIterator, "Entities")` → 脚本里的全局 `Entities` 就是它 |
| `entitylist.cpp`［S3］ | 590-608 | `FindEntityByClassname`：`pStartEntity=NULL → FirstEntInfo()`，沿 `m_pNext` 线性遍历到 `ClassMatches(szName)` 命中为止，无索引、无缓存 |
| `terrornav.h`［S8］ | 116-138 | 位常量：`SPAWN_BATTLESTATION=0x20`、`SPAWN_FINALE=0x40`、`SPAWN_PLAYER_START=0x80`、`SPAWN_BATTLEFIELD=0x100`、`SPAWN_CHECKPOINT=0x800`、`SPAWN_RESCUE_VEHICLE=0x8000`（注意 0x100 才是 BATTLEFIELD，0x20 是给 BOT 站的 BATTLESTATION） |
| `terrornav.cpp`［S9］ | 6099-6141 | `CFuncNavAttributeRegion::InputApplyNavAttributes`：遍历 `TheNavAreas`，`areaExtent.hi.z+=1.0` 后 `regionExtent.IsOverlapping(areaExtent)` → `enginetrace->ClipRayToEntity(...areaExtent...)`，`tr.startsolid` 则 `area->SetSpawnAttributes(area->GetSpawnAttributes() | m_spawnflags)` —— **整区上色，不切分 NAV 区** |
| `director_scriptedevents.cpp`［S4］ | 1847-1864 | `NoSurvivorInBattlefieldOrFinaleScan`：存活幸存者 `GetLastKnownArea()->HasSpawnAttributes(SPAWN_BATTLEFIELD|SPAWN_FINALE)`（0x100|0x40） |
| 同上 | 1871-1881 | `IsAnySurvivorInBattlefieldOrFinaleArea()`：若 `m_hasBattlefieldBeenUsed` 直接 false（一次性）；否则全员扫描取反 |
| 同上 | 1908-1951 | `StartPanicEvent(waveCount,pPlayerActivator)`：L1910-1915 3.0s 节流（过早打印 `ERROR: It is too soon to restart a PanicEvent.` 并 return）；L1917 打印 `Panic event started.`；L1919 `m_panicEventRestartThrottle.Start(3.0f)`；L1922 `ClearPendingMobCount()`；L1929 `m_panicAttackWaveCount = waveCount ? waveCount : 1`；L1931-1935 `if (IsACrecendoEvent()) { m_hasBattlefieldBeenUsed=true; m_isBattlefieldPanicEventActive=true; ... }`；L1937-1949 未指定 waveCount 时按 `GetMapArcValue()<2` 打印 `Staring 1 wave panic event` / `Staring 2 wave panic event` |
| 同上 | 1421-1429 | `STAGE_WAIT_FOR_COMBAT_TO_END`：`GetPendingMobCount()>0` 则每帧 `m_panicStageTimer.Start(10.0f); ValidatePendingMobCount();` |
| 同上 | 1476-1492 | 计时到点且 `m_panicAttackCount >= m_panicAttackWaveCount && !bPanicForever` → `STAGE_DONE`、`m_isBattlefieldPanicEventActive=false`、`OnPanicEventFinished()` |
| 同上 | 1983-1991 / 201-204 | `ResetPanicEvent()`（清计时器与两标记）；唯一调用点 `ResetNonVirtual()`（回合重置） |
| 同上 | 1994-1997 | `IsACrecendoEvent() = IsAnySurvivorInBattlefieldOrFinaleArea() && TheDirector->GetChallengeMode()->AllowCrescendoEvents()` |
| `director_challenge.cpp`［S11］ | 1070-1076 | `AllowCrescendoEvents()` 读 mission 脚本值 `AllowCrescendoEvents`，默认 true |
| `zombiemanager.cpp`［S6］ | 1014-1050 | `CollateNavAreas()`：`m_finaleSpawnSet` = 0x40 且**不含** RESCUE_VEHICLE|RESCUE_CLOSET；`m_battlefieldSpawnSet` = 0x100 且不含同两位 |
| 同上 | 1448-1452 / 2252-2259 | `SpawnMegaMob()` 只启动 2–4s 延迟；到点 `Update()` 调 `SpawnMob(TheDirector->GetMegaMobSize())` |
| 同上 | 1899-1923 | `CollectSpawnAreas`：`IsFinale()` 分支优先（走 finale 集）；否则 `IsBattlefieldPanicEventActive()` 走 `m_battlefieldSpawnSet`（L1920-1923） |
| 同上 | 2193-2219 | 空集：`m_pendingMobLocation != ANYWHERE` 分支打 `Empty spawn area set, switching to ANYWHERE`；`ANYWHERE` 分支打 `ANYWHERE = Empty spawn area set`（两者都在 `!IsFinale() && !AreAllSurvivorsInFinaleArea()` 时不抑制） |
| `zombiemanager.h`［S7］ | 349-365 | `GetPendingMobCount`；`ValidatePendingMobCount()` 仅 `GetCommonInfectedLimit()<=0` 才 `ClearPendingMobCount()` |
| `director.cpp`［S5］ | 8145-8149 | `AreAllSurvivorsInFinaleArea()` → `SurvivorsInFinaleScan`（`terrorfunctorutils.h:1159-1190`，只查 0x40） |
| 同上 | 8153-8161 | `GetMegaMobSize()`：读 `director_private_zombie_megamobsize`/脚本值 `MegaMobSize` |
| 同上 | 1774-1778 | `AreAllSurvivorsInFinaleArea() && !IsFinale()` 时 `ShouldAllowSpecialSpawns` 返回 false（终局前全员在 0x40 区 → 不刷特感） |
| 同上 | 6643-6656 | 出口安全区统计：area 带 `SPAWN_RESCUE_VEHICLE|SPAWN_EMPTY|SPAWN_CHECKPOINT` 且不在初始 checkpoint → 算 safe area（0x8000 的用途之一） |
| 同上 | 754-757 / 801-808 / 5865-5872 | `IsTransitioned() = m_wasTransitioned || m_isTransitioning`；`OnBeginTransition(continuing)` 置 `m_isTransitioning=true` 与 `m_isScenarioRestart=!continuing`；`OnMapLoaded` 末尾 `m_wasTransitioned=m_isTransitioning; m_isTransitioning=false` |
| `prophealthcabinet.cpp`［S12］ | 114-154 | SpawnItems 三分支：L116-129 换关分支（`IsTransitioned() && !IsTransitionScenarioRestart() && !IsMapRestart()` 且 `checkpoint && !checkpoint->IsOutwardFacing()`）→ 标已用不出包；L131-146 常规 checkpoint 重叠(+150) → 出包；L147-154 最近 NAV 区 0x40 或（对抗）0x800 → 出包 |
| `checkpoint.cpp`［S13］ | 170-186 / 864-884 | `Checkpoint::OnRoundRestart`：在 `dist = ext.hi.DistTo(ext.lo)` 内找最近 `info_changelevel`，`m_outwardFacing = (info && info->IsValidChangelevel())`（L186）；`GetCheckpoint(pos)` 以 100u 步长（100→1000）做搜索盒与 checkpoint extent 重叠判断 |
| `changelevel.cpp`［S14］ | 218-230 / 678-682 | `IsValidChangelevel`：map 非空且 ≠ 当前图、landmark 非空；真实换关调 `TheDirector->OnBeginTransition(true)`（控制台 `map/changelevel` 不走此路） |

### 2.2 cruise 三图 VMF 实体核对（S28–S30、S23）

| 图 | 实体数 | `trigger_finale` | `finale_trigger` | `info_changelevel`(map/landmark) | `info_landmark` | `prop_health_cabinet` | `func_nav_attribute_region` | `logic_script` |
|---|---|---|---|---|---|---|---|---|
| cruise_c1 | 215 | **0** | 0 | 1：`cruise_c2` / `cruise_c2_start` | 2：`cruise_c1_start`(-2432,0,736)、`cruise_c2_start`(1584,0,736) | `cruise_health_cabinet_end` @1695,0,640 HC=2 | 0 | `urban_random`、`gameplay_mech`（+`cruise_mech_cmd` point_servercommand） |
| cruise_c2 | 234 | **0** | 0 | 1：`cruise_c3` / `cruise_c3_start` | 2：`cruise_c2_start`(-1792,0,96)、`cruise_c3_start`(1584,0,736) | `cruise_health_cabinet_end` @1695,0,640 HC=2 | 0 | 同上 |
| cruise_c3 | 163 | **1**：`FinaleTrigger` @1160,0,640，model `models/props/terror/hamradio.mdl`，spawnflags 0，**startdisabled=0**，type 0 | 0 | 0 | 1：`cruise_c3_start`(208,0,736) | `cruise_health_cabinet_finale` @1695,0,640 HC=2 | 2：`attr_finale_room` sf=64；`attr_rescue_vehicle` sf=32768 | 同上 + `OuttroStats`(env_outtro_stats) |

接线要点（S23）：
- c1/c2：各有 3 个 `logic_auto`，其中一条 `OnMapSpawn → checkpoint_exit:Kill`（只杀 `prop_door_rotating_checkpoint` 旋转门），**没有任何输出指向 `info_changelevel`/`info_landmark`**。
- c3：`FinaleTrigger` 输出 `FinaleEscapeStarted → FinaleRelay:Trigger`；反向指向 `FinaleTrigger` 的输入只有 `FinaleEscapeVehicleReadyForSurvivors`（FinaleRelay, delay 1.0）、`FinaleEscapeForceSurvivorPositions`（TruckCheck OnEntireTeamStartTouch）、`FinaleEscapeFinished`（FinaleBoardRelay, delay 2.5）；**全 VMF 无一条 `Kill` / `Disable` 指向 `FinaleTrigger`**。c3 的 `logic_auto` 还含 `OnMapSpawn → attr_finale_room:ApplyNavAttributes (delay 1.0)`（与 `gen_cruise.mjs:1317-1320` 一致，幂等补刷）。
- 结论：c3 的 `trigger_finale` 从地图加载到终局结束稳定存在；c1/c2 恒定不存在。

### 2.3 全包 27 图扫描（S24，9 套 `final_packages\*.vpk` 的 BSP 实体 + NAV 属性位）

| 图 | 实体数 | icl | `trigger_finale` | NAV 区数 | FINALE(0x40) | BATTLEFIELD(0x100) | CHECKPOINT(0x800) | RESCUE_VEHICLE(0x8000) |
|---|---|---|---|---|---|---|---|---|
| bridge_c1/c2/c3 | 74 / 92 / 89 | 0/0/0 | 0/0/0 | 125 / 483 / 177 | 1 / 3 / 4 | 0 | 0 | 0 |
| city_c1/c2/c3 | 737 / 610 / 761 | 1/1/0 | 0/0/**1**(4646.41,3009.11,483, dis=0) | 6585 / 8752 / 6955 | 0 / 0 / 243 | 0 | 43 / 70 / 2 | 0 / 0 / 9 |
| cruise_c1/c2/c3 | 112 / 142 / 100 | 1/1/0 | 0/0/**1**(1160,0,640, dis=0) | 1487 / 1501 / 1279 | 0 / 0 / 199 | 0 | 6 / 6 / 0 | 0 / 0 / **1** |
| highrise_c1/c2/c3 | 737 / 610 / 761 | 1/1/0 | 0/0/**1**(同 city_c3) | 6585 / 8752 / 6955 | 0 / 0 / 243 | 0 | 43 / 70 / 2 | 0 / 0 / 9 |
| island_c1/c2/c3 | 304 / 362 / 369 | 2/2/1 | 0/0/0 | 2974 / 3689 / 3479 | 1 / 3 / 2 | 0 | 0 / 0 / 1 | 0 |
| maze_c1/c2/c3 | 304 / 353 / 405 | 0/0/0 | 0/0/0 | 495 / 683 / 484 | 2 / 2 / 2 | 0 | 0 | 0 |
| metro_c1/c2/c3 | 494 / 493 / 525 | 1/1/0 | 0/0/**1**(4558.77,3137.06,-748, dis=0) | 1635 / 1576 / 1773 | 0 / 0 / 171 | 0 | 29 / 17 / 14 | 0 / 0 / 15 |
| skyisle_c1/c2/c3 | 107 / 107 / 107 | 1/1/1 | 0/0/0 | 1651 / 1651 / 1710 | **0 / 0 / 0** | 0 | 9 / 14 / 4 | 0 |
| wheat_c1/c2/c3 | 185 / 246 / 312 | 2/2/2 | 0/0/0 | 2793 / 3024 / 3090 | 2 / 1 / 2 | 0 | 0 | 0 |

（每包另有 `credits` 条目 12 实体、无 NAV，未列入。「icl」= `info_changelevel` 数量。）

守点机关横向对照（锚点来自 S24，脚本来自 S15/S18–S21）：

| 主题 | 守点脚本 | 守点锚点（c1/c2/c3） | 到最近 FINALE 区距离 | 本主题 FINALE 区 | `trigger_finale` | 脚本放波是否有闸 |
|---|---|---|---|---|---|---|
| cruise（R656） | `mechanisms.mjs` 内嵌 `gameplay_mech.nut`（三关同一份） | (0,0,208) 固定盒 x±120 y±72 z±60 | 守点区本身 0x0（c3：区 3858；c1 区 662/561；c2 区 188/215） | 0 / 0 / **199** | 0 / 0 / **1** | **有**（R716 半平面 → R718 加 `trigger_finale` 开关） |
| skyisle | `mechanisms.mjs` skyisle 模板 | 三印 (420,0,288)/(0,420,288)/(-420,0,288) | 全图无 FINALE | **0 / 0 / 0** | 0 | ForcePanicEvent 2 处（`mechanisms.mjs` skyisle 段），当前无风险 |
| bridge | `vscripts\bridge_gameplay.nut` | 运行时读 `bridge_mech_zone`：(5100,224,36)/(4920,224,36)/(5700,224,36) | 3075 / 3980 / 3100 | 1 / 3 / 4（R717 补的柜区） | 0 | ForcePanicEvent 2 处（L286/L294），**无闸**；锚点区 0x0 |
| city / highrise | `vscripts\city_gameplay.nut` | 运行时读 `city_mech_zone`：(2701.4,-302.1,456)/(3035.7,2572,516)/(1241.5,1743.8,499) | 无（c1/c2 无 FINALE）；c3 距 2208.8 | 0 / 0 / 243 | 0 / 0 / 1 | ForcePanicEvent 2 处（L271/L279），**无闸**；锚点与 c3 FINALE 不重叠 |
| metro | `vscripts\metro_gameplay.nut` | 运行时读 `metro_mech_zone`：(276.6,1524.6,-508)/(-388.9,1664.4,-508)/(1258.8,-44.7,-508) | 无 / 无 / 3269.8 | 0 / 0 / 171 | 0 / 0 / 1 | ForcePanicEvent 2 处（L252/L260），**无闸**；锚点区 0x0 |
| island / wheat（outdoor） | `vscripts\outdoor_gameplay.nut` | 运行时读 `outdoor_mech_zone`：island (2.8,-45.6,772.1)/(-406.4,1489.3,737.8)/(-334.1,1611.9,700.5)；wheat (236.7,-535.5,411.9)/(-305.1,1161.5,346.6)/(373.1,622.2,369.5) | island 2786.8 / 2995.1 / 3915.7；wheat 3112.6 / 3535.5 / 2936.5 | 1 / 3 / 2（island）；2 / 1 / 2（wheat） | 0 | ForcePanicEvent 2 处（L277/L285），**无闸**；锚点区 0x0 |
| maze | 无守点脚本 | — | — | 2 / 2 / 2 | 0 | 无 |

> 横向结论：目前只有 cruise 的守点机关有安全闸问题（因为只有它把守点区与大量 0x40 区放在同一张图且距离近：最近的 0x40 区 270u）。其余主题的守点锚点都在 0x0 区、距本主题 FINALE 区 ≥2208u，且各自 FINALE 区只有 R717 补的 1–4 个柜子小区，守点期间正常站位不会踩进 0x40。**但这些脚本都没有闸**，一旦以后把某主题的守点盒挪近终局区（或使用同类闸时照搬 `trigger_finale` 开关而该图无 `trigger_finale`），就会复现 cruise 的隐患——建议在 §4.5 的通用建议里记录。

---

## 3. Q1：按地图是否存在 `trigger_finale` 来启用 `SPAWN_FINALE` 安全闸——安全吗？

### 3.1 `Entities.FindByClassname(null,"trigger_finale")` 是否可用

- 可用，且语义与预期一致：`Entities` = `CScriptEntityIterator` 单例（`vscript_server.cpp:1528`）；`FindByClassname` 调 `gEntList.FindEntityByClassname(pStart, szName)`（L316-319），`pStart=NULL` 时 `FirstEntInfo()` 从头线性扫（`entitylist.cpp:590-608`），文档字符串明确写「Pass 'null' to start an iteration」（L367）。R715/R716 探针已在实机反复使用 `Entities.FindByClassname(null, ...)`（`_r716_work\r716_prefinale_probe.nut.tmpl:100-103,192,204,217`）。
- 兼容 `finale_trigger` 别名：两链接名都指向 `CFinaleTrigger`（`finaletrigger.cpp:47-48`），且 `Spawn()` 末尾无条件 `SetClassname("trigger_finale")`（L150）。所以哪怕地图作者写的是 `finale_trigger`，运行期查 `trigger_finale` 也能命中。唯一例外是模型名为空时 Spawn 直接 `UTIL_Remove`（L121-127），此时不命中——这属于地图作者错误，不属于本闸的误判。
- 未发现任何脚本/引擎会在非换关期间删除或改名 `trigger_finale`（`finaletrigger.cpp` Spawn→Use 流程里没有 `SetClassname` 其它调用；`Use` 仅改 `m_triggerState`）。模板生成场景（L152-158 注释）在 cruise c3 不使用（VMF 里 `FinaleTrigger` 是直接实体，无 `point_template` 引用它）。

### 3.2 cruise 三图的实体生命周期

- c1 / c2：VMF `trigger_finale=0`、`finale_trigger=0`，BSP 实体（S24）同样 0 → 闸函数里 `FindByClassname(null,"trigger_finale")==null` 恒真 → 直接 `return true`（放行）。c1/c2 原本就没有 0x40 区（S24），不放行反而是 bug；R718 候选在此修复了 R716 旧版「c1/c2 也套 x≥600」的误伤（R716 基线 `gameplay_mech_r716.nut:109-120` 无开关）。
- c3：恰 1 个 `FinaleTrigger`（`dis=0`，origin 1160,0,640，模型 hamradio）→ `FindByClassname != null` 恒真 → 进入危险区判定（当前的 x≥600，问题见 §4.2）。VMF 接线审计（S23）确认无任何 `Kill`/`Disable` 输出指向它；`TruckCheck`/`FinaleRelay`/`FinaleBoardRelay` 只向它发 `FinaleEscape*` 输入，不会移除。
- 该实体在终局触发后仍存在（`m_triggerState` 只是状态字段变化），所以闸在终局期间也仍走危险区判定——这是保守的正确行为（终局阶段 `IsFinale()` 为真后 `CollectSpawnAreas` 会走 finale 集而非 battlefield 集，但压波本身不会造成问题，只是延迟）。

### 3.3 性能定量

- `FindEntityByClassname(null, ...)` 是 O(N) 链表线性扫（`entitylist.cpp:594-605`），每个实体一次 `ClassMatches`。
- 全 27 图实体总数范围 **74（bridge_c1）… 761（city_c3/highrise_c3）**；cruise 三图为 **112 / 142 / 100**（S24）。因此单次调用最多 ~761 次比较。
- 调用频率：只在 `hold>=1.0 && WAVES<1` 与 `hold>=8.0 && WAVES<2` 两个「待放波窗口」每 0.15s 调一次（`mechanisms.mjs:292,300`），波次发出后就不再调用；最坏情况（队友长期站在 0x40 区导致两波都被压）约 2×每秒 6.7 次 × 持续 15s ≈ 200 次调用 → 最坏 200×761≈15 万次 `strcmp` 级比较/15 秒；正常情况（全员在安全区）只有 2 次调用（hold≈1s 与 hold≈8s）。
- 对比 R656 同一脚本每 0.15s 已经在做的 `Entities.FindByClassname(p,"player")` 循环（c3 实体 100 个）与自身 `GetOrigin/GetHealth` 调用，新增开销同级，可忽略。**不需要缓存结果**（缓存反而带来「模板迟生成 `trigger_finale`」的时序风险，`finaletrigger.cpp:152` 明说模板生成存在）。

### 3.4 Q1 结论与边界

1. **结论**：在 cruise 三图上，用 `trigger_finale` 存在性做地图级开关**是安全且必要的**（它把 c1/c2 从旧闸的误伤里解放出来，同时不影响 c3 的保护）。
2. **边界 A（等价性只在 cruise 成立）**：`trigger_finale` 存在 ⇒ 有 0x40 区（city/highrise/metro c3 与 cruise c3 均如此）；但反过来不成立——bridge_c1–c3、island_c1–c3、wheat_c1–c3、maze_c1–c3 共 12 图有 0x40 区却无 `trigger_finale`（都是 R717 补的柜子单区）。如果将来这些图的守点脚本需要同类闸，**不能**用 `trigger_finale` 开关（会永远放行），应改成「NAV 区属性位」或「守点盒与 0x40 区不重叠」的设计保证。
3. **边界 B（空模型 trigger_finale）**：`finaletrigger.cpp:121-127` 空模型自删 → 存在性开关假阴性。作者规范：`trigger_finale` 必须给合法 `model`（cruise c3 为 `models/props/terror/hamradio.mdl`）。
4. **边界 C（终局开始后闸仍生效）**：终局开始后 `IsFinale()` 为真，`CollectSpawnAreas` 走 `m_finaleSpawnSet`（198 区），不再走空地雷 `m_battlefieldSpawnSet`；此时闸若仍压波只是少放两波，不引发事故。可接受。
5. **边界 D（闸只看存活）**：`R656_CruiseAllOutsideFinale` 跳过 `hp<=0` 的玩家；引擎 `NoSurvivorInBattlefieldOrFinaleScan` 同样只统计 `player->IsAlive()`（L1852）。二者一致：倒地未死（hp>0）仍算，真正死亡不算。挂边（hanging）玩家 `GetHealth` 可能 >0，仍算——保守正确。

---

## 4. Q2：`0x40` / `0x8000` 下守点机关的正确判定、性能与边界

### 4.1 引擎侧「正确判定」与故障链（为什么安全闸绝不能误放行）

**正确判定**（引擎原话）：
- 触发体/守点脚本发 `ForcePanicEvent` → `CDirectorScriptedEventManager::StartPanicEvent(waveCount=0, ...)`（`director_scriptedevents.cpp:1908`）；
- `IsACrecendoEvent() = IsAnySurvivorInBattlefieldOrFinaleArea() && AllowCrescendoEvents()`（L1994-1997）；
- `IsAnySurvivorInBattlefieldOrFinaleArea()` 扫描每个存活幸存者的 `GetLastKnownArea()`，命中 `HasSpawnAttributes(SPAWN_BATTLEFIELD | SPAWN_FINALE)`（0x100|0x40）即「有」，且一次性：`m_hasBattlefieldBeenUsed` 置真后恒返回 false（L1847-1881）；
- `AllowCrescendoEvents()` 默认 true（`director_challenge.cpp:1070-1076`），除非 mission 脚本写 0。

**故障链（即 §0 第 4 条，全部有行号）**：
1. `StartPanicEvent` 通过节流并在 L1931-1935 打标 `m_hasBattlefieldBeenUsed = true; m_isBattlefieldPanicEventActive = true;`（仅当 `IsACrecendoEvent()` 为真）；打印 `Staring 1/2 wave panic event`（按 `GetMapArcValue()`，L1937-1949）；同时 `ClearPendingMobCount()`（L1922）。
2. 2–4s 后（`SpawnMegaMob` 延迟，`zombiemanager.cpp:1448-1452,2252-2259`）调 `SpawnMob(GetMegaMobSize())` → `SpawnMob` 增 pending（L1356）→ `CollectSpawnAreas`（L1899-1923）：`IsFinale()` 为假，进 `else if (IsBattlefieldPanicEventActive())` 分支，把 `m_battlefieldSpawnSet` 合并进 `spawnSet`（L1922）——全 27 图 `SPAWN_BATTLEFIELD=0`（S24），该集合大小 **0**，且没有兜底（`AccumulateSpawnAreaCollection(..., ANYWHERE, ...)` 里对空集合只打日志）。
3. 每次尝试选点都打印 `MOB SPAWN ERROR: ANYWHERE = Empty spawn area set`（L2212-2213；若 `m_pendingMobLocation != ANYWHERE` 则先打 `Empty spawn area set, switching to ANYWHERE` L2198-2199）。由于 pending 一直 >0 且 infected 数=0 < limit，`ZombieManager::Update` 每帧重试 → 刷屏（R716 mixed 组 6s 内 928 条，S32）。
4. Director 侧 `STAGE_WAIT_FOR_COMBAT_TO_END` 每帧看到 pending>0 → `m_panicStageTimer.Start(10.0f)` 续期 + `ValidatePendingMobCount()`（`director_scriptedevents.cpp:1421-1429`）；后者只在 common limit ≤0 时清 pending（`zombiemanager.h:354-361`），本图 limit>0 → 永不清 → 计时永不到点 → 永远到不了 `STAGE_DONE`（L1476-1492 才会把 `m_isBattlefieldPanicEventActive=false`）。
5. 于是 `m_isBattlefieldPanicEventActive` 在**整回合剩余时间**保持 true（`m_hasBattlefieldBeenUsed` 也 true）。此后任何普通 mob / 特感 / Tank 的 `CollectSpawnAreas` 都会命中 `IsBattlefieldPanicEventActive()` 分支 → 全部走空 `m_battlefieldSpawnSet` → 全回合不再刷出任何普通感染者/特感/坦克（直到换关重置）。
6. 唯一挽回入口 `ResetPanicEvent()`（L1983-1991）只由回合重置 `ResetNonVirtual()`（L201-204）调用——正常推进中不会发生。

> 这就是为什么「闸」宁可多压波也不能误放行：一旦在 0x40 区误触发一次 `ForcePanicEvent`，代价是**整关刷怪系统瘫痪**，不是少刷一波的问题。

### 4.2 `x >= 600` 半平面闸在 cruise_c3 的漏网（本轮核心发现）

**源头**：`gen_cruise.mjs:1289-1299` 的 `attr_finale_room` 刷子 `[600,-700,0]–[1720,700,648]`（spawnflags 64），是为了解决 R715 发现的「只标甲板层 z=640 时终局 78 区全被可见性过滤、终局 4 波刷 0 只」（注释 L1291-1295）而扩大覆盖到船体下层舱室的。**但引擎不是按刷子范围裁区，而是整区上色**（`terrornav.cpp:6099-6141`：只要 `regionExtent.IsOverlapping(areaExtent)` 且 `startsolid`，就 `area->SetSpawnAttributes(旧|m_spawnflags)`）。结果 199 个大 NAV 区里凡是与刷子相交的整块都被涂成 0x40，其实际 x 范围被拉宽到 **-425…2075**（S25：`finale_min_bbox_x=-425`、`finale_max_bbox_x=2075`；区中心 x 最小 200、最大 1850）。

**漏网统计**（S25/S26/S49）：
- 199 个 0x40 区中，**20 个**的 bbox 有 x<600 部分（`leak_finale_areas_n=20`），全部从守点区 3858 经 NAV 连接可达（`reachable_leak_count=20`），最少 4 跳。
- 面积口径：`finale_total_area_xy=8,530,000`，其中 `finale_area_xy_west_of_600=2,041,250` = **23.93%**（按区 bbox 矩形求和，含层间 2D 重叠重复计数）；2D 并集去重网格口径：0x40 格点 140,150 中 x<600 的 **53,125 = 37.91%**（5u 网格，S49）。
- 同层（z=208，玩家可走同一甲板直达）最近的 2 个漏网区：
  - **区 19**：bbox x[225,825] y[150,750] z=208（中心 525,450）；其 x<600 部分距守点中心 **270.4u**；BFS 5 跳（3858→3857→236→714→13→19，前 5 区 attr 0x0）。
  - **区 20**：bbox x[450,1025] y[-725,-150] z=208（中心 737.5,-437.5）；距守点中心 x<600 部分 **474.3u**；BFS 4 跳（3858→3857→236→714→20，中间均 0x0）。
  - 其余 18 个漏网区分别在 deck0（区 5 最大 x[-425,825] y[-500,750] z=0——**整层甲板底舱都是 0x40**，其 x<600 部分距守点中心 2D 距离 0）、deck2 夹层/z≈304-416 等；20 区全表见 `finale_leak_r718.json` 的 `reachable_leak_finale`。
- **可直接复现的反例点**：(300,300,244) → 区 19（0x40），x=300<600；R718 候选闸对它返回 true → 放行 → 按 §4.1 触发全回合故障。P4 场景（§5）就是它的实机探针。
- 反向误差：x≥600 但非 0x40 的格点 **5,975** 个（半平面会把这部分玩家当成危险而压波；如某些层/边角在 x≥600 却无 0x40 区）→ 保守但无害，也说明半平面并不能精确表达 0x40 集合。
- 版本对照：R716 旧版（`_r718_work\baseline_final\gameplay_mech_r716.nut:109-120`）无地图开关，直接 `x>=600 → false`；在 c3 上它与 R718 候选（`mechanisms.mjs:138-150`）等价，同一批 20 个漏网区**两版都有**。R718 的 `trigger_finale` 开关只改变 c1/c2（旧版在 c1/c2 也会对 x≥600 压波——由于 c1/c2 无 0x40，那是纯误伤；新版放行）。

### 4.3 `0x8000`（RESCUE_VEHICLE）的准确角色与交互

- cruise_c3 的 0x8000 只有 **1 区**：区 55，attr **0x8040**（FINALE|RESCUE_VEHICLE），bbox x[675,925] y[175,450] z≈640（中心 800,312.5）。它来自 `attr_rescue_vehicle` 刷子 `[680,180,632]–[920,448,648]`（`gen_cruise.mjs:1300-1308`；注释说明特意与含电台/柜前的大区 id11 留 5u 间隙，避免把整片主甲板涂成 0x8000）。
- 与安全闸判定无关：
  - `IsACrecendoEvent` 的危险位只有 0x100|0x40（`director_scriptedevents.cpp:1856`）；
  - `AreAllSurvivorsInFinaleArea` 只看 0x40（`terrorfunctorutils.h:1179`）；
  - `CFuncNavAttributeRegion` 对 0x8000 的上色方式与 0x40 完全相同（整区 OR）。
- 与终局刷怪的交互（重要但非本轮闸问题）：`ZombieManager::CollateNavAreas`（`zombiemanager.cpp:1040-1044`）把 `SPAWN_FINALE && !(SPAWN_RESCUE_VEHICLE|SPAWN_RESCUE_CLOSET)` 的区放入 `m_finaleSpawnSet` → c3 终局可用终局刷怪区为 **199−1=198**（区 55 被排除）。`m_battlefieldSpawnSet` 同理排除（但 c3 无 0x100 区，始终空）。另外 `director.cpp:6647-6652` 把 0x8000 区算作出口安全区（与登机相关）。
- 对本轮闸实现的含义：区 55 既是 0x8000 也是 0x40，应算危险区。方案 A 的 81 盒表按「所有 0x40 区」并集构造，已包含区 55（数据见 `finale_box_cover_r718.json` 的 z=640 层），P2 的 (1040,0,644) 在区 11（0x40 非 RV），P1/P4 不涉及 0x8000。故 0x8000 无需在闸里单独判断；只要闸覆盖 0x40 全量即可。

### 4.4 各主题守点机关在 0x40/0x8000 下的暴露面（横表见 §2.3）

- **cruise**：唯一需要闸的主题（守点区同图 270u 外就是 0x40）。c1/c2 无 0x40 → 放行；c3 有 199 个 0x40 → 需要精确闸（§4.5）。
- **skyisle**：三图 FINALE=0、无 `trigger_finale` → 当前任何写法都不会触发空 battlefield 集；其 `ForcePanicEvent` 两处无闸也安全。若未来给 skyisle 加终局结构，再评估。
- **bridge / island / wheat / maze**：有 0x40（1–4 个 R717 柜区，仅用于让柜子出急救包，非终局）且无 `trigger_finale`；但守点锚点区 0x0，距最近 0x40 区 2786–3980u，正常守点站位不会进入 0x40。
  - 风险点：这些图的守点脚本没有闸；只有当玩家跑进那 1–4 个 0x40 柜区（距守点区 >2700u，基本不可能在 16s 守点内）时才会误触发，实际风险低；且它们若照搬「trigger_finale 开关」会因无 `trigger_finale` 而永远放行 → 等于没闸。因此**通用建议**：要么所有守点脚本改用「NAV 区属性位（若可用）/盒表」精确判定，要么在守点盒设计阶段保证守点盒与 0x40 区不相交并记录审计数字。
- **city / highrise / metro**：c3 有 `trigger_finale` 与大量 0x40（243/243/171）+ RV（9/9/15），但守点锚点距 FINALE 2208/3269u → 无风险；这三个 c3 也符合「终局图有 0x40 且存在 trigger_finale」，将来若给它们的守点脚本加闸，`trigger_finale` 开关语义成立，但仍建议直接用 0x40 精确判定而不是 x 阈值。
- **maze**：无守点脚本，仅 2 个 0x40 柜区，无 `trigger_finale`。

### 4.5 方案对比、性能与边界清单

| 方案 | 判定 | 精确度 | 性能（c3，0.15s tick） | 实现/风险 |
|---|---|---|---|---|
| 现状 R718 候选 | `trigger_finale` 存在 → 任一存活玩家 `x>=600` 视为危险 | **有漏网**（20 区/23.93%~37.91% 0x40 面积在 x<600；最近 270u/4–5 跳）＋误压 5975 格点 | 每次 FindByClassname O(N≤761) + ≤4 次比较 | 已落地但 P1 风险 |
| **A（推荐）** | `trigger_finale` 存在 → 任一存活玩家落入 **81 盒**之一（带 z 段）视为危险 | **精确**：网格 158100 点 vs 199 区 0 漏 0 误 | 81×4=324 次区间比较/次；只在 hold 窗口调用；~0.02ms 级 | Squirrel 表 81 条（`finale_box_cover_r718.json` 的 `squirrel`）；需注意 z 容差（+36 玩家原点，盒 z 取 `zlo-40..zhi+80` 或直接 `zlo-36..zhi+36`，再加 ±24 容差） |
| B（极简） | `trigger_finale` 存在 → 按层阈值：deck0(z≈0–40) 任意 x；deck2(z≈150–320) x≥225；deck3 x≥-25；deck4 x≥350 | 偏保守（多压） | 4 次比较 | 10 行；但 deck2 层最大区 19 中心 525、其 x<600 部分整段覆盖 → 阈值必须 x≥225（不能 600）；坡道 z 过渡要保守 |
| C（待验证） | `NavMesh.GetNavArea(p.GetOrigin(),0)` → `area.GetSpawnAttributes() & 0x40` | 引擎同源，最精确 | 1 次 NAV 查询/玩家 | **API 可用性未证实**（源码快照无该绑定；P1 探针首帧会输出 `host_attr_api`）；若可用需处理 `GetNavArea` 返回 null（空中/掉落）→ 退回盒表或视为危险 |

**边界清单（须写入实现注释/测试）**：

1. **节流边界（3.0s，`director_scriptedevents.cpp:1910-1915,1919`）**：`R656` 里 `WAVES` 自增后不会再等 Director 回执。若第 1 波因闸被压到 `hold≈r` 才放（`r∈[1,8)`），第 2 波在 `hold=8.0` 的 tick 触发；两波间隔 `8.0−r` 秒。若 `r > 5.0`，间隔 <3.0s → 第 2 次 `StartPanicEvent` 被节流拒绝并打印 `ERROR: It is too soon to restart a PanicEvent.`，实际只放出一波，而脚本侧 `WAVES=2` 已记（不对账）。**建议**：要么 P2 释放阈值选 `hold≈3.5`（间隔 4.5s，两波都过）；要么实现里记「pending 补发」：若 `WAVES` 刚发过 <3s 再次发，就延后（例如用 `R656_PENDING_WAVE` 在 `now ≥ last+3.05` 再发）；或在验收里明确接受「压波 >3s 后只发一波」。
2. **全程被压（hold 16s 内无人回安全区）**：`hold>=16` 直接 DONE 并发奖励（`mechanisms.mjs:310-320`），`WAVES` 可为 0 或 1 → 玩家没挨尸潮却拿到补给（`reward_entities>=4` 仍 PASS）。这是当前设计取舍；若要严格，可在 DONE 时按 `WAVES<2` 记一条 `waves_skipped` 日志（不阻断奖励）。
3. **终局阶段**：终局开始后 `IsFinale()` 为真，`CollectSpawnAreas` 走 `m_finaleSpawnSet`（198 区，区 55 因 0x8000 被排除），此时闸若还因玩家在 0x40 而压波，只是少两波；不会损坏终局。若想更干净可加 `Director.IsFinale()` 分支直接放行，但**不建议**本轮顺手改（未验证 `Director.IsFinale()` 在 cruise gameplay_mech VM 里的可用性；R716 探针用过 `Director.IsFinale()` 成功，但那是独立探针脚本）。
4. **`ShouldAllowSpecialSpawns` 副作用**：`AreAllSurvivorsInFinaleArea() && !IsFinale()` 时 Director 主动不刷特感（`director.cpp:1774-1778`）。守点期间若全队（含 BOT）都被误钉/走进 0x40 区，即便闸生效不压波，特感也不会刷；这不是错误，但测试里若观察到「无特感」不要误判成 bug。
5. **`trigger_finale` 空模型自删**（`finaletrigger.cpp:121-127`）：见 §3.4 边界 B。
6. **模板迟生成**（`finaletrigger.cpp:152-158`）：若未来某图用 `point_template` 生成 `trigger_finale`，存在性会在中途翻转；不要缓存结果。cruise c3 不是模板生成，无此问题。
7. **z 容差与近似**：R656 的玩家原点在脚底 +36u（`mechanisms.mjs:35` 注释），盒表的 z 段来自 NAV 区高度（如 deck2 `[208.03125,208.03125]`）。盒判定必须做 z 带或直接把 z 段外扩（否则跳跃/台阶时原点 z 超出 208.03 会漏）；这也说明**不能只做 2D 判定**：区 5（deck0，z=0）与 deck2/3 在 2D 上有大面积重叠，2D-only 会把整层都当危险（更保守但会误压）。我们给的 81 盒已带 z 段。
8. **半平面误压**：x≥600 非 0x40 格点 5,975 个 → 玩家在那些安全位置也会被压波（例如终局前后某些 x≥600 的甲板边角），但不会引发事故，只是延迟；换成盒表后消除。
9. **c1/c2 回归**：c1/c2 没有 0x40，R718 开关让它们直接放行——必须由 P3 实机确认「x≥600 的 BOT 在这两图上仍正常放波」，防止把开关写成恒压波或恒放行的错误。

### 4.6 对 R718 候选的修复建议（供主代理裁定）

- **必须修（P1）**：把 `R656_CruiseAllOutsideFinale()` 的 `if (p.GetOrigin().x >= 600.0) return false;` 替换为「点落入 0x40 盒表任一盒 → return false」。数据直接拷贝 `D:\L4D2_Work\_r718_study\tools\evidence\finale_box_cover_r718.json` 的 `squirrel`（81 条 `[x0,x1,y0,y1,zlo,zhi]`）。实现要点：
  - 函数开头保留 `if (Entities.FindByClassname(null,"trigger_finale") == null) return true;`（c1/c2 直接放行，且避免对 c1/c2 做无意义的 81 次循环）；
  - z 判定：`fire_z = o.z - 36.0`（还原到脚底/NAV 面），盒 z 取 `zlo-24 <= fire_z <= zhi+24`（±24 容差覆盖台阶/跳跃；decks 间距 208u 不会串层）；
  - 2D 判定：`x0 <= o.x <= x1 && y0 <= o.y <= y1`；
  - 盒表放脚本顶层常量（`R718_FINALE_BOX <- [[...],...]`），不要每次函数调用重建数组。
- **建议（P2）**：节流边界（§4.5 第 1 条）：至少在 DONE 日志里输出 `waves=` 并对账；如需两波在延迟释放后仍都生效，释放阈值文档写「建议 hold≈3.5s 释放」或实现 pending 补发。
- **可选（P3）**：P1 探针若证实 `area.GetSpawnAttributes()` 可用（`host_attr_api` 非 -1），把闸改为 NAV 属性位判定（`(attr & 0x40) != 0` 才算危险），可彻底摆脱坐标表；在证实前默认用方案 A。

---

## 5. Q3：最小实机探针方案（P1–P5）

### 5.1 总体框架（全部复用已验证资产，不新建 BSP 生成器）

1. **探针地图**：按 R716 的派生法（`_r716_work\make_prefinale_probe_r716.py` 等）取 R718 候选正式包 VMF 的副本，追加一个临时 `logic_script`（vscripts=`r718_gate_probe`，由 `probes\r718_gate_probe.nut.tmpl` 做占位符替换后另存 `.nut`），BSP 编到 `_r718_work` 下的探针目录，**不进正式包**。
2. **同一 VM 读状态**：`gameplay_mech` 与探针脚本由同一 `logic_script` 机制加载，`R656_STATE/R656_HOLD/R656_WAVES/R656_VERIFY_DONE` 由 `<-` 写进共享根表，探针用 `getroottable()[name]` 读取（`R718Gv`），并直接调用 `R656_CruiseAllOutsideFinale()` 记录闸返回值（`gate=0/1/-1`）。
3. **驱动**：Python 驱动（沿用 `run_prefinale_r716.py` 的等待/键控/`console.log` 读取框架）：`map cruise_c3`（或 c1/c2）→ 等 `R718_GATE_PROBE_LOAD` → 轮询 `[R718] ...` 行直到 `END` → 解析断言；**启动键控前先读 console.log 确认无报错**（用户既定要求）。
4. **探针模板占位符**（3 个）：`__R718_SCENARIO__`（P1/P2/P3C1/P3C2/P4）、`__R718_PIN_BOT0__`（`Vector(x,y,z)` 或 `null`）、`__R718_RELEASE_HOLD__`（负数=不释放）。

### 5.2 共用站位与「已核对落区」

所有探针站位都在三层/二层甲板 z=208 面上（玩家原点 z = 甲板面+36 = 244），钉位用 `SetOrigin` + 零速度 + 12u 容差回拉（`R718Pin/R718Hold`，与 R716 `R716Hold` 同思路）。落区已用正式包 NAV 逐点核对：

| 地图 | 站位 | 坐标 | NAV 区 ID | attr |
|---|---|---|---|---|
| cruise_c3 | 主机（信标中心） | (0,0,244) | 3858 | 0x0 |
| cruise_c3 | 安全 BOT×3 | (30,-10,244) / (70,0,244) / (110,20,244) | 3858 | 0x0 |
| cruise_c3 | 闸测试位（P2） | (1040,0,644) | 11 | **0x40**（x≥600） |
| cruise_c3 | 闸测试位（P4 漏网） | (300,300,244) | 19 | **0x40**（x=300<600） |
| cruise_c1 | 主机 + 安全 BOT×3 | (0,0,244) / (30,-10,244) / (70,0,244) / (110,20,244) | 662 / 561 | 0x0 |
| cruise_c1 | 闸测试位（P3C1） | (1040,0,244) | 4722 | 0x0 |
| cruise_c2 | 主机 + 安全 BOT×3 | (0,0,244) / (30,-10,244) / (70,0,244) / (110,20,244) | 188 或 215 / 215 | 0x0 |
| cruise_c2 | 闸测试位（P3C2） | (1040,0,244) | 3 | 0x0 |

（信标判定盒 x∈[-120,120] y∈[-72,72] z∈[208,328]，上述主机与安全 BOT 均在盒内 ⇒ `R656_STATE` 会进入 ACTIVE 并稳定累计 HOLD；BOT0 钉在盒外时其余 3 人仍在盒内，守点计时不中断。）

### 5.3 场景表（最小集 5 个场景；P1–P4 用同一份模板换占位符）

| 场景 | 地图 | 站位（主机 + BOT0/1/2） | 释放 | 时长 | 期望探针/脚本日志 | 期望 console（断言） | 判定 |
|---|---|---|---|---|---|---|---|
| **P1 c3 真分支** | cruise_c3 | 主机 (0,0,244)；BOT×3 安全位；`PIN_BOT0=null`；`RELEASE=-1` | — | ≤36s（自然 DONE 在 hold≈16s，墙钟约 18–19s） | `BOOT ... level=3 tf_null=1 tf_loop=1 gate=1 host_attr_api=?`；`EVT state=ACTIVE`；`wave=1 fired hold=≈1`；`wave=2 fired hold=≈8`；`state=DONE ... waves=2`；`state=DONE reward_spawn_requested=1 reward_entities=N result=PASS`（N≥4） | `[R656][CRUISE] script_loaded`；`Panic event started.` ≥2；**`Staring 1/2 wave panic event` =0**（非 crescendo 路径，`director_scriptedevents.cpp:1937-1949` 只在 IsACrecendoEvent 分支里打印）；`STAGE_WAIT_FOR_COMBAT_TO_END -> STAGE_DONE` ≥1；`MOB SPAWN ERROR`=0；`too soon to restart a PanicEvent`=0；`wave=1 infected=` 快照 >0、`wave=2 infected=` >0；脚本错=0 | PASS 条件全满足；并记录 `gate=1`、`host_attr_api` 是否可用 |
| **P2 c3 假分支（延迟补发）** | cruise_c3 | 主机 (0,0,244)；BOT0 `PIN=(1040,0,644)`；BOT1/2 安全位；`RELEASE=3.5` | hold≥3.5 时把 BOT0 挪回 (30,-10,244) | ≤36s | `EVT` 在 hold=1.0~3.5 期间：`waves=0 state=ACTIVE gate=0 bot0_x=1040 bot0_area=11`（**不出现** `wave=1 fired`）；`RELEASE bot0 hold≈3.5 waves=0 gate=0`；随后下一 tick `EVT ... waves=1 gate=1` → `wave=1 fired hold≈3.5`；`wave=2 fired hold≈8.0`；`state=DONE waves=2 reward ... PASS` | `Panic event started.` =2（间隔≈4.5s，3s 节流不吞）；`Staring ...` =0；`too soon to restart` =0；`MOB SPAWN ERROR`=0；`STAGE_DONE` ≥1；`wave=1/2 infected=` 有值 | PASS：证明 (a) 任一玩家进危险区能压住第 1 波；(b) 回安全区会补发；(c) 两波都被 Director 接受 |
| **P3C1 / P3C2 c1/c2 无闸回归** | cruise_c1、cruise_c2 | 主机 (0,0,244)；BOT0 `PIN=(1040,0,244)`（x≥600）；BOT1/2 安全位；`RELEASE=-1` | — | ≤36s | `BOOT level=1/2 tf_null=0 tf_loop=0 gate=1 host_area=662/188`；从 hold=1 起 `waves=1` 正常触发（`gate=1` 且 `bot0_x=1040`），hold≈8 `waves=2`，DONE PASS | `Panic event started.` ≥2；`Staring ...` =0；`MOB SPAWN ERROR`=0；`too soon`=0；`STAGE_DONE` ≥1 | PASS：证明开关没把 c1/c2 误压（若写成恒检查 x≥600，本场景会 FAIL：waves=0 直到 DONE） |
| **P4 c3 漏网区实证（新）** | cruise_c3 | 主机 (0,0,244)；BOT0 `PIN=(300,300,244)`（区 19 **0x40**，x=300<600）；BOT1/2 安全位；`RELEASE=-1` | — | ≤36s（建议 25s 观察窗） | **当前候选闸下**：`EVT ... waves=1 gate=1 bot0_x=300 bot0_area=19`（闸没拦住）→ 随后 `wave=1/2 fired`，但 `SNAP` 里 `pend=50,cnt=0` 长期不变；**不会出现** `STAGE_DONE`；`[R656] state=DONE` 仍会到（16s 守点与闸无关）但 `wave=2 infected=0` | `Panic event started.` ≥1；**`Staring 1/2 wave panic event` ≥1**（证明被归类为 crescendo/battlefield 路径）；**`MOB SPAWN ERROR: ANYWHERE = Empty spawn area set` 大量（>20 条）**；无 `STAGE_DONE`；`wave=1/2 infected=0`；若修复（盒表）后重跑同一场景：应看到 `gate=0`（压波）且在 BOT0 回到安全区前不出现 `fired`、`Staring`=0、`Empty spawn area`=0 | 当前候选：**FAIL（复现 P1 风险）**；修好后：PASS（压住） |

**P2 时间边界补充（可选的 P2LATE 变体）**：把 `RELEASE` 设为 `8.6`（hold≥8.6 才释放）→ 第 1 波与第 2 波会在同一 tick 发（`R656_WAVES` 1→2 连续两 tick 内完成），Director 因 3s 节流拒绝第 2 次（打印 `too soon to restart a PanicEvent`），脚本仍记 `WAVES=2` → 记录为「已知边界」，与 §4.5 第 1 条一致；不建议作为验收失败项，除非实现了 pending 补发。

### 5.4 探针输出格式（`probes\r718_gate_probe.nut.tmpl` 已实现）

- `[R718] BOOT scenario=.. level=.. survivors=.. tf_null=0|1 tf_loop=N host_area=.. host_attr_api=.. gate=..`（`tf_null`=`FindByClassname(null,"trigger_finale")!=null`；`tf_loop`=用游标迭代出的数量；`host_attr_api`=`GetSpawnAttributes()` 实测值或 -1）
- `[R718] EVT t=.. hold=.. waves=.. state=.. gate=.. bot0_x=.. bot0_area=.. pend=.. cnt=.. combat=.. allin=..`（状态/波次/闸值任一变化即打印）
- `[R718] SNAP t=.. hold=.. ...`（每 0.5s，含每名玩家 `{area,pos}`）
- `[R718] RELEASE bot0 hold=.. waves=.. gate=.. t=..`
- `[R718] END scenario=.. t=.. hold=.. waves=.. state=.. verify_done=0|1 gate=.. bot0_x=.. bot0_area=.. timeout=0|1`
- 结束条件：`state==DONE && R656_VERIFY_DONE`，或 36s 兜底超时（P4 复现场景照常走超时）。

**驱动断言清单（建议在 Python 驱动中逐条实现，输出 PASS/FAIL 表）**：
1. `R718_GATE_PROBE_LOAD` 与 `[R718] END` 都存在（否则判「探针未运行/超时」）。
2. `BOOT` 的 `level / tf_null / tf_loop` 与场景表一致（c3：1/1；c1、c2：0/0）。
3. `EVT/RELEASE/wave=` 顺序与时刻满足场景表（hold 误差容差 ±0.4s；`wave=1` 与 `wave=2` 间隔 >3.05s 才算两波都被接受）。
4. console 计数断言（`Panic event started.`、`Staring N wave panic event`（P1–P3 期望 0，P4 期望 ≥1）、`STAGE_... -> STAGE_DONE`、`MOB SPAWN ERROR`、`too soon to restart`、脚本 ERROR/异常行数）。
5. `[R656][CRUISE] state=DONE ... waves=..` 与 `reward_entities=N result=PASS`（N≥4），以及 `wave=1/2 infected=K` 快照。
6. 每场景保存：console.log 摘录、`[R718]` 全量行、判定 JSON（建议存 `_r718_work\logs\gate_probe_<scenario>.json`）。

### 5.5 P5：换关后急救柜状态回归（Q4 的实机方案）

**静态推演（为何预期 PASS）**：
- 真实换关：`info_changelevel` 触发 → `changelevel.cpp:678-682` 调 `TheDirector->OnBeginTransition(true)` → `director.cpp:803-804` `m_isTransitioning=true; m_isScenarioRestart=!continuing=false` → 新图 `OnMapLoaded`（`director.cpp:5869-5870`）`m_wasTransitioned=true; m_isTransitioning=false` → 新图 `IsTransitioned()` 为真（L754-757），`IsTransitionScenarioRestart()` 假（L747-757）、`IsMapRestart()` 在换关路径为假（控制台 `map` 才走重载，不走 `OnBeginTransition`）。
- 但 `prophealthcabinet.cpp:116-129` 的「换关自动已用」还需 `checkpoint && !checkpoint->IsOutwardFacing()`：
  - c1/c2 VMF 各只有 1 个 `info_changelevel`（刷体范围 `x[1472,1696] y[-240,240] z[640,832]`，中点 (1584,0,736)；`map=cruise_c2/landmark=cruise_c2_start`、`map=cruise_c3/landmark=cruise_c3_start`，非空且 ≠ 本图）→ `IsValidChangelevel()` 真（`changelevel.cpp:218-230`）；
  - c1/c2 的 CHECKPOINT 区各 6 个（S24），Checkpoint 的 extent 由其 NAV CHECKPOINT 区簇构成：c1 区 {8,5273,5272,5274,3143,3155}，bbox x[1000,1675] y[-250,450]，中心 (1337.5,100,640)，对角线 972.4u；c2 区 {10,335,930,4327,4325,4326}，bbox x[925,1675] y[-275,450]，中心 (1300,87.5,640)，对角线 1043.1u；
  - `Checkpoint::OnRoundRestart`（`checkpoint.cpp:178-186`）在距簇中心 `dist = ext.hi.DistTo(ext.lo)`（即上述对角线）内找最近 `info_changelevel`：c1 距离 **266.0u < 972.4u**、c2 **297.2u < 1043.1u** → 找到；且其 `IsValidChangelevel()` 真 → `m_outwardFacing = true` → 换关自动已用分支被跳过（`!IsOutwardFacing()` 为假）；
  - 柜子常规分支：`GetCheckpoint(柜 WSC)`（`checkpoint.cpp:864-884`，100u 搜索盒起）能命中该 checkpoint（柜 (1695,0,640)/WSC (1695,0,673) 的最近 NAV 区即 0x800 区 8/4325，且 (1695,0,673) 距 icl 中点 127.6u、在刷体边缘内），AABB±150 与 extent 重叠 → 出急救包（计数来自 VMF `HealthCount=2`）；c3 柜则另有 0x40 兜底（`cruise_health_cabinet_finale` 最近区 0x40）。
- 预期：真实 c1→c2 换关后，c2 的 `cruise_health_cabinet_end` 仍 `m_isUsed=0`、`m_hasCreatedContents=0`，柜周 `weapon_first_aid_kit_spawn` = 2。

**实机步骤（最小化：只做正测，复用 R715 资产）**：
1. 在 c1/c2/c3 的探针 VMF 副本中同时注入两个 `logic_script`：`r715_exit_probe`（`_r715_work\r715_exit_probe.nut.tmpl`，负责把主机+3 BOT 钉进 EXIT_BOX 触发官方 `info_changelevel` 真实换关）与 `r718_hc_after_exit_probe`（`probes\r718_hc_after_exit_probe.nut.tmpl`，不移动玩家，只在到达 c2 后 3s/11s 打柜子快照）。
2. 驱动直接复用 `_r715_work\run_exit_r715.py`（正测路径；负测可跳过以省时间）：c1 EXIT 后同一次 run 的 console 会先出现 `[R715] EXIT_LOAD level=2`，随后探针输出：
   - `[R718HC] BOOT level=2 cab_found=1`
   - `[R718HC] SNAP tag=t3 level=2 cab=(cruise_health_cabinet_end) pos=1695,0,640 isUsed=0 hasCreated=0 ... kits_spawn_r200=2 ...`
   - `[R718HC] SNAP tag=t11 ...`（复核）
   - `[R718HC] DONE level=2`
3. 换关「确为真实过渡」的证据：同一次 run 内 `[R715] EXIT_LOAD level=2` 出现在 c1 的 EXIT 之后，且期间没有控制台 `map`/`changelevel` 命令（R715 已实测 c1→c2 14.56s，S34）。
4. 若还想验证「换关后柜子仍可正常开+拾取」：接着复用 `_r716_work\run_cabinet_r716.py`（R716 柜探针驱动；其脚本 `r715_cabinet_probe.nut.tmpl` 日志标签为 `[R714] HC_AFTER_USE attempt=.. tag=.. used=.. seq=..`、`HC_OPEN_OK ... used=1 seq=1 cg=4`、`HC_PICKUP_SUMMARY map=.. picked=ok/total`，见该模板 L306/L310/L541）对 c2 柜做 +use 闭环，期望 `HC_OPEN_OK` 出现 `used=1` 且 `HC_PICKUP_SUMMARY` 为 `picked=2/2`。这一步可选，因为 `m_isUsed` 与 kit 数量已能判定回归是否通过。

---

## 6. 不确定项、未做与限制

1. **未实机运行**：P1–P5 全部是静态/纸面推演；探针模板已落盘但未编译未跑。`r718_gate_probe.nut.tmpl` 的三处占位符替换需要和 R716 一样的 Make 脚本（本轮未写，因为只读线不产出运行物；主代理可在实机轮按 §5.1 生成 `r718_gate_probe.nut` 并派生 VMF）。
2. **`NavMesh.GetNavArea(pos,0).GetSpawnAttributes()` 是否存在未证实**：源码快照查不到该绑定；探针 `host_attr_api` 一行会给出答案（-1=不存在；非 -1=存在且值即属性位）。在证实前方案 A 是推荐路径。
3. **`GetCheckpoint`/`OnRoundRestart` 的 extent 近似**：§5.5 的 266.0u/297.2u/972.4u/1043.1u 是用 checkpoint 簇各 NAV 区 bbox 并集估的中心与对角线（静态 NAV 解析，脚本见 `r718_cruise_detail` 数据；`info_changelevel` 刷体范围取自 cruise_c2 VMF L32885-32913 平面、c1 同构），没有实机读取 `Checkpoint::m_extent`；最终以 P5 实测为准（若 P5 发现 `isUsed=1`，则说明 `IsOutwardFacing()` 实际为假，需要重新核对 Checkpoint extent 或 `info_changelevel` 是否被脚本 Disable）。
4. **`m_isUsed` 的读法**：R715 柜探针用 `NetProps.HasProp + GetPropInt` 读取成功过（`r715_cabinet_probe.nut.tmpl:159-160,172-174`），`r718_hc_after_exit_probe` 沿用同一写法；`m_hasCreatedContents`/`m_iHealthCount` 的属性名是按源码字段猜的（`prophealthcabinet.cpp` 的 `m_hasCreatedContents`），若 `HasProp` 返回假，探针会输出 -998 而非报错，不影响 `isUsed` 与 kit 计数的判定。
5. **静态统计口径提醒**：面积占比 23.93% 是「区 bbox 矩形按层求和」口径；37.91% 是「2D 并集网格去重」口径（5u 网格，S49）。两者不能混用；报告中已分别标注来源文件。
6. **`r718_box_cover.py` 的 zspan**：盒表是按同一 z 层内矩形并集合并、不同 z 段不合并；跨 z 段重叠（如 deck2 z=208 与 deck3 z=304）分别成盒。网格校验（S48）只验 2D 并集等价（0 漏 0 误），z 侧的 ±容差留给实现。

---

## 7. 信心指数与建议裁定

| 项 | 信心 | 理由 |
|---|---|---|
| Q1 开关安全性 + `FindByClassname(null,"trigger_finale")` 可用 | **9/10** | 源码逐行 + VMF 接线 + 27 图 BSP 实测；唯一未实机的是运行期它是否被别的脚本杀（VMF 全量审计已排除） |
| Q2 漏网区存在性与后果链 | **8.5/10** | 引擎判定链每一环都有行号；漏网区来自正式包 NAV 静态解析；R716 实测已复现同类故障（928 条空集报错/pending=50）；未做实机 (300,300,244) 验证（P4 待跑） |
| 方案 A 精确度 | **8.5/10** | 158,100 点网格 0 漏 0 误；盒来自 199 区精确 extent 并集；风险在于 z 容差参数需实现时实测调（±24 建议值） |
| Q3 探针设计可执行性 | **8/10** | 全部写法来自 R715/R716 已实机验证的 API（`NavMesh.GetNavArea/GetID`、`Director.GetPendingMobCount`、`NetProps`、`GetListenServerHost`、`AddThinkToEnt`）；未实跑 |
| Q4 换关后柜回归静态预期 | **7.5/10** | 源码分支条件全部核实；checkpoint 距离是近似推算，等待 P5 实测确认 |

**给主代理的建议（按优先级）**：
1. **P0（阻断）**：在把 R718 候选送实机前，先把 `R656_CruiseAllOutsideFinale()` 的 `x>=600` 换成 81 盒表（§4.6），否则会在 (300,300,244) 这类位置放行空刷怪事故。
   - 归因说明：R716 旧版（`baseline_final\gameplay_mech_r716.nut:109-120`）没有地图开关、对所有图都按 x≥600 压波，在 c3 上它与 R718 候选行为完全一致，因此**同一批 20 个 x<600 漏网区在两版中都存在**；R718 的 `trigger_finale` 开关只修了 c1/c2 的误伤（从误压改为放行），既没有变差，也没有修掉 c3 的漏网。漏网是「半平面近似 vs 整区上色」的设计缺陷，需要用盒表（或 NAV 属性位）修。
2. **P1（实机验收）**：用 P1/P2/P3C1/P3C2 验证 true 分支、延迟补发分支、c1/c2 放行；**用 P4 验证漏网已被盒表堵住**（修好后 P4 应变成「压波，不出现 Empty spawn area set」）。
3. **P2（文档/边界）**：把 §4.5 的三条边界（3s 节流、16s DONE waves=0、终局期压波）写进 `mechanisms.mjs` 注释；P2 释放阈值文档写 3.5s。
4. **P3（通用化）**：bridge/city/metro/outdoor 守点脚本目前无闸但风险低；若以后要统一加闸，用本轮给出的 `trigger_finale` 开关**只适用于有终局触发体的 c3 图**，其余（bridge/island/wheat/maze，有 0x40 无 `trigger_finale`）必须改用「NAV 属性位（若 API 可用）/盒表」而不是存在性开关。

---

## 8. 产物清单（全部在 `D:\L4D2_Work\_r718_study\`）

| 路径 | 说明 | sha256 见 |
|---|---|---|
| `study.md` | 本文件 | — |
| `sources.json` | 50 条来源（S0–S49）：L4D2 源码 15、候选/生成/基线 5、证据 6、VMF 3、既有报告/记录 4、探针资产 6、自产工具 6、探针模板 2、正式包 1 等；每条含 `bytes/sha256/mtime/used_for`，源码条目含 `key_lines` 行号引文 | 自校验（`make_sources_r718.py` 可重跑） |
| `probes\r718_gate_probe.nut.tmpl` | P1/P2/P3C1/P3C2/P4 通用探针模板（占位符 3 个） | S46 |
| `probes\r718_hc_after_exit_probe.nut.tmpl` | P5 换关后柜探针模板 | S47 |
| `tools\r718_vmf_cruise.py` | cruise VMF 实体解析 | S41 |
| `tools\r718_theme_scan.py` | 9 包 27 图 BSP+NAV 扫描 | S42 |
| `tools\r718_cruise_detail.py` | cruise NAV 细节/探针落区/CHECKPOINT/RV | S43 |
| `tools\r718_cruise_finale_reach.py` | c3 漏网 0x40 区 BFS 可达性 | S44 |
| `tools\r718_box_cover.py` | 199 区 → 81 盒 + Squirrel 表 | S45 |
| `tools\r718_box_cover_check.py` | 盒并集 vs 0x40 区 5u 网格校验 + 半平面误差量化 | S48 |
| `tools\make_sources_r718.py` | 生成 sources.json | — |
| `tools\evidence\vmf_cruise_r718.json/.txt` | VMF 证据 | S23 |
| `tools\evidence\theme_scan_r718.json/.txt` | 全包扫描证据 | S24 |
| `tools\evidence\cruise_nav_detail_r718.json` | cruise NAV 细节 | S25 |
| `tools\evidence\finale_leak_r718.json` | 20 漏网区清单/面积/BFS | S26 |
| `tools\evidence\finale_box_cover_r718.json` | 81 盒 + squirrel 表 | S27 |
| `tools\evidence\finale_box_cover_check_r718.json` | 网格校验结果 | S49 |

> 复现命令（只读，可反复跑）：
> ```
> cd D:\L4D2_Work\_r718_study\tools
> python r718_vmf_cruise.py
> python r718_theme_scan.py
> python r718_cruise_detail.py
> python r718_cruise_finale_reach.py
> python r718_box_cover.py
> python r718_box_cover_check.py
> python make_sources_r718.py
> ```
