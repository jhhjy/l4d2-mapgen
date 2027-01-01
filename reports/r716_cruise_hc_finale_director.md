# R716：cruise 三图急救站 HC 平衡复核 + c3 199 个 SPAWN_FINALE 区导演副作用实测与修复

日期：2027-01-01（本机 Windows 实机；本地提交，不推送）
状态：DONE；cruise 正式包已更新并完成九包收口。

## 0. 口径与角色

- **用户要求**：按 TICK 手册默认口径持续自动精修；只在本机 Windows 执行；本地提交不推送；所有代码带中文注释；质量优先；不设时间和额度上限；技术问题由主代理直接裁定，不中途请示；每轮至少一条只读学习线；删除走归档/回收站；实拍/探针截图主代理亲自 Read。
- **主代理裁定**：
  1. cruise 三图急救柜 `HealthCount` 统一为 **2**（c1/c2 3→2，c3 保持 2），与 R714 防通胀口径及 metro/bridge/maze 对齐；
  2. 删除 `director_panic` 逻辑中继与 `panic_t1`/`panic_t2` 两个死计时器；
  3. cruise 的 `urban_random.nut` 关闭随机尸潮层（`hordeChance: 0`，`HORDE_BOOST_PCT <- 0`），门锁/灯光层保留；
  4. `gameplay_mech.nut` 的两波 `ForcePanicEvent` 增加 `R656_CruiseAllOutsideFinale()` 安全闸（任一存活玩家 `x >= 600` 即不触发；守点计时与 16s 奖励不变）；
  5. 新构建 BSP 复用 R715 完整 PAKFILE（cubemap 资产逐字节一致 + 回填引擎 DCT），NAV 复用 R715 冷烘成品仅对齐头 `bspSize`；新增三个临时 loose 脚本仅用于等价实机测试，测完归档移走，最终 console 复测只走候选 VPK。
- **子代理建议（R716 只读学习线 `_r716_study\study.md`，已归档 `reports/r716_study_cruise_hc_finale.md`）**：
  - 建议方案 A（主线）：关随机 `horde_boost`、删死计时器、危险压力波改到安全时点；方案 B 为动态挂 `point_nav_attribute_region` FINALE，仅作记录未采纳；
  - 建议 3 次重复对照统计 30% 触发频率；本轮实机为控制额度验证了“旧基线 226s 单次裸开恰命中 `horde_boost=on` 自动 panic”及“新构建关闭后 0 次自动 panic、0 空刷报错”，**未做 30% 频率统计**，留作残余不确定项。

## 1. 核心结论

1. **旧基线实机坐实严重导演副作用**：只要**任一**幸存者位于 `SPAWN_FINALE(0x40)` 区，`director.PanicEvent`（以及 `ForcePanicEvent`）在 `StartPanicEvent` 里被判为 `IsACrecendoEvent()`，进入 battlefield panic 分支；cruise_c3 没有 `SPAWN_BATTLEFIELD` 区且 199 个 FINALE 区存在，battlefield 刷怪集为空，`ChooseMobSpawnAreas` 退化为 `ANYWHERE = Empty spawn area set` 刷屏，pending 卡 50 不生成。
2. **触发源是隐藏的随机脚本**：旧正式包 `urban_random.nut`（SEED_HINT 407，HORDE_BOOST_PCT 30）以 30% 概率在 25/55/85s 发 `EntFire("director","PanicEvent")`；`panic_t1/t2` 因 `spawnflags=1`（Start Disabled）与 `StartDisabled=0` 错配，历史上从未生效（只是“死机关”，若修好启用反而必现上述副作用）。
3. **主代理已完成代码修复 + 冷重编**：
   - c1/c2 急救柜 HC 3→2，c3 保持 2；三图均删 `director_panic`/`panic_t1`/`panic_t2`；`urban_random.nut` HORDE_BOOST_PCT=0；`gameplay_mech.nut` 加安全闸；三关脚本逐字节一致。
   - 新构建 BSP 的 VBSP 原始 `PAKFILE` 只有 20/20/24 个 cubemap/vmt 条目且与基线解压逐字节一致，但缺 DCT；通过复用 R715 基线完整 `PAKFILE`（21/21/25 条，含 `stringtable_dictionary.dct`）补齐，逐 lump 校验非 PAKFILE 字节零变化；NAV 复用 R715 冷烘成品并同步头 `bspSize` 到最终 BSP 字节数。
