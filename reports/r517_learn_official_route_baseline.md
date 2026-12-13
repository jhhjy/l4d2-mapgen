# R517 学习笔记：官方 BSP 路线基线（起点 / 检查点门 / 终局）

生成：2026-12-11（UTC+8）｜类型：只读学习线，官方 BSP 路线实体基线
状态：新证据，只做「官方 BSP 路线基线」一条线；未改 BSP、未改 VMF、未编译、未启游戏、未批量下载。

---

## 0. 口径（先看这段，否则数字会被用错）

**三段式硬性声明：欧氏距离 ≠ 玩家路径长度 ≠ checkpoint 间距。** 三者是三个独立量：

1. **欧氏距离（本报告全部距离列）**：两个实体 origin 之间的直线距离，三维 `sqrt(dx²+dy²+dz²)`，单位 u（Source 单位，1 u = 1 英寸 ≈ 0.0254 m，1 m = 39.37 u）。只反映"两点直线多远"，不反映玩家要走多远。
2. **玩家路径长度**：沿 NAV / 可走地面的实际步行里程，本轮**未解析 NAV，一律缺失**，不得用欧氏值顶替。
3. **checkpoint 间距**：战役相邻两个检查点（跨关）之间的段落长度，本报告**不提供、不推算**；双门图的门→门直线不是它。

**地图平面包络（X/Y/面积 m²）是第四个独立量**：它量的是整张图在地面上摊开的外接矩形尺度，与上述任何距离都不可互算、不可互相替代。

- 距离全部为**三维**欧氏距离（u）；二维（xy）距离只在 agent 临时复核文件里作参考，不进本表、不作判据。
- 包络口径：官方用 BSP `vertexes` 全顶点、本机用笔刷角点，**两者都做 1%–99% 分位裁剪**；`official_world_extent.csv` 为未裁剪 min/max 通道，本表**不引用其数值、不与分位值混用**。
- **外接盒 ≠ 可走面积**：官方图含大量不可走的背景山体 / 楼体 / 天空盒装饰，本机图接近实心可走区，包络面积比值可能高估也可能低估真实可走差距。
- 计数复核：本报告计数未照抄 CSV，而是在 agent 临时目录用只读脚本解析各 BSP lump0（实体文本块）重新统计，结果与 `official_route_entities.csv` 全部一致（§1）。

---

## 1. 数据源与三份 CSV 覆盖核对

| 数据源 | 路径 | 官方覆盖 | 说明 |
|---|---|---|---|
| 路线实体 CSV | `D:\L4D2_Work\_r517\official_route_entities.csv` | **24/24 命中，无缺** | 列：map / entities / starts / checkpoint_doors / finales / start_origins / checkpoint_origins / finale_origins / start_to_cp_u / cp_to_finale_u；另带 3 张自定义图（chengdu_cam / chengdu_min / curling_stadium）不计入 |
| 平面包络 CSV（本表 X/Y/面积来源） | `D:\L4D2_Work\_r517\official_map_extent.csv` | **24/24 命中，无缺** | 列 extent_x_u / extent_y_u / extent_z_u（1–99 分位通道）；另带 3 张自定义图 |
| 原始包络 CSV（不引用） | `D:\L4D2_Work\_r517\official_world_extent.csv` | 24/24 | 未裁剪 min/max，仅作存在性核对，数值不进表 |
| 尺度基线报告（聚合对照） | `D:\L4D2_Work\repo_heavy\reports\r517_learn_level_scale_baseline.md` §2 | **23 张，缺 1 张** | 缺 `c5m1_waterfront_sndscape.bsp`（声学变体，非可玩关，主代理剔除）；其 X/Y/面积为顶点 1–99 分位复算通道 |

核对结论：三份 CSV 对 24 张官方图（c1m1–c5m5，含 `c5m1_waterfront` 与 `c5m1_waterfront_sndscape` 两变体）**全部覆盖、无缺图**；23 张的只有尺度基线报告，缺的是 `c5m1_waterfront_sndscape.bsp`，已点名。

计数复核结果（BSP lump0 只读解析 vs CSV，24 张全部一致）：start=0 的图经类名清单排查，确为**本图无 `info_player_start`**，图内只有 `info_survivor_position`（过渡 / 救援定位）、`weapon_*_spawn`（弹药点）、`info_ambient_mob_start`（尸潮点），不是解析漏项。

