# R679 c3 官方终局链正式链路烘焙 / VPK 与真实玩法验证报告

- 日期：2026-12-29
- 轮次性质：L4D2 精修自动巡航（本机 Windows，门禁 token `f1881223b1ed`；本地提交，不 push）
- 承接：R677 c3 官方终局链升级与 R678 正式链路检查点转场推广（HEAD `bad27733448aef9cf44e7c17d7b3fca747cd7f0e`）
- 综合信心：**8.5/10**（边界项均 ≤7 并在 §10 单独标注）

## 0. 结论摘要

R679 完成了 city/highrise c3 官方终局链的根因修复、正式链路重建/烘焙/nav_generate/VPK/最终包，以及**双图各两条（normal + edge）真实玩法探针 4/4 PASS** 与 **city_c3 真人碰撞走图 PASS**。关键结果：

| 项目 | 结果 | 验证来源 |
|---|---|---|
| 静态审计六图 | 132/132 checks PASS，all_ok=true（六图合计 132/132：c1/c2 各 17、c3 各 32） | `_r679_work/logs/static_audit_r679.json` |
| 两套 c3 烘焙 | city_c3 / highrise_c3 均 ok=true、load_ok、f7_seen、sample_16_seen、console_has_error=false | `_r679_work/logs/bake_all_r679.json` |
| 两套 c3 NAV | nav_generate exit=0，city_c3 20,000,463 B / highrise_c3 20,000,488 B；`ALL_DONE all_ok=True` | `_r679_work/logs/navgen_r679_driver.log` |
| city_c3 normal | **PASS** elapsed=207.0s：+USE、4 波、2 Tank、BOT 3/3 入环 7s、保存 4 / 遗留 0、FINALE_WON、Start/FinishScenarioExit | `logs/flow_probe_result_city_c3.json` |
| city_c3 edge | **PASS** elapsed=206.6s：4 波、2 Tank、存活 1/1 入环 4s、保存 2 / 遗留 2、FINALE_WON、离图 | `logs/flow_probe_result_city_c3_edge.json` |
| highrise_c3 normal | **PASS** elapsed=204.4s：4 波、2 Tank、BOT 3/3 入环 6s、保存 4 / 遗留 0、离图 | `logs/flow_probe_result_highrise_c3.json` |
| highrise_c3 edge | **PASS** elapsed=206.7s：4 波、2 Tank、存活 1/1 入环 4s、保存 2 / 遗留 2、离图 | `logs/flow_probe_result_highrise_c3_edge.json` |
| 真人碰撞走图 city_c3 | **PASS** 31.3s：真实 W/S/E 按键+鼠标转向，t=9 进入环带（area 14296 / 3988），1 次 E 打开终局屋关闭的门 | `logs/collision_walk_result_city_c3.json` |
| VPK 与最终包 | 两套 VPK 各 150 条目全 CRC+SHA 通过；`final_packages` 已更新，9 包复核 mismatch=[] | `logs/vpk_audit_r679.json`、`logs/final_packages_update_r679.json` |

## 1. 用户要求 / 主代理裁定 / 子代理建议

