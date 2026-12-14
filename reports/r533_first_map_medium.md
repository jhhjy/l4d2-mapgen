# R533 首图规格裁定：large(480m) → medium(240m)

> 本文是"改规格"的正式留痕。任何后续汇报若出现"首图是大图"的说法，以此文为准。
> 记录人：主代理。时间：2026-12-14 23:20 前后。所有数字均为本机实测，附复算路径。

## 一、变更项

| 项目 | 原标准 | 现标准 | 依据 |
|---|---|---|---|
| 首图规格 | `_golden_g_large`，480m，seed 1003 | `_golden_g_medium`，240m（center 0,0 / radius 120m），seed 1002 | 见第二节三次 vvis 实测 |
| 验收判据 | 不变 | **不变** | 判据只许收紧，不因图幅变化而放宽任何一条 |
| 480m 产物 | — | 全部保留在 `_r531` / `_r532_F`，作研究样本，不删除 | — |

## 二、三次独立的 vvis 实测（决定性证据）

| 版本 | 几何分层 | clusters / portals | BasePortalVis | PortalFlow 进度 |
|---|---|---|---|---|
| r531 | 体量在 func_detail | 5,254 / 18,687 | — | 3,589 秒到 10% |
| F 版 | 体量回世界层 | 7,694 / 28,549 | 约 3.5 分钟走完 100% | 1,432 秒到 10%，其后 2 分钟零推进 |
| medium | 体量世界层 + 街道 detail | 3,703 / 13,319 | 45 秒走完 100% | 1,043 秒到 12% 且减速 |

三次都跑不完。**结论：遮挡不是变量，图幅与开口度才是。** `func_detail` 回世界层能让 PortalFlow 变快（3,589s → 1,432s 到同一进度），但不足以解。

## 三、`vvis -fast` 给出的根因

`-fast` 23 秒完成，日志：

```
Total clusters visible: 11,052,476
Average clusters visible: 2,984      （总 cluster 3,703）
```

**每片叶子平均可见全图 80.6%**。这说明地图空间没有被围合——从任意一点出发都能望穿大半座城。PortalFlow 慢只是这个几何事实的结果，不是原因。

**方向性结论（尚未实施）**：要让全量 vis 可行，必须让背景体量沿路线连排成"街墙"，而不是现在的网格散布 + 1,100u 退界。这条列为结构性课题，不进今晚关键路径。

## 四、medium 全链实测（`tool/build.ps1`）

| 阶段 | 用时 | 结果 |
|---|---|---|
| vbsp | 7 秒 | rc=0，3,703 clusters / 13,319 portals，BSP 5,599,292 B |
| vvis -fast | 24 秒 | rc=0，avgVisible 2,984 |
| vrad -both | 103 秒 | rc=0，平行面警告 0，degenerate 31 |
| 终版 BSP | — | 23,844,852 B |

`tool/build.ps1` 为本轮新建：解决 vbsp/vvis/vrad 共写同一个 `<name>.log` 互相覆盖的老缺陷，三阶段日志分开落盘，并输出 `<name>.build.json` 清单。

## 五、门禁结果（`_r533_medium\gate_nav.json`）

22 条判据：**19 PASS / 1 NOT_MET / 1 UNKNOWN / 1 MISMATCH**。

> 口径注（2026-12-15 追加）：这是 **当年 22 条口径**下的快照，数字原样保留不改。R535-9 起门禁为 **24 行 = 23 条可判定 + 1 条 informational**（新增 `shot.too_dark`、`light.brush_luma`，`visual.facade_coverage` 降级为 INFO）。新旧条数不可直接横向比较。

- 通过项包含：`roof.flat_ratio 0.00%`（0 张可走面）、`visual.facade_coverage 100%（33/33 栋）`、`geometry.door_clear 56.0u Δ=0`、雾三条全 PASS、`mat.dominant 15.29%`、`corridor.repeat_adjacent 2.39%`、`light.vrad_parallel_warns 0`、`vvis.portal 13,319`（余量 19,449）、`determinism.golden match=3`
- `nav.main_ratio 0.9366` NOT_MET（areas 8,161 / 主连通 7,644 / 组件 60）
- `shot.overexposed` UNKNOWN（实拍未做）
- `mat.crosscheck` MISMATCH：mat.mjs 15.29/43.11 vs qprobe 17.52/47.80，差 4.7pp > 3pp

