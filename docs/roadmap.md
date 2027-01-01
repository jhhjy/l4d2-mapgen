# 当前路线图与验收状态（R615 仓库收敛版）

> **【2027-01-01 大整理·存档说明】** 本路线图最后实质更新至 R637；此后 R638–R738 进展见本机总库 `D:\L4D2_Work\PROJECT_KNOWLEDGE.md` 卷一《工程与设计卷》。文中引用的 `reports/*.md` 报告已全部移出 GitHub 仓库（`repo/reports/` 仅留 README 占位），仅供追溯，不在当前仓库树内。

> 更新基准：2026-12-23，仓库公开推送至 `ea84a82`（R615 仓库收敛后）。
> 本文件只记录当前有效路线；R506–R516 的旧历史路线已结束，原文保留在 git 历史中。
> 全六类后续精修设计顺序、量化判据与验收清单见 `reports/r617_refinement_plan_all_types.md`（R617）。

## 一、总目标

把生成器做成可开源、可复现、可验收的 L4D2 程序化战役地图工具：

1. Git 仓库 `jhhjy/l4d2-mapgen` 交付源码与 C# 桌面控制台，不发布便携包；
2. 六类 × 三关 = 18 张固定图名回归样本可生成、可编译、可审计；
3. 每类按周精修，质量优先于构建速度；技术分歧由主代理按质量原则裁定；
4. 对外发布前完成全历史隐私复扫，仓库中不得出现本机用户名路径、密钥或隐私数据。

## 二、已交付基线

### 城市类（高楼，类型键 `highrise`）三图

- R601–R603：街道断面、实体裙房、分铺门脸、大堂吊顶与玻璃回退收口；三图静态门禁 100/100，
  NAV 主连通 97.54% / 97.68% / 97.14%，三图各 54 机位阶段实拍判废 0。
- R604：夜景天空盒真因修复（`sky_city_night2_hdr`，`dn` 改官方 `c4m1 up` 并整体提亮），
  三图重烘与 54 机位复拍完成，航拍浅灰平板消失。
- R605：三图门厅统一 4 刷胡桃木格栅；空调外机改冷灰派生模型。
- R610–R611：环境反射 `env_cubemap` 独立验证与材质分级调参；派生幕墙蒙版
  `city_comp3/5/7` 落地，避免复合石材反射噪点。
- R612：三图正式主线接入 16 点 `env_cubemap` 烘焙（BSP 约 59–63 MB）、
  NAV 尺寸补丁、gate 100/100、54/54 实拍判废 0。
- R613：电梯 / 闸门刷子实体功能修复；三图完整功能实测逐图通过，
  包括厅外呼梯、轿厢 6 按钮选层、闸 1 解锁呼梯、闸 2 解锁防火门自动开合；
  key54 54/54 + elev12 12/12 判废 0。
- R614：重打城市三关战役 VPK，包含三图 BSP / NAV 与每图 32 个 `.assets` 文件；
  `city_r613_campaign.vpk` 252,227,405 B、105 条目逐字节校验通过。
  详见 `reports/r614_city_campaign_vpk.md`。

### 地铁类（类型键 `metro`）三图

- R603 A 段：站厅白/米白瓷砖、水磨石月台、吊顶灯槽、玻璃安全栏、官方车厢、
  站名导视、海报、盲道、隧道管片与疏散平台；三图 gate 100/100、NAV ≥95%。
- R603 B 段 / Q4：三层枢纽（B1/B2/B3）、折返梯、可乘电梯、废车厢、
  侧巷与装饰锁门、站厅导视与售货机；三图 gate 100/100、NAV 98.52% / 98.72% / 98.25%。
- R606–R609：安全屋瓷砖化与净空、悬挂牌/柱列避让、行李与站名灯箱清理、
  站厅灯光白平衡与照度优化；三图 66 机位实拍判废 0，gate 仍为 100/100，
  NAV 主连通 98.61% / 98.62% / 98.66%。

## 三、当前精修阶段与全类型计划（R617 起）

**全六类后续精修主路线**（详见 `reports/r617_refinement_plan_all_types.md`）：

1. **阶段 0（立即）**：城市类 / 地铁类现有成果收口——城市类 `TruckPath01`、三图 216 全量实拍与战役包加载 smoke；地铁类 M26 第二废车厢 + 第二组真锁钥独立方案与全量实拍；
2. **阶段 1**：桥类（引桥/桥头堡 → 斜拉/悬索主跨 → 断桥撤离），补两岸背景、落地桥墩、桥头建筑与战役入口；
3. **阶段 2**：迷宫类（旧仓 → 地下泵房 → 深层泵房），从均质网格升级为分区空间、环路与可读机关；
4. **阶段 3**：田类（原麦田类，类型键 `wheat`；公路 → 旱作金色小麦/玉米/油菜/甘蔗轮作或 c2 梯形水田 → 雷雨谷仓；水田与麦田严格互斥），补谷仓/筒仓/水塔/农舍地标与暗部；
5. **阶段 4**：海岛类（码头 → 渔村 → 灯塔山脊），补海岸地形层次、灯塔内部与村落叙事；
6. **阶段 5（进行中）**：六类 18 图总回归、全量实拍、六套战役 VPK 校验、C# 控制台端到端自检与发布前隐私复扫。R624 已完成 18 图统一回归主体（18/18 冷生成编译 NAV、统一门禁、996 张实拍、六套 VPK、C# `--selftest`），但门禁/图纸/NAV 严口径/视觉与城市形状感知配楼等仍有真实债；GUI 端到端、整章战役与 R613 式功能实测尚未做，阶段 5 不签全绿收口。

每阶段遵循“先学习与设计卡 → 再实施 → 全链门禁/NAV/真交互/实拍 → 报告与提交”；
巡游（`cruise`）、天空岛（`skyisle`）仅保留为实验入口，不纳入正式 18 图验收线。

### 当前 Q5 收尾项（阶段 0 入口）

