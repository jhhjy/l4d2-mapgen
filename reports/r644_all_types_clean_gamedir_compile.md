# R644 六类 -Compile 干净 GameDir 统一先部署后编译：island/wheat/maze/bridge 12 图验收

- 轮次运行：2026-12-27 01:21:05 ～ 01:32:28（+08:00；bridge 21.3 s、maze 51.4 s、island 111.4 s、wheat 414.7 s，合计约 598.8 s）
- 结论：**PASS（六类控制台地图 `-Compile` 已全部统一为“首次编译前先部署资产”；干净 146 文件 compilegame 克隆上四类 12 图实跑全 exit 0、stderr 0 B、无致命/缺材质错误；部署清单 12/12 缺失 0、hash 错配 0；12 图 TEXINFO/TEXDATA/FACES/MODELS 关键 lump 与正式基线 12/12 一致；真实游戏 84,441 文件快照 0/0/0、无进程残留）**
- 统计附件：`reports/r644_all_types_clean_gamedir_compile_stats.json`（由 `_r644_work/make_r644_stats.mjs` 从验证 JSON 自动汇总，含逐图哈希、lump 差异、manifest 摘要与证据路径）

## 1. 口径区分

- **用户要求 / 既定约束**：按队列 R644 验收——梳理六类控制台地图 `-Compile` 执行顺序，保证每图首次编译前统一调用部署器；island/wheat 改为生成后延迟统一编译（或不改默认参数与 VMF 输出的前提下预部署完整闭包）；用 146 文件干净 compilegame 克隆按控制台默认参数实跑四类（island/wheat/maze/bridge）12 图；每图部署 manifest 缺失 0、源/目标 hash 错配 0；VMF 对正式终版核对并披露既有漂移；BSP 大小/关键 lump 与基线等价无回退；真机快照 0 改动；质量优先、所有代码带中文注释、只在本机 Windows 执行、本地提交并推送 GitHub（推送前隐私复扫）。
- **主代理裁定**：四类 coord2map 分支统一改为延迟编译：不再向生成器传 `--compile --light`，生成与全部后处理（cubemap 注入、切洞、门面固化、归一、补 sun、静态化）结束后统一走 `Invoke-BspCompile` → `Invoke-StageCompileCached`，在 `vbsp/vvis/vrad` 前调用 R643 的 `tool/deploy_compile_assets.mjs`；删除旧的 `$vmfHashBefore` 追加重编分支，避免双编译路径与顺序分叉；不改变控制台默认参数和生成算法，因此正常路径的 VMF 与历史正式终版应保持同源。四类全部非官方材质均在既有 `coord2map/` 命名空间，部署器无需新增命名空间规则。
- **子代理建议**：本轮未派子代理。

## 2. 本轮改动

1. `tool/build_type_campaign.ps1`
   - 文件头补充 R644 执行顺序说明；coord2map 分支的 `$DeferCompile` 由原先仅 highrise/metro 扩为 island/wheat/highrise/metro 四类统一为 `$true`，不再向 `coord2map` 传 `--compile --light`。
   - 删除 `$vmfHashBefore` 与旧的 `elseif` 后置重编分支：不再存在“生成器内部先编译、部署钩子之后又追加重编”的顺序；四类都在生成、后处理完成后调用 `Invoke-BspCompile`，统一进入 `Invoke-StageCompileCached`，由部署器先行部署/校验再执行 `vbsp → vvis → vrad`。
   - 更新中文注释说明六类统一口径；PowerShell 5.1 AST 解析 `AST_ERRORS=0`（`_r644_work/check_ast.ps1`）。
2. `tool/deploy_compile_assets.mjs`
   - 文件头补充 R644 六类覆盖与顺序说明；manifest 的 `round` 由 `R643` 改为 `R644`，部署/校验逻辑等其余代码未改。
   - `node --check tool/deploy_compile_assets.mjs` 退出码 0。
