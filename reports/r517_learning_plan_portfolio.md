# R517 学习计划组合：八条新计划

更新：2026-12-11 17:20（UTC+8）
前置：所有计划服从 `reports\r517_north_star.md` 的方向书——三条硬底线、四条质量轴、六条设计法、五段管线。计划不是“读书清单”，每批必须交四件：5 条规则、1 个反例、1 个生成器字段、1 张图。

## 〇、八条计划总览

- **P1 桥址与两岸构造**：解决“桥板悬在灰盒子里、没有两岸、没有桥台”的问题。
- **P2 六类场地语法**：解决“每类图没有场地剖面、没有边界、没有远景”的问题。
- **P3 路线节奏与战斗空间**：解决“只会铺直路、不会漏斗/单列/高潮”的问题。
- **P4 美术方向与明度构图**：解决“没有美术感、材质乱、灰度读不出”的问题。
- **P5 建筑与结构语言**：解决“楼是盒子、桥头堡是门架、构件没有层级”的问题。
- **P6 Source 光影、地形与 NAV**：解决“在 L4D2 里落不了地、天空墙糊远景、河岸是方块”的问题。
- **P7 程序化生成字段与约束**：解决“规则只停在形容词、进不了生成器”的问题。
- **P8 语料与量化审计**：解决“一张图提炼规律、样本不够、没有反例”的问题。

前四条各有详细计划文件，后四条在本文件内给出目标、资源、产出、闸门；过第一轮后再展开成单文件。

## 一、总原则（先看这一节）

- 每条计划 3–4 批，每批 2–3 小时；每批必须交“5 条规则 + 1 个反例 + 1 个生成器字段 + 1 张图”，没有四件不算学过。
- 笔记不替代图纸；学习笔记写 `reports\r517_learn_*.md`，图纸另存，不许用一段文字代替剖面/路线卡/明度块。
- **字段口径统一**：P1–P8 不另起 `art.*`、`site.type` 这类新命名，优先挂 `r517_learn_pcg_fields.md` 已有的八组字段：`site.*`、`shoreline.*`、`abutment.*`、`approach.*`、`route.*`、`room.*`、`landmark.*`、`material_zone.*`。八组表没有的（如 `world_type`、`skybox.layer_count`、`nav.connectivity`）单列“缺口字段”，不混进已有组。
- **已知冲突先标，不两边写死**：桥址图纸给引道坡度 ≤0.09，PCG 笔记给 `approach_slope` 0–4%（0.04）；两者未实机复测前，计划里只写“待测，区间 0.04–0.09 待定”，不许当成已定参数。
- **不做什么**：不动 18 图、不生成/编译 bridge VMF、不启游戏；需要实机验证时另开“验证批”，先读 `console.log`。

## 二、P1 桥址与两岸构造

**目标**：让桥从“灰盒子里的桥板”变成“有河、有岸、有桥台、有引道、有护坡、有远景的桥址”。

**当前缺口（事实）**：
- 桥址剖面已有 11 个构件，但 `z_fw` 绝对水位仍是占位；桥台、翼墙、护坡的尺寸还有推导值。
- 三桥型构件分解已有 18 条“缺件读成什么错”，但梁桥/系杆拱/悬索的最小可辨识构件集还要落到生成器字段。
- 美术方向板有 9 个材质分区、5 级明度、3 个剪影，但还没有实拍验证。

**资源**：
- `D:\L4D2_Work\refs\r517\more\fhwa_bridge_geometry_manual_2022.pdf`：第 1、3、6–9、10–14 章。
- AISC Steel Bridge Design Handbook：https://www.aisc.org/bridges/bridge-resource-center/steel-bridge-design-handbook/
- `reports\r517_bridge_site_section.md`、`r517_bridge_structure_breakdown.md`、`r517_bridge_art_direction.md`。
- Valve Outdoor Levels：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Outdoor_Levels

**产出**：
- 桥址剖面 v2：补 `z_fw`、桥台/翼墙/护坡尺寸、引道纵坡、梁端伸缩缝、桥墩承台落地判据。
- 三张构件分解图 v2：梁桥、系杆拱、悬索各一张，每张 ≥20 个构件，标“落地/成对/缺件读错”。
- 一张进桥序列图：岸上引道 → 桥台/翼墙 → 拱脚/桥墩 → 主跨 → 收窄 → 断口/终局。
- 一张 3D skybox 分层图：近岸、远岸、山体/城镇轮廓三层。

