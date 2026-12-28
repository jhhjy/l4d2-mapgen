# R670：city 三关补给贴地与道具避让同步重建、NAV 可达性复核与战役包更新报告

- 日期：2026-12-28（R670 轮，自动巡航）
- 范围：`city_c1` / `city_c2` / `city_c3`（`-Type highrise -Name city`，种子 2001 / 2002 / 3004）
- 性质：**重建并更新 `final_packages/city_campaign.vpk`**；复用 R669 已提交的 `tool/lib/urban_supplies.mjs`，本轮**不改仓库代码**，只新增本报告、统计 JSON 与学习报告。
- 统计口径：本报告全部数字均来自 `_r670_work/logs/` 审计产物与 `repo/reports/r670_city_supplies_stats.json`，来源文件逐项列于 §11。

## 0. 用户要求 / 主代理裁定 / 子代理建议（区分口径）

- **用户要求**：自动巡航按队列推进；只在本机 Windows 执行、本地提交并 push、全部代码带中文注释、质量优先、不设时间与额度上限、技术问题由主代理直接裁定；每轮至少安排一条只读学习线。
- **主代理裁定**：按 `QUEUE.md` 顺序领取 `R670 READY`（city 三关同步重建，P1）；直接复用 R669 已验证的 `urban_supplies.mjs`（全刷体顶面 hull 贴地、道具占位圆盘避让、第四层网格兜底、车道中线末选），不改动世界几何与其余实体；验收沿用 R669 口径，并新增 VMF 逐实体差异核对（只允许 `weapon_*` 的 `origin` 变化）。
- **子代理建议（只读学习线）**：R670 学习报告 `reports/r670_study_city_reachability.md` 预测 city 与 highrise 同源同种子，R669 规则应可复现；提醒 `city_c3` 出生房 NAV 缺口与 `highrise_c3` 同源、应归 R671 一次修两包；建议关注保留实体（屋顶急救包距椅子 31.2u）与 c2 站距失真，均属披露项。

## 1. 背景与基线问题（R667 city 产物）

- R667 的 city 三关与 highrise 共用同一补给模块，停在旧版 `z = H + 8` 口径；R670 开工前用同一贴地审计脚本回测 R667 最终 VMF：city_c1 / c2 / c3 的 `weapon_*` 总数 19 / 18 / 19，**埋地 18 / 18 / 18（合计 54/56）**、`on_surface 0/0/0`、`all_pass=false`（`logs/surface_audit_r667_baseline.json`）。唯一未判埋的 2 件为 c1 / c3 屋顶原有急救包（走 `BELOW` 分支）。
- R667 的世界刷体与其余实体无需改动；R670 冷生成后与 R667 基线逐实体比对（`logs/vmf_diff_r670.json`）：
  - 三图实体段之前的全部行（`versioninfo` / `visgroups` / `world` 世界刷体）**逐字节 SHA256 完全一致**；
  - 实体总数一致（2,065 / 1,764 / 1,967），变动实体全部且仅为 `weapon_*` 的 `origin` 行（19 / 18 / 19 件），`non_supply_changed=0`；
  - 最大平面位移 253.62 / 322.67 / 271.53u；VMF 字节数 11,440,692 / 10,784,438 / 12,647,850（较 R667 各 +59 / +55 / +47 B，来自坐标文本精度变化）。

## 2. 重建与修复（复用 R669 最终 `urban_supplies.mjs`）

- 冷生成命令：`build_type_campaign.ps1 -Type highrise -Name city -OutDir ...\_r670_work\out_r670\city -NoCompile -Force`，exit 0（日志 `logs/city_gen_r670.log`，`##PROG|100|三关战役完成（3/3）`）。
- 贴地：三图 `surface_snap` 扫描 19 / 18 / 19 件，全部 `adjusted_count`（0 件 unchanged / 0 件 unresolved），按真实刷体顶面与各类模型 `hull_min.z` 写成 `z = 顶面 − hull_min.z + 0.25u`。
- 道具避让：三图索引 `prop_*` 实体 1,024 / 831 / 948 个，候选拒绝数 149 / 283 / 69；新增 42 件全部通过 ≥45u 邻近检查。
- 兜底与中线末选：c2 站 4 弹药 1 件走 fallback（offset 231u，沿路径 −7.7u，surface_z 519.41）；c3 站 2 两件走 fallback（offset +30u / −90u，不再落到 0 中线）；每图中线落点 1 件（c1 站 3 急救包、c2 站 2 自动霰弹枪、c3 站 3 止痛药），较 R667 的 4 / 3 / 4 件（合计 10 件）降为 1 / 1 / 1 件（合计 3 件）。

