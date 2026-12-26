# R631 Q6 收口报告：city 三图各 216 张正式实拍、全量 gate/probe 与最终六套 VPK

- 日期：2026-12-26
- 范围：自动巡航队列 **Q6（city / metro 阶段总回归与交付汇总）**
- 结论：**Q6 验收 5 项全部达成，Q6 → DONE**。city c1/c2/c3 各 **216/216** 正式实拍（key216_final，未用 key54 冒充）；三图全量正式 gate 均 **100/100**、probe 均 **16/16 PASS**；最终六套 R631 战役 VPK 重打并 **6/6 ALL_MATCH=True / warnings_clean=True**；正式报告、18 张成品拼板、统计 JSON 已落盘；本地 commit 并按用户 2026-12-26 “允许上传到 GitHub 上，不再限制你”最新授权 push（推送前隐私复扫 clean；提交哈希与 push 结果见本轮 STATE/QUEUE 交接记录）。
- 唯一数据源：`reports/r631_q6_city_final_stats.json`（由 `_r631_work/collect_r631_stats.py` 从真实成品与日志生成）。本报告所有数字均可在该 JSON 或其 `source` 指向的 gate/probe/pack JSON 中复核；诊断口径（拍摄 wrapper 的 `mean`/`p_any250`）与官方门禁口径（`shot.too_dark` / `shot.overexposed`）分开列明，阈值未做任何修改。

## 1. Q6 验收对账

| 验收判据 | 结果 | 证据 |
|---|---|---|
| ① city c1–c3 每图 216 张正式实拍 | **216 / 216 / 216** = 648 张 | `_r631_work/shots/city/city_cN/key216_final/`（各 216 PNG + `run_wide.json`） |
| ② 全量 gate / probe 重新出结果 | 三图 gate **100/100**（各 24 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO），probe **16/16 PASS** | `_r631_work/city/cN/final/{final_gate_city_cN.json,city_probe_r631.json,.md,drawings_r631.json}` |
| ③ 正式报告与成品实拍拼板 | 本报告 + stats JSON + **18 张**最终拼板（3 图 × D1–D6）；关键替换组均主代理 Read 目检 | `_r631_work/preview/city/city_cN/key216_final/sheet_D1..D6.jpg` |
| ④ 任务清单与队列收口 | Q6 → DONE；R618 继续 pending 挂账 | `D:\L4D2_Work\autopilot\{QUEUE.md,STATE.md}` |
| ⑤ commit 与 push | 仅精确 add 本轮 3 文件，不带既有未跟踪 r148 JSON；隐私复扫后按授权 push | 见本轮 STATE/QUEUE 交接记录与 `git log` |

## 2. city 三图最终 216 实拍与官方门禁

正式拍摄分辨率 `2560×1440`（与 R626 key54 同主屏物理口径）；计划为 36 站 × 6 向（前/左/后/右/上/下）= 216 相机，D1–D6 分组 1/9/8/6/6/6 站。c1 终版计划 `city_c1_plan36_v3.json`（已含 D5_03 统一 V6in）；c2/c3 终版 `city_c2_plan36_v4.json` / `city_c3_plan36_v4.json`（把修复后的机位/俯角写回，front 36 点、cams 216，check 保持 pass=True、dup_points=False、wall_ok=True、nav_ok=True；c2/c3 三维最小站距 257.4 / 287.5u）。

