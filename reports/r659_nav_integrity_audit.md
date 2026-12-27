# R659 全图 NAV 完整性统一审计、遗留头同步与四套 VPK 收口报告

> 生成时间：2026-12-28T07:35:33。全部数值由 `_r659_work/logs/*.json` 自动汇总，完整逐图原始数据见同目录 `r659_nav_integrity_audit_stats.json`。

## 1. 结论摘要

- **用户要求**：清除各最终构建 NAV 遗留告警与头字段不一致，重打包受影响 VPK，并做实机 console 复测（无 `Missing Hiding Spot` / `Corrupt navigation`）后报告、本地提交。
- **主代理裁定**：① metro/maze 不再对旧稀疏 NAV 做小修，改以 raw NAV 为真值、用 R658 修复后的裁剪器全量重裁；② skyisle/city 只同步头 offset12 的 4 字节 `bsp_size`，其余字节逐字节不动；③ city R657 的 BSP 保持不动，只修正 NAV 头；④ 本机 Windows 执行、只本地提交不 push、质量优先。
- **审计规模**：33 份 NAV（`vpk_extract_r659.json` 从 10 个 VPK 提取 30 份且 CRC 30/30 通过，加 R657 city 最终 loose 3 份）。修复前 **12 份有问题**：6 份 `dangling_spot_refs`、6 份 `bsp_size_mismatch`，悬空隐藏点引用合计 **6110**。
- **修复结果**：12 份全部重裁或仅同步头，`nav_validate_r659.json` 的 12 张图全部 PASS（6 张重裁图各 17/17 项检查；6 张仅头同步图 7/7 项检查）。
- **打包结果**：四套最终 VPK 全部重打并用 `verify_vpk_r659.mjs` 逐条核验：**全条目 CRC 100% 通过、BSP/NAV 条目与 staging 逐字节一致、mission 指向三关完整**；修复后的 `Missing Hiding Spot` 悬空引用 6110 → 0，`bsp_size_mismatch` 6 → 0。
- **实机复测**：metro/maze/skyisle/city 共 **12/12 张图** `load_ok/precheck_ok/postcheck_ok/alive_after=true`，`Missing Hiding Spot` 合计 0、`Corrupt navigation` 合计 0、致命错误模式 0；总耗时 415.2 s；13 个正式 addons 已 13/13 恢复，残留进程 `[]`。

## 2. 审计范围与来源

| 来源 | NAV 数 | 说明 |
|---|---:|---|
| R631 六类正式基线包（city/metro/wheat/island/maze/bridge） | 18 | 18 份；其中 metro 3 份有悬空隐藏点引用；其余 15 份无本次两类问题 |
| R655 maze `out_maze_build_r3` | 3 | 最终 maze 构建，3 份均有悬空隐藏点引用 |
| R655 bridge `out_bridge_build_r4` | 3 | 当前最终 bridge 构建，3 份均无问题（bridge_c2 1 连通分量、100%） |
| R656 skyisle `out_skyisle_build_r656` | 3 | 3 份头 `bsp_size` 各短 236/232/232 B，其余字段无问题 |
| R658 cruise `out_cruise_build_r658` | 3 | 3 份均无问题（R658 已修） |
| R657 city 最终 loose `gen/patched` | 3 | 3 份头 `bsp_size` 仍指向预烘焙 BSP，分别短 19,844,708/19,844,980/19,844,984 B |

- **口径说明**：`r650_fresh` 的 metro/wheat/highrise 与 `r652_fresh` 的 island 四个测试包 `nav_entries=0`（R650/R652 已披露的质量债），NAV 审计以带 NAV 的正式包/R657 构建为准，已写入 `nav_audit_r659.json.no_nav_fresh_packs`，本轮未改动这四个 fresh 测试包。
- **当前最终产物对应关系**：metro 使用本次重打的 R631 内容等价包（3 张 NAV 重裁，其余内容条目逐字节不变）；maze 使用本次重打的 R655 r3 内容等价包（3 张 NAV 重裁，其余逐字节不变）；skyisle 使用 R656 内容等价包（仅头 4 B×3 变化，其余逐字节不变）；city 使用 R657 几何/烘焙 BSP 重打的三关战役包；bridge/cruise 沿用既有最终包（本轮审计无问题）。

## 3. 修复前问题明细（12 份）

