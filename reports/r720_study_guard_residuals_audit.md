# R720 只读学习线复核报告：六脚本统一幸存者过滤、metro 兜底/基线、cruise 85 盒与实机证据强度审计

> 轮次：R720 只读学习线（study）｜日期：2027-01-01｜环境：本机 Windows（LAPTOP-U7V51QTV），PowerShell 7.6.4 + Python 3
> 边界：本轮**只读**。未启动游戏、未编译、未改动 `D:\L4D2_Work\repo\`、`autopilot`、`final_packages`、`_r720_work\`；所有产物仅写入 `D:\L4D2_Work\_r720_study\`。
> 口径：所有数字均由本目录 `tools\*.py` 现读磁盘重算，原始引文与文件 SHA-256 见 `sources.json`（38 段行号引文 + 15 条证据摘录）；主实现自述报告 `repo\reports\r720_guard_residuals_and_cruise_boxes.md` 仅作交叉核对对象，不作为本报告证据来源。

---

## 0. 结论速览

| 复核项 | 结论 | 关键数字 | 证据 |
|---|---|---|---|
| ① 五文件 R720 diff 与过滤审计 | **通过，无遗漏遍历、无旧 GetTeam 分支**；六份 helper 函数体逐字节一致 | 5 文件 11 处 `FindByClassname(p,"player")` ↔ 11 处 `R720_IsLiveSurvivor(p)` 调用；代码级 `GetTeam` 仅 6 处，全部位于 helper 回退行 | `evidence\player_filter_audit.json`、`evidence\diff_*.diff` |
| ① 语义边界 | 未发现会导致 0x40 闸漏压/误压的新缺陷；**倒地幸存者不会被 hp<=0 误杀**（源码：倒地时 `SetHealth(300)`）；遗留 3 个低危口径边界转 R721 | `survivor_incap_health` 默认 300（`terrorplayer.cpp:627`）；倒地赋值 `:15771` | `sources.json` S36/S37、本文 §2.4 |
| ② cruise 85 盒 vs R719 | **85 条与 R719 `boxes_r719.json` 的 `cruise_c3.squirrel` 逐条完全相等**；旧 81 盒代码 0 残留 | 新并集面积 8,530,000u²；旧 81 并集 8,547,500u²；对称差 17,500u²（全部落在 3 条被拆分的大盒）；24 图日志无 `boxes=81` | `evidence\cruise_boxes_compare.json`、`evidence\stale_81_scan.json` |
| ② 其余守点盒表 | city/highrise 132、metro 69、bridge c1/c2/c3=1/2/3、island=1/3/2、wheat=2/1/2，**逐条等于 R719** | 静态表合计 132+69+6+11=218 条（另有 cruise 85 条、skyisle 0 条） | `evidence\guard_tables_vs_r719.json` |
| ③ metro 状态机与基线 | 状态机分支闭合（`DISABLED` 有出口）；基线改用 READY 帧采样 + DONE 差值，口径与 city/outdoor 一致；**但 metro 三图 console 基线均为 0，本轮实机未压到该改动** | `metro_c1/c2/c3` IDLE 行 `base_reward=0 guard_boxes=69` | `evidence\state_machine_audit.json`、§4 |
| ④ 24 图 console 复测 | **独立重算 24/24 PASS**（不采信上游 `all_pass` 字段） | 24 图 = 8 战役 × c1–c3；致命错误串 0、`Empty spawn area set` 0、`boxes=81` 0；单图 31.9–39.0s；截图 1,667,253–2,469,830B | `evidence\console_retest_audit.json` |
| ④ 特感/Tank 实机探针 | **核心判据成立且独立复算一致**；证据强度：加载+机制实跑级，但仅覆盖 city_c3 一张图、3/7 特感类 | 4 幸存者 `sv=1,hp=100,zc=9`；Charger/Spitter/Tank `sv=0` 且全落 0x40 盒内（本脚本按 132 盒表现场重算）；wave1@hold=1.0、wave2@hold=8.0、infected 30/30、`reward_entities=4 nearby_total=5 PASS` | `evidence\special_probe_audit.json` |
| ④ 正式包与探针夹具一致性 | 9/9 SHA 与 `SHA256SUMS.txt` 一致；8 包内嵌脚本与 repo/candidate 逐字节一致；探针 loose BSP/NAV 与正式包逐字节一致 | city_c3.bsp `10aa576b…`、city_c3.nav `746f36d3…` 正式包 == loose | `evidence\vpk_embedded_scripts.json`、`evidence\probe_fixture_check.json` |
| ④ 闸开关语义（补充静态核验） | `trigger_finale` 开关在 city/highrise/metro/cruise 上 c3=1、c1/c2=0，**语义成立**；skyisle 三关均 0（无 0x40 区） | 12 张图的 BSP 原始字节计数 | `evidence\finale_switch_check.json` |
| ⑤ R721 后备清单 | 列出 10 条（P1 2 条、P2 3 条、P3 5 条），本轮**不实施** | — | 本文 §6 |

**综合信心指数：8.5/10**（≥7，不标低信心；分项见 §7）。

---

## 1. 复核对象与方法

### 1.1 复核对象（只读）

| 文件 | 字节 | SHA-256（前 16 位） | 本报告行号基准 |
|---|---:|---|---|
| `repo\tool\vscripts\city_gameplay.nut` | 21,828 | `2e0b99b486f7a9bb` | 518 行 |
| `repo\tool\vscripts\metro_gameplay.nut` | 18,630 | `844fe3ba745276e9` | 455 行 |
| `repo\tool\vscripts\bridge_gameplay.nut` | 17,298 | `fdd11da50aca26ff` | 433 行 |
| `repo\tool\vscripts\outdoor_gameplay.nut` | 16,529 | `02788b1b67149351` | 435 行 |
| `repo\tool\lib\mechanisms.mjs` | 31,117 | `77f5559ee1d10980` | 817 行 |

对照基线（diff 用快照，亦只读）：`_r720_work\pre_edit\{city,metro,bridge,outdoor}_gameplay.nut`、`_r720_work\pre_edit\mechanisms.mjs`；R719 学习线基准：`_r719_study\tools\evidence\boxes_r719.json`。

### 1.2 复核工具（全部只读输入、只写 `_r720_study`）

| 脚本 | 作用 | 产物 |
|---|---|---|
| `tools\r720_static_audit.py` | player 遍历/GetTeam/盒表/旧 81 残留/状态机行号索引/helper 体一致性 | `evidence\player_filter_audit.json`、`cruise_boxes_compare.json`、`guard_tables_vs_r719.json`、`stale_81_scan.json`、`state_machine_audit.json` |
| `tools\r720_logs_audit.py` | 24 图 console 日志与探针 JSON 独立重算（不采信 `all_pass`/`ok`） | `evidence\console_retest_audit.json`、`special_probe_audit.json` |
| `tools\r720_vpk_check.py` | 只读解析 9 个正式 VPK 目录树，比对内嵌脚本 SHA 与 `SHA256SUMS.txt` | `evidence\vpk_embedded_scripts.json` |
| `tools\r720_anchor_check.py` | 运行时 IDLE 中心 vs 源码 `R719_GUARD_TABLES` 锚点 | `evidence\anchor_match.json` |
| `tools\r720_finale_check.py` | 8 个包内 `maps\*.bsp` 原始字节统计 `trigger_finale` | `evidence\finale_switch_check.json` |
| `tools\r720_sources.py` | 生成带行号与文件 SHA 的引文库 | `sources.json` |

### 1.3 R720 实际改动规模（pre_edit → 当前 repo 的 unified diff）

| 文件 | 增 | 删 | 性质 |
|---|---:|---:|---|
| `diff_city_gameplay.diff` | +22 | −15 | helper + 2 处过滤 + 日志 `r720_survivor=1` |
| `diff_metro_gameplay.diff` | +45 | −20 | 上述 + 10s DISABLED + `BASE_REWARD`/delta |
| `diff_bridge_gameplay.diff` | +22 | −21 | helper + 2 处过滤（替换旧 `GetTeam()!=2` 分支）+ 日志 |
| `diff_outdoor_gameplay.diff` | +22 | −21 | 同 bridge |
| `diff_mechanisms.diff` | +128 | −95 | 2 份 helper + 3 处过滤 + cruise 盒表 81→85 + 日志 |

> 说明：diff 快照 `pre_edit` 已包含 **R719 实现**（精确闸 `R719_GUARD_BOXES`/`R719_PointInDangerBox`/`R719_SAFE_SETTLE` 等），所以 R720 diff 里看到的是「R719 内容之上」的增量；R719 实现本身不在本轮 diff 内，但在本轮状态机复核里一并审了。

---

## 2. ① 五文件 diff 与统一幸存者过滤审计

### 2.1 11 处 player 遍历：全部接入、顺序正确

（来源：`evidence\player_filter_audit.json` → `files.*.player_loops`）

| 文件 | 遍历（`while` 行） | 所在函数 | 过滤行 | 第一次使用 `p.*` | 判定 |
|---|---|---|---|---|---|
| city | L107 | `R696_PlayerInZone` | L110 | L111 `GetOrigin` | 已过滤 |
| city | L324 | `R719_AllSurvivorsOutsideDanger` | L327 | L328 `GetOrigin` | 已过滤 |
| metro | L108 | `R661_PlayerInZone` | L111 | L112 `GetOrigin` | 已过滤 |
| metro | L259 | `R719_AllSurvivorsOutsideDanger` | L262 | L263 `GetOrigin` | 已过滤 |
| bridge | L112 | `R698_PlayerInZone` | L115 | L116 `GetOrigin` | 已过滤 |
| bridge | L237 | `R719_AllSurvivorsOutsideDanger` | L240 | L241 `GetOrigin` | 已过滤 |
| outdoor | L107 | `R697_PlayerInZone` | L110 | L111 `GetOrigin` | 已过滤 |
| outdoor | L240 | `R719_AllSurvivorsOutsideDanger` | L243 | L244 `GetOrigin` | 已过滤 |
| mechanisms | L133 | `R656_CruisePlayerInZone` | L136 | L137 `GetOrigin` | 已过滤 |
| mechanisms | L271 | `R656_CruiseAllOutsideFinale` | L274 | L275 `GetOrigin` | 已过滤 |
| mechanisms | L604 | `R656_SkySealHasPlayer` | L607 | L608 `GetOrigin` | 已过滤 |

- 合计 **11 处循环 ↔ 11 处 `if (!R720_IsLiveSurvivor(p)) continue;`**，每处过滤行都早于循环体内第一次 `p.*` 调用（脚本判定 `all_loops_guarded=true`）。
- 六份 helper 函数体（city L85–99、metro L86–100、bridge L90–105 段内 def@L93、outdoor L85–100、mechanisms 模板 1 L59–74 def@L62、模板 2 L520–535 def@L523）逐字节一致，函数体 SHA-256 均为 `b5620da7dda721e4e93e4e8a6aa152f3b4caa4c867cd1e32c6ea37bc363bcc96`（`helper_bodies_all_identical=true`）。mechanisms 里有两份定义是因为 cruise 与 skyisle 是两份独立生成的 `gameplay_mech.nut`，分属不同 VPK，不会同图重复定义。
- 其余实体枚举（`FindByClassname(e,"infected")`、`FindByName`、`FindByClassname(null,"trigger_finale")`）不遍历 `player` 类名，无需过滤。
- 包内另有 `scripts/vscripts/urban_random.nut`（7 个包），只读提取后统计：`player` 遍历 0、`GetTeam` 0、`ForcePanicEvent` 0（`evidence\vpk_embedded_scripts.json`）→ 不存在“包内未审计的 player 遍历”。

### 2.2 旧 GetTeam 分支与残留

- 5 文件中 `GetTeam` 字样共 27 行（city 5 / metro 4 / bridge 6 / outdoor 6 / mechanisms 6，`player_filter_audit.json` → `getteam_lines`），其中**代码行只有 6 行**，全部是 helper 内部回退 `try { team = p.GetTeam(); } catch (eTeam) { team = 2; }`（city L98、metro L99、bridge L103、outdoor L98、mechanisms L72/L533），其余 21 行全是注释（含 bridge/outdoor 说明“旧 GetTeam()!=2 在本机退化成放行”的历史注释）。
- 形如 `GetTeam() != 2` / `team != 2 continue` 的旧分支：**0 条**（`old_team_branch_code_lines_total=0`）。
- 全 `repo\tool`（排除 `generated`）检索 `GetTeam`：除上述 5 文件外，仅 `r270_bot_probe_v2..v5.nut`、`r274_bot_probe_v5.nut`、`r275_bot_probe.nut` 这些**旧探针脚本**含 `try { return q.GetTeam() == 2; } catch { return true; }`，它们不随正式包发布（9 个 VPK 的 `scripts/vscripts` 条目里都没有它们，见 VPK 证据）。

### 2.3 helper 逐行语义（S01/S08/S19/S24）

```
hp = p.GetHealth()（异常默认 100）; hp <= 0 → false
try sv = p.IsSurvivor(); gotSv=true  →  return sv ? true : false
否则 try team = p.GetTeam()（异常默认 2）→ return team == 2
```

- `IsSurvivor` 的引擎绑定：`DEFINE_SCRIPTFUNC_NAMED( IsOnASurvivorTeam, "IsSurvivor", ... )`（`terrorplayer.cpp:377`，S29），实现语义为 **TEAM_SURVIVOR 或 TEAM_L4D1_SURVIVOR**（`terrorplayer.h:1048`，S30）→ 兼容 L4D2 图里的 L4D1 幸存者阵营，不会把 coach/rochelle 等组之外的真实幸存者漏掉。
- 本机 `GetTeam()` 不可用（R719 探针 diag `team=-999`；R720 探针 7 个实体 `team=-999`，`all_team_minus999=true`），所以运行期一直走 `IsSurvivor` 主路径；R720 探针实测 4 名幸存者 `sv=1`、Charger/Spitter/Tank `sv=0`，主口径有效。

### 2.4 语义边界（逐条判定）

1. **倒地（incapacitated）幸存者不会被 `hp<=0` 误杀 —— 已由源码否决原疑点。**
   `CTerrorPlayer::OnIncapacitated` 路径在置 `m_isIncapacitated = true`（`terrorplayer.cpp:15767`）后 `SetHealth( SurvivorIncapacitatedHealth.GetInt() )`（`:15771`），而 `ConVar SurvivorIncapacitatedHealth("survivor_incap_health", "300", ...)`（`:627`，S36/S37）→ 倒地时 `GetHealth()` 约 300（>0），helper 仍返回 true；`IsIncapacitated()` 的判定本身也要求 `m_lifeState == LIFE_ALIVE`（`terrorplayer.h:2197-2200`，S31），与“倒地仍存活”一致。引擎侧 0x40 扫描判据 `player->IsAlive() && GetTeamNumber()==TEAM_SURVIVOR`（`director_scriptedevents.cpp:1852`，S28）同样把倒地者计入。**结论：倒地在脚本与引擎两侧口径一致，不会漏压。** 残留不确定性：`CBaseEntity::IsAlive()` 的实现体不在本源码树（只有声明 `baseentity.h:1010`），死亡（`hp=0` → 排除）与引擎 `IsAlive()=false` 的一致性属**高置信推断**（倒地=300 有直接源码，死亡=0 未逐行核实）。
2. **死亡幸存者**：helper 判 `hp<=0 → false` 不计入；此时该玩家对 `IsAnySurvivorInBattlefieldOrFinaleArea` 也应为 `IsAlive()=false`，两侧都不触发压制 → 不误压偶发波次。同上，属高置信推断。
3. **双接口都异常时 fail-open**：`gotSv=false` 且 `GetTeam()` 抛错 → `team=2` → 返回 true，特感会被当成幸存者（在 0x40 内会压波、在守点区会触发 ACTIVE）。当前绑定存在（S29），该路径只在接口失效时才会走到，属保守兜底；建议 R721 增加一次性诊断日志（见 §6 P3-3）。
4. **`IsSurvivor()=true` 的对象不检查 `IsAlive`**：只由前置 `hp<=0` 拦死亡；若未来出现“团队为幸存者但生命值>0 的死态实体”（如救援柜待救状态），可能被计为存活。目前无实机反例，列为观察项不列缺陷。
5. **city/metro 与 cruise 的 `trigger_finale` 开关语义**：本轮用正式包 BSP 原始字节统计核验（`evidence\finale_switch_check.json`）—— city/highrise/metro/cruise 的 `c3` 各 1 个 `trigger_finale`，`c1/c2` 0 个；skyisle 三关 0 个。即闸在 c1/c2 走 `return true` 放行、c3 才启用盒表，与 R719/R720 设计一致，不存在“c1/c2 误压”。
6. **bridge/outdoor 的锚点选表**：9 张图（bridge c1–c3、island c1–c3、wheat c1–c3）运行时 IDLE 中心与源码 `R719_GUARD_TABLES` 锚点最大偏差 0.05u（< 2u 容差），选表全部命中、无 `NO_TABLE`（`evidence\anchor_match.json`、`console_retest_audit.json`）。盒表行数 1/2/3、1/3/2、2/1/2 与 R719 一致（§3.2）。
7. **`R719_SAFE_SINCE` 跨回合残留（新发现，低危）**：4 个静态脚本只在 `OnPostSpawn` 与“当前不安全”分支把 `R719_SAFE_SINCE` 置 −1（city L351/L472、metro L286/L409、bridge L264/L387、outdoor L267/L389，见 `state_machine_audit.json` → `safe_since_lines`），**没有在 RESET→IDLE 或 IDLE→ACTIVE 时清零**。若上一回合结束时 `SAFE_SINCE` 仍是旧时刻，且玩家在 IDLE/冷却期间进过 0x40 又立刻回守点区，新回合第一帧 `r719Settled` 会直接为 true，等于跳过 0.5s 稳定等待。实际影响极小（要触发必须跨回合穿过 0x40 又快速回到守点区，且守点区本身与 0x40 不重叠，city_c3 锚点到最近 0x40 盒远大于 0），列为 R721 P3-1。
8. **cruise 缺 `SAFE_SETTLE`（一致性缺口，低危）**：`mechanisms.mjs` 里 cruise 没有 `SAFE_SETTLE/SAFE_SINCE`（检索 `safe_settle_lines=[]`），`R656_CruiseThink` 直接 `if (r656SafeNow && r656GapOk)` 放波；4 个静态脚本有 0.5s 稳定等待。不影响正确性，但两个模板口径不一致，列 R721 P3-2。
9. **skyisle 没有 0x40 闸**：skyisle c1–c3 的 `0x40` NAV 区为 0（R719 `scan_r719.json`：`finale_count=0`），脚本无闸属合理；`ForcePanicEvent` 共 2 处（mechanisms L759/L778）无守卫，符合现状。

---

## 3. ② cruise 85 盒与旧 81 盒残留核对

### 3.1 cruise：85 盒 == R719，旧 81 已彻底替换

| 检查 | 结果 | 证据 |
|---|---|---|
| `mechanisms.mjs` `R656_FINALE_BOXES`（L153 起）行数 | **85** | `cruise_boxes_compare.json` → `new_count_is_85=true` |
| 与 `boxes_r719.json["cruise_c3"]["squirrel"]` 逐条比对（3 位小数归一，旧表 z 写 0.03125、新表写 0.031） | **顺序与数值完全相等**（`exact_rounded3=true`） | 同上 |
| 新表并集面积（按 z 层坐标压缩精确积分） | **8,530,000 u²**，与 R719 `area_orig=8,530,000` 相等 | 同上 `new_union_area.total_area` |
| 旧 81 盒并集面积 | **8,547,500 u²**（多 17,500 u² = +0.205%） | `old_union_area.total_area` |
| 旧 81 ∪ 与 新 85 ∪ 的对称差 | **17,500 u²**，全部落在 3 个 z 层：`304.031~368.031` +5,000、`368.031~416.031` +10,000、`400.031~416.031` +2,500 | 同上 `per_level` 对比 |
| 旧表独有的 3 条（被拆分的合并大盒） | `[575,675,-125,50,304.031,368.031]`、`[675,775,-125,125,368.031,416.031]`、`[750,775,-50,100,400.031,416.031]` | `old_only_rows_sample` |
| 源码/注释旧 81 残留 | 唯一命中是 mechanisms L150 解释性注释“把 81 盒换成 85 盒”（**非表数据、非遗留**）；旧 5 位小数（`0.03125`）在代码文件里 0 命中；`1 58100`/`boxes=81` 0 命中 | `stale_81_scan.json` |
| 24 图 console 日志 | 含 `boxes=81` / `guard_boxes=81` 的日志 **0 张**；cruise 三张日志均有 `script_loaded ... boxes=85 ... r720_survivor=1` | `console_retest_audit.json` |
| 正式包内嵌脚本 | cruise VPK 的 `scripts/vscripts/gameplay_mech.nut` 内 `R656_FINALE_BOXES` 实数行 **85**，SHA 与 `_r720_work\candidate_scripts\cruise_gameplay_mech.nut`（`a414ab01…`）一致 | `vpk_embedded_scripts.json` |

> 数字订正提示（文档层，不影响代码）：R720 报告转述 R719 的“多覆盖 681 个 5u 格点 = 17,500 u²”中两数不自洽（681 × 25 = 17,025 ≠ 17,500）。本轮连续积分给出的精确对称差是 **17,500 u²**（= 700 个 5u 格点），建议以连续积分值 17,500 u² 为准并在后续文档中统一。

### 3.2 其余守点盒表 vs R719（本轮额外全量核对，非 R720 改动但同属闸的输入）

| 脚本 / 表 | 行数 | R719 条数 | 逐条相等 | 面积（脚本求和 / R719 `area_orig`） | 表起始行 |
|---|---:|---:|---|---|---|
| city 固定表（city/highrise 共用） | 132 | 132 | ✅ | 1,990,625 / 1,990,625 | L168 |
| ├ highrise_c3 与 city_c3 是否同表 | — | — | ✅ 完全相等 | — | — |
| metro 固定表 | 69 | 69 | ✅ | 1,273,125 / 1,273,125 | L166 |
| bridge_c1 / c2 / c3 | 1 / 2 / 3 | 1 / 2 / 3 | ✅ / ✅ / ✅ | 213,750 / 59,375 / 126,875 | L177 / L180 / L184 |
| island_c1 / c2 / c3 | 1 / 3 / 2 | 1 / 3 / 2 | ✅ / ✅ / ✅ | 15,625 / 14,375 / 6,875 | outdoor L169 / L172 / L177 |
| wheat_c1 / c2 / c3 | 2 / 1 / 2 | 2 / 1 / 2 | ✅ / ✅ / ✅ | 77,500 / 97,500 / 88,750 | outdoor L181 / L185 / L188 |

（来源：`evidence\guard_tables_vs_r719.json`；z 容差 `R719_Z_TOL_DOWN=24 / UP=72` 与 cruise 的 `R656_Z_TOL_DOWN/UP` 同为 24/72，S03/S20。）

---

## 4. ③ metro 状态机与奖励基线口径

### 4.1 状态机分支（metro_gameplay.nut，S07/S10/S11/S12）

1. `OnPostSpawn`（L269–289）：重置 `R661_READY=false`、`R661_STATE="IDLE"`、`R661_BASE_REWARD=0`、`R661_WAIT_START=-1`、`R719_LAST_WAVE_AT=-100`、`R719_SAFE_SINCE=-1`，打印 `script_loaded r719_guard=0x40boxes wave_gap=3.05 settle=0.5 r720_survivor=1`。
2. `!R661_READY` 分支（L295–322）：
   - `zone == null` → 首帧记 `R661_WAIT_START=now`；满 **10s** → `R661_READY=true; R661_STATE="DISABLED"; R661_LAST=now;` 打印 `state=DISABLED reason=missing_zone`，本帧 `return 0.15`。
   - 下一帧起 `!R661_READY` 为假 → 计算 dt → 执行 `if (R661_STATE == "DISABLED") return 0.5;`（L341）→ **有出口，不再空转 0.15s 扫描**（上一版缺该出口会永远重复找锚点）。
   - 找到 zone → `R661_WAIT_START=-1`、写入 BX/BY/FLOOR_Z、`R661_READY=true`、`R661_BASE_REWARD=R661_CountReward()`、日志 `state=IDLE ready=1 center=.. hold=16 base_reward=N guard_boxes=69`。
3. `DONE`（L343–354）：`total=R661_CountReward(); delta=total-R661_BASE_REWARD;` 打印 `reward_entities=delta nearby_total=total result=(delta>=4?PASS:FAIL)`。
4. `IDLE`（L356–372）→ `R661_PlayerInZone()`（含 R720 过滤）→ `ACTIVE`。
5. `ACTIVE`：区内有人累计 `HOLD += dt`；全员离区满 6s → `IDLE` + 冷却 8s（`R661_RETRY_CD`）。
6. R719 闸：`r719SafeNow`（`R719_AllSurvivorsOutsideDanger`，S09）→ `R719_SAFE_SETTLE=0.5s` + `R719_WAVE_GAP=3.05s` → hold≥1 第 1 波、hold≥8 第 2 波（`else-if` 同 tick 只发一波）。
7. 守满 16s：`r719WaitWave2`（WAVES==1 且距上波 <3.05s 且 hold <16+3.05）时最多顺延 3.05s 补发第 2 波，否则 `DONE` + `ForceSpawn` + `R661_VERIFY_AT=now+0.8`。**若队友一直留在 0x40 导致波次被压，16+3.05s 仍照常发奖励并如实记 waves**。

**边界检查**：`DISABLED` 时 `R661_READY=true` 且每帧 `return 0.5`，不改其他状态字段；`R661_WAIT_START` 在找 到锚点或超时后重置逻辑一致；`dt` 掉帧保护 `>0.6 → 0.2` 与 city 相同；`R661_HOLD` 不会因 `DONE` 之后继续积累（`DONE` 分支在 ACTIVE 之前 return）。**未发现状态机死路或重复触发。**

### 4.2 奖励基线口径横向对比

| 脚本 | 计数函数口径 | 是否有 BASE_REWARD 差值 | 半径/Z 带 | 观测到的 baseline |
|---|---|---|---|---|
| city | 8 个 `weapon_*` 类名计数（`R696_CountReward` L124–146） | ✅ R719 起已有 | `R696_REWARD_RADIUS` / FLOOR_Z −80..+200 | 3 图均 `base_reward=1` |
| highrise（复用 city 脚本） | 同上 | ✅ | 同上 | 3 图均 `base_reward=1` |
| outdoor | 同类名半径计数（`R697_CountReward` L124–146） | ✅ | `R697_REWARD_RADIUS` / −80..+200 | island/wheat 6 图 `base_reward=0` |
| bridge | **按 targetname 点名** `bridge_mech_reward_1..4`（L132–141） | ✅（base 恒 0，delta 即 0..4） | 无半径 | 3 图 `base_reward=0` |
| metro（R720 改动） | 8 个 `weapon_*` 类名半径计数 `R661_CountReward`（L124–146 区） | ✅ **R720 新增** `total - R661_BASE_REWARD` | `R661_REWARD_RADIUS=160` / −80..+200 | 3 图均 `base_reward=0` |
| cruise | 6 个 `weapon_*` 类名半径计数 `R656_CruiseCountReward`（S23） | ❌ **无基线**，DONE 用绝对值 `n>=4`（S22） | `R656_REWARD_RADIUS=120` / FLOOR_Z −40..+100 | —（本轮未验） |
| skyisle | 6 个类名半径计数 `R656_SkyCountReward`（S27） | ❌ **无基线**，绝对值 `n>=4`（mechanisms L718–719） | `R656_SKY_REWARD_R=92` / −40..+100 | —（本轮未验） |

**语义边界（原疑点 + 新观察）**：
- metro 口径与 city/outdoor 统一（READY 帧记基线，DONE 用增量 ≥4），修掉了“附近既有补给把 4 件奖励自证顶成假 PASS”的旧漏洞。逻辑成立。
- **本轮没有实机压到 metro 的改动**：三张 metro 地图 console 的 IDLE 行均为 `base_reward=0`（基线本来就是 0，旧口径与 delta 口径结果相同）。因此 metro 的 delta 改动只经过静态审计 + 加载行验证，**未经过“既有补给干扰”场景的实机验证**（R721 P1-1）。
- 通用局限：半径计数型基线在 READY→DONE 的 ~17s 里，队友捡走半径内补给会让 `delta` 偏小（假 FAIL，偏保守）；队友把补给丢/背进半径会让 `delta` 偏大（可能假 PASS）。bridge 的点名计数不受此影响。属设计层限制，非 R720 回归。
- cruise / skyisle 没有基线，仍是绝对值 `>=4`，存在既有补给导致假 PASS 的旧风险（R721 P1-2）。

---

## 5. ④ 实机日志与证据强度复核

### 5.1 24 图 console 复测（`evidence\console_retest_audit.json`）

**独立重算结果：24/24 PASS**（脚本自行解析 24 份 `console_<map>_r720.log` + `console_retest_r720.json` 原始字段，不采信 `all_pass`）。

| 核对维度 | 结果 |
|---|---|
| 地图清单 | city/highrise/metro/bridge/island/wheat/cruise/skyisle 各 c1–c3，共 8×3 = 24（maze 不在本轮范围） |
| 脚本加载标记 | 8 个静态脚本图均含 `r719_guard=0x40boxes wave_gap=3.05 settle=0.5` 且 `r720_survivor=1`；cruise 含 `boxes=85 ... r720_survivor=1`；skyisle 含 `[R656][SKY] script_loaded r720_survivor=1` |
| 守点盒数 | city/highrise 6 图 `guard_boxes=132`；metro 3 图 `guard_boxes=69`；bridge 1/2/3、island 1/3/2、wheat 2/1/2，与静态盒表逐图一致 |
| 选表命中（bridge/outdoor） | 9 图 `[R719][GUARD] selected=<camp>_cN boxes=N` 全部命中预期、无 `NO_TABLE` |
| metro 基线字段 | 3 图 IDLE 行均含 `base_reward=0` |
| cruise 旧表 | 0 张日志出现 `boxes=81`/`guard_boxes=81` |
| 致命错误串 | 0 命中（按 `FATAL ERROR/AN ERROR HAS OCCURRED/SCRIPT ERROR/Failed to compile/...` 自建清单；豁免单条既有 `camera` 实体告警） |
| `Empty spawn area set` | 0 命中 |
| 平台记录 | `residual_process=[]`；`addons_held=13 / addons_restored=13`；单图 31.9–39.0s；截图 1,667,253–2,469,830 B |

**证据强度评估**：24 图复测属 **加载/初始化级冒烟**——能证明“脚本编译通过、日志标记/盒数/选表/base_reward 字段在正式包地图里正确”“无加载期脚本错误/导航缺失/刷怪区空集刷屏”；**不证明**守点状态机在 24 张图上跑过 ACTIVE/波次/DONE（console 图没有触发机关），状态机行为依赖 §5.2 的单图实机探针与静态审计。

### 5.2 特感/Tank 实机探针（`evidence\special_probe_audit.json`）

**独立复算（从 `special_probe_r720.json` 的 `done_entities` 与 repo city 132 盒表现场重算）**

| 判据 | 实测 | 复算 |
|---|---|---|
| 幸存者 4 名（gambler/coach/producer/mechanic） | `sv=1 hp=100 zc=9 team=-999`，钉在 `(1241,1743,483)/(1281,1743,483)/(1201,1743,483)/(1241,1783,483)` | 4 个落点全部落在 132 盒**之外**（`survivors_outside_all_boxes=true`） ✅ |
| 非幸存者 3 个：Charger/Spitter/Tank | `sv=0 team=-999 hp=600/100/4000 zc=6/4/8`，落点 `(3705,2430,527)/(3770,2430,516)/(3705,2470,527)` | 3 个落点全部落在 132 盒**之内**（`non_survivors_inside_boxes=true`） ✅ |
| 两波 | `wave1 fired hold=1.0`、`wave2 fired hold=8.0`，间隔 7.0s；6s 采样 `infected=30/30` | 即特感/Tank 站在 0x40 盒内时闸未被误压，与“R720 过滤把特感排除出幸存者集合”一致 ✅ |
| 奖励自证 | `[R696][CITY] state=DONE reward_spawn_requested=1 reward_entities=4 nearby_total=5 result=PASS` | 基线 1 → 增量 4，PASS；证明 city 基线差值口径工作正常 ✅ |
| 引擎侧异常 | console 中 `Empty spawn area set` 0 行、`SCRIPT ERROR/AN ERROR HAS OCCUR` 0 行 | 复算一致 ✅ |
| 夹具真实性 | 探针 loose `city_c3.bsp`（`10aa576b…`，55,034,088B）与 `city_c3.nav`（`746f36d3…`，20,000,448B）与正式包 `city_campaign.vpk` 内同名条目**逐字节相同**；探针脚本候选 `city_gameplay.nut` SHA 与正式包内嵌/`repo` 当前版本同为 `2e0b99b4…` | `probe_fixture_check.json` ✅ |

**证据强度评估与未覆盖面**
- 这是本轮**最强的行为级证据**：真实游戏内、真实 BSP/NAV、真实正式包脚本、真实 `z_spawn` 特感/Tank，且波次、感染数、奖励、错误计数都有日志。
- 覆盖面局限（均为如实标注，不夸大）：
  1. **只跑了 city_c3 一张图**；metro/bridge/outdoor/cruise 的过滤仅靠静态审计 + 24 图加载级验证，无独立实机探针；skyisle 无 0x40 闸需求。
  2. **特感只覆盖 3/7 类**（Charger/Spitter/Tank）；Boomer/Hunter/Jockey/Smoker 未逐一 spawn（`IsSurvivor()` 是团队绑定，理论上与模型无关，但未实机枚举）。
  3. **未验证“特感站进守点区不会触发 ACTIVE”**：本轮探针把特感钉在 0x40 区，守点区只有 4 名幸存者；R720 的另一处过滤（`PlayerInZone`）在特感进区场景下未被实测。
  4. **`GetTeam()` 回退分支未实测**：本机 `GetTeam()` 不可用（`team=-999`），代码永远走 `IsSurvivor` 主路径；回退分支属死代码路径，暂无环境可验。
  5. **未复测 0x40 闸“真幸存者站进去时压波”的负向场景**（R718/R719 有类似探针，本轮未重做）；本轮只证明了“特感在 0x40 不压波”。
  6. 探针为探针自带 diag 输出 `sv/team/hp`，并非直接打印 `R720_IsLiveSurvivor(p)` 返回值；结论属**行为间接证明**（波次按预期放行 + sv 字段分类一致），逻辑链完整但非白盒打点。

### 5.3 正式包与内嵌脚本（`evidence\vpk_embedded_scripts.json`）

- 9 个 `final_packages\*_campaign.vpk` 文件 SHA-256 与 `final_packages\SHA256SUMS.txt` **9/9 一致**；8 个 R720 重打包包的条目数与报告一致：city 151、highrise 151、metro 92、bridge 28、island 66、wheat 75、cruise 38、skyisle 28；maze 21 条目（未改，且**没有任何 `scripts/vscripts` 条目**——与 R719 “maze 无守点机关”一致）。
- 8 包内嵌脚本 SHA 与 `repo\tool\vscripts\*` 或 `_r720_work\candidate_scripts\*` 逐字节一致；每包内嵌脚本均含 `function R720_IsLiveSurvivor(p)` 与 `r720_survivor=1`，无 `boxes=81`；cruise 内嵌 `R656_FINALE_BOXES` 实数 85 行。

---

## 6. ⑤ R721 后备清单（仅登记，不实施）

> 分类：**P1** = 应优先补的行为级验证/口径缺口；**P2** = 报告已登记或有明确边界的补齐项；**P3** = 低危代码一致性/文档订正。每条带验收判据。

| 编号 | 级别 | 项目 | 背景/证据 | 建议验收判据 |
|---|---|---|---|---|
| R721-1 | **P1** | metro `DISABLED` + `BASE_REWARD` 差值实机探针 | metro 三图 console 均 `base_reward=0`，R720 改动未被实机压到（§4.2、§5.1） | 构造无 `metro_mech_zone` 的注入局，10s 后 console 出现 `state=DISABLED reason=missing_zone` 且不再刷帧；另在有既有补给的 zone 注入局验证 DONE `reward_entities=4 nearby_total=base+4 result=PASS` |
| R721-2 | **P1** | cruise / skyisle 奖励自证补 `BASE_REWARD` 差值口径 | 两者 `CountReward()` 仍为绝对值 `>=4`（S22/S27），既有补给可能假 PASS | mechanisms.mjs 两模板加 `R656_BASE_REWARD`（READY 帧采样）+`delta`，日志同 city/metro；console 两包加载后 IDLE 行含 `base_reward=`；静态审计脚本同步检查 |
| R721-3 | P2 | 特感探针补齐 4 类 + “特感进入守点区”负向用例 | 本轮 CITY 探针仅 Charger/Spitter/Tank 且只在 0x40（§5.2 局限 2、3） | Boomer/Hunter/Jockey/Smoker 全部 `sv=0`；把 Charger 钉进 city_c3 守点区，console 中不出现 `state=ACTIVE`；再放 1 名幸存者进区能正常 ACTIVE |
| R721-4 | P2 | skyisle `info_director` 缺 `targetname` 补全 | 主实现报告 §1 裁定 3、§8-3 已登记 | VMF/BSP 中 `info_director` 有 `targetname`；`EntFire("director","ForcePanicEvent")` 探针两波 infected>0 |
| R721-5 | P2 | island_c1 起点原生 `city_manual_panic` 未动地图、沿用隔离探针方案 | 主实现报告 §8-3 | 要么保持隔离探针并记录为已知项，要么地图侧禁用该原生 panic 并复测 c1 起手 30s 无异常刷怪 |
| R721-6 | P3 | `R719_SAFE_SINCE` 在 IDLE→ACTIVE 与 RESET 时清零 | 当前只在 `OnPostSpawn` 和“当前不安全”分支清零（city L351/L472、metro L286/L409、bridge L264/L387、outdoor L267/L389），跨回合残留旧时间戳可跳过 0.5s 稳定窗（§2.4-7） | 4 脚本在 ACTIVE 入口与 RESET 时加 `R719_SAFE_SINCE = -1.0;`；静态审计断言 `SAFE_SINCE` 赋值点 ≥4 处/文件 |
| R721-7 | P3 | cruise 补 `SAFE_SETTLE` 与 4 静态脚本统一 | cruise 无 `SAFE_SETTLE`（§2.4-8） | 模板加 `R656_SAFE_SETTLE=0.5`/`R656_SAFE_SINCE`，与 `R656_WAVE_GAP` 同构；静态审计 6 模板均有常量 |
| R721-8 | P3 | helper 兜底路径一次性诊断日志 | `IsSurvivor` 与 `GetTeam` 双失效时静默 fail-open（§2.4-3） | `R720_IsLiveSurvivor` 在 gotSv=false 时 `printl("[R720][WARN] survivor_filter_fallback ...")`（每脚本仅首次）；探针/console 断言正常局不出现该行 |
| R721-9 | P3 | 文档订正：R720 报告 §2.1 的日志前缀 | 报告写 `[R656] ...` 泛用前缀，实际为 `[R696][CITY] / [R661][METRO] / [R698][BRIDGE] / [R697][OUTDOOR]`（`state_machine_audit.json`） | 报告文本与 console 实际前缀一致 |
| R721-10 | P3 | 数字口径订正：旧 81 盒过覆盖 | R720 报告转述 “681 格点 = 17,500 u²” 不自洽（681×25=17,025）；连续积分精确值 17,500 u² | 后续文档统一写 “连续积分对称差 17,500 u²（约 700 个 5u 格点）” 或给出格点采样原始计数 |

> 可选观察项（不列编号）：`R720_IsLiveSurvivor` 对 `IsSurvivor()=true` 但 `GetHealth()>0` 的“非存活团队实体”不区分；目前无实机反例。

---

## 7. 信心指数

| 分项 | 分值 | 依据 |
|---|---:|---|
| ① 11 处 player 遍历接入 / 无旧 GetTeam 分支 / 6 份 helper 一致 | **9.5** | 脚本逐行解析 + 文件 SHA 锚定，可重复验证（`player_filter_audit.json`） |
| ① 倒地/死亡语义边界（hp vs 引擎 IsAlive） | **8.0** | 倒地 `SetHealth(300)` 有直接源码（S36/S37）；但 `CBaseEntity::IsAlive()` 实现体不在本源码树，死亡侧为高置信推断 |
| ② cruise 85 盒 == R719 / 旧 81 无残留 / 面积对账 | **9.5** | 逐条数值比对 + 精确并集积分 + 包内嵌脚本重算 + 24 图日志扫描，四路互证 |
| ③ metro 状态机分支与基线口径 | **8.5** | 代码全文逐行读 + 行号索引；未做运行期状态机仿真（只是静态 + console 加载行） |
| ④ 24 图 console 复测独立重算 | **9.0** | 自己重解析 24 份日志并 24/24 一致；局限是加载级冒烟（已在正文标注） |
| ④ special probe 证据强度 | **8.0** | 实机+夹具逐字节一致+独立重算；扣分项：只 1 张图、3/7 特感、缺负向用例、间接行为证明 |
| ④ VPK/九包/锚点/trigger_finale 开关 | **9.0** | 从 VPK 本体只读解析并重算 SHA；BSP 原始字节计数 |
| ⑤ R721 清单可执行性 | **8.0** | 每条带验收判据；部分（如 metro 缺锚点探针构造）需下轮实测验证可行性 |
| **综合** | **8.5 / 10** | ≥7，不标低信心 |

---

## 8. 产物清单（全部位于 `D:\L4D2_Work\_r720_study\`）

- `study.md`（本报告）
- `sources.json`（38 段行号引文 + 15 条证据摘录 + 22 个参照文件快照 SHA-256）
- `tools\r720_static_audit.py`、`r720_logs_audit.py`、`r720_vpk_check.py`、`r720_anchor_check.py`、`r720_finale_check.py`、`r720_sources.py`
- `evidence\diff_{city_gameplay,metro_gameplay,bridge_gameplay,outdoor_gameplay,mechanisms}.diff`（5 份 R720 diff）
- `evidence\player_filter_audit.json`、`cruise_boxes_compare.json`、`guard_tables_vs_r719.json`、`stale_81_scan.json`、`state_machine_audit.json`
- `evidence\console_retest_audit.json`、`special_probe_audit.json`、`vpk_embedded_scripts.json`、`anchor_match.json`、`finale_switch_check.json`、`probe_fixture_check.json`