3. 预审计 `_r644_work/audit_refs.py`
   - 合并真实游戏与干净环境全部 `*_dir.vpk` 索引（38,004 条），对四类 12 张正式 VMF 的材质/模型/脚本/天空盒引用闭包逐项定位，输出 `ALL_BAD []`；所有非官方材质均为既有 `coord2map/*` 命名空间，模型/天空盒/脚本均可从 `.assets` 或仓库定位，**无新增命名空间**。

## 3. 六类 -Compile 执行顺序梳理

| 控制台类型 | 生成阶段是否内部编译 | 统一编译入口 | 部署时机 | 顺序结果 |
|---|---|---|---|---|
| highrise（city） | 否（R643 起重试/正常均延迟） | `Invoke-BspCompile` → `Invoke-StageCompileCached` | `Invoke-StageCompileCached` 入口、`vbsp` 前 | 生成/后处理 → 部署校验 → vbsp → vvis → vrad |
| metro（metro） | 否 | 同上 | 同上 | 同上 |
| island（island） | **否（R644 改为延迟）** | 同上 | 同上 | 同上 |
| wheat（wheat） | **否（R644 改为延迟）** | 同上 | 同上 | 同上 |
| maze（maze） | 否 | 同上 | 同上 | 生成 → 部署校验 → vbsp → vvis → vrad |
| bridge（bridge） | 否 | 同上 | 同上 | 同上 |

- `-SkipUnchanged` 命中缓存前同样先经 `Invoke-StageCompileCached` 入口部署/校验（R643 已建立）；`-Package` 不改变此顺序。
- 实跑日志中每类 3 关均检出 `deploy_count=3`、`compile_cmd_count=3`、`vbsp_ok_count=3`、`deploy_missing_zero_count=3`，且每条顺序均为 `compile_cmd → 资产部署 → vbsp OK`（`type_order_all_ok=4`），证明部署发生在首次编译之前。

## 4. 干净 GameDir 基线、实跑命令与结果

- 隔离模板 `_r644_work/compilegame_clean` 由 `_r643_work/compilegame_clean` 硬链接克隆，仍为 **146 文件 / 5,153,255,882 B**：82 个官方 VPK 硬链接、59 个编译器 bin 文件、5 个根配置文件；不含 `materials` / `models` / `scripts` 自制 loose 资产。再硬链接克隆四个独立 `final_game_{island,wheat,maze,bridge}`，跑前清单各 146 行、82 VPK、loose 资产 0，四个快照 SHA256 同为 `ED20E949BFB391BFA9615C934269332CDA5FAF3E3E89797B6220E9CA208FA395`（`_r644_work/final_game_*_before.txt`）。
- 影子仓库 `_r644_work/shadow_repo`：`git archive HEAD f7c0cee2ca` 解包 673 文件 + 覆盖 R644 两个代码文件 + 复制两片 DEM 缓存，共 **675 文件**，无 `tool/generated`；四类运行均只写影子仓库报告与隔离输出目录。
- 隔离命令模板（除隔离 `-OutDir`/`-GameDir` 外，类型、名称、中心、`-Compile`、Weather auto、TimeOfDay auto 与控制台单类默认命令一致；**未传** `-DeployAssets`，隔离目标自动启用部署）：
  - `-Type <t> -Name <t> -Center 22.8170,108.3665 -OutDir D:\L4D2_Work\_r644_work\out_<t>_compile_r644 -GameDir D:\L4D2_Work\_r644_work\final_game_<t> -Compile -Weather auto -TimeOfDay auto`（完整四类命令见统计附件 `commands`）。

