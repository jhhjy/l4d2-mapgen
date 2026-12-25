# R624 六类 18 图全量回归（冷生成 → 编译 → NAV → 门禁 → 实拍 → 六套 VPK → C# 自检）

日期：2026-12-25（Asia/Shanghai）  
范围：桥类、地铁类、迷宫类、田类、海岛类、城市类（高楼）各 3 关，共 18 图。  
结论性质：**工程回归与证据收口完成，但不是全绿验收**。18 图均已从生成入口冷生成并编译为正式 BSP、重建 NAV、跑统一门禁、实拍并留存拼板；门禁、NAV 严口径、城市图纸、视觉与打包仍有多项真实未达标，全部在本文列明，不以“总分高”或“主连通 >97%”伪装成全项通过。

数据总表：`reports/r624_full_regression_stats.json`（含 18 图构建产物字节数与 SHA256、实拍汇总、门禁非 PASS 原文、drawings、probe、nav、VPK、C# 自检）。原始门禁：`D:\L4D2_Work\_r624_work\logs\final_gate_<map>.json/.log`。

---

## 1. 结论摘要

### 1.1 已完成且可复核的部分

- **18/18 图冷生成、正式编译、NAV 重建成功**。构建产物总计：VMF **99,639,418 B**、BSP **438,713,692 B**、NAV **67,386,976 B**（18 图逐项字节与 SHA256 见统计 JSON）。
- **18/18 图完成统一门禁**，共 417 项判据：PASS **339**、NOT_MET **42**、UNKNOWN **18**、INFO **18**、MISMATCH **0**。得分分布：100 分 **11 图**（metro×3、wheat×3、island×3、city c1/c3），85 分 3 图（maze×3），92.5 分 1 图（city_c2），80 分 3 图（bridge×3）。**MISMATCH 全为 0**，说明门禁读到的产物与实拍对象一致。
- **18/18 图实拍完成**，canonical 共 **996 张**：桥/地铁/迷宫各 66×3，田 18+12+12，海岛 54×3，城市 key54+elev12=66×3；本地 `run_wide` 判废 **995/996 通过**，唯一本地判废为 metro_c2 `HUB_B3A_右` 诊断偏亮（见 3.4）。全部最终拼板（91 张 JPG）已逐张 Read 目检。
- **六套战役 VPK 打包并逐条目校验通过**：总计 **1,008,601,492 B / 368 条目**，全部 `verify_all_match=true`、`sha_ok=true`；但存在冲突条目（metro 2、city 2）与 city 3 条官方贴图引用缺失，见第 6 节。
- **C# 控制台 `--selftest` 退出 0**，覆盖六种 mapType、天气 6 档、时间 5 档、参数表 28 项；但**未做 GUI 端到端点击实测，也未跑 R613 式实体功能实测**（见 6.2）。

### 1.2 未达标与必须带走的债（不伪绿）

1. **城市类 R601 配套图纸未全过**：三图 `drawings` 均 23/25，D2.1/D5.5 失败——形状感知配楼只落 4/2/2 栋，要求 ≥6 栋。
2. **城市类雾衰减 3/3 不达标**：`fog.end/短边` = 0.487/0.487/0.489 < 0.55（R537 口径），均 NOT_MET。
3. **city_c2 官方门禁 92.5 分**：54 张中 1 张暗片 `r624h2_..._右.png` mean=36.23 < 40；其余两城 100 分。
4. **r494 严口径 NAV 仅 6/18 通过**：桥 3、迷宫 3 通过；metro/wheat/island/city 12 图主连通虽均 97%–99%+，但连通块 9–84 个超过 `comps<=8`，严格口径 FAIL。
5. **视觉结构项 NOT_MET**：桥/迷宫材质种类少、family 仅 1 类、roof_form 全 0；metro `family_ok` 仅 3 类；wheat `family_ok` 3/3/4 类且 roof_form 未满；桥/迷宫 door_clear、fog、brush_planes_unique 因无 sidecar 判 UNKNOWN（9+9 项）。
6. **metro_c2 本地实拍判废 1/66**：`HUB_B3A_右` 触发拍摄脚本“任一通道 ≥250”诊断；人工 Read 拼板见砖缝正常、非死白，官方门禁 100 分且未报曝，但本地诊断与官方口径差异原样披露。
7. **视觉残留**：city_c3 entry_close 下部有米色车顶局部遮挡；city_c2 entry_close 右近贴深色玻璃、票亭虽退中景但入口仍偏紧；island_c3 east_dock D2–D4 大块暗岩壁；metro_c2 局部白瓷砖高光；迷宫/桥类 D5 朝上接缝偏人工。
8. **打包告警**：metro/city VPK 各 2 条冲突、city VPK 3 条 missing_texture_refs（仅官方 buildings composite003/005/007）；发布前需处理或确认。

