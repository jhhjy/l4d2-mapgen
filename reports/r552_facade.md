# R552 立面开口系统（全图铺开）· 交付报告

日期：2026-12-16 · 产物：`D:\L4D2_Work\_r526\pending\_r552_facade_pin43\golden_medium_wall_facade_pin43.vmf`
基版：`_r534_wedge_wall_pin43\golden_medium_wall_pin43.vmf`（7,776,571 B，sha `DEDE9DBE…48956C5`，**只读未动**，mtime 仍 03:35:30）
脚本：`tool\lightprobe\make_r552_facade.py`、`tool\lightprobe\verify_r552_facade.py`

## 1. 做了什么

在 268 块"竖向薄墙皮"（`coord2map/facade_concrete` / `coord2map/brick`，墙厚 16/24u，洞口外侧 20u 内无遮挡）
上按 **开间 × 楼层** 拆块开窗：墩子 + 窗下墙 + 层间墙 + 窗楣 + 玻璃，共 **1456 处真有厚度的凹窗洞**。

设计常量（改常量即改设计，README 数字须同步）：

| 常量 | 值 | 依据 |
|---|---|---|
| 窗净宽 | 56u = 1.42m | 与门禁 `door_clear_u=56.0` 同模数（55u 实测穿模 1.85cm 后裁定） |
| 窗净高 | 48u = 1.22m | 真实住宅窗 1.1~1.3m 取中 |
| 窗台 | 全图 `k×160u` 楼层网 | 层高 4.06m；同立面同层同高 |
| 玻璃内退 | 墙厚−4u，夹 8~16u | 24u 皮→16u（1188 处）；16u 皮→12u（268 处） |
| 玻璃材质 | `glass/urban_glass_03` | 引擎自带、图中原本就在用（distinct 22→22 不变），不引入新材质、不碰 R562 |
| 开间 | 窗 56u + 墩 ≥30u，每皮 1~6 开间 | 实际分布 2/3/4/5 开间 |

**为什么是"凹窗"不是穿透**：R552-3 射线实测结论是这批建筑玻璃皮后无可用室内空腔，
硬开穿透会漏/黑。故洞深 = 墙厚−4u，玻璃从内退面填到内墙面 → 不透风不漏光，VVIS 不可能 leak。

## 2. 量化回读

```
solid      4544 → 9514   (+4970；268 块皮 → 5238 块)
side      25848 → 55668  (+29820)
glass_lit2  696 → 696    (侧块逐字节相同)
roof_shingle 284 → 284   (侧块逐字节相同)
light 实体  247 → 247    (247 个 entity 块逐字节相同)
5 面刷子   1416 → 1416   (基版本就有的楔形刷子，未动)
brush id   65182 个，唯一 65182，重复 0
平面三元组 167004 个，含 nan/inf 0
可见面面积 3,825,267,829 → 3,862,856,073 u² (+1.0%)
开口 1456：净宽全 56.0 / 净高全 48.0 / 内退 16×1188 或 12×268
          窗台 z 仅 4 档：320(182) / 480(708) / 640(476) / 800(90)
          法线轴 y 724 / x 732；外侧净空全 ≥48u
跳过 84 块皮（两向外侧均被挡，整块留墙，不开假窗）
```

## 3. 硬约束与证据

| 约束 | 结果 | 证据 |
|---|---|---|
| 不破 nav | 结构保证 | 洞口全在窗台 36u 以上且窗下墙完整；36u > 可跨步 18u 的两倍 → 不产生可行走面、不改连接；地面层零新通口 |
| roof.flat_ratio 仍 0 | PASS | qprobe `0.00% / 0 张可走面`；`roof_faces_in_buildings` 38 面与基版完全相同 |
| 不新增长距离平行面 | 离线 PASS | `auditSolidPlanes`：`dupPlanes=0 / solids=9514 / boundsOut=0`；逐皮断言"实体体积+凹窗体积=原皮体积"268/268 通过 |
| 未改灯光 | PASS | light 块逐字节比对相同；本轮零新增灯 |
| 未改 R562 材质 | PASS | 696 / 284 侧块逐字节排序比对相同（不只比计数） |
| 拼贴无缝无叠 | PASS | 体积守恒断言（2e-6 相对容差），268 块全过 |

