# r523 legH 首图四项复测验收报告

## 结论先行

- c32 基线总判定 **FAIL**：① 主连通率 0.8732 未达 0.95；② 地面层可走密度 61.18% PASS；④ vbsp 0 Error / 0 LEAK PASS；③ 离线无地形场来源，未判定。
- r535 交叉样本总判定 **未判定**：未 analyze（控制台缺 nav_analyze），主连通只登记不判定；未给 BSP/日志，②④ 未判定。
- 闸门核验：c32 主连通率复算 **0.8732（2774/3177，25 块）**，落在 0.8732±0.0005，脚本口径正确。
- 全程只读原文件，未启动 left4dead2，未跑 vbsp/vvis/vrad/navgen。

## 一、c32 基线四项数字

输入：
- NAV：D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav（3,713,322 B / 3177 区）
- BSP：D:\L4D2_Work\_r523\_build\r523_doorchk_r523_c32_doors.bsp（4,008,152 B）
- vbsp 日志：D:\L4D2_Work\_r523\_build\r523_doorchk_vbsp.log（3,005 B）

四项：
- ① 主连通率 **0.8732**（主 2774 / 总 3177，连通块 25，孤立 403）——判据 ≥0.95，**FAIL**。
- ② 地面层可走密度 **61.18%**（∈[50.18%, 79.59%]）——**PASS**。上层命中占比 35.57%（只登记不判定）；全层合计 walk_density 94.96%（非判据，登记）。窗口质心 (-53.6, 527.2)u。
- ③ 地形层 Z 跨度——**未判定**（离线输入不含 reliefField 设计地形场，无法复算真跨度；参考项：r517 整 BSP z_span_m=64.211，含上层顶棚，不参与判定）。
- ④ vbsp 日志 **Error=0 / LEAK=0**——**PASS**（Warning 1 条：第 10 行 Fell out of small block heap，只登记不判定）。

孤岛 top5（与旧 r521_island_link_c32.json 逐行一致）：
- #2 222 区（6.99%）岛 2373 → 主 2370，水平缺口 1.91 m，高差 0.65 m。
- #3 83 区（2.61%）岛 2745 → 主 6841，水平缺口 5.12 m，高差 -18.62 m。
- #4 22 区（0.69%）岛 4460 → 主 6746，水平缺口 2.01 m，高差 -0.70 m。
- #5 21 区（0.66%）岛 3329 → 主 3331，水平缺口 1.42 m，高差 -0.87 m。
- #6 19 区（0.60%）岛 3022 → 主 6537，水平缺口 1.62 m，高差 -1.00 m。

## 二、r535 交叉样本

输入：D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\r535_navhook.nav（2,406,039 B / 3180 区，控制台 Generation complete 21.3s 但缺 nav_analyze）。
- ① 主连通率实测 0.9428（2998/3180，24 块）——**未判定**（未 analyze，只登记不判定）。
- ② 地面层密度——未判定（未给 BSP）。
- ③ 地形层 Z 跨度——未判定。
- ④ vbsp 日志——未判定（未给日志）。
- 总判定 **未判定**。

## 三、与旧口径一致性说明

- ① 主连通：直接复用 r494_nav_conn_audit.audit_one()（四向 connect + ladder_conn 的 BFS 分量，最大分量/总区域），与 r517_measure.nav_main_con 同源。c32 复算 0.8732 与 reports\r521_island_link_c32.json、rp5_scorecard 的 87.32%（2774/3177、25 块）完全一致。
- ② 密度：复用 r517_measure.walk_density()（200×200m 窗、16u 步距、cos40° 可走判据、分母 40000 m²、只计 z≤1664u），窗口中心取 NAV 全体区域质心（无权重均值），复现旧记录质心 (-53.6,527.2)u 与 ground_layer_density 61.18%（与 _runs\r521_bridge\measure_new_bsp_centroid.json 同值）。
- ③ 地形层 Z：旧记分卡明确 reliefField 真跨度（13.0 m）≠ r517 z_span_m（64.211 m，含上层顶棚），两个数不能混用；离线工具不掌握设计地形场，故显式未判定，不拿整 BSP 跨度顶替。
- ④ vbsp：Error 按忽略大小写计数、LEAK 按大写计数（沿用 r520_preflight.run_vbsp 的 LEAK 口径）；Warning 只登记。
- 孤岛清单：分量与 ① 同源（r494 邻接 BFS），最近对距离借 r521_nav_island_link.nearest_pair()，前 5 行与旧孤岛清单逐行一致。
- 本工具未自解析第二套算法；③ 属离线不可得项，已在 JSON 与报告中显式标注，未默认通过。

## 四、两条命令示例

基线（c32，四项全给）：
```
py -3 D:\L4D2_Work\_r523\legH_accept\tool\r523_accept.py --nav D:\L4D2_Work\_r517\rp5_takeover\r517_c32_pass1_restored.nav --bsp D:\L4D2_Work\_r523\_build\r523_doorchk_r523_c32_doors.bsp --vbsplog D:\L4D2_Work\_r523\_build\r523_doorchk_vbsp.log --out D:\L4D2_Work\_r523\legH_accept\r523_accept_baseline.json
```

交叉样本（r535，未 analyze，只给 NAV）：
```
py -3 D:\L4D2_Work\_r523\legH_accept\tool\r523_accept.py --nav D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\r535_navhook.nav --nav-unanalyzed --out D:\L4D2_Work\_r523\legH_accept\r523_accept_r535.json
```

## 五、产物清单

- D:\L4D2_Work\_r523\legH_accept\tool\r523_accept.py（四项复测一键跑，全中文注释）
- D:\L4D2_Work\_r523\legH_accept\r523_accept_baseline.json（c32 基线）
- D:\L4D2_Work\_r523\legH_accept\r523_accept_r535.json（r535 交叉样本）
