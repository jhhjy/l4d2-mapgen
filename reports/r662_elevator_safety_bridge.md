# R662：修复 `r458_elevator_fixer.py` 自检失败并补齐 metro 三图安全屋地板 NAV 桥接

- 日期：2026-12-28（本机 Windows 环境；工程、临时目录与重型产物均在 D 盘）
- 范围：`metro_c1` / `metro_c2` / `metro_c3` 三关（故障复现与根因定位 → 电梯固化器整体式只读校验与门槛几何 → 安全屋 24u 落差自适应桥接 → 冷生成/回归/静态探针 → 编译 → NAV 重建与覆盖 → VPK 打包与修复公共库 → console 复测 → 30 张实拍 → M25 电梯实机乘梯 → 报告与本地提交）
- 交付状态：**R662 全部验收通过，仅本地提交，不 push GitHub**；用户已授权质量优先、技术问题由主代理直接裁定。
- 需求来源：R661 收口继承的两项边界——① `tool/r458_elevator_fixer.py` 自检 exit=1，电梯门保持基线未固化；② metro 三图出生安全屋与 c2 终点安全屋 24u 地板落差在 raw NAV 中为孤岛，裁剪后离开主连通块。队列原文见 `autopilot\QUEUE.md` R662 行。

## 1. 结论摘要

1. **电梯固化器根因已闭环**：旧逻辑只认 128×128×16 旧式平台、只解析实体块而不解析 `worldspawn` 世界刷体，且把位于轿厢面负距离（伸到面背后）的井道/世界墙误判为“门洞阻挡/门槛缺失”；`metro` 整体式轿厢门实际朝西（`-x`），构建脚本却固定传 `+x`，四向/平台探针全 0 必然 exit=1。本轮新增 `--profile auto|legacy|integrated`，整体式轿厢走 7 项只读合规校验，旧式 `legacy` 路径保持原规则。
2. **补上三层电梯门槛板**：`tool/lib/metro.mjs` 在原井道西壁与轿厢西面之间 12u 净缝新增 3 块固定门槛板（每停靠层一块，宽 56、厚 12、顶面等于该层行走面），直接消除跨门踩空；生成统计写入 `metro.hub.elevatorSills=3`（三图一致）。
3. **固化器只读放行且不改几何**：三图均 `profile=integrated,result=integrated_ok,geometry_unchanged=true`，7 项检查全 true，VMF 字节变化 0。回归 `test_r662_regression.py` **5/5 用例通过**：三图 7×3 项全过、错误门向 `+x` 被拒 `exit=1` 且 `door_clear_all_stops=false`/`sill_continuous_all_stops=false`、合成旧式 VMF 走 `legacy` 仍 `exit=0`（5,063→13,051 B）。
4. **安全屋桥接由“一律室内抬步”改为自适应上/下台阶**：v1 在 6 处安全屋统一放室内台阶后，`c2` 终点仍缺 1 点（`11/12`），原因是该门外为壳体底板（顶面 −768）而非站厅板（−724）；v2 只读扫描世界刷体，按门外 12u 处是否存在顶面 `z0+48` 的站厅板分类：有板放室内上行中间台阶（12u+12u），无板放墙外下行中间台阶（10u+10u）。每图固定 2 个台阶：c1 `2 up + 0 down`、c2/c3 `1 up + 1 down`（生成统计 `metro.shedBridge.steps=2`）。
5. **NAV 覆盖达到目标**：`nav_coverage_r662.json` **三图均 12/12 关键点 `in_main=true`、`gap_points=[]`**（R661 为 c1 11/12、c2 10/12、c3 11/12；R662 v1 为 12/12、11/12、12/12）。正式 NAV 由 raw 经裁剪与 BSP 头对齐：`components=1`、`main_share=1.0`、`outside_main=0`、`spot_dangling=0`、`bad_connections=0`，`issues=[]`，BSP 头差值 219/212/218→0。
6. **三图冷生成与编译通过**：冷生成 exit=0（2.5/2.5/2.5 s），VMF 分别 **5,211,871 / 5,158,223 / 5,237,324 B**；编译 exit=0（**110.5 / 119.5 / 115.6 s**），BSP 分别 **15,178,636 / 15,645,780 / 15,650,780 B**。三图 vbsp 均触发 6 次 `0xC0000005` 后重试成功（R508 已知 32 位随机崩溃模式），最终日志均完成写出 BSP、vvis/vrad 正常且后续 NAV/实机/实拍全部通过。
7. **静态回归与探针全部通过**：物资严格审计三图 `passed=true,strict_errors=[]`（各 23 件确定性补给、合计 69、随机通用点 0，出生 600u 内 4 件/0.174）；几何探针 `passed=true,totalErrors=0`；R660 结构探针 `passed=true,totalErrors=0`，最小梁底 124u、柱帽底 102u。
8. **打包时发现并修复公共库隐藏损坏缺陷**：`tool/lib/vpk.mjs` 的 `readEntry()` 在不传 `onChunk` 时直接缓存 4 MB 复用读缓冲的 `subarray`，超过 4 MB 的条目（如 4,194,524 B 的 VTF）首段会被尾块覆盖，CRC 仍通过但返回内容已损坏（R656 曾披露此历史债“公共库未改”）。本轮已改为 `Buffer.from(buf)` 复制并经回调模式重建；最终 VPK **108,388,624 B**、SHA256 `38eac5b9378e13d6162039d14445955b3ef9002cbba450306165e0e1aad0c6f1`、84 条全 CRC 通过；对比 R661 旧包 **78 条不变、6 条变化**（恰为三图 BSP+NAV）、无增删，BSP/NAV 与 staging 逐字节一致。
9. **实机验证升级**：console 三图启动级复测 `all_pass=true`（33.9/33.6/33.5 s），`script_loaded=true`、`Missing Hiding Spot=0`、`Corrupt navigation=0`、控制台告警 0、13/13 addons 恢复且无残留；30 张正式实拍（每图 10 机位，2560×1440）门禁 **30/30**、黑屏/过曝/抢前台 0，拼板与 START/END 门槛裁切已 Read 目检；**额外完成 M25 电梯实机乘梯测试**：`M25_RESULT PASS`，上下两次循环 `de/dz=[180,180,-180,-180]`、三层停靠位置对齐，7 张抓图拼板已 Read 目检。
10. **变更与交付范围**：5 个源码文件（`tool/lib/metro.mjs` +10/−1、`tool/coord2map.mjs` +72/−2、`tool/r458_elevator_fixer.py` +298/−52、`tool/build_type_campaign.ps1` +8/−2、`tool/lib/vpk.mjs` +6/−1，合计 +394/−58，均带中文注释）+ 本报告 + 统计 JSON；仅本地提交，不 push；既有 8 个未跟踪 `reports/r148_campaign_*.json` 不提交。

