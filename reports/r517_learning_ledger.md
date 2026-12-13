# R517 学习验收台账

## 阻塞项（2026-12-13，裁定 31 挂顶）
- CHECKPOINT 未打通（覆盖率 0.0000%，根因=info_changelevel 点实体 AABB 未触发，改走数据驱动方案中）。
- NO_MOBS 未通过（待 func_nav_attribute_region 生成期打位 + 引擎重存证明）。
- P0 42 B 空网事故：**已恢复**（裁定 33 / 41）。恢复源 `.nav.bak-20261213-132311`（3,713,322 B / analyzed=1）→ 恢复副本 `D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav`（3,713,322 B / 3177 区 / 主分量 2774 / 24 块 / SHA256 `DA96F0E8352E61BB01A0BEA0150A5E0B942EA5DF8ABC202E4F3D1EE2413972E3`），回据 `reports\r517_c32_decision33_p0_receipt.md` P0.1 行 7–15。七个 42 B 残片（nav02–08）已归档留证不删：`D:\L4D2_Work\_r517\evidence\nav42b_20261213\nav42b_manifest.csv`。
- 引擎命令通道：**键控已废弃**（裁定 41）。`WScript.SendKeys` 走 `WM_KEYDOWN` 不被 Source 收；`SendInput` 焦点断言成立（FG=目标 hwnd=4457772）但每次返回 0 / `GetLastError=87`，扫描码与虚拟键两模式均 0/87，成因判为 x64 `INPUT` 结构封送，不修不复用（回据 `D:\L4D2_Work\_r517\reports\r517_c32_p02_engine_receipt_v3.md`）。**零键控为唯一生产通道**：`logic_auto` → `OnMapSpawn` → `point_servercommand` 已实证（`console.log` L206 `P0_B_PING2` / L207 `P0_B_PING`，`Unknown command`=0、FCVAR 拒绝=0，回据 `D:\L4D2_Work\_r517\reports\r517_p0_bypass_run.json`）。


更新：2026-12-11 17:55（UTC+8）
用法：每批结束追加一条；只写可核项，不写“感觉不错”。没有台账，不算过闸门。

## 模板

### 批次编号：

- 日期与耗时：
- 交付文件：
- 5 条规则中已落字段的条数：
- 反例 1 条：
- 图 1 张路径：
- 闸门 PASS/FAIL：
- 未过原因与回退点：

## 首批待填

### P1-1 桥址剖面 v2

- 日期与耗时：待填
- 交付文件：`reports\r517_bridge_site_section_v2.md`（待生成）
- 5 条规则中已落字段的条数：待填
- 反例 1 条：待填
- 图 1 张路径：待填
- 闸门 PASS/FAIL：待填
- 未过原因与回退点：待填

### P1-2 进桥序列图

- 日期与耗时：待填
- 交付文件：`reports\r517_bridge_approach_plan.md`（待生成）
- 5 条规则中已落字段的条数：待填
- 反例 1 条：待填
- 图 1 张路径：待填
- 闸门 PASS/FAIL：待填
- 未过原因与回退点：待填

### P4-1 桥的四值明度块

- 日期与耗时：待填
- 交付文件：`reports\r517_value_grammar.md`（待生成）
- 5 条规则中已落字段的条数：待填
- 反例 1 条：待填
- 图 1 张路径：待填
- 闸门 PASS/FAIL：待填
- 未过原因与回退点：待填

### P4-2 桥的材质板

- 日期与耗时：待填
- 交付文件：`reports\r517_material_boards_6.md`（待生成，桥部分先出）
- 5 条规则中已落字段的条数：待填
- 反例 1 条：待填
- 图 1 张路径：待填
- 闸门 PASS/FAIL：待填
- 未过原因与回退点：待填

## 第二批子代理（S1–S4，2026-12-11 17:10–17:33）

口径：四份笔记全部只读产出，未改 VMF、未编译、未启游戏；字段一律挂 `r517_learn_pcg_fields.md` 八组表，`world_type` / `skybox.*` / `nav.connectivity` 单列缺口字段；引道坡度全文只写「待测，0.04–0.09 待定」。

### S1 桥址与两岸（P1）

- 日期与耗时：2026-12-11，约 10 分钟（子代理挂钟 608s）
- 交付文件：`reports\r517_learn_bridge_site.md`（27,269 字节）
- 5 条规则中已落字段的条数：待核（笔记 §D 逐条给字段，主字段 `abutment.seat_z`）
- 反例 1 条：缺翼墙 → 桥台读成孤立墙垛
- 图 1 张路径：同文件 §B 进桥序列图（ASCII 平面 + 分段表）
- 闸门 PASS/FAIL：PASS（G1 坡脚落 z=0 / G2 桥台与引道同高 / G3 伸缩缝 2.4–9.4u / G4 三型 25·23·23 构件、各 8 条缺件读错 / G5 坡度只写待测）
- 未过原因与回退点：无；遗留常水位 `water_level_z` 无实测（回退点＝补实测水位）

### S2 六类场地语法（P2）

- 日期与耗时：2026-12-11，约 9 分钟（挂钟 547s）
- 交付文件：`reports\r517_learn_site_grammar.md`（39,981 字节）
- 5 条规则中已落字段的条数：5/5（§D.2 每类落 5–6 个八组表字段）
- 反例 1 条：island 纯色海面 → 读成贴图布 / 泳池
- 图 1 张路径：同文件 §B1 maze 场地剖面（ASCII + 构件表）
- 闸门 PASS/FAIL：PASS（六张剖面齐、岸线/围墙/路缘闭合无悬空层、主地标 spawn 可见、去 prop 可读型、字段全在八组表内）
- 未过原因与回退点：无；构件尺寸多为提案值（回退点＝Hammer 复测）

### S3 路线节奏与战斗空间（P3）

- 日期与耗时：2026-12-11，约 16 分钟（挂钟 989s）
- 交付文件：`reports\r517_learn_route_combat.md`（31,255 字节；P3 计划的 6 个拆分文件未建，全部并入本篇）
- 5 条规则中已落字段的条数：5/5（卡片全落 `route.*` / `room.*`）
- 反例 1 条：桥面一条直线 → 读成跑道不是桥
- 图 1 张路径：同文件 §3.1 节奏曲线（ASCII，横轴章节百分比、纵轴 0–8）
- 闸门 PASS/FAIL：G1/G2/G3/G4 PASS；G5 设计层 PASS、实测未做（本轮不编译）；G6 待用户确认
- 未过原因与回退点：2 条 pinch 绕行不成立待验——highrise P3 脚手架过道（绕行宽 56u < 单人下限）、metro P2 站台端头楼梯（绕行落在 NAV 通常不可走的轨道侧）；回退点＝Blockout 阶段先补绕行宽度或换 pinch 位置

### S4 语料与量化审计（P8）

- 日期与耗时：2026-12-11，约 15 分钟（挂钟 878s）
- 交付文件：`reports\r517_learn_corpus_audit.md`（31,262 字节）
- 5 条规则中已落字段的条数：待核（唯一达饱和规律的规律卡为通用层 G1）
- 反例 1 条：已给（见笔记 §C 规律卡）
- 图 1 张路径：同文件样本缺口表（ASCII/表）
- 闸门 PASS/FAIL：**FAIL**（唯一硬缺项＝样本饱和：六类全部未达 ≥4 图 × 3 段；其余子项 PASS：单源规律未进结论、数值带来源与口径、未下载、未编 BV）
- 未过原因与回退点：maze 参考图 0；wheat 仅 1 来源图；bridge 仅桥面段、无桥台/护坡；回退点＝补齐这三类样本后重跑本批

## 第三批子代理（S5–S7，2026-12-11 18:20–18:55）

### S5 建筑与结构语言（P5）

- 日期与耗时：2026-12-11，约 10 分钟（挂钟 584s）
- 交付文件：`reports\r517_learn_building_structure.md`（29,327 字节）
- 5 条规则中已落字段的条数：待核（主字段 `room.floor_type`；另登记缺口字段 `room.floor_height` / `room.bay_width` / `room.core_ratio`）
- 反例 1 条：无檐口无基座 → 高层读成"一摞抽屉"
- 图 1 张路径：同文件 §C 结构逻辑图（ASCII，承重/落地/成对/禁止分类）
- 闸门 PASS/FAIL：G1/G3/G4 PASS；G2 **部分不过**：highrise 39–52m 超 BDG 30m 越限已写理由；层高 ≥3m、开间 ≥6m **未挂 BDG**（逐字核对 README 与 `dataset_config.py` 后确认 `MIN/MAX_*` 是建筑整体包围盒，不是层高/开间），已按提案标注
- 未过原因与回退点：层高/开间无规范下限，回退点＝Hammer 实测标定后写死

### S6 路线口径裁定与 pinch 修复（P3）

- 日期与耗时：2026-12-11，约 7 分钟（挂钟 409s）
- 交付文件：`reports\r517_learn_route_resolution.md`（21,083 字节）
- 5 条规则中已落字段的条数：待核（结论落在 `route.segments` 单版本口径）
- 反例 1 条：两套 Single-File 长度并存 → 生成器按 ≤1200 切片，笔记①长段被腰斩、桥面读成断断续续短跑道
- 图 1 张路径：同文件裁定表/「冲突→结论」对照图（ASCII）
- 闸门 PASS/FAIL：G1 节点 PASS / G2 pinch PASS / G3 战斗 PASS / G4 字段 PASS；**G5 NAV FAIL**（本轮不编译，≥95% 与两处新绕行留 Validate 实测）；**G6 用户确认 FAIL**（`gates`/`exit_count` 去留、0–8 落库偏好、两处新绕行待拍板）
- 裁定结果：Single-File 长度 ≤1200u（建议 960–1184u）；宽度 96–160u；进入方向"任何房间 ≥2、crescendo ≥3"合并分档；intensity 落库 0–8 整数、内部归一 `n=I/8`
- 未过原因与回退点：G5/G6 属实测与用户裁定，回退点＝编译后 NAV 走查 + 用户拍板

### S7 语料补源（P8）

- 日期与耗时：2026-12-11，约 13 分钟（挂钟 766s）
- 交付文件：`reports\r517_learn_corpus_sources.md`（约 24 KB）
- 5 条规则中已落字段的条数：待核（主字段 `abutment.revetment_length_units`）
- 反例 1 条：拿只有桥面的图当桥台证据 → 桥台缺失问题被掩盖
- 图 1 张路径：同文件源清单结构图/样本覆盖图（ASCII）
- 闸门 PASS/FAIL：URL+许可+HEAD 齐全 PASS；maze ≥1 绿篱 + 1 温室 PASS；bridge ≥1 桥台落岸 PASS；**wheat ≥1 三方走图 FAIL**（本批只有三段组配候选，未冒充走图）
- 可用源数：maze 4 / wheat 5 / bridge 1（bridge 仅桥台落岸，翼墙与护坡未核到）
- 未过原因与回退点：wheat 无完整三方走图、bridge 翼墙/护坡未核，回退点＝下批补第二来源后重跑 S4

## 主代理自查产出（G-SCALE，2026-12-11 19:0x）

### G-SCALE 关卡尺度基线（官方 23 图 vs 本机 15 图）

- 日期与耗时：2026-12-11，主代理直接解析本机 BSP/VMF
- 交付文件：`reports\r517_learn_level_scale_baseline.md`（数据：`_r517\official_world_extent.csv`、`all15_extent.csv`、`official_route_entities.csv`、`official_map_extent.csv`；图 `_r517\scale_baseline_1211.png`）
- 5 条规则中已落字段的条数：5/5（`site.extent_m` 为新增缺口字段，已在 §5 给出五列）
- 反例 1 条：`all15_maze_c1/c2/c3` 90.7–94.6 × 97.5 m、Z 10.2–10.8 m，比官方最小图 `c1m1_hotel`（223.7×331.4 m）小一半以上
- 图 1 张路径：`_r517\scale_baseline_1211.png`
- 闸门 PASS/FAIL：**G-SCALE PASS**（数据可复现：官方 23 图 X 中位 340.2 m、Y 中位 322.1 m、面积中位 119,631 m²；本机 15 图中位 184.2 × 173.4 m、31,940 m²，为本机 = 官方 27%）
- 未过原因与回退点：无硬缺项；**缺口＝外接盒 ≠ 可走面积**（官方图含大量不可走背景山体/楼体，本机图接近实心可走区，比值可能高估也可能低估，未做 NAV/射线采样）
- 口径与限制：官方用 BSP `vertexes` 全顶点、本机用笔刷 `get_bbox()` 角点，二者**都取 1%–99% 分位裁剪**，**禁止与 min/max 混用**；skybox 未精确分离（`c2m4_barns` Z 394.8 m 为混入值，仅靠分位压制）
- 后续硬闸门：所有出图必须先过 `site.extent_m`（area ≥ 70,000 m²、x ≥ 224 m、y ≥ 119 m），不过直接重采样，不进 blockout

## 第四批子代理（S8–S10，2026-12-11 18:10 起）

### S8 桥梁工程尺寸实测（P1）

- 日期与耗时：2026-12-11，约 15 分钟（挂钟 876s）
- 交付文件：`reports\r517_learn_bridge_dimensions.md`（21.3 KB）
- 5 条规则中已落字段的条数：待核（主表 9 字段 + 附表 11 行，全部挂 `abutment.*` / `approach.*` / `shoreline.water_level_z`，未新开 `bridge.*`）
- 反例 1 条：见笔记（缺台座/搭接时桥台读成悬空墙垛一类）
- 图 1 张路径：同文件结构必需项对照图（ASCII）
- 闸门 PASS/FAIL：G1 每尺寸带「实测/类推/不可得」三态 **PASS**；G2 类推写依据 **PASS**；G3 `water_level_z` 只给测法与区间、全文无绝对 z **PASS**；G4 ≥3 处 FHWA 原文页直抄带页码（p69/p89/p184/p185）**PASS**；G7 不批量下载 **PASS**；G8 字段归口 **PASS**
- 直接结论：`abut_width` 384–640u = **类推**（桥面宽 564u 推）；`wing_wall_len` 128–320u、台身厚 ≥236.22u = **不可得**（FHWA/AISC 无条款，提案占位）；`approach_slope` 0.04–0.09 **非规范值**（FHWA ch3 §3.2 p29 只给 grade=Rise/Run 定义与 Fig3.3 算例百分号 +1.75%/−1%/±2%/−0.5%，非强制上限）；梁底净空只能给相对上界 `h ≤ H − c`
- 未过原因与回退点：AASHTO 绿皮书未读（Q2 标「未核」）；FHWA ch7/ch9/ch11/ch12 未展开；水位/埋深/台身厚/翼墙长无场地地勘；回退点＝补 AASHTO 与实桥图纸后复测

### S9 官方路线基线（P4/场地）

