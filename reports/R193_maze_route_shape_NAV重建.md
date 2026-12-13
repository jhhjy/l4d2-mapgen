# R193：主线 `maze_route_shape` NAV 真正重建

日期：2026-11-30  
范围：只改 `maze_route_shape` 的 BSP + NAV，不碰 15 图、不改 `route.json`、不重编译 VMF。

## 结论

R192 遗留的 `maze_route_shape.nav` 是 `maze_alone.nav` 的 stale 副本（149,027 B，头部 BSP 尺寸 19,910,072，与当前 BSP 13,638,604 不符）。R193 用游戏内 `nav_generate` 真正重建，6.6 秒完成，生成 1,737 个区域，`0 connection blockers`，保存为 229,070 B。

随后发现：`nav_generate` 会把 BSP 重写并补上 stringtable；如果直接恢复旧 BSP，载入会刷 `Map maze_route_shape missing stringtable dictionary, don't ship this way!!!`。因此最终采用带 stringtable 的新 BSP，并把 NAV 头中的 `bsp_size` 从 13,638,604 同步为 15,130,980；再次载入后警告消失，3 个 BOT 正常激活，NAV 没有被重新生成。

## 最终文件

| 文件 | 大小 | SHA256 |
|---|---:|---|
| `maps/maze_route_shape.bsp` | 15,130,980 B | `B72898D523632E59C67D21562636ACD30D170769E153C3B99BFEF47EC3062ED6` |
| `maps/maze_route_shape.nav` | 229,070 B | `3C291D3C19F2E951D438FE385D30B941D186B53FF7D589BB855DDACC690C37EB` |
| `maps/maze_route_shape.vmf` | 1,623,705 B | `077507C5F6BFE71E04F820367623304AD1FB38DE0BAE7E77B67FCDDB329D0045`（未改） |

源文件与游戏副本 BSP/NAV 哈希一致：

- `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_route_shape.bsp`
- `D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_route_shape.nav`

## NAV 头校验

- magic `0xFEEDFACE`
- version `16`
- subversion `0`
- 保留字段 `14`
- `bsp_size = 15,130,980`，与新 BSP 文件大小完全一致

旧 NAV 头 `bsp_size = 19,910,072`，这是它属于 `maze_alone` 的另一条直接证据。

## 生成与 BOT 验证

`nav_generate` 日志关键行：

```text
0 connection blockers found!
Generating Navigation Mesh...
Created new fencetop area 1737(...)
Generation complete!  6.6 seconds elapsed.
Navigation map '...\maze_route_shape.nav' saved.
```

BOT 测试命令：`sv_cheats 1;sb_add;sb_add;sb_add;status`。日志列出：

```text
#  3 "Coach" BOT active
#  4 "Ellis" BOT active
#  5 "Rochelle" BOT active
```

第二次测试日志中没有 `missing stringtable dictionary`，也没有 `Generating Navigation Mesh`，说明游戏直接复用了新 NAV。

## 证据文件

- `reports/r193_nav_generate_run.log`：首次 `nav_generate` 的控制台尾段，含 0 blocker、1737 区域、6.6 秒、保存路径。
- `reports/r193_nav_bot_test_synced_run.log`：同步 BSP/NAV 后的 BOT 测试控制台尾段。
- `reports/r193_nav_bot_test_synced_console.log`：完整 `console.log` 副本。
- `reports/r193_nav_bot_test.png`：首次 BOT 测试，HUD 已出现 Coach / Ellis / Rochelle。
- `reports/r193_nav_bot_test_synced.png`：同步后 BOT 测试，HUD 同样有 3 个 BOT。
- `reports/r193_nav_validate.json`：结构化校验数据。

## 回滚与备份

- `D:\L4D2_Work\r193_before_nav\maze_route_shape.bsp`：R192 原 BSP，13,638,604 B、`CCAAE5E4...`
- `D:\L4D2_Work\r193_before_nav\maze_route_shape.nav`：原 stale NAV，149,027 B、`73510B45...`
- `D:\L4D2_Work\r193_nav_generated\maze_route_shape.navgen.bsp`：`nav_generate` 重写后的 BSP，15,130,980 B
- `D:\L4D2_Work\r193_nav_generated\maze_route_shape.nav`：未改头的生成 NAV，头部 BSP 尺寸 13,638,604

## 局限

- 这是运行期 `nav_generate` 产物，不是 VMF 编译期 baked NAV；将来重新编译 BSP 后必须再生成一次。
- 新 BSP 是引擎重写后的 15,130,980 B，比原 BSP 大 1,492,376 B；本轮没有重编译 VMF，lightmap/PVS/brush 未变。
- BOT 测试只验证了 BOT 激活和 NAV 被复用，没有验证 BOT 从出生区一路走过楼梯、台面、烧木闸到终点的完整寻路。
- 15 图本轮未改；`75/75` 仍是 R192 的巡检结论，不是 R193 重跑。
