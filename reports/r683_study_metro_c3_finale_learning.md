# R683 只读学习报告：metro_c3 终局是否从旧链（finale_end_trigger→game_end）升级为官方 trigger_finale 链

> 性质：只读评估学习线（只写 `D:\L4D2_Work\_r683_study\`；未启动游戏、未编译、未改 final_packages / repo 工具 / 门禁锁）
> 证据标注：【源码】= L4D2 源码行号；【实测】= VMF/BSP/NAV/MDL/VPK 文件实测；【推断】= 未实机验证的推理
> 主要数据文件：`D:\L4D2_Work\_r683_study\data_compare_r683.json`（830KB 结构化对照）、`source_finale_r683.md`（源码分析 387 行）、`r683_compare.py`（对照脚本）

## 0. 结论摘要（先看）

1. **metro_c3 现状是"无终局"旧链**：`finale_end_trigger`（trigger_multiple，600×600×392）与 `finale_game_end`（game_end）是唯二终局实体，任一幸存者一碰触发盒就 `EndGame`→GoToIntermission，没有尸潮/坦克、没有官方结算/outtro、也没有 `trigger_finale`、`env_outtro_stats`、`func_nav_attribute_region`，NAV 里 `SPAWN_FINALE(0x40)=0`、`SPAWN_RESCUE_VEHICLE(0x8000)=0`（1773 个 area 全图）。【实测】
2. **城市/高楼 c3 已是官方链且已验证**：city_c3/highrise_c3 有 `trigger_finale`(hamradio)、`FinaleRelay`、`TruckCheck`(entireteam=2)、`OuttroStats`、`info_survivor_position`、`attr_finale_room(64)`、`attr_rescue_vehicle(32768)`；NAV 实测 `FINALE=243 / RESCUE_VEHICLE=9 / CHECKPOINT=3`。【实测】
3. **源码硬要求已确认**：trigger_finale 无 model 会被 `UTIL_Remove`；+USE 开局要求全员最后已知 NAV area 带 `0x40`；终局刷怪只在 0x40 area 内（排除 0x8000/0x10000）；BOT 登车依赖 `0x8000` area 与 `GetRescueVehicleArea()`；`FinaleEscapeForceSurvivorPositions` 取的是触发它的 CBaseTrigger 的接触名单；获胜只认 `FinaleEscapeFinished` → `ESCAPE_VEHICLE_ESCAPED`；coop 下需 `env_outtro_stats.RollStatsCrawl` 拉起结算再 `StartScenarioExit`；旧链 `game_end` 直接 `EndMultiplayerGame→GoToIntermission`，与官方链不是一条路。【源码】
4. **地铁题材高度适配，但现有列车只是"静止无碰撞背景道具"**：`metro_train_4_1` 是 `prop_dynamic`、`solid=0`（玩家可穿过）、模型 `subwaycar_all_onetexture.mdl` 实测包围盒 512.63×119.17×158.37（与官方 DeadLine2 地铁终局同一模型家族），停在站台边 (4076.46, 2897.64, -722)，正好可作"登车"载具背景。**不需要改动 metro 既有机关/电梯/脚本**（电梯与 metro_gameplay 在 B2 x≈1258，距终局区 x≈4558 极远）。【实测】
5. **建议：升级官方 trigger_finale 链（方案 C），但分两阶段**——
   - **R684-1（最小安全止血，低风险，可当天做）**：只改旧链实体——把 `finale_end_trigger` 收缩到控制室内部（不再从站台 2837 起触发）、改 `entireteam=2` 全员触发（或至少延迟+淡出）→ relay 1.5s → `game_end`，避免"进站台/碰门就秒切结算"。
   - **R684-2（或 R685，正式升级）**：以 city_c3 已验证接线为模板 + 地铁专用改动：控制室 `hamradio` trigger_finale → `FinaleRelay`（发载具就绪/开 TruckCheck/杀 survivor_start_1..4）→ 站台列车北侧登车环带 `TruckCheck`（entireteam=2）→ `FinaleBoardRelay`（2.5s FinaleEscapeFinished + 12.5s OuttroStats.RollStatsCrawl）→ 4 个 `info_survivor_position`；删旧 `finale_end_trigger`/`game_end`/`finale_endcmd`；NAV 用 `.nav` spawn_attr 白名单补 0x40 与 0x8000（预计 FINALE≈230 area、RESCUE_VEHICLE≈23 area，须按验收清单复核）。
   - **不建议原样保留旧链**（与"机关太少、可玩性低"批评直接冲突，且旧触发盒覆盖站台 27 个 area，一步失误即结算）。

---

## 1. 三图终局对照（VMF/BSP/NAV 实测）

### 1.1 包一致性
- `final_packages\metro_campaign.vpk` 与 `_r681_work\out_r681\metro\metro_campaign.vpk` SHA256 均为 `A716C5A8A5464D186F0458A4064F92C7A1EEE16F90947C52B2D3A5DE825C0BB7`（match=true，`data_compare_r683.json:meta.vpk_sha256`）。【实测】

### 1.2 终局实体链对比（VMF）

| 项 | metro_c3（现状） | city_c3 / highrise_c3（R682 终版） |
|---|---|---|
| 实体总数 | 534 | — |
| `trigger_finale` | **0** | 1：`FinaleTrigger`，model=`models/props/terror/hamradio.mdl`，origin 房间中心（city: 4646.41,3009.11,483），type=0，spawnflags=0，StartDisabled=0；输出 `FinaleEscapeStarted → FinaleRelay,Trigger` |
| `game_end` | **1**：`finale_game_end` | **0** |
| 旧触发体 | `finale_end_trigger`（trigger_multiple，spawnflags=1，wait=0），bbox `[(4258.77,2837.06,-760) → (4858.77,3437.06,-368)]`（600×600×392），输出 `OnStartTouch → finale_game_end,EndGame`；覆盖 27 个 nav area（含 3 个救援壁柜区） | 无（有 `TruckCheck` trigger_multiple，entireteam=2，allowincap=0，allowghost=0，StartDisabled=1，wait=1，OnEntireTeamStartTouch → `FinaleTrigger,FinaleEscapeForceSurvivorPositions` + `FinaleBoardRelay,Trigger`） |
| 终局继电器 | 0 个终局 relay（2 个 logic_relay 全是 `metro_keyrelay_alley/control` 钥匙卡机关） | `FinaleRelay`（OnTrigger → FinaleTrigger,FinaleEscapeVehicleReadyForSurvivors,1.0 / TruckCheck,Enable,1.0 / 杀 survivor_start_1..4）；`FinaleBoardRelay`（FinaleTrigger,FinaleEscapeFinished,2.5 / OuttroStats,RollStatsCrawl,12.5） |
| `env_outtro_stats` | 0 | 1：`OuttroStats` |
| `info_survivor_position` | 4 个（`survivor_start_1..4`，起点 (-1476.09,-1119.98,-736) 等，带 SurvivorName） | 8 个（4 起点 + 4 登车座位，无名，Order 1..4） |
| `info_survivor_rescue` | 3 个：(4468.77,3077.06,-740)、(4638.77,3087.06,-740)、(4558.77,3217.06,-740)，处房间内 | 0 |
| `func_nav_attribute_region` | **0** | 4 个（含 `attr_finale_room`=64、`attr_rescue_vehicle`=32768） |
| 终局脚本实体 | 无终局 logic_script；`logic_script` 2 个：`metro_mech_script`（vscripts=metro_gameplay，origin 1258.78,-44.66,-512）、urban_random（origin 0,0,352） | — |
| 其他 | `point_servercommand finale_endcmd`（无输出，死接线）；`logic_auto` 只设 tonemap | `logic_auto` 含 `OnMapSpawn → attr_finale_room,ApplyNavAttributes,1.0` |

证据：`data_compare_r683.json:maps.metro_c3.end_zone` / `docs` 实测 VMF 文本（metro_c3.vmf 行号：finale 实体 id 21284–21292；city_c3.vmf 实体块 ≈413300–413660）；city 具体接线亦见 `coord2map.mjs:8411-8576` 生成代码。

### 1.3 NAV 属性与终点空间（.nav 实测）

| 图 | 总 area | FINALE 0x40 | RESCUE_VEHICLE 0x8000 | CHECKPOINT 0x800 | PLAYER_START 0x80 | RESCUE_CLOSET 0x10000 |
|---|---|---|---|---|---|---|
| metro_c3 | 1773 | **0** | **0** | 14 | 14 | 3 |
| city_c3 | 6955 | 243 | 9 | 3 | 3 | 0 |
| highrise_c3 | 6955 | 243 | 9 | 3 | 3 | 0 |

metro_c3 终点细节：
- 旧触发盒 `finale_end_trigger` 与 **25** 个 area 相交（`data_compare_r683.json:end_zone.areas_in_trigger_bbox`；本代理 AABB 相交粗算为 27，口径差异见下），含房间层 area 12 与若干平台/上层 area；无壁柜区。
- 终点 checkpoint 门 `checkpoint_entrance`（prop_door_rotating_checkpoint，sf=8192，returndelay=-1）在 (4530.77,2945.06,-695.33)；终点房（rescue_room landmark 4558.77,3137.06,-612）地面 area 12（bbox 4400..4725 × 2975..3300，z**-747.969**，325×325u）。
- 终点门外通道：area 3798（bbox 4550..4575 × 2900..2950，z -767.97→-747.97，中心 (4562.5,2925,-757.97)）**宽仅 25u**，而玩家直径 32u；R681 实机仅靠单帧擦边通过（`r681_study_report.md` §3.6）。这是旧链几何脆点。
- 站台层：z=-723.969（大量 area，x≈3800..5175、y≈2325..3475）；轨床层：z≈-768（y 2850..2950 的条带）；上层平台/夹层：z≈-677 / -611 等。

### 1.4 地铁列车（metro_train）实测
- `metro_train_4_1`：`prop_dynamic`，model=`models/props_unique/subwaycar_all_onetexture.mdl`，origin `(4076.46, 2897.64, -722)`，angles `0 0 0`，spawnflags=256，**solid=0（无碰撞、可穿过）**，disableshadows=0。
- 模型 studiohdr bbox（从 `left4dead2_dlc2\pak01_dir.vpk` 提取到 `_r683_study\subwaycar_all_onetexture.mdl` 实测）：`hull_min [-256.36,-60,-2.09]`、`hull_max [256.27,59.17,156.28]` → 尺寸 **512.63 × 119.17 × 158.37**；推得列车占据 x≈3820.1..4332.7、y≈2837.6..2956.8、z≈-724.1..-565.6，底面对齐站台面（-724）。【实测】
- 同系列门模型 `subwaycar_all_onetexture_sidedoor.mdl`（48.58×2.8×97.65）、`_enddoor.mdl`（2.86×57.61×97.65）也在 DLC2 中。【实测】
- 官方先例（`_r677_study\official_finale_vmf_dump.txt:74-135`，DeadLine2 地图）：官方用**同一族地铁车厢**做救援载具——`func_tracktrain "train"`(spawnflags=530, target=track01, speed=0) + path_track 01→02→03；到达 track02 `OnPass` → `train.Stop`、门 Open、`train_trigger.Enable`、`radio.FinaleEscapeVehicleReadyForSurvivors`；`train_trigger`(trigger_multiple，entireteam=2) `OnEntireTeamStartTouch` → `train_continue_relay` → `train.StartForward`、门 Close、`radio.FinaleEscapeForceSurvivorPositions`(0.2s)、相机、fade、`train_end_relay` → `outro.RollStatsCrawl`(10s)、fade(5s)、`radio.FinaleEscapeFinished`(2s)；4 个 `info_survivor_position train_survivor_pos1..4`。→ 地铁"列车登车"在官方体系内是成熟范式。【实测/官方 VMF dump】

---

## 2. 官方 trigger_finale 链硬要求（源码静态，行号见 source_finale_r683.md）

| 类别 | 要求 | 证据 |
|---|---|---|
| 硬 | `trigger_finale` 必须设 model；无 model 名直接 `Warning+UTIL_Remove`，无运行期默认模型；**无专属 spawnflags 位** | `finaletrigger.cpp:121-127`，`:50-85` |
| 硬 | 非生存模式 +USE 开局：**所有存活幸存者 last-known NAV area 必须带 `SPAWN_FINALE(0x40)`**，否则不触发；`ForceFinaleStart` 同样门槛 | `finaletrigger.cpp:282-296`、`finaletrigger.h:215-234`、`terrorfunctorutils.h:1177-1183` |
| 硬 | `StartFinale()` 必须调 `TheDirector->OnFinaleStarted(type)`；一轮只开一次；type KV（0 标准/1 冲锋/2 自定义/4 搜刮） | `finaletrigger.cpp:321-354`、`director.cpp:5109-5114` |
| 硬 | NAV 位：`SPAWN_FINALE=0x40`、`SPAWN_RESCUE_VEHICLE=0x8000`、`SPAWN_RESCUE_CLOSET=0x10000`；开局前不进 FINALE area 刷怪、开局后只在 FINALE area 刷怪，且 `RESCUE_VEHICLE|RESCUE_CLOSET` 排除出终局刷怪集 | `terrornav.h:128/137/138`、`zombiemanager.cpp:3551-3561`、`:1040-1044` |
| 硬（BOT） | BOT 登车与 `GetRescueVehicleArea()` 依赖 `0x8000` area；无 0x8000 则 BOT 找不到上车点 | `terrornav.cpp:3646-3656`、`survivorlegsenterrescuevehicle.cpp:137-156` |
| 硬 | `FinaleEscapeForceSurvivorPositions` 只收 `inputdata.pCaller` 为 CBaseTrigger 时的 `GetTouchingEntities()` 存活幸存者（经 relay 转发会退化为全队收集）→ **TruckCheck 应直连该输入** | `finaletrigger.h:163-184` |
| 硬 | `entireteam` 存队伍编号（2=幸存者），整队判定要求所有满足条件玩家都在触发体内（allowincap/allowghost 控制倒地/幽灵是否算） | `triggers.cpp:934`、`:1072-1114`（判据 1095）、`:1126` |
| 硬 | 胜利状态机：`OnFinaleEscapeVehicleReady`→WAITING；`OnFinaleEscapeForceSurvivorPositions`→LEAVING；`OnFinaleEscapeFinished`→ESCAPED；`IsFinaleWon()` 仅 ESCAPED 为真 | `director.cpp:5188-5207`、`:5326-5358`、`:5362-5399`、`:5135-5144` |
| 硬/流程 | coop 下 `OnFinaleEscapeFinished` 不会自动 `StartScenarioExit`（需显示字幕），必须由 `env_outtro_stats` 发 `RollStatsCrawl` 拉结算，看完再 `StartScenarioExit` | `director.cpp:5394-5397`、`envmessage.cpp:382-397`、`:413-426` |
| 硬（对照） | 旧链 `game_end` → `InputGameEnd→EndMultiplayerGame→GoToIntermission`，**不走** Director 终局状态、不给 `FinaleWon/MissionWon`、无 outtro 统计 | `maprules.cpp:238-251`、`multiplay_gamerules.h:210` |
| 软 | 4 个 `info_survivor_position` 供 `OnForceSurvivorPositions` 按 Order/角色固定；`survivor_start_1..4` 若存在会被优先匹配（R677 实测过被拉回起点，故需在 FinaleEscapeStarted 时 Kill 掉） | `director.cpp:5223-5281`；`coord2map.mjs:8483-8491` |
| 软 | 相机 `point_viewcontrol` 非 C++ 必需；`info_landmark` 只服务 changelevel，与终局无关 | `changelevel.cpp:119-214`；source 报告 4.5 |
| 不确定 | 官方 `director_base.nut`/`TruckCheck` 脚本在 VPK 未解包（本机松散 .nut 无）；结论以 C++ 硬要求 + 官方 DeadLine2/city_c3 实体接线为准，未实机验证 | source 报告 6.3 U1/U2 |

---

## 3. 地铁题材适配评估

### 3.1 主题可行性：**适配**
- 场景是 B3 地铁站台 + 控制室（`rescue_room`）；列车 `metro_train_4_1` 就停在站台边、控制室西侧（x 3820..4333，y 2838..2957，底 z=-724），玩家从站台可直面车厢侧面（y≈2838 处），题材上"呼叫/跳上最后一班地铁撤离"完全成立，且官方 DeadLine2 就是地铁车厢终局（同一模型族可作 door 变体）。
- 但现状列车是单节 512u 的 `prop_dynamic`、**solid=0**（非实体碰撞，可穿模），无 `func_tracktrain`/`path_track`，也无"驶入/驶离"动画。R677 已实证：移动载具路径容易压几何/埋地（city 卡车最终改常驻静止，`coord2map.mjs:8474-8477`）。**R684 建议照搬"常驻静止载具"范式**：列车继续原地静止（solid=0 不动，避免改碰撞/困人），只在站台列车门口做登车环带。

### 3.2 官方链在地铁上的落点（建议参数，R684 需按验收单定稿）

1) **trigger_finale（电台）**：控制室房间中心（4558.77,3137.06）地面 -747.969 → 原点 z 取 floorTop 口径（city 为 floor+20；R677 生成器 `coord2map.mjs:8408-8414`）≈ **-727.97**；model=`models/props/terror/hamradio.mdl`（必须，H1）；type=0，spawnflags=0，FirstUseDelay=0，UseDelay=0，StartDisabled=0；输出 `FinaleEscapeStarted → FinaleRelay,Trigger`。可配 env_glow（同 city）。
2) **attr_finale_room(0x40)**：按 city 现行公式（ex±…：`coord2map.mjs:8444-8447` 的 900/240/600 经验值）落在地铁上为 `[3658.77,2237.06,-771.97] → [4798.77,4037.06,-171.97]`。实测该盒与 **230 个 area** 相交：z=-724 层 88 个、-677 层 45 个、-719.5/-722.5 层 38 个、-768 层 9 个、-611 层 8 个等；含房间 area 12；含 3 个 RESCUE_CLOSET（属 0x10000，会按源码自动被排除出终局刷怪集，无需剔除）；**不含起点/CHECKPOINT 14 个 area**（仅“含 START/CHECKPOINT/CLOSET 位=3”，即那 3 个壁柜区）。→ 能避免 R679 的"终局区太小/全可见导致刷不出尸"根因（终局区扩大覆盖整个站台）。风险【推断】：需实机确认终局刷怪集非空且这些 area 被墙/柱/遮挡过滤。
3) **attr_rescue_vehicle(0x8000) + TruckCheck（登车环带）**：列车北侧站台（y 2600..2838，站台面 z=-723.969）。候选：
   - TruckCheck 环带 `[3850, 2600, -760] → [4300, 2838, -680]`（z 顶 -680 避开上层 -677 area，不把楼上玩家算登车）；实测 25 个 area 中心落入（17 个 -724 平地 + 4 个 -722.5 + 2 个 -721 + 4 个 -719.5 站台边缘），全部在站台层【实测】。
   - RESCUE_VEHICLE 属性区 `[3850, 2600, -760] → [4300, 2838, -722.5]`（z 顶 -722.5 只吃 -724/-722.5/-721 层，不碰 -677 上层）；实测覆盖 23 个 area，无房间 area 12、无壁柜区【实测】。
   - **R679 教训必须执行**：救援区内所有 area 的中心都要在 TruckCheck 环带内。本次实测此候选有 2 个 area（id 3476 中心 x=3837.5、3752 中心 x=4312.5）中心落在环带外；盲扩环带到 3825/4325 又会引入 3 个新外侧中心（id 37/197/379）。→ R684 必须用脚本按 area-id 逐项核对/微调（或直接按"中心在环带内的 area 白名单"写 .nav 位），不能随手拉大矩形。【实测】
4) **接力接线（照搬城市验证版）**：
   - `FinaleRelay`（logic_relay）：`OnTrigger → FinaleTrigger,FinaleEscapeVehicleReadyForSurvivors,1.0`；`OnTrigger → TruckCheck,Enable,1.0`；`OnTrigger → survivor_start_1..4,Kill,0`。
   - `TruckCheck`（trigger_multiple）：entireteam=2，allowincap=0，allowghost=0，StartDisabled=1，wait=1；`OnEntireTeamStartTouch → FinaleTrigger,FinaleEscapeForceSurvivorPositions,0` + `FinaleBoardRelay,Trigger`。
   - `FinaleBoardRelay`：`OnTrigger → FinaleTrigger,FinaleEscapeFinished,2.5`；`OnTrigger → OuttroStats,RollStatsCrawl,12.5`。
   - `OuttroStats`（env_outtro_stats）放房间中心地面。
   - `info_survivor_position` ×4（Order 1..4，无名）放环带内已知平台上：如 (3950,2762,-720)、(4162.5,2762,-720)、(3987.5,2737.5,-720)、(4162.5,2737.5,-720)（均对应实测有 NAV 的站台 area；R684 需再验）【实测+推断】。
   - 可选 `logic_auto`：`OnMapSpawn → attr 区 ApplyNavAttributes,1.0`（若继续用 brush 区；若直接改 .nav 位则不需要）。
5) **旧链处置**：必须删除或彻底禁用 `finale_end_trigger`（其 600×600 盒覆盖 25 个 area，站台上就会触发）、`finale_game_end`、`finale_endcmd`；否则新旧并存会出现"还没打终局就 EndGame"。验收要求 metro_c3 中 `game_end=0`、`trigger_finale=1`。
6) **NAV 位落地路径**：优先**直接改 metro_c3.nav 的 spawn_attr 位**（0x40/0x8000 白名单）并用现有 `PATCH_NAV` 对齐 BSP 大小（R682 已用同法处理 city/highrise 的 nav 位与 BSP 头，见 `patch_all_r682.py:255-283`），避免向 BSP 加 `func_nav_attribute_region` 笔刷实体导致 srctools 重排 faces/models 风险（R682 审计刻意只动 ENTITIES lump，`patch_all_r682.py` 头部注释）。若走 nav_generate 重烘，需实机/工具链复核时间与结果。

### 3.3 地铁既有机关/脚本/电梯是否受影响
- `metro_gameplay`（logic_script `metro_mech_script`，origin 1258.78,-44.66,-512，触发器/电梯/门 在 B2-B3 西段）与终局区（x≈4558,y≈3137）相距 ~4000u，**互不相交，不需要改**。【实测】
- 电梯 `func_elevator`（metro_elevator，-708→-348）也在 B2 西段，与终局无关，不改。【实测】
- `urban_random.nut`：开局随机锁 20% `func_door`/`prop_door_rotating`（不含 `prop_door_rotating_checkpoint`）；`metro_room_door_4_n/4_s`（x=5110.85）可能被随机锁，但它们在站台最东端、不在登车环带（x 3850..4300）与终局房（x≤4725）内，不影响终局；电梯厅 `func_door` 随机锁是既有行为，本轮不动。若想消除不确定，可把 `metro_room_door_4_*` 加白名单，非必需。【实测/推断】
- `info_survivor_rescue`×3（房间内，z=-740）在终局中基本停用（`director.cpp:7521-7529`：终局中只兜底已呼救者）；建议保留不动（不删，避免动房间内容），只是不再承担终局职责。【源码】

### 3.4 对 c1→c2→c3 战役与 final_packages 的影响
- c2→c3 换关：`checkpoint_changelevel_metro_c3`（map=metro_c3, landmark=landmark_metro_c3）依赖起点 `info_landmark`，**保留 `landmark_metro_c3` 与 checkpoint_entrance 门不动**即可；官方链不用 `info_changelevel`。
- 流程变化：删旧链后，玩家不再"进站台即结算"，必须先全员站进 0x40 区→+USE 控制室电台→打完标准终局波次→车就绪→全员进站台登车环带→结算。这会**首次给 metro 增加真正的终局玩法**（回应"机关太少、可玩性低"批评）。
- final_packages：只需重打 `metro_campaign.vpk`（新 VMF/BSP/NAV）并更新 `final_packages\metro_campaign.vpk`；city/highrise/island/wheat 三包应保持 SHA256 不变；做完须过隐私扫描与全包审计。
- 生成器回归风险：`coord2map.mjs:541-548` 明确对 `opt.metro` **不强制 finaleRescue**（非 city/island/farm/maze 才强制），且 8400+ 官方分支是按 city/highrise 写的（停靠 `truck_nuke`、tx/ty 车道搜索、`TruckProp`）。R684 若只手工补丁 metro_c3 而不改生成器，**下次用同样参数重生成 metro 会回退成旧链**。→ 必须要么在生成器加 metro 专用官方终局分支（用现有 `metro_train_4_1` 作载具、不生成卡车、不走 `_evacLaneOk` 步道搜索），要么把 metro 补丁固化为可重复执行的 post-patch（含回归断言）。

---

## 4. 三方案对比与建议

| 方案 | 内容 | 优点 | 风险/成本 | 判断 |
|---|---|---|---|---|
| A 保留旧链 | 原样不动 | 0 成本 | 进站台/碰门即 EndGame；无终局玩法、无结算统计；旧触发盒 25 area；终点通道仅 25u 宽脆点 | **不采纳** |
| B 分阶段先补旧链最小安全改法（R684-1） | ① `finale_end_trigger` bbox 收缩到控制室内部（如 [4400,2950,-760]→[4725,3300,-368]，只覆盖房间可行走 area 12/3799），不再从站台 y=2837 起触发；② `wait=1`；③ 改 `entireteam=2`+`OnEntireTeamStartTouch`（过渡期建议 allowincap=1 以免全倒软锁）→ 新增 `FinaleEndRelay` 延迟 1.5s + `env_fade` 淡出 → `finale_game_end EndGame`；④ 删除 `finale_endcmd` 死接线 | 不改 NAV/BSP 几何、不碰任何脚本；可当天完成并回归；立即消除"秒结算" | 仍是 game_end 硬切，无终局波次/outtro；只是止血 | **可作 R684 第一小步/回滚保险** |
| C 升级官方 trigger_finale 链（正式目标） | 第 3.2 节全套：trigger_finale+FinaleRelay+TruckCheck+FinaleBoardRelay+OuttroStats+info_survivor_position×4，删旧链；.nav 补 0x40/0x8000（白名单） | 拿到官方终局波次/坦克、全员登车、outtro 统计、MissionWon；与 city/highrise 对齐；地铁题材由官方同族车厢支撑；直接提升可玩性 | 需改 VMF/BSP 实体 lump + .nav 位（精准白名单）；需实机完整终局验证（耗时长）；生成器需加 metro 分支防回退；0x8000 不得覆盖房间 area 12 的 0x40 | **推荐（分两阶段：B 先兜底 → C 落地验收）** |

**明确建议**：不保留旧链；**以方案 C 为 R684 目标**，若 R684 验证预算不足，则先上方案 B 并把 C 列入 R684 后续或 R685（不将 B 当作长期形态）。不做无关的大改（不动地铁几何、电梯、metro_gameplay、urban_random；不动 city/highrise/island/wheat 包）。

---

## 5. R684 若实施的验收清单（量化）

### 5.1 静态（VMF/BSP）
- [ ] `metro_c3.vmf/.bsp` 实体（BSP ENTITIES lump 与 VMF 一致）：`trigger_finale`=1（targetname `FinaleTrigger`，model=`models/props/terror/hamradio.mdl` 非空，type=0，spawnflags=0，StartDisabled=0，origin≈4558.77 3137.06 -727.97±2，输出 FinaleEscapeStarted→FinaleRelay）；`env_outtro_stats`=1；`TruckCheck`=1（entireteam=2，allowincap=0，allowghost=0，StartDisabled=1，wait=1，bbox=环带候选并按 5.2 定稿）；`FinaleRelay`=1、`FinaleBoardRelay`=1（输出延迟 1.0/1.0/0×4、2.5/12.5）；`info_survivor_position` 无名新增=4（Order 1..4，位置在环带内 NAV 上）；旧链 `finale_end_trigger`=0、`game_end`=0、`finale_endcmd`=0；`survivor_start_1..4` 保留但被 FinaleRelay Kill。
- [ ] 除 ENTITIES 外无 geometry/model/faces lump 变化（若只改 .nav 位则 BSP 仅 ENTITIES lump 变；若有 brush 区需列出 changed lumps 并复核）。
- [ ] VMF 与 BSP 实体数差异 ≤ 已知（以 R682 审计基线口径）。

### 5.2 NAV（metro_c3.nav）
- [ ] 总 area 仍 1773；`CHECKPOINT=14`、`PLAYER_START=14`、`NO_MOBS=14` 不变；`RESCUE_CLOSET=3` 不变。
- [ ] `SPAWN_FINALE(0x40)` 新增 area 集合 = 对候选 `[3658.77,2237.06,-771.97]–[4798.77,4037.06,-171.97]` 相交集合（实测 230 个，含 area 12/3799 房间、3 个 closet 允许；**不含**起点 14 个）；且被 0x8000 覆盖的 area 中**不含房间 area 12 与其内 3 个 closet**。
- [ ] `SPAWN_RESCUE_VEHICLE(0x8000)` 新增 area = 定稿救援区集合（候选 23 个，z∈{-724,-722.5,-721}；**所有中心必须在 TruckCheck 环带内**，逐一列出 id 断言；候选有 2 个越界需先修；不得含上层 -677/-719.5 之外的错区）；无 0x8000 区域落在终点房内。
- [ ] `.nav` 头 `bsp_size` == 新 BSP 文件大小（`PATCH_NAV` 校验）；spawn_attr 变化集 == 预期白名单（无意外改动）。

### 5.3 运行期（实机/自动探针）
- [ ] 启动前按惯例先读 console.log 确认无报错；`nav_show_attributes`（或控制台）确认 0x40/0x8000 生效、终局刷怪集非空（预计 200+ 个可刷 area）。
- [ ] `+USE` 电台：全员不在 0x40 区时拒绝；全员在 0x40 区时触发 `FinaleStart`（director `IsFinale()` 真）；波次/坦克按标准 finale 跑（不再一进站台就 EndGame）。
- [ ] `FinaleEscapeStarted`→FinaleRelay：1s 后 `FinaleEscapeVehicleReadyForSurvivors` + `TruckCheck Enable`；`survivor_start_1..4` 被 Kill（不出现被拉回起点）。
- [ ] TruckCheck：只有存活幸存者全员在环带内才 `OnEntireTeamStartTouch`；随即 `FinaleEscapeForceSurvivorPositions`（直连 FinaleTrigger）+ `FinaleBoardRelay Trigger`；4 人分别落位到 4 个新 info_survivor_position（非起点）；2.5s `FinaleEscapeFinished`→`IsFinaleWon()` 真；12.5s `OuttroStats.RollStatsCrawl`→统计屏→`StartScenarioExit`→回大厅/下一场景。
- [ ] 反例：单人/倒地未全队时**不**触发结算；旧 `EndGame` 不再出现；终点房/站台任何位置都不会提前结算。
- [ ] c2→c3 换关探针 PASS（落在 landmark_metro_c3，起点正常）；metro c1/c2 行为不变；metro 电梯/钥匙卡机关/urban_random 随机门仍正常。
- [ ] BOT 能从终点房走回站台登车环带（0x8000 选中且非 dead-end，R679 同类问题不复发）。

### 5.4 打包与回归
- [ ] 重打 `metro_campaign.vpk`（仅此包字节变化；city/highrise/island/wheat 三包 SHA256 与 R682 终版一致）；更新 `final_packages\metro_campaign.vpk`；全量审计/隐私扫描 0 命中。
- [ ] 生成器 `coord2map.mjs` 已加 metro 官方终局分支或可重复 post-patch；用同 seed 重生成 metro_c3 断言 `trigger_finale=1, game_end=0`（防回退）。
- [ ] 产出 R684 实测记录（console.log 路径、截图/探针 JSON、NAV/VMF 审计 JSON）。

---

## 6. 证据与未验证边界
- 【实测】数字全部来自：`metro_c3.vmf`/`metro_c3.nav`（out_r681，与 final_packages 同 SHA）、`city_c3.*`/`highrise_c3.*`（out_r682）、`subwaycar_all_onetexture*.mdl`（DLC2 VPK 提取，已落 `_r683_study`）、`data_compare_r683.json`、`quick_metro_region*_r683.py` 与 `quick_nav_attr_r683.py` 输出、`_r677_study\official_finale_vmf_dump.txt:74-135`。
- 【源码】均来自 `D:\L4D2_Work\l4d2_src\l4d2_src-main\...`，逐条行号见 `source_finale_r683.md`（未实机验证）。
- 【未验证/不确定】① 官方 DeadLine2 的 `TruckCheck` 类脚本/官方 director_base.nut 未解包，登车阈值以 C++ 与 city_c3 验证接线为准；② 终局刷怪集在 metro 站台 0x40 区里的实际非空/可见性过滤效果需实机；③ 载具 `func_tracktrain` 驶入/驶离（若做 Phase 3）需先查轨道与隧道净空，本轮未测；④ 0x40 区 230 个 area 里含 -677/-611 上层平台，是否会引起 BOT/刷怪异常需实机确认，必要时把 z 顶收紧/缩减范围（代价是上层玩家可能不在终局区）；⑤ 所有运行期结论未启动游戏验证。

## 7. R683 产物文件清单（均在 `D:\L4D2_Work\_r683_study\`）
- `r683_study_report.md`（本报告）
- `source_finale_r683.md`（源码分析，387 行）
- `data_compare_r683.json`（三图结构化对照 832KB）+ `data_compare_r683_summary.md`（22KB 中文摘要）+ `r683_compare.py`（对照脚本，子代理产出）
- 口径备注：子代理实测 `metro_c3.nav` 的 area 3798 `spawn_attr=0x0`，与 R681 报告"终点区 1 个 0x2800 区"不一致；本代理核对 `quick_nav_end2_r683.py` 输出亦为 0x0（CHECKPOINT 14 个全在起点屋），按现文件实测为准。
- `quick_nav_attr_r683.py`、`quick_metro_region_r683.py`、`quick_metro_region2_r683.py`、`quick_metro_region3_r683.py`（NAV 统计复核脚本）
- `vmf_entities_r683.py`（VMF 实体解析）
- `extract_subwaycar_r683.mjs`、`find_subwaycar_r683.mjs`、`subwaycar_all_onetexture*.mdl`（模型 bbox 实测）
