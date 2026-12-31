# R714 报告：cruise 三图官方急救站 `prop_health_cabinet` 落地与全链验收

- 轮次：R714（承接 R702 IN_PROGRESS「官方急救站全战役落地」Group B 剩余 3 图）
- 日期：2027-01-01（UTC+8）
- 范围：`cruise_c1` / `cruise_c2` / `cruise_c3`（`cruise_campaign.vpk`）
- 环境：本机 Windows `LAPTOP-U7V51QTV`（`client:582478:3446342790182602`），项目根 `D:\L4D2_Work`
- 门禁 token：`7f859bdf9e03`（`guard.ps1 -Action begin` 取得，收尾 `-Action end` 释放）
- 交付：正式包 `final_packages/cruise_campaign.vpk` 已更新为 R714 版本；生成器 `repo/tool/gen_cruise.mjs` 已改；本报告与只读学习线归档于 `repo/reports/`；本地提交不 push。

---

## 0. 结论摘要

1. **cruise 三图各新增 1 个官方急救站 `prop_health_cabinet`，全链 3/3 通过**：冷生成重编 → 基线 PAKFILE 注入（cruise 基线无 DCT 按实保留，cubemap 原样）→ NAV `REUSE_NAV` → 候选 NAV 区补 `SPAWN_FINALE(0x40)` → 静态验收 `3/3 all_ok` → VPK 重打（38→38 条目，仅 6 件 BSP/NAV 替换）→ 实机开柜/生成/拾取探针 `3/3 PASS` → 正式候选包 console 复测 `3/3 PASS` → 九包 9/9。
2. **落位**：三图统一 `origin = -288 -735 208`、`yaw = 90`（柜门朝 +Y 舱内），贴二层甲板（`Z_D1=208`）左舷 `hull_plate` 内墙面 `y=-736`；模型 `models/props_interiors/medicalcabinet02.mdl`；`HealthCount=3`；`spawnflags=0`；`targetname` 为 c1/c2 `cruise_health_cabinet_end`、c3 `cruise_health_cabinet_finale`（仅命名一致性，见 §5）。
3. **NAV**：三图柜脚 40u 内贴地候选区唯一，分别是 c1 区 35、c2 区 33、c3 区 18；每图仅该区补 1 字节 `0x40`（`diff_positions` 分别 `[110959]` / `[91545]` / `[47897]`），候选外零改动；3D 最近区与站位同区。
4. **正式包**：`cruise_campaign.vpk` 41,849,067 → 41,849,757 B（+690），SHA256 `3c77851f09566f8d33b346e579bb81045a31c1e33ab917d65b50009d3b932f2d`；`final_packages/SHA256SUMS.txt` 九包校验 9/9；README 标题改为「2027-01-01 R714 后」。
5. **必须如实披露的既有 P0 结构缺陷（本轮未修）**：R714 只读学习线独立审计发现，cruise 三图既有 `info_changelevel` 触发体 `[2160,-320,640,2360,320,832]` 完整埋在上层建筑 `func_detail` 实心盒 `[1696,-560,640,2496,560,864]` 内（BSP 精确采样 1815/1815 实心、0 个 NAV 区相交），`checkpoint_exit` 门原点 `2256,-96,640` 同样在实心体内；三图 `trigger_finale=0`，c3 也没有真正终局。**这不是 R714 柜子引入的，本轮也未改动出口/终局几何**；影响是「柜子能正常工作、地图本身仍可能无法按现有实体正常换关/通关」，已作为独立高优队列项记录，不能把本轮 3/3 通过误读为整图可通关验收通过。
6. **平衡提示**：学习线指出 cruise 三图每图常驻静态急救包 2 个 + 守点机关奖励模板 1 个（共 3 个 spawner）；`HealthCount=3` 会让常驻包 2→5、急救包总量 3→6。本轮沿用 R713 的 `HC=3` 口径未改，学习线建议 HC=2 或替换 1 个常驻包；已记入后续评估项。
7. **最低学习线要求已完成**：只读学习报告 `repo/reports/r714_study_cruise_health_cabinet.md`（源 `D:\L4D2_Work\_r714_study\study.md`，29,217 B）与 `repo/reports/r714_study_sources.json`（源 `sources.json`，7,328 B）；学习线未启动游戏、未编译、未改 `autopilot/repo/_r714_work`。

