# R220b island_c2 灯光否决 + route.json 统计校正

## 结论

`island_c2` 出生浴室的补光尝试连续三轮都不成立，地图 BSP 已原样回滚。本轮唯一落地改动是 `maze_alone.route.json` 的统计校正：`staticProps 46→92`、`playerClips 25→56`。

## island_c2 灯光实测

出生点 `-2318.26 -2374.84 1237.86`，上方是真实 400×400 木顶板，底面 z=1376，材质 `island_wood`，不是天空；该点原本已有一盏 `light`（z=1352）。

| 方案 | 结果 | 证据 |
| --- | --- | --- |
| `prop_dynamic` 吸顶灯模型 | 不渲染 | `r220_island_ceiling.png` |
| `prop_dynamic_override` + `modelscale 0.8` | 仍不渲染 | `r220_island_ceiling3.png` |
| 下移到顶板下 24 单位 | 仍不渲染 | `r220_island_ceiling2.png` |
| `light_dynamic` 亮度 6.0 / 距离 380 | 中心亮度 54.3→54.4，基本无效 | `r220_island_after2.png` |
| `env_sprite` 嵌入式光晕 | 不显示 | `r220_island_glow2.png` |
| 改原灯 `_light 520` + vrad | 54.3→53.8，无改善 | `r220_island_vrad.png` |
| 同步 `_lightHDR 520` + 再烘 vrad | 54.3→55.2，仅 +0.9 | `r220_island_hdr.png` |

原灯参数：`_light "255 236 200 320"`、`_lightHDR "-1 -1 -1 1"`、`_distance 420`。把 HDR 也改成 520 后，vrad 两次各 52/51 秒，BSP 从 12,002,372 B 涨到 24,274,972 B，但画面亮度只提升 0.9，说明这盏灯不是该房间的主光，继续加亮不值得。

## 回滚

- 工程 `maps/campaign/island_c2.bsp`：`12,002,372 B`，SHA256 `45BA8D93DFBA71E3E9987F0D4CA339AB288DB2C7146B4519505CA21A95E70675`。
- 游戏 loose `...\left4dead2\maps\island_c2.bsp`：同一 SHA256。
- 试验备份已归档到 `D:\L4D2_Work\r220\island_c2.bsp.bak-r220b-20261130-115610`。
- console：`BAD=0 DICT=0 ENGINE=0`。

## route.json 校正

`maps/maze_alone.route.json` 原值来自旧版 detail 统计，已低于当前 VMF 实际：

| 字段 | 旧值 | 新值 | 实测来源 |
| --- | --- | --- | --- |
| `detail.staticProps` | 46 | 92 | VMF `prop_static` 实体 92 |
| `detail.playerClips` | 25 | 56 | VMF 含 `TOOLS/TOOLSPLAYERCLIP` 的 solid 块 56 |

备份：`D:\L4D2_Work\r220\maze_alone.route.json.bak-r220`。

这不会改地图 BSP，只让桌面控制台读到真实统计，避免继续用 46/25 做判断。

## 下一步

`island_c2` 出生浴室不要再加灯。若要做视觉改善，优先换房间或换图；`metro_c1` 与 `island_c2` 都需要“真实天花面 + 光源实际贡献”双重验证，不能靠模型或动态灯硬补。

## R220c 静态道具版补测

最后按正确链路试了一次：把 `prop_static` 吸顶灯写进临时 VMF，`vbsp -onlyprops` 只更新静态道具，`props 173→174`，再跑 `vrad -StaticPropLighting -StaticPropPolys -final`，耗时 843 秒。实拍仍然看不到灯罩，只看到原来的光斑，判定模型本身不适合该低矮木顶；BSP 已再次回滚，未落盘。

- 证据：`reports/r220c_island_static.png`
- 临时工程：`D:\L4D2_Work\r220c`
- 最终 BSP 仍为 `12,002,372 B` `45BA8D93...`