---

## A. 每张官方图实体统计表（三维欧氏距离，单位 u；括号内 m = u/39.37）

列说明：starts=`info_player_start` 个数；doors=`prop_door_rotating_checkpoint` 个数；finales=`trigger_finale` 个数；起点→门 取 CSV `start_to_cp_u`（首起点→门，多门图给两个值）；门→门 为本报告只读 BSP 解析补算（CSV 无此列）；末门→finale 取 CSV `cp_to_finale_u`；X/Y/面积 来自 `official_map_extent.csv` 列 extent_x_u / extent_y_u（面积 = X×Y 外接矩形投影，m²）。

| # | BSP 文件 | starts | doors | finales | 门 targetname | 起点→门 3D u | 门→门 3D u | 末门→finale 3D u | X(m) | Y(m) | 面积(m²) | 来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | c1m1_hotel.bsp | 4 | 1 | 0 | checkpoint_entrance | 1636.4（41.6） | — | — | 284.2 | 376.5 | 106,986 | CSV 第2行；BSP 类名 info_player_start / prop_door_rotating_checkpoint |
| 2 | c1m2_streets.bsp | 0 | 2 | 0 | checkpoint_entrance; checkpoint_exit | — | 13665.6（347.1） | — | 504.6 | 500.5 | 252,542 | CSV 第3行；BSP prop_door_rotating_checkpoint×2 |
| 3 | c1m3_mall.bsp | 0 | 2 | 0 | checkpoint_entrance; checkpoint_exit | — | 9504.7（241.5） | — | 288.1 | 246.6 | 71,032 | CSV 第4行；BSP prop_door_rotating_checkpoint×2 |
| 4 | c1m4_atrium.bsp | 0 | 1 | 1 | （无 targetname） | — | — | 2971.2（75.5） | 403.4 | 434.5 | 175,307 | CSV 第5行；BSP prop_door_rotating_checkpoint / trigger_finale |
| 5 | c2m1_highway.bsp | 4 | 1 | 0 | （无 targetname） | 4985.7（126.6） | — | — | 342.3 | 333.8 | 114,264 | CSV 第6行；BSP info_player_start×4 |
| 6 | c2m2_fairgrounds.bsp | 1 | 2 | 0 | checkpoint_entrance; checkpoint_exit | 10177.0（→entrance）/ 104.7（→exit，2.7） | 10226.1（259.8） | — | 454.4 | 400.9 | 182,164 | CSV 第7行；BSP 两门 origin 配对 |
| 7 | c2m3_coaster.bsp | 1 | 2 | 0 | checkpoint_exit; checkpoint_entrance | 364.4（→exit，9.3）/ 9215.6（→entrance） | 8856.4（225.0） | — | 446.7 | 223.4 | 99,781 | CSV 第8行；BSP 两门 origin 配对 |
| 8 | c2m4_barns.bsp | 1 | 2 | 0 | checkpoint_exit; checkpoint_entrance | 152.3（→exit，3.9）/ 3871.5（→entrance） | 3744.6（95.1） | — | 225.4 | 138.5 | 31,227 | CSV 第9行；BSP 两门 origin 配对 |
| 9 | **c2m5_concert.bsp** | 1 | 1 | 1 | checkpoint_exit | 106.5（2.7） | — | 1478.9（37.6） | 388.6 | 93.3 | 36,266 | CSV 第10行；BSP 三类齐全 |
| 10 | c3m1_plankcountry.bsp | 0 | 1 | 0 | checkpoint_entrance | — | — | — | 646.7 | 324.4 | 209,825 | CSV 第11行；BSP prop_door_rotating_checkpoint |
| 11 | c3m2_swamp.bsp | 4 | 2 | 0 | checkpoint_exit; checkpoint_entrance | 407.1（→exit，10.3）/ 17819.2（→entrance） | 17645.6（448.2） | — | 428.8 | 225.0 | 96,490 | CSV 第12行；BSP 两门 origin 配对 |
| 12 | c3m3_shantytown.bsp | 1 | 2 | 0 | checkpoint_entrance; checkpoint_exit | 12311.9（→entrance）/ 159.7（→exit，4.1） | 12157.9（308.8） | — | 305.2 | 376.5 | 114,919 | CSV 第13行；BSP 两门 origin 配对 |
| 13 | c3m4_plantation.bsp | 0 | 1 | 1 | checkpoint_exit | — | — | 7399.8（188.0） | 379.6 | 390.3 | 148,162 | CSV 第14行；BSP prop_door_rotating_checkpoint / trigger_finale |
| 14 | c4m1_milltown_a.bsp | 0 | 1 | 0 | checkpoint_entrance | — | — | — | 323.6 | 318.0 | 102,889 | CSV 第15行；BSP prop_door_rotating_checkpoint |
| 15 | c4m2_sugarmill_a.bsp | 0 | 2 | 0 | checkpoint_exit; checkpoint_entrance | — | 12899.4（327.7） | — | 206.4 | 393.5 | 81,231 | CSV 第16行；BSP 两门 origin 配对 |
| 16 | c4m3_sugarmill_b.bsp | 1 | 2 | 0 | checkpoint_entrance; checkpoint_exit | 12999.5（→entrance）/ 119.0（→exit，3.0） | 12898.9（327.6） | — | 206.4 | 393.5 | 81,231 | CSV 第17行；BSP 两门 origin 配对 |
| 17 | c4m4_milltown_b.bsp | 0 | 2 | 0 | checkpoint_entrance; （无 targetname） | — | 11607.6（294.8） | — | 301.5 | 318.0 | 95,868 | CSV 第18行；BSP 两门 origin 配对 |
| 18 | c4m5_milltown_escape.bsp | 0 | 1 | 1 | （无 targetname） | — | — | 2181.2（55.4） | 326.7 | 318.0 | 103,879 | CSV 第19行；BSP prop_door_rotating_checkpoint / trigger_finale |
| 19 | c5m1_waterfront.bsp | 0 | 1 | 0 | （无 targetname） | — | — | — | 381.2 | 255.3 | 97,329 | CSV 第20行；BSP prop_door_rotating_checkpoint |
| 20 | c5m1_waterfront_sndscape.bsp | 0 | 1 | 0 | （无 targetname） | — | — | — | 512.1 | 259.8 | 133,046 | CSV 第21行；尺度基线 23 张未收录（声学变体） |
| 21 | c5m2_park.bsp | 1 | 2 | 0 | door_checkpoint; checkpoint_exit | 8807.7（→door_checkpoint）/ 220.7（→exit，5.6） | 8859.0（225.0） | — | 511.9 | 229.2 | 117,324 | CSV 第22行；BSP 两门 origin 配对 |
| 22 | c5m3_cemetery.bsp | 11 | 2 | 0 | checkpoint_exit; checkpoint_entrance | 3948.3（→exit，100.3）/ 15156.3（→entrance） | 17873.1（454.0） | — | 268.9 | 465.3 | 125,094 | CSV 第23行；BSP info_player_start×11 |
| 23 | c5m4_quarter.bsp | 2 | 2 | 0 | checkpoint_exit; checkpoint_entrance | 226.4（→exit，5.8）/ 9464.3（→entrance） | 9418.6（239.2） | — | 391.9 | 346.9 | 135,946 | CSV 第24行；BSP 两门 origin 配对 |
| 24 | **c5m5_bridge.bsp** | 1 | 1 | 1 | checkpoint_exit | 487.3（12.4） | — | 481.9（12.2） | 613.3 | 338.8 | 207,761 | CSV 第25行；BSP 三类齐全 |

