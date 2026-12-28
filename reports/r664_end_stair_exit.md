# R664：metro c2/c3 终点安全屋端头上行踏步与出口导向收口

- 轮次来源：主代理按 R663 收口边界自主建项（`QUEUE.md` 的 R664 TODO），承接“c2/c3 终点安全屋出门正对站台端墙 47u/100u、脚下钢轨顶 −764，需要侧向绕行”的问题；无子代理建议。只在本机 Windows 执行，本地提交、不 push。
- 范围：`metro_c1` / `metro_c2` / `metro_c3` 三关。生成器改造 → 三图冷生成/编译/NAV 重建裁剪/重打包 → 静态几何与结构/物资/几何探针 → 端头楼梯实走（c2/c3）→ 安全屋 6 门回归实走 → M25 三图电梯实机复测 → 拼板目检 → 报告与本地提交。
- 最终结论：**R664 全部验收通过**。c2/c3 终点安全屋出门后可沿中轴直行穿过门廊、下到轨床承台并踏三级踏步直上站台，不再需要侧向绕行；楼梯实走 2/2 图 PASS，安全屋门槛实走 3/3 图 6/6 门 PASS，M25 三图 3/3 PASS；NAV 三图仍 1 连通分量、主占比 1.0、关键点 12/12×3 主连通；最终 VPK 108,446,315 B，SHA256 `7785366a64c822161f566b4bed801982ec3552746799616df2fcb06d6a475159`。

## 1. 改了什么（`tool/lib/metro.mjs`，+136/−16，全中文注释）

1. **末站端头楼梯识别 `_stub`**：仅当当前站厅是路线末站（`_hallIdx === routePts.length - 1`）时，取终点安全屋 `end` 矩形；当安全屋南墙外皮到对向站台临轨边的净距 `_gap` 满足 `24 < _gap < 140` 且安全屋中轴落在站台有效宽度内（`hx ± (HW − 90)`）时启用端头踏步。实测 c2 命中（`cx=3131.41`，`_gap=78.5u`），c3 命中（`cx=4558.77`，`_gap=99.4u`），c1 不命中。统计 `metroEndStubHalls`。
2. **站台开槽与三级踏步**：抽出 `_segsWithout()` 区间扣除工具（同时复用到到站入口楼梯槽，行为等价）。对 `_stub` 对向站台扣掉 `[cx−40,cx+40]` 80u 槽，外侧 `PF+144..HD` 台面恢复保留；黄条与盲道同槽断开。槽内放 80u 宽落地承台（x=`[cx−40,cx+40]`，y=`[hy−PF,hy−(PF+36)]`，z 从 `zF−16` 到 `zF`，顶面 −768=轨床/承台）与三级 11u 踏步（每级深 36u，顶面依次 −757 / −746 / −735），外侧接站台面 −724；统计 `metroEndStubStairs` / `metroEndStubSteps`。
3. **出口标识与门廊灯**：在门外墙皮外 3u（`y=doorWallY−3`、`z=zF+104`）左右各放一块 `models/props_urban/exit_sign001.mdl`（`targetname=metro_exit_rescue_4_w/e`，yaw=270，实体 `prop_dynamic`），复用 `_placeExitSign` 并计入 `metroExitSigns`；在门廊正中 `(cx, doorWallY−44, zF+128)` 放 1 盏 `light`（`_light "210 232 255 170"`、`_distance "420"`），统计 `metroEndStubLights`。
4. **安全栏杆开 80u 口**：在 `_stub` 所在站台侧把 `[cx−40,cx+40]` 并入既有开口区间统一合并切分，立柱落在开口两端；踏步上到站台后不会被玻璃栏板挡回。
5. **长椅避让（顺带修复既有楼梯井压椅）**：新增 `_benchStairRects`，把既有 ±650 楼梯井与 R664 端头踏步都纳入占位（外扩 6u）。压井长椅先向站厅中心平移 105u（`metroBenchNudgedForStairs`），平移后仍冲突或撞安全屋才跳过（`metroBenchSkippedForStairs`）；末站 `_stub` 同侧的 `+620` 外椅改让位给候车行李角，不再平移，单列 `metroBenchSkippedForStub`。
6. **候车行李角避让**：原 `_clX = hx + _spacing*0.5`（即 `hx+310`）在 c2/c3 正落在端头踏步右缘附近；当 `_stub` 存在且 `|_clX − cx| < 160` 时整组右移至 `hx+380`（x 包络 `hx+294..hx+472`），与踏步槽及 +650 井口保持净距；c2/c3 终点行李角 x 上界分别由 3299.64→3369.64、4748.46→4818.46（+70u）。
7. **枕木按端头净带裁剪（实机修正）**：首次楼梯实走 c2 出现偶发横向滑移——VMF 实测有一根 2u 高枕木右边缘正好压在中轴 `x=3131.41` 上，玩家 32u 碰撞箱跨在枕木边与轨床之间时会被带偏；改为在枕木循环中对 `_stub` 净带 `[cx−40,cx+40]` 裁剪，仅保留长度 >4u 的剩余段。最终 c2/c3 净带 `sleepers_in_slot=[]`、`sleeper_clear=true`；c1 无 `_stub`，该追加修改不影响 c1 VMF。