---

## 2. 方法与范围

- **统一入口**：生成/编译/NAV 均在 `D:\L4D2_Work\_r624_work` 下完成；六类统一走本轮回归批处理脚本，冷生成后以正式编译链产出 BSP，再以独立 NAV harness/直调 nav_generate 重建对应 NAV；城市三图另跑 `finalize_city_r624.ps1`（drawings、r564 probe、nav_polys、nav_stats）。
- **本轮未修改生成器源码**：仓库除本报告、统计 JSON、roadmap 与本轮工具证据外无功能代码改动；R624 是验收回归轮，发现缺陷不调阈值、不伪造数据，直接登记队列。
- **实拍与判废**：使用 `r526` 拍摄链，每图按 `key66`（桥/地铁/迷宫）、`key18/12`（田）、`key54`（海岛）、`key54+elev12`（城市）出图；拍摄前读 `console.log` 确认无报错；每张统计 mean/过曝/暗片，官方 gate 采用三通道口径，本地 `run_wide` 另记录“任一通道 ≥250”诊断。拼板生成脚本 `make_preview_r624.py`，全部最终拼板逐张 Read。
- **城市计划自适应**：R624 发现旧模板对椭圆/H/wide 形状与移位后的塔心已失配，c2 使用 `plans/city_c2_key54_h2.json` 重拍 key54；c3 使用 `plans/city_c3_key54_w.json` 重拍 key54、`plans/city_c3_elev12_w.json` 重拍 elev12。旧版坏图归档 `_r624_work/archive_shots/city_old_h_v1` 与 `archive_preview/city_old_h_v1`，不参与最终统计。
- **测试与边界**：只做地图级生成/编译/NAV/门禁/静态机位实拍/VPK 校验/C# selftest；未进行整章 4 人战役通关、未进行 GUI 按钮端到端实测、未重跑 R613 电梯/闸门功能脚本。

---

## 3. 18 图构建、门禁、NAV 与实拍结果

### 3.1 构建产物字节（完整 SHA256 见 stats JSON）

| 图 | VMF (B) | BSP (B) | NAV (B) |
|---|---:|---:|---:|
| bridge_c1 | 499,743 | 2,665,676 | 30,799 |
| bridge_c2 | 643,395 | 3,929,136 | 231,327 |
| bridge_c3 | 422,059 | 2,166,436 | 38,042 |
| metro_c1 | 4,721,616 | 13,661,948 | 1,005,913 |
| metro_c2 | 4,667,769 | 13,818,836 | 956,425 |
| metro_c3 | 4,746,481 | 13,901,480 | 1,162,279 |
| maze_c1 | 2,070,962 | 15,099,564 | 137,836 |
| maze_c2 | 2,826,292 | 15,583,480 | 195,433 |
| maze_c3 | 4,836,503 | 25,305,676 | 108,758 |
| wheat_c1 | 3,973,737 | 22,140,412 | 3,322,833 |
| wheat_c2 | 4,404,177 | 40,458,352 | 4,378,405 |
| wheat_c3 | 4,262,591 | 22,706,788 | 4,355,239 |
| island_c1 | 9,424,164 | 22,602,200 | 3,412,743 |
| island_c2 | 9,669,314 | 23,228,876 | 4,332,757 |
| island_c3 | 9,392,249 | 21,770,572 | 4,277,515 |
| city_c1 | 11,077,322 | 66,463,268 | 9,511,393 |
| city_c2 | 10,051,291 | 60,441,564 | 17,894,602 |
| city_c3 | 11,949,753 | 52,769,428 | 12,034,677 |
| **合计** | **99,639,418** | **438,713,692** | **67,386,976** |

### 3.2 官方门禁（`gate.ps1` 统一口径，原值）