- **用户要求**：完成 R679 队列项「c3 官方终局链正式链路烘焙/VPK 与真实玩法验证」：②真实 `+USE` 触发 `CFinaleTrigger::Use`；③实测 Director 完整四波 + 两次 Tank 阶段与 `env_outtro_stats.RollStatsCrawl`/离图结算；④真实 BOT 自行寻路进入 `TruckCheck` 环带、倒地/缺席边界、G4 直连评估、补真人碰撞走图；⑤报告+统计+隐私+本地提交+≥1 只读学习线。质量优先、代码带中文注释、本地提交不 push、技术分歧由主代理裁定。
- **主代理裁定**：
  1. c3 终局 `TruckCheck.OnEntireTeamStartTouch` 直连 `FinaleTrigger.FinaleEscapeForceSurvivorPositions`（G4），依靠 `pCaller=CBaseTrigger` 只收集触碰且存活者的源码语义，避免 relay 回退收集全队导致环外倒地/缺席者被算作已登车；`FinaleBoardRelay` 保留 2.5s `FinaleEscapeFinished` 与 12.5s `RollStatsCrawl`。
  2. `attr_rescue_vehicle` 救援区盒改为 `[tx-176, ty-233, finFloorTop-36] → [tx+154, ty+211, finFloorTop-1]`（坐标 `4110.41,2776.11,447 – 4440.41,3220.11,482`），使 0x8000 只覆盖 9 个 z=463 平地救援区且中心全在 `TruckCheck` 环带内；车顶/斜坡 483+ 区不再被误标，消除 `GetRescueVehicleArea()` 选中环外区导致 BOT 绕行 72 跳的问题。
  3. 非海岛终局关（c3）取消终点屋 `attr_checkpoint_room`/`attr_nomobs_room`（CHECKPOINT|NO_MOBS 会使 `ZombieManager::AccumulateSpawnAreaCollection` 剔除刷怪区），`attr_finale_room`（0x40）扩至终局屋及周边 `[ex-900, ey-900, z0] – [ex+240, ey+900, z0+600]`，保证 `m_finaleSpawnSet` 非空且 `AreAllSurvivorsInFinaleArea` 仍只识别终局屋附近。
  4. 探针 `OUTRO_TIMEOUT` 由 75s 提至 150s（官方 `statscrawl.cpp` 默认滚动约 57s 加标题/淡出，实测 `OUTRO_TICK t=85` 才结束）。
- **子代理建议**：本轮只读学习线（`_r679_study/`）给出的源码事实被采纳用于根因定位：`CFuncNavAttributeRegion` 按 NAV 区整体 AABB 判重叠、`GetRescueVehicleArea()` 按最深 parent 链选救援区、官方 `FinaleEscapeForceSurvivorPositions` 的 `pCaller` 语义、`statscrawl` 默认时长等，详见 `reports/r679_study_finale_chain.md`。

## 2. 代码与生成器改动（全中文注释）

`tool/coord2map.mjs`（git diff +53/−19，单文件已跟踪改动）：

1. `_officialFinaleShed = isRescue && opt.finaleRescue === true && !opt.island`：c3 不再生成 `attr_checkpoint_room` 与 `attr_nomobs_room`；起点安全屋保持 R678 的 `2176(PLAYER_START|CHECKPOINT)`，c1/c2 不变。
2. `attr_finale_room`（spawnflags=64）：由 `[ex-200, ey-200, finZ0]–[ex+200, ey+200, finZ0+88]` 扩为 `[ex-900, ey-900, finZ0]–[ex+240, ey+900, finZ0+600]`。
3. `attr_rescue_vehicle`（spawnflags=32768）：由 `[tx-180, ty-245, finFloorTop-36]–[tx+180, ty+245, finFloorTop+6]` 收为 `[tx-176, ty-233, finFloorTop-36]–[tx+154, ty+211, finFloorTop-1]`。
4. `TruckCheck` 输出新增直连 `FinaleTrigger.FinaleEscapeForceSurvivorPositions`；`FinaleBoardRelay` 删除 `OnTrigger→FinaleEscapeForceSurvivorPositions`，只保留 2.5s `FinaleEscapeFinished` 与 12.5s `RollStatsCrawl`。

## 3. 正式链路重建、烘焙、NAV 与静态审计

