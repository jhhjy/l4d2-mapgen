# R683：metro_c3 终局是否升级官方 `trigger_finale` 链——主题专项只读评估

- 日期：2026-12-29（R683，P2，只读学习/设计轮；**本轮不改图、不重打包、不实机**）
- 范围：仅评估 metro_c3 从旧 `finale_end_trigger → game_end(EndGame)` 升级为 city/highrise 已验证官方 `trigger_finale` 链的主题/动画/救援载具适配；卫星对象为 city_c3、highrise_c3。
- 证据边界：VMF/NAV 逐字节/逐实体只读解析 + 生成器与 L4D2 源码只读对照 + 引 R677/R679/R680/R681/R682 已实机验收数据；**本轮所有“升级后可工作”的结论均为静态推断，须 R684 实机验证**。

## 0. 结论（先给裁定）

**主代理裁定（2026-12-29）：评估通过（有条件升级），但否决“把城市官方链直接套到 metro_c3”。**

- **用户要求**：R683 只做 metro_c3 终局升级的只读评估/学习设计记录，不直接改图；给出改/不改的量化依据与风险。
- **主代理裁定**：metro_c3 应从旧链升级为官方 `trigger_finale` 链，但必须按地铁题材特化——**复用站厅既有列车 `metro_train_4_1` 作为救援载具，登车环带贴列车相邻站台（`TruckCheck` `[3850,2600,-760]–[4300,2838,-680]`，下称“列车侧环带”），`attr_rescue_vehicle` 用站台层专用范围（`[3862.5,2600,-760]–[4287.5,2838,-722.5]`，收窄 x 排除 2 个中心在环带外的 25u 小平地），`attr_finale_room` 用仅地面层 z（`[3658.77,2237.06,-772]–[4798.77,4037.06,-700]`）**；另起 **R684** 实施项，任何硬门槛不达标即回滚旧链，不发布半套链。
- **子代理建议的采纳/裁定**：只读学习线独立给出同一结论（升级官方链、复用列车、不改电梯/机关脚本）并提出“列车侧环带”（实测 25 区中心在内、15 个 -724 平地，BFS 从终点室 11–16 跳）与“先 B 后 C 两阶段”；**主代理裁定采纳列车侧环带为主方案**（BFS 更短、贴车厢、离房间零重叠），**不采纳单独先做 B 作为固定轮次**（B 仍是 `game_end` 硬切、无波次/outtro，违背质量优先；B 仅留作 R684 实施被阻塞时的止损/回滚过渡，且需另记录，不当作长期形态）。学习线报告个别计数（如 `info_survivor_rescue` city=0、trigger origin z≈-727.97）与主代理逐实体解析不一致处，以本报告实测为准并已在 §7 标注。
- **不选“不改（保留旧链）”的原因**：旧链只有 1 个 `trigger_multiple` 触碰即 `EndGame`，**没有终局波次、没有 Tank、没有 `env_outtro_stats` 结算**；正式版 metro_c3 实测只覆盖“触碰→Going to intermission”（R680 6/6 checks），与 city/highrise 的 4 波 + 2 Tank + outtro 83–85s（R679 4/4 探针 PASS）不是同一完成度。按“地图质量优先”不能停在旧链。
- **不选“直接套城市链”的原因**：按城市公式 `finFloorTop=-748` 生成救援区时，z 范围 `[-784,-749]` 只选中 **3 个轨床（-768）NAV 区、0 个站台平地**，必然失败（见 §3.3）；城市 `truck_nuke.mdl` 在室内地铁站厅题材错误；既有列车 `solid=0` 为非碰撞装饰，直接启用碰撞会改 NAV 拓扑（见 §3.1/§4.4）。
- **R684 交付前的 Go/No-Go 硬门槛**（详见 §6）：静态 `0x40` 非空且覆盖终点室/站厅地面层（≥160 区/平地≥95）、`0x8000` 命中 ≥15 个 `-724` 站台平地且平地中心全在 `TruckCheck` 环带内、旧链 4 实体清零、起点 `0x2880` 14 区保持；实机 normal+edge 两条探针 `REAL_USE_OK`/4 波/2 Tank/`VEHICLE_READY`/BOT 3/3 入环/`FINALE_WON`/`OUTRO_TICK` 83–85s/4 人 `ESCAPED:` 全过，且 c2→c3 转场仍 8/8。

**信心指数**：主题/几何静态适配 8.8/10；官方链源码硬要求 9.0/10；旧链现状与包哈希 10/10；升级后无需额外几何改造即可一次通过 7.0/10（**<7 边界：室内刷怪可见性/坡道入选/25u 门洞瓶颈/Nav 重生成与 BOT 路径需实机确认**）；总体 **8.4/10**。

## 1. 本轮做了什么、没做什么

**做了（全部只读）**

