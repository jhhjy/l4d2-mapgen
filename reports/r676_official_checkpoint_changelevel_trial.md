# R676：官方检查点转场（info_changelevel）单图实机试验报告

- 轮次：R676（自动巡航，队首 READY）
- 日期：2026-12-29
- 性质：**单图隔离试验 + 报告**。未替换现有可玩换关，未改任何已发布 VPK；生成器只新增默认关闭的实验开关。
- 目标：验证官方 `info_changelevel + info_landmark + prop_door_rotating_checkpoint + nav SPAWN_CHECKPOINT` 链路能否在自动生成地图上完成 c1→c2 转场，并保存幸存者血量/装备/BOT 数；同时明确自动 NAV 管线写入 `SPAWN_CHECKPOINT` 的可行方法。

---

## 0. 结论速览

1. **单图试验通过（9.5/10）**：city_c1→city_c2 实机测试中，仅主机在终点安全屋 4s 不转场；4 名幸存者全员入屋且终点 checkpoint 门关闭后，约 8s 自动触发 `Host_Changelevel`，加载 `city_c2`；到达后 **4 名幸存者、3 个 BOT、主机 HP 73、BOT HP 66/61/56、主机武器 `weapon_rifle`** 全部保持，无 `Going to intermission`、无脚本错误。见 `_r676_work/logs/checkpoint_probe_result.json`（`ok=true`，`reason=official_checkpoint_transition_ok`）与 `checkpoint_probe_console.log`。
2. **此前 25s 不转场的根因已定位（9.5/10）**：R675 原 NAV 的终点屋 8 块地面 nav 只有门口 1 块（id 12644，25×25）带 `SPAWN_CHECKPOINT`，主机站立的房间主区 id 304 的 `spawn_attr=0x0`。生成器 `func_nav_attribute_region` 原盒顶面为 `z0+24=440.0`，而 nav 行走面 z=440.03125；`CFuncNavAttributeRegion::ApplyNavAttributes` 对 area 仅 `hi.z += 1.0`，`region.hi.z(440.0) < area.lo.z(440.03125)` 导致 `Extent::IsOverlapping` 判假，整屋涂不上位。
3. **自动 NAV 管线写入 `SPAWN_CHECKPOINT` 的可行方法（9/10）**：把 `func_nav_attribute_region`（`spawnflags=2048`）区域盒上沿抬到穿过行走面（本轮实验用 `z0+88 = 504`，原为 `z0+24 = 440`）。运行时 `TerrorNavMesh::PostLoad` 会先对所有 `func_nav_attribute_region` 调 `ApplyNavAttributes`，随后才 `OnServerActivate → InitializeCheckpoints`；因此**不需要重新 nav_generate，旧 NAV 也能在开图时被运行时刷上 0x800**。本轮正是复用 R675 原 NAV + 新 BSP 直接通过，实证这条运行期补位路径有效。
4. **对比旧换关**：旧链 `finale_end_trigger`（单人 `OnStartTouch`）→ `point_servercommand changelevel nextMap` 绕开 `OnBeginTransition/OnBeginChangeLevel`，能加载下一图但不继承状态（R675 学习结论）；新官方链过全员+关门+无僵尸+CHECKPOINT 门控，走 `OnBeginChangeLevel` 保存并恢复状态，本轮实测状态继承。
5. **推广裁定（主代理，质量优先）**：**本轮不切默认、不替换现有可玩换关**，实验开关保持默认关闭；下一步建议先在 city/highrise 的 c1/c2 做全链启用与回归（c2→c3、highrise、VPK 重建、实机重复验证），通过后再考虑全主题推广。未实测的 c2→c3 与 highrise 边信心 6/10（<7，见 §6）。

---

## 1. 实验设计

### 1.1 生成器改动（仅实验开关，默认关闭）

文件：`D:\L4D2_Work\repo\tool\coord2map.mjs`
开关：`--checkpoint-changelevel`（`opt.checkpointChangelevel`，默认 `false`，所有改动均带中文注释）

开启后仅做以下变化，默认未开启逻辑不变：

