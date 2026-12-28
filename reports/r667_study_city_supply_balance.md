# R667 城市战役补给节奏与平衡设计调研（官方 + 三方经验 + 本仓库口径对照）

- 日期：2026-12-28（本机 Windows，只读调研，未启动游戏、未编译、未执行生成脚本、未做任何 git 写操作）
- 范围：city / highrise 城市类确定性补给（`tool/lib/urban_supplies.mjs`，R667 WIP）；对照 R655 基线、R661 metro、R666 island/wheat。
- 口径声明：本报告所有内部数字均来自列出的本机实测文件；外部结论后附 URL 与访问日期；无来源的数字一律进入第 8 节「不确定与未验证项」，不做猜测。
- 本轮只读输入：`D:\L4D2_Work\repo\reports\r655_supply_balance_audit.md`、`r661_metro_gameplay_balance.md`、`r661_metro_gameplay_rules_sources.md`、`r666_outdoor_supplies.md`、`tool\lib\urban_supplies.mjs`、`tool\lib\outdoor_supplies.mjs`、`_r667_work\audit_urban_supply.py`、`_r667_work\logs\urban_supply_audit_r667_dry.json`、`_r667_work\dry_city\city_c{1,2,3}.gen.stats.json`、`autopilot\PROJECT_LESSONS.md`。

---

## 1. 摘要（一页结论）

### 1.1 核心结论

1. **R667 dry 审计三图全过**：新增 14 件/图、旧随机池两类（`weapon_item_spawn`/`weapon_rifle_spawn`）清零、世界刷体前缀与基线逐字节一致、新增补给距路线折线最大 175.0u（阈值 260u）。来源：`_r667_work\logs\urban_supply_audit_r667_dry.json`（`all_ok=true`，三图 `ok=true`、`issues=[]`）；formal VMF 审计 `urban_supply_audit_r667_formal_vmf.json` 同值。
2. **去重后实装 18–19 件/图（不是任务口径里的 21 件）**：审计 `retained_counts` 把 2 件本轮新增急救包也计入了「保留」桶，与 `added_count=14` 存在 2 件重复计数。dry VMF 实体实查：city_c1=19、city_c2=18、city_c3=19（类别见 §5.2）。任务书「保留 7 + 新增 14 = 21」沿用了审计未去重口径，落地核对时应以 VMF 实查类别计数为准。
3. **类别配比与 R666 室外型最接近、急救/投掷对齐 R661**：每图 6 枪（起点 3 + T2 3）、4 弹药、4/3/4 急救包、2 短效治疗（1 药片 + 1 肾上腺素）、3 投掷（2 管雷 + 1 燃烧瓶）。对照 R661 metro（7 枪/6 弹药/4 急救/3 短效/3 投掷，23 件）与 R666 island/wheat（6 枪/4 弹药/3 急救/2 短效/2 投掷，17 件），R667 落在两者之间，**总量与品类基本合拍**。
4. **节奏风险点（本轮静态可见）**：c2/c3 路线较长（6979u / 7361u），7 站Interior 间距约 939u / 996u，明显长于 c1 的 581u；中段（约 35%–65%）只有急救/药片/猎枪/弹药/燃烧瓶各一站点，长路线续航是否足够需实机走图确认。R667 目前**没有** R661 那样的守点奖励机关与伤害支路，补给层暂无风险回报加成。
5. **机制结论（官方 wiki 口径）**：`weapon_spawn` / `weapon_item_spawn` 是否生成、生成什么由导演按密度与玩家状态决定，「有时什么都不刷」；指定类武器/物品生成器（`weapon_rifle_spawn`、`weapon_first_aid_kit_spawn` 等）导演不决定其是否生成。`spawnflags=2` Must Exist 是「导演必须保留该生成点」的标记，但本仓库 R655 r4 已实测：仅靠 spawner + Must Exist 在开图无人靠近时仍可能不落地，计划内枪械最终走真实武器实体链路（详见 §3、§5.4）。

### 1.2 关键数字表（全部为本机实测）

| 指标 | city_c1 | city_c2 | city_c3 | 来源字段 |
|---|---:|---:|---:|---|
| 新增补给 `added_count` | 14 | 14 | 14 | dry JSON `results[].added_count` |
| 审计 retained 桶计数（含 2 件新急救包，未去重） | 7 | 6 | 7 | dry JSON `results[].retained_counts` |
| VMF 实查补给实体总数（去重后） | 19 | 18 | 19 | dry VMF `classname` 实查（§5.2） |
| 其中：枪 / 弹药 / 急救 / 短效治疗 / 投掷 | 6 / 4 / 4 / 2 / 3 | 6 / 4 / 3 / 2 / 3 | 6 / 4 / 4 / 2 / 3 | 同上 |
| 路线长度 `route_len_u` | 4788.3 | 6979.1 | 7361.0 | dry JSON `route_len_u` |
| 新增点距路线最大距离 `route_max_dist_u` | 175.0 | 175.0 | 175.0 | dry JSON `route_max_dist_u` |
| Must Exist 核对件数 `must_exist_checked` | 11 | 11 | 11 | dry JSON `must_exist_checked`（3 把真枪豁免） |
| 旧随机池移除（item / rifle / ammo / pills） | 30 / 5 / 3 / 2 | 27 / 5 / 2 / 1 | 34 / 5 / 3 / 2 | `city_c{1,2,3}.gen.stats.json` → `urbanSupplyPlan.removed` |
| 旧基线保留急救包（`retained_by_class.first_aid`） | 2 | 1 | 2 | gen.stats → `urbanSupplyPlan.retained_by_class` |
| 路线 Interior 站点间距（估算，6 段） | ≈581u | ≈939u | ≈996u | §5.3 按 `station_range.lo/hi` 与 `route_len` 计算 |
| 密度（去重总数 / 1000u） | 3.97 | 2.58 | 2.58 | §5.3 计算 |
| 世界刷体前缀与基线一致 | true | true | true | dry JSON `world_prefix_equal_to_baseline` |

