# R262 15 图覆盖表

- 生成时间：2026-12-01 23:25（UTC+8）。
- 范围：`island_c1/c2/c3`、`wheat_c1/c2/c3`、`maze_alone/maze_c2/maze_c3`、`metro_c1/c2/c3`、`skyscraper_c1/c2/c3`。
- 结论：15/15 已建、15/15 已纳入本轮只读巡检；**核心 90/90**。
- 本轮正式几何改动 **0/15**；发布包完整性改动 **1/15**（`maze_alone` 包内 BSP/NAV 对齐）；无编译。

| 图 | 最近实质轮次 | 核心 | 包 | 当前状态/欠账 |
|---|---|---|---|---|
| island_c1 | R248 湿沙岸线 | OK | OK | core OK；NAV 头/影子 BSP/无 DCT 为历史债 |
| island_c2 | R246 湿沙岸线 | OK | OK | core OK；NAV 头/影子 BSP/无 DCT 为历史债 |
| island_c3 | R237 环岛海/沙岸；R133 湿沙 | OK | OK | core OK；NAV 头/影子 BSP/无 DCT 为历史债 |
| wheat_c1 | R238 长降雨 | OK | OK | core OK；NAV 头/影子 BSP/无 DCT 为历史债 |
| wheat_c2 | R240 长降雨 | OK | OK | core OK；DCT 警告仍在 |
| wheat_c3 | R239 长降雨 | OK | OK | core OK；NAV 头/影子 BSP/无 DCT 为历史债 |
| maze_alone | R261 连续钢坡 + 坡顶 landing | OK | OK | R262 包内 BSP/NAV 对齐；低区入口仍欠 |
| maze_c2 | R255 NAV 重建 + U 台 BOT | OK | OK | core OK；1/3 BOT 留地面 |
| maze_c3 | R256 NAV 重建 + 低台 BOT | OK | OK | core OK；西台控制面 0 |
| metro_c1 | R245 站台盲道钉 | OK | loose | core OK；PVS 非 0 但旧结论需修正 |
| metro_c2 | R244 站台盲道钉 | OK | loose | core OK；loose 读取 |
| metro_c3 | R243 楼梯首级防滑条 | OK | loose | core OK；loose 读取 |
| skyscraper_c1 | R171 消防栓等旧轮 | OK | loose | core OK；NAV 头旧、缺近期 smoke |
| skyscraper_c2 | R260 检修口视觉收口 | OK | loose | core OK；R260 未验收、BOT 1/3 |
| skyscraper_c3 | R242 杂草静态化 | OK | loose | core OK；loose 读取 |

## 说明

- 核心 90 项口径与 R247 一致，R262 首次达到 90/90。
- 90/90 只代表源/游戏/包哈希、BSP 解析与 NAV 存在；不代表 BOT、战斗、换关全部通过。
- 19 条债务诊断见 `r262_15map_full_readonly_audit.md`；其中 7 图 NAV 头、6 图影子 BSP、6 图无 DCT。
- `metro_c1` 旧 `PVS=0` 结论已被本轮字节审计推翻为 `2,358,668 B`，但“是否全零”未解压核验。

## 证据指针

- `reports/r262_15map_full_readonly_audit.json/.md`
- `reports/r262_maze_vpk_audit.json`
- `reports/r262_pack_smoke.json`、`reports/r262_maze_pack_smoke.png`
- `reports/R262_15图巡检_包同步.md`
