# R675：城市/高楼检查点关 FinaleTrigger 提前结算修复、全链重建与 c1→c2→c3 真实战役回归报告

- 日期：2026-12-29（自动巡航轮次，本机 Windows）
- 范围：`city_campaign.vpk` / `highrise_campaign.vpk` 的 c1/c2 检查点关提前 `GoToIntermission` 缺陷修复；生成器最小修复；六图全链构建/烘焙/NAV/VPK 重打；四次真实战役换关回归 + 两次 c3 终局回归；`ReturnBlock/ReturnNav/MapDirector` 惰性接线审计；只读学习线 1 条。
- 性质：**缺陷修复 + 全链重建 + 实机回归轮**；修改生成器 2 个脚本，重建并重打两套战役 VPK，未改 c3 终局玩法语义与三条惰性接线。
- 统计口径：全部数字来自 `_r675_work/logs/` 机器产物、`_r675_work/out_r675` 文件实际大小/SHA256 与仓库 git 记录；完整汇总见 `reports/r675_campaign_finale_transition_fix_stats.json`（下文简称 `stats`）。

## 0. 用户要求 / 主代理裁定 / 子代理建议（区分口径）

- **用户要求（QUEUE R675）**：① 只读核对 `city_campaign.vpk` mission/VScript 与 c1/c2 的 `FinaleTrigger→FinaleRelay→TruckCheck/TruckEngine→FinaleRelay2→FinaleEnd(game_end)` 在真实 campaign 模式下是否会在首名幸存者进安全屋时提前 `GoToIntermission`（静态审计 + 必要时实机）；② 确认缺陷后出最小修复（限定真正 finale 地图或改为全员到齐/换关判定），全链重建受影响图与 VPK 并回归 `c1→c2→c3`；③ 核查 `ReturnBlock/ReturnNav/MapDirector` 惰性接线，避免盲修引入实心阻挡；④ 报告+统计+隐私+本地提交（不 push）+至少 1 条只读学习线。
- **主代理裁定**：
  1. **缺陷真实存在且由生成器造成**：c1/c2 是有 `--next-map` 的检查点关，却被 R564 的“城市三关强制救援关”规则或 `finaleChance=0.18` 抽签赋予 `finaleRescue`，`isFinale` 分支同时保留 `FinaleTrigger→…→FinaleEnd(game_end)` 并跳过 `finale_end_trigger→changelevel`，首名幸存者进安全屋即 intermission 全局冻结。修复后 R675 判 **DONE**。
  2. **最小修复方案**：`coord2map.mjs` 对所有主题凡有有效 `nextMap`（trim 后非空且非 `credits`）即强制 `finaleRescue=false; finaleChance=0`；无有效下一关时城市/高楼末关仍强制 `finaleRescue=true`；`build_type_campaign.ps1` 对 `Next≠''` 的检查点关追加 `--finale-chance 0`。**优先沿用生成器既有检查点换关 `finale_end_trigger→point_servercommand changelevel nextMap`**，不把 c1/c2 改成官方 `info_changelevel`（学习线确认后者依赖 nav `SPAWN_CHECKPOINT`/checkpoint 门/全员齐集等硬门控，未打通前不可盲换）。
  3. **三条惰性接线仅审计不修**：`ReturnBlock.SolidityOn`、`ReturnNav.Enable`/`StartDisabled`、`MapDirector` 均与当前 L4D2 类输入/实体名不符，当前全部不生效；若直接“修正名字”会把 1408×1408 大盒实体化/封锁 NAV，或把 `ForceSurvivorPositions` 发给真实 `director` 导致全员被传送锁位。保留现状并转后续设计项，不在本轮盲修。
  4. **学习线建议已吸收**：学习线指出城市/高楼的限定规则会漏掉 `metro/island/wheat/maze` 被直接调用且未传 `--finale-chance 0` 的场景；主代理在回归完成后把 `_hasNextMap` 清零规则提升为全主题通用，并用 VMF-only 复验城市/高楼六图 VMF 与正式产物逐字节一致。
