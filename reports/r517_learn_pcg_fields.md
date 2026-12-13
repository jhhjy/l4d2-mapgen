# R517 学习笔记 ②：程序化生成（PCG）与生成器字段

更新：2026-12-11（UTC+8）
范围：只做程序化生成学习与字段设计，不动地图。不生成 VMF、不编译、不启动游戏、不跑生成器、不写新 JSON 产物、不改任何现有文件。
服从：`reports\r517_north_star.md`（三条硬底线、四条质量轴、六条设计法、五段管线 Site→Route→Blockout→Art→Validate）。
资源：本地 `refs\r517\more\pcgbook_ch01_introduction.pdf`（完整，仅第 1 章）、`procedural_modeling_buildings_siggraph2006.pdf`（完整，读到 §5）、`parish_muller_2001_procedural_cities.pdf`（本地损坏无法解析，标「未完整」）、`example_driven_urban_roads_2016.pdf`（本地损坏无法解析，标「未完整」）；网页 https://pcgbook.com 、https://github.com/mxgmn/WaveFunctionCollapse 、https://github.com/ProbableTrain/MapGenerator ；本项目实产物 `ALL15_gen\island\all15_island_r429i_c1.json`、`_r517\gen\r517_bridge_c2.route.json / .brushes.json / .shots.json / .seed.txt`、`refs\r517\github\L4D2MapGenerator\`。

本文按方向书 §七交付四件：5 条规则（带出处）、1 个反例、1 个生成器字段、1 张图；主体是 §5 八组字段表。

---

## 1. 五条可执行规则

每条三段：规则正文 / 出处 / 支撑哪条设计法。挂不上六条设计法的候选已删（例如"用 WFC 直接拼整座桥"在资源清单 D.17 已明确不许，不成规则）。

### R1 先写"什么算合格"的评估判据，再写生成规则；合格=可完成、有出口、可走通

**规则**：任何一类世界在写生成规则之前，先把评估判据（evaluation function）落成可计算断言：生成图必须能通关、起点到终点连通、存在出口、无死锁；判据不过的产物直接丢弃，不许带病进下一段。评估对象先于生成器存在，生成器只是在满足判据的空间里取样。

**出处**：
- `pcgbook_ch01_introduction.pdf` §1.1 p2：生成内容必须是可玩的（"it must be possible to finish a generated level, ascend a generated staircase, use a generated weapon or win a generated game"），否则不算 PCG 内容。
- 同书 §1.5 p6 Reliability："a dungeon with no exit or entrance is a catastrophic failure, whereas a flower that looks a bit weird just looks a bit weird"——没有出口/入口的地牢是灾难性失败，而一朵花长得怪只是怪。
- 同书 §1.8 p12：搜索式生成中，评估函数（evaluation function）负责评估候选内容，内容表示（representation）定义搜索空间；先有这两层，才有生成。

**支撑设计法**：1 场地先于物件（合格判据先写成场地/边界层面的断言，物件还没放，标准先立住）。

**可执行判据**：每段管线开工前，该段输出必须带至少一条可计算验收断言（如 Site 段的"边界闭合"、Route 段的"spawn→finale 连通"）；断言为空即不许开生成。

### R2 分层生成固定为体量→结构→装饰，上层不过闸门下层不得生成

**规则**：体量（massing，整体体块）→结构（构件层级、连接、落地关系）→装饰（门窗、栏杆、灯具、标牌），三层顺序不可颠倒、不可跳层；体量未定形，不许生成立面细节。禁止"一个盒子糊到底"。

**出处**：
- `procedural_modeling_buildings_siggraph2006.pdf` §1 Abstract / §2：production rules 先创建粗略的体量模型（crude volumetric mass model），再收敛到结构，最后添加窗户、门、装饰等细部；§2 Production process：选活跃 shape、应用规则、标记失效、继续直到没有非终结符，推导树受控。
- 同文 §4 Simple Building Model：规则须人类可读、参数化（building_height、building_angle 等），遮挡查询避免把窗放在相邻体量交线上。

**支撑设计法**：2 结构先于装饰（结构层级与连接成立后，装饰才有依附；结构缺件，装饰越多越假，与方向书 §四.2 一致）。

**可执行判据**：Blockout 阶段输出无材质、无道具的体量；体量未过闸门，Art 段的材质分区与道具一律不许写。

### R3 分阶段递进：先定主线，再布地块/房间；房间服务路线，不是路线服务房间

**规则**：按"路→地块→房间/建筑"的顺序生成，上游输出锁定后下游才开工；路线是骨架，房间是骨架上挂的功能点，不许先铺房间再反推路线。引道可顺岸线弯出选址感，不强求直线。

