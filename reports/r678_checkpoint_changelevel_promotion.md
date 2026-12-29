# R678：官方检查点转场推广到 city/highrise 六图报告

- 轮次：R678（自动巡航，队首 IN_PROGRESS → 收口）
- 日期：2026-12-29
- 性质：**生成器 + 构建入口改造 + 六图全链重建（VMF/编译/烘焙/nav_generate/VPK）+ 正式包更新 + 四边转场实机回归 + 两条 c3 终局不回归 + 只读学习线**
- 目标（QUEUE R678）：把官方 `info_changelevel` 检查点转场从 R676 单图试点推广到 city/highrise 六图；构建器接入 `--checkpoint-changelevel`；全链重建/烘焙/NAV/VPK；实机回归 c1→c2、c2→c3 与 c3 终局不回归；报告/统计/隐私/本地提交（不 push）+ 至少一条只读学习线。

---

## 0. 结论速览

1. **六图全链重建完成，结果全部 PASS**：city/highrise 各三关重生成 VMF、编译 exit 0（`build_formal_{city,highrise}_r678.log`）、烘焙 6/6（`bake_all_r678.json`：`all_ok=true`，每图 `f7_seen=true`、`sample_16_seen=true`、`console_has_error=false`）、`nav_generate` 六图正式重建 NAV 全部 `exit=0`（`navgen_r678_driver.log` 末行 `ALL_DONE all_ok=True`）、静态审计 **122/122 checks PASS**（`static_audit_r678.json`）、两套 VPK 各 150 条目全 CRC/SHA PASS（`vpk_audit_r678.json`）、`final_packages` 9 包全量复核 mismatch=[]（`final_packages_update_r678.json`）。综合 `all_ok=true`。信心 9.5/10。
2. **代码改动**：`tool/coord2map.mjs` +28/−11、`tool/build_type_campaign.ps1` +12/−0（`git diff --numstat`）。核心裁定：① highrise 类型（=city/highrise）三关**统一**追加 `--checkpoint-changelevel`，新增 `-NoCheckpointChangelevel` 回退开关；② 起点屋恒命名 `landmark_<本图名>`（**含 c3 终局关**，供上一关 `info_changelevel` 落地），起点属性区 `PLAYER_START|CHECKPOINT=2176`、顶面抬到 `z0+88`；③ c1/c2 终点屋命名 `landmark_<下一关>`、`info_changelevel` brush、属性区 2048 顶面 `z0+88`、出口门改名 `checkpoint_exit`；④ c3 终点屋保持旧名 `checkpoint_landmark`、属性区不抬（`z0+24`）、两扇门均保持 `checkpoint_entrance`，不生成 `info_changelevel`，避免干扰 R677 终局链。信心 9.5/10。
3. **重叠属性区 OR 语义获直接证据**：nav_generate 后六图起点屋地面区为 `0x2880`（PLAYER_START|CHECKPOINT|NO_MOBS，city_c1/c2 35/59 个，c3 3 个），c1/c2 终点屋为 `0x2800`（CHECKPOINT|NO_MOBS，8/13 个），没有出现 8192 覆盖 2048 的情况；学习线 R1（6.5/10）在本轮 navgen 阶段被实证排除。来源：`static_audit_r678.json` 的 `spawn_attr_hist`。信心 9/10。
4. **四条官方转场边实机探针全 PASS**：city_c1→c2（46.2 s）、city_c2→c3（45.4 s）、highrise_c1→c2（43.9 s）、highrise_c2→c3（43.9 s）均 `ok=true`、`reason=official_checkpoint_transition_ok`；每条边 8/8 checks true；到达新图 4 幸存者/3 BOT、host HP 73、BOT HP `66,61,56`、`weapon_rifle` 全保持；console 0 条 `Most gross danger`/`Failed to find checkpoint`/`Going to intermission`/`SCRIPT ERROR`，`Host_Changelevel` 各 1 次，`Restoring 11 transitioned weapon spawns` 各 1 次。来源：`logs/checkpoint_probe_result_*.json`、`logs/checkpoint_probe_console_*.log`。信心 8.5/10。
5. **两条 c3 终局回归 PASS（R677 不回归）**：city_c3（47.2 s）与 highrise_c3（46.9 s）均 `ok=true`、`escaped_count=4`（Rochelle/Ellis/Nick/Coach 全 `ESCAPED:`）、`escaped_after_all=true`、`premature_win=false`、`host_only_no_win=true`、`truck_static=true`、`board_areas_ok=true`（新 NAV 区域 894/894/1353/1172）、`script_errors=[]`。与 R677 相同的限制：真实 `+USE` 未触发，由官方 `ForceFinaleStart` 兜底（`start_via_force_fallback=true`）。来源：`logs/finale_probe_result_{city_c3,highrise_c3}.json`。信心 8.5/10。
6. **正式包已更新**：`final_packages/city_campaign.vpk`（R678，475,714,484 B，sha256 `a538c24b…`）与 `highrise_campaign.vpk`（R678，475,722,363 B，sha256 `8af305aa…`），旧 R675 包备份到 `_r678_work/original`，`SHA256SUMS.txt` 与 `README.md` 同步更新且 9 包全量复核通过。信心 9.5/10。
7. **只读学习线已交付并归档**：`reports/r678_study_checkpoint_changelevel_promotion.md`（53,225 B，sha256 `85e85937…`）与 `..._sources.json`（22,449 B，`3e707a28…`）；学习线独立审计 110/110 PASS，确认“c3 也必须传参”“c3 终点屋不抬 attr”“旧链清零”三条硬规则，并给出 R1–R9 风险清单。信心 9/10。
8. **未实测/低信心项（均 <7）**：四条转场边由探针瞬移 4 人入屋 + 脚本 `Close` 关门，**未验证真人 `+USE` 关门与真实 BOT 跟随出屋**（6.0/10）；c3 `env_outtro_stats` 统计滚动与退出大厅未等待验证（5.5/10）；物资跨图仅从 console 看到 `Restoring 11 weapon spawns + 3 weapons`，未做药丸/弹药 count=1 的专项物品验证（6.5/10）；出口门 `checkpoint_door_-02.mdl` 无解锁动画属预期差异（8.0/10 认知，未切模型）。

