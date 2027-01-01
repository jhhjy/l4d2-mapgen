# R720：守点机关残余缺口与 cruise 精确盒表收口报告

> 日期：2027-01-01（本机 Windows，LAPTOP-U7V51QTV）  
> 范围：六份 VScript 统一幸存者过滤、metro 锚点缺失兜底与奖励基线、cruise 81→85 精确盒表；24 图 console 复测、特感/Tank 实机探针、九包 SHA/README 更新、R720 只读学习归档。

## 0. 结论摘要

| 项目 | 结果 | 证据 |
|---|---|---|
| 静态审计 | **all_ok=true**；六脚本括号平衡、helper 在每个 player 遍历中均被调用、盒表逐项匹配、旧 81/158100 残留 0 | `D:\L4D2_Work\_r720_work\logs\audit_scripts_r720.json` |
| VPK 重打包 | **8/8 成功**；每包只替换 1 件外层 VScript，其余条目逐字节不变，总条目数不变 | `D:\L4D2_Work\_r720_work\logs\repack_all_r720.json` |
| 24 图 console 复测 | **24/24 PASS**；单图 31.9–39.0 s；截图 1,667,253–2,469,830 B；插件挂起与恢复各 13 个；残留进程 0 | `D:\L4D2_Work\_r720_work\logs\console_retest_r720.json` |
| 特感/Tank 探针 | **ok=true**；4 名幸存者 `sv=1`，Charger/Spitter/Tank 均 `sv=0` 且 `danger_all_inside=true`；两波 30/30、奖励 4 件 PASS、`Empty spawn area set` 0 次 | `D:\L4D2_Work\_r720_work\logs\special_probe_r720.json` |
| 正式包 | 八包已替换，`SHA256SUMS.txt` 九包 **9/9** 通过（maze 未改） | `D:\L4D2_Work\final_packages\SHA256SUMS.txt`、`README.md` |
| 只读学习线 | 独立复核通过：5 文件逐行审计、24 图日志独立重算 24/24、探针判据复算一致；综合信心 **8.5/10** | 归档 `repo/reports/r720_study_guard_residuals_audit.md`、`r720_study_sources.json`；见 §7 |
| 提交与推送 | 本地提交、**不推送**（按用户既有授权） | 见 §9 |

## 1. 本轮要求与裁定边界

- **用户要求（来自 QUEUE R720）**：六份 VScript 统一 `IsSurvivor()` 过滤；metro 锚点缺失 10 s 后进入 `DISABLED` 并引入奖励基线差值；cruise 盒表 81→85 精确化；skyisle 补过滤；实机验证特感/Tank 进入 0x40 不触发守点机关；24 图 console 复测；更新正式包与 SHA/README；归档学习线；隐私扫描；本地提交；更新 STATE/QUEUE 并释放门禁锁。
- **主代理裁定（质量优先）**：
  1. 新增统一函数 `R720_IsLiveSurvivor(p)`：`GetHealth() <= 0` 先判 false；以 `p.IsSurvivor()` 为主口径；仅当该接口抛异常时才回退 `GetTeam() == 2`，再异常则保守返回 `team == 2`。
  2. 盒表采用 R719 学习线 5u 网格逐点校验通过的精确表（cruise 85 盒），不再保留旧 81 盒保守表。
  3. skyisle 的 `info_director` 缺 `targetname` 不属本轮队列项，保留到 R721 登记，不临时扩 scope。
  4. 本轮只做本地提交，不推送 GitHub。
- **子代理建议（R720 只读学习线，综合信心 8.5/10）**：①确认 5 文件 11 处 player 遍历均先过滤、0 条旧 `GetTeam()!=2` 代码分支、六份 helper 函数体逐字节一致；②用引擎源码否决“倒地幸存者被 hp<=0 误杀”的疑点（倒地 `SetHealth(300)`，`survivor_incap_health=300`，`terrorplayer.cpp:15771`/`:627`），倒地在脚本与引擎两侧口径一致；③指出 metro 三图 console 基线均为 0，本轮未真正压到 delta 改动，列为 R721 P1；④订正旧 81 盒过覆盖的面积/格点口径（17,500 u² = 700 个 5u 格点）；⑤列出 R721 后备清单（不改本轮代码）。

