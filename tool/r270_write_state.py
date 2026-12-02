# -*- coding: utf-8 -*-
# R270 收尾：写入 state/plan/覆盖表/正式报告/哈希与资源记录。
# 只追加 Markdown 与 JSON，不改 VMF/BSP/NAV/VPK；字符串统一 UTF-8 无 BOM。
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"

R270_STATE = """## R270 maze_c2 BOT 测法复核（2026-12-02 09:07–09:32）

- 目标图：`maze_c2`；正式改动 0/15（只读 BOT 测法复核，未改 VMF/BSP/NAV/VPK）；发布包 0/15（`maze_campaign.vpk` 未同步）；未做全图巡检。
- 前置：state 顶部 R269，`next_action` 为 R270 `maze_c2` 只读测法复核；到轮无锁、无 `left4dead2/vbsp/vvis/vrad` 残留；C/D 空间充足。开始可用内存未写入 `r270_preflight.json`（预检目测充足，未留下精确数值），不补猜。console 既有噪声 `Invalid counterterrorist spawnpoint` 与 `Unable to access ChromeHTMLController`，无 FATAL/Engine Error/LEAK 类命中。
- 正式基线：VMF `1,832,851 B / 4F96AE53557909279EEFE0159DC5C0C960F52BE30BFC6383D0A25EA77F1D0558`；BSP `14,465,951 B / 587656D76006C1469E74840529BC04FDB6E4B3B66E9F4EB579F4B2307324F836`；NAV `204,973 B / 34F3238E50B1B539C1C1CF27F4DF1AAF07B8E14D09B35FF14657538934B607BE`；工程/游戏 BSP/NAV 同哈希；实体 638、静态道具 243；正式文件本轮一字节未改。
- 测法迭代：V1 `_r270_bot_probe` 一次 F12 发 3 个 `sb_add`，登记 8 个 `R270_BOT_NEW`，其中混入 Tank/特殊感染者，`MAZE_BOSS_TANK` 两次并把 host 抓走，无效；V2 只补 1 名 BOT、`full_team=false`，无效；V3 恢复 3 个 `sb_add`、`GetTeam()==2` 过滤并禁 boss，但 host 只在 t12 切台一次，3 名目标 BOT 被锚在旧地面、z0，`test_valid=false`；V4 host 每 tick 钉住、target 仍 0/3，BOT1 `max_z=16.0313`；V5 为当前最干净版本：host 开局钉 `(1920,1680,32)` 的 U 台南横台，BOT 从北侧地面出生。
- V5 结果：`test_valid=true`、`bot_pass=false`、`pass=false`、`failure_class=never_entered_ramp_area`；目标 ID `[1,2,3]` 全部 0/3，`max_z` 全部 0.0313；最终 BOT1 `(1864.76,1441.88,0.03125)`、BOT2 `(1890.35,1354.58,0.03125)`、BOT3 `(2030.96,1246.86,0.03125)`；`entered_ramp_area=false`；`unique_area_ids` 分别 `[181,360]`、`[181]`、`[23,280]`，没有任何一个进入 area `865/406`；`bots_reached_deck=0`。额外 idx4 不计目标，`survivor_count_max=5`、`bot_new_count=4`、`extra_bot_ids=[4]`；`key_f12_count=1`、`sb_add_done=true`、`full_team=true`。
- host/console：`host_at_deck=true`、host 最终 `(1920,1680,32)` area `1256`；`host_changelevel_count=0`、`credits_count=0`、`wrong_map=false`、`console_bad_pre/post=[]`、`boss_tank_count=0`、`special_kill_lines=[]`、`changelevel_disabled=true`。BOT 不是完全冻结：BOT1/2/3 水平位移约 138/62/74 单位；`ai_control_ok=false` 仅因 V5 没有地面阶段，不能当作 BOT 冻结证据。
- NAV：`nav_query_ok=true`、`path_ok=true`；`ground_center=181`、`ground_bot0=360`、`ground_bot1=181`、`ground_bot2=280`、`ramp_low=865 c=1925,1587.5,8.12248`、`ramp_mid/high=406 c=1925,1625,24.1225`、`deck=1256 c=1875,1675,32.0313`、`deck_edge=1217 c=1800,1637.5,32.0313`；`ground_center_to_deck count=3`、`ground_bot0_to_deck count=4`、`ground_bot1_to_deck count=3`、`ground_bot2_to_deck count=4`、`ground_center_to_ramp_low count=1`。路径成立，但 BOT 没有走进去。
- 几何审计（只读）：U 台两侧实体墙 `x1760..1840 / x2000..2080`、`y1424..1640`、`z0..32`；坡道 `r266_center_ramp` `x1880..1960 / y1580..1640 / z0..32`，北端 z8、南端 z32；南横台 `x1760..2080 / y1640..1720 / z0..32`；`x1840..2000` 的中间通带在 `y1441..1580` 没有实体 brush。BOT 停在 y1246–1441，坡脚 y1580，因此 0/3 不能简单归因于某一块 brush，根因仍未确认，不能写“坡道已修复”。
- 判定：`maze_c2` BOT 同类失败 R266 已有 2 次，加 R270 干净复核 1 次，记 `fail_count=3`；本轮未编译，因此没有 VBSP/VVIS/VRAD 退出码与 leak 日志，不能把测试结果当几何验证。
- 资源/清理：结束可用 5,361.7 MB / 16,010.8 MB；C 133,645,709,312 B、D 195,005,829,120 B 空闲；无游戏/编译残留。探针与失败截图归档 `D:\\L4D2_Work\\r270_probe_archive_20261202-092602`（26 个文件）后从工程 `maps` 删除；保留 V5 A/B/C 三张截图；正式文件未改；锁已释放。
- 回收站：清理前 C 3,601 文件 / 1,438,607,660 B、D 1,643 文件 / 970,333,790 B；`Clear-RecycleBin C/D` 后台作业均 20 秒超时停止；复核 C 3,603 文件 / 1,438,608,175 B、D 1,643 文件 / 970,333,790 B，**C/D 均未清空**，不虚报。
- next_action：R271 按协议换图，优先 `metro_c1` PVS 解压核验，或 `skyscraper_c1` 旧 NAV/正式 smoke；`maze_c2` 回头做必须先做坡道入口的单变量几何，不能重复本轮同一测法；发布卫生另排一轮。
- 报告：`reports/R270_maze_c2_bot_method_review.md`；覆盖 `reports/r270_15map_coverage.md`；审计 `R270_maze_c2_bot_method_audit*.json`、`R270_c2_center_geom_audit.json`、`R270_formal_hashes.json`。
- 信心指数：6.5/10（V5 干净 0/3、正式同哈希、NAV 路径、几何审计是硬证据；额外 idx4、BOT 停点根因未确认、未改图未编译、无坡体近景同机位、回收站未清空是扣分项）。
"""

