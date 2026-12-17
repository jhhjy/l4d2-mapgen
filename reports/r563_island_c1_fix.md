# R563 island_c1 —— vbsp bounds 报错修复 + nav 连通率诊断报告

- 时间：2026-12-16（本地）
- 范围：batch15 第 7 图 island_c1（seed 2021，`--terrain proc --island --street-world`）
- 本轮结论：**partial** —— bounds 报错已消除并经干净编译验证；nav.main_ratio 仍为 0.9487（<0.95），只完成定位诊断，未在本轮改动几何。
- 纪律：未改 `coord2map.mjs`（metro 分支并发，未触碰）；未放宽 `gate.ps1` 任何阈值；代码改动均带中文注释。

## 1. 基线（修复前，备份于 `_r563_recheck\c1\before\`）

| 判据 | 状态 | 数值 |
|---|---|---|
| vbsp.dup_plane+bounds+notloaded=0 | NOT_MET | dup=0 **bounds=4** notloaded=0 |
| nav.main_ratio≥0.95 | NOT_MET | areas=6142 edges=27094 comps=39 main=5827 **ratio=0.9487** |

bounds=4 对应 vbsp.log 里 2 个编译段、每段 2 行 `Brush 19931: bounds out of range`（同一把刷子被打印两次）。

## 2. 根因排查

### 2.1 vbsp 源码判定口径（本地源码核对）

- 判定位置：`l4d2_src\l4d2_src-main\utils\vbsp\map.cpp:747-753`（`MakeBrushWindings`）。
- 口径：把每把刷子各侧面平面求交得到 winding 顶点，任一坐标 `< MIN_COORD_INTEGER` 或 `> MAX_COORD_INTEGER` 即报 `bounds out of range`。
- 上下限：`public\worldsize.h:19-20`，`MAX_COORD_INTEGER=16384`、`MIN_COORD_INTEGER=-16384`。
- 报错里的 `Brush %i` 取 VMF solid 的 `"id"` 字段（`map.cpp:3451-3453` `LoadSolidKeyCallback`），不是 side 序号。

### 2.2 复现与定位

- 三图 VMF 扫描：c1 有 **12 个空 `solid` 桩**（`solid` 关键字后不紧跟 `{`、无任何 side），c2/c3 均为 0。
- 复现实验：把清洗前 `gen\island_c1.vmf` 复制到临时目录跑旧版 sanitize，结果同样留下 12 个空桩、行号与线上一致（386936–386958）。
- 旧版 `sanitize_vmf.py` 的 `iter_solids` 把删除区间起点写成 `m.end() - 1`（开括号位置），而不是 `m.start()`（`solid` 关键字位置）。整块删除时只删了 `{ … }`，`solid` 关键字和空白被留在文本里 → 空桩。vbsp 解析这种零面退化刷子即越界/无可见面报错。
- 补充事实（已排除的方向）：
  - 不是 ocean_flat 海面板本身：c2/c3 海面板坐标分布与 c1 几乎相同（最大坐标同为 10948.41），但 c2/c3 bounds=0。
  - 不是零厚度 brush：三图面数分布一致（6 面 3460/3422、5 面 192、10 面 9），无零厚度特例。
  - 被删的 12 把是 NE 路肩/路面楔形（blacktop 系，例如 x[-154,136] y[1455,1886] z[766,877]），sanitize 判定为"平面围不出有限体积"的开口刷子；它们本就不构成可走几何。

### 2.3 日志污染的第二层问题

即使空桩修掉，sanitize 的检测性 vbsp 直接在输出目录编译，引擎会在 VMF 旁追加写 `<name>.log`（多次调用是追加）。这份检测日志和最终 `build.ps1` 的编译日志混在一起，门禁按整篇日志数 `bounds out of range` 时，会把检测阶段的开口刷子噪声算到成品头上（刷新前 `.vbsp.log` 共 18 个 Loading 块，其中 4 块带 bounds）。

## 3. 改动点（全部在 `tool\sanitize_vmf.py`）

1. **删除区间起点修正**：`iter_solids` 产出的 `start` 改用 `m.start()`（`solid` 关键字开头），整块删除不再留空壳。
2. **防御性空桩清扫**：新增 `strip_orphan_solids()`，收尾时删掉任何 `solid` 后不紧跟 `{` 的残留空桩（删除边界/历史产物兜底）。
3. **检测编译临时目录隔离**：`compile_bsp()` 改为把 VMF 复制到 `tempfile.mkdtemp` 临时目录跑 vbsp，读完 BSP 平面后 `rmtree`；输出目录只留最终 `build.ps1` 的编译日志，检测噪声不再进门禁计数。

## 4. 修复后验证（离线 + 独立重编）

### 4.1 临时目录复跑（`_r563_recheck\c1\repro3\`）

- sanitize：第 1 轮删 12 把，第 2 轮无开口刷子收工；目录内无残留 `.bsp/.prt/.log`。
- 空桩扫描：solids=3661，空桩 **0**（c2=3623、c3=3551 对照）。
- 干净 vbsp 编译：**EXIT=0，bounds=0，dup=0，notloaded=0**（`repro3\vbsp_fresh.log`）。

### 4.2 输出目录独立重编（`_r563_final\island_c1\`）

- 清掉陈旧阶段日志后单独跑 `build.ps1`：vbsp → vvis -fast → vrad -both 全过，bsp 21,275,128 B。
- 刷新后 `island_c1.vbsp.log`：**单 Loading 块，bounds=0，dup=0，notloaded=0**。
- 重跑全量门禁 `gate_full.results.json`：

| 判据 | 修复前 | 修复后 |
|---|---|---|
| vbsp.dup_plane+bounds+notloaded=0 | NOT_MET（bounds=4） | **PASS（dup=0 bounds=0 notloaded=0）** |
| gen.brush_planes_unique | PASS dupPlanes=0 / solids=3673 | PASS 同左 |
| gen.bbox_in_range(±32768u) | PASS maxCoord=10,948u | PASS 同左 |
| vvis.portal≤32768 | PASS 10628 | PASS 10639 |
| nav.main_ratio≥0.95 | NOT_MET 0.9487 | **NOT_MET 0.9487（未变）** |

> 注：本轮全链在实拍阶段被中断，刷新门禁时复用了混有旧片/部分新片的 shots 目录，`shot.too_dark` 出现 4/36 暗片（最暗 mean 35.68）；这不是受控复测结果，需下一轮干净重跑重新拍 36 张后再判。

## 5. nav 连通率诊断（未修复）

### 5.1 孤立分量分布（`navgen\island_c1.gen.nav`，navtool 解析）

主分量 5827 / 6142 = 0.9487；要过 0.95 需主分量 ≥5836，即至少并入 9 个区。主要孤立簇：