1. 解析当前最终 metro_c3 的 VMF/BSP/NAV（`D:\L4D2_Work\_r681_work\out_r681\metro\metro_c3.*`，与 `final_packages\metro_campaign.vpk` 同源；R682 审计 metro 0 缺陷）与 R682 后的 city_c3/highrise_c3（`D:\L4D2_Work\_r682_work\out_r682\{city,highrise}\*_c3.*`）对照。
2. 统计终局实体、NAV 属性位、终点室/站厅 z 分层、救援环带候选空间、BFS 连通、`func_nav_attribute_region` AABB 覆盖模拟与 `info_zombie_spawn` 覆盖（脚本 `_r683_work\compare_finale_r683.py`，结果 `_r683_work\logs\compare_finale_r683.json`）。
3. 检索生成器 `repo\tool\coord2map.mjs` 旧链/官方链分支与 metro 机关脚本，确认旧链清理面与耦合点。
4. 只读学习线 `o_0004rQEX5W3` 独立核对 `trigger_finale`/Director/NAV 残废/登车/结算源码（`_r683_study\source_finale_r683.md`、`data_compare_r683.json`、`r683_study_report.md`）。

**没做（明确边界）**

- 未改 `coord2map.mjs` / `build_type_campaign.ps1` / 任何 VMF/BSP/NAV/VPK / `final_packages` / `scripts`。
- 未启动游戏、未编译、未 nav_generate、未生成新图；未动门禁锁与 R682 产物。
- 未评审 wheat/island/bridge/maze 等其余旧链主题（超出 R683 范围）。

## 2. 现状 vs 官方链：量化对照

| 指标（实测解析） | metro_c3 当前（旧链） | city_c3 / highrise_c3（官方链） | 来源 |
|---|---:|---:|---|
| VMF 实体总数 | 534 | 1,943 | `compare_finale_r683.json` |
| `trigger_finale` / `game_end` / `env_outtro_stats` | 0 / 1 / 0 | 1 / 0 / 1 | 同上 |
| `func_nav_attribute_region` | 0 | 4（checkpoint/nomobs/finale/rescue） | 同上 |
| `info_survivor_position` / `info_survivor_rescue` | 4（仅起点站位）/ 3 | 8（4 起点 + 4 登车）/ 2 | 同上 |
| NAV 区域总数 | 1,773 | 6,955 | 同上 |
| `SPAWN_FINALE 0x40` / `SPAWN_RESCUE_VEHICLE 0x8000` 区数 | **0 / 0** | **243 / 9** | 同上 |
| 起点安全屋属性 | 14 区 `0x2880`（area14 等，x≈-1400,-1050） | 3 区 `0x880`（另 3 区 `0x2000`） | 同上 |
| 终点室 NAV 属性 | area12（325×325，z=-747.97）`spawn_attr=0`，仅 1 个邻接 area3799 | 终点屋取消 checkpoint/nomobs，由 `attr_finale_room` 覆盖 | 同上 |
| 旧/新链实体 | `finale_end_trigger`（trigger_multiple）`OnStartTouch→finale_game_end.EndGame`；`finale_endcmd` point_servercommand 无输出；`nav_flow_target` info_target（R681 补）；`info_landmark rescue_room` | `FinaleTrigger`（hamradio.mdl，StartDisabled=0）、`FinaleRelay`、`TruckCheck`、`FinaleBoardRelay`、`OuttroStats`、4 个 `info_survivor_position`、2 个新属性区；无 `info_changelevel` | 同上 + R677/R679 |
| 旧终局触发盒 | [4258.77,2837.06,-760]–[4858.77,3437.06,-368]，600×600×392，触碰即结算 | 终局战斗区/救援区/登车环带/结算链分层 | `inspect_finale_r683.json`、R679 |
| 已实机验收 | R680 `/r680_finale_smoke` 6/6 checks：触碰后 `Going to intermission...`（只有转场，无波次/Tank/outtro）；R681 仅走到 c3 到达，未走 c3 终局全程 | R679 4/4 探针 PASS：真实 +USE `REAL_USE_OK dt=1`、4 波、2 Tank、`VEHICLE_READY`、BOT 3/3 入环 6–7s、`FINALE_WON`、`OUTRO_TICK` 83–85s、`Start/FinishScenarioExit` 各 1、4 人 `ESCAPED:`；city_c3 真人碰撞走图 31.3s PASS | R679/R680/R681 报告 |

**结论解读**：metro_c3 的终局链缺口不是“少一个实体”，而是**整条官方战斗/登车/结算/NAV 属性链缺失**（`0x40/0x8000` 均为 0，实体 534 vs 1,943 也反映室内地铁壳体量小、缺少终局玩法层）。旧链唯一优势是简单且 R680 已验证“能离图”，但玩法完成度显著低于城市 c3。

## 3. metro 主题、动画、救援载具适配评估

### 3.1 终局站厅几何（实测）

- 生成元数据 hall4 范围：x `[3496.06, 5196.85]`，y `[2302.36, 3492.91]`，净尺寸 **1700.79 × 1190.55u**，顶棚 z≈-192；终点安全屋中心 `(4558.77, 3137.06)`，400×400，门 `checkpoint_entrance` 在 `(4530.77, 2945.06, -695.33)`，`returndelay=-1`。
- 站厅是多层室内空间（NAV 实测）：
  - **站台层 z=-724**：146 区、可走面积 1,060,937.5 u²（主战斗/走位层）；
  - **轨床层 z=-768**：10 区、78,125 u²；另有 -767/-766/-765…缓坡/台阶；
  - **终点室 z=-748**：area12（325×325）+ area3799（25×25 门内侧），共 2 区，`spawn_attr=0`，area12 仅与 3799 相连（**单门单出口**）；
  - 另有 -719/-721/-722 站台坡道、-677/-619/-611 等招牌/檐口小 area（不是地面）。
