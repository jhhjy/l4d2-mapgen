# R625 城市形状感知配楼 ≥6 栋与图纸 25/25

日期：2026-12-25（Asia/Shanghai）
范围：`city_c1`（oval）、`city_c2`（h）、`city_c3`（wide）三关，源码仅改 `tool/lib/city_center.mjs`。
结论性质：**R625 队列目标已完成并可复核**——三图各 6 栋实体配楼（共 18 栋）、候选名唯一、`drawings_r625` 三图均 **25/25**（合计 **75/75**），D2.1/D5.5 由 R624 的失败转为通过，没有修改图纸阈值。**但这不是城市类全项全绿验收**：统一门禁仍有三图各 1 项历史 `fog.end>=0.55*短边` NOT_MET，城市探针仍为 15/16（仅 P10 因 `not_met=1` 失败），NAV 严口径 `comps>8` 仍 FAIL，c3 入口车顶局部遮挡仍可见；这些按既定队列留在 R626/R627，不冒充通过。

数据总表：`reports/r625_city_shape_towers_stats.json`（由只读事实文件汇总，逐图含字节、SHA256、配楼落位、图纸、门禁非 PASS 原文、NAV、实拍）。原始证据根：`D:\L4D2_Work\_r625_work`。

---

## 1. 用户要求、主代理裁定与子代理建议

- **用户要求（队列 R625 验收判据）**：① c1 oval / c2 h / c3 wide 的配楼候选按形状蒙版与移位后塔心生成，D2.1 三图均 `towers≥6`；② D5.5 候选名唯一且 ≥6 可追溯；③ `drawings 25/25` 不靠改阈值；④ 重生成/编译/NAV/gate/实拍抽查，图纸改善不破坏塔心/街道。以及长期约束：只在本机 Windows 执行、质量优先、代码带中文注释、本地提交不 push。
- **主代理裁定**：采用「锚点优先 + 轮廓内确定性就近重定位」，不删候选、不降高度、不放宽任何探针阈值；重定位后门脸/招牌朝向按真实塔心向量计算，避免“楼搬了脸还朝旧方向”。R625 仅对“≥6 实体配楼 + 图纸 25/25 + 不破坏既有验收”负责，不把历史雾衰减、NAV 孤岛和 c3 车顶遮挡算作本轮完成项。接手时工作区已有 `city_center.mjs` 未提交改动，经核对即本轮 R625 实现，未丢弃或覆盖。
- **子代理建议**：本轮未派子代理，无子代理建议。

---

## 2. 代码改动（`tool/lib/city_center.mjs`，+100/−21）

- **形状感知校验 `validateTowerCenter`**：对建筑实际平面（`max(w,d)/2 + 24u` 安全边）做 3×3 九个点 `inRegion` 采样，整栋足迹必须落在当前形状轮廓内；保留 `distTower≥1650u`、纸边界 60u、`routeDist≥760+podHalf*0.35`、`occAt2(podHalf+40)` 防重叠与障碍净距。返回 `near-tower / out-region / near-border / near-route:* / occupied:*` 等锚点失败原因。
- **确定性重定位 `resolveTowerSpot`**：原锚点优先；失败时以原锚点为原点按 **120u** 放射网格由近到远搜索（稳定排序：格距 d² → y → x），不消耗主 rng。实测三图每次生成可重复，找到合法点后记录原锚点坐标、原因与位移。
- **真实朝向**：入口门、招牌与霓虹主立面方向由 `c.dx/c.dy` 改为适配后真实 `(x-tx, y-ty)` 向量；c3 `NE-1` 从东北移到大堂西侧后门脸改朝 E，`NW-2` 移到东侧后改朝 W，验证朝向随落位更新。
- **追溯字段**：`placed` 记录 `anchoredDx/Dy`、`placedDx/Dy`、`shapeAdapted`、`anchorWhy`、`shiftU`；`stats.cityCenterCluster.adaptation` 记录策略、网格步长、采样安全边、`adaptedTowers` 与逐栋 `shiftsU`。
- **未改阈值/探针**：`r603_city_drawings_probe.py`、`gate.ps1`、NAV 阈值、形状蒙版均未改。`node --check tool/lib/city_center.mjs` 退出 0，`git diff --check` 无报错。

