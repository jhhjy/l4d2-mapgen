# R513：NAV 生成推进到「custom analysis」后停住（2026-12-11）

## 结论
1. 夹具命令加 `host_framerate 0.1` 后，island_c1 的 nav 生成**首次走完采样与建面**：
   `Sampling walkable space → Creating navigation areas from sampled data → Connecting navigation areas → Merging navigation areas → Finding light intensity...DONE → Start custom...`。
2. 随后停在 `Custom game-specific analysis... 0%`，进程 CPU 由 64.0 s（62 s 时）缓慢爬到 66.7 s（394 s 时），约 **0.2–0.3 s CPU / 30 s**，NAV 未落盘（`NAV_READY=False`）。
3. 同一停点也出现在专用服务器：`navharness5_ded.log` 进图前 CPU 满核到 206.8 s，进图后 `207 → 207.4`（60 s 内）冻结，工作集 843 MB。
4. 因此瓶颈已从「采样太慢」推进到「custom analysis 阶段几乎不消耗 CPU」。按源码，该阶段是 `TerrorNavArea::CustomAnalysis()` 的逐 area PVS 计算（`terrornav.cpp:1762`，内部 `ForAllAreasInRadius` + `ParallelProcess`），属 O(area²) 重活；现在 CPU 近零，更像**停摆/被压帧**而非单纯算力不足。

## 证据
- `D:\L4D2_Work\_r511\navharness_all15_island_c1_20261211-101628.log`
  - `HARNESS_BSP=...\navharness5\all15_island_c1.bsp bytes=15309412`
  - `WAIT i=15 s=32.2 cpu=53.9`；`i=30 s=62.3 cpu=64`；`i=195 s=393.6 cpu=66.7`；`NAV_READY=False elapsed_s=421.7`
- `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log`（该次运行）
  - 依次出现 `Sampling walkable space...`（两次）、`Creating navigation areas from sampled data...`、`Connecting navigation areas...`、`Merging navigation areas...`、`Finding light intensity...DONE`、`Start custom...`、`Custom game-specific analysis... 0%`
- 对照：`navharness_all15_island_c1_20261211-101039.log`（命令内加 `engine_no_focus_sleep 0`）
  - `cpu=4.8@2s → 31@273s`，约 2.8% 单核占用，300 s 内停在 `Sampling walkable space...`，说明该 cvar 走服务器命令通道**未改变压帧**。
- 源码：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\terrornav.cpp:1762`（CustomAnalysis）、`:4502`（BeginCustomAnalysis）、`nav_generate.cpp:3846-3868`（CUSTOM 状态机与 0% 进度打印点）。

## 本轮代码改动
- `tool/r511_make_navharness.ps1`：新增 `-InjectCommand` 参数（默认 `sv_pausable 0;sv_cheats 1;nav_generate`），把注入命令串参数化，便于逐条 A/B；注释写明「sv_pausable 必须最前、nav_generate 最后」。
- `tool/build_all_15maps.ps1`：新增 `-NavReuse` 并透传给 `build_type_campaign.ps1`（R503 已实现），同时把 `NavReuse` 纳入类型级缓存键；默认关闭，不改变默认链行为。
- 两个脚本均通过 PowerShell 语法解析（errors=0）；`-NavReuse` 仅完成静态接线，**尚未实跑构建验证**。

## 未形成明显效果
- NAV 仍 0/15；`host_framerate 0.1` 只是把「采样」段从 20 分钟级压到 3 分钟内，未能产出 NAV。
- `engine_no_focus_sleep 0` 走地图内命令通道无效（CPU 仍约 2.8%）。
- `-dedicated` 仍在进图后停在同一阶段。

## 下一步
1. 用最小图 `all15_maze_c1` 跑同一夹具（`host_framerate 0.1`，等待 15 分钟），验证该通道能否在 area 数较少的图上**产出第一个 NAV**；能产出即证明通道成立，再回头攻 island 的 custom analysis。
2. 若 maze 也停在 0%，在该阶段连续采样 10 分钟，记录百分比是否递增，以区分「慢」与「死锁」；同时检查 `nav_max_view_distance` 与 PVS 哈希初始化路径。
3. 现场已复位：游戏进程 0、addons 12/12、`maps` 下夹具 BSP 已删除。

## R513 突破：首个 NAV 产出（maze_c1）
- 夹具 navharness_maze\all15_maze_c1.bsp（14,622,456 B，命令 sv_pausable 0;sv_cheats 1;host_framerate 0.1;nav_generate）在 2026-12-11 10:25:43 启动，19 秒内输出 Generation complete! 5.6 seconds elapsed.，NAV 落盘 211,567 B。
- 补头：NAV_PATCH_OK=1 old=14622456 new=14622192 bytes=211567，产物 D:\L4D2_Work\_r513\maze_c1\all15_maze_c1.nav，SHA256 1899C50FC7639EC2D1E57916AB37A6E82032FCBF574B5BDA1F0975B568D62EE2。
- 连通审计：areas=661 comps=1 main%=100.0 outside=0 ladder=0，z 0~144，x -412~4412，y -838~4638（D:\L4D2_Work\_r513\maze_c1\nav_audit.json）。
- 装载复测暴露新链条：正式 BSP+补头 NAV 进图仍报缺少 stringtable dictionary，随后引擎判 NAV 过期并自动重生成 NAV、回写字典；进程被提前结束后 BSP 未落盘（仍 14,622,192）。
- 结论：通道已证明可产出合格 NAV（小图 19 秒）；要进图不重生成，必须先把 stringtable dictionary 固化进 BSP，再按固化后的 BSP 长度补 NAV 头。
- 现场：游戏进程 0、addons 12/12、maps 下临时 BSP/NAV 已删，产物与审计在 _r513\maze_c1。
