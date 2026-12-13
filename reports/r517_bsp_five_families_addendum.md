# R517 五族口径补完：沙袋/路灯的笔刷材质与实体层证据

本文件是对 r517_bsp_five_families.md 的口径补完，两文件合看。
前一份只统计 prop 模型；本份补扫 texdata 面级材质与非 prop 实体，回答"prop=0 是否等于官方图里没有"。
扫描范围仍为 23 关，只读 BSP，失败 0。口径：面数=该材质在 b.faces 中的出现次数；实体计数=实体块 classname 计数。

## 一、面级材质命中（23 关全量 texdata）

关键词 sandbag / barricade / metal_barricade / fortif / concrete_wall / lamp / light / fluorescent / streetlight / pole，归一化斜杠后匹配。命中仅 7 条，全部为室内荧光灯/发电机发光面，无一条沙袋/路障/灯柱材质：

- c2m1_highway  LIGHTS/FLUORESCENTCOOL003A 10 面
- c3m1_plankcountry  LIGHTS/FLUORESCENTCOOL003A 2 面
- c3m2_swamp  LIGHTS/GENERATOR_LIGHT 8 面
- c4m1_milltown_a  LIGHTS/FLUORESCENTCOOL003A 2 面
- c4m4_milltown_b  LIGHTS/FLUORESCENTCOOL003A 2 面
- c4m5_milltown_escape  LIGHTS/FLUORESCENTCOOL003A 2 面
- c5m1_waterfront  LIGHTS/FLUORESCENTCOOL003A 2 面

宽词复扫（sand/sack/barricade/fort/streetlight/lamp/pole，排除 metal 噪声）：MAT 命中 0 条。

## 二、非 prop 实体每图计数

跨图合计：func_brush 1018（23 图）、func_breakable 745（15 图）、light 706（23 图）、light_spot 698（23 图）、prop_door_rotating 399（22 图）、light_environment 23（23 图）、light_directional 23（23 图）；env_projectedtexture 0、light_spot_glow 0。

每图明细（light / light_spot / func_brush / func_breakable / prop_door_rotating）：

- c1m1_hotel: 95 / 69 / 195 / 8 / 29
- c1m2_streets: 15 / 30 / 30 / 12 / 13
- c1m3_mall: 3 / 41 / 36 / 431 / 39
- c1m4_atrium: 2 / 10 / 2 / 127 / 16
- c2m1_highway: 34 / 69 / 75 / 0 / 30
- c2m2_fairgrounds: 165 / 35 / 18 / 3 / 7
- c2m3_coaster: 154 / 102 / 58 / 4 / 11
- c2m4_barns: 57 / 16 / 13 / 1 / 3
- c2m5_concert: 8 / 42 / 4 / 0 / 2
- c3m1_plankcountry: 24 / 26 / 51 / 3 / 10
- c3m2_swamp: 5 / 7 / 7 / 0 / 3
- c3m3_shantytown: 18 / 33 / 12 / 52 / 14
- c3m4_plantation: 35 / 36 / 47 / 5 / 10
- c4m1_milltown_a: 15 / 11 / 71 / 0 / 42
- c4m2_sugarmill_a: 11 / 13 / 46 / 30 / 13
- c4m3_sugarmill_b: 15 / 18 / 46 / 30 / 13
- c4m4_milltown_b: 16 / 13 / 68 / 0 / 43
- c4m5_milltown_escape: 12 / 7 / 70 / 0 / 43
- c5m1_waterfront: 2 / 11 / 20 / 0 / 9
- c5m2_park: 4 / 13 / 20 / 3 / 8
- c5m3_cemetery: 4 / 25 / 67 / 6 / 4
- c5m4_quarter: 6 / 64 / 40 / 30 / 37
- c5m5_bridge: 6 / 7 / 22 / 0 / 0

1404 个 light/light_spot 中带 parent 或 model 键的为 0（全部游离，不挂任何灯柱）。

## 三、三件事的回答

a. 沙袋：23 关三通道全 0——prop 模型 0、笔刷材质 0 面、无 sandbag 类实体。最接近的防御构件是 prop_dynamic 木板路障 barricade001_128_reference（27 件/4 图）、razorwire（7 件/1 图）与混凝土护栏 concrete_barrier001_96（14 件/4 图）、concrete_wall001_96（9 件/1 图），均为 prop，不是沙袋。官方 23 关完全没有沙袋。

b. 路灯：prop 灯柱 0（telephone_pole002 仅 c1m2 1 件为电话线杆，iv_pole 为输液架，flagpole 为旗杆，bumpercar_pole 为碰碰车杆，均非路灯）；笔刷灯柱材质 0 面；照明由游离实体承担——light 706（23 图）+ light_spot 698（23 图），0/1404 挂 parent/model，env_projectedtexture 0、light_spot_glow 0。

c. 生成器含义（数字）：沙袋官方三通道样本全 0，无官方实现路径可参照，若做只能自建 prop 散布；路灯官方走实体照明（light 706 + light_spot 698，23 图全覆盖），不走 prop 散布，灯柱本体官方计数 0，需要则必须自建。

## 附：临时明细（D 盘）

- D:\L4D2_Work\_r517\five_families\addendum_material_faces.csv（面级材质命中）
- D:\L4D2_Work\_r517\five_families\addendum_entity_counts.csv（每图每类实体计数）
