# R652 清除海岛岩壁露头非法 `solid "1"` 告警并重建三关实机验收

- 日期：2026-12-27
- 基线提交：`d77b7a80ba5c61af620ca949a0066daf01319370`（R651）
- 结论：**已定位并修复 `island_rock_outcrop` 静态道具的非法 `solid "1"` 枚举（`tool/coord2map.mjs` 唯一一处改为 `solid "2"`）；重建海岛三关 VPK 后，文件级验收 PASS，真实游戏 `island_c1→island_c2→island_c3` 三关换关实机 PASS，`bogus SOLID_ flag` 从 R651 的 64 行降为 0 行，`fatal=0`、`asset_hits=0`、`auth=0`、`bogus=0`，3/3 官方抓图成功并逐张目检无紫黑缺材质，8/8 运行时文件按原始字节和 mtime 恢复一致，测试前后整树快照逐字节相同**
- 范围：清除 R651 实机验收披露的海岛 `prop_static` SOLID 标志质量债并回归海岛三关；不覆盖感染者寻路/完整对局/终局 `credits`，不重建其他五类包
- 统计与逐关原始数字：`reports/r652_island_static_solid_fix_stats.json`（21,426 B，SHA256 `80C9272A0C441118544CE703525C135B4341BF8530C8CC104A2A5C6CD1171440`）

## 1. 问题根因与代码修复

R651 真实游戏验收归档 `D:\L4D2_Work\_r651_work\logs\campaign_island\archive\console.log`（24,527 B、367 行）全文含 **64 行**：

`CStaticProp::Init:  Map error, static_prop with bogus SOLID_ flag (1)!`

按括号内模型统计：`swamp_rock01.mdl` 22 行、`swamp_rock01_grass.mdl` 15 行、`swamp_rock02.mdl` 14 行、`swamp_rock02_grass.mdl` 13 行，合计 64 行。

与 R650 海岛 VMF 逐实体核对，64 这个数字与生成器产物精确对应：

| 地图 | `island_rock_outcrop`（岩壁露头） | 露头 `solid "1"` | 露头 `solid "2"` | 海蚀柱（`solid "2"`） |
|---|---:|---:|---:|---:|
| island_c1 | 0 | 0 | 0 | 8 |
| island_c2 | 28 | 28 | 0 | 13 |
| island_c3 | 36 | 36 | 0 | 2 |
| **合计** | **64** | **64** | **0** | **23** |

- 问题位于 `D:\L4D2_Work\repo\tool\coord2map.mjs` 的 `if (opt.island)` 海岛分支、`island_rock_outcrop` 的 `prop_static` 实体：旧值 `solid: "1"` 非法。同图海蚀柱使用 `solid "2"` 且 R651 console 0 告警，故将岩壁露头也统一为合法值 `"2"`（包围盒阻挡），并补 3 行中文注释说明合法枚举 0/2/6 与 R651 64 行背景。
- 改动为唯一一处命中，`git diff --numstat` 为 `4 1 tool/coord2map.mjs`（+4/-1，含注释）；`node --check tool/coord2map.mjs` 退出码 0。
- 该文件历史存储为 CRLF；默认 `git diff --check` 会把 CRLF 判尾随空白，使用 `git -C repo -c core.whitespace=cr-at-eol diff --check` 退出码 0，未改变仓库换行配置。

## 2. 隔离重建与文件级验收

- 在 `_r652_work\iso_game`（从 `_r643_work\compilegame_clean` 复制 146 文件 + 真实 `bin\vpk.exe`，共 147 文件）隔离环境中，使用 `tool\build_type_campaign.ps1 -Type island -Name island -Center 22.8170,108.3665 -OutDir D:\L4D2_Work\_r652_work\out_island -GameDir ...\iso_game -Compile -Package -Weather auto -TimeOfDay auto` 重建海岛三关。
- 构建命令退出码 0；构建日志 `_r652_work\logs\build_island.out.log` 30,484 B（文件时间戳跨度 113.045 s）、`build_island.err.log` 0 B；日志尾部明确三关 `OK` 且战役包 207,280,770 B（未含 nav）。
- 主仓库未跟踪报告 `reports\r148_campaign_island.json` 被构建脚本按既有行为更新并指向本次 VPK；该文件不是本轮新增交付，未跟踪且不提交。

