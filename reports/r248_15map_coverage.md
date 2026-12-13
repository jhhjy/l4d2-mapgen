# R248 15 图覆盖状态

> 本轮目标：`island_c1` 岸线湿沙材质。15/15 已建；R247 补做全量只读巡检 89/90，唯一失败项是 `maze_alone` 的旧 `maze_campaign.vpk` 未同步 R241 钢构走道后的 BSP。

| 地图 | 最近实质改动 | 本轮状态 | 主要缺口 |
|---|---|---|---|
| island_c1 | R248 湿沙材质 | 已改、smoke+相机 pass | 湿沙偏米色、无潮线渐变；NAV 未重建 |
| island_c2 | R246 湿沙材质 | 未动 | 湿沙整面压暗；c1/c2/c3 未并排验收 |
| island_c3 | R237 海面/沙岸；R133 湿沙 | 未动 | 未并排验收 |
| wheat_c1 | R238 长降雨 | 未动 | 未做 BOT/战斗回归 |
| wheat_c2 | R240 长降雨 | 未动 | DCT 警告未解决 |
| wheat_c3 | R239 长降雨 | 未动 | 未做 BOT/战斗回归 |
| maze_alone | R241 钢构走道 | 未动 | `maze_campaign.vpk` 与 loose BSP 不一致；R199 BOT 未上台板 |
| maze_c2 | 长期未做实质改动 | 未动 | 中央直线路线，缺折返/高差；**R249 优先候选** |
| maze_c3 | 长期未做实质改动 | 未动 | 中央直线路线，缺折返/高差 |
| metro_c1 | R245 站台盲道钉 | 未动 | 只拍 1 条长条；NAV 只同步头 |
| metro_c2 | R244 站台盲道钉 | 未动 | 视觉只覆盖 8 条中的 1 条；旧 4 个 `r126_detail_*` 未补回 |
| metro_c3 | R243 楼梯首级防滑条 | 未动 | 只捕捉一段黄色条；电梯围挡未实测 |
| skyscraper_c1 | R171 消防栓等旧轮 | 未动 | 缺近期终审 |
| skyscraper_c2 | 长期未做实质改动 | 未动 | 屋顶/街面层次未做 |
| skyscraper_c3 | R242 杂草静态化 | 未动 | 807 静态杂草 fadedist 未回归 |

## 覆盖规则

- 每轮点名 1 张图、只做 1 个高价值改动；本轮只改 `island_c1`。
- 15 图全部在册；每 15 轮做一次全量只读巡检，下一次在 R262 前。
- 不允许长期跳过同一张图；`maze_c2/c3` 与 `skyscraper_c2` 已列入近期优先。

## 数据来源

- `reports/r248_island_c1_final_audit.json`（21/21 pass）
- `reports/r247_15map_full_readonly_audit.json` / `.md`（89/90）
- `reports/r248_island_c1_final_smoke.json`
- `reports/r248_island_c1_camera_capture.json`
