# 第69轮：迷宫 c1 vrad 与实机抽检

第69轮目标：把迷宫 c1 的 221 条静态道具做一次真正的 `vbsp -onlyprops + vrad` 编译，确认第67轮恢复的 111 条碎石不会在光照阶段丢失；同时进游戏抽检，排除“编译通过但进图黑屏/丢模型”。

## 一、编译结果

编译目录：`reports/compile_test/r69_maze_vrad`

- `vbsp -onlyprops`：`640 ents / 221 props`
- 静态道具构成：`floor_rubble1.mdl 111`、`weed_clump01.mdl 110`
- `vrad`：14 秒完成，`Error/Warning` 计数 0
- 输出 BSP：`21,609,932 B`
- vrad 前源 BSP：`21,609,603 B`，备份在 `maps/r69_maze_bsp_before_vrad.bsp`
- BSP 增量：329 B
- `LIGHTING` 块哈希：源 BSP、vrad 输出、游戏内 BSP 均为 `af11d518739f`，光照数据没有变化

这说明这次 vrad 主要验证“221 条静态道具可以完整过光照编译”，不是重新调光；没有出现静态道具被 vrad 清掉的情况。

## 二、安装与包

- `maze_campaign.vpk`：`60,826,495 B`
- SHA256：`7D80B075E51945D49D4F01C1BA603EFD8F4D66D656F29FB7440F99BD821CA41E`
- 安装副本哈希一致：`match=True`
- 包内含 `maps/maze_alone.bsp`、`maze_c2.bsp`、`maze_c3.bsp` 及对应 nav

游戏启动后，`left4dead2/maps/maze_alone.bsp` 被引擎重写为 `23,102,028 B`，与源文件的 `21,609,932 B` 哈希不同；但两者静态道具同为 `640 ents / 221 props`，`LIGHTING` 块哈希也相同。安装验收以 addon 包哈希和实机进图为准，不能再用旧的 loose BSP 哈希判断。

## 三、实机抽检

第一次用 `+map maze_c1 coop` 启动，控制台报 `No such map 'maps/maze_c1.bsp'`，只到主菜单。迷宫的实际地图名是 `maze_alone`，改用 `+map maze_alone coop` 后正常进入地图。

实机截图：

- `reports/walk_run/r69_maze_vrad2.png`：刚进图的俯视地板，能看到武器、箱子和 HUD
- `reports/walk_run/r69_maze_look.png`：鼠标抬高视角后的安全屋出口方向，能看到门外杂草、地面和光照
- `reports/walk_run/r69_maze_walk.png`：尝试向前走后的画面，安全屋门阻挡，仍在出生区

这次截图能证明：vrad 后的地图能正常进图，安全屋地板、武器、箱子和门外植被都正常显示，没有黑屏或丢材质。截图没有走到迷宫深处，所以还没有拍到 `floor_rubble1` 的碎石路面；碎石数量已由编译日志和 BSP 静态道具计数确认，实拍留到下一轮。

## 四、当前状态

- 15 图 `vbsp -onlyprops` 审计仍是 `mismatch=0`，15/15 VMF、15/15 BSP 通过
- 迷宫 c1 已完成一次 vrad 抽检，`221 props` 未丢失
- 迷宫 c2/c3、地铁、城市、海岛、麦田还没有做全量 vrad
- 麦田 VMF 已按 BSP 精确重建，但只做过 `-onlyprops`，还没有用 vrad 验证 1,634/1,635/1,636 条静态道具

## 五、下一轮

1. 用 `noclip` 或控制台传送走出迷宫安全屋，补拍碎石路面，确认 111 条 `floor_rubble1` 在实机可见。
2. 对麦田 c1 做一次 `vbsp -onlyprops + vrad`，验证 1,634 条静态道具的 VMF 重建在光照阶段仍然 1:1。
3. 视需要再决定是否为城市/海岛补 vrad；当前 15 图静态道具审计已经通过，不以“全量 vrad”作为必做项。

## 六、验证来源

- `reports/compile_test/r69_maze_vrad/vbsp.log`
- `reports/compile_test/r69_maze_vrad/vrad.log`
- `reports/compile_test/r69_maze_vrad/maze_alone.bsp`
- `maps/r69_maze_bsp_before_vrad.bsp`
- `reports/walk_run/r69_maze_vrad2.png`
- `reports/walk_run/r69_maze_look.png`
- `reports/walk_run/r69_maze_walk.png`

信心指数：8/10。编译、道具计数、vrad 无错误和进图截图都有实证；未拍到碎石路面，所以实机视觉验收只完成一半。