| 分量 | 区数 | 质心 (x,y) | 均高 z | z 范围 | 距主分量水平 / 高差 | 位置判读 |
|---|---|---|---|---|---|---|
| rank2 | 63 | (1686,2130) | 706 | 679–747 | dH 235 / dz 31 | NE 高地台地 |
| rank3 | 51 | (997,1964) | 820 | 804–845 | dH 125 / dz 28 | NE 高处平台 |
| rank5 | 21 | (1292,2017) | 776 | 774–791 | dH 114 / dz 25 | NE 台地次块 |
| rank8 | 17 | (1777,1733) | 734 | 697–813 | dH 128 / dz 38 | NE 台地次块 |
| rank4 | 30 | (-1286,-1912) | 566 | 558–575 | dH 162 / dz 25 | SW 高地 |
| rank6 | 20 | (-1097,-1829) | 605 | 599–610 | dH 107 / dz 26 | SW 高地次块 |
| rank9 | 12 | (-1923,-2519) | 433 | — | dH 148 / dz 41 | SW 边缘 |
| rank7 | 19 | (1890,3290) | 62 | — | dH 85 / dz 62 | 海岸低带 |

### 5.2 与 c2/c3 对照

| 图 | areas | comps | main | ratio | 最大孤立簇 |
|---|---|---|---|---|---|
| island_c1 | 6142 | 39 | 5827 | **0.9487** | NE 簇合计约 152 区 + SW 簇约 62 区 |
| island_c2 | 6482 | 41 | 6227 | 0.9607 | SW 43 + 30，无对等 NE 高地簇 |
| island_c3 | 6234 | 25 | 6124 | 0.9824 | 仅 23/16 等海岸小条 |

### 5.3 判读与已排除

- 割裂集中在 **NE 高地台地**（约 152 区）与 **SW 高地**（约 62 区）：孤立区与主分量高差 25–38u、水平距离 107–235u，符合"台地/路面之间存在超过 nav 可攀爬台阶（≈34u）的崖带或围墙"的特征；不是海面或道具把可走面隔开。
- 已排除：与 sanitize 删刷无直接因果——被删的 12 把是开口退化楔形，本就不承载 nav；海面板三图一致，不是割裂来源。
- 本轮未改地形/道路生成参数，nav 数字确定性地保持 0.9487。

## 6. 下一步（子代理建议，待主代理裁定；本轮未执行）

1. **NE/SW 台地连通**：对照 c2/c3 同坐标几何，定位 c1 种子 2021 在 NE 高地放置的道路/建筑为何把台地围成孤岛；保证相邻台地之间由可走坡道衔接，台阶差控制在 nav 可攀爬范围内（≈34u 以内），消除 >34u 的崖带断口。
2. **生成器侧收口退化路肩楔形**：12 把开口刷子出自路肩落地形的近退化棱柱；宜在 `coord2map.mjs` 路肩/路面生成处收口，避免依赖 sanitize 事后删除（本轮按最小锚点只动了清洗器）。
3. 几何改动后走单图全链 `batch15.ps1 -Only 7` 干净重跑（nav timeout 1500s），重新出 36 张实拍并复核 `nav.main_ratio≥0.95` 与 `shot.too_dark` 两项。

## 7. 证据清单

