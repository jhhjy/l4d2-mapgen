# 第70轮：麦田 c1 vrad 与迷宫碎石实拍

第70轮做两件事：一是给麦田 c1 补 `vbsp -onlyprops + vrad`，验证第68轮重建的 1,634 条静态道具在光照阶段仍然 1:1；二是用直启游戏的方式拍到迷宫外场的碎石，补上第69轮缺失的视觉证据。

## 一、麦田 c1 vrad

编译目录：`reports/compile_test/r70_wheat_vrad`

- 源 BSP：`15,043,550 B`，SHA256 `766ECA88895033330176760677FA02D09E0F04ED19B0A98A0294874F0FA186AF`
- VMF 中 `prop_static`：`1,634` 条
- `vbsp -onlyprops`：`0 Error`，有 `duplicate plane` 刷屏，但没有阻断输出
- `vrad`：26 秒完成，`Error/Warning` 计数 0
- 输出 BSP：`14,865,820 B`，SHA256 `28AF5CA1C9F5609479FC9BF73694F54B5F7212EE39FCAEC753C30C732AA81690`
- 输出静态道具：`1,634` 条，与源 BSP、VMF 完全一致

这份 vrad 输出目前只放在临时目录，**没有覆盖 `maps/campaign/wheat_c1.bsp`，也没有重打 `wheat_campaign.vpk`**。它证明“麦田 VMF 按 BSP 精确重建后的 1,634 条静态道具，可以完整通过 vrad”，但还没有做麦田实机光照验收。

## 二、迷宫碎石实拍

第69轮的 Steam 启动实机截图没有拍到碎石，这一轮查到了原因：Steam 启动参数里残留了一段旧的 `+map wheat_c1 +setpos ...`，它会排在 `-applaunch` 传入的 `+map maze_alone` 后面，导致实际加载的地图被旧参数覆盖。之前看到的“安全屋”不一定就是迷宫。

本轮改用直接启动 `left4dead2.exe`，绕开 Steam 启动选项：

```powershell
& 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe' `
  -game left4dead2 -novid -windowed -noborder -w 1280 -h 720 `
  +map maze_alone coop
```

进入地图后，从安全屋走出，外场能看到：

- `reports/walk_run/r70_maze_direct_look.png`：安全屋出口，门外是金属地面和杂草
- `reports/walk_run/r70_maze_out4.png`：外场近景，地面有一整块混凝土碎石，右侧有成片石堆
- `reports/walk_run/r70_maze_forward2.png`：外场中景，能看到成排植物、石堆和地面血迹

`r70_maze_out4.png` 是本轮最直接的碎石证据：画面底部中央的大块混凝土碎块和右侧石堆都不是贴图，而是地图里的静态道具；结合 BSP 里 111 条 `floor_rubble1`，说明第67轮恢复的碎石已经能在实机里看到。

## 三、当前状态

- 15 图 `vbsp -onlyprops` 审计仍是 `mismatch=0`
- 迷宫 c1 已完成 vrad 和实机进图
- 麦田 c1 已完成 vrad，`1,634` 条静态道具未丢失，但 vrad 输出未安装
- 第69轮“迷宫碎石没拍到”的原因是 Steam 启动选项覆盖，不是地图本身没有碎石
- 后续所有实机验收建议用直启 exe，或者先清空 Steam 启动选项，避免 `+map` 被旧参数覆盖

## 四、下一轮

1. 决定是否安装麦田 c1 的 vrad 输出；如果安装，需要重打 `wheat_campaign.vpk` 并拍麦田出生点。
2. 把“Steam 启动选项残留”记录进测试流程，后续统一用直启 exe。
3. 迷宫 c2/c3 可按需补 vrad；当前 15 图静态道具审计已通过，不以全量 vrad 作为必做项。

## 五、验证来源

- `reports/compile_test/r70_wheat_vrad/vbsp.log`
- `reports/compile_test/r70_wheat_vrad/vrad.log`
- `reports/compile_test/r70_wheat_vrad/wheat_c1.bsp`
- `maps/campaign/wheat_c1.bsp`
- `reports/walk_run/r70_maze_direct_look.png`
- `reports/walk_run/r70_maze_out4.png`
- `reports/walk_run/r70_maze_forward2.png`

信心指数：8/10。麦田 vrad 和迷宫碎石都有实证；麦田 vrad 输出尚未安装、未实机验收，所以只算编译闭环，不算最终视觉闭环。
