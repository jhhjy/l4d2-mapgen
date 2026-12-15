# R560 · door_clear 40u 溯源：不是洞口问题，是回退口径问题

## 结论先行

`geometry.door_clear` 那条 NOT_MET，**不是几何缺陷**。

- 这扇门的洞口**本来就是 56.00u × 128.00u**（逐面坐标可查，见表）。
- `40.0` 是 `qprobe.py` 在**缺 `.gen.stats.json` 时**的回退投影值：它把宽度轴取成 yaw-90，
  于是量到的是"墙背面 → `trigger_once` 近面" = 8 + 32。
- 同一口径下第二扇门读到 104.0 = 8 + 96，那 96 来自门前一块地面 slab，也不是门垛。
- 补上 sidecar（生成器权威值）后，两扇门都读 56.0，gate 判 PASS，Δ=0。

## 一、洞口实测（逐面坐标，不是推断）

| 位置 | 坐标 | 出处 |
|---|---|---|
| 门洞左内面 | x = -1070.76 | `#573` 的 +X 面；`func_detail` 门框柱 `#3391` 内面 |
| 门洞右内面 | x = -1014.76 | `#574` 的 -X 面；门框柱 `#3392` 内面 |
| 净宽 | **56.00u** | 两内面之差 |
| 洞口高 | 295 → 423 = **128.00u** | 过梁 `#3393`（z 423..427）横跨 -1070.76..-1014.76 |
| 门模型 origin | x = -1070.76 | 正落在左内面：合页贴柱，leaf 沿 +X 展开 56u 到右内面 |
| 第二扇 checkpoint | 4581.72 / 4637.72 = **56.00u** | `#3396` / `#3397` 内面 |
| 第三扇 rescue（`func_door_rotating`）| 同一条门洞内 | origin x 4609.72，`info_landmark rescue_room` 在 (4609.72, 4528.38) |

生成器自己的 sidecar（pin8）也是这么声明的：`doorClearWidth: 56`、`doors[].width: 56`（3 扇）。

## 二、40.0 的来路（逐步拆）

`qprobe.py` 403-437 行：

```
rad   = radians(yaw - 90)      # yaw=0 → right = (0,-1,0)：这是门洞的穿透方向 Y，不是宽度方向 X
off   = n · (面心 - 门原点)     # qprobe 的 n 是内法线（实测 #573 的 +X 面被算成 (-1,0,0)）
gap   = |pos 首个>=+8| + |neg 末个<=-8|
```

套到本图：

| 门 | neg 面（off） | pos 面（off） | gap |
|---|---|---|---|
| D1 | 墙背面 y=-2054.88（-8.00） | `trigger_once #3402` 近面 y=-2014.88（+32.00） | **40** |
| D2 | 墙背面 y=4328.38（-8.00） | 地面 slab `#595` 正面 y=4432.38（+96.00） | **104** |

`#3402` = `TOOLS/TOOLSTRIGGER`（不可见触发体，bbox x[-1202.76,-882.76] y[-2014.88,-1694.88] z[321.15,449.15]）；
`#595` = 192×192×18 的地面片（z 71..89，在门槛 z=87 以下）。

**两个 pos 面都不是门垛。** 所以 40.0 与 104.0 都不是门洞宽度；104.0 只是碰巧越过了 56 的线，
这也是为什么"第二扇 PASS、第一扇 NOT_MET"看起来像几何差异，其实是巧合。

## 三、`-1042.76 ~ -1030.76` 那 40u 是什么

不是"左墙到右墙"。那 12u 是**砖基带的一小段** `#580`（x[-1042.76,-1030.76]，y 400u 深，
z 271..319，高 48u）：

- 它被 `#581`（x[-1042.76,-842.76]，同 y 同 z）**完全包住**；
- 6 个面里 4 个（±Y / 顶 / 底）与 `#581` 对应面**共面重合**；
- 顶面材质不同：`#580` = `coord2map/brick`，`#581` = `concrete/concrete_floor_01` → 共面 z-fighting 配方。