> 中间版本说明：枕木修复前的 R664 中间 VPK（108,442,476 B / `ab5354…`）已作废，不列入交付；最终验收只认第 6 节 VPK。

## 2. 判据与探针口径

- **新增楼梯实走判据**（`run_stair_walk_r664.py`）：从终点安全屋室内出发，真实 W 键直行穿门；要求 `walk_started`、`crossed_stair_and_wall`、`final_on_platform_z`（站台面 −724±4）、`visited_trackbed_bottom`（轨迹触及 −768±4）、`climbed_to_platform_top`（−724±4），且轨迹横向不离开踏步口净带；不是 `setpos` 取景。
- **安全屋 6 门回归判据未改**：上行门仍 `z_out∈[−728,−720]`、`Δz∈[20,28]`；下行门沿用 R663 裁定 `z_out∈[−768.5,−762.5]`、`Δz∈[−20.5,−14.5]`，兼容轨床底板 −768 与钢轨顶 −764 两种合法落脚面。
- **实走探针松键阈值调整（只改工作脚本，不改地图判据）**：`run_shed_walk_r664.py` 松键阈值由“墙外 60u”提前到“墙外 15u”，因为终点门外新增踏步后，原 60u 松键叠加惯性滑行会让角色停到新踏步顶面 −757（属正常新路线，但不再适合作为旧门槛下行回归）。调整后惯性滑行约 80~100u，正好停在承台/轨床，与独立楼梯实走探针分工清晰；`shoot_guard` 修复沿用 R663 逻辑。
- **实机等待门扇**：`stair_walk_template.nut` 开始行走前等待 4.4s，等终点安全屋门扇完全摆开，避免门扇推角色约 19.5u 导致轨迹抖动；该项是探针时序，不是地图几何修改。

## 3. 生成、编译、NAV 与静态回归

| 项 | metro_c1 | metro_c2 | metro_c3 | 来源 |
|---|---:|---:|---:|---|
| VMF 字节（R663→R664） | 5,185,572→5,185,047 | 5,143,793→5,159,716 | 5,221,247→5,233,506 | `logs\geometry_verify_r664.json` |
| VMF SHA256（R664） | `582f889d…3aef00` | `c7d906f8…9ecf3a94` | `1b6243d6…92f9164` | `logs\stage_packages_r664.json` |
| 世界刷 solids（R663→R664） | 2915→2915（0） | 2900→2909（+9） | 2939→2946（+7） | `logs\geometry_verify_r664.json` |
| class 净差 | `prop_dynamic` −2 | `light` +1、`prop_dynamic` +1 | `light` +1、`prop_dynamic` +1 | 同上 |
| BSP 字节 | 15,125,428 | 15,669,076 | 15,679,316 | `logs\stage_packages_r664.json` |
| NAV 字节（raw→fixed） | 1,383,919→1,351,371 | 1,326,896→1,296,714 | 1,646,717→1,628,080 | `logs\nav_finish_r664.json` |
| NAV areas / 分量 / 主占比 | 1613 / 1 / 1.0 | 1556 / 1 / 1.0 | 1756 / 1 / 1.0 | 同上 |
| hiding spots / 异常 | 341 / 0 | 362 / 0 | 382 / 0 | 同上 |
| 关键点主连通 | 12/12 gaps=[] | 12/12 gaps=[] | 12/12 gaps=[] | `logs\nav_coverage_r664.json` |