- 与城市“街道一层 + 终点屋”相比，metro 的关键差异是：**终点室比站台低 24u、比轨床高 20u；站台/轨床/坡道/檐口多个 z 层并存；室内顶棚只覆盖到 -192**。这直接决定属性区 z 不能照抄城市。

### 3.2 救援载具：复用既有地铁列车，不用卡车

metro_c3 当前有 98 个 `prop_dynamic`，其中站厅 4 号厅有已命名既有列车：

```text
classname prop_dynamic
targetname metro_train_4_1
model models/props_unique/subwaycar_all_onetexture.mdl
origin 4076.46 2897.64 -722   angles 0 0 0   solid 0   spawnflags 256
```

- 它距终点室中心水平 **538.47u**（Δx=-482.31，Δy=-239.42，Δz=+26），位于站厅既有轨道/站台构图内；`subwaycar` 模型已在 metro VPK 闭包内，**无需新增模型/材质/VPK 条目**。
- **模型实测包围盒（学习线从 DLC2 VPK 提取 `subwaycar_all_onetexture.mdl` 的 studiohdr）**：`512.63 × 119.17 × 158.37`（hull_min `[-256.36,-60,-2.09]`、hull_max `[256.27,59.17,156.28]`），按 origin `(4076.46,2897.64,-722)` 推出实际占据 **x 3820.1..4332.7、y 2837.6..2956.8、z -724.1..-565.6**，底面对齐站台面 `-724`，正好压在站台/轨床分界上。列车侧登车环带必须贴 `y≤2838`（见 §3.3），不能把站台侧的 400u 深度浪费在车厢投影内部。
- **官方先例（学习线查 `_r677_study\official_finale_vmf_dump.txt:74-135`）**：DeadLine2 官方终局用**同一族地铁车厢**做救援载具（`func_tracktrain` + `path_track` 进站后停稳，`train_trigger`（entireteam=2）→ `FinaleEscapeForceSurvivorPositions`/`FinaleEscapeFinished`/`RollStatsCrawl`/4 个 `info_survivor_position`），证明“地铁车厢登车”在官方体系内是成熟范式；但本图沿用静止载具（避免移动压几何/埋地，R677 城市教训），只借其接线范式，不引入 `func_tracktrain`。
- **题材结论**：地铁站厅内由“救援卡车”破墙进入不合理；既有列车就是天然的地铁救援载具，且 R603 报告已记录“末站南月台可见车厢、压轨”。无需车辆驶入动画——城市官方链 R677 也删除了 `func_train/path_track`，使用静止 `TruckProp`；metro 沿用“列车已在站台”的静止载具语义，与城市“卡车已停在终点屋旁”一致；结算镜头由 `env_outtro_stats`/Director 负责，不依赖地图运镜（源码 S4）。
- **必须披露的差异**：城市 `TruckProp` 是 `solid=6`（有碰撞），metro `metro_train_4_1` 是 `solid=0`（纯装饰，无碰撞）。R684 建议**首次构建保持 `solid=0` 最小变量**（登车环带 15 个站台平地全在列车侧站台，不依赖进入车厢），实机通过后再评估把 `solid` 改 6 的独立小项；若直接改 6，会重排 NAV（轨床穿过车厢的 area 被裁掉），可能影响全图 BFS/隐藏点，必须单独验证，不能与终局升级混在同一次回归里。

### 3.3 救援环带：列车侧站台方案（主代理采纳，主方案）

**主方案（学习线提出、主代理复核采纳）**：紧贴既有列车站台侧（坐标 y 较小侧，`y 2600..2838`，恰好止于车厢包围盒 `y_min=2837.6` 边）放登车环带，覆盖列车全长 `x 3820.1..4332.7` 的站台面：

```text
TruckCheck（trigger_multiple）  bbox [3850, 2600, -760] – [4300, 2838, -680]   （450 × 238 × 80）
attr_rescue_vehicle（0x8000）   bbox [3862.5, 2600, -760] – [4287.5, 2838, -722.5]（425 × 238 × 37.5）
```

主代理只读复核（脚本 `_r683_work\verify_learning_ring_r683.py`，结果 `_r683_work\logs\verify_learning_ring_r683.json`）：

| 项 | 实测结果 |
|---|---|
| TruckCheck 环带内 NAV 中心 | **25 区**：15 个 `-724` 站台平地（109,375 u²）+ 4 个 `-722.5` + 2 个 `-721` + 4 个 `-719.5` 站台边缘/坡道；z 顶 -680 已排除 `-677` 上层檐口 10 区/`-611` 1 区 |
| `attr_rescue_vehicle`（收窄 x 后） | **21 区**：15 个 `-724` 平地（109,375 u²）+ 4 个 `-722.5` + 2 个 `-721`；**15 个平地中心全部落在 TruckCheck 环带内**（R679 教训：不得出现属性区平地中心在环带外） |
| area12 BFS 可达 | 15/15 平地全可达，**11–16 跳**（主代理先前测的 +y 侧西 360 环带为 28–34 跳，本方案约一半） |
| 与终点室关系 | 环带 x max 4300 < 终点室西墙 x=4400（间距 100u），y max 2838 < 房间 y_min=2975（间距 137u），**不碰 area12/房间任何区域** |
| 与上层关系 | z 顶 -680 低于上层 -677 层 3u，不会把楼上玩家计入“登车” |
| 面积对比 city 基线 | 15 平地/109,375 u² vs city 9 区/33,750 u²（3.24 倍，且 15 区全 BFS 可达） |
| 越界风险处置 | 学习线原始宽盒 `x 3850..4300` 会多选 2 个 25×25 小平地（id 3476 中心 x=3837.5、id 3752 中心 x=4312.5，中心在环带外 12.5u；宽盒 17 平地/110,625 u²）；**主代理把 attr x 收窄到 `[3862.5,4287.5]` 后正好排除这 2 区，保留 15 平地 + 6 坡道**（已复核，无需逐 area 白名单；若 R684 实机仍异常再回退静态白名单） |

