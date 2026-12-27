# R651 控制台六类新包三关战役完整换关实机验收

- 日期：2026-12-27
- 基线提交：`0482aebdc5a8af375fd705b3f576301bcf9c4604`（R650）
- 结论：**六类六套 R650 fresh VPK 在真实游戏内完成 `c1→c2→c3` 完整换关，6/6 PASS、18/18 章通过、18/18 官方抓图成功；`fatal=0`、`asset_hits=0`、`auth=0`，全部 `quit_f12` 正常退出；测试运行时文件 6/6 字节与 mtime 恢复一致**
- 范围：只验证控制台 R650 新包三关 BSP 载入、换关链路、存活与缺素材扫描；不覆盖感染者寻路/完整对局/终局 `credits`，不推送
- 统计与逐关原始数字：`reports/r651_console_package_campaign_mount_stats.json`（31,957 B，SHA256 `EF6808A30A0DD815A92875C34D685902CACDECD3218E171C6E72CAA89616B3D4`）

## 1. 目标与方法

R650 已逐类验证 `map <type>_c1 coop` 入口可挂载，但尚未验证 R650 新 VPK 内 c2/c3 的 BSP 能否实际载入及换关链路是否可用。本轮用同一批 R650 fresh VPK，在真实游戏里逐类跑完三关：

1. **输入核验**：六套源 VPK 为 `D:\L4D2_Work\_r650_work\out_<type>\<type>_campaign.vpk`，与 `_r650_work\r650_build_manifest.json`（SHA256 `59495CA7C845A7BCC085ED2FE3AC9EB9E606A2E575A4A78087AFDFDCB49DC79C`）及真实游戏 addons 副本三方字节/SHA256 一致。
2. **运行时备份**：启动前保存 6 个游戏运行时文件的原始字节与 mtime（`left4dead2\addonlist.txt`、`demoheader.tmp`、`materials\vgui\logos\custom\04.vmt`、`04.vtf`、`serverconfig.vdf`、`steam_appid.txt`），每类结束用备份恢复。
3. **启动参数**：窗口化 1280×720 无边框、`-novid`，`-insecure +sv_lan 1 -console -game left4dead2 -windowed -w 1280 -h 720 -noborder -novid -condebug -nopause -nocef -nogameoverlay +sv_cheats 1 +cl_drawhud 1 +cl_showpos 1 +r_drawviewmodel 0 +exec <cfg> +map <type>_c1 coop`。
4. **换关按键**：临时 cfg 关闭导演/保不死（`director_stop`、`god 1`），绑定 `F7=sv_lan 1`、`F9=changelevel <type>_c2`、`F10=changelevel <type>_c3`、`F12=quit`；禁止 `setpos`。
5. **逐关判定**：以 `Host_NewGame`/`Host_Changelevel` 与 `Map: <map>` 命中判定 ready；每关确认 `map_ok`、存活（`alive`），调用官方 `tool\capture-game.ps1` 抓 1 张 PNG；扫描 `FATAL`、`Error reading map`、`Unable to load map`、`Host_Error`、`KeyValues Error`、mission missing、缺材质/模型/贴图/声音、`No Steam logon` 等关键词。
6. **环境收尾**：归档测试 addon/cfg/console 后恢复运行时文件，核对测试前后整树快照、残留 cfg/addon/console.log 与进程数。

六类执行顺序：先单跑 `bridge` 试点，随后顺序执行 `maze → metro → island → wheat → highrise`；全程单游戏实例串行，无第二游戏进程。

## 2. 六类三关实机换关结果

