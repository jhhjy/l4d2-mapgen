# R205 maze_alone：侧路墙脚静态件扩到 20 个

本轮只做一件事：把 `maze_alone` 的静态陈设从台板 4 个扩到侧路墙脚，补 `static_props` 密度。

## 做了什么

- 侧路墙脚原有 44 个 `prop_dynamic` 地面小件，取前 16 个原位替换成 `prop_static`，位置、避让、离格中心距离全部沿用。
- 台板原有 4 个静态件保留。
- 静态件总数 4 → 20；动态地面小件从 44 降到 28，走廊里仍有可穿过的小杂物。
- 模型全部来自旧图 staticprop lump：`static_crate_40`、`orange_cone001_reference`、`garbage_can002`、`firehydrant`、`newspaper_dispensers`、`highway_barrel001`、`tire001`。

中途试过“另找 16 面空侧墙”，但 44 面侧墙已经全被动态小件占满，只放出 11 个，还混进了出生行和终点行，方案废弃。最终改成原位替换，数量稳定在 16。

## 数据

- BSP：`15,818,196 B`，SHA256 `870F0DFC28D7919A2C8868B139403E8026854310743A263DB90D17016E72FB8F`。
- 实体：`497`；静态道具：`20`；PVS：`614,872 B`；HDR：`5,198,652 B`。
- NAV：`259,017 B`，SHA256 `FDB57CE0DF73BC8CCD8DF4CA79E5DDBD9ED00ED3E99AD3187F3790F1D3149971`；v16；头 `bsp_size=15,818,196`。
- VMF：`1,697,190 B`，SHA256 `F9E2C4442D74764076C10F5F63FB7AEDF815577DC1B2096A83833990F3E7F1B2`。
- route：`17,081 B`，SHA256 `E272AEE2E9561BDAFE50A8C33B55EB6CFA81052F0B3BF4809DDE1941D0A4C08A`。
- 独立包：`16,077,874 B`，4 条目，SHA256 `4EBE881B03BBB71290FAFDB461FEC2854F1C7BE088A6E540F9182E13383FA115`。
- 战役包：`80,450,627 B`，191 条目，SHA256 `7ABAC1462762305A2978C8CB40E43B924A1F973BE18C908A27EC184F5FD02BDD`。
- 两个包只换 `maps/maze_alone.bsp`、`maps/maze_alone.nav`。
- 15 图巡检：`75/75`，`all_pass=true`。

## 发布链踩坑

第一次 nav 只编译了工程目录，游戏 `left4dead2\maps` 里仍是 R204 旧 BSP，日志没有写字典，BSP 停在 `13,710,876 B`。把新 BSP 复制进游戏 maps 后重跑，出现 `Updated stringtable dictionary saved to maps/maze_alone.bsp`，BSP 先到 `15,203,324 B`，再补 `vvis -fast` 到 `15,818,196 B`。

## BOT

最终 VPK 45 秒、90 秒：

- Ellis、Rochelle、Coach 三名 BOT 全部 active。
- Rochelle、Coach 在 96 台板上；Ellis 未入画，但 HUD 未倒。
- 本轮只回归台板，侧路静态件带碰撞，还没有跑侧路走图。

## 视觉

- 侧路消防栓实拍：底座落地，距格中心约 88，靠走廊一侧，另一侧仍留出通行宽度。
- 之前的废片原因：`setpos` 的 z 是眼睛高度，眼高 108 时俯角 38 仍打不到地面；另外 `setang` 的 pitch 负值是抬头，yaw 270 是朝南而不是朝西。

## 风险与未解决

- 静态件从 4 到 20，仍远低于旧版 243；下一轮继续沿墙脚加密，但要开始跑侧路走图，确认碰撞没有把窄巷堵死。
- `maze_alone_install.vpk` 仍在 `D:\L4D2_Work\_vpk_disabled`。
- `bin\libcef.dll` 仍是 `libcef.dll.broken`，自动化继续 `-nocef` 且不带该 DLL。

## 证据

- 数据：`reports/r205_static_validate.json`、`reports/r205_repack_audit.json`、`reports/R205_allmaps_audit.json`。
- 编译与发布：`r205_build_static.log`、`r205_nav_generate.log`、`r205_nav_generate2.log`、`r205_vvis_fast.log`、`r205_nav_patch.log`、`r205_repack.log`。
- 巡检：`r205_allmaps_audit_run.log`、`R205_allmaps_audit.md`。
- BOT：`r205_pack_45s.png`、`r205_pack_90s.png`、`r205_pack_bot.log`。
- 静态件：`r205_static_hydrant_west.png`、`r205_static_hydrant_west_run.log`。
- 备份：`D:\L4D2_Work\r204_final_before_r205`、`r205_vpk_hold`、`r205_before_nav`、`r205_before_pack`。
