# R647 · OSM/DEM 仓内离线夹具入仓，断网干净克隆 18 图 `-Compile` 端到端复现

- 轮次：R647（P1，质量优先）
- 结论：**通过**。3 份 OSM 与 2 张 DEM 离线夹具正式纳入仓库 `tool/fixtures/offline-cache/`，两份加载器改为优先只读命中仓库夹具；在不含 `tool/.cache`、不含 `tool/generated` 的 686 文件干净影子仓库里，用 Node `fetch` 硬禁用守卫证明**零联网**，六类 18 图 `-Compile` 实跑 **6/6 exit 0、18/18 VMF 与 canonical 逐字节一致、18/18 BSP 尺寸等于原始编译基线、18/18 部署清单 ok、夹具命中 3 次 OSM + 3 次 DEM（6 张瓦片）**。
- 代码基线：仓库 HEAD `6277e90092e2064034dcc31678c1515c91639777`（R646）；本轮修改 3 个源码文件（+47/−10 行，全部带中文注释）并新增 6 个夹具/说明文件，不改生成几何、实体或构建器逻辑。
- 执行时间：2026-12-27 04:19:37–04:38:44（UTC+8），串行合计 **1,147.634 s（19 分 7.634 秒）**。
- 执行环境：本机 Windows，PowerShell 5.1 子进程 + PowerShell 7 包装层，Node v22.23.2；单编译进程串行，不启动游戏、不打包 VPK。
- 证据入口：`_r647_work/r647_verify.json`、`reports/r647_repo_offline_fixtures_clean_clone_e2e_stats.json`。

## 1. 为什么做 R647

R646 虽已证明干净克隆全 18 图 `-Compile` 通过，但当时的 3 份 `osm-*.json` 与 2 张 `dem/*.png` 是从旧工作目录**手工复制到影子仓库 `tool/.cache`** 的临时夹具；仓库本身仍不能在无网络、无机器缓存的干净克隆中复现完整 18 图：`wheat` 三关会联网查 Overpass，`highrise(city)` 三关会下载 DEM 瓦片。R647 把这块可复现性缺口补上：

- 夹具随源码版本化进入仓库，干净克隆无需手工拷 `.cache`；
- 加载器优先读取仓库 canonical 夹具，不依赖外网数据漂移，也不在工作区补写 `.cache`；
- 用进程级 `fetch` 禁用守卫做硬证明：任何漏网网络请求都立即抛错，不允许静默回退。

## 2. 改动内容与夹具

### 2.1 仓库内置离线夹具（新增 6 文件）

目录 `tool/fixtures/offline-cache/`，来源/署名与校验见该目录 `README.md`：

| 文件 | 字节数 | SHA256 | 用途 |
|---|---:|---|---|
| `osm-272f64132a03580d.json` | 36,261 | `F7E91C64C3F124270B3FAD7442971AEE813EAC34759E91F28B144175B52EE2ED` | wheat_c1 OSM |
| `osm-4f858e010b3588cc.json` | 37,619 | `EDECC5A946D262E46FC2D8F80C7084C25CB58631BF2420987DA9F4112F4D1978` | wheat_c2 OSM |
| `osm-bfc4909e9d3e982b.json` | 26,468 | `213DB3EA374591C86221CF65D849D132312FA801C57954F3ABD2B917CA70D9F2` | wheat_c3 OSM |
| `dem/15_26247_14249.png` | 68,929 | `A650B467A60412C2BC2DA88E3BCA8F78CA651021A74AF619B27FB11C3CA829C3` | city/highrise DEM |
| `dem/15_26247_14250.png` | 71,256 | `94F518971DF32B397DB73944BA7958E3C8AEE1BFC1A3E14D2EE336C3E62FB412` | city/highrise DEM |
| `README.md` | 2,445 | — | 来源、ODbL/署名、读取顺序与清单 |

OSM 响应含 `osm3s.copyright`（© OpenStreetMap contributors，ODbL），数据时间 2026-12-26T15:13:36Z / 15:15:36Z，不含编辑者用户名；DEM 为 AWS Terrain Tiles z15 公开高程瓦片；默认中心为公开示例坐标，无本机用户名/密钥信息。

