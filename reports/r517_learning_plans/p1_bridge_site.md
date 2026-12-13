# P1 学习计划：桥址与两岸构造

更新：2026-12-11 17:25（UTC+8）
上游：`reports\r517_north_star.md`、`reports\r517_learning_plan_portfolio.md`
定位：先学“桥为什么站得住”，再学“桥怎么好看”。本计划只出图纸和字段，不生成、不编译、不改现有桥 VMF。

## 一、目标

让桥从“灰盒子里的桥板”变成“有河、有岸、有桥台、有翼墙、有引道、有护坡、有远景的桥址”。一句话验收：**删掉所有 prop，只看地形和笔刷，还能读出这是一座跨在两岸之间的桥。**

## 二、当前缺口

已有三份桥类图纸，但还没到“可开工”：

- `reports\r517_bridge_site_section.md`：11 个构件、H1–H10 硬约束、两岸闭合判据都有；但 `z_fw` 绝对水位仍是占位，桥台/翼墙/护坡尺寸有推导值，未逐条落成字段。
- `reports\r517_bridge_structure_breakdown.md`：梁桥 6、系杆拱 5、悬索 6，共 18 条“缺件读成什么错”；但三型的“最小可辨识构件集”还没变成生成器硬约束。
- `reports\r517_bridge_art_direction.md`：9 个材质分区、5 级明度、3 个剪影、3 层远景；但没有实拍验证，也没有 C1/C3 机位对照。

缺的不是“更多桥的图片”，是四张能开工的图：桥址剖面 v2、进桥序列图、三型构件分解 v2、3D skybox 分层图。

## 三、资源与读法

### 1. 桥梁工程

- 本地 `D:\L4D2_Work\refs\r517\more\fhwa_bridge_geometry_manual_2022.pdf`，10,341,851 字节。
  读第 1 章桥型/术语，第 3 章纵断面，第 6–9 章混凝土梁/节段，第 10–14 章钢梁/桁架/拱。
  只抄能落字段的量：桥面横断面、桥台/桥墩定位、梁高、净空、预拱度、引道纵坡。
- AISC/NSBA《Steel Bridge Design Handbook》：https://www.aisc.org/bridges/bridge-resource-center/steel-bridge-design-handbook/
  只抄构件名称、连接关系、落地关系，不抄荷载计算。

### 2. 场地与城市

- Kevin Lynch 五元素：paths / edges / districts / nodes / landmarks。
  桥类映射：引道=path，岸线/护栏=edge，桥头堡/桥台=node，拱肋/桥塔=landmark，两岸街区=district。
- Valve Outdoor Levels：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Outdoor_Levels
  只抄“户外地形、天空、雾、远景”的硬规则。

### 3. 美术

- `reports\r517_bridge_art_direction.md`：先按它的 9 区/5 级/3 层做黑白块，不重新发明。
- Framed Ink 官方页：https://designstudiopress.com/products/framed-ink
- Color and Light：只借空气透视和冷暖对比，不抄具体色号。

## 四、四个批次

### 批次 1：桥址剖面 v2（3 小时）

读 FHWA 第 3 章、AISC 下部结构、`r517_bridge_site_section.md`。
画：河床、常水位、洪水位、左岸、右岸、桥台、翼墙、引道、护坡、桥面梁底、桥墩承台 11 个构件；每个构件标 z 判据、u/m 双单位、落地关系。
必须补：`z_fw` 的测法（没有实测就写“待测”，不许编）；桥台宽度/埋深；翼墙角度；护坡坡率；引道纵坡。
验收：两岸坡脚落到 z=0；桥台与引道同高；梁端伸缩缝 2.4–9.4u；引道坡度先按 0.04–0.09 待测，不写死。

### 批次 2：进桥序列图（2 小时）

读 AISC 桥台/引道、Valve Outdoor Levels、Lynch edges/nodes。
画：岸上引道 → 桥头路基 → 桥台/翼墙 → 拱脚/桥墩 → 主跨 → 收窄 → 断口/终局。
每段写：长度、宽度、高差、护栏/护坡、视线遮挡、玩家第一眼看到什么。
验收：玩家能从岸上走到桥面，不是传送；进桥前 3 秒能看见主跨或拱肋；桥台不是一块贴墙的平面。

### 批次 3：三型构件分解 v2（3 小时）

读 `r517_bridge_structure_breakdown.md`、AISC 桥型章节、三座实桥资料。
画：梁桥（梁、墩、承台、支座、桥台、伸缩缝）、系杆拱（拱肋、系杆、横撑、拱脚、吊杆）、悬索（塔、鞍座、主缆、吊杆、锚碇、加劲梁）。
每张 ≥20 个构件；每个构件标“落地/成对/缺件读成什么错”；每型给“最小可辨识构件集”。
验收：三张图各 ≥20 构件；每型 ≥6 条缺件读错；最小集能一句话说清“缺哪件就不像这座桥”。

