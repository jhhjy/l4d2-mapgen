# 三方图 BSP 二进制解析

共 19 张图。

## 零、怎么读这张表（三条须知）

1. **僵尸刷新点列几乎全是 0，不代表图上没有僵尸。** L4D2 的 AI 出生位置
   主要由 **nav 网格** 决定，实体里的 `info_zombie_spawn` 只是部分图用的补充手法。
   所以这一列低是正常的，真正的密度要读 .nav，不是读实体块。
2. **检查点列全 0 同理。** 战役检查点由章节边界与 `func_checkpoint` 决定，
   而且每关通常单独一个 BSP，检查点在关与关之间，不落在本关实体里。
3. **面数 / 平面数来自 lump 字节量除以固定结构体大小**，整除校验通过才填数，
   不通过一律标 `?`。**道具数**是实体块里所有 `prop_*` 的总和，
   **唯一模型**是不重复的模型路径数——这两列才反映场景装点密度。
   注意 `MODELS` lump 记的是 brush model（世界刷 + func_brush），**不是道具模型**，别混。

## 一、规模与玩法密度总表

| 地图 | BSP 大小 | 实体 | 面数 | 平面 | 道具 | 唯一模型 | 光源 | panic/潮 |
|---|---|---|---|---|---|---|---|---|
| bloodtracks_01.bsp | 37.2 MB | 741 | 12004 | 9406 | 159 | 77 | 24 | 20 |
| bloodtracks_02.bsp | 40.8 MB | 1226 | 13700 | 13956 | 164 | 89 | 64 | 27 |
| bloodtracks_03.bsp | 32.7 MB | 1239 | 13353 | 12830 | 186 | 67 | 79 | 33 |
| bloodtracks_04.bsp | 22.9 MB | 778 | 9138 | 7042 | 155 | 74 | 45 | 15 |
| lost.bsp | 23.3 MB | 759 | 14854 | 12650 | 221 | 25 | 51 | 12 |
| lostschool_2.bsp | 17.0 MB | 249 | 7756 | 5164 | 110 | 19 | 9 | 7 |
| lostschool_3.bsp | 18.3 MB | 572 | 3732 | 9708 | 200 | 46 | 6 | 19 |
| suncity_m2.bsp | 30.0 MB | 301 | 8337 | 5904 | 148 | 50 | 21 | 5 |
| suncity_m3.bsp | 54.7 MB | 595 | 10717 | 8988 | 276 | 80 | 94 | 9 |
| sun_city.bsp | 25.7 MB | 342 | 6917 | 5558 | 53 | 28 | 28 | 7 |
| sv_tower.bsp | 59.6 MB | 1309 | 13082 | 18622 | 255 | 66 | 121 | 5 |
| w1.bsp | 27.1 MB | 767 | 10972 | 9530 | 87 | 45 | 81 | 19 |
| w2.bsp | 45.8 MB | 1178 | 18500 | 11676 | 474 | 61 | 84 | 4 |
| w3.bsp | 20.5 MB | 252 | 5527 | 1894 | 20 | 18 | 9 | 0 |
| l4d_viennacalling_city.bsp | 35.7 MB | 1365 | 12015 | 24166 | 631 | 161 | 154 | 5 |
| l4d_viennacalling_donauinsel.bsp | 24.5 MB | 809 | 14747 | 29662 | 318 | 86 | 72 | 3 |
| l4d_viennacalling_donauturm.bsp | 19.3 MB | 691 | 9879 | 28354 | 349 | 103 | 52 | 2 |
| l4d_viennacalling_gloomy.bsp | 29.8 MB | 757 | 9801 | 22244 | 269 | 86 | 65 | 4 |
| l4d_viennacalling_kaiserfranz.bsp | 26.5 MB | 658 | 9491 | 17454 | 206 | 90 | 96 | 5 |

## 二、各图实体分布（前 12）

### bloodtracks_01.bsp
- BSP 版本 21，实体 741 个
- `infodecal` × 150
- `prop_physics` × 109（物理道具）
- `env_soundscape_triggerable` × 66
- `ambient_generic` × 64
- `func_simpleladder` × 49
- `keyframe_rope` × 23
- `weapon_item_spawn` × 21
- `logic_choreographed_scene` × 19
- `prop_physics_multiplayer` × 17
- `func_detail_blocker` × 14
- `light_spot` × 13（聚光灯）
- `move_rope` × 11
- 高频模型：
  - 8 × `models/props_windows/window_industrial.mdl`
  - 8 × `models/props_junk/cardboard_box03.mdl`
  - 8 × `models/props_junk/cinderblock01a.mdl`
  - 7 × `models/props_junk/wood_pallet001a.mdl`
  - 7 × `models/props_junk/wood_crate001a.mdl`
  - 6 × `models/props_urban/oil_drum001.mdl`
  - 5 × `models/props_junk/cardboard_box07.mdl`
  - 5 × `models/props_junk/garbage_hubcap01a.mdl`

