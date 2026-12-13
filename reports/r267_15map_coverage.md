# R267 15 图覆盖表

日期：2026-12-02
本轮点名：`maze_c3`
本轮正式改动：0/15（只做 NAV/BOT 诊断，未改正式 VMF/BSP/NAV）
发布包：0/15（VPK 未动）
全图巡检：未做（R262 核心 90/90 仍是基线）

| 地图 | 本轮状态 | 最近基线 / 欠账 |
|---|---|---|
| island_c1 | 未动 | 11,467,028 B / 1,167 ents / 606 static props；海岸浪线/泡沫待做 |
| island_c2 | 未动 | 12,002,736 B / 570 ents / 173 static props；外侧海滩/泳池边待做 |
| island_c3 | 未动 | 21,105,732 B / 550 ents / 184 static props；海滩远景待做 |
| wheat_c1 | 未动 | 15,250,504 B / 1,012 ents / 1,656 static props；田埂/灌溉细节待做 |
| wheat_c2 | 未动 | 15,918,824 B / 1,034 ents / 1,680 static props；雷声人耳/闪电视角待做 |
| wheat_c3 | 未动 | 15,246,636 B / 1,005 ents / 1,658 static props；通信节点周边待做 |
| maze_alone | 未动 | 14,244,543 B / 530 ents / 243 static props；低区 z0 入口未打通 |
| maze_c2 | 未动 | 14,465,951 B / 638 ents / 243 static props；中央坡道 NAV 路径 3 段成立，BOT 仍 0/3（累计 2 次）；`nav_txt_ok` 未做 |
| maze_c3 | **本轮已诊断/未改** | 15,805,799 B / 653 ents / 243 static props；西台 NAV `id223` 真实存在，`ground_west id270`、台阶 `id888`；定向 3-BOT 仅 1/3 上 z24 台面，BOT2 z8、BOT3 台阶边缘 z24 |
| metro_c1 | 未动 | 14,491,418 B / 477 ents / 159 static props；PVS 仍待解压核验 |
| metro_c2 | 未动 | 24,196,524 B / 711 ents / 217 static props；站台细节待做 |
| metro_c3 | 未动 | 36,177,614 B / 634 ents / 219 static props；其他站位待做 |
| skyscraper_c1 | 未动 | 20,443,949 B / 1,121 ents / 653 static props；旧 NAV 头/旧 smoke 待复核 |
| skyscraper_c2 | 未动 | 30,763,309 B / 1,155 ents / 668 static props；z412 根因已消除，BOT 2/3；`nav_txt_ok=false` |
| skyscraper_c3 | 未动 | 23,182,648 B / 1,143 ents / 737 static props；屋顶层次待做 |

## 覆盖风险

- `maze_c3` 的“西台控制面 0”已证实是同一 NAV 面内查询的误读：`west_deck` 实际为 `id223`，不能据此判定西台不可走；真正欠账是 3-BOT 只有 1/3 到台面，BOT2/3 卡在台阶，原因未确认。
- `maze_c2` 同类 BOT 失败已 2 次（4 级台阶、连续坡道），R268 不再连续第三轮只做该图；若要回头，先改 BOT 测法。
- R258–R265 连续 8 轮围绕 `skyscraper_c2/c1/c3`，R266 换 `maze_c2`，R267 换 `maze_c3`；换图规则继续保留。
- 15/15 已建、15/15 有历史实质优化；不等于 15/15 BOT/战斗/发布包全通过。
- 未闭环：`maze_alone` 低区入口、`maze_c2` 0/3 BOT、`maze_c3` 西台 1/3 BOT、`skyscraper_c1` 旧 NAV/smoke、`skyscraper_c2` 2/3 + NAV txt、`metro_c1` PVS、7 图 NAV 头、6 图影子 BSP、6 图 DCT。
