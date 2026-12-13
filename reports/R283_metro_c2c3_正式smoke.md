# R283 `metro_c2` / `metro_c3` 游戏内正式 smoke（只加载，不编译、不改图）

- 轮次：R283，2026-12-02 14:58 起
- 目标图：`metro_c2`（主）、`metro_c3`（顺带，同批验证）
- 动作：单实例冷启动进图 → 读 console → 1280×720 截图 → 关闭进程
- 结果：**两张图均 `loaded=true`、`bad=[]`、换关 0、credits 0**

## 通过判据与实际读数

| 项 | `metro_c2` | `metro_c3` |
|---|---|---|
| 启动前 console 阻断错误 | `[]`（9,533 B，全是 R280B 探针残留） | `[]`（7,852 B，R283 c2 的日志） |
| console 地图行 | `Map: metro_c2` | `Map: metro_c3` |
| 阻断错误命中 | `[]` | `[]` |
| `Host_Changelevel` | 0 | 0 |
| `credits` | 0 | 0 |
| console 字节 | 7,852 B | 6,969 B |
| 截图 | 1280×720 / 1,458,802 B | 1280×720 / 1,471,259 B |

截图实际画面：两图均为地铁站内景，瓷砖地面、墙面、道具在位，HUD 三名 BOT（Coach / Rochelle / Ellis）+ 玩家，无黑屏、无菜单、无 HUD 缺失。`cl_showpos` 起点读数 `metro_c2` = `-3724.56, 2796.69, -665.97`、`metro_c3` = `-794.39, -2019.36, -685.97`。

## 本轮查清的一条假线索

console 里有 22 条（c2）/ 8 条（c3）`Invalid counterterrorist spawnpoint at (…,-760.0,-760.0)`，坐标全在 z=-760，乍看像地图里有一批坏掉的出生点。

查证结果：**不是地图问题，是引擎侧通用噪声**。

- 直接扫 BSP 原始字节：`info_player_counterterrorist` 在 `metro_c1/c2/c3` 三张 BSP 里出现次数均为 **0**，`counterterrorist` 也是 **0**，`info_player_start` 各 **1**。地图里根本没有这类实体。
- 横向比对历史 console：`maze_alone`（R276，77,486 B）10 条、`maze_c3`（R277，61,351 B）8 条、`skyscraper_c2`（R279）10 条 —— **非地铁图同样有**。

结论：这条报错与本项目 15 图无关，任何一轮都不该为它改地图。写进 state 作为"已排除项"。

## 本轮发现的真问题（记录，不在本轮动手）

`MissionManager: Only alphanumeric characters allowed in mission name: "metro_campaign" / "skyscraper_campaign"` —— 每份 console 出现 6 次，两个战役的 mission 名带下划线。

- `left4dead2\missions\` 下共 5 个：`island_campaign.txt` 748 B、`maze_campaign.txt` 461 B、`metro_campaign.txt` 700 B、`skyscraper_campaign.txt` 991 B、`wheat_campaign.txt` 465 B。
- 只有 `metro_campaign` 与 `skyscraper_campaign` 触发告警，说明另外三份可能已改用合法名，需要逐份核对 `"Name"` 字段。
- **更重要的交付缺口**：工程目录 `maps\..` 下**没有 `missions\` 目录**，这 5 个 mission 文件只存在于游戏侧。这与 R282 补的 NAV 属同一类"源仓库缺件"，clone 下来无法复现战役入口。
- 修名有连带面：mission `Name`、文件名、`mapgroups`/战役引用、战役 VPK 需同步；因此列为 R284 候选，不在 smoke 轮里混做。

## 视觉观察（诚实标注不确定度）

`metro_c3` 出生点旁一张绿色长椅呈"躺倒"姿态：接地边有阴影、未见悬空，但座面与靠背的相对朝向不自然，像被整体翻转。**判为视觉瑕疵、不是浮空**（接地证据见放大图）。这张图属于"可优化但从引擎数据无法判定是否有意为之"的范畴，需要改 VMF 旋转或更换道具才能修，留作后续视觉轮候选。

## 资源与收口

- 开始：可用 6,780.8/16,010.8 MB，C 126.80 GB、D 181.39 GB
- 结束：可用 6,642.6/16,010.8 MB，C 126.76 GB、D 181.39 GB
- 无 `left4dead2/vbsp/vvis/vrad` 残留，无锁
- 未编译、未改 VMF、未打包
- 回收站：按 R282 修订后的规则**只记不碰**，本轮未尝试清空

## 验证来源

- `reports/r283_metro_c2_smoke.json`、`reports/r283b_metro_c3_smoke.json`（逐项判定与截图元数据）
- `reports/r283_metro_c2_console.log`（7,852 B）、`reports/r283b_metro_c3_console.log`（6,969 B）
- `reports/r283_metro_c2_smoke.png`、`reports/r283b_metro_c3_smoke.png`（1280×720）
- `reports/r283b_metro_c3_bench_crop.png`（长椅 2× 放大）
- `tool/r283_bsp_entity_scan.py`（BSP 字节扫描，只读，带中文注释）
- 历史对照：`reports/R276_maze_alone_bot_console.log`、`R277_maze_c3_westdeck_bot_console.log`、`R279_navquery_console.log`