**出处**：
- 资源清单 D.15 Parish & Müller 2001《Procedural Modeling of Cities》：L-system 按高速→街道→地块→建筑顺序生成（本地 PDF 损坏无法解析，仅按资源清单登记引用，未读正文，标「未完整」）。
- `https://github.com/ProbableTrain/MapGenerator` README：过程可以全自动，也可以在每个阶段逐段受控（"The process can be automated, or controlled at each stage"）——阶段间留有闸门。
- `pcgbook_ch01_introduction.pdf` §1.6.6 p9：constructive PCG 一遍成型，与 generate-and-test 循环对照；分阶段属于 constructive 路线。

**支撑设计法**：3 路线先于房间。

**可执行判据**：Route 段输出路线卡与节点后，Blockout 的 room 字段必须挂在 route.segments 上；挂不上主线的房间一律删除。

### R4 连接必须过邻接与尺寸匹配两道闸，匹配失败即拒绝，不许硬接

**规则**：两块体/两节点要连接，先满足邻接约束，再满足尺寸（门户/接口）一致；任一不满足就放弃该连接，换候选，不得平移硬凑。算法传播中出现矛盾（所有可能归零）时，本次尝试作废，不产出残图。

**出处**：
- `https://github.com/mxgmn/WaveFunctionCollapse` README Algorithm 1–5：观察—传播循环；传播中某格所有系数归零即矛盾（contradiction），"finish the work without returning anything"，不输出半成品。
- 本项目参考实现 `refs\r517\github\L4D2MapGenerator\MapTile.py` `getTranslationVector()`：两门户尺寸不相等（`numpy.array_equal` 失败）返回 None，连接拒绝；`combiner.py` `tryAddTile()`：碰撞（collide）或门户尺寸不符即返回 False，换候选；`Readme.md` 明确"Checks for different door sizes"。

**支撑设计法**：2 结构先于装饰（连接与落地关系是结构层的事，结构接口没对上，装饰无意义）。

**可执行判据**：任何连接写入前，必须同时过"邻接合法"与"接口尺寸一致"两项检查；任一失败计数为拒，生成器记录拒绝原因，不带病拼接。

### R5 种子是第一控制旋钮：同种子必须复现，异种子必须改布局本体

**规则**：`rng_seed` 是生成器的第一参数；同一 seed 加同一参数集必须逐字段复现同一张图（可回归、可比对）；换种子必须改变布局本体（路线走向、地块划分、地标位置），只改颜色、单块落点或整体偏移视为无效变体。

**出处**：
- `pcgbook_ch01_introduction.pdf` §1.6.3 p8：random seed 是获得生成空间控制的一种方式，同 seed 可再生成同一世界（Minecraft [18]）；§1.6.5 p9：deterministic PCG 给定起点与方法参数可再生同一内容，与 stochastic 对照。
- 同书 §1.5 p7 Expressivity and diversity：极端非表达例子是"生成器总输出同一张关，只随机改动中间一块石头的颜色"；而把组件完全随机拼装则得到无意义、不可玩的关卡——两端都不合格。
- 本项目实产物：`_r517\gen\r517_bridge_c1.seed.txt`=20261348、`c2.seed.txt`=20261485、`c3.seed.txt`=20261622；参考实现 `combiner.py --seed`（默认 42）。
- 方向书 §九.5 换种子盲测：同参数换种子，三关布局不同但类型身份不崩，不是三张克隆图。

**支撑设计法**：6 闸门先于复制（c1 过用户确认后，c2/c3 用不同 seed 生产变体，不是复制换色；seed 复现是闸门回归的前提）。

**可执行判据**：同 seed 两次输出逐字段 diff 为空；异 seed 两次输出的路线节点、地块、地标坐标集必须不同，否则判"复制换色"退回。

---

## 2. 反例（1 个）

**不这么做会生成出什么错**：换种子只改了地形网格 `heights` 的整体偏移或树木 `trees[]` 的落点，主线节点、桥台位置、桥面走向一字不动——三关并排读成同一张图。具体到本项目：`r517_bridge_c1/c2/c3.route.json` 的节点同为 `p1…p18 + exit`，y 恒为 266、z 恒为 40、主体间距 512，只换了 `.seed.txt` 里的数字（20261348 / 20261485 / 20261622），布局本体没有任何变化。这正是 pcgbook §1.5 说的"非表达"：看起来换了种子，实际是同一张关换了个随机数标签；玩家记住的仍是"一条等宽等高的直线传送带"，不是"过了一座桥"。

**教训**：seed 不产生布局差异，等于没有生成器；表达力约束必须落在路线/地块/地标字段上，不能只落在点缀物上。

---

## 3. 生成器字段（1 个）

字段：`rng_seed`（全局随机种子）