### 几何自证（全量 1456 × 4 条射线，非抽样）

| 射线 | 期望 | 实测 |
|---|---|---|
| 外法向（中心外 30u 朝洞里打） | 30 + (inset − 墙厚/2) | 全部 34.000 → 命中玻璃前表面 |
| 向上 | h/2 = 24 | 全部 24.000 → 命中窗楣底面 |
| 向下 | h/2 = 24 | 全部 24.000 → 命中窗台顶面 |
| 左右 | w/2 = 28 | 中位 28.000，最小 27.930（既有饰条端头 1.8mm 内切，<1 纹素） |

## 4. 门禁对照（纯 VMF 口径，同一条命令跑基版与新版）

`gate.ps1 -Vmf <vmf>`：**24 条判据 0 处状态变化**，两边都是 `16 PASS / 0 NOT_MET / 7 UNKNOWN / 53 分`。
变化只在数值：`mat.dominant 15.12% → 14.77%`（变好）、`dupPlanes 0 / solids 4544 → 9514`、`faces 25848 → 55668`。
7 条 UNKNOWN 全是引擎侧项：`nav.main_ratio`、`light.vrad_parallel_warns`、`light.brush_luma`、
`vbsp.dup_plane+bounds+notloaded`、`vvis.portal`、`shot.overexposed`、`shot.too_dark`。

> 口径更正（按用户 2026-12-16 夜最新裁定）：截图评分改为 `tool\lightprobe\shot_score.py`
> （三通道等权 mean + 三通道同 ≥250），nav 已跑通 `main_ratio 0.9642`；
> pin37 离线实拍口径为 **21 PASS / 0 NOT_MET / 2 UNKNOWN / 85 分**。
> 本报告与 README 里的 16/0/7/53 是**纯 VMF 口径**，不含 bsp/nav/日志/实拍，两者不可混读。

## 5. 没做 / 为什么

1. **地面层不开通门**：新通口会改 nav 连接，nav 只能引擎侧生成，离线无法验证。地面门本来就有
   （生成器真门洞 + `prop_door`；qprobe 实测 3 门 / 56.0u / Δ=0.0u 与基版一致）。
   要开立面通门，正确顺序是：先有室内空腔 → 开洞 → 引擎侧 `nav_generate` + `main_ratio` 复算 → 过门禁。
2. **不新增室内灯**：曝光是 216 实拍标定出来的，加灯会污染标定。
3. **不碰玻璃皮与屋面**（R562 冻结值）。
4. **不做"多层皮整皮替换"**：被另一层皮挡住的 84 块皮整块保留；那类要按 `make_r552_d2d3_v2.py` 路线单独做。

## 6. 编译后要盯的三件事（本轮离线无法验证）

1. `vvis` 的 `numportals` 是否仍远低于 32768（刷子 2.1×、side 2.15×）。
2. `vrad` parallel warns 是否仍 0（离线只保证 dupPlanes=0）。
3. 216 里 D2_08（cam_09）与 D3_05（cam_15）的窗列是否同层同高——这是本轮设计的验收点。
4. 若 1456 片半透玻璃在实拍里出现排序闪烁，把 `MAT_GLASS` 换成单面不透明材质重跑（一条常量）。

## 7. 复现

```powershell
$py = "C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe"
cd D:\L4D2_Work\repo\tool\lightprobe
& $py make_r552_facade.py --dry      # 只统计
& $py make_r552_facade.py            # 重建（内部含依赖断言 + audit）
& $py verify_r552_facade.py          # 四向射线全量自证
```