# R622 桥类两岸背景块收窄（T 形岸台 + 窄河床）与三关全链验收

- 日期：2026-12-25
- 范围：`tool/make_bridge_alone.py`（T 形岸台/窄河床/封壳收紧/NAV 收边/断口警戒条材质修复）、`tool/build_type_campaign.ps1`（审计输出捕获字段修复）；`bridge_c1 / bridge_c2 / bridge_c3` 三关全链验证
- 基线：R621（本地 commit `8d64f5a`，未 push）
- 结论：三关由旧版整张巨型方形台板改为 **两端 T 形岸台（全宽 1684u）+ 中段窄河床（宽 1460u）**；可见包围盒面积由 **33,266,688 / 34,972,672 / 34,972,672 u²** 压到 **16,166,400 / 17,028,608 / 17,028,608 u²**，压缩 **51.40% / 51.31% / 51.31%**；有效地形对可见包围盒填充率 **89.54% / 89.06% / 90.23%**（均 ≥85%）；桥轴结构占可见包围盒比由 **15.35% / 14.11% / 15.07%** 提到 **31.60% / 28.99% / 27.52%**（**2.06× / 2.05× / 1.83×**）。三关独立 NAV 均通过（主连通 **100% / 98.53% / 100%**，areas **121 / 476 / 167**），各 **66/66** 实拍 ok、判废 0，18 张拼板全部 Read 目检，三关洋红缺材质像素 **0**，统一门禁均 **80/100**；本地提交（不 push）。数字来源见第 3、4 节。

## 一、目标与真因

- 用户 2026-12-23 要求全量地图去掉无用的方形外轮廓；桥类顺位 R622，目标是收窄两岸背景块、让可见地块都服务桥景，并实测桥轴结构占包围盒比例。
- 旧版 `make_bridge_alone.py` 用一整张宽 3332u 的方形混凝土台板与方形天空密封盒铺底，远景是一座空无一物的巨型方形机坪，桥体只占包围盒的 14%~15%。本轮把两岸地形改成贴合桥景的「T 形峡谷歌」：中段沿桥轴只留等宽窄河床，两端桥头外扩为 T 形岸台，天空壳同步收紧到 T 形外缘 16u，不再贡献任何可见背景地块。
- **c3 断口洋红的真因与纠偏**：首轮实拍在 c3 GAP_W / GAP_E / MID 断口看到洋红/黑棋盘格。先误判为断口塌落斜板材质异常，把斜板改成 `concrete_floor_04` 后重拍，复查像素扫描仍有 **505,439** 个洋红像素；逐一核对官方 VPK、`addons` 与游戏 loose 后确认 `maze_ascent/hazard_stripe` **根本不存在**，只有仓库与游戏 loose 的 `coord2map/hazard_stripe.vmt/.vtf`，洋红实际来自断口两条**警戒条**整块缺材质。最终修复：`HAZARD_MAT` 改为 `coord2map/hazard_stripe`（cruise 已在用的自绘材质），断口两块塌落斜板恢复原 `PARAPET_MAT`，删除错误 `LAND_MAT` 改动，并在代码中以中文注释记录真因。因 `HAZARD_MAT` 为三关共享，三关统一重新生成、编译、独立 NAV、探针、门禁与 66 实拍。最终三关按 `R>170,B>170,G<90` 扫描 198 张图均 **0 文件 0 像素**；`logs\c3_hazardfixed_gap_e_b_crop.jpg` 放大目检确认断口为正常黄黑斜纹警戒条 + 深灰混凝土塌落斜板。最终 c3 结构占比为 **27.52% / 1.83×**，早期误判阶段流传的 26.98% / 1.79× 作废，不沿用。

## 二、代码改动（两文件均带中文注释）

### 1. `tool/make_bridge_alone.py`（252 行变更，+221 / -31）

