# R565 部署硬校验清单（repo ↔ 游戏目录）

口径：逐文件 MD5 比对 `materials/coord2map/`（repo）↔ `left4dead2/materials/coord2map/`（游戏）；
任一不一致即判 DIFF，deploy 脚本遇 DIFF 退出码 1。
校验对象：本轮 9 组材质（vmt / vtf / 可选 _n.vtf）。

| 文件 | repo MD5(前10) | game MD5(前10) | repo 大小(B) | 结论 |
|---|---|---|---|---|
| brick.vmt | 7ea9b2bdf6 | 7ea9b2bdf6 | 306 | SAME |
| brick.vtf | d4a8baaf25 | d4a8baaf25 | 699280 | SAME |
| brick_n.vtf | 8f1ee25889 | 8f1ee25889 | 1398336 | SAME |
| facade_concrete.vmt | e599cb96b9 | e599cb96b9 | 327 | SAME |
| facade_concrete.vtf | f414a574a9 | f414a574a9 | 699280 | SAME |
| facade_concrete_n.vtf | 418992bcb1 | 418992bcb1 | 1398336 | SAME |
| roof.vmt | 34e0de7a6f | 34e0de7a6f | 330 | SAME |
| roof.vtf | c9341fe135 | c9341fe135 | 699280 | SAME |
| roof_n.vtf | a91376c43c | a91376c43c | 1398336 | SAME |
| shopfront.vmt | bfb2cc9ef8 | bfb2cc9ef8 | 340 | SAME |
| shopfront.vtf | a7fdc8a0bb | a7fdc8a0bb | 699280 | SAME |
| shopfront_n.vtf | 3f797e67b0 | 3f797e67b0 | 1398336 | SAME |
| window_glass.vmt | fdbff12315 | fdbff12315 | 321 | SAME |
| window_glass.vtf | 692947b688 | 692947b688 | 699280 | SAME |
| window_glass_n.vtf | 60591278f7 | 60591278f7 | 1398336 | SAME |
| window_lit_warm.vmt | 4e531dffae | 4e531dffae | 125 | SAME |
| window_lit_warm.vtf | f2c7306273 | f2c7306273 | 699280 | SAME |
| window_lit_cool.vmt | b9e4e6f3bc | b9e4e6f3bc | 125 | SAME |
| window_lit_cool.vtf | 02a9619984 | 02a9619984 | 699280 | SAME |
| window_boarded.vmt | d0d856ed6c | d0d856ed6c | 171 | SAME |
| window_boarded.vtf | 7e95a9f5e5 | 7e95a9f5e5 | 699280 | SAME |
| window_boarded_n.vtf | 55ad4b5db0 | 55ad4b5db0 | 1398336 | SAME |
| curtain_glass.vmt | ec80b4cae7 | ec80b4cae7 | 386 | SAME |
| curtain_glass.vtf | 46dbbbaca0 | 46dbbbaca0 | 699280 | SAME |
| curtain_glass_n.vtf | 64f48565d6 | 64f48565d6 | 1398336 | SAME |

**结论：25/25 SAME，0 DIFF。**
