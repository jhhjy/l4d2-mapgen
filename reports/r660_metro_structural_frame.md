# R660：metro 现代建筑结构体系学习与梁柱框架 / 洞口边梁落地

- 日期：2026-12-28（本机 Windows 环境，工程与重型临时目录均位于 D 盘）
- 范围：`metro_c1` / `metro_c2` / `metro_c3` 三关（冷生成 → 编译 → 结构探针 → NAV 重建/裁剪/对齐 → VPK 打包核验 → 10 机位结构实拍目检 → 三关实机 console 复测）
- 交付状态：**R660 全部验证通过，本地提交，不 push GitHub**；队列下一目标转为 metro 后续精修条目（见 `D:\L4D2_Work\autopilot\QUEUE.md`）

## 1. 结论摘要

1. **学习先行**：围绕现代地铁大跨结构整理 9 组外部来源与 9 条图纸规则（`R660-01`~`R660-09`），原文/规则/参数折减/源码对应全部写入 `reports/r660_metro_structure_rules_sources.md`（13,294 B，SHA256 `2ffe6e9328a98b9d720560c9f105cdfea47f025ffd1fa95c7dd0b912fb4ef48b`）。
2. **源码落地**：在 `tool/lib/metro.mjs` 新增共享框架生成器 `metroBuildStructuralFrame`（加 246 行 / 删 7 行），`tool/coord2map.mjs` 仅加 1 行把 `stats.metroStructure` 写进 `meta.metro.structure`。
3. **三图结构实测（静态探针）**：`r660_structure_probe.json` **passed=true，totalErrors=0**；三图 18 个结构层共 **96 榀主梁、103 个八边形柱帽、4 条中庭暗边梁**；所有 `func_detail` 梁底/柱帽底最小净空 **102u**（阈值 96u）。来源：`D:\L4D2_Work\_r660_work\logs\r660_structure_probe.json`。
4. **冷构建全链通过**：三图 `node --check` 均 exit 0；三图 VMF 冷生成与串行编译 exit=0；成品 BSP 分别 **15,172,180 / 15,597,892 / 15,581,148 B**。来源：`D:\L4D2_Work\_r660_work\logs\compile_all_summary.txt`、`D:\L4D2_Work\_r660_work\logs\stage_packages_r660.json`。
5. **NAV 完整**：三图从本轮正式 BSP 重新生成 raw NAV，经裁剪孤岛/对齐 BSP 头后均为 **1 个连通分量、主分量 100%、outside=0、dangling=0、bad connections=0、issues=[]**，BSP 头记录的 BSP 大小差值逐图由 209/210/218 字节降为 0。来源：`D:\L4D2_Work\_r660_work\logs\nav_finish_r660.json`。
6. **成品 VPK**：`metro_campaign.vpk` **108,177,033 B**，SHA256 `7e49d9b8189dce45e6f1afe4a63720e9a1133031d049be32b799e823b47e25b1`，**83 条目全部 CRC 通过**；相对 R659 旧包 77 条不变、**恰好 6 条改动 = 3 个 BSP + 3 个 NAV**，无新增/缺失条目，三图 BSP/NAV 条目与 staging 文件逐字节哈希一致，mission 含三图。来源：`D:\L4D2_Work\_r660_work\logs\verify_vpk_r660.json`。
7. **实拍目检**：三图各 10 机位（6 张仰视 + 4 张前视）共 **30 张**，`run_wide.json` 机内门禁 **30/30 ok**、黑屏/过曝/被抢前台均 0；修复了 R624 计划“上”向 +60° 实际看地面与 -60° 只看吊顶板的问题，改用 **-35°** 仰角后实拍清晰可见主梁、柱帽与中庭洞口边梁。来源：`D:\L4D2_Work\_r660_work\logs\shot_metrics_r660.json`、`D:\L4D2_Work\_r660_work\preview\r660_metro_c{1,2,3}_sheet.jpg`。
8. **实机 console 复测**：只装本轮成品 VPK 依次启动三关，`all_pass=true`；三图 `Missing Hiding Spot=0`、`Corrupt navigation=0`、致命错误 0，`capture-game.ps1` 每图首抓成功；正式 addons **13/13 还原**、缺失 `[]`、残留进程 `[]`。来源：`D:\L4D2_Work\_r660_work\logs\console_retest_r660.json`、`D:\L4D2_Work\_r660_work\preview\r660_console_contact_sheet.jpg`。

