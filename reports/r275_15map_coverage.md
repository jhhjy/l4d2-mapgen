# R275 15 图覆盖表

- 轮次：R275（2026-12-02）
- 正式地图改动：0 张；`maze_alone` 只做只读几何审计 + 临时探针三局 `CommandABot` 回归，正式 VMF/BSP/NAV 未改。
- 15/15 已建，不等于 15/15 BOT/战斗/正式包全通过。
- 本轮未做全图巡检。

| 地图 | 状态 | 本轮 | 欠账 / 下一步 |
|---|---|---|---|
| island_c1 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK；需发布卫生轮 |
| island_c2 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK |
| island_c3 | 已建、热带阵雨 | 未动 | NAV 头旧、历史悬浮植被观感未收口 |
| wheat_c1 | 已建、真实 type6 雨 + 闪电 | 未动 | NAV 头旧、在 wheat VPK |
| wheat_c2 | 已建、真实雨 + 18 闪电点 | 未动 | NAV 头旧；DCT 历史核对项 |
| wheat_c3 | 已建、真实雨 | 未动 | NAV 头旧、在 wheat VPK |
| maze_alone | 已建、钢坡/楼板坡口 | **旧 0/3 判测法假失败；deck 3/3、top 3/3；新坡 1/3 不稳；台面 2/3 跌落** | R276 先修台面西/南缘挡边，再单变量修坡脚/坡宽 |
| maze_c2 | 已建、U 台/中央坡道 | 未动 | R274 `CommandABot` 3/3；正式人类带队/战斗/换关未测 |
| maze_c3 | 已建、西台/低台 | 未动 | 西台单 BOT 未进 deck，fail_count=2；需修测试器或单变量几何 |
| metro_c1 | 已建、盲道钉/站台细节 | 未动 | PVS 债务已关闭；工程 NAV 缺失，BOT/战斗/换关未测 |
| metro_c2 | 已建 | 未动 | 无本轮新债务；按发布卫生轮 |
| metro_c3 | 已建、候车厅补光 | 未动 | 仅单机位亮度验收，不能宣称全视角 |
| skyscraper_c1 | 已建、城市雨 | 未动 | NAV 头/旧 smoke 已关闭；BOT/战斗未测 |
| skyscraper_c2 | 已建、屋顶检修台 | 未动 | BOT 3/3 已关闭；`nav_txt_ok=false` 连续 2 次，换 console `nav_analyze` |
| skyscraper_c3 | 已建、城市雨 | 未动 | 无本轮新债务；按发布卫生轮 |

## 本轮证据

- 报告：`reports/R275_maze_alone_低区入口_BOT与NAV复核.md`
- 几何：`reports/r275_ramp_foot_geom.json`
- 三局：`reports/R275_maze_alone_bot_audit.json`、`..._ramp.json`、`..._top.json`
- 合并：`reports/r275_maze_alone_bot_combined.json`
- 截图：`reports/R275_maze_alone_bot_ramp_b_ramp.png`（坡脚 3 人；带接管提示，不作人类流程验收）
- 资源：`reports/r275_end_resources.json`（回收站 60 秒超时未清空）
- 备份：`D:\L4D2_Work\R275_bot_backup_20261202-120516 / -121412 / -121605`
- 探针归档：`D:\L4D2_Work\r275_probe_archive_20261202-121017`
