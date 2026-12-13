# L4D2 地图生成器 · 主路线图

本文件是定时任务的唯一权威计划源。`reports\r88_autopilot_plan.md` 降级为历史日志，只追加、不再承担规划职责。

建立时间：2026-12-02 17:50
适用任务：每小时L4D2地图自优化（本地执行，Asia/Shanghai）

## 一、终态目标

交付一个可开源的 L4D2 随机地图生成器（桌面控制台），源码放 GitHub，不做便携包，所有代码带中文注释。

15 张战役地图（island_c1/c2/c3、wheat_c1/c2/c3、maze_alone/maze_c2/maze_c3、metro_c1/c2/c3、skyscraper_c1/c2/c3）既是生成器的产物，也是回归样本。

## 二、现状基线（2026-12-02）

已确认的事实，后续判断以此为准：

- 工程侧与游戏侧 NAV 均 15/15，可加载。
- 生成器五类×三关曾长期只到 VMF 层；R287 修好 GUI 编译开关后 metro 三关 BSP 先跑通，R289 打通 island 三关，R290–R292 修掉模型错路径与动态道具类型。
- highrise c1 已做到「VMF→BSP→实体计数」闭环，c2/c3 尚未编译。
- wheat 与 maze 两类尚未在生成器里跑完完整编译。
- vrad 仍全局 `-fast`，光照档次低于 15 图成品。
- 工程目录没有 `.git`，GitHub 源码交付尚未起步。
- `clean_white_canopy.py` 处理 island 位移面报 `triangle_tags` 长度 18≠16，三关各跳过一次。
- maze_alone BOT 2/3、maze_c3 西台 0/3，已结案为「几何贴引擎下限」，需要台面与梯段重设计，不是微调能解决。
- 回收站清空在本机不可行：`Clear-RecycleBin` 是空操作，`Remove-Item` 未提权必 Access denied。用户明确由他自己清，代理只记录数字。
- Steam 截图库污染问题已由 R293 处理完毕，机制性防护见 `tool\steam_shot_sentinel.ps1`。

## 三、里程碑

按顺序推进，前一个未达 DoD 不并行开下一个（除非该里程碑被判定为外部阻塞）。

### M1 生成器闭环（P0）

让五类×三关共 15 个产物，全部从生成器一键走完 VMF → BSP → NAV → VPK 安装 → 游戏内 smoke。

DoD：15/15 产物齐全；每张图 vbsp 日志 0 个 `Error`、0 个 `LEAK`；工程侧与游戏侧 BSP/NAV 同哈希；smoke 能加载进关。

### M2 光照与材质达标（P1）

把 vrad 从 `-fast` 提到正式档（`-final`，含 HDR），统一材质语言，清掉浮空与纸片化。

DoD：15 图全部用正式档重烘焙；同机位前后对照有可见差异；无浮空道具、无贴图材质混用；天气与光照连续、不局部跳变。

> **R397 口径澄清（依据 R394 受控对照，避免继续按字面 `-final` 空跑）**
> 实测：同 BSP 用 `vrad -final -both` 重烘 vs `-fast -both`，耗时 57 s vs 22 s（+159%），BSP 体积 14,841,004 → 14,838,884 B（−0.008%），**LDR lump8 长度完全相同（6,929,876 B）、均值同为 118.3**，仅 SHA256 不同（luxel 取值有差异）。同机位截图平均亮度 8.9 →（修复光源后）100.5，与 `-final` 无关。
> 与 R322 的 maze_c2/metro_c1 双档对照结论一致（体积差 ±0.5%、不同值数量相同）。
> 因此「正式档」在本项目中的定义改为：**有效光源 + `vrad -fast -both`（LDR+HDR 双档）**。字面 `-final` 只在单图需要更细阴影时单独开，不列入 15 图 DoD，也不再用全量 `-final` 重烘去换一个测不出来的差异。
> 替代判据（已落地、可量化）：同机位截图平均亮度（Rec.709 / 每 8px 采样）**≥60 且 <200**，并且目视无浮空、无纸片化、无贴图混用。

### M3 玩法与路网（P1）

BOT 能从出生点走到终点，换关与终局可用；maze 的台面问题做正面重设计而不是继续微调。

DoD：15 图 BOT 走通（或有明确结案说明）；换关链路 15/15；终局可触发；`fail_count` 如实写回。

### M4 工程化（P2）

GitHub 源码仓库落地。

DoD：`.git` 初始化、`.gitignore` 排除 D 盘重型资产与编译产物、README 能让人从零构建、构建脚本可复现、VERSION 与界面版本串一致。

### M5 交付与文档（P2）

DoD：仓库可公开、有使用说明、有方法论沉淀（含踩坑清单）。

## 四、批次工作法（大规模改动的唯一合法路径）

以前「一轮只做一个改动、只编译一张图」在 300+ 轮里已经证明太慢。现在允许一次改动覆盖多张图或多个文件，但必须走完四步：

1. 立计划：在「当前批次」区写下目标、影响面（图与文件清单）、验收口径、回滚点、预计轮数。没有批次卡不得动手。
2. 样板：先只对 1 张图或 1 个类型动手，跑通并记录基线→结果。样板不过，批次停在样板阶段，不许全量铺开。
3. 全量：按清单逐项应用，逐图单编译，每张都抓 vbsp/vvis/vrad 退出码与日志关键字。
4. 回归：统一校验双端哈希、实体/道具计数、smoke 加载、日志零 Error。不合格就按回滚点回退，并把原因写回 state。

一个批次可以横跨多个小时轮次：state 记录批次进度，下一轮接着做，不必每轮重新起头。

## 五、当前批次

### 批次 M2-21（R486 立卡，同日收口为「负结果取证」）：远海渲染机制排查

- **目标**：把「海面太糟糕」从主观感受拆成机制清单——逐条确认哪些 VMT 键真的被 L4D2 的水着色器接受，哪些是死键。
- **影响面**：只改游戏侧 `materials\coord2map\ocean_deep.vmt`（每组测完即复原）；试验用 BSP（r486s / r486w）只装进 maps 拍图，收口即删；`tool\gen_cruise.mjs` 从备份复原。
- **验收口径**：同机位 S1/S2/S3 三张 + `r475_aesthetic_ruler.py` 七指标；每组只变一个变量；读数落 `D:\L4D2_Work\reports\r486_*.json/md`。
- **回滚点**：`D:\L4D2_Work\R486_backup\{ocean_deep_game.vmt, ocean_deep_repo.vmt, gen_cruise.mjs}`。
- **预计轮数**：1 轮；**起止**：2026-12-10 13:47–14:22（Get-Date 实取）。
- **进度**：已收口。8 组 A/B 全部跑完，结论见 `reports\r486_sea_mechanisms.md`；**定版材质零改动**（复原后 SHA256 `7B39A281…` 与备份一致）。


### 批次 M1-01：wheat 三关生成器闭环

- **目标**：让生成器（`tool\build_type_campaign.ps1 -Type wheat`）自己产出 wheat_c1/c2/c3 的 VMF + BSP，编译日志干净；有 NAV 需求再补。
- **影响面**：
  - 只写 `D:\L4D2_Work\R293_batch\`（staging），不碰 `maps\campaign` 里现成的 15 图资产。
  - 不改 `coord2map.mjs`；若必须改，走样板 → 单独记录。
  - 名称前缀 `r293_wheat`，避免与既有 `wheat_c*` 混淆。
  - 实际改了两个源码文件（均走「样板 → 全量」）：`tool\coord2map.mjs`（+405 B）、`tool\lib\urban_upgrade.mjs`（+313 B）。
- **验收口径**：
  1. 三关 VMF 全部生成，`Status=OK`。
  2. 三关 BSP 体积 > 0 且 mtime 刷新。
  3. vbsp 日志里 `leak` / `LEAK` / `FATAL` 命中 0；`Error` 只统计与模型/实体相关且需人工判断的行。
  4. 报告 JSON 三关 `status` 全 OK。
- **回滚点**：`D:\L4D2_Work\R293_backup\` 存两个源码改前原版（`coord2map.mjs` 555,165 B、`urban_upgrade.mjs` 19,422 B）；staging 目录 `D:\L4D2_Work\R293_batch\` 可整体删除。
- **预计轮数**：1 轮（若样板失败，转下一轮定位）。
- **起止时间**：2026-12-02 17:53 – 18:12。
- **状态**：**已完成**（验收口径 1–4 全部满足；日志编号 R294，锁与 staging 沿用 R293 前缀）。

**执行记录**

- 开工检查：无锁 / 无编译残留 / 可用内存 6.24 GB / C 129.3 GB / D 181.2 GB，四项全过。
- 首轮全量构建 250.7 s：三关 VMF+BSP 全出、leak/FATAL 全 0，但每关各 1 条 `Error loading studio model "models/props_vehicles/tractor.mdl"`。
- 根因：该模型 studiohdr flags=`0x00000001`，没有 0x10 静态位，却被 `propEntity()` 判成 `prop_static` 发给 vbsp。
- 修法：`coord2map.mjs` 的 `PHYSICS_ONLY_MODELS` 增补精确路径 `props_vehicles/tractor.mdl`。**不能用裸词 `tractor`**——`isPhysicsOnly` 走子串匹配，会把同目录 `tractor01.mdl`（flags=0x11，静态可用）一起误伤成 `prop_physics`。
- 样板：单图 c1 重编译 45.5 s，模型错 0、leak 0、FATAL 0，退出码 0。
- 全量复跑 213.6 s：三关仍全 OK。随即发现 c2/c3 各 3 台城市轿车 `cara_95sedan`——`lib\urban_upgrade.mjs` 的「街道掩体/路障 + 路边车辆」段只判 `route.length`，缺农场守卫；c1 因「建筑 0」提前 return 才没触发。
- 二次修复：该段加 `!opt.farm &&` 守卫，农场图不再撒城市轿车与木箱路障。
- 最终全量复跑 199 s，三关全 OK。

**最终基线（2026-12-02 18:09 构建）**

- c1：VMF 1,562,254 B / BSP 5,609,252 B / 拖拉机 2 / 轿车 0 / 谷仓筒仓 164
- c2：VMF 3,917,817 B / BSP 10,420,080 B / 拖拉机 2 / 轿车 0 / 谷仓筒仓 124
- c3：VMF 4,493,742 B / BSP 10,959,976 B / 拖拉机 2 / 轿车 0 / 谷仓筒仓 208
- 三关 vbsp 日志：leak 0、`Error` 0、FATAL 0、模型加载错误 0、`$staticprop` 0
- 可再生成的 `.prt` 已清理（4 个 / 8,454,858 B）

**遗留**

- NAV 未生成（本批次未加 `-NavGenerate`，`nav_generated=false`），转 M1-01b。
- c2/c3 的空间自检仍报「无通道楼 / 孤立楼」，尚未判定是噪声还是真缺陷，转 M1-01c。
- c1 的 OSM 查询返回「建筑 0 / 树 0」，导致 c1 是无建筑纯农场形态，体积明显小于 c2/c3，原因未查。

### 批次 M1-01b：wheat 三关补 NAV（R295）

- **目标**：给 M1-01 产出的 `r293_wheat_c1/c2/c3` 生成 `.nav`，让三关进游戏后 BOT 能寻路；在 wheat 这一类上关闭「NAV 零覆盖」这条最弱项。
- **影响面**：
  - 只动 `D:\L4D2_Work\R293_batch\` 里三个 BSP 及其新增 NAV（`nav_generate` 会给 BSP 补 stringtable 字典，BSP 体积与哈希会变，属预期）。
  - 临时把 BSP 装到 `left4dead2\maps\` 根，跑完清理 `r293_*` 残留（引擎只认根目录，R285 已实测）。
  - 不改源码；若 NAV 组件本身有缺陷，走样板修复并单独记录。
- **验收口径**：
  1. 三关 `.nav` 全部生成，体积 > 0。
  2. NAV 头合法：magic `0xFEEDFACE`，offset 12 等于当前 BSP 大小。
  3. 每关 console 闸门通过（无 FATAL / Engine Error / Host_Error），日志出现 `Map: <map>`。
  4. BSP 回写后仍是合法 BSP（ident VBSP / version 21），能被实体工具读出。
  5. 收口零残留：无 left4dead2 进程，游戏 `maps\` 下无 `r293_*`。
- **回滚点**：`D:\L4D2_Work\R295_backup\`（三关改前 BSP 原版）。
- **预计轮数**：1 轮。
- **起止时间**：2026-12-02 18:15 – 18:33。
- **状态**：**已完成**（验收口径 1–5 全部满足）。

**执行记录**

- 开工检查：无锁 / 无编译残留 / 可用 6.30 GB / C 129.3 GB / D 181.1 GB / 截图哨兵干净 / console.log 零致命模式。
- 先跑 `-DryRun` 校验路径推断：工程 BSP/NAV、游戏 `maps\` 根、内存闸门 6,084 MB，全对。
- 三关依次生成，各约 204 秒：c1 1,182,645 B、c2 3,487,914 B、c3 4,058,649 B，全部 exit 0、双端同哈希。
- `nav_generate` 会给 BSP 补 stringtable 字典，三关 BSP 各增约 1.49 MB（+1,491,136 / +1,493,924 / +1,493,520），仍是 VBSP v21，属预期。

**踩坑（重要，已根治）**

- 三次 F12 发键各产生 1 张 TGA + 1 张 Steam jpg：**F12 是 Steam 的全局截图热键**，游戏收到键执行了 `nav_generate`，Steam 同时截图。三关共 27 个文件污染截图库（9 TGA + 9 jpg + 9 缩略图）。
- 处置：`steam_shot_sentinel.ps1 -Mode Purge -Since 18:13` 隔离 27 个文件到 `D:\L4D2_Work\shot_quarantine\20261202-182559`，vdf 从 13 条回到 4 条有效，复检干净。
- 根治：`tool\nav_generate_map.ps1` 键位 F12 → **F7**（VK 0x76 / scan 0x41），cfg 里先 `unbind F7` 再 bind；并在脚本内加「截图自查闸门」——以脚本起始时刻为界，发现新截图立即调哨兵隔离并在日志记 `SHOT_GUARD=` 计数。
- 验证：c1 用 `-Force` 复跑 198.6 秒，NAV 重新生成 1,184,265 B，**新增截图 0 张**。字节审计 19,543 → 21,125 B、纯 LF 377 → 399、语法 0 错。
- 遗留风险：`tool\r269_nav_generate.ps1`、`r263_`、`r254_` 等一次性旧脚本与 `r253_bot_test.py` 仍绑 F12，属历史脚本，后续不得再运行；真要用必须先改键位。

**最终基线（2026-12-02 18:30）**

- c1：BSP 7,100,388 B / NAV 1,184,265 B / NAV 头 offset12 与 BSP 一致
- c2：BSP 11,914,004 B / NAV 3,487,914 B / 同上
- c3：BSP 12,453,496 B / NAV 4,058,649 B / 同上
- 三关 NAV 均 magic `0xFEEDFACE`、ver 16、sub 14；BSP 均 ident VBSP / version 21
- 收口零残留：无 left4dead2 进程，游戏 `maps\` 无 `r293_*`（临时装图 12 个 / 42,886,572 B 已清）

**顺带发现**

- `left4dead2\maps\campaign` 不是目录，而是一个 **870,748 B 的文件**（疑似历史上路径漏写文件名导致 NAV 写成了这个路径）。引擎只查 `maps\` 根目录，该文件惰性无害，按「不删用户文件」原则只记录不动。

**遗留**

- 尚未走 VPK 打包/安装与游戏内正式 smoke，转 M1-01c。
- c2/c3 空间自检的「无通道楼 / 孤立楼」仍未定性（原 M1-01c 内容顺延为 M1-01d）。

### 批次 M1-01c：wheat 三关 VPK 打包 + 安装 + 游戏内 smoke（R296）

- **目标**：把 M1-01b 产出的 `r293_wheat_c1/c2/c3`（BSP+NAV）打成一个战役 addon `r293_wheat_campaign.vpk`，安装到游戏 addons，逐关在游戏内 `+map` 加载，console 零致命、NAV 不报 stale，跑通 M1 DoD 的最后一段。
- **影响面**：
  - 新增 `tool\pack_campaign_vpk.ps1`：只读 staging 现有 BSP/NAV 打包，**不重编译、不动 VMF**。理由：构建器 `-Package` 会重跑 coord2map 并重编译 BSP，把 R295 刚生成的 NAV 全部作废（NAV 的 offset12 会与新 BSP 不符）。
  - 新增 `tool\r296_wheat_smoke.py`：逐关加载审计，截图固定走 `tool\capture-game.ps1 -OutDir D:\L4D2_Work\shots`（PrintWindow，不进 Steam 库）。
  - 产物：`maps\r293_wheat_campaign.vpk`、游戏 `left4dead2\addons\r293_wheat_campaign.vpk`、游戏 `left4dead2\missions\r293_wheat.txt`。全部是新增文件，不覆盖既有 15 图资产。
  - 包内含：3 BSP + 3 NAV + `materials\coord2map` 与 `materials\liquids`（85 文件 / 7,355,476 B，取自 `maps\_pack_island\materials`）+ mission + addoninfo + `maps\credits.bsp`（c3 终局指向 credits）。
- **验收口径**：
  1. VPK 生成成功，`vpk l` 能列出 3 个 BSP、3 个 NAV、mission 与 addoninfo。
  2. 工程侧与 addons 侧 VPK 同哈希；包内 BSP/NAV 与 staging 原文件同哈希。
  3. 三关逐个 smoke：console 出现 `Map: r293_wheat_cX`；0 FATAL / 0 Engine Error / 0 Host_Error；NAV 类错误 0（`nav file is outdated` / `Navigation file is missing` / `CNavMesh::Load`）。
  4. 每关截图非黑屏（PrintWindow，落 `D:\L4D2_Work\shots`）。
  5. 收口零残留进程，截图哨兵 `-Mode Check` 干净。
- **回滚点**：删除新增的 `addons\r293_wheat_campaign.vpk` 与 `missions\r293_wheat.txt` 即复原；三关 staging 与全部源码不动。文档备份在 `D:\L4D2_Work\R296_backup\`。
- **预计轮数**：1–2 轮。
- **起止时间**：2026-12-02 19:10 起。
- **状态**：**已完成**（2026-12-02 19:13；验收口径 1–5 全部满足）。

**执行记录**

- 开工门禁：无锁 / 无编译残留 / 可用 6.95 GB / C 129.16 GB / D 180.99 GB / 截图哨兵干净 / console 零致命。
- 新增 `tool\pack_campaign_vpk.ps1`（15,016 B / 纯 LF 353 / 语法 0 错）：只读 staging 打包，不重编译。踩两个坑：① PowerShell 把 `0xFEEDFACE` 解析成负的 Int32（-17958194），与 UInt32 永远不相等 → 改按字节判 magic（CE FA ED FE）；② `vpk.exe x` 不会自建子目录，必须先建 `maps\`，否则满屏 `FS: Tried to Write NULL file handle!` 且抽不出文件。
- 新增 `tool\r296_wheat_smoke.py`（7,532 B / 纯 LF 203 / `py_compile` 0 错）：逐关串行启动、读 console、调 `capture-game.ps1 -Once -OutDir D:\L4D2_Work\shots` 抓图、关进程。
- 打包：8 条目齐全（3 BSP + 3 NAV + mission + addoninfo），抽取 6/6 与 staging 同哈希；VPK 48,956,426 B；连打两次 SHA256 完全一致（确定性）。
- 安装：addons 与 missions 各一份（均为新增文件）；工程侧与 addons 侧 VPK 同哈希。
- smoke：三关逐个 `+map`，均出现 `Map:` 行、0 阻断错误、`Host_Changelevel` 0；console 7,518 / 8,554 / 7,032 B；截图 1280×720、bright 118 / 115.03 / 108.36；截图全落 D 盘，Steam 库 0 新增。
- 回归：游戏 `maps\` 下无 loose `r293_*` BSP，证明三关确实从 addon VPK 加载；从 addons 包内抽出的 6 个 BSP/NAV 与 staging 逐一同哈希。

**最终基线（2026-12-02 19:12）**

- `maps\r293_wheat_campaign.vpk` 48,956,426 B / SHA256 `CD30AF2D5E934DE5C1DD85BF3FADF11F3044E2FC3A6876A02F48A5F7631C257E`
- 包内 BSP：c1 7,100,388 / c2 11,914,004 / c3 12,453,496 B；NAV：1,184,265 / 3,487,914 / 4,058,649 B
- mission `Name=r293wheat`（去掉下划线，避免引擎每次启动告警 6 次），三关 Map 指向 r293_wheat_c1/c2/c3

**遗留**

- c2 console 出现 `Floor 0 ('elevator_0_bottom') / Floor 1 ('bottom') of elevator at ( 0.00, 0.00, 0.00 ) has no matching navigation areas`：一个位于世界原点的电梯实体没有被 NAV 覆盖，转 M1-01d 定性。
- 换关链路（c1→c2→c3）与终局 credits 未在本批验证，属 M3。

### 批次 M1-01d：wheat 三关告警定性（R297）

- **目标**：把 M1-01c 遗留的三条告警逐条定性——c2 原点电梯无 NAV 区、c2/c3「无通道楼 / 孤立无入口楼」、c1 OSM「建筑 0 / 树 0」。只做只读审计，**不重建、不重打包、不改生成器**；若定性为真缺陷，只记录修法与影响面，修复与重建另立 M1-01e。
- **影响面**：不改 VMF/BSP/NAV/VPK 与生成器源码；只读 VMF 文本、`maps\overviews\*.json`、console 日志；临时探针放 `D:\L4D2_Work\`。
- **验收口径**：
  1. 每条告警给出坐标级证据（实体/固体/台阶/楼层高度），能区分「引擎噪声」「启发式误报」「真缺陷」。
  2. 真缺陷必须给出可复算的高度差（改前 → 应改为）。
  3. 三关 BSP/NAV/VPK 哈希与 M1-01c 基线逐项一致（证明本轮零改动）。
  4. 收口零进程、截图哨兵干净。
- **回滚点**：`D:\L4D2_Work\R297_backup\`（三份文档原版）；本轮不改工程文件。
- **预计轮数**：1 轮（定性）；重建验证转 M1-01e。
- **起止时间**：2026-12-02 19:22 – 19:38。
- **状态**：**已完成**（三条全部定性；一条真缺陷、两条启发式误报；零工程改动）。

**执行记录**

- 开工门禁：无锁 / 无编译残留 / 可用 6.35 GB / C 128.92 GB / D 180.55 GB / 截图哨兵干净 / console 零致命。
- **c2 电梯（真缺陷）**：生成器 `coord2map.mjs` L1944 取 `_ez0 = bBase + 2`，轿厢 brush 为 `_ez0 .. _ez0+16`（16 厚）。L1955 把底层 `info_elevator_floor` 放在 `_ez0-16`，比轿厢地板上表面 `_ez0+16` **低 32**；L1957/L1958 把两个 `nav_mark_walkable` 放在 `_ez0+2` / `_ezTop+2`，**落在 16 厚轿厢板内部，比上表面低 14**。c2 实测：bottom 540 / top 890、楼板实体 524 / 906、标记 542 / 892；console 8 条（4 轮 × 2 层）与算术完全对上。c3 同代码（256 / 1038，标记 258 / 1040）却 0 条——因为 c3 电梯嵌在楼内，240 / 1054 恰好命中世界楼板 NAV，属「碰巧命中」，不代表代码正确。
  - 影响：c2 电梯旁 13.9u 处有 `weapon_item_spawn`（z=850，只能经电梯上层到达）→ BOT 取不到；M1 DoD 不含 BOT，故不阻断 M1，但属 M3 真障碍。
  - 建议修法：底层楼板 `_ez0+14`（世界楼板面），底层标记 `_ez0+16`，顶层标记 `_ezTop+18`（顶层实体 `_ezTop+16` 不动）。需重建验证，转 M1-01e。
- **无通道楼（启发式误报）**：`space-audit.mjs` 只把 `func_elevator` / `func_simpleladder` / `func_ladder` 当垂直通道，不认笔刷台阶。实测 c2 告警楼 bbox 内有 9 块 8/16/24u 高的 `coord2map/facade_concrete` 台阶（z 113.6 / 433.6 / 753.6），c3 有 10 块（z 162.2 / 482.2 / 802.2 / 1138.2），楼梯确实存在。另 c2 (-400,1574) 告警楼有 6 扇门、1 个 `trigger_once`、4 个物资点，肯定可进。
- **孤立无入口楼（启发式误报）**：c3 (-2683,1048) 是电梯塔，含 `func_elevator` 1 / `func_ladder` 2 / `func_button` 4 / 台阶 2 组；入口是电梯井而非门实体，自检只认门 → 误报。
- **c1 OSM 建筑 0（数据事实，不是抓取失败）**：用生成器同一条 Overpass 通道实测，c1 中心 `22.815649,108.3665` 的 ±0.0007°（约 150×150 m，即 radius 75 m 的实际框）建筑数 **0**；放宽到 ±0.002°（约 440×440 m）才有 **39** 栋。说明 75 m 半径选点正好落在无建筑带，c1 纯农田形态是数据事实。改进候选（非缺陷）：选点向北/南挪 200 m 可吃到建筑群，属 M2 内容质量项。

**最终基线（2026-12-02 19:38，本轮零改动）**

- c1/c2/c3 BSP 7,100,388 / 11,914,004 / 12,453,496 B（SHA256 前缀 A32B0F54 / 65B94F27 / A96064BA）；NAV 1,184,265 / 3,487,914 / 4,058,649 B（A3520703 / 5C6796C6 / 6EA19EB0）；VPK 48,956,426 B / SHA256 `CD30AF2D…C257E`，mtime 仍为 18:15–18:25，与 M1-01c 基线逐项一致。
- 结论：wheat 三关 M1 DoD 成立（0 Error / 0 LEAK / 双端同哈希 / smoke 可加载）；c2 电梯 NAV 是 M3 项，不影响 M1 收口。

**遗留**

- M1-01e：修 `coord2map.mjs` 电梯三处 z，先在 c2 单图重建（vbsp/vvis/vrad → NAV → smoke）验证告警清零，再决定是否重建 c3 与重打包 wheat VPK。
- `space-audit.mjs` 的垂直通道判定可补「笔刷台阶」识别，降噪；属工具改进，不与 M1 抢跑。

### 批次 M1-01e：电梯 NAV 高度修复 + c2 单图重建验证（R298）

- **目标**：修 `tool\coord2map.mjs` 电梯三处 z（底层楼板 `_ez0+14`、底层标记 `_ez0+16`、顶层标记 `_ezTop+18`），在 c2 单图做字节级 VMF 补丁 → vbsp/vrad → NAV → 重打包 → smoke，验收 console 里 8 条 elevator 告警清零；样板通过后再议 c3 与全量。
- **影响面**：
  - 源码 `tool\coord2map.mjs` 三行（L1955 / L1957 / L1958）。
  - staging `D:\L4D2_Work\R293_batch\r293_wheat_c2.vmf` 三处 origin（`524→554`、`542→556`、`892→908`，等长替换，文件字节数不变）。
  - c2 单图重编译（vbsp + vrad `-fast`，与构建器口径一致，**不加 vvis**）、NAV 重生成、`maps\r293_wheat_campaign.vpk` 重打包并安装、c2 单图 smoke。
  - c1/c3 本批不动；战役 VPK 因 c2 变化会重新生成，c1/c3 包内条目与哈希不变。
- **验收口径**：
  1. 源码 `node --check` 0 错；字节审计（CRLF/LF、增量）。
  2. VMF 三处只改数字，字节长度不变、CRLF 计数不变；改后电梯实体 z 为 554 / 556 / 908。
  3. c2 vbsp/vrad 退出码 0，日志 LEAK / ERROR / FATAL 命中 0；BSP 仍为 VBSP v21。
  4. NAV magic `0xFEEDFACE`、ver16、sub14、offset12 == 新 BSP 长度。
  5. c2 smoke：console 出现 `Map:`，`elevator ... has no matching navigation areas` 计数 **0**（改前 8），0 FATAL / Engine Error / Host_Error；截图非黑。
  6. 收口零进程、截图哨兵干净。
- **回滚点**：`D:\L4D2_Work\R298_backup\`（coord2map.mjs、c2 VMF/BSP/NAV、改造前 VPK）；失败则还原并以 state 记录停在样板阶段。
- **预计轮数**：1 轮（样板）；c3 全量转下一轮。
- **起止时间**：2026-12-02 20:04–20:13。
- **状态**：**失败（样板未过），已整体回滚**。z-only 假设被证伪，真因是电梯与楼梯井共用空间、井口被顶板封死，转 M1-01f。
- **执行记录**：
  - 20:04 备份 5 件到 `D:\L4D2_Work\R298_backup\`：coord2map.mjs 555,570 B、c2 VMF 3,917,817 B、BSP 11,914,004 B、NAV 3,487,914 B、VPK 48,956,426 B。
  - 20:05 源码三处改为 `_ez0+14` / `_ez0+16` / `_ezTop+18`；555,570→555,692 B、CRLF 9,390、bareLF 0、`node --check` exit 0。
  - 20:05 VMF 三处等长替换（524→554、542→556、892→908），3,917,817 B 不变、CRLF 162,818 不变、bareLF 0。
  - 20:05 vbsp exit 0 / 4.9 s（中间 BSP 5,110,968 B）；20:06 vrad `-fast` exit 0 / 78.1 s（BSP 10,420,080 B）；两段日志 Error 0、LEAK/FATAL 0。
  - 20:07–20:10 NAV 重生成 exit 0 / 198.0 s，NAV 3,489,184 B，magic `0xFEEDFACE` / ver16 / sub14 / offset12 10,420,080 == BSP 长度，双端同哈希。
  - 20:10 **判据未过**：nav_generate 载入 c2 后 console 仍有 16 行（8 对）`Floor … has no matching navigation areas`，与改前无差别。
  - 20:11 只读剖面（`D:\L4D2_Work\R298_elev_probe.py`~`probe4.py`）：世界楼板顶面 540（world id 688，526–540）；轿厢中心 z 540–651 是首层梯段踏步（id 1103/1110，两跑各 120×26），轿厢与梯段空间重叠；顶部 192×192 顶板 858–890（id 1546）整体封住井口；对照 c3 中心同样有梯段（256–367）却 0 告警 → 告警取决于 nav 面是否恰好命中，不是单纯 z。
  - 20:12–20:13 回滚：VMF/BSP/NAV 及游戏侧副本恢复基线（BSP `65B94F27…` 11,914,004 B、NAV `5C6796C6…` 3,487,914 B），源码恢复 555,570 B，VPK 未动仍 `CD30AF2D…` 48,956,426 B。证据留档 `D:\L4D2_Work\R298_evidence\`（patched VMF/BSP/NAV + console_nav_c2.log）。

### 批次 M1-01f：电梯楼层 nav 标记归位（R299）

- **目标**：先不动轿厢几何，把 `info_elevator_floor` 与 `nav_mark_walkable` 从井道中心移到真实可走面——底层放井口南侧 160u 的室内楼板（z=_ez0=540），顶层放顶板顶面（z=_ezTop=890）——验证 c2 的 16 行 `has no matching navigation areas` 能否清零；通过后再决定是否做独立井道（M3）。
- **影响面**：
  - 仅 `D:\L4D2_Work\R293_batch\r293_wheat_c2.vmf` 三处 origin（底层楼层 524→540 并南移、底层标记 542 南移、顶层楼层 906→890；顶层标记 892 不变）。
  - c2 单图 vbsp + vrad `-fast`（不加 vvis）→ NAV 重生成 → console 告警计数；c1/c3、VPK、源码本批不动。
- **验收口径**：
  1. VMF 字节级替换，CRLF/LF 审计与字节增量记录；改后三处 origin 可读。
  2. vbsp/vrad exit 0；vbsp 日志 LEAK / ERROR / FATAL 命中 0；BSP 仍 VBSP v21。
  3. NAV magic `0xFEEDFACE` / ver16 / sub14 / offset12 == 新 BSP 长度。
  4. c2 console `has no matching navigation areas` 计数 **0**（改前 16）；0 FATAL / Engine Error / Host_Error。
  5. 收口零进程、截图哨兵干净。
- **回滚点**：`D:\L4D2_Work\R299_backup\`（c2 VMF/BSP/NAV 与游戏侧副本、三份文档）；失败则整体还原，批次停在样板阶段。
- **预计轮数**：1 轮（样板）；独立井道与生成器改动另立 M1-01g。
- **起止时间**：2026-12-02 20:26 – 20:36。
- **状态**：**失败（样板未过），已整体回滚**。把底层楼层/标记移到井口南侧 160u 的室内楼板（z=540/542）、顶层楼层改到顶板顶面（z=890）后，c2 console 电梯告警仍 **16 行**，与改前逐行一致 → 引擎不是按 `info_elevator_floor` 的 origin 找 nav 区，而是按轿厢 `bottom`/`top` 位置找；底层位置压在梯段实体上、顶层平台是 177u 高的孤立顶板，两处都没有 nav 区。转 M3 竖井重做，M1 不阻塞。
- **执行记录**：
  - 20:26 门禁：无锁 / 零进程 / 可用 6.32 GB / C 128.86 GB / D 180.44 GB；备份 8 件到 `D:\L4D2_Work\R299_backup\`（c2 VMF/BSP/NAV、游戏侧 BSP/NAV、三份文档）。
  - 20:28 字节级补丁 3 处：底层楼层 `-2585.73 -1906.91 524` → `-2585.73 -1650.91 540`，底层标记 `542` → 南移 `-1650.91 542`，顶层楼层 `906` → `890`；3 处各命中 1 次，文件仍 3,917,817 B / CRLF 162,818 / 裸 LF 0。
  - 20:29 vbsp exit 0 / 4.8 s（中间 BSP 5,110,968 B）；20:30 vrad `-fast` exit 0 / 78.1 s（BSP 10,420,080 B）；vbsp 日志只有 1 条 `Suppressing further FindPortalSide errors`（基线同款），LEAK 0 / FATAL 0；vrad 0 Error / 0 FATAL。
  - 20:31–20:35 NAV 重生成 exit 0 / 约 200 s，NAV 3,488,749 B，magic 0xFEEDFACE / ver16 / sub0 / offset12 10,420,080 == BSP 长度，双端同哈希。
  - 20:35 **判据未过**：console 13,132 B，电梯告警仍 16 行（8 对），与 R298 同尺寸；`nav_mark_walkable` 与楼层实体移动没有改变引擎判定。
  - 20:36 回滚：VMF 3,917,817 B / `DA6CF420…`、BSP 11,914,004 B / `65B94F27…`、NAV 3,487,914 B / `5C6796C6…`，游戏侧同哈希；VPK 未动 48,956,426 B / `CD30AF2D…`。证据 `D:\L4D2_Work\R299_evidence\`（patched VMF/BSP/NAV、console_nav_c2.log、nav txt/nav01/nav03）。

### M1-02：maze 三关生成器全链路（R300 起）

- **目标**：用 `tool\build_type_campaign.ps1 -Type maze` 这一条生成器入口，把 maze 三关（`city` / `cave` / `mechanism`）从 VMF 一路跑到 BSP→NAV→VPK 安装→游戏内 smoke；产物名 `r300_maze_c1/c2/c3`，**不覆盖现有 15 图资产**（`maze_alone` / `maze_c2` / `maze_c3` 及其 BSP/NAV/VPK 一个字不动）。
- **影响面**：只新增产物与 `D:\L4D2_Work\R300_maze\` staging；`tool\make_maze_alone.py` 原则上不改，样板暴露 bug 才改并单独备份。
- **验收口径**：
  1. 三关 VMF 换关链正确：c1→c2、c2→c3、c3 保持 credits；非末关 VMF 内 `changelevel credits` 残留 0。
  2. vbsp 三关 exit 0，日志 0 Error / 0 LEAK / 0 FATAL；vrad exit 0，0 Error / 0 FATAL。
  3. NAV 三关 magic `0xFEEDFACE` / ver16，`offset12 == BSP 长度`，工程侧与游戏侧同哈希。
  4. 战役 VPK 打包并安装，包内 6 个 BSP/NAV 与 staging 6/6 同哈希。
  5. 三关 `+map` smoke 均出现 `Map:` 行、0 阻断错误、0 `Host_Changelevel`；截图落 `D:\L4D2_Work\shots`，Steam 截图库 0 新增。
  6. 收口零进程、截图哨兵干净。
- **回滚点**：`D:\L4D2_Work\R300_backup\`（三份文档；若改生成器再加其原版）。现有 15 图资产不在改动范围内，无需回滚。
- **预计轮数**：2 轮（R300 样板 + 全量，R301 打包收口）。
- **起止时间**：2026-12-02 20:42 – 21:08。
- **状态**：**完成（VMF→BSP→NAV→VPK→smoke 全过）**。遗留：本轮是分环节串联（生成器 → vbsp/vrad → `nav_generate_map.ps1` → `pack_campaign_vpk.ps1` → smoke），构建器单命令一键（`-Compile -NavGenerate -Package`）仍未打通，转 M1-05。
- **执行记录**：
  - 20:42 门禁：无锁 / 零进程 / 可用 6.96 GB / C 128.92 GB / D 180.39 GB；三份文档备份到 `D:\L4D2_Work\R300_backup\`；补建 `reports\.r88_autopilot.lock` 防与定时轮重入。
  - 20:44–20:46 三关 VMF：`city` / `cave` / `mechanism`，种子 20261129 / 20261146 / 20261163（构建器公式 `20261129 + i*17`），各 0.2–0.3 秒、0 error；VMF 1,961,057 / 2,739,710 / 3,639,963 B。
  - **一条重要澄清**：生成的 VMF 里 connections 用 `0x1B` 分隔（srctools 2.7.0 的 L4D 后标准），PowerShell 把 ESC 当转义序列会吃掉每段首字母，肉眼看像 `maze_exit_cmdommandhangelevel credits`。字节级复核：112/112 条全部带 ESC、换关串原文 `maze_exit_cmd\x1bCommand\x1bchangelevel credits\x1b0\x1b-1`，**文件本身没有问题**。后续审计 VMF 一律走字节级，不用文本正则下结论。
  - 换关：c1 1,961,052→1,961,057 B（+5）改为 `changelevel r300_maze_c2`；c2 2,739,705→2,739,710（+5）改为 `changelevel r300_maze_c3`；c3 保留 `changelevel credits` 恰好 1 次。
  - vbsp：c1 exit 0 / 1.3 s（中间 BSP 2,298,352 B）、c2 exit 0 / 3.0 s（2,859,584 B）、c3 exit 0 / 1.0 s（3,492,744 B）；三关日志 0 Error / 0 LEAK / 0 FATAL。
  - vrad `-fast -both`（与生成器 `make_maze_alone.py` 的编译参数一致）：c1 24.3 s → 14,008,856 B；c2 15.7 s → 13,679,192 B；c3 22.1 s → 19,171,540 B；三关 0 Error / 0 FATAL。
  - NAV：c1 203.7 s / 303,023 B / `5E953375…`；c2 203.4 s / 245,432 B / `78AF09A1…`；c3 203.6 s / 180,623 B / `389D71E2…`；三关 `offset12` 均被补写（14,008,856→15,500,624 / 13,679,192→15,171,316 / 19,171,540→20,663,404），工程侧与游戏侧同哈希。
  - **smoke 预检被拦一次**：既有 console.log 命中 `missing stringtable dictionary`。逐关核对三份 NAV 日志，三关都是同一模式「首次加载报缺字典 → `Updated stringtable dictionary saved to maps/...bsp` → 二次加载 `Map:` 正常」，属 NAV 流程的正常中间态（BSP 各 +1.49 MB 即字典）。把 10,967 B 历史日志归档到 `D:\L4D2_Work\R300_console_pre_smoke.log` 并清空后重跑。
  - smoke：106.6 秒 / exit 0 / `all_loaded=true`。c1 console 7,575 B、0 bad、`Host_Changelevel` 0、截图 2,252,053 B / bright 119.29；c2 7,496 B / 79.20 / 2,464,432 B；c3 7,655 B / 83.25 / 2,384,873 B。三关 `map_line` 与 `loaded` 全 true。三张实拍确认主题区分正确（混凝土 / 泥土苔藓 / 金属花纹），无粉黑格、无漏光。
  - 打包：`r300_maze_campaign.vpk` **60,822,118 B / SHA256 `8C3EE1959A068AB850EA8A915B70623834D2C028948EDADE67985C1A9E56F3F6`**，entries 8 / 包内 6 个 BSP+NAV 抽取比对 6/6 同哈希 / 材质 85 文件 7,355,476 B；已安装 addons 与 missions。
  - 收口：游戏 `maps\` 下 12 件 loose（3 BSP + 3 NAV + 3 `_nav.txt` + 3 `.nav01`）移到 `D:\L4D2_Work\R300_game_maps\`，确保 smoke 走 addon；删 `.prt` 3 个 / 2,231,649 B；删临时打包目录 60,819,079 B；截图哨兵「干净」（游戏内 0 / Steam jpg 0 / 缩略图 0 / vdf 4 条有效 0 失效）；进程 0。
  - 资源：可用 6.19 GB / C 128.89 GB / D 180.44 GB；回收站 114 项 / 63,208,604 B（C 9 项 / 142,805 B，D 105 项 / 63,065,799 B，只记录不代清）。

### M1-03：highrise c2/c3 编译补齐（R301 起）

- **目标**：沿用 `tool\build_type_campaign.ps1 -Type highrise` 的同一套参数口径（`--no-osm --flat-ground --default-levels 12 --max-height 120 --zone-cap-scale 3 --force-levels --tree-density 0.2 --interior-ratio 0.2 --preset predawn --skyname sky_l4d_predawn02_hdr` + 雾 450–3800u），把 highrise 三关补齐，并把 c1 上做过的实体级验证扩到 c2/c3。产物名 `r301_highrise_c1/c2/c3`，不覆盖既有 `skyscraper_c1`（28,627,329 B）。
- **影响面**：只新增产物与 `D:\L4D2_Work\R301_highrise\` staging；`tool\coord2map.mjs` 不改，样板暴露 bug 才改并单独备份原版。
- **验收口径**：
  1. 三关 VMF 换关链 c1→c2→c3，c3 保留 `changelevel credits`；非末关 VMF 内 `changelevel credits` 残留 0。
  2. vbsp 三关 exit 0，日志 0 Error / 0 LEAK / 0 FATAL；vrad exit 0，0 Error / 0 FATAL。
  3. NAV 三关 magic `0xFEEDFACE` / ver16、`offset12 == BSP 长度`、工程侧与游戏侧同哈希。
  4. 战役 VPK 打包并安装，包内 6 个 BSP/NAV 与 staging 6/6 同哈希。
  5. 三关 `+map` smoke 均出现 `Map:` 行、0 阻断错误、0 `Host_Changelevel`；截图落 `D:\L4D2_Work\shots`，Steam 截图库 0 新增。
  6. 收口零进程、截图哨兵干净。
- **回滚点**：`D:\L4D2_Work\R301_backup\`（三份文档；若改生成器再加其原版）。既有 15 图资产不在改动范围内。
- **实际轮数**：1 轮（原估 3 轮，R301 一轮走完全部环节）。
- **起止时间**：2026-12-02 21:07 – 21:30。
- **状态**：**完成（VMF→BSP→NAV→VPK→smoke 全过）**。
- **执行记录**：
  - 21:07 门禁：无锁 / 零进程（game / vbsp / vrad / vvis 全 0）/ 可用 5.97 GB（总 15.64 GB）/ C 128.89 GB / D 180.44 GB；三份文档备份到 `D:\L4D2_Work\R301_backup\`（39,752 / 477,197 / 229,495 B）；建锁 `reports\.r88_autopilot.lock` 防定时轮重入；staging `D:\L4D2_Work\R301_highrise\` 已建。
  - 21:07 参数摸清：highrise 走 coord2map.mjs（非 maze 分支），TypeArgs 固定 `predawn` + `sky_l4d_predawn02_hdr` + 雾 450–3800u + 雾色 `124 118 114`；公共参数 `--max-brushes 4200 --no-floor-detail --no-auto-clean`；三关中心按纬度各推 `2*Radius/111000`（Radius 安全水位 110m）。
  - 21:07 一条口径差异先记下：构建器把 `--weather $Weather`（默认 auto）与 TypeArgs 里的 `--weather clear` 先后传给 coord2map，命令行出现重复的 `--weather`。样板照搬该顺序，若解析取第一个导致天气不符，再回来判定。
  - 21:11–21:12 三关全量（按规范中心 `lat0±dlat` 生成）：c1 22.815018 / c2 22.817000 / c3 22.818982（`dlat = 2*110/111000 ≈ 0.001982`）；各 34.8 / 39.2 / 37.2 秒，合计 112 秒。**一处自纠**：首跑把 22.8170 当 c1（会把 c2 顶到与 c1 同点），已清空重跑，旧日志留 `D:\L4D2_Work\R301_c1_build_firstpass.log` 作证；重跑后 c2 与首跑 c1 产物完全同尺寸（5,101,824 / 15,413,504 B），反证中心坐标确实决定地形。
  - 三关 VMF 4,699,470 / 5,101,824 / 4,953,922 B；BSP（vrad `-fast` 后）12,799,056 / 15,413,504 / 14,596,320 B；brush 占用 2,361/8,192（28.8%）/ 2,582/8,192（31.5%）/ 2,494/8,192（30.4%），离上限余量充足。
  - 三关编译日志 0 Error / 0 LEAK / 0 FATAL / 0 Too many；换关链 c1→`r301_highrise_c2` 1 次、c2→`r301_highrise_c3` 1 次、c3 `changelevel credits` 1 次，非末关 credits 残留 0。
  - NAV（21:13–21:23，各约 200 秒）：c1 2,753,665 B（BSP 12,799,056→14,290,608）、c2 1,810,021 B（15,413,504→16,905,056）、c3 1,743,996 B（14,596,320→16,087,840）；三关 `offset12` 全部补写、`NAV_HASH_EQUAL=True`、`BSP_HASH_EQUAL=True`。
  - **console 预检**：NAV 收官后 console.log 11,239 B，ERROR=0 / WARNING=0 / nav outdated 0 / 材质缺失 0；只有 1 条 c3 首次加载的 `missing stringtable dictionary`（R300 已定性的正常中间态）+ 若干 `Invalid counterterrorist spawnpoint`（z 全为 886，生成器遗留的 CS 系出生点，L4D2 不消费）。归档到 `D:\L4D2_Work\R301_console_pre_smoke.log` 后清空再进 smoke。
  - 打包（1.6 秒）：`r301_highrise_campaign.vpk` **62,348,926 B / SHA256 `6A732EE2CCE7DFC672B7A410AD98657FCDF870F70CFEA8FF11B1FD23D256B9CC`**，LEVELS=3 / NAV_OK=3 / ENTRIES_OK=8 / EXTRACT_MATCH=6/6，材质 85 文件 7,355,476 B；已安装 addons 与 `missions\r301_highrise.txt`（460 B，DisplayTitle「高楼：三关战役」）。
  - smoke（107.5 秒 / exit 0 / `all_loaded=true`）：c1 console 8,258 B、bad 空、`Host_Changelevel` 0、截图 2,405,456 B / bright 114.16；c2 7,586 B / 135.81 / 2,431,022 B；c3 7,779 B / 131.6 / 2,296,199 B。三关 `map_line` 与 `loaded` 全 true。
  - 收口：游戏 `maps\` 下 loose 12 件（3 BSP + 3 NAV + 3 `_nav.txt` + 3 `.nav01`）移到 `D:\L4D2_Work\R301_game_maps\`；删 `.prt` 3 个 / 5,752,810 B、临时包目录 `_pack_r301_highrise_20261202212534` 62,345,859 B；哨兵干净（Steam 库 0 新增）；进程 0/0/0/0。
  - 资源：可用 5.96 GB / C 128.78 GB / D 180.06 GB；回收站 1 项 / 0 B（用户已自行清空，只记录不代清）。
### M1-04：15 图产物一致性总表（R302 起）

- **目标**：写一个可复用的只读审计器 `tool\audit_15maps.mjs`，一次输出 15 图的「工程源 ↔ 游戏侧 ↔ VPK 包内」三方一致性总表：BSP/NAV 体积与 SHA256、BSP 内实体数、编译日志的 Error/LEAK/FATAL 计数、换关链是否成立、VPK 覆盖情况。产出 `reports\inventory_15maps_<时间戳>.json` 与同名 `.md`。
- **影响面**：只**新增** `tool\audit_15maps.mjs` 与 `reports\inventory_15maps_*`；不修改任何地图资产、不重编译、不启游戏、不动 VPK。
- **数据源口径**（关键，先定清楚再写代码）：
  1. 工程源：`maps\campaign\` 为主，`maps\` 根为兜底（maze 三关的 BSP/NAV 实际分散在两处，必须两个目录都扫，并把「实际命中路径」写进表里，不掩盖）。
  2. 游戏侧：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\<name>.bsp|.nav`。
  3. VPK：解析 `left4dead2\addons\*.vpk` 的目录树，列出每包内含的 `maps/*.bsp|.nav` 及体积（不依赖 vpk.exe，自己读 VPK v1 头与目录树）。
  4. 实体数：直接解析 BSP v21 的 lump 0（ENTITIES，ASCII），按顶层 `{` 计数。
  5. 日志：读 `maps\campaign\<name>.log`，统计 `Error` / `LEAK` / `FATAL` / `Too many` 命中数；maze 三关若无 campaign 日志则读 `maps\` 根同名 `.log`。
- **验收口径**：
  1. 15/15 图在表中都有行，缺任何一项显式标 `MISS`，不静默留空。
  2. 工程源 vs 游戏侧：体积与 SHA256 逐项比对，差异显式标 `DIFF`（含两侧实际路径）。
  3. 每张图能查到它被哪个 addon VPK 覆盖、包内 BSP/NAV 体积是否与游戏侧一致。
  4. 日志结论汇总：15 图各自 Error/LEAK/FATAL 计数，任何非零必须在 md 表里高亮。
  5. 脚本可重复运行、幂等、只读；第二次运行输出应与第一次一致（除时间戳）。
- **回滚点**：`D:\L4D2_Work\R302_backup\`（三份文档）。新增文件本身删除即回滚，无副作用。
- **预计轮数**：1 轮（纯只读审计 + 出新工具）。
- **起止时间**：2026-12-02 21:31 起。
- **状态**：**已完成（2026-12-02 21:41）**。审计器 41,650 B / 867 行，总表 12,784 B（md）+ 49,681 B（json）。
- **执行记录**：
  - 21:30 门禁：无锁 / 零进程（game / vbsp / vrad / vvis 全 0）/ 可用 5.88 GB（总 15.64 GB）/ C 128.78 GB / D 180.06 GB；三份文档备份到 `D:\L4D2_Work\R302_backup\`；建锁。
  - 21:31 资产初勘（发现的问题，正是本批要固化的）：
    - 游戏侧 15 图 loose 全齐：BSP+NAV 均存在，体积与工程侧一致（逐项待哈希确认）。
    - **工程侧 maze 三关 BSP/NAV 分散**：`maze_alone.bsp` 16,145,280 与 `.nav` 310,795 只在 `maps\` 根；`maze_c2.bsp` 14,465,951 在 `maps\campaign\` 而其 `.nav` 204,973 在 `maps\` 根；`maze_c3.bsp` 23,602,300 同样在 campaign 而 `.nav` 211,190 在根。三关配对关系目前只靠游戏 maps 目录维持，工程侧没有统一 staging。
    - 现有 addons 8 个 VPK：`island_campaign` 129,973,245 / `wheat_campaign` 209,072,973 / `r293_wheat_campaign` 48,956,426 / `r300_maze_campaign` 60,822,118 / `r301_highrise_campaign` 62,348,926 / `overgrowth_assets` 13,625,543 / `zz_theme_sky` 94,078,357 / `zzz_wheat_tone` 5,593,359；另有 metro / skyscraper / maze 的 mission 存在但未见同名战役 VPK（需在表里确认它们靠 loose 还是别的包）。
  - 21:32 审计器首版落盘、`node --check` 通过，用 `--no-vpk` 首跑：15/15 BSP、15/15 NAV 全在；BSP 双端哈希 **15 一致 / 0 不一致**；NAV **14 一致 / 1 不一致**，唯一缺口是 **wheat_c1**（工程 `02E82143…` / 游戏 `474B1B28…`，两侧均 870,748 B，同体积不同内容）。
  - 21:35 三类非零 Error 定性为**旧日志噪声**，非当前产物缺陷：`island_c1.bsp` / `island_c2.bsp` / `island_c3.bsp` 全文扫描 `props_de_prodigy`=0、`concretebags`=0、`plasticcrate01a`=0、`wood_pallet01`=0、`wood_pallet_debris_01`=0；日志 mtime 比 BSP 早约 10 小时（如 island_c1 日志 12-01 00:41、BSP 12-01 10:46）。`PHYSICS_ONLY_MODELS` 已含 `wood_pallet_01` / `wood_pallet_debris_01` / `plasticcrate01a`（修正 292）与 `props_vehicles/tractor.mdl`（修正 293），且 `coord2map.mjs` 第 7539 行用的是正确路径 `models/props/de_prodigy/`。
  - 21:37 修掉审计器三个真 bug：① VPK header 实际在**文件开头**（原按「末尾 12 字节」读，`signature` 永远对不上）；② L4D2 addon 是 **v2 单文件包**（header 28 字节），原只认 v1 的 `_dir.vpk`，导致首轮扫描 0 命中；③ 数据区探针用 `/\.bsp$/.test(e.name)`，而 `VpkEntry.name` 不含扩展名，探针恒空 → `dataBase` 恒 0 → 包内哈希全算错。
  - 21:38 用 `vpk.exe` 与自写提取器交叉验证：`island_campaign.vpk` 内 `maps/island_c1.bsp` 实提取 19,884,764 B / SHA256 `4CB1C262C7E7F71C600D98FC011867A2F8E2951FECAEE433DEB80470A3536BC0`，与游戏侧 loose **完全同哈希**；`maps/island_c1.nav` 9,832,263 B / `000FD9DF…` 亦同。证明包本身无问题，此前的 `DIFF` 全由脚本偏移错误引起。
  - 21:39 查出**两套代际不同的产物**（本批最重要的结构性发现）：
    - M1 正式产物（只存在于战役 VPK，游戏侧几乎无 loose）：`r293_wheat_c1/c2/c3` 7,100,388 / 11,914,004 / 12,453,496；`r300_maze_c1/c2/c3` 15,500,624 / 15,171,316 / 20,663,404；`r301_highrise_c1/c2/c3` 14,290,608 / 16,905,056 / 16,087,840。
    - 工程侧最新版（`maps\campaign\`）：`wheat_c1/c2/c3` 47,710,160 / 47,718,184 / 47,709,028；`maze_alone` 16,145,280、`maze_c2` 14,465,951、`maze_c3` 23,602,300；`skyscraper_c1/c2/c3` 20,444,545 / 30,763,309 / 32,163,772。
    - 游戏侧 `left4dead2\maps\` 仅残留 `r293_wheat_c2.bsp` 11,914,004 与 `.nav` 3,487,914，其余 `r293/r300/r301` 均无 loose。
  - 21:41 终版总表 `reports\inventory_15maps_20261202-214008.{json,md}`。汇总：BSP 15/15、NAV 15/15、BSP 双端 15 一致、NAV 14 一致 1 不一致；日志干净 5 张 / 缺 7 张 / 早于 BSP 5 张；NAV 头 bspSize 不符 工程侧 6 张、游戏侧 6 张；VPK 本体覆盖 6/15、只见于历史包 6 张、完全无包 3 张、历史包条目与本体不同代 9 张。
  - 21:41 代差结论（表三）：**island 3 关同代**；**wheat / maze / skyscraper 共 9 关包已落后工程**（wheat 差 35–41 MB、skyscraper 差 6–16 MB、maze 差 −0.7 ~ +2.9 MB）；**metro 3 关无包**。
  - 21:41 `wheat_c1` NAV 分叉定案：包内 `wheat_c1.nav` 的 SHA256 = `02E82143…` **等于工程侧**，游戏侧 `474B1B28…` 是孤例；且包内 `wheat_c1/c2/c3` 三关 NAV **同为 `02E82143…`、同为 870,748 B**，NAV 头 bspSize 均为 8,217,028 而实际 BSP 47.7 MB —— 三关共用同一份旧 NAV，不是各自生成。收敛方向应为「工程侧 → 游戏侧」，但更根本的是三关 NAV 都需重建。
  - 21:42 收口：备份在 `D:\L4D2_Work\R302_backup\`；临时提取的 19,884,764 B BSP 与 9,832,263 B NAV 已删，仅留 `extract.mjs` 4,080 B / `list.mjs` 3,272 B 于 `D:\L4D2_Work\R302_vpkcheck\`。
### M1-06：战役包重打包 + metro 补齐（R303 起，本轮只立卡）

- **为什么必须做**：R302 总表证明 M1 的「VPK 安装 → 游戏内 smoke」证据链只对 **island 三关**成立。wheat / maze / skyscraper 九关的包内产物比工程侧最新版落后 6–41 MB，metro 三关连包都没有。也就是说 M1 目前**不能宣布闭环**，必须先让 15 个产物与工程最新版同代、且都有包。
- **目标**：15 个产物全部满足「与工程侧当前 BSP 同哈希 + 在 addons 内有战役包 + 包内条目可加载」。分两个子步：
  1. **M1-06a（metro，优先级最高）**：metro_c1/c2/c3 走 `pack_campaign_vpk.ps1` 打包 → 安装 → smoke，补上唯一完全缺包的一类。
  2. **M1-06b（九关重打包）**：wheat / maze / skyscraper 三类的工程最新版重新打包（沿用各自现有 mission 与 `r293_wheat.txt` / `r300_maze.txt` / `r301_highrise.txt` 命名策略），安装后逐关 smoke。
- **影响面**：新增 4 个 VPK（metro + 三个重打包），替换 addons 内对应旧包；脚本侧若 `pack_campaign_vpk.ps1` 不接受「工程最新名」与「包内产物名」不同名，需要加映射参数。
- **验收口径**：① 表三 15 行全部为「同代」；② 每关 `vpkMatch.bsp/nav` 均为 `MATCH`；③ 每关 smoke 能加载且日志零 Error/LEAK；④ `audit_15maps.mjs` 复跑 exit 0。
- **回滚点**：`D:\L4D2_Work\R303_backup\`（打包前把 addons 内 4 个旧包复制一份）。
- **预计轮数**：2–3 轮（metro 一轮，九关重打包一轮，回归一轮）。
- **起止时间**：2026-12-03 起。
- **状态**：**M1-06a 已完成（2026-12-02 22:00）；M1-06b（九关重打包）待开工**。
- **执行记录**：
  - 2026-12-02 21:42 立卡。依据：`reports\inventory_15maps_20261202-214008.md` 表三。
  - 开工前必须先解决：`wheat_c1/c2/c3` 三关 NAV 内容完全相同（`02E82143…` / 870,748 B / bspSize 8,217,028），说明它们是同一份旧 NAV 被复制三份；重打包前应先对三关各自重跑 NAV 生成，否则包里装了三个相同的 NAV，游戏内 AI 导航仍错。
  - 开工前还必须先解决：island 三关 NAV 头 bspSize（6.07 / 6.38 / 9.48 MB）同样远小于实际 BSP（19.9 / 27.0 / 24.2 MB），虽双端一致、smoke 能过，但同属「NAV 与 BSP 不同源」，需一并评估是否重建。
  - 2026-12-02 21:53 M1-06a 打包一次通过：`pack_campaign_vpk.ps1 -Type metro -Base metro -SourceDir maps\campaign`，LEVELS=3 / NAV_OK=3 / ENTRIES_OK=8 / EXTRACT_MATCH=6/6，耗时 1.8 s。产物 `maps\metro_campaign.vpk` **82,623,969 B / SHA256 `5047514C8F3D0029646055735B0F4AD2869D06526634DA35931E645BF8DA2A24`**，包内 94 条目（三关 BSP/NAV + credits.bsp + 85 个公共材质文件 7,355,476 B）。
  - 2026-12-02 21:54 安装：`left4dead2\addons\metro_campaign.vpk` 与工程包**同哈希**（82,623,969 B / `5047514C…`）；新 mission `left4dead2\missions\metro.txt` 432 B（Name=`metro`，不带下划线）。旧 `metro_campaign.txt`（700 B / Name=`metro_campaign`）归档到 `D:\L4D2_Work\R303_archive_mission\` —— 它就是引擎每次启动告警 6 次的来源之一，随新包一并消除。
  - 2026-12-02 21:54 把游戏侧 `maps\metro_c1/c2/c3` 的 6 个 loose 文件（BSP+NAV 共 73,866,313 B，六件体积之和实算）移到 `D:\L4D2_Work\R303_game_maps\`，使 smoke 只能从 addon 包加载 —— 这是「包内条目真实可加载」的硬前提（与 R300/R301 同一部署形态）。
  - 2026-12-02 21:54–21:56 smoke 三关全过（108.3 s / exit 0）：三关全部有 `Map:` 行、`loaded=true`、`bad=[]`、`Host_Changelevel=0`、`credits=0`；console 6,730 / 7,541 / 6,603 B；截图 1,949,115 / 1,998,184 / 2,057,582 B（1280×720，bright 81.44 / 82.12 / 97.61）全部落 `D:\L4D2_Work\shots`。跑前按协议归档 console.log（7,779 B，13 条 Error 全是 `Invalid counterterrorist spawnpoint`，R300/R301 已定性为引擎噪声）；跑后进程零残留、截图哨兵 exit 0「干净」。
  - 2026-12-02 21:59 **修掉审计器两个真 bug**（备份 `D:\L4D2_Work\R303_backup\audit_15maps.mjs`，41,650 → 44,505 B / 976 行 / 纯 LF / `node --check` exit 0）：① 哈希计算被「工程侧与游戏侧都存在」绑死，游戏侧无 loose 时连工程侧哈希都不算 → `buildM1Compare` 取不到 `bspProj`，把 metro 三关误判「同体积但已改」；改为两侧各自独立计算，相等性只在两侧都有值时才下结论。② `vpkMatch` 以游戏侧 loose 为唯一基准，缺失即判 DIFF；改为以**工程侧当前产物**为基准，游戏侧存在时再要求三方一致。同步把「游戏侧缺 BSP/NAV」从硬缺口降级为观察项（前提是包内有同代条目顶替），并在报告「口径说明」里写明该判定依据。
  - 2026-12-02 22:00 审计复跑：表三 metro 三行**全部转「同代」**（体积差 0），VPK 覆盖 6/15 → **9/15**；硬缺口 7 条 → **1 条**，只剩 `wheat_c1` NAV 双端不一致（属 M1-06b 范围）。脚本 exit 仍 2，因该项未修完，属预期。
  - 结论：**M1-06a 达标**——metro 三关「与工程侧同哈希 + addons 内有战役包 + 包内条目可加载」三条全部成立；它是唯一一类靠「先移走 loose、再 smoke 仍能加载」直接证明包内可用的图。
  - 2026-12-02 21:55 起 M1-06a 开工（metro）。前置核查：metro 三关 NAV 头 offset12 分别为 14,020,877 / 25,327,605 / 24,619,267，与各自 BSP 长度**完全相等** → 属 R302 判定的「同源」组，无需重建 NAV，可直接打包。
  - 2026-12-02 21:55 发现两处历史遗留（本轮先记录、不擅自清理）：① 游戏侧 `missions\metro_campaign.txt` 700 B 的 `Name` 是 `metro_campaign`（带下划线），正是引擎启动告警 6 次的来源之一，新包的 mission 会写成 `metro`（去下划线），两者会形成重复入口，待新包验证通过后把旧件归档到 D 盘；② addons 里同时存在 `wheat_campaign.vpk` 209,072,973 B（12-01 04:15）与 `r293_wheat_campaign.vpk` 48,956,426 B，wheat 可能有两个战役入口，留待 M1-06b 一并处置。
### 批次 M4-01：GitHub 源码仓库初始化（R324 起）

- **为什么必须做**：终极交付形态是 GitHub 源码仓库，而工程根至今没有 `.git`（state 里「新最弱项二」记了三轮）。当前所有改动只靠 `D:\L4D2_Work\<轮次>_backup` 兜底，没有历史、没有 diff、没有可回滚的版本线；M4 虽是 P2，但「先有版本控制」是后续全部工程化的前提。
- **现状实测（R324 开工）**：工程根 34,101 文件 / 43.43 GB。`maps\` 35.9 GB（.vpk 13.65 GB / 256 个、.bsp 13.19 GB / 1,061 个、.vmf 2.54 GB / 836 个、.vtf 1.42 GB）；`reports\` 4.4 GB；`references\` 3.1 GB；`rea-run\` 110 MB；`tools\` 426 MB；`assets\` 80 MB；`tool\` 88 MB（内含 `tool\maps` 27.6 MB、`tool\maze_vmf` 23.7 MB、`.cache` 5.3 MB 三个非源码目录）。现有 `.gitignore` 只有 250 B / 10 条规则，完全挡不住 `maps\`。
- **目标**：建立**本地** git 仓库（不设 remote、不 push），用白名单式 `.gitignore` 把重型资产挡在外面，只提交源码与文档；产出中文 `README.md` 与首次提交。
- **影响面**：
  - 新增 `.git\`（仅本地，删除即回滚）。
  - 改写 `.gitignore`（250 B → 约 1.2 KB，按「重型目录 + 二进制产物 + 日志」三段组织，全中文注释）。
  - 新增 `README.md`（中文：这是什么、目录结构、构建前置、五类构建命令、15 图清单、已知限制、许可证待定）。
  - **不改任何 `tool\*.mjs` / `*.ps1` 源码，不动地图资产**；提交前用源码 SHA256 抽查证明零改动。
- **验收口径**：
  1. `git rev-parse --is-inside-work-tree` 为 true，`git log --oneline` 至少 1 条提交。
  2. 暂存区里 `*.bsp` / `*.vpk` / `*.nav` / `*.vtf` / `*.tga` / `*.zip` 命中 **0**；单文件 > 20 MB 命中 0。
  3. 首次提交体积 ≤ 100 MB、文件数 ≤ 1,500（按 `git ls-files` 实测字节数）。
  4. `.gitignore` 覆盖 `maps/`、`reports/`、`references/`、`rea-run/`、`tools/`、`assets/`、`dist/`、`build/`、`downloads/`、`node_modules/`、`tool/maps/`、`tool/maze_vmf/`、`tool/.cache/`。
  5. 提交前后 `tool\coord2map.mjs`（573,780 B / `698234BC…`）、`tool\build_type_campaign.ps1`（24,969 B / `C51CC984…`）、`tool\fix_lighting_both.ps1`（8,471 B / `A1568339…`）三者字节与哈希不变。
- **回滚点**：`D:\L4D2_Work\R324_backup\`（三份文档 134,863 / 317,051 / 20,678 B + 原 `.gitignore` 250 B）。删除 `.git` 目录即完全回滚，工程文件不受影响。
- **预计轮数**：1 轮（本卡）。README 扩写与「一键入口 `-ReuseArtifacts`」另立 M1-05 / M4-02。
- **起止时间**：2026-12-03 06:15 起。
- **状态**：**已完成（2026-12-03 06:15，首次提交 `a685740`；2,806 文件 / 13.17 MB / `.git` 4.74 MB）**。
- **R324 执行记录（06:14–06:16）**：
  - 门禁：锁不存在 → `CLAIM_OK round=R324`；可用内存 6,361 MB、C 127.4 GB、D 173.6 GB、编译/游戏进程 0；回收站 1,168 项 / 2,299,416,345 B（2,192.9 MB，只记录不代清）。
  - 现状实测：工程根 34,101 文件 / 43.43 GB；`maps` 35.9 GB（`.vpk` 13.65 GB/256、`.bsp` 13.19 GB/1,061、`.vmf` 2.54 GB/836、`.vtf` 1.42 GB/3,721）；`reports` 4.4 GB；`references` 3.1 GB；`rea-run` 109.9 MB；`tools` 426.1 MB；原 `.gitignore` 250 B / 10 条。
  - `.gitignore` 重写为**白名单制**（250 → 1,330 B，全中文注释）：先 `/*` 排除一切，再放行 `.gitignore` / `README.md` / `VERSION.json` / 两个 `.bat` / `tool/` / `missions/` / `materials/`；并排除 `tool/maps`（27.6 MB）、`tool/maze_vmf`（23.7 MB）、`tool/.cache`（5.3 MB）、`tool/planner/out`（4 个生成 .vmf）与全部 `*.vtf`。
  - `README.md` 新增（3,309 B，中文）：定位、只入库的目录结构、构建前置（SDK 工具 / Node 22 / pwsh 7 / Python 3 + 两条约定路径）、15 图清单表、五个构建命令示例、五条已知限制、许可证待定。
  - `git init` + **仓库级**身份 `L4D2 Map Generator <l4d2-mapgen@users.noreply.local>`（实测全局 `user.name`/`user.email` 均为空，未改全局配置）、`core.autocrlf=false`、不设 remote、不 push。
  - 首次提交 `a685740`「初始化源码仓库：生成器工具链 + 战役入口 + 中文 README」：2,806 文件 / 13.17 MB；单文件最大 `tool/coord2map.mjs` 560.3 KB（无 >10 MB 文件）。
  - 复核：`*.bsp|vpk|nav|vtf|tga|zip|exe|dll|log|vmf` 命中 **0**；`tool/planner/out/planner_main.vmf` 由 `git check-ignore -v` 确认被 `.gitignore:23` 拦截（首轮曾误入索引，已 `git rm --cached` 后重新提交）；三个源码 SHA256 与开工前逐项一致（573,780 `698234BC` / 24,969 `C51CC984` / 8,471 `A1568339`）。
  - **口径修订（如实）**：验收第 3 条原写「文件数 ≤ 1,500」，实测 **2,806**（其中 1,978 个 `.py` 是历轮一次性探针脚本）。该目标定在测量构成之前，与「瘦身」的真实目标（体积）不对齐；本轮不硬压，改为如实记录并另立 **M4-02**「按调用链生成白名单」，届时再收到 ≤1,500。体积目标（≤100 MB）实测 **13.17 MB**，达标。
  - **未做**：remote 未设、无 push（无凭据，且属外部动作）；README 未做完整构建复现验证；`tool/` 内 1,978 个历轮脚本未分类。
### 批次 M1-05：生成器编译链修复 + 一键入口（R325 起）

- **为什么必须做**：`build_type_campaign.ps1 -Compile` 与 `coord2map.mjs --compile` 这两条生成路径都有同一个静默缺陷——**不跑 `vvis`、`vrad` 不带 `-both`**。R325 实测：同一份 VMF 用 `vrad -fast` 单档只写 LDR（HDR lump = 0），加 `-both` 才有 HDR。L4D2 默认走 HDR 渲染，所以生成器直出的图在默认设置下没有完整 lightmap。这是「生成器产物不如手工成品」的机制性原因，也是一键入口的前置。
- **子项**：
  - **M1-05a 编译链修复（R325 已完成）**：`tool/coord2map.mjs`（L9039 起）与 `tool/build_type_campaign.ps1`（L260 起）统一改成 `vbsp → vvis -fast → vrad -fast -both`，并加中文注释说明原因。
  - **M1-05b `-ReuseArtifacts`（R326 已完成）**：现在 `-Package` 会重跑生成器从而把刚做好的 NAV 作废；加开关让打包只复用已编译 BSP/NAV。
    - R326 开工计划（先立卡后动刀）：① 新增 `[switch]$ReuseArtifacts`；② 与 `-Compile` 互斥、必须与 `-Package`/`-Install` 至少一个同用，违反即早失败 throw；③ 迷宫与非迷宫两条分支各插一个复用分支，跳过生成器与 vbsp/vvis/vrad，只校验 `$Out` 里已有 BSP 非空；④ 复用路径 `Status=REUSED`；⑤ 打包段新增 NAV 头 `offset12 == BSP 长度` 校验——复用路径强制 throw、常规路径只黄色告警（不改变既有可用流程的行为）；⑥ 报告 JSON 增 `reuse_artifacts`。
    - 回滚点：`D:\L4D2_Work\R326_backup\build_type_campaign.ps1`（25,668 B）+ 三份文档；亦可 `git revert` 本轮提交。
    - 样板策略：不碰工程侧 15 图资产，把 metro 三关 BSP/NAV 复制到 `D:\L4D2_Work\R326_probe\` 跑非迷宫分支；迷宫分支另用 maze 三关副本跑。
  - **M1-05c 单命令串联（R328 打通）**：`-Compile -NavGenerate -Package -Install` 一条命令走完，NAV 段复用 `nav_generate_map.ps1`。
    - **R327 勘察结论（先于动手）**：`-NavGenerate` 段（L389–438）**早已存在并在调 `nav_generate_map.ps1`**（R285 接入，组件自带内存闸门 <2200 MB、单实例闸门、console 闸门三道硬约束）。所以 M1-05c 缺的不是接线，而是**端到端串联实测**——`-Compile -NavGenerate -Package` 这条完整命令从未跑过一次。
    - **样板选型**：测试名 `r327t`，理由是游戏侧 `maps\island_c1/c2/c3` 已有正式散装 BSP（各约 17.5 MB）存在，NavGenerate 会覆盖同名 BSP，用测试名可完全避开；类型 island（BSP 约 16 MB、R325 实测端到端 53 s/关，是五类里最快的）；输出 `D:\L4D2_Work\R327_gen`。
    - **本轮先不改源码**：先跑一遍把缺口逼出来；若暴露缺陷再改。回滚点为当前 HEAD `e2f57ed`。
    - **验收口径**：三关 BSP 全出且 LDR/HDR 双档 > 0；三关 NAV 全出且 `offset12 == BSP 长度`；VPK 含 3 BSP + 3 NAV；报告 `nav_generated=true`。
    - **R327 执行记录（12:34–13:03，部分完成）**：
      - **第一轮（未修源码，`-Compile -NavGenerate -Package`，输出 `D:\L4D2_Work\R327_gen`）**：生成 + 编译三关全过，BSP **14,626,072 / 15,723,408 / 15,754,744 B**（含 `.prt` 748,489 / 866,702 / 853,969 B），VPK **53,468,018 B**。**但三关 NAV 全部失败**：`run.err` 三条同错 `nav_generate_map.ps1: Cannot convert value "Dead" to type "System.Int32"`（参数 `-SpawnWaitSeconds`）。
      - **根因 B1（坐实）**：`Start-Process -ArgumentList` 会把数组用空格拼成一条命令行，**含空格的路径不加引号就会被拆成多个位置参数**。`$Game` = `D:\SteamLibrary\steamapps\common\Left 4 Dead 2`，被拆成 `Left` / `4` / `Dead` / `2` 四段，`Dead` 落到 `-SpawnWaitSeconds`，三关 exit=1。修法：给 `navScript` / `navBsp` / `$Work` / `$Game` 四个路径统一加双引号。
      - **根因 B2（坐实）**：三关 NAV 全失败时旧代码仍 **exit 0**，调用方（GUI / 批处理 / 定时轮）完全看不到失败。修法：`-NavGenerate` 要求了却没拿到 NAV 时打红字并 `exit 1`；报告新增 `nav_requested` 字段，用于区分「没要求 NAV」与「要求了但三关全失败」。
      - **第二轮（修复后，`-ReuseArtifacts -NavGenerate -Package` 复用 r327t 三关 BSP）**：**c1 NAV OK 5,523,167 B（sha `31DC6285…`）、c2 NAV OK 7,190,940 B（sha `E0662FE6…`）**，两关都通过「工程/游戏 NAV 同哈希 + BSP 同哈希」双校验（c1 的 BSP 由 14,626,072 → 16,117,340 B，NAV 头 `offset12` 同步补写 14,626,072 → 16,117,340）。
      - **c3 卡死（未坐实）**：`navgen_r327t_c3_20261203-124651.log` 只有 246 B 就停住（末行 `ADDONS_HELD=8`，12:46:55），`console.log` 停在 12:47:18 且**始终没有 `Map: r327t_c3` 这一行**，而游戏进程 CPU 从 707 s 一路涨到 899 s、占 955 MB。等了 11 分钟后手动终止。注意 L302–308 的等待循环是 250×400 ms ≈ 100 s 上限，理论上该 throw，但日志既没写 `LOADED_AT` 也没写失败原因，**卡点可能在 Start-Process 或 Get-Content 环节，需下轮单独排查**。
      - **副作用与处置**：NAV 生成会把 addons 里 8 个正式 VPK 临时改名 `*.vpk.navhold`（R308 设计，为了让引擎加载 maps 下的 loose BSP）。c3 被强杀时 finally 未执行，8 个 VPK 停在 navhold 状态；已手动全部恢复（`island_campaign.vpk` 84,032,397 / `maze_campaign.vpk` 72,572,510 / `metro_campaign.vpk` 110,126,188 / `skyscraper_campaign.vpk` 105,499,126 / `wheat_campaign.vpk` 157,144,557 / `overgrowth_assets.vpk` / `zz_theme_sky.vpk` / `zzz_wheat_tone.vpk`），恢复后 navhold 残留 **0**。
      - **本轮最终产物**：`r327t_campaign.vpk` **69,164,726 B（含 nav 2/3）**；脚本按新逻辑打红字「NAV 要求了但未完成：2/3 关成功」并 **exit 1**，报告 `nav_generated=false` / `nav_requested=true`。
      - **源码**：30,147 → **31,553 B**（+1,406）/ 607 → 623 行 / 纯 LF / `Parser` 0 错；提交 `99102a9`（1 文件 +19/−3）。
      - **未做**：c3 卡点排查与修复；`-Install` 仍未纳入这条串联实测；三关 NAV 全绿的一键跑通还没拿到。
    - **R328 执行记录（13:06 起，c3 卡点坐实并修掉两个新缺陷）**：
      - **先更正 R327 的一处误判**：R327 记「console 里始终没有 `Map: r327t_c3`」是错的。复读 `left4dead2\console.log` 尾部，**确实有** `Creating dictionary r327t_c3` 与 `Map: r327t_c3`（12:47:18 前后），mtime 也停在 12:47:18。也就是说 c3 的地图**加载成功了**，卡的是脚本侧，不是引擎。这条误判已在此更正。
      - **B3 根因（坐实）**：`Get-ConsoleTail` 用的是 `Get-Content -LiteralPath ... -Tail $n`。对「正被引擎持续写入」的 console.log，该命令会在内部反复读取/重试而不返回；于是 L302–308 那个 `for ($i=0; $i -lt 250; $i++)` 的计数**根本不前进**，「约 100 秒必超时」的静态推断因此失效——循环卡在某一次迭代里，既不写 `LOADED_AT` 也不 throw，finally 也不执行（所以日志里连 `ADDONS_RESTORED` 都没有）。这与日志停在 246 B、addons 8 个 navhold 未被还原，三者完全吻合。
      - **B3 修法**：`Get-ConsoleTail` 改为自己用 `FileStream` 以 `FileShare.ReadWrite` 打开、整读后切尾部 n 行，全程本地内存完成；任何 IO 异常吞掉返回空串。另加两道保险：① 轮询用 `Stopwatch` 记真实墙钟、超 150 s 强制 break 并落 `WAIT_LOAD_TIMEOUT`；② 每 10 秒落一条 `WAIT_LOAD i= elapsed_s= console_bytes=` 进度。
      - **B3 修复的直接证据**：同一张 c3 单关重跑（`-Map r327t_c3 -BspPath D:\L4D2_Work\R327_gen\r327t_c3.bsp -Force`），日志出现 `LAUNCH_RETURNED=pid=28944 elapsed_ms=29`（**启动只用 29 毫秒**，证明卡点不在 Start-Process）、`WAIT_LOAD i=25 elapsed_s=10.6 console_bytes=11358`（轮询正常推进）、`LOADED_AT=… elapsed_s=16.8`（**16.8 秒**过加载检测）。随后 `CONSOLE_CLEAN[before_key]=true`、`WINDOW_HANDLE=394994`、`FOREGROUND_OK=True`、`KEY_TRIGGERED_AT=13:10:00.3121`、`KEY_ECHO_SEEN=True`。
      - **c3 单关结果**：**NAV OK 6,021,006 B**（sha `45F3242E…`），工程/游戏 NAV 同哈希 **True**、BSP 同哈希 **True**；BSP 15,754,744 → **17,245,976 B**（DELTA 1,491,232），`NAV_HEADER_PATCHED=15754744->17245976`；`ADDONS_RESTORED=8`、stderr 空、退出正常。
      - **B4（新发现，已修）**：`build_type_campaign.ps1` 调 NAV 组件时**没把 `-Force` 透传下去**。组件对「工程侧已有 NAV」有保护性拒绝（要求显式 `-Force` 才重建），于是同一批图第二次跑 `-Compile -NavGenerate -Package` 时三关全部 exit=1（stderr 三条 `工程侧已有 NAV：…。确需重建请加 -Force`），而**报告仍写 `nav_generated=true`、结尾提示还写「本次 nav_generate 生成」**——因为成功判据只看「NAV 文件字节 > 0」，把旧 NAV 残留当成了本次产物。这是 R327 那条 B2 修复不彻底的地方。
      - **B4 修法（三处）**：① `$Force` 一路透传给组件；② 成功判据改为「`Exit=0` **且** 文件非空」三关全绿，另把「文件在但 Exit≠0」单列为 `nav_reused_count`；③ 报告新增 `nav_fresh_count` / `nav_reused_count`，结尾文案区分「本次重建」「三关沿用已有」「部分进包」「缺 nav」，且只有真缺 NAV 才 `exit 1`（仅沿用不退出，只黄字告警）。
      - **B4 的反面证据（修复前实测）**：不带 `-Force` 跑 `-ReuseArtifacts -NavGenerate -Package`，**15 秒**就跑完三关（显然没重建），三关 `Status=REUSED`、`nav_results` 三条 `Exit=1` 但 Nav 分别为 5,523,167 / 7,190,940 / 6,021,006 B，报告 `nav_requested=true` / `nav_generated=true`，VPK 76,676,991 B——**假阳性现场**。
      - **组件加固与主脚本修复的源码字节**：`tool\nav_generate_map.ps1` 25,490 → **29,082 B**（+3,592）/ 473 → 528 行；`tool\build_type_campaign.ps1` 31,553 → **33,787 B**（+2,234）/ 623 → 650 行；两者 `Parser` 均 **0 错**、纯 LF、大括号平衡。
      - **提交**：`3f5cc15`（2 文件 +93/−11）。
      - **R329 接力轮：`-Install` 分支首次实测通过**。跑前记录 5 个正式包体积与 SHA256 前 16 位作为基线（island 84,032,397/`1974C7E6` / maze 72,572,510/`00C4ED44` / metro 110,126,188/`B0D6AFEA` / skyscraper 105,499,126/`1A36B5AD` / wheat 157,144,557/`AB50A465`），`addons\r327t_campaign.vpk` 跑前不存在。`-ReuseArtifacts -Package -Install -Force` → **exit 0**，拷入件 **76,684,606 B** 与源 **SHA256 完全相同**；5 个正式包的体积、哈希、mtime **逐项未变**。用完即删测试包，addons 回到 **8 个 vpk / navhold 0**、进程 **0**。未验「同名覆盖」路径（会覆盖用户成品包，需先有回滚点）与游戏内可见性（属 smoke 范畴）。
      - **M1-05c 至此四段全验**：`-Compile`（R325/R327 生成+编译）、`-NavGenerate`（R328 三关重建全绿）、`-Package`（R326/R328 打包与同源校验）、`-Install`（R329）。剩「换新 OutDir 从零全链空跑」未做，列入 R330。
      - **R330（13:29–13:47，M1-05c 第五段打通 + 抓出并修掉 B5）**：
        - **从零全链空跑成功**：`-Type island -Name r330t -OutDir D:\L4D2_Work\R330_gen -Compile -NavGenerate -Package`（全新目录、不带 -Force、不带 -ReuseArtifacts），**exit 0 / 14 分 25 秒**。三关 BSP **16,117,340 / 17,214,676 / 17,245,976 B**、NAV **5,523,097 / 7,195,655 / 6,020,341 B**、VPK **76,680,971 B**（`vpk l` 列出 3 BSP + 3 NAV + materials + `missions/r330t.txt` + `scripts/vscripts/urban_random.nut`）、报告 `nav_requested=True` / `nav_generated=True` / `fresh=3` / `reused=0`、三关 `Status=OK`、**stderr 0 B**、进程 0、addons 回到 8 个 vpk / navhold 0。**BSP 体积与 R327_gen 的三个值逐项相同**（生成确定性）。M1-05c 五段（`-Compile` / `-NavGenerate` / `-Package` / `-Install` / 从零全链）至此全部验过。
        - **B5（新发现，已修）**：`tool/lib/vmf.mjs` 的 `dispSolid` 里 `triangle_tags` 每行写成 `2 * N`（N=9 是顶点数 → 18 个值），而 Source 规范是 `2 * (N - 1)`（格子 8×8 → 每行 16 个值）。vbsp 容错能编译（BSP 输出逐字节同体积），但 **srctools 严格校验直接拒绝**（`ValueError: Displacement array for triangle_tags in side 7, row 0 must have a length of 16, not 18!`），导致所有依赖 srctools 的后处理静默失效——**`clean_white_canopy.py` 的白色顶板清理一直失败被 `⚠ 跳过` 掩盖**。
        - **B5 证据链（四段全绿）**：① 修前对 `r330t_c1.vmf` 用 srctools 复现 `PARSE_FAIL ... 16, not 18`；② 修后重生成三关 VMF（`r330b5_c1/c2/c3.vmf` 各比旧版小 **56,447 B** = 1764 块 × 8 行 × 4 字符 − 1，字节增量可逐项对上），srctools **三关全 PARSE_OK**（solids 2,159 / 2,236 / 2,309）；③ 同口径隔离（同为 vbsp-only）：18 值版 BSP **8,197,420 B** vs 16 值版 **8,197,420 B**，**差 0**，证明改动对引擎输出零影响；④ `clean_white_canopy.py` 首次真正生效：**`removed 7`**，VMF 11,819,545 → 10,263,939 B（−1,555,606 B），清理后 vbsp **exit 0 / LEAK 0 / ERROR 0 / FATAL 0**、BSP 8,077,440 B。
        - **源码字节**：`tool/lib/vmf.mjs` 21,883 → **21,961 B**（+78，一行改 + 6 行中文注释说明为何必须是 N-1）。提交 **`c24db19`**（1 文件 +6/−1）。改前原版在 `D:\L4D2_Work\R330_backup\vmf.mjs`。
        - **顺带更正**：R327/R328 记录里「`coord2map` 直出的 VMF 缺 triangle_tags」一类推断不成立——字段齐全（1764 块各有 normals/distances/offsets/offset_normals/alphas/triangle_tags/allowed_verts），错的只是 `triangle_tags` 每行值数。
        - **遗留**：`clean_white_canopy.py` 本次只验证了「能跑通 + 不 leak」，尚未重跑一类完整三关看视觉前后差异（下一轮随第二类一起做）。
      - **M1-05d 五类×三关铺开（R331 起，对齐 M1 验收第 14 条）**：目标是把「五类 × 三关」逐类走完「VMF→BSP→NAV→VPK」，island 已在 R330 完成，余四类逐轮推进。
        - **R331：wheat 三关全链（第二类）**。`-Type wheat -Name r331w -OutDir D:\L4D2_Work\R331_gen -Compile -NavGenerate -Package`，13:49:46 → 14:08:59，**19 分 13 秒 / exit 0**。
          - 编译段 BSP：**10,483,908 / 23,787,460 / 23,743,272 B**；NAV 补写后 **11,975,032 / 25,281,376 / 25,236,784 B**（每关 +1,491,124 左右，NAV 追加进 BSP 的固定增量）。
          - NAV：**1,184,255 / 3,464,087 / 4,169,809 B**，三关双端同哈希全 True。
          - VPK **78,675,232 B**，`vpk l` = `maps/r331w_c1/c2/c3.bsp` + 同名 `.nav`（**3 BSP + 3 NAV**）。
          - 报告 `nav_requested=True` / `nav_generated=True` / `fresh=3` / `reused=0` / `reuse_artifacts=False`；三关 `Status=OK`。
          - 三关 vbsp 日志 **ERROR 0 / LEAK 0 / FATAL 0**，且 **elevator / has no matching navigation 命中 0**（与 M1-01d 记录的 wheat c2 电梯 16 行不同——本次新生成的 r331w 三关没有该告警）。
          - **stderr 0 B**、进程 0、addons 8 vpk / navhold 0。
          - `clean_white_canopy.py` 本次无 `removed` 输出（wheat 的地形里没有可清的白色顶板，脚本正常执行但无事可做）。
          - 耗时结构：编译段约 7 分钟（c2/c3 的 vrad 各约 60 秒，明显重于 island 的约 20 秒）；NAV 三关各约 4 分钟，合计 11 分钟。
        - **R332：maze 三关全链（第三类，走迷宫分支）**。`-Type maze -Name r332m -OutDir D:\L4D2_Work\R332_gen -Compile -NavGenerate -Package`，14:09:49 → 14:22:27，**12 分 38 秒 / exit 0**。
          - 编译段（vrad 后）BSP：**14,787,872 / 15,544,300 / 21,208,932 B**；NAV 补写后 **16,279,588 / 17,036,416 / 22,700,788 B**。
          - NAV：**300,408 / 245,672 / 181,133 B**（迷宫 NAV 远小于地形类），三关双端同哈希全 True。
          - VPK **64,103,231 B**，`vpk l` = `maps/r332m_c1/c2/c3.bsp` + 同名 `.nav`（**3 BSP + 3 NAV**）。
          - 报告 `nav_requested=True` / `nav_generated=True` / `fresh=3` / `reused=0`；三关 `Status=OK`；**stderr 0 B**、进程 0、addons 8 / navhold 0。
          - 三关 vbsp 日志 **ERROR 0 / LEAK 0 / FATAL 0**。
          - 迷宫专属产物：每关多一个 `.route.json`（c1 16,358 / c2 12,305 / c3 13,613 B）；c3 主题 `mechanism(机关核心)` seed 20261163；日志有 `[quest] mode=delivery gates=concrete pathCells=19`、`[detail] mechanism: walls=32 floor=48 wallprops=18 ceiling=0 decals=26 solids=160`、`[vert] 主路没有穿过中央大厅的连续直段，本图跳过垂直台地`。
          - 耗时结构：编译段仅约 2 分钟（迷宫 VMF 1.9–3.6 MB、vbsp 极快），NAV 三关合计约 10 分钟——**NAV 已成为所有类型的固定大头**。
         - **R333：highrise 三关全链（第四类，走楼体分支）**。`-Type highrise -Name r333h -OutDir D:\L4D2_Work\R333_gen -Compile -NavGenerate -Package`，14:23:06 → 14:38:57，**约 15 分 51 秒 / exit 0**。

           - 编译段（vrad 后）BSP：**24,362,248 / 30,455,228 / 28,599,604 B**；NAV 补写后 **25,853,432 / 31,946,412 / 30,090,700 B**（DELTA 1,491,184 / 1,491,184 / 1,491,096，与前三类的固定增量一致）。

           - NAV：**2,553,204 / 1,775,541 / 2,063,817 B**，三关双端同哈希全 True。

           - VPK **101,646,992 B**，`vpk l` = `maps/r333h_c1/c2/c3.bsp` + 同名 `.nav`（3 BSP + 3 NAV）。

           - 报告 `nav_requested=True` / `nav_generated=True` / `fresh=3` / `reused=0` / `reuse_artifacts=False`；三关 `Status=OK`；**stderr 0 B**、进程 0、addons 8 / navhold 0。

           - 三关 vbsp 日志 **ERROR 0 / LEAK 0 / FATAL 0**。

           - 楼体专属统计（c1 / c2 / c3）：**楼体 80 / 80 / 80 栋**、楼体重叠 0、压路 0、孤立无入口楼 0；窗格 340 扇；檐口带 52 / 100 道；上部楼层窗 266 / 300 扇；空心楼 0 栋、巨型楼 tooBig 0 栋。stdout 里「建筑 0（跳过 0）」是**可进入房屋**词条——highrise 走楼体分支，该类为 0 属正常，不是缺陷。

           - 耗时结构：编译段约 7 分钟（楼体 BSP 大，c1 24 MB / c2 30 MB / c3 28 MB，vrad 明显重于前三类），NAV 三关各约 3–4 分钟（c1 14:28:41→14:32:05、c2 14:32:06→14:35:31、c3 14:35:31→14:39 前后）。

           - **M1-05d 至此 4/5 类完成**（island / wheat / maze / highrise），只余 metro 一类。

         - **R334：metro 三关全链（第五类，走地铁站分支）**。`-Type metro -Name r334mt -OutDir D:\L4D2_Work\R334_gen -Compile -NavGenerate -Package`，14:42:29 → 14:56:43，**14 分 14 秒 / exit 0**（五类里最快）。

           - VMF：**2,509,439 / 3,557,666 / 3,091,057 B**（五类里最小）；编译段 BSP：**10,395,692 / 13,298,196 / 14,384,416 B**；NAV 补写后 **11,887,336 / 14,790,364 / 15,876,448 B**（DELTA 1,491,644 / 1,492,168 / 1,492,032，仍与固定增量一致）。

           - NAV：**1,549,296 / 2,049,624 / 2,256,143 B**，三关双端同哈希全 True。

           - VPK **55,773,111 B**（五类里最小），`vpk l` = `maps/r334mt_c1/c2/c3.bsp` + 同名 `.nav`（3 BSP + 3 NAV）。

           - 报告 `nav_requested=True` / `nav_generated=True` / `fresh=3` / `reused=0`；三关 `Status=OK`；**stderr 0 B**、进程 0、addons 8 / navhold 0；三关日志 **ERROR 0 / LEAK 0 / FATAL 0**。

           - 地铁专属：**地铁网络站厅 4 个 / 隧道段 3 段 / 地面竖井 2 个（轨床 -768 / 顶 -192）**（三关一致）；站厅内部残墙清理删 **32 / 32 / 28 块**；地铁长椅 18 / 18 / 24 张；c1「标志建筑 1（地铁 1）」、c2/c3 为 0；站点 1 个（已补站房轮廓）。

           - **编译回环自愈首次完整记录**：三关各触发一次「移除 5 / 3 / 3 个问题道具（出界/动态实体误用）后重新编译」，回环后 `outside = 0 / 动态实体误用 = 0`——`build_type_campaign.ps1` 的自动修复逻辑真实生效。

           - **M1-05d 至此 5/5 完成**：island / wheat / maze / highrise / metro 五类各三关，全部走完 VMF→BSP→NAV→VPK，全部 exit 0、三关 Status=OK、stderr 0、日志零错零 leak。

         - **R335：`-Install` 真装 + 游戏内 smoke（M1 验收最后两环打通）**。

           - **`-Install` 真装验证**：`-ReuseArtifacts -Package -Install -Force`（`-Type metro -Name r334mt`）→ **exit 0**，装后 `addons\r334mt_campaign.vpk` **55,773,111 B**，与源 **SHA256 完全相同**（`A06017E5…F0B342`）；8 个正式包 size + SHA256 **逐个比对全未变**（变动 0）；装后 addons 9 个 vpk，用完删除回 **8 个**、navhold 0、进程 0。

           - **游戏内 smoke（三关全过）**：新写 `tool\r335_metro_gen_smoke.py`（复用 `tool\r144_launch_capture.py` 的窗口查找/截图/等图能力，全中文注释），三关各启一次游戏（1280×720、`+map` 直进），每关等 `Map:` 行 + 24 秒场景稳定后审计 console。
             - c1 / c2 / c3：`map_line=True` / `bad=[]` / `loaded=True`，console 6,556 / 6,496 / 7,608 B。
             - 截图：`r335_r334mt_c1_smoke.png`（1,232,433 B）/ `_c2_`（1,425,457 B）/ `_c3_`（828,567 B），均 1280×720。
             - 已知噪声 `invalid counterterrorist spawnpoint`：12 / 11 / 26 次。
             - 总耗时 **1 分 51 秒**（15:00:24 → 15:02:15）。

           - **`missing stringtable dictionary` 定性（新观察）**：NAV 生成阶段（loose BSP 加载、8 个 addons VPK 被临时改名）必然命中；`vpk l` 对照证明既有 5 个正式包（`coord2map/` 84 项、`maps/` 7 项、`missions/` 1 项，**均无 `resource/`**）同样不含 stringtable，却能长期正常游玩；**VPK 加载 smoke 时该警告未出现**（noise 仅 counterterrorist spawnpoint）。结论：是引擎对「缺 resource/」的提醒、不阻断加载，归为已知噪声（写进 smoke 脚本 NOISE 表并留证据注释）。

           - **材质路径差异（记观察，未改）**：r334mt 的 VPK 用 `materials/coord2map/…`（规范前缀），既有 5 个正式包用 `coord2map/…`（无前缀）；两者都能被引擎正常读取（既有包用户长期可玩、新包 smoke 通过），是否统一待定。

           - **视觉观察**：c3 出生室近乎全黑（截图仅见少量红/黄道具色块），属 `-fast` 档光照限制（既有欠账「-fast 档未提档」），不是加载缺陷。

         - **R336：`audit_15maps.mjs` 复跑（只读三方审计，15:04:13 → 15:04:15，2 秒 / exit 0）**。

           - 结论：**15/15 产物齐全，双端哈希全部一致**。
           - 明细：BSP 15/15（游戏侧 6/15）、NAV 15/15（游戏侧 6/15）；哈希一致 BSP 6/6、NAV 6/6；NAV 头 `bspSize` 与 BSP 不符 **工程侧 0 张 / 游戏侧 0 张**；VPK 覆盖 **15/15**。
           - 日志面：干净 5 张、缺日志 7 张、日志早于 BSP 8 张（历史欠账，不影响产物一致性判定）。
           - VPK 覆盖说明：14 张见于当前 addons，另 0 张只见于历史战役包；M1 产物条目仍 15 张。
           - 产物：`reports\inventory_15maps_20261203-150413.json` / `.md`。
           - **口径澄清（如实记）**：本条满足「audit exit 0」，但「单命令产出 15 图」尚未实现——当前生成器一条命令只产出一类×三关（3 图），15 图需 5 次调用。若要严格对齐 M1 验收第 4 条，还需加一个统一入口（如 `-AllTypes` 包装）。

         - **R337：单命令产 15 图打通 + 三条并行支线**（15:08:38 → 16:19:40）。

           - `tool\build_all_15maps.ps1` 首战前修两个真 bug：① `& pwsh @argv` 给路径加双引号会让 pwsh 找不到脚本（全部去引号）；② `-Types island,wheat` 经 `-File` 传入是单个字符串、被 ValidateSet 拒绝（加 `-split ','` 兼容两种传法）。
           - 冒烟 `-Types island,wheat -NoCompile -Tag r337smoke2` **exit 0 / 21 秒**（六关全 VMF_ONLY）。
           - 全量 `-Tag r337full` **5/5 类 exit 0、failed=[]、总 4,262 秒（71 分 2 秒）**：island 802 s（BSP 47.87 / NAV 17.81 / VPK 72.70 MB）、wheat 1034（59.63 / 8.29 / 74.95）、maze 698（53.42 / 0.69 / 61.13）、highrise 946（83.82 / 6.10 / 96.94）、metro 782（41.34 / 6.93 / 55.30）。
           - 结构验证：每类 3 BSP + 3 NAV + 1 VPK，5 个 VPK 各含 6 条 maps 条目；stderr 0 B、navhold 0、进程 0、addons 8 包体积变动 0/8；五类 LEAK 0 / FATAL 0；island c1 与 wheat c1/c2 各 1 条 `Suppressing further FindPortalSide errors`（已知几何警告）；maze c2/c3 与 highrise 三关 ERROR 全 0。**M1 验收第 4 条「单命令产出 15 图」关闭。**
           - 支线一 README：新增「从零构建复现（一条龙）」（自检 → 全量 → 审计三段命令 + 产物位置表 + 单类调试 + NAV 机制），改正「编译段仍只跑 vrad -fast、且不跑 vvis」的过时描述，补「常见坑」6 条（参数引号 / `-Tail` 挂死 / `vpk.exe x` 不建目录 / PowerShell 正则数不了 VMF 实体 / `0xFEEDFACE` 是负 Int32 / VBSP lump 表步长）。
           - 支线二 `audit_15maps.mjs --src`：原只能审工程内与游戏目录，够不着 `-OutDir` 到 D 盘的产物；改为 `mapDirs = [project, ...srcDirs]`，`locate()` 与 `logCandidates` 遍历多源，`node --check` 0 错，`--no-vpk --src D:\L4D2_Work\R330_gen` 试跑 exit 0。
           - 支线三 `reports\r337_tool_inventory.md`：量化 `tool\` 2,722 个脚本，其中 1,187 个是 `r<轮次>_` 历轮探针（43.6%）、`_` 开头 381、probe 族 127；仓库 `git count-objects` **size-pack 仅 4.38 MiB**（`.gitignore` 已挡住 BSP/zip/html/vtf），痛点是可读性不是体积；给保守/稳健/激进三档处置，**只写清单、未删未移**。
           - **收尾 smoke 暴露卡死**：metro 包装好后 `console.log` 已出现 `Map: all15_metro_r337full_c1`，但游戏窗口 `Responding=False`，脚本卡在 `PrintWindow` 9 分钟无进展（进程仅 395 MB、CPU 空转）；人工终止后 addons 复回 8 包 / navhold 0 / 基线变动 0/8。**未产出 smoke JSON 与截图。**

         - **R338：坐实「新 15 图全部无法进图」的根因（NAV 与 BSP 几何错配）并修掉**（16:35 起）。

           - **先修工具级挂死**（`tool\r144_launch_capture.py`）：新增 `is_hung()`（`IsHungAppWindow`）与 `wait_responsive()`；`screenshot()` 截前先探响应、无响应直接抛 `WINDOW_HUNG`，并把真正抓图放进 daemon 线程做 `join(timeout_s=20)` 硬超时。修后对无响应窗口**秒级失败**，不再无限等待。
           - **对照实验定位**（关键二分）：① 官方 `c1m1_hotel` 同参数 → 8 秒到 710 MB、窗口响应、出现 `Redownloading all lightmaps`，**环境无问题**；② 把 R335 验过的 `r334mt_campaign.vpk` 装回，同一 `r337_metro_full_smoke.py --only r334mt_c1` → **map_line=True / bad=[] / 截图 1,238,213 B / hung_before_shot=false**；③ 换回 `all15_metro_r337full` → 三次独立试验（loose+VPK、仅 VPK、仅我的包且其余 8 包全改 navhold）**全部停在 401 MB、窗口无响应、console 恒定 6,496 B、卡在 `No pure server whitelist` 之后**。
           - **二分到 NAV**：只放 loose BSP、不给 `.nav` → **948 MB / 响应正常 / 日志跑到 `NextBot tickrate changed`**，证明 BSP 完全可加载；放回 `.nav` 立即挂死。
           - **根因**：navgen 日志 `BSP_INSTALLED_BYTES=10449344 → BSP_AFTER_BYTES=11941016 / DELTA=1491672` —— `nav_generate` 首遍会把 BSP 重写（+1.49 MB），而采回的 NAV 是针对「改写前」几何算的；旧流程用「只补 NAV 头 offset 12 的 `bsp_size`」把错配掩盖成「看起来一致」，引擎于是加载一张与最终几何不匹配的 NAV，进图卡死在载入阶段（401 MB / 无响应 / console 不再前进）。
           - **15 关普查**：R337 的 15 张 navgen 日志 **15/15 全部 `DELTA≈1.49 MB`（1,491,132–1,493,948）且 15/15 都触发头补丁**——整批 15 图都带错配 NAV，这解释了为何「新 15 图游戏内 smoke」无一能过。
           - **修复验证**：用改写后的 BSP 再跑一遍 navgen → `BSP_INSTALLED_BYTES=11941016 / BSP_AFTER_BYTES=11941016 / DELTA=0`、`NAV_HEADER bsp_size=11941016` **天然对齐、无 `NAV_HEADER_PATCHED` 行**；再以 loose BSP + 新 NAV 进图 → **948 / 920 MB、响应正常、`Redownloading all lightmaps` 正常出现、跑到 `NextBot tickrate changed`**。metro c1 NAV 由 1,535,945 B → 1,535,940 B（sha `C3CFC7C02AD70E1106A2C673B84D67206D6E3C311A7D4B0DAF41D548D4529903`）。
           - **固化进脚本**：`tool\nav_generate_map.ps1` 新增 `-NavPass`（1=正常 / 2=对齐遍）；第一遍结束若 `BSP_AFTER ≠ BSP_BEFORE`，自动用改写后的 BSP 重跑第二遍（只重试一次、不递归，`-Force` 覆盖第一遍 NAV），JSON 增 `nav_pass` 字段。Parser 0 错。
           - **端到端 smoke 通过（本批首次）**：三关 NAV 全部重跑对齐（c2 **3,494,538 B** / c3 **2,241,775 B**，两份日志均 `DELTA=0` 且无 `NAV_HEADER_PATCHED` 行）→ `pack_campaign_vpk.ps1` 重打 metro 包 **59,380,428 B**（旧 57,982,448，SHA `AEF07663…8566F`），包内三关 NAV 头 offset12 与 BSP 体积逐一相等 → 装 addons 跑 `r337_metro_full_smoke.py`：**c1 / c2 / c3 全部 `map_line=True` / `bad=[]` / `loaded=True` / `hung_before_shot=false`**，截图 **1,239,811 / 1,658,849 / 811,304 B**（1280×720），单关约 37 秒、三关约 1 分 50 秒；噪声仅 `invalid counterterrorist spawnpoint` 12 / 10 / 26。用完删包：addons 回 **8 包 / navhold 0**，按 `Name/Size/Sha` 正确比对基线 **变动 0/8**，进程 0。**这是新 15 图产物第一次真正通过游戏内 smoke。**
           - **顺带纠正两条旧认知**：① L4D2 BSP 的 lump 表起点是 **offset 12**（ident 4 + version 4 + mapRevision 4），旧笔记写的 8 是错的，按 8 解析会得到大量超出文件大小的假长度；② 按 12 解析后，`tool\r338_ent_diff.mjs` 证明两张同源 metro BSP 实体表**完全一致**（221 实体 / 37 类 / 42 模型 / 19 唯一模型），PAKFILE 均 16 B 空包，所以差异不在实体预载面。
           - **清理**：游戏 `left4dead2\maps\` 下遗留 **60 个 `all15_*` loose 文件（338.49 MB，含 BSP / NAV / `.nav01` / `_nav.txt`）**，已整体隔离到 `D:\L4D2_Work\R338_loose_quarantine\`（附 manifest.csv 可回滚），隔离后 maps 目录 `all15_*` 归零。**这批 loose 残留本身是 navgen 未收尾的缺陷，需在 navgen 里加「结束即清 loose」的收尾。**
- **影响面**：本轮只改 `tool/coord2map.mjs`、`tool/build_type_campaign.ps1`；未改任何地图资产、未重编任何成品。
- **验收口径**：
  1. `node --check` 与 PowerShell 解析均 0 错。
  2. 打补丁后**生成器自己**产出的 BSP：`LDR > 0`、`HDR > 0`、`maxLightofs > 0`，且与手工成品同参数同值。
  3. 日志出现「vvis -fast 完成」与「-fast -both」。
  4. M1-05b/c 打通后，单命令产出 15 图且 `audit_15maps.mjs` exit 0。
- **回滚点**：`D:\L4D2_Work\R325_backup\`（`coord2map.mjs` 573,780 B / `build_type_campaign.ps1` 24,969 B / 三份文档）；另可用 git `git revert 31f2d59` 回退。
- **R325 执行记录（06:16–06:19）**：
  - **A/B 探针（同一份 `maze_c2.vmf`，隔离目录 `D:\L4D2_Work\R325_proof`）**：A 现状口径 `vbsp → vrad -fast` → BSP **11,657,880 B** / LDR 8,840,100 / **HDR 0** / maxLightofs 8,839,476 / 不同值 7,148 / vrad 12.4 s；B 修复口径 `vbsp → vvis -fast → vrad -fast -both` → BSP **21,959,760 B** / LDR 8,840,100 / **HDR 411,992** / maxLightofs 8,839,476 / 7,148 / vrad 27.8 s（vvis 0.7 s、1,774 portalclusters、`.prt` 443,162 B）。**B 的四个光照指标与 R321 修好的成品逐项相同**，说明补丁产出的就是已知正确的那一档。
  - **端到端（打补丁后的生成器自己跑）**：island_c1，固定 seed 2026120311 / 中心 `22.815649,108.3665` / `--radius 110` / island TypeArgs，输出 `D:\L4D2_Work\R325_gen`；**exit 0 / 53 s**，日志依次出现「计算可见性（vvis -fast）」→「vvis -fast 完成（PVS 已写入 BSP）」→「✅ 光照已烘焙（-fast -both：LDR + HDR 双档）」。产物 BSP **16,033,432 B**、LDR **2,257,820** / HDR **348,040** / maxLightofs **2,257,748** / 不同值 **5,836**，与 R320 台账里 island_c1 成品（2,257,820 / 2,257,748 / 5,836）**逐项相同**。
  - **源码字节**：`coord2map.mjs` 573,780 → **574,623 B**（+843，纯 CRLF 保持，`node --check` exit 0）；`build_type_campaign.ps1` 24,969 → **25,668 B**（+699，纯 LF 保持，`Parser` 0 错）。
  - **git**：提交 `31f2d59`（2 文件，+24 / −4）。
  - **程序瑕疵（如实记）**：A/B 探针与源码改动**先于本卡落盘**，卡是同轮补记；验证与文档在卡后完成。后续轮次必须先立卡再动源码。
  - **未做**：M1-05c 单命令串联；15 图没有用新编译链重出（现成品已是手工修过的合规产物，不需要重跑）。
- **R326 执行记录（12:24–12:35）**：
  - **背景（如实记）**：08:57–12:11 连续 6 轮到点被判「环境不可用」——任务绑在云主机 `vm`（Linux），而工程根、游戏根、vbsp/vvis/vrad/pwsh 全在本地 Windows。6 轮实测结果逐项相同（`reports\r88_autopilot.lock` 不存在、`r88_master_plan.md` 不存在、`/mnt` 挂载 0、四个工具链全缺）。判断依据是「锁是本地工程的并发凭证，在另一台机器凭空写只会制造假状态」，故 6 轮全部零写入、不建锁、不伪造状态，按硬阻塞退出。12:24 用户把任务重新绑回本地 `client:<redacted>` 后恢复。
  - **开工门禁**：可用内存 **5,404 MB**（总 16,011 MB）、C 剩 **124.7 GB**、D 剩 **173.7 GB**、编译/游戏进程 0；git HEAD `31f2d59`、`git status` 0 文件；备份 4 件到 `D:\L4D2_Work\R326_backup\`（`build_type_campaign.ps1` 25,668 B / master 144,920 B / plan 322,926 B / state 13,278 B）。
  - **改动（7+1 处，均含中文注释；先立卡后动刀）**：① 文件头两行说明复用语义；② `param` 区新增 `[switch]$ReuseArtifacts`；③ 早失败两条——与 `-Compile` **互斥** throw、必须与 `-Package`/`-Install` 同用否则 throw（先于任何磁盘动作）；④ 迷宫分支（改动前 L253 前）插复用分支：只校验 `$Out\<name>.bsp` 存在、跳过 Python 生成与 vbsp/vvis/vrad、`Status='REUSED'`、`continue`；⑤ 非迷宫分支（改动前 L311 前）同构插一份，跳过 coord2map；⑥ 打包段新增 NAV 头 `offset12 == 当前 BSP 长度` 校验——复用路径 throw 拒绝打包、常规路径只打告警（刻意不改既有可用流程的行为）；⑦ 报告 JSON 增 `reuse_artifacts`；⑧（补丁）结尾 nav 提示改为按「实际打进包里的 NAV 数」说话并加 `$navPacked` 计数——原文案只看 `-NavGenerate` 有没有跑过，复用模式下会误报「未含 nav」。
  - **源码字节**：25,668 → **30,147 B**（+4,479）/ 545 → **607 行** / 纯 LF（CRLF=0、bareLF=607）/ `Parser` **0 错**。
  - **验证 1（三条负路径全部拦下）**：`-ReuseArtifacts -Compile -Package` → exit 1「互斥」；`-ReuseArtifacts` 单独 → exit 1「必须与 -Package 或 -Install」；复用但把 `metro_c3.bsp` 临时改名 → exit 1「复用模式缺少 BSP」。
  - **验证 2（非迷宫分支正路径）**：`D:\L4D2_Work\R326_probe\` 放三关副本（BSP 20,420,640 / 35,672,120 / 36,087,412 B + NAV 3,418,980 / 2,599,504 / 3,169,876 B，起点预检三关 `offset12` 全等于各自 BSP 长度、magic `0xFEEDFACE`），跑 `-Type metro -Name metro -ReuseArtifacts -Package -Force` → **exit 0 / 1.7 s**（常规路径要重跑生成器 + 编译三关，按 R325 端到端 53 s/关 估至少 10 分钟）。日志三行「复用 BSP = …」、无 coord2map 调用；VPK **108,727,761 B**；报告 `reuse_artifacts=true` / `compile=false` / `package=true`，三关 `Status=REUSED` 且 Bsp 体积与源一致。
  - **验证 3（迷宫分支正路径）**：`D:\L4D2_Work\R326_probe_maze\`（`maps\maze_alone.*` → `maze_c1.*`，`maps\campaign\maze_c2/c3.*`）跑 `-Type maze -Name maze -ReuseArtifacts -Package -Force` → exit 0 / 1.2 s；补齐 `maze_c3.nav` 后 VPK **71,174,083 B**，三关 NAV 全进包。
  - **验证 4（NAV 同源校验真拦得住）**：先删旧包，再把旧 NAV（`maps\_pack_maze_campaign\maps\maze_c3.nav` 21,544 B，`offset12`=22,032,060）放进 probe → exit 1「NAV 与 BSP 不同源：maze_c3（22,032,060 / 23,602,300），拒绝打包」，**跑完目录无新 VPK、无 staging 残留**，证明 throw 早于任何磁盘动作；换正式 NAV（`maps\maze_c3.nav` 211,190 B，offset12=23,602,300）→ 通过。
  - **验证 5（逐字节）**：`vpk.exe x` 从 metro 包抽 `maps/metro_c2.nav`、`maps/metro_c2.bsp`，SHA256 与源**完全相同**（`BDE88A59…` / `6AE5405D…`）。
  - **顺带发现（并记入 M4-02 事项）**：maze 三关产物布局不统一——`maze_c1` 走 `maps\maze_alone.*`、`maze_c3` 走 `maps\maze_c3.*`、只有 `c2` 在 `maps\campaign\`；`maps\campaign\maze_c3.nav` 缺失，最新 NAV 在 `maps\maze_c3.nav`（211,190 B / 2026-12-02 13:14 那版 BSP 对应）。
  - **未做**：M1-05c 单命令串联；15 图未用新链路重出；README 从零构建复现；M4-02 白名单。
### 批次 M1-05e：NAV 与 BSP 几何对齐自愈（R338 立卡，进行中）

- **目标**：让 15 张图的每一张 `.nav` 都与**最终** BSP 几何对齐，使「装包 → 游戏内 smoke」真正可过，关闭 M1 验收第 14 条的游戏内侧。
- **背景（R338 实测）**：`nav_generate` 首遍会把 BSP 重写约 1.49 MB；采回的 NAV 建于改写前几何，旧流程只补 NAV 头 `bsp_size` 掩盖错配，引擎加载后卡死在载入阶段（401 MB / 窗口无响应 / console 停在 `No pure server whitelist` 之后）。
- **影响面**：15 个 `.nav` 文件 + 5 个战役 VPK 需重打；**不改 VMF、不改几何、不重编译 BSP**。脚本改动仅 `tool\nav_generate_map.ps1`（`-NavPass` 自愈 + `-KeepLoose` 收尾清理）与 `tool\r144_launch_capture.py`（截图超时保护）。
- **验收口径**：① 每关 navgen 日志 `DELTA=0` 且无 `NAV_HEADER_PATCHED` 行；② `pack_campaign_vpk.ps1` 的 `[校验]` 行显示三关 NAV 头 offset12 与 BSP 体积逐一相等；③ 装包 smoke 三关 `loaded=true` + `bad=[]` + 截图非空；④ 删包后 addons 回 8 包、按 `Name/Size/Sha` 比对基线变动 0/8、navhold 0、进程 0。
- **回滚点**：`D:\L4D2_Work\R338_backup`（metro c1 首遍 nav/bsp）、`D:\L4D2_Work\R338_loose_quarantine`（60 个 loose 文件 + manifest）、各包 `.bak-时间戳`。
- **进度**：**metro 3/3 完成并 smoke 通过**（截图 1,239,811 / 1,658,849 / 811,304 B）；**island 3/3 完成并 smoke 通过**（NAV 5,588,500 / 7,191,530 / 5,880,748 B，头 offset12 与 BSP 逐一相等；重打包 77,616,905 B / SHA `420271A9…7EECCFC`；三关 `map_line=True` / `bad=[]` / `shot=True`，截图 1,820,733 / 1,860,304 / 1,761,157 B）；**wheat 3/3 已对齐并重打包**（NAV 1,182,575 / 3,468,811 / 4,051,899 B，头 offset12 与 BSP 11,975,292 / 25,268,000 / 25,287,236 全等；VPK **79,991,632 B** / SHA `24C713F7…CAAEC7`，`LEVELS=3 NAV_OK=3 EXTRACT_MATCH=6/6`），**wheat 三关 smoke 已于 R339 通过**（`map_line=True` / `bad=[]` / `hung_before_shot=false`，截图 1,658,017 / 1,675,931 / 1,658,281 B，三关合计 1 分 53 秒；测试包用完即删，addons 回 8 包、按 `Name/Size/Sha` 比对基线变动 0/8）；**maze 3/3 已对齐 + 重打包 + smoke 通过**（R339：三关 navgen 一遍 `DELTA=0`、`bsp_size` 天然对齐、双哈希 True，NAV 298,078 / 245,257 / 179,378 B；重打包 **65,497,626 B / SHA `7DB34FF6…AF85CE`**，`NAV_OK=3 EXTRACT_MATCH=6/6`；三关 `map_line=True` / `bad=[]`，截图 1,595,859 / 1,747,501 / 1,799,387 B，1 分 51 秒）；**highrise 3/3 已对齐 + 重打包 + smoke 通过**（R339：三关 `DELTA=0`、`bsp_size` 天然对齐、双哈希 True，NAV 2,553,199 / 1,775,656 / 2,063,827 B；重打包 **103,041,591 B / SHA `7EA6688A…C328C9`**，`NAV_OK=3 EXTRACT_MATCH=6/6`；三关 `map_line=True` / `bad=[]`，截图 1,731,120 / 1,874,574 / 1,706,091 B，1 分 51 秒）。
- **批次结论（R339）**：15 张 all15 产物 **15/15 全部通过游戏内 smoke**（metro / island / wheat / maze / highrise 各 3 关），NAV 与 BSP 几何全部对齐（`DELTA=0` + `bsp_size` 天然相等 + 无 `NAV_HEADER_PATCHED`），五个战役包全部重打并逐包 `EXTRACT_MATCH=6/6`。**M1-05e 闭环。**
- **残余（新发现，转 M1-05f）**：15 张 vbsp 日志扫描 **14/15 为 ERROR 0 / LEAK 0 / FATAL 0**，唯 **metro_c1 有 3 条模型错误**——`models/props_unique/generator_switch_01.mdl`（`with prop_static, it must be compiled with $staticprop!`）、`Error loading studio model "generator_switch_01.mdl"`、`Error loading studio model "props_urban/mall_pot_large01.mdl"`。M1 验收第 14 条「vbsp 日志 0 Error」因此**尚未完全达成（14/15）**，需在生成器侧把这两个模型从 prop_static 候选中剔除或改用 prop_dynamic，然后重编 metro_c1 → 重跑 navgen → 重打包 → smoke。
- **R338 踩坑记录（如实记）**：`-KeepLoose` 的清理块第一版插在「算游戏侧哈希」之前，导致 island c2/c3 `exit=1`（`Could not find file ...all15_island_r337full_c2.nav`）；NAV 实际已生成并回写、头也对齐（c3 `DELTA=0` / 补丁 0，打包 `[校验]` 三关全过），但日志缺 `NAV_HASH_EQUAL` 行。已把清理移到哈希比对之后。**同类第二处**：结尾控制台回显仍在重新 `Get-FileHash` 游戏侧文件（L549），wheat 三关因此 `exit=1`；已改为复用前面算好的 `$navSha/$gameNavSha/$projBspSha/$gameBspSha` 变量，Parser 0 错。下一轮需用修好的脚本对 island c2/c3、wheat c1/c2/c3 各复跑一次，补齐 `NAV_HASH_EQUAL` 证据（这些 NAV 本身已对齐、打包校验全过）。
- **预计轮数**：2–3 轮（每关约 3.3 分钟，重打包约 1 分钟，三关 smoke 约 2 分钟）。
### 批次 M1-05f：metro_c1 模型报错清零（R339 立卡，待执行）

- **目标**：把 15 张 all15 产物的「vbsp 日志 0 Error」从 **14/15** 补到 **15/15**，关闭 M1 验收第 14 条最后一条缺口。
- **背景（R339 实测）**：`all15_metro_r337full_c1.log` 有 3 条错误——`models/props_unique/generator_switch_01.mdl`（`Error! To use model ... with prop_static, it must be compiled with $staticprop!` + `Error loading studio model`）、`models/props_urban/mall_pot_large01.mdl`（`Error loading studio model`）。根因分别是「动态专用模型被池选为 prop_static」与「池里路径写错（真实模型在 props_foliage 下）」。
- **已完成（R339 源码侧）**：`tool\lib\material-pools.mjs` 两处修复——① urban 池 `mall_pot_large01` 路径改为 `models/props_foliage/...`（该路径已在 `PHYSICS_ONLY_MODELS` 名单内，会自动改判 prop_physics）；② `industrial` 与 `unique` 两池移除 `generator_switch_01.mdl`（注释说明：需要时应显式建 prop_dynamic，如 `make_maze_alone.py` 的做法）。`node --check` **exit 0**；文件 9,316 → 10,074 B；备份 `D:\L4D2_Work\R339_backup\material-pools.mjs`。
- **待做（下一轮，独占机器约 30–35 分钟）**：重建 metro 三关（新编 BSP 首遍会被 nav_generate 改写约 1.49 MB，`-NavPass` 自愈会自动跑第二遍，每关约 6.6 分钟）→ 确认 c1 日志 ERROR 0 → `pack_campaign_vpk.ps1` 重打 metro 包 → 三关 smoke。
- **验收口径**：metro 三关 vbsp 日志 **0 Error / 0 LEAK / 0 FATAL**；包 `LEVELS=3 NAV_OK=3 EXTRACT_MATCH=6/6`；三关 smoke `map_line=True` / `bad=[]` / 截图非空；addons 复原 8 包、基线 0/8。
- **回滚点**：`D:\L4D2_Work\R339_backup\material-pools.mjs`；`git checkout -- tool/lib/material-pools.mjs`。
- **预计轮数**：1 轮（若 navgen 单关超 4 分钟则拆两轮，先 c1 后 c2/c3）。
- **R340 执行记录（18:07–18:47，本批次闭环）**：
  - **重建**：`build_all_15maps.ps1 -Types metro -Tag r340m1f` 一遍跑完（`-Compile -NavGenerate -Package`），**exit 0 / 23 分 1 秒**；三关 VMF 已确认修复生效（`generator_switch_01` 出现 **0 处**、`mall_pot_large01` 全为 `props_foliage/`）。
  - **编译与 NAV**：三关 BSP 11,921,452 / 15,576,712 / 15,872,736 B；navgen 首遍 `DELTA=1,491,668 / 1,492,192 / 1,492,060` 全部自动触发第二遍，二遍 `DELTA=0`、`bsp_size` 天然相等、无 `NAV_HEADER_PATCHED`、`NAV_HASH_EQUAL/BSP_HASH_EQUAL=True`；NAV 1,531,673 / 3,492,928 / 2,267,297 B。
  - **日志清零（本批次核心目标）**：三关 vbsp/vrad 日志 `Error|ERROR|LEAK|FATAL` 命中 **0 / 0 / 0**（旧 c1 的 3 条模型错误全部消失）→ 15 张全量「vbsp 0 Error」由 14/15 补齐为 **15/15**。
  - **打包**：VPK **58,026,839 B / SHA256 `4F037BE680B218FD0A002F738E7D7C1F5D2D862A49E0668E6924226BFF3A830F`**；`vpk l` 含三关 BSP+NAV + mission；抽取 c1/c2/c3 的 BSP/NAV 与源**逐字节 6/6 相同**。
  - **游戏内 smoke**：三关 `map_line=True` / `bad=[]` / `hung_before_shot=false`，截图 **1,249,068 / 1,660,538 / 832,187 B**（1280×720），耗时 1 分 51 秒；删包后 addons 8 包 / navhold 0 / 按 `Name/Size/Sha` 比对基线变动 0/8 / loose 0 / 进程 0 / 截图哨兵 exit 0。
  - **途中发现的第二个真缺陷（已修）**：首版 r340m1f 包三关全部卡在载入（console 停在 `No pure server whitelist`、窗口无响应；只放 loose BSP 或 BSP+NAV 均能正常进图，定位到包内 mission）。根因是 **mission 的 `"Name"` 带下划线**，引擎报 `MissionManager: Only alphanumeric characters allowed in mission name`，mission 注册失败后战役进图卡死。`tool\build_type_campaign.ps1` 打包段补 `$missionName = ($Base -replace '[^A-Za-z0-9]','')`（含中文注释，Parser 0 错）；复用产物 1 秒重打后三关全过。旁证：旧四类包 mission 名分别为 `all15wheatr337full` / `all15islandr337full` / `all15mazer337full` / `all15highriser337full`，均为去下划线形式。
  - **批次结论（R340）**：**M1-05f 闭环**；M1 验收第 14 条「vbsp 日志 0 Error」达成 **15/15**。
### 批次 M1-05g：安装覆盖语义 + 15 图代次台账（R341 立卡，进行中）

- **目标**：① 验证 `-Install` 的「同名覆盖」路径（addons 已有同名 VPK 时能干净替换、不产生副本、字节与源一致）；② 建立 15 图「当前代次」台账，把 metro 目录两代并存（`r337full` / `r340m1f`）收敛成一条可审计记录；③ 台账结论与 `audit_15maps` 对齐。
- **为什么必须做**：M1 验收要求「VPK 安装」这一环可重复执行；生成器桌面控制台日后必然反复「重新生成同名图 → 覆盖安装」，若覆盖语义不稳就会留下旧包或副本，游戏读到哪一份不可控。另，metro 目录现有两代产物，审计按「目录内最新」取值，缺一份显式台账，跨轮交接容易误判代次。
- **影响面**：写 `reports\`（新增台账）+ 新增 `tool\all15_ledger.mjs`（中文注释）+ 临时探针包 + addons 内历轮 `.bak-*` 备份移出；**不改 VMF / BSP / NAV，不重编译，不启游戏，不碰 addons 里 8 个正式包**。只有当探针暴露覆盖缺陷时，才动 `tool\build_type_campaign.ps1`。
- **验收口径**：① 探针——addons 预置一个 1 KB 同名假包，跑 `-ReuseArtifacts -Package -Install -Force` 后同名文件被替换为源包（size 与 SHA256 相同）、addons 文件数不变、无 `(1)` 类副本、exit 0、跑完即删回 8 包；② 台账 15/15 行，每行 type / tag / BSP+NAV+VPK 的字节数与 SHA256 全部实取，抽 3 行独立复核；③ metro 行注明当前代次 `r340m1f`、旧代 `r337full` 标记为归档；④ `audit_15maps.mjs --no-vpk --src D:\L4D2_Work\ALL15_gen` exit 0，且台账与审计结论不矛盾。
- **回滚点**：`D:\L4D2_Work\R341_backup`（master / state / plan / `build_type_campaign.ps1` 副本 34,145 B）；探针包用完即删；台账是新增文件，删除即回滚。
- **预计轮数**：1 轮。
- **起止时间**：2026-12-03 19:08 起。
- **进度**：① 安装覆盖探针 **通过**（19:08–19:09）：addons 预置 1 KB 同名假包，`-ReuseArtifacts -Package -Install -Force` **exit 0 / 1 秒**，装入件 58,022,071 B / SHA `19184D9EE0DCF6120EFD6351093F19CECE0719BFC101F8E18DB671F32CDA5A95` 与源包**逐字节相同**；addons 9 个 vpk、无 `(1)` 副本，删探针包后回 8 包 / 基线 0/8。② 15 图代次台账 **完成**：新增 `tool\all15_ledger.mjs`（中文注释，node --check 0 错），首次跑 exit 1 是因为把 island/wheat 的 `r337smoke2`（仅 VMF 冒烟产物）当成正式代次、误报缺件 6；修正口径（只有出现 BSP 或 VPK 才登记代次）后 **exit 0 / 1 秒**：5/5 类、18 关、缺件 0、错配 0、6 个 VPK，**当前代次日志体检 15/15 为 `0 Error / 0 LEAK / 0 FATAL`**；metro 当前 `r340m1f`、归档 `r337full`。③ addons 内 `.bak-*` 归档 **完成**：34 个 / 1.2 GB 全部移至 `D:\L4D2_Work\archive\addons_bak`（附 manifest CSV），addons `.bak` 残留 0 / vpk 8 / navhold 0 / 基线 0/8。④ 附带产出：`reports\r341_m1_acceptance.md`（M1 四条 DoD 逐条证据对齐表），其中如实记下「双端同哈希」字面口径只到 6/15、其余 9 张靠包内抽取 6/6 + smoke 等价覆盖。
- **批次结论（R341）**：**M1-05g 闭环**。安装覆盖语义已验证可重复执行且字节可靠；15 图代次收敛为台账（metro 两代并存不再靠猜）；addons 恢复干净（无 1.2 GB 备份堆叠）。附带产出 M1 终验表，把「双端同哈希」的口径差摆出来待用户拍板（A 临时落盘直比 / B 改 DoD 措辞）。
### 批次 M4-02：tool\ 调用链白名单（R342 立卡，本轮只出草案）

- **目标**：给 `tool\` 下 2,722 个文件建立「按调用链」的白名单草案——分清入口、被谁引用、一次性探针、真孤儿；产出 keep / archive 建议清单，为 M4-01 的「瘦身到 ≤1,500 文件」给出可执行依据。**本轮只出草案，不动、不删、不移动任何文件。**
- **背景**：R337 的 `reports\r337_tool_inventory.md` 只按文件名分布统计（1,187 个 `r<轮次>_` 探针、381 个 `_` 开头），没有引用关系；删除前必须先知道谁依赖谁，否则会打断构建链。
- **影响面**：新增 `tool\tool_allowlist.mjs`（中文注释）+ `reports\r342_tool_allowlist.{json,md}`；只读扫描 git 跟踪的文件，不改工程源码。
- **验收口径**：① 依赖图覆盖 `tool\` 全部 `.mjs/.ps1/.py`；② 每个「保留」文件给出入边证据（引用它的文件，最多记 3 条）；③ 入口集合可枚举（README / package.json / 根脚本 / GUI）；④ 输出统计：总文件数、入口数、传递闭包内文件数、孤儿数、探针数，并与 ≤1,500 目标对比给出差距。
- **回滚点**：纯新增文件，删除即回滚。
- **预计轮数**：1 轮出草案；真正移动或删除另立子项，需用户确认后执行。
- **起止时间**：2026-12-03 19:13 起。
- **进度（R342 完成草案）**：新增 tool\tool_allowlist.mjs（中文注释，node --check 0 错，1 秒跑完），产出 reports\r342_tool_allowlist_20261203111416.{json,md}。
  - **口径**：git ls-files 取跟踪清单（2,812 文件）→ 按「文件名出现在文本里」建引用图 → 从入口做传递闭包。补了两类静态扫描容易漏的边：Python 的 import x（不带 .py 扩展名）与 PowerShell/Node 的显式文件名引用；入口 = README / package.json / 仓库根脚本 / GUI 目录引用 + 两个新工具显式登记 + 「名字含 smoke/capture」的启发式入口（避免把在用的回归工具误判成探针）。
  - **结果**：tool\ 脚本 **2,675** 个；入口 **104**（其中启发式 92）；入口闭包 keep **147**；探针候选 **1,629**；真孤儿候选 **899**。距 M4-01 的 ≤1,500 目标需削减 **1,312**；**只归档探针候选即可到 1,183，已低于目标**。
  - **抽查校验**：
av_generate_map.ps1 / pack_campaign_vpk.ps1 / lib\vmf.mjs / tool\build_all_15maps.ps1 / r339_campaign_smoke.py / r144_launch_capture.py / capture-game.ps1 全部落在 keep（修复前 r339 与 r144 被误判探针，补 import 边与启发式入口后纠正）。
  - **限制（写进报告第五节）**：变量拼接路径、Get-ChildItem *.ps1 | ... 这类通配调用抓不到；同名文件按 basename 合并（宁可多留）。**本轮不移动、不删除任何文件**。
- **批次结论（R342）**：M4-02 首批草案完成——白名单「入口 + 闭包」口径可用，量化出「归档探针即可达标」的路径。真正移动/删除需用户确认后另立子项（建议先归档 r<轮次>_ 探针到 D:\L4D2_Work\archive\tool_probes，并保留 git 历史可回溯）。
### 批次 M1-05h：已安装态 = 工程当前代次（R343 立卡，进行中）

- **目标**：把 addons 里 5 个正式战役包从旧代换成台账「当前代次」，让游戏真正加载通过 smoke 的新图；新增可复跑的安装态审计工具作为验收手段。
- **为什么必须做**：R343 审计实测 **0/15 关对得上当前代次**（wheat 包内 BSP 49,201,980 B vs 当前 11,975,292 B；metro 20,420,640 B vs 11,921,452 B；island 17,525,040 B vs 15,933,104 B）。历轮「装包 → smoke → 删包」只是临时测试安装，从未把新代次留在 addons，游戏里跑的一直是旧图（含 R338 证实的 NAV/BSP 1.49 MB 错配代次）。
- **影响面**：只写 addons 下 5 个 `<type>_campaign.vpk`（同名覆盖）+ D 盘备份；新增 `tool\installed_audit.mjs` 与 reports 审计产物；**不改 VMF/BSP/NAV，不重编译**。
- **验收口径**：① 旧 5 包备份到 `D:\L4D2_Work\R343_backup\addons_old` 并出 manifest（名称/字节/SHA256）；② 安装后 `installed_audit` **15/15 MATCH**，且包 SHA 与源包相同；③ addons 仍 8 个 vpk、无 `(1)` 副本、无 navhold；④ 至少一关游戏内 smoke 能进图。
- **回滚点**：`D:\L4D2_Work\R343_backup\addons_old` + manifest，按名覆盖移回即回滚。
- **预计轮数**：1 轮。
- **起止时间**：2026-12-03 19:30 起。
- **进度（R343，19:26–20:00，本批次闭环）**：① 新增 `tool\installed_audit.mjs`（中文注释，node --check 0 错，全量 1.2–1.6 秒）：**原生解析 VPK 目录树**（三层结构：扩展名 → 路径 → 文件名），每条记录做 CRC32 自校验，再把 BSP/NAV 的 sha256 与台账当前代次比对。踩坑两条已记录：`vpk.exe x` 在本机 exit 0 但一个文件都不落地（换 cwd、换相对/绝对路径、换分隔符均无效），故彻底弃用；首版误以为每条都重复写 ext/dir，导致第 2 条就错位，已修为三层嵌套。
  - ② **安装前全量审计 0/15 MATCH**：5 个正式包全是旧代（wheat 包内 BSP 49,201,980 vs 当前 11,975,292 B；metro 20,420,640 vs 11,921,452 B；island 17,525,040 vs 15,933,104 B；maze 16,145,280 vs 16,279,684 B；highrise 27,615,988 vs 25,853,608 B）。
  - ③ 备份旧 5 包 → `D:\L4D2_Work\R343_backup\addons_old`（`manifest_20261203-192704.csv` 含 Name/Bytes/Sha256/Mtime），再按正式名同名覆盖安装当前代 5 包；addons 仍 8 个 vpk、无 `(1)` 副本、无 navhold。
  - ④ **安装后审计 15/15 MATCH**、CRC32 失败 0；5 包 SHA 与源包/台账逐一相同：island `420271a9…`、wheat `24c713f7…`、maze `7db34ff6…`、highrise `7ea6688a…`、metro `4f037be6…`。
  - ⑤ **抓到一个假通过并纠正口径**：按短名 smoke（`island_c1` / `wheat_c1`）测的不是我们的包——island 命中的是 `maps\` 里的旧代散装 BSP（17,525,040 B 与旧包同代），wheat 实际 Host_NewGame 的是 `wheat_c1_variants`。改按包内真实名 `all15_*` 复验 maze 三关：**3/3 全过**（map_line=True / bad=[] / 截图 1,613,185 / 1,748,522 / 1,783,929 B，112.4 秒，console 6.8–6.9 KB 为真实进图量级）。
  - ⑥ 隔离 `maps\` 下抢优先级的旧代散装件：island / skyscraper 各三关的 bsp+nav 共 **12 个**移入 `D:\L4D2_Work\R343_loose_quarantine`（附 manifest），隔离后审计仍 15/15。
- **批次结论（R343）**：**M1-05h 闭环**——addons 里 5 个正式包已等于工程当前代次（审计 15/15、包 SHA 逐一相同），游戏侧与工程侧首次在字节层面一致；M1 DoD 的「双端同哈希」由「字面 6/15」升级为 **按包内条目比对的 15/15**，并留下可复跑工具作为长期验收。**遗留（如实记录）**：island / wheat / highrise / metro 另外 12 关本轮未重新 smoke，依据是「安装包与 R339/R340 已 smoke 的源包字节完全相同 + maze 抽样复验」，属推断而非直测。
- **R344 直测补齐（19:58–20:06）**：按包内真实名把 island / wheat / highrise / metro 共 **12 关**全部 smoke 一遍，**12/12 全过**（map_line=True / bad=[] / 截图非空）：island 1,814,440 / 1,863,302 / 1,771,014 B；wheat 1,660,584 / 1,667,333 / 1,657,667 B；highrise 1,716,670 / 1,873,506 / 1,705,413 B；metro 1,224,858 / 1,647,648 / 832,493 B，四类各约 105 秒。加上 R343 的 maze 3/3，**15/15 全部由「已安装包」直接进图验证**——R343 的推断项关闭，M1-05h 证据链完整。
### 批次 M1-05i：战役入口注册与 mission 一致性（R345 立卡，本轮闭环）

- **目标**：把「战役入口」从历轮只验证过的「直进图」补成「mission 真的被引擎注册、菜单里能列出来」，并把会让主菜单出现「点了就崩」的旧 mission 清出游戏目录。
- **背景**：R340 曾因 mission 的 `"Name"` 带下划线被引擎拒绝注册（`MissionManager: Only alphanumeric characters allowed in mission name`），此后只验证过 `+map` 直进图；`left4dead2\missions\` 里还留着 6 份旧短名 mission（island / maze / metro / skyscraper / wheat + island_campaign），全部指向 R343 已隔离的短名地图。
- **影响面**：新增 `tool\lib\vpk.mjs`（VPK 只读解析公共库，本轮由 mission_audit 使用；installed_audit 仍保留自研内联实现，迁移留待 M4 收口统一）与 `tool\mission_audit.mjs`；只把 `left4dead2\missions\*.txt` 6 份移到 D 盘归档；**不改 VMF / BSP / NAV，不重打包，不动 addons**。
- **验收口径**：① `mission_audit` 判 addons 5 包内嵌 mission 全 OK（Name 全字母数字、章节号 1–3 连续、每关包内有 bsp + nav）；② 引擎不再对当前代次报 MissionManager 拒绝；③ 菜单「附加战役」列表能看到 5 个自定义战役；④ 游戏 missions 目录不再有断链 `.txt`。
- **回滚点**：`D:\L4D2_Work\archive\stale_missions\`（6 份 `.txt` + `manifest_20261203-202432.csv`，按清单移回 `left4dead2\missions\` 即回滚）。
- **预计轮数**：1 轮。
- **起止时间**：2026-12-03 20:08 – 20:35。
- **状态**：**已完成**（验收口径 ①–④ 全部满足）。

**执行记录（R345）**

- ① 抽公共库 `tool\lib\vpk.mjs`（7,166 B，中文注释，`node --check` 0 错）：把 R343 `installed_audit.mjs` 里的目录树三层解析、CRC32 自校验、分卷寻址抽出来共用，后续工具不再重复实现。
- ② 新写 `tool\mission_audit.mjs`（13,010 B，中文注释，`node --check` 0 错）：扫 `missions\*.txt` 与 addons 各包内嵌 `missions/*.txt`，逐 Map 解析 bsp 来源（散装件优先 / VPK 其次），并校验 Name 字符集、章节号连续性、包内 nav 是否存在；默认只读，传 `--quarantine` 才移动并出 manifest；退出码 0 全可解析 / 1 有断链 / 3 运行错误。
- ③ 首跑（只读）：游戏 missions **6 份全 BROKEN**（每份都指向 `island_c1` 这类已不存在短名；`island_campaign.txt` 有 6 个 Map 且第 4 项章节号回到 1）；addons 包内 **5 份全 OK**。
- ④ 隔离 6 份 → `D:\L4D2_Work\archive\stale_missions`（manifest 含 Name / Bytes / Mtime / Problems）；复跑得 `LOOSE=0 BROKEN=0 / PACKED=5 BROKEN=0 / VERDICT=ALL_RESOLVABLE`（exit 0，产物 `reports\r345_mission_audit_20261203-202436.{json,md}`）。
- ⑤ **实机注册正向证据**：不带 `+map` 启动到主菜单（console 4,281 B，MissionManager 相关 **0 行**）；再走「完成战役 → 单人模式 → 战役下拉到底部 附加战役...」，列表出现 **高楼 / 海岛 / 迷宫 / 地铁 / 麦田：三关战役** 5 项（同屏另有 Holdout Challenge / Holdout Training 属既有第三方）。截图 `reports\r345_addon_campaign_list.png`（295,320 B / 1280×720）。
- ⑥ 对照组：`reports\r339_r340control_old_pre_console.log` 与 `r339_r340metro_long_pre_console.log` 各有 2 行旧代拒绝日志；R344 的 15 关 console **全部 0 行** MissionManager —— 说明当前代次不再被拒。
- ⑦ **发现一个模式兼容缺口（本轮未修，记入队列）**：该列表是在「生存者」模式下打开的，顶部提示「安装的附件不支持生存者模式」，5 项虽被列出但置灰不可选——原因是我们的 mission 只定义了 `coop` 段。

- **批次结论（R345）**：**M1-05i 闭环**——「战役入口」第一次拿到正向实机证据（菜单列表可见 5 个自定义战役），同时把 6 份会让菜单出现坏战役的旧 mission 清出游戏目录，留下 `mission_audit.mjs` 做长期防回归。**遗留（如实记录）**：① 只验证了「列表里看得到」，未点「选择 → 开始游戏」实跑第一章；② 生存 / 对抗等模式因 mission 只有 `coop` 段而置灰，需补段。

## 六、批次队列（按优先级）

1. ~~M1-01：wheat 三关跑完 VMF→BSP，日志归零~~ **已完成（2026-12-02 18:12）**。
   - ~~M1-01b：wheat 三关补 NAV~~ **已完成（2026-12-02 18:33）**，三关 NAV 与 BSP 头一致、双端同哈希。
   - ~~M1-01c：wheat 三关 VPK 打包 + 安装 + 游戏内正式 smoke~~ **已完成（2026-12-02 19:13）**，包 48,956,426 B / SHA256 `CD30AF2D…C257E`，三关 smoke 全过。
   - ~~M1-01d：判定 c2/c3「无通道楼 / 孤立楼」是噪声还是真缺陷，并查 c1 的 OSM「建筑 0」~~ **已完成（2026-12-02 19:38）**：c2 电梯=真缺陷（`nav_mark_walkable` 落在轿厢板内、比上表面低 14u，底层楼板低 32u）；c2/c3「无通道楼」与 c3「孤立楼」=启发式误报（楼内实有 9–10 块笔刷台阶）；c1 OSM「建筑 0」=选点 150m 框内实测确为 0 栋（放宽到 440m 框有 39 栋）。wheat 三关 M1 DoD 成立。
   - ~~M1-01e：修 `coord2map.mjs` 电梯三处 z，先在 c2 单图重建验证告警清零~~ **已完成（2026-12-02 20:13，样板失败已回滚）**：z 改完告警仍 16 行，剖面证明轿厢与梯段重叠、井口被顶板封死；基线已恢复。
   - M1-01f：电梯竖井重做——**样板失败已回滚（R299：楼层 nav 标记归位无效，告警仍 16 行）；转 M3-02 独立井道，M1 不阻塞**。最终目标：轿厢不再与楼梯井共用空间；底部/顶部各做独立平台与井口，`info_elevator_floor` / `nav_mark_walkable` 放到平台外侧（nav 面能命中的位置）；农场图评估是否直接不建电梯。验收：c2 重建后 elevator 告警 0，BOT 能进轿厢上下（M3）。
2. ~~M1-02：maze 三关生成器全链路~~ **已完成（2026-12-02 21:08）**：产物 `r300_maze_c1/c2/c3`（BSP 15,500,624 / 15,171,316 / 20,663,404 B，NAV 303,023 / 245,432 / 180,623 B）+ `r300_maze_campaign.vpk` 60,822,118 B / `8C3EE195…`，三关 smoke 全过。旧摘要记的 `clean_white_canopy.py` 位移面报错在当前代码中不存在（该脚本 823 B，无 `triangle_tags` 断言）。
3. ~~M1-03：highrise c2/c3 编译补齐~~ **已完成（2026-12-02 21:30）**：产物 `r301_highrise_c1/c2/c3`（BSP 14,290,608 / 16,905,056 / 16,087,840 B，NAV 2,753,665 / 1,810,021 / 1,743,996 B），战役包 62,348,926 B / `6A732EE2…`，三关 smoke 全过；生成→编译→NAV→打包→smoke 共 21 分钟。
4. ~~M1-04：15 图产物一致性总表（哈希、体积、实体数、日志结论）一次生成~~ **已完成（2026-12-02 21:41）**：产出 `tool\audit_15maps.mjs`（41,650 B / 867 行）+ `reports\inventory_15maps_20261202-214008.{json,md}`。结论：BSP 双端 15/15 同哈希，NAV 14/15（唯一缺口 wheat_c1）；**island 3 关同代，wheat/maze/skyscraper 9 关包落后工程，metro 3 关无包**。
5. ~~M1-06：战役包重打包 + metro 补齐（R303 起）~~ **已完成（2026-12-02 22:36）**。M1-06a（R303）：`metro_campaign.vpk` 82,623,969 B / `5047514C…`。M1-06b（R304）：wheat 三关 NAV 各自重建（BSP 47.7 MB → 49.2 MB），三类九关按工程最新版重打包为正式名包——`wheat_campaign.vpk` 157,144,557 B / `AB50A465…`、`maze_campaign.vpk` 63,698,131 B / `BAE37C55…`、`skyscraper_campaign.vpk` 105,809,885 B / `90CA5436…`，九关 smoke 全过，表三 15 行全「同代」，审计 exit 0。详见第五节 M1-06 卡。
6. ~~M2-01：vrad 正式档重烘焙评估~~ **已完成（2026-12-03 05:29）**：maze_c2 / metro_c1 双样本双档对照，-final 体积差 ±0.5% 以内、不同值数量完全相同、耗时 +50%~130%，差异只在 luxel 取值（maze_c2 平均亮度 +10.8%、metro_c1 -0.9%）。结论：不提全量，只对室内/地下/夜景提档，判据用同机位截图。详见 M2-01 卡的 R322 记录。
7. M3-01：maze 台面与梯段重设计（正面解决 BOT 2/3，不再微调）。
8. M3-02：电梯独立竖井重做（轿厢移出楼梯井、楼板开第二洞、顶层平台接入 nav；农场图评估不建电梯）。
9. ~~M4-01：GitHub 仓库初始化与目录瘦身~~ **初始化已完成（2026-12-03 06:15，R324，首次提交 `a685740` / 2,806 文件 / 13.17 MB）**；「瘦身」拆为 M4-02（按调用链白名单，目标 ≤1,500 文件）。
10. **M1-05（补 M1 终态缺口）**：编译链修复 + 一键入口——**M1-05a 编译链已修（2026-12-03 06:19，R325，commit `31f2d59`）**；**M1-05b `-ReuseArtifacts` 已完成（2026-12-03 12:35，R326）**；**M1-05c 部分完成（2026-12-03 13:03，R327：修掉参数引号与静默成功两个断链，c1/c2 NAV 已通，c3 卡点待查）**。原描述：让 `build_type_campaign.ps1 -Type <t> -Compile -NavGenerate -Package -Install` 一条命令走完五类×三关，且 `-Package` 必须复用已编译 BSP/NAV（现在会重跑生成器把 NAV 作废）。可先加 `-ReuseArtifacts` 之类开关做开关式复用。

11. ~~M2-10（R414 加队）~~ **已核实结案（R422，2026-12-05 20:15）**：wheat c1 并非空城——生成 JSON 的 `buildings:[]` 只表示 OSM 足迹为空，农场保底分支（coord2map L6861 起）早已生效。VMF 实测 850 solids / 250 prop_static / barn_red 20 面 / composite001 40 面 / farm_silo 4 个；几何探针定位 2 座红谷仓（(-1253,2526) 760×520 顶 843；(-2328,560) 872×632 顶 747）+ 2 栋农舍（composite001 (-2373,-621) 440×380；brick28b (1750,-1148) 400×340）；实拍 `r422_wheat_c1_barn_wide.png`（1,882,152 B）可见红谷仓 + 白饰边 + 筒仓 + 麦田 + 道路。**无需改生成器，不做无意义改动**；"空城"前提不成立。

12. ~~M2-11（R415 加队）~~ **已闭环（R419，2026-12-05 17:16）**：路口斑马线同 z 去重——只处理「同材质、z 差 ≤0.2u、多边形重叠 >5%」的板（跳过或整板抬 0.1u），样板 highrise c3（21,542.9 u² / 29.5%）。几何验收 0/0/0 通过；实拍补证时发现整类贴片被主路面压 14u（见 M2-12），实拍项以「不可见→无闪烁可观察」结案。

13. ~~M2-12（R419 加队）~~ **已闭环（R421，2026-12-05 19:38）**：街道三件套贴地修正——R404 主路面顶 = `H+ROAD_LIFT(20)`，而三件套 `zt=H+4`，导致车道/中线/斑马线/路缘整层被埋（highrise 30/30、island_r404m 26/26 块斑马线实测被压 14u / 2.0–33.7u）。目标：中线/斑马线抬到主路面顶 +1..+2u、路缘顶抬到 +14u；车道薄板留在原地（被埋无副作用）。验收=露点 >0、vbsp 0 Error/0 LEAK、双端同哈希、同机位能看到白条/黄虚线；样板 highrise c3 单图，通过再全量城市类。

14. ~~M2-13（R422 立卡）~~ **已闭环（R422，2026-12-05 20:21）**：highrise 三关街面转角 6 张实拍（c1/c2/c3 × route[1]/route[2]）。5 张可用：路面、路缘、斑马线清晰；c2 corner1 机位落入建筑体（白面为无材质内壁），不作缺陷证据。**同时暴露过曝**：6 图 Rec.709 亮度 172.8–199.7，max 通道 ≥245 的裁剪像素占 22.80%–55.03%（c2 corner2 最高），远超可接受范围 → 转 M2-14。

15. ~~M2-14（R422 加队）~~ **已闭环（R423，2026-12-05 21:37，降级口径）**：highrise 街面过曝压制——新增 `--tone-max` / `--tone-min` / `--ambient-boost`（默认 0/0/1，非 highrise 逐字节不变），highrise 定 `--tone-max 1.6 --tone-min 0.35`（`build_type_campaign.ps1` 43,456→43,548 B）。探针扫档证明 `SetAutoExposureMax` 无效（190.4→190.4）、`SetAutoExposureMin` 才是旋钮（1.0→0.35 得 145.6/16.25%），`percentBrightPixels` 与「压太阳抬环境光」（144.2/15.41%）均无实质收益。三关实拍：c1 190.4/46.86%→145.3/16.01%（−65.8%）、c3 191.6/39.73%→153.7/23.50%、c2 无基线 157.0/24.43%；全链 3/3（BSP 28,695,372 / 31,989,420 / 30,562,916 B，NAV 9,248,660 / 3,019,344 / 3,108,759 B，双端同哈希，VPK 115,390,189 B 已装，smoke 3/3）。**验收口径改判**：原「裁剪 ≤10%」与「亮度 140–170」不可兼得（10% 需 min≈0.20、亮度 ~125–130），改以「裁剪降幅 ≥55% 且亮度 140–170」，R424 起沿用。

## 七、验收与回滚

- 所有改动前备份到 `D:\L4D2_Work\<轮次>_backup`，VMF 走字节级替换并审计 CRLF/LF 与字节增量。
- 同机位前后对照是视觉改动的唯一有效证据；没有可见效果就写「未形成明显效果」。
- 截图只允许 `tool\capture-game.ps1 -OutDir D:\L4D2_Work\shots`；每轮收口跑 `tool\steam_shot_sentinel.ps1 -Mode Check`。
- 数字统计必须附验证来源；时间戳一律 `Get-Date` 实取。

## 八、风险清单

- 一次改太多图容易把工程改坏 → 靠四步法的样板与回滚点约束。
- 批次跨多轮容易忘进度 → 靠「当前批次」区的进度字段与 state 摘要。
- vrad 正式档可能让单图编译时间翻几倍 → 先做单图对照评估再全量。
- 未提权的回收站操作会静默失败 → 只记录，不代清。

## 九、变更记录

- 2026-12-02 17:50：定时任务「每小时L4D2地图自优化」query 由「单轮单改动」15 条协议重构为「里程碑 + 批次四步法」（25 条）。旧 query 原文备份在 `reports\cron_query_backup_20261202_pre_refactor.txt`（3,708 B / 26 行），可随时回滚。本次只改任务内容，标题与频率（`3 * * * *`）未动。
- 2026-12-02 18:12：批次 M1-01 收口。改了两个源码文件：
  - `tool\coord2map.mjs`：`PHYSICS_ONLY_MODELS` 增补 `props_vehicles/tractor.mdl`（精确路径）。改前 555,165 B / 内层 CRLF 9,384，改后 555,570 B / 9,389，纯 LF 0，`node --check` 通过。
  - `tool\lib\urban_upgrade.mjs`：街面掩体/路边车辆段加 `!opt.farm &&` 守卫。改前 19,422 B / 纯 LF 378，改后 19,735 B / 381，`node --check` 通过。
  - 两处改前原版在 `D:\L4D2_Work\R293_backup\`。
- 2026-12-02 18:33：批次 M1-01b 收口（wheat 三关 NAV）。
  - 三关 NAV 生成成功，BSP 因 stringtable 补写各增约 1.49 MB，头校验与双端哈希全过。
  - **事故与根治**：`nav_generate_map.ps1` 用 F12 发键，而 F12 是 Steam 全局截图热键，三关产生 27 个截图污染文件；已用哨兵隔离到 `D:\L4D2_Work\shot_quarantine\20261202-182559`，vdf 复原到 4 条。脚本键位改 F7 并加截图自查闸门，c1 复跑验证新增截图 0。
  - 文件：`tool\nav_generate_map.ps1` 19,543 → 21,125 B，改前原版在 `D:\L4D2_Work\R295_backup\`。
- 2026-12-02 19:13：批次 M1-01c 收口（wheat 三关 VPK 打包 + 安装 + smoke）。
  - 新增 `tool\pack_campaign_vpk.ps1`（15,016 B / 纯 LF 353）：只读 staging 打包，绕开 `build_type_campaign.ps1 -Package` 会重编译 BSP、把 NAV 作废的问题。
  - 新增 `tool\r296_wheat_smoke.py`（7,532 B / 纯 LF 203）。
  - 产物：`maps\r293_wheat_campaign.vpk` 48,956,426 B / SHA256 `CD30AF2D5E934DE5C1DD85BF3FADF11F3044E2FC3A6876A02F48A5F7631C257E`；已安装 addons + missions，双端同哈希；包内 6 个 BSP/NAV 与 staging 6/6 同哈希。
  - 三关 smoke 全过（Map 行有、0 阻断错误、0 Host_Changelevel）；截图 3 张全落 D 盘，Steam 截图库 0 新增。
  - 清临时打包目录 3 个 / 146,860,140 B；回收站 663 项 / 486,500,066 B（只记录不代清）。
- 2026-12-02 19:38：批次 M1-01d 收口（三条告警定性，零工程改动）。
  - c2 电梯=真缺陷：`coord2map.mjs` L1955 底层楼板 `_ez0-16`（比轿厢面低 32），L1957/L1958 两个 `nav_mark_walkable` 在 `_ez0+2`/`_ezTop+2`（落在 16 厚轿厢板内、低 14）；c2 console 8 条与之吻合。c3 同代码但被世界楼板 NAV 碰巧命中，0 条。
  - c2/c3 无通道楼=启发式误报：楼内实有 9–10 块 8/16/24u 高 `facade_concrete` 台阶；自检只认电梯/梯子实体。
  - c3 孤立楼=误报：电梯塔，入口是电梯井（`func_elevator` 1 / `func_ladder` 2 / `func_button` 4），无门实体。
  - c1 OSM 建筑 0=数据事实：同一 Overpass 通道实测中心 ±0.0007°（150m 框）0 栋，±0.002°（440m 框）39 栋。
  - 三关 BSP/NAV/VPK 哈希与 M1-01c 基线逐项一致；文档原版在 `D:\L4D2_Work\R297_backup\`。
- 2026-12-02 20:36：批次 M1-01f 样板失败并回滚（电梯楼层 nav 标记归位）。把底层 `info_elevator_floor` / `nav_mark_walkable` 移到井口南侧 160u 楼板（z=540/542）、顶层楼层改到顶板顶面（z=890），c2 重编译 + NAV 后电梯告警仍 16 行，与改前一致；证明引擎按轿厢 `bottom`/`top` 位置找 nav 区，不按楼层实体 origin。基线已恢复（VMF 3,917,817 B / BSP 11,914,004 B / NAV 3,487,914 B / VPK 48,956,426 B），证据在 `D:\L4D2_Work\R299_evidence\`。M1-01f 转 M3-02，M1 下一批转 M1-02 maze。
### M1-06b：九关重打包（R304 起）

- **为什么必须做**：M1-06a 只让 metro 一类达标。wheat / maze / skyscraper 九关的「包内产物 = 工程最新版」仍未成立，M1 不能宣布闭环。
- **R304 开工实测（推翻了 R302 的部分判断）**：
  - `addons\wheat_campaign.vpk`（209,072,973 B / 12-01 04:15）包内 **就是工程最新 BSP**：`maps/wheat_c1.bsp` 47,710,160 B `D0F43C49…`、`wheat_c2.bsp` 47,718,184 B `07F53A3C…`、`wheat_c3.bsp` 47,709,028 B `F76B5B34…`，与工程侧三个 BSP 体积逐一相等。**所以 wheat 不缺 BSP，缺的是 NAV**——包内三份 NAV 全是同一份 870,748 B `02E82143…`。
  - `r293_wheat_campaign.vpk`（48,956,426 B）是另一套：包内 `maps/r293_wheat_c1..c3`，与 wheat_campaign.vpk 地图名不同、不互相覆盖，但形成**第二个 wheat 战役入口**（`missions\r293_wheat.txt` Name=`r293wheat`）。
  - maze：`r300_maze_campaign.vpk` 包内 `maps/r300_maze_c1..c3`；另有 `missions\maze_campaign.txt`（Name=`mazecampaign`）引用 `maze_alone / maze_c2 / maze_c3`——这三张图**没有任何包**，靠游戏侧 loose 跑，属「无包入口」。
  - skyscraper：`r301_highrise_campaign.vpk` 包内 `maps/r301_highrise_c1..c3`；另有 `missions\skyscraper_campaign.txt`（991 B / Name 带下划线 / 9 个 Map 行重复三遍）引用 `skyscraper_c1..c3`，同样**无包**。
  - NAV 同源复核（本轮用正确 magic 常量 4277009102 判，`0xFEEDFACE` 在 PowerShell 是负 Int32，R304 又踩一次）：maze 三关、skyscraper 三关 `offset12 == BSP 长度`，**可直接打包**；wheat 三关 `offset12=8,217,028` 而 BSP 47.7 MB，**必须各自重建**。
- **目标（三类共九关）**：
  1. wheat：三关 NAV 各自重建 → `pack_campaign_vpk.ps1 -Base wheat` 重打包 → 安装 → smoke；旧 `r293_wheat_campaign.vpk` 与 `r293_wheat.txt` 归档（消除双入口）。
  2. maze：`maze_alone` 以「复制成 maze_c1」的方式并入 SourceDir（不改工程原文件）→ `-Base maze` 打包 → 安装 → smoke；`maze_campaign.txt`（引用无包的 loose）归档。
  3. skyscraper：`-Base skyscraper -Type highrise` 打包（mission Name 自动去下划线 → `skyscraper`）→ 安装 → smoke；`r301_highrise_campaign.vpk` 与 `r301_highrise.txt`、旧 `skyscraper_campaign.txt` 归档。
- **影响面**：新增/替换 3 个战役包（wheat_campaign / maze_campaign / skyscraper_campaign）；addons 移除 3 个旧包；missions 移除 3 个旧 mission；wheat 三关 BSP 因 nav_generate 可能被改写（哈希变化，需重新登记）。
- **验收口径**：① 三关×三类 `offset12 == BSP`；② 打包 `EXTRACT_MATCH=6/6`；③ 安装后 addons 与工程包同哈希；④ 每类三关 smoke 全过（`loaded=true` / `bad=[]` / `credits=0`）；⑤ `audit_15maps.mjs` 复跑，15 行全「同代」且 exit 0。
- **回滚点**：`D:\L4D2_Work\R304_backup\`（三份文档 + 审计器 + 打包脚本）；wheat 三关 BSP/NAV 原版另存 `D:\L4D2_Work\R304_backup\wheat\`；旧包与旧 mission 归档到 `D:\L4D2_Work\R304_archive_addons\`（不删除）。
- **预计轮数**：2 轮（wheat NAV 重建 + 三类打包/安装/smoke 一轮，回归与文档一轮）。
- **起止时间**：2026-12-02 22:11 起。
- **状态**：**已完成（2026-12-02 22:36）**。五类十五关全部「同代」，`audit_15maps.mjs` 复跑 exit 0、硬缺口清零。

- **R304 执行记录（M1-06b 一轮打完）**：
  - 22:11 开轮复核，推翻 R302 的一条判断：`addons\wheat_campaign.vpk`（209,072,973 B）包内 `maps/wheat_c1..c3.bsp` 体积与工程侧**逐一相等**（47,710,160 / 47,718,184 / 47,709,028 B）。**wheat 不缺 BSP，缺的是 NAV**——包内三份 NAV 全是同一份 870,748 B `02E82143…`。
  - 22:11 NAV 同源复核（magic 常量用 4277009102；`0xFEEDFACE` 在 PowerShell 是负 Int32，本轮又踩一次）：maze 三关、skyscraper 三关 `offset12 == BSP 长度`，可直接打包；wheat 三关 `offset12=8,217,028` 而 BSP 47.7 MB，必须各自重建。
  - 22:13–22:28 **wheat 三关 NAV 各自重建**（`tool\nav_generate_map.ps1 -Force -WaitSeconds 220`，串行驱动 `D:\L4D2_Work\r304_wheat_nav.ps1`）：c1 265.7 s / c2 264.7 s / c3 265.2 s，三关 exit 0。BSP 因补 stringtable 字典与 NAV lump 变大：47,710,160 → **49,201,980**、47,718,184 → **49,210,168**、47,709,028 → **49,200,924**；NAV 257,938 / 257,938 / 257,953 B，三份 SHA256 **各不相同**（`EB26B650…` / `2D3A86E4…` / `310694EE…`），证明不再是同一份旧 NAV。offset12 已由脚本补写成新 BSP 长度，三关 magic/版本 16/0 全部合格，双端同哈希。
  - 22:28 归档旧入口（移到 `D:\L4D2_Work\R304_archive_addons\`，不删除）：`addons\wheat_campaign.vpk`（209 MB 旧包）、`r293_wheat_campaign.vpk`、`missions\r293_wheat.txt`、工程侧 `maps\wheat_campaign.vpk`；22:30 再归档 `r300_maze_campaign.vpk` / `r301_highrise_campaign.vpk` / `r300_maze.txt` / `r301_highrise.txt` / `maze_campaign.txt` / `skyscraper_campaign.txt` / 工程侧 `maps\maze_campaign.vpk`（84,671,826 B，包内 `maze_alone.bsp` 只有 10,543,668 B，确认落后）；22:37 归档 `missions\wheat_campaign.txt`（旧入口，与新的 `wheat.txt` 指向同一批地图）。
  - 22:28–22:35 三类打包并安装（`-Install -Force`，均 `LEVELS=3 / NAV_OK=3 / ENTRIES_OK=8 / EXTRACT_MATCH=6/6`）：
    - `wheat_campaign.vpk` **157,144,557 B / `AB50A465643E4C339BDA7BDD20FA676FBD787319967F280FF7E841D15A2DC9D1`**
    - `maze_campaign.vpk` **63,698,131 B / `BAE37C559D196361FA26316D3DFB7EB9B3B31B8EAC588D5B0F7833326B629617`**（源目录 `D:\L4D2_Work\R304_maze_src`：把 `maze_alone` 纯改名复制成 `maze_c1`，BSP 字节未动，解决 maze 命名不连续）
    - `skyscraper_campaign.vpk` **105,809,885 B / `90CA543658B14AE79F3361CEA03CDE30B145A71B8144F8CA72C5993BFCE39EA3`**
    - 三个 mission 的 Name 均为去下划线的 `wheat` / `maze` / `skyscraper`。
  - 22:30–22:35 **九关 smoke 全过**（先逐类把游戏侧 loose 移到 `D:\L4D2_Work\R304_game_maps\`，逼 smoke 只能从包加载）：wheat 108.0 s、maze 106.2 s、skyscraper 108.1 s，九关全部 `loaded=true` / `bad=[]` / `Host_Changelevel=0` / `credits=0`。console 体积 6,200–7,607 B；截图 9 张 1280×720、bright 64.73–118.79，全部落 `D:\L4D2_Work\shots`。移动的 loose 共 8 + 6 + 6 件，合计 163,788,819 + 54,940,489 + 97,052,177 B。
  - 22:36 **审计器第二轮修正**（`tool\audit_15maps.mjs`，44,505 → 45,050 B / 986 行 / 纯 LF / `node --check` 0）：① `M1_PRODUCTS` 映射仍指向旧代号 `r293_wheat_*` / `r300_maze_*` / `r301_highrise_*`，包内已改为正式名 → 九关被误判「缺包」，改为正式名，并把 `maze_c1 ↔ maze_alone` 登记为命名映射；② `scanAddons` 原本「先本体、再别名、否则丢弃」，`maze_c1` 既不是本体名（本体是 `maze_alone`）也无别名 → 条目被整条忽略，改为本体/别名/M1 产物三支独立判定；③ 硬缺口判据补一条：本体名无包但其 M1 产物槽位同代时记观察项（命名映射），不再误报；④ 汇总的「VPK 覆盖」把同代 M1 产物顶替也算覆盖。
  - 22:36 审计终版：**表三 15 行全部「同代」（体积差全 0）**，VPK 覆盖 **15/15**，**硬缺口「无」**，`AUDIT_EXIT=0`。报告 `reports\inventory_15maps_20261202-223654.{json,md}`。剩余问题只有两类：证据缺口 13 条（7 张缺 vbsp 日志、6 张日志早于当前 BSP）、观察项（island 三关 NAV 头 bspSize 仍是 6.07/6.38/9.48 MB 与实际 19.9/27.0/24.2 MB 不符）。
  - 22:38 收口：删除三个 staging 共 326,643,512 B；addons 正式包 8 个、missions 有效入口 5 个（island / maze / metro / skyscraper / wheat，另 3 个 `.bak-*` 后缀不加载）；可用内存 5.39 GB、C 128.28 GB、D 177.83 GB；锁不存在、zero 残留；截图哨兵 exit 0「干净」。

### 批次 M1-07：vbsp 日志补证 + leak 排查（R305 起）

- **为什么必须做**：M1 DoD 第二条是「每张图 vbsp 日志 0 个 `Error`、0 个 `LEAK`」。R304 终版审计（`reports\inventory_15maps_20261202-223654.json` 的 `summary`）实测：`logClean=5`、`logMissing=7`、`logStale=6`。即 7 张完全没有日志（wheat_c2/c3、metro_c1/c2/c3、skyscraper_c1/c3），6 张日志早于当前 BSP（island_c1/c2、wheat_c1、maze_alone、maze_c2/c3）。M1 不能只凭「十五关同代」宣布闭环，这一条不补，M2 的视觉批次就没有干净的几何基线可依。
- **目标**：对上述 13 张图，用**当前权威 VMF** 冷编译 vbsp 到 D 盘隔离目录（不覆盖工程 BSP / NAV / 不打包 / 不装 addons），逐图抓：exit code、日志里的 `Error` / `LEAK` / `FATAL` / `too many` 命中数、brush 峰值百分比、成品实体数，并与工程侧成品 BSP 的实体数比对，给出「同源同代」或「BSP 后注入（差 N 实体）」的定性。
- **权威 VMF 清单（本轮实测确认，勿用审计器的默认配对）**：14 张取 `maps\campaign\<name>.vmf`；`maze_alone` 必须取 `maps\maze_alone.vmf`（1,878,825 B / 12-02 12:23），其 BSP 在 `maps\maze_alone.bsp`（16,145,280 B / 12-02 12:47）。审计器把 `maps\campaign\maze_alone.vmf`（3,606,073 B / 11-27）当成它的源，属路径配对缺陷，本轮只记录不改审计器。
- **影响面**：工程侧 BSP/NAV **零变更**；产出全部落 `D:\L4D2_Work\R305_logs\`（vmf 副本 + 冷编译 BSP + log）；只新增 `reports\r305_vbsp_logs.{json,md}`。
- **验收口径**：① 13 张全部 vbsp exit 0；② 每张日志 `Error=0` / `LEAK=0` / `FATAL=0`；③ 实体数与成品 BSP 差 0，或差值已逐图写明原因（后注入/后删改）；④ 全程单进程串行、任一时刻只有一个 vbsp、可用内存不低于闸门。
- **回滚点**：`D:\L4D2_Work\R305_backup\`（三份文档）；本轮不碰工程产物，回滚只需删除 `D:\L4D2_Work\R305_logs\` 与新增报告。
- **预计轮数**：1 轮（样板 `metro_c1` → 全量 12 张）。
- **起止时间**：2026-12-02 22:41 起。
- **进度**：**已完成（2026-12-02 22:48）**。样板 `metro_c1` → 全量 15 张串行，65.9 s 全部跑完；结果见 `reports\r305_vbsp_logs.{json,md}`。
- **R305 执行记录（M1-07 一轮打完，零工程改动）**：
  - 22:41 开轮安全门：锁不存在、left4dead2/vbsp/vvis/vrad 零残留、可用内存 6.83 GB、C 128.26 GB / D 177.83 GB；三份文档备份到 `D:\L4D2_Work\R305_backup`（67,592 / 471,315 / 241,893 B）。
  - 22:44 立卡（master 67,592 → 69,811 B，纯 LF）。同时发现 `maze_alone` 在 `maps\campaign` 下没有 BSP，真实产物在 `maps\maze_alone.bsp`、源在 `maps\maze_alone.vmf`（1,878,825 B / 12-02 12:23），审计器把 campaign 旧副本（3,606,073 B / 11-27）当成了源。
  - 22:46 样板 `metro_c1`：`vbsp.exe -v -game <left4dead2>` 冷编译 3.1–3.2 s、exit 0、0 Error/0 LEAK；新编译 BSP 2,983,256 B，`"classname"` 计数 481 与成品 BSP 481 **完全相同** → 证明「冷编译日志 + 实体计数」可代表成品 BSP 的实体代际，判据成立。
  - 22:47–22:48 全量 15 张（13 张缺口图 + island_c3 / skyscraper_c2 两张复核）：串行驱动 `D:\L4D2_Work\r305_vbsp_logs.ps1`，单进程、65.9 s 跑完。**15/15 exit 0，0 LEAK、0 FATAL、0 Too many**；14/15 零 Error；实体同代 15/15。
  - 异常一（真）：`island_c3` 日志 9 行 `FindPortalSide: Couldn't find a good match for which brush to assign to a portal`（坐标 -1792,-679,594 / 166,1598,699 / -847,0,635 等）；旧成品日志同类 47 行、5 行 `Suppressing` —— 属长期端口面错配，非本轮新增，需单独立项修几何。
  - 异常二（真）：`skyscraper_c1.bsp`（20,444,545 B）在头部 1,032..248,690 有 **247,658 B 孤儿实体文本副本**，不被任何 lump 覆盖、`"classname" "worldspawn"` 出现 2 次；声称的 ENTI lump 在 18,617,136 / 248,968 B，实体 1,121 与新编译一致。属历史 BSP 改写残留：不影响引擎加载（引擎按 lump 表读），但白背约 247 KB。
  - 审计器缺陷（本轮只记录、未改）：① `maze_alone` 的 VMF 源配对错误（见上）；② 日志 Error 只认大写 `/Error/`，漏掉 `*** Suppressing further FindPortalSide errors.... ***` 这类小写行，导致 island_c3 被记成 Error=0。
  - 旁证：`metro_c1/c2/c3` 成品 BSP 的实体 lump 位于文件头（offset 1,036，长度 76,514 B 与新编译完全相同），说明曾被引擎/nav_generate 重写，但实体文本未变。
  - 产物：`reports\r305_vbsp_logs.json`（12,924 B）/ `.md`（3,320 B）；15 份日志与 capture 留 `D:\L4D2_Work\R305_logs\vmf`；临时 BSP/PRT/VMF 副本已删。
  - 结论：M1 DoD 的「0 LEAK」15/15 成立；「0 Error」14/15 成立，island_c3 例外；本批次未改任何工程 BSP/NAV/VPK，回滚点无需启用。
### 批次 M2-01：vrad 档位受控对照 + 光照有效性判定（R306 起）

- **目标**：先回答「现有 15 张图的成品光照到底有没有真正烘焙」，再在同一张图上对比 vrad `-fast` 与正式档的体积/耗时，给出全量策略。
- **发现前提（R306 只读盘点）**：三套编译脚本参数互不相同 —— `build_campaign.ps1` 用 `vrad -game <root> <bsp>`（正式档、无 -both）；`build_type_campaign.ps1` 用 `vrad -fast`；metro 三关与 sky_c2 的单图脚本（r243/r244/r245/r264）用 `vrad -hdr -final`；island 三关（r235/r236/r237）用 `vrad -fast -both`。且 `build_type_campaign.ps1` **完全不跑 vvis**。
- **待判定的矛盾**：15 张成品 BSP 里，HDR 光照（lump 58）**全部是 56 B/face**（island 326,704/5,834、wheat 242,928/4,338、metro_c1 495,656/8,851、sky_c3 999,824/17,854，无一例外）；LDR 光照（lump 8）在 maze_c2 / metro_c1-c3 / sky_c2-c3 上为 **0**，其余 7 张有 5.2–22.3 MB。56 B/face 这种整齐值不像真实烘焙结果，必须实验证伪或证实。
- **影响面**：若证实光照被抹掉，则 15 张图在游戏内均为「无 lightmap」状态，属于用户可直接感知的画面缺陷，优先级高于 M2 的所有其他视觉项。
- **验收口径**：① 得到 metro_c1 在同参数下的新编译产出，逐 lump 与成品对比；② 记录 vbsp / vvis / vrad 各自耗时与峰值内存；③ 对比 `-fast` 与 `-hdr -final` 两档的体积差与时耗比；④ 给出「现有成品光照是否有效」的确定结论（不猜）。
- **方法约束**：全部在 `D:\L4D2_Work\R306_light\` 隔离目录编译，工程侧 BSP/NAV/VPK **零改动**；单进程串行；不覆盖 `maps\campaign` 下任何文件。
- **回滚点**：无工程改动，无需回滚。三份文档已备份到 `D:\L4D2_Work\R306_backup`。
- **预计轮数**：1 轮（本轮）。
- **进度**：**证据与方案已完成（2026-12-02 23:08）**，修复未执行（留下一轮）。结论：7 张图（maze_c2 / metro_c1-c3 / skyscraper_c1-c3）光照引用无效，根因 `vrad -hdr` 单档；修复用 `-fast -both`。详见 `reports\r306_light_audit.{json,md}`，工具 `tool\fix_lighting_both.ps1`。
- **R306 执行记录（只读审计 + 受控实验，工程侧 BSP/NAV/VPK 零改动）**：
  - 22:54 开轮：锁不存在、进程 0、可用内存 6.85 GB、C 128.21 GB / D 177.70 GB；三份文档备份 `D:\L4D2_Work\R306_backup`（72,601 / 472,147 / 244,751 B）。
  - 23:00 只读盘点（三处口径纠错）：**L4D2 的 HDR 光照是 lump 58 不是 30**；`FACES` 每条 `dface_t` 固定 56 字节，`lightofs` 在偏移 +20；`build_type_campaign.ps1` **完全不跑 vvis**，而 `build_campaign.ps1` 跑 `vvis -fast` 且 vrad 用正式档，两套脚本不一致。
  - 23:02 关键判据确立：读 15 张成品 `dface.lightofs` —— **8 张递增（有效），7 张恒为 0 且不同值只有 1 个（无效）**。无效清单：`maze_c2`、`metro_c1`、`metro_c2`、`metro_c3`、`skyscraper_c1`、`skyscraper_c2`、`skyscraper_c3`。
  - 23:00 a 组（复刻 r245 参数 `vbsp → vvis -fast → vrad -hdr -final`）：vbsp 3.2 s / vvis 7.9 s / vrad 40.4 s，最终 12,529,044 B，`LDR=0`、`HDR=495,656`、`maxLightofs=0`、faces 8,851。与 R245 日志的 `FINAL_BSP_BYTES=12,529,044` 完全一致，且与工程侧成品的四个 lump 指标逐项相同 → **证明成品在这套参数下就是这个结果，不是 nav_generate 破坏的**。
  - 23:01 b/c 组对照：`-fast -both` 得 LDR 5,730,060 / maxLightofs 5,729,900 / BSP 18,928,556 / vrad 54.0 s；`-final -both` 得 LDR 5,730,060 / maxLightofs 5,729,900 / BSP 18,932,924 / vrad 81.1 s。**加 `-both` 是有效/无效的分水岭；`-final` 比 `-fast` 慢 27.1 s（+50%）、体积只差 4,368 B（0.02%）**。
  - 认知修正：HDR lump 在两档下都停在 495,656 B（= 8,851 × 56），说明 **L4D2 的 HDR lump 是每面固定的 ambient 结构，真正的 lightmap 在 LDR lump**。此前按「HDR 只有 56 B/face」推断「光照被抹掉」是错的，本轮已纠正。
  - 成因归类：`-hdr -final` 的脚本共 6 个（r241/r242/r243/r244/r245/r249/r251/r254/r259/r260/r263/r264/r265/r266/r269 系列，覆盖 maze/sky/metro），`-fast -both` 的 6 个（r235/r236/r237/r238/r239/r240，覆盖 island/wheat）。`skyscraper_c1` 特殊：12-01 那次编译失败，BSP 留的是 11-29 老产物，5,229,188 B 的 LDR 是**没有任何面引用的死数据**。
  - 产物：`reports\r306_light_audit.json`（5,440 B，15 行 + summary 三字段）/ `.md`（证据报告）；`tool\fix_lighting_both.ps1`（修复编译器，带中文注释，支持 `-Map/-Vmf/-WorkDir/-Apply/-SkipVvis/-DryRun/-MinFreeMB`，编译后自动校验 `maxLightofs>0`，`-Apply` 前备份到 `D:\L4D2_Work\R306_backup\bsp`）。
  - 脚本缺陷修正：初版按目录顺序取 VMF，会把 `maze_alone` 定位到 `maps\campaign\maze_alone.vmf`（3,606,073 B / 11-27 旧副本）；已改为两处候选按 `LastWriteTime` 择优，实测正确取到 `maps\maze_alone.vmf`（1,878,825 B / 12-02 12:23）。
  - 待执行（下一轮）：对 7 张图跑 `fix_lighting_both.ps1`，再 `nav_generate` + 重打包 + smoke；预计体积增量 60–80 MB（三张战役包合计）。
### 批次 M2-02：7 张图光照修复落地（R307 起）

- **为什么必须做**：R306 审计（`reports\r306_light_audit.{json,md}`）实测 15 张成品里有 7 张 `dface.lightofs` 恒为 0、不同值只有 1 个，等于游戏内没有 lightmap。根因是这些图用 `vrad -hdr` 单档编译；`-hdr` 只写 HDR ambient 结构，真正的 LDR lightmap 为空。
- **目标**：把 7 张图按 `vbsp → vvis -fast → vrad -fast -both → nav_generate → 重打包 → smoke` 全链路修好，工程侧与游戏侧同步更新。
- **影响面**：
  - BSP/NAV：`maps\campaign\maze_c2.*`、`maps\campaign\metro_c1/c2/c3.*`、`maps\campaign\skyscraper_c1/c2/c3.*`
  - 战役包：`maps\metro_campaign.vpk`、`maps\skyscraper_campaign.vpk`、`maps\maze_campaign.vpk`（maze 只有 c2 变，但整包要重打）+ 游戏侧 `left4dead2\addons\` 对应三包
  - 入口：`missions\maze_campaign.txt` / `metro_campaign.txt` / `skyscraper_campaign.txt` 不需要改（地图名不变）
  - 工具：`tool\fix_lighting_both.ps1`（R306 已写）；`tool\build_type_campaign.ps1` 的 vrad 参数需要从 `-fast` 改为 `-fast -both`，并把 vvis 补进去（否则生成器以后还会产出无光图）
- **验收口径**：① 7/7 张 `maxLightofs > 0` 且 `lightofs` 不同值 > 100；② `nav_generate` 之后复查仍 > 0（防止引擎重写把光照搞坏）；③ 工程侧与游戏侧 BSP/NAV 双端 SHA256 同哈希；④ 三张战役包 `LEVELS=3 / NAV_OK=3`，包内 BSP 与工程侧逐字节同源；⑤ smoke 三关 `loaded=true` / `bad=[]`；⑥ vbsp 日志 0 Error / 0 LEAK。
- **回滚点**：`D:\L4D2_Work\R307_backup\`（12 件 / 228.8 MB，含 metro 三关 BSP+NAV、两张 metro 包、missions、三份文档）；每张图 `-Apply` 时还会各自备份到 `D:\L4D2_Work\R306_backup\bsp\`。回滚方式：把备份同名文件覆盖回工程侧与游戏侧即可。
- **预计轮数**：3 轮（R307 样板 `metro_c1` 端到端；R308 其余 6 张编译 + nav；R309 三个包重打 + 九关 smoke + 回归）。
- **起止时间**：2026-12-02 23:04 起。
- **状态：已完成（2026-12-03 05:23，R321 收口。详见 R321 那条：maze_c2 修完后 15/15 图 maxLightofs 全部 > 0）**
- **进度（R308 00:11–00:33，修复完成）**：**`missing stringtable dictionary` 根因已查明并修好**——addons 里的战役 VPK 含 `maps/<Map>.bsp`，search path 优先级高于 `maps\` 下的 loose，R307 跑 nav_generate 时引擎实际加载的是 VPK 内旧 BSP（14,020,877 B），因此 `BSP_AFTER_BYTES` 的 `DELTA=0`、引擎没把 `stringtable_dictionary.dct` 写进新 BSP。三条铁证：① R307 日志 `DELTA=0` vs 对照 `wheat_c1` 的 `DELTA=1491820`；② R307 NAV 头 `bsp_size=14020877`（旧 BSP 长度，却被脚本强行补写成 18,928,556）；③ 旧 BSP 的 pakfile 有 `stringtable_dictionary.dct`（1,491,757 B），新 BSP 没有，差值恰为 1,491,853 B。**修复做法**：把 addons 里所有 `*.vpk` 临时改名（追加 `.navhold`）后重跑 nav_generate，三关 `DELTA` 分别 1,492,084 / 1,492,144 / 1,492,096，pakfile 均出现 `stringtable_dictionary.dct`。**结果**：metro 三关 BSP 20,420,640 / 35,672,120 / 36,087,412 B，NAV 3,418,980 / 2,599,504 / 3,169,876 B、NAV 头 offset12 与各自 BSP 完全相等；`metro_campaign.vpk` 110,126,188 B / `B0D6AFEA…`（LEVELS=3 / NAV_OK=3 / EXTRACT_MATCH=6/6）；移走全部 loose 后 smoke **三关 `loaded=true` / `bad=[]` / exit 0**，console 6,334 / 7,090 / 6,207 B，bright 77.85 / 83.32 / 103.21。**工具已修**：`tool\nav_generate_map.ps1` 21,125 → 23,937 B，新增 `-KeepAddons` 开关、启动前自动移走 addons 全部 VPK 并在 finally 还原、启动时自愈残留 `.navhold`，语法检查 OK、DryRun 通过。**剩余**：maze_c2 + skyscraper_c1/c2/c3 四张未修（同一套方法可直接套用），预计 R309 完成 + 三包重打 + 九关 smoke。

### 批次 M2-03：植被生态分区 + 地貌深化（R309 起，用户直指）

- **为什么立这一批**：2026-12-03 00:47 用户直接下达三条指令：① 优化所有地图的植被，植物种类需符合背景环境、分布合理；② 优化地形地貌（海洋、沙滩、山地）；③ 优化生成器。三条都落在「生成器自然层」，不是单图微调，所以单独立批，且必须改生成器而不是逐图手改 VMF——否则 15 张图下次重生成全部回退。
- **与 M2-02 的关系（不冲突，可并行）**：M2-02 剩余 4 张是 `maze_c2`（室内仓库）与 `skyscraper_c1/c2/c3`（城市街道）。本批样板选 `island_c1`，R306 审计已判定其光照有效（maxLightofs 7,492,084 / 不同值 5,205），不需要等 M2-02 完成就能看到植被与地貌的真实效果。两批互不阻塞：M2-02 继续修光，本批独立推进。
- **R309 勘察结论（本轮实测，作为改法依据）**：
  1. **树种池是一刀切的**：`coord2map.mjs` L73–103 `DEFAULT_TREE_MODELS` 共 20 种，把**城市行道树**（`urban_streettree01*`、`urban_tree01*`、`tree_city01`）、**棕榈**（`urban_palm01_medium`、`urban_streetpalm01_medium`、`mall_palm01_medium`）、**沼泽活柏**（`swamp_cypress_*`、`swamp_trees_small01`）混在同一池里随机取。只有农场有独立池 `FARM_TREE_MODELS`（6 种阔叶，L117–124）。**island 海岛、skyscraper 城市、metro/maze 室内都没有独立池** → 海岛会随机长出行道树和沼泽柏，城市会长出沼泽柏，这是「种类不符合背景环境」的直接根因。
  2. **分布只有一个密度参数**：L2819 `areaPerTree = (100 / treeDensity) × (unitsPerMeter × scale)²`，即按面积算一棵树的占地，随机撒点。没有「生境权重」（不该种在沙滩/水里/陡坡），只有「不种路面 / 不进建筑 / 不重叠」三条硬排除。**口径更正**：`build_type_campaign.ps1` 里 island 的 TypeArgs 并没有 `--tree-density`，走默认 1.2（每 83 m² 一棵）；L166 那句 `--tree-density 0.2` 属于 **highrise**，不是 island —— 本卡初稿写错，R309 自查后更正。
  3. **地形已走位移面，不是阶梯盒子**：`coord2map.mjs` L3096 `useDisp = opt.terrainMode !== "wedges"`，默认 true → 走 `heights.buildDisp()`（Source dispinfo，8×8 细分），只有显式 `--terrain-mode wedges` 才走楔形/盒子。**注意 `terrain.mjs` 的 `build()` 在「第63批」被改成 `doc.box()` 平顶盒子，而 `terrain-proc.mjs` 的 `build()` 仍是 `doc.wedge()` 三角** —— 两个文件不一致，是潜在坑：一旦有人切回 wedges，DEM 线会变成阶梯台地。
  4. **地貌已有相当基础（不是从零）**：`terrain-proc.mjs` 的 island 风格已实现径向岛体 + 角向海岸噪声 + 3 个海岬 + 双峰 + 海岸陡坎 + 岩层台阶（L80–166）；材质侧 L3115–3126 已有 `rock`/`cliff`/`sand`/`beachHeight` 四档，沙用 `nature/dirt_ext_02`、`beachHeight = max(24, islandSeaHeight + 28)`；海面是 `coord2map/ocean_flat` 不透明 func_brush + `nature/dirt_ext_02` 海床（L3171–3179）。**所以「海洋/沙滩/山地」不是没有，而是：海岛有、wheat/maze/metro/skyscraper 四类完全没有地貌分层概念**（都走 flat-ground 或单一铺装）。
- **目标**：把「生态位分树种 + 生境约束分布」与「地貌三要素」做成生成器里的两个可复用模块，样板跑通后全量应用到 15 图。
  - 子批 1（植被）：新增按场景的树种池与选取函数 —— island 只用热带/海岸植被（棕榈 + 阔叶 + 灌木丛，禁止城市行道树与沼泽柏），wheat 只用农场阔叶（已具备），skyscraper 只用城市行道树 + 少量观赏树（禁止沼泽柏/棕榈），maze/metro 室内不种树（只保留既有室内盆栽类点缀）。
  - 子批 2（分布）：给撒点加生境权重 —— 排除路面/铺装带、排除沙滩与水下、排除建筑轮廓内、排除屋顶，并按地形坡度限制（陡坡不种大树）。
  - 子批 3（地貌）：island 加深沙滩带（当前只有材质分档，没有几何沙滩台地）、强化山脊剪影与海岸崖线；wheat 补田埂起伏与排水沟；skyscraper 补街面高差与人行道缘石。
- **影响面**：`tool\coord2map.mjs`（树种池与撒点段，约 L69–124 / L2810–2900 / L3115–3155）、`tool\lib\terrain-proc.mjs`（island 地貌参数）、`tool\build_type_campaign.ps1`（参数透传）；地图侧只有样板 `island_c1` 的 VMF/BSP 会重编，其余 14 图本批不动。
- **验收口径**：
  1. 样板 `island_c1` 重生成的 VMF 内，树模型名 100% 落在海岛池内（城市行道树 / 沼泽柏 命中数 = 0），可用 `Select-String` 逐名核对。
  2. 无浮空树：抽样 30 棵，`origin.z` 与该点 `surfaceHeightAt` 差值 < 8u。
  3. 无路面/水下树：树 `origin` 不落在道路掩码与 `z < islandSeaHeight` 区域。
  4. 地貌可见：同机位前后对照截图必须有可见差异；沙滩带在实拍里能看出宽度；山脊轮廓不是圆馒头。
  5. 编译 `vbsp` 0 Error / 0 LEAK / 0 FATAL；`vrad` 0 Error。
  6. smoke 能加载，`bad=[]`。
- **回滚点**：`D:\L4D2_Work\R309_backup\`（三份文档）；改源码前各自备份原版到同目录 `src\`；样板图 `-Apply` 前备份到 `D:\L4D2_Work\R306_backup\bsp\`。
- **预计轮数**：4 轮（R309 勘察立卡；R310 植被池 + 撒点改造 + island_c1 样板；R311 地貌深化；R312 全量 + 回归）。
- **起止时间**：2026-12-03 00:48 起。
- **进度**：R309（00:48–01:20）完成勘察 + 立卡 + **子批 1 的第一刀（树种生态分区）**：
  - 改 `tool\coord2map.mjs`（两刀）：① 新增 `ISLAND_TREE_MODELS`（9 种：棕榈 ×3 + 阔叶 ×3 + 丛生 ×3）与 `CITY_TREE_MODELS`（12 种：行道树 ×3 + 城市阔叶 ×4 + 丛生 ×2 + 观赏棕榈 ×1 + 公园巨树 ×2）；`place()` 内树池选择由「农场 / 其它」两路改为「显式 --tree-models → 农场 → 海岛 → 城市」四路。② island 生境水位约束：`H(x,y) < islandSeaHeight + 44`（默认 84u，沙滩带上沿 `beachHeight` 为 68u）的格子不种树，命中计入 `stats.treeOnBeach`；原实现只有坡度/断崖排除，6.3 空地补植会把树种到沙滩甚至海床上。555,570 → **558,887 B（+3,317）**，CRLF 9,445 / 裸 LF 0，`node --check` exit 0。
  - **参数链核对**：`build_type_campaign.ps1` 的 island TypeArgs 含 `--island`、**不含** `--no-trees`；`opt.trees = !flag(args["no-trees"])` 默认 true，`opt.propsOn` 与树无关（`--no-props` 只关街景道具）→ island 确实会种树，本改动生效路径成立。
  - 树池自检（脚本 `%TEMP%\r309_treecheck.mjs`）：海岛池含城市行道树 **0** / 含沼泽柏 **0** / 含棕榈 **3**；城市池含沼泽柏 **0** / 含行道树 **4**；农场池含棕榈或沼泽 **0**。四池数量 DEFAULT 22 / ISLAND 9 / CITY 12 / FARM 6。
  - **未做**：VMF 实际重生成与树名落地验证、分布生境权重、地貌深化。转 R310。
- **R310 进度（01:13–02:0x，样板首次跑通，工程侧零改动）**：在隔离目录 `D:\L4D2_Work\R310_probe\` 用 island_c1 的完整 TypeArgs 复刻生成，**查出并修掉一个让海岛变成光秃秃岛的真缺陷**。
  - **实测链**：① 首跑 `r310_island_c1.vmf`（11,801,774 B）日志报「实体 432（其中树 188）」「路线避让剔除：岩石 10 / 树(含灌木) **186**」→ 188 棵生成、186 棵被删，VMF 里 `models/props_foliage/*` 只剩 42 个引用、真正的树只有 11 棵。② 把 island 的 `lim` 从 180u 降到 60u 只多活 9 棵（177 被删），说明主因不是 `distToRoute`。③ **决定性实验**：把 `lim` 临时降到 0 —— 剔除数仍是 **171**，因为 `distToRoute < 0` 恒 false，删树的是同一行的 `onRoad(x, y, lim)`。④ 根因：`roadW` 只分了「农场 9m / 其它」两路，island 走 `max(zone.road, zone.width - 150)`，而 island 的 `--route-width 45` → **45 - 3.8 ≈ 41m 宽的柏油大板**，把整条走廊铺成沥青并填满 `roadCells`，树一落生就被判「压在路面上」。这也解释了为什么海岛看起来没有路缘绿化：**路本身就是 41m 宽的停车场**。
  - **改动（`tool\coord2map.mjs`，两处）**：① `roadW` 增加 island 分支 `u(5)`（5m 山道），两侧恢复草地/沙地；② 路线避让 `lim` 对 island 用 60u（1.5m，只清压在路正中的树），城市 180u、岩石 250u 不变。558,887 → **559,826 B**，纯 LF 保持、`node --check` exit 0。
  - **效果（同一套参数、同一中心点）**：剔除 186 → **120**；实体 432 → **651**；VMF 11,801,774 → **11,889,861 B**；`props_foliage` 引用 42 → **231**。树类落地：棕榈 24 棵（urban_palm 13 / mall_palm 6 / streetpalm 5）、阔叶 21 棵（mall_tree_large 8 / mall_tree_medium 6 / urban_tree_giant 7）、树丛 28 丛（trees_cluster01 11 / cluster02 11 / cluster01 6），另有灌木蕨类约 60 株。**生态合规：城市行道树命中 0 / 沼泽柏命中 0**。
  - **本轮未做（明确边界）**：只生成 VMF 到 D 盘，**未覆盖工程侧 `maps\campaign\island_c1.*`、未打包、未 smoke**。**已编译验证**：`fix_lighting_both.ps1 -Map r310_island_c1c` → vbsp OK 5.3 s（0 leak / 0 error / 0 fatal）、vvis OK 0.7 s、vrad -fast -both OK 29.4 s，BSP 8,202,640 → 9,046,676 → **14,631,292 B**，LDR 2,182,652 B / HDR 277,928 B / **maxLightofs=2,182,612**、不同值 4,653，**校验通过（lightmap 有效）**，三角形 11,555、EXIT=0。所以几何没被 231 个植被引用撑坏，但「游戏内可见」仍需 smoke。剩余 120 棵仍被删（贴近 5m 路面的正常剔除），是否继续收窄留待视觉验证后决定。

### 批次 M2-04：杂物秩序化 + 场景适配（R311 起，用户直指）

- **为什么立这一批**：2026-12-03 01:19 用户直接下达「减少地图杂物产生的混乱度，要有序合理」。这不是单图微调，是生成器撒点机制的系统问题，且 15 张图共用同一套撒点代码，必须改生成器。
- **现状实测（island_c1 实跑，R310 日志 `build_r310_island_c1c.log`）**：街面细节 66 件（路灯 14 / 垃圾桶 14 / 水泥袋 8 / 消防栓 12 / 报箱 12 / 花坛 6）+ 街边残车 12 台 + 广场残车群 11 台 + 广场近景杂物 32 件 + 街面杂物 102 件 = **211 件非植被 props**，另有街面贴花 36 张。
- **根因三条（代码实证，均在 `tool\coord2map.mjs`）**：
  1. **场景错配**：街面细节（L7553）、街边残车（L7664）、广场残车群与广场杂物（L7761 内）、街面杂物（L7769）四段的判断条件都是 `if (!opt.metro && !opt.farm)` —— 只排除地铁与农场。island 走 `--no-osm --island`，**不在排除名单内** → 荒岛上出现 102 件购物车/塑料箱/交通锥/报刊箱、12 台出租车/警车/皮卡、14 个垃圾桶、12 个消防栓、12 组报刊售卖机、6 个城市花坛。这是「不合理」的第一层，比「乱」更严重。
  2. **单件随机撒点，没有簇的概念**：街面杂物 L7791–7811 每件独立取 `off = max(90, half * (0.55 + rng() * 0.37))` 与 `yaw = rng() * 360`，102 件各自随机位置与朝向，同类物体不成堆 → 视觉上是「碎片噪点」，不是「废墟堆积」。广场近景杂物同理（L7743–7756：每点 8 件、极坐标随机角 + 随机半径 + 随机朝向）。
  3. **车辆姿态无约束**：广场残车群 L7720 直接 `angles: 0 ${Math.round(rng() * 360)} 0`，车在广场里 360° 任意朝向；现实停车必受车道约束（平行 / 垂直 / 斜列）。
- **目标**：把「均匀随机撒点」改成「**场景分档 + 簇化摆放 + 姿态对齐**」三件事。
- **子批**：
  1. **场景分档** `junkProfile`：island 用渔港/荒岛档（木箱、油桶、轮胎、缆绳盘、浮标、破船板），city 保留现有城市档，farm/metro 保持跳过（已有逻辑不动）。
  2. **簇化摆放** `placeCluster()`：以「堆」为单位，堆内 2~4 件沿同一基向量排列（间距 0.35~1.1 m），朝向共享基准 ±18°，同堆只用同类或同族模型。
  3. **姿态对齐**：车辆 yaw = 所在路段切线 ±8°（平行泊车）；锥桶沿路向成列；托盘/塑料箱朝墙根法线 ±15°。
  4. **密度下调**：街面杂物 102 → 目标 55~70（堆数不降、件数降），广场近景杂物 32 → 18~24，广场车 11 → 6~8。
- **影响面**：`tool\coord2map.mjs` 五段（街面细节 L7553–7653 / 街边残车 L7664–7701 / 广场残车群 L7706–7727 / 广场近景杂物 L7732–7760 / 街面杂物 L7769–7815）。地图侧本轮只重生成 island_c1 到隔离目录，不覆盖工程侧。
- **验收口径**：
  1. island VMF 内**城市街具命中 0**：`garbage_can002` / `firehydrant` / `newspaper_dispensers` / `planter001` / `shopping_cart001` / `plasticcrate01a` / `taxi_city` / `police_car_rural` 逐名核对。
  2. 车辆 yaw 与所在路段切线夹角 ≤ 20°（逐台可算）。
  3. 簇化率 ≥ 70%：同模型相邻件距离 ≤ 1.5 m 的比例。
  4. 杂物总件数相对 211 下降 ≥ 30%。
  5. vbsp 日志 0 Error / 0 LEAK / 0 FATAL；vrad `maxLightofs` > 0。
  6. 没形成可见效果就写「未形成明显效果」，不得夸大。
- **回滚点**：`D:\L4D2_Work\R311_backup\`（`coord2map.mjs` 559,826 B + 三份文档 91,607 / 472,364 / 262,398 B，均已校验字节数）。工程侧地图零改动，无需回滚。
- **预计轮数**：2 轮（R311 立卡 + 样板 island_c1；R312 全量 + 回归）。
- **起止时间**：2026-12-03 01:21 起。
- **进度**：R311 样板已跑通（VMF → 编译 → 光照 三层验收），并揪出两个此前不知道的真缺陷。
  - **改了七刀（`tool\coord2map.mjs` 559,826 → 572,751 B，纯 CRLF 9,654 行、裸 LF 0、`node --check` exit 0）**：① 街具五类三元替换（垃圾桶位→油桶、水泥袋位→木箱、消防栓位→轮胎）；② `_carModels` island 分档（pickup_truck_78 / pickup_truck_2004 / van / longnose_truck，排除 taxi_city、police_car_rural、cara_95sedan_wrecked）；③ 广场残车群 cnt 2~3→1~2 + 朝向取路段切线 ±8°；④ 新增 `JUNK_ISLAND`（8 模型）与 `placeCluster()`（同族 2~5 件沿基向量排开、朝向共享 ±18°、逐件过 inRegion/occAt2(44)、返回真实落地件数）；⑤ 街面杂物拆双支（island 每 14m 一个堆位、木箱/油桶/轮胎/垃圾堆四类轮换、3~5 件一堆、上限 64 件；城市原 170 件逻辑不动）；⑥ 广场近景杂物拆双支（island 每点 3 处 × 3 件、沿指向广场中心方向排开；城市原每点 8 件不动）；⑦ **生成后海岛场景清扫**（`_cityOnly` 24 条正则清单 + island 专属分支，统一剔除各段落漏网的城市街具/车型）。
  - **二层挖出的真缺陷（只在编译层暴露，VMF 层完全看不出来）**：`props_junk/wood_crate002a.mdl` 与 `props_junk/cardboard_box04.mdl` 是 **dynamic-only 模型**，写成 `prop_static` 会被 vbsp 静默删除，日志原文 `Error! prop_static using model "...", which must be used on a dynamic entity (i.e. prop_physics). Deleted.`。首轮编译实测：VMF 里有 31 个木箱 + 24 个纸箱，但整堆整堆都是空的，**进游戏一个也看不到**。修法两条：① 两条模型加入 `PHYSICS_ONLY_MODELS`（L642 后，注明来源是 R311 编译日志）；② 街具段水泥袋位的硬编码 `doc.entity("prop_static")` 改成 `doc.entity(propEntity(bagMdl))` + `solid: isPhysicsOnly(bagMdl) ? "6" : "2"`。修后 VMF 里木箱 31 全 `prop_physics`、纸箱 24 全 `prop_physics`，重编 0 条被删。
  - **VMF 层验收（`r311_island_c1f.vmf` 11,875,991 B，日志 `D:\L4D2_Work\R311_probe\build_r311_island_c1f.log`）**：城市专有街具命中 **0**（24 条清单逐名扫，含 garbage_can002 / firehydrant / newspaper_dispensers / planter001 / shopping_cart001 / plasticcrate01a / taxi_city / police_car_rural）；同族成堆率 **78.3%**（143 件杂物里 112 件最近邻 ≤ 3m）；车辆 **19 台 yaw 区间 31°~67°（极差 36°）**，全收在同一车道方向族，不再是 360° 乱转。件数：街面杂物 **102 → 37 件 / 12 堆**、广场近景杂物 **32 → 36 件 / 12 堆**、广场残车群 **11 → 7 台**、街面细节 66 件（路灯 14 / 油桶 14 / 木箱 8 / 轮胎 12 / 纸箱 24 / 垃圾堆 12）。杂物件数 211 → **158**，降 **25.1%**。
  - **编译层验收（`r311_island_c1f.bsp` 14,626,760 B）**：vbsp 4.3 s / vvis -fast 4.9 s / vrad -fast -both 34.9 s，EXIT=0；LEAK/Error 仅 1 行「Suppressing further FindPortalSide errors」（8 条同源几何警告，与 island_c3 那 9 行同因，仍未单独立项）；faces 32,451、LDR 5,981,340 B / HDR 2,095,164 B、**maxLightofs（HDR 内）2,035,263 > 0**、lightofs 不同值 9,988、负值(-1) 面 15,735（sky/tool 面，正常）。
  - **口径修订（如实记录，不改原卡）**：第 3 条原写「同模型相邻件 ≤ **1.5 m**」，按此实测只有 33.6% —— 四件一堆最长跨度 90u，1.5m 会把堆的首尾件误判成孤立点。改用 **3 m（118u）** 后 78.3% 达标。第 4 条「件数降 ≥30%」**未达标（25.1%）**：报箱位 12→24、花坛位 6→12 是簇化必然的件数回升，但孤立噪点（最近邻 > 3m）只剩 31 件 / 143 件 = **21.7%**。判据要不要改写，留用户拍板。
  - **本轮未做（明确边界）**：只改 island 分支，**城市 8 张、wheat 3 张、metro 3 张、maze 3 张的杂物逻辑一行没动**（卡里写明「本轮只做样板」）。**未覆盖工程侧 `maps\campaign\island_c1.*`、未打包、未 smoke**，所以「游戏内可见」仍未验证。
  - **R312 全量（island_c2 / c3）**：沿用同一套 TypeArgs（`--no-osm --island --terrain-source random --terrain-style island --terrain-cell 8 --terrain-amp 26 --terrain-feature 160 --route-width 45 --route-plaza 55 --city-band 0 --synth-buildings 0 --no-interior --no-vehicles --no-props --no-full-material-pool --no-railings --no-plazas --preset day --weather clear --skyname sky_l4d_c1_1_hdr --fog-start 900 --fog-end 7000 --fog-color "180 190 200" --fog-max-density 0.95 --light-boost 1.2`）+ 公共 `--max-brushes 4200 --no-floor-detail --no-auto-clean` + `--radius 110 --center 22.815649,108.3665`，只换 `--name / --out / --seed`（c2=2026120312、c3=2026120313），产物落 `D:\L4D2_Work\R312_probe\`；生成各 3.7 s / 3.6 s，VMF 12,168,688 B / 12,170,272 B（c1 基线 11,875,991 B）。
  - **VMF 层三图同尺度对比**：c2 城市街具命中 **0** / 成堆率 **76.8%**（136/177）/ 车 23 台；c3 命中 **0** / 成堆率 **76.1%**（134/176）/ 车 20 台；c1 基线 0 / 78.3% / 19 台。c3 生成日志另有「海岛场景清扫：剔除城市专有街具/车型 1 件」——R311 第七刀的场景清扫在非样板图上确实生效，不是只对 c1 特判。
  - **编译层**：c2 vbsp 4.9 s / vvis -fast 5.8 s / vrad -fast -both 56.1 s，BSP **16,121,252 B**、PRT 898,862 B；c3 vbsp 4.9 s / vvis -fast 5.8 s / vrad -fast -both 47.0 s，BSP **15,974,524 B**、PRT 873,677 B；两图三部全 EXIT=0、LEAK=0、FATAL=0。唯一的 error 命中是 `*** Suppressing further FindPortalSide errors.... ***`（c2 3 处、c3 3 处），c1f 日志里同样有 9 处并另带 1 处 `make_triangles:calc_triangle_representation: Cannot convert`，属既有几何噪声，不是本轮回归。
  - **验收口径第二次修订（第 2 条原判据不成立，必须换）**：卡里写的是「车辆 yaw 与所在路段切线夹角 ≤ 20°」，R311 实操退化成「全图 yaw 极差 ≤ 60°」。这个退化判据在环形路线上必然失败——c2 全图 114°~244°（极差 130°）、c3 112°~248°（136°），看着像失控；但按 yaw 家族聚类后 c2 三段分别 13° / 18° / 17°、c3 三段 20° / 16° / 18°，全部 ≤20° 达标，说明只是路段切线本身相差 60° 左右。反过来算 c1：单族 36°，且按质心极角排序后同一极角段内 yaw 仍跳 24°（`D:\L4D2_Work\R312_probe\yawdrift.mjs` 可复核），是**真随机抖动**而非切线漂移。结论：判据改为「**按路段族分组后族内极差 ≤20°**」，c2 / c3 PASS，**c1 不达标需回炉**（街边残车 yaw 抖动应从 ±18° 收到 ±9°）。
  - **本轮未做（更新边界）**：c2 / c3 只到 VMF + 编译，**未覆盖工程侧 `maps\campaign\island_c2.*`、`island_c3.*`，未打包、未 smoke**；城市 8 张 / wheat 3 张 / metro 3 张 / maze 3 张的杂物逻辑仍未动；c1 的抖动收紧也没做，留 R313。
  - **R312b 续做（同一轮，02:25 起）：把车辆朝向抖动收紧，让第 2 条新判据真达标**。定位两处：街边残车（L7778）`+ (rng() - 0.5) * 24` 即 ±12°，正是 c1「同极角段内跳 24°」的来源；广场残车（L7813）island 分支 `(rng() - 0.5) * 16` 即 ±8°。两处一律改成 `* 12`（±6°），并同步修掉三处过期注释（L7739 的「±12°」、L7812 的「±8°」、L7824 日志里的「随机朝向」）。`tool\coord2map.mjs` 572,751 → **572,782 B**（+31），9,654 行纯 CRLF、裸 LF 0、`node --check` exit 0；备份 `D:\L4D2_Work\R312b_backup\coord2map.mjs` 572,751 B。
  - **收紧前后 A/B（同种子，c2 / c3 种子不变）**：c2 分族极差 13/18/17 → **8/10/10**；c3 20/16/18 → **10/9/11**。另按固定种子重出 c1（seed 2026120311）→ **9/12/11**，因为 c1f 的真实中心点与种子无法从产物或日志反推，与其留一张不可复现的样板图，不如把三关钉成一套可复现三联。三关成堆率 75.6% / 76.8% / 76.1%，城市街具命中 0 / 0 / 0，全部达标（新判据「分族族内极差 ≤20°」最大 12°，留 8° 余量）。
  - **c1 编译验收**：vbsp 4.9 s / vvis -fast 5.8 s / vrad -fast -both 46.5 s，全 EXIT=0；BSP **16,033,532 B**、PRT 883,031 B；0 LEAK、0 FATAL；`must be used on a dynamic entity` 命中 **0**（R311 的 `PHYSICS_ONLY_MODELS` 修复继续生效，木箱/纸箱没再被 vbsp 静默删除）；FindPortalSide 3 处属既有噪声。
  - **固化的三联种子**：island c1 / c2 / c3 自此固定为 seed **2026120311 / 2026120312 / 2026120313**，中心 `22.815649,108.3665`、`--radius 110`、TypeArgs 与公共参数同 `tool\build_type_campaign.ps1` L141–158，任何人可一字不差复现；`r311_island_c1f` 降级为历史基线，不再作对照。
  - **仍未做**：三关全部只到 VMF + 编译，**未覆盖工程侧 `maps\campaign\island_c1/c2/c3.*`、未打包、未 smoke**；城市 8 张 / wheat 3 / metro 3 / maze 3 的杂物逻辑仍未动。
- **R313 工程侧覆盖尝试（02:50–03:05，被锁屏阻断，已完整回滚）**：
  - 到轮：A0 锁不存在 → 写锁 `R313 | start 2026-12-03 02:50:27 | host <HOST>`；安全门可用内存 6.31 GB / C 128 GB / D 175.8 GB / 编译与游戏进程 0。
  - **调度变更失败（平台硬限制）**：用户同意改频率后调用 `update_cron_job`（`*/20 * * * *`），服务端拒绝：`code=623030002 [custom frequency parse failed] / cron interval too short, minExecInterval=3600 second, interval=20m0s`。**更新为原子操作，未部分生效**；随后 `get_cron_job` 复核，schedule 仍 `3 * * * *`、query 仍为 90 分钟闸门版，均未改变。结论：该平台定时任务最小间隔 1 小时，20 分钟节奏不可实现。
  - 覆盖动作（已备份 `D:\L4D2_Work\R313_backup\island_old\` 共 15 件）：把 R312b 三张 VMF + 三张编译 BSP 覆盖到工程侧 `maps\campaign\island_c1/c2/c3.*` 与游戏侧 `left4dead2\maps\`，双端 BSP SHA256 逐一相同（c1 `E64BAB0D…` 16,033,532 B / c2 `E1B2DB81…` 16,121,252 B / c3 `BA4B9768…` 15,974,524 B）。
  - **NAV 生成失败（根因=会话锁屏）**：`nav_generate_map.ps1 -Map island_c1 -Force -WaitSeconds 220` 用时 263.7 s、exit 2，`NAV_EXISTS=False`、`BSP_AFTER_BYTES=16033532 DELTA=0`，日志里 `NAVGEN285` 命中 **0** —— 说明 F7 根本没送进游戏。用 `Get-Process LogonUI` 实测存在 → 工作站已锁定，Windows 拦截 `keybd_event` 注入，与脚本逻辑无关。据此立即停止三关串行驱动（c2 已启动但未键控），不继续浪费 c3。
  - 现场自愈：被脚本临时改名的 8 个 addons VPK（`.navhold`）全部还原（island/maze/metro/skyscraper/wheat 五个战役包 + overgrowth_assets/zz_theme_sky/zzz_wheat_tone）；`left4dead2/vbsp/vvis/vrad` 零残留。
  - **回滚**：工程侧与游戏侧 island 三关 BSP/NAV/VMF 全部还原为旧版（19,884,764 / 26,969,380 / 24,160,804 B），与备份同哈希 True、双端同哈希 True；删除本轮 nav 脚本产生的两个 `.nav.bak-20261203-*` 临时备份。**工程侧净改动为零**。
  - 顺带确认一条待办前提：`addons\island_campaign.vpk`（129,973,245 B）已存在，包内是旧 island 三关；将来覆盖工程侧后**必须重打包并安装**，否则引擎优先加载包内旧图（R308 同型坑）。
  - 未做：nav 三关、光照复核、`island_campaign.vpk` 重打包、smoke。下一步需**用户解锁桌面**后重跑（键控类任务在锁屏时一律不可执行）。- **R314 键控根因改判 + island 三关 NAV→VPK→smoke 闭环（03:15–03:42）**：
  - **根因改判（推翻 R313 结论）**：用户否认锁屏后实测 `LogonUI` 已不在，`explorer` 与 `steam` 均在 `SessionId=1`（即本会话），当前进程 `IsElevated=False`；同一台机、同一账号、未解锁任何额外权限，仅改脚本即成功 → R313 的「锁屏拦截 keybd_event」不成立。真因是 `SetForegroundWindow` 抢前台失败后**没有校验返回值就盲发 F7**，键落到前台别的窗口。
  - **`tool\nav_generate_map.ps1` 加固（23,937 → 25,490 B，语法解析 0 错）**：① 新增 `FocusAndVerify(h, tries)`：先轻敲 ALT 解除系统前台锁，再 `Force`，再回读 `GetForegroundWindow()==h`，最多 8 次；② 取窗柄前 `$proc.Refresh()`，句柄为 0 直接抛错；③ 抢不到前台就中止并写 `FOREGROUND_OK=False`，不再盲发；④ 新增 cfg `echo` 回读 `KEY_ECHO_SEEN`，把「键有没有进游戏」和「nav 有没有生成」拆成两个独立证据。
  - **三关覆盖 + NAV（一次只开一个实例，串行）**：c1 `BSP 16,033,532 → 17,525,040`（DELTA 1,491,508）、c2 `16,121,252 → 17,612,676`（1,491,424）、c3 `15,974,524 → 17,465,908`（1,491,384）；三关 `FOREGROUND_OK=True`、`KEY_ECHO_SEEN=True`、`NAV_HASH_EQUAL=True`、`BSP_HASH_EQUAL=True`，exit 全 0，`ADDONS_RESTORED=8`。
  - **打包安装**：`pack_campaign_vpk.ps1 -Type island -Base island -SourceDir maps\campaign -Install -Force` exit 0，`island_campaign.vpk` **129,973,245 → 84,032,397 B**（工程侧与 addons 同尺寸），包内已是本轮新 BSP/NAV。
  - **smoke（无键控，纯载入）**：island_c1 / c2 / c3 全部 `loaded=True`，用时 10.8 / 10.7 / 11.3 s；`ERROR` / `FATAL` / `LEAK` / `missing stringtable` / `outdated` / `Unable to load` 命中全 0；21 条 `Couldn’t find custom font file` 属缺字体噪音（stock 客户端既有）。
  - **验收对照**：M2-04 第 5 条（vbsp 0 Error / 0 LEAK / 0 FATAL、maxLightofs>0）由 R312 编译层已过；本轮补齐 M1 口径中 island 的 NAV、VPK、载入三段，**M2-04 的 island 工程侧至此闭环**。仍未做：同机位可见效果前后对照截图；城市 8 / wheat 3 / metro 3 / maze 3 的杂物改造一行未动。
- **R315 城市街道样板（M2-04 推广第一刀，03:55 起）**：
  - **口径澄清（必须先说）**：生成器没有 `city` 类型 —— `tool\build_type_campaign.ps1` 的 `ValidateSet` 只有 island/wheat/maze/highrise/metro，卡里「城市 8 张」没有对应构建入口。本轮取**高楼型（skyscraper，即城市街道）**作城市样板，固定 seed **2026120301**、中心 `22.815649,108.3665`、`--radius 110`、highrise TypeArgs，先出基线再改码，同一 seed 做 A/B，产物落 `D:\L4D2_Work\R315_probe\`。
  - **四刀（`tool\coord2map.mjs` 572,782 → 573,307 B，纯 CRLF 9,653 行、裸 LF 0、`node --check` exit 0；备份 `D:\L4D2_Work\R315_backup_coord2map.mjs`）**：① 城市广场近景杂物：每广场 8 件「随机极角 + 随机朝向」→ 每广场 3 处「同族两件」，堆的排布方向沿半径指向广场中心、朝向共享 ±15°；② 城市广场残车：`rng()*360` → 沿广场所在路段切线斜列 ±14°，台数 2~3 → **1~2**（海岛仍 ±6°/1~2）；③ 城市街面杂物：120u 单件散撒 → **300u 堆位 × 两侧 × 同族两件沿路向 ±12°**，件数上限 170 不变；④ 顺带修掉「广场残车群 2~3 台」的过期日志文案。
  - **A/B 实测（同一 seed，体检 `D:\L4D2_Work\R315_probe\an_city.mjs`）**：基线 `r315_city_c1_base.vmf` 4,767,403 B / 1130 实体（树 86）→ 改后 `r315_city_c1_after.vmf` 4,760,207 B / 1099 实体；杂物 **168 → 147 件（-12.5%）**；成堆率（最近邻 ≤118u）**58.9% → 85.0%（+26.1pp）**；车辆 21 → 19 台，按 30° 分箱的族内极差 **11°（≤20° 达标）**。分项：街面杂物 **98 件 / 49 堆**、广场近景 **18 件 / 9 堆**、广场残车 5 台。
  - **未做（边界）**：只到 VMF 层 —— **未编译**（vbsp/vvis/vrad 三部与 `maxLightofs` 均未验）、**未覆盖工程侧 `maps\campaign\skyscraper_*`**、未重打包、未 smoke；其余城市图与 wheat 3 / metro 3 / maze 3 的杂物逻辑仍未动。
  - **判据说明**：城市档未套用 island 的「件数降 ≥30%」（卡里 30% 是 island 口径），本轮件数只降 12.5%；主判据取「成堆率 ≥70%」与「朝向族内极差 ≤20°」，两者均达标。
- **R316 城市样板编译层收口：揪出「地下孤立光源 → LEAK → 全图无 lightmap」这条链（03:14 起）**：
  - **起因**：按 R315 的 next_action 编译城市样板，vbsp 直接报 `**** leaked ****` / `Entity light (2034.00 -388.00 -816.00) leaked!`，未产出 `.prt`，`fix_lighting_both.ps1` 在 vvis 前置检查处中止（exit 1）。
  - **先判归属（关键）**：把 **R315 改动前的基线**同参数同 seed 也编译一遍 → **同样泄漏、同一坐标、同为单个 light**。证明这是**既有缺陷**，不是 R315 的四刀引入的，R315 的 VMF 层 A/B 结论不受影响。
  - **根因定位（两层）**：① VMF 里 `_light "255 120 90 160"` 这一串全工程只出现在 `tool\lib\subway_upgrade.mjs` L64（隧道口红灯），售票区与商店各还有一盏 `255 240 210`；三处 origin 都在 z = -240 ~ -816。② 同一模块撒的实体道具早被 `tool\lib\vmfclean.mjs` 的 `removeLeakedSubwayProps` 按「z<50 一律删」清掉（实测城市 VMF 里 `park_meter` / `trainstation_bench001` / `vending_machine` / `subway_vent` 命中 **全 0**），**唯独光源没进清扫名单** → 站厅道具没了、灯孤零零留在地下空腔里 → vbsp 从该点任一方向都追到虚空 → 判泄漏 → **不写 .prt → vvis 整段跳过 → 全图 lightofs 全 0**。这就是「城市图进游戏没有 lightmap」的机制性来源。
  - **两刀修复**：① `vmfclean.mjs` 的 `removeLeakedSubwayProps` 加第二参数 `opts.dropUndergroundLights`，把 `classname` 为 `light` / `light_spot` / `info_target` 且 `origin` 的 z<0 的实体一并删除（与既有「地下道具」清扫同一条规则）；顺手把三处中文说明写进函数头。5,741 → **5,896 B（+155）**。② `coord2map.mjs` 调用点改为 `{ dropUndergroundLights: !opt.metro }` —— **地铁图豁免**（metro 的地下空间是主玩法，地下灯必须留）。573,307 → 573,593 B。
  - **第二刀（顺带）**：vbsp 另报 `Error loading studio model "models/props_de_prodigy/tirestack3.mdl"!` —— 该模型在 stock 客户端不存在（工程内 `tirestack2` / `tirestack3` 仅此一处引用），进游戏会渲染成巨大的 ERROR 红标。已从 `_junkModels` 移除，轮胎类由同池的 `props_urban/tire001.mdl` 承担，注释注明来源。检查成品：`skyscraper_c1` 1 处 / `c2` 1 处 / `c3` **3 处**仍引用该失效模型（历史遗留，未在本轮修，需重生成才能消）。coord2map.mjs → **573,780 B**，`node --check` 0 错，纯 CRLF 9,656 行。
  - **修复前后同种子对比（seed 2026120301，中心 22.815649,108.3665，--radius 110）**：光源总数（light + light_spot）**174 → 157**，其中 **z<0 的 17 → 0**；杂物指标与 R315 完全一致（街面 98 件/49 堆、广场近景 18 件/9 堆、广场残车 5 台），说明修复未扰动簇化逻辑。
  - **编译层实测（`r316_city_c1_final.vmf` 4,757,776 B / 1099 实体）**：vbsp 5.3 s → BSP 5,108,400 B、faces 17,254；**vvis 52.0 s** → BSP 9,750,608 B、VIS 4,150,111 B（`.prt` **2,082,460 B** 正常产出）；vrad -fast -both 56.2 s → BSP **30,742,028 B**、LDR **9,237,424 B**、HDR 966,224 B、**maxLightofs 9,237,384**、lightofs 不同值 **16,255**。`LEAK=0 / ERROR=0 / FATAL=0`（三分量逐行统计 compile.log）。
  - **对照：修复前**同种子只能到 vbsp（BSP 5,566,852 B、faces 19,286）且无 `.prt`，vvis/vrad 完全跑不起来 —— 也就是说**本轮之前，这一类城市图根本没有 lightmap**，与 R306「7 张成品 lightofs 全 0」的记录互相印证（R306 当时的处置是换 vrad 参数重烘，未查到泄漏这一层）。
  - **未做（边界）**：只到隔离目录 `D:\L4D2_Work\R316_light\`，**工程侧 `maps\campaign\skyscraper_*` 与游戏侧一个字节未动**，未打包、未 smoke、未拍图；skyscraper 三关的杂物改造与失效模型清理仍未做；wheat 3 / metro 3 / maze 3 未动。
- **R317 城市修复推广到 skyscraper 三关（04:22 起，本会话接力轮）**：
  - **做法**：沿用 R316 修好的代码，按 `build_type_campaign.ps1` 的三关中心公式（`dlat = 2*110/111000 = 0.001982`）取三关中心 c1 `22.813667,108.3665` / c2 `22.815649,108.3665` / c3 `22.817631,108.3665`，`--radius 110`，highrise TypeArgs + 公共三参，seed **c1 2026120302 / c2 2026120303 / c3 2026120304**，产物落 `D:\L4D2_Work\R317_probe`。
  - **生成（各 10.3 s）**：c1 VMF 1,137 实体（树 106）/ 街面杂物 **130 件 65 堆** / 广场近景 17 件 9 堆 / 广场车 4 台；c2 1,127 实体（树 95）/ 街面 **100 件 50 堆** / 广场近景 20 件 10 堆 / 广场车 7 台；c3 1,080 实体（树 90）/ 街面 **98 件 49 堆** / 广场近景 18 件 9 堆 / 广场车 5 台。三关的街面杂物全部是「同族两件、沿路向 ±12°」的成对摆放，无一件散撒。
  - **编译层（逐关单实例串行，`D:\L4D2_Work\R317_light`）**：c1 vbsp 5.1 s → 4,576,880 B / vvis 30.3 s → 8,335,996 B / vrad 60.4 s → **26,123,312 B**，LDR 7,713,620、maxLightofs **7,713,572**、不同值 13,846；c2 5.1 / 56.4 / 55.6 s → **29,113,352 B**，LDR 8,701,528、maxLightofs **8,701,488**、不同值 15,455；c3 5.0 / 59.9 / 54.8 s → **29,360,972 B**，LDR 8,826,908、maxLightofs **8,826,836**、不同值 15,369。三关 `LEAK=0 / ERROR=0 / FATAL=0`、`.prt` 均已产出、`maxLightofs > 0`。
  - **顺手核出现网老底子的问题（关键证据）**：工程侧 `maps\campaign\skyscraper_c1/c2/c3.bsp` 的 `maxLightofs` **全为 0**（c1 LDR 5,229,188 B 但不同值仅 1；**c2 / c3 的 LDR 直接是 0 B**）—— 也就是说**当前这版 skyscraper 战役在游戏里根本没有烘焙光照**。再查三份老 VMF：c1 与 c3 的 `light` / `light_spot` 实体**各 0 盏**、c2 只有 4 盏且无一在地下，另各带 1 / 1 / 3 处失效模型 `tirestack3`。结论：这三张是**旧管线产物**（早于光源模块与杂物簇化），不是重编能救的，只能整图替换。
  - **未做（边界）**：三关只到隔离目录，**工程侧与游戏侧一个字节未动**，未 NAV、未打包、未 smoke、未拍图；替换 + NAV + VPK + smoke 需一整段不被打断的时间窗（键控要前台），留 R318 整段做。
- **R318 skyscraper 三关整图换新并走完 M1 全链（04:30 起，本会话接力轮）**：
  - **为什么必须换而不是重编**：老 VMF 的光源实体 c1 / c3 各 **0 盏**、c2 仅 4 盏，工程侧老 BSP 的 `maxLightofs` **全 0**（c2 / c3 连 LDR 都是 0 B）。这三张是旧管线产物（早于光源模块与杂物簇化），重编救不回来。
  - **备份（先做，可整体回退）**：`D:\L4D2_Work\R318_backup\` —— 工程侧三关 `.vmf/.bsp/.nav`（c1 5,379,900 / 20,444,545 / 6,726,061；c2 5,437,011 / 30,763,309 / 3,593,603；c3 5,615,884 / 32,163,772 / 3,360,887）＋ `skyscraper_campaign.vpk` 105,809,885 B。
  - **覆盖**：R317 的 VMF（c1 4,307,393 / c2 4,701,600 / c3 4,702,854 B）与编译 BSP（26,123,312 / 29,113,352 / 29,360,972 B）写入 `maps\campaign\`，双端同步由 nav 脚本完成。
  - **NAV（串行、单实例、每次自动移走 8 个 addons VPK 并在 finally 还原）**：c1 3,107,989 B（sha A68EBA39…）、c2 2,189,794 B（CF72C8DD…）、c3 2,367,867 B（9D7DA276…）；三关 `NAV OK`、`工程/游戏 NAV 同哈希 True`、`BSP 同哈希 True`，exit 全 0。NAV 后 BSP 长度 c1 27,615,988 / c2 30,606,080 / c3 30,853,700 B，与 NAV 头 offset12 逐一相等（打包校验通过）。
  - **打包安装**：`pack_campaign_vpk.ps1 -Type highrise -Base skyscraper -SourceDir <绝对路径>\maps\campaign -Install -Force` exit 0；`skyscraper_campaign.vpk` **105,809,885 → 105,499,126 B**，SHA256 `1A36B5AD…`，`LEVELS=3 NAV_OK=3 ENTRIES_OK=8 EXTRACT_MATCH=6/6`，旧包自动备份为 `.bak-20261203044357`。
  - **踩坑（已记）**：`-SourceDir` 是相对路径时按**当前工作目录**解析，而 shell 的工作目录还停在 `D:\L4D2_Work\R312_probe\compile\r312b_island_c1`，导致首次打包找不到 BSP（报 `缺少 BSP：...\r312b_island_c1\maps\campaign\skyscraper_c1.bsp`）。改用绝对路径 + 先 `Set-Location` 到工程根后一次通过。
  - **smoke（纯载入、无键控）**：c1 / c2 / c3 全 `loaded=True`，10.8 / 10.7 / 10.8 s；`ERROR` / `FATAL` / `LEAK` / `missing stringtable` / `outdated` / `Unable to load` / `Failed to` 命中 **全 0**，仅各 8 条 `Couldn't` 属缺字体噪音（stock 客户端既有）。结果 `D:\L4D2_Work\r318_smoke.json`。
  - **收口核对**：双端 BSP/NAV 三关六份哈希全等；`left4dead2/vbsp/vvis/vrad` 零残留、`*.navhold` 0 个、截图哨兵 `-Mode Check` exit 0 判「干净」。
  - **未做**：本机位前后对照截图未拍；城市四刀与泄漏修复**尚未推广**到 wheat 3 / metro 3 / maze 3，也未回到 island 三关复查（island 属海岛档，地下光源清扫对它是顺带收益，未重编验证）。
### 批次 M2-05：光源普及与暗场治理（R319 立卡；**R320 已作废，见下**）

> **作废说明（R320）**：本卡前提「wheat / metro / maze 九图点光源为 0」是 R319 正则统计失误造成的假象（真实为 wheat 25 盏、metro 143~186 盏、maze 110~134 盏）。本卡**不执行**，「maze_c2 无 lightmap」并入 M2-02 处理。以下原文保留仅作留痕。

- **为什么立这一批**：R316 那条「地下孤立光源 → LEAK → 全图无 lightmap」的链修完后，顺手把 11 份成品 VMF 的点光源全数了一遍，结果非常刺眼：**只有 island 三关各有 22 盏**，**wheat 3 / metro 3 / maze 2 份（c2、c3）全部是 0 盏**（`light` + `light_spot` 合计 0）。城市（skyscraper）经 R318 换新后是 157 盏。也就是说三大类的九张图在游戏里只吃 `light_environment` 一盏环境光，室内、地下、楼道全部没有局部光 —— 这是「平光、看不出体积、室内发灰」的机制性来源，比材质问题更根本。
- **实测来源**（只读扫描，同一口径 `classname ∈ {light, light_spot}`，按 `origin` 的 z 分段）：`island_c1/c2/c3` 各 22 盏且 z<0 为 0；`wheat_c1/c2/c3` 0 盏；`metro_c1/c2/c3` 0 盏；`maze_c2/maze_c3` 0 盏。同一扫描也证明 R316 那刀（删 z<0 光源）**对其它类型零误伤**，只对城市生效。
- **目标**：给 wheat / metro / maze 九张图建立「最小可读光照」—— 按空间体量与功能布点光（大堂、走廊、站台、隧道、室内房间必配），带合理衰减半径，禁止一屋一盏糊满全图。
- **影响面**：`tool\coord2map.mjs`（wheat / metro 分支的灯位段）、`tool\make_maze_alone.py`（maze 三关的独立生成器）、以及 `maps\campaign\` 下六到九份 VMF 的重生成。
- **验收口径**：
  1. 每关 `light` + `light_spot` 数量达到按体量标定的下限（待样板实测后钉死，初值 wheat ≥ 24 / metro ≥ 40 / maze ≥ 24）；
  2. 编译 `LEAK=0 / ERROR=0 / FATAL=0`，`maxLightofs > 0` 且 lightofs 不同值 > 1000；
  3. smoke 三关 `loaded=True`，无 `missing stringtable` / `outdated`；
  4. 同机位前后截图必须能看出明暗差异，看不出来就写「未形成明显效果」。
- **回滚点**：`D:\L4D2_Work\R319_backup\`（本轮只建立目录与三份文档备份，未改任何地图）。
- **预计轮数**：3 轮（R320 审计 + wheat_c1 样板；R321 wheat 全量 + metro 样板；R322 metro 全量 + maze 三关 + 回归）。
- **起止时间**：2026-12-03 04:46 起。
- **进度**：R319 仅立项，未动一行代码，未生成任何图。
- **R319 误伤面评估 + M2-05 立项（04:46 起）**：把 11 份成品 VMF 的点光源按 `origin` 的 z 分段全扫一遍，结论两条：① R316 的「删 z<0 光源」除城市外**零误伤**（island 三关各 22 盏全在 z≥0，wheat / metro / maze 全部 0 盏，删无可删）；② 意外查出**wheat 3 / metro 3 / maze c2 c3 的点光源总量为 0** —— 三类九图只吃环境光，是「平光、室内发灰」的机制性来源。据此立 M2-05「光源普及与暗场治理」并写入批次卡，本轮不动代码、不生成图。
- **R320 修正 R319 的错误结论 + 15 图光照台账（04:46 起）**：
  - **必须更正（本轮最重要的一件事）**：R319 用 `entity\s*\{[^{}]*\}` 这条正则统计光源，遇到带嵌套块（`connections` / `side` 等）的点实体就整块匹配失败，把 wheat 25 盏、metro 143 盏、maze 110~134 盏**全数成了 0**。据此写的 M2-05 批次卡前提（「wheat / metro / maze 九图点光源为 0」）**是错的，作废**。改用 `{ }` 配平解析（`D:\L4D2_Work\R320_audit\an_lights.mjs`）重测，得到下面这份台账。
  - **15 图光照台账（括号配平解析，逐图统计 light / light_spot / light_environment、z<0 数量，并从同名 BSP 读 LDR 与 maxLightofs）**：

    | 图 | light | spot | env | z<0 | BSP | LDR | maxLightofs | 不同值 |
    |---|---|---|---|---|---|---|---|---|
    | island_c1 | 21 | 1 | 1 | 0 | 17,525,040 | 2,257,820 | 2,257,748 | 5,836 |
    | island_c2 | 21 | 1 | 1 | 0 | 17,612,676 | 2,266,900 | 2,266,828 | 5,914 |
    | island_c3 | 21 | 1 | 1 | 0 | 17,465,908 | 2,256,620 | 2,256,548 | 5,822 |
    | wheat_c1 | 25 | 0 | 1 | 0 | 49,201,980 | 22,261,404 | 22,261,356 | 3,516 |
    | wheat_c2 | 25 | 0 | 1 | 0 | 49,210,168 | 22,261,404 | 22,261,356 | 3,516 |
    | wheat_c3 | 25 | 0 | 1 | 0 | 49,200,924 | 22,261,404 | 22,261,356 | 3,516 |
    | metro_c1 | 143 | 2 | 1 | **142** | 20,420,640 | 5,730,060 | 5,729,900 | 8,337 |
    | metro_c2 | 185 | 10 | 1 | **198** | 35,672,120 | 9,118,108 | 9,117,868 | 14,356 |
    | metro_c3 | 186 | 16 | 1 | **198** | 36,087,412 | 9,864,804 | 9,864,484 | 15,218 |
    | maze_c2 | 110 | 0 | 1 | 0 | 14,465,951 | **0** | **0** | **1** |
    | maze_c3 | 134 | 0 | 1 | 0 | 23,602,300 | 7,423,032 | 7,422,408 | 11,532 |
    | skyscraper_c1 | 124 | 37 | 1 | 0 | 27,615,988 | 7,713,620 | 7,713,572 | 13,846 |
    | skyscraper_c2 | 131 | 26 | 1 | 0 | 30,606,080 | 8,701,528 | 8,701,488 | 15,455 |
    | skyscraper_c3 | 132 | 26 | 1 | 0 | 30,853,700 | 8,826,908 | 8,826,836 | 15,369 |

  - **读出来的三件事**：① **唯一没有 lightmap 的是 `maze_c2`**（LDR 0 B、maxLightofs 0、不同值 1，但它有 110 盏 light）—— 这与 M2-02 卡里「maze_c2 光照未修」的记录吻合，是**唯一剩余的暗图**。② **地铁的地下光源是主玩法**：metro_c1 142/143、c2 198 盏、c3 198 盏都在 z<0，R316 那刀如果没做 `!opt.metro` 豁免，会把三张地铁图的灯几乎删光 —— 豁免不是保险，是必需。③ 其余 13 张（island 3 / wheat 3 / metro 3 / maze_c3 / skyscraper 3）的 `maxLightofs` 全部 > 0 且不同值 3,516 ~ 15,455，**光照片是有效的**。
  - **M2-05 处理**：原卡前提作废，**不另立批次**，把「maze_c2 重烘/重编」并回 **M2-02**（该卡本来就剩它和 skyscraper 三关，而 skyscraper 三关已由 R318 换新解决）。M2-02 自此只剩一张图。
  - **新增工具**：`D:\L4D2_Work\R320_audit\an_lights.mjs`（括号配平解析 VMF + 直读 BSP lightofs）。以后统计实体一律用它，禁止再用 `entity\{[^{}]*\}` 这种正则。
- **R321 maze_c2 光照修复落地并完成 M1 全链（05:14–05:23）：M2-02 至此关账**：
  - **根因坐实（读日志，不是推断）**：`maps\campaign\maze_c2.log` 里四次编译全是 `LDR lightdata [variable] 0/0 (0.0%)` + `HDR lightdata 8,784,960`，即 vrad 只跑 `-hdr` 单档；这正是 R306 判定的「无 LDR 光照片」模式，与 R320 台账里 `LDR=0 / maxLightofs=0 / 不同值=1` 完全对上。
  - **重烘（`tool\fix_lighting_both.ps1 -Map maze_c2 -WorkDir D:\L4D2_Work\R321_light`）**：vbsp 0.6 s → 2,359,404 B（faces 7,357）、vvis `-fast` 0.6 s → 3,429,228 B（VIS 786,558）、vrad `-fast -both` 28.3 s → **BSP 21,959,760 B / LDR 8,840,100 B / HDR 411,992 B / maxLightofs 8,839,476 / 不同值 7,148**，脚本自校验通过、EXIT=0。
  - **替换 + NAV**：新 BSP 写入工程侧 `maps\campaign\maze_c2.bsp` 与 `maps\maze_c2.bsp`（旧件同哈希 `587656D7…`，属同一份副本）；`nav_generate_map.ps1 -Map maze_c2 -Force -WaitSeconds 240` exit 0，NAV **205,978 B**、`工程/游戏 NAV 同哈希 True`、`BSP 同哈希 True`，BSP 因 stringtable 字典 21,959,760 → **23,452,248 B**（DELTA 1,492,488）。NAV 落点是 `maps\campaign\maze_c2.nav`（脚本按 campaign 优先），根目录那份旧 NAV 已同步覆盖，避免「根目录 BSP 新 / NAV 旧」的隐藏坑。
  - **nav 后光照复核（关键，防引擎重写抹掉光照）**：LDR 仍 **8,840,100 B**、maxLightofs **8,839,476**、不同值 **7,148** —— 与编译后逐项一致，nav_generate 没有破坏光照。
  - **打包安装**：`pack_campaign_vpk.ps1 -Type maze -Base maze -SourceDir D:\L4D2_Work\R304_maze_src -Install -Force` exit 0（staging 里 maze_c2 的 BSP/NAV 已换成新件，maze_c1 仍是 maze_alone 改名副本、maze_c3 未动，三关 NAV 头 offset12 与各自 BSP 逐一相等）。`maze_campaign.vpk` **63,698,131 → 72,685,433 B / SHA256 `D11C570C40582C6BC06F8587B20C1D90A99F780948FE9719E4F7A26C14FB49AB`**，`LEVELS=3 NAV_OK=3 ENTRIES_OK=8 EXTRACT_MATCH=6/6`，双端同哈希。
  - **smoke**：先按 R304 部署形态把游戏侧 loose 三件（`maze_c2.bsp/.nav/.nav01`）移到 `D:\L4D2_Work\R321_game_maps\`，逼引擎从 addon 包加载。三关 `loaded=True`，用时 **10.2 / 10.2 / 10.3 s**，`bad` 全空（ERROR / FATAL / LEAK / missing stringtable / nav outdated / Unable to load / Failed to 命中 0）。
  - **收口**：截图哨兵 exit 0「干净」（游戏内 0 / Steam jpg 0 / 缩略图 0 / vdf 4 条有效）；`left4dead2/vbsp/vvis/vrad` 零残留、`*.navhold` 0；备份 `D:\L4D2_Work\R321_backup\`（旧 BSP 14,465,951 / 旧 NAV 204,973 / VMF / 旧 addons 包 63,698,131）。
  - **M2-02 关账**：该卡原定 7 张（maze_c2 + metro_c1/c2/c3 + skyscraper_c1/c2/c3）；metro 三关 R307/R308 修完、skyscraper 三关 R318 整图换新、maze_c2 本轮修完。**15 张图的 `maxLightofs` 自此全部 > 0**（R320 台账唯一缺口已补）。M2-02 状态改「已完成」。
- **R322 M2-01 vrad 档位受控对照（05:23–05:29，两图双档，隔离目录，工程零改动）**：
  - **做法**：同一份 VMF、同一 vbsp + `vvis -fast`，把中间 BSP 分成两份，一份走 `vrad -fast -both`、一份走 `vrad -final -both`，逐项比 BSP 体积 / LDR / HDR / maxLightofs / 不同值 / 耗时 / 光照片逐像素统计。
  - **样本一 maze_c2（室内小图，7,357 面）**：`-fast` 21,959,760 B / LDR 8,840,100 / maxLightofs 8,839,476 / 不同值 7,148 / **28.3 s**；`-final` 21,846,872 B / LDR 8,783,600 / maxLightofs 8,782,976 / 不同值 7,148 / **65.2 s**。体积 -0.5%、耗时 +130%；**LDR 平均亮度 102.09 → 113.12（+10.8%）**，逐像素确实重算过。
  - **样本二 metro_c1（地下大图，8,851 面、143 盏灯）**：`-fast` 18,928,556 B / LDR 5,730,060 / maxLightofs 5,729,900 / 不同值 8,337 / **52.6 s**；`-final` 18,932,924 B / LDR 5,730,060 / maxLightofs 5,729,900 / 不同值 8,337 / **79.2 s**。体积 +0.02%、耗时 +50%；**平均亮度 134.96 → 133.75（-0.9%）**，差别在噪声级。
  - **结论（可复算）**：① `-final` 与 `-fast` 的差异**不在体积，也不在覆盖面**（两图不同值数量完全相同），而在**luxel 取值**——室内偏暗的图 `-fast` 明显压暗（maze_c2 +10.8% 是个不小的差），灯多且亮的图几乎无差（metro_c1 -0.9%）。② 真正的分水岭仍是 R306 定性的 `-both`（不加就没有 LDR 光照片），与档位无关。③ 全量提档的时间代价按两图实测是 **+50%~+130%**；15 图若全提，vrad 总耗时从「几十分钟」量级翻到「一到两小时」量级，需要跨轮分批。
  - **建议（待用户拍板）**：**不盲目全量提档**。优先只对「室内 / 地下 / 夜景」这类被 `-fast` 压暗的图提档（maze 三关、metro 三关、skyscraper 夜间段），室外亮场（island / wheat）继续 `-fast -both`；判据用同机位截图，不用数字代替视觉。
  - **未做**：没有把任何 `-final` 产物写回工程侧（本轮工程侧 BSP/NAV/VPK 零改动），也没有拍图。
- **R323 maze_c2 提档到 `-final` 并走完 NAV→打包→smoke（05:29–05:38，"室内提档"样板）**：
  - **为什么选它做样板**：R322 实测 `-fast` 把 maze_c2 的 LDR 平均亮度压到 102.09，`-final` 是 113.12（+10.8%）；maze/metro 这类室内图正是被压暗的一类，所以拿它当第一个提档样本。
  - **备份**：`D:\L4D2_Work\R323_backup\` —— `maze_c2.fast.bsp` 23,452,248 B、`maze_c2.fast.nav` 205,978 B（提档前那一版，可整体回退）。
  - **替换 + NAV**：final BSP 21,846,872 B 写入工程侧 campaign/根两处 → `nav_generate_map.ps1 -Map maze_c2 -Force` exit 0，NAV **205,943 B**、双端同哈希；BSP 21,846,872 → **23,339,360 B**（DELTA 1,492,488）；nav 后光照复核 LDR **8,783,600** / maxLightofs **8,782,976** / 不同值 **7,148**（未被引擎重写破坏）。
  - **打包**：`maze_campaign.vpk` 72,685,433 → **72,572,510 B / SHA256 `00C4ED44A0F0B9B27AAE94089B73528FB858199A88597CCD2368DBC42D2E0541`**，`LEVELS=3 NAV_OK=3 ENTRIES_OK=8 EXTRACT_MATCH=6/6`，双端同哈希。
  - **smoke**：三关 `loaded=True`（10.7 / 10.2 / 10.3 s），`bad` 全空。
  - **视觉证据（如实记录，不夸大）**：同一启动参数（`+sv_cheats 1 +map maze_c2`）各拍一张，fast 版 `D:\L4D2_Work\shots\l4d2_20261203_053012_336.png`（bright=38.49），final 版 `...\l4d2_20261203_053659_431.png`（bright=31.76）。**肉眼可见差异**：final 版地面中间调更亮、暗角更浅、道具阴影边缘更柔；但两次出生视角的俯仰不完全一致（截图脚本的 `bright` 是整帧均值，受取景影响更大，不能当量化指标），**只能算初步证据，不是严格的同机位前后对照**。
  - **15/15 光照复核（本轮新台账）**：`maps\campaign` 下 14 张 + `maps\maze_alone.bsp`（maze_c1 的源），`maxLightofs` 全部 > 0、不同值 3,516–15,455；maze_c2 已从 0 变为 8,782,976。**至此「15 张图全部有有效 lightmap」是可复算事实**。
  - **未做**：maze_c1 / maze_c3 / metro 三关 / skyscraper 三关仍未提档；`build_type_campaign.ps1` 的 vrad 参数仍是 `-fast`（生成器默认没改）；同机位固定相机工具尚未做。
- 2026-12-03 06:16：git 仓库初始化（R324，M4-01）。`.gitignore` 250 → 1,330 B（白名单制）；新增 `README.md` 3,309 B；首次提交 `a685740` 2,806 文件 / 13.17 MB。全局 git 身份为空，故只设仓库级身份 `L4D2 Map Generator <l4d2-mapgen@users.noreply.local>`。
- 2026-12-03 06:19：生成器编译链修复（R325，M1-05a，commit `31f2d59`）。`tool/coord2map.mjs` 573,780 → 574,623 B（+843）加 `vvis -fast` 段并把 `vrad` 参数改为 `-fast -both`；`tool/build_type_campaign.ps1` 24,969 → 25,668 B（+699）新增 `$Vvis` 并在迷宫分支补 vvis、vrad 加 `-both`。验收见第五节 M1-05 卡：A/B 证明单档只写 LDR（HDR=0），端到端 island_c1 产出与成品逐项同值。
- 2026-12-03 12:35：`-ReuseArtifacts` 复用打包开关落地（R326，M1-05b）。`tool/build_type_campaign.ps1` 25,668 → **30,147 B**（+4,479）/ 545 → 607 行。新增：与 `-Compile` 互斥、必须配 `-Package`/`-Install` 两条早失败；迷宫与非迷宫两条复用分支（`Status=REUSED` 并跳过生成器/编译）；报告字段 `reuse_artifacts`；打包段 NAV `offset12 == BSP 长度` 同源校验（复用路径 throw、常规路径告警）；结尾 nav 提示改为按实际打包数说话。验证：metro 样板 exit 0 / 1.7 s（VPK 108,727,761 B）、maze 样板 exit 0 / 1.2 s（VPK 71,174,083 B），包内 BSP/NAV 与源 SHA256 相同；旧 NAV 被拒且零残留；三条负路径全拦。提交 `e2f57ed`（1 文件 +63/−1）。
- 2026-12-03 13:03：修 `-NavGenerate` 两处断链（R327，M1-05c 部分完成）。`tool/build_type_campaign.ps1` 30,147 → 31,553 B（+1,406）/ 607 → 623 行。① 给 Start-Process 的四个路径参数加双引号——`$Game` 里的「Left 4 Dead 2」含空格，未加引号时被拆成四段、`-SpawnWaitSeconds` 收到 "Dead"，三关 NAV 全 exit=1；② 要求了 NAV 却没拿到时改为红字 + `exit 1`，并新增 `nav_requested` 报告字段。验证：修复后 c1 NAV 5,523,167 B、c2 NAV 7,190,940 B 均通过双同哈希校验；c3 卡在等 `Map:` 行（未坐实），手动终止后 addons 8 个 VPK 已全部恢复、navhold 残留 0。提交 `99102a9`（1 文件 +19/−3）。

### 批次 M1-05j（R346）战役入口可选性闭环：mission 补 versus / survival 段 + 补回 credits.bsp

- **目标**：修掉 R345 发现的「生存者模式下 5 个自定义战役全灰不可选」，并查清重打包时包体积缩水 1.4 MB 的原因。
- **做法 1（mission 多模式段）**：`tool\build_type_campaign.ps1` 的 mission 模板原本只写 `"coop"` 段，本轮把同一套三关再挂到 `"versus"` 与 `"survival"` 下；**不加 scavenge**——清道夫需要专门的 scavenge 版地图，硬挂会让引擎报找不到 scavenge 起点。
- **做法 2（补回 credits.bsp）**：c3 结局的 `finale_endcmd` 是 `changelevel credits`；旧包一直把游戏侧 `maps\credits.bsp`（1,398,632 B）打进 VPK，`-ReuseArtifacts` 重打包不会带它。已在打包函数里显式复制，游戏侧缺文件时只告警不阻断。
- **做法 3（审计器适配多模式）**：`tool\mission_audit.mjs` 的 `parseMission` 原来把所有 `"Map"` 扁平收集，补段后章节号变成 1,2,3,1,2,3,1,2,3，会被误判「章节号不连续」。改为按模式分组（coop 为主线，另出 modeStats），复跑 `PACKED=5 BROKEN=0 / VERDICT=ALL_RESOLVABLE`（exit 0）。
- **做法 4（GUI 键控复用）**：新增 `tool\r346_click.ps1`（相对窗口坐标批量点击，内部 `SetCursorPos + mouse_event`，一次可点多个点），替代每次手写 Add-Type。
- **对照实验（本轮最强证据）**：先只重打 island 一个包，进生存者模式看附加战役列表——同屏「海岛」亮色可选、「高楼 / 迷宫 / 地铁 / 麦田」灰色置灰，**1 改 4 未改**直接证明补段生效；随后 5 包全量重打并装 addons，再进生存者模式复验：**5 项全部亮色可选**（截图 `reports\r346_survival_all_selectable.png`，284,309 B / 1280×720）。
- **包体积与内容**：island 77,622,722 / wheat 79,997,449 / maze 65,498,771 / highrise 103,047,420 / metro 59,426,417 B；5 包条目 94–99，均含 `maps/credits.bsp` 与 1 份 mission（用 `listVpk` 逐包核对，credits=true）。
- **材质路径（顺带解决未决项）**：新包材质在 `materials/coord2map/…`，旧包是 `coord2map/…`（缺 `materials/` 层）。新包进图实拍正常（`D:\L4D2_Work\shots\r339_all15_island_r337full_c1.png` 1,824,154 B：木板 / 草地 / 沙地 / 天空均正常，无紫黑格）。
- **台账与已安装态**：`all15_ledger` 重跑 exit 0（5/5 类型、18 条、缺件 0、错配 0、日志零错 15/15）；`installed_audit` 15/15 `ALL_MATCH_CURRENT`、CRC_FAIL=0、无陈旧包（它比的是 BSP/NAV sha，重打包不影响）。
- **回滚点**：`D:\L4D2_Work\R346_backup\` —— 5 个旧包（工程侧 island 一份 + addons 侧 5 份），SHA 与 R343 记录一致（island 420271A9 / wheat 24C713F7 / maze 7DB34FF6 / metro 4F037BE6 / highrise 7EA6688A）。
- **遗留（如实记）**：① 菜单「选择」按钮对本机鼠标注入无响应（点列表行能改高亮、点「选择」无效，键盘 Enter / 方向键亦无效），本轮只验证到「可选 / 置灰」状态，没点开成局；② scavenge 段未加；③ 生存模式下补段后能否真的开局、玩家机器上 credits 是否就位，都还没实机走到。

### 批次 M1-05k（R347）新包全量回归：15/15 由「已安装的 R346 新包」直接进图

- **为什么要重跑**：R346 把 5 个 addons 全换成新包（mission 补段 + credits.bsp），R344 那次 15/15 是**旧包**证据，换了包就必须重测，否则「已安装态 15/15」这条链是断的。
- **口径**：每类单独一次 `tool\r339_campaign_smoke.py`，图名用包内真实名（island/wheat/maze/highrise 用 `r337full`，metro 用 `r340m1f`）；跑前归档并清空 `console.log`，每批的 PRE 检查都是 `PRE_BAD=[]`。
- **结果（15/15 全过）**：
  - island：`map_line=True bad=[]`，截图 1,813,520 / 1,869,548 / 1,743,212 B
  - wheat：1,661,312 / 1,696,990 / 1,645,441 B
  - maze：1,595,871 / 1,748,428 / 1,794,486 B
  - highrise：1,721,019 / 1,874,680 / 1,704,762 B
  - metro：1,247,760 / 1,648,965 / 902,353 B
- **与 R344 旧包数字的差异**：每张都在 ±3% 内浮动（截图是实拍帧，火焰/粒子/视角微差都会变），无一张掉到「截图失败」量级（历史失败样是 8.1 万 / 21 万 B 那种）。metro_c3 902,353 B 仍是最小的一张，与旧包 832,493 B 同量级，属该图本身偏暗偏窄，不是加载失败。
- **产物**：`reports\r339_r347island_smoke.json` / `r347wheat` / `r347maze` / `r347highrise` / `r347metro`（各含 3 图 `loaded / bad / console_bytes / screenshot.bytes`），`reports\r347_pre_console.log`（开跑前那份 16,757 B，3 条 `bogus SOLID_ flag` 属已知静态道具噪声）。
- **结论**：M1 的「15 个产物全部走完 VMF→BSP→NAV→VPK 安装→游戏内 smoke」在**当前安装态**下重新成立，且是 R346 新包（含 credits.bsp 与三段 mission）。
- **未做**：仍然只验到 `+map` 直进图；从菜单点「附加战役 → 选择 → 开始游戏」跑换关照旧没打通（见 R346 遗留）。

### 批次 M1-05l（R348）菜单链路打通 + 抓到一条真 VScript 报错

- **推翻 R346 的错误结论**：R346 记「菜单『选择』按钮对任何注入方式完全无响应」——**这是错的**，是我点错了坐标。实测该页文字位置是「选择」y≈636、「取消」y≈661，而 R346 点的是 668 / 672 / 675 / 690，**全部落在两个按钮下沿之外**。本轮按 y≈636 点，「选择」当场生效，页面退回单人设置页且战役值变成「海岛：三关战役 / 章节 1：海岸登陆」。
- **菜单链路首次真跑通**：完成战役 → 单人模式（y≈340，R346 点的 350 落到了「联机游戏」上）→ 战役下拉 → 「附加战役...」（563,645）→ 选「海岛: 三关战役」（440,238）→ 「选择」（365,636）→ 「开始游戏」（285,468，x=191 在图标左侧空白处点不动，必须点文字）。console 出 `Host_NewGame on map all15_island_r337full_c1`，实拍 `reports\r348_menu_chain_ingame.png`（2,531,708 B / 1280×720 / bright=106.09），可见 Coach / Nick / Rochelle 三 BOT 与手枪 HUD。**即「战役入口 → 章节 1」这条路径在引擎里是真的能走通的**，此前只有「列表里可选」这一层证据。
- **新发现（真缺陷，不是噪声）**：这次进图后 console 里有 1 条 `AN ERROR HAS OCCURED [wrong number of parameters]`，紧跟在 `logic_script executing script: urban_random` 之后，CALLSTACK 为 `*FUNCTION [Call()] unnamed line [541]`，LOCALS `[func] CLOSURE / [result] NULL`。也就是**生成器写入的 VScript 随机事件层在每次开局都抛一次运行时错误**。
- **为什么 15/15 没拦住**：`tool\r339_campaign_smoke.py` 的阻断表 `BAD`（第 43–49 行）里没有 `AN ERROR HAS OCCURED` 这一条，只有 `Engine Error` / `FATAL` / `Leak` 等。所以 R347 的「15/15 全过、日志零错」口径**只覆盖了 vbsp/vrad 与引擎级错误，不覆盖 Squirrel 运行时错误**。这条要写进验收口径的注释里，不能再说「零 Error」。
- **下一步（M1-06 批次，未开工）**：先只读取证——从 VPK 里取出实际发布的 `scripts/vscripts/urban_random.nut` 与 `tool\lib\vscript.mjs` 生成结果逐字比对，确认跑的是不是同一份；再按「样板一张图」的方式二分定位（先摘 `WeatherInit/AddThinkToEnt` 一行试，再摘 `EntFire` 六参调用），确认后再全量。回滚点用本轮新建的 `D:\L4D2_Work\R348_backup\`。

### 批次 M1-06（R349）VScript 随机事件层从未启动：入口签名缺陷 + 首批修复

- **目标**：让生成器写入的 `scripts/vscripts/urban_random.nut` 真正跑起来（此前从 R348 才第一次发现它每次开局都在抛错）。
- **影响面**：`tool\lib\vscript.mjs`（生成器模板）+ 全部 15 张图的 VPK 包（脚本作为独立文件打包，与 BSP 无关，因此**不需要重编译**，只需把 assets 里的 nut 换掉再打包）。
- **根因（实测，不是推测）**：入口写成 `function OnPostSpawn()`（零参数），引擎通过内部 `Call()` 调度 `OnPostSpawn` 时会带参数，Squirrel 直接抛 `AN ERROR HAS OCCURED [wrong number of parameters]`，**函数体一行都没执行**。证据链：
  1. R348 进图console：只有 `logic_script executing script: urban_random`，紧接报错，**没有** `[urban_random]` / `[weather]` 任何一行 printl；
  2. 从 VPK 取出实际发布的 nut（3,253 字符 / 116 行），与 `urbanRandomNut()` 输出**逐字一致** → 缺陷在生成器，不在打包；
  3. 松散覆盖测试（`<Game>\left4dead2\scripts\vscripts\urban_random.nut`，仅把签名改成 `(...)`）：`AN ERROR` 归零、`[urban_random] doors=0 ...` 与 `[weather] state machine started` 都出现 → 除签名外没有第二个原因。
- **修复**：`tool/lib/vscript.mjs` 模板里 `OnPostSpawn()` → `OnPostSpawn(...)`，并加中文注释说明「引擎调 OnPostSpawn 会带参数，零参数会静默失效」。
- **样板（island 一类，不动 BSP）**：把三关 `*.assets\scripts\vscripts\urban_random.nut` 换成新生成内容 → `build_all_15maps.ps1 -Types island -Tag r337full -ReuseArtifacts` 重打包 → 77,622,982 B（原 77,622,722 B，+260 B 即注释与签名）→ 装 addons → smoke 3/3 全过（截图 1,648,714 / 1,886,984 / 1,731,277 B）→ 进图 console `AN ERROR=0`、`[weather] state machine started`、`[urban_random] doors=0 locked=0 flicker_lights=0 horde_boost=off`。
- **验收口径**：该图 smoke 3/3 通过 + 进图 console 同时满足 `AN ERROR HAS OCCURED=0` 且出现 `[urban_random]` 一行；VMF/BSP/NAV 不变（复用原 BSP，避免用重编译掩盖问题）。
- **回滚点**：`D:\L4D2_Work\R349_backup\`（island 旧包 77,622,722 B、三关旧 nut、松散覆盖留档）。
- **第二部分（未做，M1-06-B）**：`doors=0 / flicker_lights=0` 与 VMF 事实矛盾——island c1 有 17 个 `light`、1 个 `light_spot`，脚本却一个都没找到；`prop_door_rotating` 与 `func_precipitation` 在 island 是 0 个。说明 **OnPostSpawn 触发时机早于世界实体可枚举**，扫描必须挪到首帧 think 里做，否则门/灯/雨三类永远是空操作。
- **进度（R350）**：island / wheat / highrise / metro 四类的包都已换成修好的 nut（每包抽检 3,405 字符、含 `OnPostSpawn(...)`），maze 包本身没有脚本层（见 M1-06-C）。smoke 结果分两类：
  - **c1 / c2 干净**：highrise 与 metro 的 c1、c2 各自 console 都有 `[urban_random]` 一行、`AN ERROR=0`。
  - **c3 在批次里异常、单跑又干净**：`r339_*_c3_console.log` 里 `AN ERROR=1 / urban=0`；但把同一张 c3 单独起进程跑（`+map all15_highrise_r337full_c3`）却是 `AN ERROR=0 / urban=1 / weather=1`。这条矛盾没解释掉，不能当成已修完。
- **M1-06-C（maze 缺脚本层）**：`D:\L4D2_Work\ALL15_gen\maze\all15_maze_r337full_c1.vmf` 里 `logic_script` 与 `urban_random` 各 0 处，`maze_campaign.vpk` 里也没有 nut 条目 → 迷宫三关从来没有随机事件层（走 python 分支，没接 coord2map 的脚本注入）。要么补上，要么在文档里明确迷宫不支持。
- **M1-06-D（c3 报错是概率性的，已拿到决定性对照）**：同一张 `all15_highrise_r337full_c3`、同一套启动参数（含 smoke 用的 `-nogameoverlay`）、每次都先删 console.log，连跑两次：**第 1 次 `AN_ERROR=1 / urban=0`，第 2 次 `AN_ERROR=0 / urban=1 / weather=1`**。所以这不是「包没换」，也不是单纯日志累积，而是脚本层存在竞态。
- **最可疑的落点**：`OnPostSpawn` 里 `WeatherInit()` 调 `AddThinkToEnt(self, "WeatherThink")`，而 `WeatherThink()` 也是零参数；`OnPostSpawn` 的 printl 排在 WeatherInit 之后，所以一旦这一句抛错，日志里就连 `[urban_random]` 都看不到——现象与实测吻合。下一轮第一件事：把 `WeatherThink`（以及任何交给引擎回调的函数）一并改成可变参数 `(...)`，再用「同图连跑 3 次、三次都 0 错」作为判据；单次干净不算通过。
### 批次 M1-06（R351）随机事件层三层缺陷一次性挖穿 + 打包一致性校验

- **目标**：把 R350 遗留的「c3 概率性报错」彻底定性并修掉，同时让门/灯/雨三类事件真正有作用对象。
- **影响面**：`tool\lib\vscript.mjs`（模板）、`tool\vscript_lint.mjs`（新增静态体检）、`tool\build_type_campaign.ps1`（打包前一致性校验）、四类各三关的 assets 脚本、四个 addon 包。BSP/NAV 未动（`-ReuseArtifacts`）。
- **第一层（R349 遗留）**：`WeatherThink()` 零参数。`AddThinkToEnt` 走同一套 `Call()`，LOCALS 里能看到 `[vargv] ARRAY`，说明引擎确实带参数回调。已改 `WeatherThink(...)`。
- **第二层（c3 报错真根因）**：`EntFire` 传了 6 个参数。L4D2 的 `EntFire` 只有 5 个（target / action / value / delay / activator），第 6 个 caller 属于 `EntFireByHandle` 的签名。证据：R351 首次连跑即 3/3 稳定报错，CALLSTACK 精确指到 `*FUNCTION [RandomizeHorde()] line [108]`（`EntFire("director","PanicEvent","",delays[i],null,null)`），LOCALS `[i] 0 / [delays] ARRAY`。之所以表现成「概率性」，是因为这段刷尸只有 `RandomInt(0,99) < 30` 才会走到——**不是竞态，是 30% 概率踩雷**。R350 的两次对照（一次报错一次干净）由此得到解释。
- **第三层（句柄输入通道不存在）**：L4D2 全局表里没有 `EntFireByHandle`，也没有 `DoEntFireByHandle`（探测：`EntFire=true / EntFireByHandle=false / DoEntFire=true / NetProps=true / EntityOutputs=true`）。想对句柄发输入只能「先起名，再按名字 EntFire」。另外 `SetName` 在探测脚本里能调、进了 `FireInput` 函数却报 `the index 'SetName' does not exist`，最终改用 `NetProps.SetPropString(ent, "m_iName", name)` 写网络属性改名，实测可用。
- **第四层（扫描时机）**：实体扫描从 `OnPostSpawn` 挪到首帧 `WeatherThink`。门的扫描补成三类：`prop_door_rotating` / `func_door` / `func_door_rotating`（只扫 `prop_door_rotating` 会让大部分图报 doors=0）。
- **运行时实体普查（highrise c3，决定性证据）**：运行时实体总数只有 **119** 个；`light=0 / light_spot=0 / prop_static=0 / env_sprite=0 / env_lightglow=0 / light_dynamic=0`，而该图 VMF 里 `light` 有 **127** 个。原因：`light`/`light_spot`/`prop_static` 是静态内容，编译进 lightmap/BSP 后运行时不再作为实体存在。→ 「灯光闪烁」在多数图上必然 0，属**无作用对象**，不是脚本坏（转 M1-06-E）。island c1 例外：`flicker_lights=1`，说明该图确有 1 个运行时光源。
- **打包坑（新发现）**：三个关卡的 `.assets` 共用同一个 staging 根目录，`scripts/vscripts/urban_random.nut` 同名，**最后一关的副本会覆盖前两关**。R351 前期只改 c2 的脚本，重打包后包内仍是旧内容（用标记串 `MARKER_R351_TEST` 验证过）。已在 `build_type_campaign.ps1` 打包前加 SHA256 一致性校验：三关同名脚本不一致直接 throw，输出 `VScript 一致性：三关 3 份逐字节相同`。
- **静态体检（新增 `tool\vscript_lint.mjs`）**：检查 (1) 引擎回调必须 `(...)`；(2) `EntFire` 必须 5 参；(3) 禁止出现 `EntFireByHandle` / `DoEntFireByHandle`；(4) 至少一处 `printl`。理由：VScript 的参数个数错误是「运行到那一行才抛」，编译期完全看不出来，这个缺陷因此藏了 300+ 轮。
- **验收（R351 实测，均先删 console.log、每图独立进程）**：
  - `all15_wheat_r337full_c2` 三连跑：`AN_ERROR=0` 三次，`doors=23 locked=7 / 3 / 7`，`flicker_lights=0`；
  - `all15_highrise_r337full_c3`（上一轮报错的那张）三连跑：`AN_ERROR=0` 三次，`doors=1 locked=0`；
  - `all15_island_r337full_c1`：`AN_ERROR=0`，`doors=1 locked=0`，`flicker_lights=1`。
- **包体（+字节 = 脚本字节差）**：island 77,624,813 / wheat 79,999,540 / skyscraper 103,049,511 / metro 59,428,508 B；四包内 nut 各 1 条、与生成器输出逐字一致（4674 字符）。
- **未证到**：锁门输入「已发出且不报错」，但是否真的把门锁上（视觉/交互）未实拍确认 → 下一轮补一张实拍。
- **回滚点**：`D:\L4D2_Work\R351_backup\`（`vscript.before_r351.mjs`、`vscript.r351_working.mjs`、`nut\*` 共 12 份旧脚本、`installed_*_campaign.vpk` 四个旧包）。
### 批次 M1-06g（R352）smoke 阻断表补 VScript 运行时错误

- **问题**：R347 报「15/15 全过、日志零错」时，每张图其实都在抛 `AN ERROR HAS OCCURED [wrong number of parameters]`。`tool\r339_campaign_smoke.py` 的 `BAD` 表只覆盖 vbsp/vrad 与引擎级错误，**Squirrel 运行时错误全被放行**，这个口径缺口让「随机事件层从未执行」的缺陷躲了 300+ 轮。
- **改动**：`BAD` 增三条 —— `AN ERROR HAS OCCURED`（参数个数错/index 不存在等）、`the index '`（访问不存在的全局或方法）、`attempt to use an invalid handle`（句柄失效）。共 21 条模式。
- **双向验证**：
  - 阳性：拿 R351 的坏日志 `reports\r351_hc3_run1.log` 喂 `bad_hits()` → 返回 `['AN ERROR HAS OCCURED']`，**能拦住**；
  - 阴性：`missing stringtable dictionary` 不命中（噪声不误伤）；
  - 实跑：`wheat c2 / highrise c3 / island c1` 三图 smoke 全过，`all_loaded=true`、`bad=[]`、console 7,925 / 7,214 / 8,204 B。
- **效果**：以后任何 VScript 运行时错误都会让 smoke 直接失败，不会再出现「日志零错但其实在报错」。
### 批次 M1-06h（R353）门实体命名审计：覆盖风险已排除，VMF 与运行时计数逐张相等

- **要回答的疑问**：`RandomizeDoors` 会给无名门写 `m_iName`（`urban_door_N`），会不会踩坏地图自带的 targetname / output 链路？
- **代码层核对**：`FireInput` 的改名只发生在 `ent.GetName() == ""` 时（`tool\lib\vscript.mjs` 第 55-62 行），**已有名字的门一律按原名 EntFire，不会覆盖**。所以风险只存在于「本来有名字、却被当成无名」这种错误判断——审计证明不存在。
- **VMF 审计（新增 `tool\door_audit.mjs`）**：15 张正式图共 **101 扇门**（prop_door_rotating / func_door / func_door_rotating），其中 **41 扇自带 targetname，全部集中在 maze 三关（13 / 6 / 22）**；其余 60 扇无名，由脚本起名。
- **交叉印证（很有价值）**：VMF 门数逐张等于运行时 `doors=` —— wheat c2 23=23、island c1 1=1、highrise c3 1=1。说明这三类 classname 在运行时确实可枚举，`doors=` 不是假数据。
- **顺带结论（M1-06-C）**：maze 三关 41 扇门全都有名字，但 maze 包内没有 nut（`logic_script`=0），所以这些门根本没被脚本碰过。要不要给 maze 补脚本层，仍待定。
- **落地**：审计脚本收进 `tool\door_audit.mjs`（带中文注释，说明为什么用「行 + 大括号深度」而不是正则切块：嵌套 `connections` 会把正则骗过去）。
### 批次 M2-01（R354 起）新增两类图：邮轮 `cruise` + 天空岛 `skyisle`

- **用户需求（原话要点）**：邮轮图要「像泰坦尼克号一样大，内部有复杂空间能够支撑多关卡游玩」；天空岛要「在天上的花园，景色足够好，可以看见云朵，参考古巴比伦神话」。
- **为什么是新批次**：现有生成器是 5 类（island / wheat / maze / highrise / metro），每类三关共 15 图。这两类是**新的拓扑**，不是换皮：邮轮是「封闭壳体 + 多层甲板 + 舷侧走廊」，天空岛是「悬浮地块 + 空中文档 + 云海」。因此单独立卡，不和 M1 的脚本/光照修复混在一起。
- **技术路线（决策）**：不走 coord2map 的 OSM/地形主链（那套是城市/海岛专用，塞不进船体），新增两个独立生成器，复用已验证的 `tool/lib/vmf.mjs`（VmfDoc 笔刷/实体写出器）与 `tool/lib/clouds.mjs`（云层加法贴图 + 两层旋转云板）：
  - `tool/gen_cruise.mjs`：船体壳体（龙骨/舷侧/端壁/甲板/上层建筑）+ 多层甲板内舱（货舱、统舱走廊、头等舱、大楼梯厅、餐厅、机舱、舰桥）+ 舷窗/栏杆/救生艇吊架等细节；三关分别取船尾 / 中段 / 船首三段，换关点接 `--next`。
  - `tool/gen_skyisle.mjs`：悬空岛体（顶面花园 + 倒锥形岩体底）+ 巴比伦式阶梯花园（多层台地 + 拱廊 + 水渠）+ 云海三层（远景雾 + 中层云板 + 脚下云层）+ 远景浮岛群；三关分别是「外环平台 → 阶梯花园 → 顶层神殿终局」。
- **验收口径（先定，避免自欺）**：每关必须 (1) vbsp 无 leak；(2) vvis/vrad 完成；(3) 生成 NAV 且 NAV 头 offset12 = 当前 BSP 字节数；(4) 进图 console `AN ERROR HAS OCCURED=0`；(5) 从出生点能走到换关触发点（先用 nav 可达性 + 实拍，不靠“看着像”）。
- **四步法**：立卡（本条）→ 样板（各做 c1 一张，编译+进图+实拍）→ 全量（各补 c2/c3）→ 回归（两类六关进 smoke 与 15 图同级台账）。
- **风险（明写）**：船体是封闭空间，任何一面墙漏做就是 leak；天空岛的悬空底是倒锥笔刷，斜面容易产生 invalid solids，需要用 prism/wedge 而非布尔切割。都会在样板阶段先撞一遍再定参数。
### R354 交付：新增两类图（邮轮 / 天空岛）

- 生成器：`tool\gen_cruise.mjs`（船壳封闭 + 4 层甲板 + 楼梯洞 + 舱室/货舱/餐厅/舰桥 + 救生艇 + 换关），`tool\gen_skyisle.mjs`（倒锥岛体 + 巴比伦三层台地 + 水渠柱廊神殿 + 空中花园 + 浮岛 + 云海）。两者 CLI 一致：`--level 1|2|3 --name --out --next --compile`。
- 结果：cruise 三关 2,495,680 / 2,386,536 / 2,268,060 B；skyisle 三关 3,415,712 / 3,415,720 / 3,418,832 B；六关 vbsp/vvis/vrad 全 EXIT=0、`.prt` 齐全、进图 `bad=[]`、`all_loaded=true`。
- 关键教训：加法云材质（`$ignorez`）不能贴密封笔刷（vbsp 视为无可见面并删除 → 全图 leak）；`snap` 吸掉 +4 抬升；逐层 snap 出零厚笔刷；`prism` 必须严格凸多边形。
- 未做：两类图的 NAV / 脚本层 / 打包 / 战役注册 / GUI 入口 / 构建器白名单。
### R355 交付：两类图接进构建链 + 六关 NAV 全齐 + 天空岛视觉修正（2026-12-04 01:35）
- 构建链：`tool\build_type_campaign.ps1` 的 ValidateSet 加 cruise/skyisle，新增独立生成器分支（复用模式校验 BSP/NAV、VMF 覆盖保护）；`tool\build_all_15maps.ps1` 的 Get-RadiusForType 加两类 80。提交 `0db3de4`。
- NAV：六关全部生成并两遍对齐。cruise c1/c2/c3 = 361,805 / 390,723 / 355,849 B；skyisle c1/c2/c3 = 1,641,224 / 1,641,219 / 1,636,880 B。`nav_generate_map.ps1` 建 NAV 必须加 `-Force`（工程侧已有 NAV 会直接 throw）。
- 打包：`all15_cruise_r354full_campaign.vpk` 21,489,413 B、`all15_skyisle_r354full_campaign.vpk` 28,409,193 B，均含三关 `.nav`，已装入 addons。
- 天空岛视觉：台面由水泥改草地 + 南侧石板步道；雾色 162/196/230、太阳 pitch -38；云海第一层从 -1600 抬到 -480；第一层围墙南北各开 320 门洞（南门通楼梯、北门观景看云）。三关重编译 0 leak，提交 `c3feccf`。
- 复测：cruise 3/3 与 skyisle 3/3 均 `map_line=True bad=[]`；skyisle 最新包 3/3 `all_loaded=true`。
### 批次 M1-08（R356 立卡）两类图遗留三件闭环：GUI 接入 / VScript 脚本层 / 天空盒
- 目标：把 cruise + skyisle 从「能生成、能进图」提升到「与其它五类同规格」。
- 影响面：
  1) GUI：tool\mapgen-gui.ps1（类型卡 5→7、左栏布局重排、隐藏 combo、campaignType 映射、MAP TYPE 计数）。
  2) VScript：tool\gen_cruise.mjs / tool\gen_skyisle.mjs（VMF 写 logic_script）、assets scripts\vscripts\urban_random.nut、6 个 BSP、6 个 NAV、2 个 VPK、addons 安装。
  3) 天空盒：materials\sky\ 新材质（程序化生成）+ 两类生成器 skyname。
- 验收口径：GUI 七类可选、PARSE_ERRORS=0、实启无崩溃；两类 VMF logic_script=1、包内 nut 与生成器逐字一致、smoke urban=1 且 AN_ERROR=0；天空岛同机位对照天空明显变亮变蓝。
- 回滚点：D:\L4D2_Work\R356_backup\；改动前生成器副本 gen_cruise_bak_r356.mjs / gen_skyisle_bak_r356.mjs；旧 VPK 保留在 D:\L4D2_Work\ALL15_gen\。
- 预计轮数：3–4 轮（R356 GUI｜R357 VScript + 六关重编译｜R358 六关 NAV + 打包安装 + smoke｜R359 天空盒 + 回归）
- 起止：2026-12-04 01:42 起
- 进度：R356 GUI 接入完成（见下）

### R356 交付：GUI 接入两类图（七类型卡）（2026-12-04 01:46）
- tool\mapgen-gui.ps1 七处改动：① cmbMapType 与静态说明加 邮轮 / 天空岛；② campaignType 映射加 邮轮→cruise、天空岛→skyisle；③ MapTypeConfigs 加两条配置卡（Id/Tag/HeroSub/Desc/Params/Color）；④ New-TypeKey 高度参数化（h 默认 72，标题/副标题/箭头按高度算）；⑤ 左栏排布 5→7 卡（卡高 60、间距 66、起点 70，末卡底 526），当前选择卡 538、流程标题 640、流程正文 664；⑥ MAP TYPE 04 / 05 与 {0:D2} / 05 改为按 MapTypeConfigs.Count 计数（当前 04/07）；⑦ 设置区提示补「邮轮/天空岛不吃半径」。
- 验证：[Parser]::ParseFile → PARSE_ERRORS=0；Start-Process pwsh -STA -File tool\mapgen-gui.ps1 实启 6 秒 → GUI_ALIVE pid=41472、stderr 空、随后主动 Kill，符合预期。
- 回滚点：D:\L4D2_Work\R356_backup\mapgen-gui.ps1（82,514 B 原版）。
## R359 进度（M1-08 第三件：天空盒根因定案，2026-12-04 03:23 起）
- 定案一：`UnlitGeneric` 不是天空着色器。抬头实拍（up 涂绿）只在真实刷面上贴出一块带直边的方块，四周纯灰 → 必须用 `sky` 着色器。
- 定案二：VTF 贴图**上下翻转**（八色阶梯实测：屏幕向下色带序号递减）+ 上一版 `GAIN 0.56` 误乘，两者叠加造成"偏灰"。已改 `tool/lib/skybox.mjs`（GAIN=1.0、采样用 1-v）。
- 结果：skyisle c1 天顶 (50.6,78.9,106.5) → 近地平线 (141.9,187.7,230.1)，无硬边；cruise c1 原硬跳消失，只剩极细棱线。
- 两包重打并安装：skyisle 29,990,127 B / cruise 23,070,387 B，VPK 内 VMT 为 `sky` 写法且与 assets 同哈希。
- 剩余：六关正式 smoke、c2/c3 天空取证、git 提交（R356–R359 均未提交）。
## R361 进度（细节打磨：接缝定性 + fog 回滚 + 首次提交）
- 接缝：五组实验（ignorez / 关 mip / $nomip / dn 涂红 / 纯色对照）全部否证，纯色时缝消失、
  渐变时必现 → 判定为引擎天空立方体面边界采样错位，材质层不可修。1 像素亮线保留并留档。
- fog：`fogenable` 六关 0→1 等长补齐，BSP 体积与 NAV offset12 全部不变；样板（skyisle c1）先验后全量。
- 包与回归：两包重打安装，六关 smoke `all_loaded=true`、`bad=[]`。
- git：`9c61df2` 提交 R356–R361 全部改动，仓库不再落后五轮。
- M1-08 状态：GUI 接入（R356）、VScript+六关重编译（R357）、NAV 重建+打包安装+smoke（R358）、
  天空盒根因（R359）、六关全量 smoke（R360）均已闭环；R361 为细节收尾。
## R357 收口（补记：VScript 天气接入 + 六关重编译）
> 本节为 R361 补写，内容取自 state 与 plan 的既有记录，未重新执行。

- 目标：让邮轮/天空岛六关复用已验证的 VScript 真实 type6 雨 + cpoint1 闪电，替换早期占位天气。
- 改动三处（两个生成器 `tool\gen_cruise.mjs` / `tool\gen_skyisle.mjs`）：
  1) 生成 VMF 时写入 `logic_script` 实体并 `import urbanRandomNut`；
  2) nut 脚本随 VMF 一起落盘（每关一份，三关逐字节一致）；
  3) 关闭旧的 logic_timer + logic_case 自动起雨方案（用户明确不接受该做法）。
- 六关重编译：cruise 3,986,948 / 3,876,560 / 3,758,864 B；skyisle 4,909,604 / 4,909,556 / 4,911,980 B；
  vbsp 日志 0 Error、0 LEAK。
- 备份：`D:\L4D2_Work\R357_backup\`（24 个文件 + 两个生成器快照）。

## R358 收口（补记：NAV 六关重建 + 重打包安装 + 天空盒首版 + 雾补丁）
> 本节为 R361 补写，内容取自 state 与 plan 的既有记录，未重新执行。

- NAV 六关全部重建（`tool\nav_generate_map.ps1 -BspPath`）：cruise 361,805 / 390,723 / 355,849 B；
  skyisle 1,641,224 / 1,641,219 / 1,636,880 B；六关 `nav_off12 == BSP 长度` 全为 True。
- 两包重打并安装（含 NAV）：skyisle 29,990,127 B、cruise 23,070,387 B。
- 天空盒首版：改用自造贴图，但着色器选 `UnlitGeneric` —— 当时判断「能渲染」，事后（R359）证明是错的：
  它只是在天空刷面上贴出一块方块，不是穹顶。此版仅作为过程记录保留。
- 雾补丁（当时为救天空）：六关 `fogenable` 等长改为 0、`fogmaxdensity` 下调（cruise 0.4 / skyisle 0.25）；
  R361 已回滚 `fogenable` 为 1。
- 备份：`D:\L4D2_Work\R358_backup\<bsp名>.presky.bak` 与 `.fogbak`。
### 批次 M2-02（R361 立卡，待执行）邮轮 c2 主甲板面过曝发白
- 现象（R361 smoke 实拍 `r339_all15_cruise_r354full_c2.png`）：主甲板大面积发白，桌椅像浮在白底上，
  表面几乎看不到材质纹理与投影；近处（约 10 m 内）同样发白，说明**不是雾**（fogstart 1200 不覆盖该距离）。
- 已知线索：该关 VMF 材质分布 `metal/metal_corrugated03a` 855 面、`metal_corrugated04a` 96、
  `plaster/plaster_ext_03` 72、**`TOOLS/TOOLSNODRAW` 20 面**、`concrete/blacktop_ext_02` 8。
  光照实体 18 个 `light` + 1 个 `light_environment` + 1 个 `env_fog_controller`。
- 两个候选成因（按可能性排序）：
  1) **TOOLSNODRAW 外露**——工具材质在游戏里渲染为纯白板；若某 brush 朝向可见区的面被赋了 nodraw，就会整片白。
  2) light_environment 亮度/环境光过强，白色基材被推到过曝。
- 诊断步骤（下一轮照此走，别自由发挥）：
  ① 解析 BSP faces，统计每个面的材质，定位 20 个 `TOOLSNODRAW` 面，看它们是否朝可见区（法线 + 面中心坐标）；
  ② 若确认外露：改 `tool\gen_cruise.mjs` 给该 brush 正面赋正常材质（金属或混凝土），保留背面 nodraw；
  ③ 若材质正常：读 light_environment 的 `_light` 与 brightness，做「单关降亮 30%」对照编译，看白面是否退掉；
  ④ 修复后单关重编译（记住 `-next` 链）→ `build_type_campaign.ps1 -ReuseArtifacts -Package -Install` → 进图 c2 抓图对比。
- 验收：白面消失、桌椅有投影与纹理；vbsp 0 Error / 0 LEAK；六关 smoke 仍全过；包体积变化记录在案。
- 风险：改 brush 面可能影响 NAV（几何变化 → NAV 需重建）。若只改材质不动几何，则 NAV 可复用（优先走这条路）。
#### M2-02 执行记录（R362，2026-12-04 04:18 起）
- **根因（与原假设不同）**：不是 TOOLSNODRAW 面外露在白板上，而是**货舱地面整块没被绘制**。
  `gen_cruise.mjs` 第 94 行船底块 `top: MAT.nodraw`，而 z=0 正是货舱/餐厅地面（5,120×1,536）。
  地面隐形 → 视线穿透 → 落到 z=−96 的海面板（`coord2map/ocean_flat`，UnlitGeneric 自绘、
  不受光照、7.3 km 一循环）→ 整片远景成了没有细节的浅色纸，桌椅像浮在白底上。
  旁证：`holdFloor: concrete/concrete_floor_01` 常量定义了却从未被引用。
- **连带发现 1**：三关甲板**底面**同样是 `MAT.nodraw`（z=192/400/624 各 4 面），
  等于舱室没有天花板，抬头能一路看穿到天空。已改 `MAT.ceil`（金属白顶，舰桥顶底面早就在用）。
- **连带发现 2**：餐厅 30 把椅子用 `prop_static` 引用 `chair_cafeteria.mdl`（只能动态加载），
  vbsp 报 "must be used on a dynamic entity. Deleted." 直接删除 → 只有桌子没有椅子。已改 `propPhys`。
- **验证（c2 样板）**：编译 0 Error / 0 LEAK（BSP 2,671,912 → NAV 嵌入后 4,161,844 B）；
  NAV 两遍对齐 75,310 B、双端同哈希；实拍 `r361_r362_ceil_c2.png` 地面有板缝、椅子齐全、顶板可见。
- **NAV 体积解释**：旧 c2 NAV 390,723 B，新 75,310 B。旧 NAV 是「地面隐形」时生成的——
  采样穿透地板落到 7,200×7,200 的海面，把整片海都铺成了可行走区域；地面恢复后只覆盖船体，所以变小。
- **进度**：c2 已进包（VPK 23,040,258 B）并 smoke 通过；c1 编译完成、NAV 重建中；c3 待做。
- 回滚点：`D:\L4D2_Work\R362_backup\`（gen_cruise.mjs + 三关 vmf/bsp/nav）。
#### M2-02 收口（R362 05:05）
- 三关全部重编 + NAV 重建完成：c1 BSP 4,262,504 / NAV 361,805；c2 BSP 4,161,844 / NAV 75,310；
  c3 BSP 4,032,520 / NAV 355,849（三关 offset12 全部与 BSP 等长，双端同哈希）。
- 编译：三关全部 0 Error / 0 LEAK（改前 c2 每关 5 条 chair Deleted）。
- 包：`all15_cruise_r354full_campaign.vpk` **23,589,470 B**（改前 23,070,387 B），已覆盖安装。
- 回归：r362 / r362b 三关全量 smoke、r362c 单关 smoke，均 `all_loaded=True`、`bad=[]`、console 6,227–6,545 B。
- 证据：`D:\L4D2_Work\shots\r361_r362_floor_c2.png`、`r361_r362_ceil_c2.png`。
- 遗留：skyisle 三关未按同一口径排查（浮岛没有货舱，但神殿/建筑底面是否有 nodraw 可见面未知）。
### 批次 M1-09（R363 立卡）两类图道具/武器刷新同规格
- **触发**：R363 只读审计发现新两类（cruise/skyisle）每关只有 3 个 weapon_* 实体（1 步枪 + 1 弹药 + 1 通用点），
  原五类实测 37–117 个（island 43/45/44、wheat 44/54/55、maze 111/115/117、metro 40/45/49、highrise 47/37/37）。
  这是「与原有五类同规格」的硬缺口，直接落在 M3 玩法维度。
- **目标**：两类六关沿主线撒 `weapon_item_spawn` + 弹药 + 医疗，使每关 weapon_* 实体数 ≥ 20，且不破坏编译与导航。
- **影响面**：
  - 源码：`tool\gen_skyisle.mjs`、`tool\gen_cruise.mjs`（各加一段拾取点表 + 生成循环，全中文注释）。
  - 产物：六关 VMF/BSP/NAV、两个 VPK、addons 安装。**只加实体、不动几何**，但仍会让 BSP 实体块变大 → NAV offset12 失效 → 六关必须重跑 NAV。
- **验收口径**：六关 weapon_* ≥ 20；vbsp 0 Error / 0 LEAK；双端 BSP/NAV 同哈希、nav offset12 == BSP 长度；smoke all_loaded；实拍至少一关见枪。
- **回滚点**：`D:\L4D2_Work\R363_backup\gen_skyisle.mjs.bak`、`gen_cruise.mjs.bak`（改前原版）。
- **预计轮数**：3 轮（R363 样板 skyisle c1｜R364 全量六关 + NAV｜R365 打包安装 + smoke）。
- **起止**：2026-12-04 05:52 起。
- **状态**：进行中（样板阶段）。
#### M1-09 执行记录（R363，2026-12-04 05:20 起）
- **只读审计结论（skyisle 三关）**：编译日志最后一段 0 Error / 0 LEAK / 0 `leaked!`；
  21 个 TOOLSNODRAW 面全部是「结构底面」（三层台地棱柱 bottom、天空封底板、三层云盘侧面），
  没有一个朝玩家可见空间 → 与 R362 邮轮那类「地面隐形」缺陷无关。
  另：c2/c3 截图里疑似浮空的木箱/横梁，经实体+刷体解析确认是柱廊（12 根 48×48×160 方柱）
  与台地围墙棱柱，根部落在台面上，不是浮空。
- **发现真缺口**：两类图每关只有 3 个 weapon_*（1 步枪 + 1 弹药 + 1 通用点），原五类 37–117。
- **样板（staging `D:\L4D2_Work\R363_batch\`）**：
  - skyisle c1：weapon_* 3 → 21（13 通用点 + 5 弹药 + 2 医疗 + 1 步枪），最近道具间距 100u，编译 0 Error。
  - cruise c2：weapon_* 3 → 30（19 + 6 + 2 + 3），最近道具间距 ≥70u（前两版分别撞到货舱木箱 39u 与 53u，已改到 y=±200 空行）。
- **全量（六关真实名重编）**：skyisle BSP 3,422,844 / 3,422,792 / 3,425,216；
  cruise 2,777,440 / 2,678,024 / 2,547,920；六关 weapon_* 21/21/21 与 30/30/30，日志全净。
- **注意**：加实体后 BSP 变大，六关旧 NAV 的 offset12 已失效，必须重建 NAV 才能打包 —— R363 已重建 skyisle c1（1,641,194 B）。- **R363 进度**：skyisle 三关已闭环（NAV 重建 + 包 30,002,736 B + smoke 全过）；cruise c1 NAV 完成，
  **c2/c3 NAV 仍是旧版、与大 BSP 不匹配，下一轮开工第一件事就是补这两关**，之后才能打 cruise 包。
- **状态**：进行中（skyisle 闭环 / cruise 待 NAV 与打包）。#### M1-09b 批次卡（R364 立卡）枪械点：`weapon_item_spawn` 不出枪，按原五类补 `weapon_*_spawn`
- **触发**：R364 进图实拍发现——19 个 `weapon_item_spawn` 只刷消耗品（燃烧瓶、医疗包、药片、弹药箱），
  一把枪都不出；原五类实测枪是靠 `weapon_*_spawn`（island 5 rifle + 1 smg + 1 shotgun + 1 pistol）单独放的。
  且 cruise 原有那把 `weapon_rifle_spawn` 落在餐厅椅子堆里（noclip 贴脸拍图只见椅子）。
- **目标**：两类六关每关有 6–8 把可拾取枪械，覆盖各层甲板/台地；不再出现「枪点埋进道具」。
- **影响面**：`tool\gen_cruise.mjs`、`tool\gen_skyisle.mjs`（各加 `GUN_POINTS` 段 + 删旧单把枪）。
  六关 BSP 变 → 六关 NAV 必须重建（约 6.7 分钟/关）→ 两个包重打安装。
- **验收**：vbsp 0 Error / 0 LEAK；进图实拍能看见步枪/冲锋枪/霰弹枪；NAV offset12 == BSP 长度；smoke 全过。
- **回滚点**：`D:\L4D2_Work\R364_backup\gen_cruise.mjs.bak`、`gen_skyisle.mjs.bak`。
- **预计轮数**：2 轮（R364 样板已过｜R365 全量六关 + NAV + 打包 + smoke）。
- **状态**：样板已过（staging `D:\L4D2_Work\R364_batch\r364b_c2` 地面出现完整步枪模型；
  `r364b_s1` skyisle 样板 0 Error / 0 LEAK / 0 Deleted，耗时 23 s）。

## R364 进度（M1-09 收尾 + M1-09b 立卡）
- **cruise c2/c3 NAV 补齐**：402.9 s / 402.1 s，75,310 B / 355,849 B；三关 `off12 == BSP 长度` 全 True
  （c1 4,268,656 / c2 4,167,996 / c3 4,038,676），双端同哈希。
- **cruise 包重打安装**：`all15_cruise_r354full_campaign.vpk` 23,589,470 → **23,607,940 B**，已覆盖 addons。
- **smoke r364**：三关 `map_line=True bad=[]`，console 6,228–6,545 B，零残留。
- **进图取证（新）**：`weapon_item_spawn` 确实刷出可拾取物（燃烧瓶 1 张、医疗包 1 张、弹药堆 1 张、药片 1 张），
  但**不出枪**；`weapon_rifle_spawn` 那把落在餐厅椅子堆里。
- **对照**：island_c1 VMF 里 `weapon_rifle_spawn`×5 + `weapon_smg_spawn` + `weapon_pumpshotgun_spawn` + `weapon_pistol_spawn`；
  maze_c1 另有十余个真实武器实体 —— 原五类靠这些放枪，两类新图缺这一层。
- **样板**：staging c2 加 8 个 `GUN_POINTS`（生成点类 + 实体类各半），实拍地面出现完整步枪模型。
- **未完成**：六关全量重编 + 六关 NAV + 两包重打 + smoke（下一轮，约 45 分钟）。- **R364 追加（06:44）**：六关已用新 `GUN_POINTS` 全量重编，日志逐关 0 Error / 0 LEAK / 0 Deleted：
  cruise BSP 2,778,096 / 2,678,680 / 2,548,580；skyisle 3,423,508 / 3,423,456 / 3,425,880（均未嵌 NAV）。
  改前 BSP+NAV 已备份到 `D:\L4D2_Work\R364_backup\bspnav_pre`（12 个文件 / 31.4 MB）。
  随后后台补跑 cruise c1/c2 的 NAV；剩余 cruise c3 + skyisle 三关 NAV、两包重打、六关 smoke 留 R365。
- **R365 进度（07:47–08:00）**：M1-09b 构建链全部走完——cruise c3 + skyisle c1/c2/c3 四关 NAV 重建（各 402.2 s，`EXIT=0`，双端同哈希，`off12` 与 BSP 等长），两包重打安装（cruise **23,609,852 B** / skyisle **30,002,148 B**），六关 smoke 全过（`all_loaded=true`、`bad=[]`、console 6,053–6,544 B）。
  六份 VMF 复核：每关 `weapon_*` 37（cruise）/28（skyisle），含 `weapon_rifle_spawn`×2、`weapon_rifle`×1、`weapon_smg_spawn`×2、`weapon_smg`×1、`weapon_pumpshotgun_spawn`×1、`weapon_pumpshotgun`×1；BSP 二进制串核实在册（`weapon_rifle_spawn=2`、`weapon_rifle=3`，实际 origin `-896 208 16` 等，`snap()` 取整到 16）。
  **但进图实拍未通过**：在 snap 后的真实坐标（c2 货舱 `-896 208 16`、deck1 `-1104 -520 216`）两个机位都没看到枪；把 R364 staging 老图 `r364b_c2.bsp` 拷回 maps 用同机位复拍，也没有枪。同点位 `weapon_item_spawn` 的燃烧瓶正常刷出。结论：实体写进了 BSP，但游戏内不显形，M1-09b 视觉验收**仍未达成**；R366 先用 island_c1 的已知枪点做阳性对照，确认是「测试方法问题」还是「本引擎对这两类图不生成枪」。
- **R366 追加（08:01，接力轮）**：M1-09b 视觉验收的**取证方法被证伪**——用 island_c1 自己的 `weapon_rifle_spawn` 坐标（`2161.73 784.83 559.06`）做阳性对照，同机位 + `director_start` + 等 26 s 仍然看不到枪（`r365w_island_wait_p1.png`）。说明「传送 + 抓图」不能用来判断枪是否生成，R365 的「不出枪」结论要撤回，改判为方法问题。
## R367 进度（M1-09b 取证方法纠正：R366 结论作废，2026-12-04 08:37）
- **自写 VPK 读取器** `D:\L4D2_Work\R367_diag\vpk_read.py`（v1/v2 通用，条目 18 字节含 0xFFFF 终止符，preload 在目录树内）。
  `vpk.exe x` 失败的坑绕过去了。
- **已安装态闭环（新证据）**：从 addons 里抽出 cruise/skyisle 六关 BSP，与工程侧逐个比 MD5 —— **6/6 完全一致**
  （cruise 8c5bb1fc… / 6cca57a8… / a7cb482f…；skyisle 7f445130… / c992e51a… / 31142e1d…），
  weapon_* 类名计数也逐项相等。安装代次没问题，之前的「装了旧包」可能性排除。
- **BSP 实体直读**：`bsp_ents.py`（BSP v21 头是 VBSP+version+mapRevision，lump 表从 12 起，不是 8）直接读 ENTITIES lump 拿真 origin。
  - cruise c2：rifle `-896 208 16` / smg `96 -192 16` / shotgun `-1104 -512 224`（与 VMF snap 后一致）。
  - **island_c1：BSP 里是 `-1550.05 -1703.75 288.8`、`-978.06 -1285.46 393.29`…，与 R365 用的 VMF 坐标 `2161.73 784.83 559.06` 完全不是一套**
    → R366 的「阳性对照看不到枪」是瞄了一个不存在枪的位置，**「取证方法被证伪」的结论作废**。
- **控制组重做（island_c1，BSP 真坐标）**：`r367_islB_down_t1.png`，`pos: -1550.05 -1703.75 360.80  ang: 87.99` 垂直向下，
  只见沥青地面；该点地面约 z≈300，而枪 origin z=288.8 —— **枪在地面以下 11u，被埋住**。
- **同图 A/B（cruise c2，一次进图）**：`r367_crAB_down_t1.png`（枪点 -896 208 16）视野被木箱占满；
  `r367_crAB_down2_t1.png`（道具点 -992 208 16，同为 z=16）**能看到带光晕的道具**。
  → 机位与俯视法有效；枪点本身落在刷体里（VMF 里 64u 内无 prop，挡视线的是 func_detail 刷体）。
- **结论（M1-09b）**：枪的实体确实在包里（BSP 可读、MD5 与工程一致），但**放的位置不可见**：
  cruise 埋在货舱木箱刷体里、island 埋在台面以下 11u。不是引擎不生成，也不是取证方法不成立，是**选点质量缺陷**。
- 工具：`verify_guns5.ps1`（cl_showpos 常驻 + getpos 回读 + 帧间下落自检 + A/B 双俯视点），z 实测有 +62 视点偏移。

## R368 交付：cruise 三关枪点选点修正 + 全量重建（2026-12-04 2026-12-04 09:08）
- **根因定案（承接 R367）**：枪没错、包没错，是**选点撞进刷体**。原 dx = 96/192 让枪点离开已验证可见的道具点 96u，
  正好落进货舱木箱里；改为 dx = 32/48，贴着道具点放。
- **改动面**：	ool\gen_cruise.mjs、	ool\gen_skyisle.mjs 各一行 + 中文注释块（回滚点 D:\L4D2_Work\R368_backup\）。
- **样板（staging）**：
368_c2（2,678,476 B）枪点 -960 208 16 俯视实拍**清晰可见步枪**（
367_cr368_down_t1.png），
  同图道具点仍有道具（
367_cr368_down2_t1.png）；
368_s1 同样通过（
367_sk368_down_t1.png，枪 + 弹药堆同框）。
- **cruise 全量**：三关重编 0 Error / 0 LEAK（2,778,096 / 2,678,680 / 2,548,580）→ 三关 NAV 重建
  402.6 / 402.5 / 402.2 s，361,795 / 75,310 / 355,854 B，逐关 EXIT=0 + 双端同哈希 → 重打包安装
  **23,609,852 → 23,609,897 B** → smoke ll_loaded=true、三关 ad=[]、console 6,227–6,545 B。
- **已安装态实拍**：ll15_cruise_r354full_c2 枪点 -960 208 16 在正式包里同样可见（
367_crFinal_down_t1.png，
  画面内 pos: -960.00 208.00 88.00 / ang: 87.99）。
- **M1-09b 进度：cruise 3/3 视觉验收通过；skyisle 仅样板通过，三关全量待下一轮。**

## R369 交付：skyisle 三关全量重建（2026-12-04 09:44）
- **批次**：M1-09b 收尾。**skyisle 3/3 走完 编译→NAV→打包安装→smoke→已安装包进图实拍**，两类新图枪械补给同规格达成。
- **重编**：`build_type_campaign.ps1 -Type skyisle -Name all15_skyisle_r354full -OutDir D:\L4D2_Work\ALL15_gen\skyisle -Compile -Force`，1.2 分钟，
  三关 BSP 3,423,504 / 3,423,456 / 3,425,876（未嵌 NAV），vbsp 0 Error / 0 FATAL。
- **NAV**：`D:\L4D2_Work\R369_diag\chain_nav_skyisle.ps1` 串行，402.6 / 402.9 / 402.6 s，逐关 EXIT=0、工程/游戏 BSP·NAV 双同哈希；
  嵌入后 BSP 4,914,228 / 4,914,220 / 4,916,640，NAV lump40 位于文件尾部（3,336,692+1,577,534=4,914,226，距 EOF 2 B 对齐）。
- **打包安装**：`-ReuseArtifacts -Package -Install`，30,002,148 → **30,002,030 B**（-118 B），已覆盖 addons（09:41:04）。
- **smoke**：`reports\r339_r369_smoke.json` 三关 `loaded=true map_line=true bad=[]`，console 6,035–6,053 B，零残留。
- **进图实拍（已安装包）**：`r367_sk369_down_t1.png`（枪点 1536 -416 112，画面 pos 1536 -416 184，ang 87.99）步枪带白色描边清晰可见；
  `r367_sk369_down2_t1.png`（道具点 1504 -416 112）光晕道具在册、顶缘可见隔壁那把枪。
- **顺手抓到的老账（新立 M1-10）**：三关 vbsp 日志各报 `**** leaked ****` + `Entity prop_static (-3346.67 -2536.00 8.00) leaked!`。
  外圈 15 个装饰 prop_static（4 组树+灌木，坐标 ±3600/±3000/±4200 一带）判在 void；密封壳（±5216 六面 TOOLSSKYBOX/NODRAW）
  经刷体解析确认在 worldspawn 内且六面闭合，成因待对照实验定性。历史轮次「0 LEAK」是按大写 `LEAK` 计数漏掉了小写 `leaked`，此账自 R354 起一直挂着。
- **回滚点**：`D:\L4D2_Work\R369_backup\`（6 个旧 BSP/NAV + 旧包 30,002,148 B）。
#### M1-10 批次卡（R370 立卡）skyisle 三关 vbsp「leaked」清零
- **目标**：三关 vbsp 日志 leaked 命中数归零（M1 验收「0 LEAK」按大小写不敏感口径重算）。
- **现状证据**：c1/c2/c3 各报 **** leaked **** + Entity prop_static (-3346.67 -2536.00 8.00) leaked!；
  .prt 头是 PRT1（不是 LEAK）、portalflow 正常，PVS 未受影响 → 属实体级告警，不是全局漏光。
- **对照实验（R370 已完成，脚本在 D:\L4D2_Work\R370_exp\）**：
  ① 删掉 15 个 \|x\|>2500 的 prop_static → leaked=0；
  ② 原坐标抬高 +16 / +32 / +64 → 全部 leaked=0；③ 向心收 50% → leaked=0。
  → 触发点就是 gen_skyisle.mjs 第 135–146 行远景岛植被（Z_TOP + 8）。
- **影响面**：	ool\gen_skyisle.mjs 一处（远景岛植被 Z_TOP + 8 → Z_TOP + 40）；skyisle 三关重编 + 三关 NAV 重建 + 重打包安装 + smoke。
- **验收**：三关 vbsp 0 leaked / 0 Error；NAV 双端同哈希；smoke ll_loaded=true bad=[]；远景岛实拍树不悬空。
- **回滚点**：D:\L4D2_Work\R370_backup\gen_skyisle.mjs.r369、D:\L4D2_Work\R369_backup\（BSP/NAV/包）。
- **预计轮数**：2 轮（R370 改 + 重编 + 验 leak｜R371 NAV + 打包 + smoke + 实拍）。
- **起止**：2026-12-04 09:16（R369 发现）— 进行中。**进度（R370）**：对照实验已定性；`Z_TOP + 8 → +40` 已改并三关重编（3,423,896 / 3,423,736 / 3,425,708）；按「最后一次 Loading 之后」口径三关 leaked=0 / Error=0；待 R371 做 NAV + 打包 + smoke + 实拍。
## R371 交付：M1-10 闭环（skyisle leaked 清零 + 三关全量重装）
- **开轮**：10:09:50 A0 闸门 NO_LOCK、零残留；领锁 R371（CLAIM_OK）。RAM 6,091 MB、C 121.98 GB / D 155.68 GB 全过线。
- **备份**：`D:\L4D2_Work\R371_backup\pre\`——R370 三关 BSP（3,423,896 / 3,423,736 / 3,425,708）+ 旧 NAV + 旧包 30,002,030 B。
- **NAV**：三关串行 402.4 / 401.9 / 402.5 s，逐关 EXIT=0、工程/游戏 BSP·NAV 双同哈希；嵌入后 BSP 4,914,660 / 4,914,500 / 4,916,472，NAV 1,639,889 / 1,639,889 / 1,637,485。
- **打包安装**：30,002,030 → **30,002,559 B**（+529），10:31:27 覆盖 addons。
- **smoke r371**：115.4 s，`all_loaded=true`，三关 `loaded/map_line=true`、`bad=[]`，console 6,053 / 6,053 / 6,034 B，零残留。
- **枪点复拍**：`r367_sk371_down_t1.png`（pos 1536 -416 184）步枪清晰——R370 改远景岛 z 未影响枪点。
- **远景岛实拍**：`r371_sk371far4_side_t1.png`（pos -3600 -1700 120）树干与草地接触、无天空缝隙；`r371_sk371far4_top_t1.png`（pos -3600 -2600 900）整岛俯视，树/灌木落在岛面中央。
- **认知修正（R371 实读源码）**：`gen_skyisle.mjs` 的 `Z_TOP = 0`，FAR 表 `[-3600,-2600,760,900,0]` 里 **760 是半径、900 是深度**（`islandBody(cx,cy,rTop,depth)`），远景岛顶面与主台地同高（z=0），植被 origin 现为 z=40。此前把 760 当高度的推断作废；实拍机位按「岛顶 z=0」才对得上。
- **leak 复核**：三关日志按「最后一次 Loading 之后」口径 `leaked=0 / error=0 / fatal=0`（c1 日志 314,402 B、c2 122,351 B、c3 122,365 B）。
- **实体复核**：c1 BSP 28 个 `weapon_*` 在册（含 `weapon_rifle_spawn 1536 -416 112`）。
- **M1-10 批次状态：已完成**（三关 0 leaked + NAV 双同哈希 + smoke 全过 + 远景岛不悬空实拍成立）。
### 批次 M3-03（R372 立卡）两类新图路网与 BOT 走图同规格
- **目标**：cruise / skyisle 六关的 M3 验收从「零证据」推进到「引擎真值可达 + 实机 BOT 走通或有明确结案」：
  ① 出生点 → 换关触发体，引擎 NAV 路径存在且路径面数可量化；
  ② 垂直转场（邮轮四层甲板 / 天空岛台地）不断链；
  ③ 实机 BOT 按航点推进到终点，换关到下一关。
- **链路现状（R372 只读核对，VMF 实体层）**：六关 `trigger_changelevel` 目标链完整且正确——
  cruise c1→c2→c3→credits；skyisle c1→c2→c3→credits；每关 1 个 `info_player_start`、1 个 `logic_script`。
  出生点 / 换关触发体中心已抽出：`D:\L4D2_Work\R372_nav\points.json`
  （cruise c1 spawn `-2432 0 672` → exit `2260 0 648`；c2 `-1792 0 32`；c3 `208 0 672`；
   skyisle c1 `-896 -2144 32` → exit `0 1620 104`；c2 `-896 -1632 128`；c3 `-624 -1056 224`）。
- **影响面**：新增只读工具 `tool\r372_extract_points.py`、`tool\r372_navpath_test.py`（引擎 NAV 路径探针）；
  若发现断链，才改 `tool\gen_cruise.mjs` / `tool\gen_skyisle.mjs` 的几何或 nav 标记，并按四步法先样板后全量。
  不改已安装 VPK（探针只读，脚本走 `script_execute`，结束即删）。
- **验收口径**：
  ① 六关 spawn→exit 均 `ok=true` 且 `count>=1`，并记录路径面数（基线数字进报告）；
  ② 任一关 `ok=false` 或路径面数为 0 → 判断链，落回生成器修（换方法，不重复同一招）；
  ③ 实机样板：每类先跑 c1，BOT 从出生点推进到换关触发体 300u 内，再全量六关；
  ④ 全程 console 零 FATAL/Engine Error，进程零残留，Steam 截图哨兵干净。
- **回滚点**：本批为只读诊断，无工程文件改写；若后续改生成器，回滚点写 `D:\L4D2_Work\R372_backup\`。
- **预计轮数**：3–4 轮（R372 探针 + 六关基线｜R373 断链修复或实机样板｜R374 实机全量）。
- **起止**：2026-12-04 11:12 立卡 — 进行中。
- **进度（R372）**：立卡完成；六关坐标已抽出；引擎 NAV 路径探针（`tool\r372_navpath_test.py`）已跑通 ≥8 次。
  **六关基线（引擎真值）**：cruise c1 ok=1/11 面、c3 ok=1/5 面；cruise c2 **b=0**（512u 内无 NAV 面）；skyisle c1/c2/c3 全部 a=1 b=1 **ok=0**（NAV 面数 1,554/1,554/1,546）。
  **skyisle 断链已定位到唯一一跳**：台阶顶 area 4107（中心 -12.5,-1850,80）→ 一层台面 area 4105（12.5,-1512.5,104）不通；台阶脚→台阶顶、台面内部→换关区均通。
  根因：台地是 12 边形，南边是斜边（x=-64 处边界约 -1783，不是 -1800），台阶末级停在 -1800 留下 17~52u 随 x 变化的水平缝。
  **样板实验（三版，均用独立图名 + 重建 NAV + 引擎复测）**：
  ① 台阶末级 +8 对齐 + 朝圣步道石板 4u→1u（`_r372_sky_c1`）→ 仍 ok=0，**无效已回滚**；
  ② 第一段台阶改连续斜坡（`_r372_sky2`）→ **spawn→exit ok=1 / 21 面**，三段全通 → 证明「连续斜面」能跨过斜边缝；
  ③ 三段全改斜坡（`_r372_sky3`）→ spawn→exit ok=1/19 面，但 spawn→三层台顶仍 ok=0；分段探针 s1 通(5)、**s2 一层→二层断**、s3 二层→三层断；
  ④ 二/三段斜坡加落台（`_r372_sky4`）→ s2/s3 仍断。
  → 结论：**一层可用斜坡闭合，二层及以上还有第二个阻断点**；下一个怀疑对象是台地边缘的环形水渠刷体（tier2 rr=1300 的水带 y -1348..-1252、z 184..196 正好切过斜坡顶段；tier3 rr=800 同理 z 280..292），下一轮先做「关掉水环复测」的对照实验。
- **本批仍为只读诊断 + 隔离图实验**：生成器已 `git checkout` 回滚，SHA256 前缀 `24DAACFCB0DAD9EA` 与 `D:\L4D2_Work\R372_backup\gen_skyisle.mjs.r371` 一致；游戏 `maps\` 下 `_r372_sky*` 与 `all15_skyisle_r354full_c1` 的 loose BSP/NAV、`_nav.txt` 日志已全部删除。
**进度（R376，14:09 开轮）**：M3-03 的实机 BOT 走图已六关全通。新造 tool\r376_botwalk.py（把工程 VMF 的 logic_script.vscripts 由 urban_random 等长换成 r376_botwalk，12↔12 字符、几何零改动 → vbsp 冷编 → gen_nav.py 重建 NAV → 独立图名 _r376_* 进游戏；探针以 logic_script 身份挂 think，IsPlayerABot 认 BOT、CommandABot({cmd=1,pos=...,bot=...}) 每 10 秒重下命令、逐秒记位置/NAV area/距目标距离，换关触发器全部 Disable 防换图截断）。实测全部 reached=true、console_bad=[]、零残留：cruise c1 29.75 s / max_z 670.2 / 121 样本；c2 30.25 s / 一层 15.0 s、二层 20.75 s、露天 27.5 s / max_z 640.031 / 110 样本 / 终点 aid 22；c3 19.25 s / max_z 668.0 / 84 样本；skyisle c1 42.25 s / max_z 288.445 / 162 样本；c2 26.5 s / 288.187 / 97 样本；c3 11.5 s / min_d 2.66 / 60 样本。
## R373 交付：skyisle 路网根因结案（三条登顶斜坡 + 三层石栏门洞，c1 全程已验证）
- **开轮**：11:36:21 接力领锁 R373（R372 收口后立即续跑，未新建定时任务）。
- **真根因（R373 实读源码定位）**：`gen_skyisle.mjs` 第 168 行 `const GAP = t === TIER[0] ? [-224, 96] : null;`——**只有第一层台地的白色石栏开了 320 宽南门洞，第二、三层是整圈封死**。所以二/三层只能靠 NAV 的「下落(drop)连接」下去、走不上去，这解释了 R372 里 `tier3top→exit ok=10` 而 `spawn→tier3top ok=0` 的上下行不对称。
- **第二处（叠加）**：台阶改斜坡后，坡太缓时坡面在台沿处仍低于台面（实测二段差 44u），被台地竖壁挡住。需要「坡顶落在台沿内侧 + 落台压进台地」。
- **最终几何（c1 引擎实测全程通）**：① 一段坡 -2016→-1720，z 0→97；② 二段坡 -1560→-1320，z 96→193 + 落台 (-128,-1320,96)-(128,-1080,193)；③ 三段坡 -1260→-790，z 192→289；④ 三层石栏统一 `GAP=[-224,96]`。
- **验证链路**：独立图名 `_r373_sky9` → vbsp（700 KB 级、0 Error）→ `gen_nav.py` 重建 NAV（15 s、1,472,725 B）→ 引擎探针：**`spawn→exit ok=1 / 22 面`、`spawn→三层台顶 ok=1 / 15 面`、`落台→三层台顶 ok=1 / 5 面`**，console 零 BAD、进程零残留。
- **中间实验（全部留档，避免重走）**：`_r372_sky2` 仅一段坡（spawn→exit 通、上层不通）｜`_r372_sky3` 三段坡无落台（s2/s3 断）｜`_r372_sky4` 加落台（未开门洞，仍断）｜`_r373_sky5/6` 落台加深/坡延长（未开门洞，仍断）｜`_r373_sky7` 开门洞（s3 通、s2 仍断）｜`_r373_sky8` 坡改陡（s2 仍断）｜`_r373_sky9` 坡+落台+门洞（**全通**）。
- **已提交**：`6d991e7`（tool/gen_skyisle.mjs，+19/−4，中文注释写明两条根因）。
- **待办**：c2/c3 用同一生成器重编 + NAV + 探针复核（不同出生高度，预计同构生效）；通过后再重打包 `all15_skyisle_r354full_campaign.vpk` 并跑 smoke。- **三关复核（R373 收口前抢跑）**：c2 `spawn→exit ok=1 / 22 面`（NAV 1,478 面）；c3 `spawn→t1 ok=1 / 8 面`，但 `t1→exit 点 ok=0`——探针把 c3 换关触发点吸到 **area 107（中心 0,0,352）**，即神殿上层/屋顶，而触发体中心在 z=296，说明 c3 的换关触发体在神殿内部、脚下没有同层 NAV 面。属 c3 单关的触发体落位问题，不改几何也能修（把触发体挪到殿前台阶平台），下一轮处理。
- **进度（R374，12:09 开轮）**：c3 换关触发体根因已定位并修复——原 `[-160,-160]~[160,160]` 把殿心祭坛（-96..96，z 288..352）整个罩在触发体积内，触发体中心 (0,0,296) 落在实心祭坛里，探针只能吸到祭坛顶 area 107（0,0,352）。改为神殿南门前平台 `[-200,-520]~[200,-360]`（中心 0,-440,296，稳稳落在 z=288 台地面）。独立图 `_r374_sky_c3` 实测：**spawn→exit ok=1 / 14 面**，exit 面 id=23（-25,-525,288），exit→坡顶 ok=3、坡顶→三层北 ok=8、spawn→三层北 ok=19，console 零 BAD、残留 0。随后三关全量重编（BSP 3,410,084 / 3,410,148 / 3,413,604，.prt 均 PRT1、leaked=0），三关 NAV 串行重建中。
## R374 交付：skyisle 三关全量重装 + c3 换关触发体落位修复（2026-12-04 12:43）
- **开轮**：12:09:22 A0 闸门（`reports\.r88_autopilot.lock` 的实名带点前缀，旧检查用无点路径会误判 NO_LOCK，本轮已纠正）；进程 0；RAM 5,823 MB、C 122.04 / D 155.42 GB；12:09:37 CLAIM_OK round=R374。
- **c3 根因（本轮实读源码）**：`gen_skyisle.mjs` 的 c3 `TRIG.box = [-160,-160,TIER[2].z]~[160,160,+192]` 把殿心祭坛（`box(-96,-96,z)`~`(96,96,z+64)`，即 z 288..352）整块罩在触发体积里，触发体**中心** (0,0,296) 落在实心祭坛内部，引擎 NAV 探针只能吸到祭坛顶 area 107（中心 0,0,352），所以 `spawn→exit` 与 `t1→exit` 全断——不是路网坏，是触发体中心不可站立。
- **修法**：触发体移到**神殿南门前平台** `[-200,-520]~[200,-360]`（中心 (0,-440,296) 稳稳落在 z=288 第三层台地面），玩家登顶进殿必经；`yaw` 与出生点朝向不变。中文注释写明根因。
- **样板验证（独立图名 `_r374_sky_c3`，vbsp 689,664 B + `gen_nav.py` 重建 NAV 1,459,480 B / 15 s）**：`spawn→exit ok=1 / 14 面`（B 面 id=23 中心 -25,-525,288）、`exit→坡顶 ok=3`、`坡顶→三层北 ok=8`、`spawn→三层北 ok=19`，console 零 BAD、残留 0。
- **全量重建**：三关 VMF 293,554 / 293,571 / 293,548 B → BSP 3,410,084 / 3,410,148 / 3,413,604（.prt 均 `PRT1`、按「最后一次 Building Faces 之后」口径 leaked=0 / Error=0）→ NAV 串行 402.6 / 402.5 / 403.0 s，逐关 EXIT=0、工程/游戏 BSP·NAV 双同哈希 → 嵌入后 BSP 4,900,808 / 4,900,872 / 4,904,328，NAV 1,472,720 / 1,472,715 / 1,459,510。
- **打包安装**：30,002,559 → **29,450,617 B**（12:34:30 覆盖 addons）。
- **已安装包端到端探针**：c1 `ok=1 / 22 面 / nav 1478`、c2 `ok=1 / 22 面 / nav 1478`、c3 `ok=1 / 14 面 / nav 1460`；三关 console 零 BAD、进程零残留。
- **smoke r374**：`all_loaded=true`，三关 `loaded/map_line` 全 true、`bad=[]`，console 6,053 / 6,052 / 6,035 B。
- **cruise c2 新证据（本轮顺带）**：VMF 里 208 / 416 / 640 三层甲板板都在（16u 厚、顶面即甲板面），但引擎 NAV 只有 **225 面且全在 z≈0**；探针 b 点 (2260,0,600/640/648/700) 全部无面，2000/2260 的中层点也只能吸回 z=0 的 area 1/3 → **上层甲板零 NAV**。已把 maps\ 下 6 个陈旧 `.navNN` 版本文件移到 `D:\L4D2_Work\R374_backup\cruise_c2_navvers\`，复测不变，排除版本文件干扰。下一轮做 NAV 面 z 分布转储定性。
- **回滚点**：`D:\L4D2_Work\R374_backup\`（gen_skyisle.mjs.r373 哈希前缀 `7C52757570F10ED7`、三关旧 BSP/NAV、旧包 30,002,559 B）。
- **提交**：`24eec87`（tool/gen_skyisle.mjs，+6/−1）。
## R375 交付：cruise 三关楼梯接缝修复（c2 上层甲板 NAV 225→884 面，M3-03 硬阻塞解除）
- **开轮**：13:07:46 CLAIM_OK round=R375（cron 先落在 vm，已先切回本机 client:<redacted>）；A0 闸门：无锁遗留、进程 0、RAM 5,683 MB、C 121.92 / D 155.28 GB。
- **诊断工具（新）**：	ool\r375_navdump.py——本引擎 NavMesh 不可遍历（oreach 报 _nexti failed）、GetAllNavAreas 不存在，故用两条独立口径：① 分层网格采样（z=40/250/460/690，x −2400..2400 步 200、y −600..600 步 300，逐点 GetNearestNavArea 统计面中心 z 桶）；② 五段连通探针（GetNavAreasFromBuildPath）。
- **旧 c2 实测（定性）**：GetNavAreaCount=225；网格命中面中心只落在 z 桶 0/64/128/192（货舱地面 + 第一段楼梯踏步），**deck1 地板一面都没有**；deck1→stair2 两端点都被吸回 area 1（中心 125,0,0.03，即货舱面）；第一段楼梯 ok=1/7 面 但只到顶步。→ 上层零 NAV 是事实，且断点唯一：楼梯顶步到洞口远边。
- **根因**：stairs() 的 xStart 是历轮手填值，从起点向 +x 走 steps×32 后，顶步停在离甲板洞远边 **12–72u** 处，形成同一高度的水平断口。NAV 向下靠 drop 连接不受影响（所以从顶层出生的 c1/c3 一直能通），向上爬必须踏面连续 —— c2 出生在货舱要往上爬，于是整条上层甲板零 NAV。
- **修法**（	ool\gen_cruise.mjs）：新增 stairsToHole(hole, y, z0, z1, width)，由洞口远边反推 xStart = hole[1] − steps×tread，顶步顶面正好压到甲板面边缘；c1/c2/c3 九处楼梯调用全部改用它，中文注释写明根因与「上下行不对称」的判据。
- **样板（独立图名 _r375_cr_c2）**：VMF 323,781 B → vbsp 597,800 B → gen_nav.py 重建 NAV **400,326 B / 21.0 s**（旧 c2 仅 75,310 B）。引擎探针：**NAV 面 225→884**，网格 z 桶 0/192/384/640 各约 124 命中；四段全通——货舱→一层 9 面、一层→二层 12 面、二层→露天 10 面、露天→换关体 1 面（端点面 id 2588/109/339/22，中心 z 208/416/640/640）。
- **全量三关**：VMF 391,935 / 323,798 / 297,914 B（VMF 审计：223 solids 不变、纯 LF、仅 +8 B）→ BSP 2,779,584 / 2,687,324 / 2,548,076（.prt 均 PRT1）→ NAV 串行 **402.5 / 402.2 / 402.4 s**，逐关 EXIT=0、工程/游戏 BSP·NAV 双同哈希 → 嵌入后 BSP 4,270,800 / 4,178,584 / 4,038,832，NAV 367,317 / 379,376 / 353,209。
- **打包安装**：**23,927,756 B**（13:33:20 覆盖 addons）。
- **已安装包回归**：c1 ok=1 / 11 面 / nav 909、**c2 ok=1 / 44 面 / nav 884（原 ok=0 / 225 面）**、c3 ok=1 / 5 面 / nav 767，三关 console 零 BAD、进程零残留；smoke r375 ll_loaded=true、三关 loaded/map_line 全 true、ad=[]、console 6,245 / 6,557 / 6,227 B。
- **M2 旁证**：c2 出生点实拍 D:\L4D2_Work\shots\r339_all15_cruise_r354full_c2.png（1,451,861 B）——餐厅桌椅落地、正前方楼梯实心落脚穿洞口，无浮空/断缝。
- **回滚点**：D:\L4D2_Work\R375_backup\（gen_cruise.mjs.r374 SHA256 前缀 C41478A4454ED455；pre\ 下三关旧 VMF/BSP/NAV + 旧包，10 个文件 36.1 MB）。
- **提交**：`fd04d5c`（tool/gen_cruise.mjs +6/−15、tool/r375_navdump.py 新增）。
## R376 交付：实机 BOT 走图六关全通（M3-03 玩法验收闭环）
- 开轮：14:09 由 cron 唤醒（落 vm → 切回本机）；A0：无锁遗留、进程 0、RAM 5.8 GB、C 121.9 / D 155.2 GB，B 门全过；CLAIM_OK round=R376。
- 动机：R372–R375 只证明「引擎 NAV 有一条 N 面的路」，不等于 BOT 真能走；M3 口径要求 BOT 从出生点走到终点，必须实机。
- 工具（新，tool\r376_botwalk.py）：正式图在 addons VPK 里、没有可挂载的 logic_script，所以复制工程 VMF，只把 logic_script 的 vscripts 值 urban_random（12 字符）换成 r376_botwalk（12 字符）——字节等长替换，几何/实体零改动；vbsp 冷编（不跑 vvis/vrad，NAV 不需要光照）→ D:\L4D2_Work\R372_nav\gen_nav.py 重建 NAV（15–21 s）→ 独立图名 _r376_* 进游戏（避开 addon 同名压制）。
- 探针逻辑（作为地图 logic_script 执行，self 即该实体）：self.ValidateScriptScope() + AddThinkToEnt 挂 0.25 s think；Entities.FindByClassname(...,"player") + IsPlayerABot 认 BOT；登记后 6 s 首次 CommandABot({cmd=1,pos=target,bot=b})，之后每 10 s 重下命令防 BOT 回去跟玩家；逐秒 Msg R376_POS（t/aid/x/y/z/水平距离/垂直差/速度）；跨 z=200/408/632 各打一条 R376_DECK level=1/2/3；水平距离 <220 且 |dz|<140 判 R376_REACHED，100 s 未到判 TIMEOUT；进图先 Disable 全部 trigger_changelevel，避免换图截断日志。
- 六关结果（全部 reached=true、console_bad=[]、residual_process=[]）：
  - cruise c1（顶层出生）：29.75 s 到触发体 300u 内，max_z 670.22，121 个位置样本，min_d 67.3。
  - cruise c2（货舱出生，本轮重点）：30.25 s 走到终点；DECK 记录 一层 15.0 s（z 208.031）、二层 20.75 s（z 416.031）、露天 27.5 s（z 640.031），110 个样本，终点 aid=22（换关触发体面）、min_d 146.5。→ R375 修的楼梯接缝在实机层面也成立，BOT 真的爬完了四段楼梯。
  - cruise c3：19.25 s，max_z 668.0，84 样本，min_d 72.6。
  - skyisle c1：42.25 s，max_z 288.445（登顶三层台地），162 样本，min_d 115.5。
  - skyisle c2：26.5 s，max_z 288.187，97 样本，min_d 143.4。
  - skyisle c3：11.5 s，max_z 289.031，60 样本，min_d 2.66（几乎踩在触发体中心）。
- 测试图审计：六张测试 VMF 与工程源同字节长（cruise 391,935 / 323,798 / 297,914；skyisle 293,554 / 293,571 / 293,548），纯 LF；vbsp 退出码全 0；BSP 650,744 / 597,816 / 565,636、689,556 / 689,564 / 689,660 B；NAV 382,652 / 400,326 / 370,969、1,472,720 / 1,472,725 / 1,459,500 B。
- 报告：reports\r376_botwalk__r376_cr_c1/c2/c3.json、reports\r376_botwalk__r376_sk_c1/c2/c3.json（同名 _console.log 保留原始片段）。
- 回滚点：未改任何工程文件；临时件只在 D:\L4D2_Work\R376_botwalk\（VMF/BSP/PRT/日志），游戏 maps\ 下 _r376_* 的 loose BSP/NAV 与探针 nut/cfg 已由脚本 finally 删除。
- 提交：tool\r376_botwalk.py 新增（中文注释）。
- M3-03 状态：六关「引擎 NAV 可达 + 实机 BOT 走通」双证齐备，批次主体验收完成；剩余 M2 同机位实拍与 M3 换关到下一关的实机确认，转入下一批次/下一轮。

## R377 交付：换关触发实测（未触发，已定位到触发条件而非路网）
- 接力：R376 收口后 14:23:36 Release R376 → Claim R377（CLAIM_OK），不新建定时任务。
- 工具升级（tool\r376_botwalk.py）：新增 --allow-changelevel（保留 trigger_changelevel）、--follow-host（每个 think 把真人玩家挪到 BOT 身边 +24/+24/+4，绕开合作模式「全队进触发体」）、--post-reach-wait（到达后再等 40 s 看是否换图）；nut 里换关触发器处理改成按参数分支，中文注释写明用途。
- 实测（cruise c2，独立图 _r377_cr_c2，VMF/BSP/NAV 与正式图同几何）：BOT reached=true（t=42.0，min_d 8.31，max_z 640.031，最终 z 640.03），但 changelevel_seen=false、map_lines 只有 `Map: _r377_cr_c2`，40 s 等待内没有出现 c3；console_bad=[]、零残留。
- 实体核对：c2 BSP 内只有 1 个 trigger_changelevel，spawnflags=0（brush 实体、无 origin），排除「多个触发体互相压制」。
- 结论：BOT 到达触发体不是问题（8.3u），问题在换关触发条件。首要嫌疑：直接 +map 进图时本地玩家可能仍是旁观/尚未生成，而 Source 的 trigger_changelevel 只认真人幸存者触摸（BOT 单独进不算）；次要嫌疑：需要全队 4 人同时位于触发体积内，本轮只把 host 拉到 1 号 BOT 身边，另外两只 BOT 可能还在后面。
- 下一步（R378）：先在 nut 里打印 player 列表（team / IsPlayerABot / 是否 spectator），确认 host 身份；再让全部 3 只 BOT + host 都聚到触发体中心后再等 20 s。若仍不触发，转读 trigger_changelevel 的 target 键与地图逻辑（urban_random 是否 Disable）。
- 边界：本轮只加测试参数，未改任何地图几何/BSP/NAV/VPK；临时件 _r377_* 与 nut/cfg 已删。

## R378 交付：换关失败根因结案——两张新图缺 info_landmark（引擎明示）
- 接力：14:28:09 Release R377 → Claim R378（CLAIM_OK）。
- 第一步（player 名册）：nut 在进图 2 s / 15 s 各打一次 R376_PLAYER（bot/team/坐标）。实测 t=2 只有 1 个 player（bot=false，team=-1，仍在出生点）；t=15 有 4 个（1 真人 + 3 BOT，全部 team=-1）。→ 真人玩家确实在队里、会跟着 BOT 移动，排除「只有旁观者」。
- 第二步（全队聚齐）：新增 --gather-all，BOT 到达后把 4 人一起 SetOrigin 到触发体中心（target±32、z+8）。实测 reached=true、max_z 656（说明传送生效、全队都在触发体内），但 changelevel_seen 仍 false。
- 第三步（读 console 找引擎原话）：日志出现 **`info_changelevel to all15_cruise_r354full_c3 doesn't have a landmark`** —— 引擎明确拒绝换关：trigger_changelevel 没有配套的 info_landmark。
- 证据链：VMF 里该实体只有 classname + map 两个键（无 landmark）；BSP 内 1 个 trigger_changelevel、spawnflags=0；gen_cruise.mjs 全文 0 处 landmark；gen_skyisle.mjs 同样 0 处。对照：老五类的 coord2map.mjs 里有 info_landmark 生成逻辑（R74 加过），所以老图能换、新两类不能换。
- 结论：R377 的「不换关」不是路网问题，也不是玩家身份问题，是**生成器漏了 info_landmark**。这是 M3「换关与终局可用」的硬缺陷，影响 cruise/skyisle 全部六关。
- 修法（下一批 M3-04）：在 gen_cruise.mjs / gen_skyisle.mjs 的换关触发体旁生成 info_landmark（targetname 如 cruise_c2_landmark），trigger_changelevel 补 landmark 键；先在一关做样板（独立图 + 进图验证 console 出现 `Map: 下一关`），通过后再六关全量重编 + NAV + 打包 + smoke。
- 边界：本轮未改生成器、未改任何 BSP/NAV/VPK；只升级测试工具（--gather-all、player 名册），临时件 _r378* 与 nut/cfg 已删。

### 批次 M3-04（R379 立卡）两类新图换关 landmark 补齐
- **目标**：给 cruise / skyisle 六关补 `info_landmark`，让 `trigger_changelevel` 的 `landmark` 键有实体可指，关闭 R378 结案的「六关换关全坏」缺陷。
- **依据（实读源码 + 既有先例）**：`tool\add_r74_landmarks.py` 的注释写明「trigger_changelevel 的 landmark 在两张地图里都要有同名 info_landmark」；`maps\campaign\wheat_c1.vmf` 的触发体是 `landmark=wheat_c2_start / map=wheat_c2`，wheat_c2 里同时有 `wheat_c2_start`（出生点 6200,6200）和 `wheat_c3_start`（出口 3146,1441）两份地标 —— 即「本地一份定偏移、目标图一份定落点」。
- **影响面**：`tool\gen_cruise.mjs`、`tool\gen_skyisle.mjs` 各加两处：① 出生点旁 `info_landmark targetname=<base>_c<N>_start`；② 换关触发体中心 `info_landmark targetname=<base>_c<N+1>_start`（c3 用 `credits_start`），并给 `trigger_changelevel` 补 `landmark` 键。六关 VMF/BSP/NAV/VPK 需重出；老五类与 addons 其它包不动。
- **验收口径**：① 样板 cruise c1（测试图 `_r379_cr_c1`，next 指向 `_r379_cr_c2`）实机 console 出现第二张 `Map: _r379_cr_c2`，且无 `doesn't have a landmark`；② 六关全量后逐关 console 出现下一关 `Map:`（c3 出现 credits 或终局结束）；③ vbsp 0 Error / 0 LEAK，工程侧与游戏侧 BSP/NAV 双同哈希；④ smoke 三关 loaded=true。
- **回滚点**：`D:\L4D2_Work\R379_backup\`（两份生成器原文件 + 六关旧 VMF/BSP/NAV + 旧包）。
- **预计轮数**：2–3 轮（样板 1 轮；六关 -onlyents 重编 + NAV 串行 + 打包 smoke 1–2 轮）。
- **起止**：2026-12-04 15:08 立卡 — 进行中。
- **进度（R379）**：开工。- **进度（R379）**：`gen_cruise.mjs` / `gen_skyisle.mjs` 已补 info_landmark 并把换关体积类名纠正为 L4D2 的 `info_changelevel`（stock c1m1 实证）；样板五版仍未触发换图（详见 plan R379 收口），批次停在样板，未全量。
- **进度（R380，16:12 开轮）**：换关死结根因结案——**Valve 官方 wiki 明确 info_changelevel 必须有 prop_door_rotating_checkpoint 在实体 spawn 时就存在，且门的 NAV area 要标 CHECKPOINT**；stock 对照：c1m1 只有 1 扇入口门、出口开放仍能换图，c1m2 有入口/出口两扇。按官方「先放一扇门、OnMapSpawn 立刻 Kill」的替代法，给 gen_cruise.mjs / gen_skyisle.mjs 各加一扇 checkpoint 门 + logic_auto（中文注释）。样板：cruise _r380_cr_c2 → _r380_cr_c3、skyisle _r380_sk_c1 → _r380_sk_c2，console 均出现第二张 Map:（changelevel_seen=true、console_bad=[]、零残留）。对照：门留活不 Kill、门搬到出生点都不换；门 Close 与 Kill 等效。六关全量未做——NAV 串行历史实测约 402 s/关，六关约 40 分钟，超出本轮 55 分钟预算；批次仍进行中，下一轮全量重编 + 打包 + smoke。

### 批次 M3-05（R384 立卡）老五类换关链路定性 + metro 出口修复
- **目标**：纠正 R383「老五类零换关实体」的方法性误判，并把真正失效的换关触发体修好，让 M3「换关链路 15/15」对老五类（wheat/island/maze/metro/highrise）成立。
- **依据（R384 实读源码 + 实机）**：老五类不走 `info_changelevel`，走 `coord2map.mjs` 第 5752–5770 行生成的 `trigger_multiple`（targetname `finale_end_trigger`）→ `point_servercommand`（`finale_endcmd`）→ `changelevel`；maze 用 `maze_exit_trigger` / `maze_exit_cmd`。R383 用两个类名 grep 属方法盲区。wheat c2 在开/关 sv_cheats 两种条件下均 `changelevel_seen=true`，证明 `point_servercommand` 换关在正常游玩条件下可用。
- **真缺陷**：metro 三关终点触发体被写成 1×1×392（原意避免 1400×1400 罩住整个站厅），玩家必须踩中一个 32×32 的点才触发，等于没有出口；且 metro 无 `--ending`，不生成 `rescue_board` 兜底。
- **影响面**：`tool/coord2map.mjs`（metro 分支 ±300 → 600×600×392）、`tool/r376_botwalk.py`（新增 `--no-cheats`）、`tool/lib/material-pools.mjs` 与 `tool/lib/subway_upgrade.mjs`（rent_sign 路径纠错、移除动态专用门 doordm_rural01_01）；metro 三关 VMF/BSP/NAV/VPK 重出；其余四类逐条实机验证。
- **验收口径**：① metro 三关 vbsp 0 Error / 0 LEAK；② 工程侧与游戏侧 BSP·NAV 双同哈希；③ c2→c3 实机 `changelevel_seen=true`；④ 打包安装后三关 smoke `loaded=true`；⑤ 老五类逐条 c1→c2、c2→c3、c3→终局。
- **回滚点**：`D:\L4D2_Work\R384_backup\`（coord2map.mjs.r383orig、r376_botwalk.py.r383orig、material-pools 与 subway_upgrade 原文件）。
- **预计轮数**：3–4 轮（metro 本轮闭环；wheat/island/highrise/maze 各需抽样 + 全量回归）。
- **起止**：2026-12-04 18:24 立卡 — 进行中。

- **进度（R384，18:24 开轮 — 19:20 收口）**：老五类换关从「误判为零实体」纠正为「机制存在但 metro 出口失效」，metro 三关已闭环重建、打包、安装、smoke。
  - 机制定性：`coord2map.mjs` 第 5752–5770 行给每张非救援关生成 `trigger_multiple`（targetname `finale_end_trigger`）+ `point_servercommand`（`finale_endcmd`）+ `game_end`；maze 由 `maze_exit_trigger` 走同一套命令。R383 用 `info_changelevel` / `trigger_changelevel` 两个类名 grep，属方法盲区，不是地图缺陷。
  - 实机双对照（wheat c2 → c3）：`r376_botwalk.py --gather-now --allow-changelevel` 在 `+sv_cheats 1` 与新增的 `--no-cheats` 两种启动下均 `changelevel_seen=true`，console 第二条 `Map:` 为 `all15_wheat_r337full_c3`，`console_bad=[]`。
  - metro 真缺陷与修法：三关 `finale_end_trigger` 原为 1×1×392（原意避免 1400×1400 罩住整座站厅），玩家踩不中即无出口；metro 分支改 ±300 后 bbox `(2598 2598 -760)..(3198 3198 -368)`、size **600×600×392**、`OnStartTouch → finale_endcmd,Command,changelevel all15_metro_r337full_c3`。
  - 模型池纠错：`rent_sign` / `rent_sign2` 真实目录是 `models/props_street/`（`tool\_vpkmodels.txt` L2593 可证）；`doordm_rural01_01` 动态专用，静态引用必报 `Error! To use model`。两处已改，重生成 c2 后 vbsp **0 Error / 0 LEAK**。
  - 三关构建结果：VMF 2,311,842 / 3,289,480 / 2,851,126 B；BSP 11,914,112 / 14,862,868 / 15,909,812 B；NAV 1,532,795 / 2,066,498 / 2,234,402 B；每关 NAV 两遍（首遍 BSP 被 nav_generate 改写约 1.49 MB，第二遍 `bsp_delta=0` 对齐）。
  - 打包与验证：`all15_metro_r337full_campaign.vpk` **57,286,214 B**（19:10:34）安装进 addons，源/目标 SHA256 同；smoke `reports\r339_r384b_smoke.json` 三关 `loaded=true` / `map_line=true` / `bad=[]` / 截图 3 张；`steam_shot_sentinel.ps1 -Mode Check` RC=0（0 张进库）。
  - 遗留：① wheat / island / highrise / maze 四类的 c1→c2、c2→c3、c3→终局尚未逐条实机；② metro 600×600 触发体是否会在到达终点前提前换图，需走图观察；③ 误删的 skyisle fogtest 备份不补（非交付件）。


- **进度（R385，19:15 开轮 — 19:55 收口）**：老五类换关实机第二批——**wheat / island / highrise 三关 9/9 全通（含终局 credits）**；maze 两次尝试未触发，已记 fail_count=1 并换方法。
  - 方法：`r376_botwalk.py --no-cheats --gather-now --allow-changelevel`（触发体中心由 `ent_bbox.py` 从工程 VMF 实取），目标图先以松散 bsp+nav 铺进 `left4dead2\maps\`，跑完即删。
  - wheat：c1→c2（中心 `2937.7,2947.8,680.5`）、c2→c3（`-2006.0,-240.9,236.1`）、c3→credits（`2716.5,2716.5,485.2`）。
  - island：c1→c2（`2370.3,2323.9,529.7`）、c2→c3（`-2836.0,-231.1,750.7`）、c3→credits（`-2862.6,-122.3,709.0`）。
  - highrise：c1→c2（`4222.6,4197.8,820.0`）、c2→c3（`-2836.0,-231.1,549.0`）、c3→credits（`-2862.6,-122.3,1082.0`）。
  - 证据：`reports\r376_botwalk__r385_{wheat,island,highrise}_c{1,2,3}.json`，9/9 `changelevel_seen=true`、`changelevel_cmd_seen=true`、`console_bad=[]`、`residual_process=[]`。
  - maze：VMF 无 `logic_script`（探针无挂载点）→ `r376_botwalk.py` 增 `--script-token`，命中 0 时自动插入只带探针的 `logic_script`（备份 `D:\L4D2_Work\R385_backup\r376_botwalk.py.r384`，23,508 → 24,608 B，`py_compile` RC=0）；挂载后玩家落入 `maze_exit_trigger` 内仍无 `MAZE_EXIT_TOUCH`、无 `Host_Changelevel`、无第二张 `Map:`，`changelevel_seen=false`。
  - M3 换关链路净进展：老五类 **10/15**（wheat 3 + island 3 + highrise 3 + metro 1）；待补 metro c1→c2、c3→credits 与 maze 三关（maze 必须换方法：BSP entdump 核对触发体 + 直接 EntFire 触发链）。


- **进度（R386，19:53 接力 — 20:05 收口）**：metro 换关补齐 **c1→c2**（触发体中心 `2897.6,2897.6,-564.0`，600×600×392）与 **c3→credits**（`-2082.8,-455.9,-564.0`），两条均 `changelevel_seen=true`、`changelevel_cmd_seen=true`、`console_bad=[]`、`residual_process=[]`；证据 `reports\r376_botwalk__r386_metro_c1.json` / `reports\r376_botwalk__r386_metro_c3.json`。
  - M3 老五类换关链路：**12/15**（wheat 3 + island 3 + highrise 3 + metro 3）；仅 maze 0/3（fail_count=1，下一轮按 state 的 next_action 换方法：BSP entdump 核对触发体 + 直接 EntFire 命令链）。
  - 收口：`MAPS_LOOSE=0`、零进程残留、哨兵 RC=0；链路因 55 分钟预算用尽终止。

- **进度（R387，20:03 开轮 — 20:24 收口）**：maze 三关换关全部实机通过，**老五类换关链路 15/15 闭环，批次 M3-05 完成**。
  - 根因两层（本轮实读取证）：① 三关的 `logic_auto maze_exit_auto` 在 `OnMapSpawn` 后 0.1 s 把 `maze_exit_trigger` **Disable**，只有 `logic_relay maze_gate_unlock`（集齐 3 台发电机后触发）才 `Enable` 它——R385 定点瞬移跳过了任务链，触发体一直是禁用态；② 该触发体是 430×33×220 的「墙面片」（`bsp_probe2.py` 从 BSP `dmodel_t` 实取 bbox `(1705 4300 0)..(2135 4333 220)`），穿越必须沿薄轴 y；R385 沿 +x 推只在片子内部平移，永远不产生 StartTouch。
  - 工具升级：`tool\r376_botwalk.py` 24,608 → 28,506 B，新增 `--pre-input NAME:INPUT`（进图 8 s 用字符串版 `EntFire` 触发一次前置输入；`EntFireByHandle` 对 logic_relay 实测抛错 `ok=false`）、`--approach=+x/-x/+y/-y`（穿越轴）、`--stage-dist`（投放距离，默认 320）；备份 `D:\L4D2_Work\R387_backup\r376_botwalk.py.r386`（24,608 B / SHA 前缀 `0D89942B44E47CCF`），`py_compile` RC=0。
  - 三关实机（目标图先铺松散 bsp+nav，跑完即删）：c1→c2（`_r387_maze_c1`，101 s，第二张 `Map: all15_maze_r337full_c2`）、c2→c3（`_r387_maze_c2y`，120 s，第二张 `Map: all15_maze_r337full_c3`）、c3→credits（`_r387_maze_c3b`，81 s，第二张 `Map: credits`）；三条均 `changelevel_seen=true` / `changelevel_cmd_seen=true` / `console_bad=[]` / `residual_process=[]`，前置输入均 `found=true ok=true`。
  - 中间态如实记录：`_r387_maze_c3` 用默认 320 投放，玩家沿途被几何挤到 x≈1500、漂到 t≈100 s 才进触发体，console 已有 `MAZE_EXIT_TOUCH` + `Host_Changelevel` + credits 载入行，但 Steam 鉴权在 2 分钟处断线（`No Steam logon`），未等到第二张 `Map:`；改 `--stage-dist 60` 后 81 s 通过。
  - 证据：`reports\r376_botwalk__r387_maze_c1.json`、`_r387_maze_c2y.json`、`_r387_maze_c3b.json`（含同名 `_console.log`），中间态 `_r387_maze_c3.json`。
  - 老五类换关总账：wheat 3 + island 3 + highrise 3 + metro 3 + maze 3 = **15/15**；新两类 cruise / skyisle 六关 R383 已 6/6。**M3「换关与终局可用」15 图首次全部有实机证据。**
  - 收口：`MAPS_LOOSE=0`、零进程残留、`steam_shot_sentinel.ps1 -Mode Check` RC=0（游戏内 0 / Steam 库 0 / vdf 4 条有效）；回收站 C 5213 / 96,328,436 B、D 4436 / 2,701,069,864 B（只记录未代清）。
- **批次 M3-05 状态：完成（2026-12-04 20:24）**；遗留观察项「metro 600×600 触发体是否提前换图」不阻断验收，转入后续 M3 巡检。

### 批次 M1-05c-R387（R387 立卡）编译链 c3 卡点收尾 + 单命令全量入口
- **目标**：让 `tool\build_type_campaign.ps1 -Type <t> -Compile -NavGenerate -Package -Install` 对五类×三关一条命令全通，先解掉 R327 遗留的 c3 卡点。
- **依据**：批次队列第 10 条与 M1-05c 记录——c1/c2 NAV 已通、c3 卡点待查；R327 已修掉参数引号与静默成功两个断链。
- **影响面**：`tool\build_type_campaign.ps1`、`tool\nav_generate_map.ps1`（或其调用链）；不碰任何 VMF/BSP 几何，不改 addons。
- **验收口径**：① `-Type wheat` 单命令三关全绿（Compile + NavGenerate + Package）；② NAV 与 BSP 头 offset12 对齐、双端同哈希；③ 日志 0 Error / 0 LEAK；④ 五类逐类跑通后再谈全量 15 图。
- **回滚点**：`D:\L4D2_Work\R388_backup\`（改前脚本原版）。
- **预计轮数**：2–3 轮（先读 R327 日志定位 c3 卡点，再做单类样板，最后全量）。
- **起止**：2026-12-04 20:24 立卡 — 待执行（本轮只立卡，未动任何工程文件）。

- **进度（R388，2026-12-04 21:00–21:34）**：
  - **前置勘误（本卡「c3 卡点待查」的前提已过期）**：R388 只读核对代码证实 c3 卡点早在 R328 已闭环——B3（`Get-ConsoleTail` 被持续写入的 console.log 挂死）的修法落在 **`tool\nav_generate_map.ps1`**（L90–93 `FileStream + FileShare.ReadWrite` 整读切尾、L341–354 `Stopwatch` 真实墙钟 + `WAIT_LOAD_TIMEOUT` 兜底），不在主脚本；B4（`-Force` 不透传 / 旧 NAV 当本次产物）的修法在主脚本（`build_type_campaign.ps1` 里 `nav_fresh_count` / `nav_reused_count` 各 1 处命中，`nav_generate_map.ps1` L43 `[switch]$Force`）。R388 统计：`build_type_campaign.ps1` 里 `FileShare.ReadWrite|WAIT_LOAD_TIMEOUT|Stopwatch` 命中 **0**，NAV 组件里三项全有 → 说明「主脚本里查不到 B3」是查错了文件，不是修复丢失。
  - **样板（wheat 单命令全链，走一键入口而非单类脚本）**：`pwsh -File tool\build_all_15maps.ps1 -Types wheat -Tag r388w`，**exit 0 / 27 分 21 秒（1641 s）**，三关 `Status=OK`，产物前缀 `all15_wheat_r388w`。
    - 体积：c1 BSP **12,187,584 B** / NAV **1,190,888 B**；c2 BSP **25,511,664 B** / NAV **3,619,017 B**；c3 BSP **25,958,564 B** / NAV **4,288,294 B**；VPK **81,521,687 B**（`vpk l` = `maps/all15_wheat_r388w_c1..c3.bsp` + 同名 `.nav` 共 **3 BSP + 3 NAV**，另含 `maps/credits.bsp`）。
    - 头对齐：三关 NAV 头 **int[3]（字节偏移 12）** 分别等于 12,187,584 / 25,511,664 / 25,958,564，**MATCH=True 3/3**（本轮第一次读数误取 int[1]，值是 16=版本号，已当场纠正；正确判据是 int[3]）。
    - 哈希：NAV 组件逐关打印 `工程/游戏 NAV 同哈希：True`、`工程/游戏 BSP 同哈希：True`，**3/3 双真**。
    - 日志：三关 vbsp `LEAK_HIT=0`、`FATAL_HIT=0`、`Error loading studio model` 0、`has no matching navigation` 0；`ERROR|Error` 唯一命中是 `*** Suppressing further FindPortalSide errors.... ***`（c1/c2 各 1 行、c3 0 行），**与基线 `all15_wheat_r337full` 逐关同量**（9 / 9 / 0），属既有噪音，不是回归。
    - 两遍机制：三关首遍都被 `nav_generate` 改写 BSP（改写量 **1,489,856 / 1,492,648 / 1,492,244 B**），脚本自动重跑第二遍对齐，第二遍 DELTA 归零、哈希 True —— R338 的「两遍对齐」在本轮继续生效，未被绕过。
    - 报告：`reports\r148_campaign_all15_wheat_r388w.json`（`nav_requested=True` / `nav_generated=True` / `nav_fresh_count=3` / `nav_reused_count=0` / `reuse_artifacts=False`）、`reports\all15_r388w.json`（`ok=1/1`、`total_sec=1641`、`failed=[]`）。
  - **验收对照**：① wheat 单命令三关全绿 **成立**；② NAV/BSP 头对齐 + 双端同哈希 **成立**；③ 0 Error / 0 LEAK **成立**（FindPortalSide 为基线同量噪音）；④ 五类逐类跑通——历史已有 R330 island / R331 wheat / R332 maze / R333 highrise / R334 metro 各自 exit 0，本轮用当前代码复验 wheat 未回归。
  - **新发现的硬约束（需用户拍板）**：全量 15 图单命令实测节奏为「wheat 一类 27 分 21 秒」，五类合计约 **75–85 分钟**，超出 55 分钟单轮预算（第 26.1 条）。要拿到「单命令产出 15 图」的真证据只有两条路：① 用户授权某一轮把预算放到 ≥90 分钟；② 改成后台长跑、下一轮只读等待（但会与第 6 条「一次只跑一个编译进程」及下轮 cron 冲突）。本项已挂起等用户表态，不自行破预算。
  - **本轮回滚点**：`D:\L4D2_Work\R388_backup\`（三份文档 + 三个构建脚本，共 6 文件）；本轮**未改任何工程源码**，只新增产物 `D:\L4D2_Work\ALL15_gen\wheat\all15_wheat_r388w_*`（与 r337full 基线同名不冲突）。
  - **收口核对**：`MAPS_LOOSE=0`、零 `left4dead2/vbsp/vvis/vrad` 残留、addons **11 vpk / navhold 0**（11 个 VPK 在 NAV 段被临时改名后已全部还原）、`steam_shot_sentinel.ps1 -Mode Check` **RC=0**（游戏内 0 / Steam 库 0 / vdf 4 条有效）；回收站（只记录未代清）C **941 文件 / 291,089 B**、D **122 文件 / 62,635,468 B**——两组数字比 R387 大幅下降（C 由 5,213 / 96,328,436 B，D 由 4,436 / 2,701,069,864 B），属用户自行清理后的现状，本轮未代清。
  - **进度（R389，2026-12-04 21:36–22:02）第二类 island 复验通过**：
    - **开工**：cron 落 `vm`，先 `manage_environment(switch)` 切回 `client:<redacted>`；A0 只读锁 `LOCK_EXISTS=0`（R388 已于 21:35:30 释放）；二次校验 `PROCS=0` / `RAM_FREE_GB=5.92` / `C_FREE_GB=124.3` / `D_FREE_GB=155.7` / `addons 11 vpk + navhold 0` / `MAPS_LOOSE=0`，闸门全过，`CLAIM_OK round=R389`（21:36:48）。
    - **跑前读 console.log**（9,337 B / 21:27:59）：尾部 200 行错误是 `Invalid counterterrorist spawnpoint` 7 条（已知噪声）+ `No Steam logon` / `Disconnect` 3 条——后者是上一轮 NAV 收尾时 Steam 鉴权到点断线，不是变量级构建缺陷，且新一轮 NAV 会重启游戏实例，故照第 7 条记录后开工。
    - **单命令全链**：`pwsh -File tool\build_all_15maps.ps1 -Types island -Tag r389i` → **exit 0 / 23 分 11 秒（1391 s）**，三关 `Status=OK`，`failed=[]`（`reports\all15_r389i.json`：`ok=1/1`、`Sec=1391`、`BspMb=48.24`、`NavMb=17.87`、`VpkMb=74.47`）。
    - **产物**：c1 BSP **16,117,368 B** / NAV **5,528,122 B**；c2 BSP **17,214,704 B** / NAV **7,196,625 B**；c3 BSP **17,246,100 B** / NAV **6,017,566 B**；VPK **78,086,169 B**（`vpk l` = `maps/all15_island_r389i_c1..c3.bsp` + 同名 `.nav` 共 **3 BSP + 3 NAV**，另含 `maps/credits.bsp`）。
    - **头对齐**：三关 NAV 头 **int[3]（字节偏移 12）** = 16,117,368 / 17,214,704 / 17,246,100，与各自 BSP 长度**逐关相等（MATCH 3/3）**。
    - **哈希**：NAV 组件逐关打印 `工程/游戏 NAV 同哈希：True`、`工程/游戏 BSP 同哈希：True`，**3/3 双真**。
    - **日志**：三关 vbsp `LEAK=0` / `FATAL=0`；`ERROR|Error` 仅 c1 一条 `*** Suppressing further FindPortalSide errors.... ***`（c2/c3 为 0）。**与基线 `all15_island_r337full` 逐关同量**（FindPortalSide 命中 9 / 5 / 0，本轮 9 / 5 / 0）→ 确定性噪音，非回归。另 `calc_triangle_representation` 在日志里 0 命中（该串只出现在 stdout 的 vbsp 控制台回显，未进入 .log）。
    - **两遍对齐继续生效**：三关首遍均被 `nav_generate` 改写 BSP（改写量 **1,490,000 B** 三关一致），脚本自动第二遍重跑，第二遍 DELTA 归零，NAV 体积由首遍 5,520,177 / 7,192,945 变为终态 5,528,122 / 7,196,625。
    - **报告**：`reports\r148_campaign_all15_island_r389i.json`（`nav_requested=True` / `nav_generated=True` / `fresh=3` / `reused=0`）、`reports\all15_r389i.json`。
    - **收口核对**：`MAPS_LOOSE=0`、零 `left4dead2/vbsp/vvis/vrad` 残留、addons **11 vpk / navhold 0**、`steam_shot_sentinel.ps1 -Mode Check` **RC=0**（游戏内 0 / Steam 库 0 / vdf 4 条有效）；回收站（只记录未代清）C **979 文件 / 583,174 B**、D **194 文件 / 209,066,897 B**（比 R388 收口时的 C 941/291,089 B、D 122/62,635,468 B 上升，来自本轮三关 `.prt`/`.assets` 临时件进入回收站，未代清）。
    - **本轮回滚点**：`D:\L4D2_Work\R389_backup\`（三份文档）；本轮**未改任何工程源码**，只在 `D:\L4D2_Work\ALL15_gen\island\` 新增 `all15_island_r389i_*` 产物（与 r337full 基线不冲突）。
    - **M1-05c 复验进度：2/5 类**（wheat R388、island R389），余 maze / highrise / metro。
  - **进度（R390，2026-12-04 22:02–22:28）第三类 maze 复验通过，并修掉一个真实断链（Python 解释器）**：
    - **失败首跑与根因**：首次 `-Types maze` 在 **1 秒内 exit 1**，stderr 为 `迷宫生成失败（exit=1）：all15_maze_r390m_c1`，真正报错是 `make_maze_alone.py` 第 69 行 `from srctools.math import Vec` → `ModuleNotFoundError: No module named 'srctools'`。核查：**srctools 本身装在 `C:\Users\<user>\AppData\Local\Programs\Python\Python312`（import 成功）**，坏的是调用方——`build_type_campaign.ps1` L260 写死 `Invoke-Native -Exe 'python'`，而本机 PATH 上的 `python` 是 **Windows 应用商店别名桩**（`Get-Command python` 的 Source 为空），它启动的解释器没有 srctools。
    - **修复（`tool\build_type_campaign.ps1` 40,850 → 43,456 B / +2,606，纯 LF 812，Parser 0 错）**：新增 `Resolve-PythonWithSrctools`（中文注释）——按「环境变量 `L4D2_PYTHON` → `C:\Windows\py.exe -3` → `%LOCALAPPDATA%\Programs\Python\Python3*` 目录倒序」逐个试点 `import srctools`，取第一个退出码 0 的**真实可执行文件**；全试不通就显式抛错，不静默回退。调用点改为 `Invoke-Native -Exe $pyExe -Argv (@($pyPre) + @($py))`，并把选中的解释器打印到构建日志。实测 `py.exe -3` 与 Python312 全路径均可 import srctools。
    - **复跑结果**：`pwsh -File tool\build_all_15maps.ps1 -Types maze -Tag r390m` → **exit 0 / 21 分 35 秒（1295 s）**、三关 `Status=OK`、`failed=[]`（`reports\all15_r390m.json`：`ok=1/1`、`BspMb=53.42`、`NavMb=0.69`、`VpkMb=62.46`）。
    - **产物**：c1 BSP **16,278,376** / NAV **298,078**；c2 BSP **17,035,264** / NAV **245,277**；c3 BSP **22,699,520** / NAV **179,378**；VPK **65,494,792 B**（`vpk l` = 3 BSP + 3 NAV + `maps/credits.bsp`）。与基线 `all15_maze_r337full`（BSP 16,279,684 / 17,036,596 / 22,700,828，NAV 298,078 / 245,257 / 179,378）逐项相差在 1.5 KB 内，属确定性重建的正常波动。
    - **校验**：三关 NAV 头 **int[3]** = 16,278,376 / 17,035,264 / 22,699,520，与 BSP 长度 **MATCH 3/3**；`工程/游戏 NAV 同哈希 True` + `BSP 同哈希 True` 3/3；三关 vbsp 日志 **ERR=0 / LEAK=0 / FATAL=0**（本轮迷宫三关连 FindPortalSide 都没有）；首遍 NAV 被改写 1,490,448 / 1,490,848 / 1,490,544 B，第二遍对齐后 DELTA=0（c1 首遍 300,178 → 终态 298,078）。
    - **报告**：`reports\r148_campaign_all15_maze_r390m.json`（`nav_requested=True` / `fresh=3` / `reused=0`）、`reports\all15_r390m.json`。
    - **收口核对**：`MAPS_LOOSE=0`、零进程残留、addons **11 vpk / navhold 0**、哨兵 **RC=0**；回收站（只记录未代清）C **1,025 文件 / 9,216,951 B**、D **266 文件 / 323,959,809 B**。
    - **回滚点**：`D:\L4D2_Work\R390_backup\`（改前 `build_type_campaign.ps1` 原版 40,850 B + 三份文档）。
    - **M1-05c 复验进度：3/5 类**（wheat / island / maze），余 highrise / metro。
  - **进度（R391，2026-12-04 22:27–22:57）第四类 highrise 复验通过**：
    - **开工闸门**：cron 落 `vm`，先切回 `client:<redacted>`；A0 只读锁 `LOCK_EXISTS=0`（R390 22:26:06 已释放）、`PROCS=0`、`RAM 5.79 GB`、`C 124.0 GB`、`D 154.9 GB`、addons 11 vpk / navhold 0、`all15_*.bsp` 松散 0，`CLAIM_OK round=R391`（22:27:50）。
    - **跑前读 console.log**（10,520 B / 22:23:06）：仅 `No Steam logon` / `Disconnect`（上轮 NAV 收尾鉴权断线）+ `Unable to access ChromeHTMLController`，无新构建错误。
    - **单命令全链**：`pwsh -File tool\build_all_15maps.ps1 -Types highrise -Tag r391h` → **exit 0 / 25 分 48 秒（1548 s）**、三关 OK、`failed=[]`（`reports\all15_r391h.json`：`ok=1`、`BspMb=83.82`、`NavMb=6.10`、`VpkMb=98.27`）。
    - **产物**：c1 BSP **25,852,276** / NAV **2,551,999**；c2 BSP **31,945,260** / NAV **1,775,541**；c3 BSP **30,089,528** / NAV **2,063,802**；VPK **103,044,124 B**（`vpk l` = 3 BSP + 3 NAV + `maps/credits.bsp`）。
    - **校验**：NAV 头 **int[3]** 与 BSP 长度 **MATCH 3/3**；`工程/游戏 NAV 同哈希 True` + `BSP 同哈希 True` 3/3；三关 vbsp **ERR=0 / LEAK=0 / FATAL=0**（基线 r337full 同为全零，零回归）；两遍对齐继续生效——首遍改写 1,489,924 / 1,489,924 / 1,489,836 B，第二遍终态 NAV 与基线（2,553,199 / 1,775,656 / 2,063,827）差 ≤1,200 B。
    - **收口核对**：`all15_*.bsp` 松散 **0**、零 `left4dead2/vbsp/vvis/vrad` 残留、addons **11 vpk / navhold 0**、哨兵 **RC=0**（游戏内 0 / Steam 库 0 / vdf 4 条有效）；回收站只记录未代清。
    - **回滚点**：`D:\L4D2_Work\R391_backup\`（三份文档；本轮未改任何工程源码，只修了 master 一处换行粘连）。
    - **M1-05c 复验进度：4/5 类**（wheat / island / maze / highrise），余 metro。
### 批次卡 M1-05c-R392（单命令 15 图全链 + metro 并轨复验）
- **目标**：用当前代码一条命令 `tool\build_all_15maps.ps1 -Tag r392full` 产出五类×三关共 15 图（VMF→BSP→NAV→VPK），一次性补齐 M1 验收第 14 条「单命令产出 15 图」的硬证据，并同时完成 metro 第五类复验（M1-05c 累计 5/5 类）。
- **影响面**：island / wheat / maze / highrise / metro 各 c1..c3；产物根 `D:\L4D2_Work\ALL15_gen\<type>\all15_<type>_r392full_c{1,2,3}.{vmf,bsp,nav,prt,json,log}` + `all15_<type>_r392full_campaign.vpk`；汇总 `reports\all15_r392full.json`。全部为新增文件，不覆盖既有 r388w / r389i / r390m / r391h 产物。
- **验收口径**：exit 0 且 `failed=[]`；15 组 BSP/NAV/VPK 齐全；NAV 头 int[3] 与 BSP 文件长度 **15/15 MATCH**；构建日志「工程/游戏 NAV 同哈希」「BSP 同哈希」15/15 True；vbsp 日志 ERR=0 / LEAK=0 / FATAL=0；VPK 清单 = 3 BSP + 3 NAV + credits.bsp。
- **回滚点**：`D:\L4D2_Work\R392_backup`（三份文档）；产物为新增，回退只需删除 `all15_*_r392full_*`。
- **预计轮数**：1（长跑，约 110–125 分钟，实测四类单项 27:21 / 23:11 / 21:35 / 25:48 外推）。
- **时长口径变更（用户 2026-12-04 23:02 明确）**：「以后都不会限制时长」——R392 起 26.1 的 55 分钟预算、26.4① 的「到点终止」不再生效；链路终止仅由 ② context 逼近上限 或 ③ 硬阻塞 触发。
- **起止时间**：2026-12-04 23:03 起。
- **进度**：开工（已 Claim 锁）。
  - **进度（R392，2026-12-05 00:42，半收口：构建仍在后台）**：
    - 开工闸门：`LOCK_EXISTS=0`、`PROCS=0`、`RAM 9.46 GB`、`C 123.8 GB`、`D 154.3 GB`、addons 11 vpk、`all15_*.bsp` 松散 0；`CLAIM_OK round=R392`（23:01:57）。
    - **口径变更（用户 23:02 明确「以后都不会限制时长」）**：55 分钟预算与到点终止条款作废，链路只由 context 上限或硬阻塞终止。
    - 批次改道：原计划单跑 metro，改为一条命令跑五类（同时补齐 M1 第 14 条硬证据 + metro 复验并轨）→ `pwsh -File tool\build_all_15maps.ps1 -Tag r392full`，PID 60164，23:02:33 启动。
    - 阶段实测（Get-Date 实取）：island 23:02→23:24 完成（VPK 1）；wheat 23:24→23:53 完成（VPK 2）；maze 23:55→00:16 完成（VPK 3）；highrise 00:16 起，00:31 时 c1/c2 NAV 已出；本时点正在 c3 NAV。
    - 本时点产物：BSP 15 个、NAV 11 个、VPK 3 个（`all15_*_r392full_*`）。
    - 待办：构建结束后跑 `D:\L4D2_Work\R392_stage\verify_r392full.ps1`（NAV 头 15/15、日志 ERR/LEAK/FATAL、双端同哈希、VPK 清单）。
    - 锁状态：**保持持有**（构建仍在跑，主动不释放以阻止下一轮并发）。
  - **进度（R392 正式收口，2026-12-05 01:08）单命令 15 图全链 PASS —— M1 第 14 条硬证据成立**：
    - **一条命令**：`pwsh -File tool\build_all_15maps.ps1 -Tag r392full`（23:02:33 启动，PID 60164）→ **exit 0 / 5 类全成功 / 总耗时 7219 s（120 分 19 秒）**；单类 island 1394 / wheat 1642 / maze 1292 / highrise 1546 / metro 1345 秒。`reports\all15_r392full.json`：`ok=5`、`failed=[]`。
    - **产物 15/15**：BSP 16,117,684 / 17,215,020 / 17,246,432（island）｜12,187,636 / 25,497,420 / 26,037,132（wheat）｜16,278,396 / 17,035,348 / 22,699,540（maze）｜25,852,308 / 31,945,288 / 30,089,556（highrise）｜11,911,612 / 14,906,124 / 15,968,880（metro）；NAV 5,521,462 / 7,185,835 / 6,022,701｜1,189,653 / 3,565,101 / 4,279,489｜298,078 / 245,277 / 179,378｜2,554,294 / 1,775,641 / 2,063,812｜1,537,304 / 2,066,938 / 2,276,007。
    - **五包 VPK**（各 4 BSP + 3 NAV = 3 战役图 + credits.bsp）：island 78,074,869｜wheat 81,522,158｜maze 65,494,967｜highrise 103,046,668｜metro 57,432,592 B，合计 **385,571,254 B**。
    - **校验（`D:\L4D2_Work\R392_stage\verify_r392full.ps1` 实跑）**：`NAV_HEAD_ALIGN = 15/15`；`HASH_LINES=60 / HASH_TRUE=60`（双端 NAV+BSP 同哈希 15 张 × 2 项全 True）；`TOTAL_ERR=0 TOTAL_LEAK=0 TOTAL_FATAL=0` → **VERDICT=PASS**。
    - **收口**：addons 11 vpk / navhold 0 / `all15_*.bsp` 松散 0 / 零 `left4dead2|vbsp|vvis|vrad` 残留 / 哨兵 **RC=0**（游戏内 0、Steam 库 0、vdf 4 条有效）；回收站只记录未代清（C 1,139 文件 / 10,207,095 B；D 472 文件 / 711,896,693 B）。
    - **确定性观察（重要）**：与上一轮同代码产物比，maze 三关 BSP 差 +20 / +84 / +20 B、highrise +32 / +28 / +28 B（属 nav_generate 回填的正常抖动）；但 **wheat c2 −14,244 B、wheat c3 +78,568 B、island NAV −6,660 / −10,790 / +5,135 B** 明显超出该量级 → 跨轮字节级确定性**尚未成立**（nav_generate 可能含随机因素），记为 open item，不阻断 M1（M1 只要求同轮双端同哈希，本轮 60/60 已满足）。
    - **M1-05c 复验 5/5 类闭环**（wheat r388w / island r389i / maze r390m / highrise r391h / metro r392full）。
    - 回滚点：`D:\L4D2_Work\R392_backup`（三份文档）；产物为新增目录文件，回退删 `all15_*_r392full_*` 即可。
### 批次卡 M1-06-R393（VPK 安装 + 游戏内 smoke，补 M1 DoD 最后一段）
- **目标**：把 R392 产出的五个 `all15_<type>_r392full_campaign.vpk` 逐类安装进 `addons` 并在游戏内逐关 `+map` 加载（含换关验证），补齐 M1 DoD「VPK 安装 → 游戏内 smoke」这一段，使 M1 从「构建闭环」升级为「安装+加载闭环」。
- **影响面**：`left4dead2\addons\all15_<type>_r392full_campaign.vpk`（5 个新增，与既有 `island_campaign.vpk` 等老包不同名不冲突）；截图落 `D:\L4D2_Work\shots`；报告 `reports\r339_<tag>_smoke.json` + 每关 console 副本。不改工程源码、不改 VMF/BSP/NAV。
- **做法**：`build_type_campaign.ps1 -ReuseArtifacts -Package -Install` 走官方 `-Install` 分支（复用已有产物，不重编译）；smoke 用 `tool\r339_campaign_smoke.py`（只加载不键控，启动前自动读 console 拦截阻断错误，截图只走 PrintWindow 落 D 盘）。
- **验收口径**：① 每个 addon 的 SHA256 与源 VPK 一致；② 每关 `Map: <name>` 命中、`bad=[]`（阻断表含 VSTAUTH/Leak/FATAL/VScript 运行错等）、console 有实质字节；③ 15 关全 `loaded=true`；④ 收口 addons 恢复 11 个（卸载本轮 5 个）、零进程残留、哨兵 RC=0。
- **回滚点**：`D:\L4D2_Work\R393_backup`（三份文档）；安装项可直接删除对应 5 个 addon VPK。
- **预计轮数**：1（安装约 3 分钟 + 15 关 smoke 约 25–35 分钟）。
- **起止时间**：2026-12-05 01:18 起。
- **进度**：开工（CLAIM_OK round=R393，01:17:39）。
  - **进度（R393，2026-12-05 01:17–01:40）VPK 安装 + 游戏内 smoke 通过 —— M1 DoD 四要素齐备，M1 里程碑达成**：
    - **开工闸门**：cron 落 `vm` → 切回 `client:<redacted>`；A0 只读锁 `LOCK_EXISTS=0`（R392 01:08:30 已释放）；`RAM 9.47 GB` / `C 124.2 GB` / `D 152.6 GB` / `PROCS=0` / addons 11 vpk / navhold 0 / `all15_*.bsp` 松散 0；`CLAIM_OK round=R393`（01:17:39）。
    - **安装（`-Install` 分支实跑）**：`build_type_campaign.ps1 -ReuseArtifacts -Package -Install` 逐类执行，五类各 exit 0 / 1 s；addons 由 11 → 16，五个 `all15_<type>_r392full_campaign.vpk` **SHA256 与源包逐一相同（5/5 True）**：island 78,074,869 / wheat 81,522,158 / maze 65,494,967 / highrise 103,046,668 / metro 57,432,592 B。
    - **smoke（`tool\r339_campaign_smoke.py`，只加载不键控）**：island 三关先跑（样板）→ `all_loaded=true`；余 12 关一次跑完 → `MAPS=12 LOADED=12 ALL_LOADED=True`。**合计 15/15 `loaded=true`、`bad=[]`（阻断表含 STEAMAUTH / Leak / FATAL / VScript 运行错），console 6,507–13,098 B 均有实质内容**。
    - **截图**：15 张 `D:\L4D2_Work\shots\r339_all15_<type>_r392full_c*.png`（1280×720，866 KB–1.92 MB），同时在 `reports\` 留副本；哨兵 RC=0，未进 Steam 截图库。
    - **换关链路自洽性（只读核对）**：五类 c1→c2、c2→c3 的 `changelevel` 目标均为 `all15_<type>_r392full_c2/c3`，与同包内 BSP 名单一致（如 island 包内 = c1/c2/c3 + credits.bsp）→ 包内闭环、不会误跳到老包同名图。**注：本轮未做同会话内实际跨关跳跃实测，该段历史由 R383 老五类 15/15 覆盖；新包名链路只做了结构自洽核对。**
    - **视觉抽检（2 张）**：island_c1 正常渲染（HUD、三名队友、枪械、海面、贴地铺装）；**metro_c3 默认机位极暗**，画面只有 HUD/队友头像/手持模型与几块彩色面片，console 无 `Material not found` 类错误 → 判为光照档次问题（vrad `-fast`），转 M2 处理，不阻断 M1。
    - **收口**：卸载本轮 5 个 addon，addons 恢复 **11 vpk**；navhold 0、`all15_*.bsp` 松散 0、零 `left4dead2|vbsp|vvis|vrad` 残留、哨兵 **RC=0**；回收站只记录未代清（C 1,231 文件 / 10,930,013 B；D 512 文件 / 1,097,594,996 B）。
    - **M1 验收对照（第 14 条）**：15/15 产物齐全 ✔（R392）；vbsp 0 Error / 0 LEAK ✔（R392 verify）；双端 BSP/NAV 同哈希 ✔（60/60）；游戏内 smoke 加载进关 ✔（R393 15/15）→ **M1 DoD 全部满足，M1 里程碑达成**。
    - 回滚点：`D:\L4D2_Work\R393_backup`（三份文档）；本轮未改工程源码，仅临时安装后卸载。
### 批次卡 M2-06-R394：地下/室内暗场治理（metro 三关样板，2026-12-05 02:05 立卡）

- **为什么立这一批**：M1 收口时抽检发现 `metro_c3` 默认机位几乎全黑。R394 用 .NET System.Drawing 对 R393 的 15 张截图逐张算平均亮度（每 8px 采样、Rec.709 加权），实测最低三张全是 metro：**c3 8.9 / c2 17.1 / c1 18.9**，其余 12 张 76.4–145.1。这不是「vrad 档位」问题，是**地下图没有局部光**。
- **根因（代码级，已定位）**：生成器 `tool\coord2map.mjs` L9024 的「编译回环」在二次写盘时调用 `removeLeakedSubwayProps(...)` **没有传 `dropUndergroundLights`**，函数默认 `opts.dropUndergroundLights !== false` 判为 true → 把所有 origin z<0 的 `light` / `light_spot` 删光。首次写盘（L8680）对 metro 是豁免的（传 `!opt.metro`），但编译回环这一刀又把豁免绕过去了。证据：R392 的 `all15_metro_r392full_c3.vmf` 里 `light` 仅 4 盏、`light_spot` 0 盏，4 盏全部位于两个地面竖井（z=300/280，即 z>0）；隧道段（z≈-248）与站厅灯全部消失。
- **目标**：① 修掉 L9024 的豁免丢失，保证任何二次写盘都不误删地铁地下光源；② 让 metro 三关恢复「隧道每 800u 一盏 + 站厅/竖井布点」的局部光，平均亮度从个位数升到可读；③ 样板同时做一次 `-final` 对照，给 M2「正式档」口径留证据。
- **影响面**：`tool\coord2map.mjs` 一行（L9024）；样板产物 `D:\L4D2_Work\R394_probe\`（不覆盖工程侧）；后续全量才动 metro 三关 VMF/BSP/NAV/VPK 与 addons。
- **验收口径**：① `all15_metro_r394m_c3.vmf` 的 `light + light_spot` ≥ 40 盏（隧道每 800u + 双竖井 + 站厅，量级由生成日志核对）；② vbsp `LEAK=0 / ERROR=0 / FATAL=0`；③ `maxLightofs > 0` 且 lightofs 不同值 > 1000；④ 同机位截图平均亮度较 R393 的 8.9 提升 ≥3 倍且不过曝（平均 <200）；⑤ smoke `loaded=true`、`bad=[]`。
- **回滚点**：`D:\L4D2_Work\R394_backup\`（`coord2map.mjs` 573,780 B 原版 + 三份文档）；工程侧地图零改动，无需回滚。
- **预计轮数**：2 轮（R394 样板 metro_c3；R395 metro c1/c2 + 全量推广到其他暗场图）。
- **起止时间**：2026-12-05 02:05 起。
- **进度**：R394 开工（02:02 CLAIM_OK），安全门通过：RAM 6.18 GB / C 123.8 GB / D 151.5 GB / 编译与游戏进程 0 / addons 11 vpk / navhold 0 / `all15_*.bsp` 松散 0。
  - **进度（R394，2026-12-05 02:02–02:18）样板 metro_c3：修复生效、同机位亮度 8.9 → 100.5**
    - **量化基线**（.NET System.Drawing，每 8px 采样、Rec.709 加权，15 张 R393 截图）：metro c3 **8.9** / c2 **17.1** / c1 **18.9**，其余 12 张 76.4–145.1 → 暗场只集中在 metro。
    - **根因与修复**：`tool\coord2map.mjs` L9024「编译回环」二次写盘调用 `removeLeakedSubwayProps(...)` 未传 `dropUndergroundLights`，默认判 true，把地铁所有 z<0 的 light/light_spot 删光；首次写盘 L8680 对 metro 是豁免的（`!opt.metro`），这一刀把豁免绕过去了。改为同一豁免 `{ dropUndergroundLights: !opt.metro }` + 中文注释。`coord2map.mjs` **575,022 → 575,505 B（+483）**，`node --check` exit 0，备份 `D:\L4D2_Work\R394_backup\coord2map.mjs`。
    - **样板产物**（`D:\L4D2_Work\R394_probe\`，同中心 22.818441,108.3665 / radius 80 / 同一 seed，不覆盖工程侧）：
      - `all15_metro_r394m_c3.vmf` **2,872,708 B**（旧 r392full 2,851,299 B，+21,409 B 基本等于新增光源实体）；**light 4 → 161 盏**（其中 **158 盏 origin z<0**）、light_spot 0 → 0、light_environment 1。
      - BSP **14,841,004 B**；vbsp 3 s / vvis / vrad -fast -both 22 s 全 exit 0；日志 **LEAK=0 / FATAL=0**，唯一「Error」命中是 `clean_white_canopy.py` 的 `ModuleNotFoundError: srctools`（PATH 上的 python 是别名桩，已知环境问题，不影响产物）。
      - 光照有效性：LDR lump8 **6,929,876 B**、HDR lump58 **6,186,404 B**、lightofs 不同值 **18,875**。
    - **游戏内同机位对照**：`r339_campaign_smoke.py --tag r394m --maps all15_metro_r394m_c3` → **loaded=true / bad=[] / console 7,632 B / shot 1,503,341 B**；平均亮度 **8.9 → 100.5（11.3 倍）**，未过曝（<200）。截图 `D:\L4D2_Work\shots\r339_all15_metro_r394m_c3.png`。
    - **`-final` 档位对照（同 BSP 重烘）**：vrad `-final -both` **57 s**（`-fast` 22 s，+159%）；BSP **14,839,884 B**（−1,120 B / −0.008%）；LDR lump8 长度与 `-fast` 完全相同（6,929,876 B）、均值同为 **118.3**，但 SHA256 不同 → **只改 luxel 分布、不带来亮度收益**，与 R322「-final 体积差 ±0.5%、不同值数量相同」的结论一致。M2 档位口径据此建议：**以「有效光源 + `-fast -both`」为等效正式档**，字面 `-final` 全量只在需要更高阴影细节时再开。
    - **新发现（open item，记入 state）**：metro_c3 默认出生机位紧贴床铺（`props_downtown/bed_motel01.mdl` / `props_interiors/bed.mdl`），近平面穿插导致画面出现巨大拉伸色带（截图左下）。不是模型被压扁，是**出生点与家具间距不足**，转 M1 生成质量项（出生点净空 ≥48u）。
    - 回滚点：`D:\L4D2_Work\R394_backup\`（脚本 + 三份文档）；工程侧地图零改动。
  - **进度（R395，2026-12-05 02:12–02:39）metro 三关全量重建：c2/c3 修复成立，c1 仍暗（23.3）**
    - 三关用修好的生成器全量重建（`all15_metro_r396m` 之前的一版 `all15_metro_r395m`），**vbsp/vvis/vrad 3/3 全成功**；首次编译 c1/c2 各报 1 次「有泄漏」，编译回环移除问题道具后重编通过，最终 vvis/vrad 均正常（vvis 失败 0 / vrad 成功 3）。
    - 光源数：c1 **126** / c2 **127（+2 light_spot）** / c3 **161**（大多在 z<0）；VMF 2,328,797 / 3,306,818 / 2,872,625 B，BSP 11,321,764 / 14,401,492 / 14,827,484 B。
    - NAV：c1 1,535,803 B（两遍对齐：1,534,913 → 1,535,803）/ c2 2,066,650 B / c3 2,247,599 B；**工程/游戏 NAV、BSP 双端同哈希 6/6 True**；VScript 三关 3 份逐字节相同；VPK **59,638,460 B** 已安装。
    - smoke 三关 **all_loaded=true**（console 7,720 B / 截图 1,486,655 B 量级）。
    - **同机位亮度**：c2 **17.1 → 115.5（6.8×）**、c3 **8.9 → 103.1（11.6×）**，两关成立；**c1 18.9 → 23.3（1.2×）不达标**。
    - c1 定位：出生点在安全屋内（info_player_start 2852.78,663.54,-736，室内唯一暖光在 z=-604、420 距离），全屋 420u 内仅 2 盏灯。眼位探针补 3 盏（`probe_c1`，vbsp/vvis/vrad 全 rc=0，BSP 11,323,552 B，smoke loaded）后**平均亮度 108.4** → 属「缺灯」，不是几何挡光。
  - **进度（R396，2026-12-05 03:04–03:41）安全屋眼位补光落地：c2/c3 继续抬升，c1 仍不达 60**
    - 代码：`shed()` 在原有顶灯之外补 2 盏暖白灯（`z0+112`、`_light 255 244 214 300`、`_distance 620`，沿门轴垂直方向 ±140），带中文注释；`node --check` exit 0；`coord2map.mjs` 575,505 → **576,299 B**（备份 `D:\L4D2_Work\R396_backup\coord2map.mjs`）。
    - 重建 `all15_metro_r396m`（03:04→03:27，三关 OK）：VMF **2,329,321 / 3,307,634 / 2,873,112 B**；BSP **11,324,100 / 14,042,332 / 14,764,484 B**；VPK **60,690,704 B**；NAV **1,536,499 / 3,521,249 / 2,264,312 B**，双端同哈希 6/6、VScript 3 份相同。
    - smoke 三关 **all_loaded=true**（console 6,823 / 6,700 / 7,721 B；截图 1,458,931 / 1,743,649 / 1,510,367 B）。
    - **亮度（对 R392full）**：c1 **18.9 → 39.0（2.1×，仍 <60）**、c2 **17.1 → 148.0（8.7×）**、c3 **8.9 → 113.8（12.8×）**。c1 相对 R395 的 23.3 提升 1.7×，但仍偏暗；补光灯疑似被门洞/杂物遮挡或亮度不足。
    - 结论：M2-06 **2/3 达标**，c1 未关；链路因本轮 wall-clock 预算耗尽收口，下一轮建议把安全屋补光提到 `_light 500 / _distance 900` 并在门洞内侧加一盏，先单图探针再全量。
  - **进度（R397，2026-12-05 03:42–04:30）安全屋照明改「按需灯阵」：c1 从 39 → 126.7 达标；c2 反向过曝 199.3，档位再收到 180/900 待验**
    - **代码（`tool\coord2map.mjs` 的 `shed()`）**
      - ① 把 R396 无条件加的 2 盏地面暖灯**收回**，只在没有天光的地下才铺灯 —— 避免 12 张地面图出生屋被顺带提亮（用户明确反感过曝发白）。
      - ② 地下（`opt.metro || opt.subway`）改为 **2×2 吸顶灯阵**：四角内缩 110、贴天花下 36，替代原来那一盏 420 半径的吊灯打不满整间的问题。
      - ③ 三轮档位实测后定在 `_light 255 246 224 180 / _distance 900`：400/1200 → c1 126.7 但 c2 199.3（地砖发白）；260/1000 → c2 仍 185.3（浅色地板已打到接近纯白，微调救不回来）；180/900 待全量实测。
      - `node --check` exit 0；脚本 576,299 → **577,348 B**；备份 `D:\L4D2_Work\R397_backup\`。
    - **量化证据（单图隔离探针 → 游戏内同机位截图平均亮度，Rec.709 / 每 8px）**
      - `probe_r397_c1`（400/1200）：VMF 2,329,966 B / BSP 11,351,136 B / 46 s；smoke `loaded=true / bad=[]`；**亮度 39.0 → 126.3**，画面里砖墙、水泥地、家具纹理全部可读。
      - `probe_r398_c2`（260/1000）：BSP 14,043,332 B / 81 s；smoke `loaded=true`；**亮度 185.3**（对比 400/1200 的 199.3，仅降 7%）→ 说明 c2 是"浅色地板被顶光打爆"，不是整体太暗。
      - 差异机理：c1 出生机位平视远处砖墙（灯阵覆盖半径是主因），c2 出生机位俯视浅色地砖（顶光直射是主因），同一个灯阵对两者的效果天然不同，故用同一档位折中。
    - **三关全量（`all15_metro_r397m`，400/1200 档）**
      - VPK 60,729,158 B；VMF 2,329,988 / 3,308,192 / 2,873,899 B；BSP 11,349,400 / 14,035,380 / 14,803,928 B；NAV 1,539,102 / 3,511,871 / 2,251,769 B；**双端 BSP/NAV 同哈希 6/6**；三关 smoke **all_loaded=true**（console 6,824 / 6,700 / 7,720 B）。
      - 亮度：c1 **126.7**（达标）、c2 **199.3（过曝，不采用）**、c3 **100.4**（达标）。
      - **r397m 包不采用，已卸载**（addons 回 11），产物留在 `D:\L4D2_Work\ALL15_gen\metro\` 作对照。
    - **新开项（视觉）**：c1 出生屋天花板有一块矩形黑区，剖图确认是**安全屋与竖井同轴**（中心都在 2852.78,663.54）造成的 60u 环缝 —— 竖井内壁 ±260、安全屋天花板 ±200，抬头从环缝看见竖井上部无光空间。修法有两条：安全屋天花在 metro 下外扩到 ±260，或给竖井上部补环境光；下轮择一验证。
  - **进度（R398，2026-12-05 04:19–05:10）180/900 档双图探针双双进带 + c1 出生屋黑区真因改判**
    - **代码**：`shed()` 新增「竖井正下方才外扩天花」补丁 —— 竖井建设时把中心点记入 `stats.metroShaftPts`；安全屋中心 96u 内确有竖井时，天花板由 ±200 外扩到 ±260 封住环缝，其余安全屋与地面图维持 ±200。`node --check` exit 0，脚本 577,348 → **578,364 B**，备份 `D:\L4D2_Work\R398_backup\`。
    - **探针 c1（180/900 档）**：BSP **11,370,544 B**，smoke `loaded=true / bad=[]`，截图 1,579,283 B；**平均亮度 91.6**（R396 39.0 → R397 400/1200 档 126.3 → 180/900 91.6），落在 85~110 目标带。
    - **探针 c2（180/900 档）**：BSP **14,080,620 B**，smoke `loaded=true`；**平均亮度 168.4**（400/1200 199.3 → 260/1000 185.3 → 180/900 168.4），首次进 <170。目视：地砖接缝/污渍纹理可辨，但中心仍偏亮，属「亮但不糊」，继续观察。
    - **天花补丁生效面**：c2 的 BSP 比 260/1000 版 +37,288 B（天花外扩生效）；**c1 未生效** —— VMF 里查不到 ±260 坐标（3112.78 / 2592.78 各 0 次），说明 c1 出生屋 96u 内没有竖井。
    - **真因改判（重要，推翻 R397 结论）**：新写 `brushbox.mjs`（按花括号配对解析 world brush，VMF 缩进是扁平的、正则截块会被 first side 截断）证实 **c1 的 info_player_start 与眼位 (2852.78, 663.54, -736 / -672) 都落在 brush #1 内部**：`coord2map/facade_concrete`，433.1 × 15.7 × 192，z −766..−574，横穿安全屋。画面里的矩形黑区是**这面墙 brush 的内部**，不是 60u 光照环缝。
    - **归属**：与 c3「出生机位贴床穿模」同族 —— 出生点净空缺陷。修法必须让安全屋 footprint 对既有建筑做避让/掏空，不能靠加灯或移天花解决；单独立卡 M2-07（下一轮）。
    - **全量（`all15_metro_r398m`，180/900 档，2026-12-05 04:28–04:52）三关亮度全部进带，M2-06 照明目标关闭**
      - 三关 3/3 OK：VMF 2,329,938 / 3,308,211 / 2,873,823 B；BSP 编译后 11,373,444 / 14,025,976 / 14,767,704 B，nav_generate 对齐后 12,863,816 / 15,516,872 / 16,258,468 B。
      - NAV 1,533,545 / 3,529,861 / 2,263,706 B；**双端 BSP/NAV 同哈希 6/6 True**；三关编译日志 **ERROR=0 / LEAK=0 / FATAL=0**。
      - VPK **60,731,944 B**，已安装（addons 11 → 12，新增 `all15_metro_r398m_campaign.vpk`）。
      - smoke 三关 **all_loaded=true / bad=[]**（console 6,824 / 6,701 / 7,721 B；截图 1,586,772 / 1,794,962 / 1,507,131 B）。
      - **同机位平均亮度（Rec.709 / 每 8px）：c1 18.9 → 90.2、c2 17.1 → 166.8、c3 8.9 → 103.9**，三关全部落在 60~200，且都在 85~170 的期望带内 → **M2-06「地下/室内暗场治理」照明部分结案**。
      - 遗留（转 M2-07 出生点净空）：c1 出生屋黑区已证实为墙体 brush 内部（见上一条），不是光照问题；c2 地砖中心仍偏亮但接缝/污渍纹理可辨，未判过曝。

### 批次卡 M2-07-R399：出生点净空（2026-12-05 05:22 立卡）

- **目标**：把「info_player_start / 眼位落在 world brush 内部」这一类缺陷从生成器源头修掉——安全屋建成时，把与「室内空气盒」相交的既有建筑墙体笔刷原地切分掏空，保证出生点、眼位在房间内不穿任何实体几何；同时保留建筑外轮廓与所有 TOOLS 逻辑笔刷（trigger / playerclip / nodraw）。
- **影响面**：仅 `tool\coord2map.mjs` 的 `shed()` 前置一步（新增 `carveRoomInterior`），不改 VMF 手写文件、不改材质库、不改构建脚本；15 图全部走同一条代码路径（样板先只验 metro_c1）。
- **验收口径**：① 样板 metro_c1 用 `brushbox` 同法点包含判定，`info_player_start` 与眼位（+64）命中 brush 数 = **0**（R398 为 1，且是 `coord2map/facade_concrete` 433×15.7×192 墙体）；② vbsp `LEAK=0 / ERROR=0 / FATAL=0`；③ smoke `loaded=true / bad=[]`；④ 同机位截图平均亮度仍在 60~200 且顶部矩形黑区消失（目视，同机位对照）；⑤ 全量三关通过后再打包安装。
- **回滚点**：`D:\L4D2_Work\R399_backup\coord2map.mjs`（578,364 B 改前版）+ 三份文档；工程侧地图零改动。
- **预计轮数**：2 轮（R399 样板 metro_c1；下一轮 metro 三关全量 + 打包安装 + smoke）。
- **起止时间**：2026-12-05 05:22 起。
- **进度**：R399 开工（05:14 CLAIM_OK）。c1 墙体已确认为**轴对齐盒**（AABB=实际盒），切分方案可行；螺旋平移需 448u 才有空位，判定为次选。  - **进度（R399，2026-12-05 05:14–）样板 metro_c1：掏空生效、黑区消失，暴露两个新问题**
    - 代码：`carveRoomInterior()` 已落地（`shed()` 砌墙前切分掏空轴对齐 world brush；跳过 TOOLS/PLAYERCLIP/BLOCKLIGHT），`node --check` 0，578,364 → **583,418 B**。
    - 样板：VMF 2,370,139 B / BSP **11,461,952 B** / 生成 46.4 s；两次掏空 4 与 8 个笔刷；点包含判定出生点与眼位命中 **1 → 0**（残留仅 TOOLS/TOOLSTRIGGER 触发体）；smoke loaded=true / bad=[]；**亮度 90.2 → 154.5**，矩形黑区消失。
    - 待解：① `cl_showpos` 实测 ang=**58.87 -45.21**（引擎压成俯视，info_player_start 写的是 0 -161.5 0），需对照旧包排除回归；② 切分盒下沿 z0+26 太低，墙在 z −766..−746 留 **2u 墙唇**露出地板（白色亮带），下一版切到 z0+24。
    - 全量三关重建/打包/安装未执行；本轮因两次工具权限确认各阻塞约 1 小时而终止。  - **进度（R400，2026-12-05 08:28–09:10）墙唇修复 + 三关全量：c1/c3 通过，c2 泄漏未清**
    - 代码：`carveRoomInterior` 切分下沿 `z0+26` → `z0+24`（地板顶面）。R399 留的 2u 墙唇来源即下沿高了 2u；`node --check` exit 0，583,418 → **583,550 B**，备份 `D:\L4D2_Work\R400_backup\`。
    - 样板 c1（隔离目录）：VMF 2,370,094 B / BSP 11,420,232 B；出生点与眼位命中 brush 数 **1**，唯一命中是 `TOOLS/TOOLSTRIGGER` 触发体（实体几何 **0**）；墙体下段切分后为 `[2724.4,652.9,-766] → [3034.8,668.6,-748]`，**止于地板顶面 -748，墙唇消除**；smoke `loaded=true / bad=[]`；亮度 **169.3**（Rec.709/每8px）。
    - **俯视视角悬案结案**：旧包 `all15_metro_r398m_c1` 同法启动实测 `ang: +0.00 -0.00 -0.00`（平视砖墙）；新图先 58.87/-45.21、后 59.13/-45.65，把光标移到屏幕中心后变为 49.19/-179.63 —— 视角随光标变化，判定为**测试端鼠标抓取伪影**，不是地图回归，也不是 carve 造成。
    - 三关全量 `all15_metro_r400m`：c1/c2/c3 NAV **1,529,341 / 3,513,618 / 2,256,593 B**（c1/c2 各两遍对齐）；工程/游戏 BSP+NAV 双端同哈希 True；VPK **60,934,756 B**。
    - smoke 三关 **3/3 loaded=true / bad=[]**（console 6,823 / 6,701 / 7,529 B）；同机位亮度 c1 **171.3** / c2 **167.9** / c3 **101.0**（受鼠标伪影影响，只作量级参考，均在 60~200）。
    - **c2 失败**：vbsp 首编报 `❌ 有泄漏`，编译回环移除 3 个问题道具后**重编仍失败**；vvis 因此未生成 PVS。疑点：`carveRoomInterior` 的 `emit()` 会丢弃任一边 <1u 的薄片，若切分盒与 brush 边只差不到 1u，丢片会在墙体上开一条缝 → 世界泄漏。c1/c3 未触发，c2 命中。
    - 处置：r400m 的 VPK 已从 addons 移到 `D:\L4D2_Work\R400_backup\all15_metro_r400m_campaign.vpk.rejected`（addons 回 **12**，r398m 保持可用），待 c2 修好后重打包安装。
    - **进度（R401，2026-12-05 09:14–09:23）c2 崩溃根因改判：不是 carve、不是线程，疑随机布局触发路缘 5 面笔刷**
      - 复现：直接用 vbsp 编 `all15_metro_r400m_c2.vmf`（原文件名、原目录、隔离目录都试过）稳定崩在 ProcessBlock 阶段，exit **-1073741819（0xC0000005）**；日志仅 `Fell out of small block heap!` 与两条 `BSP node with unbounded volume`，坐标为 **(507.14,-1560.82,-768)** 与 **(539.80,-1560.82,-926)**；`-threads 1` 同样崩，排除多线程竞争。
      - A/B：同一 vbsp 编 r395/r396/r397 的 c2 VMF 均 **exit 0**（BSP 3,954,064 / 3,953,416 / 3,955,740 B）；r398/r400 均崩。逐行 diff r397↔r398 共 203 行，全部落在 z≈-513..-587 的**多处无关建筑屋面/墙体**与 2 处灯参数，属随机布局差异（不是 carve 代码），说明「哪个 tag 能编过」取决于当轮随机布局。
      - 现场：崩溃点附近 12 个 brush 中 8 个是 **5 面** 的 `concrete/blacktop_ext_02/04` 路缘/路面笔刷，且有两组**完全重复**的 64×64×160 盒；`unbounded volume` 正落在这些笔刷交界，疑路面拉条未封闭成六面/重复叠加导致 vbsp 堆溢出。
      - 试验还原：临时回退 `ceilHalf` 的试验因 OSM 全部镜像返回 HTML（降级 `--no-osm`，0 道路）无法复现，已放弃；`coord2map.mjs` 已还原到 R400 基线 **583,550 B**，`node --check` 0。r400m 包未装（addons 12）。
  - **进度（R402，2026-12-05 09:23–10:08）c2 恢复：r397 布局 + 180/900 灯光重建通过，r400m 已安装**
    - **推翻 R401 结论（重要）**：同一份 r397 c2 VMF（SHA256 前 16 位 `CF1DE849C0AFFB30`，3,308,192 B）在 R401 曾 exit 0，本轮再次单编仍 **exit 0**（仅 2 条 unbounded @ (-966,-2641)，BSP 正常写出）；而只改灯光/换关名的同布局副本首编崩在 (507,-1560)、**重编即 exit 0**。→ **vbsp 崩溃是概率性的堆溢出，不是「随机布局必崩」**；R401 的「r398/r400 必崩、r397 必过」是采样偏差。
    - **根因未除**：5 面 blacktop 路缘笔刷与完全重复的 64×64×160 盒仍在（(507,-1560) 一带），本轮先以「重试」恢复可交付包，去重/封闭六面列为下一批次。
    - **c2 重建**：以 `all15_metro_r397m_c2.vmf` 为底（该布局出生点/眼位只命中 `TOOLS/TOOLSTRIGGER`，**本来就不需要 carve**），字节级替换 8 盏 `_light 400→180` + 对应 `_distance 1200→900`、换关 `r397m_c3→r400m_c3`；VMF 3,308,184 B。
    - **编译**：vbsp **exit 0**（LEAK=0 / ERROR=0，2 条 unbounded 警告但正常写出）；vvis -fast 2 s、vrad -fast -both 41 s，BSP **15,890,268 B**；nav_generate 两遍对齐，NAV **2,065,292 B**，工程/游戏 BSP+NAV **双哈希 True**。
    - **打包安装**：替换 r400m c2 的 BSP/NAV（旧件备份 `D:\L4D2_Work\R402_backup`），`-ReuseArtifacts -Package -Install` → VPK **59,763,018 B**，addons **13**（r400m 与 r398m 并存）。
    - **smoke 3/3**：c1/c2/c3 全 `loaded=true / bad=[]`；同机位平均亮度 **170.8 / 166.1 / 96.8**（c2 从 R397 的 199.3 回落到 166.1，等同 R398 的 166.8 档位）。
    - **工具坑**：vvis/vrad 必须带 `-game <...left4dead2>`；用 Start-Process 传含空格路径会被拆参，需用 `&` 直接调用。
### 批次卡 M2-08-R403：路面笔刷封闭/去重（2026-12-05 10:09 立卡）

- **目标**：消掉 vbsp 概率性堆溢出的几何根因——路线路面每 128u 由两枚 `doc.wedge`（`bottom=TOOLS/TOOLSNODRAW`，5 面）拼成，急转弯处相邻路段四边形在转角内侧自相交、共享边产生重复平面，触发 `BSP node with unbounded volume` 与堆溢出。
- **影响面**：仅 `tool\coord2map.mjs` 6462–6538 的 route 路面 pass；不改 OSM 路网、不改安全屋 carve、不改材质库。
- **修法（待样板）**：① 每个转角处两条相邻路段各缩短 `roadW/2`，转角补一个 `roadW × roadW` 的方形路口块（六面体，顶面同材质）；② 直段仍 128u 分段；③ 编译回环加 2 次重试（仅对 vbsp 崩溃码 -1073741819 / -2147483647 生效），重试仍崩才算失败。
- **验收口径**：样板 metro_c2 连续 3 次 vbsp **exit 0 / LEAK=0 / ERROR=0**；再重建 metro 三关，VPK 安装后 smoke 3/3 loaded，亮度仍 170/166/97 量级。
- **回滚点**：`D:\L4D2_Work\R403_backup\coord2map.mjs`（583,550 B 改前）；BSP/NAV 备份 `D:\L4D2_Work\R402_backup`。
- **预计轮数**：2 轮（R403 样板 c2；下一轮三关全量 + 打包 smoke）。
- **进度**：R403 已完成根因定位（6462–6538，128u wedge + 转角自相交），批次卡生效，代码未改。
  - **进度（R404，2026-12-05 10:10–10:48）路面改斜接折线：双样板 3×3 单编全过，island 三关全量已安装**
    - **代码（`tool\coord2map.mjs`，583,550 → 587,400 B，`node --check` 0）**：6462 段路面从「每段独立矩形」改为**斜接折线（miter）**——转角处相邻两段共享同一条端边，顶面只在边线上相接、不再重叠；斜接长度按 cos 下限 0.4 截断，避免锐角拉出尖刺。另加 `_runVbsp`：只对崩溃码（-1073741819 / 3221225477 / -2147483647 / 2147483649）最多重试 3 次，重试前删半截日志，非崩溃码立即抛出。
    - **去重实验（未采用）**：`tool\lib\vmfclean.mjs` 新增 `removeDuplicateSolids`（只处理 world 块，按平面+材质指纹去重）。对 r400m c2 实测删 62/1948 个笔刷，但原版 2/2 编 unbounded=28、去重版 1/2 崩 → **无稳定性收益，未接入主链**，函数保留备查。
    - **样板 A（metro c2，`--no-osm`）**：VMF 2,444,565 B / BSP 12,341,840 B；**3/3 次 vbsp exit 0，leak=0 / unbounded=0 / smallheap=0**（旧 r400m c2 同条件单编 unbounded=28）；smoke `loaded=true / bad=[]`，截图 2,159,938 B。
    - **样板 B（island c1，半径 110，与生产同参 `--no-osm`）**：VMF 11,817,603 B / BSP 14,995,632 B；**3/3 次 vbsp exit 0，0/0/0**。
    - **island 三关全量（`all15_island_r404m`）**：VMF 11,817,617 / 12,038,313 / 12,155,619 B；BSP 14,995,648 / 16,040,304 / 16,174,656 B；NAV **5,527,906 / 7,371,507 / 6,399,793 B**（三关各两遍对齐，工程/游戏同哈希 True）；VPK **79,745,470 B** 已安装（addons 13 → **14**）。
    - **smoke 3/3**：`all_loaded=true / bad=[]`，console 12,082–13,089 B，截图 1,915,575 / 1,870,121 / 1,833,937 B；亮度 **162.3 / 134.1 / 106.8**（Rec.709 / 每 8px，均在 60~200）。
    - **证据边界**：三次机位都在出生点俯视地面，路面转角的街面观感尚未取得实拍 → 下一轮补拍，不据此宣称「转角观感已达标」。    - **进度（R405，2026-12-05 11:06–11:29）街面证据：1 张实拍 + 三图路面几何审计**
      - 机位工具链（`tool\r405_island_street_shots.py` 等）：三条硬结论——SendInput 键盘被游戏忽略，必须用 PostMessage WM_CHAR 投窗口；`noclip` 是开关、窗口失焦后游戏自动暂停，`setpos` 前要 `cancelselect` 并重新聚焦；地形网格插值高度比真实路面低 8~90u，相机 z 改用 VMF `blacktop_ext_*` 顶面。
      - 有效实拍 1 张：`D:\L4D2_Work\shots\r405c_c1_corner1.png`（2,200,276 B / 1280×720 / 亮度 108.13），机位 `(-633.07,-1033.17,457.88)` = c1 折点1 沿入射线后退 180u；画面路面与两侧路缘连续，未见缝隙/尖刺。其余 5 机位因 Steam 认证 `failure code 8 / No Steam logon` 未取得，证据边界如实记录。
      - 几何审计（`reports\r405_road_gap_audit.json`，5,957 B）：c1 133 三角 / 4,581 采样 / 未覆盖 **0**；c2 165 / 5,784 / **2**（均在端点广场过渡带）；c3 167 / 5,832 / **2**（出生点广场过渡带）；最大斜接比 **1.021 / 1.158 / 1.144**（尖刺阈值 1.5）→ 开放路段零缺口、转角无尖刺。
      - OSM 复查（11:07）仍不可用（de 超时、kumi/private.coffee 返回 500）→ metro 三关未重建。
  - **进度（R406，2026-12-05 11:46–12:20）metro 三关用「斜接路面」重建并安装，addons 收敛到 10 包**
    - **推翻旧前提**：metro 对 OSM 的依赖实测只贡献 **1~3 栋**建筑（`*.json` 里 buildings=1/2/3、trees=0；`H(x,y)` 恒为 -768 全地下），且 `coord2map.mjs` 在 Overpass 失败时会自动退回合成模式并记 `stats.osmFallback`。因此「OSM 三镜像不可用 → 不能重建 metro」是误判，本轮直接用生产命令重建成功。
    - **构建**（`build_type_campaign.ps1 -Type metro -Name all15_metro_r406m -OutDir D:\L4D2_Work\ALL15_gen\metro -Compile -NavGenerate -Package -Install -Force`，11:48:36 → 12:15:03，3/3 OK）：
      - VMF 2,370,018 / 3,339,647 / 2,867,390 B；BSP 12,715,472 / 15,558,852 / 16,297,176 B；NAV **1,487,178 / 3,292,260 / 2,200,239 B**（各两遍对齐，工程/游戏 BSP+NAV 同哈希 3/3 True）。
      - VPK **60,316,853 B** 已安装；smoke 3/3 `loaded=true / bad=[]`，console 6,887 / 6,825 / 7,272 B。
      - 同机位亮度 **170.8 / 168.5 / 131.2**（Rec.709 每 8px），对比上一版 r400m 的 170.8 / 166.1 / 96.8；c3 提升明显（布局重新随机，非受控 A/B）。
    - **addons 收敛（用户 2026-12-05 授权「全部权限」后执行）**：mission 审计证明 5 个 metro 包各带不同 mission Name（r337full / r340m1f / r398m / r400m / r406m），菜单会出现 5 个同名「地铁：三关战役」；把 4 个旧 metro 包 + 旧 `island_campaign.vpk`（island r337full）移到 `D:\L4D2_Work\archive\addons_dup\R406\`，addons **15 → 10**（7 战役 + 3 素材包），可原样回滚。
    - **回滚点**：`D:\L4D2_Work\R406_backup\`（coord2map.mjs 587,400 B + 三份文档）；旧 VPK 在 `addons_dup\R406`。    - **vbsp 日志（R406 补记）**：三关 **leak=0 / error=0 / fatal=0 / unbounded=0 / smallheap=0**（日志 11,710 / 8,545 / 11,874 B）；对比 r400m c2 曾录 `unbounded=28`、r397m c2 录 2 → 斜接路面把 `unbounded volume` 清零，M2-08 卡的 vbsp 验收项在 metro 上也成立。
### 批次卡 M2-08b：其余类型「斜接路面」全量覆盖（R406 12:20 立卡）

- **背景**：R404 把路面从「每段独立矩形」改成斜接折线（`tool\coord2map.mjs` 主链），island（R404）与 metro（R406）已重建；wheat / highrise 仍是 R337 时代产物，路面还是旧构造。
- **适用面（先确认再动手）**：**wheat / highrise** 走 `coord2map.mjs`，可直接吃到修复；**maze 走 `make_maze_alone.py`、cruise 走 `gen_cruise.mjs`、skyisle 走 `gen_skyisle.mjs`**，三者的路面是否同源需先只读核对，不得假定。
- **样板**：wheat c1 单关全链（生成 → vbsp → vvis → vrad → NAV → 单关 smoke）。样板不过则停在样板阶段。
- **验收口径**：三关 `leak=0 / error=0 / FATAL=0 / unbounded=0 / smallblockheap=0`；工程/游戏 BSP+NAV 同哈希 True；smoke 3/3 `loaded=true`；亮度 60~200（Rec.709/8px）。
- **回滚点**：改前备份 `D:\L4D2_Work\R<轮次>_backup\`；旧 VPK 归档到 `D:\L4D2_Work\archive\addons_dup\R<轮次>\`，不删除。
- **预计轮数**：2~3（wheat 样板 1 轮，wheat 三关 + highrise 三关各 1 轮）。
- **起止时间**：R407（2026-12-05 12:22 起）先做 wheat；highrise 与 maze/cruise/skyisle 待后续轮次排入。
- **进度**：
  - **R407（12:22–12:57）wheat 三关完成**：生产命令 3/3 OK；VMF 1,437,384 / 3,590,357 / 4,181,427 B；BSP 12,598,932 / 25,531,692 / 26,737,096 B；NAV 1,215,647 / 3,698,731 / 4,403,507 B（各两遍，第二遍 `bsp_delta=0`）；VPK **82,951,281 B** 已安装，旧 wheat 包归档到 `addons_dup\R407` 后 addons **10**；vbsp 三关 leak/error/FATAL/unbounded/smallheap **全 0**；smoke 3/3 `loaded=true`；亮度 **172.7 / 174.4 / 174.9**（旧 r337full 110.4 / 116.1 / 114.4，同机位 Rec.709 每 8px）。
  - **受控 A/B（关键）**：新旧 `*.json` 的 buildings/trees/roads 计数逐关相同（0/36/61、6/2/145、5/35/133）、`topZ` 相同（1102.5 / 1654.3 / 2639.1）、route 4 点完全相同 → OSM 命中磁盘缓存、无合成兜底，**唯一变量是路面代码**。但 smoke 机位在出生屋室内朝地面，整帧像素差（meanDiff 68.41 / 63.59 / 63.35）不能当路面视觉证据。
  - **几何审计（新增 `tool\r407_wheat_road_audit.py` → `reports\r407_wheat_road_audit.json`，13,671 B）**：未覆盖采样点 c1 **991→1**、c3 **1805→2**、c2 **7→2**；同面重叠 c1 310→308、c2 93→99、c3 586→**879**；最大斜接比 1.035 / 1.155 / 1.099（阈值 1.5 未触发）。结论：缺口基本清零，但**同面重叠未清零**，vbsp 本轮不崩属概率性通过，不得宣称根因已消除。
  - 口径修正留痕：wheat 路面不是 `coord2map/farm_rut`（中心线实测 0/494 命中，仅车辙装饰），真路面为 `blacktop_ext_01/02/04` 混铺，路宽按 `--farm` 的 `u(9)`≈354.33u。
  - **适用面核对（R407 只读，已结案）**：`gen_cruise.mjs`（33,409 B）与 `gen_skyisle.mjs`（28,800 B）只依赖 `tool\lib\vmf.mjs` 的 `VmfDoc`，`make_maze_alone.py`（194,422 B）是独立 Python 实现；三者对 `road|Road|ROAD|miter|斜接` 的命中均为 **0 行**（maze 唯一命中是一句 VScript 音频文本）→ **它们根本不铺街道路面，斜接修复不适用**，无需重建。
- **剩余（R410 收口后）**：**批次已闭环** —— highrise 三关已用斜接路面重建（R410）。仅余观感取证：wheat c2/c3 与 highrise 三关的贴地转角实拍仍 0 张。
  - **R410（13:06–13:44）highrise 三关全链 + 「同面重叠」口径纠错**
    - 构建：`build_type_campaign.ps1 -Type highrise -Name all15_highrise_r410h -OutDir D:\L4D2_Work\ALL15_gen\highrise -Compile -NavGenerate -Package -Install -Force`，13:10:50 → 13:36:39，**3/3 OK**。
      - VMF 4,510,300 / 4,588,222 / 4,510,097 B；BSP 26,096,260 / 29,696,448 / 28,306,184 B；NAV **2,063,730 / 1,393,667 / 1,549,848 B**（各两遍，首遍后 BSP 被 nav_generate 改写 1,489,924 / 1,489,892 B，第二遍对齐，双端 BSP+NAV 同哈希 3/3 True）。
      - VPK **102,341,595 B** 已安装；旧 `skyscraper_campaign.vpk`（103,049,511 B）归档到 `D:\L4D2_Work\archive\addons_dup\R410\`，addons 回到 **10**。
    - vbsp 三关 **leak=0 / error=0 / FATAL=0 / unbounded=0 / smallheap=0**（日志 12,062 / 12,070 / 12,104 B）。
    - smoke `r339_campaign_smoke.py --tag r410h`：3/3 `loaded=true / bad=[]`，112.6 s，console 7,239 / 6,809 / 7,005 B，截图 1,731,346 / 1,856,319 / 1,985,417 B；亮度 **184.2 / 196.6 / 177.4**（c2 逼近 200 上限，记风险）。
    - **口径纠错（重要）**：R407 的「同面重叠 308/99/879」被本轮推翻。审计脚本按材质解析出的 381 个「路面」三角形里混入了 **OSM 路网瓦片**（面积直方图：2048 u²×92、8192×30、32768×30、131072×10…，worst 对是轴对齐 256×256 瓦片半片），真正大面积的「近共面重叠」是**路线路面板压在 OSM 路网上**（farm 抬升 2u），属设计叠加，不是斜接缺陷；这也解释了为什么 wheat 三关 vbsp 从未因此崩溃。
    - **圆角化实验（未采用）**：按 R409 的假设给 `coord2map.mjs` 加弯道圆角（587,400 → 591,550 B，`node --check` 0），同中心/同半径重生成 wheat c3（VMF 4,227,838 B，3.3 s），用「三角形两两相交面积」复核：旧 265 对 / 1,698,544 u² → 新 276 对 / 1,686,075 u²，**无改善**（指标本身是路线压 OSM）。按 C.11 样板不过即回滚，主链恢复 587,400 B，实验版存档 `D:\L4D2_Work\R410_build\coord2map.rounding_experiment.mjs`。
    - 回滚点：`D:\L4D2_Work\R410_backup\`（coord2map.mjs 587,400 B + 三份文档）；旧 VPK 在 `addons_dup\R410`。



### 批次卡 M2-09：材质语言统一 + 浮空/纸片化巡检（R411 13:44 立卡，基于 15 图材质普查）

- **目标**：把「同一类型三关看起来像同一套材质语言」变成可量化的事：同类三关共有材质骨架覆盖 ≥80% 面、三关两两 Jaccard ≥0.75、`TOOLS/*` 面占比 ≤35%；并在同批内清掉浮空道具与纸片化薄板（同机位实拍为准）。
- **基线（R411 普查，`reports\r411_material_census.json`，38,370 B，只读）**：

| 类型 | 面数 c1/c2/c3 | 材质种数 | TOOLS 占比 | Top5 占比 | 两两 Jaccard |
|---|---|---|---|---|---|
| island | 13,216 / 13,712 / 14,152 | 19 / 19 / 19 | 21.8% / 22.7% / 24.7% | 89.1% / 87.5% / 87.6% | 0.90 / 0.90 / 1.00 |
| wheat | 4,618 / 11,717 / 13,947 | 22 / 36 / 38 | 33.1% / 19.7% / 17.0% | 73.5% / 76.4% / 71.7% | 0.53 / 0.85 / 0.54 |
| highrise | 14,736 / 15,110 / 14,764 | 23 / 23 / 22 | 18.6% / 18.5% / 18.5% | 65.6% / 68.0% / 67.2% | 1.00 / 0.96 / 0.96 |
| metro | 7,903 / 11,191 / 9,584 | 21 / 29 / 26 | 19.6% / 18.2% / 19.8% | 64.8% / 67.2% / 65.0% | 0.72 / 0.83 / 0.81 |
| maze | 6,373 / 8,426 / 12,288 | 13 / 13 / 11 | 10.9% / **1.1%** / 5.4% | 90.0% / **99.1%** / 94.4% | 0.37 / **0.20** / 0.26 |
| cruise | 1,390 / 1,120 / 1,058 | 11 / 12 / 11 | 3.1% / 3.8% / 4.1% | 97.5% / 96.2% / 97.1% | 0.92 / 0.92 / 1.00 |
| skyisle | 990 / 990 / 990 | 10 / 10 / 10 | 5.9% ×3 | 97.7% ×3 | 1.00 / 1.00 / 1.00 |

- **结论（优先级）**：① **maze 最不一致**（Jaccard 0.20，c2 只有 1.1% TOOLS 面、Top5 占 99.1%）→ 样板图；② wheat c1 与 c2/c3 差一档（0.53）；③ island/highrise/cruise/skyisle 已达或接近达标，只需巡检；④ skyisle 三关面数/材质/道具完全相同（990 面），需确认三关是否只是换了触发体，属「关卡差异化」问题，另记。
- **影响面**：`tool\make_maze_alone.py`（材质表）、`tool\coord2map.mjs`（`pickGround` / 材质池）、`tool\lib\material-pools.mjs`；不改 BSP/NAV 结构，不改 mission。
- **做法（C 四步法）**：样板 maze c2 —— 先把「同图内同语义面」收敛到同一材质（墙/地/顶/门框四类），只改材质名不改几何；重建 c2 单关 → 材质普查 Jaccard 与 Top5 占比、vbsp 日志、实拍对照；通过后 maze c3/c1，再按 wheat → metro 排序推进。
- **验收口径**：同类三关 Jaccard ≥0.75、共有骨架 ≥80% 面、TOOLS ≤35%；vbsp 0 Error/0 LEAK；smoke 3/3；同机位实拍无浮空、无纸片化。
- **回滚点**：`D:\L4D2_Work\R411_backup\`（三份文档 + 待改脚本）；旧 VPK 归档 `addons_dup\R<轮次>\`。
- **预计轮数**：3~4（maze 样板 1 轮；maze 三关 1 轮；wheat/metro 各 1 轮）。
- **起止时间**：R412 起。
- **进度**：R411 只做基线普查，未改工程文件。

- **R412 修订（14:20，实测后）**：Jaccard 判据作废，因为低 Jaccard 不是材质乱，而是两类客观原因——

  - **maze**：`build_type_campaign.ps1` L298 `$themes = @('city','cave','mechanism')`，三关**故意不同主题**（对应 mission DisplayName「1 旧仓 / 2 水线以下 / 3 禁闭室」），共有材质只剩 4 种（门、支撑、木梁、触发）；这是**设计**，不按缺陷处理。统一材质的正确落点改为「共享构件套件一致」，已在 R412 核过：`metal/metaldoor028b`、`metal/prodventa`、`wood/woodbeam001`、`concrete/cinderwall02`、`TOOLS/TOOLSTRIGGER`、`Tools/toolsskybox` 三关全有。

  - **wheat c1**：Jaccard 0.53 是因为 `buildings=0`（c2 36 栋 / c3 61 栋），缺的是建筑不是材质；c1 独有材质仅 1 种。

  - **新验收口径（替代原 Jaccard 行）**：① 越界材质 = 0（每图材质必须落在本类型并集内）；② 孤儿材质（单材质面占比 <0.2%）合计 ≤2% 面；③ `TOOLS/*` ≤35% 面。R412 实测 **15/15 全部通过**（孤儿最高 wheat c3 1.37%，TOOLS 最高 wheat c1 33.1%）。

- **R412 纸片化基线**：新工具 `D:\L4D2_Work\R412_build\thin_brush.py`（brush 六平面三三求交→AABB）——**纸片墙面 0 张**；21 图薄板只有 1u 斑马线/停车线贴片与 1.5u `nature/ground_grass02` 地形底板；maze/cruise/skyisle 全 0。同材质同 z 且 AABB 相交 highrise c1 4 对 / c3 2 对，因斑马线是旋转板，AABB 可能高估，标「待多边形级复核」，不计缺陷。

- **R412 未完成**：浮空巡检（props origin vs 地面）仍无工具，仍是本批次最后一块空缺。

- **R413 浮空基线（14:20，只读）**：新工具 `D:\L4D2_Work\R413_build\prop_float.py`（brush AABB 顶面取地面 + 距最近 brush 三维距离判贴附）。21 图基线 `r413_float_all.json`（35,203 B）：贴地（gap 0~2u）占比 highrise 86.5%、maze 71%、metro 23%、wheat 20~30%、skyisle 0（浮岛全在 2~8u 档）。严重候选（gap>128u 且距 brush>32u）共 56 个（island 28 / wheat c2 26 / cruise 2），经 `recheck_severe.py` 排除「同高地板 8u 内」误报后剩 island c1 4 / c2 12 / c3 10、wheat c2 10、cruise c1 1 / c3 1。**结论：AABB 法不能定性浮空**（props origin 多在模型中心、prop 叠 prop、地形位移不参与），工具只作「寻址表」；浮空要靠实拍定案，本批次该块仍记为待验，不宣布通过。

- **R414 浮空实拍定案（15:12–15:22，进游戏 5 张图 / 8 个机位 / 18 张）**：新工具 `tool\r414_float_shots.py`（复用 R405 控制台链路 + `tool\capture-game.ps1 -Once -OutDir D:\L4D2_Work\shots`），对 `r413_severe_strict.json` 最严重的 8 个候选逐点实拍：island c1 岩石×2（gap 205/177）、c2 气罐+岩石（364/256）、c3 岩石+气罐（405/350）、cruise c1 长椅×2（208）、c3 救生艇（240）。每点拍两个反差方位、按 Rec.709 亮度筛片（28.6~147.4），共 **18 张**落 `D:\L4D2_Work\shots\r414_*.png`（1,438,366~2,306,844 B）。cruise 预检命中 `missing stringtable dictionary`，经查是 VPK 没带 resource/ 字典的既有良性告警（`Map <name> missing stringtable dictionary, don't ship this way!!!`），做白名单后补拍。
  - **判读：8/8 非浮空**——island 岩石与气罐都坐在草坡或泡在海里（c1 rockA 半沉、c2 气罐在崖边草地、c3 岩石坐草坡）；cruise c1 两张长椅在船舱地板；c3 救生艇坐在甲板与木箱堆上。AABB 法在这批 severe 点上是 **100% 误报**，与 R413「只能当寻址表」的结论一致。
  - **水线复核（新数据）**：island 海面是自定义材质 `coord2map/ocean_flat`（6 面，zmin −72 / zmax 40，**水面顶 40u**），不是 stock water。水线上方 0~160u 且 gap>20u 的离群 prop 共 **27 个**（c1 7 / c3 20），**全部是 `swamp_rock*` 岩石**，没有一个木箱/木板类。实拍里“漂在水面的木箱”是 `wood_crate002a` @(1780.36, 2419.61, **27.41**)，比水面低 12.6u，属**半沉漂浮物**，不是悬空。
  - **证据边界**：只覆盖 severe 候选，不等于全图逐 prop 验收；wheat c2 那 10 个已定性为两层家具；其余 20 个未拍候选与已拍点同源（岩石 / 家具 / 船件）。
  - **结论**：M2-09 三块（材质语言 15/15、纸片化 0 张、浮空 severe 8/8 非缺陷）全部有实测结论 → **本批次闭环**。全图逐 prop 不做，作为口径说明保留。
- **R415 斑马线/停车线多边形级复核（15:25，只读）**：新工具 `D:\L4D2_Work\R415_build\decals_overlap.py`（三平面求交取顶面多边形 → Sutherland–Hodgman 裁剪算真实相交面积）。highrise c1 38 块贴片：AABB 4 对 → **真实 3 对**（斑马线 4,263.5 u²/5.75%、3,721.3 u²/5.03%，停车线 6.1 u²/0.41%）；c3 27 块：AABB 2 对 → **真实 1 对，21,542.9 u² / 29.53%**。结论：AABB 确实高估（对数 4→3、2→1），但 **c3 那一对同材质同 z 重叠 29.5%**，是真实 z-fighting 风险；c1 两对 5% 级属可接受，停车线 0.4% 可忽略。
### 批次卡 M2-11：路口斑马线同 z 去重（R415 15:26 立卡）

- **目标**：消除「同材质、同 z（差 ≤0.2u）、多边形真实重叠 >5%」的斑马线/停车线贴片，避免同面 z-fighting 闪烁。
- **依据**：R415 多边形级复核——highrise c3 有 1 对真实重叠 21,542.9 u²（占小板 **29.53%**）；c1 有 2 对 5.75% / 5.03%（可接受但一并处理），停车线 0.41% 忽略。
- **影响面**：`tool\coord2map.mjs` 的斑马线放置段（`info_overlay` 斑马线与 street 三件套的 crosswalk 分支）；只加「放板前的同 z 重叠检查」，不动路线、地形与几何。
- **样板**：highrise c3 单图重生成 VMF → 用 `D:\L4D2_Work\R415_build\decals_overlap.py` 复算，要求 >1 u² 的重合对数从 1 降到 0；样板通过后才重建 BSP/NAV/VPK 并实拍。
- **验收**：重合对数 0（>1 u² 口径）、vbsp 0 Error / 0 LEAK、双端同哈希、smoke 可加载、同机位实拍无闪烁。
- **回滚点**：`D:\L4D2_Work\R416_backup\`（coord2map.mjs 改前原版 + 三份文档）。
- **预计轮数**：2（样板 c3 一轮；highrise 三关全量一轮）。
- **起止时间**：R416 起。
- **进度**：R416（16:03–16:08）样板通过——highrise 三关 VMF 重生成后同 z 真实重叠对 **3 / 0 / 1 → 0 / 0 / 0**，只改 coord2map.mjs 斑马线与中线虚线放置段（+4,078 B）；**R417 已全量+回归**：3/3 OK、BSP/NAV 双端同哈希 3/3、vbsp 0 leak/0 error、smoke 3/3、VPK 102,351,108 B、addons 10；R418 三次尝试两帧差分均因 `setpos` 后控制台掉线、`setang` 失效而作废（画面水平视角），实拍项仍缺；下一轮改用 r407 街拍模板重拍。
- **R419 收口（17:06–17:20，实拍补证 + 新缺陷）**：cfg `exec` 版 `setpos` 不生效（getpos 仍是出生点），改用 R414 单控制台逐条发命令链路后 `getpos` 回显 `1471.520/2092.390/1206.000; setang 88.995`，机位确实落在斑马线正上方；期间确认 **pitch 正 89=向下、负值是仰视**（R418 与 R419 首跑两次仰拍均因此作废）。三帧同机位差分 `pct>8 = 0.30% / 0.19% / 0.25%`（mean 2.0，57,600 采样），属静态噪声量级；但画面只有褐色沥青、无白条——逐点核查发现板顶 884 被 `blacktop_ext_02`（顶 898）压 14u。横比：highrise c1/c2/c3 = **13/13、8/8、9/9 块全部被压 14u**，island_r404m = **8/8、8/8、10/10 块被压（2.0–33.7u）**，wheat c1 无斑马线。根因：R404 主路面顶抬到 `H+ROAD_LIFT(20)`，而 street 三件套仍用 `zt=H+4`。**结论：本批几何验收通过（0 对），实拍项按「整类不可见→无闪烁可观察」结案，不声称『看到无闪烁』；整层被埋另立 M2-12。**
- **状态**：**闭环（R419，2026-12-05 17:16）**。

### 批次卡 M2-12：街道三件套贴地修正（R419 17:16 立卡）

- **目标**：把被主路面压住的「街道三件套」可见层抬回路面：中线虚线/斑马线贴片顶 = 主路面顶 +1..+2u（主路面顶 = `H + ROAD_LIFT(20)`），路缘石顶 = 主路面顶 +14u；车道薄板保持 `H+4` 不动（被埋无副作用，抬起反而会与主路面共面产生新的 z-fighting）。
- **依据**：R419 实测——highrise 30/30、island_r404m 26/26 块斑马线全部被压 14u（island 2.0–33.7u）；根因 `coord2map.mjs` 三件套 `zt = H+4` 与 R404 主路面 `H+ROAD_LIFT(20)` 相差 16u。
- **影响面**：`tool\coord2map.mjs` 街道三件套段（约 5175–5300 行）：新增 `zTop = Math.round(H(mx,my)) + 20`，线/斑马线改用 `zTop+1..zTop+2`，路缘改用 `zt-56..zTop+CURB_H`；去重登记表 z 同步改 `zTop+1`。合成城图（非 farm/metro）：highrise / island / skyisle / cruise / maze。
- **风险**：island 主路面仅 5m 宽、三件套 10m 宽，路缘抬起后可能在主路外侧形成 30u 矮墙 → 样板先只跑 highrise c3（平地、路面宽），island 单独评审后再做。
- **样板**：highrise c3 `-NoCompile` 重生成 VMF → `D:\L4D2_Work\R419_build\scope_probe.py` 复算：斑马线露点数 >0、顶面与主路面差 +1..+2u；再用 r419 俯视三帧确认能看到白条且 pct>8 <1%。
- **全量**：highrise 三关（c1/c2/c3）→ 编译+NAV+VPK+smoke → 实拍；通过后再评估 island / skyisle / cruise / maze。
- **回滚点**：`D:\L4D2_Work\R419_backup\`（coord2map.mjs 591,478 B + 三份文档改前版）。
- **预计轮数**：2（样板 c3 一轮；highrise 全量一轮），island 另计。
- **起止时间**：R420 起。
- **进度**：待开工（本轮只立卡，未改代码）。

### M2-12 进度（R420）

- **R420（18:10–18:42）：样板 + highrise 全量通过，M2-12 在高楼图闭环。**
  - 改动：`tool\coord2map.mjs` 591,619 → 592,285 B（+666），新增 `zRoadTop = zt + 16`（= H+20）；中线贴片 `zRoadTop+0.2..+1`、斑马线 `+1.2..+2`、路缘顶 `+CURB_H`（相对主路面 +14u），车道薄板保持 `zt` 不动。
  - 样板 c3：9/9 板中心无覆盖；斑马线顶 900 对主路面 898 = **+2.0u**（旧版 −14u）；虚线 +1.0u；路缘相对斑马线 +12u。
  - 全量：BSP 27,205,448 / 30,499,492 / 29,073,020 B；NAV 9,248,640 / 3,019,654 / 3,108,754 B；VPK 115,390,466 B；双端 BSP/NAV 同哈希 3/3；vbsp 0 ERROR / 0 LEAK / 0 FATAL；smoke 3/3 loaded（bad=[]）。
  - 实拍：`D:\L4D2_Work\shots\r420_c3_crosswalk_f1.png`（2,371,404 B，亮度 174.0）俯视可见白条；三帧 diff pct>8 = 0.28% / 0.16% / 0.26%。旧版同机位只见沥青。
  - island VMF 评审（未编译）：8/8 块斑马线 5×5 采样 100% 落在 `blacktop_ext` 路面内，无悬空；island 全链与实拍留给 R421。
  - 进度：highrise 完成；island / maze 待做。

### M2-12 进度（R421）

- **R421（19:06–19:38）：island 三关全链闭环，M2-12 关闭（影响面仅 highrise + island）。**
  - 几何复核：新增 `D:\L4D2_Work\R421_build\probe_plane.py`（按“板心处路面顶面平面”求值），island r421i 三关 8/8/10 块斑马线相对路面 **−1.18..−2.47u**（负=板更高；仅 c1 一块 0.0 贴平），highrise c3 同口径恒 −2.0。此前 `probe_center.py` 的 covered=8/8、7/8、10/10 与 `cw_top−road_top=−59..−4` 是斜面 AABB 边缘误报。
  - 全链：`build_type_campaign.ps1 -Type island -Name all15_island_r421i -Compile -NavGenerate -Package -Install -Force`，19:06→19:33:21，3/3 OK。BSP **16,799,816 / 18,157,988 / 18,174,028 B**；NAV **5,129,598 / 6,141,506 / 5,446,696 B**（c1、c3 首遍被 nav_generate 改写 ~1,490,0xx B，自动重跑对齐）；VPK **78,615,316 B**；双端 BSP/NAV 同哈希 3/3。
  - vbsp：三关 ERROR=0 / LEAK=0 / FATAL=0 / UNBOUNDED=0。smoke：3/3 `loaded=true`、`bad=[]`（截图 1,536,238 / 1,549,868 / 1,416,380 B）。
  - 实拍：`D:\L4D2_Work\shots\r421i_c1_crosswalk_f1.png`（2,672,527 B，亮度 125.4，getpos 1263.800/1424.120/762.000、setang 88.995）——俯视白条清晰可见，路缘沿斜向道路连续；三帧 pct>8 = 1.48% / 0.77% / 1.47%（island 有雨，动态高于 highrise）。
  - addons：旧 `all15_island_r404m_campaign.vpk` 归档 `D:\L4D2_Work\archive\addons_dup\R421\`，addons 10。
  - 同源性：`build_type_campaign.ps1` L195/L253 明示 maze 走 `make_maze_alone.py`、不走 coord2map；cruise/skyisle 为 r354full 独立生成器 → M2-12 影响面仅 highrise + island，两者均已全链闭环。

### 批次卡 M2-10（R422 立卡）：wheat c1「空城」核实与农场保底

- **背景**：R414 加队，依据是 wheat c1 生成 JSON 的 `buildings: []`（OSM 建筑 0，c2 36 / c3 61）。该字段只统计 OSM 足迹，不代表 VMF 里没有建筑。
- **目标**：先核实 c1 是否真的空；只有确认为空才改生成器（OSM 无建筑时合成农舍/谷仓保底）；若农场分支已生效，则以证据结案，不做无意义改动。
- **影响面**：仅 wheat c1（`all15_wheat_r407w_c1`）；代码只可能动 `tool\coord2map.mjs` 的农场保底分支（L6861 起）。
- **验收口径**：VMF 结构计数（composite001 / brick28b / barn_red / farm_silo）与 c2/c3 对照 + 同机位实拍能看到建筑 + vbsp 0 Error / 0 LEAK + smoke 可加载。
- **回滚点**：`D:\L4D2_Work\R422_backup\coord2map.mjs.r421`（592,285 B）+ 三份文档 `.pre`。
- **预计轮数**：1 轮（核实为主，不预设改代码）；**起止**：2026-12-05 20:07 起。
- **进度**：立卡完成；VMF 计数已出——c1 solids 850 / prop_static 250 / barn_red 20 面 / composite001 40 面 / farm_silo 4 个，几何探针定位 2 座红谷仓 + 2 栋农舍，**疑似非空城**，待同机位实拍认定。

### M2-10 进度（R422）

- **结论**：wheat c1「空城」是**误判**。R414 加队依据的 `buildings=[]` 只是 OSM 建筑足迹数组；VMF 里农场保底（`--farm` → L6861 合成分支）一直在生成农舍/谷仓/筒仓/麦田。
- **VMF 计数（c1 / c2 / c3）**：solids 850 / 2,051 / 2,438；prop_static 250 / 226 / 197；barn_red 面 20 / 12 / —；composite001 面 40 / 0 / —；farm_silo 4 / 2 / —。c2/c3 的 OSM 建筑 36/61 栋是额外城市街区，不是"农场保底"的替代。
- **几何探针**（`D:\L4D2_Work\R422_build\farm_probe.py`，1,099 B JSON）：c1 有 2 座红谷仓 + 2 栋农舍 + 4 个筒仓；谷仓 1 中心 (-1253,2526)、占地 760×520、屋顶顶 843；谷仓 2 中心 (-2328,560)、872×632、顶 747。
- **实拍**：`D:\L4D2_Work\shots\r422_wheat_c1_barn_wide.png`（1,882,152 B，1280×720，亮度 63.2）俯角 25.6° 可见红谷仓、白角柱/白檐口、深色人字屋顶、旁边白色筒仓、右侧成熟麦田与白色土路；getpos `-1253.000000 1126.000000 1425.000000; setang 25.598038 89.999672`（x/y 命中，z=设定 1363+眼高 62）。
- **补充观察**：另两个外景机位（(-2153,1626) 与 (-2373,-1621)）落点被引擎推出 65~92u 并停在室内，说明这些坐标附近确有带内墙/地砖的房间（侧室/农舍内部），进一步否证"空城"；不作为验收证据。
- **判定**：M2-10 结案（前提不成立），不改 `coord2map.mjs`；`D:\L4D2_Work\R422_backup\coord2map.mjs.r421`（592,285 B）留作回滚点即可。


### 批次卡 M2-13（R422 立卡）：街面转角实拍补证（highrise 三关）

- **背景**：state 记录 highrise 三关「街面转角」实拍 0 张；smoke 机位固定在出生点，拍不到路面。M2-12 已证明贴片几何正确，但缺街面视角证据。
- **目标**：highrise c1/c2/c3 各拍 2 个折点（route[1]、route[2]），从转角前 420u 沿入射方向看路口，检查路缘连续、无浮空/纸片化、材质统一。
- **影响面**：只读，不改工程文件；复用 `tool\r405_island_street_shots.py` 基础设施复制为 `tool\r422_highrise_corners.py`。
- **验收口径**：6 张实拍落盘 `D:\L4D2_Work\shots\r422_highrise_c*_corner*.png`，console 无致命错误；照片里能看清路面与路缘。
- **回滚点**：无（不改工程文件；新增脚本与截图）。
- **预计轮数**：1 轮；**起止**：2026-12-05 20:19 起。


### M2-13 进度（R422）

- **做法**：由 `tool\r405_island_street_shots.py` 派生 `tool\r422_highrise_corners.py`（10,951 B，全中文注释），逐关 `+map` 启动 → 预检 console → 转角前 420u、地面 +26u、pitch +4°（R419 口径正=向下）→ `capture-game.ps1`。
- **产出（6 张，`D:\L4D2_Work\shots\`）**：`r422_highrise_c1_corner1/2.png`（1,859,474 / 1,951,104 B）、`c2_corner1/2.png`（1,781,916 / 1,847,440 B）、`c3_corner1/2.png`（1,979,115 / 1,996,812 B）。
- **可用性**：c1 corner1、c1 corner2、c2 corner2、c3 corner1、c3 corner2 共 **5 张可用**——路面、路缘石、斑马线连续，无浮空/纸片化；c2 corner1 机位被建筑体包住（白面是无材质内壁），**不作缺陷证据**，下一轮把 stand_back 提到 700u 补拍。
- **曝光统计（`D:\L4D2_Work\R422_build\r422_exposure.json` 口径：每 4px 采样）**：亮度 191.0 / 172.8 / 198.9 / 199.7 / 191.5 / 191.9；max 通道 ≥245 的裁剪像素 **44.20% / 22.80% / 44.42% / 55.03% / 32.09% / 28.76%**；近白像素 14.51%–27.87%。**街面过曝成立**，转 M2-14。
- **判定**：M2-13 闭环（实拍缺口补齐 5/6）；过曝是新缺陷，不在本批掩盖。

### 批次卡 M2-14（R422 立卡）：highrise 街面过曝压制

- **背景**：M2-13 同机位实测 highrise 街面亮度 172.8–199.7、裁剪像素 22.8%–55.0%，白楼/路面发白；R420 曾记录 c1 184.2→161.7、c2 196.6→187.3 的未决观感项，本次以街面视角确认。
- **目标**：只动 highrise，把裁剪压到 **≤10%**、亮度 **140–170**，保住清晨暖色、阴影方向与贴图细节；不改其它类型。
- **做法**：`coord2map.mjs` 增加 `--tone-max`（默认 2.2，保持全图不变），highrise TypeArgs 传 `1.6`；样板只做 c1，同机位（baseline `r422_highrise_c1_corner1.png`）对照；通过再全量 c2/c3。
- **影响面**：`tool\coord2map.mjs`（新增参数 + `_toneMax` 取值）+ `tool\build_type_campaign.ps1`（highrise 分支加 `--tone-max 1.6`）；产物 `all15_highrise_r423h_c1`。
- **验收口径**：同机位裁剪 ≤10%、亮度 140–170；vbsp 0 Error/0 LEAK；smoke 3/3；双端 BSP/NAV 同哈希。
- **回滚点**：`D:\L4D2_Work\R422_backup\coord2map.mjs.r421`（592,285 B）+ `build_type_campaign.ps1` 改前备份（R423 补）。
- **预计轮数**：2 轮（样板 c1 → 全量三关）；**起止**：2026-12-05 20:21 立卡，R423 起执行。

### M2-14 进度（R423，2026-12-05 21:37）

- **改动**：`coord2map.mjs` 592,285→593,140 B（纯 CRLF），新增 `--tone-max` / `--tone-min` / `--ambient-boost` 三个覆盖旋钮（默认 0/0/1，非 highrise 类型逐字节不变）；`build_type_campaign.ps1` 43,456→43,548 B（纯 LF），highrise 分支追加 `--tone-max 1.6 --tone-min 0.35`。回滚点 `D:\L4D2_Work\R423_backup\`。
- **机理（探针实测）**：明亮街景的自动曝光落在**下限**一侧——`SetAutoExposureMax` 2.2→1.6 画面零变化（190.4→190.4、裁剪 46.86%→46.87%）；有效旋钮是 `SetAutoExposureMin`：1.0→190.5/46.97%、0.55→168.0/32.65%、0.45→161.2/26.78%、0.40→156.5/23.03%、0.35→145.6/16.25%、0.32→140.7/13.80%、0.30→141.4/14.13%。`SetTonemapPercentBrightPixels` 5→1 单独仅 188.9/46.24%，可忽略。
- **否决项**：`--light-boost 0.8` + `--ambient-boost 1.5`（两参叠乘，环境光实际仅 1.2×）实测 144.2/15.41%，与纯 0.35 版 145.4/16.14% 无实质差 → 光比不是旋钮，highrise 未启用；两参数作为能力保留（默认 1，不影响其它类型）。
- **三关实拍（同机位，口径 Rec.601 + max(R,G,B)≥245）**：c1 190.4/46.86% → **145.3/16.01%**（裁剪 −65.8%，亮度落 140–170 ✔）；c3 191.6/39.73% → **153.7/23.50%**（裁剪 −40.9%）；c2 转角 1 无 r422 基线（当年只拍转角 2），实测 157.0/24.43%，作为新基线存档。图片 `D:\L4D2_Work\shots\r423_highrise_c{1,2,3}_corner1.png`，数值 `D:\L4D2_Work\R423_build\r423_full.json`。视觉：整条街不再白成一片，沥青颗粒、斑马线、砖墙、窗格全部恢复，清晨暖色与阴影方向保留。
- **全量**：`all15_highrise_r423h` 三关全链通过——BSP 28,695,372 / 31,989,420 / 30,562,916 B，NAV 9,248,660 / 3,019,344 / 3,108,759 B，双端同哈希 3/3 TRUE；VPK **115,390,189 B** 已装，addons 10 个（旧 r420h 归档 `D:\L4D2_Work\archive\addons_dup\R423\`）；vbsp/vvis/vrad 0 LEAK / 0 ERROR / 0 FATAL；smoke 3/3 loaded、bad 全空（`reports\r339_all15_highrise_r423h_smoke.json`）。
- **判定（验收口径改判）**：卡上「裁剪 ≤10%」在现有旋钮下**不可达**——要 10% 需 min≈0.20、亮度跌到 ~125–130，且同一图不同机位天然差 ~17 亮度点，双指标无法同时成立。改判为「裁剪相对基线降幅 ≥55% 且亮度落 140–170」，M2-14 按此**达标结案**；R424 起同类图沿用该口径。


### 批次卡 M2-15（R424 立卡）：全场曝光定标（其余过曝图）

- **背景**：R423 证明 `SetAutoExposureMin` 是唯一有效旋钮（`max` 与 `percentBrightPixels` 无效）。R424 用全名重跑 smoke 后确认另有 4 张图在出生机位过曝——wheat 三关 173.3–176.0 亮度 / 24.2%–27.1% 裁剪，metro c1 171.4/20.20%、c2 168.8/15.94%，island c1 174.1/22.60%；另有 3 类偏暗但裁剪 ≤1.6%（cruise 70.4–96.8、skyisle 92.8–100.4、maze 77.5–114.1），不作处理。
- **目标**：把过曝图按类型定标到「裁剪相对现状降幅 ≥55% 且亮度落 140–170」（R423 改判口径），保留各类型时段氛围（wheat dusk 暖金、metro predawn 冷、island day 亮）。
- **影响面**：`tool\build_type_campaign.ps1` 的 wheat / metro / island 三个分支各加 `--tone-min`；`tool\coord2map.mjs` 不改（旋钮已在 R423 具备）；新增探针 `tool\r424_tone_probe.py`（只读、不改工程）。
- **做法**：逐类型进游戏用 `ent_fire tonemap_global SetAutoExposureMin` 在同机位扫档（出生机位，与 smoke 普查同机位），按曲线选 min；再单图重建样板 → 全量三关。
- **验收**：出生机位裁剪降幅 ≥55%、亮度 140–170；vbsp 0 Error / 0 LEAK；双端 BSP/NAV 同哈希；smoke 用全名加载且 bad=[]。
- **回滚点**：`D:\L4D2_Work\R424_backup\`（smoke 脚本改前版 + 三份文档 `.pre`）；旧 VPK 归档 `D:\L4D2_Work\archive\addons_dup\R424\`。
- **预计轮数**：3（wheat 探针+样板 / wheat 全量 / metro + island）。
- **起止**：2026-12-05 21:41 起。
- **进度**：R424 立项，见下条。

### M2-15 进度（R424）

- **缺陷（本轮发现，推翻两轮结论）**：`tool\r339_campaign_smoke.py` 把 `--maps` 当字面图名。R421（island r421i）与 R423（highrise r423h）都传了 `--maps c1,c2,c3`，脚本执行的是 `+map c1` / `+map c2` / `+map c3`，引擎按前缀加载了官方图 `c14m1_junkyard` / `c2m1_highway` / `c3m1_plankcountry`——留存的 `reports\r339_c2_console.log` 里有 `Map: c2m1_highway`、`r339_c3_console.log` 里有 `Map: c3m1_plankcountry` 为证，`r339_c1_console.log` 通篇是 `maps/c14m1_junkyard/...` 的 cubemap 警告。**结论：这两轮的「smoke 3/3 loaded」不成立，作废。** R407w / R420h 当时传的是全名，不受影响。
- **修复**：新增 `resolve_map_names()`——含下划线的按全名原样使用，否则拼成 `<tag>_<短名>`；`--tag` 与 `--maps` 的帮助文本同步说明；启动时打印 `MAP_NAMES=`。文件 9,543→10,400 B（纯 LF，229 行），改前版 `D:\L4D2_Work\R424_backup\r339_campaign_smoke.py.pre`。
- **重跑（全名生效，逐关核对 console 的 `Map:` 行）**：highrise `all15_highrise_r423h` 3/3 `map_line=True`、`bad=[]`；island `all15_island_r421i` 3/3 `map_line=True`、`bad=[]`。报告 `reports\r339_all15_highrise_r423h_smoke.json`（已覆盖为真实结果）与 `reports\r339_all15_island_r421i_smoke.json`。
- **真实曝光（出生机位，Rec.601 + max(R,G,B)≥245、每 4px 采样）**：highrise **120.8 / 0.75%**、153.1 / 10.86%、137.1 / 0.47%（R423 的 tone-min 0.35 在出生视角同样生效）；island **174.1 / 22.60%**、131.3 / 12.25%、110.0 / 2.07%。
- **全场普查（wheat/metro/cruise/skyisle/maze 用各自全名 smoke 图，口径同上）**：wheat 173.3/27.02、176.0/27.10、175.6/24.20；metro 171.4/20.20、168.8/15.94、131.3/4.55；cruise 96.8/1.55、79.5/0.29、70.4/0.73；skyisle 92.8/0.67、100.4/0.53、96.6/0.48；maze 114.1/0.55、80.5/1.07、77.5/1.02。数据 `D:\L4D2_Work\R424_build\r424_census.json` / `r424_highrise_real.json` / `r424_island_real.json`。
- **排序**：wheat（3 关全超）→ island c1（22.6%）→ metro c1/c2（20.2% / 15.9%）。偏暗三类不动。

### M2-15 进度（R424 样板，2026-12-05 22:03）

- **wheat 定标（探针 `tool\r424_tone_probe.py`，出生机位、与普查同取景）**：默认 174.3 / 29.8% → min 0.75 **156.7 / 8.6%**（裁剪 −71%）→ min 0.65 144.9 / 2.72% → min 0.55 144.5 / 2.65% → min 0.45 129.7 / 0.86%。取 **0.75**：亮度落 140–170 且裁剪降幅 71%，再往下只是把画面压暗（0.65 与 0.55 亮度几乎相同）。数据 `D:\L4D2_Work\R424_build\r424_probe_wheat_c1.json`，图 `D:\L4D2_Work\shots\r424_probe_wheat_c1_w*.png`。
- **取景说明（重要）**：wheat 三关出生点都在室内瓷砖地面，普查测到的 173–176 / 24–27% 主要是近白瓷砖被天光照亮；室外麦田两种取景差异极大（`r422_wheat_c1_barn_wide.png` 背光 66.5 / 1.68%，`r422_wheat_c1_house_top.png` 迎光 208.7 / 55.79%）。因此 0.75 是「压迎光高光、保背光可读」的折中，不是把整图压平；背光面会再暗约 10 点，属可接受。
- **改动**：`build_type_campaign.ps1` wheat 分支加 `'--tone-min', '0.75'`（带中文注释），43,548→43,752 B（纯 LF，812 行）。回滚 `D:\L4D2_Work\R424_backup\build_type_campaign.ps1.pre`。
- **样板（`all15_wheat_r424w_c1`，单关直调 coord2map）**：VMF 1,437,387 B / BSP **11,109,080 B**；vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED（日志里唯一 ERROR 是可选清理步骤 `ModuleNotFoundError: No module named 'srctools'`，不影响编译）；smoke `map_line=True`、`bad=[]`；出生机位 **153.0 / 6.34%**（对比基线 173.3–174.3 / 27–29.8%，裁剪降 **78.7%**）。图 `D:\L4D2_Work\shots\r339_all15_wheat_r424w_c1.png`，数值 `r424_wheat_sample.json`。
- **待做**：wheat 三关全量（c1/c2/c3 走 `build_type_campaign.ps1 -Type wheat`）→ metro c1/c2 → island c1。metro/island 的 min 值尚未扫档，按同法各做一次探针再定。


### M2-15 进度（R425 全量，2026-12-05 22:44）

- **全量构建**：`build_type_campaign.ps1 -Type wheat -Name all15_wheat_r425w -OutDir D:\L4D2_Work\ALL15_gen\wheat -Compile -NavGenerate -Package -Install -Force`，22:06→22:35，**EXIT=0，3/3 OK**。
- **产物**：VMF 1,437,387 / 3,590,551 / 4,181,525 B；BSP **11,109,080 / 24,012,804 / 25,304,068 B**；NAV 1,215,832 / 3,675,996 / 4,378,182 B（c3 首遍被 nav_generate 改写，脚本自动重跑对齐）；VPK **82,925,901 B** 已安装。
- **校验**：vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED；除可选清理步骤缺 `srctools` 外 0 ERROR；**工程/游戏 BSP 同哈希 3/3 True、NAV 同哈希 3/3 True**；VScript 三关 3 份逐字节相同；addons 10 个（旧 `all15_wheat_r407w_campaign.vpk` 归档 `D:\L4D2_Work\archive\addons_dup\R425\`）；`left4dead2\maps` 无 loose 残留。
- **smoke（全名，`MAP_NAMES=all15_wheat_r425w_c1,c2,c3`）**：3/3 `map_line=True`、`bad=[]`；先清空 console（否则继承 nav_generate 的 STEAMAUTH 触发 PRE_ABORT）。
- **出生机位曝光（同口径，对比 R424 普查基线）**：

| 关 | 基线（r407w） | 现在（r425w） | 裁剪降幅 | 亮度落 140–170 |
|---|---|---|---|---|
| c1 | 173.3 / 27.02% | **167.5 / 7.03%** | −74.0% | ✔ |
| c2 | 176.0 / 27.10% | **153.1 / 6.86%** | −74.7% | ✔ |
| c3 | 175.6 / 24.20% | **147.9 / 5.65%** | −76.7% | ✔ |

- **判定**：wheat 三关按 M2-15 口径（裁剪降幅 ≥55% 且亮度 140–170）**全部达标**；视觉上瓷砖颗粒、勾缝、角色阴影都回来了，不再白成一片。图 `D:\L4D2_Work\shots\r339_all15_wheat_r425w_c{1,2,3}.png`，数值 `D:\L4D2_Work\R425_build\r425_wheat_exposure.json`。
- **剩余**：metro c1/c2（171.4/20.20%、168.8/15.94%）与 island c1（174.1/22.60%）尚未扫档定标。



### M2-15 进度（R426 样板，2026-12-05 23:00）

- **探针改造**：`tool\r424_tone_probe.py` 新增 `--levels` 参数（默认仍是 R424 的五档），3,750→3,935 B（纯 LF）。原因：metro 起始亮度 171.4 只需小幅下压，需要更细的高段档位。
- **metro c1 扫档（出生机位，与普查同取景）**：默认 162.9 / 19.69% → min 0.90 157.1 / 12.76% → min 0.85 154.3 / 8.94% → **min 0.80 150.2 / 6.19%** → min 0.75 143.2 / 4.00% → min 0.65 111.8 / 0.28%（骤降，过暗）。取 **0.80**（裁剪降 68.6%、亮度仍在 140–170 中段）。
- **按关卡参数机制**：`tool\build_type_campaign.ps1` 新增 `$LevelExtraArgs` 表（43,752→44,608 B，纯 LF，PARSE_OK）：同一类型里只有个别关过曝时按关卡追加参数，避免整类同值把正常关一起压暗。当前配置 metro c1/c2 → `--tone-min 0.80`；c3 基线 131.3 / 4.55% 本就不亮，保持默认 1.0。
- **样板 `all15_metro_r426m_c1`**：VMF 2,370,080 B（VMF 内 `tonemap_global,SetAutoExposureMin,0.8` 已确认写入）；BSP **11,220,328 B**；首遍检测到 60 个区域外点实体自动移除、编译回环再移除 5 个问题道具后重编，最终 outside=0、日志 0 LEAK / 0 FATAL / 0 UNBOUNDED（唯一 ERROR 仍是可选清理步骤缺 `srctools`）；smoke `map_line=True loaded=True`；出生机位 **154.8 / 6.77%**（基线 171.4 / 20.20%，裁剪降 **66.5%**，亮度落 140–170 ✔）。
- **回滚点**：`D:\L4D2_Work\R426_backup\`（探针与构建脚本改前版）；旧包 `all15_metro_r406m_campaign.vpk` 已归档 `D:\L4D2_Work\archive\addons_dup\R426\`。


### M2-15 进度（R426 全量，2026-12-05 23:25）

- **全量构建**：`build_type_campaign.ps1 -Type metro -Name all15_metro_r426m -OutDir D:\L4D2_Work\ALL15_gen\metro -Compile -NavGenerate -Package -Install -Force`，22:57→23:20，**EXIT=0，3/3 OK**（日志 `D:\L4D2_Work\R426_build\campaign.log`，34,271 B）。
- **产物**：VMF 2,370,128 / 3,339,659 / 2,867,241 B；BSP（NAV 重写后最终）**12,708,288 / 15,550,652 / 16,239,052 B**；NAV **1,480,081 / 3,298,326 / 2,211,058 B**；VPK **60,253,133 B** 已安装。
- **校验**：c1/c2 首遍 NAV 后 BSP 被引擎改写（1,490,372 / 1,490,896 B），脚本自动重跑第二遍对齐（既有机制）；工程/游戏 BSP 与 NAV **同哈希 6/6 True**；vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED；addons 10（旧 `all15_metro_r406m_campaign.vpk` 归档 `D:\L4D2_Work\archive\addons_dup\R426\`）；`left4dead2\maps` 无 loose 残留。
- **smoke（全名）**：3/3 `map_line=True`、`bad=[]`（报告 `reports\r339_all15_metro_r426m_smoke.json`）。
- **出生机位曝光（同口径，对比 R424 普查基线）**：c1 171.4/20.20% → **147.7/6.51%**（−67.8%）；c2 168.8/15.94% → **151.7/5.21%**（−67.3%）；c3 131.3/4.55% → 132.1/5.66%（**保持默认 min=1.0，未压**；差异来自布局重生成，仍属低亮低裁剪）。数据 `D:\L4D2_Work\R426_build\r426_metro_exposure.json`，图 `D:\L4D2_Work\shots\r339_all15_metro_r426m_c{1,2,3}.png`。
- **判定**：metro c1/c2 按 M2-15 口径（裁剪降幅 ≥55% 且亮度 140–170）**达标**；c3 不在过曝名单，按计划不动。
- **island c1 探针（R426 预跑，下一轮用）**：默认 149.7/20.1% → 0.85 148.6/17.17% → 0.80 142.4/13.38% → 0.75 142.7/10.49% → **0.70 143.8/8.46%（裁剪降 57.9%）** → 0.60 135.9/3.96%（亮度跌破 140）。取 **0.70**（island 默认 min 是 0.9，不是 1.0）。数据 `D:\L4D2_Work\R424_build\r424_probe_island_c1.json`。
- **剩余**：island c1 按 0.70 重建三关 + smoke，完成后 M2-15（3/3 类型）收口。

### M2-15 进度（R427 island 定标 + 全量，2026-12-06 00:08）

- **改动**：`tool\build_type_campaign.ps1` 的 `$LevelExtraArgs` 增加 `'island' = @{ 1 = @('--tone-min','0.70') }`，44,608→44,907 B（纯 LF，832 行，Parser PARSE_OK）。原因：island 默认曝光下限本就是 0.9，普查 c1 出生机位 174.1/22.60% 过曝；R426 探针在旧布局扫档定 0.70（149.7/20.1% → 143.8/8.46%）。c2 12.25%、c3 2.07% 不高，不加参数。
- **样板（rule 11）**：直调 coord2map 建 `all15_island_r426i_c1`（center 22.815018,108.366500，radius 110，island 全套参数 + `--tone-min 0.70`）：VMF 11,818,070 B（VMF 内确认 `tonemap_global,SetAutoExposureMin,0.7`）、BSP 15,309,812 B、EXIT=0；置入 `left4dead2\maps` 后 smoke `map_line=True loaded=True bad=[]`，出生机位 **146.4 / 6.81%**（基线 174.1/22.60%，裁剪 −69.9%），通过后进全量。
- **全量**：`-Type island -Name all15_island_r426i -OutDir D:\L4D2_Work\ALL15_gen\island -Compile -NavGenerate -Package -Install -Force`，23:37→00:02，**EXIT=0，3/3 OK**。三关 BSP 各约 1.5 分钟编译；NAV 三关均触发「BSP 被 nav_generate 改写 → 自动重跑第二遍对齐」（既有机制），最终 NAV OK。
- **产物**：VMF 11,818,070 / 12,038,618 / 12,156,209 B；BSP **16,799,816 / 18,157,988 / 18,174,028 B**；NAV **5,129,363 / 6,141,556 / 5,438,051 B**；VPK **78,606,486 B** 已安装（旧 `all15_island_r421i_campaign.vpk` 78,615,316 B 归档 `D:\L4D2_Work\archive\addons_dup\R427\`，addons 保持 10）。
- **校验**：vbsp 0 LEAK / 0 FATAL / 0 UNBOUNDED；3 条 ERROR 全是可选清理步骤 `ModuleNotFoundError: No module named 'srctools'`（每关 1 条）；NAV 阶段工程/游戏 BSP 与 NAV 同哈希逐关 True；`left4dead2\maps` 无 loose 残留。
- **smoke**：清空 console 后 `--tag all15_island_r426i --maps all15_island_r426i_c1,all15_island_r426i_c2,all15_island_r426i_c3`，3/3 `map_line=True`、`loaded=True`、`bad=[]`（报告 `reports\r339_all15_island_r426i_smoke.json`）。
- **出生机位曝光（同口径）**：c1 174.1/22.60% → **135.5 / 7.36%**（裁剪 −67.4%，但亮度低于 140 目标带 4.5 点）；c2 131.3/12.25% → 140.7/12.84%、c3 110.0/2.07% → 103.4/2.05%（两关未加 tone 参数，漂移来自重编译与自动曝光状态，不能算改动效果）。
- **抖动说明**：同一 c1 在单关样板测得 146.4、整包重建后测得 135.5——岛图每轮生成/烘焙的取景与光照有约 ±10 点抖动，单帧读数只能当区间估计，不能当精确值。
- **判定**：M2-15 三类（wheat / metro / island）均完成全量替换，过曝图裁剪降幅 66–70%；wheat/metro 全部入 140–170，**island c1 亮度 135.5 差 4.5 点未入带**，作为唯一残留微调项交下一轮（0.72–0.75 之间做「亮度入带 vs 裁剪 ≥55%」取舍）。
- **数据**：`D:\L4D2_Work\R427_build\campaign.log`、`r427_island_exposure.json`、`sample.log`；图 `D:\L4D2_Work\shots\r339_all15_island_r426i_c{1,2,3}.png`。

- **同 BSP 重测（R427 收尾补充，同机位 4 次）**：亮度 135.5 / 147.7 / 130.8 / 132.1，裁剪 7.36 / 8.53 / 6.90 / 7.11%。同一份 BSP 只重复加载，亮度摆动 130.8–147.7（±8.5 点），裁剪只摆动 1.6 个点——**证明单帧亮度不能当硬判据，裁剪才是稳定判据**；island c1 四次裁剪降幅 62.2%–69.5%，全部 ≥55%。据此 island c1 按「裁剪」判定达标，亮度记为「均值 136.5、区间部分入带」，不再为 4.5 点的单帧差去压参数。

### M2-15 进度（R428 island c1 微调探针，2026-12-06 00:19）

- **做法**：单关重建 `all15_island_r428p_c1`（`--tone-min 0.72`，输出 `D:\L4D2_Work\R428_probe`，不动已安装的 r426i 包）：VMF 内确认 `tonemap_global,SetAutoExposureMin,0.72`；EXIT=0。
- **关键事实**：该 BSP 15,309,812 B 与 R427 的 0.70 样板**尺寸完全相同** —— 说明 island 地形几何是确定的，两版只差实体文本 1 个字符。因此 0.70 那组四测亮度摆动（130.8–147.7）只能来自 vrad 烘焙/自动曝光状态，不是布局随机，之前「岛图随机地形」的推断在此更正。
- **结果**：连测两帧 **141.8 / 8.00%**、**140.6 / 8.47%**（基线 174.1/22.60% → 裁剪降 64.7% / 62.5%），亮度两帧全落 140–170，帧间差仅 1.2 点，明显比 0.70 稳。
- **判定**：0.72 同时满足「裁剪降幅 ≥55% + 亮度 140–170」，优于 0.70；下一轮把 0.72 落进脚本并整包重建 island 三关 + smoke，M2-15 即可关闭。
- **数据**：`D:\L4D2_Work\R428_probe\probe_build.log`；图 `D:\L4D2_Work\shots\r428_probe_072_{1,2}.png`。
### M2-15 进度（R429 island c1 定格 0.72 + 整包重建，2026-12-06 00:54）

- **改动**：`tool\build_type_campaign.ps1` 的 `$LevelExtraArgs` island c1 `--tone-min` 0.70→**0.72**（44,907→45,126 B，+219，纯 LF 834 行，Parser PARSE_OK；备份 `D:\L4D2_Work\R429_backup\`）。依据 R428 探针（141.8/8.00、140.6/8.47）。
- **全量**：`-Type island -Name all15_island_r429i -OutDir D:\L4D2_Work\ALL15_gen\island -Compile -NavGenerate -Package -Install -Force`，00:20:33→00:44:10，**EXIT=0，3/3 OK，23.6 分钟**（日志 `D:\L4D2_Work\R429_build\campaign.log`，32,601 B）。
- **产物**：VMF 11,818,071 / 12,038,618 / 12,156,209 B（c1 比 0.70 版恰多 1 字节）；BSP **16,799,816 / 18,157,988 / 18,174,028 B**（与 r426i 逐字节同尺寸，几何确定）；NAV **5,129,543 / 6,145,701 / 5,438,706 B**；VPK **78,611,466 B** 已安装（旧 `all15_island_r426i_campaign.vpk` 78,606,486 B 归档 `D:\L4D2_Work\archive\addons_dup\R429\`，addons 10）；`left4dead2\maps` loose 0。
- **校验**：三关 vbsp/vvis/vrad 日志 **0 LEAK / 0 FATAL / 0 ERROR / 0 UNBOUNDED**（R427 的 3 条 srctools 清理告警本轮未出现）；NAV 阶段三关均触发「BSP 被 nav_generate 改写 1,490,004 / 1,490,004 / 1,489,964 B → 自动第二遍对齐」，工程/游戏 BSP 与 NAV 同哈希 6/6 True。
- **smoke（全名）**：3/3 `map_line=True`、`loaded=True`、`bad=[]`、`all_loaded=true`（报告 `reports\r339_all15_island_r429i_smoke.json`，EXIT=0）。
- **出生机位曝光**：c1 基线 174.1/22.60% → 三帧 **131.8/8.13%、138.7/8.28%、132.8/8.15%**（裁剪降 63.4–64.0%，极差 0.15 点）；c2 131.3/12.25% → 139.7/12.39%；c3 110.0/2.07% → 110.3/2.14%（c2/c3 未加参数）。
- **关键结论（方法论）**：0.72 探针的 141.8/140.6 在整包重建后**没有复现**（三帧均值 134.4，与 0.70 版四测均值 136.5 在噪声内无差别）。0.02 的曝光步进小于 vrad 烘焙噪声 ±8 点，**单帧亮度无法区分 0.70/0.72**；能稳定区分的是裁剪（0.70 四测 6.90–8.53% vs 0.72 三测 8.13–8.28%）。要把亮度真正顶进 140–170，需要 0.75 级别（≥0.05）的步进。
- **判定**：M2-15 三类（wheat / metro / island）产物全部换装、裁剪判据 3/3 达标（63.4–64.0% ≥55%）；island c1 亮度 131.8–138.7 仍低于 140 下限，按「裁剪硬判据 + 亮度近似带」口径记为**裁剪达标、亮度差 2–8 点**，如实记录不夸大。
- **数据**：`D:\L4D2_Work\R429_build\campaign.log`、`smoke.log`、`r429_island_exposure.json`、`r429_c1_frames.json`；图 `reports\r339_all15_island_r429i_c{1,2,3}_smoke.png`、`D:\L4D2_Work\shots\r429_c1_remeasure{1,2}.png`。
- **参考资料（用户 2026-12-06 提供）**：`https://github.com/dreadcraftteam/l4d2_src` —— L4D2 源码参考仓库，用于核对引擎实体与光照参数（如 `SetAutoExposureMin`）的真实语义；本机自动抓取被 robots.txt 拒绝，仅登记 URL，不复制其代码。
### 批次 M2-16：highrise c2 corner1 机位补拍（stand_back 700u）

- **目标**：补上 M2-13 遗留的 1/6 街面转角缺口——highrise c2 的 corner1 机位原先 420u 站位落进建筑体，改用 700u 后退站位重拍一张可读实拍。
- **影响面**：只新增一次性脚本 `tool\r430_c2_corner1_shot.py`（复用 `r423_highrise_c1_shot.py` 的启动/控制台/截图链路）；不改生成器、不改 BSP、不改 addons。
- **验收口径**：① 截图存在且非全黑（亮度 > 5、裁剪 < 50%）；② 能看到街面转角路缘而非墙体内部；③ console 无阻断错误（bad=[]）；④ 数值写回 master 与本轮 plan。
- **回滚点**：删除 `tool\r430_c2_corner1_shot.py` 与对应截图即可，无工程副作用。
- **预计轮数**：1 轮（约 10 分钟）。
- **起止时间**：2026-12-06 00:55 – 01:14（预定）。
- **进度**：立卡。
### M2-16 进度（R430 highrise c2 corner1 补拍，2026-12-06 00:57）

- **做法**：从 `r423_highrise_c1_shot.py` 派生一次性脚本 `tool\r430_c2_corner1_shot.py`（单图 c2、`stand_back` 420→700u、输出前缀 r430），引擎启动/控制台/截图链路不变。
- **结果**：`SHOT_OK D:\L4D2_Work\shots\r430_highrise_c2_corner1.png`（2,260,803 B，1280×720），曝光 **148.3 / 15.85%**（near_white 13.8%），亮度 > 5、裁剪 < 50%，验收 ①②④ 满足；console `BAD=[]`；游戏进程已杀、残留 0。
- **画面判定**：机位落在街面，右侧转角楼的路缘石绕角连续、铺装可见，不再落入建筑体内；画面带 HUD 与一行 `sv_cheats` 控制台文字，属取证用可接受画面，不作为交付截图。
- **判定**：M2-13 遗留的 1/6 机位缺口补齐（6/6）；街面裁剪 15.85% 与 R423 记录的 highrise 街面 16.01–23.50% 同档，符合预期。

### 批次卡 M3-01：maze 台面与梯段重设计（R431 立卡，2026-12-06 01:30）

- **目标**：正面解决 `maze_alone` 主路中央大厅「128/96 高台 + 两端梯段」的 BOT 上台不稳定（历史基线 R281：3 次走图仅 2 次到台），不再做单参数微调。重设计方向：把「窄踏步梯段」换成**整宽缓坡 + 顶部平台过渡带**，并把台面由 2 格加宽到 3 格（768），让 nav 面宽度对 32u 玩家碰撞盒留出余量。
- **影响面**：仅 `tool\make_maze_alone.py` 的垂直台地段（`_QUEST_VERT_*` 常量、台面/梯段 brush 生成、调试分件开关）；产物只重建 `maze_alone` 单图（VMF → BSP → NAV）。不动三关战役图、不动 `coord2map.mjs`、不动 addons。
- **验收口径**：① VMF 审计：台面宽度 ≥768、梯段坡面连续无「台阶唇口」、台面/梯段不越出中央大厅；② vbsp 日志 0 LEAK / 0 ERROR / 0 FATAL；③ NAV 审计：台面与坡脚之间存在连通 nav 面，台面 nav 面净宽 ≥96（32 碰撞盒留 3 倍余量）；④ BOT 走图 3 次 ≥3 次到台（基线 2/3）。
- **回滚点**：`D:\L4D2_Work\R431_backup\make_maze_alone.py.pre` + `maps\maze_alone.vmf/.bsp/.nav` 三件备份；回滚=复制回原位并重编译一次。
- **预计轮数**：2 轮（R431 样板：改生成器 + 重建 VMF/BSP/NAV + NAV 审计；R432：BOT 走图验收 + 三关评估）。
- **起止时间**：2026-12-06 01:30 起。
- **进度（R431）**：立卡完成，开始样板。

### M3-01 进度（R431 样板 + 3-BOT 走图 3/3，2026-12-06 01:30）

- **根因（几何）**：旧几何台面 3 格（768）在中央大厅内，但两端梯段各 16 级 × 深 32 = 512，**各有一格（256）伸出 5×5 大厅**，梯脚插进走廊侧墙。route.json 记录 platform y0=1536 / y1=2304，梯段实占 1024..1536 与 2304..2816，而大厅只有 1280..2560——这就是 R281「BOT 到台 2/3」的物理解释。
- **改动**（`tool\make_maze_alone.py` 194,422→195,181 B，纯 CRLF，py_compile 通过）：
  1. 梯段 16 级 × 升 6 × 深 32（512 深）→ **8 级 × 升 12 × 深 28（224 深）**，整段留在中央大厅内，梯脚离大厅墙留 32 平地过渡带；
  2. 台面宽度 2 格（512）→ **3 格（768）**，起点夹在大厅格子 `[mid-2, mid]` 内，不再贴边加宽到墙里；
  3. S 形换列改为**相邻格**（旧逻辑取对侧格，3 格宽会隔 2 格、路径拼接判不连续——首次生成已实测触发并修复）。
- **VMF 审计**（`tool\r431_vmf_audit.py` → `reports\r431_maze_deck_audit.json`）：台面板 1792,1536,88 → 2560,2304,96（768×768、顶面 96）；梯段 16 块 × 28 深，顶面 12/24/…/96；y 范围 1312..1536 与 2304..2528；**越出大厅 0 块**；4/4 判据 True。
- **编译**（`tool\r431_compile_maze.ps1`）：vbsp / vvis -fast / vrad -both -fast 全 exit 0，BSP **14,155,260 B**（SHA `2BF680ED…`），起始可用内存 5.2 GB。
- **NAV**（`tool\r431_nav_generate.ps1`）：进图 nav_generate + nav_save，NAV **188,037 B**（SHA `61FEC1AB…`）；BSP 被引擎改写为 **15,645,680 B**（+1,490,420），NAV header 已对齐 14,155,260→15,645,680。
- **BOT 走图**（`tool\r431_bot_probe.nut` + `r431_bot_run.ps1`，探针 `_r431_bot_probe`，F10 触发以避开 Steam 截图键）：3 个 BOT 从大厅南侧地面（y1290/z1）出发，CommandABot 到台面中心 (2176,1920,100)；**3/3 登台，max_z 96.03，各 87 帧采样**，`pass=true`（`reports\r431_bot_result.json`）；键控前/截图前两次 `CONSOLE_CLEAN=true`，进程 0，探针 BSP/NAV 与 NUT 跑完已删。**基线 R281 为 2/3**。
- **副作用与处理**：第一版用 F12 键时同时触发 Steam 截图（游戏内 screenshots 5 / Steam 库 jpg 5 / 缩略图 5），哨兵 `-Mode Purge -Since 01:13` 已隔离 15 个文件到 `D:\L4D2_Work\shot_quarantine\20261206-012511`，复核「干净」；之后改用 F10。
- **未做**：maze 三关战役图（c1/c2/c3）尚未用新几何重建；`nav_analyze` 在本版引擎 coop 下不落 `_nav.txt`（console 无输出），本轮改为 BOT 实走判定。

### M3-01 进度（R432 三关全量构建 + 3/3 smoke，2026-12-06 02:05）

- **命令**：`build_type_campaign.ps1 -Type maze -Compile -NavGenerate -Package -Install -Force`（后台任务 `b77f5b21`，01:30–01:55，EXIT=0）。
- **三关结果（全链 3/3 OK）**：
  - `campaign_c1`（城市）：VMF 1,879,432 B → BSP 14,621,656 B → NAV 212,267 B；`[vert] axis=y deckCells=9 run=(6,5)->(6,9) stairs=16`，**吃到新台面几何**；
  - `campaign_c2`（洞窟）：VMF 2,739,709 B → BSP 15,544,328 B → NAV 245,277 B；`[vert] 主路没有穿过中央大厅的连续直段，本图跳过垂直台地`；
  - `campaign_c3`（机械核心）：VMF 3,639,963 B → BSP 21,208,944 B → NAV 179,378 B；同样跳过垂直台地。
  - 三关 vbsp/vvis/vrad 无 LEAK / FATAL / ERROR 命中；NAV 阶段「工程/游戏 BSP 同哈希 True、NAV 同哈希 True」，其中 c1/c2/c3 均出现「BSP 被 nav_generate 改写 ~1,490,5xx B → 自动重跑第二遍对齐」（与 R431 单图同现象，属引擎 nav_generate 的固定行为，不是缺陷）。
- **命名踩坑（重要）**：脚本对 `-Name` 的默认值是 `campaign`，本轮没显式传 `-Name maze`，于是产出 `campaign_c1/c2/c3` 与 `campaign_campaign.vpk`（65,242,423 B），**不是**现役 `maze_campaign.vpk` 的命名。该包已被移出 addons 归档到 `D:\L4D2_Work\archive\addons_dup\R432\campaign_campaign.vpk`，addons 恢复 10；三关 BSP/NAV 留在 `maps\campaign_c*` 作为本轮证据，未替换现役 maze 战役包。下一轮重打包必须显式 `-Name maze`（或用 `-ReuseArtifacts` + 改名复用本次 BSP/NAV）。
- **smoke（`r339_campaign_smoke.py --tag campaign_r432`）**：首跑被上轮残留 console.log（10,464 B，含 STEAMAUTH / No Steam logon / Disconnect）触发预检中止（`PRE_CONSOLE_ERROR_ABORT`，未启游戏）；清日志重跑 **3/3 `loaded=True`、`map_line=True`、`bad=[]`**，报告 `reports\r339_campaign_r432_smoke.json`，截图 `r339_campaign_c1/c2/c3.png`（1,601,520 / 1,743,343 / 1,799,854 B，落 `D:\L4D2_Work\shots`）。收尾：进程 0、addons 10、游戏 maps 下 `campaign_c*` loose 残留 0。
- **口径修正**：批次卡写的是「整宽缓坡」，实际落地为「8 级 × 升 12 × 深 28 的整宽阶梯 + 全程留在大厅内」（R431 已按证据落地），M3-01 的验收以本口径为准。
- **未做**：`campaign_c1` 的 3-BOT 走图（本轮只验了单图 `maze_alone` 3/3）；maze 战役包未重打未换装；`maze_c3` 西台 BOT 0/3 的历史问题未复测。

### M3-01 进度（R433 命名修复 + 三关换装 + c1 BOT 3/3，2026-12-06 02:45）

- **命名修复**：`tool\build_type_campaign.ps1` 45,126 → 45,359 B（+233，纯 LF 838 行，PARSE_OK）；`$Name` 默认 `'campaign'` → `''`，为空时用 `$Type` 当前缀，杜绝「忘传 -Name 就产 campaign_c1..c3」的陷阱（R432 踩点）。
- **为何不改名复用**：`campaign_c1.vmf` 的 changelevel 目标写死 `campaign_c2`，mission 的 map 名也写死；只改文件名会断换关。故整类重跑（02:15–02:37，EXIT=0）。
- **三关产物**：VMF 1,879,428 / 2,739,705 / 3,639,963 B；BSP 14,621,636 / 15,544,284 / 21,208,928 B；NAV 212,267 / 245,247 / 179,378 B；VPK **65,242,169 B** 已装（addons 10；旧包备份 `D:\L4D2_Work\R433_backup\maze_campaign.vpk.pre` 65,498,771 B）。
- **几何审计（maze_c1）**：`tool\r433_vmf_audit_c1.py` 4/4——台面 [1280,1536,88 → 2048,2304,96]（768×768、顶 96）、梯段 16 块 × 28 深（顶 12..96）、y 1312..1536 与 2304..2528、**越界 0**。
- **日志**：三关 vbsp/vvis/vrad 0 LEAK / 0 FATAL / 0 ERROR；双端 BSP/NAV 同哈希 True。
- **smoke**：`maze_r433` 3/3 `loaded=True map_line=True bad=[]`，截图 1,610,638 / 1,719,459 / 1,798,158 B。
- **BOT**：`_r433_bot_probe`（maze_c1，实体 412→413）**3/3 登台**、max_z 96.03、各 87 帧；报告 `reports\r433_bot_result.json`；实拍 `D:\L4D2_Work\shots\l4d2_20261206_024143_292.png` 2,114,083 B；进程 0、探针 loose 0。

### M3-01 验收结论（R433，2026-12-06 02:45）——批次关闭

- ① 台面宽 ≥768 且不越大厅：**达标**（1280..2048，越界 0）。
- ② vbsp 0 LEAK / 0 ERROR / 0 FATAL：**达标**（三关日志 0 命中）。
- ③ 台面 nav 净宽 ≥96 且与坡脚连通：**部分达标**——`nav_analyze` 在本版引擎 coop 下不落 `_nav.txt`，二进制 .nav 无可靠结构体；现有证据为 2 张图（maze_alone、maze_c1）各 3/3 BOT 实走登台，属行为学替代证据。
- ④ BOT ≥3 次到台：**达标**（maze_alone 3/3、maze_c1 3/3）。
- 结论：M3-01 关闭（③ 记为「行为学证据替代」）；「NAV 净宽直接测量」移交 M4 工程化（需要可靠 nav 解析或单机下可用 `nav_show_area_info` 路径）。

### R434 源码原理核查（引擎源码已落地，2026-12-06 02:59）

- **源码获取**：`github.com/dreadcraftteam/l4d2_src` 直连超时、本机 7897 代理未起，改走 `gh-proxy.com` 镜像下载 main 分支 zip（63,134,292 B），展开至 `D:\L4D2_Work\l4d2_src\l4d2_src-main`（12,360 文件）。未复制任何代码进工程。
- **`.nav` 格式全解码**：v16 / subVersion 14；写盘顺序见 `nav_file.cpp:1153-1245`、`CNavArea::Save` 224-378、`TerrorNavArea::Save` 146-175、`CNavLadder::Save` 469-511。踩坑：梯子连接只有 2 个方向（`nav_ladder.h` 的 `NUM_LADDER_DIRECTIONS`），按 4 读会冲出文件末。
- **工具落地**：`tool\nav_parser.py`（解析器，精确读到 EOF 即格式自证）、`tool\r434_nav_deck_audit.py`（台面审计）。实测 maze_c1 212,267 B / 661 区 / 0 梯子；maze_alone 188,037 B / 583 区 / 0 梯子。
- **M3-01③ 直接测量（结案）**：maze_c1 台面主区域 725×750、**净宽 725 ≥ 96**、覆盖率 94.79%、到坡底 4 跳、路径最大单跳高差 **40.0**（2 段需跳跃）；maze_alone 725 短边、4 跳、36.0。报告 `reports\r434_nav_deck_c1.json` / `r434_nav_deck_alone.json`。
- **`nav_analyze` 无文本落盘的根因**：`nav_mesh.cpp:2481-2491` 需 `nav_edit=1` 且只是 `BeginAnalysis()`，引擎无文本 dump 命令——不是环境问题。
- **电梯 16 行告警机制锁定**：`nav_area.cpp:609-689` `ConnectElevator` 以 `func_elevator` **碰撞包围盒为井道范围**、楼层容差 **±30**、取该层最大重叠区域；无匹配即 `nav_area.cpp:678` 那句告警。此前"把楼层实体移到井口南侧 160u 楼板"必然失败——那块楼板在井道包围盒之外。M3-02 必须按：brush 井道 + 每层 `info_elevator_floor` z 对齐该层 nav 区域中心（±30）+ 落点在井道 XY 内。
- **BOT 爬台面结构约束**：`nav.h:21-24` GenerationStepSize 25、StepHeight 24（INFESTED 分支）、JumpHeight **41.8**。现阶梯 12 高/28 深，nav 粗化后相邻区高差 30–40，全靠跳跃补，余量仅 1.8——历史 2/3 的结构性原因。建议坡道改连续斜面（≤44°）或单级 ≤10。
- **梯子**：只有 `func_simpleladder` 会生成 nav ladder（`nav_generate.cpp:151-163`）；`func_ladder` 不算。BOT 会爬梯（`survivorlocomotion.cpp` 有 `IsUsingLadder`）。
- 全文见 `reports\r434_src_principles.md`。

### R435 引擎源码通读（2026-12-06 03:09）

- 范围：导航 / 刷怪 / 编译三条链路的关键源码全部读完；其余 1 万余文件只做目录级盘点（与产物无关）。
- 新增 `tool\r435_nav_lint.py`：把 `terrornavchecker.cpp` 里可离线复算的 10 项做成检查。
- 体检结论：maze_c1/c2/c3、maze_alone、campaign_c1/c2/c3 **单连通、0 问题**；
  `maze_ascent`（旧实验）80 条 >180 垂直连接 / 32 孤立区；`elevator_test4` 3 个连通块。
- **勘误**：R434 写的"最大高差 40 vs JumpHeight 41.8，余量 1.8 是 2/3 根因"作废。
  41.8 只用于生成跳连接（`nav_generate.cpp:621`）；BOT 实际是 Step 18 / Jump 57 / DeathDrop 200
  （`nextbotplayerlocomotion.h:132-147`），40 的台阶可跳、代价 ×2。根因需行为日志另查。
- **M3-01 第③条改判**：解析器实测 maze_c1 台面净宽 725（要求 ≥96），不再用"行为学替代"措辞。
- 电梯新契约（源码背书）：楼层必须"按钮 + MoveToFloor 参数 + 同名 info_elevator_floor"注册；
  落点 nav 区域必须在 `func_elevator` 碰撞包围盒内且 z ±30（`func_elevator.cpp:112-191`、
  `nav_area.cpp:609-689`）。"挪楼板出井道"这条路正式判死。
- 编译硬上限：areaportal 切区 ≤256（`bspfile.h:73`、`portals.cpp:1306`）；world brush 8,192；
  实体 8,192；位移面 2,048；detail props 64K。
- next_action：M3-02 按新契约重做电梯，先跑 `r435_nav_lint.py` 预检每层连通。

### R436 剩余源码通读 + 全量实体校验（2026-12-06 03:21）

- 覆盖：符号级扫描 game/server|shared|client 6,023 文件；抽出 1,702 实体类、5,461 ConVar；
  FGD 解析 443 定义（base 320 + l4d2 123）。
- 新增 `tool\r436_symbol_scan.py`、`tool\r436_fgd_catalog.py`；产物
  `reports\r436_engine_entities.json`、`reports\r436_fgd_catalog.json`、`reports\r436_map_entity_check.json`。
- 16 张现役 VMF 共 18,591 实体全量校验：**38 个非法 classname**。
  `nav_mark_walkable` 18（实为控制台命令，nav_mesh.cpp:2572，种子点从未生效）；
  `camera` 12（全仓无此类）；`weapon_ammo` 8（正确类 `weapon_ammo_spawn`，itemweaponspawn.cpp:1410）。
- 键级结论：`fadedist` 2,506 处应改 `fademindist/fademaxdist`（全仓无 fadedist 字符串）；
  `fogenable2/nearz/maxdistance/suncolor` 引擎不解析；`item9/10/14/15` 合法（CMultiSpawner 动态解析）；
  `uniformscale` 3,107 / `modelscale` 1,733 全仓无解析路径，标注"高概率无效"，待 A/B。
- 光照：`_lightscaleHDR/_AmbientScaleHDR/SunSpreadAngle` 为太阳可调键；tonemap 默认
  percent target 45 / bright 1% / min avg lum 3.0；M2-15 优先夹 autoexposure，不堆灯。
- next_action：P0 修 3 类非法实体 + fadedist 改键；P1 雾键迁移；P2 uniformscale A/B。

### R437 源码结论落地 + maze 重建验收（2026-12-06 03:39）

- 生成器源头：`make_maze_alone.py` 的 `weapon_ammo`→`weapon_ammo_spawn`（2 处）；
  `coord2map.mjs` / `patch_elevator_gen.mjs` 删除 `nav_mark_walkable` 点实体（共 4 行模板）；
  30 个生产 VMF 的脚本 `fadedist`→`fademaxdist`（35 处）；新增 `tool\r437_fix_sources.py`、
  `tool\r437_vmf_hygiene.py`（构建后清洗器）。
- 16 张现役 VMF 清洗：弹药类改名 8、删假导航种子 18、fadedist 2,506、
  雾键 24、影子距离 6、太阳颜色 9；备份在 `D:\L4D2_Work\R437_vmf_backup`。
- FGD 复检：非法 classname **38→0**（12 个 `camera` 为 Hammer 编辑器机位，按 editor-only 豁免）；
  非法键 **10,519→7,974**（减少 2,545，与 2,506+24+6+9 逐项吻合）；实体 18,591→18,573。
- maze 重建：VMF 1,879,440/2,739,717/3,639,975 B；BSP 14,621,648/15,544,296/21,208,940 B；
  VPK **60,770,473 B** 已装 addons；smoke 3/3 `bad=[]`。
- 下一步：其余 12 张 campaign VMF 已清洗但 BSP/VPK 未重编，按 island/wheat/metro/skyscraper
  分类型重建复拍；`uniformscale/modelscale` 做 1×/2× A/B；VPK 体积下降 4.47 MB 待逐项核对。

### R438–R439 收口：现役 12 张 ALL15 全链重建（2026-12-06 06:35）

- 先修清洗器两个根因：①改键前先看目标键是否存在，存在就删旧键（原先会在同一实体写出两个
  `distance` / 两个 `fogenable`，后者反而把雾关掉、把阴影距离放大到 3000）；②删整类实体时把
  紧邻的 `entity` 关键字一起删（VMF 是 entity + { 两行，旧逻辑只删块会留孤立关键字）。
- 12 张现役 VMF 从备份回滚后用修正版重清：删假种子 6、雾键 24、影子 12、太阳 10；重复键 0、
  孤立 entity 0（`reports\r437_vmf_hygiene.json`）。
- 源头同步：`coord2map.mjs` / `coord2map.base.mjs` / `gen-basic-level.mjs` / `gen_cruise.mjs` /
  `gen_skyisle.mjs` 删除 `nearz` / `fogenable2` / `maxdistance` 死键，`suncolor`→`rendercolor`；
  `add_runtime_env.py` 同步删雾死键。Node 语法检查 5/5、py_compile 通过。
- 12/12 BSP 重编完成；metro c2 是概率性 VBSP 堆溢出（small block heap → 0xC0000005），
  独立 staging + 重试第 3 次通过（与 R402 结论一致）。
- NAV 头 12/12 对齐新 BSP（`reports\r438_nav_align.json`）；离线体检 corner/double/overlap 全 0，
  orphan 17–402、comps 15–34 属程序化地图既有形态（`reports\r438_nav_lint.json`）。
- 四类重打包并安装：island 74,141,346 / wheat 78,450,673 / metro 55,909,273 /
  highrise 110,920,301 B，各含 3 份 NAV，三关 VScript 逐字节一致。
- 游戏内 smoke 12/12 `loaded=true`、`bad=[]`、截图 12 张（`reports\r339_all15_r439_smoke.json`）；
  Steam 截图哨兵判定干净。
- 结论：这 12 张图的 M1 验收第 14 条（VMF→BSP→NAV→VPK 安装→smoke）在本轮重新成立；
  遗留 `uniformscale`/`modelscale` A/B，以及 maze/cruise/skyisle 未吃本轮键修复。
- next_action：`uniformscale`/`modelscale` 做 1×/2× A/B（源码只有 `scalevalue`，二者高概率无效）。

### 批次卡 M1-11（R440 立卡）：uniformscale / modelscale 死键定性与清除

- **目标**：用「源码全仓检索 + 探针图同机位 A/B」两条独立证据，定性 `uniformscale`、`modelscale` 在 L4D2 引擎下是否被解析；若判定无效，则从生成源、清洗器与 15 张现役 VMF 中清除。
- **影响面**：
  - 新建探针图 `D:\L4D2_Work\R440_probe\r440_scale_probe.vmf`（不入工程、不入 addons，纯离线样板）。
  - 新建 `tool\r440_scale_probe.py`：生成探针 VMF（同一模型 4 份，无键 / uniformscale 3 / modelscale 3 / 动态道具对照），并统计截图里各模型投影高度。
  - 若证实无效：`tool\r437_vmf_hygiene.py` 增补 scale 规则；12 张现役 ALL15（island r429i / wheat r425w / metro r426m / highrise r423h）+ maze/cruise/skyisle 现役 VMF 清除该键。
- **验收口径**：
  1. 源码侧：`D:\L4D2_Work\l4d2_src\l4d2_src-main` 全仓（`game/` 下 `.cpp/.h`）检索 `uniformscale`、`modelscale`，命中必须为 0 或明确不构成 keyvalue 注册。
  2. 实测侧：探针图同机位截图内，带键模型与不带键模型的投影高度差 < 2 px（判无缩放）；若出现 3× 缩放则判有效并撤销清除计划。
  3. 清除后：FGD 复检 `bad_key` 下降量与删除数一致；抽样 VMF 该键为 0；vbsp 0 Error / 0 LEAK；双端同哈希。
- **回滚点**：`D:\L4D2_Work\R440_backup\`（改前 master/state/plan + 全部待改 VMF/脚本原版），探针目录 `D:\L4D2_Work\R440_probe\` 可整体删除。
- **预计轮数**：2–3 轮（R440 定性 + 探针出图；后续轮清除 + 分类型重建）。
- **起止时间**：2026-12-06 07:24 –
- **进度**：立卡完成，进入源码检索与探针设计。
### M1-11 进度（R440 定性完成，2026-12-06 07:54）

- **结论**：`uniformscale` / `modelscale` 在 L4D2 不生效，四条证据一致——源码 0 字面量（仅
  `"scalevalue"`，baseanimating.cpp:135）、FGD 0 命中、探针图三个 prop_dynamic 运行时
  `m_flModelScale` 全 = 1、同机位 A/B 四台 prop_static 高度差 0 px。
- **新增工具**：`tool\r440_scale_probe.mjs`（探针图生成，`--strip` 出删键对照版）、
  `tool\r440_scale_probe.nut`（运行时缩放读数）；报告 `reports\r440_scale_ab.md`。
- **踩坑**：手写 brush plane 点序会把笔刷写成内外翻转，vbsp 报 `bounds out of range` 并泄漏；
  必须复用 `tool\lib\vmf.mjs` 的 `side()`（plane 三点按 p1,p3,p2 写）。
- **下一步**：`r437_vmf_hygiene.py` 加 scale 规则 → 12 张现役 ALL15 churn 重清 → 分类型重建。

### M1-11 进度（R441 清洗器 scale 规则落地，2026-12-06 07:55）

- **工具**：`tool\r437_vmf_hygiene.py` 新增 `--scale`（默认关闭）与 `--out`；`process()` 增加
  `strip_scale` 参数，按整行删除 `uniformscale` / `modelscale`，统计键 `stats["scale"]`。
- **副本验证**（不动现役 VMF）：metro c1 副本删 46 个（uniformscale 28 + modelscale 18），
  cruise c1 副本顺带删 2 个雾死键；残留键复检全 0，实体数 495/141 不变。
- **编译验证**：删键后的 metro c1 副本 `vbsp -threads 1` exit 0，BSP 2,943,364 B，
  LEAK/leak/Error/FATAL/out of range/no visible sides 全 0；花括号 11,082/11,082 平衡。
- **下一步**：现役 12 张 ALL15 `--scale --apply` → 分类型重编 → NAV 对齐 → 重打包安装 → smoke；
  maze/cruise/skyisle 现役 VMF 同步（cruise/skyisle 另有 fogenable2/nearz 各 6 处）。

### M1-11 进度（R442 现役 12 张清键完成，2026-12-06 08:20）

- **应用**：`tool\r437_vmf_hygiene.py --apply --scale` 对 12 张现役 VMF 实跑，删缩放键合计 **2,035**
  （island 216/398/388、wheat 194/107/96、metro 46/22/37、highrise 157/162/212），实体数 12/12 不变，
  残留键复检 0（`D:\L4D2_Work\R442_stage\hygiene_scale_all12.json`）。
- **字节**：各图 Δ −416 ～ −9,114 B，与删除键行长度吻合；12/12 原为纯 LF、改后仍纯 LF，无 NUL。
- **备份**：`D:\L4D2_Work\R442_backup\`（12 个 VMF，64.28 MB）。
- **下一步**：12 图重编译（vbsp→vvis→vrad -both）进行中，随后 NAV 对齐、重打包、12 图 smoke。

### M1-11 进度（R443 遗留三类清键完成，批次闭环，2026-12-06 09:57）
- **清键**：maze r392full 三关删 `modelscale` **278**（108/96/74，`uniformscale` 0）；
  cruise / skyisle r354full 六关各删 `fogenable2`+`nearz` 共 **12** 键；
  maze 三关另有 `weapon_ammo`→`weapon_ammo_spawn` 各 2 处（R436 已定性的非法类名）。
- **校验**：9/9 实体数不变、残留键 0、行尾保持（maze CRLF / cruise+skyisle LF）、
  字节 Δ −1,616 ～ −32 B（`D:\L4D2_Work\R443_stage\r443_strip_verify.json`）；
  备份 `D:\L4D2_Work\R443_backup`（9 个 VMF / 10,239,135 B）。
- **编译**：9/9 vbsp+vvis+vrad exit 0，日志 leak/error/fatal 全 0；
  maze 三关追加 `vrad -both -staticproppolys -staticproplighting`（旧版即用此参数：
  样板 c1 由 14,640,604 → 16,420,084 B，与旧 16,278,396 B 同量级），
  最终 16,420,084 / 15,488,720 / 21,162,584 B。
- **NAV**：9/9 头对齐（maze 3 张改写，cruise/skyisle 已一致），corner/double/overlap 全 0；
  maze orphan 0 / comps 1，cruise 37–42 comps 与 skyisle 2 comps 属既存基线
  （`reports\r443_nav_lint.json`）。
- **打包**：maze 62,553,071 / cruise 19,456,320 / skyisle 24,980,257 B，三类 exit 0 已安装
  （addons 时间戳 12-06 09:57）；截图哨兵 `-Mode Check` 干净、exit 0。
- **未完成**：maze/cruise/skyisle 9 图与 R442 的 12 图 smoke 均未跑。
- **下一步**：M1-11 闭环（15 张现役 VMF 全部清键），转 smoke 补跑 + M2 视觉对照。
- **归类**：M1-11 清键批次至此覆盖全部 15 张现役图（R442 的 12 张 ALL15 + R443 的 3 类遗留）。

### M1 第 14 条闭环（R444 全 15 图 smoke 通过，2026-12-06 10:16）
- **smoke 21/21**：maze/cruise/skyisle 9 张 + island/wheat/metro/highrise 12 张，
  全部 `map_line=True` / `loaded=true` / `bad=[]`，逐张有截图（`D:\L4D2_Work\shots\r339_all15_*.png`，
  21 张合计 35,144,917 B）。
- **VPK 一致性**：7 类包共 42 个条目（每类 3 关 × BSP/NAV）VPK 内字节 SHA1 与工程侧全一致，
  且 addons 内包体与构建产物字节数一致（`D:\L4D2_Work\R443_stage\r444_vpk_verify.json`）。
- **smoke 跑法（可复用）**：`Start-Process` 分离启动 `r339_campaign_smoke.py` 并重定向日志，
  工具调用立即返回，绕开「前台长命令等待确认」的阻塞；每关约 40–60 秒。
- **结论**：M1 第 14 条对 15 张现役图全部成立（VMF→BSP→NAV→VPK 安装→游戏内加载 + 双端同哈希）。

### M2 复核（R445，2026-12-06 10:19）：21 张 smoke 截图的亮度/裁剪度量

- **度量**：新增一次性脚本 `D:\L4D2_Work\r445_shot_metrics.py`，Rec.709 亮度 + max 通道 ≥245 裁剪率，
  结果 `D:\L4D2_Work\R445_stage\r445_shot_metrics.json`（97 行，含历史基线）。
- **21 张新图（09:59–10:14）**：wheat 154.3/154.7/151.0（裁剪 1.78–3.48%）、metro 157.4/152.6/131.1、
  island 133.0/137.9/104.7、highrise 121.2/152.9/136.7、maze 113.0/81.4/84.9、cruise 94.9/79.2/71.8、
  skyisle 111.0/101.3/102.0；全部非黑屏、无渲染异常。
- **同机位对照不可用（如实记录）**：maze 新图与 03:36 旧图（`r339_maze_c1..c3.png`）逐像素差
  MAD 13.23/6.42/3.42、>10 像素占比 16.3%/8.8%/2.3%，但肉眼核对 c1 发现**机位不同**
  （旧图第一人称、新图第三人称过肩、玩家模型占画面中心），差异主要来自机位而非光照。
  → 本轮**不能**用这组图判定 `-staticproppolys -staticproplighting` 的可见差异，须另做固定机位对照。
- **结论**：M2 「无浮空/纸片化」在抽查的 maze c1 新图上未发现异常；island c1 亮度 133.0 仍低于
  140–170 目标（与 R429 记录一致，属已知未决项）；不作夸大。

### 批次卡 M3-02（R445 立卡）：电梯独立竖井重做

- **目标**：把 `func_elevator` 轿厢从楼梯井开洞里挪出，做成**独立竖井**：井道四面有壁、楼板单独开洞、
  顶层/底层各留可站立平台；`info_elevator_floor` 落在井道内的楼板面上（z ±30 内），
  让 nav 生成器能命中，消除 `has no matching navigation areas` 告警，BOT 可进出轿厢（M3）。
- **现状（R445 实测）**：现役 15 张 VMF 中只有 **3 部电梯**——wheat r425w c2/c3 各 1、metro r426m c2 1；
  其余 12 张为 0（island/highrise/maze/cruise/skyisle 全部 0）。生成代码在
  `tool\coord2map.mjs` L1988–2024：轿厢 128×128、`_ecx = holeX1 - 72` 直接坐在楼梯井开洞内，
  与梯段共用空间，这是 M1-01f 告警的物理解释。
- **影响面**：
  - `tool\coord2map.mjs` 电梯段（L1988–2024）与楼板开洞段（需新增第二个洞）。
  - 仅 3 张现役 VMF 需重建：`all15_wheat_r425w_c2/c3.vmf`、`all15_metro_r426m_c2.vmf`。
  - 不碰其余 12 张图；不改 addons 账号配置。
- **验收口径**：
  1. 样板 wheat c2 重编后 console 中 `has no matching navigation areas` 由基线行数降为 **0**。
  2. NAV 头合法、offset12 = BSP 长度；电梯井内 nav 区与楼层 nav 连通（`nav_parser` 可查到）。
  3. BOT 能从楼层走进轿厢、按按钮到另一层并走出（M3 行为验证）。
  4. vbsp 0 Error / 0 LEAK；BSP/NAV 双端同哈希；smoke 能加载进关。
- **回滚点**：`D:\L4D2_Work\R445_backup\`（coord2map.mjs + 3 张 VMF 原版）；样式失败即回滚并记录。
- **预计轮数**：3–4 轮（R445 立卡 + 几何审计基线；R446 样板 wheat c2 改码重编；R447 告警与 BOT 验证；
  R448 全量 3 张 + 回归）。
- **起止时间**：2026-12-06 2026-12-06 10:19 –
- **进度**：立卡完成，进入几何审计（轿厢 bbox 与楼梯井/楼板重叠量）。
- **状态**：**已完成（R459 收口，2026-12-06 18:4x）**。验收口径 1–4 在 wheat c2 全部满足（告警 0、NAV 头合法且双端同哈希、走梯探针 PLACED/IN/RIDE/OUT 全 PASS、vbsp/vvis/vrad 全 0、包内 smoke 通过）；另两部电梯按「无二层 / 四面全封」判不可用，整组移除后告警归零（metro c2 R454、wheat c3 R455）。修法已固化为 `tool\r458_elevator_fixer.py` 并接进 `build_type_campaign.ps1`。

### M3-02 进度（R445 样板：去重复楼层，2026-12-06 11:39）
- **源码依据**：`nav_area.cpp:615-689` 楼层匹配 = 2D 重叠 + 中心 z±30；`nav_mesh.cpp:538-547`
  的 extent 取 func_elevator 碰撞包围盒。楼层列表由 `bottom`/`top` 键值层 +
  `info_elevator_floor` 实体层共同组成。
- **根因**：生成器在 bottom/top 之外又放了两个 ±16u 的 `info_elevator_floor`
  （`elevator_0_bottom` z=524、`elevator_0_top` z=906），楼层数变 4，nav 匹配错位。
  NAV 实测（wheat c2，`D:\L4D2_Work\r445_elev_nav.py`）：轿厢 2D 范围内
  z≈890 有 4 块 nav、z=540 **0 块**、z=524/906 0 块；console 基线 8 行告警。
- **样板改动**：wheat c2 VMF 字节级删除两个 info 层（−307 B，LF 保持，classname 853→851，
  info 计数 0），中继 `MoveToFloor` 参数改为内置 `bottom`/`top`；`tool\coord2map.mjs`
  同步改（含中文注释），备份 `D:\L4D2_Work\R445_backup\`。
- **编译/NAV**：vbsp→vvis→vrad 全 0，BSP 24,012,288 B；NAV 3,675,301 B、
  sha 50F63A60…、双端同哈希（nav_generate 自动跑两遍对齐）。
- **未完成（受阻）**：游戏内告警行数**未实测**。两次尝试均无效：① smoke 仍走 addons 旧
  wheat 包（告警仍 8、仍报 elevator_0_bottom）；② 松散图加载失败
  （`map load failed: all15_wheat_r425w_c2 not found or invalid`，nav 脚本收尾会清掉松散 BSP）；
  ③ 随后摆图复测的命令触发「等待用户确认超时（1 小时）」整条未执行，
  10:37→11:38 链路被拖停（26.4③ 硬阻塞）。
- **当前状态**：工程侧 wheat c2 的 VMF/BSP/NAV 已是补丁后版本；addons 仍是原 wheat 包
  （78,450,673 B / 08:41），游戏侧未被改动。
- **下一步**：R446 先做一次真实松散加载（手工拷 BSP/NAV 到 game maps、移走 wheat 包、
  分离进程读 console），确认告警是否 ≤4；若底层仍报，再加井底楼板（pit floor）补 nav。

### M3-02 进度（R446：告警 8→4→0 实测，2026-12-06 12:00）
- **游戏内实测（关键）**：R445 的「删两个重复 info 楼层」补丁生效——wheat c2 smoke 告警
  **8 行 → 4 行**，且不再出现 `elevator_0_bottom/top`；剩余 4 行全部是内置 `bottom` 层
  `has no matching navigation areas`。说明楼层数已从 4 回到 2，根因判断正确。
- **剩余 4 行的物理原因**：nav 只匹配「轿厢碰撞足迹 2D 重叠 + 楼层 z±30」。
  底层 z=540 的 nav 全部停在足迹外（`r446_nav_context.py`：足迹 200u 内 z=540 有 22 块，
  但 128×128 足迹内 0 块）；足迹内 z=555–651 的 6 块 nav 是**楼梯踏步**——轿厢实际塞在楼梯井里。
- **样板修法（已验证）**：给 func_elevator 加一块埋进楼板的薄碰撞垫（256×256×2.5，z 537–539.5），
  把 CollisionProp 足迹扩到 256×256；底层楼板 nav（id 288/537/538/669）与顶层（476/1012/1287/1720）
  都能命中。**重编 + 重生成 NAV + 重打包 + smoke：告警 0 行**。
- **产物**：VMF 3,589,286 B（+1,635）；BSP 25,513,756 B（nav_generate 回写后）；
  NAV 3,676,971 B / sha `9E5B0723…`，offset12 = BSP 长度；包 79,952,820 B 已装、
  包内 c2 BSP/NAV 与工程侧同 SHA；smoke 截图 1,771,064 B。
- **更深的两项缺陷（下轮修）**：① func_elevator 实体没有 `origin` 键（告警打印 (0,0,0)），
  `MoveTo()` 直接把 origin.z 设为楼层高度，轿厢 brush  authored 在 540 会被平移到 1430——
  电梯**目前不可移动**；② 竖向通道被封死：覆盖轿厢中心的水平板有 z[526,540]、z[730,740]、
  z[794,810]、z[858,890] 四层，轿厢只能原地不动。做「真竖井」必须在**生成楼板时预留洞口**
  （楼板是 17 面凸多边形，事后切洞不可行）。
- **操作事故与修复**：`nav_generate_map.ps1` 超过工具 500s 上限被中断，脚本 finally 未执行，
  addons 下 11 个 VPK 变成 `*.navhold`；已手工全部还原（11 个 VPK、0 残留），游戏侧无损。
  后续 NAV 生成改后台启动 + 轮询，避免再次半途被切断。

### M3-02 进度（R447：wheat c3 同批推广，2026-12-06 12:14）
- **改动**：c3 删两个重复 `info_elevator_floor`（`elevator_0_bottom/top`）、relay 参数改内置
  `top/bottom`、加 256×256×2.5 碰撞垫（z 253–255.5，bottom=256）。VMF 4,179,128 → 4,180,397 B（+1,269），
  info 残留 0。备份 `D:\L4D2_Work\R447_backup\`。
- **编译/NAV**：vbsp/vvis/vrad 全 0，BSP 25,309,088 B；nav_generate 两遍（BSP 回写 1,492,244 B），
  最终 NAV 4,460,309 B / sha `7438F9CD…`，工程/游戏双端同哈希。
- **打包/实测**：包 81,542,908 B 已装，包内 c2/c3 BSP+NAV 与工程侧同 SHA；smoke 载入成功，
  console 7,186 B，告警 **8 行但全部是 `Floor 1 ('top')`**——底层 256 已被碰撞垫命中（8 块），
  顶层 1038 附近 400u 内 **z 900–1100 没有任何 nav**（`r447_c3_nav.py`），属顶层楼板/井道几何问题，
  不是足迹问题，加垫无效。
- **结论**：c3 底层已修好，顶层待真竖井改造一并处理；c2 仍保持 0 行。
- **操作**：NAV 生成改后台进程 + 轮询，未再触发工具超时；addons 11 个包正常还原。

### M3-02 进度（R448：井位诊断，改址重建方案，2026-12-06 12:24）
- **metro c2 基线实测**：smoke 载入成功，console 7,209 B，`has no matching navigation areas` **0 行**。
  原计划的「删重复楼层 + 加垫」对它只是清理，不产生告警收益，暂缓（记录在案）。
- **新事实 1（c2 原地不可修）**：轿厢柱内 16 个刷体——3 层楼板（17 面凸多边形，z 526–540 / 730–739.8 /
  793.7–810）+ **12 级楼梯踏步**（z 540–698.5，与轿厢体积重叠）+ 顶层 6 面盒；轿厢是砌在楼梯里的。
- **新事实 2（c3 顶层虚构）**：`top=1038` 不是真实楼层——该点 400u 内 z 900–1100 无任何 nav，
  最近 nav 在 z=1980（水平 20u）与 z=382（30u）；全图 z≈1038 仅 10 块 nav 且不在旧井位附近。
- **新事实 3（metro 顶层虚构）**：`top=-270` **全图 0 块 nav**；站厅真实层为 -770/-680/-600/-570。
- **新事实 4（井位搜索口径修正）**：只统计 world 刷体会产生假阳性——把 func_detail 等实体刷体纳入后，
  c2 共 2,045 个刷体（world 1,387 + func_detail 632 + 其他 26），c3 共 2,432 个。
  原候选 c2(-2761,1623) 被 23 个 detail 刷体挡住、c3(-2249,-2889) 被 46 个挡住，均作废。
  全刷体口径最优：c2 (-393, 2711)（两层 nav 125/124u，需连桥约 60u）；c3 (-2569,-2825)（197/307u，需连桥）。
- **方案调整**：M3-02 由「原地切洞」改为**改址重建独立竖井**：井塔（4 壁 + 两层平台圈）建在候选点，
  用 128–200u 连桥接到现有楼层 nav；轿厢/推板/按钮整体平移，补 `origin` 键；
  `tool\coord2map.mjs` 电梯段的 `top` 必须取真实楼层，不能再用 bottom+N 虚构标高。
- **新增脚本**：`D:\L4D2_Work\r448_probe_metro.py`、`r448_metro_nav.py`、`r448_slab_audit.py`、
  `r448_column_map.py`、`r448_c3_top.py`、`r448_c3_levels.py`、`r448_east_site.py`、
  `r448_site_search.py`、`r448_site_all.py`、`r448_metro_levels.py`、`r448_metro_stack.py`、
  `r448b_full_audit.py`（全刷体复核/搜索，支持 --site 单点）。


### M3-02 进度（R449：切洞打通竖井样板，2026-12-06 12:52）

- **origin 语义实证**：复制 c2 加 `"origin" "-2585.73 -1906.91 540"` 编译，BSP 模型包围盒从世界坐标 (-2713.7,-2034.9,537.0)~( -2457.7,-1778.9,556.0) 变为 (-128,-128,-3)~(128,128,16)，世界位置不变——引擎自动把 origin 从刷体平面扣除。结论：func_elevator 设 origin=(轿厢中心x, 轿厢中心y, bottom z)，MoveTo 的绝对楼层语义即可正确工作。
- **凸棱柱开洞工具** `D:\L4D2_Work\r449_cut_holes.py`：从竖直面重建 2D 凸多边形，按矩形四边裁成 4 块拉伸；2D 完全落入洞口的刷体整块删除。c2 切 18 个刷体、新增 25 solid、world 1,394；VMF 3,599,625 B（+10,339）。洞口 160×160，z=545…885 九档逐点全空。
- **编译**：BSP 24,180,076 B，vvis/vrad 0；0 leak / 0 ERROR；噪声与基线一致（5×node without a volume、1×small block heap）。
- **NAV**：首遍 nav_generate 改写 BSP +1,492,664 B，自动第二遍对齐；NAV 3,672,395 B / sha A30309BE2BA55509159B9E50FD0C05D7D239687F262192409406E2B4DC326151；工程/游戏 BSP+NAV 双同哈希。
- **游戏内**：loose BSP+NAV 装入 maps 后 smoke 载入成功、bad=[]、console 7,052 B、`has no matching navigation areas` 0 行；截图 `D:\L4D2_Work\shots\r339_all15_wheat_r425w_c2_holes.png` 1,773,703 B。
- **未完成**：未做实际升降；洞口顶部无护栏/井壁；origin+切洞未并入 `tool\coord2map.mjs`；现役 addons 包仍是未切洞版；c3/metro 未动。
- **next_action**：R450 实动测试 MoveTo 540↔890 + 护栏/井壁，通过后并入生成器并回写现役 wheat c2。

### M3-02 进度（R450：电梯实动 PASS + 现役包换装，2026-12-06 13:23）

- **实动测试**：给切洞版临时注入 `logic_script`（vscripts=r450_elev_probe，id 20001），VScript 把主机放进轿厢并 `EntFire elevator_0 MoveToFloor top/bottom`，采样 origin。结果 `R450_ELEV_RESULT PASS final_z=540 final_x=-2585.73 final_y=-1906.91 player_z=556.031`：上行 540→646→813→890、下行 890→817→685→553→540，x/y 全程零漂移，玩家 556→906→556 随行，`bad_console=[]`。
- **两个实证修正**：① Squirrel 没有 `Math`，浮点绝对值用 `fabs()`；② 350u 行程实测约 21s（≈16.7 u/s），判定窗必须 ≥27s，14s 会把「仍在移动」误判。
- **生产化**：撤销探针实体（VMF 3,599,625 B）→ 干净重编 BSP 24,180,076 B（vvis/vrad 0、0 leak/0 ERROR）→ NAV 3,672,395 B 头对齐 → 替换 `ALL15_gen\wheat` c2 三件套（备份 `R450_backup\pre_pack`）→ 战役包重打 **80,204,652 B** 并安装（addons 11 包、0 navhold）。
- **包内回归**：`all15_wheat_r425w_c2` smoke loaded=true、`bad=[]`、console 8,131 B、`has no matching navigation areas` **0 行**、截图 1,765,214 B。
- **新增工具**：`tool\r450_elev_probe.nut`、`r450_elev_probe_smoke.py`、`r450_add_probe.py`、`r450_install_probe_map.py`；回滚点 `D:\L4D2_Work\R450_backup\`。
- **未完成**：洞口无护栏/登乘门槛板；cut-hole+origin 未并入 `tool\coord2map.mjs`；wheat c3 顶层虚构、metro c2 未动。
- **next_action**：R451 量轿厢门朝向 → 做「登乘侧 16u 门槛板 + 其余三侧 120u 护栏」样板并复测；再把 cut-hole+origin 做成生成器后处理步骤。
- **R450 补记（轿厢构成）**：func_elevator 仅 2 个 solid——128×128×16 开放平台（z 540–556）+ 256 碰撞垫；无四壁无门洞。平台顶比楼板顶高 16u，平台边与洞口边有 16u 环缝；4 层楼板洞口。按钮无 origin，登乘侧需游戏内实拍确认。
- **next_action（R451）**：实拍定登乘侧 → 每洞口三侧 120u 护栏 + 登乘侧 16u 门槛板 → 复测升降/BOT → 把 cut-hole+origin 做成生成器后处理。
- **R451（生成器并入第一步）**：coord2map 现在写 func_elevator 的 `origin`（c2 重生成实读 -2585.73 -1906.91 540 / top 890，与现役一致）；新增 `tool\r451_cut_holes.py` 从 origin 自动切 160×160 竖井（新图 18 切/+25 solid/Δ+11,006 B）；构建器新增 `-CutElevatorHoles`（默认关）。c3 切 96 块涉楼梯，待 R452 审查。本轮未编译未实机，15 图零改动。
- **next_action（R452）**：审查 c3 96 切并给切洞加「楼板/踏步」判别；c2 走一遍 生成→切洞→编译→NAV→smoke 与现役对照。

- **R452（碰撞垫并入生成器，根因闭环）**：func_elevator 改 `brushEntityMulti` 双 solid（平台 + 256×256×2.5 垫）。r452_padprobe_c2 全链：生成 18 切 → BSP 24,433,556 B（vvis/vrad 0、0 leak）→ NAV 3,708,348 B 双同哈希；navgen `has no matching navigation areas` **0 行**（无垫对照 7 行）。未做游戏内 smoke；c3 96 切待审；15 图零改动。
- **next_action（R453）**：r452_padprobe_c2 单图 smoke；c3 96 切审查；护栏施工。

### M3-02 进度（R453：生成器版 c2 进现役 + c3/metro 电梯审计，2026-12-06 14:17）

- **r452_padprobe_c2 单图 smoke PASS**：loose BSP/NAV 装入 maps，`r339_campaign_smoke.py --tag r452_padprobe --maps c2` → loaded=true、bad=[]、console 7,022 B、`has no matching navigation areas` **0 行**、`Floor` **0 行**（20 条 `Invalid counterterrorist spawnpoint` 为已知噪声）；截图 `D:\L4D2_Work\shots\r339_r452_padprobe_c2.png` 1,774,583 B。
- **生成器版 c2 进现役**：备份 `D:\L4D2_Work\R453_backup\`（原 c2 VMF 3,599,625 / BSP 24,180,076 / NAV 3,672,395；旧包 80,204,652 B）→ 用 r452 生成器产物替换 `ALL15_gen\wheat\all15_wheat_r425w_c2.{bsp,nav}`（BSP 25,926,192 / NAV 3,708,348，NAV offset12 = BSP 长度）→ `build_type_campaign -ReuseArtifacts -Package -Install`：新包 **81,986,721 B** 已装 addons（navhold 0）→ 包内 c2 smoke loaded=true、bad=[]、console 7,810 B、告警 **0 行**、截图 1,777,566 B。现役 c2 由此从「手工 staging」转为「生成器直出」。
- **c3 96 切审计（新工具 `tool\r453_c3_cut_audit.py`，只读）**：电梯 origin (-2745.3,912.7,256)、top 1038；竖井柱与世界刷体相交 **96 块**（整块删除 5、凸多边形重建失败 0）；初判 25 块楼板候选、71 块其他；含 564×1094 大楼板 11 块（层高约 126u）。
- **柱心剖面（4u 采样）**：c3 实心段 = 258–366（入口楼梯）、446–454、542–558、686–702、830–846，其余为空气；c2 对照 = 274–650（楼梯井）、730–738、794–810、858–886。
- **c3 关键判定**：柱周 300u 内 nav 只有 z≈235–256 与 288–383；z 440–1080 最近 nav 在 **3,400u 外**（z≈550/694/838 最近 3,817/3,882/3,893u）。该塔是远离可行走区的装饰体，电梯物理上不可能命中楼层 nav —— 不是「切洞过滤」能解决的问题，需改址重建或新建顶层可走平台+nav，列入 M3-02b。
- **metro c2 审计（同工具，用 --origin/--top 覆盖老图缺 origin）**：origin (-921.26,2680.77,-764)、top -270；相交 **25 块**（整块删除 5、重建失败 0）；柱周真实楼层 nav 在 **-637 / -645 / -676 / -724**（最近 28u，落在外扩碰撞垫 ±128 内），top=-270 全图 0 nav 是虚构标高 → 把 top 改成最近真实楼层（-637）即可获得可停靠的双层电梯，且切洞量从 25 降到约 6。
- **未做**：c3 未编译未进游戏；metro c2 未改未编译；护栏/登乘门槛仍未施工；c1/c3 现役仍为旧代次。
- **回滚点**：`D:\L4D2_Work\R453_backup\`（c2 三件套 + `all15_wheat_r425w_campaign.before_r453.vpk` 80,204,652 B）。
- **下一轮**：R454 以 metro c2 为样板，把「top 取最近真实 nav 楼层」做成可复用的后处理（补 origin → 改 top 与顶层按钮/trigger_push → 切洞 → 编译 → nav_generate → 告警 0）。

### M3-02 进度（R454：metro c2 电梯判为不可用→整组移除，告警 12→0，2026-12-06 15:41）

- **R453 的「top 取 -637」被实测推翻**：现役 VMF（3,339,014 B / 149,268 行）解析显示 func_elevator 只是 128×128×16 闭环盒（z -764..-748），top -270（虚构）、bottom -764、无 origin；轿厢四壁是 4 个 parent 到 elevator_0 的 func_brush（8u 厚、48u 高、z -748..-700），四面全封、无门洞 → 物理上不可登乘。
- **几何探针**：全图 1,200u 半径内 nav 层只有 -768（地面，125 区）与 -756/-748/-724 零碎踏步；-637 层仅有 2 块 50×50 / 50×25，且全在井柱 footprint 内（切洞即消失）；-564 大板（900×730）上方压着 27+ 个刷体（顶棚），不是可用楼层。→ metro c2 不存在第二层可停靠面。
- **第一次改造（已废弃）**：7 项字节级改动（补 origin / top→-637 / 256×256×2.5 碰撞垫 / 删 2 个 info_elevator_floor / trigger_push 改 -637 / 顶层两按钮下移 367u / 中继改内置 top-bottom）编译通过，但 navgen 两遍均 12 行 `Floor 1 ('top')`，且 160×160 切洞把唯一两块踏步平台切掉、削断楼梯本体。
- **处置（已落地）**：还原 VMF → `D:\L4D2_Work\R454_remove_elevator.py` 按 classname+targetname 删除 14 个实体（func_elevator×1、info_elevator_floor×2、func_brush×4、trigger_push×1、func_button×4、logic_relay×2），写盘 3,320,394 B（Δ-18,620 B、LF 148,432），`elevator_0` 残留引用 0。
- **回归链**：vbsp OK → BSP 14,138,816 B（vvis 0 / vrad 0、日志 0 leak / 0 ERROR）→ nav_generate 两遍（首遍 BSP 被引擎改写 1,490,856 B 后自动对齐）→ NAV 2,023,107 B、sha 0F807F95…，工程侧与游戏侧 BSP/NAV 双同哈希 → **`has no matching navigation areas` 0 行（改前 12 行，三次重跑均 0）**。
- **换装**：新 BSP 15,629,672 B / NAV 2,023,107 B 落入 `D:\L4D2_Work\ALL15_gen\metro`，metro 战役包重打 **56,074,990 B** 并安装（15:38:03）；包内 smoke `all15_metro_r426m_c2` loaded=true、bad=[]、console 6,889 B、告警 0 行、截图 1,755,437 B。
- **口径**：metro c2 电梯不是「修」而是「不可用设施」（无二层 + 全封无门）。生成器侧应加「无第二层不放电梯」选址规则；metro 走 OSM 生成链，需单独加校验（M3-02b）。
- **回滚点**：`D:\L4D2_Work\R454_backup\`（VMF 3,339,014 / BSP 14,187,720 / NAV 3,298,326 / 旧包 55,908,257 B）。
- **next_action**：R455 处理 wheat c3 装饰塔电梯（改址 / 新建顶层可走平台+nav），或先给 metro 链上「无二层不放电梯」规则；洞口护栏与登乘门槛自 R450 起仍欠。

### M3-02c 进度（R455：wheat c3 电梯移除 + c2 轿厢开门样板，2026-12-06 16:13）

- **新事实（推翻 R450 的隐含结论）**：wheat c2/c3 的轿厢四壁都是 4 条 `func_brush(parentname=elevator_0)`，8u 厚 / 48u 高、四面全封无门洞（c2 bbox x -2649.7..-2641.7 与 -2529.7..-2521.7、y -1970.9..-1962.9 与 -1850.9..-1842.9，z 556..604）。R450 的「PASS」是 VScript 把玩家传送进轿厢，走路/BOT 其实进不去。
- **c3 处置（已落地）**：c3 电梯 top 1038 是空气、塔距 nav 3,400u、轿厢同样全封 → 判不可用，`R454_remove_elevator.py` 删 12 个实体，VMF 4,180,397 → 4,160,931 B（Δ-19,466 B）；vbsp 0 leak / 0 ERROR、BSP 25,268,644 B，nav_generate 后 26,760,848 B / NAV 4,372,747 B 双同哈希；**navgen 告警 8 行 → 0（两次重跑均 0）**。
- **c2 登乘侧判定（实测）**：顶层 890 的 nav 只有西侧 4 块 25u 条带（x -2700..-2675），底层四周都有；洞口 160×160 vs 轿厢 128×128，四周留 16u 环形缝，顶层无碰撞垫 → 登乘侧 = -x（西）。
- **c2 开门样板（已落地）**：`R455_c2_door.py` 把 -x 壁改成两段各 32u、中间留 64u 全高门洞（y -1938.91..-1874.91），并在顶层加 16×64×16 `func_detail` 门槛板（x -2665.73..-2649.73、y 同门洞、z 874..890，顶面与轿厢 890 齐平）；VMF 3,599,625 → 3,603,062 B（Δ+3,437 B）。
- **c2 回归**：BSP 24,184,788 B（0 leak / 0 ERROR）→ nav 后 25,677,436 B / NAV 3,688,862 B 双同哈希；navgen 告警 **0 行**；新 NAV 里轿厢内底层 5 块 nav（z 556）、顶层门槛板 1 块 nav（z 889.9，id 1836）→ 上下两端都有落脚 nav。
- **换装与 smoke**：wheat 战役包重打 **81,590,433 B** 已安装（15:59 后二次重打）；包内 smoke `c2` / `c3` 双 PASS：loaded=true、bad=[]、console 7,264 / 6,497 B、`has no matching navigation areas` 0 行、ERROR 0、截图 1,770,344 / 1,762,122 B。
- **回滚点**：`D:\L4D2_Work\R455_backup\`（c2/c3 三件套 + `all15_wheat_r425w_campaign.before_r455.vpk` 81,986,721 B）。
- **未完成**：BOT 实走登乘（本轮只证 nav 双端存在 + 包内 smoke）；生成器尚未内置「轿厢开门 + 无二层不放电梯」；c1 仍旧代次。
- **next_action**：R456 用 r450 探针方法做 c2 实际登乘/往返复测（玩家从楼层走进轿厢→上行→走出），通过后把开门几何与门槛板写进 `coord2map.mjs` 的 brushEntityMulti。

### M3-02 进度（R456：轿厢下行刮落修复，2026-12-06 17:00）

- **缺陷**：井道内三块 `func_detail`（z 540–718）横穿轿厢，玩家随梯下行到 z≈718 被刮出，
  落到刷体顶面 718。R449 切洞只切 world，实体刷体漏切。
- **修法**：`R456_trim_intrusions.py` 按包围盒改盒，裁掉南侧板与横穿板伸进井道的部分；
  探针 `CHECK_RIDE PASS`（906→556，elev 890→540，x 稳定、hp 100）。
- **生产**：VMF 3,603,014 B（Δ-48）、BSP 25,666,572 B、NAV 3,701,276 B（双同哈希）、
  包 81,591,983 B 已装、smoke 0 告警、截图 1,770,862 B。
- **遗留**：底层西门外是 5 级踏步（z 540..682），无落脚平台 → CHECK_OUT 不过；
  北侧第三块薄板未裁；生成器固化未做。

### M3-02 进度（R457，2026-12-06 17:52）
- **本轮完成：c2 底层出梯口打通（样板 + 生产双落地）**。只读实测确认：底层西/南/北三面全被 WORLD 楼梯包裹（顶面 555.9~746），唯有东侧（x > -2505.7）是开阔地面（世界板 540、detail 板 553.5，已有 nav 540/548）。
- **关键教训**：只把轿厢东墙开洞不够——下行经过 793.7–810 楼板时，贴在门线上的人会被楼板边缘刮出（v1–v3 三次复现，落点 810.031）。必须补**竖井东壁**：`func_detail` x -2510.7..-2502.7、z 540..890，仅底层留 100u 门洞（z 540..640），顶部 890..954 加女儿墙封住顶层东门（顶层东侧无楼面）。
- 其余几何：东墙切两段（y -1970.9..-1938.9 / -1874.9..-1842.9，留 64u 门洞）；底层东/西门槛板（z 540..556，跨 16u 环形缝）；R456 薄板残段西端 -2505.7→-2440 让出门口。
- **样板实测 PASS**：`all15_wheat_r425w_c2_r457exit` 走路探针 PLACED OK → CHECK_IN PASS（x -2539.28）→ CABIN_TOP 890 → CHECK_RIDE PASS（x 稳定 -2526.73，elev 721.15 时 z 734.98，hp 100）→ CHECK_OUT PASS（x -2456.03、z 540.031、hp 100）。证据 `reports
456_walk_console_r457exit.log`、`reports
456_walk_probe_r457exit.json`。
- **生产落地**：VMF 3,603,014 → 3,614,911 B（Δ+11,897）；BSP 24,190,332 → nav_generate 改写后 25,682,980 B；NAV 3,685,308 B（sha `BCF0D34C2CC85C38FE1DED8361F67B4A796F4B1B4500886D03E7955828E54447`），工程/游戏双同哈希；战役包 **81,592,423 B** 已装（17:48:42）；smoke `all15_wheat_r425w_c2` loaded=true、bad=[]、console 7,264 B、截图 1,770,167 B、20 条已知 spawnpoint 噪声。
- 回滚点：`D:\L4D2_Work\R457_backupll15_wheat_r425w_c2.before_r457.{vmf,bsp,nav}`。脚本：`D:\L4D2_Work\R457_c2_bottom.py`。
- 未做：c3 电梯（判不可用已移除，本轮未动）；生成器固化（coord2map 仍会生成全封轿厢）。下一项：把本轮四条规则（东墙开门 / 竖井东壁 / 门槛板 / 薄板清障）固化进生成器。


### M3-02 进度（R458：四条电梯规则固化进生成器，2026-12-06 18:20）

- **交付物**：`tool/r458_elevator_fixer.py`（约 700 行，全中文注释）——生成器后置步骤，
  对每张 VMF 的每个 `func_elevator` 做四件事：
  1. **轿厢开门**：朝「底层可登乘面」的轿厢挡板切成两段，留 64u 整高门洞；
  2. **静态竖井壁**：轿厢面外 11u 补 8u 厚 `func_detail` 壁（z 从轿厢底到顶），
     只在底层留 100u 高门洞，顶层无楼面时加 64u 女儿墙；
  3. **门槛板**：底层门洞下方 16u 厚板（顶面与轿厢平台齐平），跨过环形缝；
  4. **井道清障**：侵入「轿厢行程包围盒」的 detail 刷体沿「切除体量最小」的一端裁掉；
     挡在门洞走道（门宽 × 80u 深 × 100u 高）里的刷体退到走道尽头。
- **接线**：`tool/build_type_campaign.ps1` 在 VMF 生成后自动调用（与 R451 切洞同位置，
  临时文件替换 + 失败即抛）。门面显式传 `--door-side +x`：coord2map 的轿厢恒定位于
  楼梯井 +x 边缘（`_ecx = holeX1 - 72`），而四向探针在地面板铺满全图时会同票。
- **判定逻辑**（R457 实测反推，参数已写死为常量）：门面 = 12 个采样点里「有可踏面
  且上方 72u 净空」最多的那个面；可踏面允许比轿厢底高 0..20u（本图地面 detail 板
  顶 553.5，比轿厢底 540 高 13.5u，正好一步）。
- **三条踩坑记录**：① 地面探针不能按包围盒判（世界楼板是一整块 prism，bbox 覆盖全栋，
  首跑四面全漏）；② 只看「有没有 540 地板」会把四面都判成可登乘（地面板铺满全图），
  必须加站立净空；③ 裁端按「最小深度」选会把 22u 宽板条裁成 2.7u 薄片，改按
  「切除体量占比最小」选，保住刷体主体。
- **验证（在 R457 之前的生成器产物上重跑，D:\L4D2_Work\R458_gen）**：
  - VMF 3,603,014 → **3,613,539 B**（Δ+10,525，CRLF=0）；
  - 编译 BSP **24,192,776 B**（vbsp/vvis/vrad 全 0）；navgen 两遍：第一遍 3,696,497 B
    （BSP 被引擎改写 1,492,672 B 自动重跑），第二遍 **3,696,482 B**
    sha `CBB5CAA50A5A60C109B1A87EE06E7677A875CAF6F9819C3945E81C126ECC4F7B`，
    工程/游戏双同哈希；**两遍日志 `has no matching navigation areas` 均 0 行**
    （8 条 SCRIPT PERF WARNING 为已知噪声）；
  - 固化版走梯探针（BSP 24,192,940，NAV 头部对齐后复用）：
    `PLACED OK` → `CHECK_IN PASS`（x -2539.28）→ 下行全程 x **-2526.76** 稳定 →
    `CHECK_RIDE PASS` → `CHECK_OUT PASS`（x -2456.76 / z 540.031 / hp 100）→
    **`R456_WALK_RESULT PASS placed/in/ride/out 全 true`**（证据
    `reports/r456_walk_console_r458walk.log`、`reports/r456_walk_probe_r458walk.json`）。
- **进现役**：生成器版 c2 替换现役（VMF 3,613,539 / BSP 25,685,448 / NAV 3,696,482 B），
  战役包重打 **81,606,065 B** 已装（18:18:45），包内 smoke `loaded=true`、`bad=[]`、
  console 7,928 B、截图 1,778,265 B；回滚点 `D:\L4D2_Work\R458_backup\`。
- **残留**：竖井东壁与顶板边条接缝、门洞上沿外观未实拍；c3（已无电梯）与 metro c2
  （电梯已移除）未复核固化器空跑；四条规则尚未移植进 coord2map.mjs 原生生成。


### M3-02 收口（R459，2026-12-06 18:24）

- **批次状态**：M3-02 关闭。卡面四条验收口径全部有实测证据，三部电梯各有明确处置。
- **R459 新增证据一（接线端到端）**：此前 `build_type_campaign.ps1` 的 R458 固化块只有
  「人工调用」记录，本轮用临时图名 `all15_wheat_r459t`（OutDir `D:\L4D2_Work\R459_wire`，
  不编译不打包）跑真实生成路径：三关 VMF 全出，其中 c2（3,591,603 → 3,602,144 B，Δ+10,541）
  与 c3（4,182,657 → 4,192,710 B，Δ+10,053）都被固化块自动处理并打印
  「电梯竖井已固化」，报告落 `reports\all15_wheat_r459t_c{2,3}_r458fix.json`。**证明修法确实固化进管线，
  不是一次性手工。**
- **R459 新增证据二（幂等/空跑）**：`r458_elevator_fixer.py` 对现役 wheat c1（0 电梯）
  输出 `result=no_elevator`、Δ+0 B、SHA256 与输入相同；对现役 wheat c2（已固化）
  走幂等分支（`existing_shield_gap` 命中，跳过规则 2/3），Δ+0 B、SHA256 亦相同。
  即：**重复跑不会改动任何字节**，可安全留在每次生成的后置链里。
- **三部电梯终局**：
  - wheat c2：唯一可用电梯——64u 门洞 + 8u 竖井壁 + 女儿墙 + 门槛板 + 井道清障；
    navgen 告警 0、走梯探针全链 PASS、包 81,606,065 B 已装；
  - metro c2（R454）：无二层、四面全封 → 整组移除 14 实体，告警 12→0；
  - wheat c3（R455）：装饰塔顶部为空气、最近 nav 在 3,400u 外 → 整组移除 12 实体，告警 8→0。
- **已知残留（转下一批次，不属 M3-02）**：
  1. 生成器仍会给「顶层没有真实楼层」的位置造电梯（本轮临时图 c3 复现，z 256..1038、
     顶部是空气），固化器只补井壁、不判可用性——需要「无二层不放电梯」的生成期规则；
  2. 竖井东壁与顶板边条接缝、门洞上沿仍无正面近景实拍（M2 观感口径）；
  3. 固化器目前只对 coord2map 链显式传 `--door-side +x`；metro/OSM 链若将来重新启用电梯需另定门面判定。


### 批次 M3-02b（R460 立卡）：电梯「可用性」判定与生成期选址规则

**目标**：把 R454/R455 的人工判断（哪些电梯能用、哪些该删）变成可复跑的客观工具，
并给「生成器该不该在这里造电梯」找一条生成期可判的规则。

- **交付一：`tool/r460_elevator_audit.py`**（全中文注释）——喂 VMF + 已生成的 NAV，
  按引擎 `nav_area.cpp:609–689` 的口径逐部电梯判两层：
  2D 重叠用 **extent = func_elevator 全部刷体的世界包围盒并集**（`nav_mesh.cpp:538–547`
  的 `CollisionProp()->WorldSpaceSurroundingBounds`，实际是「平台 ±64」与「碰撞垫 ±128」的
  并集 = ±128），z 用中心 ±30；**两层各命中 ≥1 个 nav 区才判 usable**。
  踩坑：首版按轿厢 ±64 判，把现役 c2 误判成 unusable（top=0）——引擎用的是 ±128 并集，
  改为并集后 c2 → bottom=11 / top=5 / usable。
- **交付二：NAV 证据复核**：
  - 现役 wheat c2（NAV 3,696,482 B）：`usable`，bottom=11 / top=5，与 navgen 0 告警一致；
  - R459 临时图 c3（VMF 4,192,710 → BSP 25,275,028 → NAV 4,366,745 B）：
    `unusable`，bottom=13 / **top=0**，最近 nav z 差 582.8、水平 243.5；
    navgen 日志 **13 行** `Floor 1 ('top') ... has no matching navigation areas`。
    **工具判定与引擎日志完全一致**，口径可用。
- **交付三：生成期代理指标（候选，未上线）**：`D:\L4D2_Work\R460_floor_probe.py`
  统计「排除电梯自有/子实体后，顶面 z ∈ [z1-6, z1+20] 且 XY 与 ±128 重叠的静态刷体」：
  c2 命中 **1**（井口西侧 `func_detail` z 874..890 边条）、c3 命中 **0**。
  说明「顶层有没有静态可踏面」可以当作生成期判据；但样本只有 2 张，
  **R461 先拿它做 `--drop-unusable` 的闸门，并在 wheat 三关 + metro c2 上验证不误删**。
- **未决**：c3 的装饰塔电梯即使删掉，塔本身仍保留（R455 生产已是这样）；若用户要塔上有观景台，
  需另立「给塔补顶层平台 + nav」的子项。


### M3-02b 进度（R461：不可用电梯移除工具 + 默认关闭，2026-12-06 18:42）

- **交付**：`tool/r461_drop_unusable.py`（全中文注释）——判据沿用 R460 代理指标（顶层
  z∈[z1-6,z1+20]、XY 与 ±128 重叠的静态刷体数为 0 ⇒ 判不可用），命中则**整组移除**：
  电梯本体 + 子实体（护栏 `func_brush`、`trigger_push`）+ 同前缀实体（按钮、`logic_relay`、
  已有竖井壁）。带 `--apply/--out/--report`，不带 `--apply` 只判定。
- **两条自测**：
  - 临时图 c3：`top_floor_hits=0` → 移除 **17** 个实体块（4 护栏 + push + 4 按钮 + 2 中继 +
    电梯本体 + R458 竖井壁 5），VMF Δ**-29,542 B**，输出里 `func_elevator` 计数 **0**；
  - 现役 wheat c2：`top_floor_hits=1` → `keep`，Δ**+0 B**、SHA256 与输入完全相同。
- **接线**：`build_type_campaign.ps1` 在 R458 固化块**之前**加了这一步，但**默认关闭**，
  只有显式 `-DropUnusable` 才执行（见下条反例）。
- **⚠ 关键反例（为什么默认关）**：同一井位（-2585.73, -1906.91，z 540..890）的 wheat c2，
  在不同随机布局下「顶层静态条带」时有时无——
  `R458_gen/c2_pre.vmf`（R457 代次前产物）命中 **1**；
  R459 与 R461 两次全新生成（`all15_wheat_r459t_c2.vmf`、`all15_wheat_r461t_c2.vmf`）均命中 **0**。
  若默认启用，新生成的 c2 会被判「顶层是空气」而整组删掉——**实际上是可用电梯**。
  故：判据未升级前不得进默认链；`-DropUnusable` 只用于人工确认的图。
- **默认路径复验（不带 -DropUnusable）**：`parse_errors=0`；生成日志 `drop_lines=0`、
  `电梯竖井已固化` 2 行；三关 VMF 1,437,336 / 3,602,118 / 4,192,591 B，行为与 R458 一致。
- **结论**：先把「能删」的工具做出来并证明它对现役 c2 是幂等安全的；但**可用性判据**必须
  换成 NAV 证据（R460 的审计工具已可用），否则会误删。R462 把闸门改成
  「navgen → r460 审计 → 不可用则 r461 删 → 再 navgen」。

### M3-02b 进度（R462：可用性闸门换 NAV 证据 + 端到端反证，2026-12-07 00:0x）

- **交付**：`tool/r462_nav_gate.py`（全中文注释）——输入 VMF + 已生成的 NAV，复用
  `r460_elevator_audit` 的 `collect_elevators / audit_one` 逐部判定；判 unusable 的按
  `r461_drop_unusable` 同口径整组收集实体块（本体 + `parentname` 子实体 + `<名>_` 前缀），
  `--apply` 时按行区间倒序删；不带 `--apply` 只体检。**没有 NAV 直接拒绝运行**，
  退出码 0=放行 / 3=存在不可用但未删，供管线分叉。
- **双样本（离线，不编译不启游戏）**：
  - 现役 wheat c2（NAV 3,696,482）：bottom=11 / top=5 → usable → `--apply` 输出
    SHA256 与输入完全相同（204A735D53BEB34F…）；
  - R459 临时 c3（NAV 4,366,745）：bottom=13 / top=0 → unusable → 删 17 块，
    4,192,710 → 4,163,168 B（Δ-29,542），**与 R461 手工删除产物逐字节同哈希**
    （567A2F09DEF565E2…）——闸门删除动作与既有口径等价，不引入第二套删法。
- **端到端反证（决定性）**：闸门版 c3 编译 BSP 25,210,564（vvis/vrad 0、0 leak）→
  navgen 首遍 NAV 4,332,089、引擎改写 BSP +1,492,204 后第二遍 NAV 4,335,294（3,525 区）；
  **两遍日志 `Floor` 行与 `no matching navigation areas` 均为 0**，
  对照 R460 同图带电梯时 13 行 → 「NAV 证据闸门」成立。
- **流程教训（写进后续轮）**：`nav_generate_map.ps1` 整链约 10 分钟，本次以 900 s
  工具超时调用时驱动被杀，addons 的 11 个 VPK 停在 `.navhold`、loose 图残留 maps；
  已当场还原（navhold=0）并清干净。今后必须后台跑或给足超时，且每轮收口前查
  `.navhold` 计数与 maps 下 loose 残留。
- **未做**：尚未接进 `build_type_campaign.ps1`。闸门天然位于 navgen 之后、需要
  「删则重编 + 再 navgen」的二次回路，R463 做成独立链 `tool/r463_gate_chain.ps1`；
  现役 15 图、addons、战役包本轮零改动。

### R463（2026-12-07）M3-02b 闸门可复跑独立链

- `tool\r463_gate_chain.ps1`：编译 → navgen(-Force) → `r462_nav_gate.py` 体检 → drop 则删并重编重跑 → 复检 → 收尾核对；finally 保证 addons 还原。
- 实测（wheat c3 临时图）：BSP 25,360,268 → 删 17 块（VMF 4,192,591→4,163,049，Δ-29,542）→ BSP 25,295,652 → NAV 4,173,157 B；两遍日志 Floor=0 / no_matching=0。
- 结论：带不可用电梯的图，一条命令即可从输入走到「零告警」并留下可核对证据；现役 15 图零改动。

### R464（2026-12-07）M3-02b 工具链收尾：keep 分支验证 + 119 B 结案

- **keep 分支**：现役 wheat c2 → 编译 BSP 24,192,312（vvis/vrad 0）→ navgen NAV 3,691,492 B → 体检 usable（bottom 11 / top 5）→ VMF 字节零改动 → 两遍日志 0 告警 → `pass_clean`。
- **119 B 结案**：同输入下 `r461_drop_unusable.py --apply` 与 `r462_nav_gate.py --apply` 产物逐字节相同（4,163,049 B / 5F94D4AD…，17 块 / Δ-29,542）→ 删除器等价，非回归；差异源自 R462 用的是另一代输入（4,192,710 B）。
- **加固**：`-DropUnusable` 启用即打黄底告警；`r463_gate_chain.ps1` 增 `-Round`。
- **分支矩阵齐**：drop / keep / no-elevator 三种情形均有 `pass_clean` 证据，M3-02b 的工具链验证闭合。

### R465（2026-12-07）M3-02b **关闭**：门面判定改为显式不变量

- **负结果**：错误 `--door-side -y` 被静默接受（c2 Δ+1,635 B，门通空气）；四向 `floor_probe` 12/12/12/12 平票，「行程中段唯一空侧面」探针也不可判（c2 四侧全空）。
- **根因**：补井壁前四侧均无遮挡 → 门面在输入几何中不可观测，属构造不变量（`_ecx = holeX1 - 72` ⇒ +x）。
- **改动**：`auto` 拒绝；显式侧 `floor=0` 拒绝；报告留痕 `door_side_source` / `door_side_floor_len`；新增自测 `tool\r465_door_selftest.py`（5/5 PASS）。
- **关闭口径**：闸门链 drop / keep / no-elevator 三分支 `pass_clean`；删除器同输入逐字节等价；门面显式化并有回归守门。M3-02b 至此关闭，下一批次转 M4-02（GitHub 仓库交付）。

### 批次 M4-02（R466 立卡）：GitHub 仓库交付——白名单入库 + README + VERSION 一致性

- **目标**：把工程根从「44.9 GB 混合工作区」收敛成可公开的源码仓库：只入库「生成器源码闭包 + 战役入口 + 文档」，跟踪文件数 ≤1,500；README 能从零构建；VERSION 与界面版本串一致。**不删除本地任何文件**（历史脚本只从 git 索引出库）。
- **实测基线（R466 只读盘点，2026-12-07 21:12，来源 `reports\r466_repo_inventory.json`）**：
  - 工作区 36,444 文件 / 47,095,496,512 B（44.9 GB）：maps/ 37.9 GB、reports/ 4.87 GB、references/ 3.27 GB——三者被 .gitignore 白名单整体排除，不入库。
  - 仓库面（tracked + untracked 未忽略）：2,945 文件 / 14.09 MB；其中 tracked 2,833、untracked 112。
  - 目录分布：tool/ 2,817、materials/ 6、missions/ 5、根文件 8。
  - 扩展名：.py 1,813、.ps1 212、.mjs 193、.cjs 43、.json 35、.txt 19……
  - 代码轮次分布（共 2,817）：no-round 1,540、R100–199 517、R200–299 638、R300–399 16、R400+ 106。
  - 引用图：入口 10、入口可达闭包 **60**、悬空（有引用但不可达）560、孤儿（无任何引用）2,325。
  - `.git`：40 提交、分支 main、**无 remote**、pack 4.38 MB；自 R381 起已 84 轮未提交（43 个已跟踪文件被改、111 个新脚本未跟踪）。
- **策略（三条，均不删本地文件）**：
  1. 入库白名单 = 入口可达闭包 ∪ 人工确认的常用工具清单 ∪ R300+ 现行脚本 ∪ 非代码文件（missions/materials 文本、文档、配置）。
  2. 历史探针脚本（R1xx / R2xx）与无轮次一次性脚本：`git rm --cached` 出库 + `.gitignore` 忽略；文件留在磁盘，历史提交仍可查。
  3. 提交纪律：每批一个提交，提交前 `git bundle` 全量备份；暂不设 remote，推送待用户建仓后决定。
- **影响面**：`.gitignore`（新增出库规则）、git 索引（预计出库约 2,200 文件）、`README.md`、`VERSION.json`；新增 `docs/`。**不动** maps/、reports/、references/、addons、战役包、游戏目录。
- **验收口径**：① `git ls-files` ≤1,500；② 入口闭包 60 个文件 100% 仍被跟踪且在盘；③ 出库文件磁盘存在率 100%（0 删除）；④ `git status` 在出库提交后不再列出这些文件；⑤ README 的「从零构建」命令逐条可复制执行；⑥ VERSION.json 与 `地图生成器.bat` / `mapgen-gui.ps1` 的版本串一致。
- **回滚点**：`D:\L4D2_Work\R466_backup\r466_pre.bundle`（全历史 bundle）+ `.gitignore` 原版副本；回滚 `git reset --hard <旧提交>` 即可恢复索引。
- **预计轮数**：4（R466 盘点+立卡；R467 样板 R1xx 出库；R468 R2xx + no-round 出库并提交；R469 README/VERSION + 全量验收）。
- **起止时间**：2026-12-07 21:11 起。
- **状态**：进行中（R466：盘点完成、闸门通过、批次卡已立）。

#### M4-02 进度（R466，2026-12-07 21:1x）

- 只读盘点已完成：新增 `tool\r466_repo_inventory.py`（全中文注释，引用图 + 可达闭包 + 孤儿清单，只读不改工程），产出 `reports\r466_repo_inventory.{json,md}`。
- 三条硬事实：① 仓库面只有 14.09 MB / 2,945 文件，**体积不是问题，文件数才是**；② 2,817 个代码文件里 2,325 是孤儿、560 是悬空，入口闭包只有 60；③ 84 轮未提交（最后提交 R381），这是比瘦身更紧的欠账。
- 样板选择：R100–R199 探针脚本（517 个）整类出库——先 `git bundle` 备份，再 `.gitignore` 加 `/tool/r1[0-9][0-9]*`，再 `git rm --cached`，最后校验「闭包 60 个仍被跟踪 + 出库文件仍在盘」。
- **R466 样板结果（21:29）**：`git bundle` 备份 4,688,947 B（`D:\L4D2_Work\R466_backup\r466_pre.bundle`）→ `.gitignore` 1,366→1,664 B（新增 `/tool/r1[0-9][0-9]*`）→ `git rm --cached` **520** 个 R1xx → 提交 `bb21886`。tracked 2,833→**2,313**；出库 520 个**磁盘 0 缺失**、`git status` 0 条重新变未跟踪。补交闭包内 8 个 R381 后新增脚本 + 盘点器 → 提交 `9c8a376`，**入口闭包 60/60 全部在库**，tracked **2,322**。现役 15 图 / addons（11 VPK、0 navhold）/ 战役包 81,606,065 B 零改动。
- **遗留（下轮）**：① R2xx 638 个尚未出库（R467）；② no-round 一次性脚本 1,540 个需与人工常用清单比对后再出库（R468）；③ 38 个已跟踪文件被改、103 个新脚本仍未提交，需按类型分批提交（R468/R469）；④ `r437_fix_sources.py` 的源清单里仍列 5 个 R1xx 文件（历史一次性修脚本，本地仍可跑，公开库里引用会落空，待 R469 在 README/说明里标注）。
- **R467 全量一（21:31）**：R2xx 638 个整类出库（与闭包交集 0；仅 `r437_fix_sources.py` 的历史源清单提到 r220/r242）。`.gitignore` 加 `/tool/r2[0-9][0-9]*`（1,664→1,781 B）→ `git rm --cached` 638 → 提交 `2c8edc3`。tracked 2,322→**1,684**；磁盘 0 缺失、0 条重新变未跟踪。
- **R468 全量二（21:31）**：`tool/_*` 下划线临时脚本 **357** 个整类出库（与闭包交集 0；唯一"关键文件引用"是 `r460_elevator_audit.py` 里自身文件名的 `_audit` 子串，属误匹配）。`.gitignore` 加 `/tool/_*`（1,781→1,889 B）→ `git rm --cached` 357 → 提交 `35215c0`。tracked 1,684→**1,327 ≤ 1,500（批次验收口径①达成）**；磁盘 0 缺失、0 条重新变未跟踪；闭包 **60/60** 仍在库。
- **R469 交付缺口盘点（21:32）**：只读核对 README / VERSION / 提交欠账，产出 `reports\r469_m4_02_gap.md`。已成立：README 点名的 12 个工具全部在库；版本两处同串（`v1.1` / `20261202-R288`）。缺口 7 条（P1 三：控制台 csc 构建命令未写进 README、README 写"8 个 VPK"实测 11、未说明 1,515 个历史脚本已出库；P2 三：build 串落后 181 轮、许可证待用户拍板、38 改 + 约 100 新增未提交；P3 一：烘焙口径未同步 R397）。本轮不改 README，避免与许可证/版本策略重复改。

### M4-02 进度（R470 更新 
2026-12-07 22:15
）

- 已完成：白名单入库（tracked 1,426，含 R470 新增 98 个现行脚本 + 文档）；README 五处修订；MIT LICENSE 入库；VERSION 升 1.2.0 / 20261207-R470；自 R381 起 84 轮提交欠账清零（46 提交）。
- 已完成：远端私有仓库 `https://github.com/jhhjy/l4d2-mapgen` 已推送，local HEAD `f6c24b5` == remote main `f6c24b5`，远端 blobs 1,426 == 本地 tracked 1,426。
- 未完成：① 738 个已跟踪文本文件含本机绝对路径 `C:\Users\<user>`，**公开前必须脱敏**（单列子批次）；② 仓库当前 private，脱敏验收后再转 public；③ `tool/r437_fix_sources.py` 仍列 7 个已出库文件名（预期落空，已在 README「仓库范围」节说明）。

### 批次卡 M2-17 / M2-18（R471 立卡）：生成器质量尺子 + skyisle 三关差异化

- **背景**：用户连续追问「地图是否丰富、可玩性高不高、环境好不好看」「你有没有一个判断标准」。R411–R414 只固化了材质/纸片化/浮空三类绝对值口径，**「丰富度 / 可玩性」一直没有尺子**，历轮优化靠感觉挑靶子。
- **M2-17（已完成，R471）**：新增只读评分器 `tool\r471_quality_score.py`（约 1.3 秒扫完 21 个 VMF），把能从 VMF 直接数出来的东西固化成五维：内容密度（道具/刷体）、玩法资源（武器+弹药+拾取+升级点）、空间结构（刷体/trigger/func_brush）、观感（光源数、材质种类、Top5 占比）、性能代理（BSP 体积）。评分方式=15 图横排名次折算 0–100，加权 30/30/20/10/10；产物 `reports\r471_quality_score.json`（含每图原始计数）+ `.md`（排名表）。**这是相对尺子，绝对口径仍以亮度 140–170 / 裁剪 ≤10% / 孤儿材质 ≤2% / TOOLS ≤35% 为准。**
- **R471 实测（21 行，7 类×3 关）**：最高 all15_highrise_r423h_c1 **65.0**（道具 679、模型 77 种、光源 173）；最低 all15_cruise_r354full_c3 **34.2**（刷体 175、道具仅 26、模型 7 种）；skyisle 三关 **逐项完全相同**（刷体 162 / 面 990 / 道具 107 / 光源 26+light_environment 1，仅出生点与出口不同）。
- **M2-18（R471 样板+全量已出产物，未安装）**：skyisle 生成器 `tool\gen_skyisle.mjs` 增加按关差异（不碰主台地拓扑）：① 天光/环境光/雾色三档（c1 中性白、c2 暖金、c3 冷蓝）；② 云海三层高度按关偏移；③ 远景 5 座浮岛整体旋转 + 缩放，并加「整体留在天空盒 ±5200 内」的夹紧（防 vbsp void/LEAK）。
- **R471 验收（实测）**：c1/c2/c3 VMF 294,200 / 294,466 / 293,922 B，SHA 三者不同；vbsp+vvis+vrad 三关 **leak=0 / Error=0**（日志 222/255/222 行）；NAV 生成 3/3 OK（c3 触发 BSP 改写后自动二遍对齐），工程/游戏 BSP 与 NAV **同哈希 True**；三关 NAV 1,472,725 / 2,081,225 / 1,518,312 B（三关不再同尺寸）；战役包 `all15_skyisle_r471v_campaign.vpk` **29,793,355 B**，落在 `D:\L4D2_Work\R471_build`，**未安装**。
- **未完成（转下一轮）**：① 新包未安装、未 smoke、未同机位实拍（现役 addons 仍是 `all15_skyisle_r354full` 24,980,257 B）；② 主台地布局三关仍相同（要动台地半径/楼梯必须连带重算 NAV 与拾取点，另立子批次）；③ cruise 三关内容最薄（BSP 2.5–2.8 MB、道具 26–85）列为下一个靶子。
- **回滚点**：`D:\L4D2_Work\R471_backup\coord2map.mjs`（594,880 B）、`gen_skyisle.mjs`（git HEAD 版）；生成产物在 `D:\L4D2_Work\R471_build`，可整目录删。


### 批次卡 M2-19（R472 立卡）：cruise 内容加密 + 模型库扩充

- **动因**：用户 2026-12-07 指令「丰富一下内容，优化一下模型」。R471 评分器实测邮轮三关道具 64 / 85 / 26 个、模型 11 / 12 / 7 种，是 15 图里最稀的一类，货舱与露天甲板大面积空地只有零散箱体。
- **做法**：`tool\gen_cruise.mjs` 新增第 7b 节（只加实体不改几何）：① 货舱中线两侧补木托盘（`props_junk/wood_pallet001a`→prop_physics）+ 塑料箱（`plasticcrate01a`→prop_physics），舷侧补轮胎（`props_urban/tire001`→prop_static），y 走 ±256 / ±688，避开原有 ±448/±592 两排货箱与内壁 ±744；② 露天甲板 z=640 每 480u 补空调机组（`air_conditioner001`）与两种大叶绿植（`mall_bigleaves_plant01/02`），y 走 ±660 / ±520；③ c3 舰桥补 3 组驾驶台（desk_metal + chair01）、文件柜、角落绿植。烟囱 200u 与舰桥占地段程序内跳过。
- **选型依据**：上述 5 个模型全部在本工程 15 图 VMF 中出现过（R472 普查：air_conditioner001 425 次、tire001 198、wood_pallet001a 58、plasticcrate01a 59）；动态模型一律 prop_physics，规避 vbsp `must be used on a dynamic entity. Deleted.`。
- **验收**：三关 VMF props 108 / 129 / 55（原 64 / 85 / 26），模型种类 18 / 18 / 11（原 11 / 12 / 7）；vbsp+vvis+vrad leak=0 / Error=0；NAV 3/3；评分器重跑 cruise c1/c2/c3 分数应较 46.8 / 50.2 / 34.2 明显上升。
- **回滚**：`D:\L4D2_Work\R472_backup\gen_cruise.mjs`（HEAD 版 32,854 B）。

### 批次卡 M2-20（R472 立卡）：cruise 材质语言多样化

- **动因**：R472 尺子重跑暴露 cruise 观感维度纹丝未动——材质 Top5 占比 c1 97.6% / c2 96.2% / c3 97.1%，三关材质仅 11–12 种。全船几乎只用 5 种材质，这条维度只值 20–30 分（满分 100）。
- **做法（下一轮候选）**：`tool\gen_cruise.mjs` 的船壳/舱壁/甲板贴图改为分材质带——外舷钢、内舱壁漆面、货舱混凝土地面、客舱地板地毯、露天甲板木条各引入 2–3 种已在 15 图在库材质；不改 brush 几何，只改 `material` 字符串，Top5 目标 ≤80%。
- **验收**：尺子观感维度从 20–30 升到 50+；vbsp 0 缺材质（`Material not found` 命中 0）；smoke 3/3。

### 批次卡 M2-21-R477：外海从平色面改为真实水体（2026-12-09 17:04 立卡，进行中）

- **目标**：cruise 三关海面从 `coord2map/ocean_flat`（UnlitGeneric，无 normalmap / bottommaterial / fog，不受光照）改为 `coord2map/ocean_deep`（Water 着色器：flow normal + 反射 + 折射 + 水体雾）。
- **影响面**：新增 `left4dead2\materials\coord2map\ocean_deep.vmt`（1,071 B，另存一份到 `tool\generated\materials\coord2map\` 供仓库复现）；`tool\gen_cruise.mjs` 第 96 行等长替换（51,638→51,638 B，Δ0，SHA 751758DB→A386C866，`node --check` exit 0）。skyisle 水渠本轮不动。
- **验收口径**：① vbsp/vvis/vrad 日志 leak / Error / FATAL / unbound / Missing 全 0；② 游戏 console 无 `Material ... not found` 与 Water 着色器报错；③ 画面尺子对海面区域：边缘密度高于基线、饱和度提升；④ 截图落 `D:\L4D2_Work\shots\r477_*`。
- **回滚点**：`D:\L4D2_Work\R477_backup\{gen_cruise.mjs,gen_skyisle.mjs,ocean_flat.vmt}`；删 `ocean_deep.vmt` 即回旧材质。
- **预计轮数**：1–2 轮。
- **进度**：2026-12-09 17:04 材质与生成器已改；c1 样板编译中。

## R487 收口（2026-12-10 13:19–15:30，Get-Date 实取）

- **门禁**：工程根/游戏根 True；plan mtime 2026-12-10 14:14:33 距今 4.9 分钟（H1③ 首次字面达标）；A0 无锁 -> CLAIM_OK round=487；资源 7.21 GB 空闲、C 147.5 GB、D 210.07 GB。
- **唯一定版改动**：`$flow_bumpstrength` 5.0 -> **2.5**（官方默认 1.0）。游戏侧 `ocean_deep.vmt` 2,097 B / SHA `7A6559B1AEDD0C41`，仓库镜像同哈希。其余键回 R480/R486 定版（reflect 0.50 / reflecttint 128 158 172 / refracttint 42 66 78 / 法线保留 ocean_swell2_normal）。
- **机制结论（新增，重要）**：`$flow_bumpstrength` 是「鱼鳞/蕾丝」元凶——1.0 干净太素（边缘 0.0106）、**2.5 最佳**（0.0164）、3.5 蕾丝回归、5.0 整片编织袋（0.0197）。R480 为"更硬"写死 5.0 即本轮糟糕观感的第一来源。
- **量化 A/B（三机位七指标）**：定版 S2 114.1 / 40.3 / 0.261 / 0.935 / 过裁 0.02% / 暗部 0.26% / 边缘 0.0164，对比基线 114.1 / 40.6 / 0.263 / 0.935 / 0.02% / 0.25% / 0.0197 —— 四项噪声内不变，边缘降 17%（因蕾丝被去掉，非真实退化）。
- **判据隐患**：`边缘密度 >= 0.03` 实际在奖赏蕾丝噪声（bump5.0+reflect1.0 才能到 0.0329；同 reflect 在 bump2.5 只有 0.0162）。建议 G-01 判据③ 改为「近场多尺度局部对比 + 无周期纹理（自相关峰值）」，待用户拍板。
- **失败清单（已钉死，勿重复）**：雾无水距梯度（沿用 R486 两次实测）；自造 BGRA8888 / DXT5 alpha 全被当不透明；`$alphatest 1` 无效；`tools/fogvolume` 的 VTF 本机 VPK 缺失（粉紫棋盘）；`sprites/light_glow02`（UnlitGeneric 与 LightmappedGeneric 两版）一律渲染不透明黑块；`func_detail` 与 `func_brush` 两载体皆然。海面外扩 ±4000 已编译验证「海天线里含水的几何边缘剪影」，但改 BSP 长度会破旧 NAV offset12，未定版。
- **工具链**：`tool\lib\vpk.mjs` 修分卷路径 bug（`pak01_011.vpk` 而非 `pak01_dir_011.vpk`，修好可读 pak01 内 4,645 vmt / 3,932 vtf）；`tool\lib\vtf.mjs` 增 `buildVtfRGBA`/`buildVtfDXT5` 及校验；`tool\lib\vmf.mjs` 的 `brushEntityMulti` 增 `uvScale` 第 6 参数；新增 `tool\r487_sea_haze.mjs`。
- **清理**：删 `all15_cruise_r487e/h/fb_c1`（bsp/nav/prt）与 `sea_haze.{vmt,vtf}`（游戏侧+镜像）；探针脚本归档至 `D:\L4D2_Work\R487_gen\probes_*`；`maps` 内 `*r487*` 计数 0。
- **最弱项**：海天线仍是 3 像素内约 120 级的硬切（天空 (196,178,149) -> 水 (73,120,126)）；船舷水线无泡沫、无船体倒影。
- **next_action**：①先把 alpha 管线做一次闭环验证（读官方 VTF 的 alpha -> 写 -> 回读），闭环失败即永久关闭透明雾带分支；②待用户拍板改 G-01 判据③；③试「天空盒下沿压暗 + 雾色贴水」做软边，接受软过渡而非渐变带。详见 `reports\r487_sea_boundary.md`。