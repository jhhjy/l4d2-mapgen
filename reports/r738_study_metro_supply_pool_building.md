# R738 学习记录：metro 补给池/平衡改造规格（子线 A）＋ 现代建筑结构 Hammer 落地要点（子线 B）

- 时间：2027-01-01（UTC+8）｜类型：只读学习线（未启动游戏、未编译、未跑 git、未触碰 `D:\L4D2_Work\repo` 与 `D:\L4D2_Work\autopilot`；全部产出只写 `D:\L4D2_Work\_r738_study\`）
- 承接：R737 测出 metro 三关 `weapon_item_spawn / weapon_spawn / weapon_melee_spawn / upgrade_spawn` 全为 0（官方 32 图分别 32/32/32/26 图有），对应 2026-12-27 用户批评「武器/物资分布布置没到位、现代建筑结构学习不够」
- 两条子线：**A 补给池与平衡**（字段语义 / 32 图实测 / 随机池与节奏 / metro 改造规格）；**B 现代建筑结构**（真实地铁站与城市街区尺度 / 层高 / 柱网 / 材质 / 标识 → Hammer 要点）
- 来源编号：`S01–S19` = 子线 A；`T01–T50` = 子线 B；`M01–M09` = 主控一手/基线。合并见同目录 `sources.json`（78 条：35 条带 URL、43 条带本机 locator，无缺号）。
- 证据等级（统一口径，5 最高）：`5`=本机实测/本机官方源码；`4`=官方规范原文或官方文档；`3`=官方导则/论文/往轮学习产物；`2`=社区二手；`1`=推论。**注意：子线 A 的 `sources.json` 原本采用 1=最高…5=最低的倒序，主控合并时已换算成 5=最高，原值保留在 `level_native` 字段**（详见 `sources.json`）。
- 标签：**【事实·官方源码】/【事实·官方实测】/【事实·规范】/【事实·社区】/【推论】/【建议】**；【建议】均为学习线建议，最终由主代理裁定。
- 单位：**1 Hammer u = 2.54 cm；1 m = 39.37 u**。玩家参考：碰撞盒 32×72u、视点 64u、跳高 45u、`sv_stepsize` 18u（通用 24u）、常见走廊 128~256u。

---

## 0. 摘要（先看这 18 条）

1. 【事实·官方源码】`weapon_spawn` 是「可配置主/副武器候选点」：`weapon_selection` 三类前缀（`any_*` / `tierN_*` / 具体武器 classname），`count` 是**可领取次数**不是同时刷出数（FGD 默认 5；治疗/复活/升级包类源码强制 1）；`spawnflags` 位：`1` 起始约束、`2` MustExist（导演不得删改）、`4` 吸收附近掉落武器、`8` 无限取用；`spawn_without_director=1` 才开局直刷、不进导演候选池。S01–S03、S06。
2. 【事实·官方源码】`weapon_item_spawn`（`CMultiSpawner`）从勾选的 `itemN` 里**随机派生一件**后自身移除。有效位：`item1` 弹药堆 / `item2` 急救包 / `item3` 燃烧瓶 / `item4` 止痛药 / `item5` Pipe 炸弹 / `item6` 氧气瓶(model) / `item7` 丙烷罐(model) / `item8` 汽油桶(**model** `models/props_junk/gascan001a.mdl`→`prop_physics`) / `item11` 肾上腺素 / `item12` 除颤器 / `item13` 胆汁瓶 / `item16` 电锯 / `item17` 榴弹发射器 / `item18` M60；**`item9/10/14/15` 源码为 NULL 占位，勾了也不派生**；要它出近战须另填 `melee_weapon`。S01(1572–1631、1700–1786)。
   - **主控纠错**：子线 A 原笔记把 `item8` 记成 `weapon_gascan_spawn`，源码实为 `models/props_junk/gascan001a.mdl` 走 `prop_physics` 分支（itemweaponspawn.cpp:1582、1726–1756 已核）。本报告以源码为准。
3. 【事实·官方源码】`weapon_melee_spawn.melee_weapon`：`any`/`Any` 不区分大小写，逗号分隔子集合法（如 `fireaxe,machete,frying_pan`），留空不刷；`count` 默认 1。`upgrade_spawn` 从 `laser_sight/upgradepack_incendiary/upgradepack_explosive` 三个开关里三选一随机派生，`targetname` 可给脚本批量管控（官方用 `survival_items`）。S01、S10、S15。
4. 【事实·官方源码】导演侧密度：**不存在 `director_weapon_density` / `director_item_density` 这两个 cvar**（主控 grep 复核：全仓无此名）；密度来自 `mapinfo.cpp` 的品类 cvar（pistol 4，其余 6.48，单位「Items per 100 yards square」；`director_configurable_weapon_spawn_density = -1.0` 即全刷）与 `info_map_parameters` 各 `*Density` KV 覆写；聚类 `director_weapon_cluster_range=100`、`director_item_cluster_range=50`、终局物品簇 `director_finale_item_cluster_count=3`。S04、S03。
5. 【事实·官方实测】官方 c6–c13 32 图：`weapon_spawn` 471（32/32 图，中位 10）、`weapon_item_spawn` **2139**（32/32，中位 50，max 288——是导演候选池，不是局内物资数）、`weapon_melee_spawn` 508（32/32，中位 13）、`upgrade_spawn` 268（26/32，中位 7）、`weapon_ammo_spawn` 123（32/32，中位 4）、`weapon_first_aid_kit_spawn` 298（31/32，中位 8）、`weapon_pain_pills_spawn` 134（13/32，中位 0）、`weapon_adrenaline_spawn` 75（9/32）、`weapon_molotov_spawn` 285（18/32）、`weapon_pipe_bomb_spawn` 273（18/32）、`weapon_vomitjar_spawn` 41（8/32）、`weapon_defibrillator_spawn` 7（4/32）、`prop_health_cabinet` 15（13/32）。主控独立复核一致（M06/S15）。
6. 【事实·官方实测口径提醒】R737 的 `scan_bsp_entities.mjs` 有 `STORE_ALL_KV_LIMIT = 80`（每类只存前 80 条 KV），`weapon_item_spawn` 的 11 张图（含 c8m2/c8m3/c8m4/c11m4 等）被截断——**数量必须用 `class_counts`**；本轮 A 已直读 BSP 重扫（`tools/supply_rescan.mjs`）拿到 32 图全量，itemN 分布以重扫为准。M03/S15。
7. 【事实·官方实测】官方 `weapon_spawn` 的 `spawn_without_director=1` 只有 61/471（≈13%），`spawnflags=2`(MustExist) 62 个、`3`(1+2) 66 个、`4` 65 个；`weapon_selection` 前四：tier2_any 209、any_rifle 82、tier2_shotgun 38、any_pistol 35；`count` 绝大多数是 5（414/471）。S15。
8. 【事实·官方实测】官方补给节奏：安全室只给 T1 + 手枪、T2 留后段；终局/大型守点必须留弹药堆当 home base；中段别到处撒弹药堆（玩家会认准一把枪不换）；除颤稀缺（每关≤1）；安全室必出包。S11、S14、S18。
9. 【事实·官方实测】metro 现状（r721，三关一致）：固定武器 7 把（pistol/smg/pumpshotgun/autoshotgun/rifle/rifle_desert/hunting_rifle），其中 **4 把是 T2 且 c1 开局即给**；弹药 6/6/7、急救包 4/4/5、止痛药 2/2/2、肾上腺素 1/1/1、Pipe 2/2/3、燃烧瓶 1/1/1、医疗柜 1/1/1；**随机池 4 类、近战、升级点、除颤、胆汁全 0**；实体总数 494/493/525（官方中位 1055、p25 733、min 367 — 主控复算）。M02/M07/S15/S16。
10. 【建议·A】metro 点名数量区间（c1<c2<c3，放置点不是局内必出数）：`weapon_spawn` 3/4/5（另加安全屋保底 2 点）；`weapon_item_spawn` 6/8/10；`weapon_melee_spawn` 3/4/5；`upgrade_spawn` 1/2/3；`weapon_ammo_spawn` 4/4/6；`weapon_first_aid_kit_spawn` 3/3/4；`weapon_pain_pills_spawn` 2/2/2；`weapon_adrenaline_spawn` 1/1/1；`weapon_defibrillator_spawn` 0/1/1；`weapon_pipe_bomb_spawn` 2/2/3；`weapon_molotov_spawn` 1/1/2；`weapon_vomitjar_spawn` 0/1/1；`prop_health_cabinet` 1/1/1（依据官方小图档 + p25/中位/p75，按 metro 体量≈官方一半下取）。§5.1。
11. 【建议·A】随机化策略：常规候选一律 `spawn_without_director=0` + `spawnflags=0` 交导演按密度挑；**只有安全屋保底枪/包、中途 checkpoint、终局固定弹药堆**打 MustExist(2)；`weapon_pistol`（直生）→ `weapon_pistol_spawn`(flags=2)；`weapon_smg` → `weapon_spawn tier1_any`(flags=2) 作安全屋 T1 保底；`weapon_pumpshotgun` → T1 候选；`autoshotgun/rifle/rifle_desert/hunting_rifle` 4 把 T2 全转候选（c1 不放 T2、c2 后段起、c3 放开）。§5.4/§5.5。
12. 【建议·A】旧门禁必须同步改：`generic_item=0`、`all_spawners_must_exist`、`firearms=7`、`tier2=4`、`total=23`、`cluster_512<=6` 作废/替换；`ammo=6`→4/4/6、`first_aid=4`→3/3/4、`throwables=3`→3/4/5~6；`spawn_600<=0.25` 保留为软参考（官方实测中位 0.089、p75 0.22）。§5.6。
13. 【事实·规范】真实地铁站硬数（可回查条文）：岛式站台总宽 ≥8.0m(315u)、乘降区 ≥2.5m(98u)；通道 ≥2.4m(95u)；站厅公共区净高 3.0~3.2m(118~126u)、站台 ≥3.0m、设备区 2.6m；站台面距轨顶 B 型 1050±5mm(41.3u)、**与车厢地板间隙 ≤50mm（不是对轨顶）**；站台门全高 ≥2.0m/半高 ≥1.2~1.5m、端门 1.10m；扶梯梯级宽 1.0m(39u)、倾角 30°、平台 ≥1.6m(63u)；无障碍电梯轿厢 1.40×1.10m(55×43u)、门 ≥0.90m(35u)、候梯厅 ≥1.50m(59u)；设备房走道 1.2/1.5m(47/59u)、普通门 1000×2100mm、机房门 1500×2300mm。T01–T14、T42–T44。
14. 【事实·规范】现代公共建筑与街区：商业裙房柱网 8.4/9.0/9×11m，首层净高 3.8~4.2m、标准层净高 3.6~3.8m；车库车位 2.4×5.3m、车道单向 4.0/双向 6.0m；城市支路红线 14~20m、人行道 ≥2.5m、机动车道 ≥3.25m；枢纽大跨柱网 (20~23)×24m 只作地面枢纽关；墙面搪瓷钢板 990×2100mm、广告灯箱 3150×1650mm、消火栓 800×1200mm。T17–T28、T48。
15. 【事实·规范】吊顶（格栅/条板）：U 形挂片 25~30mm 宽、60~100mm 高、间距 125~150mm（其他：小挂板 55×40 间距 45mm；铝方通 30×160/30×100/40×100mm）；龙骨中龙骨间距 <1200mm、吊点 900~1200mm、吊筋 Φ10；嵌入灯具宽 150/200mm；吊顶净空 ≥3.0m。T17、T18、T19。
16. 【事实·规范】标识导向：导向牌版面高 300mm(12u)、长为 300 整倍数且 ≤2.4m(95u)、吊挂下缘 ≥2.3m(91u)；字高按视距 10m 中文 40mm / 20m 80mm / 30m 120mm，英文为中文 1/2；出口编号 A/B/C/D、消防疏散绿底白字（门上部下缘 ≥2.0m，侧向中心 1.3~1.5m，通道间距 ≤20m）；盲道宽 250~500mm、提示盲道距踏步 250~300mm、坡道 1:12 宽 ≥1.2m。T07、T08、T29–T39。
17. 【建议·B】metro 现状对照（R730 实测）：站厅净高 256u=6.50m（规范 3.0~3.2m → 偏大）、柱距 460u=11.68m、柱径 55.4u=1.41m、单侧月台深 491/535u=12.48~13.60m（规范岛式总宽 ≥8m/地方一般 ≥12m → 偏大）、站台面 44u=1.118m（达标）、踏步 11u/36u（规范踢面 ~5u、踏面 ~13u → 踢面偏高踏面过深）、自动扶梯 0 部、站台门 0、票亭 0、线路色带 0、设备房群未建模。§6.5。
18. 【建议·B】metro 结构落地 P0（施工规格）：站台门一排（半高 47~59u / 全高 79u、端门 43u）；自动扶梯 1 部（梯级 39u、倾角 30°、上下平台 ≥63u）；票亭/客服 1 组（补票通道 ≥47u）；吊顶下皮收至 120~140u 净高、补格栅条板（间距 5~6u）+ 龙骨模数 ≤47u；楼梯踏步改 13u 踏面 / 5u 踢面。P1：柱距 460→330~355u、柱径 55.4→24~31u（参照商业柱网，待主控裁定）、月台宽收到 280~320u、电梯轿厢 55×43×72u / 门 35u（保持 b3 -708 / b2 -528 / b1 -348 与现有输出链不变，主控已核）、设备房群 7~8 间；P2：标识牌体几何、出口编号与消防标志、盲道/坡道、墙面分缝与灯箱。§6.6。

---

## 1. 子线 A：补给生成器字段语义【事实·官方源码】

> 源码主文件：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\itemweaponspawn.cpp`（S01）、`game\server\items.h:40-43`（S02）、`director_itemmanager.cpp`（S03）、`mapinfo.cpp`（S04）；FGD `l4d2.fgd`（S05）。子线 A 的逐行引用见 `sub_supply\sources.json`（S01–S19）。

