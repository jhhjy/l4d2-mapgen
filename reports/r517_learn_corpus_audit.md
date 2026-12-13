# R517 P8 语料与量化审计（r517_learn_corpus_audit）

> 范围：只做 P8「语料与量化审计」一条线。只读：不改 VMF、不编译、不启游戏、不新增下载、不编 BV、不嵌未授权大图。
> 服从：`reports\r517_north_star.md`（三条硬底线、四条质量轴、六条设计法）；六类世界身份以其 §五为准，不自创。
> 字段归口：挂 `r517_learn_pcg_fields.md` 八组 `site.* / shoreline.* / abutment.* / approach.* / route.* / room.* / landmark.* / material_zone.*`；八组没有的单列「缺口字段」，不开新组名。
> 口径总说明：1 Source unit = 1 英寸 = 0.0254 m；1 m ≈ 39.3701 u（`r517_learn_pcg_fields.md` §5 说明，unitsPerMeter=39.3700787）。BSP 最近邻/簇距由 `tool\r517_bsp_corpus.py` 按 220 u 连接阈值成簇后统计；视频侧距离全部为目测、`spacing_m=unknown`，不入库定值。
> 审计日期：2026-12-11（UTC+8）。

---

## 0. 审计对象与文件底数（可复核）

| 文件 | 行数/规模 | 本审计用途 |
| --- | --- | --- |
| `reports\r517_bsp_prop_corpus.csv` | 3,271 数据行（195 个 map 名，含自有实验图与官方图混排） | 全量 BSP 底数；本审计只取可明确归类的行 |
| `reports\r517_bsp_prop_corpus_official.csv` | 1,242 数据行（24 个官方图名，含 c5m1 sndscape 变体） | 官方 BSP 测量来源（列：map/class/model/count/nn_median_u/nn_median_m/clusters/cluster_size_median/cluster_gap_median_u/cluster_gap_median_m） |
| `reports\r517_roadside_corpus.csv` | 6 个路段行（行2–行7） | 视频段台账（列：map/bv/class/camp/tier/segment/t_start/t_end/frames/…） |
| `reports\r517_roadside_objects.csv` | 50 个物件观察行（行2–行50） | 视频侧定性物件清单；`spacing_m` 列全部 unknown |
| `reports\r517_bili_roadside_notes.md` | §二 c1m2 试点、§五 圣诞大桥、§六 DayBreak 反例 | 视频拉片口径与单图假设 |
| `reports\r517_reference_board.md` | 主表 37 行 + 未归类 10 行，URL 全部 HEAD 200/渲染核验 | 参考图来源（无 URL 不进主表） |
| `reports\r517_map_audit_static.md` | §二 全表 15 张自有定版图（行22–行36） | 自有成品材质/模型底数（非外部样本） |
| `reports\r517_reference_inventory.md` §一/§二、`r517_roadside_corpus_plan.md` §三 | 台账 | 已登记视频条目与跨图族底数 |