### 2.2 加载顺序与保护

- `tool/lib/osm.mjs`（+19/−5）：按查询文件名先查仓库 `tool/fixtures/offline-cache/osm-<key>.json`，命中即返回 `fixture=true`，不读缓存、不发网络；未命中才退回 `tool/.cache` 或 Overpass 镜像。夹具 JSON 损坏直接抛中文错误，不静默联网。
- `tool/lib/dem.mjs`（+25/−4）：`ensureTile()` 先查仓库夹具 `dem/<z>_<x>_<y>.png`，命中只读解码并增加 `fixtureHits`，**不创建 `.cache` 目录**；未命中才退回 `tool/.cache/dem` 或 AWS Terrarium。夹具 PNG 签名/体积异常直接硬报错。
- `tool/coord2map.mjs`（+3/−1）：OSM 日志标注 `（仓库离线夹具）`，DEM 日志输出 `DEM 瓦片命中仓库离线夹具 N 张`，供日志层直接验收。
- 三个文件 `node --check` 全过；夹具路径由 `import.meta.url` 相对模块解析，不依赖调用者当前目录。

### 2.3 断网守卫与预检

- `_r647_work/offline_fetch_guard.mjs` 通过 `NODE_OPTIONS=--import=...` 注入生成子进程，把 `globalThis.fetch` 替换为“记录并抛错”；全六类日志无 `禁止网络请求` 命中。
- 正式全跑前，先在 `_r647_work/shadow_preflight`（随后归档，不参与正式统计）做小麦与城市 VMF-only 预检：`wheat_c1..c3`、`city_c1..c3` 共 6/6 VMF 与 canonical 逐字节一致；wheat 日志 3 次 OSM 夹具命中，highrise 日志 3 次 DEM 夹具命中（每次 2 张）。预检后重建 686 文件干净 `shadow_repo` 才开始正式编译，避免预检产物污染正式运行环境。

## 3. 运行与日志结果

调用口径与 R646 一致：`-Type <type> -Name <name> -Center 22.8170,108.3665 -OutDir _r647_work/out_<type>_compile_r647 -GameDir _r647_work/game_<type> -Compile -Weather auto -TimeOfDay auto`；不传 `-DeployAssets`、不传 `-Package`。顺序 `bridge → maze → metro → island → wheat → highrise(city)`，单编译进程串行。

| 类型 | 地图名前缀 | exit | 耗时 s | stdout B | stderr B | 三关完成标记 | 错误命中 | lenient 告警 | 夹具命中 | 部署/编译/vbsp | 三关状态 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| bridge | bridge_c1..c3 | 0 | 21.422 | 5,115 | 0 | 1 | 0 | 0 | 0 | 3/3/3 | 3 OK |
| maze | maze_c1..c3 | 0 | 53.166 | 10,974 | 0 | 1 | 0 | 0 | 0 | 3/3/3 | 3 OK |
| metro | metro_c1..c3 | 0 | 187.217 | 29,765 | 0 | 1 | 0 | 3 | 0 | 3/3/3 | 3 OK |
| island | island_c1..c3 | 0 | 113.713 | 29,777 | 0 | 1 | 0 | 0 | 0 | 3/3/3 | 3 OK |
| wheat | wheat_c1..c3 | 0 | 414.090 | 29,527 | 0 | 1 | 0 | 0 | OSM 3 次 | 3/3/3 | 3 OK |
| highrise | city_c1..c3 | 0 | 358.026 | 37,670 | 0 | 1 | 0 | 0 | DEM 3 次 / 6 张 | 3/3/3 | 3 OK |
| **合计** | **18 图** | **6/6=0** | **1,147.634** | — | **0** | **6/6** | **0** | **3** | **12 次命中** | **18/18/18** | **18 OK** |

