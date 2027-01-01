# R721 守点机关残余缺口收口报告

## 0. 摘要

本轮为 L4D2 精修自动巡航 R721 轮次（本机 Windows，`D:\L4D2_Work`）。目标是把 R720 复核遗留的守点机关残余缺口收口：metro 缺锚点 `DISABLED` 与奖励基线实机验证、cruise/skyisle 奖励基线差值口径、cruise 0.5s 安全稳定窗、四份静态脚本安全窗时间戳清零、六份脚本 `IsSurvivor` 兜底首次诊断日志、skyisle `info_director` 补 `targetname="director"` 后两波实测、city 特感 7 类 `sv=0` 与守点/0x40 正负向探针、island_c1 原生 `city_manual_panic` 处置、正式包/SHA/README、学习线归档、隐私扫描与本地提交。

结果：全部列为 P1/P2 的缺口已落实并通过对应证据；正式 `final_packages` 八套已更新、maze 保持 R717 不变，`SHA256SUMS.txt` 九包 9/9 通过。两条已知验证边界在 §11 明确列出（cruise 未新增两波动探针、skyisle 仅 c3 跑动态两波、c1/c2 为静态+console）。

本轮只读学习线先交付 `_r721_study\study.md`（41,822 B）与 `sources.json`（111,075 B），未启动游戏、未编译、未改 `repo/`；其结论已归档为 `reports/r721_study_metro_fixture_and_skyisle_island_facts.md` 与 `reports/r721_study_sources.json`。

## 1. 环境与门禁

