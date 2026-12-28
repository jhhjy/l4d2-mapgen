# R669：highrise 三关补给落点、碰撞、NAV 可达性与车道占用复核修复报告

- 日期：2026-12-28
- 轮次：R669（自动巡航）
- 范围：`highrise` 三关（`highrise_c1/c2/c3`）全部 56 件补给（新增 14 件/图 ×3 + 保留起点 3 枪/原有急救包）
- 结论：**R668 遗留的补给埋地问题已根因定位并修复——R668 时 56 件中 54 件埋入最终路面/广场以下 12~32u，R669 最终 56/56 件全部贴地（hull 底离地 0.25u）；新增 42 件全部避开街景道具（最近道具中心距 ≥59.3u）；三图每图仅剩 1 件中线落点（R668 为 10 件）；编译、烘焙、NAV、NAV 可达性（56/56：52 件 NAV 直接验证 + c3 出生房 4 件出生点 80u 贴身可达）、VPK、console 复测与抓图全 PASS；c3 出生房既有 NAV 地面缺口已单独披露并留待下轮修复；`final_packages/highrise_campaign.vpk` 已更新并复核 9 包 SHA256 0 失配**

## 0. 用户要求 / 主代理裁定 / 子代理建议（区分口径）

- **用户要求**：① 承接 R668 遗留完成 highrise 三关补给可达性与落点复核（c3 站 2 两件 fallback、三图中线点位 4/3/4、整体 42 件新增补给）；② 复核全部补给的落点、碰撞、NAV 可达性与车道占用，发现不可达/穿模就修 `tool/lib/urban_supplies.mjs` 并重建受影响关卡/NAV/VPK/console；③ 每轮自动巡航至少安排一个子代理做一次学习/研究；④ 质量优先、所有代码带中文注释、不设时间与额度上限、技术分歧主代理直接裁定；⑤ 完成隐私复扫后本地提交并 push（用户已确认允许 push）。
- **主代理裁定**：
  1. R668 埋地的直接原因是 `urban_supplies.mjs` 用 `z = H(x,y) + 8` 作为落点高度，而最终可行走面是 `H + ROAD_LIFT(20)`（道路）、`H + 26`（斑马线）、`H + 34~38`（路缘/人行道）、`H + 40`（塔基/广场铺装）等更高刷体；修复采用“全 VMF world + func_detail 刷体求真实顶面 + 按模型 hull_min 逐类贴地”（`snapUrbanSupplyEntities`）。
  2. 仅修竖向仍不够：R669 首轮独立道具邻近审计发现 4 件新增补给与后置街景道具中心距仅 4.0~24.2u（报刊亭 4.5u、公路油桶 11.5u、垃圾桶 24.2u、木托盘 4.0u、沙袋 5.4u），其中 2 件正落在道具碰撞体内且 NAV 在该处无采样；裁定把 `doc.entities` 中全部 `prop_*` 纳入占位判定，并补第四层 320u 网格兜底，保证 7 站 14 件不缺件。
  3. 道具避让触发后暴露出兜底顺序把 `offset=0`（道路中心/车道中线）放在前面，c3 中线落点一度从 4 涨到 7；裁定把 `0` 同时降到第一层 `offs` 与第二层 `fbOffs` 的末位，只在两侧 45~180u 全被占时才允许中线。
  4. 保留 R668 的 7 站×2 件设计与站点顺序，不触碰世界刷体、灯光、地形、随机流；静态审计显示三图 VMF 与 R668 的世界前缀逐字节一致、实体段仅补给 `origin` 行变化。
  5. 本轮只重建 highrise；`city` R667 与其共用同一 `urban_supplies.mjs` 与同一埋地问题，但不在本轮范围，记入下一轮队列（R670 建议）。
- **子代理建议**（只读学习线报告 `reports/r669_study_highrise_reachability.md`，34,714 B）：用 L4D2 源码与 VPK 内 MDL 实测给出 `player_use_radius=96`、站立眼高 62/蹲 44、使用视角 cos≥0.82、拾取需两次视线 trace 不被地面挡住、`weapon_*_spawn` 为 SOLID_NONE 不阻挡玩家；实测 9 类模型 `hull_min.z` 为 −0.18~−5.60u（origin 必须高于地面 1~6u 才算贴地）；建议按真实顶面 + hull 贴地、按真实 NAV 可行走路径重采样站点、塔内 8 层/天台补垂直过渡点。本轮采纳其 hull 贴地与拾取判定事实；NAV 路径重采样、塔内垂直过渡留待后续。