> 说明：`reports\r517_bsp_prop_corpus_v2.csv`、`_ext.csv`、`r517_bsp_family_models.csv` 非本线必读，本文不引用其数值；`D:\L4D2_Work\bili\raw\` 内另有未入台账的旧视频文件，未登记即不计入样本，不据文件名推断内容。

---

## A. 每类样本盘点表（目标 ≥4 张图 × 3 段；不足标「未饱和」）

口径：
- **参考图（独立 URL）**：`r517_reference_board.md` 主表中去裁切后的独立来源 URL 数；裁切行单列、不计独立来源。主表行数一并括注。
- **视频段**：已在 `r517_roadside_corpus.csv` 登记时间段、或 `r517_bili_roadside_notes.md` 明确切分的有效路段；整片未抽段的视频只计「条」不计「段」。
- **官方 BSP 地图样本**：`r517_bsp_prop_corpus_official.csv` 中可归入本类的图；24 张官方图为通用池，非六类专属，仅 c5m5_bridge 可归 bridge。
- 样本量 <3 的数值一律标「仅供参考，未饱和」。

### A.1 六类盘点主表

| 类别 | 参考图（独立URL/主表行） | 视频段（已登记） | 视频条（整片，未抽段不计段） | 官方BSP专属图 | 饱和判定 |
| --- | --- | --- | --- | --- | --- |
| maze 篱径迷宫 | **0**（主表 0 行；board 文末「maze 0」） | 2 段 | 2 条 | 无 | **未饱和**（图 0、段 2<3） |
| island 海岛 | 8 独立URL / 9 主表行（#2,#14,#15,#16,#17,#18,#19,#20；#21 为 #14 裁切） | 1 段 | 1 条 | 无 | **未饱和**（图 8≥4，段 1<3） |
| wheat 麦田 | 1 独立URL / 3 主表行（#22；#23,#24 为同图裁切） | 1 段 | 2 条 | 无 | **未饱和**（图 1、段 1） |
| highrise 在建高层 | 7 独立URL / 9 主表行（#1,#3,#5,#25,#26,#27,#28；#29,#30 裁切） | 1 段 | 2 条 | 无 | **未饱和**（图 7≥4，段 1<3） |
| metro 地铁 | 6 独立URL / 8 主表行（#4,#31,#32,#33,#34,#35；#36,#37 裁切） | **0 段** | 1 条 | 无 | **未饱和**（图 6≥4，段 0） |
| bridge 公路桥 | 2 独立URL / 6 主表行（#8 c5m5 钢塔桥面；#9 L4D1 桁架铁路桥；#10–#13 裁切） | 2（教区1段 + 圣诞大桥同源切分；独立来源2） | 2 可用条 + 1 降级条 | c5m5_bridge（official.csv 行1155–1243） | **未饱和**（图 2<4；独立视频 2 条） |

### A.2 来源清单（路径 / URL / 台账行号）

**maze（未饱和）**
- 参考图：无。`r517_reference_board.md` 主表无 maze 行，文末说明「maze 官方截图中无可识别绿篱/石墙迷宫场景，未硬分」。
- 视频段①：`BV1b4411872g` 死亡中心 c1m2，300–420 s，30 帧（`r517_roadside_corpus.csv` 行2；BSP 侧 c1m2_streets，`r517_bili_roadside_notes.md` §二；帧板 `D:\L4D2_Work\bili\roadside\BV1b4411872g\l1\main\`）。注意：该段是官方城市街道，被 corpus 标 class=maze，**不是绿篱迷宫**，归类存疑，仅作城市路侧旁证。
- 视频段②：`BV1vb4y1K7iQ` 城市17，460–580 s，30 帧（`r517_roadside_corpus.csv` 行6；`D:\L4D2_Work\bili\roadside\BV1vb4y1K7iQ\l1\street\`；同条亦载于 `r517_reference_inventory.md` §一 BatchA）。
- 官方BSP：无专属。

**island（未饱和）**
- 参考图 8 条独立URL：board #2 VDC S4 沼泽雾岸 `https://developer.valvesoftware.com/w/images/8/8c/Left_4_Dead_2_-_Screenshot_4.jpg`；#14 沼泽雾岸火窗木屋、#15 暴雨积水手电、#16 雨夜林地、#17 L4D1 黄昏林地、#18 L4D1 岩壁铁路切口、#19 L4D1 树干丛、#20 L4D1 雾中岩坡（均 shared.akamai.steamstatic.com / appdetails 550/500，HEAD 200，见 board 主表 #14–#20 行）。
- 视频段：`BV1p94y197Yj` 摩西岛阴影，1060–1180 s，30 帧（`r517_roadside_corpus.csv` 行7；`D:\L4D2_Work\bili\roadside\BV1p94y197Yj\l1\shore\`；BatchA 见 inventory §一）。
- 官方BSP：无专属。

**wheat（未饱和）**
- 参考图 1 条独立URL：board #22 L4D2 夜高秆作物丛 `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_9488e329bb42d792a059fb44cb7135d25b6262f5.1920x1080.jpg?t=1772742214`（HEAD 200；#23/#24 为同图裁切，board 自注「仅一张来源，样本不足，不作硬阈值依据」）。
- 视频段：`BV16G411t7XG` 暴风骤雨 c4，0–120 s，30 帧（`r517_roadside_corpus.csv` 行3；`D:\L4D2_Work\bili\roadside\BV16G411t7XG\l1\rural\`）。
- 视频条（未抽段）：`BV1m3xDzMEuX` 困惑1·噩梦，46.9 min，四人写专非单通（`r517_reference_inventory.md` §一；`D:\L4D2_Work\bili\raw\BV1m3xDzMEuX.mp4` 593 MB）。
- 官方BSP：无专属（c2m4_barns / c3m4_plantation 为农场邻近图，不计麦田专属）。

**highrise（未饱和）**
- 参考图 7 条独立URL：board #1 VDC S1 火烧钢桁架、#3 VDC S7 暴雨闪电、#5 VDC S8 在建楼体；#25 暴雨闪电远景楼影、#26 街道火墙、#27 L4D1 夜城楼群、#28 L4D1 屋顶停机坪（HEAD 200，board 主表 #1/#3/#5/#25–#28 行）。
- 视频段：`BV1vw4m197a1` 2019（4K HDR 未来风），225–345 s，30 帧（`r517_roadside_corpus.csv` 行5；`D:\L4D2_Work\bili\roadside\BV1vw4m197a1\l1\highcourt\`）。
- 视频条（未抽段）：`BV1wKnN6TErS` 2019，16.8 min（`r517_reference_inventory.md` §一 BatchA）。注意：此条与段用 `BV1vw4m197a1` 图名同写「2019」但 BV 不同，台账未合并，本文不视为同一来源。
- 官方BSP：无专属。

**metro（未饱和）**
- 参考图 6 条独立URL：board #4 VDC S9 青绿天幕暖橙灯点；#31 暮色霓虹钢棚、#32 法式窄街砖阳台、#33 L4D1 地下铁轨隧道、#34 L4D1 医院走廊、#35 L4D1 ICU 病房电梯厅（HEAD 200，board 主表 #4/#31–#35 行）。
- 视频段：无（`r517_roadside_corpus.csv` 无 metro 行）。
- 视频条（未抽段）：`BV1wKNh6ME1a` 莫斯科，44.6 min，四人写专非单通（`r517_reference_inventory.md` §一；`D:\L4D2_Work\bili\raw\BV1wKNh6ME1a.mp4` 280 MB）。
- 官方BSP：无专属。

**bridge（未饱和）**
- 参考图 2 条独立URL：board #8 c5m5 教区大桥钢塔桥面 `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/550/ss_67275710127ce20b62015718dbf84147fde7fc17.1920x1080.jpg?t=1772742214`；#9 L4D1 钢桁架铁路桥 `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/500/0000006035.1920x1080.jpg?t=1745368560`（HEAD 200；#10–#13 为裁切）。
- 视频段①：`BV1saaazYEUX` 教区 c5m5，1260–1400 s，35 帧（`r517_roadside_corpus.csv` 行4；`D:\L4D2_Work\bili\roadside\BV1saaazYEUX\l1\bridge\`；note 自注「未见明显桥台/护坡特写」）。
- 视频条②：`BV1CUGv66EYG` 圣诞大桥，`r517_bili_roadside_notes.md` §五切 5 段（60–180 引桥 / 180–480 主段 / 480–600 收窄 / 600–780 尾段 / 780–900 终局），同源单视频，不重复计为独立段。
- 降级条：`BV1SN411i7W2` DayBreak，标题写金门大桥但抽帧无塔/缆/吊索，`r517_bili_roadside_notes.md` §六判为反例，仅作引桥/高架参考，不计 bridge 主来源。
- 官方BSP：c5m5_bridge（`r517_bsp_prop_corpus_official.csv` 行1155–1243，89 行、315 道具）。

---

## B. 每类「道具 / 结构 / 材质」统计表

口径声明：
- 「最近邻中位」= 同图内最近同类 prop 的欧氏距离中位数，列 `nn_median_u`（official.csv / main.csv）。
- 「簇心间距中位」= 220 u 连接阈值成簇后，簇与簇中心距离的中位数，列 `cluster_gap_median_u`。
- 数量 = 列 `count` 求和；出现图数 = 该族出现的不同 map 名数。
- 非 bridge 五类**没有本类专属 BSP 测量**：下列单元格凡无 BSP 数值的，写「无本类测量」，不拿官方通用层数字冒充本类数字；官方跨图通用层单列于 B.7，不摊入六类。

### B.1 maze（未饱和；无本类BSP测量）

| 分项 | 数量 | 出现图数 | 最近邻中位 | 簇心间距中位 | 来源与口径 |
| --- | --- | --- | --- | --- | --- |
| 道具（视频侧定性） | 18 物件观察行（`r517_roadside_objects.csv` 行2–15、行43–46；车辆5/阻挡4/植被2/光源2/杂物2/引导1/掩体1/标识1） | — | spacing_m 全部 unknown，不入库 | — | 视频目测，low 置信；`r517_roadside_objects.csv` 列 obj_class/spacing_m |
| 结构 | 无本类测量 | — | — | — | 官方通用层不属 maze（见 B.7） |
| 材质（自有成品侧，非样本） | maze_c1/c2/c3 材质 9/6/9，家族 3/4/3，独特模型 19/11/10（`r517_map_audit_static.md` 行28–30） | — | — | — | 自有定版图 VMF 静态体检，不是外部参考 |

### B.2 island（未饱和；无本类BSP测量）

| 分项 | 数量 | 出现图数 | 最近邻中位 | 簇心间距中位 | 来源与口径 |
| --- | --- | --- | --- | --- | --- |
| 道具（视频侧定性） | 4 物件观察行（`r517_roadside_objects.csv` 行47–50；植被1/阻挡2/引导1） | — | spacing_m unknown | — | 视频目测，low 置信 |
| 结构 | 无本类测量 | — | — | — | — |
| 材质（自有成品侧，非样本） | island_c1/c2/c3 材质 16/16/16，家族 6/6/6，独特模型 42/42/42（`r517_map_audit_static.md` 行25–27） | — | — | — | 自有定版图静态体检 |

### B.3 wheat（未饱和；无本类BSP测量）

| 分项 | 数量 | 出现图数 | 最近邻中位 | 簇心间距中位 | 来源与口径 |
| --- | --- | --- | --- | --- | --- |
| 道具（视频侧定性） | 7 物件观察行（`r517_roadside_objects.csv` 行16–22；车辆3/阻挡1/掩体1/杂物1/光源1） | — | spacing_m unknown | — | 视频目测，low 置信 |
| 结构 | 无本类测量 | — | — | — | — |
| 材质（自有成品侧，非样本） | wheat_c1/c2/c3 材质 18/24/24，家族 5/6/7，独特模型 32/46/48（`r517_map_audit_static.md` 行34–36） | — | — | — | 自有定版图静态体检 |

### B.4 highrise（未饱和；无本类BSP测量）

| 分项 | 数量 | 出现图数 | 最近邻中位 | 簇心间距中位 | 来源与口径 |
| --- | --- | --- | --- | --- | --- |
| 道具（视频侧定性） | 6 物件观察行（`r517_roadside_objects.csv` 行37–42；车辆1/杂物2/植被2/阻挡1） | — | spacing_m unknown | — | 视频目测，low 置信 |
| 结构 | 无本类测量 | — | — | — | — |
| 材质（自有成品侧，非样本） | highrise_c1/c2/c3 材质 21/21/20，家族 6/6/6，独特模型 77/80/77（`r517_map_audit_static.md` 行22–24） | — | — | — | 自有定版图静态体检 |

### B.5 metro（未饱和；无本类BSP测量）

| 分项 | 数量 | 出现图数 | 最近邻中位 | 簇心间距中位 | 来源与口径 |
| --- | --- | --- | --- | --- | --- |
| 道具（视频侧定性） | 0 行（`r517_roadside_objects.csv` 无 metro 物件） | — | — | — | 无路段即无物件标注 |
| 结构 | 无本类测量 | — | — | — | — |
| 材质（自有成品侧，非样本） | metro_c1/c2/c3 材质 17/19/18，家族 6/6/6，独特模型 62/68/59（`r517_map_audit_static.md` 行31–33） | — | — | — | 自有定版图静态体检 |

### B.6 bridge（未饱和；唯一有本类 BSP 测量的类，来源 official.csv 行1155–1243）

口径：下表数值全部出自 `r517_bsp_prop_corpus_official.csv` 的 c5m5_bridge 行；列名见 §0；nn=nn_median_u，gap=cluster_gap_median_u，cl=clusters。

| 分项 | 模型族 | 数量 | 出现图数 | 最近邻中位 nn | 簇心间距中位 gap | 来源（official.csv 行号 + 列） |
| --- | --- | --- | --- | --- | --- | --- |
| 结构·桥面模块 | bridge_gratesupports | 32 | 1（c5m5_bridge） | nn=0.0 u（同簇贴排） | **gap=256.0 u ≈ 6.50 m**，cl=16 | 行1162；列 count/clusters/cluster_gap_median_u |
| 结构·横撑 | bridge_sec_cross | 8 | 1 | nn=256.0 u | gap=256.0 u ≈ 6.50 m，cl=8 | 行1163 |
| 结构·梁顶 | bridge_beam_top | 9 | 1 | nn=256.0 u | gap=256.0 u ≈ 6.50 m，cl=9 | 行1164 |
| 结构·梁底 | bridge_beam_bottom | 8 | 1 | nn=256.0 u | gap=256.0 u ≈ 6.50 m，cl=8 | 行1165 |
| 结构·管道 | bridge_pipe01 | 8 | 1 | nn=474.0 u | gap=474.0 u ≈ 12.04 m，cl=8 | 行1167 |
| 道具·路障簇 | barricade001_128 | 9 | 1 | nn=112.5 u ≈ 2.86 m | **gap=3487.6 u ≈ 88.58 m**，cl=2 | 行1232；列 nn_median_u/cluster_gap_median_u |
| 道具·巴士 | bus01_2 | 7 | 1 | nn=268.9 u ≈ 6.83 m | gap=268.9 u，cl=7 | 行1158 |
| 道具·掀背车 | cara_82hatchback(+_glass) | 8 | 1 | nn=308.3 u ≈ 7.83 m | gap=384.0 u，cl=7 | 行1202–1203 |
| 道具·95轿车 | cara_95sedan(+_glass) | 7 | 1 | nn=357.8 u ≈ 9.09 m | gap=357.8 u，cl=7 | 行1208–1209 |
| 道具·84轿车 | cara_84sedan(+_glass) | 7 | 1 | nn=834.6 u ≈ 21.20 m | gap=834.6 u，cl=7 | 行1206–1207 |
| 道具·混凝土护栏 | concrete_barrier001_96 | 4 | 1 | nn=300.4 u ≈ 7.63 m | 无成簇 gap | 行1233 |
| 道具·轮胎 | tire001 | 6 | 1 | nn=675.8 u ≈ 17.16 m | gap=877.6 u，cl=5 | 行1189 |
| 道具·橙锥 | orange_cone001_reference | 16 | 1 | nn=229.5 u ≈ 5.83 m | gap=363.6 u ≈ 9.24 m，cl=13 | 行1187 |
| 材质 | official.csv 无 mat 列，无材质测量；bridge 三关已冻结未纳入 map_audit_static，无自有材质数 | — | — | — | — |

> B.6 限定：以上全部来自单张官方图 c5m5_bridge（出现图数=1），**样本量 1，仅供参考，未饱和**；6.50 m 模块与 88.58 m 路障簇距为单图测量，须待第二张桥图复核，不得直接写死为生成器常数。

### B.7 官方跨图通用层（非六类专属，不摊入 B.1–B.6）

来源：`tool\r517_bsp_corpus.py` 跑 `r517_bsp_prop_corpus.csv`，台账录于 `r517_reference_inventory.md` §二 与 `r517_roadside_corpus_plan.md` §三；口径同 §0（nn=nn_median_u，gap=cluster_gap_median_u）。这些是 24 张官方图的通用路侧层，**不代表任一六类**。

| 模型族 | 数量 | 出现图数 | 最近邻中位 nn | 簇心间距中位 gap | 来源 |
| --- | --- | --- | --- | --- | --- |
| 橙色锥桶 | 137 | 9 | 120 u ≈ 3.0 m | 693 u ≈ 17.6 m | inventory §二 / plan §三 |
| 交通桶 | 41 | 6 | 71 u ≈ 1.8 m | 771 u ≈ 19.6 m | 同上 |
| 轮胎堆 | 86 | 7 | 202 u ≈ 5.1 m | 878 u ≈ 22.3 m | 同上 |
| 垃圾箱 | 34 | 6 | 137 u ≈ 3.5 m | 1126 u ≈ 28.6 m | 同上 |
| 95 轿车 | 38 | 9 | 575 u ≈ 14.6 m | 358 u ≈ 9.1 m | 同上 |
| 交通护栏 | 36 | 7 | 289 u ≈ 7.3 m | — | 同上 |
| 混凝土护栏 | 14 | 4 | 199 u ≈ 5.1 m | — | 同上 |

> 样本量说明：以上跨图族出现图数 4–9，属通用层；视频侧 c1m2 试点（`r517_bili_roadside_notes.md` §二 BSP 表）为第二来源。

---

## C. 每类规律卡（门槛：≥3 图复现 + ≥2 来源 + 1 反例 + 1 生成器字段；不达标的不进圣经）

### C.0 达标卡（通用层，非六类专属）

**卡 G1：小道具按「簇」布置，簇与簇之间留空，不做等距长龙。**

- 规律一句话：同类小件 1–3 件贴成一簇，簇间留 15–30 m 空档；等距长龙会把路读成测试场。
- 证据（≥3 图复现、≥2 来源）：
  - 来源①官方 BSP 跨图：橙锥 137 件/9 图，nn 120 u、簇距 693 u（`r517_reference_inventory.md` §二，源 `r517_bsp_prop_corpus.csv` 列 count/nn_median_u/cluster_gap_median_u）；交通桶 41 件/6 图，nn 71 u、簇距 771 u（同）；轮胎 86 件/7 图，nn 202 u、簇距 878 u（同）。
  - 来源②视频试点 BSP 侧：c1m2_streets 橙锥 44 件分 22 簇、簇心 470 u≈11.9 m；交通桶 26 件分 16 簇、簇心 771 u（`r517_bili_roadside_notes.md` §二 BSP 表，列 clusters/cluster_gap_median_u）。
- 反例：购物车 39 件/5 图、nn 1170 u≈29.7 m，仅个别图密集，不能当通则（`r517_roadside_corpus_plan.md` §三 表「仅个别图密集，不能当通则」）。
- 生成器字段：`room.cover_cluster_gap_units`（见 §E 字段表）。
- 门槛核对：≥3 图复现 ✓（9/6/7 图）；≥2 来源 ✓（官方 BSP 跨图 + c1m2 视频试点）；有反例 ✓；可落字段 ✓。**此卡为通用层，不专属任一六类。**

### C.1 maze —— 无达标规律卡（样本未饱和）

- 现状：参考图 0、视频段 2，无第二来源 BSP 测量；不满足 ≥3 图 + ≥2 来源。
- 待验假设（仅假设，不进圣经）：城市路侧车辆贴路缘横停（`r517_roadside_objects.csv` 行2/4/7），但单段目测、spacing unknown，待补样本。

### C.2 island —— 无达标规律卡（样本未饱和）

- 现状：图 8 但视频段 1、无本类 BSP；不满足门槛。
- 待验假设（不进圣经）：雾岸低照度、枯树灌丛作间断遮挡（`r517_roadside_objects.csv` 行47），单段。

### C.3 wheat —— 无达标规律卡（样本未饱和）

- 现状：图 1、段 1；不满足门槛。
- 待验假设（不进圣经）：农舍/车辆/电线杆沿路点布（`r517_roadside_objects.csv` 行17–22），单段目测。

### C.4 highrise —— 无达标规律卡（样本未饱和）

- 现状：图 7 但段 1、无本类 BSP；不满足门槛。
- 待验假设（不进圣经）：板房/花箱/物料箱沿广场边布（`r517_roadside_objects.csv` 行37–42），单段。

### C.5 metro —— 无达标规律卡（样本未饱和）

- 现状：图 6 但段 0、无物件标注、无本类 BSP；不满足门槛。
- 待验假设：无（连单段观察都没有，不列假设）。

### C.6 bridge —— 无达标规律卡（样本未饱和）

- 现状：唯一有 BSP 测量的类，但出现图数=1（c5m5_bridge 单图），独立视频 2 条（c5m5 与圣诞大桥），不满足 ≥3 图。
- 待验假设（不进圣经，待第二桥图复核）：桥面结构按 256 u≈6.50 m 模块重复（official.csv 行1162–1165）；路障按 88.58 m 远距离成簇做段落收窄（行1232）；与 `r517_bili_roadside_notes.md` §五 圣诞大桥「一侧连续硬边、一侧点状车辆」目测同向，但单图不进圣经。

---

## D. 样本缺口表

| # | 缺口项 | 缺口性质 | 证据出处 | 补法（只写补什么来源，不写「去下载」） |
| --- | --- | --- | --- | --- |
| D1 | **maze 参考图 0** | 无样本（board 主表 0 行，官方截图无绿篱/石墙/铁艺门/温室可识别场景） | `r517_reference_board.md` 文末「maze 0」；`r517_learning_plan_portfolio.md` §九 缺口列名 | 待 stock 源（Unsplash/Pexels/Pixabay/Wikimedia，当前被合规层拦截）可达后，补欧式庄园绿篱迷宫、旧砖碎石路、铁艺门、中央玻璃温室的可核验实景参考图，补后过 HEAD 核验再入主表 |
| D2 | **wheat 三方图缺（只有官方 1 张来源图）** | 样本未饱和 / 只有官方图：board #22 单来源，#23/#24 为裁切；BatchA 玉米地视频为四人写专非单通且未抽路段 | `r517_reference_board.md` #22 行自注「仅一张来源，样本不足」；`r517_reference_inventory.md` §一 wheat 行标 solo=否 | 补 1 条麦田/平原农田三方走图参考，按进场路/战斗主路/离场段抽 3 段，语料表标 solo=否；现有 #22 不作硬阈值 |
| D3 | **bridge 桥台 / 护坡缺** | 样本未饱和 / 只有桥面段：c5m5 视频段 note「未见明显桥台/护坡特写」，圣诞大桥为桥面冲刺图，均无两岸桥台、翼墙、护坡、引道落地关系 | `r517_roadside_corpus.csv` 行4 note；`r517_bili_roadside_notes.md` §五（桥面为主） | 补含桥台/翼墙/护坡/引道与岸坡落地关系的桥类参考（桥梁工程图或可达实景），与现有桥面测量分开建卡；不混进桥面模块数据 |
| D4 | metro 无路段（段 0） | 样本未饱和：`r517_roadside_corpus.csv` 无 metro 行，objects 无 metro 物件 | 本文 §A.1 / §B.5 | 补站台/隧道/站厅三段观察，四人走图可接受但标 solo=否 |
| D5 | island / highrise 各仅 1 段 | 样本未饱和：段数 <3 | §A.1 | 各补第二条独立视频并抽 3 段 |
| D6 | 六类均无专属官方 BSP 测量 | 只有通用层（B.7）与 bridge 单图；official.csv 无按六类归类的族统计 | §B 全节 | 待样本饱和后按类重做族统计，禁止用通用层数字代替 |
| D7 | 缺口字段 world_type / skybox.* / nav.connectivity | 八组表无此三组，本语料不可判定 | §E 缺口字段表 | 留待字段表阶段裁定，不在本线编造区间 |

---

## E. 五条可执行规则 + 反例 + 字段 + 图

### E.1 五条规则（每条：规则 / 出处 / 支撑设计法）

**规则 R1：小道具成簇布置，簇心间距按 15–30 m 留空，禁止等距长龙。**
- 出处：`r517_reference_inventory.md` §二（橙锥137/9图 nn120u 簇距693u；交通桶41/6 nn71 簇距771u；轮胎86/7 nn202 簇距878u，源 `r517_bsp_prop_corpus.csv` 列 count/nn_median_u/cluster_gap_median_u）；`r517_bili_roadside_notes.md` §二 BSP 表（c1m2 锥桶44件22簇簇距470u）。
- 支撑设计法：**2 结构先于装饰**（簇位是结构点位，先定点再补装饰；结构缺簇，装饰越多越假）。

**规则 R2：车辆按稀疏点位贴路缘停放、车头顺行进方向，不排成连续墙。**
- 出处：`r517_reference_inventory.md` §二（95轿车38/9图 nn575u 簇心358u）；`r517_roadside_corpus_plan.md` §三（推翻单图「20–70 m 一辆」假设：城市停车可 9–15 m 一辆）；视频侧 c1m2 轿车5辆 nn793u（`r517_bili_roadside_notes.md` §二表）。
- 支撑设计法：**3 路线先于房间**（车点留出的空档服务主线拉扯与绕行，不是先铺车再反推路）。

**规则 R3：硬隔断（沙袋/墙/围栏）成段连续贴缘，压窄路宽但不封死；护栏按 5–7 m 一件分段。**
- 出处：`r517_reference_inventory.md` §二（交通护栏36/7图 nn289u≈7.3m；混凝土护栏14/4图 nn199u≈5.1m）；反例侧 `r517_roadside_corpus_plan.md` §三（混凝土墙段9件仅1图89u，假设3只单图成立，不得外推）。
- 支撑设计法：**2 结构先于装饰**（隔断段是边界结构，先成线再谈材质）。

**规则 R4（暂定，待第二桥图复核，不写死）：bridge 桥面结构按 256 u≈6.50 m 模块重复，路障按远簇（88.58 m）做段落收窄。**
- 出处：`r517_bsp_prop_corpus_official.csv` 行1162–1165（gratesupports/sec_cross/beam_top/beam_bottom 均 gap=256.0u）、行1232（barricade001_128 gap=3487.6u≈88.58m）；单图 c5m5_bridge，出现图数=1。
- 支撑设计法：**2 结构先于装饰**（梁/拱/格栅模块是结构层，先立模块节奏再补车辆道具）。
- 状态：样本量 1，标「仅供参考，未饱和」，不得直接进生成器常数。

**规则 R5：样本未饱和前冻结 18 图视觉；单图/单视频规律不进圣经，先过 ≥3 图 + ≥2 来源闸门。**
- 出处：`r517_learning_plan_portfolio.md` §九 P8 闸门；`r517_roadside_corpus_plan.md` §四 规则门槛、§五 统一重构启动条件；`r517_bili_roadside_notes.md` 开头冻结说明。
- 支撑设计法：**6 闸门先于复制**（c1 样板过用户确认前，不复制换色、不堆细节）。

### E.2 反例（1 个）

**DayBreak（BV1SN411i7W2）标题写「金门大桥」，抽帧却无桥塔/主缆/吊索，不能当悬索桥参考。**
- 出处：`r517_bili_roadside_notes.md` §六（0–1320s 城市街道；1440–1920s 仅高架/引桥，无塔无缆；2040–2760s 工业场院；2880–3360s 屋顶终局）。
- 教训：选片不能只看标题桥名，必须先看 3 张总览拼板确认「塔/缆/吊索（或本类等价标志三件套）」再细读；标题地图名/梗不等于画面结构。此条同时说明：标题归类失误会让单源假规律混入，须由 R5 闸门拦。

### E.3 生成器字段（五列：字段名/类型/区间/依赖/验收）

挂现有八组的字段：

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
| --- | --- | --- | --- | --- |
| `room.cover_cluster_gap_units` | int（u） | 600–1200 u（≈15–30 m，通用层 G1；提案值待复测） | `room.room_rect`、`route.segments` | 同簇小件 1–3 件，簇心间距落入区间；等距长龙（方差<10% 且连续>5件）判失败；来源 G1（§C.0） |
| `route.segments[].vehicle_spacing_units` | int（u） | 城市停车 355–590 u（≈9–15 m）；稀疏点位可放宽（R2，提案待复测） | `route.route_nodes` | 车辆贴路缘、车头顺向；车距落入区间，不连成连续墙；出处 inventory §二 95轿车行 |
| `material_zone.hard_barrier_segment_u` | int（u） | 护栏 199–289 u（≈5–7 m，R3 通用层）；单图混凝土墙段不外推 | `material_zone.zone_rect` | 隔断成段连续贴缘、压窄不封死；不得按单图89u外推（plan §三反例） |
| `abutment.module_pitch_u`（R4 暂定） | int（u） | 256 u≈6.50 m（单图测量，未饱和，禁写死） | `abutment.abut_pos`、`route.segments` | 仅作占位字段；第二桥图复核前验收为空，不得入常数表 |

### E.4 缺口字段（八组表没有，单列，不开新组名；本语料不可判定区间）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
| --- | --- | --- | --- | --- |
| `world_type`（缺口） | enum | 本语料不可判定，留待字段表阶段裁定 | 无 | 本审计无样本支撑，不写区间、不写验收 |
| `skybox.layer_count`（缺口） | int | 本语料不可判定 | `site.bounds` | 同上；3D skybox 远景层数未在任何 CSV/台账统计 |
| `nav.connectivity`（缺口） | float/bool | 本语料不可判定 | `route.route_nodes` | 同上；NAV 主连通块占比无 JSON 键，待编译后实测（对齐 `r517_learn_pcg_fields.md` §6 缺口#4） |

### E.5 图：六类样本饱和 ASCII 条形图（图数门槛=4，段数门槛=3）

```
类别        参考图(独立URL)  门槛4   | 视频段  门槛3   | 判定
maze        ■ 0             缺 4    | ■■ 2    缺 1    | 未饱和
island      ■■■■■■■■ 8      达标    | ■ 1      缺 2    | 未饱和(段不足)
wheat       ■ 1             缺 3    | ■ 1      缺 2    | 未饱和
highrise    ■■■■■■■ 7       达标    | ■ 1      缺 2    | 未饱和(段不足)
metro       ■■■■■■ 6        达标    | ■ 0      缺 3    | 未饱和(段为0)
bridge      ■■ 2             缺 2    | ■■ 2     缺 1    | 未饱和(图不足)

