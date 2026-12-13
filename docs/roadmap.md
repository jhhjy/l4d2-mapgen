# R506 长路线定版（2026-12-11 00:10，Get-Date 实取）

## 主线

从「能批量生成 15 张图」升级为「一条命令可复现、可玩、可看、可交付」。
判据只有一条：别人 clone 仓库，一条命令重建 15 图，双端哈希对得上，进游戏不黑不卡。

## 四段路（按依赖排序，不按喜好排序）

### P1 可复现（前置，1–2 天）
- A1 ✅（R506 已完成）统一 ID 分配器：把 `vmf.mjs` 及各注入脚本各自从 1 发号，改成全局自增 id 源。
  判据：任意产物 VMF 的 `"id"` 唯一率 100%；`vmf_renumber_ids.mjs` 跑一遍 Δ0 字节。
- A2 ✅（R506 已完成）图名稳定化：构建产物名去掉批次后缀，改由 manifest 记录批次。
  判据：同一逻辑图两次构建产物名一致；NAV 复用命中率 100%（现在带后缀必落空）。
- A3 🔶（R506 已完成 BSP 侧）15 图冷构建：`build_type_campaign.ps1` 逐类型三关编译，`tool/scan_artifacts.mjs` + `tool/merge_build_manifests.mjs` 出总账。
  现状：15/15 出 BSP、15/15 VMF id 唯一率 100%（`--check` 逐张验证）；geometry 哈希已入总账；NAV 0/15，等用户在场跑 navgen 再补。
  判据：两次冷构建 `bsp_geometry_sha256` 同哈希率 ≥ 90%（口径见 `tool/bsp_geometry_hash.mjs`：L4D2 lump 表从偏移 12 起，排除光照/PVS/pakfile/PHYSCOLLIDE/GAME_LUMP）。maze 三关已实测 3/3 一致。
- A4 九图 NAV 体检：island×3、metro×3、skyscraper×3 走 `-TroubleOnly`（48.9 s/张）。
  判据：主连通块 ≥ 95%，块数 >8 只报警。

### P2 可玩（2–3 天）
- B1 G-05 cruise 顶层孤岛收口（主块 ≥95%，块数 ≤8）。
- B2 G-06 竖向落差闸门（上行 >75 = 0，全 15 图）。
- B3 G-09 navgen 副作用清零（loose BSP 数量不变、无 .nav01、.navhold 不留）。
- B4 ✅（R506 已完成）V-05 maze c2/c3 `prop_dynamic` → `prop_static`：c2 转 85 个、c3 转 68 个，BSP 15,545,056→15,502,428 / 21,210,112→21,204,720 字节，vbsp 零新拒收。
- B5 BOT 走通 15/15（出生点→终点，换关可用）。

### P3 好看（3–4 天）
- C1 V-01 3D 天空盒：15 图实测 `sky_camera` 全为 0（原先记成 20 关，实测口径见 `reports/r506_p3_audit.md`）。
- C2 V-02 补 `env_sun`：实测缺太阳的是 maze 三关 + highrise c3 + island c3（共 5 关），其余 10 关已有 1 个 env_sun。
- C3 V-04 地形参数体系（只抄 HammeRR 42 个地形工具的参数，不抄实现）。
- C4 V-03 maze 三关夜雾（游戏内 `point_viewcontrol` 验收，不用 HammeRR 雾预览）。

### P4 交付（2 天）
- D1 桌面控制台四键：构建 / 预览（HammeRR 相机 JSON）/ 体检 / 发布。
- D2 仓库脱敏（738 个含本机绝对路径的文件）+ README + 转公开。

## 下一步立即开工

A1 + A2 同一批：统一 id 分配器 + 图名稳定化。
理由：A3 的双哈希表和 A4/B* 的 NAV 复用都压在这两项上；不做，后面每轮都要手工兜底。

## 与旧队列的关系

G-01（cruise 海面）判据③待用户拍板，暂挂；G-10 已闭环，转 A2 的复用验收。
V-01..V-05 全部并入 P2/P3，不再单独插队。


## R507 构建提速（2026-12-11）