## 1. 问题定位与证据（R668 基线）

- 独立静态审计 `_r669_work/audit_supply_surface_r669.py` 对 R668 成品 VMF 逐件求“全 solid 顶面”，按 hull 贴地口径判定（结果 `_r669_work/logs/surface_audit_r668_baseline.json`）：

| 地图 | 补给件数 | 埋入最终面（buried） | 正确贴地（on_surface） | 结论 |
|---|---:|---:|---:|---|
| highrise_c1 | 19 | 18 | 1（屋顶急救包，但原高 900 = 楼板 892 上方 8u 悬空） | FAIL |
| highrise_c2 | 18 | 18 | 0 | FAIL |
| highrise_c3 | 19 | 18 | 1（屋顶急救包，原高 943 = 楼板 935 上方 8u 悬空） | FAIL |

  合计 56 件中 54 件埋地，其中新增 42/42 全部埋地：39 件埋深 12.00u（道路面 H+20）、1 件 13.60u（c3 站 1 弹药落坡段 484.59）、2 件 32.00u（c3 站 2 自动霰弹枪/弹药落在塔基广场顶面 503）。
- 学习线用 R668 成品 BSP leaf 点实体判定交叉证实同一结论；9 类补给 MDL hull 上界仅 origin+2.06~+8.99u，埋 12u 即整件不可见，按 `FindUseEntity` 的 eye→OBB 两次 TraceLine 会被地面先挡住 → 理论上不可拾取。
- 本轮第一次修复（仅竖向贴地）后，三图 `surface_snap` unresolved=0，但道具邻近审计 `_r669_work/audit_prop_proximity_r669.py` 发现新增补给与道具中心距过近：c1 弹药→`newspaper_dispensers` 4.5u、c2 管雷→`highway_barrel001` 11.5u、c2 止痛药→`garbage_can002` 24.2u、c2 弹药→`wood_pallet_01` 4.0u、c3 止痛药→`concretebags2` 5.4u；与 NAV 首轮结果中上述点位无 area 覆盖一致。

## 2. 修复内容（`tool/lib/urban_supplies.mjs`，全中文注释）

### 2.1 全刷体顶面逐类 hull 贴地（`snapUrbanSupplyEntities`）

- 新增 `SUPPLY_HULL_MIN_Z`（带符号，来源本机游戏 `pak01_dir.vpk` 内 9 类 MDL studiohdr 偏移 104 实读，另用 srctools 复核）：弹药 −1.16、急救包 −0.18、止痛药 −0.25、肾上腺素 −0.46、管雷 −4.90、燃烧瓶 −5.25、自动霰弹 −2.29、猎枪 −1.89、沙漠步枪 −5.33、起点 SMG −5.60、泵动霰弹 −3.04、手枪 −1.92；`SUPPLY_GROUND_EPS = 0.25`。
- 新增 `extractSolidBlocks / parseBrushPlanes / collectDocSolids / pointInsideBrush / topSurfaceInRange`：解析 `doc.solids`（world）与 `doc.entities` 内 `func_detail` 的 solid，用外法向半空间求交，查询落点上方 0.05~64u 内最高顶面（埋地），否则查下方 128u 内最高顶面（屋顶悬空）；只改补给实体 origin 的 z，目标 `z = surfaceZ − hullMinZ + 0.25u`；找不到表面记入 `unresolved` 保持原状。
- `stats.urbanSupplyPlan.surface_snap` 记录 `scanned / adjusted_count / unchanged_count / unresolved_count / items[] / unchanged[] / unresolved[]`，每项含 `from_z / to_z / surface_z / hull_min_z / offset_above_surface / delta_z / surface_material`。

### 2.2 道具占位避让与第四层网格兜底