1. **地铁类 M26 独立方案**：第二废车厢与真锁钥门需先做离线平面 + NAV 试算，
   不得为了凑数硬塞与梯井/站名牌冲突的几何；
2. **城市类 `TruckPath01` 缺失小修**：记录在 R610 之后的已知遗留，按门禁 / 实体检查修复；
3. **地铁类视觉遗留**：候车带家具、材质反照率与局部高光按报告清单逐项复核；
4. 其余 Q5 收尾项以 `reports/r603_q5_batch2.md`、`reports/r603_m26_eval.md`
   与后续 R6xx 报告为准。

## 四、待办（Q6，TODO）

1. **全量实拍**：城市类三图（第 1–3 张图）每图 216 张；地铁类按既定标准补齐，
   不得以阶段 key54 / key36 冒充全量；
2. 全量 gate / probe 重跑与结果汇总；
3. 正式成果报告、实拍拼板与队列收口；
4. 最终 VPK / 战役包装更新与安装说明复核；
5. 最终 GitHub 全历史隐私复扫（本机用户名路径、密钥、截图残留、垃圾文件）。

> 用户已于 2026-12-23 明确允许推送；每次推送前仍需完成隐私复扫，推送仅 `git add`
> 本轮明确文件，禁止 `git add -A`。

## 五、仓库内容规则（R615 起）

- 只保留：现役生成器入口及其依赖闭包、当前 C# 控制台源码、现行文档与设计图纸、
  R600–R614 有效报告、固定夹具与材质定义；
- 移出：R1xx–R5xx 一次性探针与历史报告、旧 `Console/` 控制台、旧交付说明、
  运行时生成缓存与临时测试产物；
- 移出文件不永久删除：本地以 Move-Item 归档，仓库历史仍可追溯；
- 新脚本必须带中文注释；新报告必须写清证据路径、数字来源与验证口径。

## 六、验证入口

- 单类三关：`tool/build_type_campaign.ps1`
- 六类 18 图批量：`tool/build_all_15maps.ps1 -Types island,wheat,maze,highrise,metro,bridge`
- 单图链：`tool/chain_first_map.ps1`
- 静态门禁：`tool/gate.ps1`
- 三方审计：`tool/audit_15maps.mjs`
- 城市战役包：`tool/r614_pack_city_campaign.ps1`（历史 R614）；当前自包含重打用 `python tool/r619_pack_city_campaign.py` + 独立校验 `python tool/r619_verify_city_vpk.py`
- 桌面控制台：`tool/L4D2MapGenConsole/`（详见其 README）

## 七、R619 地图形状规划（2026-12-23 启动）

【用户要求】所有图不再一律方形，按玩法合理规划轮廓、减少用不到的死角。主代理裁定按六类分别设计轮廓并把形状覆盖率写入生成统计，详细口径见 `reports/r619_map_shape_plan.md`。