- **构建**：`build_type_campaign.ps1 -Type highrise -Name <city|highrise> -Center 22.8170,108.3665 -Radius 120 -OutDir _r679_work/out_r679/<type> -Compile -Force` 两套 exit 0，日志 `logs/build_formal_city_r679b.log` / `logs/build_formal_highrise_r679b.log`（尾行 `##PROG|100|三关战役完成（3/3）`）。
- **烘焙**：`logs/bake_all_r679.json` all_ok=True（时间 20261229_182548）：city_c3 prebake 35,187,424 → baked 55,031,004 B（53.4s）；highrise_c3 35,189,652 → 55,033,240 B（51.4s）；均 load_ok/f7_seen/sample_16_seen=true、console_has_error=false。
- **NAV**：`run_navgen_c3_r679.ps1` 日志 `logs/navgen_r679_driver.log`：city_c3 exit=0 nav_bytes=20,000,463；highrise_c3 exit=0 nav_bytes=20,000,488；`ALL_DONE all_ok=True`。新 NAV 已复制到 `out_r679/city`、`out_r679/highrise`。
- **静态审计**（`logs/static_audit_r679.json`，`scripts/static_audit_r679.py`）：六图全部 all_ok=true，合计 132/132：

| 地图 | 类型 | checks | VMF bytes | BSP bytes | NAV bytes | NAV areas | main_share |
|---|---|---:|---:|---:|---:|---:|---:|
| city_c1 | checkpoint | 17/17 | 11,432,008 | 66,651,348 | 16,244,186 | 6,585 | 0.941838 |
| city_c2 | checkpoint | 17/17 | 10,775,571 | 63,042,680 | 30,892,010 | 8,752 | 0.954639 |
| city_c3 | finale_c3 | 32/32 | 12,651,753 | 55,031,004 | 20,000,463 | 6,955 | 0.950971 |
| highrise_c1 | checkpoint | 17/17 | 11,432,028 | 66,653,684 | 16,239,831 | 6,585 | 0.941838 |
| highrise_c2 | checkpoint | 17/17 | 10,775,591 | 63,045,004 | 30,897,280 | 8,752 | 0.954639 |
| highrise_c3 | finale_c3 | 32/32 | 12,651,757 | 55,033,240 | 20,000,488 | 6,955 | 0.950971 |

- c3 关键实体/属性计数（两图一致）：`func_nav_attribute_region=4`，属性值集合 `["2176","8192","64","32768"]`；`trigger_finale=1`、`env_outtro_stats=1`、`info_survivor_position=8`、`logic_auto=2`、`logic_relay=4`、`trigger_multiple=1`、`info_changelevel=0`；`TruckCheck` 两条输出（含 G4 直连）；`FinaleBoardRelay` 含 2.5s 与 12.5s、无 Force 输出；死类/死名/悬空输出均为 0。
- c3 NAV 几何（两图一致）：`finale_0x40_count=243`、`finale_overlap_checkpoint_count=0`、`end_room_checkpoint_count=0`、`end_room_nomobs_count=0`、`start_0x880_count=3`、`rescue_0x8000_count=9`、`rescue_0x8000_inner_count=9`、`bfs_seen=278`；检查 `nav_rescue_0x8000_safe_ring_ge_8=true`，9 个救援区 id 为 `12740,12718,894,1353,1984,3985,3986,3988,14296`（全部 spawn_attr=0x8040、中心 z≈463 且位于 TruckCheck 环带内）。

## 4. 真实玩法链探针（normal × edge，双图 4/4 PASS）

探针：`_r679_work/r679_finale_flow_probe.py` + `r679_finale_flow_probe.nut.tmpl`（通过注入 `logic_script` 到临时 BSP 副本，不动正式地图；主机真实鼠标/按键触发 `+USE`）。四条探针结果：