## 2. 学到了什么：现代地铁结构规则 → R660 图纸

完整 9 组来源与逐条映射见 `reports/r660_metro_structure_rules_sources.md`；下表是主代理在本轮实际落地的取舍（**主代理裁定，不逐项请示**）：

| 规则 | 来源启示（详见规则文档） | R660 三图落地 |
|---|---|---|
| R660-01 不新增落地柱 | 彩虹桥站直柱/V 型柱方案比选、丽泽 Y 形柱均以“放大柱跨、减少立柱”换空间；既有 metro 用 3×2 圆柱已保 NAV | 沿用 `colOffsetsX=[-460,0,460]`、柱排 `hy±(HD-170)`，不新增任何落地柱，保留既有导航连通 |
| R660-02 两纵三横主梁 | Paddington 井字密肋、Canary Wharf 脊梁+纵梁、TCR 肋梁@3.75m 形成清晰梁格 | 两纵梁压两排柱列贯通站厅；三横梁沿柱线在两排柱间跨接，端头留边跨悬挑 |
| R660-03 主梁尺度 | 大跨地铁站主梁常见 0.8–1.5m 深，结构应真实外露而非装饰线 | 梁深 36u≈0.91m、宽 28u≈0.71m，底/侧 `concrete/concrete_floor_02`（UV 0.8），顶面 `TOOLS/TOOLSNODRAW` 防共面闪烁 |
| R660-04 八边形放大柱帽 | Paddington 18.33m 柱距配柱头 1.25×1.8m→6.2m 放大抗冲切，柱—帽—梁—板节点清晰 | 柱帽外接半径 46u≈1.17m、高 22u≈0.56m，位于梁底正下方，形成“白瓷砖圆柱—清水混凝土柱帽—主梁—板底”传力层次；探入洞口/安全屋的柱帽跳过并记录（1/2/0） |
| R660-05 洞口/安全屋自动断梁 | 中庭、扶梯洞口、核心筒周边梁系必须让洞并用边梁收边 | `metroSplitIntervals` 差集切梁：安全屋外扩 12u 切断；电梯井按 `shaftOut` 外皮截断；普通站 `hall_1`/枢纽 `hub_b1` 0 切，含安全屋/洞口层 ≥1 切 |
| R660-06 中庭暗边梁 | Paddington 中间楼板洞口周边板带作深内圈梁；徐家棚多开洞采用梁柱转换/加腋 | 仅 c2 有中庭，在 B3 顶（B2 板底）沿洞口四边设 4 条 20u 宽×30u 深暗边梁，全部落在洞口投影内、不缩净宽，`ringBeams=4` |
| R660-07 枢纽三层重复框架 | 夹层/楼板为梁板体系，洞口周边设边梁兼作水平支撑 | 枢纽 B3/B2/B1 三层顶各调一次 `metroBuildStructuralFrame`（`z2-20` / `z1-20` / `zC-8`），并各自传入对应楼梯洞/中庭/电梯核心筒 |
| R660-08 风管梁下悬吊、灯槽断段避让 | 设备管线走梁下、吊顶灯带让结构主梁，避免穿梁/穿柱 | 36×36u 风管顶贴梁底 `_ceilZ-36`、内收 40u，6×6u 吊杆在 x=-690/-230/230/690 每 460u 一根；连续灯槽按梁 footprints 切 4u 暗缝成 4 段 |
| R660-09 全进 func_detail | 视觉结构不得新增地面碰撞或破坏 NAV；质量优先不牺牲可通行 | `doc.beginDetail()/endDetail()` 包裹全部梁/帽/边梁，不改地面碰撞/NAV；探针核对 detail solids 增幅与净空：最小梁底净空 124u（枢纽）/220u（站厅），最小柱帽底净空 102u，高于 96u 阈值 |

