# R668：highrise 高楼战役确定性补给、NAV 条纹根因修复与重建交付报告

- 日期：2026-12-28
- 轮次：R668（自动巡航）
- 范围：`highrise` 三关（`highrise_c1/c2/c3`）；与 R667 共用 `highrise` 生成器类型与 `tool/lib/urban_supplies.mjs`，本轮回补高楼三关并替换 `final_packages/highrise_campaign.vpk`
- 结论：**highrise 三关确定性补给 14 件/图（总 19/18/19）、编译/烘焙/NAV/VPK 审计全 PASS、三关 console 实机复测 3/3 PASS、抓图目检正常；用户指出的 NAV 生成期间水平/垂直条纹已完成根因修复（DPI-aware + 客户区断言 1280×720），实测截图干净；`final_packages/highrise_campaign.vpk` 已更新并复核九包 SHA256 0 失配**

## 0. 用户要求 / 主代理裁定 / 子代理建议（区分口径）

- **用户要求**：① 按队列推进 highrise 三关确定性补给、编译、烘焙、NAV、战役包、console 实机复测并更新 `final_packages/highrise_campaign.vpk`；② 每轮自动巡航至少安排一个子代理做一次学习/研究；③ 明确重申“允许 push，之前不是告诉你了吗”，本轮完成隐私复扫后直接 push；④ 对 NAV 生成期间反复出现的水平/垂直条纹明确不满，要求真正解决，不能只用“中间态”解释；⑤ 质量优先、所有代码带中文注释、不设时间与额度上限。
- **主代理裁定**：① 条纹根因裁定为 **150% 缩放桌面上 PowerShell 5.1（DPI-unaware）调用 `SetWindowPos(1280×720)` 被系统虚拟化为 1920×1080 物理客户区**，与引擎 `-w 1280 -h 720` 渲染尺寸不一致导致右侧/底部边缘像素钳制拉伸；修复采用 `SetProcessDPIAware()` + DPI-aware `GetClientRect` 回读断言 `WINDOW_CLIENT=1280x720`，不匹配即中止键控；② 保留加载海报（`LoadingScreen_*`）作为附加体验修复；③ 修复 `-Force` 重建时旧 NAV 的孤立区 id 清单被误挂到新 `nav_generate` 链、把新网删成 42B 空头的事故；④ 修复 PowerShell 5.1 写 cfg 带 UTF-8 BOM 导致 Source 引擎把首行 `//` 注释当命令执行的噪声；⑤ highrise 三关沿用 R667 已定的 7 站 14 件设计与审计口径，本轮不改路线拓扑。
- **子代理建议**（详见 `reports/r668_study_highrise_supply_balance.md`）：官方 VDC / L4D Wiki / 学术资料显示 T2 武器宜在路线前中段且保持间距、补给拾取不应作为垂直上行的主要推力；建议沿用 B1 聚集 ≤6、B2 出生 600u 占比 ≤0.25、B4 fallback/centerline 清单、B5 T2 距离表；报告对旧 highrise 旧包基线、c3 z 值差异、导演数值等标出不确定项与信心 6.5/10。

## 1. 旧基线（R665 highrise BSP 实读）

| 地图 | 旧随机池 `weapon_item_spawn` | `weapon_rifle_spawn` | `weapon_ammo_spawn` | `weapon_pain_pills_spawn` | 保留起点 3 枪 | 原有急救包 | 旧补给实体合计 | 新补给实体合计 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| highrise_c1 | 30 | 5 | 3 | 2 | 3 | 2 | 45 | 19 |
| highrise_c2 | 27 | 5 | 2 | 1 | 3 | 1 | 39 | 18 |
| highrise_c3 | 34 | 5 | 3 | 2 | 3 | 2 | 49 | 19 |

数据来源：`_r668_work/baseline_r665_counts.py` 只读解析 `D:\L4D2_Work\_r665_work\stage\highrise\maps\highrise_c{1,2,3}.bsp`（旧实体总数 773/639/794，BSP 46,023,096 / 42,395,632 / 34,486,240 B）；旧随机池占比 42%~50%（`weapon_item_spawn + weapon_rifle_spawn` / 旧合计 = 35/45、32/39、39/49），实际物资构成不可控。

