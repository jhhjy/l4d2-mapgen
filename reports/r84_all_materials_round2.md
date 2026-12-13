# R84 继续优化：城市白柱与麦田定版

## 结论

这一轮把上一轮留下的两个“看着还差一点”的问题继续往下压了。

城市那排白色砖柱已经确认不是 `city_facade_brick`，而是 **`city_wall_brick`**。用 `city_wall_brick` 的 R82 照片底图压到 **0.50** 后，柱面从接近纯白变成有砖缝、有明暗的灰石；纯 VPK 环境实拍也保持这个效果。

麦田小麦 prop 的 `$color2` 从 R83 的 `[0.68 0.62 0.46]` 再降到 **`[0.58 0.53 0.39]`**；同机位截图里麦秆由刺眼白黄变成暗金色，强高光明显收住。

## 数字

- R83 的 **59 个 BSP 实际材质**保持不变；加上 `wheat_grass` 补丁后仍是 **60 个基础材质、57 张法线**。
- `city_wall_brick` 亮度：**0.50 × R82 底图**。
- `city_facade_office` 亮度：**0.45 × R83 柱面**，只作为辅助，实际白柱主材是 `city_wall_brick`。
- 小麦 prop `$color2`：**0.58 / 0.53 / 0.39**。
- 最终包：`island_campaign.vpk` 89,899,943 B / 189 条目；`maze_campaign.vpk` 91,635,087 B / 199 条目；`wheat_campaign.vpk` 107,593,966 B / 201 条目；`zz_theme_sky.vpk` 87,261,453 B / 229 条目。

验证来源：`reports/r83_bsp_surface_audit.txt`、`reports/r84_pack.log`、`reports/r84_sky_pack.log`、`reports/r84_vpk_city_final.png`。

## 城市白柱

上一轮压 `city_facade_office` 没有效果，是因为白柱实际落在 **`city_wall_brick`** 上。R84 对 `city_wall_brick` 做 0.50 压暗，保留了砖缝和风化细节：

- 压暗前：`reports/r84_city_wall_paked.png`，柱面仍然接近纯白。
- 压暗后：`reports/r84_city_wall_final.png`，柱面变灰石。
- 纯 VPK 复拍：`reports/r84_vpk_city_final.png`，临时移走 loose `coord2map` 后依然保持灰石效果，没有回白。

验证来源：`reports/r84_city_wall_paked.png`、`reports/r84_city_wall_final.png`、`reports/r84_vpk_city_final.png`。

## 麦田

`wheatfield01.vmt` 只改 `$color2`，没有动模型和贴图。数值从 R83 的 `0.68 / 0.62 / 0.46` 改为 **`0.58 / 0.53 / 0.39`**，并确认 `wheat_campaign.vpk` 内的 VMT 是同一组新值。

验证来源：`reports/r84_wheat_before/wheatfield01.vmt`、`wheat_campaign.vpk` 内 `materials/models/props_foliage/wheatfield01.vmt`、`reports/r84_wheat_darker.png`。

## 地铁彩虹

这轮做了对照实验：把 `metro_floor.vmt` 的 `$bumpmap` 去掉，拍 `reports/r84_metro_nobump.png`；再恢复法线，拍 `reports/r84_metro_bump.png`。在 `metro_c1` 的同一组机位下，两图没有明显彩虹差异，说明彩虹不是 `metro_floor_n` 单独造成。VMT 已恢复原样，没有留下无效改动。

验证来源：`reports/r84_metro_nobump.png`、`reports/r84_metro_bump.png`、`metro_floor.vmt`。

## 包与安装

四个包已经重新生成、复制到 `left4dead2/addons`，源包与安装包的 SHA256 逐包一致。`wheat_campaign.vpk` 内已确认含 `materials/models/props_foliage/wheatfield01.vmt`，`$color2` 为 `[0.58 0.53 0.39]`。

验证来源：`reports/r84_pack.log`、`reports/r84_sky_pack.log`、SHA256 核对结果。

## 仍未解决

1. **地铁彩虹仍有理论上的 lightmap 可能**。这次只排除了 `metro_floor_n` 法线，没有重烘焙 `metro_c1` 的 HDR/lightmap；如果还要追，需要 vrad 重烘焙，不属于纯材质改动。
2. **门牌 01–12 仍未逐张实拍**，只确认了贴图与包内容。
3. **麦田仍不是“完全无高光”**，但已经从白黄刺眼降到暗金；继续压会发灰。
4. 法线只能补表面细节，不能改低模轮廓和旧光照方向。

## 文件位置

- R84 生成逻辑：`tool/make_r83_all.py`
- R84 材质备份：`maps/r84_materials_before/`
- R84 麦田备份：`maps/r84_wheat_before/`
- R84 重打日志：`reports/r84_pack.log`、`reports/r84_sky_pack.log`
- 最终报告：`reports/r84_all_materials_round2.md`

## 信心指数

**8.8 / 10**。城市白柱与麦田都有明确的前后对比和纯 VPK 实拍；扣分项是地铁彩虹仍未定位到最终光照根因，门牌也没有逐张进游戏验收。
</content>
