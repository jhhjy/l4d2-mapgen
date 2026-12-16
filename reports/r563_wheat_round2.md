# R563 第二轮 wheat 线（农场）：屋顶/谷仓/双窗验证 + 平地全黑 A/B 续 + 过曝

日期：2026-12-16（第二轮多线收口）
范围：wheat_c1/c2/c3（farm，种子 2031/2032/2033）

---

## 1. 屋顶/谷仓/双窗改动：编译验证通过（之前 _r563_final 是旧产物）

**关键事实**：`repo\tool\coord2map.mjs` 的 mtime 是 **16:34**，而 `_r563_final\wheat_c1\wheat_c1.vmf` 生成于 **13:56**、
`wheat_c3.vmf` 生成于 **14:19** → 批跑里的三张 wheat 根本没带上 16:34 才写的农场屋顶/谷仓/双窗改动。

用当前生成器重跑 wheat_c1（同参数：`--center 22.817,108.3665 --radius 120 --seed 2031 --name wheat_c1 --no-osm --out gen --no-compile --terrain proc --flat-ground --farm --street-world`）
→ `tool\build.ps1` → `tool\gate.ps1` 静态门禁：

| 判据 | 旧产物（_r563_final\wheat_c1\gate_full） | 新产物（_r563_recheck\wheat_new\gate_static） |
|---|---|---|
| roof.flat_ratio<=5% | NOT_MET 100.00% / 18 张可走面 / 3,247,187 u² | **PASS 0.00% / 0 张可走面 / 3,799,209 u²** |
| visual.family_ok>=5 | NOT_MET 4 类 (ground/wall/roof/nature) | **PASS 5 类 (ground/wall/roof/glass/nature)** |
| visual.roof_form(ridge>=2/slope>=2/mat>=3) | NOT_MET ridge=0 slope=2 mat=2 | **PASS ridge=2 slope=3 mat=4** |
| 静态门禁合计 | PASS 13 / NOT_MET 2 / UNKNOWN 5 | PASS 19 / NOT_MET 1 / UNKNOWN 3 |

剩余 NOT_MET 只有 `light.brush_luma`（零 96.8% / 面均亮 6.5 / 2922 面），即平地全黑那一条；3 个 UNKNOWN 是没跑 nav 与实拍。

证据：`D:\L4D2_Work\_r563_recheck\wheat_new\gate_static.results.json`（vmf/bsp/vbsp/vvis/vrad 日志在同目录）。

> 备注：同目录第一次跑 gate 时报 `geometry.door_clear>=56±0.5u` min=40.0u / 2 门，是因为我漏拷 `wheat_c1.gen.stats.json`
> （gate 在无 gen.stats 时退到 qprobe 纯门洞量法，两个 prop_door_rotating 量到 40/104）。补上 gen.stats 后即按
> 权威口径 doorClearWidth=56 PASS。**不是回归**。

---

## 2. 平地全黑续查：四组 A/B（全部落盘在 `D:\L4D2_Work\_r563_recheck\`）

基线：`_r563_final\wheat_c1\wheat_c1.bsp` LDR lightdata 非零 **3.36%**；vrad 日志 `Bounce #1 added RGB(1, 1, 1)`、`27 direct lights`。

| # | 实验 | 目录 | lightdata 非零 | 结论 |
|---|---|---|---|---|
| A | 顶面换 city 的 blend 材质：`nature/ground_grass02`(4123 处)→`concrete/blend_sidewalk_01`，`nature/dirt_ext_01`(4304 处)→`concrete/blend_concrete_01`（hay001 119 处保留） | `wheat_mat\` | **3.8%** | 材质路径不是杠杆 |
| B | light_environment + shadow_control 整块换成 city_c1 的（pitch -50 / angles 0 0 0 / _light 255 240 210 185 / _ambient 130 140 155 141） | `wheat_new\wheat_le.*` | **2.7%**，Bounce #1 仍 RGB(1,1,1) | 不是实体参数（仰角/方位/色/强度/环境光）的锅 |
| C | **去掉 --flat-ground**、其余同（含新屋顶），`--terrain proc --farm --street-world` | `wheat_nf\` | **85.0%**，Bounce #1 RGB(1636513,1166192,692048) | **平地（--flat-ground）才是触发器**；新屋顶/谷仓/双窗改动无罪 |
| D | （上一轮）pitch -45 / _ambient 500 / angles 135 三个单变量 A/B | `wheat_pitch45\ wheat_amb\ wheat_yaw135\` | 3.3% / 2.8% / 3.3% | 同 B |

### 本轮补齐的对照事实（都离线读 BSP / vrad 日志）

- vrad：wheat 平地 27 direct lights（旧非平地 wheat 也是 27，但 Bounce #1 = RGB(1592234,1125786,665384)），
  平地版 `Bounce #1 = RGB(1,1,1)` → **直接光整体没有落地**，不是"只剩点光"的量级问题。