### 1.1 `weapon_spawn`（`CWeaponSpawnConfigurable`）

| KV | 语义 / 取值 | 位置 |
|---|---|---|
| `weapon_selection` | ① `any_pistol` / `any_primary` / `any_smg` / `any_rifle` / `any_sniper_rifle`；② `tier1_any` / `tier2_any` / `tier1_shotgun` / `tier2_shotgun`；③ 具体武器 classname（weapon_rifle / weapon_pistol_magnum / weapon_smg_silenced / weapon_shotgun_chrome / weapon_shotgun_spas / weapon_rifle_ak47 / weapon_rifle_desert / weapon_sniper_military / weapon_smg_mp5 / weapon_rifle_sg552 / weapon_sniper_awp / weapon_sniper_scout…）；裸 `any`=任意主/副武器；空串→自删 | S01 645-704；S08 |
| `count` | 该堆还能被领取的次数（领一次递减，0 消失）；默认 5；治疗/复活/升级包类强制 1 | S01 114-117、439-457、578 |
| `spawnflags` | `1` 起始约束（FGD 名 Enable Physics，命名口径与位号在源码/FGD 有出入，位号以源码为准）；`2` Must Exist（导演人口系统不得删改）；`4` 吸收附近掉落的任意武器；`8` 无限取用；FGD 另列 `16` 不下落地面、`131072` 不聚类 | S02 items.h:40-43；S05；S08 |
| `spawn_without_director` | 1=不进导演候选池、开局直刷、绕过邻近检查；0=进导演池由密度/聚类裁决 | S01 609-627、953；S03 443-452 |
| `solid` | 官方 32 图实测全部 `6`（VPhysics） | S06；S15 |
| 其他 | `no_cs_weapons`（32 图未观测）、`targetname`、`skin/body/…`（模型字段） | S08/S15 |

实测分布（32 图 471 个）S15：`weapon_selection` tier2_any 209 / any_rifle 82 / tier2_shotgun 38 / any_pistol 35 / any_sniper_rifle 30 / any_smg 25 / tier1_shotgun 25 / any_primary 18 / tier1_any 3 / 具体武器名 6；`count` 5=414、1=37、4=20；`spawnflags` 0=219、2=62、3=66、4=65、1=5、6=3、缺省=39、65536=12（全在 c9m1_alleys，**高位语义未证实，生成器不要自设 0x10000/0x20000**）；`spawn_without_director` 1=61。

### 1.2 `weapon_item_spawn`（`CMultiSpawner`）

- 点实体本身不持物：运行时从 `m_ValidChoices` 随机取一个，`CreateEntityByName` 派生后自身移除；勾选值为 `models/…` 时派生 `prop_physics`（item6/7/8）；`melee_weapon` 非空时把 `weapon_melee_spawn` 加入候选并回填近战类型；派生 `CWeaponSpawn` 时把 flags 的 MustExist(2)/约束(1)/无限(8) 传下去并强制 `SetItemCount(1)`。S01 1700-1786。
- 校验：`if (!pszItemNames[nItemNumber]) return true;`（NULL 直接跳过）——**item9/10/14/15 勾了无效**。S01 1621-1623。