| 地图 | NAV 字节 | areas | comp/main | 隐藏点/遭遇/SpotOrder 引用 | 悬空引用 | 头声明 BSP | 实际 BSP | 头差 B | 问题 |
|---|---:|---:|---|---|---:|---:|---:|---:|---|
| metro_c1 | 1,361,092 | 1591 | 1/100.00% | 336/21878/26564 | 2428 | 16,124,328 | 16,124,328 | 0 | dangling_spot_refs |
| metro_c2 | 1,280,257 | 1514 | 1/100.00% | 355/19646/23116 | 1836 | 16,274,364 | 16,274,364 | 0 | dangling_spot_refs |
| metro_c3 | 1,550,536 | 1685 | 1/100.00% | 376/22682/24646 | 972 | 16,340,452 | 16,340,452 | 0 | dangling_spot_refs |
| maze_c1 | 275,792 | 482 | 1/100.00% | 104/8330/6467 | 16 | 17,320,136 | 17,320,136 | 0 | dangling_spot_refs |
| maze_c2 | 381,769 | 649 | 1/100.00% | 255/10070/15138 | 718 | 16,334,484 | 16,334,484 | 0 | dangling_spot_refs |
| maze_c3 | 206,477 | 479 | 1/100.00% | 150/6790/3455 | 140 | 26,228,704 | 26,228,704 | 0 | dangling_spot_refs |
| skyisle_c1 | 2,078,067 | 1642 | 1/100.00% | 693/40172/7573 | 0 | 3,740,748 | 3,740,984 | -236 | bsp_size_mismatch |
| skyisle_c2 | 3,244,088 | 3497 | 1/100.00% | 861/82630/7744 | 0 | 3,932,360 | 3,932,592 | -232 | bsp_size_mismatch |
| skyisle_c3 | 2,113,977 | 1699 | 1/100.00% | 695/42256/7606 | 0 | 3,611,524 | 3,611,756 | -232 | bsp_size_mismatch |
| city_c1 | 10,101,379 | 6604 | 85/96.73% | 1513/0/0 | 0 | 46,828,796 | 66,673,504 | -19,844,708 | bsp_size_mismatch |
| city_c2 | 18,443,981 | 8741 | 77/97.60% | 1820/0/0 | 0 | 43,216,116 | 63,061,096 | -19,844,980 | bsp_size_mismatch |
| city_c3 | 11,885,195 | 6944 | 82/97.36% | 1524/0/0 | 0 | 35,260,068 | 55,105,052 | -19,844,984 | bsp_size_mismatch |

- 其余 **21 份** NAV 本次两类问题均为 0：全部隐藏点 ID 唯一、遭遇端点有效、连接/可见性引用无坏值，非 bridge_c2 的 R631 旧基线快照均为 1 连通分量、主占比 100%、outside=0。
- 说明：R631 bridge_c2 旧基线为 6 分量、主占比 98.55%、outside=7，已被 R655 `bridge_build_r4`（1 分量、100%）取代，本轮以 R655 当前最终包为审计口径，历史基线快照保留不改。

## 4. 修复策略与前后对比

### 4.1 metro / maze：以 raw 为真值重裁（6 张）

使用已含 R658 SpotOrder 修复的 `tool/nav_prune_orphans.py`，对 metro 的 `_r629_work/navgen/metro_cN/metro_cN.navgen.raw.nav` 与 maze 的 `_r655_work/navgen2/maze_cN/maze_cN.navgen.raw.nav` 重裁；`prepare_fixed_nav_r659.py` 只同步输出 NAV 头 offset12 为最终 BSP 实际字节。**重要发现**：R631 旧 metro NAV 并非 R629 raw 的直出——旧包保留稀疏原始区域 ID（1..4672 跳跃）且 c2 的 `inherit_id` 等与 raw 有偏差；新版按当前裁剪器重建连续区域 ID 1..N，并由 `validate_r659.py` 以 raw 为真值逐项验证通过。

