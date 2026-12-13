# R517 P3 路线口径裁定与 pinch 修复（r517_learn_route_resolution）

更新：2026-12-11（UTC+8）
范围：只做 P3「路线口径裁定与 pinch 修复」一条线。只读：不改 VMF、不编译、不启游戏、不改 `r517_learn_route_combat.md`（S3 笔记③）与 `r517_learn_level_design.md`（笔记①）原文件，全部裁定只写在本文件。
服从：`reports\r517_north_star.md`（三条硬底线、四条质量轴、六条设计法、五段管线）。
依据文件：
- `reports\r517_learn_route_combat.md`（S3 笔记③，§7 四处冲突、§8 缺口、六卡 pinch 行）
- `reports\r517_learn_level_design.md`（笔记①，§4.2 六张路线卡、R2 宽度规则、§3 字段表）
- `reports\r517_learning_plans\p3_route_combat.md`（模板与 G1–G6 闸门）
- `refs\r517\gdc2014_pacing.pdf`（p4 三要素、p51 长战斗段、p59/p60 强度纵轴 0–8）
- `refs\r517\ldb\process_layout_flow.md`、`process_layout_flow_circulation.md`、`process_layout_criticalpath.md`
- `reports\r517_learn_pcg_fields.md`（笔记② §5.5 八组表 route/room 字段）

量纲：Source units（u），1m ≈ 39.3700787u；玩家碰撞宽 32u，四人生存者并排约 128u；30m ≈ 1181u（backward gate 回绕尺度）。

---

## 1. 裁定表（六行：四冲突 + 两 pinch；五列）

