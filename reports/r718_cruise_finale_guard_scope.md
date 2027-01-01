# R718：cruise 守点机关 0x40 安全闸精准化（81 盒）+ 两波节流补发 + 四场景实机验证与正式包收口

日期：2027-01-01（本机 Windows 实机；本地提交，不推送）
状态：DONE；cruise 正式包已更新（48,066,670 B / SHA256 `719f91adc3f645d66a430f4f31a3fecaa9a5f9bc1d0826ae9ff7c52af71754b9`），九包 SHA 9/9 通过，README 已同步为“2027-01-01 R718 后”。

## 0. 口径与角色

- **用户要求**：按 `TICK.md` 自动巡航机制持续精修；只在本机 Windows 执行；本地提交不推送；所有代码带中文注释；质量优先；不设时间和额度上限；技术问题由主代理直接裁定，不中途请示；每轮至少一条只读学习线；删除走归档/回收站；探针/实拍截图主代理亲自 Read。
- **主代理裁定**：
  1. R716 的 `R656_CruiseAllOutsideFinale()` 只按 `x >= 600` 半平面判定，属于学习线指出的近似方案，存在漏网与误判，必须按学习线实测的 `SPAWN_FINALE(0x40)` 区覆盖结果重写；
  2. 采用“地图级 `trigger_finale` 开关 + c3 81 个轴对齐盒精确判定”，删除全部旧 `x >= 600` 代码；
  3. 两波 `ForcePanicEvent` 至少间隔 `R656_WAVE_GAP = 3.05s`（覆盖官方 `StartPanicEvent` 3.0s 节流），16s 奖励结算遇第 1 波刚补发时最多顺延 3.05s 等第 2 波真正送出；队友始终留在危险区则到 16+3.05s 仍照常发奖励并如实记录 waves；
  4. 探针增加 `leak` 场景（钉在区 19 的 `(300,300)`，旧 `x>=600` 判定会误放）与 `gate_new_at_pin` 直调记录；实机测试期用 `nb_stop 1` 冻结 BOT 寻路，避免引擎 stuck 救援瞬移污染压波时序（该瞬移是测试干扰，不是脚本闸失败）。
- **只读学习线（子代理 `o_000H7jzrfwc`，已归档 `reports/r718_study_cruise_finale_guard.md` + `reports/r718_study_sources.json`，64,719 B / 50 条来源 S0–S49）**：
  - 实测确认 `trigger_finale` 存在⇒有 FINALE 区只在 cruise / city / highrise / metro 的 c3 成立；cruise 199 个 FINALE 区 x 范围 `-425…2075`，面积口径 23.93%、NAV 网格口径 37.91% 位于 `x<600`，旧半平面在 c3 漏掉 20 个 0x40 区（最近距守点中心约 270.4u，4–5 跳可达；反例区 19 bbox x[225,825] y[150,750] z=208，点 `(300,300)` 在 0x40 但 x=300），同时把 5,975 个 `x>=600` 安全格误判为危险；
  - 发现旧版 gated 测试释放 hold=10.87s 时两波同 tick 发往导演，被 `StartPanicEvent` 3.0s 节流吞掉第 2 波，日志只有 1 次 `STAGE_INITIAL_DELAY → STAGE_MEGA_MOB`，证明仅靠“释放后补发”会在同一 tick 丢波；
  - 发现 R717 补柜使 bridge / island / wheat / maze 等无 `trigger_finale` 主题的 12 张图也存在 1–4 个柜区 0x40，当前守点锚点距最近 FINALE 区 ≥2208u 暂无现实暴露，但未来若加同类守卫不能照搬 `trigger_finale` 开关；`0x8000`（区 55，0x8040）只影响终局刷怪集与出口安全区，不影响 0x40 闸判定；`Area.GetSpawnAttributes()` 可用性未验证；
  - 静态推演 c1→c2 换关后柜不误标已用（信心 7.5，未实机）。

## 1. 核心结论

