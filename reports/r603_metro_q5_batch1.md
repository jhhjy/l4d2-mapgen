# R603-Q5 批次 1：metro 技术债（M24/M28/M29）+ M15 三图亮度收口报告

- 日期：2026-12-22（本机 Windows，LAPTOP-U7V51QTV；环境 `client:582478:3446342790182602`）
- 范围：Q5 中可量化的 metro 子项——M29 CLI 参数补齐、M24 cycle rank 探针、M28 func_brush 围挡复核、M15 三图实拍亮度 105–135 收口
- 结论：**metro c1/c2/c3 完成新版生成 → 编译 → NAV 复用校验 → 36 机位实拍 → 24 项门禁 + Q5 探针；三图 `QUALITY_SCORE=100/100`，组均亮度 109.78 / 110.12 / 106.83（全部落入 checklist M15 的 105–135），过曝 worst 18.42% / 11.33% / 19.15%（≤25%），暗片 0/36，Q5 探针 10/10 PASS。**
- 本报告同时**正式更正 Q4 报告中的两处误述**（M24 未算 cycle rank、M28 误称非 func_brush）；Q4 报告对应段落已附 Q5 复核标记。
- 区分：用户要求=只在本机 Windows、本地提交不 push、中文注释、质量优先、判据变更单列；主代理裁定=用材质反照率而非继续加灯解决 M15，避免白瓷砖先撞过曝线；子代理建议=无（未调用子代理）。

## 1. M29 CLI 参数化（已落地）

改动文件：`tool/coord2map.mjs`（opt 默认值/范围校验）、`tool/lib/metro.mjs`（读取 opt 替换硬编码）。

| opt 字段 | CLI 参数 | 默认 | 允许范围 | 控制对象 |
|---|---|---|---|---|
| `metroHallHalfW` | `--metro-hall-half-w` | 20m | 8–40 | 站厅半宽 |
| `metroHallHalfD` | `--metro-hall-half-d` | 14m | 6–30 | 站厅半深 |
| `metroTunnelHalfW` | `--metro-tunnel-half-w` | 120u | 80–240 | 隧道半宽 |
| `metroPlatformRise` | `--metro-platform-rise` | 44u | 24–96 | 月台相对轨床抬高（R-1） |
| `metroCeilingZ` | `--metro-ceiling-z` | 300u（相对 zF） | 240–520 | 站厅吊顶标高；普通站厅吊顶盒、柱顶、房间顶、吊牌/站名牌吊杆、风管、灯槽统一用 `_ceilZ` |
| `metroShaftHalfW` | `--metro-shaft-half-w` | 96u | 88–180 | 电梯井内半宽；外半宽自动 +18 |
| `metroRibStep` | `--metro-rib-step` | 560u | 200–1600 | 隧道拱肋步距 |
| `metroRibLayers` | `--metro-rib-layers` | 3 | 1–8 | 隧道拱肋层数 |
| `metroLightProfile` | `--metro-light-profile` | `standard` | `standard\|warm\|cool` | 仅调枢纽 `METRO_HUB_THEMES[_variant].light` 的 RGB 微调（warm=*1.02/0.95，cool=*0.96/1.03 并夹紧），不影响普通站厅灯 |

- **VMF golden 校验**：在不传新参、且照明改动前，用 M29 改后代码重生成 c1/c2/c3，MD5 与 Q4 最终 VMF 逐字节一致：
  - c1 `85486AA451BDBA82F48CDF6469FD3F36`
  - c2 `FB36C2FC88487680CD0526B876D880D1`
  - c3 `B559BCD27AD7B39DA418CE6DF9ECF91C`
  - 证据：`D:\L4D2_Work\_r603_q5\golden_c1|c2|c3\metro_cX.vmf`、`golden_gen*.log`。
- 说明：golden 是“M29 改前 Q4 基线”；随后 M15 有意改了默认灯光值，因此后续默认 VMF 不再与旧 MD5 相同；门禁自带的 `determinism.golden` 仍 `PASS match=3 mismatch=0`（三图 `gate_r603m.json`）。

