# R642 控制台默认单类入口与隔离 GameDir 编译一致性

- 轮次时间：2026-12-26 23:57:37 ～ 2026-12-27 00:03:29（+08:00）
- 结论：**PASS（6/6 VMF 逐字节一致；6/6 BSP 大小与正式基线一致；城市 62/64、metro 61/64 lump 逐字节一致；真实游戏零改动）**
- 统计附件：`reports/r642_console_default_compile_parity_stats.json`（含完整 SHA256、逐 lump 差异、原始证据路径）

## 1. 口径区分

- **用户要求 / 既定约束**：控制台默认入口/默认参数产出的 VMF/BSP 与已验收正式交付口径一致；质量优先；所有代码带中文注释；只在本机 Windows 执行；依据 QUEUE 顶部 2026-12-26 最新授权，本轮本地提交并推送 GitHub（推送前隐私复扫）。
- **主代理裁定**：metro 与 highrise 一样走「VMF-only 生成 → cubemap/切洞/门面/归一 → 统一编译」延迟编译；DEM 瓦片缺失或采样缺失必须硬失败而不是静默按 0m 生成；隔离 `compilegame` 只读补齐真实游戏松散材质以对齐正式编译环境；收尾按最新授权本地提交并 push。
- **子代理建议**：本轮未派子代理。

## 2. 本轮改动

1. `tool/build_type_campaign.ps1`
   - `$DeferCompile = ($Type -eq 'highrise' -or $Type -eq 'metro')`：metro 不再把 `--compile --light` 交给 coord2map，避免其内部编译前清理改写 VMF 且编译早于后处理。
   - `Invoke-BspCompile` 日志改为中性文案「按最终 VMF 执行编译（延迟编译或后置改动）」「编译完成」。
   - 新增 `Assert-BspLightingReady`：按 L4D2 BSP v21 头部（lump 表偏移 12 起、每项 16B）读取 lump 8 `LIGHTING` 与 lump 53 `LIGHTING_HDR` 长度，任一为 0 即抛错。
   - vvis/vrad 可执行文件缺失或非零退出码一律抛错并带最后一行诊断（vrad `-fast -LDR` 与回退 `-fast -both` 均已检查）。
2. `tool/lib/dem.mjs`
   - `ensureTile` 下载失败重试 3 次（500/1000ms 退避，超时下限 15s），校验 HTTP 200、PNG 签名与长度 >100 B，失败打印含 URL 与最后错误的告警并返回 `null`。
3. `tool/lib/terrain.mjs`
   - `prefetchRect` 只要 `failed > 0` 即抛错；采样阶段 `okCount < nx*ny` 也抛错，禁止把缺失瓦片/采样点当 0m。
4. `tool/coord2map.mjs`
   - DEM 地形构建异常时，非 `random` 地形源直接重新抛出错误，禁止静默退回平地；仅程序化地形源保留软回退。

## 3. GUI 默认命令行取证

取证工具：`_r642_work/gui_default_harness.cs`（引用 `BuildLauncher.cs`、`Catalog.cs` 编译运行），输出 `_r642_work/gui_default_commands.json`。

- `MainForm` 默认：`_txtExe = powershell.exe`、类型 `island`、中心 `22.8170,108.3665`、单类半径 `0`（不传 `-Radius`）、`Compile` 勾选 `true`、天气 `auto`、时段 `auto`。
- `BuildLauncher.BuildCommand` 返回 `pwsh`，MainForm 实际覆盖为 `powershell.exe`。
- 六类默认命令（除 `-Type`/`-Name` 外完全一致，OutDir/GameDir 默认为空不传）：
  - `powershell.exe -NoProfile -File D:\L4D2_Work\repo\tool\build_type_campaign.ps1 -Type island -Name island -Center 22.8170,108.3665 -Compile -Weather auto -TimeOfDay auto`
  - `powershell.exe -NoProfile -File D:\L4D2_Work\repo\tool\build_type_campaign.ps1 -Type wheat -Name wheat -Center 22.8170,108.3665 -Compile -Weather auto -TimeOfDay auto`
  - `powershell.exe -NoProfile -File D:\L4D2_Work\repo\tool\build_type_campaign.ps1 -Type maze -Name maze -Center 22.8170,108.3665 -Compile -Weather auto -TimeOfDay auto`
  - `powershell.exe -NoProfile -File D:\L4D2_Work\repo\tool\build_type_campaign.ps1 -Type highrise -Name city -Center 22.8170,108.3665 -Compile -Weather auto -TimeOfDay auto`
  - `powershell.exe -NoProfile -File D:\L4D2_Work\repo\tool\build_type_campaign.ps1 -Type metro -Name metro -Center 22.8170,108.3665 -Compile -Weather auto -TimeOfDay auto`
  - `powershell.exe -NoProfile -File D:\L4D2_Work\repo\tool\build_type_campaign.ps1 -Type bridge -Name bridge -Center 22.8170,108.3665 -Compile -Weather auto -TimeOfDay auto`