| 指标（来源 `final_gate_city_cN.json`） | c1 | c2 | c3 |
|---|---:|---:|---:|
| 门禁总分 / 项数 | **100 / 100** | **100 / 100** | **100 / 100** |
| 判定分布 | 24 PASS / 0 NOT_MET / 0 UNKNOWN / 0 MISMATCH / 1 INFO | 同左 | 同左 |
| 官方 `shot.too_dark(mean>=40)` | **PASS**，暗片 0/216，最暗 mean **42.16** | **PASS**，暗片 0/216，最暗 mean **40.82** | **PASS**，暗片 0/216，最暗 mean **40.54** |
| 官方 `shot.overexposed<=0.25` | **PASS**，worst **0.88%** | **PASS**，worst **1.96%** | **PASS**，worst **2.12%** |
| 官方整组曝光均值 | 87.17 | 80.41 | 83.27 |
| 图纸探针 | 25/25 | 25/25 | 25/25 |
| 城市 probe (`city_probe_r631.json`) | **16/16 PASS**（checks_fail=0） | **16/16 PASS** | **16/16 PASS** |
| NAV 独立统计（`nav_stats.json`） | areas 6388 / comps 1 / main_ratio 1.0 / outside_main 0 | areas 8531 / comps 1 / main_ratio 1.0 / outside_main 0 | areas 6761 / comps 1 / main_ratio 1.0 / outside_main 0 |
| 计划检查 | pass=True / dup_points=False / wall_ok / nav_ok | 同左（min_sep 257.4u D3_04–D6_01） | 同左（min_sep 287.5u D3_04–D3_06） |

唯一 INFO 为既有 `facade_coverage` 降级信息，不计失败；无 NOT_MET、无 UNKNOWN、无 MISMATCH。正式 gate 的实拍统计由 `gate.ps1 -Shots key216_final` 直接读 216 PNG 计算；`key216_final/run_wide.json` 的官方阈值复算与正式 gate 同向（两者像素统计实现不同，最暗值略差，以正式 gate 为权威并同时披露 wrapper 诊断值）。

### 2.1 wrapper 诊断口径（`run_wide.json`，阈值 mean≥40 且 p_any250≤0.25）

| 指标 | c1 final | c2 final | c3 final |
|---|---:|---:|---:|
| 帧数 / 官方阈值通过 | 216 / 216 | 216 / 216 | 216 / 216 |
| 诊断 mean_min – mean_max | 42.0 – 168.7 | 40.3 – 156.6 | 40.7 – 156.5 |
| 诊断 too_dark(<40) / overexposed(>25%) | 0 / 0 | 0 / 0 | 0 / 0 |
| 各维 mean 最低值 D1/D2/D3/D4/D5/D6 | 64.1/42.3/51.0/56.9/43.1/42.0 | 66.3/40.3/48.7/48.1/43.0/40.6 | 71.4/41.3/40.7/42.1/43.1/51.1 |

## 3. 本轮机位/曝光修复记录（主代理按质量优先直接裁定）

### 3.1 c1：D5_03 统一 V6in（6 张重拍 + 210 张沿用）

- 问题：v2 机位 D5_03 后视 mean 39.8 < 40 且大片空暗天空。主代理裁定三城 D5_03 统一 V6in：`origin [-1600,700,3483]`、`fov 95`、`pitch 34`、`yaw 335`。
- c1 修复探针/正式 6 张均值 69.4 / 56.9 / 58.8 / 71.6 / 58.1 / 68.8（前/左/后/右/上/下）全 ≥40；`merge_c1_final.py` 合成 `key216_final` = 原 `key216_v2` 210 张 + 修复 6 张；旧 216 保留在 `key216_v2` 作证据。
- c1 成品 `sheet_D5.jpg` 已 Read 目检：D5_03 六向均为城市楼群/屋顶/街景，无空洞；其余 D5 站正常。c1 其余 5 组拼板与 v2 目检帧同源（仅 D5 替换）。

### 3.2 c2：D2_08 迁东侧 E2、D4_04 迁南侧 S1（12 张正式修复）＋ D2_09_f 保留披露

