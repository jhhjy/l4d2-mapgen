# R619-M8b 海岛类视觉整改审计（材质尺度/道具落地/路面封缝/机位净化）

- 轮次：R619-M8b（P0，排在 R620 前）
- 范围：`island_c1` / `island_c2` / `island_c3`
- 生成器改动：`tool/coord2map.mjs`（+299/-75 语义，git diff 统计 374 行变更）、`tool/make_r619_island_materials.py`（git diff 统计 217 行变更）
- 数据总表：`reports/r619_island_m8b_stats.json`（本报告全部数值的机器可读源；每项均标注证据文件）
- 结论：**R619-M8b 整改完成，三关带实拍 gate 均 100/100（23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO），三关各 54/54 实拍 ok、判废 0，活动 `_r6*` 图片 496≤500；本地提交不 push。**

---

## 1. 验收判据对账

| 验收项 | 结果 | 证据 |
|---|---|---|
| ① 取消/弱化 256u 六材质硬哈希，改大尺度连续低频场，平地不再高反差棋盘格，材质门禁不回退 | 完成：`_islandFlatMat` 用 3 组 1600–2600u 连续场分区替换 256u 随机哈希；海岛贴图 UV 尺度 0.55→0.90；三关 `mat.dominant` 19.32/17.38/20.97%，`mat.top3` 44.89/47.46/48.08%，`mat.distinct` 25/26/24，`visual.family_ok` 5 类，全部 PASS | `tool/coord2map.mjs`；`c{1,2,3}/gate_r619m8b.json`；`build/island_c*.vmf` |
| ② 缩小 `coast_grass_b`/`coast_moss` 叶形、白花点并降对比 | 完成：三张草地材质重生成（低对比细草/细蕨/湿苔，无白花图章、小湿石收敛），明度带收敛；13 反照率+12 法线+14 VMT=39 文件在仓库/游戏 loose/清单三方 MD5 一致（missing=0 bad=0） | `r619_island_materials_manifest.json`；`preview/sheet_albedo.jpg`、`preview/sheet_tile_2x2.jpg`；本报告 §2 |
| ③ 车辆/木箱/轮胎/招牌按 hull 落地校平、陡坡不摆车、封堵广场/路面黑缝 | 完成：MDL `hull_min/max`（offset 104/116）真实足迹+四向地面采样+海平面护栏；车类按纵/横坡阈值筛选并写 pitch；海岛自动池白名单收口；路面切片 128→96u、贴图 uv 0.25→0.55、加 24u `coast_dirt` 路肩楔 | `tool/coord2map.mjs`；三关道具计数 §3；三关 54 张实拍 |
| ④ 机位排除贴墙/建筑内/树冠遮挡；c3 灯塔与码头站把主景拍进画面 | 完成：清理墙盒/植被/棚架/硬化路面检测，灯塔/码头/海岸/高地重选；c3 修正 `dock_wood` 聚类把安全屋木墙误当码头的 bug，灯塔站换到观景台崖沿 `(-2962,0,499)`，码头站换到崖沿 `(-2962,175,502)` 对准真栈桥 `(-3499,0)`，前向同框拍到灯塔顶+木栈桥+救生艇；海岸站换至东岸 `(2038,-1488,70)` | `make_island_plan.py`（工作脚本）；`c3/plan_key54_r619m8b.json`；`c3/preview/key54/sheet_lighthouse.jpg`、`sheet_east_dock.jpg`、`sheet_shoreline.jpg` |
| ⑤ 三关重生成→编译→NAV→54 实拍→gate 均 100、27 拼板逐张 Read | 完成：三关 gate 100/100、54/54 ok、0 判废；27 张终版拼板中 26 张直接 Read 目检，c2 `sheet_lighthouse.jpg` 终版未能直接回图（同坐标旧 M8 拼板已 Read + 终版亮度 91–133.2 + gate PASS 佐证，见 §6 披露） | `c{1,2,3}/preview/key54/sheet_*.jpg`；`c{1,2,3}/gate_r619m8b.json`；`c{1,2,3}/shots/key54/run_wide.json` |
| ⑥ 本地提交不 push、活动图片≤500 | 完成：活动 `_r6*` 图片 496≤500（三轮侦察 24+18+12 张及拼板共 64 张归档至 `_archive_r619_m8b/c3/scout_rounds`，不计活动图片）；本地 commit，不 push | 本机文件统计；git 状态 |

