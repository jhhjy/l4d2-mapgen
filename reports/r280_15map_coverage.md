# R280 15 图覆盖表

- 轮次：R280（2026-12-02 14:20–15:05）
- 本轮点名：`maze_alone`（BOT 2/3 只读诊断：NAV 图 + 高度剖面 + VMF 几何）
- 覆盖：15/15 图在战役内；本轮实际动作 1/15，其余沿用最近基线，未并行编译、未启动第二个游戏实例。

| # | 图 | 本轮 | 最近轮次/状态 | 未闭环 / 下一步 |
|---:|---|---|---|---|
| 1 | `island_c1` | 未点名 | 热带阵雨已接入（16 分区 `func_precipitation`） | 正式 smoke / 包同步复核；NAV 头仍在战役 VPK |
| 2 | `island_c2` | 未点名 | 同上 | 同上 |
| 3 | `island_c3` | 未点名 | 同上 | 同上 |
| 4 | `wheat_c1` | 未点名 | 真实 type6 雨 + 18 个 `cpoint1` 闪电 + 三级雷声 | 正式 smoke / 包同步复核；NAV 头仍在战役 VPK |
| 5 | `wheat_c2` | 未点名 | 同上 | 同上 |
| 6 | `wheat_c3` | 未点名 | 同上 | 同上 |
| 7 | `maze_alone` | **已点名** | R280 只读诊断：NAV 无断链（`2138` 四向 13 条路径 `ok=true`、`navcount=713`）、接缝无落差（≤2.5 单位）、**可走带宽 ≈25–35 < BOT 碰撞盒 32** 判为结构性根因 | R281 加宽梯段（楔体 64→96、护栏东移 32），复测 BOT 3/3；PVS 仍 `-fast` |
| 8 | `maze_c2` | 未点名 | R274 闭环 | 按计划复核 |
| 9 | `maze_c3` | 未点名 | R277 西台坡道；BOT 0/3、`fail_count=3` 暂停；PVS 仍 `-fast` | 等确定性走行方法，暂不重复 BOT |
| 10 | `metro_c1` | 未点名 | R278 工程 NAV 补齐 + 正式 smoke | 包同步复核 |
| 11 | `metro_c2` | 未点名 | BSP 25,327,605 B；工程 `maps/campaign/metro_c2.nav` 缺失 | 补工程 NAV（备选） |
| 12 | `metro_c3` | 未点名 | BSP 24,619,267 B；工程 `maps/campaign/metro_c3.nav` 缺失 | 补工程 NAV（排后） |
| 13 | `skyscraper_c1` | 未点名 | 城市雨已接入；早期完成 | 正式 smoke / 包同步复核 |
| 14 | `skyscraper_c2` | 未点名 | R279 `nav_api_ok=true`（3/3 台面点、6/6 路径）；BOT 3/3 沿用 R273 | 残余正式 smoke、战斗、换关、人类验收 |
| 15 | `skyscraper_c3` | 未点名 | 城市雨已接入；早期完成 | 正式 smoke / 包同步复核 |

## 债务汇总

- BOT 未闭环：`maze_alone` 2/3（根因已定位：可走带宽窄于碰撞盒，R281 加宽）；`maze_c3` 0/3、`fail_count=3` 暂停。
- 源文件风险（本轮新发现）：`maze_alone` 的 BSP 源是 `maps\maze_alone.vmf`（1,878,825 B / 830 solids），**不是** state/plan 里记的 3,606,073 B；后者是 `maps\campaign\maze_alone.vmf`（1,581 solids，梯段处无几何），改成它不影响已发布 BSP。
- 包同步：`metro_c2`、`metro_c3` 工程 NAV 缺失；6 张 NAV 头（island/wheat 三图）仍在战役 VPK；`_pack_metro.vpk` 是 2,243,590 B / 5 条目旧壳包，不重打包、不删除；`maps\_repack_maze_campaign\maps\maze_alone.bsp` 14,194,032 B 与正式 16,145,280 B 不一致。
- 编译质量：`maze_alone`、`maze_c3` PVS 仍 `-fast`。

## 来源

`reports/R280_navquery.json`、`reports/R280B_profile.json`、`reports/r280c_ramp_solids.json`、`reports/r280_probe_bsp.json`、`reports/r276_parapet_insert.json`、`reports/r88_autopilot_state.md`、`reports/r88_autopilot_plan.md`、`reports/r279_15map_coverage.md`。