| 类型 | VPK 字节 | VPK 条目 | c1 ready s | c1→c2 s | c2→c3 s | 三关合计 s | fatal | asset_hits | auth | 结果 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| bridge | 45,242,571 | 20 | 19.2 | 14.7 | 14.4 | 48.3 | 0 | 0 | 0 | PASS |
| maze | 92,543,230 | 18 | 19.2 | 15.1 | 15.0 | 49.3 | 0 | 0 | 0 | PASS |
| metro | 101,946,121 | 80 | 19.4 | 15.0 | 15.1 | 49.5 | 0 | 0 | 0 | PASS |
| island | 207,280,770 | 62 | 20.4 | 15.9 | 15.9 | 52.2 | 0 | 0 | 0 | PASS |
| wheat | 186,378,351 | 71 | 20.0 | 15.6 | 15.6 | 51.2 | 0 | 0 | 0 | PASS |
| highrise | 345,355,076 | 143 | 21.3 | 17.2 | 17.2 | 55.7 | 0 | 0 | 0 | PASS |
| **合计/均值** | **978,746,119** | **394** | **119.5 / 19.917** | **93.5 / 15.583** | **93.2 / 15.533** | **306.2** | **0** | **0** | **0** | **6/6 PASS** |

- 六类均 `pack_match=true`、`addon_copy_sha_match=true`、`changelevel1_sent=true`、`changelevel1_ok=true`、`changelevel2_sent=true`、`changelevel2_ok=true`、`quit_method=quit_f12`、`runtime_files_restored=true`；`setpos_used=false`。
- 18 章全部 `ready=true`、`map_ok=true`、`alive=true`；总地图 ready 耗时 306.2 s。六套 VPK SHA256：bridge `C4042CFD…F5D5`、maze `982B00ED…476F`、metro `E2FECA38…EAA8`、island `F349E274…1C2A`、wheat `6A610317…B1AD`、highrise `C6BCED99…8881`（完整值见统计 JSON）。

### 2.1 逐关截图与亮度