- 环境：本机 Windows `client:582478:3446342790182602`（LAPTOP-U7V51QTV）；游戏 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2`；仓库 `D:\L4D2_Work\repo`；工作 `D:\L4D2_Work\_r721_work`。
- 门禁：`guard.ps1 -Action begin` 返回 `ACQUIRED` 后执行本轮；执行期间多次 `heartbeat` 返回 `HEARTBEAT_OK`；收尾执行 `end` 释放锁（见 §12）。
- 约束：只在本机 Windows；所有代码带中文注释；质量优先、技术裁定由主代理直接决定；本地提交不推送；临时/归档文件优先 D 盘；启动探针前先确认无残留 `left4dead2` 进程且 console 无坏行。

## 2. 代码改动清单（六份脚本/生成器）

六份候选脚本最终字节与 SHA-256（已写入对应候选 VPK 外层条目，并与 repo 工作区一致）：

| 脚本 | 字节 | SHA-256（前 16 位+全文见 `audit_scripts_r721.json`） | 本轮改动 |
|---|---:|---|---|
| `tool/vscripts/city_gameplay.nut` | 22,512 | `2ea5fe4750504a1a0fe1d7c8774397b86f247fe4f022105ae2de96e91cbff4e2` | 四静态脚本安全窗时间戳清零；`IsSurvivor` 兜底首次诊断日志；保留 R719 132 盒闸/旁路/稳定期/节流/奖励顺延 |
| `tool/vscripts/metro_gameplay.nut` | 19,314 | `7675d3bf16a181021991f5acc54fc310cac28de7175ddc3c766c45a9ed84fc1d` | 缺锚点 10s `DISABLED` 兜底（`R661_WAIT_START` → `state=DISABLED reason=missing_zone`）；`R661_BASE_REWARD` 首帧基线 + `delta=total-base>=4` 自证；安全窗清零；兜底诊断 |
| `tool/vscripts/bridge_gameplay.nut` | 17,982 | `6692303ae770bdff0d7a4028dcd92ec84317aa6e792df8c401e17906574a40b1` | 安全窗时间戳清零；兜底首次诊断日志；保留锚点选表/0x40 闸/info_director 修复 |
| `tool/vscripts/outdoor_gameplay.nut` | 17,213 | `812c068b536038d14e1814d8bb0988adc6a0902de9b194c68623ce357e14bda8` | 安全窗时间戳清零；兜底首次诊断日志；保留 island/wheat 锚点选表 |
| `tool/lib/mechanisms.mjs`（模板，生成 cruise/skyisle） | 33,424（模板） | `12381282…`（模板全文见审计 JSON）；生成 cruise `19,256 B / 83099cd48dfb8ce4f0c29db409eb08d11b7c3e72ddeee3b28e6d638eb92cdec8`；skyisle `11,861 B / 271809e5632562c514305bbbe779bb6b013c171133191ac8823942d09b5e752a` | cruise 增 `R656_SAFE_SETTLE=0.5` 与 `R656_SAFE_SINCE` 连续安全门；cruise/skyisle 奖励自证改差值 `delta=total-base>=4` 且记录 `nearby_total`；兜底首次诊断日志 |
| `tool/gen_skyisle.mjs` | — | — | `info_director` 增 `targetname:"director"`（生成器修复，供未来重编三关使用） |

静态审计汇总（`logs\audit_scripts_r721.json`）：六文件全部 `checks.ok=true`、`all_ok=true`；六份 helper 函数体逐字节一致（`helper_sha256=9f7235fc2bc754c9562889828095cb709706c4a57431ba85a3389e65461c7e8e`）；city/metro/bridge/outdoor/cruise `safe_since_reset_count=4`；cruise `safe_settle_const/safe_since_const/settled_expr/settled_gate/base_decl/base_sample/idle_base/done_delta/done_nearby/no_abs_reward/boxes_85=true`；skyisle `base_decl/base_sample/idle_base/done_delta/done_nearby/no_abs_reward/sky_idle_regex=true`；六份 `old_team_branch_count=0`；盒数 city 132、metro 69、bridge 6（三图 1/2/3）、outdoor 11（island 1/3/2 + wheat 2/1/2）、cruise 85、skyisle 0。

> 代码口径：`IsSurvivor()` 为主口径，`GetTeam()` 仅在接口异常时回退并在首次触发时打印 `[R720][WARN] survivor_filter_fallback`；本轮所有实机探针与 console 复测该告警次数均为 0。

## 3. metro 实机验证（P1）

设备/驱动：`run_metro_probe_r721.py <disabled|baseline>`，基于 metro_c3 loose 副本注入 `[R721]` 探针与候选 `metro_gameplay.nut`，截图在 `shots\metro_r721\`。

### 3.1 缺锚点 DISABLED（`metro_disabled_probe_r721.json`）

- `ok=true`，`reason=metro_disabled_once_no_frames`；脚本标记 `[R661][METRO] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1 r721_fix=1`。
- 输出 `[R661][METRO] state=DISABLED reason=missing_zone` 恰好 1 次（`disabled_count=1`）；`idle_lines=[]`；`after_disabled_mech_lines=[]`（禁用后无任何 mech 帧）；`script_errors=[]`、空刷怪 0、too_soon 0、fallback_warn 0。
- 计时：`wall_delta_script_to_disabled=13.565s`。脚本内部 `R661_WAIT_START` 超时为 10s；差额 3.565s 来自本机加载地图后首次 Think/实体初始化延迟，属于实测墙钟，不是超时数值漂移（源码常量未改）。

### 3.2 奖励基线差值（`metro_baseline_probe_r721.json`）

- 探针在守点区外围预注入 1 件 `weapon_ammo_spawn`，READY 帧 `nearby_now=1`；`state=IDLE ... base_reward=1 guard_boxes=69`。
- 两波实发：`wave=1 fired hold=1` / `wave=1 infected=30`；`wave=2 fired hold=8` / `wave=2 infected=30`；`state=DONE hold=16 waves=2`。
- 奖励自证：`reward_spawn_requested=1 reward_entities=4 nearby_total=5 result=PASS`；因 `base_reward=1`，实际增量为 `5 - 1 = 4`，验证 `delta = total - base_reward >= 4` 口径而不是旧的绝对值判定。
- 无脚本错/空刷怪/too_soon/fallback 告警；`ok=true`，`reason=metro_baseline_delta_ok`。

## 4. city 安全闸与特感七类实机（P2 主项）

设备/驱动：`run_city_probe_r721.py` 三个模式（`zone_filter` / `specials7 --tag X --classes a,b,c` / `danger_suppress`），模板 `r721_city_probe.tmpl.nut`；基于 city_c3 loose 副本 + 候选 `city_gameplay.nut`；0x40 盒内 4 个分散落点 `(3705,2425)/(3770,2425)/(3705,2470)/(3770,2470)`，站立 z=537.03；守点锚点 `(1241.5,1743.8,499)`。

### 4.1 负向/正向区域过滤（`city_zone_filter_probe_r721.json`，PASS）

- 4 名幸存者先钉在出生区（全部在守点区外）；Charger 生成后钉在守点锚点中心 6s 负向窗。
- `negative_window_active_lines=[]`，`active_before_enter_count=0`；`NEG_END` 时 Charger 实体 `sv=0,zc=6,model=charger.mdl,pos=1244,1745,483,hp=600` 仍在守点区；随后把主机移入守点锚点，`active_after_enter_count=1`，`active_lines=["[R696][CITY] state=ACTIVE hold=0 waves=0"]`，`wave1_fired=1`。
- 结论：非幸存者特感停在守点区不会触发 ACTIVE；真正幸存者进区后可触发。`ok=true`，`reason=zone_filter_charger_negative_survivor_positive_ok`。

### 4.2 特感 7 类 `sv=0` 且位于 0x40 盒（`specials7` 三批合并覆盖 zc {1,2,3,4,5,6,8}）

过程记录（如实保留失败轮次，供后续复现）：

1. 首次一次生成 7 类（`city_specials7_probe_r721.json`）失败：7 个落点过密（20–40u）导致 Charger 被挤掉血死亡，coop 同屏特感上限约 3，最终仅剩 Spitter/Tank（zc [4,8]）；两波/奖励仍正常。随后改为每批 ≤3 类、1.5s 后每隔 0.7s 逐只生成。
2. A 批（`--tag A --classes charger,spitter,tank`）PASS：`done_survivors=4`、`done_ns=3`、`inside_0x40=3`、zc `[4,6,8]`、models `charger.mdl/hulk.mdl/spitter.mdl`，两波 hold 1.0/8.0s、感染数 32/32、奖励 4 件 `nearby_total=5`、`base_reward=1`、DONE `waves=2`。
3. B 批（`--tag B --classes boomer,hunter,jockey`）失败：Boomer/Hunter 正确钉住，Jockey 在盒外（`ok=false`）。单测 Jockey（`--tag J`）console 打印 `[R721C] HOLD_NOEFF model=models/infected/jockey.mdl ... parent=1 parent_cls=player parent_pos=1241,1743,483`，说明 Jockey 生成后扑到主机身上：源码 `game\server\terror\terrorplayer.cpp` L3313–3322 在骑乘时执行 `SetJockeyVictim(player)/SetAbsOrigin(player origin)/SetParent(player)/SetMoveType(MOVETYPE_NONE)`；此后 `SetOrigin` 写入的是局部坐标，`GetOrigin()` 返回的是父节点+局部偏移，所以越钉越远。
4. 源码追查 `game\server\terror\zombiemanager.cpp` L557–649：`z_spawn` 默认按命令发起者（listen host 主机）眼睛前方 trace 的落点生成；L256–291 提供 `z_spawn_const_pos x y z` 可覆盖落点。最终把模板改为 `R721SpawnStep` 先发 `z_spawn_const_pos` 再发 `z_spawn <class>`，并在最后一只生成后发空参 `z_spawn_const_pos` 关闭固定落点；同时保留父节点原点补偿作为兜底。
5. 重跑 J 批（`--tag J --classes jockey`）PASS：Jockey 直接生成在 0x40 盒内目标点，不再靠近主机骑乘；`done_ns=1, inside=1, zc=[5], model=jockey.mdl`。
6. 重跑 B2 批（`--tag B2 --classes boomer,hunter,smoker`）PASS：`done_ns=3, inside=3, zc=[1,2,3], models=boomer/hunter/smoker.mdl`。

三批最终证据合并：

| 批次 | 类别 | zc | models | 终态非幸存者/盒内 | 两波 hold | 感染数 | 奖励 | 脚本错 |
|---|---|---|---|---|---:|---:|---|---|
| A | charger, spitter, tank | 4,6,8 | charger/hulk/spitter | 3/3 | 1.0 / 8.0s | 32/32 | 4 件，nearby 5，base 1（delta=4） | 0 |
| B2 | boomer, hunter, smoker | 1,2,3 | boomer/hunter/smoker | 3/3 | 1.0 / 8.0s | 32/32 | 4 件，nearby 5，base 1（delta=4） | 0 |
| J | jockey | 5 | jockey | 1/1 | 1.0 / 8.0s | 30/30 | 4 件，nearby 5，base 1（delta=4） | 0 |

三批均满足：`done_survivors=4`（全部 `sv=1`）、`non_survivor_sv1_seen=0`、`all_ns_inside_0x40=true`、`model_cover_ok=true`、`empty_spawn_error_count=0`、`too_soon_count=0`、`fallback_warn_count=0`、`script_errors=[]`。七类 zc 并集 `{1,2,3,4,5,6,8}` 完整覆盖 Smoker/Boomer/Hunter/Spitter/Jockey/Charger/Tank（Witch zc7 不属于本轮特感 7 类口径；R720 探针清单同口径不含 Witch）。

### 4.3 幸存者进 0x40 危险盒的负向抑制（`city_danger_suppress_probe_r721.json`，PASS）

- 布阵：bot0（Ellis）钉进 0x40 盒内 `(3705,2425,537)`，主机与 bot1/bot2 留在守点区（≈3 人）；`done_survivors=4`，其中 `danger_survivors=1`、`zone_survivors=3`。
- 结果：`wave1_fired=0, wave2_fired=0`，`[R696][CITY] state=DONE hold=16 waves=0`；16s 后照常发奖励 `reward_entities=4 nearby_total=5 result=PASS`（`base_reward=1` 时 delta=4）；`empty_spawn=0`、`too_soon=0`、`fallback_warn=0`、`script_errors=[]`；`ok=true`，`reason=danger_survivor_suppresses_waves_reward_ok`。
- 判据订正：首跑 `ok=false` 仅因 `staring_line_count=1`。核对四模式控制台发现 city_c3 是 finale 图，开局导演必然打印 `STAGE_INITIAL_DELAY -> STAGE_MEGA_MOB`（zone_filter/specials7 也都各出现 1–2 次），与本机关 `ForcePanicEvent` 无关；该条不应用作 `danger_suppress` 的失败判据。已在驱动中移除该布尔条件并在 JSON 中保留 `staring_line_count=1` 计数入档，同步报告说明。
- 附注：`danger_suppress` 布阵时 bot0 远距离瞬移进 0x40 盒（守卫盒也是 `SPAWN_FINALE` 导航区），地图原生导演仍按自己的节奏推进阶段，但不依赖本机关的两发 `ForcePanicEvent`；本机关两波均被安全闸压为 0，符合负向用例定义。

### 4.4 city 测试边界

- 仅 city_c3 一张图、loose BSP/NAV + 注入探针脚本；终态检查证明的是脚本过滤和危险盒抑制行为，不是完整 13 波战役流程。
- 七类特感分 3 批独立运行（受 coop 同屏上限与落点密度限制），没有做到 7 类同屏；Jockey 通过 `z_spawn_const_pos` 直接定点生成规避骑乘后测试，未覆盖“Jockey 骑乘宿主时脚本是否误计”的专项负例（由 `sv=0` 静态过滤与 zone_filter Charger 负例间接覆盖）。
- `z_spawn_const_pos` 为源码确认的 cheat cvar 路径（`FCVAR_CHEAT`），探针全程已开 `sv_cheats 1`；不改动正式包。

## 5. skyisle `info_director` 地图补丁与两波验证（P1/P2）

### 5.1 学习线结论与落地方式

- 全包普查确认仅 skyisle c1/c2/c3 的 `info_director` 缺 `targetname`，其余 25 图均有 `targetname="director"`；skyisle 模板确实调用 `ForcePanicEvent`，R719 报告中“skyisle 无 ForcePanicEvent”措辞有误。
- 修复：`tool/gen_skyisle.mjs` 增 `targetname:"director"`（带中文注释）；本轮不整图重编，而用最小 BSP ENTITIES 补丁 + NAV 对齐流程产出 `skyisle_map_fix\after\skyisle_c{1,2,3}.{bsp,nav}`，并写回候选 VPK（`repack_skyisle_maps_r721.mjs`）。
- lump diff（`skyisle_map_fix\lump_diff_r721.json`）：三关各自 64 lump 中仅 `ENTITIES` 变化（`only_entities_changed=true`）；静态门禁（`logs\skyisle_pkg_static_r721.json`）`ok=true`、`issues=[]`：c1/c2/c3 `info_director` 均 `hammerid=1645, origin=0 0 608, targetname=director`，`trigger_finale=0`，NAV 头 offset12 bspSize 与 BSP 字节数匹配，包内 `gameplay_mech.nut` 与候选一致。

最终 skyisle 包：`out_r721\skyisle\skyisle_campaign.vpk` 27,803,914 B，SHA-256 `06eddf6928605ec44853638fca346c291dc3e129bbedf16e9166dddd8fd741c2`，28 条；相对仅换脚本基线（27,803,842 B / `816ad27e…`）替换 6 条 `maps/skyisle_c{1,2,3}.{bsp,nav}`，其余 22 条逐字节一致；原脚本版归档至 `out_r721\archive_r721\skyisle_campaign_pre_mapfix_1798774600608`。

### 5.2 c3 实机两波探针（`logs\skyisle_probe_r721.json`，PASS）

- 使用 mapfix c3 BSP/NAV + 注入 `[R721]` 探针 + 候选 `skyisle_gameplay_mech.nut` + 包内 `urban_random.nut`；`load_seen=true`。
- 标记：`[R656][SKY] script_loaded r720_survivor=1 r721_fix=1`；IDLE `seals=3 limit=30 hold=5 base_reward=0`；READY `director_ent=1 origin=0,0,608`。
- 三印依次踩点（东→北→西）：`state=S1 seal=1 waves=0` → `state=S2 seal=2 waves=1` → `state=S3 seal=3 waves=2 hold=0`；两波观测 `wave1_infected=[32]`、`wave2_infected=[32]`；终态 `state=DONE seal=3 waves=2 hold=5.13333`；奖励 `reward_entities=4 nearby_total=4 result=PASS`（base=0，delta=4）；`script_errors=[]`、空刷怪 0、too_soon 0、fallback_warn 0。
- 截图 `shots\skyisle_r721\skyisle_c3_wave.png` 左侧被桌面窗口遮挡、右侧可见游戏场景与底部 `NAV ERRORS` 叠加层；console 内 `corrupt_navigation_final=0`、无脚本错误（`Invalid counterterrorist spawnpoint`/`SCRIPT PERF WARNING` 属基线常规日志）。

### 5.3 补丁后三图 console 复测

`logs\console_retest_skyisle_mapfix_r721.json`：3/3 PASS；c1/c2/c3 均 `load_ok/precheck_ok/postcheck_ok=true`、`missing_hiding_spot_final=0`、`corrupt_navigation_final=0`、`console_bad_final=[]`、`r721_final.r721_ok=true`、`r721_marker=true`；单图 32.4/32.1/32.1s；截图 1,924,768/2,231,202/2,119,518 B；addons 13/13 恢复、无残留进程。24 图大复测中的 skyisle 3 图为补丁前脚本包（加载级），本组 3/3 是最终正式包依据。

### 5.4 边界

只有 skyisle_c3 做了动态两波/奖励探针；c1/c2 未单独跑动态探针（以三关静态实体/NAV 门禁 + 三图 console 加载级复核覆盖）。

## 6. cruise/skyisle 奖励基线差值

- 静态审计已核 cruise 与 skyisle 都声明 `R656_BASE_REWARD` 并在 IDLE 帧采样、在 DONE 用 `delta = total - base` 判定，且无旧绝对值 `>=4` 判定（`no_abs_reward=true`、`done_delta=true`、`done_nearby=true`、`idle_base=true`）。
- skyisle_c3 动态测到 `base_reward=0`、奖励 4、`nearby_total=4`、`delta=4`（见 §5.2）。
- cruise 三图 console 均出现 `state=IDLE ready=1 center=0,0,208 hold=… base_reward=0`（`console_retest_r721.json` 中三图 `cruise_base_reward_ok=true`），且加载标记为 `script_loaded r718_guard=0x40boxes boxes=85 wave_gap=3.05 r720_survivor=1 r721_fix=1`；静态审计 `safe_settle_const`/`settled_gate` 等字段全真。**本轮未新增 cruise 两波动态探针**，其新安全稳定窗和差值口径的实机行为仅有 console 加载级 + R718/R716 旧轮同构机制实机证据支撑，列入 §11 已知边界。

## 7. island_c1 `city_manual_panic` 处置与 R719 措辞勘误

- 学习线复核（`_r721_study\study.md` §2.2）：`city_manual_panic` 是 12 张城市类图共有的市中心/守点锚点手动尸潮触发器；最终 BSP 实际盒 x/y `[-420,420]`、z `[627.01,887.01]`，出生点在盒外、守点锚点在盒内。
- 结论：它不是出生点缺陷，也不是 island_c1 独有回归；R719 报告中“起点原生 `city_manual_panic` 竞态”的措辞需要更正为“该图原生市中心/守点锚点手动尸潮盒；探针为避免初始触发做隔离，正式包不改图”。
- 处置：正式包 **不修改** island 三图；探针脚本继续隔离该触发区；本轮 README 与报告同步勘误。island 包仅换 `outdoor_gameplay.nut` 外层脚本（含安全窗清零 + 兜底诊断）。

## 8. 24 图 console 复测与 skyisle 补丁后 3 图

- 24 图复测（`logs\console_retest_r721.json`）：`all_pass=true`，24/24；`addons_held=13`、`addons_restored=13`、`residual_process=[]`；全部 `load_ok/precheck_ok/postcheck_ok=true`、`missing_hiding_spot_final=0`、`corrupt_navigation_final=0`、`console_bad_final=[]`、`r721_final.r721_ok=true`、`r721_marker=true`；单图 31.9–40.0s；截图 1,667,579–2,469,299 B。各脚本标记：city `[R696][CITY] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1 r721_fix=1`；cruise `[R656][CRUISE] script_loaded r718_guard=0x40boxes boxes=85 wave_gap=3.05 r720_survivor=1 r721_fix=1`；skyisle `[R656][SKY] script_loaded r720_survivor=1 r721_fix=1`；metro/bridge/outdoor 对应标记均含 `r721_fix=1`。
- 说明：这 24 图中的 skyisle 3 图是在地图补丁写入 VPK 之前跑的（加载级 PASS）；补丁后已用 `--only skyisle --out console_retest_skyisle_mapfix_r721.json` 重跑 3/3 PASS（§5.3），正式包验收以该 3 图结果为准。
- 24 图中其余 21 图所用候选 VPK 与最终 `final_packages` 文件逐字节相同（由 `final_update_r721.py` 校验 SHA 一致）。

## 9. 正式包更新与九包对账

`logs\final_update_r721.json`（由 `update_final_packages_r721.py` 生成）记录八套正式包：

| 包 | 来源轮次 | 字节 | SHA-256 | 相对基线替换 |
|---|---:|---:|---|---|
| `city_campaign.vpk` | R721 | 475,737,146 | `59d1aef3ced7244d6dd26e949fbcd22cde37e9a59c63c78ce65798c74df57e2c` | 1 件 `scripts/vscripts/city_gameplay.nut`（151→151，其余 150 条逐字节一致） |
| `highrise_campaign.vpk` | R721 | 475,744,127 | `237006ee82f4341cdf86dbd789c1823dbae51280825998cd04628ca8456ec94c` | 1 件 `city_gameplay.nut`（151→151，其余 150 条一致） |
| `metro_campaign.vpk` | R721 | 116,202,123 | `c0a9c719865a547dacf5c481e1659d4f10768718de988a99c8f97a15ee8ac885` | 1 件 `metro_gameplay.nut`（92→92，其余 91 条一致） |
| `bridge_campaign.vpk` | R721 | 51,635,132 | `c33a196435bd380688a95861cec92dafc3e8beeb97954294fd27c1e0645546a0` | 1 件 `bridge_gameplay.nut`（28→28，其余 27 条一致） |
| `island_campaign.vpk` | R721 | 232,537,190 | `d0036eb3fe363373af13a110968ecc51b5d8a0f677be5df42b725541671367b4` | 1 件 `outdoor_gameplay.nut`（66→66，其余 65 条一致） |
| `wheat_campaign.vpk` | R721 | 203,389,178 | `349b4c893cf3903ea25f2fad00ea45e98bf63743129e00ae1717b080d8a211ae` | 1 件 `outdoor_gameplay.nut`（75→75，其余 74 条一致） |
| `cruise_campaign.vpk` | R721 | 48,068,844 | `edf0ae57062a7f2467ab56c9e4e78bdf2c73d187e4e03cf601136af96f337db6` | 1 件 `gameplay_mech.nut`（38→38，其余 37 条一致） |
| `skyisle_campaign.vpk` | R721 | 27,803,914 | `06eddf6928605ec44853638fca346c291dc3e129bbedf16e9166dddd8fd741c2` | 6 条 `maps/skyisle_c{1,2,3}.{bsp,nav}` 相对脚本基线（28→28，其余 22 条一致；脚本已在脚本基线中） |
| `maze_campaign.vpk` | R717（未改） | 106,221,485 | `2bba92c9fb23af2f125fecba10f3097bc57be74e69404cbea258c8ce92c0caeb` | 未改 |

`final_packages\SHA256SUMS.txt` 已更新并由脚本逐包重算，九包 9/9 匹配；`README.md` 标题更新为 `# L4D2 最新战役 VPK 统一归档（2027-01-01 R721 后）`，历史 R720 叙述保留，追加 R721 叙述并更新八套表格行。重打包审计 `repack_all_r721.json`：city/highrise 151 条、metro 92、bridge 28、island 66、wheat 75、cruise 38 各替换 1 件且未替换条目逐字节一致、CRC 全过；skyisle 见 §5.1。