### 2.1 修复前后 VMF 逐行对照（`_r652_work\verify_r652.py`，PASS、errors=0）

| 地图 | VMF 行数 | VMF 差异行 | 差异内容 | 露头 solid 1→2 | 海蚀柱 solid2 | 新 BSP 字节 | 新 BSP SHA256（前 16 位） |
|---|---:|---:|---|---:|---:|---:|---|
| island_c1 | 281,058 | 0 | VMF 与 R650 完全同 SHA | 0→0 | 8 | 22,602,200 | `B82088D730F45278` |
| island_c2 | 293,847 | 28 | 全部 `"solid" "1"`→`"solid" "2"` | 28→0 遗留 | 13 | 23,228,876 | `BB6D0CD2B42F568B` |
| island_c3 | 280,394 | 36 | 全部 `"solid" "1"`→`"solid" "2"` | 36→0 遗留 | 2 | 21,616,564 | `85207A7CE0DE397D` |

- 三关新 VMF 中 `island_rock_outcrop` 全部为 `solid "2"`、`swamp_rock_solid_1=0`；c2/c3 差异行数恰好分别等于 28/36 个露头，未改动其他实体/刷子行；c1 无露头，VMF SHA256 与 R650 相同（`180D41AF16A46706713F05FFB18ABFACC8C8B4E1360E8DB77198B13921E69978`）。
- c2 新 VMF SHA256 `1200FAA36275393739C5ECFB63329866CDD6790CEBE06DF3F9BA46D2BF65D2EF`；c3 新 VMF SHA256 `C154047966ACF95840E9C105A7CB1AEB6FD051F50F0CA5F1632899C2A8B6AC31`。完整旧/新 SHA 见统计 JSON `vmf_repair[]`。
- c1 VMF 逐字节相同但重编译后 BSP 字节/哈希变化（`22,602,200 B`，新 SHA `B82088D730F45278570087E59E543153F620EB7631C3A3DEB05AB0C1522F929C`）；本轮不对编译器产物做“字节级可复现”断言，验收以 VMF 只改 64 实体、新 BSP 正常编译且实机零 bogus 为准。

### 2.2 新 VPK 闭包核验

- 新包 `_r652_work\out_island\island_campaign.vpk`：**207,280,770 B**、62 条目、`nav_entries=0`、SHA256 `17A43941472E157EFA949F61B21299B50C6F624BC1BF55C79E2F9177938CBD5D`；`_r652_work\r652_build_manifest.json` 记录同字节/同 SHA/同条目数，供实机脚本三方核对。
- 用 srctools 打开新 VPK 比对：包内 `maps/island_c1.bsp`、`maps/island_c2.bsp`、`maps/island_c3.bsp` 均与本轮输出 BSP 字节一致；`missions/island.txt`（1,457 B、无 BOM、SHA `F6D0C6C7AA8B416A3E12C62F451D443E43401096B995A9EE8458BE29BE022143`）与 `addoninfo.txt`（114 B、无 BOM、SHA `125290F2D43643D6CFD143B6B899E6755038E582CCFA4976738EA7EFE93DA9F3`）结构正常。
- 仓库 `reports\r148_campaign_island.json` 的 package=true、compile=true，`campaign_vpk` 指向本轮新包且 `campaign_vpk_size=207280770` 与清单一致。

## 3. 真实游戏三关换关实机验收

