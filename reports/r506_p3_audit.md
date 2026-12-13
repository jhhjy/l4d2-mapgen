# P3 视觉前置审计：天空盒 / 太阳 / 雾（15 图实测）

- 时间：2026-12-11 01:13（`Get-Date` 实取）
- 目的：把 C1（3D 天空盒）、C2（env_sun）、C4（maze 夜雾）三条的起点从「记忆里的 20 关/10 关」纠正成实测数字。
- 口径：对 `D:\L4D2_Work\_r506\compile*\all15_*_c?.vmf` 逐张正则统计 `"classname" "<实体>"` 出现次数；只算 VMF，不算 BSP，不做游戏内验证。

## 实测表

| 地图 | env_sun | sky_camera | env_fog_controller | light_environment |
|---|---|---|---|---|
| all15_highrise_c1 | 1 | 0 | 1 | 1 |
| all15_highrise_c2 | 1 | 0 | 1 | 1 |
| all15_highrise_c3 | **0** | 0 | 1 | 1 |
| all15_wheat_c1 | 1 | 0 | 1 | 1 |
| all15_wheat_c2 | 1 | 0 | 1 | 1 |
| all15_wheat_c3 | 1 | 0 | 1 | 1 |
| all15_island_c1 | 1 | 0 | 1 | 1 |
| all15_island_c2 | 1 | 0 | 1 | 1 |
| all15_island_c3 | **0** | 0 | 1 | 1 |
| all15_metro_c1 | 1 | 0 | 1 | 1 |
| all15_metro_c2 | 1 | 0 | 1 | 1 |
| all15_metro_c3 | 1 | 0 | 1 | 1 |
| all15_maze_c1 | **0** | 0 | **0** | 1 |
| all15_maze_c2 | **0** | 0 | **0** | 1 |
| all15_maze_c3 | **0** | 0 | **0** | 1 |

## 结论

1. **sky_camera 全 15 张都是 0**。没有 3D 天空盒相机，`env_sun` 即使存在也投不出可见太阳盘；所以 C1 必须排在 C2 前面，否则补太阳是白补。
2. **env_sun 缺 5 张**：maze×3、highrise c3、island c3。其余 10 张各有 1 个。
3. **env_fog_controller 缺 maze×3**，与 C4「maze 三关夜雾」完全对上；其余 12 张各有 1 个雾控制器。
4. light_environment 15 张齐全，说明全局方向光是有的，缺的是「天空可见性 + 太阳盘 + 雾」。

## 下一步（按依赖排）

1. C1：先做一张图的 3D 天空盒样板（sky_camera + 远景 skybox 材质），用 `point_viewcontrol` 在游戏内实拍验收，再批量。
2. C2：样板通过后再给 5 张缺太阳的图补 `env_sun`，注意 sprite 坏件与 navgen 超时。
3. C4：maze 三关加雾控制器，颜色/密度按夜色，验收同样走游戏内相机，不用 HammeRR 雾预览（R505 已证它不出雾）。