### 批次 4：3D skybox 与明度块（2 小时）

读 `r517_bridge_art_direction.md`、Skybox lighting、Framed Ink。
画：近岸（1500–3000u）、远岸（3000–8000u）、山体/城镇轮廓（8000–14000u）三层；5 级明度：桥体 80–100%、桥台/护坡 25–35%、水面 40–60%、远山 15–25%、天空 100–120%。
写：`fogcolor #B8C4CC`、`fogstart/fogend/fogmaxdensity`、`sky_camera` 位置与缩放。
验收：去掉材质，黑白块仍能读出“桥跨在水上、两岸在后、远山在天边”；3D skybox 三层可辨，不是天空墙。

## 五、必须交的四件

每批结束交：

1. **5 条规则**：每条带 FHWA 页码/章节或 AISC 章节/URL；
2. **1 个反例**：不这么做会读成什么错（例：桥台缺翼墙 → 读成桥面直接插进土里）；
3. **1 个生成器字段**：参数名、类型、区间、依赖、验收；
4. **1 张图**：剖面/进桥序列/构件分解/明度块，不许只写文字。

## 六、生成器字段（挂现有八组表，不另起命名）

本计划不新建 `site.water_z` / `wingwall.*` 这套命名，优先挂 `r517_learn_pcg_fields.md` 已定的八组字段；八组表没有的，单列“缺口字段”。

- **水位/岸线（`shoreline.*`）**：`water_level_z`、`shore_ring`、`bank_slope_deg`、`foreshore_width`、`far_bank_dir`。
- **桥台（`abutment.*`）**：`abut_pos`、`abut_width`、`wing_wall_len`、`abut_foundation_z`、`seat_z`。
- **引道（`approach.*`）**：`approach_start`、`approach_length`、`approach_slope`、`shoulder_width`、`ramp_kink`。
- **路线（`route.*`）**：`route_nodes`、`node_role`、`segments`、`exit`。
- **地标/材质（`landmark.*` / `material_zone.*`）**：`landmark_main_pos`、`landmark_height`、`material_zone.zone_rect`、`lightness_level`。
- **缺口字段（八组表没有）**：`skybox.layer_count`（int，固定 3）、`skybox.fog_color`（RGB）、`bridge.type`（enum: beam/tied_arch/suspension）。这三项要单列，等用户确认后再并入 schema。

**已知冲突**：桥址图纸给引道坡度 ≤0.09，PCG 笔记给 `approach_slope` 0–4%（0.04）；未实机复测前只写“待测，区间 0.04–0.09 待定”，不许两边都写死。桥台宽 `abut_width` 384–640u、翼墙长 `wing_wall_len` 128–320u 也是提案值，必须 Hammer 复测。

字段不合格就不进生成器；宁可删规则，不写“自然一点”。

## 七、闸门

- **G1 图纸**：桥址剖面 v2 + 进桥序列图 + 三型构件 v2 + 3D skybox 分层图，四张齐。
- **G2 结构**：三型各 ≥20 构件；每型 ≥6 条缺件读错；两岸闭合；桥台/引道同高。
- **G3 美术**：灰度盲测能读出桥、岸、远景；主地标画面占比 ≥8%。
- **G4 工程**：每条规则有字段；字段有区间/依赖/验收；没有“待定形容词”。
- **G5 用户**：四张图过用户确认，才允许做 1:1 white-box；white-box 过确认，才允许上材质和道具。

## 八、不做什么

- 不生成 bridge c1/c2/c3 的新 VMF；
- 不编译、不冒烟、不拍新桥图；
- 不在现有桥体上加任何 prop；
- 不按金门大桥 27m 桥面 1:1 做，Source 单轴放不下；
- 不用“门架”冒充桥塔，不用“独柱”冒充桥墩，不用“斜索扇”冒充悬索。

## 九、交付路径

- 主笔记：`reports\r517_learn_bridge_site.md`
- 图纸：`reports\r517_bridge_site_section_v2.md`、`r517_bridge_approach_plan.md`、`r517_bridge_component_v2.md`、`r517_bridge_skybox_v2.md`
- 字段表：`reports\r517_bridge_fields.md`
- 反例库：`reports\r517_bridge_counterexamples.md`

## 十、信心指数

8/10。

可信部分：缺口来自三份现有桥类图纸和 `make_bridge_alone.py` 的代码事实；FHWA/AISC 的章节和用途与 `r517_learning_resources_batch3.md` 对齐；闸门里的 20 构件、6 条缺件读错、两岸闭合、坡度 0.04–0.09 待测都是已有图纸/PCG 笔记里能核的判据。

扣分点：`z_fw`、桥台/翼墙尺寸还要从 FHWA 正文逐条抄，当前是推导值；3D skybox 三层距离是提案，未实拍验证；四张图未画，不能提前说“过关”。
