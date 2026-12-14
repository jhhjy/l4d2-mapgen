# R535 三版对照表（240m 中图）

生成时间：2026-12-15。用途：并入封版报告。**所有数字均来自本机实测文件**，每行都标注来源字段，不使用估算值。

## 0. 三版是什么

| 代号 | 目录 | 地形 | 几何修复 | 生成参数 |
|---|---|---|---|---|
| **A 楔形基线** | `_r526\pending\_r533_medium\` | 楔形体地形（`dispinfo` 出现 0 次） | 无 | `--terrain-source random`（不带 `--terrain-mode disp`） |
| **B 楔形+修复** | `_r526\pending\_r534_wedge_fix\` | 楔形体地形 | 裁定2-A 路肩缓坡 + 裁定2-B 入口踏步/缓坡 | 同上 |
| **C 位移面+修复**（首图） | `_r526\pending\_r534_medium\` | 位移面地形 | 同上 | `--terrain-source random --terrain-mode disp` |

生成命令（seed/radius 锁定，三版仅差地形开关）：
`node tool\coord2map.mjs --center 0,0 --radius 120 --seed 1002 --name golden_medium --out <dir>\golden_medium.vmf --no-osm --terrain-source random [--terrain-mode disp]`

## 1. 对照表（主表）

| 指标 | A 楔形基线 `_r533_medium` | B 楔形+修复 `_r534_wedge_fix` | C 位移面+修复 `_r534_medium` | 来源 |
|---|---|---|---|---|
| solids | 3,978 | 4,558 | 3,631 | `golden_medium.gen.stats.json` → `brushAudit.solids` |
| faces（side 数） | 22,452 | 25,932 | 21,522 | 同上 → `brushAudit.faces` |
| 重复平面 / 越界 / 坏面 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 同上 → `dupPlanes` / `boundsOut` / `badIds` |
| vbsp rc | 0 | 0 | 0 | `golden_medium.build.json` → `vbsp.rc` |
| clusters | 3,703 | 3,703 | 3,710 | `golden_medium.vvis.log` → `portalclusters` |
| portals | 13,319 | 13,319 | 13,206 | 同上 → `numportals`（阈值 ≤32,768） |
| bsp 字节 | 23,844,852 | 9,963,592 | 11,610,708 | `build.json` → `bsp` |
| vvis `-fast` 耗时 | 24 s | 26 s | 25 s | `build.json` → `vvis.sec` |
| mat.dominant | **14.88%** `nature/dirt_ext_01` | **15.12%** `nature/dirt_ext_01` | **13.58%** `concrete/cinderwall02` | `gate_r535.json` → `mat.dominant<=45%` 数值 |
| mat.top3 | **42.26%** | **42.08%** | **38.63%** | 同上 → `mat.top3<=75%` |
| mat.distinct | 24 | 24 | 24 | 同上 → `mat.distinct>=18` |
| mat.crosscheck（新口径） | **0.00 pp** | **0.00 pp** | **0.01 pp** | 同上 → `mat.crosscheck<=3pp` 数值 |
| mat.crosscheck（旧口径历史值） | 2.23 / 4.69 pp → MISMATCH | 2.13 / 4.74 pp → MISMATCH | 0.00 pp | 旧 `gate.json`（原样保留，未改写） |
| nav areas | 8,161 | 无 `.nav`（未做 navgen） | 8,846 | `nav_medium.json` → `areas` |
| nav edges | 31,537 | — | 36,926 | 同上 → `edges` |
| nav 分量数 | 60 | — | 56 | 同上 → `components` |
| nav 主分量 area 数 | 7,644 | — | 8,483 | 同上 → `main_component` |
| **nav.main_ratio** | **0.9366 → NOT_MET** | UNKNOWN | **0.9590 → PASS** | 同上 → `main_ratio`（阈值 ≥0.95） |
| 非主 area 数 | **517** | — | **363** | 计算式 `areas − main_component` |
| 门禁 PASS / NOT_MET / UNKNOWN（共 22 项） | 19 / 1 / 2 | 19 / 0 / 3 | **20 / 0 / 2** | `gate_r535.json` 逐条 `状态` 统计 |
| 非 PASS 明细 | `nav.main_ratio` NOT_MET；`light.vrad_parallel_warns`、`shot.overexposed` UNKNOWN | `nav.main_ratio`、`light.vrad_parallel_warns`、`shot.overexposed` 三项 UNKNOWN | `light.vrad_parallel_warns`、`shot.overexposed` 两项 UNKNOWN | 同上 |
| QUALITY_SCORE | 53 | 53 | **78** | `gate.ps1` 控制台输出（未落盘，见下方"缺口"） |

## 2. 口径变更记账（R535-①）

### 2.1 缺陷本体：两把尺子都错，且错法相反

- **mat.mjs（旧）**：`parseSides` 把 `"plane"` 的三个定义点当三角形直接叉积求面积。三个点只覆盖面的一部分 → **四边形面少算一半，三角面正好**。
- **qprobe（旧）**：非轴对齐面取三点**平行四边形**（`|(p1-p0)×(p2-p0)|`）→ **四边形面对，三角面多算一倍**；另外轴对齐笔刷一律用 bbox 两轴乘积。

实证（`_r534_wedge_fix` 里 x 长 3,779.53、宽 240 的三棱柱路面刷）：
- qprobe 旧口径报顶面 907,087 u²，真值 **453,622 u²**（2 倍）；
- mat.mjs 旧口径报 453,543 u²（因为顶面是三角面，误差恰好抵消）。

所以 R533 那条 4.7 pp 不是"某一边偏"，而是两种面型互相抵消后的残差。

### 2.2 更隐蔽的一层：qprobe 把实体键值当成了 solid 块

VMF 里 `prop_static` / `light` 有键值 `"solid" "6"`（碰撞模式），全图 **614 处**。旧 `blocks(text,'solid')` 用 `\bsolid\b` 全文匹配，把这 614 处当成 solid 块起点，随后 `find('{')` 把紧随其后的 entity 块整段吞掉再算一遍：

`_r534_wedge_fix` 上 qprobe 旧口径报 **31,692 张面**，而 VMF 里 `"material"` 行实际 **25,932** 行（`side` 行同为 25,932、`solid` 行 4,558）→ 多算 5,760 张面。

### 2.3 改法

- `tool/cli/mat.mjs`（提交 `4784ad3`）：读笔刷全部平面 → 每面在自身平面上起大方框 → **对其它所有平面做半空间裁切** → 真实多边形 → **Newell 求面积**；法线朝向用实体内点（各平面点均值，凸笔刷必在内部）统一；退化面兜底并计数。
- 新增 `node tool\cli\mat.mjs selftest`：三条解析式多面体硬判据（不依赖任何外部工具）

| 用例 | 期望面积 | 实得 | 误差 |
|---|---|---|---|
| cube128（6 面轴对齐） | 98,304.0 | 98,307.0 | 0.003% |
| triprism（5 面，含 2 个三角面） | 229,442.7 | 229,448.0 | 0.002% |
| wedge_trapezoid（6 面，含斜面） | 246,568.5 | 246,575.0 | 0.003% |

- `D:\L4D2_Work\_r526\qprobe\qprobe.py`（仓库外）：块扫描改"只认独立成行的 `solid` / `side`"；面积改为同一套裁切 + Newell；新增 `--legacy` 开关复现旧数（旧行为逐位保留）。

### 2.4 历史数字保留与可复现性

旧 `gate.json` 里的 MISMATCH **一条没改**，且能用 `--legacy` 逐位复现：

| 版 | 归档的旧 gate 数值 | `--legacy` 复算 | 一致 |
|---|---|---|---|
| A `_r533_medium` | mat.mjs 15.29/43.11 vs qprobe 17.52/47.80 | qprobe 17.52/47.80 | 是 |
| B `_r534_wedge_fix` | mat.mjs 15.50/42.93 vs qprobe 17.63/47.67 | qprobe 17.63/47.67 | 是 |
| C `_r534_medium` | mat.mjs 13.24/37.64 vs qprobe 13.24/37.64 | qprobe 13.24/37.64 | 是 |

> 说明：C 版当时 0.00 pp 是"两个错误恰好抵消"，**不代表缺陷不存在**。修完后 C 版数字变成 13.58/38.63（真值口径），与旧值 13.24/37.64 差 0.34/0.99 pp。

### 2.5 一条硬话：R535 前后的材质/重复块数字不可直接比较

**R535 之前（提交 `4784ad3` 以前）所有材质与重复块数字，基于旧口径，与之后的数字不可直接比较。** 旧口径同时错在三处：mat.mjs 用三点三角形（四边形少算一半）、qprobe 用三点平行四边形（三角面多算一倍）、qprobe 把 614 处 `"solid" "6"` 实体键值当 brush 起点（多算 5,760 张面）。

复现旧值的唯一方式是带 `--legacy`：

```bat
python D:\L4D2_Work\_r526\qprobe\qprobe.py <vmf> --json <out> --legacy
```

`gate.json`（归档）里的 MISMATCH 一条不改写；门禁阈值（45 / 75）一个不动。以后谁拿旧数字对新数字对不上，先确认他有没有加 `--legacy`。

## 3. nav 现状（首图 C）

- `.nav`：`_r526\pending\_r534_medium\golden_medium.nav` 19,779,021 B，mtime 2026-12-15 00:16:36
- 对应 BSP：`golden_medium_navgen.bsp` 11,610,914 B（= nav 头 `bsp_size`），mtime 00:14:56，晚于 `golden_medium.vmf` 的 23:38:39（此后 VMF 未再改动）→ 这份 nav 就是当前 VMF（含 132 块路肩缓坡 + 3 级入口踏步）跑出来的
- 结果：`areas 8,846 / edges 36,926 / components 56 / main_component 8,483 / main_ratio 0.9590 / dangling_refs 0`
- 非主 area 从 A 版的 517 降到 **363**；**注意这是"版间对比"不是"修前/修后对比"**——地形从楔形换成位移面，地图本体已不同，且 area 总数从 8,161 涨到 8,846（`areas` 字段），不存在"删 nav 区换比率"的操作。

## 4. 缺口（未验证项，不许当已通过）

1. **两处几何修复对 nav 的净效应未隔离**：需要"楔形 + 修复"（B）也跑一次 navgen，与 A 做同地形 A/B。B 目录目前无 `.nav`。
2. ~~`light.vrad_parallel_warns`：三版都 UNKNOWN（未跑 vrad）。~~ **已闭合**：首图喂 vrad 日志后 = 0 PASS（见 6.3）。
3. ~~`shot.overexposed<=0.25`：三版都 UNKNOWN（无实拍截图）。~~ **已闭合**：首图 worst 3.50% PASS；未过项是新增的 `shot.too_dark`（11/36）与 `light.brush_luma`（零 93.9%）。
4. ~~`QUALITY_SCORE` 只在 `gate.ps1` 控制台输出，未写进 `gate_r535.json`。~~ **已修**：分数与四项计数已落盘（见 6.1），首图 QUALITY_SCORE = 92.5。
5. 363 个非主 area 的分类归因见第 5 节（`_r535_navbisect\`），不混进主表。
6. **P0 未定案**：位移面版 brush 光图几乎全空的"原因"未查清，只查清了范围与四问排除（见第 7 节）。

## 5. nav 二分归因（R535-②，同一脚本跑两版）

产物：`D:\L4D2_Work\_r526\pending\_r535_navbisect\`
`nav_bisect.py`（全中文注释，命令行 `--vmf --nav --stats --out`，换 `.nav` 即可复算）+ `nav_bisect_r533.json/md`、`nav_bisect_r534.json/md`、`nav_bisect_compare.md`、`README.md`。

每条非主 area 都带 `support.solid_id`（VMF 里那个 brush 自己的 `"id"`）、容器（`worldspawn` / `func_detail`）、面材质、贴面高差 `dz`、贴合等级（`TIGHT` ≤24u / `LOOSE` >24u），地形件还带 4 邻格"缝"（方向 + 邻块 `solid_id` + Δz）。**无一条靠坐标猜**：`no_candidate = 0`。

### 5.1 分类（计数闭合，脚本自检 PASS）

| 分类 | A 楔形基线 | C 位移面首图 | Δ |
|---|---|---|---|
| TERRAIN | 424 | 328 | −96 |
| IN_BUILDING | 85 | 25 | −60 |
| NEAR_BUILDING | 8 | 10 | +2 |
| 合计 | **517** | **363** | **−154** |

相对高差（`z − 主网 z p10`；主网 z p10：A 204.7 / C 193.4）：A p50 148.8 / p90 240.8 / ≥200u **172** 条；C p50 160.0 / p90 277.7 / ≥200u **126** 条。

### 5.2 517 → 363 少在哪（精确到 brush 与楼号）

- **楼内 −60 全部是"接入主网后消失的地板平台"**：
  - 楼0：26 条，支撑 solid `5324`×19、`5310`×7（worldspawn，`blacktop_ext_04`，面 z 192.0，dz=0，TIGHT）
  - 楼16：33 条，支撑 solid `7774`×16、`7788`×17（同材质，面 z 424.0，dz=0，TIGHT）
  - 楼21：1 条，支撑 solid `20272`（func_detail，`blend_concrete_01`，dz=0，TIGHT）
  - 三组 26+33+1 = 60，与 85→25 完全闭合。
- **地形 −96**：连片路面/路缘并入主网。**没有删任何 nav 区**（C 版 area 总数从 8,161 涨到 8,846）。
- **NEAR_BUILDING 净 +2**：楼11 8→9、新增楼17 1 条；楼14 的 14 条两版原样都在。

### 5.3 C 版残余 363 的构成（决定下一步该修什么）

| 支撑族 | 条数 | 说明 |
|---|---|---|
| ROAD | 151 | 路面 |
| CURB | 86 | 路缘 |
| BUILDING_FLOOR | 66 | 楼内地板 |
| ROAD_MARKING | 28 | 路面标线 |
| BLEND_GROUND | 20 | 混合地面 |
| PAVEMENT | 9 | 人行道 |
| NATURE | 2 | 纯自然地面 |
| BUILDING_WALL | 1 | 墙面（异常件，值为 1） |

**最大的 5 个残余分量共 243 条（占 363 的 67%），全部是路面/路缘/标线，且 `dz` p50 ≈ 0.1u、100% `TIGHT`、无地形缝**：rank2 115 条（ROAD 59 / CURB 54 / MARKING 2，16 个 brush：func_detail `16600`/`16698`/`16649`/`16544` + worldspawn 路缘 `6711`/`6681`/`6675`/`6669`/`6645`/`6663`/`6699`/`6651`/`6657`/`6687`/`6705`/`16747`）、rank3 39、rank4 36、rank5 27、rank6 26。

→ **结论：这些不是"悬空/地形太陡"，是自成一片、与主网之间没有可走通连接的路面段。** 对它们做"陡坡"是错的药——该做的是在它们与主网相邻处开缓坡/接路（与裁定2-A 同一手法）。

### 5.4 残余楼内 25 条（4 栋）的落差实测

| 楼号 | 条数 | 支撑 solid | 面 z | dz | 贴合 |
|---|---|---|---|---|---|
| 14 | 14 | `9055`（`blacktop_ext_04`） | 572.6 | **166.6** | LOOSE |
| 24 | 6 | `10595` | 368.0 | 44.9 | LOOSE |
| 25 | 2 | `10749` | 367.0 | 45.0 | LOOSE |
| 22 | 3 | `10287` | 438.0 | **0.0** | TIGHT |

楼14 需要远超 3 级（48u）的台阶；楼24/25 在 45u 量级、3 级踏步理论够但实测仍断，须到门口实测踏步面；**楼22 的 dz=0，根本不是高差问题**（地板与自己平台齐平却仍孤立），要另查门洞/墙体。

---

## 6. 门禁改造（R535-8：分数落盘 + 新增过暗判据）

### 6.1 `QUALITY_SCORE` 从"只打印"改成"落盘"

改动前 `gate.ps1` 算完 `$score` 后只写控制台，JSON 里只有判据数组——事后无法回答"这张图当时多少分、几条 UNKNOWN"。现在 JSON 顶层变成对象：

```json
{ "schema": "gate.ps1/2", "generated": "...", "vmf": "...", "nav": "...", "bsp": "...", "shots": "...",
  "quality_score": 85.5,
  "score_breakdown": { "nav": 25, "mat": 20, "expo": 8, "door": 15, "vrad": 3, "roof": 15 },
  "counts":  { "total": 24, "pass": 21, "not_met": 2, "unknown": 0, "mismatch": 0, "info": 1 },
  "thresholds": { ... }, "results": [ ... ] }