### 已落地
- **vrad 单遍 LDR + HDR 块补齐**：15 张现役图的 `LIGHTING` 与 `LIGHTING_HDR` 逐字节相同，
  `-fast -both` 等于同一份光照算两遍。改为 `-fast -LDR` 后调用
  `tool/bsp_ldr_to_hdr.mjs --ensure` 补齐五个 HDR 块；若某图 HDR 真有独立数据（严格块非空且不同），
  自动回退 `-fast -both`。实现见 `tool/build_type_campaign.ps1`、`tool/coord2map.mjs`、
  `tool/gen_skyisle.mjs`、`tool/build_stage_compile.ps1`。
- **实测质量**：fresh vbsp+vvis+vrad(-LDR)+补齐 与 原 `-both` 产物比对，
  highrise c1 / island c3 / maze c1 的 LDR、HDR、FACES、WORLDLIGHTS、环境光块全部逐字节相同，
  BSP 总字节数也相同（高 27,205,564 / 海岛 16,588,168 / 迷宫 14,622,344）。
- **实测耗时**：vrad 单关耗时约减半（高楼 c1 56→30 秒，海岛 c3 48 秒）；highrise 三关
  vbsp 15.8 s + vvis 155.6 s + vrad 85.8 s = 257.2 s，原端到端约 355 s，约 1.38 倍。
- **阶段并行器** `tool/build_stage_compile.ps1`：默认 `-VisJobs 1`。实测 vvis 自己吃满 20 线程，
  三关并发 3 时每关从 57 秒涨到 118–143 秒，几乎不省墙钟；保留该参数只给少核/小图场景用。

### 已否定
- **减少反弹次数不提速**：`-bounce 5`、`-bounce 1` 与默认（能量阈值停在 10 次）实测都是 56 秒，
  说明 vrad 的耗时在直接光/最终采样，不在高阶反弹；不要接 `-bounce` 进链。
- **vvis 并发**：三关并发把单关 vvis 拖到 118–143 秒，没有收益。

### 质量闸门
任何改 vrad 参数的提速都必须过：LDR/HDR 五个块逐字节相同；否则回退 `-both`。

## R507b VVIS++ 实验（2026-12-11）

- VVIS++（Tools++ 2026-10-26）支持 L4D2，`-fast` 在 highrise c1 把 vvis 从 43.2 s 降到 0.8 s，
  高楼三关 vvis 155.6 s → 3.1 s，三关总构建 257.2 s → 104.6 s（2.46×）。
- 但 VVIS++ 输出不是逐字节等价：maze c1 上 VVIS++ 全量相对 stock 全量漏 73 个 PVS 簇（FAIL）；
  VVIS++ `-fast` 漏 0 簇，是 stock 全量的保守超集（PASS）。
- 因此只做成可选 `-VisPP`：`build_stage_compile.ps1`、`build_type_campaign.ps1`、`coord2map.mjs`、
  `gen_skyisle.mjs` 支持；默认仍用 Valve vvis。质量闸门 `tool/bsp_vis_compare.py`。
- 高楼 stock 全量基线 20+ 分钟未跑完，高楼质量闸门仍缺；未过闸前不得把 `-VisPP` 设为默认。

## R508 收口（2026-12-11）：metro c2 崩溃定案 + A3 通过

- **metro c2 的 vbsp 崩溃不是 VMF 坏了**：同一份 VMF 连跑三次，崩两次成功一次；`-threads 1` 也崩（说明不是线程竞争）。切洞前后两版 VMF（3,627,634 / 3,627,515 B）都崩在 2.4 s 的同一处。全量刷体审计（1,949 个 solid）无退化几何。→ 32 位 vbsp 在堆压力下随机崩。
- **处置**：`tool/build_stage_compile.ps1` 的 vbsp 阶段加 `-VbspRetries`（默认 3），只对 0xC0000005 重试，其它非 0 立即抛错；报告新增 `vbsp_tries`。
- **A3 达成**：15 图各冷构建两遍，几何哈希 **15/15 一致（100%）**，两遍 BSP 字节数 15/15 相同；整文件 SHA 0/15 相同（PAKFILE 时间戳）。总墙钟第一遍 728.8 s、第二遍 724.3 s（平均 48.5 s/关）。
- **VVIS++ 同源闸门**（同一份 vbsp 产物分两份跑 stock / vvis++ 的 `-fast`）：maze_c1 漏簇 0（PASS，PVS/PAS 完全等价，0.44 → 0.17 s）；highrise_c1 漏簇 3,553/3,769（FAIL）。→ `-VisPP` 保持默认关闭，且禁止用于高层图。
- **坑**：拿已过 vrad 的 BSP 再跑 vvis 会被 `ValidateLump: old version for lump 58` 拒掉，vvis A/B 必须从 vbsp 新产物出发。
- 报告：`reports\r508_a3_double.md`；数据：`D:\L4D2_Work\_r508\a3_double_build.json`。