- 日期与耗时：2026-12-11，约 11 分钟（挂钟 681s）
- 交付文件：`reports\r517_learn_official_route_baseline.md`
- 5 条规则中已落字段的条数：待核；主字段 `route.node_spacing.path_len_u`（本轮全留空，未解析 NAV）
- 反例 1 条：见笔记（用双门门→门直线距 8856–17873u 冒充步行路径）
- 图 1 张路径：同文件节点链初排 ASCII
- 闸门 PASS/FAIL：G1 起点+检查点门并存的图 **13/24**（≥8 门槛 **PASS**）；三要素齐全（起点+门+finale）仅 **2 张**（`c2m5_concert`、`c5m5_bridge`）；G2「欧氏距离 ≠ 玩家路径长度 ≠ checkpoint 间距」明文 **PASS**；G3 不解析 NAV/不编译/不启游戏 **PASS**；G4 数值带 BSP 文件名+实体类名+CSV 行号 **PASS**；G5 三份 CSV 覆盖 24/24 无缺 **PASS**（缺 `c5m1_waterfront_sndscape` 的点名在尺度基线 md）；G6 包络三列取 `official_map_extent.csv` 的 `extent_x_u/extent_y_u`、1–99 分位、未与 `world_extent` 的 min/max 混用 **PASS**
- 未过原因与回退点：路径长度全缺（未解析 NAV）；齐全样本仅 2 张；包络为外接矩形投影非可走面积。回退点＝Validate 阶段解析 NAV 后回填 `path_len_u`

### S10 PCG 2D 原型（P6）

- 日期与耗时：2026-12-11，约 18 分钟（挂钟 1106s）
- 交付文件：`reports\r517_learn_pcg_prototype.md`；脚本 `tool\r517_pcg_prototype.py`（repo_heavy 下新建 tool 目录）；产物 `_r517\pcg_proto\pcg_seed_517001.json / 517002.json / 517003.json`
- 5 条规则中已落字段的条数：待核（落 `site.extent_m`、`route.route_nodes`、`route.node_role`、`route.segments`、`room.room_rect`、`landmark.landmark_main_pos`，未自造组名）
- 反例 1 条：不设拒绝记录 → 三关布局一样、只换了随机数标签
- 图 1 张路径：同笔记 §布局 ASCII（5 节点 + 3 pinch + 2 退路）
- 闸门 PASS/FAIL：G1 同 seed 复现 **PASS**（三 seed 两轮 SHA256 全一致）；G2 异 seed 布局不同 **PASS**（节点/地标/段长两两差值非零，非整体偏移）；G3 四约束均有拒绝记录且拒绝率>0 **PASS**（候选 110、拒绝 104、拒绝率 **94.5%**；C1×32（面积 27 / x<224 共 5）、C2×31、C3×26（P1/P2/P3 均被拒）、C4×14）；G4 不生成 VMF/不编译/不启游戏/不写 addons **PASS**；G5 `py -3` 跑通 **PASS**；G6 中文注释 65 行 **PASS**
- 未过原因与回退点：C1 的 `y<119` 子支本次 0 次触发（仅代码存在未被验证）；C4 遮挡是 2D 矩形/横墙示意、无 z 遮挡；全部区间未实机标定。回退点＝Validate 阶段接 NAV 与实墙遮挡后重跑

## 第五批子代理（Batch B 视频侧 + BSP 对照，S11–S13，2026-12-11 20:00 起）

### S11 视频侧 A 组（B 站单通 Batch B）

- 日期与耗时：2026-12-11，约 17 分钟（挂钟 1028s）
- 交付文件：`reports\r517_learn_bili_roadside_batchB_A.md`；`r517_roadside_corpus_batchB_A.csv`（5 行 ×17 列）；`r517_roadside_objects_batchB_A.csv`（56 行 ×14 列）
- 5 条规则中已落字段的条数：1/5（`approach.roadside_bands`，其余 4 条为观察/纪律条）；5 条全部标「假设」（仅视频单源、未过 3 图 ×2 来源门槛）
- 反例 1 条：死亡中心「离场段」建议窗 560–720s 实查为室内商场汽油桶事件 → 判「无此段」，不硬塞物件
- 图 1 张路径：同文件 §E 死亡中心 c1m2 三段顺序 ASCII
- 闸门 PASS/FAIL：**PASS**（新增 5 段/56 行；既有 6 行 49 行未动，mtime 16:20:18；未写合并总文件；列名列序逐列对齐、全 low、`spacing_m=unknown`、时间窗无重叠；未改 VMF/BSP、未编译、未启游戏、无下载）
- 未过原因与回退点：死亡中心离场段实为室内（建议窗失真）；短段 6/7/19 帧未凑 30 帧；metro 为四人写专。回退点＝补 Hammer 复测与第二来源后升级规则

### S12 视频侧 B 组（B 站单通 Batch B）

- 日期与耗时：2026-12-11，约 17 分钟（挂钟 1031s）
- 交付文件：`reports\r517_learn_bili_roadside_batchB_B.md`；`r517_roadside_corpus_batchB_B.csv`（7 行 ×17 列）；`r517_roadside_objects_batchB_B.csv`（91 行 ×14 列）
- 5 条规则中已落字段的条数：1/5（`route.segments[].side_bands`）；规则 1/2/4 覆盖 3 图、假设 3/5 覆盖 2 图
- 反例 1 条：城市17 旧窗 460–580s 主体是铁皮间/室内实验室，无左右侧 → 弃用换窗 1000–1116s
- 图 1 张路径：同文件 §E 城市17 进场路 + 摩西岛 进场路 双 ASCII
- 闸门 PASS/FAIL：**PASS**（新增 7 段/91 行；列数 17/14 对齐、全 low、`spacing_m=unknown`、objects 秒数落在本段窗内、与已占用窗不撞；既有总表未动、无下载/编译/启游戏/addons）
- 未过原因与回退点：**island 栈桥/沙滩缺口未补**（全片无栈桥无沙滩，未用室内冒充）；highrise 仅三方另一版、官方图仍无视频；短段 7/9 帧。回退点＝另找岛类片源

### S13 BSP 双源对照（视频 ↔ 官方 BSP）

- 日期与耗时：2026-12-11，约 15 分钟（挂钟 926s）
- 交付文件：`reports\r517_bili_bsp_crosscheck.md`（24.8 KB；脚本留在代理临时目录，reports 内无脚本）
- 5 条规则中已落字段的条数：1/5（`route.segments[].prop_density`）；C1/C4 覆盖 3 图、C2/C3 假设、C5 为口径条
- 反例 1 条：c5m5 桥面 1312s「黄出租 ×2 成簇」→ 静态族 `taxi_city` 全图 count=2（n<3 不做间距），「成簇」被证伪
- 图 1 张路径：同文件 §F c1m2_streets 三段主轴 ASCII（带左右侧族 count）
- 闸门 PASS/FAIL：**PASS**（9/9 单元 BSP 侧全有 count/NN 中位/簇数/簇心间距中位；视频侧 7 格有观察、2 格标「仅 BSP 无视频」；1u=0.0254m 双写、n<3 跳过、220u 单链、视频侧无精确米）
- 结论计数：**支持 6 / 视频看不到但 BSP 有 3 / 推翻 0**
- 未过原因与回退点：车辆主体在实体 lump 只能旁注；c5m5 引道几何错位（走廊外 881 件未纳入）；沙袋/帐篷为世界几何 n=0。回退点＝补实体 lump 通道与放宽走廊后复核

### Batch B 合并交付（主代理 reduce）

- 交付文件：`reports\r517_learn_bili_roadside_batchB.md`（合并总表）；`reports\r517_roadside_corpus_batchB.csv`（**18 行** ×17 列 = 既有 6 + A 5 + B 7）；`reports\r517_roadside_objects_batchB.csv`（**196 行** ×14 列 = 49 + 56 + 91）；合并脚本 `tool\merge_roadside_batchB.py`（中文注释、保序去重、列数校验）
- 闸门 PASS/FAIL：
  - **G1 PASS**：教区 c5m5 / 城市17 / 摩西岛 各 3 段；死亡中心、暴风骤雨、2019 各 2 段 + 明确「无此段 / 无独立进场段」；18 行逐行核对同 BV 内无重叠、无重复段
  - **G2 PASS**：metro 补到 1 条（490–558s）、highrise 补到 1 条（BV1wKnN6TErS 400–456s）、**island 栈桥/沙滩明确缺口未补**
  - **G3 PASS**：9/9 单元（3 图 × 3 段）BSP 侧有数，视频侧无精确米
  - **G4 PASS**：规则 1–3 覆盖 3 图；假设 4/5 覆盖 2 图并标「假设」；全文无「法则」
  - **G5 PASS**：未改 VMF/BSP、未编译、未启游戏
- 未过原因与回退点：island 缺口未补；旧 城市17 460–580s 行保留在合并表供追溯（由 1000–1116s 取代，未重复抽帧）；车辆跨 lump 未定量。回退点＝换岛类片源 + 建实体道具统计通道

## 主代理自查产出（G-VEH-LUMP，2026-12-11 20:1x）

### G-VEH-LUMP 车辆必须跨 lump 统计（推翻旧「20–70 m 一辆」）

- 交付文件：`reports\r517_learn_vehicle_lump.md`
- 方法：`srctools.bsp` 只读解析实体块 `bsp.ents.entities`，筛 `model` 含 `props_vehicles`；剔 `_glass`；8u 网格去重；平面最近邻中位；220u 单链成簇；1 u = 0.0254 m
- 闸门 PASS/FAIL：**G-VEH-LUMP PASS**（同口径可复算；五图全量重算，非抽样）
- 实测（车身数＝去重后 / NN 中位 / 簇数）：`c5m5_bridge` 38 / **6.10 m** / 32；`c5m4_quarter` 12 / 7.63 m / 9；`c4m1_milltown_a` 14 / 16.99 m / 13；`c2m1_highway` 8 / 22.02 m / 8；`c1m2_streets` 17 / 24.56 m / 17；五图簇内件数中位全为 **1.0**
- **推翻的旧结论**：此前所有「车辆 20–70 m 一辆」的数都只读静态道具 lump，漏掉实体块里的 `prop_physics`/`prop_dynamic` 主车流（c1m2 静态仅 4 件 vs 实体 17 车身，差 4 倍以上；c5m5 静态 `taxi_city` 全图 2 件）。旧数**一律作废**
- 对 Batch B 的更正：`r517_bili_bsp_crosscheck.md` 判「c5m5 桥面黄出租 ×2 成簇不成立」**判定对、理由不全**——真实原因是口径漏了实体块；桥面实为 38 辆车身、6.10 m 排队。已在 `r517_learn_bili_roadside_batchB.md` 末尾追加更正条
- 未过原因与回退点（缺口）：①只算平面 NN，未算「沿路序位」；②只测 5 图，wheat/metro/island/maze 类未测；③`cara_82hatchback`/`cara_84sedan`/`cara_95sedan` 与 wrecked 版是否并族未定。回退点＝第六批 S12 扩到 23 图并分地形档

## 主代理自查产出（G-LIGHT，2026-12-11 20:3x）

### G-LIGHT 官方光照基线（太阳俯角与色温）

- 交付文件：`reports\r517_learn_lighting_baseline.md`（原始数据 `D:\L4D2_Work\_r517\official_lighting.csv`）
- 方法：只读实体块里的 `light_environment` 与 `env_sun`，读 `pitch` / `_light` / `_ambient`；已核官方 `_lightHDR` 全为 `-1 -1 -1 1`（未单独设 HDR），比 LDR `_light` 有效
- 闸门 PASS/FAIL：**G-LIGHT FAIL**（本机不达标）
- **FAIL 原因**：①**角度 7/15 过陡**——本机 7 张比官方最陡（−30°）还陡，落在 −38~−50°，等于正午顶光；官方 23 图 21/23 在 −10~−20（中位 −15、最陡 −30）；②**色温 5/15 蓝太阳**——highrise_c3、island_c3、maze_c1/c2/c3 的太阳 R≤B，官方仅暴雨章 c4m3/c4m4/c4m5 三张用冷色（200 225 230）；③**maze 三关不一致**——pitch −18/−40/−30、颜色三套全蓝，而同章应同值（官方 c2m1–c2m5 五张 `_light` 全为 220 170 114 2，是章级配置）
- 已落动作：`sky.sun_pitch_deg`（[−20,−10]，硬下限 −30）与 `sky.sun_color`（晴 R>G>B 且 R−B≥60；R≤B 须挂 weather∈{rain,overcast,night}）已写进 `reports\r517_learn_pcg_fields.md` **§5.9 缺口字段**；S10 原型已加 **C5** 约束并跑通（见下条）
- **口径限制（必须随结论引用）**：这是**参数层**结论，不是画面层结论——本轮未编译、未出 vrad 图，**不许**写成「改完就好看了」

### S10 原型补丁：C5 章级太阳约束（对 `tool\r517_pcg_prototype.py` 的增量）

- 改动：新增 `make_chapter_sky()` / `check_chapter_sky_consistency()`，`--chapter N` 模式；JSON 增 `sky` 块（`sun_pitch_deg` / `sun_color` / `weather` / `chapter_level=true`）
- 实测：`--chapter 7` 三关全部 pitch=−19.2、color=(200,225,230,400)、weather=overcast → **C5c 同章一致性 PASS**；连跑两目录三文件 SHA256 全等（**同 seed 复现 PASS**）；章号 1–8 抽查 pitch 全部落在 [−20,−10]，冷色一律配 云/雨/夜
- 拒绝记录：C5 每条图各记 1 次（本地候选与章级值不一致 → 拒并回退章级值），章级采样带 [−40,−5] 会真实触发 C5a 越界拒绝（例：pitch=−34.6 被拒）
- 闸门：**PASS**（约束非空跑、同章一致、可复现）

## 第六批子代理（S11–S13，2026-12-11 20:15–21:30）

### S11 官方 BSP 结构几何语料

- 日期与耗时：2026-12-11，约 18 分钟（挂钟 1052s）
- 交付文件：`reports\r517_learn_structural_geometry.md`（15,011 B）；`reports\r517_structural_geometry.csv`（19,041 B，108 行 ×12 列，u/m/deg 分行）；原始采样日志 `D:\L4D2_Work\_r517\geom\*_raw.jsonl`（可复核 n_miss）
- 量的图（8 张，五类全覆盖）：c1m1_hotel(室内)、c1m2_streets(城区)、c1m3_mall(室内+地下停车场 29 点)、c2m1_highway(公路)、c3m1_plankcountry(郊野栈道)、c4m1_milltown_a(镇街)、c5m4_quarter(窄街)、c5m5_bridge(桥)
- 有效样本 / 打空：净高 **2080 / 355**（每图 260，达标 ≥200）；净宽 **2080 / 7070**（四向射线分别计）；门洞候选 278 / 586；坡道逐面 1316；楼梯配对 49 对（5 图，streets/highway/quarter 不可得）
- 关键数：净高池化 P10/P50/P90 = **31 / 159 / 359.5u**（主峰 140–160u）；净宽池化 **21.7 / 107.2 / 211.4u**（**7/8 图 P10 < 玩家宽 32u**）；门洞宽 P50 70.9–86.2u、门楣高 P50 119–127u；坡道角 P50 11.9–26.6°、P90 33.7–35.6°（紧贴 `nav_slope_limit=0.7`≈35°）；踢面 P50 16–20.5u（低于 `StepHeight=24`）
- 闸门 PASS/FAIL：**PASS**（8 图 ≥8、五类无缺、每图净高 ≥200 有效点、P10/P50/P90 齐、n_miss 非静默、u/m 分行、metric/unit/status 枚举合法、A–F 六节齐全）
- 反例：c2m1_highway 净高 P50=31u（161/260 样本 ≈31u，最低 18.7u），低于蹲高 36u、站高 72u —— 「有顶 ≠ 可通行」，宽≠可通行，竖向须单独验收
- 未过原因与回退点（缺口）：①displacement 面按基础三角近似；②门洞/楼梯为代理估算（无 door 实体、无 nav）；③户外开放段打空高（净宽方向射线 miss 合计 7070）。回退点＝细分 disp 网格 + 编译后 NAV 校核