**闸门**：
- 两岸闭合，坡脚落到 z=0；桥台与引道同高；引道坡度 ≤0.09。
- 三张构件图每张 ≥20 个构件，缺件读错 ≥6 条。
- 进桥序列能一句话说清“从岸上走到桥面”，不是传送。
- 3D skybox 三层有距离、高度、雾色参数。

**对应设计法**：场地先于物件、结构先于装饰、地标先于细节。

## 三、P2 六类场地语法

**目标**：六类图各有一张“场地剖面 + 平面边界”，先决定水、岸、路、地形、建筑、远景怎么站，再谈物件。

**当前缺口**：
- maze 没有“庄园”场地，只有混凝土网格；island 海面是一块纯色平面；wheat 是一张黄色地毯；highrise 没有街道基座；metro 没有地面出口；bridge 没有两岸。
- 六类世界身份仍是提案，没有黑白明度块和边界闭合判据。

**资源**：
- LDB `process_blockout_massing_composition.md`、`process_layout_flow_circulation.md`、`process_blockout_wayfinding.md`。
- Kevin Lynch 五元素：paths / edges / districts / nodes / landmarks。
- Valve Outdoor Levels、Displacement。
- 实景参考图只做索引，不嵌未授权大图；图表来源标 URL。

**产出**：
- 六张场地剖面：maze 庄园、island 火山渔岛、wheat 农场平原、highrise 街道基座、metro 站厅/地面出口、bridge 峡谷两岸。
- 六张边界平面：每张标 1 个主地标、1 个次地标、2 条 edge、3 个 node、1 条 horizon。
- 六张“层叠图”：地面层 → 台地层 → 结构层 → 远景层，至少 4 层。
- 每类 1 个反例：不这么做会读成什么错。

**闸门**：
- 每张剖面 ≥5 个落地构件，所有构件有 z 判据。
- 边界闭合：水/岸/路/建筑不悬空，岸线或围墙能闭合。
- 每类至少有 1 个从出生点可见的地标。
- 去掉所有 prop，只看笔刷和地形，还能读出类型。

**对应设计法**：场地先于物件、路线先于房间、地标先于细节。

## 四、P3 路线节奏与战斗空间

**目标**：把“一条直路铺到底”改成“Open → Funnel-In → Single-File → Crescendo → Finale”，每个节点有宽度、掩体、视线、退路。

**当前缺口**：
- 现有路线卡多是“出生点→终点”，没有 pinch、没有退路、没有战斗房尺寸。
- 玩家在桥上/迷宫里没有“先看到地标、再被收窄、再进入高潮”的节奏。

**资源**：
- `D:\L4D2_Work\refs\r517\more\gdc2014_pacing_cn.pdf`、`gdc2014_pacing.pdf`。
- LDB `process_layout_flow.md`、`process_layout_flow_circulation.md`、`process_layout_criticalpath.md`。
- Valve Nav Flow：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Flow
- Valve L4D Design Theory：https://developer.valvesoftware.com/wiki/Left_4_Dead_Design_Theory

**产出**：
- 六张路线卡：每张 5 个节点、3 个 pinch、2 条退路、1 个 Crescendo、1 个 Finale。
- 每张路线卡写“宽度（u）、掩体密度、视线长度、高差、触发里程”。
- 六张战斗房清单：大场/中房/近战小房/单列通道/死亡 closet，各 1 个尺寸区间。
- 一张“节奏曲线”：开阔→收窄→单列→爆发→收口。

**闸门**：
- 每个 pinch 有绕行或退路，不能是死胡同。
- 每个大场有 foothold（可守点）和至少 2 个进入方向。
- 路线卡能落成生成器字段，不是“紧张”“刺激”这种形容词。
- NAV 主连通 ≥95%，checkpoint/finale 可达。

**对应设计法**：路线先于房间、闸门先于复制。

## 五、P4 美术方向与明度构图

**目标**：六类各有“4 级明度 + 5–6 材质家族 + 主次地标剪影 + 3 层景深”，去掉材质也能读。

**当前缺口**：
- maze 材质家族只有 2–4 个；wheat 几乎只有一张地面；highrise 每层一样；metro 只有灰色混凝土。
- 现有学习偏“名词”，没有黑白明度块和实拍对照。

