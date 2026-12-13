# R517 学习笔记 ①：关卡设计与节奏

更新：2026-12-11（UTC+8）
范围：只做关卡设计与节奏学习，不动地图。本文不生成 VMF、不编译、不启游戏、不改 18 图视觉。
服从：`reports\r517_north_star.md`（三条硬底线、四条质量轴、六条设计法、五段管线）。
资源：`refs\r517\gdc2014_pacing.pdf`、`refs\r517\more\gdc2014_pacing_cn.pdf`、`refs\r517\ldb\`（14 篇 process 文档）、Valve 官方 3 页（URL 见 §5，本机抓取被站点反爬拦截，标「未核实」）。

本文按方向书第七节交付四件：5 条规则（带出处）、1 个反例、1 个生成器字段、1 张图（六类路线卡 + 一张桥类平面图）。

---

## 1. 五条可执行规则

每条三段：规则 / 出处 / 支撑哪条设计法。挂不上六条设计法的候选已被删（例如"用声景引导玩家"只有 LDB 的 15% 档位、落不成字段，本轮删掉）。

### R1 每章先出一条 0–8 的强度曲线，再谈房间

**规则**：每一章（c1/c2/c3）在布房间之前必须出一条强度曲线（纵轴 0–8，横轴按章节百分比），并同时满足三条：
1. 开场第一段 Explore 强度 ≤2；
2. 任一 Combat 段不超过全章时长 35%，相邻两个高强度段（≥5）之间必须插一个 ≤3 的降级段；
3. 终局峰值不超过全章峰值，收尾给 ≤2 的收束段（不追"最后一战最猛"）。

**出处**：
- `refs\r517\gdc2014_pacing.pdf` p4：Pacing = activity + intensity + duration 三要素；p8 与 p58–p60：White Forest Inn 的同一份数据分别画成时间条（Explore/Combat/Puzzle/Choreo）、强度柱、强度折线，纵轴 0–8、横轴 0–12 分钟；p51："If a combat section is too long it can become stagnant and boring."；p57：把一段关卡拆成元素放在"占关卡构成百分比或占停留时间百分比"的时间轴上。
- `refs\r517\ldb\process_preproduction_pacing.md` §Pacing advice（Start slow and quiet / Alternate highs and lows / Avoid maximum intensity final bosses）。
- `gdc2014_pacing.pdf` p48–p49：White Forest Inn 这一段的存在理由是"给玩家一个从驾驶中喘息的 break"，且"缩短车程会削弱对危险旅程的期待"——章节里每个低强度段都要有功能，不是凑时长。

**支撑设计法**：3 路线先于房间。

**可执行判据**：曲线必须由 `route.segments[].intensity` 直接算出，不是手画；任一不满足则退回改段落，不进 Blockout。

### R2 段落宽度由场地剖面给，不由房间数量给

**规则**：五段（Open → Funnel-In → Single-File → Crescendo → Finale）的通行宽度在路线卡上按节点给出，不许用"这里房间多所以宽"解释。本项目提案值（非文献值）：Open ≥1024、Funnel-In 从 768 收到 384、Single-File 96–192、Crescendo ≥1024 且出口 ≥2、Finale ≥768 而入口 ≤192。**若场地剖面在某节点给不出下限宽度（例如岸坡可用带 <96），该段不允许存在，必须改线或改剖面。**

**出处**：
- `refs\r517\ldb\process_layout_flow_circulation.md` §Lanes：多数地图只用 1–3 条主线；宽大通道读成主干/公共，窄通道读成次级——宽度本身就是信息。
- `refs\r517\ldb\process_layout_criticalpath.md` §How to plan a critical path：先画布局，再标出发点和出口，再编号 beats，最后才画箭头；顺序颠倒就会出现"路线服务房间"。
- 宽度提案值的量纲依据：Source 玩家碰撞宽 32u（四人生存者并排约 128u）；512u 节点间距取自本项目 `_r517\gen\r517_bridge_c2.route.json` 的实际值，不另造一套刻度。

**支撑设计法**：1 场地先于物件。

**可执行判据**：路线卡上每段宽度必须能追溯到 `site.section[].usable_width`；追溯不到即判不通过。

### R3 每个 pinch 必须是一种 gate，且先见锁后见钥

**规则**：3 个 pinch 不得写成"这里收窄一下"，必须建模成 `process_layout_typology_gates.md` 的三种之一：hard gate（必须打完/等完）、soft gate（可提前走但要冒险）、hidden exit（要探索才找到出口）；并标方向：forward gate 或 backward gate（单向）。同一章内 hard gate ≤1、soft gate ≤2、backward gate ≤1，且 **backward gate 只能落在主线上、且 30 米内必须有一条回绕路径**（否则触碰方向书硬底线 2 的"掉下去回不来"）。锁必须先于钥出现，拿到钥时要被提醒回哪把锁。

**出处**：`refs\r517\ldb\process_layout_typology_gates.md` §Gate types（Strictness：hard/soft/hidden exit；Direction：forward / backward gate = one-way）与 §Lock and key gates 三条实践（Show the lock before the key；Remind the player about the lock when they get the key；多钥时锁的视觉要提示钥数）。

**支撑设计法**：3 路线先于房间。

**可执行判据**：路线卡 pinch 行必须填 `type / dir / at_node` 三格；任一格为空即退回。

### R4 可读性预算按固定优先级花：硬屏障 → 地面构图 → 光照/颜色 → 构图视线

**规则**：路线可读性不许平均撒。按 LDB 的"确定性百分比"排序投入：①静态硬屏障 98%（墙、栏、栅，闭合边界）；②地面构图 55%（木板、轨、划痕这类"地面上的功能痕迹"）；③光照/颜色 40%（L4D 正是用打光位置暗示路径）；④构图/视线 35%（远塔、窗框）。低于 ② 不许进美术轮；每段 Single-File 至少要有一条地面构图提示（地面材质变化/栏杆/轨道），不能只靠光照。

**出处**：`refs\r517\ldb\process_blockout_wayfinding.md` §Wayfinding aids，Coarse（35–60%）表：lighting/color 40%（该行举例直接写 "path implied by light placement (Left 4 Dead)"）、composition/sightlines 35%、ground composition 55%；Direct（95–98%）表：static hard barriers 98%、static deep wide barriers 95%。同页"three guidelines for scene composition"：玩家不会抬头除非有东西吸引、玩家朝移动方向看、玩家看对比（颜色/形状/光照/运动）。

**支撑设计法**：4 明度先于颜色。

**可执行判据**：单列段截图做灰度盲测时，若主路线读不出，先查"地面构图有没有"，再查光照，不许直接加灯。

### R5 一张路线卡只对 c1 负责，c2/c3 必须过"变形表"

**规则**：路线卡第一次只允许落到 c1，过用户确认后才进 c2/c3。c2/c3 不是平移或换色，必须各换三样里的至少两样：①1 个 pinch 的位置与类型（如 hard→soft）；②Crescendo 的场型（环形改一字形，或反之）；③Finale 的入口方向（正入改侧入）。同一类的 c1/c2/c3 不许共用同一组 `route.segments`。

**出处**：`reports\r517_north_star.md` §四.6（闸门先于复制：c2/c3 必须换地标、换节奏、换天气，不许复制换色）；`gdc2014_pacing.pdf` p47：规划一张新图时 Valve 最先回答的问题是"这张图相对前一张、后一张处在什么位置"。

**支撑设计法**：6 闸门先于复制。

**可执行判据**：c2/c3 的 `route.segments` 与 c1 做逐字段 diff，`kind` 序列可同，但必须至少有 2 个段落在 width/length/gates 上不同；否则判"复制换色"。

---

## 2. 反例（1 个）

**bridge c2 现状**：`_r517\gen\r517_bridge_c2.route.json` 里 18 个节点 + exit，间距恰好 512、y 恒定 266、z 恒定 40，没有任何段落名、宽度、pinch 或强度信息。

**不这么做会读成什么错**：玩家读到的不是"桥"，是一条**等宽等高的直线传送带**——没有入口（缺桥台、翼墙、引道，等于从空中起板），没有收口（缺跨中断口/施工段），没有终局（对岸不存在，只有一根 exit 节点）。走完记住的是"走了很久"，不是"过了一座桥"。强度曲线是一条直线（全程同一档），于是 R1 的三条全部违反：没有 ≤2 的开场、没有降级段、终局不是收束而是"断在一半"。这正是 `reports\r517_learning_resources_batch3.md` §一 用代码定位到的四层缺失（`shell()` 只有一块 GORGE 灰地 + 四面天空墙）。

**教训**：直线上加道具不会变成桥，只会变成"堆满道具的直线"。必须先补段落，再补构件。

---

## 3. 生成器字段（1 个）

字段：`route.segments`（数组，固定 5 项，有序）

| 属性 | 类型 | 区间 | 依赖 | 验收 |
|---|---|---|---|---|
| `kind` | enum | open / funnel_in / single_file / crescendo / finale | 无 | 五项齐全且顺序固定，缺项即生成失败 |
| `width_units` | int | 96–2048（分档见 R2 提案值） | `site.section[].usable_width` ≥ 该值 | 与场地剖面冲突即失败，不许"先宽后补岸" |
| `length_units` | int | 512–4096，且为 512 的整数倍 | 对齐 route 节点间距（现有 512） | 节点数与长度一致；总长 9k–13k units（与现状 9216u 同量级，防超预算） |
| `intensity` | int | 0–8 | `kind` 默认档（open 2 / funnel 3 / single 3 / crescendo 6 / finale 6） | 曲线须满足 R1 三条，否则退回 |
| `gates` | array ≤3 | `{type: hard\|soft\|hidden, dir: forward\|backward, at_node: int}` | `pinch` 位置必须落在 `single_file` 或 `funnel_in` 内 | hard ≤1、soft ≤2、backward ≤1 且 30m 内有回绕 |
| `exit_count` | int | 1–4 | `kind`=`crescendo` 时必须 ≥2 | 少于 2 判"无退路"，违反质量轴"可玩" |

说明：现有产物里没有这个键（`route.json` 只有 `idx/name/pos`），标注为**新增字段**，需在生成器里与 `route` 节点数组并列写出，供 Blockout 段消费。

---

## 4. 图：六类路线卡骨架

### 4.1 通用模板

```
[Open]──────>[Funnel-In]──>[Single-File]──>[Crescendo]──>[Finale]
 宽≥1024      768→384        96–192        ≥1024,2出口     ≥768,入口≤192
   │             │               │              │              │
 pinch①        pinch②          pinch③        退路×2         出口/终局