```

同时另存 `<名字>.results.json`（纯判据数组），老脚本按 `$g[0].'状态'` 读第一行的写法不受影响。

`counts.info` 单独计 informational 行；`$notMet` 与控制台口径都排除 INFO，**INFO 不计入 NOT_MET**（裁定 1）。

### 6.2 新增 `shot.too_dark`（补判据，不是放宽）

| 项 | 内容 |
|---|---|
| 判据 | 单张截图亮度均值 `mean < 40` 判废，**允许 0 张** |
| 实现 | `THRESH.dark_mean_min = 40.0`；读像素时顺手累加亮度均值，与 `p_any250` 同一次读图完成，无额外开销 |
| 与分数关系 | 曝光维改成"过曝 + 过暗两侧都要 PASS"；任一侧 UNKNOWN → 该维 0 分，任一侧 NOT_MET → 该维打 5 折 |
| 首图实测 | **11/36 张暗片**，最暗 `D3_d_…198.5_下` mean=4.4；楔形版 0/36 |

### 6.2b 裁定 1：`visual.facade_coverage` 降级为 informational

它答的是"每栋楼有没有 ≥2 类立面面片"，是结构检查，不承担视觉验收。首图 33/33 全 PASS
而立面实际纯黑，正是这条越界的后果。现在它的状态固定为 `INFO`，仍占一行、仍打印 100%（33/33），
但不计入 NOT_MET、也不参与加权。视觉亮度验收改由两条承担：

- `shot.too_dark(mean>=40)`——实拍侧，抓单张废片；
- `light.brush_luma(零<=30%,均亮>=60)`——离线侧，读 BSP 的 `lighting` lump，直接判"这图能不能看"。

### 6.2c 裁定 2：新增 `light.brush_luma`（把 lightprobe 接进门禁）

| 项 | 内容 |
|---|---|
| 判据 | LIGHTING lump 零字节占比 ≤30% **且** 有光图面平均亮度 ≥60 |
| 调用 | `gate.ps1 -Bsp <编好的 bsp>`；C# 内联解析（14,900+ 面逐 luxel 采样在毫秒级），整轮门禁 14.6s |
| 口径 | 与本节第 7.2 节四版数据完全一致（全部带光图的面，含位移面） |
| 不误伤验证 | 首图（位移面版）NOT_MET 零 93.9% / 均亮 8.3；A 楔形版 PASS 零 13.8% / 均亮 120.6；C′ 去位移面重编 PASS 零 13.6% / 均亮 117.5 |
| 与分数关系 | 并入"光照"维：不达标把该维压到 0.3（只收紧，不改权重） |

这条的价值是**离线 1 秒判完，不必先拍 216 张**——今晚要是早半小时有它，36 张废片就不会产生。

### 6.3 封版门槛现在长什么样

同一套参数（`-Vmf -Nav -Bsp -VbspLog -VvisLog -VradLog -Shots -Json`）重跑首图：

```
PASS 21 / NOT_MET 2 / UNKNOWN 0 / MISMATCH 0 / INFO 1   （共 24 行，其中 23 条可判定）
QUALITY_SCORE = 85.5 / 100   (nav=25 mat=20 expo=8 door=15 vrad=3 roof=15)
```

- **UNKNOWN = 0**：vrad 日志、实拍截图、BSP 都喂进去了，`light.vrad_parallel_warns=0`、`shot.overexposed worst=3.50%`、`light.brush_luma` 均有结论。
- **MISMATCH = 0**：`mat.crosscheck` mat.mjs 13.58/38.63 vs qprobe 13.58/38.62，Δ=0.01pp。
- **NOT_MET = 2**：`shot.too_dark`（11/36 张暗片）与 `light.brush_luma`（零 93.9% / 均亮 8.3）。两条说的是**同一件事的两个观测面**——光图是空的（见第 7 节），不是口径问题；封版时都必须变成 0。
- **INFO = 1**：`visual.facade_coverage` 100%（33/33），裁定 1 降级，不计入 NOT_MET。
- 楔形基线（A）同参数：PASS 21 / NOT_MET 2（`nav.main_ratio` 0.9366、`shot.overexposed` worst 42.18%）/ INFO 1，`light.brush_luma` PASS 零 13.8% / 均亮 120.6，0 UNKNOWN。

**条数口径（裁定 4，写死）**：门禁共 **24 行 = 23 条可判定 + 1 条 informational**。以后一律这么写，
不许再出现"22 条"这种两套口径。历史快照（如 `r533_first_map_medium.md` 里"22 条判据：19 PASS / 1 NOT_MET / 1 UNKNOWN / 1 MISMATCH"）
是当时 22 条口径下的真实记录，**数字不改**，只加注说明。

### 6.4 `gate_run1~4.err.log` 连着四次失败的根因（记账，防再踩）

| run | 报错 | 根因 |
|---|---|---|
| 1 | `Get-FileHash` CommandNotFoundException | `Get-FileHash` 属 `Microsoft.PowerShell.Utility`，Windows PowerShell 5.1 在 `$PSModuleAutoLoadingPreference='None'` 时不自动加载该模块 → 命令不存在。已在 gate.ps1 内置纯 .NET `Get-Sha256Hex()` 顶替（注释写明这是垫片，正解是别关模块自动加载） |
| 2 | gate.ps1 收到位置参数、`-VvisLog` 被当值 | wrapper 用数组 splat 透传，开关型参数被展开成位置参数 |
| 3 | 不存在 `-LiteralPath` 参数 | wrapper 给 gate.ps1 传了它没有的参数 |
| 4 | 同 run1 | 同 run1（wrapper 未换） |
| 5 | 成功 | 换成显式命名参数 + `Get-Sha256Hex` |

**下张图前自查三条**：① 只用显式命名参数调 gate.ps1；② 别在调 gate 的会话里关模块自动加载；③ gate.ps1 里不再出现 `Get-FileHash`。

---

## 7. P0 定案：立面纯黑不是立面问题，是位移面版整图 brush 光图失效

### 7.1 结论

**33 栋楼立面纯黑，不是材质、不是曝光、不是天空盒把楼包住，而是这一版 BSP 的 brush 光图数据基本是空的。** 立面只是最大的几块受光面，所以看起来像"整栋楼黑"。

### 7.2 量化证据（读 BSP 的 lighting lump，逐面取均亮，按材质聚合）

| 版 | lighting lump 零字节占比 | 有光图面数 | 均亮 <24 的"纯黑面" | 面平均亮度 |
|---|---|---|---|---|
| A 楔形基线 `_r533_medium` | 13.8% | 13,773 | 5.6% | 121.1 |
| **C 位移面首图 `_r534_medium`** | **93.9%** | 14,914 | **91.2%** | **8.3** |
| C′ 同生成器输出去掉位移面重编 `_r534_nodisp` | 13.6% | 14,892 | 8.4% | 117.9 |
| C″ 位移面 + 改 ambient 参数 `_r534_amb` | 93.9% | 14,914 | 90.5% | 9.5 |

按材质看 C 版（同一张图内全材质一起黑，不是某一种材质）：

```
concrete/cinderwall02     5358 面 / 黑 4765 / 均值 10.8
coord2map/facade_concrete 1362 / 1315 / 3.2
coord2map/brick            516 /  514 / 1.0
coord2map/roof             462 /  462 / 0.2
coord2map/window_glass     925 /  917 / 1.3
nature/dirt_ext_01         713 /  700 / 1.6
```

实拍侧同向：A 版 36 张 mean 73.5–220.2、`p_dark` 全 0；C 版 36 张 mean 4.4–161.4、`p_dark` 中位 0.5。同机位 D1 前视分区测：A 左楼 192.6 / C 左楼 50.6，而天空 105.5→150.6、树 145.0→206.7（树是 `prop_static`，走 leaf ambient 通道，所以反而正常）——**只有 brush 面黑、道具不黑**，这是"光图通道坏了、道具通道没坏"的典型指纹。

### 7.3 四问逐条回答

| 问 | 结论 | 证据 |
|---|---|---|
| ① 立面材质是否带 `$unlit`/`VertexLitGeneric`/`%tooltexture` | **不是** | `coord2map/brick.vmt`、`facade_concrete.vmt` 都是普通 `LightmappedGeneric` + `$basetexture` + `$surfaceprop`；材质索引 24 种全命中、`missing=0`；且楔形版同材质立面正常发亮，若是材质锅 A 版也该黑 |
| ② 立面 brush 归属 / 是否被天空盒包住 | **不是** | 两版 D1 机位 1,600u 内的立面 solid 全是 `func_detail`、材质名逐字相同（`concrete/cinderwall02` + `coord2map/facade_concrete`）；`toolsskybox` 封顶 z=4,412，全图立面最高 z=980、屋顶最高 1,693 —— **没有一栋楼捅出天空盒**；无 `.lin` 泄漏文件，vbsp 日志无 leak |
| ③ `env_tonemap_controller` 是否把暗部压死 | **不是** | 两版 `env_tonemap_controller`/`light_environment`/`env_sun`/`shadow_control` 键值逐字相同（仅 origin z 差 4.2u：1,115.69 vs 1,119.89）；更关键的是 **lightmap 数据本身就是零**，曝光曲线改不了数据；1:21 的 `_r534_amb` 专门改光照参数重编，仍是 93.9% 零 / 90.5% 黑面 |
| ④ 同材质同光照下楔形版立面有没有光 | **有** | 同机位 `D1_f`：楔形版立面均亮 129.6、实拍可见砖纹/玻璃/瓦；位移面版 10.8、实拍纯黑只余白窗块。`_r534_nodisp`（同生成器输出，仅去掉位移面）重编后光图恢复正常（13.6% / 8.4% / 117.9）→ **唯一变量是位移面地形** |

### 7.4 判断边界（不许当已定案的部分）

已证：**位移面版 BSP 的 brush 光图几乎全空，且只在带位移面时出现。**
未证：**为什么**。已排除材质、曝光参数、天空盒包裹、泄漏、`lightofs` 分配（三版 `lightofs` 零重复占用、最大重叠 1）。

可疑点（有数据未证实，属假设不属结论）：

- 位移面吃掉 90% 光图预算：`disp_lmsamples = 1,664,100`（225 个 `dispinfo`，占 `lightdata 7,415,880` 约 90%），位移面 `lightmapscale=16`、其余 brush 面统一 32。vrad 只用 55s 跑完（A 版 46s 且要点 13,773 个面），用时与"点完 166 万个位移面 luxel"不相称。
- `dispinfo` 本体结构正常：225 块、`power=3`、normals/distances 皆 9 列、vbsp 报 `disp_verts 18,225 / disp_tris 28,800` 自洽，无 lightmap 相关告警。
- 道具通道（leaf ambient 79% 非零、均值 168.8）与光图通道分离，是"病灶在光图"最有力的旁证。

### 7.5 下一步（要编译口，交引擎线；主代理不占编译口）

1. **vrad-only 重跑**（不动 vbsp/vvis，约 25s）：`vrad -both -game <L4D2> _r534_medium\golden_medium.bsp`，再跑 `python _r535_lightscan.py <新的 bsp>`。
   - 零字节占比跌回 15% 量级 → 00:22 那份 BSP 是残缺产物，问题在编译流程被抢占，不在生成器。
   - 仍 90% 量级 → vrad 在这种位移面规模上确实点不出光，转 2。
2. **位移面 luxel 规模二分（VMF 已备好，未编译）**：`D:\L4D2_Work\_r526\pending\_r534_lm64\golden_medium_lm64.vmf`
   —— 只把 225 个位移面 side 的 `lightmapscale` 从 16 改成 64（luxel 数降到约 1/16），几何/材质/光照参数/rng 全不动，
   同目录 README 写了编译命令与三种结果各自怎么走。若 PASS，生成器就把"位移面 lightmapscale 默认 64"写成规则。
3. 上述任一定案前，**216 张实拍不得开始**——否则拍出来立面全是黑剪影。

**门禁侧已落地（裁定 1 / 2）**：`visual.facade_coverage` 降级为 informational（不再承担视觉验收）；
新增 `light.brush_luma(零<=30%,均亮>=60)` 直接读 BSP 光图，离线秒级判定，不必先拍 216 张——
A 楔形版 PASS（13.8% / 120.6）、C′ 去位移面 PASS（13.6% / 117.5）、C 位移面版 NOT_MET（93.9% / 8.3），三档不误伤。

工具（全部只读、可复跑，已收进仓库 `tool\lightprobe\`）：`_r535_lightscan.py`（批量扫 BSP 光图黑化度）、`_r535_bsp_light.py`（按材质聚合黑面）、`_r535_vmfdiff.py`（两版材质/实体/光照键值 diff）、`_r535_skycap.py`（天空盒封顶 vs 建筑顶高）、`_r535_blackwall.py`（指定机位附近立面 solid 的材质与容器）。