### 2.1 尺度折减与边界（必须明示）

- 游戏 1u≈1 英寸≈0.0254m（39.37u/m）：460u≈11.68m、36u≈0.91m、28u≈0.71m、46u≈1.17m、22u≈0.56m。真实枢纽站厅柱跨可达 18m、净高 10m 级，但 L4D2 单图行走尺度与既有 3×2 柱网已定版；R660 **只做既有尺度内的结构层级与节点真实化，不把真实大跨度 1:1 硬塞进既有走廊**，避免毁掉既有空间节奏与 NAV。

## 3. 源码与图纸落地（可复现）

- `tool/lib/metro.mjs`（+246 / -7，SHA256 `61e115941e0fe556d95a118364239729959ea14c0a684ccab67f4c3c51ae6689`）：
  - 新增 `metroSplitIntervals`（一维区间差集）、`metroPointRectDist`（点—矩形距离，用于柱帽避让）、`metroBuildStructuralFrame`（层框架：两纵梁、三横梁、八边形柱帽、可选中庭暗边梁，写 `stats.metroStructure`）。
  - 普通站（`!_isHub`）在柱循环后调用，两纵三横梁+柱帽；原有柱网与碰撞柱不动。
  - 普通站风管改梁下悬吊；灯槽读取 `_structCutRects` 自动分段；新增 `metroDuctHangers`、`metroLightStripCuts` 统计。
  - 枢纽 `buildMetroHub` 调 `hubFrameB3/B2/B1` 三次；枢纽三层灯槽 `addStrips` 同时避让楼板洞与 `hubCutB3/B2/B1` 梁足迹。
- `tool/coord2map.mjs`（+1 / -0，SHA256 `5aa3b834759eddb799168de244dde3d7920143b655df0177ad6f4af5a3cf784b`）：`meta.metro.structure = stats.metroStructure || null`，供探针/报告追溯。
- `tool/r660_metro_structure_probe.py`（新增，20,065 B，SHA256 `cb4e8405768f3c085d4d926dfc5bc371ed542a12e4503d6ffd9a5ff3ac36ca7d`）：静态核验层数/梁格/柱帽/洞口边梁/净空/不穿洞口与安全屋，并核对 VMF 实体、材质、detail solids 增幅、R629 基线增量、防重复平面/越界/坏 ID。

## 4. 全链验收数字（全部可追溯）

### 4.1 三图冷生成与编译

生成参数与 R629 完全一致（`tool/coord2map.mjs ... --metro --no-terrain --default-levels 1 --preset predawn --weather clear --time-of-day predawn --map-shape <wide/tall/wide> --max-brushes 5000 --no-floor-detail --no-auto-clean`，c1/c2 额外 `--tone-min 0.80`），每图 `.assets` 均为 5 个文件。编译串行单进程 `build_stage_compile.ps1 -VbspRetries 6`。

| 地图 | seed / 形状 / tone | VMF 字节 | 编译 exit | 耗时 s | BSP 字节 | BSP SHA256（staging=VPK） |
|---|---|---:|---:|---:|---:|---|
| metro_c1 | 2011 / wide / --tone-min 0.80 | 5,208,620 | 0 | 112.2 | 15,172,180 | `bbc4517859307f9995b5b8d86eb3c3939efc0e405fbf854e12bca54f841aed72` |
| metro_c2 | 2012 / tall / --tone-min 0.80 | 5,149,915 | 0 | 118.4 | 15,597,892 | `00426fe14cd1982b0de854bd534cab26ae2f7860a1f59ab9f46600f11806ceed` |
| metro_c3 | 2013 / wide / 默认 tone | 5,228,218 | 0 | 113.4 | 15,581,148 | `66d60b6579dea579d789288782e5c8a32aa35f02971f44a9274494f89a6fe90a` |

