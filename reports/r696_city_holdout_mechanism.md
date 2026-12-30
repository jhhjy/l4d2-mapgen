# R696 city/highrise「应急信号塔」守点机关 + 风险回报奖励

- 轮次：R696（2026-12-30，本机 Windows 本地执行、本地提交不 push）
- 范围：city / highrise 城市双战役 6 图新增街道「应急信号塔」守点机关与 4 件风险回报奖励；六图重建、烘焙 cubemap、基线 NAV 复用、静态机关审计、BSP 核心几何对比与次级 lump 差异取证、两幅实机探针、六图成品 VPK console 复测、九套正式包渲染审计、VPK 重打包与正式包归档；只读学习线 1 条。
- 规则：质量优先；先学后做；所有代码带中文注释；删除/替换均走归档；所有数字来自落盘 JSON/日志（统计原始数据见 `reports/r696_city_holdout_mechanism_stats.json`）。
- 结论：**全部验收项 PASS**；`final_packages/city_campaign.vpk` = 475,724,017 B / SHA256 `95a9aa7452ab2076eeca8995009f2864c9f7f8e92c2595ada2e81abac12b2b85`；`final_packages/highrise_campaign.vpk` = 475,730,986 B / SHA256 `924a6fb5cf770b36643cbd71dba0fe85c2fa818739939679d3baf9eee383d8df`。city / highrise 两份六图机关脚本共用同一份 `city_gameplay.nut`（10,415 B，SHA256 `a1392e1d7da5349d6cef6da9c8b73907f8cc40231190638ca1ffe3c875f26dd9`）。

## 1. 本轮目标与完成摘要

| # | 验收项 | 结果 | 证据 |
|---|---|---|---|
| 1 | 只读学习线 | PASS：`_r696_study/` 交付 34,176 B 研究记录 + 14,189 B 来源清单，已归档入仓 | `reports/r696_study_city_holdout_mechanism.md`、`reports/r696_study_sources.json` |
| 2 | 六图机关实现 | PASS：每图 13 个 `city_mech_*` 点实体 + 外层脚本 `scripts/vscripts/city_gameplay.nut`；圆形 r=120u 守点、16s、第 1/8s 两波 `ForcePanicEvent`、离区 6s RESET、8s 冷却、一次性 4 件奖励 | `tool/lib/urban_supplies.mjs`、`tool/coord2map.mjs`、`tool/vscripts/city_gameplay.nut` |
| 3 | 六图重建与烘焙 | PASS：`build_r696_all.exit=ALL_OK`，烘焙 6/6 `ok=true`、`console_has_error=false`、无残留进程 | `_r696_work/logs/build_r696_all.exit`、`bake_all_r696.json` |
| 4 | NAV 复用 | PASS：6/6 `REUSE_NAV`，仅 NAV 头 bspSize 对齐最终 BSP，其余整文件逐字节一致 | `_r696_work/logs/nav_reuse_r696.json` |
| 5 | 静态机关审计 | PASS：6/6 `all_ok`，武器 23/22/23（两侧同）与基线一致，512u 聚集 4→6 恰好压红线 6，锚点/奖励/贴地/脚本配置零 issue | `_r696_work/logs/city_holdout_audit_r696.json` |
| 6 | 核心几何不回归 | PASS：六图核心 48 项世界几何 lump 逐字节一致、`core_geometry_diffs=[]`；3 项次级数据差异有完整取证，非几何回归 | `_r696_work/logs/geometry_compare_r696.json`、`lump_diff_evidence_r696.json` |
| 7 | 两图实机机关探针 | PASS：`city_c1` 64.3 s、`highrise_c1` 63.5 s，全 checks 为真；每图 4 张 1280×720 截图（含抬头信标验证帧） | `_r696_work/logs/holdout_probe_*_r696.json`、`_r696_work/shots/{city_c1,highrise_c1}/` |
| 8 | 六图 console 复测 | PASS：6/6 `load/precheck/postcheck=true`，Missing Hiding Spot=0，Corrupt navigation=0，`console_bad_final=[]`，6 张 1280×720 截图 | `_r696_work/logs/console_retest_r696.json` |
| 9 | VPK 重打包与正式包 | PASS：两套 150→151 条，替换 6 条 BSP/NAV + 新增外层 VScript，其余 144 条逐字节一致；`final_packages` 与 `SHA256SUMS.txt` / `README.md` 已更新 | `repack_all_r696.json`、`final_packages_update_r696.json` |
| 10 | 九套正式包渲染审计 | PASS：9 packages / 36 maps / 0 errors / 0 warnings / 34 infos | `_r696_work/logs/render_audit_final_packages_r696.json` |

