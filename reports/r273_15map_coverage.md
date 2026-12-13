# R273 15 图覆盖表

- 轮次：R273（2026-12-02）
- 正式地图改动：0 张；`skyscraper_c2` 只做临时 BSP/NAV 探针 BOT 回归，正式 BSP/VMF/NAV 未改。
- 15/15 已建，不等于 15/15 BOT/战斗/正式包全通过。
- 本轮未做全图巡检；R273 是 R272 后第 3 轮，下一次全图巡检仍按 15 轮节奏。

| 地图 | 状态 | 本轮 | 欠账 / 下一步 |
|---|---|---|---|
| island_c1 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK；需发布卫生轮 |
| island_c2 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK |
| island_c3 | 已建、热带阵雨 | 未动 | NAV 头旧、历史悬浮植被观感未收口 |
| wheat_c1 | 已建、真实 type6 雨 + 闪电 | 未动 | NAV 头旧、在 wheat VPK |
| wheat_c2 | 已建、真实雨 + 18 闪电点 | 未动 | NAV 头旧；DCT 历史核对项 |
| wheat_c3 | 已建、真实雨 | 未动 | NAV 头旧、在 wheat VPK |
| maze_alone | 已建、钢坡/楼板坡口 | 未动 | 低区入口 `low_to_ramp_low=0`、BOT 0/3，fail_count=3；需用 IsPlayerABot 重审 |
| maze_c2 | 已建、U 台/中央坡道 | 未动 | V5 干净 3-BOT 0/3，fail_count=3；疑似旧测试器把真人算进 BOT，R274 重审 |
| maze_c3 | 已建、西台/低台 | 未动 | 西台单 BOT 未进 deck，fail_count=2 |
| metro_c1 | 已建、盲道钉/站台细节 | 未动 | PVS 债务已关闭；工程 NAV 缺失，BOT/战斗/换关未测 |
| metro_c2 | 已建 | 未动 | 无本轮新债务；历史包内/视觉项按发布卫生轮 |
| metro_c3 | 已建、候车厅补光 | 未动 | 仅单机位亮度验收，不能宣称全视角 |
| skyscraper_c1 | 已建、城市雨 | 未动 | R271 NAV 头/旧 smoke 已关闭；NAV 内容未重生成，BOT/战斗未测 |
| skyscraper_c2 | 已建、屋顶检修台 | **BOT 3/3（IsPlayerABot 修正）；整轮仅 `nav_txt_ok=false`** | BOT 2/3 假失败已关闭；`nav_txt` 连续 2 次失败，下一轮换直接 console `nav_analyze` 或暂停此项 |
| skyscraper_c3 | 已建、城市雨 | 未动 | 无本轮新债务；按发布卫生轮 |

## 本轮证据

- 报告：`reports/R273_skyscraper_c2_BOT回归与测试器修正.md`
- 合并审计：`reports/r273_skyscraper_c2_bot_combined.json`
- 有效回归：`reports/r273_skyscraper_c2_bot_audit.json`
- 无效旧法：`reports/r273_attempt1_bot_audit.json`
- console：`reports/r273_skyscraper_c2_bot_console.log`
- 截图：`reports/r273_skyscraper_c2_bot_75s.png`（近景遮挡，不作视觉验收）
- 资源/哈希：`reports/r273_end_resources.json`
- 备份：`D:\L4D2_Work\r273_skyscraper_c2_bot_20261202-110743`
