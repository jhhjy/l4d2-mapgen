# R620 metro 地下壳并集非矩形化（四站厅 + 三段 L 形隧道 + 竖井）

- 日期：2026-12-24 晚 ～ 2026-12-25 凌晨
- 范围：`tool/lib/metro.mjs`（并集壳/封边墙/站厅封实与旧开放层设施退休）、`tool/coord2map.mjs`（metro 足迹/路径取点与装饰过滤）、`tool/lightprobe/r526_shoot36.ps1`（Focus-Game 0×0 前台窗口误判修复）；`metro_c1 / metro_c2 / metro_c3` 三关全链验证
- 基线：R619-M8b（commit `44d9908`，本地提交未 push）
- 结论：三关地下壳已由整块矩形改为「四站厅外皮 + 三段 L 形隧道走廊带 + 竖井」的轴对齐并集，四角空腔不再铺底/封顶/填实/砌墙；并集足迹较原 3:2 包围盒省 **83.4% / 82.6% / 81.7%** 空腔（验收线 ≥30%），离线壳审计三关 `pass=true`（并集外仅 nodraw/skybox 密封件，stray 点/实体刷/非密封件全 0）；独立 NAV 主连通 **98.55% / 98.13% / 99.15%**（≥95%）；三关门禁均 **100/100**（22 PASS + 1 历史 `visual.family_ok` NOT_MET + 1 INFO）；metro 探针 `checks_fail=0`；三关各 66/66 实拍、黑屏 0、暗片 0，18 张拼板全部 Read 目检无漏天/穿帮/黑屏；本地提交（不 push）。数字来源见第 4 节。

## 一、问题与根因

- 既有 R563 起的 metro 地下壳为了兜住四站厅与三段折返隧道的包围盒，把整个 3:2 / 竖版矩形范围铺底板、顶板、填实并砌四周外墙。实际地铁关卡只使用「四站厅 + 三段 L 形隧道 + 垂直竖井」这条折线，包围盒四角（每关约 82%–83% 面积）全是玩家不可达的死空腔，却仍被底/顶/填实覆盖，造成：
  1. 大量无意义世界刷面与填实空间，vbsp/vvis 占用与 PVS 边界被空腔撑大；
  2. 旧「开放层」四角残留检修门台阶、施工围挡/围挡应急灯、8×8 顶灯网格等只服务于旧整块壳的设施；
  3. 通用城市装饰（街面贴花、导向箭头、sideRooms、FIX319 梯、collectedRoads 合成路网、城市中心尸潮）及通用物资/丧尸采样仍按整块包围盒或街面路网撒点，会落到四角空腔。
- 目标：把地下壳改为严格沿实际使用足迹的轴对齐并集（四站厅外皮 + 三段 L 形隧道带 + 竖井），并集外不出现任何地板/顶板/填实/内容；同时把依赖「旧整块壳」的通用撒点改道到真实站厅/隧道，站厅非隧道侧封实墙，仅真接隧道面开洞。

## 二、代码改动（三文件均带中文注释）

### 1. `tool/lib/metro.mjs`（+ / - 见 git diff：316 行变更）

- 新增 `metroUnionRects(rects)`：对任意轴对齐矩形并集做坐标压缩（格心判 inside），先按行并成长条，再把上下相邻且 x 区间相同的长条合并成互不重叠矩形块；三关各 10 源块压成 **13 个互不重叠矩形**，避免底/顶/填实相邻笔刷重叠产生 Z-fighting。
- 新增 `metroPerimeterWallBoxes(rects, t=64)`：沿并集外边界逐边界单元提取朝外边，同线同向合并共线段，生成 64u 厚向外封边墙；对「四邻格仅 1 格在并集内」的凸角逐角补 `t×t` 方块防漏角；三关各 **53 段封边墙**。
- 删除旧整块 3:2 / 方形底板、顶板、0 到顶的填实与四周墙；改为对每个并集矩形块：
  - 底板 `zF-32..zF`，顶面按块轮换 `concrete_floor_01..04`（防单一材质主导），底面/侧面 nodraw；
  - 顶板 `zC..zC+32`，底面 `concrete/blend_concrete_01`，顶面/侧面 nodraw；
  - 填实 `zC+32..0` nodraw，接到外圈密封盒防漏光；
  - 并集外边界 64u 厚 nodraw 封边墙 `zF-32..zC+32`。