## 2. 设计与实现

### 2.1 生成器与确定性补给

- 复用 R667 已落地的 `tool/lib/urban_supplies.mjs` 与 `tool/coord2map.mjs` 接线（`opt.gameplay && isCityTheme`）：删除旧随机池 `weapon_item_spawn / weapon_rifle_spawn / weapon_ammo_spawn / weapon_pain_pills_spawn`，保留起点 3 枪与原有急救包，沿 `routePts` 推进线布 7 站×2 件=14 件。
- 每图新增 14 件：自动霰弹枪 1、猎枪 1、沙漠步枪 1、弹药 4、急救包 2、止痛药 1、肾上腺素 1、管状炸弹 2、燃烧瓶 1；其中 11 件点实体生成器带 `spawnflags=2` + `count=1`，3 把 T2 真枪为原生 `weapon_*` 实体。
- 三图 VMF 世界前缀与 R665 highrise 基线逐字节一致（`world_prefix_equal_to_baseline=true`），仅实体段变化，不触碰世界刷体/灯光/地形/随机流。

### 2.2 7 站补给表（与 R667 city 完全一致）

| 站 | 路线目标 frac | 物品 1 | 物品 2 | 设计意图 |
|---:|---:|---|---|---|
| 1 | 0.05 | 弹药 | 管状炸弹 | 第一波压力前的续航与清场 |
| 2 | 0.20 | 自动霰弹枪（T2） | 弹药 | 早中期近战火力回报 |
| 3 | 0.35 | 急救包 | 止痛药 | 中段治疗补给 |
| 4 | 0.50 | 猎枪（T2） | 弹药 | 中段远程火力与弹药 |
| 5 | 0.65 | 急救包 | 燃烧瓶 | 后半程续航与封路投掷物 |
| 6 | 0.80 | 肾上腺素 | 管状炸弹 | 终局前机动与清场 |
| 7 | 0.95 | 沙漠步枪（T2） | 弹药 | 终局前主力步枪收口 |

### 2.3 落点避让与兜底（本轮实际结果，来源 `logs/extra_metrics_r668.json`）

- **c1**：7 站全部常规落点，`fallback=0`、`frac_shift=0`；站距 522.9~523.4u 均匀（路线长 4788.3u，station fracs 0.1722→0.8278）。
- **c2**：站点 4 沿路线前滑 −0.08 到 frac 0.4234（≈558u），站点 5 后滑 +0.065 到 frac 0.6895（≈454u）；`fallback=0`。站距序列 845.2 / 844.5 / **286.1** / **1857.1** / 390.8 / 844.5u（路线长 6979.1u）。
  - 已知风险（如实记录）：c2 路线折线穿过 H 形中空区，站 3→4 仅约 286u、站 4→5 被拉长到 1857u；实际绕行节奏与示意线不一致，留作下一轮“按真实可行走路线重采样站点”的优先项（与 R667 city_c2 同类问题）。
- **c3**：站点 2 两件触发第二层兜底（`fallback=2`）：自动霰弹枪 (-25.53, 104.48, offset 0)、弹药 (-125.78, 170.43, offset 120)，位于中心广场开敞铺装区；其余 6 站常规落点；站距 895.8~896.6u 均匀（路线长 7361.0u）。该两件需下一轮走图复核可达/可见/不压刷体。

### 2.4 量化分布指标（`_r668_work/audit_extra_metrics_r668.py`）

| 地图 | 补给总数（VMF 实查去重） | 512u 窗口最大聚集（红线 ≤6） | 出生 600u 内占比（红线 ≤0.25） | 最近邻二维间距中位数 | fallback 件数 | 中线落点件数 |
|---|---:|---:|---:|---:|---:|---:|
| highrise_c1 | 19 | 5 | 4/19 = 0.2105 | 127.1u | 0 | 4 |
| highrise_c2 | 18 | 4 | 4/18 = 0.2222 | 127.1u | 0 | 3 |
| highrise_c3 | 19 | 4 | 4/19 = 0.2105 | 127.1u | 2 | 4 |

