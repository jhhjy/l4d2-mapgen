# 190 张三方图深度解析（第三层）

数据来源：reports\thirdparty-bsp-probe.json（19 张）+ reports\downloads-bsp-probe.json（171 张）。
我方对照：reports\our-bsp-probe.json（7 张）。

## A. 实体类型普及率（前 45）

| 实体类 | 使用图数 | 普及率 | 总数量 | 图均 |
|---|---|---|---|---|
| `worldspawn` | 190 | 100% | 190 | 1.0 |
| `info_director` | 179 | 94% | 193 | 1.0 |
| `weapon_ammo_spawn` | 178 | 94% | 767 | 4.0 |
| `info_landmark` | 178 | 94% | 297 | 1.6 |
| `info_player_start` | 178 | 94% | 187 | 1.0 |
| `light` | 169 | 89% | 8043 | 42.3 |
| `prop_door_rotating_checkpoint` | 166 | 87% | 222 | 1.2 |
| `light_environment` | 158 | 83% | 174 | 0.9 |
| `weapon_melee_spawn` | 154 | 81% | 969 | 5.1 |
| `prop_dynamic` | 145 | 76% | 4925 | 25.9 |
| `prop_door_rotating` | 138 | 73% | 1825 | 9.6 |
| `prop_physics` | 135 | 71% | 11345 | 59.7 |
| `ambient_generic` | 134 | 71% | 2159 | 11.4 |
| `trigger_multiple` | 132 | 69% | 1310 | 6.9 |
| `func_simpleladder` | 131 | 69% | 3806 | 20.0 |
| `weapon_pain_pills_spawn` | 131 | 69% | 766 | 4.0 |
| `weapon_first_aid_kit_spawn` | 130 | 68% | 1221 | 6.4 |
| `info_changelevel` | 127 | 67% | 134 | 0.7 |
| `logic_relay` | 124 | 65% | 1531 | 8.1 |
| `func_button` | 122 | 64% | 584 | 3.1 |
| `weapon_molotov_spawn` | 116 | 61% | 437 | 2.3 |
| `env_fog_controller` | 115 | 61% | 181 | 1.0 |
| `weapon_spawn` | 113 | 59% | 1400 | 7.4 |
| `info_survivor_position` | 113 | 59% | 493 | 2.6 |
| `filter_activator_team` | 113 | 59% | 258 | 1.4 |
| `light_spot` | 112 | 59% | 4912 | 25.9 |
| `trigger_once` | 109 | 57% | 790 | 4.2 |
| `weapon_pipe_bomb_spawn` | 108 | 57% | 376 | 2.0 |
| `func_brush` | 105 | 55% | 4176 | 22.0 |
| `env_sprite` | 100 | 53% | 4238 | 22.3 |
| `logic_auto` | 99 | 52% | 235 | 1.2 |
| `func_breakable` | 96 | 51% | 3147 | 16.6 |
| `infodecal` | 91 | 48% | 5267 | 27.7 |
| `weapon_item_spawn` | 88 | 46% | 4754 | 25.0 |
| `point_template` | 87 | 46% | 827 | 4.4 |
| `trigger_hurt` | 87 | 46% | 502 | 2.6 |
| `info_survivor_rescue` | 86 | 45% | 646 | 3.4 |
| `weapon_pistol_spawn` | 83 | 44% | 270 | 1.4 |
| `info_game_event_proxy` | 78 | 41% | 178 | 0.9 |
| `postprocess_controller` | 78 | 41% | 131 | 0.7 |
| `env_instructor_hint` | 77 | 41% | 245 | 1.3 |
| `weapon_rifle_spawn` | 77 | 41% | 147 | 0.8 |
| `light_directional` | 77 | 41% | 85 | 0.4 |
| `water_lod_control` | 77 | 41% | 78 | 0.4 |
| `shadow_control` | 75 | 39% | 78 | 0.4 |

## B. 高频模型清单（前 40，按使用图数排序）

> 注意：`topModels` 每张图只保留前几名，因此这里是**下限**，真实使用面更广。