- 站厅非隧道侧全部封实墙，仅真接隧道那一面开大门洞（`_crossT(...)` 判定）；删除旧 R603 检修门门槛台阶、旧 R603-Q4-M28 施工围挡与四角应急灯、旧开放层 8×8 顶灯网格，统计置零 `metroDoorSteps=0`、`metroHoarding=0`、`metroHoardingLights=0`、`metroFloorLights=0`。
- 新增 `stats.metroShellShape`（最终 `.gen.stats.json` 落在 `metro.shell`）：`wallThickness=40`、`perimeterWallThickness=64`、`bboxArea`、`footprintArea`、`savedPercent`、`sourceParts`、`rectCount`、`perimeterBoxes`、`platformRise=44`、`platformEdge=60`、`floorZ=-768`、`ceilingZ=-192`、`tunnelCeilingZ=-428`、`halls`（四站厅外皮）、`rects`（13 并集块）、`path`（9 点真实折线）；日志输出「metro 非矩形壳：10 源块→13 并集块 + 53 封边段；足迹 … 较 3:2 包围盒省 …% 空腔」。

### 2. `tool/coord2map.mjs`（201 行变更）

- 读取 `stats.metroShellShape` 生成 metro 专用足迹/路径/站厅工具：`_metroFoot`（并集矩形）、`_metroPath`（站心→L 拐角→下一站心 9 点折线）及累计弧长 `_metroPathCum/_metroPathLen`、`_metroPointAt(t)`、`_inMetroFoot(x,y,inset)`、`_inMetroHall(x,y)`。
- metro 禁用街面贴花、导向箭头、sideRooms、FIX319 梯、`collectedRoads` 与城市中心尸潮；`buildSyntheticRoads` 在 metro 下仍调用以保持既有 rng 消耗稳定，但跳过出笔刷与注记（日志「合成路网：metro 跳过出笔刷（保留 rng 消耗，N 段不落地）」）。
- 规格实体/物资点改按隧道折线或站厅内采样，且必须落在并集足迹内（`_inMetroFoot(...,20/30)`）；`_metroPath` 不足或不在并集内的候选丢弃。
- 丧尸生成点按「站厅月台/通道 + 隧道走廊带（并集内且不在站厅）」重采样；末端点/路点按真实足迹过滤；`.gen.stats.json` 写出 `metro.shell`。
- 目的：杜绝任何实体、物资、尸潮点落在并集外四角空腔；同时保持 c1/c2/c3 既有站厅/枢纽/安全屋几何与材质不变。

### 3. `tool/lightprobe/r526_shoot36.ps1`（Focus-Game 修复，UTF-8 BOM）

- 实拍首轮前 6 帧全部误判 `CONTAMINATED`：ASUS 热插拔服务 `AsHotplugCtrl` 的 0×0 隐藏窗口占据 `GetForegroundWindow()`，原严格相等判断永远 false。
- 新增 `RECT/GetWindowRect/IsWindowVisible/IsIconic`：仅当前台窗口为 ≤1px 的 0×0 空壳、游戏窗口可见且未最小化、并覆盖主屏 ≥90% 时，认定游戏实际可见；被其他真实窗口遮挡或最小化仍返回 false，不放宽抢前台判据。修复后 c1/c2/c3 三关实拍顺利，0 污染。

## 三、壳形与离线审计

数字来源：`D:\L4D2_Work\_r620_work\gen\metro_cN.gen.stats.json` 的 `metro.shell`、`audit_shell.json`（由 `audit_r620.py` 生成）、`reports\r620_metro_union_shell_stats.json`。

