# R667：city 城市类确定性补给与平衡精修报告

- 日期：2026-12-28
- 轮次：R667（自动巡航）
- 范围：`city` 三关（`city_c1/c2/c3`）；`highrise` 使用同一个 `highrise` 生成器类型与 `urban_supplies.mjs`，但本轮只重建并交付 `city_campaign.vpk`，`highrise_campaign.vpk` 仍为 R665 旧包
- 结论：**city 三图确定性补给落地、VMF/BSP/NAV/VPK 审计全 PASS、三图 console 实机复测 3/3 PASS、抓图目检正常；`final_packages/city_campaign.vpk` 已更新并复核九包 SHA256 0 失配**

## 0. 用户要求 / 主代理裁定 / 子代理建议（区分口径）

- **用户要求**：① 补城市类（city/highrise）玩法补给与平衡，解决旧版随机池导致物资不可控；② 每轮自动巡航至少安排一个子代理学习/研究一次并产出可复用学习记录；③ 质量优先；④ 本地提交后，完成隐私复扫即可 push 到 GitHub。
- **主代理裁定**：① 本轮交付范围定为 city 三关 + `city_campaign.vpk`，highrise 旧包保留待下一轮重建；② 每图 7 站 14 件确定性补给，保留起点 3 枪与原有安全屋/关卡急救包，新补给总数 c1/c2/c3 = 19/18/19；③ 点实体生成器（弹药/投掷物/药品/新增急救包）统一 `spawnflags=2` + `count=1`，3 把 T2 真枪用原生 `weapon_*` 实体且不写这些键；④ 只改 VMF 实体层，不动世界刷体/随机流；⑤ c2 沿推进线滑动避开 H 形切口，c3 站点 2 在中心广场预留 AABB 走第二层兜底；⑥ 本轮先以静态审计 + NAV + console + 抓图验收，不做整关 BOT 物资拾取实走。
- **子代理建议**（详见 `reports/r667_study_city_supply_balance.md`）：官方 wiki 与三方经验显示 T2 武器宜在路线前中段且保持间距、补给密度上下限可量化；建议补 B1–B8 指标（512u 聚集 ≤6、出生 600u 占比 ≤0.25、最近邻间距、fallback 清单等）。本轮已落 B1/B2/metrics JSON，并保留其关于“c2 H 形示意图路线需真实可行走路线重采样”的风险提示作为后续工作。

## 1. 旧基线（R659 city BSP 实读）

| 地图 | 旧随机池 `weapon_item_spawn` | `weapon_rifle_spawn` | `weapon_ammo_spawn` | `weapon_pain_pills_spawn` | 保留起点 3 枪 | 原有急救包 | 旧补给实体合计 | 新补给实体合计 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| city_c1 | 30 | 5 | 3 | 2 | 3 | 2 | 45 | 19 |
| city_c2 | 27 | 5 | 2 | 1 | 3 | 1 | 39 | 18 |
| city_c3 | 34 | 5 | 3 | 2 | 3 | 2 | 49 | 19 |

数据来源：`_r667_work/make_stats_r667.py` 通过 `srctools.bsp.BSP` 直接读取 `D:\L4D2_Work\_r659_work\out\out_city_build_r659\city_c{1,2,3}.bsp` 计数，写入 `reports/r667_city_supplies_stats.json` 的 `baseline_r659`。

旧问题：约 53%~63% 的补给实体来自导演随机池（`weapon_item_spawn`）或随机步枪生成器（`weapon_rifle_spawn`），实际武器/弹药/药品构成不可控；急救包偏少，T2 武器没有稳定的路线节奏。

## 2. 设计与实现

### 2.1 代码改动

