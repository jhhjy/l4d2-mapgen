# R241 15 图覆盖状态

- 15/15 已建。本轮只改 **maze_alone** 一张图，另对 `metro_c2`、`skyscraper_c1` 做了只读审计，未改。
- 本轮改动：`maze_alone` 西侧悬挑走道 + 南端 12 级钢梯，45 个 `metal/metalwall003a` brush 改为分层钢构材质。
- 全图巡检节奏：R232 做过一次只读基线（`reports/R232_allmaps_audit.json`，74/75 项 `all_pass=false`）；下一次全量巡检排在 R247 前。本轮不跑 15 图全量，避免和单图编译争内存。

| # | 地图 | 本轮状态 | 最近一次实质改动/证据 | 备注 |
|---:|---|---|---|---|
| 1 | `island_c1` | 未动 | R235 水体顶面 `z=-2→8`、扩到 `±4618.71`、1,250 草顶改沙 | 海面仍平板，无浪/泡沫 |
| 2 | `island_c2` | 未动 | R236 环岛海、删外圈 192 三角面、6 面天空盒 | 外圈碰撞/NAV/BOT 未回归 |
| 3 | `island_c3` | 未动 | R237 环岛海、旧 146 skybox brush 换 6 面盒、30 草顶改沙 | 终审 31/31；ENT `2147483651` 保护仍未闭环 |
| 4 | `wheat_c1` | 未动 | R238 专用长雨脚本，clear 5–9s / heavy 180–300s，无闪电 | 刻意与 c2/c3 区分 |
| 5 | `wheat_c2` | 未动 | R240 长雨 + heavy 闪电；终审 27/27；VPK 205 条 | 仍有既有 DCT 发布警告历史，R241 未碰 c2 |
| 6 | `wheat_c3` | 未动 | R239 长雨 + heavy 闪电；终审 26/26 | 与 c2 节奏一致 |
| 7 | `maze_alone` | **本轮改动** | R241 走道/楼梯钢构：13 花纹钢板 + 14 灰栏杆 + 18 深铁立柱 | 区域 45 个 metalwall 全部移除；BSP 11,364,143 B |
| 8 | `maze_c2` | 未动 | 历史轮次已建/迷宫与天气/材质 | 继续走 loose BSP 历史交付链 |
| 9 | `maze_c3` | 未动 | 历史轮次已建/迷宫与天气/材质 | 同上 |
| 10 | `metro_c1` | 未动 | 历史轮次已建/材质道具 | 垃圾桶碰撞旧项未闭环 |
| 11 | `metro_c2` | **只读审计** | R241 复核出生 `-3724.56,2796.69,-736`、站台面 `-672`、6 条黄色警示线、灯板顶棚、长椅/垃圾桶/报纸/行李箱 | 报纸“悬浮”是模型底部形状，不重复加同类物件 |
| 12 | `metro_c3` | 未动 | 历史轮次已建/材质 | R232 基线 36,281,021 B / 636 实体 / 219 静态道具，属最弱档 |
| 13 | `skyscraper_c1` | **只读审计** | R241 复核真实出生 `-1346.2,-1309.97,607`；黑块/白圈为湿沥青与路缘交界 | R180 的 `-13146.20` 是字体误读，不盲改 |
| 14 | `skyscraper_c2` | 未动 | 历史 R109/R127 材质/雨/街道 | 未在本轮复测 |
| 15 | `skyscraper_c3` | 未动 | 历史轮次已建/材质 | R232 基线 23,182,884 B / 1,144 实体 / 737 静态道具 |

## 下一轮优先级

按 R232 旧基线，`metro_c3` 与 `skyscraper_c3` 是当前最弱、最少被单图深挖的两张。R242 先做这两张的只读缺陷审计，再选 1 个高价值改动；若可用内存低于 2,200 MB，则不硬编译，只做审计与状态整理。

数据来源：`reports/r241_maze_alone_final_audit.json`、`reports/r241_maze_alone_camera_capture.json`、`reports/r241_maze_alone_final_console.log`、`reports/R232_allmaps_audit.json`、`reports/r238_wheat_c1_final_audit.json`、`reports/r239_wheat_c3_final_audit.json`、`reports/r240_wheat_c2_final_audit.json`、`reports/R235_island_c1_海面顶面修正与沙质海床.md`、`R236_island_c2_环岛海与沙岸.md`、`R237_island_c3_环岛海与沙岸.md`。