4. **新构建实机 4 项全部通过**：
   - 开柜探针 3/3 PASS：三图首轮 `attempt=0` 出 **2 个急救包、0 药片**，逐件拾取 2/2；截图已亲读；
   - c3 226s 裸开图观察 PASS：`[R656][CRUISE] script_loaded` 与 `horde_boost=off` 均出现，自动 panic 0 次、`STAGE_INITIAL_DELAY ->` 0 条、`Empty spawn area set` 0 条、脚本错 0、物资 spawner 快照不变；同时如实记录正常环境普通尸潮刷 33 只普通感染（其中 2 只落 FINALE 区 4058/158，非 panic 路径、未触发终局）；
   - c3 官方终局全流程 PASS：真实 `+USE` 触发，4 波、2 Tank（area 84 pos 771,-677,0；area 4003 pos 905,12,208），载具 68s 就绪，BOT 3/3 1s 入环，登机 4/4、FinaleWon、outro 83s/40 ticks 离图，脚本错 0；
   - 候选正式 VPK console 复测 3/3 PASS：load/pre/post 全真、Missing Hiding Spot=0、Corrupt navigation=0、console 报错 0、addons 13/13 恢复、无残留进程；三图已亲读截图。
5. **正式包收口完成**：cruise 重打包 38→38 条，仅替换 6 件 BSP/NAV + `urban_random.nut`(5,629 B) + `gameplay_mech.nut`(10,563 B)，其余 30 条逐字节一致；旧包 48,060,967 B→新包 **48,060,151 B**（SHA256 `5c4a2353cdd249eb5cad2c2682f63886e81591f39826750e874cba7acc699462`）；`final_packages/SHA256SUMS.txt` 九包 9/9 校验通过，README 已同步为“2027-01-01 R716 后”。

## 2. 正式基线静态盘点（R715 正式 VPK / `logs/final_entities_nav_r716.json`）

| 地图 | 实体总数 | 急救柜 | 旧 HC | kit/pills/adr/ammo/molotov/pipe spawner | NAV FINALE/CK/RESCUE |
|---|---:|---|---:|---|---|
| cruise_c1 | 115 | `cruise_health_cabinet_end` | 3 | 3 / 3 / 2 / 9 / 3 / 3 | 0 / 6 / 0 |
| cruise_c2 | 145 | `cruise_health_cabinet_end` | 3 | 3 / 3 / 2 / 9 / 3 / 3 | 0 / 6 / 0 |
| cruise_c3 | 103 | `cruise_health_cabinet_finale` | 2 | 3 / 3 / 2 / 9 / 3 / 3 | 199 / 0 / 1 |

HC 平衡依据（静态可复核）：三图固定 `weapon_first_aid_kit_spawn` 为 3（常驻 2 + 机关奖励模板 1），HC=3 时单图理论 6 包（相对常驻 2 为 +100%），HC=2 时理论 5 包，与 metro/bridge/maze 统一；药丸/肾上腺素/弹药等基线未动。

## 3. 旧基线（R715 正式包）四组实机探针证据

> 探针为 `cruise_c3` 独立 `logic_script`，不修改正式包；日志在 `_r716_work\logs\prefinale_*_r716.*`、`flow_tankpos_result_r716_baser715.json`。

