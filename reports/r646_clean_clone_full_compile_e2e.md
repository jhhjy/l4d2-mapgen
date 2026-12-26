# R646 · 全 18 图干净克隆 `-Compile` 端到端复现（基于 R645 终态）

- 轮次：R646（P1，质量优先）
- 结论：**通过**。干净影子仓库 + 六类各 146 文件干净 GameDir 按控制台默认参数串行执行 6 类 18 图 `-Compile`，**6/6 exit 0、18/18 VMF 与 canonical 逐字节一致、18/18 BSP 尺寸等于原始编译基线、`TEXINFO/TEXDATA/FACES/MODELS` 关键 lump 18/18 一致、18/18 部署清单 ok 且缺失与哈希错配均为 0**。
- 代码基线：仓库 HEAD `13b4ae82b705c36ffd3b9ceae3b638ed2ba37dfe`（R645）；本轮**不修改生成器/构建器代码**，只新增本报告与自动统计 JSON。
- 执行时间：2026-12-27 03:16:10–03:35:38（UTC+8），串行合计 **1,148.998 s（19 分 8.998 秒）**。
- 执行环境：本机 Windows 本地环境，PowerShell 5.1 子进程 + PowerShell 7 包装层，Node v22.23.2；单编译进程串行，不启动游戏、不打包 VPK。
- 证据入口：`_r646_work/r646_verify.json`、`reports/r646_clean_clone_full_compile_e2e_stats.json`。

## 1. 为什么做 R646

R644 在干净 GameDir 实跑了四类 12 图 `-Compile`，但当时 wheat_c1/c2 的 VMF 仍有历史漂移，且源码早于 R645 的修复；R645 证明了合并后的 HEAD 可冷生成 18/18 canonical VMF，但只跑到 VMF 层（不编译、不打包）。两者之间存在一个没有被实跑覆盖的组合：**R645 终态（canonical `tool/asset-index.json` + 逐行保留混合换行）在干净克隆里按控制台默认 `-Compile` 入口能否一次打穿全六类 18 图**。

R646 把这个组合缺口补齐：不重走单类局部验证，直接使用仓库 HEAD 解出的干净影子仓库与全新 146 文件隔离游戏目录，按控制台默认参数串行跑完全部六类三关，并以 VMF/BSP/资产部署/日志顺序/环境快照五层证据验收。

## 2. 执行边界与准备

- **干净影子仓库**：`git archive HEAD` 解出 `_r646_work/shadow_repo`，准备后 683 文件；硬断言 `tool/generated=false`、`.cache/asset-index.json=false`、canonical `tool/asset-index.json=true`（SHA256 `38CD24122D6CE3FA27D06B699CED04F37CF9C418214D19F87A9810E3CD11FDDA`）；6 个关键源文件（`coord2map.mjs`、`lib/vmf.mjs`、`build-asset-index.mjs`、`asset-index.json`、`build_type_campaign.ps1`、`deploy_compile_assets.mjs`）与仓库 HEAD 哈希逐一相同。
- **离线基础设施夹具**：只从 `_r645_work/shadow_repo/tool/.cache` 复制 3 份 `osm-*.json` 与 2 张 `dem/*.png`，不补任何 `asset-index.json` 缓存，故路径选择必须命中仓库内 canonical 索引。
- **六类隔离 GameDir**：从 `_r643_work/compilegame_clean`（146 文件，82 VPK，0 loose 自制资产）硬链接克隆出 `game_{island,wheat,maze,bridge,metro,highrise}`，跑前快照逐类均为 146 文件、SHA256 `E3505227851FB3AF8C378AF2212981D787139E7B5C64BE1C4B1DCEE44ECDFF2C`。
- **真实游戏目录**：跑前只读快照 84,441 文件，SHA256 `FC8A7C1CBCEB44E42C869F5C905336B7BDB6B597A5E07A952F0A8B3EFF6C422C`，供跑后逐路径比对。
- **调用口径**：`tool/build_type_campaign.ps1 -Type <type> -Name <name> -Center 22.8170,108.3665 -OutDir _r646_work/out_<type>_compile_r646 -GameDir _r646_work/game_<type> -Compile -Weather auto -TimeOfDay auto`；**不传 `-DeployAssets`、不传 `-Package`**。顺序为 `bridge → maze → metro → island → wheat → highrise(city)`；bridge 先单独预检，其余五类沿用同一单类包装脚本串行续跑，任一非零退出即停止（实际 6/6 均为 0）。

