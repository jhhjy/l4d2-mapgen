# r563 wheat（farm）平地版 vrad 全黑 —— 离线根因勘查记录（2026-12-16）

## 0. 结论摘要（一句话）
wheat_c1 平地版里，**场内刷子面的 luxel 完全取不到天空光（sun + sky_ambient 都是 0）**；只有落在
"天空盒墙带"（x 或 y ∈ [4779, 4844]，z=443 的地面正好穿进天空盒笔刷体内）那一圈的面能拿到太阳色
(206,151,111)。已排除「太阳仰角」「环境光亮度」「灯光实体差异」，**根因未锁定**。

## 1. 对照样本（都是同一套批跑产物）

| 图 | 地形 | 光照数据 LDR 非零率 | 是否过 |
|---|---|---|---|
| `_r563_final\city_c1\city_c1.bsp` | flat 443（同 topZ 1572.38） | 86.7%（3,760,412 B） | 绿 |
| `_r563_final\island_c2\island_c2.bsp` | 非平地 0..1324 | 88.0%（2,924,976 B） | 绿 |
| `_r563_final\metro_c1\metro_c1.bsp` | 无地形 | 80.9%（4,540,904 B） | 剩 nav/暗帧 |
| `_r563_final\wheat_c1\wheat_c1.bsp` | flat 443 | **3.36%**（2,962,172 B） | 黑 |
| `_r563_batch\wheat_c1\wheat_c1.bsp` | 非平地 106..1010（旧代码） | 亮（vrad bounce 正常、shots mean 98–104） | nav 0.738 |

## 2. 已证伪的差异（新旧 wheat_c1 对比：旧=亮，新=黑）

- **世界光源（lump 15）逐字节比对：除 z 值外完全一致。** 27 条 = 25 个点光 + 1 太阳 + 1 天空环境光。
  - wheat 太阳 #20：intensity (1.490, 0.993, 0.534)，normal (-0.97, 0, -0.242)，cluster 236，type 3
  - wheat 环境光 #19：intensity (0.044, 0.057, 0.088)，type 5
  - （city 太阳 #197：(0.725,0.635,0.473) normal (0.643,0,-0.766) cluster 483；island #35：(0.546,0.480,0.431) normal (-0.686,0.686,-0.242) cluster 1090）
- **实体完全一致**：light_environment（pitch -14、angles 0 180 0、_light 255 212 160 380、_ambient 96 108 132 96）、shadow_control、env_fog_controller（fogend 6130 / farz 6469，与 city_c1 相同）、env_sun 都一样。
- **world 笔刷 971 个、材质直方图一致**（`_r563_recheck\diff_vmfs.py`），只有地形顶点高度不同。
- **vbsp 限额/警告**：wheat 新 0 条 FindPortalSide；island_c2 有 20 条照样亮；city_c1 0 条。不是它。
- texinfo flags：三者 `Tools/toolsskybox` 都是 0x404（SURF_SKY），`TOOLS/TOOLSNODRAW` 0x480。一样。

## 3. 光图逐面统计（`_r563_final\wheat_c1\wheat_c1.bsp`）

- 有光图的面 2869 个，其中"亮面"（非零 luxel 占比 >10%）272 个。
- z≈443 的朝上地面面 1512 个 → 只有 63 个亮；这 63 个的 bbox **全部**满足 `maxx>4700` 或 `maxy>4700`
  （即落在天空盒墙笔刷 4779..4844 的厚度带里；例：face 22 顶点 x[4674,4948] y[2474,2749] z=443 亮；
  face 24/26/27 在 x[-4399,-3299] y[4674,4948] 亮）。
- 500u 网格图：只有最东一列（x 4500–5000）和最北一行（y 4500–5000）亮，场内全 0。
- 场内亮面零星的几个（brick 墙 z=1035/1161、blacktop 斜路）也都在那条带里。
- 亮面 luxel 值：三角形面一半是 padding 0，另一半 **均匀 206**（三通道值一致的一个常数），
  旧（亮）版高频色同样是 (206,151,111) 那一族 → **是同一盏太阳**，不是点光。
- VMF 级射线验证（`_r563_recheck\probe_raycast.py`）：从 (0,1000,446) 沿 (-normal) 方向 (0.97,0,0.242) 打，
  t=4944 处首个命中 = (4797,1000,1643) `Tools/toolsskybox`（东墙）。 (-2000,-2000,446)、(3000,3000,446) 同理。
- 田野板（hay001 / ground_grass02，z 439..447，顶面 447）/ 公路板（445/447）盖在 443 地面之上；但
  即使完全露天的 443 地面（如 (500,1000) 上方无任何笔刷）也是 0 → 不是「被板子埋住」。

## 4. 今天跑的三个 A/B 编译（均在 `_r563_recheck\`，用 `tool\build.ps1`）

| 变体 | 改动 | 结果（LDR 非零率） | 判读 |
|---|---|---|---|
| `wheat_pitch45\` | light_environment pitch -14 → -45（BSP 里太阳 normal 核实变成 (-0.71,0,-0.71)） | 3.3%，bounce #1 = RGB(1,1,1) | 仰角无关 |
| `wheat_amb\` | `_ambient`/`_ambientHDR` 亮度 96 → 500 | 2.8% | 天空环境光也打不进来，且与亮度无关 |
| `wheat_yaw135\` | light_environment angles 0 180 0 → 0 135 0（= island_c2 的太阳方位，BSP 核到 normal (-0.69,0.69,-0.24)） | 3.3% | 方位角无关 |
| （原始） `_r563_final\wheat_c1\` | — | 3.36% | 基准 |

**三次改 light_environment 全部无变化 ⇒ 天空光参数不是杠杆：wheat 平地构型里场内 luxel 就是拿不到天空光。**

## 5. 现在剩下的可疑面（按可能性）

1. **天空可见性判定**：vrad 的 skylight / skyambient 只对「能见到天空」的采样生效；wheat 平地版里
   场内采样全被判为不可见。city_c1 同是 flat 443、同 topZ、同 fog 却正常 → 差异只可能来自
   地形网格本身（细胞 825u 的 12×12 平板 vs city 的同样平板但**顶面材质是 WVT blend**）
   或 leaf/cluster 结构（新 903 clusters / 1924 leaves vs city 多少待比）。
2. **地形顶面材质的 WVT 差别**：city 地形顶面走 `blend_*_wvt_patch`（vbsp 打了 WVT patch），
   wheat 顶面是 `nature/*` 普通材质 → 这两条路径在 vbsp 里对「面是否合并 / lightmap / surface flag」处理不同。
   → 下一步最省事：把 wheat 平地地形顶面材质临时换成 city 的 blend 材质再编译，看是否亮。
3. 另注：旧（亮）版 vbsp 有 3 条 FindPortalSide（Brush 4440 巨大笔刷），新（黑）版没有 —— 但 island 20 条照亮，暂不当因果。

## 6. 复现命令

- 探针脚本：`D:\L4D2_Work\_r563_recheck\probe_*.py`（lump 解析 / 逐面光图 / 射线 / 世界光源字段）
- 重编：`powershell -File D:\L4D2_Work\repo\tool\build.ps1 -Vmf <vmf> -OutDir <dir> -Name <name>`
- 本轮新开目录（未改仓库、未装图、未进游戏）：`_r563_recheck\wheat_pitch45\`、`_r563_recheck\wheat_amb\`