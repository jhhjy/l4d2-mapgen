# R673 学习报告：NAV 体积与 visibility 缩小复核、属性位与高差邻接边语义、city_c1 走图与 3 BOT 拥堵测试建议

- 产出：R673 只读学习子代理（Organization: OrganizerAgent），2026-12-29
- 性质：**纯只读研究**。未改仓库、未改 `STATE.md`/`QUEUE.md`/门禁锁、未启动游戏、未编译、未改 `_r672_work` 任何既有文件。
- 输入：`D:\L4D2_Work\_r672_work\{logs,old_nav_cmp,out_r672,navgen2,walk_probe_archive}`、`_r671_work`/`_r670_work`/`_r669_work`/`_r668_work` 的 `out_r*` 与 `repo\reports\navgen_*`、`D:\L4D2_Work\autopilot\STATE.md`、`QUEUE.md`、`TICK.md`、`D:\L4D2_Work\repo\tool\*.py|ps1`、本机源码 `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\...`。
- 本报告所用复算脚本与中间数据（均在 `D:\L4D2_Work\_r673_study\`）：
  - `compare_nav_sections.py` → `nav_section_compare_r673.json`（按 NAV 分段字节核算）
  - `analyze_dz_edges.py` → `nav_dz_edges_r673.json`（无向中心高差 + attr/spawn_attr 分布）
  - `analyze_dz_directed.py` → `nav_dz_directed_r673.json`（有向 up/down 统计 + area642/1006 定向明细）
  - `analyze_dz_edgelevel.py` → `nav_dz_edgelevel_r673.json`（按“共享边处高差”复核）
  - `R673_学习报告_来源.json`（全部可复核来源清单）

复算命令（PowerShell，Python 3.12）：

```
python 'D:\L4D2_Work\_r673_study\compare_nav_sections.py'
python 'D:\L4D2_Work\_r673_study\analyze_dz_edges.py'
python 'D:\L4D2_Work\_r673_study\analyze_dz_directed.py'
python 'D:\L4D2_Work\_r673_study\analyze_dz_edgelevel.py'
```

---

## 0. 一页结论（先看这里）

1. **R672 六图 NAV 比 R671/R668 小 28%~33% 的原因已找到，且是单一、确定性的参数遗漏**：R672 自己写的 navgen 夹具脚本 `navgen_r672_one.ps1` 注入 `sv_pausable 0;sv_cheats 1;nav_quicksave 0;nav_generate;nav_save`，**没有带上仓库 `tool/nav_generate_map.ps1` 的 `nav_max_view_distance 2000`（裁定31-1 默认）**，于是走引擎默认 `0 → DEF_NAV_VIEW_DISTANCE = 1500u`。三条独立证据互相咬合：
   - **落盘证据**：NAV 文件末尾 4 字节 f32（`TerrorNavMesh::SaveCustomData` 写入的 `NavMaxViewDistance` 值）在 R668/R671 旧文件是 `2000.0`，在 R672 六个新文件是 `0.0`；
   - **日志证据**：navgen console 的 `NavMesh Visibility List Lengths: avg`：c1 467→346（0.741）、c2 822→611（0.743）、c3 641→481（0.750），比值 ≈ 1500/2000 = 0.75；
   - **字节证据**：c1 文件少 4,556,701 B，其中 vis 段少 4,559,370 B（**100.06%**，其余所有分段合计只有 +2,669 B）；c3 少 6,213,063 B，其中 vis 段少 6,210,347 B（**99.96%**，其余分段合计 −2,716 B）；c2 同理（99.98%）。
2. **“area1006↔area642 73u 高差假边”是规划器无向化造成的伪边，不是引擎 NAV 里的上行假边**：R672 NAV 中 642 的 14 条连接全是“高→低”下行 drop（642 z=531.09 → 邻居 z=440.03~458.03，落差 73~91u）；`1006` 根本没有指向 642 的出边，**旧 R671 NAV 的 area 640 同样入度=0**（`incoming-from []`）。R672 首轮走图在 idx=11（目标 `(-300,-800,531.09)` = area 642 中心）stall 12.1 s，是“走图规划器把单向下行边当双向 + 把目标点选在了只能跳下的上层平台”两个因素叠加。
3. **按引擎口径（共享边处高差）复核，R672 六图没有任何“上行 > 66u 的非法边”**——上行边在 (41.8, 57.1]u 仅 4/6/8 条（落点全带 `OBSTACLE_TOP` 属性，是设计上可攀爬的障碍顶），(57.1, 66] 与 >66 均为 0；所有中心差 >64u 的“上坡边”（27 条/图）都是长斜坡/楼梯区的**中心 z 近似误差**（边处高差 ≤18u）。当前**不需要为了“假边”去改六图 NAV**；建议改的是审计/规划器的口径（有向 + 边处高差）。
4. 你看到的 `area attr=536870912` = `0x20000000` = **`NAV_MESH_MOSTLY_FLAT`（“该 area 基本是平地板”）**，是 Source 标准属性位（`nav.h:94`），只被 `CNavArea::GetZDeltaAtEdgeToArea` 当“平地高程取 `m_swZ`”的快捷优化用（`nav_area.cpp:2240-2263`），不是机关、不是阻塞、和“高差假边”无关。area 642 的 attr 正是 `0x20000000`（纯 MOSTLY_FLAT）。
5. 给 R673 主代理的 city_c1 走图 / 3 BOT 拥堵建议与阈值见 §3（可执行清单）。
6. 信心指数：**本报告总评 8.3/10**；子项低于 7 分的均在 §4/§5 显式标注（玩法影响推断 6.5、642 平台实机可达性 6.0）。

---

## 1. R672 NAV 体积 / visibility 列表缩小根因复核

### 1.1 事实（可直接复核）

**(a) 文件大小与分段字节（复算脚本 `compare_nav_sections.py` 的 `calc_delta=-4`，说明分段模型只差 4 B 尾部字段，模型可信）**

| 图 | 旧 NAV（来源） | R672 NAV | 文件 Δ | vis 段字节 旧→新（占总量） | vis 条目 旧→新 | 存盘后均可见 旧→新 |
|---|---|---|---|---|---|---|
| highrise_c1 | 16,266,441 B（`_r671_work\out_r671\highrise\highrise_c1.nav`，SHA256 前 16 位 `FD0E726C28B8B4DE`，与 `_r672_work\old_nav_cmp\highrise_c1.nav` 同字节） | 11,709,740 B | −4,556,701 B（−28.01%） | 13,857,097→9,297,727（−4,559,370 B，**100.06%**） | 2,766,149→1,854,263（−911,886，−32.97%） | 419.9→280.8（−33.1%） |
| city_c1 | 16,266,431 B（`_r671_work\out_r671\city`；与 `_r670_work\out_r670\city` 同） | 11,709,740 B | −4,556,691 B（−28.01%） | —（同模板，vis 条目 2,766,147→1,854,263） | −32.97% | 同 c1 |
| highrise_c2 | 30,937,134 B（R671） | 20,592,040 B | −10,345,094 B（−33.44%） | 27,763,319→17,420,564（−10,342,755 B，**99.98%**） | 5,545,651→3,477,100（−2,068,551，−37.30%） | 632.6→396.7 |
| city_c2 | 30,937,124 B（R671） | 20,592,045 B | −10,345,079 B（−33.44%） | 27,763,309→17,420,569 | 5,545,649→3,477,101 | 632.6→396.7 |
| highrise_c3 | 20,005,063 B（R671，= `old_nav_cmp\highrise_c3.nav`） | 13,792,000 B | −6,213,063 B（−31.06%） | 17,513,166→11,302,819（−6,210,347 B，**99.96%**） | 3,497,066→2,254,999（−1,242,067，−35.52%） | 502.5→324.2 |
| city_c3 | 19,821,467 B（R670；R671 为 20,005,043 B） | 13,792,000 B | −6,029,467 B（−30.42%，对 R670） | 17,301,335→11,302,819 | 3,454,715→2,254,999 | 497.8→324.2 |
| （参考）R668 highrise_c1 | 16,174,400 B | — | — | 13,766,142 B | 2,747,966 | 417.8 |

**其余分段没有缩小，反而略增**（c1 例）：areas 6,588→6,603（+15）、隐藏点 1,513→1,513、遭遇路径 115,018→115,364、遭遇 spot refs 64,791→64,203、连接条目 25,672→25,729、固定区头 263,520→264,120 B。即**缩小的不是“内容结构”，纯粹是 visibility 列表条目变短**。

**(b) 引擎日志的 `NavMesh Visibility List Lengths`（navgen console，继承压缩之前的完整列表长度）**

| 图 | 旧轮次（`repo\reports\navgen_*.log`） | R672（`_r672_work\navgen2\*\navgen_run_*.log`） | 比值 |
|---|---|---|---|
| highrise_c1 | avg 467, max 1562（`navgen_highrise_c1_20261228-225155.log`） | avg 346, max 1144 | 0.741 |
| highrise_c2 | avg 822, max 2066（`navgen_highrise_c2_20261228-225859.log`） | avg 611, max 1470 | 0.743 |
| highrise_c3 | avg 639~641, max 1562（`navgen_highrise_c3_20261229-014253/021412.log` 等） | avg 481, max 1163 | 0.750 |
| city_c2 / city_c3 | avg 821~822（`navgen_city_c2_20261228-192327.log`）；661（`..._city_c3_20261228-193250.log`） | 611 / 481 | 0.743 / 0.728 |

（R672 的 `city_c1`、`highrise_c2`、`highrise_c3` 运行日志里几乎没有这行，但对应 NAV 的存盘数据与 highrise_c1/c2/c3 逐字节一致或只差 header bsp_size，可互相佐证。）

**(c) 参数差异（可复核原文）**

- 旧轮次统一走 `D:\L4D2_Work\repo\tool\nav_generate_map.ps1`：
  - `:543 $viewPart = "nav_max_view_distance $effectiveView;"`、`:544 ("NAV_MAX_VIEW_DISTANCE=$effectiveView")`、`:545 bindCmd = '...;nav_quicksave 0;' + $viewPart + 'nav_generate;nav_save'`、`:661 $cmdline += @('+nav_max_view_distance', "$effectiveView")`
  - 旧轮次 `repo\reports\navgen_highrise_c3_20261229-021412.log` 等均打印 `NAV_MAX_VIEW_DISTANCE=2000`。
- R672 走的是自写夹具 `D:\L4D2_Work\_r672_work\navgen_r672_one.ps1`：全文对 `nav_max_view_distance` 只在注入命令里**没有出现**（grep 只命中第 85 行 `--command 'sv_pausable 0;sv_cheats 1;nav_quicksave 0;nav_generate;nav_save' --delay 10`）；`_r672_work\logs\navgen_r672_driver2.log` 也搜不到任何 `NAV_MAX_VIEW_DISTANCE` 行。
- 源码默认：`terrornav.cpp:64 const float DEF_NAV_VIEW_DISTANCE = 1500.0;`、`:66 ConVar NavMaxViewDistance("nav_max_view_distance", "0", FCVAR_CHEAT, "Maximum range for precomputed nav mesh visibility (0 = default 1500 units)")`。

**(d) 落盘字段（最直接的一条证据）**

- 读 `old_nav_cmp\highrise_c1.nav`、`old_nav_cmp\highrise_c3.nav`、`_r668_work\out_r668\highrise\highrise_c1.nav` 的**最后 4 字节 f32 = 2000.0**；
- 读 R672 六个 NAV（含 `walk_nav_patched_highrise_c1.nav`）的**最后 4 字节 f32 = 0.0**。
- 源码对应：`terrornavfile.cpp:451-470 SaveCustomData/LoadCustomData` 把 `NavMaxViewDistance.GetFloat()` 原值写入文件尾，并在读盘时 `NavMaxViewDistance.SetValue(range)` 回灌 cvar。即**文件尾值就是“生成时 cvar 的取值”**。

**(e) 同轮几何改动很小（排除“几何大改导致可见关系变少”作为主因）**

- R671→R672 VMF 仅 +1.7 KB 左右（如 highrise_c1 11,440,740→11,442,478 B）、BSP +10.9 KB（66,659,828→66,670,696 B）；areas c1 6,588→6,603（+15，来自 R672 新增的“非 metro 安全屋下行中间台阶”）、c3 6,959→6,956（−3）。这点几何变化解释不了 −33% 的 vis 条目。
- 另外 R672 六图的 areas/隐藏点/遭遇条数与 R671 基本同一量级（见 §1.1(a)），进一步说明不是“模板换皮”。

### 1.2 机制（为什么这个参数只改 visibility 段）

`terrornav.cpp` 的 L4D2 可见性分析（`PostCustomAnalysis` 段，`TerrorNavArea::CustomAnalysis` 内）：
- `:1775-1781 float radius = NavMaxViewDistance.GetFloat(); if (radius <= 0) radius = DEF_NAV_VIEW_DISTANCE; TheNavMesh->ForAllAreasInRadius(collector, GetCenter(), radius);` —— 先在半径内收集候选 area；
- `:1485-1492 ComputeVisibility(...)`：当 `NavMaxViewDistance > 0.00001f` 且 `distanceSq > Sqr(NavMaxViewDistance)` 时直接判 `NOT_VISIBLE`（`0` 时不做这条额外距离剪枝，但候选已受 `radius=1500` 限制）；
- 结果写入每个 area 的 vis 列表（每条 5 B：area 序号 u32 + 类型 u8），随后做继承/增量压缩（`:4773-4807`，`nav_max_vis_delta_list_length` 默认 64，`terrornav.cpp:79`），再 `:4807 Msg("NavMesh Visibility List Lengths: ...")`。
- 所以改“半径”只影响 vis 段字节，`areas/conn/hiding/encounter` 都不动 —— 与 §1.1(a) 的字节分解完全一致。

### 1.3 事实 / 推断 / 不确定项（明确区分）

| 级别 | 内容 |
|---|---|
| **事实（有直接证据）** | ① 六图 R672 NAV 文件尾 f32=0.0、旧文件=2000.0；② R672 注入命令无 `nav_max_view_distance`、旧脚本有且打印 2000；③ 缩小字节 ≈ vis 段减少字节（99.96%~100.06%）；④ 引擎日志 avg 可见列表长比值 0.741/0.743/0.750；⑤ areas/隐藏点/遭遇/连接数基本不变；⑥ 几何改动仅 KB 级（VMF +1.7KB 左右） |
| **强推断（证据链一致，但属推断）** | 因果链“缺 `nav_max_view_distance 2000` → cvar=0 → radius=1500 → vis 候选半径缩 25% → vis 条目/文件字节缩 ≈25~33%”。比值 0.75 与半径比 1500/2000 的吻合、以及落盘 f32=0.0，三者构成闭环；但**未做“同图同 BSP 重生成 2000 vs 0”的 A/B 实测**（如果要 100% 实证，可在 R673 里对 city_c1 做一次 `nav_max_view_distance 2000` 重生成对照，预期 avg 回到 ~467、文件回到 ~16.27 MB）。 |
| **不确定项** | ① R672 当时是遗漏还是刻意“省体积”——仓内无文字说明，只能确认脚本里没写；② 1500 半径（相对 2000）对“导演生成感染者/僵尸视野/SurvivorBot 远距离物品可见性”的实际玩法影响未做实测（见 §1.5 影响评估，标注为推断）；③ 我们按“固定半径内面积∝半径²、在平层平面每面积可见数 ∝ r”的直觉去对照比值，属定性，不构成精确公式。 |

### 1.4 为什么不用“重新生成全部六图”当成无脑修法（给 R673 主代理的裁定输入）

- 若 R673 只是做审计 + 走图/拥堵（不改几何），**可以不动这六套 R672 NAV**（R672 的 nav audit / reachability / 112 件拾取 / 走图 / console 全过）。但需在报告里写明：**R672 NAV 的 visibility 半径是 1500（文件尾 f32=0.0），与 R671/R668（2000）不同口径**；后续任何“NAV 对比/审计/体积回归”都要先声明口径，不然会把 28%~33% 的体积差误读为缺陷。
- 若 R673 因修别的东西**要重建任何一张 highrise/city 的 NAV**（例如改 VMF / 改台阶 / 重新 navgen）→ **必须把 `nav_max_view_distance 2000` 带回去**（走 `repo/tool/nav_generate_map.ps1`，或给 `navgen_r672_one.ps1` 的 `--command` 前面补 `nav_max_view_distance 2000;`，或在启动参数加 `+nav_max_view_distance 2000`）。
- 建议顺手加一条**低成本审计守卫**：在 `nav_audit` 输出里新增一项 `max_view_distance`（读 NAV 最后 4 字节 f32），期望 `2000.0`；若为 `0.0` 就打 WARN 并把“visibility radius=1500”写进报告，避免以后再“为什么变小了”反复考古。

### 1.5 visibility 列表在 L4D2 里被谁用（决定“缩了有什么后果”）

源码调用点（`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server`）：
- 导演选感染者出生点：`director.cpp:5988` `if (area->IsPotentiallyVisibleToSurvivorTeam(team)) continue;`（`terrornav.cpp:4420` 用本区 visibility 判断）。→ vis 变短意味着 1500~2000u 区段里“被判为幸存者潜在可见”的 area 变少，这部分 area 更可能被选为感染者出生点。
- 僵尸步兵视野：`zombiebotvision.cpp:124-125` 起用 `ForAllCompletelyVisibleAreas` 并以 200u 内“不信任 nav visibility、改用射线”兜底；`zombiebotvision.cpp:112` 用 `IsPotentiallyVisible( target, false )`。
- 幸存者 Bot：`survivorbot.cpp:1385` 用 `ForAllCompletelyVisibleAreas` 找“exposed”格（躲藏/站位评估）；`survivorattack.cpp:470` 用 `IsPotentiallyVisible`；`survivorbot.cpp:2473` 用 `ForAllVisibleAreas`（wander 候选）。
- 运行时也能改半径：`nav_select_view_distance`（`terrornav.cpp:5798-5815`，读取 `NavMaxViewDistance.GetFloat()`，0 时会用 0 半径——注意这是**玩家用命令时的行为**，与生成时不同）；读盘时 `LoadCustomData` 还会把文件尾的值回灌 cvar（`terrornavfile.cpp:470`）。

**推断（信心 6.5/10，标注 <7）**：1500 相对 2000 会让“远距离（1500~2000u）潜在可见”判定变松——感染者可能被放在离幸存者稍近、但仍在狙击视线内的位置；也会让部分依赖 nav visibility 的 Bot 判断（找物品/找 hidden spot/wander）在 1500~2000u 区段“看不见”。**没有实测证据**（R672 六图 console all_pass、walk 71/71、pickup 112/112 都通过，说明没有功能性崩坏）；若要结论性判断，需要 A/B 实测（重生成 2000 版 NAV 后跑同一套 walk/console 指标对比）。

---

## 2. L4D2 nav 属性位与高差邻接边（|dz|>40u）的引擎语义

### 2.1 `attr=536870912` 是什么

- `536870912 = 0x20000000 = NAV_MESH_MOSTLY_FLAT`：`nav.h:94` 注释 “The area is mostly a flat floor”。
- 完整 `NavAttributeType`（`nav.h:68-99`，只列与本次相关的）：
  - `NAV_MESH_CROUCH 0x1`（须蹲） / `JUMP 0x2`（生成期用）/ `PRECISE 0x4` / `NO_JUMP 0x8` / `STOP 0x10` / `RUN 0x20` / `WALK 0x40` / `AVOID 0x80` / `TRANSIENT 0x100` / `DONT_HIDE 0x200` / `STAND 0x400` / `NO_HOSTAGES 0x800`
  - `NAV_MESH_STAIRS 0x1000`（“楼梯，不要尝试攀/跳，直接走上去”）/ `NO_MERGE 0x2000` / `OBSTACLE_TOP 0x4000`（“障碍物顶部的攀爬落点”）/ `CLIFF 0x8000`（“邻近 ≥CliffHeight=300 的落差”）
  - `NAV_MESH_FLOW_BLOCKED 0x08000000` / `OUTSIDE_WORLD 0x10000000` / `MOSTLY_FLAT 0x20000000` / `HAS_ELEVATOR 0x40000000` / `NAV_BLOCKER 0x80000000`
  - `NAV_MESH_SAVED_ATTRIBUTES` 不保存 `FLOW_BLOCKED|NAV_BLOCKER|OUTSIDE_WORLD`（这三个是运行时派生位，`nav.h:98`）。
- `MOSTLY_FLAT` 的引擎用法：**只在 `CNavArea::GetZDeltaAtEdgeToArea`（`nav_area.cpp:2240-2263`）里做“平地就取 `m_swZ` 差”的近似**（两区都平：`area.m_swZ - m_swZ`；只一方平：用对方中心或 `m_swZ`；都不平：走 `GetClosestPointOnArea` 的平面）。设位点在 `nav_area.cpp:331/335, 369/373, 413/417, 985/989, 1452/1456, 1824/1828, 3659/3663`（`UpdateStaticAttributes`/`SetAttributes` 等重算时对“四角 z 差 ≤ 某阈值”者置位）。**它不表示阻塞、不表示机关、不改变通行性。**
- 容易混淆的另一个字段：L4D2 的 NAV 在 `attr` 之外还有独立的 `spawn_attr`（“TERROR” 生成属性：CHECKPOINT/ RESCUE_CLOSET/ ...），`nav_prune_orphans.read_nav_struct` 与 `nav_parser` 都单独读它。R672 六图 c1 的 `spawn_attr` 统计见 `nav_dz_edges_r673.json`。
- 实证：**R672 highrise_c1 的 area 642 = `attr 0x20000000`（纯 MOSTLY_FLAT）、`center=(-300,-800,531.09)`、size 300×150**；c1 全图 attr 分布（`nav_dz_edges_r673.json`）：`0`（无属性）3,888、纯 `MOSTLY_FLAT(536870912)` 2,083、`CLIFF|MOSTLY_FLAT` 332、`CLIFF` 119、`NO_MERGE` 81、`STAIRS` 49、`CROUCH|MOSTLY_FLAT` 18、`NO_MERGE|OBSTACLE_TOP|MOSTLY_FLAT` 16 …；`spawn_attr`：`0` 6,600、`65536` 2、`10240` 1。可见 MOSTLY_FLAT 是很常见的平地属性，“area642 attr=536870912”只是“平地板”的一条普通属性，不是异常位，更不是机关/阻塞。

### 2.2 高差邻接边的引擎语义（常量、生成、单向性、谁在用）

**关键常量**（L4D2 为 `INFESTED_DLL` 构建：`game\client\client_infested.vpc:17 $PreprocessorDefinitions ... INFESTED_DLL ...`）：
- `nav.h:22/28`：`StepHeight` 默认 18.0，`#ifdef INFESTED_DLL` 时为 **24.0**（L4D2 用 24）
- `nav.h:23 JumpHeight = 41.8`（起跳可上）；`nav.h:24 JumpCrouchHeight = 64.0`（蹲跳可上）
- `nav.h:35 DeathDrop = 400.0`（TERROR 抬到 400：僵尸不摔伤）；`nav.h:36 ClimbUpHeight = 200.0`（生成期检查“能否爬上去”的高度上限）；`nav.h:37 CliffHeight = 300.0`
- `nav_area.cpp:830 MAX_CONNECTION_Z_GAP = 180.0f`，`ConnectTo` 在 `:831` 拒绝任何一侧 z 差 >180 的连边。
- L4D2 流量图阈值为独立 cvar：`terrornav.cpp:84-85` `nav_flow_max_survivor_drop_height=240`、`nav_flow_max_survivor_climb_height=66`。