---

## 1. 任务来源与裁定边界（用户要求 / 主代理裁定 / 子代理建议）

| 类别 | 内容 |
|---|---|
| **用户要求** | 只在本机 Windows 执行（云主机启动时先切回 `client:582478:3446342790182602`）；先过 `guard.ps1` 门禁；本地提交不 push；所有代码带中文注释；删除走回收站；质量优先、不设时间/额度上限、不中途请示；每轮至少 1 条只读学习线（不启动游戏、不编译、不干扰主代理锁）；数字统计须附验证来源；结尾给分项信心指数、<7 标注；实机键控前先读 `console.log` 确认无报错。 |
| **主代理裁定** | ① 按队列承接 cruise 三图为 Group B 剩余 3 图；② 柜位选 `(-288,-735,208) yaw90`（三图同坐标、几何/NAV 预核通过）；③ 本轮不烘 CHECKPOINT，改为 NAV 候选区补 FINALE（避免过渡进场空柜）；④ `HealthCount=3` 与 R713 口径一致，平衡分歧不阻塞本轮柜子交付但写入队列复核；⑤ 既有出口/终局 P0 不混入本轮柜子改动，单列高优队列项并如实写入 STATE/QUEUE/README/报告。 |
| **子代理（只读学习线）建议** | ① 先修出口 P0（把 `info_changelevel`/checkpoint 门移出实心盒或改换关位置并重烘 NAV），再考虑真正出口/终局柜；② 柜位 A 独立复核通过，可作为「中段补给柜」临时保留，待出口修好后迁候选 B `(1695,0,640) yaw180`（c1/c3 整面 65/65 通过，c2 甲板 0/65 无合格墙位）；③ HC 降为 2 或替换 1 个常驻 kit；④ `wallY()` 门楣 Bug（纵墙门洞底部被封 128u 实体）修出口时会踩到；⑤ `SPAWN_FINALE` 补在中段区对导演/终局判定潜在副作用未实测（信心 6.0 <7，已标注）。 |

---

## 2. 落位设计与几何/NAV 依据

### 2.1 选定参数

| 字段 | 值 |
|---|---|
| classname | `prop_health_cabinet` |
| model | `models/props_interiors/medicalcabinet02.mdl` |
| origin | `-288 -735 208`（三图相同） |
| angles | `0 90 0`（yaw 90°，本地 +X/门面朝世界 +Y 舱内） |
| HealthCount | `3` |
| spawnflags | `0` |
| targetname | c1/c2 `cruise_health_cabinet_end`；c3 `cruise_health_cabinet_finale` |
| 墙面 | 二层甲板 `Z_D1=208` 左舷 `hull_plate` 内墙面 `y=-736`（worldspawn 刷体 y[-768,-736]） |

### 2.2 几何/NAV 预核（主代理前期只读扫描 + 学习线独立复核）

- 内墙面不是 `-744` 而是 `-736`（`-744` 是最外侧 hull 内部，若按 -744 采样会误判穿模）；`origin.y=-735` 为墙面 +1u，`yaw=90` 柜门朝 `+Y`。
- 对 `x=-900..900` 扫描多组候选：`sh=0, back=1, front=0, below=1`；柜 WorldSpaceCenter 最近 NAV 约 33.3u；柜前 40u 站位点 `(-288,-695,208)` 落在 NAV 区上。
- 选定 `x=-288`（16 的整数倍）后站位区/最近区：c1 区 35、c2 区 33、c3 区 18；从各图 spawn 最近区（c1 988 / c2 274 / c3 86）做无向 NAV BFS，全图所有区可达（c1 1221 区 / c2 1166 区 / c3 930 区）。
- 60u 内无其它实体；学习线独立复核：三关几何零穿模（柜内 100 采样 0 实心）、背墙实心、站位 48u 命中同一主分量 NAV 区、站位净距 25u、道具净距 242.46u。
- 学习线同时明确：该柜位在**二层船中段**，距被埋的 `info_changelevel` 中心 2703.9u，不是出口也不是终局；仅靠 `SPAWN_FINALE` 语义出包。