R270_PLAN = """## R270 maze_c2 BOT 测法复核（2026-12-02 09:07–09:32）

- 决策：按 R269 `next_action` 换 `maze_c2`，本轮只做 BOT 测法复核，不改几何、不编译；目标是先证明/否证“BOT 冻结”是测试器问题，再决定是否动坡道。
- 测法迭代：V1 8 个 BOT 混入 Tank/特殊感染者并被 boss 抓 host；V2 只 1 个 BOT；V3 4 BOT/5 幸存者、host 只切台一次、`test_valid=false`；V4 host 每 tick 钉住仍 0/3，BOT1 `max_z=16.0313`；V5 host 开局钉台、3 次 `sb_add`、team=2 过滤、禁 boss、清特殊感染者，测试有效。
- V5：`test_valid=true / bot_pass=false / pass=false / failure_class=never_entered_ramp_area`；目标 BOT1–3 全部 0/3，`max_z=0.0313`，最终 `(1864.76,1441.88,0.03125)/(1890.35,1354.58,0.03125)/(2030.96,1246.86,0.03125)`，`entered_ramp_area=false`，`bots_reached_deck=0`；额外 idx4 不计目标。host 钉住、无换图、无 Tank、`console_bad_pre/post=[]`。
- NAV/几何：`181→865→406→1256` 路径成立，`ground_center_to_deck count=3`；U 台侧墙、坡道、南横台 bbox 已审计，`x1840..2000 / y1441..1580` 无实体 brush；BOT 停在坡脚前，根因未确认，不能归因于单面墙。
- 学到：`sb_add` 3 次会得到 3 名目标 BOT，但引擎 t4 左右补 1 名，必须只把 idx1–3 当目标；V1 的 8 个 BOT 是 team 过滤缺失导致 Tank/特殊感染者混入；`maze_boss_trigger` 必须禁用；host 从地面瞬移到台面会把 BOT 锚在旧地面，V5 的“host 开局在台面”更干净。
- 正式文件：VMF/BSP/NAV 与 R266 完全同哈希，工程/游戏 BSP/NAV 同哈希；未编译、未改 VPK；`maze_c2` BOT fail_count=3。
- 下一步：R271 换 `metro_c1` PVS 解压核验或 `skyscraper_c1` 旧 NAV/smoke；`maze_c2` 回头做必须先改坡道入口单变量几何，并做坡体近景同机位；发布卫生另排。
- 报告/覆盖：`reports/R270_maze_c2_bot_method_review.md`、`reports/r270_15map_coverage.md`；审计 `R270_maze_c2_bot_method_audit_v5.json`、`R270_c2_center_geom_audit.json`、`R270_formal_hashes.json`。
- 信心指数：6.5/10（0/3 与正式同哈希是硬证据；额外 BOT、根因未确认、未编译、无近景、回收站未清空扣分）。
"""