## 3. 运行与日志结果

| 类型 | 地图名前缀 | exit | 耗时 s | stdout B | stderr B | 三关完成标记 | 致命/错误命中 | lenient 告警 | 部署/编译/vbsp 事件 | 三关状态 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| bridge | bridge_c1..c3 | 0 | 21.144 | 5,115 | 0 | 1 | 0 | 0 | 3/3/3 | 3 OK |
| maze | maze_c1..c3 | 0 | 52.280 | 10,974 | 0 | 1 | 0 | 0 | 3/3/3 | 3 OK |
| metro | metro_c1..c3 | 0 | 186.144 | 29,765 | 0 | 1 | 0 | 3 | 3/3/3 | 3 OK |
| island | island_c1..c3 | 0 | 112.105 | 29,777 | 0 | 1 | 0 | 0 | 3/3/3 | 3 OK |
| wheat | wheat_c1..c3 | 0 | 418.439 | 29,491 | 0 | 1 | 0 | 0 | 3/3/3 | 3 OK |
| highrise | city_c1..c3 | 0 | 358.886 | 37,511 | 0 | 1 | 0 | 0 | 3/3/3 | 3 OK |
| **合计** | **18 图** | **6/6=0** | **1,148.998** | — | **0** | **6/6** | **0** | **3** | **18/18/18** | **18 OK** |

- 错误关键字扫描（`FATAL`、`leaked`、`OUTSIDE THE MAP`、`Error:`、`Error`、`FAILED`、`missing material`、`缺材质`）六类合计命中 **0**；`stderr` 合计 0 B。
- metro 的 3 条 lenient 告警均为既有的 R458 电梯门面自检失败后放行（c1/c2/c3 各 1 条），不产生 `FATAL`，且三关均 OK。
- 每类三关日志均符合 **编译指令 → 资产部署 → `vbsp OK`** 的顺序（18/18 部署行 `缺失=0`）；`order_all_ok` 6/6=true。
- 六类 `reports/r148_campaign_<campaign>.json` 均写入影子仓库：`asset_deploy_active=true` 且 `asset_deploy_skipped_real_game=false` 6/6，`levels` 状态为 OK 18/18；`highrise` 类型对应 `r148_campaign_city.json`。

## 4. 资产部署与隔离环境

- 18/18 `*.assetdeploy.json` 的 `ok=true`；累计 `files_planned=1063`、`files_copied=282`、`files_unchanged=781`、`files_verified=1063`、`bytes_total=1,742,717,246`；`missing_custom_total=0`、源文件缺失 0、源哈希错配 0、目标缺失 0、目标哈希错配 0、未解释错配 0。
- 4 条跨关覆盖全部可解释并被后续关清单哈希确认：metro_c1/c2 各 1、city_c1/c2 各 1（共享脚本由后续关覆盖）；18 图最终目标文件均与对应清单哈希一致。
- 六类隔离目录跑后新增均为合法自制 loose 资产，既有 146 文件 **删除 0、修改 0**，新增路径全部落在 `left4dead2\\{materials,models,scripts}` 白名单内：

| 类型 | 跑前文件 | 跑后文件 | 新增 loose | 删除 | 变化 | 非白名单新增 |
|---|---:|---:|---:|---:|---:|---:|
| bridge | 146 | 160 | 14 | 0 | 0 | 0 |
| maze | 146 | 158 | 12 | 0 | 0 | 0 |
| metro | 146 | 220 | 74 | 0 | 0 | 0 |
| island | 146 | 202 | 56 | 0 | 0 | 0 |
| wheat | 146 | 211 | 65 | 0 | 0 | 0 |
| highrise | 146 | 283 | 137 | 0 | 0 | 0 |

- 模板 `_r643_work/compilegame_clean` 跑后仍 146 文件，逐路径新增/删除/变化 0/0/0；真实游戏目录跑后 84,441 文件、与跑前快照同 SHA256，逐路径新增/删除/变化 **0/0/0**。
- 影子仓库跑后 725 文件，仍无 `tool/generated`、无 `.cache/asset-index.json`，canonical `tool/asset-index.json` 仍在且 SHA256 不变，六类报告齐全；收尾时 `left4dead2/vbsp/vvis/vrad` 残留进程数 **0**。