- **子代理建议（只读学习线 `o_000S6xtlXUo`）**：报告 `reports/r675_study_campaign_finale_transition.md`（182 行/32,244 B）、来源 `reports/r675_study_campaign_finale_transition_sources.json`（14,634 B），未启动游戏、未编译、未改仓库。核心结论：
  - L4D2 的 `trigger_changelevel/info_changelevel` 均为 `InfoChangelevel`，官方检查点换关有全员在 `SPAWN_CHECKPOINT` nav 区、无丧尸、checkpoint 门全关等硬门控，并经 `OnBeginChangeLevel` 保存幸存者血量/装备/BOT（信心 9/10）；`point_servercommand changelevel` 走 `Host_Changelevel`，能换图但不继承状态（状态不继承 8/10；主机自动随新的 `Map:` 载入已由本轮实机确认）。
  - `game_end→EndGame→GoToIntermission` 打印 `Going to intermission...`、全员 `FL_FROZEN`，`mp_chattime` 后回退 nextlevel/mapcycle/当前图，不自动进下一章（9/10）。
  - 官方 finale 核心是 `trigger_finale`（studio 模型、`+USE`、全员在 `SPAWN_FINALE` 区）与 `entireteam=2 + OnEntireTeamStartTouch` 上车门控；现 c3 的 `trigger_multiple + OnStartTouch` 仍会在首名幸存者处提前触发结算（9/10）。
  - 三条死接线：`func_brush` 无 `SolidityOn`（现版 FGD/server.dll 均无，9/10）；`func_nav_blocker` 无 `StartDisabled`/`Enable`，只有 `BlockNav/UnblockNav`（9/10）；`MapDirector` 不存在，`info_director` 实际 targetname=`director`，命中 `ForceSurvivorPositions` 会传送+锁位+隐藏 HUD（9/10）。
  - 明确低于 7 分未实测项：`info_changelevel` 在自动 nav 管线能否生效 5/10；现版 `BlockNav(string)` 参数语义 6/10；`SolidityOn` 兼容别名 3/10。

## 1. 静态审计与修复前真实战役复现

### 1.1 mission / VScript / VPK 静态审计（`stats.static_audit`、`stats.vpk_audit`）

- 两套 VPK 各 150 条目，全部条目 CRC/读写/BSP/NAV 长度与 SHA256 一致（`issues=[]`、`all_ok=true`）。
- `missions/city.txt` 仅包含 `city_c1/city_c2/city_c3` 地图列表与 LoadingScreen 海报；`scripts/vscripts/urban_random.nut` 147 行仅做随机锁门/灯闪/雷暴/群潮强化/PanicEvent，**无任何 finale/game_end/changelevel 覆盖**。因此结束链只来自 VMF 实体，不是 mission/VScript 逻辑。
- 修复前 c1/c2（city 与 highrise 相同）：存在 `FinaleTrigger`、`FinaleEnd(game_end)`，**不存在** `finale_end_trigger`/`finale_endcmd`；c3 仍为救援终局链（`FinaleTrigger`/`FinaleEnd`）。
- 修复后 c1/c2：`FinaleTrigger`/`FinaleEnd` 消失，新生成 `finale_end_trigger`（`trigger_multiple`）→ `finale_endcmd`（`point_servercommand`）`Command changelevel city_c2/city_c3`（highrise 同名对应）；c3 与 R672 VMF 逐字节一致（SHA256 前缀 `afdc4c918029862c`），保持原救援终局链。

### 1.2 修复前实机复现（`stats.pre_fix_reproduction`）

在真实 campaign 入口启动 `city_c1`，保留地图原结束链不做任何禁用：

- BOT 于 `t=39.9s` 进入安全屋 `area 304`（坐标 `(3633.66,146.388,440.031)`，`inside=1,near=1`，`dist_goal=86.36`，`cheat=0`），71/71 waypoint 完成；
- 命令行 81 行为 `Map: city_c1`，第 439 行为 `Going to intermission...`，`hit_delay_sec=47.7`、`elapsed_sec=58.9`；
- 全程没有 `Map: city_c2`，`intermission_seen=true`、`map_next_seen=false`，`teleport_count=0`、`stall_warn_count=0`、`script_errors=[]`。
- 与 R674 只读学习线结论一致：首名幸存者进安全屋即触发 `FinaleEnd(game_end)`，整局被 intermission 冻结，**无法进入下一关**。

## 2. 生成器最小修复与全链重建

### 2.1 代码修改（`stats.code_changes`）

