# R715 报告：cruise 三图出口/终局结构修复、冷烘 NAV 与急救柜迁位全链验收

- 轮次：R715（P0，承接 R714 学习线检出的既有出口/终局 P0 与队列 R715）
- 日期：2027-01-01（UTC+8）
- 范围：`cruise_c1` / `cruise_c2` / `cruise_c3`（`cruise_campaign.vpk`）
- 环境：本机 Windows `LAPTOP-U7V51QTV`（`client:582478:3446342790182602`），项目根 `D:\L4D2_Work`
- 门禁 token：`e7152b3e6214`（`guard.ps1 -Action begin` 取得，收尾 `-Action end` 释放）
- 交付：正式包 `final_packages/cruise_campaign.vpk` 更新为 R715；生成器 `repo/tool/gen_cruise.mjs` 已改（+229/−72）；本报告与学习记录归档 `repo/reports/`；本地提交不 push。

---

## 0. 结论摘要

1. **cruise 三图结构性 P0 全部修复并经实机验证**：`wallY()` 门楣 Bug 修复；c1/c2 原埋在实心建筑里的换关触发体与 `checkpoint_exit` 门改为前厅可达出口（EXIT_BOX 重叠 6 个 CHECKPOINT 主分量区）；c3 由“被埋的换关触发”改为官方 `trigger_finale` 完整终局链（电台 +USE 启动 → 4 波 2 Tank → 登机 4/4 → FinaleWon → outro 离图）。
2. **实机全流程 4 项探针全 PASS**：换关探针 3/3（c1→c2 14.56s、c2→c3 17.83s，负测仅主机在前厅 3s 不转场）；c3 官方终局完整流程 PASS（4 波、2 Tank、max_infected=32、载具 70.0s 就绪、BOT 2.0s 入环、强制站位 4/4、FinaleWon、outro 40 ticks 并断连离图、script_errors=[]）；急救柜迁位实机开柜探针 3/3 PASS（真实 +use/E，attempt=0，生成急救包 3/3/2 并逐件拾取 3/3、3/3、2/2）；候选正式 VPK console 复测 3/3 PASS（0 报错）。
3. **两次终局实机失败均定位到源码级根因并修正**：① 首次 `Empty spawn area set`：露天甲板 FINALE 区全部对幸存者可见，被 `zombiemanager.cpp::AccumulateSpawnAreaCollection` 的 `IsCompletelyVisibleToSurvivorTeam()` 过滤空；把 `attr_finale_room` 扩到下层舱室后 c3 FINALE 区 78→199。② 第二次 BOT 被传回出生点：`director.cpp::OnForceSurvivorPositions` 按 `Order` 升序分配全部 `info_survivor_position`，出生占位默认 Order=0 抢占登机位 Order 1..4；c3 出生占位改 Order 10/11/12 后 4/4 入位。
4. **冷生成重烘 NAV（非 REUSE）**：c3 经 `nav_generate_map.ps1` 两遍引擎烘焙（第二遍 `bsp_delta=0`，NAV 头 `bsp_size` 天然等于 BSP 字节数，`nav_header_patched=none`）。最终 BSP 12,007,516 / 11,826,328 / 11,762,700 B；NAV 1,497,400 / 1,451,768 / 1,101,961 B。PAK = 基线 cubemap/vmt 资产逐字节一致 + 引擎新增 `stringtable_dictionary.dct`（c1/c2 20→21 条、c3 24→25 条）。
5. **急救柜迁到真出口/终局**：三图统一 `origin (1695,0,640)`、`yaw=180`（门朝 −X 舱内），`medicalcabinet02.mdl`；c1/c2 `HealthCount=3`（`cruise_health_cabinet_end`）、c3 `HealthCount=2`（`cruise_health_cabinet_finale`）。c1/c2 由出口 CHECKPOINT 区出包，c3 由 199 个 FINALE 区出包。
6. **正式包**：`cruise_campaign.vpk` 41,849,757 B（旧 R714）→ **48,060,967 B**，SHA256 `34eb7d3cbd89f2cddf64cb48514dfea38a0df0862fd1ba5463e03e891cc7df10`；38→38 条目仅替换 6 件 BSP/NAV，其余 32 条逐字节不变；`final_packages/SHA256SUMS.txt` 九包 9/9；README 标题改为「2027-01-01 R715 后」。
7. **如实披露边界**：① `cruise_mech_script` 执行 `gameplay_mech` 报 `Script not found` 为既有观察项，本轮未归因（实际 `[R656][CRUISE]` 机关脚本正常运行，不影响本轮 4 项验收）；② R716（HealthCount 相对常驻 2 包+奖励模板的平衡、c3 199 FINALE 区导演副作用）仍 READY；③ 本轮学习记录由主代理依据只读学习线已落盘中间证据 + 本轮源码/实机新发现手写归档，原学习线 organizer 未返回最终 `study.md/sources.json`，且本轮再次派发被平台 1 organizer/请求限制拒绝，已如实标注（详见 §10）。

