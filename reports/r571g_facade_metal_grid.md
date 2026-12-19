# R571g：塔楼幕墙深石墨金属网格 + 玻璃通透度再平衡

日期：2026-12-19 夜（R564-city 精修周期，仅本地 commit，不 push）

## 1. 动机（目检证据）

- R571f 后 `contact_facade5.jpg` 显示东立面确已整面蓝灰玻璃幕墙，但 hero/south 仰视仍像
  「浅色混凝土骨架」：四个转角 112×112 巨柱、竖肋、竹节腰线、9F+ 装饰楼板都是浅米灰材料，
  暖色黄昏光下与玻璃反差不足，城市中心玻璃塔楼感不够。
- 室内 F8 西侧（`glass_f8_w`）看外景略偏浅，玻璃 alpha 均值 87（约 34%），从室外仰视通透过头，
  楼层亮色天花/楼板直接抢镜。

## 2. 本轮改动

### 2.1 玻璃材质 `tool/make_r571_glass.py`
- RGB 系数略提亮为深蓝灰：`0.13/0.20/0.29 * grad` + 分带；alpha 基线 `0.30 → 0.42`，
  clip 范围 `0.34–0.60`（原 `0.22–0.48`）。
- 实测 VTF：1024² RGBA8888，alpha 均值 **117.8**（min 103 / max 143，约 46%），
  仍为 `VTFFlags.EIGHTBITALPHA` + VMT `$translucent 1 / $nocull 1`，从室内可清楚透视外景。
- 4 站试拍：`D:\L4D2_Work\_r571_c3\shots\glass4`，联络表 `_r571_c3\preview\contact_glass4.jpg`。

### 2.2 新材质「深炭灰石墨铝板」`coord2map/tower_clad`
- 新增 `tool/make_r571g_clad.py`：程序化生成 1024² 深炭灰板（竖向拉丝 + 2×2 大板分缝 +
  冷调石墨色），法线为未压缩切线空间；VMT 为金属 + envmap（phong 26 / boost 0.20）。
- 实测 albedo 亮度均值 **43.0**（0–255，min 15 / max 53），明显低于浅灰 `metal_panel`。
- 产物：`materials/coord2map/tower_clad.vmt`（入库）、`.vtf/_n.vtf`（.gitignore 忽略，已部署游戏目录）、
  `tower_clad_preview.png`。

### 2.3 立面几何 `tool/lib/city_tower.mjs`（`buildRealFacade`）
- 新增 `cladMats`（tower_clad，uv 0.075）；原 `facadeMats` 混凝土仅保留于受碰撞/密封需要的承重墙段。
- **层间窗槛墙 ④b**：在 z = 432/576/720/864/1152/1584/1872/2160 加 18u 高、外凸 6u 的深灰钢板带；
  北面 z=432 处按廊桥门洞 `[B.ix0-16, B.ix1+16]` 断开，避免封住 F3 玻璃廊桥入口。
- **转角巨柱**：4 根 112×112（0–2640）改深石墨包板。
- **9F–塔冠装饰区楼板**（4 道，z=1296/1584/1872/2160）改深灰包板，避免仰视透玻璃看到亮色天花。
- **竖肋 ⑤ 与腰线 ⑥**：全部改深石墨包板，与层间带统一为深色金属网格（塔冠 3 段退台/尖塔保留
  浅色铝材作为顶部亮部）。
- 生成器笔刷审计：c1 solids 7719 / c2 7579 / c3 7559，三图 `dupPlanes=0 boundsOut=0 maxCoord=5332.41`。
- 碰撞/NAV 影响：新增均为 func_detail 幕墙外皮装饰带，不改变可走面；三图 NAV 沿用 R571 生成结果，
  仅用 `tool/r512_nav_patch_bspsize.mjs` 对齐 `bsp_size`。

## 3. 三图重建与验收数据

| 图 | seed | solids | BSP bytes | NAV bytes | areas | comps | main% | outside | gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| city_c1 | 2001 | 7719 | 36,829,464 | 15,265,575 | 7885 | 62 | 98.0 | 155 | 85 分：PASS 21 / NOT_MET 0 / UNKNOWN 1 |
| city_c2 | 2002 | 7579 | 35,712,004 | 14,833,245 | 7822 | 66 | 98.2 | 141 | 85 分：PASS 21 / NOT_MET 0 / UNKNOWN 1 |
| city_c3 | 3004 | 7559 | 35,749,752 | 14,423,862 | 7964 | 66 | 98.3 | 137 | 85 分：PASS 21 / NOT_MET 0 / UNKNOWN 1 |