---

## 3. 生成器改动

文件：`repo/tool/gen_cruise.mjs`（`repo\tool\gen_cruise.mjs`），在「写出 + 可选编译」前新增「9b) R714 官方急救站」块，带中文注释；`node --check` 通过。

- 新增 `CRUISE_CABINET` 配置对象（统一 origin/yaw/targetname/hc）与 `doc.entity("prop_health_cabinet", {...})`。
- 未改任何世界刷体、NAV 几何、原有实体或出口/终局结构。
- 生成后三图 VMF 中 `prop_health_cabinet` 恰好 1 个；期望表 `_r714_work/logs/expect_r714.json` 由 VMF 解析生成，3 图全 `expect_first_aid_kit=true`，`near_nav_area_id` 35/33/18，`targetname` 与上述一致。
- 源码注释已按学习线审计同步纠正：标注出口 P0 既有缺陷、HC=3 的平衡影响、`*_end`/`*_finale` 仅命名一致性及候选 B 迁移建议。

---

## 4. 全链验证结果

### 4.1 正式包基线（开工前，`_r714_work/logs/baseline_r714.json`）

| 项 | cruise_c1 | cruise_c2 | cruise_c3 |
|---|---:|---:|---:|
| 基线 BSP 字节 | 10,512,457 | 10,333,693 | 10,209,289 |
| 基线 NAV 字节 | 918,374 | 837,340 | 624,620 |
| PAK 条目数（全 cubemap） | 20 | 20 | 24 |
| DCT | 无 | 无 | 无 |
| 基线 `prop_health_cabinet` | 0 | 0 | 0 |
| 基线 `weapon_first_aid_kit_spawn` | 3 | 3 | 3 |
| 基线 `weapon_pain_pills_spawn` | 3 | 3 | 3 |

基线正式包：`cruise_campaign.vpk` 41,849,067 B，SHA256 `3fc9d7291f4963f3e6f2867a87d0e4d670f5b906e3baca0c5066f1e13241e5c6`，38 条目；6/6 BSP/NAV 提取成功。

### 4.2 冷生成 + 重编（`_r714_work/logs/build_cruise_r714.log`、`build_cruise_r714.exit`）

- 命令：`build_type_campaign.ps1 -Type cruise -Name cruise -OutDir D:\L4D2_Work\_r714_work\out_r714\cruise -Compile -Force`。
- 退出码 0；`cruise_c1.bsp` 10,512,700 B、`c2` 10,333,944 B、`c3` 10,209,540 B（VBSP 冷编译原始产物，PAKFILE 内含 20/20/24 条 cubemap 条目，见下）。
- 冷编译 VMF 三图各含 `prop_health_cabinet = 1`。

### 4.3 PAKFILE 注入（`_r714_work/logs/pak_inject_r714.json`，3/3 ok）

| map | 冷编译 BSP B | 注入后 BSP B | 原始 PAK 条目 | DCT | 非 PAKFILE lump 全同 | PAK SHA 同基线 | 新增实体 | 基线独有实体 |
|---|---:|---:|---:|---|---|---|---:|---:|
| cruise_c1 | 10,512,700 | 10,512,686 | 20 | 无（按实保留） | true | true | 1 柜 | 0 |
| cruise_c2 | 10,333,944 | 10,333,922 | 20 | 无（按实保留） | true | true | 1 柜 | 0 |
| cruise_c3 | 10,209,540 | 10,209,521 | 24 | 无（按实保留） | true | true | 1 柜 | 0 |