---

## 1. 任务来源与裁定边界（用户要求 / 主代理裁定 / 学习线建议）

| 类别 | 内容 |
|---|---|
| **用户要求** | 只在本机 Windows 执行（云主机启动先切回 `client:582478:3446342790182602`）；先过 `guard.ps1` 门禁；本地提交不 push；所有代码带中文注释；删除走回收站；质量优先、不设时间/额度上限、不中途请示；每轮至少 1 条只读学习线；数字统计附验证来源；结尾给分项信心指数、<7 标注；键控前先读 `console.log`。 |
| **主代理裁定** | ① P0 R715 优先于 R702/R706 续项；② 不迁就旧埋实心出口，直接重做 c1/c2 前厅官方出口与 c3 官方终局；③ FINALE 刷怪区必须扩到下层舱室，不能只留露天甲板；④ 出生占位 Order 只在 `LEVEL===3` 加 10/11/12，c1/c2 VMF 不动；⑤ 急救柜迁真出口/终局后墙，c1/c2 HC=3、c3 HC=2；⑥ c1/c2 保持 CHECKPOINT 6 区并清 FINALE（实烘结果自然为 0）；⑦ R715 采用冷烘 NAV，不复用 R714 基线 PAK/NAV 注入链。 |
| **只读学习线建议（中间证据）** | ① `info_changelevel` 需“触碰触发体 + 所在 NAV 区带 SPAWN_CHECKPOINT + 所有存活幸存者在内 + 区内无感染者 + checkpoint 门全关”；② `trigger_finale` 是 `+use` 道具实体，要求站位区带 `SPAWN_FINALE`；`SPAWN_RESCUE_VEHICLE` 是 BOT 上车锚点；③ c3 终局最小配置与 `env_outtro_stats` 收尾链；④ 救援载具模型盘点主推 `helicopter_rescue.mdl`；⑤ 旧 `info_changelevel` 埋实心必然无法换关（0 NAV 相交）。 |

---

## 2. 生成器修复（`repo/tool/gen_cruise.mjs`，+229/−72，全中文注释）

### 2.1 修复清单