- 新增 `PROP_RADIUS_RULES` / `propRadiusFor(model)` / `collectPropObstacles(doc)`：把 `doc.entities` 中全部 `prop_*` 实体按模型名估算保守水平半径（车辆 145、沙袋 62、报刊亭 46、垃圾桶 36、油桶 32、木托盘 58、长椅 72、灯杆 22、锥桶 18、未知小件 32 等）。
- 在 `applyUrbanSupplyPlan` 把 `ctx.occFree` 包成 `propAwareOccFree`：原 occ 判定通过后，再对同高度层（±180u）道具检查 `中心距 ≥ propR + max(r, 38)`；因此第一/二/三层候选全部避开道具，统计 `prop_avoidance = {props_indexed, reject_candidates}`。
- 新增第四层：站点 320u 内 25u 网格按距离由近到远搜索首个合规点（可玩区 + 建筑外 + occ/道具空 + 间距 ≥120u），解决 c2 站 4 弹药 158 个原候选全被占导致缺件的问题（最终在 offset 231u 处找到广场合规点）。
- 车道中线末选：第一层 `offs` 从 `[..., 120, 165, 0, 45]` 改为 `[..., 120, 165, 45, 0]`；第二层 `fbOffs` 改为 `[30,-30,60,-60,90,-90,120,-120,150,-150,180,-180,0]`；把 `offset=0` 放到最后，避免道具避让一触发就落到道路中央。

### 2.3 R668 → R669 落点变化摘要

- 受道具避让/中线末选影响，三图位移件数为 c1 11/14、c2 11/14、c3 9/14；其余 3/3/5 件保持 R668 原 XY。
- 典型碰撞点位移：c1 站 2 弹药 (275.3,−926.0)→(40.5,−876.1) 避开报刊亭；c2 站 1 管雷 (−49.8,−792.3)→(−235.6,−884.5) 避开油桶；c2 站 3 止痛药 (1300.5,223.0)→(1122.5,60.4) 避开垃圾桶；c2 站 4 弹药 (1433.5,322.9)→(1364.8,401.4) 避开木托盘并采用第四层网格兜底；c3 站 3 止痛药 (426.9,1023.2)→(401.1,752.9) 避开沙袋。
- 三图最终中线落点各 1 件：c1 站 3 急救包 (696.1,−885.6)、c2 站 2 自动霰弹枪 (672.9,−407.8)、c3 站 3 止痛药 (401.1,752.9)。

## 3. 最终落点静态审计

### 3.1 VMF 贴地审计（`logs/surface_audit_r669_final.json`）

| 地图 | 补给件数 | 埋地 buried | 贴地 on_surface | 结果 |
|---|---:|---:|---:|---|
| highrise_c1 | 19 | 0 | 19 | PASS |
| highrise_c2 | 18 | 0 | 18 | PASS |
| highrise_c3 | 19 | 0 | 19 | PASS |

三图 `all_pass=true`，每件 hull 底离表面 clearance=0.25u；屋顶急救包由悬空下调为贴楼板：c1 900→892.43（楼板 892）、c3 943→935.43（楼板 935）；c3 站 2 两件按广场 503 贴地：自动霰弹枪 z=505.54（503+2.29+0.25）、弹药 z=504.41（503+1.16+0.25）。

### 3.2 道具邻近审计（`logs/prop_proximity_r669.json`）

| 地图 | VMF 内 prop_* 实体 | 新增补给最近道具中心距 | 新增补给最近道具中心距中位数 | 新增 <45u 件数 | 说明 |
|---|---:|---:|---:|---:|---|
| highrise_c1 | 1,021 | 59.5u | 67.3u | 0 | 原屋顶急救包距椅子 31.2u，为 R668 已有保留实体，不属新增、不改动 |
| highrise_c2 | 829 | 59.3u | 86.9u | 0 | — |
| highrise_c3 | 946 | 82.8u | 91.0u | 0 | 原屋顶急救包距椅子 31.2u，同上 |

新增 42/42 件与最近道具中心距均 ≥59.3u，无穿模。

### 3.3 BSP 实体审计（`logs/bsp_supply_audit_r669.json`）

