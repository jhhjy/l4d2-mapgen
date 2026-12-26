# R638 六套最终 VPK 实机挂载与自制材质渲染验收报告

- 日期：2026-12-26
- 性质：R636 最终交付包实机验收（R636 重打六包并入库 172 VTF 后首次重新实机挂载）
- 结论：**6/6 通过**。六套最终 VPK 的文件大小与 SHA256 全部等于 `six_pack_summary_r631.json`；逐类单包挂载后 `c1` 全部 READY（16.4–22.5s，均值 19.533s）；6 类共 12 张桌面截屏均经主代理逐张 Read 目检，无紫黑缺材质棋盘格、缺模型白框、黑屏；console 致命异常 0、缺材质/缺模型正则命中 0；游戏夹具、进程、Steam 截图污染全部清零。

## 一、用户要求 / 主代理裁定 / 子代理建议

- **用户要求**：2026-12-26 用户提出“制定计划继续推进”；沿用已授权口径：只在本机 Windows 执行、质量优先、不设时间/额度上限、技术问题主代理直接裁定、代码全中文注释、可上传 GitHub（QUEUE 顶部口径）。
- **主代理裁定**：
  1. R636 只复算了六包哈希与清单，未再实机挂载；用户实际拿到的是六套最终 VPK，必须验证它们不仅能“打出来”，还能被游戏独立挂载并真实渲染自制材质，因此新增 **R638**（P0）并立即执行。
  2. 每次只放一套最终 VPK（其余 9 个既有 addon 与 `_old_builds`、同名松散地图全部暂存），排除旧 addon/旧 loose 干扰；六类逐类跑完、逐类还原夹具。
  3. 取景复用各类 `c1` 既有正式实拍计划中的已验证机位做**测试瞬移**，每类 2 个不同场景；本项为功能/渲染验材，不替代正式美术实拍。RULES 明确“测试/转场允许瞬移”。
  4. 同时排定后续：**R639**（桌面控制台 `L4D2MapGenConsole.exe` 端到端回归，P1）、**R640**（构建脚本可移植 + 干净克隆全六类 18 图冷生成复现，P1）。
- **子代理建议**：无（本轮未派子代理）。

## 二、方法与隔离

- 测试脚本：`D:\L4D2_Work\_r638_work\run_vpk_mount_r638.ps1`（全中文注释，UTF-8 with BOM，PowerShell 5.1 解析 0 错误）。
- 隔离：每类运行前把 `left4dead2\addons` 下全部 9 个既有 `.vpk` 与 `_old_builds` 暂存到 `_r638_work\held_outside_game`，并把 `maps` 下匹配 `^(island|wheat|maze|metro|bridge|city)_c[123]\.(bsp|nav)$` 的松散地图暂存；仅放入该类最终包并重命名为 `<type>_r638_final.vpk`；`finally` 逐项还原。
- 启动参数：`-insecure +sv_lan 1 -console -condebug -novid +sv_cheats 1 +cl_drawhud 1 +cl_showpos 1 +r_drawviewmodel 0 +exec r638_<type>_mount +map <type>_c1`；cfg 绑定 `z` 冻结导演/无敌、`F3`/`F4` 传送到两组已验证机位。
- 就绪判定：`console.log` 同时出现 `Host_NewGame on map <map>`、`NextBot tickrate changed` 与 `Map: <map>`。
- 截屏：就绪后按 `Z`、`F3` 等待 1.8s、`CopyFromScreen` 抓 1920 宽 JPG；再按 `F4` 等待 1.8s 抓第二张；不调用游戏内 `screenshot`，不写 Steam `screenshots` 目录。
- 控制台检查：致命正则 `FATAL|Executing command failed|Error reading map|Unable to load map|Host_Error|Exceeded limit of number of vpk files supported`；缺资产正则覆盖 `unable to load material`、`material/model ... not found`、`failed to load model/texture`、`attempted to precache unknown`、`ERROR! ... material/model`、`missing texture/material` 等；良性项单列。

