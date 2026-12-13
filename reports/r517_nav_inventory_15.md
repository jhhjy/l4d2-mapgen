# r517 15 图 NAV 清单（裁定39 补刀版 · 多根并列 · 只列不动生成）

**口径声明：本清单出来之前，任何「这 15 图连通率如何」的旧数字一律标注「基于缺失 nav，不可引用」；已出的 6 张 NAV 图统计只能作「该图自身可达」，不许拿去做 15 图整体连通结论。**

**本清单与 `batch15\_batch_index.md` 的 6 张可用图必须对得上；对不上就写明差在哪一版。**

## 搜索根（多根并列，按优先级；行级 search_root 写实际命中根）

| 优先级 | 标签 | 路径 |
|---|---|---|
| P0 | engine | D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps |
| P1 | active | D:\L4D2_Work\_r517 |
| P2 | repo | D:\L4D2_Work\repo_heavy |
| P3 | history | D:\L4D2_Work\_r511 |
| P4 | history | D:\L4D2_Work\_r516 |

> engine（P0）为引擎落盘地，最高；history（P3/P4）为历史归档，命中即列但不压过高优先级。
> vpk 内 nav 不解包、不计入；addons 下 vpk 仅作存在备注。

## 汇总计数（仅统计各图参与判定版本）

- 可用：**6** 张（all15_maze_c1, all15_maze_c2, all15_maze_c3, all15_wheat_c1, all15_wheat_c2, all15_wheat_c3）
- 空网42B：**1** 张（all15_island_c1）
- 缺失：**8** 张（all15_highrise_c1, all15_highrise_c2, all15_highrise_c3, all15_island_c2, all15_island_c3, all15_metro_c1, all15_metro_c2, all15_metro_c3）
- 无BSP：**0** 张（无）

## 明细表（每版本一行，参与判定版带 verdict）

| map | has_nav | bytes | areas | is_42b | mtime | search_root | verdict | path |
|---|---|---|---|---|---|---|---|---|
| all15_highrise_c1 | 否 |  |  | 否 |  | — | 缺失 | — |
| all15_highrise_c2 | 否 |  |  | 否 |  | — | 缺失 | — |
| all15_highrise_c3 | 否 |  |  | 否 |  | — | 缺失 | — |
| all15_island_c1 | 是 | 42 | 0 | 是 | 2026-12-11 07:03:35 | history:3 | 空网42B | D:\L4D2_Work\_r511\navsrc2\island\all15_island_c1.nav |
| all15_island_c2 | 否 |  |  | 否 |  | — | 缺失 | — |
| all15_island_c3 | 否 |  |  | 否 |  | — | 缺失 | — |
| all15_maze_c1 | 是 | 211567 | 661 | 否 | 2026-12-11 12:11:52 | history:4 | 备选版本（不参与判定） | D:\L4D2_Work\_r516\maze_c1\all15_maze_c1.nav |
| all15_maze_c1 | 是 | 211567 | 661 | 否 | 2026-12-11 13:33:26 | history:4 | 可用 | D:\L4D2_Work\_r516\navclose2\all15_maze_c1\all15_maze_c1.nav |
| all15_maze_c1 | 是 | 211567 | 661 | 否 | 2026-12-11 13:33:16 | history:4 | 备选版本（不参与判定） | D:\L4D2_Work\_r516\navgen2\all15_maze_c1\all15_maze_c1.gen.nav |
| all15_maze_c2 | 是 | 245277 | 801 | 否 | 2026-12-11 13:19:41 | history:4 | 可用 | D:\L4D2_Work\_r516\navclose2\all15_maze_c2\all15_maze_c2.nav |
| all15_maze_c2 | 是 | 211567 | 661 | 否 | 2026-12-11 12:11:52 | history:4 | 备选版本（不参与判定） | D:\L4D2_Work\_r516\maze_c2\all15_maze_c2.gen.nav |
| all15_maze_c2 | 是 | 245277 | 801 | 否 | 2026-12-11 13:19:25 | history:4 | 备选版本（不参与判定） | D:\L4D2_Work\_r516\navgen2\all15_maze_c2\all15_maze_c2.gen.nav |
| all15_maze_c3 | 是 | 179668 | 657 | 否 | 2026-12-11 13:21:17 | history:4 | 可用 | D:\L4D2_Work\_r516\navclose2\all15_maze_c3\all15_maze_c3.nav |
| all15_maze_c3 | 是 | 179668 | 657 | 否 | 2026-12-11 13:21:06 | history:4 | 备选版本（不参与判定） | D:\L4D2_Work\_r516\navgen2\all15_maze_c3\all15_maze_c3.gen.nav |
| all15_metro_c1 | 否 |  |  | 否 |  | — | 缺失 | — |
| all15_metro_c2 | 否 |  |  | 否 |  | — | 缺失 | — |
| all15_metro_c3 | 否 |  |  | 否 |  | — | 缺失 | — |
| all15_wheat_c1 | 是 | 1216642 | 1640 | 否 | 2026-12-11 13:22:28 | history:4 | 可用 | D:\L4D2_Work\_r516\navclose2\all15_wheat_c1\all15_wheat_c1.nav |
| all15_wheat_c1 | 是 | 1216642 | 1640 | 否 | 2026-12-11 13:22:10 | history:4 | 备选版本（不参与判定） | D:\L4D2_Work\_r516\navgen2\all15_wheat_c1\all15_wheat_c1.gen.nav |
| all15_wheat_c2 | 是 | 3689784 | 3996 | 否 | 2026-12-11 13:28:38 | history:4 | 可用 | D:\L4D2_Work\_r516\navclose2\all15_wheat_c2\all15_wheat_c2.nav |
| all15_wheat_c2 | 是 | 3689784 | 3996 | 否 | 2026-12-11 13:23:36 | history:4 | 备选版本（不参与判定） | D:\L4D2_Work\_r516\navgen2\all15_wheat_c2\all15_wheat_c2.gen.nav |
| all15_wheat_c3 | 是 | 4346886 | 3529 | 否 | 2026-12-11 13:29:07 | history:4 | 可用 | D:\L4D2_Work\_r516\navclose2\all15_wheat_c3\all15_wheat_c3.nav |
| all15_wheat_c3 | 是 | 4346886 | 3529 | 否 | 2026-12-11 13:24:31 | history:4 | 备选版本（不参与判定） | D:\L4D2_Work\_r516\navgen2\all15_wheat_c3\all15_wheat_c3.gen.nav |