| 实验组 | 设定 | 关键结果 | 判定/用途 |
|---|---|---|---|
| 实验组 inside（`prefinale_probe_r716.json`） | 主机+3 BOT 全钉 FINALE 区 11（1040,0,644）；手动 `director.PanicEvent` 3 次 | `PRE_ALLIN_OK host_area=11 host_fin=1 allin=1`；`spawned=0`、`in_finale=0`、`max_inf=0`、`max_pend=50`；窗口结束 `DONE ok=0 reason=prefinale_window_end` | 证明全员/任一在 FINALE 区时 panic 尸潮完全不生成、pending 卡 50 |
| 对照组 control（`prefinale_control_r716.json`） | 全员出生区 90 非 FINALE；`horde_boost=off`；手动 panic 3 次 | `spawned=50`（FINALE 0/非 FINALE 50）、`max_inf=33`、`max_pend=48`、`DONE ok=1` | 证明同图非 FINALE 区 panic 正常刷 50 只 |
| 混合组 mixed（`prefinale_mixed_r716.json`） | 主机钉 FINALE 区 11、3 BOT 钉出生区 90 非 FINALE；`horde_boost=off`；t=122 经地图中继 `director_panic` 发 3 次 | 触发前普通尸潮约 42 只（非 FINALE，非本次手动 panic）；触发后 console `STAGE_INITIAL_DELAY -> STAGE_MEGA_MOB`，**928 条** `ANYWHERE = Empty spawn area set`，`max_pend=50` 卡住，spawned 恒定 42，`empty_spawn_error_count=928` | 最关键新证据：**只要任一幸存者在 FINALE 区**，即使其余 3 人在外，panic 仍进入空 battlefield 集卡尸潮 |
| 裸开图 226s watch（旧基线 `prefinale_watch_r716.json`） | 全员出生区 90 非 FINALE；无手动触发；恰逢随机 `horde_boost=on` | t≈25s 自动 panic：`STAGE_INITIAL_DELAY -> STAGE_MEGA_MOB`，`spawned=80`（in_finale=0）、`max_inf=33`、`max_pend=45`、`specials=11`；t=230 前无第二次 panic（t2=220 未触发）；`panic_stage_line_count=1`，驱动判 `ok=false` 但真实暴露 30% 随机开火会命中 | 证明随机 `horde_boost=on` 在正式包裸开图可实发 panic；也证明 `panic_t1` 未开火 |
| 旧基线 c3 官方终局（`flow_tankpos_result_r716_baser715.json`） | R715 正式包 baseline BSP | 4 波、2 Tank（t=32 area 38 pos 1078,218,208；t=67 area 158 pos 1485,-629,416），载具 69s 就绪，登机 4/4，FinaleWon，outro 40 ticks，脚本错 0 | 终局 Tank 可在 FINALE 区隐藏下层生成；终局流程本身正常，问题只在 prefinale panic |

源码语义依据（详见学习记录 `reports/r716_study_cruise_hc_finale.md` 与 `r716_study_sources.json`，31 条来源）：`director_scriptedevents.cpp` L1994-1997（`IsACrecendoEvent()` 依据 `SPAWN_FINALE` 判定）、`director.cpp` L8220 与 `director_scriptedevents.cpp` L1908-1951（`ForcePanicEvent` 仍走 `StartPanicEvent`，不能绕过）、`director_itemmanager.cpp` L318-334/L538-565（FINALE 区物品池/生成语义）、`urban_random.nut` 旧正式包脚本与 `panic_t1/t2` VMF 字段。

## 4. 主代理代码改动（均带中文注释）

1. `tool/gen_cruise.mjs`
   - `hc: 2`（原 c1/c2 3、c3 2 → 三关全 2），附平衡口径注释；
   - 删除 `director_panic` logic_relay、`panic_t1`/`panic_t2` logic_timer 三个实体，替换为 R716 裁定说明注释；
   - `urbanRandomNut({ seed: 407, hordeChance: 0 })` 关闭 cruise 随机尸潮层（保留门锁/灯光层）。
2. `tool/lib/mechanisms.mjs`
   - `cruiseMechanismNut()` 新增 `R656_CruiseAllOutsideFinale()`：遍历存活玩家，任一 `GetOrigin().x >= 600.0` 返回 false；
   - 两波 `ForcePanicEvent` 条件分别加 `&& R656_CruiseAllOutsideFinale()`（hold>=1 / hold>=8）；守点计时与 16s 奖励不依赖波次；
   - 该函数仅 cruise 使用，skyisle 未改动。