- cruise 基线本身无 `stringtable_dictionary.dct`，与 island/wheat 不同；本轮脚本显式允许 `has_dct=false` 并断言 `dct_present=false / dct_bytes=0 / dct_absent_allowed=true`，未伪造 DCT，cubemap 原样复用基线 PAKFILE 原始字节。
- 原始冷编译 BSP 备份：`_r714_work/pre_pak_backup/`。

### 4.4 NAV 复用（`_r714_work/logs/nav_reuse_r714.json`，3/3 `REUSE_NAV`）

| map | 基线头 bspSize | 新 BSP 长度 | 差异字节偏移 | 除 bspSize 外全同 | 结论 |
|---|---:|---:|---|---|---|
| cruise_c1 | 10,512,457 | 10,512,686 | `[12, 13]` | true | REUSE_NAV |
| cruise_c2 | 10,333,693 | 10,333,922 | `[12, 13]` | true | REUSE_NAV |
| cruise_c3 | 10,209,289 | 10,209,521 | `[12]` | true | REUSE_NAV |

说明：NAV 头 offset 12 的 `bspSize` 字段更新为新 BSP 长度，其余 NAV 字节逐字节一致；三图均满足 R499 `REUSE_NAV` 要求。

### 4.5 NAV FINALE 补丁（`_r714_work/logs/nav_finale_patch_r714.json`，3/3 ok）

| map | 3D 最近区 | 最近距离 | dh / dz | 柜脚 40u 内贴地候选区 | 被补区 | 修改偏移 | 补后 FINALE 区数 | NAV 字节 | 补后 SHA256 前 16 |
|---|---:|---:|---|---|---|---|---|---:|---:|---|
| cruise_c1 | 35 | 33.34 | 4.69 / 33.0 | `[35]` | `[35]` | `[110959]` | 1 | 918,374 | `90e4fd0ec802ff31` |
| cruise_c2 | 33 | 33.34 | 4.69 / 33.0 | `[33]` | `[33]` | `[91545]` | 1 | 837,340 | `7d7801011be76e5b` |
| cruise_c3 | 18 | 33.34 | 4.69 / 33.0 | `[18]` | `[18]` | `[47897]` | 1 | 624,620 | `f21590894c4ab77c` |

- 每图仅 1 个字节（`0x40`）改动，候选外零改动；每区仅 1 字节。
- 候选区及 AABB±150u 内无 `SPAWN_CHECKPOINT` 断言通过。

### 4.6 静态验收（`_r714_work/logs/verify_cabinet_r714.json`，3/3 `all_ok`）

每图均通过以下断言：

- BSP 与 VMF 各恰好 1 个 `prop_health_cabinet`；model、`HealthCount=3`、yaw 90、origin `-288 -735 208`、targetname 与 VA 期望一致；
- srctools 精确 VMF 实体刷体 `point_inside`：柜体旋转矩形内缩 0.5u 的 6×7×5 网格零穿模（0 实心相交）；背墙点命中原生刷体（`wall_back_hit_count=1`）、正面点无实体（`front=0`）、柜底下方实心（`floor_below_solid=1`）、柜顶上方净空（`floor_above_solid=0`）；
- 柜脚 40u 内贴地候选区（`hdist=10.0u`，底面 `z=208.03`）含 FINALE；3D 最近区同区；补后 FINALE 区数 1；AABB±150 内 CHECKPOINT 区数 0；
- 24u 内无其它实体；实体计数差异仅 +1 柜；静态 `kit=3 / pills=3 / ammo=9` 底线保留（`expect_first_aid_kit=true` 3/3）。

### 4.7 VPK 重打（`_r714_work/logs/repack_all_r714.json`、`repack_cruise_vpk_r714.json`）

| 项 | 值 |
|---|---|
| 输入基线包 | `_r714_work/baseline_final/cruise_campaign.vpk`（41,849,067 B，38 条目） |
| 输出候选包 | `_r714_work/out_r714/cruise/cruise_campaign.vpk`（41,849,757 B，38 条目，+690 B） |
| SHA256 | `3c77851f09566f8d33b346e579bb81045a31c1e33ab917d65b50009d3b932f2d` |
| 替换条目 | 仅 `maps/cruise_c{1,2,3}.{bsp,nav}` 6 件 |
| 未变条目 | 其余 32 条逐字节一致（`unchanged_entries=32`） |