| 条目 | 两边原值 | 最终结论 | 理由 | 出处 |
|---|---|---|---|---|
| 冲突1 Single-File 长度 | 笔记① §4.2：2048 / 2560 / 4096u（maze 2048、island 2560、wheat 2048、highrise 1536、metro 2560、bridge 4096）；P3 闸门 G2 与批次3：单列 ≤1200u | **最终值：single_file 段长 ≤1200u（硬上限，建议带 960–1184u）**。笔记①骨架长值作废；物理长跨（bridge 主跨 4096u=104.0m）允许保留，但必须在 pinch/断口处切成多个 ≤1200u 子段，不许单列直通 | ①1200u=30.48m，与 backward gate 的 30m/1181u 回绕尺度同档，超过 30m 无侧洞的单列即「不可脱身长走廊」；②GDC 明示长战斗段会停滞枯燥；③笔记①的 2048/2560/4096 是按 512u 节点间距数节（4/5/8 节）推的骨架值，未经实机，4096 是桥的物理跨长不是战斗段长；④S3 §1 六卡已按 ≤1200 重排（1152/1120/1088/1152/1184/1184），与本裁定一致 | P3 §七 G2「单列长度 ≤1200u」、§五批次3「单列通道长 ≤1200u」；GDC p51「If a combat section is too long it can become stagnant and boring.」；LDB `process_layout_criticalpath.md` Deathloop 引语「dead ends and long corridors from which you cannot extricate yourself are prohibited」；量纲换算 1m≈39.3700787u（S3 §通用口径，对齐笔记② §5.1 units_per_meter） |
| 冲突2 Single-File 宽度 | 笔记① R2/§4.2：96–192u（metro 站台按 192u）；P3 批次3 与 S3：96–160u | **最终值：single_file 宽 96–160u**。笔记①的 192u 作废；metro 站台 192u 须把通行带压到 ≤160u，超出部分划为墙侧等候区，不计入单列段 | ①下限 96u=2.44m：单人碰撞 32u，96u 给三身位横向避让余量，是单人可通行下限；②上限 160u=4.06m：超过即 ≈5 人并排，按 LDB 宽度读感会被读成 primary 大通道/小房，不再是「单列」；192u=4.88m 来自站台实际宽度，站台是平台不是单列；③单列不追求四人并排（128u=3.25m），故上限不取 192 | P3 §五批次3「单列通道 96–160u」；LDB `process_layout_flow_circulation.md` §Lanes 与 §Diegetic circulation as wayfinding（wider bigger passages feel primary/public，narrower feel secondary，宽度本身是信息）；玩家尺度：碰撞 32u、四人并排 128u（S3 §通用口径） |
| 冲突3 大场进入方向 | G3 闸门文字：≥2 进入方向；批次3 战斗房清单：≥3 进入方向 | **最终值（合并分档写法，两者同时满足）：任何房间 ≥2 进入方向（全房下限，禁止唯一入口死房）；crescendo 大场 ≥3 进入方向（专项档）**。≥3 自动满足 ≥2，两条文字不再打架 | G3 的「≥2」是全部房间的底线，批次3 的「≥3」是大场专项要求；按房型分档后，大场落 ≥3、中/小房落 ≥2，两条断言同时成立，无需二选一 | P3 §七 G3「每个大场有 foothold、2 个进入方向」；P3 §五批次3「大场至少 3 个进入方向 + 1 个 foothold」；S3 §2 B 表大场行（≥3 进入方向、14–16 掩体、≥2 退路）；方向书质量轴「可玩：每个战斗房有退路」 |
| 冲突4 `route.segments.intensity` 量程 | P3 §八字段表：0–1；笔记① §3 与 S3 §3.1 曲线纵轴、GDC p59/p60：0–8 | **最终值：落库与曲线计算一律用 0–8 整数；生成器内部归一化按公式派生，不另存 0–1 字段。公式：n = I / 8（I∈{0,…,8}，n∈[0,1]）；反算 I = round(8·n)** | ①GDC p59/p60 White Forest Inn 强度折线纵轴即 0–8，R1 全部阈值（开场 ≤2、降级 ≤3、峰值 6、收尾 ≤2）都按 0–8 写死，存 0–1 会使阈值失配、全部重映射；②0–1 只是归一化比例，供生成器加权/约束，按公式派生即可，不必落库；③P3 §八的 0–1 改为「内部派生归一化量」，与本裁定冲突处以本裁定为准 | GDC p59/p60（强度折线纵轴 0–8；图页文本层仅标题，读数沿用上轮 S3 §4.1 登记）；S3 §3.1 节奏曲线（纵轴 0–8）；笔记① §3 intensity 0–8；P3 §八（原 0–1，改派生） |
| pinch-A highrise P3 脚手架过道 | 原方案：塔吊附墙检修轨，宽 56u（1.42m）、长 320u、检修轨 +64，绕到平台另一侧 | **修法（换位）：弃用附墙检修轨，复用 P2 已核准的相邻层预留洞口体系，邻层安全通道净宽 112u、绕行总长 448u、高差 −128/+128，两端接 N4 与 N5**（几何见 §3.1） | 56u < 单人通行下限 96u；附墙轨是贴塔钢梁窄带，无完整板面、无护栏，NAV 无有效 area，bot 不可走，+64 爬升也无踏步依据。换成已浇筑邻层板 + 施工楼梯的可走体系 | LDB `process_layout_criticalpath.md`（不可脱身的通道禁止）；Valve Nav Flow 页（flow 断则 survivor bots 无法计算到终点路径）；方向书硬底线 2（无「掉下去回不来」）；S3 §1.4 P2 防火门绕行（相邻层预留洞口宽 96u，已核准） |
| pinch-B metro P2 站台端头楼梯 | 原方案：轨道侧检修步道，宽 64u（1.63m）、长 512u、步道 −32，绕端头接回站厅侧 | **修法（换位）：弃用轨道侧步道，改走背轨道侧（站房墙侧）墙龛廊道，净宽 96u、长 320u、平层 0 高差，两端接 N3 主路**（几何见 §3.2） | 64u < 96u；轨道区在 NAV 上通常被 track clip 封死、无板不可走，下到轨道侧属不可走区，bot 无法寻路。换成站房结构墙侧板上的可走廊道，绝不越屏蔽门/轨道 clip 线 | LDB `process_layout_criticalpath.md`（不可脱身长走廊禁止）；Valve Nav Flow 页（断流症状：bots 不寻路）；方向书硬底线 2；S3 §1.5 N4 进入方向（东换乘通道、西设备廊，站房侧可走） |

