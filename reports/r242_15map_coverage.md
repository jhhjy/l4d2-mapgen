# R242 15 图覆盖状态

- 15/15 已建。本轮只改 **skyscraper_c3** 一张图；另对 `metro_c3` 做只读审计，未改。
- 本轮改动：`skyscraper_c3` 807 个无动画杂草 `prop_dynamic` → `prop_static`；静态道具 737 → 1,544，动态道具 810 → 3。
- 全图巡检节奏：R232 做过一次只读基线（`reports/R232_allmaps_audit.json`，74/75 项 `all_pass=false`）；下一次全量巡检排在 R247 前。R241/R242 都未跑 15 图全量，避免和单图编译争内存。

| # | 地图 | 本轮状态 | 最近一次实质改动/证据 | 备注 |
|---:|---|---|---|---|
| 1 | `island_c1` | 未动 | R235 水体顶面 `z=-2→8`、扩到 `±4618.71`、1,250 草顶改沙 | 海面仍平板，无浪/泡沫 |
| 2 | `island_c2` | 未动 | R236 环岛海、删外圈 192 三角面、6 面天空盒 | 外圈碰撞/NAV/BOT 未回归 |
| 3 | `island_c3` | 未动 | R237 环岛海、旧 146 skybox brush 换 6 面盒、30 草顶改沙 | 终审 31/31；ENT `2147483651` 保护仍未闭环 |
| 4 | `wheat_c1` | 未动 | R238 专用长雨脚本，clear 5–9s / heavy 180–300s，无闪电 | 刻意与 c2/c3 区分 |
| 5 | `wheat_c2` | 未动 | R240 长雨 + heavy 闪电；终审 27/27；VPK 205 条 | 仍有既有 DCT 发布警告历史，R242 未碰 c2 |
| 6 | `wheat_c3` | 未动 | R239 长雨 + heavy 闪电；终审 26/26 | 与 c2 节奏一致 |
| 7 | `maze_alone` | 未动 | R241 走道/楼梯钢构：13 花纹钢板 + 14 灰栏杆 + 18 深铁立柱 | 区域 45 个 metalwall 全部移除；BSP 11,364,143 B |
| 8 | `maze_c2` | 未动 | 历史轮次已建/迷宫与天气/材质 | 继续走 loose BSP 历史交付链 |
| 9 | `maze_c3` | 未动 | 历史轮次已建/迷宫与天气/材质 | 同上 |
| 10 | `metro_c1` | 未动 | 历史轮次已建/材质道具 | 垃圾桶碰撞旧项未闭环 |
| 11 | `metro_c2` | 未动 | R241 复核出生、站台面、6 条黄线、灯板顶棚、长椅/垃圾桶/报纸/行李箱 | 报纸“悬浮”是模型底部形状，不重复加同类物件 |
| 12 | `metro_c3` | **只读审计** | 出生 `-794.39,-2019.36,-736`；候车长椅/行李箱/垃圾桶/队友可读；875 实体 / 3,597 世界刷 / 219 静态道具 / 102 动态道具 / 214 灯 | 1,500 单位内无 `light`，但环境光足够；**不是黑屋**，放弃“补灯”方案 |
| 13 | `skyscraper_c1` | 未动 | R241 复核真实出生 `-1346.2,-1309.97,607`；黑块/白圈为湿沥青与路缘交界 | R180 的 `-13146.20` 是字体误读，不盲改 |
| 14 | `skyscraper_c2` | 未动 | 历史 R109/R127 材质/雨/街道 | 未在本轮复测 |
| 15 | `skyscraper_c3` | **本轮改动** | R242 807 个无动画杂草静态化；BSP 23,182,884→32,163,772 B；静态 737→1,544；动态 810→3；DCT 警告 0 | 实体 lump 1,144→332 = 807 杂草移入 static lump + 5 个旧 BSP 特有 override；新建材/几何/NAV 未动 |

## 下一轮优先级

按 R232 旧基线，`metro_c3` 仍是当前最弱、最少被单图深挖的一张；R243 先做站台边缘/黄色警示线/盲道/高差的只读审计，再选 1 个高价值改动。`skyscraper_c3` 的静态化收益未测 FPS，可在后续轮次做轻量性能对照。

数据来源：`reports/r242_skyscraper_c3_final_audit.json`、`reports/r242_skyscraper_c3_after_console.log`、`reports/r242_skyscraper_c3_compile.log`、`reports/r242_map_probe.json`、`reports/r242_staticify_weeds.json`、`reports/r241_maze_alone_final_audit.json`、`reports/R232_allmaps_audit.json`、`reports/r238_wheat_c1_final_audit.json`、`reports/r239_wheat_c3_final_audit.json`、`reports/r240_wheat_c2_final_audit.json`。
