# -*- coding: utf-8 -*-
"""把 R554 报告的第 7/8 节追加进去（PowerShell 的 Add-Content 不吃管道，改用 Python 追加）。"""

APPENDIX = """

## 7. 试过一条更强的判据：视线落点辐照度（未达标，如实记账）

**动机**：第 2 节证明了"可走面到最近灯距离"抓不住黑帧。于是按"看得见的表面有没有被打到光"重做：

- 新工具 `tool\\lightprobe\\raycast_irr.py`：解析 brush 每张面的平面 (n,d) + 材质，
  XY 512u 空间哈希 + 2D DDA，射线对凸多面体做**面级裁剪求交**（不是 AABB，能给出命中面与法线）
- 每个机位按拍摄计划 json 里的真实 yaw/pitch 铺 12×7 网格射线，拿落点 P / 法线 N
- 落点辐照度 = 太阳（含射线遮挡 + N·L）+ 环境常数 + 全部点光源（线性衰减 + N·L）

**验证（pin8 的 132 帧，全部有实拍 mean 当 ground truth）**：

| 量 | 结果 |
|---|---|
| 与实拍 mean 的 Pearson r | **0.495** |
| 15 张黑帧的点光项 E_pt | **全部 ≤ 10.2；14 张 ≤ 3.3；10 张 ≈ 0** |
| 只用太阳+点光两项判黑（τ_sun<5, τ_pt<15） | 命中 **15/15**，但误判 **63** 帧 |
| 线性标定 obs≈a·pred+b | a=0.2744, b=69.02, RMSE 34.5，地板值 76.7，比阈值还高 → 直接失效 |

**结论（三条，都是实测）**：

1. **黑帧的物理成因确定**：那 15 帧的可见表面既没太阳、也没有任何灯在其 `_distance` 内，
   E_pt≈0 是硬证据。R554 的判断（覆盖真空、不是曝光）成立。
2. **但辐照度还不能当硬闸门**：模型与实拍 r 只有 0.495，误判 63 帧（那些帧实测 40–60，只是偏暗）。
   根因是曝光 0.6 + tonemap 两条把辐射量非线形压缩，线性标定必然失配。
   → 在把 tonemap 曲线拟合进来之前，这条判据只能当 informational，不能进 `gate.ps1`。
3. 现阶段能扛住的判据只有一条，且很朴素：
   **"每个机位的视线落点必须在某个灯的 reach 内"**（7 个黑帧机位：pin9 命中 4/7、pin9b 7/7）。
   召回 15/15，代价是把偏暗帧也算进来——对补光是安全方向，但对"闸门零误判"不够。

## 8. 交付物清单

| 文件 | 说明 |
|---|---|
| `_r534_wedge_wall_pin9\\golden_medium_wall_pin9.vmf` | R554 正件（21 路网灯 + 6 兜底灯 30→20 无限远） |
| `_r534_wedge_wall_pin9\\light_coverage.json` | R554 要求的覆盖自检（含 limitation / cam_coverage / observed_dark） |
| `_r534_wedge_wall_pin9b\\golden_medium_wall_pin9b.vmf` | 备选件（外围 1100u 网格 40 盏，7/7 黑帧机位进 reach），未采纳 |
| `_r534_wedge_wall_pin9b\\surface_coverage.json` | pin9b 补充数据 |
| `tool\\lightprobe\\raycast_irr.py` | 面级射线求交 + 辐照度（可复用） |
| `tool\\lightprobe\\_r554_irr_validate.py` / `_r554_pt_gate.py` / `_r554_2term.py` | 判据验证链 |
| `_r534_wedge_wall_pin8\\pt_gate_pin8.json` / `irr_validate.json` | 132 帧逐帧 pred/obs/E_pt 明细 |
"""

p = r"D:\L4D2_Work\repo\reports\r554_light_coverage.md"
txt = open(p, encoding="utf-8").read()
if "## 7. 试过一条更强的判据" not in txt:
    open(p, "a", encoding="utf-8").write(APPENDIX)
    print("已追加第 7/8 节")
else:
    print("已存在，跳过")
print("总字数", len(open(p, encoding="utf-8").read()))