1. 安全屋 `info_landmark` 改为逐边唯一：起点屋 `landmark_<本图名>`，终点屋 `landmark_<nextMap>`；z 抬到 `z0+32`（默认旧行为仍 `checkpoint_landmark` / `z0+4`）。
2. 不再生成旧的 point `info_changelevel` 桩（无 map/landmark，Spawn 即被引擎移除）。
3. 终点屋（有 nextMap）生成 brush 实体 `info_changelevel`：`targetname=checkpoint_changelevel_<next>`、`map=<next>`、`landmark=landmark_<next>`、`spawnflags=0`，体积 `[sx-half+12, sy-half+12, z0+24, sx+half-12, sy+half-12, z1-24]`，材质 `TOOLS/TOOLSTRIGGER`。
4. 有 nextMap 时跳过旧的 `finale_end_trigger → point_servercommand changelevel` / `game_end` 过渡链；无 nextMap 的终局关不受影响。
5. `func_nav_attribute_region`（`attr_checkpoint_room` spawnflags=2048、`attr_nomobs_room` spawnflags=8192）区域盒上沿仅在实验开关下抬到 `z0+24+64 = z0+88`（504），下沿仍 z0（416），穿过 nav 行走面 440.03125。

说明：R675 正式构建产物（`_r675_work/out_r675/city/*` 与 `final_packages`）未改动；实验 BSP/VMF 只写入 `_r676_work`。

### 1.2 实验图与编译

- 参数与 R675 city 一致：`center=22.8170,108.3665`、`radius=120`、`--weather clear`、`--time-of-day night`、`--finale-chance 0`、`--no-game-write --no-osm --terrain proc --flat-ground --curbs --crosswalks --light-boost 0.22 --ambient-boost 0.90 --night-light-scale 0.20 --night-neon-gain 0.45 --tone-max 0.88`。
- city_c1：seed 2001，shape oval，`--next-map city_c2`；city_c2：seed 2002，shape h，`--next-map city_c3`；均加 `--checkpoint-changelevel`。
- 编译：仅 `vbsp.exe -game <left4dead2>`（未跑 vvis/vrad），生成 `_r676_work/vmf/city_c1.bsp`（7,052,068 B）与 `city_c2.bsp`（6,605,304 B）。
- NAV：直接复用 R675 原 NAV（`_r675_work/out_r675/city/city_c1.nav` 11,709,740 B，6603 区；`city_c2.nav` 20,592,045 B，8766 区），用 `tool/r512_nav_patch_bspsize.mjs` 对齐注入后 BSP 的 `bsp_size`。**未重跑 nav_generate**。

### 1.3 实机探针

- 探针脚本：`_r676_work/r676_checkpoint_probe.py` + `r676_checkpoint_probe.nut.tmpl`；向实验 BSP 副本注入 `logic_script r676_checkpoint_probe`（仅实验副本，不改工程成品）。
- 启动参数：`left4dead2.exe -insecure +sv_lan 1 -console -game left4dead2 -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause -nocef -nogameoverlay +sv_cheats 1 +map city_c1 coop`。
- 测试允许瞬移/加速：探针用 `SetOrigin` 把幸存者放入/钉在终点安全屋；给主机 `weapon_rifle`，设 HP 主机 73 / BOT 66,61,56；清感染；每 1s 对终点门发 `Close`。
- 负测：仅主机在终点安全屋，3 个 BOT 留在出生屋外 4s。
- 正测：4 名幸存者全员入屋、终点门 `m_eDoorState=0(closed)` 且 `m_bLocked=0`，等待约 8s 转场；到达 c2 后等 4 名幸存者生成并稳定 2.5s 记录状态。
- 结束后临时 loose 文件全部归档到 `_r676_work/game_loose_archive/`，未永久删除。

---

## 2. VMF/实体核对结果