## 2. 只读学习线结论（设计依据）

学习线在独立目录 `_r696_study/` 只读完成（不改仓库、不编译、不启动游戏），产物已归档：

- 机制骨架沿用 metro 已实机验证的 VScript 轮询 + 两波 `director.ForcePanicEvent` + `point_template/env_entity_maker ForceSpawn` + 一次性奖励。
- **守点区改圆形 r=120u**：原 600×600u 方框铺满 15.7m 街道（面积 metro 240×220u 的 6.8 倍），路过必触发；圆形面积约为 metro 的 0.86，两侧留路缘/人行道可绕行，且不受斜街轴对齐投影影响。
- **512u 聚集红线 ≤6**：WIP 锚点写死 frac=0.575 时 c1/c3 实算聚集≈8（站 4/5 各 2 件 + 奖励 4 件）；改为逐图候选扫描硬约束，c1 必须后移到约 0.85 段，c2 留中段、c3 可贴站解。
- **奖励 4 件套**：保留 `weapon_autoshotgun`（`weapon_rifle` hull_min 未补测，接受与站 2 同款折中）、弹药、急救包、管雷；在锚点 120u 内紧凑落位并避开既有补给、街景道具、安全屋与建筑。
- 命名统一：锚点使用 `info_target` `city_mech_zone`（脚本/审计/报告同一口径）。

## 3. 最终实现

### 3.1 代码改动（全部带中文注释）

- `tool/lib/urban_supplies.mjs`：新增导出 `addUrbanHoldoutMechanism(doc, ctx, plan)`：
  1. 扫描路线（步长 0.005，范围 `[lo+0.02, hi-0.02]`）候选锚点，要求圆心处 `inRegion`、不在建筑内、占位空闲、4 件奖励可落位、完成后 512u 聚集 ≤6、奖励散布 ≤120u；
  2. 评分优先保留 `clusterAfter=6`，其次贴近目标 frac=0.575，再其次增大与既有补给距离；
  3. 4 件奖励逐件用 `collectDocSolids` + `topSurfaceInRange` 贴地（先查上方 64u 内埋入顶面，再查下方 128u 最高顶面），按 `SUPPLY_HULL_MIN_Z` 算最终 z，并写 `reward_snap` 明细；
  4. 生成 `city_mech_*` 13 实体：`info_target`(zone)、2 个 `ambient_generic`（警报/铃）、`env_shake`、`point_servercommand`、`env_sprite`(beacon)、`point_template`、`env_entity_maker`、`logic_script` 与 4 个模板奖励；
  5. 信标最终配置：`model=sprites/light_glow03.vmt`、`rendermode=5`、4 分量 `rendercolor="255 160 48 255"`、`renderamt=255`、`scale=1.2`、`spawnflags=1`，`origin.z=anchorZ+160`（约地面以上 196u、站立眼高上方约 96u）；
  6. 结束时复核 512u 聚集 >6 直接抛错，拒绝破线交付。
