# R282 15 图覆盖表

- 轮次：R282（2026-12-02 14:49 起）
- 本轮点名：`metro_c2`（同一动作完成 `metro_c3`）
- 动作类型：**零字节复制补 NAV**，未改 VMF、未编译、未启动游戏
- 本轮地图改动：**0 处几何改动**；工程侧新增 2 个 NAV 数据文件

| # | 图 | 本轮 | 最近轮次 / 状态 | 未闭环 / 下一步 |
|---:|---|---|---|---|
| 1 | `island_c1` | 未点名 | 热带阵雨已接入（16 分区 `func_precipitation`） | 正式 smoke；NAV 头仍在战役 VPK |
| 2 | `island_c2` | 未点名 | 同上 | 同上 |
| 3 | `island_c3` | 未点名 | 同上 | 同上 |
| 4 | `wheat_c1` | 未点名 | 真实 type6 雨 + 18 个 `cpoint1` 闪电 + 三级雷声 | 正式 smoke；NAV 头仍在战役 VPK |
| 5 | `wheat_c2` | 未点名 | 同上（`wheat_c2` 是天气 VScript 的母版） | 同上 |
| 6 | `wheat_c3` | 未点名 | 同上 | 同上 |
| 7 | `maze_alone` | 未点名 | R281 结案：坡道 nav 30 / 唇口 nav ≈18 / 台面上限 32，BOT 2/3 记已知限制 | 需台面+梯段重设计，等生成器宽度体检；PVS 仍 `-fast` |
| 8 | `maze_c2` | 未点名 | R274 `CommandABot` 3/3 上 z32 | 复核 |
| 9 | `maze_c3` | 未点名 | R277 西台坡道；BOT 0/3、`fail_count=3` 暂停 | 与 `maze_alone` 同类，等统一重做；PVS 仍 `-fast` |
| 10 | `metro_c1` | 未点名 | R278 工程 NAV 补齐 + 正式 smoke | 包同步复核 |
| 11 | `metro_c2` | **已点名** | R282 工程 NAV 补齐：25,327,605 B BSP 两侧同哈希，NAV 头 `FEEDFACE/16/14/25327605`，`metro_c2.nav` 2,717,964 B 落位并与游戏侧同哈希 | 游戏内正式 smoke（R283 计划） |
| 12 | `metro_c3` | **本轮同动作** | R282 同上：24,619,267 B，NAV 头 `bsp_size` 精确对齐，`metro_c3.nav` 3,576,681 B 落位同哈希 | 游戏内正式 smoke；与 `metro_c2` 同批 |
| 13 | `skyscraper_c1` | 未点名 | 城市雨已接入 | 正式 smoke |
| 14 | `skyscraper_c2` | 未点名 | R279 `nav_api_ok=true`（3/3 台面点、6/6 路径） | 残余正式 smoke / 战斗 / 换关 / 人类验收 |
| 15 | `skyscraper_c3` | 未点名 | 城市雨已接入 | 正式 smoke |

## 债务汇总（R282 更新）

- **工程侧 NAV 欠账已清零**：metro 三图 BSP+NAV 6/6 齐全（c1 由 R278 补，c2/c3 由本轮补）。剩余 NAV 类欠账只有 6 张 island/wheat 的 NAV 头仍躺在战役 VPK 里。
- **回收站清空能力缺陷（新）**：`Clear-RecycleBin` 在本机是空操作；直接删除 1,159 个 `$I/$R` 文件全部 `Access denied`；根因是进程虽为 <user> 但未提权。197.8 MB 未释放，其中主要是我们自己历轮产生的探针 BSP（`_R279_c2_navprobe.bsp` 29.34 MB×3、`_R280*` 15.40 MB×3 等）。**历轮"清理"只是把临时件送进回收站，磁盘没释放** —— 这条要写进生成器的资源治理规则：临时件用真删除（或写到 `D:\L4D2_Work` 一次性目录再整体清除），不要走删除到回收站的路径。
- **GitHub 交付缺口（新）**：工程目录不是 git 仓库，`agent-workspace` 上层也不是。终极目标是源码仓库交付，仓库尚未初始化。
- 其他既有欠账：`maps\_repack_maze_campaign\maps\maze_alone.bsp` 14,194,032 B 与正式 16,145,280 B 不一致；`maze_alone`/`maze_c3` PVS 仍 `-fast`；`_pack_metro.vpk` 2,243,590 B / 5 条目旧壳包（不重打包、不删除）；`maze_alone` BSP 源是 `maps\maze_alone.vmf`（1,878,825 B），不是 3,606,073 B 的 `maps\campaign\maze_alone.vmf`。

## 本轮新增资产

- `tool/r281_clearance_probe.py`（R281）：VMF 三维净空探针
- `tool/r282_nav_audit.py`（R282）：NAV 头 + BSP 哈希一致性审计（只读）

## 来源

`reports/r282_nav_audit.json`、`reports/r282_recycle_before.json`、`reports/R282_metro_c2c3_工程NAV补齐.md`、`reports/r88_autopilot_state.md`、`reports/r88_autopilot_plan.md`。
