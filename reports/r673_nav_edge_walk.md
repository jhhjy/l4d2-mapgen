# R673：R672 NAV 体积缩小根因复核、六图高差邻接边审计、city_c1 单 BOT 整关走图与 3 BOT 拥堵压力报告

- 日期：2026-12-29（R673 轮，自动巡航）
- 范围：`highrise_c1/c2/c3`、`city_c1/c2/c3` 六图 NAV 只读对比与边审计；`city_c1` 实机走图（单 BOT + 3 BOT 拥堵尝试）；只读学习线。
- 性质：**只读分析与实机测试轮**；未改正式 VMF/BSP/NAV/VPK，未重编译、未重打包；仅新增报告/统计/学习记录并本地提交（不 push）。
- 统计口径：全部数字来自 `_r673_work/logs/` 机器产物与 `reports/r673_nav_edge_walk_stats.json`，来源逐项列在各节与 §6。

## 0. 用户要求 / 主代理裁定 / 子代理建议（区分口径）

- **用户要求**：完成 R673——① 只读复核 R672 NAV 体积/visibility 较 R671/R668 缩小的根因并给可复核结论；② 清点六图 `|dz|>40u` 高差邻接边并判断生成器/NAV 是否需要修；③ 至少再选 1 图做整关 BOT 走图，并尝试 3 BOT 窄门/车道拥堵压力；④ 中文报告、统计、隐私复扫、本地提交（不 push）及至少一条只读学习线。只在本机 Windows 执行、代码带中文注释、质量优先、本地提交不推送、不中途请示。
- **主代理裁定**：
  1. **NAV 缩小根因坐实为生成参数口径差异，不重建六图**：R672 自写夹具漏设 `nav_max_view_distance 2000` 导致 `cvar=0 → 默认 1500u`；只在报告披露口径，后续若因别的原因重建 highrise/city 必须显式带 `nav_max_view_distance 2000`。
  2. **不为高差边改正式 NAV 或生成器**：单向高差边全部是高→低合法 drop，双向中心高差边全部归因于连续坡面/楼梯或 `OBSTACLE_TOP` 可攀障碍顶，未解释异常为 0；问题在测试规划器“无向化 + 中心 z 近似”，本轮规划器改为有向图并保守过滤 `|dz|>40u`。
  3. **city_c1 单 BOT 整关走图判定 PASS**（71/71、0 停滞、0 传送、0 脚本错误、两扇门均实跨）；最终判据保留普通点 48u 半径，门点额外要求几何跨越门线，防止“隔门计到达”。
  4. **3 BOT 拥堵压力如实判定 FAIL（1/3 完成）**：4 次尝试均只有领跑 BOT 走完，其余卡在终点安全屋门廊/室内墙角 35s 判 stall；不放宽阈值、不改正式地图几何，列为后续项（探针改进优先，必要时再评估局部加宽/清障并全链重建）。
- **子代理建议（只读学习线 `o_000Ss1HrLcK`）**：报告已清洗本机用户路径后归档为 `reports/r673_study_nav_fake_edges.md`（295 行）。其独立复核支持根因判断（文件尾 f32、日志比值、vis 段字节占比三线闭环），并建议“审计/规划器改有向+边处高差，不改 NAV”；其 3 BOT 拥堵验收阈值（3/3 通过、stall=0）本次实跑后判定失败，阈值合理性信心 6.8/10（已标注 <7）。

## 1. R672 NAV 体积/visibility 缩小根因复核（只读）

### 1.1 直接事实（`nav_compare_r673.json` 解析新旧 NAV）

| 图 | 旧 NAV（R671）字节 | R672 字节 | Δ字节 | 文件尾 `nav_max_view_distance` 旧→新 | areas 旧→新 | visibility 条目 旧→新 | 新/旧 | 平均 vis 条目 旧→新 |
|---|---:|---:|---:|---|---|---|---:|---|
| highrise_c1 | 16,266,441 | 11,709,740 | −4,556,701 | 2000.0 → 0.0 | 6,588→6,603 | 2,766,149→1,854,263 | 0.6703 | 419.877→280.821 |
| highrise_c2 | 30,937,134 | 20,592,040 | −10,345,094 | 2000.0 → 0.0 | 8,766→8,766 | 5,545,651→3,477,100 | 0.6270 | 632.632→396.658 |
| highrise_c3 | 20,005,063 | 13,792,000 | −6,213,063 | 2000.0 → 0.0 | 6,959→6,956 | 3,497,066→2,254,999 | 0.6448 | 502.524→324.180 |
| city_c1 | 16,266,431 | 11,709,740 | −4,556,691 | 2000.0 → 0.0 | 6,588→6,603 | 2,766,147→1,854,263 | 0.6703 | 419.877→280.821 |
| city_c2 | 30,937,124 | 20,592,045 | −10,345,079 | 2000.0 → 0.0 | 8,766→8,766 | 5,545,649→3,477,101 | 0.6270 | 632.632→396.658 |
| city_c3 | 20,005,043 | 13,792,000 | −6,213,043 | 2000.0 → 0.0 | 6,959→6,956 | 3,497,062→2,254,999 | 0.6448 | 502.524→324.180 |