## 2. M24 / M28 探针修正与复核

改动文件：`tool/r603_metro_q4_probe.py`（新增 `--nav` 原始 `.nav` 解析；按 `area.connect` 去重无向图计算最大连通块 `cycle_rank=E−V+1`；新增 `M24_cycle_rank_ge3` 与 `M28_hoarding_func_brush`）。

| 图 | V | E | cycle rank | `func_brush` 围挡数 | open_grid_lights | Q5 探针 |
|---|---:|---:|---:|---:|---|---|
| c1 | 1865 | 3527 | **1663** | 4 | 63 盏，bad=0 | 10/10 PASS |
| c2 | 1927 | 3687 | **1761** | 4 | 63 盏，bad=0 | 10/10 PASS |
| c3 | 1848 | 3523 | **1676** | 4 | 61 盏，bad=0 | 10/10 PASS |

- 结论：metro 路网 **cycle rank≥3** 成立；**站厅/隧道周边围挡确为 4 个 `func_brush`（`targetname=metro_hoarding_*`）**。Q4 报告“世界笔刷、未用 func_brush”为误述，已在 `reports\r603_metro_q4_final.md` 对应段落更正。
- 证据：`D:\L4D2_Work\_r603_q5\q5_probe_c1|c2|c3.json/.md`；三图每图 `gen\metro_cX_overview.json`。

## 3. M15 三图亮度收口（主代理裁定：提材质反照率，不硬加灯）

### 3.1 代码与材质改动

- `tool/lib/metro.mjs` 灯光（25 盏 light 的 `_light`/`_distance`；与 Q4 c3 VMF 对比除这 50 行外 0 行差异，几何完全不变）：
  - B3 主灯 `120/760 → 150/880`，近电梯灯 `60/700 → 75/780`；
  - B1 主灯 `125/700 → 140/760`；B2 保持 `125/700`；
  - 梯井壁灯 `115/400 → 132/450`；候梯厅 `65/280 → 82/330`；
  - 废车厢内暖灯 `255 238 205 260/360 → 285/390`。
- `tool/make_r603_metro_materials.py` 反照率提亮（不改文件名/VMT，只重生成 VTF 并同步仓库与游戏目录）：
  - 站台水磨石：砖面 `(82,78,72)→(128,122,112)`，砖缝 `(44,42,39)→(72,68,62)`；
  - 吊顶铝板：`(186,191,196)→(198,202,207)`；
  - 车厢座椅：`R28+18 rib / G46+24 rib / B88+34 rib → R48+22 rib / G74+30 rib / B128+40 rib`；
  - 车厢地板：`(46,48,50)→(74,76,80)`。
- 裁定理由：首轮只加灯后 c3 从 94.12 仅升到 97.75，且白瓷砖墙已逼近过曝上限；低头 6 帧最暗（组均 60–90）主因是深灰地面反照率过低。改用提反照率后组均 +8~16 而不增加过曝。

### 3.2 三图实拍与门禁结果

| 图 | 组均 mean（Q4→Q5） | 最曝 over% | 暗片 | 最暗帧 mean | NAV 主连通 | gate | BSP (B) | NAV (B) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| c1 | 97.51 → **109.78** | 18.42% | 0/36 | 53.70 | 98.52%（1893/12/28） | 100/100 | 26,150,164 | 1,003,612 |
| c2 | 98.93 → **110.12** | 11.33% | 0/36 | 69.78 | 98.72%（1952/12/25） | 100/100 | 26,242,008 | 1,130,330 |
| c3 | 94.12 → **106.83** | 19.15% | 0/36 | 55.93 | 98.25%（1881/14/33） | 100/100 | 26,215,100 | 1,199,692 |