| 类型 | 章节 | 地图 | ready s | 截图字节 | 亮度 | 尺寸 | 截图文件（`_r651_work\logs\campaign_<type>\`） |
|---|---|---|---:|---:|---:|---|---|
| bridge | c1 | bridge_c1 | 19.2 | 818,562 | 59.69 | 853×480 | `l4d2_20261227_084100_133.png` |
| bridge | c2 | bridge_c2 | 14.7 | 762,740 | 52.64 | 853×480 | `l4d2_20261227_084122_454.png` |
| bridge | c3 | bridge_c3 | 14.4 | 721,721 | 59.25 | 853×480 | `l4d2_20261227_084144_760.png` |
| maze | c1 | maze_c1 | 19.2 | 1,065,150 | 134.00 | 853×480 | `l4d2_20261227_084236_489.png` |
| maze | c2 | maze_c2 | 15.1 | 1,220,170 | 91.91 | 853×480 | `l4d2_20261227_084259_330.png` |
| maze | c3 | maze_c3 | 15.0 | 1,075,263 | 80.93 | 853×480 | `l4d2_20261227_084322_668.png` |
| metro | c1 | metro_c1 | 19.4 | 732,156 | 174.63 | 853×480 | `l4d2_20261227_084353_954.png` |
| metro | c2 | metro_c2 | 15.0 | 808,466 | 157.75 | 853×480 | `l4d2_20261227_084416_614.png` |
| metro | c3 | metro_c3 | 15.1 | 775,471 | 137.68 | 853×480 | `l4d2_20261227_084439_809.png` |
| island | c1 | island_c1 | 20.4 | 848,811 | 118.78 | 853×480 | `l4d2_20261227_084512_321.png` |
| island | c2 | island_c2 | 15.9 | 872,101 | 107.63 | 853×480 | `l4d2_20261227_084536_203.png` |
| island | c3 | island_c3 | 15.9 | 888,350 | 108.52 | 853×480 | `l4d2_20261227_084559_862.png` |
| wheat | c1 | wheat_c1 | 20.0 | 936,375 | 151.44 | 853×480 | `l4d2_20261227_084631_820.png` |
| wheat | c2 | wheat_c2 | 15.6 | 964,880 | 143.55 | 853×480 | `l4d2_20261227_084655_328.png` |
| wheat | c3 | wheat_c3 | 15.6 | 983,458 | 143.87 | 853×480 | `l4d2_20261227_084718_787.png` |
| highrise | c1 | highrise_c1 | 21.3 | 900,773 | 68.93 | 853×480 | `l4d2_20261227_084752_742.png` |
| highrise | c2 | highrise_c2 | 17.2 | 858,129 | 81.56 | 853×480 | `l4d2_20261227_084817_508.png` |
| highrise | c3 | highrise_c3 | 17.2 | 881,243 | 88.83 | 853×480 | `l4d2_20261227_084842_399.png` |
| **合计** | **18 章** | — | **306.2** | **16,113,819** | **52.64–174.63，均 108.98** | **18/18 853×480** | **18/18 exit_code=0** |

### 2.2 主代理逐张目检

18 张官方抓图全部由 `tool\capture-game.ps1` 生成（exit=0、PNG 字节均 >0），并已逐张 `Read` 目检，无紫黑缺材质、全黑或贴图丢失：

- **bridge**：c1 混凝土墙/地面，c2 灰白板墙+方砖地面，c3 深灰混凝土平台，三关场景各不相同。
- **maze**：c1 砖墙+泥地+地面武器，c2 斑驳混凝土柱+苔藓泥地+武器，c3 棕色金属防滑钢板地面+武器；目标 HUD 正常。
- **metro**：c1–c3 均为白色瓷砖墙/灰色线条与石材地面（出生点视角不同），纹理正常无缺材质；c2/c3 画面为贴墙近景。
- **island**：c1 室外村庄街景（天空、树、路灯、砖房、车辆）；c2 木板墙/顶+草皮；c3 木板墙/顶+白色金属护栏，材质与光照正常。
- **wheat**：c1–c3 红砖墙+混凝土/石材地面，砖缝纹理清楚。
- **highrise**：c1 红砖墙+砖砌顶；c2 红砖墙+浅色点缀砖+石材地面+花岗岩台沿；c3 红砖墙+石材/深灰地面。

目检边界：每关只抓 1 张出生点画面，c2/c3 多类（metro/island/wheat/highrise）为贴墙/贴顶近景；可证明该关确实载入且材质可读，不能替代正式包全景美术验收。

## 3. 日志扫描与既有告警披露

- 六类完整 console 归档：`D:\L4D2_Work\_r651_work\logs\campaign_<type>\archive\console.log`，字节数分别为 bridge 11,317、maze 13,467、metro 12,744、island 24,527、wheat 11,238、highrise 12,342（共 85,635 B）。
- 统计 JSON 记录的 `fatal_total=0`、`keyvalues_error_total=0`、`mission_missing_total=0`、`asset_hits_total=0`、`auth_lines_total=0`；18 章逐章扫描同为 0。已确认无 `KeyValues Error`、无 mission 缺名/版本、无 `No Steam logon`/掉线。
- **如实披露（不计入 fatal/asset 命中）**：
  1. `island` console 全文含 **64 行** `CStaticProp::Init:  Map error, static_prop with bogus SOLID_ flag (1)!`（`swamp_rock01.mdl` 22 行、`swamp_rock01_grass.mdl` 15 行、`swamp_rock02.mdl` 14 行、`swamp_rock02_grass.mdl` 13 行）。与 R638 报告已记录的海岛既有模型 SOLID 标志告警一致，非缺材质/缺模型，不影响载入与存活；但说明岛类地图存在既有 `prop_static` 标志质量债，且日志并非“零 error 字样”，应另行修复/审计。
  2. 六类均有既有良性行：缺 `marlett.ttf`/Linux 字体提示、`Map <map> missing stringtable dictionary, don't ship this way!!!`、`Unable to access ChromeHTMLController`、`Invalid counterterrorist spawnpoint` 等；Metamod 插件签名/无 NAV 提示为既知非致命行。

## 4. 真实游戏恢复与环境快照