| 检查项 | city_c1 实验图 | city_c2 实验图 |
|---|---|---|
| `info_changelevel`（brush） | 1 个：`map=city_c2`、`landmark=landmark_city_c2`、`spawnflags=0`、`targetname=checkpoint_changelevel_city_c2` | 1 个：`map=city_c3`、`landmark=landmark_city_c3`、`spawnflags=0`、`targetname=checkpoint_changelevel_city_c3` |
| `info_landmark` | `landmark_city_c1`（起点）、`landmark_city_c2`（终点）、`rescue_room` | `landmark_city_c2`（起点）、`landmark_city_c3`（终点）、`rescue_room` |
| `prop_door_rotating_checkpoint` | 2 扇 | 2 扇 |
| `func_nav_attribute_region` | 4 个 | 4 个 |
| `finale_end_trigger` / `trigger_multiple` / `game_end` / `point_servercommand` | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

- c1 终点 landmark 与 c2 起点 landmark 同名 `landmark_city_c2` 配对；c1 终点安全屋 `attr_checkpoint_room` 盒高度实测 `z=416..504`（VMF 平面坐标）。
- c1 终点坐标证据：`info_changelevel` brush ext `(3507.4,-61.2,440)-(3883.4,314.8,584)`；`attr_checkpoint_room` ext `(3495.4,-73.2,416)-(3895.4,326.8,504)`；终点门 `(3667.38,-65.2,492.67)`；`landmark_city_c2` `(3695.38,126.8,448)`。
- 默认关闭开关生成对照：与实验 VMF 差异仅为设计内的 point `info_changelevel` 移除、landmark 改名/抬高、attr 盒抬高；默认生成与 R675 正式管线同一生成器行为（R675 正式产物另在构建链加了 `env_cubemap`，非本次开关变化）。

---

## 3. 根因诊断：为什么旧 NAV 下不刷 CHECKPOINT

### 3.1 旧 NAV 实测

用 `tool/nav_parser.py` 解析 R675 原 `city_c1.nav`（6603 区）：

- `spawn_attr & 0x800` 的区仅 **1 个**：id 12644，中心约 `(3687.5,-62.5,435.03)`，是门口 25×25 小块，属性 `0x2800`（CHECKPOINT 0x800 + NO_MOBS 0x2000）。
- 终点屋主机落点所在区 **id 304**：bbox `[3525,25,440]-[3775,300,440]`，`spawn_attr=0x0`。
- 结论：即使全员站进终点屋，`InfoChangelevelPlayerCollector` 要求每个存活幸存者 `GetLastKnownArea()->HasSpawnAttributes(SPAWN_CHECKPOINT)`（`changelevel.cpp:297-315`），仅主机所在主区就不过，必然 `m_isSurvivorOutside=true` 永不换图。

### 3.2 源码几何原因

- `func_nav_attribute_region` 刷位逻辑：`CFuncNavAttributeRegion::ApplyNavAttributes`（`terrornav.cpp:6099-6144`）对与 regionExtent 重叠的 area 把 `areaExtent.hi.z += 1.0`，再 `ClipRayToEntity`，`tr.startsolid` 才把 `m_spawnflags` OR 进 area。
- 生成器原区域盒 `z=z0..z0+24=416..440`，nav 行走面角点 z=440.03125；`region.hi.z(440) < area.lo.z(440.03125)`，`Extent::IsOverlapping` 为假，主体地面全部刷不到。只有门口/阈值小块因高度/重叠关系命中（id 12644），这就是旧 NAV 仅 1 个 CHECKPOINT 区的原因。
- 抬高到 `z0+88=504` 后，区域盒覆盖 416..504，包含 nav 面 z=440.03125；运行期 `TerrorNavMesh::PostLoad`（`terrornavfile.cpp:394-417`）在 `TheNavMesh->Load()` 内对所有 `func_nav_attribute_region` 调 `ApplyNavAttributes`，早于 `OnMapLoaded → OnServerActivate → InitializeCheckpoints`（`director.cpp:5865`、`terrornav.cpp:2857-2880`、`terrornav.cpp:2872`），因此旧 NAV 无需重导也能补上 0x800。
- 同时 `PostCustomAnalysis`（`terrornav.cpp:4809-4863`）只在 `nav_generate.cpp:3865` 生成期调用，不是常规开图路径；常规开图依靠 `PostLoad` 的 `func_nav_attribute_region` 路径。这一点与只读学习报告结论一致。