---

## 1. 需求边界与裁定说明

| 类别 | 内容 |
|---|---|
| 用户要求 | 本机 Windows 执行；本地提交不 push；所有代码带中文注释；质量优先；不设时间/额度上限；技术问题主代理直接裁定；每轮至少一条只读学习线；启动游戏前先读 console.log 确认无报错；收尾更新 STATE/QUEUE 并释放门禁锁 |
| 主代理裁定 1 | c3 终局关也启用 `--checkpoint-changelevel`：不启用则 c3 起点 landmark 仍是 `checkpoint_landmark`，与 c2 出口 `info_changelevel.landmark=landmark_city_c3` 断链（学习线与构建前预检均定位为 P0 阻断），故 `build_type_campaign.ps1` 对 highrise 类型三关统一传参 |
| 主代理裁定 2 | c3 终点屋不抬 `attr_checkpoint_room`（保持 z0+24）、不改名 `checkpoint_exit`、不生成 `info_changelevel`；否则会与 R677 的 `attr_finale_room(0x40)` 重叠并可能污染终局区，故用 `_clEndActive = opt.checkpointChangelevel && isRescue && _clHasNext`、`_clAttrRaise = opt.checkpointChangelevel && (!isRescue || _clHasNext)`、`_clDoorName` 门控 |
| 主代理裁定 3 | 不采纳学习线 R1“把 nomobs 合并进 checkpoint 单区”的建议：本轮 navgen 实测 `spawn_attr_hist` 已出现 `0x2880`/`0x2800`，说明 PostCustomAnalysis 当前按 OR 写入，无需改动已生成的区域结构；保持与官方“start 2176 单区 + nomobs 独立区”同构，减少变更面 |
| 子代理建议（学习线） | 报告中明确两条官方口径差异（出口门 `-02` 无解锁动画、`PLAYER_START` 使 mission 统计不重置）；把 `audit_checkpoint_vmf.mjs` 作为提交前门禁（本轮把其结论并入本报告与 `static_audit_r678.json`，脚本留在 `_r678_study` 未入仓库） |
| 只读学习线 | 子代理 `R678只读学习检查点推广` 已交付：`_r678_study/R678_study_checkpoint_changelevel_promotion.md` + `sources_r678.json`（40 条来源）+ `audit_checkpoint_vmf.mjs` + `audit_six_maps_r678.json`；全程只读，只写 `_r678_study`；已去主机名净化并复制入 `reports/` |

---

## 2. 代码改动（`git diff --numstat`：2 文件，+40/−11）

### 2.1 `tool/coord2map.mjs`（+28/−11）