- 问题（v3 key216 官方阈值复核）：`D4_04_左` mean 158.5 且 p_any250=31.5% 过曝（满幅近距橙砖墙）；`D2_08_左` mean 32.5、`D2_08_前` mean 35.8 偏暗（暗店面/暗楼体）。
- 第一轮 36 张探针（`probe_fix36`）：D2A 数值过但右视整幅白墙视觉拒绝；D2B 三向 <40；D2C 前后灰墙板偏空；D4A 数值过但左视仍满幅高亮砖墙；D4B/C 过曝更重。
- 第二轮 36 张探针（`probe_fix36b`）+ 2 张上向补探针（`probe_fix2`）：主代理 Read 拼板后裁定：
  - **D2_08 → E2**：`origin [4125,1988,582]`，`yaw 92.2`，横向前/左/后/右 `pitch 6`、`fov 75`；**上向 `pitch -18`**（-40 时为空暗天空 mean 43.1；-18 时 mean 56.7，画面为广场/玻璃雨棚/树/亮灯砖亭/夕阳街道）。正式 6 张：mean 77.0 / 56.7 / 53.4 / 74.9 / 56.8 / 90.2（上向正式帧 56.8，探针 56.7），全过，无白墙大片占幅。
  - **D4_04 → S1**：`origin [3212,3500,618]`，`yaw 289.1`，横向 `pitch 4`、`fov 75`。正式 6 张：mean 90.3 / 100.3 / 63.6 / 74.4 / 50.7 / 101.3，全过，p_any250 均 ≤25%；左视砖块从“贴脸满墙”变为广场中景砖亭（诊断 p_any250 最高约 11.9%），前/后/右为街道楼群与车流，上向为天际线塔楼。
- **D2_09_前保留披露**：v3 帧诊断 mean 40.3、官方 gate mean 40.82、p250≤0.25，已过官方门槛；画面为露台地砖+灰暗天空/云缝，观感偏弱但无黑洞/白墙/穿模。追加俯角探针 p14=40.7、p18=42.1 目检更偏地砖、构图未改善（18 俯角下仍接近满幅暗地砖+灰天），按“不牺牲画面、不无限加探针”原则保留现机位并如实列为三城 216 最弱一帧。D2_09 其余向（城市天际线/夕阳露台/暗色纪念碑）均正常。
- 合并：`merge_final_c23.py` 把 `r631c2fix12` 12 张硬链接并入 `key216_final`（更名 `r631c2final_city_c2_shot_*`），替换 12 条 shot 元数据；被替换的 12 张旧 v3 PNG 移入同图 `superseded_v3/` 存档（未删），最终目录恰为 216 PNG。`sheet_D2.jpg`、`sheet_D4.jpg` 主代理 Read 终检通过。

### 3.3 c3：7 帧 <40 全部修复（27 张正式修复）

- 问题（v3 官方阈值复核 mean<40）：D2_04_u 33.1、D2_02_u 36.0、D2_07_l 37.2、D2_03_u 37.4、D2_05_l 39.0、D2_08_l 39.0、D2_05_b 39.9；另 D2_06_l 40.3 观感偏弱。原因是 D2 站沿西/北街道朝外/朝上拍到夜空。
- 30 张探针（`probe_fix30`）+ 6 张补探针（`probe_fix6`）后主代理 Read 拼板裁定：
  - **D2_05 / D2_07 / D2_08 / D2_06**：水平四向 `base_pitch 6 → 14`（上向保持 -40、下向 65），整站 4×6=24 张正式重拍。D2_05 前/左/后/右/上 mean 71.6 / 43.9 / 42.7 / … / 41.7；D2_07 左 41.3；D2_08 左 44.8；D2_06 左 50.7，全部 ≥40；目检恢复地砖/花箱/暗楼边，不再是整幅暗空墙。
  - **D2_02 上向 → -18**：探针 56.6、正式重拍 56.7，画面霓虹塔楼+树冠+楼体。
  - **D2_03 上向 → -18**：mean 52.6，树冠枝条+霓虹楼体+天空。
  - **D2_04 上向 → -5**：原 -40/-28/-18 均 <40（夜空+黑塔剪影）；补探针 -10=41.2、-5=45.0、yaw+180/-18=51.5（纯天空渐变，视觉拒绝）。选 **-5**：棕榈/花箱前景+两侧裙房/亮窗+广场车道，构图成立且 mean 45.0。