### 3.3 诊断迭代记录（证据链）

| 轮次 | 条件 | 结果 | 结论 |
|---|---|---|---|
| 诊断轮 1 | 旧属性盒（440）；探针早期 `IsAlive` API 报错 | 脚本报错后修正 | 非转场问题，修脚本 |
| 诊断轮 2 | 旧属性盒；仅主机+1 BOT 进屋，2 BOT 在外 | 25s 无转场（混入缺席因素） | 需先保证全员在内 |
| 诊断轮 3 | 旧属性盒；4 人全员入屋、门 state=0/locked=0 | 25s 超时无转场 | 定位到 nav CHECKPOINT 缺失 |
| 本轮（属性盒顶 504） | 复用 R675 NAV；4 人全员入屋、门关 | **通过**，自动转场 c1→c2 且状态保持 | 运行期 PostLoad 刷位路径成立 |

（失败轮与通过轮的 console/结果保存在 `_r676_work/logs/` 及 `game_loose_archive/`；`nav_generate_map.ps1` 本次尝试因等待超时中止，日志归档在 `_r676_work/logs/navgen_city_c1_failed_*.log`，未污染工程 NAV。）

---

## 4. 实机结果（最终一轮）

来源：`D:\L4D2_Work\_r676_work\logs\checkpoint_probe_result.json`、`checkpoint_probe_console.log`。

### 4.1 关键探针行（原文）

```
[R676] READY nav=6603 players=4 bots=3 host_spawn=-1043.86,-556.58,446.031 bot_out_count=3
[R676] PHASE1 only_host_inside host_hp=73 bot_hp=66,61,56 host_weapon=weapon_rifle door=state=0,locked=0 host_area=304 bots=3
[R676] PHASE1_WAIT elapsed=1.5 door=state=0,locked=0 host_hp=73 bot_hp=66,61,56
[R676] PHASE1_WAIT elapsed=3 door=state=0,locked=0 host_hp=73 bot_hp=66,61,56
[R676] PHASE1_OK only_host_no_transition
[R676] PHASE2 all_inside door=state=0,locked=0 host_hp=73 bot_hp=66,61,56 host_weapon=weapon_rifle survivors=4 bots=3
[R676] WAIT elapsed=2 door=state=0,locked=1 host_hp=73 bot_hp=66,61,56
[R676] WAIT elapsed=4 door=state=0,locked=1 host_hp=73 bot_hp=66,61,56
[R676] WAIT elapsed=6 door=state=0,locked=1 host_hp=73 bot_hp=66,61,56
[R676] WAIT elapsed=8 door=state=0,locked=1 host_hp=73 bot_hp=66,61,56
[R676] THINK_START is_c2=1
[R676] ARRIVE map=city_c2 survivors=4 bots=3 host_hp=73 host_weapon=weapon_rifle bot_hp=66,61,56 host_pos=-852.23,-1591.3,506.031 host_area=-1
```

Console 证据：
- `---- Host_Changelevel ----` 出现 1 次；`Map: city_c2` 出现 1 次；`Going to intermission` 0 次；脚本错误 0 条。
- 转场时 console 出现 **19 行** `Saving weapon_*_spawn ...`（`SaveEntities` 保存场景物品/装备状态）。
- `PHASE2` 时终点门 `state=0(closed), locked=0`；约 2s 后门自动 locked=1，约 8s 后实际转场（与 `changelevel_pause_interval` 默认 8s 一致）。
- 负测 `PHASE1_OK only_host_no_transition`：仅主机在安全屋 4s 内无提前转场，`premature_map_before_phase1_ok=false`。

### 4.2 到达状态核对