| 属性 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `rng_seed` | int（32 位无符号） | 0 – 2147483647（参考 combiner.py 默认 42；本项目现用 8 位日期式整数） | 无（全局第一参数，Site 段启动前读取） | ①同 seed + 同参数集两次输出逐字段 diff 为空（确定性复现，pcgbook §1.6.5）；②异 seed 输出的 route 节点、region 地块、landmark 坐标集必须不同（pcgbook §1.5 表达力）；③seed 值必须写入产物旁的 `.seed.txt`（对齐现状），供回归比对；④禁止 seed 只影响 trees/neon 等点缀而不动布局本体。

说明：现有 island 布局 JSON 内没有 seed 键，bridge 的 seed 存于独立 `.seed.txt`，两套存储不一致（见 §6 缺口#2），本字段先按全局参数定义，落盘位置待用户裁定。

---

## 4. 图：五段管线 → 字段归属对应图

```
┌─────────────┐ 输入：bounds/terrain/seed
│ Site 场地     │ 产出：场地剖面 + 平面图 + 边界闭合判据
└──────┬──────┘ 归属字段组：site.*（含 terrain、region、shot_cameras）
       │                shoreline.*（水面/岸线/滩涂）
       ▼
┌─────────────┐ 输入：场地剖面
│ Route 路线    │ 产出：路线卡 + NAV 预期连通 + 战斗房清单
└──────┬──────┘ 归属字段组：route.*（route_nodes/spawn/exit/node_role/segments）
       ▼
┌─────────────┐ 输入：路线卡
│ Blockout 体量 │ 产出：无材质无道具 blockout + 5 机位截图
└──────┬──────┘ 归属字段组：abutment.*（桥台/翼墙/支座）
       │                approach.*（引道/纵坡/路肩）
       │                room.*（战斗房/掩体/退路/死胡同长度）
       ▼
┌─────────────┐ 输入：blockout
│ Art 美术      │ 产出：材质板 + 明度块 + 光影对照 + 地标剪影
└──────┬──────┘ 归属字段组：landmark.*（主/次地标/视线/变体）
       │                material_zone.*（分区/明度/材质板）
       ▼
┌─────────────┐ 输入：以上全部
│ Validate 验收 │ 产出：验收 JSON + 截图 + 失败诊断；不过回退
└─────────────┘ 归属字段组：（暂无 JSON schema，见 §6 缺口#1）

数据依赖链（箭头表示"谁读谁"，不是生成先后；生成先后以五段管线为准）：
site.bounds → site.terrain.heights → shoreline.shore_ring
route.route_nodes 在 site.bounds 内落点
approach.ramp_kink 读 shore_ring 顺弯；approach_start → abutment.seat_z 对齐 route 首节点与桥面 z
room.* 挂在 route.segments 两侧
landmark.* / material_zone.* 围绕 route 与 shoreline 分区
```

读法：Site 管场地与岸线，Route 管路线，Blockout 管桥台/引道/房间，Art 管地标/材质分区，Validate 目前是空的——这是缺口，不是省略。

---

## 5. 八组字段表（本文主体）

说明：字段名 snake_case；"对齐键"指本项目真实产物里已有的同名/同义键；标「新增，暂无对应键」的是现有 JSON 里没有、需生成器新增的字段。区间为提案值，需实机复测（见 §6）。单位除注明外均为 Source units（u），1m ≈ 39.37u（对齐 `unitsPerMeter`=39.3700787）。

### 5.1 site 场地（Site 段，7 字段）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `bounds` | object{x0,y0,x1,y1:float} | 边长 8192–16384u（现 island ≈9109u） | 无（Site 输入） | 对齐 island JSON `bounds`；x1>x0、y1>y0；矩形闭合无悬空边；面积在 BSP/NAV 预算内 |
| `units_per_meter` | float | 固定 39.3700787 | 无 | 对齐 `unitsPerMeter`；米制字段换算回 u 无残差 |
| `scale` | float | 0.5–2.0，现=1 | `bounds` | 对齐 island JSON `scale`；=1 时与现状一致 |
| `terrain` | object{nx,ny:int,cellX,cellY:float,minElev,maxElev:float,heights:float[][]} | nx/ny 32–64（现 43）；heights 行列 = nx×ny | `bounds` | 对齐 island JSON `terrain`；minElev ≤ 所有高度 ≤ maxElev；无 NaN；cellX×nx ≈ bounds 宽 |
| `top_z` | float | = max(heights) | `terrain` | 对齐 island JSON `topZ`；不得手填与 heights 不符的值 |
| `region` | array[[x0,y0,x1,y1]…] | 每块 ≥512u 见方；数量 4–20 | `bounds` | 对齐 island JSON `region`；每个 rect 落在 bounds 内；块间用途不冲突 |
| `shot_cameras` | array[{id,pos[x,y,z],ang,pitch/yaw/roll:str,fov:int}] | 固定 5 机位；fov 80–100（现 80/90/95/100/100） | Blockout 输出 | 对齐 `r517_bridge_c2.shots.json`（id=c1…c5）；5 机位齐全；ang 为 "pitch yaw roll" 字符串；与 §六 Blockout"5 机位截图"对应 |

