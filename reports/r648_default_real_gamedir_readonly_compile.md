# R648 · 默认真实游戏目录 `-Compile` 零写入保护：生成阶段只读门 + 隔离自动部署回归

- 轮次：R648（质量优先，主代理裁定）
- 结论：**通过**。为 `coord2map.mjs` 补齐默认只读保护与 `--no-game-write` / `--allow-game-write` 开关，构建器在默认真实游戏目录且未显式 `-DeployAssets` / `-Install` 时传入 `--no-game-write`。以**不传 `-GameDir`、不传 `-DeployAssets`、不传 `-Package`**的默认真实游戏路径实跑六类 18 图 `-Compile`：**6/6 exit 0、18/18 VMF 与 canonical 逐字节一致、18/18 BSP 尺寸等于原始编译基线、四项关键结构 lump 18/18 一致、18/18 编译成功、部署事件 0、生成阶段只读拦截 129 项、真实游戏 84,441 文件逐路径 0/0/0**；另以 688 文件干净影子仓库 + 全新六类 146 文件隔离 GameDir 回归，自动部署仍 **18/18 清单 ok、planned 1063 / copied 282 / unchanged 781 / bytes 1,742,717,246 B 与 R647 完全一致**。
- 代码基线：仓库 HEAD `3326b7046c8d763dfef6ddabda1be9d525b875cb`（R647）；本轮修改 2 个源码文件 `tool/coord2map.mjs`（+96/−19）、`tool/build_type_campaign.ps1`（+11/−0），合计 +107/−19，全部带中文注释；不改生成几何、实体、VMF 内容或编译参数。
- 执行时间（2026-12-27，UTC+8）：真实默认路径预检 05:34:45–05:35:12；主验证 05:35:46–05:54:56，串行合计 **1,149.348 s（19 分 9.348 秒）**；隔离回归 05:55:10–06:14:20，串行合计 **1,149.940 s（19 分 9.940 秒）**；两轮主运行合计 **2,299.288 s（38 分 19.288 秒）**。
- 执行环境：本机 Windows，PowerShell 5.1 子进程 + PowerShell 7 包装层，Node v22.23.2；单编译进程串行，不启动游戏、不打包 VPK；继续注入 R647 离线 `fetch` 硬禁用守卫。
- 证据入口：`_r648_work/r648_verify.json`（SHA256 `7A7254B2186848332195237C3C07472F0A775744D3AAA6C2390B46FFA9E73FC2`）、`_r648_iso/r648_iso_verify.json`（SHA256 `3A67A9CFD82357B3DF7BF22B53716D088B60BEE6D3D6B493D9A73F2450A3CB84`）、`reports/r648_default_real_gamedir_readonly_compile_stats.json`（SHA256 `ACB61AB970BB21980F9441EFA7B4C08863167F0D522DB217C7DB69B6DAACD7C2`）。

## 1. 为什么做 R648

R644 报告第 9 节留下一个绕过点：构建器 R643 虽已在默认真实游戏目录跳过 `deploy_compile_assets`，但 `coord2map.mjs` 在 VMF 生成阶段仍会自行向 `opt.game\left4dead2` 同步自制材质、模型、天空盒与霓虹 VMT 等 loose 文件；也就是说用户在控制台默认勾选 `-Compile` 仍可能改动真实游戏目录。R648 将这条生成阶段写路径也纳入统一只读策略：

- 默认真实游戏路径的生成阶段强制只读，不因某个次要分支漏传开关而写真实游戏；
- 只读时自制资产仍写入输出目录的 `<map>.assets/`，不影响后续显式部署或打包；
- 隔离 `-GameDir` 与显式 `-DeployAssets` / `-Install` 行为保持不变。

## 2. 改动内容

### 2.1 `tool/coord2map.mjs`（+96/−19）

