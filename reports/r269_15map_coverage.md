# R269 15 图覆盖表

日期：2026-12-02
本轮点名：`maze_alone`
本轮正式改动：1/15（只改 `maze_alone` VMF/BSP/NAV）
发布包：0/15（`maze_campaign.vpk` 未同步）
全图巡检：未做（R262 核心 90/90 仍是基线）

| 地图 | 本轮状态 | 最近基线 / 欠账 |
|---|---|---|
| island_c1 | 未动 | 11,467,028 B / 1,167 ents / 606 static props；海岸浪线/泡沫待做 |
| island_c2 | 未动 | 12,002,736 B / 570 ents / 173 static props；外侧海滩/泳池边待做 |
| island_c3 | 未动 | 21,105,732 B / 550 ents / 184 static props；海滩远景待做 |
| wheat_c1 | 未动 | 15,250,504 B / 1,012 ents / 1,656 static props；田埂/灌溉细节待做 |
| wheat_c2 | 未动 | 15,918,824 B / 1,034 ents / 1,680 static props；雷声人耳/闪电视角待做 |
| wheat_c3 | 未动 | 15,246,636 B / 1,005 ents / 1,658 static props；通信节点周边待做 |
| maze_alone | **本轮编译/安装/NAV/BOT 失败** | VMF `1,877,283 B / A6505289...`；BSP `10,820,162 B / C7D73896...`（424 ents / 92 props / 1,014 brushes）；NAV `325,360 B / 04379833...`（header 10,820,162）；坡顶 NAV 成立但坡脚到低区地面 `count=0`，BOT 0/3 上坡；低区入口 fail_count=3 |
| maze_c2 | 未动 | 14,465,951 B / 638 ents / 243 static props；中央坡道 NAV 路径 3 段成立，BOT 仍 0/3（累计 2 次）；`nav_txt_ok` 未做 |
| maze_c3 | 未动 | 15,805,799 B / 653 ents / 243 static props；西台 `id223`、地面 `id270`、台阶 `id888`；BOT1 只到台阶边缘 `(1809.66,1445.94,24.0313)`，未进 deck；西台 fail_count=2 |
| metro_c1 | 未动 | 14,491,418 B / 477 ents / 159 static props；PVS 仍待解压核验 |
| metro_c2 | 未动 | 24,196,524 B / 711 ents / 217 static props；站台细节待做 |
| metro_c3 | 未动 | 36,177,614 B / 634 ents / 219 static props；其他站位待做 |
| skyscraper_c1 | 未动 | 20,443,949 B / 1,121 ents / 653 static props；旧 NAV 头/旧 smoke 待复核 |
| skyscraper_c2 | 未动 | 30,763,309 B / 1,155 ents / 668 static props；z412 根因已消除，BOT 2/3；`nav_txt_ok=false` |
| skyscraper_c3 | 未动 | 23,182,648 B / 1,143 ents / 737 static props；屋顶层次待做 |

## 覆盖风险

- `maze_alone` 本轮是正式编译/安装，不是只读审计：VMF/BSP/NAV 已变更；但低区入口仍未闭环，BOT 0/3 上坡，不能写“已修复”。
- NAV 查询出现矛盾组合：`mid_to_top ok=true count=1`、`top_to_main ok=true count=21`，但 `low_to_ramp_low ok=true count=0`；说明坡体上段/坡顶有面，坡脚与低区地面仍未连接。`low_to_deck/low_to_main` 的 22/17 不能当作低区入口证据，可能绕行其它区域。
- R269 BOT 测试除目标 3 名外，t39.25 又出现 `idx=3..5` 额外 3 名 BOT；目标 BOT 1–3 的 `max_z` 仅 10.03/9.46/1.0，均未到 z88；测试器仍不稳，但目标 3 名的 50 个采样窗口可用。
- `maze_alone` 低区同类失败累计 3 次（R261/R263/R269）；`maze_c2` 2 次、`maze_c3` 西台 2 次；R270 必须换图/换测法。
- 15/15 已建、15/15 有历史实质优化；不等于 15/15 BOT/战斗/发布包全通过。
- 未闭环：`maze_alone` 低区入口、`maze_c2` 0/3 BOT、`maze_c3` 西台单 BOT、`skyscraper_c1` 旧 NAV/smoke、`skyscraper_c2` 2/3 + NAV txt、`metro_c1` PVS、7 图 NAV 头、6 图影子 BSP、6 图 DCT、`maze_campaign.vpk` 未同步 R269。

来源：`reports/R269_maze_alone_低区入口_长坡与楼板坡口.md`、`reports/r269_deck_notch_patch.json`、`reports/r269_low_entry_patch.json`、`reports/r269_pak_dct.json`、`reports/r269_nav_query_audit.json`、`reports/R269_maze_alone_westdeck_bot_audit.json`、`reports/r268_15map_coverage.md`。
