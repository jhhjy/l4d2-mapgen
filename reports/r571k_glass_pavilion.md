# R571k：城市低层街区与背景体量改真透明玻璃亭 + 深色金属屋面

## 背景与目标

R571j 只把城市中心 6 栋配楼换成真透明 `coord2map/curtain_glass`，但 c3 hero 左侧低层小楼与远景背景体量仍使用烘焙贴图 `facade_concrete` / `window_glass`，外观像“贴了窗户贴图的大盒子”，缺少城市中心的通透玻璃界面。本轮把 `synthHouse`（街区合成楼）与 `massing`（背景体量）在城市线统一改为真透明玻璃 + 深色金属屋面，并清掉叠在玻璃墙上的砖门楣、壁柱、勒脚与不透明窗贴片。

## 改动（tool/coord2map.mjs + 4 个新 VMT）

- 新材质 `materials/coord2map/pavilion_glass.vmt`：复用 `coord2map/curtain_glass` VTF，`$translucent 1` + `$nocull 1` + phong（无 `$envmap`，避免多层玻璃叠天空盒白云反光）。
- 新屋面材质三变体（材质名含 roof，供视觉探针统计屋顶形态）：`metal_roof_slate`（roof/roof_n）、`metal_roof_charcoal`（tower_clad/tower_clad_n 冷调）、`metal_roof_graphite`（tower_clad/tower_clad_n 暖调）。
- `synthHouse`：城市线 `_fm` 改 `pavilion_glass`，`_fnFacadeUV=0.18`；门楣与四角壁柱改 `tower_clad`（`_doorHeadMats`）；勒脚/踏步侧面改 `tower_clad` / `ground_sidewalk_c`；坡屋顶从统一 `tower_clad` 改为三金属屋面变体随机分配（side/top 同步）。
- `storefrontPass`：城市线跳过 `facadeWindows` 与 `facadeUpperWindows` 不透明窗贴片（之前叠在透明玻璃墙上形成橙白花格砖墙观感）；橱窗 `shop_glass`、店招、霓虹、空调、雨棚保留。
- `massing`：城市线外壳改 `pavilion_glass`（uv 0.18），屋面用同一组三金属屋面变体。

## 验收（city_c3，seed 3004）

- 生成/编译：`_r571k_c3\gen\city_c3.bsp` 37,211,588 B，vvis 25.6s / vrad 159.1s（`gen\stage_logs\stage_compile_report.json`）。
- 视觉探针：`_r571k_c3\visual_probe.json` — `VISUAL_PROBE_OK family=6 (glass/metal/ground/facade/interior/structure) roof: ridge=2 slope=2 mat=3`。
- NAV：复用本轮 harness 生成的 `navgen\city_c3.gen.nav`，按最终 BSP 重打补丁 `patched\city_c3.nav`（15,291,325 B），已部署到游戏目录。`nav_gate.json`：areas=8407、comps=77、main=97.03%（≥95% PASS）、outside=250（严口径连通块≤8 仍 FAIL，历史同口径不改阈值）。
- 门禁：`gate_r571k.json` / `.results.json` — QUALITY_SCORE=85（nav25 mat20 expo15 door15 vrad10 roof0），**PASS 21 / NOT_MET 0 / UNKNOWN 1 / INFO 1**；roof_form 由三屋面 VMT 修复为 PASS；唯一 UNKNOWN 为 `roof.flat_ratio`（qprobe 缺失未装，不伪造）。mat.dominant 14.89%、top3 44.01%、distinct 34、door_clear 56.0u（3 门）、fog 0.948/0.575/0.85、family 6、facade_coverage 96%（24/25 栋）。
- 实拍（最终三屋面版）：`shots\facade5k2\` 5/5 ok（整组 mean 101.8，最暗 75.08，worst 过曝 0.97%）；`shots\groundk2\` 3/3 ok。联络表 `preview\contact_facade_k2.jpg`、`preview\contact_ground_k2.jpg`。目检：hero 左侧低层为蓝灰玻璃亭 + 深灰金属屋面，透出室内暖光与陈设；east 三栋小楼与背景体量同为玻璃亭 + 深色屋顶，无花格砖墙；tower 落地玻璃幕墙与玻璃廊桥保持 R571j 效果。
- 城中心探针 `r564_city_probe.py`：`city_probe_r571k.md` — 14 PASS / 2 FAIL（P10 gate_full 因 qprobe 缺失卡 85；P11 电梯实拍本轮 off UNKNOWN），与 R571j 同口径无回归；not_met=0。

## 未完成 / 下一步

- c1/c2 尚未用 R571k 代码重建（游戏目录仍为 R571j 正式版），随后同样跑编译/NAV/实拍/gate。
- qprobe/navtool 缺失导致 gate 85 与 roof.flat_ratio UNKNOWN、P10 恒 FAIL，属已知工具缺口，不改阈值。
- 216 机位 plan 与 P11 电梯实拍序列仍未做。