**自动生成为什么会留下高差连接（四种来源）**：
1. **“抬升 200u 找台阶/翻越点”**：`nav_generate.cpp:1730-1781 testStitchConnection` —— 对相邻 node 从 `StepHeight` 起以 25u 步长把 hull 一直抬到 `ClimbUpHeight=200` 做 trace，任一高度可无阻过 → 判定可连。它本意是给“障碍顶/可攀爬点”用，但**判定只看 hull 是否放得下，不看玩家是否踩得到**；因此会生成 18~200u 的“上行边”。
2. **单向跳下 drop**：`nav_generate.cpp:495-585 findJumpDownArea / testJumpDown` —— 落差满足 `> JumpCrouchHeight(64) 且 < DeathDrop(400)`、往下有落点空间、且 line-of-sight 通过时，从高区向低区加一条**单向**连接（低区不会反向加）。
3. **障碍顶面积**：`CreateObstacleTopAreas` / `RaiseAreasWithInternalObstacles` 把可攀爬的障碍物顶建成独立 area 并标 `NAV_MESH_OBSTACLE_TOP`，其与地面之间的上行边就是来源 1 生成的（例：highrise_c1 的 4 条 edge-dz 42~44u 上行边，落点 attr 全为 `0x20006000` = MOSTLY_FLAT|NO_MERGE|OBSTACLE_TOP 或 `0x6000`）。
4. **楼梯/斜坡不设防**：`nav_generate.cpp:2286-2308 FixConnections` 把连到楼梯上的连接“以楼梯中心重连”，楼梯的 z 变化不会被阈值剪；斜坡 area 的**中心 z 是可以合法相差几十 u 的**（因为 area 长、坡跨整块）。

