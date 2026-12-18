# R565 部署硬校验清单（repo ↔ 游戏目录）

口径：逐文件 MD5 比对 `materials/coord2map/`（repo）↔ `left4dead2/materials/coord2map/`（游戏）；
任一不一致即判 DIFF，deploy 脚本 `tool/deploy_r565_materials.py` 遇 DIFF 退出码 1。
校验时间：2026-12-18；对象：本轮 9 组材质（vmt / vtf / 可选 _n.vtf）。

| 文件 | repo MD5(前10) | game MD5(前10) | repo 大小 | game 大小 | 结论 |
|---|---|---|---|---|---|
| brick.vmt | b974260af7 | b974260af7 | 170 | 170 | SAME |
| brick.vtf | a987b8f528 | a987b8f528 | 699280 | 699280 | SAME |
| brick_n.vtf | aa65e81a76 | aa65e81a76 | 1398336 | 1398336 | SAME |
| facade_concrete.vmt | c1944329c9 | c1944329c9 | 177 | 177 | SAME |
| facade_concrete.vtf | 071152e8d7 | 071152e8d7 | 699280 | 699280 | SAME |
| facade_concrete_n.vtf | 46eca80184 | 46eca80184 | 1398336 | 1398336 | SAME |
| roof.vmt | 4ee6a3be1b | 4ee6a3be1b | 152 | 152 | SAME |
| roof.vtf | 67343542f2 | 67343542f2 | 699280 | 699280 | SAME |
| roof_n.vtf | c4092e8005 | c4092e8005 | 1398336 | 1398336 | SAME |
| shopfront.vmt | 89bec7896e | 89bec7896e | 298 | 298 | SAME |
| shopfront.vtf | e8c396b803 | e8c396b803 | 699280 | 699280 | SAME |
| shopfront_n.vtf | 71469e0691 | 71469e0691 | 1398336 | 1398336 | SAME |
| window_glass.vmt | bc733b09a4 | bc733b09a4 | 305 | 305 | SAME |
| window_glass.vtf | 6ae31b8abd | 6ae31b8abd | 699280 | 699280 | SAME |
| window_glass_n.vtf | 6692802e81 | 6692802e81 | 1398336 | 1398336 | SAME |
| window_lit_warm.vmt | 4e531dffae | 4e531dffae | 125 | 125 | SAME |
| window_lit_warm.vtf | f8e744cddc | f8e744cddc | 699280 | 699280 | SAME |
| window_lit_cool.vmt | b9e4e6f3bc | b9e4e6f3bc | 125 | 125 | SAME |
| window_lit_cool.vtf | e5bbb0f7a6 | e5bbb0f7a6 | 699280 | 699280 | SAME |
| window_boarded.vmt | d0d856ed6c | d0d856ed6c | 171 | 171 | SAME |
| window_boarded.vtf | 9e5ea5c85e | 9e5ea5c85e | 699280 | 699280 | SAME |
| window_boarded_n.vtf | 31532c762a | 31532c762a | 1398336 | 1398336 | SAME |
| curtain_glass.vmt | 8289a04c0b | 8289a04c0b | 344 | 344 | SAME |
| curtain_glass.vtf | 816681ab1c | 816681ab1c | 1398336 | 1398336 | SAME |
| curtain_glass_n.vtf | 263ebd7dc5 | 263ebd7dc5 | 1398336 | 1398336 | SAME |

**结论：25/25 SAME，0 DIFF。**

> 备注：主代理 18:17–18:25 实测 game 侧 concrete/roof 仍为旧文件（concrete.vtf 262247B、roof.vtf 1048679B），系首轮镜像后、deploy 重拷前的时间窗；重跑 `deploy_r565_materials.py` 后上述四文件已重拷并复验 SAME。并发纪律：每次编译/进图前必须先跑该校验，避免别的子代理回写旧材质后误用。