复核附注：多起点图 CSV 取**首起点**计算；最近起点到门的三维值（BSP 复核）为 c2m1_highway 4789.0、c3m2_swamp 186.0、c5m3_cemetery 223.1，与首起点值不同，本表主列仍用 CSV 首起点口径，二者均为欧氏，都不是路径长度。

---

## B. 单门图 / 双门图区分

**单门图（全图只有 1 个 `prop_door_rotating_checkpoint`）11 张**：c1m1_hotel（entrance）、c1m4_atrium、c2m1_highway（无名）、c2m5_concert（exit）、c3m1_plankcountry（entrance）、c3m4_plantation（exit）、c4m1_milltown_a（entrance）、c4m5_milltown_escape（无名）、c5m1_waterfront（无名）、c5m1_waterfront_sndscape（无名）、c5m5_bridge（exit）。

**双门图（同图同时含 `checkpoint_entrance` 与 `checkpoint_exit` 各 1）13 张**：c1m2_streets、c1m3_mall、c2m2_fairgrounds、c2m3_coaster、c2m4_barns、c3m2_swamp、c3m3_shantytown、c4m2_sugarmill_a、c4m3_sugarmill_b、c4m4_milltown_b、c5m2_park、c5m3_cemetery、c5m4_quarter。

**关键区分（不许误用）**：双门图的"门→门"是**同一张图内入口门（checkpoint_entrance，从上一关进来的门）与出口门（checkpoint_exit，通往下一关的门）这两点之间的直线距离**，它横跨全图，例如 c1m2_streets 13665.6u（347m）、c3m2_swamp 17645.6u（448m）。**这不是相邻 checkpoint 的间距**，中间不存在第二个可玩检查点；生成器不得把它当作两段检查点之间的段长写进间距字段。单门图没有门→门列，禁止用包络对角线或起点距离顶替。

