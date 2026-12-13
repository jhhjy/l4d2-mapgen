# R189 metro_c3 启动阻塞与长椅复验

## 结论

R189 把“游戏起不来”定位到 `bin\libcef.dll` 的 `0x80000003` 崩溃，不是 `metro_c3` 的 BSP。用 `-nocef` 能偶尔绕过；把 `libcef.dll` 临时移走后，R188 的 `AC973B...` 连续两次载入成功，`BAD=[]`。

长椅仍然不成立：R185 的 `bench_indoor001a` 在抬到 17.5° 后仍不可见；换成 `bench001`、贴西墙落到地面后，BSP 文本里有实体，但默认和 17.5° 都拍不到。该次改动已回滚，R189 没有净新增地图改动。

## 启动排查

| 尝试 | 结果 |
|---|---|
| 直接 `left4dead2.exe` | `2147483651`，无 `console.log` |
| Steam `-applaunch 550` | 窗口短暂出现，进程随即退出，无 `console.log` |
| `-nocef` 直接启动 | 第一次成功：`Map: metro_c3`、6,265 B、`BAD=[]`；第二次又 `2147483651` |
| 临时移走 `bin\libcef.dll` + `-nocef` | 连续两次成功：6,968 B、`BAD=[]` |

Windows 应用日志：

- `left4dead2.exe`，故障模块 `libcef.dll`，版本 `1.989.464.0`
- 异常代码 `0x80000003`，偏移 `0x0002f2a0`

`libcef.dll` 已还原到游戏目录；没有永久删除。以后跑图测试前，若要稳定启动，可临时把 `bin\libcef.dll` 移到 D 盘备份，测试结束后立即还原；不要把它当成正式修复。

## 长椅复验

### R185 原版

- `r185_metro_c3_wall_bench`、`bench_indoor001a`、`(-960,-2020,-747)`、`angles 0 0 0`。
- 默认镜头 `pos -794.39 -2019.36 -685.97`、`ang 49.19 -179.62`：不见。
- 抬到 `pitch 17.51`：墙面完整可见，仍不见。不是仰角不够，是实体/模型没有渲染。

### bench001 替换版

- 临时脚本：`tool/r189_metro_c3_bench001.py`。
- 实体：`r189_metro_c3_wall_bench`、`models/props_urban/bench001.mdl`、`(-968.10,-2020,-766.50)`、`angles 0 90 0`、`modelscale 0.6`、`solid 0`。
- BSP 36,281,028 B，SHA256 `EFB192743C369DFE39D0EB4056D6A2BEEB3BFAE8B2EDB456EC87C6BD86BBFB7D`；VMF `20C771CB...`。
- BSP 文本确认实体在 `ENTITIES` 内（未再跑完整 `srctools` 解析）；载入 `BAD=[]`；默认与 17.5° 都没有长椅。
- 已回滚到 R188 的 `AC973B...`；VMF 与游戏副本同步还原。

## 当前状态

- `metro_c3` 最终仍是 R188：BSP 36,281,042 B、`AC973B9C00316F69D0B69C79A9B47207DC52244AFAE96ABD64C21F22645A66E2`；VMF 7,493,182 B、`7C9A03B4...`；源/游戏同哈希。
- 15 图巡检仍以 R188 的 75/75 为准。
- `skyscraper_c2` 未动，仍为 R186 `B329D9BC...`。
- R185 长椅视觉欠账仍在；R189 没有净新增地图改动。
- 启动环境已还原：`libcef.dll` 回到 `bin\libcef.dll`。

## 备份

- `D:\L4D2_Work\r189_libcef.dll.bak`：已移回，当前不存在。
- `D:\L4D2_Work\r189_metro_c3_before_bench001`：R188 BSP/VMF/游戏 BSP。
- `D:\L4D2_Work\r188_metro_c3_before_entfix`：更早的 F658 基线。

## 下一步

1. 长椅不要再贴西墙盲试。先在 **开阔地面、远离墙体** 放一个 `bench_indoor001a`（该模型在 metro 里已有三个 `platform_bench`，预缓存最稳），默认镜头能拍到再谈贴墙。
2. 若开阔地面也不渲染，检查该图的 `modelprecache` 与 `prop_dynamic` 实体是否被 PVS/leaf 剔除；必要时改 `prop_static` 并重新编译，而不是继续追加 ENT。
3. 启动测试继续用临时移走 `libcef` 的方式；每次测试前先确认 `console.log` 已生成，再键控。