## 10. 学习线归档与隐私扫描

- 学习线原件：`D:\L4D2_Work\_r721_study\study.md`（41,822 B）、`sources.json`（111,075 B）、`tools\*.py` 6 个、`evidence\*.json` 等；归档到 repo：`reports/r721_study_metro_fixture_and_skyisle_island_facts.md`（41,822 B）、`reports/r721_study_sources.json`（111,075 B）。
- 隐私扫描：`logs\privacy_scan_r721.py` 对拟提交 9 文件扫描本机用户目录路径、应用数据目录、常见 token、私钥与 password 字面量；扫描结果 `PRIVACY_CLEAN 0`，9/9 文件命中数均为 0（明细 `logs\privacy_scan_r721.json`）。

## 11. 本轮已知边界与未覆盖项（如实披露）

1. **cruise 未新增两波动探针**：cruise 的 `R656_SAFE_SETTLE=0.5`、`R656_BASE_REWARD` 差值口径由静态审计 + 三图 console 加载级 `base_reward=0` 支持，未像 skyisle_c3 那样实测两波与奖励增减量；若需更强证据留待后续轮次（R722 可选项）。
2. **skyisle 仅 c3 动态两波**：c1/c2 仅有 BSP/NAV 静态门禁与补丁后 console 加载级复测，未单独跑两波踩印探针。
3. **city 探针单图/分批**：仅 city_c3 loose 副本；特感 7 类分 A/B2/J 三批（未同屏）；Jockey 通过 `z_spawn_const_pos` 定点生成未经历骑乘路径；`sv=0` 过滤与危险盒负向由 Charger/三批特感/1 名幸存者负向分别覆盖，无“全 7 类同屏 + 完整 16s 流程”的一次性端到端用例。
4. **metro 探针**：仅 metro_c3；`DISABLED` 墙钟 13.565s 含加载延迟；baseline 仅注入 1 件弹药验证差值；`metro_c1/c2` 未跑 disabled/baseline 探针（三图 console 已 PASS）。
5. **console 复测是加载级**：24+3 图均验证脚本加载、标记、盒数/选表、NAV 告警与无致命错误，不是完整波次流程测试；`Attempted to create unknown entity type camera!` 等既有基线告警按 R719/R720 口径豁免（本轮 24/3 图日志最终坏行仍为 0）。
6. **STAGE 行**：city_c3 四模式均出现 `STAGE_INITIAL_DELAY -> STAGE_MEGA_MOB`，属 finale 地图原生导演阶段推进，已从 danger_suppress 判据剔除并保留计数。
7. **island**：只改外层 `outdoor_gameplay.nut`，不改 BSP/NAV；`city_manual_panic` 保留原生行为，探针隔离。

## 12. 提交与门禁收尾

- 隐私扫描：拟提交 9 文件 `PRIVACY_CLEAN 0`（9/9 文件 0 命中），明细 `_r721_work\logs\privacy_scan_r721.json`。
- 本地提交（未 push）：主体提交 `1c1400e`（`R721: 守点机关残余缺口收口（metro 禁用/基线、city 特感七类、skyisle director、cruise 安全窗）`），提交内容为 6 个源码/生成器文件 + 本报告 + 学习线归档 2 文件，共 9 文件。
- 正式包：`final_packages` 八套更新、`SHA256SUMS.txt` 九包 9/9、`README.md` 更新；证据 `_r721_work\logs\final_update_r721.json`。
- 门禁：本轮 token `16b347e97d0a`，收尾执行 `guard.ps1 -Action end` 释放；无残留 `left4dead2` 进程，addons 13/13 已恢复。
- 本轮综合信心指数：8.5/10（详见交付汇报；低于 7 分的子项无）。