| 类型 | 日志起止 | 耗时 | exit | stderr | 三关报告 | 部署/编译/vbsp 顺序 | 完成标记 | 错误扫描 |
|---|---|---:|---:|---:|---|---|---|---:|
| bridge | 01:21:05 → 01:21:27 | 21.3 s | 0 | 0 B | 3/3 OK | 3/3 部署先于 vbsp | 1 次 | 0 |
| maze | 01:21:45 → 01:22:36 | 51.4 s | 0 | 0 B | 3/3 OK | 3/3 部署先于 vbsp | 1 次 | 0 |
| island | 01:22:58 → 01:24:49 | 111.4 s | 0 | 0 B | 3/3 OK | 3/3 部署先于 vbsp | 1 次 | 0 |
| wheat | 01:25:33 → 01:32:28 | 414.7 s | 0 | 0 B | 3/3 OK | 3/3 部署先于 vbsp | 1 次 | 0 |

- 错误扫描覆盖 `FATAL` / `leaked` / `OUTSIDE THE MAP` / `Error:` / `Error` / `FAILED` / `missing material` / `缺材质`，四类主日志命中均为 **0**；每个主日志均有 `##PROG|100|三关战役完成（3/3）` 完成标记 1 次。
- 四类汇总报告均记录 `asset_deploy_active=true`、`asset_deploy_skipped_real_game=false`、`deploy_assets_requested=false`、`deploy_results_count=3`、`levels` 三关 `OK`（`_r644_work/shadow_repo/reports/r148_campaign_{island,wheat,maze,bridge}.json`）。
- 透明披露：island/wheat 生成阶段 `coord2map` 仍会打印既有的“已同步地图本地材质（霓虹 VMT）到游戏 materials 目录”，wheat 还打印“有 6 个自定义材质没装进游戏（brick…）”。该行为属于生成器既有逻辑，本轮仅写入隔离 `final_game_<t>`；部署器随后在 `vbsp` 前按正式 VMF 引用补齐完整闭包并做 SHA256 校验（缺失 0），最终材质表 lump 与基线一致，详见第 5、6 节。

## 5. 编译前资产部署与齐套校验

`tool/deploy_compile_assets.mjs` 在每图首次编译前运行，逐文件复制并 SHA256 复核：

| 图 | VMF 材质引用 / 自制 VMT | 自制 VTF | 自制模型（引用/文件） | 自制脚本 | `.assets` 文件 | 计划文件 | 首次复制 / 已存在 | 校验 | 缺失 | 字节 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| island_c1 | 29 / 18 | 37 | 0 / 0 | 1 | 5 | 56 | 52 / 4 | 56 | 0 | 138,430,913 |
| island_c2 | 30 / 18 | 37 | 0 / 0 | 1 | 5 | 56 | 0 / 56 | 56 | 0 | 138,430,913 |
| island_c3 | 29 / 18 | 37 | 0 / 0 | 1 | 5 | 56 | 0 / 56 | 56 | 0 | 138,430,913 |
| wheat_c1 | 29 / 8 | 15 | 3 / 15 | 1 | 42 | 65 | 24 / 41 | 65 | 0 | 99,078,983 |
| wheat_c2 | 29 / 7 | 14 | 1 / 15 | 1 | 42 | 54 | 0 / 54 | 54 | 0 | 95,144,818 |
| wheat_c3 | 31 / 8 | 15 | 3 / 15 | 1 | 42 | 65 | 0 / 65 | 65 | 0 | 99,078,983 |
| maze_c1 | 25 / 4 | 8 | 0 / 0 | 0 | 0 | 12 | 12 / 0 | 12 | 0 | 33,557,958 |
| maze_c2 | 27 / 4 | 8 | 0 / 0 | 0 | 0 | 12 | 0 / 12 | 12 | 0 | 33,557,958 |
| maze_c3 | 25 / 4 | 8 | 0 / 0 | 0 | 0 | 12 | 0 / 12 | 12 | 0 | 33,557,958 |
| bridge_c1 | 23 / 5 | 9 | 0 / 0 | 0 | 0 | 14 | 14 / 0 | 14 | 0 | 33,820,320 |
| bridge_c2 | 25 / 5 | 9 | 0 / 0 | 0 | 0 | 14 | 0 / 14 | 14 | 0 | 33,820,320 |
| bridge_c3 | 24 / 5 | 9 | 0 / 0 | 0 | 0 | 14 | 0 / 14 | 14 | 0 | 33,820,320 |

