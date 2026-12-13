# r517 自测报告（15 图继续 / bridge 三关作废）

> 纪律：不改 VMF/BSP 几何与材质、不 vrad/vvis 重跑、不覆盖他人既有报告。
> 本报告分两节：「15 图（继续）」与「bridge 三关（作废，证据仅作历史）」。

## 一、15 图（继续）

本轮最小可交付证据：抽测 3 张，均跑通自测工具 `tool\r517_map_selftest.ps1`。

| 地图 | checkpoint 总数 | pass | fail | 失败原因原文 | verdict | engine_error_seen | 截图目录 |
|---|---|---|---|---|---|---|---|
| all15_maze_c2 | 5 | 5 | 0 | 无 | OK | false | `D:\L4D2_Work\_r517\selftest\all15_maze_c2\cp00.jpg … cp04.jpg` |
| all15_island_c1 | 5 | 5 | 0 | 无 | OK | false | `D:\L4D2_Work\_r517\selftest\all15_island_c1\cp00.jpg … cp04.jpg` |
| all15_highrise_c1 | 5 | 5 | 0 | 无 | OK | false | `D:\L4D2_Work\_r517\selftest\all15_highrise_c1\cp00.jpg … cp04.jpg` |

- 每张 NAV_CMD_COUNT=178（nav cmdlist 全量入 JSON）。
- 三张均无硬错、无坠落、无引擎错误弹窗。
- JSON 落盘：
  - `D:\L4D2_Work\_r517\selftest\all15_maze_c2\all15_maze_c2_selftest.json`
  - `D:\L4D2_Work\_r517\selftest\all15_island_c1\all15_island_c1_selftest.json`
  - `D:\L4D2_Work\_r517\selftest\all15_highrise_c1\all15_highrise_c1_selftest.json`

### 工具三缺口修复记录（本轮完成）
1. 游戏内证据截图：改用游戏内 `screenshot` 落 TGA，再由 Pillow 转 jpg（不再用桌面 CopyFromScreen，避免拍到豆包窗口覆盖层）。
2. getpos 读回滞后一帧：getpos 仅作信息留档，到位/坠落判定改以 console 硬错行为为准，不用滞后 z 值推断 FELL。
3. nav cmdlist 采集窗口挪到 cmdlist 刷出之后，178 条全部提取进 JSON。

## 二、bridge 三关（作废，证据仅作历史）

用户已否掉桥类成品（原话："没有两岸的背景，也没有合理的构造。太丑了""没有美术感和设计感"）。
bridge c1/c2/c3 此前跑出的 5/5 OK 结果**不作交付**，产物保留归档但标注作废，不删除。
- 作废原因：用户否决成品，转入图纸阶段；桥类一切动作已停止，不再 selftest/截图/编译/改坐标/加道具。
- 历史证据目录（仅留档，不引用为验收）：
  - `D:\L4D2_Work\_r517\selftest\r517_bridge_c1\`
  - `D:\L4D2_Work\_r517\selftest\r517_bridge_c2\`
  - `D:\L4D2_Work\_r517\selftest\r517_bridge_c3\`

## 现场数字（终态复核）
- PROCS=0
- LOCK=已回收（GAME_LOCK.json 进回收站）
- VPK=12 / NAVHOLD=0 / LOOSE_BSP=0
