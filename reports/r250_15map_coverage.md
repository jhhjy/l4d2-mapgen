# R250 15 图覆盖状态

> 本轮目标：`maze_c3` 错位折返 + 低矮侧台。15/15 已建；R250 实际改动 1/15；R247 全量只读巡检 89/90，唯一失败项仍是 `maze_alone` 旧 `maze_campaign.vpk` 与 R241 钢构走道后的 loose BSP 不一致。

| 地图 | 最近实质改动 | 本轮状态 | 主要缺口 |
|---|---|---|---|
| island_c1 | R248 湿沙材质 | 未动 | 湿沙偏米色、无潮线渐变；NAV 未重建 |
| island_c2 | R246 湿沙材质 | 未动 | 湿沙整面压暗；c1/c2/c3 未并排验收 |
| island_c3 | R237 海面/沙岸；R133 湿沙 | 未动 | 未并排验收 |
| wheat_c1 | R238 长降雨 | 未动 | 未做 BOT/战斗回归 |
| wheat_c2 | R240 长降雨 | 未动 | DCT 警告未解决 |
| wheat_c3 | R239 长降雨 | 未动 | 未做 BOT/战斗回归 |
| maze_alone | R241 钢构走道 | 未动 | `maze_campaign.vpk` 与 loose BSP 不一致；R199 BOT 未上台板 |
| maze_c2 | R249 U 型高台 | 未动 | 32 高台无栏杆；NAV 未重建；未做 BOT/走台阶 |
| maze_c3 | R250 错位低台 + 5 个旧 BSP 道具补回 | 已改、smoke+同机位 pass | 低台 24/16/12 高，边角无栏杆；NAV 旧头不匹配；未做 BOT/走台 |
| metro_c1 | R245 站台盲道钉 | 未动 | 只拍 1 条长条；NAV 只同步头 |
| metro_c2 | R244 站台盲道钉 | 未动 | 视觉只覆盖 8 条中的 1 条；旧 4 个 `r126_detail_*` 未补回 |
| metro_c3 | R243 楼梯首级防滑条 | 未动 | 只捕捉一段黄色条；电梯围挡未实测 |
| skyscraper_c1 | R171 消防栓等旧轮 | 未动 | 缺近期终审 |
| skyscraper_c2 | 长期未做实质改动 | 未动 | 屋顶/街面层次未做，仍是当前最弱候选 |
| skyscraper_c3 | R242 杂草静态化 | 未动 | 807 静态杂草 fadedist 未回归 |

## 覆盖规则与结论

- 15 图全部在册；R250 只改 `maze_c3`，其余 14 图未动。
- 下一次全量只读巡检仍排在 R262 前；R247 的 89/90 结论继续有效，不能宣称 15 图全绿。
- 不允许长期跳过同一张图；R250 已补 `maze_c3`，`skyscraper_c2`、`maze_alone` 的 VPK 欠账仍是近期优先。
- R250 没有把 c2 的 U 台复制到 c3；c3 使用独立的 14 brush 低台错位折返。

## 数据来源

- `reports/r250_maze_c3_final_audit.json`（25/25 pass=true）
- `reports/r250_maze_c3_final_smoke.json`
- `reports/r250_maze_c3_camera_capture_before.json` / `_after.json`
- `reports/r250_maze_c3_vpk_audit.json`
- `reports/r250_maze_c3_cleanup.json`
- `reports/r249_15map_coverage.md`
- `reports/r247_15map_full_readonly_audit.json` / `.md`（89/90）
