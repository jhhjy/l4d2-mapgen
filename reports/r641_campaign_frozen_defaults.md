# R641 桌面控制台正式口径对齐：highrise(city)/metro 冻结默认参数与城市 cubemap 自动注入

日期：2026-12-26（本机 Windows 环境）
基线：R640 提交 `2063d8eb0768924a3ecd176faa9c7599c1d7119a`
数据总表：`reports/r641_campaign_frozen_defaults_stats.json`
核对脚本：`_r641_work/make_r641_verify.py`（只读，输出 `_r641_work/r641_verify.json`）

---

## 1. 背景与验收判据

R640 已让 `build_type_campaign.ps1` 支持 `-GameDir` 并在干净环境跑通六类 18 图，但同时查明控制台默认产出与已验收正式终版存在两类口径缺口：

- **metro**：控制台默认 Radius=80、三关中心北移、不传 seed，且未显式指定 predawn/clear、未默认切电梯竖井，导致 R640 生成的 3 张地铁 VMF 与正式终版（R628/R633/R635）结构/体积不同；
- **highrise（城市类）**：控制台仍走旧 `predawn / 12 层 / 120m` 预设，而正式城市终版（R626/R633）是 `night + clear`、seed 2001/2002/3004、`light-boost 0.22` 等夜景冻结参数，并在 VMF 后注入 16 个 `env_cubemap` 采样点。

本轮目标是把这两类正式口径固化进桌面控制台所用构建器，默认生成即等于正式终版 VMF，同时不回归其他四类。

| 验收项 | 结果 | 证据 |
|---|---|---|
| ① `highrise`/`metro` 正式参数固化 + city 16 点 cubemap 自动注入 | 完成：`build_type_campaign.ps1` +96/−35；新增 `tool/city_cubemap_points.json`（16 点，值不变） | `git diff --stat`、脚本注释 |
| ② 干净影子仓库 + fake game 冷生成 city/metro 6 图，VMF 与正式终版逐字节一致 | **6/6 一致**（SHA256 与字节数全同） | `r641_verify.json` 第 3 节表 |
| ③ 其他四类默认输出不回退 | 18 图全重跑：逐字节一致由 R640 的 8/18 提升至 **14/18**；island 3/3、wheat 1/3、maze 2/3、bridge 2/3 与 R640 完全持平；maze_c3/bridge_c3 仍仅换行差，wheat_c1/c2 仍为历史漂移 | `r641_verify.json`、`r641_campaign_frozen_defaults_stats.json` |
| ④ 真实游戏/真实仓库零污染 + 报告/统计/提交/push | 真实游戏 84,441 文件 changed/added/removed=0/0/0；影子无 `tool/generated`；真实仓库仅本轮 2 个文件改动+4 个历史未跟踪 r148 JSON；报告/统计入库并直连 push | `r641_verify.json` isolation 段、git 记录 |

---

## 2. 代码改动（全中文注释）

文件：`tool/build_type_campaign.ps1`（96 insertions / 35 deletions）；新增数据：`tool/city_cubemap_points.json`。