- 12/12 manifest：`ok=true`、`round='R644'`、`missing_custom_total=0`、`files_verified=files_planned`、`target_missing=0`、`source_missing=0`、`source_hash_mismatch=0`、`target_hash_mismatch=0`、`unexplained_mismatch=0`；全部三关跑完后回查目标，最终 manifest 文件仍全部匹配（`target_superseded_by_later_stage=0`）。
- 四类中只有 wheat 引用自制模型：c1/c3 各 3 个模型引用、c2 1 个，每图按同源四件套+PHY 部署 15 个模型文件并校验通过；island 无自制模型；maze/bridge 仅需自制 VMT/VTF 闭包（12 / 14 文件）。
- island 的首关首次复制 52 个文件（含共享脚本与 5 个 `.assets` 文件），后续两关命中已存在；wheat 首关首次复制 24 个（含模型与 `.assets`），c2/c3 命中已部署文件；maze/bridge 仅首关复制 12/14 个，后续两关命中，符合“同类型三关共享资产闭包”的预期。

## 6. 12 图 VMF / BSP 与基线比对

正式 VMF 基线：island c1/c2 取 `_r624_work/island/`、c3 取 `_r618_work/build/`；wheat c1/c2 取 `_r628_work/wheat/`、c3 取 `_r635_work/wheat/`；maze/bridge c1/c2 取 `_r627_work/maze|bridge/`、c3 取 `_r635_work/maze|bridge/`。BSP 基线为对应正式终版原始编译产物（R624/R627/R628/R618/R635）。

### 6.1 十二图总表

| 图 | VMF 字节 / SHA256 前缀 | VMF 对正式终版 | BSP 字节（R644） | BSP 基线字节 | BSP SHA256 前缀（R644） | 64 lump 相同 | 差异 lump 数 | TEXINFO / TEXDATA / FACES / MODELS |
|---|---:|---|---:|---:|---|---:|---:|---|
| island_c1 | 9,424,164 / `180D41AF16A46706` | 逐字节一致 | 22,602,200 | 22,602,200 | `EEC4F083B04B3EE9` | 60 | 4 | 4/4 一致 |
| island_c2 | 9,669,314 / `49A8ED1F2C5E7E21` | 逐字节一致 | 23,228,876 | 23,228,876 | `ECDBBD498549F144` | 60 | 4 | 4/4 一致 |
| island_c3 | 9,373,050 / `BF3FF3E61F77068B` | 逐字节一致 | 21,616,564 | 21,616,564 | `C9E44AE0187D7D91` | 59 | 5 | 4/4 一致 |
| wheat_c1 | 3,997,598 / `684D7C9292DEDE98` | 已知漂移（-281 B） | 22,429,016 | 22,429,572（-556 B） | `36C987007B5343BA` | 54 | 10 | 4/4 一致 |
| wheat_c2 | 4,419,148 / `C9BFE6F7DA0C5F3D` | 已知漂移（-562 B） | 40,587,292 | 40,587,588（-296 B） | `FCAD90480A32E683` | 54 | 10 | 4/4 一致 |
| wheat_c3 | 4,274,533 / `A4D70ACC3A5AE6F2` | 逐字节一致 | 22,879,392 | 22,879,392 | `6616C1432CA71592` | 62 | 2 | 4/4 一致 |
| maze_c1 | 2,119,014 / `C37691DABD8500D3` | 逐字节一致 | 15,619,076 | 15,619,076 | `8DE302758A32CF58` | 62 | 2 | 4/4 一致 |
| maze_c2 | 2,874,534 / `8B8B915D9C2DAF0D` | 逐字节一致 | 16,096,676 | 16,096,676 | `1BCC7CABECF44CE1` | 62 | 2 | 4/4 一致 |
| maze_c3 | 4,884,811 / `58B47CA7B8CD2EF3` | 仅换行差（+6 B） | 25,868,744 | 25,868,744 | `03D7DE7BA3C52385` | 62 | 2 | 4/4 一致 |
| bridge_c1 | 549,575 / `B53519563A328A63` | 逐字节一致 | 3,079,048 | 3,079,048 | `799109845FAA70D1` | 62 | 2 | 4/4 一致 |
| bridge_c2 | 693,226 / `135F58FE18D6D327` | 逐字节一致 | 4,377,932 | 4,377,932 | `35330A0962F09C41` | 62 | 2 | 4/4 一致 |
| bridge_c3 | 471,958 / `38C29C5E6D8E5FBA` | 仅换行差（+6 B） | 2,564,376 | 2,564,376 | `762A19BBF0ECAB86` | 62 | 2 | 4/4 一致 |