| 探针 | ok / elapsed | +USE | 波次 | Tank 阶段 | VEHICLE_READY | BOT 入环 | 保存/遗留 | FINALE_WON | 离图 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| city_c3 normal | true / 207.0s | REAL_USE_OK dt=1 | 4（t=3/18/37/53） | 2（t=30/66） | dt=68s | 3/3，dt=7s | 4 / 0 | t=2 | Start+Finish exit，OUTRO_TICK t=85 |
| city_c3 edge | true / 206.6s | REAL_USE_OK dt=1 | 4（t=3/21/41/56） | 2（t=34/68） | dt=70s | 1/1，dt=4s | 2 / 2 | t=2 | Start+Finish exit，OUTRO_TICK t=83 |
| highrise_c3 normal | true / 204.4s | REAL_USE_OK dt=1 | 4（t=4/20/39/54） | 2（t=32/67） | dt=68s | 3/3，dt=6s | 4 / 0 | t=2 | Start+Finish exit，OUTRO_TICK t=83 |
| highrise_c3 edge | true / 206.7s | REAL_USE_OK dt=1 | 4 | 2 | dt=70s | 1/1，dt=4s | 2 / 2 | t=2 | Start+Finish exit，OUTRO_TICK t=83 |

- **真实 +USE**：四条均 `REAL_USE_OK dt=1`（主机在 area 189，`tg_state` 2→4）；探针正常模式下 `premature_board=false`，直到 `VEHICLE_READY`、BOT 入环后主机进环才触发 `BOARD_TRIGGERED t=0`。
- **四波两 Tank**：每条均记录 `WAVE_SPAWN idx=1..4`、`TANK_SEEN idx=1,2`、`VEHICLE_READY waves=4 tanks=2 max_infected=32`。
- **BOT 自行入环**：normal 双图 `BOTS_IN_RING inside=3/3`（city t=7、highrise t=6，位置/区域见 key_lines）；edge 双图存活 BOT `inside=1/1`（t=4），倒地 BOT 留在终局屋（`room=1`）不参与入环。
- **边界与 G4 直连**：edge 模式脚本对 1 名 BOT 执行 Kill（从存活枚举消失 `dead_gone=1`、`dead_room0=true`）、对 1 名 BOT 制造倒地（`incap_dead=false incap_incap=true`）；`EDGE_SETUP dead_ok=1 incap_ok=1`（两图一致）。`BOARD_POS active_saved=2 abandoned_left=2`（两图一致）：`FinaleEscapeForceSurvivorPositions` 只保存触碰且存活的 2 人（host+1 站立 BOT），倒地与已被击杀缺席者各计 1 名遗留。
- **outtro 与离图**：四条均在 `FINALE_WON t=2` 之后输出 `OUTRO_TICK`（t 最大 83/85）并捕获 `Director::StartScenarioExit` 与 `Director::FinishScenarioExit` 各 1 次；控制台无 `SCRIPT ERROR`、`Failed to compile script`、`Most gross danger`、`Failed to find checkpoint`（各 0）。`disconnect_to_lobby_logged=false` 属 listen server 不打印用户消息，离图以 Start/FinishScenarioExit 判定。
- **探针自身修复记录**：
  1. `OUTRO_TIMEOUT` 75→150：city normal 首轮在 t=74 尚未出现 StartScenarioExit，按 `statscrawl` 源码确认 75s 不足后放宽，重跑 PASS；首轮超时不算地图失败。
  2. edge 死亡判定：旧模板对被 Kill 后从 `IsSurvivor()` 存活枚举消失的 BOT 只查无效句柄 `IsDead()` 得 false，误判 `dead_ok=0`。新增 `edge_dead_room0`、`edge_dead_gone` 证据（击杀前确认在终局屋内 + 击杀后不再存在于存活枚举），修复后 city/highrise edge 均 `dead_ok=1`、`abandoned_left=2`。首轮旧模板结果存档 `logs/flow_probe_result_city_c3_edge_attempt1_bug.json`。

## 5. city_c3 真人碰撞走图

探针：`_r679_work/r679_collision_walk_probe.py` + `.nut.tmpl`。做法：注入临时 `logic_script` 在开局稳定期把主机摆到终局屋内 `(4625,3000,483)` 并钉住 BOT 后不再瞬移主机；Python 持续按住真实 W 键（`keybd_event`）+ 真实相对鼠标移动校准 yaw 斜率（-0.187°/计数）闭环转向指向 NAV 路径点；卡住超 0.9s 时真实按一次 E 键（+use 开门）。

