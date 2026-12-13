# R243 15 图覆盖状态

- 15/15 已建。本轮只实质改 **`metro_c3`** 一张图；其余 14 图未动。
- 本轮改动：`metro_c3` 四部电梯旁 8 组楼梯首级踏步黄色防滑条，`func_detail`，不新增点实体。
- 全图巡检节奏：R232 做过一次只读基线（`reports/R232_allmaps_audit.json`，74/75 项 `all_pass=false`）；下一次全量巡检排在 **R247 前**。R241/R242/R243 都未跑 15 图全量，避免和单图编译争内存。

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
| 10 | `metro_c1` | 未动 | 历史轮次已建/材质道具 | 垃圾桶碰撞旧项未闭环 |
| 11 | `metro_c2` | 未动 | R241 复核出生、站台面、6 条黄线、灯板顶棚、长椅/垃圾桶/报纸/行李箱 | 报纸“悬浮”是模型底部形状，不重复加同类物件 |
| 12 | `metro_c3` | **本轮改动** | R243 四部电梯旁 8 组首级踏步黄色防滑条；VMF 7,506,901 B / `C28E9952...`；BSP 24,619,267 B / `CC22F765...`；8 个 VMF yellow faces | 原“站台黄线”前提不成立：无 `func_tracktrain`/真实站台；40 个 parkingstripe 属停车楼/坡道；视觉只捕捉到一段黄色条 |
| 13 | `skyscraper_c1` | 未动 | R241 复核真实出生 `-1346.2,-1309.97,607`；黑块/白圈为湿沥青与路缘交界 | R180 的 `-13146.20` 是字体误读，不盲改 |
| 14 | `skyscraper_c2` | 未动 | 历史 R109/R127 材质/雨/街道 | 未在本轮复测 |
| 15 | `skyscraper_c3` | 未动 | R242 807 个无动画杂草静态化；BSP 23,182,884→32,163,772 B；静态 737→1,544；动态 810→3；DCT 警告 0 | 静态化收益未测 FPS；R243 未回归 |

## 下一轮优先级

R244 优先 **`metro_c2`**：先只读审计真实站台/候车区，确认是否有可证明的站台边缘、防滑或高差需求；R241 已有 6 条黄线与灯板顶棚记录，不重复做长椅/报纸/行李箱。如果前提不成立，改做 **`skyscraper_c1`** 街面层次。仍只做一张图一个高价值改动；R247 前做一次 15 图只读全量巡检。

数据来源：`reports/r243_metro_c3_final_audit.json`、`reports/r243_metro_c3_stair_nosing.json`、`reports/r243_metro_c3_final_console.log`、`reports/r243_metro_c3_camera_console.log`、`reports/r243_metro_c3_compile.log`、`reports/R243_metro_c3_楼梯首级防滑条.md`、`reports/r242_skyscraper_c3_final_audit.json`、`reports/r241_maze_alone_final_audit.json`、`reports/R232_allmaps_audit.json`。
