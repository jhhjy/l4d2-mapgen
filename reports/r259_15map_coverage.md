# R259 15 图覆盖表

## 本轮覆盖

- 15/15 已建。
- 15/15 有历史实质优化记录。
- R259 正式改动 1/15 唯一图：`skyscraper_c2`。
- `skyscraper_c2` 已连续两轮正式改动：R258 手工 NAV、R259 物理检修口；累计 2 轮，但唯一图仍只算 1/15。
- 正式 BSP `30,679,117 B / 1C87...`；正式 NAV `3,593,603 B / 30A9...`；正式 VMF `5,431,483 B / 39E4...`。

## BOT 与质量状态

- `skyscraper_c2`：3/3 BOT 从 area 283 地面走上 z400 主台；`bot_pass=true`、`top_surface_pass=true`；顶层审计 `pass=false` 仅因 `nav_txt_ok=false`。状态：**BOT 3/3 通过，视觉待收口**。
- `maze_alone`：R254 `hole_to_deck=false`、BOT `max_z=0`、`pass=false`。仍是最弱。
- `maze_c2`：R255 1/3 BOT 留地面。
- `maze_c3`：R256 3/3 上中央桥/东台；西台 `westdeck_control=0`、`west_step2/3=null`。
- `metro_c1`：PVS 仍为 0。
- `wheat_c2`：DCT 警告未解决。
- `skyscraper_c1`：缺近期终审。
- 其余图：无 R259 新回归，保持上一轮状态。

## 巡检

- R247 全量只读巡检 `89/90`。
- R256/R257/R258/R259 未重跑全量，不能写 `90/90`。
- R262 前需要一次全图巡检。

## 下轮优先

- R260：`skyscraper_c2` 检修口视觉收口（门框/卷帘导轨/警示条/检修灯），不再继续 NAV 补丁。
- 之后：`maze_alone` 楼梯井 `hole_to_deck=false` 与 BOT 上不了台，是当前最弱的一图。