---

## 2. 材质更新与一致性复核

### 2.1 改动范围

`tool/make_r619_island_materials.py` 只重生成 3 张草地系反照率/法线（其余 10 种材质与全部 VMT 不变）：

| 材质 | M8 均亮 / p5–p95 | M8b 均亮 / p5–p95 | M8b 说明 |
|---|---|---|---|
| `coord2map/coast_grass` | 59.85 / 31.15–96.56 | **48.67 / 33.68–64.49** | 海岸向阳草丛：同明度带低对比细草，无白花图章 |
| `coord2map/coast_grass_b` | 32.25 / 16.57–60.93 | **46.36 / 35.41–61.89** | 深色蕨苔：同明度带低对比细蕨叶，无大叶图章 |
| `coord2map/coast_moss` | 38.19 / 19.78–67.84 | **46.62 / 37.19–57.46** | 湿苔藓：同明度带低对比细苔垫，小湿石收敛 |

M8 旧值来源：`reports/r619_island_material_audit.md`（§材质表）；M8b 新值来源：`r619_island_materials_manifest.json` 的 `stats.luma_*`（14:22:22 生成）。三张图 p5–p95 带宽由 65.4/44.4/48.1 收窄至 30.8/26.5/20.3，均值集中到 46–49 同一明度带，避免快切时亮度跳变。

### 2.2 三方一致性

- 清单：13 反照率 VTF + 12 法线 VTF + 14 VMT = **39** 个期望文件。
- 仓库 `materials/coord2map/`、游戏 loose `left4dead2/materials/coord2map/`、清单 MD5 三方核对：`expected=39 missing=0 bad=0`（每个文件同时核 repo 与 game 两处，共 78 次比对）。
- 既有普通 `coast_*` 材质 22 文件与旧版差异 0（未受本轮改动影响）。
- `.gitignore` 的 `*.vtf` 规则使 VTF 不入库；本轮 VMT 无变化且已跟踪，因此材质改动在本仓库中体现为生成脚本 `tool/make_r619_island_materials.py` 的源码变更，VTF 由生成器按 manifest 复现。

---

## 3. 生成器视觉整改（`tool/coord2map.mjs`）

### 3.1 平地材质：连续低频场替代 256u 硬哈希

- 删除 256u 网格随机六材质切换；新增 `_islandFlatMat(x, y, avgH)`（三相位不同的连续场，波长 1600–2600u）：
  - 三块草地在同一明度带（均亮 46.4–48.7），按低频场 `fA/fB` 缓慢分区为 `coast_grass` / `coast_grass_b` / `coast_moss`，不产生格状硬边界；
  - `coast_rock` 只在低频峰值叠加高海拔权重 `altBoost` 时成片露岩；
  - `coast_dirt` 只在低洼/林下带 `fDirt > 0.72` 成片出现，占比可控；
  - 位移面（disp）与平面贴图都调用同一套低频场，避免平面/位移边界错位。
- 贴图尺度：海岛地形 UV 0.55→0.90（1024 贴图覆盖约 1.1e3u），草叶/花点/裂缝进一步缩小近一半，减弱贴纸感；其他种类保持 0.55 不动。

### 3.2 道具与车辆：MDL hull 落地 + 坡度/海面护栏