---

## C. 两张清单

### C1. 可用的官方基线图（起点 + ≥1 检查点门 + finale 三要素齐全）：**2 张**

| BSP | starts | doors | finales | 起点→门 3D u | 末门→finale 3D u | 包络 X×Y(m) |
|---|---|---|---|---|---|---|
| c2m5_concert.bsp | 1 | 1（checkpoint_exit） | 1（trigger_finale） | 106.5 | 1478.9 | 388.6 × 93.3 |
| c5m5_bridge.bsp | 1 | 1（checkpoint_exit） | 1（trigger_finale） | 487.3 | 481.9 | 613.3 × 338.8 |

这 2 张是唯一能在单图内连成"spawn → checkpoint → finale"闭环的样本。

### C2. 不可用图（22 张，按缺项分组）

**缺 finale（有起点 + 门，共 11 张，可做节点链初排，不能做闭环）**：c1m1_hotel、c2m1_highway、c2m2_fairgrounds、c2m3_coaster、c2m4_barns、c3m2_swamp、c3m3_shantytown、c4m3_sugarmill_b、c5m2_park、c5m3_cemetery、c5m4_quarter。缺 `trigger_finale`，本图不是战役终局关，无救援段锚点。

**缺起点（共 11 张，按有无 finale 分两小组）**：
- 有 finale 但无起点（3 张）：c1m4_atrium（门+finale，无 start）、c3m4_plantation（门+finale，无 start）、c4m5_milltown_escape（门+finale，无 start）——玩家由上一关过渡进入，本图未放 `info_player_start`，不能独立做起点锚定。
- 只有门、无起点无 finale（8 张）：c1m2_streets、c1m3_mall、c3m1_plankcountry、c4m1_milltown_a、c4m2_sugarmill_a、c4m4_milltown_b、c5m1_waterfront、c5m1_waterfront_sndscape——中间过渡关，仅存门，不能独立成链。

（计数交叉核对：缺 finale 11 + 缺起点 11（3 有 finale + 8 仅门）+ 齐全 2 = 24，四组互不重叠。）

---

## D. 官方桥 c5m5 结构模块与路障簇距（道具语料补一条）

来源 `D:\L4D2_Work\repo_heavy\reports\r517_bsp_prop_corpus_official.csv`：

- 结构模块模数：`models/props_highway/bridge_sec_cross.mdl`（第1163行）、`bridge_beam_top.mdl`（第1164行）、`bridge_beam_bottom.mdl`（第1165行）的 nn_median_u / cluster_gap_median_u 均为 **256.0 u ≈ 6.50 m**；`bridge_gratesupports.mdl`（第1162行）cluster_gap_median_u 同为 256.0 u（6.5 m）。
- 路障簇距：`models/props_fortifications/barricade001_128_reference.mdl`（第1232行）cluster_gap_median_u = **3487.6 u ≈ 88.59 m**（2 簇、每簇中位 4.5 件）。

**用途（一句话）**：256u≈6.5m 是桥面结构分段模数、3487.6u≈88.6m 是官方可通行路障的成簇间隔，用来判断生成图的桥面可走带分段宽度与路障簇距是否与官方同量级，而不是拿来当检查点间距。

---

## E. 5 条规则 + 1 反例 + 1 生成器字段 + 1 张图

### E1. 五条可执行规则