**4 个 `info_survivor_position` 候选**：直接取环带内 4 个站台平地 NAV 中心，沿列车均匀分布（R684 按模型朝向/站位间距微调，z 预期 `center_z + 4 ≈ -720`）：area49 `(3925, 2625, -724)`、area452 `(3950, 2762.5, -724)`、area454 `(4200, 2762.5, -724)`、area38 `(4212.5, 2612.5, -724)`；四者均在 `TruckCheck` 环带和收窄属性区内，面积 200×200 / 50×75 / 50×75 / 225×225 u²。

**备选/淘汰扫描（主代理早先按城市 380×490 盒对终点室中心扫描，留作对照）**：

| 候选锚点 (tx,ty) | 环带内 NAV 区 | z=-724 平地数 / 面积 | area12 BFS 可达平地 | 评估 |
|---|---:|---:|---:|---|
| **列车侧环带（主方案，非对称 450×238）** | 25 | **15 / 109,375 u²** | 15/15（11–16 跳） | **采用**：贴车厢、15 平地全在环带内、BFS 最短、不碰房间 |
| 西 360（+y 侧备用）：`(4158.77, 3137.06)` | 35 | 9 / 110,000 u² | 9/9（28–34 跳） | 备选：距房间西墙 51.23u 安全，但 BFS 绕行较远（28–34 跳） |
| 东 360：`(4918.77, 3137.06)` | 38 | 14 / 59,062.5 u² | 14/14（14–18 跳） | 备选：近且 BFS 短，但东缘距 hall 东墙仅 87u，含较多边缘小 area |
| 南 360：`(4558.77, 2777.06)` | 33 | 6 / 26,875 u² | 6/6（9–10 跳） | 平地不足，不选 |
| 北 360：`(4558.77, 3497.06)` | 6 | 5 / 42,500 u² | 5/5（24–27 跳） | 被北墙切掉大半，不选 |
| 既有列车锚点：`(4076.46, 2897.64)` | 56 | 15 / 35,000 u² | 15/15（12–34 跳） | 同心盒跨轨床/站台，平地面积最分散，只作参考 |
| city_c3 基线（官方） | 33 | 9 / 33,750 u² | — | R679 4/4 PASS 的参照规模 |

**救援属性区 z 不可套城市公式（决定性依据）**：以主方案同 XY（及早先 ex-400 盒）模拟，城市公式 `finFloorTop=-748` 生成的 z 范围 `[-784,-749]` 只命中 **3 个 `-768` 轨床区、0 个站台平地**。主方案用站台层专用 z `[-760,-722.5]`，命中 21 区（15 平地 + 6 坡道，见上）；15 个平地全部是 `-724` 站台面，无轨床、无房间、无上层。

### 3.4 终局战斗区 `attr_finale_room`（0x40）模拟

**源码硬约束（学习线 `source_finale_r683.md`）**：H1 `trigger_finale` 必须带 `model`（`hamradio.mdl`），否则 `UTIL_Remove`（`finaletrigger.cpp:121-127`）；H2 非生存模式 +USE 开局要求**所有存活幸存者位于 `SPAWN_FINALE` NAV 区**（`finaletrigger.cpp:282-296`）；H6 登车名单由 `TruckCheck` 触发体的触碰幸存者提供；H7 必须经 `FinaleEscapeFinished` 推进到 `ESCAPE_VEHICLE_ESCAPED` 才算 `IsFinaleWon()`；H8 `0x8000` 是 BOT 找上车区的导航依据（`terrornav.cpp:3646-3656`）。metro 的 0x40 区必须覆盖终点室（radio 所在）及触发瞬间幸存者可能所在站位，本候选盒覆盖 hall4 从 x=3658.77 到东墙、南北整跨（hall 西缘仅 162u 未覆盖）。

候选 XY 用城市公式 `[ex-900, ey-900]–[ex+240, ey+900]` = `[3658.77,2237.06]–[4798.77,4037.06]`，覆盖终点室及 hall4 大部分站台/轨床（hall 西缘 3496→3659 留 162u 未覆盖，可接受）：

