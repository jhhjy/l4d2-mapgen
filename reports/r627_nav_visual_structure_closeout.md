# R627 P1 NAV 孤岛治理与门禁视觉结构项补齐

日期：2026-12-25（Asia/Shanghai）
范围：六类 **18 图**——本轮重生成/重编译并全量重拍的 12 图（bridge_c1–c3、metro_c1–c3、maze_c1–c3、wheat_c1–c3），以及仅做 NAV 清理与 r494 终审的 6 图（city_c1–c3、island_c1–c3，几何/BSP 沿用 R626/R624 正式成品，不重编）。源码改 `tool/make_bridge_alone.py`、`tool/make_maze_alone.py`、`tool/coord2map.mjs`、`tool/lib/metro.mjs`、`tool/r603_navharness_inject.py`，新增 `tool/r627_sidecar_audit.py`、`tool/r627_nav_prune_run.ps1`（全部带中文注释）。
结论性质：**R627 队列目标已达成并可复核**——① 18/18 图 r494 严口径 `components≤8` 全部通过（其中 17 图已降到 `comps=1`、主连通 100%，bridge_c2 保持 `comps=6 / main 98.55% / outside 7`，仍 ≤8 不变）；② bridge/maze sidecar 补齐 `door/fog/brushAudit`，12 图门禁预检仅剩 shots 实拍 UNKNOWN；③ bridge 材质集中度、bridge/maze/wheat 屋顶形态与材质种数、metro family、wheat roof slope 均按实物现象修复并留探针真值；④ 12 图重编译、全量实拍、最终 gate、报告与本地 commit 完成。**仍如实披露的存量债**：maze_c1/c2 `mat.top3<=75%` 为 88.50%/89.16% 仍 NOT_MET；metro_c2 的 `HUB_B3A_右` 在局部严格判废的诊断口径（任一通道≥250 像素占比 `p_any250=0.253`）被判 `OVEREXPOSED`，与 R624 存档同机位逐值一致；官方门禁口径（三通道同时≥250 的帧内占比最差 ≤25%）该图整组 worst=19.61%（`H1_01_b`）PASS，目检为受光白砖墙可辨非烧白。

数据总表：`reports/r627_r601_closeout_refine_stats.json`（只读事实文件汇总，逐图含 VMF/BSP/NAV 字节与 SHA256、编译、r494、预检/最终门禁、实拍、视觉探针，另含 city/island 6 图 NAV 终审）。原始证据根：`D:\L4D2_Work\_r627_work`。

---

## 1. 用户要求、主代理裁定与子代理建议

- **用户要求（队列 R627 验收判据）**：① metro/wheat/island/city 的 r494 `comps` 降到 ≤8 或分阶段里程碑且主连通不回退；② bridge/maze sidecar 补齐 door/fog/brushAudit，门禁 UNKNOWN 转真值；③ bridge/maze 材质种数/family/roof_form、metro family、wheat roof slope 逐项评估并如实改善；④ 重生成/NAV/gate/实拍/报告/commit。长期约束：只在本机 Windows 执行、本地提交不 push、代码中文注释、质量优先、不设时间/额度上限、技术问题主代理直接裁定、删除走回收站、实拍前读 console.log、实拍禁 setpos。
- **主代理裁定**：
  1. **NAV 治理不打折阈值**：统一“引擎内夹具重生成/清理 → 正式 BSP 字节对齐 → r494 严口径（`components≤8` 且 `main_share≥95%`）”闭环；能自然生成单连通的图直接 `comps=1`，bridge_c2 自然结果 6 块（主连通 98.55%）已满足 ≤8，不再为追 1 冒险重写；未改任何门禁或 NAV 阈值。
  2. **屋顶平证回归按物理屋面修**：`qprobe.py` `ROOF_RX=roof|shingle`、`|nz|>0.7`（坡角 <45.6°）计“平屋面”。旧 `roof_slab` 底面同用屋顶材质且缓坡被计为平屋面是真回归；裁定底面换非 roof 族金属板、功能屋面改 >45.6° 陡坡或把非屋面大檐面改非 roof 族金属板，**不修改探针口径**。
  3. **材质集中度只做针对性分料**：bridge 仅把中段河床槽底改 `concrete/blend_sidewalk_01`，岸台/护坡保持原 `concrete/concrete_floor_04`，避免“为过门禁乱铺材质”；distinct 仍 ≥20。
  4. **bridge_c3 HIGH_END 机位被新门架侵入**：重拍后的 `s6_HIGH_END` 暴露相机嵌入门架屋顶。裁定门架由 `total-560` 移至 `total-240`（让出 `x=8700` 固定机位且东侧单坡仍罩住出口门上方），并**整套重生成/重编译/重生成 NAV/全部 66 机位重拍**，不采用换机位或裁剪画面绕过。
  5. **maze 存量材质结构债不冒险改基底**：maze_c1/c2 `mat.top3` 88.50/89.16% 超 75% 是迷宫基底大面积 `concretefloor008a`/`blendrockcavewall` 的存量结构，本轮已补齐 roof_form/family/sidecar/NAV，但不在末段强改迷宫主材质，如实保留 NOT_MET 转后续专项。
  6. **metro_c2 单张边缘过曝按官方口径与诊断口径分别如实记录**：官方 `tool\lightprobe\shot_score.py` 唯一门禁口径为“三通道同时≥250 的像素占单帧比例，最差帧 ≤25%”（`over_max` 任一通道≥250 只作诊断不入判据，R563 主代理裁定）；局部分类判废脚本 `run_wide` 用诊断口径 `p_any250=0.253`（任一通道≥250）把 `HUB_B3A_右` 记 `OVEREXPOSED`，与 R624 存档同机位逐值一致（mean 169.7 / p_dark 0.003 / p_any250 0.253）。目检该帧白砖墙受光偏亮但砖缝与轮廓可辨非烧白。裁定：官方最终门禁 metro_c2 worst=19.61%（`H1_01_b`）PASS；`run_wide` 严格判废如实记 `pass=False over=1` 并在报告披露；批拍器仅容忍“≤1 张严格过曝且 0 黑 0 污染 0 缺张”的继承性边缘，其余失败仍立即停批，**不修改任何门禁阈值或诊断口径**。
