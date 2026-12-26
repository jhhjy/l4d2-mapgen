# R645 全 18 图干净冷生成 VMF 一致性收口报告

- 日期：2026-12-27
- 轮次：R645（P1；接续 R644 本地完成、待授权窗口补推）
- 范围：六类地图（island / wheat / maze / metro / bridge / highrise→city）各三关，共 18 份 VMF 的干净克隆冷生成一致性；不改正式地图、BSP、NAV、VPK。
- 结论：**18/18 VMF 与现有 canonical 正式终版逐字节一致**；wheat_c1/c2 漂移根因是干净影子仓库缺少未跟踪的 `tool/.cache/asset-index.json`，并非 R624–R628 生成器代码漂移；maze_c3 / bridge_c3 的 +6 B 差来自 `normalizeVmfIds` 把终局注入的 6 行 LF 统一改写成 CRLF。

## 1. 结论摘要

| 指标 | 结果 | 证据 |
|---|---|---|
| 干净影子仓库冷生成六类 18 图 | **18/18 exit 0**，stderr 随日志合并、无异常关键字 | `_r645_work/r645_verify.json` `.runs`；`_r645_work/logs/run_all_summary_r645.json` |
| VMF 与 canonical 终版逐字节一致 | **18/18 一致**，总字节 101,382,535 = 101,382,535 B | `_r645_work/r645_verify.json` `.maps`（完整 SHA256 见 `.maps[*].generated_sha256`） |
| 其中修复项 | wheat_c1/c2 由 R644 的 -281/-562 B 且哈希 `684D7C92…`/`C9BFE6F7…` 变为与正式 `593E1BAFB0696A31…`/`AC51716105374245…` 逐字节一致；maze_c3/bridge_c3 的 +6 B 换行差消失（`F702154B6B884A10…`/`1316FAFD21DA6762…`） | 前者对照 `reports/r644_all_types_clean_gamedir_compile.md` 第 91–92 行；后者见本报告第 6 节 |
| 生成器/仓库改动 | 3 个代码文件（+36/−13 行）+ 入库 `tool/asset-index.json`（27,772 B，392 个模型） | `git diff --numstat`；`_r645_work/r645_verify.json` `.source_sync` |
| 真实游戏快照 | **新增 0 / 删除 0 / 变化 0**（84,441 文件前后一致） | `_r645_work/real_game_snapshot_{before,after}.txt`；`.snapshots.real_game` |
| 进程残留 | `vbsp / vvis / vrad / left4dead2` 均为 0 | 本轮收尾 `Get-Process` 检查；本报告第 7 节 |
| 是否需要重编/重打/实机 | **不需要**：canonical 正式产物未更新，只修正生成链使其可复现既有终版；既有 BSP/NAV/门禁/实拍/VPK 证据继续有效 | 本报告第 8 节 |

## 2. 用户要求 / 主代理裁定 / 子代理建议

- **用户要求 / 既定约束**：按 QUEUE R645 验收——定位 wheat_c1/c2 漂移根因并形成 18 图 diff 台账；干净影子仓库（无 `tool/generated`）冷生成六类 18 图 exit 0，与 canonical 终版 VMF 18/18 逐字节一致（含 maze/bridge c3 换行统一）；仅当更新正式产物时才重编译/重打/实机；真实游戏 0/0/0、无进程残留；报告/统计/隐私复扫/精确提交与推送；质量优先、所有代码带中文注释、仅本机 Windows 执行。
- **主代理裁定**：
  1. **canonical 基线维持现有正式终版**（R624/R627/R628/R633/R635 落地文件），不把生成结果反向覆盖正式产物；本轮修复生成器/输入，使干净克隆逐字节复现正式版。这样无需触碰已由 R618/R624/R627/R633/R635 验收过的 BSP/NAV/门禁/实拍/VPK 链。
  2. 将 `asset-index.json` 作为**仓库内 canonical 输入**入库，加载优先级为仓库 `tool/asset-index.json` → 旧 `.cache` 兜底；canonical 文件损坏时硬报错，不静默退回缓存造成不可见漂移。
  3. 换行统一方向取**按行保留原换行**（正式 maze_c3/bridge_c3 为 CRLF 主体 + 注入块 6 行 LF）；不采用“全部改 CRLF 后更新正式基线并重编”的更大改动面方案。
  4. 因未更新正式产物，验收项③（重编译核对 TEXINFO/TEXDATA/FACES/MODELS 等、重打 VPK、实机 smoke）**不触发**；但既有 18 图 BSP/NAV/门禁证据未被修改。