| 项 | 位置（当前行号） | 修改前 | 修改后（R715） |
|---|---|---|---|
| `wallY()` 门楣 Bug | L362–377（L372 注释） | 门楣刷体 `z0..z0+128` 封住地面 128u，门洞不可通行 | 门楣 `z0+128..z1`，门洞 z0..z0+128 贯通 |
| c2 三层→露天洞口 | L235、L337 | `HOLES.d3` x 区间 `[1180,1660]` | `[1080,1560]`（前移 100u，使后墙站位有连续木甲板 NAV） |
| c1/c2 出口（9c） | L1205–1268 | `info_changelevel` `[2160,-320,640,2360,320,832]` 与门原点 `(2260,-96,640)` 在 `func_detail` 实心盒内 | 前厅 `EXIT_BOX [1472,-240,640,1696,240,832]`、`info_changelevel` 目标 `cruise_c2_start` / `cruise_c3_start`、`checkpoint_exit` 旋转门原点 `(1584,-96,640)`、`logic_auto OnMapSpawn Kill`；前厅与船尾廊道同层连续木甲板 |
| c3 官方终局链（9c） | L1269–1448 | 仅旧 `info_changelevel`（埋实心）、`trigger_finale=0` | `FinaleTrigger`（`hamradio.mdl` 原点 `(1160,0,640)`，type 0）、`FinaleRadioGlow`、`FinaleRelay`、`TruckCheck`、`FinaleBoardRelay`、`OuttroStats`、4 个 `info_survivor_position` Order 1..4（登机位 `(720,240)/(880,416)/(720,416)/(880,240)`）、`func_nav_attribute_region attr_rescue_vehicle` 0x8000、悬停毛刷直升机、无障碍终局链 |
| `attr_finale_room` 刷怪区 | L1297–1305 | `[660,-660,632,1680,660,648]`（仅露天甲板，78 区） | `[600,-700,0,1720,700,648]`（含前部船体下层舱室，实烘 199 区且全主分量） |
| c3 出生占位 Order | L1077–1085 | 三个 `info_survivor_position` 默认 Order=0 | 仅 `LEVEL===3` 时加 `Order="10"/"11"/"12"`；c1/c2 VMF 不变 |
| 9b 急救柜 | L1504–1535 | `(-288,-735,208) yaw90`，HC 全 3 | `(1695,0,640) yaw180`；c1/c2 `cruise_health_cabinet_end` HC=3，c3 `cruise_health_cabinet_finale` HC=2 |

### 2.2 为什么必须扩 FINALE 刷怪区（首次终局失败根因）

- 首次实机终局探针 console 出现 `MOB SPAWN ERROR: ANYWHERE = Empty spawn area set`，4 波尸潮 `pend=50..46, cnt=0` 卡死。
- 对照本机源码 `D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\zombiemanager.cpp::AccumulateSpawnAreaCollection`（约 L3406–3640）：候选刷怪区在加入前会检查 `IsCompletelyVisibleToSurvivorTeam()`，且未雾化的 FINALE 区若对幸存者队完全可见会被跳过；原 `attr_finale_room` 仅覆盖露天甲板，幸存者站在甲板中央能看见全部 78 个 FINALE 区 → 候选集为空。
- 修正为 `[600,-700,0,1720,700,648]`，把被甲板遮挡的下层/内舱 FINALE 区纳入后，重烘 NAV 的 c3 FINALE 区 78→**199**（全主分量），终局 4 波恢复，max_infected=32。

### 2.3 为什么必须给出生占位加高 Order（第二次终局失败根因）

- 第二次终局探针波次/终局启动全过，但登机记录 `BOARD_POS active_saved=1 abandoned_left=0`：主机在登机位 `(720,240,640)`，3 个 BOT 被传回出生点 `(272,±64/0,672)`。
- 对照源码 `...\terror\director.cpp::OnForceSurvivorPositions`（L5218–5298）：收集地图全部 `info_survivor_position`，`unforcedPositions` 按 `GetOrderNumber()` 升序排序后依次分配；`OnFinaleEscapeForceSurvivorPositions`（L5326–5357）调用之。生成器出生点循环生成的 3 个占位实体默认 Order=0，排在登机位 Order 1..4 前面，于是被传给 Force 逻辑。
- 修正为 c3 出生占位 Order 10/11/12；`playerspawn.cpp` 的开局出生选择要求最近 NAV 区 CHECKPOINT 匹配（c3 无 CHECKPOINT，实际开局回退 `info_player_start`），加高 Order 不影响正常开局，也不改 c1/c2 VMF。重烘后 BSP 核对：出生位 Order 10/11/12、登机位 Order 1..4。

---

## 3. 构建、NAV 冷烘与静态审计

### 3.1 构建与 NAV

