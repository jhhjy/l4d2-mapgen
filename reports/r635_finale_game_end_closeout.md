# R635：四类三关战役 c3 原地 `game_end.EndGame` 终局闭环

- 日期：2026-12-26
- 目标：让 wheat / maze / metro / bridge 四类三关战役的 c3 不再依赖第 4 张 `credits` 地图，触发终局后用同图 `game_end.EndGame` 原地进入结算。
- 结论：**DONE**。四类 c3 均完成 VMF 终局接线、单图重编、引擎字典回写、NAV 对齐、100 分门禁、实机终局触发；四套 VPK 重打并刷新六包汇总，`ALL_MATCH=True`；metro 三图整链与其余三类 c3 单图实机全部 PASS。
- 统计：`D:\L4D2_Work\repo\reports\r635_finale_game_end_closeout_stats.json`（下文数字全部由该 JSON 指向的磁盘文件读取核验）

## 1. 用户要求 / 主代理裁定 / 子代理建议

- **用户要求**：四类 c3 终局不依赖第 4 张地图；重编/NAV/字典/门禁/重打包/实机验证/报告/提交；中途新增授权“允许自制的材质上传和使用”。
- **主代理裁定**：
  1. 四类 c3 终局触发改为同图 `game_end.EndGame`，不再执行 `changelevel credits`；
  2. 包内仍保留可寻址的 `credits.bsp`，兼容既有六包清单与 R634 强制打包口径，但终局不再加载它；
  3. 门禁沿用既有实拍（wheat c3 `key12`、其余 `key66`），因本轮 VMF 仅改实体连接/补 `game_end`，几何与光照不变，已在此披露；
  4. 自制材质上传/使用授权本轮记入 R636，不混入 R635 提交。
- **子代理建议**：本轮未派子代理。

## 2. 代码改动（全中文注释）

| 文件 | 改动 |
|---|---|
| `repo\tool\coord2map.mjs` | `finale_end_trigger` 按是否存在有效 `nextMap` 分支：有则 `changelevel <next>`，无或指向 `credits` 时直连 `finale_game_end,EndGame`；`rescue_board` 末关非救援终局直连 EndGame。`node --check` 通过。 |
| `repo\tool\build_type_campaign.ps1` | 新增 `Convert-FinaleExitToGameEnd`：maze/bridge 末关将 `0x1B` 分隔的 `changelevel credits` 替换为 `<EndName>,EndGame` 并补唯一 id 的 `game_end` 实体；PowerShell 语法解析 0 错误。 |
| `repo\tool\r631_pack_final_campaigns.py` | `map_paths()` 增加 R635 分支：四类 c3 的 VMF/字典 BSP/对齐 NAV 指向 `_r635_work` 正式产物；c1/c2 与 city/island 不变；`py_compile` 通过。 |

VMF 差异（对照旧版逐行 diff）：

| 类型 | 旧 VMF 字节 | 新 VMF 字节 | diff 行数 | `changelevel credits` | `EndGame` | `game_end` 实体 |
|---|---:|---:|---:|---:|---:|---:|
| wheat | 4,274,550 | 4,274,533 | 2 | 0 | 1 | 1（已有 `finale_game_end`） |
| maze | 4,884,745 | 4,884,805 | 8 | 0 | 1 | 1（新增 `maze_game_end`, id 19957） |
| bridge | 471,891 | 471,952 | 8 | 0 | 1 | 1（新增 `bridge_game_end`, id 1888） |
| metro | 4,942,716 | 4,942,699 | 2 | 0 | 1 | 1（已有 `finale_game_end`） |

## 3. 编译、字典与 NAV

