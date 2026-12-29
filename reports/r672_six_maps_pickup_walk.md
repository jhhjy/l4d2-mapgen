# R672：highrise/city 六图生成器缺陷修复、112 件逐件冷启动拾取与 highrise_c1 整关自动走图报告

- 日期：2026-12-29（R672 轮，自动巡航）
- 范围：`highrise_c1/c2/c3` 与 `city_c1/c2/c3`（生成器改动后六图全部重建；逐件拾取覆盖六图全部 112 件）
- 性质：**生成器代码修复 + 六图全链重建（BSP/烘焙/NAV/VPK）+ 两套战役 VPK 重打 + `final_packages` 同步 + 六图 console 复测 + 112 件逐件冷启动拾取 + `highrise_c1` 整关 BOT 自动走图 + 只读学习线**；本地提交，不 push。
- 统计口径：全部数字来自 `_r672_work/logs/` 机器产物与 `reports/r672_six_maps_pickup_walk_stats.json`，来源逐项列于 §11。

## 0. 用户要求 / 主代理裁定 / 子代理建议（区分口径）

- **用户要求**：自动巡航完成 R672——① 修复 R672 基线探针发现的生成器/成品缺陷，重建受影响六图；② 对六图补给做逐件独立冷启动拾取验证（原任务为五图 93 件，因生成器改动使六图全变而扩为六图 112 件）；③ 至少选一图做整关 BOT/自动走图复核；④ 中文报告、统计、隐私复扫、本地提交（不 push）及至少一条只读学习线。只在本机 Windows 执行、代码带中文注释、质量优先、本地提交不推送、不中途请示。
- **主代理裁定**：
  1. **花池避让规则按尺寸分档**：`planter001_(256|320)` 半径 160，`planter001_128` 保持 96，`planter001_192` 独立取 120。直接原因是基线探针发现 c2 站 3 止痛药落在 192 花池碰撞体内（中心距 87.2u 小于 96+38），主机被抬到花池顶 517.5u、`+use` 打不到 500.5u 的实体。
  2. **非 metro 安全屋门外补中间台阶**：保留旧地板低盒，仅在 `isRescue` 安全屋门外加 32u 深 × `doorW=56` 宽中间下行台阶（顶面 `z0+14`），形成“室内 `z0+24` → 台阶 `z0+14`（10u）→ 街面 `z0+4`（10u）”两级步降；不改 NAV 二进制、不做手补面片。原因是室内外落差 20u 超过引擎 18u 步高，raw NAV 把终点安全屋判成孤立分量。
  3. **六图全量重建**：生成器两处改动会影响全部六图，故 highrise/city 六图全部冷生成、编译、烘焙、`nav_generate`、审计、重打包；不因 c2 单图缺陷只重建 c2。
  4. **走图探针约束**：只用 `CommandABot MoveToPosition` 与检查点门实体 `Open`，不使用 `setpos`、无敌、杀感染者；主机保持原地。首跑因 NAV 邻接 73u 高差假边停滞，判定为测试规划器需排除 `|dz|>40u` 邻接边，**不改正式图 NAV 拓扑**，把该假边留作后续队列观察项。
  5. **city_c1 拾取首轮 4 项异常按测试侧偶发处理并如实披露**：首轮冷启动 4 件（3 个急救包 + 1 个管雷）记录 `picked=false`；同一最终成品逐件单独复跑后 4/4 `picked=true`，未改地图。具体偶发时序机制未进一步定位，不能把首轮记录改写成一次通过；报告保留首轮 `pass=15/all_pass=false` 事实与复跑证据。
- **子代理建议（只读学习线）**：`reports/r672_study_walk_pickup.md`（30,568 B）盘点仓库内 BOT/走图/拾取脚本与公开引擎资料，建议选 `highrise_c1` 为走图对象、用探针 BSP + VScript `CommandABot` waypoint 链、关闭 `sb_unstick` / 拉大 `sb_enforce_proximity_range` 防静默传送、把“过终点门进入安全屋”单独判定。其离线 waypoint 基于旧 R671 NAV 生成 53 个点，未提前包含本轮首跑发现的 73u 高差边；主代理按最终 NAV 重算为 71 点并过滤高差边后实跑通过。

## 1. 背景与 R672 基线发现