- 修复前基线：`D:\L4D2_Work\_r563_recheck\c1\before\gate_full.results.json`、`island_c1.vbsp.log`（bounds=4）、`nav_stats.json`（0.9487）
- 修复后门禁：`D:\L4D2_Work\_r563_final\island_c1\gate_full.results.json`、`gate_static.results.json`、`island_c1.vbsp.log`（bounds=0）
- 离线复现：`D:\L4D2_Work\_r563_recheck\c1\repro3\c1.vmf` + `vbsp_fresh.log`（EXIT=0 / bounds=0）；`D:\L4D2_Work\_r563_recheck\c1\clean_test\`
- 源码依据：`D:\L4D2_Work\l4d2_src\l4d2_src-main\utils\vbsp\map.cpp:747-753`、`public\worldsize.h:19-20`
- 改动文件：`D:\L4D2_Work\repo\tool\sanitize_vmf.py`

```json
{"line":"island_c1","verdict":"partial","changes":["tool/sanitize_vmf.py: iter_solids 删除区间起点改用 m.start()，删除整块 solid 不再留空壳","tool/sanitize_vmf.py: 新增 strip_orphan_solids() 防御性清扫空 solid 桩","tool/sanitize_vmf.py: compile_bsp 改为临时目录隔离检测编译，检测 vbsp 日志不再污染输出目录门禁计数"],"gate_before":{"nav_main_ratio":0.9487,"areas":6142,"edges":27094,"components":39,"main_area":5827,"vbsp_bounds":4,"vbsp_dup":0,"vbsp_notloaded":0},"gate_after":{"nav_main_ratio":0.9487,"areas":6142,"edges":27094,"components":39,"main_area":5827,"vbsp_bounds":0,"vbsp_dup":0,"vbsp_notloaded":0},"report":"D:\\L4D2_Work\\repo\\reports\\r563_island_c1_fix.md","evidence":["D:\\L4D2_Work\\_r563_recheck\\c1\\before\\gate_full.results.json","D:\\L4D2_Work\\_r563_final\\island_c1\\gate_full.results.json","D:\\L4D2_Work\\_r563_final\\island_c1\\island_c1.vbsp.log","D:\\L4D2_Work\\_r563_recheck\\c1\\repro3\\vbsp_fresh.log","D:\\L4D2_Work\\l4d2_src\\l4d2_src-main\\utils\\vbsp\\map.cpp:747-753"],"blocked":"nav.main_ratio 仍 0.9487（<0.95）：NE 高地台地约 152 区、SW 高地约 62 区被 >34u 崖带/围墙割裂；本轮未改地形/道路几何，需下一轮生成器侧收口退化路肩楔形并补台地坡道衔接后干净重跑复测。另：刷新门禁复用了中断重跑的混合 shots 目录，shot.too_dark 非受控复测。"}
```

## 8. 第二轮（nav.main_ratio → ≥0.95）

### 8.1 进展与阻塞

- 本轮**未启动** left4dead2 / navgen / 实拍 / batch15：同 Root 的 city_c3 批次（PID 42276）于 19:18:44 实拍时卡在 `STEAMAUTH ... failure code 8 / No Steam logon`，用户已手动杀进程；共享锁 `D:\L4D2_Work\_r563_final\.batch_lock` **未删除**，留待父代理排查 Steam 后放行重跑。
- 第二轮代码改动已落盘并通过 `node --check`（exit=0）；门禁复测待父代理 OK 后执行 `powershell -File D:\L4D2_Work\repo\tool\batch15.ps1 -Root D:\L4D2_Work\_r563_final -Only 7`。

### 8.2 第二轮诊断补充（`navgen\island_c1.gen.nav` 解析）

- 主分量 5827 / 6142 = **0.9487**；过 0.95 需主分量 ≥5836（至少再并入 9 区）。
- 新证据：主分量并非上不去高地——main 内 z>700 的区有 **1972** 个；NE 矩形内 main 区 **51** 个，z 709~925。即孤立的 NE/SW 台地是**高地内部局部斑块**被局部陡坡/台阶/边墙割裂，而不是整面山坡 nav 走不上去。
- NE 孤立：rank2 63 + rank3 51 + rank5 21 + rank8 17 ≈ **152 区**（z 679~841）；SW 孤立：rank4 30 + rank6 20 + rank9 12 ≈ **62 区**（z 433~605）。另有 rank7 海岸低带 19 区、rank10~17 远缘小条与少量塔楼/孤岛小簇。
- 静态未坐实项：仅凭 VMF 材质普查与 nav 分量质心，尚未逐面定位把台地隔开的那道具体崖带/边墙（NE 邻域材质为 blacktop 路面 + nodraw 棱柱侧墙，未见建筑砖墙）。按不确定原则，不把未证实的面写成根因。

### 8.3 改动（仅 island 分支，最小锚点）

- `tool/coord2map.mjs` island 覆盖块：`terrainFeature` 95 → **150**（地貌尺度放宽，山脊/坡面波长变宽、坡度变缓）；`terrainAmp` 32m 保持不动，保留双峰轮廓。
- 作用域：`if (opt.island)` 内，仅海岛图生效；未触碰 city/metro/farm/maze 路径；未放宽 `gate.ps1` 任何阈值。
- 性质：假设驱动的参数微调；割裂面尚未在静态几何逐一坐实，效果以放行后门禁复测为准。

### 8.4 当前盘上门禁（基线，改动后尚未重编复测）

| 判据 | 状态 | 数值 |
|---|---|---|
| nav.main_ratio≥0.95 | NOT_MET | 0.9487（areas 6142 / edges 27094 / comps 39 / main 5827） |
| vbsp.dup+bounds+notloaded=0 | PASS | dup=0 bounds=0 notloaded=0 |
| shot.too_dark(mean≥40) | NOT_MET | 暗片 4/36（混合 shots 目录，非受控复测） |

```json
{"line":"island_c1","round":2,"verdict":"partial","changes":["tool/coord2map.mjs: island 覆盖块 terrainFeature 95→150（放宽地貌尺度，山脊/坡面变缓，降低台地局部陡坡割裂）；terrainAmp 32m 不动","改动仅 opt.island 分支生效，未触碰 city/metro/farm/maze；未放宽 gate.ps1 阈值"],"gate_after":{"nav_main_ratio":0.9487,"areas":6142,"edges":27094,"components":39,"main_area":5827,"vbsp_bounds":0,"vbsp_dup":0,"vbsp_notloaded":0},"blocked":"第二轮门禁复测未执行：同 Root city_c3 批次卡在 Steam 鉴权（No Steam logon），进程已被用户手动终止；.batch_lock 保留未删，待父代理排查 Steam 并放行后跑 batch15.ps1 -Only 7 复测。当前改动为假设驱动的参数微调，割裂面未在静态几何逐一坐实，nav 0.9487 仍 <0.95。shot.too_dark 复用了中断重跑的混合 shots 目录，非受控复测。"}
```

## 9. 第三轮（全链复测，中断于 navgen）

### 9.1 结论

- 第三轮全链在 **navgen 阶段中断**：本编译产物被引擎拒载（`Host_EndGame: Map coordinate extents are too large!!`），nav 未重新生成，实拍未执行。**本轮未能复测** nav.main_ratio 与暗片。
- 静态门禁（本 build）：score **60/100**，pass 18 / NOT_MET 2 / UNKNOWN 3 / INFO 1。NOT_MET：① `vbsp bounds=1`；② `visual.family_ok=4 类`（缺 glass，round-1 为 5 类）。UNKNOWN：nav / 曝光 / 暗片（对应阶段未走到）。

### 9.2 阻塞证据

- `island_c1.vbsp.log`：`Brush 19532: bounds out of range`（solids=3548，maxCoord=10,948u，dup=0 notloaded=0）。
- Brush 19532 材质 `nature/dirt_ext_01`（地形土坡楔形），三面顶点：(-573.66,-107.04,721) / (-747.05,86.03,643) / (-575.05,87.26,721)，位于岛西部 x∈[-747,-573]、y∈[-107,87]、z∈[643,721]。近退化平面外推 winding 越界，vbsp 补 ±99,999 封口面 → world 包围盒越界 → 引擎拒载。
- 当前 VMF 全顶点扫描：max |x|=|y|=10,948.4、|z|=6,208.0，**无顶点 ≥16,000**；越界来自退化面外推，而非单点超界坐标。
- navgen：`navgen\island_c1.gen.nav` 仍是 **18:42:06 旧件**（未刷新），`nav_stats.json` 未更新；实拍 `shots\b1` 仍为 19:00:20 旧片。
- 批次在 navgen 等待游戏退出处挂起（navTimeout 1500s）；已由本代理停止后台任务、退出 left4dead2。锁 `.batch_lock` 已移至 `D:\L4D2_Work\_r563_archive\stale_locks\batch_lock_island_c1_r3`（归档，未永久删除）。

### 9.3 对照与待办

- 第一轮 sanitize 修了删除区间起点 + 空桩兜底 + 临时目录隔离；本 seed/参数组合仍漏过 1 把退化地形楔形。下一轮宜在**生成侧**收口退化地形/路肩楔形（定位 terrain-proc 楔形 emit 的近共面/近重合角并剔除或补偿），不能只依赖 sanitize 事后删。
- 第二轮改动（island `terrainFeature` 95→150，仅 `opt.island`）保留在 `coord2map.mjs`，**未经全链复测**；本轮中断前无法判断它对 nav 连通率的正负作用。
- 另需复查：本 build `visual.family_ok` 掉到 4 类、建筑 5/5 栋（round-1 为 7/7），是否与地形参数或地面材质分层有关。

### 9.4 复测门禁（本 build 静态 + 旧 nav 基线）

| 判据 | 状态 | 数值 |
|---|---|---|
| nav.main_ratio≥0.95 | UNKNOWN（未重生成） | 旧件 0.9487（areas 6142 / edges 27094 / comps 39 / main 5827） |
| vbsp.dup+bounds+notloaded=0 | NOT_MET | dup=0 **bounds=1** notloaded=0 |
| visual.family_ok≥5 | NOT_MET | 4 类（ground/wall/roof/nature，缺 glass） |
| shot.too_dark(mean≥40) | UNKNOWN | 未实拍 |

```json
{"line":"island_c1","round":3,"verdict":"failed","changes":["tool/coord2map.mjs: island 覆盖块 terrainFeature 95→150 保留待复测（第二轮改动，本轮未验证）"],"gate_after":{"nav_main_ratio":0.9487,"areas":6142,"edges":27094,"components":39,"main_area":5827,"vbsp_bounds":1,"vbsp_dup":0,"vbsp_notloaded":0,"visual_family_ok":4,"quality_score":60},"blocked":"第三轮全链中断于 navgen：Brush 19532（nature/dirt_ext_01 地形楔形）bounds out of range，退化面外推导致 world 包围盒越界，引擎报 Map coordinate extents are too large 拒载；nav 未重生成、实拍未执行。需生成侧收口退化地形楔形后再复测。锁已归档至 stale_locks/batch_lock_island_c1_r3。"}
```

## 10. 第四轮（离线诊断 + 门禁基线校正）

### 10.1 校正后的门禁基线（22:25 受控重跑）

- `gate_full.json`：score **75/100**，total 24，**PASS 22 / NOT_MET 1 / INFO 1**。
- 唯一 NOT_MET：`nav.main_ratio≥0.95` → areas=6142 edges=27094 comps=39 main=5827 **main_ratio=0.9487**。
- 其余全 PASS（vbsp bounds=0、材质占比/种类、门净距、vrad、屋面、雾、determinism 等）；INFO 为立面覆盖 100%（7/7 栋）。
- 实拍受控复测：`shots_b1_score.json` 36 帧，group_mean 131.55，worst_over 2.83%，最暗 79.97，**dark_count=0**。
- **校正结论**：第三轮看到的 `vbsp bounds=1` 与「4 暗片（D1_d 35.68 等）」均为**陈旧追加日志 / 混合 shots 目录假象**。bounds 行来自 20:52 旧 150m 编译残留在追加写的 `island_c1.log` 文件头；暗片来自中断重跑的混合 shots。受控复测后两项消失。`build.ps1` 已由组织者改为开跑前把旧 `<name>.log` 挪成 `.prev`，避免旧日志再被门禁计数。

### 10.2 离线几何普查（`gen.nav` + `island_c1.vmf`，探针 `_r563_recheck\c1\probe2.py`）

- 主分量 5827/6142 = 0.9487；过 0.95 需主分量 ≥5836（再并入 ≥9 区）。
- 主分量已上高地：main 内 z>700 区 **1972** 个，NE 矩形内 main 51 区（z709~925）。被割裂的 NE/SW 斑块是**高地内部局部孤立块**，不是整面坡走不上去。
- 三大孤立区 VMF 材质族普查（计数为 footprint 与 bbox 相交的笔刷数）：

| 孤立区 | 范围 (x/y/z) | road | terrain | building | 其它 |
|---|---|---|---|---|---|
| NE rank2/8 | x1350-1975 y1900-2375 z679-747 | 41 | 0 | 3 | skybox 5 / nodraw 4 / ocean 1 / trigger 1 |
| NE rank3/5 | x800-1425 y1750-2225 z774-845 | 38 | 3 | 3 | nodraw 4 / skybox 4 / ocean 2 |
| SW rank4/6 | x-1425..-975 y-2125..-1675 z518-629 | 30 | 3 | 2 | skybox 5 / nodraw 4 / ocean 1 |

- 判读：孤立斑块以**路面楔形**为主，夹杂少量建筑基础与稀疏地形面；静态 VMF/nav 层面**尚未坐实**把斑块隔开的是哪一类（位移面陡坡 / 路肩挡土墙 / 建筑围墙）。
- 远缘小簇 rank10-19（x4200-4725 等，z36-197）与零散 1 区小簇不计入主体；任一最小簇并入即可过线。

### 10.3 未落地改动 / 待实机确认

- 本轮**未改** `coord2map.mjs` 生成逻辑：静态证据不足以判定屏障类别，避免重复第三轮那种未验证的地形参数回摆。
- 待实机 navgen / 实拍坐实后，候选 island-only 方向（均只在 `opt.island` 分支生效，不动 city/metro/farm/maze）：
  1. **若屏障是路面路缘/挡土墙**：收窄 island 路缘抬升（现 `ROAD_LIFT=20`），让土路板贴近地形，消除局部 ≥18u 唇坎。
  2. **若屏障是位移面陡坡**：在 island 地形高度场对相邻格落差做限幅（≤ nav 可攀台阶），不放宽 gate 阈值。
  3. **若屏障是建筑围合**：检查起点/终点建筑 plinth 是否把高地台地封成孤岛，补可走衔接。
- 以上均需一次实机 `-Only 7` 复测验证；本轮离线无法证实成功率。

### 10.4 复测门禁（22:25 受控基线）

| 判据 | 状态 | 数值 |
|---|---|---|
| nav.main_ratio≥0.95 | NOT_MET | 0.9487（areas 6142 / edges 27094 / comps 39 / main 5827） |
| vbsp.dup+bounds+notloaded=0 | PASS | dup=0 bounds=0 notloaded=0 |
| shot.too_dark(mean≥40) | PASS | dark_count=0，最暗 79.97 |

```json
{"line":"island_c1","round":4,"verdict":"partial","changes":[],"gate_after":{"nav_main_ratio":0.9487,"areas":6142,"edges":27094,"components":39,"main_area":5827,"vbsp_bounds":0,"vbsp_dup":0,"vbsp_notloaded":0,"shot_dark_count":0,"quality_score":75},"blocked":"离线静态分析未能坐实 NE/SW 高地斑块的屏障类别（位移面陡坡/路肩挡土墙/建筑围墙之一），本轮未落地生成逻辑改动；需实机 navgen/实拍确认屏障类型后，再给只对 opt.island 生效的最小修法。其余门禁已 PASS，唯一未过为 nav.main_ratio 0.9487（≥0.95 需再并入 ≥9 区）。"}
```

---

## 11 第五轮离线诊断：邻近性 / 射线求交 / 表面归类（23:26 后，未改 repo）

**数据来源**
- nav：`D:\L4D2_Work\_r563_final\island_c1\navgen\island_c1.gen.nav`
- VMF：`D:\L4D2_Work\_r563_final\island_c1\island_c1.vmf`
- 探针（只读，落 `D:\L4D2_Work\_r563_recheck\c1\`）：`probe_nav_gap.py`（平面距离/高差普查）、`probe_vmf_ray.py`（ray-vs-convex-brush 半空间求交）、`probe_near_surface.py`（端点附近表面材质归类）

### 11.1 邻近性与高差（probe_nav_gap.py）

| 簇 | 区数 | 平面<60u | 60~100u | >100u | 平面 min/中位/max (u) | dz 最小/中位/最大 (u) |
|---|---|---|---|---|---|---|
| NE rank2 | 63 | 32 | 10 | 21 | 25.0 / 55.9 / 167.7 | -117.0 / -29.5 / +34.2 |
| NE rank3 | 51 | 22 | 12 | 17 | 25.0 / 79.1 / 160.1 | -97.1 / -30.0 / -9.1 |
| SW rank4 | 30 | 15 | 5 | 10 | 25.0 / 70.7 / 176.8 | -30.0 / +37.0 / +54.0 |

- 约半数斑块与最近主分量区平面仅 **25.0u**（nav 栅格邻距）却未连边，高差中位约 **-30u**（孤立低于主）。
- 判读：主体是「邻近但步高/坡度/被挡」，不是中间隔 >100u 的不可走宽带（>100u 仅为尾段）。

### 11.2 射线-凸实体求交（probe_vmf_ray.py）

对三对代表点连线做 ray-vs-convex-brush 半空间求交（候选 bbox 扩 80u，精算全部侧面半空间）：

| 对 | 端点 | 高差 | 连线命中实体 |
|---|---|---|---|
| rank2 | iso 664 z679 → main 371 z658 | +21.1u | **无** |
| rank3 | iso 725 z804 → main 3119 z834 | -30.0u | **无** |
| rank4 | iso 629 z558 → main 421 z521 | +37.0u | **无** |

- 两分量连线平面上**没有建筑墙 / 挡土墙 / 路肩实体楔**横向封堵。

### 11.3 端点附近表面归类（probe_near_surface.py）

| 簇 | 端 | road | terrain(nature) | building | env |
|---|---|---|---|---|---|
| rank2 | iso / main | 17 / 21 | 0 / 0 | 0 / 0 | 8 / 8 |
| rank3 | iso / main | 14 / 7 | 0 / 0 | 1 / 2 | 9 / 9 |
| rank4 | iso / main | 16 / 15 | 2 / 2 | 0 / 0 | 10 / 10 |

- 两侧可走面**都以 road 楔形为主**，nature 地形面稀疏；孤立斑块是路上的孤立路板/路支段，不是压在草地地形上的斑块。

### 11.4 离线判读与概率

- **已排除**：建筑/围墙横向封堵（射线无命中）。
- 未坐实的三类候选：
  - **B 高地坡面/碎岩陡坡 + 岩层台阶**（`crag/crag2` 高频噪声 + `strata` 0.065 量化，相邻格落差 > nav 可攀）：概率 **~60%**
  - **A 路缘抬升唇坎**（`ROAD_LIFT=20`，路板比地形 H 高 20u，侧边下探到 base-24）：概率 **~30%**
  - **C 路支岔口接点缝隙**（miter/转角裁切留缝）：概率 **~10%**
- 离线无法区分 A/B/C：缺实机 navgen 后接点处可走面的实际标高与坡度证据。

### 11.5 候选 patch 草案（全部仅 `opt.island` 生效；本轮未改 repo，待组织者落码）

**P1（先试，低风险）—— 收窄 island 路缘抬升**
- 文件：`tool/coord2map.mjs` 第 7467 行
- 现：`const roadLift = opt.farm ? 2 : ROAD_LIFT;`
- 改：`const roadLift = opt.island ? 6 : (opt.farm ? 2 : ROAD_LIFT); // R563 r5: island 山道贴地形；20u 路缘唇坎会把高地路板与主分量隔成孤岛，6u 在 nav 可攀台阶内；仅 opt.island 生效`
- 作用域：`roadLift` 仅在本段路面楔形（7485–7528）消费；city/metro/maze 仍 `ROAD_LIFT=20`，farm 仍 `2`，其他主题行为不变。
- 选 6u：farm `2u` 已证防共面；6u 既留路面抬升，又把唇坎压到 ≤6u（低于 18u 可攀台阶）。
- 预期算数：过线 `main ≥ 5835`（6142×0.95=5834.9）。并入 rank4(30)→5857，ratio **0.9536**；rank3(51)→5878，**0.9570**；rank2(63)→5890，**0.9590**。任一簇并入即过线，实际只需 ≥8 区。

