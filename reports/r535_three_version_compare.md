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

## 3. nav 现状（首图 C）

- `.nav`：`_r526\pending\_r534_medium\golden_medium.nav` 19,779,021 B，mtime 2026-12-15 00:16:36
- 对应 BSP：`golden_medium_navgen.bsp` 11,610,914 B（= nav 头 `bsp_size`），mtime 00:14:56，晚于 `golden_medium.vmf` 的 23:38:39（此后 VMF 未再改动）→ 这份 nav 就是当前 VMF（含 132 块路肩缓坡 + 3 级入口踏步）跑出来的
- 结果：`areas 8,846 / edges 36,926 / components 56 / main_component 8,483 / main_ratio 0.9590 / dangling_refs 0`
- 非主 area 从 A 版的 517 降到 **363**；**注意这是"版间对比"不是"修前/修后对比"**——地形从楔形换成位移面，地图本体已不同，且 area 总数从 8,161 涨到 8,846（`areas` 字段），不存在"删 nav 区换比率"的操作。

## 4. 缺口（未验证项，不许当已通过）

1. **两处几何修复对 nav 的净效应未隔离**：需要"楔形 + 修复"（B）也跑一次 navgen，与 A 做同地形 A/B。B 目录目前无 `.nav`。
2. `light.vrad_parallel_warns`：三版都 UNKNOWN（未跑 vrad）。
3. `shot.overexposed<=0.25`：三版都 UNKNOWN（无实拍截图）。
4. `QUALITY_SCORE` 只在 `gate.ps1` 控制台输出，未写进 `gate_r535.json`；本表数值取自控制台输出（A/B 53、C 78），若要长期留档应把分数落进 JSON。
5. 363 个非主 area 的分类归因见第 5 节（`_r535_navbisect\`），不混进主表。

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