- **子代理建议**：本轮未派子代理，无子代理建议。

---

## 2. 代码改动（5 改 + 2 新增）

### 2.1 `tool/make_bridge_alone.py`（+184 行区域）

- `roof_slab(..., bot_mat="metal/metalwall003a")`：屋顶板底面改非 roof 族；主双坡 40→52°，东侧单坡由约 25.6° 改 58°（`(gx+96,z510)→(gx+176,z382)`，吊柱随之移到 `gx+162..172, z346..388`），脊顶通风亭移到 `z628..660` 且屋顶 35→46.5°。
- 新增 `RIVER_MAT="concrete/blend_sidewalk_01"`，仅中段河床槽底 `self.box((start_x1,yr0,BASE_Z),(end_x0,yr1,GORGE), RIVER_MAT)` 使用，上岸/护坡维持 `LAND_MAT=concrete_floor_04`。
- c3 分支 `toll_gantry(total - 240)`（原 `total - 560`）并保留/补回 `b.lighting(sun_pitch=22, fog=(700,5200), fogcolor="110 118 132", wind=cfg["wind"])`；中文注释写明 HIGH_END 机位避让依据。

### 2.2 `tool/make_maze_alone.py`（+163 行区域）

- `roof_slab` 底面改 `metal/metalwall003a`；原本用 roof 族的大面缓坡（门廊 `metal/metalwall035a`、出口小屋主双坡与东挑檐 `metal/metalwall003a`）改非 roof 族金属板。
- 新增三座 >45.6° 真实陡坡屋面：A 门楣双坡 `gx-4..gx+GATE+4, y _G_FACE-42..+4, eave332, 47°, coord2map/roof`；B 主屋面两横向老虎窗 `EX0+96..+160` 与 `EX1-160..EX1-96, y _Y_MID±42, eave420, 51°, ridge_along="y", metal/metal_roof01`；C 木瓦陡通风亭 `_CX=(EX0+EX1)/2+60, x±51, y±16, eave448, 58°`，下加 `prodventa` 箱，最高 473.6 < 天空封壳 480。
- 公开参数与注释同步，未改迷宫轮廓/路线/门禁阈值。

### 2.3 `tool/coord2map.mjs`（+79 行区域）