| 项目 | 启动前 | 测试后（原始） | 处理与最终结果 |
|---|---:|---:|---|
| 文件总数 | 84,441 | 84,441 | 0 新增 / 0 删除 |
| 整树快照 SHA256 | `BE443F91A9DFB16C01590C0F505B3664DEECB5413771E9706395871603E0A280` | `B8FDE0742D7FC7D9404409F45752F1B5DADA34F365AEC5EA65FC4920E825F317` | 见下 |
| 逐行差异 | — | 仅 2 个文件 mtime 不同 | `left4dead2\stats.txt`（0 B，mtime ticks `639327519710016796→639339293240466687`）；`left4dead2\voice_ban.dt`（4 B，ticks `639327519707747730→639339293237893003`） |
| 按 before ticks 还原两文件 UTC mtime 后重拍 | 84,441 | 84,441 | SHA256 恢复为 `BE443F91A9DFB16C01590C0F505B3664DEECB5413771E9706395871603E0A280`，逐字节快照与 before 完全相同 |

- 原始测试后快照保留为 `_r651_work\real_game_snapshot_after_raw.txt`（SHA `B8FDE074…F317`）及 `snapshot_after_meta_r651_raw.json`，未覆盖；最终快照为 `real_game_snapshot_after.txt`。
- **恢复边界**：`stats.txt` 为 0 B 空文件，内容必然未变；`voice_ban.dt` 大小保持 4 B、测试后字节为 `01-00-00-00`，但启动前只记录字节数与 mtime、未记录内容哈希，不能证明内容字节级未变。上述两文件仅按 before 快照还原 mtime；因此最终整树快照虽与 before 一致，不能宣称所有文件内容均有原始哈希证明。
- **6 个运行时备份文件复核**：`runtime_check.all_byte_match=true`、`all_mtime_match=true`。文件大小/SHA256：`addonlist.txt` 44 B `1FE1965D…53EB`；`demoheader.tmp` 0 B `E3B0C442…B855`；`04.vmt` 126 B `77F00EE9…B1B4`；`04.vtf` 522,304 B `49EA7466…99CF`；`serverconfig.vdf` 45 B `D82CA0C5…2B3D`；`steam_appid.txt` 5 B `1463F994…5324`。
- **残留检查**：`r651_*` addon/cfg 0，`left4dead2\console.log` 不存在，编译/游戏/vpk 进程 0；真实游戏 addons 根恢复为原 11 文件（含 6 个 `all15_*` VPK、`metamod_x64.vdf`、`overgrowth_assets.vpk`、`readme.txt`、`zz_theme_sky.vpk`、`zzz_wheat_tone.vpk`），`_old_builds` 仍存在。测试 addon/cfg/console 均归档在 `_r651_work\logs\campaign_<type>\archive\`。
- 本轮新增 18 张 PNG 均在 `_r651_work\logs\campaign_*`（16,113,819 B）。往轮遗留 `_r6*` 活动目录图片存量为 5,264 张（`_r631_work` 2,433、`_r627_work` 767 等，多为既有报告证据），本轮未删除/未迁移，需后续单独盘点并按上限治理。

## 5. 边界与未覆盖项

1. R650 六套新 VPK 均无 NAV（`nav_entries=0`）；本轮只覆盖三关入口/换关/载入/存活/缺素材扫描，不覆盖感染者寻路、完整对局、终局 `credits`。
2. 每关仅 1 张出生点抓图，且 c2/c3 多为近景墙面，不能替代 R638 正式包全景美术/光照/通道验收；本轮不判断 c2/c3 全图可玩性。
3. 控制台 `-Type` 六类为 bridge/maze/metro/island/wheat/highrise；`city` 是 highrise 对应主题，`cruise`/`skyisle` 实验分支未在本轮实跑。
4. `island` 的 64 行 `bogus SOLID_ flag` 为既有地图模型告警，未在本轮修改源 VMF/BSP；建议后续离线审计 4 个 `swamp_rock` 模型 `prop_static` 配置。
5. R644–R651 八项均仅本地提交、不推送；当前 2026-12-27 上午不在 12:00–24:00 授权窗口。窗口内统一 `git push origin main` 并用 `git ls-remote origin refs/heads/main` 核验成功后才把 QUEUE 对应项改 DONE。

## 6. 验证来源

| 证据 | 路径 | SHA256 |
|---|---|---|
| 统计 JSON（逐类/逐章数字来源） | `D:\L4D2_Work\repo\reports\r651_console_package_campaign_mount_stats.json`（31,957 B） | `EF6808A30A0DD815A92875C34D685902CACDECD3218E171C6E72CAA89616B3D4` |
| 六类合并结果 | `D:\L4D2_Work\_r651_work\r651_campaign_results.json`（18,900 B） | `FD032BED96E3CFCD959322B63F346F2C94080F6D24D050E129077E3EA1C1A835` |
| 逐类原始结果 | `D:\L4D2_Work\_r651_work\result_<type>.json`（6 份） | 逐章 ready/耗时/截图/扫描见统计 JSON `per_type[]` |
| 换关测试脚本 | `D:\L4D2_Work\_r651_work\run_campaign_r651.ps1`（29,066 B） | `E64BD14A40595258603923D4A2F1710B0448686EE7AC69392097CA5DD3729974` |
| 统计汇总脚本 | `D:\L4D2_Work\_r651_work\build_stats_r651.py`（14,042 B） | `3C7E31D692A9955436CCA82B085987549F89175BD6F617D562783161B5C36327` |
| 快照脚本 | `D:\L4D2_Work\_r651_work\snapshot_r651.ps1`（1,665 B） | `ABA2BB45CCE0DB22B987ACB74168B030D4572DD5E26587CDF26E43972124FCD3` |
| 运行时备份元数据 | `D:\L4D2_Work\_r651_work\runtime_backup_meta.json`（1,411 B） | `1FFAEDC65DC395E42D17C0C6AE77D94E3E48378A7C8ED1D3187FD81A6F9A2A98` |
| 测试前快照 | `D:\L4D2_Work\_r651_work\real_game_snapshot_before.txt`（7,080,874 B） | `BE443F91A9DFB16C01590C0F505B3664DEECB5413771E9706395871603E0A280` |
| 测试后原始快照 | `D:\L4D2_Work\_r651_work\real_game_snapshot_after_raw.txt`（7,080,874 B） | `B8FDE0742D7FC7D9404409F45752F1B5DADA34F365AEC5EA65FC4920E825F317` |
| 恢复后最终快照 | `D:\L4D2_Work\_r651_work\real_game_snapshot_after.txt`（7,080,874 B） | `BE443F91A9DFB16C01590C0F505B3664DEECB5413771E9706395871603E0A280` |
| 官方抓图 18 张 | `D:\L4D2_Work\_r651_work\logs\campaign_<type>\l4d2_20261227_08*.png` | 逐张文件名/字节/亮度见统计 JSON `chapters[]` |
| 六类 console 归档 | `D:\L4D2_Work\_r651_work\logs\campaign_<type>\archive\console.log` | 逐类字节数见第 3 节 |

说明：本报告全部耗时、字节、条目、亮度、文件数与哈希均由 `_r651_work\build_stats_r651.py` 读取落盘结果和快照自动汇总，无手填估算；统计脚本在提交前运行，`base_commit` 取运行当时 HEAD `0482aeb`。

## 7. 信心指数

**9.2 / 10**。扣分点：① 每关仅 1 张出生点截图且 c2/c3 多为贴墙近景，无法替代全图视觉/可玩性验收；② `island` 存在 64 行既有 `bogus SOLID_ flag` 地图告警未清理；③ `voice_ban.dt` 启动前未留内容哈希，仅按原始 mtime/size 还原，整树快照一致但该文件内容未做字节级前后证明；④ fresh VPK 无 NAV，未覆盖感染者寻路与完整对局。核心换关链路、18/18 章载入、零 fatal/缺素材/掉线与恢复证据完整。