# R236 `island_c2` 环岛海与沙岸

日期：2026-12-01
地图：`island_c2`（海岛战役第二章）
目标：让这座 26×26 的山区岛从主路线能读出“海”，并消除外圈被切开后的天空/断层穿帮。

## 为什么 c2 不能照 c1 直接抬水

`island_c2.json` 的地形边缘高度 17~709，而 `island_c1` 只有 0~9。c1 把水体顶面从 -2 抬到 8 就能露出海，是因为海岸本来就在水面附近；c2 的边缘是山地，直接抬水只会把山脚泡进水里，仍然看不到开阔海面。

## 本轮改动

- 删除 `func_detail 7501` 最外圈 192 个地形三角面，保留内圈 1,058 个三角面；外圈让给海，内圈形成环岛海岸崖壁。
- `func_water_analog island_sea` 顶面 `z=-2 → 8`，x/y 从 `±4554.71` 扩到 `±7936`；底面 `z=-72` 不变。
- 旧天空盒的 164 个散碎 brush 全部删除，重建 6 面封闭盒：x/y `±8000`，内壁 z `-320..5600`（外壁 `-352..5632`），墙厚 64、顶厚 32。
- 低海拔海岸 18 个草地顶面改成 `coord2map/island_sand`，把第一次实拍里像绿色竖墙的岸线变成沙滩。
- 自动相机只用于取证：临时 `point_viewcontrol` + `logic_script` 已从终版 VMF 移除，终版 BSP 不含相机实体。

## 世界边界踩坑

把天空盒/水体外扩到 `±10000` 时，游戏报 `Host_EndGame: Map coordinate extents are too large!!`；收到 `±8190` 仍报。排查发现旧天空盒角块被拉成斜楔，VBSP 报 `Brush 8863/8870/8877/8884: no visible sides`。最终删除全部旧 skybox solid、重建 6 面盒并收到 `±8000` 后，地图可正常载入，没有再报 extents。

## 实拍证据

机位：`-4100 -4100 312`，`setang 0 315 0`（朝西北海面）。相机由 VScript 自动锁定，不依赖键盘输入。

![R236 c2 环岛海](r236_c2_sea_cam_0.png)

画面里海面占下半幅、海平线连续，左侧是低沙岸，右侧没有白色天空楔；出生木屋 HUD 仍在，是因为相机只锁视角、没有关 HUD。

同机位第二帧：`r236_c2_sea_cam_1.png`。最终包进图截图：`r236_c2_final_spawn.png`（玩家视角朝地面，只用于证明终版包能载入）。

## 验证

- `reports\r236_island_c2_final_audit.json`：31/31 `all_pass=true`。
- 终版 VMF：2,532,451 B，SHA256 `3B20C5FBD99BDD9AECD868708A2882EF53E1669E1F78CB9CBA7AC481CCB1EC2A`。
- 终版 BSP：26,969,380 B，SHA256 `33F057626CA6C8CB5EA9A5D4A8815CEA9A702FC87A0C60AAC559DC94B9FEBEBC`。
- `island_campaign.vpk`：126,918,173 B，SHA256 `6DDC4FAB7BD5B29FC83A624AFDEAA5FDA3D0B3EB5048AAD439D65B6FD86D0606`，191 条，只变 `maps/island_c2.bsp`；项目包与游戏 addons 同哈希。
- 编译：VBSP/VVIS/VRAD 全 0，`FINAL_SIZE=26,969,380`，无 leak。
- Console：`reports\r236_island_c2_console.log` 7,342 B，`Map: island_c2` 1 次，`Map coordinate extents` 0 次，`FATAL ERROR` / `Host_EndGame` 均 0。
- 资源快照：`reports\r236_resources.json`，空闲 5,753/16,011 MB，无 `left4dead2/vbsp/vvis/vrad` 残留；staging 与临时相机脚本已删。

## 局限

- 海面仍是纯青蓝平板，没有浪线/泡沫；本轮只解决“有没有海”。
- 沙岸是保留三角面的低沙台，边缘仍有一条较直的切边；近看能看出棋盘状沙纹。
- 删除外圈三角面后，海岸碰撞/NAV/BOT 未做回归；只验证了进图与视觉。
- 只改 `island_c2`，`island_c1` 保持 R235 版本，`island_c3` 未动。
- 自动相机实拍是“临时相机版”BSP；终版只移除相机实体，几何与材质未变。

## 下一步

优先补 `island_c2` 海岸线的浪线/泡沫或湿沙过渡，再转 `island_c3`；如果用户先要 BOT/NAV 回归，则先跑海岸可走性。

信心指数：8/10。海面可读性与打包/载入证据充分；海岸碰撞、NAV 与“像不像真实海”仍未经用户验收。
