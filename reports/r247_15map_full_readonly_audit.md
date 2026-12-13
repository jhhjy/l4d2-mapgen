# R247 15 图全量只读巡检（补做）

> R247 原巡检文件实际未落盘；本文件为补做，数据在 R248 `island_c1` 湿沙改动后复核。

规范源：island/wheat/metro/skyscraper 取 `maps/campaign/`；maze 取 `maps/` 根。

| 地图 | 源 BSP | 解析 | 实体 | 静态道具 | PVS | HDR | 游戏 BSP | NAV | 包 | 最新改动 |
|---|---:|---|---:|---:|---:|---:|---|---|---|---|
| island_c1 | 19,884,764 B | OK | 1162 | 606 | 1,000,919 | 7,492,124 | OK | OK | OK | R248 湿沙（本轮） |
| island_c2 | 26,969,380 B | OK | 570 | 173 | 1,070,155 | 11,132,252 | OK | OK | OK | R246 湿沙 |
| island_c3 | 24,160,804 B | OK | 549 | 184 | 687,159 | 10,090,788 | OK | OK | OK | R237 环岛海/沙岸；R133 湿沙 |
| wheat_c1 | 47,710,160 B | OK | 1010 | 1656 | 437,259 | 22,261,404 | OK | OK | OK | R238 长降雨 |
| wheat_c2 | 47,718,184 B | OK | 1034 | 1680 | 437,259 | 22,261,404 | OK | OK | OK | R240 长降雨 |
| wheat_c3 | 47,709,028 B | OK | 1004 | 1658 | 437,259 | 22,261,404 | OK | OK | OK | R239 长降雨 |
| maze_alone | 11,364,143 B | OK | 424 | 92 | 741,921 | 5,179,032 | OK | OK | MISMATCH | R241 钢构走道 |
| maze_c2 | 14,255,748 B | OK | 638 | 243 | 786,558 | 8,776,608 | OK | OK | OK | 中央直线路线未改 |
| maze_c3 | 14,725,814 B | OK | 530 | 243 | 1,955,315 | 3,311,112 | OK | OK | OK | 中央直线路线未改 |
| metro_c1 | 14,020,877 B | OK | 480 | 159 | 2,358,668 | 5,730,060 | OK | OK | loose | R245 站台盲道钉 |
| metro_c2 | 25,327,605 B | OK | 708 | 217 | 6,306,575 | 9,037,972 | OK | OK | loose | R244 站台盲道钉 |
| metro_c3 | 24,619,267 B | OK | 634 | 219 | 5,300,143 | 9,753,032 | OK | OK | loose | R243 楼梯首级防滑条 |
| skyscraper_c1 | 20,444,545 B | OK | 1123 | 653 | 3,168,927 | 5,229,188 | OK | OK | loose | R171 消防栓等旧轮 |
| skyscraper_c2 | 22,421,270 B | OK | 1150 | 666 | 3,512,785 | 5,811,020 | OK | OK | loose | 屋顶/街面层次未做 |
| skyscraper_c3 | 32,163,772 B | OK | 332 | 1544 | 3,604,630 | 19,993,040 | OK | OK | loose | R242 杂草静态化 |

检查通过：89/90，`all_pass=false`。

## 最近 console / 终审

| 地图 | console | Map 行 | FATAL | DCT 警告 | 最新终审 |
|---|---|---:|---:|---:|---|
| island_c1 | `r248_island_c1_final_console.log` / 7,793 B | 1 | 0 | 1 | `r248_island_c1_final_audit.json` / pass=True |
| island_c2 | `r246_island_c2_final_console.log` / 7,444 B | 1 | 0 | 1 | `r246_island_c2_final_audit.json` / pass=True |
| island_c3 | `r237_island_c3_console.log` / 7,364 B | 1 | 0 | 1 | `r237_island_c3_final_audit.json` / pass=True |
| wheat_c1 | `r238_wheat_c1_final_console.log` / 6,966 B | 1 | 0 | 1 | `r238_wheat_c1_final_audit.json` / pass=True |
| wheat_c2 | `r240_wheat_c2_clean_default_console.log` / 5,188 B | 1 | 0 | 1 | `r240_wheat_c2_final_audit.json` / pass=True |
| wheat_c3 | `r239_wheat_c3_final_console.log` / 7,065 B | 1 | 0 | 1 | `r239_wheat_c3_final_audit.json` / pass=True |
| maze_alone | `r241_maze_alone_final_console.log` / 7,698 B | 1 | 0 | 0 | `r241_maze_alone_final_audit.json` / pass=True |
| maze_c2 | `r153_maze_c2_console.log` / 6,473 B | 1 | 0 | 0 | `r158_maze_c2_final_audit.json` / pass=True |
| maze_c3 | `r151_maze_c3_console.log` / 6,735 B | 1 | 0 | 0 | `r160_maze_c3_final_audit.json` / pass=True |
| metro_c1 | `r245_metro_c1_final_console.log` / 7,096 B | 1 | 0 | 0 | `r245_metro_c1_final_audit.json` / pass=True |
| metro_c2 | `r244_metro_c2_final_console.log` / 7,852 B | 1 | 0 | 0 | `r244_metro_c2_final_audit.json` / pass=True |
| metro_c3 | `r243_metro_c3_final_console.log` / 6,969 B | 1 | 0 | 0 | `r243_metro_c3_final_audit.json` / pass=True |
| skyscraper_c1 | `r127_skyscraper_c1_final_console.log` / 1,329 B | 1 | 0 | 0 | `r171_skyscraper_c1_final_audit.json` / pass=True |
| skyscraper_c2 | `r128_skyscraper_c2_final_console.log` / 2,284 B | 1 | 0 | 0 | `r172_skyscraper_c2_final_audit.json` / pass=True |
| skyscraper_c3 | `r242_skyscraper_c3_after_console.log` / 7,516 B | 1 | 0 | 0 | `r242_skyscraper_c3_final_audit.json` / pass=True |

## 已知缺口

- maze_c2/c3 仍为中央直线路线，未做折返/高差。
- skyscraper_c2 屋顶/街面层次未做。
- metro_c3 的 ENT 旧问题可能仍让 srctools 解析报错；BSP 仍可被引擎载入。
- metro/skyscraper 无战役 VPK，按 loose BSP 读取。

## 备注

- 本审计只读，未修改任何 BSP/VPK/NAV。
- island/wheat 的 `maps` 根目录同名 BSP 是旧影子副本，规范源在 `maps/campaign`。
- 三套战役包只覆盖 island/wheat/maze；metro/skyscraper 当前按 loose BSP 读取。
