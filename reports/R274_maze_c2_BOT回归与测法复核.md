# R274 maze_c2 BOT 0/3 重审与 CommandABot 导航回归

日期：2026-12-02 11:33–11:46（Asia/Shanghai）
目标：`maze_c2` 中央庭院 U 台坡道；按 R273 的 `IsPlayerABot` 修正重审 V5 的 0/3，不改正式几何、不编译。

## 结论

- 正式 `maze_c2` VMF/BSP/NAV 一字节未改，未编译，未改 VPK；本轮只做临时探针与 BOT 测法复核。
- 第一次临时回归 `R274_ATTEMPT1` 的 3 个目标 BOT 仍 0/3，但测试器没有发 `CommandABot`，且本地玩家开局是旁观者，BOT 没有真人队长；这不能作为“坡道几何失败”的证据。
- 第二次 `R274_ATTEMPT2` 保留同一 BSP/NAV，只把 3 个目标 BOT 显式 `CommandABot` 到 U 台。结果 `pass=true`、`test_valid=true`、`bot_pass=true`、`bots_reached_deck=3`。
- 3 个目标 BOT 全部经过 area `865` / `406`，最终到 `z32.0313` 的台面；末点分别为 `(1899.48,1715.37,32.0313)`、`(1936.17,1719.43,32.0313)`、`(1906.48,1683.19,32.0313)`，各 49 个采样。
- 因此 `maze_c2` 的旧 V5 0/3 先判为“测法缺陷（无真人队长/无显式 BOT 命令）”，不再把它当成“坡道缺失”证据；这不等于完整人类带队、战斗、换关流程通过。

## 正式基线

- VMF：`1,832,851 B / 4F96AE53557909279EEFE0159DC5C0C960F52BE30BFC6383D0A25EA77F1D0558`
- BSP：`14,465,951 B / 587656D76006C1469E74840529BC04FDB6E4B3B66E9F4EB579F4B2307324F836`
- NAV：`204,973 B / 34F3238E50B1B539C1C1CF27F4DF1AAF07B8E14D09B35FF14657538934B607BE`
- 工程与游戏 BSP、NAV 同哈希；正式 NAV 头 `bsp_size=14,465,951`；本轮 `formal_unchanged=true`。
- 出生点只读审计：`info_player_start` 位于 `(1920,-200,32)`，落在 `maze_hint_trig` 的 `trigger_multiple` 包围盒内；该 volume 是触发器而非实体 brush，不能据此断定出生点被墙体封住。审计见 `reports/r274_spawn_audit.json`。

## 测法结果

| 版本 | 关键条件 | 结果 | 判定 |
|---|---|---|---|
| R274 attempt 1 | 只修 `IsPlayerABot`；未发 `CommandABot`；本地玩家开局旁观者 | 3 个目标 BOT 0/3，全部 `z0.03125` | 无效地图证据；只证明“没有真人队长/显式命令”时 BOT 不自行上台 |
| R274 attempt 2 | 同一探针；等 3 个 BOT 登记后，对 idx 0/1/2 发 `CommandABot` 到 U 台南横台 | 3/3 到 `z32.0313`；`pass=true` | 有效导航探针；坡道 NAV/几何在本探针条件下可走 |

### 第一次为什么不算 0/3

- `R274_HOST_DECISION` 首次记录出现 `lsh_bot=true human=false host_bot=true`；随后主机变为 `lsh_bot=false human=true host_bot=false`。
- `R274_HOST_CONTEXT` 首次为 `host_in_survivors=false survivors=0`，最后一次为 `host_in_survivors=true survivors=5`：本地玩家开局短暂旁观，随后进入幸存者数组；BOT 没有显式 `CommandABot` 时仍留在地面。
- 第一次的 3 个目标 BOT 末点均在 `z0.03125`，没有任何 area `865/406` 记录；它不能解释为坡道不可走，因为测试器没有给 BOT 下达“上台”命令。
- 相关文件已保留：`reports/r274_attempt1_bot_audit.json`、`r274_attempt1_console.log`、`r274_attempt1_ground.png`。

### 第二次有效回归