**资源**：
- Framed Ink 官方页/样章：https://designstudiopress.com/products/framed-ink
- James Gurney《Color and Light》。
- Ching《Architecture: Form, Space, and Order》第五版：https://www.wiley.com/en-in/Architecture%3A+Form%2C+Space%2C+and+Order%2C+5th+Edition-p-9781119853374
- GDC Dan Cox：https://www.gdcvault.com/play/1022089/Interior-Design-and-Environment-Art、https://gdcvault.com/play/1025979/Creating-Captivating-and-Simple-Visuals
- Polycount 环境流程：https://polycount.com/discussion/234863/pov-you-need-to-create-a-big-environment-where-do-you-start

**产出**：
- 六张视觉身份卡：一句话、4 级明度（100/70/40/15）、5–6 材质家族、主/次地标剪影、3 层景深、1 个反例。
- 六张黑白明度块：去掉颜色，仍能读出主路线、主地标、危险区。
- 六张材质板：每张 3 个材质分区，标“哪里能走、哪里不能走”。
- 六张地标剪影：从出生点、路线中段、终局三个角度看都成立。

**闸门**：
- 灰度盲测能读出类型和主路线。
- 每类至少 5 个材质家族，不能只有 concrete/metal。
- 主地标画面占比 ≥8%，从出生点可见。
- 材质分区能解释“为什么这里能走/不能走”。

**对应设计法**：明度先于颜色、地标先于细节。

## 六、P5 建筑与结构语言

**目标**：楼不是盒子，桥头堡不是门架；先有体量→立面→门窗/栏杆/檐口的分层，再有细节。

**资源**：
- Ching《Architecture: Form, Space, and Order》。
- Müller 等 2006《Procedural Modeling of Buildings》：`D:\L4D2_Work\refs\r517\more\procedural_modeling_buildings_siggraph2006.pdf`。
- `CDInstitute/Building-Dataset-Generator`：层高 ≥3m、最小开间 6m、长/宽/高上限 30m。
- Polycount 模块化套件帖。

**产出**：
- 三种建筑类型的最小语法：高层（核心筒+楼板+立面）、地铁站（站台+站厅+出口）、庄园温室（基座+骨架+玻璃）。
- 每种 5 层：体量 → 结构 → 立面 → 门窗/栏杆 → 檐口/基座。
- 一张“结构逻辑图”：哪些构件承重、哪些必须落地、哪些必须成对。
- 一张“楼层类型表”：highrise 每 3–4 层换一种楼层，不复制同一平面。

**闸门**：
- 去掉所有 prop，只看笔刷，楼还像楼、温室还像温室。
- 层高 ≥3m、最小开间 ≥6m、总高 ≤30m（或写明超限理由）。
- 每栋建筑至少 5 层立面，不是一张贴图糊到底。
- 承重构件落地，悬挑有支撑。

**对应设计法**：结构先于装饰、场地先于物件。

## 七、P6 Source 光影、地形与 NAV

**目标**：把“图纸上的桥/岸/楼”落成 L4D2 能编译、能走、能看的地图。

**资源**：
- Skybox lighting：https://developer.valvesoftware.com/wiki/Skybox_lighting
- Light_environment：https://developer.valvesoftware.com/wiki/Light_environment
- Displacement：https://developer.valvesoftware.com/wiki/Displacement
- Outdoor Levels：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Outdoor_Levels
- Nav Meshes：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Meshes

**产出**：
- 3D skybox 配方：`sky_camera` 位置、缩放、三层远景、雾色/雾距。
- `env_sun` / `light_environment` / `shadow_control` 角度一致检查表。
- 河岸/护坡 displacement 分层做法：低密度大形 → 局部加密 → 岸线收口。
- NAV 检查表：PLAYER_START/CHECKPOINT/FINALE、主连通、断口绕行。

**闸门**：
- 15/15 `env_sun=1`，与 `light_environment` 夹角 ≤5°。
- 3D skybox 三层可辨，不是天空墙。
- 河岸没有方块感，坡脚落到 z=0。
- NAV 主连通 ≥95%，无 soft-lock。

**对应设计法**：场地先于物件、闸门先于复制。

## 八、P7 程序化生成字段与约束

**目标**：把“好桥/好街/好迷宫”的规则落成字段：类型、区间、依赖、验收、惩罚权重。

**资源**：
- `D:\L4D2_Work\refs\r517\more\pcgbook_ch01_introduction.pdf`；https://pcgbook.com
- arXiv 2508.18533：`D:\L4D2_Work\refs\r517\arxiv_2508.18533.pdf`
- WFC：https://github.com/mxgmn/WaveFunctionCollapse
- MapGenerator：https://github.com/ProbableTrain/MapGenerator
- street modeling：https://www.sci.utah.edu/~chengu/street_sig08/street_project.htm