| 项 | c1 | c2 | c3 |
|---|---|---|---|
| 原 3:2 包围盒 `bboxArea` (u²) | 66,775,941 | 66,775,941 | 66,775,941 |
| 并集足迹 `footprintArea` (u²) | **11,100,688** | **11,650,186** | **12,221,904** |
| 省空腔 `savedPercent` | **83.4%** | **82.6%** | **81.7%** |
| `sourceParts` → `rectCount` | 10 → 13 | 10 → 13 | 10 → 13 |
| 封边墙 `perimeterBoxes` | 53 | 53 | 53 |
| 站厅外皮（`halls`） | 4 厅 | 4 厅 | 4 厅 |
| `floorZ / ceilingZ / tunnelCeilingZ` | -768 / -192 / -428 | 同左 | 同左 |
| `platformRise / platformEdge` | 44 / 60 | 44 / 60 | 44 / 60 |
| 并集块结构（`rects` 全量见 stats） | 四站厅外皮条带 + 三段 L 形隧道横/竖带，无重叠 | 同构（tall 版 3:2 竖放） | 同构（wide 1.08 倍站厅） |

离线审计（`audit_r620.py` → `audit_shell.json`，判定 z<0 区域）：

| 项 | c1 | c2 | c3 |
|---|---|---|---|
| `pass` | **true** | **true** | **true** |
| z<0 点实体数 | 492 | 487 | 494 |
| `stray_points`（并集外点实体） | **0** | **0** | **0** |
| 笔刷实体 `entity_brush_solids` / 并集外 | 32 / **0** | 32 / **0** | 32 / **0** |
| world solids 总数 / z<0 下方 | 2637 / 2173 | 2613 / 2151 | 2655 / 2192 |
| 并集外世界刷 `stray_world_seal_solids` | 214 | 161 | 167 |
| 其中 `TOOLS/TOOLSNODRAW` / `Tools/toolsskybox` | 193 / 21 | 141 / 20 | 144 / 23 |
| 并集外非密封件 `non_seal` | **0** | **0** | **0** |

- 解读：并集外只保留外圈 nodraw 密封盒与 skybox 密封件（不计可见地板/顶板/内容），无任何玩家可见几何或点/笔刷实体落在四角空腔；每个站厅外皮按 `HW+40,HD+40` 扩 40u 墙厚，隧道带按 `TW+40=160u` 半宽覆盖侧墙外皮；竖井段连接 `ay±TW` 与下一站厅中心 y，保证并集连续闭合。
- 站厅连通：所有站厅只在真接隧道侧开门洞，非隧道侧砌实墙，因此四角空腔与站厅之间无门/无洞/无台阶，实拍也未见任何洞口或漏天。

## 四、三关全链结果（最终版）

数字来源：`D:\L4D2_Work\_r620_work\{gen\metro_cN.build.json, gen\metro_cN.gen.stats.json, logs\nav_gate_r620.json, logs\nav_stats_metro_cN.json, logs\gate_r620_cN.json, logs\score_metro_cN.json, logs\probe_r620_cN.json, logs\shelter_audit_metro_cN.json, shots\metro_cN\key66\run_wide.json, audit_shell.json}`；汇总 `reports\r620_metro_union_shell_stats.json`。