---

## 2. `route.segments` 最终字段口径（只保留这一个版本）

说明：本口径只留 **kind / width / length / intensity 四项**，挂笔记② §5.5 已有 `route.segments` 数组对象，不新开 `pacing.*`、`route_card.*` 组名。笔记① §3 表中的 `gates`、`exit_count` 两键不进 `route.segments`：gate 属性随 `route.node_role` 的 pinch 条目登记，大场进入方向数与退路由 `room.room_exit_count` 与大场验收承担；`gates`/`exit_count` 是否保留为独立键**待用户确认**。与 `r517_learn_level_design.md` §3/§4.2、P3 §八冲突处（长度、宽度、intensity 量程、进入方向）**以本裁定为准**。

| 字段名 | 类型 | 区间 | 依赖 | 验收 |
|---|---|---|---|---|
| `route.segments[].kind` | enum | open / funnel_in / single_file / crescendo / finale | 无 | 五项齐全且顺序固定，缺项即生成失败 |
| `route.segments[].width` | int（u），按 kind 分档 | open 1024–2048；funnel_in 192–768（由 768 收窄至 256–384）；single_file **96–160（裁定2）**；crescendo 1024–1536；finale 入口 160、主体 768–1024 | `site.section[].usable_width` ≥ 该段最窄值 | 与场地剖面可用宽度冲突即失败，不许「先宽后补岸」；single_file 超出 160u 判「读成小房」退回 |
| `route.segments[].length` | int（u），按 kind 分档 | open 1024–4096；funnel_in 1024–2048；single_file **≤1200（裁定1，建议 960–1184）**；crescendo ≈1536；finale ≈1024 | 对齐 route 节点间距；长跨须在 pinch/断口处切段 | single_file >1200u 判失败；物理长跨（桥）切段后每个子段仍 ≤1200u |
| `route.segments[].intensity` | int，**0–8（裁定4）**；内部派生 n=I/8 | 0–8；默认档 open 2 / funnel_in 3 / single_file 3 / crescendo 6 / finale 6 | `kind` 默认档；曲线须满足 R1 三条（开场 ≤2、高强度段间插 ≤3、收尾 ≤2） | 曲线由本字段直接算出；存 0–1 或越出 0–8 判失败；归一化量 n=I/8 仅派生不落库 |

缺口字段（八组表无 JSON 键，单列）：`nav.connectivity`（主连通块占比 ≥95%），只能编译后 NAV 实测，JSON 阶段无法核。

---

## 3. 两处 pinch 修复（原方案 / 问题 / 修法几何 / 验证判据）

### 3.1 highrise P3 脚手架过道（原落点 N5 塔吊平台入口）

- **原方案**：塔吊附墙检修轨，宽 56u、长 320u、检修轨 +64，绕到平台另一侧。
- **问题**：56u=1.42m，低于单人通行下限 96u；附墙检修轨为贴塔吊钢梁的窄带，无完整板面、无护栏，NAV 上无有效 area，bot 不可走；+64 爬升无踏步依据，属「设计上说得通、实际走不通」。
- **修法（换位，弃用附墙轨，复用 P2 邻层洞口体系）**：
  - 出口 A：N5 塔吊平台西端 → 退入 N4 未浇筑层西缘的相邻层预留洞口（沿用 S3 §1.4 P2 防火门绕行洞口，宽 96u）；
  - 邻层安全通道：净宽 **112u（2.84m）**，向西 192u，邻层 −128；
  - 施工楼梯折返：上行 +128u（踏步 ≤16u/级），长 256u；
  - 接入 B：N5 塔吊平台西侧接台（主路节点）；
  - 绕行总长 **448u（11.38m）**，高差 −128/+128；与主线脚手架过道平行净距 **≥128u**。
