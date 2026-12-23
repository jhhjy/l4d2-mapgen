# R610 env_cubemap / buildcubemaps 独立 spike 报告

- 日期：2026-12-23（自动巡航轮次，本机 Windows / LAPTOP-U7V51QTV）
- 范围：仅在 `D:\L4D2_Work\_r610_cubemap\` 独立测试副本上验证 city 玻璃/金属环境反射链路；**不改主线 VMF、生成器、正式 BSP、门禁阈值与实拍计划**。正式 `sgmb_city_c1.*`（40,981,668 B）与 `sgmb_metro_c3.*` 未触碰。
- 结论（主代理裁定）：**spike 成功**。`env_cubemap` 注入 → 全量编译 → 游戏内 `buildcubemaps` 烘焙 → 烘焙后 BSP/NAV → 12 机位实拍全链路打通；玻璃出现真实环境反射（玻璃内可见霓虹/店招/天空倒影），12/12 判废 0、过曝未回退。**但暂不直接并入主线**：石材/复合楼立面（`tower_clad`、`composite003/5/7` 等）因本身就带 `$envmap "env_cubemap"` + `$phong 1` 低指数，烘焙后出现明显砂砾状反射噪点/金色闪点，需先做材质分级调参（R611）再把 cubemap 烘焙纳入主线构建流水线。

## 1. 关键真因：`cubemapsize` 是幂指数而非像素值

- 初版注入误写 `"cubemapsize" "128"`（想表达 128px）。VBSP 原样写入 BSP cubemap lump 的 `size` 字节=128，srctools 按 `resolution = 1 << (size-1)` 算出 `170141183460469231731687303715884105728`（2^127）。引擎 `buildcubemaps` 进入后每面约 39.5s 才建下一个 `materialsrc\maps\<map>\c..._hdr*.pfm`，PFM 仅 37 字节且头为 `PF\n-2147483648 -2147483648\n-1.000000`，日志停在 `bounce: 1/1 sample: 1/16`，游戏主线程 100% 且 `Responding=False`，看似卡死。
- 对照实验（`D:\L4D2_Work\_r610_cubemap\min\`）：
  - `cmtest_min.vmf`（1 个 env_cubemap，`cubemapsize=8`）→ BSP 220,420 B，srctools `size=8, resolution=128`；游戏内按键烘焙约 1s 即完成，BSP 立刻变 2,857,988 B。
  - `cmtest_map.vmf` 放 5 个不同值 (0,1,2,3,4)，BSP lump `size` 字节分别 0,1,2,3,4，`resolution` 32,1,2,4,8。结合 VDC env_cubemap 文档值表：0=默认(32)、1=1×1、2=2×2、3=4×4、4=8×8、5=16、6=32、7=64、**8=128**、9=256、10=512。
- 修正：注入脚本改为 `"cubemapsize" "8"`，错尺寸产物移入 `archive_bad128\`（未删）。

## 2. 可行链路（可复现）

1. **注入**：以 `_r603_city_c1\gen\city_c1.vmf` 为源，注入 16 个 `env_cubemap`（cubemapsize=8、带 targetname），输出 `gen\city_c1_cmtest.vmf` 14,930,331 B。点位清单见 `cubemap_points.json`（主街/广场/南入口/四向立面/廊桥/大堂/高层环带 16 点）。仓库新增通用工具 `tool\r610_env_cubemaps.py`（`inject` 子命令自测输出与现有测试 VMF MD5 逐字节一致 `7351F5D1A3DCA60A9DF515EDC777BF30`）。
2. **编译**：`build.ps1` 全量编译成功：vbsp 约 11s / vvis `-fast` 约 14s / vrad `-both` 约 208s → `gen\city_c1_cmtest.bsp` **42,417,220 B**；审计 16 个 cubemap 全部 `size_byte=8, resolution=128`，实体 897，`env_cubemap` 实体 0（VBSP 已消费）。
3. **NAV 对齐**：`r512_nav_patch_bspsize.mjs` 按新 BSP 尺寸打补丁（old 40,981,668 → new 42,417,220，NAV 15,286,622 B）。
4. **游戏内烘焙**：不改 BSP 调度，用按键触发（`cfg\r610_keys.cfg`：F7 连通测试、F5 `exec r610_cubemap` 设 `mat_specular 0`/`building_cubemaps 1`、F6 `buildcubemaps`）；启动 `+exec r610_keys +map city_c1_cmtest +sv_cheats 1 +cl_drawhud 0 +r_drawviewmodel 0`，等 `Host_NewGame on map city_c1_cmtest` 与 `NextBot tickrate changed` 后发按键。日志 `logs\console_bind3.log` 记录 `R610_F7_KEY_OK`、`bounce: 1/1 sample: 1/16 … 16/16`，**16/16 全跑完约 15 秒**；BSP 由 42,417,220 B 增长到 **62,261,824 B**（+19,844,604 B，+46.79%），MD5 **0126B14ED0B9C14FAABCF993AD6FCB35**，保存为 `gen\city_c1_cmtest_baked.bsp`。
5. **烘焙产物审计**（`tool\r610_env_cubemaps.py audit` 对 `city_c1_cmtest_baked.bsp`）：cubemap 仍 16 个全部 size=8；pakfile 共 **167** 项 = 132 个 VMT patch + 34 个 VTF + 1 个 `.dct`；VTF 大小分布 `{9832:17, 76528:1, 1223416:16}`（LDR/HDR 两套 + default），全部前 4 字节为 `VTF\0`（bad=0）。VMT patch 是 `patch` 模板：`include "materials/coord2map/tower_clad.vmt"` + `replace { "$envmap" "maps/city_c1_cmtest/c-120_1200_600" }`。被改写的 13 类基础材质：`coord2map/tower_clad`(16)、`curtain_glass`(16)、`frame_alu`(16)、`metal_panel`(15)、`metal_roof_charcoal`(11)、`metal_roof_slate`(11)、`metal_roof_graphite`(4)、`shopfront`(3)、`buildings/composite003`(7)、`composite005`(8)、`composite007`(9)、`glass/urban_glass_03`(8)、`glass/offwndwb_break`(8)。
6. **烘焙后 NAV 与拍摄链**：按 62,261,824 B 重打 NAV → `gen\city_c1_cmtest_baked.nav`；用 `mk_chain36.py --base city_c1_cmtest_baked.bsp --plan plan_r605_pre12.json --markers --no-disable` 注入 12 站 + WARM，输出 `verify_pre12\city_c1_cmtest.bsp` **62,265,703 B**（MD5 `5549A11AB534D22793AB61E2E8FEEEEA`，注入后 cubemap 16/pak 167 全部保留），NAV 补丁 old 62,261,824 → new 62,265,703；拷入游戏 maps 后由 `r526_shoot36.ps1 -MapName city_c1_cmtest -PlanJson plan_r605_pre12.json -ShotsDir …\shots\pre12 -Stage wide -FirstSec 60 -StepSec 10 -OffsetSec 3 -ExpectShots 12 -NamePrefix r610 -UseMarker` 拍摄。

## 3. 实拍验收（12 机位，对照 R605 同机位基线）

- 拍摄：`logs\shoot_pre12.log` 12/12 全 ok、**判废 0**；`shots\pre12\run_wide.json`；拼板 `preview\pre12\s1_entry_close.jpg`、`s2_lobby.jpg` 与 1:1 对照裁片 `preview\pre12\crops\`（8 张，上排基线/下排测试）均已 Read 目检。
- 数值对照（`logs\compare_pre12.json`，基线=`_r603_city_c1\shots\key54_r605pre\run_wide.json` 同 12 机位）：

| 机位 | 均值 基线→R610 | any250 基线→R610 | 暗片 基线→R610 | MAD | 变化>15 像素 |
|---|---|---|---|---|---|
| entry_close 前 | 96.8→112.2 (+15.4) | 1.3→1.8% | 1.4→1.4% | 17.8 | 26.2% |
| entry_close 左 | 97.4→103.3 (+5.9) | 1.9→1.9% | 3.6→3.4% | 10.4 | 15.9% |
| entry_close 后 | 108.0→114.7 (+6.7) | 2.5→2.6% | 2.1→2.1% | 10.9 | 18.5% |
| entry_close 右 | 101.1→116.0 (+14.9) | 1.4→1.9% | 0.9→1.0% | 17.9 | 25.7% |
| entry_close 上 | 75.3→86.5 (+11.2) | 1.3→1.4% | 6.0→6.2% | 14.1 | 20.7% |
| entry_close 下 | 118.9→129.8 (+10.9) | 0.9→1.2% | 0.8→0.8% | 13.1 | 17.5% |
| lobby 前 | 92.8→101.2 (+8.4) | 2.2→1.9% | 0.3→0.3% | 13.1 | 21.9% |
| lobby 左 | 102.5→105.5 (+3.0) | 1.5→2.1% | 0.8→0.9% | 13.1 | 16.8% |
| lobby 后 | 97.6→103.2 (+5.6) | 1.9→1.1% | 0.3→0.4% | 16.0 | 26.0% |
| lobby 右 | 100.3→118.8 (+18.5) | 6.4→4.5% | 0.6→0.6% | 24.2 | 52.2% |
| lobby 上 | 72.3→82.4 (+10.1) | 0.3→0.2% | 0.2→0.1% | 12.1 | 24.6% |
| lobby 下 | 104.2→106.6 (+2.4) | 0.1→0.2% | 1.0→0.8% | 7.1 | 8.4% |

- 汇总：组均亮度 97.27→**106.68**（+9.41）；最曝 any250 6.4%→**4.5%**（未回退）；暗片最大 6.0%→6.2%；平均 MAD 14.13，变化>15 像素占 22.85%。全图拉普拉斯高频标准差 21.07→22.71（entry_close 六向 1.07–1.19×，lobby 约 0.96–1.10×），与目检的墙面闪点一致。
- 目检结论：
  - **正面**：玻璃出现真实环境反射——`lobby 前` 左侧橱窗玻璃内可见 「24H 便利店」招牌与洋红霓虹的多层倒影、右侧大窗有亮带反射；`entry_close 右` 塔楼玻璃幕墙有天空/对楼亮面反射；整体画面亮度略升但无过曝回退。
  - **负面（必须先修再上主线）**：`entry_close 右/前` 与 `lobby 右` 中石材/铝板立面出现成片砂砾状白色/金色闪点，`lobby 右` 深灰墙面被映成暖橙棕并带密集亮点。已定位到材质层：`tower_clad.vmt`、`frame_alu.vmt`、`metal_panel.vmt`、`metal_roof_*.vmt` 等基础 VMT 本身就写了 `$envmap "env_cubemap"`、`$phong 1` 且指数低（`tower_clad` exp=26，无 `$envmaptint`；`metal_roof_slate` exp=10；`frame_alu` exp=30），烘焙后引擎把这些材质全指向 128px HDR cubemap，低指数+宽高光把高动态反射采成噪点；官方 `composite003/5/7` 同样被改写。主代理裁定：不能靠"全图烘焙"硬上，必须先按材质分级（玻璃/玻璃安全栏/金属亮面保留或加强、石材/复合楼/屋面按低权重或去掉 envmap）调好再验证。
- 拍摄 console：`console.log` 90 行，无 Error/FATAL/leaked；仅历史良性条目（`Can't find target of train TruckPath01`、`ChromeHTMLController`、`Invalid counterterrorist spawnpoint`×10、`SCRIPT PERF WARNING`）。

