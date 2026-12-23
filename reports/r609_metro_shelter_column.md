# R609 metro c3 终点安全屋 H3_03 八边形圆柱清理

- 日期：2026-12-23
- 范围：`tool/lib/metro.mjs`（metro 站厅柱列通用逻辑），`metro_c1 / metro_c2 / metro_c3` 三图验证（仅 c3 几何变化）
- 基线：R608（commit `95ac5d4`，报告 `reports/r608_metro_lighting.md`）
- 结论：c3 终点安全屋 `H3_03` 内的既有站厅八边形圆柱已剔除，安全屋六向恢复白瓷砖净墙；c1/c2 VMF 与 R608 逐字节一致（零重编、沿用 R608 全链证据）；c3 重生成 → 离线审计 → 编译 → 独立 NAV → 66 机位实拍 → 24 项门禁 → 探针/评分全链通过；gate **100/100**（22 PASS + 1 历史 `visual.family_ok` NOT_MET + 1 INFO），探针 14 项全 PASS，NAV 主连通 **98.66%**（较 R608 98.24% +0.42pp），暗片 0、无回归。

## 一、问题与根因

- 既有缺陷：R606/R607/R608 实拍 `H3_03`（终点安全屋）时，六向画面左右/后向边缘可见白瓷砖八边形圆柱弧形边沿。
- 根因：`tool/lib/metro.mjs` 站厅柱列对每个站厅生成 6 根八边形柱（`doc.prism(_octPts(hx + cxOff, hy + cyOff, 30), zF + _PH, _colTop, mWall)`，`cxOff ∈ {-460, 0, 460}`，`cyOff = ±(HD−170)`，半径 30u，八边形 AABB 半宽 `30·cos22.5°≈27.72u`）；而 `tool/coord2map.mjs` 的 `carveRoomInterior` 只切六面轴对齐盒体，`parseBox` 对十面 prism 返回 null 不处理，因此落在安全屋范围内的柱被原样保留。
- 定位证据（`D:\L4D2_Work\_r609_scripts\diag_cols_c3.py` / `diag_all_maps.py`，VMF 解析）：R608 三图各 24 根 prism；c1/c2 与安全屋外框交集为空（最近柱距外框 13.9u / 23.8u）；c3 有 1 根 `x 4318.7..4374.2, y 4744.0..4799.4, z -724..-468`、材质 `coord2map/metro_wall_tile_b`，同时命中终点安全屋外框 ±200 与内净空 ±182，对应末站（`hx=hy=4346.4567`，scale 1.08 → HW 850.39 / HD 595.28）柱心 `(hx, hy+HD−170)=(4346.46, 4771.74)`；安全屋 `H3_03` 中心 `(4489.02, 4632.95)`。

## 二、代码改动（`tool/lib/metro.mjs`，均带 R609 中文注释）

1. 站厅柱列循环前新增柱外接 AABB 半径 `_colR = 30 * Math.cos(Math.PI / 8)` 与命中判定 `_colHitShelter(cx, cy)`：按 `_shelterRects` 外框 ±200 相交判断。
2. 柱列循环内命中安全屋即 `stats.metroColumnSkippedForShelter++` 并 `continue` 跳过整根柱；未命中路径与桩高/材质/坐标均不变。
3. 改动 11 行新增、0 行删除，未改任何门禁阈值、材质或实体逻辑；c1/c2 最近柱不命中，几何逐字节不变。

## 三、验证策略与零回归证据

