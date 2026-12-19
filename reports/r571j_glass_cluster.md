# R571j — 城市中心 6 栋配楼去烘焙贴图化：真透明玻璃幕墙 + 层间带/竖肋 + 内芯灯光

日期：2026-12-20
范围：`tool/lib/city_center.mjs`（只改配景高层模块，不动主塔、塔内、NAV 几何）

## 1. 用户指令 / 主代理裁定

- **用户指令**：楼的外部要更真实、不要像贴图；更多使用玻璃材质（落地窗/玻璃廊桥/幕墙）；city 要有真正的城市中心感；安全门修复保留；R564 起只本地 commit、不 push。
- **主代理裁定**（质量优先）：
  1. R571j 第一版把配楼墙面从官方烘焙窗格贴图换成 `coord2map/window_glass`，实拍后发现该 VMT 是不透明 LightmappedGeneric（没有 `$translucent`），立面仍像一张烘焙幕墙贴图，判定 **不达标、整版作废**（旧证据保留在 `_r571j_c3\shots\facade5k`，不发布）。
  2. 第二版改用主塔同款 **`coord2map/curtain_glass`**（`$translucent 1` + `$nocull 1` + phong/envmap，真透明），并配真实三维构件：深灰 `tower_clad` 层间带、退台腰线、四角/中竖肋、玻璃后深色内芯与室内冷白灯带，形成可读的幕墙进深，而不是贴图盒。
  3. 单图笔刷预算 8192 未破：c1 8039 / c2 7899 / c3 7879；无重复平面、无越界坐标。

## 2. 改动内容（`tool/lib/city_center.mjs`）

- `sideMats`：配楼主塔四壁 → `coord2map/curtain_glass`（uv 0.18；`$translucent 1` 真透明），替代 R571 遗留的 `buildings/composite003/005/007`、`facade_concrete`、不透明 `window_glass` 整面墙。
- 新增 `bandMats`（`tower_clad`，uv 0.075）：每 288u（≈6.86m）一道深灰铝板层间带，外凸 7u；退台腰线 1 道（外凸 9u）；上段（0.78 倍平面）同步设带。
- 新增竖肋：上段四角铝肋（22×22）通高；下段南北/东西四面各 2 根中竖肋（外凸 5u），呼应 T1 的竖向幕墙语言。
- 新增玻璃后深色内芯：按上段平面内缩 88u（下段形成约 119u 进深腔），`tower_clad` 材质；每层板位藏一圈 `tower_win_lit_cool` 冷白灯带（unlit），夜里透过真玻璃透出楼层光。
- 配楼统计 `brushEstimate` 由 10/26 更新为 36/栋，`method` 改为 `R571j-city-center-cluster(glass curtain + band/fins + beacon) + plaza-furniture`。
- 保留：主塔（T1）R571g/h/i 成果、R572 安全门落地修复、广场家具/灯光、全部确定性（不消耗 rng）。

## 3. 全链验证（三图均重新生成 → 编译 → 夹具编译 → 引擎 NAV → bsp_size 对齐 → 部署 → 实拍 → gate）

统一参数：`--center 22.817,108.3665 --radius 120 --no-osm --terrain proc --flat-ground --curbs --crosswalks`，seed：c1=2001 / c2=2002 / c3=3004；实拍 `-FirstSec 72 -StepSec 12 -OffsetSec 3`，5 站 plan `_r571_c3\plan_facade5.json`（c3 另加拍地面 3 站 `plan_groundg.json`）。

| 地图 | solids | faces | BSP bytes | NAV bytes | areas | comps | main areas | main% | outside | gate | 5 站实拍 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| city_c1 | 8039 | 47962 | 39,335,828 | 15,438,663 | 8352 | 71 | 8103 | 97.02% | 249 | 85（21 PASS / 0 NOT_MET / 1 UNKNOWN） | 5/5 ok |
| city_c2 | 7899 | 47122 | 38,220,156 | 15,054,114 | 8312 | 75 | 8077 | 97.17% | 235 | 85（21 PASS / 0 NOT_MET / 1 UNKNOWN） | 5/5 ok |
| city_c3 | 7879 | 47002 | 38,256,152 | 14,671,507 | 8452 | 75 | 8221 | 97.27% | 231 | 85（21 PASS / 0 NOT_MET / 1 UNKNOWN） | 5/5 ok |