编译命令 `build_stage_compile.ps1 -VbspRetries 6`，四图均成功（日志在 `_r635_work\<type>\logs\stage_<map>\`）：

| 类型 | raw BSP 字节 | vbsp tries | vbsp / vvis / vrad (s) | total (s) |
|---|---:|---:|---:|---:|
| wheat | 22,879,392 | 6 | 3.36 / 8.36 / 276.06 | 287.78 |
| maze | 25,868,744 | 6 | 1.39 / 1.46 / 38.97 | 41.82 |
| bridge | 2,564,376 | 6 | 0.53 / 0.28 / 12.58 | 13.39 |
| metro | 14,847,068 | 6 | 2.03 / 34.33 / 57.54 | 93.90 |

引擎字典回写与 NAV 对齐（`_r635_work\dictfix\<map>\logs\dictfix_*.log` 均 `dict=True`、`VPK_RESTORED=9`）：

| 类型 | 正式 BSP 字节 | BSP SHA256 | 对齐 NAV 字节 | NAV SHA256 |
|---|---:|---|---:|---|
| wheat | 24,370,644 | `AC478F40143D13D528356B4548C67F67422469B614313D151452D07343CDDE36` | 2,118,800 | `EF4B785AEA09380DF49D4E2A846ED6D5FF04F6078E2B17B578267DAD4CE85D8E` |
| maze | 27,360,576 | `38EB2A80BCBD9DBF8B775D9D621B904255E053E18DC4B6F34527C565059B8D83` | 197,732 | `4CF4393861E3F30A55C5038CEA3E80EC4BB8143EE1C0CF8D4AA5D9E2AAE303A3` |
| bridge | 4,055,168 | `1E05F65BD5EC86C08C9C264CF237E2C10C93C770386F956972904A70B25960EF` | 71,408 | `CEEEF0E568FF9E4303B0FA79B497984CCA3FE99202E7F126CA2BA7F0CDD64FC3` |
| metro | 16,340,452 | `6B33A96422B54E53E3204186E2AADAB7D78DE3651A1C58A4F050DD82E66ED219` | 1,550,536 | `CC338676C14FA64E2E90DE79BEBAE18E12E90616680832A7FE65C5E6B063E4D4` |

## 4. 门禁（当前最终构建）

`tool\gate.ps1` 使用 R635 VMF + 字典 BSP + 对齐 NAV + R635 编译日志 + 几何同版实拍，结果：
- 四图均 **100/100**，`24 项 = 23 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO`；
- NAV 均 1 分量、100.00% 主连通、outside=0；实拍暗片 0（wheat 12 张、其余 66 张）；
- 关键数值：wheat 过曝 worst 1.02% / 最暗 63.31；maze 6.64% / 54.57；bridge 0.05% / 68.36；metro 16.46% / 64.60。

证据：`_r635_work\{wheat,maze,bridge,metro}\logs\final_gate_<map>.json` 与 `final_gate_r635_c3_summary.txt`。

## 5. 实机终局验证

统一先读 `console.log` 预检无致命错，干净移出 9 个 addon 及 `_old_builds`，只挂载测试 VPK；结束时 `VPK_RESTORED=9`、无 `left4dead2` 残留进程。

| 类型 | 夹具 | READY | 触发路径 | 结果 |
|---|---|---|---:|---|
| metro | `_r635_work\metro\stage_r635_clean.vpk`（c1→c2→c3 整链） | 20.1s | 前两关真实 `changelevel`，c3 触发 `finale_game_end.EndGame` | c1→c2 7.05s、c2→c3 6.38s；`intermission_delta=1`、`credits_delta=0`、`exceeded=False`、`changelevel_cmd=0`、`fatal_delta=0`、`alive_now=True`、**PASS** |
| wheat | `_r635_work\wheat\stage_test.vpk`（与最终 VPK SHA 相同） | 19.7s | 传送入 `finale_end_trigger` | `inter_delta=1`、`credits_delta=0`、`exceed_delta=0`、`fatal_delta=0`、alive=True、**PASS** |
| maze | `_r635_work\maze\stage_test.vpk`（与最终 VPK SHA 相同） | 16.0s | `ent_fire maze_gate_unlock Trigger` 解锁后传送入 `maze_exit_trigger` | console 回显 `MAZE_EXIT_TOUCH`；`inter_delta=1`、`credits_delta=0`、`exceed_delta=0`、`fatal_delta=0`、alive=True、**PASS** |
| bridge | `_r635_work\bridge\stage_test.vpk`（与最终 VPK SHA 相同） | 18.2s | 传送入 `bridge_exit_trig` | `inter_delta=1`、`credits_delta=0`、`exceed_delta=0`、`fatal_delta=0`、alive=True、**PASS** |

metro 夹具与最终 VPK 的 `maps/metro_c1.bsp`、`c1.nav`、`c2.bsp`、`c2.nav`、`c3.bsp`、`c3.nav`、`credits.bsp`、`addoninfo.txt` 逐条 SHA256 一致（仅 1 个非地图条目差 2 字节，对应 VPK 大小 110,619,231 vs 110,619,233）。

截图：metro run4 共 9 张 `m00..m03_*`；wheat/maze/bridge 各 6 张 `b00..b01_after_trigger_t35.jpg`。已用图像查看工具逐张核对关键图：wheat 停在“田类：锈谷农场”并出现终局计分板；maze 停在“迷宫：旧仓回声”并出现计分板；bridge 触发 t3 位于桥位 `pos 9160 266 126` 且出现计分板；metro 停在 c3 且计分板正常，无黑屏/错误弹窗。日志目录：
- `_r635_work\logs\func_metro_r635_endgame_run4\func_metro_progress.log`
- `_r635_work\logs\func_wheat_c3_r635_run1\func_c3_progress.log`
- `_r635_work\logs\func_maze_c3_r635_run1\func_c3_progress.log`
- `_r635_work\logs\func_bridge_c3_r635_run1\func_c3_progress.log`

## 6. 重打包与六包汇总

命令：`python tool\r631_pack_final_campaigns.py --only wheat,maze,metro,bridge`，日志 `_r635_work\logs\pack_r635_four.log`。全部 `ALL_MATCH=True`、`conflicts=0`、缺失贴图/材质/模型=0；四套包内 c3 BSP/NAV 已从 VPK 逐字节读出并与 `_r635_work\dictfix` 正式文件 SHA256 一致。

| 类型 | VPK 字节 | 条目 | SHA256 | ALL_MATCH |
|---|---:|---:|---|---|
| wheat | 196,860,092 | 75 | `1F5F2FDB765FD41043019EE8CB2C52E60699709B45451BFD6EECEAAC100124E4` | True |
| maze | 97,848,906 | 22 | `708EF8BA0E63139F0CDBFC44737BA7A34D065FBE740D7F41AAC9365152C8E4A9` | True |
| metro | 110,619,233 | 84 | `C4071415CBF8385D777761A32E5153BA5065F2C98AC817EEC08BBC9ADD64AC7F` | True |
| bridge | 50,164,147 | 24 | `97CCCF7DFA633A11E337979A5418DB98017FB26766CDF659E4BC6DEFAAA707A6` | True |
| city（未变） | 442,991,973 | 147 | `853C0423A7FC6B37C22FB3DE428DF0860A4B4015DA7C12D03C1F59FEB706C992` | True |
| island（未变） | 223,394,671 | 66 | `E1B37265D759733183D8C3A6E2D3C8EE4C12D3C8A5F4C93C316045065EAD3913` | True |
| **合计** | **1,121,879,022** | **418** | — | **6/6** |

来源：`_r631_pack\six_pack_summary_r631.json`、各 `_r631_pack\<type>\<type>_r631_campaign.vpk` 实测大小/哈希。

## 7. 用户中途问题：“自制的材质是否有上传”

- **GitHub**：仓库跟踪 `materials/**` 共 125 个 `.vmt`、0 个 `.vtf`；`materials\coord2map` 在局盘有 118 `.vmt` + 155 `.vtf`（470,319,926 B），`.gitignore` 第 37–38、44 行忽略 `*.vtf`。`_r628_work\wheat\wheat_c3.assets` 42 文件（61,586,860 B）中有 33 个未入库（含 5 个农田 VTF、若干 VMT 与植被模型）。
- **成品 VPK**：自制材质实际已随六套 VPK 使用；`materials/coord2map/` 条目数 wheat 39 / maze 12 / metro 73 / bridge 14 / city 125 / island 55（srctools 读取六套最终 VPK 统计）。
- **用户最新授权**：2026-12-26 用户消息“允许自制的材质上传和使用”。本轮将此记为 **R636 READY**：将自制 VTF、缺失 VMT/模型素材源收口入库并推送，同时让打包器从仓库可复现；不混入 R635 提交。

## 8. 提交与后续

- 本轮精确提交文件：`tool\coord2map.mjs`、`tool\build_type_campaign.ps1`、`tool\r631_pack_final_campaigns.py`、`reports\r635_finale_game_end_closeout.md`、`reports\r635_finale_game_end_closeout_stats.json`；本地 commit 格式 `R635: ...`，按 QUEUE 顶部最新授权推送 `origin/main`（推送结果见 STATE/QUEUE 收尾记录）。
- 遗留/下一步：R636（自制材质入库与打包源复现，READY）；R634 的 `c3→credits` 512 结论保留为历史问题（本轮路线绕过第 4 张地图后不再触发）；R618 pending 继续挂账。
- 信心指数：**9/10**（四类实机、字典、NAV、门禁、重包、哈希均逐项实跑并有磁盘证据；metro 整链用同地图内容但非最终 VPK 字节级的 staging 实测，已披露 2 字节非地图差异）。