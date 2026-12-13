# R87 全地图材质优化收口报告

## 结论

R87 把 15 张正式地图共用的一套 `coord2map` 材质重新做了一轮“现实磨损”处理，并重打、安装 4 个主包；另外修正了麦田模型被 `overgrowth_assets.vpk` 覆盖的问题。

- 正式地图：`island_c1/c2/c3`、`wheat_c1/c2/c3`、`maze_alone/c2/c3`、`metro_c1/c2/c3`、`skyscraper_c1/c2/c3`，共 15 张。
- 本轮没有重新编译 VMF，只改材质、VMT、VTF 和 VPK；因此不改变碰撞、导航、刷怪和关卡逻辑。
- 材质总数仍为 59 个，法线 57 张。
- 6 个相关 VPK 的源文件与已安装文件 SHA256 全部一致。

## 各主题改了什么

### 海岛 island

- `island_grass`：压暗后叠加两级低频噪声，做出干草片、裸土片和明暗斑，不再是一整块均匀绿。
- `island_sand`：补风蚀亮斑、湿沙暗斑和碎贝壳点，沙地不再像一块平涂橄榄布。
- `island_wood`：保留木纹，补轻微污渍和明暗变化。
- 草地贴图对比度标准差从上一版约 `2.3` 提升到 `6.9`（RGB 三通道分别约 `6.94/5.61/3.44`），沙地为 `8.56/8.32/7.56`。

### 麦田 wheat

- 关键发现：模型 `wheat_field_s01.mdl` 内部纹理列表指向 `materials/models/props_foliage/wheatfield01.vmt`，但 `overgrowth_assets.vpk` 里也有一份同名旧材质，且实际加载优先级高于 `wheat_campaign.vpk` / `zz_theme_sky.vpk`。只改小麦包和天空包时画面完全不变。
- 处理：直接烘焙 `wheatfield01.vtf`，RGB 先做 gamma `1.18` 压高光，再乘 `0.82`，保留 alpha；并把 VMT/VTF 写回 `overgrowth_assets.vpk`，同时塞进小麦包和天空包，保证以后换加载顺序也不会回退。
- 麦田 c1 同一机位实测：
  - 平均亮度 `138.4 → 118.3`
  - `>240` 过曝像素占比 `2.10% → 1.51%`
  - p99 仍为 `245`，但大面积发白的麦芒已经压成暗金/棕黄。

### 迷宫 maze

- `maze_wall_metal`：增加竖向板缝、铆钉、分块明暗、锈迹和污痕，把原来的密集横条纹拆成工业墙板。
- `maze_hazard`：黄黑警示条补锈、脏污和斜划痕，不再像刚出厂。
- `maze_concrete/rock/vent/ceiling/floor`：分别补裂纹、积灰、暗斑和边缘磨损。
- c1/c3 的出生视角已经能看到竖向板缝；c2 是夜雨图，出生点被雨幕覆盖，材质判断以 c3 为准。

### 地铁 metro

- `metro_wall_tile`：增加瓷砖缝污痕、边缘积灰和轻微釉面高光（`phongexponent 9`、`phongboost 0.09`）。
- `metro_plaster/floor/ceiling/facade`：补污渍、裂纹、接缝和暗角。
- c1 出生视角平均亮度 `112.8 → 93.8`，p99 `168 → 141`；瓷砖不再一片亮白，但还没有到“老旧地铁”的强度。

### 城市 skyscraper

- 城市本轮不重做底图，保留 R86 已确认的 `city_facade_concrete` 0.46 横带修复。
- 修正 `city_facade_glass` 的 `$surfaceprop` 为 `glass`，避免玻璃继续按混凝土处理。
- 城市 c1 改前/改后平均亮度 `77.2 → 77.3`，p99 均为 `225`，确认没有回归。

## 量化验收

截图统计统一裁掉顶部录屏条和两侧黑边，取 `x=100..1180, y=60..660` 的灰度区域。

| 主题/代表图 | 改前平均亮度 | 改后平均亮度 | 改前 >240 | 改后 >240 | 改前 p99 | 改后 p99 |
|---|---:|---:|---:|---:|---:|---:|
| 海岛 c1 | 126.0 | 124.2 | 0.11% | 0.08% | 222 | 219 |
| 麦田 c1 | 138.4 | 118.3 | 2.10% | 1.51% | 245 | 245 |
| 迷宫 c1 | 65.9 | 64.4 | 0.32% | 0.19% | 184 | 170 |
| 地铁 c1 | 112.8 | 93.8 | 0.17% | 0.16% | 168 | 141 |
| 城市 c1 | 77.2 | 77.3 | 0.80% | 0.80% | 225 | 225 |

