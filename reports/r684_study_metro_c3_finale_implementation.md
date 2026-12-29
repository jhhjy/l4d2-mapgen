# R684 只读学习线：复核 R683 `metro_c3` 官方 `trigger_finale` 落地设计

> 只读声明：本轮只写 `D:\L4D2_Work\_r684_study\`，未启动游戏、未编译、未改地图/VMF/NAV/生成器源码、未碰 autopilot 锁。
> 复核对象：`D:\L4D2_Work\repo\reports\r683_study_metro_c3_finale.md`（R683 报告，§3.3/§3.4/§4/§5）。
> 对照基线：`metro_c3` R681 产物（VMF `9328b4f1DE65` / NAV `38D215F503DD`）、`city_c3` R682 NAV `5D0539F4D8BB`、源码 `D:\L4D2_Work\l4d2_src\l4d2_src-main`、生成器工作树快照（2026-12-29 22:31，`coord2map.mjs` E6481814C275 / `metro.mjs` 0A3E6E3BDD76 / `build_type_campaign.ps1` 0F7EC7A774A7，均为主代理未提交改动）。
> 独立脚本文本：`r684_verify.py`、`r684_depth_check.py`、`r684_fixprobe.py`，明细 JSON：`r684_verify.json`（本目录）。

## 0. 结论速览

| # | 结论 | 对 R684 的影响 |
|---|---|---|
| K1 | **R683 的 `GetRescueVehicleArea()` 结论不成立**：按源码父链最短语义（`terrornav.cpp:3530-3565,3742-3757`）复算，21 区里 6 个坡道全部 depth=4，15 个平地最高 depth=3 → 引擎按 `>` 先到先得选中 **3722（坡道，25×25，中心 4237.5,2762.5,-722.5）**，不是 R683 说的 3736 平地。出边/无向/含入边三种口径结果一致。 | **P0**：需把 `attr_rescue_vehicle` 的 **y 上沿从 2838 收到 2749**（已验证：引擎口径恰命中 15 区全 `-724` 平地、0 坡道；此时期望 `GetRescueVehicleArea()=452` 平地）。工作树当前仍是 `_ringY1=2838`（`coord2map.mjs:8447`）。 |
| K2 | **“25u 门洞瓶颈”是把 NAV 细格当成物理通道**。VMF 世界刷实测终点屋南墙两段 `x 4358.77..4530.77` 与 `4586.77..4758.77`，门洞净宽 **56.0u**（= `SPEC.doorWidth=56`），门外一步台阶刷 56×32（顶 −758，比室内 −748 低 10u）；再往南是 **80u 宽、4 级 11u 踢面/36u 踏面** 的台阶通到轨床 −768（轨床到站台 −724 共 44u，级差 11u < 引擎 18u 步高）。25×25 只是 NAV 在门/台阶区的细分格。 | 不必“扩门/修坡道”；R5 从“几何阻断”降级为“BOT 走 25u 细格链的蹭墙风险，实机验证”。4 站位有向跳数 11~15，15 平地全有向可达。 |
| K3 | **0x40 判据口径要改**：`m_finaleSpawnSet` 只来自 NAV `0x40` 且无 `0x8000/0x10000`（`zombiemanager.cpp:1040-1044`）；171 区里无 jump/crouch 位，扣 21 个 rescue 区 → 候选 **150 区**（按 K1 修成 15 平地后 **156 区**；city 基线 234 区）。R683 引用的 `info_zombie_spawn 9/72` **与波次刷怪无关**：72 个全是无名、无任何 output 引用的脚本点实体（`infozombiespawn.cpp` 只有 `SpawnZombie/StartleZombie` 输入），应从证据链删掉。 | 静态验收改断言“0x40=171 区、候选 = 171−rescue 区数、room area12 ∈ 0x40 且 ∉ 0x8000”；室内可见性过滤（`zombiemanager.cpp:3585-3593`）只能实机确认，0x40 区数不是充分条件。 |
| K4 | **R683 的“宽盒 23 区/17 平地、收紧 x 才排除 3476/3752”是多算**：按引擎严格相交（`region.lo/hi` 触碰边不算重叠）宽盒 `[3850..4300]` 与收窄盒 `[3862.5..4287.5]` **都恰中 21 区（15 平地+6 坡道）**；3476 的 AABB x=[3825,3850] 与 3850 相切、3752 x=[4300,4325] 与 4300 相切，均不相交。`areaExtent.hi.z+=1` 也不改变集合。收窄 12.5u 仍推荐保留（把边距从“相切 0u”变成 12.5u，抗 nav 重烘抖动），但理由要改写，不是“排除”。 | 文档口径修正；收窄属性盒保留（但 y 上沿按 K1 改 2749）。 |
| K5 | **生成器接线与 R683 §4 基本对得上**（快照）：builder 对 metro 无下一关 c3 传 `--finale-rescue --finale-chance 0`（`-NoMetroOfficialFinale` 可回退）；生成器 `_isMetroOfficial=!!opt.metro`，锚点取 `stats.metroTrainAnchors` 的 `metro_train_4_1`；环带/0x8000 盒/0x40 盒（顶 −700）/4 站位/trigger_finale(hamradio, z=−748)/FinaleRelay/TruckCheck/FinaleBoardRelay/4 个无名 `info_survivor_position(Order1-4,z=−720)`/logic_auto 1s 均与设计一致；旧链 4 实体在 `finaleRescue` 下确实跳过；点实体过滤对 metro 走 `_inMetroFoot`，4 站位/trigger/outtro 都在 hall4 足迹内不会被裁。**新发现 4 条接线风险**见 §6（`_isMetroOfficial` 未限末关、双节车锚点只取首节、站位 offset 依赖锚点小数与 25u 绝对栅格、logic_auto 只刷 `attr_finale_room` 未刷 `attr_rescue_vehicle`）。 | 修 K1 + 补 §6 的限定/断言即可，无结构性返工。 |

---

## 1. 复核方法与独立脚本

- NAV 解析复用 `repo\tool\nav_parser.py`，但**属性区命中**改成照抄 `terrornav.cpp:6099-6144`（`CFuncNavAttributeRegion::InputApplyNavAttributes`）：取 NAV 区四角整体 AABB，`areaExtent.hi.z += 1.0`，与区域 brush 严格相交（`lo<other.hi && hi>other.lo`；R683 脚本用 `<=` 把“相切”也算重叠，这是 K4 差异来源）。
- 救援区选择模拟照抄 `terrornav.cpp:3530-3565`（`RescueVehicleAreaDepth` 数父链长度，cap 16）+ `3742-3757`（`FOR_EACH_VEC(rescueVehicleVector)`，`depth.m_depth > maxDepth` 严格大于才替换；`rescueVehicleVector` 顺序 = `FOR_EACH_VEC(TheNavAreas)` = NAV 文件顺序）+ `nav_pathfind.h:594-670`（`SearchSurroundingAreas` 用 `INCLUDE_INCOMING_CONNECTIONS|INCLUDE_BLOCKED_AREAS`，对非 rescue 区 functor 返回 false 不再展开）。
- VMF 只读解析用 `srctools.vmf`（世界刷 `vmf.brushes` + 实体/输出）。
- 源码引用：`finaletrigger.cpp:112-159/252-318`、`terrorfunctorutils.h:1159-1190`（`SurvivorsInFinaleScan` 查 `SPAWN_FINALE`）、`terrornav.cpp:3380-3429`（`FindGoalArea` 顺序：`nav_flow_target`→`GetLastCheckpoint`（来自 `info_changelevel`，c3 无）→`trigger_finale` 且最近 NAV 区带 0x40）、`zombiemanager.cpp:1040-1050/3410-3594`、`survivorlegsenterrescuevehicle.cpp:47-53/81-97`。

## 2. 设计复算（引擎口径）

| 盒 | 范围 | 命中 | 其中平地 | 中心 z 直方 | 与 R683 对照 |
|---|---|---:|---:|---|---|
| TruckCheck 环带 | `[3850,2600,-760]-[4300,2838,-680]` | 环带内 NAV 中心 25 区 | 15（109,375 u²） | −724×15、−722.5×4、−721×2、−719.5×4 | 一致（25/15） |
| 0x8000 收窄盒（R683/工作树） | `[3862.5,2600,-760]-[4287.5,2838,-722.5]` | **21** | **15** | −724×15、−722.5×4、−721×2 | 计数一致；**K1：6 坡道导致选坡道** |
| 0x8000 宽盒（对照） | `[3850,2600,-760]-[4300,2838,-722.5]` | 21（严格相交） | 15 | 同上 | K4：R683 的“23/17”是非严格相切计数 |
| 0x40 地面层盒（工作树/提案） | `[3658.77,2237.06,-772]-[4798.77,4037.06,-700]` | **171** | **101**（1,011,875 u²） | 最高中心 z −719.5，无 −677/−611 | 一致（171/101）；2 区 center 在 hall4 外（4101 `(3962.5,2100,-766)`、4191 `(3862.5,2262.5,-762)`，南隧道，有向可达 19/20 跳） |
| 0x40 全高盒（对照） | 同上，顶 −172 | 230 | 159 | 多 −677×45、−674.5×1、−619×4、−611×8、−564×1 | 一致；不能用 |

- 21 区 id：`38,49,452,454,3736,3721,3708,4331,3608,3627,3491,3707,4332,4333,3492`（15 平地）+ `3722,3720,3505,3706,3609,3493`（6 坡道，center z −722.5/−721，corners −723.97→−720.97/−717.97，属站台北沿**站台边台阶/斜坡格**，其中 4 个 attr=8192）。
- 15 平地中心全部在环带内（无例外）；`hi.z+1` fudge 不增不减任何区。
- 0x8000 ⊂ 0x40（21 区全在 171 区内）；`room_hit_by_rescue=[]`（area12/3799/3798/3800/3797/3757/889/3808 均不中 0x8000）；room area12、3799、3798 ∈ 0x40 → `SurvivorsInFinaleScan`（要求 `SPAWN_FINALE`）+ `FindGoalArea` 的 `trigger_finale` 分支（要求最近 NAV 区 0x40 = area12）都满足。
- 房间 area12：center `(4562.5,3137.5,-747.97)`，325×325 平地；唯一外向邻居 `3799`。
- 0x8000 的 4 个站位有向跳数：38=11、454=12、49=15、452=15；15 平地有向跳数 11–16（无向 BFS 为 11–14）。全图 1773 区中 1714 区有向可达（起点屋区域）。

## 3. 关键纠错 A：`GetRescueVehicleArea()` 静态必选坡道 3722（P0）

**模拟结果**（`r684_depth_check.py` / `r684_fixprobe.py`）：

| 口径 | 赢家 | 类型 | 中心 | depth |
|---|---|---|---|---:|
| 无向+边界最短父链（贴近源码） | **3722** | **坡道** | (4237.5, 2762.5, −722.5) | 4 |
| 仅出边+边界最短父链 | 3722 | 坡道 | 同上 | 4 |
| 无向+最长边界（≈R683 近似口径，复现其结论） | 3736 | 平地 | (4275, 2737.5, −724) | 4 |
| 只认 15 平地（白名单） | 452 | 平地 | (3950, 2762.5, −724) | 3 |

- 6 个坡道 depth 全 4；15 个平地最高 3（452、454、3736 等）。NAV 文件顺序中 3722 排在所有 depth=4 区最前（order 597；其余 depth=4 为 3720/3505/3706/3609/3493），按 `>` 规则必选它。
- depth 差异来自坡道格与 −677 层小条区（如 3694/3695 `(4112.5/4137.5, 2765.1, −677)`，25×10，属站台长椅/檐口顶格）存在连接：坡道到这些边界区的父链更长 1 跳。
- 后果参考源码：`SurvivorLegsMeetRescueVehicleArrival::OnStart` 从 `GetRescueVehicleArea()` 出发找**第一个非 rescue 邻区**当 loading area（`survivorlegsenterrescuevehicle.cpp:25-53`）并在距其中心 300u 内等待。3722 的非 rescue 邻区是 `4314`（中心 `4300,2800,-719.5`，AABB x 4250..4350 跨环带东界 4300）→ BOT 站位可能压线出环，与 R679 城市教训（rescue vehicle area 必须平地且在环带内）相违背；白名单方案下赢家 452 的邻区是 `4312`（中心 `4025,2800`，完全在环内）。

**修复提案（已验证）**：`attr_rescue_vehicle` 改为 `[3862.5, 2600, -760]–[4287.5, 2749, -722.5]`（只把 y 上沿 2838→**2749**，留 1u 防闭区间比较实现）：
- 严格相交口径：15 区 = 15 平地 + 0 坡道（id 同 flat 列表）；闭区间口径同样 15/15。
- y1=2750 在闭区间口径下会带入 4 个坡道（3493/3609/3706/3722）；y1=2762/2800 带 4 坡道。故取 **2749**。
- 该盒与 TruckCheck 环带、0x40 盒、room、站位（49/452/454/38 全在 15 平地内）无冲突。
- 工作树 `coord2map.mjs:8447` 现为 `rescueAttr: [..., _ringY1, ...]`（2838），**需主代理改**；同时把注释“21 区 = 15 平地+6 坡道”改为“15 平地”、R683 R4 从“待实机”升级为“静态已复现”。

## 4. 关键纠偏 B：“25u 门洞”与真实几何

VMF 世界刷实测（`metro_c3.vmf`，`r684_verify.json:door_solids`）：

| 构件 | bbox | 尺寸/含义 |
|---|---|---|
| 南墙西段 | `[4358.77,2937.06,-772]–[4530.77,2953.06,-580]` | 墙厚 16；到门西边 |
| 南墙东段 | `[4586.77,2937.06,-772]–[4758.77,2953.06,-580]` | 门洞净宽 = 4586.77−4530.77 = **56.0u** |
| 门外下行台阶 | `[4530.77,2905.06,-770]–[4586.77,2937.06,-758]` | 56 宽×32 深，顶 −758（室内 −748 →10u 落；再 −768 室壳底 10u） |
| 门外台阶（轨道侧） | `[4518.8,2693.6,-768]–[4598.8,2729.6,-735]`、`[4518.8,2729.6,-768]–[4598.8,2765.6,-746]`、`[4518.8,2765.6,-768]–[4598.8,2801.6,-757]`、`[4518.8,2801.6,-784]–[4598.8,2837.6,-768]` | **80u 宽** 的 4 级台阶：−724→−735→−746→−757→−768，踢面均 **11u**、踏面 36u（≤18u 步高） |

- 玩家碰撞直径 32u 对应的是 **56u 净宽**（每侧余 12u），与 R526 取 56 的裁定一致；NAV 的 `3799(25×25)`、`3798(25×50)`、`3829(25×50)`、`3793(25×25)` 是 nav 在门/台阶处的细分格（≈ `25` 是网格粒度），**不是物理门洞宽度**。
- 最短链（有向，12→…→38 共 11 跳）：`12(325×325,-748) → 3799(25×25,-748) → 3798(25×50,-768..-748) → 456(50×75,-768) → 3805(50×25,-768..-757) → 3804(50×25,-757) → 3829(25×50,-757..-735) → 3830(50×25,-735) → 3831 → 10(350×350) → 197 → 38`。4 站位：38=11、454=12、49=15、452=15。
- 这段楼梯/门廊的 NAV 区（3798/3805/3829/3793）都在 x≥4512（环带 x max 4300 之外），**不会被 0x8000 误收**；终点屋门外台阶也没进 0x8000（x>4300）。
- 仍建议实机观察 3 BOT 沿 25u 细格链的通过时间（源码未发现 bot 半径过滤，仅 WARN）；若卡住再另立项，**不要在本轮改几何**。

## 5. 关键纠偏 C：0x40 刷怪可见性

- `m_finaleSpawnSet` 生成：`FOR_EACH_VEC(TheNavAreas)` 取 `HasSpawnAttributes(SPAWN_FINALE) && !HasSpawnAttributes(SPAWN_RESCUE_VEHICLE|SPAWN_RESCUE_CLOSET)`（`zombiemanager.cpp:1040-1044`）。metro 0x40 选中 171 区，含 3 个 0x10000？——**否**：当前 NAV 的 3 个 `0x10000` 区（3846/3769/3834）在 z=−677 的 25×10 条带，**不在** `[-772,-700]` 盒内。因此候选 = 171 − rescue 区数：现设计 171−21=**150**；修 K1 后 171−15=**156**。city_c3 对照：`spawn_attr` 64×234 + 32832(0x8040)×9 → 候选 234。metro 约为城市 64–67%。
- 171 区基属性分布 `{0:110, 4096:3, 8192:12, 536870912:46}`，无 `NAV_MESH_CROUCH(0x1)/JUMP(0x2)`，不会在 `3472` 行被跳；也无 `0x2000 NO_MOBS / 0x800 CHECKPOINT / 0x80 PLAYER_START`（metro 当前 NAV 只有起点屋 14 区 0x2880 + 3 区 0x10000）。
- 运行时还会过滤：`IsBlocked(TEAM_ZOMBIE)`、`IsBehindZombieBorder`、`IsCompletelyVisibleToSurvivorTeam() && !IsLocationFoggedToSurvivors()`（`3585-3593`）。**静态不可证**：大厅是室内开阔空间，幸存者站站台时可能临时滤掉大量区。评估：站台有车厢（y2837.6..2956.8）、南北墙、柱子、轨床下沉 44u、南隧道（含 hall 外 2 区）等遮挡候选，150/156 区规模够；但必须实机确认首波/Tank，不拿 0x40 区数当充分证据。0x40 覆盖房间 area12+3799 是**必要**的（`SurvivorsInFinaleScan` 要 `SPAWN_FINALE`），不是缺陷。
- **`info_zombie_spawn` 与波次无关**：VMF 里 72 个全部无 `targetname`，全图没有任何 output 指向它们；类只有 `SpawnZombie/StartleZombie` 输入（`infozombiespawn.cpp`）。R683 “9/72 in region”不能用作 0x40 覆盖证据，建议删/改口径。

## 6. 生成器接线核查（对照 22:31 工作树快照）

已核对一致：
- `build_type_campaign.ps1:1247-1248`：`$Type -eq 'metro' -and $L.Next -eq '' -and -not $NoMetroOfficialFinale` → `--finale-rescue --finale-chance 0`；`--checkpoint-changelevel` 仍对全部 metro 关开启（`:1240-1241`）。
- `coord2map.mjs:8416-8450`：`_isMetroOfficial=!!opt.metro`（在 `isFinale` 块内）；锚点 `stats.metroTrainAnchors` 取 `metro_train_4_1`（metro.mjs:801 `metro_train_${hall+1}_${car+1}`，817-824 记录 origin/bbox）；环带 `[3850,2600,-760,4300,2838,-680]`、0x8000 盒 `[3862.5,2600,-760,4287.5,2838,-722.5]`、0x40 盒 `[3658.77,2237.06,-772,4798.77,4037.06,-700]`、4 站位 `(3925,2625)/(3950,2762.5)/(4200,2762.5)/(4212.5,2612.5)` 的 z=`_finFloorTop+24=-724`（写入 origin `-720`）、`_finZ0=-772`、`_finFloorTop=-748` 全部与复算一致。
- `trigger_finale` FinaleTrigger：`models/props/terror/hamradio.mdl`、origin `(4558.77,3137.06,-748)`、`StartDisabled=0`、`FinaleEscapeStarted→FinaleRelay.Trigger`（源码 `finaletrigger.cpp:121-127` 要求 model；`252-318` +USE 要全员在 0x40 区）。
- `logic_auto` 1s 刷 `attr_finale_room`；`FinaleRelay` 1s 发 `FinaleEscapeVehicleReadyForSurvivors` + `TruckCheck.Enable`，0s `Kill survivor_start_1..4`（VMF 实测存在 4 个带 `SurvivorName` 的命名点）；`TruckCheck`=环带、`StartDisabled=1, entireteam=2, allowincap=0, allowghost=0`，`OnEntireTeamStartTouch→FinaleTrigger.FinaleEscapeForceSurvivorPositions` 直连 + `FinaleBoardRelay.Trigger`；`FinaleBoardRelay` 只留 2.5s `FinaleEscapeFinished`/12.5s `RollStatsCrawl`；`env_outtro_stats` OuttroStats 在房间中心。
- 旧链：`if (!opt.finaleRescue)` 跳过 `finale_game_end/finale_endcmd/finale_end_trigger`；`_clNeedFlowTarget` 含 `!opt.finaleRescue` → 不生成 `nav_flow_target`。`FindGoalArea` 因此走 `trigger_finale` 分支（要求最近 NAV 区带 0x40=area12——**必须靠 nav_generate 把属性区烘进 NAV**，若只热补 VMF 不重烘，1s 的 `logic_auto` 晚于 flow 计算，goal 会找不到）。
- 点实体过滤 `coord2map.mjs:11824-11828`：metro 分支 `ez>=0 || _inMetroFoot(ex,ey,0)` 放行；4 站位 (3925..4212.5, 2612.5..2762.5) 与房间中心都在 hall4 足迹内，不会被删。
- 1 节车场景（c3 默认）下 `metro_train_4_1` origin=`(4076.46,2897.64,-722)`，bbox y_max=2956.8（=2897.64+59.2）不影响。
- 工作树 `_finaleAttrBox`/`_rescueAttrBox` 的 brushEntity 顺序：`attr_finale_room` 先、`attr_rescue_vehicle` 后，与 city R679 PASS 版一致。
- （补充）c3 的 `--checkpoint-changelevel` 会重新生成起点屋属性区（`attr_checkpoint_room` 0x880 + `attr_nomobs_room` 0x2000），这是 R681 静态补丁之前的来源；重建后需断言起点 14 区 0x2880 回来且无外溢。

**新发现接线风险（建议主代理本轮解决/断言）**：

| ID | 风险 | 证据 | 建议 |
|---|---|---|---|
| W1 | **`attr_rescue_vehicle` y1 仍 2838** → 引擎选坡道 3722（K1） | `coord2map.mjs:8447`（快照） | 改 `rescueAttr` y1 = `_ringY1 - 89`（=2749；或写死 `_ringY0 + 149`），注释同步 |
| W2 | `_isMetroOfficial = !!opt.metro` 未限“无下一关/末关” | `:8416` | 加 `&& !_hasNextMap`（或限 `_anchor.targetname === 'metro_train_4_1'` 且 halls==4）；目前 builder 对 c1/c2 有 nextMap 时 `:543-545` 会把 `finaleRescue=false`，默认路径安全，仅防直接 CLI 误用 |
| W3 | `metroTrainAnchors` 若 `--metro-train-cars≥2`，`find('metro_train_4_1')` 只取首节车（`_trainCenters=2` 时车 1 在 hx−270），环带只覆盖首节、忽略第二节 | metro.mjs:789-824；`coord2map.mjs:8420` | 断言 `stats.metroTrainCars===1`（c3 冻结 1 节）或按全部车并集推导；写入静态断言 |
| W4 | 4 站位 offset 硬编码（−151.46/−272.64 等）用锚点小数 0.46/0.64 去对齐绝对 25u 栅格，换种子/改站厅几何即失效 | `:8442` | 换种子/改几何后必须重新核 4 站位所在 NAV 区平地且 z=−724；或运行时用 NAV 查询最近平地中心（本轮可只加断言） |
| W5 | R683 §4 写 logic_auto 同时刷 `attr_finale_room`/`attr_rescue_vehicle`，工作树只刷前者 | `:8550-8552` | 与 city R679 实测 PASS 版一致，**保持现状**；仅当实机探到 0x8000 未生效再加第二条 `1.1s attr_rescue_vehicle.ApplyNavAttributes` |
| W6 | 若只热补 VMF 不重烘 NAV：0x40/0x8000 未进 NAV → `FindGoalArea` 找不到 goal（trigger_finale 分支要求 area12 已有 0x40）、`m_finaleSpawnSet` 空 | `terrornav.cpp:3409-3418` | 必须走“生成器输出 → 编译 → nav_generate”自然路径；若必须 post-patch，仅改 `.nav` 的 spawn_attr 位（R682 法）且 0x40 要在 nav load 前落盘 |

## 7. 落地后静态断言 + 实机探针判据（按本轮复核修订）

静态（NAV，`nav_generate` 后）：
- `0x8000` = **15** 区，且全部 flat z=−724；`0x8000 ∩ 0x40` = 15；`room area12/3799` 仅 0x40 无 0x8000。
- `0x40` = 171 区（101 平地）；`0x40` 中心 z ≤ −710（无 −677/−611）；`0x40` 内无 0x2000/0x800/0x80 spawn 位。
- 起点 `0x2880` = 14 区（或至少 ≥12 且无外溢）；`0x10000` = 3；`metro_c3` 其它属性位分布与 R681 只差 0x40/0x8000/起点区。
- `GetRescueVehicleArea` 期望 id = 452（若 nav 重烘 id 变，按“15 平地中 depth 最大”判，且必须 flat 且中心在环带内）。

静态（VMF）：
- `trigger_finale`=1（`FinaleTrigger`，hamradio，origin z=−748）；`env_outtro_stats`=1；`attr_finale_room`=1（`[…,-772]–[…,-700]`）；`attr_rescue_vehicle`=1（y1=2749 版）；`TruckCheck`=1（环带盒）；`info_survivor_position`=8（4 个带 `survivor_start_n/SurvivorName` + 4 个无名 `Order 1..4`，z=−720）；`logic_relay`=4（metro_keyrelay_alley/control + FinaleRelay + FinaleBoardRelay）；`metro_train_4_1`=1；`game_end`/`finale_end_trigger`/`finale_endcmd`/`nav_flow_target`/`TruckProp`=`0`；保留 `info_landmark`×3（`rescue_room`、`checkpoint_landmark`、`landmark_metro_c3`）与 2 个 `checkpoint_entrance`（`returndelay=-1`）。

实机探针：
- 探针打印 `GetRescueVehicleArea()` 的 id / 中心 / 是否 flat；`m_finaleSpawnSet` 计数（期望约 150→156 扣可见性后仍非空）。
- 真实键鼠走入终点屋 +USE（全员在 0x40 的 area12/3799）→ 4 波/2 Tank → `FinaleEscapeStarted` → 3 BOT 沿 25u NAV 链上门外台阶→站台→环带（观察蹭墙/卡时）→ 全员进环带触发 ForceSurvivorPositions 到 4 站位 → `FINALE_WON` → outtro。
- console 必读：无 `NAV ERRORS`/`negative flow`；`metro_gameplay.nut`/`urban_random.nut` 无脚本错（脚本不动 checkpoint 门）。

## 8. 与 R683 报告逐条差异表

| R683 原句 | 复核结果 | 处理 |
|---|---|---|
| §3.3 “收窄 attr 正好排除 2 个 25×25 平地（宽盒 17 平地/110,625 u²）” | 引擎严格相交下宽盒也是 15 平地/21 区（相切不算）；收窄仍有 12.5u 边距价值 | 改口径，保留收窄 |
| §3.3/§4 “0x8000 应为 21 区 = 15 平地 + 6 坡道；R4 待实机，异常再白名单” | 源码口径静态复现必选坡道 3722（6 坡道 depth4 > 15 平地 depth3） | **K1：y1 改 2749，静态恰 15 平地；断言改 15 区** |
| §4 断言 “0x8000 = 21 区（15 平地+6 坡道）”与 “0x8000≥15 平地”混用 | 统一为 15 区全平地 | 断言表按 §7 |
| §3.4 “候选区 info_zombie_spawn 9/72” | info_zombie_spawn 无名无输出，与 Director 波次无关 | 删该证据；用 `0x40 − rescue = 150/156 候选` + 实机 |
| §5 R5 “门外 25×25u 门洞（玩家直径约 32u，单帧擦边）” | 物理门洞 56u/台阶 80u/级差 11u；25u 是 NAV 细分格 | 降级为 BOT 细格链风险，不改几何 |
| §4 item2 “logic_auto … `attr_finale_room`/`attr_rescue_vehicle` ApplyNavAttributes” | 工作树只刷 attr_finale_room（同 city PASS 版） | 保持，不视为缺口（见 W5） |
| §4 item1 “只在 isRescue && opt.metro && !opt.island 生效；c1/c2 已有下一关逻辑不受影响” | 代码用 `_isMetroOfficial=!!opt.metro`（在 isFinale 块内），默认路径安全但直接 CLI 误用未防 | 见 W2/W3 |
| §4 item5 “生成器输出带属性区 brush → 完整编译 → nav_generate” | 一致；补充：必须重烘 NAV，否则 `FindGoalArea` trigger_finale 分支要求 area12 已带 0x40 | 见 W6 |

## 9. 证据文件

- 本目录：`r684_verify.py`（独立复算）、`r684_verify.json`（盒命中/路径/门刷/Zombie spawn/VMF 实体全量）、`r684_depth_check.py`（救援区深度赢家）、`r684_fixprobe.py`（y1 候选盒 + 多口径深度对比）。
- 核对的输入：`_r681_work\out_r681\metro\metro_c3.{vmf,nav}`、`_r682_work\out_r682\city\city_c3.nav`、`repo\tool\nav_parser.py`、`repo\tool\coord2map.mjs`（22:30:12 快照）、`repo\tool\lib\metro.mjs`、`repo\tool\build_type_campaign.ps1`、`repo\tool\lib\level-spec.mjs`（doorWidth=56）、源码 `game\shared\terror\finaletrigger.cpp`、`game\server\terror\{terrornav.cpp,zombiemanager.cpp,terrorfunctorutils.h}`、`game\server\terror\survivorbot\survivorlegs\survivorlegsenterrescuevehicle.cpp`、`game\server\terror\terrornav.cpp:4809-4863`、`terrornavfile.cpp:394-417`、`game\server\nav_pathfind.h:590-670`。
- 对照报告：`reports\r683_study_metro_c3_finale.md`、`reports\r681_metro_checkpoint_realwalk.md`、`reports\r679_finale_chain_completion.md`。

## 10. 信心指数与未验证项

- 引擎口径复算（盒命中 15/171、K4）：**9/10**（源码逐行照抄；唯一残留是 `Extent::IsOverlapping` 是否严格比较——源码树缺 `extent.*`，故给出 2749 留 1u 的两口径通吃方案）。
- `GetRescueVehicleArea` 选坡道 3722（K1）：**8/10**（源码父链规则确定；模拟用“跳数父链”近似 Dijkstra 边权，三种连通口径都指向坡道；深度差距 4 vs 3 稳定；最终以实机探针 id 为准）。
- 门洞几何（K2）：**9.5/10**（VMF 世界刷 bbox 直接量得 56u/80u/11u，与 doorWidth=56 常量吻合）。
- 0x40 候选区数 150/156 与 info_zombie_spawn 无关（K3）：**9/10**（`m_finaleSpawnSet` 构造成本直接来自源码；可见性过滤后的实际集合静态不可证）。
- 生成器接线风险（K5/W1–W6）：**8/10**（基于 22:31 未提交工作树快照；主代理可能已继续修改）。
- 本轮未做（明确不宣称）：未编译/未 nav_generate/未进游戏；未验证室内可见性过滤后的 `m_finaleSpawnSet` 实际非空；未验证 3 BOT 走 25u 细格链耗时；未验证 nav 重烘后起点 0x2880=14 与 4 站位是否仍落平地（W4）。
- **综合信心指数：8.3/10**（≥7，可作为 R684 实施依据；P0 建议 W1 请在构建前落实再编译）。