**产出**：
- 八组字段：场地、岸线、桥台、引道、路线、房间、地标、材质分区。
- 每字段写类型、区间、依赖、验收、惩罚权重。
- 一张“字段依赖图”：哪些字段必须先算，哪些可以后算。
- 一张“不可计算清单”：哪些形容词不能进生成器，改写成什么可测字段。

**闸门**：
- 每条规则至少 1 个字段，没有字段的规则删。
- 每个字段有区间和验收，不能写“自然一点”。
- 同参数换种子能产出 3 个不同布局，类型身份不崩。
- 至少 3 条规则能在现有 `tool\` 里找到落点。

**对应设计法**：闸门先于复制、结构先于装饰。

## 九、P8 语料与量化审计

**目标**：用足够多的地图/视频样本支撑规则，不再“一张图提炼规律”。

**资源**：
- `reports\r517_bsp_prop_corpus.csv`（3,271 行）、`r517_bsp_prop_corpus_official.csv`（1,242 行）。
- `reports\r517_roadside_corpus.csv`、`r517_roadside_objects.csv`。
- `reports\r517_bili_roadside_notes.md`、`r517_roadside_corpus_plan.md`。
- Batch A 视频：`D:\L4D2_Work\bili\raw\`。

**产出**：
- 每类 ≥4 张图 × 3 段视频/地图样本；不足的标缺口，不编 BV。
- 每类一张“道具/结构/材质”统计表：数量、出现图数、最近邻中位、簇心间距中位。
- 每类一张“规律卡”：≥3 张图复现、≥2 个来源、1 个反例、1 个生成器字段。
- 一张“样本缺口表”：maze 参考图 0、wheat 三方图缺、bridge 桥台/护坡缺。

**闸门**：
- 只有 1 张图/1 段视频的规律，不进圣经。
- 每个数值带来源路径/URL 和统计口径。
- 每条规律有反例，没有反例的降级为“假设”。
- 每类至少 4 张图 × 3 段，否则标“未饱和”。

**对应设计法**：闸门先于复制、场地先于物件。

## 十、顺序与并行

- **第一批（先解桥）**：P1 + P4 并行；P1 出桥址/构件/进桥序列，P4 出桥的明度块和材质板。
- **第二批（解六类场地）**：P2 + P3 并行；P2 出六张场地剖面，P3 出六张路线卡。
- **第三批（解建筑与引擎）**：P5 + P6 并行；P5 出建筑语法，P6 出光影/地形/NAV 配方。
- **第四批（解生成器）**：P7 + P8 并行；P7 出字段表，P8 出语料与规律卡。

依赖：P1 依赖 P4 的明度块；P2 依赖 P8 的样本；P3 依赖 P2 的场地边界；P7 依赖 P3 的路线字段；P6 依赖 P1/P2 的图纸。没有前置图纸，不许跳批。

## 十一、统一交付与闸门

- 每计划 3–4 批，每批 2–3 小时；每批结束交“5 条规则 + 1 个反例 + 1 个字段 + 1 张图”。
- 学习笔记写 `reports\r517_learn_*.md`；计划文件写 `reports\r517_learning_plans\p*.md`，不互相替代。
- 每份笔记第一页写“支撑六条设计法中的哪一条”；挂不上的删。
- 任何计划都不动 18 图、不生成/编译 bridge VMF、不启游戏；需要实机验证时另开“验证批”，先读 console.log。

## 十二、不做什么

- 不把“看完视频/收藏链接”算学习；
- 不用一张图/一段视频提炼规律；
- 不用道具数量冒充细节；
- 不用材质数量冒充美术；
- 不先编译再设计；
- 不为“真实 1:1”突破 Source 轴限和帧预算。

## 十三、信心指数

8/10。

可信部分：八条计划都从已发生的失败和现有产物反推——桥无岸、图无场地、路线直、材质乱、建筑盒子、引擎落不了地、规则进不了生成器、样本不足；资源路径和 URL 来自 `r517_learning_resources_batch3.md` 与现有报告。

扣分点：每批工时是估算，未按实际学习速度校准；P5–P8 尚未展开成单文件；六类世界身份仍是提案，要等四张纸和实拍验证后才能定稿。