- R671 收口后遗留：其余五图 93 件补给未逐件冷启动验证，整关 BOT 实走未做；已建立 R672 READY。
- R672 基线探针（在 R671 成品上逐件拾取）确认 **2 件真实失败**：`highrise_c2` 与 `city_c2` 的站 3 止痛药，旧落点 `(1122.53, 60.36, 500)`，距 `planter001_192` 碰撞体中心 87.2u（避让仅 96u + 道具半宽 38u），主机被抬到花池顶 517.5u，无法用 `+use` 拾取 500.5u 的实体。另修正了 2 件探针假阴性（属测试探针逻辑，不是地图缺陷）。
- 离线 NAV 可达性检查发现**终点救援安全屋在主分量之外**：修复前 c1 安全屋为 comp5、c2 为 comp12、c3 为 comp2；原因是室内地板 `z0+24` 到街面 `z0+4` 落差 20u 超过 18u 步高，BOT 无法从街面步入终点安全屋。

## 2. 生成器代码修复（全部中文注释，`git diff --numstat`：2 文件 +36 / −1）

| 文件 | 增删 | 改动要点 |
|---|---|---|
| `tool/coord2map.mjs` | +24 / −0 | 非 metro 分支保留旧地板低盒；对 `isRescue` 安全屋按朝向在门外放 32u 深、`doorW=56` 宽中间台阶（`_stepD=32, _stepZ0=z0+2, _stepZ1=z0+14`），四方向分派 `doc.box`；`gen.stats` 增加 `nonMetroShedBridge:{down,steps}` 审计字段。 |
| `tool/lib/urban_supplies.mjs` | +12 / −1 | `PROP_RADIUS_RULES` 花池家族分档：`planter001_(256|320)`→160、`planter001_128`→96 保持、`planter001_192`→120；附中文注释说明 c2 站 3 碰撞体冲突与 192 型改 120 后的候选点复算。 |

- 六图最终 `*.gen.stats.json` 的 `nonMetroShedBridge` 均为 `{"down": 1, "steps": 1}`。
- 补给落点变化（生成器重算结果）：
  - c1 站 3 止痛药：旧 `(588.13, -816.66, 440)` → 新 `(578.77, -860.67, 440)`，距 192 花池 154.5u → 183.5u，新 NAV area `z=440.03`（`|dz|=0.03u`）。
  - c2 站 3 止痛药：旧 `(1122.53, 60.36, 500)` → 新 `(1212.07, -58.74, 500)`，新 NAV area `z=500.03`（`|dz|=0.03u`）、距最近道具 109.2u；中间候选 `(1185.03, -22.77)` 落旧 NAV 斜坡楔块（`z500→517.5`，点高 508.8）被否。
  - c3 落点无变化。

## 3. 六图编译、烘焙与 NAV 审计

### 3.1 烘焙（`logs/bake_all_r672.json`）

`all_ok=true`；13/13 addons 保管并恢复；`residual_process=[]`；六图均 `ok=true`、`f7_seen=true`、`sample_16_seen=true`、`console_has_error=false`。

| 地图 | 预烘焙 BSP（B） | 烘焙后 BSP（B） | 用时（s） | 最终 NAV（B） |
|---|---:|---:|---:|---:|
| highrise_c1 | 46,827,364 | 66,670,696 | 53.9 | 11,709,740 |
| highrise_c2 | 43,215,752 | 63,059,356 | 51.4 | 20,592,040 |
| highrise_c3 | 35,201,420 | 55,045,024 | 51.4 | 13,792,000 |
| city_c1 | 46,825,056 | 66,668,380 | 52.9 | 11,709,740 |
| city_c2 | 43,213,456 | 63,057,052 | 51.4 | 20,592,045 |
| city_c3 | 35,199,196 | 55,042,792 | 51.4 | 13,792,000 |

- `nav_generate` 重跑：旧夹具把 `STEAMAUTH failure code 8` 误判致命提前杀进程；修正版 `_r672_work/navgen_r672_one.ps1` 仅把 `Host_Error/FATAL/Engine Error` 当致命，`WaitSeconds=600`，驱动 `run_navgen_all_r672.ps1` 日志 `logs/navgen_r672_driver2.log` 显示六图 `END_MAP exit=0`、`ALL_DONE all_ok=True`。首轮失败已恢复 9 个 `.navhold` 并归档松散文件，最终 `NAVHOLD_LEFT=0`。