- **子代理建议**：本轮未派子代理，全部在主代理直接完成。

## 3. 根因定位（含对 R644 口径的修正）

### 3.1 wheat_c1 / wheat_c2：缺失未入库资产索引，不是生成器漂移

- R644 报告将 wheat_c1/c2 归因为“R624–R628 历史生成器漂移”；R645 复核发现该定位不准确。
- **实体序定位**：`_r645_work/first_divergence.py` 对 wheat_c1 逐实体比较，第一处分歧在实体序号 78：正式版在 `pickup_truck_78` 后多出 `prop_static models/props_foliage/flower_barrel.mdl` 与 `prop_static models/props_urban/oil_drum001.mdl`，随后才出现 `func_detail` 与全部 `infodecal`；生成版的 `infodecal` 位置和武器/物资旋转自此后整体位移，说明是随机流消费次数差异而非几何/材质差异。
- **笔刷排除**：`_r645_work/brush_hash_cmp.py` 用 srctools 对世界笔刷逐面（材质/planes/uaxis/vaxis）做规范哈希，wheat_c1 **1031/1031**、wheat_c2 **1314/1314** 笔刷逐面集合完全相同（only_formal=0、only_gen=0），排除刷子几何/材质/UV 差异。
- **随机流定位**：R628 之后无新增 `rng()` 直接消费点；但 `tool/coord2map.mjs` 的 `pickFrom(cat, fallback)` 读取未跟踪缓存 `tool/.cache/asset-index.json` 的 `ASSET.index[cat]`。干净影子仓库没有该缓存时，`pickFrom("plant")` 等返回 `null`，调用点跳过 `placeProp` 且不执行其后的 `rng()*360`，导致两件道具缺失并使 `content` 随机流整体错位（表现为 decals/weapons 大面积重排）。
- **实证**：真实仓库 `tool/.cache/asset-index.json` 存在（27,772 B，mtime 2026-10-20，0 隐私命中）；把它复制到 `_r644_work/shadow_repo/tool/.cache/` 后重生成 wheat 三关，`wheat_c1`（3,997,879 B，SHA 前缀 `593E1BAFB0696A31`）与 `wheat_c2`（4,419,710 B，`AC51716105374245`）与正式终版逐字节一致（日志 `_r645_work/gen_wheat_assetidx.log`，输出 `_r645_work/out_wheat_assetidx/`）。本次 R645 干净影子仓库**故意不放** `.cache/asset-index.json`、只放仓库内 canonical `tool/asset-index.json`，再次得到 18/18 逐字节一致（含 wheat c1/c2）。
- **结论修正**：wheat_c1/c2 不是生成器历史代码漂移；是干净克隆缺少未跟踪资产索引这一确定性输入。索引入库后，同一生成器可稳定复现 R628 正式终版，正式 wheat 产物无需替换或重编。

### 3.2 maze_c3 / bridge_c3：+6 B 是混合换行被统一重写

- R644 曾记录 maze_c3（4,884,811 vs 正式 4,884,805 B）与 bridge_c3（471,958 vs 471,952 B）仅差 +6 B，去行尾后逐行一致。
- 本轮定位：`tool/lib/vmf.mjs` 的 `normalizeVmfIds()` 旧实现先判断全文是否含 `\r\n`，然后把所有行统一 `join('\r\n')`；而 `tool/build_type_campaign.ps1` 的 `Convert-FinaleExitToGameEnd` 在 c3 注入的 `entity { game_end }` 6 行使用 `\n`。因此原本 CRLF 主体 + 6 行 LF 的混排被整篇改成 CRLF，恰好多 6 B。
- 修复：`normalizeVmfIds()` 改用带捕获组的 `split(/(\r\n|\n)/)`，**逐行保留原换行符**，只替换 `"id"` 行；全 LF 文件仍全 LF，全 CRLF 文件仍全 CRLF，c3 混排保持 CRLF 主体 + 6 行 LF，与正式终版逐字节一致。