| z 范围 | 命中 NAV 区 | 平地数 | 说明 |
|---|---:|---:|---|
| `[-772, -172]`（城市 600 高） | 230 | 159 | 含 `-677/-674/-619/-611/-564` 招牌/檐口小 area 共 59 个（如 -677 45 个总 16,250 u²）；若 0x40 打上去可能让僵尸刷到高处檐口，不建议照抄 |
| `[-772, -700]`（metro 仅地面层） | 171 | 101 | 只保留 -768 轨床/-748 终点室/-724 站台/-719 坡道等地面层；候选区内 `info_zombie_spawn` **9/72** 个（城市对照 26/26，但 metro 总刷点更多） |

**建议**：R684 以 `[-772,-700]` 地面层变体起步，避免高处檐口；静态断言 `finale_0x40_count ≥ 160（平地≥95）`；实机若出现 `m_finaleSpawnSet` 为空/首波不出（R679 曾因终点屋残留 NO_MOBS/CHECKPOINT 导致 pend=50/cnt=0），再按“去掉终点屋 0x2000/0x800、扩 0x40 覆盖或加 info_zombie_spawn”排查，不盲扩顶棚。

### 3.5 动画、机关、结算兼容性

- **列车无移动/无 `scripted_sequence`/无 `func_tracktrain`/无 `path_track`**（metro_c3 实测均为 0）；官方链不需要载具运动实体（city 也 0），所以“动画适配”结论是：**复用静止列车 + 官方 Director 波次/Tank/结算，不做新的驶入动画**；R684 可后续低风险加“终局开始/放行”灯光或音效提示（可选，不列硬门槛）。
- **机关脚本**：`metro_gameplay.nut` 只监听 hub 的 `metro_mech_zone`（`R661_MetroThink`，halls 1–3 区域），与 hall4/终点室无实体接线；`metro_keyrelay_alley/control`、`metro_hub_elevator` 都在中段；升级不影响。`scripts\vscripts\urban_random.nut` 会随机锁 20% `prop_door_rotating/func_door` 并可能发 `PanicEvent`（25/55/85s）；它**不锁** `prop_door_rotating_checkpoint`（终点门），且 city R679 4/4 PASS 已在同类脚本下验证，风险低但 R684 探针要照常读 console 确认无脚本错误。
- **旧链实体清理**：`finale_end_trigger`、`finale_game_end`、`finale_endcmd`、`nav_flow_target` 无其他实体引用（VMF 引用检查只指向自身）；升级走官方分支时生成器自动不生成（`_clNeedFlowTarget` 条件含 `!opt.finaleRescue`；`!opt.finaleRescue` 旧链块跳过），无需手删；`nav_flow_target` 必须不存在，否则 `FindGoalArea()` 优先返回它（`terrornav.cpp:3384-3392`），会让 goal 停在 old 终点室而不是新终局/救援区。
- **终点门外通道瓶颈（学习线发现，R684 必须实测）**：终点室门外的过渡 area 仅 **25×25u**（中心约 `(4562.5, 2925, -757.97)`，z 为 -767.97→-747.97 坡道），而玩家碰撞直径约 **32u**；R681 实机走图靠单帧擦边通过。官方链要求全员先进入 0x40 区按 +USE、再全队走到列车侧环带，BOT/玩家都得反复经过该门；R684 实机走图与 BOT 入环探针必须把“终点室门内外往返”列为硬观察项。若证实卡门/卡 BOT，**不在本轮顺手改几何**，先把证据落报告，另立几何小项（扩门/改坡道）评估——避免把终局链和几何改动混在一起导致无法归因。
- **起点安全屋**：当前 metro_c3 起点 14 区 `0x2880` 是 R681 静态 NAV 补丁产物（VMF 无属性区）；R684 重建 c3 NAV 后必须保留 14 区 `0x2880`（R680/R681 口径），不能因引入官方 `attr_finale_room/attr_rescue_vehicle` 而丢失或擦边。

## 4. R684 推荐实施方案（若接受裁定）

**代码面（预计 `tool/coord2map.mjs` +约 150–220 行，`build_type_campaign.ps1` 小改；具体行数待实施）**

> 主代理裁定：R684 直接做正式方案 C（本 §4），不把学习线建议的“先 B（旧链止血）再 C”拆成固定轮次——B 仍是 `game_end` 硬切、无终局波次/outtro，不能算可玩性提升；仅当 C 在 R684 被静态/工具链硬阻塞时才用 B 作临时止损并明确记录“未完成”，随后继续 C。