### 3.2 NAV 完整性审计（`logs/nav_audit_r672_all.json`，2026-12-29T09:16:27）

`all_pass=true`，summary：`total=6, issue_rows=0, dangling_spot_total=0, bsp_size_mismatch_total=0`；NAV subversion 14，头 `bsp_size` 与磁盘 BSP 差 0。

| 地图 | areas | components | 主分量占比 | hiding spots | issues |
|---|---:|---:|---:|---:|---|
| highrise_c1 | 6,603 | 85 | 96.71% | 1,513 | `[]` |
| highrise_c2 | 8,766 | 76 | 97.74% | 1,819 | `[]` |
| highrise_c3 | 6,956 | 81 | 97.28% | 1,546 | `[]` |
| city_c1 | 6,603 | 85 | 96.71% | 1,513 | `[]` |
| city_c2 | 8,766 | 76 | 97.74% | 1,819 | `[]` |
| city_c3 | 6,956 | 81 | 97.28% | 1,546 | `[]` |

- 六图 `spot_dangling=0`、`encounter_bad_endpoints=0`、`bad_connections=0`、`bad_visibility=0`、`issues=[]`。
- **NAV 体积差异如实披露**：R672 新 NAV 明显小于 R671（如 c1 11.7 MB 对 16.2 MB）；引擎日志 `NavMesh Visibility List Lengths` 平均 346（c1）/611（c2，city_c2 同模板同文件尺寸）/481（c3），低于 R668 旧值 464/821/661；解析旧/新 c1 visibility entries 2,766,149→1,854,263、inherit 1710→2363。完整性审计 `bad_visibility=0`，隐藏点/遭遇点齐全，console、112 件可达、112 件拾取与整关走图均通过；**体积下降的根因未获直接证据定论**，不作未经证实的断言，列为后续观察项。

## 4. 六图 NAV 可达性审计（`logs/nav_reachability_r672_all.json`）

六图统一口径（同层 `|dz|≤32u`、NAV 邻接、与 `info_player_start` 同连通分量、`xy_tol=1u`）实测 **112/112 补给全部由最终 NAV 直接验证**；`safehouse_in_main_total=6`，highrise 56/56、city 56/56：

| 地图 | BSP（B） | NAV（B） | 头 BSP 匹配 | areas | components | 主分量 | 补给 | NAV 验证 | 最大 &#124;dz&#124; | 结果 |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| highrise_c1 | 66,670,696 | 11,709,740 | true | 6,603 | 85 | 96.71% | 19 | 19 | 0.82u | PASS |
| highrise_c2 | 63,059,356 | 20,592,040 | true | 8,766 | 76 | 97.74% | 18 | 18 | 2.59u | PASS |
| highrise_c3 | 55,045,024 | 13,792,000 | true | 6,956 | 81 | 97.28% | 19 | 19 | 5.97u | PASS |
| city_c1 | 66,668,380 | 11,709,740 | true | 6,603 | 85 | 96.71% | 19 | 19 | 0.82u | PASS |
| city_c2 | 63,057,052 | 20,592,045 | true | 8,766 | 76 | 97.74% | 18 | 18 | 2.59u | PASS |
| city_c3 | 55,042,792 | 13,792,000 | true | 6,956 | 81 | 97.28% | 19 | 19 | 5.97u | PASS |

- 终点救援安全屋全部并入主分量：c1 `center=(3695.38,126.8,440)` area 304、`area_z=440.03`、dz 0.03u、`comp_size=6386`；c2 `center=(3765.03,3890.09,500)` area 236、`area_z=500.03`、`comp_size=8568`；c3 `center=(4646.41,3009.11,483)` area 189、`area_z=483.03`、`comp_size=6767`；六图 `in_main_component=true`。

## 5. 六图 112 件逐件冷启动拾取验证（`logs/pickup_test_r672final_<map>_each.json`）