## 4. 发现的问题与未完成项

1. **石材/复合立面反射噪点**（见上）：R611 首个任务。可先用现有烘焙 BSP + loose 覆盖的 `coord2map\tower_clad.vmt` / `curtain_glass.vmt`（它们位于游戏 loose `left4dead2\materials\coord2map\`）调 `$envmaptint` / `$phongexponent` 或对石材去掉 `$envmap`，重启游戏复拍少量机位验证；官方 `composite*` 若不能 loose 覆盖，可考虑改名派生材质或在生成器中改材质引用。
2. **default cubemap 日志警告**：`logs\console_bind3.log` 有 `Can't load skybox file sky_city_night2_hdr to build the default cubemap!`。pak 里确实存在 `cubemapdefault.vtf/.hdr.vtf`，16 个点全部烘焙成功、实拍反射生效，暂列为良性/可选优化；如需消除需研究引擎 `buildcubemaps` 对 `skyname`（带 `_hdr` 后缀）的查找规则。
3. **`TruckPath01` 缺失**：city_c1 既有 `func_train TruckEngine` 的 `target=TruckPath01`，但 VMF 中只有 `TruckPath03/04/05/06` 的 path_corner/target，缺 `TruckPath01/02`（`city_c1_cmtest.vmf` 全文核对）。这是 R610 之前就存在的地图实体问题，入队 Q5 小项，未在本轮修。
4. **主线接入尚未实施**：正式图需用正式图名重新烘焙（当前 pak 路径为 `maps/city_c1_cmtest/...`）；烘焙会把游戏 `maps\<图>.bsp` 原地改写，流水线需设计"编译 → 写临时图名烘焙 → 拷回并校验 MD5/大小 → 重打 NAV → 门禁/实拍"；每图 BSP 约 +20MB（c1 42.4→62.3MB），每次光照/几何改动都需重烘（约 15s 烘焙 + 重启游戏），必须先固化到 `run_compile_r601.ps1` 之后的脚本步骤，不能手工改正式 BSP。
5. 本轮未重编/未改正式三图，三图当前正式产物与证据仍以 R609 STATE 为准。