- **编译**：三图冷生成 exit=0（`logs\gen_all_r664_final.log`）；追加枕木修复后仅重编 c2/c3（串行 exit=0）：`metro_c2` 115.7s、BSP 15,669,076 B；`metro_c3` 111.8s、BSP 15,679,316 B（`logs\compile_all_summary.txt`）；编译日志扫 `error|leak|fatal|invalid|failed` 0 命中。c1 无 `_stub`，追加枕木修复不改变 c1 VMF，沿用同 VMF 的 R664 已编 BSP/NAV；相对 R663，c1 因长椅避让调整（16→14、移 6 张）已重生成/重编/重裁。
- **NAV 细节**：三图 `components=1`、`main_share=1.0`、`outside_main=0`、`spot_dangling=0`、`bad_connections=0`、`encounter_bad_endpoints=0`；头字段差 c1 215→0、c2 224→0、c3 211→0；相对 R663，c2 areas +2（1554→1556）、c3 areas +9（1747→1756），hiding spots c2 360→362、c3 379→382，NAV 拓扑随端头踏步/栏杆开口/行李角更新且仍单一主连通。
- **物资审计**（`logs\gameplay_audit_r664.json`）：三图 `passed=true`、`strict_errors=[]`，各 23 件确定性补给、合计 **69**、随机通用点 0；枪 7（secondary 1 / tier1 2 / tier2 4）、弹药 6、急救包 4、治疗 7、投掷 3、分区 start 4 / hub 13 / other 4 / end 2、512u 聚集 6、出生 600u 占比 0.174；19 项检查全部 true。
- **结构探针**（`logs\r664_structure_probe.json`）：`passed=true,totalErrors=0`；三图各 6 层；c1 31 梁/35 柱帽/跳过 1，c2 33 梁/33 柱帽/跳过 2/ringBeams=4，c3 32 梁/35 柱帽/跳过 0；最小梁底 124u、柱帽底 102u（阈值 96u），R660 结构无回归。
- **几何探针**（`logs\gameplay_geo_probe_r664.json`）：`passed=true,totalErrors=0`；三图 `supply_count=23`、`supply_support_bad=0`、`supply_clearance_bad=0`、`zone_support_gap_u=0`、`zone_blocking_hits=0`、`hazard_solid_overlaps=0`、`vscripts_ok/template_ok/maker_ok` 全 true，`metro_gameplay.nut` SHA256 与分支一致。
- **几何核验**（`logs\geometry_verify_r664.json`）：`all_pass=true`；c1 7 项、c2/c3 各 13 项检查全 true。c2 踏步 `steps_present=[true,true,true]`、`landing_ok=true`、`slot_top_overlap=[]`、`rail.clear_inside=true`、`sleepers_in_slot=[]`、`sleeper_clear=true`、`rescue_signs_ok=true`、`luggage_clear_stub=true`、`north_benches_clear=true`；c3 同样全过（`stub_x=[4518.77,4598.77]`，门墙距站台边 99.4u）。长椅最终三图均 14 张；c1 16→14（缺 `metro_bench_4_1_3`、`metro_bench_4_2_3`，移 6），c2/c3 15→14（缺 `metro_bench_4_1_3`，各移 7）。

## 4. 端头楼梯实走（c2/c3，真实 W 键直行，不 setpos）

`_r664_work\logs\stair_walk_summary.json`：**`all_pass=true, maps_passed=2`**，`started=2026-12-28 14:16:09, finished=14:17:46`；`addons_restored=true`、`residual_process=[]`、各图 `console_bad=[]`、`error=""`。

| 图 | y_in→y_out（越墙量） | z_pre→z_out（轨迹 min/max） | 横向 x 范围（漂移） | 松键原因 | 抓图 | 结果 |
|---|---|---|---:|---|---:|---|
| c2 | 4564.97→4062.45（502.52） | −747.969→−723.969（min −767.969 / max −723.969） | 3131.41..3131.41（0.00u） | `crossed_to_platform` | 1 | PASS |
| c3 | 3137.06→2612.55（524.51） | −747.969→−723.969（min −767.969 / max −723.969） | 4558.77..4558.77（0.00u） | `crossed_to_platform` | 1 | PASS |

- 轨迹含义：从室内地板 −748 出发，穿过门廊下到承台/轨床 −768（`visited_trackbed_bottom=true`），再经三级踏步（−757 / −746 / −735）登上站台面 −724（`climbed_to_platform_top=true`、`final_on_platform_z=true`）。两图全程 x 恒定、无横向滑移，证明枕木净带裁剪与踏步中轴对位生效。
- 抓图 `_r664_work\shots\metro_c2\stair_01_platform_lookback.png`、`metro_c3\stair_01_platform_lookback.png` 已 Read 目检：站台回望可见从站台向下的踏步、对面安全屋门洞、门两侧两块绿色 `EXIT` 出口牌、栏杆 80u 开口与两侧立柱；无穿模、无黑屏、无遮挡。c2/c3 布景一致（c3 站名牌为“滨江大道/站台 PLATFORM”）。