- 错误关键字扫描（`FATAL`、`leaked`、`OUTSIDE THE MAP`、`Error:`、`Error`、`FAILED`、`missing material`、`缺材质`）六类合计 0；`stderr` 0 B。
- metro 的 3 条 lenient 告警仍为既有 R458 电梯门面自检失败后放行，三关全部 OK。
- 每类三关均满足 **编译指令 → 资产部署 → `vbsp OK`**，18/18 部署行 `缺失=0`，`order_all_ok` 6/6=true。
- 六类 `reports/r148_campaign_<campaign>.json` 均写入影子仓库：`asset_deploy_active=true` 且 `asset_deploy_skipped_real_game=false` 6/6，`levels` OK 18/18（highrise 对应 `r148_campaign_city.json`）。

## 4. 资产部署与隔离环境

- 18/18 `*.assetdeploy.json` 的 `ok=true`；累计 `files_planned=1063`、`files_copied=282`、`files_unchanged=781`、`files_verified=1063`、`bytes_total=1,742,717,246`；`missing_custom_total=0`，源/目标缺失 0、源/目标哈希错配 0、未解释错配 0。
- 4 条跨关覆盖全部由后续关清单哈希确认：metro_c1/c2 各 1、city_c1/c2 各 1。
- 六类隔离目录跑后仅新增白名单自制 loose 资产，既有 146 文件删除 0、修改 0：

| 类型 | 跑前 | 跑后 | 新增 loose | 删除 | 变化 | 非白名单新增 |
|---|---:|---:|---:|---:|---:|---:|
| bridge | 146 | 160 | 14 | 0 | 0 | 0 |
| maze | 146 | 158 | 12 | 0 | 0 | 0 |
| metro | 146 | 220 | 74 | 0 | 0 | 0 |
| island | 146 | 202 | 56 | 0 | 0 | 0 |
| wheat | 146 | 211 | 65 | 0 | 0 | 0 |
| highrise | 146 | 283 | 137 | 0 | 0 | 0 |

- 模板 `_r643_work/compilegame_clean` 仍 146 文件，新增/删除/变化 0/0/0；真实游戏目录仍 84,441 文件，跑前/跑后快照 SHA256 同为 `FC8A7C1CBCEB44E42C869F5C905336B7BDB6B597A5E07A952F0A8B3EFF6C422C`，逐路径 0/0/0。
- 影子仓库 **准备时 686 文件**（`git archive HEAD` 的 680 个跟踪文件 + 6 个新夹具文件），跑后 728 文件（新增 42 个生成报告/俯视图片），仍 **无 `tool/.cache` 目录**、无 `tool/generated`、无缓存 `asset-index.json`；canonical `tool/asset-index.json` 仍在且 SHA256 不变；仓库夹具 6 文件跑后字节全部不变。收尾残留 `left4dead2/vbsp/vvis/vrad/hl2` 进程数 0。

## 5. 逐图 VMF / BSP 验收台账

口径：VMF 与 canonical 正式终版逐字节比较；BSP 与对应原始编译基线比较（基线同 R646）。本轮输出为 `-Compile` 原始编译 BSP，不替代后续烘焙/字典修复后的正式发包 BSP。18/18 VMF 逐字节一致，总字节 **101,382,535 B**；18/18 BSP 尺寸一致，总字节 **388,107,176 B**。

| 地图 | VMF B | VMF 一致 | BSP 输出 / 基线 B | 尺寸一致 | lump 一致 | 差异 lump（长度均相等） | 清单 planned / missing |
|---|---:|---|---:|---|---:|---|---:|
| island_c1 | 9,424,164 | 是 | 22,602,200 / 22,602,200 | 是 | 58/64 | LIGHTING, DETAIL_SPRITE_KINDS, AMB_INDEXES, PHYSICS, GAME_LUMP, LIGHTING_HDR | 56 / 0 |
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