1. **起点/终点 landmark 拆分（约 L7499-7510）**：起点屋恒为 `landmark_<opt.name>`（不再因 `isRescue` 改名为 `checkpoint_landmark`）；终点屋仅 `isRescue && _clHasNext`（c1/c2）命名为 `landmark_<_clNextMap>`，无下一关的 c3 终点保持旧名 `checkpoint_landmark`。起点 landmark/属性区因参与转场抬到 `z = floorTop + 8` / 顶面 `z0+88`；c3 终点 landmark 保持 `z0+4`、属性区顶面保持 `z0+24`。
2. **官方 `info_changelevel` 刷体（约 L7521-7540）**：`_clEndActive = Boolean(opt.checkpointChangelevel) && isRescue && _clHasNext`；仅 c1/c2 生成 1 个 brush `info_changelevel`（`targetname=checkpoint_changelevel_<next>`、`map=<next>`、`landmark=landmark_<next>`、`spawnflags=0`、房内缩 12u、底=地板顶、顶=z1−24）；c3 不生成。
3. **属性区（约 L7542-7556）**：`_clAttrRaise = Boolean(opt.checkpointChangelevel) && (!isRescue || _clHasNext)`；`_clAttrTop = _clAttrRaise ? z0 + 24 + 64 : z0 + 24`；起点屋 `_clRoomAttrFlags = (opt.checkpointChangelevel && !isRescue) ? (2048 | 128) : 2048`（即 2176，仅官方模式）；终点屋仍 2048。`attr_nomobs_room` 保持同框 8192。
4. **终点门命名（约 L7601-7610）**：`_clDoorName = (opt.checkpointChangelevel && isRescue && _clHasNext) ? "checkpoint_exit" : "checkpoint_entrance"`；c1/c2 起点 `checkpoint_entrance` + 终点 `checkpoint_exit`，c3 两扇均 `checkpoint_entrance`。
5. **旧链门控**：`!opt.finaleRescue && !_officialClMode` 才生成旧 `finale_end_trigger`/`point_servercommand`；c1/c2 在官方模式下旧链清 0，c3 走 R677 的 `finaleRescue` 分支不受影响（R677 代码已在 HEAD `92af219`）。
6. 所有新增/修改行均带中文注释（`// 【R678 推广】…`）。

### 2.2 `tool/build_type_campaign.ps1`（+12/−0）

- param 块新增 `[switch]$NoCheckpointChangelevel`（带中文注释说明回退用途）。
- 生成参数处：`if ($Type -eq 'highrise' -and (-not $NoCheckpointChangelevel)) { $argv += '--checkpoint-changelevel' }`，对 city/highrise 三关统一追加；其它 Type 不受影响。
- 本轮实际构建命令（两套同参，仅 `-Name/-OutDir` 不同）：
  `powershell -NoProfile -ExecutionPolicy Bypass -File tool\build_type_campaign.ps1 -Type highrise -Name <city|highrise> -Center '22.8170,108.3665' -Radius 120 -OutDir <_r678_work\out_r678\<type>> -Compile -Force` → 两套 exit 0；打包用同参 `-ReuseArtifacts -Package -Force` → 两套 exit 0。

> 过程记录：首次 city 构建启动时脚本尚未加入 c3 传参，发现 c3 起点 landmark 仍为旧名后已中止并把半成品归档到 `_r678_work/archive/city_abort_oldscript_20261229_144249/city`，修正后两套重新冷构建；最终产物均来自修正后脚本。

---

## 3. 六图产物、烘焙与 NAV 重建

### 3.1 产物字节数 / SHA256（前 16 位；完整值见 stats）

| 地图 | VMF B / sha256 | BSP（烘焙后）B / sha256 | NAV B / sha256 | 静态 checks |
|---|---|---|---|---|
| city_c1 | 11,432,008 / `bb90eaeee6979e79` | 66,651,348 / `95e8d5fbe349246a` | 16,244,186 / `0a76fc284dd21555` | 17/17 |
| city_c2 | 10,775,571 / `21f7263c6e4a68ef` | 63,042,680 / `9ccaa7e199c05df9` | 30,892,010 / `237f41e0dc23108c` | 17/17 |
| city_c3 | 12,655,277 / `5298ff637f74c2c0` | 55,034,144 / `790ae5ed422b55d9` | 20,000,483 / `b654cb693c3f5232` | 27/27 |
| highrise_c1 | 11,432,028 / `c7c60467783706ca` | 66,653,684 / `a41344c4df5ca86c` | 16,239,831 / `a74590e4b1c90905` | 17/17 |
| highrise_c2 | 10,775,591 / `e7abfda609efcf9a` | 63,045,004 / `82a0df1eb6cbb31a` | 30,897,280 / `894f089b2249efb8` | 17/17 |
| highrise_c3 | 12,655,281 / `0c28ac404810fdd5` | 55,036,380 / `1a252f96fd8d9d67` | 20,000,483 / `ac730a51b1f00a3d` | 27/27 |

### 3.2 烘焙（`bake_all_r678.json`，时间戳 `20261229_145542`）

| 地图 | 预烘焙 BSP | 烘焙后 BSP | f7 | sample16 | console_has_error | 秒 |
|---|---:|---:|---|---|---|---:|
| city_c1 | 46,808,108 | 66,651,348 | true | true | false | 55.0 |
| city_c2 | 43,199,168 | 63,042,680 | true | true | false | 51.9 |
| city_c3 | 35,190,556 | 55,034,144 | true | true | false | 51.4 |
| highrise_c1 | 46,810,436 | 66,653,684 | true | true | false | 52.4 |
| highrise_c2 | 43,201,484 | 63,045,004 | true | true | false | 51.4 |
| highrise_c3 | 35,192,784 | 55,036,380 | true | true | false | 51.4 |

