# r525 离线线D · 阈值入册与 15 图 nav 存量复核 + 批量脚本干跑

线别：r525_lineD（只读 + 写 JSON/脚本/报告；不编译、不进图、不删地图文件、不弹授权窗）
日期：2026-12-14　执行人：离线线D 子代理

红线遵守：全程未启动 left4dead2 / vbsp / vvis / vrad；未调用 r523 启动器；未删除任何文件（无 Remove-Item）。

---

## 一、任务一：三条阈值入册（r517_criteria.json）

文件：`D:\L4D2_Work\repo_heavy\reports\r517_criteria.json`

### 旧键对账（写入前）
- 旧顶层键 14 个：`_说明`、`_版本`、`_单位`、`navgen`、`hard_gates_每图`、`设计约束`、`视觉三项`、`首图PASS`、`资产`、`观察套件`、`L2叙事图`、`区面积`、`状态用词`、`并行上限`
- 旧递归节点总数 210；旧文件 json.load 解析成功。

### 新键（值为主代理给定，source 统一“自定”，每条带口径/单位/登记线/登记时间）
| 键 | 值 | 口径 | source |
|---|---|---|---|
| `door_net_width_u` | 55 | checkpoint 门垛间净空；1u=2.54cm → 55u=139.70cm | 自定 |
| `repeat_block_share_max` | 0.30 | 走廊带重复块面积占比上限；当前实测 26.7% | 自定 |
| `nav_main_connect_ratio_min` | 0.95 | nav 主连通率下限（最大连通分量区数/总区数）；当前实测 87.30% | 自定 |

顶层另追加 `_版本记录`（不覆盖原 `_版本`）：条目 `v2 · 2026-12-14 r525_lineD`，含变更、sources=["自定"]、conflicts=[]。

### 冲突检查
三个键名在旧文件中均不存在，**冲突 0 条**，无覆盖。

### 写后对账与解析
- 新顶层键 18 个（14 旧 + 3 阈值 + `_版本记录`）；新递归节点 238。
- 剥离新增项后与旧版 deep-equal 一致；旧键缺失数量 = 0 → **旧键零丢失 ✓**
- 新文件 json.load 解析成功（终验：顶层键 18，三键齐备）。
- 原文件备份（复制留痕，未删）：`D:\L4D2_Work\repo_heavy\reports\r517_criteria.json.bak_r525_lineD_20261214_033004`（19,273 B）。
- 合并脚本：`D:\L4D2_Work\_r525\lineD\r525_merge_criteria.py`。

---

## 二、任务二：15 图 nav 存量离线复核（只判定，不生成）

口径根：`D:\L4D2_Work\repo_heavy\maps`。bsp 字节为实测；区数/连通率来自 nav_parser 解析。

| # | 主题.章 | bsp 绝对路径 | bsp 字节(MiB) | nav 绝对路径 / 缺 | nav 字节 | 区数 | 主连通率 |
|---|---|---|---|---|---|---|---|
| 1 | island_c1 | `D:\L4D2_Work\repo_heavy\maps\island_c1.bsp` | 10,855,368 (10.35) | 缺 | — | — | — |
| 2 | island_c2 | `D:\L4D2_Work\repo_heavy\maps\island_c2.bsp` | 11,502,616 (10.97) | 缺 | — | — | — |
| 3 | island_c3 | `D:\L4D2_Work\repo_heavy\maps\island_c3.bsp` | 10,127,976 (9.66) | 缺 | — | — | — |
| 4 | wheat_c1 | `D:\L4D2_Work\repo_heavy\maps\wheat_c1.bsp` | 14,910,344 (14.22) | 缺 | — | — | — |
| 5 | wheat_c2 | `D:\L4D2_Work\repo_heavy\maps\wheat_c2.bsp` | 14,917,284 (14.23) | 缺 | — | — | — |
| 6 | wheat_c3 | `D:\L4D2_Work\repo_heavy\maps\wheat_c3.bsp` | 14,863,180 (14.17) | 缺 | — | — | — |
| 7 | maze_c1 | `D:\L4D2_Work\repo_heavy\maps\maze_c1.bsp` | 14,621,648 (13.94) | `D:\L4D2_Work\repo_heavy\maps\maze_c1.nav` | 212,267 | 661 | 100.00% |
| 8 | maze_c2 | `D:\L4D2_Work\repo_heavy\maps\maze_c2.bsp` | 15,544,296 (14.82) | `D:\L4D2_Work\repo_heavy\maps\maze_c2.nav` | 245,247 | 801 | 100.00% |
| 9 | maze_c3 | `D:\L4D2_Work\repo_heavy\maps\maze_c3.bsp` | 21,208,940 (20.23) | `D:\L4D2_Work\repo_heavy\maps\maze_c3.nav` | 179,378 | 657 | 100.00% |
| 10 | metro_c1 | `D:\L4D2_Work\repo_heavy\maps\_pack_metro\maps\metro_c1.bsp` | 16,967,000 (16.18) | 缺 | — | — | — |
| 11 | metro_c2 | `D:\L4D2_Work\repo_heavy\maps\_pack_metro\maps\metro_c2.bsp` | 24,313,852 (23.19) | 缺 | — | — | — |
| 12 | metro_c3 | `D:\L4D2_Work\repo_heavy\maps\_pack_metro\maps\metro_c3.bsp` | 22,636,520 (21.59) | 缺 | — | — | — |
| 13 | skyscraper_c1 | `D:\L4D2_Work\repo_heavy\maps\_pack_skyscraper\maps\skyscraper_c1.bsp` | 30,059,720 (28.67) | 缺 | — | — | — |
| 14 | skyscraper_c2 | `D:\L4D2_Work\repo_heavy\maps\_pack_skyscraper\maps\skyscraper_c2.bsp` | 33,509,584 (31.96) | 缺 | — | — | — |
| 15 | skyscraper_c3 | `D:\L4D2_Work\repo_heavy\maps\_pack_skyscraper\maps\skyscraper_c3.bsp` | 35,364,116 (33.73) | 缺 | — | — | — |