- `tool/coord2map.mjs`：在 `applyUrbanSupplyPlan` 之后调用 `addUrbanHoldoutMechanism`，写 `stats.urbanHoldoutMechanism` 与日志；城市类生成时把 `tool/vscripts/city_gameplay.nut` 复制到地图资产目录。
- `tool/vscripts/city_gameplay.nut`（10,415 B，SHA256 `a1392e1d7da5349d6cef6da9c8b73907f8cc40231190638ca1ffe3c875f26dd9`）：独立 `logic_script`（`vscripts="city_gameplay"`）；参数 `R696_ZONE_R=120.0`、`R696_ZONE_TOL=100.0`、`HOLD=16.0`、`LEAVE_RESET=6.0`、`RETRY_CD=8.0`、`REWARD_RADIUS=360.0`、波次 1s/8s；状态机 `IDLE→ACTIVE→DONE`，离区 6s 回 `IDLE` 并置 8s 冷却；`DONE` 只发一次 `ForceSpawn`；颜色写入走 `NetProps.SetPropInt(m_clrRender)` + `m_nBrightness=255` 并对 RGB 0..255 clamp（沿用 R694 加固）；全部提示文字为 ASCII，日志前缀 `[R696][CITY]`。

### 3.2 锚点与奖励落点（静态审计实测）

| 地图 | 锚点 (x, y, z) | frac | 近站/次近站距离 (u) | 距最近既有补给 (u) | 512u 聚集 | 武器总数/预期 |
|---|---|---:|---:|---:|---:|---:|
| `city_c1` | (2701.45, -302.15, 456.00) | 0.8407 | 76.5 / 185.6 | 76.5 | 6 | 23/23 |
| `city_c2` | (3035.65, 2571.98, 516.00) | 0.8300 | 258.8 / 309.2 | 258.8 | 6 | 22/22 |
| `city_c3` | (1241.49, 1743.79, 499.00) | 0.5500 | 162.5 / 295.6 | 162.5 | 6 | 23/23 |
| `highrise_c1` | (2701.45, -302.15, 456.00) | 0.8407 | 76.5 / 185.6 | 76.5 | 6 | 23/23 |
| `highrise_c2` | (3035.65, 2571.98, 516.00) | 0.8300 | 258.8 / 309.2 | 258.8 | 6 | 22/22 |
| `highrise_c3` | (1241.49, 1743.79, 499.00) | 0.5500 | 162.5 / 295.6 | 162.5 | 6 | 23/23 |