| 项 | metro_c1 | metro_c2 | metro_c3 |
|---|---|---|---|
| 生成参数 | seed 2011 / variant 0 / scale 1.00 / wide / predawn / tone-min 0.80 | seed 2012 / variant 1 / scale 1.04 / tall / predawn / tone-min 0.80 | seed 2013 / variant 2 / scale 1.08 / wide / predawn |
| VMF 大小 (B) | 4,721,616 | 4,667,769 | 4,746,475 |
| 正式 BSP (B) | **13,668,072** | **13,824,688** | **13,924,880** |
| BSP SHA256 | `4205820E…372A869B` | `84C599D1…2C1A9BE2` | `9984CA8B…F44B9DAD` |
| 注入相机 BSP (B) / NAV (B) | 13,685,390 / 1,005,913 | 13,841,999 / 956,425 | 13,942,160 / 1,162,279 |
| vbsp / vvis / vrad 秒 | 2 / 31 / 24 | 2 / 36 / 23 | 2 / 31 / 23 |
| clusters / portals | 4386 / 14123 | 4421 / 14479 | 4357 / 14079 |
| avgVisible / totalVisible / visDataBytes | 1403 / 6,154,290 / 3,142,265 | 1439 / 6,365,181 / 3,246,881 | 1486 / 6,474,594 / 3,131,020 |
| vrad degenerateFaces / parallelLines | 0 / 0 | 0 / 0 | 0 / 0 |
| 独立 NAV 主连通（areas / comps / outside） | **98.55%**（1590 / 9 / 23） | **98.13%**（1495 / 11 / 28） | **99.15%**（1651 / 10 / 14） |
| 并集壳省空腔 | 83.4% | 82.6% | 81.7% |
| 壳审计 pass / stray 点 / 非密封件 | true / 0 / 0 | true / 0 / 0 | true / 0 / 0 |
| 材质 主导 / 前三 / 种类 | 18.28% / 45.66% / 40 | 18.64% / 45.61% / 40 | 18.87% / 45.06% / 40 |
| corridor repeat 相邻 / 最大组 | 3.12% / 0.18%（112 组） | 2.88% / 0.17%（106 组） | 2.43% / 0.15%（101 组） |
| roof.flat | 0.00%（0 面 / 3,146,646 u²） | 0.00%（同左） | 0.00%（同左） |
| door_clear | 56.0u / 3 门 | 56.0u / 3 门 | 56.0u / 3 门 |
| fog end/farz / 短边 / maxdensity | 0.948 / 0.579 / 0.85 | 0.948 / 0.578 / 0.85 | 0.948 / 0.579 / 0.85 |
| brush_luma 零 / 面均亮 / 面数 | 6.0% / 160.2 / 11,258 | 5.7% / 156.6 / 11,313 | 6.0% / 161.4 / 11,262 |
| solids / dupPlanes / faces / maxCoord | 2669 / 0 / 16,110 / 5,430u | 2645 / 0 / 15,962 / 5,300u | 2687 / 0 / 16,214 / 5,493u |
| numportals | 14,123 | 14,479 | 14,079 |
| 门禁 `gate_r620_cN.json` | **100/100**（22 PASS+1 历史 NOT_MET+1 INFO） | **100/100**（同口径） | **100/100**（同口径） |
| 实拍 66 / ok / 黑屏 / 暗片 | 66 / 64 / 0 / 0 | 66 / 65 / 0 / 0 | 66 / 66 / 0 / 0 |
| 官方过曝 worst / 整组 mean / 最暗 | 18.16%（H2_01_b）/ 137.32 / 63.22 | 19.52%（H1_01_b）/ 136.46 / 68.83 | 16.77%（H1_01_b）/ 118.89 / 65.27 |
| 拍摄脚本诊断任一通道≥250 最差 | 28.00%（HUB_B3A_r） | 31.71%（HUB_B3A_r） | 19.84%（H2_01_b） |
| metro 探针 `checks_fail` / 总检查 | 0 / 14（全 PASS） | 0 / 14（全 PASS） | 0 / 14（全 PASS） |
| determinism.golden | match=3 mismatch=0 | match=3 mismatch=0 | match=3 mismatch=0 |