- T2 真枪距出生点距离（`t2_rows`）：c1 自动霰弹 1350.3u / 猎枪 2483.4u / 沙漠步枪 3723.9u；c2 1826.1 / 2872.5 / 5877.8u；c3 1931.1 / 3724.5 / 6170.5u，均沿推进线由前到后递增。
- 补给总数为最终 VMF 实体去重实查；`retained_counts` 为原始保留桶（3 枪 + 原有急救包 2/1/2），`retained_total_counts` 含新增急救包后为 4/3/4。

## 3. 条纹根因定位与修复（本轮核心）

### 3.1 现象与证据

- 用户先后三张桌面截图（`https://aka.doubaocdn.com/s/mYQssUU3xi`、`https://aka.doubaocdn.com/s/s8c4aUN9YS`、`https://aka.doubaocdn.com/s/SiyGQe4ISt`）显示 NAV 生成进度条（Finding hiding spots / Finding encounter spots / Sampling walkable space 等）出现大面积水平/垂直条纹占位。
- 本地实拍证据：`_r668_work/shots/navgen_r668_run2_loading_check.png`（20:32 桌面）、`shots/l4d2_20261228_203310_046.png`（20:33 PrintWindow，**1920×1080**，Finding encounter spots 进度条 + 条纹 + HUD）、`shots_c3check/l4d2_20261228_204215_545.png`（20:42，1920×1080，Sampling walkable space + 条纹）。
- 像素核对：右侧 x≥1280、底部 y≥720 区域为边缘列/行钳制拉伸（右块每行 std≈2、与 x=1278/1279 列差值≈7.8；底块每列 std≈2、与 y=719 行差值≈1.9×）。
- 旧窗口实测（DPI-aware 读取）：`client=1920x1080 window=0,0 1920x1080 dpi=144`。本机桌面物理 2560×1440、缩放 150%（DPI=144）。

### 3.2 根因

- `tool/nav_generate_map.ps1` 由 **Windows PowerShell 5.1（默认 DPI-unaware）** 调用 `NavGen285.SetWindowPos($hwnd, 0, 0, 1280, 720)`；在 150% 缩放下，系统把逻辑坐标 1280×720 虚拟化为 **1920×1080 物理像素客户区**。
- 游戏引擎按启动参数 `-w 1280 -h 720` 只把 3D 场景渲染到左上 1280×720；多出来的右侧 640 列、底部 360 行由最后一行/列像素钳制拉伸，形成用户看到的水平/垂直条纹。
- 正常 console 复测脚本不调用 `SetWindowPos`，窗口物理客户区保持 1280×720，因此 R667 抓图干净；这解释了“只有 NAV 生成时才有条纹”的现象。

### 3.3 修复内容（`tool/nav_generate_map.ps1`，全部带中文注释）