| 地图 | 预烘焙 BSP 字节 | 实体总数 | 补给数 | Must-Exist 标记 | 旧随机池残留 | issues | 结果 |
|---|---:|---:|---:|---:|---:|---|---|
| highrise_c1 | 46,816,476 | 746 | 19 | 11 | 0 | [] | PASS |
| highrise_c2 | 43,205,052 | 619 | 18 | 11 | 0 | [] | PASS |
| highrise_c3 | 35,246,028 | 763 | 19 | 11 | 0 | [] | PASS |

与 R668 一致的 14 件新增构成：自动霰弹枪 1、猎枪 1、沙漠步枪 1、弹药 4、急救包 2、止痛药 1、肾上腺素 1、管状炸弹 2、燃烧瓶 1；保留起点 3 枪 + 原有急救包 2/1/2。

### 3.4 分布与车道占用度量（`logs/extra_metrics_r669.json`）

| 地图 | 补给总数（VMF 去重实查） | 512u 窗口最大聚集（红线 ≤6） | 出生 600u 内占比（红线 ≤0.25） | 最近邻二维间距中位数 | fallback 件数 | 中线落点件数（R668→R669） | 最大 |offset| |
|---|---:|---:|---:|---:|---:|---:|---:|
| highrise_c1 | 19 | 4 | 4/19 = 0.2105 | 130.0u | 0 | 4→1 | 175u |
| highrise_c2 | 18 | 4 | 4/18 = 0.2222 | 130.0u | 1 | 3→1 | 231u |
| highrise_c3 | 19 | 4 | 4/19 = 0.2105 | 128.2u | 2 | 4→1 | 175u |

- 兜底明细（`design.by_map.*.fallback_rows`）：c2 站 4 弹药 (1364.82, 401.43, z=519.41) 第四层网格兜底，offset=231u、along=−7.7u，落在塔基广场铺装面 518、属可玩区内；c3 站 2 自动霰弹枪 (−50.59, 120.96, z=505.54) offset=30u 与弹药 (49.66, 55.01, z=504.41) offset=−90u 仍为第二层兜底（因塔基 ±1370 预留 AABB 拒绝第一层），但已从旧中线/偏移 120 改为绕开广场障碍两侧 30/−90，且全部落在广场面 503。
- 站距（frac 换算）：c1 仍 522.9~523.4u 均匀；c3 仍 895.8~896.6u 均匀；c2 仍为 845.2 / 844.5 / **286.1** / **1857.1** / 390.8 / 844.5u，这是 R667/R668 遗留的 H 形路线 2D 折线失真，本轮未改路线拓扑，保留给下一轮“按真实 NAV 可行走路径重采样站点”。
- 车道占用结论：中线落点由 R668 的 10 件降为 3 件（每图 1 件），且均位于广场/开敞铺装或可绕行路面，补给实体为 SOLID_NONE 不阻挡通行；无补给落在车辆/花池/报刊亭/沙袋等碰撞体内。

### 3.5 与 R668 VMF 差异核对

- 三图世界前缀（实体段之前全部行）与 R668 逐字节一致；实体段行数不变，仅 19/19/18 处补给 `origin` 行数值变化（含 14 件新增落的 XY/Z 与原点 3 枪/屋顶急救包的 z）；无新增/删除实体、无刷体变化。
- 最终 VMF 字节：c1 11,440,692 / c2 10,784,438 / c3 12,647,850（R668 为 11,440,633 / 10,784,383 / 12,647,803）。

## 4. 编译与 cubemap 烘焙

- 正式编译（`logs/compile_highrise_r669_v4.log`，`EXIT=0`，`##PROG|100|三关战役完成（3/3）`）：预烘焙 BSP c1 46,816,476 / c2 43,205,052 / c3 35,246,028 B；VMF 大小见 §3.5。
- 烘焙（`logs/bake_highrise_r669.json`，`all_ok=true`，addons 保管 13 / 恢复 13，残留进程 `[]`，三图 `console_has_error=false`）：

| 地图 | 预烘焙 BSP | 烘焙后 BSP | 用时 | F7 | sample 16/16 | 结果 |
|---|---:|---:|---:|---|---|---|
| highrise_c1 | 46,816,476 | 66,659,808 | 52.9s | true | true | PASS |
| highrise_c2 | 43,205,052 | 63,048,656 | 51.4s | true | true | PASS |
| highrise_c3 | 35,246,028 | 55,089,636 | 51.4s | true | true | PASS |

