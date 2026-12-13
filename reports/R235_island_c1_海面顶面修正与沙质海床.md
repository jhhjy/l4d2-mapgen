# R235 island_c1 海面顶面修正与沙质海床

## 结论

`island_c1` 的海之前不是没有，而是被海床草地基座盖住了：`func_water_analog island_sea` 的四个侧壁都画到 `z=8`，唯独顶面写成 `z=-2`，比 `func_detail` 海床顶面 `z=0~6.2` 还低 10 单位，整片海只剩最外缘一条窄缝。R235 把水体顶面抬到 `z=8`，并把水体 x/y 从 `±4554.71` 扩到天空盒边界 `±4618.71`；同时把海床 `func_detail 7501` 的 1,250 个草地顶面改成同层已在用的 `island_sand`，让水下浅滩读成沙洲而不是草地浮块。

从真实西岸线 `-3000 -3000 200`、`setang 8 270 0` 低机位实拍，海面已经从岸线铺到地平线，能读出“海”。终版审计 25/25 `all_pass=true`。

## 改动

1. `func_water_analog island_sea`：1 个 solid、6 个平面；顶面 `z=8`，底面 `z=-72`，x/y `±4618.71`。
2. BSP 海面 240 面：100 个顶面 `z=8`、100 个底面 `z=-72`、40 个侧壁，侧壁平面距离 `4618.71`。
3. 海床 `func_detail 7501`：VMF 内 5,000 个 `coord2map/island_sand` 面、0 个 `island_grass` 面；BSP 沙顶面 884 面。
4. 水材质保持原版 `materials/liquids/island_ocean.vmt`，包内与游戏 loose 同为 `7FFD6148767407AE5945861D9440071025EC78B0A398B670D7FF97CE1C0C033E`；`water_lod_control` 恢复 `1000/2000`。

## 终版数据

- VMF：`3,466,054 B` / `06CBAFD10831673EFF2C279F973C5F8622D58660F242DDB7AD4CA6FA6B4B016B`
- BSP：`19,884,764 B` / `C2C2716A01F775A3916950CBE0F7911F162C203FBA4DD4678C4EB7F5941265B8`
- 包：`island_campaign.vpk` `111,951,529 B` / `86EA888DF3119097A780DC44F47A4A7DD57DC0CCDC62333B447BA9A736DDEB66`，191 条
- 包变化：只变 `maps/island_c1.bsp`；项目包、游戏 addons、游戏 loose BSP 同哈希
- 编译：VBSP→VVIS `-fast`→VRAD `-fast -both`，`VRAD_EXIT=0`，`FINAL_SIZE=19,884,764`
- 控制台：`reports\r235_island_c1_console.log` `7,868 B`，`Map: island_c1` 1 行，致命错误 0 行
- 实拍：`reports\r235_real_coast_final.png` 1280×720，灰度标准差 35.42
- 审计：`reports\r235_island_c1_final_audit.json` 25/25 `all_pass=true`
- 资源：`reports\r235_resources.json`；无 `left4dead2/vbsp/vvis/vrad` 残留，空闲内存 6,843/16,011 MB；staging 已删；回收站 2,109 项，按用户要求未操作

## 排查与否决

- 材质 `$fogend` 1600→5000、`$flow_bumpstrength` 0.4→1.0、反射加强：远岸和近岸对比几乎无变化，恢复原版。
- `water_lod_control` `1000/2000→6000/9000`：远看仍无波纹，恢复 `1000/2000`。
- 3 个 `env_sprite effects/shoreline.vmt` 泡沫：从 3,000 单位外只有几像素，最终 VMF 已移除。
- 把海床 `func_detail 7501` 全部 `TOOLSNODRAW`：BSP 降到 9.59 MB，但整块海岛低地被隐藏，岸线只剩悬空草，直接否决，恢复沙质基座。
- 把水雾 `$fogend` 缩到 600：没有压掉沙台，说明左侧沙台是水面以上的低沙岸，不是水下浮块；保留沙质海岸。

## 局限

- 海面仍是纯青蓝平板，没有浪线、泡沫、波光；8° 低机位能读出“海”，但从出生木甲板/主路线看海是否可见，本轮没有验证。
- 沙岸是 364 单位见方的网格台阶，没有做地形平滑；近岸仍有方格切边。
- 海面 `z=8` 与沙基 `z=0~6.2` 有 1.8~8 单位重叠；玩家碰撞、NAV、BOT 是否会踩到水下地基，本轮没有回归。
- 只改 `island_c1`；`island_c2/c3` 很可能有同一水体顶面 `z=-2` 与草地海床问题，未改、未验证。
- BSP 从 R234 的 `11,467,028 B` 涨到 `19,884,764 B`，包从 `103,533,793 B` 涨到 `111,951,529 B`；体积是否接受未拍板。
- 未跑 BOT/战斗回归；救生圈与降雨仍沿用 R234，未重新验收。

## 备份

- `D:\L4D2_Work\r235_island_ocean_20261201-000035`：原水材质 + R234 包
- `D:\L4D2_Work\r235_island_c1_waterlod_20261201-000159`：水 LOD 测试前
- `D:\L4D2_Work\r235_island_c1_foamtest_20261201-000925`：泡沫测试前
- `D:\L4D2_Work\r235_island_c1_sealevel_20261201-001743`：海面 `-2→8` 前
- `D:\L4D2_Work\r235_island_c1_seax_20261201-002318`：海面扩界前
- `D:\L4D2_Work\r235_island_c1_sandshelf_20261201-003038`：沙质海床前
- `D:\L4D2_Work\r235_island_c1_nodrawshelf_20261201-003417`：nodraw 前沙质 VMF/BSP/包

## 下一步

R236 优先 `island_c2`，把同一 `func_water_analog` 顶面 `-2→8`、扩到天空盒、海床草面改沙；先从 `island_c2` 真实岸线低机位拍一张，确认“海”能读出来，再决定是否批量到 `island_c3`。