- 方法：驱动 `_r672_work/run_pickup_final_all_r672.ps1` 按 highrise_c1→c2→c3→city_c1→c2→c3 调用 `r672_pickup_final_each.py`，每件补给**独立冷启动一次 L4D2**（默认手枪新开局，探针靠近/使用目标并读前后背包）；弹药类固定判定 `stationary_ammo=true && ammo_present=true`，其余看 `picked=true`。
- 最终结果：**六图 112/112 件全部通过**（88 件真实拾取 + 24 件固定弹药点每图 4 件存在），总用时 **2,417.5 s**、均值 **21.58 s/件**；六图 `all_pass=true`。

| 地图 | 件数 | 顶层 collected | 顶层 pass | 项 ok | picked | 弹药 | all_pass | 用时（s） |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| highrise_c1 | 19 | 19 | 19 | 19 | 15 | 4 | true | 411.5 |
| highrise_c2 | 18 | 18 | 18 | 18 | 14 | 4 | true | 388.2 |
| highrise_c3 | 19 | 19 | 19 | 19 | 15 | 4 | true | 407.9 |
| city_c1 | 19 | 19 | 19 | 19 | 15 | 4 | true | 410.9 |
| city_c2 | 18 | 18 | 18 | 18 | 14 | 4 | true | 391.3 |
| city_c3 | 19 | 19 | 19 | 19 | 15 | 4 | true | 407.7 |
| **合计** | **112** | — | — | **112** | **88** | **24** | **true** | **2,417.5** |

- **c2 修复点实测**：`highrise_c2` 与 `city_c2` 的 idx9 止痛药均 `ok=true`，主机 `[1212.07, -58.74, 502.0]`，`picked=true`，验证 192 花池避让规则在两张 c2 均生效。
- **city_c1 首轮异常与复跑（如实披露）**：首轮全图跑完时顶层 `collected=19, pass=15, expected=19, all_pass=false`，驱动日志 `END_MAP city_c1 exit=1`；其中 idx 3、4、13（`weapon_first_aid_kit_spawn`）与 idx 16（`weapon_pipe_bomb_spawn`）记录 `picked=false`（`before` 与 `after` 都只有同一种 `*_spawn` 计数 1，位置坐标正常），其余 15 件通过。随后在**同一最终成品**上用 `R672_FORCE=1` 对 4 件逐件单独冷启动复跑：4/4 `picked=true`、`ok=true`、`err` 空，`city_c1` 最终 `pass=19, all_pass=true`、退出码 0；过程记录保留在 `logs/pickup_r672final_progress_city_c1.log`（09:52 首轮 fail 与 10:24–10:25 四次复跑），最终 JSON 更新于 10:25:25。主代理判定为测试探针单次读数/时序偶发，未改地图；具体触发机制未定位。
- 证据留存：六图最终 JSON、`logs/pickup_r672final_driver.log`、`logs/pickup_r672final_driver_outer.log`；每图 `pickup_test_r672final_<type>.json` 单件原始记录。

## 6. highrise_c1 整关 BOT 自动走图复核

### 6.1 路线规划（`waypoints_highrise_c1_r672.json` / `make_walk_waypoints_r672.py`）

- 基于最终 `out_r672/highrise/highrise_c1.{nav,bsp}` 与 `info_survivor_rescue` / `prop_door_rotating_checkpoint` / `info_player_start` 生成 waypoint：**71 点**（69 个 NAV area 中心 + 2 个门线补点），`path_area_len=5859.3u`，`waypoint_route_len=5897.5u`；起点 `(-1133.86, -496.58, 452)` area 331（`dist=2.98`，`start_comp_size=4781`）；终点 `(3695.38, 206.8, 420)` area 304（`dist=10.02`）。
- 本轮修正的规划器细节：① 终点救援点选“终点门内侧、离终点门最远的救援实体”而非简单取 x 最大；② 终点门取两门中 x 较大者；③ 门线补点要求相邻 NAV area y 跨门线且线性插值 x 与门中心差 ≤48u；④ 过滤 `|dz|>40u` 的 NAV 相邻高差边。
- 探针 `r672_walk_probe.py` + `r672_walk_probe.nut.tmpl`：仅 `CommandABot MoveToPosition` + 门实体 `Open` + 状态上报，通过 `logic_script` 注入 `_r672_walk` 探针副本（不改正式图）；无 `setpos`、无 `cheat`、无杀感染者（最终 `cheat=0, infected_killed=0, teleports=[]`）。

### 6.2 首跑停滞证据（归档 `walk_probe_archive/run1_stall_*`）

