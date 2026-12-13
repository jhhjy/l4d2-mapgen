# R517 第三批学习资源与桥类补课计划

更新：2026-12-11 16:20（UTC+8）
用途：用户否掉当前桥类成品后，先把“桥址、结构、美术、节奏”四层补课补足；本文件只列资源、学习顺序与验收口径，不代表已经学完，也不据此改图。

## 一、先承认问题：不是缺道具，是缺四层

当前桥类的失败点，用代码就能定位，不需要猜：

- **没有场地**：`tool\make_bridge_alone.py` 的 `shell()` 只做了一块 `GORGE` 灰色平地 + 四面天空墙，没有河床、两岸、岸坡、护坡、常水位，也没有远景山体或城市轮廓。玩家看到的是“桥板悬在灰盒子里”。
- **没有进桥序列**：c2 的 `deck(0, total)` 从 x=0 直接起板，没有桥台、翼墙、引道、桥头路基，也没有“从岸上进入桥面”的过渡。桥是凭空开始的。
- **结构读错了**：`tower()` 是两条塔腿 + 两道横梁，读成“门架”；`cable_fan()` 只是 7 根斜索从塔顶往桥面拉，没有主缆、鞍座、锚碇、吊杆，读不成悬索桥。`pier()` 是桥面正中一根独柱，不是承台+墩柱+墩帽的桥墩。
- **没有美术方向**：材质只有 6 个，桥面、护栏、钢构、格栅各一种；没有材质分区、明度层级、地标剪影、3D skybox；光照只有一盏 `light_environment` + 一盏 `env_sun` + 雾。
- **没有构图**：桥面一条直线铺到底，没有“岸上收口 → 桥头门架 → 主跨 → 收窄 → 断口/终局”的段落，也没有地标作为视线锚点。

结论：再往桥上堆集装箱、沙袋、锥桶，只会把“灰盒子里的桥板”变成“灰盒子里堆满道具的桥板”。这一步必须停。

## 二、资源清单（按先用顺序）

### A. 桥梁工程与结构（先读，决定“桥为什么成立”）

1. **FHWA《Bridge Geometry Manual》2022，FHWA-HIF-22-034**
   本地：`D:\L4D2_Work\refs\r517\more\fhwa_bridge_geometry_manual_2022.pdf`（10,341,851 字节，已完整）。
   用法：第 1 章桥型/跨长/布局与术语；第 3 章纵断面；第 4 章超高；第 6–9 章混凝土梁/节段；第 10–14 章钢梁/桁架/拱。重点抄“桥面横断面、桥台与桥墩定位、梁高、净空、预拱度”这些能落生成器字段的量。
   注意：这本是“几何手册”，不负责两岸景观；两岸与基础要配 AISC 和实桥解剖。

2. **AISC/NSBA《Steel Bridge Design Handbook》20 章 + 设计示例**
   链接：https://www.aisc.org/bridges/bridge-resource-center/steel-bridge-design-handbook/
   用法：按桥型拆构件——梁桥的梁、横撑、支座、桥台；桁架的弦杆、腹杆、节点；拱桥的拱肋、系杆、横撑、拱脚。不要抄荷载计算，只抄“构件名称、连接关系、落地关系”。

3. **实桥解剖参考**
   金门大桥（悬索：塔、主缆、吊索、锚碇、加劲梁）；福斯桥（悬臂桁架：塔、臂、锚跨）；一座本地梁桥（桥台、翼墙、护坡、支座、伸缩缝）。
   用法：每座桥画一张“构件分解图”，标出“哪些构件必须落地、哪些必须成对、缺一件会读成什么”。

### B. 关卡设计与节奏（决定“玩家怎么走、在哪打”）

4. **GDC 2014《Level Design Workshop Section Three: Pacing》英文/中文**
   本地中文版：`D:\L4D2_Work\refs\r517\more\gdc2014_pacing_cn.pdf`（2,924,711 字节，已完整）。
   英文版：`D:\L4D2_Work\refs\r517\gdc2014_pacing.pdf`（2,759,547 字节）。
   用法：把 L4D 的空间词压成一条路线卡——Open → Funnel-In → Single-File → Crescendo → Finale；每个节点写“宽度、掩体、视线、退路”。

