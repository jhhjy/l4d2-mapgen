# R668 highrise（高楼战役）垂直玩法节奏与补给平衡学习报告

- 日期：2026-12-28（本机 Windows / L4D2 精修自动巡航 · 强制学习线）
- 范围：highrise_c1 / highrise_c2 / highrise_c3（高楼战役三关）
- 边界：**只读研究**。未启动游戏、未编译、未运行生成器/构建脚本；未改仓库任何文件、未碰 `D:\L4D2_Work\autopilot` 与 gate 锁文件、未改 git；唯一交付文件即本报告（必要中间文件同目录）。
- 口径说明：highrise 与 city **共用 highrise 生成器类型与 `urban_supplies.mjs`**（源码 `tool/lib/urban_supplies.mjs` 第 1 行；`tool/coord2map.mjs` 接入点）。R668 重建在制产物位于 `D:\L4D2_Work\_r668_work\out_r668\highrise\`；`final_packages\highrise_campaign.vpk` 仍为 R665 旧包（383,463,426 B，2026-12-28 15:57:16，来源：R665 报告与任务书核对）。本报告所有结论基于在制 VMF / `.gen.stats.json` 静态口径，终局验收以重建后 NAV / console / 实机走图为准。

---

## 1. 来源清单

### 1.1 外部来源（URL + 访问日期 2026-12-28）

| 编号 | 来源 | URL | 本报告采用的口径 |
|---|---|---|---|
| E1 | VDC《L4D2 Level Design / Weapon and Item Spawning》 | https://developer.valvesoftware.com/wiki/L4D2_Level_Design/Weapon_and_Item_Spawning | `weapon_spawn` / `weapon_item_spawn` 由导演按密度挑点、有时不刷；指定类武器/物品生成器导演不决定是否生成；起点安全屋武器随关继承（`info_landmark`）。 |
| E2 | VDC《info_map_parameters (Left 4 Dead series)》 | https://developer.valvesoftware.com/wiki/Info_map_parameters_(Left_4_Dead_series) | 物品密度按 100 平方码（360×360u 立方）计算；`director_*_density` 默认 6.48（手枪 4）；`director_finale_item_cluster_count` 默认 3；`director_item_cluster_range=50`；`director_weapon_cluster_range=100`；密度不作用于指定武器生成点。 |
| E3 | VDC《weapon_item_spawn》 | https://developer.valvesoftware.com/wiki/Weapon_item_spawn | item 类别布尔：item1 弹药堆、item2 急救包、item3 燃烧瓶、item4 药片、item5 管雷、item6 氧气罐、item7 丙烷罐、item8 汽油罐、item11 肾上腺素、item12 除颤器、item13 胆汁瓶。 |
| E4 | VDC《List of L4D2 Entities》 | https://developer.valvesoftware.com/wiki/List_of_L4D_2_Entities | `weapon_item_spawn` 为随机物品点；`weapon_m60_spawn` / `weapon_mp5_spawn` / `weapon_silenced_spawn` / `weapon_awp_spawn` 等为指定生成器口径。 |
| E5 | L4D Wiki《Healing Items》（miraheze） | https://left4dead.miraheze.org/wiki/Healing_Items | FAK 恢复缺失生命 80%，使用 5s（肾上腺素下 3s）；药片 50 临时生命、约 3s 衰减 1 点；肾上腺素 25 临时生命 + 增益；安全屋/终局必出 FAK；全队受伤时急救柜同屏最多 3 包、第 4 件为药片或空。 |
| E6 | SMU Guildhall《Best Practices: Encouraging Player Use of Verticality in Level Design: Post-Mortem》 | https://scholar.smu.edu/cgi/viewcontent.cgi?article=1035&context=guildhall_leveldesign_etds | 敌人密度与远程压力是主动上行的主驱动；掩体成簇行为效果最强；补给拾取是较隐蔽的引导，**不应作为主要上行推力**。 |
| E7 | VDC《Left4dead2.fgd》（武器分级选择） | https://developer.valvesoftware.com/wiki/Left4dead2.fgd | T1/T2 主武器选择口径（`tier1_any` / `tier2_any`）；T2 含 AK-47 / Combat Rifle / M16 / SG552 / Auto Shotgun / Combat Shotgun / AWP / Hunting Rifle / Scout / Sniper（wiki 分级口径）。 |
| E8 | VDC《L4D2 Director Scripts》（AI Director 节奏与选项） | https://developer.valvesoftware.com/wiki/L4D2_Director_Scripts | 导演按自适应戏剧节奏（BUILD_UP → SUSTAIN_PEAK → RELAX）调控普通群 / 特感的刷新时机与方向；RELAX 段按幸存者沿流程前进的距离切换；导演脚本可经 `DirectorOptions` 调整刷新间隔、数量与出生方向（导演节奏口径；具体刷新 / 转化数值**未验证**）。 |
| E9 | DiVA《Dying Light's level design through the lens of player movement》 | https://www.diva-portal.org/smash/get/diva2:1767013/FULLTEXT01.pdf | 高度层间移动是关卡关键 traverse；安全区周边补给更密集（学术设计参考，非 L4D 实测）。 |

> 外部页面中带 “Todo / needs validation” 标记的数值，本报告已区分页面口径与实测口径；凡本机材料无法交叉验证的外部数字，均在第 5 节标注“未验证”。

### 1.2 本机文件（只读证据路径）

- 生成器 / 确定性补给实现：`D:\L4D2_Work\repo\tool\lib\urban_supplies.mjs`
- 塔楼 / 配景高层 / 通用升级结构：`D:\L4D2_Work\repo\tool\lib\city_tower.mjs`、`city_center.mjs`、`urban_upgrade.mjs`
- 历史报告：`D:\L4D2_Work\repo\reports\`
  - `r667_study_city_supply_balance.md`（R667 城市学习，含来源与量化口径）
  - `r655_supply_balance_audit.md`（旧基线审计）
  - `r667_city_supplies.md`、`r667_city_supplies_stats.json`（R667 实际结果与数据）
  - `r666_outdoor_supplies.md`、`r665_restore_fresh_nav.md`（相邻轮次背景）
  - `r564_city_design.md`（塔楼 8 层 + 天台设计口径）
- R668 在制产物：`D:\L4D2_Work\_r668_work\out_r668\highrise\highrise_c{1,2,3}.gen.stats.json`、`.json` sidecar、`.vmf` / `.bsp`；`D:\L4D2_Work\_r668_work\logs\*.log`；`D:\L4D2_Work\_r668_work\baseline_repo_c3b212e\reports\r148_campaign_highrise.json`
- 旧包（R665 旧包，只读）：`D:\L4D2_Work\_r665_work\stage\highrise\maps\highrise_c{1,2,3}.bsp` / `.nav`；`D:\L4D2_Work\_r665_work\logs\console_highrise_c{1,2,3}_r665.log`

---

## 2. 量化建议 / 红线

> 标注约定：**【已落地】**= R661/R667 已在审计脚本与实测中验证的红线；**【建议·待校准】**= 本报告基于本机结构事实与 R667 实测外推的工程建议，阈值未经实机校准，落地前需主代理裁定。

### 2.1 站点间距与聚集（沿用 R661/R667 已落地红线，R668 在制脚本已实现）

| 指标 | 红线 / 建议区间 | 依据来源 |
|---|---|---|
| 512u 窗口内补给聚集 | **≤6**【已落地】 | R667 city 实测 5 / 4 / 5（`r667_city_supplies.md` §2.4；`r667_city_supplies_stats.json`）；R668 `audit_extra_metrics_r668.py` 的 `cluster_512_max` 沿用。 |
| 出生点 600u 内补给占比 | **≤0.25**【已落地】；600u 内枪械单列统计 | R667 city 实测 4/19=0.2105、4/18=0.2222、4/19=0.2105（同上 §2.4）。 |
| 同站两件离路线中线 | 85–190u【已落地，代码口径】 | `urban_supplies.mjs` 落点搜索 `pref` / `offBase` 段。 |
| 与已有补给二维距离 | **≥120u**【已落地，代码 `tooClose` 阈值】 | `urban_supplies.mjs` `tooClose(x,y)`。 |
| 起终点安全区 | 各留 **650u**【已落地】 | `urban_supplies.mjs` `stationRange`。 |
| 站点距路线二维 | **≤260u**（设计目标 190 横 + 84 纵）【已落地】 | R667 city 实测最大 175u（`r667_city_supplies.md` §2.3）；审计脚本 `MAX_ROUTE_DIST_U=260.0`。 |
| 相邻站沿可行走路径间距 | 建议区间 **约 400–1200u**【建议·待校准】；中段 frac .35–.65 不得出现 **>1000u** 无补给段【建议·待校准】 | 外推自 R667 city 站间距 522.9–523.4u / 895.8–896.6u（`r667_city_supplies_stats.json` `station_gap_u`）与 R666 户外走廊 140u 口径（`r666_outdoor_supplies.md` §4.1）。 |

### 2.2 T2 武器 / 弹药 / 医疗 / 投掷物梯度

| 类别 | 每图数量与梯度 | 依据来源 |
|---|---|---|
| T2 真枪 | **3 把/图**：自动霰弹枪（`weapon_autoshotgun`，站2 frac .20）、猎枪（`weapon_hunting_rifle`，站4 frac .50）、沙漠步枪（`weapon_rifle_desert`，站7 frac .95）；T2 不在起点 650u 内；站位沿路线前/中/后递增【已落地】 | R667 方案 `urban_supplies.mjs` `STATIONS`；R667 city 实测 3 把/图（`r667_city_supplies.md` §2.2）。T2 分级口径见 E7。 |
| 弹药 | **4 份/图**【已落地】 | R667 方案 `STATIONS`；R667 city 实测 4/图。 |
| 急救包 | **2 个/图**【已落地】 | R667 方案 `STATIONS`；R667 city 实测 2/图。 |
| 短效治疗 | **2 份/图**：药片 1 + 肾上腺素 1【已落地】 | R667 方案 `STATIONS`；R667 city 实测药片 1、肾上腺素 1/图。 |
| 投掷物 | **3 件/图**：管雷 2 + 燃烧瓶 1【已落地】 | R667 方案 `STATIONS`；R667 city 实测管雷 2、燃烧瓶 1/图。 |
| 垂直段医疗放位 | 电梯厅 / 防火门后 / 楼梯厅作为过渡医疗点；天台终局前 1 段路线预留治疗；肾上腺素放终局前机动位【建议·待校准】 | E5 治疗节奏（FAK/药片/肾上腺素定位）+ E6 垂直引导原则。 |
| 投掷物分工 | 楼梯口 / 电梯厅封路优先燃烧瓶；群怪清场 / 开路用管雷【建议·待校准】 | E3 物品类别口径；R667 方案分工。 |
| 高度分布 | 塔内近距离交火段偏霰弹 / 近战；天台开阔段偏步枪 / 狙击【建议·待校准】 | E7 武器分级口径；设计建议，待实机校准。 |
| 终局簇 | 天台终局至少 **1 个物品簇**；导演终局簇默认 3（E2 `director_finale_item_cluster_count=3`）；静态确定性补给在天台 **≥2 件**（弹药 + 1 治疗/投掷），出口可达、视线可见【建议·待校准】 | E2 终局簇口径；本机天台结构见 `city_tower.mjs` 天台段。 |

### 2.3 垂直落差与层间过渡（highrise 专项，R668 现有脚本未覆盖）

| 指标 | 建议阈值 | 依据来源 |
|---|---|---|
| 标准层层高 | **144u**（F2 288–432、F3 432–576、F4 576–720、F5 720–864、F6 864–1008、F7 1008–1152、F8 1152–1296；F1 大堂挑高 0–288） | `city_tower.mjs` `FLOORS` 各层 `z0/z1`。 |
| 相邻站落差过渡 | 相邻补给站 z 落差 **>144u** 且路径需经楼梯 / 电梯时，中间层应补过渡点；落差 **>288u（两层）** 必须有中段补给【建议·待校准】 | 层高口径来自 `city_tower.mjs`；落差阈值为本报告外推。 |
| 电梯未停靠层 / 楼梯厅过渡 | 电梯未停靠层（2F / 5F / 7F，`ELEV_STOPS`）与剪刀楼梯厅，每经过一组垂直连通至少 **1 件**过渡物资（弹药 / 药片 / 投掷物），避免长段垂直通行无补给【建议·待校准】 | `city_tower.mjs` 电梯停靠层 / 楼梯出口层；E6 垂直引导。 |
| 塔内现有确定性补给 | 仅 F3 老板间门禁卡急救包（`city_tower.mjs` 第 1580–1584 行）；天台及其余楼层在 R667 方案下无确定性补给【已落地事实】 | `city_tower.mjs` 实体段。 |

### 2.4 高风险高回报点位与补给站点布置原则

| 原则 | 红线 / 建议 | 依据来源 |
|---|---|---|
| 风险回报点位可见性 | 天台、高层死角、跳台等奖励点位：补给须主路径视线可见；回收不需绕楼下楼；不压出生 600u；与主站间距落入 2.1 区间【建议·待校准】 | E6 风险回报 + E2 可见性口径。 |
| 奖励火力不压死角 | 奖励武器（T2）不放在需断后 / 攀爬的死角作为唯一火力；主路保底、探索房奖励【建议·待校准】 | R661 规则口径；E9 安全区周边密集口径。 |
| 避免出生点囤货 | 起点 600u 内补给占比与枪械单列（2.1）；安全屋 3 枪 + 1 急救包为保留基线【已落地】 | `urban_supplies.mjs` `KEEP_SUPPLY_CLASSES`。 |
| 回收成本评估 | 补给点到主路径二维距离 ≤260u；位于可行走 area 内、下方有支撑面（z 落差 <16u，无悬空）【建议·待校准】 | 代码落点口径 + NAV 可达性建议；阈值待 NAV / 实机核验。 |

### 2.5 实体合法性（沿用 R667 口径，R668 审计脚本已实现）

- 弹药 / 投掷物 / 药品 / 新增急救包等点实体生成器：`spawnflags=2`（Must Exist）+ `count=1`；3 把 T2 真枪为原生 `weapon_*` 实体，不写 `spawnflags/count`（`urban_supplies.mjs` 第 10–11 行；R668 `audit_urban_supply_r668.py` `MUST_EXIST_CLASSES`）。
- `origin` 合法、`z=H+8`；点实体不产生固体碰撞、不改变 NAV 拓扑（`urban_supplies.mjs` 第 9 行）。

### 2.6 highrise 与 city：结构差异对站点数量 / 组合 / 高度分布的影响（任务点 4）

- **现状**：R668 在制实现沿用 city 7 站 ×2=14 件、沿街面 2D 折线布点；塔内 8 层 + 天台未被站点覆盖（塔内仅 F3 门禁卡急救包）。
- **判断**：highrise 不应简单照搬 city 平面站点数；垂直段需在电梯厅 / 楼梯厅 / 天台补过渡点，站点总数可能高于 city；**但具体增量必须按 NAV 可行走路径与层间实测后定，本报告不拍固定数字**（依据 E6 垂直引导 + 本机结构事实；增量为待校准建议）。
- **组合差异**：塔内近距交火 + 天台开阔，医疗 / 投掷物在垂直段的放位比 city 沿街更关键；天台终局需独立物品簇（见 2.2 / 2.3）。
- **与 R667 城市方案对照**：R667 city 7 站 14 件为平面街道节奏；highrise 三关弧为「街区入口 → 楼群推进 → 天台终局」（`_r665_work\stage\highrise\missions\highrise.txt`），中段与终局的垂直权重更高；站点 frac 与层间落差需在第 4 节重采样时一并复核。

---

## 3. R668 highrise 三关可执行检查清单

> 下列清单逐条可勾选；注明检查对象、判定阈值、证据路径 / 命令、通过标准。仅描述核验口径，不改代码。R668 在制 `.gen.stats.json` 路径：`D:\L4D2_Work\_r668_work\out_r668\highrise\highrise_c{1,2,3}.gen.stats.json`。

### 3.1 highrise_c1（街区入口，route_len 4788.3，R668 在制）

**A. 实体计数与合法性**

- [ ] **A1 新增补给 14 件**：自动霰弹枪 / 猎枪 / 沙漠步枪各 1、弹药 4、急救 2、药片 1、肾上腺素 1、管雷 2、燃烧瓶 1。
  - 对象：`highrise_c1.gen.stats.json` `urbanSupplyPlan.added_by_class`；阈值：与 `EXPECTED_ADDED` 全匹配；通过：`added_count=14`、`missing_count=0`、分类计数全对。
- [ ] **A2 旧随机池清零**：`weapon_item_spawn` / `weapon_rifle_spawn` = 0；`weapon_ammo_spawn` / `weapon_pain_pills_spawn` 仅余确定性补给（`DROP_CLASSES`）。
  - 对象：同文件 `removed` 桶；通过：`FULLY_DROPPED` 两类为 0。
- [ ] **A3 保留基线**：起点 3 枪（SMG / 泵动 / 手枪）+ 原有急救包原样保留；R668 c1 `retained_by_class` = smg1 / pumpshotgun / pistol 各 1 + 急救包 2。
  - 对象：`retained_by_class`；通过：保留类数量与基线一致。
- [ ] **A4 Must Exist 标记**：6 类点实体生成器（弹药 / 管雷 / 燃烧瓶 / 药片 / 肾上腺素 / 急救包）`spawnflags=2`、`count=1`；3 真枪原生实体无此键。
  - 对象：VMF 实体段；审计脚本 `audit_urban_supply_r668.py`；通过：无缺标记 issue。
- [ ] **A5 实体 origin 合法**、`z=H+8`；无非法 origin。
  - 对象：`stations[].z`；通过：全部有限。

**B. 分布度量**

- [ ] **B1 512u 窗口最大聚集 ≤6**。对象：`audit_extra_metrics_r668.py` 输出 `cluster_512_max`；通过：≤6。
- [ ] **B2 出生点 600u 内补给占比 ≤0.25**；600u 内枪械单列。对象：`extra_metrics_r668.json` `spawn_600_count/share`；通过：≤0.25。
- [ ] **B3 最近邻二维间距中位数记录**（R667 city 实测 127.1u）；无 <120u 贴堆。对象：`nearest_neighbor_median_xy_u`；通过：无 <120u 对。
- [ ] **B4 站点沿路线间距**：站间距落入 400–1200u 建议区间；无 >1000u 中段空段。对象：`station_gap_u`；通过：相邻站间距区间内。
- [ ] **B5 站点距路线二维 ≤260u**（设计 190 横 + 84 纵）。对象：`station_range.route_max_dist_u` / 审计 `route_max_dist_u`；通过：≤260。

**C. 垂直覆盖（highrise 专项，现有脚本未覆盖，需人工 / 后续脚本核验）**

- [ ] **C1 电梯厅 / 楼梯厅 / 天台过渡补给**：逐楼层核对 F1–F8 / 天台补给落点；每段垂直连通至少 1 件过渡物资（弹药 / 药片 / 投掷物）【建议·待校准】。
  - 对象：VMF 实体 `origin` z 与楼层 z 区间；证据：`city_tower.mjs` `FLOORS` `z0/z1`；通过：垂直段无超长空段。
- [ ] **C2 天台终局物品簇**：天台 ≥2 件确定性补给（弹药 + 1 治疗 / 投掷），出口可达、视线可见、不悬空。对象：天台 area 内实体；通过：天台有补给且非悬空。
- [ ] **C3 层间落差**：相邻站 z 落差 >144u 处有中间层过渡点；>288u 处有中段补给。对象：`stations[].z` 对比；通过：无超长垂直空段（阈值待校准）。

**D. 路线与避让**

- [ ] **D1 落点避让**：站点在可玩区、建筑外、道具空位、不压已有补给；三层兜底 `fallback` 清单登记。对象：`stations[].fallback/offset/along`；通过：fallback 件数登记在案。
- [ ] **D2 不堵车道中线**：`offset=0` 中线落点单列。对象：`centerline_rows`；通过：中线件数登记。
- [ ] **D3 世界刷体前缀与基线逐字节一致**（只改实体段）。对象：`world_prefix_equal_to_baseline`；通过：True。

**E. NAV / console**

- [ ] **E1 NAV 连通性**：areas / 连通分量 / 主占比；Missing Hiding Spot=0、Corrupt navigation=0。对象：NAV 审计 JSON + console 日志（旧包基线；R668 重建后需复测）。
- [ ] **E2 console 无致命报错**（VScript / 实体缺失）；先读 console.log 预检再键控（用户规则）。对象：`_r668_work\logs` 编译 / 运行日志；通过：`console_bad=[]`。

### 3.2 highrise_c2（楼群推进，route_len 6979.1，R668 在制）

- 同 3.1 的 **A1–A5、B1–B5、D1–D3、E1–E2** 全套；阈值与证据同上（`highrise_c2.gen.stats.json` / `extra_metrics_r668.json`）。
- **专项 B4**：c2 已复现 R667 city 站点 4 / 5 frac 滑动（0.4234 shift −0.08、0.6895 shift +0.065）；站间距 286.1u / 1857.1u 为 2D 折线口径，须按第 4.1 节方法按真实可行走路线重采样复核。
- **专项 C1/C2**：楼群推进段楼梯厅 / 巷口过渡补给与垂直落差核验（同 c1 C1–C3）。

### 3.3 highrise_c3（天台终局，route_len 7361，R668 在制）

- 同 3.1 的 **A1–A5、B1–B5、D1–D3、E1–E2** 全套（`highrise_c3.gen.stats.json`）。
- **专项 A2 / D1**：c3 已复现 R667 city 站点 2 第二层兜底 `fallback=True`（自动霰弹枪 `(-25.53,104.48,471)` offset0；弹药 `(-125.78,170.43,471)` offset120）；须按第 4.2 节清单核查可达性 / 可见性 / 是否压广场刷体遮挡物。
- **专项 C2**：天台终局簇核验（终局关，天台补给 ≥2 件、出口可达、视线可见、不悬空）。
- **专项 B4**：终局前 1 段路线治疗预留；站点 frac 与天台 / 塔内落差复核。

---

## 4. 对 R667 遗留风险的核查建议

### 4.1 c2：route 折线穿 H 形中空区，站点 4 / 5 间距不均

**背景事实（来源）**：R667 city c2 站点 4 前滑 frac 0.4234（shift −0.08）、站点 5 后滑 frac 0.6895（shift +0.065）；示意折线站3→4 间距 286.1u、站4→5 间距 1857.1u，与实际步行绕行 H 形缺口不一致（`r667_city_supplies.md` §2.3；`r667_city_supplies_stats.json` `station_gap_u` / `station_fracs`）。R668 highrise c2 在制 `.gen.stats.json` 已复现同一 frac 滑动（0.4234 / −0.08、0.6895 / +0.065）。

**问题实质**：站点 frac 沿 2D 示意折线弧长定位，折线穿过不可玩 H 形中空；沿折线算出的间距不能代表可行走路径距离。

**核查办法（按真实可行走路线重采样）**：

1. **NAV 路径取样**：从 `.nav` 提取 area 中心与连通边，构建可行走图；起点 / 终点取安全屋 / 救援房区域中心；用最短可行走路径（沿 NAV area 边、3D 沿边）替代 2D 折线作为站点定位基准。
2. **弧长重算**：沿可行走路径重算累计弧长与 frac 落点；站点 frac 按路径弧长重新分配，而非 `routePts` 折线长度。
3. **判定阈值**：相邻站沿可行走路径间距落入 400–1200u 建议区间；站4→5 重采样后与相邻段间距比 **≤1.5**；不得再出现 1857.1u 量级无补给段；重采样落点若落在不可玩区，再走 `findSpot` 三层兜底并登记 `fallback`。
4. **验收口径**：审计脚本输出沿 NAV 路径的站间距表（含 3D 沿边距离）；无 <120u 贴堆；拐点不穿 H 形中空；人工核对 c2 站3→4→5 步行路径。

**证据路径 / 命令**：

- 数据：`highrise_c2.gen.stats.json` `urbanSupplyPlan.stations[].frac/frac_shift/offset/along`；`r667_city_supplies_stats.json` `station_gap_u`。
- 方法：解析 `highrise_c2.nav`（area 中心 + 连接边），路径距离沿 NAV 边计算；对照 `routePts` 2D 折线差值。
- 通过标准：重采样后站间距全部落入建议区间，H 形缺口段无站点落空。

### 4.2 c3：站点 2 两件落中心广场地面（fallback=2）

**背景事实（来源）**：R667 city c3 站点 2 触发第二层兜底 `fallback=2`，两件落中心广场地面：自动霰弹枪约 `(-25.5,104.5)`、弹药约 `(-125.8,170.4)`；`r667_city_supplies.md` 记 z=488，`r667_city_supplies_stats.json` `added_origins` 记 z=471.0（差异见第 5 节）。R668 highrise c3 在制 `.gen.stats.json` 复现 `fallback=True`：自动霰弹枪 `(-25.53,104.48,471)` offset0、弹药 `(-125.78,170.43,471)` offset120。第二层兜底跳过 `inBuilding` 检查，只查可玩区与道具占用。

**核查清单（可达性 / 可见性 / 避让）**：

1. **可达性（NAV 可行走）**
   - 两点须落在 NAV 可行走 area 内；到最近可行走路径 2D 距离 **≤64u**（建议阈值）；下方有支撑面、z 落差 **<16u**，无悬空 / 坠落。
   - 证据：`highrise_c3.nav` area 归属；`stations[].z`；通过：两点均在可行走 area 且有支撑。
2. **可见性**
   - 从主推进路径视线可达；不被楼体 / 道具 / 花池 / 车辆遮挡；视线探针（los_clear）从主路径到两点可见（建议阈值，待实机 / NAV 视线核验）。
   - 证据：sidecar `route` 主路径与两点视线关系；通过：主路径可见两点。
3. **避让（不压刷体 / 遮挡物）**
   - 不压中心广场铺砖预留 AABB / 道具 / 花池 / 车辆实体；offset=0 不堵广场车道中线；与已有补给二维 ≥120u。
   - 证据：VMF 实体段 AABB 与 `stations[].offset/along`；通过：无重叠、无堵中线。
4. **判定阈值与通过标准**
   - 任一项不达标：将落点改到广场边缘或相邻可行走区，重跑兜底并复测；记录新 `fallback` 与落点。
   - 验收：两件均可达、可见、不压刷体；`fallback` 清单登记在案。

**证据路径 / 命令**：

- 数据：`highrise_c3.gen.stats.json` `stations`（`cls/x/y/z/offset/along/fallback`）；`r667_city_supplies_stats.json` `added_origins`。
- 方法：解析 `highrise_c3.nav` 可行走 area 与路径；广场 AABB / 道具实体归属核对；视线探针。
- 通过标准：可达性 / 可见性 / 避让三项全过，不达标件改点复测。

---

## 5. 不确定项

1. **旧 highrise 基线口径**：旧基线 45/39/49 为 city/highrise **分组口径**（`r655_supply_balance_audit.md` §10.4），未能从现有文件拆分 highrise 单图旧基线；无 highrise 单独旧包实体实读计数。
2. **c3 站点 2 z 值不一致**：`r667_city_supplies.md` 记 488、`r667_city_supplies_stats.json` `added_origins` 记 471.0；R668 `.gen.stats.json` 记 471；差异来源未定位，需 VMF / BSP 实读复核。
3. **导演时序 / 转化率**：物品刷新 / 冷却 / 转化率时序无权威来源（药片转 FAK / 除颤阈值、刷新间隔）；本报告未引用具体数值，标**未验证**。原 E8 定性描述（“沿最短可行走路径安排遭遇”、“低血时在路线上补治疗、漏了再往前补”）已降级为**未验证**：其中“导演检测到幸存者低血时零星生成急救包直至恢复”由 E5 Healing Items 页面口径支撑；“漏了再往前补”“沿最短可行走路径安排遭遇”无来源，不在报告正文中作为结论使用。
4. **旧包实体未实读**：highrise 旧包 BSP 实体未拆包实读；旧随机池 / 真枪实际存量为报告转引 R655 / R667 口径；未做实机拾取走图。
5. **垂直强度曲线无实测**：层间战斗密度、层间节奏无实测；encounter / 特感分布未在本次静态材料中标注，需实机或 NAV encounter 标注后校准。
6. **外部页面数值待验证**：T2 武器清单、导演终局簇默认 3、密度 6.48 等取自 VDC / wiki 页面；wiki 页面标注部分数值需自行验证（Todo 标记），本报告已区分页面口径与实测口径。
7. **R668 在制状态**：在制产物尚未完成 NAV 重建与打包；本报告结论基于在制 VMF / `.gen.stats.json` 静态口径，终局验收以重建后 NAV / console / 实机走图为准。
8. **工程建议阈值未校准**：第 2.1 / 2.2 / 2.3 节中间带工程建议阈值（400–1200u、≤144u / ≤288u 落差、64u / 16u 可达性等）为本报告基于本机结构与 R667 实测外推，未经实机校准，落地前需主代理裁定。

---

## 6. 信心指数

**总体：6.5 / 10（待实机校准）。**

扣分理由：

1. 无实机走图 / NAV 重采样验证，间距与垂直落差阈值为静态外推（−1.5）。
2. highrise 旧包实体未实读，旧基线为分组口径转引（−1.0）。
3. c3 z 值内外文件不一致未定位（−0.5）。
4. 导演时序 / 转化率数值缺权威来源，相关结论只能定性（−0.5）。

强项：本机生成器 / 结构源码与 R667 / R668 在制 stats 已逐条核对；外部来源 URL 与访问日期齐备；红线区分了已落地阈值与待校准建议。