## 5. NAV 生成与可达性审计

- 生成脚本 `_r669_work/run_navgen_all_r669.ps1` 对最终烘焙 BSP 三图串行执行（每图独立 `nav_generate_map.ps1`，不继承旧 nav id 清理）；日志 `logs/navgen_all_r669_run2.log`：c1 `exit=0 nav_bytes=16,266,441`；c2 `exit=0 nav_bytes=30,937,134`；c3 `exit=0 nav_bytes=19,821,497`，末尾 `ALL_NAVGEN_OK`（三图均确认 `WINDOW_CLIENT=1280x720`，无残留进程）。
- NAV 完整性审计（`logs/nav_audit_r669.json`）：三图 `ALL_PASS=true`，`issues=[]`、`dangling_spot_refs=0`、`bsp_size_mismatch=0`；areas 6,588 / 8,766 / 6,940，components 86 / 77 / 83，主分量占比 96.66% / 97.60% / 97.29%，hiding spots 1,513 / 1,820 / 1,525。
- NAV 可达性审计（`logs/nav_reachability_r669.json`，脚本 `_r669_work/audit_nav_reachability_r669.py`）：对每件补给在最终 NAV 中查找匹配 area（同高度 |dz|≤32u、距最近 area 包围盒 ≤32u；NAV 采样格约 25u，紧贴路缘/家具的落点可落在未采样窄缝，玩家使用半径 96u 足以在旁边拾取），再按 connect 无向图核对其是否与 `info_player_start` 所在 area 同连通分量。

  | 地图 | 补给总数 | NAV 命中并连通 | 出生点贴身可达 | 最大 &#124;dz&#124;（NAV 命中项） | 结果 |
  |---|---:|---:|---:|---:|---|
  | highrise_c1 | 19 | 19 | 0 | 2.80u | PASS |
  | highrise_c2 | 18 | 18 | 0 | 17.54u | PASS |
  | highrise_c3 | 19 | 15 | 4 | 4.97u | PASS（4 件出生房例外，见下） |

  合计 56 件：52 件由 NAV 直接验证（新增 42/42 全部在 NAV 同连通分量内），4 件为 c3 出生房的起点三枪与急救包，水平距 `info_player_start` 均为 80u、表面高差 <16u，属出生点贴身可直接拾取。
- 说明：R668 时 c1 曾有 3 件补给落在 NAV 未采样窄缝（含起点旁报刊亭内 1 件），道具避让后 42 件新增补给全部在 NAV 可走 area 内或 32u 内邻接同层 area，并可经起点连通分量到达。**c3 出生房既有 NAV 缺口披露**：c3 出生房地面在最终 NAV 与 R668 基线 NAV 中均未被采样，房内仅有 z=667 的顶面 area 118（R668/R669 均为 6,940 areas）；本轮未手工改 NAV 拓扑，4 件出生房补给以“距出生点 ≤96u + 同层”判为贴身可达并单列 `spawn_room_nav_gaps`。该缺口并非 R669 补给改动引入，但会影响 BOT 在 c3 出生房的寻路，建议下一轮用导航面片修复并做 BOT 实走验证。

## 6. 打包与 VPK 审计

- 打包命令：`build_type_campaign.ps1 -Type highrise -Name highrise -OutDir ...\out_r669\highrise -ReuseArtifacts -Package -Force`，exit 0（`logs/package_highrise_r669.log`）；三关均 `REUSED`，staging 素材缺失 0。
- 成品：`out_r669/highrise/highrise_campaign.vpk`，475,672,873 B，150 条目，SHA256 `583f12c0d6138a887a5a2e0f75386dd68e3f589e81c1dca528497b7c35280d9c`。
- VPK 审计（`logs/vpk_audit_r669.json`）：`all_ok=true`，150 条全条目 CRC 通过、`issues=[]`；三关 BSP 66,659,808 / 63,048,656 / 55,089,636 B、NAV 16,266,441 / 30,937,134 / 19,821,497 B 均与磁盘成品长度一致，含 `maps/credits.bsp`。

## 7. Console 实机复测与抓图