> 基线对照：旧版 city 三关补给实体总数 45 / 39 / 49（`r655_supply_balance_audit.md` §10.4，city/highrise 分组口径；与 R667 dry `removed` + 保留类逐项加总 45 / 39 / 49 吻合）。旧版通用池 `weapon_item_spawn` 27~34 个/图、随机步枪 5 把/图、随机弹药 2~3 份/图、随机药片 1~2 份/图（来源：本仓库 dry JSON `removed` 实测，非外部推断）。

---

## 2. 官方城市战役补给节奏与来源

> 说明：本轮**未对官方 BSP 做实体拆包**，下列结论分两类——有可查来源支撑的「设计惯例/机制事实」与社区攻略记录的安全屋清单；逐关精确到「几把枪/几包药」的实体级数字本轮无法核实，列入第 8 节。

### 2.1 安全屋（检查点）是补给锚点

- 安全屋内的武器会相对 `info_landmark` 继承到下一关：下一张图的武器生成点会被删除并替换为上一关终点安全屋实际可用的武器与物品；因此设计师只需在安全屋布置 `weapon_spawn`，不必保证两关站位逐点对齐。来源：Valve VDC《Weapon and Item Spawning》 https://developer.valvesoftware.com/wiki/L4D2_Level_Design/Weapon_and_Item_Spawning （访问 2026-12-28）。
- 急救包在安全屋与战役终局关必然出现；安全屋/终局的急救站（first aid station）内必出急救包。来源：L4D Wiki《Healing items》 https://left4dead.miraheze.org/wiki/Healing_Items （访问 2026-12-28）。
- 社区攻略记录的安全屋清单（仅作量级锚点，非实体拆包）：
  - No Mercy（城市/医院战役）首关安全屋：冲锋枪、泵动霰弹、4 个急救包、弹药堆。来源：Neoseeker L4D1 攻略 https://www.neoseeker.com/left-4-dead/faqs/224656-d.html （访问 2026-12-28，搜索快照）。
  - Hard Rain 终局前安全屋（Sugar Mill）：突击步枪、自动霰弹、狙击步枪、近战、4 急救包、急救站、药片、肾上腺素、投掷物、弹药堆。来源：Neoseeker L4D2 攻略 https://www.neoseeker.com/left-4-dead-2/faqs/202135-walkthrough.html （本机抓取被合规拦截，仅搜索快照可见；列入第 8 节）。
- 设计惯例（与本仓库 R661-05 四节点保底一致）：起点安全屋给 T1 武器 + 急救包 + 弹药；终点安全屋门外在换图触发区外预留补给，避免进屋即换图导致物资不可领。来源：R661 报告 §2 表 R661-05；Valve VDC 同上。

### 2.2 路线中段：固定升级点 + 探索奖励武装点

- 官方战役在主路线上布置 T1→T2 的稳定升级候选点；`weapon_spawn` 可按层级（tier1/tier2）限定，把二级武器留到地图后段。来源：Valve VDC《Weapon and Item Spawning》「restrict this weapon spawn to tier 1 primary, so we can save tier 2 for later in the map」 https://developer.valvesoftware.com/wiki/L4D2_Level_Design/Weapon_and_Item_Spawning （访问 2026-12-28）。
- 中段存在刻意的「武装房间」作为探索/推进奖励：Dead Center 第 2 关 Whitaker 枪店内可获得大批武器、急救包与激光瞄具。来源：Super Cheats《Dead Center - Get to Safe House #2》 https://www.supercheats.com/guides/left-4-dead-2/dead-center-safe-house-2/ （访问 2026-12-28）；Steam 生存模式枪店清单（社区整理：手枪×2、SMG、消音 SMG、泵动/铬霰、弹药堆、马格南、急救包×4、MP5、激光、AK、M16、战斗步枪×2）为社区二次整理，仅作旁证。
- 终局（finale）补给按「簇」投放：`info_map_parameters` 有 Finale Item Cluster Count 键，默认终局物品簇数 3（`director_finale_item_cluster_count`）。来源：Valve VDC《info_map_parameters》 https://developer.valvesoftware.com/wiki/Info_map_parameters_(Left_4_Dead_series) （访问 2026-12-28）。

### 2.3 导演按团队状态动态补治疗

- 导演侦测到低生命值幸存者时会断续生成急救包直到其状态恢复；全队血量低且治疗手段有限时会刷更多急救包；全队受伤时一个急救站最多出 3 个急救包，第 4 件只会是药片或空。专家难度下关卡内急救包明显稀少。来源：L4D Wiki《Healing items》 https://left4dead.miraheze.org/wiki/Healing_Items （访问 2026-12-28）。
- 药片可在非专家难度被导演转换为急救包/除颤器（`director_convert_pills`，转换阈值 50/25）。来源：Valve VDC《List of L4D2 Cvars》 https://developer.valvesoftware.com/w/index.php?title=List_of_L4D2_Cvars （访问 2026-12-28）。
- 除颤器通常每关 1 个，导演按地图长度投放，除非地图有多个保底点否则限 1 个/图。来源：同上 L4D Wiki《Healing items》。

### 2.4 城市战役（No Mercy / Dead Center / The Passing）节奏上的可陈述事实

- 可由来源直接支撑的：城市/室内战役在安全屋给齐 T1 与治疗；中段有固定武装奖励点；T2 不在出生安全屋发放；终局前补给簇集中。
- 不能由本轮来源支撑的：各关弹药堆/药片/投掷物的确切数量、尸潮/Tank 触发点前预留补给的逐关位置。本轮未拆包官方 BSP，不写具体数字（第 8 节 U1）。

---

## 3. 导演系统（AI Director）补给投放规则与 Must Exist 语义

### 3.1 生成实体分类与导演决定权