### 5.2 shoreline 岸线（Site 段，5 字段）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `water_level_z` | float | minElev 与岸坡顶之间 | `terrain.heights` | 新增，暂无对应键；常水位高度使水面闭合，不高于岸坡脚 |
| `shore_ring` | array[[x,y]…] | 顶点 ≥8，闭合多边形 | `terrain.heights` 等高线 | 新增，暂无对应键；与 water_level_z 等高线重合；首尾相接无断口 |
| `bank_slope_deg` | float | 8°–30° | `shore_ring` | 新增，暂无对应键；岸坡带 NAV 可行走，坡度不可通行即判失败 |
| `foreshore_width` | int | 128–512u | `shore_ring` | 新增，暂无对应键；滩涂/潮间带沿 ring 连续，无缺口 |
| `far_bank_dir` | array[dx,dy] | 单位方向向量 | `shore_ring` | 新增，暂无对应键；远岸轮廓指向 bounds 对侧，非空 |

### 5.3 abutment 桥台（Blockout 段，5 字段）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `abut_pos` | array[x,y,z] | 落于岸坡顶 | `route.route_nodes[0]`、`approach` 末端 | 新增，暂无对应键（现 c2 无桥台，brushes.json 无桥台键）；底面贴岸坡顶，顶面=桥面 z（现 40） |
| `abut_width` | int | 384–640u | 桥面宽 532u | 新增，暂无对应键；≥桥面宽，两侧各留 16–64u 翼墙余量 |
| `wing_wall_len` | int | 128–320u | `abut_pos` | 新增，暂无对应键；翼墙左右成对，端部接护坡，不悬空 |
| `abut_foundation_z` | int | 低于常水位 ≥64u | `water_level_z`、`abut_pos` | 新增，暂无对应键；基础底埋入坡体，无悬浮 |
| `seat_z` | float | 与梁底高差 ≤8u | `abut_pos` | 新增，暂无对应键；支座面水平，与 approach 顺接 |

### 5.4 approach 引道（Blockout 段，5 字段）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `approach_start` | array[x,y,z] | 岸上地面点 | `shoreline` 岸坡顶、`route_nodes[0]` | 新增，暂无对应键；从岸上地面连续升至桥面 z=40，无台阶跳变 |
| `approach_length` | int | 1024–3072u | `approach_start`→`abut_pos` | 新增，暂无对应键；长度与坡度自洽，总长在预算内 |
| `approach_slope` | float（无量纲 rise/run） | 待测，0.04–0.09 待定（桥址图纸 H4 闸门 ≤0.09；本笔记原提案 ≤0.04，两边不一致） | `approach_length` | 新增，暂无对应键；未实机复测前不写死；实测后取图纸（≤0.09）与提案（≤0.04）的交集或由用户裁定；图纸另要求坡长 393.70–866.14u、水边 hold 平地 ≥125.98u |
| `shoulder_width` | int | 64–128u | 桥面宽 | 新增，暂无对应键；两侧路肩连续，护栏起点闭合 |
| `ramp_kink` | array[[x,y]…] | 弯道控制点 ≥1 | `shoreline.shore_ring` | 新增，暂无对应键；顺岸线平行偏移弯出，不穿水，不强求直线 |

### 5.5 route 路线（Route 段，6 字段）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `route_nodes` | array[{idx:int,name:str,pos[x,y,z]}] | 相邻间距 384–768u（现主体 512）；z 恒定（现 40） | `site.bounds` | 对齐 `r517_bridge_c2.route.json`（idx/name/pos）；spawn→exit 连通；节点不重叠 |
| `spawn` | array[x,y] | = route_nodes 首节点平面 | `route_nodes[0]` | 对齐 island JSON `spawn`；与首节点 pos 平面一致 |
| `node_spacing` | int | 384–768u，主体 512u | `route_nodes` | 由节点实算，非手填；相邻间距方差 ≤10%，首末段允许偏差（现 p1→p2=576） |
| `node_role` | enum{spawn/checkpoint/pinch/finale/exit} | 每章 1 spawn、≥1 checkpoint、1 finale、1 exit | `route_nodes` | 新增，暂无对应键（现 route.json 只有 pN/exit，无角色）；每个节点角色非空，缺任一角色即失败 |
| `segments` | array[{kind,width_units,length_units,intensity,gates,exit_count}]（六项） | kind 固定 open/funnel_in/single_file/crescendo/finale；gates[{type:hard\|soft\|hidden,dir:forward\|backward,at_node:int}]；exit_count:int | `route_nodes` | 新增，暂无对应键；五段齐全且顺序固定；分工：节点角色（spawn/checkpoint/pinch/finale/exit）只在 `route.node_role` 定义，闸门属性（hard/soft/hidden、forward/backward、落点节点 at_node）只在本段 `gates` 定义，两处不重复；`exit_count` 验收：crescendo ≥2，否则判无退路；与关卡设计笔记 `r517_learn_level_design.md` 的 `route.segments` 六项对齐 |
| `exit` | array[x,y,z] | 末节点 | `route_nodes` | 对齐 route.json 末节点 `name="exit"`；与 finale 连通可达，无 soft-lock |