## 2. 根因与修复设计（主代理裁定）

### 2.1 `r458_elevator_fixer.py` 自检为什么必败

R661 现场与 R662 首轮 v1 证据合并后得到四条叠加原因：

1. **门向错误**：metro 集成轿厢的厅/轿门在西面（`-x`），旧构建脚本固定传 `--door-side +x`，探针测的是无门东壁，既找不到门洞也测不到停靠层之间的人行通道。
2. **旧式平台假设不适用**：旧逻辑要求电梯实体含 128×128×16 的“旧式平台”并按四向 `floor_probe` 打分；metro 轿厢地板是整体式大板（顶面=origin.z、厚 12、168×168），旧式平台识别不到，四向分全 0，报错 `floor_probe=0.0`、方向分 `+x/-x/+y/-y` 全 0。
3. **世界刷体未纳入探针**：原 `parse_entities()` 只拆实体块，`worldspawn` 的楼板/井壁不在 `solids` 中，`shield_probe` 无法看到世界侧的站厅板与墙体；R662 新增 `parse_world()`/`_parse_block()`/`parse_vec3()`，`all_solids = world_solids + entity_solids`。
4. **负距离误判**：原 `shield_probe` 计算实体盒到轿厢面的法向距离，凡与采样点相交或位于面前的盒都计入阻挡；井道东壁/世界侧墙位于轿厢面负方向（例如 `dist=-331.41`）被误报为门洞/门槛阻挡，从而 `shaft_wall_gap` 得到 `-335.41`、`sill_missing` 出现负距离坐标。R662 改为只认轿厢面外侧 `0..16u` 的遮挡，面内/背后盒不再误伤。

**首版整体式校验还暴露了真实几何缺口**：在补门槛前跑 `--profile integrated --door-side -x`，`shaft_wall_gap`、`door_clear_all_stops`、`sill_continuous_all_stops` 三项失败，证明井道西壁内皮到轿厢西面之间 12u 净缝确实没有地板，玩家平层跨门会掉入缝隙。因此在 `tool/lib/metro.mjs` 增加 3 块固定门槛板：

