# R700 其余五族守点机关 ambient_generic 同源音效缺陷修复（21 图 / 7 套战役）

- 日期：2026-12-31
- 范围：city / highrise / island / wheat / metro / cruise / skyisle 共 7 套战役 21 图（只改生成器里各图 `<族>_mech_alarm` / `<族>_mech_bell` 两个 ambient_generic 实体键值；不改 VScript、不改世界几何、不改碰撞、不重生成 NAV；bridge 与 maze 不动）
- 只读学习线归档：[`r700_study_holdout_audio_fix.md`](r700_study_holdout_audio_fix.md)、[`r700_study_sources.json`](r700_study_sources.json)
- 统计快照：[`r700_holdout_audio_fix_stats.json`](r700_holdout_audio_fix_stats.json)

## 1. 结论

按 R699 学习线源码级发现（本地 `ambientgeneric.h/.cpp`：`spawnflags=0` 会让 `ambient_generic` 开图即自动循环且 `m_fActive=true`，`InputPlaySound` 的 `if(!m_fActive)` 守卫使 `PlaySound` 失效；`health` 才是音量 0~10；`volume` 键无效），本轮把其余五族 7 套战役共 21 图守点机关统一修为 `spawnflags="48"`（16 START_SILENT | 32 NOT_LOOPING 单次不循环、可重复触发）、删无效 `volume`、按样本 RMS 校准 `health`，并换用各战役主题专属单次音效（10 个 wav 两两不同，且与 bridge 的 `klaxon1.wav`/`hydraulic_1.wav` 及旧 `alarm1.wav`/`timer_bell.wav` 均不重复）。
21 图全量冷生成+重编：city/highrise 6 图游戏内 buildcubemaps 烘焙 6/6 OK；其余 15 图复用同图基线完整 PAKFILE（non-PAKFILE lump 逐项不变）；NAV 21/21 `REUSE_NAV` 仅对齐头 `bspSize`；静态审计 21/21 all_ok；重打七套 VPK 均为条目集合不变、仅替换 6 件 BSP/NAV、其余条目逐字节一致、CRC 全过；最终 VPK console 复测 **21/21 PASS**；`final_packages` 七套正式包、`SHA256SUMS.txt`、`README.md` 已更新（九包 9/9 SHA PASS）。

## 2. 来源、学习线与主代理裁定

- **用户要求**：自动巡航持续推进、质量优先、先学后做、每轮至少 1 条只读学习线、代码带中文注释、本地提交不 push、技术问题主代理直接裁定、不中途请示。
- **只读学习线 `o_000fuOX9Uks`**（成果归档见上）：交付 `study.md`（55,932 B）与 `sources.json`（17,515 B）：
  - 核对五族守点实体现状均为 `message=ambient/alarms/alarm1.wav`/`level/timer_bell.wav`、`health=4/3`、`spawnflags="0"`、`volume="0.8"`；五族 VScript 在 ACTIVE/DONE 处均已写好 `PlaySound`（skyisle 同一 `sky_mech_alarm` 在三枚信标各触发一次、完成触发 bell），无需改脚本；
  - 复核源码语义：非循环声音 `ToggleSound` 不置 `m_fActive=true`，因此 `spawnflags=48` 下每次 `PlaySound` 都能单播（含 skyisle 三次与 RESET 后重进）；
  - 实测候选 wav 的时长/抽样率/RMS/8 段包络并核对 VPK 内 soundscript 官方语义，给出每族 alarm/bell 推荐与 RMS 校准 health。
- **主代理裁定（质量优先）**：完整采纳学习线主推表（10 个 wav + health/radius 数值）；本轮只修音效、不改五族信标配色（配色另行立项）；不改 VScript（脚本 SHA 与 R699 相同、VPK 外层脚本条目逐字节不变）；metro 电梯铃/门禁提示等非守点 `ambient_generic` 不在本轮范围；用「全量冷生成→烘焙/PAK 注入→NAV 复用→重打包→静态审计→console 21 图复测」全链路落地，不做只改 VScript 或手改 BSP 的半套方案。