### bloodtracks_02.bsp
- BSP 版本 21，实体 1226 个
- `info_particle_system` × 311
- `infodecal` × 149
- `prop_physics` × 110（物理道具）
- `env_soundscape_triggerable` × 77
- `keyframe_rope` × 55
- `env_sprite` × 53
- `func_simpleladder` × 52
- `ambient_generic` × 44
- `light` × 33（点光源）
- `light_spot` × 31（聚光灯）
- `func_brush` × 24（功能刷）
- `func_detail_blocker` × 23
- 高频模型：
  - 10 × `models/props_junk/garbage_beercan01a_fullsheet.mdl`
  - 7 × `models/props_doors/shackwall01.mdl`
  - 7 × `models/props_junk/wood_crate001a.mdl`
  - 6 × `models/props_fortifications/traffic_barrier001.mdl`
  - 6 × `models/props_urban/tire001.mdl`
  - 6 × `models/props_junk/cinderblock01a.mdl`
  - 6 × `models/props_equipment/oxygentank01.mdl`
  - 5 × `models/props_downtown/metal_door_112.mdl`

### bloodtracks_03.bsp
- BSP 版本 21，实体 1239 个
- `infodecal` × 278
- `prop_physics` × 145（物理道具）
- `info_particle_system` × 120
- `env_soundscape_triggerable` × 91
- `func_simpleladder` × 63
- `ambient_generic` × 51
- `light` × 45（点光源）
- `env_sprite` × 36
- `weapon_item_spawn` × 36
- `light_spot` × 34（聚光灯）
- `keyframe_rope` × 20
- `info_remarkable` × 19
- 高频模型：
  - 13 × `models/props_junk/cardboard_box07.mdl`
  - 10 × `models/props_junk/propanecanister001a.mdl`
  - 9 × `models/props_junk/garbage_spraypaintcan01a.mdl`
  - 8 × `models/props_downtown/metal_door_112.mdl`
  - 8 × `models/props_junk/garbage_beancan01a.mdl`
  - 7 × `models/props_interiors/waterbottle.mdl`
  - 6 × `models/editor/playerstart.mdl`
  - 6 × `models/props_junk/gascan001a.mdl`

### bloodtracks_04.bsp
- BSP 版本 21，实体 778 个
- `infodecal` × 168
- `prop_physics` × 89（物理道具）
- `weapon_item_spawn` × 53
- `prop_dynamic` × 50（动态道具）
- `env_soundscape_triggerable` × 45
- `ambient_generic` × 38
- `light` × 32（点光源）
- `func_simpleladder` × 29
- `info_particle_system` × 23
- `env_sprite` × 18
- `info_survivor_position` × 16
- `light_spot` × 13（聚光灯）
- 高频模型：
  - 14 × `models/props_junk/cardboard_box07.mdl`
  - 7 × `models/props_junk/metal_paintcan001b.mdl`
  - 6 × `models/props_downtown/metal_door_112.mdl`
  - 6 × `models/props_fortifications/concrete_barrier01.mdl`
  - 6 × `models/props_junk/cinderblock01a.mdl`
  - 5 × `models/props_urban/fence_gate_post001.mdl`
  - 4 × `models/props_interiors/waterbottle.mdl`
  - 4 × `models/props_windows/window_industrial.mdl`

### lost.bsp
- BSP 版本 21，实体 759 个
- `infodecal` × 173
- `prop_door_rotating` × 114（旋转门）
- `prop_physics` × 99（物理道具）
- `func_breakable` × 90（可破物）
- `light` × 51（点光源）
- `func_simpleladder` × 45
- `env_fire` × 35
- `weapon_item_spawn` × 14
- `env_shooter` × 10
- `logic_choreographed_scene` × 10
- `commentary_zombie_spawner` × 7
- `weapon_spawn` × 7（武器补给）
- 高频模型：
  - 83 × `models/props_interiors/furniture_chair03a.mdl`
  - 80 × `models/props_doors/doormainmetal01.mdl`
  - 21 × `models/props_doors/doormain01.mdl`
  - 5 × `models/props_downtown/metal_door_112_static.mdl`
  - 4 × `models/props_doors/doorglassmain01_dm01.mdl`
  - 4 × `models/props_downtown/metal_door_112_static_noskins.mdl`
  - 3 × `models/props_junk/wood_crate001a.mdl`
  - 2 × `models/props_office/computer_monitor_01.mdl`