**单向性是 NAV 格式自带**：每区存 4 个方向列表（`nav_file.cpp:245-250` 写 `m_connect[d]` 计数 + 区序号列表；不再存 portal 几何，portal 在 `nav_file.cpp:729-730` load 时计算）。所以“高区有 ↓ 低区、低区没有 ↑ 高区”是正常、合法的。

**navigator / Bot 怎么处理**：
- **Survivor flow（导演/进攻性推进用）**：`terrornav.cpp:3156-3163` 只收**双向**连接（`adjArea->IsConnected(area, NUM_DIRECTIONS)`，且跳过 `NAV_PLAYERCLIP`）；`:3177-3212` 在 `INCREASING_TOWARD_GOAL` 时，按 `nav_flow_max_survivor_climb_height=66` / `drop_height=240` 剔除“太高的上行 / 太深的下行”；`:3199` 用 `GetZDeltaAtEdgeToArea` 做精确再判。**后果**：单向 drop 边不参与 survivor flow 指路；>66 的上行边也不参与。
- **NextBot Path（SurvivorBot/ZombieBot 的实际寻路）**：构图阶段按 area 连接走（`nextbotpath.cpp`），**不以“bot 爬不爬得上”作为筛边条件**，只用 `closeTo.z − closeFrom.z` 区分段类型：`nextbotpath.cpp:52` 取 `mover->GetStepHeight()`（PlayerLocomotion 18 / Zombie 18）；`:286-302` 若 `closeTo.z − closeFrom.z > stepHeight` 标 **`CLIMB_UP`**；下降超过 step 走 `DROP_DOWN`（`:145-149`）。能否执行看 follow 阶段：`nextbotpathfollow.cpp:1200-1216` 对 `CLIMB_UP` 调 `mover->ClimbUpToLedge(...)`，可攀高度受 `ceilingFraction * mover->GetMaxJumpHeight()` 限制（`:1268-1291`）；`nextbotpathfollow.cpp:703` 直接用 `next.pos.z − feet.z > GetMaxJumpHeight()` 判“太高”；`nextbotpathfollow.cpp:582` 的 `IsPotentiallyTraversable` 只用于直线抄近路时。**PlayerLocomotion：Step 18 / MaxJumpHeight 57 / DeathDrop 200**（`nextbotplayerlocomotion.h:132-146`）→ **SurvivorBot 能“爬上去”的实际上限约 57u**；>57u 的上行边 bot 爬不上去（会走不下去/停滞）。
  - **ZombieBot：Step 18 / MaxJumpHeight 180 / DeathDrop 200**（`zombiebotlocomotion.h:214-229`），并有一整套 `ACT_TERROR_CLIMB_24...168` 动画（`zombiebotlocomotion.cpp:1221-1287`）→ **感染者能爬/跨到 180u**，这正是 `MAX_CONNECTION_Z_GAP = 180` 的来历。**因此 180u 以内的上行边对感染者不是“假边”，对幸存者 Bot 才是**。
