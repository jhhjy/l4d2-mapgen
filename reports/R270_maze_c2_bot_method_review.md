# R270 maze_c2 BOT 测法复核报告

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
- 临时探针 `_r270_bot_probe*` 与 V1–V4 失败截图归档 `D:\L4D2_Work\r270_probe_archive_20261202-092602`（26 个文件）；工程 `maps` 已无 `_r270*`；保留 V5 A/B/C 三张截图。
- 回收站：清理前 C 3,601 文件 / 1,438,607,660 B、D 1,643 文件 / 970,333,790 B；`Clear-RecycleBin C/D` 后台作业均 20 秒超时停止；复核 C 3,603 文件 / 1,438,608,175 B、D 1,643 文件 / 970,333,790 B，**C/D 均未清空**，不虚报。
- 正式文件未改，`maze_campaign.vpk` 仍为旧包 `76,875,312 B / C92F0B3480B8CCC0A76EC0D87B181575434FE7F94134C51F5E330516E6467BEC`，未同步 R269。

## 证据

- `reports/R270_maze_c2_bot_method_audit.json`、`..._v2.json`、`..._v3.json`、`..._v4.json`、`..._v5.json`
- `reports/R270_bot_probe_bsp_v5.json`、`reports/R270_bot_manifest_v5.json`
- `reports/R270_maze_c2_bot_console_v5.log`（约 35,234 B）
- `reports/R270_c2_center_geom_audit.json`
- `reports/R270_formal_hashes.json`、`reports/R270_end_resources.json`
- `reports/R270_maze_c2_bot_ground_a_v5.png` 1,445,411 B / `282753E6...`；`..._deck_b_v5.png` 1,554,804 B / `D26388B3...`；`..._deck_c_v5.png` 1,582,396 B / `CA0AB3A0...`（均 1280×720；B/C 可见 host 在台面、Rochelle 在台下地面，未形成坡体近景同机位）
- 备份：`D:\L4D2_Work\r270_maze_c2_botmethod_20261202-090712`（正式改前 VMF/BSP/NAV/console）；`D:\L4D2_Work\R270_bot_backup_20261202-090937` 及 `..._v2_20261202-091538`、`..._v3_20261202-091822`、`..._v4_20261202-092059`、`..._v5_20261202-092256`

## 下一步

- R271 换图：优先 `metro_c1` PVS 解压核验，或 `skyscraper_c1` 旧 NAV/正式 smoke。
- `maze_c2` 回头做时，必须先做坡道入口单变量几何（例如坡脚连接/入口宽度/walkable 条件），并做坡体近景同机位对照；不能重复本轮同一测法。
- 发布卫生另排一轮：7 图 NAV 头、6 图影子 BSP、6 图 DCT、`maze_campaign.vpk` 同步。

## 信心指数

6.5/10。扣分项：V5 有 1 名引擎补位 BOT（已排除目标）、BOT 停点根因未确认、本轮未改图未编译、无坡体近景同机位、回收站未清空。