COVERAGE = """# R270 15 图覆盖表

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
"""

REPORT = """# R270 maze_c2 BOT 测法复核报告

日期：2026-12-02 09:07–09:32（Asia/Shanghai）
目标：`maze_c2` 中央庭院坡道；本轮只做 BOT 测法复核，不改几何、不编译。

## 结论

- 本轮没有修改正式 `maze_c2` VMF/BSP/NAV，也没有编译或改 VPK。
- V5 是干净有效版本：`test_valid=true`、`bot_pass=false`、`pass=false`、`failure_class=never_entered_ramp_area`。
- 3 名目标 BOT 全部 0/3，`max_z` 均为 `0.0313`，没有任何一个进入坡道 area `865/406`，`bots_reached_deck=0`。
- 因此本轮只能证明“干净测法下 BOT 仍未上坡”，不能证明“坡道几何已修复”；根因仍未确认。
- `maze_c2` BOT 同类失败累计 `fail_count=3`（R266 两次 + R270 一次）；按协议下一轮换图。

## 前置与正式基线

- state 顶部为 R269，`next_action` 要求 R270 做 `maze_c2` BOT 测法复核；到轮无锁、无 `left4dead2/vbsp/vvis/vrad` 残留。
- 开始可用内存未写入 `r270_preflight.json`，只有预检目测“充足”，不补猜精确值；结束可用 5,361.7 MB / 16,010.8 MB。
- 正式 `maze_c2`：
  - VMF `1,832,851 B / 4F96AE53557909279EEFE0159DC5C0C960F52BE30BFC6383D0A25EA77F1D0558`
  - BSP `14,465,951 B / 587656D76006C1469E74840529BC04FDB6E4B3B66E9F4EB579F4B2307324F836`，实体 638、静态道具 243
  - NAV `204,973 B / 34F3238E50B1B539C1C1CF27F4DF1AAF07B8E14D09B35FF14657538934B607BE`
  - 工程与游戏 BSP/NAV 同哈希；正式文件 R270 一字节未改。

## 测法迭代

| 版本 | 测法 | 结果 | 判定 |
|---|---|---|---|
| V1 | 一次 F12 发 3 个 `sb_add`，未做 team 过滤 | 登记 8 个 BOT，混入 Tank/特殊感染者；`MAZE_BOSS_TANK` 两次，host 被抓 | 无效 |
| V2 | 一次 F12 只发 1 个 `sb_add` | 只补到 1 名 BOT，`full_team=false` | 无效 |
| V3 | 3 个 `sb_add`、team=2 过滤、禁 boss；host 只在 t12 切台一次 | 5 名幸存者/4 BOT，目标 0/3，BOT 被锚在旧地面 z0 | `test_valid=false` |
| V4 | host 每 tick 钉住，3 个 `sb_add`、team=2 过滤、boss 隔离 | 目标 0/3，BOT1 `max_z=16.0313`，未进 ramp area | 测试有效但 0/3 |
| V5 | host 开局钉 U 台南横台 `(1920,1680,32)`，BOT 从北侧地面出生；3 个 `sb_add`、team=2 过滤、禁 boss、持续清特殊感染者 | 目标 0/3，`max_z=0.0313`，`entered_ramp_area=false` | 最终干净版本 |

V1 的教训是：`player` 类实体没有按队伍过滤，Tank/特殊感染者会被当成 BOT；`maze_boss_trigger` 位于 y2440..2680，不禁止会把 BOT 引到南侧并召 Tank。V2 的教训是：`sb_add` 一次只补 1 名幸存者。V3 的教训是：host 从地面瞬移到台面会把 BOT 锚在旧地面。V5 采用“host 开局在台面”，避免瞬移锚定。

## V5 结果

- `test_valid=true`、`bot_pass=false`、`pass=false`、`failure_class=never_entered_ramp_area`。
- 目标 BOT ID `[1,2,3]`，全部 `reached_deck_area=false`，`bots_reached_deck=0`。
- 最终坐标：
  - BOT1 `(1864.76,1441.88,0.03125)`，`unique_area_ids=[181,360]`
  - BOT2 `(1890.35,1354.58,0.03125)`，`unique_area_ids=[181]`
  - BOT3 `(2030.96,1246.86,0.03125)`，`unique_area_ids=[23,280]`
- `max_z` 全部 `0.0313`；`entered_ramp_area=false`；没有任何一个进入 area `865/406`。
- BOT 不是完全冻结：BOT1/2/3 的水平位移约 138/62/74 单位；`ai_control_ok=false` 仅因 V5 没有地面阶段，不能当作冻结证据。
- 额外 idx4 是引擎补位，不计目标；`survivor_count_max=5`、`bot_new_count=4`、`extra_bot_ids=[4]`；`key_f12_count=1`、`sb_add_done=true`、`full_team=true`。
- host：最终 `(1920,1680,32)` area `1256`，`host_at_deck=true`；`host_changelevel_count=0`、`credits_count=0`、`wrong_map=false`。
- console：`console_bad_pre=[]`、`console_bad_post=[]`、`boss_tank_count=0`、`special_kill_lines=[]`；既有噪声为 `Invalid counterterrorist spawnpoint` 8 条与 `Unable to access ChromeHTMLController` 17/19 条，不当作 FATAL/LEAK。

## NAV 与几何审计

- `nav_query_ok=true`、`path_ok=true`。
- area：`ground_center=181`、`ground_bot0=360`、`ground_bot1=181`、`ground_bot2=280`、`ramp_low=865 c=1925,1587.5,8.12248`、`ramp_mid/high=406 c=1925,1625,24.1225`、`deck=1256 c=1875,1675,32.0313`、`deck_edge=1217 c=1800,1637.5,32.0313`。
- 路径计数：`ground_center_to_deck count=3`、`ground_bot0_to_deck count=4`、`ground_bot1_to_deck count=3`、`ground_bot2_to_deck count=4`、`ground_center_to_ramp_low count=1`。
- 几何：U 台两侧实体墙 `x1760..1840 / x2000..2080`、`y1424..1640`、`z0..32`；坡道 `r266_center_ramp` `x1880..1960 / y1580..1640 / z0..32`，北端 z8、南端 z32；南横台 `x1760..2080 / y1640..1720 / z0..32`。
- `x1840..2000` 的中间通带在 `y1441..1580` 没有实体 brush；BOT 停在 y1246–1441，坡脚 y1580。停点没有直接对应的单块挡墙，0/3 的根因仍未确认，不能把 0/3 归因于某面墙。

## 资源、清理与回收站

- 结束可用 5,361.7 MB / 16,010.8 MB；C 133,645,709,312 B、D 195,005,829,120 B 空闲；无游戏/编译残留。
- 临时探针 `_r270_bot_probe*` 与 V1–V4 失败截图归档 `D:\\L4D2_Work\\r270_probe_archive_20261202-092602`（26 个文件）；工程 `maps` 已无 `_r270*`；保留 V5 A/B/C 三张截图。
- 回收站：清理前 C 3,601 文件 / 1,438,607,660 B、D 1,643 文件 / 970,333,790 B；`Clear-RecycleBin C/D` 后台作业均 20 秒超时停止；复核 C 3,603 文件 / 1,438,608,175 B、D 1,643 文件 / 970,333,790 B，**C/D 均未清空**，不虚报。
- 正式文件未改，`maze_campaign.vpk` 仍为旧包 `76,875,312 B / C92F0B3480B8CCC0A76EC0D87B181575434FE7F94134C51F5E330516E6467BEC`，未同步 R269。

## 证据

- `reports/R270_maze_c2_bot_method_audit.json`、`..._v2.json`、`..._v3.json`、`..._v4.json`、`..._v5.json`
- `reports/R270_bot_probe_bsp_v5.json`、`reports/R270_bot_manifest_v5.json`
- `reports/R270_maze_c2_bot_console_v5.log`（约 35,234 B）
- `reports/R270_c2_center_geom_audit.json`
- `reports/R270_formal_hashes.json`、`reports/R270_end_resources.json`
- `reports/R270_maze_c2_bot_ground_a_v5.png` 1,445,411 B / `282753E6...`；`..._deck_b_v5.png` 1,554,804 B / `D26388B3...`；`..._deck_c_v5.png` 1,582,396 B / `CA0AB3A0...`（均 1280×720；B/C 可见 host 在台面、Rochelle 在台下地面，未形成坡体近景同机位）
- 备份：`D:\\L4D2_Work\\r270_maze_c2_botmethod_20261202-090712`（正式改前 VMF/BSP/NAV/console）；`D:\\L4D2_Work\\R270_bot_backup_20261202-090937` 及 `..._v2_20261202-091538`、`..._v3_20261202-091822`、`..._v4_20261202-092059`、`..._v5_20261202-092256`

## 下一步

- R271 换图：优先 `metro_c1` PVS 解压核验，或 `skyscraper_c1` 旧 NAV/正式 smoke。
- `maze_c2` 回头做时，必须先做坡道入口单变量几何（例如坡脚连接/入口宽度/walkable 条件），并做坡体近景同机位对照；不能重复本轮同一测法。
- 发布卫生另排一轮：7 图 NAV 头、6 图影子 BSP、6 图 DCT、`maze_campaign.vpk` 同步。

## 信心指数

6.5/10。扣分项：V5 有 1 名引擎补位 BOT（已排除目标）、BOT 停点根因未确认、本轮未改图未编译、无坡体近景同机位、回收站未清空。
"""