- 位置：x 从井道西壁内皮 `ex-shaftIn` 到轿厢西面 `ex-cabHalf`（宽 12u）；y 从 `ey-doorW/2+2` 到 `ey+doorW/2-2`（宽 56u，与厅/轿门净宽一致）；z 从 `st.z-12` 到 `st.z`（厚 12u，顶面=该停靠层行走面）；材质 `mMet`，共 B3/B2/B1 三层。
- 统计：`stats.metroHubElevatorSills=3`，写入三图 `.gen.stats.json` 的 `metro.hub.elevatorSills`。

**整体式只读校验 7 项（`validate_integrated_cabin`）**：`origin_walk_z`（origin 与地板顶面一致）、`travel_height`（Z 行程覆盖三层）、`stop_count`（停靠层严格为 `[-724,-544,-364]` 且相邻 180u）、`shaft_wall_gap`（井壁与轿厢/门槛无穿透，实测缝 12u）、`door_clear_all_stops`（三层 56×94u 门洞无障碍）、`sill_continuous_all_stops`（三层门槛全宽连续）、`cab_door_child`（轿门为 `func_elevator` 子实体）。任一失败即写 report 并 exit=1 拒绝改写；全部通过则只读放行、`geometry_unchanged=true`。

**旧式兼容**：`--profile auto` 优先识别旧式平台走 legacy；`--profile legacy` 强制旧规则；合成 128×128×16 旧式样本回归 `exit=0`、输出 13,051 B、`elevator_result` 仍按 legacy 补井壁/门槛。构建脚本 `tool/build_type_campaign.ps1` 对 metro 传 `--door-side '-x' --profile 'integrated'`，其他类型维持 `+x`/`auto`；删去 metro 默认宽松放行，`-ElevatorFixLenient` 只保留显式开关语义。

### 2.2 安全屋 24u 落差为什么不能统一室内抬步

metro 安全屋室内地板顶面为 `z0+24=-748`，门外站厅板顶面 `z0+48=-724`（高 24u），壳体底板顶面 `-768`（低 20u）；引擎可跨单级步高上限为 18u，因此 raw NAV 在 24u 落差处断开。v1 在六处安全屋统一放室内抬高台阶（顶面 −736），结果：

- 起点三处与 c1/c3 终点可跨到站厅板，覆盖变 12/12；
- **c2 终点**门外是壳体底板（−768），从室内台阶顶 −736 到室外底板 −768 落差 32u，仍超步高，覆盖停在 11/12（缺 `end_safe_room`）。

v2 在 `tool/coord2map.mjs` 的 `shed()` 内只读扫描 `doc.solids` 世界刷体，以门所在墙面外 12u 的采样点判断是否存在顶面约 `z0+48` 且覆盖采样点的站厅板：

- **存在站厅板（上行 4 处：c1 起点/终点、c2 起点、c3 起点）**：室内侧门洞内边界放中间台阶，顶面 `z0+36=-736`，形成室内 −748 → 台阶 −736（12u）→ 站厅板 −724（12u），宽=门净宽、深 32u。
- **无站厅板（下行 2 处：c2/c3 终点）**：在墙外皮外侧放中间台阶，顶面 `z0+14=-758`，形成室内 −748 → 台阶 −758（10u）→ 壳体底板 −768（10u），宽 56u、深 32u。
- 非 metro 地图保留原 `doc.box(sx-96, sy-96, z0-16, sx+96, sy+96, z0+2)` 盲台阶不变；metro 每图固定 2 个台阶并写入 `metro.shedBridge{up,down,steps}`。

## 3. 源码变更清单（均已加中文注释）

| 文件 | 增删行 | 关键改动 |
|---|---:|---|
| `tool/r458_elevator_fixer.py` | +298/−52 | 新增 `--profile auto|legacy|integrated`；新增 `parse_world`/`_parse_block`/`parse_vec3`/`find_legacy_platform`/`find_integrated_platform`/`validate_integrated_cabin`；修复 `shield_probe` 负距离误判；整体式 7 项只读校验失败拒写、通过放行；legacy 规则保持 |
| `tool/lib/metro.mjs` | +10/−1 | `buildMetroHub` 新增 3 层固定门槛板（宽 56×厚 12×深 12），写 `stats.metroHubElevatorSills=3`；轿厢常量 `cabHalf/cabH/cabT` 提前共用 |
| `tool/coord2map.mjs` | +72/−2 | `shed()` 对 metro 安全屋按门外站厅板存在性选择室内上行台阶或墙外下行台阶；非 metro 原逻辑保留；生成统计输出 `metro.shedBridge` 与 `metro.hub.elevatorSills` |
| `tool/build_type_campaign.ps1` | +8/−2 | metro 传 `--door-side '-x' --profile 'integrated'`；`$ElevatorFixLenient` 不再默认作用于 metro；其余类型 `+x`/`auto` |
| `tool/lib/vpk.mjs` | +6/−1 | `readEntry()` 无回调分支改为 `Buffer.from(buf)` 复制 4 MB 复用缓冲块，修复 >4 MB 条目静默截断损坏（R656 历史债） |