## 2. 六份 VScript 改动

### 2.1 统一幸存者过滤

六份脚本新增 `R720_IsLiveSurvivor(p)`，并替换以下旧遍历：

| 脚本 | 替换位置 | 说明 |
|---|---|---|
| `tool/vscripts/city_gameplay.nut` | `PlayerInZone`、`R719_AllSurvivorsOutsideDanger` 内联遍历 | 原 hp/`GetTeam()!=2` 过滤统一改调 helper |
| `tool/vscripts/metro_gameplay.nut` | `PlayerInZone`、`R719_AllSurvivorsOutsideDanger` 内联遍历 | 同上，另加 DISABLED 与奖励基线（§2.3） |
| `tool/vscripts/bridge_gameplay.nut` | `PlayerInZone`、`R719_AllSurvivorsOutsideDanger` 内联遍历 | 保留旧注释历史并改为统一调用 |
| `tool/vscripts/outdoor_gameplay.nut` | `PlayerInZone`、`R719_AllSurvivorsOutsideDanger` 内联遍历 | 保留旧注释历史并改为统一调用 |
| `tool/lib/mechanisms.mjs`（cruise 模板） | `CruisePlayerInZone`、`CruiseAllOutsideFinale` | 生成的 `cruise_gameplay_mech.nut` 各 2 处循环均调用 helper |
| `tool/lib/mechanisms.mjs`（skyisle 模板） | `SkySealHasPlayer` | 生成的 `skyisle_gameplay_mech.nut` 1 处循环调用 helper |

六份脚本加载标记统一追加 `r720_survivor=1`：

- city：`[R696][CITY] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1`
- metro：`[R661][METRO] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1`
- bridge：`[R698][BRIDGE] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1`
- outdoor：`[R697][OUTDOOR] script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1`
- cruise：`[R656][CRUISE] script_loaded r718_guard=0x40boxes boxes=85 wave_gap=3.05 r720_survivor=1`
- skyisle：`[R656][SKY] script_loaded r720_survivor=1`

### 2.2 cruise 盒表 81→85

- `mechanisms.mjs` 中 `R656_FINALE_BOXES` 由 81 条整体替换为 R719 `boxes_r719.json` 的 `cruise_c3["squirrel"]` **85 条**（每条 6 个数字 `[x0,x1,y0,y1,zlo,zhi]`）。
- 旧 81 盒不是漏覆盖，而是**过覆盖**：按连续积分精确口径，旧 81 并集 8,547,500 u²、新 85 并集 8,530,000 u²（与 NAV 0x40 区相等），对称差 **17,500 u² = 700 个 5u 格点**（+0.205%，多出部分落在 3 条被拆分的合并大盒）；旧 81 属 0 漏但偏保守。新表 5u 网格共 345,754 点**0 漏 0 多**。
  - 口径订正：R719 报告曾转述“681 个 5u 格点 = 17,500 u²”，两数不自洽（681×25=17,025）；本轮学习线连续积分复核为 17,500 u²，统一按 17,500 u²（700 个 5u 格点）记述。
- 源码注释已改写为“R718 精确安全闸 / R720 85 盒精确表，5u 网格 345754 点校验 0 漏 0 多，面积 8,530,000 对账相等”，删除旧“81 个/158100”口径。

### 2.3 metro 锚点缺失兜底与奖励基线

- 新增 `R661_BASE_REWARD <- 0`、`R661_WAIT_START <- -1.0`，`OnPostSpawn` 重置。
- READY 阶段若 `zone == null`：记录起始时间，连续 **10 s** 输出 `[R661][METRO] state=DISABLED reason=missing_zone`，并置 `R661_READY=true`、`R661_STATE="DISABLED"`。
- 找到 zone 后重置 `R661_WAIT_START`；首帧记录 `R661_BASE_REWARD = R661_CountReward()`，IDLE 日志增加 `base_reward=`。
- 状态机增加 `if (R661_STATE == "DISABLED") return 0.5;`，避免缺锚点时无限 `return 0.15` 却又反复扫描。
- DONE 时奖励判定改为差值：`total = R661_CountReward(); delta = total - R661_BASE_REWARD`，日志 `reward_entities=delta nearby_total=total result=(delta>=4?PASS:FAIL)`，消除周边既有实体导致自证 PASS 的问题。

