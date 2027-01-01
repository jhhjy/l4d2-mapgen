# R719：其余主题守点机关 `ForcePanicEvent` 的 0x40 安全闸普查与补强（收口报告）

- 日期：2027-01-01（自动巡航 R719，门禁 token `9fa55afaffa2`）
- 范围：city/highrise（共用 `city_gameplay.nut`）、metro（`metro_gameplay.nut`）、bridge（`bridge_gameplay.nut`）、island/wheat（共用 `outdoor_gameplay.nut`）四套 VScript 与 bridge 三图 BSP/NAV；maze/skyisle/cruise 本轮只读审计、不改机制。
- 结论：**四套脚本 + bridge BSP 补丁落地，六套候选 VPK 重打包并完成 6 场景实机探针（6/6 PASS）与 18 图 console 复测（18/18 PASS）；final_packages 六包与 SHA256SUMS 九包 9/9 已更新。**
- 只读学习线归档：`reports/r719_study_forcepanic_0x40_audit.md`（53,388 B）、`reports/r719_study_sources.json`（174,028 B）；原件在 `D:\L4D2_Work\_r719_study\`。
- 本轮全部新增/修改代码均带中文注释。

---

## 1. 用户要求 / 主代理裁定 / 子代理建议

### 用户要求（自动巡航任务书）
- 先切回本机 Windows 执行门禁；只在本机 Windows 执行、本地提交不推送、所有代码带中文注释、质量优先、不设时间和额度上限、技术问题主代理直接裁定、每轮至少一条只读学习线。
- R719 队列目标：普查其余主题守点机关 `ForcePanicEvent` 的 0x40（`SPAWN_FINALE`）暴露，对确有暴露者落地精确安全闸，至少选暴露最大的族做实机探针（危险区压波→离开→按 ≥3.05s 间隔补发两波→奖励 4 件；无人在 0x40 时正常放波），重打包受影响 VPK、console 复测、更新 `final_packages` 并收口。

### 主代理裁定
1. 四个主题脚本均补安全闸（city/metro 走 `trigger_finale` 地图开关 + 盒表；bridge/outdoor 走运行时锚点选表盒表），统一 `R719_*` 实现与日志标记，不改守点 16s 计时、范围、奖励 4 件与既有系统主题（信标颜色/音效/HUD）。
2. 学习线指出的「bridge 三图 `info_director` 缺 `targetname` 导致 `ForcePanicEvent` 空放」认定为 R698 起历史 P0 缺陷，本轮一并修复生成器与三图 BSP/NAV（仅补实体键与 NAV 头 `bsp_size`，不改几何）。
3. 实机发现 `GetTeam()` 在本机 player 实体不可用（进 catch）后，安全闸的成员筛选补 `IsSurvivor()` 兜底，避免共用 `player` 类名的特感/Tank 误压波次；安全闸之外既有 `PlayerInZone` 旧循环等缺口只记入学习/后续队列，不在本轮扩展改范围。
4. 加入 0.5s「连续安全稳定期」：bridge 补 `targetname` 后首次探针出现同帧传送离开 0x40 立刻放波导致 372 条 `Empty spawn area set`（引擎 `lastKnownArea` 尚未刷新）；要求全员连续离开危险盒 ≥0.5s 再放波后复测清零。
5. island_c1 实机出现的 501 条空刷怪集报错，定位为探针把 host 钉在守点锚点（同时落在起点原生 `trigger_once city_manual_panic → director PanicEvent` 盒内）并强制制造「有人在 0x40」的探针人为竞态；正式地图不删除该原生触发器，只在探针 BSP 副本隔离它后复测通过（静态扫描证实该原生盒与 0x40 盒无重叠，正常推进下安全）。
6. R718 的 cruise 81 盒被学习线复核为「0 漏、过覆盖 0.205%」（安全、不产生漏放），本轮不改 cruise 包，登记为 R720 后续精度项。

### 子代理建议（只读学习线 `R719 安全闸与全图普查`，综合自评 8.5/10）
- 9 套 27 图扫描：除 cruise 外 12 张含 0x40 的图（city/highrise/metro c3 + bridge 3 + island 3 + wheat 3）存在守点机关；守点两波 8s 窗口内除 cruise 外均无人能跑到 0x40（最快 city/highrise 有向最短路 2655.3u/23 跳/10.06–12.07s），真实风险是队友在守点激活前已滞留 0x40 区。
- 逐图盒表：city/highrise 132 盒、metro 69 盒、bridge 1/2/3、island 1/3/2、wheat 2/1/2；合计 1,066,791 个 5u 格点校验 0 漏 0 误、谓词 0 误命中；`GetSpawnAttributes` 在源码快照无 VScript 绑定，按运行期不可用处理。
- 建议用盒表精确闸替换旧无闸行为，并指出四脚本在 team 过滤、节流、奖励顺延、metro 锚点超时/奖励基线等缺口；本轮采纳安全闸、节流、奖励顺延与安全闸内 `IsSurvivor` 过滤，其余记入后续队列。

---

## 2. 审计与盒表（静态）

- 学习线证据：`D:\L4D2_Work\_r719_study\tools\evidence\exposure_r719.json`、`boxes_r719.json`、`boxes_check_r719.json`、`r718box_audit_r719.json`、`scan_r719.json`。
- 27 图 NAV 属性普查 `logs\nav_attr_census_r719.json`：**全 27 图 0 个 0x100（SPAWN_BATTLEFIELD）区**，印证任一幸存者位于 0x40 时 `ForcePanicEvent` 会落入空 battlefield 刷怪集 → `Empty spawn area set` / pending 卡死 / 停刷链（与 R716/R718 实机定位一致）。
- 暴露量化（学习线 `exposure_r719.json`）：

| 图 | 0x40 区 | 起点可达/总 | 有向最短路（跳/长度 u） | 220u/s 时间 |
|---|---:|---:|---|---:|
| city_c3 / highrise_c3 | 243 | 230/243 | 23 跳 / 2655.3 | 12.07s |
| metro_c3 | 171 | 171/171 | 26 跳 / 5072.3 | 23.06s |
| bridge_c1 / c2 / c3 | 1 / 3 / 4 | 1/1、3/3、4/4 | 14/25/13 跳；3413.9/4461.8/3423.1 | 15.52 / 20.28 / 15.56s |
| island_c1 / c2 / c3 | 1 / 3 / 2 | 1/1、3/3、2/2 | 23/22/39 跳；3190.4/3487.9/5543.9 | 14.50 / 15.85 / 25.20s |
| wheat_c1 / c2 / c3 | 2 / 1 / 2 | 2/2、1/1、**0/2** | 7 跳/3349.9、19 跳/4267.0、不可达 | 15.23 / 19.40 / — |
| cruise_c3（对照） | 199 | 199/199 | 8 跳 / 636.6 | 2.89s |

- 盒表（学习线与本轮生成器一致）：city/highrise 共用 132 盒、metro 69 盒、bridge 1/2/3 盒、island 1/3/2 盒、wheat 2/1/2 盒；`logs\boxes_r719.json`、`logs\exposure_r719.json` 归档本轮输入；每张图 5u 网格逐层覆盖校验 0 漏 0 误、0x40 区中心 100% 命中、非 0x40 区中心 0 误命中。
- 地图原生触发器扫描：city/highrise/island/wheat 共 12 图有 `trigger_once city_manual_panic -> director PanicEvent`（出发点附近 ±420u 盒，z 高度各图不同），与 0x40 盒不重叠；`maze_center_panic` 为 `spawn_probe` echo 误报。

---

## 3. 代码改动

### 3.1 四套 VScript（`repo\tool\vscripts\`，已同步候选脚本）
- 统一新增 `R719_*` 常量与函数：`R719_Z_TOL_DOWN=24`、`R719_Z_TOL_UP=72`、`R719_WAVE_GAP=3.05`、`R719_SAFE_SETTLE=0.5`、`R719_SAFE_SINCE=-1`、`R719_LAST_WAVE_AT=-100`（`OnPostSpawn` 重置）；`R719_PointInDangerBox(o)` 盒判定 + `R719_AllSurvivorsOutsideDanger()` 全员检查。
- 放波条件：全员连续离开 0x40 ≥0.5s 且距上一波 ≥3.05s；hold≥1 与 hold≥8 两波用 `else-if` 同 tick 只发一波；奖励 `r719WaitWave2` 最多顺延 3.05s 等第 2 波真实送出。
- 成员筛选：`GetTeam()!=2` 过滤 + `IsSurvivor()` 兜底（本机 `GetTeam()` 实机不可用，探针诊断打印 team=-999 落入 catch 兜底 2；4 名幸存者经实机探针验证通过，特感/Tank 未单独实机测）。
- 选图策略：
  - city/metro：`R719_AllSurvivorsOutsideDanger()` 先查 `Entities.FindByClassname(null,"trigger_finale")`，不存在直接放行（c1/c2 无终局）；c3 用盒表。
  - bridge/outdoor：按运行时锚点坐标与静态锚点表 2u 容差选择 `bridge_c1/c2/c3`、`island_c1/c2/c3`、`wheat_c1/c2/c3` 盒表，打印 `[R719][GUARD] selected=<map> boxes=<n>`；`NO_TABLE` 时退化旧行为（fail-open，不压波）。
- 日志标记：`script_loaded ... r719_guard=0x40boxes wave_gap=3.05 settle=0.5`；IDLE 行追加 `guard_boxes=<N>`。
- 文件大小与 SHA256（`logs\audit_scripts_r719.json` `all_ok=true`）：

| 脚本 | 字节 | SHA256 | 盒数 |
|---|---:|---|---:|
| `city_gameplay.nut`（city/highrise 共用） | 21,344 | `e8ff80f65edaffac0a1174d5c94dc0738ac1b00f4b97812e79ed60c3500502f2` | 132 |
| `metro_gameplay.nut` | 17,072 | `b4a6b5ad0bd206c24c95f5976c0f789f07cee2f3931081750ca0fbacc22fcefd` | 69 |
| `bridge_gameplay.nut` | 17,242 | `c9f9f5601a7810335e8f0276b31ff81d44b64618f572fb048ede93e0b0107390` | 1/2/3（按图） |
| `outdoor_gameplay.nut`（island/wheat 共用） | 16,467 | `f538b5004134d7c44df2071f99efc4bcf50df7dcbdf4bccacc84bc07dfdc83ec` | island 1/3/2、wheat 2/1/2 |

- 生成脚本 `_r719_work\make_r719_scripts.py`、静态审计 `audit_scripts_r719.py`（检查盒表逐项、括号、IsSurvivor、settle、标记、无旧 x>=600、保留 R698/R697 既有修复）。

### 3.2 bridge `info_director targetname` 历史缺陷修复
- 根因：bridge 三图 `info_director` 的 `targetname` 为空（city/metro/island/wheat 为 `director`），R698 起的 `EntFire("director","ForcePanicEvent")` 实际空放；补 `targetname="director"` 后探针首轮即出现真实尸潮，同时暴露了同帧 `lastKnownArea` 竞态（§1 裁定 4）。
- 代码：`repo\tool\make_bridge_alone.py` 生成 `info_director` 时补 `targetname="director"`（中文注释）。
- 既有 BSP/NAV 补丁（避免重编整图改变光照/几何）：`_r719_work\patch_bridge_director_r719.py` 仅改实体 lump（lump 0）补键、重算 NAV 头偏移；`logs\bridge_bsp_patch_r719.json` 审计 `ok=true`。

| 图 | info_director 原点 | BSP 前→后字节 | 变化 lump | NAV 字节/改动字节 | BSP SHA256 | NAV SHA256 |
|---|---|---:|---|---|---|---|
| bridge_c1 | -160 266 -32 | 4,573,203→4,573,227 | [0,35] | 51,483 / 1 | `04fe63360ae52379f51ef5b2efd6b62bf54a4bc5bfbf1a9e9cb9debd54561e01` | `63b77e0970e749e7a56ca3533b94b32b785dda9349368704776b5b0dc4356185` |
| bridge_c2 | 120 266 64 | 5,872,174→5,872,198 | [0,35] | 368,330 / 1 | `5012fd9138a7f87f49dd8a4750d527674b780e6b1e953808b053f03574345c2a` | `054d2eafdb6d6a20b05b5e270375a2ec1b8badf445c6b6639f07a33cb7d6bc8b` |
| bridge_c3 | -160 266 -32 | 4,058,622→4,058,646 | [0,35] | 72,423 / 2 | `ee2ce121c4d324fb882b2a5ba0b3de448aadd1d5efd33717ac8745030927315a` | `f1a8cc3b699cc574394b5b9e050711d1c1df3bad957e63c7fa088e18bfb8bb1d` |

- 变化范围：每图 BSP +24 B，仅 ENTITIES lump（新增 24 字节 `targetname "director"`）与 GAME_LUMP 内部 2 个指向实体的绝对文件偏移随之 +24，其余 lump 逐字节一致；NAV 仅头 `bsp_size`（+12）对齐新 BSP 长度（c1/c2 改 1 字节、c3 因进位改 2 字节），其余 NAV 字节一致。

---

## 4. 实机探针（6/6 PASS）

驱动 `_r719_work\run_mech_r719.py`、探针模板 `r719_mech_probe.tmpl.nut`；结果 JSON `_r719_work\logs\mech_<scenario>_r719.json`，截图 `_r719_work\shots\mech_r719\*.png`（主代理已逐张 Read 目检：可见第一人称画面、HUD 与部分日志，桌面聊天窗遮挡局部游戏窗口）。

| 场景 | 配置/断言 | 波次 hold（1→2） | 间隔 | 两波 6s 感染采样 | 导演阶段行 | 空刷怪/too_soon | 奖励 |
|---|---|---|---:|---|---:|---:|---|
| city_positive | city_c3 无人在 0x40 | 1.0 / 8.0 | 7.0s | 30 / 30 | 2 | 0 / 0 | 4 件 PASS |
| city_gated | city_c3 BOT 钉 0x40 区 888（x_max=3737），hold≈11 释放 | 11.5333 / 14.6667 | 3.1334s | 33 / 33 | 2 | 0 / 0 | 4 件 PASS |
| city_bypass_c1 | city_c1 `trigger_finale=0` 旁路 | 1.0 / 8.0 | 7.0s | 31 / 31 | 2 | 0 / 0 | 4 件 PASS |
| metro_gated | metro_c3 钉 0x40，hold≈11 释放 | 11.5333 / 14.6667 | 3.1334s | 30 / 30 | 2 | 0 / 0 | 4 件 PASS |
| bridge_gated | bridge_c1 `selected=bridge_c1 boxes=1`，hold≈11 释放 | 11.4 / 14.5 | 3.1s | 31 / 31 | 2 | 0 / 0 | 4 件 PASS |
| island_gated | island_c1 `selected=island_c1 boxes=1`，hold≈11 释放（探针副本隔离原生 `city_manual_panic`） | 11.5333 / 14.6667 | 3.1334s | 3 / 31 | 2 | 0 / 0 | 4 件 PASS |

- 所有场景 `script_errors=[]`、`reward_result_pass=true`、`reward_entities=4`、`wave1_fired=wave2_fired=1`；`guard_marker_ok` 与 `wave_gap_marker_ok` 全真。
- city_positive / city_bypass_c1 的 1.0/8.0 基线证明安全闸未改变无危险时的原节奏；city_gated / metro_gated / bridge_gated / island_gated 证明 0x40 有人时压波，离开并满足 0.5s 稳定期与 3.05s 节流后两波补偿式补发。
- island_gated 第一波 6s 感染采样为 3（采样窗内尸潮刚起刷），第二波为 31；导演阶段两次、奖励 4 件、空刷怪 0 均 PASS。

---

## 5. 候选 VPK 18 图 console 复测（18/18 PASS）

- 脚本 `_r719_work\run_console_retest_r719.py`，结果 `logs\console_retest_r719.json`（`all_pass=true`、`maps=18`、`residual_process=[]`、`addons_held=13`、`addons_restored=13`）；截图 `shots\console_r719\<map>_r719.png`（1280×720，18 张，1,669,284–2,469,770 B）；主代理已 Read 18 图拼板（`shots\console_r719\console_r719_contact_sheet.jpg`）逐格目检：全部为正常游戏第一人称/HUD 画面、出生点视角、无黑屏/花屏/缺图。
- 每图断言：加载成功；`r719_guard=0x40boxes wave_gap=3.05 settle=0.5` 标记；`guard_boxes=N` 命中期望（city/highrise 132、metro 69、bridge 1/2/3、island 1/3/2、wheat 2/1/2）；区域模式 `[R719][GUARD] selected=<map> boxes=N` 正确且无 `NO_TABLE`；Missing Hiding Spot=0、Corrupt navigation=0、console 致命错误 0、截图 1280×720。
- 单图耗时 31.9–39.5s（city_c1 39.5 最慢，bridge_c3 31.9 最快）。
- 已知豁免：11 张基线 BSP 自带 1 个旧版 `camera` 实体（`logs\scan_camera_ent_r719.txt` 静态扫描：city c2/c3、highrise c2/c3、metro c1/c2/c3、island c1/c2/c3、wheat c2），引擎仅打印 `Attempted to create unknown entity type camera!` 后继续加载；该行为从 R719 之前即存在，测试器对该精确行单条豁免，其余致命模式保持拦截。

---

## 6. VPK 重打包与 final_packages 收口

- 脚本 `_r719_work\repack_campaigns_r719.mjs`：以 `_r719_work\baseline_final` 的 R718 后正式包为基线，用游戏 `bin\vpk.exe` 重打，`logs\repack_all_r719.json` `all_ok=true`；候选包在 `_r719_work\out_r719\<camp>\<camp>_campaign.vpk`。
- 收口脚本 `_r719_work\update_final_packages_r719.py` 逐项校验脚本审计、bridge 补丁、6 探针、重打包、18 图 console 后更新 `final_packages`、`SHA256SUMS.txt`、`README.md`；`final_packages\SHA256SUMS.txt` 九包 9/9 重新校验通过。

| 战役 | 条目 | 替换件 | 未变条目 | 旧包字节 | 新包字节 | 旧 SHA256 | 新 SHA256 |
|---|---:|---:|---:|---:|---:|---|---|
| city | 151 | 1 脚本 | 150 | 475,725,049 | 475,735,978 | `e5d99380ea0c8848059dee9d8d3cc6a0295a260aeb8b5785a996329bf34cd33b` | `5187055dab44421d54f1b436c3510cd39a3ceb67367327286358dad896e48cae` |
| highrise | 151 | 1 脚本 | 150 | 475,732,030 | 475,742,959 | `9219b110da86c553683568364a83c7371994458002bc0a3ff4aaed341e426a4a` | `9d1b295642912e5bc880385dfde8b4ff32c0f518be08f2d85c9a4db0aa2ccfee` |
| metro | 92 | 1 脚本 | 91 | 116,192,318 | 116,199,881 | `44eb94e96db1d0c1bd96ed029b78641c071fff0fd7e8ff54832ebd7d2b7d08ba` | `769047f2bc1747e8203f1241288476ab7ce34d6b21d9d2f8ae88e1eefc4aeabf` |
| bridge | 28 | 7（脚本 + 3 图 BSP/NAV） | 21 | 51,629,293 | 51,634,392 | `37ba932ecbdb0c86b3463bc71558164f9700a813af6a5b1b648ff2ad576c2c43` | `93718dd2324c027d787bed37f024d64eece97af25aff15a548229a969b654ace` |
| island | 66 | 1 脚本 | 65 | 232,530,972 | 232,536,444 | `8848b52329314d0243d10d27a59b13892763d8e1810dac4e2d9fab805a50e761` | `01335608aee9a622275aa7651bd507d8436207725b85183fda4e31afb4148529` |
| wheat | 75 | 1 脚本 | 74 | 203,382,960 | 203,388,432 | `6c894b4d3d379579e0e1f5e62727a30891248881257d7a42eba805cd91b6676b` | `72e53174f21b0601ad7689b759296a39314e23d438071e38c2af716cd2dc1677` |

- 未改动的三套正式包保持 R718/R712/R717 状态：cruise 48,066,670 B `719f91ad…`、maze 106,221,485 B `2bba92c9…`、skyisle 27,802,242 B `a238efb3…`；九包全部 `.vpk` 条目 CRC 校验通过，替换条目与候选脚本/补丁产物逐字节一致、未替换条目逐字节一致。
- `final_packages\README.md` 标题更新为 `2027-01-01 R719 后`，追加 R719 总述段，六套表格行更新为 R719 新字节/新 SHA/说明。

---

## 7. 产物与证据清单

- 工作目录 `D:\L4D2_Work\_r719_work\`：
  - 生成/审计：`make_r719_scripts.py`、`audit_scripts_r719.py`、`candidate_scripts\`、`logs\audit_scripts_r719.json`、`logs\gen_scripts_r719.json`、`logs\boxes_r719.json`、`logs\exposure_r719.json`。
  - bridge：`prepare_baseline_and_bridge_r719.py`、`patch_bridge_director_r719.py`、`bridge_orig\`、`bridge_patched\`、`logs\bridge_bsp_patch_r719.json`、`logs\baseline_r719.json`。
  - 实机：`run_mech_r719.py`、`r719_mech_probe.tmpl.nut`、`logs\mech_*_r719.json`、`logs\mech_*_console_r719.log`、`shots\mech_r719\*.png`。
  - 重打包/收口：`repack_campaigns_r719.mjs`、`logs\repack_<camp>_vpk_r719.json`、`logs\repack_all_r719.json`、`run_console_retest_r719.py`、`logs\console_retest_r719.json`、`shots\console_r719\`、`update_final_packages_r719.py`、`logs\final_update_r719.json`。
  - 原生触发/camera 审计：`scan_native_panic_r719.py`、`native_panic_overlap_r719.py`、`scan_camera_ent.py`、`locate_native_panic.py`、`nav_attr_census_r719.py` 及对应 `logs\*.json`。
- 学习线：`D:\L4D2_Work\_r719_study\`（study.md、sources.json、tools\、probes\）；已归档为 `repo\reports\r719_study_forcepanic_0x40_audit.md`、`r719_study_sources.json`。

---

## 8. 残余与后续（已登记 QUEUE R720 TODO）

1. **R718 cruise 81 盒过覆盖 0.205%**：学习线复核 0 漏但面积多 17,500 u²（3 组同层相邻 y 带错并）；已给 85 盒精确表（面积对账 0 多 0 漏），建议 cruise 工作线替换并同步 `mechanisms.mjs` 注释，再重打 cruise 包与 console 复测。
2. **非安全闸循环的成员过滤**：city/metro 既有 `PlayerInZone`/`PlayerInReward` 等旧代码仍无 team 过滤；bridge/outdoor 既有 `GetTeam()!=2` 分支在本机 `GetTeam()` 不可用时 catch 兜底 2；cruise/skyisle 的 `CruisePlayerInZone`/`SkySealHasPlayer` 也未过滤。建议后续统一改用 `IsSurvivor()` 兜底（本轮不改 cruise/skyisle 与旧循环）。
3. **metro 既有缺口**：锚点缺失无 10s `DISABLED` 兜底（永远 0.15s 空转）；奖励验收无基线（半径内 6 类补给 `n>=4` 可能被既有物资虚增），建议抄 city 的 `BASE_REWARD` 差值或 bridge 点名口径。
4. **island_c1 起点原生 `city_manual_panic`**：正常推进顺序下其 ±420u 盒与 0x40 盒不重叠；本轮仅在探针 BSP 副本隔离，未改正式地图；若未来调整出发点/0x40 区需重新核对不重叠。
5. **skyisle `info_director` 同样缺 `targetname`**：但 skyisle 无守点 `ForcePanicEvent` 调用且无 0x40，本轮未改；若未来给 skyisle 增加 ForcePanicEvent 机关需先补 `targetname="director"`。
6. **wheat_c3 两个 0x40 区为 NAV 孤岛**：静态不可达、守点高度带也判不进，盒表保留覆盖以呼应 NAV 属性；不构成暴露，仅披露。
7. **特感/Tank 过滤未单独实机测**：`IsSurvivor()` 仅对 4 名幸存者经探针验证；`GetTeam()` 本机不可用已由 catch 兜底。
8. **R706 视频精看仍在队列**：等待 2027-01-01 14:00 后下载窗口；R634 历史 BLOCKED 保留。

---

## 9. 信心指数

| 结论块 | 分数 | 依据/扣分 |
|---|---|---|
| 盒表与暴露审计 | 8.5/10 | 5u 网格 0 漏 0 误、区中心谓词全对、数字可复算；扣分：路径为区中心折线近似 |
| 四脚本安全闸实现与静态审计 | 9/10 | 静态审计全过、与 R718 同构、6 场景实机探针全 PASS；扣分：特感/Tank 过滤未单独实机测 |
| bridge `info_director` 补丁 | 9/10 | 补丁仅改实体键与 NAV 头 +24 B、其余 lump/NAV 逐字节一致、探针实测真实生效、console 3/3 PASS |
| 18 图 console 与 6 套 VPK 收口 | 9.5/10 | 18/18 PASS、九包 9/9 SHA、条目逐字节一致、截图拼板目检正常、无残留进程 |
| 残余风险披露完整性 | 8.5/10 | 学习线缺口、原生触发器、camera 既有告警、R718 过覆盖均已登记；扣分：部分后续项需实机再验 |
| **综合** | **9/10** | ≥7，不触发低信心标注 |

*报告生成：主代理；所有数字取自本轮 JSON 证据文件与源码逐行核对。*