图例：■=1 个样本；图数=reference_board 独立URL；段数=roadside_corpus.csv 已登记时间段
读数：6 类全部未饱和；无一类同时满足 ≥4 图 × ≥3 段。
```

---

## F. 闸门自检（对照 P8 闸门，逐条写 PASS/FAIL）

| 闸门项 | 判定 | 说明 |
| --- | --- | --- |
| 只有 1 张图/1 段视频的规律不进圣经 | **PASS** | C.1–C.6 六类均无达标卡；R4 单图标暂定未饱和；仅 C.0 通用层 G1 过门槛 |
| 每个数值带来源路径/URL 和统计口径 | **PASS**（bridge 测量行号可溯；通用层引台账章节；视频侧 spacing 全部标 unknown 不造数） | 见 §B 各表来源列、§0 口径 |
| 每条规律有反例，无反例降级为假设 | **PASS** | G1 有购物车反例；R3 有混凝土墙段单图反例；R4/E.2 有 DayBreak 反例 |
| 每类 ≥4 图 × ≥3 段，否则标「未饱和」 | **FAIL** | 6 类全部未饱和：maze 图0段2；island 图8段1；wheat 图1段1；highrise 图7段1；metro 图6段0；bridge 图2段2 |
| 不新增下载、不编 BV、不嵌未授权大图 | **PASS** | 未联网下载；BV 全部抄自台账/原文件，未虚构；正文不嵌图 |
| 只读：不改 VMF/不编译/不启游戏/只写本 md | **PASS** | 本线未触碰任何 VMF/BSP/游戏 |

**总体闸门：FAIL。** 理由：唯一硬性未达项是样本饱和（≥4图×≥3段），六类全缺；其余可追溯性、反例、冻结、只读项全部 PASS。FAIL 不掩盖，按 §D 缺口表补样后再复审；在饱和前 18 图视觉继续冻结。

---

## G. 信心指数

**6.5/10。**

可信部分：
- bridge c5m5_bridge 全部测量值逐行核自 `r517_bsp_prop_corpus_official.csv`（行1155–1243，行号已标），换算按 1m=39.3701u；
- reference board 独立URL/裁切计数由主表逐行核对；roadside 段数、物件行数由两个 CSV 实读；
- 通用层橙锥/交通桶/轮胎/95轿车/两类护栏已用 official.csv 独立复核一致；其余引 inventory §二 / plan §三 项目脚本台账；
- 未饱和判定与缺口均有文件行号支撑，未编造 BV、未补下载。

扣分点：
1. 非 bridge 五类无本类 BSP 测量，B 表道具/结构格大量为「无本类测量」，量化厚度不足（-1.5）；
2. 垃圾箱族口径（台账34/6）与宽匹配（38/7）存在族定义差异，只引台账、不进规则（-0.5）；
3. 视频侧全部 low 置信目测、spacing unknown，不能提供任何视频侧数值（-1）；
4. R4 6.50m/88.58m 为单图测量，标暂定但仍列入字段表占位，存在被误当常数的风险（-0.5）。