- 新增 CLI 开关 `--no-game-write`（强制只读）与 `--allow-game-write`（显式放行生成阶段写 loose）。
- 建立 `gameWriteGuard`：默认真实路径 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2`（规范化全小写、去尾斜杠比较）自动只读；`--allow-game-write` 或 `--install-addon`（未同时 `--no-game-write`）才放行；`skipGameWrite(kind, detail)` 记录跳过项，`gameWriteGuardSummary()` 汇总并输出 `真实游戏目录只读保护：本图跳过写入游戏目录 N 项（…）`。
- 只读门覆盖 6 组生成阶段写路径（对应 8 类 skip 标记）：
  1. 城市夜空盒 `ensureCityNightSky`：跳过写入真实游戏 skybox（`city_skybox`）；
  2. 田类模型缺失自动跑 `make_r618_farm_assets.py --game`：跳过（`farm_auto_assets`）；
  3. 城市 `ac_outdoor_clean001` 模型四件套与 VMT：跳过写游戏 loose（`city_model`、`city_vmt`），仍写 `<map>.assets`；
  4. 田类材质/模型写游戏 loose：跳过（`farm_material`、`farm_model`），仍写 `<map>.assets`；
  5. 生成/仓库/Web 材质同步：只读时仅统计有差异文件数，不 `mkdir`、不 `cpSync`（`generated_materials`）；
  6. 地图本地霓虹 VMT 同步：只读时仅统计差异，不建目录、不复制（`neon_materials`）；
  - 每图末尾另输出一行汇总 `跳过写入游戏目录 N 项（…）`，便于日志层逐图验收。
- R611 幕墙蒙版仍走 `--only-repo`；`addStorm3d` 写仓库 `maps/instance` 而非游戏目录；vbsp/vvis/vrad 与白顶清理、Python 注入等逻辑未改；`node --check` 通过。

### 2.2 `tool/build_type_campaign.ps1`（+11/−0）

- 新增 `$CoordMapNoGameWrite = $IsRealGameTarget -and (-not [bool]$DeployAssets) -and (-not [bool]$Install)`、`$CoordMapAllowGameWrite = $IsRealGameTarget -and (-not $CoordMapNoGameWrite)`。
- coord2map 参数在 `--game $Game` 后按模式追加 `--no-game-write` 或 `--allow-game-write`；隔离 `-GameDir` 两者均不传，`coord2map` 因目标非默认真实路径仍按旧行为允许写。
- 报告新增 `coord2map_no_game_write`、`coord2map_allow_game_write` 字段供验收核对；PowerShell 语法解析通过。

| 调用场景 | coord2map 参数 | 生成阶段只读 | 构建器部署策略 |
|---|---|---|---|
| 默认真实游戏目录，默认 `-Compile` | `--no-game-write` | 是 | 跳过部署（`asset_deploy_skipped_real_game=true`） |
| 默认真实游戏目录，显式 `-DeployAssets` / `-Install` | `--allow-game-write` | 否（显式放行） | 允许部署/安装 |
| 隔离 `-GameDir`，默认 `-Compile` | 不传 | 否（路径非默认真实目录） | 自动部署（旧行为） |

## 3. 默认真实游戏路径实跑结果

预检（05:34:45–05:35:12）：在默认真实游戏路径下仅生成 `highrise(city)` 三关 VMF（不编译），3/3 与 canonical 逐字节一致；每关日志出现只读保护汇总 `跳过写入游戏目录 6 项（city_skybox×1 / city_model×4 / city_vmt×1）`；跑后真实游戏快照仍 84,441 文件零变化；随后清空预检产物目录，不与正式统计混用。

正式口径：`-Type <type> -Name <name> -Center 22.8170,108.3665 -OutDir _r648_work/out_<type>_real_r648 -Compile -Weather auto -TimeOfDay auto`；**不传 `-GameDir`、不传 `-DeployAssets`、不传 `-Package`**。顺序 `bridge → maze → metro → island → wheat → highrise(city)`，单编译进程串行。

| 类型 | 地图名前缀 | exit | 耗时 s | stdout B | stderr B | 三关完成标记 | 错误命中 | 只读启用/汇总 | 只读跳过项 | 编译/vbsp/部署 | 三关状态 |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| bridge | bridge_c1..c3 | 0 | 20.196 | 4,499 | 0 | 1 | 0 | 0/0（Python 生成器） | 0 | 3/3/0 | 3 OK |
| maze | maze_c1..c3 | 0 | 51.696 | 10,388 | 0 | 1 | 0 | 0/0（Python 生成器） | 0 | 3/3/0 | 3 OK |
| metro | metro_c1..c3 | 0 | 189.009 | 28,686 | 0 | 1 | 0 | 3/3 | 0 | 3/3/0 | 3 OK |
| island | island_c1..c3 | 0 | 112.898 | 29,067 | 0 | 1 | 0 | 3/3 | 0 | 3/3/0 | 3 OK |
| wheat | wheat_c1..c3 | 0 | 414.781 | 29,148 | 0 | 1 | 0 | 3/3 | 111 | 3/3/0 | 3 OK |
| highrise | city_c1..c3 | 0 | 360.768 | 37,040 | 0 | 1 | 0 | 3/3 | 18 | 3/3/0 | 3 OK |
| **合计** | **18 图** | **6/6=0** | **1,149.348** | — | **0** | **6/6** | **0** | **12/12** | **129** | **18/18/0** | **18 OK** |

- 错误关键字扫描（`FATAL`、`leaked`、`OUTSIDE THE MAP`、`Error:`、`Error`、`FAILED`、`missing material`、`缺材质`）六类合计 0；`stderr` 0 B；六类均输出 `三关战役完成（3/3）`。
- **只读保护实际拦截**：`wheat` 每关 `跳过写入游戏目录 37 项（farm_material×22 / farm_model×15）`，三关合计 111 项；`highrise(city)` 每关 `跳过写入游戏目录 6 项（city_skybox×1 / city_model×4 / city_vmt×1）`，三关合计 18 项；`island`、`metro` 每关只读保护已启用但当前真实游戏资产与仓库无差异（0 项）；总计 **129 项本会发生的生成阶段写游戏目录操作被拦下**。
- `bridge` / `maze` 走 Python 生成器（`make_bridge_alone.py` / `make_maze_alone.py`），不经过 `coord2map`，因此日志无只读保护行（预期）；两者全流程同样经真实游戏 84,441 文件快照确认 0/0/0。
- 日志中 `已同步 N 个材质到游戏 materials 目录`、`已同步地图本地材质（霓虹 VMT）到游戏 materials 目录` 命中 **0**；每类均出现一次 `目标为默认真实游戏目录且未加 -DeployAssets：跳过写入，真实游戏保持 0 改动`（6/6），`[资产部署] <map>.vmf` 部署事件 **0**。
- 六类报告（highrise 写 `r148_campaign_city.json`）均满足：`compile=true`、`coord2map_no_game_write=true` 6/6、`coord2map_allow_game_write=false` 6/6、`asset_deploy_skipped_real_game=true` 6/6、`asset_deploy_active=false` 6/6、`deploy_assets_requested=false` 6/6、`asset_deploy_results=0` 6/6；`levels` 18/18 `OK` 且 `bsp>0`、`vpk=0`。
- 18/18 输出目录不产生 `.assetdeploy.json`（只读模式无部署清单）；12/12 `coord2map` 地图仍有 `<map>.assets/` 目录，bridge/maze 6 图无 `.assets`（与 R647 一致）。
- **真实游戏与模板零改动**：跑前快照在预检前采集（`_r648_work/real_game_snapshot_before.txt`，84,441 行，SHA256 `FC8A7C1CBCEB44E42C869F5C905336B7BDB6B597A5E07A952F0A8B3EFF6C422C`）；跑后快照 84,441 行、SHA256 完全相同；逐路径新增/删除/变化 **0/0/0**（含字节数与 `LastWriteTimeUtc.Ticks`）；模板 `_r643_work/compilegame_clean` 146 文件 SHA256 `E3505227851FB3AF8C378AF2212981D787139E7B5C64BE1C4B1DCEE44ECDFF2C` 不变；收尾残留 `left4dead2/vbsp/vvis/vrad/hl2` 进程 0。

## 4. 逐图 VMF / BSP 验收台账

口径：VMF 与 canonical 正式终版逐字节比较；BSP 与对应原始编译基线比较（基线同 R647）。本轮输出为 `-Compile` 原始编译 BSP，不替代后续烘焙/字典修复后的正式发包 BSP。18/18 VMF 逐字节一致，总字节 **101,382,535 B**；18/18 BSP 尺寸一致，总字节 **388,107,176 B**。

| 地图 | VMF B | VMF 一致 | BSP 输出 / 基线 B | 尺寸一致 | lump 一致 | 差异 lump（长度均相等） | 只读保护 |
|---|---:|---|---:|---|---:|---|---|
| island_c1 | 9,424,164 | 是 | 22,602,200 / 22,602,200 | 是 | 60/64 | DETAIL_SPRITE_KINDS, AMB_INDEXES, PHYSICS, GAME_LUMP | 启用，0 项 |
| island_c2 | 9,669,314 | 是 | 23,228,876 / 23,228,876 | 是 | 58/64 | LIGHTING, DETAIL_SPRITE_KINDS, AMB_INDEXES, PHYSICS, GAME_LUMP, LIGHTING_HDR | 启用，0 项 |
| island_c3 | 9,373,050 | 是 | 21,616,564 / 21,616,564 | 是 | 59/64 | LIGHTING, DETAIL_SPRITE_KINDS, AMB_INDEXES, PHYSICS, GAME_LUMP | 启用，0 项 |
| wheat_c1 | 3,997,879 | 是 | 22,429,572 / 22,429,572 | 是 | 62/64 | PHYSICS, GAME_LUMP | 启用，37 项 |
| wheat_c2 | 4,419,710 | 是 | 40,587,588 / 40,587,588 | 是 | 62/64 | PHYSICS, GAME_LUMP | 启用，37 项 |
| wheat_c3 | 4,274,533 | 是 | 22,879,392 / 22,879,392 | 是 | 62/64 | PHYSICS, GAME_LUMP | 启用，37 项 |
| maze_c1 | 2,119,014 | 是 | 15,619,076 / 15,619,076 | 是 | 62/64 | PHYSICS, GAME_LUMP | 不适用（Python 生成） |
| maze_c2 | 2,874,534 | 是 | 16,096,676 / 16,096,676 | 是 | 62/64 | PHYSICS, GAME_LUMP | 不适用（Python 生成） |
| maze_c3 | 4,884,805 | 是 | 25,868,744 / 25,868,744 | 是 | 62/64 | PHYSICS, GAME_LUMP | 不适用（Python 生成） |
| bridge_c1 | 549,575 | 是 | 3,079,048 / 3,079,048 | 是 | 62/64 | PHYSICS, GAME_LUMP | 不适用（Python 生成） |
| bridge_c2 | 693,226 | 是 | 4,377,932 / 4,377,932 | 是 | 62/64 | PHYSICS, GAME_LUMP | 不适用（Python 生成） |
| bridge_c3 | 471,952 | 是 | 2,564,376 / 2,564,376 | 是 | 62/64 | PHYSICS, GAME_LUMP | 不适用（Python 生成） |
| metro_c1 | 4,917,493 | 是 | 14,630,944 / 14,630,944 | 是 | 61/64 | PHYSICS, GAME_LUMP, PAKFILE | 启用，0 项 |
| metro_c2 | 4,863,542 | 是 | 14,780,980 / 14,780,980 | 是 | 61/64 | PHYSICS, GAME_LUMP, PAKFILE | 启用，0 项 |
| metro_c3 | 4,942,699 | 是 | 14,847,068 / 14,847,068 | 是 | 61/64 | PHYSICS, GAME_LUMP, PAKFILE | 启用，0 项 |
| city_c1 | 11,118,622 | 是 | 46,020,788 / 46,020,788 | 是 | 62/64 | PHYSICS, GAME_LUMP | 启用，6 项 |
| city_c2 | 10,460,543 | 是 | 42,393,336 / 42,393,336 | 是 | 62/64 | PHYSICS, GAME_LUMP | 启用，6 项 |
| city_c3 | 12,327,880 | 是 | 34,484,016 / 34,484,016 | 是 | 62/64 | PHYSICS, GAME_LUMP | 启用，6 项 |

- **关键结构 lump 18/18 完全一致**：`TEXINFO`、`TEXDATA`、`FACES`、`MODELS`；`ENTITIES` 亦 18/18 一致；`PAKFILE` 为 15/18 一致（仅 metro 三关差异，长度相等）。
- BSP 逐字节一致 0/18，符合既定口径；64 个 lump 中 **58–62/64** 一致，所有差异 lump 长度相等，差异集中在编译器易变数据：`PHYSICS`、`GAME_LUMP` 18/18 均有差异；island 另含 `DETAIL_SPRITE_KINDS`/`AMB_INDEXES`（c1–c3）与 `LIGHTING`（c2、c3，及 c2 的 `LIGHTING_HDR`）；metro 另含 `PAKFILE`（c1–c3）。
- 18 图均通过离线夹具命中：wheat 3 次 OSM 夹具，highrise(city) 3 次 DEM 夹具（每次 2 张，共 6 张瓦片）；离线 `fetch` 守卫零命中。

## 5. 隔离干净 GameDir 自动部署回归

目的：确认 R648 的只读门不会误伤隔离路径旧行为。以 `git archive HEAD` 解出的 688 文件干净影子仓库叠加本轮两个源文件（`coord2map.mjs` SHA256 `B7134CB1B922CC09B2C8D5C35BA5561E9F78BE88EC386075D75EBBFE48664ACE`、`build_type_campaign.ps1` SHA256 `D970B9F003B50BA6555907F032686FCF9063F0FE3BF32F01809F7FAD1A0E0F2C`），并从 146 文件干净模板硬链接克隆六类独立 GameDir；同参数（只多传隔离 `-GameDir`，仍不传 `-DeployAssets`/`-Package`）串行跑六类 18 图 `-Compile`。

| 类型 | exit | 耗时 s | stdout B | stderr B | 错误命中 | 隔离目录跑前→跑后 | 新增 loose | 部署计划/复制/已存在 | 报告 active / no_game_write |
|---|---:|---:|---:|---:|---:|---|---:|---|---|
| bridge | 0 | 21.584 | 5,073 | 0 | 0 | 146→160 | 14 | 42 / 14 / 28 | true / false |
| maze | 0 | 53.219 | 10,962 | 0 | 0 | 146→158 | 12 | 36 / 12 / 24 | true / false |
| metro | 0 | 186.093 | 29,648 | 0 | 0 | 146→220 | 74 | 222 / 72 / 150 | true / false |
| island | 0 | 115.395 | 29,675 | 0 | 0 | 146→202 | 56 | 168 / 52 / 116 | true / false |
| wheat | 0 | 414.725 | 29,395 | 0 | 0 | 146→211 | 65 | 184 / 24 / 160 | true / false |
| highrise | 0 | 358.924 | 37,523 | 0 | 0 | 146→283 | 137 | 411 / 108 / 303 | true / false |
| **合计** | **6/6=0** | **1,149.940** | — | **0** | **0** | **各 146 基线不变** | **358** | **1063 / 282 / 781** | **6/6 符合** |

- 18/18 VMF 与 canonical 逐字节一致；18/18 BSP 尺寸与基线相同；关键结构 lump `TEXINFO`/`TEXDATA`/`FACES`/`MODELS` 18/18 一致；错误命中 0、stderr 0 B；`order_all_ok` 6/6（编译指令 → 资产部署 → `vbsp OK`）。
- 18/18 `*.assetdeploy.json` 均 `ok=true`；部署累计 `planned=1063`、`copied=282`、`unchanged=781`、`bytes=1,742,717,246 B`，与 R647 干净克隆回归逐项相等；`missing_custom_total=0`，源/目标缺失 0、源/目标哈希错配 0、跨关覆盖 4 条全部有后续清单哈希解释。
- 六类报告：`asset_deploy_active=true` 6/6、`asset_deploy_skipped_real_game=false` 6/6、`coord2map_no_game_write=false` 6/6、`coord2map_allow_game_write=false` 6/6、`deploy_assets_requested=false` 6/6、`asset_deploy_results` 各 3 条；`levels` OK 18/18。
- 六类隔离 GameDir 跑后仅新增白名单 `left4dead2\{materials,models,scripts}\` loose，既有 146 文件删除 0、修改 0；模板仍 146 文件且 SHA256 不变；真实游戏再次快照 84,441 文件 SHA256 仍 `FC8A7C1C…`，逐路径 0/0/0；影子仓库跑后仍无 `tool/.cache` 目录、无 `tool/generated`、canonical `tool/asset-index.json` SHA256 仍 `38CD24122D6CE3FA27D06B699CED04F37CF9C418214D19F87A9810E3CD11FDDA`、6 个夹具字节不变；残留进程 0。

## 6. 与 R644–R647 的关系、边界与后续

- R648 闭合 R644 报告第 9 节的遗留绕过点：默认真实游戏目录的 `-Compile` 现在从生成到编译全链 0 写入真实游戏；若用户确实要更新真实游戏里的自制 loose，必须显式加 `-DeployAssets` 或 `-Install`（直接 CLI 对应 `--allow-game-write` 或 `--install-addon`）。本轮未对真实游戏实测显式放行分支（避免污染真实游戏，占用资源/改动真实目录不可接受），其等价写入能力由隔离 GameDir 自动部署回归 18/18 通过验证。
- 口径边界：`bridge`/`maze` 两类使用独立 Python 生成器，不经过 `coord2map.mjs`，所以没有只读保护日志；但它们在本轮 18 图实跑前后均被真实游戏 84,441 文件快照覆盖，确认没有生成阶段写入。
- 本轮 `wheat` 在真实游戏上拦截了 111 项 farm 材质/模型写入，`highrise` 拦截了 18 项天空盒/城市模型/VMT 写入：这说明默认 `-Compile` 的 BSP 是在真实游戏既有 loose 版本上编译的；VMF、BSP 尺寸与四项关键结构 lump 仍与 canonical 基线一致，但**未把新版自制资产同步进真实游戏**是预期保护结果。需要真实游戏侧呈现 R618/R619 新版农场/城市资产时，应使用显式 `-DeployAssets` 或 `-Install`。
- 本轮只验证原始 `-Compile` BSP；未重打包 VPK、未重生成 NAV、未启动游戏实机；正式发包产物与既有 NAV/实拍证据保持不变。
- **挂账**：R644 `3b02c0d`、R645 `13b4ae8`、R646 `6277e90`、R647 `3326b70` 及本轮 R648 提交均仅在本地，当前 06:xx 不在 12:00–24:00 授权推送窗口，未绕过权限强推；`origin/main` 仍为 R643 `f7c0cee`。待授权窗口一次直连 push 并 `git ls-remote` 校验到最新 HEAD 后，再把这五轮置 DONE。

## 7. 证据索引与复现脚本

- 真实默认路径：`_r648_work/preflight_r648.ps1`、`snapshot_r648.ps1`、`run_type_r648_real.ps1`、`run_all_r648_real.ps1`、`verify_r648.mjs`、`make_r648_stats.mjs`。
- 真实默认路径证据：`_r648_work/r648_verify.json`、`_r648_work/snapshot_{before,after}_meta_r648.json`、`_r648_work/real_game_snapshot_{before,after}.txt`、`_r648_work/template_snapshot_{before,after}.txt`、`_r648_work/logs/<type>_real_r648.{out.log,err.log,meta.json}`、`_r648_work/reports_real/`（六类报告副本）。
- 隔离回归：`_r648_iso/prepare_r648_iso.ps1`、`run_type_iso_r648.ps1`、`run_all_iso_r648.ps1`、`snapshot_after_iso.ps1`、`verify_iso_r648.mjs`、`prepare_r648_iso.json`、`r648_iso_verify.json`、`snapshot_after_meta_iso_r648.json`、`logs/`、`iso_game_<type>_{before,after}.txt`、`template_{before,after}.txt`。
- 机器可读统计：`reports/r648_default_real_gamedir_readonly_compile_stats.json`（由 `make_r648_stats.mjs` 自动从两份 verify JSON 与准备摘要汇总，非手抄）。
- 校验口径：真实验证 `counts.all_primary_acceptance_met=true`；隔离验证 `counts.all_primary_acceptance_met=true`；统计 JSON `all_primary_acceptance_met=true`。

## 8. 验收判定与信心

- 全部主验收项通过：真实默认路径 18/18 VMF 逐字节、18/18 BSP 尺寸与 4 个关键结构 lump、18/18 编译成功、0 部署事件、12/12 只读保护日志（4 类 `coord2map`）、129 项拦截、0 同步到游戏行、真实游戏/模板 0/0/0、残留进程 0；隔离回归 18/18 VMF/BSP、18/18 部署清单 ok、部署总量与 R647 完全一致、隔离目录仅新增白名单 loose 358 项、真实游戏再次 0/0/0。
- 信心指数：**9/10**。扣 1 分：未在真实游戏执行显式 `-DeployAssets`/`--allow-game-write` 放行分支，也未重打 VPK/NAV 或启动游戏实机；但本轮保护的只读全链与隔离自动部署回归均已完整实跑，正式产物未改，既有实机证据仍有效。