1. **学习线纠偏直接改写最终实现**：初版“`trigger_finale` 开关 + `x>=600` 半平面”已整体废弃；最终 `R656_CruiseAllOutsideFinale()` 在 `trigger_finale == null` 时直接放行（c1/c2），否则逐存活玩家用 `R656_PointInFinaleBox()` 判断是否落入 81 个盒（x/y 闭区间，z 下容差 24、上容差 72）。盒表由学习线 `finale_box_cover_r718.json` 的 81 条 `[x0,x1,y0,y1,zlo,zhi]` 原样嵌入，静态审计逐项比对一致，`(300,300,208)` / `(1040,0,640)` 命中、守点中心 `(0,0,208/244)` 排除，无任何旧 `x>=600` 残留。
2. **两波节流与奖励顺延落地**：新增 `R656_LAST_WAVE_AT`（初值 -100，ACTIVE 与 `OnPostSpawn` 重置）与 `R656_WAVE_GAP = 3.05`；两波以 `if / else if` + `safe_now && gap_ok` 触发；`r656WaitWave2` 让奖励结算最多等到 `16 + 3.05s` 把第 2 波真正送出后再 DONE。`OnPostSpawn` 版本标记为 `[R656][CRUISE] script_loaded r718_guard=0x40boxes wave_gap=3.05`。
3. **只改 VScript，几何零变化**：`gameplay_mech.nut` 10,563→17,082 B（SHA256 `aba3469e68735e924c8996d6bf071d1bbb6f69a967f7a09b99cc3b7a9e603f4e`，三关一致），`urban_random.nut` 5,629 B 未变（SHA `2bcfaf20…`）；VMF 与 R716 逐字节一致，BSP / NAV 与 R716 基线同哈希（c1 BSP 12,006,929 / NAV 1,497,400；c2 11,825,735 / 1,451,768；c3 11,762,109 / 1,101,961），静态审计 3/3 PASS（`audit_r718.json`）。
4. **四场景实机探针全 PASS**（每场景 `waves=1/2`、`wave_gap_actual ≥ 3.0`、导演阶段行 `staring_line_count=2`、`too_soon_count=0`、`empty_spawn_error_count=0`、`script_errors=[]`、`reward_entities=4 PASS`、`survivor_stuck_count=0`、`max_wave_infected > 0`）：
   - positive（c3，全员守点区）：两波 hold **1.0 / 8.0**（间隔 7.0s），6s 感染数 **31 / 31**；
   - gated（c3，BOT 钉 `(1040,0,644)` 在 0x40）：释放前 0 波，≥11s 释放时 hold=10.8667 补发第 1 波，第 2 波 hold **14.0**（实际间隔 **3.1333s**），release_before_wave1/2 均 true，感染数 **33 / 33**；
   - leak（c3，BOT 钉 `(300,300,244)`，落在区 19 且 x=300<600）：pin_x_max=300、old_x600_safe=1（旧算法认为安全会误放）；实际释放前 0 波，释放后 hold **10.8667 / 14.0**（间隔 **3.1333s**），感染数 **32 / 32**；
   - c1_bypass（c1 无 trigger_finale、无 0x40，BOT 钉 `(1040,0,644)`）：两波照常 hold **1.0 / 8.0**（间隔 7.0s），感染数 **30 / 30**，不释放。
5. **正式包收口完成**：重打包 38→38 条，仅替换 `scripts/vscripts/gameplay_mech.nut` 1 件，其余 37 条逐字节一致；旧 R716 正式包 48,060,151 B / `5c4a2353…` → 新包 **48,066,670 B / `719f91ad…`**；候选 VPK console 复测 3/3 PASS（三图均打印新脚本标记、Missing Hiding Spot=0、Corrupt navigation=0、console 坏行 0、addons 13/13 恢复、无残留进程）；`final_packages/SHA256SUMS.txt` 九包 9/9 一致，README 标题与 cruise 行/叙述已改，本轮先前写入的旧候选描述已清除。

## 2. 学习线暴露的旧方案缺陷与修正依据（`_r718_study\study.md`、`tools\evidence\*_r718.json`）