来源：`D:\L4D2_Work\_r660_work\logs\compile_all_summary.txt`、`D:\L4D2_Work\_r660_work\logs\stage_packages_r660.json`。三图 `node --check tool\lib\metro.mjs` 与 `node --check tool\coord2map.mjs` 均退出 0（本轮命令行实测）。

### 4.2 结构探针（最终生成物静态核验）

`r660_structure_probe.json`：`passed=true`，`totalErrors=0`，`rules.minClearanceU=96`、`maxSolids=8192`、`expectedLevelsPerMap=6`。三图文法统计：

| 地图 | 层数 | 主梁 | 柱帽 | 跳过柱帽 | 中庭边梁 | VMF solids（R629→R660 Δ） | detail solids（R629→R660 Δ） | concrete_floor_02 面（R629→R660 Δ） | 最小梁底/柱帽底净空 u | dupPlanes / boundsOut / badIds |
|---|---:|---:|---:|---:|---:|---|---|---|---|---|
| metro_c1 | 6 | 31 | 35 | 1 | 0 | 2780→2925（+145） | 6→112（+106） | 1274→1999（+725） | 124 / 102 | 0 / 0 / 0 |
| metro_c2 | 6 | 33 | 33 | 2 | 4 | 2756→2900（+144） | 6→112（+106） | 1229→1946（+717） | 124 / 102 | 0 / 0 / 0 |
| metro_c3 | 6 | 32 | 35 | 0 | 0 | 2798→2940（+142） | 6→109（+103） | 1228→1936（+708） | 124 / 102 | 0 / 0 / 0 |

逐层明细（18 层；`cutCount` 为安全屋/洞口切断次数）：

| 地图 | 层 tag | 主梁 | 柱帽 | 跳过柱帽 | 中庭边梁 | 断梁数 | 梁底净空 u | 柱帽底净空 u |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| metro_c1 | hall_1 | 5 | 6 | 0 | 0 | 0 | 220 | 198 |
| metro_c1 | hall_2 | 6 | 6 | 0 | 0 | 1 | 220 | 198 |
| metro_c1 | hub_b3_ceiling | 5 | 6 | 0 | 0 | 1 | 124 | 102 |
| metro_c1 | hub_b2_ceiling | 5 | 5 | 1 | 0 | 2 | 124 | 102 |
| metro_c1 | hub_b1_ceiling | 5 | 6 | 0 | 0 | 0 | 128 | 106 |
| metro_c1 | hall_4 | 5 | 6 | 0 | 0 | 1 | 220 | 198 |
| metro_c2 | hall_1 | 5 | 6 | 0 | 0 | 0 | 220 | 198 |
| metro_c2 | hall_2 | 6 | 6 | 0 | 0 | 1 | 220 | 198 |
| metro_c2 | hub_b3_ceiling | 6 | 6 | 0 | 4 | 2 | 124 | 102 |
| metro_c2 | hub_b2_ceiling | 5 | 5 | 1 | 0 | 2 | 124 | 102 |
| metro_c2 | hub_b1_ceiling | 5 | 6 | 0 | 0 | 0 | 128 | 106 |
| metro_c2 | hall_4 | 6 | 4 | 1 | 0 | 1 | 220 | 198 |
| metro_c3 | hall_1 | 5 | 6 | 0 | 0 | 0 | 220 | 198 |
| metro_c3 | hall_2 | 6 | 6 | 0 | 0 | 1 | 220 | 198 |
| metro_c3 | hub_b3_ceiling | 5 | 6 | 0 | 0 | 1 | 124 | 102 |
| metro_c3 | hub_b2_ceiling | 5 | 6 | 0 | 0 | 2 | 124 | 102 |
| metro_c3 | hub_b1_ceiling | 5 | 6 | 0 | 0 | 0 | 128 | 106 |
| metro_c3 | hall_4 | 6 | 5 | 0 | 0 | 2 | 220 | 198 |