## 4. 隔离环境与探针

- `shadow_repo`：由 `git archive HEAD 75a64901a7e6212aaa49723048d73d37024bdeb7` 解出（668 文件，不含 `tool/generated`），再同步本轮 4 个已改代码文件；生成过程写入的影子仓库缓存/报告不污染真实 repo。
- `compilegame`：82 个官方 VPK 硬链接 + 59 个编译器文件；从真实游戏**只读**复制根 `gameinfo.txt`、`left4dead2` 根 `gameinfo.txt/lights.rad/detail.vbsp/steam.inf` 以及松散 `materials/models/scripts`。补齐后非 VPK 松散文件 1,088 个、`materials/coord2map` VMT 216 个（仓库自制为 124 个，原隔离目录缺 92 个真实游戏 loose VMT 导致 vbsp 材质表缩减）。
- 探针命令（为隔离测试额外传 `-OutDir`/`-GameDir`，其余参数与 GUI 默认同口径；以下相对路径以 `D:\L4D2_Work` 为根）：
  - city：`build_type_campaign.ps1 -Type highrise -Name city -Center 22.8170,108.3665 -OutDir _r642_work/out_city_compile_r642b -GameDir _r642_work/compilegame -Compile -Weather auto -TimeOfDay auto`
  - metro：`build_type_campaign.ps1 -Type metro -Name metro -Center 22.8170,108.3665 -OutDir _r642_work/out_metro_compile_r642c -GameDir _r642_work/compilegame -Compile -Weather auto -TimeOfDay auto`

### 4.1 DEM 缺瓦片事故与修复

- 首次 city 隔离探针时影子仓库无 DEM 缓存，瓦片 `15_26247_14250.png` 瞬时下载失败被旧逻辑按 0m 使用，`city_c1.vmf` 变为 11,166,001 B（SHA256 前缀 `67FB6476AEE441FD`，高程范围 0.0～89.1 m，地形基准 3353），与正式 11,118,622 B（`5C30B9F1551AF5C1`，高程 74.5～89.1 m，基准 420）不一致。
- 修复后影子仓库缓存两张瓦片与真实 repo 缓存 SHA256 逐一相同（`15_26247_14249.png` 68,929 B、`15_26247_14250.png` 71,256 B），city 复跑 VMF 与正式逐字节一致。
- 单测 `_r642_work/test_terrain_fail.mjs`：`tile_fail_throw=true`、`sample_fail_throw=true`（exit 0），证明缺失瓦片/采样点会硬失败而不是补 0。

### 4.2 运行耗时与日志

- city：`probe_city_compile_r642b.log` 创建 23:57:37 → 收尾 00:03:29，共 **352 s**；stderr 0 B；完成标记 `##PROG|100|三关战役完成（3/3）`；c1/c2/c3 BSP 写出时刻 00:00:09 / 00:01:52 / 00:03:29。
- metro：`probe_metro_compile_r642c.log` 创建 23:47:07 → 收尾 23:50:10，共 **183 s**；stderr 0 B；完成标记 `##PROG|100|三关战役完成（3/3）`。
- 两日志 FATAL / leaked / OUTSIDE THE MAP / Error: 扫描命中 **0**；city c1/c2/c3 与 metro c1/c2/c3 均打印 `vbsp OK` 与 `光照块校验 OK`（city LDR/HDR 15,129,108 / 14,062,816 / 11,357,068 B；metro 2,213,708 / 2,237,784 / 2,291,028 B，均为 LDR=HDR）。
- highrise 延迟编译证据：`probe_city_compile_r642b.log` 第 105 行 `完成（仅生成 VMF）` → 第 154 行 `按最终 VMF 执行编译（延迟编译或后置改动）：city_c1` → 第 155 行 `vbsp OK BSP = 8,193,688 B` → 第 191 行光照块校验 OK；c2/c3 同路径（第 345–382、535–572 行）。

## 5. 六图比对结果

正式基线：city 对比 R633 `city_cN.prebake.bsp`（`-Compile` 编译阶段产物；最终烘焙态为 65,865,496 / 62,238,316 / 54,329,000 B，不在本轮 `-Compile` 范围）；metro c1/c2 对比 `_r633_work/metro/metro_cN.bsp`，c3 对比 `_r635_work/metro/metro_c3.bsp`。metro `dictfix/bsp` 16 MB 为最终门禁前处理版本，不作为本轮编译阶段基线。

