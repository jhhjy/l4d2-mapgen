# R270 15 图覆盖表

日期：2026-12-02
本轮点名：`maze_c2`
本轮正式改动：0/15（只读 BOT 测法复核，未改 VMF/BSP/NAV/VPK）
发布包：0/15（`maze_campaign.vpk` 仍为旧包 `76,875,312 B / C92F0B34...`，未同步）
全图巡检：未做（R262 核心 90/90 仍是历史基线）

| 地图 | 本轮状态 | 最近基线 / 欠账 |
|---|---|---|
| island_c1 | 未动 | 11,467,028 B / 1,167 ents / 606 static props；海岸浪线/泡沫待做 |
| island_c2 | 未动 | 12,002,736 B / 570 ents / 173 static props；外侧海滩/泳池边待做 |
| island_c3 | 未动 | 21,105,732 B / 550 ents / 184 static props；海滩远景待做 |
| wheat_c1 | 未动 | 15,250,504 B / 1,012 ents / 1,656 static props；田埂/灌溉细节待做 |
| wheat_c2 | 未动 | 15,918,824 B / 1,034 ents / 1,680 static props；雷声人耳/闪电视角待做 |
| wheat_c3 | 未动 | 15,246,636 B / 1,005 ents / 1,658 static props；通信节点周边待做 |
| maze_alone | 未动 | R269 基线：VMF `1,877,283 B / A6505289...`；BSP `10,820,162 B / C7D73896...`（424 ents / 92 props / 1,014 brushes）；NAV `325,360 B / 04379833...`；坡顶 NAV 成立但坡脚到低区地面 `count=0`，BOT 0/3；低区入口 fail_count=3 |
| maze_c2 | **本轮只读 BOT 测法复核（未改正式文件）** | VMF `1,832,851 B / 4F96AE53...`；BSP `14,465,951 B / 587656D7...`（638 ents / 243 props）；NAV `204,973 B / 34F3238E...`；V5 `test_valid=true`、目标 BOT1–3 全部 0/3，`max_z=0.0313`，无人进入 area `865/406`；`bots_reached_deck=0`；fail_count=3；根因未确认 |
| maze_c3 | 未动 | 15,805,799 B / 653 ents / 243 static props；西台 `id223`、地面 `id270`、台阶 `id888`；BOT1 只到台阶边缘 `(1809.66,1445.94,24.0313)`，未进 deck；西台 fail_count=2 |
| metro_c1 | 未动 | 14,491,418 B / 477 ents / 159 static props；PVS 仍待解压核验 |
| metro_c2 | 未动 | 24,196,524 B / 711 ents / 217 static props；站台细节待做 |
| metro_c3 | 未动 | 36,177,614 B / 634 ents / 219 static props；其他站位待做 |
| skyscraper_c1 | 未动 | 20,443,949 B / 1,121 ents / 653 static props；旧 NAV 头/旧 smoke 待复核 |
| skyscraper_c2 | 未动 | 30,763,309 B / 1,155 ents / 668 static props；z412 根因已消除，BOT 2/3；`nav_txt_ok=false` |
| skyscraper_c3 | 未动 | 23,182,648 B / 1,143 ents / 737 static props；屋顶层次待做 |

## 覆盖风险

- R270 是只读复核：正式 `maze_c2` VMF/BSP/NAV 与 R266 完全同哈希，不能写成“坡道已修复”或“BOT 已通过”。
- V5 的 0/3 是干净测法结果：无感染者、无换图、无 Tank、host 始终在台面；但额外 idx4 是引擎补位，不计目标；目标 BOT1–3 全部 `max_z=0.0313`，没有任何一个进入 area `865/406`。
- NAV 路径 `181→865→406→1256` 成立，U 台中间通带 `x1840..2000 / y1441..1580` 无实体 brush；BOT 停在 y1246–1441，坡脚 y1580，停点根因仍未确认，不能把 0/3 直接归因于某一块 brush。
- `maze_c2` BOT 同类失败累计 3 次（R266 两次 + R270 干净复核一次）；按协议 R271 必须换图，优先 `metro_c1` PVS 或 `skyscraper_c1` 旧 NAV/smoke。
- 未闭环：`maze_alone` 低区入口、`maze_c2` 0/3 BOT、`maze_c3` 西台单 BOT、`skyscraper_c1` 旧 NAV/smoke、`skyscraper_c2` 2/3 + NAV txt、`metro_c1` PVS、7 图 NAV 头、6 图影子 BSP、6 图 DCT、`maze_campaign.vpk` 未同步 R269。
- 15/15 已建、15/15 有历史实质优化；不等于 15/15 BOT/战斗/发布包全通过。

来源：`reports/R270_maze_c2_bot_method_review.md`、`reports/R270_maze_c2_bot_method_audit_v5.json`、`reports/R270_c2_center_geom_audit.json`、`reports/R270_formal_hashes.json`、`reports/r269_15map_coverage.md`。
