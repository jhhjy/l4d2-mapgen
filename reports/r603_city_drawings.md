# R603 city 图纸规则落地（街道断面 / 配楼裙房 / 门脸节奏 / 大堂净高）验收报告

- 日期：2026-12-22
- 范围：`city_c1`（seed 2001）/ `city_c2`（seed 2002）/ `city_c3`（seed 3004）
- 依据：`D:\L4D2_Work\_r602_study\drawings\r603_drawings_study.md` 及 `A_codes / B_drawings / C_guidelines / D_engine_map`
- 性质：用户要求按图纸规则落地并三图验收；具体数值与实现由主代理按“质量优先、不改判据”裁定；本轮无子代理建议。

## 1. 用户要求与主代理裁定

**用户要求**
1. 把 R603 研究得到的设计图纸规则落进生成器：街道断面三分、配楼实体裙房、门脸节奏、配楼大堂净高。
2. 配楼裙房先做 1 栋 A/B 试点，确认后再推广到全部 6 栋。
3. 三图重生成 / 编译 / NAV / gate / 实拍目检通过；门禁口径同步更新；出报告并本地 commit（不 push）。
4. 质量优先，代码全中文注释，不设时间与额度限制，技术分歧由主代理裁定，不中途请示。

**主代理裁定**
1. 街道断面以米制规格写成生成常量并由常量推导 u 值，不再散落魔法数；临街合成楼避让线沿用原行为（`streetZoneHalfM + setbackCommercialM`）。
2. 配楼裙房采用“实体裙房 + 主塔下段 0.86 退台”的工程做法，保持总高与塔冠位置相对 R600 不变；裙房立面材质由首版试点的 `facade_concrete`（实拍发白发光）改为 `coord2map/window_glass`（深色窗格幕墙、不发光），腰线/檐口用 `tower_clad/frame_alu`，探针从 stats 读取实际材质而不写死。
3. 门脸按临街边均分 2–3 铺，单铺独立橱窗 + 独立店招 + 每两铺一块霓虹竖牌与暖光；遇正中 128u 门洞按 148u 间隔切开。
4. 新增 `-DrawingsProbe` 为**显式可选**门禁参数，仅传入时追加 `drawings.r603` 判据；旧调用与六维质量分口径不变（判据未改）。
5. 试拍门禁 `shot.too_dark`（mean≥40）在裙房落地后于 `neon_hotel` 仰拍点回落至 37.7–38.6。主代理裁定用**裙房檐口洗墙灯**（真实商业裙房做法，实体 0 刷、不改几何/NAV）补光：主次立面各 2 盏/栋，共 24 盏；注意其最终亮度还要乘 `--night-light-scale 0.20`，故按未缩放值写入。c1/c2 默认 480（最终 96），c3 仰拍 39.2 差 0.8，由 `--wash-light 720`（最终 144）微调，不改全局判据、不改其他脚本参数。
6. `r564_city_probe` P10 要求 `not_met=0`，但历史 `fog.end>=0.55*短边` 在夜景固定 NOT_MET（Q1/Q2 同口径），故 P10 仍按历史 FAIL 记录，不另改判据。

## 2. 代码落地