| 地图 | # | 类别 | 最终落点 (x, y, z) | 地面顶面 z | hull_min_z | 贴地修正 | 距锚点 (u) |
|---|---:|---|---|---:|---:|---:|---:|
| `city_c1` | 1 | `weapon_autoshotgun` | (2725.22, -357.24, 448.54) | 446 | -2.29 | +20.54 | 60 |
| `city_c1` | 2 | `weapon_ammo_spawn` | (2761.04, -309.11, 441.41) | 440 | -1.16 | +13.41 | 60 |
| `city_c1` | 3 | `weapon_first_aid_kit_spawn` | (2749.21, -237.98, 440.43) | 440 | -0.18 | +12.43 | 80 |
| `city_c1` | 4 | `weapon_pipe_bomb_spawn` | (2689.86, -401.48, 451.15) | 446 | -4.9 | +23.15 | 100 |
| `city_c2` | 1 | `weapon_autoshotgun` | (3035.65, 2571.98, 508.54) | 506 | -2.29 | +20.54 | 0 |
| `city_c2` | 2 | `weapon_ammo_spawn` | (3006.60, 2519.48, 507.41) | 506 | -1.16 | +19.41 | 60 |
| `city_c2` | 3 | `weapon_first_aid_kit_spawn` | (3066.60, 2520.57, 506.43) | 506 | -0.18 | +18.43 | 60 |
| `city_c2` | 4 | `weapon_pipe_bomb_spawn` | (2975.66, 2570.89, 511.15) | 506 | -4.9 | +23.15 | 60 |
| `city_c3` | 1 | `weapon_autoshotgun` | (1241.49, 1743.79, 485.54) | 483 | -2.29 | +14.54 | 0 |
| `city_c3` | 2 | `weapon_ammo_spawn` | (1182.33, 1753.81, 484.41) | 483 | -1.16 | +13.41 | 60 |
| `city_c3` | 3 | `weapon_first_aid_kit_spawn` | (1220.59, 1800.03, 483.43) | 483 | -0.18 | +12.43 | 60 |
| `city_c3` | 4 | `weapon_pipe_bomb_spawn` | (1279.74, 1790.01, 488.15) | 483 | -4.9 | +17.15 | 60 |
| `highrise_c1` | 1 | `weapon_autoshotgun` | (2725.22, -357.24, 448.54) | 446 | -2.29 | +20.54 | 60 |
| `highrise_c1` | 2 | `weapon_ammo_spawn` | (2761.04, -309.11, 441.41) | 440 | -1.16 | +13.41 | 60 |
| `highrise_c1` | 3 | `weapon_first_aid_kit_spawn` | (2749.21, -237.98, 440.43) | 440 | -0.18 | +12.43 | 80 |
| `highrise_c1` | 4 | `weapon_pipe_bomb_spawn` | (2689.86, -401.48, 451.15) | 446 | -4.9 | +23.15 | 100 |
| `highrise_c2` | 1 | `weapon_autoshotgun` | (3035.65, 2571.98, 508.54) | 506 | -2.29 | +20.54 | 0 |
| `highrise_c2` | 2 | `weapon_ammo_spawn` | (3006.60, 2519.48, 507.41) | 506 | -1.16 | +19.41 | 60 |
| `highrise_c2` | 3 | `weapon_first_aid_kit_spawn` | (3066.60, 2520.57, 506.43) | 506 | -0.18 | +18.43 | 60 |
| `highrise_c2` | 4 | `weapon_pipe_bomb_spawn` | (2975.66, 2570.89, 511.15) | 506 | -4.9 | +23.15 | 60 |
| `highrise_c3` | 1 | `weapon_autoshotgun` | (1241.49, 1743.79, 485.54) | 483 | -2.29 | +14.54 | 0 |
| `highrise_c3` | 2 | `weapon_ammo_spawn` | (1182.33, 1753.81, 484.41) | 483 | -1.16 | +13.41 | 60 |
| `highrise_c3` | 3 | `weapon_first_aid_kit_spawn` | (1220.59, 1800.03, 483.43) | 483 | -0.18 | +12.43 | 60 |
| `highrise_c3` | 4 | `weapon_pipe_bomb_spawn` | (1279.74, 1790.01, 488.15) | 483 | -4.9 | +17.15 | 60 |

### 3.3 两次试错与主代理裁定（已归档旧版，不在正式包）

1. **二次全局拍面回归**：初版 `addUrbanHoldoutMechanism` 末尾又调用一次全局 `snapUrbanSupplyEntities(doc)`，把既有 20 件补给整体抬高 +58u；smoke 对比发现后改为仅对新增 4 件奖励逐件贴地，并验证六图 world 块逐字节一致、剔除 `city_mech_*` 后既有实体多重集与 R693 基线完全一致（仅 16 个既有 `env_cubemap` 的 hammer id 因新增 13 实体顺延 +13，键值一致）。旧输出归档 `out_r696_wip_old`、`out_r696_dup_snap_bug`。
2. **低位信标整屏绿雾**：首轮最终构建（低位信标 `origin=anchorZ+60`、`scale=1.4`）实机通过，但主代理逐张目检探针截图发现 `city_c1_done.png` 出现整屏绿色加法光晕（信标与站立眼高 `anchorZ+64` 几乎重合）。主代理按质量优先裁定抬高到 `anchorZ+160`、`scale=1.2`，并新增抬头验证帧重新拍摄；六图全部重编重烘并重做全部后续验证。旧版本整批归档于 `out_r696_beacon_low_bug`、`prebake_beacon_low_bug`、`shots/*_lowbeacon_bug`、`logs/lowbeacon_*`。

