# R607：metro 三图站名灯箱穿入安全屋清理 / `luggage_pile1` 巨堆全面替换与阴影修复 / 独立 NAV 重生成 / 66 机位复拍验收

- 日期：2026-12-23
- 范围：`metro_c1`（seed 2011 / variant 0 / scale 1.00）、`metro_c2`（seed 2012 / variant 1 / scale 1.04）、`metro_c3`（seed 2013 / variant 2 / scale 1.08）
- 性质：Q5 批次 4（R606 遗留观感问题的单独立项收口），本地提交，不 push GitHub
- 证据根：`D:\L4D2_Work\_r607_metro_c1`、`_r607_metro_c2`、`_r607_metro_c3`；脚本模板 `D:\L4D2_Work\_r607_scripts\`
- 旧图归档：`D:\L4D2_Work\_archive_pre_r607\`（222 张，全部 `Move-Item` 归档，未删除，待用户统一清理）

## 1. 背景与问题

R606 安全屋瓷砖化与净空收口后，66 机位逐站实拍暴露两处不影响通行但影响观感的遗留：

1. **终点安全屋顶部蓝条残片**：旧版 `H3_03` 实拍中 c1 左/前向、c3 前/后向安全屋吊顶下沿可见蓝色站名牌残片，c2 干净。真因不是材质或灯光，而是非枢纽站北墙站名灯箱（`_nm`：蓝底白字 `coord2map/metro_sign_station_*` 760×16×120u，x=hx±380，y=hy+(HD-222)，z=zF+140..260，带两根吊杆与 1 盏补光灯）正好擦入终点安全屋的室内净空。
   - `coord2map.mjs` 的 `carveRoomInterior` 把安全屋 ±182u 内净空切为 C 空气盒，穿入其中的笔刷被切掉主体，但安全屋吊顶下沿仍露出板顶 2u 残边。
   - R606 三图旧 VMF 实测相交笔刷碎片：c1 2 块（被切割成左右两段，y 4667.64..4683.64，室内 y1=4668.06 → 擦入 0.42u 就留下整条蓝边）、c3 3 块（y 4711.73..4727.73 完全在内）、c2 0 块（北墙 y≥4689.7，c2 室内 y1=4680.17，与房间净空错开 9.5u 不重叠）。
2. **官方 `luggage_pile1.mdl` 行李巨堆观感差**：从游戏 `pak01_dir.vpk` 直读 MDL 头包围盒（诊断脚本 `D:\L4D2_Work\_r607_metro_luggage\mdl_bounds.py`）：
   - `luggage_pile1.mdl`：hull_min(-79,-90.2,-2.5) / hull_max(108.9,67.9,117.3)，尺寸 **187.9×158.0×119.8u**，十几件行李斜靠堆成一坨；候车区放在长椅后侧 3m 外像“悬空垃圾山”（证据：归档 `_archive_pre_r607\r606_c2\preview\key60\s9_H3_01_H3_02.jpg`）。
   - 单件官方模型尺寸：`luggage1` 21.8×23.7×41.2（立式，hull_min.z=0）、`luggage2` 13.5×37.1×27.1（z_min=-2）、`luggage3` 13.3×39.8×29.4（z_min=-3）、`luggage4` 14.8×34.4×22.1（z_min=-1）、`cardboard_box01` 28.9×27.1×23.1（z_min=-2）、`cardboard_box04` 39.4×45.2×27.2（z_min=-14.1）。
   - 旧代码在候选区 `metro_wait_luggage`、站厅随机杂物 `station_junk`、枢纽废车厢、B1 侧巷四处调用 `luggage_pile1`，且全部 `disableshadows=1` 无落影；B1 侧巷进深仅 120u，158u 深的巨堆必然穿墙。

## 2. 本轮修改（全部带中文注释）

### 2.1 `tool/lib/metro.mjs`

- `_shelterRects` 每项在保留原外框 ±200 字段（列车/长椅净空用）的同时，新增内净空字段 `ix0/iy0/ix1/iy1 = 中心 ±182`（= 200 − 墙厚16 − 2，与 `coord2map.mjs carveRoomInterior` 一致）。
- 站名灯箱 `_nm`：每侧先用 `_nameBoardHitShelter` 判断该侧牌面 AABB（hx±380 × wy±8）是否与任一安全屋 ±182 内净空 +2u 容差相交；命中则 `stats.metroNameBoardSkippedForShelter++` 并 `continue`，整组跳过牌面、两根吊杆与 1 盏补光灯；`stats.metroNameBoards` 由硬编码 2 改为实际放置计数 `_nameBoards`。预期 c1/c3 终点北牌各跳过 1 块、c2 不跳过。
- 候车区 `metro_wait_luggage`：由 5 件（pile+2 行李+2 纸箱）改为 **7 件单件散放**（`luggage1`×2 + `luggage2` + `luggage3` + `luggage4` + `cardboard_box01` + `cardboard_box04`），按各模型 `hull_min.z` 校底（z 偏移 0/0/2/3/1/2/13），`disableshadows="0"` 开落影；位置从单一堆心散开至 ±92u、仍 `prop_dynamic solid=0` 不挡 NAV。
- 站厅随机杂物 `station_junk`：`_junk` 池移除 `luggage_pile1`，补入 `luggage4` 维持 8 种候选（luggage1/2/3/4 + cone + pallet + plasticcrate + highway_barrel）；`disableshadows` 改 `"0"`。
- 枢纽废车厢 `carProps`：`luggage_pile1` → `luggage4`（wx0+54, wy1-66, yaw90），`disableshadows` 改 `"0"`。
- B1 侧巷 `alley`：`luggage_pile1` → `luggage1`（rx0+330, ry0+46, yaw120）+ `luggage4`（rx0+296, ry0+70, yaw55），`disableshadows` 改 `"0"`；全文件已无实际 `luggage_pile1` 调用（仅注释保留背景）。

### 2.2 `tool/r606_metro_shelter_audit.py`（扩展，文件名不变）

- 新增 `parse_brush_solids()`：花括号配对解析 VMF world solid，从六个 side plane 点取 AABB 并收集 `material`。
- 审计 `coord2map/metro_sign_station_*` 材质笔刷是否与安全屋 ±182 内净空 ±2u 相交，输出 `inside_nameboard_brushes_count` 与 `nameboard_brushes_total`、`pass_nameboard_zero`。
- 新增 `legacy_luggage_pile_models` 与 `pass_no_luggage_pile`，按实体 `model` 统计旧巨堆残留数。
- 保留 R606 原有安全屋内违禁 prop、吊牌补光灯、全图家具分类统计。

## 3. 三图全链结果

生成参数：`--center '22.817,108.3665' --radius 120 --no-osm --no-compile --no-terrain --metro --name metro_cN --seed 20xx --metro-variant X --metro-station-scale X --out-dir gen`。

| 项目 | metro_c1 | metro_c2 | metro_c3 |
|---|---:|---:|---:|
| VMF 字节 | 4,842,293 | 4,947,746 | 4,928,953 |
| BSP 字节 | 25,749,636 | 25,955,920 | 25,793,884 |
| solids / faces（门禁） | 2736 / 16448 | 2794 / 16796 | 2783 / 16730 |
| vbsp / vvis / vrad 秒 | 2 / 97 / 50 | 2 / 98 / 50 | 2 / 96 / 50 |
| portals / 余量 | 20638 / 12130 | 20831 / 11937 | 20792 / 11976 |
| NAV 主连通（areas/comps/outside） | 98.61% (1872/11/26) | 98.62% (1962/12/27) | 98.24% (1875/14/33) |
| patched NAV 字节 | 985,784 | 1,142,355 | 1,198,355 |
| gate 分数 / 计数 | 100/100（22 PASS + 1 NOT_MET + 1 INFO） | 100/100（同） | 100/100（同） |
| 材质 dominant / top3 / distinct | 21.90% / 49.05% / 43 | 21.64% / 48.76% / 43 | 21.41% / 48.67% / 43 |
| 刷面均亮 / 零亮度占比 | 154.7 / 7.3% | 150.3 / 7.4% | 154.7 / 7.9% |
| 门净宽 / 门数 | 56.0u / 3 | 56.0u / 3 | 56.0u / 3 |
| 实拍评分整组 mean | 116.48 | 117.45 | 117.46 |
| 实拍最曝（三通道≥250，门禁口径） | 12.96% | 5.78% | 14.61% |
| 实拍最暗 / 暗片数 | 54.56 / 0 | 63.45 / 0 | 51.94 / 0 |
| 实拍张数 / gate 判废 | 66 / 0 | 66 / 0 | 66 / 0 |

说明：

- 三图 gate 唯一 NOT_MET 仍为历史 `visual.family_ok>=5`（metro 家族 3 类 glass/metal/structure，与 Q2/Q4/Q5/R606 基线一致，非本轮回归），1 INFO 为 `visual.facade_coverage` 信息项；0 UNKNOWN / 0 MISMATCH。`light.vrad_parallel_warns=0`、`roof.flat_ratio=0%`、`geometry.door_clear=56.0u/3门`、`gen.brush_planes_unique dup=0` 全部 PASS。
- **NAV 本轮三图均独立重新生成**（不再复用 Q5b/R606 `gen.nav`）：c1/c3 删除了站名灯箱 world brush、c2 实体与灯光微调，统一走 `tool\r511_make_navharness.ps1 -VbspRetries 6`（vbsp 第 6 次成功）→ 编译夹具 → `tool\r511_navharness_run.ps1 -WaitSeconds 280` 引擎 `nav_generate`（`NAV_READY=True` 用时 c1 28.2s / c2 22.1s / c3 28.1s，`dict_in_bsp=True`）→ 归档生成 NAV → `r512_nav_patch_bspsize.mjs` 补丁 BSP 大小 → `r494_nav_gate.py` / `make_nav_polys.py`。三图日志均 `NAVHARNESS_OK=True`。
- 与 R606 基线相比：主连通 98.52%→**98.61%**（c1）、98.72%→**98.62%**（c2）、98.25%→**98.24%**（c3），均 ≥95% 硬指标；`r494` 旧严口径 `comps>8` 仍报 FAIL（11/12/14），阈值未改，与 Q4/Q5/R606 历史口径一致。
- metro 探针三图均 `checks_fail=0`（`metro_r607_probe.json/.md`）。
- 证据：各图 `gate_r607.json`、`gate_r607.results.json`、`score_r607_cN.json`、`metro_r607_probe.json/.md`、`nav_gate.json`、`nav_stats.json`、`gen/metro_cN.build.json`、`logs/build.log`、`logs/navharness_make.log`、`logs/navharness_run.log`、`logs/shoot_key60.log`。

## 4. 站名灯箱 / 行李巨堆离线审计前后对照

来源：各图 `shelter_audit_r606old.json`（旧 R606 产物）与 `shelter_audit_new.json`（R607 产物）；`luggage_model_counts.json`（VMF 文本计数）。脚本：`tool/r606_metro_shelter_audit.py`。

| 指标 | c1 旧 → 新 | c2 旧 → 新 | c3 旧 → 新 |
|---|---:|---:|---:|
| 安全屋内站名灯箱笔刷（切后碎片） | 2 → **0** | 0 → **0** | 3 → **0** |
| 站名灯箱笔刷总数（按 solid 计） | 13 → **11** | 12 → 12 | 14 → **11** |
| 遗留 `luggage_pile1.mdl` 实体 | 6 → **0** | 9 → **0** | 7 → **0** |
| 安全屋内违禁 prop | 0 → 0 | 0 → 0 | 0 → 0 |
| 安全屋内吊牌底部补光灯 | 0 → 0 | 0 → 0 | 0 → 0 |
| 列车（目标名） | 4 → 4 | 4 → 4 | 5 → 5 |
| 室内长椅 | 12 → 12 | 12 → 12 | 11 → 11 |
| 站厅杂件/行李（目标名计数） | 24 → **30** | 25 → **31** | 29 → **35** |
| 垃圾桶 | 16 → 16 | 12 → 12 | 12 → 12 |
| 仅地表街具 | 0 → 0 | 0 → 0 | 0 → 0 |

- 站名灯箱 total 减少原因：c1 原北牌穿入室内被 carve 切成 2 块 + 2 根吊杆，跳过整组后 solids 共 −4（2740→2736）；c3 切成 3 块 + 2 根吊杆，共 −5（2788→2783）；c2 无相交、未跳过（2794→2794）。安全屋内站名灯箱笔刷全部归零：`pass_nameboard_zero=true`。
- 站厅杂件/行李计数增加 +6 来自候车区每组由 5 件改 7 件 × 3 个非枢纽站；旧巨堆替换为单件行李后 `legacy_luggage_pile_models=0`、`pass_no_luggage_pile=true`。
- `luggage_model_counts.json` 辅助证据：VMF 中 `luggage_pile1` 出现 6/9/7 → **0/0/0**；`luggage4.mdl` 0/0/0 → 6/7/6；`luggage1.mdl` 6/4/6 → 9/12/10；纸箱/塑料箱/锥桶数量不变。
- 家具模型统计仍仅 `garbage_can002.mdl`（c1 16、c2 12、c3 12），无新增地表街具回归。

## 5. 实拍目检（66 张/图，11 点×6 向）

- 机位计划沿用各图 `plan_station60.json`（与 R606 同点位同朝向，便于前后对照）；脚本 `_r607_scripts\shoot.ps1` → `mk_chain36.py --markers` → `r512_nav_patch_bspsize.mjs` → `r526_shoot36.ps1 -UseMarker -ExpectShots 66` → `r575_contact_sheet.py --per-sheet 2`（6 张拼板）→ finally 还原正式 BSP/NAV 并 MD5 校验。
- 三图收尾日志均 `RESTORED final metro_cX bsp match=True`；c1/c2 完成 66 张判废 0；c3 完成 66 张判废 1（`H3_01_r` 任一通道≥250 诊断口径 27.33%，见第 7 节说明）。
- **逐张 Read 目检 18 张拼板**（每图 `preview\key60\s1..s11` 6 张全部 Read）：
  - **c1**：`H3_03` 前/左/后/右/上/下六向均为净白瓷砖墙 + 水泥地 + 墙脚，R606 可见的整段“火车站 RAILWAY STATION”蓝牌残片已消失；`H1_01/H2_03/HUB_B1/B2/B3A/B3B/H3_01/H3_02` 站厅照常可读，H3_01 前向仅见单只纸箱 + 橙色锥桶，无巨堆；`H2_02` 安全屋内幸存者/白瓷砖正常。
  - **c2**：`H3_03` 六向净白瓷砖保持一致；`H3_01` 前向原 188×158×120u 行李巨堆不再出现，仅见单只纸箱置于月台面、带接触阴影（对照归档 `_archive_pre_r607\r606_c2\preview\key60\s9_H3_01_H3_02.jpg` 的巨堆山）；`H2_03` 前向单只纸箱落地自然。
  - **c3**：`H3_03` 前/后/左/右/上/下六向蓝条残片已消失，白瓷砖墙完整；与 R606 归档拼板对照，画面左右边缘原就有的站厅圆柱边沿仍在（属 R606 已有布局，本轮未扩大改动面）；`H3_01_r` 拼板中“排队候车 先下后上”蓝牌与白瓷砖可读、无大片死白，与前版一致。
- c1/c2/c3 三图 `H2_02` 安全屋内曝光继续稳定：六向均值约 106~140、过曝 0~1%（`logs\shoot_key60.log`）。

## 6. 主代理裁定（技术决策，不逐项请示）

1. **站名灯箱采用“内净空 ±182 +2u 容差命中即整组跳过”**：只跳过擦入安全屋室内净空的那一侧，另一侧保留；不改 `carveRoomInterior` 与安全屋尺寸，不提高其它站名牌密度。c1/c3 各跳过 1 侧、c2 保持双侧。
2. **`luggage_pile1` 全量移除**：以官方单件 `luggage1/2/3/4` + 纸箱自然散放替代，候车区 7 件、随机杂物池 8 种保持不变；全部相关动态道具 `disableshadows` 置 0 开落影，不新增自制模型、不改碰撞（仍 prop_dynamic solid=0 或原物理设置）。
3. **R607 三图全部独立重生成 NAV 并重新编译/实拍/门禁**，不因“只是删灯箱/换小道具”而沿用旧 NAV 或旧实拍；保证证据链与当前 VMF/BSP 一一对应。
4. **不改门禁阈值、不改灯光曲线**：c3 `H3_01_r` 诊断口径仍提示偏高，属 R606 既有南墙高光；门禁正式口径（三通道同时≥250）worst 为 14.61% PASS，且拼板目检文字可读，登记为后续 metro 灯光专项再做局部降功率，不在本轮临时改灯作废本轮三图全链证据。

## 7. 验证局限与遗留（如实披露）

- **c3 `H3_01_r` 诊断口径提示**：`logs\shoot_key60.log` 以“任一通道≥250”诊断阈值记 `OVEREXPOSED`、判废 1 张（27.33%，R606 为 26.54%）；门禁与 `shot_score.py` 正式口径为“三通道同时≥250”，该帧不计入正式 worst；c3 正式 worst=14.61%（`HUB_B2_b`），`shot.overexposed<=0.25 PASS`。已 Read 拼板 `s9_H3_01_H3_02.jpg` 确认蓝牌文字与瓷砖缝可读、无纯白死区；为保持判据一致不改阈值，仍登记 metro 灯光专项。
- **c3 `H3_03` 画面边缘圆柱**：删除蓝条后，拼板左右边缘可见站厅白瓷砖圆柱边沿，与 R606 归档 `s11_H3_03.jpg` 中的位置一致（R606 因蓝条更显眼未单列）；不影响安全屋内部通行与曝光，未在本轮扩面移动圆柱。
- **NAV 历史严口径基线**：`r494_nav_gate.py` `comps>8` 三图仍 FAIL（11/12/14），阈值未改；硬指标主连通率 98.61/98.62/98.24% 均 ≥95%。
- **Q6 216 全量实拍未做**；本轮三图 66 张为与 R606 同点位快检，不冒充 216 全量。
- 编译/游戏脚本沿用既有 `navharness` 夹具流程（夹具 BSP 不进发布包；游戏 maps 临时松散文件用 `Move-Item` 归档到各图 `gen\navgen\game_loose_*`，正式 `sgmb_metro_cN.bsp/.nav` 已按 MD5 校验还原）；未调用回收站删除/永久删除工具。
- 其余长期未完成：M26 第二废车厢/第二组真锁钥（既定不硬塞）、`env_cubemap`/`buildcubemaps` 独立 spike、最终 VPK/战役重打、最终交付汇总与 GitHub 公开前隐私清洗。

## 8. 图片与文件整理

- 为腾出 500 张活动图片额度，R606 三图原有图片证据 222 张（`shots\key60` 各 66 + `preview\key60` 各 6 + c1 `diag` 6 + c3 `diag_H3_01_r.jpg` 1 等）用 `Move-Item` 整目录移至 `D:\L4D2_Work\_archive_pre_r607\r606_cN\`，未删除。
- 活动目录图片实点：city c1/c2/c3 104+75+75 + `_r605_ac_diag` 17 + `_r605_walnut_diag` 3 + `_r607_metro_c1` 72 + `_r607_metro_c2` 72 + `_r607_metro_c3` 72 = **490 < 500**；`_archive_pre_r607` 现存 222 张待用户清理。
- 三图收尾无 `left4dead2/vbsp/vvis/vrad` 进程残留；Steam `left4dead2\maps` 无 `metro_cN` 松散夹具残留。

## 9. 复现/证据索引

- 通用脚本：`D:\L4D2_Work\_r607_scripts\{gen_audit,build,nav_make,nav_patch,shoot,gate}.ps1`（参数化 map/seed/variant/scale）
- c1：`D:\L4D2_Work\_r607_metro_c1\`（`gen\metro_c1.{vmf,bsp,gen.stats.json,build.json}`、`gen\patched\metro_c1.nav`、`navharness\metro_c1.bsp`、`gate_r607.json`、`score_r607_c1.json`、`metro_r607_probe.json/.md`、`shelter_audit_r606old.json|new.json`、`luggage_model_counts.json`、`nav_stats.json`、`logs\`、`shots\key60\` 66 PNG、`preview\key60\` 6 JPG）
- c2：`D:\L4D2_Work\_r607_metro_c2\` 同名产物
- c3：`D:\L4D2_Work\_r607_metro_c3\` 同名产物
- 旧版对照（R606）：`D:\L4D2_Work\_r606_metro_cN\gen\metro_cN.{vmf,gen.stats.json}`、`D:\L4D2_Work\_archive_pre_r607\r606_cN\preview\key60\`
- 巨堆尺寸诊断：`D:\L4D2_Work\_r607_metro_luggage\mdl_bounds.py`
- NAV 夹具引擎日志：`D:\L4D2_Work\_r511\navharness_metro_c1_20261223-071106.log`、`..._metro_c2_20261223-073431.log`、`..._metro_c3_20261223-075750.log`