def write_text(path: Path, text: str):
    # 统一 UTF-8 无 BOM；Markdown 不是 VMF，不需要字节级保留。
    path.write_text(text, encoding="utf-8", newline="")


def update_state():
    path = REPORTS / "r88_autopilot_state.md"
    text = path.read_text(encoding="utf-8")
    new_top = (
        "- 最新轮次：R270 `maze_c2` BOT 测法复核（只读，0 正式改动）。V5 干净测法下 3 名目标 BOT 全部 0/3，"
        "`max_z=0.0313`，无人进入坡道 area `865/406`，`bots_reached_deck=0`；正式 VMF/BSP/NAV 与 R266 同哈希，"
        "未编译、未改 VPK；`maze_c2` BOT 同类失败 fail_count=3，根因未确认。next_action 转 `metro_c1` PVS 或 "
        "`skyscraper_c1` 旧 NAV/smoke（见文末 R270 段）。"
    )
    text, n1 = re.subn(r"^- 最新轮次：.*$", new_top, text, count=1, flags=re.M)
    new_weak = (
        "- 当前最弱项：`maze_c2` V5 干净 3-BOT 仍 0/3（`max_z=0.0313`，无人进入 area `865/406`，fail_count=3，根因未确认）；"
        "`maze_alone` 低区坡脚到地面 `count=0`、BOT 0/3（fail_count=3）；`maze_c3` 西台单 BOT 未进 deck（fail_count=2）；"
        "`skyscraper_c2` BOT 2/3 且 `nav_txt_ok=false`；`metro_c1` PVS 仍待解压核验；7 图 NAV 头、6 图影子 BSP、6 图 DCT、"
        "`maze_campaign.vpk` 未同步仍在。"
    )
    text, n2 = re.subn(r"^- 当前最弱项：.*$", new_weak, text, count=1, flags=re.M)
    if n1 != 1:
        raise RuntimeError("state 最新轮次行未唯一匹配")
    if n2 != 1:
        raise RuntimeError("state 当前最弱项行未唯一匹配")
    if "## R270 maze_c2 BOT 测法复核" not in text:
        text = text.rstrip() + "\n\n" + R270_STATE
    write_text(path, text)


