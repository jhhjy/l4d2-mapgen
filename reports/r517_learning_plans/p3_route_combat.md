# P3 学习计划：路线节奏与战斗空间

更新：2026-12-11 17:35（UTC+8）
上游：`reports\r517_north_star.md`、`reports\r517_learning_plan_portfolio.md`
定位：把“一条直路铺到底”改成有开合、有收窄、有高潮、有退路的路线。本计划只出路线卡和战斗房清单，不改图、不编译。

## 一、目标

六类图各有一张能落地的路线卡：**5 个节点、3 个 pinch、2 条退路、1 个 Crescendo、1 个 Finale**；每个节点写宽度、掩体密度、视线长度、高差、触发里程。一句话验收：**把路线卡给一个没看过图的人，他能照着摆出大场、收窄、单列、爆发、收口，而不是一条直路。**

## 二、当前缺口

- 现有路线多是“出生点 → 终点”，没有 pinch、没有退路、没有战斗房尺寸。
- 桥面一条直线铺到底；迷宫所有通道同宽；highrise 每层同一平面；metro 站台没有分支；wheat 田里没有收窄节点。
- 玩家没有“先看到地标 → 被收窄 → 进入高潮 → 收口”的节奏；NAV 只保证连通，不保证可打。

## 三、资源

- `D:\L4D2_Work\refs\r517\more\gdc2014_pacing_cn.pdf`：2,924,711 字节；英文版 `gdc2014_pacing.pdf`：2,759,547 字节。
  读 Section Three: Pacing，把 Open → Funnel-In → Single-File → Crescendo → Finale 压成路线卡。
- LDB `process_layout_flow.md`：路宽、分支、主路径。
- LDB `process_layout_flow_circulation.md`： circulation、loop、dead end。
- LDB `process_layout_criticalpath.md`：critical path、可选路径、回退。
- Valve Nav Flow：https://developer.valvesoftware.com/wiki/L4D_Level_Design/Nav_Flow
- Valve L4D Design Theory：https://developer.valvesoftware.com/wiki/Left_4_Dead_Design_Theory
- Valve L4D2 Level Creation：https://developer.valvesoftware.com/wiki/Left_4_Dead_2_Level_Creation

## 四、路线卡模板

每个节点写六项：

1. **节点类型**：Open / Funnel-In / Single-File / Crescendo / Finale / Safe Room。
2. **宽度**：最窄/最宽，u；单列通道建议 96–160u，大场 512–1024u。
3. **掩体密度**：每 100 平方单位几个可守掩体；不要写“适量”。
4. **视线长度**：从入口到出口的最长直视距离，u；超过 2000u 要有遮挡。
5. **高差**：上升/下降，u；台阶/坡道/桥面坡度。
6. **触发里程**：从上一 checkpoint 起算的玩家路径长度，u。

每个 pinch 写：收窄到多少 u、持续多长、有没有绕行、有没有高差、有没有“回头看”的视野。
每条退路写：通向哪里、是否回到主路、是否会被特感堵死、是否有补给。

## 五、四个批次

### 批次 1：词表与模板（2 小时）

读 GDC Pacing、LDB flow/circulation。
做：一张路线卡模板；五个节点各 1 个判据；三个 pinch 类型（门洞、断桥、车阵、坍塌楼板、田埂缺口）。
验收：模板里没有“紧张”“刺激”“开阔”这种形容词；每项都能填数。

### 批次 2：六张路线卡（3 小时）

做：maze / island / wheat / highrise / metro / bridge 各一张；每张 5 节点、3 pinch、2 退路、1 Crescendo、1 Finale。
验收：每个 pinch 有绕行或退路，不是死胡同；每个大场有 foothold 和至少 2 个进入方向；路线能一句话说清“先看到什么、在哪收窄、在哪爆发”。

### 批次 3：战斗房清单（2 小时）

做：五类战斗房各 1 个尺寸区间：
- 大场：宽 ≥768u，至少 3 个进入方向，1 个高地/柜台 foothold；
- 中房：384–768u，2 个进入方向，2–4 个掩体；
- 近战小房：192–384u，1 个入口 + 1 个窗口，1 个 closet；
- 单列通道：96–160u，长度 ≤1200u，至少 1 个侧洞；
- 死亡 closet：64–96u，1 个门，1 个窗口，不能是唯一路径。
验收：每类有尺寸、掩体、视线、退路；没有“一个盒子四面墙”。

