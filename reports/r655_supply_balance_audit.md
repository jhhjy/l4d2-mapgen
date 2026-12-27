# R655 物资分布与玩法平衡审计报告（最终版）

> 状态：**最终版（2026-12-27 19:32 收口）**——四类 12 图源码、重建、NAV、裁剪、重打包、隔离复编、九图正式预览/目检、maze 配给架实拍/目检与最终门禁均已完成；本报告不再保留待回填占位。
> 约定：**「既成事实」**= 有日志 / JSON / VMF 实查证据；文中数字均来自本机日志或产物实测。最终收口新增事实汇总见 §10。
> 统计快照：`D:\L4D2_Work\_r655_work\r655_stats.json`（内含 `generated_at`、`checks`、`pending_items`、`round_evolution`）。
> 复跑：`python D:\L4D2_Work\_r655_work\summarize_r655.py`（全部路径可参数化；默认目录已是最终口径：maze=`out_maze_build_r3`、bridge=`out_bridge_build_r4`、cruise=`out_cruise_build_r6`、skyisle=`out_skyisle_build_r5`）。
> 注：最终产物为 **r5（真实武器实体 + `point_template` + `env_entity_maker.ForceSpawn`）/ r6（cruise 后部甲板补光）** 两轮之后的结果；**r4（只给 spawner 补 `spawnflags=2`）已被实拍证伪、不是最终版**，其产物与预览只作为回修过程证据留档（详见 §4）。
> 快照时点（`r655_stats.json` `generated_at` = 2026-12-27T18:49:15+08:00）：**最终数据已全部落地**——最终轮 nav_generate（18:21:26–18:29:13，`NAVGEN_FINAL_DONE`；`logs\navgen2_{bridge,cruise,skyisle}_final_summary.txt` 各 3 行 `NAVGEN2_OK=1`）→ 最终裁剪（18:30:31–36，`logs\prune_all_nav_r655_final.log` 12 个 `PRUNED` + `NAV_PRUNE_ALL_DONE`，逐图报告在 `nav\prune_reports\*.json`）→ 最终重打包（18:30:50–55，`logs\package_all_r655_rerun.log` 四类 `exit=0`，VPK 均含 3 个 `maps/*.nav`）→ 最终审计（`logs\audit_supplies_after_r655_final.log` 18:31:16；`item_inventory_after.json`）→ 隔离复编 12 图 `vbsp/vvis/vrad` 全 `exit=0`（`logs\stage_logs_r655_summary.txt` 18:34:28，`R655_STAGE_LOGS_DONE`）→ **九图正式预览 18:34:46–18:48:55 全部完成**：九图全部 `exit=0 png=5`、`=== PREVIEW_SHOOT DONE 18:48:55 ===`，图片在 `shots\final_preview\<map>\`（9 图 × 5 = 45 张），逐图日志 `logs\shoot_final_preview_fin_<map>.log` 已落盘；`checks.preview_final_shots_done=true`。
> 本报告已收口：§0 原 TBD 已由最终九图预览/补拍、maze 配给架实拍与 `logs\gate_r655_final_summary.txt` 回填；maze 最终产物为 `out_maze_build_r3`（c2 压架岩石回修），其余三型仍为 bridge r4 / cruise r6 / skyisle r5。

---

## 0. 一页结论

**既成事实**

1. 四类 12 图的物资分布已完成"审计基线 → 改后复测"两轮，全量对比在 `r655_stats.json` 的 `categories.<类型>.maps.<图>` 与 `totals`（改后审计 JSON 已于最终 r5/r6 产物上重跑，`type_totals` 双向核对通过）。
2. maze：删掉走廊撒枪/满地补给旧法，改为 **12 个配给架/图**（安全屋长柜 + 路旁 4 + 探索 4 + 油桶支路 3），**10 把真实枪进 `point_template`**；总补给实体 113/115/117 → 37/35/37，512u 内最大聚集 33/33/28 → 7/7/7。三图几何核验 36 架全部 0 缺刷体 / 0 重叠 / 0 计数不符，期望 30 件 = 实有 30 件。
3. bridge：新增中段 `weapon_cache` 4 处/图（泵动→铬霰→M16→猎枪梯度），修掉管雷类名拼写（`weapon_pipebomb_spawn` → `weapon_pipe_bomb_spawn`）；**6 把计划内枪械为真实武器实体 + 模板强制生成**，弹药/医疗/投掷仍用 `spawnflags="2"` 必刷 spawner。改后：6 把真实枪/图、投掷物 4–6/图、弹药 5–6/图、药/肾上腺素 2/图。
4. cruise / skyisle：删掉 `weapon_item_spawn` 通用池（20/13 → 0）和双写的真实枪实体（3 → 0），改为确定性单件补给计划（cruise 19 点、skyisle 12 点）+ **8 把真实枪梯度（`weapon_smg` … `weapon_sniper_military`，模板强制生成）**；总实体 37 → 28（cruise）、28 → 21（skyisle）。
5. 回修链（每一轮的失败/成功均有日志或 VMF 证据）：
   - **r2**（16:29 首版 R655）：枪点 +32u、露天点旧坐标、全部 `weapon_*_spawn` 无 spawnflags；
   - **r3**（17:25，露天点改净空带 + 枪点改显式偏移）：r3 预览（17:38–17:42）实拍只见补给堆不见枪，15 张预览已归档 `shots\obsolete_preview_r3_missing_spawnflags_20261227_174437`；
   - **r4**（17:45–17:47，三类全部 `weapon_*_spawn` 补 `spawnflags="2"` Must Exist，官方 FGD L787）：**仍失败**——r4 正式预览（18:02–18:07）`cruise_c1/c2/c3` 分别 1/1/2 张黑片（`logs\shoot_final_preview_r655r4_summary.txt` 与逐图日志），且实拍画面 **cruise_c1 shot0 只有弹药堆、枪位为空**（`r4` 用 BSP 实体 lump 实测 28 个 spawner 全带 `spawnflags=2`）→ 结论：**只加 Must Exist 不足以让枪在"开图且无人靠近"时落地**；r4 预览 15 张已归档 `shots\obsolete_preview_r4_spawner_no_show_20261227_180835`；
   - **r5**（18:09:50–18:12:07，三类计划内枪全部改为**真实武器实体（去 `_spawn` 后缀）+ `point_template` + `env_entity_maker` + 开图 `logic_auto.OnMapSpawn → ForceSpawn`**，与 maze 同链路；弹药/医疗仍用 must-exist spawner）：测试实拍 `cruise_c1`（18:12:50–18:14:24，`logs\test_r5_cruise_c1_shoot.log`）**确认枪体可见**（SMG / M16 / 猎枪 / 狙击；画面目视为主代理/用户实拍确认）；但 r5 该图 `deck2_rifle` 亮度 20.4 判 `BLACK`（4 ok / 1 black，`pass=False`），`deck1_chrome` 25.5 贴线；
   - **r6**（cruise 重建 18:15:47–18:17:03，`gen_cruise.mjs` L1050–1051 后部甲板加两盏补光 `lampline`）：VMF 实查 `out_cruise_build_r6` 三图 light 数 24→26 / 24→26 / 27→29，新增 `origin "-1200 -464 304" _light "190 210 225 200"` 与 `origin "-992 464 512" _light "190 210 225 220"`；测试实拍 `cruise_c1`（18:17:17–18:18:51，`logs\test_r6_cruise_c1_shoot.log`）：48.0 / 90.0 / 92.5 / 78.3 / 65.9，`GATE=pass=True total=5 ok=5 black=0 over=0`。
6. 最终产物（产物文件实测 SHA256 与字节数）：maze `out_maze_build_r3`（BSP 17,320,136 / 16,334,484 / 26,228,704；VPK 95,706,185 B，21 条目，含 3 个 nav，19:12:27 重打包）；bridge `out_bridge_build_r4`（BSP 3,081,112 / 4,380,048 / 2,566,492；VPK 45,691,088 B，23 条目，含 3 个 nav，18:30:53）；cruise `out_cruise_build_r6`（BSP 10,510,184 / 10,331,428 / 10,207,024；VPK 41,833,945 B，37 条目，含 3 个 nav，19:12:30）；skyisle `out_skyisle_build_r5`（BSP 3,738,348 / 3,929,956 / 3,609,120；VPK 22,220,069 B，27 条目，含 3 个 nav，19:12:31）。四类最终重打包（maze r3 后复跑）均 `exit=0`，四类最终目录里的 `.nav` 与 `nav\pruned\*.nav` 逐字节一致（`checks.nav_file_in_outdir_equals_pruned_all=true`、`<类型>_nav_in_vpk=true`）。
7. NAV 孤岛裁剪（最终口径）：12 图 raw → `tool/nav_prune_orphans.py` 裁剪。cruise 三图是重灾区（raw 连通域 50/56/51、主连通占比 82.2%/79.4%/74.0%）；最终裁剪 areas：cruise 1485→1221 / 1468→1166 / 1257→930；skyisle 1651→1642 / 3506→3497 / 1710→1699；bridge 125→125（no_change）/ 483→476 / 177→177（no_change）；maze 495→482 / 668→649 / 494→479。`checks.nav_fresh_vs_final_bsp_all / nav_prune_report_matches_final_bsp_all / nav_file_in_outdir_present_all / nav_file_in_outdir_equals_pruned_all` 全为 true。
8. 最终审计（`item_inventory_after.json`，18:31:16）：按"**最终实装物资计数**"口径（见 §1.4 口径说明）——maze 每图 37/35/37（真实枪 10/10/10、ammo 10/9/10、急救 4/3/4、药+肾上腺素 5、投掷 5、任务油桶 3）；bridge 每图 20/23/23（真实枪 6/6/6、ammo 5/6/6、急救 3、药+肾上腺素 2、投掷 4/6/6）；cruise 每图 28（真实枪 8、ammo 8、急救 2、药+肾上腺素 5、投掷 5）；skyisle 每图 21（真实枪 8、ammo 5、急救 2、药+肾上腺素 3、投掷 3）。通用池与 `weapon_*_spawn` 刷枪点计数均已归 0；四类 `type_totals` 双向核对通过。
9. 隔离复编（`logs\stage_logs_r655_summary.txt`，18:34:28）：四类 12 图 `vbsp=0 vvis=0 vrad=0` 全 0 退出，`R655_STAGE_LOGS_DONE`（逐图耗时 maze 18.2/13.3/16.5 s、bridge 4.8/7.9/4.8 s、cruise 24.8/24.5/25.7 s、skyisle 12.4/13.2/11.6 s；逐图 `logs\stage_<map>\vbsp|vvis|vrad_<map>.log`）。
10. 快照（18:49:15，历史时点）`checks` 为 false 的 4 项：`maze_spawners_all_must_exist`（口径差，见 §3.1）、`r5_test_shoot_gate_pass`（属预期：r5 测试图 `deck2_rifle` 黑片，正是 r6 补光的起因）、`hiding_spot_warnings_zero`（最终预览 console 复测 cruise_c2=237、cruise_c3=27 仍在，见 §4.8）、`final_gate_summary_present`（当时待最终门禁）。`pending_items` 3 条（maze spawner flag；Missing Hiding Spot；当时最终门禁）。**最终收口已补跑：`logs\gate_r655_final_summary.txt` 已生成、12 行且 exit=0，`R655_FINAL_GATE_DONE`；maze c2 岩石回修后 r3 复编/复拍也已完成（见 §10）。**
11. 九图正式预览已完成（`logs\shoot_final_preview_r655final_summary.txt`，18:34:46–18:48:55，`=== PREVIEW_SHOOT DONE 18:48:55 ===`）：cruise_c1（18:36:21）、cruise_c2（18:37:56）、cruise_c3（18:39:30）、skyisle_c1（18:41:04）、skyisle_c2（18:42:38）、skyisle_c3（18:44:12）、bridge_c1（18:45:47）、bridge_c2（18:47:21）、bridge_c3（18:48:55），**九图全部 `exit=0 png=5`**，`shots\final_preview\<map>\` 共 45 张，`checks.preview_final_shots_done=true`。初始九图全部 `GATE=pass=True 5/5`；其中 bridge 三图因出生机位贴面混凝土于 18:49:22–18:54:05 重拍（最终 `GATE=pass=True 5/5`），主代理逐图目检确认枪体/弹药/医疗可见，详见 §10。

**最终实拍与最终门禁（收口回填）**

- **最终门禁**（`logs\gate_r655_final_summary.txt`，`R655_FINAL_GATE_DONE`，exit=0）：maze c1–c3、bridge c1–c3 全部 `score=100 PASS=23 NOT_MET=0 UNKNOWN=0 MISMATCH=0 INFO=1`；cruise c1–c3 `score=85 PASS=14 NOT_MET=3 UNKNOWN=3`（`mat.distinct>=18` 实测14、`visual.family_ok>=5` 1类 structure、`visual.roof_form` 0；UNKNOWN 为缺 `.gen.stats.json` 的 door_clear/fog/brush_planes，均非 R655 物资回归）；skyisle c1–c3 `score=85 PASS=13 NOT_MET=4 UNKNOWN=3`（`mat.top3<=75%` 实测94.31%、`distinct=7`、`family_ok=1`、`roof_form=0`；UNKNOWN 同上）。
- **最终实拍**：九图正式预览 45 张（`logs\shoot_final_preview_r655final_summary.txt` 九图全部 exit=0 png=5 → bridge 因机位重拍三图，`logs\shoot_final_preview_r655final_bridge_fix_summary.txt` 18:49:22–18:54:05 三图 exit=0 png=5，最终全部 `GATE=pass=True total=5 ok=5 black=0 over=0 cont=0`）；逐站亮度与主代理目检结论见 §10.2。

**已知遗留（非占位；既有事实，主代理已裁定：不阻塞 R655 收口，NAV 裁剪告警入 R658 队列跟踪）**

- 最终裁剪后的 nav 在最终预览实拍 console 里仍有 `Corrupt navigation data. Missing Hiding Spot`：仅 cruise_c2=237、cruise_c3=27（18:37 / 18:39 的最终 console）；其余 7 图（cruise_c1、skyisle_c1–c3、bridge_c1–c3）均为 0；生成态 navgen console 全 0，根因未定位（见 §4.8）。
- maze 配给架上的 spawn 类补给（ammo/急救/药片/燃烧瓶/管雷/肾上腺素）在 VMF 中无 `spawnflags=2`（24/22/24 个/图），与另三类口径不一致（见 §3.1）。
- cruise 露天 5 点净空/支撑、skyisle 点 4/5 收边偏移只有代码注释 + VMF 坐标证据，未跑独立三维净空复核（见 §4.7）。
- maze key66 汇总中 c1 旧批次 `run_wide.json` 记 ok=65/66、1 张过曝（`PLAZA_A_下`，属 R627 已目检既有边缘过曝，c1 VMF 与 r2 逐字节同故沿用旧图）；c2 r3 重拍 66/66 pass=True、c3 66/66 pass=True；最终门禁三图均 `score=100`，该 1 张未导致门禁退化（见 §10.3）。

---

## 1. R655 范围与方法

### 1.1 范围

- 本轮改动：**maze（c1–c3）、bridge（c1–c3）、cruise（c1–c3）、skyisle（c1–c3）**，共 4 类 12 图。
- 不在本轮改动范围（仅基线审计日志里保留观测行）：city/highrise、metro、island、wheat 等其余战役。

### 1.2 方法（全部可复核）

1. **基线审计**：`_r655_work\audit_supplies_r655.py` 只读解析 VMF，把补给实体归 8 类并输出 `item_inventory_baseline.json`：
   - `ammo`、`first_aid`、`pills_adrenaline`、`throwables`、`firearms_actual`（真实武器实体直摆）、`firearms_spawn`（`weapon_*_spawn` 刷枪点）、`generic_item`（`weapon_item_spawn` 通用随机池）、`objective_gascan`（任务油桶）；
   - 结构指标：`cluster_512_max_supplies`（512u 内最大聚集件数）、`spawn_600_all_share` / `spawn_600_firearms_share`（出生点 600u 内补给占比）、`generic_item_enabled_slots_mean`（通用池平均开启槽位数）、`class_counts_all`（逐类名计数）。
2. **改后复测**：`audit_supplies_r655_after.py` → `item_inventory_after.json`（已按最终目录 `out_maze_build_r3` / `out_bridge_build_r4` / `out_cruise_build_r6` / `out_skyisle_build_r5` 重跑；r5 把计划内枪从 spawner 改为真实武器实体后：`firearms_actual` = 10/6/8/8，`firearms_spawn` = 0）。
3. **汇总**：`_r655_work\summarize_r655.py` → `r655_stats.json`（字段：四类 baseline/after 逐图计数与差值、raw/pruned NAV、BSP/VMF/VPK 字节数与 SHA256、VPK 条目解析、构建/打包/NAV 日志旁证、**每图 VMF 模板链实查 `template_chain`、cruise r5→r6 补光差集 `lights_diff_vs_r5`、回修轮次证据 `round_evolution`**、`checks`、`pending_items`）。
4. **配给架几何核验**：`r655_geometry_verify.json`（每架：物品数一致、刷体缺失、重叠、离墙 gap）。
5. **NAV**：生成态审计 `navgen2\<图>\audit_gen.json`（areas/components/main_share/outside_main）→ `nav_prune_orphans.py` 裁剪 → 报告 `nav\prune_reports\<图>.json`（r3 留档在 `nav\prune_reports_r3_pre_mustexist`）。
6. **构建/打包旁证**：`build_type_campaign.ps1` 日志 + 驱动日志 + `vpkl` 清单 + VPK 目录树解析（脚本直接读 VPK 字节确认 `maps/*.bsp` / `maps/*.nav` 条目）。
7. **实拍证据**：`logs\test_r5_cruise_c1_shoot.log`、`logs\test_r6_cruise_c1_shoot.log`（`parse_shoot_log` 解析逐站亮度与 `GATE=` 行）；r3/r4 预览日志分别建档在 `round_evolution.r3_preview` / `r4_preview`。

### 1.3 改后物资对比（既成事实，来源 `r655_stats.json`）

#### maze

| 图 | 总实体 | ammo | 真实枪实体 | 刷枪点 | 急救 | 药/肾上腺素 | 投掷物 | 通用池 | 任务油桶 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| maze_c1 | 113 → 37 | 37 → 10 | 18 → 10 | 15 → 0 | 18 → 4 | 8 → 5 | 11 → 5 | 3 → 0 | 3 → 3 |
| maze_c2 | 115 → 35 | 38 → 9 | 18 → 10 | 15 → 0 | 19 → 3 | 8 → 5 | 11 → 5 | 3 → 0 | 3 → 3 |
| maze_c3 | 117 → 37 | 39 → 10 | 18 → 10 | 15 → 0 | 20 → 4 | 8 → 5 | 11 → 5 | 3 → 0 | 3 → 3 |
| **合计** | 345 → 109 | 114 → 29 | 54 → 30 | 45 → 0 | 57 → 11 | 24 → 15 | 33 → 15 | 9 → 0 | 9 → 9 |

| 图 | cluster_512 最大聚集 | 600u 内全补给占比 | 600u 内枪械占比 | 通用池平均开启槽 |
|---|---:|---:|---:|---:|
| maze_c1 | 33 → 7 | 0.283 → 0.189 | 0.667 → 0.4 | 13 → 0 |
| maze_c2 | 33 → 7 | 0.278 → 0.2 | 0.667 → 0.4 | 13 → 0 |
| maze_c3 | 28 → 7 | 0.239 → 0.189 | 0.667 → 0.4 | 13 → 0 |

#### bridge

| 图 | 总实体 | ammo | 真实枪实体 | 刷枪点 | 急救 | 药/肾上腺素 | 投掷物 | 通用池 | 任务油桶 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bridge_c1 | 8 → 20 | 1 → 5 | 0 → 6 | 2 → 0 | 3 → 3 | 0 → 2 | 2 → 4 | 0 → 0 | 0 → 0 |
| bridge_c2 | 11 → 23 | 2 → 6 | 0 → 6 | 2 → 0 | 3 → 3 | 0 → 2 | 4 → 6 | 0 → 0 | 0 → 0 |
| bridge_c3 | 11 → 23 | 2 → 6 | 0 → 6 | 2 → 0 | 3 → 3 | 0 → 2 | 4 → 6 | 0 → 0 | 0 → 0 |
| **合计** | 30 → 66 | 5 → 17 | 0 → 18 | 6 → 0 | 9 → 9 | 0 → 6 | 10 → 16 | 0 → 0 | 0 → 0 |

| 图 | cluster_512 最大聚集 | 600u 内全补给占比 | 600u 内枪械占比 | 通用池平均开启槽 |
|---|---:|---:|---:|---:|
| bridge_c1 | 3 → 6 | 0.375 → 0.15 | 1.0 → 0.333 | 0 → 0 |
| bridge_c2 | 6 → 6 | 0.455 → 0.217 | 1.0 → 0.333 | 0 → 0 |
| bridge_c3 | 4 → 4 | 0.364 → 0.174 | 1.0 → 0.333 | 0 → 0 |

#### cruise

| 图 | 总实体 | ammo | 真实枪实体 | 刷枪点 | 急救 | 药/肾上腺素 | 投掷物 | 通用池 | 任务油桶 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cruise_c1 | 37 → 28 | 7 → 8 | 3 → 8 | 5 → 0 | 2 → 2 | 0 → 5 | 0 → 5 | 20 → 0 | 0 → 0 |
| cruise_c2 | 37 → 28 | 7 → 8 | 3 → 8 | 5 → 0 | 2 → 2 | 0 → 5 | 0 → 5 | 20 → 0 | 0 → 0 |
| cruise_c3 | 37 → 28 | 7 → 8 | 3 → 8 | 5 → 0 | 2 → 2 | 0 → 5 | 0 → 5 | 20 → 0 | 0 → 0 |
| **合计** | 111 → 84 | 21 → 24 | 9 → 24 | 15 → 0 | 6 → 6 | 0 → 15 | 0 → 15 | 60 → 0 | 0 → 0 |

| 图 | cluster_512 最大聚集 | 600u 内全补给占比 | 600u 内枪械占比 | 通用池平均开启槽 |
|---|---:|---:|---:|---:|
| cruise_c1 | 9 → 7 | 0.081 → 0.071 | 0.0 → 0.0 | 12 → 0 |
| cruise_c2 | 9 → 7 | 0.081 → 0.107 | 0.0 → 0.0 | 12 → 0 |
| cruise_c3 | 9 → 7 | 0.216 → 0.214 | 0.25 → 0.125 | 12 → 0 |

#### skyisle

| 图 | 总实体 | ammo | 真实枪实体 | 刷枪点 | 急救 | 药/肾上腺素 | 投掷物 | 通用池 | 任务油桶 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| skyisle_c1 | 28 → 21 | 5 → 5 | 3 → 8 | 5 → 0 | 2 → 2 | 0 → 3 | 0 → 3 | 13 → 0 | 0 → 0 |
| skyisle_c2 | 28 → 21 | 5 → 5 | 3 → 8 | 5 → 0 | 2 → 2 | 0 → 3 | 0 → 3 | 13 → 0 | 0 → 0 |
| skyisle_c3 | 28 → 21 | 5 → 5 | 3 → 8 | 5 → 0 | 2 → 2 | 0 → 3 | 0 → 3 | 13 → 0 | 0 → 0 |
| **合计** | 84 → 63 | 15 → 15 | 9 → 24 | 15 → 0 | 6 → 6 | 0 → 9 | 0 → 9 | 39 → 0 | 0 → 0 |

| 图 | cluster_512 最大聚集 | 600u 内全补给占比 | 600u 内枪械占比 | 通用池平均开启槽 |
|---|---:|---:|---:|---:|
| skyisle_c1 | 7 → 4 | 0.071 → 0.048 | 0.0 → 0.0 | 12 → 0 |
| skyisle_c2 | 7 → 4 | 0.179 → 0.095 | 0.25 → 0.0 | 12 → 0 |
| skyisle_c3 | 8 → 4 | 0.286 → 0.19 | 0.375 → 0.125 | 12 → 0 |

> 口径说明：上表"真实枪实体 / 刷枪点"两列以**最终 r5 实现**为准（计划内枪 = 真实武器实体 + 模板强制生成，故 `真实枪实体` 上升、`刷枪点` 归 0）；"总实体"按脚本文本口径统计（含 `firearms_actual`），所以 bridge/cruise/skyisle 的总数不因 r5 改变（r4 时这 6/8/8 把记在 `firearms_spawn`，合计相同）。**基线 37/28 与改后 28/21 的口径差异见 §1.4**。

### 1.4 计数口径说明（阅读基线/改后数字前必看）

- **基线（`item_inventory_baseline.json`）的 `total_supply_entities` 是"生成器在 VMF 里写下的补给实体条目数"**，其中包含只能"近似代表要刷的东西"的条目：
  - `firearms_spawn`（`weapon_*_spawn` 刷枪点，如 cruise 每图 5 个）与 `firearms_actual`（地面真实枪，每图 3 个）**指向同一批枪**（旧版双写，同点/近点叠模型）；
  - `generic_item`（`weapon_item_spawn` 通用随机池，cruise 每图 20 个、skyisle 每图 13 个）**1 个实体只算 1 条**，但它开图后会按旧 mask 刷出多件随机物品（平均开启 12 槽），并且可能刷出氧气瓶/汽油罐等非战斗杂物——所以基线总数**既不等于"玩家能捡到的件数"，也不代表可控的战斗补给量**。
- **改后（最终审计）的 `total_supply_entities` 是"最终实装物资计数"**：r5 起计划内枪械全部是真实武器实体（`weapon_smg` 等，开图由 `point_template` + `env_entity_maker.ForceSpawn` 实例化），弹药/急救/药针/投掷全部是 must-exist 的 `weapon_*_spawn`，**每 1 条 = 最终 1 件确定物资**（无随机池、无刷枪点、无双写），因此可以直接相加核对：
  - cruise 每图 **28** = 真实枪 8 + 弹药 8 + 急救 2 + 药/肾上腺素 5 + 投掷 5（`8+8+2+5+5=28`）；
  - skyisle 每图 **21** = 真实枪 8 + 弹药 5 + 急救 2 + 药/肾上腺素 3 + 投掷 3（`8+5+2+3+3=21`）；
  - bridge **20 / 23 / 23** = 真实枪 6 + 弹药 5/6/6 + 急救 3 + 药/肾上腺素 2 + 投掷 4/6/6（c1：6+5+3+2+4=20；c2/c3：6+6+3+2+6=23）；
  - maze **37 / 35 / 37** = 真实枪 10 + 弹药 10/9/10 + 急救 4/3/4 + 药/肾上腺素 5 + 投掷 5 + 任务油桶 3（c1：10+10+4+5+5+3=37；c2：10+9+3+5+5+3=35；c3：10+10+4+5+5+3=37）。
- 所以 **cruise "37 → 28"、skyisle "28 → 21" 不是"删掉 9 件/7 件物资"**，而是把"20/13 个会随机刷杂物且不可审计的通用池 + 5 个刷枪点 + 3 把双写地面枪（基线 37/28 条实体条目）"换成"8 把确定枪 + 13/8 件确定消耗品（改后 28/21 件实装物资）"；bridge "8/11 → 20/23" 同理是**增加**了中段 4 枪 + 弹药 + 消耗品之后的实装件数。比较"补给是否变多/变少"时应使用改后实装计数与基线里的可审计子项（`ammo/first_aid/firearms_actual`）对照，而不是直接拿 37 与 28 相减。
- 表中 `firearms_spawn`（刷枪点）在最终审计里不再出现（=0），因为最终已无任何枪依赖 spawner；`generic_item` 已归 0。

---

## 2. 基线问题（既成事实，来源 `item_inventory_baseline.json` + 改前生成器代码）

### 2.1 maze：枪"摆地" + 通用池杂物 + 一点堆一团

- 每图 **18 把真实枪实体直接摆地上**（`class_counts_all`：`weapon_rifle / weapon_rifle_ak47 / weapon_rifle_desert / weapon_rifle_m60 / weapon_rifle_sg552 / weapon_smg / weapon_smg_mp5 / weapon_smg_silenced / weapon_sniper_awp / weapon_sniper_military / weapon_sniper_scout / weapon_pumpshotgun / weapon_shotgun_chrome / weapon_autoshotgun / weapon_hunting_rifle / weapon_pistol / weapon_pistol_magnum / weapon_melee` = 18），再加 15 个 `weapon_*_spawn` 刷枪点 → 每图 33 个枪源；同时还有 3 个 `weapon_item_spawn`（通用池平均开启 13 槽）产"杂物"。
- 补给过量且堆叠：每图总补给实体 113–117；ammo 37–39 堆、first_aid 18–20、throwables 11；`cluster_512_max_supplies` 33/33/28（512u 内最多 33 件）。
- 起点 600u 内枪械占比 0.667（每图 3 处集中），药/械重复。
- **问题定性**：从"每把枪都是地面实体 + 满图弹药箱"改为"资源点化、按路线与风险分级"。

### 2.2 bridge：缺中段枪 + 管雷类名错误

- 每图只有 2 个刷枪点（出生点 `weapon_smg_spawn` + `weapon_pistol_spawn`），**桥面中段 0 枪**；投掷物只有起点/补给簇附近的 2–4 件；总实体 8–11 件。
- 投掷物里的 `weapon_pipebomb_spawn` **不是官方 FGD 类名**（官方为 `weapon_pipe_bomb_spawn`，`left4dead2.fgd` L890），游戏不会生成管雷 → 基线 2 个/图的"管雷"实际是死实体。
- 起点 600u 内枪械占比 1.0（全部枪都在出生点）。

### 2.3 cruise / skyisle：通用池稀释 + 双写叠模型

- cruise 每图：`weapon_item_spawn` **20 个**（平均开启 12 槽，旧 mask 同时打开 item6 氧气瓶、item8 汽油罐与 FGD 未定义的 item9/10/14/15 等非战斗杂物）；另有 5 个 `weapon_*_spawn` + 3 个真实枪实体（同点/近点双写，叠模型）；总实体 37 件里 20 件是随机池。
- skyisle 每图：`weapon_item_spawn` **13 个**（同样 12 槽），总实体 28 件里 13 件是随机池；`firearms_actual` 3 个真实枪实体与 spawn 双写。
- 显式投掷物、药/肾上腺素计数为 0（全部隐藏在通用池里，无法审计）；`pills_adrenaline` 基线 0、`throwables` 基线 0。
- （据改前生成器 `gen_cruise.mjs` L1107-1115 注释）GUN_POINTS 还重复放低阶 SMG/泵动且与 spawn 同点叠模型。

### 2.4 三类共有的"Must Exist 缺省"隐患（基线时不可见，到预览才暴露）

基线/首版所有 `weapon_*_spawn` 的 `spawnflags` 都是空（默认 0）；且后续回修证明**即使补上 `spawnflags=2` 也不足以让枪在开图时落地**（见 §4）。

---

## 3. 修复内容（既成事实，来源：生成器代码 + 最终 VMF 实查 + `r655_stats.json`）

### 3.1 maze：配给架 + 真实枪 + `point_template`

（代码：`tool\make_maze_alone.py`，函数 `_r655_rack_geo / _r655_place_on_rack / _r655_build_starter_locker`，L2660–L3200）

- **12 个配给架/图**（`r655_geometry_verify.json` 实测 `rack_count=12` × 3 图 = 36）：
  - `starter_locker`（安全屋西墙长武器柜，7 件）：`weapon_smg` + `weapon_pumpshotgun` + `weapon_pistol` + `weapon_melee(fireaxe)` + `weapon_first_aid_kit_spawn` + `weapon_pain_pills_spawn` + `weapon_ammo_spawn`；
  - 路旁 `route_0..3`（各 3 件 = 1 枪 + 1 弹药 + 1 轮换消耗品）：`weapon_shotgun_chrome` / `weapon_rifle` / `weapon_autoshotgun` / `weapon_hunting_rifle`，消耗品依次 燃烧瓶 / 急救包 / 止痛药 / 管雷；
  - 探索壁龛 `explore_0..3`（各 1 件）：弹药 / 燃烧瓶 / 止痛药 / 弹药（不给急救包，按距离分风险）；
  - 油桶支路 `branch_0..2`：`weapon_rifle_ak47`+弹药+肾上腺素 / `weapon_sniper_military`+管雷 / 燃烧瓶+止痛药。
  - 每图合计 30 件：10 把真实枪（4 安全屋 + 4 路旁 + 2 支路）+ 弹药 10（c1/c3，c2 为 9）+ 急救 4（c2 为 3）+ 药/肾上腺素 5 + 投掷 5。
- **真实枪进 `point_template`**：`maze_arm_tpl`（`Template01..10` = 10 把枪，`maze_arm_00..09`）+ `env_entity_maker` `maze_arm_maker` + `logic_auto` `OnMapSpawn → ForceSpawn`，开图即实例化；最终 VMF 实查（`out_maze_build_r3\maze_c1.vmf`）：真实枪 10、模板槽位 10、`ForceSpawn` 1、剩余 `weapon_*_spawn` 24（全部无 `spawnflags=2`，见 §7 待核验）。
- 配给架避开物理杂物：`_R655_RACK_CELLS` 所在格禁撒 `cardboard_box04` / `wood_pallet001a`，避免与底柜/背板穿模。
- **几何核验（`r655_geometry_verify.json`，三图逐架）**：

| 图 | 架数 | generic `weapon_item_spawn` | 缺刷体架 | 重叠架 | 物品数不符架 | 期望件数 | 实有件数 |
|---|---:|---:|---:|---:|---:|---:|---:|
| maze_c1 | 12 | 0 | 0 | 0 | 0 | 30 | 30 |
| maze_c2 | 12 | 0 | 0 | 0 | 0 | 30 | 30 |
| maze_c3 | 12 | 0 | 0 | 0 | 0 | 30 | 30 |

- 离墙避让 gap：maze_c1/c3 除安全屋长柜为 0（贴墙，无凸起）外其余均 18u；maze_c2 多数 0（贴墙），1 架 21u（避让既有笔刷）。
- **效果**：总实体 345 → 109；通用池 9 → 0；刷枪点 45 → 0（全部改真实枪）；`firearms_actual` 54 → 30；512u 最大聚集 33/33/28 → 7/7/7。
- **注意（已实测确认）**：配给架上的 spawn 类补给在 VMF 中**没有** `spawnflags=2`，这是 maze 与另三类的口径差；但 r3 配给架 5 站实拍证实弹药/医疗/投掷物均正常可见，主代理裁定保留现有写法，不作本轮扩改（见 §7 与 §10.3）。

### 3.2 bridge：中段枪缓存（r5 真实枪模板）+ 管雷类名修复

（代码：`tool\make_bridge_alone.py`：`weapon_cache()` L719–L731、`r655_real_gun` / `r655_template_guns` L681–L706、`supplies()` L711–L717、`medkit()` L733 起；各关缓存坐标 L890–893 / L936–939 / L1006–1009）

- `weapon_cache(x, z, gun_cls, third_cls, y=224)`：1 把枪 + 1 堆弹药 + 1 件轮换消耗品，固定放在桥面中线偏南 y=224（南侧掩体 ≤ y≈196、北侧掩体 ≥ y≈272，安全带全程不被掩体占用）。
- 每图 4 处中段缓存，梯度一致：
  - `c1`：x=3100 泵动 / 4080 铬霰 / 5550 M16 / 7280 猎枪；
  - `c2`：x=1450 / 3350 / 5350 / 7100（避开两端既有补给与桥塔锚点）；
  - `c3`：x=2400 / 3600 / 6400 / 7900（断口前 2 个、断口后 2 个，不压缺口）。
  - 第三件轮换：燃烧瓶 / 管雷 / 止痛药 / 肾上腺素。
- **r5 实现**：`weapon_cache` 里枪械 `gun_cls` 去 `_spawn` 后缀 → `r655_real_gun(real_cls, …)` 生成真实武器实体（如 `weapon_pumpshotgun`/`weapon_shotgun_chrome`/`weapon_rifle`/`weapon_hunting_rifle`）；再由 `r655_template_guns()` 登记进 `point_template`（`bridge_arm_tpl`，6 槽）+ `env_entity_maker`（`bridge_arm_maker`）+ `logic_auto.OnMapSpawn → ForceSpawn`（上限断言 ≤16 槽）。弹药/轮换消耗品/急救包仍为 `spawnflags="2"` 必刷 spawner。
- 类名修复：`weapon_pipebomb_spawn` → `weapon_pipe_bomb_spawn`（`supplies()` L717）。
- 急救包仍只在起终点各一簇（A07 官方实测口径），每图 3 个不变。
- **最终 VMF 实查（`out_bridge_build_r4\bridge_c1/c2/c3.vmf`）**：真实枪 6 / 模板槽位 6 / maker `bridge_arm_maker` ↔ `bridge_arm_tpl` / `ForceSpawn` 1；剩余 `weapon_*_spawn` 14 / 17 / 17 个，**全部 `spawnflags=2`**（无 flag 数 0）。
- **效果**：真实枪 0 → 6/图；ammo 1-2 → 5-6；投掷物 2-4 → 4-6；药/肾上腺素 0 → 2；总实体 8-11 → 20-23；600u 内枪械占比 1.0 → 0.333。

### 3.3 cruise / skyisle：确定性补给计划 + 8 枪梯度（r5 真实枪模板）+ cruise r6 补光

（代码：`tool\gen_cruise.mjs` L1017–L1051（灯光 `lampline`）、L1091–L1186；`tool\gen_skyisle.mjs` L481–L556）

- **cruise**：19 个 `PICKUP_POINTS`（货舱 4 / 二层 5 / 三层 5 / 露天 5）按 `SUPPLY_PLAN` 逐点放 1 件确定性补给：
  - 货舱：弹药 / 止痛药 / 燃烧瓶 / 弹药；
  - 二层：急救包 / 弹药 / 管雷 / 止痛药 / 燃烧瓶；
  - 三层：弹药 / 肾上腺素 / 急救包 / 弹药 / 管雷；
  - 露天：弹药 / 止痛药 / 燃烧瓶 / 肾上腺素 / 弹药；
  - 出生点保留 1 箱弹药（`spawnflags="2"`）。
  - after 计数：ammo 8、first_aid 2、pills+adrenaline 5（`class_counts_all`：`weapon_pain_pills_spawn` 3、`weapon_adrenaline_spawn` 2）、投掷 5（燃烧瓶 3 + 管雷 2）。
- **skyisle**：12 个 `PICKUP_POINTS`（三层台地各 4）按 `SUPPLY_PLAN`：
  - 第一层：弹药 / 止痛药 / 燃烧瓶 / 管雷；
  - 第二层：急救包 / 弹药 / 止痛药 / 肾上腺素；
  - 顶层：弹药 / 急救包 / 燃烧瓶 / 弹药；
  - 出生点 1 箱弹药（`spawnflags="2"`）。
  - after：ammo 5、first_aid 2、药/肾上腺素 3（2 药 + 1 肾）、投掷 3（2 燃烧 + 1 管雷）。
- **8 枪梯度（r5 实现：`GUN_PLAN` 里的类名经 `cls.replace(/_spawn$/, "")` 变成真实武器类，如 `weapon_smg` / `weapon_pumpshotgun` / `weapon_shotgun_chrome` / `weapon_smg_mp5` / `weapon_rifle` / `weapon_autoshotgun` / `weapon_hunting_rifle` / `weapon_sniper_military`）**：
  - cruise（`gen_cruise.mjs` L1156–1186）：点 0 / 2 / 5 / 7 / 10 / 13 / 15 / 17，偏移默认 (+104, 0)；
  - skyisle（`gen_skyisle.mjs` L528–556）：点 0 / 2 / 4(−120, 0) / 5(+120, 0) / 7 / 8 / 10 / 11，其余 (+104, 0)；
  - 每图生成 `<cat>_arm_01..08` 8 个真实武器实体（带 targetname），全部登记进 `point_template`（`cruise_arm_tpl` / `skyisle_arm_tpl`，8 槽）+ `env_entity_maker`（`cruise_arm_maker` / `skyisle_arm_maker`）+ `logic_auto.OnMapSpawn → ForceSpawn`。
- **最终 VMF 实查**：cruise r6、skyisle r5 每图均 真实枪 8 / 模板槽位 8 / `ForceSpawn` 1；剩余 `weapon_*_spawn`：cruise 20/图、skyisle 13/图，**全部 `spawnflags=2`**（无 flag 数 0）。
- **删掉**：`weapon_item_spawn` 通用池（cruise 20→0/图、skyisle 13→0/图）与双写真实枪实体（3→0 个纯地面枪；改由模板实例化）。
- **cruise r6 补光（`gen_cruise.mjs` L1048–1051，注释：deck1_chrome 25.5 贴线、deck2_rifle 20.4 判黑片）**：
  - `lampline([-1200], -460, Z_D1 + 96, "190 210 225", 200, 300)`；
  - `lampline([-1000], 460, Z_D2 + 96, "190 210 225", 220, 300)`；
  - VMF 复核（`out_cruise_build_r6` vs `out_cruise_build_r5`）：cruise_c1/c2/c3 light 数 24→26 / 24→26 / 27→29，新增光 `origin "-1200 -464 304" _light "190 210 225 200"` 与 `origin "-992 464 512" _light "190 210 225 220"`，无删除（`r655_stats.json` 的 `categories.cruise.maps.<图>.lights_diff_vs_r5`，`checks.cruise_r6_two_lights_added=true`）。
- **效果**：总实体 37→28（cruise）/ 28→21（skyisle）；`cluster_512` 9→7 / 7→4；真实枪 8/图全部显式；cruise 后部甲板补光后实拍 5/5 过项（见 §4.5）。

### 3.4 四类最终 VMF 模板链实查汇总（来源 `r655_stats.json` → `categories.<类型>.maps.<图>.template_chain`）

| 图 | 真实武器实体 | 模板槽位 | `point_template` / `env_entity_maker` | `logic_auto` ForceSpawn | 剩余 `weapon_*_spawn` | 其中 `spawnflags=2` | light 数 |
|---|---:|---:|---|---:|---:|---:|---:|
| maze_c1 | 10 | 10 | `maze_arm_tpl` / `maze_arm_maker` | 1 | 24 | 0 | 94 |
| maze_c2 | 10 | 10 | 同上 | 1 | 22 | 0 | 72 |
| maze_c3 | 10 | 10 | 同上 | 1 | 24 | 0 | 122 |
| bridge_c1 | 6 | 6 | `bridge_arm_tpl` / `bridge_arm_maker` | 1 | 14 | 14 | 2 |
| bridge_c2 | 6 | 6 | 同上 | 1 | 17 | 17 | 2 |
| bridge_c3 | 6 | 6 | 同上 | 1 | 17 | 17 | 2 |
| cruise_c1 | 8 | 8 | `cruise_arm_tpl` / `cruise_arm_maker` | 1 | 20 | 20 | 26 |
| cruise_c2 | 8 | 8 | 同上 | 1 | 20 | 20 | 26 |
| cruise_c3 | 8 | 8 | 同上 | 1 | 20 | 20 | 29 |
| skyisle_c1 | 8 | 8 | `skyisle_arm_tpl` / `skyisle_arm_maker` | 1 | 13 | 13 | 26 |
| skyisle_c2 | 8 | 8 | 同上 | 1 | 13 | 13 | 26 |
| skyisle_c3 | 8 | 8 | 同上 | 1 | 13 | 13 | 26 |

---

## 4. 重大失败与回修记录

### 4.1 第一次预览（r3 产物）：cruise 枪实体未生成

- r655fin 预览轮（`logs\shoot_final_preview_r655_summary.txt`）：`cruise_c1/c2/c3 exit=0 png=5`（17:38–17:42）；`skyisle_c1` 在 17:42:40 启动后只写出 72 B 的 `logs\shoot_r655fin_skyisle_c1.log`（无结果行）→ **该轮预览中断**。
- 该轮跑的仍是 **r3 产物**（预览用 BSP 为 `out_cruise_build_r3\cruise_c1.bsp` 10,508,084 B；r4 目录的 cruise_c1.bsp 是 10,508,560 B）。
- 现象（据 `gen_cruise.mjs` L1136–1139、L1146–1148 的实拍回修注释）：实机镜头**只见补给堆、不见枪体**（SMG 等 `weapon_*_spawn` 未刷出）。
- 处理：该轮 15 张 cruise 预览图（外加 skyisle_c1 未完成产物）已归档为过期目录 `_r655_work\shots\obsolete_preview_r3_missing_spawnflags_20261227_174437\`（`r655_stats.json` 的 `round_evolution.archived_obsolete_preview_dirs` 记录 15 张 PNG），**不再作为 R655 结论依据**。

### 4.2 根因：官方 FGD 的 `Must Exist`（`spawnflags=2`）

- 官方 FGD（本机路径 `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd`）：
  - L772 `@BaseClass ... = WeaponSpawnSingle`；**L787 `2 : "Must Exist" : 0`**；
  - L792 `@BaseClass ... base(WeaponSpawnSingle) = WeaponSpawn`；
  - L833 / L847 通用池（`weapon_item_spawn`）也有 `2 : "Spawned Item Must Exist" : 0`；
  - L864–887 全部 `weapon_*_spawn` 均 `base(WeaponSpawn)`；L890 `weapon_pipe_bomb_spawn`；L895–897 急救包/止痛药/肾上腺素为 `base(WeaponSpawnSingle)`；L1013 `weapon_ammo_spawn` 为 `base(WeaponSpawn)`。
- VMF 实查（`r2/r3/r4` 三代对比）：

| 版本 | 产物目录 | `weapon_*_spawn` 的 `spawnflags` | 结论 |
|---|---|---|---|
| r2（16:29） | `out_cruise_build_r2` / `out_skyisle_build_r2` / `out_bridge_build_r2` | 全部缺省（无该键） | 首版 R655 |
| r3（17:25–17:27） | `out_cruise_build_r3` / `out_skyisle_build_r3` | 全部缺省 | 只改了坐标，无 Must Exist → 预览空枪 |
| r4（17:45–17:47） | `out_bridge_build_r3` / `out_cruise_build_r4` / `out_skyisle_build_r4` | **全部 `spawnflags="2"`** | 用 r4 预览检验，**仍失败**（见 §4.3） |
| r5（18:09–18:12） | `out_bridge_build_r4` / `out_cruise_build_r5` / `out_skyisle_build_r5` | 枪不在 spawner 里（真实武器实体 + 模板）；其余 spawn 类全部 `spawnflags="2"` | **枪可见**（§4.4） |
| r6（18:15–18:17） | `out_cruise_build_r6` | 同 r5 + 2 盏补光 | **5/5 pass**（§4.5） |

- r4 的修复范围：**bridge、cruise、skyisle 三类全部 `weapon_*_spawn`**（含出生点、沿途补给、急救包、中段枪缓存、8 枪梯度）——代码注释明确写"实拍回修：Must Exist(2)"。VMF 抽检：`bridge_c2.vmf` 23 个刷点实体全部 `spawnflags="2"`；`cruise_c1.vmf` 28 个；`skyisle_c1.vmf` 21 个。
- **maze 不在该修复范围**：maze 的枪是 `point_template` 真实枪实体（不走 spawn 池），但它的 spawn 类补给同样没有 `spawnflags=2`（见 §7 第 3 条）。

### 4.3 r4 重建（2 分 17 秒，三类全 0 退出）→ 实拍证明"只加 Must Exist 仍不落地"

- `logs\rebuild_r655r4_driver.log`：bridge 17:45:01→17:45:22；cruise 17:45:22→17:46:39；skyisle 17:46:39→17:47:18；`BUILD_ALL_DONE 17:47:18`，三类 `code=0`。
- 三类日志 `build_bridge_r655r4.log` / `build_cruise_r655r4.log` / `build_skyisle_r655r4.log` 均含 `##PROG|100|三关战役完成（3/3）`，三关汇总行全 `OK`，无 error/fatal 行。
- r4 期还做过一轮 r4 版 nav_generate（`logs\run_navgen_r655_r4_driver.log`，`NAVGEN_R4_DONE 17:56:14`）→ 裁剪（`logs\prune_all_nav_r655r4.log` 17:57:58，12 个 `PRUNED` + `NAV_PRUNE_ALL_DONE`）→ 重打包（`logs\package_all_r655r4_driver.log` 17:58:13–18，`logs\vpkl_all_final_r655r4.txt` 四类 `NAV_COUNT=3`）。**这套 r4 期的 nav/VPK 只对应 r4 BSP，已被 r5/r6 重建作废，仅作历史对照**：
  - r4 期 BSP：`out_bridge_build_r3` 3,080,552 / 4,379,488 / 2,565,932；`out_cruise_build_r4` 10,508,560 / 10,330,420 / 10,204,896；`out_skyisle_build_r4` 3,737,696 / 3,929,304 / 3,608,468；
  - r4 期 VPK：bridge 45,689,408（sha 前 16 `a96c224b77fbf44f`）、cruise 41,829,335（`0904583442c6256b`）、skyisle 22,231,103（`1b1e379775e7fe0f`）。
- **r4 正式预览（18:02:14–18:07:04，`logs\shoot_final_preview_r655r4_summary.txt` + `logs\shoot_final_preview_r4_cruise_c{1,2,3}.log` / `_skyisle_c1.log`）**：

| 图 | 使用的 BSP（字节） | 五机位亮度 / 判读（hold_smg / deck1_chrome / deck2_rifle / deck3_hunting / deck3_sniper） | GATE |
|---|---|---|---|
| cruise_c1 | 10,508,560（r4） | 47.9 ok / 25.5 ok / **20.4 BLACK** / 78.6 ok / 66.0 ok | pass=False（4 ok / 1 black） |
| cruise_c2 | 10,330,420（r4） | 60.6 ok / 25.8 ok / **18.7 BLACK** / 79.8 ok / 71.3 ok | pass=False（4 ok / 1 black） |
| cruise_c3 | 10,204,896（r4） | 42.0 ok / **18.2 BLACK** / **16.0 BLACK** / 78.8 ok / 70.4 ok | pass=False（3 ok / 2 black） |
| skyisle_c1 | 3,737,696（r4） | 18:06:58 启动后中断（`logs\shoot_r655fin_skyisle_c1.log` 72 B，无结果行） | — |

- **r4 被证伪的实拍证据**：r4 预览 `cruise_c1` 首个机位（shot0，hold_smg 站）**画面判定只有弹药堆、枪位为空**（亮度 47.9 来自弹药堆，判读不查枪体）；并且 r4 用 BSP 的实体 lump 实测 **28 个 `weapon_*_spawn` 全带 `spawnflags=2`**（工作目录 `check_bsp_ent_flags.py`，18:06 产出）→ 结论：**在"开图且无人靠近"的相机下，`spawnflags=2` 的 spawner 仍不会被实例化**，必须换链路。
- r4 预览 15 张已归档为过期目录 `_r655_work\shots\obsolete_preview_r4_spawner_no_show_20261227_180835\`（`round_evolution.archived_obsolete_preview_dirs` 记录 15 张 PNG）。

### 4.4 r5 回修：真实武器实体 + `point_template` + `env_entity_maker.ForceSpawn`

- 驱动：`logs\rebuild_r655r5_driver.log`（`rebuild_r655r5_templates.ps1`）：cruise 18:09:50→18:11:06；bridge 18:11:06→18:11:27；skyisle 18:11:27→18:12:07；`BUILD_ALL_DONE 18:12:07`，三类 `code=0`。
- 编译日志：`build_cruise_r655r5.log`、`build_bridge_r655r5.log`、`build_skyisle_r655r5.log`（均 `##PROG|100|三关战役完成（3/3）`、无 error/fatal，日志写"未含 nav"）。
- 改动：三类计划内枪械全部从 `weapon_*_spawn` 改为**真实武器实体**（去 `_spawn` 后缀，带 `targetname` `<cat>_arm_NN`）+ `point_template`（`<cat>_arm_tpl`）+ `env_entity_maker`（`<cat>_arm_maker`，`EntityTemplate` 指向同名模板）+ 开图 `logic_auto.OnMapSpawn → ForceSpawn`（与 maze 同链路）；弹药/医疗/投掷仍为 must-exist spawner（`spawnflags="2"`）。
- 输出目录：cruise → `out_cruise_build_r5`，bridge → `out_bridge_build_r4`，skyisle → `out_skyisle_build_r5`（maze 最终为 `out_maze_build_r3`，r3 相对 r2 仅移除配给架格随机岩石）。
- **r5 测试实拍**（`cruise_c1` 单图 5 机位，18:12:50–18:14:24，`logs\test_r5_cruise_c1_shoot.log`，BSP SHA256 `f6e7a5f6…` 字节 10,509,192 = `out_cruise_build_r5\cruise_c1.bsp`；图片 `shots\test_r5_cruise_c1\` 5 张）：
  - 画面判读（实拍目视）：**枪体确实可见**（SMG / M16 / 猎枪 / 狙击）；
  - 自动判读：47.7 ok / 25.5 ok / **20.4 BLACK（deck2_rifle）** / 78.6 ok / 66.2 ok → `GATE=pass=False total=5 ok=4 black=1 over=0`；
  - 结论：**枪终于落地（链路修好），剩下的黑片属于灯光问题**（deck2_rifle 黑、deck1_chrome 25.5 贴线）→ 触发 r6。

### 4.5 r6 回修：cruise 后部甲板补光 → 测试实拍 5/5 pass

- 代码：`tool\gen_cruise.mjs` L1048–1051 新增两盏 `lampline`（注释：`deck2_rifle` 亮度 20.4 判黑片、`deck1_chrome` 25.5 贴线）：
  - `lampline([-1200], -460, Z_D1 + 96, "190 210 225", 200, 300)`；
  - `lampline([-1000], 460, Z_D2 + 96, "190 210 225", 220, 300)`。
- 重建：`build_cruise_r655r6.log`（18:15:47→18:17:03，`##PROG|100`，输出 `out_cruise_build_r6`，VPK 39,452,196 B，未含 nav）。只重建了 cruise（bridge/skyisle 未受影响）。
- VMF 复核：cruise_c1/c2/c3 light 数 24→26 / 24→26 / 27→29；新增 `origin "-1200 -464 304" _light "190 210 225 200"` 与 `origin "-992 464 512" _light "190 210 225 220"`；无删除。
- **r6 测试实拍**（`cruise_c1`，18:17:17→18:18:51，`logs\test_r6_cruise_c1_shoot.log`，BSP SHA256 `0592d955…` 字节 10,510,184 = `out_cruise_build_r6\cruise_c1.bsp`；图片 `shots\test_r6_cruise_c1\` 5 张）：

| 机位 | 标签 | 亮度 | 过曝 | 判读 |
|---|---|---:|---:|---|
| 1 | R655 hold_smg | 48 | 0% | ok |
| 2 | R655 deck1_chrome | 90 | 0% | ok |
| 3 | R655 deck2_rifle | 92.5 | 0% | ok |
| 4 | R655 deck3_hunting | 78.3 | 过曝 2% | ok |
| 5 | R655 deck3_sniper | 65.9 | 0% | ok |

  - `GATE=pass=True total=5 ok=5 black=0 over=0 cont=0` → **r6 = 最终 cruise 产物**（与用户口径一致）。

### 4.6 最终产物字节数与 SHA256（`r655_stats.json` 现算；完整 64 位 SHA256 见 JSON）

| 类型 | 最终目录 | 图 | BSP 字节 | BSP SHA256 前 16 | VMF 字节 |
|---|---|---|---:|---|---:|
| maze（`out_maze_build_r3`） | 19:03 编译，19:12:27 重打包 | c1 / c2 / c3 | 17,320,136 / 16,334,484 / 26,228,704 | 205e505f6520126a / ef199e847a95e95a / 695085f8e7fb0430 | 2,149,978 / 2,941,640 / 4,924,998 |
| bridge（`out_bridge_build_r4`，r5 编译） | 18:11:27 | c1 / c2 / c3 | 3,081,112 / 4,380,048 / 2,566,492 | aa5df2d6cf5ebea9 / 9b559a9ad26e65e1 / ea5280b37418d276 | 553,651 / 697,360 / 476,086 |
| cruise（`out_cruise_build_r6`，r6 编译） | 18:17:03 | c1 / c2 / c3 | 10,510,184 / 10,331,428 / 10,207,024 | 0592d955c9570f6d / 02e96e04fcd3d93c / 908c6bf18cf3720b | 744,600 / 676,837 / 628,486 |
| skyisle（`out_skyisle_build_r5`，r5 编译） | 18:12:07 | c1 / c2 / c3 | 3,738,348 / 3,929,956 / 3,609,120 | f75aeb9a60ff0bea / 06d736adde43d29c / e66e1655801ee1a5 | 358,147 / 358,484 / 357,907 |

| 类型 | 最终目录 | VPK 字节 | VPK SHA256 前 16 | 条目数 | VPK 内 nav 条目 | VPK 时间（最终重打包） |
|---|---|---:|---|---:|---|---|
| maze | `out_maze_build_r3` | 95,706,185 | 7eaccf33636dde33 | 21 | 3（c1/c2/c3） | 19:12:27 |
| bridge | `out_bridge_build_r4` | 45,691,088 | 331bbfb23cf9bfcd | 23 | 3（c1/c2/c3） | 18:30:53 |
| cruise | `out_cruise_build_r6` | 41,833,945 | 768b78ad82eba910 | 37 | 3（c1/c2/c3） | 18:30:54 |
| skyisle | `out_skyisle_build_r5` | 22,220,069 | 156b5036d3956a0f | 27 | 3（c1/c2/c3） | 18:30:55 |

- 说明：r5/r6 的**编译**产物（`build_*_r655r5/r6.log` 末段）写的是"未含 nav"（编译阶段 VPK 字节数为 bridge 45,248,867 @18:11:27、cruise 39,452,196 @18:17:03、skyisle 14,783,839 @18:12:07）；18:30:50–55 的**重打包**及 maze r3 后的最终复跑（maze 19:12:27、bridge 19:12:29、cruise 19:12:30、skyisle 19:12:31；`logs\package_all_r655_rerun.log`）把最终裁剪后的 `.nav` 打进 VPK，表内是最终重打包后的字节与 SHA256。脚本直读 VPK 目录树确认四类最终 VPK 各含 3 个 `maps/*.nav`，且与 `nav\pruned\*.nav`、产物目录 `.nav` 三者字节一致。

- 时间线记账（既成事实）：
  - 17:45–17:47 r4 编译（"未含 nav"，`logs\vpkl_r655r4_build.txt` 记录 bridge/cruise/skyisle `NAV_COUNT=0`）；17:48–17:58 r4 期 navgen → 裁剪 → 重打包（四类 `NAV_COUNT=3`，但只对应 r4 BSP）；
  - 18:02–18:07 r4 预览（失败，已归档）；18:09:50–18:12:07 r5 编译（cruise/bridge/skyisle，均"未含 nav"）；18:12:50–18:14:24 r5 测试实拍（见枪，1 黑）；18:15:47–18:17:03 r6 cruise 编译（"未含 nav"）；18:17:17–18:18:51 r6 测试实拍（5/5 pass）；
  - 18:21:26–18:29:13 **最终轮 navgen**（`logs\run_navgen_r655_final_driver.log`：bridge_final 18:21:26→18:22:56 code=0；cruise_final 18:22:56→18:25:45 code=0；skyisle_final 18:25:45→18:29:13 code=0；`NAVGEN_FINAL_DONE 18:29:13`；分型汇总 `logs\navgen2_<name>_final_summary.txt`）；
  - 18:30:31–18:30:36 **最终裁剪**（`logs\prune_all_nav_r655_final.log`：12 个 `PRUNED` + `NAV_PRUNE_ALL_DONE`；`nav\prune_reports\*.json`、`nav\pruned\*.nav` 覆盖为最终口径）；
  - 18:30:50–18:30:55 **最终重打包**（`logs\package_all_r655_rerun.log`：maze 18:30:50→18:30:52、bridge →18:30:53、cruise →18:30:54、skyisle →18:30:55，`PKG_ALL_DONE 18:30:55`，全 `code=0`）；
  - 18:31:16 **最终审计**（`logs\audit_supplies_after_r655_final.log`；`item_inventory_after.json` 刷新为最终实装口径，见 §1.4）；
  - 18:32–18:34:28 **隔离复编 12 图**（`logs\stage_logs_r655_summary.txt` + `logs\stage_logs_r655_driver.log`：`vbsp=0 vvis=0 vrad=0` 全 12 图，`R655_STAGE_LOGS_DONE`）；注：表内 `bspBytes` 是隔离复编环境下的产物字节（maze 10,465,364 / 10,711,488 / 16,919,640（r3 复编：c1 17.9 s / c2 13.5 s / c3 15.3 s）；bridge 1,945,028 / 2,817,584 / 1,604,780；cruise 6,042,024 / 5,925,692 / 5,842,768；skyisle 2,377,292 / 2,499,720 / 2,296,856），与最终发布目录的 BSP 字节不同，仅证明三工具对 12 图均 0 退出，不作为产物字节依据；
  - 18:34:46–18:48:55 **九图正式预览全部完成**（`logs\shoot_final_preview_r655final_summary.txt` + `logs\shoot_final_preview_fin_<map>.log`；输出 `shots\final_preview\<map>\`）：cruise_c1（18:36:21）、cruise_c2（18:37:56）、cruise_c3（18:39:30）、skyisle_c1（18:41:04）、skyisle_c2（18:42:38）、skyisle_c3（18:44:12）、bridge_c1（18:45:47）、bridge_c2（18:47:21）、bridge_c3（18:48:55），九图均 `exit=0 png=5`，`=== PREVIEW_SHOOT DONE 18:48:55 ===`，共 45 张 PNG；
  - 18:49:22–18:54:05 **bridge 出生机位复核重拍三图**（`logs\shoot_final_preview_r655final_bridge_fix_summary.txt`：bridge_c1/c2/c3 均 exit=0 png=5，`GATE=pass=True total=5 ok=5`）；`make_r655_preview_plans_v2.py` 用 `load_boxes/los_clear` 重选机位 c1/c3 `(124,266,-10) yaw=180 pitch≈15.7`、c2 `(404,266,86)`，旧图归档 `shots\obsolete_preview_r655_bridge_spawn_badcam_20261227_184916\`；
  - 19:02–19:03 **maze_c2 压架岩石回修重建 r3**（`logs\build_maze_r655r3.log` exit=0）；19:04:50–19:06:34 maze r3 三关 RAW NAV；19:06 后重裁剪/重打包；19:16–19:17:41 maze_c2 配给架 5 张重拍（`logs\shoot_rack_maze_c2.log`，`GATE=pass=True total=5 ok=5`）；19:17–19:23:52 maze_c2 key66 重拍（`logs\shoot_all_r655_driver.log`，`exit=0 pass=True total=66 ok=66`）；
  - **最终收口事实、九图逐站亮度/目检、门禁明细与岩石回修见 §10。**

### 4.7 "+32u 埋枪" → 显式偏移；cruise 露天点穿模 / 悬空修正

- r2 VMF 实查（`out_cruise_build_r2\cruise_c1.vmf`）：补给点 x=-992 的 `weapon_ammo_spawn` 对应 `weapon_smg_spawn` 在 x=-960 → **+32u**；同理 `weapon_pumpshotgun_spawn` 在 32（对 0 的 +32）。r3/r4 改为 **+104**（`weapon_smg_spawn` 在 -896，对 -992 差 96? 实为 -992+104=-888→snap 得 -896；`weapon_pumpshotgun_spawn` 112 对 0；以代码为准 GUN_PLAN 偏移 104，经 `snap()` 落到 4 的倍数）；r5 起偏移不变，但对象从 `weapon_*_spawn` 换成真实武器实体与模板槽位。
  - 代码注释：旧 +32u 横向错开会让枪埋进补给堆模型（实机只见弹药堆、不见 SMG），改为每枪点显式 `[dx,dy]`，默认 +x 104u，skyisle 点 4 改 −x 120u、点 5 改 +x 120u（`gen_skyisle.mjs` L525–556）。
- cruise 露天 5 点（r2 VMF 实查）：`(-1792, 480)`、`(-896, -480)`、`(0, 480)`、`(896, -480)`、`(1808, 480)` → **旧 y=±480 落在杂物带（y=470..600）**，其中 x=1800 附近埋进 1700..2500 的实体上层建筑；c1 的 `(900,-480)` 落在三层洞口 680..1160, -600..-240 上方**悬空**。
  - r3/r4 改为净空带：`(-1792, 480)`、`(-896, -304)`、`(-80, 320)`、`(896, -176)`、`(1456, 320)`（VMF 实查 r3/r4 `weapon_ammo_spawn/pain_pills_spawn/molotov_spawn/adrenaline_spawn/ammo_spawn` 坐标一致）。代码注释称"全部经三关 VMF 刷体支撑 + 32u 余量净空核验"。
- 口径限制：上述净空/支撑结论目前只有代码注释与 VMF 坐标证据，本轮的 `summarize_r655.py` 不包含三维净空探针，未做独立脚本复核（列为已知遗留，见 §0 / §7）。
- `trimtest_cruise_c3.json`：裁剪试算（cruise_c3: 920,058 → 624,755 B，areas 1257→930，visibility entries trimmed 16,733；其 `bsp_size` 10,204,416 为 r2 期 BSP 大小）。

### 4.8 裁剪后实拍 console 的 Missing Hiding Spot 告警（最终 NAV 复测仍存在；根因未定位）

- 生成态（raw nav）12 图 `navgen2\<图>\console_after.log` 的 `Corrupt navigation data. Missing Hiding Spot` 计数 **全部 0**。
- 实拍轮 console（`logs\console_after_*.log`，脚本自动统计 `build_chain.console_hiding_spot_warnings`）：
  - `cruise_c2_20261227_174105.log`：**237** 条；`cruise_c2_20261227_180523.log`（r4 轮）：**237** 条；**`cruise_c2_20261227_183756.log`（18:37 最终 NAV + r6 产物的最终预览轮）：237 条**；
  - `cruise_c3_20261227_171709.log`：**27** 条；`cruise_c3_20261227_174239.log`：**27** 条；`cruise_c3_20261227_180658.log`（r4 轮）：**27** 条；**`cruise_c3_20261227_183930.log`（18:39 最终预览轮）：27 条**；
  - 最终预览轮（18:34–18:48 九图）各图 console：`cruise_c2_20261227_183756.log` **237** 条、`cruise_c3_20261227_183930.log` **27** 条；其余 7 图 `cruise_c1_20261227_183621.log`、`skyisle_c1_20261227_184104.log`、`skyisle_c2_20261227_184238.log`、`skyisle_c3_20261227_184412.log`、`bridge_c1_20261227_184547.log`、`bridge_c2_20261227_184721.log`、`bridge_c3_20261227_184855.log` 均为 **0** 条；`cruise_c1` 的 r5/r6 测试轮（18:14 / 18:18）、`maze_c1/c2/c3`：0 条。
- 结论（既成事实）：**告警在最终裁剪后的 nav 上依旧出现，且只在 cruise_c2（237）/ cruise_c3（27）两图**，与裁剪前的 raw 生成态（全 0）形成对照；这些 console 是 18:36–18:48 最终预览轮（最终 BSP + 最终裁剪 nav + 最终 VPK）产生的，与 `nav\pruned\cruise_c2.nav` / `cruise_c3.nav` 同批。
- 根因未定位（脚本层面未复现）：怀疑方向是 `tool\nav_prune_orphans.py` 重编 area ID 时，HidingSpot 记录里指向被删区域的索引未被清除或未重映射（`CNavArea::PostLoad` 报的正是反序列化阶段）；也可能与裁剪删掉的 HidingSpot 自身所在 area 有关。**本轮未修裁剪器**，列为已知遗留；主代理裁定：不阻塞 R655 收口，转入新增 **R658** 队列项（先修 `nav_prune_orphans.py` 的 HidingSpot 引用重映射，再重跑 cruise_c2/c3 NAV/prune/重打包/console 复核，若仍不可修再评估保留孤岛连通域）。
- 影响评估（未定量）：告警属 `PostLoad` 级别日志，未见导致崩溃；对 Survivor AI 的藏匿/蹲点行为可能局部失效，但未做行为实测。

---

## 5. NAV 实验类孤岛裁剪（最终口径，来源 `r655_stats.json`）

- 工具：`tool\nav_prune_orphans.py`（只保留最大连通块，重编号区域并改写连接/遭遇路径/可见性引用，自检通过才写盘）。
- 流程：最终 BSP → 最终轮 `nav_generate`（18:21:26–18:29:13）→ 最终裁剪（18:30:31–36）→ 最终重打包（18:30:50–55）。
- 下表来自 `r655_stats.json` → `categories.<类型>.maps.<图>.nav`（raw 来自 `navgen2\<图>\audit_gen.json`；裁剪来自 `nav\prune_reports\<图>.json`，按 `bsp_size == 最终 BSP 字节数` 自动匹配，12 图全部 `matched_final_bsp=true`；注：报告字段 "components_removed" 实际数值 = areas_in − areas_out）：

| 图 | raw areas | raw 连通域 | raw 主连通占比 | raw 主外孤岛面积数 | 裁剪 areas in→out | 裁剪掉（面积数） | bytes in→out（最终） | visibility 条目裁剪 | 裁剪后文件字节 |
|---|---:|---:|---:|---:|---|---:|---|---:|---:|
| maze_c1 | 495 | 5 | 97.37% | 13 | 495 → 482 | 13 | 279,757 → 275,792 | 269 | 275,792 |
| maze_c2 | 668 | 8 | 97.16% | 19 | 668 → 649 | 19 | 387,544 → 381,769 | 336 | 381,769 |
| maze_c3 | 494 | 6 | 96.96% | 15 | 494 → 479 | 15 | 209,547 → 206,477 | 110 | 206,477 |
| bridge_c1 | 125 | 1 | 100% | 0 | 125 → 125 | 0 | 49,708 → 49,708 | —（no_change） | 49,708 |
| bridge_c2 | 483 | 6 | 98.55% | 7 | 483 → 476 | 7 | 327,270 → 321,010 | 514 | 321,010 |
| bridge_c3 | 177 | 1 | 100% | 0 | 177 → 177 | 0 | 71,408 → 71,408 | —（no_change） | 71,408 |
| **cruise_c1** | 1485 | **50** | **82.22%** | **264** | 1485 → 1221 | 264 | 1,248,438 → 918,374 | 21,930 | 918,374 |
| **cruise_c2** | 1468 | **56** | **79.43%** | **302** | 1468 → 1166 | 302 | 1,149,986 → 838,525 | 18,279 | 838,525 |
| **cruise_c3** | 1257 | **51** | **73.99%** | **327** | 1257 → 930 | 327 | 920,058 → 624,755 | 16,733 | 624,755 |
| **skyisle_c1** | 1651 | 3 | 99.45% | 9 | 1651 → 1642 | 9 | 2,113,313 → 2,078,067 | 3,285 | 2,078,067 |
| **skyisle_c2** | 3506 | 3 | 99.74% | 9 | 3506 → 3497 | 9 | 3,270,789 → 3,244,088 | 2,670 | 3,244,088 |
| **skyisle_c3** | 1710 | 5 | 99.36% | 11 | 1710 → 1699 | 11 | 2,150,974 → 2,113,977 | 3,367 | 2,113,977 |

- 孤立分量长什么样（`logs\nav_orphan_details.txt`，取每图最大 1–3 块）：maze 全为 3–4 个小格、z 跨度 0–1u（架顶/窗台类装饰）；bridge_c2 最大 2 格；**cruise 最大孤岛 79–82 格、z 跨 48u（船外舷梯/栏杆顶/救生艇顶等装饰几何）**，且第二、三块有 25–40 格、13–368u 的垂直跨度；skyisle 最大 8 格、z 跨 0（环带装饰）。
- 裁剪日志：`logs\prune_all_nav_r655_final.log`（最终轮，18:30:36，12 个 `PRUNED` + `NAV_PRUNE_ALL_DONE`）；历史轮：`logs\prune_all_nav_r655r4.log`（r4 轮，17:57:58）、`logs\prune_all_nav_r655.log`（r3 预 Must-Exist 轮，17:35:35）。
- 派生产物/留档：`nav\prune_reports` / `nav\pruned` 为**最终轮**（覆盖写）；`nav\prune_reports_r3_pre_mustexist` / `nav\pruned_r3_pre_mustexist` 为 r3 留档；`nav\raw_r2_backup_20261227`、`nav\raw_r3_pre_mustexist` 为 raw 留档。
- 最终预览 console 复测：最终裁剪后的 nav 已在 18:36–18:48 的九图最终预览轮全部实测，**Missing Hiding Spot 告警只在 cruise_c2（237）与 cruise_c3（27）出现**，其余 7 图为 0——详见 §4.8（根因未定位，列为已知遗留）。
- 最终 raw 与 r4 期相比：拓扑/决策一致，只有小幅数值微差——`skyisle_c2` raw areas 3494 → 3506（裁剪 bytes 3,285,329→3,256,953 变为 3,270,789→3,244,088，连通域数仍 3、孤岛仍 9）；`cruise_c1` bytes_in 1,248,518 → 1,248,438（vis 21,931 → 21,930）、`cruise_c2` bytes_in 1,150,061 → 1,149,986、`skyisle_c1` bytes_in 2,113,373 → 2,113,313、`skyisle_c3` bytes_in 2,150,039 → 2,150,974；`cruise_c1/c2` 的裁剪后字节 918,449→918,374、838,600→838,525，`skyisle_c1` 2,078,127→2,078,067。12 图的孤岛面积数与 `PRUNED` 决策全部不变；微差原因（最终 BSP 变化导致 navgen 输出字节差异）未逐项定位。
- 一致性（最终快照 18:49:15）：`checks.nav_fresh_vs_final_bsp_all=true`（`audit_gen.json` 时间 ≥ 最终 BSP 时间，12/12）、`checks.nav_prune_report_matches_final_bsp_all=true`（12/12）、`checks.nav_file_in_outdir_present_all=true`（12/12）、`checks.nav_file_in_outdir_equals_pruned_all=true`、`<类型>_nav_in_vpk=true`（4 类 × 3 图，脚本直读 VPK 目录树）。
- 路径备注：最终裁剪报告落在 `D:\L4D2_Work\_r655_work\nav\prune_reports\*.json`、裁剪产物在 `_r655_work\nav\pruned\*.nav`（`_r655_work\prune_reports` 这个目录不存在）；本脚本按 `nav\prune_reports` 读取，12 图 `bsp_size` 全部与最终 BSP 对得上。

---

## 6. 来源（只列真实存在的本机路径与已检索到的链接）

### 6.1 本机官方 FGD（事实依据）

`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\left4dead2.fgd`

- L772 `WeaponSpawnSingle` 基类；L787 `2 : "Must Exist" : 0`；L792 `WeaponSpawn`（base WeaponSpawnSingle）；L833 / L847 `2 : "Spawned Item Must Exist" : 0`；
- L864–887 各 `weapon_*_spawn`（base WeaponSpawn）；L890 `weapon_pipe_bomb_spawn`；L895–897 `weapon_first_aid_kit_spawn` / `weapon_pain_pills_spawn` / `weapon_adrenaline_spawn`（base WeaponSpawnSingle）；L1013 `weapon_ammo_spawn`（base WeaponSpawn）。

### 6.2 已检索到的 Valve Developer Community 页面（2026-12-27 检索命中；未编造）

- https://developer.valvesoftware.com/wiki/Left4dead2.fgd
- https://developer.valvesoftware.com/wiki/Weapon_spawn
- https://developer.valvesoftware.com/wiki/Weapon_smg_spawn
- https://developer.valvesoftware.com/wiki/List_of_L4D_2_Entities
- https://developer.valvesoftware.com/wiki/L4D2_Level_Design/Weapon_and_Item_Spawning?uselang=zh
- https://developer.valvesoftware.com/w/index.php?title=Weapon_item_spawn&printable=yes

（代码注释里引用的 wiki 原句 "always spawn in the same spot"（`tool\gen_cruise.mjs` L1143、`tool\gen_skyisle.mjs` L523）在本机没有留原链接，未补链接。）

### 6.3 仓库代码

- `tool\make_maze_alone.py`（R655 配给架/真实枪/point_template 段）
- `tool\make_bridge_alone.py`（R655 `weapon_cache`、`r655_real_gun`/`r655_template_guns`、管雷类名、spawn 类 `spawnflags=2`）
- `tool\gen_cruise.mjs`（R655 确定性补给 + 8 枪实体模板 + r6 补光 L1050–1051）
- `tool\gen_skyisle.mjs`（R655 确定性补给 + 8 枪实体模板）
- `tool\nav_prune_orphans.py`（NAV 孤岛裁剪）

### 6.4 本轮证据文件（全部在 `D:\L4D2_Work\_r655_work\`）

| 用途 | 路径 |
|---|---|
| 基线/改后审计 | `item_inventory_baseline.json`、`item_inventory_after.json`（最终 r5/r6 口径） |
| 汇总脚本 / 统计 | `summarize_r655.py` → `r655_stats.json` |
| 配给架几何核验 | `r655_geometry_verify.json` |
| NAV 生成态 | `navgen2\<图>\audit_gen.json`、`logs\navgen2_*summary*.txt`（每图最新合并；最终轮分型汇总 `logs\navgen2_bridge_final_summary.txt` / `navgen2_cruise_final_summary.txt` / `navgen2_skyisle_final_summary.txt` 各 3 行 `NAVGEN2_OK=1`）、`logs\navgen2_all_summary.txt`（滚动汇总）、`logs\run_navgen_r655_final_driver.log`（最终轮，`NAVGEN_FINAL_DONE 18:29:13`）、`logs\run_navgen_r655_r4_driver.log`（r4 轮） |
| NAV 裁剪 | `nav\prune_reports\<图>.json` / `nav\pruned\<图>.nav`（最终轮，18:30:31–36）；`nav\prune_reports_r3_pre_mustexist\<图>.json` / `nav\pruned_r3_pre_mustexist\<图>.nav`（r3 留档）；`logs\prune_all_nav_r655_final.log`（最终轮）、`logs\prune_all_nav_r655r4.log`（r4 轮）、`logs\prune_all_nav_r655.log`（r3 轮）、`logs\nav_orphan_details.txt` |
| 构建/打包日志 | `logs\build_maze_r655_r4.log`、`build_cruise_r655r5.log`、`build_bridge_r655r5.log`、`build_skyisle_r655r5.log`、`build_cruise_r655r6.log`、`logs\rebuild_r655r4_driver.log`、`logs\rebuild_r655r5_driver.log`、`logs\package_maze_r655.log`、`logs\package_bridge_r655.log`、`logs\package_cruise_r655.log`、`logs\package_skyisle_r655.log`（均 18:30:52–55 最终重打包）、`logs\package_all_r655_rerun.log`（最终重打包驱动，18:30:50–55，四类 exit=0）、`logs\package_all_r655_driver.log`、`logs\package_all_r655r4_driver.log`、`logs\vpkl_r655r4_build.txt`、`logs\vpkl_all_final_r655r4.txt` |
| 隔离复编日志 | `logs\stage_logs_r655_summary.txt`（18:34:28，12 图 `vbsp=0 vvis=0 vrad=0`）、`logs\stage_logs_r655_driver.log`（`R655_STAGE_LOGS_DONE`）、`logs\stage_<map>\vbsp|vvis|vrad_<map>.log` |
| 预览实拍（过期，仅留档） | `logs\shoot_final_preview_r655_summary.txt` → `logs\shoot_r655fin_*.log`、`shots\obsolete_preview_r3_missing_spawnflags_20261227_174437\`；`logs\shoot_final_preview_r655r4_summary.txt` → `logs\shoot_final_preview_r4_*.log`、`shots\obsolete_preview_r4_spawner_no_show_20261227_180835\` |
| 测试实拍（r5/r6） | `logs\test_r5_cruise_c1_shoot.log`、`shots\test_r5_cruise_c1\`（5 张）；`logs\test_r6_cruise_c1_shoot.log`、`shots\test_r6_cruise_c1\`（5 张）；注入产物 `verify\r655r5t\cruise_c1\`、`verify\r655r6t\cruise_c1\` |
| 九图正式预览（已完成） | `logs\shoot_final_preview_r655final_summary.txt`、逐图日志 `logs\shoot_final_preview_fin_<map>.log`、逐图注入 `logs\inject_r655fin_<map>.log`、图片 `shots\final_preview\<map>\`（18:34:46–18:48:55 九图全部 `exit=0 png=5`，共 45 张，`=== PREVIEW_SHOOT DONE 18:48:55 ===`） |
| 实体 lump 校验 | `check_bsp_ent_flags.py`（18:06） |
| 控制台（告警） | `logs\console_after_cruise_c2_20261227_183756.log`（最终预览轮 237）、`logs\console_after_cruise_c3_20261227_183930.log`（最终预览轮 27）、`logs\console_after_cruise_c1_20261227_183621.log`、`logs\console_after_skyisle_c1_20261227_184104.log`、`logs\console_after_skyisle_c2_20261227_184238.log`（均 0）；历史轮 `logs\console_after_cruise_c2_20261227_174105.log`、`..._180523.log`、`logs\console_after_cruise_c3_20261227_171709.log`、`..._174239.log`、`..._180658.log` |
| 审计日志旁证 | `logs\audit_supplies_after_r655_final.log`（18:31:16 最终）、`logs\audit_after_r3.log`、`logs\audit_after_r4.log`、`logs\audit_supplies_after_r655r4.log`、`logs\audit_compare_summary.txt` |
| 最终门禁 / 最终预览（已完成） | `logs\gate_r655_final_summary.txt`、`logs\gate_r655r4_<map>.json/.log` 12 图；`shots\final_preview\<map>\` 九图各 5 张（共45张，bridge 三图 18:49–18:54 重拍）；bridge 旧图 `shots\obsolete_preview_r655_bridge_spawn_badcam_20261227_184916\`；maze 配给架 `shots\maze\maze_c{1,2,3}\racks\` 各5张、缩略图 `shots\maze\_rack_thumbs\`；`shots\maze\maze_c2\key66\`（r3 新拍66张） |

---

## 7. 收口回填与已知遗留（原 `pending_items` 快照已由 §10 最终证据关闭或披露）

> 快照（`generated_at` = 2026-12-27T18:49:15+08:00）`checks` 为 true 的包括：四类 `_bsp_present/_vpk_present/_build_log_prog100/_final_log_prog100/_final_vpk_has_nav_per_log/_nav_in_vpk/_nav_file_in_outdir/_weapon_template_chain_ok/_totals_crosscheck_ok`、`bridge/cruise/skyisle_spawners_all_must_exist`、`cruise_r6_two_lights_added`、`r6_test_shoot_gate_pass`、`r4_preview_cruise_c1_not_pass`（说明 r4 确实失败）、`nav_fresh_vs_final_bsp_all`、`nav_prune_report_matches_final_bsp_all`、`nav_file_in_outdir_present_all`、`nav_file_in_outdir_equals_pruned_all`、`stage_logs_summary_present`、`stage_logs_all_exit0`（12 图 vbsp/vvis/vrad 全 0）、`maze_geometry_verify_clean`。
> 为 false 的 4 项：`maze_spawners_all_must_exist`（口径差：maze 配给架补给由实拍验证可见，保留原用法）、`r5_test_shoot_gate_pass`（预期：r5 黑片，r6 已修）、`hiding_spot_warnings_zero`（最终预览复测 cruise_c2=237、cruise_c3=27，见 §4.8）、`final_gate_summary_present`（最终已完成，`logs\gate_r655_final_summary.txt` 12 行及 `R655_FINAL_GATE_DONE`）。`preview_final_shots_done` 为 true（九图 45 张最终版完成）。

**已回填（最终证据）**

1. 最终实拍与门禁：九图最终预览全部 `GATE=pass=True total=5 ok=5`，逐站亮度、bridge 重拍与目检见 §10.2；`logs\gate_r655_final_summary.txt` 12 行、exit=0、结尾 `R655_FINAL_GATE_DONE`：maze/bridge 六图 `score=100 PASS=23`，cruise 三图 `score=85 PASS=14 NOT_MET=3 UNKNOWN=3`，skyisle 三图 `score=85 PASS=13 NOT_MET=4 UNKNOWN=3`（非通过项均既有通用材质/视觉门禁，见 §10.1）。

**已知遗留 / 主代理裁定（均为既成事实，非占位）**

2. 最终裁剪后的 nav 实拍 console 仍有 Missing Hiding Spot 告警：cruise_c2=237、cruise_c3=27；cruise_c1、skyisle_c1、skyisle_c2 为 0；生成态 navgen console 全 0；根因未定位。**主代理裁定：R655 按已知遗留如实披露，不阻塞收口；入 R658 队列修 nav_prune HidingSpot 引用重映射并复测**（见 §4.8、§10.4）。
3. maze 配给架 spawn 类补给（ammo/急救/药片/燃烧瓶/管雷/肾上腺素）无 `spawnflags=2`（24/22/24 个/图），与另三类口径不一致；**主代理裁定：r3 配给架 5 站实拍全可见，保留现有写法，不为此在 R655 扩改**（见 §3.1、§10.3）。
4. cruise 露天 5 点净空/支撑、skyisle 点 4/5 收边偏移目前只有代码注释 + VMF 坐标证据，未跑独立三维净空脚本复核（见 §4.7）。
5. maze 的 `shoot_all_r655_summary` 显示实拍 1 张过曝判废（`TOLERATED_OVER1`，p_any250=30.1%），是否在本轮内接受为容许项需最终门禁口径确认。

---

## 8. 后续 R656 / R657 清单（承接 `reports\r654_maze_material_zone_closeout.md` §5 的主代理裁定优先级，本轮不实施）

> 依据：`reports\r654_maze_material_zone_closeout.md` §5 记载 2026-12-27 用户反馈（机关太少、可玩性低、平衡没搞好、武器物资布置不到位、现代建筑结构学习不足）与主代理裁定：R655（P0，已扫）→ **R656（P0）机关与可玩性** → **R657（P1）现代建筑结构**。以下为待办清单草案（非既成事实）。

### R656 机关与可玩性（P0，清单草案）

1. 学官方战役机关/节奏（逐图归纳）：
   - 选取 3–4 张官方图做"机关-触发-提示-反馈-收束"事件链拆解（如 c1m1/c2m1/c4m1/c5m1），产出可复用的机关事件链模板文档；
   - 每条模板须含：触发体/按钮（`func_button`/`trigger_once`/`trigger_multiple`）、可见/可听提示（`game_text`/灯光/音效）、状态机（`logic_relay`/`logic_case`/`logic_timer`）、失败或时间压力、奖励/风险对等；
   - 先满足"至少一条完整可复现事件链"的验收判据（实拍 + console 无报错），再扩量。
2. 现有机关盘点与量化（先盘点再补，避免重复）：
   - maze 已有：`maze_slider_*` 活动墙+手动按钮 `maze_mover_button`、发电机三按钮 `maze_generator_{0..2}`（油桶支路）、`maze_boss_trigger`（Tank+Witch）/`maze_panic_trigger`、`maze_exit_trigger`、地刺/闸刀类陷阱（`MAZE_TRAPS`）、闸门（`gates=fire` 木桶/油桶）；
   - bridge 已有：`crescendo`、`tank_trigger(int(total*0.80))`；
   - cruise 已有：`director_panic` relay + `panic_t1/panic_t2` 定时器；skyisle 以地形/台地压力为主。
   - 量化判据建议（待主代理定稿）：每图至少 1 条完整事件链 + 机关密度下限 + 风险收益（绕路奖励 ≥ 主线）可测。
3. 风险收益平衡：结合 R655 的物资梯度（8 枪/6 枪 + 确定性补给）给每个机关配"失败代价 / 成功回报"，用审计脚本统计每次事件链的补给量差（避免又回到"堆补给"）。
4. 验收（量化判据由主代理在 R656 启动前定稿，非本轮内容）：实拍关键节点 + console 无报错 + 门禁 `tool/gate.ps1` 过项 + 可复现性（同 seed 同结果）。

### R657 现代建筑结构（P1，清单草案）

1. 系统学习（先学后做）：
   - 现代建筑图纸规则：功能分区（入口 → 门厅 → 竖向交通 → 使用空间 → 屋面）、柱网/开间、层高、窗墙比、立面韵律、材质层次（结构/填充/饰面）；
   - 素材来源：官方战役 city/metro 类现代建筑（酒店/商场/街区）截图与体量归纳，形成"图纸规则表"再落图，不从零臆造。
2. 优先改造对象：`city` / `metro`（r654 报告已点名优先），其次 maze 的 city 主题（若与 R656 冲突，按主代理裁定排序）。
3. 落地与验收（量化判据由主代理在 R657 启动前定稿，非本轮内容）：每图至少可辨认的 N 类建筑原型；体块/立面/流线逐项对照图纸规则表；不牺牲玩法空间（通道宽度、掩体间距、NAV 连通率 ≥ 现状）。

---

## 9. 已知不确定项 / 本报告口径限制

- 本报告为**最终版**：NAV/裁剪/重打包/审计/隔离复编/九图最终预览（含 bridge 三图重拍）/maze 配给架与 key66 重拍/最终门禁均已完成并写入正文与 §10；maze 最终产物为 `out_maze_build_r3`；原 BSP/VPK/裁剪字节/时间表中沿用 r2 的 maze 行已全部更新为 r3 实测值。
- 统计快照存在时间窗：`r655_stats.json` 的 `generated_at` = 2026-12-27T18:49:15+08:00，已覆盖 r5 重建（18:12:07）、r5 测试（18:14:24）、r6 重建（18:17:03）、r6 测试（18:18:51）、最终轮 navgen（18:29:13）、最终裁剪（18:30:36）、最终重打包（18:30:55）、最终审计（18:31:16）、隔离复编（18:34:28）、九图预览全部完成（18:34:46–18:48:55）；**最终门禁完成后请重跑 `summarize_r655.py` 刷新 `r655_stats.json` 再引用**。
- 九图最终预览共45张（每图5张）全部 `exit=0` 且 `GATE=pass=True total=5 ok=5`；cruise/skyisle 日志为 `logs\shoot_r655fin_<map>.log`，bridge 最终重拍版覆盖在 `logs\shoot_final_preview_fin_bridge_c*.log`；逐站亮度与目检结论见 §10.2。
- "r4 预览 shot0 只见弹药堆、枪位为空"与"r5 测试实拍枪体可见"均以实拍目视/主代理与用户确认为据；亮度判读只量亮度，不识别枪体，所以 r4 shot0 亮度 47.9 判 `ok` 并不能反证枪存在——以目视为准（已归档的 r4 PNG 仍留在 `shots\obsolete_preview_r4_spawner_no_show_20261227_180835\` 可复核）。
- "r4 BSP 实体 lump 28 个 spawner 全带 spawnflags=2"来自 `check_bsp_ent_flags.py` 的实测（主代理告知），本报告未重跑该脚本。
- "旧 +32u / 露天点 y=±480 穿模悬空"以 r2 VMF 坐标 + 生成器注释为证，未做独立几何复核（无三维净空脚本）。
- NAV 裁剪报告字段 `components_removed` 的数值等于 `areas_in − areas_out`（面积数），与"连通域个数"不是同一量；本报告按"裁剪掉（面积数）"表述。
- §5 NAV 表为最终轮口径（18:30:31–36 裁剪）；最终裁剪后的 nav 已由 18:36–18:48 的九图最终预览 console 全部实测，确认 Missing Hiding Spot 告警只在 cruise_c2（237）/ cruise_c3（27），其余 7 图为 0（见 §4.8）；根因未定位，影响未做行为实测。
- 隔离复编 `stage_logs_r655_summary.txt` 的 `bspBytes`（如 maze_c1 10,465,364、cruise_c1 6,042,024）是隔离环境复编产物字节，与最终发布目录 BSP（17,320,136 / 10,510,184 等）不同，**不能**当产物字节引用，只作为"12 图三工具 0 退出"的旁证。
- 四类最终 VPK 的字节数与 SHA256 为 18:30:50–55 重打包后的现算值；若另一路工作流再次重打包了同类 VPK，请重跑脚本刷新 hash 后再引用。
- 审计口径：§1.3 表里的"总实体"与基线 37/28 的口径差已见 §1.4（基线含通用池/刷枪点/双写枪条目，改后为最终实装物资计数）；引用数字时请连同口径一起引用。

---

## 10. 最终收口补记（2026-12-27 19:32，主代理实测）

### 10.1 最终门禁（`logs\gate_r655_final_summary.txt`，exit=0，`R655_FINAL_GATE_DONE`）

| 图组 | score | PASS | NOT_MET | UNKNOWN | MISMATCH | INFO | 非 PASS 说明 |
|---|---:|---:|---:|---:|---:|---:|---|
| maze_c1 / c2 / c3 | 100 / 100 / 100 | 23 / 23 / 23 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 1 | 全过；r3 岩石回修后复跑 |
| bridge_c1 / c2 / c3 | 100 / 100 / 100 | 23 / 23 / 23 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 1 | 全过 |
| cruise_c1 / c2 / c3 | 85 / 85 / 85 | 14 / 14 / 14 | 3 / 3 / 3 | 3 / 3 / 3 | 0 | 1 | `mat.distinct>=18`=14（需≥18）；`visual.family_ok>=5`=1 类(structure)；`visual.roof_form` ridge=0/slope=0/mat=0；UNKNOWN 为缺 `.gen.stats.json` 的 `geometry.door_clear`、`fog.*`、`gen.brush_planes_unique` |
| skyisle_c1 / c2 / c3 | 85 / 85 / 85 | 13 / 13 / 13 | 4 / 4 / 4 | 3 / 3 / 3 | 0 | 1 | `mat.top3<=75%`=94.31%（未达标）；`mat.distinct>=18`=7；`visual.family_ok>=5`=1 类；`visual.roof_form` 0；UNKNOWN 同为缺 `.gen.stats.json` 的三项 |

> 归属：cruise/skyisle 的非 PASS 项属 R655 前既有通用材质/建筑视觉判据，不是 R655 物资/枪械/NAV 改动回归；maze/bridge 六图全项通过。逐图 JSON 在 `logs\gate_r655r4_<map>.json`。

### 10.2 最终九图预览（45 张）与人工目检

- **出图与门禁**：`logs\shoot_final_preview_r655final_summary.txt`（18:34:46–18:48:55）九图均 `exit=0 png=5`、`GATE=pass=True total=5 ok=5 black=0 over=0 cont=0`；bridge 首轮机位因拍到混凝土/从桥外拍幸存者，`make_r655_preview_plans_v2.py` 用 `load_boxes/los_clear` 重选机位（c1/c3 `(124,266,-10)` yaw=180、pitch≈15.7；c2 `(404,266,86)`），18:49:22–18:54:05 重拍三图（`logs\shoot_final_preview_r655final_bridge_fix_summary.txt` 全 exit=0 png=5、`GATE=pass=True total=5`），旧图归档 `shots\obsolete_preview_r655_bridge_spawn_badcam_20261227_184916\`。
- **逐站亮度（全部 ok）**：
  - cruise_c1：47.9 / 90.1 / 92.6 / 77.9 / 66.1；cruise_c2：60.7 / 80.5 / 89.1 / 78.7 / 71.3；cruise_c3：42.3 / 86.7 / 90.6 / 78 / 70.3；
  - skyisle_c1：82.6 / 78.8 / 90.3 / 84.5 / 93.8；skyisle_c2：81.1 / 78.6 / 89.1 / 84.9 / 90.5；skyisle_c3：76.3 / 74 / 88.2 / 84.6 / 96.5；
  - bridge_c1：99.2 / 105 / 102.6 / 118.9 / 101.4；bridge_c2：85.9 / 77.7 / 95.8 / 102.1 / 71.6；bridge_c3：85.4 / 98 / 98.7 / 98.5 / 99.2。
- **主代理由图目检（45 张全看缩略图/裁切）**：cruise 三图各5机位均同框可见真实枪械+弹药/药针（SMG/M16/猎枪/狙击等）；skyisle 三图各5机位可见枪械与补给（c1/c3 shot1 猎枪部分被花池遮挡但枪身可见）；bridge cache1–4 可见枪+弹药，spawn 画面三图可见幸存者已自动拾取起点枪、c1/c2 红急救包在画面内、c1 full crop 清楚见持有武器。所有图仍以台面/地面陈列为主，这是后续 R656 可玩性/摆放语义提升的输入，不虚报已彻底解决。
- 证据目录：`shots\final_preview\<map>\` 每图 5 张共45张；逐图日志 `logs\shoot_r655fin_<map>.log`（bridge 最终重拍为 `logs\shoot_final_preview_fin_bridge_c*.log`）。

### 10.3 maze r3 配给架遮挡回修与重拍

- **问题**：19:00 实拍 maze 三关配给架各 5 张（`logs\shoot_rack_maze_r655_summary.txt` 三图全部 exit=0 png=5、`RACK_SHOOT DONE 19:00:30`）后，主代理目检 `shots\maze\_rack_thumbs\maze_c2_4.jpg` 发现 maze_c2 第4架 `route_3_p0.83` cell `(5,12)` 被两个随机 `prop_dynamic swamp_rock01`（位于 `(1322,3114)`、`(1494,3286)`）穿模埋住。
- **修复**：`tool\make_maze_alone.py` 约 L3425 随机街景道具循环中新增 4 行中文注释 + `if (_pi, _pj) in _R655_RACK_CELLS: continue`（仅跳过配给架格，solid=0 装饰物不影响走线/碰撞）；重建 `out_maze_build_r3`（`tool\build_type_campaign.ps1 -Type maze -Name maze -OutDir ...\out_maze_build_r3 -GameDir ...\iso_game_clean -Compile -Package -Force`，exit=0；日志 `logs\build_maze_r655r3.log`）。
- **r2→r3 差异实证**：c1/c3 VMF 字节哈希逐字节相同（2,149,978 / 4,924,998），仅 c2 VMF 2,941,925→2,941,640；BSP c1 17,320,136 同、c2 16,334,632→16,334,484、c3 26,228,704 同；c1/c3 lump 仅 PHYSCOLLIDE/GAME_LUMP 工具非确定性差异，c2 增 ENTITIES/FACEIDS。
- **r3 全链复跑**：`run_navgen_maze_r3.ps1` 19:04:50–19:06:34 三关 RAW NAV（`logs\navgen2_maze_final_summary.txt` 三行 `NAVGEN2_OK=1`）；裁剪 c1 495→482（279,757→275,792 B）、c2 668→649（387,544→381,769 B）、c3 494→479（209,547→206,477 B，main_share_before 0.9737/0.9716/0.9696）；重打包 VPK 95,706,185 B/21条目/3 NAV；隔离复编 `logs\stage_logs_r655_summary.txt` maze 三关 `vbsp=0 vvis=0 vrad=0`（17.9/13.5/15.3 s）。
- **重拍验收**：旧 c2 图归档 `shots\obsolete_r655_maze_c2_r2_before_rockfix_20261227_191559\`；`logs\shoot_rack_maze_c2.log`：19:16–19:17:41 五站 94.7/73.1/60/79.4/89.6 全 ok，`GATE=pass=True total=5 ok=5 black=0 over=0 cont=0`；主代理复看新 `maze_c2_4.jpg` 岩石完全消失、SMG+弹药架清晰；c1/c3 配给架图沿用（VMF 同字节）。`maze_c2 key66` 用 r3 BSP 重拍：`logs\shoot_all_r655_driver.log` `maze_c2 exit=0 sec=338.9 pass=True total=66 ok=66 black=0 over=0 cont=0`（19:23:52）。c1/c3 VMF 同 r2 故 key66 沿用；`logs\shoot_all_r655_summary.txt` 中 c1 记 `SKIP_ALREADY_DONE png=66 pass=False`（run_wide ok=65/66、1张过曝 `PLAZA_A_下` 属既有 R627 已目检边缘过曝，门禁接受）；c3 66/66 pass=True。

### 10.4 最终审计数字与产物状态（来源：`_r655_work\item_inventory_after.json`、文件实测）

- maze c1/c2/c3：total 37/35/37，firearms_actual 10/10/10，ammo 10/9/10，first_aid 4/3/4，pills_adrenaline 5/5/5，throwables 5/5/5，objective_gascan 3/3/3，cluster512 7/7/7，near600 0.189/0.2/0.189，fireNear600 0.4/0.4/0.4。
- bridge c1/c2/c3：total 20/23/23，firearms_actual 6/6/6，ammo 5/6/6，first_aid 3/3/3，pills_adrenaline 2/2/2，throwables 4/6/6，cluster512 6/6/4。
- cruise c1/c2/c3：total 28/28/28，firearms_actual 8/8/8，ammo 8/8/8，first_aid 2，pills_adrenaline 5，throwables 5，cluster512 7。
- skyisle c1/c2/c3：total 21/21/21，firearms_actual 8/8/8，ammo 5，first_aid 2，pills_adrenaline 3，throwables 3，cluster512 4。
- 实验类（city/highrise、metro、island、wheat）本轮仅完成基线审计，未改其物资；改后审计总表中总数分别为 city/highrise c1/c2/c3 45/39/49、metro 45/45/43、island 48/51/51、wheat 44/46/44（完整字段见 `item_inventory_after.json`，后续优化列入 R656/R657 或新队列项，不在本轮宣称已改善）。
- 最终 VPK（字节 / 条目 / NAV 条目 / SHA256 前16）：maze 95,706,185 / 21 / 3 / 7eaccf33636dde33；bridge 45,691,088 / 23 / 3 / 331bbfb23cf9bfcd；cruise 41,833,945 / 37 / 3 / 768b78ad82eba910；skyisle 22,220,069 / 27 / 3 / 156b5036d3956a0f（`logs\vpkl_all_final_r655r4.txt`，maze 为 r3 复跑后实测）。
- 已知遗留（如实披露，非本轮失败遮罩）：cruise_c2/c3 最终 NAV 在实拍 console 各有 237/27 条 `Corrupt navigation data. Missing Hiding Spot`（根因未定位，未影响启动/实拍/门禁）；maze 配给架 spawner 未补 `spawnflags=2` 但实拍确认可见（后续统一口径）；maze key66 c1 旧图 1 张既有边缘过曝；cruise/skyisle 通用材质/建筑视觉门禁分数 85 非 R655 回归；四类武器仍多为台面/地面陈列，用户提出的机关少/可玩性/现代建筑结构问题由 R656/R657 承接。