- c1/c2：沿用本轮已烘最终产物（VMF 未再变化，`keep_c1c2` 恢复；BSP 12,007,516 / 11,826,328 B，NAV 1,497,400 / 1,451,768 B）。
- c3：`run_build_r715_c3spawnfix.ps1` 全量重建（日志 `build_cruise_r715_spawnfix.{log,exit,status}`：`BUILD_SPAWNFIX_EXIT=0`、`SPAWNFIX_BUILD_OK`）后，对 c3 BSP 执行 `nav_generate_map.ps1 -Force -WaitSeconds 420` 两遍引擎烘焙；最终报告 `logs/navgen_cruise_c3_final.json`（原件 `navproj/reports/navgen_cruise_c3_20270101-060142.json`）：`bsp_bytes_before/after=11,762,700`、`bsp_delta=0`、`nav_bytes=1,101,961`、`nav_sha256=62753344DE59F0C58B20C8F2217B7957AEC10312DD019B58DF1CC2DB2EF2C40A`、`nav_header_patched="none"`、`nav_pass=2`、`success=true`。
- 三图 NAV 头 offset12 `bsp_size` 均等于最终 BSP 字节数，无需再跑 `r512_nav_patch_bspsize.mjs`。

### 3.2 最终 BSP/NAV/PAK 审计（`logs/pak_final_audit_r715.json`，脚本 `audit_final_bsp_r715.py`）

| 地图 | BSP 字节 | BSP SHA256 | NAV 字节 | NAV SHA256 | NAV 头 bsp_size | PAK 条目 |
|---|---:|---|---:|---|---:|---|
| cruise_c1 | 12,007,516 | `971074922904829681d3a7824cd828bbc0275349a29824ddb15520c5193d719b` | 1,497,400 | `e2d468525992abab415b34e5d05a6c749788a52f60fff25ede1597c49603121b` | 12,007,516 | 20→21（+DCT 1,491,889 B） |
| cruise_c2 | 11,826,328 | `acb40c4c4f3bd7b6feaef9066c086c0a756c2d373747a4178a9c5d7105e44b27` | 1,451,768 | `5a7806cbfc7016d96e988b3a5d526f5a51f09549df240929a6ce312e05e31606` | 11,826,328 | 20→21（+DCT 1,491,932 B） |
| cruise_c3 | 11,762,700 | `ba138075e848b58bd0b3d23ca3fec656af5c1a0efc2c62fce94f625470543b44` | 1,101,961 | `62753344de59f0c58b20c8f2217b7957aec10312dd019b58df1cc2db2ef2c40a` | 11,762,700 | 24→25（+DCT 1,490,883 B） |

- 三图 `ok=true`、`issues=[]`：PAK 仅比基线新增 `stringtable_dictionary.dct`，基线 cubemap/vmt 条目 20/20/24 逐字节一致，非 PAKFILE lump 未动。R715 是冷编译+引擎 `nav_generate` 真改写后的成品，不能套用 R714 的 `inject_pak_r714.py` 基线 PAK 覆盖（会抹掉引擎 DCT/新 PAK）。

### 3.3 静态审计（`logs/audit_static_r715.json`，脚本 `r715_audit_static.py`）

| 地图 | NAV 区数 | CHECKPOINT | FINALE | RESCUE_VEHICLE | EXIT_BOX 重叠/主分量/中心命中 | 柜站位最近区/距离/主分量 |
|---|---:|---:|---:|---:|---|---|
| cruise_c1 | 1487 | 6 | 0 | 0 | 6 / 6 / 0 | 8 / 0.03u / true |
| cruise_c2 | 1501 | 6 | 0 | 0 | 6 / 6 / 0 | 4325 / 0.03u / true |
| cruise_c3 | 1279 | 0 | 199 | 1 | 6 / 6 / 0 | 3839 / 0.03u / true |

- c1/c2：CHECKPOINT 6 区全部落在 EXIT_BOX 主分量，无 FINALE/RESCUE，柜位站姿落在主分量区；c3：FINALE 199 区、RESCUE_VEHICLE 1 区（id55 bbox x675..925、y175..450，覆盖四张登机位环带），CHECKPOINT 0、柜站位主分量；三图 `cabinet_hit=0`（柜体 BSP 采样零实心）、`exit_hit=0`（出口采样零实心）。

---

## 4. 实机验证