1. `NavGen285` 增加 `SetProcessDPIAware()`（user32.dll）与 `GetClientRect` P/Invoke；脚本启动后、任何窗口坐标操作前调用并记录 `DPI_AWARE_SET=True`。
2. `SetWindowPos(0,0,1280,720)` 后以 DPI-aware 的 `GetClientRect` 回读客户区，日志记录 `WINDOW_CLIENT=<w>x<h>`；**断言必须为 1280×720**，否则抛错中止键控（`游戏窗口客户区为 ... 与引擎渲染尺寸 1280x720 不一致（DPI 虚拟化残留），中止键控以免条纹复发`）。
3. 修复日志写入顺序：`DPI_AWARE_SET` 与 `PROC_PID` 在 `START` 重写日志之后再追加，避免被覆盖丢证。
4. 修复临时 cfg 编码：PowerShell 5.1 的 `Set-Content -Encoding UTF8` 会带 BOM，Source 引擎不剥 BOM、会把首行 `//` 注释当命令执行；改为 `.NET UTF8Encoding($false)` 写无 BOM UTF-8（run3 console 已不再出现 `Unknown command ...` 碎片）。
5. 修复 `-Force` 自动孤立清理误用旧 NAV id 清单：`$Force` 且工程侧已有 `$ProjNav` 时不再自动把旧清单挂到新 `nav_generate` 链，日志 `ORPHAN_SKIPPED_AUTO_FORCE=1`；确需清理必须显式传 `-OrphanIdsFile`。
6. 加载画面附加修复：新增 `tool/make_loading_posters.py`，生成 9 套 `materials/vgui/LoadingScreen_{Bridge,Cruise,Doubao,Highrise,Island,Maze,Metro,Skyisle,Wheat}{,_widescreen}.{vmt,vtf}`（DXT1 1024²，共 36 文件约 12.6 MB）；`nav_generate_map.ps1` 启动前临时部署 `LoadingScreen_Doubao` 与 `missions/navgen_<Map>.txt`（`poster fullscreen=1`），finally 归档到 `D:\L4D2_Work\_navgen_loading_archive\used_<Stamp>`；`build_type_campaign.ps1` / `pack_campaign_vpk.ps1` 在 mission 中写入 poster 并打包对应类型海报（highrise 包新增 `LoadingScreen_Highrise` 4 个文件，VPK 条目 146→150）。

### 3.4 修复验证（run3，最终态）

- 验证命令：`powershell.exe -NoProfile -ExecutionPolicy Bypass -File repo\tool\nav_generate_map.ps1 -Map highrise_c1 -BspPath ...\highrise_c1.bsp -ProjectRoot repo -GameRoot <game> -WaitSeconds 1200 -Force`。
- 日志 `repo/reports/navgen_highrise_c1_20261228-211727.log` 关键行：
  - `START=2026-12-28T21:17:27...`、`PROC_PID=40172`、`DPI_AWARE_SET=True`
  - `ORPHAN_SKIPPED_AUTO_FORCE=1(...)`
  - `WINDOW_CLIENT=1280x720`、`FOREGROUND_OK=True`、`CFG_EXEC_SEEN=True`、`KEY_ECHO_SEEN=True`
  - `NAV_HEADER magic=4277009102 ver=16/0 bsp_size=66659748`、`NAV_GUARD after=6578 pre=6578 sel=220 floor=6358`、`NAV_SAVE_GUARD_PASS`
  - `NAV_SHA=14B44FD0889640E4B25B4B8C6CD1C422AE816F28092B744483EBA0E9080C74FD`、`NAV_HASH_EQUAL=True`、`BSP_HASH_EQUAL=True`、`ADDONS_RESTORED=9`、`LOOSE_CLEANED=4`
- NAV 生成中（`Sampling walkable space...` 进度条）实拍：`_r668_work/shots_fix_verify/navgen_fix_verified_1280x720.png`（1280×720，完整 3D 场景，无任何水平/垂直条纹；同目录另有 `l4d2_20261228_211525_168.png` 干净实拍）。
- 第 2 次验证（21:14）曾因旧自动孤立清理把新网删成 42B 空头而中止：已结束进程、把 9 个 addons `.vpk.navhold` 还原、临时 mission/poster/cfg/loose maps 归档到 `_r668_work/archive_verify_aborted_20261228-211400`（第一次同类归档 `archive_verify_aborted_20261228-205043`）；随后修复脚本并 run3 全链成功，无数据丢失。

## 4. 静态审计、编译与烘焙

### 4.1 VMF 审计（`logs/urban_supply_audit_r668_formal_vmf.json`）

| 地图 | 新增件数 | Must-Exist 检查 | 旧随机两类残留 | 路线最大距离 | 世界前缀与基线 | VMF 字节 | 结论 |
|---|---:|---:|---:|---:|---|---:|---|
| highrise_c1 | 14 | 11 | 0 / 0 | 175.0u | 逐字节一致 | 11,440,633 | PASS |
| highrise_c2 | 14 | 11 | 0 / 0 | 175.0u | 逐字节一致 | 10,784,383 | PASS |
| highrise_c3 | 14 | 11 | 0 / 0 | 175.0u | 逐字节一致 | 12,647,803 | PASS |

