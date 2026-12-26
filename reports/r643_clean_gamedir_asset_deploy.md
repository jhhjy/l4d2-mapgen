# R643 控制台 -Compile 干净 GameDir 自动部署自制资产与六图口径回归

- 轮次运行：2026-12-27 00:21:57 ～ 00:32:24（+08:00；city 355 s、metro 184 s；vbsp 口径探针随后完成）
- 结论：**PASS（干净 compilegame 2×146 文件起步，city/metro 共 6 图 `-Compile` 全成功；6/6 VMF 逐字节一致；6/6 BSP 大小与 R642 基线一致；city 62/64、metro 61/64 lump 逐字节一致；vbsp 材质缩减口径 6/6 与 R642 完全一致；编译前资产缺件=0；真实游戏 84,441 文件快照 0/0/0）**
- 统计附件：`reports/r643_clean_gamedir_asset_deploy_stats.json`（含完整哈希、逐 lump 差异、部署 manifest 与原始证据路径）

## 1. 口径区分

- **用户要求 / 既定约束**：按队列 R643 验收——`tool/build_type_campaign.ps1` 在 `-Compile` 时自动部署/校验自制资产；用只含官方 VPK 硬链接 + 编译器 bin + 根配置、无任何自制 loose 材质的干净 compilegame 实跑 city/metro 六图；质量优先；所有代码带中文注释；只在本机 Windows 执行；默认真实游戏 0 改动或需显式开关；按 2026-12-26 授权本地提交并推送 GitHub（推送前隐私复扫）。
- **主代理裁定**：新增 `tool/deploy_compile_assets.mjs` 作为独立部署器，由构建脚本在每次进入三阶段编译前调用；部署优先级为“本轮 `.assets` 覆盖仓库”；目标为隔离/其他 `-GameDir` 时 `-Compile/-Package` 自动启用，目标为默认真实游戏目录时必须显式 `-DeployAssets` 才写入；缺任何自制材质/贴图/模型/脚本即硬失败；不修改历史 R642 报告，在 R643 报告中修正其第 44 行口径。
- **子代理建议**：本轮未派子代理。

## 2. 本轮改动

1. `tool/build_type_campaign.ps1`
   - 新增 `-DeployAssets` 开关与默认真实游戏保护：`$IsRealGameTarget` 判断目标是否为本机默认真实游戏目录，`$AssetDeployActive`／`$AssetDeploySkippedRealGame` 决定自动部署、显式部署或跳过写入（跳过时打印一行提示，不写真实游戏）。
   - 新增 `Invoke-DeployCompileAssets`：调用 `node tool/deploy_compile_assets.mjs`，透传目标 `left4dead2`、VMF、`.assets`、仓库根与 `.assetdeploy.json`；非零退出码立即抛错并带日志尾部；成功则把摘要收进 `$AssetDeployResults` 写进 `reports/r148_campaign_<Base>.json`。
   - 在 `Invoke-StageCompileCached` 入口统一调用部署/校验，覆盖 highrise/metro 延迟编译、`-SkipUnchanged` 缓存命中前校验，以及 maze/bridge/后置步骤触发重编等路径。
   - 构建报告新增 `deploy_assets_requested`（命令行显式 `-DeployAssets` 开关值）、`asset_deploy_active`、`asset_deploy_skipped_real_game`、`asset_deploy_results` 字段；全部新增代码带中文注释。
2. `tool/deploy_compile_assets.mjs`（新增）
   - 第一步复制本轮 `<map>.assets` 全部文件到 `<GameDir>\left4dead2`；第二步解析终版 VMF 的 `material`/`model`/`vscripts`/`skyname` 引用：自查制 VMT 的 VTF 依赖闭包（`$basetexture`/`$bumpmap`/`$envmapmask`/`$hdrcompressedTexture` 等键）、模型 `.mdl/.vvd/.dx90.vtx/.phy` 同源组件、`scripts/vscripts/*.nut` 与自制天空盒 6 面；按 `.assets` 优先、仓库兜底定位。
   - 任一自制命名空间缺件即汇总报错退出（exit 1 并写 `ok=false` manifest），不进入半残编译；成功时逐文件复制并做 SHA256 复核，输出机器可读 manifest。
   - 安全边界：只允许写入传入的 `...\left4dead2` 目录，拒绝 `..` 与绝对路径、目标最后一段必须为 `left4dead2`；全部代码带中文注释。

## 3. 干净 GameDir 基线