### 5.6 room 房间（Blockout 段，5 字段）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `room_rect` | array[x0,y0,x1,y1] | 房间 ≥256u 见方 | `route.segments` | 新增，暂无对应键；外接矩形落在段落两侧，不压主线 |
| `room_role` | enum{combat/foothold/supply} | 每 crescendo 段 ≥1 combat | `route_nodes` | 新增，暂无对应键；每个大场 ≥1 foothold，每个战斗房有退路 |
| `cover_count` | int | 4–12 | `room_rect` | 新增，暂无对应键；每战斗房掩体 ≥4，两侧可退 |
| `room_exit_count` | int | 2–4 | `room_rect` | 新增，暂无对应键；每房 ≥2 出口，无封闭死房 |
| `dead_end_max_len` | int | ≤768u | room 连通图 | 对齐 L4D2MapGenerator `Readme.md` 未竟项"limit dead-end lengths (Dijkstra?)"；最长死胡同 ≤768u；NAV 主连通块 ≥95%（方向书硬底线 2） |

### 5.7 landmark 地标（Art 段，5 字段）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `landmark_main_pos` | array[x,y,z] | bounds 内 | `site.bounds` | 新增，暂无对应键；从 spawn、路线中段、finale 三点均可认出剪影（方向书 §四.5） |
| `landmark_secondary_pos` | array[x,y,z] | 与主地标距离 ≥2048u | `landmark_main_pos` | 新增，暂无对应键；次地标方位不同于主地标 |
| `landmark_height` | int | 512–2048u | `landmark_main_pos` | 新增，暂无对应键；高出周围地形/建筑 ≥192u，剪影独立不与背景融合 |
| `sightline_spawn` | bool | true | `spawn`、`landmark_main_pos` | 新增，暂无对应键；出生点附近主地标可见 |
| `landmark_variant_id` | int | c1/c2/c3 互不相同 | `rng_seed` | 新增，暂无对应键；三关主地标变体不得重复（方向书 §四.6 换地标） |

### 5.8 material_zone 材质分区（Art 段，6 字段）

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `zone_rect` | array[x0,y0,x1,y1,mat:str] | 分区不重叠 | `site.region` | 对齐 `brushes.json` 的 `mat` 列（concrete/metal/tools 系列）；可走/不可走分区分开 |
| `zone_kind` | enum{walkable/blocked/water/road} | 四类齐全 | `shoreline`、`route` | 新增，暂无对应键；water 区与 water_level_z 闭合带一致 |
| `mat_palette` | array[str] | 每章主材质 ≤6 组（现状 6 个） | 无 | 对齐 brushes.json 材质清单与 island `neonMaterials`；去色后可分 4 级明度 |
| `lightness_level` | int | 1–4（四级明度块） | `zone_rect` | 新增，暂无对应键；灰度盲测下主路线可读（方向书 §四.4 明度先于颜色） |
| `neon_materials` | array[str] | 仅挂在指定 zone | `material_zone` | 对齐 island JSON `neonMaterials`（coord2map/neon_*）；不出现在 walkable 外的空区 |
| `soundscape_count` | int | 0–8 | `zone_rect` | 对齐 island JSON `soundscapes`（现=0）；声景数与分区匹配，无空挂键 |

---

## 5.9 缺口字段（八组表未覆盖，单列，禁止另起组名）

> 规则：八组表（site/shoreline/abutment/approach/route/room/landmark/material_zone）之外只许登记在这里，**不许**新开 `art.*`、`building.*`、`bridge.*`、`corpus.*` 等组名。每项仍按五列写。

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
> 指针：`sky.sun_pitch_deg`、`sky.sun_color`、`weather` 三条已迁至 §5.11 atmosphere（裁定1），原文证据见 §5.11，此处不删档、仅留位。