- 新增 `tool/lib/urban_supplies.mjs`（全中文注释）：
  - 仅 `opt.gameplay && isCityTheme` 生效（city/highrise 同一生成器类型）；
  - 删除旧随机补给池 `weapon_item_spawn / weapon_rifle_spawn / weapon_ammo_spawn / weapon_pain_pills_spawn`；
  - 保留 `weapon_smg_spawn / weapon_pumpshotgun_spawn / weapon_pistol_spawn / weapon_first_aid_kit_spawn`；
  - 在 VMF 序列化前做实体层后处理，不触碰世界刷体、灯光、地形、随机流；
  - 沿 `routePts` 推进线（从离出生点最近节点 `route[1]` 起算）布 7 站、每站 2 件，共 14 件；
  - `nearestWalkableFrac` 在目标 frac 附近 ±0.12 滑动寻找可玩区落点，`findSpot` 三层兜底（常规 → 跳过中心广场预留 AABB 的 `inBuilding` → 中线兜底），返回 `{spot, diag}`；
  - 每件落点 `H+8`，与已有补给/起点/终点保持间距，距离推进线最大 175u（红线 260u）；点实体不产生固体碰撞，不改变 NAV 拓扑。
- `tool/coord2map.mjs`：+11 行，接入 `applyUrbanSupplyPlan`，并在 `.gen.stats.json` 白名单写入 `urbanSupplyPlan`。

### 2.2 7 站补给表（每图完全一致）

| 站 | 路线目标 frac | 物品 1 | 物品 2 | 设计意图 |
|---:|---:|---|---|---|
| 1 | 0.05 | 弹药 | 管状炸弹 | 第一波压力前的续航与清场 |
| 2 | 0.20 | 自动霰弹枪（T2） | 弹药 | 早中期近战火力回报 |
| 3 | 0.35 | 急救包 | 止痛药 | 中段治疗补给 |
| 4 | 0.50 | 猎枪（T2） | 弹药 | 中段远程火力与弹药 |
| 5 | 0.65 | 急救包 | 燃烧瓶 | 后半程续航与封路投掷物 |
| 6 | 0.80 | 肾上腺素 | 管状炸弹 | 终局前机动与清场 |
| 7 | 0.95 | 沙漠步枪（T2） | 弹药 | 终局前主力步枪收口 |

每图新增 14 件：自动霰弹枪 1、猎枪 1、沙漠步枪 1、弹药 4、急救包 2、止痛药 1、肾上腺素 1、管状炸弹 2、燃烧瓶 1。其中 11 件点实体生成器带 `spawnflags=2`、`count=1`；3 把 T2 真枪为原生武器实体（kv 为空，引擎口径）。

### 2.3 落点避让与兜底（本轮实际结果）

- c1：7 站全部常规落点，`frac_shift=0`，`fallback=0`；站点间距 522.9~523.4u，节奏均匀。
- c2：站点 4 目标 frac 落在 H 形不可玩切口，沿路线前滑 −0.08 到 frac 0.4234；站点 5 后滑 +0.065 到 frac 0.6895；`fallback=0`。
  - **已知风险（如实记录）**：c2 的 `route` 折线是穿过 H 形中空区的示意线，沿折线算出的站点间距为 286.1u（站 3→4）、1857.1u（站 4→5）；实际步行需绕 H 形缺口，空间节奏与示意线长度不一致。本轮不改路线拓扑，留作下一轮“按真实可行走路线重采样站点”的优先项。
- c3：站点 2 的滑动候选都撞上中心广场预留 AABB，触发第二层兜底，2 件落在广场地面（坐标约 (-25.5,104.5)、(-125.8,170.4)，z=488）；`fallback=2`，其余 6 站常规落点；站点间距 895.8~896.6u，均匀。
  - 该两件位于中心广场开敞铺装区，未进入塔体刷体；本轮 console 只验证到出生区，未做实地拾取走图，仍列入下一轮走图核验清单。

### 2.4 量化分布指标（补充审计，`_r667_work/audit_extra_metrics_r667.py`）

| 地图 | 补给总数（VMF 实查去重） | 512u 窗口最大聚集（红线 ≤6） | 出生 600u 内占比（红线 ≤0.25） | 最近邻二维间距中位数 | fallback 件数 | 中线落点件数 |
|---|---:|---:|---:|---:|---:|---:|
| city_c1 | 19 | 5 | 4/19 = 0.2105 | 127.1u | 0 | 4 |
| city_c2 | 18 | 4 | 4/18 = 0.2222 | 127.1u | 0 | 3 |
| city_c3 | 19 | 4 | 4/19 = 0.2105 | 127.1u | 2 | 4 |

