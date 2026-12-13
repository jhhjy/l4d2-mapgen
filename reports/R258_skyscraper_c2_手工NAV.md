## R258 简报：skyscraper_c2 检修台手工 NAV 面

### 结论
- 已把 4 个手工 NAV 面写入正式 `skyscraper_c2.nav`，正式 NAV 由 `3,604,582 B / 8288...` 变为 `3,597,349 B / D1AF...`；正式 BSP 与 VMF 哈希未变。
- NAV 图形路径已通：`ground→deck` 为 `ok=true, count=4`，`step1→deck` 为 `ok=true, count=2`。
- BOT 实走 **未完全通过**：1/3 BOT 曾站到 `z400.031` 台面北缘（`x=-3102.32, y=-222.315`），未走到台面中心 `y<=-238`；`bots_on_deck=0`、`pass=false`。本轮按“路径已验证”写回正式 NAV，但只能算部分交付。

### 本轮改动
- 目标图：`skyscraper_c2`。
- 方法：用 `nav_save_selected` 导出全量 NAV KeyValues，确认 area 283 的真实格式；再用 `nav_merge_mesh` 导入手工面。
- 新增面：
  - `10650` 地面连接面：`x -3055..-3022 / y -204..-188 / z376.031`，与 area 283 重叠 3 单位，`East→283`。
  - `10651` step1：`x -3141..-3055 / y -204..-188 / z384.031`。
  - `10652` step2：`x -3141..-3055 / y -220..-204 / z392.031`。
  - `10653` deck：`x -3141..-3055 / y -335..-220 / z400.031`，把原 step3 与主台合并为一个 z400 面，减少接口。
- 导入后 NAV 面数 `3,383`；deck 中心 `id=10653 c=-3098,-277.5,400.031`。

### 证据
- `reports/r258_manual_nav_4areas_audit.json`：`merge_done=true`、`save_done=true`、`query_done=true`；`ground_to_deck ok=true count=4`。
- `reports/r257_skyscraper_c2_retest_audit.json`：`pass=false`、`bots_on_deck=0`、`bots_on_top=0`；BOT1 `max_z=400.031`、final `(-3102.32,-222.315,400.031)`；BOT0 `max_z=384.0`；BOT2 final `z376.031`。
- `reports/r258_formal_smoke.json`：正式图 `loaded=true`、`bad=[]`、截图 1280×720。
- 正式文件：
  - BSP `30,585,153 B / 48C8D238...`（未变）。
  - NAV `3,597,349 B / D1AFB817...`（新）。
  - VMF `5,424,570 B / 5A18EEFD...`（未变）。
  - 工程副本 `maps/campaign/skyscraper_c2.nav` 同新 NAV。

### 备份与清理
- 正式 NAV 备份：`D:\L4D2_Work\r258_skyscraper_c2_nav_20261201-193859`（含旧 NAV、BSP、VMF）。
- 临时归档：`D:\L4D2_Work\r258_temp_archive_20261201-194035`，`328,463,637 B`。
- 已尝试 `Clear-RecycleBin -Force`，未报错；未再枚举被系统拒绝的回收站目录。
- 检查时可用内存约 `6.72 GB`，无 `left4dead2/vbsp/vvis/vrad` 残留。

### 未解决
- 台面北缘 `y≈-222` 到主台 `y≤-238` 之间仍可能有一道物理接缝，或 BOT 只是缺少“上台目标”；下一步二选一：
  1. 在 `y=-236` 接缝加 4 单位小坡/薄踏面，重编译 VMF；
  2. 给 BOT 加显式目标（`nb_move_to_cursor` 只对 NextBot，不适合幸存者 BOT；需要另找 `bot_mimic`/手动走位方案）。
- 本轮没有写成“BOT 全通过”，不把 `pass=true` 写进覆盖表。

### 参考
- https://developer.valvesoftware.com/wiki/Nav_Mesh_Editing/en
- https://developer.valvesoftware.com/wiki/Nav_gui
- https://developer.valvesoftware.com/wiki/Nav_Mesh/Console_commands

### 信心
- 数据与文件哈希：9/10。
- BOT 上台效果：5/10（低于 7，标注为不确定）；NAV 路径本身已验证，但 BOT 实走未到中心。