| 项目 | 转场前设定（c1） | 转场后实测（c2） | 判定 |
|---|---|---|---|
| 幸存者数 | 4 | 4 | PASS |
| BOT 数 | 3 | 3 | PASS |
| 主机血量 | 73 | 73 | PASS |
| BOT 血量 | 66,61,56 | 66,61,56 | PASS |
| 主机手持武器 | `weapon_rifle` | `weapon_rifle` | PASS |
| 地图 | city_c1 | city_c2（`Map: city_c2`） | PASS |
| intermission | 不应进入 | `Going to intermission` 0 次 | PASS |
| 到达位置 | — | `(-852.23,-1591.3,506.031)`，贴近 c2 起点 `(-852.23,-1554.5,512)`/`landmark_city_c2 (-852.23,-1554.5,508)` | PASS（偏移由 checkpoint 相对坐标决定） |

- 失败项：无。探针 `result.ok=true`、`checks` 四项全 true。
- 注：到达行 `host_area=-1` 是探针 `NavMesh.GetNavArea` 当帧查找结果（可能新图 nav/VScript 时序，原因未深究，信心 4/10）；不影响本次状态继承与转场判定。

---

## 5. 新旧换关对比

| 维度 | 旧链（R675 及当前默认） | 新官方链（R676 实验开关） |
|---|---|---|
| 触发实体 | `trigger_multiple finale_end_trigger`（`OnStartTouch`，单人即可触发） | brush `info_changelevel` + `info_landmark` 逐边配对 |
| 门控 | 无（踏入触发体即换图） | 全员存活幸存者在触发体且 lastKnownArea 带 `SPAWN_CHECKPOINT`（0x800）；至少 1 名人类；区内无僵尸；`GetCheckpoint()` 非空且全部 checkpoint 门关闭；`IsTransitionAllowed()` 通过 |
| 换关实现 | `point_servercommand Command "changelevel <next>"`，引擎直换（`Host_Changelevel`），绕开 Director 转场 | `InfoChangelevel::UpdateChangelevel → StartChangeLevel → TheDirector->OnBeginTransition(true) → OnBeginChangeLevel(map)` |
| 转场状态保存 | 不保存（R675 学习结论：`m_wasTransitioned=false`、BOT/血量/装备不继承） | 保存并恢复：本轮实测 HP 73/66/61/56、`weapon_rifle`、4 人+3 BOT 全部保持；console 19 行 `Saving ...` |
| 实际 c1→c2 加载 | 可加载（旧轮验证） | 本轮实测可加载 `city_c2` |
| 提前 intermission 风险 | 旧轮已修复 c1/c2 同时生成 finale 的问题；但仍是协议外换图 | 本轮 `Going to intermission` 0 次 |
| 自动 NAV 要求 | 无 | 终点屋 nav 区需带 `SPAWN_CHECKPOINT`；靠抬高 `func_nav_attribute_region` 盒到 z0+88 运行期刷位（无需重导 NAV） |
| 当前生产影响 | **仍是默认，未改动，现有可玩换关不变** | 仅 `--checkpoint-changelevel` 实验开关开启时生效；未启用默认 |

---

## 6. 风险清单与信心评分

| 结论/项 | 信心 | 说明 |
|---|---:|---|
| city_c1→city_c2 官方检查点单图转场通过 + 状态继承 | **9.5/10** | 实机日志、result JSON、console 保存行、到达状态四项全 PASS |
| 根因是 attr 盒顶面 440 与 nav 行走面 440.03125 不重叠 | **9.5/10** | 源码 `ApplyNavAttributes` + R675 NAV 解析 area304=0x0/仅 12644=0x2800 + 抬高后通过 |
| 运行期 `PostLoad` 可用旧 NAV 补 SPAWN_CHECKPOINT | **9/10** | 源码时序 + 本轮复用 R675 NAV 实机通过；未直接输出 nav 位表（由全员门控通过间接证明） |
| 默认关闭开关不影响既有生产路径 | **8.5/10** | 代码分支默认 false；未重建正式六图/VPK，生产文件未动 |
| 推广到 city/highrise c2→c3、highrise c1→c2 边 | **6/10（<7，不确定）** | 本轮只测 city_c1→c2 一条边；c2 终点 info_changelevel/门/属性区虽已生成并检查，但未实机走 c2→c3，未测 highrise |
| 全主题推广（metro/island/wheat/maze 等） | **5/10（<7，不确定）** | 未在非 city 主题实测，门位置/landmark 命名/房间属性区覆盖需逐主题回归 |
| 门开着不转场的反向负测 | **6/10（<7，未实测）** | 源码 `AreAllDoorsClosed` 要求门全关（9/10）；本轮只验证门关时通过，未跑“全员在内+门开”反向实机用例 |
| 到达 c2 时 `NavMesh.GetNavArea` 返回 -1 的原因 | **4/10（<7，不确定）** | 仅观察数值，未展开排查；不影响转场/状态继承证据 |
| 旧链不继承状态 | **8/10** | 沿用 R675 源码学习结论（`client.cpp`/`director.cpp`）与旧轮观察；本轮未重跑旧链对照 |