要点：普通站两厅梁底净空 220u、柱帽底 198u；枢纽 B3/B2 梁底 124u、柱帽底 102u，B1 梁底 128u、柱帽底 106u；`brushAudit.badIds=[]`；三图 solids 2925/2900/2940 均远低于 8192。来源：`D:\L4D2_Work\_r660_work\logs\r660_structure_probe.json`。

### 4.3 NAV 重建、孤岛裁剪与 BSP 头对齐

NAV 由本轮正式 BSP 经 `_r660_work\navgen_r660_one.ps1` 生成（`-insecure +sv_lan 1` 修复了缺 Steam 票据 `STEAMAUTH failure code 8` 被踢回主菜单的问题；`-novid`；只挂被生成地图的夹具；生成后自动恢复 addons、归档松散地图文件），再用 `finish_nav_r660.py` 调 `tool\nav_prune_orphans.py`、只改 offset12 的 BSP 大小字段并逐字节断言其余不变，最后用 `nav_prune_orphans` + `r494_nav_conn_audit.py` 复核。

| 地图 | raw 字节 | fixed 字节 | areas | 分量 | 主分量 | outside | hiding spots | spot dangling / bad conn / encounter bad | header Δ 前→后 | fixed NAV SHA256 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| metro_c1 | 1,377,316 | 1,344,146 | 1587 | 1 | 100.0% | 0 | 336 | 0 / 0 / 0 | 209→0 | `931ffdf45e095509862182599341bc77aa412b0b0c630e46cee945634121d790` |
| metro_c2 | 1,303,386 | 1,270,302 | 1533 | 1 | 100.0% | 0 | 349 | 0 / 0 / 0 | 210→0 | `c30404ec19aef3e70b265f31752127a564a9ed5fb3a8939ce14d05c4fb506e03` |
| metro_c3 | 1,542,683 | 1,524,144 | 1676 | 1 | 100.0% | 0 | 376 | 0 / 0 / 0 | 218→0 | `a5f83cdc02ea8c70e713a03e94042df1359e47d89a323699443c8ce54e6881c5` |

来源：`D:\L4D2_Work\_r660_work\logs\nav_finish_r660.json`（`passed=true`，三图 `issues=[]`、`hiding_spot_unique=true`、`encounter_bad_endpoints=0`）。R660 生成态 raw 先由 `navgen_r660_one.ps1` 留下成功日志 `_r660_work\navgen\metro_cN\navgen_run_metro_cN.log` 与审计 `audit_gen.json`（生成态 raw 大小 1,377,316 / 1,303,386 / 1,542,683 B）。

### 4.4 VPK 打包与差异核验

- 成品路径：`D:\L4D2_Work\_r660_work\out\out_metro_build_r660\metro_campaign.vpk`，**108,177,033 B**，文件 SHA256 `7e49d9b8189dce45e6f1afe4a63720e9a1133031d049be32b799e823b47e25b1`，条目 **83**，CRC 失败 **0**，mission 三图校验 **True**。
- 对比 R659 旧包（110,592,070 B，SHA256 `f488f165968ced9850f3725b382c9c930d93876878bbd49e0e097f23ff4714b4`）：`unchanged_count=77`、`changed_count=6`、`only_new=[]`、`only_old=[]`；6 个 changed 全为 `maps/metro_c{1,2,3}.{bsp,nav}`，无任何无关资源漂移。
- 验证器 `verify_vpk_r660.mjs`：`all_pass=True`，`errors=[]`。