- 三图 gate 均为 **24 项：22 PASS + 1 历史 `visual.family_ok>=5` NOT_MET（3 类 glass/metal/structure）+ 1 INFO，0 UNKNOWN/MISMATCH**；`QUALITY_SCORE=100/100`；`vrad` 平行面警告 0；门净空 56.0u。
- 数字来源：组均/过曝/暗片来自 `D:\L4D2_Work\_r603_q5\score_q5_c1.json`（c3 用 `score_q5_c3_r2.json`，`score_q5_c3.json` 为首轮旧分）；NAV 来自各图 `nav_polys.json`/`nav_stats.json` 与 gate；门禁来自各图 `gate_r603m.json`（18:13 重新生成，实际读取新实拍）。
- NAV 策略：灯光/材质改动不改变几何与碰撞，按“几何未变 NAV 零成本复用”复制 Q4 三图 `gen.nav` 后重新 patch，面积/连通块/outside 与 Q4 完全一致。
- 实拍前 console.log 检查（排除良性 counterterrorist）Error/FATAL/no matching navigation/leaked = 0；三图均 `36/36` 完成、`RESTORED final ... bsp match=True`。
- 目检：三图 `preview\key36\s1..s6.jpg` 均已 Read；地面变为中灰水磨石（不再死黑）、暗面车厢蓝椅/地板明显提亮、白瓷砖墙未整体过曝，无黑屏/白线框/穿模。证据：`D:\L4D2_Work\_r603_q5_c1|c2|c3\preview\key36\`。
- 证据根：`D:\L4D2_Work\_r603_q5_c1|c2|c3\`（`gen\metro_cX.{vmf,bsp,json,gen.stats.json}`、`gen\patched\metro_cX.nav`、`shots\key36\`、`preview\key36\`、`gate_r603m.json`、`logs\{gen_cX,build_q5_cX,patch_q5,shoot_q5_cX,gate_q5}.out/log`、`gen\metro_cX_overview.png/.json`）。

## 4. 复现命令（仓库根 `D:\L4D2_Work\repo`）

- 生成 c1/c2/c3（示例 c1；c2=`--seed 2012 --metro-variant 1 --metro-station-scale 1.04`；c3=`--seed 2013 --metro-variant 2 --metro-station-scale 1.08`）：
  - `node tool\coord2map.mjs --center '22.817,108.3665' --radius 120 --no-osm --no-compile --no-terrain --metro --name metro_c1 --seed 2011 --metro-variant 0 --metro-station-scale 1.00 --out-dir D:\L4D2_Work\_r603_q5_c1\gen`
- 材质：`python tool\make_r603_metro_materials.py`（重生成 VTF 并同步游戏目录；VTF 被 gitignore，靠脚本复现）
- 编译：`powershell -File tool\build.ps1 -Vmf <gen>\metro_cX.vmf -OutDir <gen> -Name metro_cX`
- NAV：复制 Q4 `gen\navgen\metro_cX.gen.nav` 到 Q5 对应 `gen\navgen\`，跑 `run_patch_nav.ps1`
- 实拍：`run_shoot.ps1 -Prefix r603q5_cX -Plan <w>\plan_key36.json -Expect 36`
- 门禁/探针：`run_gate.ps1` → `gate_r603m.json`；`python tool\r603_metro_q4_probe.py ... --overview <gen>\metro_cX_overview.json --nav <gen>\patched\metro_cX.nav`

## 5. 剩余未完成项（Q5 继续保持 IN_PROGRESS，不虚报完成）

1. M25 实机 noclip 三层乘梯验证与 ≥6 张电梯序列实拍（未做）。
2. M26 第二废车厢/第二组锁钥门是否按质量优先扩展（当前 1 节废车厢+2 樘装饰锁门，未达原清单数量）。
3. city `env_cubemap`/`buildcubemaps` 可行性评估与落地（未做）。
4. city F8 后向偏暗、大堂偏灰暗修复（未做）。
5. city 白色斑点墙确切材质确认 + 棕色空调盒/墙面材质升级（未做）。
6. 亮窗三档远景/立面复核（未做）。
7. metro 长椅造型/随机行李纸箱堆/安全屋红砖墙入镜/白瓷砖局部高光二轮视觉（未做）。

## 6. 信心指数

- **9.0/10**：三图链路完整、门禁/探针/评分 JSON 与实拍拼板均已亲自核对；剩余 Q5 项尚未实施，不计入本批次结论。