三图 `issues=[]`、`all_ok=true`；路线长 4788.3 / 6979.1 / 7361.0u。

### 4.2 BSP 实体审计（`logs/bsp_supply_audit_r668.json`）

| 地图 | 烘焙前 BSP 实体总数 | 补给总数 | 新增/保留预期 | Must-Exist 标记 | 旧随机残留 | 结论 |
|---|---:|---:|---|---:|---:|---|
| highrise_c1 | 746 | 19 | 14 + 起点 3 枪 + 原急救包 2 | 弹药4/管雷2/急救包2/止痛药1/燃烧瓶1/肾上腺素1 | 0 | PASS |
| highrise_c2 | 619 | 18 | 14 + 起点 3 枪 + 原急救包 1 | 同上（11 件） | 0 | PASS |
| highrise_c3 | 763 | 19 | 14 + 起点 3 枪 + 原急救包 2 | 同上（11 件） | 0 | PASS |

### 4.3 编译与 cubemap 烘焙

- 正式编译（`logs/compile_highrise_r668.log`）：三关生成/编译 exit 0；预烘焙 BSP c1 46,816,416 / c2 43,205,000 / c3 35,245,980 B，VMF 字节数见 4.1。
- 烘焙（`logs/bake_highrise_r668.json`，`all_ok=true`，addons 保管/恢复 13/13，残留进程 `[]`，三图 console_has_error 均为 false）：
  - highrise_c1：46,816,416 → **66,659,748 B**（55.0s，PASS）
  - highrise_c2：43,205,000 → **63,048,604 B**（51.4s，PASS）
  - highrise_c3：35,245,980 → **55,089,588 B**（51.4s，PASS）
- 烘焙 console 无 FATAL/Engine Error；仅有已知良性 `Unknown command: building_cubemaps`（脚本探测回显）与历史已知无害行。

## 5. NAV 生成与完整性审计

### 5.1 生成过程

- run2（修复条纹前）完成 c2/c3：c2 30,936,097 B、c3 19,827,577 B；c1 当时沿用 20:10:00 的 16,174,390 B。
- run3（修复条纹后）重跑 c1：21:24:17 落盘 **16,174,400 B**（SHA256 `14b44fd0...80c74fd`），header `bsp_size=66659748` 与最终 BSP 一致；脚本自动恢复 addons 9/9、清理 loose maps/临时 poster、归档到 `used_20261228-211727`。
- 最终 `out_r668/highrise`：highrise_c1.nav 16,174,400 B、highrise_c2.nav 30,936,097 B、highrise_c3.nav 19,827,577 B；游戏 addons 9 个 `.vpk`、`.navhold=0`、无残留游戏进程。

### 5.2 NAV 完整性审计（`logs/nav_audit_r668.json`，重跑后时间 21:25:12）

| 地图 | areas | components | main_share | outside_main | hiding_spots | issues | dangling_spot |
|---|---:|---:|---:|---:|---:|---:|---:|
| highrise_c1 | 6,578 | 86 | 96.66% | 220 | 1,513 | 0 | 0 |
| highrise_c2 | 8,778 | 77 | 97.61% | 210 | 1,820 | 0 | 0 |
| highrise_c3 | 6,940 | 83 | 97.29% | 188 | 1,525 | 0 | 0 |

三图 `bsp_size_mismatch=0`、`dangling_spot_total=0`、`all_pass=true`、`header_bsp_delta=0`。注：`components` 为历史遗留高分量数（与 R667 city / R665 基线同源），由 main_share 门禁把关；c1 重跑后 areas/components/main_share/hiding_spots 与重跑前一致，文件体积仅因引擎序列化差 10 B。

## 6. 打包与 VPK 审计

