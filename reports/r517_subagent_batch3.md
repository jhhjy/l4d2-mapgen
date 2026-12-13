# R517 第三批子代理派工单（3 个）

更新：2026-12-11 18:20（UTC+8）
用途：第二批 S1–S4 已收口（S1/S2 PASS，S3 设计层 PASS 但实测未做，S4 因样本饱和 FAIL）。第三批不再重复已完成的桥址/场地/路线主体，只补三个卡点：建筑语法、路线口径裁定、语料补源。

## 一、共性约束

- 只读，不改 VMF、不编译、不启游戏；不新增批量下载，不做未授权图。
- 每份笔记必须交：5 条规则（带出处）、1 个反例、1 个生成器字段、1 张图；缺一件不算完成。
- 字段名挂 `r517_learn_pcg_fields.md` 八组表；八组表没有的（`world_type`、`skybox.*`、`nav.connectivity`）单列缺口字段。
- 已知冲突不静默改：`approach_slope` 0.04–0.09 待测；`route.segments` 四处口径冲突见 S6。
- 输出写到 `D:\L4D2_Work\repo_heavy\reports\` 下，不覆盖已有文件。

## 二、S5 建筑与结构语言子代理

**任务**：只做 P5，输出 `r517_learn_building_structure.md`。

**读**：
- `reports\r517_learning_plan_portfolio.md` 的 P5 节
- Ching《Architecture: Form, Space, and Order》第五版（官方页/本地可读章节）
- `D:\L4D2_Work\refs\r517\more\procedural_modeling_buildings_siggraph2006.pdf`：CGA 分层
- `CDInstitute/Building-Dataset-Generator` 的 README/参数（层高 ≥3m、最小开间 6m、长/宽/高上限 30m）
- Polycount 模块化套件帖：https://polycount.com/discussion/206550/wip-victorian-asylum-modular-kit

**交**：
- 三种建筑最小语法：高层（核心筒+楼板+立面）、地铁站（站台+站厅+出口）、庄园温室（基座+骨架+玻璃）。
- 每种 5 层：体量 → 结构 → 立面 → 门窗/栏杆 → 檐口/基座。
- 一张结构逻辑图：哪些承重、哪些必须落地、哪些必须成对。
- 一张楼层类型表：highrise 每 3–4 层换一种楼层，不复制同一平面。
- 5 条规则 + 1 反例 + 1 字段 + 1 图。

**闸门**：
- 去掉所有 prop，只看笔刷，楼还像楼、温室还像温室。
- 层高 ≥3m、最小开间 ≥6m、总高 ≤30m，或写明超限理由。
- 每栋至少 5 层立面，不是一张贴图糊到底。
- 承重构件落地，悬挑有支撑。

## 三、S6 路线口径裁定了代理

**任务**：只做 P3 冲突裁定与 pinch 修复，输出 `r517_learn_route_resolution.md`。

**读**：
- `reports\r517_learn_route_combat.md` §7（四处冲突）与 §8（缺口）
- `reports\r517_learn_level_design.md` §4.2/R2
- `reports\r517_learning_plans\p3_route_combat.md`
- GDC Pacing、LDB flow/circulation/criticalpath

**要裁定四个冲突**：
1. Single-File 长度：笔记① 2048/2560/4096u vs P3 ≤1200u。给最终值或“待用户裁定”，写理由与出处。
2. Single-File 宽度：96–192u vs 96–160u。给最终值或“待用户裁定”。
3. 大场进入方向：≥2 vs ≥3。给最终值或“两者同时满足”的写法。
4. `route.segments.intensity` 量程：0–1 vs 0–8。给最终值，或“生成器内部 0–1、展示 0–8”的换算规则。

**要修两处 pinch**：
- highrise P3 脚手架过道绕行只有 56u（< 单人下限）：要么加宽到 ≥96u，要么换 pinch 位置。
- metro P2 站台端头楼梯绕行落在 NAV 通常不可走的轨道侧：要么改到站台侧可走绕行，要么换 pinch。
- 每条给“原方案 / 问题 / 修法 / 验证判据”，不写“待验”就结束。

**交**：
- 一张裁定表（四冲突 + 两 pinch，逐条给最终值/待裁定、理由、出处）。
- 一张 `route.segments` 最终字段口径（kind/width/length/intensity），只留一个版本。
- 5 条规则 + 1 反例 + 1 字段 + 1 图。

**闸门**：
- 四冲突全部有结论或明确“待用户裁定”，不许两边都留。
- 两 pinch 有可走绕行或换位方案，绕行宽 ≥96u、不落轨道侧。
- `route.segments` 只保留一个版本；与笔记①冲突处标“以本裁定为准”或“待用户确认”。

## 四、S7 语料补源子代理

**任务**：只做 P8 补源，输出 `r517_learn_corpus_sources.md`。

**读**：
- `reports\r517_learn_corpus_audit.md` §A/D（maze 0、wheat 1、bridge 桥台缺）
- `reports\r517_reference_board.md`
- `reports\r517_bsp_prop_corpus_official.csv`、`r517_roadside_corpus.csv`
- `reports\r517_bili_roadside_notes.md`

**只补三个缺口**：
- maze：欧式庄园绿篱迷宫、旧砖碎石路、铁艺门、中央玻璃温室的可核验实景/三方图。
- wheat：麦田/平原农场三方走图，含进场路、战斗主路、离场段。
- bridge：桥台、翼墙、护坡、引道与岸坡落地关系的工程图或实景，不和桥面模块混卡。

**做法**：
- 优先 Wikimedia Commons、Unsplash/Pexels/Pixabay、官方游戏截图、Steam 工坊页；每条记 URL、许可、作者/来源、HEAD 状态、类型匹配理由。
- 不下载大图、不嵌未授权图；只做候选源清单和 3 条最可用源的说明。
- 不编 BV、不把标题含“桥”的视频当桥结构证据；先看总览拼板确认“塔/缆/吊索/桥台”是否在画面。

**交**：
- 三个缺口各 ≥3 个候选源，标“可用/需复核/不可用”。
- 一张补源优先级表：先补哪个、为什么、能支撑哪条规律卡。
- 5 条规则 + 1 反例 + 1 字段 + 1 图（图可以是源清单结构图/样本覆盖图）。

**闸门**：
- 每个候选源有 URL + 许可 + HEAD 状态（200/403/404）。
- maze 至少 1 个绿篱迷宫 + 1 个玻璃温室；wheat 至少 1 个三方走图；bridge 至少 1 个桥台/翼墙/护坡落地图。
- 不新增下载、不编 BV、不用单图提炼规律。
- 补源后仍不直接改圣经；等 S4 重跑达标再入。

## 五、派工方式

- 先派 S5 + S6；S5 读建筑，S6 做裁定，互不依赖。
- S6 收口后再派 S7，避免三个同时搜网限流。
- 每个子代理完成后回报：笔记路径、闸门 PASS/FAIL、缺口 3 条；主 Organizer 汇总到 `reports\r517_learning_ledger.md`。
- 不新建第二个 Organizer；全部挂现有学习 Organizer 下。

## 六、信心指数

8/10。

可信部分：三个任务都直接对应第二批留下的卡点——P5 未开始、S3 有四处口径冲突与两处 pinch 未验、S4 因 maze/wheat/bridge 样本不足 FAIL；输入文件与冲突原文都能在现有笔记里核到。

扣分点：S5 的建筑尺寸仍是提案值；S6 的最终宽度/长度要用户确认；S7 的免费图源可能被合规层拦截，候选源不一定都能 HEAD 200。
