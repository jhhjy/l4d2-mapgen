# R284 15 图覆盖表

本轮为交付链文件级动作（missions 补入工程 + 命名审计），不针对单张图，15 图 BSP/NAV/视觉状态本轮均未变更。
下表的"最近有效验证"列指向该图最后一次有实测证据的轮次，不因本轮而更新。

| # | 地图 | 工程 BSP | 工程 NAV | BOT/NAV 状态 | 最近有效验证 |
|---|---|---|---|---|---|
| 1 | island_c1 | 在（战役 VPK 内） | 战役 VPK 内 | 可玩，未追 BOT | 前期 smoke |
| 2 | island_c2 | 在 | 战役 VPK 内 | 可玩，未追 BOT | 前期 smoke |
| 3 | island_c3 | 在 | 战役 VPK 内 | 可玩，未追 BOT | 前期 smoke |
| 4 | wheat_c1 | 在 | 战役 VPK 内 | 可玩，未追 BOT | 前期 smoke |
| 5 | wheat_c2 | 在 | 战役 VPK 内 | 可玩，未追 BOT | 前期 smoke |
| 6 | wheat_c3 | 在 | 战役 VPK 内 | 可玩，未追 BOT | 前期 smoke |
| 7 | maze_alone | 在（maps 根） | 在 | BOT 2/3，**已结案为已知限制**（台面唇口可用带宽 = 碰撞盒） | R281 |
| 8 | maze_c2 | 在 | 在 | 未追 BOT | 前期 |
| 9 | maze_c3 | 在 | 在 | BOT 0/3，**暂停**（fail_count=3） | R277 |
| 10 | metro_c1 | 在 | 在（R278 补齐） | 闭环 | R278 smoke |
| 11 | metro_c2 | 在 | 在（R282 补齐） | 闭环 | R283 smoke |
| 12 | metro_c3 | 在 | 在（R282 补齐） | 闭环 | R283 smoke |
| 13 | skyscraper_c1 | 在 | 在 | 未追 BOT | 前期 |
| 14 | skyscraper_c2 | 在 | 在 | NAV 只读查询 6/6 路径 ok | R279 |
| 15 | skyscraper_c3 | 在 | 在 | 未追 BOT | 前期 |

## 本轮覆盖对象
5 个战役入口（跨全部 15 图）：`island_campaign` / `maze_campaign` / `metro_campaign` / `skyscraper_campaign` / `wheat_campaign`。
工程侧 `missions\` 从"不存在"变为"5 份齐全且与游戏侧同哈希"。

## 未闭环清单（跨轮遗留）
1. `metro_campaign` / `skyscraper_campaign` 的 `"Name"` 非法 → 引擎每次启动 12 条告警（2 份 × 6）→ 下一轮处理
2. `_pack_metro.vpk` / `_pack_skyscraper.vpk` 内 mission 与散装不一致（494 vs 700、596 vs 991）→ 旧壳包，不重打包
3. 6 张 island/wheat 的 NAV 头仍在战役 VPK 内，未单独落盘
4. `maze_alone` BOT 2/3、`maze_c3` BOT 0/3 → 已知限制，停止追查
5. `maps\_repack_maze_campaign\maps\maze_alone.bsp` 14,194,032 B 与正式 16,145,280 B 不一致（VPK staging 旧副本）
6. 回收站 181 项 / 329,117,423 B 无法由未提权进程清空

## 数据来源
覆盖状态取自 `reports\r88_autopilot_state.md` 历史段与 `reports\r284_missions_audit.json`；本轮未产生新的地图侧测量。