- 结果 `logs/collision_walk_result_city_c3.json`：**ok=true, reason=human_collision_walk_ok, elapsed=31.3s**，`foreground_ok=true`，`use_taps=1`，`script_errors=[]`。
- 轨迹（trace 9 点，`t` 为秒）：`0.0s (4625,3000,492) area189` → `1.02s (4612,2882,483) area189` → `1.53s (4639,2834,483) area12760` → 卡在关闭的金属门 2.7s（真实按 E 一次开门）→ `3.21s (4654,2766,473) area1174` → `3.72s (4602,2698,463) area1174` → `4.22s (4493,2738,463) area895` → `WALK_OK t=9 pos=4449,2765,463 area=14296 dist_target=334 ring=1`（后续 trace `t=9 pos=4406,2794,463 area3988 ring=1` 为同刻状态）。
- 走图前两轮失败及修复（透明披露）：①第 1 轮 `READY players=0` 时玩家尚未生成，瞬移被重生点覆盖且 W 在加载期间按下，主机原地 80s 超时（`collision_walk_result_city_c3_attempt1_spawn.json`）；②模板加 `players>0` 条件并延长 3.0s 稳定期、期间重试摆位后，主机真实走到终局屋南门 y=2834 被关闭的门挡住所致超时（`collision_walk_stdout_city_c3_attempt2_door.json`，截图 `shots/walk_city_c3_02_end.png` 显示卷帘/金属门把手）；③加入卡住时真实 E 开门后 PASS，轨迹穿门进入街面并抵达环带 area 14296/3988。
- 范围：仅 city_c3 做真人碰撞走图；highrise_c3 与 city_c3 为同一生成器同类布局，已由静态审计 + 四条探针覆盖，未重复走图。

## 6. VPK 重打、审计与 final_packages

- 打包命令：`build_type_campaign.ps1 ... -ReuseArtifacts -Package -Force` 两套 exit 0（日志 `logs/package_city_r679b.log` / `logs/package_highrise_r679b.log`）。
- `logs/vpk_audit_r679.json` all_ok=true：

| 包 | bytes | sha256 | 条目 | 问题 |
|---|---:|---|---:|---|
| city_campaign.vpk | 475,711,324 | `74b53d3a3e37c54741783af8e819d88dd8709be3b55d3ff2312f78f64104d77a` | 150 | [] |
| highrise_campaign.vpk | 475,719,228 | `5aa2fc16f2d72a6b0350a97cf238165028d4f64b284ce3bc4b5695c12d9eabff` | 150 | [] |

- 审计内容：两包全部条目 CRC 校验；三关 BSP/NAV 与 `out_r679` 磁盘成品逐字节 SHA256 一致；`addoninfo.txt` 存在。
- `logs/final_packages_update_r679.json` all_ok=true：旧 R678 包备份至 `_r679_work/original/{city,highrise}_campaign_r678.vpk`（sha `a538c24b…` / `8af305aa…` 已核对），覆盖 `D:\L4D2_Work\final_packages\{city,highrise}_campaign.vpk`，更新 `SHA256SUMS.txt`（9 行）与 `README.md`（标题“2026-12-29 R679 后”，两行包表更新），全量复核 `mismatch=[]`。

## 7. 只读学习线