## 4. 本轮改动（全部中文注释）

| 文件 | 改动 | 哈希/规模 |
|---|---|---|
| `tool/asset-index.json`（新增） | 从真实仓库既有 `.cache/asset-index.json` 原样入库为 canonical 输入；仅含官方模型相对路径与分类计数，无本机用户路径/密钥 | 27,772 B，SHA256 `38CD24122D6CE3FA27D06B699CED04F37CF9C418214D19F87A9810E3CD11FDDA`；13 类共 **392** 个模型（bench 21、trash 66、hydrant 2、light 3、planter 13、sign 49、fence 78、shelter 19、car 15、crate 25、tree 64、plant 31、rock 6） |
| `tool/coord2map.mjs` | 资产索引加载改为：仓库 `tool/asset-index.json`（canonical，基于脚本目录定位）→ 旧 `.cache/asset-index.json` 兜底；canonical 损坏直接 throw；中文注释说明其影响 `pickFrom` 与 RNG 消费 | +23/−5 行；`node --check` exit 0；SHA256 `09FF5261098BE615…` |
| `tool/build-asset-index.mjs` | 重新扫描默认输出改为 `tool/asset-index.json`（基于脚本目录定位，`--out` 仍可覆盖），避免扫描结果写回未跟踪缓存而无效果 | +5/−2 行；`node --check` exit 0；SHA256 `D602BBB040F46419…` |
| `tool/lib/vmf.mjs` | `normalizeVmfIds()` 逐行保留混合换行（CRLF/LF），只重编 `"id"` | +8/−6 行；`node --check` exit 0；SHA256 `AC537ECD10D8C83B…` |
| `reports/r645_canonical_18_vmf_consistency.md` / `.stats.json`（新增） | 本报告与自动生成统计 JSON | 统计 JSON 由 `_r645_work/make_r645_stats.py` 从 `r645_verify.json`、源码哈希与日志生成 |

- 三代码文件合计 `+36/−13` 行；四个改动/新增源文件与影子仓库对应文件逐一 SHA256 相同（`.source_sync` 4/4 equal）。
- 隐私复扫：`tool/asset-index.json` 预扫本机用户目录路径、账号名与令牌类模式命中 0；暂存文件复扫结果见 QUEUE 收尾记录。

## 5. 干净环境与冷生成方法

- **影子仓库**：`_r645_work/shadow_repo` 由 `git archive HEAD`（`3b02c0d`，R644）解包，覆盖本轮 3 个代码文件与 `tool/asset-index.json`；仅补外部数据缓存（3 份 OSM 响应 JSON + 2 张 DEM 瓦片：`tool/.cache/osm-*.json` 3 个、`tool/.cache/dem/15_26247_14249.png`、`15_26247_14250.png`），**故意不放** `tool/.cache/asset-index.json`。
- **干净预检**：解包后 `tool/generated` 不存在、`.cache/asset-index.json` 不存在、`tool/asset-index.json` 存在；脚本硬断言失败即抛错（`_r645_work/prepare_r645.ps1`）。
- **隔离游戏目录**：六类各从 `_r643_work/compilegame_clean` 硬链接克隆一份 `game_<type>`，初始均 **146 文件**，快照（路径+字节+UTC ticks）SHA256 同为 `ED20E949BFB391BFA9615C934269332CDA5FAF3E3E89797B6220E9CA208FA395`；仅含官方 VPK 硬链接、编译器最小隔离副本与根配置，无自制 loose 材质。
- **命令口径**：统一通过影子 `tool/build_type_campaign.ps1`、PS5.1、`-Type <type> -Name <mapname> -Center 22.8170,108.3665 -OutDir _r645_work\out\<dir> -GameDir _r645_work\game_<type> -Weather auto -TimeOfDay auto`，**不传 `-Compile` / `-Package`**；highrise 类 `-Name city`。驱动脚本 `_r645_work/run_all_r645.ps1`，顺序 bridge→maze→metro→highrise→island→wheat，全程串行（Single 编译器/单实例约束自然满足）。
- **外部基础设施说明**：影子仓库仍使用 3 份 OSM 响应与 2 张 DEM 瓦片作为离线地理数据夹具（与 R641 相同）；它们不参与模型/道具选择，不包含任何资产索引缓存。本轮的确定性缺口是资产索引，已通过入库 `tool/asset-index.json` 修复。

