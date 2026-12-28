# R665：island / wheat / highrise 最新包补回 NAV 与九图实机复验

- 状态：**DONE**（本地完成，未 push）
- 范围：`D:\L4D2_Work\final_packages\island_campaign.vpk`、`wheat_campaign.vpk`、`highrise_campaign.vpk`
- 依据：R659 已披露历史债——`r650_fresh` 的 wheat/highrise/metro 与 `r652_fresh` 的 island 四包 `nav_entries=0`；metro 已在 R660–R664 重建并带 NAV，清理后剩余的 island/wheat/highrise fresh 包仍缺 NAV，BOT 无法获得导航网格。本轮把这三包补齐，使九类最新包统一为 `4 BSP + 3 NAV`。
- 证据根：`D:\L4D2_Work\_r665_work\`；统计 JSON `reports/r665_restore_fresh_nav_stats.json`；最终包清单 `D:\L4D2_Work\final_packages\README.md`、`SHA256SUMS.txt`。

## 1. 做法

1. **保留原包内容不变**：逐条解出原 VPK 的所有条目并校验 CRC，再以 SHA256 记录每个原条目的字节摘要。
2. **补入基线 NAV**：从 `_r659_work\vpk_nav\baseline_r631` 取基线 NAV：
   - island：`baseline_r631\island\island_c{1,2,3}.nav`
   - wheat：`baseline_r631\wheat\wheat_c{1,2,3}.nav`
   - highrise：`baseline_r631\city\city_c{1,2,3}.nav`（R641 已冻结 highrise/city 正式参数，R650 fresh 与 R631 同源几何，仅地图名与无烘焙差异）
   对每个 NAV 只同步头 offset12 的 BSP 长度字段到当前包内 BSP 字节数，其余拓扑字节逐字节保持基线原样；头 magic/version/subversion 校验为 `0xFEEDFACE / 16 / 14`。
3. **重打包与逐条校验**：调用游戏自带 `vpk.exe` 重新打包 staging；独立重开新包检查全部条目 CRC 通过、原有条目逐条 SHA256 与原件完全一致、新增条目恰为 3 条 `.nav`；全部通过后才覆盖 `final_packages`，原件备份在 `_r665_work\original\`。
4. **NAV 完整性审计**：复用 R659 的 `audit_nav` 检查头版本、BSP 长度、隐藏点唯一性/悬空引用、遭遇端点、连接/可见性索引、连通分量与主连通占比。
5. **实机复验**：按 R659 流程临时保管正式 addons/addonlist，逐套只装新 VPK，依次 `+map c1/c2/c3 coop`；先读 `console.log` 预检无致命错误后才抓窗口图（`capture-game.ps1`，不写游戏 screenshots、不按键盘、不 setpos），最后恢复 addons 并检查残留进程。

## 2. 重打包结果

| 类型 | 原条目数 | 新条目数 | 原字节数 | 新字节数 | 新 SHA256 |
|---|---:|---:|---:|---:|---|
| island | 62 | 65 | 207,280,770 | 218,918,314 | `1a6a6571afcff59fa2a41a973728a4288d41885fca8262b1ea1c4003780d6a16` |
| wheat | 71 | 74 | 186,378,351 | 192,384,922 | `a56801f64b148d21e31d5e3d1f247f0e025ad3e27d2714ae0f0de4a8dc2a47d7` |
| highrise | 143 | 146 | 345,355,076 | 383,463,426 | `104b095172b62b8fb6ff771968428321b4b7e80d36353b1bfab5206bf712a626` |

三包所有原有条目逐条 SHA256 完全一致，新增条目恰为各自 `maps/<map>_c1..c3.nav`；九类最新包现均为 **4 BSP + 3 NAV**。

## 3. NAV 完整性审计（9/9 无问题）

| 地图 | areas | 连通分量 | 主占比 | hiding spots | issues |
|---|---:|---:|---:|---:|---|
| island_c1 | 2947 | 1 | 1.0 | 0 | [] |
| island_c2 | 3541 | 1 | 1.0 | 0 | [] |
| island_c3 | 3350 | 1 | 1.0 | 0 | [] |
| wheat_c1 | 2771 | 1 | 1.0 | 385 | [] |
| wheat_c2 | 3036 | 1 | 1.0 | 0 | [] |
| wheat_c3 | 3061 | 1 | 1.0 | 599 | [] |
| highrise_c1 | 6388 | 1 | 1.0 | 0 | [] |
| highrise_c2 | 8531 | 1 | 1.0 | 0 | [] |
| highrise_c3 | 6761 | 1 | 1.0 | 0 | [] |

汇总：`total=9, issue_rows=0, dangling_spot_total=0, bsp_size_mismatch_total=0`。

## 4. 九图实机 console 复验（9/9 PASS）

- 结果：`console_retest_r665.json all_pass=true, maps=9`；总耗时 311.2 s；`addons_held=13, addons_restored=13, residual_process=[]`。
- 每图 `load_ok/precheck_ok/postcheck_ok=true`，`Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad=[]`；九图均成功抓图，无残留 `left4dead2` 进程。

| 地图 | 加载 | 预检 | 收尾 | Missing Hiding Spot | Corrupt navigation | 抓图 | 秒 |
|---|---|---|---|---|---:|---:|---|---:|
| island_c1 | true | true | true | 0 | 0 | 1280×720 PNG | 36.9 |
| island_c2 | true | true | true | 0 | 0 | 1280×720 PNG | 33.6 |
| island_c3 | true | true | true | 0 | 0 | 1280×720 PNG | 33.8 |
| wheat_c1 | true | true | true | 0 | 0 | 1280×720 PNG | 33.6 |
| wheat_c2 | true | true | true | 0 | 0 | 1280×720 PNG | 33.7 |
| wheat_c3 | true | true | true | 0 | 0 | 1280×720 PNG | 33.7 |
| highrise_c1 | true | true | true | 0 | 0 | 1280×720 PNG | 35.4 |
| highrise_c2 | true | true | true | 0 | 0 | 1280×720 PNG | 35.1 |
| highrise_c3 | true | true | true | 0 | 0 | 1280×720 PNG | 35.4 |

- 抓图亮度 `shot_metrics_r665.json all_ok=true`：mean 73.29–130.17、over_ratio≤0.0185、无黑片。
- 主代理已 Read 九图拼板 `_r665_work\preview_r665_console_sheet.jpg`：九格均为真实游戏内 HUD 画面（海岛/麦田/高楼出生区域与幸存者），无加载黑屏、无白线框、无缺图；抓图仅作加载级复验，不宣称完成整关通关/全路线 BOT 走图。

## 5. 成品清单与收尾

- 更新 `D:\L4D2_Work\final_packages\README.md` 与 `SHA256SUMS.txt`；九类最新包哈希已刷新，其余六类（metro/city/maze/skyisle/cruise/bridge）字节未变。
- 原件备份：`_r665_work\original\island_campaign.vpk`（207,280,770 B）、`wheat_campaign.vpk`（186,378,351 B）、`highrise_campaign.vpk`（345,355,076 B）。
- 工作脚本：`_r665_work\repack_nav_r665.mjs`、`audit_nav_r665.py`、`run_console_retest_r665.py`（均带中文注释）。
- 边界与风险：本轮采用“基线 NAV + 头同步”而非重新 400 s nav_generate；依据为 R641 冻结同源几何与 R498/R659 已验证的 1.49 MB 差异只在 pakfile/头同步事实，并以九图实机加载零告警交叉验证；未做整关通关实走。highrise 仍是 R650 fresh 旧包（现代结构升级对应 city 包），本报告只宣称其补回 NAV 并可加载，不宣称其含 R657 city 新结构。
- 无新增源码/关卡改动，无需重新编译；仅提交报告与统计 JSON 到本地仓库（不 push，不带既有 8 个未跟踪 r148 JSON）。信心指数：**9/10**。