## 4. 构建、烘焙、NAV 复用与几何取证

### 4.1 六图重建与烘焙

- `run_build_r696.ps1`：`build_city_r696.exit=BUILD_EXIT=0`、`build_highrise_r696.exit=BUILD_EXIT=0`、`logs/build_r696_all.exit=ALL_OK`。
- `bake_r696.py`：6/6 `ok=true`，`addons_held=13 / addons_restored=13`，`residual_process=[]`，`all_ok=true`。

| 地图 | 预烘焙 BSP (B) | 烘焙后 BSP (B) | 耗时 (s) | ok | console 报错 |
|---|---:|---:|---:|---|---|
| `city_c1` | 46,809,344 | 66,652,584 | 53.4 | True | False |
| `city_c2` | 43,201,812 | 63,045,324 | 51.4 | True | False |
| `city_c3` | 35,190,160 | 55,033,740 | 51.4 | True | False |
| `highrise_c1` | 46,811,672 | 66,654,920 | 52.4 | True | False |
| `highrise_c2` | 43,204,128 | 63,047,648 | 51.4 | True | False |
| `highrise_c3` | 35,192,388 | 55,035,976 | 51.4 | True | False |

### 4.2 NAV 复用（仅对齐头 bspSize）

| 地图 | 判定 | NAV 字节数 (B) | bspSize before → after | 除头外整文件一致 |
|---|---|---:|---|---|
| `city_c1` | REUSE_NAV | 16,239,841 | 66650259 → 66652584 | True |
| `city_c2` | REUSE_NAV | 30,892,000 | 63043001 → 63045324 | True |
| `city_c3` | REUSE_NAV | 20,000,448 | 55031420 → 55033740 | True |
| `highrise_c1` | REUSE_NAV | 16,239,831 | 66652595 → 66654920 | True |
| `highrise_c2` | REUSE_NAV | 30,891,990 | 63045325 → 63047648 | True |
| `highrise_c3` | REUSE_NAV | 20,000,473 | 55033656 → 55035976 | True |

- 说明：本轮机关全部为点实体 + 外层 VScript，不改任何世界刷体/碰撞/可走面，故直接复用同图基线 NAV；`whole_nav_identical_except_bspsize=true` 且仅 offset 12..13 两字节变化。

### 4.3 BSP 核心几何对比与次级 lump 差异取证

- `compare_bsp_geometry_r696.py`：六图 `core_geometry_diffs=[]`（48 项核心世界几何 lump 逐字节一致）、`mech_names_present=13`、`mech_names_missing=[]`、`mech_config_ok=true`、`ent_issues=[]`、`all_ok=true`。
- 次级差异（每图恰好 3 项，长度/集合不变量全为 True）：
  1. `lump 29 PHYSCOLLIDE`：新旧长度相同、hash 不同（派生碰撞多面体数据）；
  2. `lump 35 GAME_LUMP`：总长 −1 B（尾填充），子块 `prps`（静态道具本体，78,584 B）约 1.3 KB 编译期差异，`prpd` 负载 hash 相同，111 个模型名清单一致；
  3. `lump 40 PAKFILE`：新旧长度相同、zip 条目数/VTF 数/cubemap 数/名称集合全同（如 city_c1：166 条、34 VTF、2 cubemap），仅烘焙 cubemap 内容重渲染导致整体 SHA 不同。
- `lump_diff_evidence_r696.py` 用同一世界几何的两次独立编译（`out_r696_dup_snap_bug/city_c1.bsp` vs `prebake/city_c1.prebake.bsp`）对照：world lump 相同但 `PHYSCOLLIDE` 差 68,902 B、`prps` 差 1,298 B，且烘焙前后 `PHYSCOLLIDE` 与 `prps` 负载保持不变，证明这两项属编译期非确定/派生数据，不可当几何回归。

## 5. 最终版实机机关探针