最终 `node --check`（`vpk.mjs`/`metro.mjs`/`coord2map.mjs`）退出 0，`python -m py_compile r458_elevator_fixer.py` 退出 0。重新冷生成三图后 VMF SHA256 与打包前 staging 逐字节一致（`metro.shedBridge` 与 `metro.hub.elevatorSills` 已落入 `.gen.stats.json`）。

## 4. 全链验收数字（全部来自日志与 JSON）

### 4.1 回归与几何统计

- `test_r662_regression.py`：`passed=true`，5 个用例全过。
  - `baseline_failure_evidence=true`：复核 R661 失败现场 `floor_probe=0.0` 与四向评分全 0、误选 232×232×2.5 碰撞垫。
  - `integrated_readonly_checks`：三图各 `exit=0`、`sha_unchanged=true`、7 项检查全 true。
  - `wrong_door_side_rejected`：c1 强制 `--door-side +x --profile integrated` 得 `exit=1`、VMF SHA 不变、`door_clear_all_stops=false`、`sill_continuous_all_stops=false`（证明反向探针有效）。
  - `bridge_and_sill_geometry`：c1 桥接 2（up=2,down=0）、c2 2（up=1,down=1）、c3 2（up=1,down=1），三图门槛 3 块、停靠层顶面 `[-724,-544,-364]`；c2 终点判为 down，c1 起点/终点与 c2/c3 起点判为 up。
  - `legacy_synthetic_regression`：合成旧式 VMF 5,063 B → 13,051 B、`exit=0`。
- 生成元数据（`.gen.stats.json`）：c1 `shedBridge.up=2,down=0,steps=2`；c2/c3 `up=1,down=1,steps=2`；三图 `hub.elevatorSills=3`。
- 固定器报告（`metro_c{1,2,3}_r458fix.json`）：三图电梯 `metro_hub_elevator` 均 `profile=integrated,result=integrated_ok,geometry_unchanged=true`，`stop_levels=[-724,-544,-364]`、`shaft_gap=12.0`、`door_clear_blockers=[]`、`sill_missing=[]`、门面净空 56×94u，坐标 c1 `(1563.03,1414.56)`、c2 `(949.96,1549.43)`、c3 `(2648.18,-163.66)`。

来源：`_r662_work\logs\r662_regression.json`、`_r662_work\logs\metro_c{1,2,3}_r458fix.json`、`_r662_work\metro\metro_c{1,2,3}.gen.stats.json`。

### 4.2 冷生成与编译

| 地图 | VMF 字节 | VMF SHA256 | 编译 exit | 耗时 s | BSP 字节 | BSP SHA256 | vbsp 重试 |
|---|---:|---|---:|---:|---:|---|---:|
| metro_c1 | 5,211,871 | `274d694e70ab166e6690037de85ac1897e7beb5baee08bf276495fb5541a5b48` | 0 | 110.5 | 15,178,636 | `d6092572ad88fb4c27f0ff5585dd03bc3b1ab16cc5076ae935480c74c4c778c3` | 6 次后成功 |
| metro_c2 | 5,158,223 | `64fa7c9af6049f4ddfdbef13220f4ea7b38082e6db437f845a41fb5a3ac6865c` | 0 | 119.5 | 15,645,780 | `c007f90188c04d2aff2f4ea8a4665da25be96ebed163f9cf0cb359c45875ca67` | 6 次后成功 |
| metro_c3 | 5,237,324 | `23c845cb02a1267fa9bc8e91344eb79b2f33b0b503aae42b7cd039306b7ed1ab` | 0 | 115.6 | 15,650,780 | `8ec03717a48658b01efc46c1f0e1ac2fe6d33ec0e7c299330f067d97790f7de4` | 6 次后成功 |

- 冷生成命令：`tool\coord2map.mjs --metro ... --seed 2011/2012/2013` 三图 exit=0（2.5/2.5/2.5 s）。
- 编译日志三图均出现 6 条 `vbsp 第 N 次崩溃（0xC0000005），重试`，重试后均出现 BSP 写出完成、`vvis`/`vrad` 正常、最终 `exit=0`；按 R508 已知 32 位 vbsp 随机崩溃模式验收最终产物，最终 BSP 可解析并支撑后续 NAV、console、实拍与 M25 全部通过。
- 较 R661：VMF +5,145/+5,091/+5,153 B，BSP +22,052/+30,632/+30,644 B，来源于三图安全屋台阶与三层电梯门槛板。