1. 给 metro_c3 引入显式官方终局开关（例如 `--metro-official-finale` 或构建脚本对 metro 末关传 `--finale-rescue`），只在 `isRescue && opt.metro && !opt.island` 生效；`c1/c2` 已有下一关逻辑不受影响。
2. 新建 metro 专用终局分支（不复用城市 `truck_nuke` 分支）：保留 `metro_train_4_1` 为视觉载具（首次 `solid=0` 不变）；生成：
   - `trigger_finale` `FinaleTrigger`（`models/props/terror/hamradio.mdl`，origin `(4558.77,3137.06,-748)`，`type=0`，`spawnflags=0`，**显式 `StartDisabled=0`**）。origin z 由生成器 `_finFloorTop=floor(groundMin(ex,ey,200,200))+20` 预算，静态断言≈-748（R680 旧房顶 z0=-772、顶面 -748；学习线按“房间地面+20”推的 -727.97 与生成器口径不符，不采纳；R684 以生成器实算为准并断言模型底贴房间地面，不得悬空 20u）；
   - `FinaleRelay`（`FinaleEscapeStarted` 后 1s 发 `FinaleEscapeVehicleReadyForSurvivors` + `TruckCheck.Enable`，0s Kill `survivor_start_1..4`）；
   - `TruckCheck`（`trigger_multiple` 盒 **`[3850,2600,-760]–[4300,2838,-680]`**，`StartDisabled=1, spawnflags=1, wait=1, entireteam=2, allowincap=0, allowghost=0`），`OnEntireTeamStartTouch → FinaleTrigger.FinaleEscapeForceSurvivorPositions`（R679 G4，0s）**且** `→ FinaleBoardRelay.Trigger`（0s）；
   - `FinaleBoardRelay`（仅留 2.5s `FinaleEscapeFinished` + 12.5s `RollStatsCrawl`）；
   - 4 个无名 `info_survivor_position`（Order 1..4，面向列车，候选取 §3.3 环带内 4 个站台平地中心：`(3925,2625,-720)`、`(3950,2762.5,-720)`、`(4200,2762.5,-720)`、`(4212.5,2612.5,-720)`，R684 按实际站位/间距定稿）；
   - `env_outtro_stats` `OuttroStats`（origin 同终局室）、`logic_auto` 延迟 1s `attr_finale_room.ApplyNavAttributes`/`attr_rescue_vehicle.ApplyNavAttributes`；
   - `attr_finale_room`（spawnflags 64，§3.4 的 `[3658.77,2237.06,-772]–[4798.77,4037.06,-700]`）与 `attr_rescue_vehicle`（spawnflags 32768，§3.3 的 **`[3862.5,2600,-760]–[4287.5,2838,-722.5]`**，收窄 x 后 15 平地中心全在环带内）；不得包含终点室 area12 作为 0x8000（救援盒 x max 4287.5 < room 西墙 4400，间距 112.5u）。
3. 旧链 4 实体（`finale_end_trigger`/`finale_game_end`/`finale_endcmd`/`nav_flow_target`）由分支跳过自动清零；保留 `info_landmark rescue_room`、`checkpoint_landmark`、终点门 `checkpoint_entrance`（`returndelay=-1`）；保留 metro `metro_gameplay`/elevator/keydoor 全部不动。
4. `logic_auto`/`FinaleRelay`/`TruckCheck` 命名与 city R677/R679 保持一致，便于复用 `r679_finale_flow_probe.py` 探针模板（只需改地图名/坐标断言）。
5. NAV 后处理：首选“生成器输出带属性区 brush → 完整编译 c3 → nav_generate 重烘”的自然路径；若因时间/工具链必须走 post-patch，**优先直接改 `.nav` 的 spawn_attr 位（白名单）+ `PATCH_NAV` 对齐 BSP 大小（R682 `patch_all_r682.py:255-283` 同法）**，不要向已编译 BSP 追加 `func_nav_attribute_region` brush 实体（会重排 faces/models，违背 R682 只动 ENTITIES lump 的口径）。静态审计断言：`0x40 ≥160 区、其中 -724/-768/-748 等地面层平地 ≥95`；`0x8000` = 21 区（15 个 `-724` 平地 + 6 坡道：4 个 -722.5 + 2 个 -721），且 15 个平地中心全部在 TruckCheck 环带 `[3850..4300]×[2600..2838]` 内；终点室 area12 仅 `0x40`、不得带 `0x8000`；终点室区域 `0x2880/0x2000/0x800` 计数 0（起点 14 区 `0x2880` 保留）。若 6 个坡道导致 `GetRescueVehicleArea()` 选中坡道/BOT 不上车，采用 R681 同款静态白名单：只给 15 个 `-724` 平地打 `0x8000`（或移除运行时 region），重测 BOT/全队登车。
6. 打包与基线：只重建 metro_c3（若构建脚本强制全 3 图，须断言 c1/c2 VMF 与 R681 canonical 逐字节一致），metro VPK 重打并更新 `final_packages`（现 SHA `a716c5a8…c0bb7`，110,046,949 B）；其余 8 包不得变化；`README/SHA256SUMS` 更新，旧 metro 包备份 `_r684_work/original/`。

**实施验收（缺一不可）**

- 静态：`trigger_finale` 1、`env_outtro_stats` 1、旧链 4 实体 0、`info_changelevel` 0；`0x40`/`0x8000` 计数达标；4 个登车点落在 z=-724 平地且在 `TruckCheck` 内；`metro` 起点 `0x2880`=14 区；console 无 `NAV ERRORS`/`negative flow`/脚本错。
- 实机 normal + edge 两条探针（真实 +USE，非 `ForceFinaleStart` 绕过）：`REAL_USE_OK dt≤2s`、4 波、2 Tank、`VEHICLE_READY`、BOT 3/3 入环、normal save 4/遗留 0、`FINALE_WON`、`OUTRO_TICK` 83–85s（允许按测试负载 ±10s 合理波动但须给实测值）、`Start/FinishScenarioExit` 各 1、逐出 `ESCAPED:` 4 人。
- 回归：c2→c3 官方转场仍 8/8 checks（4 人/3 BOT/HP/武器继承）、c3 真实碰撞/键鼠至少走进终点室并完成一次真实 +USE 开终局（R679 城市同类 31.3s 标准）；metro c1/c2 未改则做 VMF/BSP 哈希不变断言，若改了则全套 3 图重跑。
- 失败回滚：两轮调参仍不达“0x8000≥15 个 -724 平地且中心全在环带 + 完整终局链 PASS”，回到当前旧链包 `a716c5a8…`，报告记录失败证据，不留半成品。