### 4.1 c1→c2→c3 真实换关探针（`logs/exit_transition_r715.json`，`run_exit_r715.py`）

- 探针 VScript 模板 `r715_exit_probe.nut.tmpl`：负测仅主机钉在前厅 EXIT_BOX 3s 不转场（`NEG_PASS`）；正测主机+3 BOT 钉进 EXIT_BOX 由官方 `info_changelevel` 转场。
- 结果：`ok=true`，`checks` 全 true（`sequence_complete`、`no_pos_timeout`、`no_console_bad`、`no_early_exit`），`console_bad=[]`；时间线 `EXIT_LOAD` 9.28s → 负测 19.07s → c2 加载 33.63s（正测转场 **14.56s**）→ c2 负测 40.15s → c3 加载 57.98s（正测转场 **17.83s**）→ c3 `READY` 61.24s。两次转场历经 `info_landmark` 落地，均进入下一关正常可玩状态。
- 调试记录：修正 VScript 函数前向引用（Squirrel 无前向引用，定义前改直接 `Msg`）、放宽正测等待窗到 32s、扩充 console bad pattern 捕获 `AN ERROR HAS OCCUR`。

### 4.2 c3 官方终局完整流程探针（`logs/flow_probe_result_r715.json`）

- 探针 `run_finale_wrap_r715.ps1` 临时保管 addons/addonlist（事后 `ADDONS_RESTORED=13`），由 `r684_finale_flow_probe` 派生 `r715_finale_probe.nut.tmpl`，主机/站位替换为 R715 c3：`R679_USE_HOST=(1140,0,644)`、`R679_FINALE_HOST=(1040,0,644)`、`R679_BOARD_HOST=(880,400,644)`、`R679_TRUCK_POS=(896,1024,800)`。
- 失败尝试归档：`logs/flow_probe_result_r715_attempt1_no_spawn_fail.json`（可见性筛选空刷怪集，`pend=50..46,cnt=0`）；`logs/attempt2_order_bug/flow_probe_result_r715.json`（`BOARD_POS active_saved=1 abandoned_left=0`；同时实测 Outro 约 80s 才 Start/FinishScenarioExit）。两次均完成源码级定位并修正（§2.2/§2.3）。
- 最终 PASS：`ok=true`，`mode=normal`，`real_use_ok=true`，`wave_spawn_count=4`，`tank_seen_count=2`，`max_infected=32.0`，`vehicle_ready=true`，`vehicle_dt=70.0`，`bot_walk_timeout=false`，`bots_in_ring_dt=2.0`，`board_triggered=true`，`board_active_saved=4`，`board_abandoned_left=0`，`finale_won=true`，`outro_tick_count=40`，`outro_timeout=false`，`outro_disconnected=true`，`director_start_exit_logged=true`，`director_finish_exit_logged=true`，`script_errors=[]`。console 记录 `logs/flow_probe_console_r715.log`，驱动退出码 `finale_driver_r715.exit=0`。4 人实测站位 `(720,240)/(880,416)/(720,416)/(880,240)` 全在 id55 环带 room=1、ring=1。

### 4.3 急救柜迁位实机开柜 + 逐件拾取探针（`logs/probe_r715.json`，`run_cabinet_r715.py`）

- 由 R714 已通过驱动经 `make_cabinet_probe_r715.py` 派生，期望文件 `logs/expect_r715.json`：三图 origin `[1695,0,640]`、yaw 180、health_count 3/3/2、targetname `cruise_health_cabinet_end/end/finale`。
- 结果 `all_pass=true`、`residual_process=[]`、`addons_held=13`、`addons_restored=13`；三图 `ok=true`、`failed_checks=[]`、`checks` 15 项全 true：`load`、`done`、`console_clean`、`cab_count_eq_1`、`origin_match`、`facing_match`、`model_ok`、`name_ok`、`unused_before_use`、`open_event`、`used_after_open`、`seq_open_after`、`cg_interactive_after`、`items_eq_hc`、`pickup_at_least_1`。
- 细节：三图开柜均 **attempt=0** 成功（`used=1, seq=1, seqn=Open, cg=4`）；柜周生成 `weapon_first_aid_kit_spawn` 3/3/2、`pills_spawn=0`；随后逐件用同一鼠标闭环瞄准柜内生成物真实 origin 后真实 +use/E 拾取，c1 拾取 3/3、c2 3/3、c3 2/2；`after_use` 末条均为 `used=1,cg=4`。截图 `shots/probe_r715/cruise_c{1,2,3}_cabinet_open.png`（1,879,994 / 1,923,378 / 1,868,929 B，主代理逐张目检可见双门打开与柜内急救包：c1 三包、c2 三包、c3 两包）。

