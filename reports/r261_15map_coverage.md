# R261 15 图覆盖表

- 生成时间：2026-12-01 22:35（UTC+8）。
- 范围：`island_c1/c2/c3`、`wheat_c1/c2/c3`、`maze_alone/maze_c2/maze_c3`、`metro_c1/c2/c3`、`skyscraper_c1/c2/c3`。
- 结论：15/15 已建、15/15 有历史实质优化记录；**R261 正式改动 1/15**（仅 `maze_alone`）；R262 前必须补一次全量只读巡检；仍沿用 R247 的 `89/90` 旧结论，不能写 `90/90`。

| 图 | 最近实质轮次 | 当前状态 | 主要欠账 |
|---|---|---|---|
| island_c1 | R248 | 湿沙岸线已实拍，默认 smoke 通过 | 需并入 R262 全量巡检 |
| island_c2 | R246 | 湿沙岸线/对照图完成 | 需并入 R262 全量巡检 |
| island_c3 | R237 | 海平线/海岸已实拍 | 需并入 R262 全量巡检 |
| wheat_c1 | R238 | 出生木屋、田块、雨丝已实拍 | 需并入 R262 全量巡检 |
| wheat_c2 | R240 | 默认雨景已收口 | DCT 警告未解决 |
| wheat_c3 | R239 | 麦田雨丝终图完成 | 需并入 R262 全量巡检 |
| maze_alone | **R261** | 12 级钢梯→连续钢坡；BOT 从坡面到 z192，`pass=true` | 低区 z0 入口未打通；`ramp_bottom/top` 探测点 null |
| maze_c2 | R255 | NAV 重建 + BOT 回归 | 1/3 BOT 仍留地面 |
| maze_c3 | R256 | NAV 重建 + 3/3 BOT 上中央桥/东台 | 西台 `westdeck_control=0`、`west_step2/3=null` |
| metro_c1 | R245 | 盲道/默认 smoke 完成 | PVS 仍 0 |
| metro_c2 | R244 | 站台盲道/长椅/站牌完成 | 需并入 R262 全量巡检 |
| metro_c3 | R243 | 防滑条/站厅细节完成 | 需并入 R262 全量巡检 |
| skyscraper_c1 | R180 前后 | 街面/消防栓/推车等历史细节 | 缺近期终审 |
| skyscraper_c2 | R260 | 检修口视觉收口已安装 | BOT 1/3 严格 z400、2/3 z412；灯效未达预期；用户未验收 |
| skyscraper_c3 | R242 | 装卸区/出生区实拍 | 需并入 R262 全量巡检 |

## 证据指针

- R261：`reports/R261_maze_alone_钢坡.md`、`r253_bot_probe_f12_audit.json`、`r261_nav_query_audit.json`、`r261_bsp_ramp_probe.json`、`r261_formal_smoke.json`。
- R260：`reports/R260_skyscraper_c2_检修口视觉收口.md`、`r260_15map_coverage.md`、`r260_deck_bot_audit.json`。
- R256：`reports/R256_maze_c3_NAV重建_BOT回归.md`、`r256_15map_coverage.md`。
- R255：`reports/R255_maze_c2_NAV重建_BOT回归.md`、`r255_15map_coverage.md`。
- R247：全量只读巡检 `89/90`；R256–R261 未重跑，不能据此写 `90/90`。