### 1.2 根因链（参数遗漏，不是 NAV 损坏）

1. **脚本口径**：旧轮统一走 `repo/tool/nav_generate_map.ps1`，默认 `NavMaxViewDistance=2000` 并拼进注入命令与启动参数（`:537-545`、`:661`，日志打印 `NAV_MAX_VIEW_DISTANCE=2000`）；R672 自写夹具 `_r672_work/navgen_r672_one.ps1:85` 的注入命令是 `sv_pausable 0;sv_cheats 1;nav_quicksave 0;nav_generate;nav_save`，**没有设置 `nav_max_view_distance`**。
2. **引擎默认**：`game/server/terror/terrornav.cpp:64-66` 中 `nav_max_view_distance` 默认 `0`，表示 `DEF_NAV_VIEW_DISTANCE = 1500.0`；`:1775-1781` 在 `radius <= 0` 时改用 1500u 候选半径。
3. **落盘证据**：`terrornavfile.cpp:451-470` 把 `NavMaxViewDistance.GetFloat()` 原值写到 NAV 文件尾并在读盘时回灌；六图旧文件尾 f32=`2000.0`、新文件尾 f32=`0.0`（上表）。
4. **结构与字节证据**：areas、hiding spots（c1 1,513→1,513）、encounters、conn 条目、固定区头均基本不变，只有 visibility 段显著变短。学习线 `compare_nav_sections.py` 核算：c1 少 4,556,701 B 中 vis 段少 4,559,370 B（**100.06%**）；c2 vis 段占减少量 **99.98%**；c3 占 **99.96%**。
5. **引擎日志旁证**：学习线摘录旧/新 `NavMesh Visibility List Lengths: avg`：c1 467→346（0.741）、c2 822→611（0.743）、c3 641→481（0.750），与 `1500/2000 = 0.75` 同量级。

**结论**：R672 六图 NAV 比 R671/R668 小 28%–33% 是漏设 `nav_max_view_distance 2000` 的参数口径差异，不是几何破坏或文件损坏；R672 的完整性审计（`bad_visibility=0`）、112 件拾取、已做走图均通过。信心 **9.2/10**。

### 1.3 裁定与遗留

- **不重建六图**：当前六图 NAV 保持 1500u 口径可用，但报告与后续审计必须注明“文件尾 `0.0` = 生成半径 1500u”；以后任何重建 highrise/city NAV 必须走 `tool/nav_generate_map.ps1` 或在命令前补 `nav_max_view_distance 2000;`。
- **低成本守卫建议（未改代码）**：后续可在 NAV 审计输出增加读取文件尾 f32 的 `max_view_distance` 字段，`0.0` 时打 WARN，避免再误读体积回归。
- **不确定项（<7 标注）**：1500u 相对 2000u 对导演刷怪选点/幸存者 Bot 远距可见判定的玩法影响只做了源码调用点推断，未做同图 A/B 实测，信心 **6.5/10**。

## 2. 六图高差邻接边（`|dz|>40u`）全量审计

脚本 `_r673_work/scripts/audit_edge_direction_r673.py` 直接解析六图最终 NAV 的有向连接；同时区分每对邻接是单向还是双向、中心 z 差、共享边界处高差与 `OBSTACLE_TOP` 属性。

### 2.1 每图计数（`edge_direction_audit_r673.json`）

| 图 | 无向对 | 单向对（上行/下行） | 双向对 | 单向高差>40u（上行/下行） | 双向中心高差>40u | 其中共享边高差≤16u（连续坡/楼梯） | 其中 `OBSTACLE_TOP` | 未解释异常 |
|---|---:|---|---:|---|---:|---:|---:|---:|
| highrise_c1 / city_c1 | 13,017 | 305（1/304） | 12,712 | 299（0/299） | 39 | 34 | 5 | **0** |
| highrise_c2 / city_c2 | 17,976 | 352（7/345） | 17,624 | 339（0/339） | 40 | 34 | 6 | **0** |
| highrise_c3 / city_c3 | 14,356 | 322（0/322） | 14,034 | 318（0/318） | 42 | 34 | 8 | **0** |