| 图 | 得分 | PASS/NOT_MET/UNKNOWN/MISMATCH/INFO | 非 PASS 要点 |
|---|---:|---|---|
| bridge_c1 | 80 | 12/5/3/0/1 | mat 主导 49.86%、top3 85.52%、distinct 7、family 1（structure）、roof ridge/slope/mat=0；door_clear/fog/brush_planes UNKNOWN |
| bridge_c2 | 80 | 12/5/3/0/1 | 同上：mat 54.31%、top3 78.40%、distinct 9、family 1、roof 0；3 UNKNOWN |
| bridge_c3 | 80 | 12/5/3/0/1 | 同上：mat 56.07%、top3 90.09%、distinct 8、family 1、roof 0；3 UNKNOWN |
| metro_c1 | 100 | 22/1/0/0/1 | 仅 `visual.family_ok` 3 类（glass/metal/structure）<5 |
| metro_c2 | 100 | 22/1/0/0/1 | 同上；另本地实拍诊断 1 张偏亮（见 3.4），不在官方 NOT_MET |
| metro_c3 | 100 | 22/1/0/0/1 | 同上 |
| maze_c1 | 85 | 13/4/3/0/1 | mat.top3 89.04%、distinct 9、family 1、roof 0；3 UNKNOWN |
| maze_c2 | 85 | 13/4/3/0/1 | mat.top3 89.66%、distinct 9、family 1、roof 0；3 UNKNOWN |
| maze_c3 | 85 | 14/3/3/0/1 | distinct 8、family 1、roof 0；3 UNKNOWN |
| wheat_c1 | 100 | 21/2/0/0/1 | family 3 类（glass/facade/structure）、roof_form ridge1/slope1/mat2 |
| wheat_c2 | 100 | 21/2/0/0/1 | family 3 类、roof_form 1/1/1 |
| wheat_c3 | 100 | 21/2/0/0/1 | family 4 类（glass/metal/facade/structure）、roof_form 2/1/3（slope 差 1） |
| island_c1 | 100 | 23/0/0/0/1 | 全 PASS |
| island_c2 | 100 | 23/0/0/0/1 | 全 PASS |
| island_c3 | 100 | 23/0/0/0/1 | 全 PASS |
| city_c1 | 100 | 22/2/0/0/1 | fog ratio 0.487<0.55；drawings 23/25（D2.1/D5.5） |
| city_c2 | 92.5 | 21/3/0/0/1 | fog 0.487；暗片 1/54 mean=36.23；drawings 23/25 |
| city_c3 | 100 | 22/2/0/0/1 | fog 0.489；drawings 23/25 |

门禁 UNKNOWN 的原因一致：桥/迷宫为独立生成器旧格式缺少 `.gen.stats.json` sidecar 的 door/fog/brushAudit 字段；不是“通过”。所有非 PASS 原文保存在 stats JSON `maps.<map>.gate.nonpass`。

### 3.3 r494 严口径 NAV（`logs/nav_gate_r624_15.json` 与 `logs/nav_gate_city_v2_final.json`）

| 图 | areas | comps | 主连通率 | 严口径 |
|---|---:|---:|---:|---|
| bridge_c1 | 121 | 1 | 100% | PASS |
| bridge_c2 | 476 | 6 | 98.53% | PASS |
| bridge_c3 | 167 | 1 | 100% | PASS |
| metro_c1 | 1,590 | 9 | 98.55% | FAIL(comps>8) |
| metro_c2 | 1,495 | 11 | 98.13% | FAIL |
| metro_c3 | 1,651 | 10 | 99.15% | FAIL |
| maze_c1 | 444 | 1 | 100% | PASS |
| maze_c2 | 633 | 1 | 100% | PASS |
| maze_c3 | 464 | 1 | 100% | PASS |
| wheat_c1 | 2,747 | 15 | 98.00% | FAIL |
| wheat_c2 | 2,996 | 13 | 99.17% | FAIL |
| wheat_c3 | 3,116 | 12 | 99.01% | FAIL |
| island_c1 | 3,008 | 12 | 97.97% | FAIL |
| island_c2 | 3,593 | 21 | 98.55% | FAIL |
| island_c3 | 3,399 | 15 | 99.26% | FAIL |
| city_c1 | 6,651 | 84 | 97.02% | FAIL |
| city_c2 | 8,694 | 74 | 97.91% | FAIL |
| city_c3 | 7,085 | 80 | 97.50% | FAIL |

说明：主连通率均高于常规 95% 工程线，但严口径把 `comps>8` 视为未收口；该差异是真实技术债（生成器在大型地形/城市街区/地下站体产生若干孤岛或分段），不得以“主连通很高”改判 PASS。