### 4.4 候选正式 VPK console 复测（`logs/console_retest_r715.json`）

- 候选包 `out_r715/cruise/cruise_campaign.vpk`（48,060,967 B）以临时 addon `addons\r715_console_test.vpk` 安装、原 13 个 addons 保管，逐图 `cruise_c1→c2→c3` 加载。结果 `all_pass=true`、`residual_process=[]`、`addons_held=13`、`addons_restored=13`；三图均 `load_ok=true`、`precheck_ok=true`、`postcheck_ok=true`、`missing_hiding_spot_final=0`、`corrupt_navigation_final=0`、`console_bad_final=[]`；单图耗时 32.8 / 32.8 / 32.2s；截图 `shots/console_r715/cruise_c{1,2,3}_r715.png`（1,842,359 / 2,055,962 / 2,189,747 B，主代理逐张目检正常：c1 灯塔甲板、c2 室内大厅、c3 舱室）。`console_retest_r715.exit=0`、stdout `SUMMARY_ALL_PASS True maps 3 residual [] held 13 restored 13`。

---

## 5. VPK 重打、正式包与九包校验

- 基线：R714 正式包 `final_packages/cruise_campaign.vpk`（41,849,757 B，SHA `3c77851f09566f8d33b346e579bb81045a31c1e33ab917d65b50009d3b932f2d`，38 条）复制到 `_r715_work/baseline_final/`；`logs/baseline_r715.json` 记录 `all_ok=true`。
- 重打脚本 `repack_campaigns_r715.mjs`（由 R714 派生）→ `logs/repack_all_r715.json` / `logs/repack_cruise_vpk_r715.json`：`cruise ok=true`，`entries 38→38`，`bytes 41,849,757→48,060,967`，`unchanged_entries_checked=32`，`replaced` 6 件 `maps/cruise_c{1,2,3}.{bsp,nav}`，`issues=[]`。新包 SHA256 `34eb7d3cbd89f2cddf64cb48514dfea38a0df0862fd1ba5463e03e891cc7df10`。
- 收口 `update_final_packages_r715.py`（严格门禁，全中文注释）：逐项校验本轮全部证据 JSON 后才复制；输出 `FINAL_UPDATE_OK {"bytes":48060967,"sha256":"34eb…"}`、`NINE_PACKAGES_OK 9`；落盘 `logs/final_update_r715.json`。独立复核：`final_packages/cruise_campaign.vpk` 48,060,967 B / SHA `34eb…`；`SHA256SUMS.txt` 九行 9/9 与磁盘实物逐一匹配；README 首行「（2027-01-01 R715 后）」、cruise 行 R715、R715 叙述已追加且 R714 叙述保留。

---

## 6. 关键数字与验证来源

