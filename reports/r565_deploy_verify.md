# R565 部署硬校验清单（repo ↔ 游戏目录）

口径：逐文件 MD5 比对 `materials/coord2map/`（repo）↔ `left4dead2/materials/coord2map/`（游戏）；
任一不一致即判 DIFF，deploy 脚本遇 DIFF 退出码 1。同步范围：repo 下全部 .vmt/.vtf（repo 为唯一源）。

| 文件 | repo MD5(前10) | game MD5(前10) | repo 大小(B) | 结论 |
|---|---|---|---|---|
| brick.vmt | 0f415460b8 | 0f415460b8 | 290 | SAME |
| brick.vtf | 22c52908e1 | 22c52908e1 | 4194524 | SAME |
| brick_n.vtf | f35513b85c | f35513b85c | 4194524 | SAME |
| curtain_glass.vmt | 1d43f72f98 | 1d43f72f98 | 370 | SAME |
| curtain_glass.vtf | c4b9f13302 | c4b9f13302 | 4194524 | SAME |
| curtain_glass_n.vtf | 6030d0cc7b | 6030d0cc7b | 4194524 | SAME |
| facade_concrete.vmt | aadd957c51 | aadd957c51 | 311 | SAME |
| facade_concrete.vtf | 988c5f4728 | 988c5f4728 | 4194524 | SAME |
| facade_concrete_n.vtf | 86bda34f7c | 86bda34f7c | 4194524 | SAME |
| ground_asphalt_a.vmt | 85b59f1d73 | 85b59f1d73 | 313 | SAME |
| ground_asphalt_a.vtf | 03505ab0d5 | 03505ab0d5 | 4194524 | SAME |
| ground_asphalt_a_n.vtf | c5cd51a50c | c5cd51a50c | 4194524 | SAME |
| ground_asphalt_b.vmt | eddf7eaa17 | eddf7eaa17 | 313 | SAME |
| ground_asphalt_b.vtf | a50df7d57a | a50df7d57a | 4194524 | SAME |
| ground_asphalt_b_n.vtf | 314f2414c7 | 314f2414c7 | 4194524 | SAME |
| ground_crosswalk.vmt | 694085d1b7 | 694085d1b7 | 316 | SAME |
| ground_crosswalk.vtf | 94a47b6c92 | 94a47b6c92 | 4194524 | SAME |
| ground_crosswalk_n.vtf | 8112115d99 | 8112115d99 | 4194524 | SAME |
| ground_curb.vmt | 4215b22a94 | 4215b22a94 | 306 | SAME |
| ground_curb.vtf | bdac3fba06 | bdac3fba06 | 4194524 | SAME |
| ground_curb_n.vtf | a871300d66 | a871300d66 | 4194524 | SAME |
| ground_sidewalk_a.vmt | d509b13033 | d509b13033 | 181 | SAME |
| ground_sidewalk_a.vtf | 1b8bb538a5 | 1b8bb538a5 | 4194524 | SAME |
| ground_sidewalk_a_n.vtf | 8830ea3681 | 8830ea3681 | 4194524 | SAME |
| ground_sidewalk_b.vmt | 9e400b23ef | 9e400b23ef | 181 | SAME |
| ground_sidewalk_b.vtf | 0d7cd45a20 | 0d7cd45a20 | 4194524 | SAME |
| ground_sidewalk_b_n.vtf | 42b7c745f0 | 42b7c745f0 | 4194524 | SAME |
| ground_soil.vmt | ea289ed9db | ea289ed9db | 165 | SAME |
| ground_soil.vtf | 034b2e914f | 034b2e914f | 4194524 | SAME |
| ground_soil_n.vtf | 95999425a0 | 95999425a0 | 4194524 | SAME |
| island_damp.vmt | 064cdc7dff | 064cdc7dff | 308 | SAME |
| metro_tactile_yellow.vmt | 554baed909 | 554baed909 | 211 | SAME |
| metro_tactile_yellow.vtf | 961ab73310 | 961ab73310 | 1398320 | SAME |
| rain_far_1.vmt | b4f029e2aa | b4f029e2aa | 104 | SAME |
| rain_far_1.vtf | 8723cfc85b | 8723cfc85b | 5592624 | SAME |
| rain_far_2.vmt | 15521ec074 | 15521ec074 | 104 | SAME |
| rain_far_2.vtf | 89d3bcba54 | 89d3bcba54 | 5592624 | SAME |
| rain_near_1.vmt | 90c0d44e19 | 90c0d44e19 | 105 | SAME |
| rain_near_1.vtf | 4ba9a1acae | 4ba9a1acae | 5592624 | SAME |
| rain_near_2.vmt | 147bdcaa3a | 147bdcaa3a | 105 | SAME |
| rain_near_2.vtf | c994e4177b | c994e4177b | 5592624 | SAME |
| roof.vmt | a0aa49596d | a0aa49596d | 314 | SAME |
| roof.vtf | 3810668c70 | 3810668c70 | 4194524 | SAME |
| roof_n.vtf | 077fe316c9 | 077fe316c9 | 4194524 | SAME |
| roof_shingle.vmt | 23f322ed38 | 23f322ed38 | 112 | SAME |
| roof_shingle.vtf | 61f13405e6 | 61f13405e6 | 1048679 | SAME |
| shopfront.vmt | d6a31dac5c | d6a31dac5c | 324 | SAME |
| shopfront.vtf | 98bfdf7c85 | 98bfdf7c85 | 4194524 | SAME |
| shopfront_n.vtf | 87b8bafe03 | 87b8bafe03 | 4194524 | SAME |
| window_boarded.vmt | d0d856ed6c | d0d856ed6c | 171 | SAME |
| window_boarded.vtf | 7e95a9f5e5 | 7e95a9f5e5 | 699280 | SAME |
| window_boarded_n.vtf | f9007b7fe5 | f9007b7fe5 | 4194524 | SAME |
| window_glass.vmt | bc733b09a4 | bc733b09a4 | 305 | SAME |
| window_glass.vtf | bf29fa9f6e | bf29fa9f6e | 4194524 | SAME |
| window_glass_lit2.vmt | 68bf82a817 | 68bf82a817 | 169 | SAME |
| window_glass_lit2.vtf | cffed79903 | cffed79903 | 1398304 | SAME |
| window_glass_n.vtf | f054eb80dd | f054eb80dd | 4194524 | SAME |
| window_lit_cool.vmt | b9e4e6f3bc | b9e4e6f3bc | 125 | SAME |
| window_lit_cool.vtf | 02a9619984 | 02a9619984 | 699280 | SAME |
| window_lit_warm.vmt | 4e531dffae | 4e531dffae | 125 | SAME |
| window_lit_warm.vtf | f2c7306273 | f2c7306273 | 699280 | SAME |

**结论：61/61 SAME，0 DIFF。**

## 复验记录 2026-12-18 20:11:40

- 同步文件数：61；SAME：61；DIFF：0
- 本次重拷：0 个；DIFF 清单：无
