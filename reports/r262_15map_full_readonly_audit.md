# R262 15 图全量只读巡检

> 15 轮节点巡检；只读，未编译、未修改任何 BSP/NAV/VPK。

规范源：island/wheat/metro/skyscraper 取 `maps/campaign/`；maze 取 `maps/` 根。

核心检查：**90/90**，`all_pass=true`。

| 地图 | 源 BSP | 解析 | 实体 | 静态道具 | PVS | HDR | 游戏 BSP | NAV | 包 | 最近改动 |
|---|---:|---|---:|---:|---:|---:|---|---|---|---|
| island_c1 | 19,884,764 B | OK | 1162 | 606 | 1,000,919 | 7,492,124 | OK | OK | OK | R248 湿沙岸线 |
| island_c2 | 26,969,380 B | OK | 570 | 173 | 1,070,155 | 11,132,252 | OK | OK | OK | R246 湿沙岸线 |
| island_c3 | 24,160,804 B | OK | 549 | 184 | 687,159 | 10,090,788 | OK | OK | OK | R237 环岛海/沙岸；R133 湿沙 |
| wheat_c1 | 47,710,160 B | OK | 1010 | 1656 | 437,259 | 22,261,404 | OK | OK | OK | R238 长降雨 |
| wheat_c2 | 47,718,184 B | OK | 1034 | 1680 | 437,259 | 22,261,404 | OK | OK | OK | R240 长降雨 |
| wheat_c3 | 47,709,028 B | OK | 1004 | 1658 | 437,259 | 22,261,404 | OK | OK | OK | R239 长降雨 |
| maze_alone | 10,543,668 B | OK | 424 | 92 | 738,658 | 5,178,060 | OK | OK | OK | R261 连续钢坡 + 坡顶 landing |
| maze_c2 | 14,288,433 B | OK | 638 | 243 | 786,558 | 8,782,136 | OK | OK | OK | R255 NAV 重建 + U 台 BOT |
| maze_c3 | 15,805,799 B | OK | 653 | 243 | 1,955,250 | 7,423,608 | OK | OK | OK | R256 NAV 重建 + 低台 BOT |
| metro_c1 | 14,020,877 B | OK | 480 | 159 | 2,358,668 | 5,730,060 | OK | OK | loose | R245 站台盲道钉 |
| metro_c2 | 25,327,605 B | OK | 708 | 217 | 6,306,575 | 9,037,972 | OK | OK | loose | R244 站台盲道钉 |
| metro_c3 | 24,619,267 B | OK | 634 | 219 | 5,300,143 | 9,753,032 | OK | OK | loose | R243 楼梯首级防滑条 |
| skyscraper_c1 | 20,444,545 B | OK | 1123 | 653 | 3,168,927 | 5,229,188 | OK | OK | loose | R171 消防栓等旧轮 |
| skyscraper_c2 | 30,766,993 B | OK | 1155 | 668 | 3,521,194 | 18,702,268 | OK | OK | loose | R260 检修口视觉收口 |
| skyscraper_c3 | 32,163,772 B | OK | 332 | 1544 | 3,604,630 | 19,993,040 | OK | OK | loose | R242 杂草静态化 |

## 核心失败项

- 无。

## 债务诊断（不计入核心 90 项）

- island_c1 根目录影子 BSP 与 campaign 规范源不一致：10,855,368 B / DEA6D8DF0915BDAC vs 19,884,764 B / 4CB1C262C7E7F71C
- island_c1 NAV 头 bsp_size=6071008，源 BSP=19884764，差值=13813756
- island_c1 BSP 内 PAK 有 3 条但无 DCT
- island_c2 根目录影子 BSP 与 campaign 规范源不一致：11,502,616 B / 0DB4831EFECE01D5 vs 26,969,380 B / 7D5CB9AD5C65593B
- island_c2 NAV 头 bsp_size=6381212，源 BSP=26969380，差值=20588168
- island_c2 BSP 内 PAK 有 3 条但无 DCT
- island_c3 根目录影子 BSP 与 campaign 规范源不一致：10,127,976 B / 263107FEFC555AD6 vs 24,160,804 B / 65A40D10FE7F932B
- island_c3 NAV 头 bsp_size=9476484，源 BSP=24160804，差值=14684320
- island_c3 BSP 内 PAK 有 3 条但无 DCT
- wheat_c1 根目录影子 BSP 与 campaign 规范源不一致：14,910,344 B / 999426C4C857A89C vs 47,710,160 B / D0F43C4938FC01EA
- wheat_c1 NAV 头 bsp_size=14934051，源 BSP=47710160，差值=32776109
- wheat_c1 BSP 内 PAK 有 2 条但无 DCT
- wheat_c2 根目录影子 BSP 与 campaign 规范源不一致：14,917,284 B / E13D6B65CBCD4AA5 vs 47,718,184 B / 07F53A3CC5AED85E
- wheat_c2 NAV 头 bsp_size=8217028，源 BSP=47718184，差值=39501156
- wheat_c2 BSP 内 PAK 有 2 条但无 DCT
- wheat_c3 根目录影子 BSP 与 campaign 规范源不一致：14,863,180 B / CE962B00BC181567 vs 47,709,028 B / F76B5B34D9CF8969
- wheat_c3 NAV 头 bsp_size=8217028，源 BSP=47709028，差值=39492000
- wheat_c3 BSP 内 PAK 有 2 条但无 DCT
- skyscraper_c1 NAV 头 bsp_size=25638724，源 BSP=20444545，差值=-5194179

