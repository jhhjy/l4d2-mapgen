# R283 15 图覆盖表

- 轮次：R283（2026-12-02 14:58 起）
- 本轮点名：`metro_c2`（主）、`metro_c3`（顺带，同批）
- 动作：**游戏内正式 smoke**，未改 VMF、未编译、未打包
- 本轮地图改动：0 处

| # | 图 | 本轮 | 最近轮次 / 状态 | 未闭环 / 下一步 |
|---:|---|---|---|---|
| 1 | `island_c1` | 未点名 | 热带阵雨已接入 | 正式 smoke；NAV 头仍在战役 VPK；mission 文件缺件待核 |
| 2 | `island_c2` | 未点名 | 同上 | 同上 |
| 3 | `island_c3` | 未点名 | 同上 | 同上 |
| 4 | `wheat_c1` | 未点名 | type6 雨 + 闪电 + 三级雷声 | 正式 smoke；mission 缺件待核 |
| 5 | `wheat_c2` | 未点名 | 天气 VScript 母版 | 同上 |
| 6 | `wheat_c3` | 未点名 | 同上 | 同上 |
| 7 | `maze_alone` | 未点名 | R281 结案：BOT 2/3 记已知限制 | 需台面+梯段重设计；PVS 仍 `-fast` |
| 8 | `maze_c2` | 未点名 | R274 `CommandABot` 3/3 上 z32 | 复核 |
| 9 | `maze_c3` | 未点名 | R277 西台坡道；BOT 0/3 暂停 | 等统一重做；PVS 仍 `-fast` |
| 10 | `metro_c1` | 未点名 | R278 NAV 补齐 + smoke 通过 | 已闭环（除 mission 命名） |
| 11 | `metro_c2` | **已点名** | **R282 补 NAV，R283 smoke 通过**：`Map: metro_c2`、`bad=[]`、换关 0、credits 0、1280×720 截图 1,458,802 B | 已闭环（除 mission 命名） |
| 12 | `metro_c3` | **本轮同批** | **R282 补 NAV，R283 smoke 通过**：`Map: metro_c3`、`bad=[]`、换关 0、credits 0、截图 1,471,259 B | 已闭环；长椅倾倒姿态为视觉候选 |
| 13 | `skyscraper_c1` | 未点名 | 城市雨已接入 | 正式 smoke |
| 14 | `skyscraper_c2` | 未点名 | R279 `nav_api_ok=true` | 残余正式 smoke / 战斗 / 换关 / 人类验收 |
| 15 | `skyscraper_c3` | 未点名 | 城市雨已接入 | 正式 smoke |

## 债务汇总（R283 更新）

- **新增（交付链）**：`left4dead2\missions\` 下 5 个 mission 文件**只存在于游戏侧**，工程目录没有 `missions\`。clone 源码无法复现战役入口。R284 候选：先复制 5 份进工程，再单独评估改名。
- **新增（命名）**：`metro_campaign`、`skyscraper_campaign` 含下划线，引擎每次启动告警 6 次；改名连带 mission `Name`、文件名、战役引用与 VPK，属独立动作。
- **已排除（假线索）**：`Invalid counterterrorist spawnpoint` 与 15 图无关 —— BSP 内该串出现 0 次，`maze_alone`/`maze_c3`/`skyscraper_c2` 的旧 console 同样有 8–10 条，是引擎侧噪声，不要为它改图。
- **已排除（上轮）**：回收站清空能力缺陷已定性（进程未提权），规则改为只记不碰。
- 既有欠账：`maps\_repack_maze_campaign\maps\maze_alone.bsp` 14,194,032 B 与正式 16,145,280 B 不一致；`maze_alone`/`maze_c3` PVS 仍 `-fast`；`_pack_metro.vpk` 旧壳包（不重打包、不删除）；6 张 island/wheat NAV 头仍在战役 VPK；工程目录无 `.git`。

## 本轮新增资产

- `tool/r283_metro_c2_smoke.py`、`tool/r283b_metro_c3_smoke.py`：可复用的正式 smoke 脚本（先读 console 再启动，单实例，自动收尾）
- `tool/r283_bsp_entity_scan.py`：BSP 字节级实体串扫描（只读）
- `tool/r283_bench_crop.py`：截图局部放大取证

## 来源

`reports/R283_metro_c2c3_正式smoke.md`、`reports/r283_metro_c2_smoke.json`、`reports/r283b_metro_c3_smoke.json`、两份 console 日志、`reports/r88_autopilot_state.md`、`reports/r88_autopilot_plan.md`。