- 探针脚本 `run_probe_r696.py` 从 `out_r696/<type>/<type>_campaign.vpk` 解包加载最终成品，临时追加只读观察 NUT；流程包含真实进区、离区 6s 复位、再次进区守满、抬头验证信标。
- 判定 checks：`script_loaded / ready / active_count≥2 / wave1_fired≥2 / wave2_fired≥1 / reset / done / done_waves2 / reward_pass / probe_in1 / probe_out / probe_in2 / probe_done / no_script_error / no_fatal` 全为 True。

| 地图 | 耗时 | active_count | wave1 触发 | wave2 触发 | reset / done / done_waves2 | reward_pass | 截图数 |
|---|---:|---:|---:|---:|---|---|---:|
| `city_c1` | 64.3 s | 2 | 2 | 1 | True / True / True | True | 4 |
| `highrise_c1` | 63.5 s | 2 | 2 | 1 | True / True / True | True | 4 |

- 探针 console 实录关键行（`logs/console_holdout_probe_*_r696.log`）：
  - `city_c1`：`state=IDLE ready=1 center=2701.45,-302.15,420 hold=16 base_reward=1` → `state=ACTIVE hold=0 waves=0` → `wave=1 fired hold=1`（wave=1 infected=33, 32）→ `state=RESET reason=left_zone resets=1` → `state=ACTIVE hold=0 waves=0` → `wave=1 fired hold=1` → `wave=2 fired hold=8`（wave=2 infected=30）→ `state=DONE hold=16 waves=2` → `state=DONE reward_spawn_requested=1 reward_entities=4 nearby_total=5 result=PASS`。
  - `highrise_c1`：同链路 `state=IDLE ready=1 center=2701.45,-302.15,420 hold=16 base_reward=1` → `ACTIVE` → `wave=1 fired`（infected=30, 30）→ `RESET resets=1` → `ACTIVE` → `wave=1` → `wave=2 fired hold=8`（infected=31）→ `state=DONE hold=16 waves=2` → `reward_spawn_requested=1 reward_entities=4 nearby_total=5 result=PASS`。
- 截图逐张目检（共 8 张 1280×720，位于 `_r696_work/shots/city_c1/`、`highrise_c1/`）：
  - `*_hold1.png` / `*_hold2.png`：守点中字幕可见，画面正常；
  - `*_done.png`：完成字幕 `[CITY] Signal locked! Emergency cache unlocked.` 清晰，**不再出现整屏绿色光雾**（高位信标修复生效；highrise 完成帧左下街景的少量绿色斑块为当轮随机 Spitter 酸液，并非信标光晕）；
  - `*_beacon_up.png`：玩家抬头 -88° 可见正上方绿色信标光球，证明信标真实可渲染且水平视野无遮挡。
- 汇总拼板：`_r696_work/preview_r696_console_sheet.jpg`（6 图加载截图 + 2 张探针完成帧 + 1 张信标抬头帧）。

## 6. 六图成品 VPK console 复测

| 地图 | load / precheck / postcheck | Missing Hiding Spot | Corrupt navigation | console_bad_final | 截图（字节） | 耗时 |
|---|---|---|---|---:|---|---:|
| `highrise_c1` | True / True / True | 0 | 0 | [] | True (1923561 B) | 36.4 s |
| `highrise_c2` | True / True / True | 0 | 0 | [] | True (2061217 B) | 36.6 s |
| `highrise_c3` | True / True / True | 0 | 0 | [] | True (1956683 B) | 36.3 s |
| `city_c1` | True / True / True | 0 | 0 | [] | True (1924361 B) | 36.2 s |
| `city_c2` | True / True / True | 0 | 0 | [] | True (2060974 B) | 36.5 s |
| `city_c3` | True / True / True | 0 | 0 | [] | True (1956322 B) | 36.2 s |

- 汇总：`all_pass=True`，`residual_process=[]`，`addons_held=13` / `addons_restored=13`；6 张截图均为 1280×720、主代理已目检正常。

## 7. VPK 重打包、正式包更新与九套渲染审计