- 首跑采用 66 点路线（未过滤高差边）：`ok=false`，driver 用时 63.2 s，游戏内 `DONE ok=0 reason=stall reached=11/66 max_idx=11 time=44.5 x=-306.53 y=-893.108 z=458.031 area=1543`，`stall_warns=[{t:21.5, idx:11, stall:12.1}]`。
- 根因定位：规划器 Dijkstra 选到 area 1006（z=458）→ area 642（z=531）的 NAV 邻接边，落差 73u（area 642 attr 536870912），BOT 在墙边无法爬升。判定为 NAV 邻接高差假边；本轮不改正式 NAV 拓扑，规划器过滤 `|dz|>40u` 边后重算并重跑；建议后续队列清理该假边。

### 6.3 最终 PASS（`logs/walk_r672_highrise_c1.json`）

- `ok=true`，driver 用时 **63.5 s**；`DONE ok=1 reason=reached_safehouse reached=71 total=71 max_idx=71 cheat=0 infected_killed=0 time=45.2 x=3638.32 y=185.429 z=440.031 area=304`；`wp_reach_count=71`。
- 门与终点：`door_found` 起点 `(-1161.86, -688.58, 492.67)`、终点 `(3667.38, -65.2, 492.67)`，两者均 `renamed=1`；`door_opens`：start 在 `ready t0`、end 在 `approach t31`，`door_states` end_open t31 `state=2, locked=0, opened=1`；`goal_enter t43.7 x=3622.36 y=156.379 z=440.031 y_over_door=221.579 dist_goal=88.7332`；`teleports=[]`、`stall_warns=[]`、`script_errors=[]`。证明出生房→终点主路线连续、起点门与终点门自动打开、终点进入安全屋成功。

## 7. 打包、VPK 审计与 `final_packages`

- 打包复用最终 BSP/NAV：`_r672_work/logs/package_highrise_r672.log`、`package_city_r672.log` 均 exit 0（`build_type_campaign.ps1 -ReuseArtifacts -Package -Force`；脚本 `-Type` 枚举只有 `highrise`，city 包以 `-Type highrise -Name city` 复用同类战役链路）。
- 成品 VPK：

| 包 | 字节 | 条目 | 审计 | SHA256 | BSP 条目（B） | NAV 条目（B） |
|---|---:|---:|---|---|---|---|
| `highrise_campaign.vpk` | 454,718,557 | 150 | `ok=true, issues=[]` | `9aefa3a9f5ba1227116b10cc11364ba8e375a7c417fadde36c0c6806f5140250` | c3 55,045,024 / c2 63,059,356 / c1 66,670,696 | c3 13,792,000 / c2 20,592,040 / c1 11,709,740 |
| `city_campaign.vpk` | 454,711,642 | 150 | `ok=true, issues=[]` | `7b1bb3684ce94a6297612d80d3e5d456a716efdcc34a2036e76276b597553c42` | c3 55,042,792 / c2 63,057,052 / c1 66,668,380 | c3 13,792,000 / c2 20,592,045 / c1 11,709,740 |

- 审计 `logs/vpk_audit_r672.json`：`all_ok=true`，两包各 150 条目、`issues=[]`；`audit_vpk_r672.mjs` 校验全条目 CRC 及关键 BSP/NAV SHA256 与磁盘一致。
- 与 R671 备份对比：150 条目名称集合完全一致；仅 6 条大小变化 = 3 个 BSP（+10,868 / +10,709 / +1,927 B）和 3 个 NAV（−4,556,701 / −10,345,094 / −6,213,063 B），其余 144 条大小不变。两包各缩小约 21 MB，全部来自 NAV 可见性数据缩短。
- `final_packages` 已更新：`_r672_work/update_final_packages_r672.py` exit 0，更新两个 `*_campaign.vpk`、`SHA256SUMS.txt`、`README.md`（标题 `# L4D2 最新战役 VPK 统一归档（2026-12-29 R672 后）`，说明六图 112 件与 highrise_c1 整关自动走图 PASS）；`SHA256SUMS.txt` 共 9 包，逐包 SHA256 复核失配 0（`sums_entries=9, mismatch=[]`）。旧包备份在 `_r672_work/original/{highrise_campaign_r671.vpk（475,809,911 B）, city_campaign_r671.vpk（475,802,797 B）}`。