## 参与判定版本（每图）

- **all15_highrise_c1** ← 无任何版本（缺失）
- **all15_highrise_c2** ← 无任何版本（缺失）
- **all15_highrise_c3** ← 无任何版本（缺失）
- **all15_island_c1** ← D:\L4D2_Work\_r511\navsrc2\island\all15_island_c1.nav（42 B / 0 区 / 2026-12-11 07:03:35 / history）
- **all15_island_c2** ← 无任何版本（缺失）
- **all15_island_c3** ← 无任何版本（缺失）
- **all15_maze_c1** ← D:\L4D2_Work\_r516\navclose2\all15_maze_c1\all15_maze_c1.nav（211567 B / 661 区 / 2026-12-11 13:33:26 / history）
- **all15_maze_c2** ← D:\L4D2_Work\_r516\navclose2\all15_maze_c2\all15_maze_c2.nav（245277 B / 801 区 / 2026-12-11 13:19:41 / history）
- **all15_maze_c3** ← D:\L4D2_Work\_r516\navclose2\all15_maze_c3\all15_maze_c3.nav（179668 B / 657 区 / 2026-12-11 13:21:17 / history）
- **all15_metro_c1** ← 无任何版本（缺失）
- **all15_metro_c2** ← 无任何版本（缺失）
- **all15_metro_c3** ← 无任何版本（缺失）
- **all15_wheat_c1** ← D:\L4D2_Work\_r516\navclose2\all15_wheat_c1\all15_wheat_c1.nav（1216642 B / 1640 区 / 2026-12-11 13:22:28 / history）
- **all15_wheat_c2** ← D:\L4D2_Work\_r516\navclose2\all15_wheat_c2\all15_wheat_c2.nav（3689784 B / 3996 区 / 2026-12-11 13:28:38 / history）
- **all15_wheat_c3** ← D:\L4D2_Work\_r516\navclose2\all15_wheat_c3\all15_wheat_c3.nav（4346886 B / 3529 区 / 2026-12-11 13:29:07 / history）

## 别名映射尝试（nav_local15\c1mX_*，不参与判定桶）