| 键 | 派生 | 物品 | 官方勾选次数（2139 点，全量重扫） |
|---|---|---|---:|
| item1 | weapon_ammo_spawn | 弹药堆 | 22 |
| item2 | weapon_first_aid_kit_spawn | 急救包 | 7 |
| item3 | weapon_molotov_spawn | 燃烧瓶 | 1701 |
| item4 | weapon_pain_pills_spawn | 止痛药 | 1375 |
| item5 | weapon_pipe_bomb_spawn | Pipe 炸弹 | 1713 |
| item6 | prop_physics `oxygentank01.mdl` | 氧气瓶 | 6 |
| item7 | prop_physics `propanecanister001a.mdl` | 丙烷罐 | 25 |
| item8 | prop_physics `gascan001a.mdl` | 汽油桶 | 58 |
| item9 / item10 / item14 / item15 | NULL（废弃） | — | 53 / 53 / 56 / 56（无效） |
| item11 | weapon_adrenaline_spawn | 肾上腺素 | 1373 |
| item12 | weapon_defibrillator_spawn | 除颤器 | 568 |
| item13 | weapon_vomitjar_spawn | 胆汁瓶 | 1021 |
| item16 | weapon_chainsaw_spawn | 电锯 | 18 |
| item17 | weapon_grenade_launcher_spawn | 榴弹发射器 | 13 |
| item18 | weapon_rifle_m60_spawn | M60 | 14 |

- `spawnflags`：`1` Enable Physics、`2` Spawned Item Must Exist、`8` Infinite Items（无 4/16）；实测 0=1288、1=36、2=4、3=41、缺省=770。S05/S09/S15。

### 1.3 `weapon_melee_spawn` / `upgrade_spawn` / 固定单件 / 医疗柜

- **近战**：`melee_weapon` = `any`/`Any`（307 + 122）+ 具体名（fireaxe 18、crowbar 16、katana 15、frying_pan 13、`fireaxe,machete,frying_pan` 10、machete 2、cricket_bat 1、electric_guitar 1、`b_brokenbottle` 3〔未证实前缀〕）；`count` 1=503、4=2、5=3；flags 0=214、1=4、2=78、3=42、缺省=170。S01 1063-1111、S15。
- **升级件**：268 点（26/32 图）：三开 265、仅激光 2、燃烧+高爆 1；spawnflags 0=146、1=11、2=2、3=3、缺省=106；固定单件 `weapon_upgradepack_incendiary_spawn` / `_explosive_spawn` 各仅 2 图各 1 个（主控复核 2/2，S15）。→ 常规流程应走 `upgrade_spawn`，不单独摆固定升级包。
- **固定单件点**（继承 `CWeaponSpawn`，flags 语义同 1.1）：`weapon_pistol_spawn` 171/29 图、`weapon_pistol_magnum_spawn` 167/31、`weapon_pumpshotgun_spawn` 8/7、`weapon_shotgun_spas_spawn` 12/9、`weapon_rifle_ak47_spawn` 17/13、`weapon_rifle_desert_spawn` 19/12、`weapon_chainsaw_spawn` 73/21、`weapon_grenade_launcher_spawn` 49/16、`weapon_rifle_m60_spawn` 40/12、`weapon_scavenge_item_spawn` 220/11（主控复核一致，M06/S15）。
- **弹药堆**：玩家主武器是榴弹/M60 时直接拒绝补弹（发 `ammo_pile_weapon_cant_use_ammo` 事件）。S01 1350-1359。
- **`prop_health_cabinet`**：`HealthCount` 1–4，`round_start_post_nav` 时按是否靠近 checkpoint/终局派生药或急救包，子点 MUST_EXIST + count=1；社区口径同屏最多 3 包（S18 标社区）。官方 15 个 / 13 图。S07、S15。

### 1.4 导演密度 / 聚类 / 难度（澄清）

- 【事实·源码】cvar：`director_pistol_density=4`；`director_pain_pill/molotov/ammo/pipe_bomb/gas_can/oxygen_tank/propane_tank/melee_weapon/adrenaline/defibrillator/vomitjar/upgradepack/super_weapon_density=6.48`（单位「Items per 100 yards square」）；`director_configurable_weapon_spawn_density=-1.0`、`director_magnum_spawn_density=-1.0`（-1=全刷）；`director_weapon_cluster_range=100`、`director_item_cluster_range=50`、`director_finale_item_cluster_count=3`。S03 28-29、S04 19-34。
- 【事实·源码】`info_map_parameters` KV（逐图可覆写）：PainPillDensity / MolotovDensity / AmmoDensity / PipeBombDensity / PistolDensity / GasCanDensity / PropaneTankDensity / OxygenTankDensity / MeleeWeaponDensity / AdrenalineDensity / DefibrillatorDensity / VomitJarDensity / UpgradepackDensity / ChainsawDensity / ConfigurableWeaponDensity / ConfigurableWeaponClusterRange / MagnumDensity / ItemClusterRange / FinaleItemClusterCount；官方逐图实测值见 `data\sub_supply\official_map_parameters.json`（多数图 ConfigurableWeaponDensity=-1、ItemClusterRange 5–50、FinaleItemClusterCount 多 3）。S04 185-279、S15。
- 【事实·源码】密度只作用于 `weapon_spawn` / `weapon_item_spawn` / 导演候选；固定单件点不受密度裁剪。MustExist 点与 checkpoint/出生点 nav 区域内物品**不进导演候选池、不被删改**。S03 936-947、S12。
- 【事实·源码】本源码内难度（Easy~Expert）**不直接 gate 补给点数量**；`AllowWeaponSpawn` 属挑战/脚本模式钩子。难度对补给的间接影响（急救柜出包/出药）未见源码点名 → 标【社区】。S03、S18。

---

## 2. 官方 32 图实测统计（子线 A 全量重扫 + 主控复核）

> 数据：`data\sub_supply\official_summary.json / official_by_map.json / official_field_distribution.json / official_map_parameters.json`；主控独立复核：`data\main_supply_class_counts.json`（M06）。官方实体总数：中位 **1055**、p25 733、min 367、max 2352（主控复算；子线 A 重扫口径给中位 970，差异应为扫描器统计口径，引用数量统计用 `class_counts` 口径）。

| 类 | 32 图合计 | min | p25 | 中位 | p75 | max | 有图数 |
|---|---:|---:|---:|---:|---:|---:|---:|
| weapon_spawn | 471 | 2 | 5 | 10 | 17.25 | 76 | 32 |
| weapon_item_spawn | 2139 | 5 | 37.75 | 50 | 88.25 | 288 | 32 |
| weapon_melee_spawn | 508 | 5 | 10 | 13 | 22.5 | 35 | 32 |
| upgrade_spawn | 268 | 0 | 1 | 7 | 12.25 | 33 | 26 |
| weapon_ammo_spawn | 123 | 1 | 3 | 4 | 5 | 8 | 32 |
| weapon_first_aid_kit_spawn | 298 | 0 | 8 | 8 | 12 | 18 | 31 |
| weapon_pain_pills_spawn | 134 | 0 | 0 | 0 | 6 | 28 | 13 |
| weapon_adrenaline_spawn | 75 | 0 | 0 | 0 | 1.25 | 25 | 9 |
| weapon_defibrillator_spawn | 7 | 0 | 0 | 0 | 0 | 4 | 4 |
| weapon_pipe_bomb_spawn | 273 | 0 | 0 | 1.5 | 11 | 36 | 18 |
| weapon_molotov_spawn | 285 | 0 | 0 | 2.5 | 11 | 41 | 18 |
| weapon_vomitjar_spawn | 41 | 0 | 0 | 0 | 0.25 | 24 | 8 |
| prop_health_cabinet | 15 | 0 | 0 | 0 | 1 | 2 | 13 |

- 分组（按图汇总）S15：武器候选点（weapon_spawn+固定枪点）1117，中位 29（p25 16.75 / p75 46.5）；医疗合计（包+药+肾上腺素+除颤）514，中位 10.5；投掷（Pipe+燃烧+胆汁）599，中位 6.5。
- 小图档（实体 367–660，最接近 metro 体量）：武器候选 7–17、近战 5–10、弹药 1–3、医疗 4–13、投掷 0–16、混合池 5–45、升级点 0–7。S15。
- 空间：出生 600u 内补给占比中位 0.089（p25 0.048 / p75 0.22）——与 R734 的 0.072 同档；火力点最近邻中位 258.5u（R734 口径）；本轮全体补给点最近邻 31.2u（口径不同，不可混用）。S13/S15。
- **密度口径**：BSP 实体 lump 内没有 nav 面积 → 本轮不做「每 100 平方码」面积密度，用「补给实体/实体总数」（中位 0.141）+ 逐类分位代替。S15。

---

## 3. 平衡经验（官方 + 社区）【事实·社区/官方源码】

