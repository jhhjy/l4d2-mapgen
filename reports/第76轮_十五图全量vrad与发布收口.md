# 第76轮：15图全量 vrad 与发布收口

## 结论

这轮把 15 张图统一做了一次最终光照重烘焙，并把当前在用的三套战役包重打、安装。

- 15/15 张图 `vrad` 成功，失败 0，静态道具不一致 0。
- 15 张图静态道具总数仍是 9,066 条，和上一轮审计完全一致。
- 城市、地铁直接更新游戏 loose 地图；海岛、迷宫、麦田三套 `*_campaign.vpk` 重打并安装。
- 五主题各抽一张实机图，5/5 真正进图，没有黑图；首轮 15 秒等待拍到的五张加载页已作废。

## 做了什么

对每张图只重烘焙光照，不改几何、不改实体、不改静态道具：

- 先在临时目录复制一份 BSP，再跑 `vrad.exe -game left4dead2`。
- 编译成功且静态道具数不变，才回写源 BSP 和游戏 `maps`。
- 任何一张失败，源 BSP 保持原样。
- 源 BSP 统一备份在 `maps/r76_all_vrad_before/`。

城市/地铁原本没有启用的 campaign 包，所以这轮只回写 loose 地图；海岛/迷宫/麦田三套包重新解包、替换 BSP、整包重建，再安装到游戏 `addons`。

## 关键数据

15 图 vrad 全部 `status=ok`，`failed=0`，`prop_mismatch=0`。各图静态道具数：

- 城市：`666 / 644 / 715`
- 地铁：`137 / 195 / 197`
- 迷宫：`221 / 221 / 221`
- 海岛：`594 / 165 / 162`
- 麦田：`1,634 / 1,658 / 1,636`
- 合计：`9,066`

光照块全部发生变化，例如：

- 城市 c1：`362ffbe3518214a4 -> 8894abcf6826614a`
- 地铁 c1：`6ae81c4a462af32f -> d95cf0b9c754c6d0`
- 迷宫 c1：`60e28beac6dc5b5a -> 9439689f7644ef0f`
- 海岛 c1：`1cdbe8ff6fab386a -> ee84230bf1af474c`
- 麦田 c1：`ee8110cff0a6fe07 -> 3d9c6d489685513d`

源 BSP 与游戏 loose 地图 15/15 逐字节一致，光照块 15/15 一致。

## 战役包

- `island_campaign.vpk`：`59,053,564 B`，SHA256 `ADC0F73B6F3973C5EC09BC8BA0FEB7FDBAAFB1C94A3D3ABCD28AE1BF24B02BD1`
- `maze_campaign.vpk`：`60,826,522 B`，SHA256 `B57E8B55D3B781935FF416F1B30AACA8758B9CC79BD227D6920E9E8659C9F3CA`
- `wheat_campaign.vpk`：`50,103,312 B`，SHA256 `8B3559F204E93BBA36FA5724818EC94F93FE3AA51EED45FD36513D293160BCBA`

三套包的工作区文件与游戏 `addons` 安装副本哈希一致。包内 9 张正式 BSP 与源 BSP 逐字节一致；`credits.bsp` 不在本轮 15 图范围内，保持原样。

## 实机抽检

首轮按 15 秒等待，五张全部拍到同一张“正在加入战役模式”的加载页，亮度约 `18.5`，不能作为验收。改成 55 秒后重新进图：

- 城市 c1：`r76_skyscraper_c1.png`，亮度 `114.42`
- 地铁 c1：`r76_metro_c1.png`，亮度 `113.82`
- 迷宫 c1：`r76_maze_alone.png`，亮度 `141.16`
- 海岛 c1：`r76_island_c1.png`，亮度 `91.02`
- 麦田 c2：`r76_wheat_c2.png`，亮度 `81.53`

五张都能看到角色、武器 HUD 和地图材质，没有黑图或纯色画面。麦田 c2 仍是暖色麦墙，近处麦子没有糊成一片。

## 回退方式

- 光照回退：`maps/r76_all_vrad_before/` 内是 15 张图的 vrad 前 BSP。
- 战役包回退：`maps/r76_packs_before/` 内是重打前的三套包。
- 游戏 loose 地图被本轮覆盖；需要回退时，从上述备份复制回 `maps/campaign` 或 `maps` 根，并重打对应包即可。

## 还没做

- 这轮只验证了五张图的出生区画面，没有逐图走完整路线，也没有重新跑换关。
- 城市/地铁没有启用的 campaign 包，本轮只保证 loose 地图可用；如果要把它们也做成正式三章包，需要另外处理战役脚本。
- 全量 vrad 只解决光照一致性，不等于每张图的构图、道具密度都已经最优。

## 验证来源

- `reports/compile_test/r76_vrad.json`
- `reports/compile_test/r76_vrad/*.log`
- `reports/compile_test/r76_audit.json`
- `reports/compile_test/r76_pack_check.json`
- `reports/compile_test/r76_spotcheck.json`
- `reports/walk_run/r76_*.png`