- 合并：`r631c3fix27` 27 张硬链接并入 `key216_final`（更名 `r631c3final_city_c3_shot_*`），被替换 27 张旧 v3 PNG 移入 `superseded_v3/` 存档；最终 216 PNG。`sheet_D2.jpg` 主代理 Read 终检通过，D2 全 54 格无 <40 帧；最终诊断最低为 D3 组 D3_01_前 40.7（未动，官方 gate 该帧对应 40.54 PASS）。

## 4. 成品拼板与目检记录

- 最终拼板 18 张：`_r631_work/preview/city/city_c{1,2,3}/key216_final/sheet_D1..D6.jpg`（3 图 × 6 维，由 `make_preview_r631.py` 读取各自 `key216_final/run_wide.json` 生成）。
- 主代理 Read 终版：c1 `sheet_D5`；c2 `sheet_D2`、`sheet_D4`；c3 `sheet_D2`。另 Read 探针拼板：`preview_c3_fix30.jpg`、`preview_c3_fix6.jpg`、`preview_c2_fix36b.jpg`、`pv_c2_fix2.jpg`、`pv_c2_fix2b.jpg`、`preview_c2_D2_09.jpg`、`preview_c2_fix36.jpg`、`preview_d5fix*.jpg` 等。
- 其余最终拼板对应帧与本轮已目检的 v3/早期轮次帧相同（c1 仅 D5 替换、c2 仅 D2_08/D4_04 替换、c3 仅 D2 站替换），沿用既有目检记录；未声称 18 张终版全部逐张重读。

## 5. 正式资产指纹（来自 stats JSON，均本轮正式成品）

| 图 | VMF B / SHA256 前16 | 正式 BSP B / SHA256 | 正式 NAV B / SHA256 |
|---|---|---|---|
| city_c1 | 11,118,644 / `9C5E61F1C44BDB14` | 65,865,516 / `13530F81382CFF3A854305743FE7F9C0FF3C4F42CFD78EE009A48AE956304F3F` | 9,371,796 / `38ABE106BD995ADF199F1A4865A4CA0703F8C541C121F1B69DF467CD289ECC9A` |
| city_c2 | 10,460,565 / `1E9AE585B047E609` | 62,238,336 / `FC322CEA6CF62F02DCF0FF323201307E6D6DFD2A86ED14E50AAAA3DA4F64D9DE` | 17,581,327 / `5FB5C2DEC7C232644E0C0DD6CA716C130CD03AAAFD9CF7619F65D258B692B86E` |
| city_c3 | 12,327,311 / `0FECC856E0142002` | 54,328,448 / `B917F0FA04637B2C379E8123905A3847098AB9BCBF290D142FDCCBDBF403C1A5` | 11,155,126 / `1136A25BCF4033FE1EE0ADBE590D34C65546A843EB05E196F09C609B61144A0A` |

VMF 文件为 `_r626_work/city/cN/gen/city_cN.vmf`，BSP 同目录，NAV 为 `_r627_work/nav/city_cN.nav`；本轮 216 实拍/门禁均基于上述未改动的正式资产（各拍摄批次日志均输出 `FORMAL_BSP_UNCHANGED=True`）。完整 SHA256 见 `r631_q6_city_final_stats.json → city.*.files`。

## 6. 最终六套 R631 战役 VPK

打包器：`tool/r631_pack_final_campaigns.py`（全中文注释；自动校验 NAV 头 bsp_size、BSP/NAV 字节、条目清单与 SHA256、脚本源冲突/告警；输出 `_r631_pack/`）。打包摘要：`_r631_pack/six_pack_summary_r631.json`；各包验证 `verify_r631.json`。