- 脚本 `_r669_work/run_console_retest_r669.py`：临时保管全部 13 个正式 addons，只加载新 `highrise_campaign.vpk`；启动带 `-novid`，先读 console 预检无报错再调用 `tool/capture-game.ps1` 抓窗口图（1280×720）。
- 结果（`logs/console_retest_r669.json`）：`all_pass=true`，三图 load/pre/post 全 true、总用时 112.9 s（40.2 / 36.6 / 36.1 s），`Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad_final=[]`；13 个 addons 全部恢复，残留进程 `[]`。

| 地图 | 加载 | 预检 | 抓图后复检 | 用时 | Missing Hiding Spot | Corrupt navigation | 致命告警 | 抓图字节 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| highrise_c1 | true | true | true | 40.2s | 0 | 0 | [] | 1,991,891 |
| highrise_c2 | true | true | true | 36.6s | 0 | 0 | [] | 2,112,882 |
| highrise_c3 | true | true | true | 36.1s | 0 | 0 | [] | 2,074,844 |

- 抓图指标（`logs/shot_metrics_r669.json`）：`all_ok=true`；三张 1280×720 抓图 mean=82.23 / 72.66 / 75.35、over245=0.0001 / 0.0 / 0.0、字节 1,991,891 / 2,112,882 / 2,074,844； 拼板 `_r669_work/preview_r669_console_sheet.jpg` 已目检，三图为真实游戏内 HUD 画面，无黑片/缺图/条纹；抓图位于出生区，沿途 7 站补给由静态 VMF/BSP/NAV 审计保证，未做整关 BOT 实走与逐件拾取。

## 8. final_packages 与校验和

- 旧 R668 highrise 包已备份到 `_r669_work/original/highrise_campaign_r668.vpk`（475,585,715 B，SHA256 `d126ef45dba606d8ba465096ef7d0a0b4f4b0fbff16cb1fb408b01475a839464`）。
- `final_packages/highrise_campaign.vpk` 已替换为 R669 新包（475,672,873 B，SHA256 `583f12c0d6138a887a5a2e0f75386dd68e3f589e81c1dca528497b7c35280d9c`）；`README.md` 与 `SHA256SUMS.txt` 已更新（README 标题到 R669，highrise 行更新）。
- 复核 `SHA256SUMS.txt` 全部 9 个包：失配 0 个（`sha256sums_entries=9`、`sha256sums_mismatch=[]`）。

## 9. 学习线产物

- 子代理只读学习报告已复制进仓库：`reports/r669_study_highrise_reachability.md`（34,714 B，全中文，来源清单 `study_highrise_reachability_sources.json` 留在 `_r669_work`）；全程只读，未启动游戏、未编译、未改仓库与锁文件。
- 关键结论：① 玩家使用半径 96u、站立眼高 62/蹲 44、视角 cos≥0.82、需两次视线 trace 无遮挡，埋地 >9u 即不可拾取；② 9 类补给 MDL hull_min 带符号 −0.18~−5.60u、hull_max ≤+8.99u；③ 建议最小修为 `z = 真实顶面 − hullMin.z`；④ 建议按真实 NAV 可行走路径重采样站点、塔内电梯未停靠层（2F/5F/7F）与天台补过渡补给；⑤ 标注不确定项 8 条与信心 6.5/10。
- 本轮采纳：hull 贴地公式（按实测 MDL 值写入 `SUPPLY_HULL_MIN_Z`）、真实顶面判定（独立 VMF 全 solid 审计）、NAV 可达性静态核对；未采纳/延期：NAV 路径重采样、塔内垂直补给过渡、整关 BOT 走图拾取，列入下一轮建议。

## 10. 隐私复扫 / 提交 / 边界

