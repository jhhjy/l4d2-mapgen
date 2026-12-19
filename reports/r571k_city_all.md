# R571k 三图验收：city_c1 / city_c2 / city_c3 全链重建（街区低层与背景体量玻璃亭）

## 结论

R571k 代码（`tool/coord2map.mjs` + `pavilion_glass` + 三金属屋面 VMT）已在 city_c1/c2/c3 三图全部重建、重新生成 NAV、重拍 5+3 站实拍并部署到游戏目录；三图门禁均为 **PASS 21 / NOT_MET 0 / UNKNOWN 1（qprobe 缺失）/ INFO 1，质量分 85**。c1/c2 旧 R571j 正式版被本轮 R571k 版本替换。

## 三图数据

| 图 | seed | BSP 字节 | NAV 字节 | NAV areas / comps / main% / outside | gate | 探针 |
|---|---|---|---|---|---|---|
| city_c1 | 2001 | 37,997,472 | 15,545,544 | 8322 / 66 / 97.25% / 229 | 85，21 PASS/0 NOT_MET/1 UNKNOWN | 14 PASS / 1 FAIL(P10 gate85) / 1 UNKNOWN(P11) |
| city_c2 | 2002 | 37,074,724 | 16,097,994 | 8368 / 71 / 97.02% / 249 | 85，21 PASS/0 NOT_MET/1 UNKNOWN | 14 PASS / 1 FAIL(P10 gate85) / 1 UNKNOWN(P11) |
| city_c3 | 3004 | 37,211,588 | 15,291,325 | 8407 / 77 / 97.03% / 250 | 85，21 PASS/0 NOT_MET/1 UNKNOWN | 14 PASS / 2 FAIL(P10 gate85；P11 口径见 r571k_glass_pavilion.md)/1 UNKNOWN |

三图 visual_probe 均 `VISUAL_PROBE_OK family=6 roof ridge=2 slope=2 mat=3`；c1 mat.dominant 15.71% / top3 44.89% / facade_coverage 100%（27/27）；c2 mat.dominant 15.41% / top3 44.88% / facade_coverage 96%（25/26）；c3 mat.dominant 14.89% / top3 44.01% / distinct 34 / facade_coverage 96%（24/25）。三图 vrad parallel 警告 0、door_clear 56.0u、nav.main≥0.95 全部 PASS。严口径 r494 连通块≤8 三图均 FAIL（66/71/77），为历史同口径，不改阈值。

## 实拍目检（每图 5 立面站 + 3 地面站）

- city_c1：`_r571k_c1\shots\facade5k\`（5/5 ok）、`shots\groundk\`（3/3 ok）；联络表 `preview\contact_facade.jpg`、`preview\contact_ground.jpg`。目检：east 俯瞰可见街区低层为玻璃亭+深灰金属屋面，hero 塔楼玻璃幕墙通透，south 仰视落地玻璃可见室内楼板与灯带，地面站玻璃橱窗可透视室内陈设。
- city_c2：`_r571k_c2\shots\facade5k\`（5/5 ok）、`shots\groundk\`（3/3 ok）；联络表 `preview\contact_facade.jpg`、`preview\contact_ground.jpg`。目检：east 俯瞰低层屋顶为深灰金属屋面；hero/south 塔楼幕墙效果保持；c2 的 `glass_bridge_in` 站机位仍为旧机位（朝下拍灰地面，非本轮引入），需后续按 c2 平面重设。
- city_c3：见 `reports/r571k_glass_pavilion.md` 与 `_r571k_c3\preview\contact_facade_k2.jpg`、`contact_ground_k2.jpg`。

## 证据路径

- c1：`D:\L4D2_Work\_r571k_c1\{gate_r571k.json,gate_r571k.results.json,nav_gate.json,nav_stats.json,nav_polys.json,visual_probe.json,city_probe_r571k.md,gen\patched\city_c1.nav}`
- c2：`D:\L4D2_Work\_r571k_c2\{gate_r571k.json,gate_r571k.results.json,nav_gate.json,nav_stats.json,nav_polys.json,visual_probe.json,city_probe_r571k.md,gen\patched\city_c2.nav}`
- c3：`D:\L4D2_Work\_r571k_c3\{gate_r571k.json,gate_r571k.results.json,nav_gate.json,nav_stats.json,nav_polys.json,visual_probe.json,city_probe_r571k.md,gen\patched\city_c3.nav}`
- 游戏目录：`...\left4dead2\maps\sgmb_city_c{1,2,3}.bsp/.nav` 均为本轮 R571k 正式版（尺寸见上表，已还原为无镜头链定版）。

## 遗留

- qprobe/navtool 缺失 → gate 85、roof.flat_ratio UNKNOWN、探针 P10 恒 FAIL（未改阈值未伪造）。
- P11 电梯实拍序列未拍；216 机位 plan 未按 R571k 重算；c1/c2 `glass_bridge_in` 旧机位待按各自平面重设。