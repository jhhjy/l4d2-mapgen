# R214 maze_alone 破车、停车牌与街牌静态化

## 改动

- 3 辆 `cara_82hatchback_wrecked` 从动态转静态，原 `solid=6`，补 160×160×55 玩家夹具体。
- 3 个 `stopsign01` 从动态转静态，补 20×20×62 夹具体。
- 13 个自由街牌（8 个街景循环 + 5 个中央主线循环）从动态转静态；原本 `solid=0`，不补夹具体。
- 合计 19 件转静态：静态 76 → 95，动态 50 → 31，BSP entities 442 → 423，夹具体 41 → 47 个 brush。
- 纸箱、木托盘、油桶火盆、施工灯、发电机开关、检查点门框保持动态。

## 发布链

- BSP `14,350,568 B`，SHA256 `98D0316D72A21E7E2CFA7416D1F4FD006D21D558B49506515123F55070758C8D`。
- NAV `262,295 B`，SHA256 `79909CC7998D878B1B6083E5A8188DA95FE17042996532A148C7FD83087CE289`。
- VMF `1,779,444 B`，SHA256 `56C97E42A6C3628E243407E996D13FA285DDD9CFE1090D1B8030060C18FC77A0`；`prop_static=95`、`prop_dynamic=31`、`TOOLS/TOOLSPLAYERCLIP` 282 次引用、47 brush。
- route `17,103 B`，SHA256 未变 `93CE7479...`；PVS `614,872 B`，HDR `5,197,980 B`。
- 独立包 `14,613,524 B`，4 entries，SHA256 `5D0A69932B15B8D2AD5342279731E9D8D42B79F4725CBAACF7F225B2EA8B5735`。
- 战役包 `78,986,277 B`，191 entries，SHA256 `661F29F6D24455C5F2B4B6361B67F850D4F46B5C4405DA3EA6469DD9C9295BCF`。
- 两包变化条目只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`。
- 15 图巡检 `75/75`，`maze_alone static_props=95`，游戏 BSP / 包条目均匹配。
- console：bad link 0、Engine Error 0、missing dictionary 0、model error 0；fog cheat 16 条为既有行为。

## 碰撞与走查

- 破车 `640 640`，夹具体北缘 `720`；从 `640 840 62` 朝南推 2 秒，停在 `640 736.03 62.03`。玩家中心距车心 96，距夹具体缘 16，正好玩家 hull 半径；15 秒后位置不变。
- 完整主路 18 秒三人向广场推进，40 秒 Ellis / Rochelle / Coach 三人都入镜，烧木闸提示存在。

## 限制

- 只撞了 1 辆破车，另外 2 辆车和 3 个停车牌没有逐件顶撞。
- 13 个街牌原本无碰撞，保持可穿过。
- 40 秒机位里，后墙顶仍能看到 3 根细白杆，只有杆、牌面不可读。本轮只把街牌转静态，没有调整位置与朝向，不能证明牌面贴墙。
- 静态件 95 仍低于其他图 159～1680，但已比 R213 的 76 明显接近。
- `route.json detail.staticProps=46` 仍未统计本轮 19 件，生成器没有同步该字段。

## 证据

- `reports/r214_build.log`
- `reports/r214_nav_generate.log`
- `reports/r214_vvis_fast.log`
- `reports/r214_nav_patch.log`
- `reports/r214_repack.log`
- `reports/r214_allmaps_audit_run.log`
- `reports/R214_repack_audit.json`
- `reports/R214_allmaps_audit.json`
- `reports/r214_fullroute.log`
- `reports/r214_fullroute_18s.png`
- `reports/r214_fullroute_40s.png`
- `reports/r214_car_view.png`
- `reports/r214_car_clip.png`
- `reports/r214_car_15s.png`
- `reports/r214_car_clip.log`