## 8. 六图 Console 实机复测与抓图目检

- 脚本 `_r672_work/run_console_retest_r672.py`→`logs/console_retest_r672.json`：`timestamp=20261229_091723`，**`all_pass=true`**，`addons_held=13 / restored=13`，`residual_process=[]`；六图 `load/pre/post/alive` 全 true，`Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad_final=[]`。

| 地图 | 用时（s） | 抓图（B） | Missing Hiding Spot | Corrupt navigation | console_bad_final |
|---|---:|---:|---:|---:|---|
| highrise_c1 | 37.1 | 2,170,327 | 0 | 0 | `[]` |
| highrise_c2 | 36.3 | 2,144,832 | 0 | 0 | `[]` |
| highrise_c3 | 36.3 | 2,033,615 | 0 | 0 | `[]` |
| city_c1 | 36.2 | 2,104,913 | 0 | 0 | `[]` |
| city_c2 | 36.3 | 2,144,904 | 0 | 0 | `[]` |
| city_c3 | 36.2 | 2,015,492 | 0 | 0 | `[]` |

- 抓图位置 `_r672_work/shots/{highrise,city}_c{1,2,3}_r672.png`（1280×720）；`logs/shot_metrics_r672.json` `all_ok=true`：

| 地图 | mean | std | over245 | dark16 |
|---|---:|---:|---:|---:|
| highrise_c1 | 83.09 | 50.10 | 0.0006 | 0.0276 |
| highrise_c2 | 76.93 | 43.45 | 0.0004 | 0.0413 |
| highrise_c3 | 77.70 | 28.02 | 0.0004 | 0.0185 |
| city_c1 | 86.01 | 49.48 | 0.0007 | 0.0171 |
| city_c2 | 76.94 | 43.46 | 0.0004 | 0.0414 |
| city_c3 | 78.85 | 26.87 | 0.0004 | 0.0123 |

- 拼板 `_r672_work/preview_r672_console_sheet.jpg`（437,643 B）已目检：六格均为真实游戏内 HUD 场景，无黑片、无条纹、无缺图。

## 9. 学习线产物与对照

- 只读学习线已完成，报告入库 `reports/r672_study_walk_pickup.md`（30,568 B，原稿 `_r672_study/R672_学习报告_自动走图与拾取验证.md`，来源 `_r672_study/R672_来源清单.json`，离线脚本 `r672_study_offline_route.py` 与 `route_highrise_c1_waypoints.json`）；全程只读，未启动游戏、未编译、未改锁/仓库工程文件。
- 主要学习结论：① 选 `highrise_c1` 做走图对象；② 用探针 BSP + VScript `CommandABot MoveToPosition` waypoint 链，必须 `sb_unstick 0`、拉大 `sb_enforce_proximity_range`、调大 `sb_debug_apoproach_wait_time` 防静默传送/提前结束；③ 不能对走图探针复用 `sb_stop 1` 或 `DisableTriggers()`；④ 终点检查点门洞 NAV 连通性要单独实测。
- 与主代理实测对照：学习线离线路线基于 R671 旧 NAV，给出 53 点并识别终点 25u NAV 缺口风险；主代理最终生成器补齐门外台阶后，按最终 NAV 生成 71 点（含两门点），首跑暴露旧的 73u 高差邻接边并停滞，规划器过滤后实走 71/71 到终点。学习线路线未直接作为最终验收路线。

## 10. 隐私复扫 / 提交 / 边界与下一步

