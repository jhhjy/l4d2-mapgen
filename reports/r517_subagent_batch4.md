# R517 第四批子代理派工单（3 个）

更新：2026-12-11 18:35（UTC+8）
用途：第三批 S5/S6/S7 解决“建筑语法、路线口径、语料补源”；第四批不再加读书清单，只做三件更硬的学习：工程尺寸实测、官方地图基线、程序化算法原型。

## 一、共性约束

- 只读，不改 VMF、不编译、不启游戏；不新增批量下载，不嵌未授权图。
- 每份必须交：5 条规则（带页码/章节/URL）、1 个反例、1 个生成器字段、1 张图或数据图；缺一件不算完成。
- 字段名挂 `r517_learn_pcg_fields.md` 八组表；八组表没有的单列缺口字段。
- 不写“类推值”当实测值：凡未从原文/数据测得的，标“提案/待测”，并给测法。
- 输出写 `D:\L4D2_Work\repo_heavy\reports\` 下，不覆盖已有文件。

## 二、S8 桥梁工程尺寸实测子代理

**任务**：只做桥的“真实尺寸”学习，输出 `r517_learn_bridge_dimensions.md`。

**读**：
- `reports\r517_learn_bridge_site.md`（现有 11 构件与提案值）
- `D:\L4D2_Work\refs\r517\more\fhwa_bridge_geometry_manual_2022.pdf`：重点第 3、6–9、10–14 章
- AISC Steel Bridge Design Handbook：https://www.aisc.org/bridges/bridge-resource-center/steel-bridge-design-handbook/
- 三座实桥资料：金门大桥（悬索）、福斯桥（悬臂桁架）、一座梁桥（桥台/翼墙/护坡）

**要回答的硬问题**：
1. 桥台 `abut_width` 384–640u、翼墙 `wing_wall_len` 128–320u、台身厚 ≥236.22u，这些是实测还是类推？给出原文页/表/图，找不到就标“不可得”。
2. 引道 `approach_slope` 0.04–0.09 到底取哪段规范？FHWA 的纵断面允许值与 L4D 可玩性怎么折中？
3. 常水位 `water_level_z`、洪水位 `z_fw` 没有实测，能不能从“梁底净空 11.02u / 0.28m”反推一个可玩水深区间？给公式和假设，不许写绝对值。
4. 三型最小可辨识构件集里，哪些尺寸是结构必需、哪些只是美术选择？分开列。

**交**：
- 一张“尺寸实测/类推/不可得”三态表，逐项给来源页码。
- 一张桥台-翼墙-护坡-引道落地关系图（剖面/轴测均可）。
- 5 条规则 + 1 反例 + 1 字段 + 1 图。

**闸门**：
- 每个尺寸有“实测/类推/不可得”标签，类推必须写依据。
- `water_level_z` 只给测法/区间，不写绝对值。
- 至少 3 个尺寸从 FHWA/AISC 原文页直接抄到，不是二手概括。
- 不改桥 VMF、不编译。

## 三、S9 官方 BSP 路线基线子代理

**任务**：只做官方 23 关的路线实体基线，输出 `r517_learn_official_route_baseline.md`。

**读/用**：
- `D:\L4D2_Work\loose_archive\20261210-2214\c*m*.bsp`（官方 24 张，含 c5m1 变体）
- 已生成的 `D:\L4D2_Work\_r517\official_route_entities.csv`（起点/检查点门/终局实体距离，欧氏，不是路径）
- `reports\r517_bsp_prop_corpus_official.csv`、`r517_map_audit_static.md`

**要做**：
- 统计每张官方图：`info_player_start` 数、`prop_door_rotating_checkpoint` 数、`trigger_finale` 数、起点→门/门→终局的欧氏距离。
- 明确哪些图缺起点实体、哪些图有 2 个门（入口门/出口门），不能把欧氏距离当路径长度。
- 给“可用的官方基线”与“不可用的图”两张清单；不可用的写原因。
- 从道具语料补一条：官方桥 c5m5 的 6.5m 结构模块、88.58m 路障簇距，和路线基线怎么一起用。

**交**：
- 一张官方图实体覆盖表（含缺口）。
- 一张“起点→检查点→终局”欧氏距离分布图/表。
- 5 条规则 + 1 反例 + 1 字段 + 1 图。

**闸门**：
- 至少 8 张图同时有起点和检查点门，才算有基线；不足就标“样本不足”。
- 明确写“欧氏距离 ≠ 玩家路径长度”，不拿它冒充 checkpoint 间距。
- 不解析 NAV、不编译、不启游戏。
- 所有数值带 BSP 文件名/实体名。

## 四、S10 程序化生成算法原型子代理

**任务**：只做一个小型 Python 布局原型，验证字段约束能不能生成不同布局；输出 `r517_learn_pcg_prototype.md` + `tool\r517_pcg_prototype.py`。

**读/用**：
- `reports\r517_learn_pcg_fields.md` 八组字段表
- `reports\r517_learn_route_combat.md` 六张路线卡
- PCG book 第 1 章、WFC README、MapGenerator README

**要做**：
- 用 2D 网格/节点图做最小原型：场地边界 → 路线节点 → 3 个 pinch → 2 条退路 → 1 个 finale；不生成 VMF、不写 BSP。
- 输入固定 seed，输出 JSON：`route.route_nodes`、`route.node_role`、`route.segments`、`room.room_rect`、`landmark.landmark_main_pos`。
- 同 seed 两次输出逐字段一致；异 seed 三次输出路线节点/地标坐标不同。
- 至少 3 条约束：单列长度、绕行宽度、地标可见性；违反就拒绝重采样。

**交**：
- 脚本 `tool\r517_pcg_prototype.py`（中文注释）。
- 3 个 seed 的 JSON 输出与差异说明。
- 5 条规则 + 1 反例 + 1 字段 + 1 图（布局示意）。

**闸门**：
- 同 seed 复现，异 seed 布局不同；不是只改颜色/整体偏移。
- 3 条约束有拒绝记录；不能所有候选都通过。
- 不生成 VMF、不编译、不启游戏、不写进 addons。
- 脚本可 `py -3` 直接跑，输出到 `D:\L4D2_Work\_r517\pcg_proto\`。

## 五、派工方式

- 第三批 S5/S6 先跑；S7 收口后，再按 S8 → S9 → S10 的顺序派，最多 3 个并发。
- S8 读 PDF 较慢，S9 只读 BSP/CSV 较快，可先 S8+S9，S10 最后。
- 每个完成后回报：笔记路径、闸门 PASS/FAIL、缺口 3 条；汇总到 `reports\r517_learning_ledger.md`。
- 不新建第二个 Organizer；全部挂现有学习 Organizer 下。

## 六、信心指数

8/10。

可信部分：三件都对应现有硬缺口——桥尺寸多为类推、官方路线只有欧氏实体距离、PCG 只有字段表没有可跑原型；输入文件和已生成 CSV 都在本机，能直接核。

扣分点：FHWA/AISC 原文页未必能直接给出所有尺寸；官方 BSP 缺起点实体的图较多，基线可能不足 8 张；原型只验证布局约束，不代表 L4D2 可玩性。
