# R682：九套 27 图同款检查点缺陷横向审计、12 图实体级修补与四套 VPK 重打包

> 轮次：R682（自动巡航）　日期：2026-12-29　环境：本机 Windows（LAPTOP-U7V51QTV）
> 证据根目录：`D:\L4D2_Work\_r682_work\`、`D:\L4D2_Work\_r682_study\`（学习线产出）。文中所有数字均可在对应 JSON/日志中复核。
> 主代理裁定：质量优先；对已确认缺陷采用 ENTITIES-only + 目标 NAV area 定点修补（不重编译世界几何），全部四套重打包替换 `final_packages`，并如实区分“已通过”“静态通过”“探针测试方式受限未验证”。

---

## 0. 结论速览

1. **横向只读审计 9 套 27 图**（`final_packages` 提取 BSP/NAV，补丁前 `logs/audit_before_r682.json`）：**12 图存在确认缺陷**，合计：
   - 活动 checkpoint 门缺 `returndelay=-1`：**23 扇 / 12 图**；
   - `func_nav_attribute_region` 擦门外 NAV area：**5 图 / 7 个 area 被打 0x2800**（city_c2、highrise_c2 各 area 14101；wheat_c1 6798、c2 6140+3292、c3 5912+2594）；
   - `info_survivor_rescue` 嵌地板（`dz=-20.03`）：**31 点 / 11 图**。
   - 其余 15 图无上述缺陷：`metro` 已在 R681 修复；`cruise`/`skyisle` 的 `checkpoint_exit` 门在 `logic_auto OnMapSpawn` 被 Kill 属非活动实体；`bridge`/`maze` 无检查点门/属性区/救援点。
2. **12 图实体级修补**（`logs/patch_all_r682.json all_ok=true`）：门 23 扇补 `returndelay=-1`；救援点 31 个 z+28（地板顶面以上 7.97u）；16 个 `func_nav_attribute_region` 的 `spawnflags` 置 0（city/highrise_c2 终点屋各 2，wheat 三图各 4）；清理 7 个 NAV area 的 `0x2800`（city_c2/highrise_c2 各 14101，wheat 5 个）并重对齐 NAV 头 `bsp_size`。12 图 BSP 的 `changed_lumps` 均只有 `["BSP_LUMPS.ENTITIES"]`，几何/光照等其余 lump 逐字节不变。
3. **补丁后 27/27 缺陷清零**（`logs/audit_after_r682.json`）：`maps=27, maps_with_defects=0, door_missing_returndelay_maps=0, attr_grazing_maps=0, rescue_embedded_maps=0`。city_c2/highrise_c2 checkpoint 区数 72→71（area 14101 已不属 checkpoint/nomobs）；wheat 三图 NAV checkpoint 区 1/2/2→0/0/0；city_c3/highrise_c3 保留 `attr_finale_room` 外扩信息项（各有 6 个边缘 area，按 R679 设计属于终局刷怪区，`defects=[]`）。
4. **四套 VPK 重打包并更新 `final_packages`**（`repack_all_r682.json`、`final_packages_update_r682.json` 均 `all_ok=true`，9 包 SHA 复核 `mismatch=[]`）：
   - city 475,711,324→**475,711,381 B**，SHA256 `cd823fef01af5951c555174fe8ee27fba6b470ae390ba90666946f199437b535`；
   - highrise 475,719,228→**475,719,285 B**，SHA256 `82e9a9d381eaef4631863d0b33d29f21354a1fed6e570b650f93ffc6a8b54281`；
   - island 232,114,861→**232,114,900 B**，SHA256 `ff3dee9b474519447653634b460ecc0d34c4cfef5a1bed5a0c77b41a0522be79`；
   - wheat 202,855,723→**202,855,746 B**，SHA256 `5ed732e4ae5ff4754fe4952314b24dbcbf20e1b5e007146248192f60fe2696e2`。
   - 旧包/SHA256SUMS/README 备份在 `_r682_work/original/`。
5. **实机回归探针（city_c2→city_c3 官方转场）**：地图加载、仅主机在内 4s 负测、全员在内约 8s 自动转场、到达 4 人/3 BOT/HP 73/66,61,56/weapon_rifle、无 intermission/脚本错误、console 无 negative flow/NAV ERRORS、引擎真实 `m_flAutoReturnDelay=-1` 均通过；**12 项 checks 中 11 项 true，唯一 `door_hold_open=false`**：探针用远程 `EntFire Open/Use` 与 console `+use` 均未让门离开 `state=0`（共 5 轮尝试），判定为**探针输入路径未驱动真实玩家 +USE，不能据此判地图缺陷，也不能宣称该子项 PASS**（详见 §5）。legacy 的 wheat/island 未做真实加载/走图，仅静态审计（见 §7）。
6. **本轮未改 `repo/tool/coord2map.mjs`**：R681 已在生成器中修复门 returndelay、属性区四边内缩 `th`、旧链 `nav_flow_target`、救援点 `z0+28`；本轮只对 R681 之前生成的既有包做等价实体修补并重打包。学习线只读产出见 §6。

---

## 1. 审计范围与方法

- 审计对象：`D:\L4D2_Work\final_packages` 全部 9 套 VPK（city/highrise/island/wheat/metro/cruise/skyisle/bridge/maze）各 3 图，共 27 张。从 VPK 提取 BSP/NAV 到 `_r682_work/extracted/<type>/`；核对源 out 目录 BSP/NAV 与提取件逐字节一致（city/highrise 对应 `_r679_work/out_r679`，island/wheat 对应 `_r666_work/out_r666`；metro 对应 R681 成品；其余类型来自各自最终包）。
- 审计脚本：`_r682_work/audit_all_r682.py [extract_dir] [out_json]`，检查四类与 R681 实机缺陷同款的项目：
  1. 活动 `prop_door_rotating_checkpoint` 是否缺 `returndelay=-1`（识别被 `logic_auto OnMapSpawn Kill` 的历史非活动门，单列 `door_missing_returndelay_all` 不判缺陷）；
  2. `func_nav_attribute_region` 与 NAV area 的 3D 重叠覆盖比例（`frac<0.35` 或交叠短边<4u 且 `frac<0.90` 判擦边），并核 area 实际 spawn_attr 是否被误打 0x2800；
  3. 换图/终局链类型（`info_changelevel`、`trigger_finale`、`game_end`、`finale_end_trigger`、`nav_flow_target`）；
  4. `info_survivor_rescue` origin z 相对最近 NAV floor 是否嵌地；附带统计 NAV SPAWN_CHECKPOINT zone。
- 补丁前/后审计 JSON：`_r682_work/logs/audit_before_r682.json`、`audit_after_r682.json`（后者从更新后的 `final_packages` 重新提取到 `extracted_after/` 再审计）。

---

## 2. 补丁前缺陷清单（`audit_before_r682.json`）

汇总：`maps=27, maps_with_defects=12, door_missing_returndelay_maps=12, attr_grazing_maps=5, rescue_embedded_maps=11, old_chain_rescue_no_flow_target_maps=0`。

| 类型 | 地图 | 缺 returndelay 门 | 擦边 area（0x2800） | 嵌地救援点 | 补丁前 checkpoint 区/面积 |
|---|---|---:|---|---:|---|
| city | city_c1 | 2 | — | 3 | 43 / [34,6,2,1] |
| city | city_c2 | 2 | 14101（25×9.91u，frac 0.198） | 3 | 72 / [58,13,1] |
| city | city_c3 | 2 | —（finale_room 外扩 3.6u 属 R679 设计，不计缺陷） | 2 | 3 / [3] |
| highrise | highrise_c1 | 2 | — | 3 | 43 / [34,6,2,1] |
| highrise | highrise_c2 | 2 | 14101（同 city_c2） | 3 | 72 / [58,13,1] |
| highrise | highrise_c3 | 2 | —（同 city_c3） | 2 | 3 / [3] |
| island | island_c1 | 2 | — | 3 | 0 / [] |
| island | island_c2 | 2 | — | 3 | 0 / [] |
| island | island_c3 | 1 | — | 0 | 1 / [1] |
| wheat | wheat_c1 | 2 | 6798（2.72u，frac 0.109） | 3 | 1 / [1] |
| wheat | wheat_c2 | 2 | 6140（6.39u，0.256）、3292（11.9u） | 3 | 2 / [1,1] |
| wheat | wheat_c3 | 2 | 5912（9.1u）、2594（2.16u，0.086） | 3 | 2 / [1,1] |
| 合计 | 12 图 | **23** | **7 个 area（5 图）** | **31** | — |

补充说明：
- `metro` 三图 R681 已修复，审计 0 缺陷（c1/c2/c3 均无缺 returndelay 活动门、无擦边、无嵌地救援点）。
- `cruise`/`skyisle` 六图各 1 扇 `checkpoint_exit` 在 `logic_auto OnMapSpawn` 被 `Kill`，为历史非活动实体，`door_missing_returndelay_all=1` 但 `active_doors=0`，不构成实际缺陷。
- `bridge`/`maze` 六图无检查点门、属性区、救援点；`info_changelevel` 类型分布：city/highrise/metro 为官方 `checkpoint_changelevel_*` brush；island/wheat 为旧链 `checkpoint_landmark` 占位 + `finale_end_trigger→changelevel/endgame`；cruise/skyisle 为旧式 brush；`metro_c3` 有 `nav_flow_target=1`。
- `island_c1/c2` 属性区盒顶 z 低于 NAV floor 0.03125u 导致零重叠/NAV cp=0（旧链属性惰性、无擦边），本轮未处理，作信息记录（见 §7）。

---

## 3. 修补方案、静态回归与按图补丁量

### 3.1 修补原则

- 门：向 VMF 的 `prop_door_rotating_checkpoint` 插入 `returndelay=-1`，BSP ENTITIES 同步加 `"returndelay" "-1"`。
- 救援点：`info_survivor_rescue` origin z +28（嵌地 `dz=-20.03` → 地板顶面上方 7.97u），VMF/BSP 同步。
- 属性区擦边：**不删实体，改为 `spawnflags` 置 0**（源码 `terrornav.cpp:6126 area->SetSpawnAttributes(area->GetSpawnAttributes() | m_spawnflags)`，OR 0 不改写 area 属性，同时保留刷体模型；删除 brush 实体会触发 srctools 重排 TEXDATA/NODES/TEXINFO/FACES/LEAFS/MODELS/ORIGINALFACES/PHYSCOLLIDE 等几何 lump，风险高）。
- NAV：清除目标擦边 area 的 `0x2800`，并用 `r512_nav_patch_bspsize.mjs` 对齐 NAV 头 `bsp_size`。
- srctools 注意点：访问 `bsp.bmodels.get(e)` 会让 BSP 对象后续 `save()` 重序列化非 ENTITIES lump；脚本用独立只读 BSP 识别终点屋属性区 hammerid（city/highrise_c2 为 `28967`/`28975`），再以全新 BSP 对象按 hammerid 修改，保证 12 图 `changed_lumps` 只有 `BSP_LUMPS.ENTITIES`。

### 3.2 按图补丁量（`patch_all_r682.json`）

| 地图 | 门补 returndelay | 救援点 z+28 | 属性区 spawnflags 置 0 | NAV 清 0x2800 area | checkpoint 区数 before→after |
|---|---:|---:|---:|---|---|
| city_c1 | 2 | 3 | 0 | — | 4 zones 不变 |
| city_c2 | 2 | 3 | 2（终点屋两枚） | 14101 | 72→71 areas；zones [58,13,1]→[58,12,1] |
| city_c3 | 2 | 2 | 0 | — | 3 zones 不变 |
| highrise_c1 | 2 | 3 | 0 | — | 4 zones 不变 |
| highrise_c2 | 2 | 3 | 2（终点屋两枚） | 14101 | 72→71 areas；zones [58,13,1]→[58,12,1] |
| highrise_c3 | 2 | 2 | 0 | — | 3 zones 不变 |
| island_c1 | 2 | 3 | 0 | — | 0→0 |
| island_c2 | 2 | 3 | 0 | — | 0→0 |
| island_c3 | 1 | 0 | 0 | — | 1 不变 |
| wheat_c1 | 2 | 3 | 4 | 6798 | zones [1]→[] |
| wheat_c2 | 2 | 3 | 4 | 6140,3292 | zones [1,1]→[] |
| wheat_c3 | 2 | 3 | 4 | 5912,2594 | zones [1,1]→[] |
| **合计** | **23** | **31** | **16** | **7** | — |

### 3.3 补丁后审计（`audit_after_r682.json`）

- 汇总：`maps=27, maps_with_defects=0, door_missing_returndelay_maps=0, attr_grazing_maps=0, rescue_embedded_maps=0, old_chain_rescue_no_flow_target_maps=0`。
- 全部 12 修补图 `ok=true`；所有图 BSP `changed_lumps=["BSP_LUMPS.ENTITIES"]`；NAV `unintended_changes=[]`、`bsp_size_match=true`。
- city_c3/highrise_c3 仅保留 `attr_finale_zone_edge` 信息项（各 6 个外扩边缘 area，R679 官方终局刷怪区，`defects=[]`，未改动）。

---

## 4. 四套 VPK 重打包与 final_packages 更新

- 重打包脚本 `_r682_work/repack_all_r682.mjs` → `logs/repack_all_r682.json` **all_ok=true**：逐条 CRC、条目集合、6 个替换件（3 BSP+3 NAV）逐字节、其余条目 CRC/长度不变、`addoninfo.txt` 均通过。输出位于 `_r682_work/out_r682/<type>/<type>_campaign.vpk`。

| 包 | 旧字节 | 新字节 | 新 SHA256 | 条目数 |
|---|---:|---:|---|---:|
| city_campaign.vpk | 475,711,324 | **475,711,381** | `cd823fef01af5951c555174fe8ee27fba6b470ae390ba90666946f199437b535` | 150 |
| highrise_campaign.vpk | 475,719,228 | **475,719,285** | `82e9a9d381eaef4631863d0b33d29f21354a1fed6e570b650f93ffc6a8b54281` | 150 |
| island_campaign.vpk | 232,114,861 | **232,114,900** | `ff3dee9b474519447653634b460ecc0d34c4cfef5a1bed5a0c77b41a0522be79` | 65 |
| wheat_campaign.vpk | 202,855,723 | **202,855,746** | `5ed732e4ae5ff4754fe4952314b24dbcbf20e1b5e007146248192f60fe2696e2` | 74 |

- `update_final_packages_r682.py` → `logs/final_packages_update_r682.json` **all_ok=true, sums_entries=9, mismatch=[]**：旧四包/SHA256SUMS/README 备份至 `_r682_work/original/`；`final_packages` 四包替换、`SHA256SUMS.txt` 与 `README.md` 更新（标题“2026-12-29 R682 后”，四行标 R682，R682 摘要）。
- 补丁后重新从 `final_packages` 提取到 `extracted_after/`（`extract_packages_after_r682.mjs` → `logs/extract_packages_after_r682.json`, `all_ok=true`, `packages=9`），再做 §3.3 审计。
- VMF 同步补丁（门键、救援 origin z+28、属性区 spawnflags=0）保存在 `out_r682/<type>/*.vmf`，本轮未重编译 VMF。
- **学习线复核发现并已修复的 VMF 文本缺陷**：`patch_all_r682.py` 第 120 行正则替换多保留了 `\2`，导致 VMF 中出现 `"spawnflags" "0""`（多余尾部引号），受影响 16 个实体（city_c2 2、highrise_c2 2、wheat_c1/c2/c3 各 4）。主代理已修脚本正则为 `r'\1"0"'`，并修 5 个 VMF 文本（`vmf_spawnflags_fix_r682.json`：`fixed_total=16, bad_remaining=[]`）；BSP ENTITIES 是 srctools 直接写入 `e["spawnflags"]="0"`，最终 VMF/VPK 不再含该语法损坏，**BSP/NAV/VPK/final_packages 未因此改动**。

---

## 5. 实机回归探针（city_c2→city_c3 官方转场）

- 探针：`_r682_work/r682_checkpoint_probe.py` + `r682_checkpoint_probe.nut.tmpl`（基于 R680/R681 官方检查点转场探针改写，**已删除 R680 强写 `m_flAutoReturnDelay=-1` 的掩盖代码**，改为读取引擎真实 NetProp）。启动参数仅使用 `+map city_c2 coop` 与临时 `logic_script` 注入，走 `out_r682/city` 的补丁 BSP/NAV；`finally` 已归档游戏目录临时 loose 文件并结束游戏进程。
- 实机结果（`logs/checkpoint_probe_result_r682_city_c2_to_c3_r5.json` 及 r1/r2/r3/r4 同项结果）：
  - `READY nav=8752 players=4 bots=3`；`R682_DOOR idx=0 kind=other ... returndelay=-1`、`idx=1 kind=end x=3737.03 y=3698.09 z=552.67 returndelay=-1`；`DOOR_RETURNDELAY kind=end value=-1`；
  - Phase1 仅主机在终点屋内 4.0s：未提前转场（`no_premature=true`）；
  - Phase2 全员在内约 8s：官方自动转场到 `city_c3`，`ARRIVE map=city_c3 survivors=4 bots=3 host_hp=73 host_weapon=weapon_rifle bot_hp=66,61,56 host_pos=-1086.9,-1508.75,483.033`；无 `Going to intermission`、无脚本错误；console `negative_flow_lines=[]`、`nav_errors_lines=[]`；
  - checks：`host_hp_73=true, bot_hp_66_61_56=true, weapon_rifle=true, survivors_4=true, bots_3=true, no_premature=true, no_intermission=true, no_script_errors=true, door_returndelay_neg1=true, no_negative_flow=true, no_nav_errors=true`，**`door_hold_open=false`**。
- `door_hold_open` 子项排查记录：探针对同一场景共跑 5 轮。r1 远程 `EntFire Open`（null activator）、r2 远程 `Use`（host activator，host 在出生点）、r3 将 host 瞬移至门内侧 45u 并面向门后 `Open`、r4 console `+use`/`-use`、r5 host 在门内侧 45u 发 `Use` 输入，均读到 `door=state=0,locked=0`（未打开）。R681 真实键鼠走图日志 `_r681_work/logs/walk_console_r681.log` 第 957–968 行显示 `DOORS ent=1/0 → ent=2/0` 并保持（门状态 1=OPENING→2=OPEN，随后 host 走远仍为 2），证明真实走图路径的门可正常打开并保持；**R682 探针的自动输入路径（远程 Use/Open、console +use）未能驱动真实 +USE**，故该子项属测试方式限制，不据此判地图缺陷，也不宣称 PASS。引擎真实 NetProp `m_flAutoReturnDelay=-1` 已独立验证补丁生效。
- 补丁后全 27 图静态审计已清零，但 **legacy wheat/island 未做真实加载/走图**（本轮只完成 city_c2→city_c3 一条官方转场实机回归），见 §7 边界。

---

## 6. 学习线（R682-C，只读）

- 只读学习子代理产出：`_r682_study/r682_study_report.md`（约 47 KB，271 行）、`audit_chain_r682.py`、`chain_entities_r682.json`、`chain_entities_r682_summary.txt`、`verify_bsp_entities_r682.py`、`verify_bsp_entities_r682_output.txt`。全程未启动游戏/未编译/未改 `final_packages`、repo 工具与门禁锁；来源分级：【源码实测】【日志实测】【VMF/BSP 实测】【推断】。
- 核心结论（供 R683 复用）：
  1. **探针 `Use` 失败的源码根因**：`CBasePropDoor::Use()`（`props.cpp:5434-5442`）开头对 `player->IsNetClient()` 直接 return；真人（含主机/客户端）`CBasePlayer::IsNetClient()` 恒为 true（`player.h:370`），只有 bot 的 `NextBotPlayer::IsNetClient()` 为 false（`nextbotplayer.h:148`）。所以 `EntFire(门,"Use",…)` 对真人 activator 必败，不是探针 bug。
  2. **真人 +USE 的真实链路**：客户端 `C_TerrorPlayer::UseDoor → ClientCmd("choose_opendoor")`（`clientterrorplayer.cpp:6382-6416`）→ 服务端 `ClientCommand → FindUseEntity → door->AcceptInput("PlayerOpen")`（`terrorplayer.cpp:11852-11875`）→ `TryOpenClose`。VScript 要模拟玩家应发 `PlayerOpen`/`PlayerClose`；`Open` 受 `m_bLocked` 与 `IsWaitingForTeamReady()` 守卫（以上 PlayerOpen 实机效果待 R683 验证，标【推断】）。
  3. **returndelay/回弹**：`props.cpp:4844` keyfield→`m_flAutoReturnDelay`；`WillAutoReturn() { return m_flAutoReturnDelay != -1; }`；`DoorOpenMoveDone` 若 `WillAutoReturn` 则排 `delay+0.1s` 的 `DoorAutoCloseThink`。缺键在源码中未见构造函数初始化，推断默认 0 → 约 0.1s 回弹（与修复前现象一致）。
  4. **锁定是正常流程**：`changelevel.cpp:656-660` / `checkpoint.cpp:647-658` 的 `LockAllDoors()` 在 `StartChangeLevel` 后对 checkpoint 门发 `Close`+`Lock`；探针 phase2 后 `locked=0→1` 是转场预期行为，不是缺陷。
  5. **`spawnflags=0` 只是 OR 0**：`terrornav.cpp:6126` `area->SetSpawnAttributes(area->GetSpawnAttributes() | m_spawnflags)`，0 不改写也不清除已有位；`PostLoad` 在载入 .nav 后还会用 region 的 spawnflags 再 OR 一遍（`terrornavfile.cpp:394-417`）。当前 city_c2/highrise_c2 终点屋 2 枚 region 已置 0（BSP 实读 0/0）、wheat 全部 4 枚置 0（0/0/0/0）；若 R683 升级官方链，需先恢复这些 region 的 CHECKPOINT/NO_MOBS 位并重烙 .nav。
  6. **island/wheat 旧链实际无跨图转场**：它们的 `info_changelevel` 是空 map/空 landmark 的点实体，`InfoChangelevel::Spawn()` 见到空 map 即 `UTIL_Remove`（`changelevel.cpp:170-177`），`Checkpoint::m_outwardFacing=false`，永远不进 `StartChangeLevel`；目前靠 `finale_end_trigger→game_end`（wheat_c3/island_c3）结束。升级官方链需要 brush `info_changelevel`、唯一且不嵌 solid 的 `info_landmark`、`SPAWN_CHECKPOINT` zone、checkpoint 门，并重烙 .nav；因新增 brush 会重排几何 lump，升级前须备份 BSP 并做 lump 对比。
  7. **学习线复核附带修复**：学习线发现 `patch_all_r682.py` 正则产生 16 处 VMF 多余引号，主代理已修复并复核：12 图 BSP ENTITIES 损坏 `0/0`（`verify_bsp_entities_r682_output.txt`），`final_packages` 四包 SHA256 与升级记录全等（city 475,711,381 / highrise 475,719,285 / island 232,114,900 / wheat 202,855,746，`match=True`），VMF 复扫 `bad_remaining=[]`。

---

## 7. 边界、未实机验证与低信心（<7 分项加粗）

| 项目 | 状态/信心 | 说明 |
|---|---|---|
| 27/27 补丁后静态审计（门/属性区/救援点/NAV 位） | 9.0/10 | `audit_after_r682.json` 缺陷 0；BSP 仅 ENTITIES 变、NAV 仅目标位变、头对齐 |
| 四套 VPK 重打包与 final_packages 更新 | 9.2/10 | CRC/条目/未替换项/9 包 SHA 复核全过；旧包备份完整 |
| city_c2→city_c3 官方转场实机（转场/状态继承/无负 flow） | 9.0/10 | 5 轮探针一致到达 city_c3，console 无负 flow/NAV ERRORS；非真实键鼠走图（瞬移探针） |
| `door_hold_open` 开门保持子项 | **<7（未验证，约 6.0）** | **探针远程 Open/Use 与 console +use 均未驱动真实 +USE，`door=state=0`；仅引擎 NetProp=-1 与 R681 真实 E 开门证据，不能宣称本子项 PASS** |
| wheat/island 补丁包实机加载/走图 | **<7（未验证，约 6.5）** | **本轮未跑 legacy 实机加载或走图；仅静态审计与 VPK 审计通过，旧链换关/终局未复验** |
| island_c1/c2 属性区盒顶 z 低于 NAV floor 0.03125u | 信息项 | 旧链属性惰性、零重叠、无擦边误标；未改，若未来升级官方链需先修属性区高度（生成器 R681 已内缩但未改顶高） |
| wheat/island c3 仍为旧终局/换关链 | 信息项 | 非本轮范围；R683 仅评估 metro_c3 官方 finale，legacy 升级另列 |
| VMF 文本 spawnflags 多引号（学习线发现） | 已修复，9.0/10 | 5 个 VMF 共 16 处已修，脚本正则已修；仅影响 VMF 文本解析/未来重编译，BSP/NAV/VPK/final_packages 未受影响 |
| `city_c3/highrise_c3` `attr_finale_room` 6 个边缘 area | 信息项 | R679 终局刷怪区外扩，审计 `defects=[]`，未改 |
| 总体信心 | 8.7/10 | 静态与打包/closing 证据强；实机覆盖仅 1 条官方转场且 door_hold 子项未验证 |

---

## 8. 交付物与证据路径

- 审计：`_r682_work/audit_all_r682.py`、`logs/audit_before_r682.json`、`logs/audit_after_r682.json`、`extracted/`、`extracted_after/`、`logs/extract_packages_after_r682.json`。
- 补丁：`_r682_work/patch_all_r682.py`、`logs/patch_all_r682.json`、`logs/vmf_spawnflags_fix_r682.json`、`out_r682/{city,highrise,island,wheat}/`（6 图文件+VPK）。
- 重打包/更新：`_r682_work/repack_all_r682.mjs`、`logs/repack_all_r682.json`、`update_final_packages_r682.py`、`logs/final_packages_update_r682.json`、`final_packages/README.md`、`final_packages/SHA256SUMS.txt`、`_r682_work/original/`。
- 实机探针：`_r682_work/r682_checkpoint_probe.py`、`r682_checkpoint_probe.nut.tmpl`、`logs/checkpoint_probe_result_r682_city_c2_to_c3{,_r2,_r3,_r4,_r5}.json`、`logs/checkpoint_probe_console_r682_city_c2_to_c3*.log`。
- 学习线：`_r682_study/r682_study_report.md`、`audit_chain_r682.py`、`chain_entities_r682.json`、`chain_entities_r682_summary.txt`、`verify_bsp_entities_r682.py`、`verify_bsp_entities_r682_output.txt`。
- 仓库报告：`reports/r682_all_maps_checkpoint_audit.md`、`reports/r682_all_maps_checkpoint_audit_stats.json`、`reports/r682_study_...md`。

---

## 9. 信心指数

**8.7/10**。扣分项：`door_hold_open` 自动探针未验证（<7 已加粗）、legacy wheat/island 未做真实加载/走图（<7 已加粗）、探针仍属瞬移/脚本驱动而非真实键鼠走图。