| 项目 | 文件 | 内容 |
|---|---|---|
| R603-a 街道断面 | `tool/coord2map.mjs` | 新增 `R603_STREET_SPEC`（laneCount=2、laneWidthM=3.5、min/max 3.25/3.75、curbWidthM=0.35、sidewalkWidthM=4.0、sidewalkMinM=2.5、sidebarCommercialMinM=4.0、streetZoneHalfM=8.0、setbackArterialM=5.0、setbackCommercialM=3.0）；街道 pass 改由常量推导 `RW=275.59u / CURB_W=13.78u / PAVE_W=157u`；合成楼避让 `clear=u(streetZoneHalfM+setbackCommercialM)`；`stats.streetSpec` 写入侧车 |
| R603-b 配楼裙房 | `tool/lib/city_center.mjs` | 新增 `PODIUM_SPEC`（2–6 层、层高 156–271u、总高 738–1240u、塔楼平面比 0.86、大堂净高 224u、顶板 20u、门洞 168×144u）；6 栋候选增加 `pf/story`（NE-2 6/184、NW-1 5/192、NE-1 5/184、SW-1 4/188、NW-2 4/184、SE-1 4/180）；裙房实体盒+每层外凸 8u 腰线+12u 檐口+四角 28×28 壁柱；主塔下段从裙房顶按 0.86 退台并同步所有下段外皮/内芯/亮窗/招牌/霓虹；大堂净高 144→224u；`--podium-pilot` 仅第 1 栋试点，正式默认六栋全上；`placed`/`podium` 记录 metadata |
| R603-c 门脸节奏 | `tool/coord2map.mjs` | 重写店面 pass：`SHOP_SPEC {minWidthU=u(3.6), maxWidthU=u(12.2), pierInsetU=20, doorGapU=148}`；仅临街 `distToRoute<=u(44)` 且 `L>=u(7.5)` 非门边；每边 `max(2, ceil(L/maxWidth))` 均分；每铺独立橱窗（避让门洞按 148u 切开）+独立店招（材质轮换、外挑 3–9）；每两铺一块 `tile/yellow02` 霓虹竖牌+一盏暖光；`stats.storefront` 写侧车 |
| R603-d 探针 | `tool/r603_city_drawings_probe.py`（新增） | D1 街道断面 7 项 / D2 配楼裙房 5 项 / D3 门脸 6 项 / D4 大堂 2 项 / D5 runs 5 项，共 25 项；支持 `--allow-pilot`（试点仅 1 栋带裙房）；输出 JSON+MD |
| R603-d 门禁 | `tool/gate.ps1` | 新增可选 `-DrawingsProbe`，仅显式传入时追加 `drawings.r603(street/podium/storefront/lobby)`：`fail==0 && pass>=5` 才 PASS；JSON 增 `drawings_probe`；旧调用与六维分数不变 |
| R603-e 夜间补光 | `tool/lib/city_center.mjs`、`tool/coord2map.mjs` | 裙房主/次立面檐口洗墙灯 4 盏/栋共 24 盏（距墙 120u、距顶 150u、distance 600、色 255 224 188）；`--wash-light` 默认 480，c3 脚本 720；统计 `podium.washLights=24` |

## 3. 试点（1 栋 A/B）记录

- 工作目录：`D:\L4D2_Work\_r603_city\pilot`
- 首版 A/B：`preview\ab\pilot_ab_6.jpg`、`preview\ab2\pilot_far_3.jpg`——目检发现裙房 `facade_concrete` 发白发光、像白盒，主代理裁定换 `coord2map/window_glass`+`frame_alu` 腰线/檐口。
- 复核：`preview\r3\pilot_r3_3.jpg`——深色玻璃裙房、横向腰线、大堂通透，无过亮白墙；试点探针 25/25（`--allow-pilot`）。

## 4. 三图图纸规则探针（25/25）

三图 `drawings_r603.json` 均为 `{"pass":25,"fail":0,"total":25}`。

- **街道断面（三图一致）**：2 车道×3.5m、路缘 0.35m、人行道 4m、商业退界 3m、主干 5m；实配 `road=68 / curbs=136 / pavement=136 / dashes=24 / cross=13 / verge=136`；`roadWidthU=275.59 / curbWidthU=13.78 / sidewalkWidthU=157 / corridorHalfM=7.838`。
- **配楼裙房（三图一致）**：6 栋全部 `solid=true`、`material=coord2map/window_glass`；层数 `[6,5,5,4,4,4]`、层高 180–192u、裙房总高 784–1164u（19.9–29.6m，落在研究区间 738–1240u）；总高/塔冠相对 R600 偏差 0；6 栋入口面 W/E/S/N/S/N。
- **大堂**：净高 224u（5.69m），入口门洞 168×144u（4.27×3.66m），floorZ=445 / ceilZ=669。
- **门脸分铺**：