| 数字 | 值 | 来源 |
|---|---|---|
| 最终 BSP 字节（c1/c2/c3） | 12,007,516 / 11,826,328 / 11,762,700 | `_r715_work/logs/pak_final_audit_r715.json` |
| 最终 NAV 字节 | 1,497,400 / 1,451,768 / 1,101,961 | 同上 |
| c3 NAV 烘焙 bsp_delta / nav_pass | 0 / 2 | `_r715_work/logs/navgen_cruise_c3_final.json` |
| c3 FINALE 区数 | 199（原 78） | `_r715_work/logs/audit_static_r715.json`、`audit_static_r715_spawnfix.txt` |
| c1/c2 CHECKPOINT 区/EXIT 重叠 | 6/6（两图） | 同上 |
| 换关转场耗时 | 14.56s / 17.83s | `_r715_work/logs/exit_transition_r715.json` |
| 终局波次/Tank/上限/载具 | 4 / 2 / 32 / 70.0s | `_r715_work/logs/flow_probe_result_r715.json` |
| 登机站位/废弃 | 4 / 0 | 同上 |
| 开柜拾取（c1/c2/c3） | 3/3、3/3、2/2 | `_r715_work/logs/probe_r715.json` |
| console 复测耗时 | 32.8 / 32.8 / 32.2s | `_r715_work/logs/console_retest_r715.json` |
| 正式包字节/SHA | 48,060,967 / `34eb7d3c…df10` | `logs/repack_all_r715.json`、`logs/final_update_r715.json`、实物 SHA |
| 九包校验 | 9/9 | `final_packages/SHA256SUMS.txt` 独立复算 |

---

## 7. 失败尝试归档与教训

1. **首次终局失败**（`logs/flow_probe_result_r715_attempt1_no_spawn_fail.json`）：`Empty spawn area set`。教训：L4D2 终局 FINALE 刷怪区不能全部是幸存者视线可直达的露天区；需要至少一部分被遮挡/下层区，且 `m_finaleSpawnSet` 由 `SPAWN_FINALE` 区排除 `RESCUE_VEHICLE`/`RESCUE_CLOSET` 建立。
2. **第二次终局失败**（`logs/attempt2_order_bug/`）：`BOARD_POS active_saved=1 abandoned_left=0`。教训：`info_survivor_position` 全局共享 Order 序列，任何出生占位都必须让出登机 Order（给 10+）；不能只在登机位写 1..4 就假设优先。
3. **探针脚本自身问题**：Squirrel 函数必须在调用点之前定义；console bad pattern 要覆盖 `AN ERROR HAS OCCUR`；正测等待窗给足（32s）。归档已保留，未回滚任何证据。

---

## 8. 边界、风险与后续

- **既有观察项**：console 记录 `cruise_mech_script executing script: gameplay_mech` → `Script not found (gameplay_mech)`；实际运行时可见 `[R656][CRUISE] state=IDLE ready=1 center=0,0,208 hold=16`，机关脚本正常工作，未影响本轮验收；未归因，记入后续卫生项。
- **R716 仍 READY**：R715 已把柜迁真出口/终局并设 HC 3/3/2；c1/c2 实烘后 CHECKPOINT 6 区、FINALE 0，不再有“中段 FINALE 借位”；仍需复核 HC 相对既有 2 常驻急救包+1 机关奖励模板的平衡，以及 c3 199 个 FINALE 区对导演/物资池/Tank 刷出的副作用（源码层面 FINALE 区物资进终局池、威胁不刷在 FINALE 区，需结合实测评估）。
- **本轮未改**：c1/c2 出生占位 Order 不改（无登机需求）；`gameplay_mech` 脚本名未改；R702（bridge/maze 急救站 6 图）、R706（视频精看）保持 IN_PROGRESS。

---

## 9. 证据索引