- **轮廓常量**：新增 `BANK_MARGIN=576`（岸台在桥面两侧各外扩，全宽 1684u）、`CANYON_MARGIN=464`（中段河床宽 1460u）、`T_EXT=448`（两端 T 形岸台沿桥轴外伸 448u）、`WALL_T=16`（密封壳厚由 40/60 收紧到 16u）、`BASE_Z=GORGE-16`（密封底板顶面，河床/岸台实体从该面向上生长，保证落地不悬空）。
- **`shell(total)` 收紧**：删除旧 3332u 宽方形密封盒，天空壳四面墙与天顶紧贴 T 形外缘 `[-448, total+448] × [-576, DECK_W+576]`，底板仍为 nodraw 承托面，不再有可见大台板。
- **`bank_terrace / landscape` T 形地形**：起点岸台、终点岸台顶面全宽 1684u，中段窄河床 1460u、顶面 `GORGE=-640`；`landscape_stats` 同步按实际轮廓计算有效并集、可见/世界包围盒面积与填充率，供探针与统计复核。
- **NAV 收边**：新增 `sloped_slab_x`（沿 X 任意升降的实心斜板，八角顶点 + `_face` 外法线校正，修复旧 `slant_top` 下坡绕向翻成负体积导致 vbsp `bounds out of range` 的问题）与 `slant_top_y`（岸台外翼 54° 陡坡护坡）；岸台尾坡/端部陡坡大于可行走坡度，`nav_generate` 不再在露台外侧生成平行孤岛，同时俯视轮廓仍是完整 T 形。沙袋垛改为斜顶，断口塌落斜板用同套斜板修复。已验证无效的 `func_nav_blocker` 方案删除。
- **断口警戒条材质修复**：`HAZARD_MAT = "coord2map/hazard_stripe"`（替代不存在的 `maze_ascent/hazard_stripe`）；断口两块塌落斜板恢复 `PARAPET_MAT`，不存在的材质名从生成器彻底移除。

### 2. `tool/build_type_campaign.ps1`（7 行变更）

- 修正 `Invoke-Native` 捕获字段误写：`$extRes.Out / $entRes.Out` 改为 `$extRes.Lines / $entRes.Lines`。旧写法恒为空串，导致桥类 BSP 的 `EXTENT_CHECK consistent=True` 与实体模型审计结果读不到、构建器误报闸门未通过；修正后构建日志 `build_bridge_r622d.log / build_bridge_r622e.log` 已正常打印三关 `EXTENT_CHECK consistent=True` 与 `missing_model=0`，最终三关 BSP 又由 `logs\extent_r622_final.log` 复核一致。

## 三、轮廓与面积实测

数字来源：`D:\L4D2_Work\_r622_work\logs\probe_r622_baseline.json`、`logs\probe_r622_final.json`、`reports\r622_bridge_landscape_stats.json`（由 `make_stats_r622.py` 汇总三关 VMF/BSP/NAV/探针/门禁/实拍）。基线为同一探针在改动前 VMF 的实测值。

| 项 | bridge_c1 | bridge_c2 | bridge_c3 |
|---|---|---|---|
| 桥型 | beam | cable | beam |
| 总长（X 跨度） | 9,600 | 10,112 | 10,112 |
| 起点岸台 `x 范围 / len / 顶面 z` | -448~640 / 1,088 / -96 | -448~448 / 896 / -32 | -448~1,152 / 1,600 / -96 |
| 终点岸台 `x 范围 / len / 顶面 z` | 8,192~9,152 / 960 / -32 | 8,768~9,664 / 896 / -32 | 8,576~9,664 / 1,088 / -32 |
| 中段河床 `x 范围 / len` | 640~8,192 / 7,552 | 448~8,768 / 8,320 | 1,152~8,576 / 7,424 |
| 岸台全宽 / 河床宽 | 1,684 / 1,460 | 1,684 / 1,460 | 1,684 / 1,460 |
| 有效地形并集面积 (u²) | 14,474,752 | 15,164,928 | 15,365,632 |
| 可见包围盒面积 (u²) | 16,166,400 | 17,028,608 | 17,028,608 |
| 有效地形 / 可见包围盒填充率 | **89.54%** | **89.06%** | **90.23%** |
| 世界包围盒面积 (u²) / 填充率 | 16,528,512 / 87.57% | 17,407,104 / 87.12% | 17,407,104 / 88.27% |
| 基线可见包围盒面积 (u²) | 33,266,688 | 34,972,672 | 34,972,672 |
| 可见包围盒压缩 | **51.40%** | **51.31%** | **51.31%** |
| 世界包围盒压缩 | 50.32% | 50.23% | 50.23% |
| 基线桥轴结构并集面积 (u²) | 5,107,968 | 4,936,192 | 5,269,280 |
| 最终桥轴结构并集面积 (u²) | 5,107,968 | 4,936,192 | 4,687,008 |
| 结构占可见包围盒：基线 → 最终 | 15.35% → **31.60%** | 14.11% → **28.99%** | 15.07% → **27.52%** |
| 结构占比提升 | **2.06×** | **2.05×** | **1.83×** |