- 学习报告 `reports/r679_study_finale_chain.md`（4,632 B 级别，本轮修正 outtro 时长描述）与原始证据 `_r679_study/audit_finale_r679.json`（121,902 B，90/90 源码事实命中）、`sources_r679.json`、`audit_r679_finale.mjs`。
- 核心学习结论：①官方终局链 `trigger_finale` 两次 +USE、`FinaleEscapeStarted`、`FinaleEscapeForceSurvivorPositions` 的 `pCaller` 语义（logic_relay 回退收集全队存活者 vs CBaseTrigger 只收集触碰且存活者）；②官方 `rescue_helicopter.nut` 只统计人类幸存者，我方 `TruckCheck entireteam=2 allowincap=0` 恰好补足 BOT 入环要求；③`CFuncNavAttributeRegion::InputApplyNavAttributes` 按 NAV 区整体 AABB 判重叠是救援区误标的根因；④官方 `statscrawl.cpp` 滚动约 57s，实测完整滚动约 85s，75s 超时不足；⑤Tank/波次时序与 `director_finale_stage_delay 5`/`director_finale_panic_waves 2` 官方常量。

## 8. 错误与告警

- 四条终局探针控制台：`SCRIPT ERROR=0`、`Failed to compile script=0`、`Most gross danger=0`、`Failed to find checkpoint=0`；StartScenarioExit=1、FinishScenarioExit=1。
- 走图探针控制台：`script_errors=[]`。
- 已知良性控制台噪声：`Invalid counterterrorist spawnpoint`、`Failed to load error.mdl!`、`Failed Reading Steam User Stats`、`info_survivor_rescue ... negative flow!`、`area ... is blocked/unblocked by UnblockArea`、`UpdateEscapePath REPATH`、`SCRIPT PERF WARNING`（走图 Think 曾长 2.2s，仅性能告警）。
- 探针后 `left4dead2` 进程已退出/清理，临时 `r679_*` loose 文件归档到 `_r679_work/game_loose_archive`。

## 9. 提交与验证源

- HEAD 前：`bad27733448aef9cf44e7c17d7b3fca747cd7f0e`。
- 本轮精确提交文件：`tool/coord2map.mjs`、`reports/r679_study_finale_chain.md`、`reports/r679_finale_chain_completion.md`、`reports/r679_finale_chain_completion_stats.json`（本地提交，不 push；提交哈希见 QUEUE/STATE）。
- 统计 JSON：`reports/r679_finale_chain_completion_stats.json`（由 `_r679_work/scripts/gen_stats_r679.py` 生成，包含静态/烘焙/VPK/最终包/四条探针/走图/代码变更/学习线哈希/隐私扫描）。
- 隐私复扫：`_r679_work/scripts/privacy_scan_r679.py` 扫描上述四文件，结果见 `logs/privacy_scan_r679.json` 与统计 JSON。

## 10. 低信心与边界披露（<7 标注）

| 项 | 信心 | 说明 |
|---|---:|---|
| 真人碰撞走图覆盖（仅 city_c3，无 highrise_c3） | 6.5/10 | city_c3 真实 W/E/鼠标走通终局屋→街面→环带；highrise_c3 依赖同源生成器+静态审计推断未实走，且走图由脚本键鼠注入（非人手，但属真实客户端输入与碰撞） |
| edge 倒地/死亡边界样本 | 6.5/10 | 由探针脚本 `Kill`/`point_hurt` 制造，非真人自然战斗减员；验证的是 G4 直连只保存触碰存活者、遗留计数正确 |
| BOT 自行入环 | 7.5/10 | BOT 遵循游戏 AI 自行从终局屋入环（4–7s），但同队有主机在场，非 4 名真人联机 |
| outtro 统计滚动/离图 | 8.0/10 | 以 console.log `Director::StartScenarioExit`/`FinishScenarioExit` 与探针 `OUTRO_TICK` 为证，未人工目检滚动画面；VScript 无 `Director.IsPlayingOuttroStatsCrawl()` / `NavMesh.GetRescueVehicleArea()` 接口 |
| 探针环境说明 | — | `goalArea` 的 `GetNav` 静态参数在 `UNBLOCK_NAV` 后均落 3985、BOT 实走入环；不将 VScript 不可用接口作为失败判据 |