| 模型路径 | 使用图数 | 总次数 |
|---|---|---|
| `models/props/terror/ammo_stack.mdl` | 112 | 537 |
| `models/weapons/melee/w_fireaxe.mdl` | 88 | 634 |
| `models/editor/playerstart.mdl` | 71 | 584 |
| `models/props_doors/doormainmetal01.mdl` | 40 | 394 |
| `models/lighthouse/checkpoint_door_lighthouse02.mdl` | 32 | 33 |
| `models/props_downtown/metal_door_112.mdl` | 30 | 294 |
| `models/props_doors/doormain01.mdl` | 29 | 207 |
| `models/props_junk/gascan001a.mdl` | 28 | 206 |
| `models/props_unique/spawn_apartment/coffeeammo.mdl` | 23 | 76 |
| `models/props/de_prodigy/ammo_can_02.mdl` | 23 | 57 |
| `models/props_junk/wood_crate001a.mdl` | 22 | 183 |
| `models/props_windows/window_industrial.mdl` | 21 | 296 |
| `models/props_doors/checkpoint_door_-02.mdl` | 20 | 20 |
| `models/props_doors/checkpoint_door_01.mdl` | 19 | 20 |
| `models/props_doors/checkpoint_door_02.mdl` | 18 | 23 |
| `models/props/cs_office/computer_mouse.mdl` | 17 | 182 |
| `models/props_interiors/waterbottle.mdl` | 17 | 124 |
| `models/props_doors/checkpoint_door_-01.mdl` | 17 | 17 |
| `models/props_interiors/computer_keyboard.mdl` | 15 | 151 |
| `models/props_vehicles/cara_95sedan_glass.mdl` | 15 | 50 |
| `models/props_junk/propanecanister001a.mdl` | 14 | 142 |
| `models/props_doors/doormainmetalwindow01.mdl` | 14 | 105 |
| `models/props/cs_office/cardboard_box01.mdl` | 14 | 105 |
| `models/props_vehicles/cara_95sedan.mdl` | 14 | 42 |
| `models/props_debris/paintbucket01.mdl` | 13 | 205 |
| `models/props_interiors/chair_cafeteria.mdl` | 12 | 270 |
| `models/props/cs_office/computer_caseb.mdl` | 12 | 169 |
| `models/props/cs_office/chair_office.mdl` | 12 | 158 |
| `models/props_interiors/computer_monitor.mdl` | 12 | 131 |
| `models/kk/gtfo/sc1/g_main_12.mdl` | 12 | 128 |
| `models/props/cs_office/file_box.mdl` | 12 | 112 |
| `models/props_unique/hospital/iv_pole.mdl` | 12 | 74 |
| `models/kk/gtfo/sc1/g_hazardscreen_1.mdl` | 12 | 50 |
| `models/kk/gtfo/sc1/g_securitydoorframe_2.mdl` | 12 | 44 |
| `models/kk/gtfo/sc1/g_securitydoor_topdoor_0.mdl` | 12 | 40 |
| `models/kk/gtfo/sc1/g_securitydoor_bottomdoor_0.mdl` | 12 | 40 |
| `models/props_interiors/chair_office2.mdl` | 11 | 123 |
| `models/props_interiors/medicalcabinet02.mdl` | 11 | 24 |
| `models/props/terror/hamradio.mdl` | 11 | 18 |
| `models/w_models/weapons/w_minigun.mdl` | 10 | 18 |

## C. 按规模分档（每档的实体/道具/光源中位）

| 档位 | 图数 | 面数中位 | 实体中位 | 道具中位 | 光源中位 | 唯一模型中位 |
|---|---|---|---|---|---|---|
| 小图 <4000 面 | 47 | 2477 | 145 | **20** | 15 | 13 |
| 中图 4000~9000 面 | 73 | 6665 | 269 | **26** | 28 | 11 |
| 大图 >9000 面 | 70 | 14278 | 783 | **156** | 80 | 55 |

## D. 玩法元素普及率（有多少张图带了这一项）

| 元素 | 带此项图数 | 普及率 | 图均数量 |
|---|---|---|---|
| 玩家起点 | 178 | 94% | 1.0 |
| 武器补给 | 113 | 59% | 7.4 |
| 医疗包 | 130 | 68% | 6.4 |
| 止痛药 | 131 | 69% | 4.0 |
| 手枪补给 | 83 | 44% | 1.4 |
| 弹药 | 178 | 94% | 4.0 |
| 榴弹 | 41 | 22% | 0.5 |
| AI 导演 | 179 | 94% | 1.0 |
| 按钮 | 122 | 64% | 3.1 |
| 旋转门 | 138 | 73% | 9.6 |
| 可破物 | 96 | 51% | 16.6 |
| 一次性触发 | 109 | 57% | 4.2 |
| 多次触发 | 132 | 69% | 6.9 |
| 伤害区 | 87 | 46% | 2.6 |
| 逻辑中继 | 124 | 65% | 8.1 |
| 动态道具 | 145 | 76% | 25.9 |
| 物理道具 | 135 | 71% | 59.7 |

## E. 我方缺口清单（三方图≥50% 普及率、我方 0 个的实体类）