### 3.4 实拍与本地判废（canonical）

| 图 | canonical 张数 | 本地通过/总数 | mean 最小/最大 | 本地/目检结论 |
|---|---:|---:|---|---|
| bridge_c1 | 66 | 66/66 | 44.9 / 160.3 | PASS；桥面/护岸/警戒条正常 |
| bridge_c2 | 66 | 66/66 | 51.5 / 159.4 | PASS；斜拉塔与岸台可读 |
| bridge_c3 | 66 | 66/66 | 68.8 / 157.0 | PASS；断口警戒条黄黑斜纹正常 |
| metro_c1 | 66 | 66/66 | 60.1 / 180.7 | PASS；站台/站厅/废车厢/端墙正常 |
| metro_c2 | 66 | **65/66** | 67.8 / 189.2 | 本地 1 张判废：`HUB_B3A_右` 偏亮诊断；人工 Read 拼板砖缝正常、非死白，官方 gate 100 分；保留诊断差异披露 |
| metro_c3 | 66 | 66/66 | 64.2 / 165.6 | PASS；HUB/H3 小竖缝可辨 |
| maze_c1 | 66 | 66/66 | 54.3 / 181.7 | PASS；夜景砖迷宫有路灯/消防栓/垃圾袋/出口门与橙色箭头 |
| maze_c2 | 66 | 66/66 | 55.6 / 117.6 | PASS；青苔石砌遗迹、木栅/柱/落石 |
| maze_c3 | 66 | 66/66 | 55.0 / 137.0 | PASS；钢警示条纹+竖纹工业风 |
| wheat_c1 | 18 | 18/18 | 90.1 / 146.9 | PASS；金黄麦田/玉米/农场房/筒仓 |
| wheat_c2 | 12 | 12/12 | 91.2 / 148.8 | PASS；绿色麦田+塔楼，左下有一白色斜条道具残留 |
| wheat_c3 | 12 | 12/12 | 63.0 / 141.8 | PASS；黄昏橙云、成垄黄花田 |
| island_c1 | 54 | 54/54 | 60.2 / 159.2 | PASS；玻璃屋/广场/灯塔/东码头/岸线正常 |
| island_c2 | 54 | 54/54 | 50.6 / 157.7 | PASS；村落/船坞/灯塔正常 |
| island_c3 | 54 | 54/54 | 43.5 / 162.3 | PASS；日间海岛村落，黄昏档偏暗；east_dock D2–D4 大块暗岩壁仍为已知债 |
| city_c1 | 54+elev12 | 66/66 | key 39.8/118.6；elev 46.7/86.1 | PASS；夜景主街/霓虹酒店/大堂/F8 可读，电梯厅金灯与轿厢 2×3 金按钮清晰 |
| city_c2 | 54+elev12 | 66/66 | key 37.1/113.9；elev 50.0/84.9 | key54 重拍版 PASS；票亭中景不再贴脸；elev 金灯/2×3 按钮清晰；官方暗片见 3.2 |
| city_c3 | 54+elev12 | 66/66 | key 41.4/123.9；elev 46.5/64.3 | key54 重拍版 PASS；旧全黑 lobby 修为明亮木格栅大堂；entry_close 车顶局部挡；elev 金灯/2×3 按钮清晰 |

