# R517 第五批子代理派工单：B 站单通视频 Batch B

日期：2026-12-11 19:40（UTC+8）
用途：把 B 站单通视频从「6 图各 1 段」推到「6 图各 3 段 + 3 个缺口类目各 1 条」，并用 BSP 数把视频里的目测距离替换成可核数值。

## 一、当前事实（先看，不要重复劳动）

- 已有 L1 的 6 段：死亡中心 c1m2（BV1b4411872g）、暴风骤雨（BV16G411t7XG）、教区 c5m5 桥（BV1saaazYEUX）、2019（BV1vw4m197a1）、城市17（BV1vb4y1K7iQ）、摩西岛阴影（BV1p94y197Yj）。
- 台账：`reports\r517_roadside_corpus.csv` 6 行、`r517_roadside_objects.csv` 49 行；全部 confidence=low，`spacing_m` 全为 unknown。
- 已有 L0 但未做 L1：BV1wKnN6TErS（2019 1080p）、BV1wKNh6ME1a（莫斯科 metro，四人）、BV1CUGv66EYG（圣诞大桥）、BV1SN411i7W2（Day Break，已判无效为金门大桥，只可作引桥）。
- 缺类目：metro 无 L1；highrise 只有三方 2019 1 段；island 只有三方摩西岛 1 段；官方 highrise/metro/island 均无本地片。

## 二、目标（可验收）

### A. 6 张已采样图各补到 3 段

每张图至少：进场路 / 战斗主路 / 离场段（若该图没有独立进场或离场，写明“无此段”，不许硬凑）。

优先级：
1. 教区 c5m5：补桥前引道、桥后撤离段；桥面主段已有。
2. 死亡中心 c1m2：补出生点到战斗主路、战斗主路到安全检查点。
3. 暴风骤雨：补 0–120s 之前的进场段、120s 之后的离场段；若视频切段不明显，用 L0 拼板定位。
4. 2019 / 城市17 / 摩西岛：各补 2 段，优先有路侧物件的段，室内段不强行算。

每段产出：
- L1 4s/帧、2×2、960 宽拼板；
- objects 追加行（字段同 `r517_roadside_objects.csv`）；
- 段级行（字段同 `r517_roadside_corpus.csv`）。

### B. 3 个缺口类目各补 1 条

- metro：从已有 BV1wKNh6ME1a 找站台/隧道段；若画面无路侧，标“不适用”，另找候选但只记 BV/标题/时长，不下载。
- highrise：从 BV1wKnN6TErS 找楼间/塔楼段；2019 已有广场段，补楼间段。
- island：从 BV1p94y197Yj 找栈桥/沙滩段；已有岸坡段，补栈桥段。
- 若现有片确实没有该类路侧，写“缺口未补”，不要用室内/屋顶冒充。

### C. BSP 双源对照（至少 3 张官方图）

对 c1m2_streets、c5m5_bridge、c4m1_milltown_a（暴风骤雨对应图；若映射不对，先在笔记里改对）各取：
- 视频侧：段名、左右侧物件、次序、高低层次；
- BSP 侧：同族模型 count、NN 中位、簇数、簇心间距中位；
- 对照结论：哪些视频观察被 BSP 数值支持、哪些被推翻、哪些视频看不到但 BSP 有。
- 统一口径：1 u = 0.0254 m；<3 件的族不做间距统计；簇阈值 220u。
- 输出 `r517_bili_bsp_crosscheck.md`，至少 3 图 × 3 段。

## 三、硬纪律

- 只读抽帧与标注；不改 VMF/BSP、不编译、不启游戏。
- 不新增下载，除非现有片确实缺段且用户已授权；新增只记 BV/标题/时长，不下载大文件。
- 视频距离只能写区间+low，不许把目测写成精确米；能写数值的只有 BSP。
- 不拿单图/单段提炼“法则”；每条规律标“样本数/覆盖图数”，不足 3 图写“假设”。
- 不覆盖已有 CSV；Batch B 追加到新文件 `r517_roadside_corpus_batchB.csv`、`r517_roadside_objects_batchB.csv`，或先备份再合并。

## 四、交付

- `reports\r517_learn_bili_roadside_batchB.md`：进度表、3 段名单、缺口、对照结论、5 条规则（带样本数）、1 反例、1 生成器字段、1 图。
- `reports\r517_roadside_corpus_batchB.csv`、`r517_roadside_objects_batchB.csv`
- `reports\r517_bili_bsp_crosscheck.md`
- 在 `reports\r517_learning_ledger.md` 登记 Batch B 与闸门结果。

## 五、闸门

- G1：6 张已采样图每张 ≥3 段，或明确写“无此段”；不许用同一段复制三次。
- G2：metro/highrise/island 各 ≥1 条 L1 段，或明确“缺口未补”。
- G3：BSP 对照 ≥3 图 × 3 段，且视频侧不写精确距离。
- G4：所有新规律标样本数；<3 图写“假设”，不得写“法则”。
- G5：未改 VMF、未编译、未启游戏。

## 六、信心指数

7/10。6 图补 3 段工作量较大，且部分视频可能没有独立进场/离场；BSP 对照的图名映射（暴风骤雨 ↔ c4m1）需先核实。达标与否以交付时的段表和 CSV 为准，不以口头声明为准。