## 3. 最终落点静态审计

### 3.1 VMF 贴地审计（`logs/surface_audit_r670.json`，脚本 `audit_supply_surface_r670.py`）

脚本独立解析 VMF 全部 6,262 / 5,926 / 6,935 个 solid（world + func_detail），按模型 hull 判定埋地：

| 地图 | 补给数 | 埋地 | 贴地 on_surface | 底面间隙范围 | 结果 |
|---|---:|---:|---:|---|---|
| city_c1 | 19 | 0 | 19 | 0.43 ~ 5.85u | PASS |
| city_c2 | 18 | 0 | 18 | 0.43 ~ 5.85u | PASS |
| city_c3 | 19 | 0 | 19 | 0.43 ~ 5.85u | PASS |
| **合计** | **56** | **0** | **56** | — | **ALL_PASS=true** |

### 3.2 道具邻近审计（`logs/prop_proximity_r670.json`，阈值 45u、扫描半径 140u）

| 地图 | prop 实体 | 新增补给最小中心距 | 新增中位距 | 新增 <45u | 全量 <45u | 说明 |
|---|---:|---:|---:|---:|---:|---|
| city_c1 | 1,021 | 59.5u | 67.3u | 0 | 1 | 原有屋顶急救包距椅子 31.2u |
| city_c2 | 829 | 59.3u | 86.9u | 0 | 0 | — |
| city_c3 | 946 | 82.8u | 91.0u | 0 | 1 | 原有屋顶急救包距椅子 31.2u |
| **合计** | **2,796** | **59.3u** | — | **0** | **2** | **all_ok=true**；2 件为保留实体披露项 |

### 3.3 BSP 实体审计（`logs/bsp_supply_audit_r670.json`，烘焙后最终 BSP）

| 地图 | 最终 BSP 字节 | 实体总数 | 补给总数 | 关键稀缺物资校验 | 结果 |
|---|---:|---:|---:|---|---|
| city_c1 | 66,657,492 | 746 | 19 | 急救包 4 / 弹药 4 / 投掷 3 / 止痛 1 / 肾上腺素 1 / T2 3 枪齐 | PASS |
| city_c2 | 63,046,352 | 619 | 18 | 急救包 4 / 弹药 4 / 投掷 3 / 止痛 1 / 肾上腺素 1 / T2 3 枪齐 | PASS |
| city_c3 | 55,087,404 | 763 | 19 | 急救包 4 / 弹药 4 / 投掷 3 / 止痛 1 / 肾上腺素 1 / T2 3 枪齐 | PASS |

三图 `all_ok=true`、`issues=[]`。

### 3.4 分布与车道占用度量（`logs/extra_metrics_r670.json`）

| 地图 | VMF 补给总数 | 512u 聚集峰值 | 出生 600u 内占比 | 最近邻中位距 | fallback | 中线落点 | 站间距（u） |
|---|---:|---:|---:|---:|---:|---:|---|
| city_c1 | 19 | 4 | 4/19 = 0.2105 | 130.0u | 0 | 1 | 523.4×6（首尾 522.9） |
| city_c2 | 18 | 4 | 4/18 = 0.2222 | 130.0u | 1 | 1 | 845.2 / 844.5 / 286.1 / 1857.1 / 390.8 / 844.5 |
| city_c3 | 19 | 4 | 4/19 = 0.2105 | 128.2u | 2 | 1 | 896.6×6（首尾 895.8） |

红线（聚集 ≤6、出生 600u 占比 ≤0.25）全部通过，`all_ok=true`。c2 站距 H 形失真（286.1u / 1857.1u）沿用 R667/R669 披露口径，属后续按真实 NAV 路线重采样范畴，本轮未改设计。

## 4. 编译与 cubemap 烘焙