- 前置材料：`_r643_work/compilegame_clean` 由 82 个官方 VPK 硬链接（与真实游戏 `left4dead2\pak01_*.vpk` 同一硬链接对象）、59 个编译器 bin 文件（含 vbsp/vvis/vrad/vpk 等）与 5 个根配置文件（根 `gameinfo.txt`、`left4dead2\{gameinfo.txt,lights.rad,detail.vbsp,steam.inf}`）组成，共 **146 文件 / 5,153,255,882 B**。
- 两个独立克隆 `final_game_city`／`final_game_metro` 均由 `compilegame_clean` 硬链接镜像，跑前各自 146 文件、82 VPK、**不存在 `materials` / `models` / `scripts` 目录**，前置清单 SHA256 同为 `00B5D47EB71E4443548E7F77F014DD096CA6804F55EAE8CED0B7E0B897C5A37C`（`_r643_work/final_game_{city,metro}_before.txt`）。
- 与 R642 隔离环境不同：本轮目标**没有**任何从真实游戏复制的 loose 材质/模型/脚本；部署全部由新逻辑完成。

## 4. 实跑命令、耗时与日志

- 隔离测试命令（除隔离所需 `-OutDir`/`-GameDir` 外，类型、名称、中心、`-Compile`、Weather auto、TimeOfDay auto 与 R642 取证的控制台默认命令同口径）：
  - city：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File shadow_repo\tool\build_type_campaign.ps1 -Type highrise -Name city -Center 22.8170,108.3665 -OutDir D:\L4D2_Work\_r643_work\out_city_compile_r643 -GameDir D:\L4D2_Work\_r643_work\final_game_city -Compile -Weather auto -TimeOfDay auto`
  - metro：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File shadow_repo\tool\build_type_campaign.ps1 -Type metro -Name metro -Center 22.8170,108.3665 -OutDir D:\L4D2_Work\_r643_work\out_metro_compile_r643 -GameDir D:\L4D2_Work\_r643_work\final_game_metro -Compile -Weather auto -TimeOfDay auto`
- 运行结果：
  - city：`_r643_work/logs/city_compile_r643.out.log` 00:21:57 → 00:27:52，共 **355 s**；stderr **0 B**；完成标记 `##PROG|100|三关战役完成（3/3）`；shadow 报告 `levels` 三关均 `OK`（进程自然结束，未单独落 exit 文件）。
  - metro：`_r643_work/logs/metro_compile_r643.out.log` 00:29:20 → 00:32:24，共 **184 s**；stderr **0 B**；完成标记 `##PROG|100|三关战役完成（3/3）`；包装进程落盘 `_r643_work/logs/metro.exit.txt = 0`；三关均 `OK`。
  - 两日志 FATAL / leaked / OUTSIDE THE MAP / Error: / Error / FAILED / missing material / 缺材质 扫描命中 **0**。metro 仍有 3 条既有 `[R458] 门面自检失败…已放行（-ElevatorFixLenient）` 告警（c1/c2/c3），与 R642 基线日志的 3 条完全同源，不是本轮新增错误。
  - 生成阶段 coord2map 自身仍提示“有 15 个（city）/ 28 个（metro c1）自定义材质没装进游戏”，这是生成器只同步少量 `tool/generated` 材质的既有行为；本轮部署器在编译前补齐闭包，使 `vbsp` 材质表完整，见第 5 节探针口径。

## 5. 编译前资产部署与齐套校验

`tool/deploy_compile_assets.mjs` 在每图编译前运行，逐文件写入后做 SHA256 复核；全部图 `missing_custom_total = 0`、`files_verified = files_planned`、目标文件存在且 hash 一致：

| 图 | VMF 材质引用总数 / 自制 VMT | 自制 VTF | 自制模型（引用/文件） | 自制脚本 | `.assets` 文件 | 计划文件 | 首次复制 / 已存在 | 校验 | 缺失 | 字节 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| city_c1 | 59 / 51 | 76 | 1 / 4 | 1 | 32 | 137 | 106 / 31 | 137 | 0 | 221,044,840 |
| city_c2 | 59 / 51 | 76 | 1 / 4 | 1 | 32 | 137 | 1 / 136 | 137 | 0 | 221,044,840 |
| city_c3 | 59 / 51 | 76 | 1 / 4 | 1 | 32 | 137 | 1 / 136 | 137 | 0 | 221,044,840 |
| metro_c1 | 50 / 30 | 39 | 0 / 0 | 1 | 5 | 74 | 70 / 4 | 74 | 0 | 56,284,123 |
| metro_c2 | 50 / 30 | 39 | 0 / 0 | 1 | 5 | 74 | 1 / 73 | 74 | 0 | 56,284,123 |
| metro_c3 | 50 / 30 | 39 | 0 / 0 | 1 | 5 | 74 | 1 / 73 | 74 | 0 | 56,284,123 |