| 实体类型 | 导演是否决定生成/品类 | 来源 |
|---|---|---|
| `weapon_spawn`（可配置武器生成点） | 导演在限定类别内随机挑武器；与 `weapon_item_spawn` 一起按密度筛选，**有时什么都不刷** | Valve VDC《Weapon and Item Spawning》：「The Director will randomly pick which weapon_spawn and weapon_item_spawn should be spawned. Sometimes nothing will spawn.」 https://developer.valvesoftware.com/wiki/L4D2_Level_Design/Weapon_and_Item_Spawning |
| `weapon_item_spawn`（通用物品随机池） | 导演既决定「是否刷」也决定「刷哪一类」；从开启的布尔项中随机选一件；生成后立即转为具体 `weapon_*_spawn`，`targetname` 不保留 | Valve VDC《weapon_item_spawn》 https://developer.valvesoftware.com/w/index.php?title=Weapon_item_spawn ；L4D2 开发者评论 [Ryan Thorlakson] https://left4dead.miraheze.org/wiki/Developer_Commentary_(Left_4_Dead_2) |
| 指定类生成器（`weapon_rifle_spawn`、`weapon_first_aid_kit_spawn`、`weapon_pain_pills_spawn`、`weapon_pipe_bomb_spawn` 等） | 导演**不决定其是否生成**；`info_map_parameters` 密度也不对这些指定武器点生效 | Valve VDC《Weapon and Item Spawning》「the Director will not decide whether to spawn them or not」；《info_map_parameters》「It does not work on specific weapon spawnpoints such as weapon_rifle_spawn」 https://developer.valvesoftware.com/wiki/Info_map_parameters_(Left_4_Dead_series) |
| 地面直接放置的真实武器实体（去 `_spawn` 后缀，如 `weapon_autoshotgun`） | 非生成器，实体随地图加载；本仓库用于保证计划内枪械开图可见（§5.4） | 本仓库 R655 r5 回修链，`r655_supply_balance_audit.md` §4.4 |

### 3.2 密度、簇与数量上限

- 物品/武器密度按「每 100 平方码」计算，即 Hammer 内 360×360u 的立方体；各类密度 cvar 默认 6.48，手枪密度默认 4；`director_solve_item_density <数量>` 可按期望件数反算地图密度值。来源：Valve VDC《info_map_parameters》同 §3.1 链接；《List of L4D2 Cvars》同 §2.3 链接。
- 同类物品在 `ItemClusterRange`（默认 50u）内视为同一簇参与投放；武器在 `ConfigurableWeaponClusterRange`（默认 100u）内选同层级、不重复同款。来源：同上《info_map_parameters》。
- `count` 键：消失前最多发放次数；`spawn_without_director` 可绕过邻近同类/同枪检查。来源：Valve VDC《weapon_spawn》 https://developer.valvesoftware.com/wiki/Weapon_spawn （访问 2026-12-28）。

### 3.3 Must Exist（`spawnflags=2`）语义与本仓库实测边界

- 官方 FGD / wiki 标记：`weapon_spawn` 的 flag 2 = Must Exist；`weapon_item_spawn` 的 flag 2 = Spawned Item Must Exist。来源：Valve VDC《weapon_spawn》《weapon_item_spawn》同 §3.1 链接；本机 FGD `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd` L787（`r655_supply_balance_audit.md` §4.2 已记录行号）。
- **本仓库实测边界（重要，勿把 Must Exist 当保险）**：R655 r4 把三类全部 `weapon_*_spawn` 补上 `spawnflags=2`，BSP 实体 lump 实测 28 个 spawner 全带 flag 2，但「开图且无人靠近」的预览机位下枪位仍为空；r5 才把计划内枪械改为真实武器实体 + `point_template` + `env_entity_maker.ForceSpawn` 链路后实拍确认枪体可见。来源：`r655_supply_balance_audit.md` §4.2–§4.4（r3/r4/r5/r6 回修链与日志证据）。
- 推论（本仓库口径）：Must Exist 用于阻止导演按密度/裁剪把生成点过滤掉；但生成器实体在导演邻近检查/首次刷新前未必实例化。**关键保底枪械不要只依赖 spawner**——这正是 R661/R666/R667 计划内 T2 枪写成真实武器类的原因（§5.4）。
- 导演投放的冷却/间隔、物品刷新时序等内部参数，本轮未取得权威可引用来源，不写结论（第 8 节 U2）。

### 3.4 为什么确定性补给点能避免「导演吞枪/吞医疗」

- 走指定类生成器或真实实体后，投放与否不再经过导演密度筛选；`spawnflags=2` + `count=1` 进一步把「发放次数」锁死为 1。来源：Valve VDC 同 §3.1；本仓库 R661 规则 R661-02（`r661_metro_gameplay_rules_sources.md` 表 R661-02）。
- 对照旧版通用池：`weapon_item_spawn` 一个实体只占一条，但开图后按开启槽位随机刷多件，且可能刷出氧气瓶/汽油罐等非战斗杂物，角色不可控、不可审计（`r655_supply_balance_audit.md` §1.4、§2.3）。

---

## 4. 高质量第三方城市图经验与踩坑清单

### 4.1 被社区好评的做法

- **梯度升级，T2 后置**：先给 T1，T2 沿后段主路线稳定保底；社区经验原话「Save your tier 2 weapon distribution for later on in the campaign. Players should have dinner before dessert.」（来源：Steam 社区讨论「Custom map cliches to avoid?」，2024-11-21；本机 DNS 无法解析短链镜像，原始线程 ID 未能在本机恢复，引用依据为搜索快照，见第 8 节 U3）。
- **风险-回报支路**：成熟三方图把路线做成「快而危险/少物资」与「慢而安全/多物资」的取舍，危险与安全空间交替，物资按路线分别布置。来源：Mapcore《[L4D2] Drop Dead Gorges beta》 https://www.mapcore.org/topic/14531-l4d2-drop-dead-gorges-beta/ （R661 来源表 S8，访问 2026-12-28）。
- **补给充足但不堆**：被好评的三方战役普遍以「医疗包/弹药/武器给够」为优点；批评则集中在「补给不足导致的是挫败而非挑战」。来源：GameMaps 用户评测（好评案例） https://www.gamemaps.com/profile/972698/guides （访问 2026-12-28，搜索快照）。
- **安全屋必放医疗包**：玩家到安全屋就预期能拿到包，不要「玩花样」省略。来源：同 §4.1 第一条 Steam 讨论快照。
- **主路保底不依赖钥匙/机关**：主路径在跳过所有支路与机关时仍可通关，探索房是奖励不是门槛。来源：R661 规则 R661-01/R661-08（`r661_metro_gameplay_rules_sources.md`），其依据为 Mapcore 同上与 Valve 设计理论。