**P2（若 P1 复测未拉动）—— island 高度场相邻格落差限幅**
- 文件：`tool/lib/terrain-proc.mjs` island 分支（149–163 填充 `heights` 之后）
- 做法：增加一次网格二次扫描，把相邻格 `|Δv|` 限到 nav 可攀台阶（按 `ampU` 换算，建议 ≤18u/格），仅对 `style==="island"` 生效；不改 gate 阈值、不动其他主题高程。
- 风险：二次扫描可能抹平山脊/碎岩，需实拍核对山体轮廓；优先级低于 P1。

### 11.6 一次实机 `-Only 7` 判读法

- 落 P1 后跑 `batch15.ps1 -Root D:\L4D2_Work\_r563_final -Only 7`（编译/游戏槽空闲时）。
- 判读数字：读 `island_c1\nav_stats.json` 的 `main / areas / main_ratio`：
  - `main_ratio ≥ 0.95` → 过线，屏障确为路缘唇坎（A）；
  - `main` 仅微增（并入 <8 区）或仍 0.9487 → 排除 A，转 P2。
- 判读画面：36 机位中 NE（rank2/3，x1150–1975 y1750–2375）、SW（rank4，x-1425..-1150 y-2125..-1725）方向，看路板是否与主路在接点断开、坡面是否有 >18u 直立断崖。
- 缺失实机证据：引擎生成后各接点的 walkable 表面标高与坡度（离线 VMF 只能给笔刷 bbox/顶面 z，拿不到 nav 实际判定的可攀角度）。