### 4.8 实机开柜/拾取探针（`_r714_work/logs/probe_r714.json` + 各图 `probe_cruise_c{1,2,3}_r714.json`，3/3 PASS）

探针方式：把 VScript 探针脚本作为 `logic_script` 注入测试 BSP，三图分别启动游戏；测试前拷贝/保管 13 个正式/测试 addon 条目，探针后恢复 13/13、无残留游戏进程。宿主先传送到柜前，用 Python 鼠标闭环把视线误差收敛到 3° 内后由键盘发真实 `+use`/E 键，不直接调用 `Use()` 或改 `m_isUsed`；开柜后由 `round_start_post_nav` 触发物品生成，随后逐件用同一闭环瞄准柜内生成物真实 origin 后按 `+use`/E 拾取。

| map | 耗时 s | 瞄准步数 | 开柜 attempt 轨迹 | 开柜后 `m_isUsed` / seq / cg | 生成 kit / pills | 逐件拾取 | 截图字节 |
|---|---:|---:|---|---|---|---|---:|
| cruise_c1 | 43.9 | 18 | attempt 0 未开 → attempt 1（柜前 26u）开 | 1 / 1（`Open`）/ 4 | 3 / 0 | 3/3 | 1,729,636 |
| cruise_c2 | 42.8 | 17 | attempt 0 未开 → attempt 1（柜前 26u）开 | 1 / 1（`Open`）/ 4 | 3 / 0 | 3/3 | 1,761,091 |
| cruise_c3 | 45.4 | 25 | attempt 0 未开 → attempt 1（柜前 26u）开 | 1 / 1（`Open`）/ 4 | 3 / 0 | 3/3 | 1,668,142 |

- 三图首次 attempt=0（柜前 38u）均发过真实 `+use` 但均未判定开柜（`used=0, seq=0, cg=0`）；探针自动退至柜前 26u 重新闭环瞄准（attempt=1）后全部真实 `+use` 开柜成功（`used=1, seq=1, seqn=Open, cg=4`）。如实记录，不写成 attempt=0 一次开。
- `post_items` 生成物计数：`weapon_first_aid_kit_spawn=3`（等于 `HealthCount`）、`weapon_pain_pills_spawn=0`；随后逐件拾取 3/3 成功。
- 截图（均 >100KB，已人工查看画面确认红色急救柜双门打开、柜内 3 个急救包可见且拾取高亮符合预期）：
  - `_r714_work/shots/probe_r714/cruise_c1_cabinet_open.png`
  - `_r714_work/shots/probe_r714/cruise_c2_cabinet_open.png`
  - `_r714_work/shots/probe_r714/cruise_c3_cabinet_open.png`
- 说明：探针传送使用了 `SetOrigin`（测试允许的瞬移），未用于实拍取景；`aim` 闭环直接传鼠标，与 R713 相同路径。

### 4.9 正式候选包 console 复测（`_r714_work/logs/console_retest_r714.json`，3/3 PASS）

- 加载 `out_r714/cruise/cruise_campaign.vpk`；三图各自 `load_ok=True`、`precheck_ok=True`、`postcheck_ok=True`；每图 `Missing Hiding Spot=0`、`Corrupt navigation=0`、console 坏行 `[]`（0 条）；addons 保管 13 / 恢复 13；残留进程 `[]`。
- 单图耗时：c1 32.4s、c2 32.2s、c3 32.2s。
- 截图（均人工查看，正常第一人称游戏画面，无黑屏/报错/缺图）：
  - `_r714_work/shots/console_r714/cruise_c1_r714.png`（1,995,618 B）
  - `_r714_work/shots/console_r714/cruise_c2_r714.png`（2,054,206 B）
  - `_r714_work/shots/console_r714/cruise_c3_r714.png`（2,190,070 B）