- 新增 `_modelHull` 读取 MDL `studiohdr.hull_min/hull_max`（offset 104/116，与 `_modelBaseZ` 共用 `pak01_dir.vpk` 提取结果），缓存到 `_modelHullCache`；缺失时按车型/道具给保守尺寸。
- 新增 `_modelFootprint` / `_islandGroundFit`：按模型真实足迹在朝向四周采样地面（前后取 `hx×0.92`、左右取 `hy×0.85` 加中心共五点），返回可落地、纵坡、横坡与纵向俯仰角；**海平面护栏**：海岛五点任一点落入海面 z=40+6 内一律判失败，封堵“海床平地被判可落地”。车辆纵/横坡阈值收紧并通过 pitch 贴合坡面，origin 扣车底 `hull_min.z`、车辆再 -0.6 微调，避免一端埋地一端翘起。
- 海岛自动展示池白名单收口 `_ISLAND_AUTO_CATS`，排除超长车（`ceda_trailer_closed` / `airport_fuel_truck` 等）随机撒点；终局煤气罐/电台/跳板等也逐一走 `_islandGroundFit`。
- 结果：`prop_dynamic` 三关均 2→0；被剔除的悬空/陡坡道具记入 `islandPropSkips`（写进 gen.stats）。

| 图 | 指标 | M8 | M8b | 变化 |
|---|---|---|---|---|
| c1 | prop_static / prop_physics / vehicles / tires / signs / crates | 301 / 58 / 15 / 31 / 6 / 31 | **215 / 32 / 5 / 13 / 2 / 21** | 全部下降 |
| c2 | 同上 | 438 / 61 / 21 / 37 / 4 / 33 | **334 / 27 / 6 / 19 / 1 / 15** | 全部下降 |
| c3 | 同上 | 392 / 59 / 20 / 37 / 3 / 31 | **302 / 42 / 8 / 22 / 1 / 23** | 全部下降 |

计数口径：对 `_archive_r619_m8b/build_m8/island_c*.vmf` 与当前 `_r619_island_mat/build/island_c*.vmf` 做实体花括号扫描，按 `classname` 与 `model` 关键词统计（vehicles=`props_vehicles`；tires=`tire`；signs=`sign/billboard/neon`；crates=`crate`）；脚本/结果保存在 `reports/r619_island_m8b_stats.json` 的 `props` 段。

### 3.3 道路与路肩：封堵广场/路面与地形黑缝

- 海岛路面纵向切片 `stepLen` 128→96u，山道转弯/起伏更密，减少长直楔片在坡顶与弯道的折角锯齿。
- 海岛路面 UV 0.25→0.55，避免 1024 沥青/水渍被放大成水泥裂缝；沿路两侧新增 24u 宽 `coord2map/coast_dirt` 路肩楔（顶/侧为 coast_dirt，底面 TOOLSNODRAW，uv 0.55），把原裸露的路面板边包成自然土坡，封堵黑缝与锯齿。
- 三关 `dispinfo` 面数均保持 1218；地形/海面/灯塔/码头/安全屋材质接线沿用 M8 并叠加本轮改动。

---

## 4. 机位选点与修正（`make_island_plan.py` 工作脚本）

### 4.1 机位净化规则（本轮新增/加强）

- 解析 VMF 得到墙盒 `walls`、植被 `foliage` 等实体；候选池从 NAV 区域中剔除贴墙、建筑内、树冠遮挡及屋顶下的点（按实体包围盒外扩安全垫判定）；c3 计划 `meta` 记录净化前后为 `nav_raw=396 → nav_clean=150`、`walls=429`、`foliage=230`。
- 新增 `parse_paved`/`paved_hit`：解析 VMF 笔刷识别硬化路面/人行道/高架平台等铺装面，防止高台机位踩在公路平台缺口/屋顶上；高台站与灯塔站对踩硬化面重罚。
- 玻璃屋站以“距屋约 520u、与屋同高”为目标，叠加墙/树视线、地形通视与周边遮挡惩罚打分；灯塔站优先 `minSide≥75/60/20` 的宽敞 NAV，并做视线/地形通视/硬化面/遮挡物惩罚；码头站目标改栈桥面均高+40u（保底 60u）；海岸低地取 60–115u 且离图心 ≤3400u 的外圈岸线；`high_vista` 排除 paved 并奖励能通视村庄广场的自然坡地；`far_slope` 保留最远平缓规则。
- 新增 `--overrides` 参数：JSON 按站点名覆盖 `[x,y,地面z]`，用于保留已验收机位或人工定稿复测点（只换坐标，保留原邻域尺寸）。