## 三、逐类结果（数字来源：`repo\reports\r638_final_vpk_mount_stats.json`）

| 类 | 挂载地图 | VPK 大小 (B) | SHA256（前 16 位，全量见统计） | 条目 | READY 耗时 | 截屏（字节） | 致命 / 缺资产 | 结论 |
|---|---|---|---:|---|---:|---:|---:|---:|---|
| island | island_c1 | 223,394,673 | `40B9A565B87AE7DD` | 66 | 20.0s | lighthouse 378,672；village_plaza 572,351 | 0 / 0 | PASS |
| wheat | wheat_c1 | 196,860,092 | `1F5F2FDB765FD410` | 75 | 19.8s | F1_field 670,701；F2_field 492,912 | 0 / 0 | PASS |
| maze | maze_c1 | 97,848,906 | `708EF8BA0E63139F` | 22 | 16.4s | ENTRY 570,537；BRANCH 553,955 | 0 / 0 | PASS |
| metro | metro_c1 | 110,619,233 | `C4071415CBF8385D` | 84 | 19.9s | HUB_B1 597,116；H2_02 573,294 | 0 / 0 | PASS |
| bridge | bridge_c1 | 50,164,147 | `97CCCF7DFA633A11` | 24 | 18.6s | DECK_START 337,856；ARENA 404,800 | 0 / 0 | PASS |
| city | city_c1 | 442,991,975 | `316985BEE2CFC470` | 147 | 22.5s | main_street 564,890；neon_hotel 603,416 | 0 / 0 | PASS |

- 六包合计 **1,121,879,026 B / 418 条**；6/6 `pack_match=True`；12 张截屏合计 **6,320,500 B**，全部文件存在。
- 逐包全量 SHA256 与 `_r631_pack\six_pack_summary_r631.json` 逐字一致（`r638_final_vpk_mount_stats.json` 的 `summary_sha256` 与 `pack_sha256` 并列保存）。

## 四、主代理逐张目检结论（12/12 已 Read）

- **island**：`b00_lighthouse.jpg` 可见红白灯塔、混凝土基座与海面；`b01_village_plaza.jpg` 可见卡车、红砖建筑、草地/道路与木栅栏，材质纹理正常。
- **wheat**：`b00_F1_field.jpg` 为金色麦田近景，麦穗/叶片自制材质与天空、电线杆、农舍正常；`b01_F2_field.jpg` 为玉米田，前景玉米叶与后方金色小麦同时可见，叶脉与地面颗粒清晰。
- **maze**：`b00_ENTRY.jpg` 为砖墙/混凝土入口，屏上可见 `[MAZE]` 目标提示；`b01_BRANCH.jpg` 为旧化混凝土内墙与地面杂物，砖缝/污渍纹理正常。
- **metro**：`b00_HUB_B1.jpg` 为站厅，蓝底白字“科技园区 / TECH PARK”导向牌、白瓷砖柱、吊顶格栅与地砖清晰；`b01_H2_02.jpg` 为站台，可见轨道、橙条纹立柱、蓝色长椅、黄色盲道与红色警示砖。
- **bridge**：`b00_DECK_START.jpg` 为大桥混凝土桥面、护墙、远处关卡门架；`b01_ARENA.jpg` 可见障碍块、关卡木架与桥梁结构，混凝土污渍/接缝正常。
- **city**：`b00_main_street.jpg` 为夜景主街，可见霓虹立面、玻璃幕墙、行道树、花箱、路灯与广场铺装；`b01_neon_hotel.jpg` 可见青/品红霓虹灯带、蓝灰玻璃幕墙与可读招牌，铺装与树影正常。
- 12 张均未出现紫黑棋盘格、缺失贴图纯色块、缺失模型白框/ERROR 占位或黑屏；所有取景非空。

## 五、控制台核验与已知良性项