| 战役 | VPK 字节 | 条目 | SHA256 | ALL_MATCH | warnings_clean | conflicts / resolved |
|---|---:|---:|---|---|---|---|
| island | 222,203,704 | 65 | `009CAF1AF096F817745F1EC666AD91E02C3991D81C7829C72D7EA89B184D643E` | True | True | 0 / 0 |
| wheat | 195,461,327 | 74 | `CF499F51DE042C138B769BCEC8941AF5F6E9C2AFCD57635832336F13F9EE0A13` | True | True | 0 / 0 |
| maze | 96,450,065 | 21 | `B41690EE157C6E302D1CA884B9FEB8662ECAACDB0095883B07CC9FEE241732A4` | True | True | 0 / 0 |
| metro | 109,220,468 | 83 | `6D245EE027989B1E978F0B976D41BF751E81CB291162FB4D97476AD2B298901B` | True | True | 0 / 2 |
| bridge | 48,765,302 | 23 | `A3DE50B08B18B8D9D504B0A533ACDEB33A5DEAAAECAC132AC3CC4F4927334570` | True | True | 0 / 0 |
| city | 441,592,678 | 146 | `F9EDCDC1D7EA7678594F1CA6A947194B0B6FC0E43EAABFF2A0685BEA93ABCEBC` | True | True | 0 / 2 |
| **合计** | **1,113,693,544** | **412** | — | **6/6** | **6/6** | 0 / 4 |

- 六包输出名：`island_r631_campaign.vpk` 等（`{type}_r631_campaign.vpk`）；元数据 addonName/版本号 631。
- metro 较 R628 旧包 105,927,781 B / 79 条增至 109,220,468 B / 83 条，反映 R629/R630 最终 metro 资产与脚本纳入；metro/city 的 2+2 条 `scripts/vscripts/urban_random.nut` 仅 SEED_HINT 差异，已规范化取 c1 规范版并由校验器确认（resolved_conflicts=2，conflicts=0）；其余四包字节与 R628 仅元数据长度级差异（各 −12 B），条目数不变。
- 各包 verify 输出均 `ALL_MATCH=True`、`warnings_clean=True`（逐条目/字节/脚本校验明细见 `_r631_pack/verify_r631.json`）；无编译/游戏残留进程。

## 7. 代码、清理与可复现入口

- 入库文件（本轮）：`reports/r631_q6_city_final.md`、`reports/r631_q6_city_final_stats.json`、`tool/r631_pack_final_campaigns.py`。
- 工作目录（repo 外证据，未入库）：`D:\L4D2_Work\_r631_work\{plans,shots\city\city_cN\key216_final,shots\city\city_cN\superseded_v3,preview\city\city_cN\key216_final,city\cN\final,logs}` 与 `D:\L4D2_Work\_r631_pack\{*_r631_campaign.vpk,verify_r631.json,six_pack_summary_r631.json}`。
- 修补/合并/归档脚本均带中文注释：`make_plan_v4.py`、`merge_final_c23.py`、`archive_superseded_pngs.py`、`patch_c1_gate_summary.py`、`collect_r631_stats.py`、`r631_pack_final_campaigns.py`。
- 旧失败/被替换帧未永久删除：c1 原 216 保留 `key216_v2`；c2/c3 被替换帧移入 `superseded_v3/`；探针目录全部保留。
- 常规清理：无 left4dead2/vbsp/vvis/vrad 残留进程；未改门禁/探针阈值；未修改正式 BSP/NAV，本轮仅机位与拍摄计划修正。

## 8. 遗留与后续

- 本报告仅关闭 **Q6**；R618（田类改造/海岛灯塔）保持 pending 挂账，不自动关闭。
- 已知质量债（如实披露，不阻塞 Q6 官方验收）：c2 `D2_09_前` 区域 216 中最弱（官方 mean 40.82，露台+灰天）；c3 D2 站多项朝外/朝上画面偏“地平线+地面/暗天”但全部过官方阈值且无空洞；metro c2/c3 真锁钥未单独逐键实机仍沿用 R629/R630 披露。