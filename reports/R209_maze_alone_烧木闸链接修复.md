# R209 `maze_alone` 烧木闸链接修复

## 唯一改动

`tool/make_maze_alone.py` 里，烧木闸逻辑继电器的两个灭火输出：

- 旧：`logic_relay OnTrigger -> env_fire Extinguish`，延迟 10 秒。
- 新：`logic_relay OnTrigger -> env_fire Kill`，延迟 10 秒。

原因：`env_fire` 的 `Extinguish` 输入和 `logic_relay` 的 `OnTrigger` 输出类型不匹配，console 每次加载地图都报：

```
!! ERROR: bad input/output link:
!! env_fire(maze_wood_fire_0a/0b,Extinguish) doesn't match type from logic_relay(maze_wood_relay_0)
```

`Kill` 是所有实体都接受的通用输入，10 秒后火实体与闸门一起清掉，灭火的玩法结果不变。

## 验证

- VMF：`Extinguish` 引用 0；`Kill` 引用 2，目标分别是 `maze_wood_fire_0a`、`maze_wood_fire_0b`。
- console：`bad input/output link` 0 次，`Extinguish` 0 次，`Engine Error` / `0x80000003` / `Host_Error` 0 次。
- 烧木闸：F9 触发 `maze_wood_relay_0 Trigger`，画面出现 `[MAZE] WOOD GATE BURNED THROUGH`，闸门正常打开。
- BOT：18 秒 HUD `2400 1935 158.03`，三名 BOT active，Coach/Ellis 在台板；40 秒 Ellis/Coach 仍站在台板，Rochelle HUD 存活。说明烧木闸打开后主路仍通。

## 发布链

- BSP：`15,829,332 B`，SHA256 `02D5AADCBE59D15D29BD23CE3D96E2E4090129FE50D2706BBB20FF2F5E2FB76E`。
- NAV：`256,972 B`，SHA256 `A388918C8125A7DF75B796909094DA3FBDE79FE6A3E42C842F65A4DC3CAA8059`，头 `bsp_size=15,829,332`。
- NAV 重新生成后从 R208 的 `259,027 B` 变为 `256,972 B`，属正常导航重建，头已同步。
- PVS `614,872 B`；HDR `5,198,652 B`；entities `497`；static props `20`。
- VMF：`1,729,464 B`，SHA256 `04C1D7C61A883B076C03E8B7D775C1072E02126AC0816ABBF1664D7A2208D924`。

## 打包与巡检

- 独立包：`16,086,965 B`，4 entries，SHA256 `36811B2970D0B2808F953BC890654C0B0E7864B60E469F65FC60CD7313060CE6`。
- 战役包：`80,459,718 B`，191 entries，SHA256 `6B7DEC7318747C2A99B1644460F5C27D8094BA789A18D9C90D00FEC457CBE161`。
- 基线 R208 包 `16,089,032 B`、`80,461,785 B`；变化条目只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`。
- 15 图巡检 `75/75`，`all_pass=true`；`maze_alone` 行 `static_props=20`、`pvs=614872`、`game_match=true`、`pack_match=true`。

## 旁证与遗留

- 高位落点探针 `2188 1608` 从 `z=300` 落到 `2188 1608 158.03`，证明西半台板实体存在，不是空洞。
- 同点按 W 后仍会掉到 `z=58.03`；R209 未改台板夹具体，不能据此断言修复方案。
- R208 的台板木箱仍缺一次有效正面顶撞；本轮不涉及台板夹具体。
- 静态密度仍只有 20，旧版是 243。

## 结论

`pass`。烧木闸 bad link 已消失，闸门正常打开，主路 BOT 仍上 96 台板，15 图巡检通过。本轮只改实体连接，不改外观、碰撞和路线。