- 正式编译：`build_type_campaign.ps1 -Type highrise -Name city -OutDir ...\out_r670\city -Compile -Force`，exit 0（`logs/compile_city_r670.log`，`##PROG|100|三关战役完成（3/3）`）。编译后三图 VMF SHA256 与预编译备份逐一相同（`logs/precompile_vmf_sha256_r670.json`、`audit_vmf_diff_r670.py` 复跑全 PASS），确认审计的是同一份 VMF。
- 编译后预烘焙 BSP：46,814,168 / 43,202,756 / 35,243,804 B。
- 烘焙（`logs/bake_city_r670.json`，`all_ok=true`，addons 保管 13 / 恢复 13，残留进程 `[]`，三图 `console_has_error=false`）：

| 地图 | 预烘焙 BSP | 烘焙后 BSP | 用时 | F7 | sample 16/16 | 结果 |
|---|---:|---:|---:|---|---|---|
| city_c1 | 46,814,168 | 66,657,492 | 54.5s | true | true | PASS |
| city_c2 | 43,202,756 | 63,046,352 | 51.9s | true | true | PASS |
| city_c3 | 35,243,804 | 55,087,404 | 51.4s | true | true | PASS |

## 5. NAV 生成与可达性审计

- 生成：`_r670_work/run_navgen_all_r670.ps1` 对最终烘焙 BSP 三图串行执行（每图独立 `nav_generate_map.ps1`，-WaitSeconds 1200），日志 `logs/navgen_all_r670_run.log`：c1 `exit=0 nav_bytes=16,266,431`；c2 `exit=0 nav_bytes=30,937,124`；c3 `exit=0 nav_bytes=19,821,467`，末尾 `ALL_NAVGEN_OK`，无残留进程。
- NAV 完整性审计（`logs/nav_audit_r670.json`）：`all_pass=true`，`issues=[]`、`dangling_spot_refs=0`、`bsp_size_mismatch=0`；三图 areas 6,588 / 8,766 / 6,940，components 86 / 77 / 83，主分量占比 96.66% / 97.60% / 97.29%，hiding spots 1,513 / 1,820 / 1,525。
- NAV 可达性审计（`logs/nav_reachability_r670.json`，脚本 `audit_nav_reachability_r670.py`，同层 |dz|≤32u、邻接 32u、与 `info_player_start` 同连通分量）：

  | 地图 | 补给总数 | NAV 直接验证 | 出生点贴身可达 | 最大 &#124;dz&#124;（NAV 命中项） | 结果 |
  |---|---:|---:|---:|---:|---|
  | city_c1 | 19 | 19 | 0 | 2.80u | PASS |
  | city_c2 | 18 | 18 | 0 | 17.54u | PASS |
  | city_c3 | 19 | 15 | 4 | 4.97u | PASS（4 件出生房例外） |

  合计 56 件：52 件由最终 NAV 直接验证（新增 42/42 全部通过），c1/c2 全部 37 件直接通过；4 件为 c3 出生房的起点三枪与急救包，水平距 `info_player_start` 均 80.0u、表面高差 <16u，按出生点 96u 贴身例外判可达并列入 `spawn_room_nav_gaps`。
- **c3 出生房 NAV 缺口（既有问题，非 R670 引入）**：最终 NAV 与 R667 基线同型，出生房地面未采样，房内仅有 z=667.03 的顶面 area 118（三图 areas 6,940 与 R669 highrise c3 相同）；4 件出生房补给最近命中 area 118，dz 178.03~184.03u、水平距出生点 80.0u。本轮不手改 NAV 拓扑，已由队列 **R671 TODO** 修复并做整关 BOT 实走验证（city_c3 与 highrise_c3 同种子，应一次修两包）。

## 6. 打包与 VPK 审计

- 打包命令：`build_type_campaign.ps1 -Type highrise -Name city -OutDir ...\out_r670\city -ReuseArtifacts -Package -Force`，exit 0（`logs/package_city_r670.log`）；三关状态均 `REUSED`（VMF/BSP 66,657,492 / 63,046,352 / 55,087,404），打包前后 9 个 VMF/BSP/NAV 文件 SHA256 全部未变。
- 成品：`out_r670/city/city_campaign.vpk`，**475,665,903 B**，150 条目，SHA256 `f13dbf33f84e6a0ef65061c5b8e870c6d7798dda9871d694dd5d4b8d98c474d2`。
- VPK 审计（`logs/vpk_audit_r670.json`，`audit_vpk_r670.mjs`）：`all_ok=true`，150 条目 CRC 全通过、`issues=[]`；三关 BSP 66,657,492 / 63,046,352 / 55,087,404 B、NAV 16,266,431 / 30,937,124 / 19,821,467 B 均与磁盘成品长度一致，含 `maps/credits.bsp`。

