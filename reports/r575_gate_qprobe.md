# R575 门禁补齐：仓库内 qprobe.py + 三图质量分 85 → 100

> 用户要求：工作一个星期，持续推进、更多更有效的学习/改造。本轮先补齐长期悬置的门禁工具缺口，再继续城市视觉施工。
> 本地 commit，不 push GitHub。

## 1. 问题

- `tool/gate.ps1` 的 `$qprobe` 原指向 `D:\L4D2_Work\_r526\qprobe\qprobe.py`（工作盘临时目录，已不存在），导致 `roof.flat_ratio<=5%` 恒为 UNKNOWN，质量分里 `roof` 维度（权重 15）恒为 0，三图质量分卡在 85；
- 材质 `mat.crosscheck<=3pp` 因缺少第二把尺子也不执行。

## 2. 本轮改动（主代理裁定，阈值一律不动）

1. **新增 `tool/qprobe.py`**（仓库内自包含离线探针，2.2s 跑完 city_c3 VMF）：
   - 解析独立成 token 的 `solid` / `side`（不把实体键值 `"solid" "6"` 当笔刷）；
   - 每面在自身平面起大方框 → 同实体其它平面半空间裁切 → 真实多边形 → Newell 面积；
   - 实体内点（各平面三点均值）统一法线朝外；与 `tool/cli/mat.mjs` 为**独立 Python 实现**，用于交叉校验；
   - 输出 `materials.visible`（top10 面积与占比、distinct）、`roof`（`roof_flat_ratio`、可走平屋面张数、屋顶族总面积、屋顶材质清单）、`doors`（空数组，门净宽以 `.gen.stats.json` 的 doorClearWidth 为权威）。
2. **`tool/gate.ps1`**：`$qprobe = Join-Path $PSScriptRoot "qprobe.py"`（由已丢失的工作盘绝对路径改为仓库内相对定位），其余判据/阈值/权重原样不动。
3. 判定口径（与 `coord2map.mjs` 既有注释一致）：`roof_flat_ratio = 面积(|nz|>0.7 的屋顶族面) / 屋顶族面总面积`，屋顶族材质按 `/roof|shingle/i` 匹配；阈值 ≤5%。

## 3. 验收（city_c1/c2/c3，R574 产物复跑 gate）

| 项 | city_c1 | city_c2 | city_c3 |
| --- | --- | --- | --- |
| qprobe 材质 top10 首位 | 与 mat.mjs 同 | 同 | 13.99% `coord2map/ground_plaza_city_b`（与 mat.mjs 一致） |
| mat.crosscheck | PASS | PASS | PASS（mat.mjs 13.99/40.70 vs qprobe 13.99/40.69，差 0.01pp） |
| roof.flat_ratio | **0.00%**（0 张可走面） | **0.00%**（0 张可走面） | **0.00%**（0 张可走面 / 屋顶族总面积 91,799,578 u² / 270 张坡屋面） |
| 屋顶族材质 | 3 种金属屋面 | 3 种 | `metal_roof_charcoal/graphite/slate` |
| **QUALITY_SCORE** | **100 / 100**（nav25 mat20 expo15 door15 vrad10 roof15） | **100 / 100** | **100 / 100** |
| gate 计数 | **23 PASS / 0 NOT_MET / 0 UNKNOWN / 1 INFO** | 同左 | 同左 |
| city_probe（接 gate_r575） | **15 PASS / 1 UNKNOWN（P11 电梯实拍）**，P10 由 FAIL 转 PASS | 同左 | 同左 |

- gate 结果：`D:\L4D2_Work\_r574_c{1,2,3}\gate_r575.json`；探针：`D:\L4D2_Work\_r574_c{1,2,3}\city_probe_r575.{json,md}`；qprobe 自检中间件：`D:\L4D2_Work\_r574_c3\qprobe_test.json`（与 `mat_test.json` 对照）。
- 说明：R574 的 gate 85 分为工具缺口所致，不是地图退化；本轮补齐探针后同一批 BSP/NAV/实拍产物得分 100，判据阈值与权重未改。

## 4. 仍未完成

- P11 电梯序列实拍（≥6 张）/ 216 机位全量实拍（36 站×6 向）未拍；下一步按当前塔心（-3404.4, -3370, gz 483）重算 36 站 216 机位 plan 并分批实拍。
- 其余 12 张非 city 图是否可用 qprobe 复核 gate 100，待后续批次接入。