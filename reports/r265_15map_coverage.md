# R265 15 图覆盖表

日期：2026-12-02
本轮点名：`skyscraper_c2`
本轮正式改动：1/15
发布包：0/15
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
| maze_c2 | 未动 | 14,288,433 B / 638 ents / 243 static props；BOT 1/3 在地面，下轮候选 |
| maze_c3 | 未动 | 15,805,799 B / 923 ents / 243 static props；西台控制面 `0` |
| metro_c1 | 未动 | 14,491,418 B / 477 ents / 159 static props；PVS 仍待解压核验 |
| metro_c2 | 未动 | 24,196,524 B / 711 ents / 217 static props；站台细节待做 |
| metro_c3 | 未动 | 36,177,614 B / 634 ents / 219 static props；其他站位待做 |
| skyscraper_c1 | 未动 | 20,443,949 B / 1,121 ents / 653 static props；旧 NAV 头/旧 smoke 待复核 |
| skyscraper_c2 | **本轮已改** | 30,763,309 B / 1,155 ents / 668 static props；z412 根因已消除，BOT 2/3；`nav_txt_ok=false` |
| skyscraper_c3 | 未动 | 23,182,648 B / 1,143 ents / 737 static props；屋顶层次待做 |

## 覆盖风险

- R258–R265 连续 8 轮围绕 `skyscraper_c2/c1/c3`；R266 必须换图，优先 `maze_c2` 1/3 BOT 或 `maze_c3` 西台。
- 15/15 已建、15/15 有历史实质优化；不等于 15/15 BOT/战斗/发布包全通过。
- 未闭环：`maze_alone` 低区入口、`maze_c2` 1/3 BOT、`maze_c3` 西台、`skyscraper_c1` 旧 NAV/smoke、`skyscraper_c2` 2/3 + NAV txt、`metro_c1` PVS、7 图 NAV 头、6 图影子 BSP、6 图 DCT。