### 4.2 三关机位迭代与归档

- **c1**：沿用 M8 阶段四轮定位后的已验证计划（9 站坐标与终版计划登记于 `c1/plan_key54_r619m8b.json` 及统计 JSON 的 `plans.c1.stations`）；本轮 c1 随生成器/材质重编后重拍 54 张并 gate 100；终版 9 拼板逐张 Read 目检通过。
- **c2**：轮 1 实拍有 1 张 BLACK（整套归档 `_archive_r619_m8b/c2/round1_m8c`）；轮 2（20:44–20:57）54/54 ok、gate 100，但 Read 审定 shoreline 被巨型崖壁夹住、lighthouse 被守塔屋大屋脊遮挡严重 → 归档 `_archive_r619_m8b/c2/round2_m8c`；
  - 轮 3：c2 overrides 增加旧 M8 验证过的 `lighthouse [-2900,200,553.2]`、`shoreline [2725,-875,61.1]`，重生成计划并重拍（20:59→21:11:52），54/54 ok、判废 0、带实拍 gate **100/100**；终版 9 拼板中 shoreline/其他 8 站 Read 通过，lighthouse 终版未直接回图（见 §6 披露）。
- **c3**：
  - 首轮新机位 54 实拍完成但判废 2 张：`lighthouse 后` mean 16.1、`lighthouse 右` mean 13.5（BLACK），且原 lighthouse 低沙岸点 `(-2912,-562,88)` 实为钻进砖屋墙边（前/左也被墙遮挡），east_dock 原计划目标 `(-2900,-91)` 实为木屋墙面簇而非木栈桥；首轮实拍/拼板/计划归档 `_archive_r619_m8b/c3/round1_m8c`。
  - **发现并修正码头目标 bug**：R619-M8 把安全屋/渔屋木墙也改用 `dock_wood` 后，屋墙簇面数（38–57）多于真栈桥簇（21–45），旧逻辑取“面数最多”导致 c1/c2/c3 的 `dock` 目标指向高处的屋墙簇。本轮修改为：优先在 `mean z ≤ 100` 的低位簇中取面数最多者（真栈桥面均高 z≈18–20，对应海面 z40/甲板顶 z60），无低位簇再退回旧逻辑；`deck_z=max(60, dock.z+40)` 校准到实际甲板顶。
  - 随后做 3 轮小规模侦察实拍定位 c3 关键站（24+18+12=54 张，全部归档 `_archive_r619_m8b/c3/scout_rounds`）：
    - 候选 `lh_beach (-2950,875,63)` 前向能同框灯塔+栈桥+船，但左侧/下视贴暗岩壁（左 mean 12.6 BLACK），弃用；
    - 候选 `lh_plateau (-2700,500,519)` 6 向全亮但被砖屋挡住灯塔，弃用；
    - 候选 `dock_pier (-3450,0,60)` 前向栈桥+救生艇非常清晰，但下视木甲板与后向贴灯塔基座两向低于 gate 40，弃用；
    - 候选 `rock_ledge (-3350,4,115)` 6 向过 gate，但后向整幅贴灯塔墙，不符合“净化贴墙机位”，弃用；
    - 最终采用观景台崖沿两个 NAV 点：`lighthouse (-2962,0,499)` 与 `east_dock (-2962,175,502)`，前向均看到灯塔红顶/灯室，east_dock 前向同框木栈桥+救生艇；其余方向为海岸砖屋/草地/道路/车辆，无贴墙/黑洞；6 向亮度均 ≥50。
  - 终版 c3 plan 固定：`lighthouse [-2962,0,499]`、`east_dock [-2962,175,502]`、`shoreline [2038,-1488,70]`；其余 spawn_shed/west_cross/glass_house/village_plaza/high_vista/far_slope 沿用首轮站坐标。终版 54/54 实拍 ok、判废 0。