| 文件 | 修改 | 作用 |
|---|---|---|
| `tool/coord2map.mjs`（约 527-546 行） | 计算 `_hasNextMap = nextMap.trim() 非空且 != credits`；所有主题若 `_hasNextMap` 则 `opt.finaleRescue=false; opt.finaleChance=0`；否则城市/高楼（非 metro/island/farm/maze）仍强制 `finaleRescue=true` | 检查点关不再生成救援链，`isFinale` 必假；末关/单图保持原救援终局 |
| `tool/build_type_campaign.ps1`（约 1219-1221 行） | `$L.Next -ne ''` 时调用 coord2map 追加 `--next-map $L.Next --finale-chance 0` | 构建入口双保险，杜绝随机抽签复活救援关 |

- 两处改动均带中文注释。
- **VMF-only 验证（修复前逻辑，city/highrise 各三关）**：c1/c2 的 VMF 从 `FinaleTrigger` 切回 `finale_end_trigger→finale_endcmd(Command changelevel nextMap)`；c3 与 R672 VMF 逐字节一致；c1/c2 world_brushes 保持 6216/5881（只改实体输出，不改 geometry），c3 world_brushes 6897 不变。
- **学习线吸收后的通用化复验（全主题 `_hasNextMap` 规则）**：`vmftest_city_final` 与 `vmftest_highrise_final` 重新 VMF-only 生成六图（`-NoCompile -Force`，exit=0），六图 VMF SHA256 与 `out_r675` 正式 VMF **全部一致**（`stats.post_study_hardening`），证明通用化对已验收成品零字节改动。

### 2.2 构建、烘焙与 NAV 对齐（`stats.final_maps`、`stats.bake`、`stats.nav_audit`）

- `city` 与 `highrise` 正式构建 exit=0（日志 `logs/build_formal_city_r675.log`、`logs/build_formal_highrise_r675.log`）；c3 VMF 与 R672 相同，复用 R672 烘焙 `BSP/NAV`（最终 highrise_c3 BSP 55,045,024 B SHA256 前缀 `82f927b745d34137`、NAV 13,792,000 B SHA256 前缀 `760d2d1b506cdceb`；city_c3 BSP 55,042,792 B、NAV 13,792,000 B），fresh prebake c3 归档至 `archive/prebake_c3/`。
- 四张 c1/c2 重新编译后做 cubemap 烘焙（`logs/bake_all_r675.json`）：4/4 `ok=true`、`sample_16_seen=true`、`residual_process=[]`、addons held/restored=13/13：

| 图 | 烘焙前 BSP（B） | 烘焙后 BSP（B） | 最终 NAV（B） |
|---|---:|---:|---:|
| city_c1 | 46,808,664 | 66,651,904 | 11,709,740 |
| city_c2 | 43,199,556 | 63,043,068 | 20,592,045 |
| highrise_c1 | 46,810,976 | 66,654,224 | 11,709,740 |
| highrise_c2 | 43,201,856 | 63,045,376 | 20,592,040 |

- 四张 c1/c2 的 NAV 复制 R672 基线（几何仅实体增删，不动主路网），再按最终烘焙 BSP 尺寸对齐 NAV 尾部的 bsp size 字段；最终尺寸见上表。修复后的 NAV/BSP bsp-size 全部匹配（`bsp_size_mismatch_total=0`）。
- 六图 NAV 审计 `logs/nav_audit_r675_all.json`：6/6 `ALL_PASS`，`issue_rows=0`、`dangling_spot_total=0`；city/highrise c1/c2/c3 的 areas/components/main_share 分别为 6603/85/0.9671、8766/76/0.9774、6956/81/0.9728。
- 补给可达审计 `logs/nav_reachability_r675_all.json`：6 图、112/112 补给 NAV 验证通过（highrise 56/56、city 56/56），safehouse 在 main component 6/6，`ALL_PASS`。
- 最终六图 BSP/NAV/VMF 的完整 SHA256 见 `stats.final_maps`。

### 2.3 打包与 final_packages（`stats.vpk_audit`、`stats.final_packages_update`）

- `build_type_campaign.ps1 -ReuseArtifacts -Package -Force -DeployAssets` 两套 exit=0（`logs/package_city_r675.log`、`logs/package_highrise_r675.log`）。
- `city_campaign.vpk`：454,681,182 B，SHA256 `0db7b018fca24ba4abb47c48123b5c9c06a3cb7667d6e2b53ce7a6d89aa28e5d`，150 条目。
- `highrise_campaign.vpk`：454,688,105 B，SHA256 `d92efd4e245a4c0b1e1b4960d3faae5a60062f603f29af0aa7dc17d79ad78813`，150 条目。
- VPK 审计 `logs/vpk_audit_r675.json`：两包 `all_ok=true`、`issues=[]`，逐条目 CRC、读写、BSP/NAV 长度与 SHA 一致。
- `final_packages/` 已更新两包（旧 R672/R671 包备份到 `_r675_work/original/`），README/SHA256SUMS 更新，`SHA256SUMS` 9 包复核 `all_ok=true`（`logs/final_packages_update_r675.json`）。