- **单向高差边全部是“高→低”合法 drop**：三套模板单向 `|dz|>40u` 中上行均为 **0**；单向小上行（≤40u）仅 c1 1 条、c2 7 条、c3 0 条，均在跨步/坡道范围内。
- **双向中心高差>40u 无异常**：
  - 34 条/模板为共享边界落差 ≤16u 的连续坡面或楼梯，中心 z 差是长斜坡 area 的近似误差（教学线复核：中心差口径 `|dz|>40` 误杀 68 条合法连接/图）；
  - 其余 5/6/8 条涉及 `NAV_MESH_OBSTACLE_TOP (0x4000)`（常见 `0x20006000`/`0x6000`），属设计可翻越障碍顶；学习线按共享边高差复核发现上行 >41.8u 仅 4/6/8 条且落点全为 `OBSTACLE_TOP`，`>57.1u` 与 `>66u` 上行均为 **0**，下行 >400u 为 0。
- **指定疑点核查**：
  - `area642`（z=531.09、attr=`0x20000000=NAV_MESH_MOSTLY_FLAT`，即“基本平地板”，不是机关/阻塞）出边 14 条全指向低区（如 642→1006 −73.06u、642→514 −91.06u），**入度 0**；`area1006` 无指向 642 的出边。旧 R671 `area640` 同位置同样入度 0，说明不是 R672 新产生。
  - R672 首跑 stall 在 idx=11 目标 `(-300,-800,531.09)` 即 area642 中心，是“规划器把单向下行边无向化 + 目标点选在只能跳下的平台”叠加；本轮已修正。
  - QUEUE 曾记 `area640→515 91u` 在新 NAV 不可复现：`area515` 不存在；新 `area640`（z=440.03）仅连接 6 个同高邻区（dz=0）。

### 2.2 裁定

**不需要修改六图正式 NAV/生成器/几何**。当前引擎 NAV 没有“>66u 上行假边”；审计与测试侧规划器应采用“有向图 + 边处高差”口径。本轮 `make_walk_waypoints_r673.py` 已改为有向图并采用保守步行过滤 `|dz|≤40u`：`city_c1/highrise_c1` 有向连接 25,729 条，保留 25,352 条，过滤单向下降 299 条 + 双向陡中心差 78 条，主路线 69 个 NAV area、71 个 waypoint、路径长 5,859.3u、最大边高差 9.0u，未断链。信心 **8.8/10**。

## 3. city_c1 单 BOT 整关自动走图（PASS）

- **探针设置**：`_r673_work/r673_walk_probe.py` + `r673_walk_probe.nut.tmpl`；临时图 `_r673_walk`（由 `out_r672/city/city_c1.bsp/.nav` 复制并注入 `logic_script`，用 `r512_nav_patch_bspsize.mjs` 对齐 NAV 头 `bsp_size`），NUT 名 `r673_walk_probe`，跑完临时 bsp/nav/nut 归档到 `walk_probe_archive/`，游戏目录无残留。
- **防污染 cvar**：`sb_stop 0; sb_unstick 0; sb_enforce_proximity_range 100000; sb_debug_apoproach_wait_time 60; director_stop; director_no_specials 1; director_no_bosses 1; z_common_limit 0; sv_infected_ceda_vomitspawn 0`。主机钉在出生房保底，不使用 `setpos`、无敌、杀感染者。
- **路线**：71 waypoint（含 `door_start_cross` / `door_end_cross` 两类门事件）；起点区 331、终点区 304；门坐标 `start_door=(-1161.86,-688.58,492.67)`、`end_door=(3667.38,-65.2,492.67)`。
- **判据**：普通 area 点保持 48u 半径；门点除范围外，`door_start_cross` 必须 y 跨到门线南侧 +2u、`door_end_cross` 必须 y 跨到门线北侧 −2u 且 x 在门宽 ±90u 内，防止隔门算到达。调试中曾试“普通点必须进入指定 areaId”的严格判据，单 BOT 在 idx65 因物理绕行（462→12649→12650→12644，不走规划小台阶）卡住，已回退为半径判据并如实披露。