## 7. Console 实机复测与抓图

- 脚本 `_r670_work/run_console_retest_r670.py`：临时保管全部 13 个正式 addons，只加载新 `city_campaign.vpk`；启动带 `-novid`，先读 console 预检无报错再调用 `tool/capture-game.ps1` 抓窗口图（1280×720）。
- 结果（`logs/console_retest_r670.json`）：`all_pass=true`，三图 load/pre/post 全 true、总用时 109.7 s（37.5 / 36.0 / 36.2 s），`Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad_final=[]`；13 个 addons 全部恢复，残留进程 `[]`。

| 地图 | 加载 | 预检 | 抓图后复检 | 用时 | Missing Hiding Spot | Corrupt navigation | 致命告警 | 抓图字节 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| city_c1 | true | true | true | 37.5s | 0 | 0 | [] | 1,998,097 |
| city_c2 | true | true | true | 36.0s | 0 | 0 | [] | 2,140,128 |
| city_c3 | true | true | true | 36.2s | 0 | 0 | [] | 2,078,160 |

- 抓图指标（`logs/shot_metrics_r670.json`）：`all_ok=true`；三张 1280×720 抓图 mean=81.92 / 74.22 / 74.30、over245=0.0001 / 0.0001 / 0.0001；拼板 `_r670_work/preview_r670_console_sheet.jpg` 已目检，三图为真实游戏内 HUD 画面，无黑片/缺图/条纹。抓图位于出生区，沿途 7 站补给由静态 VMF/BSP/NAV 审计保证，未做整关 BOT 实走与逐件拾取。

## 8. final_packages 与校验和

- 旧 R667 city 包已备份到 `_r670_work/original/city_campaign_r667.vpk`（474,173,228 B，SHA256 `3f0d1a6f886bf839379b2a20ccef63c09a8f7ceab2f47fbe5ca6241b7984d430`，备份完整性校验通过）。
- `final_packages/city_campaign.vpk` 已替换为 R670 新包（475,665,903 B，SHA256 `f13dbf33f84e6a0ef65061c5b8e870c6d7798dda9871d694dd5d4b8d98c474d2`）；`README.md` 与 `SHA256SUMS.txt` 已更新（README 标题到 R670，说明段追加 R670，city 行更新）。
- 复核 `SHA256SUMS.txt` 全部 9 个包：失配 0 个（`sha256sums_entries=9`、`sha256sums_mismatch=[]`）。

## 9. 学习线产物

- 子代理只读学习报告已复制进仓库：`reports/r670_study_city_reachability.md`（33,382 B，全中文，来源清单 `_r670_study/city_supplies_reachability_sources.json` 留在工作目录）；全程只读，未启动游戏、未编译、未改仓库与锁文件，自评信心 8.5/10。
- 关键结论：① city 与 highrise 同生成器、同种子（2001/2002/3004），车道顶面 H+20、人行道/广场铺装带高 14~18u、塔基广场 H+40，旧 `H+8` 必埋；② R667 基线新增 42 件中 7 件中心距 <45u、9 件半径扣减后穿模、10 件落 ±175 人行道带，R669 规则应可修复；③ c3 出生房 NAV 缺口与 highrise c3 同源，R670 预测 `spawn_adjacent_only=4`；④ 预测 R667 基线 NAV 可达 c1 19/19、c2 16/18、c3 14/19，重建后应改善。
- 与本轮实测对照：c1 19/19、c2 18/18、c3 15/19 + 4 出生房例外，学习线对 c1/c3 预测命中；c2 因避让与贴地落点变化，NAV 验证从预测 16/18 提升到 18/18。学习线未建议改动本轮代码，全部提醒项均已纳入披露。

## 10. 隐私复扫 / 提交 / 边界