| 类别 | 路径 |
|---|---|
| 生成器 | `D:\L4D2_Work\repo\tool\gen_cruise.mjs`；改动前备份 `_r715_work\backup\gen_cruise_before_r715.mjs` |
| 最终产物 | `D:\L4D2_Work\_r715_work\out_r715\cruise\cruise_c{1,2,3}.{bsp,nav,vmf,prt}`、`cruise_campaign.vpk` |
| 构建/NAV | `logs\build_cruise_r715_spawnfix.{log,exit,status}`、`logs\navgen_cruise_c3_final.json`、脚本 `run_build_r715_c3spawnfix.ps1` |
| 审计 | `logs\pak_final_audit_r715.json`、`logs\audit_static_r715.json`、`logs\audit_static_r715_spawnfix.txt`、`audit_final_bsp_r715.py`、`r715_audit_static.py` |
| 换关探针 | `logs\exit_transition_r715.json`、`logs\exit_transition_console_r715.log`、`run_exit_r715.py`、`r715_exit_probe.nut.tmpl` |
| 终局探针 | `logs\flow_probe_result_r715.json`、`logs\flow_probe_console_r715.log`、`logs\finale_driver_r715.{exit,stdout.txt,addons}`、`run_finale_wrap_r715.ps1`、`r715_finale_probe.nut.tmpl` |
| 开柜探针 | `logs\probe_r715.json`、`logs\expect_r715.json`、`logs\cabinet_driver_r715.{exit,stdout.txt}`、`make_cabinet_probe_r715.py`、`run_cabinet_r715.py`、`shots\probe_r715\` |
| 重打包/收口 | `logs\repack_all_r715.json`、`logs\repack_cruise_vpk_r715.json`、`logs\baseline_r715.json`、`logs\final_update_r715.json`、`update_final_packages_r715.py` |
| console 复测 | `logs\console_retest_r715.json`、`logs\console_retest_r715.{stdout.txt,exit}`、`shots\console_r715\` |
| 正式包 | `D:\L4D2_Work\final_packages\{cruise_campaign.vpk,SHA256SUMS.txt,README.md}` |
| 学习记录 | `repo\reports\r715_study_cruise_structure_nav_order.md`、`repo\reports\r715_study_sources.json`、`_r715_study\tools\` |

---

## 10. 学习线执行说明（如实披露）

- 原 R715 只读学习线 organizer 在 `_r715_study\tools\` 落盘了 T1 换关/checkpoint 源码核实、T2 终局链源码核实、T3 救援载具模型盘点、final package layout/NAV 审计、c3 终局原始实体/刷怪流检查等中间证据，但未返回最终 `study.md`/`sources.json`，主代理未找回其 organizer id。
- 再派“R715 学习线收口”被平台 `only 1 organizer(s) may be created per user request` 拒绝，故本轮由主代理基于上述只读证据 + 本轮源码定位（`zombiemanager.cpp` 可见性过滤、`director.cpp` Order 排序）+ 实机发现手写学习记录 `repo/reports/r715_study_cruise_structure_nav_order.md` 与 `r715_study_sources.json`，并复制到 `_r715_study\study.md` / `sources.json`。学习线未启动游戏、未编译、未改 `autopilot/repo/_r715_work`。

---

## 11. 信心指数（10 分制，<7 标注）

| 维度 | 信心 | 说明 |
|---|---:|---|
| 生成器修复与 c1/c2/c3 最终产物一致性 | 10.0 | 最终 BSP/NAV/PAK 审计与磁盘 SHA 逐字节复核 |
| c1→c2→c3 换关可用性 | 9.5 | 实机两段真实转场 + 负测 + console 干净；未做整关人类长走图 |
| c3 官方终局可通关性 | 9.5 | 真实 +USE、4 波、2 Tank、4/4 登机、FinaleWon、outro 离图、0 脚本错误 |
| 急救柜迁位几何/NAV/开柜/拾取 | 9.5 | 3/3 实机 attempt=0 开柜、3/3/2 生成与逐件拾取；截图逐张目检 |
| VPK 重打与九包一致性 | 10.0 | 38→38 仅换 6 条、32 条逐字节一致、九包 SHA 9/9 独立复算 |
| 终局刷怪区可见性/Order 根因定位 | 9.5 | 源码类/函数/行号 + 实机前后对照；Order 仅 c3 改、c1/c2 VMF 不变 |
| R716 平衡/导演副作用是否已解决 | 4.0（<7） | 本轮未改常驻急救包数量；HC 3/3/2 与 199 FINALE 区导演影响待 R716 实测 |
| `gameplay_mech` 缺失脚本提示归因 | 5.0（<7） | 既有观察项、机关脚本实际运行，未排查根因 |
| 学习线原 organizer 未返回最终文档 | 6.0（<7） | 中间证据完整、由主代理手写归档；学习记录权威性略低于独立学习线终稿 |
| **整轮综合（核心交付）** | **9.2** | 核心 P0 修复与全链验收均 PASS；剩余为已列队列/边界项 |
