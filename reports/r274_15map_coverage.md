# R274 15 图覆盖表

- 轮次：R274（2026-12-02）
- 正式地图改动：0 张；`maze_c2` 只做临时 BSP/NAV 探针的 `CommandABot` 导航回归，正式 BSP/VMF/NAV 未改。
- 15/15 已建，不等于 15/15 BOT/战斗/正式包全通过。
- 本轮未做全图巡检；R274 是 R273 后第 2 轮，下一次全图巡检仍按 15 轮节奏。

| 地图 | 状态 | 本轮 | 欠账 / 下一步 |
|---|---|---|---|
| island_c1 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK；需发布卫生轮 |
| island_c2 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK |
| island_c3 | 已建、热带阵雨 | 未动 | NAV 头旧、历史悬浮植被观感未收口 |
| wheat_c1 | 已建、真实 type6 雨 + 闪电 | 未动 | NAV 头旧、在 wheat VPK |
| wheat_c2 | 已建、真实雨 + 18 闪电点 | 未动 | NAV 头旧；DCT 历史核对项 |
| wheat_c3 | 已建、真实雨 | 未动 | NAV 头旧、在 wheat VPK |
| maze_alone | 已建、钢坡/楼板坡口 | 未动 | 低区入口 `low_to_ramp_low=0`、旧 BOT 0/3，fail_count=3；R275 用 `IsPlayerABot` + `CommandABot` 重审 |
| maze_c2 | 已建、U 台/中央坡道 | **BOT 3/3（CommandABot）** | 旧 V5 0/3 判为“旁观者/无真人队长、无显式命令”的测法假失败；正式人类带队、战斗、换关未测 |
| maze_c3 | 已建、西台/低台 | 未动 | 西台单 BOT 未进 deck，fail_count=2；回头需修正测试器并用单变量 |
| metro_c1 | 已建、盲道钉/站台细节 | 未动 | PVS 债务已关闭；工程 NAV 缺失，BOT/战斗/换关未测 |
| metro_c2 | 已建 | 未动 | 无本轮新债务；历史包内/视觉项按发布卫生轮 |
| metro_c3 | 已建、候车厅补光 | 未动 | 仅单机位亮度验收，不能宣称全视角 |
| skyscraper_c1 | 已建、城市雨 | 未动 | R271 NAV 头/旧 smoke 已关闭；NAV 内容未重生成，BOT/战斗未测 |
| skyscraper_c2 | 已建、屋顶检修台 | 未动 | BOT 3/3 已关闭旧假失败；`nav_txt_ok=false` 连续 2 次，换直接 console `nav_analyze` |
| skyscraper_c3 | 已建、城市雨 | 未动 | 无本轮新债务；按发布卫生轮 |

## 本轮证据

- 报告：`reports/R274_maze_c2_BOT回归与测法复核.md`
- 有效回归：`reports/R274_maze_c2_bot_method_audit_v5.json`
- 第一次无效证据：`reports/r274_attempt1_bot_audit.json`
- console：`reports/R274_maze_c2_bot_console_v5.log`
- 截图：`reports/R274_maze_c2_bot_deck_b_v5.png`（3 BOT 在 U 台；带接管提示，不作人类流程验收）
- 资源/哈希：`reports/r274_end_resources.json`
- 回收站：`reports/r274_recycle.json`（25 秒超时，未清空）
- 备份：`D:\L4D2_Work\r274_maze_c2_bot_20261202-113353`、`D:\L4D2_Work\R274_bot_backup_v5_20261202-113948`