来源：`_r662_work\logs\gen_all_r662_final.log`、`_r662_work\logs\compile_all_summary.txt`、`_r662_work\logs\compile_metro_c{1,2,3}.log`、`_r662_work\logs\stage_packages_r662.json`。

### 4.3 静态审计与探针

| 检查 | 结果 | 关键值（c1/c2/c3） | 来源 |
|---|---|---|---|
| 物资严格审计 `r661_metro_gameplay_audit.py --mode strict --label r662` | 三图 `passed=true,strict_errors=[]` | 各 23 件确定性补给、随机通用 0、合计 69；出生 600u 内 4 件/占比 0.174；结构/脚本断言沿用 R661 全 true | `logs\gameplay_audit_r662.json` |
| 物资几何探针 `r661_metro_gameplay_probe.py` | `passed=true,totalErrors=0` | 各 23 件、支撑坏 0、净空坏 0、守点贴地差 0、阻挡命中 0、毒气重叠 0、脚本/模板/maker 全 true，`metro_gameplay.nut` SHA256 `97132736…a5987` | `logs\gameplay_geo_probe_r662.json` |
| 结构探针 `r660_metro_structure_probe.py` | `passed=true,totalErrors=0` | 最小梁底 124u、最小柱帽底 102u（阈值 96u），既有梁柱/中庭边梁口径保持 | `logs\r662_structure_probe.json` |

### 4.4 NAV 重建、覆盖对比与 BSP 头同步

`navgen_all_r662.ps1` 串行在引擎内运行 `nav_generate` 三图 exit=0（41.3/43.2/43.2 s），随后 `finish_nav_r662.py` 裁剪孤岛并同步 BSP 头、`check_nav_coverage_r662.py` 检查 12 个关键点：

| 地图 | raw 字节 | raw→pruned 面积 | 移除分量 | pruned=fixed 字节 | areas | 分量 | 主分量 | outside | hiding spots | BSP 头 Δ 前→后 | fixed NAV SHA256 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| metro_c1 | 1,373,132 | 1633→1611 | 22 | 1,341,259 | 1611 | 1 | 100% | 0 | 341 | 219→0 | `7cce1731c3cbf3def88c9e760b1bafca793d7728159ba639c637b6b274fd96d2` |
| metro_c2 | 1,307,172 | 1574→1554 | 20 | 1,276,745 | 1554 | 1 | 100% | 0 | 360 | 212→0 | `bc39642aa25ef2241997b271c1384101589291adf8e897d9e609488f1e739926` |
| metro_c3 | 1,617,706 | 1764→1747 | 17 | 1,599,094 | 1747 | 1 | 100% | 0 | 379 | 218→0 | `d87a9588122c80bab369498120ba4f6ed6a6f7d1e237b8dad710e265cf423541` |

- 三图 `nav_finish_r662.json`：`passed=true`、`issues=[]`、`hiding_spot_unique=true`、`spot_dangling=0`、`bad_connections=0`、`encounter_bad_endpoints=0`；裁剪同时移除遭遇路径悬空 SpotOrder 引用 2,217/1,695/923 条、裁剪可见性条目 1,853/1,968/995。
- **关键点覆盖三阶段对比**（12 点含出生安全屋、终点安全屋、两拐角、站厅、控制室、毒气侧巷两端、B2 守点区、B3 废车厢、终点月台等）：

| 阶段 | metro_c1 | metro_c2 | metro_c3 | 说明 |
|---|---|---|---|---|
| R661 基线（`nav_coverage_r661.json`） | 11/12，缺 `spawn_safe_floor` | 10/12，缺 `spawn_safe_floor`+`end_safe_room` | 11/12，缺 `spawn_safe_floor` | 4 处 `inherited_r660_gap` |
| R662 v1（归档 `archive_bridge_v1_20261228`） | 12/12 | 11/12，缺 `end_safe_room` | 12/12 | 统一室内抬步未匹配 c2 终点底板 |
| **R662 v2 最终（`nav_coverage_r662.json`）** | **12/12，gaps=[]** | **12/12，gaps=[]** | **12/12，gaps=[]** | 自适应上/下行台阶；三图 `ALL_12_PLAYABLE_POINTS_IN_MAIN True`、exit=0 |