---

## 3. 三城形状与配楼落位实测

### 3.1 形状/蒙版/规模

| 图 | seed | 形状（请求→解析） | 蒙版 | 有效面积 | 覆盖率 / 省方形 | 塔心 (x,y) / gz | solids / faces | 配楼 | 适配 |
|---|---:|---|---|---:|---|---|---|---:|---:|
| city_c1 | 2001 | oval → oval | 启用，22 块 | 57,600 → 45,700 m² | 79.34% / 20.70% | (−1200,1200) / 460 | 6067 / 36222 | 6 | 2 |
| city_c2 | 2002 | h → h | 启用，3 块 | 57,600 → 43,575 m² | 75.65% / 24.30% | (−1200,1200) / 520 | 5731 / 34158 | 6 | 4 |
| city_c3 | 3004 | wide → wide | 未启用 (`maskActive=false`) | 57,600 → 38,400 m² | 66.67% / 33.30% | (−1200,800) / 503 | 6740 / 40204 | 6 | 4 |

来源：`city\cN\gen\city_cN.gen.stats.json` 的 `mapShape`、`cityTowerPlaced`、`brushAudit`，并写入 `reports/r625_city_shape_towers_stats.json`。

### 3.2 落位与适配（名称顺序：NE-2、NW-1、NE-1、SW-1、NW-2、SE-1；三图均唯一且全部有实体 `podium`）

- **city_c1（适配 2 栋）**：NE-2(1600,1600)、NW-1(−3400,1400)、NE-1(−400,3200)、**SW-1(−3000,−1120) 原 `near-route:891`，位移 120u**、NW-2(−1800,3200)、**SE-1(600,−1840) 原 `near-route:132`，位移 840u**。尺寸（w×d×h，裙房高）：NE-2 760×660×1589/1164、NW-1 720×640×1471/1012、NE-1 700×620×1353/980、SW-1 680×620×1176/808、NW-2 680×600×1097/796、SE-1 600×560×1039/784。
- **city_c2（适配 4 栋）**：**NE-2(1000,1600) `out-region` 移 600u**、**NW-1(−3400,2120) `out-region` 移 720u**、NE-1(−400,3200)、**SW-1(−3120,−2080) `out-region` 移 1087u**、NW-2(−1800,3200)、**SE-1(960,−1360) `near-route:430` 移 509u**。尺寸/裙房高与 c1 同序一致。
- **city_c3（适配 4 栋）**：**NE-2(1600,840) `near-route:635` 移 360u**、NW-1(−3400,1000)、**NE-1(−3160,2560) `out-region` 移 2770u，门脸 E**、**SW-1(−3000,−1280) `near-route:850` 移 120u**、**NW-2(720,2560) `out-region` 移 2531u，门脸 W**、SE-1(600,−1400)。尺寸/裙房高与 c1 同序一致。
- **间距与塔心**：塔位中心最小间距 c1 **1400u**（NE-1↔NW-2）、c2 **1400u**（NE-1↔NW-2）、c3 **1578u**（NW-1↔NE-1）；配楼中心到主塔中心最近 c1 **2088.1u**、c2 **2088.1u**、c3 **2209.1u**。以上为中心点距离指标；足迹在轮廓内、防重叠与路线净距由 `validateTowerCenter` 逐栋校验并全部通过。

---

## 4. 重建、NAV 与烘焙

| 图 | VMF B | 预烘焙 BSP B | 最终烘焙 BSP B | NAV B | 编译秒 | 编译退出 |
|---|---:|---:|---:|---:|---:|---:|
| city_c1 | 11,118,644 | 45,894,116 | 65,738,824 | 10,102,899 | 473.4 | 0 |
| city_c2 | 10,460,565 | 42,322,508 | 62,167,448 | 18,449,776 | 316.4 | 0 |
| city_c3 | 12,327,489 | 34,463,668 | 54,308,652 | 11,904,877 | 302.6 | 0 |
| **合计** | **33,906,698** | **122,680,292** | **182,214,924** | **40,457,552** | **1092.4** | 3/3 |