1. **节奏**：安全室只放 T1 主武器 + 手枪，T2 留到后段；近战穿插；升级件中段后出现；终局/大型守点必留弹药堆作 home base。S11、S14、S18。
2. **Must Exist 保底**：安全屋枪/包、中途 checkpoint、终局弹药堆打 `2`；其余候选交导演按密度挑。S03 936-939。
3. **count=5 语义**：够 4 人各领一次还有余量；单物品点强制 1。S01 114-117、578。
4. **混合池不刷主武器分级**：主武器分级走 `weapon_spawn`；T3（榴弹/电锯/M60）只以 item16/17/18 或固定点少量出现，且弹药堆不可补（chiansaw 油不可补）。S01 1611-1626、S09。
5. **中段别撒太多弹药堆**（会让玩家认准一把枪不换），但 finale 必须有。S14（Matt Boone 解说）。
6. **安全室必有医疗**；社区差评集中在「第二章安全室无包/无枪/无弹、终局缺投掷与药」。S14。
7. **除颤稀缺**：通常每关最多 1 个，队伍濒危时导演附近补；bot 不会主动用。S18。
8. **社区没有 Valve 官方每关绝对数量表**，官方口径是密度 + 状态自适应；「不多不少」是共识。S14/S19。
9. **终局守点安全区内不随机刷主武器**；守点附近只放弹药堆/投掷/升级储备（终局用 `FinaleItemClusterCount` 控制物品簇）。S12、S14。
10. **导演刷点依赖 nav 可达**：候选点旁无可达 nav / nav 未分析，导演不刷；checkpoint 内物品不计入密度。S14、S03 943。

---

## 4. metro 补给现状与差距（r721 实测）

> 数据：`data\main_metro_baseline.json`（M07，主控生成）、`data\sub_supply\metro_compare.json`（S16）、R737 `data\metro_scan`（M02）。

| 项 | c1 | c2 | c3 | 备注 |
|---|---:|---:|---:|---|
| 实体总数 | 494 | 493 | 525 | 官方中位 1055 / p25 733 → metro 落在官方小图档（367–660） |
| 固定武器（直生） | 7 | 7 | 7 | pistol / smg / pumpshotgun / autoshotgun / rifle / rifle_desert / hunting_rifle（4 把是 T2） |
| weapon_ammo_spawn | 6 | 6 | 7 | |
| weapon_first_aid_kit_spawn | 4 | 4 | 5 | |
| weapon_pain_pills_spawn | 2 | 2 | 2 | |
| weapon_adrenaline_spawn | 1 | 1 | 1 | |
| weapon_pipe_bomb_spawn | 2 | 2 | 3 | |
| weapon_molotov_spawn | 1 | 1 | 1 | |
| prop_health_cabinet | 1 | 1 | 1 | |
| **weapon_spawn / weapon_item_spawn / weapon_melee_spawn / upgrade_spawn** | **0/0/0/0** | **0/0/0/0** | **0/0/0/0** | R737 四项 FAIL（M09） |
| weapon_defibrillator_spawn / weapon_vomitjar_spawn / 固定升级包 | 0 | 0 | 0 | |

分区底稿（R734，M04）：起点安全屋 4（smg+pumpshotgun+pistol+first_aid）、枢纽前隧道拐角 2、枢纽后隧道拐角 2（rifle_desert+ammo）、B1 控制室青卡房 3（hunting_rifle+ammo+pills）、B1 毒气检修巷琥珀卡支路 3（autoshotgun+ammo+adrenaline）、B3 废车厢 3（first_aid+pills+pipe）、B2 守点奖励模板 4（rifle+ammo+first_aid+molotov）、终点门外 2、c3 终局屋 3。

---

## 5. metro 落地规格（补给池／平衡）【建议·A，主控归纳】

### 5.1 每类点名数量区间（放置点数量；c1<c2<c3；导演仍会按密度裁剪）

| 类别 | c1 | c2 | c3 | 官方 p25/中位/p75 | 依据 |
|---|---:|---:|---:|---|---|
| weapon_spawn（候选） | 3 | 4 | 5 | 5 / 10 / 17.25 | S15 小图档 |
| ├ 其中安全屋保底（flags=2） | 2 | 2 | 2 | — | S11/S19 |
| weapon_item_spawn | 6 | 8 | 10 | 37.75 / 50 / 88.25（小图 5–45） | S15 |
| weapon_melee_spawn | 3 | 4 | 5 | 10 / 13 / 22.5（小图 5–10） | S15 |
| upgrade_spawn | 1 | 2 | 3 | 1 / 7 / 12.25 | S15 |
| weapon_ammo_spawn | 4 | 4 | 6 | 3 / 4 / 5 | S15、S14 终局留弹 |
| weapon_first_aid_kit_spawn | 3 | 3 | 4 | 8 / 8 / 12（小图 3–8） | S15/S18 |
| weapon_pain_pills_spawn | 2 | 2 | 2 | 0 / 0 / 6 | S15 |
| weapon_adrenaline_spawn | 1 | 1 | 1 | 0 / 0 / 1.25 | S15 |
| weapon_defibrillator_spawn | 0 | 1 | 1 | 0 / 0 / 0（max 4） | S15/S18 |
| weapon_pipe_bomb_spawn | 2 | 2 | 3 | 0 / 1.5 / 11 | S15 |
| weapon_molotov_spawn | 1 | 1 | 2 | 0 / 2.5 / 11 | S15 |
| weapon_vomitjar_spawn（胆汁） | 0 | 1 | 1 | 0 / — / 0.25（max 24） | S15 |
| prop_health_cabinet | 1 | 1 | 1 | 0 / 0 / 1 | S15 |
| 固定副武器保底 `weapon_pistol_spawn`(2) | 1 | 1 | 1 | — | S11/S19 |

> 估算：T2 候选只放 c2 后段与 c3；c1 候选 `weapon_selection` 只允许 T1/手枪。以上为初始区间，**待实机微调**（本轮只读未启动游戏）。

### 5.2 推荐点位场景（结合 metro 站厅/站台/通道/设备区/守点 B2）

| 场景 | 放什么 |
|---|---|
| 安全屋（出生点 nav 内） | 保底手枪 + 1 把 T1（MustExist）、1 包、少量药；急救柜 1 |
| 站台两端（远离主通道的端头） | 近战 1、混合池 1–2、偶尔投掷 |
| 站台中部 / 站厅闸机旁 | 武器候选 1、弹药堆 1、包 1 |
| 通道拐角 / 楼梯口 | 投掷（Pipe/燃烧）、胆汁（c2 起） |
| 设备区 / 高支路夹层 | 升级件点、近战、重型枪候选（电锯/榴弹/M60 少量） |
| 守点 B2 / 终局阵地附近 | 弹药堆、投掷储备、升级件；**不在此随机刷主武器** |
| 中途 checkpoint | 包 + 药 + 弹药各一，MustExist |
| 支线奖励箱（现有 point_template 4 件） | 1 枪 + 1 弹药 + 1 治疗 + 1 投掷，沿用现有结构 |

- 间距：武器候选之间参照火力点最近邻 ~258.5u；同簇 100u 内武器不重复类型，物品 50u 内视为同簇。S13/S03。

### 5.3 可直接照抄的 KV 片段（Hammer/VMF 键值）

```
// (a) 可配置武器候选点（走导演池）
{ "classname": "weapon_spawn", "origin": "x y z", "angles": "0 yaw 90",
  "weapon_selection": "tier2_any",      // c1 用 tier1_any / any_pistol；c2 后段起 tier2_any
  "count": "5", "spawnflags": "0", "spawn_without_director": "0", "solid": "6" }

// (b) 安全屋保底武器（MustExist）
{ "classname": "weapon_spawn", "origin": "x y z", "weapon_selection": "tier1_any",
  "count": "5", "spawnflags": "2", "spawn_without_director": "0", "solid": "6" }
{ "classname": "weapon_pistol_spawn", "origin": "x y z", "spawnflags": "2", "solid": "6" }

// (c) 通用混合物品池（不刷主武器）
{ "classname": "weapon_item_spawn", "origin": "x y z",
  "item3": "1", "item4": "1", "item5": "1", "item11": "1", "item13": "1", "item12": "1",
  "item1": "0", "item2": "0", "item6": "0", "item7": "0", "item8": "0",
  "item16": "0", "item17": "0", "item18": "0", "spawnflags": "0" }
  // 不勾 item9/10/14/15（源码 NULL）；要出近战另加 "melee_weapon": "any"

// (d) 近战
{ "classname": "weapon_melee_spawn", "origin": "x y z", "melee_weapon": "any", "count": "1", "spawnflags": "0" }

// (e) 升级件三选一
{ "classname": "upgrade_spawn", "origin": "x y z",
  "laser_sight": "1", "upgradepack_incendiary": "1", "upgradepack_explosive": "1", "spawnflags": "0" }

// (f) 固定单件（保底/节点）
{ "classname": "weapon_ammo_spawn",           "origin": "x y z", "spawnflags": "2" }
{ "classname": "weapon_first_aid_kit_spawn", "origin": "x y z", "spawnflags": "2" }
{ "classname": "weapon_pain_pills_spawn",    "origin": "x y z", "spawnflags": "0" }
{ "classname": "weapon_pipe_bomb_spawn",     "origin": "x y z", "spawnflags": "0" }
{ "classname": "weapon_molotov_spawn",       "origin": "x y z", "spawnflags": "0" }
{ "classname": "weapon_vomitjar_spawn",      "origin": "x y z", "spawnflags": "0" }
{ "classname": "weapon_defibrillator_spawn", "origin": "x y z", "spawnflags": "2" }
```