**规则 1｜先定节点链，再沿链布房间。**
规则：生成顺序先落 spawn → checkpoint → finale 节点链，再把房间挂到链两侧；节点间距只存欧氏初值，路径长度留待 NAV 实测，不得先用欧氏占位出 blockout。
出处：`official_route_entities.csv` 列 `start_to_cp_u` / `cp_to_finale_u`；BSP 类名 `info_player_start` / `prop_door_rotating_checkpoint` / `trigger_finale`（c2m5_concert.bsp、c5m5_bridge.bsp）。
支撑设计法：**3 路线先于房间**。

**规则 2｜样本准入三要素齐全，缺一类即拒。**
规则：一张图要进基线样本，必须同时有 ≥1 `info_player_start`、≥1 `prop_door_rotating_checkpoint`、=1 `trigger_finale`；缺任何一类标记不可用，不许借相邻关的起点 / 终局实体补位。
出处：本报告 §C1 / §C2 清单；BSP lump0 只读计数复核（24 张）。
支撑设计法：**6 闸门先于复制**。

**规则 3｜节点链必须被平面包络包住，包络是独立量。**
规则：所有节点落点必须落在本图 1–99 分位裁剪平面包络内（X/Y 米），包络只做场地边界校验，不得用欧氏距离反推、也不得用包络面积当路径长度。
出处：`official_map_extent.csv` 列 `extent_x_u` / `extent_y_u`；`r517_learn_level_scale_baseline.md` §2 聚合（X 中位 340.2 m、Y 中位 322.1 m）。
支撑设计法：**1 场地先于物件**。

**规则 4｜双门门→门直线禁当 checkpoint 间距。**
规则：双门图 `checkpoint_entrance`↔`checkpoint_exit` 的门→门三维欧氏值只登记为"同图两界门跨距"，禁止写入段长 / 间距字段当作检查点间距复制。
出处：BSP targetname `checkpoint_entrance` / `checkpoint_exit`；本报告 §B；门→门值见 §A 表（如 c1m2_streets.bsp 13665.6u）。
支撑设计法：**2 结构先于装饰**。

**规则 5｜终局节点锚定救援地标，末门→finale 只作初排参考。**
规则：`trigger_finale` 节点是救援点锚位，末门→finale 欧氏值（c2m5_concert 1478.9u、c5m5_bridge 481.9u）只做终局段初排尺度，地标围绕 finale 落，不靠堆道具补终局感。
出处：`official_route_entities.csv` 列 `cp_to_finale_u`；BSP `trigger_finale` origin（c2m5_concert.bsp 第10行、c5m5_bridge.bsp 第25行）。
支撑设计法：**5 地标先于细节**。

### E2. 一条反例（把欧氏距离当路径长度会算出什么错结论）

拿 c2m3_coaster.bsp 举例：起点（`info_player_start`）到最近的 `checkpoint_exit` 欧氏只有 **364.4 u（9.3 m）**，照欧氏会得出"出门两步就到检查点"的错误结论；而 `checkpoint_exit`↔`checkpoint_entrance` 欧氏 8856.4 u（225 m）若被当路径长度，会进一步错判"这关两检查点相距 225 m 直路"，实际玩家要沿过山车轨道盘旋爬升，步行路径远大于直线。更严重的错法发生在 c1m2_streets.bsp：双门欧氏 13665.6 u（347 m）会被误记成 checkpoint 间距塞进间距字段，生成器据此把两节点等距撒在 347 m 直线上、丢掉全图弯道，而这张图根本没有第二个可玩检查点，那两个门只是同图的入口门与出口门。

### E3. 一个生成器字段（挂八组表 route 组，不开新组名）

```
route.node_spacing
  类型: array[{from_idx:int, to_idx:int, role_from:enum, role_to:enum,
               euclid_3d_u:float, euclid_2d_u:float|null, path_len_u:float|null}]
  归口: route 组（与 route.route_nodes / route.node_role / route.segments 并列，
        对齐 r517_learn_pcg_fields.md §route 组，不开 baseline.* 新组）
  口径: euclid_3d_u 为本报告欧氏初值（禁止当路径长度）；
        path_len_u 本轮留空，待编译后 NAV 实测；两键分存，禁止互填
  参考样本: c2m5_concert spawn→checkpoint_exit 106.5u、checkpoint_exit→finale 1478.9u；
            c5m5_bridge 487.3u / 481.9u
  验收: path_len_u 未填前不得进入 blockout；euclid 与 path_len 同框分列
缺口字段（八组表无，单列）: nav.connectivity —— NAV 主连通块占比（≥95% 判据），
  本轮未解析 NAV，只能编译后实测，JSON 无键可核。
```

