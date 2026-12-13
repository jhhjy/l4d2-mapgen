# R271 15 图覆盖表

- 轮次：R271（2026-12-02）
- 正式改动：`skyscraper_c1` 1 张；其余 14 图未动。
- 15/15 已建，不等于 15/15 BOT/战斗/正式包全通过。
- 本轮未做全图巡检；下一轮全图巡检按既有轮次节奏安排。

| 地图 | 状态 | 本轮 | 欠账 / 下一步 |
|---|---|---|---|
| island_c1 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK；需发布卫生轮 |
| island_c2 | 已建、热带阵雨 | 未动 | NAV 头旧、在 island VPK |
| island_c3 | 已建、热带阵雨 | 未动 | NAV 头旧、历史悬浮植被观感未收口 |
| wheat_c1 | 已建、真实 type6 雨 + 闪电 | 未动 | NAV 头旧、在 wheat VPK |
| wheat_c2 | 已建、真实雨 + 18 闪电点 | 未动 | NAV 头旧；DCT 历史核对项 |
| wheat_c3 | 已建、真实雨 | 未动 | NAV 头旧、在 wheat VPK |
| maze_alone | 已建、钢坡/楼板坡口 | 未动 | 低区入口 `low_to_ramp_low=0`、BOT 0/3，fail_count=3 |
| maze_c2 | 已建、U 台/中央坡道 | 未动 | V5 干净 3-BOT 0/3，fail_count=3；回头做需先改坡道入口单变量 |
| maze_c3 | 已建、西台/低台 | 未动 | 西台单 BOT 未进 deck，fail_count=2 |
| metro_c1 | 已建 | 未动 | PVS 实际 `2,358,668 B`，待解压核验是否全零 |
| metro_c2 | 已建 | 未动 | 无本轮新债务；历史包内/视觉项按发布卫生轮 |
| metro_c3 | 已建、候车厅补光 | 未动 | 仅单机位亮度验收，不能宣称全视角 |
| skyscraper_c1 | 已建、城市雨 | **NAV 头同步 + 正式 smoke 通过** | 旧 NAV 头/旧 smoke 关闭；NAV 内容未重生成，BOT/战斗未测 |
| skyscraper_c2 | 已建、屋顶检修台 | 未动 | BOT 2/3、`nav_txt_ok=false`；R260 视觉未完全验收 |
| skyscraper_c3 | 已建、城市雨 | 未动 | 无本轮新债务；按发布卫生轮 |

## 本轮证据

- 报告：`reports/R271_skyscraper_c1_NAV头同步与smoke.md`
- NAV 审计：`reports/r271_skyscraper_c1_nav_sync.json`
- smoke 结果：`reports/r271_skyscraper_c1_smoke.json`
- 截图：`reports/r271_skyscraper_c1_smoke.png`
- console：`reports/r271_skyscraper_c1_console.log`
- 备份：`D:\L4D2_Work\r271_skyscraper_c1_nav_20261202-101246`