### 4.2 常见踩坑（按本仓库可核对的维度整理）

| 坑 | 社区/仓库依据 | 本仓库对应历史教训 |
|---|---|---|
| 补给过密或过散都不行：既不给药片/弹药/燃烧瓶，也不应满地撒物资 | Steam 讨论快照（§4.1 U3）；GameMaps 评测「Partly lack of supplies / Lack of supplies / Ratio between hordes-Tanks and supplies is wrong」 https://www.gamemaps.com/details/reviews/2597 | R655 maze 旧版 113–117 实体/图、512u 内最多 33 件堆堆（`r655_supply_balance_audit.md` §2.1、§1.3） |
| 补给悬空/穿模/压几何 | GameMaps 评测「A lot of hovering supplies, made the impression it's rather unfinished」同 §4.2 链接 | R655 r2 旧 +32u 偏移把枪埋进补给堆模型；露天点 y=±480 落杂物带/悬空（§4.7） |
| 依赖随机池，角色不可控、医疗/投掷无法审计 | Valve VDC `weapon_item_spawn`；R655 §1.4 | R655 cruise 20/图、skyisle 13/图通用池，药片/投掷基线计数为 0 |
| 急救包过少 | Healing items wiki：安全屋/终局必出；社区好评以医疗充足为优点 | R655 cruise/skyisle 改后急救仅 2/图（§10.4）；R661 提到 4 急救 |
| 出生点 600u 内堆枪/堆补给 | R661 审计红线：出生 600u 占比 ≤0.25 | R655 bridge 旧版 600u 内枪械占比 1.0（`r655_supply_balance_audit.md` §2.2） |
| 补给压触发区/门后/几何里，进屋即换图拿不到 | R661 终点补给改到门外沿门向 330u+横向 ±120u，距中心 351u、在 ±300 触发区外留 51u（`r661_metro_gameplay_balance.md` §4.2） | R661 基线终点换图触发罩住整屋 |
| T2 过早、出生房给高级枪 | Valve VDC 层级限定建议；Steam 讨论「dinner before dessert」 | R667 起点保留 3 把 T1/副武器，T2 在 frac .20/.50/.95（§5.2） |
| 机关/尸潮/Tank 前无续航；补给与战斗强度失衡 | GameMaps 评测「Ratio between hordes/Tanks and supplies is wrong」同 §4.2 链接；Mapcore 风险-回报取舍 | R656 起补玩法机关与守点奖励；R661 守点完成发 4 件奖励 |
| 长走廊/空房间/不公平窄屋 Tank | Steam 讨论快照（§4.1 U3） | 属结构/玩法层，补给核对时关注站点是否落在可读开阔段 |

---

## 5. 本仓库口径对照（R655 → R661 → R666 → R667）

### 5.1 基线（R655 审计口径，旧 city 实测）

来源：`r655_supply_balance_audit.md` §1.3/§10.4；R667 dry JSON `removed` 与 gen.stats `urbanSupplyPlan.removed`。

| 旧 city 三关 | 旧实体总数 | `weapon_item_spawn` | 随机步枪 `rifle_spawn` | 随机弹药 | 随机药片 | 基线保留急救包 |
|---|---:|---:|---:|---:|---:|---:|
| city_c1 | 45 | 30 | 5 | 3 | 2 | 2 |
| city_c2 | 39 | 27 | 5 | 2 | 1 | 1 |
| city_c3 | 49 | 34 | 5 | 3 | 2 | 2 |

- 口径注意：旧版总数 45/39/49 为 city/highrise 分组统计（`r655_supply_balance_audit.md` §10.4）；表内分项为 R667 dry 审计从待清理实体实读。任务书所述「急救包只有起点 1 个」与实测基线保留 2/1/2 存在出入，列入第 8 节 U4。
- 旧版问题定性：通用池角色不可控、随机步枪/弹药/药片受导演过滤、医疗与投掷无法审计；与 R655 其他四类基线问题同源（`r655_supply_balance_audit.md` §2）。

### 5.2 R667 现行设计（dry / formal 审计一致）

来源：`tool/lib/urban_supplies.mjs` L29–L58（7 站定义）；dry JSON `added_counts`；dry VMF 实查类别计数。

**保留（起点安全屋）**：`weapon_smg_spawn`、`weapon_pumpshotgun_spawn`、`weapon_pistol_spawn` 各 1 + 基线急救包 2/1/2。
**新增 14 件/图，7 站每站 2 件**：

| 站 | 目标 frac | 补给 |
|---|---:|---|
| 1 | 0.05 | 弹药 + 管雷 |
| 2 | 0.20 | 自动霰弹（真枪）+ 弹药 |
| 3 | 0.35 | 急救包 + 药片 |
| 4 | 0.50 | 猎枪（真枪）+ 弹药 |
| 5 | 0.65 | 急救包 + 燃烧瓶 |
| 6 | 0.80 | 肾上腺素 + 管雷 |
| 7 | 0.95 | 沙漠步枪（真枪）+ 弹药 |

**每图类别合计（VMF 实查）**：枪 6（起点 SMG/泵动/手枪 + T2 自动霰弹/猎枪/沙漠步枪）、弹药 4、急救包 4/3/4、短效治疗 2（药片 1 + 肾上腺素 1）、投掷 3（管雷 2 + 燃烧瓶 1）。

### 5.3 横向对比（每图口径）

