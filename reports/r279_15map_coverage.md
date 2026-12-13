# R279 15 图覆盖表

- 轮次：R279（2026-12-02 14:10–14:20）
- 本轮点名：`skyscraper_c2`（只读 NAV 查询）
- 覆盖：15/15 图在战役内；本轮实际动作 1/15，其余沿用最近基线，未并行编译。

| # | 图 | 本轮 | 最近轮次/状态 | 未闭环 / 下一步 |
|---:|---|---|---|---|
| 1 | `island_c1` | 未点名 | 热带阵雨已接入（16 分区 `func_precipitation`） | 正式 smoke / 包同步复核；NAV 头仍在战役 VPK |
| 2 | `island_c2` | 未点名 | 同上 | 同上 |
| 3 | `island_c3` | 未点名 | 同上 | 同上 |
| 4 | `wheat_c1` | 未点名 | 真实 type6 雨 + 18 个 `cpoint1` 闪电 + 三级雷声 | 正式 smoke / 包同步复核；NAV 头仍在战役 VPK |
| 5 | `wheat_c2` | 未点名 | 同上 | 同上 |
| 6 | `wheat_c3` | 未点名 | 同上 | 同上 |
| 7 | `maze_alone` | 未点名 | R276 BOT 到台 2/3；PVS 仍 `-fast` | **R280 首选**：BOT2 起点/路径诊断，换方法，不先加几何 |
| 8 | `maze_c2` | 未点名 | R274 闭环 | 未本轮；按计划复核 |
| 9 | `maze_c3` | 未点名 | R277 西台坡道；BOT 0/3、`fail_count=3` 暂停；PVS 仍 `-fast` | 等确定性走行方法，暂不重复 BOT |
| 10 | `metro_c1` | 未点名 | R278 工程 NAV 补齐 + 正式 smoke | 包同步复核 |
| 11 | `metro_c2` | 未点名 | BSP 25,327,605 B；工程 `maps/campaign/metro_c2.nav` 缺失 | 补工程 NAV（备选） |
| 12 | `metro_c3` | 未点名 | BSP 24,619,267 B；工程 `maps/campaign/metro_c3.nav` 缺失 | 补工程 NAV（排后） |
| 13 | `skyscraper_c1` | 未点名 | 城市雨已接入；早期完成 | 正式 smoke / 包同步复核 |
| 14 | `skyscraper_c2` | **已点名** | R279 `nav_api_ok=true`（3/3 台面点、6/6 路径）；BOT 3/3 沿用 R273 | 残余正式 smoke、战斗、换关、人类验收；`nav_txt_ok` 已退役 |
| 15 | `skyscraper_c3` | 未点名 | 城市雨已接入；早期完成 | 正式 smoke / 包同步复核 |

## 债务汇总

- BOT 未闭环：`maze_alone` 2/3（R280 首选）；`maze_c3` 0/3、`fail_count=3` 暂停。
- 包同步：`metro_c2`、`metro_c3` 工程 NAV 缺失；6 张 NAV 头（island/wheat 三图）仍在战役 VPK；`_pack_metro.vpk` 是 2,243,590 B / 5 条目旧壳包，不重打包、不删除。
- 编译质量：`maze_alone`、`maze_c3` PVS 仍 `-fast`。
- 本轮关闭：`skyscraper_c2` 的 `nav_txt_ok=false` 判据（改用 `nav_api_ok`），不再阻塞。

## 来源

`reports/R279_navquery.json`、`reports/r279_nav_api_verdict.json`、`reports/r88_autopilot_state.md`、`reports/r88_autopilot_plan.md`、`reports/r278_15map_coverage.md`。