综合信心：**9/10**（单图核心验证完成；不确定项集中在多边/多主题推广和反向门开负测）。

---

## 7. 主代理裁定与下一步

**裁定：单图试点成功，本轮不切换默认、不替换现有可玩换关；实验开关默认关闭保留，待下一轮（或后续队列项）先在 city/highrise 做全链启用与回归。**

理由：
1. `--checkpoint-changelevel` 仅在 city_c1/c2 实验 VMF/BSP/旧 NAV 上验证了 c1→c2 一条边；正式六图 VPK、c2→c3、highrise 和 c3 终局链均未重建/回归，直接切默认违反“不破坏现有可玩换关”与质量优先。
2. 属性盒抬高修复对所有生成图都有价值（修掉旧默认主体地面刷不上 CHECKPOINT 的几何缺陷），但默认开启会改变所有 VMF 几何/输出，需要全套重建/编译/NAV/审计/VPK 验收后再定。

建议后续实施清单：
- 将 `--checkpoint-changelevel` 接入 `build_type_campaign.ps1`（先 city/highrise 两主题），并让属性区 `_clAttrTop=z0+88` 对所有检查点关生效（或随官方模式一起默认）。
- 生成/编译 city+highrise 六图 → 重新 nav_generate 或直接复用旧 NAV 验证运行期刷位 → 实机跑 c1→c2、c2→c3 官方转场回归（字段核对同本轮：HP/武器/BOT/无 intermission/landmark 落点）。
- 检查终点门 targetname 改 `checkpoint_exit`（学习报告建议）与起点屋是否补 `PLAYER_START|CHECKPOINT`；保留 c3 终局现有 R677 计划，不在本轮混改。
- 全主题逐一验证前不推全主题。

---

## 8. 产物清单

仓库内：
- `D:\L4D2_Work\repo\tool\coord2map.mjs`（实验开关 `--checkpoint-changelevel`，默认关闭，中文注释）
- `D:\L4D2_Work\repo\reports\r676_official_checkpoint_changelevel_trial.md`（本报告）
- `D:\L4D2_Work\repo\reports\r676_official_checkpoint_changelevel_trial_stats.json`（结构化统计）
- `D:\L4D2_Work\repo\reports\r676_study_checkpoint_changelevel.md`（只读学习线报告副本）
- `D:\L4D2_Work\repo\reports\r676_study_checkpoint_changelevel_sources.json`（学习线来源清单副本）

工作/证据目录（不提交）：
- `_r676_work/vmf/city_c1.vmf|bsp`、`city_c2.vmf|bsp`
- `_r676_work/r676_checkpoint_probe.py`、`r676_checkpoint_probe.nut.tmpl`
- `_r676_work/logs/checkpoint_probe_result.json`、`checkpoint_probe_console.log`
- `_r676_study/`（学习线原始报告、脚本与抽取 JSON）

统计来源：`checkpoint_probe_result.json`、`checkpoint_probe_console.log`、`nav_parser.py` 解析 R675 NAV、VMF 实体扫描；未重新构建正式 VPK（`final_packages` 保持 R675 版本）。