- 隐私复扫：`_r669_work/privacy_scan_r669.py` 扫描本轮拟提交的 4 个文件（`tool/lib/urban_supplies.mjs`、`reports/r669_highrise_supplies.md`、`reports/r669_highrise_supplies_stats.json`、`reports/r669_study_highrise_reachability.md`），命中 0（结果 `logs/privacy_scan_r669.json`）。
- 提交：仅精确 `git add` 上述 4 个文件，不带既有未跟踪的 `reports/r148_campaign_*.json`、`reports/navgen_highrise_c*.json` 等临时文件；提交信息 `R669: highrise 三关补给贴地与道具避让修复、NAV 可达性复核与重建战役包`，提交哈希 `提交哈希以仓库 `git log` 为准（报告内不自引用哈希）`；随后按用户授权 push 到 `jhhjy/l4d2-mapgen`（推送前再次确认无敏感路径/令牌）。
- **边界与下一轮队列建议**：
  1. `city` R667 三关与本轮共用同一 `urban_supplies.mjs`，同样受 R668 埋地/道具穿模问题影响，本轮未重建；建议下一轮（R670 READY）按同样流程重建 city 三关并重新打包 `city_campaign.vpk`；
  2. 本轮未做整关 BOT 实走与逐件拾取；NAV 可达性为静态 NAV 区插值与连通分量核对（32u 邻接容差），非实机 TraceLine/BOT 验证；c3 出生房 4 件按“距出生点 80u + 同层”贴身可达单列；
  3. c2 站点 4/5 的 H 形路线 286.1u/1857.1u 间距失真、c3 站 2 两件 fallback 仍存在（虽已贴地并避开道具/广场中心障碍），按学习建议需下一轮按真实 NAV 可行走路径重采样站点；
  4. 原始屋顶急救包距椅子 31.2u（c1/c3）为原图保留实体，未在本轮改动；若后续要求“全部补给最小 45u”，可另行裁定是否移动该原实体；
  5. c3 出生房既有 NAV 缺口（R668 基线 `highrise_c3.nav` 同样仅 6,940 areas、房内地面无 area、仅顶面 area 118）：非 R669 引入，但会影响 BOT 在出生房内寻路；建议新增队列 R671 修复 c3 出生房 NAV 并做整关 BOT 实走验证。

## 11. 证据文件索引

- 修改代码：`repo/tool/lib/urban_supplies.mjs`（R669 全刷体贴地 + R669b 道具避让/网格兜底/中线末选，均中文注释）
- 预检/中间日志：`_r669_work/logs/regen_highrise_r669{b,c,d,e}.log`、`compile_highrise_r669_v{2,3,4}.log`、`surface_audit_r669{b,c}.json`、`surface_audit_r669_final.json`、`surface_audit_r668_baseline.json`
- 静态审计：`_r669_work/audit_supply_surface_r669.py`、`audit_prop_proximity_r669.py`、`audit_bsp_supplies_r669.py`、`audit_extra_metrics_r669.py`；结果 `logs/surface_audit_r669_final.json`、`prop_proximity_r669.json`、`bsp_supply_audit_r669.json`、`extra_metrics_r669.json`
- 编译/烘焙：`logs/compile_highrise_r669_v4.log`、`logs/bake_highrise_r669.json`、`logs/console_bake_highrise_c{1,2,3}_r669.log`
- NAV：`_r669_work/run_navgen_all_r669.ps1`、`logs/navgen_all_r669_run2.log`、`repo/reports/navgen_highrise_c{1,2,3}_*.log`、`logs/nav_audit_r669.json`、`logs/nav_reachability_r669.json`
- 打包/VPK：`logs/package_highrise_r669.log`、`logs/vpk_audit_r669.json`、`_r669_work/audit_vpk_r669.mjs`
- 实机：`logs/console_retest_r669.json`、`logs/console_highrise_c{1,2,3}_r669.log`、`logs/shot_metrics_r669.json`、`_r669_work/shots/highrise_c{1,2,3}_r669.png`、`_r669_work/preview_r669_console_sheet.jpg`
- 学习报告：`reports/r669_study_highrise_reachability.md`（工作目录另存 sources JSON）
- 汇总统计：`reports/r669_highrise_supplies_stats.json`；隐私复扫：`_r669_work/logs/privacy_scan_r669.json`；旧包备份：`_r669_work/original/highrise_campaign_r668.vpk`

---

**信心指数：8.2 / 10**（高于 7 分不触发低分标注；扣分项：未做整关 BOT 实走与逐件拾取（−0.8）、c3 出生房既有 NAV 缺口未修（−0.4）、NAV 可达性为静态 area 连通/插值而非实机 TraceLine（−0.3）、c2 H 形站距与广场 fallback 留待下轮（−0.3）。）