## 正式 console / 终审

| 地图 | console | Map 行 | credits | FATAL | DCT 警告 | bad lines | 最新终审 |
|---|---|---:|---:|---:|---:|---:|---|
| island_c1 | `r248_island_c1_final_console.log` / 7,793 B | 1 | 0 | 0 | 1 | 0 | `r248_island_c1_final_audit.json` / pass=True |
| island_c2 | `r246_island_c2_final_console.log` / 7,444 B | 1 | 0 | 0 | 1 | 0 | `r246_island_c2_final_audit.json` / pass=True |
| island_c3 | `r237_island_c3_console.log` / 7,364 B | 1 | 0 | 0 | 1 | 0 | `r237_island_c3_final_audit.json` / pass=True |
| wheat_c1 | `r238_wheat_c1_final_console.log` / 6,966 B | 1 | 0 | 0 | 1 | 0 | `r238_wheat_c1_final_audit.json` / pass=True |
| wheat_c2 | `r240_wheat_c2_clean_default_console.log` / 5,188 B | 1 | 0 | 0 | 1 | 0 | `r240_wheat_c2_final_audit.json` / pass=True |
| wheat_c3 | `r239_wheat_c3_final_console.log` / 7,065 B | 1 | 0 | 0 | 1 | 0 | `r239_wheat_c3_final_audit.json` / pass=True |
| maze_alone | `r261_maze_alone_formal_smoke.log` / 7,794 B | 1 | 0 | 0 | 0 | 0 | `r241_maze_alone_final_audit.json` / pass=True |
| maze_c2 | `r255_maze_c2_bot_console.log` / 25,707 B | 0 | 0 | 0 | 0 | 0 | `r249_maze_c2_final_audit.json` / pass=True |
| maze_c3 | `r256_maze_c3_bot_console.log` / 26,824 B | 0 | 0 | 0 | 0 | 0 | `r250_maze_c3_final_audit.json` / pass=True |
| metro_c1 | `r245_metro_c1_final_console.log` / 7,096 B | 1 | 0 | 0 | 0 | 0 | `r245_metro_c1_final_audit.json` / pass=True |
| metro_c2 | `r244_metro_c2_final_console.log` / 7,852 B | 1 | 0 | 0 | 0 | 0 | `r244_metro_c2_final_audit.json` / pass=True |
| metro_c3 | `r243_metro_c3_final_console.log` / 6,969 B | 1 | 0 | 0 | 0 | 0 | `r243_metro_c3_final_audit.json` / pass=True |
| skyscraper_c1 | `r127_skyscraper_c1_final_console.log` / 1,329 B | 1 | 0 | 0 | 0 | 0 | `r171_skyscraper_c1_final_audit.json` / pass=True |
| skyscraper_c2 | `r260_skyscraper_c2_formal_smoke.log` / 6,052 B | 1 | 0 | 0 | 0 | 0 | `r251_skyscraper_c2_final_audit.json` / pass=True |
| skyscraper_c3 | `r242_skyscraper_c3_after_console.log` / 7,516 B | 1 | 0 | 0 | 0 | 0 | `r242_skyscraper_c3_final_audit.json` / pass=True |

## 已知缺口

- maze_alone 低区 z0 入口仍未打通；R261 只证明坡面中段→z192 走道。
- maze_c2 1/3 BOT 留地面；maze_c3 西台控制面 0。
- metro_c1 PVS 字节长度 2,358,668 B，旧 PVS=0 结论已过时；是否全零仍需解压核验。
- wheat_c2 BSP 内无 DCT、正式 console 有 missing stringtable 警告，未解决。
- skyscraper_c2 R260 未验收，BOT 1/3 严格 z400、2/3 z412。
- skyscraper_c1 NAV 头仍 25,638,724 与 BSP 20,444,545 不一致，缺近期正式 smoke。
- island/wheat 六图 NAV 头仍是旧 BSP 尺寸；根目录同图影子 BSP 也仍是旧版。

## 备注

- 核心 90 项与 R247 口径一致：3 包存在 + 3 包条目 + 每图 5 项（源/游戏/解析/哈希/NAV）+ 9 个包内 BSP 哈希。
- NAV 头偏移是历史债务诊断，不计入核心 90 项；BOT 回归仍以各图 bot audit 为准。
- 本审计只读，未修改任何 BSP/VPK/NAV。