## 3. 音效选型（五族 10 件，全部 spawnflags=48 / pitch=100 / 无 volume）

| 族（战役） | 实体 | message（相对 left4dead2\sound\） | health | radius | spawnflags / pitch / volume | wav 字节 / SHA256 前 12 |
|---|---|---|---:|---:|---|---|
| city | `city_mech_alarm` | `ambient/alarms/perimeter_alarm.wav` | 5 | 1000 | 48 / 100 / 无 | 197,764 / `25818088c7d1` |
| city | `city_mech_bell` | `ambient/atmosphere/arena_lights_on_01.wav` | 4 | 800 | 48 / 100 / 无 | 406,508 / `49c7fc0d75ac` |
| highrise | `city_mech_alarm` | `ambient/alarms/perimeter_alarm.wav` | 5 | 1000 | 48 / 100 / 无 | 197,764 / `25818088c7d1` |
| highrise | `city_mech_bell` | `ambient/atmosphere/arena_lights_on_01.wav` | 4 | 800 | 48 / 100 / 无 | 406,508 / `49c7fc0d75ac` |
| island | `outdoor_mech_alarm` | `level/countdown.wav` | 6 | 1200 | 48 / 100 / 无 | 265,858 / `5bc9fdbe75a9` |
| island | `outdoor_mech_bell` | `ambient/machines/floodgate_stop1.wav` | 3 | 1000 | 48 / 100 / 无 | 148,112 / `ec26bbde526d` |
| wheat | `outdoor_mech_alarm` | `level/countdown.wav` | 6 | 1200 | 48 / 100 / 无 | 265,858 / `5bc9fdbe75a9` |
| wheat | `outdoor_mech_bell` | `ambient/machines/floodgate_stop1.wav` | 3 | 1000 | 48 / 100 / 无 | 148,112 / `ec26bbde526d` |
| metro | `metro_mech_alarm` | `ambient/energy/zap1.wav` | 3 | 900 | 48 / 100 / 无 | 29,622 / `71a3ab01c445` |
| metro | `metro_mech_bell` | `level/generator_stop.wav` | 4 | 700 | 48 / 100 / 无 | 238,368 / `9d2de845bd58` |
| cruise | `cruise_mech_alarm` | `vehicles/boat/boat_horn_1.wav` | 2 | 900 | 48 / 100 / 无 | 159,504 / `5a8f085019f5` |
| cruise | `cruise_mech_bell` | `doors/sugarcane_lift_gate_open_01.wav` | 4 | 700 | 48 / 100 / 无 | 720,764 / `342b4e1692d7` |
| skyisle | `sky_mech_alarm` | `level/bell_normal.wav` | 7 | 1100 | 48 / 100 / 无 | 293,342 / `20b94003bfa8` |
| skyisle | `sky_mech_bell` | `level/bell_impact.wav` | 6 | 900 | 48 / 100 / 无 | 293,342 / `59491454e9ba` |

- 选型语义（学习线 §4）：city/highrise=城市周界警报 + 信号塔灯通电（官方 `c5m2.Security_alarm` / `c2m5.stage_light_on` 同源）；island/wheat=三声倒计时提示 + 潮闸/水田闸落位（`WAM.CountDown` / `floodgate_stop`）；metro=合闸电弧 + 应急发电机停机（`ambient.electrical_zap_1` / `scavenge.generator_turnoff`，对应脚本「Power restored! Emergency cache unlocked.」）；cruise=船笛 + 升降货闸开启（`Boat.Horn` / `Doors.ConstructionLift.Open`）；skyisle=神殿钟击 + 撞钟收束（`Strongman.Bell` / `Strongman.BellImpact`）。
- `health` 按学习线实测 RMS 反算：新候选 RMS × health/10 ≈ 旧口径有效响度（旧 `alarm1@4`≈0.118、`timer_bell@3`≈0.035），避免 `floodgate_stop1@5`、`boat_horn_1@5` 等过响 3~6 dB。

