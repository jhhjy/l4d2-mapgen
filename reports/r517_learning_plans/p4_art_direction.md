# P4 学习计划：美术方向与明度构图

更新：2026-12-11 17:40（UTC+8）
上游：`reports\r517_north_star.md`、`reports\r517_learning_plan_portfolio.md`
定位：先解决“没有美术感”，再解决“材质乱”。本计划只出六张视觉身份卡、六张黑白明度块、六张材质板、六张地标剪影，不改图、不编译。

## 一、目标

六类各有“4 级明度 + 5–6 材质家族 + 主次地标剪影 + 3 层景深”。一句话验收：**把颜色全部去掉，只看黑白块，还能读出这是哪类图、主路线在哪、主地标在哪、哪里危险。**

## 二、当前缺口

- maze 材质家族只有 2–4 个（c1/c3 只有 concrete/metal）；没有绿篱、旧砖、玻璃、碎石路的材质层级。
- island 42 个模型、0.15 面/千平方单位、8–9 层，但大而空；没有黑色火山岩、白墙、锈船、沙丘草的明度关系。
- wheat 489 笔刷、2,686 面、0.06 面/千平方单位，全库最低；只有一张黄色地面，没有田埂/沟/谷仓/筒仓。
- highrise 77–80 个模型、16 层，但每层长得差不多；没有街道基座、大堂、核心筒的明度分区。
- metro 59–68 个模型、10 层；只有灰色混凝土，没有奶油瓷砖、黄铜扶手、琥珀应急光。
- bridge 9 个材质分区已有，但未实拍验证；没有黑白块和 C1/C3 机位对照。

## 三、资源

- Framed Ink 官方页：https://designstudiopress.com/products/framed-ink
  官方样章（西班牙语）：https://anayamultimedia.es/primer_capitulo/tinta.pdf
  只借“单图构图、明度块、剪影、镜头连续性”，不抄画风。
- James Gurney《Color and Light》：色温对比、空气透视、天空光与反射光。
- Ching《Architecture: Form, Space, and Order》第五版：https://www.wiley.com/en-in/Architecture%3A+Form%2C+Space%2C+and+Order%2C+5th+Edition-p-9781119853374
  只借 openings、circulation、proportion、scale。
- GDC Dan Cox：
  - Interior Design and Environment Art：https://www.gdcvault.com/play/1022089/Interior-Design-and-Environment-Art
  - Creating Captivating and Simple Visuals：https://gdcvault.com/play/1025979/Creating-Captivating-and-Simple-Visuals
- Polycount 环境流程：https://polycount.com/discussion/234863/pov-you-need-to-create-a-big-environment-where-do-you-start
  white-box → 模块化套件 → 材质 → 灯光 → 道具。

## 四、四值明度语法

每张图只允许 4 个主明度，不许“什么都亮”：

- **V0 暗部 10–15%**：隧道、门洞、桥下、树林深处；占画面 20–30%。
- **V1 中暗 30–40%**：桥台、护坡、建筑基座、绿篱背面；占 30–40%。
- **V2 中亮 60–70%**：可走地面、桥面、站台、田埂；占 25–35%。
- **V3 亮部 90–100%**：天空、灯塔、雪、瓷砖高光；占 10–20%。

规则：主路线永远落在 V2；危险区落在 V0/V1；地标用 V3 或 V0 的高对比剪影；不要把所有材质都调到中灰。

## 五、六类视觉身份卡要点

### maze：被遗弃的欧式庄园

- 一句话：绿篱把路吃掉，温室是唯一的高点。
- 明度：绿篱 V1、碎石路 V2、温室玻璃 V3、通道深处 V0。
- 材质家族 5–6：旧砖、绿篱、碎石、玻璃、铁艺、湿土。
- 主地标：玻璃温室；次地标：铁艺门/日晷。
- 反例：全图混凝土同灰，读成“停车场迷宫”。

### island：风暴后的火山渔岛

- 一句话：黑礁石与白墙的强对比，灯塔是唯一垂直线。
- 明度：火山岩 V0、海面 V1–V2、白墙 V3、灯塔 V3。
- 材质家族 5–6：黑色火山岩、白灰泥、红瓦、锈铁、沙、枯草。
- 主地标：悬崖灯塔；次地标：搁浅渔船。
- 反例：海面一整块蓝、岸边无礁石，读成“泳池”。

### wheat：雷雨前的农场平原

- 一句话：金色麦田被深色田埂切开，筒仓是地平线上的重音。
- 明度：麦田 V2、田埂/沟 V1、谷仓 V1、天空 V0–V3（雷雨云）。
- 材质家族 5–6：麦秆、湿土、木板、混凝土、锈铁、防风林。
- 主地标：混凝土筒仓；次地标：红色谷仓/水塔。
- 反例：整张图一块黄贴图，读成“黄色地毯”。

### highrise：封顶前的超高层工地

- 一句话：街道是暗基座，塔楼是亮混凝土骨架，塔吊是天空里的剪影。
- 明度：街道 V0–V1、大堂 V2、塔楼 V2–V3、塔吊 V0。
- 材质家族 5–6：混凝土、玻璃、钢、木模板、警示漆、沥青。
- 主地标：塔吊+未完工冠部；次地标：材料提升机。
- 反例：十六层同一平面、街道无入口，读成“积木塔”。

### metro：停运的 Art Deco 地铁站

