# _r534_wedge_wall —— 首图修版（材质 + 光照 + 雾，四合一）

**唯一权威 VMF：`golden_medium_wall.vmf`（7,754,585 B / 4,558 solids / dispinfo 0）**

编译口归引擎线：

```
powershell -NoProfile -File tool\build.ps1 -Vmf "D:\L4D2_Work\_r526\pending\_r534_wedge_wall\golden_medium_wall.vmf" -OutDir "D:\L4D2_Work\_r526\pending\_r534_wedge_wall" -Name golden_medium_wall
```

不加 `-NoRad`。**必须重烘 LIGHTING**：albedo 变了，bounce 会变，复用旧 BSP 光图测出来的白墙亮度是假的。

## 四项改动（相对 `_r534_wedge_fix`）

| # | 项 | 旧 | 新 |
|---|---|---|---|
| 1 | `light_environment._light` / `_lightHDR` | `255 222 170 600` | `255 222 170 450` |
| 2 | `env_fog_controller` | fogstart 1276 / fogend 4252 / farz 6378 | **1900 / 6000 / 7200**（maxdensity 0.85 不动） |
| 3 | 191 个点光源（149 light + 42 light_spot）`_light` 亮度 | 70–320 | **×0.45 → 31–144**（整数四舍五入，下限 1，绝不灭灯） |
| 4 | 立面材质 `concrete/cinderwall02` | 5,912 面引用 | **全部替换，残留 0** |

材质分配（R538-1 裁定）：

| 去向 | 目标材质（实测亮度） | 适用 solid | 竖直面数 |
|---|---|---|---|
| 矮楼/裙房 | `coord2map/brick`（120.1） | 顶部 z ≤ 460 且无勒脚/底商材质 | 2,944 |
| 高楼主体 / world 结构 | `coord2map/facade_concrete`（159.3） | 其余 | 2,424 |

分界 460 来自实测：白盒普查里矮楼顶 z = 173–427、高楼顶 z = 649–984，中间 222u 空档。
**brick 只落在 z ≤ 460 的 solid 上，一栋高楼都没铺砖。**

## 必须知会：换 brick 的面做了 UV 密度校正（scale 0.25 → 1.0）

- `cinderwall02` 在本图主导 uaxis/vaxis **scale = 0.25**（4,592 面）；`coord2map/brick` 在本图主导 **scale = 1.0**（480 面，勒脚）。
- `coord2map` 系列 VTF 实测 **256×256**（103 字节头 + 单级 RGBA 262,144 B = 256²×4）。
- 于是 scale 0.25 时一张 256px 砖图要铺满 **1,024u ≈ 26m** —— 砖缝在 26m 尺度上等于消失。**这同时解释了"白墙零纹理"的一半**：`cinderwall02` 就算纹理正常，被拉到 26m 一块也只剩一层灰白。
- 本版对判给 brick 的**竖直面**把 scale 改 1.0、offset 同比 ×4（贴图零点不动，接缝相位不漂）：**2,816 面**已校，128 个非竖直面未动。`facade_concrete` 保持原 scale（本图它本来就以 0.25 为主，688 面）。

如果引擎线认为 UV 校正不该混进这一版，单独回退这一个数即可（`make_wall_variant.py` 里 `SCALE_OLD/SCALE_NEW`），材质与光照不受影响。

## 待验证（不是已知结论）

- `tile/yellow02` 在本图有 8 块 6u 厚、47×98–200 的薄竖板，材质偏黄，**换材质后会和 brick 撞色**（brick 本身已偏黄饱和）。R538 实拍如果看到"黄里套黄"的柱子，就是它。
- D1 右视那块纯白矩形**未定位到实体**：落点带（-700,-2150,500）±500u 内 12 个 brush 全是 cinder/nodraw/sidewalk，没有独立白材质面。最可能是**该砖楼旁残留的 cinder 小面**（本版 cinder 已归零，会自动消失）；若不是，则属 stock 玻璃/金属高光，本版未动。**这是疑似，未证实。**
## 编译时序警告（重要）

引擎线在 **13:22:37** 起编，而当前 VMF 是 **13:23:33** 写出的（比开编晚 56 秒）。
所以现有的 `golden_medium_wall.bsp`（21,767,136 B / 13:24:41）对应的是 **13:22 那一版 VMF**：

- 四项改动、材质分配、点光 ×0.45、UV 校正（scale 0.25→1.0）**都已包含**；
- 唯一差异：那一版把 UV 校正也套到了 **208 个非竖直面**（矮楼块的顶/底面，材质判给 brick 的 solid 上下盖），
  当前版只校正竖直面（2,816 面），非竖直面保留原 scale。
- 这 208 面不在可视立面（被屋顶 brush 覆盖或朝内），**画面判断不受影响**；要严格对齐就只重跑 vbsp+vvis+vrad（约 2 分钟）。
- **LIGHTING 已经是换过 albedo 之后烘的**（vrad 读的是本次 vbsp 产物），不是旧光图复刻 —— 这一点可以放心。
- 但 R538 的 6 点复核如果要在"和旧图完全同一套 UV 假设"下比，请以上面这条差异为准记录。