## 3. 修复后真实战役实机回归（`stats.post_fix_regression`）

探针要点：启动 `city_c1/c2/highrise_c1/c2/c3` 真实 campaign 流程，**不禁用地图结束链**，以控制台 `Map:` 下一关与 `Going to intermission...` 作为真实语义判据；`teleports=0`、`script_errors=[]` 为硬门禁。探针本轮两处调整：① `near_enough` 从 `last_wp >= total-15` 放宽到 `total-25`（`finale_end_trigger` 是 ±700u 大盒，BOT 在到终点 waypoint 前就进盒换关）；② `--expect intermission_repro` 不再要求/复制 `next` 图 BSP/NAV（c3 无下一关）。

| 回归项 | 结果 | 到达 waypoint | 命中/耗时 | intermission | 换入下一关 | teleport / stall / detour / script_errors |
|---|---|---|---:|---|---|---|
| 修复前 `city_c1` | 复现缺陷 | 71/71（goal area304） | 47.7s / 58.9s | **true**（console L439） | 无 `Map: city_c2` | 0 / 0 / 0 / [] |
| `city_c1→city_c2` | **PASS** | 57/71（last idx 56） | 40.92s / 53.5s | **false** | `Map: city_c2`（L391；changelevel L350） | 0 / 0 / 0 / [] |
| `city_c2→city_c3` | **PASS** | 65/81（last idx 64） | 108.2s / 119.3s | **false** | `Map: city_c3`（L666；changelevel L622） | 0 / 0 / 7 / [] |
| `highrise_c1→highrise_c2` | **PASS** | 57/71（last idx 56） | 41.16s / 52.3s | **false** | `Map: highrise_c2`（L394；changelevel L353） | 0 / 0 / 0 / [] |
| `highrise_c2→highrise_c3` | **PASS** | 65/81（last idx 64） | 102.69s / 113.8s | **false** | `Map: highrise_c3`（L670；changelevel L626） | 0 / 1（t=44.4 idx55 瞬态，已自恢复）/ 10 / [] |
| `city_c3` 终局 | **PASS** | 61/61（goal t=81.2，area189 inside=1 near=1） | 91.15s / 102.3s | **true**（console L548，无下一关） | 无（末关） | 0 / 0 / 4 / [] |
| `highrise_c3` 终局 | **PASS** | 61/61（goal t=73.8，area189 inside=1 near=1） | 83.86s / 95.0s | **true**（console L530，无下一关） | 无（末关） | 0 / 0 / 2 / [] |

- 四条检查点关均出现真实 `---- Host_Changelevel ----` 与下一关 `Map:`，且**均无** `Going to intermission...`；修复前同一探针确凿出现 intermission，形成对照。
- 两图 c3 保持原救援终局语义，首名 BOT 进 safehouse 后 `Going to intermission...` 且没有下一关——与设计一致，不再被误判为“卡死”。`--expect intermission_repro` 是探针历史命名，语义为“末关应走救援结算”。
- c2 探针路线调整（**未改地图/NAV/BSP**）：`city_c2` 原路线在 `idx53` 从 `area 11174`（平地面笔刷顶 z=520）跨向 `area 563`（中心 `(200,-12.5,501.49)`，斜坡顶 z≈506）存在约 14u 下行台阶沿，BOT 在 `(179.253,-109.138,520.031)` 卡住（`campaign_post_city_c2.json`：`not_near_end`，stall=1、detour=10）；把 `idx53` 替换为相邻 `area 11131`（中心 `137.5,-112.5,516.0`，落差约 4u）生成 `waypoints_{city,highrise}_c2_r675_v2.json` 后通过。`city_c2` v2 首次运行也到达了 `city_c3`，但旧阈值 `total-15` 把 `last_wp=64/81` 误判为 `not_near_end`（`campaign_post_city_c2_v2.json`）；放宽到 `total-25` 后 `v2b` 正式 PASS。
- 回归后环境检查：游戏 addons 仍 13 个，六图 loose BSP/NAV 无残留，`r675_campaign_probe.nut` 无残留，无 L4D2/vbsp/vvis/vrad 进程。

