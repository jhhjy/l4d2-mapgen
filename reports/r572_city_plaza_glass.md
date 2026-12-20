# R572 — city 城市中心感精修（广场新石材 + 楼体增高 + 入口抬高）

日期：2026-12-20。范围：`city_c1/c2/c3`（seed 2001/2002/3004）三图全部重建并全链验收。
本轮全部改动仅本地提交，不 push GitHub。

## 一、改动内容（用户要求 → 主代理裁定落地）

| 项 | 改动 | 位置 |
|---|---|---|
| 广场地面脏花斑 | 新程序化冷灰花岗岩大板 `ground_plaza_city`（4×4 格、基准 150、4px 深缝）与暖灰小铺石 `ground_plaza_city_b`（8×8、基准 166、2px 细缝），替换城市线人行道/广场旧红砖池；塔基外圈与坡裙顶面同步换新石材（橙色花斑真正来源） | `tool/r572_plaza_vtf.py`、`tool/coord2map.mjs`、`tool/lib/city_tower.mjs` |
| 配景楼太矮、城市中心感弱 | `synthHouse` 城市线抬到 4–8 层（按格坐标哈希，不耗 rng，确定性不变）；背景 `massing` 由 3–8 层抬到 5–14 层；室内灯由单灯改每 420u 一盏多高度布灯 | `tool/coord2map.mjs` |
| 玻璃里露红砖竖带/砖腰线 | 城市线女儿墙/腰线 `trimMats` 与竖向分格带换 `tower_clad`（深灰砂纹铝，uv 0.075） | `tool/coord2map.mjs` |
| 远景屋面金/银格反光 | `metal_roof_slate.vmt` 重写：贴图改 `tower_clad/_n`，`surfaceprop metal`、phong 10/0.1、冷灰 phongtint、envmap 冷灰，去 `coord2map/roof` 格纹 | `materials/coord2map/metal_roof_slate.vmt` |
| 主入口门洞与雨棚太矮压抑 | 门洞净高 72u → **144u（3.66m）**；雨棚由 z 100–114 抬到 **z 200–216（约 5.1m）**，外沿封边梁 196–224、玻璃顶 216–222、钢柱 0–200、暖灯 z 188 | `tool/lib/city_tower.mjs`（buildRealFacade ①/⑧） |
| 编译上限坑记录 | 尝试腰线每 2 层加密触发 `nummapbrushes == MAX_MAP_BRUSHES`，回退每 8 层并在代码留中文注释 | `tool/coord2map.mjs` |

## 二、编译与体积

- 生成命令：`node tool/coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 3004 --name city_c3 --no-osm --out D:\L4D2_Work\_r572_c3\gen --no-compile --terrain proc --flat-ground --curbs --crosswalks`
- 最终 BSP：`D:\L4D2_Work\_r572_c3\gen\city_c3.bsp` **40,339,184 B**（vbsp 7.1s / vvis 26.2s / vrad 204.7s）。
- 日志：`D:\L4D2_Work\_r572_c3\gen\stage_logs\vbsp_city_c3.log`、`vvis_city_c3.log`、`vrad_city_c3.log.both`（`.err` 均为 0 字节，`parallelLines=0`）。
- 视觉探针：`D:\L4D2_Work\_r572_c3\visual_probe.json`（`VISUAL_PROBE_OK family=6`）。

## 三、NAV

- 夹具：`D:\L4D2_Work\_r572_c3\navharness\city_c3.bsp` → `NAVHARNESS_OK=True`。
- 补丁后 NAV：`D:\L4D2_Work\_r572_c3\gen\patched\city_c3.nav`（15,723,142 B）。
- 连通性（`D:\L4D2_Work\_r572_c3\nav_gate.json` / `nav_stats.json`）：
  - areas **8377**，components **76**，main **97.21%**（≥95% ✓），outside_main **234**。
  - 注：`r494_nav_gate.py` 严口径连通块 ≤8 仍 FAIL（历史遗留，不改阈值）。

## 四、门禁与城市探针

- Gate（`D:\L4D2_Work\_r572_c3\gate_r572.json`、`gate_r572.results.json`）：
  - **QUALITY_SCORE = 85 / 100**（nav 25 / mat 20 / expo 15 / door 15 / vrad 10 / roof 0）。
  - **PASS 21 / NOT_MET 0 / UNKNOWN 1 / INFO 1**；UNKNOWN 为 `roof.flat_ratio`（qprobe 缺失，不伪造）。