`residual_process=[]`、`addons_held=13`、`addons_restored=13`、`all_ok=true`；日志 `logs/bake_r678_stdout.log` 末行 `SUMMARY_ALL_OK True residual [] held 13 restored 13`。

### 3.3 NAV 正式重建（`nav_generate;nav_save`，`nav_max_view_distance 2000`）

- 工具：`run_navgen_all_r678.ps1` / `navgen_r678_one.ps1`（逐图把烘焙 BSP 注入 nav harness 实跑 `nav_generate;nav_save`，再按正式 BSP 长度对齐 NAV header，HTTP 头部 `header_bsp_size` 与正式 BSP 字节完全一致，静态审计 `nav_bsp_size_ok=true` 6/6）。
- 完成时间：city_c1 15:07:32、city_c2 15:16:20、city_c3 15:22:57、highrise_c1 15:29:30、highrise_c2 15:38:18、highrise_c3 15:45:01；driver `ALL_DONE all_ok=True`。
- 六图 NAV 统计：

| 地图 | 区域数 | 连通分量 | 主连通区 | 主连通率 | 基线 R675 | flags 摘要 | spawn_attr 直方图 |
|---|---:|---:|---:|---:|---:|---|---|
| city_c1 | 6,585 | 120 | 6,202 | 0.941838 | 0.941693 | PS 35 / CP 43 / NM 43 / FIN 0 / RV 0 | `0x0000:6542, 0x2800:8, 0x2880:35` |
| city_c2 | 8,752 | 120 | 8,355 | 0.954639 | 0.954825 | PS 59 / CP 72 / NM 72 / FIN 0 / RV 0 | `0x0000:8678, 0x2800:13, 0x2880:59, 0x10000:2` |
| city_c3 | 6,955 | 121 | 6,614 | 0.950971 | 0.950978 | PS 3 / CP 4 / NM 4 / FIN 3 / RV 35 | `0x0000:6914, 0x0040:2, 0x2840:1, 0x2880:3, 0x8000:35` |
| highrise_c1 | 6,585 | 120 | 6,202 | 0.941838 | 0.941693 | PS 35 / CP 43 / NM 43 | `0x0000:6542, 0x2800:8, 0x2880:35` |
| highrise_c2 | 8,752 | 120 | 8,355 | 0.954639 | 0.954825 | PS 59 / CP 72 / NM 72 | `0x0000:8678, 0x2800:13, 0x2880:59, 0x10000:2` |
| highrise_c3 | 6,955 | 121 | 6,614 | 0.950971 | 0.950978 | PS 3 / CP 4 / NM 4 / FIN 3 / RV 35 | `0x0000:6914, 0x0040:2, 0x2840:1, 0x2880:3, 0x8000:35` |

- 说明：`0x10000` 为 c2 原有 RESCUE_CLOSET 2 区（旧行为，非本轮新增）；c3 终点屋南侧门口台阶 1 个 `0x2840 = CHECKPOINT|NO_MOBS|SPAWN_FINALE` 与主 0x40 大区（id189，300×300，纯 0x40）并存，旧 R675/R677 NAV 同类台阶 CHECKPOINT 区已存在，非本轮回归。c3 起点屋 3 个 0x2880 位于 `landmark_city_c3`/`landmark_highrise_c3` `(-1086.9,-1508.75)` 附近；0x8000 共 35 区，其中 21 区中心直接落在卡车箱内（[4106..4466]×[2764..3254]×[447..489]），终局区→0x8000 BFS 可达（2 跳，访问 15 区）。
- 六图主连通率相对 R675 基线变化最大为 city_c2 −0.000186，全部远小于允许回退 0.003。

---

## 4. 静态审计（`logs/static_audit_r678.json`，all_ok=true）