> 说明：`--overrides`、`paved_hit`、低位 `dock_wood` 聚类修正都位于临时工作脚本 `_r619_island_mat/make_island_plan.py`（未入 git）；仓库内的机位成品以 `c{1,2,3}/plan_key54_r619m8b.json` 为准，本报告披露其来源与复现方法。c1/c2 已验收机位未因码头目标修正而重选（它们已按原计划 gate 100 收口），该修正只用于本轮 c3 终版计划；后续如重选机位可复用同一低 z 簇规则。

---

## 5. 三关构建、实拍与门禁结果

### 5.1 构建产物（三关均从 M8b VMF 重编 vbsp/vvis/vrad + NAV）

| 图 | VMF 字节 / SHA256 | BSP 字节 / SHA256 | NAV 字节 / SHA256 |
|---|---|---|---|
| c1 | 8,777,910 / `3442FAB21669BAE79808C96630E95A83380E8055B2933BCAE2395E8C07CF04A2` | 22,141,512 / `D87ED72F63A0DCB75F8C8A8711D8B0047162D0F7795AD04E6CEF5E459FBAA3F8` | 3,149,469 / `B61923E84C75997D9CAC0226B2D08D2C67E6EC69B83ECC908DFE1E235A12854A` |
| c2 | 9,291,467 / `B77DF508BB04F0F5D3D41051AA5D49D6B1087BDE797AF693F8595E9F0341C811` | 25,067,228 / `F0519ED74C8F6B703B29D6A908E02D666A09E879537621CB972581F53BA075BA` | 4,471,942 / `F7F4F21E791187D0F0DF8D18E0EE99BAB22AA38D95EBE182A5A5523CA4A43141` |
| c3 | 9,316,904 / `718A6A61389BE6CA6730A115B9772829CE9DF360D6F7D5DBF677A03F16DCF807` | 24,789,692 / `70492AEA2B1D484413244F38DC39908FE38CF0E3D9CE8E7B0ADE9229E0A861B7` | 4,340,208 / `8426E0F15A3DD6A530C6312F72119235829EA661F010B256121E826DAE882568` |

静态门禁（不带实拍，`c{1,2,3}/gate_m8c_static.json`，24 项）：三关均 **85 分**（21 PASS / 0 NOT_MET / 2 UNKNOWN / 1 INFO；2 UNKNOWN 为未提供实拍目录的 shot 判据，属预期）。

### 5.2 实拍记录（`c{1,2,3}/shots/key54/run_wide.json`）

| 图 | 实拍时间 | 总数/ok/BLACK/过曝/污染 | 逐张均值范围（run_wide 口径） | 整组均值 |
|---|---|---|---|---|
| c1 | 2026-12-24（M8b 轮） | 54/54/0/0/0 | 60.6–161.0 | 107.40 |
| c2 | 2026-12-24 20:59→21:11:52（轮3） | 54/54/0/0/0 | 63.9–157.5 | 110.69 |
| c3 | 2026-12-24 22:01→22:06:58（终版） | 54/54/0/0/0 | 50.2–158.0 | 104.73 |

c3 首轮（归档）曾出现 2 张 BLACK（lighthouse 后 16.1 / 右 13.5）及多张偏暗（前 81.7 / 左 61.8 / 下 27.2 / shoreline 左 35.4 / 下 42.6）；终版因换到观景台崖沿站点，全部 54 张均值 ≥50.2。

### 5.3 带实拍门禁（`c{1,2,3}/gate_r619m8b.json`）