| 项目 | 旧 `x>=600` 半平面 | 81 盒精确判定 |
|---|---|---|
| 覆盖口径 | x 坐标一刀切 | 199 个 0x40 NAV 区合并的 81 个轴对齐盒（5u 网格 158,100 点校验 0 漏 0 误） |
| c3 漏网 | 20 个 0x40 区在 x<600（含区 19 bbox x[225,825]，点 (300,300) 距守点中心 270u） | 命中 `(300,300,208)`，不依赖 x |
| c3 误判 | 5,975 个 x>=600 安全格被视为危险（会误压波） | 仅 0x40 盒内为危险 |
| 受保护地图 | 对 c1/c2 也会因 x>=600 误压 | `trigger_finale` 缺失直接放行；仅 c3 启用盒表 |
| z 方向 | 未建模 | 下容差 24 / 上容差 72，覆盖站立 z=208/244、下台阶与跳跃 |
| 两波延迟补发 | 同 tick 两波被 3s 节流吞第 2 波（旧 gated 仅 1 次阶段行） | 间隔 3.05s，14.0−10.8667=3.1333s，阶段行 2/2 |
| 奖励结算 | hold≥16 即 DONE，可能丢第 2 波 | 第 1 波刚补发时最多顺延 3.05s 等第 2 波，再 DONE |

> 说明：`gate_new_at_pin=-1` 是探针调用 `R656_CruiseAllOutsideFinale()` 时因 VScript 每个 `logic_script` 独立作用域、跨脚本函数不可见所致（探针返回 -1 仅记录），**不是闸函数失败**；闸的实际行为由脚本自身 `[R656][CRUISE] state/wave` 日志、静态审计盒表比对及四场景实机结果共同判定。

## 3. 代码改动（`tool/lib/mechanisms.mjs`，全部带中文注释）

1. cruise 段新增 `R656_FINALE_BOXES`（81 条 `[x0,x1,y0,y1,zlo,zhi]`，逐条与 `finale_box_cover_r718.json` 对齐）、`R656_Z_TOL_DOWN=24`、`R656_Z_TOL_UP=72`、`R656_WAVE_GAP=3.05`、`R656_LAST_WAVE_AT=-100`；
2. 新增 `R656_PointInFinaleBox(o)`（逐盒闭区间 + z 容差）与重写 `R656_CruiseAllOutsideFinale()`（`trigger_finale` 开关 → 遍历存活玩家 → 81 盒判定）；删除旧 `x>=600` 逻辑；
3. `R656_LAST_WAVE_AT` 在 ACTIVE 与 `OnPostSpawn` 重置；`Update()` 中两波改用 `safe_now && gap_ok` + `if / else if`，触发时记录 `R656_LAST_WAVE_AT`；
4. `hold >= 16` 奖励段增加 `r656WaitWave2` 顺延逻辑；
5. `OnPostSpawn` 版本标记改为 `script_loaded r718_guard=0x40boxes wave_gap=3.05`；
6. 探针与验证工具同步升级（`_r718_work\r718_mech_probe.tmpl.nut` 增加 `__STRAY_POS__`、`gate_new`/`old_x600_safe`、`nb_stop 1`；`run_mech_r718.py` 支持 positive/gated/leak/c1_bypass 与强判据；`audit_r718.py` 复核盒表/旧代码清零；`repack_campaigns_r718.mjs`、`run_console_retest_r718.py`、`update_final_packages_r718.py` 重跑）。

## 4. 静态审计（`_r718_work\logs\audit_r718.json`）

