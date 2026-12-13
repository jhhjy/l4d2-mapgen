# R276 15 图覆盖表

- 轮次：R276（2026-12-02）
- 正式地图改动：**1 张**（`maze_alone` 台面西缘加 1 个金属挡墙 solid；已单图编译 + NAV 重建 + 装回游戏）。
- 15/15 已建，不等于 15/15 BOT/战斗/正式包全通过；整体发布仍 0/15。
- 本轮未做全图巡检。

| 地图 | 状态 | 本轮 | 欠账 / 下一步 |
|---|---|---|---|
| island_c1 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK；需发布卫生轮 |
| island_c2 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK |
| island_c3 | 已建、热带阵雨 | 未动 | NAV 头旧、历史悬浮植被观感未收口 |
| wheat_c1 | 已建、真实 type6 雨 + 闪电 | 未动 | NAV 头旧、在 wheat VPK |
| wheat_c2 | 已建、真实雨 + 18 闪电点 | 未动 | NAV 头旧；DCT 历史核对项 |
| wheat_c3 | 已建、真实雨 | 未动 | NAV 头旧、在 wheat VPK |
| maze_alone | 已建、钢坡/楼板坡口 + **新西缘挡墙** | **加挡墙、重编、重 NAV、deck 局复测 2/3；上台 2 人不再跌落** | 同类失败 2 次 → 下轮换图；PVS 仍 -fast、HDR 重焙待定 |
| maze_c2 | 已建、U 台/中央坡道 | 未动 | R274 `CommandABot` 3/3；正式人类带队/战斗/换关未测 |
| maze_c3 | 已建、西台/低台 | 未动 | 西台单 BOT 未进 deck，fail_count=2；下轮首选 |
| metro_c1 | 已建、盲道钉/站台细节 | 未动 | PVS 债务已关闭；工程 NAV 缺失，BOT/战斗/换关未测 |
| metro_c2 | 已建 | 未动 | 无本轮新债务；按发布卫生轮 |
| metro_c3 | 已建、候车厅补光 | 未动 | 仅单机位亮度验收，不能宣称全视角 |
| skyscraper_c1 | 已建、城市雨 | 未动 | NAV 头/旧 smoke 已关闭；BOT/战斗未测 |
| skyscraper_c2 | 已建、屋顶检修台 | 未动 | BOT 3/3 已关闭；`nav_txt_ok=false` 连续 2 次，换 console `nav_analyze` |
| skyscraper_c3 | 已建、城市雨 | 未动 | 无本轮新债务；按发布卫生轮 |

## 本轮证据

- 报告：`reports/R276_maze_alone_台面西缘挡墙_编译与BOT复测.md`
- 几何：`reports/r276_deck_edge_audit.json`
- 插入审计：`reports/r276_parapet_insert.json`
- 编译：`reports/r276_compile_fast.log`（`reports/r276_compile.log` 为完整 vvis 中断记录）
- NAV：`reports/r276_navgen_f10.json`、`reports/r276_nav_header.json`、`reports/r276_navgen.log`（键入法失败）
- BOT：`reports/R276_maze_alone_bot_audit.json`、`reports/r276_bot_deck.log`
- 截图：`reports/R276_maze_alone_bot_deck_c.png`（末帧 BOT 在 z192 台面）
- 资源：`reports/r276_end_resources.json`（回收站 60 秒超时未清空）
- 备份：`D:\L4D2_Work\R276_maze_alone_deckwall_20261202-122305`、`D:\L4D2_Work\R276_bot_backup_20261202-124900`
- 探针归档：`D:\L4D2_Work\r276_probe_archive_20261202-125309`