- 重打包（`repack_campaigns_r696.mjs`）：两套均 `ok=true`、`issues=[]`，条目 150→151（新增 `scripts/vscripts/city_gameplay.nut`，10,415 B，CRC 3676879412，SHA256 `a1392e1d7da5349d6cef6da9c8b73907f8cc40231190638ca1ffe3c875f26dd9`），替换 6 条 BSP/NAV，未替换 144 条逐字节一致，无缺失材质。
- 正式包（`final_packages_update_r696.py` 门禁全过）：`final_packages/city_campaign.vpk` 475,724,017 B / `95a9aa7452ab2076eeca8995009f2864c9f7f8e92c2595ada2e81abac12b2b85`；`final_packages/highrise_campaign.vpk` 475,730,986 B / `924a6fb5cf770b36643cbd71dba0fe85c2fa818739939679d3baf9eee383d8df`；`SHA256SUMS.txt` 与 `README.md`（标题改为 R696、追加本轮叙述、替换两行）已同步并复核哈希一致。
- 九套正式包 `tool/audit_render_entities.py --strict`（`_r696_work/logs/render_audit_final_packages_r696.json`）：**9 packages / 36 maps / 0 errors / 0 warnings / 34 infos**，退出码 0。city / highrise 六图各 9 个 `env_sprite`（新增 1 个信标为 4 分量色 + rm5 + alpha=255，审计 0 error/0 warning）；每图 2 条 info 为既有 `prop_door_rotating_checkpoint` 3 分量色无害提示，与本轮机关无关。

| 战役 | 含 credits 图数 | errors | warnings | infos |
|---|---:|---:|---:|---:|
| bridge | 4 | 0 | 0 | 0 |
| city | 4 | 0 | 0 | 6 |
| cruise | 4 | 0 | 0 | 0 |
| highrise | 4 | 0 | 0 | 6 |
| island | 4 | 0 | 0 | 7 |
| maze | 4 | 0 | 0 | 1 |
| metro | 4 | 0 | 0 | 6 |
| skyisle | 4 | 0 | 0 | 0 |
| wheat | 4 | 0 | 0 | 8 |

## 8. 只读学习线归档

- `reports/r696_study_city_holdout_mechanism.md`（34,176 B）：设计依据、官方条文、城区几何复算、锚点方案与平衡评审。
- `reports/r696_study_sources.json`（14,189 B）：逐条来源清单。

## 9. 隐私复扫与本地提交

- 提交前按 `_r693_work/privacy_scan_r693.py` 模板执行只读隐私与格式复扫（覆盖本轮改动/新增全部 7 个文件）：本机用户名路径/主机名/密钥样式 0 命中，`git diff --check` 通过，`final_packages` 两包实际 SHA256 与 `SHA256SUMS.txt`、`final_packages_update_r696.json` 一致；原始结果见 `_r696_work/logs/privacy_scan_r696.json`。
- 本地提交仅纳入本轮精确文件（`tool/coord2map.mjs`、`tool/lib/urban_supplies.mjs`、`tool/vscripts/city_gameplay.nut`、本报告、统计 JSON、学习线 2 文件）；工作区既有未跟踪 `reports/navgen_*.json` 等历史产物不入提交，不使用 `git add -A`，不 push。

## 10. 残留与后续

- 本轮无未解决阻塞项；city / highrise 双战役 6 图全部通过最终验收。
- 已披露边界：① 奖励主武器沿用 `weapon_autoshotgun` 与既有站 2 同款，属学习线给出的折中；② 次级 lump 差异（PHYSCOLLIDE / GAME_LUMP / PAKFILE 烘焙内容）不属于世界几何变化，正式包 VPK 中这 3 项随新烘焙自然更新；③ 抬升后信标在抬头帧呈较大绿色光球，水平视角不影响视野，若后续希望更“灯塔化”可再迭代外观；④ 后续按 `QUEUE.md` 继续推进 metro 等战役精修。