| 地图 | 旧 NAV B | 新 NAV B | ΔB | raw→保留 areas | 移除孤岛分量 | 过滤悬空点引用 | 可见性裁剪 | 旧头→新头 B（实际 BSP） | 新 NAV SHA256 |
|---|---:|---:|---:|---|---:|---:|---:|---|---|
| metro_c1 | 1,361,092 | 1,348,952 | -12,140 | 1614→1591 | 23 | 2428 | 1815 | 16,124,536→16,124,328 | `e9a945846623bfc4e071cc6656d0237a2073880086d2b35711ec0b19aef1c643` |
| metro_c2 | 1,280,257 | 1,271,077 | -9,180 | 1543→1514 | 29 | 1836 | 1970 | 16,275,193→16,274,364 | `a68822a915158f481318262d30d2c350b89669450ca751517af1a0062c501c9e` |
| metro_c3 | 1,550,536 | 1,545,676 | -4,860 | 1703→1685 | 18 | 972 | 971 | 16,340,676→16,340,452 | `9e935cfdd1f6d5e49cc49595d4f482c44841bf745a92637c71b4457b78f51cfe` |
| maze_c1 | 275,792 | 275,712 | -80 | 495→482 | 13 | 16 | 269 | 17,320,353→17,320,136 | `d48054a50852e692a26f34c23a40f483c9111c11da2ee59e10b144df1fc08633` |
| maze_c2 | 381,769 | 378,179 | -3,590 | 668→649 | 19 | 718 | 336 | 16,334,699→16,334,484 | `e369b18f17b9fa03305176de4cfcdb0085bd7eed7dc556c1bbe2d9b14131aaeb` |
| maze_c3 | 206,477 | 205,777 | -700 | 494→479 | 15 | 140 | 110 | 26,228,924→26,228,704 | `324e14ac477d99419edc4c265496f8ec3ac48cb6673c55e7126e1b445e0de810` |

- 字节变化精确等于 `悬空引用数×5 B`：metro −12,140 / −9,180 / −4,860 B；maze −80 / −3,590 / −700 B；无其它未解释缩水。
- 6 张重裁图 `validate_r659.py` 各 **17/17 PASS**：头等于最终 BSP、新悬空=0、新隐藏点唯一、区域按 raw 顺序全匹配且 ID 连续、1 连通分量且主占比 100%、隐藏点本体逐字节保留、连接/过滤重映射后的可见性/`inherit_id` 精确等于 raw 规则、遭遇端点与全部 SpotOrder 引用精确等于 raw 过滤结果。

### 4.2 skyisle / city：仅同步头 offset12（6 张）

| 地图 | 字节数 | 旧头声明 B | 新头声明 B | 差值 B | 是否仅 4 字节变化 | 新 NAV SHA256 |
|---|---:|---:|---:|---:|---|---|
| skyisle_c1 | 2,078,067 | 3,740,748 | 3,740,984 | -236 | True | `e6d7372acddfd968db7aeafb6165c81a9228b8848f2134fc867dcce21a8b6528` |
| skyisle_c2 | 3,244,088 | 3,932,360 | 3,932,592 | -232 | True | `72db465d4f68878f7b9e0bff093d2529165cae06adc707647417547dd55def07` |
| skyisle_c3 | 2,113,977 | 3,611,524 | 3,611,756 | -232 | True | `506abbc4ca88f7337b0dcb9d649d5e99b241e27f579a8a59c716915c9d66b22f` |
| city_c1 | 10,101,379 | 46,828,796 | 66,673,504 | -19,844,708 | True | `882fbe76349babff49ac6db99a6ea0339415ada0eec6178c5ee0143362564bab` |
| city_c2 | 18,443,981 | 43,216,116 | 63,061,096 | -19,844,980 | True | `9974f7ccc34c47198bfcf98fb9b59bbd9b6512736a874e52f61b1620dd8b2589` |
| city_c3 | 11,885,195 | 35,260,068 | 55,105,052 | -19,844,984 | True | `5a9a1b5be85a60a2590caa92d67aea572ac76a1818105725e549585ff6719543` |

- 这 6 张 `new_hiding_spots_unique/new_dangling_zero=true`、`header_only_4_bytes=true`（与旧文件除 offset12 外逐字节一致），旧包/旧 loose 的其余 NAV 字节未动；city 三张 areas 6604/8741/6944、主占比 96.73%/97.60%/97.36%、隐藏点 1513/1820/1524 均不变。

## 5. 四套最终 VPK 核验（`verify_vpk_r659.json`）

| 战役 | 新 VPK 字节 | 新 VPK SHA256 | 条目数 | CRC 失败 | 旧 VPK 字节 | 内容变化摘要 |
|---|---:|---|---:|---:|---:|---|
| metro | 110,592,070 | `f488f165968ced9850f3725b382c9c930d93876878bbd49e0e097f23ff4714b4` | 83 | 0 | 110,619,233 | 3 条 NAV 变化；BSP/assets/脚本等 78 条内容全同；另 addoninfo/missions/readme 元数据按新命名规范化（非游戏内容） |
| maze | 95,701,815 | `54a159b7be82a828c18ffcd6f77bbd959663f1f3f1be827aa900ca382e7259e3` | 21 | 0 | 95,706,185 | 仅 3 条 NAV 变化，其余条目逐字节全同 |
| skyisle | 22,237,814 | `045028d7e74343a21a2c2ce21bb2297ca0c05f7dbab0ffe7eb83d463bf922ca0` | 28 | 0 | 22,237,814 | 仅 3 条 NAV 变化，其余条目逐字节全同 |
| city | 447,720,348 | `cb8e7a70a4a55337da35b11fe7a18f9b2d2810bc22c7fc7b45c29d29121b8b60` | 146 | 0 | 442,991,975 | 3 条 NAV + 3 条 BSP（R657 最终几何/烘焙相对 R631 基线本就升级）变化；138 条不变；元数据重命名规范化 |

