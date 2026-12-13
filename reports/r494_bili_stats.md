# r494 B 站路线设计统计（按地图类型）

截至 2026-12-10T21:34:19；本报告由 `reports/r494_assets/r494_bili_stats.py` 现场解析生成，复跑可覆盖同一份报告。

## 1. 计数面板

- 已观察 N：12 条（来源：台账 `bili_ledger.jsonl` 归并 + 一级 worker 文件 bili_tier1_w2.jsonl, bili_tier1_w3.jsonl, bili_tier1_w4.jsonl；download_failed 不计入已观察）
- 下载失败：1 条（来源：`bili_ledger.jsonl` status=download_failed）
- 不同地图 M：3 张（按归一化图名去重，来源同上）
- 二级深读 K：2 条（来源：台账 tier=二级）
- 一级标记：9 条（来源：台账 tier=1 及一级 worker 文件）
- 同图重复率：0.750（重复 9 条 / 已观察 12 条；去重主键=归一化图名）

候选池容量参考（**不计入已观察样本**，来源：`bili_map_pool.json`）：
- 池子总行数 795；有 BV 有时长 795；已识别图名 529 行 / 去重 209 张；图名未判定 266 行。

## 2. 按地图类型分组统计

中位数样本不足时格子记「未判定」；时长单位秒，占时比为小数。

| 类型 | 地图数 | 样本数 | 中位时长(s) | 中位路口 | 中位 choke | 中位地标 | 中位上升次数 | 场地段占时比中位 |
|---|---|---|---|---|---|---|---|---|
| 城市街道 | 2 | 2 | 1683.5 | 5.5 | 2.5 | 5.5 | 2.0 | 未判定 |
| 地下地铁 | 0 | 0 | 待抽帧线补量 | — | — | — | — | — |
| 高楼 | 0 | 0 | 待抽帧线补量 | — | — | — | — | — |
| 郊野 | 1 | 10 | 614.3 | 2.0 | 4.0 | 10.0 | 2.0 | 0.6 |
| 海港船舶 | 0 | 0 | 待抽帧线补量 | — | — | — | — | — |
| 室内窄空间 | 0 | 0 | 待抽帧线补量 | — | — | — | — | — |
| 其他 | 0 | 0 | 待抽帧线补量 | — | — | — | — | — |

分组口径：官方图按已知战役固定归类；其余按中文/英文关键词顺序命中，未命中进「其他」；分类器规则见脚本 `classify_map`。
分组中位数来源：三个 tier1 文件（w2/w3/w4）与台账 `bili_ledger.jsonl` 归并后的观察记录；逐条数值见 `bili_stats.json` 的 `records` 字段。

## 3. 像素指标 × 一级判读交叉验证

- 暗段组（dark_ratio>0.30）：4 条，中位 choke 3.5；亮段组（≤0.30）：5 条，中位 choke 4.0。dark_ratio>0.30 为暗段组；两组样本均 <5 时结论仅作方向参考，需补量复核；两组样本均来自同一图，不能跨图型外推
  - 暗段组图：刺骨寒溪, 刺骨寒溪, 刺骨寒溪, 刺骨寒溪
  - 亮段组图：刺骨寒溪, 刺骨寒溪, 刺骨寒溪, 刺骨寒溪, 刺骨寒溪

### 3.1 cut_count 与分段数对照
注：cut_count 来自像素剪辑切点检测，分段数来自一级/二级路线判读，两者口径不同，仅作旁证对照，不要求数值相等。
| BV | 图名 | cut_count | 分段参考 | 差值 | 判定 |
|---|---|---|---|---|---|
| BV1kZ4y1B7dd | 刺骨寒溪 | 1 | 5 | 4 | 待复核（差 >3） |
| BV1mE411576h | 刺骨寒溪 | 4 | 6 | 2 | 差值 ≤3，暂不标记 |
| BV16t4y1F7M5 | 刺骨寒溪 | 3 | 4 | 1 | 差值 ≤3，暂不标记 |
| BV19zNT6tEPo | 刺骨寒溪 | 1 | 11 | 10 | 待复核（差 >3） |
| BV1AN8J6iEVs | 刺骨寒溪 | 2 | 10 | 8 | 待复核（差 >3） |
| BV1BV411k7SC | 刺骨寒溪 | 1 | 10 | 9 | 待复核（差 >3） |
| BV1Gx411z71H | 刺骨寒溪 | 1 | 6 | 5 | 待复核（差 >3） |
| BV1JQ4y1o7A3 | 刺骨寒溪 | 0 | 7 | 7 | 待复核（差 >3） |
| BV1MTCAz7Eyt | 刺骨寒溪 | 1 | 7 | 6 | 待复核（差 >3） |