### 4.10 正式包归档（`_r714_work/logs/final_update_r714.json`，`NINE_PACKAGES_OK 9`）

- 复制候选 VPK 到 `final_packages/cruise_campaign.vpk`（41,849,757 B，SHA256 `3c77851f...932f2d`），与候选一致；
- `final_packages/SHA256SUMS.txt` 仅替换 cruise 行；九包 9/9 校验通过：`metro 44eb94e9…7d08ba`、`city e5d99380…cd33b`、`maze e58643e6…d993dc`、`skyisle a238efb3…c0365d`、`cruise 3c77851f…932f2d`、`bridge e63851d9…122a0d`、`island 8848b523…a50e761`、`highrise 9219b110…426a4a`、`wheat 6c894b4d…b6676b`（省略号仅作报告摘要，完整哈希以 `final_packages/SHA256SUMS.txt` 为准）；
- `final_packages/README.md`：标题 `# L4D2 最新战役 VPK 统一归档（2027-01-01 R714 后）`；追加 R714 叙述（含出口 P0 既有缺陷、HC 平衡提示、临时中段柜位声明）；替换 cruise 行（来源轮次 R714）。

---

## 5. 学习线审计发现与后续队列项（子代理建议，主代理裁定待办）

只读学习线 `_r714_study/study.md` 与 `sources.json` 的关键发现（已复制归档到 `repo/reports/`）：

1. **P0 出口/终局结构阻断（既有缺陷，非本轮引入）**：
   - 三图共用 `info_changelevel` 触发体 `[2160,-320,640,2360,320,832]` 完整落在上层建筑 `func_detail` 实心盒 `[1696,-560,640,2496,560,864]` 内；BSP 精确采样 1815/1815 = 100% 实心，0 个 NAV 区与它相交（最近 3D 包围盒距离 35.4u，且是屋顶 z=864 的区）；`checkpoint_exit` 门原点 `2256,-96,640` 同样在实心体内。
   - 三图 `trigger_finale=0`、`func_nav_attribute_region=0`、`.nav` spawn_attr 全 0；c3 的「终局」仅为同一个被埋的 `info_changelevel → credits`。
   - 影响：按现有实体三图无法正常触发换关/终局；`SPAWN_CHECKPOINT` 不会被烘出。**本轮未改出口几何**，已列为本项目下一高优队列项，待另轮专项修复并重烘 NAV、实机通关验证。
2. **柜位 A 独立复核通过但语义是「中段补给柜」**：三关几何零穿模、站位 NAV 命中；但距换关触发体 2703.9u，不是出口也不是终局，仅靠 `SPAWN_FINALE` 语义出包；`*_end`/`*_finale` 目标名仅是命名一致性。待出口/终局修复后建议迁候选 B `(1695,0,640) yaw180`（c1/c3 后墙 65/65 通过；c2 甲板 0/65 无合格墙位，需先改结构）。
3. **`wallY()` 门楣 Bug**：`wallY()` 分段后把 128u 高实体放在地面 `z0..z0+128` 而非门楣 `z0+128..z1`，导致纵墙门洞底部被封死；c3 舰桥南北门在 VMF 中 `z=640..768` 实心、`768..928` 无实体。后续改出口/终局动线时会踩到，需专项排查。
4. **HealthCount 平衡建议**：三图每图实际是 2 个常驻急救包 + 1 个守点机关奖励模板急救包（共 3 spawner），另有 3 pills + 2 肾上腺素；HC=3 会让常驻包 2→5（+150%）、总 spawner 3→6（+100%）、治疗品总数 8→11（+37.5%）。学习线建议 HC=2 或替换 1 个常驻 kit；本轮沿用 R713 的 HC=3 未改，已写入后续评估项。
5. **`SPAWN_FINALE` 中段借位副作用未实测（信心 6.0 <7）**：把中段走廊区标为 FINALE 以触发出包是否会影响导演/尸潮/终局判定，学习线只读未实测，后续实机/导演评估需关注。