### lostschool_2.bsp
- BSP 版本 21，实体 249 个
- `prop_door_rotating` × 54（旋转门）
- `prop_physics` × 44（物理道具）
- `func_breakable` × 27（可破物）
- `prop_dynamic` × 10（动态道具）
- `light` × 9（点光源）
- `func_simpleladder` × 9
- `weapon_scavenge_item_spawn` × 6
- `ambient_generic` × 5
- `commentary_zombie_spawner` × 5
- `weapon_first_aid_kit` × 4
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `infodecal` × 3
- 高频模型：
  - 46 × `models/props_doors/doormainmetal01.mdl`
  - 24 × `models/props_interiors/furniture_chair03a.mdl`
  - 16 × `models/props_interiors/waterbottle.mdl`
  - 6 × `models/props_doors/doormain01.mdl`
  - 3 × `models/props_junk/wood_crate001a.mdl`
  - 2 × `models/props_downtown/metal_door_112_static.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 2 × `models/props_mill/elevator01_cagedoor02.mdl`

### lostschool_3.bsp
- BSP 版本 21，实体 572 个
- `infodecal` × 174
- `prop_physics` × 133（物理道具）
- `prop_dynamic` × 31（动态道具）
- `prop_ragdoll` × 23
- `func_simpleladder` × 17
- `path_track` × 14
- `commentary_zombie_spawner` × 12
- `weapon_ammo_spawn` × 11（弹药）
- `prop_door_rotating` × 7（旋转门）
- `weapon_spawn` × 7（武器补给）
- `light` × 6（点光源）
- `ambient_generic` × 6
- 高频模型：
  - 32 × `models/props_interiors/furniture_chair03a.mdl`
  - 13 × `models/f18/f18_placeholder.mdl`
  - 12 × `models/props_vehicles/car005a_physics.mdl`
  - 8 × `models/props_wasteland/controlroom_chair001a.mdl`
  - 8 × `models/props_vehicles/police_car_rural.mdl`
  - 8 × `models/props_crates/supply_crate01.mdl`
  - 7 × `models/props_unique/hospital/gurney.mdl`
  - 6 × `models/props_interiors/computer_monitor.mdl`

### suncity_m2.bsp
- BSP 版本 21，实体 301 个
- `prop_physics` × 121（物理道具）
- `func_simpleladder` × 27
- `prop_car_glass` × 20
- `light` × 18（点光源）
- `weapon_item_spawn` × 9
- `logic_choreographed_scene` × 8
- `env_airstrike_indoors` × 8
- `trigger_once` × 7（一次性触发）
- `weapon_ammo_spawn` × 6（弹药）
- `env_sprite` × 4
- `prop_door_rotating` × 4（旋转门）
- `weapon_first_aid_kit` × 4
- 高频模型：
  - 23 × `models/props_interiors/chair_thonet.mdl`
  - 12 × `models/props_street/trashbin01.mdl`
  - 11 × `models/props_interiors/table_motel.mdl`
  - 9 × `models/props_unique/hospital/iv_pole.mdl`
  - 8 × `models/props/de_nuke/truck_nuke_glass.mdl`
  - 8 × `models/props_urban/plastic_chair001.mdl`
  - 7 × `models/props_junk/trashbin01a.mdl`
  - 6 × `models/props_c17/hospital_cart01.mdl`

### suncity_m3.bsp
- BSP 版本 21，实体 595 个
- `prop_physics` × 158（物理道具）
- `prop_dynamic` × 76（动态道具）
- `light` × 56（点光源）
- `light_spot` × 38（聚光灯）
- `infodecal` × 32
- `func_simpleladder` × 23
- `prop_door_rotating` × 19（旋转门）
- `beam_spotlight` × 18
- `prop_dynamic_override` × 15
- `logic_choreographed_scene` × 11
- `weapon_item_spawn` × 10
- `trigger_once` × 9（一次性触发）
- 高频模型：
  - 39 × `models/props_fortifications/barricade001_128_reference.mdl`
  - 28 × `models/props_furniture/chair2.mdl`
  - 20 × `models/props_urban/plastic_chair001_debris.mdl`
  - 12 × `models/props_downtown/metal_door_112.mdl`
  - 9 × `models/w_models/weapons/w_eq_molotov.mdl`
  - 8 × `models/props_fortifications/concrete_barrier001_96_reference.mdl`
  - 7 × `models/props_interiors/computer_monitor.mdl`
  - 7 × `models/props_interiors/computer_keyboard.mdl`

### sun_city.bsp
- BSP 版本 21，实体 342 个
- `func_breakable` × 110（可破物）
- `prop_physics` × 41（物理道具）
- `func_simpleladder` × 28
- `light` × 24（点光源）
- `infodecal` × 22
- `logic_choreographed_scene` × 12
- `weapon_item_spawn` × 9
- `weapon_first_aid_kit` × 8
- `trigger_once` × 6（一次性触发）
- `prop_door_rotating` × 5（旋转门）
- `info_survivor_position` × 4
- `weapon_ammo_spawn` × 4（弹药）
- 高频模型：
  - 7 × `models/props_interiors/chair_cafeteria.mdl`
  - 6 × `models/props_furniture/hotel_chair.mdl`
  - 6 × `models/props_urban/plastic_chair001.mdl`
  - 4 × `models/props_downtown/metal_door_112.mdl`
  - 3 × `models/props_urban/round_table001.mdl`
  - 3 × `models/props/terror/ammo_stack.mdl`
  - 3 × `models/props_junk/dumpster_2.mdl`
  - 2 × `models/props_street/trashbin01.mdl`

### sv_tower.bsp
- BSP 版本 21，实体 1309 个
- `env_sprite` × 375
- `prop_physics` × 210（物理道具）
- `infodecal` × 132
- `func_breakable` × 74（可破物）
- `light` × 71（点光源）
- `light_spot` × 50（聚光灯）
- `func_simpleladder` × 46
- `func_areaportal` × 33
- `func_brush` × 25（功能刷）
- `info_target` × 25
- `func_breakable_surf` × 22
- `prop_dynamic_override` × 19
- 高频模型：
  - 22 × `models/props_junk/garbage_sodacan01a.mdl`
  - 16 × `models/props_junk/garbage_coffeecup01a.mdl`
  - 16 × `models/props_doors/doormainmetal01.mdl`
  - 15 × `models/props_junk/garbage_sodacup01a.mdl`
  - 13 × `models/props_junk/garbage_sodacan01a_crushed.mdl`
  - 11 × `models/props_junk/garbage_spraypaintcan01a.mdl`
  - 10 × `models/props_debris/paintbucket01.mdl`
  - 9 × `models/props_lab/monitor02.mdl`

### w1.bsp
- BSP 版本 21，实体 767 个
- `func_simpleladder` × 110
- `func_breakable` × 99（可破物）
- `info_particle_target` × 75
- `light` × 67（点光源）
- `info_zombie_spawn` × 63（僵尸刷新点）
- `info_particle_system` × 53
- `prop_physics` × 41（物理道具）
- `prop_door_rotating` × 24（旋转门）
- `keyframe_rope` × 20
- `prop_dynamic` × 18（动态道具）
- `infodecal` × 16
- `weapon_item_spawn` × 16
- 高频模型：
  - 11 × `models/props_doors/doormainmetalwindow01.mdl`
  - 8 × `models/props_urban/plastic_chair001.mdl`
  - 8 × `models/props_downtown/metal_door_112.mdl`
  - 8 × `models/props_interiors/chair_office2.mdl`
  - 6 × `models/editor/playerstart.mdl`
  - 6 × `models/props_unique/generator.mdl`
  - 5 × `models/props/cs_office/trash_can_p.mdl`
  - 5 × `models/props/cs_italy/it_mkt_table2.mdl`

### w2.bsp
- BSP 版本 21，实体 1178 个
- `prop_physics` × 409（物理道具）
- `func_breakable` × 357（可破物）
- `light` × 67（点光源）
- `prop_door_rotating` × 56（旋转门）
- `func_simpleladder` × 40
- `env_sprite` × 40
- `func_door_rotating` × 23
- `light_spot` × 17（聚光灯）
- `beam_spotlight` × 16
- `weapon_item_spawn` × 16
- `weapon_first_aid_kit_spawn` × 9（医疗包）
- `weapon_ammo_spawn` × 9（弹药）
- 高频模型：
  - 66 × `models/props/cs_office/chair_office.mdl`
  - 64 × `models/props_interiors/chair_cafeteria.mdl`
  - 52 × `models/props/cs_office/computer_caseb.mdl`
  - 49 × `models/props_office/computer_monitor_01.mdl`
  - 47 × `models/props_interiors/table_folding.mdl`
  - 20 × `models/props/cs_office/computer_mouse.mdl`
  - 18 × `models/props_c17/computer01_keyboard.mdl`
  - 16 × `models/props_interiors/chair_cafeteria_atrium.mdl`

### w3.bsp
- BSP 版本 21，实体 252 个
- `func_breakable` × 56（可破物）
- `func_simpleladder` × 55
- `commentary_zombie_spawner` × 15
- `prop_dynamic` × 12（动态道具）
- `light` × 9（点光源）
- `env_fog_controller` × 6
- `weapon_first_aid_kit_spawn` × 4（医疗包）
- `weapon_pain_pills_spawn` × 4（止痛药）
- `logic_auto` × 4（自动逻辑）
- `weapon_first_aid_kit` × 4
- `logic_relay` × 4（逻辑中继）
- `info_survivor_position` × 4
- 高频模型：
  - 8 × `models/bunny/b_tree_pine04.mdl`
  - 6 × `models/props_unique/guncabinet01_main.mdl`
  - 6 × `models/props_interiors/industrial_table01.mdl`
  - 3 × `models/props_vehicles/m119howitzer_01.mdl`
  - 2 × `models/props/terror/ammo_stack.mdl`
  - 1 × `models/weapons/melee/w_bat.mdl`
  - 1 × `models/props/cs_office/Fire_Extinguisher.mdl`
  - 1 × `models/props_doors/checkpoint_door_01.mdl`

### l4d_viennacalling_city.bsp
- BSP 版本 20，实体 1365 个
- `prop_physics` × 508（物理道具）
- `light` × 109（点光源）
- `func_breakable` × 90（可破物）
- `env_soundscape` × 58（声景）
- `prop_dynamic` × 51（动态道具）
- `light_spot` × 45（聚光灯）
- `prop_dynamic_override` × 35
- `env_sprite` × 31
- `ambient_generic` × 29
- `func_illusionary` × 29
- `func_simpleladder` × 29
- `prop_door_rotating` × 27（旋转门）
- 高频模型：
  - 39 × `models/gibs/hgibs.mdl`
  - 25 × `models/props_interiors/books02.mdl`
  - 21 × `models/props_c17/oildrum001.mdl`
  - 20 × `models/props_interiors/clotheshanger01.mdl`
  - 16 × `models/props_junk/wood_crate001a.mdl`
  - 15 × `models/props_interiors/computer_keyboard.mdl`
  - 15 × `models/props_interiors/chair_office2.mdl`
  - 14 × `models/props_windows/window_industrial.mdl`

### l4d_viennacalling_donauinsel.bsp
- BSP 版本 20，实体 809 个
- `prop_physics` × 236（物理道具）
- `prop_dynamic` × 61（动态道具）
- `env_sprite` × 55
- `light_spot` × 38（聚光灯）
- `light` × 34（点光源）
- `keyframe_rope` × 29
- `func_lod` × 23
- `func_simpleladder` × 20
- `ambient_generic` × 18
- `info_survivor_rescue` × 18
- `info_particle_system` × 17
- `func_breakable` × 16（可破物）
- 高频模型：
  - 44 × `models/props_interiors/waterbottle.mdl`
  - 24 × `models/props/cs_office/cardboard_box01.mdl`
  - 21 × `models/props_junk/garbage_glassbottle003a.mdl`
  - 20 × `models/props_junk/PlasticCrate01a.mdl`
  - 18 × `models/editor/playerstart.mdl`
  - 17 × `models/props_junk/garbage_plasticbottle001a.mdl`
  - 14 × `models/props_junk/wood_crate001a.mdl`
  - 11 × `models/w_models/weapons/w_smg_uzi.mdl`

### l4d_viennacalling_donauturm.bsp
- BSP 版本 20，实体 691 个
- `prop_physics` × 267（物理道具）
- `info_survivor_rescue` × 33
- `prop_dynamic` × 30（动态道具）
- `light_spot` × 29（聚光灯）
- `prop_physics_override` × 29
- `env_sprite` × 28
- `ambient_generic` × 26
- `weapon_pain_pills_spawn` × 25（止痛药）
- `light` × 23（点光源）
- `prop_door_rotating` × 22（旋转门）
- `weapon_molotov_spawn` × 13
- `func_breakable` × 12（可破物）
- 高频模型：
  - 82 × `models/props_interiors/chair01.mdl`
  - 33 × `models/editor/playerstart.mdl`
  - 22 × `models/props_junk/wood_crate001a.mdl`
  - 21 × `models/props_doors/doormainmetalsmall01.mdl`
  - 13 × `models/props_junk/wood_crate002a.mdl`
  - 12 × `models/props/cs_office/table_coffee.mdl`
  - 11 × `models/props_interiors/table_motel.mdl`
  - 10 × `models/props_junk/garbage_glassbottle003a.mdl`

### l4d_viennacalling_gloomy.bsp
- BSP 版本 20，实体 757 个
- `prop_physics` × 238（物理道具）
- `func_breakable` × 63（可破物）
- `func_illusionary` × 54
- `light` × 35（点光源）
- `env_sprite` × 33
- `light_spot` × 30（聚光灯）
- `func_brush` × 25（功能刷）
- `func_simpleladder` × 22
- `env_soundscape` × 21（声景）
- `func_lod` × 15
- `info_particle_system` × 13
- `ambient_generic` × 13
- 高频模型：
  - 25 × `models/props_wasteland/barricade001a.mdl`
  - 23 × `models/props_junk/garbage_smallbox01a_fullsheet.mdl`
  - 20 × `models/props/cs_office/cardboard_box01.mdl`
  - 15 × `models/props_junk/gascan001a.mdl`
  - 14 × `models/props_junk/propanecanister001a.mdl`
  - 12 × `models/editor/playerstart.mdl`
  - 11 × `models/props_doors/doormainmetal01.mdl`
  - 11 × `models/props_junk/PlasticCrate01a.mdl`

### l4d_viennacalling_kaiserfranz.bsp
- BSP 版本 20，实体 658 个
- `prop_physics` × 152（物理道具）
- `env_sprite` × 86
- `light` × 50（点光源）
- `light_spot` × 46（聚光灯）
- `env_fire` × 41
- `prop_dynamic` × 31（动态道具）
- `func_breakable` × 26（可破物）
- `info_survivor_rescue` × 18
- `info_particle_system` × 18
- `prop_door_rotating` × 16（旋转门）
- `ambient_generic` × 14
- `weapon_pain_pills_spawn` × 14（止痛药）
- 高频模型：
  - 18 × `models/editor/playerstart.mdl`
  - 14 × `models/props_interiors/trashcan01.mdl`
  - 12 × `models/props_c17/handrail04_long.mdl`
  - 11 × `models/props_interiors/chair01.mdl`
  - 8 × `models/props_interiors/books02.mdl`
  - 7 × `models/props_junk/garbage_milkcarton002a.mdl`
  - 7 × `models/props_vents/ventbreakable01.mdl`
  - 6 × `models/props_unique/airport/luggage2.mdl`

## 三、lump 字节量明细（最大图 sv_tower.bsp）

| lump | 名称 | 字节 | 计数 | 备注 |
|---|---|---|---|---|
| 8 | LIGHTING | 20,647,864 | - |  |
| 53 | LEAFCLUSTERPORTALS | 20,647,864 | - |  |
| 40 | LEAFAMBCLUSTERPORTALS | 13,099,338 | - |  |
| 29 | PHYSICSDISP | 1,276,721 | - |  |
| 7 | FACES | 732,592 | 13082 |  |
| 58 | CUBEMAPS | 732,592 | 45787 |  |
| 55 | LEAFAMBVERTEXNORMALS | 611,744 | - |  |
| 56 | DISPMULTIBLEND | 555,156 | - |  |
| 34 | GAMELUMP | 506,472 | - |  |
| 27 | DISPINFO | 489,048 | - | 元素大小不整除，拒绝报数 |
| 0 | ENTITIES | 404,648 | - |  |
| 13 | SURFEDGES | 396,100 | 99025 |  |
| 1 | PLANES | 372,440 | 18622 |  |
| 6 | TEXINFO | 341,928 | 4749 |  |
| 3 | VERTEX | 273,144 | - | 元素大小不整除，拒绝报数 |
| 12 | EDGES | 252,448 | 63112 |  |
| 19 | BRUSHSIDES | 241,784 | 30223 |  |
| 31 | VERTEXNORMALINDICES | 127,950 | - |  |
| 10 | LEAVES | 121,472 | 3796 |  |
| 5 | NODES | 115,136 | 3598 |  |