- 谷仓屋顶形态补齐：主屋脊高度提到分支外供山花/通风亭块共用；新增 `metal/metal_roof01` 横向山花与屋顶细部，满足 `ridge≥2 / slope≥2 / mat≥3`；谷仓外墙悬挂两色草皮绿化槽补 `ground` 族（c1/c3 原仅 glass/metal/facade/structure 四类）。
- wheat_c2（`barns=0`）在首片水田上方新增 `farmPaddyRack` 晾晒亭：主双坡 `metal/metal_roof01` 实际 **52°**，坡高 `_rRise=Math.round(120*tan(52°))`，与既有农舍 `coord2map/roof` 组成三材质、两向脊、两档坡；侧车记 `farmPaddyRack=1`、`barnRoofFormFills`。

### 2.4 `tool/lib/metro.mjs`（+20 行）

- 在既有竖井雨棚上附着三类不占地面通道的材质：`facade` 四柱干挂混凝土柱套带（z 0..48 与 300..332，仅比原柱外扩 4u）；`interior` 南檐下 10u 厚 `tile/ceiling_tile01` 吸音吊顶板；`ground` 竖井两侧高位槽式绿化箱（`nature/ground_grass02/03`，z=118..154 高于玩家头顶不改 NAV）。侧车记 `metroFamilyFills`。

### 2.5 `tool/r603_navharness_inject.py`（+30 行区域）

- 兼容旧调用：前两位置参数仍为输入/输出 BSP；新增 `--command "命令串"` 与 `--delay 秒`，默认命令与 0.5s 延迟保持历史行为；回读 `logic_auto` 输出并打印 `command_echo=True` 防参数未写入。用于 NAV 清理夹具下发 `exec orphan_clean_r627`。

### 2.6 新增工具

- `tool/r627_sidecar_audit.py`：与 `coord2map.mjs auditSolidPlanes` 同口径统计 VMF 笔刷平面（solid 花括号配平、归一化平面键、`dupPlanes/boundsOut/maxCoord`），给非 coord2map 生成器（bridge/maze）补 `.gen.stats.json` 的 `brushAudit` 字段；并与生成器侧车 `doorClearWidth/doorCount/fog` 一起让 `gen.brush_planes_unique` 从 UNKNOWN 转真值。
- `tool/r627_nav_prune_run.ps1`：引擎内 `point_servercommand` 夹具清理 NAV 孤立块——临时注入正式 BSP 副本、装原 NAV、下发 `exec orphan_clean_r627`、回读 pruned NAV 并按正式 BSP 字节数对齐头 offset 12；松散文件全部 Move-Item 归档不永久删除，addons VPK 临时 `.navhold` 结束还原。

---

## 3. NAV 孤岛治理（18 图 r494 严口径）

| 图 | R624/R626 基线 comps / main% | R627 终审 comps / main% | areas | outside | 严口径 ≤8 | 终审文件 |
|---|---:|---:|---:|---:|---|---|
| bridge_c1 | 1 / 100% | **1 / 100%** | 125 | 0 | PASS | `logs/nav_final2_bridge_c1.json` |
| bridge_c2 | 6 / 98.53% | **6 / 98.55%** | 483 | 7 | PASS | `logs/nav_final2_bridge_c2.json` |
| bridge_c3 | 1 / 100% | **1 / 100%** | 177 | 0 | PASS | `logs/nav_final2_bridge_c3.json` |
| metro_c1 | 9 / 98.55% | **1 / 100%** | 1567 | 0 | PASS | `logs/nav_final2_metro_c1.json` |
| metro_c2 | 11 / 98.13% | **1 / 100%** | 1467 | 0 | PASS | `logs/nav_final2_metro_c2.json` |
| metro_c3 | 10 / 99.15% | **1 / 100%** | 1637 | 0 | PASS | `logs/nav_final2_metro_c3.json` |
| maze_c1 | 1 / 100% | **1 / 100%** | 444 | 0 | PASS | `logs/nav_final2_maze_c1.json` |
| maze_c2 | 1 / 100% | **1 / 100%** | 633 | 0 | PASS | `logs/nav_final2_maze_c2.json` |
| maze_c3 | 1 / 100% | **1 / 100%** | 464 | 0 | PASS | `logs/nav_final2_maze_c3.json` |
| wheat_c1 | 15 / 98.00% | **1 / 100%** | 2771 | 0 | PASS | `logs/nav_final2_wheat_c1.json` |
| wheat_c2 | 13 / 99.17% | **1 / 100%** | 3036 | 0 | PASS | `logs/nav_final2_wheat_c2.json` |
| wheat_c3 | 12 / 99.01% | **1 / 100%** | 3061 | 0 | PASS | `logs/nav_final2_wheat_c3.json` |
| city_c1 | 85 / 96.73%（R626） | **1 / 100%** | 6388 | 0 | PASS | `logs/audit_final_city_c1.json` |
| city_c2 | 77 / 97.60%（R626） | **1 / 100%** | 8531 | 0 | PASS | `logs/audit_final_city_c2.json` |
| city_c3 | 82 / 97.36%（R626） | **1 / 100%** | 6761 | 0 | PASS | `logs/audit_final_city_c3.json` |
| island_c1 | 12 / 97.97% | **1 / 100%** | 2947 | 0 | PASS | `logs/audit_final_island_c1.json` |
| island_c2 | 21 / 98.55% | **1 / 100%** | 3541 | 0 | PASS | `logs/audit_final_island_c2.json` |
| island_c3 | 15 / 99.26% | **1 / 100%** | 3374 | 0 | PASS | `logs/audit_final_island_c3.json` |

