# R517 第二批子代理派工单（4 个）

更新：2026-12-11 18:05（UTC+8）
用途：在现有四路学习之外，再派 4 个子代理，分别补桥址、六类场地、路线战斗、语料审计。只读，不改 VMF、不编译、不启游戏。

## 一、共性约束

- 每个子代理只做 1 条计划、1 份笔记，不跨线；不重复已有 art/PCG/lighting 三路的活。
- 每份笔记必须交：5 条规则（带出处）、1 个反例、1 个生成器字段、1 张图或图集；缺一件不算完成。
- 字段名统一挂 `r517_learn_pcg_fields.md` 的八组表：`site.*`、`shoreline.*`、`abutment.*`、`approach.*`、`route.*`、`room.*`、`landmark.*`、`material_zone.*`；八组表没有的（`world_type`、`skybox.*`、`nav.connectivity`）单列“缺口字段”。
- 已知冲突：引道坡度 0.09（桥址图纸）vs 0.04（PCG 笔记），只写“待测，0.04–0.09 待定”，不许写死。
- 不新增下载、不抓未授权图；需要图时先画示意图/剖面图，实景图只做索引并标 URL。
- 输出写到 `D:\L4D2_Work\repo_heavy\reports\` 下，文件名按下面指定；不覆盖已有文件。

## 二、S1 桥址与两岸子代理

**任务**：只做 P1 桥址与两岸构造，输出 `r517_learn_bridge_site.md`。

**读**：
- `reports\r517_learning_plans\p1_bridge_site.md`（计划）
- `reports\r517_bridge_site_section.md`、`r517_bridge_structure_breakdown.md`、`r517_bridge_art_direction.md`
- `D:\L4D2_Work\refs\r517\more\fhwa_bridge_geometry_manual_2022.pdf`：第 1、3、6–9、10–14 章
- AISC：https://www.aisc.org/bridges/bridge-resource-center/steel-bridge-design-handbook/
- Valve Outdoor Levels：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Outdoor_Levels

**交**：
- 桥址剖面 v2：11 个构件，补 `water_level_z`、桥台/翼墙/护坡、引道坡度待测。
- 进桥序列图：岸上引道 → 桥台/翼墙 → 主跨 → 收窄 → 终局。
- 三型最小可辨识构件集：梁桥/系杆拱/悬索，各 ≥20 构件、≥6 条缺件读错。
- 5 条规则 + 1 反例 + 1 字段 + 1 图。

**闸门**：
- 两岸坡脚落 z=0；桥台/引道同高；梁端伸缩缝 2.4–9.4u。
- 三型各 ≥20 构件；每型 ≥6 条缺件读错。
- 引道坡度只写 0.04–0.09 待测，不写死。
- 不生成/编译 bridge VMF，不加 prop。

## 三、S2 六类场地子代理

**任务**：只做 P2 六类场地语法，输出 `r517_learn_site_grammar.md`。

**读**：
- `reports\r517_learning_plans\p2_site_grammar.md`
- LDB `process_blockout_massing_composition.md`、`process_layout_flow_circulation.md`、`process_blockout_wayfinding.md`
- Lynch 五元素；Valve Outdoor Levels、Displacement
- `reports\r517_map_audit_static.md`、`r517_all_maps_art_design_agenda.md`

**交**：
- 6 层场地模板：水/地基、边缘、过渡、结构、地标、远景。
- 六张场地剖面：maze/island/wheat/highrise/metro/bridge，每张 ≥5 个落地构件。
- 六张边界平面：每张 1 主地标、1 次地标、2 条 edge、3 个 node、1 条 horizon。
- 5 条规则 + 1 反例 + 1 字段 + 1 图。

**闸门**：
- 六张剖面齐；岸线/围墙/路缘闭合；没有悬空层。
- 主地标从出生点可见；去掉 prop 仍能读出类型。
- 每类至少 3 个字段能进生成器；没有字段的规则删。

## 四、S3 路线战斗子代理

**任务**：只做 P3 路线节奏与战斗空间，输出 `r517_learn_route_combat.md`。

**读**：
- `reports\r517_learning_plans\p3_route_combat.md`
- `D:\L4D2_Work\refs\r517\more\gdc2014_pacing_cn.pdf`、`gdc2014_pacing.pdf`
- LDB `process_layout_flow.md`、`process_layout_flow_circulation.md`、`process_layout_criticalpath.md`
- Valve Nav Flow、L4D Design Theory

**交**：
- 六张路线卡：每张 5 节点、3 pinch、2 退路、1 Crescendo、1 Finale。
- 五类战斗房尺寸：大场/中房/近战小房/单列/死亡 closet。
- 一张节奏曲线 + 一张 NAV 检查表。
- 5 条规则 + 1 反例 + 1 字段 + 1 图。

**闸门**：
- 每个 pinch 有绕行/退路；单列长度 ≤1200u；大场有 foothold、≥2 进入方向。
- 没有唯一路径的死亡房；NAV 主连通 ≥95%，checkpoint/finale 可达。
- 路线卡能落成 `route.*` / `room.*` 字段，不写“紧张/自然”。

## 五、S4 语料审计子代理

**任务**：只做 P8 语料与量化审计，输出 `r517_learn_corpus_audit.md`。

**读**：
- `reports\r517_learning_plan_portfolio.md` 的 P8 节
- `reports\r517_bsp_prop_corpus.csv`（3,271 行）、`r517_bsp_prop_corpus_official.csv`（1,242 行）
- `reports\r517_roadside_corpus.csv`、`r517_roadside_objects.csv`、`r517_bili_roadside_notes.md`
- `reports\r517_reference_board.md`、`r517_map_audit_static.md`

**交**：
- 每类样本盘点：≥4 张图 × 3 段视频/地图；不足的标缺口，不编 BV。
- 每类“道具/结构/材质”统计：数量、出现图数、最近邻中位、簇心间距中位。
- 每类规律卡：≥3 张图复现、≥2 来源、1 反例、1 字段。
- 一张“样本缺口表”：maze 参考 0、wheat 三方图缺、bridge 桥台/护坡缺。

**闸门**：
- 只有 1 张图/1 段视频的规律，不进圣经。
- 每个数值带来源路径/URL 和统计口径。
- 每类 ≥4 张图 × 3 段，否则标“未饱和”。
- 不新增下载、不编造 BV、不嵌未授权大图。

## 六、派工方式

- 先派 S1 + S4（桥 + 语料），这两条不依赖新图；等现有 lighting 子代理收口后，再派 S2 + S3。
- 同时最多 3 个子代理；避免全部一起读大 PDF 导致限流。
- 每个子代理完成后，把笔记路径、闸门 PASS/FAIL、缺口 3 条报回主 Organizer；主 Organizer 汇总到 `reports\r517_learning_ledger.md`。
- 不新建第二个 Organizer；全部挂在现有学习 Organizer 下。

## 七、信心指数

8/10。

可信部分：四个任务都能从现有计划文件、BSP/路侧 CSV、桥类图纸里直接取输入；共性约束与 `r517_learn_pcg_fields.md` 八组表一致；派工顺序按依赖排，不重复已有 art/PCG/lighting 三路。

扣分点：S1/S2 的图纸还没画，子代理只能先出初稿；S4 的 maze 参考图 0 张，语料可能不够饱和；同时最多 3 个子代理是保守估计，实际并发要看机器和限流。