- **验证判据**：
  1. 走道净宽 112u ≥ 96u（下限）；
  2. 全段落在已浇筑邻层板 + 施工楼梯上，NAV 生成独立 area，两端分别接 N4、N5 主路 area，`nav_trouble_report orphan` 不列该道；
  3. 不跨无护栏楼板边缘危险区，不上塔吊附墙窄轨；
  4. detour.length = 448u ≤ 1181u；
  5. N5 → N4 反向可走，非单向。

### 3.2 metro P2 站台端头楼梯（原落点 N3 站台北端）

- **原方案**：轨道侧检修步道，宽 64u、长 512u、步道 −32，绕端头接回站厅侧。
- **问题**：64u=1.63m，低于 96u 下限；轨道区在 NAV 上通常被 track clip 封死、无板不可走，下到轨道侧属不可走区，bot 无法寻路，属走不通。
- **修法（换位，弃用轨道侧步道，改走背轨道侧墙龛廊道）**：
  - 出口 A：P2 收窄口南侧、站台柱列背后贴站房结构墙的墙龛通道（宽 **96u**）；
  - 沿墙侧平行向北 **320u（8.13m）** 绕过端头，平层（高差 0，不下到轨道）；
  - 接入 B：站台北段主路通行带；
  - 与主线站台通行带净距 **≥96u**，全程在站房结构墙侧板上，不越屏蔽门/轨道 clip 线。
- **验证判据**：
  1. 走道净宽 96u ≥ 96u（贴下限，Blockout 实测不得小于 96u）；
  2. 廊道落在站房墙侧板上，NAV 独立 area，两端接 N3 主路 area，不与轨道区共享 area，orphan 不列；
  3. 不进入轨道侧（不越屏蔽门/clip 线）；
  4. detour.length = 320u ≤ 1181u；
  5. 双向可走。

---

## 4. 五条可执行规则（规则 / 出处 / 支撑设计法）

**R1 单列段长 ≤1200u、宽 96–160u；长跨（桥/长廊）在 pinch 或断口处切段，每段 ≤1200u，不许单列直通**
规则：single_file 段长度硬上限 1200u、宽度 96–160u；物理长跨不许等于战斗段长，必须在 pinch/断口切成多个 ≤1200u 子段；宽度可追溯到 `site.section[].usable_width`，追溯不到即删段改线。
出处：P3 §七 G2、§五批次3；GDC p51（长战斗段停滞枯燥）；LDB `process_layout_criticalpath.md` Deathloop 引语（不可脱身长走廊禁止）；量纲 1m≈39.3700787u。
支撑设计法：1 场地先于物件（宽度/长度先由场地剖面给定，不许房间多了就加宽）。
可执行判据：任一段 width 追溯不到场地剖面、或 single_file length>1200u，退回改线，不进 Blockout。

**R2 每个 pinch 的 detour 净宽 ≥96u、落在可走板面、两端接主路、≤1181u；禁止窄轨/轨道侧等 NAV 不可走带**
规则：3 个 pinch 每个配 1 条 detour，写清出口、宽度、长度、高差、接回节点；detour 净宽 ≥96u（修正 S3 旧表 64–128u 的下限漏洞），必须落在已浇筑板/楼梯/墙侧板等 NAV 可走面上，禁止附墙窄轨、轨道侧步道；backward gate 的 detour ≤1181u 且双向可走。
出处：LDB `process_layout_criticalpath.md`（dead ends and long corridors from which you cannot extricate yourself are prohibited）；Valve Nav Flow 页（flow 断则 bots 不寻路）；方向书硬底线 2；本文件 §3.1/§3.2。
支撑设计法：2 结构先于装饰（绕行通道与主路的连接是结构层，先于掩体与道具成立）。
可执行判据：detour 缺方位/宽度/长度/高差/接回点任一项，或宽度 <96u，或落在轨道/窄轨等不可走面，判生成失败。