- 隐私复扫：`_r670_work/privacy_scan_r670.py` 扫描本轮拟提交的 3 个文件（`reports/r670_city_supplies.md`、`reports/r670_city_supplies_stats.json`、`reports/r670_study_city_reachability.md`），命中 0（结果 `logs/privacy_scan_r670.json`）；本轮无代码改动。
- 提交：仅精确 `git add` 上述 3 个文件，不带既有未跟踪的 `reports/r148_campaign_*.json`、`reports/navgen_c*.json` 等临时文件；提交信息 `R670: city 三关补给贴地与道具避让同步重建、NAV 可达性复核与战役包更新`；随后按用户既有授权 push 到 `jhhjy/l4d2-mapgen`（推送前再次确认无敏感路径/令牌）。
- **边界与下一轮队列建议**：
  1. 本轮沿用 R669 的“出生点 96u 贴身例外”口径，`city_c3` 出生房 4 件补给可贴身拾取但房内地面 NAV 仍缺失，BOT 在出生房内寻路会受影响；该项已列 **R671 TODO**（与 highrise_c3 同源，应同轮修复并做整关 BOT 实走验证）；
  2. 本轮未做整关 BOT 实走与逐件拾取；NAV 可达性为最终 NAV area 插值与连通分量静态核对（32u 邻接容差），非实机 TraceLine/BOT 验证；
  3. c2 站 4/5 的 H 形站距失真（286.1u / 1857.1u）与 c3 站 2 两件 fallback 仍存在（已贴地、避开道具并落塔基广场面），需后续按真实 NAV 路径重采样站点；
  4. c1/c3 原有屋顶急救包距椅子 31.2u 为原图保留实体，R669 规则不对保留实体做道具避让，属披露项非回归；若后续要求“全部补给最小 45u”，需另行裁定是否移动原实体；
  5. R670 未改动 `tool/lib/urban_supplies.mjs`，复用 R669 已验证模块；如后续修复 R671 出生房 NAV 涉及导航面片与补给逃逸逻辑，需在 R671 单独立项与复测。

## 11. 证据文件索引

- 冷生成/编译：`_r670_work/logs/city_gen_r670.log`、`compile_city_r670.log`、`compile_city_r670.exit.txt`、`precompile_vmf_sha256_r670.json`
- 静态审计脚本：`_r670_work/audit_supply_surface_r670.py`、`audit_prop_proximity_r670.py`、`audit_bsp_supplies_r670.py`、`audit_extra_metrics_r670.py`、`audit_vmf_diff_r670.py`；结果 `logs/surface_audit_r670.json`、`surface_audit_r667_baseline.json`、`prop_proximity_r670.json`、`bsp_supply_audit_r670.json`、`extra_metrics_r670.json`、`vmf_diff_r670.json`
- 烘焙/NAV：`logs/bake_city_r670.json`、`logs/bake_city_r670_run.log`、`logs/console_bake_city_c{1,2,3}_r670.log`；`_r670_work/run_navgen_all_r670.ps1`、`logs/navgen_all_r670_run.log`、`logs/navgen_city_r670_city_c{1,2,3}.log`、`logs/nav_audit_r670.json`、`logs/nav_reachability_r670.json`
- 打包/VPK：`logs/package_city_r670.log`、`logs/prepackage_artifacts_sha256_r670.json`、`logs/vpk_audit_r670.json`、`_r670_work/audit_vpk_r670.mjs`
- 实机：`logs/console_retest_r670.json`、`logs/console_city_c{1,2,3}_r670.log`、`logs/shot_metrics_r670.json`、`_r670_work/shots/city_c{1,2,3}_r670.png`、`_r670_work/preview_r670_console_sheet.jpg`
- 学习报告：`reports/r670_study_city_reachability.md`（工作目录 `_r670_study/` 另存 sources JSON）
- 汇总统计：`reports/r670_city_supplies_stats.json`；隐私复扫：`_r670_work/logs/privacy_scan_r670.json`；旧包备份：`_r670_work/original/city_campaign_r667.vpk`；final_packages 更新脚本：`_r670_work/update_final_packages_r670.py`

---

**信心指数：8.4 / 10**（高于 7 分不触发低分标注；扣分项：未做整关 BOT 实走与逐件拾取（−0.8）、city_c3 出生房既有 NAV 缺口留待 R671（−0.4）、NAV 可达性为静态 area 连通/插值而非实机 TraceLine（−0.2）、c2 H 形站距与两图 fallback/保留实体近椅子留待后续（−0.2）。）