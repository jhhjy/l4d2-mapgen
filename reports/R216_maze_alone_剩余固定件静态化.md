# R216 maze_alone 剩余固定装饰件静态化

## 改动

- 7 个 `light_construction` 施工灯转静态；其中 3 个在中线陈设循环、4 个在随机街景循环。
- 2 个 `electrical_box01` 配电箱、2 个 `warehouse_vent_pipe01` 通风管、1 个焦点 `firehydrant` 消防栓转静态。
- 带实体碰撞的随机件补夹具体：通风管 28×28×180、配电箱 44×44×70、施工灯 40×40×110。
- 广场焦点消防栓原本 `solid=0`，转静态后仍不补夹具体，保持可穿过。
- `gascan001a` 实测不支持 `prop_static`，vbsp 会报 “must be compiled with $staticprop”，继续留动态；油桶火盆也必须动态。

## 计数

- VMF `prop_static=107`，`prop_dynamic=19`。
- BSP 静态道具 lump `106`；比 VMF 少 1 个，是 `2032 3720` 的施工灯，没有进入静态 lump。
- BSP entities 423；比 R215 少 12，正好是 12 个动态转静态。
- 夹具体 47 → 55 个 brush。
- 动态只剩：油桶火盆 6、纸箱 5、发电机开关 3、油桶 2、木托盘 2、检查点门框 1。

## 发布链

- BSP `14,355,156 B`，SHA256 `0874098E6241574ED578876D96CDE3C05AE25657B296AEFCBC3ABEF9C3E2EAB2`。
- NAV `262,590 B`，SHA256 `24432745DE9087F0E7ECB82D28F147E9FDE01EC18F2A6095D7C21D47A31B7B95`。
- VMF `1,795,713 B`，SHA256 `9B7A35E1100B0F5B4D0AB2A5C4590074E06D0EDAEBE6D823655108CB40E40F29`。
- route `17,103 B`，SHA256 未变 `E2C8DA87...`；PVS `614,872 B`，HDR `5,197,900 B`。
- 独立包 `14,618,407 B`，4 entries，SHA256 `B1A8D9C839593ABA0B29B71C89F351FC148FADA32D0386ADB6752616A782BB23`。
- 战役包 `78,991,160 B`，191 entries，SHA256 `A40A7A3A5CD83106BD7B4F00A82F5BA5CF2CC024D285FE24F47F46B8A7781262`。
- 两包变化条目只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`。
- 15 图巡检 `75/75`，`maze_alone static_props=106`，游戏 BSP 与包条目匹配。
- console：bad link 0、Engine Error 0、missing dictionary 0、ResolveStuck 0、staticprop error 0。

## 碰撞

- 通风管 `2602 2262`，夹具体北缘 `2276`；从 `2602 2380 62` 朝南推 2 秒，停在 `2602 2292.03 62.03`。玩家中心距管心 30，距夹具体缘 16，等于玩家 hull 半径；15 秒后位置不变。
- 配电箱测试从 `2700 3600` 朝北，第一步就停在 `2700 3799.97`，是墙不是配电箱，判无效，不作为夹具体证据。

## 视觉

- `r216_fullroute_40s.png`：Ellis、Rochelle 在广场正面，Coach 未在画面；console 无 stuck。
- `r216_fullroute2_40s.png`：第二次重跑仍是 Ellis、Rochelle，Coach HUD 满血；console 0 stuck。40 秒机位固定朝西，Coach 可能落在机位身后，本轮不做三人齐位结论。
- 后墙顶仍有 3 根细白杆；可能是通风管或街牌外露段，未逐根定位，本轮未改动。
- 本轮没有单独给施工灯/配电箱取景；静态 count 以 VMF 与 BSP lump 为准。

## 限制

- 只对 1 个通风管做了有效顶撞；配电箱、施工灯、消防栓没有逐件撞。
- `2032 3720` 施工灯 VMF 有、BSP 静态 lump 没有，未查明是越界还是被剔除。
- `gascan001a` 不能转静态，继续动态。
- 40 秒 Coach 未入镜，本轮不做三人齐位结论。
- 静态件 106 仍低于其他图 159～1680。

## 证据

- `reports/r216_build.log`
- `reports/r216_nav_generate.log`
- `reports/r216_vvis_fast.log`
- `reports/r216_nav_patch.log`
- `reports/r216_repack.log`
- `reports/r216_allmaps_audit_run.log`
- `reports/R216_repack_audit.json`
- `reports/R216_allmaps_audit.json`
- `reports/r216_fullroute.log`
- `reports/r216_fullroute_18s.png`
- `reports/r216_fullroute_40s.png`
- `reports/r216_fullroute2.log`
- `reports/r216_fullroute2_18s.png`
- `reports/r216_fullroute2_40s.png`
- `reports/r216_vent_clip.png`
- `reports/r216_vent_15s.png`
- `reports/r216_vent_clip.log`
- `reports/r216_box_clip.png`
- `reports/r216_box_12s.png`
- `reports/r216_box_clip.log`