## R509（2026-12-11）：构建管线提速——按 VMF 哈希跳过阶段

- `tool/build_stage_compile.ps1` 新增 `-SkipUnchanged`（默认关）：vbsp/vis/vrad 三个阶段各自写 `<bsp>.<stage>.vmfsha` 边车，VMF 指纹不变且产物在就跳过该阶段。
- 实测（maze_c1 + highrise_c1）：首编 93.1 s → 原样再跑 **0.14 s**（六段全跳过）；改 VMF 一个字节后单图 15.65 s 全链重编。
- 边界：只认 VMF 字节，不认 `.assets`（改材质需删边车）；默认关闭，不改默认行为。
- 报告：`reports\r509_build_cache.md`。

## R510 收口（2026-12-11）：构建管线提速——类型级缓存接进 15 图入口

- 定案：生成器带随机抽签，重跑必出新图，所以只按 VMF 指纹缓存对「每天重跑」无效；稳定输入是「源码树 + 参数」。
- `build_all_15maps.ps1` 新增类型级缓存：输入指纹（tool/+lib 源码清单哈希）| 类型 | 图名 | 半径 | NAV 开关，命中且三关产物齐 → 整类跳过（不生成不编译不打包）；成功才写 `.buildcache\<type>.json`。
- `build_type_campaign.ps1` 新增 `-SkipUnchanged`：三分支统一 `Invoke-StageCompileCached`（三阶段边车 + `<map>.assets` 清单指纹 + vbsp 0xC0000005 重试）；缓存模式下生成器不内编，编译放到后置步骤之后。
- 实测：15 图首轮 796 s（island 122 / wheat 231 / maze 46 / highrise 278 / metro 118），原样复跑 1.01 s（5/5 类、15/15 图命中）；编译日志 leak/Error/FATAL = 0/0/0；默认路径 45.8 s 真编译、0 边车、无缓存目录 → 默认行为未变。
- 配套：`-SkipUnchanged` 自动带 `-Force`；新增 `-ElevatorFixLenient`、`-ManifestPath`（试验批次不再覆盖现役产物清单）。
- 报告：`reports\r510_pipeline_cache.md`。未推进：NAV 仍 0/15、`-NavReuse` 未透传、G-06 电梯门面未解。

## R511 收口（2026-12-11）：HDR 版本字定案——R507 之后的 15 图其实进不了游戏

- 事故：A4 navgen 第一张图就 `Host_Error: Invalid worldlight lump version!`。根因是 R507 的 LDR→HDR 补齐把 LDR 的 lump 版本字（表 off+12 的 fourCC）照搬进 HDR 槽：51 应 0 实 1、53 应 1 实 2、54 应 1 实 0、55 应 1 实 0、58 应 0 实 1、57 应 1 实 0。
- 修复：`bsp_ldr_to_hdr.mjs` 增 `HDR_FOURCC`/`EMPTY_FOURCC`，`--check` 报 `header_ok`，`--ensure` 幂等判据纳入版本字（可只修头、字节数不变：island_c1 前后均 15,309,148 B）。
- 验收：A/B 加载对照（R510 maze_c1 = Host_Error/7.2 s；R511 maze_c1 = loaded/16.9 s）；15/15 版本字合格；15 图重建 13 分 21 秒、编译日志 leak/Error/FATAL=0；load smoke 14/15 可加载。现役清单改指 `D:\L4D2_Work\_r511\build`（batch 20261211-060032）。
- 例外：metro_c3 新布局报 `missing stringtable dictionary`（R510 同图只修版本字可加载）→ 单独立案。
- NAV 仍 0/15：`CFG_EXEC_SEEN=True` 但 `SENDINPUT_EVENTS=0`、`KEY_ECHO_SEEN=False`（SendInput 与 keybd_event 双通道），命令行 `+nav_generate` 也无效 → 需用户在场解锁桌面后重跑，编排器 `tool/r511_navgen_batch.ps1` 已就位。
- 报告：`reports/r511_hdr_version_fix.md`。