- 打包命令：`build_type_campaign.ps1 -Type highrise -Name highrise -OutDir ...\out_r668\highrise -ReuseArtifacts -Package -Force`，exit 0（`logs/package_highrise_r668.log`）；三关均 `REUSED`，staging 素材缺失 0（材质引用 51/VMT 51/VTF 76，模型 1/文件 4，脚本 1，资产包 32）。
- 成品：`out_r668/highrise/highrise_campaign.vpk`，**475,585,715 B**，150 条目，SHA256 `d126ef45dba606d8ba465096ef7d0a0b4f4b0fbff16cb1fb408b01475a839464`。
- VPK 审计（`logs/vpk_audit_r668.json`）：`all_ok=true`，150 条目全部 CRC 通过；包含 4 个 BSP（含 credits.bsp 1,398,632 B）与 3 张 NAV，BSP/NAV 长度与磁盘逐一相等：
  - BSP：highrise_c1 66,659,748 / highrise_c2 63,048,604 / highrise_c3 55,089,588
  - NAV：highrise_c1 16,174,400 / highrise_c2 30,936,097 / highrise_c3 19,827,577
  - `addoninfo.txt` 存在，`issues=[]`；相较 R667 146 条目新增 `materials/vgui/loadingscreen_highrise{,_widescreen}.{vmt,vtf}` 4 个加载海报文件（`missions/highrise.txt` 已带 poster 块）。

## 7. Console 实机复测与抓图

- 脚本：`_r668_work/run_console_retest_r668.py`，临时保管全部 13 个正式 addons，只加载新 `highrise_campaign.vpk`；启动前清空并检查 console，加载后等待 18s 预检通过才调用 `tool/capture-game.ps1` 抓窗口图（1280×720，-novid）。
- 结果（`logs/console_retest_r668.json`）：`all_pass=true`，addons 保管 13 / 恢复 13，残留进程 `[]`。

| 地图 | 加载 | 预检 | 抓图后复检 | 用时 | Missing Hiding Spot | Corrupt navigation | 致命告警 | console 行数 | 抓图字节 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| highrise_c1 | PASS | PASS | PASS | 38.8s | 0 | 0 | 0 | 85 | 2,065,874 |
| highrise_c2 | PASS | PASS | PASS | 36.1s | 0 | 0 | 0 | 83 | 2,118,634 |
| highrise_c3 | PASS | PASS | PASS | 36.2s | 0 | 0 | 0 | 86 | 2,062,626 |

- 三图合计 111.1s；`console_bad_final` 均为空。
- 抓图指标（`logs/shot_metrics_r668.json`）：1280×720，平均亮度 74.72 / 77.11 / 73.38，over245 均为 0.0001，`all_ok=true`；拼板 `_r668_work/preview_r668_console_sheet.jpg` 已目检，三图均为真实游戏内 HUD 画面（红砖墙/人行道/角色与手枪正常显示，无黑片/缺图/条纹占位），确认成品 VPK 材质完整。
  - 注：三张 console 抓图位于出生区，未覆盖沿途 7 站补给；补给落点正确性由 VMF/BSP 审计保证，实地拾取走图留待后续。

## 8. final_packages 与校验和

- 旧 R665 highrise 包已备份到 `_r668_work/original/highrise_campaign_r665.vpk`（383,463,426 B，SHA256 `104b095172b62b8fb6ff771968428321b4b7e80d36353b1bfab5206bf712a626`）。
- `final_packages/highrise_campaign.vpk` 已替换为 R668 新包（475,585,715 B，SHA256 `d126ef45dba606d8ba465096ef7d0a0b4f4b0fbff16cb1fb408b01475a839464`）；`README.md` 与 `SHA256SUMS.txt` 已更新（README 标题更新到 R668，highrise 行更新）。
- 复核 `SHA256SUMS.txt` 全部 9 个包：失配 0 个（`sha256sums_entries=9`、`sha256sums_mismatch=[]`）。

## 9. 学习线产物

