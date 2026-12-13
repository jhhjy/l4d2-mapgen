# R213 maze_alone 垃圾箱与垃圾堆静态化

## 本轮唯一改动
把全图 26 个大垃圾箱与成堆垃圾从 `prop_dynamic` 改为 `prop_static`：

- `dumpster_2` 10 件
- `trashcluster01a` 9 件
- `trashcluster01b` 7 件

覆盖四处摆放：街景随机陈设、中央主线边缘、广场角落焦点、地面细节剩余垃圾堆。

原本 `solid=6` 的 12 件补玩家夹具体，尺寸按模型外廓取：垃圾箱半宽 44、高 72；垃圾堆半宽 26、高 30。原本 `solid=0` 的 14 件不补，保持可穿过。

未动：28 个地面静态小件、18 个贴墙静态件、96 台板与 4 台板静态件、烧木闸 Kill 链接。纸箱 `cardboard_box04`、木托盘 `wood_pallet001a` 是动态专用模型，继续留在 `prop_dynamic`。

## 计数变化
- `prop_static`：50 → 76
- `prop_dynamic`：76 → 50
- entities：468 → 442
- 玩家夹具体：29 → 41 个 brush，VMF 引用 246 次
- `route.json` detail：`floorProps=7`、`staticProps=46`（只统计地面与贴墙细节，不含街景 26 件与台板 4 件）

## 编译与发布链
- BSP：15,834,720 → 15,839,188 B，SHA256 `3AA369BB25BA2786D9A283A630E7F2425B1C3251649355B6CAA5B6FEF24FC611`
- NAV：259,377 → 262,250 B，SHA256 `197ABE67169930F8D62F89F8036EEB445CD178D40B8D4EB5409C6134634E6D8A`
- VMF：1,749,655 → 1,769,649 B，SHA256 `BF3CFF1C173C3030850236CEA7F60968C5876EAB29F9D4192CC08073C2C55865`
- route：17,103 B，SHA256 `93CE747976F67337EC36D8B5A475420DF78F687D753122ED9595220B2532C7E4`
- PVS：614,872 B；HDR：5,197,980 B
- 独立包：16,094,758 → 16,102,099 B，4 entries，SHA256 `73D5161E3079145E82A70163BA12A3AC64FB43D1A288C99B403A59ABFC84482A`
- 战役包：80,467,511 → 80,474,852 B，191 entries，SHA256 `C09D6E734EE3162D7A3E603855DD0F40AB81BBBE7A617A2B6CDE5C6B7155635A`
- 两包变化条目仍只有 `maps/maze_alone.bsp`、`maps/maze_alone.nav`

发布链：编译 → 游戏 maps 松散 BSP → `nav_generate` 写 stringtable 字典 → 回拷 BSP → `vvis -fast` → `r199_nav_patch_header.py` 同步 NAV 头。

## 碰撞验证
有效的一组：

- 目标垃圾箱 `2602 3030`
- 起点 `2602 3140 62`，yaw 270 朝南
- 按住 W 2 秒，停在 `2602 3090.03 62.03`
- 夹具体北缘 `3074`，玩家中心距箱心 60，距夹具体前缘 16，正好等于玩家 hull 半径
- 20 秒后仍是 `2602 3090.03 62.03`，没有移动
- 画面 `r213_dumpster_clip6.png` / `r213_dumpster_20s6.png` 能看到箱体和墙面配电箱

失败但无效的 5 次：

- `2346 3030`：起点 2880，停在 2915.97，被前方墙挡住
- `936 600`：起点 470，只到 465.97，被墙挡住
- `936 600`：起点 z300，落在半空 z366，后来被传送回出生点
- `936 600`：起点 z100，悬空 z162，未接触
- `2216 1192`：起点 1100，被推上台阶到 1331 z128，未接触

这些不能当作夹具体失效证据。

## 游戏内检查
- 15 图巡检 `75/75`，`all_pass=true`；`maze_alone static_props=76`
- console：bad input/output link 0、Engine Error / `0x80000003` / Host_Error 0、missing stringtable dictionary 0
- 没有 `prop_static` 模型加载错误
- 18 秒：Rochelle 居中、Coach 在其后，Ellis 左侧蓝色轮廓；烧木闸烧穿提示在
- 40 秒：Ellis、Rochelle、Coach 三人都入镜，站在广场中央；HUD `2400 1935 190.03`

## 限制
- 只对 1 个垃圾箱做了有效正面顶撞；其余 11 个新增夹具体未逐件撞
- 14 个原本 `solid=0` 的垃圾堆/角落件保持可穿过，本轮没有改碰撞语义
- `maze_alone` 静态件 76 仍低于其他图 159～1680
- `maze_route_shape` 主线仍未同步 96 台板/76 静态件/41 夹具体
- console 里 16 条 fog cheat 提示是引擎既有行为，本轮未新增雾实体

## 数据来源
- `reports/r213_street_static_validate.json`
- `reports/R213_repack_audit.json`
- `reports/R213_allmaps_audit.json`
- `reports/r213_build.log`、`r213_nav_generate.log`、`r213_vvis_fast.log`、`r213_nav_patch.log`、`r213_repack.log`、`r213_allmaps_audit_run.log`、`r213_fullroute.log`、`r213_dumpster_clip6.log`