| 地图 | VPK 内 BSP 字节 | BSP 条目 SHA256 | VPK 内 NAV 字节 | NAV 条目 SHA256 | BSP/NAV 与 staging 逐字节相等 |
|---|---:|---|---:|---|---|
| metro_c1 | 15,172,180 | `bbc4517859307f9995b5b8d86eb3c3939efc0e405fbf854e12bca54f841aed72` | 1,344,146 | `931ffdf45e095509862182599341bc77aa412b0b0c630e46cee945634121d790` | True / True |
| metro_c2 | 15,597,892 | `00426fe14cd1982b0de854bd534cab26ae2f7860a1f59ab9f46600f11806ceed` | 1,270,302 | `c30404ec19aef3e70b265f31752127a564a9ed5fb3a8939ce14d05c4fb506e03` | True / True |
| metro_c3 | 15,581,148 | `66d60b6579dea579d789288782e5c8a32aa35f02971f44a9274494f89a6fe90a` | 1,524,144 | `a5f83cdc02ea8c70e713a03e94042df1359e47d89a323699443c8ce54e6881c5` | True / True |

打包日志尾部（`D:\L4D2_Work\_r660_work\logs\package_metro_r660.log`）：
```text
==== 三关汇总 ====

Name     Tag       Vmf      Bsp Vpk Status
----     ---       ---      --- --- ------
metro_c1 c1 入口 5208620 15172180   0 REUSED
metro_c2 c2 推进 5149915 15597892   0 REUSED
metro_c3 c3 终局 5228218 15581148   0 REUSED


战役包：D:\L4D2_Work\_r660_work\out\out_metro_build_r660\metro_campaign.vpk  108,177,033 B（含 nav（全部进包，其中部分为已有 NAV））
报告：D:\L4D2_Work\repo\reports\r148_campaign_metro.json
##PROG|100|三关战役完成（3/3）
```

### 4.5 结构实拍与目检（最终构建、10 机位/图）

- 计划：`_r660_work\make_plans_r660.py` 从 R624 机位计划筛出 10 个结构机位/图（`pvc_H1_01_f/_u,H2_01_u,HUB_B1_f/_u,HUB_B2_f/_u,HUB_B3A_f/_u,H3_01_u`），原字段保留；R660 纠偏：**Source `point_viewcontrol` pitch 正值为俯视**，R624 计划“上”向 +60° 实拍看到地面；先改 -60° 只拍到吊顶板；最终改 **-35°**（垂直视场约 47°，覆盖仰角 11.7°~58.3°）拍到梁底/柱帽/管线同框。被弃的两批归档在 `_r660_work\shots\attempt1_pitch_down_20261228` 与 `attempt2_pitch_minus60_20261228`，未混入最终证据。
- 30 张原图在 `_r660_work\shots\metro_cN\r660_...png`；拼板 `_r660_work\preview\r660_metro_cN_sheet.jpg`；逐机位统计 `D:\L4D2_Work\_r660_work\logs\shot_metrics_r660.json`。

| 地图 | 张数 | 机内门禁 ok | 黑 / 过曝 / 污染 | 全图亮度均值范围 | 全图标准差范围 | 拼板 |
|---|---:|---:|---|---:|---:|---|
| metro_c1 | 10/10 | 10/10 | 0 / 0 / 0 | 76.90–145.15 | 39.21–68.79 | `D:\L4D2_Work\_r660_work\preview\r660_metro_c1_sheet.jpg` |
| metro_c2 | 10/10 | 10/10 | 0 / 0 / 0 | 73.61–144.87 | 42.52–64.87 | `D:\L4D2_Work\_r660_work\preview\r660_metro_c2_sheet.jpg` |
| metro_c3 | 10/10 | 10/10 | 0 / 0 / 0 | 61.47–119.04 | 37.72–60.96 | `D:\L4D2_Work\_r660_work\preview\r660_metro_c3_sheet.jpg` |