- 最终覆盖点定位：c1 `spawn_safe_floor` area `(13,1)`、`end_safe_room` `(11,1)`；c2 `spawn_safe_floor` `(12,1)`、`end_safe_room` `[3131.4,4565.0,-748.0]` → `(13,1)`（v1 此处 `areas=[]`）；c3 `spawn_safe_floor` `(14,1)`、`end_safe_room` `(12,1)`。
- 口径说明：`nav_coverage_r662.json` 的 `components_bfs` 为脚本简化无向 BFS 口径（26/32/33，用于逐点可达性），官方连通分量以 `nav_finish_r662.json` 的 `components=1/main_share=100%` 为准。

来源：`_r662_work\logs\navgen_all_summary.txt`、`nav_finish_r662.json`、`nav_coverage_r662.json`、`prune_metro_c{1,2,3}.json`、`archive_bridge_v1_20261228\logs\nav_coverage_r662.json`、`_r661_work\logs\nav_coverage_r661.json`。

### 4.5 VPK 打包、公共库修复与差异核验

- `stage_package_r662.py` 三图 staging：各 6 个 assets 文件，`metro_gameplay.nut` SHA256 `97132736ecd0a86988b09ddb6cf2c15472b7465233c83229a875c69155aa5987` 与仓库/R661 一致；`urban_random.nut` 沿用 R661 旧包内容（等于 c1 assets，脚本未改）。
- **打包事故与根因**：首次用 R662 重建打包时，8 个超过 4 MB 的 VTF 条目在解包/比对中哈希异常。定位到公共库 `readEntry()` 无回调分支将 4 MB 复用缓冲的 `subarray` 直接入队，下一块 `readSync` 覆盖前块开头字节；CRC 在读取当块时已计算所以仍通过，但返回内容已损坏。该缺陷正是 R656 STATE 已披露的“公共库未改”历史债。本轮将 `else chunks.push(buf)` 改为 `else chunks.push(Buffer.from(buf))`，带回调模式保持不复制；重建脚本对旧包抽取改为带 `onChunk` 回调逐块消费/复制。修复后重建，最终 VPK 与旧包对比 VTF 条目全部恢复一致。损坏批次 VPK/stage 已由脚本自动归档到 `_r662_work\archive_final_vpk_*`、`archive_stage_*`、`archive_vpk_*`，未永久删除。
- **最终 VPK**：`_r662_work\out\out_metro_build_r662\metro_campaign.vpk`，**108,388,624 B**，SHA256 `38eac5b9378e13d6162039d14445955b3ef9002cbba450306165e0e1aad0c6f1`，**84 条**，CRC 失败 0，`all_pass=true`、`errors=[]`、`mission_ok=true`、`vscript_ok=true`。
- 对比 R661 旧包（108,212,070 B、84 条、SHA256 `c744ddd10598b5c04e9c210579bda1d045d7bf852331dcb9678c04ad76c9df3d`）：`unchanged_count=78`、`changed_count=6`、`changed_all` 恰为 `maps/metro_c{1,2,3}.{bsp,nav}`，`only_new=[]`、`only_old=[]`；三图 BSP/NAV 与 staging 逐字节一致（`bsp_matches_stage=true`、`nav_matches_stage=true`）。
- VPK 内条目 SHA256：c1 BSP `d6092572…c778c3` / NAV `7cce1731…fd96d2`；c2 BSP `c007f901…75ca67` / NAV `bc39642a…739926`；c3 BSP `8ec03717…0f7de4` / NAV `d87a9588…423541`（完整值见 `verify_vpk_r662.json`）。

来源：`_r662_work\logs\verify_vpk_r662.json`、`_r662_work\logs\stage_packages_r662.json`。

### 4.6 console 三图启动级复测

只装本轮最终 VPK，依次 `+map metro_c{1,2,3} coop`，18 s 后读 console 预检再抓图；结果 `all_pass=true`、`addons_held=13`、`addons_restored=13`、`addons_missing_after=[]`、`residual_process=[]`。

| 地图 | 耗时 s | load/pre/post/alive | 告警数 | Missing Hiding Spot | Corrupt nav | script_loaded（含 final） | 日志实测状态行 | 截图字节 / 均值 / 标准差 |
|---|---:|---|---:|---:|---:|---|---|---|
| metro_c1 | 33.9 | 全 true | 0 | 0 | 0 | true | `[R661][METRO] script_loaded`；`state=IDLE ready=1 center=276.63,1524.56,-544 hold=16` | 2,120,849 / 121.25 / 40.07 |
| metro_c2 | 33.6 | 全 true | 0 | 0 | 0 | true | `script_loaded`；`state=IDLE ready=1 center=-388.93,1664.43,-544 hold=16` | 2,167,305 / 114.27 / 44.10 |
| metro_c3 | 33.5 | 全 true | 0 | 0 | 0 | true | `script_loaded`；`state=IDLE ready=1 center=1258.78,-44.66,-544 hold=16` | 2,073,890 / 123.45 / 36.23 |

