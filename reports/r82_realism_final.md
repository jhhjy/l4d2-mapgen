# R82 真实感材质收口报告

## 结论

R82 以 **12 套 CC0 实拍照片** 为底，更新了 15 图战役的 43 个 `coord2map` 世界表面材质；其中立面/人行道等保留 R81 图案的部位做低透明度叠加，并给 42 个材质补了法线凹凸。城市、地铁、迷宫、海岛、麦田五类主题已完成实拍抽检，三套战役 VPK 与天空包已重打并安装。

不是简单调色：保留了沥青骨料、混凝土裂纹、砖缝、瓷砖脏污、木地板木纹和金属锈迹；金属/玻璃增加了 phong 高光，混凝土/砖/木保持哑光。

## 关键数字

| 项目 | 数量/大小 | 验证来源 |
|---|---:|---|
| R82 材质定义 | 43 个 VMT | `tool/make_r82_realistic.py`、`reports/r82_material_gen.log` |
| 基础贴图 | 43 张 512×512 DXT1 VTF，174,992 B/张 | `left4dead2/materials/coord2map` 文件统计 |
| 法线贴图 | 42 张 512×512 DXT5 VTF，349,760 B/张 | 同上；`city_window_lit` 为 UnlitGeneric，不加法线 |
| 实拍源材质 | 12 套 ambientCG 1K-JPG Color + NormalGL | `assets/r82_cc0/` |
| 海岛战役包 | 80,799,445 B，136 条目，43 基础 + 42 法线 | `reports/r82_repack_island.log`、`srctools.vpk` 核对 |
| 迷宫战役包 | 82,534,589 B，146 条目，47 基础（含 rain_*）+ 42 法线 | `reports/r82_repack_mw.log`、同上 |
| 麦田战役包 | 92,900,138 B，146 条目，47 基础 + 42 法线 | 同上 |
| R82 天空包 | 78,160,955 B，176 条目：43 VMT + 43 基础 VTF + 42 法线 + 48 skybox | `maps/theme_sky_assets_r82.vpk` |
| 可见面自定义覆盖率 | 98.04% | `reports/r81_material_audit_final.txt` |
| 未覆盖面 | 约 1.96% | 同上 |

> 覆盖率沿用 R81 的 167,403 总面 / 30,797 工具面 / 136,606 可见面 / 133,930 自定义面审计口径。R82 只是替换材质内容，没有改 BSP 的材质路径，所以覆盖分母不变；本次把原先遗漏的 `city_asphalt_plain`（城市 c1 有 1,076 面在用）也纳入了更新。

## 已做的真实感处理

- **城市**：沥青、混凝土人行道、砖立面、办公楼立面、玻璃窗、横道、车道线；人行道有骨料、接缝和裂纹，沥青更暗，横道做磨旧掉漆。
- **地铁**：墙砖和地砖使用实拍瓷砖，叠加低频污斑、雨痕、缝隙脏污；金属件加 phong。
- **迷宫**：金属墙、格栅、地面、岩石、混凝土；保留深色雨幕下的暗金属，不再用纯色块。
- **海岛**：木板、沙滩、草地、混凝土、金属、灰泥；木地板有木纹和板缝。
- **麦田**：泥土、麦茬、草地、土路、车辙、谷仓木/金属、屋顶、砖；泥土和车辙保留颗粒与湿痕。
- **玻璃/金属**：`$phong`、`$phongexponent`、`$phongboost`、`$phongtint`、`$phongfresnelranges`；玻璃仍保持 `UnlitGeneric`。
- **法线**：所有非玻璃材质生成 `_n.vtf`，VMT 增加 `$bumpmap`；基础贴图 DXT1，法线 DXT5 + `VTFFlags.NORMAL`。

## 验证

- `vbsp` 城市 c1 单图验证：退出码 0，日志 `logs/r82_test_city1.log` 无 `Error reading material`。只做材质探针，没有采用全量 `vrad`；那次重编译把 BSP 从 20,786,328 涨到 50,869,032，已从 `maps/r82_install_before/` 还原。
- **VPK 可移植性**：临时移走 `left4dead2/maps/island_c1.bsp`，只从 `addons/island_campaign.vpk` 启动 `island_c1`，场景正常加载，无紫黑格；截图 `reports/r82_vpk_island1.png`，随后已还原 BSP。
- **实拍抽检**：城市 `r82_test_city1.png` / `r82_test_city_cross3.png`，地铁 `r82_test_metro1.png`，迷宫 `r82_test_maze2.png`，海岛 `r82_vpk_island1.png`，麦田 `r82_test_wheat_field.png`。
- **材质预览**：`reports/r82_materials/_contact_sheet.png`（43 张基础贴图）；`reports/r82_material_maps_contact.png`（8 组基础贴图与 NormalGL 对照）。

## 仍未解决/需要说明

1. **城市路口上部仍有一块偏白大板**。压暗 `city_facade_concrete`、`city_facade_office` 后实拍无变化，说明不是材质 VMT 亮度单独造成；更像旧 lightmap/直射天光把大面照白。要彻底压下去需要改 lightmap 或重烘焙，不属于本轮“只换材质”的范围。
2. **地铁地板有轻微彩虹/虹彩色带**。R81 同角度实拍也存在，R82 不是新引入；来源更可能是旧 HDR/lightmap 的颜色插值，而不是 VTF 法线。
3. **麦田室外仍偏亮**。`wheat_c2` 与 R81 同角度都偏亮，属于旧光照/麦秆 prop 组合，不是本轮材质造成。
4. 法线贴图只能补表面细节，不能改变低模轮廓和旧光照方向；远景仍会看出多边形边。
5. `maze_vent` 对比度、`metro_wall_tile` 污渍量是否继续加/减，仍可由你拍板。

## 文件位置

- 游戏内材质：`D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map`
- 已安装包：`...\left4dead2\addons\island_campaign.vpk`、`maze_campaign.vpk`、`wheat_campaign.vpk`、`zz_theme_sky.vpk`
- 生成脚本：`tool/make_r82_realistic.py`
- 重打脚本：`tool/repack_campaign_vpks.py`
- 材质备份：`maps/r82_materials_before/`、`maps/r82_install_before/`、`maps/r82_packs_before/`