- 【建议】常规三关**不需要 VScript 参与刷枪**；只有按模式分流（coop/versus）或按名批量管控（仿官方 `survival_items`）才用 `point_template` + `info_gamemode` / `targetname`。S09/S10。

### 5.4 现有实体 → 新实体 替换关系表

**A. 现有 7 把直生武器（每关各 1）**

| 原实体 | 处置 | 新实体 / KV | 数量 | 原因 |
|---|---|---|---|---|
| weapon_pistol | 保留为保底副武器 | `weapon_pistol_spawn`，flags=2 | 1/关 | 安全屋副武器保底 |
| weapon_smg（T1） | 保留 1 把 T1 保底 | `weapon_spawn` selection=tier1_any，flags=2 | 1/关 | 防首图无枪 |
| weapon_pumpshotgun（T1） | 转候选池 | `weapon_spawn` selection=tier1_shotgun 或 tier1_any，flags=0，swd=0 | 并入候选 3/4/5 | T1 不应全固定 |
| weapon_autoshotgun（T2） | 转候选（c1 不放） | `weapon_spawn` selection=tier2_shotgun，flags=0 | 并入 T2 候选 | c1 不给 T2 |
| weapon_rifle（T2） | 转候选（后段） | `weapon_spawn` selection=any_rifle，flags=0 | 并入 | 同上 |
| weapon_rifle_desert（T2） | 转候选（后段） | `weapon_spawn` selection=tier2_any，flags=0 | 并入 | 同上 |
| weapon_hunting_rifle（T2 狙击） | 转候选（后段） | `weapon_spawn` selection=any_sniper_rifle，flags=0 | 并入 | 同上 |

**B. 现有固定补给**

| 原实体 | c1/c2/c3 现状 | 新规格 | 备注 |
|---|---|---|---|
| weapon_ammo_spawn | 6/6/7 | **4/4/6**；安全屋+中途 checkpoint+终局 3 处 MustExist，其余 flags=0 | 官方中位 4/p75 5；中段少撒、终局留 |
| weapon_first_aid_kit_spawn | 4/4/5 | **3/3/4**（安全屋/中途/终局保底） | 小图档 3–8 |
| weapon_pain_pills_spawn | 2/2/2 | 2/2/2（可部分改混合池 item4） | |
| weapon_adrenaline_spawn | 1/1/1 | 1/1/1 | |
| weapon_pipe_bomb_spawn | 2/2/3 | 2/2/3（可部分改 item5） | |
| weapon_molotov_spawn | 1/1/1 | **1/1/2**（可部分改 item3） | c3 终局加量 |
| prop_health_cabinet | 1/1/1 | 1/1/1 | |
| weapon_defibrillator_spawn | 0 | **0/1/1** 新增 | 稀缺件 |
| weapon_vomitjar_spawn（胆汁） | 0 | **0/1/1** 新增 | 聚怪/脱身 |
| weapon_melee_spawn | 0 | **3/4/5** 新增 | 官方 32/32 图有 |
| upgrade_spawn | 0 | **1/2/3** 新增 | 官方 26/32 图有 |
| weapon_item_spawn | 0 | **6/8/10** 新增 | 提升每局多样性 |
| 固定升级包（incendiary/explosive） | 0 | 不单独摆，统一走 upgrade_spawn | 官方固定升级包仅 4 个 |

### 5.5 随机池 vs 直刷 / MustExist 策略【建议】

- 常规候选：`spawn_without_director=0` + `spawnflags=0`（进导演池按密度/聚类挑）；**不要**给候选点设 `spawn_without_director=1`（绕过导演 → 局部堆/局部空）。
- 只给：安全屋保底（手枪 + T1）、中途 checkpoint、终局固定弹药堆打 `spawnflags=2`（MustExist）。
- 不要给混合池/近战/升级点整体打 MustExist。
- 三关递增、不要三关同套：c1 保守保底少 T2；c2 中段加候选；c3 终局加弹药/投掷/升级。

### 5.6 旧门禁阈值（R734 记录的 R661 口径锁）必须替换/作废【建议，需主代理裁定】

| 旧阈值 | 处置 | 新口径 |
|---|---|---|
| `generic_item=0`（禁止通用物品点） | **作废** | 引入 `weapon_item_spawn` 混合池 6/8/10 |
| `all_spawners_must_exist` | **作废** | 只保底点打 MustExist，常规候选 flags=0 |
| `firearms=7` | **替换** | 保底 2 + 候选 3/4/5，三关递增 |
| `tier2=4` | **替换** | T2 不固定计数；c1 无 T2，c2 后段起，c3 放开 |
| `ammo=6` | **替换** | 4/4/6 |
| `first_aid=4` / `heals=7` | **替换** | 包 3/3/4；医疗合计 c1 6–7、c2 7–8、c3 8–9 |
| `throwables=3` | **替换** | 投掷合计 c1 3、c2 4、c3 5–6（含胆汁） |
| `cluster_512<=6` | **替换** | 官方聚类：武器 100u / 物品 50u；不再用 512u 口径 |
| `spawn_600<=0.25` | **保留为软参考** | 官方实测中位 0.089、p75 0.22；上限可留，不作硬否决 |
| `total=23` | **作废** | 补给点总数随候选池与三关递增，不锁 23 |

### 5.7 风险与避坑

1. **别做成「进了图也不刷」**：候选点必须在可达 nav 旁、nav 连通起终点、nav 已 analyze；否则导演不刷。S14/S03。
2. **首图无枪兜底**：安全屋 MustExist 手枪 + T1，不要只放候选池。S19。
3. **聚类不堆点**：武器 100u / 物品 50u 同簇；同簇武器不重复类型。S03。
4. **守点安全区不随机刷枪**；只放弹药/投掷/升级储备。S14。
5. **不要引用不存在的 cvar** `director_weapon_density` / `director_item_density`；密度走 `info_map_parameters` 各 `*Density` KV。S04（主控已复核）。
6. **废弃 item 位别勾**：item9/10/14/15；**高位 spawnflags 别自设**（0x10000/0x20000）。S01。
7. **候选点 ≠ 必出**：数量是上限，不要按候选点数量承诺局内物资数。S15。
8. **T3 别泛滥**：榴弹/电锯/M60 仅少量支线；弹药堆不可补。S01 1350。

---

## 6. 子线 B：现代建筑结构（真实值 / metro 现状 / Hammer 建议）

> 详见 `sub_structure\notes.md`（§A–§H）、`data\sub_structure\scale_table.json`（27 项）、`materials.json`、`signage.json`；来源 T01–T50。所有 Hammer 建议值均为**本线建议**，待主代理裁定。

### 6.1 地铁站分区与尺度（真实规范/导则）【事实·规范】

| 部位 | 真实值 | 来源 |
|---|---|---|
| 站厅公共区净高 | 3.0~3.2m（118~126u）；深圳结构净高 ≥4.95m 是含管线结构层高口径，不可与装修净高对比 | T09–T11 |
| 设备/管理用房净高 | 设备区 2.6m；管理用房 ≥3.00m（困难 2.80m）；环控/冷水机房通道 ≥2.40m | T09/T11 |
| 通道净高 | 2.5m；紧急疏散通道 2.2m；通道净宽 ≥2.4m(95u)；地下通道 ≤100m、弯折 ≤3 处 | T01/T09/T44 |
| 闸机 | 普通通道 550mm(22u)、宽通道 900mm(35u)、每站 ≥1 条无障碍通道；每组 ≥3 通道；进站组前集散面 ≥4.0m | T01/T14/T15 |
| TVM | 非付费区，2 台一组（组内 100mm、机组间 400mm）；后距墙 ≥0.8~1.0m | T14/T10 |
| 票亭/客服 | 付费/非付费分隔带；补票通道 ≥1.20m(47u) | T14 |
| 岛式站台 | 总宽 ≥8.0m(315u)、乘降区 ≥2.5m(98u)；地方标准一般岛式 ≥12.0m、侧站台 ≥2.6m；侧式平行设梯 ≥2.5m、垂直 ≥3.5m | T01/T09 |
| 站台面高度 | B 型 1050±5mm(41.3u) 距轨顶；**与车厢地板高差 ≤50mm（不是对轨顶）** | T03/T04 |
| 安全线/间隙 | 防护带 400mm(16u)、安全线 ≥80mm(3u)；直线间隙 70~100mm | T04 |
| 站台门 | 全高 ≥2.0m(79u)、半高 ≥1.2~1.5m(47~59u)；端门开度 1.10m(43u) | T06/T50 |
| 楼梯 | 单向 ≥1.8m(71u)、双向 ≥2.4m(95u)；踏步踢面 120~135mm(4.7~5.3u)、踏面 320~330mm(12.6~13u)；每段 3~18 级；平台 1.2~1.8m | T01/T02/T42 |
| 自动扶梯 | 梯级净宽 ≥1.0m(39u)、倾角 ≤30°、上下平台 ≥1.6m(63u)；扶手距墙 ≥80mm、两梯 ≥160mm | T42/T43/T02 |
| 无障碍电梯 | 轿厢最小 1.40×1.10m(55×43u)（中型 1.60×1.40m）；门净宽 ≥0.90m(35u)；候梯厅深 ≥1.50m(59u)（公共 1.80m/71u）；按钮 0.90~1.10m(35~43u) | T07/T08/T41 |
| 设备区 | 走道单面 ≥1.2m(47u)、双面 ≥1.5m(59u)；普通门 1000×2100mm(39×83u)、空调机房 1500×2300mm(59×91u)、挡鼠板 500mm(20u)；管线底标高 车控室 3.0m / 变电所 3.3~3.5m / 其他 2.8~3.0m | T05/T13/T11 |
| 典型房间 | 综控室 55m²、男更衣 12 / 女更衣 20m²、茶水 4、清扫 4、垃圾 3、管理卫生间 10、PSD 工区 ≤20m² | T12 |