console 拼板 `_r662_work\preview\r662_console_contact_sheet.jpg` 已 Read 目检：三图均为安全屋真实 HUD 场景（砖墙/地砖/角色/红急救包），`shot_metrics_r662_console.json all_ok=true`、`black_or_flat=false`。注意：这是启动加载与脚本加载级复测，不是整关步行通关。

### 4.7 正式 30 张实拍

计划沿用 R661 v4 十机位 `START / H1 / PRE / CONTROL / ALLEY / B2STANDBY / POST / B1 / B2UP / END`，临时把 `metro_gameplay.nut` 放入游戏 vscripts 校验 SHA 后拍摄、收尾回收（`SCRIPT_CLEANED=True`、正式 BSP 哈希不变）；三图各 10 张 2560×1440 PNG。

| 地图 | 进图→完成 | 张数 | 门禁 | 黑/过曝/抢前台 | 机内亮度范围 | 日志脚本行 | 拼板 |
|---|---|---:|---|---|---:|---|---|
| metro_c1 | 11:21:12–11:22:38 | 10 | 10/10 pass | 0/0/0 | 85.3–135.3 | `script_loaded` + IDLE center 276.63… | `_r662_work\preview\r662_metro_c1_sheet.jpg` |
| metro_c2 | 11:23:17–11:24:43 | 10 | 10/10 pass | 0/0/0 | 82.2–141.5 | `script_loaded` + IDLE center -388.93… | `_r662_work\preview\r662_metro_c2_sheet.jpg` |
| metro_c3 | 11:25:20–11:26:46 | 10 | 10/10 pass | 0/0/0 | 83.8–125.0 | `script_loaded` + IDLE center 1258.78… | `_r662_work\preview\r662_metro_c3_sheet.jpg` |

- `shot_metrics_r662.json all_ok=true`；三图均 `total=10, ok=10, black=0, overexposed=0, contaminated=0`；正式 BSP 哈希与最终 staging 一致、无临时脚本残留。
- 拼板已 Read 目检：十机位构图与 R661 成功批次一致——START 队友+红急救包、H1 站台、PRE/POST 拐角补给、CONTROL 控制室奖励、ALLEY 警戒带/黑油桶、B2STANDBY 琥珀光晕、B1 站厅、B2UP 吊顶梁、END 安全屋门/补给均可读。
- 另生成并 Read `_r662_work\preview\inspect_r662\thresholds_start_end.jpg`（三图 START/END 下半部高清裁切）：START 为室内；END 为门外看关闭安全屋门，新台阶位于镜头下方/墙外，静态机位不能清楚分辨台阶轮廓。**目检只能确认无穿模/无黑屏/无遮挡；台阶几何正确性由回归探针、NAV 覆盖与 M25 乘梯证明，不夸称实拍直接证明台阶尺寸。**

### 4.8 M25 电梯实机乘梯复测（额外质量验证，PASS）

为证明新增门槛板在引擎里真的可跨层行走，本轮把 R603 的 M25 电梯实机探针适配到 R662 最终 VPK（`c1` 枢纽电梯 `EX=1563.03,EY=1414.56`，停靠 B3/B2/B1，门朝西 `-x`；临时探针仅在工作目录，不提交）：

- 结果：`M25_EXIT=0`、`m25_result.json pass=true,pass_probe=true,shots_ok=7（要求 6）,console_bad=[],residual_process=[],error=""`。
- 乘梯结果行：`M25_RESULT PASS up1=True up2=True dn1=True dn2=True de=[180.0,180.0,-180.0,-180.0] dz=[180.0,180.0,-180.0,-180.0]`；实测停靠：B3 门位 `elev_z=-708,host_z=-707.969`、B2 `-528/-527.969`、B1 `-348/-347.969`，下降回 B2 `-528`、回 B3 `-708`，三层 `hall_x=1458.03,hall_y=1414.56`、`cab_x=1485/1488/1488`，移动日志 `cycle_up_b2/cycle_down_b3/up_b2/up_b1/down_b2/down_b3` 全出现。
- 过程披露：前两次 runner 失败均为**探针时序/按键问题**而非地图失败——① 日志匹配到早期 `maps/metro_c1.bsp` 即按键，玩家主机未生成（`M25_FATAL host=false`）；改为只匹配 `Map: metro_c1`、加载后等 8 s 并在 FATAL 时重试。② `tap_key` 曾把 F10 硬编码成扫描码 `0x43`（实为 F9），改为 `MapVirtualKeyW` 查真实扫描码并绑定 `script_execute`；第三次通过。
- 7 张抓图（1280×720，1.7–2.4 MB）位于 `_r662_work\mech_tests_elev\shots\m25_0{1..7}_*.png`，拼板 `_r662_work\preview\r662_m25_contact_sheet.jpg` 已 Read：B3/B2/B1 厅门均见电梯门开启与轿厢内景，无全黑/卡门；`ext_b3` 外部视角被深色装饰物部分遮挡（探针固定相机限制，非电梯失败）。收尾已回收临时 VPK、nut 与 cfg，游戏 addons 仍 13 条目、无 `r662*` 或探针残留。