```json
{"line":"island_c1","round":5,"verdict":"draft","changes":[],"gate_after":{"nav_main_ratio":0.9487,"areas":6142,"edges":27094,"components":39,"main_area":5827},"offline_findings":{"nearest_planar_min_u":25.0,"z_gap_median_u":-30.0,"ray_wall_hits":0,"both_sides":"road","barrier_hypothesis":{"slope":0.60,"road_lift_lip":0.30,"spur_gap":0.10}},"patch_draft":{"P1":{"file":"tool/coord2map.mjs","line":7467,"scope":"opt.island only","change":"roadLift island 20->6"},"P2":"terrain-proc island 相邻格落差限幅（待 P1 未拉动再上）"},"blocked":"离线未坐实屏障类别（坡陡/唇坎/岔口缝）；P1 草案待组织者落码，一次 -Only 7 复测按 nav_stats main_ratio 判读。"}
```

---

## 12 第六轮离线诊断：rank2..6 断点归类（2026-12-17，未改 repo）

**基线（本轮实测）**：gate 75，PASS 22 / NOT_MET 1，唯一未过 `nav.main_ratio`；areas 6009 / edges 26433 / comps 42 / main 5696 / ratio **0.9479**。过线 `main ≥ 5709`（6009×0.95=5708.55），只差 **13 个 area**。实拍 36 帧 dark_count=0、最暗 79.21、overexp 2.81%、mean 131.57。