## R511 收口补记（2026-12-11 07:20）

- 定版改为干净重建 `D:\L4D2_Work\_r511\build_final`（batch 20261211-064207）：15/15 BSP、15/15 版本字合格、15/15 加载冒烟通过、0 Host_Error、编译日志 leak/Error/FATAL 全 0。证据：`_r511\build_final.log`、`_r511\build_final_resume.log`、`_r511\load_smoke.jsonl`、`reports\build_manifest.json`。
- `all15_metro_c3` 的 stringtable 字典报错随「混合批」一起消失，撤回单列立案；「14/15」数字作废。
- 未动：NAV 0/15、-NavReuse 透传、G-06 metro_c2 电梯门面。

## R512 收口（2026-12-11）
- 夹具命令加 sv_pausable 0：暂停冻结消失，CPU 匀速推进。
- 报告 reports/r512_nav_breakthrough.md；新增 NAV 补头工具与批量编排。
- 未产出 NAV；下一轮做 host_framerate 版 60 分钟长跑。

## R513 收口（2026-12-11）
- NAV 生成首次走完采样与建面，停在 custom analysis 0%；CPU 近零，判为停摆而非纯算力不足。
- 新增 -InjectCommand（命令参数化）与 -NavReuse 透传；报告 reports/r513_nav_custom_analysis.md。
- 下一轮：maze_c1 长跑结果判定，能出 NAV 即打通最小闭环。

## R513 补记（2026-12-11）
- 首个 NAV 落地：maze_c1 211,567 B、661 区域、主连通 100%（audit JSON 在 _r513\maze_c1）。
- 进图仍会因缺 stringtable dictionary 触发自动重生成；下一步固化字典后二次验证。

## R516 收口（2026-12-11）
- **maze_c2 一进图 Sys_Error 定案**：不是实体/NAV/dictionary，是 `bsp_ldr_to_hdr.mjs` 的 HDR 补齐重排 lump 后**没回填 lump35（game lump）内 prps/prpd 的绝对 fileofs**，引擎按旧偏移读到 lightmap 字节，静态道具模型名解析成空串 → `CModelLoader::FindModel: NULL name`。15/15 图当时全中招。
- 修复：`bsp_ldr_to_hdr.mjs` 新增 fixGameLumpOffsets；新增 `fix_bsp_gamelump_offsets.py --check/--apply`；15 图修好落在 `_r516\build_fixed`。
- **闸门已焊进构建**：`build_type_campaign.ps1` 在 `--ensure`/`-both` 后 `Assert-GameLumpOffsets` 直接抛错；`build_all_15maps.ps1` 每类逐张 `Test-GameLumpOffsets`，不过则退出码 4 且不写成功缓存。
- **判定工具改版**：`r516_loadsmoke2.ps1` 用窗口标题判崩溃（Sys_Error 不写 console.log，v1 会假 PASS）。校准：未修复 c2 在 21.2s 抓到 Engine Error 判 CRASH。
- 15 图冒烟：**15/15 OK_LOADED**（build_fixed，标题全程非 Engine Error）。
- NAV 覆盖 1/15 → **6/15**（maze c1/c2/c3 + wheat c1/c2/c3）：全部 `dict_miss=0`、`gen=0`、NAV 未被覆盖。maze 三关 100%/1 块；wheat 三关 98.96%/95.20%/97.11% 但连通块 15/31/25 超 r494 的 ≤8，列**质量待优化**（麦田碎岛），不阻塞闭环。
- 夹具格式两个坑：BSP 实体块不带 `entity` 关键字且必须拼在 `\0` 之前；outputs 是扁平键 + `\x1b` 分隔（写成 VMF 嵌套块会 `MapEntity_ParseAllEntities: found } when expecting {` 崩）。
- 报告 reports/r516_gamelump_rootcause_and_smoke15.md（旧 r516_c2_findmodel_null.md 已加结案标注，仅留作反面方法记录）。
- 下一轮：wheat 三关连通块收敛（nav 参数/几何修形）、island_c1 custom analysis 0% 根因、其余搁置清单 ①–⑥。