| `world_type` | enum{island, wheat, maze, metro, highrise, bridge} | 六类 | 全局 | 沿用第二批登记，未展开；字段仍缺 |
| `skybox.*`（`sun_angles`、3D skybox 缩放 1/32） | — | — | — | 沿用第一批登记，未展开；3D skybox 在 L4D 建 1/32（其他 Source 游戏 1/16） |
| `nav.connectivity` | float（主连通块占比） | ≥0.95 | `room`、`route` | 沿用登记，未展开；只能编译后 NAV 实测，JSON 无键可核 |
| `site.extent_m` | `{x_min,x_max,y_min,y_max}`（m） | **仅作背景包络参考，不再当硬闸门**：x ∈ [224, 670]、y ∈ [119, 520]（1–99 分位） | `world_type`、`site.walkable_m2` | **S14 已证伪其设计含义**：外接盒中位 119,631 m²，但官方可走投影中位只有 18,091 m²；本机包络中位 31,940 m²，可走投影中位 25,114 m²。外接盒只能用于“有没有出界”，不能判“场地够不够大”。 |
| `site.walkable_m2` | float（m²） | 官方 Q1–Q3 **11,180–23,904**，中位 **18,091**；本机 15 图 **24,080–48,579**，中位 **25,114**（含 3 张旧 maze；剔除后 12 张中位 **36,947**） | `world_type`、`route.diameter_m` | 编译后 NAV 最大连通块 + 8u 栅格二维并集；<11,000 或 >24,000 先告警，>35,000 直接拒；**没有 NAV 就标 unmeasured，不许拿包络面积代替** |
| `site.nonwalkable_ratio` | float（0–1） | 官方中位 **63.3%**（Q1 52.2%–Q3 71.3%）；本机中位 **8.5%**（Q1 7.9%–Q3 10.0%） | `site.walkable_m2` | NAV 外接盒内 `1 − 可走投影/盒面积`；**健康 50%–70%**，<30% 判“纸板地/一整块平地”，>80% 判“墙海/只剩走廊” |
| `route.diameter_m` | float（m） | 官方 Q1–Q3 **301–543**，中位 **426**；本机 **295–400**，中位 **344** | `route.segments` | 编译后 NAV 两趟 Dijkstra 近似最长可走路径；**300–550 m**；<250 m 判“走两步到头”，>650 m 判“拉练” |
| `route.area_per_m` | float（m²/m） | 官方 Q1–Q3 **31.6–52.3**，中位 **43.0**；本机 **70.0–130.2**，中位 **77.7** | `site.walkable_m2`、`route.diameter_m` | `site.walkable_m2 / route.diameter_m`；**32–55 健康**，>65 判“开阔无结构”，<25 判“走廊化” |
| `vehicle.spacing_by_terrain` | array[{terrain, nn_median_m}] | 桥面 6.1 / 窄街 7.1 / 镇街 17.87 / 公路 22.02 / 郊野土路 33.26 / 场院 70.36（m，实体块口径；簇内件数中位六档全 1.0） | `material_zone.zone_kind`、`route.segments` | 沿用 G-VEH-LUMP；**只报静态 lump 的数字一律无效**（c2m1 静态口径 98 件/6.95m 会误判成密集停车带，实体口径 8 件/22.02m）；不得给单一全局 `vehicle_spacing`；平面 NN 与沿路序位分存 |
| `room.room_clear_height` | float（u） | **119–255u**（室内实测 P10–P90，即 3.02–6.48m）；池化 P50=159u；验收下限 ≥72u（站高） | `room.room_type`、上层楼板/天花 | 沿用 S11 实测（8 图 2080 点、355 打空）：面积加权撒点 +Z 射线；**有顶 ≠ 可通行**——c2m1 门架下 P50=31u 低于蹲高 36u，必须竖向单独验收 |
| `shoreline.boardwalk` | object{module_pitch, rail_height, deck_width, pile_diameter, pile_spacing, pontoon_spacing} | module_pitch=**256u**（原点实测重复步长，非 bbox）；rail_height **61–65u**；deck_width **152–155u**；pile_diameter **18u**；pile_spacing [193,304]u（低置信）；pontoon_spacing [72,83]u | `shoreline.shore_ring`、`shoreline.water_level_z` | 沿用 S13 实测（c3m1_plankcountry，19 种构件 174 件）：**模型名里的 256 ≠ 包围盒长边**（rail_256_break hull 266.36u），生成器只许用 256u 当模数；**板宽/板缝不可得，禁止编造** |

### 5.10 光照第二层：可视距离与雾（S15 新增，6 字段）