| 实体类 | 普及率 | 三方图图均 |
|---|---|---|
| `prop_door_rotating_checkpoint` | 87% | 1.2 |
| `weapon_melee_spawn` | 81% | 5.1 |
| `prop_dynamic` | 76% | 25.9 |
| `prop_door_rotating` | 73% | 9.6 |
| `ambient_generic` | 71% | 11.4 |
| `func_simpleladder` | 69% | 20.0 |
| `info_changelevel` | 67% | 0.7 |
| `logic_relay` | 65% | 8.1 |
| `func_button` | 64% | 3.1 |
| `weapon_molotov_spawn` | 61% | 2.3 |
| `weapon_spawn` | 59% | 7.4 |
| `filter_activator_team` | 59% | 1.4 |
| `light_spot` | 59% | 25.9 |
| `weapon_pipe_bomb_spawn` | 57% | 2.0 |
| `func_brush` | 55% | 22.0 |
| `env_sprite` | 53% | 22.3 |
| `logic_auto` | 52% | 1.2 |
| `func_breakable` | 51% | 16.6 |

## F. 我方 vs 三方图：关键实体单图中位对照

| 实体类 | 我方中位 | 三方图中位 | 差距 |
|---|---|---|---|
| `prop_physics` | 3 | 16 | 5.3x |
| `prop_static` | 0 | 0 | - |
| `prop_dynamic` | 0 | 9 | ∞ |
| `func_breakable` | 0 | 1 | ∞ |
| `func_button` | 0 | 1 | ∞ |
| `func_door` | 0 | 0 | - |
| `func_door_rotating` | 1 | 0 | 0.0x |
| `trigger_once` | 3 | 1 | 0.3x |
| `trigger_multiple` | 1 | 2 | 1.5x |
| `light` | 58 | 24 | 0.4x |
| `light_spot` | 0 | 3 | ∞ |
| `env_sprite` | 0 | 3 | ∞ |
| `weapon_item_spawn` | 31 | 0 | 0.0x |
| `weapon_first_aid_kit_spawn` | 1 | 6 | 5.5x |
| `weapon_ammo_spawn` | 3 | 3 | 1.0x |
| `info_zombie_spawn` | 74 | 0 | 0.0x |
| `logic_relay` | 0 | 2 | ∞ |
| `env_shake` | 0 | 0 | - |

## G. 按档位重新算差距（上一轮用全局中位数对比是错的）

单关地图不能拿 190 张的全局中位数当尺子，因为 190 张里混着 47 张小图和 70 张大图，
全局中位（面数 7447、道具 57）落在中图档，拿它比对 metro 这种小图会虚高。

按面数把六关归到自己该对标的档位：

| 我方地图 | 面数 | 应属档位 | 该档道具中位 | 我方道具 | 实际差距 |
|---|---|---|---|---|---|
| metro_c1 | 2253 | 小图 <4000 | 20 | 0 | 差 20 个 |
| metro_c2 | 2264 | 小图 <4000 | 20 | 0 | 差 20 个 |
| metro_c3 | 2363 | 小图 <4000 | 20 | 0 | 差 20 个 |
| skyscraper_c1 | 7371 | 中图 4000~9000 | 26 | 4 | 差 22 个（6.5 倍） |
| skyscraper_c2 | 6136 | 中图 4000~9000 | 26 | 3 | 差 23 个（8.7 倍） |
| skyscraper_c3 | 5185 | 中图 4000~9000 | 26 | 4 | 差 22 个（6.5 倍） |

结论修正：差距不是「19 倍」这么夸张，而是**metro 每个关缺约 20 个道具、
skyscraper 每关缺约 22 个道具**。这个量级才是可执行的——每关补 20 个左右的
`prop_physics` 就能摸到同档位的地板线。

## H. 三条最该补的实体（按普及率 × 我方缺口排序）

| 优先级 | 实体类 | 普及率 | 三方图图均 | 我方 | 为什么 |
|---|---|---|---|---|---|
| 1 | `prop_physics` | 71% | 59.7 | 3 | 可交互杂物，玩家能否推动场景的分水岭 |
| 2 | `prop_dynamic` | 76% | 25.9 | 0 | 门、电梯、动画物件全靠它，我方几乎没有 |
| 3 | `prop_door_rotating` | 73% | 9.6 | 0 | 推门进出的基本体验，我方缺 |

补充三项**战役图专用**、普及率高但我方为 0 的：
- `prop_door_rotating_checkpoint`（87% 的图都有，图均 1.2 个）—— 安全屋检查点门，缺了就没有关间过渡
- `weapon_melee_spawn`（81%，图均 5.1 个）—— 近战武器补给
- `light_spot`（59%，图均 25.9 个）—— 聚光灯，我方一盏都没有，只有普通 light

## I. 我方反而超配的项（可以往回压）

| 实体类 | 我方中位 | 三方图中位 | 说明 |
|---|---|---|---|
| `info_zombie_spawn` | 74 | 0 | 三方图靠 nav 网格刷怪，我方靠实体点，数量堆得很高 |
| `weapon_item_spawn` | 31 | 0 | 同上，靠实体铺补给，三方图很少这么干 |
| `light` | 58 | 24 | 普通光源是三方图的 2.4 倍，光够但没层次 |