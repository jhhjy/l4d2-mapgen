# R211 `maze_alone` 地面小件全静态化

## 这轮只做一件事

把全部 28 个地面小件从动态件转成 `prop_static`，静态件从 20 增加到 32，并给新增大件补玩家夹具体。

## 为什么选这个

R210 的 15 图审计里，`maze_alone` 静态件只有 20，其他图是 159～1680。它是当前最弱、最空的图。R211 不新增布局，只把已有的地面杂物全部静态化，提升密度和静态光照质量。

## 改动

- `MAZE_STATIC_FLOOR_COUNT` 默认值 `16 → 28`。
- 模型池只保留已验证可编译的 6 类：垃圾桶、轮胎、公路桶、报刊箱、消防栓、静态木箱。
- 新增 12 件静态件：

| 模型 | 位置 |
| --- | --- |
| 消防栓 | `416 1240` |
| 静态木箱 | `40 1923` |
| 消防栓 | `3206 728` |
| 静态木箱 | `3288 1120` |
| 消防栓 | `3707 984` |
| 报刊箱 | `1387 2600` |
| 静态木箱 | `3185 1240` |
| 静态木箱 | `1496 1668` |
| 消防栓 | `1131 2600` |
| 垃圾桶 | `1240 1156` |
| 轮胎 | `1164 3112` |
| 报刊箱 | `3468 3112` |

大件按 `_STATIC_CLIP_SIZES` 补 `TOOLS/TOOLSPLAYERCLIP`，轮胎不补。台板 4 件、烧木闸 Kill 链接、侧路 14 个夹具体都没动。

## 计数

- `prop_static=32`，R210 是 20。
- `prop_dynamic=94`，R210 是 106；少掉的 12 个就是转成静态的地面件。
- `TOOLS/TOOLSPLAYERCLIP` 引用 174 次，29 个 brush；R210 是 108 次、18 个 brush。
- `route.json` 的 `detail` 仍只统计地面件：`staticProps=28`、`playerClips=25`；台板 4 件不在该字段。

## 编译与发布

- BSP `15,835,564 B`，SHA256 `1A7A38D0A89109056445BEEAFEB6FD29242D721F61CB39B84506AE4B66402991`
- NAV `259,112 B`，SHA256 `B6EAF460292012549B99D42A02B237E56D7968CDA7D2C2A37F8F860CD636CE0A`
- VMF `1,749,925 B`，SHA256 `D327D3901A30661E92B508BC7EB94BBD6AB50FD6E2992DF9FEA89F90E2E00304`
- PVS `614,872 B`，HDR `5,198,652 B`，entities `486`
- 独立包 `16,095,337 B`，4 entries；战役包 `80,468,090 B`，191 entries
- 两个包变化条目都只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`

## 回归

- console：`bad input/output link` 0、`Extinguish` 0、`Engine Error/0x80000003/Host_Error` 0、`missing stringtable dictionary` 0。
- 完整主路 BOT：18 秒 Ellis 近景、Rochelle/Coach 远景，三人 active，烧木闸烧穿提示仍在；40 秒 Coach/Rochelle 在广场中央，Ellis active 但未入镜，HUD `2400 1935 158.03`。
- 15 图巡检：`75/75`、`all_pass=true`；`maze_alone` 行 `static_props=32`、`pvs=614872`。

## 视觉抽查

`r211_newspaper_close.png` 在 `1387 2645` 朝南拍，画面左侧能看到新增静态木箱和地面杂物；`r211_newspaper_clip.png` 右侧能看到新增报刊箱，但这张被 Tank 打断，只作外观证据，不作碰撞证据。

## 没做

- 新增 12 件的碰撞只抽到报刊箱，且被 Tank 打断，没有有效停点；消防栓、垃圾桶、木箱三类旧件已有 R207 停点，新位置没逐件顶撞。
- `maze_alone` 静态密度 32，仍是 15 图最低，但比 R210 的 20 提升 60%。
- `route.json` 的 `detail` 仍不统计台板 4 件，这是旧统计口径，本轮没改。