- 脚本：`_r678_work/scripts/static_audit_r678.py`（全中文注释），审计源文件为**烘焙后正式 BSP + navgen 后正式 NAV + VMF**；逐图 17 或 27 项 checks，共 **122/122 PASS**。
- c1/c2（每图 17 项）：`info_changelevel` 恰好 1 个且是 brush、键为 `map=下一关` / `landmark=landmark_下一关`、`spawnflags=0`；起点/终点 landmark 各 1；**跨图配对：下一关 BSP 中恰好存在 1 个同名 `info_landmark`**（c2 校验 c3，c1 校验 c2）；旧链 `finale_end_trigger=0`、`game_end=0`、`point_servercommand=0`；`func_nav_attribute_region` spawnflags 集合恰为 `[2176,2048,8192,8192]`；门名恰为 `[checkpoint_entrance, checkpoint_exit]`；无 `trigger_finale`/`env_outtro_stats`；NAV BSP 尺寸一致、起点有 0x800+0x80、终点有 0x800、无 0x40/0x8000、主连通率不回退。
- c3（每图 27 项）：`trigger_finale` 1 个（`FinaleTrigger`、`StartDisabled=0`）；`func_nav_attribute_region` 6 个（`64,32768,2176,2048,8192,8192`）；`env_outtro_stats` 1；`FinaleBoardRelay` 含 `RollStatsCrawl 12.5s` 与 `FinaleEscapeFinished 2.5s`；`info_survivor_position` 8；`logic_auto` 2；`trigger_multiple` 1；`FinaleRelay` 含 4 条 `survivor_start_1..4 Kill`；静止 `TruckProp` 坐标 `(4286.41,3009.11,486)`；死类 `game_end/env_entity_maker/func_train/path_track` 全 0、死名（ReturnBlock 等）实体/输出/VMF 命中全 0、悬空输出 0；c3 无 `info_changelevel`、无 `checkpoint_exit`；NAV 有 0x40、主 0x40 区纯 0x40 且 ≥200×200、c3 起点屋 0x880、0x8000 邻域与 inner≥18、终局→登车可达、主连通率不回退。
- 关键实体坐标（BSP 实读）：c1 终点 landmark `landmark_city_c2` `(3695.38,126.8,448)`、门 `checkpoint_exit` `(3667.38,-65.2,492.67)`；c2 终点 `landmark_city_c3` `(3765.03,3890.09,508)`、门 `(3737.03,3698.09,552.67)`；c3 起点 `landmark_city_c3` `(-1086.9,-1508.75,491)`、终局 `trigger_finale` `(4646.41,3009.11,483)`、终点 `checkpoint_landmark` `(4646.41,3009.11,463)`；highrise 同坐标仅名称前缀不同。六图 VMF 的旧链文本 `finale_end_trigger/finale_endcmd/finale_game_end` 计数全 0。

---

## 5. 实机回归

### 5.1 探针与前置

- 转场探针：`_r678_work/r678_checkpoint_probe.py` + `r678_checkpoint_probe.nut.tmpl`（全中文注释）；从**最终 out_r678 BSP** 动态读取 `info_landmark`/`checkpoint_exit`/`info_changelevel` 坐标，往 from/to 两图 BSP 副本注入临时 `logic_script` 并用 `tool/r512_nav_patch_bspsize.mjs` 对齐 NAV 头，写入游戏 `maps/` 跑真实 `+map <from> coop`，测试后临时 loose 文件全部归档到 `_r678_work/game_loose_archive`（不永久删除）。
- 启动前已按用户要求检查 `console.log` 尾部无 `Host_Error/FATAL/Engine Error/Error reading map/Unable to load map` 等致命行（探针自动执行并另存 `console_pre_r678_*.log`）；启动参数含 `-insecure +sv_lan 1 -console -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause +sv_cheats 1 +map <map> coop`。
- 探针流程：READY → 发 `weapon_rifle`+`item_first_aid` → 设 HP（host 73、BOT 66/61/56）→ **Phase 1 负测：仅 host 瞬移进终点屋、3 BOT 钉在屋外 4 s，不应转场** → Phase 2 全员入屋、清感染、终点门每 1 s 补发 `Close` → 约 8 s 后官方 `Host_Changelevel` → 到新图等 4 人齐集并稳定 2.5 s 记录 ARRIVE。测试用 `SetOrigin` 属测试允许瞬移，不写回 VMF。

### 5.2 四条官方转场边（全部 PASS）

| 边 | ok | 耗时 s | 负测（仅 host 4 s） | 到达人数/BOT | host HP / 武器 | BOT HP | 到达 host 位置 | console 关键计数 |
|---|---|---:|---|---|---|---|---|---|
| city_c1→city_c2 | true | 46.2 | 无提前 Host_Changelevel/intermission | 4 / 3 | 73 / weapon_rifle | 66,61,56 | `(-951.308,-1700,502.92)` | Host_Changelevel=1；intermission=0；MostGross=0；FailedCP=0；Restoring 11 spawns=1 |
| city_c2→city_c3 | true | 45.4 | 同上 | 4 / 3 | 73 / weapon_rifle | 66,61,56 | `(-1086.9,-1508.75,483.033)`（c3 起点 landmark） | 同上；无任何 Finale 事件 |
| highrise_c1→highrise_c2 | true | 43.9 | 同上 | 4 / 3 | 73 / weapon_rifle | 66,61,56 | `(-775,-1600,506.04)` | 同上 |
| highrise_c2→highrise_c3 | true | 43.9 | 同上 | 4 / 3 | 73 / weapon_rifle | 66,61,56 | `(-1086.9,-1508.75,483.033)`（c3 起点 landmark） | 同上；无任何 Finale 事件 |