- 编译链：三关均 `vbsp rc=0`、`vvis -fast rc=0`、`vrad -both rc=0`，日志无 Error/FATAL/leaked；`gen\metro_cN.build.json` 与 `gen\patched\metro_cN.nav` 为最终构建对应版本。
- 独立 NAV：`tool\r511_make_navharness.ps1 -VbspRetries 6` → `tool\r511_navharness_run.ps1 -KeepLoose -WaitSeconds 280`，三关 `NAV_READY=True`、`NAVHARNESS_OK=True`、`ADDONS_RESTORED=9`；raw 与 patched NAV 均 1,005,913 / 956,425 / 1,162,279 B；`r494_nav_gate.py` 结果 `logs\nav_gate_r620.json` 记录 `comps>8` 严格口径历史 FAIL（9/11/10 > 8），按既定门禁口径只判主连通 ≥95%，三关 98.55% / 98.13% / 99.15% 全 PASS。
- 安全屋离线审计：`tool\r606_metro_shelter_audit.py` → `logs\shelter_audit_metro_cN.json`，安全屋内违规 prop 0、吊牌补光 0、站名灯箱 brush 0、遗留 `luggage_pile1` 0，四个 `pass_*` 全 true；实体总数 514 / 509 / 516，站名板总 12 / 11 / 11，列车 4/4/4，室内长椅 16 / 15 / 15，站厅杂件/行李 30 / 31 / 35，垃圾桶 16，家具仅 `garbage_can002.mdl`；安全屋中心 c1 start(-993.86,-1648.32) / end(4649.98,2998.99)，c2 (-1260.18,-1252.62)/(3131.41,4564.97)，c3 (-1386.09,-1059.98)/(4558.77,3137.06)。
- 探针计数摘录（`probe_r620_cN.json`）：`metro_wall_tile_a` 488、`_b` 354/344/344、`platform_floor` 171/164/165、`ceiling_panel` 64/72/64、`light_tube` 30/31/30、`tunnel_liner` 248/278/278、`tactile_yellow` 155/155/305、`metro_map` 20、`poster_a/b` 48/42、48/42、60/50、`entrance_a/b` 4/4、`window_glass` 640、`metro_sign_station_any` 48/44/44、`sign_direction_any` 41、`metro_line_any` 198/198/48、`subwaycar_mdl` 4、`exit_sign_mdl` 12、`prop_static` 28/28/31、`prop_dynamic` 95/94/92、`brush_solids` 2669/2645/2687、`max_coord` 5429.86/5300.41/5492.85、`door_clear_width` 56；14 项检查（M02/M05/M06/M07/M08/M09/M10/M12/M14/M16/M17/M20/M21/M22）全 PASS。
- 拍摄脚本本地诊断口径说明：`r526_shoot36.ps1` 的 `run_wide.json` 采用「mean≥25 且 p_dark≤0.85 且 p_any250≤0.25 且抢前台成功」判 ok，c1 标 `HUB_B1_左`、`HUB_B3A_右` 两张超 `p_any250`（ok=64）、c2 标 `HUB_B3A_右` 一张（ok=65）、c3 66/66 全 ok；官方 `shot_score.py` 与门禁为三通道过曝口径，三关 `shot.overexposed` 均 PASS（worst 18.16/19.52/16.77%），暗片 0。`r526` 本地 `gate.pass=False` 仅因该更严诊断阈值，已如实披露，未改阈值。

## 五、实拍机位复盘与最终 66 机位计划