## 4. 源码改动（5 个生成器文件，全中文注释）

- `repo/tool/lib/urban_supplies.mjs`：`city_mech_alarm`→`ambient/alarms/perimeter_alarm.wav`（health=5 radius=1000 spawnflags=48）、`city_mech_bell`→`ambient/atmosphere/arena_lights_on_01.wav`（health=4 radius=800 spawnflags=48）；city 与 highrise 同源共用。
- `repo/tool/lib/outdoor_supplies.mjs`：`outdoor_mech_alarm`→`level/countdown.wav`（health=6 radius=1200）、`outdoor_mech_bell`→`ambient/machines/floodgate_stop1.wav`（health=3 radius=1000）；island 与 wheat 同源共用。
- `repo/tool/lib/metro.mjs`：`metro_mech_alarm`→`ambient/energy/zap1.wav`（health=3 radius=900）、`metro_mech_bell`→`level/generator_stop.wav`（health=4 radius=700）。
- `repo/tool/gen_cruise.mjs`：`cruise_mech_alarm`→`vehicles/boat/boat_horn_1.wav`（health=2 radius=900）、`cruise_mech_bell`→`doors/sugarcane_lift_gate_open_01.wav`（health=4 radius=700）。
- `repo/tool/gen_skyisle.mjs`：`sky_mech_alarm`→`level/bell_normal.wav`（health=7 radius=1100）、`sky_mech_bell`→`level/bell_impact.wav`（health=6 radius=900）。
- 五文件均删除 `volume: "0.8"`，`spawnflags` 统一改 `"48"`；`node --check` 全过；VScript 未改。

## 5. 构建、烘焙、PAK 注入与 NAV 复用（21 图）

- 冷生成+编译 `build_type_campaign.ps1`：`build_r700_all.exit` = `ALL_OK`（七套逐套 exit 0）；编译后 BSP 大小与最终大小见 §6 表。
- **city/highrise 6 图烘焙**（`bake_r700.py`，逐图串行、每时刻仅 1 个游戏实例、先预检 console 无报错才发 F7/F5/F6 键控）：
- `city_c1`：预烘焙 46,809,348 B → 烘焙后 66,652,632 B，sample16=True、F7=True、体积增长=True、耗时 54.5 s、ok=True
- `city_c2`：预烘焙 43,201,816 B → 烘焙后 63,045,368 B，sample16=True、F7=True、体积增长=True、耗时 51.9 s、ok=True
- `city_c3`：预烘焙 35,190,164 B → 烘焙后 55,033,788 B，sample16=True、F7=True、体积增长=True、耗时 51.4 s、ok=True
- `highrise_c1`：预烘焙 46,811,676 B → 烘焙后 66,654,968 B，sample16=True、F7=True、体积增长=True、耗时 52.4 s、ok=True
- `highrise_c2`：预烘焙 43,204,132 B → 烘焙后 63,047,692 B，sample16=True、F7=True、体积增长=True、耗时 51.4 s、ok=True
- `highrise_c3`：预烘焙 35,192,392 B → 烘焙后 55,036,024 B，sample16=True、F7=True、体积增长=True、耗时 51.9 s、ok=True
- **island/wheat/metro/cruise/skyisle 15 图 PAK 注入**（`inject_pak_r700.py`）：新编译 BSP 的 PAKFILE 替换为同图基线完整 PAKFILE（含 DCT/cubemap，cruise 基线无 DCT 按实保留），`all_ok=true` 15/15；保存前后除 PAKFILE 外 63 个 lump 逐字节不变；新 PAK 资产清单与基线一致；ENTITIES 与基线对比仅守点 alarm/bell 两实体块不同。metro 三图新编译默认 cubemap（`materials/maps/metro_c*/*.hdr.vtf`）与基线烘焙版内容不同，脚本记录为 `cubemap_asset_diffs` 不判错（整块用基线 PAKFILE 即基线 cubemap），其余资产字节与基线一致。
- **NAV 复用**（`run_nav_reuse_r700.py`）：21/21 `VERDICT=REUSE_NAV`、白名单 21 个几何 lump 差异 0、NAV 相关实体差异 0；island 三图沿用 R697 口径带 `--ignore-disp-nondet` 豁免 VBSP 位移派生等长非确定性 lump 26/28（DISPINFO/PHYSDISP，实际顶点仍由 lump 33 校验；`disp_nondet_ignored=true`），其余 18 图无此豁免也 0 几何差异；`r512` 仅改 NAV 头 offset12 `bspSize`，长度不变、除 offset 12..15 外逐字节一致。