## 5. 安全屋 6 门回归实走与 M25 三图电梯复测

### 5.1 安全屋门槛实走

`_r664_work\logs\shed_walk_summary.json`：**`all_pass=true, maps_passed=3`**，`started=14:21:29, finished=14:24:16`；6 门全 PASS、每图 2 张抓图共 6 张、`walk_release` 全 `crossed_y`、`console_bad=[]`、`addons_restored=true`、`residual_process=[]`。

| 图/门 | 预期 | y_in→y_out（越墙量） | z_pre→z_out（Δz） | 结果 |
|---|---|---|---:|---|
| c1 起点 | up | −1648.32→−1974.83（326.51） | −747.969→−723.969（+24.0） | PASS |
| c1 终点 | up | 2998.99→2665.15（333.84） | −747.969→−723.969（+24.0） | PASS |
| c2 起点 | up | −1252.62→−1557.13（304.51） | −747.969→−723.969（+24.0） | PASS |
| c2 终点 | down | 4564.97→4267.80（297.17） | −747.969→−767.969（−20.0） | PASS（落到轨床底板 −768） |
| c3 起点 | up | −1059.98→−1357.16（297.18） | −747.969→−723.969（+24.0） | PASS |
| c3 终点 | down | 3137.06→2832.55（304.51） | −747.969→−767.969（−20.0） | PASS（落到轨床底板 −768） |

- 6 张抓图拼板 `_r664_work\preview\r664_shed_contact_sheet.jpg` 已 Read 目检：c1 起点/终点为站厅柱、地砖与蓝色站牌实景；c2/c3 起点为站厅柱网；c2/c3 终点可见新端头踏步、栏杆开口与立柱，无黑屏/过曝/穿模。
- 与 R663 对比：R663 下行停在钢轨顶 −763.969（Δ−16）；R664 松键提前后角色惯性滑入轨床底板 −767.969（Δ−20），继续通过同一判据区间；说明门外踏步与轨床衔接正常，未卡住 32u 碰撞箱。

### 5.2 M25 电梯三图实机（最终 VPK）

`_r664_work\logs\m25_all_summary.json`：**`all_pass=true, maps_passed=3`**，`started=14:24:34, finished=14:29:07`，`vpk_source_bytes=108,446,315`，`addons_restored=true, residual_process=[]`。

| 图 | 电梯坐标 (EX,EY) | 时段 | up1/up2/dn1/dn2 | de / dz | 抓图 | 结果 |
|---|---|---|---|---:|---:|---|
| c1 | 1563.03, 1414.56 | 14:24:34–14:26:05 | 全 true | [180,180,−180,−180] | 7/7 | PASS |
| c2 | 949.96, 1549.43 | 14:26:05–14:27:35 | 全 true | [180,180,−180,−180] | 7/7 | PASS |
| c3 | 2648.18, −163.66 | 14:27:35–14:29:06 | 全 true | [180,180,−180,−180] | 7/7 | PASS |

- 三图 `probe_pass=true`、`shots_ok=shots_total=7`（共 21 张 1280×720）、`console_precheck_bad=[]`、`console_bad=[]`、`error=""`。
- 拼板 `_r664_work\preview\r664_m25_metro_c{1,2,3}_sheet.jpg` 已 Read 目检：每图 7 张可见 B3 外景/轿厢内、B2/B1 电梯门与楼层面板、三层停靠切换，无黑屏/过曝；`logs\m25_shot_metrics_r664.json all_ok=true`（三图各 7 张 `black_or_flat=false`、`overexposed=false`，均值 88.24~149.63）。

## 6. VPK 打包、校验与现场恢复

- 成品：`_r664_work\out\out_metro_build_r664\metro_campaign.vpk`，**108,446,315 B**，SHA256 **`7785366a64c822161f566b4bed801982ec3552746799616df2fcb06d6a475159`**，84 条目，`bad_crc=[]`。
- `_r664_work\logs\verify_vpk_r664.json`：`all_pass=true`；对比 R663 基线 108,305,443 B /`8cc59aa2…d2735b883`：78 条不变、6 条变化（`maps/metro_c{1,2,3}.bsp` + `maps/metro_c{1,2,3}.nav`）、无新增/缺失；三图 BSP/NAV 与 staging 逐字节一致；`mission_ok=true`；VScript `scripts/vscripts/metro_gameplay.nut` 在 VPK 与分支同 SHA256 `97132736ecd0a86988b09ddb6cf2c15472b7465233c83229a875c69155aa5987`。
- 归档清理：游戏 `left4dead2\maps` 下 6 个 navgen 遗留松散文件（`metro_c{1,2,3}_nav.txt`、`metro_c{1,2,3}.nav01`）已移至 `_r664_work\archive_loose_maps_20261228`；游戏 `maps` 现存 0 个 metro 松散文件；游戏 `addons` 13 条目（无 r664 测试包，临时测试 VPK/nut/cfg 已移回 `_r664_work\out` / `staged`）；无 `left4dead2/vbsp/vvis/vrad/hl2` 残留进程。