- 汇总“谁能上多少”：跨步（无障碍）≤24（L4D2 StepHeight）；跳上 ≤41.8；蹲跳上 ≤64；Survivor flow 认 ≤66；SurvivorBot 爬 ≤57；感染者 ≤180；下降存活：人类 200 内无伤（`DeathDrop=400` 是“必死”线），survivor flow 认 ≤240。

### 2.3 R672 六图实测：中心差口径 vs 边处高差口径

| 图 | 有向连接 | 中心差 up>41.8 | 中心差 up>64 | 中心差 down<−64 | **边处高差** up>41.8 | **边处** up>57.1 | **边处 up>66** | 边处 down>64 | 边处 down>400 | 中心 |dz|>40 但边处 ≤40（误杀） |
|---|---|---|---|---|---|---|---|---|---|
| highrise_c1 | 25,729 | 37 | 27 | 319 | 4（42~44u） | 0 | **0** | 301 | 0 | 68 |
| highrise_c2 | 35,600 | 40 | 27 | 361 | 6 | 0 | **0** | 341 | 0 | 68 |
| highrise_c3 | 28,390 | 42 | 27 | 338 | 8 | 0 | **0** | 315 | 0 | 68 |
| city_c1 | 25,729 | 37 | 27 | 319 | 4 | 0 | **0** | 301 | 0 | 68 |
| city_c2 | 35,600 | 40 | 27 | 361 | 6 | 0 | **0** | 341 | 0 | 68 |
| city_c3 | 28,390 | 42 | 27 | 338 | 8 | 0 | **0** | 315 | 0 | 68 |