## 5. 逐图 VMF / BSP 验收台账

口径说明：VMF 与 canonical 正式终版逐字节比较，并为 18/18，总字节 101,382,535 B。BSP 与对应**原始编译基线**比较（island/wheat/maze/bridge 沿用 R644 的 R618/R624/R627/R628/R635 基线；city/metro 沿用 R643 的 R642 原始编译基线）；本轮输出为干净 `-Compile` 的原始编译 BSP，不替代后续烘焙/字典修复后的正式发包 BSP。18/18 BSP 大小完全相等，总字节 388,107,176 B。

| 地图 | VMF B | VMF 一致 | BSP 输出 / 基线 B | 尺寸一致 | lump 一致 | 差异 lump（长度均相等） | 清单 planned / missing |
|---|---:|---|---:|---|---:|---|---:|
| island_c1 | 9,424,164 | 是 | 22,602,200 / 22,602,200 | 是 | 60/64 | DETAIL_SPRITE_KINDS, AMB_INDEXES, PHYSICS, GAME_LUMP | 56 / 0 |
| island_c2 | 9,669,314 | 是 | 23,228,876 / 23,228,876 | 是 | 60/64 | DETAIL_SPRITE_KINDS, AMB_INDEXES, PHYSICS, GAME_LUMP | 56 / 0 |
| island_c3 | 9,373,050 | 是 | 21,616,564 / 21,616,564 | 是 | 59/64 | LIGHTING, DETAIL_SPRITE_KINDS, AMB_INDEXES, PHYSICS, GAME_LUMP | 56 / 0 |
| wheat_c1 | 3,997,879 | 是 | 22,429,572 / 22,429,572 | 是 | 62/64 | PHYSICS, GAME_LUMP | 65 / 0 |
| wheat_c2 | 4,419,710 | 是 | 40,587,588 / 40,587,588 | 是 | 62/64 | PHYSICS, GAME_LUMP | 54 / 0 |
| wheat_c3 | 4,274,533 | 是 | 22,879,392 / 22,879,392 | 是 | 62/64 | PHYSICS, GAME_LUMP | 65 / 0 |
| maze_c1 | 2,119,014 | 是 | 15,619,076 / 15,619,076 | 是 | 62/64 | PHYSICS, GAME_LUMP | 12 / 0 |
| maze_c2 | 2,874,534 | 是 | 16,096,676 / 16,096,676 | 是 | 62/64 | PHYSICS, GAME_LUMP | 12 / 0 |
| maze_c3 | 4,884,805 | 是 | 25,868,744 / 25,868,744 | 是 | 62/64 | PHYSICS, GAME_LUMP | 12 / 0 |
| bridge_c1 | 549,575 | 是 | 3,079,048 / 3,079,048 | 是 | 62/64 | PHYSICS, GAME_LUMP | 14 / 0 |
| bridge_c2 | 693,226 | 是 | 4,377,932 / 4,377,932 | 是 | 62/64 | PHYSICS, GAME_LUMP | 14 / 0 |
| bridge_c3 | 471,952 | 是 | 2,564,376 / 2,564,376 | 是 | 62/64 | PHYSICS, GAME_LUMP | 14 / 0 |
| metro_c1 | 4,917,493 | 是 | 14,630,944 / 14,630,944 | 是 | 61/64 | PHYSICS, GAME_LUMP, PAKFILE | 74 / 0 |
| metro_c2 | 4,863,542 | 是 | 14,780,980 / 14,780,980 | 是 | 61/64 | PHYSICS, GAME_LUMP, PAKFILE | 74 / 0 |
| metro_c3 | 4,942,699 | 是 | 14,847,068 / 14,847,068 | 是 | 61/64 | PHYSICS, GAME_LUMP, PAKFILE | 74 / 0 |
| city_c1 | 11,118,622 | 是 | 46,020,788 / 46,020,788 | 是 | 62/64 | PHYSICS, GAME_LUMP | 137 / 0 |
| city_c2 | 10,460,543 | 是 | 42,393,336 / 42,393,336 | 是 | 62/64 | PHYSICS, GAME_LUMP | 137 / 0 |
| city_c3 | 12,327,880 | 是 | 34,484,016 / 34,484,016 | 是 | 62/64 | PHYSICS, GAME_LUMP | 137 / 0 |