- 每条边 `checks` 8/8 true：`host_hp_73`、`bot_hp_66_61_56`、`weapon_rifle`、`survivors_4`、`bots_3`、`no_premature`、`no_intermission`、`no_script_errors`。
- Phase 1 日志显示仅 host 在屋内 4 s 内 `door=state=0,locked=0`、无转场；全员入屋后约 2 s 内门被 `LockAllDoors` 锁定（`WAIT elapsed=2..8 door=state=0,locked=1`），约 8 s 后进入新图。四条边均 `Host_Changelevel=1`、`Going to intermission=0`、`SCRIPT ERROR=0`、`Most gross danger=0`、`Failed to find checkpoint=0`。
- 实体迁移证据：四条边 console 均出现 14 条 `Saving <weapon/ammo spawn> ...` 与 1 条 `Restoring 11 transitioned weapon spawns`（另有 `Restoring 3 transitioned weapons`、`Restoring 0 transitioned prop_physics`），说明检查点 PVS 内物资/武器确实被保存并还原到新图；但**未做**“药丸/ammo_spawn count=1 定点跨图”的专项物品核对（见 §8）。
- 说明：到达新图后日志 `host_area=-1` 是注入 VScript 在新图 `NavMesh.GetNavArea(pos,0)` 未取到区域编号（出发图 host_area 分别 304/236 正常），`host_pos` 与起点 landmark/起点屋一致，且 4 人、血量、武器、后续游戏逻辑均正常；`host_area` 不作为验收阈值，报告如实记录。

### 5.3 c3 终局不回归（两条均 PASS，R677 同口径）

| 指标 | city_c3 | highrise_c3 |
|---|---|---|
| 结果 / 耗时 | `ok=true`、`official_finale_chain_ok`、47.2 s | `ok=true`、`official_finale_chain_ok`、46.9 s |
| `escaped_count` / `escaped_after_all` | 4 / true（Rochelle、Ellis、Nick、Coach 全 `ESCAPED:`） | 4 / true（同左） |
| `premature_win` / `host_only_no_win` | false / true | false / true |
| `truck_static` | true（三次采样均为 `4286.41,3009.11,486`） | true（同左） |
| `board_areas` / `board_areas_ok` | 894 / 894 / 1353 / 1172，true | 同左，true |
| `trigger_states` | ready=2、use_check=2、fallback=2、ack=4 | 同左 |
| `start_via_real_use` / `start_via_force_fallback` | false / true（与 R677 相同：探针真实 +USE 未触发，走官方 `ForceFinaleStart` 兜底） | false / true |
| console 关键计数 | MostGross=0、FailedCP=0、intermission=0、SCRIPT ERROR=0、Failed to compile script=0 | 同左 |

- 与 R677 的差异：本轮 NAV 经 `nav_generate` 正式重建，登车区编号由 R677 静态补丁的 1049/1049/1353/1172 变为 894/894/1353/1172，`board_areas_ok` 仍为 true；终局主区域 id 仍为 189（纯 0x40，300×300）。
- c3 探针注入的 `logic_script` 在目的地检查中不依赖 c3 的 `landmark_city_c2`（c3 只有 `landmark_city_c3`），到达判定 `ARRIVE map=city_c3` 正常；未触发 c3 的 `trigger_finale`（console 0 条 Finale 相关事件）。

---

## 6. VPK 打包与 `final_packages` 更新

| 包 | 字节 | SHA256 | VPK 条目 | 审计 |
|---|---:|---|---:|---|
| city_campaign.vpk | 475,714,484 | `a538c24bea58a19db4865fc6240dca9fabdb4e61f031f5de06639e3c75d483c6` | 150 | all_ok=true、issues=[]（全条目 CRC + BSP/NAV SHA 与磁盘一致） |
| highrise_campaign.vpk | 475,722,363 | `8af305aa0ca4695b0205fb7d1e2b82bbb43633b8a112821c3bd18cd3abb7a8c8` | 150 | all_ok=true、issues=[] |

- 打包命令：`build_type_campaign.ps1 -Type highrise -Name <city|highrise> -Center '22.8170,108.3665' -Radius 120 -OutDir <out_r678\<type>> -ReuseArtifacts -Package -Force`，两套 exit 0（`logs/package_{city,highrise}_r678.log`）；打包产物 `out_r678/<type>/<type>_campaign.vpk` 已过 `audit_vpk_r678.mjs` 全条目审计（`logs/vpk_audit_r678.json`）。
- `final_packages` 更新（`logs/final_packages_update_r678.json`）：旧 R675 包（city 454,681,182 B `0db7b018…`、highrise 454,688,105 B `d92efd4e…`）、`SHA256SUMS_r675.txt`、`README_r675.md` 备份至 `_r678_work/original/`；新包覆盖两行并更新 `SHA256SUMS.txt`；`README.md` 标题更新为“2026-12-29 R678 后”，说明段追加 R678 简介，两行表格改为 R678 字节/SHA/说明；全量复核 **9 个包 mismatch=[]、all_ok=true**。
- 清理：navgen 在游戏 `left4dead2/maps/` 留下的 6 组 `*_nav.txt`/`*.nav01` 共 12 个 loose 文件已移入 `_r678_work/game_loose_archive/navgen_debris/`，游戏 maps 目录无 `city_c*`/`highrise_c*` 残留 loose 文件；探针临时文件均在 `game_loose_archive/`。