## 6. 18 图逐项对账台账（生成 vs canonical 正式终版）

canonical 基线口径与 `reports/r641_campaign_frozen_defaults.md` 一致：island c1/c2 `_r624_work/island/`、c3 `_r618_work/build/`；wheat c1/c2 `_r628_work/wheat/`、c3 `_r635_work/wheat/`；maze c1/c2 `_r627_work/maze/`、bridge c1/c2 `_r627_work/bridge/`、c3 取 `_r635_work/{maze,bridge}/`；metro c1/c2 `_r633_work/metro/`、c3 `_r635_work/metro/`；city 三图 `_r633_work/city/c{1,2,3}/gen/`。

| 构建类型 | 地图 | canonical 路径（相对 `D:\L4D2_Work\`） | 生成字节 | 生成 SHA256 前 16 位 | 生成文件换行统计（全部行） | 对 canonical |
|---|---|---|---|---:|---|---|---|
| island | island_c1 | `_r624_work\island\island_c1.vmf` | 9,424,164 | `180D41AF16A46706` | 全 LF 281,058 | 逐字节一致 |
| island | island_c2 | `_r624_work\island\island_c2.vmf` | 9,669,314 | `49A8ED1F2C5E7E21` | 全 LF 293,847 | 逐字节一致 |
| island | island_c3 | `_r618_work\build\island_c3.vmf` | 9,373,050 | `BF3FF3E61F77068B` | 全 LF 280,394 | 逐字节一致 |
| wheat | wheat_c1 | `_r628_work\wheat\wheat_c1.vmf` | 3,997,879 | `593E1BAFB0696A31` | 全 LF 178,881 | 逐字节一致 |
| wheat | wheat_c2 | `_r628_work\wheat\wheat_c2.vmf` | 4,419,710 | `AC51716105374245` | 全 LF 198,914 | 逐字节一致 |
| wheat | wheat_c3 | `_r635_work\wheat\wheat_c3.vmf` | 4,274,533 | `A4D70ACC3A5AE6F2` | 全 LF 191,726 | 逐字节一致 |
| maze | maze_c1 | `_r627_work\maze\maze_c1.vmf` | 2,119,014 | `C37691DABD8500D3` | 全 CRLF 95,472 | 逐字节一致 |
| maze | maze_c2 | `_r627_work\maze\maze_c2.vmf` | 2,874,534 | `8B8B915D9C2DAF0D` | 全 CRLF 120,543 | 逐字节一致 |
| maze | maze_c3 | `_r635_work\maze\maze_c3.vmf` | 4,884,805 | `F702154B6B884A10` | 混合：CRLF 219,311 / LF 6 | 逐字节一致（+6 B 消失） |
| metro | metro_c1 | `_r633_work\metro\metro_c1.vmf` | 4,917,493 | `0027984BF22705B0` | 全 LF 220,335 | 逐字节一致 |
| metro | metro_c2 | `_r633_work\metro\metro_c2.vmf` | 4,863,542 | `0513E478AAE6F39F` | 全 LF 218,387 | 逐字节一致 |
| metro | metro_c3 | `_r635_work\metro\metro_c3.vmf` | 4,942,699 | `0F833F624D7403DA` | 全 LF 221,665 | 逐字节一致 |
| bridge | bridge_c1 | `_r627_work\bridge\bridge_c1.vmf` | 549,575 | `B53519563A328A63` | 全 CRLF 24,135 | 逐字节一致 |
| bridge | bridge_c2 | `_r627_work\bridge\bridge_c2.vmf` | 693,226 | `135F58FE18D6D327` | 全 CRLF 30,715 | 逐字节一致 |
| bridge | bridge_c3 | `_r635_work\bridge\bridge_c3.vmf` | 471,952 | `1316FAFD21DA6762` | 混合：CRLF 20,770 / LF 6 | 逐字节一致（+6 B 消失） |
| highrise | city_c1 | `_r633_work\city\c1\gen\city_c1.vmf` | 11,118,622 | `5C30B9F1551AF5C1` | 全 CRLF 483,999 | 逐字节一致 |
| highrise | city_c2 | `_r633_work\city\c2\gen\city_c2.vmf` | 10,460,543 | `88759C114CB72104` | 全 CRLF 454,674 | 逐字节一致 |
| highrise | city_c3 | `_r633_work\city\c3\gen\city_c3.vmf` | 12,327,880 | `619B277CFF477539` | 全 CRLF 534,582 | 逐字节一致 |

- 汇总：**18/18 字节数与 SHA256 全同**；生成总字节 **101,382,535 B**，canonical 总字节 **101,382,535 B**；完整 64 位 SHA256、换行计数、id 统计与终局链见 `_r645_work/r645_verify.json`。
- 18/18 的 VMF 实体 `"id"` 行全部唯一且连续 `1..N`（`all_ids_continuous_unique=true`）；总 id 数从 1,888（bridge_c3）到 48,943（city_c3）不等，详见 `.maps[*].ids_generated`。
- 18/18 换关/终局链通过：非 city 的 c1/c2 均指向下一关且 `changelevel credits` 为 0，c3 均含 `game_end` 实体与 `EndGame`；city 三关均含 `EndGame` 且 `changelevel credits` 为 0；city 三图 `env_cubemap` 均 16 个（R641 注入口径未回退）。

## 7. 冷生成运行、日志与环境验收

### 7.1 六类运行结果

| 类型（`-Type`） | 地图名 | exit | 秒 | 日志行数 | 错误关键字命中 | 非预期命中 | 日志 |
|---|---|---:|---:|---:|---:|---:|---|
| bridge | bridge | 0 | 1.80 | 25 | 0 | 0 | `logs/build_bridge_r645.log` |
| maze | maze | 0 | 3.59 | 113 | 0 | 0 | `logs/build_maze_r645.log` |
| metro | metro | 0 | 9.38 | 369 | 6（均为既有 R458 lenient 放行） | 0 | `logs/build_metro_r645.log` |
| highrise | city | 0 | 25.36 | 474 | 0 | 0 | `logs/build_highrise_r645.log` |
| island | island | 0 | 36.50 | 377 | 0 | 0 | `logs/build_island_r645.log` |
| wheat | wheat | 0 | 14.41 | 400 | 0 | 0 | `logs/build_wheat_r645.log` |
| **合计** | 18 图 | **6/6 exit 0** | **91.04** | — | 6（已知） | **0** | `logs/run_all_summary_r645.json` |

- 日志为 PS5.1 `*>` 重定向写出的 UTF-16LE，核验脚本按 BOM 解码后扫描；metro 6 条命中全部是 R641 已确立的 `[R458] 门面自检失败` + `-ElevatorFixLenient 已放行` 成对提示（c1/c2/c3 各一对），其余五类零命中；六类日志均含 `##PROG|100|三关战役完成（3/3）`。
- `out` 目录下没有任何 `.bsp`（`.shadow_state.generated_bsp_count_in_out=0`），确认本轮仅 VMF 冷生成，无编译进程。

