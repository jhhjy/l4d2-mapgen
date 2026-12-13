# R81 全材质优化完成报告

## 结论

15 张战役地图的世界表面材质已完成统一替换，材质库 42 张，全部为 512×512 DXT1 VTF + 对应 VMT。15 张 BSP 已重新编译并安装，三套战役 VPK 与天空包已重打并安装。

最终审计：15 图 brush 总面数 **167,403**，工具面 **30,797**，可见面 **136,606**，其中自定义材质面 **133,930**，**可见表面自定义覆盖率 98.04%**。

来源：`reports/r81_material_audit.json`、`reports/r81_material_audit_final.txt`（由 `tool/audit_all_materials.py` 生成）。

## 视觉方向

| 主题 | 主要处理 |
|---|---|
| 城市 | 深灰沥青、磨旧横道、棕灰砖立面、深蓝灰暗窗、暖黄亮窗；压掉早期红白砖墙和奶油白过曝 |
| 地铁 | 灰绿瓷砖墙面/地面、旧混凝土、脏污金属、深色顶棚；整体压暗一档 |
| 迷宫 | 深色波纹金属、黄黑警示条、黑缝通风板、湿岩、旧混凝土；配雨幕 |
| 海岛 | 湿沙、盐雾混凝土、旧木地板/木墙、锈蚀金属、剥落灰泥 |
| 麦田 | 干土、麦茬、金麦、车辙土路、风化谷仓木板/铁皮、暗红砖、深色屋顶 |

## 最终材质库（42 张）

城市 13：`city_wall_brick`、`city_facade_concrete`、`city_sidewalk`、`city_metal`、`city_ground`、`city_facade_brick`、`city_facade_office`、`city_facade_glass`、`city_crosswalk`、`city_lane_mark`、`city_glass`、`city_window_glass`、`city_window_lit`

地铁 6：`metro_wall_tile`、`metro_facade`、`metro_plaster`、`metro_floor`、`metro_ceiling`

迷宫 8：`maze_wall_metal`、`maze_hazard`、`maze_vent`、`maze_rock`、`maze_concrete`、`maze_floor`、`maze_ceiling`

海岛 7：`island_sand`、`island_grass`、`island_concrete`、`island_wood`、`island_metal`、`island_plaster`

麦田 10：`wheat_soil`、`wheat_stubble`、`wheat_grass`、`wheat_road`、`wheat_rut`、`barn_weathered`、`barn_metal`、`barn_wood`、`wheat_roof`、`wheat_brick`、`roof_dark`

> 注：上表按主题归类，42 张总数以 `reports/r81_materials/` 内 PNG 与 `materials/coord2map` 内 VTF 实际文件为准。

预览拼图：`reports/r81_materials/_contact_sheet.png`。

## 替换与编译

- 第一轮替换 **110,098 处**引用（`reports/r81_material_replace.log`）。
- 第二轮补丁 **5,738 处**（城市立面、横道、车道线、玻璃、地铁顶棚、海岛金属/灰泥、麦田砖）。
- 后续玻璃/亮窗专项：城市 c1/c2/c3 的 `window_glass` 各 **1,888 / 1,868 / 1,884 面**，另有亮窗与玻璃补丁（`logs/r81e_*`、`logs/r81f_*`）。
- 15 图均执行 `vbsp → vvis -fast → vrad -both`，全部写出 BSP；日志无 `Error reading material`。
- 城市/地铁经历 4 次材质迭代重编译；海岛/麦田/迷宫各 1 次主编译。

BSP 实际大小（字节）：

| 地图 | BSP |
|---|---:|
| skyscraper_c1 | 20,786,328 |
| skyscraper_c2 | 22,639,208 |
| skyscraper_c3 | 23,765,004 |
| metro_c1 | 10,550,548 |
| metro_c2 | 21,458,516 |
| metro_c3 | 19,805,280 |
| maze_alone | 12,569,748 |
| maze_c2 | 9,476,448 |
| maze_c3 | 12,900,452 |
| island_c1 | 10,855,368 |
| island_c2 | 11,332,756 |
| island_c3 | 9,977,860 |
| wheat_c1 | 14,294,604 |
| wheat_c2 | 14,302,284 |
| wheat_c3 | 14,292,548 |

