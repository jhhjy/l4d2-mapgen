# R212 maze_alone 贴墙陈设静态化

## 本轮唯一改动
把城市主题 18 个贴墙陈设从 `prop_dynamic` 改为 `prop_static`：

- 配电箱 `electrical_box01` 4 件
- 通风管 `warehouse_vent_pipe01` 6 件
- 街牌 `sign_street_01` 1 件
- 街牌 `sign_street_02` 7 件

位置、朝向、modelscale 全部不变，只改实体类型。目的是让这些固定件吃静态光照，同时减少每帧动态实体。

未动：28 个地面静态件、29 个玩家夹具体、96 台板、路线、楼梯、烧木闸 Kill 链接、PVS/HDR 参数。

## 计数变化
- `prop_static`：32 → 50
- `prop_dynamic`：94 → 76
- entities：486 → 468
- `route.json` detail：`wallProps=18`、`staticProps=46`（只统计地面与贴墙件，不含台板 4 件）

## 编译与发布链
- BSP：15,835,564 → 15,834,720 B，SHA256 `8B7DF8DB6DAA3E29A63F0628AA4EAD044FBA2CFA3EC0F5AD0AAB6CE7555B55D9`
- NAV：259,112 → 259,377 B，SHA256 `8B117DBB4F6CE5DD9BD44345B8590740D61E0CACE54425610F7229321A084298`
- VMF：1,749,925 → 1,749,655 B，SHA256 `4B49A3A9DD7B18D8F9D9A614254DC2DABA5906DAE08AB700F662082A63DAA870`
- route：17,104 B，SHA256 `838A749FDD70B317B36BE9B4ACFEC20CB9D0582C1B59368B3143EE4606A92E4B`
- PVS：614,872 B；HDR：5,198,652 B，均未变
- 独立包：16,095,337 → 16,094,758 B，4 entries，SHA256 `7711E1B57DCE7B2793897AD0D5D596AE3D48F0D48B12C733559D555B5F25BD8F`
- 战役包：80,468,090 → 80,467,511 B，191 entries，SHA256 `160674850E3A1940AF6C61E0821D844CCA858C33A0CF93101DB7CEE62B7081D8`
- 两包变化条目仍只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`

发布链按既定顺序：编译 → 复制进游戏 maps → `nav_generate` 写 stringtable 字典 → 回拷 BSP → `vvis -fast` → `r199_nav_patch_header.py` 同步 NAV 头。

## 游戏内检查
- 15 图巡检 `75/75`，`all_pass=true`；`maze_alone static_props=50`
- console：bad input/output link 0、Engine Error / `0x80000003` / Host_Error 0、missing stringtable dictionary 0
- 没有 `prop_static` 模型加载错误
- 18 秒：Rochelle、Ellis active，画面出现 `[MAZE] WOOD GATE BURNED THROUGH`；此时有红色受击边缘和 Ellis 蓝色轮廓高亮
- 40 秒：Coach、Rochelle、Ellis 三人都入镜，站在广场中央；HUD `2400 1935 190.03`
- 18 秒的红色与轮廓更像玩家受击/倒地视觉，40 秒已恢复；本轮没有复现第二次

## 视觉证据
- `reports/r212_vent_view.png`：3306 2413 的通风管贴柱固定，没有悬空
- `reports/r212_sign_view.png`：机位被红墙挡住，未见街牌，不能作证据
- `reports/r196_bot_fullroute_18s.png`、`r196_bot_fullroute_40s.png`

## 限制
- 18 个贴墙件只抽了 1 个通风管取景，其余 17 件未逐件看
- 贴墙件没有补玩家夹具体，未做正面顶撞；它们贴墙且高于地面，默认靠墙装饰
- `maze_alone` 静态件 50 仍低于其他图 159～1680
- 没有新增 `env_fog_controller`；L4D2 多人下 fog cvar 是 cheat，console 里 16 条 fog 提示是引擎既有行为，不是本轮引入
- `maze_route_shape` 主线仍未同步 96 台板/50 静态件/29 夹具体

## 数据来源
- `reports/r212_wall_static_validate.json`
- `reports/R212_repack_audit.json`
- `reports/R212_allmaps_audit.json`
- `reports/r212_build.log`、`r212_nav_generate.log`、`r212_vvis_fast.log`、`r212_nav_patch.log`、`r212_repack.log`、`r212_allmaps_audit_run.log`、`r212_fullroute.log`