| 地图 | BSP 字节 | NAV 字节（bspSize 旧→新） | 处理路径 | 实体差异（基→新） | 静态 | 打包 | console |
|---|---:|---|---|---|---|---|---|
| city_c1 | 66,652,632 | 16,239,841（66,652,584→66,652,632） | buildcubemaps 烘焙 | city_mech_alarm/city_mech_bell → city_mech_alarm/city_mech_bell | all_ok | ok | PASS |
| city_c2 | 63,045,368 | 30,892,000（63,045,324→63,045,368） | buildcubemaps 烘焙 | city_mech_alarm/city_mech_bell → city_mech_alarm/city_mech_bell | all_ok | ok | PASS |
| city_c3 | 55,033,788 | 20,000,448（55,033,740→55,033,788） | buildcubemaps 烘焙 | city_mech_alarm/city_mech_bell → city_mech_alarm/city_mech_bell | all_ok | ok | PASS |
| highrise_c1 | 66,654,968 | 16,239,831（66,654,920→66,654,968） | buildcubemaps 烘焙 | city_mech_alarm/city_mech_bell → city_mech_alarm/city_mech_bell | all_ok | ok | PASS |
| highrise_c2 | 63,047,692 | 30,891,990（63,047,648→63,047,692） | buildcubemaps 烘焙 | city_mech_alarm/city_mech_bell → city_mech_alarm/city_mech_bell | all_ok | ok | PASS |
| highrise_c3 | 55,036,024 | 20,000,473（55,035,976→55,036,024） | buildcubemaps 烘焙 | city_mech_alarm/city_mech_bell → city_mech_alarm/city_mech_bell | all_ok | ok | PASS |
| island_c1 | 24,090,089 | 5,552,208（24,090,134→24,090,089） | 基线 PAKFILE 注入 | outdoor_mech_alarm/outdoor_mech_bell → outdoor_mech_alarm/outdoor_mech_bell | all_ok | ok | PASS |
| island_c2 | 24,713,200 | 7,645,483（24,713,231→24,713,200） | 基线 PAKFILE 注入 | outdoor_mech_alarm/outdoor_mech_bell → outdoor_mech_alarm/outdoor_mech_bell | all_ok | ok | PASS |
| island_c3 | 23,094,898 | 7,590,180（23,094,938→23,094,898） | 基线 PAKFILE 注入 | outdoor_mech_alarm/outdoor_mech_bell → outdoor_mech_alarm/outdoor_mech_bell | all_ok | ok | PASS |
| wheat_c1 | 23,925,624 | 3,363,528（23,925,653→23,925,624） | 基线 PAKFILE 注入 | outdoor_mech_alarm/outdoor_mech_bell → outdoor_mech_alarm/outdoor_mech_bell | all_ok | ok | PASS |
| wheat_c2 | 42,092,764 | 4,864,964（42,092,796→42,092,764） | 基线 PAKFILE 注入 | outdoor_mech_alarm/outdoor_mech_bell → outdoor_mech_alarm/outdoor_mech_bell | all_ok | ok | PASS |
| wheat_c3 | 24,365,079 | 4,277,424（24,365,113→24,365,079） | 基线 PAKFILE 注入 | outdoor_mech_alarm/outdoor_mech_bell → outdoor_mech_alarm/outdoor_mech_bell | all_ok | ok | PASS |
| metro_c1 | 16,618,478 | 1,419,664（16,618,504→16,618,478） | 基线 PAKFILE 注入 | metro_mech_alarm/metro_mech_bell → metro_mech_alarm/metro_mech_bell | all_ok | ok | PASS |
| metro_c2 | 17,162,134 | 1,364,191（17,162,160→17,162,134） | 基线 PAKFILE 注入 | metro_mech_alarm/metro_mech_bell → metro_mech_alarm/metro_mech_bell | all_ok | ok | PASS |
| metro_c3 | 18,113,950 | 1,700,412（18,113,976→18,113,950） | 基线 PAKFILE 注入 | metro_mech_alarm/metro_mech_bell → metro_mech_alarm/metro_mech_bell | all_ok | ok | PASS |
| cruise_c1 | 10,512,457 | 918,374（10,512,464→10,512,457） | 基线 PAKFILE 注入 | cruise_mech_alarm/cruise_mech_bell → cruise_mech_alarm/cruise_mech_bell | all_ok | ok | PASS |
| cruise_c2 | 10,333,693 | 837,340（10,333,700→10,333,693） | 基线 PAKFILE 注入 | cruise_mech_alarm/cruise_mech_bell → cruise_mech_alarm/cruise_mech_bell | all_ok | ok | PASS |
| cruise_c3 | 10,209,289 | 624,620（10,209,296→10,209,289） | 基线 PAKFILE 注入 | cruise_mech_alarm/cruise_mech_bell → cruise_mech_alarm/cruise_mech_bell | all_ok | ok | PASS |
| skyisle_c1 | 5,275,797 | 2,786,928（5,275,828→5,275,797） | 基线 PAKFILE 注入 | sky_mech_alarm/sky_mech_bell → sky_mech_alarm/sky_mech_bell | all_ok | ok | PASS |
| skyisle_c2 | 5,467,576 | 2,786,968（5,467,607→5,467,576） | 基线 PAKFILE 注入 | sky_mech_alarm/sky_mech_bell → sky_mech_alarm/sky_mech_bell | all_ok | ok | PASS |
| skyisle_c3 | 5,145,841 | 2,821,679（5,145,872→5,145,841） | 基线 PAKFILE 注入 | sky_mech_alarm/sky_mech_bell → sky_mech_alarm/sky_mech_bell | all_ok | ok | PASS |