| 图 | VMF 字节 / SHA256 前缀 | VMF 对正式 | BSP 字节（本轮=正式） | BSP SHA256 前缀（本轮 / 正式） | 逐 lump 一致 |
|---|---:|---|---:|---|---:|
| city_c1 | 11,118,622 / `5C30B9F1551AF5C1` | 逐字节一致 | 46,020,788 | `8CCFE1C60850017E` / `5F1C936B6B87194F` | 62/64 |
| city_c2 | 10,460,543 / `88759C114CB72104` | 逐字节一致 | 42,393,336 | `0F14D5AAE1794295` / `0F9DBFFD5BAFD50C` | 62/64 |
| city_c3 | 12,327,880 / `619B277CFF477539` | 逐字节一致 | 34,484,016 | `DC1B787F68A6E573` / `2C9623E5FCAF148D` | 62/64 |
| metro_c1 | 4,917,493 / `0027984BF22705B0` | 逐字节一致 | 14,630,944 | `538F0C6EE8595F79` / `3EBA21D4386E2A7F` | 61/64 |
| metro_c2 | 4,863,542 / `0513E478AAE6F39F` | 逐字节一致 | 14,780,980 | `FADCDC541984CFE3` / `97A956BC51ACAFB0` | 61/64 |
| metro_c3 | 4,942,699 / `0F833F624D7403DA` | 逐字节一致 | 14,847,068 | `8F15D89E693D4613` / `762A0F467C43AD03` | 61/64 |

### 5.1 差异 lump（仅 vbsp 非确定性块）

| 图 | 差异 lump：编号 名称 长度 / 差异字节数 |
|---|---|
| city_c1 | 29 PHYSICS 1,480,079 / 66,168；35 GAME_LUMP 78,632 / 2,516 |
| city_c2 | 29 PHYSICS 1,442,556 / 89,068；35 GAME_LUMP 64,796 / 4,086 |
| city_c3 | 29 PHYSICS 1,613,463 / 66,250；35 GAME_LUMP 70,998 / 1,452 |
| metro_c1 | 29 PHYSICS 730,563 / 37,821；35 GAME_LUMP 2,694 / 24；40 PAKFILE 174,780 / 5,464 |
| metro_c2 | 29 PHYSICS 722,739 / 37,646；35 GAME_LUMP 2,690 / 147；40 PAKFILE 174,780 / 970 |
| metro_c3 | 29 PHYSICS 732,347 / 26,251；35 GAME_LUMP 3,074 / 120；40 PAKFILE 174,780 / 5,786 |

- 六图其余 lump 全部逐字节一致，包括 `0 ENTITIES`、`4 VISIBILITY`、`7 FACES`、`8 LIGHTING`、`10 LEAFS`、`15 WORLDLIGHTS`、`30 VISIBILITY_HDR`、`53 LIGHTING_HDR`、`58 FACES_HDR` 及 `6 TEXINFO` 等；说明几何、实体、材质表、可见性 PVS、LDR/HDR 光照均与正式口径一致，差异只在 vbsp 物理碰撞/HDR cubemap 等非确定性字节。
- 验证脚本与原始结果：`_r642_work/verify_r642.mjs`、`_r642_work/r642_verify.json`；完整哈希与差异在统计 JSON。

## 6. 安全与仓库证据

- 真实游戏快照前后对比：各 84,441 条，新增/删除/变化 = **0 / 0 / 0**（`_r642_work/real_game_snapshot_before.txt`、`_r642_work/real_game_snapshot_after.txt`）；本轮未启动游戏、未改动 Steam 目录。
- 输出资产计数：city c1/c2/c3 `.assets` 各 32 文件；metro c1/c2/c3 `.assets` 各 5 文件。
- 本轮提交仅包含 4 个代码文件与本报告/统计 JSON；既有未跟踪 `reports/r148_campaign_{bridge,island,maze,wheat}.json` 不属于本轮，不纳入提交。按 QUEUE 顶部 2026-12-26 最新授权完成本地提交与 GitHub 推送，推送前对改动文件做隐私复扫。

## 7. 已知边界与下一步

1. 隔离 `compilegame` 需镜像真实游戏松散材质/模型/脚本（本轮补齐 1,088 个非 VPK 松散文件）；干净便携 GameDir 的资产自动部署留作队列 R643。
2. 城市 `-Compile` 依赖 DEM 缓存或联网瓦片；真实 repo 的 `tool/.cache/dem` 已有默认中心两张瓦片，影子测试已复制同哈希缓存。离线且无缓存时新逻辑会明确报错，不再静默产出错误地图（后续可将默认中心瓦片纳入可离线分发方案）。
3. BSP 字节哈希不完全相同属于 vbsp 非确定性；判定口径为大小一致 + 关键 lump 逐字节一致。
4. R642 只验证 `-Compile` 编译阶段；city 后续 cubemap 烘焙与 metro dictfix 终门禁打包仍是正式交付链后续步骤。