### 6.2 现代建筑与街区【事实·规范/导则】

- 交通枢纽/站房（大跨特例）：典型跨度 21.5m、最大 54~74m；标准柱网 (20~23)×24m；最大柱截面 2.7×2.7m；候车厅中央采光天窗——**仅作地面枢纽关参照，地下站厅不采用**。T27/T28。
- 商业裙房：标准柱网 8.4×8.4 / 9.0×9.0 / 9×11m；首层层高 5.6~6.6m、净高 3.8~4.2m；标准层净高 3.6~3.8m；中庭 350~600㎡、中庭周围走道悬挑 4~6m、扶梯位悬挑 8~10m。T24。
- 办公：有吊顶单间 ≥2.50m、开放办公 ≥2.70m、走道 ≥2.20m；单面采光进深 ≤12m、双面 ≤24m、走道 1.8m；模数 2nM/3nM。T25/T26/T48。
- 地下车库：车位 2.4×5.3m（平行 2.4×6.0m）、车道单向 ≥4.0m(157u)/双向 ≥6.0m(236u)、后退停车车道 5.5m、库内 ≥3.0m、转弯半径 ≥3.5m。T23。
- 城市街区：居住区支路红线 14~20m、人行道 ≥2.5m(98u)、道路间距 ≤300m；北京：主干 41~50 / 次干 35~41 / 支路 19~24m，人行道 ≥3.0（min 2.0），机动车道 ≥3.25m，非机动车道单向 ≥1.5 / 双向 ≥3.0m。T20/T21/T22。

### 6.3 材质与表面系统（模数）【事实·规范/导则】

- 地面：公共区花岗岩 600×900×25 / 600×600×25mm；设备区防滑砖 600×600×10mm；盲道砖 380×380×18mm 中黄色；站台警戒线砖 80×760×10mm；踢脚线 90×760×40mm。T18/T19/T07。
- 墙面/柱面：搪瓷钢板模数板宽 990mm×高 2100mm（灯箱处 1043mm）；墙柱花岗岩 1200×600×25mm；墙砖 300×600×10mm；设备区可用涂料/清水混凝土。T17–T19。
- **吊顶（格栅/条板/方通）**：穿孔铝板 1.5mm / 普通铝板 1.2mm；U 形挂片 方案一 25 宽×100 高×1.0mm、间距 125mm（灯具嵌间距间）；方案二 30 宽×60 高×0.7mm+、中心间距 150mm、单片长 ≤6000mm；小挂板 55×40、间距 45mm；铝方通 30×160 / 30×100 / 40×100mm、厚 1.2~1.5mm；铝圆通 Φ50；**中龙骨间距 <1200mm(47u)、吊点间距 900~1200mm(35~47u)、吊筋 Φ10；嵌入 LED 面板灯宽 150/200mm；吊顶净空 ≥3.00m**。T17/T18/T19。
- 嵌入式箱体：广告灯箱 3150×1650mm(124×65u)；消火栓 800×1200mm(31.5×47.2u)。T17。

### 6.4 标识导向系统【事实·规范/导则/标准】

- 牌体：版面高宜 300mm(12u)、长为 300mm 整倍数，高 300mm 时最长 ≤2.4m(95u)；站台站名标志底缘 ≥1200mm(47u)；乘车/换乘导向牌底缘 ≥2500mm(98u，困难 ≥2250mm/89u)；落地/嵌入/挂墙 1150~1500mm(45~59u)。标识间隔 ≤30m，转折/分岔必设；视距 远 25~30m / 中 10~15m / 近 3~5m。T31–T37。
- 字高（视距）：10m 中文 40mm、20m 80mm、30m 120mm（DB11/T 2239）；适老化 10m 中文 40 / 英文 30、20m 80/60；公共建筑规程另一套更粗口径（10m 120 / 20m 260 / 30m 390mm）。字体：汉字黑体、字母数字无衬线；中文在上英文在下；**英文高度宜为中文 1/2**。T35/T36/T37/T38。
- 颜色：导向牌深蓝底（PANTONE 5463C），进站/换乘白字、出站黄字（109C）；位置/进站墨绿底白字；站外银灰底黑字；线路衬底=线路识别色；出口编号数字黄、边框与中英灰。**消防疏散：绿底白字**；红底白字消防设施；黄底黑三角警告；红圈黑斜杠禁止。T29/T31/T34。
- 安全出口牌：门上部（上缘距门顶 ≥0.5m，下缘距地 ≥2.0m(79u)）或侧向（中心 1.3~1.5m(51~59u)、侧边距门框 0.10~0.15m）；通道内间距 ≤20m、袋形 ≤10m、转角 ≤1.0m；悬挂式下缘 ≥2.0m。T30。
- 地面：行进盲道宽 250~500mm（9.8~19.7u，中黄色，凸点 4mm）；提示盲道距踏步起终点 250~300mm(10~12u)；坡道 1:12、宽 ≥1.2m(47u)、平台 ≥1.5m(59u)；出入口编号 A/B/C/D（不用 I/O/Z）。T07/T08/T39。

### 6.5 Hammer 三列对照表（摘要；全量见 `scale_table.json`）

| # | 项目 | 真实规范值 | metro 现状（R730/R737 实测） | 判定 | Hammer 建议值（本线建议） |
|---|---|---|---|---|---|
| E-1 | 站厅公共区净高 | 3.0~3.2m（118~126u） | 256u=6.50m；梁底 220u=5.59m | 偏大 | 吊顶下皮 120~140u；梁底 ≥108u |
| E-2 | 站台净高 | ≥3.0m（118u） | 沿用站厅体系 256u | 偏大 | 吊顶下皮 ≥118u |
| E-3 | 通道净宽 | ≥2.4m（95u） | 未实测 | 未证实 | 主通道 ≥95u，次通道 ≥64u |
| E-4 | 楼梯净宽 | 单向 1.8m（71u）/双向 2.4m（95u） | 80u=2.03m；折返梯 88u=2.24m | 单向达标/双向偏小 | 单向 ≥71u，双向 ≥95u |
| E-5 | 踏步 | 踏面 320~330mm（12.6~13u）、踢面 120~135mm（4.7~5.3u） | 踏面 36u/踢面 11u；折返 26u/15u | 踏面偏深、踢面偏高 | 踏面 13u，踢面 5u，平台 ≥47u |
| E-6 | 岛式站台宽 | ≥8.0m（315u）；乘降区 ≥2.5m（98u） | 单侧深 491/535u=12.48~13.60m | 偏大 | 总宽 280~320u（写实 315u），乘降区 ≥98u |
| E-7 | 站台面高 | B 型 1050±5mm（41.3u） | 44u=1.118m | 达标（高约 68mm） | 41~43u（50mm 是对车厢地板，不是对轨顶） |
| E-8 | 站台门 | 全高 ≥2.0m（79u）/半高 ≥1.2~1.5m（47~59u）；端门 1.10m（43u） | 缺失 | 缺失 | 月台边缘新增一排，端门 43u |
| E-9 | 自动扶梯 | 梯级 1.0m（39u）、30°、平台 ≥1.6m（63u） | 0 部 | 缺失 | 新增 1 部/图，平台 ≥63u |
| E-10 | 电梯轿厢/门 | 轿厢 1.40×1.10m（55×43u）、门 ≥0.90m（35u）、候梯厅 ≥1.50m（59u） | 1 部三停；轿厢净空未实测；厅门 3 + 轿门 1 + 按钮 6 | 轿厢净空缺失 | 轿厢 55×43×72u，门净宽 35u，候梯厅 ≥59u（公共 71u），按钮 35~43u 高 |
| E-11 | 柱距 | 地铁规范值未取证；商业参照 8.4~9.0m（331~354u） | 460u=11.68~12.62m | 偏大（参照值） | 330~355u，待主控裁定 |
| E-12 | 柱径/梁 | 未取证 | 柱径 55.4u=1.41m；梁 28×36u | 未证实 | 柱径 24~31u；梁高 16~20u，待主控裁定 |
| E-13 | 设备区走道/门 | 走道 1.2/1.5m（47/59u）；门 1000×2100 / 1500×2300mm | 设备房群未建模 | 缺失 | 走道 47/59u；门 39×83u，机房门 59×91u，挡鼠板 20u |
| E-14 | 检票通道 | 普通 550mm（22u）、宽通道 900mm（35u） | 闸机已有，宽未实测 | 未证实 | 普通 22u，宽通道 35u，每站 ≥1 条 |
| E-15 | 导向牌 | 牌高 12u、长 ≤95u、下缘 ≥91u | 已有 metro_sign_direction，尺寸未实测 | 未证实 | 牌高 12u、长 12u 整倍数 ≤95u、下缘 ≥89~98u |
| E-16 | 警戒线/盲道 | 防护带 400mm（16u）、盲道 250~500mm（9.8~19.7u） | 已有黄条、盲道，宽未实测 | 未证实 | 防护带 16u、安全线 3~4u、盲道 9.8~19.7u |