**R3 进入方向分档：任何房间 ≥2，crescendo 大场 ≥3；大场配 1 个 foothold，禁止唯一入口死房**
规则：全部房间 ≥2 进入方向（下限）；crescendo 大场 ≥3 进入方向 + 1 个高 32–64u 的 foothold；少于档位数判「无退路」。
出处：P3 §七 G3、§五批次3；S3 §2 B 表大场行；方向书质量轴「可玩」。
支撑设计法：3 路线先于房间（入口数与退路是路线骨架要求，房间服务路线）。
可执行判据：crescendo 段 `room.room_exit_count` <3、普通房 <2，或缺 foothold，判失败。

**R4 intensity 落库 0–8，内部归一化 n=I/8；曲线阈值按 0–8 判，不存 0–1 字段**
规则：`route.segments[].intensity` 用 0–8 整数存储与算曲线；需加权时派生 n=I/8、反算 I=round(8n)；开场 ≤2、两 ≥5 段间插 ≤3、终局峰值不超全章、收尾 ≤2。
出处：GDC p59/p60（强度纵轴 0–8）；S3 §3.1；P3 §八（0–1 改派生）。
支撑设计法：6 闸门先于复制（强度曲线是进 Blockout、复制 c2/c3 前的验收闸门）。
可执行判据：intensity 越出 0–8 或以 0–1 落库，曲线不满足 R1 三条，退回改段。

**R5 长跨切段后主地标仍须在 Open 段 spawn 直视，切段不得把地标藏进段内**
规则：bridge 等长跨按 R1 切段后，主地标（拱肋/桥塔）仍须在 Open 段内从 spawn 无遮挡直视读到剪影，切段只分战斗段、不遮地标。
出处：GDC p42（Vista = an area of visual interest; players stop and check it out）、p33（HL2 五节奏元素含 Vista）；S3 §4.1 R4。
支撑设计法：5 地标先于细节。
可执行判据：从 spawn 到 `landmark_main_pos` 的直视在 Open 段内无墙/高坡遮挡，被切段结构挡住即重排。

---

## 5. 反例（1 个）

**不裁定会怎样（长度两套并存）**：笔记①的 2048/2560/4096u 与 P3 的 ≤1200u 同时留在路线卡里 → 生成器按 ≤1200u 切片，笔记①的大段（bridge 主跨 4096u=104m）被腰斩成 3–4 段无名短道，桥面读成断断续续的短跑道，失去「一跨过江」的连续感；反过来若按 4096u 直通，则触发 GDC p51 长战斗段停滞枯燥，也撞 LDB「不可脱身长走廊」禁令，bot 在 104m 单列里无侧洞可退。两套长度并存的本质是把「物理跨长」和「战斗段长」混成一个数，必须分开：物理跨可长，战斗段 ≤1200。

---

## 6. 生成器字段（1 个，挂 route 组，不另起组名）

| 字段名 | 类型 | 区间 | 依赖 | 验收 |
|---|---|---|---|---|
| `route.segments[].detour` | object{width:int, length:int, elevation_delta:int, rejoin:int} | width **96–128u**（修正旧表 64–128 的下限漏洞）；length ≤1181u；elevation_delta −192–+192u；rejoin=主路节点 idx | 所属 segment kind=single_file/funnel_in，或落在 finale 入口；pinch 落点在本段内 | 每个 pinch 对应 1 条 detour；净宽 ≥96u；两端接主路可走板面；backward gate 的 detour.length ≤1181u；双向可走；缺 detour 或宽度 <96u 判生成失败 |

说明：该子键挂在笔记② §5.5 已有 `route.segments` 数组对象内；本裁定把 S3 §4.3 旧表的 width 下限 64u 修正为 96u，与 §3 两处修复一致。

---

## 7. 图：冲突 → 结论 对照图（ASCII）

