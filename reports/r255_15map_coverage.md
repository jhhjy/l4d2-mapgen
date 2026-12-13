# R255 15 图覆盖状态

本轮只做 `maze_c2` NAV 重建与 U 台 BOT 回归；15/15 已建，R255 实质改动 1/15。未重跑 15 图全量巡检；R247 的 89/90 旧结论继续有效，下一次全量巡检仍排在 R262 前。

## 逐图状态

- `island_c1`：R248 湿沙材质；本轮未动。
- `island_c2`：R246 湿沙材质；本轮未动。
- `island_c3`：R237 海面/沙岸；本轮未动。
- `wheat_c1`：R238 长降雨；本轮未动。
- `wheat_c2`：R240 长降雨；本轮未动；DCT 警告仍未解决。
- `wheat_c3`：R239 长降雨；本轮未动。
- `maze_alone`：R254 开钢梯楼梯井；BSP `11,355,924 B` / `B470...`、NAV `298,980 B` / `2FDC...`；`low_to_hole` 通，`hole_to_deck` 不通；BOT `max_z=0`，`pass=false`。
- `maze_c2`：R255 重建 NAV；BSP `14,288,433 B` / `10AD...`、NAV `200,275 B` / `55CB...`（头 `14,288,433`）；BOT 2/3 上 U 台 `z=32.03`，`pass=true`；VPK 已只替换 c2 NAV。
- `maze_c3`：R250 错位低台；NAV `21,544 B` / `ECAD...` 头 `22,032,060`，与新 BSP `15,805,799` 不匹配，未 BOT 回归。
- `metro_c1`：R245 站台盲道钉；只拍 1 条长条。
- `metro_c2`：R244 站台盲道钉；只覆盖 8 条中的 1 条。
- `metro_c3`：R243 楼梯首级防滑条；只捕捉一段黄色条。
- `skyscraper_c1`：R171 消防栓等旧轮；缺近期终审。
- `skyscraper_c2`：R251 屋顶检修台；NAV `3,604,582 B` / `8288...` 旧头 `29,321,868`，与新 BSP `30,585,153` 不匹配，未 BOT 回归。
- `skyscraper_c3`：R242 杂草静态化；未做 fadedist 回归。

## 结论

- 15 图全部在册；本轮没有新增其他地图的几何/材质/天气改动。
- `maze_c2` 的 NAV 头已与正式 BSP 对齐，U 台具备可走连接；2/3 BOT 实测上台，1/3 仍在地面，不能记为“全员可走”。
- `maze_alone` 楼梯井、`maze_c3` NAV、`skyscraper_c2` NAV 仍是未收口项；下一轮优先 `maze_c3`。
- 下一次全量只读巡检在 R262 前；在此之前继续单图单改动。

## 数据来源

- `reports/R255_maze_c2_NAV重建_BOT回归.md`
- `reports/r255_maze_c2_bot_audit.json`
- `reports/r255_maze_c2_bot_console.log`
- `reports/r255_maze_c2_vpk_audit.json`
- `reports/r247_15map_full_readonly_audit.json` / `.md`（89/90）