- `R274_HOST_DECISION lsh_bot=false human=true host_bot=false`
- `R274_HOST_CONTEXT host_in_survivors=true survivors=5`
- `R274_BOT_CMD idx=0 ok=true`、`idx=1 ok=true`、`idx=2 ok=true`
- `target_bot_identity_ok=true`，3 个目标 BOT 都是 `bot=true`；第 4 个引擎补位 BOT 不计入判定。
- `bots_reached_deck=3`；`max_z=32.0313`；3 个目标均 `entered_ramp_area=true`、`reached_deck_area=true`。
- NAV 路径：`ground_center_to_deck count=3`、`ground_bot0_to_deck count=4`、`ground_bot1_to_deck count=3`、`ground_bot2_to_deck count=4`、`ground_center_to_ramp_low count=1`。
- `console_bad_pre=[]`、`console_bad_post=[]`；噪声为 `Invalid counterterrorist spawnpoint` 7 条、`Unable to access ChromeHTMLController` 17/19 条，均非 FATAL/LEAK。
- `wrong_map=false`、`host_changelevel_count=0`、`credits_count=0`、`boss_tank_count=0`；`changelevel_disabled=true`。

## 截图与限制

- 1280×720 实拍 `reports/R274_maze_c2_bot_deck_b_v5.png` 可见 3 名 BOT 已站在 U 台；`R274_maze_c2_bot_deck_c_v5.png` 为第二机位。
- 截图仍带“按住以扮演 Nick”的接管提示；`ai_control_ok=false` 只说明本轮没有“地面阶段/真人带队”样本，不是 BOT 冻结。
- 本轮只证明临时探针上的 `CommandABot` 导航可走；未做正式 BSP 编译、正式 smoke、战斗、换关或人类接管操作。不能把它写成“maze_c2 正常人类流程已验收”。

## 探针与正式隔离

- 临时探针 BSP：`14,292,346 B / FC2C49A0CDC72465E8423F4028F141BF6FCC27D3944DB9ADE530E6AB6372FEDD`；实体 `638 -> 639`（追加 `logic_script` `r274_bot_probe_v5`），DCT `1,492,171 B`。
- 临时探针 NAV：`204,973 B / 656CC66A01E9795CB42B1B482DED1A747C16E6FE32CEA2786941D9A07046006D`；头 `bsp_size=14,292,346`；与正式 NAV 仅偏移 `12,13,14` 三字节不同，`only_header_changed=true`。
- 临时探针已归档到 `D:\L4D2_Work\r274_probe_archive_20261202-114305`（2 文件）；游戏 `maps`、`scripts/vscripts`、`cfg` 的临时文件已清理。

## 资源、备份与回收站

- 开始可用内存 `6,501.1 MB / 16,010.8 MB`；备份后 `6,016.8 MB`；结束 `5,940.4 MB / 16,010.8 MB`。
- 结束 C 空闲 `133,516,251,136 B`，D 空闲 `194,448,769,024 B`；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 改前备份：`D:\L4D2_Work\r274_maze_c2_bot_20261202-113353`；测试驱动备份：`D:\L4D2_Work\R274_bot_backup_v5_20261202-113948`。
- 回收站清理前：C `3,903` 文件 / `1,679,491,474 B`，D `1,691` 文件 / `1,074,886,892 B`，合计 `5,594` 文件 / `2,754,378,366 B`。
- `Clear-RecycleBin` 25 秒超时，复核仍为 `5,594` 文件 / `2,754,378,366 B`，**未清空**，不虚报。见 `reports/r274_recycle.json`。

## 证据

- `reports/R274_maze_c2_bot_method_audit_v5.json`（有效第二次，`pass=true`）
- `reports/r274_attempt1_bot_audit.json`（第一次无效/无命令证据）
- `reports/R274_maze_c2_bot_console_v5.log`、`reports/r274_attempt1_console.log`
- `reports/R274_maze_c2_bot_deck_b_v5.png`、`..._deck_c_v5.png`、`..._ground_a_v5.png`
- `reports/r274_spawn_audit.json`、`R274_bot_probe_bsp_v5.json`、`R274_bot_manifest_v5.json`
- `reports/r274_pre_console_check.json`、`r274_end_resources.json`、`r274_recycle.json`

## 下一步

- R275 换图，优先 `maze_alone` 低区入口：用同一套 `IsPlayerABot` + `CommandABot` 导航探针重审旧 0/3（旧结论同样可能受“旁观者/无命令”影响）。若 3/3，关闭为测法假失败；若仍 0/3，再对低区入口做单变量几何（坡脚连接/入口宽度）并单图编译。
- `maze_c3` 西台、`skyscraper_c2` 的 `nav_txt` 换直接 console `nav_analyze`、`metro_c1` 工程 NAV 交付链，排在后续；每轮仍只做一张图。

## 信心指数

8.0/10。硬证据：3/3、area 865/406、z32.0313、49 个采样、console 无阻断、正式同哈希。扣分项：第二次是 `CommandABot` 导航探针，不是完整人类带队/战斗/换关；未编译正式 BSP、无正式 smoke；截图仍带接管提示；回收站未清空。
