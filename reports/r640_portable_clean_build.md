# R640 构建脚本可移植 + 干净克隆全六类 18 图冷生成复现报告

- 日期：2026-12-26
- 性质：构建链可移植性与干净克隆端到端复现（承接 R637 只覆盖 city_c1 / wheat_c3 且直接调 coord2map 的缺口）
- 结论：**完成**。`build_type_campaign.ps1` 新增可选 `-GameDir`，默认仍指向真实游戏不变，并贯通到 coord2map、迷宫/桥（`L4D2_GAME`）及 cruise/skyisle（`--game` / `L4D2_GAME`）。在 `git archive HEAD` 干净影子仓库（无 `tool/generated`）+ 仅硬链接 42 个官方 VPK 的隔离 fake game（无 `bin`、无旧 loose）中，用全链脚本冷生成六类 18 图 VMF 全部 exit 0、18/18 换关/终局链核对通过；**8/18 与正式终版逐字节一致**，2/18 仅换行符差异（内容逐行一致），其余 8/18 的差异均已逐类定位原因。真实游戏 84,441 个文件零改动，真实仓库无额外改动，无编译/游戏/残留进程。

## 一、用户要求 / 主代理裁定 / 子代理建议

- **用户要求**：定时自动巡航继续精修；按队列推进 R640（先学后做、全中文注释、质量优先、技术问题主代理直接裁定、可上传 GitHub）。
- **主代理裁定**：R640 验收以“全链脚本 + 干净影子仓库 + 隔离 fake game”实跑为准；不把 metro/highrise 默认预设与正式冻结参数不同包装成“一致”，凡不能逐字节一致的逐类列出差异与原因；批量冷构建的 `-ElevatorFixLenient` 属于脚本既有开关，默认严格语义保持不变。
- **子代理建议**：无（本轮未派子代理）。

## 二、源码改动（全中文注释）

1. `tool/build_type_campaign.ps1`（+29/−9，实际整体 3 files +35/−9）
   - 新增可选参数 `[string]$GameDir = 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2'`，默认值与旧硬编码完全一致，默认行为不变；
   - 启动时校验 `-GameDir` 目录存在，不存在则给出明确中文报错；
   - coord2map 分支追加 `--game $Game`；
   - 迷宫/桥分支在子进程前设置并恢复 `L4D2_GAME=$Game`（桥类当前不读游戏文件，保持统一契约）；
   - cruise/skyisle 分支追加 `--game $Game`；
   - NAV 生成、VPK 打包等原有 `$Game` 使用点自然复用新路径。
2. `tool/gen_cruise.mjs`（+2/−1）：`GAME` 提前到参数解析之后，支持 `--game` / 环境变量 `L4D2_GAME`，默认仍为真实游戏路径。
3. `tool/gen_skyisle.mjs`（+2/−1）：同上。

语法核验：`node --check tool/gen_cruise.mjs` exit 0、`node --check tool/gen_skyisle.mjs` exit 0；PowerShell AST 解析 `build_type_campaign.ps1` 错误数 0。

## 三、隔离环境与实跑方法