### 3.2 待复核清单（一侧缺字段或对不上）
- BV1C84y1Z7Qc | 教区：有结构判读但缺像素指标（来源：`bili_ledger.jsonl`）
- BV1cU7u6VEpt | 蒙特利尔的沦陷：有结构判读但缺像素指标（来源：`bili_ledger.jsonl`）
- BV1B441157Yo | 刺骨寒溪：有像素指标但缺一级结构判读（segments/junctions/chokes 等均未判定）（来源：`bili_ledger.jsonl`）

## 4. 可落进生成器的参数结论表

| 参数名 | 建议取值 | 依据（统计量 / 样本 N） |
|---|---|---|
| choke_count_per_map | 中位 3.0 处 | 实测 N=11（样本不足 5，待补量复核）；咽喉点数量统计（一级/二级结构判读） |
| junction_count_per_map | 中位 2.0 个 | 实测 N=11（样本不足 5，待补量复核）；关键路口数量统计 |
| spawn_exit_present / first_anchor_units / spawn_view_fov_deg | spawn_exit_present=真；首锚点距离 200–600 单位；出生 FOV 60° | 二级深读 2 条（BV1C84y1Z7Qc, BV1cU7u6VEpt）；出生 30 秒内给出可见出口与远端光锚点 |
| corridor_class / same_class_max_runs / alley_width / arena_width_min | 窄巷 64–96 / 主路 128 / 开阔场≥320 | 二级深读 2 条（BV1C84y1Z7Qc, BV1cU7u6VEpt）；窄巷—主街—开阔场带宽交替，同带宽连段≤2 |
| corner_line_of_sight_units_min / exit_light_required | corner LOS ≥128 单位，射线校验 | 二级深读 2 条（BV1C84y1Z7Qc, BV1cU7u6VEpt）；咽喉出口前 128 单位内必须有光或出口实体 |
| vertical_step_per_segment / max_climb_per_leg / stair_module | vertical_step_per_segment 1–2；max_climb_per_leg | 二级深读 2 条（BV1C84y1Z7Qc, BV1cU7u6VEpt）；每段 1–2 处高差，高差不堆叠 |
| horde_arena_min_area / arena_to_path_length_ratio | horde_arena_min_area；arena_connects_via_choke=真 | 二级深读 2 条（BV1C84y1Z7Qc, BV1cU7u6VEpt）；场地面积≥走廊截面 4 倍，经咽喉接驳 |
| cover_spacing_units / cover_alternation_side / cover_types / targetname_exempt_from_filter | cover_spacing_units；cover_alternation_side；落图前后计数比对 | 二级深读 2 条（BV1C84y1Z7Qc, BV1cU7u6VEpt）；掩体两侧交替、间距 200–400 单位，且不被二次过滤删除 |

未入表的其余生成器字段（同批二级深读来源，待补量后再排优先级）：anchor_interval_units / anchor_types / anchor_must_be_grounded_or_hung, side_path_max_ratio / dead_end_max_units / side_end_has_supply, finale_pad_min_size / finale_marker_prop / finale_approach_length, landmark_interval_units / landmark_in_view_fraction, dark_segment_max_length / flashlight_required_in_dark / ambient_floor_light_min, prop_underside_material_required / no_nodraw_visible_from_path, story_sign_per_segment / intro_cinematic_present / finale_summary_present。

注：本轮二级深读 N=2；结构中位数样本 <5，取值方向性参考，待抽帧线补量后复核。

## 5. 样本缺口

- 目标样本 200 条；当前已观察 12 条；还差 188 条。
- 各组当前样本：城市街道 2，地下地铁 0，高楼 0，郊野 10，海港船舶 0，室内窄空间 0，其他 0
- 当前零样本类型：地下地铁, 高楼, 海港船舶, 室内窄空间, 其他。
- 候选池中图名未判定行需先完成图名归类，才能计入对应类型缺口。

## 附：数据来源与未验证声明

- 候选池：`bili_map_pool.json`；台账：`bili_ledger.jsonl`；一级记录：bili_tier1_w2.jsonl, bili_tier1_w3.jsonl, bili_tier1_w4.jsonl。
- 对照王牌片：BV1C84y1Z7Qc（教区 The Parish，官方）、BV1cU7u6VEpt（蒙特利尔的沦陷 MTL Gone To Hell，三方，工坊 id 1933758949），均为本轮两条二级深读。
- 一级字段未实测的条目在报告中记「未判定」；未在台账/记录里出现的数值一律不补写。
- 分类器为关键词+官方表兜底，新图名未命中时进「其他」，归类本身可随补量再校准。
