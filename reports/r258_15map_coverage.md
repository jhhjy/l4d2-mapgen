R258 15 图覆盖状态（2026-12-01）

- 15/15 已建、15/15 有历史实质优化记录。
- 本轮点名目标：`skyscraper_c2`。
- 本轮正式改动：1/15（仅 `skyscraper_c2` 的正式 NAV；BSP/VMF 未变）。
- BOT 结果：`skyscraper_c2` 仍为部分通过（`pass=false`，1/3 BOT 到 z400 北缘，未进台面中心）。
- 下一次全量只读巡检：R262 前，不得提前写 `90/90`。

逐图欠账/状态：
- `island_c1/c2/c3`：历史湿沙/岸线/海面优化；本轮未动。
- `wheat_c1/c2/c3`：历史麦田/雨/道路优化；`wheat_c2` DCT 警告仍未解决；本轮未动。
- `maze_alone`：R254 `hole_to_deck=false`、BOT `max_z=0`、`pass=false`；最弱图之一，待补。
- `maze_c2`：R255 1/3 BOT 留地面；本轮未动。
- `maze_c3`：R256 3/3 上中央桥/东台，但西台 `westdeck_control=0`、`west_step2/3=null`；本轮未动。
- `metro_c1`：PVS 仍为 0；本轮未动。
- `metro_c2/c3`：历史站台/盲道/长椅优化；本轮未动。
- `skyscraper_c1`：缺近期终审；本轮未动。
- `skyscraper_c2`：R258 正式 NAV 已写回（`3,597,349 B / D1AF...`），路径 `ground→deck=true`；BOT 只到北缘，未全通过。
- `skyscraper_c3`：历史装卸区/细节优化；本轮未动。

下轮优先级建议：
1. `skyscraper_c2` 台面北缘接缝/小坡，或 BOT 显式目标；目标让 2/3 BOT 到 `y<=-238`。
2. 若接缝方案超时，转 `maze_alone` 楼梯井 `hole_to_deck`。