- 一句话：奶油瓷砖的亮、黄铜的中、轨行区的黑，钟塔是站厅焦点。
- 明度：轨行区 V0、站台 V2、瓷砖墙 V3、黄铜 V1–V2。
- 材质家族 5–6：奶油瓷砖、黄铜、深绿漆、混凝土、琥珀灯罩、水磨石。
- 主地标：站厅钟塔；次地标：瓷砖拱门/闸机。
- 反例：全图灰混凝土、均匀点光，读成“地下停车场”。

### bridge：峡谷上的系杆拱公路桥

- 一句话：桥面是亮带，拱肋是暗剪影，河水是中间调，远山是低对比。
- 明度：桥面 V2、拱肋 V0、桥台/护坡 V1、水面 V1–V2、远山 V0–V1。
- 材质家族 5–6：混凝土、钢、沥青、锈迹、河水、植被。
- 主地标：拱肋/桥塔；次地标：桥头堡/检修梯。
- 反例：桥板悬在灰底，读成“灰盒子里的板”。

## 六、四个批次

### 批次 1：明度语法（2 小时）

读 Framed Ink、Color and Light。
做：一张四值卡；一张“主路线/危险区/地标”的黑白块；三个景深层（近/中/远）。
验收：只有 4 个主明度；主路线在 V2；地标在 V3 或 V0；没有“全部中灰”。

### 批次 2：六张视觉身份卡（3 小时）

做：六类各一张；一句话、4 值、5–6 材质家族、主/次地标、1 个反例。
验收：每类 ≥5 个材质家族；每类主地标能用一句话说清“为什么它是地标”。

### 批次 3：六张材质板（3 小时）

读 Ching、Dan Cox、Polycount。
做：每类 3 个材质分区，标“能走/不能走/可破坏”；标 tiling、颜色、粗糙度、脏迹。
验收：材质分区能解释“为什么这里能走/不能走”；不是“同一材质铺满”。

### 批次 4：灰度与剪影盲测（2 小时）

做：六类各 3 个机位（出生点、路线中段、终局）；去掉颜色，只看黑白块；再做地标剪影。
验收：灰度能读出类型、主路线、主地标；主地标画面占比 ≥8%；三个机位剪影不崩。

## 七、必须交的四件

1. **5 条规则**：每条带 Framed Ink/Color and Light/Ching/GDC/Polycount 来源；
2. **1 个反例**：不这么做会读成什么；
3. **1 个生成器字段**：挂 `r517_learn_pcg_fields.md` 八组表——`material_zone.mat_palette`、`material_zone.lightness_level`、`material_zone.zone_rect`、`material_zone.zone_kind`、`landmark.landmark_main_pos`、`landmark.landmark_secondary_pos`、`landmark.landmark_height`、`landmark.sightline_spawn`、`landmark.landmark_variant_id`、`site.shot_cameras`；`skybox.fog_color`、`skybox.depth_layers` 单列缺口字段。
4. **1 张图**：明度块/材质板/剪影。

## 八、闸门

- **G1 明度**：每类只有 4 个主明度；主路线在 V2；没有全图中灰。
- **G2 材质**：每类 ≥5 个材质家族；3 个材质分区；能解释可走性。
- **G3 地标**：每类 1 主 1 次；主地标从出生点可见；画面占比 ≥8%。
- **G4 景深**：每类 3 层（近/中/远）；远景不是天空墙。
- **G5 灰度**：去掉颜色能读出类型/主路线/地标；三个机位不崩。
- **G6 用户**：六张身份卡过用户确认，才允许上材质。

## 九、字段表（挂现有八组表，不另起命名）

- `material_zone.mat_palette`：array[str]，每章主材质 ≤6 组；去色后可分 4 级明度；
- `material_zone.lightness_level`：int，1–4；本计划的 V0–V3 直接映射到这四级，不另设 `art.value_*`；
- `material_zone.zone_rect`：array[x0,y0,x1,y1,mat]；3 个分区不重叠；
- `material_zone.zone_kind`：enum（walkable/blocked/water/road）；四类齐全；
- `landmark.landmark_main_pos` / `landmark_secondary_pos`：主/次地标坐标；次地标距主地标 ≥2048u；
- `landmark.landmark_height`：int，512–2048u；高出周围 ≥192u；
- `landmark.sightline_spawn`：bool，必须 true；出生点可见主地标；
- `landmark.landmark_variant_id`：int，c1/c2/c3 互不相同；
- `site.shot_cameras`：固定 5 机位，取出生点/路线中段/终局 3 个做灰度盲测；
- **缺口字段**：`skybox.fog_color`（RGB）、`skybox.depth_layers`（int，固定 3），八组表没有，单列。

字段不合格就不进生成器；宁可删规则，不写“好看一点”。

## 十、不做什么

- 不用“材质数量”冒充美术；
- 不用“堆道具”冒充细节；
- 不用“全图高亮”冒充可见性；
- 不先上材质再补明度；
- 不动 18 图、不编译 bridge VMF。

## 十一、交付路径

- 主笔记：`reports\r517_learn_art_direction.md`
- 明度语法：`reports\r517_value_grammar.md`
- 六张身份卡：`reports\r517_visual_identity_cards_6.md`
- 六张材质板：`reports\r517_material_boards_6.md`
- 六张剪影：`reports\r517_landmark_silhouettes_6.md`
- 反例：`reports\r517_art_counterexamples.md`

## 十二、信心指数

8/10。

可信部分：缺口来自 `r517_map_audit_static.md` 的材质/模型/层数数据；四值语法、3 层景深、地标占比 ≥8% 都是可核判据；资源与 `r517_learning_resources_batch3.md` 对齐。

扣分点：具体色号和明度值要等实拍/引擎复测；六张身份卡未画，不能提前说“过关”；maze 参考图 0 张，美术方向可能还要补三方图样本。
