# R83 全材质真实感收口

## 结论

这一轮不是只给 R82 的 43 个材质改色，而是按 15 张 BSP 的实际面表，把玩家能看到的 **59 个 coord2map 世界表面**全部重做，并额外补了 **1 个麦田草材质**。

城市砖墙、城市办公楼灰壁柱、海岛木地板、麦田 prop 高光、迷宫地板亮度都做了针对性处理；材质已覆盖到游戏 loose 目录，三套战役 VPK 和天空包已经重打并安装。

## 数量

- **59 个 BSP 实际使用的 coord2map 材质**，比 R82 的 43 个多 16 个。
- **57 张法线贴图**；`city_window_lit` 和 `window_glass` 不加。
- **1 个补丁材质 `wheat_grass`**：按麦田草亮度 0.90 单独压暗，和 59 个一起进包。
- 基础 VTF 仍是 **512×512 DXT1 174,992 B**，法线仍是 **512×512 DXT5 349,760 B**。

验证来源：`reports/r83_materials.json`、`reports/r83_material_gen.log`、`reports/r83_bsp_surface_audit.txt`、`left4dead2/materials/coord2map` 文件统计。

## R82 漏掉的 16 个

`shopfront` 4,714 面、`sidewalk_tile` 566 面、`barn_roof` 177 面、`barn_red` 111 面、`barn_door` 54 面、`window_glass` 32 面，以及 `door_plate_01` 到 `door_plate_12` 共 300 面。这 16 个合计 **5,954 个可见面**。

- `shopfront`：暗色店面玻璃 + 竖向金属窗框。
- `sidewalk_tile`：混凝土 + 砖缝/裂纹。
- `barn_roof`：深色波纹金属 + 锈斑。
- `barn_red`：红褐木板 + 竖向板缝和钉子。
- `barn_door`：深木门 + 板缝。
- `window_glass`：在旧窗玻璃预览上继续压暗。
- `door_plate_01..12`：深青铜底 + 金色边框 + 大号房号，避免 12 张全是纯棕色。

验证来源：`reports/r83_bsp_surface_audit.txt`。

## 做完的修正

- **城市白壁柱**：`city_facade_brick` 和 `city_facade_office` 中低饱和（`sat<0.11`）且亮度大于 55 的灰色像素统一乘 0.52；红砖和黑窗不动。
- **海岛木地板**：降饱和到 0.72、亮度 0.88、对比度 1.04，减少橙味。
- **麦田 prop**：`materials/models/props_foliage/wheatfield01.vmt` 的 `$color2` 从 `[1.12 1.06 0.86]` 改成 `[0.68 0.62 0.46]`，并把 VMT、VTF 一起打进 `wheat_campaign.vpk`。
- **麦田草**：`wheat_grass` 亮度 0.90。
- **迷宫地板**：`maze_floor` 亮度 1.08。

验证来源：`tool/make_r83_all.py`、`reports/r83_materials/city_facade_brick.png`、`left4dead2/materials/models/props_foliage/wheatfield01.vmt`。

## 覆盖率口径

按 BSP 的 `area>0` 可见面重新统计：

- 15 图可见面：**153,241**
- 工具面：**9,730**
- `coord2map` 面：**137,575**
- 引擎 stock 面：**5,936**
- `coord2map` 占非工具面：**95.86%**

这次的说法比 R82 的 98.04% 更严格：R82 的 98.04% 是 R81 的 VMF 审计口径，里面把一些编译后面积归零的面也算进去了；R83 直接按 BSP 可见面算。**137,575 个 coord2map 面现在全部有对应材质**，剩下 5,936 面是引擎自带材质，不在本轮替换范围。

验证来源：`reports/r83_bsp_surface_audit.txt`。

## 包与安装

- `island_campaign.vpk`：**89,899,943 B，189 条目，61 个 coord2map VMT**
- `maze_campaign.vpk`：**91,635,087 B，199 条目，65 个 coord2map VMT**
- `wheat_campaign.vpk`：**107,593,964 B，201 条目，65 个 coord2map VMT，含 `wheatfield01.vmt/.vtf`**
- `zz_theme_sky.vpk`：**87,261,453 B，229 条目，61 个 coord2map VMT**

四个包已复制到 `left4dead2/addons`，源包与已安装包的 SHA256 已逐包核对一致。

验证来源：`reports/r83_bsp_surface_audit.txt`、`reports/r83_pack.log`、`reports/r83_sky_pack.log`。

## 已验证

- 材质拼图：`reports/r83_materials/_contact_sheet.png`，59 张基础贴图，门牌 01–12 可读。
- 城市砖墙近拍：`reports/r83_city_brick.png`、`reports/r83_city_brick2.png`，砖缝、灰泥和磨损可见。
- 麦田同角度：`reports/r83_wheat_field.png`，麦秆从 R82 的刺眼白黄变成金黄色，但仍保留高对比。
- VPK-only：临时移走 `left4dead2/materials/coord2map` 和 `wheatfield01.vmt/.vtf`，只靠 `wheat_campaign.vpk` 启动 `wheat_c2`，场景正常加载，没有紫黑格；截图 `reports/r83_vpk_wheat.png`，随后已还原 loose 文件。
- 控制台：`reports/r83_console_pre.txt`、`reports/r83_console_post.txt` 均无 `No Steam logon`、`Error reading material`。

## 仍未解决

1. **城市上部白板没有拿到目标立面实拍**。R83 已同时压暗 `city_facade_brick` 和 `city_facade_office` 的灰色像素，但两次城市机位都落在砖墙/墙角，无法证明白板已消失。R82 的结论仍成立：更像旧 lightmap/直射天光，不是单纯 VMT 亮度。
2. **地铁地板彩虹条带未动**。R81/R82 同角度就有，R83 没改光照/lightmap，不能把这条算成材质已修。
3. **麦田仍偏亮**。`$color2` 已经明显压低，但截图里麦秆高光还在；继续压会发灰，是否再压需要你拍板。
4. **门牌 01–12 只做了贴图预览**，还没在原地图门牌尺寸上逐张实拍；字号是否合适仍待确认。
5. 法线只能补表面细节，不能改低模轮廓和旧光照方向。

## 文件位置

- R83 生成器：`tool/make_r83_all.py`
- R83 单机位实拍：`tool/r83_view.ps1`
- 三套战役重打：`tool/repack_campaign_vpks.py`
- 材质备份：`maps/r83_materials_before/`
- 包备份：`maps/r83_packs_before/`
- 最终报告：`reports/r83_all_materials.md`

## 信心指数

**8.5 / 10**。材质生成、包体积、SHA256、VPK-only 加载都有直接证据；扣分项是城市白板和地铁彩虹没有拿到最终实拍闭环。
</content>