### E4. 一张图：起点→检查点门 三维欧氏距离分布（13 张起点+门并存图，u，条长 ≈ 500u/格）

```
c2m5_concert  [■]                                   106.5u   ★三要素齐全
c2m4_barns    [■]                                   152.3u
c5m4_quarter  [■]                                   226.4u
c2m3_coaster  [■]                                   364.4u
c3m2_swamp    [■]                                   407.1u
c5m5_bridge   [■]                                   487.3u   ★三要素齐全
c1m1_hotel    [███]                                1636.4u
c5m3_cemetery [████████]                           3948.3u
c2m1_highway  [██████████]                         4985.7u
c5m2_park     [██████████████████]                  8807.7u
c2m2_fairgrounds [████████████████████]            10177.0u
c3m3_shantytown  [█████████████████████████]      12311.9u
c4m3_sugarmill_b [██████████████████████████]     12999.5u
```

读图：横轴是**欧氏直线**（u），不是路径长度；★ 为唯一两张三要素齐全图，其起点→门都在 500u 内，而多数有起点+门的图起点到门欧氏偏大（首起点取法 + 跨场地直线），不能据此说"路长"。

---

## 闸门自检（逐条 PASS/FAIL）

| 闸门 | 要求 | 实测 | 结论 |
|---|---|---|---|
| G1 | ≥8 张图同时有起点与检查点门才算有基线 | 实测 **13 张**起点+门并存（§C 名单） | **PASS** |
| G2 | 全文写明"欧氏距离 ≠ 玩家路径长度 ≠ checkpoint 间距"，不拿欧氏冒充 checkpoint 间距 | §0 三段式声明，§B/§E2 两次纠偏 | **PASS** |
| G3 | 不解析 NAV、不编译、不启游戏 | 仅读 CSV 与 BSP lump0 文本；NAV 未触碰，path_len_u 全留空 | **PASS** |
| G4 | 所有数值带 BSP 文件名 / 实体类名 | §A 表每行带来源列（CSV 行号 + BSP 类名） | **PASS** |
| G5 | 三份 CSV 覆盖核对，缺图点名 | 三份 CSV 均 24/24；md 23 张缺 c5m1_waterfront_sndscape.bsp 已点名（§1） | **PASS** |
| G6 | 包络三列来自 CSV 列名、1–99 分位口径写明、不与 min/max 混用 | X/Y/面积取 official_map_extent.csv extent_x_u/extent_y_u；world_extent 未引用（§0/§A） | **PASS** |
| G7 | 只写这一个文件，不覆盖已有文件 | 新建 r517_learn_official_route_baseline.md，未覆盖任何文件 | **PASS** |

附加如实说明：三要素齐全样本仅 2 张（G1 的 13 张是起点+门并存口径，不等于齐全）；c5m1_waterfront_sndscape.bsp 包络数据在 CSV 中存在但尺度基线 23 张清单未收录，已在表内标注，不影响 G5 覆盖核对。

---

## 缺口 3 条

1. **路径长度全缺**：本轮未解析 NAV，`route.node_spacing.path_len_u` 全部留空；双门门→门 8856–17873u 量级与实际步行路径的差值未知，欧氏值不得占位。
2. **齐全样本仅 2 张**：三要素齐全只有 c2m5_concert、c5m5_bridge，闭环统计样本薄；13 张有起点+门无 finale 的图只能做节点链初排，不能做完整闭环对照。
3. **包络通道差与可走面积未分离**：official_map_extent.csv 与尺度基线 md §2 顶点分位复算值存在小幅采样差（未逐条对齐）；面积为 X×Y 外接矩形投影，非可走面积，官方背景山体/楼体未剔除，比值不可直接当可走比。

## 信心指数：8/10

扣分点：①路径长度全缺（NAV 未解析，G3 约束所致）；②三要素齐全样本仅 2 张，统计代表性弱；③包络 CSV 通道与 md 顶点分位复算未逐条对齐，面积为外接矩形非可走面积；④多起点图 CSV 取首起点，最近起点值仅在附注列出，未并入主表。计数与距离本身经 BSP lump0 只读复核、与 CSV 一致，方向稳。