### 2.4 改动文件静态指纹

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `tool/vscripts/city_gameplay.nut` | 21,828 | `2e0b99b486f7a9bb46d1985aa547936bfb1b7aef0dbdd5fb1992c653f620a723` |
| `tool/vscripts/metro_gameplay.nut` | 18,630 | `844fe3ba745276e9bf9f63943b36dfe1f94102232ef7620c1d85a9289ed8d21e` |
| `tool/vscripts/bridge_gameplay.nut` | 17,298 | `fdd11da50aca26ff92e5723e236a2ecc77bb46b76e6d8a3cc9c6728467f62e4c` |
| `tool/vscripts/outdoor_gameplay.nut` | 16,529 | `02788b1b6714935160a048e533ed27d188dc962378d33c5a116f1448200999ac` |
| cruise 生成脚本 | 17,762 | `a414ab01031f0541bd23e27880601bf08cbe8b2ba389bf029f8a53988332d39b` |
| skyisle 生成脚本 | 11,048 | `06a8b3101dfd2b15cc5f60e592787bf01e0e01fc9b359e18129041f9fcc24970` |
| `tool/lib/mechanisms.mjs` | 31,117 | `77f5559ee1d10980ca238f8e89c19b8410b96ddc82a4fa5bb610cd587fafbe1d` |

静态审计检查结果：六脚本括号平衡；helper 存在；每个 player 循环有 helper 调用（2/2/2/2/2/1）；旧独立 `if (team != 2) continue;` 0 条；盒数 city 132 / metro 69 / bridge 6 / outdoor 11 / cruise 85 / skyisle 0 与源表逐项一致；metro 10 s 超时、DISABLED、delta 检查全部 true。

## 3. VPK 重打包与正式包

### 3.1 重打包完整性

`repack_campaigns_r720.mjs` 仅替换八包各 1 件外层 VScript；每包条目数不变，替换件逐字节等于候选，CRC 全过，未替换条目逐字节一致：

| 包 | 条目数 | 旧字节 | 新字节 | 未变条目核对 | 新包 SHA-256 |
|---|---:|---:|---:|---:|---|
| city | 151→151 | 475,735,978 | 475,736,462 | 150 | `a910da18135512dd2f4f6ad11d097b28315421b185b623797204062cfb1e50df` |
| highrise | 151→151 | 475,742,959 | 475,743,443 | 150 | `d7e23cfee1d6e609464cbb43e127db4e3849d9e5aa14c5b18d8906e05943bca3` |
| metro | 92→92 | 116,199,881 | 116,201,439 | 91 | `301f050ff272b7c264a38f1b03426d3af22234a1aee04235d8baa1aec355fa13` |
| bridge | 28→28 | 51,634,392 | 51,634,448 | 27 | `c9b434e308970c5a2c0c5a159d5c004e6f9d5f66ed2917fd5ed24467b3cc9841` |
| island | 66→66 | 232,536,444 | 232,536,506 | 65 | `7e8bd66ee2a28f020ae97f1a9fe581b60193384b9a03704624537d00cf747056` |
| wheat | 75→75 | 203,388,432 | 203,388,494 | 74 | `dbf237ed19a8433ccbaeae7c085512a9474ca26d913b32922af6a5e722225f29` |
| cruise | 38→38 | 48,066,670 | 48,067,350 | 37 | `d09efe5c6c5a7917387d21083ea00edde37e850c4a1483c2faf68c64eb752b24` |
| skyisle | 28→28 | 27,802,242 | 27,803,029 | 27 | `86ae76ad05ff2cd38ec9a21f23f9bc8488c8f96e99b3678ade1eeac55763cf81` |