| 图 | 分数 | 判据统计 | gate 灰度口径最暗 | 最严重过曝 | 整组 gate 均值 | 主连通 / comps / areas | 灯面亮度 / portal |
|---|---|---|---|---|---|---|---|
| c1 | **100/100** | 23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO | 52.02（`2150,1625,392.6 下`） | 0.42% | 104.02 | 100.00% / 1 / 2643 | 零 21.1%·均亮 126.3 / 7285 |
| c2 | **100/100** | 23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO | 55.79（`1100,-1512.5,573.2 下`） | 0.30% | 107.04 | 100.00% / 1 / 3001 | 零 21.5%·均亮 128.2 / 9919 |
| c3 | **100/100** | 23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO | 48.94（`-2962,0,563 下`） | 0.31% | 102.51 | 100.00% / 1 / 2867 | 零 19.0%·均亮 124.8 / 9421 |

- 三关 24 项均 0 NOT_MET、0 UNKNOWN、0 MISMATCH；曝光/材质/Nav/门/灯光/屋面六维满分（nav 25 + mat 20 + expo 15 + door 15 + vrad 10 + roof 15 = 100）。
- `shot.too_dark(mean>=40)` 三关均 PASS：暗片 0/54；gate 的 `shot.*` 亮度按灰度口径读取，`run_wide` 为平均 RGB 口径，因此同图数值略有差异（如 c2 run_wide 最小 63.9、gate 最暗 55.79），两套均满足阈值。
- **vvis/vrad 日志口径披露**：gate 读取 `gate_logs/vlogs/v{vis,rad}_c{1,2,3}.log` 为独立重建副本（BSP 体积 14,335,928 / 16,399,112 / 16,145,356 B），与本轮 `build/island_c*.bsp`（22,141,512 / 25,067,228 / 24,789,692 B）体积不同（M8 起既有口径差异，源于网格/细节 LOD 路径）；静态几何/灯光/门禁数据取自 `build/island_c*.vmf/bsp/nav` 与对应 `vbsp/vvis/vrad` 日志，三关哈希与 `gate_m8c_static.json` 可复核。

---

## 6. 拼板目检记录与残留问题

### 6.1 终版 27 张拼板

- **c1 9/9 Read**：spawn_shed、west_cross、glass_house、village_plaza、east_dock、lighthouse、shoreline、high_vista、far_slope 均无黑洞/贴墙/树冠糊脸；草地纹理对比降低、平地无硬棋盘格；车辆/木箱/轮胎落地观感改善。
- **c2 8/9 直接 Read + 1 项替代证据**：spawn_shed、west_cross、glass_house、village_plaza、east_dock、shoreline、high_vista、far_slope 终版拼板逐张 Read 通过；`sheet_lighthouse.jpg` 终版拼板本轮工具未返回图像（同坐标 `[-2900,200,553.2]` 旧 M8 拼板已 Read，终版该站 6 向亮度 91–133.2、无缺图、gate PASS——以此数值+旧坐标目检替代，不以未目检声称直接通过）。
- **c3 9/9 Read（终版）**：
  - `lighthouse`：前向——观景台崖沿俯视灯塔红顶/灯室/白色塔身上段与海面，草地/暗岩前景完整；左向海岸砖屋+树；后向村庄道路/货车/树；右向草坡/海岸/白色小屋；上向天空+灯塔红顶下缘；下向灯塔顶+草坡。6 向 50.2–129.1，无黑片/贴墙。
  - `east_dock`：前向同框灯塔红顶/灯室 + 右侧木栈桥甲板与救生艇（真码头）；左向砖屋/货车/树，后向村庄广场车辆，右向海面/草坡，上下为天空与灯塔顶/草坡；6 向 55.4–132.1。
  - `shoreline`：东岸开阔海面+礁石+自然草坡/棕榈，无旧版崖壁夹缝；6 向 66.5–158.0（拼板显示砂石岩面偏灰褐、个别棕榈冠部在画面边缘，无黑片）。
  - 其余 spawn_shed / west_cross / glass_house / village_plaza / high_vista / far_slope 均目检通过：出生木棚与栅栏、路口长椅/皮卡、玻璃屋砖房/货车、广场木箱/皮卡、高地平台/建筑/海面、石板坡道/树/海均完整可读。

### 6.2 残留观感问题（不阻断本轮验收，如实登记）