> 数据：`D:\L4D2_Work\_r517\official_light_ratio.csv`（官方 24 行）、`local_light_ratio.csv`（本机 15 行）；口径见 `reports\r517_learn_lighting_atmosphere.md` §2。**未出 vrad 图，只到参数层。**

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
> 指针：`atmosphere.farz_m`、`atmosphere.fog_start_m`、`atmosphere.fog_end_m`、`atmosphere.fog_controller_count`、`atmosphere.fog_color`、`light.key_fill_ratio` 六条已迁至 §5.11 atmosphere（裁定1），原文证据见 §5.11，此处不删档、仅留位。

**同时登记一条更正**：S10 原型里"C5 同章三关必须完全同值"的约束过强。S15 实测官方 c1 4 种 / c2 1 种 / c3 3 种 / c4 2 种 / c5 2 种 `_light`，只有 c2 全章同值。生成器改为"同章同 `weather` 档"，不再强制同色值。

### 5.11 atmosphere 光照与大气（S15 迁入 + 裁定 1 组位）

> 本组由裁定1 新设为第九组；以下 9 条原分别登记于 §5.9（3 条）与 §5.10（6 条），现整体迁入本组，原文证据未删；§5.9/§5.10 原处仅留指针。字段名不变，仅换父节点。

| 字段名 | 类型 | 区间 | 依赖 | 验收判据 |
|---|---|---|---|---|
| `weather` | enum{clear, overcast, rain, night} | 一章一档 | `sky.*` | 新增子表（`weather.*` 档位表）；雨/阴档才允许冷色太阳与 −30 俯角 |
| `sky.sun_pitch_deg` | float（度，负值向下） | **晴/阴：[−20, −10]，中位 −15；硬下限 −30（比 −30 更陡即拒）**；雨/阴/夜允许下探到 −30 | `weather`（Weather 档） | ①出图前校验；②**同章不强制同值**——S15 实测官方 c1 5 图 4 种、c2 5 图 1 种、c3 4 图 3 种、c4 5 图 2 种、c5 6 图 2 种，只有 c2 是全章同值，原"逐图不同即拒"作废；改为"同章内 `weather` 档一致，跨档必须在章里有明确变化理由（入夜/暴雨）"；③来源：官方 23 图 21/23 落在 −10~−20、中位 −15、最陡 −30（`reports\r517_learn_lighting_baseline.md` §2，数据 `_r517\official_lighting.csv`；章级复核见 `reports\r517_learn_lighting_atmosphere.md` §3） |
| `sky.sun_color` | `[R,G,B,intensity]` | 晴/黄昏：**R>G>B 且 R−B ≥ 60**（官方样本 236 199 149→R−B=87、220 170 114→106、209 154 109→100）；intensity 0–1000 未归一 | `weather`、`sky.sun_pitch_deg` | ①**R ≤ B 时必须有 `weather ∈ {rain, overcast, night}`**，否则拒；②官方冷太阳仅 c4m3/c4m4/c4m5 三张暴雨章（200 225 230），非默认值；③同章三关同值 |
| `atmosphere.farz_m` | float（m） | 官方 50.8–132.1，中位 **76.2**；本机 121.9–381.0，中位 **228.6** | `weather`、`atmosphere.fog_end_m` | `fog_end/farz ∈ [0.5, 1.0]`；farz ≤140 m；本机 12/12 超限 |
| `atmosphere.fog_start_m` | float（m） | 官方中位 **0.0**（上限 7.6）；本机中位 **20.6** | `atmosphere.farz_m` | ≤8 m；>8 m 判"雾没贴到镜头，远景不吃色" |
| `atmosphere.fog_end_m` | float（m） | 官方 38.1–121.9，中位 **63.5**；本机 96.5–355.6，中位 **203.2** | `atmosphere.farz_m`、`route.diameter_m` | 雾覆盖比 `fog_end/route.diameter_m` ∈ **[0.08, 0.30]**；>0.30 判"远景没有收口"（本机中位 0.52，12/12 全部超标） |
| `atmosphere.fog_controller_count` | int | 官方 1–9，中位 **2**（c1m1 达 9 只）；本机 0–1 | `room.room_type`、`material_zone.zone_kind` | ≥2；室外主控 + 室内/火场/烟区各一只，命名带 `master`/`interior`；0 只直接拒（本机 maze 三关） |
| `atmosphere.fog_color` | `[R,G,B]` | 夜明度 ≤45（官方 22–42）、日/黄昏 70–150（官方 77–146）、室内 ≤15；本机中位 **171.5** | `weather`、`sky.sun_color` | 按 `weather` 档判；禁止三关同色跨档（本机 island 三关同 `180 190 200`，c3 是夜） |
| `light.key_fill_ratio` | float | day 9.48–78.46（中位 **22.95**）、dusk 4.71–39.23、night **0.19–1.24**；本机总中位 9.07、day 中位 **11.51** | `weather`、`sky.sun_color` | 按档判定：day <12 判"没有明暗面"（本机 9/9）；夜 ≤1.3 才算官方口径，day ≥20 为达标 |