按 c1mN→cN 位置假设 + 世界包围盒容差(260u)对照 map_audit_15.json extents。
- c1m1_highrise.nav（9248660B / 2026-12-06 06:22:21）→ 假设 all15_highrise_c1：范围吻合；x[-4550,4550] y[-4550,4550] 5797区
- c1m1_island.nav（5129543B / 2026-12-06 06:22:21）→ 假设 all15_island_c1：范围吻合；x[-4550,4550] y[-4550,4550] 3877区
- c1m1_maze.nav（298078B / 2026-12-10 22:42:20）→ 假设 all15_maze_c1：范围吻合；x[-575,4425] y[-850,4675] 775区
- c1m1_metro.nav（1480081B / 2026-12-06 08:40:32）→ 假设 all15_metro_c1：范围不吻合/无对应条目；x[-3350,3350] y[-3350,3350] 2861区
- c1m1_wheat.nav（1215832B / 2026-12-06 06:22:21）→ 假设 all15_wheat_c1：范围吻合；x[-3175,3175] y[-3175,3175] 1640区
- c1m2_highrise.nav（3019344B / 2026-12-06 06:22:21）→ 假设 all15_highrise_c2：范围吻合；x[-4550,4550] y[-4550,4550] 3734区
- c1m2_island.nav（6145701B / 2026-12-06 06:22:21）→ 假设 all15_island_c2：范围吻合；x[-4550,4550] y[-4550,4550] 4369区
- c1m2_maze.nav（245247B / 2026-12-10 22:48:24）→ 假设 all15_maze_c2：范围吻合；x[-575,4425] y[-850,4675] 801区
- c1m2_metro.nav（2023107B / 2026-12-06 15:34:34）→ 假设 all15_metro_c2：范围不吻合/无对应条目；x[-3350,3350] y[-3350,3350] 3172区
- c1m2_wheat.nav（3696482B / 2026-12-06 18:10:30）→ 假设 all15_wheat_c2：范围吻合；x[-3175,3175] y[-3175,3175] 4003区
- c1m3_highrise.nav（3108759B / 2026-12-06 06:22:22）→ 假设 all15_highrise_c3：范围吻合；x[-4550,4550] y[-4550,4550] 3564区
- c1m3_island.nav（5438706B / 2026-12-06 06:22:21）→ 假设 all15_island_c3：范围吻合；x[-4550,4550] y[-4550,4550] 4136区
- c1m3_maze.nav（179378B / 2026-12-10 22:52:36）→ 假设 all15_maze_c3：范围吻合；x[-575,4425] y[-850,4675] 657区
- c1m3_metro.nav（2211058B / 2026-12-06 08:40:32）→ 假设 all15_metro_c3：范围吻合；x[-3350,3350] y[-3350,3350] 3191区
- c1m3_wheat.nav（4372747B / 2026-12-06 15:55:37）→ 假设 all15_wheat_c3：范围吻合；x[-3175,3175] y[-3175,3175] 3514区

> 同主题 c1m1/c1m2/c1m3 世界脚印相同，范围法无法唯一绑定变体号；以上为主题级对应，未做坐标级唯一绑定，不计入四桶。

## 与 batch15 索引对账（6 张可用图）

| 图名 | batch15 区数 | 本次参与版区数 | 是否一致 |
|---|---|---|---|
| all15_maze_c1 | 661 | 661 | 一致 |
| all15_maze_c2 | 801 | 801 | 一致 |
| all15_maze_c3 | 657 | 657 | 一致 |
| all15_wheat_c1 | 1640 | 1640 | 一致 |
| all15_wheat_c2 | 3996 | 3996 | 一致 |
| all15_wheat_c3 | 3529 | 3529 | 一致 |

- 一致 6 张；不一致 0 张。

## 重生成队列（只排序，不执行；生成占游戏实例，归生产线）

| 序号 | 图名 | 当前判定 |
|---|---|---|
| 1 | all15_highrise_c1 | 缺失 |
| 2 | all15_highrise_c2 | 缺失 |
| 3 | all15_highrise_c3 | 缺失 |
| 4 | all15_island_c2 | 缺失 |
| 5 | all15_island_c3 | 缺失 |
| 6 | all15_metro_c1 | 缺失 |
| 7 | all15_metro_c2 | 缺失 |
| 8 | all15_metro_c3 | 缺失 |
| 9 | all15_island_c1 | 空网42B |

> 本批只做清单，不触发任何 nav_generate；队列排序仅供生产线排期参考。