- 生成参数与 R608 相同：`--center '22.817,108.3665' --radius 120 --no-osm --no-compile --no-terrain --metro --name metro_cN --seed 2011/2012/2013 --metro-variant 0/1/2 --metro-station-scale 1.00/1.04/1.08 --out-dir gen`。
- c1/c2 零变化（`D:\L4D2_Work\_r609_metro_c3\vmf_diff_r608_r609.json`）：重新生成到 `D:\L4D2_Work\_r609_c1c2_verify\metro_c1|c2\`，VMF MD5 与 R608 逐字节一致——c1 `e3ab4c91ba42fb85d5ed5e91b2acb162`（4,842,290 B）、c2 `746c8f886847357b9145966986047544`（4,947,746 B）；故沿用 R608 的 BSP/NAV/66 机位实拍/门禁/评分证据（`D:\L4D2_Work\_r608_metro_c1|c2\`），本轮零重编。
- c3 VMF MD5：R608 `d71079644127b91b5df731af35d84ebb`（4,928,953 B）→ R609 `b8cf3b868e9e19335457ec2e705edd7e`（4,926,082 B）；world solids 2678→2677、十面 prism 24→23；唯一差异 `removed_prisms=[[4318.7,4374.2,4744.0,4799.4,-724.0,-468.0]]`、`added=[]`；`shelter_column_hits` 1→0；去掉所有 `"id"` 行后 entities 段完全一致（273,820 B）。

## 四、c3 全链结果（R608 → R609）

数字来源：`D:\L4D2_Work\_r609_metro_c3\{vmf_diff_r608_r609.json,shelter_audit_r609.json,gen\metro_c3.build.json,nav_stats.json,gate_r609.json,score_r609_c3.json,metro_r609_probe.json/.md}`、`gen\patched\metro_c3.nav` 实点大小、`logs\`。

| 项 | R608 | R609 |
|---|---|---|
| VMF | 4,928,953 B（`d710…`） | 4,926,082 B（`b8cf…`） |
| world solids / 十面 prism | 2678 / 24 | 2677 / 23 |
| 安全屋命中柱 | 1 | 0 |
| vbsp / vvis / vrad | 2 / 96 / 50 s | 2 / 94 / 50 s（vrad `parallelLines=0`、`degenerateFaces=2`） |
| BSP | 25,789,208 B | 25,714,436 B |
| 独立 NAV | 1,198,355 B | 1,196,624 B |
| NAV 主连通 | 98.24%（1875 / 14 / 33） | **98.66%**（1867 / 14 / 25） |
| 材质 主导 / 前三 / 种类 | 21.41% / 48.67% / 43 | 21.41% / 48.67% / 43 |
| solids / faces / portals | 2783 / 16730 / 20792 | 2782 / 16720 / 20736 |
| 刷面零亮 / 均亮 / 面数 | 8.0% / 156.7 / 13270 | 8.0% / 156.7 / 13270 |
| gate 分项 | 100/100（22 PASS+1 历史 NOT_MET+1 INFO） | **100/100**（同口径） |
| 组均亮度 / 最曝 / 最暗 / 暗片 | 115.65 / 11.46% / 52.26 / 0 | 115.73 / 11.46% / 51.95 / 0 |
| 诊断口径（任一通道≥250，不入判据） | 21.40%（H3_01_r） | 21.39%（H3_01_r） |

- c3 编译（`_r609_scripts\build.ps1` → `tool\build.ps1`）：`BUILD_EXIT=0`，vbsp `clusters=6660 portals=20736`，vvis `-fast` `avgVisible=1442 totalVisible=9,608,100 visDataBytes=6,697,958`，vrad `-both`；三日志无 Error/FATAL/leaked/parallel。
- c3 独立 NAV（几何已变，不复用）：`tool\r511_make_navharness.ps1 -VbspRetries 6`（vbsp 第 6 次成功 2.1s、vvis 95.7s、vrad 86.1s，harness BSP 25,712,104 B）→ `tool\r511_navharness_run.ps1 -KeepLoose -WaitSeconds 280`：`NAV_READY=True elapsed_s=28.2`、`NAV_BYTES=1196624 magic=4277009102`、`POST_BSP_BYTES=27205520 dict_in_bsp=True POST_NAV_BSP_SIZE=25712104`、`NAVHARNESS_OK=True`、`ADDONS_RESTORED=9`；引擎总 log `D:\L4D2_Work\_r511\navharness_metro_c3_20261223-095809.log`；松散 `metro_c3.nav/_nav.txt` 与 harness BSP 已 Move-Item 归档到 `_r609_metro_c3\gen\navgen\game_loose_*`，Steam maps 无残留。
- c3 NAV 补丁：`nav_patch.ps1` → `NAV_PATCH_OK=1 old=25712104 new=25714436 bytes=1196624`；`nav_gate.json` 旧 `r494` `comps>8` 口径仍显示 FAIL（14>8，历史口径，阈值未改），硬指标主连通 98.66% ≥95% PASS。
- c3 离线安全屋审计（`tool/r606_metro_shelter_audit.py` → `shelter_audit_r609.json`）：安全屋内违规 prop 0、吊牌补光 0、站名灯箱笔刷 0（solid 总 11）、遗留 `luggage_pile1` 0；列车 5、室内长椅 11、站厅杂件/行李 35、垃圾桶 12、家具仅 `garbage_can002.mdl` 12；四个 `pass_*` 全 true（与 R608 同）。
- c3 门禁（`_r609_scripts\gate.ps1` → `gate_r609.json`，`GATE_EXIT=0`）：**QUALITY_SCORE=100/100**（nav 25 / mat 20 / expo 15 / door 15 / vrad 10 / roof 15），counts `total=24 pass=22 not_met=1 unknown=0 mismatch=0 info=1`；corridor repeat 1.03%/0.07%、roof.flat 0.00%、door 56.0u（3 门）、fog 0.579、vrad parallel 0、brush_luma 零 8.0%/均 156.7/13,270 面、dupPlanes 0/solids 2782、maxCoord 5,509u/faces 16,720、numportals 20,736、overexposed 最差 11.46%（`HUB_B2_b`）/66 张/整组 mean 115.73、暗片 0/最暗 51.95（`HUB_B3A_r`）、determinism `match=3`；唯一 NOT_MET 为历史 `visual.family_ok>=5`（3 类 glass/metal/structure）。
- c3 探针/评分：`metro_r609_probe.json/.md` 14 项自动化检查全 PASS（M02/M05/M06/M07/M08/M09/M10/M12/M14/M16/M17/M20/M21/M22）；`score_r609_c3.json` 66 帧 mean 115.73、worst_over 11.46%、worst_over_max 21.39%（诊断）、worst_dark 51.95、dark_count 0。

## 五、实拍与目检

- c3 实拍（`_r609_scripts\shoot.ps1` → `tool\r526_shoot36.ps1 -UseMarker`，66 机位计划复制自 R608 `plan_station60.json`，`H3_03` origin `(4489.02, 4632.95, -684)`）：`完成 66 张，判废 0 张`、`RESTORED final metro_c3 bsp match=True`、`ALL_r609m_c3_SHOOT_DONE`；输出 `shots\key60\` 66 PNG、`preview\key60\` 6 拼板（s1/s3/s5/s7/s9/s11）。
- 6 张拼板已全部 Read 目检：
  - `s11_H3_03.jpg`：六向均为白瓷砖净墙，R608 图中左/中/右边缘的弧形圆柱边沿已完全消失；后向左右两角干净（右侧金色踢脚线与黑色小修补块 R608 即有）。
  - `s1_H1_01_H2_01.jpg`：H1_01 站厅柱/橙色售票机/蓝牌/列车正常；H2_01 安全门/卷帘门/站厅正常。
  - `s3_H2_02_H2_03.jpg`：H2_02 起点安全屋白瓷砖墙与幸存者模型（R607/R608 既有拍摄现象，非本轮引入）；H2_03 站厅柱/闸机/纸箱/蓝色导向牌正常。
  - `s5_HUB_B1_HUB_B2.jpg`：B1/B2 枢纽线路图/黄色腰线/座椅/楼梯/吊顶正常，无死白。
  - `s7_HUB_B3A_HUB_B3B.jpg`：B3A 折返梯/站厅柱/废车厢/屏蔽门，B3B 站台/列车/蓝椅/「科技园区 / TECH PARK」蓝牌与盲道均正常，无新增遮挡。
  - `s9_H3_01_H3_02.jpg`：H3_01 站厅柱/列车/蓝牌正常；H3_02 旁侧砖墙、楼梯与站厅陈设正常，无黑屏/白线框。
- 游戏 maps 目录 `sgmb_metro_c3.bsp/.nav` 拍摄后已由脚本恢复为最终 BSP（25,714,436 B）/NAV（1,196,624 B），无 `metro_c3.*` 松散残留。

## 六、图片与进程

- 旧 R608 c3 图片 72 张（`shots\key60` 66 + `preview\key60` 6，连同目录内 2 个总览小图共 74 文件）用 `Move-Item` 归档到 `D:\L4D2_Work\_archive_pre_r609\r608_metro_c3\`（未删除，待用户统一清理）。
- 活动证据目录图片实点：city c1/c2/c3 104+75+75 + `_r605_ac_diag` 17 + `_r605_walnut_diag` 3 + 当前有效 metro c1/c2（`_r608_metro_c1/c2`）72+72 + `_r609_metro_c3` 72 = **490 < 500**。
- 本轮无 vbsp/vvis/vrad/left4dead2 进程残留。

## 七、剩余队列（Q5 保持 IN_PROGRESS）

- c3 `H3_03` 圆柱边沿已清理；Q5 余：M26 第二废车厢/第二组真锁钥（R603 评估裁定不硬塞，如需实施须重评估）、`env_cubemap`/`buildcubemaps` 独立 spike、最终 VPK/战役重打、Q6 216 全量实拍（第 1–3 张 city 每图 216 张）；GitHub 推送/隐私清洗未到时机（自 R564 起仅本地提交）。