---

## 6. 与方向书冲突 / 缺口

1. **缺口（方向书自陈）**：五段管线里 Validate 段的字段还没有 JSON schema。方向书 §十二 扣分点已写"五段管线的字段还没全部落成 JSON schema"；本笔记八组表也没有 Validate 组，验收 JSON 结构、失败诊断字段、回退点记录均未定义。
2. **缺口（种子存储不一致）**：`rng_seed` 在 island 布局 JSON 内无键，在 bridge 侧存于独立 `.seed.txt`；两套产物种子存储位置不统一，落盘到 JSON 内还是旁置 txt 需用户裁定，生成器目前无法对齐。
3. **缺口（理论未读全）**：`parish_muller_2001_procedural_cities.pdf`、`example_driven_urban_roads_2016.pdf` 本地损坏无法解析，R3 的"路→地块→建筑"顺序只有资源清单登记，无本地原文支撑；pcgbook 仅第 1 章完整，"生成-表示-评估"三层的完整定义在 ch2/ch9/ch12，本地未完整；CGA 论文仅读到 §5，§6–§9 未读。
4. **缺口（角色与连通统计无键）**：`route.json` 无 checkpoint/finale/pinch 节点角色字段；room 无 NAV 连通统计键，"主连通块 ≥95%"目前只能靠编译后 NAV 实测，JSON 里无字段可核。
5. **缺口（提案值未复测）**：abut_width 384–640、landmark_height 512–2048 等区间是按工程常识与现产物量级推的提案值，不是文献值，必须实机/Hammer 复测后写死。
6. **冲突/待测（引道坡度口径不一致，不许写死）**：桥址图纸 `r517_bridge_site_section.md` H4 闸门要求引坡 rise/run ≤0.09、坡长 393.70–866.14u、水边 hold 平地 ≥125.98u（§44/§65/§104）；本笔记原提案 approach_slope ≤0.04（4%）、approach_length 1024–3072u，两边不一致。现按「待测，0.04–0.09 待定」处理：未实机复测前不写死，实测后取图纸与提案的交集或由用户裁定；坡长与 hold 平地口径一并随此复测。
7. **需同时满足的两条断言**：方向书 §九.5 要求异种子三关布局不同，pcgbook §1.6.5 要求同种子可复现；生成器必须同时维护"同 seed 同图"与"异 seed 异布局"两条断言，缺一即退回，二者不冲突但都要写进验收。
8. **待裁定项汇总**：本笔记 Site 管岸线、Blockout 管桥台/引道、Art 管地标/材质的归属与方向书 §六五段管线输出一致，无硬性冲突；待裁定项为 #2 种子存储位置 与 #6 引道坡度/坡长口径。
9. **缺口（光照参数，G-LIGHT FAIL）**：新增 §5.9 登记 `sky.sun_pitch_deg`、`sky.sun_color`、`weather`。依据 `reports\r517_learn_lighting_baseline.md`：官方 23 图俯角 21/23 在 −10~−20（中位 −15、最陡 −30），本机 15 图只有 3/15 在区间内、7/15 陡于 −30（−38~−50）；官方太阳 20/23 暖色（R>B），冷色仅暴雨章 3 张，本机 5/15 是蓝太阳。**注意这是参数层结论，不是画面层结论**：本轮未编译、未出 vrad 图，不许写成“改完就好看了”。

---

## 7. 信心指数

**7/10。**

可信部分：R1/R5 的 pcgbook 出处是逐页读到的（§1.1 p2、§1.5 p6–p7、§1.6.3 p8、§1.6.5 p9、§1.8 p12）；R2 的分层顺序是 CGA 论文 §1/§2/§4 原文；R4 的 WFC 矛盾弃产与 MapTile 尺寸拒绝是 README 与代码逐行读到的；所有对齐键（bounds/terrain/topZ/region/spawn/neonMaterials/soundscapes、route.json 的 idx/name/pos、brushes.json 的 mat、shots.json 的 id/pos/ang/fov、.seed.txt 数值）均来自本项目实产物核对。

扣分点：①R3 的城市生成顺序本地 PDF 损坏，无原文支撑；②八组表的区间多为提案值，未实机复测；③pcgbook 仅 ch01、CGA 仅 §1–§5，"生成-表示-评估"三层完整定义未读到；④Validate 段 schema 空白，本文未补；⑤island JSON 无 seed 键的问题只能标注，不能替用户决定存储位置。