| 指标 | R661 metro（`gameplay_audit_r661.json`） | R666 island/wheat（`outdoor_supply_audit_r666.json`） | R667 city（dry VMF 实查） |
|---|---:|---:|---:|
| 实装补给总数 | 23（开图可见 19 + 守点奖励模板 4） | 17（起点 4 + 路线 13） | 19 / 18 / 19 |
| 枪支 | 7（T1×2 + 手枪 1 + T2×4） | 6（起点 3 + T2 3） | 6（起点 3 + T2 3） |
| 弹药 | 6 | 4 | 4 |
| 急救包 | 4 | 3 | 4 / 3 / 4 |
| 短效治疗（药片/肾上腺素） | 3 | 2 | 2 |
| 投掷物 | 3（管雷 2 + 燃烧 1） | 2（管雷 1 + 燃烧 1） | 3（管雷 2 + 燃烧 1） |
| 通用随机点 `weapon_item_spawn` | 0 | 0 | 0 |
| 非 Must Exist 生成器 | 0 | 0（指定类 + 真枪） | 0（11 件 spawner 带 flag 2 + count=1；3 真枪豁免） |
| 512u 最大聚集 | 6（红线 ≤6） | 审计未记录 | **审计脚本暂无此指标（待补）** |
| 出生 600u 内占比 | 0.174（红线 ≤0.25） | 审计未记录 | **审计脚本暂无此指标（待补）** |
| 路线长度 | 审计未记录 | 审计未记录 | 4788.3 / 6979.1 / 7361.0u |
| 件数/1000u（按路线长） | 无路线长，不可比 | 无路线长，不可比 | 3.97 / 2.58 / 2.58 |

**量化判断**：
- 总量：R667 去重后 18–19 件，介于 R666 的 17 与 R661 的 23 之间，与城市长路线体量匹配，**总量不超标也不偏紧**。
- 品类：枪/弹药与 R666 持平；急救包与投掷对齐 R661；短效治疗 2 与 R666 持平、低于 R661 的 3。城市图路线长、交火面散，**建议实机重点看 c2/c3 中段（站 3–5，frac .35–.65）治疗与弹药续航**。
- 站间距：c1 约 581u/站，c2 约 939u/站，c3 约 996u/站。c2/c3 单站间隔接近 R666 室外长路线量级；若实机走图感到中段断档，优先在 frac .45–.60 区间补 1 个弹药/治疗站点，而不是在起点堆枪。
- 玩法层缺口：R661 有守点 16s 两波尸潮 + 一次性 4 件奖励、毒气伤害支路；R666 为纯路线布点。R667 目前与 R666 同型（纯路线 7 站），**暂无机关绑定的奖励补给**；这属 R656 玩法队列事项，补给脚本本身不阻塞。

### 5.4 枪械落地链路（R655 教训在 R667 的沿用情况）

- R655 r5 定型链路：真实武器实体（带 targetname）→ `point_template` 槽位 → `env_entity_maker` → `logic_auto.OnMapSpawn → ForceSpawn`（`r655_supply_balance_audit.md` §3.3、§4.4）。
- R667 dry VMF 实查：3 把 T2（`weapon_autoshotgun` / `weapon_hunting_rifle` / `weapon_rifle_desert`）为直接真实武器实体，**未检索到 `point_template` / `env_entity_maker` / `ForceSpawn`**；R666 island_c1 成品 VMF 同写法，且 R666 六图实机 console 复测与抓图门禁 6/6 通过（`r666_outdoor_supplies.md` §4.3–§4.4）。
- 结论：R667 沿用了 R666 的轻量链路而非 R655 r5 的模板链路；有 R666 实机先例，但 city 几何不同，**实机首屏/沿途须核验 3 把 T2 可见**（§7 实机验收项）。若首屏缺枪，再按 R655 r5 模板链路回修。

---

## 6. 可直接落地设计要点清单（勾选表）

> 分档：**PASS** = 满足即放行；**WARN** = 可进入下一步但需实机/复核确认；**FAIL** = 不满足应回修。阈值沿用 R661/R666 已验收口径。

### 6.1 数量与品类

- [ ] **PASS** 每图新增恰 14 件；类别与 `audit_urban_supply.py` `EXPECTED_ADDED` 全符：自动霰弹 1、猎枪 1、沙漠步枪 1、弹药 4、管雷 2、燃烧瓶 1、药片 1、肾上腺素 1、急救包 2。（来源：dry JSON `added_counts`）
- [ ] **PASS** 保留起点 3 枪（SMG/泵动/手枪）与基线急救包；保留类数量与 R659 基线一致，无增减。（来源：dry JSON `retained_counts`、审计脚本 L117–L126）
- [ ] **PASS** 旧随机池清零：`weapon_item_spawn=0`、`weapon_rifle_spawn=0`；同名新弹药/药片/急救由确定性补给复用。（来源：dry JSON `zero_checked`）
- [ ] **WARN** 短效治疗 2 件/图（药片 1 + 肾上腺素 1），低于 R661 的 3；长路线 c2/c3 实机若中段治疗断档，优先补短效治疗而非急救包。
- [ ] **WARN** 投掷 3 件/图（管雷 2 + 燃烧 1），无胆汁瓶；守点/尸潮手段是否足够，实机走图确认。

### 6.2 层级与节奏

- [ ] **PASS** T1/副武器只在起点；T2 时机：自动霰弹 frac .20、猎枪 .50、沙漠步枪 .95；起点 650u 内无 T2。（来源：`urban_supplies.mjs` L29–L58；stations[].frac）
- [ ] **PASS** 起终点各留约 650u 安全区：站点落在 `station_range.lo/hi` 内部，不压安全屋与换图触发区。（来源：`urban_supplies.mjs` L112–L118；gen.stats `station_range`）
- [ ] **WARN** c2/c3 站间距约 939/996u，长于 c1；实机确认中段无续航空白；必要时在 frac .45–.60 补 1 站。
- [ ] **PASS** 主路保底：7 站全部沿真实推进路线布点，不依赖钥匙房/机关/支路；跳支路仍可通关（对照 R661-01/R661-08）。

### 6.3 实体合法性

- [ ] **PASS** 11 件 spawner 类（弹药 4、急救 2、药片 1、肾上腺素 1、管雷 2、燃烧 1）全部 `spawnflags=2` 且 `count=1`；3 把真枪豁免标记检查。（来源：dry JSON `must_exist_checked=11`；审计脚本 L39–L46、L144–L149）
- [ ] **PASS** 全部新增点有合法 origin；落点 z = H(x,y)+8。（来源：审计脚本 L150–L151；`urban_supplies.mjs` L142）
- [ ] **PASS** 新增点距路线折线 ≤260u（实测 175.0u）。（来源：dry JSON `route_max_dist_u`；审计脚本 `MAX_ROUTE_DIST_U=260.0`）
- [ ] **PASS** 世界刷体/地形/灯光前缀与 R659 基线逐字节一致，本轮只改实体段。（来源：dry JSON `world_prefix_equal_to_baseline=true`）