### 6.6 metro 结构落地清单（P0/P1/P2）【建议·B】

**P0（缺件与明显失真）**
- **P0-1 站台门一排**：月台临轨边缘全长；半高 47~59u 或全高 79u，端门宽 43u；滑动门对位现有废车厢车门；门顶箱与车辆限界留 ≥1u。brush 门体 + prop 滑动门/玻璃；每图滑动门 ≈ 月台长 ÷ 118~157u/樘，端门 2 樘/图。紧贴现有黄条/盲道内侧；不改现有 72 个 `info_zombie_spawn` 站位。
- **P0-2 自动扶梯 1 部/图**：站厅付费区至站台楼扶梯组旁、与现有楼梯并列；梯级宽 39u、倾角 30°、上下平台 ≥63u、扶手侧净距 ≥3u。brush 扶梯组 + 上下平台。与现有三停 `func_elevator` 互补不替代。
- **P0-3 票亭/客服中心 1 组/图**：付费/非付费分界带、靠近出站闸机；补票窗口面向付费区，补票通道 ≥47u。补 R733 缺件「人工售票窗口」。
- **P0-4 吊顶下皮下移 + 格栅体系**：站厅吊顶下皮收到 120~140u 净高（站台 ≥118u）；条板/方通按 5~6u 间距阵列（对应 125/150mm 模数），龙骨吊点模数 ≤47u（1200mm）；现有 light 203~209 个/图嵌入条板间隙、对齐龙骨模数；保留现有结构梁（梁底净高 ≥108u），不动现有 prop_dynamic 98~100 个/图。
- **P0-5 楼梯踏步修正**：普通站台内嵌梯 80u / 枢纽折返梯 88u / 地面竖井梯；踏面 13u、踢面 5u、平台 ≥47u、单梯段 ≤18 级；净宽保留，踏步标高与上下平台重新对齐（5u 踢面远低于 `sv_stepsize` 18u，可通行）。

**P1（尺度与房间群）**
- **P1-1 柱网/柱径/梁收窄（待主控裁定）**：柱距 460u→330~355u；柱径 55.4u→24~31u；梁高 16~20u；柱位调整需复核顶板 brush 与 light。
- **P1-2 月台宽度收窄**：单侧月台深 491/535u→280~320u（写实 315u）；乘降区 ≥98u；收出空间并入轨道沟/设备区；站台门随新边缘定位。
- **P1-3 电梯轿厢净空与门宽复核**：轿厢内净 55 深×43 宽×72 高、门净宽 35u、候梯厅 ≥59u（公共 71u）、按钮 35~43u 高、轿厢扶手 34u；**保持现有三停标高 b3 -708 / b2 -528 / b1 -348 与输出链不变**（主控已用 metro_scan 核验：info_elevator_floor origin z = -708/-528/-348，func_elevator top z=-364 bottom z=-724）。
- **P1-4 设备区房间群**：综控室/男更衣/女更衣/茶水/清扫/垃圾/卫生间/PSD 工区各 1 间；单面走道 ≥47u、双面 ≥59u；普通门 39×83u、大机房门 59×91u、挡鼠板 20u；新增 7~8 间/图 + 门；放站厅端部或月台侧端部，避开主通路。
- **P1-5 线路色带**：站厅/站台墙面通长线路识别色带 1 条；带宽规范值缺口，暂按 8~12u（贴顶下皮通长）建议，与现有蓝/橙两线四站线网图配色一致。

**P2（标识与材质细部）**
- **P2-1 标识牌体**：牌高 12u、长 12u 整倍数 ≤95u；站名牌底缘 ≥47u；导向牌下缘 ≥89~98u；中文在上英文 1/2；视距 10m 档中文 ≥1.6u、20m 档 ≥3.1u。
- **P2-2 出口编号与消防出口标志**：A/B/C/D 编号；绿底白字安全出口牌门上部（下缘 ≥78.7u）或侧向（中心 51.2~59.1u）；通道内间距 ≤787u。
- **P2-3 盲道/坡道**：行进盲道 9.8~19.7u、提示盲道距踏步 9.8~11.8u、坡道 1:12 宽 ≥47u 平台 ≥59u。
- **P2-4 墙面分缝与嵌入式箱体**：墙面按 990×2100mm 模数分缝；广告灯箱 124×65u；消火栓 31.5×47.2u。
- **P2-5 地面街区/车库段落**（仅当关卡延伸至地面）：车位 94.5×208.7u、车道单向 157u/双向 236u、人行道 ≥98.4u、车道 ≥128u。

---

## 7. 可复用要点清单

### 7.1 补给池与平衡（A-01 … A-25）

- A-01 `weapon_spawn.weapon_selection` 三类前缀：`any_*` / `tierN_*` / 具体武器名；空串自删。S01
- A-02 `count` = 可领取次数（默 5），不是同时刷出数；治疗/复活/升级包强制 1。S01
- A-03 `spawnflags`：1 起始约束 / 2 MustExist / 4 吸收掉落武器 / 8 无限；FGD 另列 16 不下落、131072 不聚类。S02/S08
- A-04 `spawn_without_director=1` 不进导演池、开局直刷；=0 由导演按密度调度。S01
- A-05 `solid=6` 是 VPhysics；官方 weapon_spawn 实测全为 6。S06/S15
- A-06 `weapon_item_spawn` 从勾选 itemN 随机派生一件；有效 item1/2/3/4/5/6/7/8/11/12/13/16/17/18，**item9/10/14/15 NULL 废弃**；item6/7/8 是 `prop_physics`（model）。S01
- A-07 混合池不刷主武器分级；分级走 `weapon_spawn`。S01/S09
- A-08 近战 `melee_weapon`：any/Any 不分大小写；逗号分隔子集合法；留空不出近战。S01
- A-09 `upgrade_spawn` 三选一随机派生（laser/incendiary/explosive）；targetname 可脚本管控（官方 survival_items）。S10/S15
- A-10 固定单件点继承 `CWeaponSpawn`，flags 语义同武器点。S01
- A-11 医疗柜 HealthCount 1–4，近 checkpoint/终局出包；子点 MustExist、count=1。S07
- A-12 官方 32 图：weapon_spawn 471（中位 10）、混合池 2139（中位 50，候选池）、近战 508（中位 13）、升级点 268（中位 7）。S15
- A-13 官方固定补给中位：弹药 4、包 8、药 0、肾上腺素 0、除颤 0、Pipe 1.5、燃烧 2.5、胆汁 0、柜 0。S15
- A-14 密度单位「每 100 平方码」，只作用于 weapon_spawn/混合池，不作用于固定单件点。S04/S12
- A-15 不存在 `director_weapon_density`/`director_item_density` cvar；密度走 `info_map_parameters` 各 `*Density`。S04
- A-16 聚类默认 武器 100u / 物品 50u；终局物品簇 3。S03/S12
- A-17 MustExist 点与 checkpoint/出生点 nav 内物品不进导演候选池、不被删改。S03
- A-18 安全室只放 T1+手枪，T2 后段；安全室必出包。S11/S14
- A-19 中段别撒太多弹药堆；终局/守点必留弹药堆。S14
- A-20 除颤稀缺（每关约 1）；bot 不会主动用。S18
- A-21 导演刷点依赖 nav 可达，点旁无可达 nav 不刷。S14
- A-22 metro 四项随机池全 0，是首要缺口。S19
- A-23 metro 体量≈官方一半（493–525 vs 中位 1055），数量取官方小图档/p25 区间并三关递增。S15
- A-24 metro 现有 7 把里 4 把 T2 且 c1 开局就给，违反节奏；T2 转后段候选。S11
- A-25 落地必须作废旧门禁：generic_item=0 / all_spawners_must_exist / firearms=7 / cluster_512<=6 / total=23。S17