maze `maze_campaign.vpk` 未改：106,221,485 B，SHA-256 `2bba92c9fb23af2f125fecba10f3097bc57be74e69404cbea258c8ce92c0caeb`。

### 3.2 正式包与 README

`update_final_packages_r720.py` 将八个候选包复制进 `D:\L4D2_Work\final_packages`，重写 `SHA256SUMS.txt`（九包 9/9 通过）并更新 `README.md`：标题改为 `# L4D2 最新战役 VPK 统一归档（2027-01-01 R720 后）`，追加 R720 总述，更新 city/highrise/metro/bridge/island/wheat/cruise/skyisle 八行描述；`logs\final_update_r720.json` 写入 `ok=true`。

## 4. 24 图 console 复测

- 方法：暂停/恢复 VPK 插件（`addons_held=13`、`addons_restored=13`），逐图加载 R720 正式包地图，读取 `console.log` 断言加载标记、守卫盒命中、metro `base_reward` 行，并检查 `Missing Hiding Spot=0`、`Corrupt navigation=0`、无脚本报错；每图保存截图。
- 结果：**24/24 PASS**，`residual_process=[]`，自动退出码 0；单图耗时 31.9–39.0 s，截图 1,667,253–2,469,830 B。
- 24 图：city/highrise/metro/bridge/island/wheat/cruise/skyisle 各 c1–c3。
- 截图目检：拼板 `D:\L4D2_Work\_r720_work\shots\console_r720\console_r720_contact_sheet.jpg`（818,475 B，4×6 格、每格 480×270）已由主代理 Read 目检，24 格均为正常第一人称/HUD 画面，无黑屏或加载异常。

## 5. 特感/Tank 实机探针（city_c3）

- 目的：验证特感与 Tank 站在 0x40 刷怪区时不会干扰 `R720_IsLiveSurvivor` 过滤（旧口径可能把 `player` 实体一律当幸存者）。
- 方法：复用 `_r719_work\loose\city` 的 city_c3 BSP/NAV（已核对与 R720 候选 VPK 中 `maps/city_c3.bsp` SHA `10aa576b…`、`nav` SHA `746f36d3…` 一致）；注入 logic_script，部署 R720 `city_gameplay.nut`；4 名幸存者钉在安全区 (1241.5,1743.8,499.0 等 `zone 351`，距锚点 40/40/45u、0 盒命中)，`z_spawn charger/spitter/tank` 后将非幸存者钉在 0x40 区四个点 (3705/3770, 2430/2470, 537.03)。
- 判据与结果（`special_probe_r720.json`）：
  - 终态 `done_survivors=4`：`sv=1`，`zc=9`，模型 `models/survivors/survivor_*`。
  - `done_non_survivors=3`：Charger `models/infected/charger.mdl` zc=6、Spitter `models/infected/spitter.mdl` zc=4、Tank `models/infected/hulk.mdl` zc=8；全部 `sv=0`、`team=-999`、`danger_all_inside=true`。
  - 两波 `wave1_hold=1.0` / `wave2_hold=8.0`，实际间隔 7.0 s；`wave1_fired=wave2_fired=1`；两波 `infected=30/30`；`reward_entities=4` 且 `reward_result_pass=true`；`empty_spawn_error_count=0`；`staring_line_count=2`；`too_soon_count=0`；`script_errors=[]`。
- 说明：首次运行探针判据误把幸存者 `zc=9` 计入 `non_survivor_sv1_seen` 导致误报，已把判据限定为 `models/infected/` 且 `sv=1`；第二次重跑 `ok=true`。第三次尝试置前窗口截取 `special_city_c3.png` 仍被桌面前台窗口局部遮挡，仅作内部留档；逻辑结论以 console/JSON 为准。
- 未覆盖：Boomer/Hunter/Jockey/Smoker 未逐一 `z_spawn`；`GetTeam()` 兜底分支在本机（`team=-999`）未实测；metro 10 s `DISABLED` 与 `BASE_REWARD` 差值尚无实机探针（正常地图 console 已验证 IDLE 行 `base_reward=`）。