### 6.4 分布与避让（现有脚本已覆盖 + 待补项）

- [ ] **PASS** 同站两件左右交替、离中线 85–190u；同点与已有补给 ≥120u。（来源：`urban_supplies.mjs` L127–L140）
- [ ] **待补** 512u 最大聚集 ≤6（R661 红线）：当前 R667 审计脚本无聚集指标，需补算。
- [ ] **待补** 出生 600u 内补给占比 ≤0.25（R661 红线）：当前脚本无此指标，需补算。
- [ ] **待补** 最近邻中位间距（R661 实测 48.0u），用于发现两点贴堆。
- [ ] **WARN** 兜底落点（`fallback=true`）需人工复核：不压建筑/道具、第三层 `offset=0` 不堵车道中线（§7-H）。

### 6.5 链路与可见性

- [ ] **WARN** 3 把 T2 为直接真实实体、无模板 ForceSpawn；实机首屏与沿途确认可见，缺枪再按 R655 r5 模板链路回修。
- [ ] **待补** 几何净空/支撑探针：参照 R661 `r661_metro_gameplay_probe.py`，核对补给支撑、净空、不穿实体（R667 目前仅有路线二维距离，无三维净空复核）。

---

## 7. 对 R667 的核对建议（逐条：检查项 / 判定阈值 / 证据路径 / 现有字段）

> 本轮只描述静态审计与建议思路，不改脚本、不跑生成/编译/游戏。命令均为只读；正式执行由主代理在 R667 后续批次安排。

### 7.1 静态审计项（可复跑）

| # | 检查项 | 判定阈值 / 口径 | 证据路径 | 现有 dry 数据字段（现在就能看到） |
|---|---|---|---|---|
| A1 | 新增数量与类别 | 恰 14 件；类别 = `EXPECTED_ADDED` 全符；无设计外类 | `audit_urban_supply.py` L26–L36、L152–L159；dry JSON | `added_count=14`；`added_counts` |
| A2 | 保留类数量守恒 | 起点 3 枪 + 基线急救包不增不减；新增急救包按 flag 2 识别 | 审计脚本 L117–L126、L160–L163；dry JSON | `retained_counts`；对照基线 VMF |
| A3 | 旧随机池清零 | `weapon_item_spawn=0`、`weapon_rifle_spawn=0` | 审计脚本 L112–L115；dry JSON | `zero_checked` |
| A4 | Must Exist + count=1 | 11 件 MUST_EXIST 类全带 `spawnflags=2`、`count=1`；3 真枪豁免 | 审计脚本 L39–L46、L144–L149；dry JSON | `must_exist_checked=11` |
| A5 | 路线走廊距离 | 二维距路线折线 ≤260u（实测 175.0） | 审计脚本 L74–L90、L181–L184；dry JSON | `route_max_dist_u=175.0` |
| A6 | 站点 frac 单调与偏移 | 7 站沿路线 frac 严格递增；`nearestWalkableFrac` 偏移后不与邻站挤堆 | `urban_supplies.mjs` L242–L253；gen.stats | `stations[].frac`、`stations[].frac_shift`（见 H1） |
| A7 | 兜底点合规 | fallback 点不压建筑/道具；`offset=0` 第三层不堵车道 | `urban_supplies.mjs` L163–L192；gen.stats | `stations[].fallback`、`offset`、`along` |
| A8 | 缺失站点 | `missing_count=0`；无 `route_missing` / `no_free_spot` | `urban_supplies.mjs` L261–L276；gen.stats | `missing_count`、`missing[]` |
| A9 | 世界前缀一致 | entity 之前的 world/visgroups/versioninfo 与基线逐字节一致 | 审计脚本 L93–L96、L186–L190；dry JSON | `world_prefix_equal_to_baseline=true` |
| A10 | 路线起点判定 | 推进起点取离出生安全屋最近路点；三图 `route_start_idx=1` | 审计脚本 L166–L176；dry JSON | `route_start_idx=1` |

### 7.2 需要补充的审计字段 / 脚本思路（只描述，不改代码）

| # | 建议新增字段 | 算法思路（只读解析 VMF + sidecar） | 对照口径 |
|---|---|---|---|
| B1 | `cluster_512_max_supplies` | 对全部补给点两两算二维距离，512u 窗口内最大件数 | R661 `cluster_512_max_supplies`，红线 ≤6（`gameplay_audit_r661.json` 实测 6） |
| B2 | `spawn_600_all_share` / `spawn_600_firearms_share` | 以 `spawn` 点为圆心 600u 内补给件数 / 总件数；枪械单列 | R661 红线 ≤0.25（实测 0.174） |
| B3 | `nearest_neighbor_median_xy` | 每点到最近邻补给二维距离的中位数 | R661 实测 48.0u |
| B4 | `fallback_count` / `road_center_fallback_count` | 统计 `fallback=true` 件数、`offset=0` 件数；后者单列告警 | `urbanSupplyPlan.stations[]` |
| B5 | 层级时序检查 | 起点 650u 内不得出现 T2；T2 站位 frac 随站号递增 | R661-04；§6.2 |
| B6 | z 支撑/净空标记 | 复用 R661 探针思路：落点下方支撑、头顶净空、不与实体 AABB 重叠 | R661 `gameplay_geo_probe_r661.json`（`supply_support_bad=0`、`supply_clearance_bad=0`） |
| B7 | 基线急救包守恒明细 | 输出「旧急救包数 / 新增 flag2 急救包 / 总数」三列，消除审计 retained 桶重复计数 | 本报告 §1.2 口径问题 |
| B8 | 密度与站间距 | 输出 `route_len`、件数/1000u、相邻站沿路线间距 | §5.3 计算口径 |