| 图 | 临街边 | 铺数 | 橱窗 | 店招 | 霓虹竖牌 | 暖光 | 铺宽范围 | 每边铺数 |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| city_c1 | 23 | 56 | 66 | 56 | 33 | 23 | 224–462.15u（5.69–11.74m） | 2–3 |
| city_c2 | 13 | 35 | 44 | 35 | 22 | 13 | 320.25–467.85u（8.13–11.88m） | 2–3 |
| city_c3 | 26 | 57 | 62 | 57 | 31 | 26 | 160–474u（4.06–12.04m） | 2–3 |

三图 `maxBlankRunU=40u（1.02m）`，远低于 3.05m 上限；`doorGapU=148u`。

## 5. 三图全链验收

### 5.1 生成 / 编译 / NAV

| 图 | VMF 字节 | BSP 字节 | vbsp | vvis | vrad | NAV 面积/连通块/主分量/游离 |
|---|---:|---:|---|---:|---:|---|
| city_c1 | 14,280,963 | 41,243,756 | 6.57s（第 6 次成功） | 13.93s | 373.65s（-both） | 8944 / 96 / **97.54%** / 220 |
| city_c2 | 13,911,259 | 38,267,808 | 6.20s（第 6 次成功） | 9.61s | 317.23s（-both） | 8886 / 91 / **97.68%** / 206 |
| city_c3 | 14,364,055 | 42,346,968 | 6.80s（第 6 次成功） | 14.60s | 388.16s（-both） | 8993 / 95 / **97.14%** / 257 |

- 三图 vbsp 均在第 6 次重试成功（历史 `0xC0000005`，与 R601/Q1 同现象），唯一历史警告 `Fell out of small block heap!`；vvis/vrad 无 Warning/parallel/overflow/FATAL；vrad 日志名 `vrad_city_cX.log.both`。
- NAV 由 `navharness` 生成后按最终 BSP 字节数重新 patch `bsp_size` 并复跑 `r494_nav_gate`/`nav_stats`/`nav_polys`；三图 `nav_gate` 仍因连通块 91–96 > 8 判 FAIL（历史口径），gate 按 `nav.main_ratio>=0.95` 判 PASS。
- 几何结论：洗墙灯改动仅为实体灯，不增刷、不改碰撞/NAV 几何，故三图 NAV 由同一几何版本 patch 到最终 BSP。

### 5.2 实拍与门禁

| 图 | 54 机位判废 | 最暗/关键仰拍 | gate 总分 | counts | drawings | r564 probe |
|---|---:|---|---:|---|---|---|
| city_c1 | 0/54 | neon_hotel_u **40.4** | **100/100**（nav25 mat20 expo15 door15 vrad10 roof15） | 23 PASS / 1 NOT_MET（历史 fog）/ 1 INFO | PASS 25/25 | 15/16 PASS，仅 P10 历史 FAIL |
| city_c2 | 0/54 | neon_hotel_u **41.7** | **100/100** | 23 PASS / 1 NOT_MET（历史 fog）/ 1 INFO | PASS 25/25 | 15/16 PASS，仅 P10 历史 FAIL |
| city_c3 | 0/54 | neon_hotel_u **40.6** | **100/100**（nav25 mat20 expo15 door15 vrad10 roof15） | 23 PASS / 1 NOT_MET（历史 fog）/ 1 INFO | PASS 25/25 | 15/16 PASS，仅 P10 历史 FAIL |

- gate 均使用 `-DrawingsProbe drawings_r603.json`、`-VbspLog ...retry5.log`、`-VvisLog ...log`、`-VradLog ...log.both`；`shot.too_dark` 三图均为 PASS（c1 40.4 / c2 41.7 / c3 **40.6**；gate 汇总口径最暗 41.21 为另一机位、按整组阈值判定）。
- r564 P10 失败原因是 `not_met=1`（历史 fog），与 Q1/Q2 同口径；P10b/X3 塔内 F1–F8 全层主分量覆盖均 PASS。