- **R619 第一阶段（已完成探针）**：新增 `tool/lib/map_shape.mjs` 与 `--map-shape auto|square|wide|tall|l|l2|i|h|oval`；高楼 c1/c2/c3=椭圆/哑铃/宽幅，田类 c1/c2/c3=椭圆/工字/椭圆（c2 覆盖率 85.98%、c3 改用可编译且材质 27 种的椭圆，见下），地铁=宽/高幅，海岛 auto→3:2 宽幅；蒙版轮廓统一走 `inRegion`/地形/边界墙，统计写 `.gen.stats.json` 的 `mapShape`。
- **【R619-M1 用户指令·材质升级提前为最高优先】**：六类精修均须先做材质盘点/升级再改几何与光照；田类先落地：c3 从崩溃的 wide 切换 oval 恢复 4 片田/2 农舍/1 谷仓与 27 种材质，四套地表/水面材质默认分辨率 512→1024 并重生成；后续按 `reports/r617_refinement_plan_all_types.md` 的 M-P0→M-P2 顺序推进城市/海岛/地铁/迷宫/桥类材质。
- **【R619-M2 材质实拍复验与修正】**：田类三关各 12 张作物重点机位实拍（`_r619_shoot\c{1,2,3}\run_material_v2.json`）。实测发现并修复 5 种作物 SMD UV 上下颠倒（油菜花冠埋地、水稻只见叶不见穗），修正小麦/油菜 VMT 染色过亮导致的高光溢出；复拍 36 张全部 ok，三关带实拍门禁 `shot.overexposed/shot.too_dark` 转 PASS、质量分均 100（20 PASS/2 NOT_MET/1 UNKNOWN/1 INFO；vvis 日志与农场材质家族/屋顶形式仍待收口）。详见 `reports/r619_m2_material_ingame_validation.md`。
- **【R619-M3 作物可读性、甘蔗落地与三关复验】**：全分辨率目检发现小麦源图集实为 2×2×512 格却被 4×4 硬切，导致麦丛被劈成直角板；同时旧 6×6×4 面过密过高。修正 `atlas_grid` 取样、收敛 5 种作物格数/株高/风摆，`coord2map.mjs` 旱作图补甘蔗近景田（c1 落地 72 株，c2 纯水稻 1301 株互斥，c3 椭圆无落点保持 4 田）；三关重新编译（vrad 平行警告 0）、重建对齐 NAV、重拍 18/12/12 共 42 张全部 ok，门禁三关仍 100 分（20 PASS/2 NOT_MET/1 UNKNOWN/1 INFO），过曝最差 1.12%/0.01%/0.99%、0 暗片。甘蔗仅 c1 落地与 216 全量待办如实列于 `reports/r619_m3_crop_readability.md`。
- **【R619-M4 城市地面材质 M-P0 升级与三图复验】**：新增 `tool/make_r619_city_ground.py`（全中文注释，周期 FFT 噪声+周期图块+周期差分法线，1024 BGR888+10 mip），重做城市地面 10 套反照率与 10 套法线（广场 2 首次补法线/人行道 3/沥青 3/路缘 1/斑马线 1），VMT 统一补 `$bumpmap` + `$phong`/fresnel 柔和高光；最初 `$envmap` 在未重编 vbsp 的 BSP 上被引擎忽略且 c1 重烘焙 cubemap 后仍报警，按主代理裁定移除 envmap 并实拍确认 console 警告清零。三图各 54/54 实拍 ok、0 判废，18 张拼板全部 Read 目检；三图 `gate_r619m4.json` 均 **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO，drawings 25/25、vrad 平行警告 0、曝光 worst 1.78/1.50/2.69%、暗片 0、NAV 97.54/97.68/97.14%），活动图片 492≤500。待办：城市 VPK 补入地面 10 套材质、全量 vbsp 重编再开 env_cubemap 湿夜反射、立面 M-P0。详见 `reports/r619_city_material_audit.md`。
- **【R619-M5 城市立面材质 M-P0 升级与三图复验】**：新增 `tool/make_r619_city_facade.py`，重做 9 组城市立面/幕墙/裙房/屋面/木格栅（`tower_clad`/`facade_concrete`/`brick`/`roof`/`shopfront`/`metal_panel`/`frame_alu`/`curtain_glass`/`walnut_fluted`）1024 周期无缝反照率+法线，`curtain_glass` 为 RGBA8888 真透明（经 v1–v5 实拍迭代裁定零低频图案）；26 文件同步 repo 与游戏 loose；三图各 54/54 实拍 ok、判废 0，重点站拼板 Read 目检通过；`gate_r619m5.json` 均 **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO）；活动图片 498≤500。待办：下一批窗玻璃/室内周期法线、城市 VPK 补入 M4 地面+M5 立面 26 文件、全量 vbsp 重编开 env_cubemap。详见 `reports/r619_city_facade_audit.md`。
- **【R619-M6 城市窗玻璃与室内材质 M-P1 升级与三图复验】**：新增 `tool/make_r619_city_interior.py`，以三图 VMF 实际引用为准重做 6 组主力材质（`window_glass`/`shop_glass` 反照率+法线周期无缝去斜带；`tower_win_lit_cool` 升级 1024×2048 焦外办公夜景；`floor_terrazzo` 无缝水磨石+细黄铜条；`wall_interior` 微水泥；`ceiling_tile` 冷白矿棉板+T 龙骨），亮度均值全部对齐旧版；16 文件同步 repo 与游戏 loose 且 SHA 一致；三图各 54/54 实拍 ok、判废 0，c1 全 9 站与 c2/c3 关键站拼板 Read 目检通过；`gate_r619m6.json` 均 **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO，曝光组均 83.25/83.10/83.33、0 暗片、NAV 97.54/97.68/97.14%）；M5 旧图 195 张归档 `_archive_r619_m5`，活动图片 499≤500。待办：6 个 active lit-window 变体 M-P2、f8 水磨石骨料对比度评估、城市 VPK 补入 M4+M5+M6 全量材质、全量 vbsp 重编开 env_cubemap。详见 `reports/r619_city_interior_audit.md`。
- **【R619-M7 城市亮窗六变体 M-P2 升级与三图复验】**：新增 `tool/make_r619_city_litwindows.py`，以三图 VMF 实际引用为准重做 6 张 UnlitGeneric 自发光亮窗（`window_lit_warm_hi/dim/sil`、`window_lit_cool_hi/dim/sil`；每图 144 面，warm_hi44/warm_dim40/cool_hi28/warm_sil12/cool_sil12/cool_dim8），从旧版 1024×512 DXT1 硬边矢量画升级为 1024×512 BGR888 未压缩“窗外看室内”焦外夜窗：暖色木饰面/书架/挂画/壁灯/会客沙发+茶几+落地灯、冷色线性灯带/磨砂隔断/工位/显示器/绿植、半拉百叶/斜臂台灯/抛光地面倒影/深色清晰窗框；亮度均值回标旧版（111.53/78.93/37.05/108.65/77.49/37.34，差 ≤0.03）；VMT 仅加中文注释不改键值不新增 envmap；12 文件同步 repo 与游戏 loose 且 SHA 一致（`COMPARE_FILES=12 MISMATCH_COUNT=0`）；三图各 54/54 实拍 ok、判废 0，Read 16/27 张拼板 + c1 24H 塔楼/霓虹酒店原图裁切确认亮窗内景可读、无黑块/过曝；`gate_r619m7.json` 均 **100/100**（23 PASS / 1 历史 fog NOT_MET / 1 INFO，组均 83.33/83.11/83.33、worst over 1.77/1.49/2.58%、最暗 43.36/43.61/42.53、NAV 97.54/97.68/97.14%）；M6 旧图 196 张归档 `_archive_r619_m6`，活动图片 496≤500，游戏临时 maps 6 文件回收站清理。待办：城市 VPK 完整自包含重打（补 M4+M5+M6+M7 全量材质并修正 `.assets` 挂载路径）、全量 vbsp 重编开 env_cubemap、其他类型材质 M-P1。详见 `reports/r619_city_litwindows_audit.md`。
- **【R619-VPK 城市三关自包含战役 VPK 重打】**：新增 `tool/r619_pack_city_campaign.py`（VMF/VMT 依赖闭包→标准 VPK 根路径 stage→`vpk.exe`→自动调用校验器）与 `tool/r619_verify_city_vpk.py`（`srctools` 逐字节 SHA256、BSP/NAV 魔数、独立重解析 VMF/VMT 闭包、脚本/元数据检查）。新包 `D:\L4D2_Work\_r619_city_vpk\city_r619_campaign.vpk` **455,581,477 B**、SHA256 `7BF64AE8…3C25ED6968`、**144 条目**（3 BSP+3 NAV+59 VMT+71 VTF+4 模型+1 VScript+3 元数据）；相比旧 R614 包（252,227,405 B、`maps/*.assets/` 非标准挂载路径、仅 32 文件/图）增 203,354,072 B，改为 VPK 根 `materials/`/`models/`/`scripts/vscripts/` 自包含闭包，覆盖 R619-M4 地面 8 组、M5 立面 9 组（`roof` 由 `tower_cap.vmt` 消费）、M6 室内 6 组、M7 亮窗 6 组全部 VMT/VTF。校验 `ALL_MATCH=True CUSTOM_CLOSURE_OK=True`，`ENTRIES 144/144`、`VMT_CLOSURE 59/71 引用 71、official_vtfs=9、orphans=0、missing_deps=0`；三图 BSP/NAV 与 R613 干净基线逐字节一致且 NAV 头匹配（62,264,768/15,286,622、59,396,744/16,601,674、63,397,980/16,182,346 B）。三图 `urban_random.nut` 仅 `SEED_HINT` 两行不同（2001/2002/3004），包内统一采用 c1 规范版并在安装说明披露。**重要告警**：R613 VMF/BSP 仍含错误官方模型路径 `models/props_de_prodigy/wood_pallet_01.mdl`（22/图）与 `wood_pallet_debris_01.mdl`（18/图），官方实际为 `models/props/de_prodigy/...`；已在 `tool/coord2map.mjs` 修正 3 处生成路径，但本批未重编旧 BSP，故 `EXTERNAL_REFS_COMPLETE=False` 并写入安装说明/报告，留待下一次全量 `vbsp` 重编消除。本批未安装进游戏 `addons/` 实测（只读游戏资源、未启动游戏/未编译）。统计 `reports/r619_city_vpk_stats.json`，报告 `reports/r619_city_vpk_audit.md`。待办：全量 vbsp 开 `env_cubemap` 湿夜反射+修模型路径、其他类型材质 M-P1、Q5/Q6 技术债与 216 全量实拍。
- **【R619-M8 海岛类 M-P1 材质升级与三关复验】**：新增 `tool/make_r619_island_materials.py`（全中文注释；周期 FFT 噪声+环绕绘制+周期差分法线；1024² BGR888 未压缩 VTF），落地 13 张反照率 + 12 张法线 + 14 个 VMT（`coast_grass/coast_grass_b/coast_moss/coast_dirt/coast_rock/coast_cliff/coast_sand/coast_terrain` WVT、`lighthouse_white/red/glass/metal`、`dock_wood`、`island_ocean`）；仓库与游戏 loose 39 文件 SHA256 全等（`COMPARE_FILES=39 MISMATCH_OR_MISSING=0`）。`tool/coord2map.mjs` 接线地形/路床/海面/灯塔/码头/安全屋与 synthHouse 立面轮换，`build_type_campaign.ps1` 恢复海岛建筑/广场/道具/全量池并调 `fogmaxdensity=0.85`，`tool/r567_visual_probe.py`/`tool/cli/mat.mjs`/`tool/qprobe.py` 适配海岛家族与海面液体正则。三关正式构建 BSP 20,010,324 / 21,538,296 / 21,655,568 B、NAV 3,776,669 / 5,264,195 / 4,952,743 B（主连通 100/100/100%，comps=1）；c1 `far_slope` 经四轮机位定位（前三次下视 mean=33.83/26.0/34.2 失败归档，第四次按 320u 邻域高程极差≤60u 选 `(2350,-788,z385)`，下视 mean=70.7），三关各 54/54 实拍 ok、判废 0，带实拍 gate 均 **100/100**（23 PASS/0 NOT_MET/0 UNKNOWN/1 INFO）。**主代理裁定：M8 仅对材质包与工程门禁收口，不对海岛整体视觉签通过**——拼板目检暴露平地 256u 六材质硬哈希棋盘格、草地贴图贴纸感、车辆/木箱/轮胎/招牌悬空倾斜、广场路面黑缝锯齿、c2 `high_vista` 穿墙、建筑黑窗立面、c3 灯塔/码头主景被遮挡，已登记 `R619-M8b`（P0，排在 R620 前）。报告 `reports/r619_island_material_audit.md`、统计 `reports/r619_island_m8_stats.json`。
- **【R619-M8b 海岛视觉整改·已完成】**：全六项落地——① `coord2map.mjs` 删除 256u 六材质硬哈希，改 1600–2600u 三相位连续低频场（草地三变体/峰值露岩/低洼林下土），海岛 UV 尺度 0.55→0.90；② `make_r619_island_materials.py` 重做 `coast_grass`/`coast_grass_b`/`coast_moss` 三张低对比细草/蕨/苔（无白花图章、小湿石收敛，均亮集中 46.4–48.7、p5–p95 带宽 65.4/44.4/48.1→30.8/26.5/20.3），39 文件（13 反照率+12 法线+14 VMT）repo/游戏 loose/清单 MD5 全一致、普通 coast 22 文件差异 0；③ 道具/车辆按 MDL hull_min/max 五点足迹落地+海平面护栏、坡度阈值+pitch、自动池白名单，prop_dynamic 三关 2→0、道具/车辆数量显著收敛；路面切片 128→96u、UV 0.25→0.55、两侧 24u `coast_dirt` 路肩楔封黑缝；④ 机位剔除墙/树/棚架/硬化铺装，c3 修正 `dock_wood` 聚类把安全屋木墙误当真码头的 bug（低位 z≤100 簇优先），灯塔/码头站改用观景台崖沿 `(-2962,0,499)`/`(-2962,175,502)` 同框拍到红顶灯室+木栈桥+救生艇、海岸站换东岸 `(2038,-1488,70)`，三轮侦察 24+18+12 张归档；⑤ 三关重建/NAV/实拍/gate 闭环：各 54/54 实拍 ok、判废 0，`gate_r619m8b.json` 均 **100/100**（23 PASS/0 NOT_MET/0 UNKNOWN/1 INFO，组均 104.02/107.04/102.51、最暗 52.02/55.79/48.94、过曝 worst 0.42/0.30/0.31%、NAV 主连通 100%、mat dominant 19.32/17.38/20.97%）；27 终版拼板 26 张直接 Read + c2 lighthouse 用同坐标旧 M8 拼板与终版亮度 91–133.2/gate 佐证；⑥ 侦察 64 图归档后活动 `_r6*` 图片 496≤500，本地提交不 push。残留质量债：草坡位移三角接缝细线、砖房暗窗立面、c3 `far_slope` 实为石板观景台、c2 个别构图；详见 `reports/r619_island_visual_audit.md` 与 `reports/r619_island_m8b_stats.json`。
- **【R620 地铁地下壳并集非矩形·已完成】**：`tool/lib/metro.mjs` 删除旧整块 3:2 底板/顶板/填实/四周墙，新增 `metroUnionRects`（坐标压缩+同行合并）与 `metroPerimeterWallBoxes`（沿并集外边界逐段 64u 向外封边墙+凸角补洞），按「四站厅外皮 ±(HW+40,HD+40) + 三段 L 形隧道走廊带 TW+40=160u + 竖井」10 源块压成 13 个互不重叠矩形铺底/顶/填实与 53 段封边墙；站厅非隧道侧砌实墙仅真接隧道面开洞，旧检修门台阶、施工围挡/角灯、开放层 8×8 顶灯全退休并统计置零；`tool/coord2map.mjs` 新增 metro 足迹/9 点折线/站厅判断（`_metroFoot/_metroPath/_inMetroFoot/_inMetroHall`），禁用街面贴花/导向箭头/sideRooms/FIX319 梯/collectedRoads/城市中心尸潮，规格实体与物资改沿折线并集内取点，丧尸按站厅月台+隧道带重采样，合成路网保留 rng 消耗但跳过出笔刷，`.gen.stats.json` 写 `metro.shell`；`tool/lightprobe/r526_shoot36.ps1` 修复 AsHotplugCtrl 0×0 隐藏前台窗口导致的 Focus-Game 误判。三关全链：并集足迹 11,100,688 / 11,650,186 / 12,221,904 u²（包围盒 66,775,941 u²，省空腔 **83.4% / 82.6% / 81.7%**，验收 ≥30%），离线 `audit_r620.py` 三关 `pass=true`、并集外点/笔刷实体/非密封件均 0（仅 nodraw+skybox 密封件 214/161/167，z<0 点实体 492/487/494、笔刷实体 32）；正式 BSP 13,668,072 / 13,824,688 / 13,924,880 B（SHA256 `4205820E…372A869B` / `84C599D1…2C1A9BE2` / `9984CA8B…F44B9DAD`）、NAV 1,005,913 / 956,425 / 1,162,279 B，主连通 **98.55% / 98.13% / 99.15%**（areas 1590/1495/1651，comps 9/11/10，r494 严格 `comps>8` 历史 FAIL 已披露）；安全屋离线审计四 pass 全 true；三关 66 机位经射线净距+道具净距重定版（`plans/metro_cN_plan66.json`，全 18 拼板 Read 目检无黑屏/漏天/穿帮，H1_01/H3_01 前向站台方柱入镜已记录）；三关各 66/66 实拍（本地诊断判废 2/1/0，官方暗片 0、过曝 worst 18.16% / 19.52% / 16.77%），`gate_r620_cN.json` 均 **100/100**（22 PASS+1 历史 `visual.family_ok` NOT_MET+1 INFO），metro 探针 14/14 `checks_fail=0`；旧 `_r608_metro_c1`、`_r619_city_mat` 与 c1 迭代诊断图共归档 423 张至 `_archive_pre_r620`（未删），活动图片实点 447≤500。报告 `reports/r620_metro_union_shell.md`、统计 `reports/r620_metro_union_shell_stats.json`。下一项 R621。
- **【R621 迷宫类轮廓蒙版·已完成（本地 commit `8d64f5a`，未 push）】**：`MAZE_SHAPE=l/cross/ring` 切掉左上 49 格/四角各 16 格/环带与核心 48 角袋；active 176/161/177、切掉 21.78/28.44/21.33%、route audit 全 pass。正式 BSP 15,099,716/15,515,568/25,297,324 B，NAV 主连通 100%×3；三关各 66/66 实拍 ok、判废 0，18 拼板全 Read；`gate_r621_cN.json` 85/85/85（材质种数 7–9、family 仅 structure、roof_form 0 与 sidecar 缺项 UNKNOWN 如实披露）。详见 `reports/r621_maze_shape_mask.md`、`reports/r621_maze_shape_mask_stats.json`。
- **【R622 桥类 T 形岸台与窄河床·已完成】**：`tool/make_bridge_alone.py` 删除旧 3332u 宽方形背景台板/封壳，改为两端 T 形岸台（全宽 1,684u、外伸 448u）+ 中段窄河床（宽 1,460u），`shell(total)` 同步收紧至 T 形外缘 16u，新增 `sloped_slab_x / slant_top_y` 以八角顶点+外法线校正做 54° 陡坡护岸与塌落斜板，修复 NAV 平行孤岛与下坡负体积；`HAZARD_MAT` 由不存在的 `maze_ascent/hazard_stripe` 改为 `coord2map/hazard_stripe`，断口斜板恢复 `PARAPET_MAT`（c3 洋红真因是警戒条缺材质，早期误判斜板阶段作废并归档）；`tool/build_type_campaign.ps1` 修正 BSP 包围盒/模型审计输出捕获 `.Out`→`.Lines`。三关可见包围盒 **33,266,688 / 34,972,672 / 34,972,672 → 16,166,400 / 17,028,608 / 17,028,608 u²**，压缩 **51.40% / 51.31% / 51.31%**，有效填充 **89.54% / 89.06% / 90.23%**（≥85%），桥轴结构占比 **15.35/14.11/15.07% → 31.60/28.99/27.52%**（2.06×/2.05×/1.83×）；独立 NAV 主连通 100% / 98.53% / 100%（areas 121/476/167）；三关各 66/66 实拍 ok、判废 0，18 拼板全部 Read 目检，洋红扫描 0，`gate_r622_cN.json` 均 **80/100**（12 PASS / 5 NOT_MET / 3 UNKNOWN / 1 INFO，结构项如实披露）；活动图片 229≤500，本地提交不 push。详见 `reports/r622_bridge_landscape.md`、`reports/r622_bridge_landscape_stats.json`。下一项 R623。
- **【R623 海岛类有机轮廓与灯塔锁岬角·已完成】**：新建 `tool/lib/island_outline.mjs`（184 行，全中文注释）提供归一化轮廓场 `peanut / crescent / cove`；`tool/lib/terrain-proc.mjs` 增加有机轮廓地形分支（`s<=0.982` 满高、`0.982~1.008` 落海床、岬角高斯肩台）；`tool/coord2map.mjs` 接入 `--island-outline`、`inRegion` 轮廓裁剪、灯塔岬角搜索与 `stats.islandOutline`；`tool/build_type_campaign.ps1` 绑定三关参数。三关陆地面积 **17,064 / 22,482 / 23,317 m²**、岸线 **719 / 717 / 792 m**、紧凑度 0.415/0.549/0.467、岬/湾 **2/2、2/1、3/2**、相对方形省 **64.7% / 53.5% / 51.8%**；灯塔落在东北双瓣主岬/东南月牙岬/西侧三岬之西岬，`fieldS` 0.9385/0.9348/0.9351、环塔均陆上。正式 BSP **22,402,352 / 23,183,520 / 21,692,868 B**，独立 NAV 主连通 **97.97% / 98.55% / 99.26%**（areas 3008/3593/3399，comps 12/21/15 触发 r494 严口径 `comps>8` FAIL 如实披露）；三关各 **54/54** 实拍 ok、判废 0（c2 重定广场站与 `far_slope` 下视 pitch14；c3 首轮 gate92.5 四张下视暗片，修 `glass_house/shoreline/high_vista/far_slope` 下视及 `lighthouse` 前向并全 54 重拍），15 张最终拼板全部 Read 目检；`gate_r623_cN.json` 均 **100/100**（23 PASS/0 NOT_MET/0 UNKNOWN/0 MISMATCH/1 INFO，组均 100.46/104.09/100.02，最暗 58.78/44.91/44.68，过曝 worst 1.05/1.13/0.95%）；活动 `_r6*` 图片 450≤500，本地提交不 push。遗留：c3 灯塔/玻璃屋旁东侧巨大黑窗邻楼仍遮挡塔侧、c3 码头左/后为峡湾暗壁、c1 灯塔基被前景坡遮约 1/3、黑窗砖楼/外挂斜板/草地网格缝等 R619-M8b 存量视觉债、R617 灯塔内部/船终局未实现。详见 `reports/r623_island_outline_lighthouse.md`、`reports/r623_island_outline_lighthouse_stats.json`。下一项 R624。
- **【R624 六类 18 图全量回归·工程收口但不是全绿验收】**：统一冷生成→正式编译→NAV→门禁→实拍→六套 VPK→C# `--selftest`。18/18 构建成功，总计 VMF **99,639,418 B**、BSP **438,713,692 B**、NAV **67,386,976 B**；18 图统一门禁 417 项：PASS **339** / NOT_MET **42** / UNKNOWN **18** / INFO **18** / MISMATCH **0**，100 分 11 图（metro/wheat/island/城市 c1+c3）、85 分迷宫 3 图、92.5 分 city_c2、80 分桥 3 图。r494 严口径 NAV 仅 6/18 通过（bridge×3、maze×3）；metro/wheat/island/city 12 图主连通 97.02–99.26% 但 comps 9–84>8 已如实披露。实拍 canonical **996 张**（桥/地铁/迷宫 66×3、田 18+12+12、海岛 54×3、城市 key54+elev12×3），本地判废 **995/996**（metro_c2 `HUB_B3A_右` 偏亮诊断；官方 gate 100 分且人工目检非死白，差异保留）；91 张最终拼板全部 Read。城市形状专项：seed 2001 oval(mask22,覆盖率79.34%)、2002 h(mask3,75.65%)、3004 wide(66.67%)，solid 6031/5481/6505；`drawings` 均 23/25，D2.1/D5.5 仅 4/2/2 栋配楼（<6）失败；`fog.end/短边` 0.487/0.487/0.489<0.55；c2 官方暗片 1 张 mean=36.23 → 92.5 分。新写 `_r624_work/make_nav_polys_r624.py` 补 `nav_polys.json`，城市探针三图均 15/16（仅 P10 gate_full NOT_MET）；c2 h2、c3 w 机位重拍修复票亭贴脸/旧黑墙/全黑大堂，c3 新 elev12 拍到真实呼梯金灯+2×3 轿厢按钮。六套 VPK：**1,008,601,492 B / 368 条目**，逐条目 SHA256 一致；告警 metro/city 各 2 冲突、city 3 条官方 buildings 贴图引用缺失。C# `--selftest` exit0（六类型/天气6/时间5/参数表28），但 GUI 端到端与 R613 式功能实测未做。活动 `_r6*` 图片 181≤500；失败/旧图归档 `_archive_pre_r625`；详见 `reports/r624_full_regression.md`、`reports/r624_full_regression_stats.json`。下一批 P0：城市形状感知 ≥6 栋配楼、雾衰减、c2 暗片/c3 车顶遮挡；P1：四类 NAV 孤岛与视觉结构项；P2：打包告警、GUI/战役/功能实测。
- **【R625 城市形状感知配楼 ≥6 栋与图纸 25/25·队列目标完成、城市仍未全绿】**：`tool/lib/city_center.mjs`（+100/−21，全中文注释）把固定 6 锚点升级为「锚点优先 + 120u 放射网格确定性就近重定位」：`validateTowerCenter` 对实际建筑平面外扩 24u 做 3×3 `inRegion` 采样并保留离塔心/纸边界/路线/障碍净距，入口与招牌朝向改按适配后真实塔心向量计算，落位与 `adaptation` 统计记录 `shapeAdapted/anchorWhy/shiftU/placedDx/Dy` 等追溯字段；未改图纸/门禁/NAV 阈值。三城冷生成各 **6 栋实体配楼（18/18，名称唯一且均有 podium）**，适配 **2/4/4 栋**：c1 SW-1 移120u、SE-1 移840u；c2 NE-2 600u、NW-1 720u、SW-1 1087u、SE-1 509u；c3 NE-2 360u、NE-1 2770u、SW-1 120u、NW-2 2531u，c3 NE-1/NW-2 门脸按真实方位改朝 E/W。`drawings_r625` 三图均 **25/25（合计 75/75）**，D2.1 `towers=6`、D5.5 名称唯一全部 PASS；最终 BSP **65,738,824 / 62,167,448 / 54,308,652 B**、NAV **10,102,899 / 18,449,776 / 11,904,877 B**（与 patched SHA256 一致）、三图编译 **473.4/316.4/302.6s** 均 exit0；`final_gate_city_cN.json` 三图均 **100 分**（23 PASS/1 NOT_MET/1 INFO/MISMATCH0；唯一 NOT_MET 仍为历史雾 0.487/0.487/0.489<0.55）；key54+elev12 实拍 **198/198**（54+12×3）全通过、官方暗片 0/54、过曝 worst 0.48/0.54/1.07%，18 张拼板主代理全 Read（c1/c2 票亭/黑墙/暗片问题不复现；c3 entry_close 车顶局部遮挡仍在，转 R626）；NAV 主连通 96.73/97.60/97.36%，r494 严口径 comps 85/77/82 仍 FAIL、city probe 15/16（仅 P10 因雾 NOT_MET）。报告 `reports/r625_city_shape_towers.md`、统计 `reports/r625_city_shape_towers_stats.json`；活动 `_r6*` 图片 397≤500、无进程/游戏残留，本地提交不 push。下一项 **R626 城市雾衰减 + c3 车顶遮挡收口**。
- **【R626 城市雾终下限补齐与 c3 入口遮挡消除·队列目标完成、三城门禁 24 PASS/0 NOT_MET/100 分】**：`tool/coord2map.mjs`（+61/−1，全中文注释）两处改动且未改门禁/图纸/NAV 阈值：① 在全部几何（含地形层）装配后、`doc.toString()` 前新增 city 夜景「雾终终检(R626)」，用最终 `doc.audit.maxCoord` 算短边，若 `fogEnd<0.60×短边` 则 `fogStart=0.30×newEnd`、`farz=max(old,ceil(newEnd/0.95)+16)` 且只替换唯一 `env_fog_controller` 的 `fogstart/fogend/farz`，断言实体数必须为 1，侧车写 `fogFloorFinal`；实测 c1/c2 短边 14926u（maxCoord7463）下限 8956u、雾 2181~7271→2687~8956、farz7670→9444，c3 短边 14854u（maxCoord7427）下限 8912u、雾→2674~8912、farz→9398，三图 `fogEndRatio=0.600`、`patchedEntities=1`。② c3 入口 SUV（`suv_2001.mdl`/`prop_car_alarm`，距机位 97u）处理为保持原机位与 RNG 消费次数：seed=3004 在机位 6m 净空圈内仍计 `vehicleCounts`/`occAdd`/`placedV` 且 `stats.r626EntryClearSkipped++` 后 `break`，不落地实体；实测跳过 0/0/1，c3 VMF SUV/报警车引用 1/1→0/0，c1/c2 VMF 字节与 R625 相同，c3 少 178 B。三图冷生成+16 点 cubemap 注入 exit0；正式 BSP **65,865,516 / 62,238,336 / 54,328,448 B**（较 R625 +126,692/+70,888/+19,796）、NAV **10,102,889 / 18,446,781 / 11,916,102 B**（c1/c2 与 R625 同，c3 +11,225；patched 与最终 SHA256 一致）；编译 462.4/312.7/299.6s exit0。`final_gate_city_cN.json` 三图均 **100 分、25 项=24 PASS/0 NOT_MET/0 UNKNOWN/0 MISMATCH/1 INFO**（唯一 INFO 为既有 facade_coverage 降级；`fog.end/短边` 0.600×3 PASS，`fog.end/farz` 0.948 PASS）；官方 `shot.too_dark` **0/54×3**（最暗 40.41/40.15/42.68），过曝 worst 0.48/0.55/0.80%，图纸 25/25×3、城市探针 **16/16×3**（P10 转 PASS），NAV 主连通 96.73/97.60/97.36% 且 r494 严口径 comps 85/77/82 仍如实 FAIL；key54+elev12 全重拍 198/198、六批 `FORMAL_BSP_UNCHANGED=True`，18 拼板主代理全 Read（c3 entry_close D1/D4/D6 米色 SUV 车顶彻底消失、原机位玻璃幕墙/紫红灯带完整，三图无新增黑屏/炸白/穿模）。活动 `_r6*` 图片 620→**486≤500**（旧/试拍 134 张走回收站，无永久删除）；无进程/游戏残留，本地 commit 不 push。详见 `reports/r626_city_fog_entry_close.md`、`reports/r626_city_fog_entry_close_stats.json`。下一项 **R627 P1 NAV 孤岛治理+视觉结构项**。
- **【R618 收口·田类改造复核 + 海岛 c3 灯塔室内终局/新码头全链验收 DONE（已提交）】**：田类三图沿用 R627 最终结果（三图 gate 100/100、23 PASS/0 NOT_MET/0 MISMATCH/1 INFO，NAV 2771/3036/3061 区 1 块主连通 100% outside 0；c1 dry 4 田 wheat410+corn72+sugarcane72，c2 paddy 3 田 9 级 rice1301、wheatFields0，c3 dry 4 田 wheat162+corn234+rapeseed162，互斥 false；金色小麦均值 RGB 207.0/161.1/62.2，2×2 图集 `atlas_grid=2`）。海岛 c3 迭代3落盘：`FinaleRelay` 去 `StartDisabled=1`、灯塔室内暖灯 255 205 150 90 / dist340 且 `_useLhFinale` 不生成 `env_glow`、新码头 (1420,-1775)→(1720,-1775) yaw0 甲板顶 z60、救生艇 `boat001.mdl` (1740,-1900,58) 侧靠、海蚀柱 `_dockGuard` 150u 净空；VMF 9,373,050 B → 编译 64.11 s（vbsp 3.91/3 次、vvis 1.28、vrad -both 58.92，raw BSP 21,616,564 B）→ 字典修复 BSP 23,108,500 B（SHA 2A68…F865）/ NAV 4,141,321 B（SHA D1CF…9348，生成态 3373/14/23 → 剪枝 3350 区/1 块/100%/outside0）。室内三探针暖墙电台可读；无人工 relay 功能实测 PASS（READY 16.8 s，pre 0/trig 0/post 1，console “Going to intermission” 1、fatal-like 0，8 张 g00–g07）。54 机位初始全拍后官方 `shot_score` 判 5 张过暗，主代理仅调 5 台朝向重拍（`glass_house/下` 二改朝海 84.80），终版 54/54、wrapper mean 47.0–161.8、官方暗片 0/54 最暗 48.02、过曝 worst 0.93%、整组 97.66；主代理 Read 全部 9 站拼板+前视总览+功能拼板。最终 gate **100/100**、24 项 23 PASS/0 NOT_MET/0 UNKNOWN/0 MISMATCH/1 INFO（NAV 3350/1/100%/0、材质 17.04/45.46/25、brush 18.4%/124.7、portals 8678、door 56u、vrad 平行 0）。island VPK 重打 221,995,888 B / 65 条 SHA A7EA…0B18、ALL_MATCH True、missing 0；六包汇总 1,113,485,728 B / 412 条、6/6 ALL_MATCH。证据 `_r618_work\dictfix\gate_r618_final.json`、`r618_final_closeout.md`、`r618_final_closeout_stats.json`、`_r631_pack\six_pack_summary_r631.json`。风险：`FinaleRelay` 去 StartDisabled 属生成器共用改动，其他旧 BSP 未重建，已加 **R633 READY** 复核。
- **【R636 自制材质/模型入库与打包/生成源仓库优先·已完成】**：`.gitignore` 放行 `/models/`、`/scripts/vscripts/urban_random.nut` 与 `materials/` 下自制 `.vtf`；新增 198 个素材/模型/脚本文件（534,844,892 B：172 VTF + 6 VMT + 19 模型文件 + 1 VScript），含原库外 155 VTF、`wheat_c3.assets` 缺失 33 项、city 空调外机 4 模型、bridge `hazard_stripe` 2 文件、decal 1 VTF，并补齐 `island_damp` 引用 `island_sand` 3 文件使 131 个 VMT/187 条本地依赖 0 缺口；`tool/coord2map.mjs` 与 `tool/r631_pack_final_campaigns.py` 改仓库素材优先、仓库缺失才回退 generated/assets；六包重打 1,121,879,026 B / 418 条，6/6 `ALL_MATCH=True`、`warnings_clean=True`，317 条材质/模型 manifest 全部源自仓库且哈希一致，`materials/coord2map/` 条目 39/12/73/14/125/55 不降；wheat/maze/metro/bridge 四包 SHA 与 R635 相同，island/city 仅 `readme_install.txt` 文案差 2 B；生成器仅 `node --check` 与静态审计未完整实跑。详见 `reports/r636_self_made_materials_upload.md`、`reports/r636_self_made_materials_upload_stats.json`。
- **【R637 仓库优先生成链干净克隆端到端复现·已完成】**：R636 披露生成器仅 `node --check`/静态审计；主代理复核发现干净克隆虽已带 `models/props_foliage` 作物模型，`tool/coord2map.mjs` 的田类就绪检查仍只看 `tool/generated/farm`，会误调用 `tool/make_r618_farm_assets.py`，而该脚本在检查仓库模型之前就要求 `bin/studiomdl.exe`。本轮修复：① `coord2map.mjs`（+11/−2，全中文注释）按 5 种作物逐套检查 `mdl/vvd/dx90.vtx`，仓库 `models/props_foliage` 齐全即跳过资产编译脚本，缺失才回退 `tool/generated/farm` 并现编译；② `make_r618_farm_assets.py`（+19/−5，全中文注释）新增 `REPO_MODELS` 真源，仓库三件套齐全时直接复制到生成缓存与游戏 loose、不调 studiomdl，仅真正需要现编译时才检查 studiomdl。隔离复现：`git archive HEAD`（1ab145b）解出 657 文件干净影子仓库（无 `tool/generated`）+ 仅硬链接 42 个官方 VPK 的隔离 fake game（无 `bin`、无旧 loose）；按 R626 正式参数冷生成 city_c1 exit0 后注入 R610 16 点 cubemap，VMF **11,118,622 B / SHA256 5C30B9F1551AF5C1DDD102B24A59DFC0DB99C31199AB2D6175727627AE3474A9** 与 R633 最终 VMF 逐字节一致；按 R627 正式参数冷生成 wheat_c3 exit0，VMF **4,274,533 B / SHA256 A4D70ACC3A5AE6F2834D948A5C643A4022D505DD17587043CBC0F552F32445A8** 与 R635 最终 VMF 逐字节一致，全程未创建 `tool/generated`、日志无“田类资产自动生成失败”。生成 `.assets` 校验：wheat 42 文件 61,586,860 B 中 41 个自制材质/模型 41/41 源自仓库且哈希一致 + 1 个 VScript；city 32 文件 12,654,828 B 中 25 个自制材质/模型 25/25 源自仓库且哈希一致 + 6 个 `ensureCityNightSky` 现生成的夜景天空盒包装 VMT（1,194 B，沿用 R636 kind=asset 口径不计自制材质）+ 1 个 VScript；fake game 落盘 19 个模型文件均来自仓库。补充直测 `make_r618_farm_assets.py --game fakegame` exit0，无 `bin/studiomdl.exe` 仍完成，5 种作物均 `skipped=true, source=repo`。真实仓库与真实游戏 loose 零改动、无编译/游戏进程残留；未重编 BSP/NAV/重打 VPK（本轮不改生成结果）。详见 `reports/r637_repo_first_e2e.md`、`reports/r637_repo_first_e2e_stats.json`。