说明：补给总数为最终 VMF 实体去重实查，不是“保留桶 + 新增 14”的重复口径；`retained_count` 的原始保留数 c1/c2/c3 = 5/4/5（3 枪 + 急救包 2/1/2），`urban_supply_audit_r667_formal_vmf.json` 已修正为 `retained_counts`（原始保留）+ `retained_total_counts`（含新增急救包）双口径。

## 3. 静态审计与编译

### 3.1 VMF 审计（`logs/urban_supply_audit_r667_formal_vmf.json`）

| 地图 | 新增件数 | Must-Exist 检查 | 旧随机两类残留 | 路线最大距离 | 世界前缀与 R659 基线 | VMF 字节 | 结论 |
|---|---:|---:|---:|---:|---|---:|---|
| city_c1 | 14 | 11 | 0 / 0 | 175.0u | 逐字节一致 | 11,440,633 | PASS |
| city_c2 | 14 | 11 | 0 / 0 | 175.0u | 逐字节一致 | 10,784,383 | PASS |
| city_c3 | 14 | 11 | 0 / 0 | 175.0u | 逐字节一致 | 12,647,803 | PASS |

三图均 `issues=[]`；说明仅实体段变化，世界刷体/地形/灯光未改。

### 3.2 BSP 实体审计（`logs/bsp_supply_audit_r667.json`）

| 地图 | 实体总数 | 补给总数 | 新增/保留预期 | Must-Exist 标记 | 旧随机残留 | 结论 |
|---|---:|---:|---|---:|---:|---|
| city_c1 | 746 | 19 | 14 + 起点 3 枪 + 原急救包 2 | 弹药4/管雷2/急救包2/止痛药1/燃烧瓶1/肾上腺素1 | 0 | PASS |
| city_c2 | 619 | 18 | 14 + 起点 3 枪 + 原急救包 1 | 同上（11 件） | 0 | PASS |
| city_c3 | 763 | 19 | 14 + 起点 3 枪 + 原急救包 2 | 同上（11 件） | 0 | PASS |

### 3.3 编译与 cubemap 烘焙

- 正式编译：`build_type_campaign.ps1 -Type highrise -Name city -OutDir ...\out_r667\city -Compile -Force`，exit 0（`logs/compile_city_r667.log`）。
- 预烘焙 BSP → 烘焙后 BSP（`logs/bake_city_r667.json`，addons 保管/恢复 13/13，无残留进程）：
  - city_c1：46,814,108 → 66,657,432 B（52.9s，PASS）
  - city_c2：43,202,704 → 63,046,300 B（51.9s，PASS）
  - city_c3：35,243,756 → 55,087,356 B（51.9s，PASS）
- 烘焙 console 三图无 FATAL/Engine Error；仅有历史已知良性的 `Can't load skybox file sky_city_night2_hdr`；cubemap 审计三图 CUBEMAPS count=16 / sizes={8:16}，bad_vtf_magic=0。

## 4. NAV 生成与完整性审计

### 4.1 NAV 生成过程（如实记录异常与恢复）

- 首次批量脚本因 PowerShell 5.1 `$ErrorActionPreference='Stop'` 把子进程 stderr（游戏 breakpad 提示）当成终止错误，父脚本退出但残留游戏进程占句柄，addons 9 个 `.vpk.navhold` 未恢复；已结束残留进程、把 9 个 VPK 改回 `.vpk`、把松散地图/cfg 移入 `_r667_work/archive_loose_r667_navabort/`，未永久删除任何文件。
- 修正脚本后重跑：c1 在 420s 等待内完成；c2 首次 420s 预计超时，主代理提前中止并在把 `-WaitSeconds` 提升到 1200s 后重跑完成；c3 同样在 1200s 内完成。最终 `run_navgen_all_r667.ps1` 输出 `ALL_NAVGEN_OK`，三图 navhold 计数 0、无残留游戏/编译进程。
- 结果（`out_r667/city`）：city_c1.nav 16,174,390 B；city_c2.nav 30,936,097 B；city_c3.nav 19,821,512 B。

### 4.2 NAV 完整性审计（`logs/nav_audit_r667.json`）