建议队列项（待写入 `QUEUE.md` 由后续轮次裁定）：
- **R715（建议 P0）**：cruise 出口/终局结构修复专项——处理被 `func_detail` 实心埋住的 `info_changelevel`/checkpoint 门、c3 真终局（`trigger_finale` + FINALE 区）与 `wallY` 门楣 Bug，重烘 NAV 并实机走通换关；修好后把急救站从候选 A 迁候选 B（c2 需先给墙面）。
- **R716（建议 P2）**：cruise 三图急救站 `HealthCount` 平衡复核（降 2 或替换 1 个常驻 kit），并实测 `SPAWN_FINALE` 中段借位对导演/尸潮的影响。

---

## 6. 局限与风险

- 本轮 `3/3 PASS` 验收的是「柜子实体/模型/贴墙/NAV 属性/生成物/开柜拾取/打包/加载无报错」子目标，**不等于整图可通关**；出口/终局 P0 未修前整图仍可能无法正常换关（见 §5）。
- 实机探针首轮 `attempt=0`（柜前 38u）均未成功开柜，第二轮（柜前 26u）均成功；原因可能是 38u 距离/视角与 +use 判定边缘或输入时序，本轮未深挖（探针脚本按重试成功计 PASS），但如实记录。
- 探针脚本通过 `SetOrigin` 传送主机到柜前/物品旁，未验证玩家从出生点步行到柜位的实际路线体验；只读学习线 NAV BFS 证明区连通且主分量可达，但未做物理走查。
- 学习线对 `SPAWN_FINALE` 中段借位副作用只读未实测（信心 6.0 <7）；`wallY` Bug 与出口埋实体的精确影响面以学习线报告证据为准，主代理未在本轮做独立重复全量采样。
- `final_packages/cruise_campaign.vpk` 已是 R714 新包；旧包如需回滚可从 `_r714_work/baseline_final/cruise_campaign.vpk` 取回（SHA256 3fc9d729…e5c6）。

---

## 7. 验证来源（数字均可回溯）

| 编号 | 文件/途径 | 支撑内容 |
|---|---|---|
| S1 | `D:\L4D2_Work\_r714_work\logs\baseline_r714.json` | 开工前正式包 SHA/字节/38 条目、基线 BSP/NAV 字节、PAK 条目 20/20/24、无 DCT、实体计数 0 柜/3 kit/3 pills |
| S2 | `repo\tool\gen_cruise.mjs`（R714 段） | 生成器 `prop_health_cabinet` 参数：`-288 -735 208`、`0 90 0`、`medicalcabinet02.mdl`、HealthCount 3、targetname 规则；中文注释 |
| S3 | `_r714_work\logs\build_cruise_r714.log`、`build_cruise_r714.exit` | 冷编译退出码 0、VMF/BSP 产出 |
| S4 | `_r714_work\logs\pak_inject_r714.json` | PAK 注入 3/3、非 PAKFILE lump 不变、PAK SHA 同基线、实体差异仅 +1 柜、无 DCT 允许 |
| S5 | `_r714_work\logs\nav_reuse_r714.json` | 3/3 REUSE_NAV、bspSize 新旧值、diff_bytes、除 bspSize 外全同 |
| S6 | `_r714_work\logs\nav_finale_patch_r714.json` | 最近区 35/33/18、距离 33.34u、dh 4.69/dz 33.0、候选=补丁区、修改偏移、NAV 哈希 |
| S7 | `_r714_work\logs\verify_cabinet_r714.json` | 3/3 all_ok 及各项静态断言结果 |
| S8 | `_r714_work\logs\repack_cruise_vpk_r714.json`、`repack_all_r714.json` | 38→38 条目、6 件替换、32 件未变、新 VPK 字节与 SHA |
| S9 | `_r714_work\logs\probe_r714.json`、`probe_cruise_c{1,2,3}_r714.json`、`shots/probe_r714/*.png` | 三图 attempt 轨迹、used/seq/cg、生成 kit/pills、逐件拾取 3/3、截图字节；截图已目视确认 |
| S10 | `_r714_work\logs\console_retest_r714.json`、`shots/console_r714/*.png` | 3/3 console PASS、missing/corrupt 0、bad_hits []、addons 13/13、无残留、耗时与截图；截图已目视确认 |
| S11 | `_r714_work\logs\final_update_r714.json`、`final_packages\SHA256SUMS.txt`、`final_packages\README.md` | 九包 9/9、cruise 新 SHA、README 标题/叙述/行更新 |
| S12 | `_r714_study\study.md`（29,217 B）、`_r714_study\sources.json`（7,328 B）、`repo\reports\r714_study_cruise_health_cabinet.md`、`r714_study_sources.json` | 学习线：出口 P0（1815/1815 实心、0 NAV 相交、35.4u）、trigger_finale=0、wallY Bug、HC 平衡、候选 B、中段借位信心 6.0 |
| S13 | `final_packages\README.md` 九包行 | 7 套 21 图已落急救站：metro(R711)、city(R712)、skyisle(R712)、highrise(R712)、island(R713)、wheat(R713)、cruise(R714)；余 bridge(R699)、maze(R695) |