- 平地 vrad 日志独有 `zero area child patch` 232 次（city 0 次；旧非平地 wheat 也有若干）——暂记未定性。
- skybox 完全一致：三图 `Tools/toolsskybox` 材质引用 2994 次、texinfo flags 0x404、巨型笔刷 12 个逐条同参数
  （`probe_texflags.py`、`probe_bigbrush.py`）；`skyname` 都是 `sky_l4d_c1_2_hdr`。
- leaf 查询（`probe_leafq.py`）：wheat 平地 (1000,1000,600)/(0,0,600)/(1000,1000,1000) 落在 leaf 491，contents=0、cluster=236；
  city 平地同点 contents=0、cluster=462 → 叶子本身不是 solid、也有 cluster。
- city_c1 也是 `--flat-ground` 且亮（lightdata 86.7%）→ **不是"平地"一律黑，是 farm+平地**。
- 平地 vs 非平地两份 VMF 结构逐项相同（`diff_flat_nf.py`）：world solids 都是 **971**、材质直方图逐条相等、
  实体类计数逐条相等 → **唯一差异就是地形顶点高度**（平地全 443 vs 起伏 326..651）；
  22 块 hay001 田野板结构也相同（平地 z 439..447 贴着 443 地面；非平地跟着地形 z 326..651），
  两者 lightmapscale 分布也相同（16:23328 / 32:6094 / 8:224）→ 排除了 lightmap 16 与田野板结构是差异源。

### 未决（留给下一轮，按顺序做）

1. 读 terrain 模块 `heights.build()` 的平地分支（`topFor` 池 6 材质、`lightmap: opt.farm?16:undefined`），
   对照 city（无 farm lightmap=16）→ 试"farm 去掉 lightmap:16"的最小 A/B。
2. 用 `diff_vmfs.py` 逐条比 `wheat_new\wheat_c1.vmf`（平地）与 `wheat_nf\wheat_c1.vmf`（非平地）的世界笔刷差集，
   看平地多/少哪些笔刷（尤其地表 443 附近 hay001 板、田块板）。
3. 若仍无解：把 wheat 的 `--flat-ground` 改为"把地形起伏压小（±2u）而非归零"，即回到 85% 亮的形态再收 nav。

---

## 3. wheat_c3 过曝 25.32%

`shots_b1_score.json`：36 帧里 **只有 1 帧** over>0.25 —— `wheat_c3_shot_D6_b_275.0_-4375.0_507.0_后.png` over=0.2532（阈值 0.25）；
第二高 0.1733（D1_b）、0.1427（D3_b）。wheat_c1 最亮 0.1088、wheat_c2 0.1851（都过）。

同三张图的暗帧全部是 `*_d`（朝下看地面，mean 4.5~29.4）与个别 `_l/_f`——**与平地全黑同源**：
画面大半是黑地面 → 自动曝光把增益拉满 → 朝天的 `_b` 帧被顶到过曝。
判定：**过曝是平地全黑的镜像，不单独修**；平地照明修好后重拍再复评（预期同步回落）。

---

## 4. 复现命令

```powershell
cd D:\L4D2_Work\repo
node tool/coord2map.mjs --center 22.817,108.3665 --radius 120 --seed 2031 --name wheat_c1 --no-osm --out D:\L4D2_Work\_r563_recheck\wheat_new\gen --no-compile --terrain proc --flat-ground --farm --street-world
# 去掉 --flat-ground 即 85% 亮对照
powershell -NoProfile -ExecutionPolicy Bypass -File tool\build.ps1 -Vmf <vmf> -OutDir <dir> -Name wheat_c1
powershell -NoProfile -ExecutionPolicy Bypass -File tool\gate.ps1 -Vmf <vmf> -Bsp <bsp> -VbspLog <vbsp.log> -VvisLog <vvis.log> -VradLog <vrad.log> -Json <gate_static.json>
```