## 5. 证据路径

- 测试副本：`D:\L4D2_Work\_r610_cubemap\gen\city_c1_cmtest.{vmf,bsp,nav,vbsp.log,vvis.log,vrad.log,build.json}`；`gen\city_c1_cmtest_baked.{bsp,nav}`；`verify_pre12\city_c1_cmtest.{bsp,nav,bsp.sched.json}`。
- 烘焙与拍摄日志：`D:\L4D2_Work\_r610_cubemap\logs\{build.log,run_bind3_progress.log,run_bind3.log,console_bind3.log,shoot_pre12.log,compare_pre12.json}`。
- 对照实验与归档：`_r610_cubemap\min\`、`archive_bad128\`、`tmp_game_archive\`（含从游戏目录移出的 `maps\city_c1_cmtest.*`、`cmtest_min.bsp`、`cfg\r610_*.cfg`、`materials\maps\city_c1_cmtest|cmtest_min`、`materialsrc\maps\city_c1_cmtest|cmtest_min` 与工具自测文件）。
- 实拍与拼板：`_r610_cubemap\shots\pre12\`（12 PNG + run_wide.json）、`preview\pre12\s1_entry_close.jpg`、`s2_lobby.jpg`、`preview\pre12\crops\*.jpg`（8 张）；基线 `_r603_city_c1\shots\key54_r605pre\` 与 `preview\key54_r605pre\`。
- 本轮脚本：`D:\L4D2_Work\_r610_scripts\{inject_cubemaps.py,run_bind3.ps1,run_min_cm.ps1,r610_keys.cfg,r610_cubemap.cfg,audit_bsp_cubemaps.py,compare_pre12.py,…}`；仓库新增 `tool\r610_env_cubemaps.py`（inject/audit，自测通过）。
- 图片与清理：`_r605_ac_diag`(17)、`_r605_walnut_diag`(3) 已 `Move-Item` 至 `_archive_pre_r610\`；活动证据目录实点 `_r603_city_c1/c2/c3` 104+75+75 + `_r608_metro_c1/c2` 72+72 + `_r609_metro_c3` 72 + `_r610_cubemap` 23 = **493 < 500**；无游戏/编译进程残留，正式 `sgmb_city_c1.*` 未动。

## 6. 信心指数

- 8.5/10：链路、大小/MD5、审计计数、12 机位数据与目检结论均有可复核文件；扣分项：材质分级最佳参数尚未实验，default cubemap 警告与 `TruckPath01` 缺失只定位未修。