- 编译（`build_stage_compile.ps1`，vrad 回退 `-both`）：
  - c1：vbsp 6.9s / vvis 14.7s / vrad 135.8s
  - c2：vbsp 7.5s / vvis 13.7s / vrad 129.1s
  - c3：vbsp 6.5s / vvis 15.0s / vrad 123.8s（三轮目检迭代共编译 4 次）
- 门禁证据：
  - `D:\L4D2_Work\_r571g_c1\gate_r571g.json`、`...\nav_gate.json`
  - `D:\L4D2_Work\_r571g_c2\gate_r571g.json`、`...\nav_gate.json`
  - `D:\L4D2_Work\_r571g_c3\gate_r571g.json`、`...\nav_gate.json`
- 唯一 UNKNOWN 仍为 `roof.flat_ratio`（`D:\L4D2_Work\_r526\qprobe\qprobe.py` 缺失）；旧严口径
  `r494_nav_gate.py --comps 8` 因城市图 62–66 个装饰/室内孤立块判 FAIL，主连通率 98.0–98.3% ≥95% 达标（如实记录）。

## 4. 实拍证据（每图 5 站：hero / south / F8 西 / bridge 内 / east 高空）

- c3：`D:\L4D2_Work\_r571g_c3\shots\facade5c\`（R571j5_*.png），联络表
  `D:\L4D2_Work\_r571g_c3\preview\contact_j5.jpg`
- c1：`D:\L4D2_Work\_r571g_c1\shots\facade5\`，联络表 `_r571g_c1\preview\contact_facade5.jpg`
- c2：`D:\L4D2_Work\_r571g_c2\shots\facade5\`，联络表 `_r571g_c2\preview\contact_facade5.jpg`
- c3 迭代对照：`contact_facade5.jpg`（G571 浅灰）→ `contact_h5.jpg`（换 tower_clad 但上层楼板仍亮）
  → `contact_i5.jpg`（上层楼板改深）→ `contact_j5.jpg`（竖肋/腰线同改深，定版）。

### 目检结论（主代理裁定：定版保留 R571g）
1. east 高空：塔楼呈**整面深色金属网格 + 蓝灰玻璃**的现代玻璃塔楼，深色包板柱与玻璃反射层次清晰，
   彻底脱离「混凝土骨架」观感。
2. hero/south：深石墨巨柱、竖肋、层间带与玻璃统一；下层可进入楼层仍能透见亮色室内天花（真实办公室
   灯光感），上层装饰区不再出现大片米白楼板抢镜。
3. F8 西室内：可清楚看到天空与外部楼群，玻璃带蓝灰染色，亮度 75–87、暗部 ≤4%、过曝 0%，未变黑墙。
4. 廊桥内部：玻璃仍通透；c3 亮度 94.8 / 暗 0%；c1 `bridge_in` 暗 44%（画面大半为近邻建筑暗立面 +
   桥内阴影）与 R571 旧联络表 `contact_glass3_c1.jpg` 同机位一致，**不是 R571g 回归**；c2 该机位
   朝下看地面，为旧 plan 机位问题。两处需后续重排 `bridge_in` 机位（计划项）。

## 5. 部署状态

- 游戏目录 `...\left4dead2\maps\sgmb_city_c1/c2/c3.bsp/.nav` 已为 R571g 干净最终版（尺寸见上表）。
- `materials\coord2map\tower_clad.vmt/.vtf/_n.vtf` 已部署游戏目录；`curtain_glass.vtf/.vmt` 已更新为
  alpha 均值 117.8 版本。
- 本地 git commit（不 push）：见 `git log -1`。

## 6. 未完成 / 下一步

- 216 全量实拍 plan 仍为旧 `_r526` 塔心/路径口径，尚未按 R571 塔心重算；`plan_v6_b1..b5.json` 需重生成。
- `qprobe.py / navtool.py` 缺失，`roof.flat_ratio` 恒 UNKNOWN，质量分卡 85。
- c1/c2 `bridge_in` 机位重排（见上）；c3 `bridge_in` 正常可复用。
- 广场配楼 composite 仍偏白、街道界面密度可继续精修；city 周精修继续。