## 6. 证据清单

- 代码审计：`D:\L4D2_Work\_r720_work\logs\audit_scripts_r720.json`
- 重打包：`D:\L4D2_Work\_r720_work\logs\repack_all_r720.json` 及 `repack_<camp>_vpk_r720.json` ×8
- 24 图复测：`D:\L4D2_Work\_r720_work\logs\console_retest_r720.json`、`console_<map>_r720.log` ×24、`console_retest_r720_progress.json`
- 探针：`D:\L4D2_Work\_r720_work\logs\special_probe_r720.json`、`special_probe_r720_console.log`
- 正式包收口：`D:\L4D2_Work\_r720_work\logs\final_update_r720.json`、`D:\L4D2_Work\final_packages\SHA256SUMS.txt`、`README.md`
- 截图：`D:\L4D2_Work\_r720_work\shots\console_r720\*.png`（24 张）、`console_r720_contact_sheet.jpg`、`special_r720\special_city_c3.png`
- 基线：`D:\L4D2_Work\_r720_work\baseline_final\`（R719 九包副本）与 `baseline_r720.json`

## 7. R720 只读学习线复核

本轮复用上一轮学习线组织者（`o_000HkMLClmF`，仅只读、未启动游戏、未编译、未改 repo/autopilot/final_packages）完成独立复核，全部产物在 `D:\L4D2_Work\_r720_study\`，归档为 `reports\r720_study_guard_residuals_audit.md` 与 `reports\r720_study_sources.json`。主要独立结论（与主报告交叉核对一致，综合信心 **8.5/10**）：

- **过滤覆盖**：5 文件（含 mechanisms 两份模板）共 11 处 `FindByClassname(p,"player")` 循环，11 处都先执行 `if (!R720_IsLiveSurvivor(p)) continue;` 再首次调用 `p.*`；六份 helper 函数体逐字节一致（SHA-256 `b5620da7…`）；代码级 `GetTeam` 仅 6 处，全部在 helper 回退分支；旧 `GetTeam()!=2` 代码分支 0 条。
- **倒地与死亡口径**：引擎源码 `terrorplayer.cpp:15771` 对倒地幸存者执行 `SetHealth(survivor_incap_health)`（默认 300，`:627`），故倒地者 `GetHealth()=300>0`，不会被 helper 的 `hp<=0` 排除；引擎 0x40 判据 `director_scriptedevents.cpp:1852` 同样按 `IsAlive() && team==TEAM_SURVIVOR`。死亡侧 `IsAlive()` 实现不在源码快照内，按高置信推断。
- **cruise 85 盒**：脚本 85 条与 R719 `boxes_r719.json["cruise_c3"]["squirrel"]` 逐条完全相等（3 位小数归一），并集面积 8,530,000 u²；旧 81 并集 8,547,500 u²，对称差 17,500 u²（=700 个 5u 格点）；旧 81 数据 0 残留；24 图日志无 `boxes=81`；正式包内嵌脚本 85 条且 SHA 与候选一致。
- **metro 状态机**：`DISABLED` 有 `return 0.5` 出口；READY 记基线、DONE 取差值；静态分支闭合。**但 metro 三图 console 的 IDLE 基线均为 0**，本轮只验证了加载行，delta 改动未在“既有补给干扰”场景实机压测（列 R721 P1）。
- **24 图日志独立重算**：不采信上游 `all_pass` 字段，重新解析 24 份 console 日志后仍为 24/24 PASS；致命错误串 0、`Empty spawn area set` 0、旧 `boxes=81` 0；确认该测试属加载/初始化级冒烟，不等同状态机 ACTIVE/DONE 实跑。
- **特感探针独立复算**：从 `done_entities` + 132 盒表现场重算：4 幸存者落点全在 132 盒外，Charger/Spitter/Tank 落点全在盒内；奖励日志 `reward_entities=4 nearby_total=5 result=PASS`（基线 1 + 增量 4）；结论证据强度为“加载+机制实跑级”，但仅 city_c3 一图、3/7 特感类，未做“特感进守点区不触发 ACTIVE”的负向用例与真幸存者进 0x40 压波的复测。
- **包与夹具一致性**：9 包 SHA 9/9 与 `SHA256SUMS.txt` 一致；8 包内嵌脚本与 repo/candidate 逐字节一致；探针 loose `city_c3.bsp`（`10aa576b…`）/`city_c3.nav`（`746f36d3…`）与正式包同名条目逐字节一致；`trigger_finale` 在 city/highrise/metro/cruise 的 c3=1、c1/c2=0，skyisle 三关=0。
- **新增观察（未列缺陷）**：`R719_SAFE_SINCE` 未在 IDLE→ACTIVE 或 RESET 时清零（跨回合残留可跳过 0.5 s 稳定窗，列 P3）；cruise 模板没有 `SAFE_SETTLE`（与四个静态脚本口径不一致，列 P3）；helper 双接口失效时静默 fail-open（列 P3 增加一次性诊断日志）。

## 8. 残余与 R721 候选

按学习线 §6 的优先级登记，R721 建议按以下顺序处理（本轮不实施）：

1. **[P1] metro `DISABLED` + `BASE_REWARD` 差值实机探针**：构造无 `metro_mech_zone` 注入局，10 s 后 console 出现 `state=DISABLED reason=missing_zone` 且不再刷帧；另在有既有补给的 zone 注入局验证 DONE `reward_entities=4 nearby_total=base+4 result=PASS`。
2. **[P1] cruise / skyisle 奖励补基线差值**：两模板 `CountReward()` 仍为绝对值 `>=4`，既有补给可能假 PASS；加 `R656_BASE_REWARD`（READY 帧采样）+ `delta`，console 校验 IDLE 行 `base_reward=`。
3. **[P2] 特感探针补齐**：Boomer/Hunter/Jockey/Smoker 全部 `sv=0`；把 Charger 钉进 city_c3 守点区确认不触发 `state=ACTIVE`；再放 1 名幸存者进区能正常 ACTIVE。
4. **[P2] skyisle `info_director` 缺 `targetname` 补全**：补后 `EntFire("director","ForcePanicEvent")` 探针两波 `infected>0`。
5. **[P2] island_c1 起点原生 `city_manual_panic`**：保持隔离探针并记录为已知项，或地图侧禁用后复测起手 30 s 无异常刷怪。
6. **[P3] `R719_SAFE_SINCE` 跨回合残留**：四静态脚本在 ACTIVE 入口与 RESET 时补 `R719_SAFE_SINCE = -1.0;`，静态审计断言赋值点增加。
7. **[P3] cruise 补 `SAFE_SETTLE`**：模板加 `R656_SAFE_SETTLE=0.5` / `R656_SAFE_SINCE`，与 `WAVE_GAP` 同构，六模板口径统一。
8. **[P3] helper 兜底一次性诊断日志**：`gotSv=false` 时首次 `printl("[R720][WARN] survivor_filter_fallback ...")`，正常局 console 断言不出现该行。

> 文档订正项（原学习线 R721-9 日志前缀、R721-10 过覆盖数字口径）已在本报告 §2.1/§2.2 直接修正，不再带入 R721。R706 视频精看仍受 2027-01-01 14:00 前大流量窗口限制；R634 仍 BLOCKED。

## 9. 提交与门禁

- 隐私扫描：`_r720_work\logs\privacy_scan_r720.py` 扫描本轮 8 个入库文件，**0 命中**（`privacy_scan_r720.json` 记录 `clean=true`）。
- 本地提交：主体提交 `e838293`（`R720: 守点机关统一 IsSurvivor 过滤、metro 超时与奖励基线、cruise 85 盒精确表`），8 文件 +1230/−172，**未 push**；本节补记产生收尾提交，最终 HEAD 以 `autopilot\STATE.md` / `QUEUE.md` 记录为准。
- 门禁：本轮 token `d00b49b1b854` 在收尾时以 `guard.ps1 -Action end -Outcome "..."` 释放，接收状态写入 `STATE.md` 与 `QUEUE.md`（R720 DONE + R721 TODO 登记）。