全部最终拼板位于 `D:\L4D2_Work\_r624_work\preview\<type>\<map>\<key>\*.jpg`；实拍原图在统计完成后已归档到 `D:\L4D2_Work\_archive_pre_r625\raw\`（见第 7 节），各 `run_wide.json` 随原目录一并保留。

---

## 4. 城市三图专项：形状、图纸、探针与机位修复

### 4.1 形状/种子/塔心实测

| 图 | 种子 | 请求→解析形状 | mask 启用/块数 | 有效面积比 | 省面积 | solids | 塔心 (x,y,z) |
|---|---:|---|---:|---:|---:|---:|---|
| city_c1 | 2001 | oval→oval | true / 22 | 0.7934（45,700 m²） | 20.7% | 6,031 | (-1200, 1200, 460) |
| city_c2 | 2002 | h→h | true / 3 | 0.7565（43,575 m²） | 24.3% | 5,481 | (-1200, 1200, 520) |
| city_c3 | 3004 | wide→wide | false / 0 | 0.6667（38,400 m²） | 33.3% | 6,505 | (-1200, 800, 503) |

### 4.2 drawings 23/25 的精确失败项

三图共同失败：

- **D2.1 配楼数量满足**：c1 `towers=4 需≥6`；c2 `towers=2 需≥6`；c3 `towers=2 需≥6`。
- **D5.5 配楼命名唯一且 6 栋候选可追溯**：c1 仅 `['NE-2','NW-1','NE-1','NW-2']`；c2 仅 `['NE-1','NW-2']`；c3 仅 `['NW-1','SE-1']`。

根因判断（主代理技术裁定）：R603 配楼布局是按方形/旧中心模板写死的候选路径，形状蒙版收缩或塔心随形状移位后，候选落点被裁掉或失配，数量自然低于 6；这是设计层缺陷，不是探针误报。列为下一批 P0，不通过改探针阈值“修绿”。

### 4.3 r564 城市探针

- 旧 `tool/make_nav_polys.py` 已在仓库清理中移除，导致首轮 finalize 缺 `nav_polys.json`、P10b/X3 无法判定。本轮新写 `D:\L4D2_Work\_r624_work\make_nav_polys_r624.py`（中文注释，复用仓库 `nav_parser.py` 与 `r494_nav_conn_audit.py`，按区域数降序取 `comp_rank=1`，输出同历史格式 `nav_polys.json`），并已把 `finalize_city_r624.ps1` 指向该脚本以便复现。
- 重跑结果三图均 **15/16 PASS、UNKNOWN 0、FAIL 1**：唯一 FAIL 为 P10 `nav连通+gate_full`，因 gate 仍有 NOT_MET（c1=2、c2=3、c3=2）；nav 主连通分别为 0.9702/0.9791/0.9750、gate 100/92.5/100，均满足单独 nav≥0.95，但“gate 全绿且 not_met=0”未满足。P10b 层覆盖与 X3 屋顶主连通均 PASS。
- 9 层主连通区域数（c1/c2/c3）：F1 178/161/203、F2 231/203/231、F3 84/82/82、F4 161/157/161、F5 113/95/113、F6 148/142/148、F7 104/78/104、F8 113/110/115；屋顶 X3 均 PASS。

### 4.4 机位错位修复（本轮新增的实际质量改进）

- **city_c2 key54 重拍**（`city_c2_key54_h2.json`）：54/54 PASS，local mean 最小 37.1、最大 113.9（旧 27→37.1）。Read 5 拼板确认：main_street/hero_plaza 票亭退到中景左侧，不再贴脸占满；原 south_blvd 改名 sw_street，改到开阔林荫大道，六向街景建筑无黑墙；west/NE/aerial/lobby/F8 正常。仍余：入口右近贴深色玻璃导致官方暗片 36.23。
- **city_c3 key54 重拍**（`city_c3_key54_w.json`）：54/54 PASS，mean 最小 41.4、最大 123.9（旧 5 张暗/黑、min 8.8→全 PASS）。Read 5 拼板：外景/霓虹酒店/西立面成立；旧版全黑的塔心 lobby 变为明亮大堂（木格栅、沙发、绿植、敞开大门街景），机位错位已修；f8 偏暗但可辨无棋盘；entry_close D1/D4/D6 下部仍有米色车顶近景局部遮挡（作为视觉债披露）。
- **city_c3 elev12 重拍**（`city_c3_elev12_w.json`）：12/12 PASS，min 46.5、max 64.3。旧模板拍到咖啡区已作废归档；新 Read `city_c3/elev12/s1_hall_btn_cab.jpg` 可见墙上金色呼梯灯/按钮，轿厢 D1 木纹内壁 2×3 金按钮清楚。city_c2/c1 elev12 复核亦为真实电梯厅/轿厢按钮，语义有效。

---

## 5. 实拍目检要点（只列可复核事实）

- **桥类**：c1/c2/c3 各 6 拼板均无黑片、无过曝、无漏天/穿模；c3 断口警戒条黄黑斜纹与深灰塌落斜板正常；D5 朝上看桥体接缝略显人工但可接受。材质/屋顶单调是门禁 80 的原因，也与画面观感一致。
- **地铁类**：三图站台、站厅、枢纽、废车厢、长隧道、端墙均可读；c2 `HUB_B3A_右` 白瓷砖砖缝仍可见，非死白；c2 `H3_03`、c3 `H3_03` 白瓷砖竖缝/窄缝存在但未破图。
- **迷宫类**：三主题分化清楚（c1 夜景砖迷宫、c2 青苔石遗迹、c3 工业钢板警示条）；均无黑/过曝；只含 structure 家族、材质种类 7–9、无屋顶坡面，因此门禁结构性项扣分属实。
- **田类**：c1 金黄麦田/农场房/筒仓典型；c2 绿色麦田+塔楼，F2D4 左下白色斜条残留；c3 黄昏橙云黄花田。三图实拍张数按机位表分别为 18/12/12，均通过。
- **海岛类**：三图日间村落、灯塔、船坞可读；c3 色调偏暗黄昏，east_dock D2–D4 大块暗岩壁为 R623 已知债未清；部分朝上/下帧主要是天空或地面，不是黑片。
- **城市类**：见 4.4；旧坏图（c2 票亭挡、south_blvd 黑墙、c3 全黑大堂/旧 elev 咖啡区）已归档，不用作新验收证据。

---

## 6. 六套 VPK 与 C# 控制台自检

### 6.1 六套 VPK

来源：`D:\L4D2_Work\_r624_pack\six_pack_summary_r624.json`（完整 SHA256 亦在统计 JSON）。

| 类型 | 字节 | 条目 | 内容构成 | 冲突 | 缺贴图引用 | SHA256 校验 | verify_all_match |
|---|---:|---:|---|---:|---:|---|---|
| bridge | 9,062,775 | 9 | meta3+bsp3+nav3 | 0 | 0 | true | true |
| metro | 92,371,661 | 76 | meta3+bsp3+nav3+vmt27+vtf35+asset5 | 2 | 0 | true | true |
| maze | 56,432,069 | 9 | meta3+bsp3+nav3 | 0 | 0 | true | true |
| island | 218,058,761 | 65 | meta3+bsp3+nav3+vmt18+vtf33+asset5 | 0 | 0 | true | true |
| wheat | 192,510,294 | 63 | meta3+bsp3+nav3+vmt7+vtf14+asset18+model15 | 0 | 0 | true | true |
| city | 440,165,932 | 146 | meta3+bsp3+nav3+asset13+vmt51+vtf69+model4 | 2 | **3** | true | true |
| **合计** | **1,008,601,492** | **368** | — | 4 | 3 | all true | all true |

- `all_ok=true` 指脚本的逐条目 SHA256/包内成品一致性与体积门槛通过；**不掩盖**冲突条目 metro2/city2，以及 city 的 3 条缺贴图引用——后者确认仅官方 buildings `composite003/005/007`（本轮材质/闭包未完全吞掉官方引用），发布前需由后续打包口收口或在安装说明明确依赖官方 VPK。
- 六个 VPK 位于 `D:\L4D2_Work\_r624_pack\<type>\<type>_r624_campaign.vpk`；本轮未安装进游戏做选图战役实测。

### 6.2 C# 控制台自检

证据：`D:\L4D2_Work\_r624_work\verify\console_selftest_r624.json`。

- 命令模式：`--selftest`；退出码 0；mode=`selftest`。
- 覆盖 mapTypes 6 项：island、wheat、maze、highrise、metro、bridge。
- 天气 6 档、时间 5 档、默认参数表 28 项；默认中心 `22.8170,108.3665`；输出根 `D:\L4D2_Work\ALL15_gen`。
- **边界如实披露**：本轮只验证 C# 控制台自检（参数/枚举/默认值/帮助路径），**没有**启动桌面 GUI 做端到端按钮生成，也没有做 R613 式游戏内功能实测；最终“桌面控制台”交付不能据此 selftest 宣称端到端验收通过。

---

## 7. 证据、归档与工作区

- **主统计**：`D:\L4D2_Work\repo\reports\r624_full_regression_stats.json`（本轮 commit 的唯一数据源）。
- **门禁**：`D:\L4D2_Work\_r624_work\logs\final_gate_<map>.json` + `.log` 共 18 组；汇总 `final_gate_noncity_summary.txt`、`final_gate_city_summary.txt`。
- **城市 finalize**：`_r624_work\city\c{1,2,3}\final\` 下 `drawings_r624.json/.md`、`nav_gate.json`、`nav_polys.json`、`nav_stats.json`、`city_probe_r624.json/.md`；重跑探针日志与 `nav_polys_all.log`。
- **NAV 严口径**：`_r624_work\logs\nav_gate_r624_15.json`、`nav_gate_city_v2_final.json`。
- **实拍与拼板**：最终拼板 `_r624_work\preview\`（91 JPG）；canonical 原图（996 张）、旧尝试、R622/R623 历史原图及其 `run_wide.json` 已移至 `D:\L4D2_Work\_archive_pre_r625\raw\`（`r624_shots`、`r624_archived_shots`、`r624_archived_preview`、`r622_shots`、`r623_shots`），不删除；门禁/finalize/NAV/VPK 日志仍在活动工作区，最终预览保持可直接查看。活动 `_r6*` 图片归档后 **181≤500**（R622 31 + R623 59 + R624 91）。
- **VPK/自检**：`_r624_pack\six_pack_summary_r624.json` + 六 VPK；`_r624_work\verify\console_selftest_r624.json`。
- **工具**（均在 `_r624_work`，带中文注释，属本轮工作区证据，不强行塞入仓库主线）：`collect_r624_stats.py`、`make_nav_polys_r624.py`、`finalize_city_r624.ps1`（已修 nav_polys 入口）。
- **提交**：本轮只本地提交报告/统计/roadmap，不 push；既有未跟踪 `reports/r148_campaign_*.json` 不纳入本轮提交。

---

## 8. 偏差、遗留与下一批队列

| 优先级 | 项 | 验收方向 |
|---|---|---|
| P0 | 城市形状感知配楼数量与命名（D2.1/D5.5） | 三图均 ≥6 栋候选可追溯，drawings 25/25，且不破坏塔心/街道 |
| P0 | 城市夜景雾衰减 | `fog.end/短边` 三图 ≥0.55 或由主代理重新裁定夜景档并记录；不可只改阈值 |
| P0 | 城市 c2 入口右暗片 + c3 车顶遮挡 | 改机位或补光后重拍 key54，c2 官方暗片 0；elev12 语义保持 |
| P1 | 非城市 NAV 孤岛 + city r494 comps | metro 9/11/10、wheat 15/13/12、island 12/21/15、city 84/74/80 收敛到 ≤8 或分阶段降块 |
| P1 | metro_c2 HUB_B3A 本地诊断与官方口径统一 | 明确过曝口径或在拼板/脚本中分层；不掩盖 65/66 本地 FAIL |
| P1 | 视觉结构项 | bridge/maze 材质种类与 family/roof_form；metro family_ok；wheat family/roof slope；bridge/maze sidecar 缺项（door/fog/brush_planes）补齐后在门禁给出真值 |
| P2 | 城市/海岛残留视觉债 | island_c3 east_dock 暗岩、wheat_c2 白色斜条、metro 白瓷砖高光、city c2 入口近贴玻璃等逐项目检归零 |
| P2 | 打包告警 | metro/city VPK 冲突 2+2、city 缺失官方贴图引用 3 条在最终发布 VPK 前确认/消除 |
| P2 | C# 控制台端到端 | GUI 启动→选类型/天气/时间→生成→编译→输出路径实测；R613 式电梯/闸门功能回归；整章战役实测 |
| P2 | 旧 `tool/make_nav_polys.py` | 本轮的 `make_nav_polys_r624.py` 可后续按中文注释规范入库（非本轮阻塞项） |

说明：R618 仍为 pending 的长期项不因本轮回归自动关闭；Q5/Q6 的 216 全量标准仍挂账，本轮 996 张为按类型机位表（66/54/18/12）之 canonical 回归实拍，不冒充 216 全量全读。

---

## 9. 信心指数与数据来源

- 对“18 图构建产物大小、门禁得分与 counts、NAV areas/comps/主连通、实拍张数与 mean、VPK 体积/条目/哈希、C# selftest 结果”的信心：**0.95**（全部由机读 JSON 二次核验，并写入 `r624_full_regression_stats.json`）。
- 对“目检结论与缺陷归因”的信心：**0.82**（拼板均 Read；个人观感与机位归因存在主观性，且 GUI/战役/功能未实测）。
- 综合本轮交付信心：**0.86**。整体不是全绿验收，已如实列明 8 类遗留。
- 数字来源逐项：构建字节与 SHA256、门禁原件、实拍统计、VPK、selftest 均见 `reports/r624_full_regression_stats.json` 及其引用的 `D:\L4D2_Work\_r624_work\logs\`、`city\cN\final\`、`_r624_pack\six_pack_summary_r624.json`、`verify\console_selftest_r624.json`；未用推测补数。