3. R716 只读学习线：未启动游戏、未编译、未改 repo；仅写 `_r716_study\`，已归档进 `reports/r716_study_cruise_hc_finale.md` 与 `r716_study_sources.json`。

## 5. 新构建 BSP/NAV 与 PAK 补齐审计（`logs/build_cruise_r716.log`、`pak_nav_fix_r716.json`、`audit_build_r716.json`）

- 构建：`build_type_campaign.ps1 -Type cruise -Name cruise -OutDir _r716_work\out_r716\cruise -Compile -Force`，`BUILD_EXIT=0`（约 65s）。
- **卡点与归因**：VBSP 冷编译原始 BSP（10,514,932 / 10,333,700 / 10,271,116 B）的 PAKFILE 解压条目 20/20/24 个 cubemap/vmt 与 R715 基线逐字节一致，但缺少引擎运行期生成的 `stringtable_dictionary.dct`；因此 PAK lump 只有 264,701/264,701/266,387 B（比 R715 少约 1.49MB）。非 PAKFILE lump 与 R715 相比仅 ENTITIES 变化（少 3 死机关 + 柜 HC 键）。
- **主代理处置**：`fix_pak_nav_r716.py` 把 R715 基线完整 PAKFILE（21/21/25 条：20/20/24 cubemap/vmt + DCT）写回新 BSP，逐 lump 校验除 PAKFILE 外全部字节不变；复制 R715 冷烘 NAV（几何零变化）并调用 `r512_nav_patch_bspsize.mjs` 仅同步头 offset12 `bspSize`。

| 地图 | 最终 BSP 字节 | BSP SHA256 前16 | NAV 字节 | NAV SHA256 前16 | PAK 条目 | 基线 PAK 一致 | 实体数 基线→新 | 柜 HC 基线→新 |
|---|---:|---|---:|---|---:|---|---|---|
| cruise_c1 | 12,006,929 | `36d19814a4fc99a1` | 1,497,400 | `098311dee535a0b4` | 21 | 是 | 115→112 | 3→2 |
| cruise_c2 | 11,825,735 | `1cc587863e231ba5` | 1,451,768 | `0e485c0296c09594` | 21 | 是 | 145→142 | 3→2 |
| cruise_c3 | 11,762,109 | `98fcfe5cb372696e` | 1,101,961 | `fc544d43851af032` | 25 | 是 | 103→100 | 2→2 |

静态审计 3/3 PASS（`audit_build_r716.json`）：
- 实体差异**仅**允许项：三图各删 `director_panic`/`panic_t1`/`panic_t2`（三图新 BSP 中三 targetname 计数均为 0）；c1/c2 柜仅 `HealthCount` 3→2，其余键值完全相同；c3 柜未变；无任何其他实体差异；
- 脚本：三关 `urban_random.nut` 完全一致（5,629 B，SHA256 `2bcfaf20…`，`HORDE_BOOST_PCT <- 0`，`SEED_HINT <- 407`）；`gameplay_mech.nut` 完全一致（10,563 B，SHA256 `2d4b7502…`，含 `function R656_CruiseAllOutsideFinale` 且两波守卫引用）；
- NAV：c1/c2 FINALE=0/CK=6/RESCUE=0；c3 FINALE=199/CK=0/RESCUE=1；三图 NAV 头 `bspSize` 均等于最终 BSP 字节数；
- 三图最终 PAKFILE 与 R715 基线逐字节相同（cubemap 未改；DCT 沿用基线，无新增本地化字符串）。

## 6. 新构建实机测试

### 6.1 急救柜开柜探针（`logs/probe_r716.json`、`shots/probe_r716/`）

| 地图 | 耗时 | 首轮打开 attempt | 开柜生成 | 逐件拾取 | 截图字节 | 截图亲读 |
|---|---:|---:|---|---:|---:|---|
| cruise_c1 | 28.7s | 0（`seqn=Open`，`used=1`，`seq=1`，`cg=4`） | kit 2 / pills 0 | 2/2 | 1,862,723 | 红柜双开，内见 2 个急救包 |
| cruise_c2 | 29.6s | 0 | kit 2 / pills 0 | 2/2 | 1,899,632 | 红柜双开，内见 2 个急救包 |
| cruise_c3 | 29.6s | 0 | kit 2 / pills 0 | 2/2 | 1,872,257 | 红柜双开，内见 2 个急救包 |

- 三图均 `ok=true`、console 坏行 0、脚本错 0；addons 测试期暂存 13 项并恢复 13 项，无残留进程；探针临时 `logic_script` 与 NAV 补丁只写入 `_r716_work\out_r716\cruise` 测试副本，未动正式包。
- 测试前已把游戏目录历史残留 loose `urban_random.nut`（SEED_HINT 3004，旧版）归档并临时部署新构建两脚本做等价测试；测后两临时 loose 脚本移入 `_r716_work\game_loose_archive`，最终候选 VPK console 复测只依赖 VPK 内脚本。

### 6.2 c3 226s 裸开图（`logs/prefinale_watch_newbuild_r716.json` / `_console_r716.log`）

- `ok=true reason=watch_newbuild_no_panic_no_empty_spawn_226s`，elapsed 246.5s（含加载）。
- 关键标记：`loaded=true`、`done_seen=true`、`script_errors=[]`、`panic_fires=0`、`panic_stage_line_count=0`、**`empty_spawn_error_count=0`**、`mech_script_loaded=true`（`[R656][CRUISE] script_loaded`）、`urban_horde_off=true`（`[urban_random] horde_boost=off`）、`urban_horde_on=false`。
- 主机/全员位于出生区 90 非 FINALE（`host_area=90 host_fin=0 allin=0`），226s 无手动 panic；`max_inf=31`、`max_pend=30`；物资 spawner 快照前后一致（`kit=4,pills=3,adr=2,ammo=8,molotov=3,pipe=2`；含机关奖励模板与 3 固定 kit spawner 的探针计数口径；真实柜内生成数以 6.1 开柜探针为准）。
- **如实披露**：观察期内正常环境普通尸潮仍生成 33 只普通感染（`spawned=33`，31 只在非 FINALE、2 只落 FINALE 区 4058/158；均为 chase/环境生成，非 panic 刷怪集），7 只特感均为非 FINALE（Boomer×2：t41/t173；Charger×2：t45/t163；Smoker×2：t56/t111；Spitter×1：t99），Tank 0、Witch 0。该现象不影响 R716 目标（panic 空 battlefield 卡死已消失，无终局误触发），但说明 `SPAWN_FINALE` 不禁止普通环境感染落区；留作后续地图设计观察项。

### 6.3 c3 官方终局全流程（`logs/flow_tankpos_result_r716.json` / `_console_r716.log`）

- `ok=true reason=finale_full_gameplay_ok`，src_dir 指向 `_r716_work\out_r716` 新构建，elapsed 197.3s，真实 `+USE` 触发，foreground_ok=true。
- 4 波（`waves_logged=4`，`WAVE_SPAWN idx=1..4`），2 Tank：
  - idx=1 t=31 area=84 pos=771,-677,0（属于 c3 199 个 FINALE 区）；
  - idx=2 t=66 area=4003 pos=905,12,208（属于 c3 199 个 FINALE 区）。
- 载具 68s 就绪（`vehicle_dt=68`，`VEHICLE_READY`）；BOT 3/3 在 1s 内入环（`inside=3/3`）；登机 4/4（`board_active_saved=4`、`board_abandoned_left=0`）；`finale_won=true`；outro 40 ticks 至 t=83 离图（`outro_disconnected=true`）；`script_errors=[]`；无过早登机（`premature_board=false`）。

### 6.4 候选正式 VPK console 复测（`logs/console_retest_r716.json`、`shots/console_r716/`）

| 地图 | 耗时 | load/pre/post | Missing Hiding Spot | Corrupt navigation | console 坏行 | 截图字节 | 截图亲读 |
|---|---:|---|---:|---:|---:|---:|---|
| cruise_c1 | 32.7s | 全真 | 0 | 0 | 0 | 1,887,815 | 灯塔甲板正常第一人称 |
| cruise_c2 | 32.7s | 全真 | 0 | 0 | 0 | 2,055,717 | 室内大厅正常第一人称 |
| cruise_c3 | 32.5s | 全真 | 0 | 0 | 0 | 2,189,749 | 室内房间正常第一人称 |

- 使用 `_r716_work\out_r716\cruise\cruise_campaign.vpk`（48,060,151 B）作为 addons 临时候选包；测试前暂存其余 13 项 addons，测后恢复 13 项；无残留进程；三图 `ok=true`。

## 7. VPK 重打包与正式包收口

- `repack_campaigns_r716.mjs` 审计（`logs/repack_cruise_vpk_r716.json`、`repack_all_r716.json`）：
  - 旧包（R715 正式基线副本）48,060,967 B / SHA `34eb7d3cbd89f2cddf64cb48514dfea38a0df0862fd1ba5463e03e891cc7df10`，38 条；
  - 新包 48,060,151 B / SHA `5c4a2353cdd249eb5cad2c2682f63886e81591f39826750e874cba7acc699462`，38 条；
  - 仅替换 8 条：`maps/cruise_c{1,2,3}.bsp`、`maps/cruise_c{1,2,3}.nav`、`scripts/vscripts/urban_random.nut`、`scripts/vscripts/gameplay_mech.nut`；其余 30 条逐字节不变；CRCs 通过；脚本在 c1/c2/c3 assets 间一致。
- `update_final_packages_r716.py` 全证据门禁通过后：
  - 复制候选 VPK 至 `final_packages/cruise_campaign.vpk`（48,060,151 B / 新 SHA）；
  - 更新 `final_packages/SHA256SUMS.txt` 并核对九包 9/9 全部 SHA 匹配；
  - 更新 `final_packages/README.md` 标题为“2027-01-01 R716 后”，追加 R716 叙述并替换 cruise 表格行；
  - 结果记录 `_r716_work\logs\final_update_r716.json`。

## 8. 残余风险与后续观察项

1. **30% 触发频率未做统计**：单次旧基线 watch 已实机命中 `horde_boost=on` 并复现自动 panic，新构建单次 226s 无自动 panic；未做多次重复统计 30% 频率（结论基于源码常量 `HORDE_BOOST_PCT=30` 与实机命中证据，置信度 8/10 扣分项之一）。
2. **安全闸 false 分支未实机动态触发**：`R656_CruiseAllOutsideFinale()` 已随 `gameplay_mech.nut` 加载并由静态审计确认两波守卫；真分支（全员 x<600 在机关区）在正常游玩路径可继续用，但本轮未单独做“一名玩家 x≥600 时守点 16s 不发 ForcePanicEvent”的定向动态探针。
3. **环境普通尸潮可落 FINALE 区**：新构建 226s 观察中 33 只普通感染有 2 只落 FINALE 区（非 panic 路径），无空刷报错；属 `SPAWN_FINALE` 属性不禁止普通环境生成，不影响本轮 panic 副作用修复，后续如要彻底隔离终局区可再评估。
4. **DCT 复用基线**：本轮未新增本地化字符串，直接复用 R715 基线 `stringtable_dictionary.dct`；后续若改动本地化文本需重新走引擎生成 DCT 并复核 PAK。
5. **实拍图**：probe/console 均用桌面抓图，主代理已亲自 Read 三张开柜图与三张 console 图确认；非干净全屏素材，仅作可复核内部证据。

## 9. 可复核证据索引（本机路径）

- 构建/日志：`D:\L4D2_Work\_r716_work\logs\build_cruise_r716.log`、`build_cruise_r716.exit`、`build_r716_all.exit`
- 静态/PAK：`logs\final_entities_nav_r716.json`、`pak_nav_fix_r716.json`、`audit_build_r716.json`
- 旧基线实机：`logs\prefinale_probe_r716.json`、`prefinale_control_r716.json`、`prefinale_mixed_r716.json`、`prefinale_watch_r716.json`、`flow_tankpos_result_r716_baser715.json` 及对应 console 日志
- 新构建实机：`logs\probe_r716.json`（截图 `shots\probe_r716\`）、`prefinale_watch_newbuild_r716.json`（console `prefinale_watch_newbuild_console_r716.log`）、`flow_tankpos_result_r716.json`（console `flow_tankpos_console_r716.log`）、`console_retest_r716.json`（截图 `shots\console_r716\`）
- 重打包/收口：`logs\repack_cruise_vpk_r716.json`、`repack_all_r716.json`、`final_update_r716.json`
- 学习线：`D:\L4D2_Work\_r716_study\study.md`、`sources.json`；归档 `reports/r716_study_cruise_hc_finale.md`、`reports/r716_study_sources.json`

**信心指数：8/10**（静态+源码+四组旧基线实机+新构建开柜/裸开图/官方终局/候选 VPK console 全链路硬证据；扣分：30% 频率未统计、安全闸 false 分支未定向实机触发、实拍为桌面抓图非干净全屏）。