- 测试脚本 `_r652_work\run_campaign_r652.ps1` 继承 R651 流程：单游戏实例、窗口化无边框、`-novid`、`-insecure +sv_lan 1`、`-condebug`、`+sv_cheats 1 +cl_showpos 1`；F7 设 `sv_lan 1`、F9/F10 发 `changelevel`、F12 退出；仅键盘事件与自然鼠标移动，`setpos_used=false`；抓图统一调用官方 `tool\capture-game.ps1`。
- 启动前先核对测试前 `left4dead2\console.log` 不存在（无历史报错可混入），游戏/编译/VPK 进程数 0，真实 addons 根 11 个原文件；脚本核对新 VPK 链后安装为 `island_r652_fresh.vpk`，真实副本 SHA256 与源包一致（`addon_copy_sha_match=true`），并先备份 8 个游戏运行时文件。
- 结果 `_r652_work\r652_campaign_results.json`：`pack_match=true`、`addon_copy_sha_match=true`、`changelevel1_ok=true`、`changelevel2_ok=true`、`quit_method=quit_f12`、`runtime_files_restored=true`、`pass=true`。

| 章节 | 地图 | 进入方式 | ready 耗时 s | server 序号 | ready / map_ok / alive | 官方抓图文件（`_r652_work\logs\campaign_island\`） | 截图字节 | 亮度 | 尺寸 |
|---|---|---|---:|---:|---|---|---:|---:|---|
| c1 | island_c1 | `+map island_c1 coop` | 22.1 | 1 | true / true / true | `l4d2_20261227_134459_223.png` | 888,384 | 105.92 | 853×480 |
| c2 | island_c2 | F9 `changelevel island_c2` | 16.0 | 2 | true / true / true | `l4d2_20261227_134522_973.png` | 879,400 | 110.71 | 853×480 |
| c3 | island_c3 | F10 `changelevel island_c3` | 16.1 | 3 | true / true / true | `l4d2_20261227_134546_657.png` | 889,546 | 109.27 | 853×480 |
| **合计/均值** | **3 关** | — | **54.2** | — | **3/3 全 true** | **3/3 exit_code=0** | **2,657,330** | **105.92–110.71，均 108.63** | **3/3 853×480** |

### 3.1 主代理逐张目检

三张官方抓图均已用 `Read` 逐张目检，均无全黑、紫黑缺材质或贴图丢失：

- **island_c1**：室外海岛村庄景观，前景木平台与草坡、灌木/棕榈/绿树、远处房屋与天空，光照与材质正常。
- **island_c2**：木纹墙/顶近景、下方草皮与左侧木结构可读，材质正常；机位较贴墙。
- **island_c3**：木纹墙/顶近景、下方草皮与白色金属护栏可读，材质正常；机位较贴墙。

目检边界：与 R651 相同，每关仅 1 张出生点画面，c2/c3 是贴墙/贴顶近景，只能证明三关真实载入、存活与材质可读，不能替代全图美术/光照验收，也未以主观走位验证新增 `solid "2"` 包围盒碰撞手感。

## 4. `bogus SOLID_ flag` 前后对照与日志扫描

| 指标 | R651 旧岛包实机归档 | R652 新岛包实机归档 | 变化 |
|---|---:|---:|---:|
| console 字节 | 24,527 | 16,946 | -7,581 |
| console 行数 | 367 | 299 | -68 |
| `bogus SOLID_ flag` 行数 | **64** | **0** | **-64（清零）** |
| `FATAL ERROR`/`ED_Alloc`/模型加载错误扫描行 | 0 | 0 | 0 |
| `No Steam logon`/鉴权错误扫描行 | 0 | 0 | 0 |
| 地图章程序列 | island_c1 / c2 / c3 | island_c1 / c2 / c3 | 一致 |

- 新 console 归档：`_r652_work\logs\campaign_island\archive\console.log`，16,946 B、299 行、SHA256 `9F60EA93428718A2752FD676534404AC952D02C32C8BEBA10602FF663CF82B09`。其中含 1 个 `---- Host_NewGame ----` 换关标记、1 条 `Host_NewGame on map island_c1`、2 个 `---- Host_Changelevel ----` 标记，`Map:` 输出依次为 `island_c1`、`island_c2`、`island_c3`。
- 结果 JSON 中 `fatal_lines=[]`、`asset_hits=[]`、`auth_lines=[]`、`bogus_solid_lines=[]`；三章逐章 `scan_after` 的 fatal/assets/auth/bogus 计数均为 0；`keyvalues_error_total=0`、`mission_missing_total=0`。
- 如实披露：结果仍记录 60 条既有良性告警行（`benign_warn_lines`，如 `Invalid counterterrorist spawnpoint` 等）与 Metamod 签名提示，与 R651 既有非致命行同源，不计入 fatal/缺素材，也不是本轮引入；本轮修复目标仅针对 64 行 `bogus SOLID_ flag`。

## 5. 真实游戏恢复与环境快照

| 项目 | 启动前 | 测试后 | 判定 |
|---|---:|---:|---|
| 文件数 | 84,441 | 84,441 | 0 新增 / 0 删除 |
| 整树快照 SHA256 | `CF86970FA30BAB1FC20CB4752AE7A3D221ECF3818E6FC0611F265E4C0DE3E327` | `CF86970FA30BAB1FC20CB4752AE7A3D221ECF3818E6FC0611F265E4C0DE3E327` | 完全相同 |
| 快照文件字节 | 7,080,874 | 7,080,874 | 逐字节相同（`identical_bytes=true`） |
| 逐行差异 | — | 0 | `only_before=[]`、`only_after=[]`、`changed=[]` |
| 项目进程数 | 0 | 0 | 无残留 |

- **快照口径披露**：`_r652_work\snapshot_r652.ps1` 元数据中遗留了 `r651_final_snapshot_sha=BE443F91…F317` 参考字段；它不作为本轮基线。本轮测试前现场重拍 before 为 `CF86970…E327`，测试后 after 为同一 SHA，两者逐字节一致。前述 R651 报告最终快照 `BE443…` 与本轮 before 的文件行集合差为 0（仅工具序列化行序不同）；但本报告所有恢复判断只基于本轮 before/after 实拍值。
- **8 个运行时文件备份/恢复复核**（`runtime_backup_meta.json` 1,931 B、SHA `BA3C2026E31922A25DA881CBB90A938CB8F79BACC11976609FEEB9B2EA9AEC9A`；当前真实游戏文件均 `byte_match=true`、`mtime_match=true`，8/8）：

| 相对游戏根路径 | 字节 | 备份 SHA256（前 16 位） | 恢复一致 |
|---|---:|---|---|
| `left4dead2\addonlist.txt` | 44 | `1FE1965D028B5F7D` | 是 |
| `left4dead2\demoheader.tmp` | 0 | `E3B0C44298FC1C14` | 是 |
| `left4dead2\materials\vgui\logos\custom\04.vmt` | 126 | `77F00EE98AA4396C` | 是 |
| `left4dead2\materials\vgui\logos\custom\04.vtf` | 522,304 | `49EA7466C2477DA7` | 是 |
| `left4dead2\serverconfig.vdf` | 45 | `D82CA0C5EF705E3B` | 是 |
| `steam_appid.txt` | 5 | `1463F994F02176B9` | 是 |
| `left4dead2\voice_ban.dt` | 4 | `67ABDD721024F0FF` | 是 |
| `left4dead2\stats.txt` | 0 | `E3B0C44298FC1C14` | 是 |

- 本轮补齐 R651 披露的 `voice_ban.dt` 内容哈希缺口：启动前已把其 4 B 原始字节与 mtime 与其余 7 个运行时文件一并备份，测试后 SHA256 仍为 `67ABDD721024F0FF4E0B3F4C2FC13BC5BAD42D0B7851D456D88D203D15AAA450`、mtime ticks 仍为 `639327519707747730`；`stats.txt` 0 B 且 mtime 恢复一致。两者均已在运行时恢复阶段写回，不再需要仅靠“补 mtime”解释快照一致。
- **残留检查**：真实 addons 根恢复为原 11 文件（`all15_cruise_r472v_campaign.vpk`、`all15_highrise_r423h_campaign.vpk`、`all15_island_r429i_campaign.vpk`、`all15_metro_r426m_campaign.vpk`、`all15_skyisle_r354full_campaign.vpk`、`all15_wheat_r425w_campaign.vpk`、`metamod_x64.vdf`、`overgrowth_assets.vpk`、`readme.txt`、`zz_theme_sky.vpk`、`zzz_wheat_tone.vpk`）；无 `*_r652_fresh.vpk`，无 `r652_*` cfg，真实 `left4dead2\console.log` 不存在，`_old_builds` 仍存在，编译/游戏/VPK 进程 0；`_r652_work\held_outside_game` 仅保留空目录、残留文件数 0。
- 测试 addon、临时 cfg、console 均已归档在 `_r652_work\logs\campaign_island\archive\`：`island_r652_fresh.vpk`（207,280,770 B）、`r652_island_campaign.cfg`（206 B）、`console.log`（16,946 B）。本轮 3 张 PNG 均在 `_r652_work\logs\campaign_island\`（合计 2,657,330 B）。

## 6. 边界与未覆盖项

1. 本轮只重跑 `island` 一类；`bridge`/`maze`/`metro`/`wheat`/`highrise` 保持 R651 已验证包不动。代码修改仅在 `if (opt.island)` 海岛岩壁露头生成分支，不改变其他五类代码路径。
2. 新海岛 VPK 仍无 NAV（`nav_entries=0`），本轮不覆盖感染者寻路、完整对局与终局 `credits`。
3. 每关仅 1 张出生点抓图，c2/c3 为贴墙近景；未用步行走位验证新增 `solid "2"` 包围盒对穿行/碰撞的实际体验，只验证引擎接受该合法值、告警清零、三关成功载入换关且存活。
4. 海岛 c1 VMF 与 R650 字节相同而重编译 BSP 变化，本轮不宣称 BSP 编译产物可复现；交付断言限定为 VMF 差异仅 64 行 `solid`、vpk 内 BSP 与构建输出一致、实机零 bogus。
5. 6 个未跟踪 `reports\r148_campaign_{bridge,city,island,maze,metro,wheat}.json` 中，`r148_campaign_island.json` 被本次构建覆盖，仍为未跟踪、不提交；其余 5 个亦不动。
6. 往轮质量债不变：往轮活动图片约 5,264 张未清、fresh VPK 无 NAV、R651 c2/c3 近景，以及 R634 历史 BLOCKED 已由 R635 绕过；未在本轮扩大范围处理。

## 7. 验证来源

| 证据 | 路径 | 大小 / SHA256 |
|---|---|---|
| 统计 JSON（本报告数字主来源） | `D:\L4D2_Work\repo\reports\r652_island_static_solid_fix_stats.json` | 21,426 B / `80C9272A0C441118544CE703525C135B4341BF8530C8CC104A2A5C6CD1171440` |
| 实机原始结果 | `D:\L4D2_Work\_r652_work\r652_campaign_results.json` | 34,372 B / `18D15CB1D24E1A1ACB51A0E601F8FD6179F3A379E7C4739F4DC2A440B6AAD1AB` |
| 文件级验收 JSON | `D:\L4D2_Work\_r652_work\r652_verify.json` | 7,006 B / `56347B9F5DFFFD04BD13714F7BD79E7EC169A9086C6A1419256CF1D65F23DF30` |
| 构建清单 | `D:\L4D2_Work\_r652_work\r652_build_manifest.json` | 717 B / `2D175574BC744B170D8542D10792AC71202C0459F413B4BFA03039B88C266000` |
| 运行时备份元数据 | `D:\L4D2_Work\_r652_work\runtime_backup_meta.json` | 1,931 B / `BA3C2026E31922A25DA881CBB90A938CB8F79BACC11976609FEEB9B2EA9AEC9A` |
| 测试前整树快照 | `D:\L4D2_Work\_r652_work\real_game_snapshot_before.txt` | 7,080,874 B / `CF86970FA30BAB1FC20CB4752AE7A3D221ECF3818E6FC0611F265E4C0DE3E327` |
| 测试后整树快照 | `D:\L4D2_Work\_r652_work\real_game_snapshot_after.txt` | 7,080,874 B / `CF86970FA30BAB1FC20CB4752AE7A3D221ECF3818E6FC0611F265E4C0DE3E327` |
| R652 实机 console 归档 | `D:\L4D2_Work\_r652_work\logs\campaign_island\archive\console.log` | 16,946 B / `9F60EA93428718A2752FD676534404AC952D02C32C8BEBA10602FF663CF82B09` |
| R651 旧 console 对照 | `D:\L4D2_Work\_r651_work\logs\campaign_island\archive\console.log` | 24,527 B / `EC4CC3882A96C2A0D81164AC5DBCADF65AD8FC7E0322106B1F85BE01E8CD7702` |
| 隔离构建 stdout | `D:\L4D2_Work\_r652_work\logs\build_island.out.log` | 30,484 B / `9569C8087F2066C1AC81C75CA10CA945AAC1F330FDE67A927B9826EFC3C44B8A` |
| 隔离构建 stderr | `D:\L4D2_Work\_r652_work\logs\build_island.err.log` | 0 B / `E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855` |
| 实机换关脚本 | `D:\L4D2_Work\_r652_work\run_campaign_r652.ps1` | 29,564 B / `8A292951D928F2664BB2D642F838A3C04631C307C6849E92C86A401D8616003E` |
| 快照脚本 | `D:\L4D2_Work\_r652_work\snapshot_r652.ps1` | 1,672 B / `26658CF17E27C093896D1D7A94C967152380A894AF775484335688C9AC347CD9` |
| 统计脚本（中文注释） | `D:\L4D2_Work\_r652_work\build_stats_r652.py` | 19,090 B / `FB908BD3184807A8D5C0BB6557350D5163EC8FF816E8C141C73C2B626221AF45` |
| island_c1 抓图 | `D:\L4D2_Work\_r652_work\logs\campaign_island\l4d2_20261227_134459_223.png` | 888,384 B / `B599E842E8A8BDA7F19C3EE4F94BACF36D32B3C1E7DC3375BEECA4EE497080F7` |
| island_c2 抓图 | `D:\L4D2_Work\_r652_work\logs\campaign_island\l4d2_20261227_134522_973.png` | 879,400 B / `D448124D590086BDCBB578883B30922DFEB7CDE0439E2922F7E1837A70E042BE` |
| island_c3 抓图 | `D:\L4D2_Work\_r652_work\logs\campaign_island\l4d2_20261227_134546_657.png` | 889,546 B / `A02CAEEF91D828A32C187B79CCE32FB396EBEC7F2FB2D17306D62477D2C549E8` |
| 代码修复文件（未提交前工作区） | `D:\L4D2_Work\repo\tool\coord2map.mjs` | 完整哈希与 diff 行引用见统计 JSON `code_fix` |

说明：报告中的字节、条目、耗时、亮度、行数、模型分布、快照差异与恢复判定均由 `_r652_work\build_stats_r652.py` 读取本轮落盘文件自动计算；目检结论为三张官方截图逐张 `Read` 的主代理观察。统计 JSON 中 `evidence_files` 同步保存上述关键证据当前大小与哈希。

## 8. 信心指数

**9.2 / 10**。扣分点：① 每关仅 1 张出生点截图，c2/c3 为贴墙近景，不能替代全图美术/光照与完整对局；② fresh VPK 无 NAV，未覆盖感染者寻路与终局；③ 新增 `solid "2"` 包围盒碰撞仅在引擎告警清零与三关存活层面验证，未做主观走位碰撞验收；④ c1 VMF 字节不变但 BSP 重编译变化，未主张编译产物字节可复现。核心结论“64 行非法 SOLID 告警清零、三关实机通过、8/8 运行时恢复、前后快照一致”均有原始落盘证据与哈希支撑。