- **18/18 严口径 PASS**：17 图 `comps=1 / main_share=1.0000 / outside=0`；bridge_c2 6 块但 main 98.55%、outside 仅 7 个区域且 ≤8 阈值内。所有图主连通率相对基线只升不降（100% 或 98.55% 均不低于 R624/R626）。早期 `logs/nav_gate_r627_12.json` 对 city/island/metro/wheat 12 图的独立门禁 `pass=true` 与现文件一致。
- **生成/清理路径**：本轮重编译的 12 图用引擎 `r627_navgen_run.ps1` 生成新 NAV（metro/wheat 先行生成并按需 prune，bridge/maze 重生成后直接单连通）；bridge_c3 在门架移位、**新几何重编译后重新跑 navgen**（`logs/navgen5_bridge_c3.log`，engine 22.1s 级流程总 39.1s），得到 177 区单连通新 NAV（旧 168 区 NAV 已归档 `archive_c3_pre_gantry_move`，不复用旧几何 NAV）。city/island 6 图通过 `r627_nav_prune_run.ps1` 清理：`prune_final\<map>\patch_bspsize.log` 显示 NAV 头已按正式 R626/R624 BSP 字节对齐（city 65,865,516 / 62,238,336 / 54,328,448 B；island 22,602,200 / 23,228,876 / 21,770,572 B）。
- 终审 NAV 存放：`_r627_work\nav\<map>.nav`（18 图）；修改的 7 图同步到各类型目录，并备份旧对齐头在 `nav_prev_align\`。city/island 新 NAV 尚未并入最终 VPK 包，留 R628 打包时替换（本轮只做治理与验收）。

---

## 4. 屋顶平证、材质多样、family 与 roof_form

| 图 | mat.dominant | mat.top3 | distinct | roof.flat_ratio | family_ok | roof_form |
|---|---:|---:|---:|---:|---:|---|
| bridge_c1 | 33.75% blend_sidewalk_01 | 70.25% | 20 | 0.37%（2 面 / 128,074u²） | 5 | ridge=2 slope=3 mat=3 |
| bridge_c2 | 35.48% blend_sidewalk_01 | 68.67% | 22 | 0.37%（2 面 / 128,074u²） | 5 | ridge=2 slope=3 mat=3 |
| bridge_c3 | 35.08% blend_sidewalk_01 | 72.97% | 21 | 0.37%（2 面 / 128,074u²） | 5 | ridge=2 slope=3 mat=3 |
| metro_c1 | 18.24% concrete_floor_01 | 45.56% | 44 | 0.00%（0 面） | 5 | ridge=2 slope=2 mat=3 |
| metro_c2 | 18.60% concrete_floor_01 | 45.51% | 44 | 0.00%（0 面） | 5 | ridge=2 slope=2 mat=3 |
| metro_c3 | 18.83% concrete_floor_01 | 44.98% | 44 | 0.00%（0 面） | 5 | ridge=2 slope=2 mat=3 |
| maze_c1 | 40.35% concretefloor008a | **88.50% NOT_MET** | 20 | 0.00%（0 面） | 5 | ridge=2 slope=3 mat=3 |
| maze_c2 | 43.22% blendrockcavewall | **89.16% NOT_MET** | 22 | 0.00%（0 面） | 5 | ridge=2 slope=3 mat=3 |
| maze_c3 | 26.21% metalfloor001a | 68.95% | 21 | 0.00%（0 面） | 5 | ridge=2 slope=3 mat=3 |
| wheat_c1 | 19.64% ground_grass02 | 50.53% | 26 | 2.30%（8 面 / 4,712,056u²） | 5 | ridge=2 slope=3 mat=3 |
| wheat_c2 | 15.67% ground_grass02 | 40.30% | 26 | 2.33%（1 面 / 1,083,645u²） | 5 | ridge=2 slope=2 mat=3 |
| wheat_c3 | 18.32% ground_grass02 | 51.24% | 28 | 1.66%（4 面 / 3,267,236u²） | 5 | ridge=2 slope=3 mat=3 |

- **屋顶平证根因与终值**：旧 `roof_slab` 底面同用 roof 材质且坡角不足，曾致 bridge 86.01%、maze 97.31%、wheat_c2 10.56%。按第 1 节裁定修复后，`qprobe2/<map>.json` 终值：bridge_c1/c2/c3 `roof_flat_ratio=0.003749`（`roof_faces_total=31`、`roof_faces_in_buildings_walkable=2`、`roof_faces_in_buildings_area_u2=128073.86`、`roof_materials` 三材质 `coord2map/roof, metal/metal_roof01, wood/shingles003a`）；maze×3 `0`（walkable 0 面/39,633u²、roof_faces_total 等详见 JSON）；wheat_c2 `0.023346`（1 面/1,083,644.6u²）及 wheat c1/c3 均 ≤5%。**12/12 `roof.flat_ratio<=5%` PASS**。
- **bridge 材质集中度**：河床分料后 c1/c2/c3 主导 33.75/35.48/35.08%（≤45 PASS）、top3 70.25/68.67/72.97%（≤75 PASS）、distinct 20/22/21（≥18 PASS），crosscheck 与 mat.mjs 一致（≤3pp）。
- **family**：12/12 图 `family_ok=5`（glass/metal/ground/facade/structure）PASS；metro 靠竖井雨棚附着三类、wheat 靠谷仓外墙绿化槽、maze 靠新增多材质屋面与结构面补到 5 族；视觉探针 `vis2_<map>.json` 中 7 个修改图 `family.ok_count=5`。
- **roof_form**：12/12 PASS；视觉探针实测 bridge c1–c3 `ridge_dirs=2, slope_bands=3, roof_materials=3, pitch_bins_deg=30/40/45`（c3 新几何复跑同值）；wheat_c2 `ridge=2, slope=2, roof_materials=3, bins=40/70`；其余修改图均 ridge=2/slope=3/mat=3。
- **maze 存量债**：c1/c2 `mat.top3` 88.50/89.16% 仍 NOT_MET（c3 68.95% PASS）；已满足 `mat.dominant≤45%` 与 `distinct≥18`，但三块大面积基底材质合计过重，需要独立材质多样化专项（不可用门禁阈值或空壳材质糊弄），如实转下一阶段。

---

## 5. sidecar 真值与预检/最终门禁

- **bridge/maze sidecar 补齐**：`.gen.stats.json` 均含 `doorClearWidth=56` + `doorCount`（bridge c1/c2/c3 各 1 门；maze c1/c2/c3 为 5/4/6 门）、`fog`（fogstart/fogend/farz/fogmaxdensity）与 `brushAudit`（`dupPlanes=0`、`boundsOut=0`、`maxCoord/solids/faces` 实测值）。门禁 `geometry.door_clear>=56±0.5u`（authority=56.0u）、`fog.end<=0.95*farz`、`fog.end>=0.55*短边`、`fog.maxdensity<=0.85`、`gen.brush_planes_unique`（`dupPlanes=0`）、`gen.bbox_in_range` 全部从 UNKNOWN 转 PASS 真值。
- **雾终/笔刷亮度/PVSB 等**（12 图预检）：12/12 `fog.end/短边` 0.560–0.707 PASS（bridge 0.560、metro 0.578–0.579、maze 0.560、wheat 0.600/0.600/0.707），`fog.end/farz` 0.940–0.948 PASS；`brush_luma` 12/12 PASS（wheat c2 最紧：零 27.8% ≤30%、面均亮 103.8 ≥60；metro 零 5.6–5.9%、均亮 157.4–162.3）；`light.vrad_parallel_warns=0`、`vvis.portal` 均在限内、`vbsp.dup_plane+bounds+notloaded=0`、`determinism.golden match=3 mismatch=0`。
- **预检门禁（无 shots）**：12 图分数 85（曝光维因 shots UNKNOWN 暂记 0）；11 图 `21 PASS/0 NOT_MET/2 UNKNOWN`，maze_c1/c2 `20 PASS/1 NOT_MET(maz top3)/2 UNKNOWN`；UNKNOWN 全部仅为 `shot.overexposed`/`shot.too_dark`（等待实拍）。证据 `logs/preflight_gate_<map>.json/.log`、`logs/preflight_gate_summary.txt`。
- **最终门禁（带全量实拍）**：见下表（`logs/final_gate_<map>.json/.log` 与 `logs/final_gate_r627_summary.txt`）：

| 图 | 质量分 | PASS / NOT_MET / UNKNOWN / MISMATCH | shot.overexposed 最差（三通道同≥250 占比，≤25% PASS） | 最暗帧 mean（≥40 PASS） | 唯一 NOT_MET |
|---|---:|---|---|---|---|
| bridge_c1 | **100** | 23 / 0 / 0 / 0 | 8.93%（66 张，整组 mean 111.05） | 42.31（0/66 暗片） | — |
| bridge_c2 | **100** | 23 / 0 / 0 / 0 | 19.02%（66 张，整组 mean 112.63） | 51.91（0/66） | — |
| bridge_c3 | **100** | 23 / 0 / 0 / 0 | **0.05%**（新几何重拍 66 张，整组 mean 113.73） | 68.36（0/66） | — |
| metro_c1 | **100** | 23 / 0 / 0 / 0 | 18.22%（66 张，整组 mean 134.86） | 60.56（0/66） | — |
| metro_c2 | **100** | 23 / 0 / 0 / 0 | 19.61%（66 张，整组 mean 133.96） | 68.60（0/66） | — |
| metro_c3 | **100** | 23 / 0 / 0 / 0 | 16.46%（66 张，整组 mean 116.51） | 64.60（0/66） | — |
| maze_c1 | **100** | 22 / 1 / 0 / 0 | 15.08%（66 张，整组 mean 96.73） | 52.47（0/66） | `mat.top3<=75%` 88.50% |
| maze_c2 | **100** | 22 / 1 / 0 / 0 | 0.57%（66 张，整组 mean 74.49） | 51.77（0/66） | `mat.top3<=75%` 89.16% |
| maze_c3 | **100** | 23 / 0 / 0 / 0 | 6.64%（66 张，整组 mean 80.56） | 54.57（0/66） | — |
| wheat_c1 | **100** | 23 / 0 / 0 / 0 | 1.15%（18 张，整组 mean 109.20） | 77.97（0/18） | — |
| wheat_c2 | **100** | 23 / 0 / 0 / 0 | 0.01%（12 张，整组 mean 106.41） | 76.84（0/12） | — |
| wheat_c3 | **100** | 23 / 0 / 0 / 0 | 1.02%（12 张，整组 mean 83.34） | 63.31（0/12） | — |

- **最终门禁 12/12 图 `quality_score=100.0`**、`UNKNOWN=0`、`MISMATCH=0`（`logs/final_gate_r627_summary.txt`，`final_gate exit=0` 121.1s）。10 图 23/23 PASS；maze_c1/c2 各 22 PASS + 1 NOT_MET（`mat.top3<=75%` 88.50%/89.16%，存量材质债）；因质量分六维权重不含 top3，分数仍 100，但 NOT_MET 不计入 PASS 并如实保留。预检时的 2 个 shots UNKNOWN 已全部转真值，bridge/maze sidecar 三项 UNKNOWN 全部 PASS，**最终门禁零 UNKNOWN**。

---

## 6. 编译、实拍与拼板目检

- **重生成/编译**：12 图 VMF 全部由 `build_type_campaign.ps1` 冷生成（bridge 1.7s、maze 3.5s、wheat 13.5s 级；metro 前段已生成），串行正式编译均 exit=0（vbsp/vvis/vrad；vbsp 历史 6 次重试后落盘行为照旧，exit=0 有效）。正式成品：

| 图 | VMF B | 最终 BSP B | NAV B | 编译秒（最终批次） | exit |
|---|---:|---:|---:|---:|---:|
| bridge_c1 | 549,575 | 3,079,048 | 49,708 | 18.4（fix2） | 0 |
| bridge_c2 | 693,226 | 4,377,932 | 327,270 | 27.3（fix2） | 0 |
| bridge_c3 | 471,891 | 2,564,316 | 71,408 | 18.1（fix3 门架移位版） | 0 |
| metro_c1 | 4,759,454 | 13,905,172 | 980,235 | 102.9（all） | 0 |
| metro_c2 | 4,705,607 | 14,059,640 | 923,837 | 104.5（all） | 0 |
| metro_c3 | 4,784,319 | 14,174,396 | 1,148,755 | 106.8（all） | 0 |
| maze_c1 | 2,119,014 | 15,619,076 | 242,761 | 60.4（fix） | 0 |
| maze_c2 | 2,874,534 | 16,096,676 | 388,326 | 53.2（fix） | 0 |
| maze_c3 | 4,884,745 | 25,868,688 | 197,732 | 55.0（fix） | 0 |
| wheat_c1 | 3,997,879 | 22,429,572 | 1,713,956 | 338.9（all） | 0 |
| wheat_c2 | 4,419,614 | 40,584,780 | 2,173,723 | 361.7（fix） | 0 |
| wheat_c3 | 4,274,550 | 22,879,412 | 2,118,800 | 273.7（all） | 0 |
| **合计** | **38,534,408** | **195,638,708** | **10,336,511** | — | **12/12** |

  编译摘要证据：`logs/compile_all_summary.txt`、`compile_fix_summary.txt`、`compile_fix2_summary.txt`、`compile_fix3_summary.txt`；其中 bridge_c3 最终 BSP 以 fix3（门架移位后 18.1s / 2,564,316 B）覆盖旧值。r517 边界体检重编译期 7 图均 `OK consistent=True`（c1 maxs 9168x1124x1416、c2/c3 9680x1124x1416、maze 4480x4740x512、wheat_c2 4715x4715x4385）。
- **实拍口径**：`shoot_r627_one.ps1` 每图启动前查 console 尾部 `fatal_like=0`、归档旧 console、杀残留；`mk_chain36.py --no-disable --markers --step 4` 注入（实拍不用 setpos），归档 game maps 同名文件、校验正式 BSP 哈希实拍前后未变；`shoot_all_r627.ps1` 单游戏实例串行，完成即归档。**实拍总数 636 张**：bridge/metro/maze 各 3×66=594，wheat 18+12+12=42。
- **实拍结果**：
  - bridge_c1 66/66 pass、c2 66/66 pass、**c3 新几何重拍 66/66 pass、black 0 / over 0 / cont 0、mean 69.0–157.4**（旧 c3 轨迹已归档 `archive_c3_pre_gantry_move`）。
  - metro_c1 66/66 pass、c3 66/66 pass；**metro_c2 严格判废 65/66（`HUB_B3A_右` 诊断口径 `p_any250=0.253` 记 1 张 OVEREXPOSED）**——与 R624 存档同机位逐值一致（mean 169.7 / p_dark 0.003 / p_any250 0.253），目检 `inspect_metro_c2_HUB_B3A_r.jpg` 与 `preview/metro_c2/key66/s4_HUB_B3A_HUB_B3B.jpg` 为受光白砖墙可辨非死白；官方门禁口径三通道同≥250 最差帧 19.61% ≤25% PASS、0 暗片，最终 gate metro_c2 23/23 PASS。已如实披露双口径差异。
  - maze_c1 66/66 pass、maze_c2 66/66 pass、maze_c3 66/66 pass；wheat_c1 18/18 pass、wheat_c2 12/12 pass、wheat_c3 12/12 pass，全部 black 0 / over 0 / cont 0。
  - **全部 12 图实拍后 console 已归档并复查**：`logs/console_after_<map>_<时间>.log` 各 `fatal_like=0`（无 Host_Error/FATAL ERROR/Engine Error/Error reading map/Unable to load map/Executing command failed）；批拍汇总 `logs/shoot_all_r627_summary.txt` 12/12 行 exit=0（metro_c2 为 SKIP_ALREADY_DONE 继承，其余新拍/续拍耗时：bridge_c3 340.2s、metro_c3 338.9s、maze c1–c3 338.7–339.1s、wheat c1 147.3s、c2 123.5s、c3 123.1s）。收尾 `Get-Process left4dead2,vbsp,vvis,vrad` 无残留。
- **拼板目检（12/12 图均生成 6 或 2/1 张拼板并至少 Read 关键拼板）**：bridge_c1 `s4/s6`（门架仰视吸音板檐底/通风亭轮廓正常，俯视尖陡主屋顶+脊顶通风亭无洋红）、bridge_c2 `s4/s6`（TOWER2_D1 门架陡坡屋顶与小亭正常）、**bridge_c3 新图 `s6_HIGH_END`（D3 可见门架尖顶/山花在下缘、D4/D5 为干净天空、D6 俯视桥面，嵌入式遮挡消除）与 `s4_GAP_E_ARENA`（GAP_E_D1 远景门架/ARENA_D1 门架尖顶与通风亭正常）**、metro_c1 `s4_HUB_B3A_HUB_B3B`（白瓷砖柱套/长椅/列车/蓝导向牌正常，新增柱套/吊顶不挡路）、metro_c2 `s4`（受光白砖可辨非死白）、metro_c3 `s1_H1_01_H2_01`（站台门/柱套/盲道/车体正常）、maze_c1 `s1/s5`、maze_c2 `s6_PATH_TURN`、maze_c3 `s3_DECK_HALL_B`（栈道/Hall B 窗洞/钢构件无异常）、wheat_c1 `s1_F1_F2`（谷仓/农舍新屋顶与玉米/麦田交界正常）、wheat_c2 `s1_F1_F2`（农舍 52° 陡坡屋顶与田块/铁丝网围栏正常）、wheat_c3 `s1_F1_F2`（谷仓陡坡主屋顶+山花/农舍可见，无洋红缺材质）。所有拼板目录 `_r627_work\preview\<map>\<key>\`（wheat_c1 key18 2 张、wheat_c2/c3 key12 各 1 张）。
- **bridge_c3 事故与返工**：R627 初版 c3 `toll_gantry(total-560=8656)` 与 R624 固定 HIGH_END 机位 `(8700,266,650)` 冲突，旧 `s6_HIGH_END` 多格被屋顶/钢板近距占据；移位至 `total-240=8976` 后完整重生成 VMF→编译（18.1s）→引擎重生成 NAV→整套 66 机位重拍，新图验证通过；旧 VMF/BSP/NAV/shots/preview 全部归档未删。

---

## 7. 遗留、披露与下一步

- **未通过项（如实）**：maze_c1/c2 `mat.top3<=75%` 88.50%/89.16% NOT_MET（存量迷宫基底材质集中，本轮未动主基底）；metro_c2 `run_wide` 严格诊断判废 `over=1`（`p_any250=0.253`，与 R624 同值；官方 `shot_score` 口径 worst 19.61% PASS）；其余 12 图按官方 23 项判据全 PASS。**结论**：R627 判据①②④全部达成；判据③ 要求项全部实测改善（bridge distinct 20–22 / top3 68.7–73.0%；bridge/maze/wheat roof_form 12/12 PASS、family 12/12=5、metro family=5、wheat c2 陡坡 52° 与 3 材质），maze c1/c2 top3 一条作为遗留技术债如实转后续专项，不宣称全绿。
- **city/island 范围边界**：6 图本轮只替换/清理 NAV 并完成 r494 终审（18/18 全过），未重生成 VMF、未重编译 BSP、未重拍（其几何/光照/实拍沿用 R626/R624 正式验收）；新 NAV 存 `_r627_work\nav`，尚未并入六套发布 VPK，R628 打包时需用 R627 NAV 替换并复核包内条目。
- **活动图片/清理**：本轮图片全部落 `_r627_work\shots` 与 `preview`；旧 c3 与旧对齐头归档 `_r627_work\archive_c3_pre_gantry_move`、`nav_prev_align`（未永久删除）；游戏 maps 残留由各实拍/生成脚本自动归档；收尾需确认无 left4dead2/vbsp/vvis/vrad 进程。
- **下一步**：R627 收尾提交后按队列进入 **R628 P2**：① 六套 VPK 重打（采用 R627 18 图 NAV，消除 metro/city 冲突条目各 2 与 city missing_texture_refs 3 或写入安装依赖）；② C# 桌面控制台 GUI 端到端实测；③ R613 电梯/闸门功能回归与一章 3 图战役实测；④ 旧 `make_nav_polys.py` 入库评估；⑤ 复扫隐私后按用户授权时机 push。maze c1/c2 材质集中度可另立专项。

---

*报告数字来源：本文件各表逐项见 `_r627_work\logs\final_gate_<map>.json`、`preflight_gate_<map>.json`、`nav_final2_<map>.json`、`audit_final_<city|island>*.json`、`qprobe2\<map>.json`、`vis2_<map>.json`、`compile_*_summary.txt`、`shots\<type>\<map>\<key>\run_wide.json` 与 `reports\r627_r601_closeout_refine_stats.json`。*