- 验收线对照：三关有效填充率均 ≥85%，可见包围盒压缩均 >50%，桥轴结构占比均较基线翻倍以上；c1/c2 结构面积不变，占比提升全部来自两岸背景块收窄；c3 最终结构并集 4,687,008u²，分母同步压缩后占比 27.52%，比旧 15.07% 提升 1.83×。
- 填充率余量用途：两端岸台保留 448u 的桥头外伸与 576u 侧向岸台宽度供安全屋/出生点/坡道使用，中段河床只保留桥面两侧 464u 的可见水面/谷底空间；未再出现大面积与桥景无关的平地。

## 四、三关全链结果（最终版）

数字来源：`D:\L4D2_Work\_r622_work\{gen\bridge_cN.{vmf,bsp,nav,raw.nav}, logs\compile_bridge_cN_final.log, logs\nav_gate_r622_final.json, logs\probe_r622_final.json, logs\gate_r622_cN.json, shots\bridge_cN\key66\run_wide.json}`；汇总 `reports\r622_bridge_landscape_stats.json`。

| 项 | bridge_c1 | bridge_c2 | bridge_c3 |
|---|---|---|---|
| seed | 20261348 | 20261485 | 20261622 |
| VMF 大小 (B) | 499,255 | 642,788 | 421,592 |
| VMF SHA256（前 12…后 8） | `7B1F6B58E1B2…8DDFE9AC` | `265D267F1FF4…6AF8584D` | `2B2496ECAB51…DFC40287` |
| 正式 BSP (B) | **2,665,576** | **3,929,004** | **2,166,312** |
| BSP SHA256（前 12…后 8） | `B3527DC2C8A3…25DBF3F6` | `AA910DDE7ADA…C2F1997D` | `C3C0A10ECFBB…7380FC56` |
| NAV (B) / SHA256 前 12…后 8 | 30,799 / `F48820CAC907…8CADE64F` | 231,327 / `6451B6665814…42D59563` | 38,042 / `F0FF8E0D9ACE…8A2A729D` |
| 独立 NAV areas / comps / outside / 主连通 | 121 / 1 / 0 / **100.00%** | 476 / 6 / 7 / **98.53%** | 167 / 1 / 0 / **100.00%** |
| 材质主导（≤45%） | 49.86% `concrete_floor_04` NOT_MET | 54.31% `concrete_floor_04` NOT_MET | 56.07% `concrete_floor_04` NOT_MET |
| 材质前三（≤75%） | 85.52% NOT_MET | 78.40% NOT_MET | 90.09% NOT_MET |
| 材质种数（≥18） | 7 NOT_MET | 9 NOT_MET | 8 NOT_MET |
| 可见材质中 `hazard_stripe` 面数 | 1 | 1 | 3 |
| corridor repeat 相邻 / 最大组 | 0.19% / 0.01% PASS | 1.41% / 0.08% PASS | 0.12% / 0.02% PASS |
| brush_luma 零 / 面均亮 / 面数 | 0.5% / 154.3 / 1,657 PASS | 0.9% / 157.6 / 3,040 PASS | 0.3% / 156.2 / 1,137 PASS |
| numportals（≤32768） | 1,714 PASS | 3,790 PASS | 1,071 PASS |
| 门禁 `gate_r622_cN.json` | **80/100**（12 PASS / 5 NOT_MET / 3 UNKNOWN / 1 INFO） | **80/100**（同口径） | **80/100**（同口径） |
| 实拍 `run_wide` | 66/66 ok，判废 0 | 66/66 ok，判废 0 | 66/66 ok，判废 0 |
| 官方过曝 worst（≤25%） | 8.96% PASS | 19.02% PASS | 0.05% PASS |
| 官方暗片 / 最暗 mean（≥40） | 0/66 / 42.17 PASS | 0/66 / 51.26 PASS | 0/66 / 68.22 PASS |
| 整组 mean | 112.48 | 112.85 | 114.80 |
| determinism.golden | match=3 mismatch=0 | match=3 mismatch=0 | match=3 mismatch=0 |
| vbsp dup/bounds/notloaded | 0/0/0 PASS | 0/0/0 PASS | 0/0/0 PASS |