| 指标 | 实测（`walk_r673_city_c1_b1.json`） | 判定 |
|---|---|---|
| READY | `nav=6603 total_wp=71 target_bots=1 bots_found=1 host_in_list=1 players=4` | 通过 |
| 结束条件 | `ok=1 reason=all_bots_reached_safehouse bots=1 reached_min=71 total=71 cheat=0 time=40.9` | 通过 |
| waypoint / 门事件 | 71/71；`door_start_t=1.9`、`door_end_t=37.8`；`door_opens=2`（start ready、end approach_bot0 @30.8s） | 通过 |
| 进入终点区 | GOAL_ENTER t=39.4 `(3632.53,155.24,440.031)` area304，`y_over_door=220.44`、`dist_goal=81.29`、`inside=1 near=1` | 通过 |
| 传送 / 停滞 / 脚本错误 | teleports=0、stall_warns=0、script_errors=[] | 通过 |
| 感染击杀 / 门状态 | infected_killed=0；门 `state=2,locked=0,opened=1`（全程无自锁） | 通过 |

- 与 R672 `highrise_c1` 同模板基线（71 wp、45.2s、0 停滞/0 传送）一致，耗时 40.9s 更短；旧宽松判据单 BOT PASS 副本保留于 `walk_r673_city_c1_b1_loose.*`。信心 **9.2/10**。

## 4. 3 BOT 窄门/车道拥堵压力（FAIL：1/3 完成）

- **方法**：同一探针 `--bots 3`，在 `city_c1` 同一条 71 点路线同时驱动 3 名幸存者 BOT（外加主机共 4 人）；每 0.5s 记录各 BOT 位置/到达/wp/门事件/停滞/传送、BOT 间最小间距与 `<32u` 接触事件；周期强制 `m_bLocked=0 + Unlock + Open` 并记录门状态。验收沿用学习线建议阈值：3/3 全部完成、`stall_warn=0`、`reason` 非 stall、无传送/脚本错误（阈值合理性信心 **6.8/10 <7**，无历史基线）。
- **尝试记录**（均为 `_r673_work/logs/walk_r673_city_c1_b3*.json`）：

| 尝试 | 设置 | 完成 BOT（到达/71） | 最小 BOT 间距（3s 后） | `<32u` 接触事件 | stall 警告 | 门事件 | 结果 |
|---|---|---|---:|---:|---:|---:|---|
| attempt1（非正式首跑，已归档） | 探针收集循环未限流，目标 1 却实际驱动 3 BOT | bot0 71；bot1 69（max68）；bot2 66（max65） | 13.94u | 15 | 2 | 2 | FAIL |
| v2 | 3 BOT 同起，未加周期解锁 | bot0 71；bot1 67；bot2 67 | 20.00u | 20 | 2 | 2 | FAIL |
| v3 same_start | 3 BOT 同起 + 周期解锁/开门，最终门线判据 | bot0 71；bot1 67；bot2 67 | 6.16u | 11 | 2 | 2 | FAIL |
| s4 | 3 BOT 错峰 4s（未下令 BOT 仍按普通 AI 跟随先行 BOT，实际仍近同起） | bot0 71；bot1 69（max68，door_end_t=37.5）；bot2 67 | 9.22u | 15 | 2 | 2 | FAIL |

- **共同现象**：
  - 4 次尝试均只有领跑 BOT0 走完 71/71（38.9–40.0s），BOT1/BOT2 在终点安全屋门廊/室内墙角反复卡住并被 35s 判 stall；关键卡点 NAV area 13914（x≈3649.9 墙边，y≈−89~−110）、area462（y≈−138~−164）、area12650（x3703.6,y=−92.6）、室内 area1598 东墙 x≈3700.9。
  - 门状态全程 `state=2,locked=0,opened=1`，无门关闭/自锁；所有尝试 `teleports=0`、`script_errors=[]`、感染击杀=0；BOT 最小间距在 6.16–20.00u 之间但并非“死锁在门前”，而是进入终点区域后绕墙角失败。
- **判定**：**3 BOT 压力测试 FAIL（未通过）**。不把到达半径放大、不删停滞日志、不把错峰失败改写成通过。
- **归因（区分测试探针局限与真实地图瓶颈）**：单 BOT 71/71 与门状态正常说明 NAV 主路线连通；多 BOT 同时向同一 waypoint 下 `CommandABot` 时，后车在终点门廊/室内凹角的局部绕障与互相推挤叠加，形成通行瓶颈。证据混合了“单点 CommandABot 多机并发不会各自分子目标/局部绕障”的探针局限与“终点安全屋门廊/内墙转角对多 BOT 容错不足”的真实风险，当前证据不足以断言必须改 VMF。
- **后续项（写入 QUEUE 建议）**：先改探针——按每个 BOT 当前位置选最近可达 waypoint、给后车独立小偏移/局部绕障，或对非领跑 BOT 在 `sb_stop 1` 下真正错峰；若改进探针仍复现，再评估终点安全屋门廊/室内墙角清障或加宽，改几何后必须带 `nav_max_view_distance 2000` 全链重建并重跑审计/拾取/走图/拥堵。