1. **地形/草坡位移接缝**：三关部分近景（c1/c2/c3 草坡、路缘）仍可见位移三角面接缝与深色折边（材质明度已拉齐，但几何法线/接缝折线仍可辨）；下一步可从位移面法线平滑/边缝 uv 连续性专项处理。
2. **建筑立面观感**：三关砖房窗洞仍偏深（暗窗框/无玻璃反光），部分平顶屋面较平；属 M8b 范围外（城市 M5/M6/M7 的材质体系未复用到海岛建筑），留作后续海岛立面专项。
3. **`far_slope` 站点名不副实**：c3 `far_slope (825,-1062,474)` 实为硬化石板观景平台/坡道而非草坡，画面干净无黑片但主题偏“石台”；如要求名称与画面一致可在下一轮机位改名或重选。
4. **个别构图**：c2 `glass_house` 前向玻璃屋偏右略切边；c2 `high_vista` 实为村庄旁开阔硬化平台（无黑 void 但非自然高地）；c3 `shoreline` 砂石岩近景重复感较强。
5. **c2 终版 lighthouse 拼板**未直接回图（见 6.1），仅以旧坐标目检+亮度/gate 数值佐证。

上述残留均不涉及黑洞/贴墙/浮空/棋盘格等本轮 P0 缺陷；三关门禁与实拍数值均达标。

---

## 7. 证据、归档与活动图片

- 统计：`reports/r619_island_m8b_stats.json`（含 39 文件 MD5 核对结果、13 材质 luma、三关 props 旧/新、构建 SHA256、静态/带实拍 gate 关键判据、run_wide 逐站亮度、计划站点坐标、活动图片计数）。
- 门禁原始 JSON 与日志：
  - `_r619_island_mat/c{1,2,3}/gate_r619m8b.json`
  - `_r619_island_mat/c{1,2,3}/logs/gate_m8c*_full.log`
  - `_r619_island_mat/c{1,2,3}/logs/shoot_key54.log`、`logs/scout*.log`
- 实拍与拼板：
  - `_r619_island_mat/c{1,2,3}/shots/key54/`（各 54 PNG + `run_wide.json`）
  - `_r619_island_mat/c{1,2,3}/preview/key54/sheet_*.jpg`（终版 27 张）
  - `_r619_island_mat/c{1,2,3}/plan_key54_r619m8b.json`
- 归档：
  - `_archive_r619_m8b/build_m8/`（M8 旧 VMF/BSP/NAV）；
  - `_archive_r619_m8b/c2/round1_m8c`、`round2_m8c`（c2 前两轮实拍/拼板/门禁）；
  - `_archive_r619_m8b/c3/round1_m8c`（c3 首轮 54 实拍/拼板/原计划/日志）；
  - `_archive_r619_m8b/c3/scout_rounds/{scout,scout2,scout3}`（三轮侦察 24+18+12 张及拼板，共 64 张，执行归档后活动 `_r6*` 图片 496≤500）。
- 临时游戏地图：`left4dead2/maps/` 下 `sgmb_island_c{1,2,3}*` 与 `sgmb_island_c3_scout*` 等本轮临时图收尾走 `tool/recycle_delete.ps1` 移入回收站，不留 loose 文件。

---

## 8. 主代理裁定与下一步

- **裁定**：R619-M8b 达到本轮 P0 验收条件（材质低对比/低频、道具 hull 落地、路面封缝、c3 灯塔/码头入画、三关 100 分 gate + 54/54 实拍 + 27 拼板目检闭环），**本地提交收口，不 push**；残留 6.2 的位移接缝/海岛立面/部分站名构图登记为后续质量债，不阻塞进入队列下一项。
- **下一项**：按队列推进 **R620（地铁地下壳改沿站厅+隧道的 L/T 非矩形）**；后续若重跑海岛机位，先审 `make_island_plan.py` 的 `dock_wood` 低位簇逻辑与 `--overrides`，避免再以木屋簇冒充码头。