- **关键结构 lump 18/18 完全一致**：`TEXINFO`、`TEXDATA`、`FACES`、`MODELS`；此外 `ENTITIES`、`LIGHTING_HDR` 18/18 一致。
- **BSP 逐字节一致为 0/18，但不构成差异阻断**：18 张 BSP 的 64 个 lump 中 59–62 个逐字节一致，剩余差异全部是编译器生成的易变 lump 且对应长度完全相等；分布与 R643/R644 的既有结论一致——`PHYSICS`、`GAME_LUMP` 18/18 均有差异；island 另含 `DETAIL_SPRITE_KINDS`/`AMB_INDEXES`（c1–c3）与 `LIGHTING`（仅 c3）；metro 另含 `PAKFILE`（c1–c3）。VMF、总 BSP 尺寸、几何/材质/模型/实体与光照 HDR 结构均未出现漂移。
- **R645 修复在 BSP 层得到复核**：wheat_c1/c2 的 VMF 已回到 canonical 字节，编译 BSP 尺寸分别与 R627/R628 原始基线 22,429,572 / 40,587,588 B 完全一致（R644 当时分别为 10/12 尺寸一致，wheat_c1/c2 不达标）；maze_c3/bridge_c3 的换行修复也未改变输出字节。

## 6. 与 R644/R645 的关系、边界与后续

- 本轮确认 **R645 终态 ──干净冷生成──▶ 18/18 canonical VMF ──`-Compile`──▶ 18/18 原始编译 BSP + 干净资产部署** 全链闭合；不修改任何生成器、构建器、素材清单或正式产物，不重编/不重打正式 VPK、不重跑 NAV 与游戏内 smoke（正式 BSP/NAV/VPK 未被本轮改写，既有门禁/实拍证据继续有效）。
- 原始编译 BSP 与正式发包 BSP 的边界不变：本轮产物位于 `_r646_work/out_<type>_compile_r646/`，用于验证构建链；城市 cubemap 烘焙、metro 字典修复、island 等后处理链不属于本轮。
- 若未来改动生成几何/实体、`tool/asset-index.json` 分类序列、部署脚本或 VMF 归一/换行逻辑，应重新执行本 R646 六类 18 图干净克隆 `-Compile` 验收。
- **挂账**：R644（`3b02c0d`）、R645（`13b4ae8`）与 R646 本轮提交仍只在本地，未推送；夜间不在用户授权窗口，未绕过权限强推。待 12:00–24:00 窗口一次补推 `origin/main` 并用 `git ls-remote` 核验远端 SHA 后，再把 R644/R645（以及本轮提交完成后的 R646）置 DONE。

## 7. 证据索引与复现脚本

- 驱动/探针：`_r646_work/prepare_r646.ps1`、`run_type_r646.ps1`、`run_rest_r646.ps1`、`snapshot_after_r646.ps1`、`verify_r646.mjs`、`make_r646_stats.mjs`。
- 机器可读结果：`_r646_work/prepare_r646.json`、`_r646_work/r646_verify.json`、`reports/r646_clean_clone_full_compile_e2e_stats.json`。
- 运行日志：`_r646_work/logs/{bridge,maze,metro,island,wheat,highrise}_compile_r646.out.log`、同名 `.err.log`、`.meta.json` 与 `*.exit.txt`。
- 快照证据：`_r646_work/game_<type>_{before,after}.txt`、`template_{before,after}.txt`、`real_game_snapshot_{before,after}.txt`、`snapshot_after_meta_r646.json`。
- 输出产物：`_r646_work/out_<type>_compile_r646/`（18 张 `.vmf`、`.bsp`、`.assetdeploy.json` 与 `.assets/` 等）。
- 统计口径：`_r646_work/r646_verify.json` 中 `counts.all_primary_acceptance_met` 由探针汇总；报告与统计数字均由 `make_r646_stats.mjs` 从证据文件自动计算，非手抄。

## 8. 验收判定与信心

- 全部主验收项通过：VMF 18/18 逐字节、BSP 18/18 尺寸与 4 个关键 lump、部署 18/18、顺序 6/6、exit 6/6、错误 0、真实游戏/模板 0/0/0、残留进程 0。
- 信心指数：**9/10**。扣 1 分：未在真实游戏里加载这些原始编译 BSP，且未重打 VPK/NAV；但正式产物未变，既有实机证据继续覆盖正式发包链路，不影响本轮“干净环境可复现构建”的结论。