## 6. 静态审计（21/21 all_ok，`logs/audit_static_r700.json`）

- **实体块对比**：21 图 ENTITIES 与同图基线 BSP 逐实体块多集合对比，每图仅 `-2/+2`（旧 `*_mech_alarm`/`*_mech_bell` 两块被新块替换），其余实体（`zone/shake/cmd/beacon|seal/tpl/maker/script/reward_1..4`、vscripts、信标颜色等）完全一致；
- **新键值**：`<族>_mech_alarm`/`<族>_mech_bell` 为 `ambient_generic`，`message/health/radius/spawnflags=48/pitch=100` 逐项命中 §3 表，`volume` 键不存在；全实体扫描无旧 `ambient/alarms/alarm1.wav`、`level/timer_bell.wav`；全部 `*_mech_*` 守点机关实体无 `spawnflags=0`。另有非守点环境音登记备查：metro 三图各有 `metro_tunnel_amb_1..3` 共 3 个 `ambient_generic`（`ambient/Ambience/crucial_UnderGroundRumbleTone_loop.wav`，循环底噪）沿用旧写法 `spawnflags=0` 未改，不在本轮范围；
- **wav 实测**：§3 表 10 个 wav 在本机真实游戏 `left4dead2\sound\` 松散目录存在并逐个核字节数与 SHA256；
- **DCT/PAK/NAV**：city/highrise 烘焙 BSP 与 island/wheat/metro/skyisle 注入 BSP 的 pakfile 均含 `stringtable_dictionary.dct` 且 zip 完整（cruise 基线无 DCT 保持无）；所有 NAV 头 `bspSize` 与最终 BSP 长度一致；
- **VPK 条目**：21 图候选 VPK 内 `maps/<map>.bsp|nav` 与 out 产物逐字节一致，各包 VPK 总条目数与基线一致。

## 7. 重打 VPK 与 console 21 图复测

- `repack_campaigns_r700.mjs`（以 `baseline_final` 当前正式包为基，`vpk.exe` 重打，逐包审计）：7/7 `ok=true`，条目集合（规范化名称）完全保留、无新增无丢失，仅替换 3 BSP + 3 NAV 六件，其余条目逐字节一致，全部条目 CRC 通过：

| 战役 | 旧正式包字节 / 条目 | 新正式包字节 / 条目 / SHA256 | 替换条目 | 未变条目 |
|---|---:|---|---|---:|
| city | 475,724,017 / 151 | 475,724,157 / 151 / `ea624594cef4180d54b0cb87b2bfc4db2b787352c682da4643f74a05337b9f81` | 6（3 BSP+3 NAV） | 145 |
| highrise | 475,730,986 / 151 | 475,731,126 / 151 / `79b4ba03b20c6327e311f656b9aa562436a6da16b42252b7798f65f674214ab5` | 6（3 BSP+3 NAV） | 145 |
| island | 232,530,429 / 66 | 232,530,313 / 66 / `ad0e37a9d2a32c19bdf205b0340ec2e7847f902c941cb9608ae2f79c16219121` | 6（3 BSP+3 NAV） | 60 |
| wheat | 203,382,399 / 75 | 203,382,304 / 75 / `86abe253913df85fc864b1c62660c24202f59da52869005f7fa86346d626549b` | 6（3 BSP+3 NAV） | 69 |
| metro | 116,191,517 / 92 | 116,191,439 / 92 / `b28b21a3240e1421ddf7cfcb32974a92341df4a2a52f7bd31218cf8f067443de` | 6（3 BSP+3 NAV） | 86 |
| cruise | 41,849,088 / 38 | 41,849,067 / 38 / `3fc9d7291f4963f3e6f2867a87d0e4d670f5b906e3baca0c5066f1e13241e5c6` | 6（3 BSP+3 NAV） | 32 |
| skyisle | 27,801,688 / 28 | 27,801,595 / 28 / `b748c2ae720842df6affaa55961651d45e529231325ad2fa405fe606b293d438` | 6（3 BSP+3 NAV） | 22 |

- `run_console_retest_r700.py`（临时保管 13 个正式 addons、逐套仅装本轮候选 VPK，依次 `+map … coop`）：**21/21 PASS**，`load_ok/precheck_ok/postcheck_ok` 全真、`Missing Hiding Spot=0`、`Corrupt navigation=0`、`console_bad_final` 合计 0 条、每图 1280×720 截图成功、`addons_held=13` / `addons_restored=13`、`residual_process=[]`；单图耗时范围 32.0–39.6 s。

## 8. 正式包更新

- `update_final_packages_r700.py`：七套候选 VPK 复制到 `final_packages/`（复制前后逐字节/SHA 校验；旧文件必须是 R699 时的基线或已是本轮新包）；`SHA256SUMS.txt` 七行更新；九包 9/9 SHA PASS；`README.md` 标题改「2026-12-31 R700 后」、追加 R700 叙述段、七行表格改 R700（bridge 行保持 R699、maze 行保持 R695）。

## 9. 边界与未确认

- **未做人工听音**：10 个 wav 的实机听感、`spawnflags=48` 实机「开图静默、进区单响、守满单响、RESET 后再响」及 health 实际响度未自动验证（与 R699 同口径，依据为源码语义 + 静态实体键值断言 + 官方 soundscript 语义；学习线 U1–U4 仍未确认）；报告建议人工听音清单：开图 10 s 内不应有持续警铃/钟声、进区响 alarm 一次、守满响 bell 一次且自然播完、离区 RESET 重进可再响、skyisle 三印各响一次钟。
- **运行时回归为 console 加载级 21/21**：证明最终 VPK 可加载、脚本/NAV 无报错，不是整关走图或机关链探针；VScript 本轮未改、基线机关链已由 R696/R697/R661/R656 实机验证，本轮不重跑各族机关探针。
- **未改项**：五族 `env_sprite` 信标配色（city/outdoor/metro/cruise 与 city 旧口径相同、skyisle 四色方案）不在 R700 范围；metro 电梯铃/门禁提示等非守点 `ambient_generic` 旧写法未改；`volume` 键删除后旧代码若有人再写该键仍无效（源码事实）。
- 学习线 U5–U9：NetProps 读 `m_spawnflags` 不可靠（未用作判据）；cruise/skyisle 无 gen.stats 侧车（本轮不改侧车）；21/21 REUSE_NAV 已实测证实。
- **执行过程如实披露**：① 静态审计脚本初版把「全图无 `spawnflags=0` ambient_generic」写成全局硬断言，metro 三图的非守点隧道底噪 `metro_tunnel_amb_1..3`（`crucial_UnderGroundRumbleTone_loop.wav`，常开循环，本就不在本轮改造范围）触发误报，随后把断言收窄为本轮修复对象 `*_mech_*` 守点机关，非守点项登记在 `other_spawnflags0_ambient` 字段备查；② island 三图 NAV 判定初版未带 R697 的 `--ignore-disp-nondet` 导致 lump 26/28 派生位移误报，补上同口径豁免后 21/21 `REUSE_NAV`；③ console 复测脚本启动进程仍带 bridge 单套的 `len(results)==3` 旧汇总条件，21 图逐项实测全过后 JSON 的 `all_pass` 被误写 False，另由 `fix_console_summary_r700.py` 按同一逐图判据复算重写 `all_pass=true`（保留 `all_pass_before_fix=false` 与 `per_map_pass`，逐图原始字段未改）。

## 10. 产物清单

- 源码：`repo/tool/lib/urban_supplies.mjs`、`repo/tool/lib/outdoor_supplies.mjs`、`repo/tool/lib/metro.mjs`、`repo/tool/gen_cruise.mjs`、`repo/tool/gen_skyisle.mjs`
- 报告与学习：`repo/reports/r700_holdout_audio_fix.md`、`repo/reports/r700_holdout_audio_fix_stats.json`、`repo/reports/r700_study_holdout_audio_fix.md`、`repo/reports/r700_study_sources.json`
- 工作与证据：`D:\L4D2_Work\_r700_work\`（`logs/`、`shots/console_r700/`、`out_r700/`、`baseline_bsp/`、`baseline_nav/`、`baseline_final/`、`run_build_r700.ps1`、`bake_r700.py`、`inject_pak_r700.py`、`run_nav_reuse_r700.py`、`repack_campaigns_r700.mjs`、`audit_r700_static.py`、`run_console_retest_r700.py`、`update_final_packages_r700.py`）
- 正式包：`D:\L4D2_Work\final_packages\{city,highrise,island,wheat,metro,cruise,skyisle}_campaign.vpk`、`SHA256SUMS.txt`、`README.md` 已更新

## 11. 信心指数

- 综合 **9.0/10**（21 图重建/烘焙/注入/NAV/静态/重打包/console/正式包全链有落盘证据；扣分项：音效听感与 `spawnflags=48` 实机出声未验证、运行时回归为 console 加载级非机关链探针）。