- `all_ok=true`；三关 `vmf_equal_r716=true`，BSP/NAV 哈希与 R716 基线相同（仅 VScript 变化）；
- 实体：c1 112、c2 142、c3 100；三关 `dead_mechanisms_left=[]`，柜 `HealthCount=2`；c1/c2 `trigger_finale=0`、`info_changelevel=1`、NAV FINALE=0/CK=6/RESCUE=0；c3 `trigger_finale=1`、`info_changelevel=0`、NAV FINALE=199/CK=0/RESCUE=1；
- 脚本三关一致：`urban_random` 5,629 B / `2bcfaf20…`；`gameplay_mech` 17,082 B / `aba3469e…`，`mech_has_map_switch=true`、`mech_has_box_fn=true`、`mech_has_wave_gap=true`、`mech_has_old_x600=false`、`box_count=81`、`boxes_match_study=true`、`boxes_hit_leak_300_300_208=true`、`boxes_hit_pin_1040_0_640=true`、`boxes_exclude_center_208_and_244=true`；NAV 头 `bspSize` 与 BSP 字节一致。

## 5. 四场景实机探针（`_r718_work\logs\mech_*_r718.json` / `mech_*_console_r718.log`）

> 每次测试前按既定纪律确认游戏 `console.log` 无报错；四张截图 `shots/mech_r718/{positive,gated,leak,c1_bypass}_*.png` 已主代理亲自 Read，可见游戏画面 + 探针 console 叠影与 `state=ACTIVE/DONE` 日志。

| 场景 | 地图 / 钉位 | finale_ents | pin_x_max / old_x600_safe | 释放与放波（hold s） | 波间隔 s | 6s 感染数 | 判据结果 |
|---|---|---:|---|---|---:|---|---|
| positive | c3 全员守点区 | 1 | 40 / 1 | 不释放；wave1 1.0 / wave2 8.0 | 7.0 | 31 / 31 | ok=true，reason `c3_positive_waves_and_reward_ok` |
| gated | c3 BOT `(1040,0,644)`（盒内） | 1 | 1040 / 0 | 释放 hold=10.8667 → wave1 10.8667 / wave2 14.0；release_before 均 true | 3.1333 | 33 / 33 | ok=true，reason `c3_gated_release_then_waves_ok` |
| leak | c3 BOT `(300,300,244)`（区19，x<600） | 1 | 300 / 1（旧算法误判安全） | 释放 hold=10.8667 → wave1 10.8667 / wave2 14.0；release_before 均 true | 3.1333 | 32 / 32 | ok=true，reason `c3_leak_x_lt_600_blocked_by_boxes_ok` |
| c1_bypass | c1 BOT `(1040,0,644)`，无 trigger_finale | 0 | 1040 / 0 | 不释放；wave1 1.0 / wave2 8.0 | 7.0 | 30 / 30 | ok=true，reason `c1_without_finale_unaffected_ok` |

统一判据：四场景 `markers.loaded/script_loaded/guard_marker_ok/wave_gap_marker_ok=true`，`staring_line_count=2`、`too_soon_count=0`、`empty_spawn_error_count=0`、`script_errors=[]`、`reward_entities=4`、`reward_result_pass=true`、`survivor_stuck_count=0`、`wave1_fired=wave2_fired=1`、`max_wave_infected` 分别 31/33/32/30；`state_done_line="[R656][CRUISE] state=DONE hold=16 waves=2"`。

**排错披露**：加入 `nb_stop 1` 之前，leak 首跑在 hold≈9.57s 被引擎 `SurvivorBot(Coach) stuck ... forced to next path goal position (-196,118,226)` 瞬移出区，造成 wave1 早放、`release_before_wave1=false`；初版 gated 也出现过同类瞬移早放。加 `nb_stop 1` 后 gated/leak 均稳定压到释放时刻，`survivor_stuck_count=0`，四场景正式数据采用加 `nb_stop 1` 后的最终轮。

## 6. 候选 VPK 重打包与 console 复测