### 批次 4：NAV 与节奏曲线（2 小时）

读 Valve Nav Flow、L4D Design Theory。
做：一张节奏曲线（开阔→收窄→单列→爆发→收口）；一张 NAV 检查表：PLAYER_START/CHECKPOINT/FINALE、主连通、断口绕行、soft-lock 判据。
验收：NAV 主连通 ≥95%；每个 checkpoint 可达；没有“必须跳下去但上不来”的单向路。

## 六、必须交的四件

1. **5 条规则**：每条带 GDC 页码/章节或 LDB/Valve URL；
2. **1 个反例**：不这么做会读成什么（例：桥面一条直线 → 读成“跑道”，不是桥）；
3. **1 个生成器字段**：挂 `r517_learn_pcg_fields.md` 八组表——`route.route_nodes`（长度即节点数）、`route.node_role`、`route.segments`（kind/width/length/intensity）、`route.exit`、`room.room_rect`、`room.room_role`、`room.cover_count`、`room.room_exit_count`、`room.dead_end_max_len`；`nav.connectivity` 八组表没有，单列缺口字段。
4. **1 张图**：路线卡/节奏曲线/战斗房剖面。

## 七、闸门

- **G1 节点**：每张路线卡 5 节点齐；节点类型不重复堆叠。
- **G2 pinch**：每张 3 个 pinch；每个有绕行或退路；单列长度 ≤1200u。
- **G3 战斗**：每个大场有 foothold、2 个进入方向；小房有 closet；没有唯一路径的死亡房。
- **G4 字段**：路线卡能落成字段；没有“适量/自然/紧张”。
- **G5 NAV**：主连通 ≥95%；checkpoint/finale 可达；无 soft-lock。
- **G6 用户**：六张路线卡过用户确认，才允许画 blockout。

## 八、字段表（挂现有八组表，不另起命名）

- `route.route_nodes`：array[{idx,name,pos}]，长度固定 5；节点数由长度派生，不另设 `node_count`；
- `route.node_role`：enum（spawn/checkpoint/pinch/finale/exit）；每章 1 spawn、≥1 checkpoint、1 finale、1 exit，pinch 固定 3 个；
- `route.segments`：array[{kind,width,length,intensity}]；kind 固定 open/funnel_in/single_file/crescendo/finale；width 96–1024u；intensity 0–1；
- `route.exit`：末节点，与 finale 连通；
- `room.room_rect`：array[x0,y0,x1,y1]，≥256u 见方，不压主线；
- `room.room_role`：enum（combat/foothold/supply）；每个 crescendo 段 ≥1 combat；
- `room.cover_count`：int，4–12；每战斗房 ≥4；
- `room.room_exit_count`：int，2–4；每房 ≥2 出口；
- `room.dead_end_max_len`：int，≤768u；最长死胡同；
- **缺口字段**：`nav.connectivity`（百分比 ≥95），八组表没有 JSON 键，只能编译后 NAV 实测。

字段不合格就不进生成器；宁可删规则，不写“自然一点”。

## 九、不做什么

- 不把“一条直路 + 几个掩体”当路线；
- 不用“透视线”当引导，改用空间层级、硬边界、地面材质、地标；
- 不在桥上排满护栏/车阵当 pinch；
- 不先编译再补路线；
- 不动 18 图、不生成/编译 bridge VMF。

## 十、交付路径

- 主笔记：`reports\r517_learn_route_combat.md`
- 模板：`reports\r517_route_card_template.md`
- 六张路线卡：`reports\r517_route_cards_6.md`
- 战斗房：`reports\r517_combat_rooms.md`
- 节奏曲线：`reports\r517_pacing_curve.md`
- 反例：`reports\r517_route_counterexamples.md`

## 十一、信心指数

8/10。

可信部分：缺口来自现有路线卡和桥/迷宫/highrise/metro 的实际布局；GDC Pacing 与 LDB flow/circulation 的章节用途与 `r517_learning_resources_batch3.md` 对齐；闸门里的 5 节点/3 pinch/2 退路/NAV≥95% 都是可核判据。

扣分点：具体宽度/掩体密度还要按 L4D2 玩家尺度在 Hammer 复测；六张路线卡未画，不能提前说“过关”；部分战斗房尺寸是提案，需实机验证。