- 三图 `brushAudit`：`dupPlanes=0 / boundsOut=0 / badIds=[]`；vbsp 仅历史性 `Fell out of small block heap!` 提示，无致命错误；vrad `parallel` 警告 0。
- NAV 主连通率均 ≥95%（≥0.97）；`r494_nav_gate.py` 按默认 comps≤8 严口径仍如实记录 FAIL（孤立 71–75 块，历史同口径，未改阈值）。
- c3 `r564_city_probe.py`：PASS 14 / UNKNOWN 1（P11 电梯实拍未拍，`--elev-probe off`）/ FAIL 1（P10 gate=85<100，qprobe/navtool 缺失历史遗留，未改阈值）；**X3 PASS**：主分量覆盖 9/9 层含天台。
- 实拍曝光（R571j2 定版）：
  - c1：hero 96.7 / south 89.0 / F8西 95.0 / 廊桥内 56.4（暗 43%，旧机位朝暗侧，历史同位置）/ 东高空 129.1，过曝 ≤4%，5/5 ok。
  - c2：hero 105.9 / south 106.0 / F8西 60.3 / 廊桥内 117.4 / 东高空 108.8，过曝 ≤3%，5/5 ok；廊桥内仍为旧机位朝下（历史遗留，非几何破损）。
  - c3：hero 117.7 / south 109.3 / F8西 75.6 / 廊桥内 95.2 / 东高空 116.3，过曝 ≤3%，5/5 ok；地面 3 站：facade_close 57.2 / entrance_ext 100.9 / plaza_ground 106.5，全部 ok。

## 4. 目检结论（实拍图）

- 主塔（T1）保持深灰结构幕墙：外部可见蓝灰反射、楼板与室内进深；F8 观景层落地窗透出室外天际线；首层通高橱窗后可见精装大堂。
- 配楼由“烘焙窗格贴图盒”变为**浅蓝灰真透明幕墙塔**：层间深色铝带、竖向铝肋清晰，透过玻璃可见内芯与室内冷白灯带，东高空/南仰视/广场入口三视角均能读出玻璃幕墙质感；与 T1 深灰网格形成主次分明、亮暗有对比的城市中心天际线。
- 已知遗留（非本轮机改）：
  - 城市街区普通楼仍使用 `facade_tile/facade_concrete + window_glass` 的墙带/窗带式立面（实拍左下低层为其中之一），下一步 R571k 候选：现代玻璃/金属立面替换或街区界面整饰。
  - c1 廊桥内机位偏暗、c2 廊桥内机位朝下，是旧 plan 坐标问题；c3 廊桥内正常。
  - qprobe/navtool 缺失导致 gate 卡 85 / roof.flat_ratio UNKNOWN；P11 电梯序列未拍；216 机位 plan 未重算。

## 5. 证据路径

- 代码：`D:\L4D2_Work\repo\tool\lib\city_center.mjs`
- 生成/编译/NAV：`D:\L4D2_Work\_r571j_c{1,2,3}\gen\`（`city_cN.vmf/.bsp/.gen.stats.json/stage_logs/`、`navgen/`、`patched/`）
- 门禁/NAV/探针：`D:\L4D2_Work\_r571j_c{1,2,3}\gate_r571j.json`、`nav_gate.json`、`nav_polys.json`；c3 另有 `nav_stats.json`、`city_probe_r571j.json/.md`
- 实拍：`D:\L4D2_Work\_r571j_c1\shots\facade5j`、`_r571j_c2\shots\facade5j`、`_r571j_c3\shots\facade5j2`、`_r571j_c3\shots\groundj2`
- 联络表：`_r571j_c1\preview\contact_facade5j.jpg`、`_r571j_c2\preview\contact_facade5j.jpg`、`_r571j_c3\preview\contact_facade5j2.jpg`、`_r571j_c3\preview\contact_groundj2.jpg`
- 作废对照（不发布）：`_r571j_c3\shots\facade5j`（部署名写错，5 张全是出生点）、`_r571j_c3\shots\facade5k`（R571j v1 不透明 `window_glass` 版）
- 游戏目录已部署：`sgmb_city_c1/c2/c3.bsp/.nav` 为 R571j 定版