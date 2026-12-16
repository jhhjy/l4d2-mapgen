# R563 wheat 平地全黑：根因实验与修复（第四轮）

日期：2026-12-16 21:00–21:10　执行：主代理（organizer）

## 结论（离线编译证据）

**"wheat + `--flat-ground`" 的地面高度是严格同一个常数（全 0 起伏）→ vrad 直接光整图丢失（Bounce #1 RGB(1,1,1)、lightdata 非零 3.2%）。
把平地高度改成 ±2u 的棋盘微起伏（不平），vrad 立即恢复：lightdata 非零 81.24%、Bounce #1 RGB(836092,569329,339323)，与"非平地"（85.04% / RGB(836088,569325,339320)）同一量级。**

## 本轮实验（全部离线编译，vbsp+vvis -fast+vrad -both 各约 45–60 s）

| 变体 | VMF | 结果（lightdata 非零） | Bounce #1 | 证据目录 |
|---|---|---|---|---|
| 平地原样（基线） | wheat_new\wheat_c1.vmf | 3.17% | RGB(1,1,1) | `_r563_recheck\wheat_new\` |
| 平地 + 删掉 22 块 hay001 田野板 | wheat_exp2\wheat_noplots.vmf | **3.19%**（无改善） | RGB(1,1,1) | `_r563_recheck\wheat_exp2\` |
| 平地 + **±2u 微起伏**（本轮新增） | wheat_amp2\gen\wheat_c1.vmf | **81.24%** | RGB(836092,569329,339323) | `_r563_recheck\wheat_amp2\` |
| 非平地（对照，之前已测） | wheat_nf\wheat_c1.vmf | 85.04% | RGB(836088,569325,339320) | `_r563_recheck\wheat_nf\` |
| city 平地（对照，一直正常） | city_c3 | — | RGB(6749910,…) | `_r563_final\city_c3\` |

- 排除项：删 hay001 地块无效 → "地块板跨 443 平面"不是根因。
- WVT 行数：flat 2 行 / nonflat 2 行（相同）→ WVT 材质路径不是区分项。
- vrad 日志差异：flat `zero area child patch` 232 次（baseline）→ 微起伏版 42 次；patch 3299→（微起伏）更多。
- 机制判断（未逐面坐实，信心 6/10）：全 0 起伏时地形盒子全部共面 + 顶面共面合并成一个退化的大面，vrad 在退化 patch 上取不到有效法线/采样 → 直接光全丢。

## 代码改动（`D:\L4D2_Work\repo\tool\coord2map.mjs`，flat-ground 块内）

```js
const _fgJit = opt.farm ? (x, y) => (((Math.floor(x / 256) + Math.floor(y / 256)) % 3) - 1) * 2 : () => 0;
heights = Object.assign({}, heights, {
  heightAt(x, y) { return base + _fgJit((x || 0), (y || 0)); },
  surfaceHeightAt(x, y) { return base + _fgJit((x || 0), (y || 0)); },
});
```

- **只对 farm（wheat）生效**：city/maze 的平地此前一直正常，不动它们的几何（避免已通过的 gate_full 作废）。
- `node --check` exit 0。

## 全链复核（21:19:06 → 21:31:16，`batch15.ps1 -Only 10`，694 s）— **wheat_c1 gate_full 100 分 / not_met=0 全绿**

- 生成（含 ±2u 微起伏，farm only）→ 编译 → gate_static 20 PASS / 0 NOT_MET / 3 UNKNOWN → nav → 36 帧 → gate_full。
- **nav**：areas 1346 / edges 6151 / comps 16 / main 1324 → **main_ratio 0.9837 PASS**（平地前旧值 0.738/0.744 → 修好）。
- **实拍**：36 帧，整组 mean **108.03**，最暗 **47.23**（`wheat_c1_shot_D1_r…右.png`），最曝 **1.38%**，**暗片 0/36**（旧平地版 too_dark 6/36）。
- **gate_full**（`_r563_final\wheat_c1\gate_full.json`，generated 21:31:41）：counts total 24 / **pass 23 / not_met 0 / unknown 0 / info 1**，**quality_score 100**（nav=25 mat=20 expo=15 door=15 vrad=10 roof=15）。
- 插曲：本轮 batch15 没清 `shots\b1` 旧帧（13:59–14:07 那 31 个文件）→ 首次 gate_full 记了 66 帧、darkest 4.5、notmet=1；已把旧帧挪到 `_r563_archive\wheat_c1_shots_stale_1359\` 后重跑 shot_score + gate.ps1（同一 gate 命令），得上面 100 分结果；`batch_status.jsonl` 追加了一条修正记录（带 note）。

## 尚未做 / 下一步

- **wheat_c2 / wheat_c3 还没用新代码重跑全链**（`batch15.ps1 -Only 11` / `-Only 12`，各约 12 分钟）；预期同样恢复（c3 之前 25.32% 过曝待复核）。
- 若某张 wheat 的 nav 仍掉线，可把 jitter 周期 256→512 或幅度 ±1u。
- `wheat_c1` 已全绿：旧平地版的 brush_luma 零占比 96.8% → 现在是 100 分全过。