1. **半径与中心**：`highrise`、`metro` 的 `SafeRadius` 由 110/80 统一改为正式冻结的 120m；这两类三关共用起始中心 `22.817,108.3665`（保留用户原始输入字符串，不北移），其余类型仍按纬度北移。
2. **公共参数按类型区分**：`$Common` 对 `highrise` 置空（保持 coord2map 默认 5000 笔刷与完整细节，与正式城市命令一致）；`metro` 使用 `--max-brushes 5000 --no-floor-detail --no-auto-clean`；`island`/`wheat` 保持 R640 已验证的 4200 口径。
3. **城市正式夜景参数**（`highrise`）：`--no-osm --terrain proc --flat-ground --curbs --crosswalks --time-of-day night --weather clear --light-boost 0.22 --ambient-boost 0.90 --night-light-scale 0.20 --night-neon-gain 0.45 --tone-max 0.88`；按关追加 `--seed 2001/2002/3004`、`--map-shape oval/h/wide`，c3 追加 `--wash-light 720`。
4. **地铁正式参数**（`metro`）：TypeArgs 增加 `--no-osm --weather clear --time-of-day predawn`（保留 `--metro --no-terrain --default-levels 1 --preset predawn`）；按关追加 `--seed 2011/2012/2013`、`--map-shape wide/tall/wide`，c1/c2 保留 `--tone-min 0.80`。
5. **显式覆盖**：与 R628 的天气修复同理，新增 `-TimeOfDay` 非 auto 时先剥离类型默认 `--time-of-day` 再追加用户值，避免被 city 的 night / metro 的 predawn 在后位静默覆盖。
6. **城市 cubemap 自动注入**：`highrise` 每关生成后调用 `tool/r610_env_cubemaps.py inject --size 8`，点位取 `tool/city_cubemap_points.json`（16 点：主街 3、广场 1、塔群 4、桥侧 1、大堂/室内 4、F8/F5/F7 观测位 3），随后执行既有 id 归一（已实测对正式城市图字节完全不变）。
7. **流程口径对齐**：
   - `metro` 默认自动执行 `r451_cut_holes.py` 切电梯竖井，并默认宽松放行 `r458_elevator_fixer.py` 既有门面自检失败（正式 R628 链即“切井成功→门面自检失败保留原图”）；
   - `highrise` 跳过 `r458` 门面固化（正式 R626/R633 链未执行该步骤，正式 VMF 中 `func_elevator` 原样保留）；
   - `highrise` 延迟编译：不在 coord2map 内先编译，改在注入 cubemap 与归一之后由 `Invoke-BspCompile` 统一编译，避免开启 `-Compile` 时 BSP 缺少 cubemap 采样点。
8. 其他四类（island/wheat/maze/bridge）及 cruise/skyisle 默认参数与流程未改动。

---

## 3. 冷生成核对结果（18 图）

环境：干净影子仓库（`git archive HEAD` 713 文件，覆盖 R641 两文件，无 `tool/generated`）+ 隔离 fake game（42 个官方 VPK 硬链接，无 `bin`、无旧 loose 目录）；统一由影子 `build_type_campaign.ps1 -GameDir fakegame` 只生成 VMF（不编译、不打包）。

| 图 | 生成 B | 正式 B | 逐字节一致 | 备注 |
|---|---:|---:|---|---|
| city_c1 | 11,118,622 | 11,118,622 | ✅ | SHA256 `5c30b9f1…3474a9`，16 cubemaps |
| city_c2 | 10,460,543 | 10,460,543 | ✅ | SHA256 `88759c11…b109a4`，16 cubemaps |
| city_c3 | 12,327,880 | 12,327,880 | ✅ | SHA256 `619b277c…525a`，16 cubemaps |
| metro_c1 | 4,917,493 | 4,917,493 | ✅ | SHA256 `0027984b…69748` |
| metro_c2 | 4,863,542 | 4,863,542 | ✅ | SHA256 `0513e478…9f08` |
| metro_c3 | 4,942,699 | 4,942,699 | ✅ | SHA256 `0f833f62…a145` |
| island_c1 | 9,424,164 | 9,424,164 | ✅ | 与 R640 一致 |
| island_c2 | 9,669,314 | 9,669,314 | ✅ | 与 R640 一致 |
| island_c3 | 9,373,050 | 9,373,050 | ✅ | 与 R640 一致 |
| wheat_c1 | 3,997,598 | 3,997,879 | ❌ | R624–R628 历史生成器漂移（实体差 1，笔刷数相同） |
| wheat_c2 | 4,419,148 | 4,419,710 | ❌ | 同上（实体差 3，笔刷数相同） |
| wheat_c3 | 4,274,533 | 4,274,533 | ✅ | 与 R640 一致 |
| maze_c1 | 2,119,014 | 2,119,014 | ✅ | 与 R640 一致 |
| maze_c2 | 2,874,534 | 2,874,534 | ✅ | 与 R640 一致 |
| maze_c3 | 4,884,811 | 4,884,805 | ❌（仅换行） | 差 6 B；忽略行尾逐行一致 |
| bridge_c1 | 549,575 | 549,575 | ✅ | 与 R640 一致 |
| bridge_c2 | 693,226 | 693,226 | ✅ | 与 R640 一致 |
| bridge_c3 | 471,958 | 471,952 | ❌（仅换行） | 差 6 B；忽略行尾逐行一致 |

