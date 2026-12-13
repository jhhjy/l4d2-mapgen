# R281 15 图覆盖表

- 轮次：R281（2026-12-02 14:32–15:20）
- 本轮点名：`maze_alone`（加宽方案证伪 + 三维净空探针）
- 覆盖：15/15 图在战役内；本轮地图改动 **0**（只读几何审计），未编译、未启动游戏。

| # | 图 | 本轮 | 最近轮次/状态 | 未闭环 / 下一步 |
|---:|---|---|---|---|
| 1 | `island_c1` | 未点名 | 热带阵雨已接入（16 分区 `func_precipitation`） | 正式 smoke / 包同步复核；NAV 头仍在战役 VPK |
| 2 | `island_c2` | 未点名 | 同上 | 同上 |
| 3 | `island_c3` | 未点名 | 同上 | 同上 |
| 4 | `wheat_c1` | 未点名 | 真实 type6 雨 + 18 个 `cpoint1` 闪电 + 三级雷声 | 正式 smoke / 包同步复核；NAV 头仍在战役 VPK |
| 5 | `wheat_c2` | 未点名 | 同上 | 同上 |
| 6 | `wheat_c3` | 未点名 | 同上 | 同上 |
| 7 | `maze_alone` | **已点名** | R281 只读证伪"加宽"方案：坡道中段物理 62 → nav 30；台面唇口被 R276 挡墙 `7000`(x2108–2116) 与栏杆柱 `5917`(x2166–2174) 夹到物理 50 → nav ≈18；台面地板 `5791` 仅 64 宽，**上限 32 = 碰撞盒，零余量** | **BOT 2/3 停止追查，记为已知限制**（需台面+梯段重设计，非微调）；PVS 仍 `-fast` |
| 8 | `maze_c2` | 未点名 | R274 闭环（`CommandABot` 3/3 上 z32） | 按计划复核 |
| 9 | `maze_c3` | 未点名 | R277 西台坡道；BOT 0/3、`fail_count=3` 暂停 | 与 `maze_alone` 同类"几何贴引擎下限"，等生成器宽度体检统一重做 |
| 10 | `metro_c1` | 未点名 | R278 工程 NAV 补齐 + 正式 smoke | 包同步复核 |
| 11 | `metro_c2` | 未点名 | BSP 25,327,605 B / 708 ents；工程 `maps/campaign/metro_c2.nav` 缺失 | **R282 首选**：按 R278 手法补 NAV |
| 12 | `metro_c3` | 未点名 | BSP 24,619,267 B / 634 ents；工程 `maps/campaign/metro_c3.nav` 缺失 | R282 次选：补 NAV |
| 13 | `skyscraper_c1` | 未点名 | 城市雨已接入；早期完成 | 正式 smoke / 包同步复核 |
| 14 | `skyscraper_c2` | 未点名 | R279 `nav_api_ok=true`（3/3 台面点、6/6 路径）；BOT 3/3 沿用 R273 | 残余正式 smoke、战斗、换关、人类验收 |
| 15 | `skyscraper_c3` | 未点名 | 城市雨已接入；早期完成 | 正式 smoke / 包同步复核 |

## 债务汇总

- **BOT 通道尺寸（本轮新增定性）**：`maze_alone` 坡道 nav 30、唇口 nav ≈18、台面上限 32，三处均不给 32 的碰撞盒留余量；`maze_c3` 西台同类。两者都归入"几何贴引擎下限"，靠单点微调无法翻盘，等生成器侧"通道宽度体检"统一重做。
- 源文件风险（R280 发现，本轮复核仍成立）：`maze_alone` 的 BSP 真源是 `maps\maze_alone.vmf`（1,878,825 B / `9326A433...`），不是 3,606,073 B 的 `maps\campaign\maze_alone.vmf`。
- 包同步：`metro_c2`、`metro_c3` 工程 NAV 缺失（R282 处理）；6 张 NAV 头（island/wheat 三图）仍在战役 VPK；`_pack_metro.vpk` 是 2,243,590 B / 5 条目旧壳包，不重打包、不删除；`maps\_repack_maze_campaign\maps\maze_alone.bsp` 14,194,032 B 与正式 16,145,280 B 不一致。
- 编译质量：`maze_alone`、`maze_c3` PVS 仍 `-fast`。

## 新增工具资产

- `tool/r281_clearance_probe.py`：VMF 三维净空探针（凸刷精确点内判定 + 地面高度图 + 走道带宽剖面），面向随机地图生成器的通道宽度自动体检。
- `tool/r281a_east_space_check.py`：区域净空与护栏清单审计。
- `tool/r281_dump_blocks.py`：按 solid id 打印 VMF 原文块，供字节级替换前确认。

## 来源

`reports/r281_clearance.json`、`reports/r281_east_space.json`、`reports/r281_vmf_before_blocks.txt`、`reports/R281_maze_alone_加宽证伪与净空探针.md`、`reports/r88_autopilot_state.md`、`reports/r88_autopilot_plan.md`。