5. **The Level Design Book 15 章**
   本地：`D:\L4D2_Work\refs\r517\ldb\`（216,287 字节）。
   优先读：`process_blockout_massing_composition.md`（空间层级/地标/approach）、`process_blockout_wayfinding.md`（地面构图 55%、光照/颜色 40%、硬屏障 98%）、`process_layout_flow_circulation.md`（路宽与分支）、`process_blockout_metrics_modular.md`（模块套件）。
   用法：不要再用“透视线引导”当设计；改用空间层级、硬边界、地面材质变化和地标。

6. **Valve 官方 L4D 文档**
   - Left 4 Dead Design Theory：https://developer.valvesoftware.com/wiki/Left_4_Dead_Design_Theory
   - L4D Nav Flow：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Flow
   - L4D Outdoor Levels：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Outdoor_Levels
   - L4D2 Level Creation：https://developer.valvesoftware.com/wiki/Left_4_Dead_2_Level_Creation
   用法：把 PLAYER_START / CHECKPOINT / FINALE、户外地形、天气与光照的硬规则抄进生成器验收项。

7. **Kevin Lynch《The Image of the City》五元素**
   paths / edges / districts / nodes / landmarks。
   用法：桥类映射为“引道=path、护栏/岸线=edge、桥头堡=node、桥塔/拱肋=landmark、两岸街区=district”。这能直接决定“两岸放什么、哪里收口”。

### C. 美术与构图（决定“为什么好看”）

8. **《Framed Ink》构图法**
   官方出版社：https://designstudiopress.com/products/framed-ink
   官方样章（西班牙语）：https://anayamultimedia.es/primer_capitulo/tinta.pdf
   用法：单图构图、明度块、剪影、镜头连续性。桥类先做“黑白明度块”，保证没有材质也能读。

9. **James Gurney《Color and Light》**
   用法：色温对比、空气透视、天空光与反射光。桥面是低明度暖灰，天空是高明度冷灰，两岸植被压暗，桥塔/拱肋用高对比剪影。

10. **Ching《Architecture: Form, Space, and Order》**
    官方第五版：https://www.wiley.com/en-in/Architecture%3A+Form%2C+Space%2C+and+Order%2C+5th+Edition-p-9781119853374
    用法： openings、circulation、proportion、scale。桥头堡不是“盒子”，要有门洞、台阶、檐口、基座、比例关系。

11. **GDC Dan Cox 两场**
    - Interior Design and Environment Art: Mastering Space, Mastering Place：https://www.gdcvault.com/play/1022089/Interior-Design-and-Environment-Art
    - Creating Captivating and Simple Visuals: The Power of Intentional Design：https://gdcvault.com/play/1025979/Creating-Captivating-and-Simple-Visuals
    用法：秩序、丰富性、表达、对比、重复；先大形后细节，不要用杂物填空。

12. **Polycount 环境艺术流程**
    https://polycount.com/discussion/234863/pov-you-need-to-create-a-big-environment-where-do-you-start
    用法：white-box → 模块化套件 → 材质 → 灯光 → 道具。桥类必须先过 white-box，不能直接上材质和道具。

### D. 程序化生成（决定“怎么让生成器稳定产出”）

13. **《Procedural Content Generation in Games》**
    本地第 1 章：`D:\L4D2_Work\refs\r517\more\pcgbook_ch01_introduction.pdf`（582,979 字节，已完整）。
    全书：https://pcgbook.com
    用法：生成、评估、表示三层；先定义“什么算合格桥”，再写生成规则。

14. **Müller 等 2006《Procedural Modeling of Buildings》**
    本地：`D:\L4D2_Work\refs\r517\more\procedural_modeling_buildings_siggraph2006.pdf`（4,135,020 字节，已完整）。
    用法：CGA shape grammar 的“体量 → 立面 → 窗/门/栏杆”分层；桥头堡和岸上建筑可以借这套分层，不要一个盒子糊到底。

15. **Parish & Müller 2001《Procedural Modeling of Cities》**
    链接：https://www.v-must.net/-sequin/PAPERS/Parish_Mueller_Cities.pdf
    本地：`D:\L4D2_Work\refs\r517\more\parish_muller_2001_procedural_cities.pdf`（712,704 字节，未完整，可能仍缺尾部）。
    用法：L-system 生成高速/街道/地块/建筑；桥头引道与两岸街区可以按“路→地块→建筑”顺序生成。

16. **Chen 等 2008《Interactive Procedural Street Modeling》**
    https://www.sci.utah.edu/~chengu/street_sig08/street_project.htm
    用法：tensor field 引导街道网；引道不必是直线，可以顺着岸线弯一下，桥才有“选址感”。

17. **WFC / MapGenerator**
    - https://github.com/mxgmn/WaveFunctionCollapse
    - https://github.com/ProbableTrain/MapGenerator
    用法：只借“邻接约束 + 分阶段（路→街区→地块→建筑）”，不要拿 WFC 直接拼整座桥。

### E. Source 引擎专项（决定“在 L4D2 里怎么落地”）

18. **Valve 光照与天空**
    - Skybox lighting：https://developer.valvesoftware.com/wiki/Skybox_lighting
    - Light_environment：https://developer.valvesoftware.com/wiki/Light_environment
    用法：`light_environment`、`env_sun`、`shadow_control` 角度必须一致；3D skybox 用 `sky_camera` 做远景山体/城市轮廓，不能用天空墙糊。
19. **Displacement / Outdoor Levels**
    https://developer.valvesoftware.com/wiki/Displacement
    https://developer.valvesoftware.com/wiki/L4D_Level_Design/Outdoor_Levels
    用法：河岸、岸坡、护坡用 displacement，不用一堆方块；先做低密度大形，再局部加密。
20. **Nav Meshes / Nav Flow**
    https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Meshes
    用法：桥面、检修通道、断口绕行都要有 nav；checkpoint/finale 用 PLAYER_START / CHECKPOINT / FINALE 标。

## 三、学习顺序与验收（不许“看完就算”）

### 第 1 阶段：桥的解剖（2 天）

读：FHWA 第 1、3、6、10、14 章；AISC 桥型章节；三座实桥资料。
画：梁桥、系杆拱、悬索三张“构件分解图”。
验收：每张图至少标 20 个构件；标出“落地/成对/缺件读错”；能解释“为什么这座桥不是一块板”。

### 第 2 阶段：两岸与进桥（1 天）

读：FHWA 桥台/桥墩定位、AISC 下部结构、Valve Outdoor Levels、Lynch edges/nodes。
画：桥址剖面图 + 进桥平面图。
验收：两岸闭合；有桥台、翼墙、引道、护坡、常水位/洪水位；玩家能从岸上走到桥面，不是传送上去。

### 第 3 阶段：美术方向（2 天）

读：Framed Ink、Color and Light、Ching、GDC Dan Cox、Polycount。
做：3 张 mood board（晨雾/黄昏/阴雨各一张）+ 黑白明度块。
验收：每张有 4 级明度、1 个地标剪影、3 个材质分区、远景/中景/近景三层；去掉材质也能读出桥。

### 第 4 阶段：节奏与图纸（1 天）

读：GDC Pacing、LDB composition/wayfinding、Valve Nav Flow。
画：一张路线卡（Open → Funnel-In → Single-File → Crescendo → Finale），标 5 个节点、3 个 pinch、2 个退路。
验收：路线卡能落到生成器字段（宽度、掩体密度、障碍间距、高差、触发里程），不是形容词。

## 四、每份资源必须产出什么

- 5 条可执行规则，每条带页码/章节/链接；
- 1 个反例（“不这么做会读成什么”）；
- 1 个生成器字段（参数名 + 区间 + 验收）；
- 1 张图（剖面/构件/明度块/路线卡），不许只写文字。

没有这四件，不算“学过”，只算“看过”。

## 五、当前不做什么

- 不生成 bridge c1/c2/c3 的新 VMF；
- 不编译、不冒烟、不拍新桥图；
- 不在现有桥体上加任何道具；
- 不动 18 图视觉；
- 不把“加细节”当“设计”。

只有三张图纸（桥址剖面、三种桥型构件分解、路线卡）都过验收，才允许做 1:1 white-box；white-box 过用户确认，才允许上材质和道具。

## 六、本地资料状态（如实）

已完整：
- `fhwa_bridge_geometry_manual_2022.pdf`，10,341,851 字节；
- `gdc2014_pacing_cn.pdf`，2,924,711 字节；
- `procedural_modeling_buildings_siggraph2006.pdf`，4,135,020 字节；
- `pcgbook_ch01_introduction.pdf`，582,979 字节。

未完整：
- `parish_muller_2001_procedural_cities.pdf`，712,704 字节，可能缺尾部；
- `example_driven_urban_roads_2016.pdf`，1,716,224 字节，目标约 15.3MB，未完整；
- `framed_ink_anaya_preview_es.pdf`，0 字节，下载失败，只保留官方链接。

未落盘但已登记：
- AISC Steel Bridge Design Handbook（网页）；
- Framed Ink 官方出版社页；
- Ching 第五版官方页；
- GDC Vault 两场；
- Valve 光照/地形/nav 文档；
- WFC、MapGenerator、street modeling 项目页。

## 七、信心指数

8/10。

可信部分：当前桥的四层缺失是从 `tool\make_bridge_alone.py` 的实际代码定位的；FHWA 手册的章节与页数是从本地 PDF 目录读到的；GDC 中文讲义已本地打开确认；资料清单的 URL 来自本轮检索结果。

扣分点：两岸/桥台的具体尺寸还没有从 FHWA 手册正文逐条抄成表；AISC 手册尚未逐章读；Framed Ink 只有官方样章链接，未完整读；桥类最终参数要等图纸阶段在 Hammer 里复测，不能现在写死。
