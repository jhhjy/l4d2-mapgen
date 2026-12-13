# R263 15 图覆盖表

> 口径：R263 只试作 `maze_alone` 低区侧向入口，NAV 失败后完整回退。本轮正式几何改动 **0/15**，发布包改动 **0/15**，R262 核心 **90/90** 仍是当前基线。

| 地图 | 本轮状态 | 正式基线 / 证据 |
|---|---|---|
| island_c1 | 未动 | R262 巡检通过；NAV 头旧、影子 BSP 旧、BSP 无 DCT 待修 |
| island_c2 | 未动 | 同上 |
| island_c3 | 未动 | 同上；历史 DCT 修复过，R262 仍标无 DCT |
| wheat_c1 | 未动 | R262 巡检通过；NAV 头旧、影子 BSP 旧、BSP 无 DCT 待修 |
| wheat_c2 | 未动 | 同上；DCT 警告历史欠账 |
| wheat_c3 | 未动 | 同上 |
| maze_alone | **试作后回退** | R261 `BSP 381C... / NAV 5BFA...`；侧坡 NAV 孤岛，已恢复 |
| maze_c2 | 未动 | R262 巡检验过；1/3 BOT 留地面，待回归 |
| maze_c3 | 未动 | R262 巡检验过；西台 `westdeck_control=0`，待修 |
| metro_c1 | 未动 | R262 巡检验过；PVS `2,358,668 B` 是否全零未解压核验 |
| metro_c2 | 未动 | R262 巡检验过 |
| metro_c3 | 未动 | R262 巡检验过 |
| skyscraper_c1 | 未动 | R262 巡检验过；NAV 头 `25,638,724` vs BSP `20,444,545`，缺近期正式 smoke |
| skyscraper_c2 | 未动 | R260 视觉版未验收；BOT 1/3 严格 z400，待回退/复测 |
| skyscraper_c3 | 未动 | R262 巡检验过 |

## 汇总

- 15/15 已建
- 15/15 有历史实质优化
- 15/15 已纳入 R262 全量只读巡检
- R262 核心 **90/90**、`all_pass=true`
- R263 正式几何改动 **0/15**（`maze_alone` 试作 1 图后回退）
- R263 正式包改动 **0/15**（R262 包 `76,693,096 B / 144F...` 未变）
- R263 编译 1 图（`maze_alone`），无游戏/编译残留
- 不能把 90/90 当作 BOT/战斗/换关全通过

## R263 单图证据

- 失败版归档：`D:\L4D2_Work\r263_side_apron_failed_20261202-002403`
- 回退核验：`reports/r263_revert.json`
- 正式 smoke：`reports/r263_formal_smoke.json`、`reports/r263_maze_alone_formal_smoke.png`
- R263 报告：`reports/R263_maze_alone_侧坡试作_回退.md`

## 验证来源

`reports/r262_15map_full_readonly_audit.json`、`reports/r262_maze_vpk_audit.json`、`reports/r263_revert.json`、`reports/r263_formal_smoke.json`。