```
冲突1 长度   笔记① 2048/2560/4096u ──┐
             P3 ≤1200u ──────────────┤→ 最终：single_file ≤1200u；长跨切段，物理跨≠战斗段长
                                     │
冲突2 宽度   笔记① 96–192u ──────────┤→ 最终：96–160u（192 是站台平台宽，不是单列）
             P3/S3 96–160u ──────────┘
冲突3 方向   G3 ≥2 ──────────────────┐
             批次3 ≥3 ────────────────┤→ 最终：分档 房≥2 / 大场≥3（≥3 自动满足 ≥2）
                                     │
冲突4 量程   P3 0–1 ──────────────────┤→ 最终：落库 0–8；n=I/8 派生，不存 0–1
             GDC/笔记① 0–8 ──────────┘

pinch-A highrise 56u 附墙轨（走不通）─→ 邻层板+施工楼梯，112u / 448u，接 N4↔N5
pinch-B metro   64u 轨道侧（不可走）─→ 墙侧墙龛廊道，96u / 320u，平层，不越轨道 clip

口径收口：route.segments 只留 kind / width / length / intensity 四项；
          gates/exit_count 去留待用户确认；其余冲突以本裁定为准。
```

---

## 8. 闸门自检（G1–G6）

- **G1 节点：PASS。** 本裁定不改节点结构，六卡沿用 S3：Open/Funnel-In/Single-File/Crescendo/Finale 各 1，不堆叠。
- **G2 pinch：PASS。** 每卡 3 pinch 沿用 S3；两处问题 pinch 已给可走绕行——highrise 112u/448u、metro 96u/320u，均 ≥96u、≤1181u、不落轨道侧；单列长度按裁定 ≤1200u。
- **G3 战斗：PASS。** 大场 ≥3 进入方向 + foothold，分档写法同时满足 G3 的 ≥2；小房有 closet；无唯一路径死亡房。
- **G4 字段：PASS。** `route.segments` 只保留 kind/width/length/intensity 单版本；全文无「适量/自然/紧张」类主观形容词。
- **G5 NAV：FAIL（设计层 PASS，实测未做）。** 本轮不编译；主连通 ≥95%、checkpoint/finale 可达、−9999/−9999 排查、两处新绕行的 NAV area 可行性均留 Validate 段编译后实测，不能提前写 PASS。
- **G6 用户确认：FAIL（待确认）。** `gates`/`exit_count` 去留、intensity 是否接受 0–8 落库 + 0–1 派生、两处新绕行方案，均需用户拍板后才允许进 Blockout。

---

## 9. 缺口（3 条）

1. 全部宽度/长度区间（96u 单人下限、160u 单列上限、1200u 长限、大场 1024–1536u）为提案值，未在 Hammer/实机标定，需 Blockout 后复测。
2. 两处新绕行（highrise 邻层通道、metro 墙龛廊道）为设计层几何方案，NAV area 可行性、净宽实测需编译后走查，本轮不编译。
3. intensity 0–8 为单人编排口径，coop 下 Director 随机峰值与倒地—救援节奏无出处；`gates`/`exit_count` 字段去留待用户裁定。

---

## 10. 信心指数

**7/10。**

可信部分：四冲突的两边原值均逐字核对自 S3 §7、笔记① §3/§4.2/R2、P3 §七 G2/G3 与 §五批次3；LDB 三篇（flow/circulation/criticalpath）正文已读，Deathloop「不可脱身长走廊」引语、§Lanes 宽度读感为原文；量纲换算（1200u=30.48m、96u=2.44m、160u=4.06m、192u=4.88m、56u=1.42m、64u=1.63m、448u=11.38m、320u=8.13m）由 1m≈39.3700787u 实算；两处 pinch 修法给出节点、宽度、长度、高差、接回点与五条验证判据。

扣分点：①GDC p59/p60 为图页，文本层仅标题，0–8 纵轴读数沿用上轮 S3 登记，本轮环境无 PDF 库未能重新逐页解压核对；②全部区间为提案值，未实机复测；③两处新绕行未编译实测 NAV；④coop/Director 节奏无出处；⑤gates/exit_count 去留待用户拍板，未替用户决定。