- **影子仓库**：`git archive HEAD`（基线 `834d3bd`）解包到 `_r640_work\shadow_repo`，覆盖本轮 3 个修改后的工具文件；共 713 文件，`tool/generated` 不存在。
- **fake game**：`_r640_work\fakegame\left4dead2\` 仅硬链接真实游戏的 42 个官方 `*.vpk`；无 `bin`、无旧 loose 目录。生成期间生成器按仓库优先把材质/模型写入 fake game（68 个非 VPK loose 文件），真实游戏不受影响。
- **全链脚本调用**：统一经 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File shadow\tool\build_type_campaign.ps1 -Type <type> -Name <name> -OutDir ... -GameDir <fakegame>`，只出 VMF（不编译、不打包、不安装、不启动游戏）。
- **成功实跑**：首次依次 bridge / maze / wheat / island 均 exit 0；metro / highrise 在默认严格模式下因已知 R458 电梯门面自检 4 向全 0 于 c1 失败（各已产出 1 张 VMF，归档 `_r640_work\attempts_strict\`）；按脚本既有批量冷构建约定加 `-ElevatorFixLenient` 重跑，metro 11.5 s、highrise 26.7 s 均 exit 0 且各 3 张 VMF。
- **成功耗时**：bridge 2.0 s、maze 3.7 s、wheat 16.9 s、island 33.8 s、metro（lenient）11.5 s、highrise（lenient）26.7 s，合计 94.6 s。

## 四、18 图结果（生成 VMF vs 正式终版 VMF）

正式终版路径口径与 `tool/r631_pack_final_campaigns.py` 一致（island c3、四类 c3 取 R618/R635 终态，city/metro 取 R633 终态）。下表字节数为实际文件大小，实体/笔刷为统计值，资产列为本轮生成的 `<map>.assets` 文件数。

| 类型 | 地图 | 结论 | 冷生成字节 | 正式字节 | 实体（生/正） | 笔刷（生/正） | 生成资产文件 |
|---|---|---|---:|---:|---:|---:|---:|
| island | island_c1 | 逐字节一致 | 9,424,164 | 9,424,164 | 583/583 | 2321/2321 | 5 |
| island | island_c2 | 逐字节一致 | 9,669,314 | 9,669,314 | 781/781 | 2472/2472 | 5 |
| island | island_c3 | 逐字节一致 | 9,373,050 | 9,373,050 | 790/790 | 2296/2296 | 5 |
| wheat | wheat_c1 | 不一致 | 3,997,598 | 3,997,879 | 828/829 | 2438/2438 | 42 |
| wheat | wheat_c2 | 不一致 | 4,419,148 | 4,419,710 | 1859/1862 | 2554/2554 | 42 |
| wheat | wheat_c3 | 逐字节一致 | 4,274,533 | 4,274,533 | 1232/1232 | 2556/2556 | 42 |
| maze | maze_c1 | 逐字节一致 | 2,119,014 | 2,119,014 | 506/506 | 1152/1152 | 0 |
| maze | maze_c2 | 逐字节一致 | 2,874,534 | 2,874,534 | 477/477 | 1487/1487 | 0 |
| maze | maze_c3 | 仅换行差异 | 4,884,811 | 4,884,805 | 532/532 | 2775/2775 | 0 |
| metro | metro_c1 | 不一致 | 4,530,729 | 4,917,493 | 486/540 | 2597/2780 | 5 |
| metro | metro_c2 | 不一致 | 5,093,216 | 4,863,542 | 505/535 | 2951/2756 | 5 |
| metro | metro_c3 | 不一致 | 4,631,122 | 4,942,699 | 484/542 | 2680/2798 | 5 |
| bridge | bridge_c1 | 逐字节一致 | 549,575 | 549,575 | 46/46 | 308/308 | 0 |
| bridge | bridge_c2 | 逐字节一致 | 693,226 | 693,226 | 64/64 | 391/391 | 0 |
| bridge | bridge_c3 | 仅换行差异 | 471,958 | 471,952 | 61/61 | 261/261 | 0 |
| city | city_c1 | 不一致 | 10,086,414 | 11,118,622 | 1865/2093 | 5778/6067 | 26 |
| city | city_c2 | 不一致 | 9,414,813 | 10,460,543 | 1666/1785 | 5411/5731 | 26 |
| city | city_c3 | 不一致 | 9,753,641 | 12,327,880 | 1697/1999 | 5595/6740 | 26 |

- 合计：冷生成 18 图 **96,260,860 B**，正式 18 图 **101,382,535 B**；按类型逐字节一致数：island 3/3、wheat 1/3、maze 2/3、bridge 2/3、metro 0/3、city 0/3，总计 **8/18**。
- 换关/终局链：18/18 通过核对（c1/c2 指向下一关，c3 无 `changelevel credits` 且有 `game_end`；city 三图按正式机制均为同图 `game_end/EndGame` 终局，`credits=0`、`EndGame=1`；全部生成 VMF `changelevel credits` 计数 0）。
- 生成的 `.assets`：island 各 5 文件、wheat 各 42 文件、metro 各 5 文件、city（highrise）各 26 文件；maze/bridge 无 `.assets` 目录（与历史产物形态一致）。

## 五、不逐字节一致的差异与原因（如实披露）

1. **maze_c3 / bridge_c3：仅换行差异（各 6 B）**。忽略行尾后两份文件逐行完全相同（diff=0）；R635 末关 `game_end` 追加块在正式版中为 LF，本轮脚本当前写出为 CRLF；实体数、笔刷数、终局链完全一致。
2. **wheat_c1 / wheat_c2：历史生成器漂移（-281 B / -562 B）**。两份正式 VMF 来自 R624–R628 历史基线；当前生成器在笔刷/侧面总量完全不变（c1 solids=2438/sides=12925，c2 solids=2554/sides=13517）前提下，实体数少 1/3（道具/贴花落位序列变化，忽略 id 后差异行 370/27）。wheat_c3（R635 终态）与当前生成器逐字节一致，证明不是本轮 `-GameDir` 改动引入；属历史生成器版本漂移，未在本轮修改地图内容。
3. **metro_c1/c2/c3：默认预设与正式冻结参数不同**。正式地铁图来自 R628 冻结口径（`--radius 120`、seed `2011/2012/2013`、三关同中心 `22.817,108.3665`、`--max-brushes 5000`、`--time-of-day predawn` 等）；`build_type_campaign.ps1` 当前 metro 默认为 `Radius=80`、中心按关北移、未传 seed、`--max-brushes 4200`。本轮按当前默认完成全链可移植性验证，未改默认参数以免影响既有用户入口。
4. **city_c1/c2/c3：专用夜景链 vs highrise 默认预设**。正式城市图由 R626/R633 专用命令生成（seed `2001/2002/3004`、`--time-of-day night --weather clear --light-boost 0.22 --ambient-boost 0.90 --night-light-scale 0.20 --night-neon-gain 0.45 --tone-max 0.88`，c3 加 `--wash-light 720`，并在生成后注入 16 点 cubemap）；`build_type_campaign` 的 highrise 分支默认是 predawn/12 层/120m，三张城市 VMF 本轮用于证明 highrise 分支可移植跑通，不能代表正式城市夜景产物。
5. **严格模式首次失败说明**：metro / highrise 默认走 R458 电梯门面严格闸门，c1 出现四向 `floor_probe=0`（脚本已知现象，批量冷构建应开 `-ElevatorFixLenient`）；本轮保留失败归档，不改变默认严格语义，lenient 重跑 exit 0。

## 六、隔离与零污染证据

- 影子仓库：713 文件；`shadow_repo\tool\generated` 不存在（田类/城市资产均仓库优先命中，未触发资产编译脚本）。
- fake game：42 个官方 VPK（硬链接，与真实游戏同大小）；`bin` 不存在；生成过程写入 68 个非 VPK loose 材质/模型/天空盒文件（均在 fake game 内）。
- 真实游戏：测试前后对 84,441 个文件做（size, mtime_ns）快照对比，**changed=0、added=0、removed=0**。
- 真实仓库：测试前后 `git status --porcelain` 一致（仅本轮 3 个修改源码 + 4 个既有未跟踪 `reports/r148_campaign_*.json`）；本轮不提交历史未跟踪文件。

## 七、边界与如实披露

- 本轮只验证到 VMF 生成与结构/哈希层：**未编译 BSP/NAV、未打包 VPK、未安装 addons、未启动游戏**；六套最终 VPK 与 R638 实机挂载结果不受影响（源生成器与素材未变）。
- `gen_cruise.mjs` / `gen_skyisle.mjs` 的 `--game` 支持已通过 `node --check` 与源码静态核对，但本轮未额外实跑这两类；`-GameDir` 对六类交付地图已通过全链脚本验证（含 `-ElevatorFixLenient` 批量口径）。
- 本轮修改工具源码后未重新生成正式地图或重打 VPK；后续若需完全复现 city/metro/wheat 正式产物，需沿用各自历史专用参数并额外执行 cubemap 注入/正式口径流程，不在 R640 范围内。
- 未使用子代理；未永久删除文件（严格模式失败产物为移动归档）。

## 八、证据与文件

- 统计 JSON：`reports/r640_portable_clean_build_stats.json`（15,682 B，由 `_r640_work/make_r640_stats.py` 从真实核对 JSON 生成，已脱敏）。
- 逐图核对与差异统计：`_r640_work/r640_verify.json`；生成脚本与日志：`_r640_work/run_all_r640.ps1`、`run_remaining_r640.ps1`、`_r640_work/logs/build_*.log`。
- 冷生成产物：`_r640_work/out/{island,wheat,maze,metro,bridge,highrise}`（共 18 VMF + 对应 `.assets`/json/route 等）；隔离环境：`_r640_work/{shadow_repo,fakegame}`；严格模式归档：`_r640_work/attempts_strict/`。
- 源码提交文件：`tool/build_type_campaign.ps1`、`tool/gen_cruise.mjs`、`tool/gen_skyisle.mjs`、本报告、统计 JSON。
- 信心指数：**9/10**（扣分项：8/18 非逐字节一致且 cruise/skyisle 未实跑；所有结论均附可复核的 SHA/大小/计数/快照证据）。