（表来自 `nav_dz_directed_r673.json` 与 `nav_dz_edgelevel_r673.json`；city 与 highrise 是同一模板，数字一致。）

**要点**：
- 以引擎口径（共享边处双侧高差，四角双线性估算 `zB−zA`）看：**上行边没有 >57u 的**（>41.8~57.1 的 4/6/8 条落点都带 OBSTACLE_TOP，属设计可攀爬），**没有任何“引擎算法会漏滤的 >66u 上行边”**。
- 中心差口径的 27 条“up>64”全部是长斜坡/楼梯：如 `13442→13441 z 3740.81→3812.52`（面积 100×300，边处高差 ≤18），中心差不代表边处高差。
- 中心差口径 `|dz|>40` 还会**误杀 68 条合法连接**（中心差 >40 但边处 ≤40，多为斜坡/长 area 的临界边）。R672 走图最终通过，是因为它只是“少了一些斜坡捷径”，并未断链；但**在坡道/楼梯密集的图上做走图路由时，中心差过滤有把最优路线剪长的风险**。
- 高区→低区的 drop 边（边处 −64~−240：301/341/315 条）是引擎设计内的合法单向边；`down>400` 为 0。

### 2.4 area 642 / 1006 的定向事实（回答“73u 假边”）

- R672 highrise_c1 `area 642`：z=531.09、attr=0x20000000、size 300×150、**出边 14 条全指向低区**（北→1543/1160/3571/2482/3562 z≈458；东→514 z=440.03 dz −91.06；南→…；西→1006 z=458.03 dz −73.06）；**全图没有任何 area 指向 642（入度 0）**。
- 旧 R671 highrise_c1 `area 640`（同一几何位置 (−300,−800,531.1)）：`incoming-from []`、`n_in 0`、邻区 z 同 440.03~458.03 → **R671 也是同样的单向 drop 结构**，不是 R672 新产生的。
- R672 首轮走图 stall 证据（`_r672_work\walk_probe_archive\run1_stall_walk_r672_highrise_c1.json`）：`reason=stall reached=11/66`，`WALK_CMD idx=11 kind=area x=-300 y=-800 z=531.09`（正是 642 中心）；stall 时位置 `x=-306.53 y=-893.108 z=458.031 area=1543`（642 北侧低层邻居）。
- 因此：**“1006↔642 73u”是 `make_walk_waypoints_r672.py` 把有向连接做无向化（`adj[a].add(nid); adj[nid].add(a["id"])`）后凭空补出的反向边**，引擎 NAV 本身没有这条上行边。R672 用 `|dz|>40` 过滤后（71 wp）通过。
- 附：全图 `in-degree=0 且 out>0` 的 area 有 **14/6,603**（0.21%），包括 642（z531.1）、153/156（z624）、817/1040（z505.9）、2112/2115/2124（z2759.8）等 —— 这类“只能往下走”的高平台/null 顶，以后做“全图可达性”判定时应与主分量连通性分开看（是否“设计上只可跳下”需实机确认）。