---

## 8. 分项信心指数（10 分制；<7 已标 ⚠）

| 分项 | 信心 | 说明 |
|---|---:|---|
| cruise 三图柜子全链交付（生成→包→探针→console→正式包） | **9.3** | 全部日志可复核，探针 3/3 真 E 键开柜+3/3 拾取，console 3/3 无错；截图目视通过 |
| 柜体几何/贴墙/零穿模/静态 6 项断言 | **9.2** | srctools 精确刷体 + VMF/BSP 一致性；学习线独立复核通过 |
| NAV 候选区与 FINALE 补丁正确性 | **9.0** | 最近区=贴地候选区=补丁区，仅 1 字节改动；FINALE 仅在候选区 |
| 实机开柜/生成物/拾取读数 | **9.5** | VScript 直接读属性 + 真实按键闭合；3 图逐件 3/3；唯一小瑕：attempt0 未开、attempt1 成功已如实记录 |
| cruise 整图可通关性（含出口/终局） | **3.0 ⚠（<7）** | 既有 `info_changelevel` 埋在实心 func_detail、0 NAV 相交、c3 无 trigger_finale；本轮未修，属既有 P0 阻断 |
| HealthCount=3 平衡合理性 | **6.5 ⚠（<7）** | 学习线定量指出常驻包 2→5、总量 3→6，建议 HC2/替换 1 包；本轮沿用 R713 口径未改，需后续复核 |
| `SPAWN_FINALE` 中段借位副作用（非柜子出包） | **6.0 ⚠（<7）** | 学习线只读未实测导演/尸潮/终局判定影响 |
| 学习线出口 P0 证据可信度 | **9.5** | 100% 实心采样 1815/1815、0 NAV 相交、精确 BSP/VMF；主代理前期也已复现点采样命中 |
| **本轮子任务综合** | **8.8** | 柜子落地全链完成且披露充分；整图可通关未达验收（3.0 ⚠），出口 P0 另立队列项 |

---

## 9. 收尾动作

- 生成器 `repo/tool/gen_cruise.mjs`、本报告、学习线归档（`repo/reports/r714_study_cruise_health_cabinet.md`、`r714_study_sources.json`）已完成本地 `git add/commit`（**未 push**）；提交前隐私/本机用户名路径扫描 0 命中，`git diff --cached --check`（cr-at-eol）通过；提交哈希见 `git log -1`（本地分支 `main`，R714 提交信息「R714: cruise 三图落地官方急救站 prop_health_cabinet（含 NAV FINALE/探针/console 全链与学习线）」）。
- 更新 `autopilot/STATE.md`（当前状态改为 R714 完成/待续）、`autopilot/QUEUE.md`（R702 Group B 9/9 注记 + R714 DONE 行 + 新增 R715 P0 出口修复项、R716 P2 平衡复核项）。
- 调用 `guard.ps1 -Action end -Token 7f859bdf9e03 -Outcome "..."` 释放锁。