- **关键结构 lump 18/18 完全一致**：`TEXINFO`、`TEXDATA`、`FACES`、`MODELS`；`ENTITIES` 亦 18/18 一致。
- BSP 逐字节一致 0/18，符合既定口径；64 个 lump 中 **58–62/64** 一致，所有差异 lump 的长度相等，差异集中在编译器易变数据：`PHYSICS`、`GAME_LUMP` 18/18 均有差异；island 另含 `DETAIL_SPRITE_KINDS`/`AMB_INDEXES`（c1–c3）与 `LIGHTING`（c1、c3）；metro 另含 `PAKFILE`（c1–c3）。`LIGHTING_HDR` 为 17/18 一致。
- **光照易变 lump 披露**：island_c1 的 `LIGHTING`、`LIGHTING_HDR` 各有 6,146,148 B，与 R624 基线分别有 253 B 不同（长度完全相等；R646 同项曾全同）；island_c3 的 `LIGHTING` 有 82 B 不同（长度相等）。两项均为 VRAD 光照/采样易变数据，未改变 BSP 尺寸、关键结构 lump 或 VMF 字节，不影响本轮“可复现构建”的通过判定。
- **R645 修复继续生效**：wheat_c1/c2 VMF 与 canonical 逐字节一致（SHA256 前缀 `593E1BAF`/`AC517161`），BSP 尺寸与 R627/R628 原始基线 22,429,572 / 40,587,588 B 完全相等。

## 6. 与 R646 的关系、边界与后续

- R647 闭合 R646 遗留的“手工补夹具”缺口：现在只需 `git clone` 仓库即可拥有 OSM/DEM canonical 夹具，干净克隆断网情况下可一次跑通六类 18 图 `-Compile` 生成/编译/资产部署全链。
- 本轮仍只验证**原始编译 BSP**；正式发包 VPK/NAV/实拍产物未改写、未重打包、未启动游戏，既有正式产物与实机证据保持有效。
- 后续如调整 `tool/fixtures/offline-cache/` 内容、`lib/osm.mjs`/`lib/dem.mjs` 读取策略或生成几何/实体，应重新执行本 R647 断网干净克隆验收；其它中心坐标仍按原逻辑走缓存/网络，不受默认夹具影响。
- **挂账**：R644 `3b02c0d`、R645 `13b4ae8`、R646 `6277e90` 及本轮 R647 提交均仅在本地，未推送；当前夜间不在授权窗口，未绕过权限强推。待 12:00–24:00 窗口一次补推 `origin/main` 并用 `git ls-remote` 核验远端 SHA 后，再把四项置 DONE。

## 7. 证据索引与复现脚本

- 驱动/守卫：`_r647_work/prepare_r647.ps1`、`offline_fetch_guard.mjs`、`run_type_r647.ps1`、`run_all_r647.ps1`、`snapshot_after_r647.ps1`、`verify_r647.mjs`、`make_r647_stats.mjs`。
- 机器可读结果：`_r647_work/prepare_r647.json`、`_r647_work/r647_verify.json`、`_r647_work/snapshot_after_meta_r647.json`、`reports/r647_repo_offline_fixtures_clean_clone_e2e_stats.json`。
- 预检归档：`_r647_work/shadow_preflight`、`out_pre_wheat_r647/`、`out_pre_wheat_r647b/`、`out_pre_city_r647/`。
- 正式日志：`_r647_work/logs/{bridge,maze,metro,island,wheat,highrise}_compile_r647.{out.log,err.log,meta.json}` 与 `*.exit.txt`。
- 快照：`_r647_work/game_<type>_{before,after}.txt`、`template_{before,after}.txt`、`real_game_snapshot_{before,after}.txt`。
- 正式输出：`_r647_work/out_<type>_compile_r647/`（18 张 `.vmf`、`.bsp`、`.assetdeploy.json` 与 `.assets/` 等）。
- 统计口径：`_r647_work/r647_verify.json` 的 `counts.all_primary_acceptance_met=true`；统计 JSON 由 `make_r647_stats.mjs` 从证据自动汇总，非手抄。

## 8. 验收判定与信心

- 全部主验收项通过：VMF 18/18 逐字节、BSP 18/18 尺寸与 4 个关键结构 lump、部署 18/18、顺序 6/6、exit 6/6、错误 0、夹具命中 OSM 3 / DEM 3 次 6 张、真正零网络、无 `.cache` 目录、真实游戏/模板 0/0/0、残留进程 0。
- 信心指数：**9/10**。扣 1 分：未在真实游戏加载本轮原始编译 BSP，也未重打 VPK/NAV；但正式产物未变，既有实机证据仍覆盖正式发包链路，不影响“断网干净克隆可复现构建”的结论。