- 计划文件：`D:\L4D2_Work\_r620_work\plans\metro_c1|c2|c3_plan66.json`，生成器 `make_plan66.py`；离线校验 `validate_plan66.py`（并集内、不在 world solid、同层道具近距、洞口禁区、安全屋 ±200+20 禁区，H3_03 例外）与 `check_plan_rays.py` / `raycast_cam.py`（VMF 凸刷四向射线净距）三关全部通过。
- 最终机位规则：`z_eye=-660`，`z1=-364 / z2=-544 / z3=-724`，`dy=190`；`H1_01=(h0x-0.50h0w, h0y+150, z_eye)`；`H2_01=(h1x-0.50h1w, h1y-150, z_eye)`；`H2_02=(h1x+0.50h1w, h1y+150, z_eye)`；`H2_03=t2`（隧道拐点）；`HUB_B1=(h2x-0.50h2w, h2y+0.45h2d, z1+64)`；`HUB_B2=(h2x+0.20h2w, h2y-190, z2+64)`；`HUB_B3A=(h2x+0.65h2w, h2y-150, z_eye)`；`HUB_B3B=(h2x+0.25h2w, h2y-dy, z_eye)`；`H3_01=(h3x-0.50h3w, h3y+150, z_eye)`；`H3_02=t3`；`H3_03=(er, zF+84)`（终点安全屋）；方向 f/l/b/r/u/d 使用 pitch 4/4/4/4/60/-60、yaw 0/90/180/270/0/0、fov 75（Source 约定 u 拍地面、d 拍天花）。
- 迭代摘要：首版/二版/三版 c1 侦察分别暴露 H1_01 后向 44.28% 过曝（设备墙 68u）、0.62HD 站台点多向柱体贴脸、H2_01 后向贴墙、H2_02 距 `luggage4` 39u、HUB_B3A 左向巨大蓝椅近景、HUB_B2 旧点距 B2 内部墙 17–68u 等硬伤，均以射线净距 + 同层道具净距替换，旧计划图归档不删；最终三关四向射线净距站厅/枢纽 178–533u，隧道拐点 120u（隧道半宽正常），安全屋 184u 属内墙正常。
- 最终实拍坐标（c1 / c2 / c3）与预览拼板：`D:\L4D2_Work\_r620_work\preview\metro_cN\key66\s1..s6.jpg`；66 图在 `shots\metro_cN\key66\`。

## 六、实拍与目检

- 实拍包装：`D:\L4D2_Work\_r620_work\shoot_r620_one.ps1`（`mk_chain36.py --base 正式BSP --plan plan66 --no-disable --markers` 注入 66 站 pvc 定时链 → `r512_nav_patch_bspsize.mjs` 对齐相机 NAV → 安装到游戏 maps → `r526_shoot36.ps1 -ExpectShots 66` → 拍摄后移出松散 metro 文件并核对正式 BSP SHA 未变）。三关正式 BSP 拍摄前后均未改动（c2 SHA `84C599D1…`、c3 `9984CA8B…` 核验一致；c1 同）。
- c1（`metro_c1`）：66/66 已拍，r526 本地判废 2 张（`HUB_B1_左`、`HUB_B3A_右` p_any250 越线），官方三通道 0 暗片、worst 18.16%；6 张拼板 `s1..s6` 全部 Read：H1_01 前向左侧混凝土柱约占 1/4 宽但右侧列车/白瓷砖柱/蓝牌可读，左向柱+人民广场牌+橙色售票机，后向白瓷砖墙+线路图+长椅；H2_01 前向双柱/橙墙/线路图，左开阔站厅，后白瓷砖墙+线路图，右橙机+白墙；H2_02 前向站台/长椅/橙机、左向「滨江大道」双牌、后白瓷砖+蓝牌、右开阔站台+长椅；H2_03 隧道转角两向走廊、两向混凝土墙正常；HUB_B1 前向地下街+「站台」蓝牌+白瓷砖圆柱，左/右地下街+长椅/商铺，后线路图+长椅；HUB_B2 前向大厅空场+长椅+出口/站台蓝牌，左出口/站台双牌+橙机+门+长椅，后白瓷砖墙/柱+蓝牌，右发车信息板+圆柱；HUB_B3A 前左楼梯/右白瓷砖柱+站台，后开阔站台+右侧列车+蓝牌，左/右白瓷砖柱+站台（旧蓝椅近景消失）；HUB_B3B 前白瓷砖圆柱+出口门、左列车近景+混凝土座椅、后站台+列车右+蓝牌、右白瓷砖墙+出口楼梯；H3_01 六向（前左柱+右列车、左蓝牌「火车站」+白瓷砖柱、后白瓷砖墙+线路图+长椅、右列车+蓝牌、上地面/下天花）；H3_02 隧道；H3_03 六向白瓷砖净墙；无黑屏/白线框/穿帮/漏天。
- c2（`metro_c2`）：66/66 已拍，`run_wide` ok=65（`HUB_B3A_右` 诊断 31.71%，官方 worst 19.52% `H1_01_b`），黑屏 0/暗片 0；6 张拼板全部 Read：H1_01 前向柱+右列车、左雨棚/柱/橙机、后白瓷砖+线路图、右列车（列车门窗/站名牌清晰）；H2_01/H2_02/H3_01 站台长椅/线路图/蓝牌齐全，H2_03 与 H3_02 隧道转角走廊+混凝土衬砌正常；HUB_B1 大厅白瓷砖圆柱+闸机+木椅+导向牌，HUB_B2 大厅蓝牌/出口/站台/线路图/木椅，HUB_B3A 站台+列车+楼梯+白瓷砖柱，HUB_B3B 列车+站台+出口门；H3_03 六向白瓷砖净墙；无黑屏/过曝白屏/漏天/穿帮。
- c3（`metro_c3`）：66/66 已拍且本地判废 0（ok=66、pass=true），官方 worst 16.77% `H1_01_b`、整组 mean 118.89、最暗 65.27；6 张拼板全部 Read：三站厅（H1_01/H2_01/H2_02/H3_01）白瓷砖柱/线路图/蓝牌/长椅/列车/售票机齐全，冷白 predawn 色调一致；H2_03/H3_02 两处 L 隧道转角纵深感正常、衬砌无漏光；HUB_B1/B2 大厅开阔、导向牌与出口标识可读，HUB_B3A/B3B 站台+列车+楼梯正常；H3_03 终点安全屋六向白瓷砖净墙；无黑屏/穿帮/漏天/遮挡。
- 三关共 18 张拼板均由主代理逐张 `Read` 目检，构图可读、无黑屏/白线框/近景穿帮；H1_01 前向与 H3_01 前向仍有站台混凝土方柱入镜（离线射线净距 ≥394u，属站台真实柱体，不挡主景），已记录不阻断验收。

## 七、图片、进程与工作区清理

- 本轮新增最终证据图片：三关 `shots\metro_cN\key66\` 66×3 + `preview\metro_cN\key66\` 6×3 = **216 张**。
- 归档未删除（`Move-Item` 至 `D:\L4D2_Work\_archive_pre_r620\`）：
  - 旧轮证据 `_r608_metro_c1`（72 张）、`_r619_city_mat`（193 张）；
  - c1 迭代诊断 `shots\metro_c1\planv1_diag`（66）、`planv2_diag`（24）、`planv3_diag`（43）、`diag_focusfail_2255`（11）、`preview\metro_c1\planv1_diag`（6）、`logs\diag_*.jpg`（8）；合计 158 张。
- 活动图片盘点（脚本统计 `D:\L4D2_Work\_r6*` 排除 `_archive*`）：R620 最终 216 张（`_r620_work` 仅 key66 66×3 + preview 6×3 保留）+ `_r619_island_mat` 231 张 = **实点 447 ≤ 500**（已复核）。
- 进程/游戏目录：三关实拍后 `left4dead2` 进程 0、`vbsp/vvis/vrad` 0；游戏 `left4dead2\maps` 无 `metro_c*` 松散残留（由 wrapper 移入 `game_maps_archive`），`console.log` 已归档到 `_r620_work\logs\console_after_*`；Steam 截图目录无新增污染。

## 八、剩余队列

- R620 完成后下一项 **R621**：迷宫网格增加 L/十字/回字轮廓蒙版。
- 其后 **R622** 桥类两岸背景块收窄并测量桥轴/包围盒占比；**R623** 海岛加海湾/岬角有机轮廓、灯塔锁岬角并实拍三关；**R624** 18 图统一重建→编译→NAV→门禁→实拍→VPK 全量回归。
- Q5 未收口项仍挂账：metro M26 第二废车厢/第二组真锁钥（R603 评估裁定不硬塞）、`env_cubemap` 主线接入、最终 VPK/战役重打（R619-VPK 仅 city 三图）、Q6 216 全量实拍；GitHub 推送/隐私清洗未到时机（本地提交不 push）。