汇总：

- **14/18 逐字节一致**（island 3/3、wheat 1/3、maze 2/3、metro 3/3、bridge 2/3、city 3/3），较 R640 的 8/18 新增 city 3 + metro 3；
- 2/18 仅换行符差异（maze_c3、bridge_c3，6 B，内容逐行一致）；
- 2/18 仍为历史生成器漂移（wheat_c1/c2，笔刷/侧面总量不变，实体数差 1/3，忽略 id 后差异行 370/27）；
- 18/18 换关/终局链核对通过（city 三图按正式机制各关 `game_end/EndGame`；其余 c1/c2 指向下一关、c3 无 `changelevel credits`）；
- 生成 VMF 合计 101,381,704 B，正式合计 101,382,535 B（差 831 B 即上述换行 12 B + wheat 843 B）；
- 六类运行全部 exit 0：city 28.5 s、metro 9.1 s、bridge 1.8 s、maze 3.5 s、wheat 207.0 s、island 33.7 s，成功耗时合计 283.6 s（wheat 本轮偏慢属磁盘/环境波动，产物正确性由哈希核对确认）；
- 生成 `.assets`：city 各 32 文件（与正式一致）、metro 各 5、island 各 5、wheat 各 42、maze/bridge 0。

---

## 4. 隔离与零污染

- 影子仓库：713 文件，覆盖 R641 改动的 `tool/build_type_campaign.ps1` 与新增 `tool/city_cubemap_points.json`；`shadow_repo/tool/generated` 不存在；
- fake game：42 个官方 VPK 硬链接，`bin` 不存在；生成过程写入 345 个非 VPK loose 文件（材质同步产物，全部落在 `_r641_work/fakegame` 隔离目录）；
- 真实游戏：84,441 文件按 `(size, mtime_ns)` 前后快照对比 changed=0 / added=0 / removed=0；
- 真实仓库：仅 `M tool/build_type_campaign.ps1`、`?? tool/city_cubemap_points.json` 和 4 个既有未跟踪 `reports/r148_campaign_*.json`，无其他改动。

---

## 5. 边界与后续

- 本轮只做 VMF 级冷生成核对：**未编译 BSP、未烘焙 cubemap、未打包 VPK、未启动游戏、未重打六套发布包**；因此本轮证明的是“控制台默认生成 VMF 与正式终版逐字节一致”，不等于已完成新一轮 BSP/烘焙/NAV/实机验收。
- 城市最终发布包还需要在编译后执行引擎内 `buildcubemaps` 烘焙（生成 pakfile cubemap 材质）与字典修复；这一步仍位于 `build_type_campaign.ps1` 之外，属于后续发布链工作。
- `highrise` 延迟编译分支已写通代码但未在 fake game（无 `bin`）中实跑；真实 `-Compile` 需在具备 vbsp/vvis/vrad 的真实游戏环境再回归一次。
- wheat_c1/c2 的历史漂移继续挂账（不在本轮验收范围）；R634 BLOCKED 历史保留、R618 pending 挂账。

## 6. 信心指数

**9/10**：6/6 正式目标图逐字节复现并有三份独立证据（脚本日志、SHA256、核对 JSON）；扣 1 分因未执行编译/烘焙/实机回归，且 wheat_c1/c2 历史差异仍未收口。