- **逐关逐字节核对**：四套 12 张图的 `maps/<map>.bsp` 与 staging BSP 字节数+SHA256 全等（12/12 true），`maps/<map>.nav` 与 `nav/fixed` 全等（12/12 true）；`mission` 文件分别含 `metro`/`maze`/`skyisle`/`city` 三关 `"Map"` 条目（4/4 true）。
- **旧包逐条比对边界**：metro/city 旧包来自 R631 的 `*_r631_campaign.vpk`，与 `build_type_campaign -Name metro/city` 生成的规范名相比，新增 `missions/{metro,city}.txt`、移除旧 `missions/r631_*.txt` 与 ` /readme_install.txt`、` /addoninfo.txt` 更新——均属打包器元数据规范化；剔除这些元数据后，metro 其余非 NAV 内容差异 **0**。city 相对 R631 的 3 条 BSP 差异符合 R657 结构改造与烘焙结果，不属 R659 异常。
- **最终 VPK 路径**：
  - `D:/L4D2_Work/_r659_work/out/out_metro_build_r659/metro_campaign.vpk`
  - `D:/L4D2_Work/_r659_work/out/out_maze_build_r659/maze_campaign.vpk`
  - `D:/L4D2_Work/_r659_work/out/out_skyisle_build_r659/skyisle_campaign.vpk`
  - `D:/L4D2_Work/_r659_work/out/out_city_build_r659/city_campaign.vpk`
- 打包方式：`tool/build_type_campaign.ps1 -ReuseArtifacts -Package -Force`，仅 `-Package` 不安装、不重编译；四套均 exit 0，日志 `_r659_work/logs/package_{metro,maze,skyisle,city}_r659.log`。maze 无需自制 `.assets` 目录（其 VMF 引用 4 材质/8 VTF 全部来自游戏/公共资产解析），staging 已正确跳过可选 assets；metro/skyisle/city staging 分别复制 assets 5/18/32 文件。

## 6. 实机 console 复测

流程：`run_console_retest_r659.py` 临时保管游戏正式 `addons` 13 条目，逐套只装对应 R659 VPK，按 c1→c2→c3 依次 `-novid -condebug +map <map> coop` 启动；出现地图加载标记后等 18 s 进入真实游戏场景，先读 `console.log` 确认 `Missing Hiding Spot=0`、`Corrupt navigation=0`、致命模式为空，再由 `tool/capture-game.ps1` 抓窗口 PNG（不按键盘、不用 setpos、不写游戏 screenshots 目录）；随后再读 console 确认存活且无新增告警。

| 地图 | 耗时 s | load/pre/post | Missing Hiding Spot | Corrupt navigation | 致命模式 | 抓后存活 | 截图字节 | 截图亮度均值/标准差 |
|---|---:|---|---:|---:|---:|---|---:|---|
| metro_c1 | 36.2 | True/True/True | 0 | 0 | 0 | True | 2,202,012 | 134.52/38.08 |
| metro_c2 | 34.0 | True/True/True | 0 | 0 | 0 | True | 2,193,402 | 134.33/38.28 |
| metro_c3 | 34.3 | True/True/True | 0 | 0 | 0 | True | 2,211,537 | 135.62/39.28 |
| maze_c1 | 33.6 | True/True/True | 0 | 0 | 0 | True | 2,358,956 | 99.8/41.11 |
| maze_c2 | 33.5 | True/True/True | 0 | 0 | 0 | True | 2,592,949 | 83.55/41.15 |
| maze_c3 | 33.5 | True/True/True | 0 | 0 | 0 | True | 2,438,188 | 81.07/41.98 |
| skyisle_c1 | 33.0 | True/True/True | 0 | 0 | 0 | True | 1,888,837 | 84.26/33.81 |
| skyisle_c2 | 33.1 | True/True/True | 0 | 0 | 0 | True | 2,231,845 | 104.25/35.24 |
| skyisle_c3 | 33.2 | True/True/True | 0 | 0 | 0 | True | 2,119,188 | 82.61/44.09 |
| city_c1 | 37.1 | True/True/True | 0 | 0 | 0 | True | 2,065,041 | 75.07/36.89 |
| city_c2 | 37.2 | True/True/True | 0 | 0 | 0 | True | 2,137,892 | 73.39/36.53 |
| city_c3 | 36.5 | True/True/True | 0 | 0 | 0 | True | 2,048,851 | 71.24/37.56 |