（全章 3 个 pinch；节点按 512u 一节；强度沿箭头 2→3→3→6→6）
```

### 4.2 六张卡（长/宽单位 = Source units；节点数 = 长度/512）

**maze｜被遗弃的欧式庄园迷宫（地标：中央玻璃温室）**

| 段 | 长度/宽度 | 掩体与退路 | pinch |
|---|---|---|---|
| Open 庄园前庭 | 3072 / 1024 | 中轴对称，两列修剪树；左右砂石岔道可退 | — |
| Funnel-In 铁艺门房 | 1024→384 / 768→384 | 门柱 4 处作掩体；门房两侧可绕 | ① 铁艺门（hard，宽 96，第 6 节点） |
| Single-File 绿篱巷道 | 2048 / 128 | 绿篱高 192，一次只见一个转弯；无退路（单向） | ② 十字绿篱（soft，宽 128，第 10 节点） |
| Crescendo 温室前庭 | 1536 / 1536 | 环形花坛掩体，三面可退 | — |
| Finale 温室内部 | 1024 / 1024 | 入口 160，后门通花园（隐藏出口） | ③ 温室门（hidden exit，第 15 节点） |

**island｜风暴后的火山渔岛（地标：悬崖灯塔）**

| 段 | 长度/宽度 | 掩体与退路 | pinch |
|---|---|---|---|
| Open 黑沙滩+码头 | 3584 / 2048 | 锈船、集装箱；潮间带可退 | — |
| Funnel-In 渔村巷道 | 1536→256 / 768→256 | 白墙渔屋门洞；两条后巷 | ① 塌断墙（hard，宽 96，第 8 节点） |
| Single-File 崖边栈道 | 2560 / 128 | 右侧落差 192，栏杆；断口绕行 | ② 栈道断口（backward，宽 128，第 13 节点，30m 内有潮间带回绕） |
| Crescendo 灯塔前平台 | 1536 / 1536 | 可绕后，礁石掩体 | — |
| Finale 灯塔顶层 | 1024 / 768 | 入口 160 铁门，螺旋梯上行 | ③ 灯塔铁门（soft，第 17 节点） |

**wheat｜雷雨压境前的平原农场（地标：红色谷仓+混凝土筒仓）**

| 段 | 长度/宽度 | 掩体与退路 | pinch |
|---|---|---|---|
| Open 田埂土路 | 4096 / 1536 | 麦浪遮视线（可视 ≤512）；平行田埂可退 | — |
| Funnel-In 排水沟涵洞 | 1024→384 / 768→384 | 沟壁作掩体；涵洞低顶 128 | ① 涵洞（hard，宽 96，第 7 节点） |
| Single-File 防风林土道 | 2048 / 128 | 树干列，视线被切成一节一节 | ② 防风林缺口（soft，宽 128，第 11 节点） |
| Crescendo 谷仓前院 | 1536 / 1280 | 四向开口，农机作掩体 | — |
| Finale 谷仓内部/筒仓底 | 1024 / 768 | 入口 160；筒仓检修梯为支路 | ③ 谷仓大门（hard，第 15 节点） |

**highrise｜封顶前的超高层工地（地标：核心筒+塔吊）**

| 段 | 长度/宽度 | 掩体与退路 | pinch |
|---|---|---|---|
| Open 工地大门/材料场 | 3072 / 1536 | 材料堆、集装箱；围挡缺口可退 | — |
| Funnel-In 施工电梯围挡 | 1024→256 / 512→256 | 围挡板、脚手架 | ① 电梯门（hard，宽 96，第 6 节点） |
| Single-File 核心筒楼梯 | 1536 / 128（垂直 384，3 层） | 楼梯间单向，平台可停 | ② 防火门（backward，宽 128，第 10 节点，邻近楼层可回绕） |
| Crescendo 未浇筑层 | 1536 / 1280 | 无护栏楼板边缘＝危险区，柱网掩体 | — |
| Finale 塔吊平台 | 1024 / 768 | 入口 160；塔吊爬梯为支路 | ③ 脚手架过道（soft，第 15 节点） |

**metro｜停运多年的 Art Deco 地铁站（地标：站厅钟塔）**

| 段 | 长度/宽度 | 掩体与退路 | pinch |
|---|---|---|---|
| Open 站前广场 | 3072 / 1536 | 报亭、雨棚；两侧商场入口可退 | — |
| Funnel-In 闸机+下行楼梯 | 1024→192 / 512→192 | 闸机列、售票亭 | ① 闸机（hard，宽 96，第 6 节点） |
| Single-File 站台 | 2560 / 192 | 列车侧为 edge，柱列间距 384 | ② 站台端头楼梯（soft，宽 128，第 12 节点） |
| Crescendo 站厅 | 1536 / 1280 | 环形，黄铜扶手作掩体，两侧可退 | — |
| Finale 钟塔下设备间 | 1024 / 768 | 入口 160 铁栅；轨道尽头为支路 | ③ 钟塔铁栅（hidden exit，第 16 节点） |

**bridge｜峡谷上的系杆拱公路桥（地标：拱肋+桥塔）**

| 段 | 长度/宽度 | 掩体与退路 | pinch |
|---|---|---|---|
| Open 引道/桥头路基 | 3072 / 1536 | 护坡、路肩护栏；引道侧支路可退 | — |
| Funnel-In 桥头门架+翼墙 | 1024→384 / 768→384 | 翼墙、收费亭；翼墙外护坡可绕 | ① 桥头门架（hard，宽 96，第 6 节点） |
| Single-File 主跨桥面 | 4096 / 128 有效通行带 | 护栏外即坠落；检修道为旁路 | ② 跨中断口（backward，宽 128，第 13 节点，下游便桥 30m 回绕） |
| Crescendo 跨中断口/施工段 | 1536 / 1024 | 双向绕行，脚手架掩体 | — |
| Finale 对岸桥台/隧道口 | 1024 / 768 | 入口 160；桥台侧梯为支路 | ③ 隧道口（soft，第 17 节点） |

### 4.3 桥类平面（示意，非比例）

```
岸坡            桥台  翼墙      主跨（单列）        断口       对岸桥台
  \             [##]  /|       |  |  |  |  |        x         [##]
   \___引道 1536___[门架96]___宽128___[断口128]___1024___[隧道160]
        \________________ 检修道（旁路，宽 96）________________/
        ← Open →      ← Funnel-In →   ← Single-File →  ← Crescendo →  ← Finale →
```

说明：这张图就是路线卡落到场地剖面上的样子——宽度沿 x 轴收放，pinch 落在门架/断口/隧道口三处，检修道提供"每个 choke 有绕行"。

---

## 5. 与方向书冲突 / 缺口

1. **冲突（需用户裁定）**：方向书 §二 硬底线 2 禁止"掉下去回不来"的非设计 One-Way，但 LDB `gates.md` 明确把 backward gate（单向入口）列为正规闸门，且 L4D 惯用单向跌落做 pinch。本笔记的处置是"backward gate ≤1 且 30m 内必须有回绕"，等于给硬底线加了一个例外条款。**这条例外要不要写进方向书，需要用户拍板，不能在生成器里默认放开。**
2. **缺口**：五段式（Open/Funnel-In/Single-File/Crescendo/Finale）的权威定义没核实到。Valve 三页（Nav Flow / Outdoor Levels / Design Theory）在本机被站点反爬（Anubis 工作量证明）拦截，抓不到正文；目前只能以方向书 §三 的表述为准。**出处等级：方向书 > 讲义 > 未核实原文。**
3. **缺口**：GDC 讲义全部是单人（HL2/Ep2/L4D 单人段落）的强度编排，没有 4 人 coop 下的"倒地—救援—重开"节奏，也没有 Director 的随机峰值如何叠加。**"可玩"轴里"每个战斗房有退路"目前只有空间依据，没有 coop 节奏依据。**
4. **缺口**：路线卡长度是提案值，未在实机标定。方向书 §九 走通盲测要求 5 分钟走完一章，但 9k–13k units 对应多少分钟要等实机计时，现在不能写死。
5. **缺口**：`route.segments` 是新增字段，现有 `route.json` 只有 `idx/name/pos`。缺"从 segments 反推节点坐标"的生成算法（建议另立一条，不在本笔记臆造）。

---

## 6. 信心指数

**7/10。**

可信部分：R1/R5 的出处是逐页读到的（p4、p8、p47–p51、p57–p60）；R4 的 98%/55%/40%/35% 是 LDB 表格里的原数；R3 的三种 gate 与三条 lock-and-key 实践是原文；反例的坐标来自本项目 `route.json` 实值。

扣分点：①五段式的原始定义未核实（Valve 页被拦）；②宽度提案值（1024/96–192 等）是按玩家 32u 与节点 512u 推的**提案**，不是文献值，必须实机复测；③coop 节奏（倒地/救援）没有任何出处。