| 地图 | areas | components | main_share | hiding_spots | issues | dangling_spot |
|---|---:|---:|---:|---:|---:|---:|
| city_c1 | 6,578 | 86 | 96.66% | 1,513 | 0 | 0 |
| city_c2 | 8,778 | 77 | 97.61% | 1,820 | 0 | 0 |
| city_c3 | 6,940 | 83 | 97.29% | 1,525 | 0 | 0 |

三图 `bsp_size_mismatch=0`、`dangling_spot_total=0`、`all_pass=true`。注：新增补给是点实体，不改 NAV 拓扑；`components` 为历史遗留的高分量数（R659 基线同样存在，严格口径下由 main_share 通过本审计门禁），后续如升级连通分量红线需单独立项修复几何。

## 5. 打包与 VPK 审计

- 打包命令：`build_type_campaign.ps1 -Type highrise -Name city -OutDir ...\out_r667\city -ReuseArtifacts -Package -Force`，exit 0（`logs/package_city_r667.log`）；复用三张烘焙后 BSP 与三张新 NAV，打包 staging 素材缺失 0。
- 成品：`out_r667/city/city_campaign.vpk`，**474,173,228 B**，146 条目，SHA256 `3f0d1a6f886bf839379b2a20ccef63c09a8f7ceab2f47fbe5ca6241b7984d430`。
- VPK 审计（`logs/vpk_audit_r667.json`）：`all_ok=true`，146 条目全部 CRC 通过；包含 4 个 BSP（含 credits.bsp）与 3 张 NAV，BSP/NAV 长度与磁盘逐一相等：
  - BSP：city_c1 66,657,432 / city_c2 63,046,300 / city_c3 55,087,356
  - NAV：city_c1 16,174,390 / city_c2 30,936,097 / city_c3 19,821,512
  - `addoninfo.txt` 存在，`issues=[]`。

## 6. Console 实机复测与抓图

- 脚本：`_r667_work/run_console_retest_r667.py`，临时保管全部 13 个正式 addons，只加载新 `city_campaign.vpk`；启动前先清空并检查 console，加载后等待 18s 预检，通过后才调用 `tool/capture-game.ps1` 抓窗口图。
- 结果（`logs/console_retest_r667.json`）：`all_pass=true`，addons 保管 13 / 恢复 13，残留进程 `[]`。

| 地图 | 加载 | 预检 | 抓图后复检 | 用时 | Missing Hiding Spot | Corrupt navigation | 致命告警 | 抓图 |
|---|---|---|---:|---:|---:|---:|---:|---|
| city_c1 | PASS | PASS | PASS | 38.8s | 0 | 0 | 0 | 2,067,229 B |
| city_c2 | PASS | PASS | PASS | 37.0s | 0 | 0 | 0 | 2,117,059 B |
| city_c3 | PASS | PASS | PASS | 36.3s | 0 | 0 | 0 | 2,064,063 B |

- 三图合计 112.1s；console 行数 85/83/86；`console_bad_final` 均为空。
- 抓图指标（`logs/shot_metrics_r667.json`）：1280×720，平均亮度 74.53/69.08/73.10，over245 均为 0.0001，`all_ok=true`；拼板 `_r667_work/preview_r667_console_sheet.jpg` 已 Read 目检，三图均为真实游戏内 HUD 画面（砖墙、人行道、角色与手枪正常显示，无黑片/缺图/条纹占位），确认成品 VPK 材质完整。
  - 注：三张抓图均位于出生安全屋视角，未覆盖沿途 7 站补给；补给落点正确性由 VMF/BSP 审计保证，实地拾取走图留待后续。

## 7. final_packages 与校验和

- 旧 R659 city 包已备份到 `_r667_work/original/city_campaign_r659.vpk`（447,720,348 B，SHA256 `cb8e7a70a4a55337da35b11fe7a18f9b2d2810bc22c7fc7b45c29d29121b8b60`）。
- `final_packages/city_campaign.vpk` 已替换为 R667 新包（474,173,228 B，SHA256 `3f0d1a6f...984d430`）；`README.md` 与 `SHA256SUMS.txt` 已更新。
- 复核 `SHA256SUMS.txt` 全部 9 个包：失配 0 个，9 条全部匹配。

## 8. 学习线产物