- 子代理已完成学习报告并复制进仓库：`reports/r668_study_highrise_supply_balance.md`（25,860 B，全中文，含 E1–E9 外部来源 URL 与不确定项；全程只读，未启动游戏、未编译、未改仓库与锁文件）。
- 本轮采纳：高架垂直节奏与补给布点建议用于校验现有 7 站方案；B1 聚集 ≤6、B2 出生 600u 占比 ≤0.25 已量化验证；B4 fallback/centerline 清单、B5 T2 距离表已落 JSON。
- 未采纳/延期：垂直带工程阈值（400–1200u、≤144u/≤288u 落差等）未经实机校准，本轮未改地图结构；整关 BOT 拾取走图仍待后续；报告中列出的旧基线、c3 z 值等不确定项按“标不确定不瞎猜”原则保留。

## 10. 隐私复扫 / 提交 / 边界

- 隐私复扫：`_r668_work/privacy_scan_r668.py` 扫描拟提交的全部文件（4 个脚本 + 报告/统计/学习报告 + 36 个 `materials/vgui/LoadingScreen_*` 海报文件），命中 0（结果见 `logs/privacy_scan_r668.json` 与 `reports/r668_highrise_supplies_stats.json` 的 `audits.privacy`）。
- 提交：仅精确 `git add` 本轮文件，不带既有未跟踪的 `reports/r148_campaign_*.json`、`reports/navgen_highrise_c*.json` 等临时文件；提交信息 `R668: highrise 三关确定性补给、NAV 条纹根因修复与重建战役包`，随后按用户授权 push 到 `jhhjy/l4d2-mapgen`（推送前再次确认无敏感路径/令牌）。
- **边界与下一轮队列建议**：
  1. 本轮未做整关 BOT 全程走图/物资拾取实走；c2 站点 4/5 的 H 形绕行节奏与 c3 站点 2 广场兜底需走图确认；
  2. highrise NAV 分量数 86/77/83 为历史遗留，未纳入本轮修复；
  3. 本轮 console 截图只覆盖出生区，未提供沿途 7 站补给实景截图；
  4. NAV 条纹修复已通过 DPI-aware 断言与实拍验证；后续任何会调用 `SetWindowPos` 的脚本都应复用同样模式（先 `SetProcessDPIAware`，再回读客户区断言），并在 150% 缩放本机保留验证截图。

## 11. 证据文件索引

- 条纹修复前后实拍：`_r668_work/shots_fix_verify/navgen_fix_verified_1280x720.png`、`l4d2_20261228_211525_168.png`；旧条纹证据 `_r668_work/shots/l4d2_20261228_203310_046.png`、`shots_c3check/l4d2_20261228_204215_545.png`
- NAV 生成：`_r668_work/logs/navgen_all_r668_run2.log`、`repo/reports/navgen_highrise_c1_20261228-211727.log`、`nav_audit_r668.json`
- VMF 审计：`_r668_work/logs/urban_supply_audit_r668_formal_vmf.json`
- BSP 审计：`_r668_work/logs/bsp_supply_audit_r668.json`
- 分布补充度量：`_r668_work/logs/extra_metrics_r668.json`
- 编译日志：`_r668_work/logs/compile_highrise_r668.log`
- 烘焙：`_r668_work/logs/bake_highrise_r668.json`、`console_bake_highrise_c{1,2,3}_r668.log`
- 打包：`_r668_work/logs/package_highrise_r668.log`、`vpk_audit_r668.json`
- 实机：`_r668_work/logs/console_retest_r668.json`、`console_highrise_c{1,2,3}_r668.log`、`shot_metrics_r668.json`、`_r668_work/shots/highrise_c{1,2,3}_r668.png`、`_r668_work/preview_r668_console_sheet.jpg`
- 汇总统计：`reports/r668_highrise_supplies_stats.json`
- 学习报告：`reports/r668_study_highrise_supply_balance.md`
- 隐私复扫：`_r668_work/logs/privacy_scan_r668.json`
- 旧包备份：`_r668_work/original/highrise_campaign_r665.vpk`

---

**信心指数：9/10**（静态审计、编译、烘焙、NAV、打包、console 与抓图均有本地 JSON/日志与实机结果佐证；条纹根因有像素级证据与修复后 1280×720 实拍验证；扣 1 分因未做整关 BOT 走图拾取验证，c2 绕行节奏与 c3 广场兜底的实际手感仍需下一轮确认。）