- 城市探针（`city_probe_r572.json` / `.md`）：**14 PASS / 1 FAIL / 1 UNKNOWN**。
  - FAIL：P10 导航连通 + gate_full（gate 85 分，非几何问题）。
  - UNKNOWN：P11 电梯实拍序列（elev-probe off，已知遗留）。
- 实拍（全部经 `tool/capture-game.ps1` 链，verify BSP 注相机后拍，拍完恢复正式 BSP/NAV 到 `sgmb_city_c3`）：
  - 立面 5 站：`D:\L4D2_Work\_r572_c3\shots\facade5k\`（5/5 ok，亮度 122.5 / 109.5 / 75.6 / 80.7 / 111.0）。
  - 地面 3 站：`D:\L4D2_Work\_r572_c3\shots\groundk\`（3/3 ok，亮度 57.0 / 103.2 / 111.9）。
  - 入口预览：`D:\L4D2_Work\_r572_c3\preview\p6_entry2.jpg`（抬高后 5.1m 雨棚 + 3.66m 门洞）；总览 `p6_hero.jpg` / `p6_east.jpg`。
  - 联络表：`D:\L4D2_Work\_r572_c3\preview\contact_facade_r572.jpg`、`contact_ground_r572.jpg`。
- 目检结论：广场地面花斑消失、改为干净浅暖色大板；背景楼抬高层数后形成玻璃塔楼天际线；主入口雨棚抬高到约 5.1m 后不再压抑，两根钢柱与玻璃顶完整；F1 玻璃后可见木格栅与蓝色大堂。

## 五、部署与遗留

- 已部署正式版：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\sgmb_city_c3.bsp` + `.nav`（与 `gen\city_c3.bsp` / `gen\patched\city_c3.nav` 一致）。
- 游戏材质目录已同步：`ground_plaza_city.{vmt,vtf}`、`ground_plaza_city_b.{vmt,vtf}`、`metal_roof_slate.vmt`。
- 三图部署一致性已用 MD5 核对：`sgmb_city_c1/c2/c3` 的 bsp/nav 与 R572 正式产物全部 `MATCH`。
- 遗留：qprobe/navtool 缺失致 85 分与 roof UNKNOWN；P11 电梯实拍未拍；216 机位 plan 未重算。

## 五-B、city_c1 / city_c2 同步结果（同代码、同流程）

| 图 | BSP (B) | NAV areas / comps / main% / outside | Gate | 城市探针 | 实拍 | 证据目录 |
|---|---|---|---|---|---|---|
| city_c1 | 41,607,024 | 8473 / 73 / **97.33%** / 226 | 85 分，21 PASS / 0 NOT_MET / 1 UNKNOWN | 14 PASS / 1 FAIL / 1 UNKNOWN | 立面 5/5、地面 3/3 | `D:\L4D2_Work\_r572_c1\` |
| city_c2 | 38,791,356 | 8275 / 72 / **97.26%** / 227 | 85 分，21 PASS / 0 NOT_MET / 1 UNKNOWN | 14 PASS / 1 FAIL / 1 UNKNOWN | 立面 5/5、地面 3/3 | `D:\L4D2_Work\_r572_c2\` |
| city_c3 | 40,339,184 | 8377 / 76 / **97.21%** / 234 | 85 分，21 PASS / 0 NOT_MET / 1 UNKNOWN | 14 PASS / 1 FAIL / 1 UNKNOWN | 立面 5/5、地面 3/3 | `D:\L4D2_Work\_r572_c3\` |

- c1/c2 联络表（8 站合集）：`D:\L4D2_Work\_r572_c1\preview\contact_all_r572.jpg`、`D:\L4D2_Work\_r572_c2\preview\contact_all_r572.jpg`。
- 目检：三图均为干净浅暖色大板广场、抬高后的 5.1m 入口雨棚与两根钢柱、深灰收边玻璃塔楼；c1/c2 未出现旧橙色花斑。

## 六、信心指数

9/10（三图全链证据齐全；已知 UNKNOWN/遗留均已如实标注）。