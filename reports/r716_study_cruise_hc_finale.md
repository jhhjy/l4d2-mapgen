# R716 只读学习报告：cruise 三图急救站 HealthCount 平衡复核 + c3 199 个 SPAWN_FINALE 区导演副作用

- 轮次：R716 只读学习线（按用户 2026-12-28 要求，每轮巡航至少 1 条只读学习/研究）
- 性质：**只读**。不启动游戏、不编译、不改 `repo/`、`autopilot/`、`final_packages/`、地图；只写 `D:\L4D2_Work\_r716_study\`
- 证据底座：
  - L4D2 源码：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\`（下文只写相对 `game\server\terror\` 等短名，全路径与 sha256 见 `sources.json`）
  - R715 实烘产物：`D:\L4D2_Work\_r715_work\out_r715\cruise\cruise_c{1,2,3}.{vmf,nav}`
  - R715 日志：`_r715_work\logs\{probe_cruise_c1..c3_r715,flow_probe_result_r715,audit_static_r715,final_update_r715,pak_final_audit_r715}.json`
  - 生成器：`repo\tool\gen_cruise.mjs`；R715 报告：`repo\reports\r715_cruise_exit_finale_repair.md`
- 本报告所有数字与结论均由 `_r716_study\tools\` 下的可复跑脚本生成/核对（见 §7）

---

## 0. 结论前置（先看这 8 条）

1. **SPAWN_FINALE(0x40) 在「终局阶段」是唯一刷怪池**：`IsFinale()` 且非 gauntlet/custom-panic 时，`ZombieManager::CollectSpawnAreas` 只用 `m_finaleSpawnSet`（= 带 0x40 但不带 `0x8000|0x400` 的区），普感/特感/Tank 的刷点都来自它（`zombiemanager.cpp:1909-1918`、`1040-1044`、`3551-3565`）。所以 **c3 的 199 区正是修复 R715 "Empty spawn area set" 的充要条件**：修复前 78 个区都在露天甲板、对幸存者完全可见，被 `AccumulateSpawnAreaCollection` 的可见性过滤全灭（`zombiemanager.cpp:3490-3512` 区），终局 `spawnSet` 为空 → 报 `Empty spawn area set`；扩到 199 区后顶层 86 区 + 下层/楼梯 113 区，终局有 198 区可选（199 去掉同时带 0x8000 的 id55），实测 max_infected=32 恢复。

2. **SPAWN_FINALE 在「非终局阶段」不是只影响强度，而是有 4 类硬影响**：
   (i) **刷怪候选被排除**：`AccumulateSpawnAreaCollection` 在非终局直接跳过 0x40 区（`zombiemanager.cpp:3551-3554`）——199 区占 c3 全图 NAV 面积的 **28.9%**（199/1279 区）；
   (ii) **全员在 0x40 区时特感停刷**：`CDirector::ShouldAllowSpecialSpawns`（`director.cpp:1737-1778`）；
   (iii) **新发现的连带风险**：c3 的 `panic_t1/t2` logic_timer（100s/220s 周期，`StartDisabled 0`）触发 `director,PanicEvent` 时，只要**任一**幸存者站在 0x40 区，`IsACrecendoEvent()` 为真（`director_scriptedevents.cpp:1994-1996`，只看"任一幸存者在 BATTLEFIELD|FINALE 区"），该次 panic 被标成 **battlefield panic event**（`:1931-1935`）→ 刷怪集合改走 `m_battlefieldSpawnSet`（`zombiemanager.cpp:1920-1923`），而 cruise 三图 **BATTLEFIELD 区=0**，集合为空 → 该次 panic 的尸潮刷不出来并打印 `Empty spawn area set`（`:2198/:2212`）；panic 结束后 `ResetPanicEvent` 自动清状态（`:1983-1991`），不会持久化。
   (iv) **flow 目标区**：c3 无 nav_flow_target、无 CHECKPOINT 区 → `FindGoalArea` 落到电台分支，电台 (1160,0,640) 最近区 = **区 11（0x40）** → 目标区=11（源码推导；flow 探针 `room=1274, truck=1274, start=0, max=1274` 与"目标点=终点屋侧"一致），flow 距离全图以它为目标（`terrornav.cpp:3380-3418`）。R715 顶部甲板的旧 FINALE 盒 `[660,-660,632,1680,660,648]` 也覆盖区 11 → **扩 199 区没有改目标区**。

3. **"199 区会把下层物品都拉进终局物资池"——在本图上不会发生**。`CollateEncounters` 只把「位于 0x40 区 **且** 进得到 population **且** 属于 `mustExistInFinale=false` 的物类」的遭遇放进 `m_finaleEncounters`（`director_itemmanager.cpp:1028-1072`）；而 cruise 三图的 **20 个静态补给 spawner 全部 `spawnflags=2`**（`SF_ITEM_MUST_EXIST=0x2`，`items.h:41`，注释即"防止程序化物资系统改动"）→ `bAddToPopulation=false`（`director_itemmanager.cpp:929-951`，判定 `:936-938`）→ 根本不进 population，与区属性无关；`prop_health_cabinet` 不在 `CollectAllItemLocations` 的收集清单里（`:1102-1132`），且它刷出的物品也带 `SF_ITEM_MUST_EXIST`（`prophealthcabinet.cpp:207`）。所以 `m_finaleEncounters` 为 **0 条**，`PopulateItems(&m_finaleEncounters, 3)`（`:2079`，`director_finale_item_cluster_count` 默认 3，`:31`）是空操作（`count==0 → return 0`，`:1594-1595`），无物品被删/被挪。**后续改图红线（按物类分别生效）**：若在 0x40 区放**不带** `spawnflags=2` 的 `weapon_molotov_spawn` / `weapon_pipe_bomb_spawn` / `weapon_vomitjar_spawn`（`:1110-1112`，默认 `mustExistInFinale=false`，`:914`）或 prop_physics `gascan001a / oxygentank01 / propanecanister001a`（`:1130-1132`、`:1014`）→ 会进终局池并按"随机 3 簇"裁剪，多余 `UTIL_Remove`（`:1660-1687`）；pills/pistol/magnum/melee/adrenaline/defib 走 `mustExistInFinale=true`（`:1115-1120`）→ 0x40 区内的**退出所有裁剪、必须保留**（`:1063-1066`）；ammo/升级包/电锯/榴弹/M60 走 `bShouldCluster=false`（`:1123-1128`）→ `:1039-1044` 直接进普通遭遇池，永不进终局池。

4. **终局 Tank 不会"刷不出来"，也不会"只能刷在某一个点"**：终局候选 = `m_finaleSpawnSet`（198 区）再经同一条过滤器（可见性/流距/blocked/RESCUE 区等）。此外终局 Tank 还有 ghost 自动上身前置路径（`terrorplayer.cpp` 的 `bAutoSpawnGhostInFinale`），R715 终局实测 2 次 Tank 阶段已过（`flow_probe_result_r715.json` / 报告 §4）。唯一需要注意：id55（0x8000）在 199 区内被 `CollateNavAreas` 剔出终局池，这是**预期设计**（救生区不能刷怪，`zombiemanager.cpp:1041`），不是冲突。

5. **0x40 与 0x8000 的重叠/相邻没有冲突**（源码层面）：`func_nav_attribute_region` 是按位 **OR**（`terrornav.cpp:6126`），id55 同时带 `FINALE|RESCUE_VEHICLE` 是合法组合；`CollateNavAreas` 把 0x8000 区从终局池剔除（`zombiemanager.cpp:1040-1044`）；`OnRoundRestart` 把 0x8000 区 `MarkAsBlocked(TEAM_ANY)`（`terrornav.cpp:3809-3821、3857-3858`），直到 `IsFinale && IsFinaleVehicleReady` 或脚本解锁才 `UnblockArea`（`:2355-2368`）。c3 目标区是 11 而不是 55，所以不会撞上 `Flow Error: Goal area is blocked!`（`terrornav.cpp:3706-3708`）。

6. **0x8000 的实际影响面**（全阶段）：被 block → 不能刷怪（`zombiemanager.cpp:3489`、`terrornav.cpp:492`）、不进漫游人口；被从所有 spawn set 剔除（`zombiemanager.cpp:1041/1047/3489`）；`m_rescueVehicleArea`=最深的 0x8000 区（c3 只有 id55 → 55），BOT 登车/集合点用它（`survivorlegsenterrescuevehicle.cpp:47-51/137-154`、`survivorbot.h:589-595`）；终局载具就绪且站在 0x8000 区 → 算逃生（`terrorgamerules.cpp:3012`）；"找最近幸存者"扫描可选忽略 0x8000 区内的幸存者（`terrorfunctorutils.h:512/652/740/839`）；`director.cpp:6648` 把 `0x8000|EMPTY|CHECKPOINT` 当 exit area 用。

7. **平衡现状（VMF 实算，三图静态 20 个补给 spawner）**：
   - 常驻急救包 spawner 三图均 **2**；`prop_health_cabinet` HealthCount c1=3、c2=3、c3=2；机关奖励模板（`env_entity_maker` 一次性）含 **1** 个急救包 spawner（三图同）。
   - 急救包总量（常驻+柜，不含模板）= c1/c2 **5**、c3 **4**（含模板上限 6 / 5）。
   - 止痛药 3、肾上腺素 2（三图同）→ 治疗品总量（不含模板）= c1/c2 **10**、c3 **9**（含模板 11 / 10）。
   - 若 **c1/c2 只把 HC 3→2**：三图统一 **4 包 / 9 治疗品**（含模板 5 / 10）。
   - 若 **c1/c2 保持 HC=3、把 1 颗常驻急救包换掉**：包总量同样 4，但治疗品总量 10（换成药/肾）或 9（换成弹药），改动落点在图中段（原位 `(-2192,528,224)` 或 `(0,-512,432)`，2 颗都在 FINALE 区外）。
   - 学习线建议（供主代理裁定）：**第一选择方案 B（c1/c2 HC 3→2）**——改动只在终点柜、三图统一（4 包 / 9 治疗品）；依据是 R714 学习报告把"HC=3 且不删 kit"列为不推荐（L204）、R717 学习报告记录同代 bridge/maze 取"HC=2 + 删 1 颗静态包"。若主代理想要"中段再多一口续航"，再选方案 C 的"换成止痛药/肾上腺素"。

8. **可实测性**：上述每一条都能用现有 R715 探针框架（`r715_finale_probe.nut.tmpl` + `run_finale_r715.py` 同款注入/键控/解析 console.log）实测，成本最低的"零改图"证据是 console.log 文本：`Director::StartPanicEvent: Staring 1/2 wave panic event`（只有 `IsACrecendoEvent()` 为真才打印，`director_scriptedevents.cpp:1943/1948`）+ `Empty spawn area set`（`zombiemanager.cpp:2198/2212`）。详见 §3。

---

## 1. 源码语义：0x40 / 0x8000 在「非终局 / 终局」各被谁读取

### 1.0 位定义

| 标记 | 值 | 定义处 | 备注 |
|---|---|---|---|
| `SPAWN_FINALE` | `0x00000040` | `terrornav.h:128` | 注释 "used in the finale" |
| `SPAWN_RESCUE_VEHICLE` | `0x00008000` | `terrornav.h:137` | 注释 "rescue vehicle areas" |
| `SPAWN_CHECKPOINT` | `0x800` | `terrornav.h` | 对照用（c1/c2 各 6 区、c3 0 区） |
| `SPAWN_BATTLEFIELD` / `SPAWN_BATTLESTATION` | — | `terrornav.h` | cruise 三图 **均为 0 区**（`r716_nav_regions.json:attr_hist`） |
| `SPAWN_NO_MOBS` | — | `terrornav.h` | c3 无；`terrornav.cpp:2616` 仅"NO_MOBS 且不带 FINALE"才算无效刷区（测试工具） |
| `SF_ITEM_MUST_EXIST` | `0x2` | `items.h:41` | "prevent the procedural population system from modifying this item" |

- 刷子实体 `func_nav_attribute_region` 用 `spawnflags` 直接与 NAV 区 spawn 属性按位 **OR**（`terrornav.cpp:6126`，无清零能力）。
- `SPAWN_SAVED_ATTRIBUTES`（`terrornav.h:153-155`）包含 0x40/0x8000，会被写回 `.nav`。

### 1.1 SPAWN_FINALE —— 终局阶段（`TheDirector->IsFinale()` 为真）

| 系统 | 读取点 | 行为（实际影响） |
|---|---|---|
| 终局刷怪池构造 | `zombiemanager.cpp:1036-1050`（`CollateNavAreas`） | 建 `m_finaleSpawnSet` = `HasSpawnAttributes(SPAWN_FINALE) && !HasSpawnAttributes(SPAWN_RESCUE_VEHICLE|SPAWN_RESCUE_CLOSET)` |
| 刷怪集合选择 | `zombiemanager.cpp:1909-1918`（`CollectSpawnAreas`） | `if (IsFinale() && !IsGauntletFinale() && !IsCustomPanicFinale())` → 只从 `m_finaleSpawnSet` 累积（任何 `location`，包括 mob/special/tank） |
| 区域过滤 | `zombiemanager.cpp:3545-3566`（`AccumulateSpawnAreaCollection`） | `bIsFinale` → 只保留 0x40 区（`:3557`）；另过滤可见性/流距/blocked/RESCUE 区/TANK_ONLY/NAV_MOB_ONLY 等（`:3472-3520` 区） |
| 终局开始时清缓存 | `zombiemanager.cpp:2950-2958`（`OnFinaleStart`） | 清空 `m_spawnSet[location]` 与计时器 → 立刻重新按终局规则收集（缓存周期 2.0s，`:1822-1823`） |
| Tank / 特感 / mob | `zombiemanager.cpp:1207-1320`（`GetRandomPZSpawnPosition`）、`:2049-2220`（`ChooseMobSpawnAreas`） | 都走 `CollectSpawnAreas`；终局时 location 被强制为 `SPECIALS_ANYWHERE`（`:1214-1217`） |
| 拾取区/刷怪点判定 | `zombiemanager.cpp:2965-3120`（`CanZombieSpawnHere`） | **不**检查 0x40（只查 CHECKPOINT/PLAYER_START/blocked/border/可见性等）→ 0x40 的约束完全在"集合选择"层 |
| 生存模式 | `zombiemanager.cpp:3565` | `SURVIVAL_TRIGGER_FINALE` 时只留 0x40（不适用 coop campaign） |
| 终局物资池 | `director_itemmanager.cpp:1059-1072` | `CollateEncounters(…, finalePopInfo=&m_finaleEncounters)`：落入 0x40 区的遭遇，**`mustExistInFinale=false` 的物类**（molotov/pipe_bomb/vomitjar `:1110-1112` + prop_physics gascan/oxy/propane `:1130-1132`）→ 进 `m_finaleEncounters`；**`mustExistInFinale=true` 的物类**（pills/pistol/magnum/melee/adrenaline/defib `:1115-1120`）→ 两池都不进（`:1063-1066`，即"必须保留、不被裁剪"）；ammo/升级包等 `bShouldCluster=false`（`:1039-1044`）→ 永远进普通池 |
| 进池前置门槛 | `director_itemmanager.cpp:929-951` | 非 scavenge/survival 模式下：带 `SF_ITEM_MUST_EXIST`（`:936-938`）或位于 `CHECKPOINT|PLAYER_START` 区（`:942-947`）的实体 `bAddToPopulation=false` → 连 `popInfo->items` 都不进（cruise 全部 spawner 命中此条） |
| 终局池预算 | `director_itemmanager.cpp:2079`、`:31` | 开图 `round_start` 时 `PopulateItems(&m_finaleEncounters, 3)`；随机法保留前 N 簇、其余 `UTIL_Remove`（`:1660-1687`） |
| 终局池不参与密度计算 | `director_itemmanager.cpp:1826-1830`、`:2511-2515` | 计算 `totalWalkableArea` 时跳过 0x40 区（终局区走自己的池） |
| 急救柜 | `shared\terror\prophealthcabinet.cpp:131-154` | 最近 NAV 区带 0x40（或 CHECKPOINT 覆盖）→ 柜里出**急救包**（`isPills=false`，`:150`），否则出止痛药；数量 clamp 1..4（`:194`） |

### 1.2 SPAWN_FINALE —— 非终局阶段（`IsFinale()` 为假）

| 系统 | 读取点 | 行为 | 影响等级 |
|---|---|---|---|
| **刷怪候选排除** | `zombiemanager.cpp:3551-3554`（配合 `:1880-1990` 的 `CollectSpawnAreas` 分支：非终局走 `AccumulateSurvivorActiveSet` → `AccumulateSpawnAreaCollection`） | `EnforceFinaleSpawnRules()` 为真（coop 常规非挑战：`director_challenge.cpp` 里 `EnforceFinaleSpawnRules` 在 `!m_bChallengeValid` 时返回 true）时，**非终局直接跳过 0x40 区** → mob/special/tank 都不会刷在 0x40 区；漫游普感（wandering population）**不受** 0x40 影响（`terrornav.cpp:480-500` 区 `IsValidForWanderingPopulation` 只查 blocked / NO_WANDERING 等，不查 0x40） | **直接**（强度/刷点） |
| **特感停刷** | `director.cpp:1737-1778`（`CDirector::ShouldAllowSpecialSpawns`，`:1774` 调 `AreAllSurvivorsInFinaleArea()`；定义 `director.cpp:8145-8149` + `terrorfunctorutils.h:1162-1190`） | 非终局 + 全部存活（未倒地）幸存者都在 0x40 区 → 返回 false，特感不刷（"let the team set up for the finale"）；调试打印在 `director.cpp:5038` | **直接**（节奏） |
| **panic 被识别为 battlefield panic event** | `director_scriptedevents.cpp:1847-1881`（`NoSurvivorInBattlefieldOrFinaleScan`+`IsAnySurvivorInBattlefieldOrFinaleArea`）、`:1994-1996`（`IsACrecendoEvent` = 任一幸存者在 0x40/0x20 区 && `AllowCrescendoEvents()`）、`:1908-1951`（`StartPanicEvent` → `m_hasBattlefieldBeenUsed=true; m_isBattlefieldPanicEventActive=true`，并打印 `Staring 1/2 wave panic event`） | 之后：刷怪集合改走 `m_battlefieldSpawnSet`（`zombiemanager.cpp:1920-1923`，cruise 为空集→刷不出并报错）；特感重生间隔改 `DirectorPrivate_DirectorSpecialBattlefieldRespawnInterval`（`director_scriptedevents.cpp:1892-1899`）；`CollectSpawnAreas` 忽略 cleared 标记（`zombiemanager.cpp:3457`）；`IsTempoLocked` 类逻辑（`director.cpp:8196`）；多处 ghost/特感 AI 开关（`terrorplayer.cpp:4872/19043/19149/19710`、hunter/boomer/charger 攻击代码）；`AreAllSurvivorsInBattlefield()`/`IsAnySurvivorInBattlefieldOrFinaleArea()` 在 `m_hasBattlefieldBeenUsed` 后一律返回 false（`:1834-1838、1873-1877`）；panic 结束 `ResetPanicEvent` 清零（`:1983-1991`） | **直接**（新发现风险，见 §2.2） |
| **flow 目标区** | `terrornav.cpp:3380-3490`（`FindGoalArea`；电台分支 `:3409-3418`、急救柜分支 `:3420-3429`、`FINALE|RESCUE_CLOSET` `:3431-3443`、0x40 质心 `:3445-3488`） | 优先级：`nav_flow_target` → 末个 CHECKPOINT 最大区 → **trigger_finale 最近区（需 0x40）** → 急救柜最近区（200u，需 0x40）→ FINALE+RESCUE_CLOSET → 0x40 质心 → `nav_cordon_flow_target` → NULL（`Flow Error: No goal area found!` `:3703`）；目标区被 blocked → `Flow Error: Goal area is blocked!`（`:3706-3708`） | **直接**（全图 flow 方向；c3=区 11） |
| 物资系统 | `director_itemmanager.cpp:1060-1072`、`:1102-1132`（`CollectAllItemLocations`）、`:929-951`（进池门槛）、`:1826/:2511` | 只有「进得了 population」（不带 `SF_ITEM_MUST_EXIST` 且不在 `CHECKPOINT|PLAYER_START` 区，`:936-947`）的物类才参与：① `molotov/pipe_bomb/vomitjar`（`:1110-1112`，默认 `mustExistInFinale=false`，`:914`）与 prop_physics `gascan/oxy/propane`（`:1130-1132`、`:1014`）若在 0x40 区 → 进 `m_finaleEncounters`；② `pills/pistol/magnum/melee/adrenaline/defib`（`mustExistInFinale=true`，`:1115-1120`）在 0x40 区 → 两池都不进（`:1063-1066`，必须保留、不裁剪）；③ ammo/升级包/电锯/榴弹/M60（`bShouldCluster=false`，`:1123-1128`）→ `:1039-1044` 直接进普通池，永不进终局池；④ `totalWalkableArea` 跳过 0x40 区 → 密度型裁剪目标数量变小。cruise 的 20 个静态 spawner 全部带 `spawnflags=2` → 命中 `:936-938` 门槛，全部不参与 | 有（本图=0 受影响物品） |
| 急救柜内容 | `shared\terror\prophealthcabinet.cpp:83-95`（`round_start_post_nav` 时调 `SpawnItems`）、`:98-213`（`:131-154`，`:150`；`:207` 刷出物带 `SF_ITEM_MUST_EXIST`） | 开图 `round_start_post_nav` 即生成内容（R715 探针 `round_post_nav kit_spawn=3/3/2` 已印证）：默认出药，命中「Checkpoint 包围盒+150 重叠」（`:132-145`，c1/c2）或「最近区带 0x40」（`:147-154`，c3）→ 改出急救包。另有"过图清柜"分支（`:116-129`）：`IsTransitioned()` 且非重启 且 `checkpoint && !IsOutwardFacing()` 且最近区带 CHECKPOINT → `m_isUsed=true` 空柜（详见 §4.3 风险注 ⚠） | **直接**（三图柜都出包） |
| 终点电台可用性 | `shared\terror\finaletrigger.cpp:281-296`（`CFinaleTrigger::Use`，`SurvivorsInFinaleScan(false)`） | 使用电台要求全部（未倒地）幸存者在 0x40 区；`IsSurvivalMode` 除外。c3 无 CHECKPOINT，故 199 区就是"可开电台的全部区域" | **直接**（玩法） |
| 救援柜逻辑 | `director.cpp:7513-7569`（`UpdateRescuableSurvivors`：`:7547` 放弃距离用 `RescueFinaleIgnoreDistance`、`:7635` 只有在 BATTLEFIELD|FINALE 区才把人拖进救援柜）、`:7569`（`IsFinale() || IsBattlefieldPanicEventActive()` 时不生成） | 特感倒地/救援柜行为只在 0x40/0x20 区生效；cruise 无 RESCUE_CLOSET 区 | 低 |
| 威胁遭遇检查 | `director.cpp:6794-6822`（`OnThreatEncountered`，`:6817`） | `!area || area->HasSpawnAttributes(SPAWN_FINALE)` 直接 return true（跳过）。只在 `SPAWN_THREAT` 区的精英遭遇里被调用；c3 **THREAT 区=0**（`attr_hist`），实际不触发 | 无（本图） |
| 语音（纯音频） | `vocalizer.cpp:517`、`:683-685`、`:702-713` | 幸存者进入 0x40 区（或 CHECKPOINT 区）且 flow > startFlow（"刚进图不算"）→ 排队 `PlayerNearFinale` 类 end-of-map 台词；`:517` 是"同区多人"去重 | 仅音频 |
| 可破坏物 | `server\func_break.cpp:856-875`（`:863`）、`server\props.cpp:1297-1310`（`:1304`） | 非终局且攻击者是感染方（props 还要求是**玩家控制且非 bot 的非 Tank**）→ 对 0x40 区内的可破坏物伤害=0。coop 的 AI 普感不是玩家 → 本条对 coop 无效（只在 Versus 等生效） | 无（coop） |
| ghost 特感"战线" | `terrorplayer.cpp:4651-4673`、`:4720-4742`（`FindPotentialLineOfScrimmage`：每遇到一个 0x40 区就 `targetFlow -= 25` 往前退）、`:4954-4966`（`UpdateLineOfScrimmage`：全员进 0x40 区时打 "saw all survivors in the finale area - waiting for finale to start" 并冻结战线） | 影响 zombie 队 ghost 的 `m_flScrimmage` → 影响"玩家控制特感 / ghost 特感可上线距离与"（coop 的 AI 特感同样以 ghost 形态出现，但刷点本身走 `GetRandomPZSpawnPosition`，不依赖战线） | 中低（以 Versus/ghost 为主） |
| BOT 行为 | `survivorbot.cpp:695`（全员在 0x40 区时不做"瞬移归队"）、`:3114-3118`（全员在 0x40 区时 BOT 会去找 `trigger_finale` 去按） | 纯 BOT 导航/决策 | 低 |
| BOT 战斗位 | `survivorlegsbattlestations.cpp:22-57`（`:29/:53`）、`survivorlegsstayclose.cpp:237-300`（`:245/:291`） | 只有当区同时带 `SPAWN_BATTLESTATION` 才收集 → cruise 无该位 → 无效果（只是给 `Where:FINALE` 台词参数） | 无 |
| 日志抑制 | `zombiemanager.cpp:2193-2215` | 非终局 + 全员在 0x40 区时，**不打印** `MOB SPAWN ERROR: Empty spawn area set`（避免刷屏） | 仅日志 |

### 1.3 SPAWN_RESCUE_VEHICLE —— 两个阶段

| 系统 | 读取点 | 行为 | 阶段 |
|---|---|---|---|
| **导航封锁** | `terrornav.cpp:3809-3821`（`RescueVehicleBlocker`）+ `:3857-3858`（`TerrorNavMesh::OnRoundRestart` 在 `InitializeFlowDistances()` `:3846` **之后**执行） | 0x8000 区 `MarkAsBlocked(TEAM_ANY, NULL)` → 对所有队伍 blocked | 每回合重置时 |
| 解锁条件 | `terrornav.cpp:2355-2368`（`TerrorNavArea::UpdateBlocked`） | 0x8000 区：`(IsFinale() && IsFinaleVehicleReady()) || IsRescueVehicleUnblockedByScript()` → `UnblockArea()`；否则不动（CNavArea 常规 UpdateBlocked 被跳过，即**永不再自动 block**） | 全阶段 |
| 漫游人口 | `terrornav.cpp:489-495`（`IsBlocked(TEAM_ZOMBIE)` → 不可生成） | blocked 期间 0x8000 区无漫游普感 | 终局就绪前 |
| 刷怪剔除 | `zombiemanager.cpp:1041/1047`（不进 `m_finaleSpawnSet` / `m_battlefieldSpawnSet`）、`:3489`（`AccumulateSpawnAreaCollection` 直接跳过 `RESCUE_VEHICLE|RESCUE_CLOSET`） | 0x8000 区**从不**出现在任何 spawn set（哪怕它同时有 0x40） | 全阶段 |
| 深度选点 | `terrornav.cpp:3526-3565`（`RescueVehicleAreaDepth`）、`:3744-3755` | `m_rescueVehicleArea` = 深度最大的 0x8000 区（"离载具最远仍相连的区"）；c3 只有 id55 → 55 | 每次 flow 初始化 |
| 载具区列表 | `terrornav.cpp:3646-3649` | 收集 `rescueVehicleVector` | 同上 |
| BOT 登车锚点 | `survivorlegsenterrescuevehicle.cpp:47-51`（`SearchSurroundingAreas(rescueArea, center, …, 2000, INCLUDE_BLOCKED_AREAS)` 找登车落点）、`:137-154`（`m_path.Compute(me, rescueArea->GetCenter())`）；`survivorbot.h:585-595` | BOT 向 `GetRescueVehicleArea()->GetCenter()` 走，进入 0x8000 区即视为到达（`:29`  `NotInRescueVehicle` 判断） | 终局载具就绪后 |
| 逃生判定 | `terrorgamerules.cpp:3012` | `IsFinale() && IsFinaleVehicleReady() && area(0x8000)` → 该玩家记为已上载具 | 终局 |
| 进度计分 | `terrorgamerules.cpp:3211` | **已整段注释掉**（`/* ... */`） | 无 |
| 目标选择忽略 | `terrorfunctorutils.h:512/652/740/839`（4 个"最近/最远幸存者"扫描的 `m_ignoreRescueVehicle` 开关） | 调用方传 true 时跳过已在 0x8000 区内的幸存者（如终局末段选目标） | 终局 |
| exit area | `director.cpp:6647-6648`（`SurvivorsInSafeExitArea` 类逻辑） | `SPAWN_RESCUE_VEHICLE|SPAWN_EMPTY|SPAWN_CHECKPOINT` 区且不是初始 checkpoint 的幸存者视为"在出口区" | 全阶段 |
| 挑战模式 | `director_challenge.cpp:271` | `FindRescueAreaTrigger`（仅 challenge/scripted 模式改写 trigger 输出） | 不适用 coop |
| 其他 | `terrorplayer.cpp:19798`（`m_rescueVehicleArea` 附近推"重生点"逻辑，ghost）、`terrornav.cpp:2726/5623`（区被删除时清 `m_rescueVehicleArea`） | 低/维护性 | — |

### 1.4 仅注释 / 测试工具 / 其他模式（不算实际影响）

- `terrornavchecker.cpp:176/185`（NAV 检验器）、`navui\terrorselectiontool.cpp:70/79`（编辑工具筛选项）、`terrornav.cpp:2616`（`select_invalid_finale_nospawn` 控制台命令）、`terrornav.cpp:911/931/1188/1206/1214/2057/2081/2413/2423`（调试名/调试配色/字符串解析表）。
- `l4d1survivorlegsbattlestations.cpp:51`（整行注释）。
- `director_challenge.cpp:27/95`、`director_challenge.h:25`（VScript 枚举 `SCRIPTED_SPAWN_FINALE`，与 NAV 0x40 同名不同物）、`director_scriptedevents.cpp:306`（challenge 模式 `SpawnSetRule` 默认值）。
- `survivorscavenge.cpp:378`（Scavenge 模式）。
- `terrornav.h:128/137` 只是位定义；`terrornav.cpp:1230`（debug 画 `GetRescueVehicleArea()` 箭头）。

### 1.5 一句话总表

| 机制 | 非终局 | 终局 |
|---|---|---|
| 0x40 → mob / special / tank 刷点 | **被排除**（集合过滤） | **唯一候选池**（198 区） |
| 0x40 → 漫游普感 | 不受影响 | 不受影响（终局另有 director 逻辑） |
| 0x40 → 特感刷新开关 | 全员在 0x40 区时**停刷** | —（终局另算） |
| 0x40 → panic 性质 | 任一人在 0x40 区 → 变 **battlefield panic** → 池切空 | 终局不受此分支（先判 `IsFinale()`） |
| 0x40 → flow 目标区 | 电台/柜附近 0x40 区可成为目标区（c3=区 11） | 同 |
| 0x40 → 物资池 | 非 mustExist 物品进终局池并按 3 簇裁剪；mustExist 物品免疫（本图全部免疫） | 同（开图时已定型） |
| 0x40 → 急救柜 | 出急救包 | 出急救包 |
| 0x8000 → 导航 | blocked（除脚本/就绪解锁）→ 不可刷怪/不进漫游人口/不进任何池 | 载具就绪 → `UnblockArea`；BOT 登车点/逃生计分 |
| 0x8000 → flow | blocked 区不参与 `ComputeDirectedFlowDistances` 的**穿越**（`terrornav.cpp:3101-3105`，`IsBlocked(TEAM_SURVIVOR,true)`）；首次 flow 在 block 之前算完（`:3846` 先于 `:3857`）→ id55 自身 flow 仍有效 | 同 |

---

## 2. 对 cruise_c3 R715 工况的逐项判定

### 2.1 事实底座（全部实算，来源：`_r716_study\tools\evidence\r716_nav_regions.json`、`r716_audit_balance.json`、`audit_static_r715.json`、`probe_cruise_c3_r715.json`）

| 项 | 数字 | 来源 |
|---|---|---|
| c3 NAV 区总数 | 1279 | `cruise_c3.nav`（sha256 `62753344…`）`r716_nav_regions.json` |
| 0x40 区数 | **199**（顶层 z≈640 86 个；下层/楼梯 113 个，按 center.z 64u 分桶 `{0:12,192:27,320:7,384:44,448:10,512:6,576:7,640:86}`） | 同上；`audit_static_r715.json` c3 attr_hist `{"FINALE":199,"RESCUE_VEHICLE":1}` |
| 0x40 占 NAV 面积 | **28.93%** | `r716_nav_regions.json: final_xy_share=0.2893` |
| 0x8000 区 | 1 个：**id55**（center `(800,312.5,640)`，bbox x675..925 / y175..450 / z640），**同时带 0x40** | 同上；`audit_static_r715.json` |
| 终局候选池 `m_finaleSpawnSet` | 199 − 1 = **198 区** | `zombiemanager.cpp:1040-1044` 推得 |
| BATTLEFIELD / BATTLESTATION / THREAT 区 | 0 / 0 / 0 | `attr_hist` 只含 FINALE 与 RESCUE_VEHICLE |
| 电台位置与最近区 | `trigger_finale`/`FinaleTrigger` `(1160,0,640)` → 最近区 **11**（center `1262.5,112.5,640`，bits=FINALE，dist 0） | `r716_nav_regions.json:probes.radio_1160_0_640` |
| 急救柜位置与最近区 | `(1695,0,640)`（WorldSpaceCenter≈+33z）→ 最近区 **3839**（center `1637.5,-75,640`，bits=FINALE） | `probes.cabinet_origin_1695_0_640 / cabinet_wsc_1695_0_673 → 3839` |
| 柜子产出实测 | c3 `round_post_nav kit_spawn=2, pills_spawn=0`；open 后 `spawns=2` | `probe_cruise_c3_r715.json:parsed.round_post_nav / post_items` |
| 登机区最近区 | (720,240,640) → **id55**（FINALE+RESCUE_VEHICLE） | `probes.board_720_240_640` |
| c3 flow（R715 实测） | `flow={room=1274, truck=1274, start=0, max=1274}` → 目标点在终点屋（room/truck 两点都取到 max，即区 11 一带）；同日志里 `goalArea{(200,T,T)=55,…,getNav=55}` 是 R684 地铁遗留的**固定探针点 (800,312,640)** 诊断值（落在 id55），**不是**本图的 flow 目标区 | `flow_probe_result_r715.json:markers.VEHICLE_READY_LINE` |
| VScript 不可用探针项 | `outro=-1`（模板 `r715_finale_probe.nut.tmpl:144` 用 try/catch 调 `Director.IsPlayingOuttroStatsCrawl()`，抛错→保持 -1）；`ra=api_na`（同模板 `:183-199` `NavMesh.GetRescueVehicleArea()` 抛错→返回 `api_na`，null 才会打 `ra=null`）→ 两个接口在本机版本不存在 | `flow_probe_result_r715.json:markers.VEHICLE_READY_LINE`、`r715_finale_probe.nut.tmpl:138-199` |
| c3 panic 计时器 | `panic_t1`（RefireTime 100，目标 `director_panic → director,PanicEvent`，`StartDisabled 0`）、`panic_t2`（RefireTime 220，同目标） | `cruise_c3.vmf`（generate 于 `gen_cruise.mjs:1290-1350` 区） |

### 2.2 非终局阶段：逐项有没有副作用

| # | 影响 | 判定 | 依据/推算 |
|---|---|---|---|
| A1 | mob/special/tank 不刷在 199 区内 | **有** | `zombiemanager.cpp:3551-3554`；199 区=28.9% NAV 面积且覆盖 x∈[600,1720] 全层（含 #2 molotov/#3 ammo/#7 pills/#8 molotov/#12 ammo/#17 肾上腺素/#18 ammo 共 7 个静态 supply 与 3 把真实枪所在区）。玩家在 box 内时，敌人只能从 box 外（x<600 或 box 外缘）来 → 体感"敌人只从后方/船头方向来"。R715 之前只有 78 区（顶层甲板/终点屋）→ 影响小；R715 之后维度变大 |
| A2 | 全员在 199 区内 → 特感停刷 | **有**（潜在） | `director.cpp:1774-1778`+`:8145-8149`。c3 进终局必经"过甲板→电台"，若 4 人都已进 x≥600 区且还未按电台 → `ShouldAllowSpecialSpawns()==false`，特感不刷（含 Smoker/Boomer/Hunter 等）。R715 前 78 区只在终点屋 → 停在甲板时仍刷特感 |
| A3 | panic 变 battlefield panic → 该次 panic 刷空 + 报错日志 | **有（新发现，需实测确认触发频率）** | 链：`panic_t1/t2` 从开局起每 100s/220s 触发 `director,PanicEvent` → `StartPanicEvent` → `IsACrecendoEvent()`（任一幸存者在 0x40 区）→ `m_isBattlefieldPanicEventActive=true` → `CollectSpawnAreas` 走 `zombiemanager.cpp:1920-1923` 的 `m_battlefieldSpawnSet`（cruise=空）→ `SpawnMegaMob`→`SpawnMob`→`ChooseMobSpawnAreas`→ 空集 → `Empty spawn area set, switching to ANYWHERE` → 仍空 → `ANYWHERE = Empty spawn area set`（`:2198/:2212`，且此时**不**满足日志抑制条件 `:2195`，因 `IsFinale()==false` 但 `IsAnySurvivorInBattlefieldOrFinaleArea()==true` —— 抑制条件是 `!IsFinale && AreAllSurvivorsInFinaleArea()`，是"全员"而非"任一"，所以只要不是全员还在 0x40 区，就会真的打错误日志）。**不确定点**：`logic_timer` 的 `spawnflags=1` 在 L4D2 里是否也是 "Start Disabled"（本源码树无 `timers.cpp`，无法从源码证实）；若是，则 panic 计时器从不触发 → A3 不成立。这必须实测（§3.2） |
| A4 | flow 目标区改变 | **无（R715 前后一致）** | 电台分支要求最近区带 0x40；R715 前 78 区已覆盖电台最近区（区 11 在 [660..1680]×[-660..660]×z632..648 的旧盒内）→ 目标区本来就是 11。扩到 199 区不改变目标区（源码推导；`flow_probe_result_r715.json` 的 `room=1274, truck=1274, max=1274` 与"目标点在终点屋"一致；注意该日志里的 `goalArea{(200,T,T)=55,…}` 是 R684 遗留的固定点 (800,312,640) 诊断，非本图目标区） |
| A5 | end-of-map 台词语音提前 | **有（仅音频）** | `vocalizer.cpp:517/683-685/702-713`：进入 x≥600 的下层舱室（0x40 区）且 flow>起始 → 排队"接近终局"台词。R715 前只在顶层触发 |
| A6 | 物资池/密度裁剪变化 | **无** | 见 §0.3；`r716_audit_balance.json` 三图：全部 supply spawner `spawnflags=2`，无 prop_physics（gascan/oxy/propane）=0，无非 mustExist 物资 → 0 个物品受影响 |
| A7 | 急救柜 | **有（且是预期）** | c3 柜 → 出急救包（`prophealthcabinet.cpp:150`，实测 kit_spawn=2/pills=0）；c1/c2 柜在 0x800 CHECKPOINT 区 → 同样出急救包（`probe_cruise_c1/c2: kit_spawn=3`）。不会误触"进场清柜"（那是 non-outward CHECKPOINT 才触发，`:114-129`；c3 无 CHECKPOINT、c1/c2 是 exit checkpoint outward） |
| A8 | ghost 战线（`terrorplayer.cpp:4668/4736/4954`） | **有（低）** | 非终局任一 0x40 区前 25 flow 就回退一次，199 区连片 → 战线会被顶到 x<600 的区域外；全员在 0x40 区时冻结（`saw all survivors…` 日志）。主要影响 Versus/玩家控制特感；coop 的 AI 特感走 `GetRandomPZSpawnPosition` |
| A9 | 可破坏物免疫（func_break/props） | **无（coop）** | 仅"玩家控制非 bot 感染方"（props）或"感染方攻击"（func_break）；coop AI 普感不是 player → 不触发 |
| A10 | BOT 行为（瞬移归队/找电台） | **有（低）** | `survivorbot.cpp:695/3114-3118`：全员进 0x40 区时 BOT 不再瞬移归队、会主动去找 `trigger_finale`。对"卡在门外按不到电台"反而是好事 |
| A11 | 威胁遭遇/救援柜/战斗位 | **无** | 需要 THREAT/BATTLESTATION/RESCUE_CLOSET 区，cruise=0 |
| A12 | 0x8000（id55）在非终局 | **有（与 0x40 无关）** | blocked（`terrornav.cpp:3815-3817`）→ 不刷怪/不进池/无漫游；玩家踩进 55 不会触发任何"逃生"（`terrorgamerules.cpp:3012` 要 `IsFinale && IsFinaleVehicleReady`） |

### 2.3 终局阶段：逐项判定

| # | 问题 | 判定 | 依据 |
|---|---|---|---|
| B1 | 199 区是否正是 R715 修 "Empty spawn area set" 所需 | **是** | 终局候选 = `m_finaleSpawnSet`（`zombiemanager.cpp:1909-1918`），且 `AccumulateSpawnAreaCollection` 在终局只接受 0x40 区（`:3557`）+ 可见性过滤（`:3490-3512`）。修复前 78 区全在露天甲板 → 对幸存者 `IsCompletelyVisibleToSurvivorTeam()` 为真 → 全部被滤掉 → 空集（`Empty spawn area set`）。修复后 199 区含 113 个下层/楼梯区（不可完全看见）→ 有候选。R715 实测 `max_infected=32`、`flow_probe` 全 PASS，与"198 区可用"一致。**唯一前提**：这 113 个下层区必须真的"不完全可见"且"流距可达"——这已被 R715 实测间接验证 |
| B2 | 终局 Tank 会不会刷不出来 / 只能刷在特定区域 | **不会不刷；候选=198 区** | Tank 刷点走 `GetRandomPZSpawnPosition(ZOMBIE_TANK,…)`（`zombiemanager.cpp:1207`，`numTries` 重试 + 回退 `SPECIALS_ANYWHERE`）→ `CollectSpawnAreas(SPECIALS_ANYWHERE)` → 终局 = `m_finaleSpawnSet`（198 区）再经 `AccumulateSpawnAreaCollection` 过滤（visibility/fog、flow、blocked、`TANK_ONLY`/`NAV_MOB_ONLY`、CROUCH/JUMP 等 `:3472-3520`）+ `CanZombieSpawnHere`。终局 Tank 还存在"ghost → 自动上身"路径（`terrorplayer.cpp` 的 `bAutoSpawnGhostInFinale`，`terrorplayer.cpp:19043/19149` 相关分支 + 搜索 `bAutoSpawnGhostInFinale`），所以即使候选只剩下层，Tank 也会以 ghost 形式贴到幸存者身边；风险点是"出生点全在下层舱室，玩家看不到却瞬间贴脸"，建议实测记录 Tank 出生 area 与到幸存者距离 |
| B3 | 与 0x8000 重叠（id55 ∈ 199）是否有冲突 | **无冲突（按设计）** | OR 位叠加合法（`terrornav.cpp:6126`）；id55 被 `CollateNavAreas` 剔出终局池（`zombiemanager.cpp:1041`）→ 终局 198 区；id55 本身在 `OnRoundRestart` 被 block（`terrornav.cpp:3817`）、终局载具就绪 `UnblockArea`（`:2360-2363`）→ 登机可用；c3 目标区=11≠55 → 不会 `Goal area is blocked`；BOT 登车搜索用 `INCLUDE_BLOCKED_AREAS`（`survivorlegsenterrescuevehicle.cpp:51`）→ blocked 不影响登车寻路。**唯一细节**：id55 与相邻 0x40 区（例如区 11、20、56 等甲板区）之间没有"隔离带"——载具就绪前 55 是 blocked 区，flow 计算会跳过"穿越 55"（`:3101-3105`，且只在 block 之后的重算里生效），但 55 是叶子区（登机环带）→ 不影响其他区的 flow；R715 flow_probe 的 `max=1274` 无异常 |
| B4 | 终局物资池会不会把下层物品都拉进终局池 | **不会（0 进池）** | §0.3。另外即使有非 mustExist 物品，池预算也只有 `director_finale_item_cluster_count`=3 簇（`director_itemmanager.cpp:31`；`mapinfo.cpp:96/412-415` 默认继承）→ 不是"全部拉进"，而是"≤3 簇入选、其余开图即删"。cruise 现状 m_finaleEncounters=0 → `PopulateItems(...,3)` 直接 `count==0 → return 0`（`:1594-1595`） |
| B5 | 终局阶段 panic（`director,PanicEvent`）是否又被判成 battlefield | **不会** | 终局 `CollectSpawnAreas` 先判 `IsFinale()`（`zombiemanager.cpp:1909`）；`IsACrecendoEvent` 的 `m_hasBattlefieldBeenUsed=true` 但 `IsBattlefieldPanicEventActive()` 只在 `:1920` 的 `else if` 里用到（终局不进这支）；`GetSpecialRespawnInterval` 终局本来就取 battlefield 值（`:1894`）→ 无额外变化 |
| B6 | 终局下 `CanZombieSpawnHere` 是否还看 0x40 | **不看** | `zombiemanager.cpp:2965-3120`（详见 §1.1）。所以"199 区里挑点"的过滤只发生在集合层，`z_debug` 的 `ZombieManager::CanZombieSpawnHere` 日志里不会出现 FINALE 相关拒绝原因 |
| B7 | 终端屋（room）物品/柜子 | 柜子出包（2 个），门/登机/outtro 与 R715 一致 | `probe_cruise_c3_r715.json` + R715 报告 §4 |

---

## 3. 实机验证方案（**只设计，不执行**）

> 复用 R715 已验证的探针框架：`_r715_work\make_finale_probe_r715.py`（把 `logic_script`（`vscripts/r7xx_probe`）注入 VMF 再烘/打包）+ `run_finale_r715.py`（启动左4死2 `-insecure +sv_lan 1 -console -condebug`、键控/窗口、解析 `console.log` 里的 `[R679]` 前缀行）。
> 新探针只需在 `[R679]` 同款 `Msg()` 输出里加 `[R716]` 前缀；`R716_FINALE_IDS` 白名单直接用 `_r716_study\tools\evidence\r716_finale_ids.nut`（199 个 id + rescue 55）。

### 3.1 通用准备（每组都做）

- 启动：`+map cruise_c3 coop`，`+sv_cheats 1`；等 `round_start_post_nav`（探针在 map spawn 后 `OnGameEvent_round_start_post_nav` 或 `Time()>4` 起记录）。
- 探针自检：`[R716] BOOT nav_count=1279 flow_max=…`（`NavMesh.GetNavAreaCount()`、`GetMaxFlowDistance()`）。
- 打开调试日志（都已在源码确认存在）：
  - `z_debug 1`（`zombiemanager.cpp:55`）→ `ZombieManager::GetRandomPZSpawnPosition failed!`（`:1309-1315`）、`Flow Error / Goal area`（`terrornav.cpp:3703/3708`）
  - `z_debug_mob_spawn 1`（`:63`）→ `ChooseMobSpawnAreas: m_mobSpawnAreas[i].pArea <id> has <pop>`（`:2185`）
  - `z_debug_spawnable_areas 1`（`:56`）→ 绿/蓝可视（截图用）
  - `z_debug_spawn_set <loc>`（`:57`，`0=Anywhere…6=Above`）→ 引擎把选中的 spawn set 填进 nav selected set（`zombiemanager.cpp:1828`；`>1` 时 `AddToSelectedSet`）
  - `nav_debug_finale_area 1`（`terrornav.cpp:81`）→ 画 finale 区范围/中心（截图）
  - `director_debug 1`（`director.cpp:161`）、`director_debug_threat_placement 1`（`zombiemanager.cpp:114`）
  - `director_debug_scavenge_items 1`（`director_itemmanager.cpp`）→ `Attempting to populate … out of a possible …`（`:1587`）、`Collected … items in … encounters`（`:1018`）
  - `z_spew_areas 1`（`terrornav.cpp:3655`）→ 打印 `Rescue Vehicles = N` 列表（`:3668-3669`）
- VScript 可直接用的 API（均已在 `_r715_work\r715_finale_probe.nut.tmpl` 实测过）：
  - 导演：`Director.IsFinale()`、`IsFinaleEscapeInProgress()`、`IsFinaleVehicleReady()`、`IsFinaleWon()`、`AreAllSurvivorsInFinaleArea()`、`GetPendingMobCount()`、`GetCommonInfectedCount()`、`IsAnySurvivorInCombat()`、`IsTankInPlay()`（R715 探针日志里这些字段均返回数值：`dir={inf,inprog,vready,won,allin,pend,cnt,combat,tankin}`）
  - **R715 实测不可用（探针模板 try/catch 吞掉异常后返回缺省值）**：`Director.IsPlayingOuttroStatsCrawl()`（日志 `outro=-1`，模板 `r715_finale_probe.nut.tmpl:144`）、`NavMesh.GetRescueVehicleArea()`（日志 `ra=api_na`，模板 `:183-199`；返回 `api_na` 而不是 `ra=null` 说明是方法不存在/抛错）→ 救援区判定改用 id 白名单 `R716_RESCUE_IDS=[55]`（见 3.6）
  - flow：`GetFlowDistanceForPosition(Vector)`、`GetMaxFlowDistance()`
  - NAV：`NavMesh.GetNavArea(pos,0)`、`NavMesh.GetNearestNavArea(pos,300,false,true)`、`NavMesh.GetNavAreaCount()`、`NavMesh.UnblockRescueVehicleNav()`（R715 探针曾调用并打 `UNBLOCK_NAV called=1`）
  - 实体/属性：`Entities.FindByClassname(null,"…")`、`Entities.FindByName`、`NetProps.GetPropInt/GetPropBool/SetPropString`、`EntFire("name","Input")`、`SendToConsole("…")`、`Msg("[R716] …")`、`Time()`
- 采样：探针每 0.25s 轮询 Tank/ghost 类实体、每 0.5s 记录幸存者坐标/area、每 1s 记录 `Director.GetCommonInfectedCount()/GetPendingMobCount()`。

### 3.2 (a) 非终局阶段：刷怪选择是否排除/偏好 FINALE 区；panic 是否被误判

**A-a1（mob 刷点采样）**
- 摆位：4 个 BOT 保持在**非** FINALE 区（例如 saferoom/舱底 x<600 的区；探针用 `R716_FINALE_IDS` 断言当前区不在集合内）。
- 开启 `z_debug_mob_spawn 1`、`z_debug 1`。
- 采样时长：**180 s**（≥2 个 director mob 周期 + 1 次 panic 周期 100s 恰逢其内）；重复 **3 局**（每局新 `map` 重启）。
- 探针记录：每 0.25s 枚举 `Entities.FindByClassname(null,"infected")` 的新增实体 → `origin` → `NavMesh.GetNavArea(origin,0).GetID()` → `inF = (id in R716_FINALE_IDS)`；累计 `mob_spawn_total` / `mob_spawn_in_finale`。
- 判据：`mob_spawn_in_finale == 0`（非终局 0x40 区被 `:3551` 排除）；且 `mob_spawn_total > 0`（否则说明本局没 mob，需延长采样）。
- 对照（可选）：同一局在**终局**重复同样采样，判据 `mob_spawn_in_finale / mob_spawn_total ≥ 0.9`（终局只从 198 区来）。

**A-a2（panic → battlefield panic 判定，最高优先级）**
- 两个场景，各重复 **5 次**（每次重启 map 或等 panic 结束再等下一周期）：
  - **S-无FINALE**：4 个 BOT 站在非 0x40 区 → `EntFire("director_panic","Trigger")`（或 console `director_force_panic_event`，`director_scriptedevents.cpp:1889` 确有该 ConCommand）。
  - **S-有FINALE**：把 4 个 BOT 摆进 c3 下层 0x40 区（如区 20/7/56，坐标从 `r716_nav_regions.json` 或探针里 `a.GetCenter()` 拿）→ 同样触发。
- 观察 console.log 关键字（每局都统计出现次数）：
  - `Director::StartPanicEvent(`（`:1917`）——确认 panic 真的跑了（同时验证 `logic_timer` 是否真的会自己触发：不手动 `EntFire`，裸开图等 260s，看是否出现该行；这顺带解决 `spawnflags=1` 的疑问）
  - `Director::StartPanicEvent: Staring 1 wave panic event` / `Staring 2 wave panic event`（`:1943/1948`）——**只在 `IsACrecendoEvent()` 为真时打印**，是"被判定为 battlefield/crescendo panic"的直接文本指纹
  - `MOB SPAWN ERROR: Empty spawn area set` / `ANYWHERE = Empty spawn area set`（`zombiemanager.cpp:2198/2212`）
  - `ChooseMobSpawnAreas: m_mobSpawnAreas[0].pArea `（`:2185`）——有则说明成功选到区
- 指标：`panic_peak_common` = panic 开始后 30s 内 `Director.GetCommonInfectedCount()` 的最大值；`panic_lines`、`battlefield_fingerprint`（Staring 行次数）。
- 判据：
  - S-无FINALE：`Staring…` 0 次、`Empty spawn area set` 0 次、`panic_peak_common ≥ 8`（或 ≥ 基线的 50%）；
  - S-有FINALE：若源码判定成立 → `Staring…` = 1 次、`Empty spawn area set` ≥ 1 次、`panic_peak_common ≈ 0`（≤2）。
  - 若 S-有FINALE 实测**没有**上述现象 → 说明 `panic_t1/t2` 从不开火（`spawnflags=1` = Start Disabled）→ A3 风险自动解除，需在报告如实记录"裸开图 260s 未见 `StartPanicEvent` 日志"。

**A-a3（特感停刷 `ShouldAllowSpecialSpawns`）**
- 场景：4 个 BOT 站进 0x40 区（非终局），观察 60s 内新生成的 special（`Entities.FindByClassname(null,"player")` 中 `NetProps.GetPropInt(e,"m_iTeamNum")==3 && m_zombieClass in 1..6 && m_isGhost==0` 的首次出现，或 `z_debug` 的 `GetRandomPZSpawnPosition failed!` 行）。
- 判据：60s 内新特感数 = 0（`director.cpp:1774`）→ 之后把 4 个 BOT 挪出 0x40 区，60s 内应恢复出现 ≥1 只。对照：BOT 一直在 0x40 区外时 60s 应 ≥1 只。采样 3 次重复。

**A-a4（可选，图形旁证）**
- `nav_debug_finale_area 1` + `z_debug_spawnable_areas 1` → 截图，看绿色（可刷）是否恰好在 0x40 区外（非终局）/区内（终局）。探针里 `SendToConsole("nav_debug_finale_area 1")`。

### 3.3 (b) 终局阶段：Tank 出生点与尸潮波次

- 驱动：复用 R715 `run_finale_r715.py` 的"真实 +USE 触发 `CFinaleTrigger::Use`"流程（R715 已 PASS，`flow_probe_result_r715.json`）；或探针里 `EntFire("FinaleTrigger","Use")`（测试只需观察时更方便）。
- 采样：从 `Director.IsFinale()` 变 1 起，到 `IsFinaleWon()` 或超时 300s；每 0.25s 记录：
  - Tank：`m_zombieClass==8` 的 player 实体首次出现的 `origin`、`NavMesh.GetNavArea(o,0).GetID()`、`inF`、`area==55?`、`t_tank`、`dist_to_nearest_survivor`；`tank_seen` 计数 + `IsTankInPlay()` 上升沿计数（复用 R715 `tank_seen/tank_in_prev`）。
  - 尸潮：`GetCommonInfectedCount()` 峰值 `max_infected`、`GetPendingMobCount()`、`wave_seen`（复用 R715 字段）。
  - 日志关键字 counts：`Empty spawn area set`（应 0）、`ZombieManager::GetRandomPZSpawnPosition failed!`（应 0）、`Staring 1/2 wave panic event`（终局阶段出现属正常，因为 `IsACrecendoEvent` 仍为真但终局分支优先——记录不计错）。
- 重复：**2 次完整终局**（R715 已跑过 1 次；再补 2 次以攒 Tank 样本）。可选加 `z_debug_spawn_set 0`（ANYWHERE）让引擎填 selected set，`show_selected_set`/截图取证。
- 判据建议：
  1. `Empty spawn area set` = 0（R715 目标已过，不应回退）；
  2. `max_infected ≥ 20`（R715 实测 32；≥20 留余量）；
  3. Tank：2 次终局合计 Tank 出现 ≥2 次（R715 实测 2 阶段），且每次 `inF == true` 且 `area != 55`；
  4. 记录 Tank 出生点的 z 分布：若全部 < 632（下层），记录"贴脸/看不见"风险供主代理裁定是否收窄 `attr_finale_room` 的 z 下限（例如把 z 下限从 0 抬到 0 但只保留"被甲板遮挡"的区——需要静态可见性再算）；
  5. 记录 Tank 出生点到最近幸存者距离的 min/median，若 median < 300u 需提示"终局 Tank 可能贴脸"。
- 说明：终局 Tank 有 ghost 自动路径（`bAutoSpawnGhostInFinale`）→ "出生点坐标"未必等于"刷怪区"，所以同时记录 `NetProps` 的 `m_isGhost` 状态变化时刻（如果该 NetProp 可读；不可读就只记实体 origin 首次可见时坐标）。

### 3.4 (c) 物资池 / 补给行为是否受 199 区影响

- 探针在 `round_start` 后 1s（`round_post_nav`）及终局开始后 5s / 30s 各做一次盘点：
  - `Entities.FindByClassname(null,"weapon_first_aid_kit_spawn")` 等 6 类 + `prop_health_cabinet` 的**数量 + origin + 最近区 id + inF**；
  - 柜：`NetProps.GetPropInt(cab,"m_iPillCount")` 或 `m_iHealthCount`（名字以探针 `try/catch` 探测为准；源码成员 `m_pillCount`，`prophealthcabinet.cpp:194`）→ 输出 `HC=…`；
  - 打开 `director_debug_scavenge_items 1`，统计 `Attempting to populate`（`:1587`）/`Collected … items in … encounters`（`:1018`）行数。
- 判据：
  1. 三时点 6 类 spawner 数量完全一致（无消失/无新增）→ 199 区没有让物资被"池化/裁剪"；
  2. `Attempting to populate` 行 = 0（说明没有任何 popInfo 的非空 encounters，即 `m_finaleEncounters` 与普通 encounters 都为空）——这是"m_finaleEncounters=0"的运行期证明（因为 `PopulateItems` 只在 `encounters->Count()>0` 时打印，`:1584-1589`）；
  3. 柜 open 后 `kit_spawn` 从 HC→0、新增 `kit`=HC、`pills=0`（沿用 R715 probe 的 `post_items` 字段）；
  4. `inF` 计数静态断言 = 7（7 个静态 supply spawner 在 199 区内）+ 柜 1 = 8，与 `r716_audit_balance.json` 一致（若不一致说明探针 `GetNearestNavArea` 与烘图结果有偏差，如实记录）。

### 3.5 汇总表（命令 / 关键字 / 时长 / 重复 / 判据）

| 项 | console 命令 | 日志关键字（源码行） | 时长/重复 | 判据 |
|---|---|---|---|---|
| A3 panic 性质 | `z_debug 1`；`z_debug_mob_spawn 1`；`director_force_panic_event` 或 `EntFire("director_panic","Trigger")` | `Director::StartPanicEvent`（sse:1917）；`Staring 1/2 wave panic event`（sse:1943/1948）；`Empty spawn area set`（zm:2198/2212）；`ChooseMobSpawnAreas …`（zm:2185） | 2 场景 × 5 次；每场景 60 s | S-无FINALE：Staring=0、Empty=0、峰值≥8；S-有FINALE：Staring=1、Empty≥1、峰值≈0（源码预期） |
| panic 是否自触发 | —（裸开图） | 同上 + `z_debug 1` | 260 s × 1 | 出现 `StartPanicEvent` ⇒ 计时器有效（A3 成立前提） |
| A1 mob 排除 | `z_debug 1`；`z_debug_mob_spawn 1`；`z_debug_spawn_set 0..6` | `ChooseMobSpawnAreas`（zm:2185）；`GetRandomPZSpawnPosition failed!`（zm:1309-1315） | 180 s × 3 局 | `mob_spawn_in_finale == 0`（非终局） |
| A2 特感停刷 | `z_debug 1` | `GetRandomPZSpawnPosition failed!` | 60 s × 3（内/外各 1 段） | 内 0 只、外 ≥1 只 |
| B2 终局 Tank | `z_debug 1`；`nav_debug_finale_area 1` | `GetRandomPZSpawnPosition failed!`；`Empty spawn area set` | 2 整局（~210 s 各） | Tank `inF=true` 且 `area!=55`；Empty=0 |
| B1 尸潮 | 同上 | `create_panic_event` 事件（无日志文本则用计数） | 同上 | `max_infected ≥ 20` |
| C 物资 | `director_debug_scavenge_items 1` | `Attempting to populate`（im:1587）；`Collected … encounters`（im:1018） | 开图后 1s + 终局后 2 个时点 | 数量不变、Attempting=0、kit=HC |

### 3.6 VScript 取不到的量 + 替代观测

1. **NAV 区的 spawn 属性（0x40/0x8000）**：源码里 `TerrorNavArea::GetSpawnAttributes()` 是 C++ 内联（`terrornav.h:525`），`vscript_server.cpp` 没有把它注册进脚本作用域（本次只找到 `GetFlowDistanceForPosition/GetMaxFlowDistance` 等，`vscript_server.cpp:1494/1496`）。**替代**：用 `r716_finale_ids.nut`（199+55 白名单）在脚本里做集合比对；并在探针首行 `try { a.GetSpawnAttributes() } catch` 探测一下，若该版本恰好暴露了就直接用。
2. **`IsBattlefieldPanicEventActive()` / `m_battlefieldSpawnSet` 是否为空**：VScript 无绑定。**替代**：console.log 的 `Staring 1/2 wave panic event`（sse:1943/1948，仅 `IsACrecendoEvent` 为真时打印）作为唯一性的文本指纹；`z_debug_spawn_set 0` + 观察 selected set 是否为空（`z_debug 1` 下 `ZombieDebugPrint` 会打选中数量）。
3. **`FindGoalArea` 选中的目标区 id**：VScript 无直接 getter。**替代**：`GetFlowDistanceForPosition(pos)` 的数值分布（目标区 flow≈max；`flow_probe_result_r715.json` 的 `room=1274, max=1274` 即说明目标区=终局侧），加 `z_debug 1` 的 flow 相关打印。
4. **`m_finaleEncounters.Count()`**：无绑定。**替代**：`director_debug_scavenge_items 1` 的 `Attempting to populate`（仅在非空时打印，im:1584-1589）+ 三个时点实体盘点。
5. **`m_isGhost`（ghost 态）**：`NetProps.GetPropBool(p,"m_isGhost")` 未在 R715 探针里验证过；**替代**：只用 `m_zombieClass`、`m_iTeamNum`、origin 与 `IsTankInPlay()` 判别。
6. **`logic_timer` 的 `m_bDisabled`**：`NetProps.GetPropBool(timer,"m_bDisabled")` 名字未知（源码树无 timers.cpp）→ **替代**：裸开图 260 s 观察 `Director::StartPanicEvent` 是否出现（§3.5）。

---

## 4. 平衡审计（只读）

### 4.1 精确清单（来源：`_r715_work\out_r715\cruise\cruise_c{1,2,3}.vmf`，脚本 `r716_audit_balance.py`；与 `pak_final_audit_r715.json` 的 BSP/NAV 字节数一致，急救柜三项与 R715 报告 §4.3 L110 一致）

**A. 每张图都相同的部分（静态、非模板）**

| 类别 | 数量 | 位置（c3 坐标，c1/c2 为平移/同点位） | spawnflags | 备注 |
|---|---|---|---|---|
| `weapon_first_aid_kit_spawn` | **2** | `(-2192,528,224)`、`(0,-512,432)`（c3 坐标 `(-2200,520,208)`/`(0,-520,416)` + z 抬 16） | 2（MustExist） | **不在 FINALE 区**（c3 区 3 / 区 33，均无属性） |
| `weapon_pain_pills_spawn` | **3** | c3: 区 20（**FINALE**）/区 54/区 32 | 2 | `SUPPLY_PLAN` 序号 1/7/15 |
| `weapon_adrenaline_spawn` | **2** | c3: 区 56（**FINALE**）/区 2 | 2 | 序号 10/17 |
| `weapon_ammo_spawn` | **8** | 7 个拾取点（c3 中 3 个在 FINALE：区 5/区 7/区 11）+ 1 个起步弹药箱（出生点旁，spawn+128，`gen_cruise.mjs` 的 `spawn+128` 弹药箱）；c1/c2 起步箱位置不同（c1 `(-2304,128,672)`、c2 `(-1664,128,32)`、c3 `(336,128,672)` 依次对应） | 2 | 序号 0/3/5/9/12/14/18 + 起步箱 |
| `weapon_molotov_spawn` | **3** | c3: 区 5（**FINALE**）/区 14（**FINALE**）/区 12 | 2 | 序号 2/8/16 |
| `weapon_pipe_bomb_spawn` | **2** | c3: 区 13 / 区 10 | 2 | 序号 6/13 |
| **静态补给 spawner 合计** | **20** | — | 全部 2（MustExist） | 本表数字均由 `r716_audit_balance.json` 逐实体实算（VMF 实体计数），未从报告转抄 |

**B. 机关奖励模板包（`cruise_mech_reward_*`，`point_template` 模板，只有 VScript `cruise_mech_maker.ForceSpawn` 时一次性实例化）**：`cruise_mech_reward_1` = `weapon_rifle`（真枪）、`_2` = `weapon_ammo_spawn`、`_3` = **`weapon_first_aid_kit_spawn`**、`_4` = `weapon_pipe_bomb_spawn`（四件套 `(16..72, 0, 208)`，即"机关奖励包"）。**每图 1 个模板急救包**（条件触发、一次性）。

**C. 真实武器（`cruise_arm_*`，`env_entity_maker` 开图即 ForceSpawn，不走 item population）**：每图 8 把（smg / pumpshotgun / shotgun_chrome / smg_mp5 / rifle / autoshotgun / hunting_rifle / sniper_military）。c3 中 `cruise_arm_02/04/08`（pumpshotgun / smg_mp5 / sniper_military）落在 FINALE 区（区 5/20/11）；c1/c2 的 `cruise_arm_08`（sniper_military）落在 **CHECKPOINT** 区（区 8 / 区 10）。

**D. 急救柜 `prop_health_cabinet`（1 个/图，三图统一 `origin (1695,0,640)`、`yaw=180`、`HealthCount` c1=3 / c2=3 / c3=2）**

| 图 | targetname | HealthCount | 最近 NAV 区 | 区属性 | 产出物品（源码+实测） |
|---|---|---|---|---|---|
| c1 | `cruise_health_cabinet_end` | **3** | 8 | CHECKPOINT(0x800) | 急救包 ×3（`prophealthcabinet.cpp:131-154`；`probe_cruise_c1: kit_spawn=3, pills=0`） |
| c2 | `cruise_health_cabinet_end` | **3** | 4325 | CHECKPOINT(0x800) | 急救包 ×3（`probe_cruise_c2: kit_spawn=3, pills=0`） |
| c3 | `cruise_health_cabinet_finale` | **2** | 3839 | FINALE(0x40) | 急救包 ×2（`probe_cruise_c3: kit_spawn=2, pills=0`） |

**E. 其它（不动平衡，仅列明）**：无 `prop_physics`（gascan/oxygen/propane）→ 无物理道具池；无 `weapon_vomitjar_spawn`/`weapon_pistol_spawn`/`weapon_melee_spawn`/`weapon_defibrillator_spawn`/升级包 spawner；`panic_t1/t2`（`director,PanicEvent` 计时器）+ `director_panic` 中继（环境，不是物资）。

> ⚠ **c1/c2 柜的产出前提**：上表 c1/c2 的 "急救包 ×3" 是"直接开图（`map cruise_cX`）"的实测值；若玩家从上一关真实 `changelevel` 过来且引擎令 `IsTransitioned()` 为真，柜会在 `round_start_post_nav` 被清空（`prophealthcabinet.cpp:116-129`）→ 详见 §4.3-6 与 R716-S9。c3 是终局图（首图开图），不涉此分支。

### 4.2 数值表（由 `r716_balance_table.py` 从 JSON 实算）

现状（R715 最终）：

| 指标 | c1 | c2 | c3 |
|---|---|---|---|
| 常驻急救包 spawner（静态） | 2 | 2 | 2 |
| 急救柜 HealthCount | 3 | 3 | 2 |
| 机关奖励模板急救包（一次性，条件） | 1 | 1 | 1 |
| **急救包总量（常驻+柜，不含模板）** | **5** | **5** | **4** |
| 急救包上限（含模板） | 6 | 6 | 5 |
| 止痛药 spawner | 3 | 3 | 3 |
| 肾上腺素 spawner | 2 | 2 | 2 |
| 投掷物（燃烧瓶+土制炸弹，静态） | 5 | 5 | 5 |
| 弹药 spawner（静态，含起步箱） | 8 | 8 | 8 |
| 全部静态补给 spawner | 20 | 20 | 20 |
| **治疗品总量（包+药+肾，不含模板）** | **10** | **10** | **9** |
| 治疗品上限（含模板） | 11 | 11 | 10 |
| 其中落入 FINALE 区的静态 spawner | 0 | 0 | 7（+柜=8；另有 3 把枪） |

方案 B：c1/c2 HealthCount 3→2（c3 不变）

| 指标 | c1 | c2 | c3 |
|---|---|---|---|
| 急救柜 HealthCount | 2 | 2 | 2 |
| **急救包总量（常驻+柜）** | **4** | **4** | **4** |
| 急救包上限（含模板） | 5 | 5 | 5 |
| **治疗品总量（不含模板）** | **9** | **9** | **9** |
| 治疗品上限（含模板） | 10 | 10 | 10 |

方案 C：c1/c2 保持 HC=3，把 1 颗常驻急救包换掉（c3 不变）

| 换法（c1/c2） | 常驻包 | 急救包总量 | 含模板 | 止痛药 | 肾上腺素 | 弹药 spawner | 治疗品总量 |
|---|---|---|---|---|---|---|---|
| 换成止痛药 | 1 | 4 | 5 | 4 | 2 | 8 | **10**（c3=9） |
| 换成肾上腺素 | 1 | 4 | 5 | 3 | 3 | 8 | **10**（c3=9） |
| 换成弹药 | 1 | 4 | 5 | 3 | 2 | 9 | **9**（c3=9） |

方案 D：B+C 同时做（c1/c2 HC=2 且常驻包 2→1）

| 指标 | c1 | c2 | c3 |
|---|---|---|---|
| 急救包总量（常驻+柜） | 3 | 3 | 4 |
| 治疗品总量（不含模板；被换掉那颗算作止痛药） | 9 | 9 | 9 |

### 4.3 推荐裁定依据（学习线只给依据，裁定权在主代理）

1. **历史口径对照（均为已有报告原文，逐条可查）**：
   - R714 学习报告（`repo\reports\r714_study_cruise_health_cabinet.md` L22）：「三关每图实际是 **2 个常驻急救包 + 1 个机关奖励模板急救包**…HC=3 会让常驻急救包 2→5（+150%），总 spawner 3→6（+100%），治疗品总数 8→11（+37.5%）。R702 原建议 cruise c1/c2 新柜同时**替换 1 个静态 kit** 或降到 HC=2」。同文件 L204 把「HC=3 且不删 kit」列为**不推荐**；L242 建议值「出口 3 / 终局 2 / 中段 2」；L195 记「官方 16 柜分布为 1→4、2→6、3→1、4→5；我方 city/highrise/metro 起点/中段柜多为 3、终点/终局 2–3」。
   - R715 报告 L29 记录主代理裁定 ⑤：「急救柜迁真出口/终局后墙，c1/c2 HC=3、c3 HC=2」→ **c1/c2 的 3 是 R715 迁柜时的过渡取值**（同时未替换任何常驻包）。
   - R717 学习报告（`repo\reports\r717_study_bridge_maze_health_cabinet.md` L26/L245）记录同代 bridge/maze 六图采用「**HC=2 + 删 1 颗终点静态包 → 净 +1 包（+25%~+33%）**」，并称"风险最低，建议保持 HC=2"。
   - 注：R715 报告正文**未**写"HC=3 与 metro/city/highrise 同口径"之类字样（已 grep 确认无「同口径」）；上述口径来自 R714/R717 学习报告。
   - → 结论：同代地图通行做法是 **HC=2（或 3 必须同时替换 1 颗静态包）**；c1/c2 现在是「HC=3 且 0 替换」= R714 明确列为不推荐的膨胀态（常驻 2→5，+150%）。**方案 B（c1/c2 3→2）**是把 c1/c2 拉回同代口径的最小改动。
2. **改动落点**：`HC` 的 3→2 只影响"终局/终点柜最后一次治疗包余量"（终点房最后 1 颗）；"替换 1 颗常驻急救包"动的是**图中段** 2 颗之一（`(-2192,528,224)` 二层甲板前段 / `(0,-512,432)` 三层中段）——中段治疗点减少会让前 2/3 流程更紧，这是更大的玩法扰动，且带来"每图只剩 1 颗中段常驻包"。
3. **治疗品总量**：方案 B 三图都是 9（不含模板）；方案 C（换成药/肾）三图 10/10/9 不齐（除非 c3 也加药，但 c3 已是 R715 验证通过的终局链，不宜再动）；方案 C（换成弹药）能齐平 9 但把"急救包换成弹药"改变的是弹药供给。
4. **风险面**：方案 B 只改 `gen_cruise.mjs` 的 `HealthCount` 常量（c1/c2 从 3→2），不碰 VMF 结构；方案 C 要改 `SUPPLY_PLAN` / 实体类型（爆炸物/药品种类变化）→ 影响面更大。
5. **优先级建议**：**B 第一选**；若主代理希望保留 c1/c2 中段双包的续航，则选 **C-止痛药**（三图包量都 4，前 2/3 多 1 颗止痛药），并在 R716 报告里明确"c1/c2 与 c3 治疗品总量差 1"是有意为之。
6. **⚠ 平衡前提待实机确认（本次读源码时新发现，不在原任务清单内）**：`CPropHealthCabinet::SpawnItems`（`prophealthcabinet.cpp:83-95` 在 `round_start_post_nav` 触发）里有一条「**过图清柜**」支路（`:116-129`）：`IsTransitioned() && !IsTransitionScenarioRestart() && !IsMapRestart()` 且 `GetCheckpoint(GetAbsOrigin())` 非空且 `!IsOutwardFacing()` 且最近区带 `CHECKPOINT` → 置 `m_isUsed=true`（开门、空柜）并 return。c1/c2 的柜最近区就是 CHECKPOINT（`audit_static_r715.json`：c1 stand_area 8 / c2 stand_area 4325，均为 `CHECKPOINT`），而三图都没有 `info_changelevel` → `Checkpoint::m_outwardFacing = (info && info->IsValidChangelevel())`（`checkpoint.cpp:186`）为 false。**关键在 `IsTransitioned()`**：它是 `m_wasTransitioned || m_isTransitioning`（`director.cpp:754-757`），`m_wasTransitioned = m_isTransitioning`（`OnMapLoaded`，`director.cpp:5869`），而 `m_isTransitioning=true` 只在 `OnBeginTransition()`（`director.cpp:801-803`）里设——官方 `info_changelevel` 路径（`changelevel.cpp:678-682`）或导演驱动换关会调用它；cruise 走的是 `point_servercommand "changelevel cruise_c2"`（控制台换图，由引擎处理），**本源码树不含引擎侧的 `changelevel` 命令实现，无法静态判定它是否触发 `OnBeginTransition`**。
   - 若**不触发**（更可能：控制台 changelevel 是普通换图）→ `IsTransitioned()==false` → 清柜分支不命中，c1/c2 柜与 R715 探针（直接 `map cruise_c2` 开图）一致，HC 数字即实际收益。
   - 若**触发** → 玩家从 c1 真实过关到 c2 时，c2 的柜会在 `round_start_post_nav` 首帧被置 `m_isUsed=true` 空柜（c1 是首图，`IsTransitioned()` 为假，不受影响）→ 则 c2 的柜（HC=3 或 2）在真实战役里是**空柜**，平衡表要在"真实战役"列里扣掉 c2 的柜产出。
   - **最小验证**（不改图、只读 log）：用 R715 的换关驱动（`exit_transition_r715.json` 那套真实 c1→c2 `changelevel`）跑到 c2 落下后，立刻读 console.log / VScript 统计 `weapon_first_aid_kit_spawn` 实体数是否出现 3 个（c2 静态只有 2 个 → 多出的 1~3 个即柜产出）；或 `NetProps.GetPropBool(cabinet,"m_isUsed")`（`m_isUsed` 是 `SendPropBool`，`prophealthcabinet.cpp:61`）。判据：c2 落图后 `kit_spawn 总数 == 2`（柜空）则风险成立；`== 5`（2 常驻 + 3 柜）则无风险。**建议在定 HC 方案前先跑这一次（约 1 分钟）**，否则 B/C 两种方案在 c2 上都可能落空。

---

## 5. 学习线建议（供主代理裁定）

| 编号 | 建议 | 依据 | 建议优先级 |
|---|---|---|---|
| R716-S1 | **先用 §3.2 的 panic 实测**（S-无FINALE / S-有FINALE 各 5 次；外加裸开图 260s 观察 `StartPanicEvent`），再决定是否要动 `attr_finale_room` 或 panic 计时器 | 这是 R715 扩 199 区引入的**唯一可能的新机制风险**（§2.2-A3）：一旦成立，非终局每次 panic（每 100s/220s）只要有人站在 x≥600 区就会刷空并刷 `Empty spawn area set` 错误日志；不成立（timer 禁用）则零风险 | 高（先测再改，不要先改图） |
| R716-S2 | 若 S1 证实风险成立，**优先改 `panic_t1/t2` 而不是收窄 199 区**：把两个 `logic_timer` 的触发条件改为"仅终局"（例如由 `trigger_finale` 的 `OnTrigger` 去 `Enable` 它们，`StartDisabled=1`），或在 VScript 里判断 `Director.IsFinale()` 再 `EntFire("director_panic","Trigger")` | 收窄 199 区会退回 R715 要修的 "Empty spawn area set"（R715 报告 L16/L44/L133：FINALE 区 78→199，含前部船体下层舱室；本次按 `.nav` 实算顶层 z=640 仅 86 区、其余 113 区在 z<640；L52 记录终局 4 波、max_infected=32 已恢复）。`panic_t1/t2`（RefireTime 100/220）经 `director_panic` 中继接 `director.PanicEvent`，从命名看像"终局期补充尸潮"，但这是本次从 VMF 接线的**推断**（生成器注释未核实），设计意图请主代理核对 `gen_cruise.mjs` 对应段落 | 若 S1 成立则高 |
| R716-S3 | **平衡取方案 B：c1/c2 `HealthCount` 3→2**，三图统一 `2 常驻 + 2 柜 (+1 模板)` | §4.2/§4.3；与 R714/R717 学习报告记录的同代口径方向一致（R717：HC=2 + 删 1 颗静态包；R714 把"HC=3 不删 kit"列为不推荐）；改动最小（1 个常量）；不改 VMF 结构 | 中高（等 S1 结论后可一起提） |
| R716-S4 | 若主代理更想保中段续航，用 **方案 C-止痛药**（c1/c2 常驻包 2→1、止痛药 3→4），并接受 c1/c2 治疗品总量 10 vs c3 9 | §4.3-2/3 | 备选 |
| R716-S5 | 若做 S1 实测，顺手把 §3.3 的 **终局 Tank 出生点分布**采下来（inF、是否 id55、到幸存者距离）；若 Tank 全部落在下层且中位距离很小，再评估 `attr_finale_room` 的 z 下限/上层房间区取舍 | 终局 Tank 虽然 R715 已过，但"贴脸"体感是质量项 | 中 |
| R716-S6 | **改图红线（写进生成器注释/守护审计）**：0x40 区内不要放**不带** `spawnflags=2` 的 `weapon_molotov_spawn` / `weapon_pipe_bomb_spawn` / `weapon_vomitjar_spawn` 和 prop_physics `gascan001a / oxygentank01 / propanecanister001a`——它们会进 `m_finaleEncounters` 并被裁剪到 ≤3 簇（多余 `UTIL_Remove`）；同理别放不带 `spawnflags=2` 的 pills/pistol/magnum/melee/adrenaline/defib（进 0x40 区会"必须保留、不被裁剪"，等于去掉密度调控）；ammo/升级包/电锯/榴弹/M60 不受 0x40 影响（走普通池） | `director_itemmanager.cpp:1028-1072、1109-1132、929-951、1660-1687、2079` + `director_finale_item_cluster_count=3`（`:31`） | 中（防回归） |
| R716-S7 | 本轮不改 `attr_rescue_vehicle`（只覆盖 id55 是正确的）：c3 单 0x8000 区 → `GetRescueVehicleArea()=55`，已在 R715 实测支撑 BOT 登机 | `survivorlegsenterrescuevehicle.cpp:47-51/137-154`、`terrornav.cpp:3744-3755` | 低（维持现状） |
| R716-S8 | 后续可把 §3 的探针做成一次性脚本模板 `r716_probe_design`（不执行），供主代理需要时一键跑；探针只读 + 仅 `Msg` 输出，不 `EntFire` 改地图实体（除测试用 `EntFire("director_panic","Trigger")` / `FinaleTrigger Use` 这类"游戏内同等输入"） | §3 | 低 |
| R716-S9 | **定平衡方案前，先跑一次"真实 c1→c2 换关后 c2 柜是否为空"的最小验证**（见 §4.3-6 ⚠）：复用 R715 换关驱动，c2 落图后数 `weapon_first_aid_kit_spawn`（期望 5=柜有效 / 2=柜被清）或读 `m_isUsed` | `prophealthcabinet.cpp:116-129、61`、`checkpoint.cpp:186`、`director.cpp:754-757、5869`；本树无引擎 changelevel 实现 → 静态不可判 | 高（1 分钟成本，决定 c2 的柜是否真实存在） |

---

## 6. 分项信心指数

| 项目 | 信心（10 分制） | 说明 |
|---|---|---|
| §1 源码语义（0x40/0x8000 读取点、两阶段影响） | 9.0 | 逐行读过 `terrornav.cpp/h`、`zombiemanager.cpp`、`director.cpp`、`director_itemmanager.cpp`、`director_scriptedevents.cpp`、`prophealthcabinet.cpp`、`finaletrigger.cpp`、`items.h`、`func_break.cpp`、`props.cpp`、`terrorgamerules.cpp`、`vocalizer.cpp`、`terrorplayer.cpp`、`terrorfunctorutils.h` 对应行；读取点清单由 `r716_flag_uses.py` 全量导出（76 处） |
| §2 c3 工况判定（199 区 / id55 / 柜 / 电台 / 目标区 / 物资池） | 8.5 | 数字全部 NAV/VMF 实算+R715 探针实测；唯一未静态闭环的是 A3（panic 计时器是否真的开火）→ 已列 ⚠ 待实测 |
| §3 实机验证方案的可落地性 | 8.0 | VScript API 均来自 R715 探针实际用过；console 命令/关键字都能在源码定位；风险是 `NetProps` 的 `m_isGhost`/`m_bDisabled` 字段名未验证 → 已给替代；R715 实测 `IsPlayingOuttroStatsCrawl`/`GetRescueVehicleArea` 无接口 → 已从可用清单剔除并给替代 |
| §4 平衡数表（VMF 实算） | 9.0 | 逐实体解析 + 与 `probe_cruise_c{1,2,3}_r715.json` 的 `kit_spawn=3/3/2` 交叉一致；"起步弹药箱/模板/真实枪"三类已分类；全部 20 个静态 spawner 的 `spawnflags=2` 已逐条复核 |
| §4.3 推荐裁定依据 | 7.5 | 依据来自 R714/R717 学习报告原文（已逐行核对行号）+ R715 报告主代理裁定 L29 + 改动落点分析；"更偏向 B 还是 C"属主观权衡，留给主代理 |
| A3（非终局 panic→battlefield panic）成立与否 | ⚠ 6.0 | 源码链路已核实（`IsACrecendoEvent`→`m_isBattlefieldPanicEventActive`→`m_battlefieldSpawnSet`=空）；但 `logic_timer` 的 `spawnflags=1` 是否等价 "Start Disabled" 在本源码树无法证实（无 timers.cpp/FGD），必须实测（§3.2 A-a2） |
| 终局 Tank 出生分布（是否贴脸） | ⚠ 6.5 | 只能确认候选池=198 区 + 过滤规则；实际出生点分布需实测（§3.3） |
| c1/c2 急救柜在真实过图后是否被清空（§4.3-6） | ⚠ 5.5 | 清柜支路代码已读实（`prophealthcabinet.cpp:116-129`、`checkpoint.cpp:186`、`director.cpp:754-757/5869`），c1/c2 柜所在区确为 CHECKPOINT 且三图无 `info_changelevel`；唯一未知是引擎侧 `point_servercommand changelevel` 是否令 `IsTransitioned()` 为真（本树无引擎实现）→ 只能实机一次验证（R716-S9） |

---

## 7. 证据与复现（工具清单）

目录：`D:\L4D2_Work\_r716_study\tools\`（只读源码/只读 R715 产物；只写 `_r716_study\tools\evidence\`）

| 文件 | 作用 | 运行 |
|---|---|---|
| `r716_flag_uses.py` | 全量导出 L4D2 源码里 `SPAWN_FINALE|SPAWN_RESCUE_VEHICLE` 引用点（文件+行号+原文），附各文件 sha256 → `evidence/flag_uses.{json,txt}` | `python r716_flag_uses.py` |
| `r716_src_windows.py` | 按 42 个正则锚点把关键源码窗口（带行号）落盘 → `evidence/src_windows.md`、`evidence/src_index.json` | `python r716_src_windows.py` |
| `r716_nav_regions.py` | 解析 c1/c2/c3 `.nav`：属性直方图、0x40 z 分桶、0x8000 区、面积占比、电台/柜/登机点/19 个拾取点最近区 → `evidence/r716_nav_regions.{json,txt}` | `python r716_nav_regions.py` |
| `r716_audit_balance.py` | 解析三张 `.vmf`：classname 直方图、全部补给 spawner/模板/真实枪/柜的坐标+spawnflags+最近 NAV 区属性 → `evidence/r716_audit_balance.{json,txt}` | `python r716_audit_balance.py` |
| `r716_balance_table.py` | 由上面的 JSON 生成 §4.2 数值表（现状 / B / C / D） | `python r716_balance_table.py` |
| `r716_finale_ids.py` | 导出 c3 199 个 0x40 区 + 救援区 id 的 Nut 白名单（给探针用）→ `evidence/r716_finale_ids.nut` | `python r716_finale_ids.py` |
| `r716_sources.py` | 生成 `sources.json`（全部引用文件的绝对路径、sha256、字节数、引用行、用途） | `python r716_sources.py` |

**关键交叉核对（差值=0）**
- `r716_nav_regions.json` 的 c3 `finale=199, rescue_vehicle=1, finale∩rescue=1` ↔ `audit_static_r715.json`（`cruise_c3.finale=199, rescue=1, areas=1279, stand_area=3839`）↔ R715 报告 §3.3 L86 表格行 `1279|0|199|1|` 与 §6 L133（199，原 78）。
- `r716_audit_balance.json` 三图 `counts`：`weapon_first_aid_kit_spawn total=3 (static 2, template 1)`、`weapon_pain_pills_spawn total=3`、`weapon_adrenaline_spawn total=2`、`weapon_ammo_spawn total=9 (static 8, template 1)`、`weapon_molotov_spawn 3`、`weapon_pipe_bomb_spawn total=3 (static 2, template 1)`、`prop_health_cabinet 1（HC 3/3/2）`；↔ `probe_cruise_c1/c2/c3_r715.json` 的 `round_post_nav.kit_spawn=3/3/2, pills_spawn=0` ↔ R715 报告 §4.3 L110（"`weapon_first_aid_kit_spawn` 3/3/2、`pills_spawn=0`"）。
- 三图 `cruise_c{1,2,3}.nav` sha256 ↔ `pak_final_audit_r715.json`：c1 `e2d46852…3121b`（1,497,400 B）、c2 `5a7806cb…31606`（1,451,768 B）、c3 见 §2.1 表（1,101,961 B）。
- c3 的 7 个 FINALE 内静态 spawner 坐标/区号 ↔ `r716_nav_regions.txt` 的 `pickup_points_nav`（#2/#3/#7/#8/#12/#17/#18）逐点一致。