## 5. 风险矩阵

| ID | 风险 | 概率/影响 | 依据 | 缓解 |
|---|---|---|---|---|
| R1 | 照抄城市救援区 z，只打中 3 个轨床区，0 个站台平地 | 高/高（若直接套） | §3.3 模拟：[-784,-749] → 3 区全 -768 | 使用 metro 专用站台层 z [-760,-722.5] 且 x 收窄 [3862.5,4287.5]；静态断言 0x8000 21 区 = 15 个 -724 平地 + 6 坡道，平地中心全在环带内 |
| R2 | 终点室 area12 被 0x8000/其它区误覆盖，BOT 在房间内即判定上车 | 中/高 | R677 曾因 `attr_rescue_vehicle` 与终点屋 area189 重叠 1.41u 使 `ForceFinaleStart` 失效 | 救援盒 x max 4287.5、环带 x max 4300 均 < 终点室西墙 4400（间距 112.5/100u），环带 y max 2838 < 房间 y_min 2975（间距 137u），不碰 area12；静态断言 area12 `spawn_attr` 仅 0x40 |
| R3 | 室内 0x40 刷怪区不足/`m_finaleSpawnSet` 空，首波不出或无 Tank | 中/高 | R679 曾因 NO_MOBS/CHECKPOINT 覆盖使 pend=50/cnt=0；本图 0x40 地板 101 区、刷点 9 个，均需实机确认 | 起点用 z[-772,-700] 地面层；确保终点屋无 0x2000/0x800；探针打印 `m_finaleSpawnSet`/波次/Tank 日志；不足时扩 0x40 或加刷点 |
| R4 | 救援区误收 6 个坡道（4 个 -722.5 + 2 个 -721），`GetRescueVehicleArea()` 选到坡道/边缘 | 中/中 | §3.3 复核：21 区中 15 平地 + 6 坡道；15 平地中心全在环带；坡道未实机 | 先试区域方案；BOT 不进环/选点异常则回退 R681 静态白名单只标 15 个 `-724` 平地 |
| R5 | 终点室门外通道仅 25×25u（玩家直径约 32u，单门瓶颈；R681 单帧擦边），全员/3 BOT 需经此往返进入列车侧环带 | 中/高 | 学习线实测 area 3799 尺寸 25×25、z -767.97→-747.97；BFS 11–16 跳 | 实机走图+探针测 BOT 3/3 入环时间及门内外往返；不达标先记录证据，另立几何小项（扩门/修坡道），不在终局链同轮改几何 |
| R6 | `metro_train_4_1` 为 `solid=0` 装饰，玩家可穿模；若改 solid=6 需重排 NAV | 高/中 | VMF 实读 solid=0；city truck solid=6 | R684 首次保持 solid=0 最小变量并披露；solid=6 另立小项做 NAV/BFS 全量对比，若做则验收隐藏点/BFS/走图不回归 |
| R7 | 新属性区擦边污染门外/起点 NAV（R681 旧账）；若 post-patch 追加 BSP brush 实体还会重排 faces/models | 中/中 | R681 移除 metro 运行时 region 改静态打位；R682 只动 ENTITIES lump | 静态审计逐 area 对照白名单：0x40 仅落 hall 地面层、0x8000 仅落 15 平地+6 坡道；起点 14 区 `0x2880` 不得变；优先生成器完整编译+nav_generate，若必须 post-patch 则静态 `.nav` 打位（R682 同法）不追加 brush |
| R8 | `urban_random.nut` 随机锁门/额外 PanicEvent 干扰终局 | 低/低 | 锁 `prop_door_rotating`/`func_door`，不锁 `prop_door_rotating_checkpoint`；city R679 已 4/4 PASS | 探针照常读 console 脚本日志；不改脚本 |
| R9 | 重建 c3 影响 c2→c3 转场或 c1/c2 canonical | 中/中 | c3 VMF/BSP/NAV 变，VPK 重打 | 只改 c3 分支并断言 c1/c2 VMF/BSP/NAV 哈希不变；实机 c2→c3 转场回归 8/8；否则回滚 |
| R10 | 范围失控/为通过而放松验收（拆东墙补西墙） | 中/高 | 历史教训：质量优先 | 两轮上限；任一硬门槛不过回滚旧链包；不把 <7 项写成 PASS |
| R11 | 只改最终包/手工补丁、不改生成器，下次重生成 metro 回退旧链 | 中/高 | 当前 `coord2map.mjs` 对 metro 不强制 `finaleRescue`，官方分支按城市写 | 生成器新增 metro 官方终局分支 + 构建后静态断言 `trigger_finale=1/game_end=0`；不用手工改 VMF 当作交付 |

## 6. 为什么本轮不直接实施、以及何时进入 R684