- **汇总**：12/12 全部 load/pre/post PASS，告警与致命模式全 0，抓图后均存活；总耗时 **415.2 s**；`residual_process=[]`，`addons_held=13`、`addons_restored=13`。
- **目检**：主代理已 Read 12 图拼板 `_r659_work/preview/r659_console_contact_sheet.jpg`，metro 三张为站台/通道瓷砖场景、maze 三张为石墙/砖墙/金属网走廊与路障箱、skyisle 三张为草地/矮墙/空中台地/树木、city 三张为红砖建筑/街道/角色近景，均有完整 HUD 与武器视图模型，非加载画面、非全黑；亮度均值 71.24–135.62、标准差 33.81–44.09，无过暗/纯色（`shot_metrics_r659.json all_ok=true`）。
- 原始截图：`_r659_work/shots/{map}_r659.png`（12 张 1280×720，1,888,837–2,592,949 B）；逐图 console：`_r659_work/logs/console_{map}_r659.log`。日志中额外出现的仅 `SCRIPT PERF WARNING`（毫秒级脚本耗时提示）与 skyisle_c1 一条 `ChromeHTMLController` 已知良性行，无 NAV/资源加载错误。

## 7. 风险、边界与未完成项

- **历史基线包仍是旧内容**：`_r631_pack`、`_r655_work/out_maze_build_r3`、`_r656_work/out_skyisle_build_r656`、`_r657_work/.../gen/patched` 均保留作对照，未原地覆盖；对外使用的 R659 最终包一律指向 `_r659_work/out/out_*_build_r659/*_campaign.vpk`。
- **fresh 测试包无 NAV 历史债**：R650/R652 的四个 fresh 包 `nav_entries=0` 仍在，本轮未处理；它们不是正式 NAV 验收对象。
- **R657 city NAV 历史严口径**：city 主占比 96.73%/97.60%/97.36%，但仍为 85/77/82 连通分量、outside 216/210/183，旧 `nav_gate.json` 因 `comps>8` 的严格口径仍会 FAIL；本轮 only-header 修复不改变拓扑（R657 已披露），主连通率 ≥95% 硬指标满足。
- **实机复测范围**：每张图直接 `+map` 启动并停留 18 s 检查加载/NAV 告警/抓图，不等于整关通关或联机压力测试；R634 历史 c3→credits 512 VPK 限制仍挂账（R635 已用原生 `game_end` 替代）。
- **脚本位置**：本轮新增脚本只放在 `_r659_work`（中文注释），未改仓库工具代码；`tool/nav_prune_orphans.py` 沿用 R658 已提交修复版。
- **提交范围**：仅本地提交本报告与统计 JSON（不 push），不提交 `reports/r148_campaign_*.json` 等未跟踪文件，不提交任何截图/VPK 大文件。

## 8. 验证来源索引与信心指数

- 审计：`_r659_work/logs/nav_audit_r659.json`（33 份修复前逐项指标）；提取：`_r659_work/logs/vpk_extract_r659.json`；修复前后：`_r659_work/logs/nav_prepare_r659.json`、`prune_{metro,maze}_c{1,2,3}.json`；验证：`_r659_work/logs/nav_validate_r659.json`；
- 打包/核验：`_r659_work/logs/stage_packages_r659.json`、`verify_vpk_r659.json`、`package_{metro,maze,skyisle,city}_r659.log`；
- 实机：`_r659_work/logs/console_retest_r659.json`、`console_{12图}_r659.log`、`shot_metrics_r659.json`、`_r659_work/preview/r659_console_contact_sheet.jpg`；
- 统计全量：`reports/r659_nav_integrity_audit_stats.json`（完整 33 审计行、12 修复校验、4 套 VPK 逐条摘要、12 图实机记录）。
- **信心指数：9.5/10**（扣分点：实机为单机短时加载/NAV 告警复测，不含完整通关；fresh 包无 NAV 与 city 严口径多分量等历史债不在本轮范围）。