### 5.4 c3 实拍卡死根因与修复（R603-e4 / e5）

- 现象：c3 全量 54 实拍两次在第 13/15 站停住，日志出现 `240s 内没等到 MARK 标记`。对比 `console.log` 可见 `Host_NewGame` 仅一次、进程 PID 不变，但 MARK 序列从 `main_street` 重新开始，并出现幸存者 `Damage Taken from NORMAL - 98 in 1 hit` → 判定为**幸存者团灭触发地图重载、VScript 时间表重置**，不是相机或取帧脚本缺陷。
- 首次尝试命令行 `+director_stop`（在 `+sv_cheats 1` 之后）仍复现，判定进图前启动命令不可靠，已从 `tool\lightprobe\r526_shoot36.ps1` 撤回。
- 最终修复（主代理裁定）：① `tool\lightprobe\mk_chain36.py --markers` 在地图内 `logic_auto OnMapSpawn` 延时注入 `sv_cheats 1`(0.4s)、`director_stop`(1.0s)、`god 1`(2.0s)，从根上阻止团灭重载；② `r526_shoot36.ps1` 等 MARK 循环每 500ms 调一次 `Focus-Game` 防失焦暂停。修复后 c3 一次跑满 54/54、判废 0，`console.log` 中 `main_street_f` 仅 1 次、`Damage Taken` 为 0。

### 5.3 实拍目检

- 证据拼板：`D:\L4D2_Work\_r603_city_c1\preview\key54\s1..s9.jpg`、`D:\L4D2_Work\_r603_city_c2\preview\key54\s1..s9.jpg`、`D:\L4D2_Work\_r603_city_c3\preview\key54\s1..s9.jpg`（每张 6 向，共 9 站/图）。
- 目检结论：三图主街/广场/入口/西立面/NEON HOTEL/东西俯瞰/大堂/F8 均可见深色玻璃裙房+横向腰线+霓虹竖牌，裙房不再发白；大堂净高明显抬升、通透；门脸分铺后橱窗/店招节奏更密；无新增穿模/黑洞/过曝墙。
- 已有遗留（非 Q3 回归，转 Q5 已知项）：OSM 白色斑点墙与棕色盒体立面、F8 后向偏暗、大堂局部高光；c1 对照 Q1 同点位同样存在。

## 6. 结论与遗留

- Q3 六项验收全部满足：① 街道断面规则进常量可检查；② 6 栋实体裙房（试点→全量）；③ 门脸节奏+大堂 224u 净高；④ 三图重生成/编译/NAV/gate/实拍目检；⑤ 门禁 `-DrawingsProbe` 口径；⑥ 报告+本地 commit。
- 已知边界：`fog.end>=0.55*短边` 因夜景历史口径固定 NOT_MET（非 Q3 引入）；`nav_gate` 连通块阈值 8 仍 FAIL（历史口径，主连通率 ≥97.1%）；洗墙灯让步：c3 用 `--wash-light 720` 独立微调，c1/c2 480。
- 未做（按队列）：216 全量实拍归 Q6；metro B 段归 Q4；第二轮视觉精修归 Q5。

## 7. 证据路径

- 仓库改动：`D:\L4D2_Work\repo\tool\coord2map.mjs`、`tool\lib\city_center.mjs`、`tool\gate.ps1`、`tool\r603_city_drawings_probe.py`、`tool\lightprobe\mk_chain36.py`、`tool\lightprobe\r526_shoot36.ps1`、`reports\r603_city_drawings.md`
- 三图目录：`D:\L4D2_Work\_r603_city_c1|c2|c3\`（`gen\city_cX.{vmf,bsp,gen.stats.json}`、`drawings_r603.json/.md`、`nav_stats.json`、`nav_gate.json`、`gate_r603c.json`、`city_probe_r603c.json/.md`、`shots\key54\`、`preview\key54\`、`logs\stage\...`）
- 试点：`D:\L4D2_Work\_r603_city\pilot\`
- R603 研究：`D:\L4D2_Work\_r602_study\drawings\r603_drawings_study.md`