数值来源：

- `reports/r87_make.log`：59 个材质的平均亮度和法线生成结果。
- `reports/r87_material_audit.log`：15 张 VMF 的材质引用面数。
- `reports/r87_visual_env.log`、`reports/visual_env_audit_20261126.json`：15 图 sky/light/fog/tonemap 审计。
- `reports/r87_allmaps/`：全部对比截图和拼图。
- `reports/r87_pack_hashes.txt`：6 个包的完整 SHA256 和源/安装一致性。
- `reports/r83_console_post.txt`：最后一次进图控制台尾部，无材质缺失/加载失败报错。

## 包与安装

| 包 | 字节 | 条目 | SHA256 前 16 位 | 源/安装一致 |
|---|---:|---:|---|---|
| `island_campaign.vpk` | 89,900,076 | 189 | `BF603CBB1B0D4A33` | 是 |
| `wheat_campaign.vpk` | 107,594,105 | 201 | `B1626F9EF3E49E1E` | 是 |
| `maze_campaign.vpk` | 91,635,220 | 199 | `7E3DFE9A73C5C3AB` | 是 |
| `zz_theme_sky.vpk` | 92,854,922 | 231 | `2489A49BA586D50E` | 是 |
| `overgrowth_assets.vpk` | 13,625,543 | 34 | `C30319223D285105` | 是 |
| `zzz_wheat_tone.vpk` | 5,593,359 | 2 | `110E9C7D21015533` | 是 |

`overgrowth_assets.vpk` 和 `zzz_wheat_tone.vpk` 不是新增战役包，只是保证麦田压暗贴图不被旧资源覆盖。

## 还没解决的问题

1. **地铁 c3 出生点是黑的**：只有手电筒一圈光，不能用来判断瓷砖；本轮以 c1/c2 作为地铁代表图。
2. **迷宫 c2 是夜雨图**：出生点被雨幕和白噪点盖住，`r_drawparticles 0` 没有关掉雨；材质判断以 c3 为准。
3. **海岛地形仍是低模大三角面**：草地/沙地纹理已经不再纯色平涂，但坡面轮廓和天空仍偏空，需要后续在 VMF 里加起伏、岩石、枯木和海岸线道具，单靠材质补不回来。
4. **城市楼体仍偏方盒**：R86 已解决白横带，本轮没有再改城市底图；要更现实需要逐楼做窗框、退台、雨棚和屋顶设备。
5. **地铁地板彩虹**仍未复现、未定位；去/留 `$bumpmap` 无差异，倾向旧 HDR 编译产物，需要重新编译或换 lightmap 才能确认。
6. **门牌 01–12**仍只有材质级对比，没有逐张游戏内近拍。

## 证据图

- 15 图总览：`reports/r87_allmaps/_final_contact.png`
- 五主题前后对比：`reports/r87_theme_compare.png`
- 关键材质：`reports/r87_key_materials.png`
- 麦田前后：`reports/r87_allmaps/wheat_c1_scenic.png` / `reports/r87_allmaps/wheat_c1_final.png`
- 海岛前后：`reports/r87_allmaps/island_c1_scene.png` / `reports/r87_allmaps/island_c1_scene_final.png`
- 迷宫前后：`reports/r87_allmaps/maze_alone_spawn.png` / `reports/r87_allmaps/maze_alone_spawn_after.png`
- 地铁前后：`reports/r87_allmaps/metro_c1_spawn.png` / `reports/r87_allmaps/metro_c1_spawn_after.png`
- 城市前后：`reports/r87_allmaps/skyscraper_c1_scene.png` / `reports/r87_allmaps/skyscraper_c1_r87_after.png`

## 信心指数

**8.5 / 10**。

扣分原因：材质与打包链路已经完整验证，但地铁 c3、迷宫 c2 的出生视角被黑暗/雨幕遮挡，无法给出每张图的理想机位验收；海岛和城市的地形/楼体低模问题也不是材质层能完全解决的。
