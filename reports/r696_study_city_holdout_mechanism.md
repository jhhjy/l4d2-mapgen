# R696 只读学习线：city/highrise「应急信号塔」守点机关 设计依据与平衡评审

- 日期：2026-12-30（R696 轮，只读学习线）
- 性质：**只读**。本轮未修改 `D:\L4D2_Work\repo` 任何文件、未编译、未启动游戏、未调用 `guard.ps1`、未读取官方 VPK、未跑图；全部产物只写在 `D:\L4D2_Work\_r696_study\`。
- 任务来源：`D:\L4D2_Work\autopilot\QUEUE.md` L169（R696 队列条目）+ 本轮 `<organizer-hint>`。
- 阅读材料：`reports/r656_gameplay_mechanisms.md`、`r661_metro_gameplay_balance.md`、`r661_metro_gameplay_rules_sources.md`、`r667_study_city_supply_balance.md`、`r670_city_supplies.md`、`r671_highrise_city_nav_supplies.md`、`r672_six_maps_pickup_walk.md`、`r695_study_rain_static_frame_visibility.md`（方法参考：只读 + 独立目录 + 来源清单 JSON）；代码 `tool/lib/mechanisms.mjs`、`tool/vscripts/metro_gameplay.nut`、`tool/vscripts/city_gameplay.nut`、`tool/lib/urban_supplies.mjs`、`tool/lib/metro.mjs`、`tool/coord2map.mjs`（相关行段）、`tool/r661_metro_gameplay_audit.py`；数据 `_r670_work/out_r670/city/city_c{1,2,3}.json` 与 `.gen.stats.json`。
- 方法声明：§3/§4/§5 的"锚点—站点距离 / 512u 聚集"是**只读几何复算**（按 `_r670_work` 交付的 route 折线与 station 坐标 + `findSpot` 常量做近似），未运行生成器；真实落点与聚集峰值以生成器 `/ 审计` 为准（见 §7 不确定性）。

---

## 0. 结论摘要（先看）

1. **机制骨架可直接沿用 metro 已实机验证的链路**（VScript 轮询 + 两次 `director.ForcePanicEvent` + `point_template/env_entity_maker ForceSpawn` + 三色信标 + 离区 6s 复位 + 8s 冷却 + 一次性奖励 + 零阻挡刷体）。metro 实测 wave=1/2 感染数 `40/40`、`reward_entities=4`、23 件、512u 聚集 6/6/6（证据：`r661_metro_gameplay_balance_stats.json → mech_tests`、R661-06/09/10）。
2. **当前 WIP 实现（`urban_supplies.mjs` L658–834 `addUrbanHoldoutMechanism` + `city_gameplay.nut`）有 3 个必须处理的问题**：
   - **P0（红线）锚点写死 frac=0.575**：复算 c1/c3 完成后 **512u 聚集 ≈ 8**（站 4、站 5 各 2 件都在 512u 内 + 奖励 4 件），超过 R661-10/R670 红线 **≤6**；只有 c2 恰好落在中段空洞区（≈4）。依据：`_r670_work` 站点坐标，见 §5.2。
   - **P1（节奏）守点区 600×600u（半宽 300）**：刚好铺满整条 15.7m 走廊（corridorHalf=308.57u），面积是 metro 240×220u 的 **6.8 倍**。后果：①任何路过玩家必触发第 1 波（变成"强制中段高潮"，与 R661-01/R661-08"主路不依赖机关、可绕行"的口径冲突）；②4 人在区内可无限风筝，守点难度显著低于 metro；③路线段是斜的，轴对齐方框的实际投影更宽。
   - **P1（平衡）奖励 4 件套与站 4/5 重叠**：c1 锚点距站 5 仅 **180u**（站 5 已有急救包+燃烧瓶），奖励的急救包/管雷在 180–240u 内形成同功能冗余；c1（路线仅 4788u≈122m）件数/1000u 由 3.97 升到 **4.80（+21%）**。
3. **建议（详见 §4–§6）**：
   - 区域改为**圆心在车道中线的圆 r=120u**（XY 欧氏距离，面积≈metro 的 0.86；两侧各留 ≥178u 路缘+人行道可绕行；对斜街免疫）；或保持 metro 同尺寸 240×220u 并偏单侧车道。若坚持整街覆盖 600u，必须由主代理明确裁定为"强制中段高潮"并接受其平衡后果。
   - 锚点改为**生成器逐图候选扫描**，硬约束"完成后 512u 聚集 ≤6 且二近站距 ≥512+奖励散布"，写入 `gen.stats`。可解性：**c2** frac 0.52–0.61 全部满足（推荐 0.54–0.575）；**c3** 0.50/0.51/0.38/0.63/0.75 满足（均为贴站解，聚集 6）；**c1 中段无 ≤6 解**（站距 523u），需主代理在"移到 0.85 段 / 接受 8 例外 / 给 c1 换几何方案"三者中裁定。
   - 守点 16s、波次 1s/8s、离区 6s、冷却 8s、一次性奖励、0.8s 后 delta≥4 全部保留（metro 实测口径）。
   - 奖励：医疗槽**保留急救包**（治疗总 7/6/7 与 metro 7 对齐，仅 c1/c3 急救包 5>4 需知情）；主武器槽若可补测 `weapon_rifle`(M4) 的 hull_min 则换 M4（避免与站 2 自动霰弹同款），否则保留自动霰弹并接受"同款×2"折中；投掷保留管雷、弹药保留（4→5<metro 6）。
4. **命名不一致**：队列写锚点 `city_mech_center`，WIP 实际用 `info_target` `city_mech_zone`（`urban_supplies.mjs` L750、`city_gameplay.nut` L164）。脚本/审计/报告必须统一，否则按名检索会落空（风险 R1）。

---

## 1. 设计依据（官方条文 + 本仓库实机）

| 编号 | 来源 | 可采信要点 | 对 R696 的用法 |
|---|---|---|---|
| S1 | VDC `info_director` | `PanicEvent` 触发尸潮；**"Non-battlefield panic events are always one-waved"**（非战场图每次是一波）；`PanicEventControlled` 可控波数；L4D2 推荐 `ScriptedPanicEvent` | 两次 `ForcePanicEvent` = 两波（地图未标 BATTLEFIELD 前提）；旧链路已实机验证，保留 |
| S2 | VDC `L4D_Level_Design/Panic_Events` | `info_director` 命名 `director` 后发输入；需要 NAV 标 **BATTLEFIELD** 区域才能控制尸潮出点 | 风险 R15：若城市 NAV 存在 BATTLEFIELD，尸潮只在战场区刷/出区停刷 → 用 wave 感染数日志验证 |
| S3 | VDC `Navigation_Meshes_(L4D)`（TERROR 属性） | `BATTLEFIELD`：一旦 panic event 开始，ALL 感染 bot 只在 BATTLEFIELD 区生成；幸存者离区则停刷；"play area has a way to escape ahead / Gauntlet 型场地不应使用"；`BATTLESTATION` 给 BOT 指定防守点 | 本机关为 Gauntlet 型移动守点，**不应**依赖 BATTLEFIELD；同时说明 BOT 没有 BATTLESTATION 时不会主动驻守 |
| S4 | VDC `L4D2_Director_Scripts` / `DirectorOptions` | 自定义 Finale/脚本事件由 `DirectorOptions` 定义 stage（`PANIC`=波数、`TANK`、`DELAY`、`SCRIPTED`）；官方战役多数事件用 Director 脚本实现 | 未来升级路径：若两发 `ForcePanicEvent` 不稳定，可改 `ScriptedPanicEvent` + 2 个 PANIC stage；本轮不改 |
| S5 | VDC `Env_entity_maker` / `Point_template` | `ForceSpawn` 在 maker 原点生成模板；**模板与 maker 的偏移保持不变**；spawnflags 1/2/4/8/16 影响自动/强制生成；`point_template` 生成后实体名加 `&XXXX` 后缀（通配符 `原名&*` 仍可搜） | R9：模板 origin 必须与 maker 同点；R10：审计用 classname/前缀而非精确名 |
| S6 | VDC `L4D2_Vscripts` / `Script_Functions` | Entity Script 可挂 think（0.1s）；`Entities.FindByName/FindByClassname`；`EntFire` / NetProps；DirectorOptions 仅一个 Director 脚本可运行 | 本机关为 entity script（`logic_script`），不影响导演脚本；think 轮询 0.15s 可行 |
| S7 | AiGameDev GDC 2009 Booth 笔录（Drexel PDF） | 普通尸潮随机间隔 90–180s（Normal）；尸潮 75% 从幸存者身后生成；结构化不可预测 | 守点波次属于"设计者强制事件"，节奏应与常规尸潮错开；波次后 6s 采样感染数（R656 校准导演生成延迟 1–4s） |
| S8 | GDC China 2014《关卡设计研讨会：节奏》 | Finale 是战役最高强度；Crescendo 属中高强度；"死亡壁橱/Funnel-In"等词条 | 城市中段守点应是**中高强度可选事件**，不应做成必经高潮（除非主代理裁定） |
| S9 | VDC `Left_4_Dead_Design_Theory` | 灯光/明暗对比引导；可靠 NAV 与关卡设计同等重要；必须反复实测 | 三色信标（琥珀待机/红守点/绿完成）可读性；实机验证不可省 |
| S10 | R661 规则表（`r661_metro_gameplay_rules_sources.md`） | R661-01 主路保底可绕行；R661-06 metro 守点：240×220u、16s、1/8s、离区 6s、冷却 8s、4 件（M4+弹药+急救+燃烧）、聚集 6；R661-10 红线：23 件、枪 7（T2=4）、弹药 6、急救 4、治疗 7、投掷 3、512 聚集 ≤6、出生 600u ≤0.25 | 本轮量化基准与红线来源 |
| S11 | R656 机制报告 | ForcePanicEvent 两波 40/40；导演生成延迟 1–4s；色值 255<<24 溢出、必须写回 m_nBrightness；log 前缀验证链 | 沿用 |
| S12 | R667 学习 / R670 城市补给 / R671 高楼·城市补给 / R672 六图 | 城市 7 站 14 件 + 起点 3 枪 + 关卡急救包 = 19/18/19；基线 512 聚集 4；出生 600u 占比 0.21/0.22；密度 3.97/2.58/2.58 件/1000u；站距 c1 523.4u、c3 896.6u、c2 H 形失真 286.1–1857.1u；路线 4788.3/6979.1/7361.0u；R672 后六图 112 件可达、NAV 完整 | 城市基线、红线、锚点复算输入 |

**官方口径的核心推论**：我们的城市图不是"战场图"（未标 BATTLEFIELD），所以每一发 `ForcePanicEvent` 在引擎口径下就是**一波**；两次调用恰好两波，与 metro 实测（40/40）一致，不需要 `PanicEventControlled`。

---

## 2. 城市场景几何基线（量化，来源 S12 + `city_c*.gen.stats.json → streetSpec/cityTowerPlaced`）

| 项 | 数值（u） | 说明 |
|---|---:|---|
| 街道红线总宽 | 15.7m ≈ 618u（`corridorHalfU=308.57`） | 双向两车道 + 两侧路缘 + 人行道 |
| 车行道宽 | 7.0m = `roadWidthU=275.59`（半宽 137.8） | 每条车道 3.5m=137.8u |
| 路缘 | 0.35m = 13.78u | |
| 人行道 | 4.0m = 157u / 侧 | |
| 建筑线 | 商业 433.1u / 主干 511.8u（离中线） | 半宽 300u 的方框仍在人行道内（不切建筑） |
| 路面/人行道顶 | 路面 H+20（ROAD_LIFT），人行道 H+38 | 玩家原点 = 脚底+36 → 路面 H+56 / 人行道 H+74 |
| 塔位置（观景塔） | c1 (-1200,1200,H+40=460)；c2 (-1200,1200,520)；c3 (-1200,800,503) | 离主路线 1.7km+，**不适合**做中段街道机关锚点（且 c3 塔位与前两图不同，说明"不能跨图写死坐标"） |
| 路线段朝向 | 段方向余弦 c1 (0.91,0.40)、c2 (0.48,0.88)、c3 (0.94,0.35)（均非轴对齐） | 轴对齐方框在斜街会投影更宽（见 R4） |

---

## 3. 复算：WIP 锚点 frac=0.575 的 512u 聚集（只读几何推导）

**方法**：用 `_r670_work/out_r670/city/city_cX.json → route` 从 `station_range.route_start_idx` 起重建折线；按 frac 取点；对 7 站 14 件算欧氏距离；`findSpot`（`urban_supplies.mjs` L395–396）奖励散布候选为 offBase = 132/174/175/175、alongs = 0/±42/±84/±120，首候选多在锚点法向 132u。按 R661 审计口径 `cluster_max`（`r661_metro_gameplay_audit.py` L119–133：任意一件 512u 半径内的补给数）估算。
（注：坐标为 R670 交付；R672 只微调了 c1/c2 站 3 止痛药约 10–90u，对中段锚点结论无影响。）

| 图 | 路线长(u) | 0.575 锚点 (x,y) | 最近站(距离) | 次近站(距离) | 现有 512 聚集 | **+4 奖励后估计** | 判定 |
|---|---:|---|---:|---:|---:|---:|---|
| city_c1 / highrise_c1 | 4788.3 | (1533, -806) | 站5 180u | 站4 362u | 4 | **8** | ✗ 破 ≤6 |
| city_c2 / highrise_c2 | 6979.1 | (2174, 1015) | 站5 800u | 站4 890u | 4 | **4** | ✓ |
| city_c3 / highrise_c3 | 7361.0 | (1414, 1808) | 站4 353u | 站5 390u | 4 | **8** | ✗ 破 ≤6 |

- c1 细节：锚点距站 5（急救包 180.5u / 燃烧瓶 239.9u）与站 4（弹药 361.9u / 猎枪 399.5u）都在 512u 内 → 4+2+2=8；奖励首落点 (1586,-927) 距站 5 燃烧瓶 169u、距站 4 弹药 362u。
- c3 细节：奖励首落点 (1460,1684) 距站 4 猎枪 333u、距站 5 燃烧瓶 426u → 4+2+2=8。
- c2 细节：中段为空档（锚点 800u 内无站），奖励首落点 (2290,951) 距最近站 678u → 只 4 件，合格。
- **结论：WIP 必须改锚点或改奖励；c1 在中段（0.40–0.65）任一点都无 ≤6 解**（见 §4.3 扫描）。

---

## 4. 建议一：守点机关量化参数（适配城市街道 + 4 人节奏）

### 4.1 参数表（metro 实测基线 vs WIP vs 建议）

| 参数 | metro 实测（S10/S11） | WIP 现值（`city_gameplay.nut`/`urban_supplies.mjs`） | **建议值** | 理由 |
|---|---|---|---|---|
| 触发检测 | VScript think 0.15s 轮询任一存活 `player` 在区（零刷体、不改 NAV） | 同（L84–102, L159） | **不变** | 点实体+VScript 是 R696 前提；metro 已验证 |
| 区域形状/尺寸 | 轴对齐矩形 240×220u（metro 走廊轴对齐） | **轴对齐方框 600×600u（半宽 300）** | **圆 r=120u**（XY 平面 `dx²+dy²≤120²`，圆心=车道中线锚点）；备选 240×220u 矩形偏单侧车道 | ①r=120 横向不越车行道半宽 137.8u（留 17.8u 余量），两侧留 ≥178u（路缘+人行道）可绕行 → 保住 R661-01"可绕行"；②面积 4.52 万u²≈metro 5.28 万的 0.86，4 人站圈/背靠背可守；③对斜街免疫（方框投影 260u→356u 会压到人行道甚至建筑边）；④路过不误触，只有主动站进车道中心才开怪 |
| 高度容差 | ±70u（floor 基准=实体 z−36） | ±120u（floor=锚点 z−36=H，与真实路面差 +20、人行道 +38） | 若锚点 z 改真实路面顶+36 则用 **±70**；沿用 H+36 则保留 **±90~120** | 现在 ±120 是"够用但偏松"；建议生成器用 `topSurfaceInRange` 取顶面+36，脚本口径与 metro 一致 |
| 守点时长 | 16s（仅区内有存活玩家时累计；离区暂停） | 16s（L16, L240–263） | **16s 不变** | 与 metro/六图统一验收；城市街道更开阔（对玩家更简单）与区域更大（更简单）互相抵消，不需加时 |
| 两波时点 | hold=1s 与 8s，各一发 `ForcePanicEvent`；两波到达约 3–6s / 11–14s | 同（L265–281） | **1s / 8s 不变** | 第二波到达压在最后 2–5s，形成"最后冲刺"；导演生成延迟 1–4s（S7/S11）；两波合计 ≈80 普通感染（metro 实测 40/40） |
| 离区复位 | 全员连续离开 6s → 复位 IDLE、hold 清零；中途回区不重置 | 同（L17, L246–262） | **6s 不变** | 6s≈步行 1320u（220u/s），足够容错且防止"拉出区白嫖" |
| 冷却 | 复位后 8s 不可再触发（失败循环 14s），可无限重试 | 同（L18, L223） | **8s 不变** | 与 metro 一致；防"反复进出刷波次" |
| 一次性奖励 | 守满 `ForceSpawn` 4 件，状态 DONE 永不复位；+0.8s 统计 delta≥4 PASS | 同（L283–294, L209–219） | **不变**；建议审计补"完成后 512u 聚集 ≤6 / 例外记录" | 见 §5 |
| 触发门槛 | 任一存活幸存者在区（BOT 也算 `player`） | 同 | **不变**；建议加"当全员血量≤0 不触发"已有 hp 过滤（L90–92） | 4 人不必全在区内，避免掉队玩家卡死机制 |
| 音画反馈 | 琥珀待机/红守点/绿完成 + alarm/bell + shake + say 提示 | 同（L753–780） | **不变** | R661-09 可读性 |
| 日志验证 | `[R661][METRO]` 前缀；wave infected 采样 | `[R696][CITY]` 前缀；wave 1/2 感染数 +6s 采样；DONE 0.8s 校验 | 建议把 `wave1_infected>0 && wave2_infected>0` 与 `result=PASS` 列为六图验收硬条件 | 防止 BATTLEFIELD/导演节流导致 0 感染（R15） |

### 4.2 关于"整街闸门 600×600u"（WIP）的评审
- 600×600u = 15.2m×15.2m，恰覆盖 15.7m 走廊（corridorHalf 308.57u），**没有绕行空间**：任何从街道中段经过的玩家都会触发 → 第 1 波（1s 后）必然刷出，即使立刻跑出区（6s 后复位）也已经吃一波。
- 对 4 人节奏：区内可无限走位风筝，两波 80 感染在 1.1 万u² 的空场里威胁远低于 metro 的 240×220u（B2 通道/梯井夹击）；且 BOT 在 600u 大区内不会掉出计时。
- 与 R661-01/R661-08"主路不依赖机关/可绕行"不一致（虽不阻挡通关，但强加了战斗）。**若主代理要把它定义为"中段必经高潮（gauntlet-lite）"，可以保留，但需在 R696 报告写明这是对 R661-01 的显式例外，并同步评估 80 感染的强制波次对速通/单人玩家的负担。** 本研究推荐圆 r=120u 的可选版。

### 4.3 4 人节奏的补充建议（低成本）
- 波次总数维持 2；**不要**加第三波（16s 内三波会让最后 4s 叠加 120 感染，超过地铁基线体验）。
- 若后续实机发现圆 r=120 太难（街道四通八达、感染者从侧街涌入），优先把 r 调到 140u（仍 < 车行道半宽 137.8+14 路缘≈152u），**不要**改时长/波次时点（保持与 metro 同验收口径）。
- 可按需在锚点 3m 内放"一箱/沙袋"等掩体？——**不建议**：R696 明确"不加阻挡刷体"，街景车辆道具已够用。

---

## 5. 建议二：奖励 4 件套平衡评审

### 5.1 城市现有 7 站（`urban_supplies.mjs` L58–87 STATIONS，S12）

| 站(设计 frac/实测 frac) | 物品 |
|---|---|
| 站1 (.05) | 弹药 + 管雷 |
| 站2 (.20) | **自动霰弹枪**（真枪） + 弹药 |
| 站3 (.35) | 急救包 + 止痛药 |
| 站4 (.50) | **猎枪**（真枪） + 弹药 |
| 站5 (.65) | 急救包 + 燃烧瓶 |
| 站6 (.80) | 肾上腺素 + 管雷 |
| 站7 (.95) | **沙漠步枪**（真枪） + 弹药 |

每图合计（含起点 SMG/泵动/手枪 + 关卡急救包）：**19 / 18 / 19 件；枪 6（T2=3）；弹药 4；急救包 4/3/4；短效 2；投掷 3；512 聚集 4；密度 3.97 / 2.58 / 2.58 件/1000u**。

### 5.2 对照 metro 4 件套（S10/S11）
metro 守点奖励：`weapon_rifle`（M4）+ 弹药 + 急救包 + 燃烧瓶；metro 全图 23 件：枪 7（**T2=4，全异款**：猎枪/自动霰弹/M4/沙漠）、弹药 6、急救 4、短效 3、投掷 3、聚集 6/6/6；路线 ≈11,093u（约 282m，是本复算由 metro route 折线算得，metro 报告未记录 route_len）。

### 5.3 WIP 奖励（自动霰弹 + 弹药 + 急救包 + 管雷）落图后的变化

| 指标 | metro 基准 | city 现有 c1/c2/c3 | +WIP 4 件后 c1/c2/c3 | 评审 |
|---|---|---|---|---|
| 总件数 | 23 | 19/18/19 | 23/22/23 | 与 metro 平齐 |
| 枪 / T2 | 7 / 4（全异） | 6 / 3 | 7 / 4（**自动霰弹×2** + 猎枪 + 沙漠） | T2 数量对齐，但**同款重复**（站 2 已有自动霰弹） |
| 弹药 | 6 | 4 | 5 | 仍低于 metro 1，安全 |
| 急救包 | 4 | 4/3/4 | **5/4/5** | c1/c3 超 metro 1（c1 路线仅 122m，偏慷慨） |
| 治疗合计（急救+短效） | 7 | 6/5/6 | 7/6/7 | 与 metro 7 平齐（c2 少 1 是基线自带） |
| 短效（药片+肾上腺素） | 3 | 2 | 2 | 仍低于 metro 1（**奖励没补到短板**） |
| 投掷 | 3 | 3 | 4（管雷 3+燃烧 1） | 超 metro 1；c1 管雷离站 5 燃烧瓶 240u（同点堆） |
| 密度（件/1000u） | ≈2.07（11093u 口径） | 3.97/2.58/2.58 | **4.80/3.15/3.12** | c1 再 +21%，是最密的一张图 |
| 512u 聚集 | 6 | 4 | **8/4/8** | c1/c3 **破红线**（§3） |

### 5.4 结论与建议（按优先级）

- **P0：先修锚点与区域**（§3、§4、§6）——聚集 8 是红线问题，不是口味问题。锚点修好后，"同点堆"（c1 急救包离站 5 急救包 180u、管雷离燃烧瓶 240u）自然消失。
- **P1 医疗槽**：**建议保留 `weapon_first_aid_kit_spawn`**。理由：奖励必须"实感"（16s 两波换来的箱子），治疗总 7/6/7 与 metro 7 对齐；代价是 c1/c3 急救包 5>4、c1 密度偏高，需在报告写明知情（主代理若坚持"急救包 ≤4"，唯一低改动路线是把奖励医疗槽改 `weapon_pain_pills_spawn`，短效 2→3 对齐 metro，但奖励体感下降，请主代理裁定）。
- **P1 主武器槽**：
  - 若可在后续批次从官方 VPK 读 `weapon_rifle` 的 hull_min（本轮按要求未读 VPK，不提供数值），**建议换 M4**：与 metro 同款、4 把 T2 全异、避免站 2 同款重复；需在 `SUPPLY_HULL_MIN_Z` 增加常量并过 R672 式冷启动拾取验证。
  - 若不想新增贴地常量：**保留 `weapon_autoshotgun`**（0 新常量、已在表内），在报告写明"与站 2 同款是接受折中"；**不要**选 hunting_rifle/rifle_desert（会与站 4/站 7 同款，更差）；**不要**用未测贴地的 AK/SG552。
  - 注意升级曲线：新锚点应保证奖励枪与站 4（猎枪 .50）/站 7（沙漠 .95）的沿路线间距 ≥0.15（c1 ≥700u、c3 ≥1100u），避免 .50→.575→.95 连续 T2 把升级节奏压平（WIP 0.575 的问题之一）。
- **P2 投掷槽**：保留管雷（守点最实用）；修锚点后与站 6 管雷 ≥600u（c2 1191u、c3 1284u）。城市无胆汁瓶，可作未来选项但不推荐（守点不如管雷）。
- **P2 弹药槽**：保留（4→5，仍 <metro 6）。
- **禁止项**：① 不要在同一 512u 内同时投两件同功能补给（e.g., 奖励急救包紧贴站 5 急救包）；② 不要在站 7 之后再加 T2；③ 不要为凑"4 件全异"引入未验证 hull_min 的模型 — 贴地失败会重演 R669/R672 的穿模/抬高点。

---

## 6. 建议三：城市/highrise 六图逐图坐标动态锚定方案 + 工程风险清单

### 6.1 六图关系与现状
- 六图 = `city_c1/c2/c3` + `highrise_c1/c2/c3`，均由 highrise 生成器产生（`-Type highrise -Name city/highrise`），**同 seed 同布局**：city_cX 与 highrise_cX 路线/站坐标相同；但 c1/c2/c3 三套布局互不相同（塔位 c1/c2 (-1200,1200)、c3 (-1200,800) 已证明不能写死）。
- WIP 动态锚定：`addUrbanHoldoutMechanism`（`urban_supplies.mjs` L671–691）在路线 frac=0.575 取点、仅 `inRegion` 滑动 ±0.12、`anchorZ = H+36`；写入 `info_target city_mech_zone`；`city_gameplay.nut` L164–187 首帧 `FindByName` 读坐标，10s 超时则 DISABLED。
- 调用点：`coord2map.mjs` L12372–12384（`opt.gameplay && isCityTheme`，isCityTheme 见 L597：除 island/farm/metro/maze 外都算，覆盖 city+highrise）；脚本拷贝 L12808–12817（六图同一份 `city_gameplay.nut`；缺失直接抛错）。

### 6.2 逐图锚定可解性扫描（只读复算）
扫描 frac 0.20–0.82 步长 0.01，指标=7 站中"次近站最小距"（要保证 4 件奖励不落进两站 512u，需 ≥512+奖励散布；散布 175u 时阈值 687u，散布 132u 时阈值 644u，散布 120u 时阈值 632u）：

| 图 | 二近站 ≥687u 的 frac | 备注 |
|---|---|---|
| city_c1 | **无**（全区间最大 631u @0.85） | 中段 0.40–0.65 二近站只有 524–529u；站距 523u 太密。仅 .85（末段）在 631u 临界，且需把奖励散布压到 ≤119u 并实测 |
| city_c2 | 0.15–0.17、0.24–0.26、**0.49–0.64**、0.85 | 0.54 最优（一近 665/二近 1044）；**0.575 合格（一近 800/二近 890）** |
| city_c3 | 0.15–0.16、0.24–0.27、0.36–0.41、0.48–0.53、**0.63–0.65**、0.73–0.77、0.85 | 0.50/0.51（一近 62/54，二近 854/862）、0.63（48/747）、0.75（45/893）→ 估计聚集 6；均为贴站解 |

结论：
- **c2**：WIP 0.575 直接可用（最佳空档）。
- **c3**：改到 0.50/0.51 或 0.63/0.75 → 聚集 6；但都会"贴站"（奖励与站 4/5/7 同点 130–175u），观感是"该站扩容为 4 件"；建议 0.51 或 0.63，并在报告写明。
- **c1**：中段无 ≤6 解。给主代理三个裁定选项：
  - **A（推荐，最省事且不破红线）**：c1 锚点移到 frac≈0.85（站 6 与站 7 之间，690–624u 段），并把奖励散布约束到 ≤120u（findSpot 侧向 offs 上限 120），生成后用审计 `cluster_max` 实测复核；代价是位置偏后段（非"中段"）。
  - **B（不改位置）**：c1 保留 0.575，接受完成后 512 聚集 8，作为 R661-10 的书面例外（理由：奖励需先守 16s 两波且一次性）；需在报告与审计里显式登记例外。
  - **C（工作量大）**：为 c1 增加"离路线侧向锚点"搜索（横向找可玩区侧街/广场，要求离所有站 >700u），需新建几何校验与候选。
  本研究推荐 **A 优先**（如果"必须中段"则只能 B）。
- 同 seed 意味着 city_cX/highrise_cX 的锚点坐标相同，但**仍逐图由生成器写入 VMF**（不跨图复用），防止未来改 seed 或改图型时错位。

### 6.3 推荐锚定算法（生成器内，逐图确定性，全部中文注释）
1. 候选 frac 扫描 `[range.lo, range.hi]`（约 0.14–0.86），步长 0.005，按 `nearestWalkableFrac` 取路线点（与补给同策略）。
2. 逐点校验（缺一不可）：`inRegion([x,y])`、`!inBuilding(x,y,26)`、`propAwareOccFree(x,y,140)`（把车辆/报刊亭/花池 145/46/160 都算进去）、`topSurfaceInRange` 在锚点 ±30u 内存在朝上路面顶（证明不是悬空/高架广场下/楼里）；锚点路面顶相对 H 的记录写入 stats。
3. 预演 4 件奖励落点（复用 `findSpot`，`existingPts` 需**加上保留件**：起点 3 枪、关卡急救包、start/end 房间中心），计算完成后 **512u 最大聚集**（与 `r661_metro_gameplay_audit.py cluster_max` 同口径，含保留件+7 站+4 奖励）。
4. 约束：`cluster512_after ≤ 6`；一近站距离 ∈ [150, 512]（或 ≥512 的空档更好，如 c2）；奖励落点 `fallback_used=false` 优先。
5. 在合格候选中取最接近 0.55–0.60 的点（c2 得 0.575；c3 得 0.51 或 0.63；c1 走 A 得 0.85）；无合格 → 抛错并打印前 5 候选诊断（禁止静默交付）。
6. 输出 `stats.urbanHoldoutMechanism`：`anchor{frac,x,y,z,floor_z,yaw,surface_z,second_station_dist}`、`zone{r,shape}`、`rewards[]`、`post_cluster512`、`nearest_station`、`checks`；供审计与报告直接引用。
7. 区域用圆 r=120：脚本常量改为 `R696_ZONE_R;`，判定 `dx*dx+dy*dy <= R*R`（脚本六图一致，半径不能分图不同；若分图不同需经 info_target 键值或额外实体）。

### 6.4 工程风险清单（按等级）

| 编号 | 等级 | 风险 | 现象/后果 | 缓解 / 验证 |
|---|---|---|---|---|
| R1 | 高 | **命名不一致**：队列写 `city_mech_center`；WIP 用 `city_mech_zone`（`urban_supplies.mjs` L750、`city_gameplay.nut` L164） | 脚本/审计/报告按不同名字检索 → 找不到锚点或审计误判 | 统一为一个名（建议保留脚本已用的 `city_mech_zone` 并改队列/报告口径，或全部改 `city_mech_center`）；加 grep 断言 |
| R2 | 高 | **512u 聚集破线**（c1/c3=8） | 违反 R661-10/R670 红线；同点堆补给 | §6.3 算法 + 审计 `cluster_max` 复算 + gen.stats 记录 |
| R3 | 高 | **600×600u 区域过大/必经** | 路过必触发 wave1；4 人可风筝难度过低；与 R661-01 可绕行冲突 | 改圆 r=120（或 240×220 偏单侧）；若坚持整街→主代理书面裁定例外 |
| R4 | 高 | **轴对齐方框在斜向街道** | 260u 方框投影 356u 跨到人行道/建筑边；600×600 更甚；与预期"车道内"不符 | 用圆形（欧氏距离）或按锚点 yaw 做 OBB 判定；脚本里改判定即可，无几何改动 |
| R5 | 高 | **锚点 z 基准差 20~40u**：`anchorZ=H+36`，真实路面顶 H+20、人行道 H+38 | 脚本 `floor_z=H`，玩家真实原点 H+56/H+74，靠 tol 120 兜住；若未来收窄 tol 或锚点落高架广场/斜坡则漏触发/误判 | 用 `topSurfaceInRange` 取顶面+36 写 `anchorZ`（与 metro 同口径 floor+36），tol 可用 70~90；或在 stats 写明 H+20 口径 |
| R6 | 中 | **锚点只验 inRegion** | 可能落进花池/车辆/高架广场下/建筑边，机制永不触发或信标穿帮 | 加 `!inBuilding`、`occFree(r≥140)`、`topSurface` 校验；post-build NAV 审计 anchor 附近 area 在主分量且 `|dz|≤32` |
| R7 | 中 | `findSpot` 的 `existingPts` 只含 7 站 + 新奖励，**不含保留件**（起点 3 枪、关卡急救包） | 奖励可能贴保留件 <120u（虽有 650u 安全区，仍应按口径补齐） | 把 `applyUrbanSupplyPlan` 的 retained 坐标传入 `addUrbanHoldoutMechanism` 的 existingPts；start/end 中心一并加入 |
| R8 | 中 | 奖励 `findSpot(pt, ctx, 3, k, …)` 的 stationIdx=3 固定 → side 恒 -1、散布 132–175u 单侧、沿路方向随道具避让可拉长 | 单侧堆 4 件、被车辆/报刊亭挤向站 4/5 方向 → 触发 R2；观感差 | 采用 metro 式"横向排 4 件（沿法向 −72/−24/+24/+72u）"或双 offs 校验并计算 post_cluster；把实际 4 个落点写入 stats 审核 |
| R9 | 中 | `point_template` 与 `env_entity_maker` origin 必须同点 | 若后续有人改 maker origin，ForceSpawn 后 4 件整体平移（模板偏移保持规则） | 代码注释 + 生成时断言 `tpl.origin == maker.origin == anchor`；审计比对 |
| R10 | 中 | 模板生成后实体名变 `原名&XXXX` | 审计/脚本按精确名 `city_mech_reward_1` 找不到 | 审计按 classname/前缀 `city_mech_reward_*`；脚本按 classname 统计已满足 |
| R11 | 中 | 两个 `logic_script`（`urban_random` + `city_gameplay`）共用 Squirrel 根表 | 全局函数/变量重名会互相覆盖 | `R696_*` 前缀已避让；grep `urban_random.nut` 确认无 `R696_`/`OnPostSpawn` 冲突；六图实机看 `[R696][CITY] script_loaded` |
| R12 | 中 | 六图 VPK 的 `city_gameplay.nut` 必须逐字节一致；highrise 构建也走 `isCityTheme` 分支 | 漏打包或脚本不一致 → 某些图机关缺失 | 构建后六图 VPK 内脚本 sha256 比对；审计检查 6 图 VMF 均有全部 `city_mech_*` 实体 |
| R13 | 中 | 脚本首帧 `FindByName` 等待 10s 超时 → DISABLED | 加载慢/首帧顺序异常 → 机关静默失效 | 实机 console 必须看到 `state=IDLE ready=1 center=…`；六图都查 |
| R14 | 中 | 地图重载（团灭/重开）脚本状态重置 | 拿过奖励后再团灭重开可再拿一次（不跨图持久） | 属已知限度，写入报告；无需修 |
| R15 | 中 | 城市 NAV 若存在 `BATTLEFIELD` 属性区 | `ForcePanicEvent` 只在该区刷、出区停刷 → 守点可能 0 感染或刷在远处 | 实机日志 `wave=1/2 infected>0` 硬验收；若 0 → 改 `ScriptedPanicEvent`/DirectorOptions 或排查 NAV 标记 |
| R16 | 低 | `R696_REWARD_RADIUS=360` vs `findSpot` 第四层网格最远 320u | 余量仅 40u；若奖励落 320u 且 z 偏 → 计数漏 | 半径改 384u 或不依赖固定半径（按 stats 实际坐标验证）；z 窗 floor−80..+200 对高架广场 +40 仍够 |
| R17 | 低 | `R696_CountReward` 类表不含 `weapon_molotov_spawn`/胆汁 | 若奖励槽改燃烧瓶/短效需同步类表，否则 delta 误判 | 改奖励组成时同步类表 |
| R18 | 低 | 脚本 `R696_ZONE_HALF=300` 与生成器 `zone_half=300` 两处硬编码 | 改区域需双改；脚本六图一致不能按图不同 | 统一常量；stats 写入实际 `zone` 供审计 |
| R19 | 低 | 城市街道道具多（车/报刊亭/花池/防撞柱），圆形 r=120 区内仍可能有车 | 车可当掩体（对玩家有利）或卡 BOT | 锚点选 `occFree(r≥140)`；实机走图确认 BOT 能进区 |
| R20 | 低 | 守卫者全员离开 6s 但 wave2 已发 | 复位后重试会再次发 wave1/2（最多每次 2 波） | metro 同设计（可无限重试、奖励仅一次）；无需改 |

---

## 7. 建议验收清单（供主代理后续批次）

**静态（不改地图，只读审计）**
- 六图 VMF：各有且仅 1 个 `info_target` 锚点；`point_template` 4 槽 + `env_entity_maker.EntityTemplate` + `logic_script vscripts=city_gameplay` + 9 个 `city_mech_*` 实体齐全；无新增刷体（world/func_detail 前缀与 R672 基线一致）。
- `gen.stats.urbanHoldoutMechanism`：anchor/frac/surface_z/post_cluster512/rewards/nearest_station 完整；**post_cluster512 ≤6**（或登记例外）。
- 六图 VPK 内 `city_gameplay.nut` sha256 一致。
- 奖励 4 件：`spawnflags=2,count=1`（spawner 类），T2 为真枪实体；贴地 `unresolved_count=0`。
- 锚点/奖励坐标在 `inRegion`、非建筑、非道具占位、路面顶与 H 差 ≤30u；NAV 审计锚点 area 在主分量。

**实机（主代理另开，非本轮；实拍禁 setpos）**
- 六图 console 无 `[R696]` 报错、`state=IDLE ready=1 center=…`；`wave=1/2 infected>0`；`state=DONE … result=PASS`；三色信标可见；离区 6s `RESET` + 8s 冷却后重试成功；奖励只发一次；完成后 512 聚集审计通过；city_c1 与 highrise_c1 全链 PASS（队列④）。

**明确不做**：不改 `repo`、不编译、不启动游戏、不调 `guard.ps1`、不读官方 VPK、不跑图（本轮限制）。

---

## 8. 不确定性与信心评分

- **已直接核实（高）**：WIP 代码与常量（行号见 §引用的 `urban_supplies.mjs` L658–834、`city_gameplay.nut` L10–295、`coord2map.mjs` L597/12372–12384/12808–12817）；R661 metro 实测数字（wave 40/40、reward 4、23 件、聚集 6）；R670/R671 城市基线（19/18/19、聚集 4、密度 3.97/2.58/2.58、路线长、站距）；官方 VDC 条文（PanicEvent one-waved、BATTLEFIELD 语义、env_entity_maker/point_template 行为）。
- **只读几何近似（中）**：c1/c3 完成后 512 聚集=8、c1 中段无 ≤6 解、候选 frac 表——基于 `_r670_work` 坐标 + `findSpot` 散布常量估算，**未运行生成器**；实际奖励落点会被道具避让/沿路偏移，最终以生成器真实坐标与 `cluster_max` 审计为准。c1 0.85（631u 临界）是否真 ≤6 未实测。
- **未验证**：城市 NAV 是否含 BATTLEFIELD、锚点/奖励真实路面材质与 NAV 连通（未解析 VMF/NAV）；M4 hull_min（未读 VPK，按要求）；六图实机行为。
- **信心评分**：设计方向与红线问题（§0 的 3 条结论、§4 参数建议）= **8/10**；512 聚集具体数值 = **7/10**（近似几何，需生成器/审计复核）；官方依据 = **9/10**（VDC 直引）。低于 7 项已逐条标注"未实测"。

---

## 9. 数据复算口径（可复现）
1. 读 `city_cX.json → route`，从 `city_cX.gen.stats.json → urbanSupplyPlan.station_range.route_start_idx` 起重建折线，累计长度 L，`frac → L*frac` 定位（与 `urban_supplies.mjs` `buildRoute/pointAt` 同式）。
2. 取 `urbanSupplyPlan.stations[]`（14 件 x/y），按 station 分组求到锚点的最小欧氏距离；排序取 nearest / second。
3. 512 聚集近似：`4 + Σ_station( minDist ≤ 512 + scatter 时 +2 )`，scatter 取 120 或 175（奖励散布上界）；再用奖励首落点（锚点 ± 法向 132u）逐点核 512 半径。
4. 阈值：要 ≤6 需 二近站距 ≥ 512 + scatter（scatter 175→687；132→644；120→632）。
