# r517_asset_veg_proxy —— 任务4：草/灌/树三族碰撞代理（本批：有 .phy + ERROR=0 + 三角达标）

日期：2026-12-13 ｜ 离线 studiomdl 编译，未开游戏 ｜ 资产状态：已编译、未实机目视

## 0. 本批边界

- 只做到「每族有 .phy + studiomdl ERROR=0 + 代理三角数达标」。
- 引擎内 vcollide 玩家阻挡判定与实机剪影目视，合并到生产线释放实例后的**一次进图**，本批不开游戏。
- 交付区 `assets\models\vegetation\` 未改动；代理为 gamedir `models\test\` 下的试编桩，未拷入交付区。

## 1. 配置与结果

| 族 | 代表参考体 | 代理形态 | 代理三角 | 上限 | ERROR | .phy |
|---|---|---|---|---|---|---|
| grass 草 | r517_grass_01.smd | 八棱柱 R15×H46 | 32 | ≤40 ✅ | 0 | 1088 B ✅ |
| shrub 灌木 | r517_shrub_01.smd | 八棱柱 R26×H40 | 32 | ≤80 ✅ | 0 | 1088 B ✅ |
| tree 树 | r517_tree_01.smd | 单凸块包主干 R7×H72（枝叶不碰） | 32 | ≤150 ✅ | 0 | 1086 B ✅ |

- 三族 rc=0、ERROR 行数=0（`^error` 扫描），.phy 全部落盘。
- 代理三角独立复核：每份 phys SMD 材质块=32（=32 三角），与上限比对通过。
- 编译日志：`D:\r517_staging\proxy\<族>\proxy_<族>_build.log`。

## 2. 参考体包围盒（实测，供后续覆盖微调）

- grass：x[-21.708, 16.039]，y[-10.109, 15.980]，z[0, 44.484]
- shrub：x[-19.367, 29.177]，y[-22.373, 24.294]，z[0, 45.997]
- tree：x[-36.173, 35.928]，y[-30.158, 27.991]，z[0, 85.387]

## 3. 编译器备注（均非 ERROR）

- `WARNING: Error with convex elements …, building single convex!!!!` + `1 convex sub-parts`：
  八棱柱为凸体，$concave 多包分解未触发，落单凸包；机制被接受，.phy 正常产出。
- `2-dimensional geometry` WARNING 来自参考体薄叶卡，与代理无关。
- srctools `split_collision()`（smd.py:768–803）只做连通岛划分、不做凸包分解，单棱柱代理用不到，故未调用。

## 4. 待跑清单（一句话，等生产线释放实例后一次进图）

> 一次进图内同时：目视三族剪影 + 用 `vcollide` 试草/灌/树代理是否阻挡玩家，并按参考体包围盒微调代理覆盖范围，再决定是否把 $collisionmodel 正式绑定到九变体并重编译。

## 5. 脚本（tool\blender\）

- `r517_veg_proxy.py`：八棱柱代理生成 + QC 挂 $collisionmodel($concave) + 编译 + 收 ERROR/.phy/三角数。

信心指数：8（ERROR/.phy/三角数均本机实证；代理覆盖是否合身、vcollide 是否阻挡未实机，按批次合并进图，标注为待观察）。