## 5. 已知边界与交接

1. **实机深度边界**：M25 只覆盖 `metro_c1` 枢纽电梯（三图电梯由同一生成器与同一只读校验三图全过）；console 为启动/脚本加载级复测；30 张正式实拍为十机位静态展示，不是整关步行通关录像。未做三图全流程走图/联机压力测试。
2. **编译重试**：三图 vbsp 均出现 6 次 `0xC0000005` 重试后成功，属 R508 已知 32 位随机崩溃模式；最终 exit=0、BSP 可解析且 NAV/console/实拍/M25 全部用最终 BSP 验证通过。若后续追求零重试需单独治理 32 位 vbsp 稳定性，不属本轮范围。
3. **历史 VPK 损坏批次**：仅修复了 `readEntry()` 公共库缺陷并对本轮包重建；先前归档的损坏构建目录保留在 `_r662_work` 不用于交付；未改动其他类型 VPK。
4. **`urban_random.nut` 单份限制**：VPK 根仅一份 `scripts/vscripts/urban_random.nut`，三图 assets 各自版本不同时只能沿用 R661 旧包（c1 版）；本轮未改脚本，维持既有行为并在校验脚本中固定断言，不宣称三图各有独立副本。
5. **v1 归档**：`_r662_work\archive_bridge_v1_20261228` 保留 v1 安全屋桥接的 VMF/NAV/日志作对照，不用于交付；最终以 v2 `_r662_work` 为准。
6. **提交范围**：仅本地提交 5 个源码文件 + 本报告 + 统计 JSON，**不 push**；8 个既有未跟踪 `reports/r148_campaign_*.json` 不提交；所有脚本、截图、日志、旧归档保留在 `_r662_work` 不入库；删除/归档均走移动，不永久删除。
7. **下一步队列**：R662 收口后队列无 READY/TODO 项（R634 历史 BLOCKED 保留），按队列规则等待新目标或下轮明确建项；不自行新造轮次。

## 6. 证据索引

- 回归与电梯修复：`_r662_work\logs\r662_regression.json`、`metro_c{1,2,3}_r458fix.json`、`synth_legacy_r458.json`、`neg_c1_wrong_side_regression.json`、`metro\metro_c{1,2,3}.gen.stats.json`
- 生成/编译：`_r662_work\logs\gen_all_r662_final.log`、`gen_metro_c{1,2,3}.log`、`compile_all_summary.txt`、`compile_metro_c{1,2,3}.log`、`stage_packages_r662.json`
- 静态探针：`_r662_work\logs\gameplay_audit_r662.json`、`gameplay_geo_probe_r662.json`、`r662_structure_probe.json`
- NAV：`_r662_work\logs\navgen_all_summary.txt`、`prune_metro_c{1,2,3}.json`、`nav_finish_r662.json`、`nav_coverage_r662.json`；对照 `_r661_work\logs\nav_coverage_r661.json`、`_r662_work\archive_bridge_v1_20261228\logs\nav_coverage_r662.json`
- VPK：`_r662_work\logs\verify_vpk_r662.json`、`_r662_work\out\out_metro_build_r662\metro_campaign.vpk`
- 实机/实拍：`_r662_work\logs\console_retest_r662.json`、`shot_metrics_r662.json`、`shot_metrics_r662_console.json`、`shoot_r662_metro_c{1,2,3}.log`；`_r662_work\mech_tests_elev\m25_result.json`
- 目检拼板：`_r662_work\preview\r662_console_contact_sheet.jpg`、`r662_metro_c{1,2,3}_sheet.jpg`、`r662_m25_contact_sheet.jpg`、`inspect_r662\thresholds_start_end.jpg`
- 统计：`reports/r662_elevator_safety_bridge_stats.json`