### 7.3 重点人工复核项（dry 数据已暴露的线索）

- **H1：frac 位移后是否挤堆**（city_c2）
  - 站 4（猎枪）`frac=0.4234`、`frac_shift=-0.08`（按 6979.1u 估算前移 ≈558u）；站 5（急救+燃烧）`frac=0.6895`、`frac_shift=+0.065`（后移 ≈454u）。
  - 核对：站 3→4→5 间距仍单调、无两点 <120u；站 4 未被挤到站 3 一侧。证据：`city_c2.gen.stats.json → urbanSupplyPlan.stations[]`。
- **H2：fallback 落点**（city_c3 站 2）
  - 自动霰弹与弹药 `fallback=true`，offset 0 / 120；第二层跳过了 `inBuilding` 检查（`urban_supplies.mjs` L167–L179）。核对两件落点不压建筑预留 AABB、不与沿街道具重叠；第三层 `offset=0` 兜底不堵车道中线。证据：`city_c3.gen.stats.json → urbanSupplyPlan.stations[].fallback/offset/along`。
- **H3：c2 药片落点**（`[1300.53, 222.97, 488.0]`）与同站急救包（`[1229.86, 117.28, 488.0]`）同站两件横向拉开 120u 级，核对不压墙面/路缘。证据：dry JSON `added_origins`。
- **H4：真枪可见性**：dry VMF 无模板链路；实机首屏/沿途核验 3 把 T2（§7.4）。

### 7.4 实机验收项（本轮不执行，仅列清单）

> 前置：启动前先读 `console.log` 尾部确认无新增报错；启动带 `-novid`；不做 `setpos` 取景（`PROJECT_LESSONS.md` §4）。

1. 三图加载级复测：`Missing Hiding Spot=0`、`Corrupt navigation=0`、无致命脚本/实体告警。
2. 起点安全屋可见 SMG/泵动/手枪与急救包；沿途 3 把 T2、4 弹药、2 急救、2 短效、3 投掷全部可拾取，无悬空/穿模/穿墙。
3. 走完整条主路线：补给不压触发区、门后、掩体几何；终点门前补给在换图触发区外可领。
4. 中段（站 3–5）续航体感：c2/c3 无明显弹药/治疗断档；尸潮/Tank 节点前最近补给可达。
5. 实拍拼板由人工 Read 目检（不只看日志亮度），确认枪体/医疗/投掷模型可见。

---

## 8. 不确定与未验证项

- **U1 官方战役逐关实体级数字**：本轮未拆包官方 BSP，未统计 No Mercy / Dead Center / The Passing 各关枪/弹药/急救/药片/投掷的确切件数与点位；§2 仅给出有 wiki/攻略来源的设计惯例与安全屋锚点。需要实体级数字时，另起一轮只读解析官方 BSP 实体表。
- **U2 导演物品投放冷却/刷新时序**：导演在何种条件下刷新已拾取物品、物品投放的间隔与人数补偿规则，本轮未取得权威可引用来源，报告未写具体数值。
- **U3 Steam 社区讨论原始链接**：「Custom map cliches to avoid?」（2024-11-21）本机 DNS 无法解析短链镜像，原始 `steamcommunity.com/app/.../discussions` 线程 ID 未能恢复；§4.1/§4.2 两条经验（T2 后置、安全屋必放医疗包）依据搜索快照转述，引用前建议在可联网环境核对原帖。
- **U4 旧 city 基线急救包数量**：任务书口径为「急救包只有起点 1 个」，R667 dry `retained_by_class.first_aid` 实测为 2/1/2；两者差异原因（旧版关卡奖励房急救包 vs 起点）未在本轮日志中定位，报告按实测 2/1/2 引用。
- **U5 R661/R666 路线长度缺失**：两份审计 JSON 均未记录 `route_len`，件数/1000u 密度只能对 R667 计算；跨战役密度对比本轮不可得，不做推断。
- **U6 R667 真枪链路**：直接真实实体 + 无模板 ForceSpawn 有 R666 六图实机通过先例，但 city 几何与室外图不同；R667 尚未做实机首屏/沿途可见性核验，结论以 §7.4 实机验收为准。
- **U7 官方安全屋清单**：Neoseeker Hard Rain 一条本机抓取被合规拦截，仅搜索快照可见；件数为社区攻略记录，非实体拆包。
- **U8 第三方图经验样本**：§4 好评/踩坑依据为 Mapcore 线程与 GameMaps 评测快照，样本量有限；「补给密度区间」这类定量结论未取得权威统计，报告只给方向性建议。

---

## 9. 来源清单

### 9.1 外部来源（URL，访问日期 2026-12-28）