## 7. 边界、风险与下一步

1. **c1 不启用端头踏步**：c1 末站不满足 `_stub` 间距条件，本轮 c1 变化仅来自长椅避让（16→14、移 6 张），未启用端头踏步/出口牌/门廊灯/门廊栏杆开口/轨区枕木裁剪；c1 VMF/BSP/NAV 已按 R664 冷生成并重新编译/裁剪，不沿用 R663 旧 BSP。
2. **长椅数量取舍**：为给端头踏步、既有 ±650 楼梯井与行李角让位，三图长椅最终均 14 张（c1 少 2、c2/c3 少 1），属主代理按“通行净空/出口体验优先于单张长椅”的裁定；几何核验确认北侧长椅与行李角净空不变，未阻塞 NAV。
3. **门扇开启等待**：终点安全屋门扇完全摆开需要约 1.4s；楼梯探针等待 4.4s 后出发，轨迹稳定。正常游玩中玩家推门/等待门开即可，不构成卡关；若贴门立刻直冲会被门扇轻推约 19.5u，未被列为缺陷。
4. **实走范围**：楼梯实走仅 c2/c3（c1 无端头踏步，不适用）；安全屋为 6 门直线 W 键回归；M25 为三图各一次完整上下往返；均不等同整关通关走图。R634 历史 BLOCKED（c3→credits 第 4 图触发引擎 VPK 上限，R635 原生 game_end 已替代）继续保留，与 R664 无关。
5. **中间包作废**：枕木修复前中间 VPK 已作废；交付与回滚对照均以最终 108,446,315 B/`7785…` 为准。
6. **下一步**：QUEUE 中 R664 转 DONE；R634 保持 BLOCKED。后续是否继续 metro/city 精修或补整关走图由下一轮队列或用户指令决定。

## 8. 证据索引

- 生成/编译/NAV：`_r664_work\logs\{gen_all_r664_final.log,compile_all_r664_final.log,compile_all_summary.txt,nav_all_r664_final.log,nav_finish_r664.json,nav_coverage_r664.json,stage_packages_r664.json,verify_vpk_r664.json}`。
- 静态验证：`_r664_work\logs\{geometry_verify_r664.json,gameplay_audit_r664.json,gameplay_geo_probe_r664.json,r664_structure_probe.json}`。
- 楼梯实走：`_r664_work\logs\{run_stair_walk_r664_final2.log,stair_walk_summary.json}`、`_r664_work\out\metro_c{2,3}\stair_result.json`、`_r664_work\shots\metro_c{2,3}\stair_01_platform_lookback.png`。
- 安全屋实走：`_r664_work\logs\{run_shed_walk_r664_final2.log,shed_walk_summary.json}`、`_r664_work\out\metro_c{1,2,3}\shed_result.json`、`_r664_work\shots\metro_c{1,2,3}\shed_0{1,2}_*.png`、`_r664_work\preview\r664_shed_contact_sheet.jpg`。
- M25：`_r664_work\logs\{run_m25_all_r664_final.log,m25_all_summary.json,m25_shot_metrics_r664.json}`、`_r664_work\out\metro_c{1,2,3}\result.json`、`_r664_work\shots\metro_c{1,2,3}\m25_*.png`、`_r664_work\preview\r664_m25_metro_c{1,2,3}_sheet.jpg`。
- 源码：`tool/lib/metro.mjs`；成品：`_r664_work\out\out_metro_build_r664\metro_campaign.vpk`；统计：`reports\r664_end_stair_exit_stats.json`。

**信心指数：9/10**（生成/编译/NAV/静态/几何/结构/物资/三图实机（楼梯 2 图、门槛 6 门、M25 3 图）均有落盘 JSON、日志与已 Read 目检拼板；扣 1 分是未做整关通关走图，且门扇初开瞬间存在 19.5u 轻推的已知物理边界）。