## 4. 惰性接线审计（只审计不修，`stats.inert_wiring_verdict`、`stats.static_audit.maps.city_c3.c3_inert_wiring`）

c3 的 `FinaleRelay.OnTrigger` 输出：`SurvivorPosForce.Trigger`、`SurvivorPosRelease.Trigger`、`TruckCheck.Enable`、`TruckEngine.Start`、`ReturnBlock.SolidityOn`、`ReturnNav.Enable`；其中 `SurvivorPosForce/Release` 的 `OnTrigger` 目标为 `MapDirector` 的 `ForceSurvivorPositions/ReleaseSurvivorPositions`。

| 实体 | 现有配置 | L4D2 真实输入/实体核对 | 现状态与盲修风险 |
|---|---|---|---|
| `ReturnBlock` | `func_brush`，`StartDisabled=1`，`solidity=0`；R674 实测 city_c1 同类实体 AABB `x2991.38..4399.38, y-577.2..830.8, z420..580`（1408×1408×160） | `func_brush` 输入仅 `Enable/Disable/Toggle/SetExcluded/SetInvert`，**无 `SolidityOn`**；`solidity=0` 为 Never solid | 当前惰性不生效；若改成 `Enable` 或 `Toggle`，整块 1408×1408 大盒会把终点/电台周边填成实心，可能卡死撤离路径 |
| `ReturnNav` | `func_nav_blocker`，`StartDisabled=1`，`teamToBlock=2`，与 ReturnBlock 同 AABB | `func_nav_blocker` 仅 `BlockNav/UnblockNav` 输入，**无 `StartDisabled` key、无 `Enable` 输入**；Spawn 不自动阻塞 NAV | 当前惰性不生效；若改成 `BlockNav`，会把 1408×1408 范围 NAV 整片封掉（只挡 BOT 寻路，不挡真人物理） |
| `MapDirector` | `SurvivorPosForce/Release` relay 输出目标 `MapDirector` | 地图仅 `info_director targetname=director`，全图无 `MapDirector`；`info_director` 的 `ForceSurvivorPositions/ReleaseSurvivorPositions` 存在且会 `Teleport`+`EnableControl(false)`+锁位+隐藏 HUD | 当前输出悬空不生效；若改目标为 `director`，首名幸存者进安全屋就会把全员传送/锁位，破坏正常游戏 |

**裁定**：c1/c2 修复后已不再生成 `ReturnBlock/ReturnNav`（`new_has` 为 false），仅 c3 保留。三条死接线当前不生效且不阻塞 c3 结算，本轮**不盲修**；后续若要让“封回头路”真正生效，必须重新设计触发范围/时机（缩小 AABB、在全员到位后 `BlockNav`、删除 `MapDirector` 输出而不是改名），并以独立轮次实机验收。

## 5. 验收自评

| 验收判据 | 结果 | 证据 |
|---|---|---|
| ① 静态审计真实 campaign 是否提前 intermission，必要时实机 | **DONE**：mission/VScript 无覆盖；修复前 `city_c1` 实机 `Going to intermission` + 无 c2 | `stats.static_audit`、`stats.pre_fix_reproduction` |
| ② 确认缺陷后最小修复 + 全链重建 + 回归 c1→c2/c3 | **DONE**：生成器修复；city/highrise 六图编译/烘焙/NAV/VPK；四条换关 PASS + 两条 c3 终局 PASS | `stats.code_changes`、`stats.final_maps`、`stats.post_fix_regression` |
| ③ 核查 ReturnBlock/ReturnNav/MapDirector，避免盲修 | **DONE**：源码+FGD+地图实体三方核对，列出盲修风险，决定保留现状并转后续 | `stats.inert_wiring_verdict`、学习报告 §3/§5 |
| ④ 报告+统计+隐私+本地提交（不 push）+≥1 只读学习线 | **DONE**：本报告+`r675_campaign_finale_transition_fix_stats.json`+学习报告/来源 JSON；隐私复扫 0 命中；本地提交见 `STATE.md`/git log | 本文件、`stats.privacy_scan`、学习报告 |

## 6. 遗留风险与后续（不阻塞 R675）