- 六类最终 console 归档位于 `_r638_work\logs\mount_<type>\archive\console.log`；逐类 `fatal_delta=0`、`asset_hits=[]`。
- 已知良性/历史告警（已单列，不属缺材质/缺模型/致命错误）：
  - `Unable to load plugin "addons/metamod/bin/win64/server"`（未签名 metamod 客户端插件）；
  - 缺失 `resource/marlett.ttf` 与 Linux 字体回退告警；
  - `SCRIPT PERF WARNING`（VScript 初始化/WeatherThink 性能告警）；
  - `ChromeHTMLController`、`Invalid counterterrorist spawnpoint`（地图旧 CT 出生点告警）；
  - island 换入 `island_c2` 后 `CStaticProp::Init: Map error, static_prop with bogus SOLID_ flag (1)!`（`swamp_rock01/02` 系列 4 个既有地图模型告警），非缺材质/缺模型。
- 特殊说明：island 第二张截图后，游戏自身换关触发器自然转入 `island_c2`（`Host_Changelevel` 1 次，`Map: island_c1` → `Map: island_c2`）；c1 的 READY 判定与两张 c1 截图均在换关前完成，说明单包内多章节地图与换关链路也可用。其余五类最终跑均停留在各自 `c1`。

## 六、夹具还原与零污染

数字来源：`_r638_work\r638_env_check.json`（2026-12-26 21:59:38 实查）。

| 检查项 | 实测值 | 判定 |
|---|---:|---|
| `addons` 现有 VPK 数 | 9（基线 9 个全数还原） | PASS |
| `_old_builds` / `metamod_x64.vdf` / `readme.txt` | 均在 | PASS |
| `addons` 下 `*r638*` 临时文件 | 0 | PASS |
| `cfg` 下 `r638*` 残留 | 0 | PASS |
| `maps` 松散同名 `.bsp` | 0 | PASS |
| `maps` 既有 4 个 island `.nav/.nav01/.txt` | 4 个原样保留 | PASS |
| `left4dead2` 游戏进程 | 0 | PASS |
| Steam `screenshots` 文件数 | 0 | PASS |
| `_r638_work\held_outside_game` 残留 | 0 | PASS |

## 七、边界、试跑归档与证据路径

- 本轮未修改地图、生成器、打包器，未重编 BSP/NAV，未重打六套最终 VPK；验收对象即 R636 终验六包（1,121,879,026 B / 418 条）。
- 取景采用测试瞬移复用既有实拍机位，仅用于挂载与材质渲染验证，不替代正式美术实拍；机位来源：`_r624_work\plans\{island,wheat,maze,metro,bridge,city}_c1.json`。
- 试跑归档（不进入最终统计）：`_r638_work\logs\_attempts_archive\`，含 wheat 首跑原地行走墙角机位、第二跑 F1+F3（F3 在玉米叶内）、误传数组参数空跑，以及 metro 首跑 H3_03 触发换关被截到控制台遮罩的一次；最终证据仅取各 `logs\mount_<type>\` 与 `result_<type>.json`。误参数结果文件归档在 `_r638_work\_invalid_args\`。
- 合并统计：`repo\reports\r638_final_vpk_mount_stats.json`；完整挂载证据：`_r638_work\r638_mount_results.json`；逐类结果 `_r638_work\result_<type>.json`；进度日志 `_r638_work\logs\mount_<type>\mount_progress.log`；12 张最终 JPG 位于 `_r638_work\logs\mount_<type>\`。
- 统计脚本：`_r638_work\make_r638_stats.py`（全中文注释，读取六份结果 + 六包摘要 + 环境快照生成两份 JSON）。
- 信心指数：**9/10**（扣分项：每类只验到 `c1` 挂载与 2 个场景，未逐章完整通关；island/metro 的 c2 仅 island 因换关顺带验证加载，其余 c2/c3 沿用 R635 实机终局结论）。