---

## 7. 只读学习线

- 交付路径（仓库内）：`reports/r678_study_checkpoint_changelevel_promotion.md`（53,225 B，sha256 `85e85937f6e1c90d3e0ac9f69a55a136e550bd5be2604cff19926513bb4997da`）、`reports/r678_study_checkpoint_changelevel_promotion_sources.json`（22,449 B，sha256 `3e707a28e52c1ac44171f13c6f439544ceb265274d0c73e415facc89e3425b51`）；原始文件保留在 `D:\L4D2_Work\_r678_study\`（含 `audit_checkpoint_vmf.mjs`、`audit_six_maps_r678.json` 等证据）。
- 学习线核心结论（每条带信心）：① 官方转场闭环成立（9.5/10）：`info_changelevel` brush ↔ 两图同名 `info_landmark` ↔ 两屋 `func_nav_attribute_region`(起点 2176、终点 2048) ↔ 两扇 checkpoint 门，全员（含 3 BOT）在刷体内、至少 1 人在 `SPAWN_CHECKPOINT` 区、门全关后经 `OnBeginTransition(true)` → 8 s → `DirectorChangelevel`；② 官方 VMF 实证（9.3/10）：deadline01 入口 `checkpoint_entrance`/出口 `checkpoint_exit`，deadline02 起点单区 2176，tutorial05 同构；③ 起点屋 2176 收益（8.5/10）：`GetInitialCheckpoint()` 生效、物资先删后建、BOT 重生点正确，副作用是 mission 统计不继承（官方口径）；④ 出口门改名仅 3 处源码引用、无逻辑按名引用（9.0/10）；⑤ `checkpoint_door_-02.mdl` 无 unlock 序列，出口门无解锁动画（8.0/10）；⑥ 学习线自身静态审计 110/110 PASS（9.5/10）；⑦ 硬规则：c3 也必须传 `--checkpoint-changelevel`（9.0/10）。
- 学习线风险清单与本轮对照：
  - R1 重叠 attr 区覆盖（6.5/10）→ navgen 后 `spawn_attr_hist` 实测 `0x2880`/`0x2800` 并存，已在 navgen 阶段排除；运行时是否一致以四条边实机通过为间接证（仍无运行期属性 dump，保守记 8.5/10）。
  - R2 其余三条未测边（6.0/10）→ 本轮四条边全部实机 PASS，关闭。
  - R3 真实 `+USE` 关门 / 真人操作链（6.0/10）→ 仍未测，探针用脚本 `Close`；维持低信心标记。
  - R4 物资迁移平衡（6.5/10）→ console 见 11 spawn+3 weapon 还原，未做专项 count/pills 核对；部分缓解，仍 <7。
  - R5 c3 终局不回归（6.5/10）→ 本轮 city/highrise c3 终局探针均 PASS，关闭。
  - R6 运行期属性写入时序（6.5/10）→ navgen 已把 0x2880/0x2800 静态写入 NAV，且四边实机通过；未做运行期 dump，已显著缓解。
  - R7 `-02` 门无解锁序列（8.0/10 认知；切 `-01` 影响 6.0/10）→ 保持 `-02` 不切换，报告明示差异。
  - R8 mission 统计不继承（8.5/10 源码）→ 官方口径，报告明示。
  - R9 未来回退回 z0+24 / 忘传 c3 参数（回归概率低）→ 静态审计已固化跨图 landmark 配对与属性/门名检查，下一轮可复用。

---

## 8. 官方口径差异与低信心项（<7 醒目标注）

| 项 | 说明 | 信心 |
|---|---|---|
| 真实 BOT 跟随入屋 / 出屋 + 真人 `+USE` 关门 | 探针瞬移 4 人并脚本 `Close` 门；真实玩法需玩家亲手关门（源码：有人类存活时 BOT 不主动开关 checkpoint 门），未做真人手测 | **6.0/10（<7）** |
| c3 `env_outtro_stats` 统计滚动与退出大厅 | 两条 c3 探针进入结算链（`RollStatsCrawl 12.5s` 已接），但未等待统计滚动/跳过/回大厅 | **5.5/10（<7）** |
| 跨图物资专项核对 | 仅依据 console 保存/还原条数；未逐件核对药丸、`weapon_ammo_spawn` 剩余 count、升级包 | **6.5/10（<7）** |
| c3 终局真实 `+USE` 起点 | 探针 `start_via_real_use=false`、走官方 `ForceFinaleStart` 兜底（与 R677 相同） | **4.5/10（<7）** |
| 运行期属性 dump | 未在实机内 dump `nav_show_attributes`；以 navgen 静态落盘 + 实机四边通过为证据 | **8.0/10** |
| 出口门无解锁动画 | `checkpoint_door_-02.mdl` 无 unlock 序列，初始不锁定直接可开；`checkpoint_exit` 命名对可见性/逻辑无副作用 | 8.0/10（认知） |
| 转场后 mission 统计不继承 | `PLAYER_START` 使击杀/奖励/tank tickets 等不跨章累计，与官方一致，不作失败判据 | 8.5/10（源码） |
| 到达 `host_area=-1` | 注入 VScript 在新图 `NavMesh.GetNavArea` 返回 -1（出发图正常），host_pos 在起点 landmark 处；不作 PASS 阈值 | 8.5/10（现象已见，原因未深挖） |

---

## 9. 数据来源与验证索引

| 数字/结论 | 验证来源 |
|---|---|
| 代码改动行数、文件 | `git diff --numstat`（2 文件 +40/−11） |
| 六图 VMF/BSP/NAV 字节、SHA256、区域数、主连通率、flags、直方图、checks | `_r678_work/logs/static_audit_r678.json`；汇总 `reports/r678_checkpoint_changelevel_promotion_stats.json` |
| 6/6 烘焙、f7/sample16、console 无错、耗时 | `_r678_work/logs/bake_all_r678.json`、`logs/bake_r678_stdout.log`、`logs/console_bake_*_r678.log` |
| 六图编译 exit 0、三关 3/3 | `_r678_work/logs/build_formal_city_r678.log`、`build_formal_highrise_r678.log`（末行 `##PROG\|100\|三关战役完成（3/3）`），命令退出码 0 |
| NAV 重建完成时间与 `ALL_DONE all_ok=True` | `_r678_work/logs/navgen_r678_driver.log` 末行；`_r678_work/navgen/<map>/navgen_run_<map>.log` |
| 四条边转场 ok/耗时/到达状态/console 计数 | `_r678_work/logs/checkpoint_probe_result_{city_c1_to_c2,city_c2_to_c3,highrise_c1_to_c2,highrise_c2_to_c3}.json`、`checkpoint_probe_console_*.log` |
| 两条 c3 终局 ok/escaped/board_areas/console | `_r678_work/logs/finale_probe_result_{city_c3,highrise_c3}.json`、`finale_probe_console_{city_c3,highrise_c3}.log` |
| VPK 条目/CRC/SHA | `_r678_work/logs/vpk_audit_r678.json`、`logs/vpk_audit_r678.log` |
| final_packages 9 包复核与旧包备份 | `_r678_work/logs/final_packages_update_r678.json`、`final_packages/SHA256SUMS.txt`、`final_packages/README.md`、`_r678_work/original/` |
| 学习线报告与来源 | `reports/r678_study_checkpoint_changelevel_promotion.md`、`..._sources.json`、`_r678_study/audit_six_maps_r678.json` |
| 历史基线 R677 c3 终局 | `reports/r677_c3_official_finale_chain.md`、`reports/r677_c3_official_finale_chain_stats.json`、`_r677_work/logs/static_audit_r677.json` |