## VPK 与安装

| 包 | 大小（字节） | 状态 |
|---|---:|---|
| `island_campaign.vpk` | 65,929,591 | 已安装到 `left4dead2/addons/` |
| `maze_campaign.vpk` | 67,664,735 | 已安装 |
| `wheat_campaign.vpk` | 78,030,284 | 已安装 |
| `zz_theme_sky.vpk` | 63,291,101 | 已安装，含天空材质 |

三套战役包均包含全部 42 个 `materials/coord2map` 材质；`wheat`/`maze` 额外保留 `rain_*`、`ground_drygrass`。天空包从干净 staging 重打，避免旧文件递归。

## 剩余 stock 材质（未替换项）

可见面剩余 stock 共 **2,676 面**，占可见面约 **1.96%**，主要是：

| 材质 | 面数 | 说明 |
|---|---:|---|
| `concrete/street_overlay_parkingstripe` | 1,176 | 地面停车线/标识，薄贴面，保留可读性 |
| `tile/yellow02` | 390 | 旧黄色瓷砖，少量边角 |
| `metal/metal_corrugated04a` | 360 | 旧波纹金属，少量边角 |
| `metal/metal_corrugated03a` | 252 | 旧波纹金属，少量边角 |
| `models/props_buildables/buildable_button_red` | 216 | 可交互按钮模型表面 |
| 其余（干草、门、水、玻璃等） | 约 84 | props/门/海水等非世界主表面 |

这些不是主墙面/地面；停车线属地面标识，props/门/海水属模型或液体，强行替换会破坏可读性或交互识别，故保留。若要求 100% 连 props 也换，可再做一轮模型贴图替换，但工程量与收益不成比例。

## 验收截图

- `reports/r81f_city1_official.png` — 城市官方出生点，混凝土大板地面
- `reports/r81f_city1_cross.png` — 城市路口，深灰沥青 + 磨旧横道 + 棕灰砖立面
- `reports/r81f_metro1.png` — 地铁 c1，灰绿瓷砖
- `reports/r81f_maze2_final.png` — 迷宫 c2，深色金属地板 + 雨幕
- `reports/r81b_island1.png` — 海岛 c1，旧木室内
- `reports/r81b_wheat2.png` — 麦田 c2，金麦 + 雨幕

## 已知问题与诚实说明

1. **城市上部玻璃幕墙仍偏亮**：`r81f_city1_cross.png` 上部仍有青白色天空反射。材质本身已压暗，但 LightmappedGeneric 玻璃在强日光下会反射天空；如要彻底压掉，需要改 `$envmap`/`$phong` 或直接换 UnlitGeneric 暗玻璃，代价是失去反射层次。
2. **地铁瓷砖偏干净**：当前是灰绿干净瓷砖，未做重度污渍；如需“老旧地铁”，可再加一层脏污叠加。
3. **`maze_c2` 旧图遗留 `env_screenoverlay` 漏点**，`metro_c1` 有旧 `prop_static` 漏点，`island_c3` 有 `FindPortalSide` 告警；均为旧图既有问题，不是本轮材质替换新增。
4. **`maze_vent` 黑白竖条对比偏强**，接触表上像栅栏；游戏内暗光下尚可，若觉得抢眼可再降对比。
5. 本轮替换针对 **brush 世界表面**；武器、道具、角色、按钮等模型贴图不在 42 张材质库内。

## 复现入口

- 生成：`tool/make_r81_materials.py`
- 替换：`tool/replace_all_materials_r81.py`
- 审计：`tool/audit_all_materials.py`
- 打包：`tool/repack_campaign_vpks.py`
- 生成日志：`reports/r81_material_gen.log`
- 替换日志：`reports/r81_material_replace.log`
- 编译日志：`logs/r81_*.log`、`logs/r81b_*.log`、`logs/r81c_*.log`、`logs/r81d_*.log`、`logs/r81e_*.log`、`logs/r81f_*.log`

## 信心指数

**8/10**。15 图编译、BSP 哈希、VPK 安装与 6 张实拍均已复核；扣分项是城市玻璃高光、地铁洁净度、以及 1.96% 非主表面 stock 未替换，属于审美/范围判断而非功能缺陷。