汇总：bsp 缺 0；nav 缺 12；有 nav 3（maze 全组）。

### 与预期“9 张缺 nav + 1 张 42B 空网”比对
一致项：
- island_c1/c2/c3（10.35/10.97/9.66 MiB）、wheat_c1/c2/c3（14.22/14.23/14.17 MiB）bsp 字节与给定完全吻合，均无 nav；
- maze_c1/c2/c3.nav 字节 212,267 / 245,247 / 179,378 与给定完全吻合；
- island3 + wheat3 + metro3 共 9 张缺 nav，与“9 缺”主体吻合。

不一致项（需主代理裁定，本线不擅自改口径）：
1. **skyscraper_c1/c2/c3 在本口径下同样无 nav**（`_pack_skyscraper\maps` 三张均无；全盘搜 `skyscraper*.nav` 仅 campaign 新代际 3 张 + loose_archive 旧档 1 张）。故本口径 nav 缺实为 **12**，比预期 9 多 3 张（即 skyscraper 整组）。
2. **42B 空网给定路径不存在**：`D:\L4D2_Work\ALL15_gen\island\all15_island_c1.nav` 实测不存在；实际文件为 `D:\L4D2_Work\_r511\navsrc2\island\all15_island_c1.nav`（42 B，0 区，header bsp_size=15,309,148 与同目录 bsp 吻合，确为 0 区空网桩）。
3. maze 三张 nav 的 header bsp_size（16,112,048 / 17,035,096 / 22,699,436）与当前 repo bsp 字节不一致，属历史代际生成，连通率 100% 为该 nav 自身统计。

### 命名映射（metro / skyscraper 真名）
- metro：打包件 `_pack_metro\maps\metro_c1/c2/c3.bsp`（干净 `<theme>_cN.bsp` 名）；顶层另有 `r89_metro_c3_after_fill.bsp` 等迭代旧件，未作 canonical。
- skyscraper：打包件 `_pack_skyscraper\maps\skyscraper_c1/c2/c3.bsp`；顶层仅 c1 的 8 个迭代变体 `skyscraper_c1_dl.bsp … dl8.bsp`（28,626,816–28,627,339 B，2026-11-26），c2/c3 顶层无；另有大量 r### 备份目录旧件，未作 canonical。

### 旁支（不参与判定，仅列示）
- `campaign\` 新代际（2026-12-02/03）另成一套：island/wheat/metro/skyscraper 9 张带 nav；maze_c1 无 bsp、maze_c3 无 nav。与本口径不同代际，未并入上表。
- `all15_cruise_*_cN.nav` 命名参照系列：`ALL15_gen\cruise\` 下 8 个，顶层 maps 亦有系列，存在 ✓。

测量脚本：`D:\L4D2_Work\_r525\lineD\r525_measure_inventory.py`；区数/连通率复核：`r525_stats_check.py`。

---

## 三、任务三：批量脚本与干跑自测

脚本：`D:\L4D2_Work\_r525\lineD\r525_nav_batch.py`（中文注释，py_compile 通过）。

- 默认 `--dry-run`：打印 15 张排队顺序（island→wheat→maze→metro→skyscraper，章 1→3）、每图进图命令（参照 r523 ps1 的 `-MapName` 用法，仅打印）、预期引擎产物 `GameDir\left4dead2\maps\<MapName>.nav`、闸门检查项；
- `--apply`：过闸门后才逐图调 r523 启动器，**本线未传 --apply，未执行**；
- 单实例闸门：tasklist 检测 left4dead2/vbsp/vvis/vrad，命中即拒绝（apply 退出码 9）；
- 复用 `C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\nav_parser.py` 的 `parse_nav()`，输出 bsp 大小 / nav 大小 / 区数 / 主连通率（BFS 最大连通分量）。

干跑全文日志：`D:\L4D2_Work\_r525\lineD\r525_dryrun.log`（15 行排队齐全，待生成 12 / 已有跳过 3）。

假执行自测（`--selftest`，指向已存在的 maze_c1.nav，只读不起游戏）：
- nav 212,267 B；区数 661；最大连通分量 661；主连通率 661/661 = 100.00%；parse_nav 读盘成功，解析与统计链路跑通。

---

## 四、进程自查（Get-Process 快照，2026-12-14）

- 本线自身启动 left4dead2 / vbsp / vvis / vrad = **0**（脚本无启动调用，apply 分支未进入）。
- 环境存量：1 个 left4dead2.exe，PID 20912，起于 03:31:14，命令行 `-console -condebug -novid +map r525_dim …`（主线独占的 r525_dim 图，非本线 15 图），本线未启动、未结束、未触碰；vbsp/vvis/vrad = 0。

---

## 五、产物清单（绝对路径）

- 报告：`D:\L4D2_Work\repo_heavy\reports\r525_lineD_criteria_navbatch.md`（本文件）
- 批量脚本：`D:\L4D2_Work\_r525\lineD\r525_nav_batch.py`
- 辅助：`r525_merge_criteria.py`（阈值合并）、`r525_measure_inventory.py`（库存测量）、`r525_stats_check.py`（区数/连通率复核）、`r525_dryrun.log`（干跑全文）
- 备份：`D:\L4D2_Work\repo_heavy\reports\r517_criteria.json.bak_r525_lineD_20261214_033004`