**亲自看图结论（已 Read 拼板 + 关键机位 720p 放大图）**：
- c1：`HUB_B1_f`、`HUB_B2_f` 清楚看到横跨枢纽大厅上方的清水混凝土主梁与柱顶八边形扩帽；`HUB_B2_u` 仰视可见混凝土梁底横跨与柱帽；`H1_01_u`/`H2_01_u` 站厅段可见板上方梁、柱帽与灯具。
- c2：`HUB_B2_f` 左侧可见中庭开洞混凝土边带/洞口边梁，画面中同时可见清水混凝土主梁与圆柱扩帽；`HUB_B2_u` 可见梁底横贯全幅、右下柱帽清晰；`HUB_B3A_u` 仰视主要显示吊顶板/灯槽与下部墙面，未强称清晰露出四边暗边梁（其存在性由探针 `ringBeams=4` 佐证）。
- c3：`HUB_B1_f`、`HUB_B2_f` 可见清水混凝土主梁和圆柱扩帽层次；`HUB_B2_u` 仰视可见梁底与柱帽；`H1_01_u`/`H2_01_u` 站厅段可见板上方梁与灯具。
- 30 张目检图中未见明显穿模/穿梁、黑屏或过曝；吊顶灯槽/风管在梁间连续，未见旧版直穿梁现象。

### 4.6 实机 console 复测（最终成品 VPK）

`run_console_retest_r660.py`：启动前读 `console.log` 无报错才继续；临时保管 addons 全部 13 项，只装成品 VPK；每图 `+map metro_cN coop`（`-insecure +sv_lan 1 -novid -condebug -windowed 1280×720`），等 `Map:` 标记 +18s 后先预检 console 零告警才调 `tool\capture-game.ps1 -Once` 抓图，再扫一次确认存活无新告警。

| 地图 | 耗时 s | console 行 | Missing Hiding Spot | Corrupt navigation | 致命模式命中 | 抓图后仍存活 | 截屏字节 | 全图均值 / 标准差 |
|---|---:|---:|---:|---:|---:|---|---:|---|
| metro_c1 | 33.8 | 98 | 0 | 0 | 0 | True | 2,202,981 | 134.92 / 38.18 |
| metro_c2 | 33.7 | 87 | 0 | 0 | 0 | True | 2,194,239 | 134.35 / 38.29 |
| metro_c3 | 33.5 | 91 | 0 | 0 | 0 | True | 2,212,416 | 135.73 / 39.31 |

总体：`all_pass=True`、addons `13/13` 还原、`addons_missing_after=[]`、`residual_process=[]`。截屏为 1280×720 带完整 HUD 的实机画面（站立/持枪初始视角），拼板 `D:\L4D2_Work\_r660_work\preview\r660_console_contact_sheet.jpg` 已 Read 目检三图均非黑屏/加载界面。来源：`D:\L4D2_Work\_r660_work\logs\console_retest_r660.json`、`D:\L4D2_Work\_r660_work\logs\shot_metrics_r660_console.json`。

## 5. 主代理裁定与过程处置（区分用户要求 / 主代理裁定）

- **用户要求（长期授权）**：本机 Windows 执行；质量优先于速度；本地提交不 push；所有代码带中文注释；技术分歧由主代理直接裁定；删除走回收站。
- **主代理裁定**：
  1. R660 只动结构体系、不新增落地柱、全部结构件 `func_detail`，保 NAV 主连通与玩家通行；
  2. 梁 36×28u、柱帽半径 46u 高 22u、中庭边梁 20×30u、风管梁下悬吊、灯槽避梁分段；
  3. 实拍仰角最终取 **-35°**，而不是沿用 R624 的 +60°（实测为俯视）或 -60°（只见吊顶）；
  4. NAV 生成夹具加 `-insecure +sv_lan 1` 并保留 `-novid`，是因为首轮缺 Steam 票据进地图失败；已清孤儿游戏、恢复原 addons、归档松散文件（`_r660_work\game_maps_archive\failed1_20261228`），本轮所有文件只移动/归档不永久删除；
  5. VPK 用本轮 staging + `-ReuseArtifacts -Package` 生成（未加 -Force 覆写历史包；新包在独立 `out_metro_build_r660` 目录），与 R659 旧包逐条 CRC 比对通过。