- **VMF 结果**：逐字节一致 8/12（island 3/3、wheat c3、maze c1/c2、bridge c1/c2）；`maze_c3`、`bridge_c3` 仅 CR/LF 换行差异（+6 B，去行尾后内容完全一致），对应 BSP 大小与关键 lump 均与基线一致；`wheat_c1`（-281 B）、`wheat_c2`（-562 B）为 R624–R628 历史生成器漂移，与 R641 同口径，忽略 `"id"` 行后的 unified diff 差异行仍为 **370 / 27**（`_r644_work/wheat_diff.json`，与 R641 完全一致），笔刷数相同、实体数差 1 / 3，未在本轮扩大生成改动；不影响部署闭包与编译材质表。
- **BSP 结果**：`bsp_size_identical=10/12`；与 VMF 内容一致（逐字节或仅换行）的 10 图 BSP 大小 **10/10** 一致；wheat_c1/c2 因上述既有实体/布局漂移，BSP 体积差 -556 B / -296 B，差异 lump 为 `ENTITIES / LIGHTING / FACEIDS / PHYSICS / GAME_LUMP / PHYSICS_COLLIDE / VERTEX_NORMALS / LIGHTING_HDR / LIGHTMAP_HEADER_HDR2 / UNUSED_56`，与漂移同源。
- **关键材质与几何 lump**：`TEXINFO`、`TEXDATA`、`FACES`、`MODELS` 四组在 **12/12 图**与各自基线逐字节一致（含 wheat_c1/c2，证明部署后 `vbsp` 的材质表/面片/模型表无任何回退）；wheat_c3、maze 三图、bridge 三图仅有 `29 PHYSICS`、`35 GAME_LUMP` 两个非确定性 lump 差异；island c1/c2 另加 `26 DETAIL_SPRITE_KINDS`、`28 AMB_INDEXES`，c3 另加 `8 LIGHTING`（82 B），这些差异 lump 长度全部与基线相同、BSP 总字节数完全相同，属于顺序/非确定性差异，不是资产缺失或材质缩减。

## 7. 真实游戏保护与安全核验

- 真实游戏快照 `_r644_work/real_game_snapshot_before.txt` / `real_game_snapshot_after.txt`：跑前跑后各 **84,441** 行，SHA256 均为 `0CEDAA8D248F9CFE6C33E1D66013EEECBE2BCDA41EB9256C99989E31FFA1987F`，逐行比较新增 / 删除 / 变化 = **0 / 0 / 0**。
- 本轮四类 `-Compile` 全部指向隔离 `_r644_work/final_game_<t>`；未对默认真实游戏目录运行生成或编译、未启动游戏、未改动 Steam 目录；结束检查无 `vbsp/vvis/vrad/left4dead2/hl2` 进程残留。
- 部署器只允许写传入目标 `left4dead2` 内的白名单相对路径，拒绝路径穿越；本轮未新增命名空间规则；验证脚本只读比对。提交前对改动文件与报告做隐私复扫（本机用户名路径、主机名、环境 ID、密钥词等），输出脱敏路径均为 `D:\L4D2_Work\...`。