1. **检查点换关是“引擎级 changelevel”而非官方战役转场（状态不继承）**：`finale_end_trigger→changelevel` 能真实换到下一关并已实测（主机随新图加载），但不会保存上关血量/背包/BOT 状态，也不走 `OnBeginTransition` 暂停；升级官方 `info_changelevel` 需补齐 `nav SPAWN_CHECKPOINT`、`info_landmark`、`prop_door_rotating_checkpoint` 全套，留待后续专轮（学习线对此当前 nav 管线可用性信心 5/10，<7）。
2. **`finale_end_trigger` 触发盒较大（±700u）**：本轮只回归 BOT 直线走图；真人玩家若从侧面提前闯入触发盒可能提前换图。是否缩小触发盒/改 `entireteam=2` 门控，留待玩法精修轮实机验证（当前未实测，信心 6.5/10，<7；常规按路线到安全屋不受影响）。
3. **c3 终局仍是“首名幸存者触发 `trigger_multiple` + `game_end`”降级方案**：没有官方 `trigger_finale` 的波次/坦克/credits，后续若要升级需走学习报告 §2/§5 的 `trigger_finale` + `SPAWN_FINALE` + `entireteam=2` 路线，且需先解决 nav `SPAWN_FINALE` 区。
4. **三条惰性接线仍在 c3 存在**：当前无害但属于死配置，后续按 §4 设计清理。

## 7. 本轮交付物路径与复算索引

- 生成器：`repo/tool/coord2map.mjs`、`repo/tool/build_type_campaign.ps1`
- 报告/统计/学习：`repo/reports/r675_campaign_finale_transition_fix.md`、`r675_campaign_finale_transition_fix_stats.json`、`r675_study_campaign_finale_transition.md`、`r675_study_campaign_finale_transition_sources.json`
- 最终包：`D:\L4D2_Work\final_packages\city_campaign.vpk`、`highrise_campaign.vpk`、`README.md`、`SHA256SUMS.txt`；构建输出 `_r675_work/out_r675/{city,highrise}/`
- 证据日志：`_r675_work/logs/{static_audit,vpk_audit,nav_audit_r675_all,nav_reachability_r675_all,bake_all,final_packages_update,privacy_scan}_r675.json`；六轮回归 `campaign_pre_city_c1.json`、`campaign_post_{city_c1,city_c2_v2b,highrise_c1,highrise_c2,city_c3_finale,highrise_c3_finale}.json` 及同名 `*_console.log`/`*_positions.log`；中间失败记录 `campaign_post_city_c2{,_v2}.json`
- 探针/脚本：`_r675_work/r675_campaign_probe.py`、`r675_campaign_probe.nut.tmpl`、`bake_r675.py`、`scripts/{audit_r675,audit_nav_r675,audit_nav_reachability_r675,build_stats_r675,privacy_scan_r675}.py`、`audit_vpk_r675.mjs`、`update_final_packages_r675.py`
- 学习线原始目录：`_r675_study/`（含 `vmf_entity_dump.py`、`r675_verify_vmf.py`、`sources_r675.json`、正式报告）

## 8. 信心评分

| 结论 | 信心 |
|---|---:|
| 缺陷根因：c1/c2 `FinaleTrigger→…→FinaleEnd` 在真实 campaign 首名进安全屋即 `GoToIntermission` | 9.8/10 |
| 生成器最小修复正确，city/highrise 六图 VMF/VPK 与修复逻辑一致，VMF-only 通用化复验逐字节无回归 | 9.6/10 |
| 四条 c1→c2→c3 真实换关 + 两条 c3 终局回归结果可重复（探针日志/控制台/NAV 审计齐全） | 9.5/10 |
| `ReturnBlock/ReturnNav/MapDirector` 惰性接线判定与“不盲修”裁定 | 9.5/10 |
| 帧级换关后新图 HUD/装备连续性（`changelevel` 非官方转场，状态不继承） | 8.5/10 |
| 真人非按路线提前闯入 ±700u `finale_end_trigger` 的风险未实测 | **6.5/10（<7，标注）** |
| 官方 `info_changelevel + nav SPAWN_CHECKPOINT` 自动管线可行性未实测 | **5/10（<7，沿用学习线标注）** |
| 现版 `func_nav_blocker BlockNav(string)` 参数语义未实测 | **6/10（<7，沿用学习线标注）** |
| 本轮整体验收 | 9.5/10 |