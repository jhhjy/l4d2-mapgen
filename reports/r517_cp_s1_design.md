# r517 CHECKPOINT 方案 s1：info_changelevel 体积化（brush 形态）设计说明

> 本批为离线设计 + VMF/几何层改动 + vbsp 编译，**未上机、未起游戏**。
> 引擎实测证据待腿 A 空出游戏进程后上机验证，本报告不预填任何覆盖率数字。

## 1. 目标

把现有 2 个零体积点实体 `info_changelevel` 换成**带真实包围盒的 brush 形态**，让引擎扫到的
AABB 真正与 NAV 区重叠，从而在重叠区上打 `SPAWN_CHECKPOINT`。

## 2. 现状证据（已实测，不重复探测）

- 载体 VMF `D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf` 内：
  `info_changelevel`=2（点实体，origin 分别为 `(2325.17,-538.71,1300)`、`(-2578.75,-564.14,1300)`），
  二者 `get_bbox()` 退化 lo==hi，尺寸 `(0,0,0)`。
- 此前补这 2 个点实体后，pass1 NAV 里 CHECKPOINT(2048) 仍为 0，已实证「点实体 AABB 不触发 CheckpointSetter」。

## 3. 引擎路径与源码行号依据

源码：`D:\L4D2_Work\l4d2_src\l4d2_src-main\game\server\terror\terrornav.cpp`

- `4855` 注释 `// Update SPAWN_CHECKPOINT from info_changelevel entities`
- `4857` `gEntList.FindEntityByClassname(checkpointEntity, "info_changelevel")` 逐个扫描
- `4861` `checkpointEntity->CollisionProp()->WorldSpaceAABB(&extent.lo, &extent.hi)` 取该实体 AABB
- `4862` `ForAllAreasOverlappingExtent(checkpointSetter, extent)` 按 AABB 找重叠区
- 回调体 `CheckpointSetter` 定义在 `4527-4540`，其中 `4535`
  `area->SetSpawnAttributes(TerrorNavArea::SPAWN_CHECKPOINT)`（注意是 **SET 覆盖**，不是 OR）。

`ForAllAreasOverlappingExtent` 模板体在 `game\server\nav_mesh.h:473-532`：

- `492-495` `startX=WorldToGridX(extent.lo.x)` … `endX=WorldToGridX(extent.hi.x)`，按 AABB 的 lo/hi 圈定世界网格单元；
- `523` `if (extent.IsOverlapping(areaExtent))` 再做 3D AABB 重叠判定，命中才回调 functor。

## 4. 为什么点实体不够（机制解释）

点实体（SOLID_NONE / 无模型）的 `CollisionProp()->WorldSpaceAABB()` 返回**退化为一点、零体积**的盒：

1. `nav_mesh.h:492-495` 中 `lo.x == hi.x`、`lo.y == hi.y`，世界网格只圈到单个格子；
2. `nav_mesh.h:523` 的 `IsOverlapping(areaExtent)` 要求两 AABB 在三轴都有交叠区间，零体积盒不含任何区的 extent，
   判定失败 → functor 不被调用 → `4535` 不执行 → NAV 上 CHECKPOINT 保持 0。

这与「补点实体后仍为 0」的实测一致。

## 5. brush 体积如何保证 IsOverlapping 命中

把 `info_changelevel` 挂到一块 6 面实心盒（`make_prism` 生成）上，vbsp 把笔刷打进实体模型，
运行时 `4861` 的 `WorldSpaceAABB()` 返回**模型真实包围盒**（非退化）：

- `nav_mesh.h:492-495` 按真实 lo/hi 圈出覆盖房间的多个网格单元；
- `nav_mesh.h:523` 真实盒与房间内地面 NAV 区 extent 在三轴交叠 → 命中；
- `4535` 对命中区 `SetSpawnAttributes(SPAWN_CHECKPOINT)`。

本方案两盒取**安全室整间几何 AABB**（与 s2 同口径，见 s2 实测表）：

| 房间 | brush AABB lo | brush AABB hi | 尺寸 (x,y,z) |
|---|---|---|---|
| room_A_east（东） | (2125.2, -738.7, 1252.0) | (2525.2, -338.7, 1484.0) | 400 × 400 × 232 |
| room_B_west（西） | (-2778.8, -764.1, 1252.0) | (-2378.8, -364.1, 1484.0) | 400 × 400 × 232 |

## 6. 本批改动与产物

- 不改原载体 VMF；脚本只读载体、写出 s1 变体。
- 构建脚本：`D:\L4D2_Work\_r517\cp_try\s1\build_s1.py`（中文注释）。
- 产物 VMF：`D:\L4D2_Work\_r517\cp_try\s1\r517_cp_s1.vmf`（3,456,235 B）。
- 回读校验：新 VMF 内 `info_changelevel`=2，且均带 brush（脚本断言通过）。

### vbsp 编译

- 命令：`vbsp.exe -game <left4dead2> r517_cp_s1.vmf`（仅 vbsp，不跑 vvis/vrad，不起游戏）。
- **VBSP_RC = 0**；产物 BSP `r517_cp_s1.bsp`（3,990,632 B）。
- 日志 `s1_vbsp.log`：Warning=1（`Fell out of small block heap!`，与基线同属良性），Error/Fatal=0。

## 7. 风险与待上机证据

- **风险1**：`info_changelevel` 官方用法是点实体，brush 形态能否被 vbsp 正常写模型、运行时 `WorldSpaceAABB`
  是否取模型盒，本批无法离线证明；这是本方案最大不确定点。
- **风险2**：`4535` 是 SET 覆盖而非 OR，命中区原有其它 spawn_attr 会被覆盖为 CHECKPOINT，需上机观察。
- **待上机证据**：进图后用 `nav_edit`/控制台观察重叠区是否被打 CHECKPOINT(2048)，覆盖率待实测，本批不预填。
- 本批**未上机**，不构成通过结论。