- 子代理已完成学习报告并复制进仓库：`reports/r667_study_city_supply_balance.md`（含官方 wiki、三方经验、社区量化门槛与外部来源 URL）。
- 本轮采纳：B1 聚集 ≤6、B2 出生 600u 占比 ≤0.25 已量化验证；B4 centerline 清单、fallback 清单已落 JSON；B5 T2 距离检查已落表；B8 仍待整关走图。
- 未采纳/延期：按真实可行走路线重采样站点（涉及路线拓扑，改 VMF 与重编译，非本轮最小改动范围）；c3 广场两件补给改到广场边缘；整关 BOT 拾取走图。

## 9. 隐私复扫 / 提交 / 边界

- 隐私复扫：① `_r667_work/privacy_scan_r667.py` 扫描 5 个拟提交文本文件（`tool/lib/urban_supplies.mjs`、`tool/coord2map.mjs`、`reports/r667_city_supplies.md`、`reports/r667_city_supplies_stats.json`、`reports/r667_study_city_supply_balance.md`），命中 0（`logs/privacy_scan_r667.json`）；② 额外用 `privacy_scan_unpushed_r667.py` 扫描 `origin/main..HEAD` 未推送 14 个提交涉及 69 个当前文件及全部提交新增行，命中 0（`logs/privacy_scan_unpushed_r667.json`），确认本次 push 不会带出本机用户名路径或令牌。
- 提交：仅精确 `git add` 本轮 5 个文件；不带既有未跟踪的 `reports/r148_campaign_*.json` 与 navgen 临时 json；提交后按用户授权 push 到 `jhhjy/l4d2-mapgen`（推送前会再次确认无敏感路径/令牌）。
- **边界与下一轮队列建议**：
  1. 本轮未重建 `highrise_campaign.vpk`（仍为 R665 旧包）；代码已对 highrise 生效，建议下一轮 R668 直接复用流程重建 highrise 三图并交付新包；
  2. 未做整关 BOT 全程走图/物资拾取实走；c2 站点 4/5 的 H 形绕行节奏与 c3 站点 2 广场兜底需走图确认；
  3. city NAV 分量数 86/77/83 为历史遗留，未纳入本轮修复；
  4. 本轮截图只覆盖出生区，未提供沿途 7 站补给实景截图。

## 10. 证据文件索引

- VMF 审计：`D:\L4D2_Work\_r667_work\logs\urban_supply_audit_r667_formal_vmf.json`
- BSP 审计：`D:\L4D2_Work\_r667_work\logs\bsp_supply_audit_r667.json`
- 分布补充度量：`D:\L4D2_Work\_r667_work\logs\extra_metrics_r667.json`
- 编译日志：`D:\L4D2_Work\_r667_work\logs\compile_city_r667.log`
- 烘焙：`D:\L4D2_Work\_r667_work\logs\bake_city_r667.json`、`console_bake_city_c{1,2,3}_r667.log`
- NAV：`D:\L4D2_Work\_r667_work\logs\nav_audit_r667.json`、`navgen_all_r667_run3.log`、`D:\L4D2_Work\repo\reports\navgen_city_c{1,2,3}_20261228-*.log`
- 打包：`D:\L4D2_Work\_r667_work\logs\package_city_r667.log`、`vpk_audit_r667.json`
- 实机：`D:\L4D2_Work\_r667_work\logs\console_retest_r667.json`、`console_city_c{1,2,3}_r667.log`、`shot_metrics_r667.json`、`_r667_work\shots\city_c{1,2,3}_r667.png`、`_r667_work\preview_r667_console_sheet.jpg`
- 汇总统计：`reports/r667_city_supplies_stats.json`
- 学习报告：`reports/r667_study_city_supply_balance.md`
- 隐私复扫：`D:\L4D2_Work\_r667_work\logs\privacy_scan_r667.json`
- 旧包备份：`D:\L4D2_Work\_r667_work\original\city_campaign_r659.vpk`

---

**信心指数：9/10**（静态审计、编译、烘焙、NAV、打包、console 与抓图均有本地 JSON/日志与实机结果佐证；扣 1 分因未做整关 BOT 走图拾取验证，c2 绕行节奏与 c3 广场兜底的实际手感仍需下一轮确认。）