### 2.5 规划器过滤 vs 改 NAV 文件：风险对照（给主代理裁定用）

| 方案 | 做法 | 优点 | 风险 / 代价 |
|---|---|---|---|
| **A. 只改规划器（推荐，当前足够）** | 走图/审计改用**有向图 + 边处高差**：上行只取 `edge_dz ≤ 18`（或按“允许跳/攀”分档 ≤57.1 并在报告声明）；下行按需取（可先取 `|edge_dz| ≤ 66~240` 的 drop 若希望路线含跳下，或只取 `≤18` 做纯步行）；禁止再用中心 z 近似 | 零文件改动、零游戏风险、可复算（脚本已在 `_r673_study`） | 只影响我们自己的路由；引擎里若真有 >66u 上行边它仍会在（**本六图实测为 0**，所以当前无漏网）；中心差误杀 68 条会造成“路线偏保守/偏长” |
| **B. 直接改 NAV 文件** | 仅从“低区”的那条方向列表里删掉指向高区的条目（高区→低区的 drop 保留，变成合法单向 drop） | 能从根上改掉引擎路径看到的“假上行边”（适用于感染者能爬、幸存者 Bot 爬不上的 57.1~180u 上行边） | ① 必须保持 area 顺序/数量不变（vis 条目按 area **序号**索引，`nav_file.cpp` 写明 subversion 14 起是“offset into nav areas”，删/移 area 会让 vis 全错）；② 只改连接列表长度会改变文件长度（对 nav 校验是允许的，但 `header.bsp_size` 必须与 BSP 一致）；③ portal 在 load 时由 `ComputePortal` 生成，删边不影响几何，但删错边会让对应 portal 无配对 → 可达性指标下降，需重跑 `nav_audit`/`nav_reachability`/走图/console 四件；④ 下一轮 navgen 会把手工改动**覆盖**（回归）→ 必须做成生成后处理工具（幂等、带审计断言）；⑤ 别删 642 的下行边（那是合法 drop）；⑥ VPK 要重打包（450 MB 级，有 sha 影响） |
| **C. 改生成器几何** | 改 VMF：把“可被抬升 trace 通过”的坎改成实墙/加 railing 碰撞体，或调整 nav 生成设置 | 根治 navgen 重现 | 动 VMF → 动 BSP/烘焙/全链（R672 的 6 图重建耗时很长）；可能改变其他 area 的 topo；只在真的有 57.1~180u 上行边且影响玩法时才值得 |
| **D. 运行时 `func_nav_blocker`** | 加实体按 TEAM_SURVIVOR 屏蔽低区 area 的上行 | 不改 NAV | 会整格屏蔽（连正常通行/感染者路径都受影响），且要改 VMF 重建；不推荐 |

**结论（对 R673 的判定输入）**：以现有六图证据，**不需要“修 NAV”**；只需要把审计/走图规划器从“无向 + 中心 z”改成“有向 + 边处高差”，并在审计报告里把 >40 的边分类打印（legit drop / ramp / climbable-obstacle-top / 需关注）。

---

## 3. 给 R673 主代理：city_c1 走图与 3 BOT 拥堵测试 —— 只读建议清单与验收阈值

### 3.1 city_c1 整关走图（复刻 R672 highrise_c1 模板）