## 6. 风险、边界与未完成项

- **未应用既有电梯门修正器**：`tool/r458_elevator_fixer.py --door-side +x` 自检失败（报告 `floor_probe=0.0`、四向候选评分全 0，exit=1），与 R629 同模式，生成脚本未应用；所以本轮电梯门方位维持 R629 基线，不是 R660 新增回归。若后续精修电梯对位，单独立项处理。
- **编译重试历史模式**：`build_stage_compile.ps1 -VbspRetries 6` 仍在 vbsp 日志记录崩溃重试后成功，但三图最终 exit=0、BSP 大小正常、探针/NAV/实拍/console 全通过；与 R629 一致，不把重试当成功依据，验收只取最终 BSP 哈希与后置实测。
- **尺度折减**：见 2.1；R660 是既有柱跨内的现代结构层级化，不是 1:1 真实大跨。
- **视觉边界**：实拍只覆盖 10 个结构验机位，不是全程走图；仰视以枢纽 B1/B2、站厅 H1/H2 为主，c2 中庭边梁在 `HUB_B2_f` 以洞口边缘可见、其 4 条暗边梁几何位置与尺寸由探针 `hub_b3_ceiling.ringBeams=4` 与洞口投影四边围合断言确认。未做三关完整通关走图（本机 console 复测为启动级实机验证，未用键控行走）。
- **未 push**：按规则只本地提交。
- **下一目标**：metro 后续精修条目按 `QUEUE.md` 推进；R660 自身验收链已完成。

## 7. 验证来源与证据索引

- 学习规则：`D:\L4D2_Work\repo\reports\r660_metro_structure_rules_sources.md`
- 静态探针：`D:\L4D2_Work\_r660_work\logs\r660_structure_probe.json`；脚本 `D:\L4D2_Work\repo\tool\r660_metro_structure_probe.py`
- 冷生成/编译：`D:\L4D2_Work\_r660_work\logs\compile_all_summary.txt`（生成脚本 `gen_metro_r660.ps1`、编译脚本 `compile_metro_r660.ps1`）
- NAV：`D:\L4D2_Work\_r660_work\logs\nav_finish_r660.json`、`prune_metro_cN.json`、`navgen\metro_cN\navgen_run_metro_cN.log`；`nav\fixed\metro_cN.nav`
- staging 与 VPK：`D:\L4D2_Work\_r660_work\logs\stage_packages_r660.json`、`verify_vpk_r660.json`、`package_metro_r660.log`；成品 `D:\L4D2_Work\_r660_work\out\out_metro_build_r660\metro_campaign.vpk`
- 结构实拍：原图 `D:\L4D2_Work\_r660_work\shots\metro_cN\*.png`、机内门禁 `shots\metro_cN\run_wide.json`、统计 `shot_metrics_r660.json`、拼板 `preview\r660_metro_cN_sheet.jpg`、关键机位放大 `preview\inspect\*.jpg`
- 实机复测：`D:\L4D2_Work\_r660_work\logs\console_retest_r660.json`、`console_metro_cN_r660.log`、截屏 `shots\metro_cN_r660.png`、拼板 `preview\r660_console_contact_sheet.jpg`；原始完整数字汇总 `reports\r660_metro_structural_frame_stats.json`

## 8. 信心指数

**9.2 / 10**（≥7，无需低分标注）。扣分项仅为未做完整通关走图与既有电梯修正器失败的历史边界；核心结构、NAV、打包、实拍与实机启动复测均有可复算 JSON/哈希双重证据。