## 六、nav 断连归因（引擎线实测）

517 个非主 area 拆分：**TERRAIN 424 / IN_BUILDING 85 / NEAR 8**；`z_mean > 1200` 的组件数为 **0**。

修正：此前"东北角街区整片断连"的判断只是表象（那 8 个分量确实集中在 x∈[2,250,3,650]×y∈[2,550,4,275]），真正的大头是地形上的孤立可走坑。

修复方向（已下发，判据不放宽）：
1. 外圈 2,000u 环带地形面法线 `|nz| < 0.64`（>50°）占比 ≥90%，使 nav 无法在外圈生成
2. 无门无 areaportal 的封闭体量不生成内墙与地板（或补门）
3. **不许通过删 nav 区达标**——那是改指标，不是修几何

## 七、未解决 / 不得当已修

- 全量 PortalFlow 仍未跑通任何一张图（结构性课题，见第三节）
- **`mat.crosscheck` 4.7pp 偏差已定位到口径缺陷（不是地图问题）**：`tool/cli/mat.mjs` 的 `parseSides()`
  取的是 VMF `"plane"` 键的 3 个定义点，不是真实面多边形；真实面要用笔刷全部平面求交裁出来，
  `qprobe.py` 是这么做的。所以 mat.mjs 报的是"平面定义三角形面积"，qprobe 报的是真实面面积，
  主导材质正好落在位移斜面上，偏差被放大到 4.7pp。**门禁里这条 MISMATCH 保留不抹**。
  彻底修法：把 `parseSides` 换成"读 brush 全部 plane → 逐面求交裁多边形"，列为 GitHub 交付前必做项。
- 216 张实拍（36 点位 × 6 向）一张未拍
- `make_triangles:Cannot convert` 7 条来源未定位（r531 起挂账）
- vrad `degenerate faces 31` 未查
- 旧记录"medium vvis 499 秒跑完"为误传：17:56 那轮日志无 `Total time`，停在 `PortalFlow: 0...` 被掐断

## 八、更正：本轮被门禁的那张图是「楔形体地形」，不是位移面

R534 复盘时发现的**前提错误**，必须先更正，否则后面所有地形结论都会挂错对象。

- `golden_medium.vmf`（6,782,003 B / 3,978 solids）里 **`dispinfo` 出现 0 次** —— 它根本没有位移面。
- 用 HEAD 版生成器（`coord2map.mjs` sha256 `19fa03c1…`，与该图 `gen.json` 记录的 `tool_sha256` 逐位相同）只换地形模式重跑：
  - `--terrain-mode disp` → 3,051 solids，与旧图**不一致**
  - 默认（楔形体）→ **6,782,003 B / 3,978 solids，与旧图逐字节一致**

结论：文档里那条带 `--terrain-mode disp` 的命令**从来没产过这张图**，被门禁、被 vvis 三次实测、被 nav 归因的都是**楔形体地形**。

由此展开的病灶定性也随之改变（详见 `_r534_terrain\REPORT.md`）：424 个地形孤岛的直接成因不是"坡陡"（坡度 p99 = 1.104，够不到 50° 阈值 1.19），而是**跨 brush 缝的高度错台**——缝上 `|Δz|>18u` 占 48.90%，而同一 brush 内部最大仅 4.37u、>18u 占 0.00%。楔形格子自身是平的，是格子与格子的接缝对不上。

## 九、nav 判据在 240m 图上失效

`z_mean > 1200` 这条判据在本图**恒为 0**（medium 全图 nav 的 z 区间只有 21–603，最高点 603 到不了 1200）。它不是"已修好"，是"没量到"。

R535 已改为相对判据：`z_mean − 主网 z 的 p10 ≥ 200u`（p10 = 205 为街面基准，200u ≈ 5.08m）。**这是一条门禁标准变更**，变更记账见 `r535_night_plan.md` 第二节。