- 编译链：三关分别运行 `vbsp -game left4dead2` → `vvis -fast` → `vrad -fast -LDR` → `node tool\bsp_ldr_to_hdr.mjs --ensure`，`logs\compile_bridge_cN_final.log` 均正常写盘；随后对最终 BSP 重跑只读 `r517_bsp_extent_check.py`，证据 `logs\extent_r622_final.log` 三关均 `EXTENT_CHECK consistent=True`（faces 1,736 / 3,144 / 1,207，maxs 9,168 / 9,680 / 9,680，无 ±99999 发包），并与门禁 `vbsp dup/bounds/notloaded=0/0/0` 互证。`build_type_campaign.ps1` 的 `.Lines` 捕获修复保留在构建器中，消除旧审计输出捕获为空导致误报；最终三关以 vbsp/vvis/vrad 与 extent/gate 实测为最终证据。
- 独立 NAV：三关经 `r603_navharness_inject.py` 新夹具 → `r511_navharness_run.ps1 -KeepLoose` 重新生成（均 `NAVHARNESS_OK=True`），`r512_nav_patch_bspsize.mjs` 补 `bsp_size` 后 `r494_nav_gate.py` 严口径均 `pass=true`：c1 121 areas / 1 comp / 主连通 100% / outside 0；c2 476 areas / 6 comps / 主连通 98.53% / outside 7；c3 167 areas / 1 comp / 主连通 100% / outside 0。`patched\bridge_cN.nav` 与 `gen\bridge_cN.nav` 同步且字节一致。
- 门禁口径说明：三关统一门禁得分均 80/100，分组为 `nav25 / mat15 / expo15 / door0 / vrad10 / roof15`，`mismatch=0`。`mat.dominant`、`mat.top3`、`mat.distinct`、`visual.family_ok`（仅 structure 1 类）与 `visual.roof_form` 是桥类独立生成器仅用少量桥体/岸壁材质、无建筑屋面体系的**结构性 NOT_MET**；`geometry.door_clear`、`fog.*`、`gen.brush_planes_unique` 因无 coord2map 侧车字段为 UNKNOWN；本报告不伪造字段、不改门禁阈值，按统一口径如实披露。**主代理裁定**：本轮验收以轮廓压缩/有效填充/桥轴结构占比、独立 NAV、编译与实拍硬指标为核心，80/100 如实保留。

## 五、实拍与目检