---

## 10. 产物与提交清单

- 代码：`tool/coord2map.mjs`（+28/−11）、`tool/build_type_campaign.ps1`（+12/−0）。
- 报告与统计：`reports/r678_checkpoint_changelevel_promotion.md`、`reports/r678_checkpoint_changelevel_promotion_stats.json`。
- 学习线：`reports/r678_study_checkpoint_changelevel_promotion.md`、`reports/r678_study_checkpoint_changelevel_promotion_sources.json`。
- 正式包：`D:\L4D2_Work\final_packages\{city,highrise}_campaign.vpk`（R678）、`SHA256SUMS.txt`、`README.md`；旧包备份在 `_r678_work/original/`。
- 工作目录：`_r678_work/out_r678/`（六图 VMF/BSP/NAV/VPK）、`_r678_work/logs/`（全部审计/探针/console/统计日志）、`_r678_work/scripts/`（审计/探针/统计脚本，全中文注释）、`_r678_work/game_loose_archive/`（navgen 与探针 loose 文件归档）。
- 未提交的既有未跟踪 `reports/navgen_*.json`、`reports/r148_campaign_*.json` 不纳入本次精确 `git add`；本轮提交只包含上述代码、报告、统计、学习线文件，本地提交不 push。

---

## 11. 综合信心指数

**本轮综合信心指数：8.5/10**（六图静态审计 122/122、四条转场实机、两条 c3 终局探针、VPK/最终包复核均有可复核 JSON/console 证据；扣分项为四条边依赖瞬移/脚本关门、c3 真实 `+USE` 仍走官方兜底、结算统计滚动与跨图物资专项未实机验证，`<7` 的低信心项已在 §8 单独标注）。