- 重打包（`logs/repack_cruise_vpk_r718.json`、`repack_all_r718.json`）：`issues=[]`、`ok=true`；旧 R716 `baseline_final/cruise_campaign.vpk` 48,060,151 B / `5c4a2353cdd249eb5cad2c2682f63886e81591f39826750e874cba7acc699462` → 新候选 48,066,670 B / `719f91adc3f645d66a430f4f31a3fecaa9a5f9bc1d0826ae9ff7c52af71754b9`；38→38 条，`replaced=["scripts/vscripts/gameplay_mech.nut"]`（17,082 B / `aba3469e…`），`unchanged_entries_checked=37`；
- console 复测（`logs/console_retest_r718.json`、`logs/console_cruise_c{1,2,3}_r718.log`）：`all_pass=True`、`maps=3`；c1/c2/c3 用时 **32.9 / 32.5 / 32.4s**，load/precheck/postcheck 全真，`Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad=[]`，addons 暂存 13 项恢复 13 项、无残留进程；三图 console log 均出现 `r718_guard=0x40boxes wave_gap=3.05`；截图 `shots/console_r718/cruise_c1_r718.png` 1,957,284 B、c2 2,055,424 B、c3 2,190,011 B，已主代理亲自 Read（c1 灯塔甲板与角色、c2 室内大厅、c3 室内走廊，正常第一人称）。
- 正式包收口（`logs/final_update_r718.json`）：复制新候选 VPK 到 `D:\L4D2_Work\final_packages\cruise_campaign.vpk`，重写 README 第 4 行叙述（清除本轮中间候选旧段）与 cruise 表格行，更新 `SHA256SUMS.txt`；九包全部重算 SHA 与表中一致（9/9），其他八包未动。

## 7. 残余风险与后续（已写入 `QUEUE.md` R719）

1. **其他主题守点机关缺同类 0x40 安全闸**：`city / highrise / metro` c3 同样存在官方 `trigger_finale` 与大范围 FINALE 区，若队友在守点期间单独跑进终局区，现有守点脚本的 `ForcePanicEvent` 仍可能触发空 battlefield；`bridge / island / wheat / maze` 因 R717 补柜也有 1–4 个 0x40 区（无 `trigger_finale`，锚点距最近 0x40 ≥2208u，当前暴露低）。R719 应逐主题审计并给守点机关加通用精确闸（按 NAV 区属性或逐图盒表，不能照搬 `trigger_finale` 开关），配静态暴露距离与实机探针验收。
2. c1→c2 换关后柜使用的跨图状态仅静态推演（信心 7.5），未实机；
3. `Area.GetSpawnAttributes()` API 可用性未验证；`0x8000`（区 55）只影响终局刷怪集/出口安全区，未纳入本轮闸；
4. R706 IN_PROGRESS（候 2027-01-01 14:00 后大流量窗口）、R634 BLOCKED 保持原状。

## 8. 信心指数（用户规则：低于 7 需标注，本轮各项均 ≥7）

- 81 盒表与静态审计（逐项对学习线 JSON、命中/排除测试）：**9.0/10**；
- `trigger_finale` 地图开关与 c1/c2 放行结论：**9.0/10**；
- 四场景实机（含漏网区 19 回归与 3.05s 节流，各 2 阶段行 + 奖励 4 件）：**8.8/10**；
- 奖励顺延逻辑（实现明确、实机 hold=16/14 场景已验证，但“队友全程留危险区至 19.05s 仍发奖”未单独实机）：**8.2/10**；
- 正式包/九包/README/console 复测：**9.5/10**；
- 综合：**8.8/10**。

## 9. 证据索引

- 学习线：`D:\L4D2_Work\_r718_study\study.md`、`sources.json`、`tools\evidence\finale_box_cover_r718.json`、`finale_leak_r718.json`（归档 `reports/r718_study_cruise_finale_guard.md`、`r718_study_sources.json`）；
- 工作/日志/截图：`D:\L4D2_Work\_r718_work\`（`audit_r718.py`/`audit_r718.json`、`run_mech_r718.py`、`mech_*_r718.json`、`console_retest_r718.json`、`repack_*_r718.json`、`final_update_r718.json`、`shots\mech_r718\`、`shots\console_r718\`）；
- 正式包：`D:\L4D2_Work\final_packages\cruise_campaign.vpk`（48,066,670 B / `719f91ad…`）、`SHA256SUMS.txt`、`README.md`。