- 实拍：`shoot_r622_one.ps1` 对三关各 11 关键站 × 6 向 = 66 机位；最终 wrapper 日志 `logs\wrapper_c1_hazardfix.log`、`wrapper_c2_hazardfix.log`、`wrapper_c3_hazardfix.log` 均 `FORMAL_BSP_UNCHANGED=True`，`SHOTS_PNG=66 GATE=pass=True total=66 ok=66 black=0 over=0 cont=0`；三关实拍结束时间 2026-12-25 07:20:33 / 07:37:28 / 07:54:14。
- c1：ENTRY/RAMP 出生平台与坡道正常，DECK_START/MID 桥面混凝土护栏与钢梁清楚，ARENA/TRUSS 掩体与桁架无穿模，END_APPROACH/EXIT 双门与终点桥台可读，SIDE_START/HIGH_START 与 HIGH_END 可一眼看出 T 形两端岸台 + 中段窄河床 + 独立窄桥，无旧版巨型方形台板。
- c2：ENTRY/START_EDGE 与 TOWER1/QUARTER 缆索塔、TOWER2/START_SIDE 塔与侧岸台正常，MID/COVER 斜拉桥面与掩体可读，END_SIDE/HIGH_START 与 HIGH_END 显示窄河床与 T 形岸台，钢筋/格栅/集装箱分区清晰；无洋红、漏天或大面白化。
- c3：ENTRY/START_EDGE 平台与 RAMP/DECK_START 坡道正常，MID/GAP_W 与 GAP_E/ARENA 断口的警戒条现为清晰**黄黑斜纹**、塌落斜板为正常深灰混凝土，跨断口工字钢与出口门可读，EXIT/HIGH_START 与 HIGH_END 显示起点外扩 T 岸台与窄桥。放大图 `logs\c3_hazardfixed_gap_e_b_crop.jpg` 由主代理 Read 目检确认无紫黑棋盘格。
- 三关共 **18 张拼板**（`preview\bridge_cN\key66\s1..s6.jpg`）均由主代理逐张 `Read` 目检：无黑屏、整面过曝、漏天、穿模、可见洋红缺材质；洋红扫描 198 张最终实拍全部 `MAGENTA_FILES=0 TOTAL=0`。
- 旧失败尝试（首轮洋红与误改斜板阶段）图像和旧 NAV/BSP 已整体归档，未删除、未作为最终证据：`D:\L4D2_Work\_archive_pre_r622\r622_hazardfix_before\`（材质修复前三关 shots/preview）、`r622_c3_magenta_attempt1\`（首次 c3 66 图 + 6 拼板 + 旧 gen 副本）、`r622_c3_attempt2_crop.jpg`（误改阶段断口放大图）；游戏 maps 旧件在 `_r622_work\game_maps_archive\after_nav_fix_hazard\`。

## 六、证据、清理与工作区

- 最终证据：`D:\L4D2_Work\_r622_work\gen\bridge_cN.{vmf,bsp,nav,raw.nav,route.json,shots.json,brushes.json,gen.stats.json,log,prt}`、`gen\patched\bridge_cN.nav`、`logs\{compile_bridge_c1_final.log,…,probe_r622_baseline.json,probe_r622_final.json,nav_gate_r622_final.json,gate_r622_cN.json,wrapper_cN_hazardfix.log,extent_r622_final.log}`、`shots\bridge_cN\key66\`（66 PNG + `run_wide.json`）、`preview\bridge_cN\key66\`（6 JPG）。
- 归档（`Move-Item`，未永久删除）：见第 5 节；`repo\reports\r148_campaign_bridge*.json` 旧副产物在 `_r622_work\logs\repo_reports_archive`；诊断图保留 `logs\c1_arena_f_zoom.jpg`（旧版 c1 远景对照）、`logs\c3_gap_zoom.jpg`（旧洋红对照）、`logs\c3_hazardfixed_gap_e_b_crop.jpg`（最终修复放大）。
- 活动证据图片实点：`_r622_work` **229 张**（198 实拍 + 18 拼板 + 9 改前基线实拍 + 1 基线拼板 + 3 诊断图）；当前 `_r6*` 活动目录中仅 `_r622_work` 含图片，**229 ≤ 500**；本轮失败尝试已移入 `_archive_pre_r622`，历史轮次目录不再位于活动 `_r6*` 顶层，不占活动配额。
- 进程与游戏目录：`left4dead2 / vbsp / vvis / vrad` 进程 0；游戏 `left4dead2\maps` 无 `bridge_c*` 松散残留；Steam `left4dead2\screenshots` 0 文件；`repo\tool\__pycache__` 无本轮残留。
- 仓库本轮改动：`tool/make_bridge_alone.py`、`tool/build_type_campaign.ps1`（跟踪），新增 `reports\r622_bridge_landscape.md`、`reports\r622_bridge_landscape_stats.json`；`git add` 仅逐项加入上述文件，本地提交不 push。

## 七、偏差、遗留与下一步

- 偏差：c3 首轮洋红先误判斜板并多进行一轮重拍，最终定位为 `maze_ascent/hazard_stripe` 缺失并统一改 `coord2map/hazard_stripe`，三关全部重编重拍；最终数值为报告表格口径，早期 26.98% / 1.79× 废弃。未改统一门禁阈值/口径。
- 遗留（不阻断本轮）：① 桥类独立生成器材质种数 7~9、`family` 仅 structure、无 roof 字段，导致门禁 `mat.*` 三项与 `visual.family_ok / roof_form` 共 5 项结构性 NOT_MET、3 项 UNKNOWN；若未来要求冲 100 分需扩展桥类材质库与 sidecar，不在两岸轮廓收窄范围；② c2 NAV 仍有 5 个微小断连分量、7 个区在主分量外，主连通 98.53% 仍过 ≥95% 验收线，已如实披露；③ c2 官方过曝 worst 19.02%（≤25% 通过）是三关较高值，但整组 mean 112.85、暗片 0；④ 24/66 侧向机位可见部分河床边界与天空交界，无穿帮/漏天。
- 队列：R622 DONE；下一项 **R623 海岛有机轮廓 + 灯塔**，其后 R624 18 图全量回归与 Q5/Q6。

## 八、信心指数

- 轮廓面积、包围盒压缩、填充率、结构占比、NAV/门禁/实拍数字全部直接取自最终 VMF/BSP/NAV、独立探针/门禁脚本输出与 `r622_bridge_landscape_stats.json`，18 拼板与 c3 修复放大图逐张 Read 目检且洋红扫描为 0：**9/10**。
- 唯一主观项为 c2 高机位过曝余量观感与 c3 断口警戒条/斜板配色审美，不影响可读性、曝光门禁与材质存在性：**8/10**。