### S12 车辆与掩体全类目定量

- 日期与耗时：2026-12-11，约 14 分钟（挂钟 845s）
- 交付文件：`reports\r517_learn_vehicle_corpus.md`；`reports\r517_vehicle_corpus.csv`；中间数据 `D:\L4D2_Work\_r517\veh\`
- 覆盖：**24 个 BSP 全读**（23 张不同官方图 + `c5m1_waterfront_sndscape` 变体分开计）；实体车身 165 / 静态 519 / 去重合计 683；18 个文件含实体车
- 六档 NN 中位（实体车身口径）：桥面 **6.10 m**(1 图·假设) ＜ 窄街 **7.10**(3 图实测) ＜ 镇街 **17.87**(4 图实测) ＜ 公路 **22.02**(1 图·假设) ＜ 郊野土路 **33.26**(8 图，半图无车) ＜ 场院 **70.36**(有效 2 图·假设)；簇内件数中位六档全为 **1.0**
- 硬掩体：concrete_barrier 502 件/18 图（静态为主，NN 3.26m）；guardrail 274/12 图（3.35m）；razorwire 535/19 图（2.54m）；container 16/3 图（17.04m）；**sandbag 不可得**（func_brush 世界几何无 model 字段）
- 闸门 PASS/FAIL：**PASS**（5 张基线图实体口径逐项复算一致，38/6.10/32、12/7.63/9、14/16.99/13、8/22.02/8、17/24.56/17 全对上，簇心间距亦对上；平面 NN 与沿路序位分列 `nn_median_*` / `along_route_*`）
- 反例（最强的一条）：c2m1_highway **只读静态 = 98 件 / NN 6.95 m / 79 簇**，实体口径 **8 件 / 22.02 m / 8 簇**，静态件数 12.25 倍、NN 被压到 1/3 —— 会把高速公路误判成密集停车带
- **对主代理自查笔记的数字更正**：`r517_learn_vehicle_lump.md` §2 里「c1m2 静态 4 件」是 `van_glass` 单模型抽样，不是全静态读数；S12 全口径双读为 **静态 29 件**（实体 17 件不变）。**结论（主车流在实体块）不变，该数字作废**
- 未过原因与回退点（缺口）：①沿路序位仅 spawn→checkpoint 投影估算（弯道高估，未用 NAV）；②桥面/公路/场院样本 <3 图只能算假设；③沙袋不可得（需 VMF 材质扫描或实机取景）

### S13 island 栈桥/沙滩补源

- 日期与耗时：2026-12-11，约 15 分钟（挂钟 893s）
- 交付文件：`reports\r517_learn_island_boardwalk.md`；中间数据 `D:\L4D2_Work\_r517\island\`（BSP/MDL JSON + 28 张侦察帧）
- BSP 锚点（c3m1_plankcountry，2365 行双路扫描）：**19 种栈道/码头构件、174 件**（栈道本体 deck 24 + tall 28 + 栏杆族 40 = 92 件；散板 16、码头桩 9、浮筒 10、木栏/栅栏 47）
- 实测尺寸（MDL 碰撞 hull）：「**模型名 256 ≠ 包围盒长边**」——`boardwalk_rail_256_break` hull 长边 **266.36u**；甲板三档 128→131.90、256→273.74、384→399.24u；真正的 256u 是**原点拼接模数**（实测步长 tall_256×3、fence001_256×7、boardwalk_384×2）；栏高 **65.22u≈1.66m**；甲板宽 152–155u；桩径 18.16u≈0.46m、桩长 417.94u≈10.62m；浮筒间距 72.3–83.0u；**板宽/板缝不可得**（板条在 MDL 网格内）；桩距仅 193.1/304.1u 两对（低置信）
- 视频：**木栈桥段补到 1 段**——BV16M4y1L7hL（死亡丧钟 1231s）**950–1120s** 船屋外临水木甲板（木板铺面 + 竖棂木栏杆对雾面水，12 帧确认）；**沙滩缺口仍未补**（8 条本地抽帧 + 摩西岛前批 123 帧全无沙滩；7 条「海滨/海岛」候选仅标题、本地无文件，按纪律不下载不判）
- 闸门 PASS/FAIL：**PASS**（构件表带模型名+条数+量法；候选表三档判定且逐条有帧为据；五条全标「假设」；A–F 六节齐；只读纪律遵守）
- 反例：**BV1TAkfzeEKX《津门末渡》**——标题「末渡」字面最像渡口，抽 5 帧全是灰砖广场/橙色街巷/砖墙窄巷/屋顶平台，**全程无水**；标题的「渡」只是地图名。（前科：BV1SN411i7W2《Day Break 金门大桥》画面无悬索桥三件套）
- 三方案推荐 **A 为主**：只用 c3m1 BSP 锚点做几何底线（已量化进 `shoreline.boardwalk`），Death Toll 那 1 段仅作有限视觉佐证；B（工程图/实景照片补板宽板缝桩距）留下批；C（改混凝土海堤+格栅甲板）仅作回退

### 与 G-LIGHT 的冲突核对（用户要求的第 3 件事）

- **S11/S12/S13 三条线的实测结论均不与 G-LIGHT 冲突**：它们量的是几何、车辆密度、栈道构件，与太阳角度/色温无交集，不需要推翻任何一条。
- **但 S11 的样本暴露出 G-LIGHT 规则的一个边界问题，已按证据修正**：官方 c1m3_mall 与 c1m4_atrium 两张**室内图**实测 `pitch=−30`（`r517_learn_lighting_baseline.md` §2），而 G-LIGHT 规则 1 写的是「晴 [−20,−10]」，会把这两张合法官方图判为不合规。修正落点：S10 原型 `make_chapter_sky()` 增加 `interior` 档——**室内章允许 [−30,−10]，室外章仍锁 [−20,−10]，硬下限 −30 不变**，新增 `--interior` 命令行。实测：室内档 60 个章号里 34 个采到 <−20 的俯角（最低 −29.9），室外档 8 个章号全在 [−20,−10]。**这是「以实测为准」的修正，不是推翻 G-LIGHT：室外图的结论不变。**
- 另需记录的**跨线数字冲突**（已按 S12 更正）：车辆笔记的「c1m2 静态 4 件」被 S12 全口径双读（静态 29 件）取代，见上 S12 条。

## 主代理自查 S14（2026-12-11 22:1x）：可走面积与路网尺度

### 官方 23 图 vs 本机 15 图（NAV 实测）

- 交付文件：`reports\r517_learn_walkable_area.md`；数据 `reports\r517_official_walkable_area.csv`（23 行）、`reports\r517_local_walkable_area.csv`（15 行）；脚本 `tool\r517_walkable_area.py`（中文注释，8u 栅格并集 + 两趟 Dijkstra）
- 方法：解析 `.nav` → 取最大连通块 → 8u 栅格做二维可走投影 → 算密度、Z 跨度、层数因子、近似路网直径；官方 23 张 NAV 与同名 BSP 配套；本机 15 张取 `ALL15_gen` 每类每关最新 NAV
- **核心更正**：`r517_learn_level_scale_baseline.md` 的「本机只有官方 27%」**作废**——27% 是 BSP/VMF 外接盒口径，不是可走面积
- 官方关键数：可走面积 Q1/中位/Q3 = **11,180 / 18,091 / 23,904 m²**；密度 **28.7% / 36.7% / 47.8%**；路网直径 **301 / 426 / 543 m**；面积/路径 **31.6 / 43.0 / 52.3 m²/m**；Z 跨度 **14.2 / 17.9 / 21.7 m**；层数因子 **1.04 / 1.07 / 1.14**
- 本机关键数：可走面积 **24,080 / 25,114 / 48,579 m²**（剔除 3 张旧 maze 后中位 **36,947**）；密度 **90.0% / 91.5% / 92.1%**；直径 **295 / 344 / 400 m**；面积/路径 **70.0 / 77.7 / 130.2 m²/m**；Z 跨度 **5.2 / 7.2 / 23.1 m**；层数因子 **0.98 / 0.99 / 0.99**
- **结论**：本机不是“面积小”，是**面积大、密度高、路径短、竖向薄**——可走面积是官方 1.39 倍，密度 2.49 倍，直径 0.81 倍，面积/路径 1.81 倍
- 闸门判定：**G-SCALE 口径作废**（只保留世界包围盒工程检查）；新增 **G-WALK FAIL**（6/15 硬失败、6/15 告警、3/15 旧 maze 不可测）；**G-DENSITY FAIL 15/15**；**G-PATH FAIL 14/15**；**G-NAV FAIL（metro_c1 86.2%<95%）**
- 反例：`highrise_c1` 可走 49,019 m² / 密度 91.8% / Z 5.3 m / 层数 0.98；官方 `c2m1_highway` 可走 23,262 m² / 密度 21.9% / Z 37.5 m / 直径 506 m——同一“大图”，官方 78% 是非可走体量，本机 8%
- 缺口：8/15 本机 NAV 为旧构建（maze 三关、metro 三关、wheat_c2/c3，BSP 大小差 5.5%–10.5%；maze 旧 NAV 盒 133.5 m vs 当前 VMF 94.6×97.5 m）；直径是两趟 Dijkstra 近似；8u 栅格有 1–3% 边缘量化；NAV 只算可导航面
- 信度 8.5/10；这是基线登记，不是解冻 18 图改动的开工令


## 主代理自查 S15（2026-12-11 23:0x）：光照第二层——主光比、雾、可视距离

### 官方 24 行 vs 本机 15 行（BSP 实体块实测，未出 vrad 图）

- 交付文件：`reports\r517_learn_lighting_atmosphere.md`；数据 `D:\L4D2_Work\_r517\official_light_ratio.csv`（24 行）、`local_light_ratio.csv`（15 行）；脚本 `tool\r517_light_ratio.py`（中文注释，按 vrad `LightForString` 口径换算，支持多目录 `--bsp-dir` 与 `all15_*` 键名折算）
- 口径：`intensity[c]=pow(c/255,2.2)*255`，再乘第 4 位 `scaler/255`（源码 `utils\vrad\lightmap.cpp` 1046–1117）；灯密度 ÷ S14 的 8u 可走面积；1 m=39.37 u；regime 按 key 亮度 <20 / 20–200 / ≥200 分夜 / 黄昏 / 白天
- **多雾控器更正**：官方一图常有 2–9 只 `env_fog_controller`，首版「最后一只生效」把 c1m1 的室内雾 2800u 顶掉室外 `fog_rooftop` 4500u，雾数字作废重跑；现按名字 master>outdoor>exterior>sky>rooftop>main 优先、否则取 fogend 最远
- 官方关键数：key:fill **0.19 / 3.10 / 7.45 / 22.95 / 78.46**（min/Q1/中位/Q3/max）；主光 R−B 中位 **100**、补光 R−B 中位 **−34**、暖主光冷补光 21/24；雾起点中位 **0.0 m**、雾终 **38.1 / 63.5 / 121.9 m**、雾覆盖路网 **0.08 / 0.15 / 0.60**、farz **50.8 / 76.2 / 132.1 m**；雾控器数 **1 / 2 / 9**；有 fog 24/24、有 shadow_control 23/24；灯密度 **0.86 / 2.93 / 29.35 每千 m²**
- 官方按档：day n=7 key:fill 中位 **22.95**、灯密度 1.88；dusk n=6 **20.91**、3.91；night n=11 **1.24**、5.28——**夜图环境光≈主光（c2 全章 0.94），靠灯堆亮**
- 本机关键数：key:fill **2.01 / 5.88 / 9.07 / 18.89 / 27.51**；主光 R−B 中位 **23**（偏白）；雾起点中位 **20.6 m**、雾终 **96.5 / 203.2 / 355.6 m**、雾覆盖 **0.25 / 0.52 / 1.15**、farz **121.9 / 228.6 / 381.0 m**；雾控器数 **0 / 1 / 1**；灯密度 **0.52 / 3.51 / 8.38**（**唯一达标项，1.20×**）
- **闸门判定**：`atmosphere.farz_m` FAIL 12/12（3.0×）；`fog_end_m` FAIL 12/12（3.2×）；`fog_start_m` FAIL 12/12；`fog_controller_count` FAIL 15/15（maze 三关为 0）；`fog_color` FAIL（中位明度 171.5，夜景用 180 190 200）；`light.key_fill_ratio` day 档 FAIL 9/9（11.51 vs 22.95）
- **章级假设作废**：S10 的「C5 同章三关必须完全同值」被官方实测反驳——c1 5 图 4 种 `_light`、c2 1 种、c3 4 图 3 种、c4 5 图 2 种、c5 6 图 2 种；已回写 `r517_learn_pcg_fields.md` 的 `sky.sun_pitch_deg` 判据，新增 §5.10 六字段
- 反例一：`c1m1_hotel` **9 只雾控器**（rooftop 4500u、topfloors 2500u、interior 2800u、smoked corridor 500u、flame 128u、fire smoke 768u），本机 highrise 三关共用 1 只雾盖全图；反例二：`c2m1_highway` key:fill **0.94**（环境光 0.98 > 太阳 0.92），官方夜图就是平的，靠灯与雾色分空间
- 内部矛盾（待核，不写死闸门）：本机 12 张有 shadow_control 的图 `angles` pitch 全 ≥72（正午短影），而 `le_pitch` 是 −30…−50（低角度长影）；官方 17/23 的 shadow pitch ≤45，与 −10…−30 一致。`shadow_control` 的 pitch 约定未在源码核实，只登记为待核
- **落点（只读定位，未改）**：雾与 farz 的唯一源头是 `tool\lib\weather.mjs` 的 `TIME_BASE` 四档——day 900/14000u、dusk 500/9000u、night 300/7000u、predawn 450/3800u，本机 15 张逐档对得上，没有一张按图长重算；`farz = wx.fogEnd + 1000`（`coord2map.mjs:5014`）是导出量，改 fogEnd 一处即同步收敛；最接近官方尺度的 predawn 档 `p=0` 永不自动抽签；`coord2map.mjs:1312–1326` 另有两处按图型硬覆盖（3200/14000、3000/12000）需一并处理
- 缺口：未出 vrad 图（只到参数层，不许写「改完就好看了」）；key:fill 只算 `light_environment` 两常量，不含灯与 bounce；farz 引擎裁剪未核；maze 三关缺雾是漏字段还是设计未查生成器；室内图（c1m3/c1m4）regime 分档不适用
- 信度 8/10；仍是基线登记，18 图视觉冻结未解

## 主代理自查 S16（2026-12-11 23:2x）：Top200 只读索引 + 三阶段门禁

### 起因与判断

- 用户给 B站专栏《求生之路2全三方图Top200（2026-12-10更新）》，并明确"不建议下载，内存空间不足，建议看单通视频"
- 实测支持这个判断，但**卡的是内存不是硬盘**：RAM 总 15.6 GB / 空闲 **4.9 GB**；C 盘空闲 185.0 GB、D 盘空闲 142.8 GB。按单图 200–800 MB 估，200 张约 40–160 GB，D 盘会被挤到临界，但真正致命的是内存
- 交付：`reports\r517_top200_index.md`（索引 + 只读政策 + 五类候选短名单 + 原文照录 12 段）、`reports\r517_phase_gate_roadmap.md`（L→R→T 三阶段门禁表）

### 池覆盖（可核口径）

- 现有池 `reports\r494_assets\bili_map_pool.json` **795 条**；从专栏摘 **202 个英文图名**做归一化子串匹配，命中 **39**
- **已知误配**：探针 `Taiyuan` 命中 `Taiyuan Subway（太原地铁站）`，而专栏列的是 `[CN]太原迎泽 Taiyuan Yingze`，不是同一张图 → 39 是上限值
- 反向发现：池内有 Top200 **未收录**的真地铁图 `Taiyuan Subway`，比专栏里的 metro 候选更有用

### 三阶段门禁（用户口径"看完→学习→重构→测试"）

- L 学习退出：八组字段有 JSON schema（Validate 段目前空白）、五类各 3 张 × 3 段带数字的单通证据、每条规则能指到官方数字与反例
- R 重构退出：**只改生成器不改图**；3 张试点全六道闸门 PASS 或告警可解释；同 seed SHA256 一致
- T 测试退出：15 图 0 崩溃、NAV 主连通 ≥95%、每图 ≥3 机位截图、一份逐图测试报告
- T 阶段硬约束已写入：内存空闲 4.9 GB → 编译**串行**；`nav.connectivity` 无 JSON 键只能编译实测；5 机位需批准加 `point_viewcontrol`

### 当前卡点（一句话）

卡在 **L-2（maze 池内 0 条、metro 只有 1 张非 Top200）** 与 **L-4（Validate schema 空白）**；不补这两项，重构没有验收口径

- 信度 8/10；只读，未下载、未编译、未改图

## L 阶段收口 A（2026-12-11 深夜）：metro 单通片源——达标 2/3，真地铁站单通不可得

- 交付：`reports\r517_learn_metro_sources.md`、`reports\r517_metro_sources.csv`（20 行 × 10 列）；本轨下载 256.9 MB / 上限 300 MB，8 个 360p mp4 在 `D:\L4D2_Work\bili\r517\dl\`；未下 VPK、未编译、未改图、未启游戏
- **池内"2 条"复核（此前只做标题子串匹配，本次用 yt-dlp 元数据 + 抽帧双核）**：`BV19TJV6CEUg` 标题明写"新三方**生存图** Taiyuan Subway"→**非单通**；`BV1UEJV6KEvu` 标题"**生还者模式**"→**非单通**；`BV1nRNG6QENe`「太原迎泽」自述单通但**未抽帧=不可判定**，且该图为迎泽区城市街道非地铁站；`BV1Kt5z6tEyU` 是 L4D1 坦克分裂合集，排除。**结论：池里没有任何一条可计入的 metro 单通，旧 solo 字段"否"只是碰巧写对**
- 单通口径写死：1 真人 + 3 bot 通关整章；生存图/Survival、生存者模式、对抗、四人人类合作、mutation、攻略教学一律 0 计入；判"是"须标题或简介 + 抽帧人数**双证据**
- 可用片源（3 段互不重叠）：地图 A **Last Train Home（归途列车）** `BV1nAt6e3EPx`（660s，入口 00:00–01:30 / 中段 04:00–05:30 / 出口 09:30–11:00）+ `BV1NT4y1q7zq`（818s，入口 00:00–01:20 / 中段 05:00–06:30 / 出口 12:00–13:38）；地图 B **深埋** `BV1oL411B73H`（1313s，入口 00:00–01:30 / 中段 04:30–06:30 / 出口 20:30–21:53）；**勉强** `BV1T3CTB3ERZ`（Pain Train 985s，只有开场机车段贴合）
- 单通成立但形态不符、已登记不计：`BV1JJ41187fR`、`BV1PV4y1D7jh`（Death Stop）、`BV1L6421f7Sb`（Drain）；抽帧反例 `BV1e21hz3EVQ` 标题称单通，实为其他策略游戏画面
- **闸门判定：未达 L-2 的"≥3 张图 × 每张 ≥2 段"。** 满 3 段的只有 2 张（Last Train Home、深埋），Pain Train 只有 1 段可用。理由：真地铁站/客运车站的单人通关片源在 B 站不存在，公开的地铁主题图几乎全是 Survival 防守图
- 检索受限：B 站 412 限流导致 mmi 空间全量排查中止；备选 `BV1wkY4zLEEb`（停车场）、`BV1UU4y1Z7ss`（毫不留情）未排进预算未下载
- 已登记反面：`BV17i3tzQEtA`《午夜铁路》简介明写"不单通（吃运气成分）""尽量四人都上救援"→只作形态参考
- 缺口：达标图 <3，**不能当 metro 设计的充分样本**；本轨信度 5/10（证据链完整但样本不足）

## L 阶段收口 B（2026-12-11 深夜）：Validate 段 schema——八道诊断码 + unmeasured 一等公民

- 交付：`reports\r517_validate_schema.json`（8.0 KB，draft 2020-12）、`reports\r517_validate_schema.md`（16.4 KB）、`reports\r517_validate_example.json`（8.7 KB，真图 all15_island_c1）、`reports\r517_validate_broken.json`（1.2 KB 负样例）、`tool\r517_validate_selfcheck.py`（3.3 KB，可复跑）
- schema 骨架：`gates[]`（id/metric/value/unit/threshold/verdict/evidence_path 七项必填，verdict 枚举 pass|warn|fail|unmeasured）、`rollbacks[]`（attempt_id/stage/reason_code/seed/parent_attempt）、九阶段回退边界 Site→Route→Blockout→Art→Validate→Compile→Nav→Smoke→Walk
- 八道诊断码：G-WALK / G-DENSITY / G-PATH / G-NAV / G-LIGHT / G-ATM / G-STRUCT / G-MAT。每码带触发条件 + 最小可复现样例 + 回退 stage：G-WALK highrise_c1 49,018 m²、G-DENSITY 91.8%、G-PATH maze_c1 221 m / island_c1 145.53、G-NAV metro_c1 0.862（394 游离）、G-LIGHT island_c1 11.51、G-ATM metro_c1 farz 381.0 / maze_c1 零控器、G-STRUCT c2m1_highway 31u、G-MAT texture_audit §4 七家族
- 阈值九个点名数字全部落盘引用、未另造：可走面积 11,180–23,904 m²、密度 28.7–47.8%、直径 301–543 m、面积/路径 31.6–52.3、farz 76.2 m、雾终 63.5 m、雾覆盖 0.08–0.30、日档 key:fill 22.95、灯密度 2.93/千 m²
- **unmeasured 硬规则（写进 if/then）**：无 NAV / 无 vrad / 未抽帧 三种情况必须 null，"未测不许有数、报数必须有 verdict"；明确禁止用包络面积顶替
- 自检（主代理复跑 `py -3 tool\r517_validate_selfcheck.py`，退出码 0）：check_schema PASS；合法样例被接受；坏样例被拒 **7 条**（verdict "ok" 越界、value 填字符串、缺 evidence_path、**unmeasured 填 0 被拦**、reason_code `G-XXX` 非法、stage `CompileX` 非法、pass+null 被拒）
- 缺口：G-VEH-LUMP 六档间距与 G-LIGHT 太阳俯角/色温子项未入 schema；G-STRUCT/G-MAT 本机无实测只能 unmeasured；`farz≤140`、`fog_cover 0.08–0.30` 是"验收线"与"官方分位"混用，待 R 阶段复核；`rng_seed` 存储位置仍未裁定 → schema 未强定。信度 8/10

## L 阶段收口 C（2026-12-11 深夜）：八组字段 schema 合并——64 字段 / 5 条推翻表

- 交付：`reports\r517_field_schema.json`（33.5 KB）、`reports\r517_field_schema_README.md`（正文 176 字，≤200 达标）、`reports\r517_field_schema_overturned.md`（推翻表 + 校验记录）
- 合并口径：八组基底 44 字段（7/5/5/5/6/5/5/6）+ §5.9 归并 14 + §5.10 归并 6 = **64 字段**；顶八组 `site 11 / shoreline 6 / abutment 5 / approach 5 / route 8 / room 7 / landmark 5 / material_zone 17`，根与每组 `additionalProperties: false`，**全 schema 无任何 `default` 键**
- 主代理独立复核（py 3.12.8 + jsonschema 4.26.0）：`Draft202012Validator.check_schema` PASS、字段 64、无 default、八组齐
- 未开新组名：`site.extent_m/walkable_m2/nonwalkable_ratio/world_type`→site；`shoreline.boardwalk`→shoreline；`route.diameter_m/area_per_m`→route；`room.room_clear_height/nav.connectivity`→room；`vehicle.spacing_by_terrain`→material_zone
- **推翻表 5 条（每条带 旧假设 → 新实测 → 来源）**：①外接盒当硬闸门 → S14 证伪降为 background-reference（官方盒中位 119,631 m² 但可走投影只 18,091 m²）；②同章太阳强制同值 → S15 改"同章内 weather 档一致"；③车辆"20–70 m 一辆" → G-VEH-LUMP 作废，改实体块六档 6.10–70.36 m；④"本机 27% 外接盒"比较 → 作废（口径不可比）；⑤S15 第一版"最后一只雾控器生效"挑法 → 作废（c1m1 有 9 只）
- NAV 纪律落实：`site.walkable_m2`、`site.nonwalkable_ratio`、`route.diameter_m`、`route.area_per_m`、`nav.connectivity` 均为 `oneOf[number,"unmeasured",null]`
- **已知不自然项（明确标出、待用户裁定）**：`sky.sun_pitch_deg`、`sky.sun_color`、`weather`、`atmosphere.*`（5 条）、`light.key_fill_ratio` 共 9 条被塞进 `material_zone`——语义上不属于"材质分区"，是"不许开新组名"下的位置妥协。是否允许新增 `atmosphere`（或 `sky`/`weather`）组，需用户拍板
- 其他未决：`world_type`、`skybox.*`、`nav.connectivity` 标 `x-status: gap`（未展开、未补区间）；`approach_slope` 标 `pending-recheck`（0.04 vs ≤0.09 两口径未裁）；`abut_width`、`landmark_height` 等提案区间未实机标定
- 信度 7.5/10

## L 阶段收口 D（2026-12-11 深夜）：五类拉片清单——45 格只满 4 格，"每段 5 字段"纯视频不可达成

- 交付：`reports\r517_segment_pull_list.csv`（18 行 × 11 列）、`reports\r517_learn_segment_pull_list.md`（11,277 B，含 45 格矩阵 + 判据对照）；零新增视频下载、未编译、未改图
- CSV 列：`bv,class,map,t_start,t_end,road_width_u,corner_radius_u,view_distance_m,landmark,cover_density,measure_source`（第 11 列 `measure_source` 为可审计补的，取值 bsp_seg|bsp_class|pixel_calib|unmeasured）
- **时间窗逐字沿用 batchB**：18 行 t_start/t_end 与 `r517_roadside_corpus_batchB.csv` 程序交叉校验 0 mismatch，未重挑窗口
- **三列全空**：`road_width_u`、`corner_radius_u`、`view_distance_m` 18/18 全 `unmeasured`——视频单目无标尺；`pixel_calib` 0 条（无合格标定物 + 换算，宁缺不填）；`bsp_class` 池化数字（净宽 21.66/107.16/211.4u）**明确禁止填入段行**，只作 §6 基线引用
- 唯一填上的量是 `cover_density`（口径：官方 3 图 BSP 段内路侧静态族 **件/100u**，来自 `r517_bili_bsp_crosscheck.md` §C4）：死亡中心进场 7.6 / 战斗 5.6、暴风骤雨战斗 3.8 / 离场 4.2（五类 4 条）；bridge 附件 教区桥面 0.9 / 撤离 0.4（2 条，不占 45 格）
- **45 格矩阵（5 类 × 3 图 × 3 段）合计**：filled **4**（maze 2、wheat 2）、unmeasured **10**（maze 3 / metro 1 / highrise 3 / island 3）、不可得 **31**
- 逐类不可得理由：metro 真地铁站单通无片源（池内两条为生存图/生还者模式，A 轨铁路-矿洞片形态不符，达标图 <3 按假设）；highrise 官方图视频与 island 栈桥/沙滩本地无片源；wheat/maze 各自缺 2 张图；死亡中心 400–960s 全室内无室外离场段、暴风骤雨 0s 出生即落街无独立进场段
- bridge 引道 1184–1256s **不挂数**：BSP 几何错位（视频镇街在走廊外），密度格不对应；城市17 旧 460–580s 低置信窗已被 1000–1116s 取代，该行留存追溯不入库
- **结论（写进 MD §5）**：L-2 退出判据"每段 5 字段"在纯视频条件下**不可达成**；替代路径：段宽/拐角/视距需 srctools 按段锚点射线 + 转角拟合（仅官方 3 图 c1m2/c4m1/c5m5 有 BSP），三方图与缺失类需编译后 NAV 或工程图/实景照片
- 缺口：`cover_density` 依赖既有 BSP 切分未自行复测；`landmark` 是画面定性标签、非测量值；检索受预算与限流约束。信度 6/10

## L 阶段第七批 F（2026-12-11 深夜）：atmosphere 升第九组 + schema v1

- 交付：`reports\r517_field_schema.json`（升 v1）、`r517_field_schema_README.md`（改九组）、`r517_field_schema_migration.md`（新建 6.9 KB）、`r517_learn_pcg_fields.md`（新增 §5.11，§5.9/§5.10 原处留指针、原文证据不删）
- **裁定 1 落实**：`weather`、`sky.sun_pitch_deg`、`sky.sun_color`、`atmosphere.farz_m`、`fog_start_m`、`fog_end_m`、`fog_controller_count`、`fog_color`、`light.key_fill_ratio` 共 9 条迁入第九组 `atmosphere`，字段名一个字未改（带点前缀原样搬，只换父节点）
- **裁定 3 落实**：根级 `meta.seed`（整数 0–2147483647）为唯一真值，`.seed.txt` 仅镜像、冲突以 JSON 为准、禁手改；`meta` 不计入字段数
- **裁定 4 落实**：旧 `approach_slope` 已移除，拆为 `approach_slope_design`（目标 0.06、设计带 [0.04, 0.09]）与 `approach_slope_max`（结构上限 0.09）
- 主代理独立复核（py 3.12.8 / jsonschema 4.26.0）：`check_schema` **PASS**；顶层 **9 组** = site 11 / shoreline 6 / abutment 5 / approach **6** / route 8 / room 7 / landmark 5 / material_zone **8** / atmosphere **9**；字段合计 **65**；`meta` = seed + description；无任何 `default` 键；旧 `approach_slope` 已不存在
- `tool\r517_validate_selfcheck.py` 复跑 **退出码 0**、坏样例仍拒 **7 条**（Validate 段文件未改）
- README 非空白字符实测 **194**（≤200 达标）
- **计数冲突（文首已标注）**：裁定 1 的"仍 64"是迁移前计数，裁定 4 拆分 +1 → 迁移后 **65**；两裁定在计数上不自洽，按裁定 4 执行，未凑 64、未把 `meta.seed` 充数
- **material_zone 实列 8 条（非 6）**：6 条本体（`zone_rect`、`zone_kind`、`mat_palette`、`lightness_level`、`neon_materials`、`soundscape_count`）+ 2 条不在裁定清单内的挂靠项 `skybox.*`（gap 占位）与 `vehicle.spacing_by_terrain`（G-VEH-LUMP 实体块口径，依赖 `zone_kind` 地形档）。本次未擅自删改或迁移，归属待用户一行裁定
- 信度 7.5/10（扣分：两条挂靠项归属未定、64/65 口径待复核、部分提案区间仍未 Hammer 标定）

## 主代理执行裁定 2 与裁定 5（2026-12-11 深夜）

### 裁定 2：L-2 判据改判（旧"每段 5 字段"同日作废）

- 改 `reports\r517_phase_gate_roadmap.md` §1.2 的 L-2 行：退出判据划掉，标 **2026-12-11 作废**，指向新节 §1.2a；同时把"metro 只有池内 2 条"更正为"复核后池内 0 条可计入"
- 新增 **§1.2a**（作废日期 + 作废理由 + 新两段式 + 卡点码 + 单位口径）：作废理由写明实测证据——17 行段表里 `road_width_u`/`corner_radius_u`/`view_distance_m` **17/17 全 `unmeasured`**、`pixel_calib` 0 条；新口径 = 第一段段表只做视频定序（不改定量）、第二段定量唯一来源＝官方 BSP 段锚点射线（`tool\r517_segment_probe.py` → `reports\r517_official_segment_table.csv`）；禁估算，测不到写 `unmeasured` 并给 `no_anchor`/`no_geometry`/`ray_swallowed`
- §4 历史段加"**2026-12-11 更新：L-4 已关**"指针；§6 末句从"需用户裁定"改为"用户已于 2026-12-11 裁定接受两段式"
- 单位口径写死 **1 u = 2.54 cm**，并注明与"1.905cm（Quake 系）"无关

### 裁定 5：城市17 460–580s 彻底删档

- `reports\r517_segment_pull_list.csv` **18 行 → 17 行**（删 `map=城市17, t_start=460` 那一行，其余 16 行逐行保留、列序不变）；主代理复核：城市17 只剩 592–660 / 1000–1116 / 1356–1388 三行
- `reports\r517_learn_segment_pull_list.md` 同步：18 行→17 行、五类 16→15 行、"其余 12 条 unmeasured"→11 条、原"仅留存追溯"那句改为"**已按裁定 5 彻底删档**"
- 新建 `reports\r517_changelog.md`，**只一行**：`2026-12-11 城市17 BV1vb4y1K7iQ 460–580s 低置信窗彻底删档（理由：BSP 几何错位、密度格对不上；裁定 5；替代窗 1000–1116s 保留）`

## L 阶段第七批 G（2026-12-11 深夜）：Top200 逐条名录——219 条全入表，202 口径不可还原

- 交付：`reports\r517_top200_roster.csv`（**219 数据行 × 8 列**，UTF-8-BOM）、`reports\r517_learn_top200_roster.md`
- 列：序号 / 专栏原文名 / 层级 / 类别 / 是否在池内 / 池内标准名 / 置信 / 备注；层级 神 44 / 顶 87 / 高 88；类别 风景 72 / 官图like 60 / 创意 53 / 末世 34
- **命中 70 = 确认 53 + 疑似 7 + 误配 10**（自洽）；池内状态 是 53 / 疑似 7 / 否 159；所有引用 bv 均在 795 池内且标题逐条核对
- 误配 10 条保留不删：**#81 `Taiyuan Yingze` ← 池内 `Taiyuan Subway` 判误配**，依据=专栏图名是迎泽区城市街道图、池内那条是太原地铁站图，两者不同源；其余为 Black Mesa / Director's Cut / Edition / Half-Life 2 / Goodbye 等泛词误命中，以及 #52 恶灵附身（命中实为 2 代移植）
- **行数口径缺口（已两次收敛、仍不可还原 202）**：原"202 个英文图名"名单**从未落盘**，本地无存；`r517_top200_index.md` §5 的十二段原文在快照里**各为一条物理行**（段内地图连写，抓取时未保留专栏逐条换行），故 **X=12 行**无法按"一行=一条"数出 202。按机械规则收敛（(a) 同条被拆开的合并；(b) 池 `note` 明写"复用：同图前序条目"的合并）后 **Y=219**，与 202 差 **Z=17**；未为凑 202 删任何条目、未编造
- 与旧"39 上限"关系：39 是旧**纯英文子串内存探针**上界且未落盘；本次重扫覆盖中英文标题并逐条复核得 70，口径不同，不可直接比较
- 缺口：判定全部基于标题文字，未看视频、未核 solo（疑似 7 条待视频坐实）；若必须恰好 202 行，需重抓专栏页按 202 口径人工重切
- 信度 7/10

## L 阶段第七批 H（2026-12-11 深夜）：旧账三条清零——①六类全未饱和 ②wheat 不可得 ③沙滩补 2 图礁石仍缺

- 交付：`r517_learn_corpus_saturation.md` + `r517_corpus_matrix.csv`、`r517_learn_wheat_sources.md` + `r517_wheat_sources.csv`、`r517_learn_island_seashore.md` + `r517_island_seashore.csv`；帧证据 `reports\r517_seashore_evidence\`（7 帧）；本轨新下载 **98.7 MB / 200 MB**
- **① S4 语料饱和重跑：六类全部「未饱和」。** 判据自定并写死：A 池侧已核验 ≥4 图 × ≥3 段；B 官方专属 ≥1 张；C 本机成品 3 张；A 达标且 B/C 至少一侧达标才算饱和。实测（`r517_corpus_matrix.csv`）：maze 池已核验 **2 图 6 段**、标题候选 1；island 1 图 3 段、标题候选 6；wheat 1 图 2 段、候选 1；highrise 1 图 3 段、候选 1；metro **0 图 1 段**、候选 3；bridge 1 图 3 段、**官方专属 1（c5m5）达标**，但本机无 bridge 成品。三来源底数：池 795 条、官方 23 张 BSP（去 sndscape）、本机 15 张 VMF
- **② S7 wheat 三方走图：判不可得。** 池内三方候选仅 **1 条**（`BV1N8L36jETH`《Amid The Ruins》，未观看），本地 73 mp4 / 68 info.json 无相关图，B 站在线检索通道**风控拦截**；不满足 ≥2 图
- **③ S13 沙滩/海岸线：补到 2 张图，礁石仍 0。** `BV1jkYu63E19`《波罗的海故事》t=45/60/105/165s（临水木屋、木栈道、海平线）、`BV1jusHeCEkq`《马尔代夫》t=15/90/105s（**t=90s 出现沙地沙滩**、木栈道、潟湖）。试看排除反例 3 条（《失落的海岸线》《天穹海岸》《赤潮》）
- 口径提醒：马尔代夫那条是**展示图、非战役走图**，只能作形态参考，不能当"三方图海岸线"证据用；波罗的海只核到 0–180s，后段未抽
- 未测项一律 `unmeasured`：在线搜索通道不可用、池内 266 条"未判定"条目未核
- 信度：①7/10、②6/10、③7/10


## L 阶段第七批 E（2026-12-11 深夜）：段锚点射线测量——23 图 69 段成表，转角半径结构性不可得

- 交付：`tool\\r517_segment_probe.py`（28 KB，全中文注释，62 处注释行，CLI `<bsp> [--out json] [--logdir dir]`，无 scipy，圆拟合自写）、`reports\\r517_official_segment_table.csv`（**69 行 = 23 图 × entry/mid/exit**，9 列固定，0 空白单元格，UTF-8-sig）、`reports\\r517_learn_segment_probe.md`（14.7 KB）
- **单位口径修正（推翻用户说法）**：任务书写 1u=1.905cm，**错**。Source 1 unit = 1 inch = **2.54 cm = 0.0254 m**（依据 `units_per_meter=39.3700787`，玩家宽 32u≈0.81m、站高 72u≈1.83m 自洽）；1.905cm 属 Quake 系，已在报告 §0 写明不采用
- **三图标定**：9 段中 6 段对齐视频时间窗（c1m2 entry/mid、c4m1 mid/exit、c5m5 mid/exit）；c1m2 exit、c4m1 entry 为 BSP 补格无视频；c5m5 entry 几何错位不挂数。锚点链长 c1m2 = 13665.63u 与 crosscheck 逐项吻合
- **23 图实测**（主代理复算）：宽度 n=68 —— min 45.11 / **P10 155.19 / P50 220.12 / P90 274.56** / max 460.86（c3m4_plantation exit 唯一 unmeasured）；视距 n=69 —— P10 6.33 / **P50 12.49** / P90 26.25 / max 68.18 m
- **净高必须先剔除贴脸覆盖物**：含全 69 行时 P10 仅 **18.14u**（被污染）；剔除 12 行低净高（≤31u）后 **n=57，P10 122.21 / P50 158.94 / P90 240.60u**，与 S11 净高 P50 159u 一致。`15.0` 在 c4 三图 6 段同值、`31.0` 在 c3 两图 3 段同值 → 命中的是门廊顶/棚檐/车厢顶类低矮构件，**不是整段天花高度**
- **转角半径：有效样本 0 段**。路径是"锚点连线 + 三分带"，本身近似直线，三点圆拟合必退化（c2m4 θ30.47°/R3440.69u、c4m3 θ27.01°/R12106.48u 两条退化拟合只留 JSON 调试痕迹，不进 CSV）。69 行 `turn_radius_u` 全部 `unmeasured`；替代路径＝T 阶段编译 NAV 后用真实 nav 路径折角拟合。这是**结构性不可得**，不是运气
- **打空率（决定宽度中位可信度）**：26634 落点中 23127 点（**86.8%**）因超 256u 上限被计为"开阔面、不计宽度"，escaped 先出盒仅 65 点（0.2%）；有效宽度命中里 **36.8%（25/68）贴 240–256u 上限** → **P50 220u 被截断抬高**，做基线时应优先用 **P10 155u 与 min 45u**，不要拿 220u 当"路宽基线"
- confidence 三档：**high 50 / mid 5 / low 14**（low = 12 条低净高贴脸段 + 2 条退化转角段）
- 局限：displacement 按基础三角近似；锚点链为直线三分位、非真实玩家路径；工具面排除导致的落空未与"真开阔"拆分；逐点 jsonl 在 `D:\L4D2_Work\_r517\segprobe\` 可复核 sample_n
- 信度 **7.0/10**


## 第八批裁定（2026-12-12）：A/B/C/D + L-2 关闭

- **裁定 A 已落地**：`skybox.*` → `atmosphere`、`vehicle.spacing_by_terrain` → `landmark`、`material_zone` 回 6 条本体；软边类不独立成字段（用户确认），组数 9 / 字段数 65 不变；`check_schema` PASS、selfcheck 退出码 0、坏样例拒 7 条。
- **裁定 B 已落地**：`r517_learn_top200_roster.md` 顶部冻结口径「原文 12 段 / 归一化 219 条 / 与标题 202 差 17 且原因已知」+ 命中 70 = 确认 53 + 疑似 7 + 误配 10；219 行定为最终版，不再重抓。
- **裁定 C 已落地**：`r517_phase_gate_roadmap.md` 新增 §1.2b 第二版出口判据（每类 ≥1 图 × ≥2 段 + 该类至少 1 条规则能同时指到官方 BSP 数字与一个反例），逐类 maze 2×6 / metro 2×3 / highrise 1×3 / island 1×3 / wheat 1×2 全 PASS，**L-2 于 2026-12-12 关闭**；饱和判据降级为"已知未饱和"记录，不再作出口条件。
- **一处口径冲突（未抹平，已记录）**：`r517_corpus_matrix.csv` metro 行 A 列仍记 0 图 1 段（S4 旧值），与 `r517_learn_metro_sources.md` §85「可计入 2 图」不一致；按裁定 C 采用 2 图 × 3 段通过，矩阵旧值待 T 阶段补源重跑统一。
- **裁定 D 已落地**：`r517_learn_segment_probe.md` 新建 §5a「禁用值清单」——段宽只用 P10 155.19u 与 min 45.11u，**P50 220.12u 禁用**（256u 上限截断，86.8% 落点计开阔、36.8% 有效命中贴 240–256u）；转角 69/69 `unmeasured`，等 T 阶段 NAV 实测；净高含全 69 行的 P10 18.14u 禁用，用 n=57 的 P10 122.21 / P50 158.94 / P90 240.60u；视距 P50 12.49m 可用。
- **R-P1（参数层）**：见下一节（weather.mjs `TIME_BASE` 按短边比例、清 coord2map 两处硬覆盖、日档 key:fill 拉 22.95、主光 R−B ≥60、日雾色改暖灰 `[130,117,107]`）。


### 补充：T 阶段编译并发策略修正（2026-12-12，用户本机实测）

- **"内存不足 → 编译必须串行"作废**。实测总内存 15.64 GB、`FreePhysicalMemory` 7.13 GB、`Available` 7.33 GB（早前 4.9 GB 是同一指标另一时刻，Windows standby 缓存可回收，不作硬约束）；CPU 14 核 / 20 线程。
- 真正的墙是 **32 位进程地址空间**：`vbsp.exe` / `vvis.exe` / `vrad.exe` PE Machine 均 `0x014C`（x86），Characteristics `0x0102`，**未开 LAA** → 单进程用户地址空间硬顶 **2 GB**，与系统剩余内存无关。
- 新策略：`vbsp` 并行 2–3 路；`vrad` 并行 2–3 路；**`vvis` 最多 2 路**（单线程，大地图 portal flow 峰值可能顶 2 GB）。任一进程 x86 崩溃或 `out of memory` → 判该图 FAIL、单独重跑，**不计入批量重试次数**。已写入 `r517_phase_gate_roadmap.md` §3.2。
- 同步：roadmap §4「卡在 L-2 和 L-4」已改为"2026-12-12 L-2 与 L-4 均已关闭，L 阶段出口条件清空"。


## R-P1 参数层（2026-12-12）：三处硬失败在参数层修掉，五条验收全 PASS

- 交付：`tool\lib\weather.mjs`（改，156→211 行）+ `weather.mjs.bak_r517`（7186 B）、`tool\coord2map.mjs`（改，9996 行）+ `coord2map.mjs.bak_r517`（597270 B）、`reports\r517_r_p1_weather_params.csv`（15 行 × 12 列，UTF-8-sig，0 空白，15/15 PASS）、`reports\r517_learn_r_p1_weather_params.md`（12.8 KB）
- **新签名（已显式声明）**：`decideWeather({ weather, time, seed, rng, shortSideM })`，`shortSideM` 可选（米），不传回退旧固定值，旧调用点零改动
- **雾尺度**：`fog_end_m = clamp(0.45×短边, 45, 150)`、`fog_start_m = 0.25×fog_end`、`farz_m = min(fog_end×1.5, 旧档上限)`；四档权重 day .65 / dusk .14 / night .11 / predawn .10（合计 1.00，predawn 由 0 改 0.10）
- **日档光照**：key `255 222 170 600`、fill `130 140 155 76` → key:fill **23.04**（官方中位 22.95，区间 9.48–78.46）；主光 R−B **85**（官方 +60~100）；日雾色 `130 117 107`（暖灰），night 雾色 `24 30 46` 未动
- **硬覆盖清除**：coord2map `farm/day` 3200/14000、`island/day` 3000/12000 已删，全文 `fogStart=3200|3000`、`fogEnd=14000|12000` grep **0 命中**（3000 另 5 处为雨滴网格步长/实体阈值，无关，未误删）
- **验收**：a 雾终 max 104.12 m（其余 77.12/72.62/45.00）≤146 PASS；b farz 全=1.5× 雾终 PASS；c 日档 key:fill 23.04 ∈[18,28] PASS；d R−B 85 ≥60 PASS；e 2000 次抽签 day 1276 / dusk 299 / night 216 / predawn 209，四档均命中 PASS
- **遗留/假设（已在报告标注）**：①任务书"保留 1.6 上限"在代码中查无 1.6 常量，改用旧档 farz（旧 fogEnd+1000u）作封顶，15 图未触发（day 封顶 381 m）；②maze 短边取 `route.json grid.W=3840u`（无 bounds 字段）；③"改后"为 clear/day 参数投影，与"改前"BSP 实测（含 dusk 档）不同档级，不可直接比；④未编译，画面层未见
- 信度 **8.0/10**


## R-P1b（2026-12-12）：封顶取消 + 俯角收进 schema + metro 口径统一

- **farz 封顶取消**：删 `LEGACY_FARZ_CAP_M` 与 `deriveFogByShortSide` 的 `timeId` 入参（`weather.mjs` L37–46、调用 L147），改为硬公式 `farz_m = 1.5 × fog_end_m`。15 图重跑数值与取消前**完全一致**（156.18 / 115.68 / 108.93 / 67.50），CSV 无需重算。
- **两处日档俯角收进 schema**：`coord2map.mjs` L1322 `farm/day` `-8 → -14`、L1335 `island/day` `-30 → -18`，各加中文注释写明依据（G-LIGHT 官方日档中位 −15 / 最陡 −30，取值均在 `sky.sun_pitch_deg [-30,-10]` 内）。原 −8 越出上限 −10，原 −30 属雨/阴/夜档。
- **metro 口径统一**：`r517_corpus_matrix.csv` metro 行 `0 图 1 段 → 2 图 3 段`，`gap_detail` 加注"以 `r517_learn_metro_sources.md`（有抽帧）为准，旧 0图1段 为 S4 重跑未更新"；roadmap §1.2b 的"冲突未抹平"段改为"已解决"。
- **逐类反例**：接受现状（maze/highrise 仅全局反例），挂 L-5，不回退 L-2。
- **复跑**：`node --check` 两文件退出码 0；`_r517_p1_selftest.mjs` 通过——2000 次抽签 day 1276 / dusk 299 / night 216 / predawn 209；四档 fog_end 均 104.12（shortSide 231.3792）；无 `shortSideM` 时回退旧值（fogEnd 14000u / farz 15000u）。
- **新观察（未改，待决）**：派生雾只看短边、与档位无关，故 **predawn 雾距现在与 day 相同**（旧 predawn 固定 3800u≈96.5m 不再生效）；若要保留破晓近雾，需给档位乘子。
- 信度 **8.0/10**（数值未变、语法与自测通过；画面层仍未编译验证）


## R-P1c（2026-12-12）：破晓近雾——档位乘子由语料反解 + 回退，day 回归逐位通过

- **反解（`tool\_r517_p1b_mul.py`，源 `reports\r517_official_light_ratio.csv` 按 `regime` 分组）**：day n=7 P50 **63.50m**（基准）；dusk n=6 P50 **57.15m** → 乘子 **0.900**（≥3 图，语料可用）；night n=11 P50 76.20m（比值 1.200，本裁定未授权，取 1.00）；**predawn n=0 → 无语料值，用回退 0.55（未由语料验证）**，裁定第 5 条"偏离 ±0.1"因无样本无法触发。
- **实现**：`deriveFogByShortSide(shortSideM)` 保持纯函数、签名不变；乘子在 `decideWeather` 内按"clamp[45,150] → ×档位系数 → 20m 硬下限 → ×天气修正 → farz=1.5×最终雾终"施加（`weather.mjs` **L63** 常量，L163 起是施加链路）。
- **口径倒退一处（为守回归）**：20m 硬下限只守雾终，不守雾起——否则 day 档 metro/wheat/maze 的 fog_start 会被顶到 20.00（19.28/18.16/11.25 全变），直接触发裁定 3 的 FAIL 条件。
- **行为变更一处（已告知）**：`farz` 改跟"最终雾终"后随天气修正缩放（原实现不随天气变），如 rain+day+231m：雾终≈35.4m、farz≈53.1m（旧固定 156.18m）；如需 farz 不随天气，一行改回。
- **回归**：`node --check` 退出码 0；selftest 通过；按图名比对 CSV 五列 `fog_start_m/fog_end_m/farz_m/key_fill_ratio/sun_r_minus_b`，**15/15 不一致 0，REGRESSION PASS**；`r517_r_p1_weather_params.csv` 未改动。
- **四档对照（clear，shortSideM=231.3792）**：day 26.03/104.12/156.18；dusk 23.43/93.71/140.56；night 26.03/104.12/156.18；**predawn 14.32/57.27/85.90**（期望 ~57m，实测 57.27m）。
- **待决**：官方 night 比值 1.200，本轮按回退 1.00；若要 night 也走语料，改 `TIER_FOG_MUL.night=1.2` 一行。
- 信度 **7.5/10**（day 回归与四档数值是实跑；扣分：predawn 乘子无官方样本支撑、farz 随天气缩放属行为变更、画面层仍未编译验证）


## R-P1d（2026-12-12）：night 乘子采信语料 = 1.2，day 回归仍逐位通过

- **裁定 1 落地**：`TIER_FOG_MUL.night` 1.00 → **1.20**（`weather.mjs` L63–68），依据官方 night **n=11**、P50 **76.20m** vs day 63.50m；night 实测（clear/231.3792m）雾终 **124.94m**、雾起 31.24m、farz **187.42m**（用户算 187.41 属 124.94×1.5 的舍入口径，差 0.01m）。
- **风险登记（已写进代码注释）**：夜档雾色 `24 30 46` 偏暗，雾距拉到 124.94m 后远景可能纯黑；**T 阶段必须加夜景机位专测，确认过暗只调雾色亮度、不许回退乘子**。
- **裁定 2 落地**：farz 保持 `1.5×最终雾终` 并随天气缩放（rain+day+231m：雾终 35.40m、farz 53.10m），不改回；理由 1.5 是覆盖比不是绝对距离。
- **裁定 3 落地**：20m 硬下限只守雾终、雾起严格 0.25×雾终，用户批准（maze 11.25m 贴地雾符合主题）。
- **回归**：`node --check` 0；selftest 过；CSV 五列 **15/15 不一致 0，PASS**；`r517_r_p1_weather_params.csv` 未改（night 改动不影响 day 档）。
- 信度 **8.0/10**（语料 n=11 支撑、回归实跑；扣分：夜档过暗风险未画面验证）

### 第九批（R-P2a NAV 补测，2026-12-12）
- **blocker 解除**：裸探针图报 `No valid walkable seed positions` 的根因是缺“物资点组”点实体；实体二分 7 档 + 裸房 3 档实证：`info_player_start` 单点不够，`weapon_*_spawn` 组（弹药/医疗/燃烧瓶/管雷/止痛药/道具/手枪/冲锋枪/连喷）+1×`info_zombie_spawn` 才成立（`Generating Navigation Mesh...`）。引擎源码 `nav_generate.cpp:3347` 只查 `info_player_start`，与本机现象不符，机制细节未查清。
- **补点不动几何**：`r517_relief_probe.py` 加 `navgen_spine()`（10 点实体/图），重编译后 Z 跨度 14.224/15.215/18.923 m、可走 21,940.0/20,193.9/22,833.8 m²、密度 54.85/50.48/57.08% 与补点前**逐项一致**；vbsp 三张 attempt1、0 error 0 leak。
- **NAV 主连通实测（GUI 一次会话三张）**：terraced NAV 134,854 B、506 区域、1 块、**100.00%**；canyon NAV 290,609 B、959 区域、7 块、**51.30%**；settlement NAV 77,226 B、354 区域、1 块、**100.00%**。
- **R-P2a 判定：PASS（2/3 全达标）**。terraced/settlement 四项全过；canyon 仅 NAV 未过，属**几何问题**（6 级岩架无 ≤40° 上壁通路、壁外填方体顶面被 nav 布区），非 NAV 生成问题。
- **canyon 返工建议（一处）**：`build_canyon()` 谷壁 38°→≥45° + 每级岩架内缘加 ≤32° 坡道落到谷底 + 壁外填方顶面改 ≥45° 斜面；密度现 50.48%，改后落在 R-P2b 峡谷类 **52–65%** 目标区间。
- **口径固化**：新增 `tool\r517_measure.py` 为唯一测量实现（Z 跨度/密度/主连通），`nav_main_con()` 复用之 `r494_nav_conn_audit.audit_one()`；探针脚本改 import + 常量一致性断言，删除旧内联实现；`reports\r517_relief_probe.csv` 已按实测回填（含 nav_bytes/nav_areas/nav_comps）。
- **收尾核对**：left4dead2/vbsp/vvis/vrad 残留进程 0；三张图游戏侧 loose .bsp/.nav 均已清理（脚本 `LOOSE_CLEANED`）；遗留 22 个 `.navNN` 备份与诊断 `r517_diag.nut` 已送回收站。
- **未定观察**：navgen 跑图后工程侧 BSP 由 26 万 B 变约 180 万 B（lump 表逐项相同、末尾多 +1.53 MB），成因未查清，接入前须单独排查。
- 信度 **8.5/10**（三张 NAV 真机实测、字段全部来自文件；扣分：种子机制细节未查清、BSP 体积异常未定因）

### 第十批（canyon 返工 + BSP 改写定案 + R-P2b 接入范围，2026-12-12）
- **canyon 返工一轮达标**：谷壁 38°→45–77° 前缘陡坎、6 级岩架各加 ≤32°（实约 30°）坡道宽 400u、壁外平顶填方改 ≥50° 斜面（底面下沉 z=-300 以消 FloatPlane 退化面）、去掉被谷底地板盖住的埋地沟渠、岩架带 y 1500u→1700u。主连通 **51.30%→100.00%**（959 区 7 块→554 区 1 块），密度 **50.48%→61.33%**（20,193.9→24,531.7 m²），Z 15.215 m 不变，vbsp 0 err/0 leak，NAV 144,103 B。未用第二轮。
- **回填后 R-P2a 三张全过**：terraced 100.00%/54.85%/14.224 m、canyon 100.00%/61.33%/15.215 m、settlement 100.00%/57.08%/18.923 m。
- **BSP +1.53 MB 定案**：就是 nav_generate 首跑改写（R338 记录成立）。canyon 302,520→1,838,756 B（+1,536,236 ≈ +1.465 MB）：PAKFILE +1,489,389 B（末尾 ZIP 条目 `prps`）、LEAF_AMBIENT_INDEX(_HDR)+5,856、LEAF_AMBIENT_LIGHTING(_HDR)+40,992（裸图没跑 vrad，环境光 lump 原为空被填）；几何/实体/刷体 lump 未变。第二遍 DELTA=0、`NAV_HEADER bsp_size=1,838,756`、`nav_header_patched=none`。三张图 BSP 与 NAV 头全部对齐（1,791,972 / 1,838,756 / 1,805,440）。**修正 §10.6 的错误表述**（旧结论“lump 表逐项相同”来自解析字段读错）。
- **R-P2b 接入范围**：只接 terraced 与 settlement；canyon 四项已全过但列为候选，等下一轮放行。
- **同输入两跑自洽**：`r517_measure.py` 连跑两遍，terraced（14.224/21,940.0/54.85/100.0）、settlement（18.923/22,833.8/57.08/100.0）四项**逐位一致**；`D:\L4D2_Work\_r517\selfcheck_r_p2b.json` 存证。附注：nav_generate 非逐字节确定（settlement 两次 NAV SHA 不同），验收只能认 measure 四项，不能认 SHA。
- **工具注释**：`tool\nav_generate_map.ps1` 的 `-NavPass` 段新增【R517 复测】注释（改写体积、lump 归属、第二遍 DELTA=0 与头部对齐口径）。
- 收尾：残留进程 0；游戏侧 loose BSP/NAV 已清。
- 信度 **9.0/10**（返工前后均为真机实测、lump 级 diff 与两次 navgen 日志齐备；扣分：`prps` 条目业务含义未查、nav 非确定性的具体来源未查）

## R-P2b 收口与「同 seed 必同图」不变量（2026-12-12）

### 硬性不变量（写进代码规范，长期有效）
1. **同 seed 必同图**：给定同样的参数与 `--seed`，coord2map 输出必须逐字节可复现。
2. 任何新增随机调用必须走 `rngFor(tag) = mulberry32(base ^ hashTag(tag))`，每个调用点用自己的 tag 派生独立流；禁止共用一个全局序列。
3. 禁止裸用全局随机函数（`Math.*random`）；确需真随机的入口（如 `--random` 取种）必须显式标注 `[R517 已替换]`。
4. 新增调用点不得让已有点的序列位移——这条靠"每点独立 tag 流"保证。

### 实测证据
- 同 seed 三跑（`--seed 424242`，`--offline` 缓存同一份 OSM）：体积均 12,415,788 B，SHA256 均为 `564BAD28E0C76B696EB7EBBC0BB570D3CA5E8462AA335A3810E036735592F5F9`，逐位相同。
- 旧基线 `0E8DE07B…`（12,416,200 B）作废：诞生于 `Math.random()` 未收编时代，自身不可复现，不能当基准。
- `grep Math\.random tool\coord2map.mjs` = 0 命中；`node --check` 退出码 0。

### 地形层高度口径（用户 2026-12-12 裁定）
- crest 固定 600 u（≈15.2 m）；任何档位、任何 site 短边，Z 跨度 ≤22 m（既是美术口径，也是 vvis leaf 数 / 32 位进程编译安全口径）。
- 宽度不足的部分用 46° 锯齿折面横向消化，禁止靠继续抬升吃宽度。
- `reliefField()` 内置断言：Z 跨度 >22 m 直接抛错，不许静默生成。

### 装配顺序（R-P2b 编辑点 3 的最终位置）
- 地形层装配块从「道具落点之前」后移到「写文件之前」（`let vmfText = doc.toString();` 之前一行）。
- 原因实证：先铺地形会让其后生成的 38 个 `prop_static` 成批消失（地形刷体进入占位/避让判据）。
- 后移后隔离验证通过：去 `"id"` 行后 diff = 1710 加 / 0 删，且只有两个 hunk —— `+1650`（地形层刷体，world 段）与 `+60`（10 个种子物资点，entity 段）。

### 预授权规则表（2026-12-12 起生效，跨包仍停一次）
免等自动继续：① 同 seed 三跑 SHA256 与体积全一致；② off/on 隔离差异只在 terraced 刷体与 10 个种子物资点；③ 任一档 Z ≤22 m 且断言未触发；④ vbsp 0 error / 0 leak；⑤ r517_measure 四项全达标；⑥ studiomdl 0 error 且 .mdl/.vvd/.vtx/.phy 齐全；⑦ 资产批内单变体失败但同类其它变体成功（最多重试两次）。
必须停下等裁定：① 任一硬门 FAIL 且成因未定；② 需碰 15 图 / build_final / coord2map 主流程之外的结构性改动；③ 需装软件、改系统设置、动网络下载；④ 单批超 2 小时或同图连续崩溃/OOM 两次；⑤ 需放宽任何判据（永不自行决定）。

## R-P2b 第二轮实测与两条裁定（2026-12-12，续）

### 三张 on 图实测（seed 701/702/703，--no-osm --radius 100 --terrain-amp 0，短边 211.4 m）
| 档 | relief 带数(可走/≥40°) | relief 层 Z | vbsp | BSP | 整图 Z 跨度 | 整图密度 |
|---|---|---|---|---|---|---|
| terraced | 13(5/8) | 13.93 m | 0 err / 0 leak | 3,641,120 B | 95.834 m | 46.57% |
| canyon | 25(13/12) | 14.00 m | 0 err / 0 leak | 3,810,504 B | 97.739 m | 72.56% |
| settlement | 11(4/7) | 14.97 m | 0 err / 0 leak | 3,743,304 B | 98.882 m | 80.39% |
密度硬门（50–62%）3/3 FAIL → 按规则表停手，navgen 未跑（主连通为空）。

### 通用规则（新增，长期有效）
**实体放置必须先做边界余量检查**：任何成组铺开的点实体（nav 种子脊等），锚点必须满足"中心 ± 半组宽"落在世界封边之内；否则最外侧实体落到 void，vbsp 直接 `**** leaked ****`。
实证：terraced/canyon 首轮各飘一次 `Entity weapon_pipe_bomb_spawn (-4353.00 ... 36.00) leaked!`；修法=锚点加 384u 余量 + 放不下换带 + 兜底全场居中；修后三张 leak=0，terraced BSP 少 259,792 B（3,900,912 → 3,641,120）。

### 裁定 1：密度仍判整图（不许缩到 relief 层）
- 理由：该指标量整图非可走体量；官方中位 36.7%、我们 92%，差距在整图。
- 50–62% 只是通向 36.7% 的**中间站**，不是终点。
- 配套结构性改动已批准：relief≠off 时**地形层接管可走地面** —— 底图地坪不再全幅生成，只保留建筑足迹内承台；relief 高度场在建筑足迹与道路走廊内钳到对应标高（不悬空、不穿墙，走廊连续可走）。
- 执行方式：先 terraced 单张样板跑四项，样板过再铺 canyon/settlement；样板不过即停手回报。
- 另做 A/B 实证：关掉底图地坪、只留 relief 地面，同 seed 跑一次，看密度是否从 72/80 掉下来。推断不写进结论。

### 裁定 2：Z 口径拆两层
- 地形层 ≤22 m：全局硬约束（三档 13.93/14.00/14.97 已闭环）。
- 整图 Z：先不设统一硬顶（90 m 级来自合成模式自带塔体，一刀切会误伤 highrise）。
  改为**熔断规则**：整图 Z > 同题材官方 Q3 的 2× 时停手，并报出 z_max 由哪个实体贡献；不许静默通过。
  待办：用官方 24 张按题材分档统计 Z 跨度 P50/Q3，出分档表后再定各题材窗口。
- 附加：任何 z_max >40 m 的实体必须可进入或承载玩法（塔体需内部通道/楼梯）；纯装饰高塔不许超 40 m —— 假体量禁止（Pinetown 教训）。

### 裁定 3（2026-12-12）：取消"全幅地坪接管"结构改动 —— 已裁定不做
理由：terraced 仅靠 relief 几何加宽即由 46.57% → 61.98%，证明无需动底图地坪；接管需改 buildProceduralHeights 主流程并保证建筑不悬空/走廊不断，风险与收益不成比例。此条从待办划掉，以后不再翻出。

### 裁定 4（2026-12-12）：密度设计目标取中段 55–58%（判据仍 50–62%）
- 贴边视为不达标（61.98% 距上限仅 0.02 点属哑弹；canyon 早前 50.48 贴下限同类问题）。
- terraced：±2500k → ±2350k（按实测定）。
- canyon/settlement：用**边缘体量填充**（围墙/密林/水域/建筑体块）压密度，不许动地坪与测量口径。
- 填充必须"能看、能用、有理由"：围墙有门洞与断裂、密林有层次与通道、水域有岸线与桥/涉水点；禁止实心大方块凑数（假体量）。

### 通用规则（新增）：判据是区间时，设计目标必须取中段，贴边视为不达标
适用于以后所有数值参数。

### 裁定 5（2026-12-12）：主连通立刻补测
terraced 调宽后先跑两遍 navgen + 主连通；<95% 立刻停手报断点位置（坡脚/台面边缘/走廊口），由用户决定修几何还是改口径。

## 裁定 6（2026-12-12）：A/B 两类处置口径
- A 类（块 z_max>40 m 的孤立屋顶）**优先 func_playerclip 封顶**，不许为 nav 把屋顶掰成 ≥40° 斜顶（掰斜顶改建筑观感＝为判据破坏美术）；只有本就是坡屋面/棚顶的才用倾斜。
- 主块 z 到 77 m 说明塔体内部存在真能走上去的通道 → **保留，不许顺手把塔体降高**。
- B 类改之前必须先出「断口局部清单」（哪段 x、贴哪块台面、断口宽多少），再加宽到 ≥400 u 或增设第二条，实际坡角 ≈30°。
- 施工顺序：A、B 两步都做完再统一重编译 + 两遍 navgen + 重测四项，不许每改一步编译一轮。
- 封顶减分子后若密度掉出 55%，用 ±2200k 一类带宽回调补回 55–58%，不许停在 50% 边缘。
- A+B 都做完仍 <95% → 停手报剩余断点，**用户点头前不许改阈值**。

### R-P2b terraced 35 块诊断实测（2026-12-12）
`reports\r517_terraced_comp35.csv`（35 行）。主块 2,301 区 / 块外 544 区（80.88%）。
块外归类：A（块 z_max>40 m）21 块 / 255 区；B（块 z 全落 −2..22 m）10 块 / 230 区；C 3 块 / 59 区。
算术：只修 B → 上限 88.9%；只封 A → 上限 89.8%；两类都做才可能到 100%。主块自身 z 范围 1.25..77.11 m（塔体内部通道已在主块）。

### A 类封顶实现（已落盘，vbsp 已验证）
`tool\lib\r517_roofcaps.json`（21 条封顶板，由 CSV 生成：bbox 各外扩 96u、z 下探 16u 上探 96u）；
`tool\coord2map.mjs` 地形层装配块内新增 `opt.relief === "terraced"` 时发射 `func_playerclip` 板（`brushEntityMulti`，材质 TOOLS/TOOLSPLAYERCLIP），出界按场地包围盒裁掉。
实测：`D:\L4D2_Work\_r517\rp2b\on\r517_on_terraced_cap.vmf`（2,781,785 B，21 个 func_playerclip）→ vbsp **0 error / 0 leak**，BSP 3,631,088 B。

### B 类待查（成因未定，按规则停）
B 块实测 z 为 4.51..10.28 / 3.98..11.08 / 13.72 / 18.07 / 19.23 / 25.12 / 15.37 m，**与 relief 台面标高 0 / 256u(6.5m) / 512u(13m) 不对应** → B 块很可能不是"台面边缘断口"，而是底图建筑低层屋顶（同类假体量，只是低于 40 m）。处置前需先定位其几何来源，不许按"台面断口"直接加坡道。


## R517 任务C（2026-12-12）：五条裁定入账 / 密度门新结论 / 官方 Z 跨度分档表

### 一、今天五条裁定（按用户原话口径概括，不改写判据）
1. **A 类屋顶优先 func_playerclip 封顶**：不许为 nav 把屋顶掰成 ≥40° 斜顶；只有本就是坡屋面/棚顶的才用倾斜（掰斜顶改建筑观感＝为判据破坏美术）。
2. **主块 z 到 77 m 说明塔体内部有真通道 → 保留，不许降高**：塔体内部存在真能走上去的通道，不许顺手把塔体降高。
3. **B 类改前先出断口清单**：先出「断口局部清单」（哪段 x、贴哪块台面、断口宽多少），再加宽到 ≥400 u 或增设第二条，实际坡角 ≈30°。
4. **两步做完再统一重编译**：A、B 两步都做完再统一重编译 + 两遍 navgen + 重测四项，不许每改一步编译一轮。
5. **A+B 都做完仍 <95% → 停手报断点**：报剩余断点位置，用户点头前不许改阈值。

### 二、新结论（实测，带来源）：密度门目前量的是底图层，不是地形层
- 42 点 drop 射线采样（`tool\_r517_drop_probe.py`，取样坐标表在脚本内）：只有 **2 点**露出 `concrete/concrete_floor_01` @256 u；其余命中底图 `blend_sidewalk`（715–808 u）/ `blacktop`（−72..981 u）/ `skybox`（−256 u）。
- 整图 `D:\L4D2_Work\_r517\rp2b\on\r517_on_terraced.nav` **2845 个 nav 区，0 个落在 0/256/512 u 三档**（独立复算同值）。
- 纯地形探针 `D:\L4D2_Work\_r517\relief\relief_terraced\relief_terraced.nav`：**506 区**，标高众数 **0 / 6.5 / 13.0 m**（三档台面 0 / 256u / 512u）。
- 措辞口径：地形层**绝大部分被底图行走面覆盖、局部仍露出**；不写成“整层完全埋住”。

### 三、通用规则入账（长期有效）
- **判据为区间时，设计目标必须取中段，贴边视为不达标**（适用于以后所有数值参数）。
- **实体放置必须先做边界余量检查**：成组铺开的点实体（nav 种子脊等）锚点须满足“中心 ± 半组宽”落在世界封边之内；修法＝锚点加 384u 余量 + 放不下换带 + 兜底全场居中（terraced 种子脊实证，见前述 leak 记录）。

### 四、官方 Z 跨度分档表（任务C产物）
- 明细：`reports\r517_official_z_by_theme.csv`；汇总：`reports\r517_official_z_summary.csv`。
- 样本：**24 张官方**（c1m1–c5m5，含 `c5m1_waterfront_sndscape` 声学变体，口径同 `r517_learn_official_route_baseline.md` §1）；**排除自制 3 张**：`chengdu_cam.bsp` / `chengdu_min.bsp` / `curling_stadium.bsp`（依据 `r517_bsp_five_families.md` §范围说明，自制图）。
- 口径：z_span 取 `tool\r517_measure.py` 的 `z_span(bsp)`（非 tools 面顶点包围盒，1 u=0.0254 m），本任务只 import 复用、未改该模块；P50/Q3 用**最近秩法**（升序后 rank=ceil(p·n)，取第 rank 位）；样本 n<3 的题材只写“假设/样本不足”，不设阈值、禁止当阈值用。


## R517 结构裁定（2026-12-12 23:10 轮）：裁定 9 / 10 / 11 + 写作用语规矩 + 两条实测补记

### 裁定 9（R-P2b 收口范围）：只验 terraced
- canyon / settlement 推迟到 R-P5 一并验；状态写法固定为「结构同源（同一 reliefField、同一套坡度带判据，差异只在 bands 参数），未单独实证」。
- 理由：再为两档各烧一轮编译 + 两遍 navgen 等于把探针当交付物做。

### 裁定 10（主线不再被地形卡住）
- terraced 这轮到点即收口 R-P2b：过 → 进 R-P3；不过 → 地形层标记「未通过」，主线仍进 R-P3（relief 默认 off，不影响路网与字段接线），地形转独立支线，R-P5 前必须合并。
- 禁止「地形又出新问题 → 全队再等一轮」的循环（今日已循环四次）。

### 裁定 11（B 腿旁路限时）
- 自写 SMD/QC → studiomdl 通路测试 90 分钟封顶；通 → 做植被 9 变体；不通 → 写清卡点（SMD 语法 / QC 参数 / studiomdl 报错行），不装插件、不改路。

### 写作用语规矩（长期有效）
- 未实证的东西不许写成「待办」；必须按「结构同源、未单独实证 / 已实测 FAIL 成因未定 / 已停手待裁定」三种状态之一如实标注。

### 实测补记
1. 官方 24 张 Z 分档表（`r517_official_z_summary.csv`）「城市楼宇」n=6、P50 102.80 m、Q3 142.85 m；整图 Z 95.8 m（terraced 95.834 m）对该题材不触发熔断（2×Q3=285.70 m，≈285 m）。整图 Z 从此按题材判，不再拿 22 m 卡整图；22 m 只管地形层。
2. 动态射线起点复测：复现自 `tool\_r517_calib_start.py` 运行输出（该脚本运行时改 `r517_measure` 模块常量、不改源码）——旧 cap BSP start=1000 → 57.54%（139,350 格 / 23,015.2 m²）；旧 cap BSP start=4000 maxt=4200 → 100.36%（243,049 格 / 40,142.2 m²）；b2 start=1000 → 31.77%（76,935 格 / 12,706.7 m²）；b2 start=4000 → 100.36%（同数）。两张图在 start=4000 下都 100.36%，说明 terraced 地形按构造铺满全幅可走面，是设计问题不是仪器问题——对应裁定 8「非可走 ≥35%」。
R517 密度目标带（2026-12-12 裁定 12）：P25–P75 = 50.18–79.59%（n=24；nav 质心 23＋几何近似 1；明细 r517_official_density_ours.csv，口径说明 r517_density_metric_note.md）。
- 取整误差上界 ≈+0.76 点（16 u 栅格 / 200 m 窗；覆盖 +0.355% 与边界半格 +0.406% 叠加，算式见 r517_density_metric_note.md「栅格取整误差上界」），c5m5_bridge 100.15% 落在此界内，属口径内正常值。

### R-P3 实测（2026-12-12，--no-osm 合成路网，小样本注明）
- 样图：`D:\L4D2_Work\_r517\rp3\rp3_route.vmf`（3,089,316 B）/ BSP `rp3_route.bsp`（3,951,300 B）；vbsp 退出码 0、leak pointfile 0；数字来源 `D:\L4D2_Work\_r517\rp3\rp3_verify.json`。
- 四项（来源 rp3_verify.json）：
  1. 路宽 [216,216,112,112,153]，全段 ∈[45,256]；
  2. P50=153 u ∈[130,170]；
  3. 主干中缝草出现率 1.00（4 草带覆盖 2 主干段）；
  4. 直角路口 0（4 路口全 chamfer）；过渡带存在（dirt 路肩底基每段一块，59 笔刷）。
- **小样本注明**：本次为 --no-osm 合成路网，路段样本仅 5 段，P50 结论属小样本；OSM 真实路网循环未改动。
- 遗留两条：① 日志 2 条 `Error loading studio model`（striped_barricade / furnituremattress001a 缺 MDL，既有道具资产缺口，非 vbsp 编译错误）；② 桥面 boardwalk 暂用 `concrete/blend_sidewalk_01` 作 decking 代理（VPK 无独立木板材质名），后续可换真木板。

### B 腿状态（裁定口径，2026-12-12）
- 九变体（草3/灌3/树3）一律记「**已编译、未实机目视**」，不写“完成”；九个变体的路径与面数表已在 `tool\blender\R517_ASSET_BATCH1_RECEIPT.md`。

### 裁定 17（2026-12-13）：R-P5 首图 NOT PASS 收口定封顶
- R-P5 首图 NOT PASS 的收口方式定为**装饰屋顶封顶，R-P5 后评估是否补楼梯井**，本轮不许补楼梯井。理由：R-P5 用途是把流水线跑通、拿到第一张可用载体图，不是把这张图做成最终美术成品；18 图视觉改动仍冻结，统一在 R-P5 重出；在载体图上做交付级工序方向错。
- #2（222 区 z2299.03~2515.91）/ #3（83 区 z2012.93~2312.33）按装饰屋顶封顶，沿用 `r517_roofcaps.json` 的 `func_playerclip`，包围盒外扩 96 u、z 下探 16 u、上探 96 u，追加进原文件不另开。
- #4（22 区 z1563.03 平层）/ #5（21 区 z2454.17）/ #6（19 区 z2532.46~2546.11）先判有无坡道/台阶/梯子通路：有通路=连通失败要查阈值、不许封；无通路才封；z 1563 平层标出与主块可走面的高差。
- 复测三件：主连通 ≥95%（到 95 即收口，不追 100%）、地面层密度仍在 50.18–79.59%、上层占比只登记；封顶不改贴图光照，BSP 体积变化记账。
- 剩余不足 5% 的碎片登记留 T 阶段统一处理。

### 裁定 19（2026-12-13）：审阅套件分两层（L1 判定 / L2 叙事）
- L1 工程图（判定层，口径不变）：顶视正交、比例准确、BSP+NAV 叠层、带比例尺与指北、可走/非可走色块；判据只认 L1，L1 缺图按未通过。
- L2 叙事图（表达层，不按比例）：必备要素①章节色条（编号+色+一句功能描述）②路线方向箭头（可走路线一色、地下/高层段虚线）③POI 标签（出生点/安全屋/物资点/开关点/地标，坐标取自实体）④换关点/接口符号（没有就留空位，不许编）⑤图例 +「总图不按比例 · 非游戏截图」图注 + relief 档位 ⑥局部放大 inset（每图一个，选最易走错的路口或接口，附两句读图说明）。
- 数据源硬约束：L2 节点/边/POI 必须从 coord2map 路网与实体坐标导出 JSON 生成，禁止手绘估位置；比例可夸张，连接关系不许编，画的每条线必须真实走通。
- 纪律：L2 坐标不可信，连通率/密度/Z 任何结论只从 L1 与脚本产物读。
- 节奏：先 1 张样张（r517_rp5_first_takeover）→ 用户看懂再推；15 图先只做 3 张（首图 + 2 张不同题材代表），其余留交付前；单张估 1–1.5 h。
- 成本：每图 L1+L2+6 机位共 +20–30 分钟起，15 图合计 +5–8 h；T 阶段预算 15–22 h → 20–30 h（用户明确要求，质量优先）。

### 已知缺口：campaign 层未实现（2026-12-13）
- 15 张是并列题材图，没有「第一关看见、第二关走到」的跨关天空盒与共用接口白模，也没有换关点；**不在 R-P5 做**，是否要做属独立阶段，等用户定，不许塞进 T 阶段。

### point_viewcontrol 机位方案备查（依据裁定 18(4)，视为已批准，2026-12-13）
- 机位禁用 setpos（穿 leaf 空洞全黑，已踩过坑）。
- 每图 6 机位：出生点第一视角 / 主路径中段 / 关键防守战斗空间 / 最高可走面俯视 / 边界远景（天空盒雾包围感）/ 材质光照近景。
- 每机位固定 FOV，记录 entity 名与坐标朝向，跨版本可比。

### 裁定 20（2026-12-13）：L2 叙事优先
- **色 = 章节身份**：15 图一张一色，色值统一登记在 `reports\r517_l2_palette.json`（主代理已建好，15 个色相均匀取样色 + campaign 灰底占位 #7E8794，3,221 B）；跨图不许临时改色、不许两章撞色；图例必须写明「色 = 章节」，每个色块旁标章节名与一句功能描述；只写「可走路线」一种颜色属图例失职，按不合格。
- **叙事三元组必带**（缺一项不合格）：目标（撤离/开闸/守点/取物）、压力（敌人从哪来/何时打/有无坦克位）、节奏（快段/喘息点/回撤段，标在路线具体哪一段）。
- **叙事必须有数据来源**：目标←安全屋/开关/救援点实体；压力←怪物刷新点与物资点分布；节奏←路网长度与转角密度；每条叙事标来源实体或路段；编造叙事按重大错误。
- **箭头语义固定**：只表示玩家实际推进方向（出生点→目标），不许画设计意图方向；地下/高层用虚线 + 层号，层级不用颜色（颜色已被章节占用）。
- **换关点**：没有就留灰底占位 +「campaign 层未实现」，不许画假接口。
- **成本**：单张 L2 由 1–1.5 h 上调到 1.5–2 h；节奏仍是 1 张样张 → 审 → 再 3 张，15 图不批量。
- 原则：L2 是讲故事的地图，不是量图；讲不出故事就是没做完。

### 裁定 21（2026-12-13）：颜色退出评审，评判标准改回结构（配色锁死、评审权重 0）
- `reports\r517_l2_palette.json` 一次生成、锁死，后续全沿用；L2 评审表里「颜色/配色」权重记 0，不参与打分与返工。
- 结构项权重 70%，五项缺一不合格：①剖面与高差带（几层/层间高差米/哪层能看见哪层，必须画出来）②咽喉点与开阔面交替（标 choke/open，每图 ≥2 个 choke，宽度取几何真实宽度）③视线与遮挡（互视与被墙/屋顶/高差挡死的位置关系，L4D2 命门）④路线长度与节奏段（快段/喘息段用路网真实长度，标在图上，不按比例但长度关系真实）⑤目标点与出生点关系（方位角 + 直线距离，方向可信比例不可信）。
- 叙事项权重 30%：目标/压力/节奏三元组，每条指到实体或路段，编不出标「数据不足」。
- 唯一评审问题：读完能否说出「这关怎么打、哪儿最危险、怎么走」；说不出即不合格。
- 颜色只留两用途（章节标识 + 已实现/占位区分），其余差异用线型/符号/文字。
- 原则：颜色是叙事的附属品，定一次就锁死；图的功夫全在结构能不能读出来。

### 裁定 23（2026-12-13）：15 图冲刺四条不许违
- 不许批量盲跑：先跑 2 张试点（不同题材，其中一张必须是城市楼宇），把 L1 平面图 + 6 机位 + 四项数全部看完、确认无同类缺陷才放量剩下 13 张；问题在试点阶段改。
- 一张一结：每图四项（主连通 / 地面层密度 / 上层命中 / Z 与 vbsp）齐了才进下一张，不许攒到最后算。
- 不许写「近似通过」：主连通 <95% 即未通过，台账禁写「基本健康/接近达标」；封顶后仍不足的逐条记账留 T 阶段，不许静默略过。
- 资产状态口径不许松：B 腿未做引擎内实机目视前一律写「已编译、未实机目视」；15 图首批必须含一次植被实机目视（选有草灌树的图，3 个距离上看剪影与贴图），不做完资产不进「完成」栏。
- 补充：时间压力不许削验收项——观察套件（1 平面 + 6 机位 + 3 数据图）与 NAV 复核不减免，赶不上就报「未完成」，不许降标准交差。

### 裁定 24（2026-12-13）：每图机位 6 → 24
- 固定矩阵 6 维度 × 4 机位：①出生点 4 向（朝前/左/右/回望）②主路径按真实长度均分 4 段各 1 点 ③咽喉点取真实最窄 4 处（按宽度 u 排序）④战斗/防守点取物资与刷新点最密 4 处 ⑤垂直层 4 层各 1 点（含俯角 ≥15° 下视、至少 1 仰视）⑥边界与近景 4 个（天空盒/雾/包围感 2 + 材质光照近景 2）。缺格即不合格。
- 硬约束：一律 point_viewcontrol、禁用 setpos；拍前确认 leaf 有效，无效换点重拍，不许交黑图；24 机位不许重复坐标朝向（夹角 <5° 且距离 <64 u 判重复）；至少 8 个机位带高差（俯角 >15° 或仰角 >10°）；每机位记编号/维度/xyz/pitch-yaw/FOV/层号/路网段 id，落 `reports\r517_shotindex_<map>.csv`；每图出 1 张 6×4 contact sheet；命名 `r517_<map>_shot_<维度>_<序号>_<x>_<y>_<z>.png`；拼版自检——超 6 格像同一处即判布点失败重排。
- 成本：每图 25–35 分钟拍摄 + 10 分钟拼版索引；15 图合计 +9–11 小时；T 阶段预算 20–30 h → 28–40 h；仍一图一结不许攒批。

### 裁定 25（2026-12-13）：24 机位逐格判读清单
- 每图产出 `reports\r517_read_<map>.md`，3–5 条问题，每条 = 机位编号 + 问题类型 + 证据 + 归因；归因只有「单图缺陷 / 系统性缺陷」，系统性缺陷必须指到生成器参数或资产文件名，指不到写「归因未定」，不许猜。
- 六维度逐格判读要点：出生点（3 秒能否读出主路径 / 有无开门见墙 / 穿帮）；主路径（双辙中线、宽度档位 192–256 · 96–128 · 152–155 u、无意义长直道、转折引导物）；咽喉（宽度容人容车留掩体、双侧掩体、高处压制）；战斗点（物资可见可达、死角、撤退路径）；垂直层（互视与压制、看得见走不到、落差靠斜坡非直立墙）；边界（天空盒接缝、雾与远裁剪、材质接缝、光照死黑过曝）。
- 汇总：系统性缺陷并进 `reports\r517_problem_ledger.csv`；同一类问题在第 3 张图重现即升级「生成器缺陷」，停改参数不许继续铺图。
- 盲区条款：允许盲区；影响结论时可加最多 4 个补充机位 S1–S4，写明理由，进索引不计入 24。
- 判读顺序：先看拼版扫全局 → 只对疑问格看原图 → 最后写结论，禁止逐张细看 24 张原图。

### 裁定 29（2026-12-13）
- 封顶手段换成生成后导航清理：`nav_trouble_report orphan` → 逐区 `nav_delete` → `nav_analyze` → `nav_save`；不能批量则离线删孤立分量重写 + `nav_load` 回读验证；playerclip 留管玩家不管 AI；禁止实心 brush 抬屋顶。（状态：单流程通过 · 未集成；根因未明前不接主链、不写标准工序——裁定 33）
- `nav_max_view_distance` 三档 6000/4000/2000 插队排在封顶之前。
- 区面积单独立项、目标每区面积 P50 ≤3 m²（官方中位 2.27 m²、我们 6.58 m²、最粗 13.48 m²；每 m² 信息量我们 143 B vs 官方 488 B），手段先做对照实验（网格细化/微起伏/道具打断），不许直接改判据。
- navgen 必须完整 `nav_generate`（承认 15 张 CHECKPOINT 0/15 是 cfg 绑 `nav_generate_incremental` 导致）。
- 新硬验收：CHECKPOINT 覆盖 0.1%–5% + 必须有 NO_MOBS 位，缺一即判 navgen 未完成；checkpoint 实体按第 5 章安全室五要件核对类名与位置。
- 排程：navmax 三档 → 完整 navgen+analyze 验收 → 孤立清理 → 首图四项复判 → 试点 2 张（24 机位全标准不打折）→ 15 图放量 → 24 机位全量；L1 单口径（NAV 口径主图 + 几何可走面图另出）；书稿合并不重写。

### 裁定 32：analyze 判断的四条交叉验证（2026-12-13）
- A 正向对照：quicksave 1 vs 0 属性位 diff；判据 A2——多出分析期那组位则成立，完全一致则撤回。
- B 反向对照：官方图临时副本，1 消失、0 恢复则坐实；不消失则降级「只对本机流水线成立」。
- C 工具交叉：换实现读 nav，禁自校。
- D 源码交叉：terrornav.cpp / nav.cpp 三段原文 + 指出跳过行。
- 纪律四条：单独落盘双跑一致 / 原件 SHA256 零改动 / 结论只三态 / AB 组合口径写法照录。
- 时间盒 4–7 小时。

### 裁定 33（2026-12-13）
- **P0 42 B 空网事故**：从 `.nav.bak-20261213-132311`（3,713,322 B / analyzed=1）恢复并回读 areas/主连通/字节；清理链拆四步（选/计数/删1个即存/存）每步落三个数；先做「删 1 存 1 读回」最小闭环再谈批量（批量 1→10→100→403 每档记三数）；`nav_save` 前加防呆（`areas>0` 且 `areas >= 保存前 areas − 本次选中数`，不满足拒写报错）；根因未明前清理链不许接主链、不许写标准工序；排查只准单步隔离/单改一处/离线复算。
- **P1 覆盖率口径统一**：0.0084% 与 0.1%–5% 可能一个按区数一个按面积，不能直接比；先从腿 6 CSV 取官方覆盖率定义（按区数还是按面积、分母是什么），同口径重算官方 23 张分布，再用同口径算我们这张；目标改为对齐官方同口径中位数，不套原区间；`func_nav_attribute_region` 体积从几个小区扩到整个安全室房间（覆盖率由房间尺寸决定，不许挑小区）。
- **P2**：裁定 32 的 A（正向）/B（反向）紧跟 P0 跑，A 实验同时验证「空网是否 analyze 被跳过所致」；C/D 不吃实例可并行。
- **P3 状态口径**：凡「单流程跑通过」一律先标「未集成」，集进主链并通过回读才算「可集成」；台账两词不许混用。
