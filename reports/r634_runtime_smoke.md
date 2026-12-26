# R634 运行时实机冒烟报告（city_c3 终局 / metro 三关换关）

- 日期：2026-12-26
- 结论：**PARTIAL / BLOCKED**。`city_c3` 新西向撤离车道终局链 **PASS**；`metro c1→c2`、`c2→c3` 真实换关 **PASS**；`metro c3→credits` 终局在 `credits` 地图开始载入后稳定触发引擎 `Exceeded limit of number of vpk files supported (512)!`，本轮无法判定全链通过，R634 队列状态置 **BLOCKED**，转 R635 处理终局闭环方案。
- 统计来源：`reports/r634_runtime_smoke_stats.json`（字段值取自下述原始日志与 `six_pack_summary_r631.json`、`vpk_maps_ledger.json`）。

## 1. city_c3 新西向撤离车道终局链：PASS

证据目录：`D:\L4D2_Work\_r634_work\logs\func_city_c3_run2\`（`func_city_progress.log` 与 `c00–c07` 共 9 张截图）。

- 测试夹具 `sgmb_r634func_city_c3`：BSP 54,329,000 B SHA256 `3E3B20DE…545574`，NAV 11,155,126 B SHA256 `EA9D781D…C2AAC2`，与当前六包内 `city_c3.bsp/.nav` 哈希一致（`vpk_maps_ledger.json`）。
- READY 17.8s；触发前 `PRE_TRIGGER_INTERMISSION=0`；触发后 1.28s/1.93s 仍为 0，2.69s 首次出现终局计分板 overlay，3.49s/4.26s 保持，脚本记录 `INTERMISSION_FIRST_SEEN_AT=4.26s`、`POST_TRIGGER_INTERMISSION=1`。
- 9 张截图逐张 Read：新西向撤离车道上白色厢式卡车（TruckProp/TruckPath01–06）就位并沿车道移动，终局计分板 overlay 正常覆盖并持续到 10s；`FATAL_LIKE_COUNT=0`，`ALIVE=True`，`PASS=True`。
- 边界说明：该次运行使用 R633 正式 city VPK（不含 `credits.bsp`）的同一份 city_c3 BSP/NAV；R634 新版 city 包仅增补 `maps/credits.bsp` 与 README 文案，BSP/NAV 未变。city 终局不依赖 `credits` 地图。

## 2. metro 三关真实换关链：c1→c2→c3 PASS，c3→credits BLOCKED

关键证据目录：`D:\L4D2_Work\_r634_work\logs\func_metro_chain_run11_cleanhold_orig_final\`（`func_metro_progress.log`、`m04_credits_or_end.jpg`）。该 run 使用含 `credits.bsp` 的原版 `changelevel credits` 包（110,619,251 B，SHA256 `AF3736BA…D78E8695`），且把旧 addons 与 `_old_builds` 整体移出 `left4dead2\addons`、不复制松散 maps 到游戏目录。

- `c1→c2`：5.76s 完成真实换关，`m01` 截图 c2 正常出生。
- `c2→c3`：5.46s 完成真实换关，`m02` 截图 c3 正常出生。
- `c3→credits`：5.50s 后控制台打印 `Host_Changelevel`、`Map: credits`、`Server Number: 4`；但 `credits` 载入后 +28s 检查 `newgame=0 changelevels=3 exceeded=1`、`FATAL_LIKE_COUNT=1`，桌面弹出 Engine Error 对话框 **`Exceeded limit of number of vpk files supported (512)!`**（`m04_credits_or_end.jpg` 已 Read）。`ALIVE=True`，但游戏卡在错误弹窗，`PASS=False`。

为定位该错误做的对照与排除（均在同一本机安装，所有被移动文件每轮结束已还原）：

| 运行 | 变量 | 结果 |
|---|---|---|
| run2 | R633 旧 metro VPK（缺 `credits.bsp`） | c1→c2→c3 PASS；`changelevel credits` 报 `credits not found`，证明缺 credits.bsp 是首个阻断，已由打包修复 |
| run6 | `map credits` 补丁 VPK，旧 addons 改名留在 addons 内 | c1→c3 PASS；credits 走 `Host_NewGame` 后仍 `exceeded=1` FAIL |
| run7 | 同上，credits 后只等约 16s | `exceeded=0` 但截图停留在 credits 载入画面，是早查假 PASS |
| run8 | 原版 `changelevel credits` VPK，旧 addons 留目录内 | 仍 `exceeded=1` FAIL |
| run9 | `map credits` 补丁 VPK，无松散 maps，等 28s | 仍 `exceeded=1` FAIL，证伪 map credits 方案 |
| run10 | 干净 holdout：旧 addons+`_old_builds` 移出 addons，原版 VPK，等 15s | 15s 内无报错，但仍处 credits 载入阶段，不能判过 |
| run11 | 同 run10，等 28s | 稳定复现 `Exceeded (512)`，证明旧 addons 驻留不是根因 |
| run12 | 再移出 dlc1–3（24 个 VPK），未放宽 `sv_consistency` | 客户端报 `Server is enforcing consistency for this file: left4dead2_dlc1/pak01_dir.vpk was not found` 并掉线，测试无效 |
| run13 | 移出 dlc1–3 + `sv_consistency 0`（剩 59 个 VPK） | c1→c2 5.76s、c2→c3 6.34s、c3→credits 5.49s；credits 仍 `exceeded=1` |
| run14 | 再移出 update 3 个小分卷（剩 56 个 VPK）+ `sv_consistency 0` | 三关到 credits 全载入，仍 `exceeded=1` |
| run15 | 移出 dlc1–3 与 update 全部 16 个 VPK（剩 43 个 VPK） | 游戏 180s 无法载入 metro_c1（缺 update 不可用），49 个移出文件已还原 |

补充证据：

- **credits 资产本身正常**：只挂 metro VPK 直载 `+map credits`，35s 截图为正常制作名单封面，无 Exceeded（`logs\credits_direct3\`）。
- **`map credits` 在少图场景可用**：临时 VPK 将 metro_c1 终局替换为 `map credits`，c1 后直接 `Host_NewGame credits`（全程第 2 张地图），22s 截图正常显示 credits 封面、无 Exceeded（`logs\metro_mapcmd_test2\`）。说明失败与“第 3 次换关后再加第 4 张地图”这一序列强相关。
- **诊断脚本**：`diag_limit_change1` 的 18s 窗口通过；`diag_limit_allmap`（c1→c2→c3→credits 全部 `map`）18s 内已 `exceeded=1`，去 `-insecure` 仍失败；`diag_credits_loose` 把 credits.bsp 松散放入 maps 后单次到达成功，但测试混入 loose maps，不作为交付证明。
- **官方战役对照不可做**：本机安装 `left4dead2\maps` 无 `c1m1_hotel.bsp`（启动报 `No such map 'maps/c1m1_hotel.bsp'`），尝试官方三连换关失败，脚本超时中止后 addons 已全部还原；该方向无结论，不据此猜测官方图行为。

### 根因评估（谨慎口径）

本机官方 VPK 分卷共 82 个（base 42 + dlc1 8 + dlc2 6 + dlc3 10 + update 16），另有 10 个历史 addons VPK。实测在 3 张地图加载后第 4 次加载游戏地图即触发 `Exceeded limit of number of vpk files supported (512)!`；把总 VPK 文件数降到 56 仍失败，说明**不是简单按当前目录 VPK 文件总数计数**，更可能是引擎在多次 `Host_Changelevel`/`Host_NewGame` 过程中累计挂载或内部数量上限被触顶。由于本机无引擎源码与官方战役地图对照，512 计数器的精确累加模型尚无实证，报告只确认已观测事实与已排除变量，不宣称已定位到引擎代码行。

## 3. 打包修复与 map credits 回滚

- **保留**：`tool/r631_pack_final_campaigns.py` 的 `resolve_credits_bsp()` 与强制打包修复。R633 六包漏打 `maps/credits.bsp`（R633 重打时游戏侧 `credits.bsp` 已缺失），导致旧 VPK 终局 `credits not found`。现六包全部内含 `maps/credits.bsp`（1,398,632 B，SHA256 `CDDA253E…2A19B7`，来源 `_r634_work\credits_src\credits.bsp`）；找不到时打包器直接抛错，不再静默产出缺终局目标地图的包。docstring、README 与统计字段均按“R634 实测仍有 4 连图 512 限制，不等同四连图通过”的诚实口径写明。
- **回滚**：`map credits` 的 6 个源码文件改动（`tool/coord2map.mjs`、`tool/make_maze_alone.py`、`tool/make_bridge_alone.py`、`tool/build_type_campaign.ps1`、`tool/build_campaign.ps1`、`tool/play_maze_smart.ps1`）已 `git checkout --` 还原；`r631_pack_final_campaigns.py` 中的 `r634_bsp_override()` 与四处调用已删除。补丁台账、补丁 BSP、补丁脚本移至 `_r634_work\archive_mapcmd_attempt\` 归档，不用于最终包。
- **四包重打**：`python tool\r631_pack_final_campaigns.py --only wheat,maze,metro,bridge` 已按原 `changelevel credits` 的正式 BSP 重打；metro_c3 BSP 恢复为 `3ABBA62E…6CA92`（16,340,472 B，包内 `changelevel credits` 出现 1 次、`map credits` 0 次，`vpk_maps_ledger.json` 与二进制检查）。历史 `map credits` 版 VPK 由打包器自动备份为 `_r631_pack\<type>\vpk_bak_20261226_1759*`，未删除。

### 六包最终清单（`six_pack_summary_r631.json` 与逐包 Get-FileHash 一致）

| 类型 | 字节 | 条目 | SHA256 | ALL_MATCH |
|---|---:|---:|---|---|
| island | 223,394,671 | 66 | `E1B37265…5EAD3913` | true |
| wheat | 196,860,112 | 75 | `964F0F9F…5D787277` | true |
| maze | 97,848,850 | 22 | `7A48357F…C8FC6570` | true |
| metro | 110,619,253 | 84 | `E89010B8…7A15CA0` | true |
| bridge | 50,164,087 | 24 | `69C34114…6467CBC4` | true |
| city | 442,991,973 | 147 | `853C0423…FEB706C992` | true |

合计 6 包 418 条、1,121,878,946 B；六包 `credits_sha256` 均为 `CDDA253EE964D71554D7454C395BAC3F8DFAE3B9232833D024E37CFA952A19B7`，`conflicts=0`、`missing_texture_refs=0`。当前 metro 正式 VPK（110,619,253 B）相对 run11 实测备份（110,619,251 B）仅 README 文案 +2 B，BSP/NAV 哈希相同，故功能结论引用 run11 并在此披露差异。

## 4. 本轮裁定与下一步

- **主代理裁定**：R634 状态置 **BLOCKED**，不虚报 `c3→credits` 通过；`map credits` 补丁彻底回滚；保留 `credits.bsp` 打包修复与六包交付物；不尝试修改游戏本体或删除 update 分卷来绕过（run15 已证明不可行）。
- **新增 R635（READY）**：解决四类三关战役的终局闭环，不依赖“第 4 张地图载入”：
  1. 首选评估把 c3 终局改为 L4D2 原生 finale-rescue 流程（救援载具到达→清怪→结算进入战役结束/下一战役），避免在 3 张章节图后再 `changelevel credits`；
  2. 若必须保留 credits 展示，评估在 c3 地图内用实体/粒子/字幕完成收尾或直接 `endgame`/vscript 流程，不再新开 BSP；
  3. 在任何实机测试前先读 `left4dead2\console.log` 并归档，测试夹具逐项还原核对（官方 82 VPK + addons 10 VPK），不得留下错误弹窗进程。
- 城市与海岛当前 `credits.bsp` 打包无回滚问题；R635 若修改四类 c3 BSP，需重新走编译/NAV/打包/实机验证与六包汇总刷新。

## 5. 清理与证据索引

- 测试夹具已还原：`left4dead2` 顶层 VPK 42 个（递归含 addons 52）；`addons` 10 个 VPK（9 顶层 + `_old_builds\maze_rain_test.vpk`）；`dlc1` 8、`dlc2` 6、`dlc3` 10、`update` 16；当前无 `left4dead2` 进程。
- 主要日志：`_r634_work\logs\func_city_c3_run2\`、`func_metro_chain_run{2,6,7,8,9,10,11,12,13,14,15}*\`、`credits_direct3\`、`metro_mapcmd_test2\`、`diag_limit_*\`、`diag_official_clean\`。
- 关键文件：`_r631_pack\six_pack_summary_r631.json`、`_r634_work\vpk_maps_ledger.json`、`_r634_work\repack_four_original_credits_r634.log`、`_r634_work\archive_mapcmd_attempt\`。

## 信心指数

**8/10**。city_c3 PASS、metro c1→c2→c3 PASS、c3→credits 触发 `Exceeded (512)`、六包最终哈希与夹具还原均有原始日志/文件哈希/截图支撑，置信度高；扣分点为缺少官方战役对照与引擎源码，512 计数器精确累加机制（为何 56 个 VPK 仍触发）未完全证明，且最终重打的 metro VPK 与实机 run11 测试包存在 2 字节 README 差异（BSP/NAV 完全一致）。