- 三图由 `gen_city_r625.ps1` 冷生成（16 点 cubemap 注入），`compile_city_r625.ps1` 串行正式编译；vbsp 遇已知瞬时 0xC0000005 后同脚本重试成功，最终三图均 exit 0。编译汇总 `_r625_work\logs\compile_city_r625_summary.txt`。
- NAV 由 `city_nav_gen_r625.ps1` 生成 raw，最终 `_r625_work\nav\city_cN.nav` 与 `city\cN\gen\patched\city_cN.nav` SHA256 逐图一致（c1 `0A1564F4…E825ECE0`、c2 `7E4050D6…C4333602`、c3 `83DE8ED2…CCFB9A13`）。完整 SHA256 见统计 JSON。
- `bake_city_all_r625.ps1` 三图烘焙 `ok=True`，最终 BSP 已回写正式 `gen\city_cN.bsp`；烘焙日志 `_r625_work\logs\city_bake_all_r625_driver.log`。原始 NAV 10,102,899 / 18,449,776 / 11,904,877 B。

---

## 5. 图纸、统一门禁、城市探针与 NAV

| 图 | drawings | 门禁分 | PASS / NOT_MET / INFO | 雾 `fogend/短边` | NAV 主连通（areas / comps / outside） | key54 / elev12 实拍 | 暗片 / 过曝 worst | 城市探针 |
|---|---:|---:|---|---|---:|---|---:|---:|
| city_c1 | **25/25** | **100** | 23 / 1 / 1 | 0.487（7271/14926）NOT_MET | 96.73%（6604 / 85 / 216） | 54/54、12/12 | 0、0.48% | 15/16 |
| city_c2 | **25/25** | **100** | 23 / 1 / 1 | 0.487（7271/14926）NOT_MET | 97.60%（8741 / 77 / 210） | 54/54、12/12 | 0、0.54% | 15/16 |
| city_c3 | **25/25** | **100** | 23 / 1 / 1 | 0.489（7271/14854）NOT_MET | 97.36%（6944 / 82 / 183） | 54/54、12/12 | 0、1.07% | 15/16 |

- **图纸**：三图 `drawings_r625.json` 均 `total=25, pass=25, fail=0`；D2.1 原文 `towers=6 需≥6`，D5.5 原文 `names=['NE-2','NW-1','NE-1','SW-1','NW-2','SE-1']`；统一门禁 `drawings.r603` 项 PASS `pass=25/25 fail=0`。R624 失败项 `D2.1/D5.5` 全部转 PASS，合计 **75/75**，阈值未改。证据 `_r625_work\city\cN\final\drawings_r625.json/.log`。
- **统一门禁**：三图 `quality_score=100`、`counts={total:25, pass:23, not_met:1, unknown:0, mismatch:0, info:1}`，`MISMATCH=0`。唯一 NOT_MET 是三图历史 `fog.end>=0.55*短边`（0.487/0.487/0.489），原始值见 `_r625_work\logs\final_gate_city_cN.json/.log`。**R625 不修改雾参数，故不把 100 分写成全项 PASS**。
- **城市探针**：三图 `city_probe_r625.json` 均 `pass=15, fail=1, total=16`；唯一失败 P10 `nav 连通 + gate_full`，原文 `nav=0.9673/0.976/0.9736 gate=100 not_met=1`，即由上述历史雾 NOT_MET 触发，并非配楼/图纸/Walkable 回归；其余 15 项全 PASS。
- **NAV 严口径**：`nav_gate.json` 三图 `pass=false`，原因均 `连通块 85/77/82 > 阈值 8`（r494 严口径）；主连通 96.73/97.60/97.36% 均 ≥95%，按 RULES 不阻断城市交付但原样披露，治理归 R627。
- **其他门禁 PASS 指标（c1/c2/c3）**：材质主导 11.89/13.22/13.94%、top3 34.39/35.12/39.59%、distinct 56/56/56；corridor 邻接重复 2.34/1.81/7.73%、最大组 0.11/0.14/0.24%；brush_luma 零面 11.8/12.5/14.3%、面均亮 128.8/128.3/125.1；`light.vrad_parallel_warns=0`；portal 15802/14351/10914；`determinism.golden match=3 mismatch=0`；`vbsp` dup/bounds/notloaded=0/0/0。
- **门禁暗片/过曝为官方 `gate.ps1` 对 key54 54 张逐图复算值**：暗片 0/54，最暗 c1 40.40、c2 40.09、c3 42.67（阈值 ≥40）；整组均值 81.88/75.64/83.11。elev12 12 张/图由 `run_wide.json` 本地判废，三图均 `pass=true`、黑 0、过曝 0、污染 0。注：拍摄脚本 `run_wide.mean_min`（c1 39.8/c2 40.9/c3 42.1）与门禁复算均值统计实现略有差异，两套原始值分别留存，门禁阈值以 `gate.ps1` 为准，统计 JSON 保留 `run_wide` 原值。