- 逐文件来源复核（manifest 记录 hash 与该图 `.assets` 或仓库源文件一致）6 图全部通过（源 hash 错配=0）；目标存在率 100%。
- 跨关共享脚本 `scripts/vscripts/urban_random.nut` 按关内容不同：部署器在 c1/c2/c3 编译前分别写入对应关版本并各自校验通过，后一关编译前覆盖前一关同名脚本属于预期；因此在全部三关跑完后回查目标，city c1/c2 与 metro c1/c2 的该脚本 hash 已被 c3 版本替代（共 4 条记为 `target_superseded_by_later_stage`，均已核对与 c3 manifest hash 一致），其余 6 图全部文件与最终 manifest 仍逐字节一致；`target_hash_mismatch_total = 0`。
- 负向测试：构造仅引用 `coord2map/r643_missing_material` 的 VMF 与空 `.assets`，部署器返回 exit 1、manifest `ok=false`、`missing_custom_total=1`（`_r643_work/negative_missing_test.json`），证明缺件会硬失败而非放行。
- 保护条件真值表（按构建脚本同式复算，见 `_r643_work/guard_condition_check.json`）：默认真实游戏 + `-Compile` 未加 `-DeployAssets` → `active=false, skipped=true`；加 `-DeployAssets` → `active=true`；非默认隔离目标 + `-Compile` → `active=true`；未编译/复用模式 → `active=false`。本轮实跑 shadow 报告记录 `deploy_assets_requested=false`（未传显式 `-DeployAssets`）、`asset_deploy_active=true`、`asset_deploy_skipped_real_game=false`，与隔离目标自动启用口径一致。

## 6. 六图 VMF / BSP / vbsp 口径比对

正式 VMF 基线沿用 R633/R635 终版；BSP 基线为 R642 `-Compile` 同图产物（`_r642_work/out_city_compile_r642b/city_cN.bsp`、`_r642_work/out_metro_compile_r642c/metro_cN.bsp`）。另用 R642 原 `compilegame` 与 R643 部署后 `final_game_*` 分别对六图终版 VMF 重跑 `vbsp` 探针（`_r643_work/vbsp_probe_r642`、`_r643_work/vbsp_probe_r643`），逐图比对材质缩减行与 pre-vrad BSP 体积。

### 6.1 六图总表

| 图 | VMF 字节 / SHA256 前缀 | VMF 对正式 | BSP 字节（R643 = R642） | R643 BSP SHA256 前缀 | 逐 lump 一致（对 R642） | vbsp texinfo 缩减（R643 = R642） | pre-vrad BSP 字节 |
|---|---:|---|---:|---|---:|---|---:|
| city_c1 | 11,118,622 / `5C30B9F1551AF5C1` | 逐字节一致 | 46,020,788 | `E4D2C0660D4F6041` | 62/64 | 1859 → 1060 | 8,193,688 |
| city_c2 | 10,460,543 / `88759C114CB72104` | 逐字节一致 | 42,393,336 | `E58D0C5E27FBF00E` | 62/64 | 1830 → 1021 | 7,832,600 |
| city_c3 | 12,327,880 / `619B277CFF477539` | 逐字节一致 | 34,484,016 | `FD76950E24F8269B` | 62/64 | 1784 → 983 | 7,511,756 |
| metro_c1 | 4,917,493 / `0027984BF22705B0` | 逐字节一致 | 14,630,944 | `0018F355CC243332` | 61/64 | 316 → 267 | 4,104,996 |
| metro_c2 | 4,863,542 / `0513E478AAE6F39F` | 逐字节一致 | 14,780,980 | `6E74EB1979137749` | 61/64 | 316 → 267 | 4,101,972 |
| metro_c3 | 4,942,699 / `0F833F624D7403DA` | 逐字节一致 | 14,847,068 | `9F52027510766B63` | 61/64 | 313 → 264 | 4,095,848 |

- texdata 缩减也 6/6 与 R642 探针逐行一致：city c1 `182→147 (7590→6208 B)`、c2 `181→147 (7547→6214 B)`、c3 `176→144 (7248→6010 B)`；metro c1/c2/c3 均 `54→48 (1435→1229 B)`。vbsp 探针 12 次全部 exit 0，pre-vrad BSP 大小 6/6 与 R642 一致（`vbsp_probe_match.texinfos_equal=6/6`、`vbsp_probe_bsp_size_equal=6/6`）。
- 逐 lump 差异与 R642 相同，仅 vbsp 非确定性块：city 为 29 PHYSICS、35 GAME_LUMP；metro 为 29 PHYSICS、35 GAME_LUMP、40 PAKFILE（差异字节数因非确定性每次不同，长度全部一致）。其余 lump 全部逐字节一致，包括 `0 ENTITIES`、`2 TEXDATA`、`4 VISIBILITY`、`6 TEXINFO`、`7 FACES`、`8 LIGHTING`、`10 LEAFS`、`15 WORLDLIGHTS`、`30 VISIBILITY_HDR`、`53 LIGHTING_HDR`、`58 FACES_HDR`；说明几何、实体、材质表、PVS 与 LDR/HDR 光照均与 R642 基线一致。
- 完整 SHA256、逐 lump 字节差与探针日志路径见 `_r643_work/r643_verify.json` 与统计附件。

