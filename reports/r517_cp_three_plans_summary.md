# r517 CHECKPOINT 三方案对比汇总（本批离线，未上机）

> 本批三条方案各自独立目录 `D:\L4D2_Work\_r517\cp_try\s1|s2|s3\`，产物互不覆盖。
> **本批未上机、未起游戏、未占游戏进程；s1/s2 仅完成 VMF 改动 + vbsp 编译（RC=0），
> s3 仅离线脚本 + 回读。所有覆盖率/生效结论待上机验证，本批不预填数字。**

## 一、三方案对比表

| 维度 | s1 · info_changelevel 体积化(brush) | s2 · func_nav_attribute_region 扩整间 | s3 · 离线 NAV 直写位 |
|---|---|---|---|
| **改哪一层** | 实体层：点实体→带盒 brush，改 `info_changelevel` 的 AABB | 实体层：扩 `func_nav_attribute_region` 到整间 | 数据层：直接改磁盘 NAV 的 `spawn_attr` u32 |
| **引擎路径** | terrornav.cpp:4857 扫类名→4861 WorldSpaceAABB→4862 ForAllAreasOverlappingExtent→4535 SET CHECKPOINT | terrornav.cpp:6104 Init→6117 IsOverlapping→6124 startsolid→6126 OR spawnflags | 无引擎参与；nav_parser 结构游走 + 字节原地补丁 |
| **预期覆盖率机制** | 真实盒 AABB 圈住房间网格，523 IsOverlapping 命中地面区 | 整间盒包住房内地面区，6117 AABB + 6124 startsolid 双确认后 OR 2048/8192 | 质心落房间 AABB 的 28 区（A18/B10）OR 两位置位 |
| **需要什么引擎证据** | 进图后房内区是否被打 2048；`info_changelevel` brush 模型是否被 WorldSpaceAABB 取到 | 进图后房内区是否被打 2048/8192；6124 startsolid 是否成立 | 引擎读盘后位是否保留、是否被覆写（二次序列化证明） |
| **风险** | ① info_changelevel 官方为点实体，brush 形态离线无法证明被写模型/取盒；②4535 是 SET 覆盖，会清掉原其它位 | ① 整间盒若未包住区中心，6124 可能漏；② 8192 尸潮影响待观察 | 无引擎二次序列化证明，裁定31③**不算通过**，仅旁路 |
| **本批状态** | VMF 变体 + vbsp RC=0（BSP 3,990,632 B，Warn=1 良性，Err=0） | VMF 变体 + vbsp RC=0（BSP 3,988,244 B，Warn=1 良性，Err=0） | 脚本跑通 + 回读 OK（3177区/字节不变/28区置位），不算通过 |

## 二、产物索引

- s1：`cp_try\s1\build_s1.py`、`r517_cp_s1.vmf`、`r517_cp_s1.bsp`、`s1_vbsp.log`；设计说明 `reports\r517_cp_s1_design.md`
- s2：`cp_try\s2\build_s2.py`、`r517_cp_s2.vmf`、`r517_cp_s2.bsp`、`s2_measure_table.json`、`s2_vbsp.log`；设计说明 `reports\r517_cp_s2_design.md`
- s3：`cp_try\s3\patch_nav_bits.py`、`r517_cp_s3_offline.nav`、`rooms.json`、`s3_readback.json`；说明 `reports\r517_cp_s3_offline.md`

## 三、上机顺序建议

1. **先上 s2**：官方 21/23 图走此路径，OR 叠加保留原有位，几何扩整间直接对症薄盒 0.0084% 漏检，机制最贴近官方用法，最可能一次打通。
2. **次上 s1**：作为对照验证 `info_changelevel` brush 化是否可行；若 s2 已通，s1 仅作机制备份。
3. **s3 不进通过线**：仅作离线旁路/应急，裁定31③ 不算通过，不承担验收。

> 顺序原则：先验官方有据的 s2，再试非官方的 s1；s3 永远不替代引擎证据。

## 四、本批边界声明

- 未启动游戏、未键控、未占用游戏进程；vbsp 串行执行，未与其它腿并发。
- s1/s2 的 vbsp 均 RC=0，仅代表几何编译通过，**不代表引擎生效**。
- 所有覆盖率数字（含 28 区、0.8813%）均为离线口径，待上机实测，禁止当作验收结论。