### 7.2 现代建筑结构（B-01 … B-25）

- B-01 岛式站台总宽 ≥8.0m(315u)、乘降区 ≥2.5m(98u)；侧式垂直设梯 ≥3.5m(138u)。T01
- B-02 通道 ≥2.4m(95u)；单向楼梯 ≥1.8m(71u)、双向 ≥2.4m(95u)；消防梯 ≥1.2m、工作梯 ≥1.1m。T01
- B-03 站厅净高 3.0~3.2m(118~126u)、站台 ≥3.0m、通道 2.5m、疏散通道 2.2m、设备区 2.6m。T09/T10
- B-04 站台面距轨顶 B 型 1050±5mm(41.3u)；与车厢地板间隙 ≤50mm（勿与轨顶混比）。T03/T04
- B-05 站台防护带 400mm(16u)、安全线 ≥80mm(3u)、间隙 70~100mm。T04
- B-06 站台门全高 ≥2.0m(79u)、半高 ≥1.2~1.5m(47~59u)、端门 1.10m(43u)。T06/T50
- B-07 扶梯梯级净宽 ≥1.0m(39u)、倾角 ≤30°、上下平台 ≥1.6m(63u)、扶手距墙 ≥80mm。T42/T43
- B-08 无障碍电梯轿厢 1.40×1.10m(55×43u)、门 ≥0.90m(35u)、候梯厅 ≥1.50m(59u)、按钮 0.90~1.10m。T07/T08
- B-09 楼梯缓坡踏步踏面 320~330mm(13u)、踢面 120~135mm(5u)、3~18 级、平台 1.2~1.8m。T42/T02
- B-10 设备房走道单面 1.2m(47u)/双面 1.5m(59u)；普通门 1000×2100mm、空调机房门 1500×2300mm。T05/T13
- B-11 检票通道普通 550mm(22u)、宽通道 900mm(35u)；闸机组 ≥3 通道；TVM 2 台一组后距墙 ≥0.8~1.0m。T14/T15/T10
- B-12 每个公共区直通地面出入口 ≥2 个；地下通道 ≤100m、弯折 ≤3 处。T44
- B-13 商业裙房柱网 8.4/9.0/9×11m；首层净高 3.8~4.2m、标准层 3.6~3.8m。T24
- B-14 办公走道净高 ≥2.20m、开放办公 ≥2.70m、走道宽 1.8m。T25/T26
- B-15 车位 2.4×5.3m；车道单向 4.0m(157u)/双向 6.0m(236u)；转弯半径 ≥3.5m。T23
- B-16 城市支路红线 14~20m、人行道 ≥2.5m(98u)、机动车道 ≥3.25m(128u)。T20/T21
- B-17 搪瓷钢板模数 990×2100mm；广告灯箱 3150×1650mm(124×65u)；消火栓 800×1200mm。T17
- B-18 条板吊顶：挂片宽 25~30mm、高 60~100mm、间距 125~150mm（≈5~6u）；龙骨吊点模数 ≤1.2m(47u)；嵌入灯宽 150/200mm。T17/T18
- B-19 导向牌版面高 300mm(12u)、长 300 整倍数 ≤2.4m(95u)；吊挂下缘 ≥2.3m(91u)。T37/T32/T33
- B-20 字高按视距：10m 中文 40mm、20m 80mm、30m 120mm；英文为中文 1/2。T35/T36
- B-21 标识间隔 ≤30m，转折/分岔必设；远/中/近视距 25~30 / 10~15 / 3~5m。T34/T33
- B-22 出口编号 A/B/C/D（不用 I/O/Z）；消防疏散标志绿底白字。T39/T29
- B-23 安全出口牌门上部下缘 ≥2.0m(79u)、侧向中心 1.3~1.5m(51~59u)；通道内间距 ≤20m、袋形 ≤10m。T30
- B-24 盲道宽 250~500mm(9.8~19.7u)；提示盲道距踏步 250~300mm；坡道 1:12、宽 ≥1.2m。T07/T08
- B-25 metro 现状：站厅净高 256u=6.50m 偏大；柱距 460u=11.68m 偏宽；柱径 1.41m 偏粗；扶梯/站台门/票亭/线路色带缺失。T45/T46

---

## 8. 证据缺口与未证实项（直说）

1. **子线 A**：0x10000/0x20000 高位 `spawnflags` 对外语义未证实（源码内部位；生成器不主动设）；`b_brokenbottle` 近战前缀规则未逐字核对；VDC melee 页被反爬拦截，近战全表靠源码 + 32 图实测归纳；**metro 数量区间为推算值，未启动游戏实机验证**；BSP 无 nav 面积 → 未做面积密度；`spawn_600` 等社区阈值转引自 R734 旧 Web 笔记（二级来源）。
2. **子线 B**：地铁柱网柱距/柱截面/梁高规范条文未取证（P1-1 为参照商业柱网建议）；线路色带高度/位置、线网图/站台门上方条带尺寸、安检机尺寸未取证；metro 的电梯轿厢净空、闸机宽、TVM 间距、标识牌体实际尺寸未量化（建议下轮扫描补测 brush 包围盒）；metro 现有吊顶格栅细部未核实（落锤前需在 Hammer 对照顶面 brush）；15 项地方/团体标准仅有条文摘要、无 URL（sources.json 标 url=null，`level=3`）；NFPA 130 未提取。
3. **主控**：R737 `scan_bsp_entities.mjs` 的 80 条/类截断只影响 `weapon_item_spawn`（11 图），本轮已由 A 重扫修正；BSP 实体数中位 1055（R737 `entity_total`）与 A 重扫口径 970 存在小差异，数量结论使用 `class_counts` 表。
4. 子线 A 的 `sources.json` 原为「1=最高」倒序等级，合并时已换算为「5=最高」，原值留在 `level_native`；引用时以 `sources.json` 的 `level` 为准。
5. 本轮未做：未编译、未跑 git、未启动游戏、未触碰 `repo`/`autopilot`。

---

## 9. 工具与数据（全部在 `D:\L4D2_Work\_r738_study\`）

| 文件 | 作用 |
|---|---|
| `tools\supply_rescan.mjs` | 直读官方 32 张 BSP ENTITIES lump，去 80 条截断全量重扫（A） |
| `tools\supply_stats.mjs` | 官方逐图/逐字段统计 + metro 对照（A） |
| `tools\structure_units.mjs` | 子线 B 产物 JSON 校验脚本（B） |
| `tools\r738_supply_class_counts.mjs` | 主控：官方 32 图补给/生成器逐类计数（class_counts 口径） |
| `tools\metro_baseline_inventory.mjs` | 主控：metro 三关补给现状单文件基线 |
| `tools\merge_sources.mjs` | 主控：合并 M*/S*/T* 三份来源并统计 |
| `data\sub_supply\official_summary.json` / `official_by_map.json` / `official_field_distribution.json` / `official_map_parameters.json` / `metro_compare.json` / `raw\*.json`（32 图全量重扫）/ `_rescan_manifest.json` | 子线 A 统计产物 |
| `data\sub_structure\scale_table.json` / `materials.json` / `signage.json` | 子线 B 结构化尺寸表 |
| `data\main_supply_class_counts.json` / `main_metro_baseline.json` / `main_sources.json` | 主控一手/基线 |
| `sub_supply\notes.md` / `sub_structure\notes.md` | 两条子线原始详报（本报告为汇总） |

复跑（在 `tools\` 下，node 22）：`node supply_rescan.mjs` → `node supply_stats.mjs` → `node r738_supply_class_counts.mjs` → `node metro_baseline_inventory.mjs` → `node merge_sources.mjs`；子线 B 校验 `node structure_units.mjs`。

## 10. 信心评分

- **总体：7.5 / 10**。
- 扣分项：① metro 数量区间与结构 Hammer 建议值为推算/建议值，未经实机验证（本轮只读）；② 子线 A 0x10000 高位 flag、b_brokenbottle 前缀、VDC melee 全表未证实；③ 部分地方标准只有摘要无 URL（`url:null`，sources 已标）；④ 柱网/色带尺寸标准缺口；⑤ metro 现有吊顶/轿厢/标识实际尺寸未实测。
- 加分项：官方源码逐行核对（主控复查了 item 表、spawnflags 位、密度 cvar、item8 归属并纠正一处）；官方 32 图统计与 metro 现状均为本机实测且主控独立复核一致；来源 78 条全部可回查（URL 或本机 locator），编号无重复。