### 7.2 真实游戏、隔离目录与影子仓库

- **真实游戏**：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2` 前后快照均 84,441 文件；按相对路径比较 **新增 0 / 删除 0 / 变化 0**（`.snapshots.real_game`）。PS 5.1 与 PS 7 的 `Sort-Object` 排序差异导致快照文件整体 SHA 不同，但逐路径内容比较为 0/0/0；判定以逐路径 diff 为准（`real_game_snapshot_{before,after}.txt`）。
- **隔离 game 目录**：六类从 146 文件干净模板克隆，生成期间仅生成器按既有流程向隔离目录写入自制 loose 资产（island +4、wheat +41、metro +4、highrise +31；maze/bridge +0），已存在文件变化 0、删除 0；`_r643_work/compilegame_clean` 模板仍 146 文件、未被写入。这些写入发生在隔离目标 `_r645_work/game_*`，非真实游戏。
- **影子仓库**：生成前无 `tool/generated`、无 `.cache/asset-index.json`；生成后仍 `has_tool_generated=false`、`has_cache_asset_index=false`、`has_canonical_asset_index=true`；`tool/.cache` 仅 3 份 OSM JSON + 2 张 DEM 瓦片（不含资产索引）；生成后文件 723 个（新增主要为 `maps/overviews/` 预览与 `reports/r148_campaign_*.json`，非 `tool/generated`）。
- **进程**：收尾 `Get-Process` 查 `left4dead2|vbsp|vvis|vrad` 无任何匹配；未启动游戏，无 Steam 截图污染，未修改 Steam 目录。

## 8. 为什么本轮不触发重编译 / 重打 VPK / 实机 smoke

- 验收项③的触发条件是“**若更新正式产物**”。本轮 canonical 基线裁定为维持既有正式终版（`_r624/_r627/_r628/_r633/_r635` 下 VMF 与对应 BSP/NAV/VPK 都未改写），只改生成链输入与归一化实现，使干净克隆复现既有终版。
- 因此既有 R618/R624/R627/R633/R635 的 BSP 关键 lump、NAV 主连通、最终 gate、实拍、六套 VPK 仍对应当前正式产物，未失效；本轮未生成新的 BSP/NAV/VPK/实拍。
- 若后续改变 canonical 终版或修改生成几何/实体（而非仅复现同一字节），仍需按既有流程重编译并核对 `TEXINFO/TEXDATA/FACES/MODELS`、关键 lump、NAV/gate，必要时重打 VPK 与实机 smoke；本轮不适用。

## 9. 边界、风险与遗留

- **已闭环**：wheat_c1/c2 根因定位并实证；18 图 diff 台账（本报告第 6 节 + `_r645_work/r645_verify.json`）；maze_c3/bridge_c3 换行统一；干净影子仓库（无 `.cache/asset-index.json`、无 `tool/generated`）18/18 exit 0 且 18/18 逐字节一致；真实游戏 0/0/0；无进程残留；全部改动中文注释。
- **边界**：本轮仅验证 VMF 冷生成层，不重新运行编译/NAV/游戏内 smoke（原因见第 8 节）；外部 OSM/DEM 离线夹具沿用既有缓存，不验证在线地理数据源漂移；`cruise`/`skyisle` 两类不在 R645 18 图范围，未纳入本轮重建。
- **R644 遗留**：R644 本地提交 `3b02c0d` 的 push 仍待授权窗口补推；本报告不改写 R644 历史报告，仅在第 3 节给出对 wheat 漂移归因的正式修正口径。若授权窗口允许，R644 与 R645 可同批直连补推并 `ls-remote` 核验；若超时则如实保留待推状态，不虚报成功。
- **风险**：`tool/asset-index.json` 入库后，若未来重新运行 `build-asset-index.mjs` 更新索引导致分类序列变化，可能改变 wheat 等 scenic scatter 的 RNG 消费；必须把该文件变动当作**生成语义变更**，重新走 18 图逐字节与编译/实机验收，不可静默提交。此风险已在脚本与生成器中文注释中标注。

## 10. 证据路径与信心指数

- 核验与统计：
  - `_r645_work/r645_verify.json`（18 图完整 SHA256/字节/换行/id/终局链、六类运行、快照 diff、影子状态、源码同步）
  - `reports/r645_canonical_18_vmf_consistency_stats.json`（由 `_r645_work/make_r645_stats.py` 自动生成）
  - `_r645_work/logs/build_*_r645.log`、`exit_*_r645.txt`、`run_all_summary_r645.json`
  - `_r645_work/out/{island,wheat,maze,bridge,metro,city}/*.vmf`
  - `_r645_work/game_*`, `shadow_repo`, `real_game_snapshot_{before,after}.txt`, `prepare_r645.ps1`, `run_all_r645.ps1`, `verify_r645.py`
- 根因证据（本轮沿用并复核）：
  - `_r645_work/{first_divergence.py,brush_hash_cmp.py,wheat_entity_diff.json,gen_wheat_assetidx.log,out_wheat_assetidx/}`
  - 旧漂移数字出处：`reports/r644_all_types_clean_gamedir_compile.md` 第 91–99 行、`_r644_work/wheat_diff.json`
- **信心指数：9/10**（扣 1 分：本轮只做 VMF 层一致性闭环，未在真实游戏内重新加载；但本轮未改任何正式 BSP/NAV/VPK，该分不构成阻断）。