### 6.2 对 R642 报告第 44 行的口径修正

- R642 报告曾写“原隔离目录缺 92 个真实游戏 loose VMT 导致 vbsp 材质表缩减”。本轮干净 compilegame 实验证明：**仓库自制资产（306 个 materials 文件中被引用的闭包）+ 本轮 `.assets` 已足够**，city/metro 六图 vbsp 的材质缩减行与 pre-vrad BSP 体积均与 R642 带 1088 个真实游戏 loose 文件的环境逐字节口径一致；那 92 个仅存在于真实游戏 loose 的历史 coord2map VMT 不是正式六图编译必需。
- R642 首次 city 探针失败同时存在 DEM 缺瓦片导致 VMF 变为 11,166,001 B（Reduced 1633→931）的独立问题；R642 已修复 DEM 硬失败，本轮影子仓库沿用两张同哈希瓦片缓存，六图 VMF 均与正式逐字节一致。历史 R642 报告与统计不修改，保留原始记录，以本报告修正为准。

## 7. 真实游戏保护与安全核验

- 真实游戏快照（`_r643_work/real_game_snapshot_before.txt` / `_r643_work/real_game_snapshot_after.txt`）：跑前跑后各 **84,441** 条（相对路径 + 字节数 + LastWriteTimeUtc ticks），SHA256 均为 `21B51DB50869E2074F8D2D9C28B7E78FCB497409CCB7B4EC9FB3F3FD1A56B41D`，新增 / 删除 / 变化 = **0 / 0 / 0**。
- 本轮所有 `-Compile` 与 vbsp 探针均指向 `_r643_work/final_game_city` 或 `final_game_metro`；未对默认真实游戏目录执行 `-DeployAssets` 或 `-Compile`；未启动游戏、未改动 Steam 目录；结束检查无 vbsp/vvis/vrad/game 残留进程。
- 部署器只写目标 `left4dead2` 内的白名单相对路径，拒绝路径穿越；输出报告未含用户名路径/密钥等隐私信息（提交前全量复扫）。

## 8. 验证来源与提交信息

- 综合探针：`_r643_work/verify_r643.mjs` → `_r643_work/r643_verify.json`（`counts`: vmf_identical=6、bsp_size_identical_to_r642=6、city_lump_ge_62=3、metro_lump_ge_61=3、asset_missing_total=0、asset_target_hash_mismatch_total=0、vbsp_probe_texinfo_equal=6、vbsp_probe_bsp_size_equal=6、real_game_snapshot_changed=0、asset_source_hash_mismatch_total=0、asset_superseded_shared_files=4）。
- 原始日志与输出：`_r643_work/logs/city_compile_r643.out.log`（37,393 B）、`metro_compile_r643.out.log`（29,783 B）、`out_city_compile_r643/`、`out_metro_compile_r643/`、`vbsp_probe_r643/`、`vbsp_probe_r642/`、`shadow_repo/reports/r148_campaign_{city,metro}.json`。
- 统计附件：`reports/r643_clean_gamedir_asset_deploy_stats.json`（由 `_r643_work/make_r643_stats.mjs` 从 `r643_verify.json` 生成，不手抄数字）。
- 本轮提交文件：`tool/build_type_campaign.ps1`、`tool/deploy_compile_assets.mjs`、`reports/r643_clean_gamedir_asset_deploy.md`、`reports/r643_clean_gamedir_asset_deploy_stats.json`；既有未跟踪 `reports/r148_campaign_{bridge,island,maze,wheat}.json` 不纳入提交。按 2026-12-26 授权本地提交并推送 `origin/main`（推送前隐私复扫）。

## 9. 已知边界与下一步

1. 本轮干净 GameDir 实跑覆盖 highrise/city 与 metro 六图（队列 R643 验收范围）；`-Compile` 的 island/wheat 非延迟分支仍把 `--compile` 交给 coord2map 在生成器内部编译，发生在 `Invoke-StageCompileCached` 部署钩子之前，本轮未对这两类做干净 GameDir 编译验收；若后续要求全类型洁净构建，应把这两类也改为延迟统一编译或在生成前预部署仓库闭包。
2. 部署闭包按 VMF 实际引用与 `.assets` 计算（city 每图 137 文件、metro 每图 74 文件），不会复制仓库中未被六图引用的材质；若新增 VMT 引用新的非官方命名空间贴图，需在部署器命名空间规则中登记，否则可能被当作官方 VPK 资产跳过——当前六图缺件=0 已验证。
3. `urban_random.nut` 为按关不同的同名脚本，多关共用同一 GameDir 时以后一关为准；逐关编译前部署器都会覆盖并校验，单关隔离编译不受影响。