射线实测（沿 -Y 穿门，扫 29 个点位 × 7 个高度）：

| z | 56u 洞内被挡点数 | 材质 |
|---|---|---|
| 300 / 310 / 320 | 13 / 29 | brick + blacktop |
| **330 / 350 / 380 / 410** | **0 / 29** | — |

即：门口 z≥330 全宽无遮挡，被挡的部分是埋在地面下的基带（门口地面约 320–330），
不是通行的净空问题。

## 四、改动（pin31 相对 pin30）

**只删 brush#580**（一笔）。

- 体积不变（`#581` 覆盖同一空间）
- 门洞宽度不变（56.00u）
- 少 1 solid / 少 6 side：4545 → 4544，25854 → 25848
- 消除 4 对共面重合面（含一对异材质的顶面）

字节级证明（`_pin31_bytediff.py`，不 import 生成脚本）：公共前缀 985,034 B + 公共后缀
6,785,339 B = 7,770,373 B = pin31 全长；pin30 中段 1,702 B（就是这笔刷）/ pin31 中段 0 B。
**除这 1,702 字节，两文件逐字节相同。**

## 五、sidecar 补出（`golden_medium_wall_pin31.gen.stats.json`）

| 字段 | 来源 | 是否可复现 |
|---|---|---|
| `doorClearWidth` / `doors[].width` | 生成器 `coord2map.mjs` 的 `SPEC.doorWidth`（与 pin8 sidecar 同源） | 是：与实测 56.00u 一致 |
| `doors[].ox/oy` | pin8 生成器记录 | 是：与 pin31 两扇门 origin 差 < 0.005u |
| `brushAudit` | **从 pin31 重算**（同 `auditSolidPlanes` 口径） | 是：solids 4544 / faces 25848 / dupPlanes 0 / boundsOut 0 / maxCoord 5309.72 |
| `faceTags` / `roofSlopes` | **未写入**（`[]` / `null`） | 否：需重跑生成器；pin8 那份是旧几何标签，贴过来等于造数 |

`maxCoord` 与 pin8 sidecar 的 5309.72 逐位相同，反证重算口径与生成器一致
（pin8 → pin30 删 13 块空招牌：4558-13=4545、25932-13×6=25854）。

## 六、gate 结果（离线，未编译）

| 判据 | 改前（pin30，无 sidecar） | 改后（pin31 + sidecar） |
|---|---|---|
| geometry.door_clear | NOT_MET 40.0u / 2 门 | **PASS** authority=56.0 / qprobe=56.0 / Δ=0.0 / 3 门 |
| fog.end<=0.95*farz | UNKNOWN | PASS 0.833 |
| fog.end>=0.55*短边 | UNKNOWN | PASS 0.565 |
| fog.maxdensity<=0.85 | UNKNOWN | PASS 0.85 |
| gen.brush_planes_unique | UNKNOWN | PASS dupPlanes=0 / solids=4544 |
| gen.bbox_in_range | UNKNOWN | PASS maxCoord=5,310u |

合计：**PASS 16 / NOT_MET 0 / UNKNOWN 7 / INFO 1**。剩下 7 个 UNKNOWN 全是编译/实拍依赖
（nav、vrad 日志、brush_luma、vbsp 日志、vvis 日志、shot ×2）。

## 七、没做的事 / 建议

1. **没改 qprobe.py**。它的回退口径有两个真 bug（宽度轴取错 90°、内法线导致 neg/pos 语义反转），
   任何"没带 sidecar"的图都会读到假数。建议修，但那是改工具口径，应由你拍板；
   本次只用 sidecar 把这个坑绕开（gate 的 authority 分支本来就是为此设计的）。
2. **没重跑生成器**，所以 `faceTags` 是空的 → `visual.facade_coverage` 判 INFO「无 faceTags」。
   要真标签必须重跑 `coord2map.mjs`（会重出整图，不适合在 pin30 上补）。
3. **没编译、没起游戏**，编译位与游戏槽都在你那边。