- 隐私复扫：`_r672_work/privacy_scan_r672.py` 扫描本轮 5 个拟提交文件（`tool/coord2map.mjs`、`tool/lib/urban_supplies.mjs`、`reports/r672_six_maps_pickup_walk.md`、`reports/r672_six_maps_pickup_walk_stats.json`、`reports/r672_study_walk_pickup.md`），检查 Windows 用户目录、本机账户名、邮箱、账号标识类字段、密码/密钥与门禁令牌模式；结果 `_r672_work/logs/privacy_scan_r672.json`。
- 提交：仅精确 `git add` 上述 5 个文件，不带既有未跟踪的 `reports/navgen_*.json`、`reports/r148_campaign_*.json`；**本地提交，不 push**。
- **边界与后续队列建议**：
  1. 本轮只做 `highrise_c1` 一图单 BOT 全路线走图；其余五图未做整关走图，单 BOT 未覆盖 3 BOT 窄门/车道互相拥堵场景。
  2. NAV 邻接假边 area 1006（z=458）↔ area 642（z=531，落差 73u）未在正式 NAV 拓扑中清理，仅由走图规划器过滤；建议新增后续队列项复核并清理该高差邻接边，再复跑走图。
  3. R672 新 NAV 可见性列表长度/文件体积显著低于 R671/R668，完整性审计、console、可达性、拾取、走图全过但根因未定论；建议后续轮次做一次只读 NAV 对比/引擎日志学习确认是否正常。
  4. `city_c1` 首轮 4 件拾取 `picked=false` 与复跑 4/4 通过的事实已披露，探针时序偶发机制未定位；后续可在拾取探针加读后重试/稳定等待，减少单次假阴性。
  5. `_r672_work` 保留最终与历史证据：`out_r672/`、`logs/`、`walk_probe_archive/`、`original/`；未删除任何成品/源码；临时旧 NAV 对比件与归档目录可留作复核。

## 11. 证据文件索引

- 生成器/统计：`_r672_work/make_stats_r672.py`、`_r672_work/privacy_scan_r672.py`；统计 JSON `repo/reports/r672_six_maps_pickup_walk_stats.json`
- 烘焙/NAV：`_r672_work/bake_r672.py`、`logs/bake_all_r672.json`；`_r672_work/navgen_r672_one.ps1`、`run_navgen_all_r672.ps1`、`logs/navgen_r672_driver2.log`、`logs/navgen2/<map>/navgen_run_<map>.log`；`_r672_work/audit_nav_r672_all.py`、`logs/nav_audit_r672_all.json`
- 可达性：`_r672_work/audit_nav_reachability_r672_all.py`、`logs/nav_reachability_r672_all.json`
- 拾取：`_r672_work/run_pickup_final_all_r672.ps1`、`r672_pickup_final_each.py`、`r672_pickup_final_test.py`；`logs/pickup_test_r672final_<map>_each.json`、`logs/pickup_r672final_driver.log`、`logs/pickup_r672final_progress_city_c1.log`
- 走图：`_r672_work/make_walk_waypoints_r672.py`、`waypoints_highrise_c1_r672.json`、`r672_walk_probe.py`、`r672_walk_probe.nut.tmpl`；`logs/walk_r672_highrise_c1.json`；`walk_probe_archive/run1_stall_walk_r672_highrise_c1.json`
- 打包/审计：`_r672_work/audit_vpk_r672.mjs`、`logs/vpk_audit_r672.json`、`logs/package_highrise_r672.log`、`logs/package_city_r672.log`、`_r672_work/update_final_packages_r672.py`、`_r672_work/original/`、`final_packages/{highrise_campaign.vpk,city_campaign.vpk,SHA256SUMS.txt,README.md}`
- 实机/抓图：`_r672_work/run_console_retest_r672.py`、`logs/console_retest_r672.json`、`_r672_work/shot_metrics_r672.py`、`logs/shot_metrics_r672.json`、`_r672_work/shots/{highrise,city}_c{1,2,3}_r672.png`、`preview_r672_console_sheet.jpg`
- 学习：`reports/r672_study_walk_pickup.md`（原稿 `_r672_study/R672_学习报告_自动走图与拾取验证.md`）、`_r672_study/R672_来源清单.json`、`route_highrise_c1_waypoints.json`

---

**信心指数：8.3 / 10**（不低于 7 分；扣分项：NAV 可见性体积下降根因未定论（−0.4，该子项自评 5.5/10，低于 7 已标注不确定）；`city_c1` 首轮 4 件 `picked=false` 的时序机制未定位（−0.4，该子项自评 6.0/10，低于 7 已标注不确定）；NAV 73u 高差邻接假边未在正式 NAV 清理、仅规划器过滤（−0.3）；仅 `highrise_c1` 单 BOT 走图、未覆盖 3 BOT 拥堵压力（−0.3）；学习线离线路线基于旧 NAV 需与最终实测对照（−0.1）；其余结论均有 `_r672_work/logs` 机器产物支撑（+0.0）。）