- R683 是只读评估轮，用户明确“本轮仅出学习/设计记录”；按“先学后做”，先把硬要求、几何约束和失败模式固化成 R684 的验收清单。
- 学习线建议的“R684-1 旧链止血（B）→R684-2/R685 正式升级（C）”未被主代理采纳为固定轮次：R684 直接做正式 C；B 只在 C 被静态/工具链硬阻塞时作临时止损，须标注“未完成”并继续 C，不能把 B 当交付终点。
- R684 预计 1 个主实施轮（生成器改 + 编译 c3 + bake/nav + 2 条 flow 探针 + 1 条真实键鼠走图/开终局 + c2→c3 转场回归 + VPK/final_packages 更新 + 报告/提交/学习线）；若 nav 命中/坡道/路径（含 25u 门洞瓶颈）需要二次调参，允许最多 2 轮，超限回滚。
- 不进入 R684 的条件（任一）：本项目决定不再为 metro 单图投入 1–2 轮；或静态预演发现 0x40 地面区在 nav_generate 后 <120 区/刷点 <5；或 R684 两轮实机不过硬门槛。

## 7. 证据与可复核清单

- 量化 JSON：`D:\L4D2_Work\_r683_work\logs\compare_finale_r683.json`（三图 VMF/NAV/BSP 哈希、实体计数、NAV 分层、环带/属性区模拟、列车实体原文）；摘要 `compare_finale_r683_stdout.txt`。
- 初查日志：`_r683_work\logs\inspect_finale_r683.json`、`metro_c3_nav_summary.txt`、`metro_c3_ring_stats.txt`、`metro_c3_nav_near_end_raw.txt`、`metro_c3_candidates_entities.txt`、`metro_c3_logic_entities.txt`。
- 脚本：`D:\L4D2_Work\_r683_work\compare_finale_r683.py`、`inspect_finale_r683.py`。
- 只读学习线：`D:\L4D2_Work\_r683_study\source_finale_r683.md`（源码硬要求 H1–H9/S1–S8/U1–U6）、`data_compare_r683.json`、`data_compare_r683_summary.md`、`r683_study_report.md`；入库副本 `reports\r683_study_metro_c3_finale_learning.md`。
- 学习线补充事实与主代理复核：列车模型 bbox 512.63×119.17×158.37 / 占据 x 3820.1..4332.7、y 2837.6..2956.8、z -724.1..-565.6；DeadLine2 官方同族车厢终局范式（`_r677_study\official_finale_vmf_dump.txt:74-135`）；列车侧环带复核脚本 `_r683_work\verify_learning_ring_r683.py` 与结果 `_r683_work\logs\verify_learning_ring_r683.json`（TruckCheck 环带 25 中心=15 平地+4 -722.5+2 -721+4 -719.5；收窄 attr 盒 21 区=15 平地+6 坡道；BFS 11–16 跳；4 个登车候选）。
- 口径差异记录（不照抄学习线错误项）：① `info_survivor_rescue` city_c3/highrise_c3 主代理逐实体解析为 **2**（坐标 city `(4556.41,2949.11,491)`、`(4646.41,3089.11,491)`），学习线摘要表写 0 属漏计，以本报告为准；② trigger_finale origin 学习线写 z≈-727.97 系“房间地面+20”，按生成器 `_finFloorTop=groundMin+20`（R680 旧房顶 z0=-772→顶面 -748）应为 **-748**，R684 以生成器实算为准；③ 旧触发盒相交区学习线 25 / 主代理粗算 27 仅统计口径不同，不影响决策。
- 关键哈希：metro_c3 VMF `9328b4f1…a406`、NAV `38d215f5…1526`、BSP `c39f4569…9726`；city_c3 VMF `28922f9d…0347`、NAV `5d0539f4…d9b9`；highrise_c3 VMF `9e4547e7…e36c`、NAV `7a30dd05…b569`；当前 metro VPK `a716c5a8a5464d186f0458a4064f92c7a1eee16f90947c52b2d3a5de825c0bb7`（110,046,949 B，`final_packages\SHA256SUMS.txt`）。
- 前序实机基线：`reports\r679_finale_chain_completion.md`、`reports\r677_c3_official_finale_chain.md`、`reports\r680_metro_checkpoint_promotion.md`、`reports\r681_metro_checkpoint_realwalk.md`、`reports\r682_all_maps_checkpoint_audit.md`、`reports\r682_study_checkpoint_door_attr_chain.md`。

## 8. 低信心项与披露

- **升级后一次通过概率（7.0/10，<7 边界）**：本轮只读，未重生成 NAV/未实机；最大不确定项是室内 0x40 刷怪可见性、6 个坡道区被 0x8000 选中后的 BOT 目标选择、**终点室外 25×25u 门洞瓶颈（玩家直径约 32u）**、以及真实键鼠/3 BOT 走完“控制室 +USE → 4 波/2 Tank → 列车侧环带登车”的完整链。列车侧环带已把 BFS 从 28–34 跳缩到 11–16 跳，但门洞未实测，因此仍不把一次通过概率抬到 ≥7。已给出静态白名单（只标 15 平地）、门洞证据另立几何小项、两轮上限与回滚旧链，风险可控但不谎称“已验证”。
- 其余项均 ≥7：静态对照 9.5、主题/几何 8.8、源码硬要求 9.0、风险识别 8.6；**综合 8.4/10**（评估结论高信心；实施一次通过率低信心已加粗标注）。