## 5. 只读学习线归档

- `reports/r673_study_nav_fake_edges.md`：295 行，清洗用户路径后 40,025 B（原始 `_r673_study/R673_学习报告_NAV假边与走图扩面.md` 39,979 B）；来源 JSON 与 4 个复算脚本/数据留在 `_r673_study/`，未改仓库状态、未启动游戏、未编译。
- 核心结论：缺 `nav_max_view_distance 2000` → 1500u（信心 9.2）；`attr=536870912`=`MOSTLY_FLAT`（9.0）；`1006↔642` 是规划器无向化伪边、非引擎上行假边（8.8）；六图按共享边高差无 >66u 上行边（8.5）；`1500u` 玩法影响 6.5（<7）、area642 实机可达性 6.0（<7）、3 BOT 拥堵阈值合理性 6.8（<7）；总评 8.3/10。

## 6. 变更、隐私复扫与提交

- **正式地图/生成器代码变更**：无（`git diff` 不含 VMF/BSP/NAV/coord2map/补给库改动）。
- **本轮新增并提交文件**（本地提交，不 push；既有 27 个未跟踪 navgen/r148 JSON 不带入）：
  - `reports/r673_nav_edge_walk.md`（本文件）
  - `reports/r673_nav_edge_walk_stats.json`
  - `reports/r673_study_nav_fake_edges.md`（已把 4 处本机用户 Python 绝对路径清洗为 `python`）
- **测试侧脚本（保留在 `_r673_work`，未入库）**：`scripts/analyze_nav_r673.py`、`scripts/make_walk_waypoints_r673.py`、`scripts/audit_edge_direction_r673.py`、`scripts/build_stats_r673.py`、`r673_walk_probe.py`、`r673_walk_probe.nut.tmpl`（均带中文注释）。
- **验证来源**：
  - `_r673_work/logs/nav_compare_r673.json`（新旧 NAV 体积/vis 条目/文件尾）
  - `_r673_work/logs/edge_direction_audit_r673.json`（六图高差边方向/边处高差/异常归类）
  - `_r673_work/logs/walk_r673_city_c1_b1.json`（单 BOT PASS）
  - `_r673_work/logs/walk_r673_city_c1_b3_attempt1.json`、`..._b3_v2.json`、`..._b3_v3_same_start.json`、`..._b3_s4.json`（3 BOT 四次失败）
  - `_r673_study/nav_section_compare_r673.json`、`nav_dz_directed_r673.json`、`nav_dz_edgelevel_r673.json`（学习线独立复核）
  - `reports/r673_nav_edge_walk_stats.json`（上述全部机器产物汇总，带文件路径）

## 7. 信心指数

| 项 | 信心 | 说明 |
|---|---:|---|
| NAV 缩小根因 = 缺 `nav_max_view_distance 2000` → 默认 1500u | **9.2/10** | 文件尾 f32、脚本/源码、vis 段字节占比与日志 avg 比值三线闭环 |
| 六图高差边无异常、不需要改 NAV/生成器 | **8.8/10** | 单向高差全下行；双向全归因坡/楼梯或 OBSTACLE_TOP，unexplained=0 |
| city_c1 单 BOT 整关走图 PASS | **9.2/10** | 71/71、0 停滞/0 传送/0 脚本错误，门线实跨 |
| 3 BOT 拥堵实测结果（1/3 完成）与卡点定位 | **9.5/10** | 4 次尝试日志与位置/门状态一致 |
| 3 BOT 拥堵阈值合理性 / 归因比例 | **6.8/10（<7）** | 无历史基线，且混合探针并发局限与真实转角瓶颈 |
| 1500u visibility 对玩法实际影响 | **6.5/10（<7）** | 仅源码调用点推断，无同图 2000 vs 1500 A/B 实测 |
| area642 现实可达性/设计意图 | **6.0/10（<7）** | NAV 拓扑可证入度 0，未实机目检该平台 |
| **本轮总评** | **8.5/10** | 四项任务完成；3 BOT 拥堵未通过且已如实列为遗留项 |