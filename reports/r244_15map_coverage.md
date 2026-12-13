# R244 15 图覆盖状态

- 15/15 已建。本轮只实质改 **`metro_c2`** 一张图；其余 14 图未动。
- 本轮改动：`metro_c2` 下层四组站台 8 条边缘黄线（40 个面）换成 `coord2map/metro_tactile_yellow` 做旧盲道钉；不改几何/实体/NAV。
- 全图巡检节奏：R232 做过一次只读基线（`reports/R232_allmaps_audit.json`，74/75 项 `all_pass=false`）；下一次全量巡检排在 **R247 前**。R241/R242/R243/R244 都未跑 15 图全量，避免和单图编译争内存。

| # | 地图 | 本轮状态 | 最近一次实质改动/证据 | 备注 |
|---:|---|---|---|---|
| 1 | `island_c1` | 未动 | R235 水体顶面 `z=-2→8`、扩到 `±4618.71`、1,250 草顶改沙 | 海面仍平板，无浪/泡沫 |
| 2 | `island_c2` | 未动 | R236 环岛海、删外圈 192 三角面、6 面天空盒 | 外圈碰撞/NAV/BOT 未回归 |
| 3 | `island_c3` | 未动 | R237 环岛海、旧 146 skybox brush 换 6 面盒、30 草顶改沙 | 终审 31/31；ENT `2147483651` 保护仍未闭环 |
| 4 | `wheat_c1` | 未动 | R238 专用长雨脚本，clear 5–9s / heavy 180–300s，无闪电 | 刻意与 c2/c3 区分 |
| 5 | `wheat_c2` | 未动 | R240 长雨 + heavy 闪电；终审 27/27；VPK 205 条 | 仍有既有 DCT 发布警告历史，未修 |
| 6 | `wheat_c3` | 未动 | R239 长雨 + heavy 闪电；终审 26/26 | 与 c2 节奏一致 |
| 7 | `maze_alone` | 未动 | R241 走道/楼梯钢构：13 花纹钢板 + 14 灰栏杆 + 18 深铁立柱 | 区域 45 个 metalwall 全部移除；BSP 11,364,143 B |
| 8 | `maze_c2` | 未动 | 历史轮次已建/迷宫与天气/材质 | 继续走 loose BSP 历史交付链 |
| 9 | `maze_c3` | 未动 | 历史轮次已建/迷宫与天气/材质 | 同上 |
| 10 | `metro_c1` | 未动 | 历史轮次已建/材质道具 | 垃圾桶碰撞旧项未闭环；R245 优先只读审计同类站台黄线 |
| 11 | `metro_c2` | **本轮改动** | R244 8 条下层站台边缘黄线换盲道钉；VMF 5,576,949 B / `AF75A884...`；BSP 25,327,605 B / `37839969...`；40 个新材质面 | 只拍到 1 条长条，非 8 条全景；NAV 只同步头，未 nav_generate |
| 12 | `metro_c3` | 未动 | R243 四部电梯旁 8 组首级踏步黄色防滑条；BSP 24,619,267 B / `CC22F765...` | 原“站台黄线”前提不成立：无 `func_tracktrain`/真实站台 |
| 13 | `skyscraper_c1` | 未动 | R241 复核真实出生 `-1346.2,-1309.97,607`；黑块/白圈为湿沥青与路缘交界 | R180 的 `-13146.20` 是字体误读，不盲改 |
| 14 | `skyscraper_c2` | 未动 | 历史 R109/R127 材质/雨/街道 | 未在本轮复测 |
| 15 | `skyscraper_c3` | 未动 | R242 807 个无动画杂草静态化；BSP 32,163,772 B；静态 737→1,544；动态 810→3；DCT 警告 0 | 静态化收益未测 FPS；R243/R244 未回归 |

## 下一轮优先级

R245 优先 **`metro_c1`**：先只读审计是否存在与 `metro_c2` 同类的下层站台边缘黄线；有则复用 `coord2map/metro_tactile_yellow` 做地铁三图一致性，没有则转 **`island_c2`** 岸线/沙岸。R247 前做一次 15 图只读全量巡检；仍只做一张图一个高价值改动。

数据来源：`reports/r244_metro_c2_final_audit.json`、`reports/r244_metro_c2_tactile_patch.json`、`reports/r244_metro_c2_final_console.log`、`reports/r244_metro_c2_camera_console.log`、`reports/r244_metro_c2_compile.log`、`reports/R244_metro_c2_站台盲道钉.md`、`reports/r243_metro_c3_final_audit.json`、`reports/r242_skyscraper_c3_final_audit.json`、`reports/r241_maze_alone_final_audit.json`、`reports/R232_allmaps_audit.json`。