def update_plan():
    path = REPORTS / "r88_autopilot_plan.md"
    text = path.read_text(encoding="utf-8")
    if "## R270 maze_c2 BOT 测法复核" not in text:
        text = text.rstrip() + "\n\n" + R270_PLAN
    write_text(path, text)


def write_coverage():
    write_text(REPORTS / "r270_15map_coverage.md", COVERAGE)


def write_formal_hashes():
    data = {
        "round": "R270",
        "map": "maze_c2",
        "formal_unchanged": True,
        "compiled": False,
        "vmf": {
            "path": r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_c2.vmf",
            "bytes": 1832851,
            "sha256": "4F96AE53557909279EEFE0159DC5C0C960F52BE30BFC6383D0A25EA77F1D0558",
        },
        "bsp": {
            "path": r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_c2.bsp",
            "bytes": 14465951,
            "sha256": "587656D76006C1469E74840529BC04FDB6E4B3B66E9F4EB579F4B2307324F836",
            "entities": 638,
            "static_props": 243,
        },
        "nav": {
            "path": r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_c2.nav",
            "bytes": 204973,
            "sha256": "34F3238E50B1B539C1C1CF27F4DF1AAF07B8E14D09B35FF14657538934B607BE",
            "header": 14465951,
        },
        "game_bsp": {
            "path": r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_c2.bsp",
            "bytes": 14465951,
            "sha256": "587656D76006C1469E74840529BC04FDB6E4B3B66E9F4EB579F4B2307324F836",
            "same_as_project": True,
        },
        "game_nav": {
            "path": r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_c2.nav",
            "bytes": 204973,
            "sha256": "34F3238E50B1B539C1C1CF27F4DF1AAF07B8E14D09B35FF14657538934B607BE",
            "header": 14465951,
            "same_as_project": True,
        },
        "workspace_vpk": {
            "path": r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_campaign.vpk",
            "bytes": 76875312,
            "sha256": "C92F0B3480B8CCC0A76EC0D87B181575434FE7F94134C51F5E330516E6467BEC",
            "modified": "2026-12-02T05:00:26",
            "note": "R270 未改 VPK，仍为 R266 后旧包，未同步 R269。",
        },
        "fresh_game_maps": {
            "vbsp": 0,
            "vvis": 0,
            "vrad": 0,
            "note": "本轮未编译，退出码不可用；不能把 BOT 测试当成几何验证。",
        },
    }
    write_text(REPORTS / "R270_formal_hashes.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def write_end_resources():
    data = {
        "round": "R270",
        "start_memory_note": "开始可用内存未写入 r270_preflight.json；仅预检目测充足，未留下精确值，不补猜。",
        "end_memory_available_mb": 5361.7,
        "end_memory_total_mb": 16010.8,
        "disk_free_bytes": {
            "C": 133645709312,
            "D": 195005829120,
        },
        "processes": {"left4dead2": 0, "vbsp": 0, "vvis": 0, "vrad": 0},
        "recycle_bin_before": {
            "C": {"files": 3601, "bytes": 1438607660},
            "D": {"files": 1643, "bytes": 970333790},
        },
        "recycle_bin_after": {
            "C": {"files": 3603, "bytes": 1438608175},
            "D": {"files": 1643, "bytes": 970333790},
        },
        "recycle_bin_cleared": {"C": False, "D": False},
        "clear_recycle_bin": {
            "C": "后台作业 20 秒超时停止，计数未下降，未清空",
            "D": "后台作业 20 秒超时停止，计数未下降，未清空",
        },
        "probe_archive": r"D:\L4D2_Work\r270_probe_archive_20261202-092602",
        "probe_archive_files": 26,
        "lock_released": True,
    }
    write_text(REPORTS / "R270_end_resources.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def main():
    update_state()
    update_plan()
    write_coverage()
    write_formal_hashes()
    write_end_resources()
    write_text(REPORTS / "R270_maze_c2_bot_method_review.md", REPORT)
    print("R270_STATE_WRITTEN")


if __name__ == "__main__":
    main()
