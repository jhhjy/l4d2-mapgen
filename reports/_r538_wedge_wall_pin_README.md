# _r534_wedge_wall_pin —— 单变量：锁死自动曝光

**唯一权威 VMF：`golden_medium_wall_pin.vmf`（7,754,583 B = wall 版 -2 B）**

编译：
```
powershell -NoProfile -File tool\build.ps1 -Vmf "D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin\golden_medium_wall_pin.vmf" -OutDir "D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin" -Name golden_medium_wall_pin
```
不加 `-NoRad`。**必须重烘 LIGHTING**（曝光与材质都变了）。

## 唯一改动（第 209225 行）

```
旧  "OnMapSpawn" "tonemap_global,SetAutoExposureMax,2.2,0,-1"
新  "OnMapSpawn" "tonemap_global,SetAutoExposureMax,1,0,-1"
```

`SetAutoExposureMin` 本来就是 1，于是曝光区间 **1.0–2.2 → 1.0–1.0（锁死）**。
`SetTonemapRate 0.25` / `SetTonemapPercentBrightPixels 5` 未动。

## 单变量自证（脚本 `make_pin_variant.py` 自动做）

整文件逐行比对，**只有 1 行差异**；其余与 wall 版逐字节一致。回读确认未被动：
`_light/_lightHDR = 255 222 170 450`、`_ambient = 130 140 155 76`、
`fogstart/fogend/farz = 1900/6000/7200`、`fogmaxdensity 0.85`、
`cinderwall02 残留 0`、`brick 面 3,664`、`facade 面 4,016`。

门禁实跑（`-Vmf`）：**16 PASS / 0 NOT_MET / 7 UNKNOWN / 1 INFO**，与 wall 版同。

## 预期与判读

按 `600/450 = 1.333` 的抵消关系，锁曝光后整体应比 wall 版暗约一档半。**先不要回调 `_light`**，
把 6 点位 mean 报上来再定数值。

## 两项排队工作（不抢这次时间）

### 1) 屋顶"瓦楞纸"：数据指向"贴图本身"，不建议调 0.25

`coord2map/roof.vtf` 实测（103 字节头 + 256×256 RGBA 直接解码）：

| 指标 | 值 | 含义 |
|---|---|---|
| 平均亮度 | **78.2** | 很暗（与 R535 手工还原的 78.3 吻合） |
| 全图 std | **4.5** | 几乎没有细节，接近纯色板 |
| 行均值 std / 列均值 std | **3.87 / 0.29** | 变化只在 v 方向 → **纯横向条纹** |
| 行均值自相关首峰 | **12 px** | 条纹周期 12px |

scale 0.8 时一块 256px 图铺 256/0.8 = **320u**，条纹周期 12px → 每 **15u ≈ 1.5m** 一条。
如果把 scale 改 0.25，一块图铺 **1,024u**，条纹周期变成 **48u ≈ 4.8m** —— **条带反而放大 3.2 倍**，
"瓦楞纸"会更像瓦楞纸。要压细纹理，方向应该是**抬高 scale**（≈2.4 让条纹落到 5u 一档），
或者直接换掉这张平纹贴图。**这条与裁定描述的方向相反，我把数据摆出来，由主代理定。**

### 2) 砖墙上的白方片：**未查明**

已排除（每条都有实测依据）：

| 假设 | 排除依据 |
|---|---|
| cinder 残留 | wall 版 `cinderwall02` 已 0，方片仍在原位 |
| lightmap 局部打爆 | `wall300_4`（`_light` 300）里方片**同样纯白、大小不变** → 不吃光强 |
| 材质表里的白色 brush | 全图 27 种材质无白色平面；落点带 (-700,-2150,500)±500u 内 12 个 brush 只有 cinder/nodraw/sidewalk |
| 薄板 brush | 全图仅 9 块薄板（8×tile/yellow02 + 1×metal@(4609,4336)），位置都不在 |
| 贴花 | 79 个 `infodecal` 全是 `decals/dirt/dirt1`、`decals/blood1` |
| 招牌类模型 | 9 个 sign/storefront prop 的 origin 全不在 D1 右视带 |

未排除的两条：① 109 种 `prop_static` 模型内部贴图有白板（未逐个比对）；② 该墙面有 `TOOLS/TOOLSNODRAW` 凹槽，透出后面别的白面。

**最省事的定性办法**（引擎线 30 秒）：站到方片正前方 `noclip`，控制台 `mat_crosshair`，直接把材质名打出来。
## R540 更新

- 屋面已重做：`coord2map/roof.vtf` 改为 512×512 程序化屋瓦，std 4.34 → 25.49、mean 78.51 → 84.62。
  材质运行时加载、不进 lightmap，所以**不需要重编 BSP**，直接重拍即可。
- 白方片：本节「lightmap 已排除」作废 —— `wall300_4` 是在自动曝光漂移下拍的，证不了任何关于亮度的事；
  改为待 pin 版重拍 D1 右再判。