**A. 前置检查（做之前先过）**
1. 先读 `console.log` 确认上一轮无报错（用户硬性偏好：跑自动测试前必须先读 console.log 确认无报错再开始键控）；清理/归档旧 console。
2. 同一时刻只允许一个 `left4dead2.exe`（R672 probe `:181` 已做进程检测）。
3. 目标：`_r672_work\out_r672\city\city_c1.{bsp,vmf,nav}`（nav 11,709,740 B，bsp_size=66,668,380）。不要使用 `_r672_work` 里任何既有文件做写目标——只读复制到 `_r673_work`。
4. 探针地图：`_r673_walk`（**换名**，勿复用 `_r672_walk`）。把 `city_c1.bsp` 拷成 `_r673_walk.bsp`、`city_c1.nav` 拷成 `_r673_walk.nav`；注入 `logic_script`（`vscripts` 指向新 nut）后 BSP 字节会变 → 必须用 `repo\tool\r512_nav_patch_bspsize.mjs --nav ... --bsp ... --out ...` 重新对齐 NAV 头 bsp_size（R672 `r672_walk_probe.py:197-214` 的标准流程；`r512_nav_patch_bspsize.mjs` 只改 offset 12 的 4 字节并回读校验）。
5. VScript 文件放 `L4D\left4dead2\scripts\vscripts\`，跑完归档并清走，保持游戏目录 pristine（R672 `:279-280` archive_if_exists 做法）。

**B. 走图规划器要改的三点（R673 的“扩面”重点）**
1. **有向图**：对每条 NAV 有向连接 `a→b` 单独判断，不再 `adj[nid].add(a)` 反向补边（这是 R672 首轮 stall 的根因，见 §2.4）。
2. **用边处高差替代中心 z**：
   - 纯步行路线：只保留 `edge_dz ≤ 18`（L4D2 StepHeight=24 内，保守取 18）与 `|edge_dz| ≤ 18` 下行；
   - 若想覆盖“可跳下”的路线（可选加测）：额外允许下行 `edge_dz ∈ [−240, −18)`（survivor flow 的 drop 上限 240），但把它在 waypoint 里标成 `drop` 类，不与步行混为一谈；
   - 上行 `> 18` 一律不进“纯步行”图；如要看“Bot 能跳上的路”，上限只能给到 57.1（SurvivorBot GetMaxJumpHeight=57），且要标 `climb`；
   - 计算 edge dz 的实现参考 `_r673_study\analyze_dz_edgelevel.py`（四角双线性 `z_at()` + 包围盒最近点）。
3. **起终点与“必经门”**：起点 = 起点安全屋 area（门内），终点 = 终点救援安全屋 area（门内）；把 `door_start` / `door_end` 两个门作为必须命中的 waypoint `kind=door_start_cross` / `door_end_cross`（R672 的 parse 验收就是看这两项 true）。门改名必须按 x/y 相对原点定位改（R672 注释：线性扫描对索引敏感 → 改名后索引会移位）。

**C. 走图验收阈值（建议写进 R673 验收 JSON；基线来自 R672 highrise_c1 实测）**

| 项 | R672 highrise_c1 实测（基线） | R673 city_c1 建议阈值 |
|---|---|---|
| 到达 waypoint | 71/71（path_areas 69，含 2 个 door 事件） | **100%**（`reached == total`），`door_start_cross`、`door_end_cross` 均 true |
| 结束条件 | `reason=reached_safehouse`，`cheat=0`，`script_errors=[]`，reached_kinds 含 door 事件 | 同（`reason` 必须 `reached_safehouse`；否则 FAIL） |
| stall / teleport | 0 stall_warn、0 teleports | **stall_warn=0**、teleports=0、`script_errors=0` |
| 总耗时 | 45.2 s（71 wp，≈0.637 s/wp） | ≤ **1.5×** 同 wp 数基线（≈0.95 s/wp）；建议同时给绝对上限 95 s |
| 单 wp 用时 | R672 日志中位约 0.5~1 s 量级（可回查 `walk_r672_highrise_c1_positions.log`） | 中位 ≤ 3.0 s，P95 ≤ 12 s，最大 ≤ 20 s（超过即人工看是否卡点，而非放宽阈值） |
| 到位判定 | 模板 `dxy ≤ 48`（`r672_walk_probe.nut.tmpl:380-381`） | 沿用 dxy ≤ 48，**新增 `|bot.z − wp.z| ≤ 40`**（防多层楼“水平到位但垂直在上/下层”误判） |
| 生存 / 干扰 | `alive_after=true`，`infected_killed=0` | host 存活；`infected_killed ≤ 2`（建议仍锁死 director 刷怪，避免偶发死亡） |
| 路线长度对照 | highrise_c1 waypoint 71、path_areas 69 | city_c1 与 highrise_c1 同源模板 → **wp 数应在 60~85 区间**；若 >100 检查是否因中心差误杀绕远 |

**D. 失败诊断顺序（避免“调阈值硬过”）**
1. stall 点 → 查该 waypoint 的 area：是否 `入度=0`（只能跳下的平台，如 642）→ 说明选错了目标；是否跨层（中心差大但边处小，是坡道）→ 说明仍在使用中心差过滤；是否门另一侧（门未开）。
2. 如果 `door_*_cross` 未 true → 看 `door_opens` 长度是否 ≥2、门 state（R672 要求 `len(door_opens)>=2`，见 `r672_walk_probe.py:284-290`）。
3. 如果 console 有 `script error` → 先停，不要重试。

### 3.2 3 BOT 窄门/车道拥堵压力测试（新增项，项目无先例可循——下面为建议）

**A. 场景选择（先在 NAV 上算宽度，不凭感觉）**
- 候选标准：门洞/门框宽 ≤ 96u；或某 area 的短边 ≤ 100u 且是必经通道（如在 city_c1 走图路线上 ≥1 处）；优先“起点安全屋门”或“中途窄走廊/楼梯口”（R672 走图已标识 `door_start` 坐标 `(-1161.86,-688.58,492.67)`、`door_end (3667.38,-65.20,492.67)`）。
- 用走图 waypoint 路线（§3.1 的有向最短路）挑“从起点起 20%~60% 路程”的窄处，避免刚出安全屋就全堵（会掩盖问题）。

**B. 场景脚本（VScript，沿用 R672 的 `CommandABot` 机制）**
1. 同图 `_r673_walk` 探针，`vscriptents`/上局同法，`bot_squad=3`（3 BOT + host，4 名幸存者）。
2. 3 个 BOT 初始放在门同一侧的同一 area 内（错开 40~60u），依次向门另一侧同一个目标点（门外 100~150u 处的 waypoint，**不是门下**）下 `CommandABot(MoveTo)`；每 0.5 s 采样 3 个 bot 的 pos/area/速度，写入 `R673_CONG_POS` 行（R672 有 `R672_WALK_POS` 先例）。
3. 每 1.0 s 检查：同目标是否 deadlock（两 bot 间距 <32u 且 5 s 内位移均 <10u）；单 bot 无位移 >12 s 记 `STALL_WARN` 并 `recmd_stall`（R672 的 4.0 s recmd / 12.0 s warn / 35.0 s 判死阈值，见 `nut.tmpl:400-413`）。
4. 不启用任何感染者/不被杀；`sv_cheats` 只用于 `CommandABot` 与 `director` 锁（`cheat=0` 记录沿用 R672 的用法：只有“没开作弊”才记 0）。

**C. 拥堵验收阈值（建议）**

| 指标 | 建议阈值 | 说明 |
|---|---|---|
| 3 BOT 全部通过 | **3/3** 到达目标 area（外加 host 可不动） | 一次尝试内完成，不允许“重开一局算过” |
| 首个 BOT 过门时间 | ≤ 20 s（从首次下令起） | 单 BOT 无拥堵参考 ≤ 10 s |
| 3 个全过总耗时 | ≤ 45 s（若超过 60 s 判 FAIL） | 比单 BOT 留 4 倍余量，但别无限等 |
| `STALL_WARN`（>12 s 无位移） | 总次数 **≤ 1**，且该 bot 后续自动脱困 | 0 次最佳 |
| `reason=stall`（>35 s） | **0** | 出现即 FAIL |
| `recmd_stall` | 每 BOT ≤ 3 次 | 反映反复重下命令仍不走 |
| 互锁（两 BOT 挤在一起 ≥5 s） | ≤ 1 次 | 超过说明门/转角容错差 |
| bot 掉出 NAV（area 连续 1 s 为 null） | 0 | 记录位置便于复查 |
| 3 BOT + host 存活 | 4/4 | 除测试设置外无死亡 |
| 门通过判定 | 门两侧的 cross 事件均有 | 与走图同口径 |

**D. 失败归因（区分“NAV 不通”与“BOT 不听话”）**
- R275 的历史做法（`repo\tool\r275_maze_alone_bot.py` 头注）值得复用：同局打印 `BuildPath`/nav area 可达性；若 NAV 连通但 BOT 不走 → 是“BOT 不听话/目标点问题”；若 NAV 本身不连通 → 是几何/NAV 问题。
- 注：本机 vscript 对 NextBot Path 的 introspection 有限（R275 是把“坡脚栅格 NAV area”与“BuildPath”一起记），建议沿用同一手法，不要试图在 VScript 里改 Bot 路径。

**E. 不要做的事**
- 不要改正式 `city_c1.{bsp,nav,vmf}`、不要重新打包 VPK、不要改 `_r672_work` 任何文件；
- 不要为了过阈值把 `dxy ≤ 48` 放大或删掉 stall 日志；
- 不要把 3 BOT 的耗时跟 1 BOT 的 45.2 s 直接对比当“正常”（拥堵测试单独定阈值，见上表）。

---

## 4. 不确定项（诚实清单）

1. **“1500 半径对玩法有无负面”**：未做 A/B，只有源码调用点推断 → 信心 6.5/10（见 §1.5，<7 标注）。
2. **area 642 现实里是怎么到达的**：NAV 里它入度 0（只能从 642 跳下）；但它是 z=531 的平顶（300×150），现实可能是“屋顶/装饰平台/只能跳下去”，也可能是 navgen 漏了一条上来的楼梯/梯子（六图无 ladder，ladder 统计=0）。需要实机看一眼（R673 主代理若有时间）→ 信心 6.0/10（<7 标注）。
3. **边处高差的估算精度**：我用四角双线性近似 `GetZ`；引擎对 MOSTLY_FLAT 用 `m_swZ` 差、对非平用 `GetClosestPointOnArea` 平面，可能差几 u。因为“最近邻的 >41.8 上行边最高只有 44.0u、>64 一条都没有”，离 57/66 阈值尚有 13~22u 余量，结论对这点误差稳健 → 信心 8.5/10。
4. **R672 当时是否有意省略 `nav_max_view_distance`**：无文字记录可证 → 只能表述为“脚本里没有、文件尾值为 0” → 信心 9/10（对此事实）；对“故意/无意”不作断言。
5. **新阈值（3 BOT 拥堵）没有历史基线**：本项目无 congestion 先例（全盘搜 `*congest*` 无结果），阈值是按 R672 walk 的 recmd/warn/kill 节奏线性外推 → 信心 6.8/10（<7，要实跑一轮后再校准）。

---

## 5. 信心指数（总评 8.3/10，逐项标注 <7）

| 子项 | 信心 | 说明 |
|---|---|---|
| R672 NAV 缩小根因 = 缺 `nav_max_view_distance 2000`（→0→1500） | **9.2** | 文件尾 f32、日志比值 0.75、字节归因 99.96~100.06% 三线闭环 |
| “1006↔642 73u”是规划器无向化伪边、非 NAV 上行假边 | **8.8** | 新旧两版 NAV 的 area 定向出/入边直接解析 + run1 stall 日志 |
| 六图无 >66u 上行边（边处高差口径） | 8.5 | 依赖四角双线性估算；阈值余量 13~22u |
| attr=536870912 = MOSTLY_FLAT 的语义与用途 | 9.0 | 源码 nav.h:94、nav_area.cpp:2240-2263 |
| 高差边引擎语义（24/41.8/64/66/57/180/200/240/400） | 9.0 | 源码常量与调用点逐条可查 |
| 1500 半径的玩法影响（spawn/vision 变松） | **6.5（<7）** | 推断，无实测；需 A/B |
| area 642 实机可达性/设计意图 | **6.0（<7）** | 仅 NAV 拓扑可证入度 0；需实机看 |
| 3 BOT 拥堵阈值合理性 | **6.8（<7）** | 无历史基线，需实跑校准 |
| city_c1 走图阈值 | 7.5 | 基于 R672 同模板实测，wp 数区间为经验值 |