**数据来源**
- nav：`D:\L4D2_Work\_r563_final\island_c1\navgen\island_c1.gen.nav`
- VMF：`D:\L4D2_Work\_r563_final\island_c1\island_c1.vmf`
- 门禁：`D:\L4D2_Work\_r563_final\island_c1\nav_stats.json`、`gate_full.json`
- 探针（只读，`D:\L4D2_Work\_r563_recheck\c1\`）：`probe_r6.py`（最近对+邻域归类）、`probe_r6_strip.py`（25u 缺口条带）、`probe_r6_surface.py`（垂直射线表面归属+结构扫描）、`probe_r6_dock.py`（结构/码头桩定位）、`probe_r6_struct.py`（构件材质扫描）

### 12.1 最近对普查（rank2..6）

| rank | 区数 | 最近对 iso→main | iso z | main z | dz | 平面距 | 朝向/方位 | 两侧表面 | 簇内结构笔刷 |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 42 | 441 → 440 | 677 | 652 | +25 | 25u | 东西向边，孤立在主分量东侧 | 两侧 road | 0 |
| 3 | 28 | 547 → 804 | 558 | 588 | -30 | 25u | 南北向边，孤立在主分量北侧 | 两侧 road | 0 |
| 4 | 23 | 505 → 1414 | 679 | 709 | -30 | 25u | 南北向边，孤立在主分量南侧 | 两侧 road | 0 |
| 5 | 23 | 506 → 1773 | 774 | 804 | -30 | 25u | 南北向边，孤立在主分量南侧 | 两侧 road | 0 |
| 6 | 19 | 573 → 1089 | 828 | 863 | -35 | 25u | 东西向边，孤立在主分量东侧 | 两侧 road | 0 |

- 五对全部是「平面 25u（一个 nav 栅格）、高差 25~35u」的邻近断点；dz 以孤立低于主分量 -30u 为主。
- 垂直射线表面归属：iso/main 正下方最近非环境刷子顶面 z 与 nav z 基本重合（rank3 558.0/558、rank4 679.0/679、rank5 774.0/804、rank6 828.0/863、rank2 683.1/677），即两侧确实站在 **blacktop 路板**上，不是站在地形草地上面。

### 12.2 结构/构件扫描（已排除局部可接结构）

- 全图结构材质仅：`wood/wood_dock_pylon_01`（25 个实体，z -32~332，沿海低带）、`metal/metal_roof01` 8、`metal/metalwall003a` 6、`wood/shingles003a` 2、`concrete/concrete_floor_01` 3，以及建筑立面 `facade_concrete` 340。
- rank2..6 五个高地簇（z558~863）**60u 范围内 dock/bridge/平台/护栏/岩块 prop 数 = 0**；命中的 `blend_concrete_01` 是路缘/混凝土铺装混合面，不是独立围合墙。
- 缺口条带内路板分上下两层顶面（如 rank5：734~804 / 748~834 / 693~774 / 718~804），**没有一块连续跨接两板的桥板/接头板**。

### 12.3 归类结论

- 五个断点**均未发现非地形接缝**（路端头补板 / 平台边 / 岔口缝 / 台阶 / 码头）。两侧路板同属一条高地坡面走廊，断点是**坡面上的一段陡坎/高差错台**，road 只是覆面，真正约束来自地形标高差。
- 候选概率（离线推断，非实测）：
  - **B 地形坡陡 / 碎岩断崖台阶**（crag/crag2 高频噪声 + 窄峰侧坡 + strata 台阶）：**~70%**
  - **A 路岔口 / 弯角 miter 接缝缺口**（128u 段接点在内角留缝）：**~20%**
  - **C 平台/构件围合**：**~10%**（已基本排除：簇内 0 结构笔刷）
- 上轮 P1（roadLift 20→6）已实测否证：0.9487→0.9479、main 5827→5696，无拉动，已回退 20；本轮数据即该同一套 VMF+nav。

### 12.4 局部修法评估（无安全离线局部 diff）

- 断点两侧虽都是路板，但离线拿不到引擎 nav 实际判定的可攀角度与段接点邻接关系；**无法在不跑实机的情况下定位到「哪一块路板端头缺一段坡道」**。
- 理论上的局部接法（不在本轮落码）：在 nav 检出 >18u 错台的两邻接路板之间补一小段楔形坡道/接头板，把两侧路板拉到同一 z 连续；这属于生成端路由/路面的运行时邻接功能，离线无法验证覆盖范围与并入区数。
- 已知不采纳：P2 式「相邻格落差限幅 ≤18u/格」——island 是 disp 模式、格子 ≈5.6m≈220u（coord2map.mjs:1198-1206），逐格限幅会把双峰山体压成馒头，复核后不照原样落码。

### 12.5 地形档位建议（设计决策，仅 `style==="island"` 生效；待组织者裁定）

> 以下为档位级参数方向，不是逐格削平；离线无法预测并入区数，需一次 `-Only 7` 复测确认。锚点文件 `tool/lib/terrain-proc.mjs`。

| 档位 | 位置 | 现参数 → 建议 | 期望 effect | 代价/风险 |
|---|---|---|---|---|
| T1（首选，低风险） | 134–145 行 crag / crag2 权重 | crag 0.17→0.10、crag2 0.08→0.04 | 压低坡面高频碎岩小断崖/台阶，高地邻接格落差趋缓，减少被切成孤岛的路板；双峰 peak 项不动 | 山体毛边略减，远看更平滑 |
| T2（备选） | 129–130 行峰体高斯宽度 | peakA 0.145→0.18、peakB 0.105→0.13 | 把窄尖峰侧坡摊缓，缩短陡坎水平距离内的高差 | 山体剪影变圆，石山感下降 |
| T3（整体档位） | island 覆盖块 `terrainAmp` 32→28 | 整体起伏缩放一档 | 全局高差收窄，错台量级下降 | 山体气势减弱；属设计取舍 |

- 不建议动 `cliffBand`（152–153 行海岸陡坎）：五个孤立簇在内陆高地 z558~863，不在海岸带。
- 不建议再调 `terrainFeature`（上轮 150m 被裁定回退：打回 vbsp bounds 且未验证）。

### 12.6 一次 `-Only 7` 复测判读法

1. 落 T1（或裁定档位）后跑 `batch15.ps1 -Root D:\L4D2_Work\_r563_final -Only 7`。
2. 读 `island_c1\nav_stats.json`：`main / areas / main_ratio`——≥0.95 即过线；并入任一簇（rank6 19 / rank4·5 23 / rank3 28 / rank2 42）即达标。
3. 期望算数（按当前 6009 区、main 5696）：
   - 并入 rank6(19)→5715，ratio **0.9511**；rank4/5(23)→5719，**0.9517**；rank3(28)→5724，**0.9526**；rank2(42)→5738，**0.9549**。
4. 画面核对：NE（rank4/5/6，x800–1975 y1750–2375）、SW（rank3，x-1425..-1150 y-2125..-1725）、西（rank2，x-675..-250 y-1825..-1475）方向，看路板间是否仍有 >18u 直立陡坎；若 T1 后仍孤立且断面在路板端头，再评估 12.4 的运行时接头板方案。
5. 缺失实机证据：引擎生成后接点处 walkable 表面标高、坡度与 nav 邻接判定（离线 VMF 只能给笔刷 bbox/顶面 z，拿不到可攀角度）。

```json
{"line":"island_c1","round":6,"verdict":"diagnosis","changes":[],"gate_after":{"nav_main_ratio":0.9479,"areas":6009,"edges":26433,"components":42,"main_area":5696,"need_main":5709},"offline_findings":{"pairs":[{"rank":2,"size":42,"iso":441,"main":440,"gap_u":25,"dz":25,"surface":"road"},{"rank":3,"size":28,"iso":547,"main":804,"gap_u":25,"dz":-30,"surface":"road"},{"rank":4,"size":23,"iso":505,"main":1414,"gap_u":25,"dz":-30,"surface":"road"},{"rank":5,"size":23,"iso":506,"main":1773,"gap_u":25,"dz":-30,"surface":"road"},{"rank":6,"size":19,"iso":573,"main":1089,"gap_u":25,"dz":-35,"surface":"road"}],"cluster_struct_brushes":0,"bridge_plate_in_gap":false,"barrier_hypothesis":{"terrain_grade":0.70,"miter_joint_gap":0.20,"platform_wall":0.10}},"patch_draft":{"local_connector":"离线无安全局部 diff；运行时邻接接头板待实机评估","terrain_gear":{"T1":"crag 0.17->0.10, crag2 0.08->0.04 (首选)","T2":"peakA 0.145->0.18, peakB 0.105->0.13","T3":"terrainAmp 32->28"}},"rejoin_arithmetic":{"rank6_19":"0.9511","rank4_5_23":"0.9517","rank3_28":"0.9526","rank2_42":"0.9549"},"blocked":"五个断点均为高地坡面错台（road 覆面），簇内 0 结构/桥板；离线未坐实是坡陡还是 miter 缝，地形档位 T1 待组织者裁定后一次 -Only 7 复测。"}
```


---

## 13 第七轮实测：T1 地形档位（crag 0.17→0.10 / crag2 0.08→0.04）——负结果，已回退

- 落码位置：`tool/lib/terrain-proc.mjs` 第 149 行 island 分支（`_cragW=0.10, _crag2W=0.04`），全中文注释。
- 实测（batch15 -Only 7，17:09:57 起；17:11:26 build+gate_static；17:13:01 nav_stats）：**areas 5924 / edges 26259 / comps 43 / main 5450 / ratio 0.9200**（基线 0.9479 → 更差 2.8pp；rank2 由 42 区涨到 **146 区**，x 1350..2350 y 1625..2700 z≈675）。
- static gate：20 PASS / 0 NOT_MET / 3 UNKNOWN（dominant 32.10% dirt_ext_02、top3 52.37%、distinct 24、family_ok 5、roof_form ridge2 slope3 mat3）→ 视觉家族未被 T1 打坏，坏的是 nav。
- 处置：按主代理预案**回退**（`git checkout -- tool/lib/terrain-proc.mjs`），17:14:11 中止该批次（停 batch 7968 / shoot 28088 / left4dead2 26708），未留锁；T1 结论：**地形档位不是正确杠杆**，不再沿 T1/T2/T3 这条路试。
- 断点补充离线证据（T1 的 nav 上）：孤立分量 z 相对地形高度 H(x,y) 的差 —— rank2 p50 **+105**、rank5 **+170**、rank6 **+66**、rank4 **+54**、rank3 **−126**；main p50 0（n=5450）。即多数孤立块**浮在地形之上 50~270u**（路板/平台/杂物堆顶一类），与「相邻路板之间地形陡坎」的旧假设不同。探针：`_r563_recheck\c1\p53_island_terrain.mjs`、`p66_dispsurf.py`、`p68_zvsH.mjs`、`p67_areas.json`。下一步按主代理指令改**实机定位 rank2–rank6 断点**。

## §14 第九轮（R563）：main_ratio 0.9487 根因定位 —— 城市「街道三件套」的 192u 平顶板台阶（island-only 修复）

### 14.1 干净基线（本轮 -Only 7，17:47:53 → 18:00:54，781 s）
- 代码：commit fc84b47（无未提交改动），`D:\L4D2_Work\_r563_final\island_c1\`。
- nav（17:51:12）：**areas 6142 / main 5827 / main_ratio 0.9487 / comps 39**（需 main ≥ 5835，差 8 个 area）。
  底图已归档：`D:\L4D2_Work\_r563_recheck\c1\baseline_r9\island_c1.r9.nav`、`nav_stats.r9.json`。
- gate_full（18:00:54）：**score 75，not_met=1（仅 nav.main_ratio）**；shot 36 帧、mean 131.46、最暗 79.59、过曝 2.83%、暗片 0。
  → 视觉/材质/光照侧全绿，唯一阻塞就是 nav 连通。

### 14.2 逐块断点定位（离线，按主代理要求的四字段）
方法：用 VMF 里 disp 的 9×9 `distances` 重建真实地形高度 H（`p72_vmf_cache.py` → `p72_terrain_cache.json`，2025 个 disp 单元 + 3098 条实体），
再对 nav 的孤立分量逐块比对角。
| 块 | 坐标(x,y) zmean | 孤立区(z) ↔ 主分量最近区(z) | 落差 dz | 源对象（material ztop） | 分类 |
|---|---|---|---|---|---|
| rank2 63 区 | x[1350,1975] y[1900,2375] 706 | id664 (679) ↔ id371 (658)，间隙 25u | +21 | blacktop_ext_02 ztop 679（车道板）/ roadcrosswalk_overlay 658 | a 铺装板端头坎 |
| rank3 51 区 | x[800,1225] y[1750,2175] 820 | id725 (804) ↔ id3119 (834) | −30 | blacktop_ext_02 804 / blacktop_ext_04 834 | a |
| rank4 30 区 | x[−1425,−1150] y[−2125,−1725] 562 | id629 (558) ↔ id421 (521) | +37 | blacktop_ext_02 558 / roadcrosswalk_overlay 521 | a |
| rank5 21 区 | x[1175,1425] y[1850,2225] 776 | id599 (774) ↔ id6954 (804) | −30 | blacktop_ext_02 774 / blacktop_ext_04 804 | a |
| rank6 20 区 | x[−1250,−975] y[−2050,−1675] 601 | id10042 (601~607) ↔ id9970 (629) | −26.7 | blacktop_ext_02 599 / blend_blacktop_02 | a |
| rank7 19 区 | x[1775,2000] y[3150,3450] 60~69 | id16374 (60~72) ↔ main (0.0) | +60 | wood_dock_pylon_01 60 | c 码头平台（孤立在海上，非本修法范围） |

分带统计（`p79_bands.py`，按区中心到 route 折线距离）：**孤立区 315 个里 191 个落在距路线 ≤5.1 m 的车道板带内**，
30 个在 5.1~12.7 m（人行道带），只有 84 个在 >22.9 m 的远处（码头等）。→ 病灶集中在沿线街道结构上。

### 14.3 根因（不是地形，不是路板抬升，是「街道三件套」）
- `tool/coord2map.mjs` 5931 起的「街道三件套」对任何非 metro/非 farm 主题沿 `rp=routePts` 铺：
  10 m 车道板 + 路缘 + 256u 人行道分区带 + 路肩缓坡 + 中线虚线 + 斑马线。
- 车道板是 **每 192u 一块的平顶 prism**，标高 `zt = round(段内 5 个采样点的 H 最大值) + 8`（6033 行）；
  而海岛山道走廊地形是 `atS(s)` 的连续坡面，单段（192u）高差可达 **40~58u**（实测：车道板 ztop 679 → 640 → 595 逐块递降，每块自身是平的）。
  → 整条路成了「一级级台阶」，相邻板顶落差 **21~37u > nav StepHeight 18u**（`nav.h GenerationStepSize=25 / StepHeight=18`），
  nav 沿路被切成 39 个分量。各块 ztop 与 H 的关系反查：679 = H_max671.2+8、640 = 631.8+8、595 = 587+8 ✓。
- 旁证：斑马线 overlay（`roadcrosswalk_overlay` 658/657.2，1u 厚）是按 `zRoadTop=zt+16` 悬在板面上方 18u 的（6040/6162 行），
  进一步制造同一位置的两层 nav 面。
- 为什么之前 P1（roadLift 20→6）没用：当时三件套还在，台阶是车道板造成的，与主路面楔形板抬升无关 → 0.9487→0.9479 无变化。

### 14.4 修法（island-only，不动城市/迷宫/农场，不动门禁、不动 36 机位）
1. `coord2map.mjs` 5931 行守卫加 `!opt.island`：**海岛不铺城市街道三件套**（海岛是 5 m 土路/山道 —— 与 7603 行
   「海岛是土路/山道，不能套城市走廊满宽路板」同一设计口径；主机位/材质/家族不依赖三件套）。
2. `coord2map.mjs` 7625 行：`roadLift = opt.farm ? 2 : (opt.island ? 6 : ROAD_LIFT)`：
   三件套移除后，主路面楔形板（5 m 宽、按角点 H+roadLift 连续跟坡、4 角各不相同 → 是真正的斜坡面）成了唯一路面，
   其顶面比走廊地形（atS 连续坡）高 20u > 18u 可攀 → 压到 6u，让路板与两侧地形 stitch 成同一分量。
3. 两处改动都带中文注释与依据（§14 引用）。

### 14.5 验证
- 快速 nav 链：`D:\L4D2_Work\_r563_recheck\island\nav_r10a\`（navonly_island.ps1，gen→sanitize→build→navgen→navtool）。
- 结果：见 §14.6（下）。

### 14.6 实测
（见本文件末尾 14.6 追加段）

### 14.6 实测（island_c1，seed 2021，-Only 7 全链）
| 轮次 | 代码 | nav areas / comps / main | main_ratio | 说明 |
|---|---|---|---|---|
| 基线 | fc84b47 | 6142 / 39 / 5827 | 0.9487 | 干净基线，score 75（仅 nav 未过） |
| r10a 快链 | 跳过三件套 + roadLift 6 | 5340 / 36 / 5230 | **0.9794** | nav 过了，但 rng 流被改：facade 7→2 栋、family_ok 5→4 类、roof mat 3→2（gate_full 100 但 not_met=2）→ 不采纳 |
| r10b 快链 | 三件套「只算不画」+ roadLift 6 | 5439 / 29 / 5341 | **0.9820** | rng 恢复：视觉探针 family_ok=5 / ridge 2 / slope 3 / mat 3；实体 1183、solids 3413 |
| 终验 | 同上，`-Only 7` 全链（18:21:53 → 18:34:21，748 s） | 5439 / 29 / 5341 | **0.9820** | **gate_full score 100 / 24 项 23 PASS + 1 INFO / not_met 0 / unknown 0** |

终验细项（`D:\L4D2_Work\_r563_final\island_c1\gate_full.json`，18:34:21）：
- nav.main_ratio **0.982**（areas 5439 / edges 25694 / comps 29）
- shot 36 张，整组 mean **128.03**，过曝 worst **1.58%**，最暗 **84.83**，暗片 **0**
- mat：dominant 39.11%（nature/dirt_ext_02）/ top3 58.75% / distinct 21（三件套移出后仍 ≥18）
- visual.family_ok **5 类**、roof_form ridge=2 / slope=3 / mat=3、facade 100%（7/7 栋）—— 与改前一致（rng 流未变）
- geometry.door_clear 56.0u / 3 门；vbsp dup+bounds+notloaded = 0；vrad parallel warns 0；determinism golden match=3
- batch_status.jsonl 新增一行：ok=true，score_full 100，notmet_full 0，sec 748

### 14.7 关键教训（写进长期纪律）
1) **改生成器的几何，必须连 rng 消耗一起看**：三件套块里 5942 行的两次 `pickGround("sidewalk")` 会推进 rng 流；
   整段 `if` 跳过 → 后续建筑/玻璃/屋顶的随机布局全变（island 7 栋→2 栋、glass 家族消失、roof mat 3→2）。
   正确做法：循环照跑（rng 不动），只把吐几何的 `doc.prism/doc.wedge` 在 island 下换成 no-op（`_stPrism/_stWedge`）。
2) **三件套的平顶板只在平地（城市/迷宫）成立**：`zt = round(段内 5 采样点 H 最大值) + 8` 每 192u 一块 → 斜坡上必成台阶。
   海岛是 5m 山道（主路面楔形板按角点 H+roadLift 连续跟坡），三件套既不合设计又是台阶源 → island-only 只算不画。
3) **roadLift 单独压没用（第五轮 P1 0.9487→0.9479）**，是因为台阶源（三件套）还在；两处要一起改才净出 0.9487→0.982。

### 14.8 放量前状态
15/15 图 gate_full = 100（not_met 0）：island_c1 本文件 §14.6；其余 14 张见 `D:\L4D2_Work\_r563_final\<name>\gate_full.json`。
下一步：第二阶段用终态代码按同一套链把 15 张图一次性全量重产（batch15.ps1 -Root D:\L4D2_Work\_r563_final，无 -Only）。
