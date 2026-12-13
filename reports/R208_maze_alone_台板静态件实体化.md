# R208 `maze_alone` 台板静态件实体化

## 目标

只做一件事：给 96 台板上 2 只 `static_crate_40` 和 2 只 `orange_cone001_reference` 补 `TOOLS/TOOLSPLAYERCLIP` 玩家夹具体。静态件外观、数量、位置都不改。

## 改动

- 生成器在 deck 静态件循环内按模型名补夹具体，从台面 `z=96` 起，按 `modelscale` 缩放。
- 木箱半宽 22、高 44；锥桶半宽 10、高 30。
- 台板夹具体 4 个，侧路 R207 夹具体 14 个，合计 18 个。
- `prop_static` 仍是 20 个；VMF 里 `TOOLS/TOOLSPLAYERCLIP` 纹理引用 108 次，对应 18 个 brush × 6 面。

## 发布链

- BSP：`15,829,344 B`，SHA256 `0E1888D9047FFF20F94EF9CE059B6B6E1FD3A2F1E5DEBF5DFB07276A8AED29D1`。
- NAV：`259,027 B`，SHA256 `47EBFB540885164A48DC45F331C9AA3C846812D6DC648BB5E8597320E27F8386`，头 `bsp_size=15,829,344`。
- PVS：`614,872 B`；HDR：`5,198,652 B`；entities：`497`；static props：`20`。
- VMF：`1,729,476 B`，SHA256 `C7B6A0CA1FB724B8B66F8825F379448E5D70E52A6CA4F0AD6E516ADFF447E3F4`。
- route JSON 未重写，`detail.playerClips` 仍显示 14，只统计侧路；台板 4 个在 VMF/BSP 内，实际合计 18。

## 碰撞实测

有效：锥桶。起点 `2400 2172 158`，yaw 0，按住 W 4 秒，终点 `2493.97 2172 158.03`，正好停在锥桶夹具体前缘 `2494`。截图 `r208_cone_clip.png`。

无效：木箱两次。

- 第一次从 `2188 1608 158` 朝西，终点 `2188.03 1608 58.03`，人落在 96 台板以下，没有形成台板木箱正面顶撞。
- 第二次从 `2088 1740 158` 朝北，终点 `2217.48 2684.19 92.03`，被 AI/Tank 推离走线，不能当证据。
- 因此 R208 只能确认锥桶夹具体生效；木箱与锥桶共用同一套生成逻辑，但木箱仍缺一次有效正面顶撞。

## BOT 回归

用最终 VPK 跑完整主路：

- 18 秒：HUD `2400 1935 158.03`，三名 BOT active，Rochelle/Coach 在台板方向可见。
- 40 秒：同一 HUD，Rochelle、Coach 站上 96 台板，Ellis active 但在画面外。
- 结论：4 个台板夹具体没有把主路或台板入口堵死。

## 打包与巡检

- 独立包：`16,089,032 B`，4 entries，SHA256 `BF3BD5B2A12C656C4D31036053299AF1F359FABC1AAD7C4BC9DA13182192357C`。
- 战役包：`80,461,785 B`，191 entries，SHA256 `7C12AAD016C2AE97F994D93171B2D4E3BBBCFB9D3258B5B9E06A8818DEFF0EB4`。
- 基线是 R207 最终包 `16,086,736 B`、`80,459,489 B`；变化条目只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`。
- 15 图巡检 `75/75`，`all_pass=true`；`maze_alone` 行 `static_props=20`、`pvs=614872`、`game_match=true`、`pack_match=true`。

## 已知问题

- 烧木闸 `env_fire(maze_wood_fire_0a/0b,Extinguish)` 与 `logic_relay(maze_wood_relay_0)` 的 bad link 仍在，闸门仍能正常打开。
- 台板木箱缺一次有效正面顶撞；不能用锥桶结果代替木箱实测。
- 静态密度仍只有 20，旧版是 243；R208 不处理密度。

## 结论

`pass_with_limits`。4 个台板夹具体已进 BSP/NAV/两套 VPK，锥桶实测挡人，主路 BOT 未受阻，15 图巡检通过。木箱只完成几何与打包验证，缺有效正面顶撞证据。