## 8. 验证来源与提交信息

- 综合验证：`_r644_work/verify_r644.mjs` → `_r644_work/r644_verify.json`；核心计数：`vmf_identical=8`、`vmf_newline_only=2`、`vmf_known_drift=2`、`bsp_present=12`、`bsp_size_identical=10`、`bsp_same_content_vmf_size_identical=10/10`、`bsp_texinfo_lump_equal=12`、`bsp_texdata_lump_equal=12`、`asset_missing_total=0`、`asset_target_missing_total=0`、`asset_source_missing_total=0`、`asset_source_hash_mismatch_total=0`、`asset_target_hash_mismatch_total=0`、`asset_manifests_ok=12`、`deploy_events_total=12`、`vbsp_events_total=12`、`type_order_all_ok=4`、`type_error_hits_total=0`、`type_exit_zero=4`、`type_err_bytes_total=0`、`report_deploy_active=4`、`clean_template_146=4`、`real_game_snapshot_changed=0`。
- 原始证据：实跑日志 `_r644_work/logs/{bridge,maze,island,wheat}_compile_r644.out.log`（stderr 对应 `.err.log` 均 0 B）、`{type}.exit.txt` 均 0；输出目录 `_r644_work/out_{bridge,maze,island,wheat}_compile_r644/`（VMF/BSP/`*.assetdeploy.json`）；影子报告 `_r644_work/shadow_repo/reports/r148_campaign_*.json`；部署前置清单 `_r644_work/final_game_*_before.txt`；真实游戏快照前后文件。
- 统计附件：`reports/r644_all_types_clean_gamedir_compile_stats.json`（88,183 B，从验证 JSON 与 wheat diff JSON 自动生成）。
- 本轮提交文件：`tool/build_type_campaign.ps1`、`tool/deploy_compile_assets.mjs`、`reports/r644_all_types_clean_gamedir_compile.md`、`reports/r644_all_types_clean_gamedir_compile_stats.json`；既有未跟踪 `reports/r148_campaign_{bridge,island,maze,wheat}.json` 不纳入提交。暂存 diff 隐私复扫 0 命中，已本地精确提交 4 文件；GitHub 直连推送因本机授权请求超时尚未完成，将在 12:00–24:00 授权窗口补推并核验 `ls-remote`，本报告不虚报推送成功。

## 9. 已知边界与下一步

1. 六类控制台地图 `-Compile` 现已全部统一为“部署校验 → vbsp → vvis → vrad”；不在控制台六类中的实验分支（如 cruise、skyisle 等）不在本轮范围，若后续提升为控制台类型，需按同一入口审查其编译顺序与闭包登记。
2. 生成器自身在生成阶段仍会把少量霓虹 VMT 同步到传入 `GameDir` 的 `materials` 目录，wheat 仍打印“有 6 个自定义材质没装进游戏”；本轮四类均写隔离目录且部署器补齐闭包（缺失 0）。若后续要求在“默认真实游戏目录 + `-Compile`”下也达到全链 0 写入，需要复核生成器同步逻辑与 R643 的 `-DeployAssets` 保护口径，这不属于 R644 六类部署顺序范围。
3. `wheat_c1` / `wheat_c2` 的正式 VMF 仍与当前生成器输出存在 R624–R628 历史漂移（-281 / -562 B），本轮不重写正式基线、不覆盖正式产物；R644 编译产物验证显示其材质表、面片、模型关键 lump 无回退，后续如要统一生成器与正式终版，应单独开单并重跑三关功能验证。
4. 四类 12 图验收已闭环；下一轮可在 metro/city 或其他队列项继续按长期目标队列推进（并保持“质量优先、先学后做、不牺牲成品”的既定约束）。