| 编号 | 标题 | URL | 采信要点 |
|---|---|---|---|
| E1 | Valve VDC — L4D2 Level Design/Weapon and Item Spawning | https://developer.valvesoftware.com/wiki/L4D2_Level_Design/Weapon_and_Item_Spawning | 导演随机挑生成点、有时不刷；指定类生成器导演不决定；T1/T2 层级限定；安全屋武器相对 info_landmark 继承 |
| E2 | Valve VDC — weapon_spawn | https://developer.valvesoftware.com/wiki/Weapon_spawn | Must Exist flag 2；count=消失前最多发放次数；spawn_without_director；层级选择 |
| E3 | Valve VDC — weapon_item_spawn | https://developer.valvesoftware.com/w/index.php?title=Weapon_item_spawn | 布尔池随机；生成后转具体 `weapon_*_spawn`、targetname 不保留；Spawned Item Must Exist flag 2 |
| E4 | Valve VDC — info_map_parameters | https://developer.valvesoftware.com/wiki/Info_map_parameters_(Left_4_Dead_series) | 密度按 100 平方码（360×360u）；不对指定武器点生效；终局物品簇数；簇范围 50u/武器簇 100u |
| E5 | Valve VDC — List of L4D2 Cvars | https://developer.valvesoftware.com/w/index.php?title=List_of_L4D2_Cvars | 各类 `director_*_density` 默认 6.48、手枪 4；`director_solve_item_density`；`director_convert_pills` 阈值 |
| E6 | Valve VDC — List of L4D2 Entities | https://developer.valvesoftware.com/wiki/List_of_L4D2_Entities | 各 `weapon_*_spawn` 实体职责；`weapon_item_spawn` 为随机物品点 |
| E7 | L4D Wiki — Developer Commentary (L4D2) | https://left4dead.miraheze.org/wiki/Developer_Commentary_(Left_4_Dead_2) | L4D1 单件布置由导演挑实例；L4D2 改 `weapon_item_spawn`，导演决定是否刷与品类 |
| E8 | L4D Wiki — Healing items | https://left4dead.miraheze.org/wiki/Healing_Items | 急救包安全屋/终局必出；导演按低血状态补包；全队受伤一站最多 3 包；药片 50 临时生命；肾上腺素 25 临时 + 15s 增益；除颤约 1/关 |
| E9 | Super Cheats — Dead Center Safe House #2 | https://www.supercheats.com/guides/left-4-dead-2/dead-center-safe-house-2/ | 中段枪店为武器/医疗/瞄具奖励点 |
| E10 | Neoseeker — No Mercy Walkthrough | https://www.neoseeker.com/left-4-dead/faqs/224656-d.html | 安全屋清单锚点（SMG/泵动/4 急救/弹药堆），社区攻略口径 |
| E11 | GameMaps 评测 #2597 | https://www.gamemaps.com/details/reviews/2597 | 踩坑：补给不足、悬空补给、尸潮/Tank 与补给比例失衡 |
| E12 | GameMaps 用户评测（好评案例） | https://www.gamemaps.com/profile/972698/guides | 好评战役以医疗/弹药/武器充足为优点 |
| E13 | Mapcore — [L4D2] Drop Dead Gorges beta | https://www.mapcore.org/topic/14531-l4d2-drop-dead-gorges-beta/ | 快/危险/少物资 与 慢/安全/多物资 的路线取舍；物资分路线布置 |
| E14 | Drexel 托管 — Mike Booth GDC 2009 演讲记录（AI Director） | https://www.cs.drexel.edu/~santi/teaching/2012/CS680/papers/11%20Secrets%20about%20LEFT%204%20DEAD%E2%80%99s%20AI%20Director%20and%20its%20Procedural%20Zombie%20Population%20%7C%20AiGameDev.com.pdf | 导演为生成 + 过滤双层架构；普通感染按间隔随机投放（旁证，非物品投放规则） |
| E15 | Valve VDC — Left 4 Dead 2.fgd | https://developer.valvesoftware.com/wiki/Left_4_Dead_2.fgd | 实体基类与 flag 定义入口；本机 FGD 行号见 §3.3 |
| E16 | Steam 社区讨论「Custom map cliches to avoid?」（2024-11-21） | 原始线程 ID 本机未能恢复（短链镜像不可解析，见 U3） | 经验：安全屋必放医疗包；T2 后置；补给不要过多或过少；勿堆 Tank |

### 9.2 本机文件路径（只读证据）

| 用途 | 路径 |
|---|---|
| R655 四类 12 图物资审计与回修链 | `D:\L4D2_Work\repo\reports\r655_supply_balance_audit.md`（§0 结论、§1.3 对比表、§1.4 口径、§2 基线问题、§3 修复、§4 回修链、§10.4 最终计数） |
| R661 metro 平衡报告 | `D:\L4D2_Work\repo\reports\r661_metro_gameplay_balance.md`（§2 规则、§4.2 审计数字） |
| R661 规则来源表 | `D:\L4D2_Work\repo\reports\r661_metro_gameplay_rules_sources.md`（S1–S8、R661-01–10） |
| R666 室外确定性补给报告 | `D:\L4D2_Work\repo\reports\r666_outdoor_supplies.md`（§2 17 件设计、§4 验收） |
| R667 补给计划源码 | `D:\L4D2_Work\repo\tool\lib\urban_supplies.mjs`（DROP/KEEP 类 L12–L25；7 站 L29–L58；落点搜索 L120–L194；统计输出 L300–L323） |
| R666 参考实现 | `D:\L4D2_Work\repo\tool\lib\outdoor_supplies.mjs`（6 站 L18–L44；落点 L115–L137） |
| R667 审计脚本 | `D:\L4D2_Work\_r667_work\audit_urban_supply.py`（类别期望 L26–L36；Must Exist 集合 L39–L46；路线距离 L74–L90；主流程 L99–L212） |
| R667 dry 审计结果 | `D:\L4D2_Work\_r667_work\logs\urban_supply_audit_r667_dry.json` |
| R667 formal VMF 审计结果 | `D:\L4D2_Work\_r667_work\logs\urban_supply_audit_r667_formal_vmf.json` |
| R667 站点 sidecar | `D:\L4D2_Work\_r667_work\dry_city\city_c{1,2,3}.gen.stats.json`（`urbanSupplyPlan`：removed/retained/added/stations/frac/frac_shift/fallback/offset/along/station_range） |
| R667 dry VMF 实查 | `D:\L4D2_Work\_r667_work\dry_city\city_c{1,2,3}.vmf` |
| R661 审计 JSON | `D:\L4D2_Work\_r661_work\logs\gameplay_audit_r661.json` |
| R666 审计 JSON | `D:\L4D2_Work\_r666_work\logs\outdoor_supply_audit_r666.json` |
| 历史硬坑 | `D:\L4D2_Work\autopilot\PROJECT_LESSONS.md`（§2 物资平衡、§3 生成/NAV 硬坑、§4 实机验收口径） |

---

### 信心指数

- 本报告内部数字与口径：**9/10**（全部来自本机实测文件；唯一需主代理复核的是 §1.2 去重口径与 U4 基线急救包数）。
- 外部机制结论（导演规则/Must Exist/密度）：**8/10**（Valve 官方 wiki 直引；导演内部冷却时序未取得来源，已列入 U2）。
- 官方战役逐关补给数量：**3/10**（未拆包，仅惯例与攻略锚点，见 U1）。
- 第三方经验定量阈值：**5/10**（社区评测样本，方向性参考，见 U8）。