---

## 6. 实拍与拼板目检

- **执行**：`run_city_shots_r625.ps1` 串行三城六批（key54+elev12），每批启动前检查 `console.log`，拍摄全程未再出现 R624 的目录 `Substring` 秒退问题（修正为 `Substring(5)`）；六批日志均 `FORMAL_BSP_UNCHANGED=True`，证明实拍用的注入副本未替换正式 BSP。原始 PNG 在 `_r625_work\shots\city\city_cN\{key54,elev12}`，最终拼板 18 张 JPG 在 `_r625_work\preview\city_cN\`。
- **规模**：实拍 **198 张**（c1/c2/c3 各 key54 54 + elev12 12），`run_wide` 六批全部 `pass=True`；`gate.ps1` 正式结果三图均 100 分、官方暗片 0/54、过曝最差 1.07%（c3），c2 从 R624 的 92.5 分（1 张暗片 mean36.23）回到 100 分且官方暗片 0。
- **主代理逐张 Read 全部 18 张拼板**：
  - **city_c1（6/6）**：`s1_main_street_hero_plaza`、`s2_entry_close_west_facade`、`s3_neon_hotel_east_aerial`、`s4_west_aerial_lobby`、`s5_f8_obs`、elev12 `s1_hall_btn_cab`。主街/广场夜景正常，入口西立面完整；东/西俯瞰可见轮廓内主塔与多栋配楼，无明显悬空或穿路；大堂明亮，呼梯金灯带与轿厢内 2×3 金色按钮清晰。
  - **city_c2（6/6）**：`s1_main_street_hero_plaza`、`s2_entry_close_sw_street`、`s3_west_street_ne_skyline`、`s4_west_aerial_lobby`、`s5_f8_obs`、elev12 `s1_hall_btn_cab`。H 形中空缺口成为天际线背景，无明显黑墙；西俯瞰 D1/D6 可见 6 栋配楼围合主塔，SW 街开阔；呼梯金灯与轿厢金色按钮正常。
  - **city_c3（6/6）**：`s1_main_street_hero_plaza`、`s2_entry_close_west_facade`、`s3_neon_hotel_east_aerial`、`s4_west_aerial_lobby`、`s5_f8_obs`、elev12 `s1_hall_btn_cab`。主街/广场明亮、主塔与配楼无炸白；西俯瞰 D1 可见椭圆/宽幅边界内主塔及多栋配楼；大堂木格栅与明亮室内、金灯/轿厢金按钮清楚。**残留视觉债**：`entry_close` D1/D6 下部仍有米色车顶局部入镜（R624 已登记，R625 未改机位/车辆，转 R626 处理）。
- 所有已读拼板无新增黑洞/黑屏/整面死白/明显穿模或悬空；俯瞰边界外部空域为形状边界外自然暗面，不作为穿帮。未见配楼落位破坏塔心、主街或电梯/大堂可达性。

---

## 7. 证据、清理与工作区

- **报告/统计**：`reports/r625_city_shape_towers.md`、`reports/r625_city_shape_towers_stats.json`；统计由 `_r625_work\collect_r625_stats.py` 只读事实 JSON 生成，缺失记 `None` 不补零。
- **证据根**：`_r625_work\{city\cN\gen,city\cN\final,logs,nav,shots,preview,plans}`；关键原件 `city\cN\final\{drawings_r625.json,nav_gate.json,nav_stats.json,nav_polys.json,city_probe_r625.json}`、`logs\final_gate_city_cN.json/.log`、`logs\final_gate_city_summary.txt`、`shots\city\city_cN\{key54,elev12}\run_wide.json`。
- **进程与残留**：无 `left4dead2/vbsp/vvis/vrad` 残留进程；游戏 `left4dead2\maps` 无 `city_c*` 松散文件；`bake_city_all_r625.ps1` 已把松散产物归档至工作目录，无永久删除（`Remove-Item` 未使用）。
- **活动图片**：`_r6*` 递归统计 **397 张 ≤500**（含新增 198 实拍 PNG + 18 拼板 JPG 及既有 R624 预览）。
- **提交边界**：仅暂存本轮 `tool/lib/city_center.mjs`、`reports/r625_city_shape_towers.md`、`reports/r625_city_shape_towers_stats.json`、`docs/roadmap.md`；不加入任何既有未跟踪的 `reports/r148_campaign_*.json`，不 push。

---

## 8. 遗留与下一批

| 项 | 状态/证据 | 去向 |
|---|---|---|
| 城市夜景雾衰减 `fog.end/短边` 0.487/0.487/0.489 <0.55 | R625 `final_gate_city_cN.json` 唯一 NOT_MET；导致 city probe P10 FAIL | **R626 P0 首位** |
| city_c3 `entry_close` 车顶局部遮挡 | R625 拼板 D1/D6 仍可见；本轮未动机位 | **R626 P0** |
| r494 严口径 NAV `comps` 85/77/82 >8，主连通 96.73–97.60% | R625 `nav_gate.json` pass=false | **R627 P1** |
| 其他六类 NAV/视觉结构项/sidecar UNKNOWN | R624 遗留，本轮未动 | **R627 P1** |
| 打包告警、GUI/战役/实体功能实测、旧 `make_nav_polys.py` 入库 | R624 遗留，本轮未动 | **R628 P2** |
| R618 田类长期项、Q5/Q6 216 全量 | 保持挂账 | 不自动关闭 |

---

## 9. 信心指数与数据来源

- 对构建字节、配楼数量/名称/坐标、图纸 75/75、门禁 counts、NAV 主连通、实拍通过数等机器可读数字的信心：**0.98**（均从最终产物 JSON/日志二次读取并汇总进 `r625_city_shape_towers_stats.json`）。
- 对拼板目检结论（无明显悬空/穿模/黑屏，c3 车顶残留）的信心：**0.82**（18/18 拼板均由主代理 Read，但视觉观感具主观性）。
- 对「R625 队列目标完成、城市类仍未全绿」这一定性的信心：**0.95**；本轮交付综合信心：**0.92**。
- 数字来源逐项：形状/塔位/裙房与 solids 见 `city\cN\gen\city_cN.gen.stats.json`；字节/SHA256/NAV 见 `_r625_work\city\cN\gen\*`、`_r625_work\nav\city_cN.nav`；图纸与探针见 `city\cN\final\*`；门禁见 `_r625_work\logs\final_gate_city_cN.json/.log`；实拍见 `shots\city\city_cN\{key54,elev12}\run_wide.json` 与六份 `shoot_job_city_cN_*.log`；报告所有汇总值可在 `reports/r625_city_shape_towers_stats.json` 与上述原件复核。未用推测补数。
